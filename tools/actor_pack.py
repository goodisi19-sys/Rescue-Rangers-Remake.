#!/usr/bin/env python3
"""Compile campaign actor, boss and mechanism data for the native engine.

The runtime in ``engine/actors.s`` is a small table-driven actor machine in the
engine bank.  This module validates an authored JSON description and packs:

* a per-stage actor index (pool offset, count, boss id);
* the actor pool (12-byte records: type, behavior, x, y, six params, flags);
* the boss phase table (hp, phase count, up to four 6-byte phases).

All coordinates use the native screen space: x is a pixel 0..255, y is the
foot pixel of the actor, matching the player variables ``$C0``/``$C2``.

Mechanism behaviours (type 1):
    1 steam_valve      p0 period, p1 open frames, p2 vent height
    2 moving_platform  p0 axis (0 horizontal, 1 vertical), p1 amplitude, p2 period
    3 rising_water     p0 start y, p1 frames per pixel
    4 conveyor         p0 direction (0 right, 1 left), p1 speed
    5 press            p0 period, p1 down frames
    6 electric_trap    p0 period, p1 on frames
    7 gear             p0 amplitude, p1 period
    8 magnetic_crane   p0 amplitude, p1 period
    9 wind_gust        p0 period, p1 on frames, p2 direction

Boss behaviours (type 2, behavior = boss id):
    1 Mole      burrow/emerge, thrown box, vulnerable after emerging
    2 Mepps     jump, thrown object, rest window
    3 Robo-Cat  dash, electric discharge, control block window
    4 Fat Cat   two-phase slam and steam vent

Nothing here reads or writes a ROM.  The output is plain bytes for bank 13.
"""
from __future__ import annotations

import argparse
import json

ACT_TABLE = 0x9300
ACT_POOL = 0x9340
ACT_ROWS = 0x9A00
ACT_BOSS = 0x9B00
STAGE_RECORD = 4
ACTOR_RECORD = 12
BOSS_RECORD = 32
PHASE_RECORD = 6
MAX_PHASES = 4
MAX_ACTORS = 12
MAX_STAGES = 16

MECHANISMS = {
    "steam_valve": 1,
    "moving_platform": 2,
    "rising_water": 3,
    "conveyor": 4,
    "press": 5,
    "electric_trap": 6,
    "gear": 7,
    "magnetic_crane": 8,
    "wind_gust": 9,
    "background_palette": 10,
}
BOSSES = {"mole": 1, "mepps": 2, "robo_cat": 3, "fat_cat": 4}
BOSS_ATTACKS = {"emerge": 1, "jump": 2, "dash": 3, "slam": 4}


class ActorError(ValueError):
    """Raised for invalid actor or boss configuration."""


def _cell(value, name):
    if (not isinstance(value, (list, tuple)) or len(value) != 2
            or any(type(part) is not int for part in value)):
        raise ActorError(f"{name}: expected [x, y] cell")
    x, y = value
    if not (0 <= x < 16 and 0 <= y < 15):
        raise ActorError(f"{name}: cell outside the 16x15 screen")
    return x, y


def _byte(value, name, low=0, high=255):
    if type(value) is not int or not low <= value <= high:
        raise ActorError(f"{name}: expected an integer in {low}..{high}")
    return value


def _behaviour(entry, name):
    if not isinstance(entry, dict):
        raise ActorError(f"{name}: expected an object")
    if entry.get("type") == "mechanism":
        behavior = MECHANISMS.get(entry.get("behavior"))
        if behavior is None:
            raise ActorError(f"{name}: unknown mechanism {entry.get('behavior')!r}")
        return 1, behavior
    raise ActorError(f"{name}: type must be 'mechanism'")


def _row(entry, name):
    row = entry.get("row")
    if type(row) is not int or not 0 <= row < 8:
        raise ActorError(f"{name}: row must be 0..7")
    return row


