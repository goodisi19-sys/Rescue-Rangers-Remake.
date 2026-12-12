#!/usr/bin/env python3
"""Compile authored levels into the original PAL engine's native data.

The campaign is placed in the *stock* cartridge data areas and driven by the
stock loader, completion routine and screen reader.  No 6502 byte is
rewritten: only the stage table, the 25-byte configs, layout/scroll rows,
object/prize streams and screen pages change.

Native capacities verified on the exact Europe PAL image:

* 51 stage-table slots in the fixed bank;
* 37 unique stock configs, leaving room for 51 sequential 25-byte records
  starting at $B9B5;
* 72 native layout rows (9 disjoint 64-byte layout/scroll pairs x 8 rows);
* screen IDs 14..134 are the 121 stock level pages in banks 0-1 that are safe
  to overwrite (IDs 1-13 stay reserved for the intro);
* $BF2E is 0xFF padding used as the shared empty stream terminator.
"""
from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

from compile_campaign import build as compile_campaign
from compile_level_blueprint import compile_blueprint
from inspect_pal_music import CONFIG_SIZE, MUSIC_INDEX, inspect_music
from native_repack import build_native_pages, page_for
from pal_campaign_layout import bind_stage_layout, build_horizontal_row
from pal_collision_profile import EMPTY
from pal_engine import (
    CONFIG_BANK, CONFIG_CPU_BASE, FREE_FF_CPU, LEVEL_BANK, PAL_SHA256,
    ROW_WIDTH, STAGE_TABLE_CPU, STAGE_TABLE_ENTRIES, EngineError, PalRom,
    cpu_to_offset, fixed_offset, sha256,
)
from restaurant_layout import first_stage
from stock_music import load_profile

FIRST_SCREEN_ID = 14
MAX_SCREEN_ID = 134
LAST_FLAGS = 0xE5
EMPTY_STREAM = FREE_FF_CPU
BANK3_BIAS = 0x4010
STREAM_BASE = 0xA3F1          # stock object-stream area, unused by the new campaign
EXIT_OBJECT = 33
DOOR_TILE = 0xD8
SOLID_TILE = 0xD3


@dataclass(frozen=True)
class Segment:
    stage: str
    row: int
    screens: list[str]
    start: tuple[int, int]
    spawn: tuple[int, int]
    layout_table: int
    scroll_table: int
    y: int
    config_pointer: int
    music: int

    def record(self) -> dict:
        return {
            "stage": self.stage, "row": self.row, "screens": self.screens,
            "start": list(self.start), "spawn": list(self.spawn),
            "layout": self.layout_table, "scroll": self.scroll_table,
            "y": self.y, "config": self.config_pointer, "music": self.music,
        }


def _write(image: bytearray, bank: int, cpu: int, data: bytes,
           spans: list[tuple[int, int]]) -> None:
    offset = cpu_to_offset(bank, cpu)
    if offset + len(data) > len(image):
        raise EngineError(f"write at ${cpu:04X} exceeds the image")
    image[offset:offset + len(data)] = data
    spans.append((offset, offset + len(data)))


def _fix_bounds(image: bytearray, cpu: int, data: bytes,
                spans: list[tuple[int, int]]) -> None:
    offset = fixed_offset(cpu)
    image[offset:offset + len(data)] = data
    spans.append((offset, offset + len(data)))


def _patch_file(image: bytearray, offset: int, data: bytes,
                spans: list[tuple[int, int]]) -> None:
    image[offset:offset + len(data)] = data
    spans.append((offset, offset + len(data)))


def _spawn(screen: dict) -> tuple[int, int]:
    marker = next((item for item in screen["markers"] if item["kind"] == "P"), None)
    if marker is not None:
        return marker["x"] * 16 + 8, (marker["y"] + 1) * 16
    data = bytes.fromhex(screen["terrain_hex"])
    for y in range(13, 1, -1):
        for x in range(1, 15):
            if (data[y * 16 + x] in (1, 2)
                    and data[(y - 1) * 16 + x] == data[(y - 2) * 16 + x] == 0):
                return x * 16 + 8, y * 16
    raise EngineError(f"{screen['id']}: no spawn cell")


