#!/usr/bin/env python3
"""Generate PAL-native 8×8 horizontal layout and scroll tables.

The original scroll table is verified only for forward horizontal
scrolling here. Doors, boss events and boundaries between native rows need
an external sublevel dispatcher. Each such edge is returned explicitly.
"""
from collections.abc import Mapping
from dataclasses import dataclass

ROW_WIDTH = 8
GRID_SIZE = ROW_WIDTH * ROW_WIDTH
SCROLL_RIGHT = 0x80


@dataclass(frozen=True)
class NativeRow:
    layout: bytes
    scroll: bytes
    # Logical screen to the layout X/Y and local forward prize ordinal.
    slots: dict[str, tuple[int, int, int]]


def row_capacity(origin):
    if len(origin) != 2 or any(type(axis) is not int or not 0 <= axis < ROW_WIDTH for axis in origin):
        raise ValueError(f"Invalid origin: {origin!r}")
    return ROW_WIDTH - origin[0]


def build_horizontal_row(ordered, screen_ids, origin=(0, 2)):
    """Pack one run of 1–8 screens into verified horizontal PAL layout data."""
    limit = row_capacity(origin)
    if not ordered or len(ordered) > limit:
        raise ValueError("Horizontal route exceeds the native 8-cell row")
    if len(set(ordered)) != len(ordered):
        raise ValueError("Repeated logical screen in native row")
    x_start, y = origin
    layout = bytearray(GRID_SIZE)
    scroll = bytearray(GRID_SIZE)
    slots = {}
    for ordinal, screen in enumerate(ordered):
        screen_id = screen_ids.get(screen)
        if type(screen_id) is not int or not 1 <= screen_id <= 255:
            raise ValueError(f"{screen!r}: expected a nonzero native screen byte")
        x = x_start + ordinal
        layout[y * ROW_WIDTH + x] = screen_id
        if ordinal + 1 < len(ordered):
            scroll[y * ROW_WIDTH + x] = SCROLL_RIGHT
        slots[screen] = (x, y, ordinal)
    return NativeRow(bytes(layout), bytes(scroll), slots)


def bind_stage_layout(stage, screen_ids, origin=(0, 2)):
    """Return native rows and edges requiring explicit dispatcher actions.

    Stage data comes from compile_campaign's catalog. The caller supplies
    the engine screen-byte mapping. Mapping native bytes to metatile
    records is the responsibility of the runtime screen reader.
    """
    screens = stage["screens"]
    if (not isinstance(screen_ids, Mapping) or not screens
            or len(set(screens)) != len(screens) or set(screen_ids) != set(screens)):
        raise ValueError("Native screen mapping must cover every unique stage screen")
    edges = stage["links"]
    main = {}
    destinations = set()
    bonus_sources = {}
    bonus_returns = {}
    for link in edges:
        source, target = link["from"], link["to"]
        if source not in screen_ids or target not in screen_ids or source == target:
            raise ValueError(f"Invalid screen link: {link}")
        kind, direction = link["type"], link["direction"]
        if kind == "main" and direction in {"right", "event"}:
            if source in main or target in destinations:
                raise ValueError("Native main route must be a single chain")
            main[source] = (target, direction)
            destinations.add(target)
        elif kind == "optional" and direction == "door" and target not in bonus_sources:
            bonus_sources[target] = source
        elif kind == "return" and direction == "door" and source not in bonus_returns:
            bonus_returns[source] = target
        else:
            raise ValueError(f"Unsupported native screen link: {link}")

    spine = set(screens) - set(bonus_sources)
    if bonus_sources != bonus_returns or any(source not in spine for source in bonus_sources.values()):
        raise ValueError("Every bonus door must return to its originating main screen")
    if any(source not in spine or target not in spine for source, (target, _) in main.items()):
        raise ValueError("A main connection passes through a bonus screen")
    entries = spine - destinations
    if len(entries) != 1:
        raise ValueError("Expected one native main route entry")

    limit = row_capacity(origin)
    groups = [[]]
    transitions = []
    seen = set()
    current = entries.pop()
    while True:
        if current in seen:
            raise ValueError("Native main route contains a cycle")
        groups[-1].append(current)
        seen.add(current)
        if current not in main:
            break
        target, direction = main[current]
        if direction == "event" or len(groups[-1]) == limit:
            transitions.append((current, target, "event" if direction == "event" else "right_boundary"))
            groups.append([])
        current = target
    if seen != spine:
        raise ValueError("Native main route does not visit every non-bonus screen")

    for bonus, source in bonus_sources.items():
        groups.append([bonus])
        transitions.extend(((source, bonus, "door"), (bonus, source, "return")))
    rows = [build_horizontal_row(group, screen_ids, origin) for group in groups]
    return rows, transitions


def bind_campaign_layout(catalog, screen_ids_by_stage):
    """Build 128-byte paired native records suited to campaign_prg.pack_records."""
    if not isinstance(screen_ids_by_stage, Mapping) or set(catalog["order"]) != set(screen_ids_by_stage):
        raise ValueError("Native screen mapping must cover all compiled stages")
    records = {}
    stages = {}
    for stage in catalog["order"]:
        try:
            rows, transitions = bind_stage_layout(catalog["stages"][stage], screen_ids_by_stage[stage])
        except ValueError as error:
            raise ValueError(f"{stage}: {error}") from error
        row_manifest = []
        for index, row in enumerate(rows):
            record_id = f"{stage}/layout/{index}"
            records[record_id] = row.layout + row.scroll
            row_manifest.append({"record": record_id, "slots": row.slots})
        stages[stage] = {"rows": row_manifest, "transitions": transitions}
    return records, stages
