#!/usr/bin/env python3
"""Allocate and independently boot authored geometry in a private PAL image."""

import argparse
from contextlib import redirect_stdout
from dataclasses import dataclass
import json
from pathlib import Path
import sys

from compile_campaign import build
from compile_level_blueprint import compile_blueprint
from expand_prg import BANK, HEADER, expand
from inspect_pal_music import CONFIG_SIZE, MUSIC_INDEX, TABLE_ENTRIES, inspect_music
from native_repack import PAGE_SIZE, build_native_pages, page_for
from nes_core_smoke import run
from pal_campaign_entry import _apply_checked, build_entry
from pal_campaign_layout import GRID_SIZE, ROW_WIDTH, bind_campaign_layout, build_horizontal_row
from pal_collision_profile import EMPTY, PLAYER_FOOT_Y, PLAYER_X
from pal_level_mechanics import install_for_replay
from pal_route_transition import AREA, CAMERA_X, CAMERA_Y, GAME_STATE, STEP
from restaurant_layout import BANK_BIAS, TABLE, first_stage, word
from restaurant_screens import WIDTH
from rom_patch import validate_rom
from stock_music import load_profile
from stock_bonus_bindings import ROOM_SLOTS, dependencies


FIRST_GEOMETRY_ID = 14  # Keep the low screen IDs available to the original intro.
LAYOUT_BANK = 3


@dataclass(frozen=True)
class GeometryImage:
    cartridge: bytes
    configs: dict[str, bytes]
    manifest: dict


def _layout_pairs(source):
    pairs = set()
    bank_start = HEADER + BANK * LAYOUT_BANK
    for slot in range(TABLE_ENTRIES):
        config = word(source, TABLE + 2 * slot)
        if not 0x8000 <= config <= 0xC000 - CONFIG_SIZE:
            continue
        layout, scroll = (word(source, config + HEADER + index) + BANK_BIAS for index in (7, 9))
        if not all(bank_start <= offset <= bank_start + BANK - GRID_SIZE for offset in (layout, scroll)):
            raise ValueError(f"Native layout pair for stock slot {slot} lies outside bank 3")
        pairs.add((layout, scroll))
    offsets = sorted(offset for pair in pairs for offset in pair)
    if any(right - left < GRID_SIZE for left, right in zip(offsets, offsets[1:])):
        raise ValueError("Stock layout and scroll tables overlap")
    return sorted(pairs)


def _original_bonus_dependency_spans(source):
    """Protect original PAL red-ball and choose-a-box room resources.

    Both bonus games share a layout/scroll table, so reserving their config
    slots alone does NOT protect the data the native reader actually uses.
    """
    return [(room, name, start, end)
            for room in ROOM_SLOTS
            for name, (start, end) in dependencies(source, room).items()]


def _overlaps_bonus(start, end, protected):
    return [f"{room}/{name}" for room, name, left, right in protected
            if start < right and left < end]


def _eligible_layout_rows(pairs, protected):
    """Use only stock layout/scroll rows outside preserved bonus spans."""
    free = []
    for layout_scroll in pairs:
        for row in range(ROW_WIDTH):
            candidates = [(offset + row * ROW_WIDTH, offset + (row + 1) * ROW_WIDTH)
                          for offset in layout_scroll]
            if not any(_overlaps_bonus(start, end, protected) for start, end in candidates):
                free.append((layout_scroll, row))
    return free


def _probe_spawn(screen):
    marker = next((marker for marker in screen["markers"] if marker["kind"] == "P"), None)
    if marker is not None:
        return (marker["x"] * 16 + 8, (marker["y"] + 1) * 16)
    data = bytes.fromhex(screen["terrain_hex"])
    for y in range(13, 1, -1):
        for x in range(1, WIDTH - 1):
            floor = y * WIDTH + x
            if data[floor] in (1, 2) and data[floor - WIDTH] == data[floor - 2 * WIDTH] == 0:
                return (x * 16 + 8, y * 16)
    raise ValueError(f"{screen['id']}: no supported diagnostic spawn")


