#!/usr/bin/env python3
"""Bind semantic terrain to externally verified NES metatile profiles."""

import argparse

from compile_level_blueprint import TERRAIN

COLLISION_BY_SYMBOL = {
    ".": "empty",
    "#": "solid",
    "=": "platform",
    "~": "hazard",
}


def bind_metatiles(compiled_bundle, bindings):
    """Return screen ID -> 240 metatile bytes, without modifying a ROM.

    The profile maps terrain symbols to objects with a metatile byte and
    collision class. It must come from separate verification for the target
    engine revision and tileset. Markers stay in the authoring bundle.
    """
    if (
        not isinstance(compiled_bundle, dict)
        or type(compiled_bundle.get("schema")) is not int
        or compiled_bundle["schema"] != 1
        or compiled_bundle.get("kind") != "unbound_authoring_bundle"
        or compiled_bundle.get("terrain_codes") != TERRAIN
        or compiled_bundle.get("dimensions") != {"width": 16, "height": 15}
    ):
        raise ValueError("Expected a compiled 16x15 semantic bundle")
    if not isinstance(bindings, dict):
        raise ValueError("Metatile bindings must be a mapping")

    metatiles_by_code = {}
    classes_by_metatile = {}
    for symbol, entry in bindings.items():
        if symbol not in COLLISION_BY_SYMBOL:
            raise ValueError(f"Unknown terrain symbol: {symbol!r}")
        if not isinstance(entry, dict) or set(entry) != {"metatile", "collision"}:
            raise ValueError(f"Invalid metatile binding for {symbol!r}")
        metatile = entry["metatile"]
        collision = entry["collision"]
        if type(metatile) is not int or not 0 <= metatile <= 255:
            raise ValueError(f"Metatile for {symbol!r} must be a byte")
        if collision != COLLISION_BY_SYMBOL[symbol]:
            raise ValueError(f"Wrong collision class for {symbol!r}: {collision!r}")
        if classes_by_metatile.setdefault(metatile, collision) != collision:
            raise ValueError(f"Metatile {metatile} has incompatible collision classes")
        metatiles_by_code[TERRAIN[symbol]] = metatile

    screens = compiled_bundle.get("screens")
    if not isinstance(screens, list) or not screens:
        raise ValueError("Compiled bundle must contain at least one screen")
    result = {}
    for screen in screens:
        if not isinstance(screen, dict):
            raise ValueError("Invalid compiled screen")
        screen_id = screen.get("id")
        if not isinstance(screen_id, str) or not screen_id or screen_id in result:
            raise ValueError(f"Invalid or duplicate screen ID: {screen_id!r}")
        terrain = screen.get("terrain_hex")
        if not isinstance(terrain, str):
            raise ValueError(f"{screen_id}: terrain must be hexadecimal")
        try:
            codes = bytes.fromhex(terrain)
        except ValueError as exc:
            raise ValueError(f"{screen_id}: invalid terrain hexadecimal") from exc
        if len(codes) != 240:
            raise ValueError(f"{screen_id}: expected 240 terrain codes")
        missing = sorted(set(codes).difference(metatiles_by_code))
        if missing:
            raise ValueError(f"{screen_id}: unbound or unknown terrain codes {missing}")
        result[screen_id] = bytes(metatiles_by_code[code] for code in codes)
    return result


def self_test():
    bundle = {
        "schema": 1,
        "kind": "unbound_authoring_bundle",
        "terrain_codes": TERRAIN,
        "dimensions": {"width": 16, "height": 15},
        "screens": [{"id": "S01", "terrain_hex": bytes([0, 1, 2, 3] * 60).hex()}],
    }
    bindings = {
        symbol: {"metatile": 40 + code, "collision": COLLISION_BY_SYMBOL[symbol]}
        for symbol, code in TERRAIN.items()
    }
    assert bind_metatiles(bundle, bindings) == {"S01": bytes([40, 41, 42, 43] * 60)}
    for invalid in (
        {**bindings, ".": {"metatile": True, "collision": "empty"}},
        {**bindings, ".": {"metatile": 256, "collision": "empty"}},
        {**bindings, ".": {"metatile": 40, "collision": "solid"}},
        {**bindings, ".": {"metatile": 41, "collision": "empty"}},
        {key: value for key, value in bindings.items() if key != "~"},
    ):
        try:
            bind_metatiles(bundle, invalid)
        except ValueError:
            continue
        raise AssertionError(f"Invalid bindings accepted: {invalid!r}")
    for invalid_screens in (
        [{"id": "S01", "terrain_hex": "00"}],
        [{"id": "S01", "terrain_hex": "ff" * 240}],
        bundle["screens"] * 2,
    ):
        try:
            bind_metatiles({**bundle, "screens": invalid_screens}, bindings)
        except ValueError:
            continue
        raise AssertionError("Invalid compiled screens accepted")
    print("PASS: terrain binding, byte bounds, completeness, collision classes, screen validation")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", required=True)
    parser.parse_args()
    self_test()
