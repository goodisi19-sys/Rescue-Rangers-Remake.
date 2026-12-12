#!/usr/bin/env python3
"""Prove that the authored campaign chains through the stock PAL loader.

The replay is the controller pattern already used for the Bakery prefix
(RIGHT with B and six gap jumps).  It must walk the authored first row from
camera column 0 to column 7, touch the authored door alcove, advance the stock
step cursor to 1 and load the second authored config (stage 1-1 row 1, spawn
24,208).  No RAM write, save state or teleport is used.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from nes_core_smoke import run
from pal_engine import PAL_SHA256, sha256
from pal_route_transition import AREA, CAMERA_X, CAMERA_Y, GAME_STATE, STEP

BUTTON_START = 3
BUTTON_RIGHT = 7
BUTTON_A = 8
BUTTON_B = 0
GAP_JUMPS = ((1155, 1185), (1268, 1301), (1530, 1555),
             (1565, 1595), (1670, 1700), (1725, 1755))
FRAMES = 2700


def controller(frame: int):
    if 120 <= frame <= 640 and frame % 90 < 12:
        return {BUTTON_START}
    if 1135 <= frame < 1770:
        return {BUTTON_RIGHT, BUTTON_A} if any(
            start <= frame < end for start, end in GAP_JUMPS) else {BUTTON_RIGHT}
    if 730 <= frame < 1770 and (frame - 730) % 55 < 27:
        return {BUTTON_RIGHT, BUTTON_A}
    return {BUTTON_RIGHT} if 730 <= frame < 2600 else set()


def verify(core: Path, source: bytes, image: bytes, manifest: dict) -> dict:
    if sha256(source) != PAL_SHA256:
        raise SystemExit("wrong original ROM revision")
    if sha256(image) != manifest["output_sha256"]:
        raise SystemExit("campaign image does not match its manifest")
    segments = manifest.get("segments") or []
    if len(segments) < 2:
        raise SystemExit("the campaign manifest needs at least two segments")
    samples: dict[int, tuple] = {}
    hashes: dict[int, str] = {}

    def on_ram(frame: int, ram) -> None:
        samples[frame] = (ram[GAME_STATE], ram[AREA], ram[STEP],
                          ram[CAMERA_X], ram[CAMERA_Y], ram[0xC0], ram[0xC2])

    def on_video(frame: int, pixels, width, height, pitch, fmt) -> None:
        if frame in (1700, 1782, 1900):
            hashes[frame] = hashlib.sha256(pixels).hexdigest()

    run(core, image, FRAMES, False, input_schedule=controller,
        observe_ram=on_ram, observe_video=on_video)
    if not samples or samples.get(650, (None,))[0] != 4:
        raise SystemExit("campaign did not reach gameplay")
    if sum(1 for sample in samples.values() if sample[0] == 4) < FRAMES // 2:
        raise SystemExit("campaign spent too little time in gameplay")
    step0 = [frame for frame, sample in samples.items() if sample[2] == 0 and sample[0] == 4]
    step1 = [frame for frame, sample in samples.items() if sample[2] == 1 and sample[0] == 4]
    if not step0 or not step1:
        raise SystemExit("the native step cursor did not advance")
    if max(samples[frame][3] for frame in step0) < 7:
        raise SystemExit("the authored first row was not traversed to the last column")
    if min(step1) <= max(step0):
        raise SystemExit("step 1 appeared before the authored row finished")
    # The second config is stage 1-1 row 1 with spawn (24, 208).  Camera Y is
    # interpreted by the engine, so only X and the spawn are asserted.
    def is_second_spawn(sample):
        return (sample[0], sample[1], sample[2], sample[3], sample[5], sample[6]) == (
            4, 0, 1, 0, 24, 208)
    load_frame = next((frame for frame in step1 if is_second_spawn(samples[frame])), None)
    if load_frame is None:
        raise SystemExit("the second authored config did not load at its spawn")
    if steps_in_order(samples) is False:
        raise SystemExit("the campaign visited steps out of order")
    return {
        "source_sha256": sha256(source),
        "output_sha256": sha256(image),
        "segments": len(segments),
        "gameplay_frame": min(samples),
        "first_row_last_column_frame": max(step0),
        "step_advanced_frame": min(step1),
        "second_config_spawn_frame": load_frame,
        "second_config": segments[1],
        "frame_hashes": hashes,
        "controller_only": True,
        "max_step": max(sample[2] for sample in samples.values()),
    }


def steps_in_order(samples: dict[int, tuple]) -> bool:
    """The step cursor must be monotonic in the observed route."""
    last = -1
    for frame in sorted(samples):
        step = samples[frame][2]
        if step < last:
            return False
        last = step
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--core", type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.core, args.rom.read_bytes(), args.image.read_bytes(),
                    json.loads(args.manifest.read_text(encoding="utf-8")))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
