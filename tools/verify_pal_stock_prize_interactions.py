#!/usr/bin/env python3
"""Real PAL source-ROM native prize controls, without assigning reward names."""
import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path

from nes_core_smoke import run
from verify_pal_native_prizes import make_probe, CARRY, X, CELL, GAME_STATE

TYPES = (4, 5, 6, 7, 9)


def verify(core, rom):
    report = {}
    def inputs(frame, pickup, throw):
        if 120 <= frame <= 640 and frame % 90 < 12:
            return {3}
        if 750 <= frame < 815:
            return {7, 0} if pickup and 780 <= frame < 795 else {7}
        if throw and 815 <= frame < 820:
            return {0}
        return ()
    for native_type in TYPES:
        out = {}
        for name, pickup, throw in (("walk", False, False),
                                    ("B_lift", True, False),
                                    ("B_lift_throw", True, True)):
            record = [(4, (native_type << 4) | 12)]
            snapshot = {}
            def ram_observer(frame, ram):
                if frame in (739, 779, 814, 820, 869):
                    snapshot[frame] = (ram[GAME_STATE], ram[X], ram[CARRY], ram[CELL])
            with redirect_stdout(io.StringIO()):
                run(core, make_probe(rom, record), 870, False,
                    input_schedule=lambda frame: inputs(frame, pickup, throw),
                    observe_ram=ram_observer)
            if any(state[0] != 4 for frame, state in snapshot.items() if frame >= 779):
                raise RuntimeError(f"{native_type:X}/{name}: inactive gameplay")
            out[name] = snapshot
        walk, lift, throw = (out[k] for k in ("walk", "B_lift", "B_lift_throw"))
        if native_type in (4, 5):
            if not (walk[814][1:] == (58, 0, 0xF0 + native_type)
                    and lift[814][1:] == (124, 12, 0x93)
                    and lift[869][2] == 12
                    and throw[814][2] == 12 and throw[820][2] == 0):
                raise RuntimeError(f"{native_type:X}: failed stock crate carry/throw")
            conclusion = "stock lift/carry/throw crate"
        elif native_type in (6, 7):
            if not (walk[814][1:] == (58, 0, 0xF0 + native_type)
                    and lift[814][1:] == (124, 0, 0x93)):
                raise RuntimeError(f"{native_type:X}: expected B interaction, not carry")
            conclusion = "B-cleared stock block; no carry in this diagnostic"
        else:
            if not (walk[814][1:] == (152, 0, 0x93)
                    and lift[814][1:] == (152, 0, 0x93)):
                raise RuntimeError("Type9: unexpected pass-through behavior")
            conclusion = "pass-through stock object; exact reward type unknown"
        report[f"0x{native_type:X}"] = {"behavior": conclusion,
                                        "walk_frame814": list(walk[814][1:]),
                                        "B_frame814": list(lift[814][1:]),
                                        "throw_frame820": list(throw[820][1:])}
    return {"native_types": report,
            "scope": "15 separate real PAL controller replays; isolated room, not item taxonomy"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom", type=Path)
    p.add_argument("core", type=Path)
    args = p.parse_args()
    print(json.dumps(verify(args.core, args.rom.read_bytes()), indent=2))


if __name__ == "__main__":
    main()
