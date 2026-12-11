#!/usr/bin/env python3
"""Verify the authored Bakery main geometry and its native exit into the Cellar."""

import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from compile_level_blueprint import compile_blueprint
from expand_prg import expand
from inspect_pal_music import CONFIG_SIZE, MUSIC_INDEX, inspect_music
from native_repack import LAYOUT_ORIGIN, PAGE_SIZE, build_native_pages, pack
from native_stage_records import encode_screens
from nes_core_smoke import run
from pal_campaign_entry import _apply_checked, _write_reserved, build_entry
from pal_campaign_layout import ROW_WIDTH, build_horizontal_row
from pal_collision_profile import EMPTY, PLAYER_FOOT_Y, PLAYER_X
from pal_route_transition import AREA, CAMERA_X, CAMERA_Y, GAME_STATE, STEP, install_exit
from restaurant_layout import BANK_BIAS, first_stage
from stock_music import load_profile


CONTINUATION_ORIGIN = (0, 3)
CELLAR_ORIGIN = (1, 4)
CONTINUATION_SPAWN = (24, 208)
NATIVE_EXIT_OBJECT = 33
BOUNDARY_STUB = 0xFF10  # Separate from the three-entry fixed-bank selector.
SUPPORTING_TILE = 0xA7  # Diagnostic grounding control for the authored gaps.
GAP_JUMPS = ((1155, 1185), (1268, 1301), (1530, 1555), (1565, 1595), (1670, 1700), (1725, 1755))


