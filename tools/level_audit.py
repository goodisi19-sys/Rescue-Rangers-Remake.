#!/usr/bin/env python3
"""Static level audit: structure, routes, markers and conservative reachability.

This is an authoring QA tool, not a playthrough.  It checks every screen and
route of the twelve-level campaign against the documented terrain semantics
and a deliberately conservative movement envelope derived from the earlier PAL
collision probes:

    jump height   3 cells (48 px)
    jump distance 4 cells (running jump, can land level or lower)
    body          1x1 cell for the audit
    platforms     one-way (stand on top, pass through from below/sides)
    hazards       forbidden to enter

The audit separates: structural completeness, route/marker coverage, reachable
exit and doors, hazard fairness at spawn, screen density and difficulty
metrics.  It cannot prove native collision, camera scroll or object loading.
"""
from __future__ import annotations

import argparse
import glob
import json
from collections import deque
from pathlib import Path

from compile_level_blueprint import compile_blueprint

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 16, 15
JUMP_UP = 3
JUMP_DX = 4
TERRAIN = {0: ".", 1: "#", 2: "=", 3: "~"}
SOLID = "#"
PLATFORM = "="
HAZARD = "~"
EMPTY = "."
MARKERS = "PXbe*DC!"


class AuditError(ValueError):
    """Raised when a level blueprint is structurally invalid."""


def decode_screen(screen):
    raw = bytes.fromhex(screen["terrain_hex"])
    if len(raw) != WIDTH * HEIGHT:
        raise AuditError(f"{screen['id']}: invalid terrain length")
    rows = [[TERRAIN[value] for value in raw[y * WIDTH:(y + 1) * WIDTH]]
            for y in range(HEIGHT)]
    markers = {}
    for marker in screen["markers"]:
        markers[(marker["x"], marker["y"])] = marker["kind"]
    return rows, markers


def solid_at(rows, x, y):
    if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
        return False
    return rows[y][x] == SOLID


def blocked(rows, x, y):
    if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
        return True
    return rows[y][x] in (SOLID, HAZARD)


def supported(rows, x, y):
    """True when a body at (x, y) stands on a solid or platform cell."""
    if not 0 <= x < WIDTH or not 0 <= y < HEIGHT:
        return False
    if rows[y][x] in (SOLID, HAZARD):
        return False
    below = rows[y + 1][x] if y + 1 < HEIGHT else SOLID
    return below in (SOLID, PLATFORM)


def standing_cells(rows):
    return {(x, y) for y in range(HEIGHT) for x in range(WIDTH) if supported(rows, x, y)}


def walk_neighbours(rows, cell):
    x, y = cell
    result = []
    for dx in (-1, 1):
        nx = x + dx
        if not 0 <= nx < WIDTH:
            continue
        for dy in (0, -1, 1):
            ny = y + dy
            if supported(rows, nx, ny):
                # rising one cell is a step, falling any amount is allowed
                if not blocked(rows, nx, y + dy):
                    result.append((nx, ny))
                break
    # fall straight down while unsupported
    ny = y + 1
    while ny < HEIGHT and not supported(rows, x, ny):
        if rows[ny][x] == HAZARD or rows[ny - 1][x] == HAZARD:
            break
        ny += 1
    if ny < HEIGHT and supported(rows, x, ny):
        result.append((x, ny))
    return result


def jump_targets(rows, cell):
    """Landing cells reachable with the conservative jump envelope."""
    x0, y0 = cell
    targets = set()
    for dx in range(-JUMP_DX, JUMP_DX + 1):
        for dy in range(-JUMP_UP, 3):
            x, y = x0 + dx, y0 + dy
            if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
                continue
            if supported(rows, x, y) and not blocked(rows, x, y0 + dy):
                targets.add((x, y))
    return targets


def reachable(rows, start):
    if not supported(rows, *start):
        raise AuditError(f"spawn {start} is not on a standable cell")
    seen = {start}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        for nxt in walk_neighbours(rows, cell) + list(jump_targets(rows, cell)):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)
    return seen


