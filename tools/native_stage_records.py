#!/usr/bin/env python3
"""Encode records for a verified forward-scrolling PAL sublevel.

Object coordinates use layout cells. Prize coordinates use the ordinal
along the scrolling path. The second prize byte packs type in the high
nibble and vertical cell in the low nibble, verified on the exact Europe ROM.
These address spaces are supplied separately.
"""
import argparse
import json
from pathlib import Path

from compile_level_blueprint import compile_blueprint
from restaurant_layout import first_stage, records
from rom_patch import validate_rom


def nibble(value):
    return type(value) is int and 0 <= value < 16


def encode_screens(bundle, slots, bindings, *, include_events=False):
    """Return decoded record tuples for placement in an engine stream."""
    objects = []
    prizes = []
    screens = {screen["id"]: screen for screen in bundle["screens"]}
    if not slots or slots.keys() - screens.keys():
        raise ValueError("Missing or unknown layout screens")
    occupied = set()
    steps = set()
    placement_kinds = {"b", "e", "*"}
    event_kinds = {"D", "X"} if include_events else set()
    for screen_id, slot in slots.items():
        cell_x, cell_y, ordinal = slot
        if not (type(cell_x) is int and type(cell_y) is int and
                0 <= cell_x < 8 and 0 <= cell_y < 8 and nibble(ordinal)):
            raise ValueError(f"{screen_id}: invalid engine layout slot")
        if (cell_x, cell_y) in occupied or ordinal in steps:
            raise ValueError(f"{screen_id}: repeated layout or prize position")
        occupied.add((cell_x, cell_y))
        steps.add(ordinal)
        for marker in screens[screen_id]["markers"]:
            kind = marker["kind"]
            if kind in event_kinds and kind not in bindings:
                continue
            if kind not in placement_kinds and kind not in event_kinds:
                continue
            if kind not in bindings:
                raise ValueError(f"{screen_id}: unbound placement marker {kind}")
            stream, native_id = bindings[kind]
            x, y = marker["x"], marker["y"]
            if not (nibble(x) and nibble(y) and y < 15):
                raise ValueError(f"{screen_id}: invalid placement coordinates for {kind}")
            if kind in event_kinds and stream != "objects":
                raise ValueError(f"{screen_id}: event {kind} requires a native object binding")
            if stream == "objects" and type(native_id) is int and 0 <= native_id < 256:
                objects.append((16 * cell_x + x, 16 * cell_y + y, native_id))
            elif stream == "prizes" and nibble(native_id):
                address = 16 * ordinal + x
                if address == 255:
                    raise ValueError("Prize position collides with stream terminator")
                prizes.append((address, 16 * native_id + y))
            else:
                raise ValueError(f"{screen_id}: invalid native binding for {kind}")
    return {"objects": sorted(objects), "prizes": sorted(prizes)}


def stock_stream_regions(source):
    """Return original stream spans that can be reused in the private image."""
    from inspect_pal_music import CONFIG_SIZE, TABLE_ENTRIES
    from restaurant_layout import BANK_BIAS, TABLE, word

    validate_rom(source)
    configs = {word(source, TABLE + 2 * slot) for slot in range(TABLE_ENTRIES)}
    configs = {address + 16 for address in configs if 0x8000 <= address <= 0xC000 - CONFIG_SIZE}
    regions = {}
    for stream, field, stride in (("objects", 15, 3), ("prizes", 13, 2)):
        offsets = {word(source, config + field) + BANK_BIAS for config in configs}
        merged = []
        for start in sorted(offsets):
            end = start + stride * len(records(source, start, stride)) + 1
            if not 0xC010 <= start < end <= 0x10010:
                raise ValueError(f"{stream}: stock stream crosses its PAL PRG window")
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
            else:
                merged.append((start, end))
        regions[stream] = merged
    for start, end in regions["objects"]:
        if any(start < other_end and other_start < end for other_start, other_end in regions["prizes"]):
            raise ValueError("Native object and prize pools overlap")
    return regions


