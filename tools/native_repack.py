#!/usr/bin/env python3
"""Repack an authored level into the native PAL level-0 slots (local ROM only).

This is the first step of the two-image architecture: the classic cartridge is
left untouched, while a private image replaces the native screens/layout of one
area.  The packer writes the authored terrain using the verified metatiles
(empty 0x93, solid 0xD3, platform 0xC0) into the existing native screen pages
and rewrites the area layout row.  It is deliberately conservative: only the
config spawn/start screen, the layout row and the referenced screen pages are
touched.

No ROM, extracted graphics or private image may be committed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from compile_level_blueprint import compile_blueprint
from native_stage_records import encode_screens
from restaurant_layout import first_stage, records

TABLE = 0x1DA56
BIAS = 0x4010
TERRAIN = {0: 0x93, 1: 0xD3, 2: 0xC0, 3: 0xA7}
LAYOUT_ROW = 2


def word(data, offset):
    return data[offset] | (data[offset + 1] << 8)


def page_for(data, screen_id):
    index = screen_id - 1
    low = data[0x10 + index]
    high = data[0x110 + index]
    bank = (high >> 6) & 3
    address = 0x8000 | ((high & 0x3F) << 8) | low
    return bank, address


def replace_streams(data, blueprint, slots, bindings):
    """Rewrite the area-0 object/prize streams for the packed layout cells."""
    if not bindings:
        return
    stage = first_stage(bytes(data))
    encoded = encode_screens(compile_blueprint(blueprint), slots, bindings)
    for stream, stride, key in (("objects", 3, "objects"), ("prizes", 2, "prizes")):
        offset = stage["pointers"][stream]
        original = records(bytes(data), offset, stride)
        kept = list(original)
        updated = sorted(kept + encoded[key], key=lambda row: row[0])
        if len(updated) > len(original):
            raise ValueError(f"{stream}: replacement exceeds the verified span")
        encoded_bytes = b"".join(bytes(row) for row in updated) + b"\xff"
        span = len(original) * stride + 1
        data[offset:offset + span] = encoded_bytes.ljust(span, b"\xff")


def pack(rom, blueprint, bindings=None):
    data = bytearray(rom)
    bundle = compile_blueprint(blueprint)
    if bundle["stage"] != "1-1":
        raise ValueError("The native slot experiment is bound to stage 1-1")
    screens = [bytes(TERRAIN[value] for value in bytes.fromhex(screen["terrain_hex"]))
               for screen in bundle["screens"]]
    config = word(data, TABLE) + 0x10
    layout_pointer = word(data, config + 7) + BIAS
    layout = bytearray(data[layout_pointer:layout_pointer + 64])
    ids = list(range(5, 5 + min(8, len(screens))))
    layout[LAYOUT_ROW * 8:LAYOUT_ROW * 8 + len(ids)] = bytes(ids)
    data[layout_pointer:layout_pointer + 64] = layout
    for screen_id, page in zip(ids, screens):
        bank, address = page_for(data, screen_id)
        offset = 0x10 + bank * 0x4000 + (address - 0x8000)
        data[offset:offset + 240] = page
    slots = {screen_id: (index, LAYOUT_ROW, index) for index, screen_id in enumerate(ids)}
    replace_streams(data, blueprint, slots, bindings)
    marker = next(m for s in blueprint["screens"] for m in s.get("markers", ())
                  if m["kind"] == "P")
    data[config + 2] = 0
    data[config + 3] = LAYOUT_ROW
    data[config + 4] = marker["x"] * 16 + 8
    data[config + 5] = (LAYOUT_ROW + 1) * 16 + 192
    return bytes(data), {"config": config, "layout": layout_pointer,
                         "screens": ids}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("blueprint", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--bindings", type=Path,
                        help='JSON {"b": ["objects", id], "e": ..., "*": ...}')
    args = parser.parse_args()
    if args.out.exists():
        raise SystemExit("Choose a new output path")
    blueprint = json.loads(args.blueprint.read_text(encoding="utf-8"))
    bindings = json.loads(args.bindings.read_text(encoding="utf-8")) if args.bindings else None
    output, plan = pack(args.rom.read_bytes(), blueprint, bindings)
    args.out.write_bytes(output)
    print(f"written {args.out} ({len(output)} bytes), plan {plan}")


if __name__ == "__main__":
    main()
