#!/usr/bin/env python3
"""Replay a private PAL transition between the authored Bakery and Cellar entry screens."""

import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from bind_level_metatiles import bind_metatiles
from compile_level_blueprint import compile_blueprint
from inspect_pal_music import CONFIG_SIZE
from nes_core_smoke import run
from pal_campaign_entry import _write_reserved, build_entry
from pal_campaign_layout import build_horizontal_row
from pal_collision_profile import PLAYER_FOOT_Y, PLAYER_X, PROBE_TILES
from pal_route_transition import AREA, CAMERA_X, CAMERA_Y, GAME_STATE, STEP, install_exit
from probe_runtime_screen import make_probe
from restaurant_layout import BANK_BIAS, first_stage
from restaurant_screens import WIDTH, screen_offset
from rom_patch import validate_rom


BAKERY_SCREEN = 5
CELLAR_SCREEN = 6  # Guarded bank-8 read supplied by make_probe.
BAKERY_CELL = (0, 2)
CELLAR_CELL = (1, 2)
BANK_3_PADDING = 0xFF3E
EXIT_X = 54
FRAMES = 900


def _entry(blueprint, bindings):
    bundle = compile_blueprint(blueprint)
    screen = next(screen for screen in bundle["screens"] if screen["role"] == "entry")
    marker = next(marker for marker in screen["markers"] if marker["kind"] == "P")
    terrain = bind_metatiles(dict(bundle, screens=[screen]), bindings)[screen["id"]]
    return screen["id"], (marker["x"], marker["y"]), terrain


def _spawn(marker):
    x, y = marker
    return x * 16 + 8, (y + 1) * 16  # Native configuration stores the player's foot Y.


def _replay(core, image, move):
    frames = []

    def controller(frame):
        if 120 <= frame <= 640 and frame % 90 < 12:
            return {3}
        return {7} if move and 730 <= frame < 752 else ()

    def observe(_, ram):
        frames.append(tuple(ram[position] for position in (
            GAME_STATE, AREA, STEP, CAMERA_X, CAMERA_Y, PLAYER_X, PLAYER_FOOT_Y,
        )))

    run(core, image, FRAMES, False, input_schedule=controller, observe_ram=observe)
    return frames


def verify_authored_transition(core, source, bakery, cellar):
    """Prove the two authored entry screens and Cellar collision, using controller input."""
    validate_rom(source)
    if bakery["stage"] != "1-1" or bakery["exitTo"] != "1-2" or cellar["stage"] != "1-2":
        raise ValueError("Expected the authored Bakery 1-1 and Cellar 1-2 blueprints")
    bindings = {
        symbol: {"metatile": tile, "collision": kind}
        for symbol, (tile, kind) in PROBE_TILES.items()
    }
    _, bakery_marker, bakery_terrain = _entry(bakery, bindings)
    cellar_id, cellar_marker, cellar_terrain = _entry(cellar, bindings)
    bakery_spawn, cellar_spawn = _spawn(bakery_marker), _spawn(cellar_marker)
    cellar_row = build_horizontal_row([cellar_id], {cellar_id: CELLAR_SCREEN}, CELLAR_CELL)
    # Remove the spawn platform from the control while keeping the route and spawn identical.
    platform_start = (cellar_marker[1] + 1) * WIDTH
    platform_end = platform_start + WIDTH
    platform = bindings["="]["metatile"]
    empty = bindings["."]["metatile"]
    platform_row = cellar_terrain[platform_start:platform_end]
    if len(platform_row) != WIDTH or platform_row[cellar_marker[0]] != platform:
        raise ValueError("Expected a Cellar platform immediately beneath the authored spawn")
    unbound_terrain = (
        cellar_terrain[:platform_start]
        + platform_row.replace(bytes([platform]), bytes([empty]))
        + cellar_terrain[platform_end:]
    )

    stage = first_stage(source)
    if tuple(stage["start_screen"]) != BAKERY_CELL or stage["layout"][2][0] != BAKERY_SCREEN:
        raise ValueError("Unexpected Bakery fixture cell")
    template = source[stage["config"]:stage["config"] + CONFIG_SIZE]
    first, second = bytearray(template), bytearray(template)
    first[4:6] = bytes(bakery_spawn)
    second[2:6] = bytes((*CELLAR_CELL, *cellar_spawn))
    empty_stream = BANK_3_PADDING + len(cellar_row.layout) + len(cellar_row.scroll)
    for config in (first, second):
        config[13:17] = (empty_stream - BANK_BIAS).to_bytes(2, "little") * 2
        # Bound both fixtures to one screen of gameplay.
        config[9:11] = (BANK_3_PADDING + len(cellar_row.layout) - BANK_BIAS).to_bytes(2, "little")
    second[7:9] = (BANK_3_PADDING - BANK_BIAS).to_bytes(2, "little")

    def build(terrain):
        cart = bytearray(make_probe(source, terrain))
        bakery_offset = screen_offset(BAKERY_SCREEN)
        cart[bakery_offset:bakery_offset + len(bakery_terrain)] = bakery_terrain
        # The byte immediately following the row pair already contains the stream terminator.
        _write_reserved(cart, BANK_3_PADDING, cellar_row.layout + cellar_row.scroll + b"\xff")
        return build_entry(source, [bytes(first), bytes(second)], cartridge=cart)

    def with_exit(cart):
        return install_exit(source, cart, screen_x=BAKERY_CELL[0], screen_y=BAKERY_CELL[1], exit_x=EXIT_X)

    unhooked = build(cellar_terrain)
    hooked = with_exit(unhooked)
    bakery_state = (4, 0, 0, *BAKERY_CELL, *bakery_spawn)
    cellar_state = (4, 0, 1, *CELLAR_CELL, *cellar_spawn)
    for cart, move in ((unhooked, True), (hooked, False)):
        control = _replay(core, cart, move)
        if bakery_state not in control or any(state[2] != 0 for state in control):
            raise RuntimeError("The no-exit or no-input control failed")
    states = _replay(core, hooked, True)
    try:
        bakery_frame = states.index(bakery_state)
        step_frame = next(frame for frame, state in enumerate(states) if state[2] == 1)
        cellar_frame = states.index(cellar_state)
    except (ValueError, StopIteration) as error:
        raise RuntimeError("The PAL replay did not advance and spawn in the authored Cellar") from error
    if not bakery_frame < step_frame < cellar_frame or states[-1] != cellar_state:
        raise RuntimeError("The PAL replay did not settle on the authored Cellar platform")

    control = _replay(core, with_exit(build(unbound_terrain)), True)
    if control[:cellar_frame + 1] != states[:cellar_frame + 1] or control[-1][:6] != cellar_state[:6]:
        raise RuntimeError("The platform control changed the transition or horizontal spawn")
    if control[-1][6] <= cellar_spawn[1]:
        raise RuntimeError("Removing the authored Cellar platform did not cause a fall")
    return {
        "bakery_spawn_frame": bakery_frame,
        "native_step_advanced_frame": step_frame,
        "cellar_spawn_frame": cellar_frame,
        "cellar_platform_foot_y": states[-1][6],
        "cellar_platform_removed_foot_y": control[-1][6],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("core", type=Path)
    parser.add_argument("bakery", type=Path)
    parser.add_argument("cellar", type=Path)
    args = parser.parse_args()
    with redirect_stdout(sys.stderr):
        result = verify_authored_transition(
            args.core, args.rom.read_bytes(),
            json.loads(args.bakery.read_text(encoding="utf-8")),
            json.loads(args.cellar.read_text(encoding="utf-8")),
        )
    print(json.dumps(result))


if __name__ == "__main__":
    main()
