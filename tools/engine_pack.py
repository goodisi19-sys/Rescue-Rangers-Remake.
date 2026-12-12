#!/usr/bin/env python3
"""Compile the authoring campaign into a native, table-driven engine image.

The original PAL engine loads one 25-byte ``config`` per sublevel.  The campaign
is linearised into an ordered list of segments; every segment is one native
config plus a small engine record that says how the player leaves it.  The
linearisation is data only: no per-level 6502 code.

Segment order for one stage (native rows come from ``pal_campaign_layout``):

    row0 -> [bonus room -> continuation of row0] -> row1 -> [..] -> rowN

A bonus room is optional: standing on the door cell jumps to the bonus
segment, the room's exit cell jumps to the continuation segment, and the right
boundary of the same row jumps straight to the next row.  All three are plain
records in the transition table, so the engine needs no scratch RAM or save
stack: the campaign cursor stays in the native ``$73`` step variable.

Bank allocation (inside reserved expanded PRG banks 8-14):

    bank 8,9,10 screen metatile pages (256-byte aligned, 240 bytes used)
    bank 11     native 8x8 layout rows
    bank 13    engine code and stage / trigger / screen tables
    bank 12,14 campaign configs (32-byte stride, up to 128 per bank)

Nothing here writes a ROM or reads a commercial image.
"""
from __future__ import annotations

import argparse

CONFIG_BASE = 0xA000
CONFIG_STRIDE = 32
CONFIG_BANKS = (14, 12)
CONFIG_PER_BANK = 0x1000 // CONFIG_STRIDE
# The native step cursor is one byte, so 255 is the hard route limit.  Two
# config banks hold 256 records; the cursor is the tighter bound.
SEGMENT_MAX = 255
CONFIG_CAPACITY = CONFIG_PER_BANK * len(CONFIG_BANKS)
FINISH_STEP = 255
SCREEN_BANKS = (8, 9, 10)
SCREENS_PER_BANK = 64
SCREEN_SIZE = 240
SCREEN_PAGE = 256
LAYOUT_BANK = 11
LAYOUT_BASE = 0x8000
ENGINE_BANK = 13
TABLE_BASE = {"stage": 0x8000, "trigger": 0x8100, "screen": 0x8B00}
CODE_BASE = 0xA000
STAGE_RECORD = 8
TRIGGER_FIELDS = 5
TRIGGERS_PER_SEGMENT = 2
TRIGGER_PAGE = 0x100
SCREEN_PAGE_TABLE = 0x8900
SLOT_BASE = 33
DIALOG_PAYLOAD = 0xB000
DIALOG_EVENTS = 0xB600
DIALOG_STORY = 0xB700
DIALOG_BOSS = 0xB800
ACT_TABLE = 0x9300
ACT_ROWS = 0x9A00
ACT_BOSS = 0x9B00
KIND_NONE, KIND_BOUNDARY, KIND_CELL, KIND_FINISH, KIND_BOSS_EXIT = 0, 1, 2, 3, 4
# PAL controller replay reaches the right boundary around X=238; the
# previous 248 trigger was unreachable. The camera check still requires
# the final native cell, preventing early advancement.
BOUNDARY_EXIT_X = 220
FLAG_ENTRY, FLAG_BONUS, FLAG_BOSS, FLAG_FINAL = 1, 2, 4, 8


class CampaignError(ValueError):
    """Raised when campaign data cannot be represented by the engine."""


def screen_address(slot: int) -> int:
    """Virtual address the native screen reader computes for an engine slot."""
    if not 0 <= slot < 8:
        raise CampaignError("Screen slot out of range")
    return 0x8000 + 0x120 + SCREEN_SIZE * (SLOT_BASE + slot)


def _check_cell(cell, name):
    if (not isinstance(cell, (tuple, list)) or len(cell) != 2
            or any(type(value) is not int for value in cell)
            or not (0 <= cell[0] < 16 and 0 <= cell[1] < 15)):
        raise CampaignError(f"{name}: invalid screen cell {cell!r}")
    return (cell[0], cell[1])


def _spawn(marker):
    x, y = _check_cell(marker, "player marker")
    return x * 16 + 8, (y + 1) * 16


