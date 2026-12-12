#!/usr/bin/env python3
"""Fail-closed adapter for the *original* PAL bonus-room configurations.

This worker-owned module never allocates PRG/CHR/WRAM, patches a ROM or
installs a hook. The runtime owner may use the returned 25-byte native configs
only after ensuring the original room's data are still addressable. Stock
bonus scenes are NOT equivalent to an authored one-screen room with cue 1C.

The local original ROM must be passed by the caller. Nothing extracted is
written or printed. Result and errors contain offsets/counts, not payloads.
"""
from __future__ import annotations

from inspect_pal_music import CONFIG_SIZE, MUSIC_INDEX
from music_stock_rooms import BONUS_SLOTS, stock_config
from restaurant_layout import BANK_BIAS, records
from rom_patch import validate_rom

# Confirmed original PAL routes: red-ball basketball and choose-a-box room.
ROOM_SLOTS = {"red_ball": BONUS_SLOTS[0], "choose_box": BONUS_SLOTS[1]}
NATIVE_BONUS_MUSIC = 0x1C
# Native in-config pointers, not new PRG allocations.
TABLES = (("layout", 7, 64), ("scroll", 9, 64),
          ("blocks", 11, 0x440), ("palette", 22, 16))
STREAMS = (("prizes", 13, 2), ("objects", 15, 3))


class StockBonusError(ValueError):
    """The native room cannot be safely rebound or its inputs were modified."""


def _get_room(source: bytes, room: str) -> bytes:
    if room not in ROOM_SLOTS:
        raise StockBonusError(f"Unknown stock bonus room: {room!r}")
    validate_rom(source)
    config = stock_config(source, ROOM_SLOTS[room])
    if len(config) != CONFIG_SIZE or config[MUSIC_INDEX] != NATIVE_BONUS_MUSIC:
        raise StockBonusError(f"{room}: original music/config contract changed")
    if not (config[2] < 8 and config[3] < 8):
        raise StockBonusError(f"{room}: invalid native camera position")
    return config


def dependencies(source: bytes, room: str) -> dict[str, tuple[int, int]]:
    """Return original file-offset ranges needed by this room, no game bytes."""
    config = _get_room(source, room)
    spans = {}
    for key, index, length in TABLES:
        offset = int.from_bytes(config[index:index + 2], "little") + BANK_BIAS
        if offset < 16 or offset + length > len(source):
            raise StockBonusError(f"{room}: {key} pointer out of original PRG")
        spans[key] = (offset, offset + length)
    for key, index, stride in STREAMS:
        offset = int.from_bytes(config[index:index + 2], "little") + BANK_BIAS
        if offset < 16 or offset >= len(source):
            raise StockBonusError(f"{room}: {key} pointer outside original PRG")
        try:
            entries = records(source, offset, stride)
        except ValueError as exc:
            raise StockBonusError(f"{room}: unterminated {key} records") from exc
        spans[key] = (offset, offset + stride * len(entries) + 1)
    return spans


def check_preserved(source: bytes, cartridge: bytes, room: str) -> dict:
    """Refuse to bind a stock room if expanded cartridge replaced its data.

    This checks the original PRG ranges and all original CHR pages; the
    cartridge must have 16 PRG banks and original 128 KiB CHR. It does not
    prove that the *current* mapper and gameplay hook select those resources.
    """
    spans = dependencies(source, room)
    original_chr = 16 + 8 * 0x4000
    expanded_chr = 16 + 16 * 0x4000
    if (len(cartridge) != expanded_chr + len(source) - original_chr
            or cartridge[4] != 16 or cartridge[5] != source[5]):
        raise StockBonusError("Expected the approved 16-bank expanded PAL cartridge")
    if cartridge[expanded_chr:] != source[original_chr:]:
        raise StockBonusError(f"{room}: original CHR data was modified")
    broken = {}
    for name, (start, end) in spans.items():
        changes = sum(a != b for a, b in zip(source[start:end], cartridge[start:end]))
        if changes:
            broken[name] = {"offset": hex(start), "modified_bytes": changes}
    if broken:
        raise StockBonusError(f"{room}: stock resources overwritten: {broken}")
    return {"room": room, "stock_slot": ROOM_SLOTS[room],
            "music": NATIVE_BONUS_MUSIC, "protected_streams": sorted(spans),
            "status": "original bytes preserved; runtime execution not proved"}


def bind_config(source: bytes, configs: bytes, segments: list[dict],
                step: int, room: str, *, cartridge: bytes | None = None) -> bytes:
    """Install original 25-byte room metadata into *config records only*.

    Seven expansion metadata bytes (flags/stage/step) remain unchanged. No
    cross-bank hooks or resources are allocated. For private PAL installations
    pass cartridge to enforce the original-data preservation guard first.
    """
    config = _get_room(source, room)
    if type(step) is not int or not 0 <= step < len(segments):
        raise StockBonusError("Requested step is not a campaign segment")
    if len(configs) != 32 * len(segments):
        raise StockBonusError("Unexpected 32-byte expansion config table")
    segment = segments[step]
    if segment.get("kind") != "bonus" or segment.get("step") != step:
        raise StockBonusError("Stock bonus can only replace an indexed bonus segment")
    if cartridge is not None:
        check_preserved(source, cartridge, room)
    out = bytearray(configs)
    offset = step * 32
    out[offset:offset + CONFIG_SIZE] = config
    if out[offset + CONFIG_SIZE:offset + 32] != configs[offset + CONFIG_SIZE:offset + 32]:
        raise AssertionError("Expansion step metadata was overwritten")
    return bytes(out)
