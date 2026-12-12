#!/usr/bin/env python3
"""Install native geometry and the production transition dispatcher.

The optional real-object/prize proof uses previously verified stock PAL IDs
and guarded scratch bytes; it is deliberately not a release bank allocator.
"""

import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from engine_pack import CONFIG_BASE, CONFIG_BANKS, CONFIG_PER_BANK, CONFIG_STRIDE, ENGINE_BANK
from compile_level_blueprint import compile_blueprint
from native_stage_records import encode_screens
from expand_prg import BANK, HEADER
from inspect_pal_music import CONFIG_SIZE, MUSIC_INDEX
from native_campaign_build import build_campaign, config_template, install
from native_repack import PAGE_SIZE, page_for
from nes_core_smoke import run
from pal_campaign_entry import _apply_checked
from restaurant_layout import BANK_BIAS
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



# Verified 0xFF bank-3 scratch space. This is diagnostic-only and cannot be
# promoted into a release allocation without the coordinator's approval.
PILOT_STREAM_BEGIN = 0xFF3E
PILOT_STREAM_END = 0xFFF0
PILOT_STAGES = frozenset(("1-1", "1-2"))
PILOT_BINDINGS = {"b": ("prizes", 4), "e": ("objects", 39)}


def _pilot_stream_sections(source, blueprints, geometry, packed, configs):
    """Link tested stock object/prize records to native row configs.

    This is an opt-in real-core integration probe, NOT the final allocator.
    Original streams and all other stages remain unaffected. The only
    placement IDs here have documented independent PAL visual/interaction
    evidence; unknown stars, doors and custom actors remain deliberately off.
    """
    if source[PILOT_STREAM_BEGIN:PILOT_STREAM_END] != bytes([255]) * (
            PILOT_STREAM_END - PILOT_STREAM_BEGIN):
        raise ValueError("PAL pilot stream scratch is not empty")
    from stock_actor_pilot import bind_pilot
    from stock_actor_bindings import PROFILE
    profile = json.loads(PROFILE.read_text())
    compiled = {bp["stage"]: bp for bp in blueprints if bp["stage"] in PILOT_STAGES}
    if set(compiled) != PILOT_STAGES:
        raise ValueError("Pilot native streams require Bakery and Cellar")
    # Keep one shared sentinel for empty streams, deduplicate identical
    # payloads, and fail closed before modifying the private cartridge.
    allocations = {b"\xff": PILOT_STREAM_BEGIN}
    patches = {PILOT_STREAM_BEGIN: b"\xff"}
    cursor = PILOT_STREAM_BEGIN + 1
    table = {}
    counts = {"objects": 0, "prizes": 0}
    for row_id, row in geometry.manifest["rows"].items():
        stage = row_id.partition("/")[0]
        if stage not in PILOT_STAGES:
            continue
        records = bind_pilot(stage, compiled[stage], row["slots"], profile, source)
        if geometry.configs[row_id][1] != records["required_sprite_bank"]:
            raise ValueError(f"{row_id}: incompatible native sprite bank")
        table[row_id] = {}
        for stream in ("objects", "prizes"):
            stride = 3 if stream == "objects" else 2
            rows = records[stream]
            if any(len(record) != stride for record in rows):
                raise ValueError(f"{row_id}: invalid {stream} stride")
            payload = b"".join(bytes(record) for record in rows) + b"\xff"
            if payload not in allocations:
                if cursor + len(payload) > PILOT_STREAM_END:
                    raise ValueError("Pilot PAL scratch cannot hold native streams")
                allocations[payload] = cursor
                patches[cursor] = payload
                cursor += len(payload)
            table[row_id][stream] = allocations[payload]
            counts[stream] += len(rows)
    configured = bytearray(configs)
    for segment in packed["segments"]:
        row_id = f"{segment['stage']}/layout/{segment['layout_row']}"
        if row_id not in table:
            continue
        offset = segment["step"] * CONFIG_STRIDE
        for stream, field in (("prizes", 13), ("objects", 15)):
            address = table[row_id][stream] - BANK_BIAS
            configured[offset + field:offset + field + 2] = address.to_bytes(2, "little")
    return bytes(configured), patches, {
        "scope": "diagnostic opt-in, stages 1-1/1-2 only",
        "records": counts, "rows": len(table), "used_bytes": cursor - PILOT_STREAM_BEGIN,
        "capacity_bytes": PILOT_STREAM_END - PILOT_STREAM_BEGIN,
        "unknown_markers_unbound": ("*", "D", "X", "C"),
    }

def build_private_image(source, blueprints, *, diagnostic_pits=False, pilot_native_streams=False):
    """Build the stock-loader integration with the live route dispatcher.

    ``pilot_native_streams`` is a bounded opt-in diagnostic. Its native
    records are proven PAL encodings, but gameplay with all active obstacles
    needs separate controller completion evidence.
    """
    blueprints = list(blueprints)
    geometry = allocate_geometry(source, blueprints, hazard_tile=EMPTY if diagnostic_pits else None)
    pages, sections = _native_sections(source, geometry)
    packed, engine, _ = build_campaign(
        blueprints, None, geometry.manifest["screen_pages"], config_template(source),
        dialogue=False, source_rom=source, native_pages=pages,
    )
    configs, segments = _configured_segments(packed, geometry)
    pilot_manifest = None
    if pilot_native_streams:
        configs, stream_sections, pilot_manifest = _pilot_stream_sections(
            source, blueprints, geometry, packed, configs)
        for start, data in stream_sections.items():
            for other, existing in sections.items():
                if start < other + len(existing) and other < start + len(data):
                    raise ValueError("Native pilot stream overlaps authored geometry")
        sections.update(stream_sections)
    # The native reader uses only the author pages overlaid below. The synthetic
    # page and layout bank images are unreachable with the custom screen hook off.
    image = {
        "banks": {ENGINE_BANK: packed["banks"][ENGINE_BANK]},
        "configs": configs,
    }
    installed, installer = install(source, image, engine, enable_tick_hook=True)
    cartridge = bytearray(installed)
    verified_overlay = bytearray(source)
    for offset, data in sections.items():
        expected = source[offset:offset + len(data)]
        _apply_checked(verified_overlay, offset, expected, data)
        _apply_checked(cartridge, offset, expected, data)
    # The geometry image cannot include the optional stream extension.
    if pilot_native_streams:
        compare = bytearray(verified_overlay)
        for offset, data in stream_sections.items():
            compare[offset:offset + len(data)] = source[offset:offset + len(data)]
        if compare != geometry.cartridge:
            raise ValueError("Native overlay differs outside geometry and pilot streams")
    elif verified_overlay != geometry.cartridge:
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
        "object_and_prize_streams": pilot_manifest or "empty",
        "diagnostic_pits": diagnostic_pits,
        "route_dispatch_enabled": True,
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
    parser.add_argument("--pilot-native-streams", action="store_true",
                        help="Opt-in bounded bank-3 scratch probe for Bakery/Cellar; not a release allocation")
    parser.add_argument("--core", type=Path)
    parser.add_argument("--probe-slots", nargs="+", type=int, default=(0, 1, 2, 15, 23, 32, 45))
    parser.add_argument("--out", type=Path, help="Local private cartridge; never publish")
    args = parser.parse_args()
    try:
        source = args.rom.read_bytes()
        blueprints = [json.loads(path.read_text(encoding="utf-8")) for path in args.blueprints]
        cartridge, manifest = build_private_image(
            source, blueprints, diagnostic_pits=args.diagnostic_pits,
            pilot_native_streams=args.pilot_native_streams)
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
