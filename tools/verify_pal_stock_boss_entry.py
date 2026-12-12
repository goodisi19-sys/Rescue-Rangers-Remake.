#!/usr/bin/env python3
"""Read-only PAL entry trace for the four stock boss configurations.

The diagnostic redirects only the first native stage-table pointer in an
in-memory ROM copy. It never writes CPU RAM and never changes the production
campaign image. A passing entry proves that the original config, arena,
object record and sprite bank load; it does not claim a boss victory.
"""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from nes_core_smoke import run
from restaurant_layout import BANK_BIAS, TABLE, records, word
from rom_patch import validate_rom

GAME_STATE, AREA, STEP, CAMERA, PLAYER_X, PLAYER_Y, HP = 0x40, 0x72, 0x73, 0x13, 0xC0, 0xC2, 0xA7


def trace(core, source, slot, frames=2400):
    validate_rom(source)
    image = bytearray(source)
    image[TABLE:TABLE + 2] = word(source, TABLE + 2 * slot).to_bytes(2, "little")
    config = word(source, TABLE + 2 * slot) + 0x10
    row = source[config:config + 25]
    objects = records(source, int.from_bytes(row[15:17], "little") + BANK_BIAS, 3)
    snapshots = []

    def controller(frame):
        if 120 <= frame <= 640 and frame % 90 < 12:
            return {3}
        if frame >= 730:
            # Ordinary movement with periodic jumps and B presses; no RAM or
            # state injection. The schedule is deliberately repeatable.
            keys = {7}
            if frame % 80 < 38:
                keys.add(8)
            if frame % 120 in range(20, 35):
                keys.add(0)
            return keys
        return set()

    def observe(frame, ram):
        if frame >= 630 and (frame % 30 == 0 or ram[GAME_STATE] != 4):
            snapshots.append({"frame": frame, "state": ram[GAME_STATE],
                              "area": ram[AREA], "step": ram[STEP],
                              "camera": ram[CAMERA], "player_x": ram[PLAYER_X],
                              "player_y": ram[PLAYER_Y], "hp": ram[HP]})

    with redirect_stdout(sys.stderr):
        run(core, bytes(image), frames, False, input_schedule=controller, observe_ram=observe)
    active = [item for item in snapshots if item["state"] == 4]
    return {"slot": slot, "config_offset": hex(config), "sprite_bank": row[1],
            "objects": objects, "entered_gameplay": bool(active),
            "max_camera": max((item["camera"] for item in active), default=None),
            "hp_values": sorted({item["hp"] for item in active}),
            "snapshots": snapshots[-12:]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--core", required=True, type=Path)
    parser.add_argument("--slots", default="37,14,42,50")
    args = parser.parse_args()
    source = args.rom.read_bytes()
    result = [trace(args.core, source, int(slot)) for slot in args.slots.split(",")]
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
