#!/usr/bin/env python3
"""Render semantic level previews and measure visual composition.

The preview uses the zone palette and motif from ``design/visual_themes.json``
to draw an authoring view of each screen (background, solid edges, platforms,
hazards, markers).  It is explicitly *not* the original artwork: the real
metatile renderer runs only with the local PAL bindings.  Metrics are computed
without Pillow; PNG output is optional.
"""
from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import level_audit

ROOT = Path(__file__).resolve().parents[1]
THEMES = json.loads((ROOT / "design/visual_themes.json").read_text(encoding="utf-8"))["zones"]


class PreviewError(ValueError):
    """Raised when a theme or screen cannot be rendered."""


def theme_for(stage):
    zone = stage.split("-")[0]
    theme = THEMES.get(zone)
    if theme is None:
        raise PreviewError(f"{stage}: no visual theme for zone {zone}")
    return theme


def screen_metrics(screen):
    rows, markers = level_audit.decode_screen(screen)
    total = level_audit.WIDTH * level_audit.HEIGHT
    counts = {kind: sum(row.count(kind) for row in rows)
              for kind in (level_audit.SOLID, level_audit.PLATFORM,
                           level_audit.HAZARD, level_audit.EMPTY)}
    covered = total - counts[level_audit.EMPTY]
    # Composition: a screen needs some geometry, some interest and no solid wall.
    issues = []
    if covered < 24:
        issues.append("sparse geometry")
    if counts[level_audit.SOLID] > total * 0.65:
        issues.append("mostly solid")
    if counts[level_audit.HAZARD] and counts[level_audit.PLATFORM] == 0 \
            and counts[level_audit.SOLID] < 16:
        issues.append("hazard without safe ground")
    return {"id": screen["id"], "role": screen["role"],
            "coverage": round(covered / total, 3), "counts": counts,
            "issues": issues}


def audit_visuals(stage, screens):
    theme = theme_for(stage)
    reports = [screen_metrics(screen) for screen in screens]
    issues = [f"{report['id']}: {issue}" for report in reports for issue in report["issues"]]
    return {"stage": stage, "zone": stage.split("-")[0], "theme": theme["name"],
            "screens": reports, "issues": issues}


def render(stage, screens, out_dir, scale=4):
    try:
        from PIL import Image, ImageDraw
    except ImportError as error:  # pragma: no cover - optional local tool
        raise PreviewError("Pillow is required for PNG previews") from error
    theme = theme_for(stage)
    palette = [tuple(int(color[index:index + 2], 16) for index in (1, 3, 5))
               for color in theme["palette"]]
    cell = 8 * scale
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for screen in screens:
        rows, markers = level_audit.decode_screen(screen)
        image = Image.new("RGB", (16 * cell, 15 * cell), palette[0])
        draw = ImageDraw.Draw(image)
        # procedural background motif, clearly an authoring preview
        for y in range(15):
            for x in range(16):
                if (x + y) % 2 == 0 and theme["motif"] in ("brick", "tiles", "metal", "panels"):
                    draw.rectangle((x * cell, y * cell, (x + 1) * cell - 1, (y + 1) * cell - 1),
                                   fill=palette[1] if (x * 7 + y * 3) % 5 else palette[0])
        for y, row in enumerate(rows):
            for x, kind in enumerate(row):
                box = (x * cell, y * cell, (x + 1) * cell - 1, (y + 1) * cell - 1)
                if kind == level_audit.SOLID:
                    draw.rectangle(box, fill=palette[2], outline=palette[3])
                elif kind == level_audit.PLATFORM:
                    draw.rectangle(box, fill=palette[2])
                    draw.rectangle((box[0], box[1], box[2], box[1] + max(1, scale)), fill=palette[3])
                elif kind == level_audit.HAZARD:
                    for step in range(0, cell, scale * 2):
                        draw.line((box[0] + step, box[3], box[0] + step + scale, box[1]),
                                  fill=palette[3], width=max(1, scale // 2))
        colors = {"P": palette[3], "X": palette[3], "D": palette[1],
                  "C": palette[1], "e": palette[1], "b": palette[1], "*": palette[3], "!": palette[3]}
        for (x, y), kind in markers.items():
            draw.ellipse((x * cell + scale, y * cell + scale,
                          (x + 1) * cell - scale, (y + 1) * cell - scale),
                         outline=colors.get(kind, palette[3]), width=max(1, scale))
        path = out_dir / f"{stage}-{screen['id']}.png"
        image.save(path)
        paths.append(path)
    return paths


def self_test():
    paths = sorted(glob.glob(str(ROOT / "design/blueprints/*.json")))
    stages = 0
    for path in paths:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        bundle = level_audit.compile_blueprint(data)
        report = audit_visuals(bundle["stage"], bundle["screens"])
        assert not report["issues"], report["issues"]
        stages += 1
    assert stages == 12
    print(f"PASS: visual themes and composition metrics for {stages} levels")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["self-test", "render", "json"],
                        nargs="?", default="self-test")
    parser.add_argument("--out", type=Path, default=ROOT / "build/previews")
    args = parser.parse_args()
    if args.command == "self-test":
        self_test()
        return
    reports = []
    for path in sorted(glob.glob(str(ROOT / "design/blueprints/*.json"))):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        bundle = level_audit.compile_blueprint(data)
        reports.append(audit_visuals(bundle["stage"], bundle["screens"]))
        if args.command == "render":
            render(bundle["stage"], bundle["screens"], args.out)
    if args.command == "json":
        print(json.dumps(reports, ensure_ascii=False))
    else:
        print(f"rendered previews to {args.out}")


if __name__ == "__main__":
    main()
