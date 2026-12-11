#!/usr/bin/env python3
"""Replay an original PAL enemy impact with normal controller inputs.

All diagnostic cartridge edits are private and in memory; no game audio or
ROM is exported. Addresses and timing are specific to this one-room fixture.
"""
import argparse
from contextlib import redirect_stdout
import hashlib
import json
from pathlib import Path
import sys
from nes_core_smoke import run
from verify_pal_native_prizes import make_probe

FRAMES = 900
IMPACT = 0x2D


def fixture(source, enemy):
    image = bytearray(make_probe(source, [(4, 0x4C)]))
    image[0xFF3E:0xFFF0] = b"\xff" * 178
    image[0xB9D2:0xB9D4] = (0xFF46 - 0x4010).to_bytes(2, "little")
    if enemy:
        image[0xFF3E:0xFF42] = bytes((14, 0x2C, 39, 255))
    image[0xFF46:0xFF49] = bytes((4, 0x4C, 255))
    return bytes(image)


def replay(core, source, enemy, throw):
    ram, pcm = [], []
    def controller(frame):
        if 120 <= frame <= 640 and frame % 90 < 12:
            return {3}
        if 750 <= frame < 815:
            return {7, 0} if 780 <= frame < 795 else {7}
        return {0} if throw and 815 <= frame < 820 else ()
    run(core, fixture(source, enemy), FRAMES, False,
        input_schedule=controller,
        observe_ram=lambda f, data: ram.append(data),
        observe_audio=lambda f, data: pcm.append((hashlib.sha256(data).hexdigest(), any(data))))
    if len(ram) != FRAMES or len(pcm) != FRAMES:
        raise RuntimeError("Incomplete native impact trace")
    return ram, pcm


def impact_frames(ram):
    return [i for i in range(740, 870) if ram[i][0xF0] == IMPACT
            and ram[i-1][0xF0] != IMPACT]


def verify(core, source):
    hit, audio = replay(core, source, True, True)
    empty, empty_audio = replay(core, source, False, True)
    held, _ = replay(core, source, True, False)
    repeat, repeat_audio = replay(core, source, True, True)
    if hit != repeat or audio != repeat_audio:
        raise RuntimeError("Impact replay is not deterministic")
    frames = impact_frames(hit)
    if frames != [821] or impact_frames(empty) or impact_frames(held):
        raise RuntimeError("Impact command not distinguished from controls")
    frame = frames[0]
    if hit[frame-1][0x3CC] != 1 or hit[frame][0x3CC] != 0:
        raise RuntimeError("Fixture enemy state did not change at impact")
    if any(row[0x40] != 4 or row[0xB6] != 3 for row in hit[815:850]):
        raise RuntimeError("Impact unexpectedly changed gameplay or music")
    changed = sum(a[0] != b[0] for a,b in zip(audio[frame:850],empty_audio[frame:850]))
    if not changed or not any(a[1] for a in audio[frame:850]):
        raise RuntimeError("Impact has no distinct audible output")
    return {"cue": IMPACT, "frame": frame, "different_pcm_frames": changed,
            "music_latch": 3, "scope": "stock enemy impact, not expansion boss QA"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rom", required=True, type=Path)
    p.add_argument("--core", required=True, type=Path)
    a = p.parse_args()
    with redirect_stdout(sys.stderr):
        result = verify(a.core, a.rom.read_bytes())
    print(json.dumps(result, indent=2))