def _trigger(kind, cell_x=0, cell_y=0, target=0, camera=0):
    return (kind, cell_x, cell_y, target, camera)


def _layout_rows(manifest):
    rows = manifest["rows"]
    bonus_rows = set()
    for source, target, kind in manifest["transitions"]:
        if kind == "return":
            for index, row in enumerate(rows):
                if source in row["slots"]:
                    bonus_rows.add(index)
    main = [(index, row) for index, row in enumerate(rows) if index not in bonus_rows]
    return main, rows, bonus_rows


def _door_cells(bundle, screen_id):
    """Return the door cell for a screen from its authored ``D`` marker."""
    if isinstance(bundle, dict):
        explicit = bundle.get("doors")
        if explicit:
            for door in explicit:
                if not isinstance(door, dict) or set(door) != {"screen", "cell"}:
                    raise CampaignError("Blueprint doors need screen and cell")
                if door["screen"] == screen_id:
                    return _check_cell(door["cell"], "door")
        for screen in bundle.get("screens", ()):
            if screen.get("id") != screen_id:
                continue
            for marker in screen.get("markers", ()):
                if marker.get("kind") == "D":
                    return _check_cell((marker["x"], marker["y"]), "door marker")
    # Fallback keeps the door clear of the right-boundary threshold.
    return (13, 12)


def _entry_spawn(bundle, screen_id):
    for screen in bundle["screens"]:
        if screen["id"] != screen_id:
            continue
        for marker in screen.get("markers", ()):
            if marker["kind"] == "P":
                return _spawn((marker["x"], marker["y"]))
    return 24, 192