def build_geometry_route(source, bakery, cellar, *, hazard_tile, boundary=True,
                         exit_object=NATIVE_EXIT_OBJECT, first_row=None):
    """Return a private three-config cartridge and the authored exit record."""
    if bakery["exitTo"] != "1-2" or cellar["stage"] != "1-2":
        raise ValueError("Expected the authored Bakery-to-Cellar route")
    packed, plan = pack(source, bakery, screens=ROW_WIDTH, hazard_tile=hazard_tile)
    if first_row is not None:
        reference = packed
        packed = first_row(source, bakery, tuple(plan["screens"]))
        stage = first_stage(source)
        for field in ("layout", "scroll"):
            start = stage["pointers"][field]
            if packed[start:start + 64] != reference[start:start + 64]:
                raise ValueError(f"Decorated first row changes the native {field}")
    original_ids = plan["screens"]
    boundary_edges = [
        (start, end) for start, end, action in plan["transitions_requiring_dispatch"]
        if action == "right_boundary"
    ]
    if boundary_edges != [(next(reversed(original_ids)), "S09")]:
        raise ValueError("Expected a single row boundary from the first Bakery row to S09")

    bundles = [compile_blueprint(blueprint) for blueprint in (bakery, cellar)]
    tail = next(screen for screen in bundles[0]["screens"] if screen["role"] == "exit")
    entry = next(screen for screen in bundles[1]["screens"] if screen["role"] == "entry")
    if tail["id"] != "S09":
        raise ValueError("Expected the authored Bakery exit on S09")
    cellar_marker = next(marker for marker in entry["markers"] if marker["kind"] == "P")
    cellar_spawn = (cellar_marker["x"] * 16 + 8, (cellar_marker["y"] + 1) * 16)
    music_profile, _ = load_profile()
    music_areas = inspect_music(source)
    bakery_music, cellar_music = (
        music_areas[music_profile[blueprint["assignments"]["music"]]]["music_byte"]
        for blueprint in (bakery, cellar)
    )

    cartridge = bytearray(packed)
    stage = first_stage(packed)
    first = bytearray(packed[stage["config"]:stage["config"] + CONFIG_SIZE])
    first[MUSIC_INDEX] = bakery_music
    configs = [first]
    # Native readers still share the bank-3 tables. Distinct Y rows give each
    # config its own isolated layout cells with no implicit vertical links.
    next_id = max(original_ids.values()) + 1
    stages = (
        (CONTINUATION_ORIGIN, CONTINUATION_SPAWN, bundles[0], tail["id"]),
        (CELLAR_ORIGIN, cellar_spawn, bundles[1], entry["id"]),
    )
    for index, (origin, spawn, bundle, screen_id) in enumerate(stages):
        screen_ids = {screen_id: next_id + index}
        row = build_horizontal_row([screen_id], screen_ids, origin)
        for offset, page in build_native_pages(source, bundle, screen_ids).items():
            original = source[offset:offset + PAGE_SIZE]
            if index == 0 and first_row is not None:
                if cartridge[offset:offset + PAGE_SIZE] == original:
                    raise ValueError("The decorated row did not provide its S09 page")
            else:
                _apply_checked(cartridge, offset, original, page)
        row_offset = origin[1] * ROW_WIDTH
        layout_offset = stage["pointers"]["layout"] + row_offset
        _apply_checked(cartridge, layout_offset, bytes(ROW_WIDTH), row.layout[row_offset:row_offset + ROW_WIDTH])
        config = bytearray(first)
        config[2:6] = bytes((*origin, *spawn))
        configs.append(config)
    configs[2][MUSIC_INDEX] = cellar_music

    # Omit unrelated objects so the control isolates the native exit behavior.
    exit_markers = [marker for marker in tail["markers"] if marker["kind"] == "X"]
    exit_records = encode_screens(
        {"screens": [dict(tail, markers=exit_markers)]},
        {tail["id"]: (*CONTINUATION_ORIGIN, 0)},
        {"X": ("objects", exit_object if exit_object is not None else NATIVE_EXIT_OBJECT)},
        include_events=True,
    )["objects"]
    if len(exit_records) != 1:
        raise ValueError("Expected one authored exit on S09")
    empty_offset = stage["pointers"]["prizes"] + 2 * stage["prizes"]
    empty_pointer = (empty_offset - BANK_BIAS).to_bytes(2, "little")
    for config in configs[1:]:
        config[13:17] = empty_pointer * 2
    cursor = empty_offset + 1
    tail_objects = exit_records if exit_object is not None else []
    tail_prizes = []
    if first_row is not None:
        actors = encode_screens(
            {"screens": [tail]}, {tail["id"]: (*CONTINUATION_ORIGIN, 0)},
            {"b": ("prizes", 4), "e": ("objects", 39), "*": ("prizes", 9)},
        )
        tail_objects = sorted(tail_objects + actors["objects"])
        tail_prizes = actors["prizes"]
    for field, records in ((15, tail_objects), (13, tail_prizes)):
        if not records:
            continue
        data = b"".join(bytes(record) for record in records) + b"\xff"
        if cursor + len(data) > 0xFFF0:
            raise ValueError("The diagnostic streams leave no room for the continuation records")
        _write_reserved(cartridge, cursor, data)
        configs[1][field:field + 2] = (cursor - BANK_BIAS).to_bytes(2, "little")
        cursor += len(data)
    image = build_entry(source, [bytes(config) for config in configs], cartridge=expand(cartridge))
    if boundary:
        image = install_exit(
            source, image, screen_x=ROW_WIDTH - 1, screen_y=LAYOUT_ORIGIN[1],
            exit_x=220, stub_address=BOUNDARY_STUB,
        )
    return image, exit_records[0], cellar_spawn


def replay(core, cartridge, hazard_tile, *, jump_gaps=True):
    snapshots = []

    def controller(frame):
        if 120 <= frame <= 640 and frame % 90 < 12:
            return {3}
        if hazard_tile == EMPTY and 1135 <= frame < 1770:
            return {7, 8} if jump_gaps and any(start <= frame < end for start, end in GAP_JUMPS) else {7}
        if 730 <= frame < 1770 and (frame - 730) % 55 < 27:
            return {7, 8}
        return {7} if 730 <= frame < 1965 else ()

    def observe(_, ram):
        snapshots.append(tuple(ram[position] for position in (
            GAME_STATE, AREA, STEP, CAMERA_X, CAMERA_Y, PLAYER_X, PLAYER_FOOT_Y,
        )))

    run(core, cartridge, 2090, False, input_schedule=controller, observe_ram=observe)
    return snapshots


