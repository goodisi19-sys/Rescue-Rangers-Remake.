#!/usr/bin/env python3
"""Real PAL differential smoke of native actors in their original sprite banks.

Patches a private in-memory diagnostic only; leaves source engine intact.
Does NOT establish normal campaign traversal, attacks, kills or item pickup.
"""
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path

from nes_core_smoke import run
from restaurant_layout import BANK_BIAS, TABLE
from stock_actor_bindings import PROFILE, audit, stock_area

CHECKPOINTS = ("700", "719", "750", "800")
STARTUP = ("100", "200", "300", "400", "500", "600")


def diagnostic(rom, config, native_id=None):
    start = 0xff3f
    if rom[start:0xfff0] != b"\xff" * (0xfff0 - start):
        raise ValueError("PAL diagnostic padding occupied")
    image = bytearray(rom)
    at = config["config_offset"]
    image[TABLE:TABLE + 2] = (at - 16).to_bytes(2, "little")
    image[at + 13:at + 15] = (start - BANK_BIAS).to_bytes(2, "little")
    image[at + 15:at + 17] = (start + 1 - BANK_BIAS).to_bytes(2, "little")
    image[start] = 255
    if native_id is None:
        image[start + 1] = 255
    else:
        x = rom[at + 2]
        y = rom[at + 3]
        if x >= 8 or y >= 8:
            raise ValueError("Invalid original PAL camera cell")
        image[start + 1:start + 5] = bytes((16 * x + 7, 16 * y + 12,
                                            native_id, 255))
    return bytes(image)


def verify(core, rom):
    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    audit(profile, rom)
    by_area = {}
    for spec in profile["stages"].values():
        by_area.setdefault(spec["source_area"], set()).update(spec["native_enemy_ids"])
    reports = {}
    for area, ids in sorted(by_area.items()):
        config = stock_area(rom, area)
        def replay(actor_id):
            states = {}
            def on_ram(frame, ram):
                if str(frame) in CHECKPOINTS:
                    states[str(frame)] = int(ram[0x40])
            with redirect_stdout(io.StringIO()):
                output = run(core, diagnostic(rom, config, actor_id), 825, False, True,
                             observe_ram=on_ram)
            if any(states.get(i) != 4 for i in CHECKPOINTS):
                raise RuntimeError(f"{area}/{actor_id}: did not enter stock gameplay")
            return output["frames"]
        control = replay(None)
        per_actor = {}
        for native_id in sorted(ids):
            frames = replay(native_id)
            if any(frames[k] != control[k] for k in STARTUP):
                raise RuntimeError(f"{area}/{native_id:02x}: unexpected startup divergence")
            changed = [f for f in CHECKPOINTS if frames[f] != control[f]]
            if not changed:
                raise RuntimeError(f"{area}/{native_id:02x}: no rendered difference")
            per_actor[f"0x{native_id:02x}"] = changed
        reports[area] = {"stock_sprite_bank": config["sprite_bank"],
                         "stock_palette_offset": config["palette_offset"],
                         "native_actors_visible_at_frames": per_actor}
    return {"areas": reports, "scope": "real PAL diagnostic with normal controller input; not full campaign"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom", type=Path)
    p.add_argument("core", type=Path)
    args = p.parse_args()
    print(json.dumps(verify(args.core, args.rom.read_bytes()), indent=2))


if __name__ == "__main__":
    main()
