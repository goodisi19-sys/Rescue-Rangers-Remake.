#!/usr/bin/env python3
"""Reverse-engineered data model of the original PAL Chip 'n Dale 2 engine.

This module never ships cartridge contents.  It reads a locally supplied
Europe PAL image, validates the structures the disassembly relies on and
offers lossless extraction / repacking of the native level records.

Verified architecture (addresses are CPU addresses of the fixed bank 7 unless
stated otherwise):

  $DA46  51-entry stage table.  A config entry is a pointer into bank 2; a
         value below $0100 is a command that selects a bonus config from the
         $DAC7 table.
  $D8B4  gameplay state handler: X = area ($72), A = step ($73);
         index = 2*step + $DAAC[area]; read the stage-table pair.
  $D903  native config loader.  Bank 2 supplies the 25-byte config, bank 3
         supplies layout, scroll, palette and (via pointers) blocks, objects
         and prizes.
  $D9BE  copy 16 palette bytes from the config palette pointer.
  $DA0E  copy seven attribute bytes from the stock $B460 table.
  $CA31  screen resolver: bank 3 layout byte at ($7B), then bank 0 pointer
         tables at $8000/$8100, then one of four screen banks.
  $CBA2  prize stream reader (2-byte records, $FF terminator).
  $CBD0  object stream reader (3-byte records, $FF terminator).

Config record (25 bytes), verified by tracing the loader:

  0     background CHR bank        13-14 prize stream pointer
  1     sprite CHR bank            15-16 object stream pointer
  2-3   start screen cell (x,y)    17    scroll profile byte
  4-5   spawn pixel (x,y)          18    $2C value
  6     flags ($74)                19    music command
  7-8   layout pointer (bank 3)    20    $7F value
  9-10  scroll pointer (bank 3)    21    $98 value
  11-12 block table pointer        22-23 palette pointer (bank 3)
                                   24    $B460 attribute index

Layout and scroll are 64-byte 8x8 screen-cell tables.  A layout row holds up
to eight screen IDs; 0 means empty/solid.  All pointers use the $8000-$BFFF
window of the bank the loader selects.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

HEADER = 16
BANK = 0x4000
PRG_BANKS = 8
STAGE_TABLE_CPU = 0xDA46
STAGE_TABLE_ENTRIES = 51
BONUS_TABLE_CPU = 0xDAC7
CONFIG_CPU_BASE = 0xB9B5
CONFIG_SIZE = 25
CONFIG_BANK = 2
LEVEL_BANK = 3
SCREEN_TABLE_BANK = 0
SCREEN_SIZE = 240
ROW_WIDTH = 8
GRID_SIZE = 64
FREE_FF_CPU = 0xBF2E          # file 0xFF3E, verified 0xFF padding in bank 3
FREE_FF_END_CPU = 0xBFDF
PAL_SHA256 = "317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da"

CONFIG_FIELDS = {
    "background_bank": 0, "sprite_bank": 1, "start_screen": (2, 3),
    "spawn": (4, 5), "flags": 6, "layout": (7, 8), "scroll": (9, 10),
    "blocks": (11, 12), "prizes": (13, 14), "objects": (15, 16),
    "scroll_profile": 17, "byte_18": 18, "music": 19, "byte_20": 20,
    "byte_21": 21, "palette": (22, 23), "attribute_index": 24,
}


class EngineError(ValueError):
    """The supplied image does not match the verified native structures."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def word(data: bytes, offset: int) -> int:
    _check_range(data, offset, 2)
    return data[offset] | data[offset + 1] << 8


def _check_range(data: bytes, offset: int, size: int) -> None:
    if offset < HEADER or size < 0 or offset + size > len(data):
        raise EngineError(f"range $ {offset:#x}+{size} outside image")


def cpu_to_offset(bank: int, cpu: int) -> int:
    """File offset of a CPU address inside a $8000-$BFFF PRG window."""
    if not 0 <= bank < PRG_BANKS:
        raise EngineError(f"invalid PRG bank {bank}")
    if not 0x8000 <= cpu < 0xC000:
        raise EngineError(f"address ${cpu:04X} is outside the switchable window")
    return HEADER + bank * BANK + (cpu - 0x8000)


