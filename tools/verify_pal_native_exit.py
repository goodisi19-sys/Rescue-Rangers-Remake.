#!/usr/bin/env python3
"""Verify the original PAL decimal-33 exit actor in a local diagnostic.

Only data is changed in memory. The diagnostic starts near the stock
first-route exit and isolates its original object record. The original
code and route remain intact. Ordinary input and read-only RAM observations
verify the transition. No ROM file, original asset or video is emitted.
"""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from nes_core_smoke import run
from pal_campaign_layout import SCROLL_RIGHT
from pal_level_mechanics import install_for_replay
from pal_route_transition import AREA, CAMERA_X, CAMERA_Y, GAME_STATE, STEP
from restaurant_layout import TABLE, first_stage, records, word
from rom_patch import validate_rom

EXIT_TYPE = 33  # decimal, equivalent to $21
OTHER_TYPE = 0x33
FRAME_COUNT = 950
MOVE_START = 730


def original_terminal_exit(source, stage):
    start_x, row_y = stage["start_screen"]
    end_x = start_x
    while stage["scroll"][row_y][end_x] == SCROLL_RIGHT:
        end_x += 1
        if end_x == len(stage["layout"][row_y]):
            raise ValueError("Original first route does not terminate inside its layout row")
    if end_x == start_x or stage["scroll"][row_y][end_x] != 0:
        raise ValueError("Unexpected original first-route terminal scroll flags")
    matches = [
        record for record in records(source, stage["pointers"]["objects"], 3)
        if record[0] >> 4 == end_x and record[1] >> 4 == row_y and record[2] == EXIT_TYPE
    ]
    if len(matches) != 1:
        raise ValueError("Expected one decimal-33 object on the original terminal screen")
    return (end_x, row_y), matches[0]


def verify_native_exit(core, source):
    validate_rom(source)
    stage = first_stage(source)
    terminal, record = original_terminal_exit(source, stage)
    next_config = word(source, TABLE + 2) + 16
    next_camera = tuple(source[next_config + 2:next_config + 4])
    if next_camera == terminal:
        raise ValueError("Original target room must have a distinct camera cell")
    # Start to the left of the original object and settle on the stock floor.
    # A no-movement control verifies that this spawn is outside the trigger.
    spawn_x = (record[0] & 15) * 16 - 24
    spawn_y = (record[1] & 15) * 16 - 16
    if not (0 <= spawn_x <= 255 and 0 <= spawn_y <= 255):
        raise ValueError("Native exit does not leave room for a diagnostic spawn")

    def replay(object_rows, move):
        image = bytearray(install_for_replay(source, {"objects": object_rows, "prizes": []}))
        first_config = stage["config"]
        image[first_config + 2:first_config + 6] = bytes((*terminal, spawn_x, spawn_y))
        changes = []

        def observe(frame, ram):
            state = (ram[GAME_STATE], ram[AREA], ram[STEP], ram[CAMERA_X], ram[CAMERA_Y])
            if not changes or changes[-1][1] != state:
                changes.append((frame, state))

        def schedule(frame):
            if 120 <= frame <= 640 and frame % 90 < 12:
                return {3}  # Start
            return {7} if move and frame >= MOVE_START else set()  # Right

        run(core, bytes(image), FRAME_COUNT, False, input_schedule=schedule, observe_ram=observe)
        return changes

    first_state = (4, 0, 0, *terminal)
    controls = {
        "no_object": ([], True),
        "hex_33": ([(record[0], record[1], OTHER_TYPE)], True),
        "no_movement": ([record], False),
    }
    for name, (object_rows, move) in controls.items():
        states = replay(object_rows, move)
        if not any(frame < MOVE_START and state == first_state for frame, state in states):
            raise RuntimeError(f"{name}: the original terminal room did not load")
        if any(state[1] != 0 or state[2] != 0 for _, state in states):
            raise RuntimeError(f"{name}: the original route unexpectedly advanced")

    states = replay([record], True)
    first_frame = next((frame for frame, state in states if state == first_state), -1)
    step_frame = next((frame for frame, state in states if state[1:3] == (0, 1)), -1)
    next_state = (4, 0, 1, *next_camera)
    next_frame = next((frame for frame, state in states if state == next_state), -1)
    if not 0 <= first_frame < MOVE_START <= step_frame < next_frame:
        raise RuntimeError("The decimal-33 object did not advance to the original target room")
    return {
        "object_type_decimal": EXIT_TYPE,
        "terminal_room_loaded": first_frame,
        "step_advanced": step_frame,
        "next_room_loaded": next_frame,
        "controls_remained_on_initial_step": list(controls),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path, help="Local exact Europe PAL ROM")
    parser.add_argument("core", type=Path, help="Pinned Nestopia libretro host core")
    args = parser.parse_args()
    try:
        with redirect_stdout(sys.stderr):
            result = verify_native_exit(args.core, args.rom.read_bytes())
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
