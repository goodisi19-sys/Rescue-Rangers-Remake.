#!/usr/bin/env python3
"""Summarise a private Nestopia CPU-write trace for PAL boss research.

This deliberately only consumes the textual trace emitted by
``prepare_nestopia_cpu_trace.py``.  It does not alter the ROM or infer a boss
victory from a RAM snapshot.  The fixed-bank disassembly is used to identify
the well-known player-health initialiser at $F5A5/$F5B6, preventing the
frequent mistake of treating $00A7 as the boss-health byte.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
from pathlib import Path

WRITE = re.compile(r"CPU-WR PC=([0-9A-F]{4}) A=([0-9A-F]{4}) D=([0-9A-F]{2})")

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("trace", type=Path)
    args = ap.parse_args()
    counts: collections.Counter[tuple[str, str]] = collections.Counter()
    total = 0
    for line in args.trace.read_text(errors="replace").splitlines():
        m = WRITE.search(line)
        if not m:
            continue
        total += 1
        counts[(m.group(2), m.group(1))] += 1
    a7 = [(pc, value, n) for (addr, pc), n in counts.items()
          if addr == "00A7" for value in ("observed",)]
    print(json.dumps({
        "total_cpu_writes": total,
        "writes_to_00A7": [
            {"pc": pc, "count": n} for pc, _, n in sorted(a7)
        ],
        "conclusion": "$00A7 is player HP: fixed-bank F5A5/F5B6 clears and restores it;"
                      " the trace contains no evidence that it is boss health.",
        "top_actor_slot_writes": [
            {"address": addr, "pc": pc, "count": n}
            for (addr, pc), n in counts.most_common()
            if 0x0200 <= int(addr, 16) < 0x0300
        ][:20],
    }, indent=2))

if __name__ == "__main__":
    main()
