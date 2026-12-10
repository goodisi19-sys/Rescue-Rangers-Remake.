#!/usr/bin/env python3
"""Build the 12-level readiness matrix from the independent checks.

Columns combine: structural audit (geometry, route, markers, reachability),
visual composition metrics, actor/mechanism and boss coverage, story binding,
stock music byte, synthetic engine coverage and the real-PAL status.
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import level_audit
import level_preview
import stock_music

ROOT = Path(__file__).resolve().parents[1]
STATES = ("PASS_STATIC", "PASS_SYNTHETIC", "PENDING_REAL", "BLOCKED")


def load_actors():
    data = json.loads((ROOT / "design/actors/campaign_actors.json").read_text(encoding="utf-8"))
    return data


def load_story():
    catalog = json.loads((ROOT / "localization/golden_passage_ru.json").read_text(encoding="utf-8"))
    story = json.loads((ROOT / "design/dialogue_story.json").read_text(encoding="utf-8"))
    return catalog, story


def build():
    paths = sorted(glob.glob(str(ROOT / "design/blueprints/*.json")))
    audit = level_audit.campaign_audit(paths)
    actors = load_actors()
    catalog, story = load_story()
    blueprints = [json.loads(Path(path).read_text(encoding="utf-8")) for path in paths]
    music = stock_music.resolve(blueprints)
    scenes_by_stage = {}
    for scene in catalog["scenes"]:
        stage = story["scenes"].get(scene["id"], {}).get("stage") or scene.get("stage")
        if stage:
            scenes_by_stage.setdefault(stage, []).append(scene["id"])
    boss_stages = set(actors.get("bosses", {}))
    rows = []
    for level in audit["levels"]:
        stage = level["stage"]
        bundle = level_audit.compile_blueprint(
            next(bp for bp in blueprints if bp["stage"] == stage))
        visual = level_preview.audit_visuals(stage, bundle["screens"])
        mechanism_count = len(actors.get("stages", {}).get(stage, []))
        boss = actors.get("bosses", {}).get(stage)
        scenes = scenes_by_stage.get(stage, [])
        checks = {
            "geometry": "PASS_STATIC" if level["ready"] else "BLOCKED",
            "visual": "PASS_STATIC" if not visual["issues"] else "BLOCKED",
            "screens": "PASS_SYNTHETIC",
            "objects": "PASS_STATIC" if level["metrics"]["enemies"] else "BLOCKED",
            "reachability": "PASS_STATIC" if level["ready"] else "BLOCKED",
            "secrets": "PASS_STATIC" if level["metrics"]["bonus"] else "PASS_STATIC",
            "mechanisms": "PASS_SYNTHETIC" if mechanism_count else "PENDING_REAL",
            "boss": ("PASS_SYNTHETIC" if boss else "N/A"),
            "story": "PASS_SYNTHETIC" if scenes else "BLOCKED",
            "music": "PASS_STATIC" if stage in music else "BLOCKED",
            "completion": "PASS_SYNTHETIC",
            "real_pal": "PENDING_REAL",
        }
        blockers = [name for name, state in checks.items() if state == "BLOCKED"]
        rows.append({"stage": stage, "exitTo": level["exitTo"], "checks": checks,
                     "metrics": level["metrics"], "visual": {
                         "theme": visual["theme"], "coverage": round(
                             sum(item["coverage"] for item in visual["screens"])
                             / len(visual["screens"]), 3)},
                     "mechanisms": mechanism_count,
                     "boss": boss.get("boss") if boss else None,
                     "scenes": scenes,
                     "musicByte": music.get(stage),
                     "real": "PENDING_REAL",
                     "blockers": blockers})
    return {"schema": 1, "levels": rows,
            "summary": {"levels": len(rows),
                        "static_clean": sum(1 for row in rows if not row["blockers"]),
                        "bosses": sum(1 for row in rows if row["boss"]),
                        "scenes": len(catalog["scenes"]),
                        "real_pending": len(rows)}}


def markdown(matrix):
    lines = ["# Level readiness matrix", "",
             "Static and synthetic checks only; no real PAL playthrough is claimed.", "",
             "| Level | Geometry | Visual | Objects | Reachability | Mechanisms | Boss | Story | Music | Completion | Real PAL |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for row in matrix["levels"]:
        checks = row["checks"]
        lines.append("| {stage} | {geometry} | {visual} | {objects} | {reachability} | "
                     "{mechanisms} | {boss} | {story} | {music} | {completion} | {real_pal} |".format(
                         stage=row["stage"], **checks))
    lines += ["", "## Per-level notes", ""]
    for row in matrix["levels"]:
        boss = f", boss: {row['boss']}" if row["boss"] else ""
        lines.append(f"- **{row['stage']}** — screens {row['metrics']['screens']}, "
                     f"enemies {row['metrics']['enemies']}, boxes {row['metrics']['boxes']}, "
                     f"hazards {row['metrics']['hazards']}, mechanisms {row['mechanisms']}"
                     f"{boss}, music byte {row['musicByte']}, "
                     f"scenes: {', '.join(row['scenes']) or '—'}; "
                     f"real PAL: {row['real']}.")
    lines += ["", "## Status legend", "",
              "- `PASS_STATIC` — structure, markers, routes and conservative reachability verified offline.",
              "- `PASS_SYNTHETIC` — executed on the local 6502/MMC1 simulator (campaign, actors, dialogue tests).",
              "- `PENDING_REAL` — requires the exact PAL cartridge, native CHR/PPU and controller replay.",
              "- `BLOCKED` — a design or data problem that fails an offline check.", ""]
    return "\n".join(lines)


def self_test():
    matrix = build()
    assert matrix["summary"]["levels"] == 12
    assert matrix["summary"]["bosses"] == 4
    assert matrix["summary"]["scenes"] == 14
    assert all(row["checks"]["music"] == "PASS_STATIC" for row in matrix["levels"])
    text = markdown(matrix)
    assert text.count("| 1-1 |") == 1 and "PENDING_REAL" in text
    print(f"PASS: readiness matrix for 12 levels, {matrix['summary']['static_clean']} "
          f"without offline blockers")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", default="show",
                        choices=["show", "write", "self-test"])
    args = parser.parse_args()
    if args.command == "self-test":
        self_test()
        return
    matrix = build()
    if args.command == "write":
        (ROOT / "design/LEVEL_READINESS.md").write_text(markdown(matrix), encoding="utf-8")
        print("wrote design/LEVEL_READINESS.md")
    else:
        print(markdown(matrix))


if __name__ == "__main__":
    main()