def fixed_offset(cpu: int) -> int:
    """File offset of a CPU address in the fixed bank."""
    if not 0xC000 <= cpu <= 0xFFFF:
        raise EngineError(f"address ${cpu:04X} is outside the fixed bank")
    return HEADER + (PRG_BANKS - 1) * BANK + (cpu - 0xC000)


def pointer_to_offset(bank: int, pointer: int) -> int:
    return cpu_to_offset(bank, pointer)


@dataclass(frozen=True)
class Config:
    raw: bytes
    pointer: int          # CPU address in bank 2

    def field(self, name: str) -> int:
        value = CONFIG_FIELDS[name]
        if isinstance(value, int):
            return self.raw[value]
        return self.raw[value[0]] | self.raw[value[0] + 1] << 8

    def pair(self, name: str) -> tuple[int, int]:
        value = CONFIG_FIELDS[name]
        return (self.raw[value[0]], self.raw[value[1]])

    def with_fields(self, **values) -> bytes:
        raw = bytearray(self.raw)
        for name, value in values.items():
            location = CONFIG_FIELDS[name]
            if isinstance(location, int):
                raw[location] = value & 0xFF
            else:
                raw[location[0]:location[1] + 1] = int(value).to_bytes(2, "little")
        return bytes(raw)


def decode_config(raw: bytes, pointer: int = 0) -> dict:
    if len(raw) != CONFIG_SIZE:
        raise EngineError("config must be 25 bytes")
    config = Config(raw, pointer)
    result = {
        "raw": raw.hex(),
        "background_bank": config.field("background_bank"),
        "sprite_bank": config.field("sprite_bank"),
        "start_screen": list(config.pair("start_screen")),
        "spawn": list(config.pair("spawn")),
        "flags": config.field("flags"),
        "layout": config.field("layout"),
        "scroll": config.field("scroll"),
        "blocks": config.field("blocks"),
        "prizes": config.field("prizes"),
        "objects": config.field("objects"),
        "scroll_profile": config.field("scroll_profile"),
        "byte_18": config.field("byte_18"),
        "music": config.field("music"),
        "byte_20": config.field("byte_20"),
        "byte_21": config.field("byte_21"),
        "palette": config.field("palette"),
        "attribute_index": config.field("attribute_index"),
    }
    return result


def encode_config(fields: dict, template: bytes | None = None) -> bytes:
    raw = bytearray(template) if template is not None else bytearray(CONFIG_SIZE)
    if len(raw) != CONFIG_SIZE:
        raise EngineError("template must be 25 bytes")
    config = Config(bytes(raw), 0)
    pairs = ("start_screen", "spawn", "layout", "scroll", "blocks", "prizes",
             "objects", "palette")
    singles = ("background_bank", "sprite_bank", "flags", "scroll_profile",
               "byte_18", "music", "byte_20", "byte_21", "attribute_index")
    for name in pairs:
        if name in fields:
            value = fields[name]
            if isinstance(value, int):
                combined = value
            elif len(value) == 2:
                combined = value[0] | value[1] << 8
            else:
                raise EngineError(f"{name} needs two bytes")
            raw = bytearray(Config(bytes(raw), 0).with_fields(**{name: combined}))
    for name in singles:
        if name in fields:
            raw = bytearray(Config(bytes(raw), 0).with_fields(**{name: fields[name]}))
    if len(raw) != CONFIG_SIZE:
        raise EngineError("encoded config is not 25 bytes")
    return bytes(raw)


@dataclass(frozen=True)
class StockSlot:
    index: int
    kind: str             # "config" or "command"
    value: int            # config pointer in bank 2 or command byte
    config: bytes | None


@dataclass(frozen=True)
class RowSlot:
    layout: int           # CPU address of the 64-byte layout table
    scroll: int           # CPU address of the 64-byte scroll table
    y: int                # row 0..7 inside the tables


