#!/usr/bin/env python3
"""Install the campaign selector and its authored native geometry in one private PAL image."""

import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from engine_pack import CONFIG_BASE, CONFIG_BANKS, CONFIG_PER_BANK, CONFIG_STRIDE, ENGINE_BANK
from expand_prg import BANK, HEADER
from inspect_pal_music import CONFIG_SIZE, MUSIC_INDEX
from native_campaign_build import build_campaign, config_template, install
from native_repack import PAGE_SIZE, page_for
from nes_core_smoke import run
from pal_campaign_entry import _apply_checked
from pal_campaign_layout import ROW_WIDTH
from pal_collision_profile import EMPTY, PLAYER_FOOT_Y, PLAYER_X
from pal_native_geometry import allocate_geometry, verify_intro_frames
from pal_route_transition import AREA, CAMERA_X, CAMERA_Y, GAME_STATE, STEP
from rom_patch import digest


def _native_sections(source, geometry):
    pages, sections = {}, {}
    for stage, screen_ids in geometry.manifest["screen_pages"].items():
        pages[stage] = {}
        for name, native_id in screen_ids.items():
            bank, address = page_for(source, native_id)
            offset = HEADER + bank * BANK + address - 0x8000
            tile_page = geometry.cartridge[offset:offset + PAGE_SIZE]
            pages[stage][name] = tile_page
            sections[offset] = tile_page
    for row in geometry.manifest["rows"].values():
        _, y, _ = row["slots"][row["screens"][0]]
        for field in ("layout_table", "scroll_table"):
            offset = row[field] + y * ROW_WIDTH
            sections[offset] = geometry.cartridge[offset:offset + ROW_WIDTH]
    return pages, sections


def _configured_segments(packed, geometry):
    configs = bytearray(packed["configs"])
    segments = {}
    row_ids = set()
    for segment in packed["segments"]:
        step = segment["step"]
        row_id = f"{segment['stage']}/layout/{segment['layout_row']}"
        row = geometry.manifest["rows"][row_id]
        if segment["screens"] != row["screens"]:
            raise ValueError(f"{row_id}: physical geometry differs from the packed segment")
        index = step * CONFIG_STRIDE
        config = bytearray(geometry.configs[row_id])
        if segment.get("continuation"):
            door_column = segment["spawn_cell"][0]
            door_screen = segment["screens"][door_column]
            start_x, start_y, _ = row["slots"][door_screen]
            config[2:6] = bytes((start_x, start_y, *segment["pixel_spawn"]))
        config[MUSIC_INDEX] = segment["music"]
        configs[index:index + CONFIG_SIZE] = config
        segments[step] = {
            "row": row_id, "kind": segment["kind"], "continuation": bool(segment.get("continuation")),
            "start": tuple(config[2:6]), "stock_entrance_music": config[MUSIC_INDEX],
            "native_table_pointers": config[7:11].hex(),
        }
        row_ids.add(row_id)
    if len(segments) != packed["total"] or row_ids != geometry.configs.keys():
        raise ValueError("The installed route does not reference every native geometry row")
    return bytes(configs), segments


def build_private_image(source, blueprints, *, diagnostic_pits=False):
    """Build the stock-loader integration with dormant custom gameplay hooks."""
    blueprints = list(blueprints)
    geometry = allocate_geometry(source, blueprints, hazard_tile=EMPTY if diagnostic_pits else None)
    pages, sections = _native_sections(source, geometry)
    packed, engine, _ = build_campaign(
        blueprints, None, geometry.manifest["screen_pages"], config_template(source),
        dialogue=False, source_rom=source, native_pages=pages,
    )
    configs, segments = _configured_segments(packed, geometry)
    # The native reader uses only the author pages overlaid below. The synthetic
    # page and layout bank images are unreachable with the custom screen hook off.
    image = {
        "banks": {ENGINE_BANK: packed["banks"][ENGINE_BANK]},
        "configs": configs,
    }
    installed, installer = install(source, image, engine, enable_tick_hook=False)
    cartridge = bytearray(installed)
    verified_overlay = bytearray(source)
    for offset, data in sections.items():
        expected = source[offset:offset + len(data)]
        _apply_checked(verified_overlay, offset, expected, data)
        _apply_checked(cartridge, offset, expected, data)
    if verified_overlay != geometry.cartridge:
        raise ValueError("The native overlay has changes outside its verified pages and layout rows")
    bank_capacity = CONFIG_PER_BANK * CONFIG_STRIDE
    for page, bank in enumerate(CONFIG_BANKS):
        stored = configs[page * bank_capacity:(page + 1) * bank_capacity]
        offset = HEADER + bank * BANK + CONFIG_BASE - 0x8000
        if cartridge[offset:offset + len(stored)] != stored:
            raise ValueError(f"The installed native configs in bank {bank} failed readback")

    cartridge = bytes(cartridge)
    return cartridge, {
        "configured_segments": len(segments),
        "allocated_rows": len(geometry.configs),
        "allocated_screens": sum(map(len, geometry.manifest["screen_pages"].values())),
        "segments": segments,
        "fixed_stubs": engine["manifest"]["fixedStubs"],
        "tick_hook": installer["tickHook"],
        "screen_hook": installer["screenHook"],
        "actor_tables_installed": False,
        "dialogue_and_font_installed": False,
        "object_and_prize_streams": "empty",
        "diagnostic_pits": diagnostic_pits,
        "output_sha256": digest(cartridge),
    }


