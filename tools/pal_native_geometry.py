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


FIRST_GEOMETRY_ID = 14  # Keep the low screen IDs available to the original intro.
LAYOUT_BANK = 3
VISUAL_THEMES = Path(__file__).resolve().parents[1] / "design/native_visual_themes.json"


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


def _apply_geometry(source, image, patches):
    ordered = sorted(patches.items())
    for (offset, data), (next_offset, _) in zip(ordered, ordered[1:]):
        if offset + len(data) > next_offset:
            raise ValueError(f"Native geometry writes overlap at file offset {next_offset:#x}")
    for offset, data in ordered:
        _apply_checked(image, offset, source[offset:offset + len(data)], data)
    if any(image[offset:offset + len(data)] != data for offset, data in ordered):
        raise ValueError("Native geometry failed readback")


def _stock_screens(source, area, limit=8):
    """Return up to ``limit`` decoded stock screen pages for a visual theme area."""
    config = word(source, TABLE + 2 * area) + 0x10
    layout = word(source, config + 7) + BANK_BIAS
    pages = []
    seen = set()
    start = source[config + 3] * ROW_WIDTH + source[config + 2]
    ordered = [layout + start] + [layout + index for index in range(GRID_SIZE)]
    for address in ordered:
            screen_id = source[address]
            if not screen_id or screen_id in seen:
                continue
            seen.add(screen_id)
            bank, address = page_for(source, screen_id)
            offset = HEADER + bank * BANK + address - 0x8000
            pages.append(source[offset:offset + PAGE_SIZE])
            if len(pages) == limit:
                return pages
    return pages


def _load_visuals(path=None):
    path = Path(path) if path is not None else VISUAL_THEMES
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != 1 or not isinstance(data.get("themes"), dict):
        raise ValueError("Invalid visual theme profile")
    return data["themes"]


def _retarget_block(rom, offset, dst, src):
    """Copy the four tiles and palette bits of a stock block onto an engine block."""
    for plane in range(4):
        rom[offset + plane * 256 + dst] = rom[offset + plane * 256 + src]
    dst_byte, src_byte = dst // 4, src // 4
    shift, source_shift = (dst % 4) * 2, (src % 4) * 2
    value = rom[offset + 0x400 + dst_byte]
    value = (value & ~(3 << shift)) | (((rom[offset + 0x400 + src_byte] >> source_shift) & 3) << shift)
    rom[offset + 0x400 + dst_byte] = value


def allocate_geometry(source, blueprints, *, hazard_tile=None, visual_themes=None,
                      visual_path=None):
    """Replace stock geometry locally. Each authored row can be probed independently."""
    validate_rom(source)
    blueprints = list(blueprints)
    visuals = visual_themes if visual_themes is not None else _load_visuals(visual_path)
    if hazard_tile is None:
        # Authored hazard cells become pits until a stock hazard block is verified.
        hazard_tile = EMPTY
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
    row_slots = [(pair, y) for pair in pairs for y in range(ROW_WIDTH)]
    if row_count > len(row_slots):
        raise ValueError(f"Need {row_count} layout rows; bank 3 has {len(row_slots)} row slots")

    empty_streams = install_for_replay(source, {"objects": [], "prizes": []})
    block_tables = {}
    area_music = inspect_music(source)
    music_profile, _ = load_profile()
    patches = {}
    configs = {}
    entries = {}
    free_rows = iter(row_slots)
    for stage in campaign["order"]:
        bundle = bundles[stage]
        theme = visuals.get(stage, {"area": 0, "pattern": "bricks",
                                    "background": [82, 39, 53, 54], "solid": 62, "platform": 148})
        donors = _stock_screens(source, theme.get("area", 0))
        background_screens = {}
        if donors:
            # Match a stock room with the authored floor height, rotating ties.
            for index, name in enumerate(screen_ids[stage]):
                authored_screen = next(
                    screen for screen in bundle["screens"] if screen["id"] == name)
                terrain = bytes.fromhex(authored_screen["terrain_hex"])
                floor = max((row for row in range(15)
                             if any(terrain[row * 16 + col] == 1 for col in range(16))),
                            default=0)
                ranked = sorted(
                    donors,
                    key=lambda page: abs(
                        max((row for row in range(15)
                             if any(page[row * 16 + col] for col in range(16))),
                            default=0) - floor),
                )
                background_screens[name] = ranked[index % len(ranked)]
        pages = build_native_pages(
            source, bundle, screen_ids[stage], hazard_tile=hazard_tile,
            background=theme.get("background"), pattern=theme.get("pattern", "bricks"),
            solid=theme.get("solid"), platform=theme.get("platform"),
            background_screens=background_screens,
        )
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
            area = theme.get("area", 0)
            if type(area) is not int or not 0 <= area < 9:
                raise ValueError(f"{stage}: invalid stock visual area {area!r}")
            template_offset = word(source, TABLE + 2 * area) + 0x10
            template = source[template_offset:template_offset + CONFIG_SIZE]
            config = bytearray(template)
            spawn = _probe_spawn(compiled_screens[names[0]])
            config[2:6] = bytes((0, y, *spawn))
            config[7:11] = (
                (layout_offset - BANK_BIAS).to_bytes(2, "little")
                + (scroll_offset - BANK_BIAS).to_bytes(2, "little")
            )
            config[MUSIC_INDEX] = area_music[music_profile[cue]]["music_byte"]
            configs[route_id] = bytes(config)
            block_offset = word(source, template_offset + 11) + BANK_BIAS
            sources = (theme.get("solid"), theme.get("platform"))
            previous = block_tables.get(block_offset)
            if previous is not None and previous != sources:
                raise ValueError(f"{route_id}: one block table is requested with two visual themes")
            block_tables[block_offset] = sources
            entries[route_id] = {
                "screens": names, "slots": row.slots, "spawn": spawn,
                "layout_table": layout_offset, "scroll_table": scroll_offset,
            }

    image = bytearray(empty_streams)
    # Retarget the stock block graphics onto the engine collision IDs.
    for block_offset, sources in block_tables.items():
        solid, platform = sources
        table = bytearray(source[block_offset:block_offset + 0x440])
        for dst, src in ((0xD3, solid), (0xC0, platform)):
            if src is not None:
                _retarget_block(table, 0, dst, src)
        patches[block_offset] = bytes(table)
    _apply_geometry(source, image, patches)
    return GeometryImage(bytes(image), configs, {
        "screen_pages": screen_ids,
        "rows": entries,
        "row_capacity": len(row_slots),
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