def audit_screen(screen, route, stage):
    rows, markers = decode_screen(screen)
    report = {"id": screen["id"], "role": screen["role"], "issues": [],
              "markers": {}, "metrics": {}}
    cells = {(x, y) for y in range(HEIGHT) for x in range(WIDTH)}
    counts = {kind: sum(row.count(kind) for row in rows)
              for kind in (SOLID, PLATFORM, HAZARD, EMPTY)}
    total = WIDTH * HEIGHT
    report["metrics"] = {
        "solid": counts[SOLID], "platform": counts[PLATFORM],
        "hazard": counts[HAZARD], "empty_ratio": round(counts[EMPTY] / total, 3),
    }
    if counts[SOLID] + counts[PLATFORM] < 12:
        report["issues"].append("too little walkable geometry")
    if counts[EMPTY] == total:
        report["issues"].append("screen is completely empty")
    spawn = None
    for (x, y), kind in markers.items():
        report["markers"].setdefault(kind, []).append([x, y])
        if kind == "P":
            spawn = (x, y)
    standing = standing_cells(rows)
    if spawn is None:
        # A screen without P is entered from the left; use every standable cell
        # at the left edge, falling back to the lowest-leftmost cell.
        starts = sorted(cell for cell in standing if cell[0] <= 1)
        if not starts:
            starts = [min(standing, key=lambda cell: (cell[0], -cell[1]))] if standing else []
        if not starts:
            report["issues"].append("no standable cell")
            return report
        spawn = starts[0]
    else:
        starts = [spawn]
    if rows[spawn[1]][spawn[0]] == HAZARD:
        report["issues"].append("spawn is inside a hazard")
    reached = set()
    for start in starts:
        if supported(rows, *start):
            reached |= reachable(rows, start)
    report["metrics"]["reachable_cells"] = len(reached)
    report["metrics"]["standable_cells"] = len(standing_cells(rows))
    for kind in ("X", "D", "C"):
        for position in report["markers"].get(kind, []):
            if tuple(position) not in reached:
                report["issues"].append(f"unreachable {kind} at {position}")
    if report["metrics"]["standable_cells"] and not reached:
        report["issues"].append("nothing reachable from the spawn")
    # Collectibles must be on a reachable landing cell, not merely near terrain.
    for position in report["markers"].get("*", []):
        if tuple(position) not in reached:
            report["issues"].append(f"unreachable collectible at {position}")
    # marker sanity and safe spawn
    for (x, y), kind in markers.items():
        if kind in "be*" and not supported(rows, x, y):
            # An enemy or box two cells above a floor still reads as floating.
            if not supported(rows, x, min(y + 1, HEIGHT - 1)):
                report["issues"].append(f"floating {kind} at {[x, y]}")
        if kind == "e" and any(rows[yy][xx] == HAZARD
                              for yy in range(max(0, y - 1), min(HEIGHT, y + 2))
                              for xx in range(max(0, x - 2), min(WIDTH, x + 3))):
            report["issues"].append(f"enemy placed next to a hazard at {[x, y]}")
        if kind == "b" and y + 1 < HEIGHT and rows[y + 1][x] == HAZARD:
            report["issues"].append(f"box over a hazard at {[x, y]}")
    for (x, y), kind in markers.items():
        if kind == "P":
            for (ex, ey), ekind in markers.items():
                if ekind == "e" and abs(ex - x) <= 3 and abs(ey - y) <= 2:
                    report["issues"].append(f"enemy too close to spawn at {[ex, ey]}")
    reachable_right = {(x, y) for (x, y) in reached if x >= WIDTH - 2}
    if route != "bonus" and not reachable_right:
        report["issues"].append("right-edge continuation is unreachable")
    report["exit_edge"] = bool(reachable_right)
    # route participation
    report["route"] = route
    if route == "main" and "X" not in report["markers"] and screen["role"] == "exit":
        report["issues"].append("exit screen lacks an X marker")
    if route == "bonus" and "D" not in report["markers"]:
        report["issues"].append("bonus screen lacks a D return marker")
    if route == "bonus" and "D" in report["markers"]:
        pos = tuple(report["markers"]["D"][0])
        if pos not in reached:
            report["issues"].append("bonus return door is unreachable")
    return report


def route_map(level):
    links = level.get("links", [])
    routes = {screen["id"]: "main" for screen in level["screens"]}
    bonus_targets = {link["to"] for link in links if link.get("type") == "optional"}
    for screen in level["screens"]:
        if screen["id"] in bonus_targets:
            routes[screen["id"]] = "bonus"
    return routes