class PalRom:
    """Validated view of the exact PAL cartridge layout."""

    def __init__(self, data: bytes, *, require_sha: bool = True):
        if len(data) < HEADER + PRG_BANKS * BANK:
            raise EngineError("image is smaller than the PAL PRG")
        if data[:4] != b"NES\x1a":
            raise EngineError("not an iNES image")
        if data[4] != PRG_BANKS or data[5] != 16 or (data[6] & 0xF0) != 0x10:
            raise EngineError("expected the 8x16 KiB MMC1 PAL cartridge")
        if require_sha and sha256(data) != PAL_SHA256:
            raise EngineError("wrong ROM revision; supply the exact Europe PAL image")
        self.data = bytes(data)

    @classmethod
    def synthetic(cls, data: bytes) -> "PalRom":
        return cls(data, require_sha=False)

    def bank(self, bank: int) -> bytes:
        return self.data[HEADER + bank * BANK:HEADER + (bank + 1) * BANK]

    def read(self, bank: int, cpu: int, size: int) -> bytes:
        offset = cpu_to_offset(bank, cpu)
        return self.data[offset:offset + size]

    def slot(self, index: int) -> StockSlot:
        if not 0 <= index < STAGE_TABLE_ENTRIES:
            raise EngineError("stage slot out of range")
        value = word(self.data, fixed_offset(STAGE_TABLE_CPU) + 2 * index)
        if value < 0x100:
            return StockSlot(index, "command", value, None)
        if not 0x8000 <= value <= 0xC000 - CONFIG_SIZE:
            raise EngineError(f"slot {index}: ${value:04X} is not a native config")
        return StockSlot(index, "config", value, self.read(CONFIG_BANK, value, CONFIG_SIZE))

    def slots(self) -> list[StockSlot]:
        return [self.slot(index) for index in range(STAGE_TABLE_ENTRIES)]

    def screen_page(self, screen_id: int) -> tuple[int, int]:
        """Return (bank, address) of one-based native screen ID."""
        if not 1 <= screen_id <= 255:
            raise EngineError(f"screen ID {screen_id} outside 1..255")
        low = self.data[HEADER + screen_id - 1]
        high = self.data[HEADER + 0x100 + screen_id - 1]
        bank = high >> 6
        address = 0x8000 | ((high & 0x3F) << 8) | low
        if address + SCREEN_SIZE > 0xC000:
            raise EngineError(f"screen {screen_id} crosses a bank boundary")
        return bank, address

    def screen(self, screen_id: int) -> bytes:
        bank, address = self.screen_page(screen_id)
        return self.read(bank, address, SCREEN_SIZE)

    def layout(self, config: Config) -> bytes:
        return self.read(LEVEL_BANK, config.field("layout"), GRID_SIZE)

    def scroll(self, config: Config) -> bytes:
        return self.read(LEVEL_BANK, config.field("scroll"), GRID_SIZE)

    def palette(self, config: Config) -> bytes:
        return self.read(LEVEL_BANK, config.field("palette"), 16)

    def stream(self, pointer: int, stride: int) -> list[tuple[int, ...]]:
        """Read an $FF-terminated record stream from bank 3."""
        if stride not in (2, 3):
            raise EngineError("stream stride must be 2 or 3")
        offset = pointer_to_offset(LEVEL_BANK, pointer)
        records = []
        for _ in range(256):
            if self.data[offset] == 0xFF:
                return records
            records.append(tuple(self.data[offset:offset + stride]))
            offset += stride
        raise EngineError("unterminated native stream")

    def layout_pairs(self) -> list[tuple[int, int]]:
        """Disjoint (layout, scroll) 64-byte table pairs referenced by configs."""
        pairs = set()
        for slot in self.slots():
            if slot.kind != "config":
                continue
            config = Config(slot.config, slot.value)
            pairs.add((config.field("layout"), config.field("scroll")))
        ordered = sorted(pairs)
        spans = []
        for layout, scroll in ordered:
            for pointer in (layout, scroll):
                if not 0x8000 <= pointer <= 0xC000 - GRID_SIZE:
                    raise EngineError(f"layout pair ${pointer:04X} outside bank 3")
                spans.append((pointer, pointer + GRID_SIZE))
        spans.sort()
        for (left, end), (right, _) in zip(spans, spans[1:]):
            if end > right:
                raise EngineError("stock layout and scroll tables overlap")
        return ordered

    def row_slots(self) -> list[RowSlot]:
        """All 8 native rows of every disjoint stock layout/scroll pair."""
        return [RowSlot(layout, scroll, y)
                for layout, scroll in self.layout_pairs()
                for y in range(ROW_WIDTH)]

    def inventory(self) -> dict:
        """Lossless JSON view of the native level records (commercial data)."""
        configs = {}
        screens = set()
        slots = []
        for slot in self.slots():
            item = {"slot": slot.index, "kind": slot.kind, "value": slot.value}
            if slot.kind == "config":
                config = Config(slot.config, slot.value)
                decoded = decode_config(slot.config, slot.value)
                layout = self.layout(config)
                scroll = self.scroll(config)
                configs[slot.value] = {
                    "pointer": slot.value, "fields": decoded,
                    "layout": layout.hex(), "scroll": scroll.hex(),
                    "palette": self.palette(config).hex(),
                    "objects": [list(row) for row in self.stream(config.field("objects"), 3)],
                    "prizes": [list(row) for row in self.stream(config.field("prizes"), 2)],
                }
                for screen_id in layout:
                    if screen_id:
                        screens.add(screen_id)
                item["config"] = slot.value
            slots.append(item)
        pages = {}
        for screen_id in sorted(screens):
            bank, address = self.screen_page(screen_id)
            pages[str(screen_id)] = {
                "bank": bank, "address": address,
                "data": self.screen(screen_id).hex(),
            }
        return {
            "format": "cnrr2-pal-native-levels-v1",
            "source_sha256": sha256(self.data),
            "stage_table_cpu": STAGE_TABLE_CPU,
            "config_bank": CONFIG_BANK,
            "level_bank": LEVEL_BANK,
            "slots": slots,
            "configs": {str(key): value for key, value in sorted(configs.items())},
            "screens": pages,
            "layout_pairs": [list(pair) for pair in self.layout_pairs()],
        }

    def repack(self, inventory: dict) -> bytes:
        """Write an inventory back.  Unchanged inventories reproduce the image."""
        if inventory.get("source_sha256") != sha256(self.data):
            raise EngineError("inventory belongs to a different cartridge")
        image = bytearray(self.data)
        for key, item in inventory["configs"].items():
            pointer = int(key)
            fields = {name: value for name, value in item["fields"].items() if name != "raw"}
            raw = encode_config(fields)
            if decode_config(raw)["layout"] != item["fields"]["layout"]:
                raise EngineError(f"config ${pointer:04X}: inconsistent fields")
            offset = cpu_to_offset(CONFIG_BANK, pointer)
            image[offset:offset + CONFIG_SIZE] = raw
            config = Config(raw, pointer)
            for name, data in (("layout", item["layout"]), ("scroll", item["scroll"])):
                target = cpu_to_offset(LEVEL_BANK, config.field(name))
                image[target:target + GRID_SIZE] = bytes.fromhex(data)
            target = cpu_to_offset(LEVEL_BANK, config.field("palette"))
            image[target:target + 16] = bytes.fromhex(item["palette"])
            for stream, stride in (("objects", 3), ("prizes", 2)):
                pointer = config.field(stream)
                offset = cpu_to_offset(LEVEL_BANK, pointer)
                payload = b"".join(bytes(row) for row in item[stream]) + b"\xff"
                image[offset:offset + len(payload)] = payload
        for key, item in inventory["screens"].items():
            bank, address = item["bank"], item["address"]
            offset = cpu_to_offset(bank, address)
            image[offset:offset + SCREEN_SIZE] = bytes.fromhex(item["data"])
        return bytes(image)

    def readback(self, image: bytes) -> bytes:
        """Re-read the native structures from an image for equality checks."""
        other = PalRom.synthetic(image)
        return json.dumps(other.inventory()["configs"], sort_keys=True)