def _apply_geometry(source, image, patches, protected=()):
    ordered = sorted(patches.items())
    for (offset, data), (next_offset, _) in zip(ordered, ordered[1:]):
        if offset + len(data) > next_offset:
            raise ValueError(f"Native geometry writes overlap at file offset {next_offset:#x}")
    for offset, data in ordered:
        collisions = _overlaps_bonus(offset, offset + len(data), protected)
        if collisions:
            raise ValueError(f"Native geometry would overwrite stock bonus resources: {collisions}")
        _apply_checked(image, offset, source[offset:offset + len(data)], data)
    if any(image[offset:offset + len(data)] != data for offset, data in ordered):
        raise ValueError("Native geometry failed readback")


def allocate_geometry(source, blueprints, *, hazard_tile=None):
    """Replace stock geometry locally. Each authored row can be probed independently."""
    validate_rom(source)
    blueprints = list(blueprints)
    _, campaign = build(blueprints, "1-1")
    bundles = {blueprint["stage"]: compile_blueprint(blueprint) for blueprint in blueprints}
    screen_count = sum(len(bundle["screens"]) for bundle in bundles.values())
    safe_ids = [index for index in range(FIRST_GEOMETRY_ID, 256) if page_for(source, index)[0] in (0, 1)]
    if screen_count > len(safe_ids):
        raise ValueError(f"Need {screen_count} screen pages; banks 0–1 have {len(safe_ids)} available")

    next_id = iter(safe_ids)
    screen_ids = {
        stage: {screen: next(next_id) for screen in campaign["stages"][stage]["screens"]}
        for stage in campaign["order"]
    }
    _, layouts = bind_campaign_layout(campaign, screen_ids)
    pairs = _layout_pairs(source)
    row_count = sum(len(stage["rows"]) for stage in layouts.values())
    protected = _original_bonus_dependency_spans(source)
    row_slots = _eligible_layout_rows(pairs, protected)
    if row_count > len(row_slots):
        raise ValueError(f"Need {row_count} layout rows; bank 3 has {len(row_slots)} row slots")

    empty_streams = install_for_replay(source, {"objects": [], "prizes": []})
    template_offset = first_stage(source)["config"]
    template = empty_streams[template_offset:template_offset + CONFIG_SIZE]
    area_music = inspect_music(source)
    music_profile, _ = load_profile()
    patches = {}
    configs = {}
    entries = {}
    free_rows = iter(row_slots)
    for stage in campaign["order"]:
        bundle = bundles[stage]
        pages = build_native_pages(source, bundle, screen_ids[stage], hazard_tile=hazard_tile)
        if patches.keys() & pages.keys():
            raise ValueError(f"{stage}: repeated native page offset")
        patches.update(pages)
        compiled_screens = {screen["id"]: screen for screen in bundle["screens"]}
        cue = campaign["stages"][stage]["assignments"]["music"]
        for row_spec in layouts[stage]["rows"]:
            (layout_offset, scroll_offset), y = next(free_rows)
            route_id = row_spec["record"]
            names = list(row_spec["slots"])
            row = build_horizontal_row(names, screen_ids[stage], origin=(0, y))
            for offset, data in ((layout_offset, row.layout), (scroll_offset, row.scroll)):
                offset += y * ROW_WIDTH
                patches[offset] = data[y * ROW_WIDTH:(y + 1) * ROW_WIDTH]
            config = bytearray(template)
            spawn = _probe_spawn(compiled_screens[names[0]])
            config[2:6] = bytes((0, y, *spawn))
            config[7:11] = (
                (layout_offset - BANK_BIAS).to_bytes(2, "little")
                + (scroll_offset - BANK_BIAS).to_bytes(2, "little")
            )
            config[MUSIC_INDEX] = area_music[music_profile[cue]]["music_byte"]
            configs[route_id] = bytes(config)
            entries[route_id] = {
                "screens": names, "slots": row.slots, "spawn": spawn,
                "layout_table": layout_offset, "scroll_table": scroll_offset,
            }

    image = bytearray(empty_streams)
    # Only the probe configs use the empty streams. Keep the underlying stock config intact.
    image[template_offset:template_offset + CONFIG_SIZE] = source[template_offset:template_offset + CONFIG_SIZE]
    _apply_geometry(source, image, patches, protected)
    return GeometryImage(bytes(image), configs, {
        "screen_pages": screen_ids,
        "rows": entries,
        "row_capacity": len(row_slots),
        "original_bonus_resources_preserved": sorted(ROOM_SLOTS),
        "stage_successors": {stage: campaign["stages"][stage]["exitTo"] for stage in campaign["order"]},
        "transitions_requiring_dispatch": {stage: layout["transitions"] for stage, layout in layouts.items()},
        "hazard_tile_for_geometry_only": hazard_tile,
    })