def _assign_screen_ids(bundles: dict[str, dict],
                       order: list[str]) -> dict[str, dict[str, int]]:
    mapping = {}
    cursor = FIRST_SCREEN_ID
    for stage in order:
        screens = [screen["id"] for screen in bundles[stage]["screens"]]
        mapping[stage] = {name: cursor + index for index, name in enumerate(screens)}
        cursor += len(screens)
    if cursor - 1 > MAX_SCREEN_ID:
        raise EngineError(
            f"{cursor - FIRST_SCREEN_ID} screens need IDs up to {cursor - 1}; "
            f"only {MAX_SCREEN_ID - FIRST_SCREEN_ID + 1} safe stock pages exist")
    return mapping


def _music_bytes(source: bytes, campaign: dict) -> dict[str, int]:
    stock = inspect_music(source)
    profile, _ = load_profile()
    return {stage: stock[profile[campaign["stages"][stage]["assignments"]["music"]]]["music_byte"]
            for stage in campaign["order"]}


def _check_spans_are_data(source: bytes, image: bytes,
                          spans: list[tuple[int, int]]) -> None:
    """Every changed byte must lie inside a declared native data span."""
    allowed = bytearray(len(source))
    for start, end in spans:
        allowed[start:end] = b"\x01" * (end - start)
    for index, (before, after) in enumerate(zip(source, image)):
        if before != after and not allowed[index]:
            raise EngineError(f"unexpected code byte change at file ${index:#x}")


def _stamp_exit_alcove(page: bytearray) -> None:
    """Author a reachable native door alcove in the terminal screen page.

    The real-PAL diagnostic showed that the type-33 actor only advances the
    step when the stock terminal door metatiles are present.  Rows 10-12 form
    a three-step climb at the right edge; the actor sits on the top step.
    """
    if len(page) != 240:
        raise EngineError("screen page must be 240 bytes")
    for x in range(12, 16):
        page[10 * 16 + x] = DOOR_TILE
        page[11 * 16 + x] = SOLID_TILE
    for x in range(10, 16):
        page[12 * 16 + x] = SOLID_TILE


def _exit_page_offset(source: bytes, screen_id: int) -> int:
    bank, address = page_for(source, screen_id)
    return cpu_to_offset(bank, address)