def self_test() -> None:
    """Build a minimal synthetic cartridge and verify the native round trip."""
    image = bytearray(HEADER + PRG_BANKS * BANK + 16 * 0x2000)
    image[:16] = b"NES\x1a" + bytes([8, 16, 0x10, 0x08, 0, 0, 0, 0, 1, 0, 0, 0])
    # Config pointer table: 51 entries, first one a config, one command.
    table = fixed_offset(STAGE_TABLE_CPU)
    image[table:table + 2] = CONFIG_CPU_BASE.to_bytes(2, "little")
    image[table + 2:table + 4] = (2).to_bytes(2, "little")
    config = bytearray(CONFIG_SIZE)
    config[0] = 15
    config[6] = 0
    config[7:11] = (0x9E6A).to_bytes(2, "little") + (0xA0AA).to_bytes(2, "little")
    config[11:17] = (0x8000).to_bytes(2, "little") + (0xA74C).to_bytes(2, "little") \
        + (0xA3F1).to_bytes(2, "little")
    config[19] = 3
    config[22:24] = (0xB11E).to_bytes(2, "little")
    offset = cpu_to_offset(CONFIG_BANK, CONFIG_CPU_BASE)
    image[offset:offset + CONFIG_SIZE] = config
    # One layout pair, one screen page, terminated streams.
    for pointer, payload in ((0x9E6A, bytes([1]) + bytes(63)),
                             (0xA0AA, bytes(64)),
                             (0xB11E, bytes(16))):
        target = cpu_to_offset(LEVEL_BANK, pointer)
        image[target:target + len(payload)] = payload
    for pointer in (0xA74C, 0xA3F1):
        image[cpu_to_offset(LEVEL_BANK, pointer)] = 0xFF
    image[HEADER + 0] = 0x00
    image[HEADER + 0x100] = 0x82
    page = cpu_to_offset(0, 0x8200)
    image[page:page + SCREEN_SIZE] = bytes([0x93]) * SCREEN_SIZE
    rom = PalRom.synthetic(bytes(image))
    inventory = rom.inventory()
    assert inventory["configs"]["47541"]["fields"]["music"] == 3, inventory["configs"]
    assert rom.repack(inventory) == bytes(image)
    changed = json.loads(json.dumps(inventory))
    changed["configs"]["47541"]["fields"]["music"] = 4
    patched = rom.repack(changed)
    assert PalRom.synthetic(patched).inventory()["configs"]["47541"]["fields"]["music"] == 4
    print("PASS: native config/layout/screen/stream extraction and lossless repack")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("self-test")
    inspect = sub.add_parser("inspect")
    inspect.add_argument("rom", type=Path)
    extract = sub.add_parser("extract")
    extract.add_argument("rom", type=Path)
    extract.add_argument("output", type=Path)
    roundtrip = sub.add_parser("roundtrip")
    roundtrip.add_argument("rom", type=Path)
    args = parser.parse_args()
    if args.command == "self-test":
        self_test()
        return
    data = args.rom.read_bytes()
    rom = PalRom(data)
    if args.command == "inspect":
        inventory = rom.inventory()
        summary = {
            "sha256": inventory["source_sha256"],
            "slots": len(inventory["slots"]),
            "configs": len(inventory["configs"]),
            "screens": len(inventory["screens"]),
            "layout_rows": len(rom.row_slots()),
            "layout_pairs": inventory["layout_pairs"],
        }
        print(json.dumps(summary, indent=2))
        return
    if args.command == "extract":
        if args.output.suffix.lower() != ".json":
            parser.error("use a .json output path")
        inventory = rom.inventory()
        args.output.write_text(json.dumps(inventory, indent=1) + "\n", encoding="utf-8")
        print(f"wrote {args.output} ({len(inventory['screens'])} screens)")
        return
    inventory = rom.inventory()
    rebuilt = rom.repack(inventory)
    if rebuilt != data:
        differing = sum(1 for left, right in zip(rebuilt, data) if left != right)
        raise SystemExit(f"FAIL: round trip differs in {differing} bytes")
    print("PASS: lossless extract/repack round trip on the exact PAL image")


if __name__ == "__main__":
    main()
