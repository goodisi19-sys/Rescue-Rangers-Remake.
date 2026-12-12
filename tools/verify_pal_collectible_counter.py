#!/usr/bin/env python3
"""Measure native type-9 counter, not a claim about medal thresholds."""
import argparse
import json
from pathlib import Path
from verify_pal_native_prizes import make_probe
from verify_pal_bonus_ui_audio import trace, walk, title


def verify(core, source):
    counter = 0xA3
    cases = {"empty": ([], walk), "idle": ([(4, 0x9C)], title),
             "single": ([(4, 0x9C)], walk),
             "triple": ([(4, 0x9C), (6, 0x9C), (8, 0x9C)], walk)}
    report = {}
    for name, (records, controller) in cases.items():
        rows, _ = trace(core, make_probe(source, records), 880, controller)
        edges = [(i, rows[i][counter]) for i in range(741, 880)
                 if rows[i][counter] != rows[i-1][counter]]
        expected = {"empty": [], "idle": [], "single": [(768, 1)],
                    "triple": [(768, 1), (784, 2), (800, 3)]}[name]
        if edges != expected or rows[879][counter] != len(expected):
            raise RuntimeError(f"{name}: unexpected counter trace {edges}")
        if any(row[0x40] != 4 or row[0xB6] != 3 for row in rows[740:880]):
            raise RuntimeError(f"{name}: gameplay or music interrupted")
        report[name] = {"edges": edges, "final": rows[879][counter]}
    return {"counter": hex(counter), "cases": report,
            "scope": "stock type-9 collection counter; medal/HP semantics unproved"}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rom", type=Path, required=True)
    p.add_argument("--core", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(verify(a.core, a.rom.read_bytes()), indent=2))
