#!/usr/bin/env python3
"""Exercise the combined PAL selector, banked geometry and native streams."""
import argparse
import json
from pathlib import Path

from inspect_pal_music import CONFIG_SIZE
from nes_core_smoke import run
from pal_campaign_entry import build_entry
from pal_gameplay_replay import verify
from pal_level_mechanics import STREAMS, encode_route, install_for_replay
from probe_runtime_screen import make_probe
from restaurant_layout import first_stage, records
from restaurant_screens import screen_offset
from rom_patch import digest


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


def verify_prefix_input(core, cartridge):
    """Require spawn, jump under controller input, and native camera scroll."""
    inputs = [{"start": frame, "stop": frame + 12, "buttons": ["START"]}
              for frame in range(180, 640, 90)]
    for frame in range(730, 925, 55):
        inputs.extend((
            {"start": frame, "stop": frame + 27, "buttons": ["RIGHT", "A"]},
            {"start": frame + 27, "stop": min(frame + 55, 950), "buttons": ["RIGHT"]},
        ))
    scenario = {
        "frames": 950,
        "rom_sha256": digest(cartridge),
        "input": inputs,
        "milestones": [
            {"name": "spawn", "start": 700, "stop": 730,
             "ram": {"40": 4, "72": 0, "73": 0, "c0": 24, "c2": 192}},
            {"name": "jump and move", "start": 740, "stop": 765, "ram": {"c0": 64, "c2": 125}},
            {"name": "camera advanced", "start": 825, "stop": 875, "ram": {"82": 25, "83": 32}},
        ],
    }
    return verify(core, cartridge, scenario)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("core", type=Path)
    parser.add_argument("blueprint", type=Path)
    parser.add_argument("bindings", type=Path)
    parser.add_argument("terrain", type=Path)
    parser.add_argument("--state-replay", action="store_true", help="Check RAM with the verified restaurant tile profile")
    args = parser.parse_args()
    combined, reference = build_prefix(
        args.rom.read_bytes(),
        json.loads(args.blueprint.read_text(encoding="utf-8")),
        json.loads(args.bindings.read_text(encoding="utf-8")),
        args.terrain.read_bytes(),
    )
    if args.state_replay:
        print(json.dumps(verify_prefix_input(args.core, combined), ensure_ascii=False))
        return
    expected = run(args.core, reference, 1250, False, True)["frames"]
    observed = run(args.core, combined, 1250, False, True)["frames"]
    if not expected or expected != observed:
        changed = [frame for frame, snapshot in expected.items() if observed.get(frame) != snapshot]
        raise RuntimeError(f"Integrated PAL replay diverged at {changed}")
    print(f"PASS: selector, banked map and native streams matched {len(expected)} PAL checkpoints")


if __name__ == "__main__":
    main()
