#!/usr/bin/env python3
"""Summarise object-$81 child actor lifecycle writes from a private trace.

The instrumented Nestopia trace has no frame delimiter, so this tool reports
the ordered CPU writes to the actor type array ($02F0..$02FB) and the PCs that
perform creation/clearing. It is evidence for scheduler paths, not a claim
of a successful boss fight.
"""
from __future__ import annotations
import argparse, collections, json, re
from pathlib import Path

WRITE = re.compile(r"CPU-WR PC=([0-9A-F]{4}) A=([0-9A-F]{4}) D=([0-9A-F]{2})")

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("trace", type=Path)
    args = ap.parse_args()
    events = []
    counts = collections.Counter()
    seen = set()
    for line_no, line in enumerate(args.trace.read_text(errors="replace").splitlines(), 1):
        match = WRITE.search(line)
        if not match:
            continue
        pc, addr, data = match.groups()
        address = int(addr, 16)
        if 0x02F0 <= address <= 0x02FB:
            slot = address - 0x02F0
            value = int(data, 16)
            counts[(slot, pc, value)] += 1
            key = (slot, pc, value)
            if key not in seen:
                seen.add(key)
                events.append({"line": line_no, "slot": slot, "pc": pc,
                               "value": value, "key": key})
    for event in events:
        event.pop("key", None)
    rows = [{"slot": slot, "pc": pc, "value": f"{value:02X}", "count": n}
            for (slot, pc, value), n in sorted(counts.items())]
    print(json.dumps({
        "scope": "private CPU-write trace; no ROM/state mutation",
        "type_array": "$02F0-$02FB",
        "ordered_first_writes": events,
        "writers": rows,
        "interpretation": {
            "controller": "$02F2=$81 is initialised by fixed-bank D8E8",
            "children": "non-$81 values in slots 3+ are scheduler-spawned actors; E423/F034/F0C1 are observed type-array writers",
            "limitation": "trace has no frame markers and does not prove damage or victory"
        }
    }, indent=2))

if __name__ == "__main__":
    main()