def verify_geometry_route(core, source, bakery, cellar, hazard_tile):
    def find(snapshots, expected):
        for frame, snapshot in enumerate(snapshots):
            if snapshot[:len(expected)] == expected:
                return frame
        raise RuntimeError(f"Missing PAL replay state {expected}")

    def build(**kwargs):
        return build_geometry_route(source, bakery, cellar, hazard_tile=hazard_tile, **kwargs)

    image, exit_record, cellar_spawn = build()
    snapshots = replay(core, image, hazard_tile)
    prefix_frames = [
        find(snapshots, (4, 0, 0, column, LAYOUT_ORIGIN[1]))
        for column in range(ROW_WIDTH)
    ]
    boundary_frame = find(snapshots, (4, 0, 1, ROW_WIDTH - 1, LAYOUT_ORIGIN[1]))
    continuation_frame = find(snapshots, (4, 0, 1, *CONTINUATION_ORIGIN, *CONTINUATION_SPAWN))
    exit_frame = find(snapshots, (4, 0, 2, *CONTINUATION_ORIGIN))
    cellar_frame = find(snapshots, (4, 0, 2, *CELLAR_ORIGIN, *cellar_spawn))
    milestones = prefix_frames + [boundary_frame, continuation_frame, exit_frame, cellar_frame]
    if any(first >= second for first, second in zip(milestones, milestones[1:])):
        raise RuntimeError("The PAL replay milestones did not occur in route order")

    no_boundary = replay(core, build(boundary=False)[0], hazard_tile)
    find(no_boundary, (4, 0, 0, ROW_WIDTH - 1, LAYOUT_ORIGIN[1]))
    if any(snapshot[2] != 0 for snapshot in no_boundary):
        raise RuntimeError("The first row advanced without its temporary boundary hook")
    for exit_object in (None, 0x33):
        control = replay(core, build(exit_object=exit_object)[0], hazard_tile)
        find(control, (4, 0, 1, *CONTINUATION_ORIGIN, *CONTINUATION_SPAWN))
        if any(snapshot[2] > 1 for snapshot in control):
            raise RuntimeError(f"The continuation advanced with control exit {exit_object!r}")

    result = {
        "bakery_screen_frames": dict(zip(
            (f"S{index:02}" for index in range(1, 10)), prefix_frames + [continuation_frame],
        )),
        "temporary_boundary_advanced_frame": boundary_frame,
        "authored_native_exit_record": exit_record,
        "native_exit_advanced_frame": exit_frame,
        "cellar_s01_spawn_frame": cellar_frame,
        "diagnostic_hazard_tile": hazard_tile,
    }
    if hazard_tile == EMPTY:
        no_gap_jumps = replay(core, image, hazard_tile, jump_gaps=False)
        reached_s03 = find(no_gap_jumps, (4, 0, 0, 2, LAYOUT_ORIGIN[1]))
        fell = next(
            (frame for frame, snapshot in enumerate(no_gap_jumps) if frame > reached_s03
             and snapshot[:5] == (4, 0, 0, 2, LAYOUT_ORIGIN[1]) and snapshot[6] > 224),
            None,
        )
        if (fell is None
                or not any(snapshot[:5] == (4, 0, 0, *LAYOUT_ORIGIN) for snapshot in no_gap_jumps[fell + 1:])
                or any(snapshot[2] != 0 for snapshot in no_gap_jumps)):
            raise RuntimeError("The no-gap-jump control did not fall before advancing")
        result["no_gap_jumps_fall_frame"] = fell
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("core", type=Path)
    parser.add_argument("bakery", type=Path)
    parser.add_argument("cellar", type=Path)
    parser.add_argument(
        "--diagnostic-hazard-tile", type=lambda value: int(value, 0),
        choices=(EMPTY, SUPPORTING_TILE), default=EMPTY,
        help="Use empty pits (0x93, default) or neutral supporting ground (0xA7)",
    )
    args = parser.parse_args()
    with redirect_stdout(sys.stderr):
        result = verify_geometry_route(
            args.core, args.rom.read_bytes(),
            json.loads(args.bakery.read_text(encoding="utf-8")),
            json.loads(args.cellar.read_text(encoding="utf-8")),
            args.diagnostic_hazard_tile,
        )
    print(json.dumps(result))


if __name__ == "__main__":
    main()