def encode_mechanism(entry, name):
    x, y = _cell(entry.get("cell"), name)
    row = _row(entry, name)
    kind, behavior = _behaviour(entry, name)
    params = entry.get("params", [])
    if not isinstance(params, list) or len(params) > 6:
        raise ActorError(f"{name}: params must be a list of at most six bytes")
    params = [_byte(value, f"{name}.params[{index}]") for index, value in enumerate(params)]
    params += [0] * (6 - len(params))
    # params[0] may be a period of 0, which would stall the cycle; require >=1
    # for the behaviours that divide by it.
    if behavior in (1, 5, 6, 9) and params[0] == 0:
        raise ActorError(f"{name}: period must be at least one frame")
    if behavior in (7, 8) and params[0] > 7:
        raise ActorError(f"{name}: shift must be 0..7")
    if behavior == 3 and params[1] > 7:
        raise ActorError(f"{name}: water shift must be 0..7")
    if behavior == 3 and params[1] == 0:
        raise ActorError(f"{name}: rising water needs a nonzero rate")
    if behavior == 2 and params[0] > 1:
        raise ActorError(f"{name}: moving platform axis is 0 or 1")
    if behavior == 4 and params[0] > 1:
        raise ActorError(f"{name}: conveyor direction is 0 or 1")
    if behavior == 9 and params[2] > 1:
        raise ActorError(f"{name}: wind direction is 0 or 1")
    if behavior == 10:
        if params[0] not in (9, 10, 11, 13, 14, 15):
            raise ActorError(f"{name}: background cycle must use a color in palette 2 or 3")
        for index in (1, 2):
            _byte(params[index], f"{name}.params[{index}]", high=0x3F)
    return bytes((kind, behavior, x * 16 + 8, y * 16 + 8, *params, row, 0))


def encode_boss(stage, definition):
    if not isinstance(definition, dict):
        raise ActorError(f"{stage}: boss must be an object")
    boss_id = BOSSES.get(definition.get("boss"))
    if boss_id is None:
        raise ActorError(f"{stage}: unknown boss {definition.get('boss')!r}")
    hp = _byte(definition.get("hp"), f"{stage}.hp", 1, 99)
    row = _row(definition, f"{stage}.boss")
    phases = definition.get("phases")
    if not isinstance(phases, list) or not 1 <= len(phases) <= MAX_PHASES:
        raise ActorError(f"{stage}: needs 1..{MAX_PHASES} phases")
    phase_bytes = bytearray((hp, len(phases)))
    for index, phase in enumerate(phases):
        if not isinstance(phase, dict):
            raise ActorError(f"{stage}.phases[{index}]: expected an object")
        attack = BOSS_ATTACKS.get(phase.get("attack"))
        if attack is None:
            raise ActorError(f"{stage}.phases[{index}]: unknown attack")
        duration = _byte(phase.get("duration"), f"{stage}.phases[{index}].duration", 1, 255)
        vulnerable = _byte(phase.get("vulnerable"), f"{stage}.phases[{index}].vulnerable", 1, 255)
        telegraph = _byte(phase.get("telegraph", 20), f"{stage}.phases[{index}].telegraph", 1, 120)
        phase_bytes.extend((duration, attack, telegraph, vulnerable,
                            _byte(phase.get("param", 0), f"{stage}.phases[{index}].param"),
                            _byte(phase.get("speed", 1), f"{stage}.phases[{index}].speed", 1, 8)))
    if len(phase_bytes) > BOSS_RECORD:
        raise ActorError(f"{stage}: boss record exceeds {BOSS_RECORD} bytes")
    phase_bytes.extend(b"\x00" * (BOSS_RECORD - len(phase_bytes)))
    return boss_id, bytes(phase_bytes), row


