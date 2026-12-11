#!/usr/bin/env python3
"""Build a guarded private PAL cartridge for one authored Bakery segment.

The reference cartridge stays immutable. Other authored segments require
their own native configurations and runtime dispatch.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from compile_level_blueprint import compile_blueprint
from native_stage_records import encode_screens
from pal_campaign_layout import bind_stage_layout, build_horizontal_row
from pal_collision_profile import PROBE_TILES
from pal_level_mechanics import install_for_replay
from restaurant_layout import first_stage, read_range
from rom_patch import validate_rom

LAYOUT_ORIGIN = (0, 2)
PAGE_SIZE = 240


def page_for(data, screen_id):
    """Resolve the one-based screen byte through the PAL pointer tables."""
    if type(screen_id) is not int or not 1 <= screen_id <= 255:
        raise ValueError("A native layout screen ID must be in 1–255")
    index = screen_id - 1
    low = data[0x10 + index]
    high = data[0x110 + index]
    bank = high >> 6
    address = 0x8000 | ((high & 0x3F) << 8) | low
    if address + PAGE_SIZE > 0xC000:
        raise ValueError(f"Native screen {screen_id} crosses a PRG bank boundary")
    return bank, address


def build_native_pages(rom, bundle, screen_ids, *, hazard_tile=None):
    """Map authored screens to their verified native page offsets and bytes."""
    if hazard_tile is not None and (type(hazard_tile) is not int or not 0 <= hazard_tile <= 255):
        raise ValueError("Expected a byte for the explicit hazard profile")
    authored = {screen["id"]: screen for screen in bundle["screens"]}
    if not screen_ids or screen_ids.keys() - authored.keys():
        raise ValueError("Missing or unknown authored screen page bindings")
    terrain = {
        bundle["terrain_codes"][symbol]: tile
        for symbol, (tile, _) in PROBE_TILES.items()
    }
    if hazard_tile is not None:
        terrain[bundle["terrain_codes"]["~"]] = hazard_tile
    pages = {}
    for screen, native_id in screen_ids.items():
        bank, address = page_for(rom, native_id)
        offset = 0x10 + bank * 0x4000 + address - 0x8000
        if any(abs(offset - other) < PAGE_SIZE for other in pages):
            raise ValueError(f"{screen}: native screen pages overlap")
        read_range(rom, offset, PAGE_SIZE)
        try:
            pages[offset] = bytes(terrain[value] for value in bytes.fromhex(authored[screen]["terrain_hex"]))
        except KeyError as error:
            raise ValueError(f"{screen}: terrain code {error.args[0]} has no native collision binding") from error
    return pages


def pack(rom, blueprint, bindings=None, *, screens=3, hazard_tile=None):
    validate_rom(rom)
    bundle = compile_blueprint(blueprint)
    if bundle["stage"] != "1-1":
        raise ValueError("The native slot experiment is bound to stage 1-1")
    if type(screens) is not int or not 1 <= screens <= 8:
        raise ValueError("Select 1–8 screens in the first native row")

    authored = {screen["id"]: screen for screen in bundle["screens"]}
    screen_ids = {name: index for index, name in enumerate(authored, start=5)}
    rows, transitions = bind_stage_layout(
        {"screens": list(authored), "links": bundle["links"]}, screen_ids, LAYOUT_ORIGIN,
    )
    ordered = list(rows[0].slots)[:screens]
    if len(ordered) != screens:
        raise ValueError("Requested screens exceed the first authored native row")
    native = build_horizontal_row(ordered, screen_ids, LAYOUT_ORIGIN)
    stage = first_stage(rom)
    pages = build_native_pages(
        rom, bundle, {screen: screen_ids[screen] for screen in ordered}, hazard_tile=hazard_tile,
    )

    streams = (
        encode_screens(bundle, native.slots, bindings, include_events=True)
        if bindings is not None else {"objects": [], "prizes": []}
    )
    data = bytearray(install_for_replay(rom, streams))
    for offset, page in pages.items():
        data[offset:offset + PAGE_SIZE] = page
    for name in ("layout", "scroll"):
        pointer = stage["pointers"][name]
        data[pointer:pointer + 64] = getattr(native, name)

    marker = next(marker for marker in authored[ordered[0]]["markers"] if marker["kind"] == "P")
    config = stage["config"]
    data[config + 2:config + 6] = bytes(
        (*LAYOUT_ORIGIN, marker["x"] * 16 + 8, (marker["y"] + 1) * 16)
    )
    return bytes(data), {
        "config": config,
        "layout": stage["pointers"]["layout"],
        "screens": {screen: screen_ids[screen] for screen in ordered},
        "native_records": {name: len(records) for name, records in streams.items()},
        "transitions_requiring_dispatch": transitions,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("blueprint", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--screens", type=int, default=3)
    parser.add_argument("--hazard-tile", type=lambda value: int(value, 0))
    parser.add_argument("--bindings", type=Path, help="Local JSON mapping placement markers to stream and ID")
    args = parser.parse_args()
    try:
        blueprint = json.loads(args.blueprint.read_text(encoding="utf-8"))
        bindings = json.loads(args.bindings.read_text(encoding="utf-8")) if args.bindings else None
        output, plan = pack(args.rom.read_bytes(), blueprint, bindings, screens=args.screens,
                            hazard_tile=args.hazard_tile)
        with args.out.open("xb") as file:
            file.write(output)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(plan))


if __name__ == "__main__":
    main()