def _select_for_probe(cartridge, manifest, step):
    """Point the production selector arithmetic at a preinstalled config slot."""
    if not 0 <= step < min(manifest["configured_segments"], CONFIG_PER_BANK):
        raise ValueError("Probe slot must be in the first config bank")
    fixed_window = HEADER + 15 * BANK - 0xC000
    stubs = manifest["fixed_stubs"]
    offset = fixed_window + stubs["fx_selector"]
    limit = fixed_window + stubs["fx_config_bank"]
    selector = cartridge[offset:limit]
    loads = [index for index in range(len(selector) - 1) if selector[index:index + 2] == b"\xa5\x73"]
    if len(loads) != 3:
        raise ValueError("Unexpected selector arithmetic source loads")
    probe = bytearray(cartridge)
    for index in loads[1:]:
        _apply_checked(probe, offset + index, b"\xa5\x73", bytes((0xA9, step)))
    return bytes(probe)


def verify_slots(core, cartridge, manifest, slots):
    """Probe selected records in-place; step routing remains a separate test."""
    result = {}
    for slot in slots:
        segment = manifest["segments"][slot]
        expected = (4, 0, *segment["start"], segment["stock_entrance_music"])
        native_pointers = bytes.fromhex(segment["native_table_pointers"])
        first = None
        pcm = []

        def observe(frame, ram):
            nonlocal first
            if (first is None and 650 <= frame < 800 and ram[STEP] == 0
                    and ram[0x7B:0x7F] == native_pointers
                    and tuple(ram[address] for address in (
                        GAME_STATE, AREA, CAMERA_X, CAMERA_Y, PLAYER_X, PLAYER_FOOT_Y, 0xB6,
                    )) == expected):
                first = frame

        def controller(frame):
            return {3} if 120 <= frame <= 640 and frame % 90 < 12 else ()

        probe = cartridge if slot == 0 else _select_for_probe(cartridge, manifest, slot)
        run(core, probe, 850, False, input_schedule=controller, observe_ram=observe,
            observe_audio=lambda frame,data: pcm.append(any(data)))
        if first is None:
            raise RuntimeError(f"Native campaign selector did not load slot {slot} at its configured spawn")
        if len(pcm) != 850 or not any(pcm[first:]):
            raise RuntimeError(f"Native campaign slot {slot} produced no audible PCM")
        result[slot] = first
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("blueprints", nargs="+", type=Path)
    parser.add_argument("--diagnostic-pits", action="store_true")
    parser.add_argument("--core", type=Path)
    parser.add_argument("--probe-slots", nargs="+", type=int, default=(0, 1, 2, 15, 23, 32, 45))
    parser.add_argument("--out", type=Path, help="Local private cartridge; never publish")
    args = parser.parse_args()
    try:
        source = args.rom.read_bytes()
        blueprints = [json.loads(path.read_text(encoding="utf-8")) for path in args.blueprints]
        cartridge, manifest = build_private_image(source, blueprints, diagnostic_pits=args.diagnostic_pits)
        if args.core:
            with redirect_stdout(sys.stderr):
                manifest["intro_checkpoints"] = verify_intro_frames(args.core, source, cartridge)
                manifest["direct_slot_probe_frames"] = verify_slots(args.core, cartridge, manifest, args.probe_slots)
        if args.out:
            if args.out.suffix.lower() != ".nes":
                raise ValueError("Choose a private .nes output path")
            with args.out.open("xb") as file:
                file.write(cartridge)
        print(json.dumps(manifest, indent=2))
    except (OSError, KeyError, ValueError, RuntimeError) as error:
        parser.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