def _start_only(frame):
    return {3} if 120 <= frame <= 640 and frame % 90 < 12 else ()


def probe_rows(core, source, geometry, route_ids=None):
    """Use normal START input and read-only observations to verify independent row entry."""
    expanded = expand(geometry.cartridge)
    selected = geometry.configs if route_ids is None else route_ids
    frames = {}
    for route_id in selected:
        config = geometry.configs[route_id]
        cart = build_entry(source, [config], cartridge=expanded)
        expected = (4, 0, 0, *config[2:6], config[MUSIC_INDEX])
        first = None

        def observe(frame, ram):
            nonlocal first
            if first is None and frame >= 650 and tuple(ram[address] for address in (
                GAME_STATE, AREA, STEP, CAMERA_X, CAMERA_Y, PLAYER_X, PLAYER_FOOT_Y, 0xB6,
            )) == expected:
                first = frame

        run(core, cart, 800, False, input_schedule=_start_only, observe_ram=observe)
        if first is None:
            raise RuntimeError(f"{route_id}: authored spawn and stock music cue were not observed")
        frames[route_id] = first
    return frames


def verify_intro(core, source, geometry):
    """Compare title and story-frame hashes against the original cartridge."""
    first = next(iter(geometry.configs.values()))
    image = build_entry(source, [first], cartridge=expand(geometry.cartridge))
    return verify_intro_frames(core, source, image)


def verify_intro_frames(core, source, image):
    stock = run(core, source, 650, False, restaurant_probe=True)["frames"]
    repacked = run(core, image, 650, False, restaurant_probe=True)["frames"]
    if not stock or repacked != stock:
        raise RuntimeError("The expansion geometry changed the title or story-frame checkpoints")
    return len(stock)


def verify_rendering(core, source, geometry):
    """Prove rendered use of a representative entry page from each native geometry bank."""
    expanded = expand(geometry.cartridge)
    verified = {}
    sampled_banks = set()
    for route_id, config in geometry.configs.items():
        stage, _, _ = route_id.partition("/")
        first_screen = geometry.manifest["rows"][route_id]["screens"][0]
        native_id = geometry.manifest["screen_pages"][stage][first_screen]
        bank, address = page_for(source, native_id)
        if bank in sampled_banks:
            continue
        offset = HEADER + bank * BANK + address - 0x8000
        blank = bytearray(expanded)
        blank[offset:offset + PAGE_SIZE] = bytes([EMPTY]) * PAGE_SIZE
        original = build_entry(source, [config], cartridge=expanded)
        control = build_entry(source, [config], cartridge=blank)
        original_frames = run(core, original, 720, False, restaurant_probe=True)["frames"]
        control_frames = run(core, control, 720, False, restaurant_probe=True)["frames"]
        changed = [frame for frame in ("700", "719") if original_frames[frame] != control_frames[frame]]
        if not changed:
            raise RuntimeError(f"{route_id}: blanking the allocated native page did not change rendering")
        sampled_banks.add(bank)
        verified[route_id] = {"bank": bank, "changed_frames": changed}
    return verified


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("blueprints", nargs="+", type=Path)
    parser.add_argument("--core", type=Path)
    parser.add_argument("--diagnostic-pits", action="store_true", help="Bind hazard cells to empty pits for this probe")
    args = parser.parse_args()
    try:
        source = args.rom.read_bytes()
        blueprints = [json.loads(path.read_text(encoding="utf-8")) for path in args.blueprints]
        geometry = allocate_geometry(source, blueprints, hazard_tile=EMPTY if args.diagnostic_pits else None)
        manifest = dict(geometry.manifest)
        if args.core:
            with redirect_stdout(sys.stderr):
                manifest["intro_checkpoints"] = verify_intro(args.core, source, geometry)
                manifest["probe_frames"] = probe_rows(args.core, source, geometry)
                manifest["rendering_controls"] = verify_rendering(args.core, source, geometry)
        print(json.dumps(manifest, indent=2))
    except (OSError, KeyError, ValueError, RuntimeError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
