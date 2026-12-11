#!/usr/bin/env python3
"""Verify the authored S03/B01 door round trip in an isolated PAL cartridge."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from asm6502 import assemble
from bakery_platform_art import decorate
from compile_level_blueprint import compile_blueprint
from expand_prg import expand
from inspect_pal_music import CONFIG_SIZE
from native_stage_records import encode_screens
from nes_core_smoke import run
from pal_campaign_entry import _write_reserved, build_entry
from pal_route_transition import COMPLETE_STAGE, EXIT_FALLBACK, install_tick_hook
from restaurant_layout import BANK_BIAS, first_stage
from verify_bakery_route_v2 import NEW

STUB = 0xFF10


def private_cart(source, bakery):
    art, _ = decorate(source, bakery, ("S03",), objects=False, collectibles=True,
                      extra_art=("B01",))
    image = bytearray(art)
    stage = first_stage(image)
    sections = {screen["id"]: screen for screen in compile_blueprint(bakery)["screens"]}
    entrance, returning = (
        next(marker for marker in sections[name]["markers"] if marker["kind"] == "D")
        for name in ("S03", "B01")
    )
    image[stage["pointers"]["layout"] + 3 * 8] = 6
    offset = stage["config"]
    first = bytes(image[offset:offset + CONFIG_SIZE])
    bonus, back = bytearray(first), bytearray(first)
    bonus[2:6] = bytes((0, 3, 48, 208))
    back[4:6] = bytes((entrance["x"] * 16 + 8, (entrance["y"] + 1) * 16))
    bonus_prizes = encode_screens(
        {"screens": [sections["B01"]]}, {"B01": (0, 3, 0)}, {"*": ("prizes", 9)},
    )["prizes"]
    prizes = b"".join(bytes(row) for row in bonus_prizes) + b"\xff"
    free = stage["pointers"]["prizes"] + 2 * stage["prizes"] + 1
    if free + len(prizes) > 0xFFF0:
        raise ValueError("Bonus prize records exceed the native diagnostic span")
    _write_reserved(image, free, prizes)
    bonus[13:15] = (free - BANK_BIAS).to_bytes(2, "little")
    packed = build_entry(source, [first, bytes(bonus), bytes(back)], cartridge=expand(image))
    code = assemble(f"""
        php
        pha
        lda $40
        cmp #4
        bne fail
        lda $72
        ora $13
        bne fail
        lda $3C
        and #$10
        beq fail
        lda $73
        beq entrance
        cmp #1
        bne fail
        lda $19
        cmp #3
        bne fail
        lda $C2
        cmp #{(returning["y"] + 1) * 16}
        bne fail
        lda $C0
        and #$F0
        cmp #{returning["x"] * 16}
        beq advance
        bne fail
    entrance:
        lda $19
        cmp #2
        bne fail
        lda $C2
        cmp #{(entrance["y"] + 1) * 16}
        bne fail
        lda $C0
        and #$F0
        cmp #{entrance["x"] * 16}
        bne fail
    advance:
        jmp {COMPLETE_STAGE}
    fail:
        jmp {EXIT_FALLBACK}
    """, STUB)
    return install_tick_hook(source, packed, code.data, STUB)


def verify(core, source, bakery):
    image = private_cart(source, bakery)
    results = {}
    for mode in ("no_up", "no_return", "round_trip"):
        trace = []

        def controller(frame):
            if 120 <= frame <= 640 and frame % 90 < 12:
                return {3}
            if 750 <= frame < 783 or 818 <= frame < 848:
                return {7, 8}
            if 880 <= frame < 940 and trace[-1][3] < 194:
                return {7}
            if 938 <= frame < 948 and mode != "no_up":
                return {4}
            if 1020 <= frame < 1032:
                return {6}
            if 1050 <= frame < 1056 and mode == "round_trip":
                return {4}
            return ()

        run(core, image, 1180, False, input_schedule=controller,
            observe_ram=lambda _, r: trace.append(tuple(r[a] for a in (0x40, 0x73, 0x19, 0xC0, 0xC2))))
        visited = {}
        for frame, (state, step, row, x, y) in enumerate(trace):
            if state == 4 and (
                (step, row, x, y) in ((0, 2, 196, 128), (1, 3, 48, 208), (2, 2, 200, 128))
            ):
                visited.setdefault(step, frame)
        if list(visited) != list(range({"no_up": 1, "no_return": 2, "round_trip": 3}[mode])):
            raise RuntimeError(f"Unexpected {mode} authored door route: {visited}")
        results[mode] = visited
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("core", type=Path)
    args = parser.parse_args()
    with redirect_stdout(sys.stderr):
        result = verify(args.core, args.rom.read_bytes(), json.loads(NEW.read_bytes()))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
