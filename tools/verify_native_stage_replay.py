#!/usr/bin/env python3
"""Verify PAL object and prize visibility independently on an identical map.

Run locally with the supported Europe ROM, a Nestopia libretro core and
a compiled 240-byte S02 terrain payload. No ROM or frame pixels are written.
"""

import argparse
from contextlib import redirect_stdout
import hashlib
import json
from pathlib import Path
import sys

from compile_level_blueprint import compile_blueprint
from native_stage_records import replace_first_stage_slot
from nes_core_smoke import run
from probe_runtime_screen import make_probe
from restaurant_screens import screen_offset


STREAMS = ("objects", "prizes")


def screen_with_kinds(bundle, screen_id, kinds):
    screen = next((entry for entry in bundle["screens"] if entry["id"] == screen_id), None)
    if screen is None:
        raise ValueError(f"{screen_id}: missing screen in blueprint")
    subset = [marker for marker in screen["markers"] if marker["kind"] in kinds]
    return {"screens": [dict(screen, markers=subset)]}


def differences(left, right):
    if left.keys() != right.keys() or not left:
        raise RuntimeError("Missing or inconsistent emulator checkpoints")
    return [int(frame) for frame in left if left[frame] != right[frame]]


def verify(core, rom, terrain, bundle, bindings, screen):
    banked_geometry = make_probe(rom, terrain)
    offset = screen_offset(6)
    kinds = {stream: {kind for kind, binding in bindings.items() if binding[0] == stream} for stream in STREAMS}

    def frames(cartridge):
        return run(core, cartridge, 1250, False, True)["frames"]

    empty = screen_with_kinds(bundle, screen, set())
    reference = frames(replace_first_stage_slot(rom, empty, screen, bindings, banked_geometry))
    streams = {}
    for stream in STREAMS:
        case = screen_with_kinds(bundle, screen, kinds[stream])
        if not case["screens"][0]["markers"]:
            raise ValueError(f"{screen}: no {stream} markers with provided bindings")
        direct = replace_first_stage_slot(rom, case, screen, bindings)
        direct = direct[:offset] + terrain + direct[offset + len(terrain):]
        banked = replace_first_stage_slot(rom, case, screen, bindings, banked_geometry)
        observed = frames(banked)
        drift = differences(frames(direct), observed)
        if drift:
            raise RuntimeError(f"{stream}: banked replay diverged from direct replay at {drift}")
        changed = differences(reference, observed)
        if not changed:
            raise RuntimeError(f"{stream}: replay rendered no difference without the stream")
        streams[stream] = {"matching_checkpoints": len(observed), "changed_checkpoints": changed}

    return {
        "screen": screen,
        "rom_sha256": hashlib.sha256(rom).hexdigest(),
        "core_sha256": hashlib.sha256(core.read_bytes()).hexdigest(),
        "terrain_sha256": hashlib.sha256(terrain).hexdigest(),
        "streams": streams,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--core", required=True, type=Path)
    parser.add_argument("--terrain", required=True, type=Path)
    parser.add_argument("--bindings", required=True, type=Path)
    parser.add_argument("--blueprint", required=True, type=Path)
    parser.add_argument("--screen", default="S02")
    args = parser.parse_args()
    bundle = compile_blueprint(json.loads(args.blueprint.read_text(encoding="utf-8")))
    bindings = json.loads(args.bindings.read_text(encoding="utf-8"))
    with redirect_stdout(sys.stderr):
        report = verify(args.core, args.rom.read_bytes(), args.terrain.read_bytes(), bundle, bindings, args.screen)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
