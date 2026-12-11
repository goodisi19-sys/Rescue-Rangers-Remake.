#!/usr/bin/env python3
"""Compile semantic bakery decoration into a separate 16x15 overlay.
No ROM IDs are guessed. A local binding must supply verified non-solid tiles.
"""
import argparse
import json
from pathlib import Path

def compile_overlay(blueprint, decor, bindings):
    screens = {s["id"]: s for s in blueprint["screens"]}
    if set(screens) != set(decor["screens"]):
        raise ValueError("Decoration coverage differs from blueprint")
    result = {}
    for sid, screen in screens.items():
        rows = screen["rows"]
        if len(rows) != 15 or any(len(row) != 16 for row in rows):
            raise ValueError("Invalid screen dimensions")
        overlay = [None] * 240
        for item in decor["screens"][sid]:
            x, y, w, h = (item[k] for k in ("x", "y", "w", "h"))
            if not (0 <= x < x+w <= 16 and 0 <= y < y+h <= 15):
                raise ValueError("Decoration outside screen: " + sid)
            motif = item["motif"]
            if motif not in bindings:
                raise ValueError("Unbound motif: " + motif)
            binding = bindings[motif]
            if "variants" in binding:
                binding = binding["variants"].get(f"{w}x{h}", {})
            if binding.get("collision") != "verified_empty":
                raise ValueError("Unverified collision: " + motif)
            tiles = binding["tiles"]
            if len(tiles) != h or any(len(row) != w for row in tiles):
                raise ValueError("Binding dimensions differ: " + motif)
            for dy, row in enumerate(tiles):
                for dx, tile in enumerate(row):
                    if tile is None:
                        continue
                    if type(tile) is not int or not 0 <= tile <= 255:
                        raise ValueError("Invalid native tile")
                    if rows[y+dy][x+dx] == ".":
                        overlay[(y+dy)*16+x+dx] = tile
        result[sid] = overlay
    return result

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("blueprint", "decor", "bindings", "out"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    load = lambda path: json.loads(path.read_text(encoding="utf-8"))
    a.out.write_text(json.dumps(compile_overlay(load(a.blueprint), load(a.decor), load(a.bindings)), indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
