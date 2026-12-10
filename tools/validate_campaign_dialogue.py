"""Validate authored Russian dialogue against the campaign order.

This is a host-side check, not an NES text encoder or runtime event hook.
"""
import argparse
import json
from pathlib import Path


def validate_dialogue(catalog, order):
    if catalog.get("schema") != 1 or catalog.get("language") != "ru":
        raise ValueError("Unsupported dialogue catalog")
    if not order or len(order) != len(set(order)):
        raise ValueError("Invalid stage order")
    seen, covered, flags = set(), set(), set()
    last = -1
    for scene in catalog["scenes"]:
        key = scene["id"]
        if not isinstance(key, str) or not key or key in seen:
            raise ValueError("Invalid or duplicate scene ID")
        seen.add(key)
        stage = scene.get("stage")
        if stage is not None:
            if stage not in order or order.index(stage) < last:
                raise ValueError("Scene outside campaign order")
            last = order.index(stage)
            covered.add(stage)
        elif last >= 0:
            raise ValueError("Unscoped scene after campaign start")
        lines = scene["lines"]
        if not lines or any(not isinstance(line, list) or len(line) != 2
                            or any(not isinstance(s, str) or not s.strip()
                                   or any(ord(c) < 32 for c in s) for s in line)
                            for line in lines):
            raise ValueError("Invalid dialogue lines")
        for field in ("requires", "sets"):
            values = scene.get(field, [])
            if not isinstance(values, list) or any(not isinstance(v, str) or not v for v in values):
                raise ValueError("Invalid event flags")
            flags.update(values)
    if covered != set(order):
        raise ValueError("Dialogue does not cover every stage")
    return {"scenes": len(seen), "stages": len(covered), "event_flags": sorted(flags)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dialogue", type=Path)
    parser.add_argument("campaign_catalog", type=Path)
    args = parser.parse_args()
    print(json.dumps(validate_dialogue(
        json.loads(args.dialogue.read_text(encoding="utf-8")),
        json.loads(args.campaign_catalog.read_text(encoding="utf-8"))["order"]),
        ensure_ascii=False))


if __name__ == "__main__":
    main()
