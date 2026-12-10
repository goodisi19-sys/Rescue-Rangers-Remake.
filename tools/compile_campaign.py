#!/usr/bin/env python3
"""Compile semantic level blueprints into deterministic PRG bank files."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import tempfile

from bind_level_metatiles import bind_metatiles
from campaign_prg import pack_records
from compile_level_blueprint import compile_blueprint, verify_roundtrip
from pack_authoring_bank import decode, encode
from pal_campaign_layout import bind_campaign_layout
from pal_segment_routes import resolve_segments
from pal_segment_table import encode_routes

STAGE_ID = re.compile(r"[1-9][0-9]*-[1-9][0-9]*", re.ASCII)


def stage_id(value):
    return isinstance(value, str) and STAGE_ID.fullmatch(value) is not None


def campaign_order(levels, entry, allow_incomplete):
    seen = set()
    order = []
    current = entry
    if current not in levels:
        raise ValueError(f"Unknown campaign entry: {current}")
    while current is not None and current in levels:
        if current in seen:
            raise ValueError(f"Campaign route cycles at {current}")
        seen.add(current)
        order.append(current)
        current = levels[current]["exitTo"]
        if current is not None and not stage_id(current):
            raise ValueError(f"Invalid stage transition after {order[-1]}")
    if current is not None and not allow_incomplete:
        raise ValueError(f"Missing next level: {current}")
    if seen != levels.keys():
        raise ValueError(f"Levels disconnected from the campaign: {sorted(levels.keys() - seen)}")
    return order, current


def validate_assignments(key, screens, assignments):
    if not isinstance(assignments, dict) or assignments.keys() - {"music", "events", "objects"}:
        raise ValueError(f"{key}: invalid assignments")
    music = assignments.get("music")
    if music is not None and not cue_id(music):
        raise ValueError(f"{key}: invalid music assignment")
    events = assignments.get("events", {})
    if not isinstance(events, dict) or any(
        screen not in screens or not cue_id(cue) for screen, cue in events.items()
    ):
        raise ValueError(f"{key}: invalid screen event assignment")
    objects = assignments.get("objects", {})
    if not isinstance(objects, dict) or objects.keys() - screens.keys():
        raise ValueError(f"{key}: invalid screen object assignment")
    for screen_id, overrides in objects.items():
        if not isinstance(overrides, list):
            raise ValueError(f"{key}/{screen_id}: expected a list of object assignments")
        allowed = {
            (marker["x"], marker["y"])
            for marker in screens[screen_id]["markers"]
            if marker["kind"] in {"b", "e", "*", "D", "C", "!"}
        }
        for obj in overrides:
            if not isinstance(obj, dict) or obj.keys() != {"x", "y", "id"}:
                raise ValueError(f"{key}/{screen_id}: invalid object fields")
            position = (obj["x"], obj["y"])
            if any(type(axis) is not int for axis in position) or position not in allowed or not cue_id(obj["id"]):
                raise ValueError(f"{key}/{screen_id}: invalid or repeated object at {position}")
            allowed.remove(position)


def cue_id(cue):
    return isinstance(cue, str) and bool(cue.strip())


def build(blueprints, entry, allow_incomplete=False, bindings=None, *, native_screen_ids=None):
    levels = {}
    for src in blueprints:
        key = src["stage"]
        if not stage_id(key) or key in levels:
            raise ValueError(f"Invalid or duplicate stage: {key}")
        levels[key] = src
    order, next_stage = campaign_order(levels, entry, allow_incomplete)
    records = {}
    stages = {}
    for key in order:
        src = levels[key]
        bundle = compile_blueprint(src)
        verify_roundtrip(src, bundle)
        screens = {screen["id"]: screen for screen in bundle["screens"]}
        assignments = src.get("assignments", {})
        validate_assignments(key, screens, assignments)
        packed = encode(src)
        expected = [
            {field: screen[field] for field in ("id", "terrain_hex", "markers")}
            for screen in bundle["screens"]
        ]
        if decode(packed)["screens"] != expected:
            raise ValueError(f"{key}: packed data differs from validated blueprint")
        records[f"{key}/authoring"] = packed
        if bindings is not None:
            for screen, tiles in bind_metatiles(bundle, bindings).items():
                records[f"{key}/{screen}"] = tiles
        stages[key] = {
            "exitTo": src["exitTo"],
            "links": bundle["links"],
            "assignments": assignments,
            "screens": list(screens),
        }
    catalog = {
        "schema": 1,
        "entry": entry,
        "order": order,
        "unresolvedNext": next_stage,
        "stages": stages,
    }
    if native_screen_ids is not None:
        layout_records, layouts = bind_campaign_layout(catalog, native_screen_ids)
        records.update(layout_records)
        route_record = "campaign/segment-routes"
        records[route_record] = encode_routes(resolve_segments(order, layouts))
        catalog["segmentRoutes"] = {"schema": 1, "record": route_record,
                                    "status": "host_only"}
        for stage, layout in layouts.items():
            stages[stage]["nativeLayout"] = layout
    banks, catalog["records"] = pack_records(records)
    catalog["sha256"] = {str(bank): hashlib.sha256(data).hexdigest() for bank, data in banks.items()}
    return banks, catalog


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blueprints", nargs="+", type=Path)
    parser.add_argument("--entry", default="1-1")
    parser.add_argument("--allow-incomplete", action="store_true")
    parser.add_argument("--bindings", type=Path, help="Local metatile bindings JSON")
    parser.add_argument("--native-screen-ids", type=Path, help="Local JSON mapping stage and screen IDs to native screen bytes")
    parser.add_argument("--out", type=Path, help="New directory for output banks and catalog")
    args = parser.parse_args()
    try:
        sources = [json.loads(path.read_text(encoding="utf-8")) for path in args.blueprints]
        bindings = json.loads(args.bindings.read_text(encoding="utf-8")) if args.bindings else None
        native_screen_ids = None
        if args.native_screen_ids:
            native_screen_ids = json.loads(args.native_screen_ids.read_text(encoding="utf-8"))
            if not isinstance(native_screen_ids, dict):
                raise ValueError("Expected a JSON object of native screen IDs by stage")
        banks, catalog = build(
            sources, args.entry, args.allow_incomplete, bindings, native_screen_ids=native_screen_ids,
        )
        if args.out:
            if args.out.exists():
                raise ValueError("Choose a new output directory")
            with tempfile.TemporaryDirectory(dir=args.out.parent) as temp:
                staging = Path(temp) / "campaign"
                staging.mkdir()
                for bank, data in banks.items():
                    (staging / f"bank-{bank:02d}.bin").write_bytes(data)
                (staging / "catalog.json").write_text(
                    json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                )
                staging.rename(args.out)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    used = sum(record["size"] for record in catalog["records"].values())
    print(f"PASS: {len(sources)} levels, {used} bytes, {len(banks)} PRG banks occupied")
    if catalog["unresolvedNext"]:
        print(f"Next blueprint pending: {catalog['unresolvedNext']}")


if __name__ == "__main__":
    main()