def install_campaign(source: bytes, blueprints: list[dict]) -> tuple[bytes, dict]:
    """Install all authored stages into the stock data banks."""
    if sha256(source) != PAL_SHA256:
        raise EngineError("wrong ROM revision")
    catalog, campaign = compile_campaign(blueprints, blueprints[0]["stage"])
    bundles = {stage: compile_blueprint(item)
               for stage, item in zip(campaign["order"], blueprints)}
    screen_ids = _assign_screen_ids(bundles, campaign["order"])
    music = _music_bytes(source, campaign)
    slots = PalRom.synthetic(source).row_slots()
    base_config = first_stage(source)["config"]
    template = source[base_config:base_config + CONFIG_SIZE]
    segments: list[Segment] = []
    pages: dict[int, bytes] = {}
    row_bytes: dict[tuple[int, int], bytes] = {}
    for stage in campaign["order"]:
        bundle = bundles[stage]
        rows, _transitions = bind_stage_layout(campaign["stages"][stage],
                                               screen_ids[stage])
        for index, row in enumerate(rows):
            if len(segments) >= len(slots):
                raise EngineError("campaign exceeds the 72 native layout rows")
            slot = slots[len(segments)]
            names = list(row.slots)
            built = build_horizontal_row(names, screen_ids[stage],
                                         origin=(0, slot.y))
            row_bytes[(slot.layout, slot.y)] = \
                built.layout[slot.y * ROW_WIDTH:(slot.y + 1) * ROW_WIDTH]
            row_bytes[(slot.scroll, slot.y)] = \
                built.scroll[slot.y * ROW_WIDTH:(slot.y + 1) * ROW_WIDTH]
            pages.update(build_native_pages(
                source, bundle, {name: screen_ids[stage][name] for name in names},
                hazard_tile=EMPTY))
            spawn = _spawn(next(screen for screen in bundle["screens"]
                                if screen["id"] == names[0]))
            segments.append(Segment(
                stage=stage, row=index, screens=names, start=(0, slot.y),
                spawn=spawn, layout_table=slot.layout,
                scroll_table=slot.scroll, y=slot.y,
                config_pointer=CONFIG_CPU_BASE + CONFIG_SIZE * len(segments),
                music=music[stage]))
    if segments[-1].config_pointer + CONFIG_SIZE > 0xBF00:
        raise EngineError("compiled configs exceed the native config window")
    image = bytearray(source)
    spans: list[tuple[int, int]] = []
    if source[cpu_to_offset(LEVEL_BANK, EMPTY_STREAM)] != 0xFF:
        raise EngineError("the verified 0xFF stream padding is occupied")
    # Per-segment terminal actor streams, placed in the now-unused stock
    # object-stream area.  Each record is (cellX, cellY, 33) + $FF.
    streams: dict[int, tuple[int, list[int]]] = {}
    for index, segment in enumerate(segments):
        if index == len(segments) - 1:
            continue
        column = len(segment.screens) - 1
        record = ((column * 16 + 14) | ((segment.y * 16 + 10) << 8)
                  | (EXIT_OBJECT << 16))
        pointer = STREAM_BASE + index * 4
        streams[offset := cpu_to_offset(LEVEL_BANK, pointer)] = (pointer, [record])
        screen_id = screen_ids[segment.stage][segment.screens[-1]]
        page_offset = _exit_page_offset(source, screen_id)
        page = bytearray(pages[page_offset])
        _stamp_exit_alcove(page)
        pages[page_offset] = bytes(page)
    for index, segment in enumerate(segments):
        raw = bytearray(template)
        raw[2:6] = bytes((*segment.start, *segment.spawn))
        raw[6] = LAST_FLAGS if index == len(segments) - 1 else 0
        raw[7:11] = (segment.layout_table.to_bytes(2, "little")
                     + segment.scroll_table.to_bytes(2, "little"))
        if index in streams:
            pointer = streams[STREAM_BASE + index * 4][0]
            raw[13:17] = (EMPTY_STREAM.to_bytes(2, "little")
                          + pointer.to_bytes(2, "little"))
        else:
            raw[13:17] = EMPTY_STREAM.to_bytes(2, "little") * 2
        raw[MUSIC_INDEX] = segment.music
        _write(image, CONFIG_BANK, segment.config_pointer, bytes(raw), spans)
    for offset, (_pointer, records) in streams.items():
        payload = b"".join(value.to_bytes(3, "little") for value in records) + b"\xff"
        _patch_file(image, offset, payload, spans)
    for (table, y), data in row_bytes.items():
        _write(image, LEVEL_BANK, table + y * ROW_WIDTH, data, spans)
    entries = b"".join(
        segments[min(index, len(segments) - 1)].config_pointer.to_bytes(2, "little")
        for index in range(STAGE_TABLE_ENTRIES))
    _fix_bounds(image, STAGE_TABLE_CPU, entries, spans)
    for offset, page in pages.items():
        _patch_file(image, offset, page, spans)
    _check_spans_are_data(source, bytes(image), spans)
    manifest = {
        "format": "cnrr2-pal-campaign-v1",
        "source_sha256": sha256(source),
        "output_sha256": sha256(bytes(image)),
        "segments": [segment.record() for segment in segments],
        "stages": {stage: sum(1 for segment in segments if segment.stage == stage)
                   for stage in campaign["order"]},
        "screens": len(pages),
        "screen_ids": screen_ids,
        "layout_rows_used": len(segments),
        "layout_rows_available": len(slots),
        "code_bytes_changed": 0,
        "changed_spans": [[start, end] for start, end in spans],
        "empty_streams": EMPTY_STREAM,
        "warning": "object and prize streams are empty until native streams are bound",
    }
    return bytes(image), manifest


