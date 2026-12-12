#!/usr/bin/env python3
"""ROM-grounded, non-invasive stock actor bindings for the 12 authored stages.

Produces record rows, not ROM bytes or allocations. Stock occurrence in a
source PAL area proves the native ID/bank pairing, not combat or animation.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

from inspect_pal_music import MAIN_AREA_ADDRESSES, TABLE_ENTRIES
from pal_level_mechanics import encode_route
from restaurant_layout import BANK_BIAS, TABLE, records, word
from rom_patch import validate_rom

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "design/stock_actors/pal_stage_bindings.json"
BLUEPRINTS = ROOT / "design/blueprints"


def stock_area(rom, area):
    """Find exactly one config matching the verified PAL layout+object pair."""
    if area not in MAIN_AREA_ADDRESSES:
        raise ValueError(f"Unknown PAL area: {area}")
    matches = []
    for i in range(TABLE_ENTRIES):
        ptr = word(rom, TABLE + i * 2)
        if not 0x8000 <= ptr <= 0xC000 - 25:
            continue
        at = ptr + 16
        if (word(rom, at + 7) + BANK_BIAS,
                word(rom, at + 15) + BANK_BIAS) == MAIN_AREA_ADDRESSES[area]:
            c = rom[at:at + 25]
            matches.append({"config_offset": at, "sprite_bank": c[1],
                            "background_bank": c[0],
                            "palette_offset": word(rom, at + 22) + BANK_BIAS,
                            "stock_ids": {r[2] for r in records(
                                rom, word(rom, at + 15) + BANK_BIAS, 3)},
                            "stock_prize_types": sorted({r[1] >> 4 for r in records(
                                rom, word(rom, at + 13) + BANK_BIAS, 2)})})
    if len(matches) != 1:
        raise ValueError(f"{area}: expected one original PAL config, got {len(matches)}")
    return matches[0]


def audit(profile, rom):
    validate_rom(rom)
    if hashlib.sha256(rom).hexdigest() != profile["rom_sha256"]:
        raise ValueError("Profile does not match the provided PAL cartridge")
    if profile.get("schema") != 1 or len(profile.get("stages", {})) != 12:
        raise ValueError("Expected exactly twelve stage profiles")
    catalog = {}
    for stage, entry in profile["stages"].items():
        source = stock_area(rom, entry["source_area"])
        ids = entry["native_enemy_ids"]
        if not ids or any(type(i) is not int or i == 33 or
                          not 0 <= i < 255 or i not in source["stock_ids"] for i in ids):
            raise ValueError(f"{stage}: invalid / foreign bank / exit stock ID")
        if len(set(ids)) != len(ids):
            raise ValueError(f"{stage}: duplicate native enemy ID")
        if not {4, 5, 9}.issubset(source["stock_prize_types"]):
            raise ValueError(f"{stage}: required stock prize types absent from source area")
        catalog[stage] = {key: value for key, value in source.items() if key != "stock_ids"}
        catalog[stage]["native_enemy_ids"] = list(ids)
    return catalog


def blueprint_for_stage(stage):
    files = [p for p in BLUEPRINTS.glob("*.json") if p.name.startswith(stage + "-")]
    if len(files) != 1:
        raise ValueError(f"{stage}: missing or ambiguous blueprint")
    blueprint = json.loads(files[0].read_text(encoding="utf-8"))
    if blueprint.get("stage") != stage:
        raise ValueError(f"{stage}: blueprint identity mismatch")
    return blueprint


def bind_stage(stage, blueprint, slots, profile, rom, *, allow_candidate_bonus=False):
    """Use native_stage_records via encode_route without changing blueprints.

    Runtime/layout owner supplies screen -> (layout_x, layout_y, scroll_ordinal).
    This module never reserves slots. Prize type 9 is opt-in until pickup proof.
    """
    manifest = audit(profile, rom)
    if stage not in manifest or blueprint.get("stage") != stage:
        raise ValueError("Stage does not match the authenticated native profile")
    if not slots:
        raise ValueError("Runtime owner must supply at least one screen slot")
    ids = manifest[stage]["native_enemy_ids"]
    bp = copy.deepcopy(blueprint)
    overrides = bp.setdefault("assignments", {}).setdefault("objects", {})
    names = {f"stock-{i:02x}": ("objects", i) for i in ids}
    names["stock-crate05"] = ("prizes", 5)
    cursor = 0
    crate_cursor = 0
    has_bonus = False
    for screen in bp["screens"]:
        for y, row in enumerate(screen["rows"]):
            for x, marker in enumerate(row):
                if marker == "*":
                    has_bonus |= screen["id"] in slots
                elif marker == "b":
                    if crate_cursor % 3 == 2 and screen["id"] in slots:
                        if any(item["x"] == x and item["y"] == y for item in overrides.get(screen["id"], [])):
                            raise ValueError("Cannot overwrite an existing crate assignment")
                        overrides.setdefault(screen["id"], []).append({"x": x, "y": y, "id": "stock-crate05"})
                    crate_cursor += 1
                elif marker == "e":
                    tag = f"stock-{ids[cursor % len(ids)]:02x}"
                    cursor += 1
                    if screen["id"] in slots:
                        if any(item["x"] == x and item["y"] == y for item in overrides.get(screen["id"], [])):
                            raise ValueError("Cannot overwrite an existing actor assignment")
                        overrides.setdefault(screen["id"], []).append({"x": x, "y": y, "id": tag})
    if has_bonus and not allow_candidate_bonus:
        raise ValueError("Bonus marker needs opt-in: PAL prize type 9 pickup NOT verified")
    rows = encode_route(bp, slots,
                        {"b": ("prizes", 4), "e": ("objects", ids[0]),
                         "*": ("prizes", 9)}, names)
    if {r[2] for r in rows["objects"]} - set(ids):
        raise ValueError("Foreign native ID escaped source-bank validation")
    return {"stage": stage, "source_pal_area": profile["stages"][stage]["source_area"],
            "source_config": manifest[stage]["config_offset"],
            "required_sprite_bank": manifest[stage]["sprite_bank"],
            "required_palette_offset": manifest[stage]["palette_offset"],
            "objects": rows["objects"], "prizes": rows["prizes"],
            "native_crate_types": sorted({r[1] >> 4 for r in rows["prizes"]
                                          if r[1] >> 4 in (4, 5)}),
            "candidate_bonus_unverified": has_bonus}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--stage", help="Stage ID; omit to audit all twelve")
    parser.add_argument("--slots", type=Path, help="JSON map of screen to runtime slot")
    parser.add_argument("--allow-candidate-bonus", action="store_true")
    args = parser.parse_args()
    profile = json.loads(PROFILE.read_text(encoding="utf-8"))
    rom = args.rom.read_bytes()
    catalog = audit(profile, rom)
    if args.stage:
        if not args.slots:
            parser.error("--slots is required when compiling a stage")
        slots = json.loads(args.slots.read_text(encoding="utf-8"))
        result = bind_stage(args.stage, blueprint_for_stage(args.stage), slots,
                            profile, rom, allow_candidate_bonus=args.allow_candidate_bonus)
    else:
        result = catalog
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
