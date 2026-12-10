#!/usr/bin/env python3
"""Authoring aid: give every combat screen a fair, deterministic population.

Adds enemy (``e``) and box (``b``) markers only on standable, hazard-free cells
away from the spawn, doors and existing markers.  The rules are deliberately
conservative; the resulting maps are then checked by ``level_audit.py``.
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET = {"teach": (1, 1), "combine": (1, 1), "challenge": (2, 1)}
HAZARD = "~"
SOLID = "#"
PLATFORM = "="


def supported(rows, x, y):
    if not (0 <= x < 16 and 0 <= y < 15):
        return False
    if rows[y][x] in (SOLID, HAZARD):
        return False
    below = rows[y + 1][x] if y + 1 < 15 else SOLID
    return below in (SOLID, PLATFORM)


def near_hazard(rows, x, y, radius=2):
    for yy in range(max(0, y - radius), min(15, y + radius + 1)):
        for xx in range(max(0, x - radius), min(16, x + radius + 1)):
            if rows[yy][xx] == HAZARD:
                return True
    return False


def markers(rows):
    return {(x, y): rows[y][x] for y in range(15) for x in range(16)
            if rows[y][x] in "PXbe*DC!"}


def candidates(rows):
    spawn = [(x, y) for (x, y), kind in markers(rows).items() if kind == "P"]
    result = []
    for y in range(2, 14):
        for x in range(2, 14):
            if rows[y][x] != ".":
                continue
            if not supported(rows, x, y) or near_hazard(rows, x, y):
                continue
            # only wide ground: a one-cell ledge is not a fair enemy post
            if not all(supported(rows, x + dx, y) for dx in (-1, 0, 1)):
                continue
            if any(abs(x - sx) <= 3 and abs(y - sy) <= 2 for sx, sy in spawn):
                continue
            if any(abs(x - mx) <= 2 and abs(y - my) <= 2 for mx, my in markers(rows)):
                continue
            result.append((x, y))
    return result


def choose(cells, count, spacing=5):
    chosen = []
    for cell in cells:
        if all(abs(cell[0] - other[0]) + abs(cell[1] - other[1]) >= spacing
               for other in chosen):
            chosen.append(cell)
            if len(chosen) == count:
                break
    return chosen


def populate_level(data):
    added = 0
    for screen in data["screens"]:
        role = screen.get("role")
        if role not in TARGET:
            continue
        enemies_target, boxes_target = TARGET[role]
        rows = [list(row) for row in screen["rows"]]
        enemies = sum(row.count("e") for row in rows)
        boxes = sum(row.count("b") for row in rows)
        cells = candidates(rows)
        for cell in choose(cells, max(0, enemies_target - enemies)):
            rows[cell[1]][cell[0]] = "e"
            added += 1
        cells = candidates(rows)
        for cell in choose(cells, max(0, boxes_target - boxes)):
            rows[cell[1]][cell[0]] = "b"
            added += 1
        screen["rows"] = ["".join(row) for row in rows]
    return added


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    total = 0
    for path in sorted(glob.glob(str(ROOT / "design/blueprints/*.json"))):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        added = populate_level(data)
        total += added
        if args.write and added:
            Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                  encoding="utf-8")
        print(f"{data['stage']}: added {added}")
    print(f"total markers added: {total}")


if __name__ == "__main__":
    main()