def build(catalog, layouts, bindings, blueprints, template, *, music=None, bonus_music=None,
          actor_tables=None, boss_rows=None, dialogue=None):
    """Return an engine image for the whole campaign.

    ``layouts`` is ``bind_campaign_layout``'s per-stage manifest,
    ``bindings[stage][screen]`` is the 240-byte native metatile row and
    ``blueprints[stage]`` is the *compiled* authored level (entry marker and
    optional door cells).
    """
    order = catalog["order"]
    if not order or len(set(order)) != len(order):
        raise CampaignError("Invalid campaign order")
    if len(template) != 25:
        raise CampaignError("Native config template must be 25 bytes")
    if music is not None and (not isinstance(music, dict) or set(music) != set(order)
            or any(type(value) is not int or not 0 <= value <= 255 for value in music.values())):
        raise CampaignError("Music table must assign a byte to every campaign stage")
    if bonus_music is not None and (type(bonus_music) is not int or not 0 <= bonus_music <= 255):
        raise CampaignError("Bonus music must be a command byte")
    music = music or {}
    page_of = {}
    segments = []
    stage_records = []
    for stage_index, stage in enumerate(order):
        manifest = layouts.get(stage)
        if manifest is None:
            raise CampaignError(f"{stage}: missing native layout manifest")
        main_rows, rows, bonus_rows = _layout_rows(manifest)
        if not main_rows:
            raise CampaignError(f"{stage}: no main rows")
        # row index -> door source screen
        doors = {}
        for source, target, kind in manifest["transitions"]:
            if kind != "door":
                continue
            for row_index, row in enumerate(rows):
                if source in row["slots"] and row_index not in bonus_rows:
                    doors.setdefault(row_index, []).append((source, target))
        first_step = len(segments)
        for main_index, (row_index, row) in enumerate(main_rows):
            screens = sorted(row["slots"], key=lambda name: row["slots"][name][2])
            stage_blueprint = blueprints[stage]
            if main_index == 0:
                spawn_cell = _check_cell((row["slots"][screens[0]][0], row["slots"][screens[0]][1]),
                                         "entry layout cell")
                pixel_spawn = _entry_spawn(stage_blueprint, screens[0])
                kind = "entry"
                flags = FLAG_ENTRY
            else:
                spawn_cell = (row["slots"][screens[0]][0], row["slots"][screens[0]][1])
                pixel_spawn = (24, 192)
                kind = "main"
                flags = 0
            segments.append({
                "stage": stage, "stage_index": stage_index, "row": row_index,
                "kind": kind, "screens": screens, "spawn_cell": spawn_cell,
                "pixel_spawn": pixel_spawn, "flags": flags, "music": music.get(stage, 0),
                "layout_row": row_index, "doors": list(doors.get(row_index, [])),
            })
            if len(doors.get(row_index, [])) > 1:
                raise CampaignError(f"{stage}: more than one bonus door per row")
            for source, target in doors.get(row_index, []):
                bonus_row = next(index for index, item in enumerate(rows) if target in item["slots"])
                door_cell = _door_cells(stage_blueprint, source)
                exit_cell = _door_cells(stage_blueprint, target)
                segments.append({
                    "stage": stage, "stage_index": stage_index, "row": bonus_row,
                    "kind": "bonus", "screens": [target],
                    "spawn_cell": (0, 12),
                    "pixel_spawn": (exit_cell[0] * 16 + 8, (exit_cell[1] + 1) * 16),
                    "flags": FLAG_BONUS, "music": music.get(stage, 0) if bonus_music is None else bonus_music,
                    "layout_row": bonus_row, "exit_cell": exit_cell,
                })
                segments.append({
                    "stage": stage, "stage_index": stage_index, "row": row_index,
                    "kind": "main", "screens": screens,
                    "spawn_cell": (row["slots"][source][0], row["slots"][source][1]),
                    "pixel_spawn": (door_cell[0] * 16 + 8, (door_cell[1] + 1) * 16),
                    "flags": 0, "music": music.get(stage, 0),
                    "layout_row": row_index, "continuation": True,
                    "door_cell": door_cell,
                    "door_camera": row["slots"][source][2],
                })
        checkpoint = first_step
        for screen in blueprints[stage].get("screens", ()):
            if any(marker.get("kind") == "C" for marker in screen.get("markers", ())):
                for index in range(first_step, len(segments)):
                    if screen["id"] in segments[index]["screens"]:
                        checkpoint = index
                        break
                break
        stage_records.append({
            "stage": stage, "index": stage_index, "first": first_step,
            "count": len(segments) - first_step, "music": music.get(stage, 0),
            "boss": len(segments) - 1, "checkpoint": checkpoint,
        })
    total = len(segments)
    for step, segment in enumerate(segments):
        segment["step"] = step
    if total > SEGMENT_MAX:
        raise CampaignError(f"{total} segments exceed the 8-bit step cursor")
    if total > CONFIG_CAPACITY:
        raise CampaignError(f"{total} segments exceed the config bank capacity")

    # Triggers: every segment has a boundary exit; optional bonus entry.
    for index, segment in enumerate(segments):
        following = index + 1
        if index == total - 1:
            camera = max(0, len(segment["screens"]) - 1)
            segment["triggers"] = [_trigger(KIND_BOUNDARY, 0, BOUNDARY_EXIT_X, FINISH_STEP, camera)]
            continue
        if segment["kind"] == "bonus":
            cell = segment["exit_cell"]
            segment["triggers"] = [_trigger(KIND_CELL, cell[0], cell[1], following, 0)]
            continue
        if not segment.get("continuation") and following < total and segments[following]["kind"] == "bonus":
            target = following + 2
        else:
            target = following
        camera = max(0, len(segment["screens"]) - 1)
        segment["triggers"] = [_trigger(KIND_BOUNDARY, 0, BOUNDARY_EXIT_X, target, camera)]
        if segment.get("doors"):
            source, _target = segment["doors"][0]
            cell = _door_cells(blueprints[segment["stage"]], source)
            source = segment["doors"][0][0]
            door_camera = layouts[segment["stage"]]["rows"][segment["row"]]["slots"][source][2]
            segment["triggers"].append(
                _trigger(KIND_CELL, cell[0], cell[1], following, door_camera))
    # Boss exits: the last segment of a boss row only opens after the fight.
    for stage, row in (boss_rows or {}).items():
        candidates = [index for index, segment in enumerate(segments)
                      if segment["stage"] == stage and segment["row"] == row]
        if not candidates:
            raise CampaignError(f"{stage}: boss row {row} has no segment")
        index = candidates[-1]
        kind, cell_x, cell_y, target, camera = segments[index]["triggers"][0]
        segments[index]["triggers"][0] = _trigger(KIND_BOSS_EXIT, cell_x, cell_y, target, camera)
        segments[index]["kind"] = "boss"
    for segment in segments:
        if len(segment["triggers"]) > TRIGGERS_PER_SEGMENT:
            raise CampaignError("Too many triggers on one segment")
        for item in segment["triggers"]:
            kind, cell_x, cell_y, target, camera = item
            if kind not in (KIND_BOUNDARY, KIND_CELL, KIND_FINISH, KIND_BOSS_EXIT):
                raise CampaignError("Invalid trigger kind")
            if kind == KIND_FINISH:
                continue
            if target != FINISH_STEP and not 0 <= target < total:
                raise CampaignError("Trigger target outside the campaign")
            if not 0 <= camera < 8:
                raise CampaignError("Trigger camera outside the native row")
            if kind in (KIND_BOUNDARY, KIND_BOSS_EXIT):
                if not 0 <= cell_y <= 255:
                    raise CampaignError("Boundary threshold outside a byte")
            elif not (0 <= cell_x < 16 and 0 <= cell_y < 15):
                raise CampaignError("Trigger cell outside a screen")

    # Screen pages.
    for segment in segments:
        segment["pages"] = []
        for screen in segment["screens"]:
            data = bindings.get(segment["stage"], {}).get(screen)
            if data is None:
                raise CampaignError(f"{segment['stage']}/{screen}: missing native screen data")
            if len(data) != SCREEN_SIZE:
                raise CampaignError(f"{segment['stage']}/{screen}: expected {SCREEN_SIZE} bytes")
            key = (segment["stage"], screen)
            if key not in page_of:
                page_of[key] = len(page_of)
            page = page_of[key]
            if page >= len(SCREEN_BANKS) * SCREENS_PER_BANK:
                raise CampaignError("Screen capacity exceeded")
            segment["pages"].append((page, data))

    # Layout rows: engine slot ids replace native screen ids.
    layout_images = bytearray()
    layout_offsets = {}
    for stage in order:
        manifest = layouts[stage]
        for row_index, row in enumerate(manifest["rows"]):
            slots = sorted(row["slots"].items(), key=lambda item: item[1][2])
            if len(slots) > 8:
                raise CampaignError(f"{stage}/{row_index}: more than eight screens")
            layout = bytearray(64)
            scroll = bytearray(64)
            for ordinal, (screen, (x, y, _)) in enumerate(slots):
                if not (0 <= x < 8 and 0 <= y < 8):
                    raise CampaignError(f"{stage}/{row_index}: invalid slot")
                layout[y * 8 + x] = SLOT_BASE + ordinal
                if ordinal + 1 < len(slots):
                    scroll[y * 8 + x] = 0x80
            layout_offsets[(stage, row_index)] = len(layout_images)
            layout_images.extend(layout + scroll)
    if len(layout_images) > 0x3FFF:
        raise CampaignError("Layout rows exceed one PRG bank")
    # Empty native object/prize stream terminator shared by every segment until
    # the native stream readers are wired to the expansion banks.
    empty_stream = LAYOUT_BASE + len(layout_images)
    layout_images.append(0xFF)

    # Configs.
    configs = bytearray()
    for step, segment in enumerate(segments):
        config = bytearray(template)
        config[2:4] = bytes(segment["spawn_cell"])
        config[4:6] = bytes(segment["pixel_spawn"])
        config[19] = segment["music"]
        config[7:9] = (LAYOUT_BASE + layout_offsets[(segment["stage"], segment["layout_row"])]).to_bytes(2, "little")
        config[9:11] = (LAYOUT_BASE + layout_offsets[(segment["stage"], segment["layout_row"])] + 64).to_bytes(2, "little")
        config[13:15] = empty_stream.to_bytes(2, "little")
        config[15:17] = empty_stream.to_bytes(2, "little")
        flags = segment["flags"]
        if step == total - 1:
            flags = FLAG_FINAL
        segment["flags"] = flags
        config = bytes(config) + bytes((
            flags, segment["stage_index"], step & 0xFF, len(segment["screens"]),
            configs and 0 or 0, 0, 0,
        ))
        if len(config) != CONFIG_STRIDE:
            raise CampaignError("Config record size mismatch")
        configs.extend(config)
        segment["config_offset"] = step * CONFIG_STRIDE

    stage_table = bytearray()
    for record in stage_records:
        stage_table.extend((
            record["first"], record["count"], record["checkpoint"],
            record["boss"], 0, record["music"], 0, 0,
        ))
    if len(stage_table) > TABLE_BASE["trigger"] - TABLE_BASE["stage"]:
        raise CampaignError("Stage table overlaps the trigger table")
    trigger_pages = bytearray()
    for field in range(TRIGGER_FIELDS * TRIGGERS_PER_SEGMENT):
        page = bytearray(b"\x00" * TRIGGER_PAGE)
        for step, segment in enumerate(segments):
            triggers = list(segment["triggers"])
            while len(triggers) < TRIGGERS_PER_SEGMENT:
                triggers.append(_trigger(KIND_NONE))
            page[step] = triggers[field // TRIGGER_FIELDS][field % TRIGGER_FIELDS]
        trigger_pages.extend(page)
    screen_pages = bytearray()
    for step, segment in enumerate(segments):
        entries = [page for page, _data in segment["pages"]][:8]
        while len(entries) < 8:
            entries.append(0)
        for page in entries:
            if not 0 <= page < len(SCREEN_BANKS) * SCREENS_PER_BANK:
                raise CampaignError("Screen page out of range")
            screen_pages.append(page)
    if TABLE_BASE["screen"] + len(screen_pages) > CODE_BASE:
        raise CampaignError("Screen page table exceeds the engine bank")
    if len(stage_table) > TABLE_BASE["trigger"] - TABLE_BASE["stage"]:
        raise CampaignError("Stage table overlaps the trigger table")
    if TABLE_BASE["screen"] + len(screen_pages) > CODE_BASE:
        raise CampaignError("Screen page table exceeds the engine bank")

    screen_banks = {}
    for key, page in page_of.items():
        stage, screen = key
        data = bindings.get(stage, {}).get(screen)
        if data is None or len(data) != SCREEN_SIZE:
            raise CampaignError(f"No {SCREEN_SIZE}-byte screen data for {stage}/{screen}")
        bank_index, page_index = divmod(page, SCREENS_PER_BANK)
        bank = SCREEN_BANKS[bank_index]
        image = screen_banks.setdefault(bank, bytearray(b"\xff" * (page_index * SCREEN_PAGE)))
        start = page_index * SCREEN_PAGE
        if len(image) < start:
            image.extend(b"\xff" * (start - len(image)))
        image.extend(data)
        image.extend(b"\xff" * (SCREEN_PAGE - SCREEN_SIZE))
    for bank, image in screen_banks.items():
        if len(image) > 0x4000:
            raise CampaignError(f"Bank {bank} screen overflow")
        screen_banks[bank] = bytes(image).ljust(0x4000, b"\xff")

    engine_bank = bytearray(b"\xff" * 0x4000)
    for table, base in ((stage_table, TABLE_BASE["stage"]),
                        (trigger_pages, TABLE_BASE["trigger"]),
                        (screen_pages, TABLE_BASE["screen"])):
        engine_bank[base - 0x8000:base - 0x8000 + len(table)] = table
    rows = bytes(segment["row"] for segment in segments)
    if len(rows) > ACT_BOSS - ACT_ROWS:
        raise CampaignError("Row table exceeds its page")
    engine_bank[ACT_ROWS - 0x8000:ACT_ROWS - 0x8000 + len(rows)] = rows
    if actor_tables is not None:
        pool = actor_tables["pool"]
        boss = actor_tables["boss"]
        if len(pool) != ACT_ROWS - ACT_TABLE or len(boss) != 0xA000 - ACT_BOSS:
            raise CampaignError("Actor tables have an unexpected size")
        engine_bank[ACT_TABLE - 0x8000:ACT_ROWS - 0x8000] = pool
        engine_bank[ACT_BOSS - 0x8000:0xA000 - 0x8000] = boss
    if dialogue is not None:
        for base, key, limit in ((DIALOG_PAYLOAD, "payload", 0x600),
                                 (DIALOG_EVENTS, "events", 0x100),
                                 (DIALOG_STORY, "story", 0x100),
                                 (DIALOG_BOSS, "boss", 0x10)):
            data = dialogue[key]
            if len(data) > limit:
                raise CampaignError(f"Dialogue {key} exceeds its reserved region")
            engine_bank[base - 0x8000:base - 0x8000 + len(data)] = data
    banks = dict(screen_banks)
    banks[LAYOUT_BANK] = bytes(layout_images).ljust(0x4000, b"\xff")
    banks[ENGINE_BANK] = bytes(engine_bank)
    for bank, data in banks.items():
        if len(data) != 0x4000:
            raise CampaignError(f"Bank {bank} is not 16 KiB")
    return {
        "segments": segments, "stages": stage_records, "configs": bytes(configs),
        "stage_table": bytes(stage_table), "trigger_pages": bytes(trigger_pages),
        "screen_pages": bytes(screen_pages), "layouts": bytes(layout_images),
        "layout_bank": LAYOUT_BANK, "layout_base": LAYOUT_BASE,
        "banks": banks, "page_map": page_of, "total": total,
    }


def manifest(image):
    return {
        "schema": 1,
        "totalSegments": image["total"],
        "config": {"base": CONFIG_BASE, "stride": CONFIG_STRIDE,
                   "banks": list(CONFIG_BANKS), "count": image["total"]},
        "tables": TABLE_BASE, "codeBase": CODE_BASE,
        "layoutBank": image["layout_bank"], "layoutBase": image["layout_base"],
        "screenPatterns": len(image["page_map"]),
        "stages": image["stages"],
        "segments": [
            {"step": step, "stage": segment["stage"], "stageIndex": segment["stage_index"],
             "kind": segment["kind"], "screens": segment["screens"], "music": segment["music"],
             "spawnCell": list(segment["spawn_cell"]), "flags": segment["flags"],
             "triggers": [{"kind": t[0], "cellX": t[1], "cellY": t[2],
                           "target": t[3], "camera": t[4]} for t in segment["triggers"]]}
            for step, segment in enumerate(image["segments"])
        ],
    }


def self_test():
    catalog = {"order": ["1-1", "1-2"]}
    layouts = {
        "1-1": {
            "rows": [
                {"slots": {"S01": (0, 2, 0), "S02": (1, 2, 1)}},
                {"slots": {"S03": (0, 2, 0)}},
                {"slots": {"B01": (0, 2, 0)}},
            ],
            "transitions": [("S02", "S03", "right_boundary"),
                            ("S02", "B01", "door"), ("B01", "S02", "return")],
        },
        "1-2": {"rows": [{"slots": {"T01": (0, 2, 0)}}], "transitions": []},
    }
    bindings = {
        "1-1": {name: bytes([0x93] * SCREEN_SIZE) for name in ("S01", "S02", "S03", "B01")},
        "1-2": {"T01": bytes([0x93] * SCREEN_SIZE)},
    }
    blueprints = {
        "1-1": {"screens": [{"id": "S01", "markers": [{"kind": "P", "x": 1, "y": 12}]}], "doors": []},
        "1-2": {"screens": [{"id": "T01", "markers": [{"kind": "P", "x": 1, "y": 12}]}], "doors": []},
    }
    image = build(catalog, layouts, bindings, blueprints, bytes(25))
    segments = image["segments"]
    assert [seg["kind"] for seg in segments] == ["entry", "bonus", "main", "main", "entry"], segments
    assert segments[0]["triggers"][0][:5] == (KIND_BOUNDARY, 0, BOUNDARY_EXIT_X, 3, 1)
    assert segments[0]["triggers"][1][:5] == (KIND_CELL, 13, 12, 1, 1)
    assert segments[1]["triggers"][0][:4] == (KIND_CELL, 13, 12, 2)
    assert image["total"] == 5
    assert len(image["configs"]) == 5 * CONFIG_STRIDE
    assert len(image["stage_table"]) == 2 * STAGE_RECORD
    assert len(image["trigger_pages"]) == TRIGGER_FIELDS * TRIGGERS_PER_SEGMENT * TRIGGER_PAGE
    assert len(image["screen_pages"]) == 5 * 8
    assert set(image["banks"]) == {8, 11, 13}
    assert image["banks"][8][240:256] == b"\xff" * 16
    print("PASS: campaign linearisation, bonus routing, tables, config stride, screen pages")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["self-test"])
    args = parser.parse_args()
    if args.command == "self-test":
        self_test()


if __name__ == "__main__":
    main()