def audit_level(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    bundle = compile_blueprint(data)
    routes = route_map(bundle)
    screens = []
    for screen in bundle["screens"]:
        screens.append(audit_screen(screen, routes.get(screen["id"], "main"),
                                    bundle["stage"]))
    issues = [f"{screen['id']}: {issue}" for screen in screens for issue in screen["issues"]]
    # route links must reference existing screens and pair doors
    ids = {screen["id"] for screen in bundle["screens"]}
    doors = {}
    for link in bundle["links"]:
        if link["from"] not in ids or link["to"] not in ids:
            issues.append(f"link to unknown screen: {link}")
        if link.get("direction") == "door":
            doors.setdefault((link["from"], link["to"]), 0)
            doors[(link["from"], link["to"])] += 1
    for (a, b), count in doors.items():
        if (b, a) not in doors:
            issues.append(f"unpaired door {a}->{b}")
    markers = {kind: 0 for kind in MARKERS}
    for screen in screens:
        for kind, positions in screen["markers"].items():
            markers[kind] += len(positions)
    for required in ("P", "X"):
        if markers[required] == 0:
            issues.append(f"level has no {required} marker")
    # main-route continuity: every link target is entered from the left edge and
    # every door target has a reachable return door.
    by_id = {screen["id"]: screen for screen in screens}
    for link in bundle["links"]:
        if link.get("type") not in ("main",) and link.get("direction") != "door":
            continue
        source = by_id.get(link["from"])
        target = by_id.get(link["to"])
        if target is None or source is None:
            continue
        if link.get("type") == "optional":
            doors = source["markers"].get("D", [])
            if not doors:
                source["issues"].append("door link without a D marker")
            elif not source["exit_edge"]:
                source["issues"].append("door screen has no reachable right edge")
        if link.get("direction") == "right" and not source["exit_edge"]:
            issues.append(f"{source['id']}: right exit not reachable")
    metrics = {
        "screens": len(screens),
        "issues": len(issues),
        "enemies": markers.get("e", 0),
        "boxes": markers.get("b", 0),
        "collectibles": markers.get("*", 0),
        "hazards": sum(screen["metrics"]["hazard"] for screen in screens),
        "platforms": sum(screen["metrics"]["platform"] for screen in screens),
        "bonus": sum(1 for screen in screens if screen["route"] == "bonus"),
        "avg_empty_ratio": round(sum(screen["metrics"]["empty_ratio"] for screen in screens)
                                 / len(screens), 3),
    }
    return {
        "stage": bundle["stage"],
        "exitTo": bundle.get("exitTo"),
        "screens": screens,
        "issues": issues,
        "metrics": metrics,
        "ready": not issues,
    }


def campaign_audit(paths):
    levels = [audit_level(path) for path in sorted(paths)]
    order = [level["stage"] for level in levels]
    if len(levels) != 12:
        raise AuditError(f"Expected exactly 12 levels, found {len(levels)}")
    for level, expected in zip(levels, order):
        if level["exitTo"] != (order[order.index(level["stage"]) + 1]
                               if order.index(level["stage"]) + 1 < len(order) else None):
            raise AuditError(f"{level['stage']}: exitTo differs from campaign order")
    return {"levels": levels,
            "summary": {"levels": len(levels),
                        "ready": sum(level["ready"] for level in levels),
                        "issues": sum(len(level["issues"]) for level in levels)}}


def self_test():
    paths = sorted(glob.glob(str(ROOT / "design/blueprints/*.json")))
    result = campaign_audit(paths)
    assert result["summary"]["levels"] == 12
    # A deliberately broken screen must fail.
    broken = {"id": "T99", "role": "combine",
              "terrain_hex": bytes([1]) .hex() * 0 + bytes([1] * (WIDTH * HEIGHT)).hex(),
              "markers": []}
    report = audit_screen(broken, "main", "test")
    assert any("standable" in issue or "geometry" in issue for issue in report["issues"])
    print(f"PASS: audit of 12 levels, {result['summary']['ready']} clean, "
          f"{result['summary']['issues']} structural issues")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", default="report",
                        choices=["report", "json", "self-test"])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    paths = sorted(glob.glob(str(ROOT / "design/blueprints/*.json")))
    if args.command == "self-test":
        self_test()
        return
    result = campaign_audit(paths)
    if args.out:
        args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
    if args.command == "json":
        print(json.dumps(result, ensure_ascii=False))
        return
    for level in result["levels"]:
        print(f"{level['stage']}: {'READY' if level['ready'] else 'ISSUES'} "
              f"screens={level['metrics']['screens']} enemies={level['metrics']['enemies']} "
              f"boxes={level['metrics']['boxes']} hazards={level['metrics']['hazards']} "
              f"issues={len(level['issues'])}")
        for issue in level["issues"][:6]:
            print("  -", issue)
    print(f"READY {result['summary']['ready']}/{result['summary']['levels']}, "
          f"{result['summary']['issues']} issues")


if __name__ == "__main__":
    main()
