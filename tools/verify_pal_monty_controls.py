#!/usr/bin/env python3
"""PAL controls for Monty entry: repeated full-health room and failed approach.

Diagnostic route pointer edits only. Neither control proves healing.
"""
import argparse
from pathlib import Path
from restaurant_layout import TABLE
from verify_pal_bonus_ui_audio import trace, title
from rom_patch import validate_rom

def verify(core, source):
    validate_rom(source)
    monty = source[TABLE+6:TABLE+8]
    repeated = bytearray(source)
    repeated[TABLE:TABLE+4] = monty * 2
    rows, _ = trace(core, bytes(repeated), 1600, title)
    edges = [i for i in range(650, len(rows)) if rows[i][0x73] != rows[i-1][0x73]]
    assert edges == [1078, 1493], edges
    assert all(r[0xa7] == 3 for r in rows[650:])
    approach = bytearray(source)
    approach[TABLE+2:TABLE+4] = monty
    rows, _ = trace(core, bytes(approach), 3500,
                    lambda f: title(f) if f < 730 else ({7,8} if f%48<24 else {7}))
    losses = [i for i in range(650,len(rows)) if rows[i][0xa7] < rows[i-1][0xa7]]
    assert losses[:3] == [1186,1451,1739], losses
    assert all(r[0x73] == 0 for r in rows[650:])
    return {"repeated_room_exits": edges, "approach_losses": losses,
            "damaged_entry": False, "healing_proved": False}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rom", type=Path, required=True)
    p.add_argument("--core", type=Path, required=True)
    a = p.parse_args()
    print(verify(a.core, a.rom.read_bytes()))
