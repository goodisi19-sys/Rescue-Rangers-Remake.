#!/usr/bin/env python3
"""Independent stock actor 0x25/0x27 PAL-core differential (not a playthrough)."""
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path

from nes_core_smoke import run
from pal_level_mechanics import install_for_replay
from rom_patch import validate_rom

ACTORS = (0x25, 0x27)
SPAWN = (0x07, 0x2C)
CHECKPOINTS = ("700", "719", "750", "800")


def verify(core, rom):
    validate_rom(rom)
    observed = {}
    for native_id in (None, *ACTORS):
        rows = [] if native_id is None else [(*SPAWN, native_id)]
        cartridge = install_for_replay(rom, {"objects": rows, "prizes": []})
        ram_check = {}
        def observe(frame, ram):
            if frame in (700, 719, 750, 800):
                ram_check[str(frame)] = int(ram[0x40])
        with redirect_stdout(io.StringIO()):
            frames = run(core, cartridge, 950, False, True, observe_ram=observe)["frames"]
        if any(ram_check.get(f) != 4 for f in CHECKPOINTS):
            raise RuntimeError(f"{native_id}: expected original active gameplay state 4")
        observed[native_id] = frames
    control = observed[None]
    result = {}
    for native_id in ACTORS:
        frames = observed[native_id]
        if frames.keys() != control.keys():
            raise RuntimeError("Lost PAL visual checkpoints")
        if any(frames[k] != control[k] for k in ("100","200","300","400","500","600")):
            raise RuntimeError("Object changed menus or startup unexpectedly")
        changed = [f for f in CHECKPOINTS if frames[f] != control[f]]
        if len(changed) != len(CHECKPOINTS):
            raise RuntimeError(f"Native actor {native_id:#x} did not render distinctly")
        result[f"0x{native_id:02X}"] = {"real_pal_video_checkpoints_different": changed,
                                      "real_core_frames": 950, "input": "normal START, RIGHT, A",
                                      "scope": "one stock restaurant diagnostic; no combat claim"}
    if observed[ACTORS[0]]["719"] == observed[ACTORS[1]]["719"]:
        raise RuntimeError("Different native IDs produce identical diagnostic image")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom", type=Path)
    p.add_argument("core", type=Path)
    args = p.parse_args()
    print(json.dumps(verify(args.core, args.rom.read_bytes()), indent=2))


if __name__ == "__main__":
    main()
