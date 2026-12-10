"""Resolve compiled PAL layout edges into explicit segment/cell destinations.

Host-side integration contract only: no 6502 dispatcher or ROM writes.
"""
from collections.abc import Mapping


def resolve_segments(order, stages):
    if not order or len(set(order)) != len(order) or set(order) != set(stages):
        raise ValueError("Invalid campaign order")
    result = []
    for stage_index, stage in enumerate(order):
        manifest = stages[stage]
        locations = {}
        for row_index, row in enumerate(manifest["rows"]):
            if not row["slots"]:
                raise ValueError("Empty segment")
            cells = set()
            for screen, slot in row["slots"].items():
                if len(slot) != 3 or any(type(v) is not int for v in slot):
                    raise ValueError("Invalid slot")
                x, y, ordinal = slot
                if not (0 <= x < 8 and 0 <= y < 8 and 0 <= ordinal < 8):
                    raise ValueError("Slot outside native row")
                if screen in locations or (x, y) in cells:
                    raise ValueError("Duplicate screen or cell")
                cells.add((x, y))
                locations[screen] = (row_index, x, y, ordinal)
        edges = []
        seen = set()
        for source, target, kind in manifest["transitions"]:
            if source not in locations or target not in locations or source == target:
                raise ValueError("Invalid segment edge")
            if kind not in {"event", "right_boundary", "door", "return"}:
                raise ValueError("Unknown segment edge")
            key = (source, kind, target)
            if key in seen:
                raise ValueError("Duplicate segment edge")
            seen.add(key)
            a, b = locations[source], locations[target]
            if a[0] == b[0]:
                raise ValueError("Explicit edge must cross segments")
            edges.append({"source": source, "target": target, "kind": kind,
                          "from_slot": a, "to_slot": b})
        for edge in edges:
            if edge["kind"] in {"door", "return"}:
                reverse = "return" if edge["kind"] == "door" else "door"
                if (edge["target"], reverse, edge["source"]) not in seen:
                    raise ValueError("Unpaired bonus door")
        result.append({"stage": stage, "stage_index": stage_index,
                       "next_stage": order[stage_index + 1] if stage_index + 1 < len(order) else None,
                       "edges": edges})
    return result


def self_test():
    from pal_campaign_layout import bind_campaign_layout
    from compile_campaign import build
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    _, catalog = build([json.loads(p.read_text(encoding="utf-8"))
                        for p in sorted((root / "design/blueprints").glob("*.json"))], "1-1")
    ids = {stage: {screen: i + 1 for i, screen in enumerate(record["screens"])}
           for stage, record in catalog["stages"].items()}
    _, manifests = bind_campaign_layout(catalog, ids)
    route = resolve_segments(catalog["order"], manifests)
    assert len(route) == 12
    assert route[0]["next_stage"] == "1-2"
    assert route[-1]["next_stage"] is None
    assert sum(len(s["edges"]) for s in route) > 0
    print("Resolved host-side segment routes:", len(route),
          "stages,", sum(len(s["edges"]) for s in route), "explicit edges")


if __name__ == "__main__":
    self_test()
