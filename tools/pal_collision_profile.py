#!/usr/bin/env python3
"""Exercise real PAL walking, falling and jumping against three terrain types.

The profile covers the restaurant's first metatile set. Run with the exact
Europe release and local Nestopia. Probe maps exist in memory only. Output
does not include cartridge data, RAM dumps or video frames.
"""

import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from nes_core_smoke import run
from restaurant_layout import first_stage
from restaurant_screens import screen_offset
from rom_patch import validate_rom


EMPTY = 0x93
SOLID = 0xD3
PLATFORM = 0xC0
PROBE_TILES = {".": (EMPTY, "empty"), "#": (SOLID, "solid"), "=": (PLATFORM, "platform")}
PLAYER_X = 0xC0
PLAYER_FOOT_Y = 0xC2
SPAWN = (24, 192)
FLOOR_Y = 208
CEILING_Y = 160
INPUT_START = 800


def make_probe(source, stage, floor, *, wall=None, ledge=None):
    if stage["layout"][2][0] != 5 or stage["start_screen"] != [0, 2] or tuple(stage["spawn"]) != SPAWN:
        raise ValueError("Unexpected first-stage test geometry")
    grid = bytearray([EMPTY] * (16 * 13) + [floor] * (16 * 2))
    if wall is not None:
        for row in range(9, 13):
            grid[row * 16 + 5] = wall
    if ledge is not None:
        grid[10 * 16:11 * 16] = bytes([ledge]) * 16
    offset = screen_offset(5)
    cartridge = bytearray(source)
    cartridge[offset:offset + len(grid)] = grid
    # Prevent enemies or prizes from influencing the controller experiment.
    for stream in ("objects", "prizes"):
        cartridge[stage["pointers"][stream]] = 255
    return bytes(cartridge)


def replay(core, cartridge, action=(), duration=0):
    positions = []

    def controller(frame):
        if 120 <= frame <= 640 and frame % 90 < 12:
            return {3}  # Start past the title and story cards.
        if INPUT_START <= frame < INPUT_START + duration:
            return action
        return ()

    def observe(frame, ram):
        positions.append((ram[PLAYER_X], ram[PLAYER_FOOT_Y]))

    run(core, cartridge, 880, False, input_schedule=controller, observe_ram=observe)
    if positions[700] != SPAWN:
        raise RuntimeError(f"Restaurant spawn was not reached: {positions[700]}")
    return positions


def verify(core, source):
    validate_rom(source)
    stage = first_stage(source)
    walk = {}
    jump = {}
    for symbol, (tile, _) in PROBE_TILES.items():
        path = replay(core, make_probe(source, stage, SOLID, wall=tile), {7}, 40)
        walk[symbol] = {"start_x": path[790][0], "settled_x": path[870][0], "foot_y": path[870][1]}
        path = replay(core, make_probe(source, stage, SOLID, ledge=tile), {8}, 25)
        jump[symbol] = {
            "start_foot_y": path[790][1],
            "apex_foot_y": min(y for _, y in path[800:870]),
            "settled_foot_y": path[870][1],
        }
    fell = replay(core, make_probe(source, stage, EMPTY))[790][1]
    if fell <= FLOOR_Y or any(sample["foot_y"] != FLOOR_Y for sample in walk.values()):
        raise RuntimeError(f"Unexpected fall and floor behavior: {fell=}, {walk=}")
    if not (walk["#"]["start_x"] < walk["#"]["settled_x"] < 80 <= walk["."]["settled_x"] == walk["="]["settled_x"]):
        raise RuntimeError(f"Solid did not block the horizontal input as expected: {walk}")
    if not (
        jump["#"]["apex_foot_y"] > CEILING_Y > jump["="]["apex_foot_y"]
        and jump["="]["apex_foot_y"] == jump["."]["apex_foot_y"]
        and jump["="]["settled_foot_y"] == CEILING_Y
        and jump["."]["settled_foot_y"] == jump["#"]["settled_foot_y"] == FLOOR_Y
    ):
        raise RuntimeError(f"Jump and landing do not distinguish a one-way platform: {jump}")
    return {
        "tileset": "restaurant",
        "bindings": {symbol: {"metatile": tile, "collision": kind} for symbol, (tile, kind) in PROBE_TILES.items()},
        "fall_without_floor_y": fell,
        "walk": walk,
        "jump": jump,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--core", required=True, type=Path)
    parser.add_argument("--bindings-only", action="store_true", help="Emit only the verified binder input")
    args = parser.parse_args()
    with redirect_stdout(sys.stderr):
        result = verify(args.core, args.rom.read_bytes())
    print(json.dumps(result["bindings"] if args.bindings_only else result, indent=2))


if __name__ == "__main__":
    main()
