#!/usr/bin/env python3
"""Inventory the PAL engine's status-byte accesses for $74/$75.

These bytes are object/scheduler context, not a presumed boss-health latch.
The report combines exact zero-page stores in the ROM with values observed in
an instrumented Nestopia trace.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
from pathlib import Path

WRITE = re.compile(r"CPU-WR PC=([0-9A-F]{4}) A=00(74|75) D=([0-9A-F]{2})")

def occurrences(data: bytes, pat: bytes) -> list[int]:
    return [i for i in range(len(data)) if data.startswith(pat, i)]

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("rom", type=Path)
    ap.add_argument("--trace", type=Path)
    args = ap.parse_args()
    prg = args.rom.read_bytes()[16:]
    result = {}
    for addr in (0x74, 0x75):
        result[f"{addr:02X}"] = {
            "sta_zero_page_file_offsets": [hex(i) for i in occurrences(prg, bytes((0x85, addr)))],
            "lda_zero_page_file_offsets": [hex(i) for i in occurrences(prg, bytes((0xA5, addr)))],
            "ora_masks_after_lda": [
                {"offset": hex(i), "mask": f"{prg[i+3]:02X}"}
                for i in occurrences(prg, bytes((0xA5, addr, 0x09)))
            ],
            "and_masks_after_lda": [
                {"offset": hex(i), "mask": f"{prg[i+3]:02X}"}
                for i in occurrences(prg, bytes((0xA5, addr, 0x29)))
            ],
        }
    if args.trace:
        values = collections.defaultdict(collections.Counter)
        for line in args.trace.read_text(errors="replace").splitlines():
            m = WRITE.search(line)
            if m:
                values[m.group(2)][m.group(3)] += 1
        result["dynamic_trace_values"] = {k: dict(v) for k, v in values.items()}
    result["interpretation"] = {
        "74": "loaded from the current object record at D95D; 92A9 only ORs bit 1. D2F1/D4D2 test bit 3, so bit 3 is an object-type flag, not a separately written victory latch.",
        "75": "AA48 writes $80 after actor/off-screen state checks; AE61 writes $40 on the player-death path after both player HP checks. D2DA branches on its sign bit.",
    }
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    main()
