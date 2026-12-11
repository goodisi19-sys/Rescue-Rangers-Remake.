#!/usr/bin/env python3
"""Exercise all 46 native-config positions using an isolated stock PAL exit."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from build_engine import build
from engine_pack import CONFIG_STRIDE
from inspect_pal_music import CONFIG_SIZE, MUSIC_INDEX
from native_campaign_build import install
from nes_core_smoke import run
from pal_level_mechanics import install_for_replay
from pal_route_transition import AREA, CAMERA_X, CAMERA_Y, GAME_STATE, STEP
from restaurant_layout import BANK_BIAS, first_stage
from verify_pal_native_exit import original_terminal_exit

ROOT = Path(__file__).resolve().parents[1]
CONFIG_COUNT = 46


def verify(core, source):
    stage = first_stage(source)
    terminal, record = original_terminal_exit(source, stage)
    relocated = install_for_replay(source, {"objects": [record], "prizes": []})
    config = bytearray(relocated[stage["config"]:stage["config"] + CONFIG_SIZE])
    spawn_x = (record[0] & 15) * 16 - 24
    spawn_y = (record[1] & 15) * 16 - 16
    config[2:6] = bytes((*terminal, spawn_x, spawn_y))

    rows = []
    for step in range(CONFIG_COUNT):
        cfg = bytearray(config)
        cfg[4] = spawn_x - (step % 4) * 4
        cfg[MUSIC_INDEX] = (3, 7)[step % 2]
        if step == CONFIG_COUNT - 1:
            cfg[15:17] = cfg[13:15]
        rows.append(bytes(cfg).ljust(CONFIG_STRIDE, b"\0"))

    engine = build({"total": CONFIG_COUNT, "stages": list(range(12))}, ROOT)
    cart, _ = install(source, {"banks": {}, "configs": b"".join(rows)}, engine, enable_tick_hook=False)
    cartridge = bytearray(cart)
    for field, size in ((15, 4), (13, 1)):
        offset = int.from_bytes(config[field:field + 2], "little") + BANK_BIAS
        cartridge[offset:offset + size] = relocated[offset:offset + size]

    reached = {}

    def observe(frame, ram):
        step = ram[STEP]
        if (ram[AREA] == 0 and step < CONFIG_COUNT and ram[GAME_STATE] == 4
                and (ram[CAMERA_X], ram[CAMERA_Y]) == terminal
                and ram[0xC0] == rows[step][4] and ram[0xB6] == rows[step][MUSIC_INDEX]):
            reached.setdefault(step, frame)

    def controller(frame):
        if 120 <= frame <= 640 and frame % 90 < 12:
            return {3}
        return {7} if frame >= 730 else ()

    run(core, bytes(cartridge), 4500, False, input_schedule=controller, observe_ram=observe)
    if list(reached) != list(range(CONFIG_COUNT)):
        raise RuntimeError(f"Native configuration did not load each position in order: {reached}")
    return {"configurations_loaded": len(reached), "first_frame": reached[0],
            "last_frame": reached[CONFIG_COUNT - 1]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("core", type=Path)
    args = parser.parse_args()
    with redirect_stdout(sys.stderr):
        result = verify(args.core, args.rom.read_bytes())
    print(json.dumps(result))


if __name__ == "__main__":
    main()
