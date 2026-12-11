#!/usr/bin/env python3
"""Verify a controller-driven native PAL transition in a private two-slot cart.

The prototype completes the first slot when the player reaches a selected X
coordinate in one native screen. It calls the original completion routine,
which advances the route counter. The PAL replay only reads CPU RAM.
"""
import argparse
import json
from pathlib import Path

from inspect_pal_music import CONFIG_SIZE
from nes_core_smoke import run
from pal_campaign_entry import (
    FIXED_BANK, ROUTE_TABLE, _apply_checked, _call, _rom_offset, _write_reserved, build_entry,
)
from restaurant_layout import TABLE, word
from rom_patch import validate_rom

GAME_STATE = 0x40
AREA = 0x72
STEP = 0x73
CAMERA_X = 0x13
CAMERA_Y = 0x19
PLAYER_X = 0x0314
EXIT_SITE = 0xD17A
ORIGINAL_TICK = 0xB508
COMPLETE_STAGE = 0xD5D7
EXIT_FALLBACK = 0xFF8C
EXIT_STUB = ROUTE_TABLE + 4


def _jump(address):
    return b"\x4c" + address.to_bytes(2, "little")


def _exit_code(screen_x, screen_y, exit_x, stub_address):
    code = bytearray(b"\x08\x48")  # PHP / PHA. Original tick sees identical A/P.
    # All failed checks share the original-tick tail call. The native
    # completion routine resets the CPU stack on its successful path.
    checks = [
        (bytes((0xA5, GAME_STATE, 0xC9, 4)), 0xD0),
        (bytes((0xA5, AREA, 0x05, STEP)), 0xD0),
        (bytes((0xA5, CAMERA_X, 0xC9, screen_x)), 0xD0),
        (bytes((0xA5, CAMERA_Y, 0xC9, screen_y)), 0xD0),
        (bytes((0xAD, PLAYER_X & 0xFF, PLAYER_X >> 8, 0xC9, exit_x)), 0x90),
    ]
    failures = []
    for condition, branch in checks:
        code.extend(condition)
        code.extend((branch, 0))
        failures.append(len(code) - 1)
    code.extend(_jump(COMPLETE_STAGE))
    for offset in failures:
        displacement = EXIT_FALLBACK - stub_address - offset - 1
        if not -128 <= displacement <= 127:
            raise ValueError("Exit branch cannot reach its fallback")
        code[offset] = displacement & 0xFF
    return bytes(code)


def install_exit(source, cartridge, *, screen_x, screen_y, exit_x, stub_address=EXIT_STUB):
    """Add a guarded first-slot boundary hook at a caller-selected fixed-bank span."""
    if not (0 <= screen_x < 8 and 0 <= screen_y < 8 and 1 <= exit_x <= 255):
        raise ValueError("Invalid native exit coordinates")
    code = _exit_code(screen_x, screen_y, exit_x, stub_address)
    return install_tick_hook(source, cartridge, code, stub_address)


def install_tick_hook(source, cartridge, code, stub_address):
    validate_rom(source)
    end = stub_address + len(code)
    fallback_end = EXIT_FALLBACK + 5
    if (not 0xFEDF <= stub_address < end <= 0xFFE0
            or stub_address < fallback_end and EXIT_FALLBACK < end):
        raise ValueError("Diagnostic tick code crosses its fixed-bank reservation")
    output = bytearray(cartridge)
    original_call = _call(ORIGINAL_TICK)
    original_site = _rom_offset(7, EXIT_SITE, 0xC000)
    if source[original_site:original_site + len(original_call)] != original_call:
        raise ValueError("Unexpected original PAL active tick")
    _write_reserved(output, _rom_offset(FIXED_BANK, stub_address, 0xC000), code)
    _write_reserved(output, _rom_offset(FIXED_BANK, EXIT_FALLBACK, 0xC000), b"\x68\x28" + _jump(ORIGINAL_TICK))
    _apply_checked(output, _rom_offset(FIXED_BANK, EXIT_SITE, 0xC000), original_call, _call(stub_address))
    return bytes(output)


def verify_transition(core, source):
    validate_rom(source)
    first, second = (word(source, TABLE + offset) for offset in (0, 2))
    config = source[first + 16:first + 16 + CONFIG_SIZE]
    next_config = source[second + 16:second + 16 + CONFIG_SIZE]
    if config[2:4] == next_config[2:4]:
        raise RuntimeError("The transition fixture needs distinguishable starting cells")
    cartridge = build_entry(source, [config, second])
    hooked = install_exit(source, cartridge, screen_x=config[2], screen_y=config[3], exit_x=54)

    def verify(image, move):
        states = []

        def observe(frame, ram):
            state = (ram[GAME_STATE], ram[AREA], ram[STEP], ram[CAMERA_X], ram[CAMERA_Y])
            if not states or states[-1][1] != state:
                states.append((frame, state))

        def schedule(frame):
            if 120 <= frame <= 640 and frame % 90 < 12:
                return {3}
            return {7} if move and frame >= 730 else set()

        run(core, image, 1250, False, input_schedule=schedule, observe_ram=observe)
        return states

    active_first = (4, 0, 0, config[2], config[3])
    active_second = (4, 0, 1, next_config[2], next_config[3])
    for control_image, move in ((cartridge, True), (hooked, False)):
        control = verify(control_image, move)
        if not any(state == active_first for _, state in control):
            raise RuntimeError(f"Control did not reach gameplay: {control}")
        if any(state[2] != 0 for _, state in control):
            raise RuntimeError(f"Control unexpectedly advanced: {control}")

    states = verify(hooked, True)
    first_frame = next((frame for frame, state in states if state == active_first), None)
    next_frame = next((frame for frame, state in states if state == active_second), None)
    if first_frame is None or next_frame is None or not first_frame < next_frame:
        raise RuntimeError(f"Native transition was not observed: {states}")
    step_frame = next(frame for frame, state in states if state[2] == 1)
    return {
        "first_room_loaded": first_frame,
        "native_step_advanced": step_frame,
        "second_room_loaded": next_frame,
        "state_trace": states,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("core", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify_transition(args.core, args.rom.read_bytes())))


if __name__ == "__main__":
    main()