def install_experimental(source: bytes, blueprint: dict,
                         screens: int = 3) -> tuple[bytes, dict]:
    """Install one authored row into the stock 1-1 slot for real PAL testing."""
    if sha256(source) != PAL_SHA256:
        raise EngineError("wrong ROM revision")
    if not 1 <= screens <= 8:
        raise EngineError("select 1..8 screens")
    bundle = compile_blueprint(blueprint)
    stage = first_stage(source)
    authored = {screen["id"]: screen for screen in bundle["screens"]}
    full_ids = {name: FIRST_SCREEN_ID + index for index, name in enumerate(authored)}
    rows, transitions = bind_stage_layout(
        {"screens": list(authored), "links": bundle["links"]}, full_ids)
    ordered = list(rows[0].slots)[:screens]
    if len(ordered) != screens:
        raise EngineError("requested screens exceed the first authored row")
    screen_ids = {name: full_ids[name] for name in ordered}
    origin = (0, 2)
    row = build_horizontal_row(ordered, screen_ids, origin=origin)
    pages = build_native_pages(source, bundle, screen_ids, hazard_tile=EMPTY)
    term_id = screen_ids[ordered[-1]]
    term_page = _exit_page_offset(source, term_id)
    page = bytearray(pages[term_page])
    _stamp_exit_alcove(page)
    pages[term_page] = bytes(page)
    terminal_record = ((len(ordered) - 1) * 16 + 14) | ((origin[1] * 16 + 10) << 8) | (EXIT_OBJECT << 16)
    stream_pointer = STREAM_BASE
    stream_offset = cpu_to_offset(LEVEL_BANK, stream_pointer)
    spawn = _spawn(authored[ordered[0]])
    config_cpu = stage["config"] - 0x10
    layout_cpu = stage["pointers"]["layout"] - BANK3_BIAS
    scroll_cpu = stage["pointers"]["scroll"] - BANK3_BIAS
    image = bytearray(source)
    spans: list[tuple[int, int]] = []
    config_offset = cpu_to_offset(CONFIG_BANK, config_cpu)
    raw = bytearray(source[config_offset:config_offset + CONFIG_SIZE])
    raw[2:6] = bytes((*origin, *spawn))
    raw[6] = 0
    raw[7:11] = (layout_cpu.to_bytes(2, "little")
                 + scroll_cpu.to_bytes(2, "little"))
    raw[13:17] = (EMPTY_STREAM.to_bytes(2, "little")
                  + stream_pointer.to_bytes(2, "little"))
    _write(image, CONFIG_BANK, config_cpu, bytes(raw), spans)
    _patch_file(image, stream_offset, terminal_record.to_bytes(3, "little") + b"\xff", spans)
    _write(image, LEVEL_BANK, layout_cpu, row.layout, spans)
    _write(image, LEVEL_BANK, scroll_cpu, row.scroll, spans)
    for offset, page in pages.items():
        _patch_file(image, offset, page, spans)
    _check_spans_are_data(source, bytes(image), spans)
    manifest = {
        "format": "cnrr2-pal-experiment-v1",
        "source_sha256": sha256(source),
        "output_sha256": sha256(bytes(image)),
        "stage": blueprint["stage"],
        "screens": ordered,
        "screen_ids": screen_ids,
        "spawn": list(spawn),
        "config": config_cpu,
        "layout": layout_cpu,
        "scroll": scroll_cpu,
        "transitions_not_installed": transitions,
        "exit_object": EXIT_OBJECT,
        "code_bytes_changed": 0,
        "changed_spans": spans,
    }
    return bytes(image), manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    campaign = sub.add_parser("campaign")
    campaign.add_argument("rom", type=Path)
    campaign.add_argument("blueprints", nargs="+", type=Path)
    campaign.add_argument("--out", type=Path, required=True)
    experiment = sub.add_parser("experiment")
    experiment.add_argument("rom", type=Path)
    experiment.add_argument("blueprint", type=Path)
    experiment.add_argument("--screens", type=int, default=3)
    experiment.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    source = args.rom.read_bytes()
    if args.command == "experiment":
        blueprint = json.loads(args.blueprint.read_text(encoding="utf-8"))
        image, manifest = install_experimental(source, blueprint, args.screens)
        summary = {"screens": manifest["screens"], "ids": manifest["screen_ids"]}
    else:
        blueprints = [json.loads(path.read_text(encoding="utf-8"))
                      for path in args.blueprints]
        image, manifest = install_campaign(source, blueprints)
        summary = {"segments": len(manifest["segments"]),
                   "screens": manifest["screens"],
                   "stages": manifest["stages"]}
    if args.out.exists():
        raise SystemExit(f"refusing to overwrite {args.out}")
    args.out.write_bytes(image)
    manifest_path = args.out.with_suffix(".json")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({**summary, "output_sha256": manifest["output_sha256"]},
                     ensure_ascii=False))
    print(f"wrote {args.out} and {manifest_path}")


if __name__ == "__main__":
    main()
