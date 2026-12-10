#!/usr/bin/env python3
"""Exercise the combined PAL selector, banked geometry and native streams."""
import argparse
import json
from pathlib import Path

from inspect_pal_music import CONFIG_SIZE
from nes_core_smoke import run
from pal_campaign_entry import build_entry
from pal_level_mechanics import STREAMS, encode_route, install_for_replay
from probe_runtime_screen import make_probe
from restaurant_layout import first_stage, records
from restaurant_screens import screen_offset


def build_prefix(source, blueprint, bindings, terrain):
    stage = first_stage(source)
    slots = {"S01": (0, 2, 0), "S02": (1, 2, 1)}
    authored = encode_route(blueprint, slots, bindings, {})
    original = {
        stream: records(source, stage["pointers"][stream], definition[1])
        for stream, definition in STREAMS.items()
    }
    streams = {
        "objects": authored["objects"] + [
            row for row in original["objects"] if (row[0] >> 4, row[1] >> 4) not in {(0, 2), (1, 2)}
        ],
        "prizes": authored["prizes"] + [row for row in original["prizes"] if row[0] >> 4 not in {0, 1}],
    }
    relocated = install_for_replay(source, streams)
    offset = stage["config"]
    config = relocated[offset:offset + CONFIG_SIZE]
    cartridge = bytearray(make_probe(source, terrain))
    for stream, (_, stride) in STREAMS.items():
        dest = first_stage(relocated)["pointers"][stream]
        size = len(streams[stream]) * stride + 1
        cartridge[dest:dest + size] = relocated[dest:dest + size]
    combined = build_entry(source, [config], cartridge=bytes(cartridge))
    pos = screen_offset(6)
    direct = relocated[:pos] + terrain + relocated[pos + len(terrain):]
    return combined, direct


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("core", type=Path)
    parser.add_argument("blueprint", type=Path)
    parser.add_argument("bindings", type=Path)
    parser.add_argument("terrain", type=Path)
    args = parser.parse_args()
    combined, reference = build_prefix(
        args.rom.read_bytes(),
        json.loads(args.blueprint.read_text(encoding="utf-8")),
        json.loads(args.bindings.read_text(encoding="utf-8")),
        args.terrain.read_bytes(),
    )
    expected = run(args.core, reference, 1250, False, True)["frames"]
    observed = run(args.core, combined, 1250, False, True)["frames"]
    if not expected or expected != observed:
        changed = [frame for frame, snapshot in expected.items() if observed.get(frame) != snapshot]
        raise RuntimeError(f"Integrated PAL replay diverged at {changed}")
    print(f"PASS: selector, banked map and native streams matched {len(expected)} PAL checkpoints")


if __name__ == "__main__":
    main()
