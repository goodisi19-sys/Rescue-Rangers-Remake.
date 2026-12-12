#!/usr/bin/env python3
"""Static call-graph facts for the PAL stage-advance path.

The ROM uses a fixed bank for the scheduler, so direct references can be
located without guessing a mapper bank.  The report intentionally describes
the observed graph rather than labelling ``D5D7`` as a boss victory routine:
it is reached through the common object/death scheduler.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

TARGETS = {
    "stage_advance": 0xD5D7,
    "scheduler": 0xD170,
    "object_exit_dispatch": 0xD2DA,
    "common_gate": 0xD31A,
    "object_loader": 0xD903,
    "special_actor_path": 0xEE35,
}

def refs(prg: bytes, address: int, opcode: int) -> list[str]:
    needle = bytes((opcode, address & 0xFF, address >> 8))
    out = []
    for i in range(len(prg)):
        if not prg.startswith(needle, i):
            continue
        bank, off = divmod(i, 0x4000)
        cpu = (0xC000 + off) if bank == 7 else (0x8000 + off)
        out.append(f"{cpu:04X}/bank{bank}/file+{i+16:06X}")
    return out

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("rom", type=Path)
    args = ap.parse_args()
    image = args.rom.read_bytes()
    banks = image[16:]
    report = {name: {"jsr": refs(banks, addr, 0x20), "jmp": refs(banks, addr, 0x4C)} for name, addr in TARGETS.items()}
    report["confirmed_graph"] = [
        "D170 -> D2DA",
        "D2DA -> D2F1 when $75 is negative",
        "D2F1 -> D31A when $74 & $08, or when both player HP paths are exhausted",
        "D31A -> D5D7",
        "D5D7 -> INC $73, then common room/level transition",
    ]
    report["not_claimed"] = "D5D7 is not independently a boss victory latch; boss code must enter the common gate with the observed flags."
    print(json.dumps(report, indent=2))

if __name__ == "__main__":
    main()
