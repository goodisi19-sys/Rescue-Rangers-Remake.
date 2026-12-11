#!/usr/bin/env python3
"""Verify the populated route-v2 row and the native exit into the Cellar."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from bakery_platform_art import decorate
from nes_core_smoke import run
from pal_bakery_segments import build_geometry_route
from pal_collision_profile import EMPTY
from pal_route_transition import AREA, CAMERA_X, GAME_STATE, STEP
from verify_bakery_route_v2 import NEW, ROOT, route_controller

CELLAR = next((ROOT / "design/blueprints").glob("1-2-*.json"))


def verify(core, source, bakery, cellar, *, boundary=True, exit_object=33):
    def first_row(rom, blueprint, screens):
        return decorate(rom, blueprint, screens, objects=True, collectibles=True, extra_art=("S09",))[0]

    image, _, cellar_spawn = build_geometry_route(
        source, bakery, cellar, hazard_tile=EMPTY, boundary=boundary,
        exit_object=exit_object, first_row=first_row,
    )
    history = []
    first_controller = route_controller(bakery, history, objects=True)

    def controller(frame):
        if not history or history[-1][STEP] == 0:
            return first_controller(frame)
        if history[-1][STEP] == 1:
            return {7, 8} if history[-1][0xC0] < 145 and frame % 52 < 27 else {7}
        return ()

    run(core, image, 2750, False, input_schedule=controller,
        observe_ram=lambda _, ram: history.append(ram))
    frames = {}
    held = False
    for frame, ram in enumerate(history):
        if frame < 686 or ram[GAME_STATE] != 4 or ram[AREA]:
            continue
        step = ram[STEP]
        if step == 0:
            frames.setdefault(f"S{ram[CAMERA_X] + 1:02}", frame)
            held |= bool(ram[0x347])
        elif step == 1 and ram[0xC0] == 24:
            frames.setdefault("S09", frame)
        elif step == 2 and (ram[0xC0], ram[0xC2]) == cellar_spawn:
            frames.setdefault("Cellar S01", frame)
    expected = [f"S{i:02}" for i in range(1, 9)]
    if boundary:
        expected.append("S09")
        if exit_object == 33:
            expected.append("Cellar S01")
    if list(frames) != expected:
        raise RuntimeError(f"Populated route differs from expectation: {frames}; held crate: {held}")
    return {"rooms": frames, "carried_native_crate": held}


def upper_controller(frame, climb=True):
    if 120 <= frame <= 640 and frame % 90 < 12:
        return {3}
    if 750 <= frame < 760:
        return {7}
    if 766 <= frame < 794:
        return {8}
    if climb and 830 <= frame < 886:
        return {7, 8}
    return ()


def verify_upper_prize(core, source, bakery):
    image, _ = decorate(source, bakery, ("S01",), objects=True, collectibles=True)

    def replay(climb):
        history = []

        run(core, image, 900, False, input_schedule=lambda f: upper_controller(f, climb),
            observe_ram=lambda _, ram: history.append(ram))
        return history

    approach, no_climb = replay(True), replay(False)
    prize_cell = 0x4A3  # Observed native overlay cell for the S01 upper prize.
    picked_frame = next((
        frame for frame in range(830, 900)
        if approach[frame][prize_cell] == 0x93 and no_climb[frame][prize_cell] == 0xF9
    ), None)
    if (approach[747][prize_cell] != 0xF9 or picked_frame is None
            or approach[899][0xC2] != 112 or no_climb[899][0xC2] != 144):
        raise RuntimeError("The controller did not collect the upper S01 prize")
    return {"upper_prize_collected_frame": picked_frame, "upper_platform_y": 112}


def verify_warm_crate(core, source, bakery):
    image, _ = decorate(source, bakery, ("S01",), objects=True, collectibles=True)

    def replay(pick, throw):
        history = []

        def controller(frame):
            if 120 <= frame <= 640 and frame % 90 < 12:
                return {3}
            if 750 <= frame < 810:
                return {7, 0} if pick and 770 <= frame < 775 else {7}
            return {0} if throw and 815 <= frame < 820 else ()

        run(core, image, 880, False, input_schedule=controller,
            observe_ram=lambda _, ram: history.append(ram))
        return history

    walk, carry, throw = replay(False, False), replay(True, False), replay(True, True)
    cell = 0x4FD
    held = 0x347
    if not (walk[810][cell] == 0xF4 and walk[810][0xC0] == 42
            and carry[810][cell] == 0x93 and carry[810][0xC0] > 42
            and carry[820][held] == 12 and throw[810][held] == 12 and throw[820][held] == 0):
        raise RuntimeError("The PAL warm-art crate did not distinguish pickup and throw controls")
    return {"foreground_after_pickup": carry[810][cell], "held_before_throw": throw[810][held],
            "held_after_throw": throw[820][held]}


def verify_fall_and_respawn(core, source, bakery):
    image, stats = decorate(source, bakery, ("S04",), objects=False)
    history = []

    def controller(frame):
        if 120 <= frame <= 640 and frame % 90 < 12:
            return {3}
        if 750 <= frame < 850:
            return {7, 8} if 770 <= frame < 782 else {7}
        return ()

    run(core, image, 1030, False, input_schedule=controller,
        observe_ram=lambda _, ram: history.append(ram))
    fall = next((f for f, r in enumerate(history) if f >= 750 and r[GAME_STATE] == 4 and r[0xC2] > 224), None)
    if fall is None:
        raise RuntimeError("The PAL S04 control did not fall into the authored pit")
    respawn = next((f for f in range(fall + 1, len(history))
                    if history[f][GAME_STATE] == 4
                    and (history[f][0xC0], history[f][0xC2]) == stats["spawn"]), None)
    if respawn is None:
        raise RuntimeError("The PAL S04 control did not respawn")
    return {"fall_frame": fall, "respawn_frame": respawn}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("core", type=Path)
    args = parser.parse_args()
    source = args.rom.read_bytes()
    bakery, cellar = (json.loads(path.read_bytes()) for path in (NEW, CELLAR))
    with redirect_stdout(sys.stderr):
        result = verify(args.core, source, bakery, cellar)
        result["upper_route"] = verify_upper_prize(args.core, source, bakery)
        result["crate_test"] = verify_warm_crate(args.core, source, bakery)
        result["pit_control"] = verify_fall_and_respawn(args.core, source, bakery)
        for label, kwargs in {
            "no_boundary": {"boundary": False},
            "no_native_exit": {"exit_object": None},
        }.items():
            result[label] = verify(args.core, source, bakery, cellar, **kwargs)["rooms"]
    print(json.dumps(result))


if __name__ == "__main__":
    main()