def build(stages_order, config):
    """Return ``(table_bytes, manifest)`` for the campaign actor data.

    ``config`` is the parsed JSON: ``{"stages": {stage: [mechanisms]},
    "bosses": {stage: {...}}}``.  Stages missing from both maps get an empty
    actor list.
    """
    if not isinstance(config, dict) or set(config) - {"schema", "stages", "bosses"}:
        raise ActorError("Invalid actor configuration")
    if config.get("schema") != 1:
        raise ActorError("Actor configuration schema must be 1")
    stages = config.get("stages", {})
    bosses = config.get("bosses", {})
    if not isinstance(stages, dict) or not isinstance(bosses, dict):
        raise ActorError("stages and bosses must be objects")
    if len(stages_order) > MAX_STAGES:
        raise ActorError(f"At most {MAX_STAGES} stages are supported")
    unknown = (set(stages) | set(bosses)) - set(stages_order)
    if unknown:
        raise ActorError(f"Unknown stages: {sorted(unknown)}")
    index = bytearray()
    pool = bytearray()
    boss_table = bytearray(b"\xff" * (BOSS_RECORD * MAX_STAGES))
    boss_ids = {}
    boss_rows = {}
    manifest = {"schema": 1, "stages": {}, "pool": ACT_POOL}
    for stage in stages_order:
        entries = stages.get(stage, [])
        if not isinstance(entries, list):
            raise ActorError(f"{stage}: actors must be a list")
        boss = bosses.get(stage)
        if boss:
            boss_id, record, boss_row = encode_boss(stage, boss)
            boss_ids[stage] = boss_id
            boss_rows[stage] = boss_row
            boss_table[boss_id * BOSS_RECORD:(boss_id + 1) * BOSS_RECORD] = record
            arena = _cell(boss.get("cell", [8, 12]), f"{stage}.cell")
            entries = list(entries) + [{
                "type": "boss", "behavior": boss.get("boss"),
                "cell": list(arena), "params": [],
            }]
        if len(entries) > MAX_ACTORS:
            raise ActorError(f"{stage}: at most {MAX_ACTORS} actors")
        offset = len(pool)
        for number, entry in enumerate(entries):
            if isinstance(entry, dict) and entry.get("type") == "boss":
                if not boss:
                    raise ActorError(f"{stage}: boss actor without a boss record")
                boss_id = BOSSES.get(entry.get("behavior"))
                if boss_id is None or boss_id != boss_ids.get(stage):
                    raise ActorError(f"{stage}: boss actor does not match the boss record")
                x, y = _cell(entry.get("cell"), f"{stage}.boss.cell")
                pool.extend(bytes((2, boss_id, x * 16 + 8, y * 16 + 8,
                                   0, 0, 0, 0, 0, 0, boss_row, 0)))
            else:
                pool.extend(encode_mechanism(entry, f"{stage}.actors[{number}]"))
        if len(pool) > BOSS_RECORD and len(pool) > 0x9B00 - ACT_POOL:
            raise ActorError("Actor pool exceeds its reserved span")
        index.extend((offset & 0xFF, offset >> 8, len(entries), boss_ids.get(stage, 0)))
        manifest["stages"][stage] = {
            "offset": offset, "count": len(entries), "boss": boss_ids.get(stage, 0),
            "actors": entries,
        }
    if len(index) > ACT_POOL - ACT_TABLE:
        raise ActorError("Stage actor index overlaps the actor pool")
    pool_bytes = bytearray(index.ljust(ACT_POOL - ACT_TABLE, b"\xff"))
    if len(pool_bytes) + len(pool) > ACT_ROWS - ACT_TABLE:
        raise ActorError("Actor pool exceeds its reserved span")
    pool_bytes.extend(pool)
    pool_bytes.extend(b"\xff" * (ACT_ROWS - ACT_TABLE - len(pool_bytes)))
    boss_bytes = bytearray(boss_table)
    boss_bytes.extend(b"\xff" * (0xA000 - ACT_BOSS - len(boss_bytes)))
    manifest["rows"] = boss_rows
    manifest["poolBytes"] = len(pool_bytes)
    manifest["bossBytes"] = len(boss_bytes)
    return {"pool": bytes(pool_bytes), "boss": bytes(boss_bytes)}, manifest


def self_test():
    order = ["1-1", "2-2"]
    config = {
        "schema": 1,
        "stages": {"1-1": [
            {"type": "mechanism", "behavior": "steam_valve", "cell": [3, 10], "row": 0,
             "params": [128, 16, 40]},
            {"type": "mechanism", "behavior": "moving_platform", "cell": [6, 8], "row": 0,
             "params": [1, 32, 96]},
        ]},
        "bosses": {"2-2": {
            "boss": "mole", "hp": 5, "cell": [8, 12], "row": 1,
            "phases": [
                {"attack": "emerge", "duration": 90, "vulnerable": 40, "telegraph": 20},
                {"attack": "emerge", "duration": 70, "vulnerable": 32, "telegraph": 14},
            ],
        }},
    }
    tables, manifest = build(order, config)
    assert len(tables["pool"]) == ACT_ROWS - ACT_TABLE
    assert len(tables["boss"]) == 0xA000 - ACT_BOSS
    assert manifest["stages"]["1-1"]["count"] == 2
    assert manifest["stages"]["2-2"]["boss"] == 1
    index = tables["pool"][:ACT_POOL - ACT_TABLE]
    assert index[0] == 0 and index[2] == 2
    first = tables["pool"][ACT_POOL - ACT_TABLE:ACT_POOL - ACT_TABLE + 12]
    assert first[:4] == bytes((1, 1, 56, 168)), first
    assert first[10] == 0
    boss = tables["boss"][32:]
    assert boss[0] == 5 and boss[1] == 2
    for broken in (
        {"schema": 1, "stages": {"9-9": []}},
        {"schema": 1, "stages": {"1-1": [{"type": "mechanism", "behavior": "nope"}]}},
        {"schema": 1, "stages": {"1-1": [{"type": "mechanism", "behavior": "press",
                                         "cell": [0, 0], "params": [0, 10]}]}},
        {"schema": 1, "bosses": {"2-2": {"boss": "nope"}}},
    ):
        try:
            build(order, broken)
        except ActorError:
            pass
        else:
            raise AssertionError(f"Invalid actor config accepted: {broken}")
    print("PASS: actor records, boss phases, table sizes and invalid-input guards")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["self-test"])
    args = parser.parse_args()
    if args.command == "self-test":
        self_test()


if __name__ == "__main__":
    main()