def allocate_segment_streams(source, segments):
    """Allocate native object/prize streams and return file pointers and patches.

    Each mapping key identifies a segment. Empty streams of the same kind
    share one terminator. All spans come from independently bounded stock
    streams, and should be installed only in the private expansion image.
    """
    regions = stock_stream_regions(source)
    pointers = {segment: {} for segment in segments}
    patches = {}
    for stream, stride in (("objects", 3), ("prizes", 2)):
        payloads = {}
        for segment, tables in segments.items():
            rows = tables[stream]
            if len(rows) >= 256 or any(len(row) != stride or row[0] == 255 for row in rows):
                raise ValueError(f"{segment}: invalid native {stream} records")
            payload = b"".join(bytes(row) for row in rows) + b"\xff"
            payloads.setdefault(payload, []).append(segment)
        available = list(regions[stream])
        for payload, owners in sorted(payloads.items(), key=lambda item: (-len(item[0]), item[0])):
            fits = [(end - start, index) for index, (start, end) in enumerate(available)
                    if len(payload) <= end - start]
            if not fits:
                raise ValueError(f"{stream}: no contiguous native space for {owners}")
            _, index = min(fits)
            offset, end = available[index]
            patches[offset] = payload
            available[index] = (offset + len(payload), end)
            for segment in owners:
                pointers[segment][stream] = offset
    return pointers, patches


def replace_first_stage_slot(source, bundle, screen_id, bindings, cartridge=None):
    """Patch one slot in a temporary cartridge, bounded by the original streams."""
    validate_rom(source)
    stage = first_stage(source)
    cell_x, cell_y, ordinal = 1, 2, 1
    additions = encode_screens(bundle, {screen_id: (cell_x, cell_y, ordinal)}, bindings)
    output = bytearray(source if cartridge is None else cartridge)
    for stream, stride in (("objects", 3), ("prizes", 2)):
        offset = stage["pointers"][stream]
        original = records(source, offset, stride)
        if stream == "objects":
            kept = [row for row in original if (row[0] >> 4, row[1] >> 4) != (cell_x, cell_y)]
        else:
            kept = [row for row in original if row[0] >> 4 != ordinal]
        sort_key = (lambda row: row[0]) if stream == "objects" else (lambda row: row[0] >> 4)
        if kept != sorted(kept, key=sort_key):
            raise ValueError(f"{stream}: unexpected original stream order")
        updated = sorted(kept + additions[stream], key=sort_key)
        if len(updated) > len(original):
            raise ValueError(f"{stream}: replacement exceeds verified span")
        encoded = b"".join(bytes(row) for row in updated) + b"\xff"
        span = len(original) * stride + 1
        if output[offset:offset + span] != source[offset:offset + span]:
            raise ValueError(f"{stream}: cartridge stream differs from the reference revision")
        output[offset:offset + len(encoded)] = encoded
        if records(output, offset, stride) != updated:
            raise ValueError(f"{stream}: native record readback differs")
    return bytes(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blueprint", type=Path)
    parser.add_argument("bindings", type=Path)
    parser.add_argument("--screen", default="S02")
    parser.add_argument("--rom", type=Path)
    parser.add_argument("--core", type=Path)
    parser.add_argument("--terrain", type=Path)
    args = parser.parse_args()
    bundle = compile_blueprint(json.loads(args.blueprint.read_text(encoding="utf-8")))
    bindings = json.loads(args.bindings.read_text(encoding="utf-8"))
    compiled = encode_screens(bundle, {args.screen: (1, 2, 1)}, bindings)
    print(json.dumps({key: len(rows) for key, rows in compiled.items()}))
    if any((args.rom, args.core, args.terrain)):
        if not all((args.rom, args.core, args.terrain)):
            parser.error("Provide --rom, --core and --terrain together")
        replay(args, bundle, bindings)


def replay(args, bundle, bindings):
    from nes_core_smoke import run
    from probe_runtime_screen import make_probe
    from restaurant_screens import screen_offset

    source = args.rom.read_bytes()
    terrain = args.terrain.read_bytes()
    banked_geometry = make_probe(source, terrain)
    banked = replace_first_stage_slot(source, bundle, args.screen, bindings, banked_geometry)
    direct = replace_first_stage_slot(source, bundle, args.screen, bindings)
    offset = screen_offset(6)
    direct = direct[:offset] + terrain + direct[offset + len(terrain):]
    without_records = run(args.core, banked_geometry, 1250, False, True)["frames"]
    expected = run(args.core, direct, 1250, False, True)["frames"]
    observed = run(args.core, banked, 1250, False, True)["frames"]
    if observed != expected:
        raise RuntimeError("Banked and direct native-record replays differ")
    changed = [frame for frame, snapshot in observed.items() if without_records[frame] != snapshot]
    if not changed:
        raise RuntimeError("The PAL replay did not distinguish changed object/prize records")
    print(f"PASS: {len(observed)} matching control frames, native records changed {len(changed)} frames")


if __name__ == "__main__":
    main()
