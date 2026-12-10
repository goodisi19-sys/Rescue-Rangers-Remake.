#!/usr/bin/env python3
"""Bind a forward PAL screen route to native object and prize streams.

The local replay relinks both first-stage stream pointers to guarded bank-3
padding. It tests a two-screen slice and emits no cartridge or pixel data.
"""

import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from compile_campaign import validate_assignments
from compile_level_blueprint import compile_blueprint
from native_stage_records import encode_screens
from nes_core_smoke import run
from restaurant_layout import BANK_BIAS, first_stage, records
from rom_patch import validate_rom


STREAMS = {"objects": (15, 3), "prizes": (13, 2)}
MARKERS = {"b", "e", "*"}


def encode_route(blueprint, slots, marker_bindings, named_bindings):
    bundle = compile_blueprint(blueprint)
    screens = {screen["id"]: screen for screen in bundle["screens"]}
    assignments = blueprint.get("assignments", {})
    validate_assignments(bundle["stage"], screens, assignments)
    # Validate layout and route coordinates together, including identical cells
    # or prize ordinals, before encoding each screen's variant-specific records.
    encode_screens({"screens": [dict(screen, markers=[]) for screen in screens.values()]}, slots, {})
    output = {stream: [] for stream in STREAMS}
    for screen_id, slot in slots.items():
        overrides = {
            (item["x"], item["y"]): item["id"]
            for item in assignments.get("objects", {}).get(screen_id, [])
        }
        seen = set()
        for marker in screens[screen_id]["markers"]:
            kind = marker["kind"]
            point = (marker["x"], marker["y"])
            if kind not in MARKERS:
                if point in overrides:
                    raise ValueError(f"{screen_id}: marker {kind} needs its own runtime adapter")
                continue
            if (any(type(axis) is not int for axis in point) or
                    not (0 <= point[0] < 16 and 0 <= point[1] < 15) or point in seen):
                raise ValueError(f"{screen_id}: invalid or duplicate marker position {point}")
            seen.add(point)
            if point in overrides:
                cue = overrides[point]
                if cue not in named_bindings:
                    raise ValueError(f"{screen_id}: unbound variant {cue}")
                binding = named_bindings[cue]
            else:
                if kind not in marker_bindings:
                    raise ValueError(f"{screen_id}: unbound marker {kind}")
                binding = marker_bindings[kind]
            single = {"screens": [dict(screens[screen_id], markers=[marker])]}
            encoded = encode_screens(single, {screen_id: slot}, {kind: binding})
            for stream, rows in encoded.items():
                output[stream].extend(rows)
    return {stream: sorted(rows) for stream, rows in output.items()}


def install_for_replay(source, native_streams):
    validate_rom(source)
    stage = first_stage(source)
    # This span was inspected on the exact Europe SHA; its contents must
    # remain padding. It is an experiment allocation, not release free space.
    start, end = 0xFF3E, 0xFFF0
    if source[start:end] != bytes([255]) * (end - start):
        raise ValueError("Verified bank-3 probe padding differs")
    output = bytearray(source)
    offsets = {}
    cursor = start
    for stream, (field, stride) in STREAMS.items():
        rows = native_streams[stream]
        if any(len(row) != stride or row[0] == 255 for row in rows):
            raise ValueError(f"{stream}: invalid engine stream records")
        data = b"".join(bytes(row) for row in rows) + b"\xff"
        if cursor + len(data) > end:
            raise ValueError("Native streams exceed bank-3 probe space")
        output[cursor:cursor + len(data)] = data
        pointer = stage["config"] + field
        output[pointer:pointer + 2] = (cursor - BANK_BIAS).to_bytes(2, "little")
        offsets[stream] = cursor
        cursor += len(data)
    updated_stage = first_stage(output)
    for stream, (_, stride) in STREAMS.items():
        if updated_stage["pointers"][stream] != offsets[stream] or records(output, offsets[stream], stride) != native_streams[stream]:
            raise RuntimeError(f"{stream}: relocated native stream readback differs")
    return bytes(output)


def verify_replay(core, source, blueprint, marker_bindings, named_bindings):
    validate_rom(source)
    stage = first_stage(source)
    # Known forward-scrolling restaurant prefix: screen layout cells 0/1
    # in row 2 correspond to prize ordinals 0/1.
    slots = {"S01": (0, 2, 0), "S02": (1, 2, 1)}
    replacement = encode_route(blueprint, slots, marker_bindings, named_bindings)
    original = {
        stream: records(source, stage["pointers"][stream], field[1])
        for stream, field in STREAMS.items()
    }
    empty = {
        "objects": [row for row in original["objects"] if (row[0] >> 4, row[1] >> 4) not in {(0, 2), (1, 2)}],
        "prizes": [row for row in original["prizes"] if row[0] >> 4 not in {0, 1}],
    }

    def frames(cartridge):
        return run(core, cartridge, 1250, False, True)["frames"]

    baseline = frames(source)
    relocated = frames(install_for_replay(source, original))
    if not baseline or relocated != baseline:
        raise RuntimeError("Relocated original streams diverge from the unmodified ROM")
    control = frames(install_for_replay(source, empty))
    result = {}
    for stream in STREAMS:
        case = dict(empty)
        # Preserve the exact order of unaffected entries. This prefix
        # replacement exclusively targets earlier route positions.
        case[stream] = replacement[stream] + empty[stream]
        observed = frames(install_for_replay(source, case))
        if observed.keys() != control.keys():
            raise RuntimeError("Incomplete PAL checkpoints")
        changed = [int(frame) for frame in control if observed[frame] != control[frame]]
        if not changed:
            raise RuntimeError(f"{stream}: replacement had no visible effect")
        result[stream] = {"replacements": len(replacement[stream]), "changed_checkpoints": changed}
    return {"original_checkpoints_preserved": len(baseline), "streams": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--core", required=True, type=Path)
    parser.add_argument("--blueprint", required=True, type=Path)
    parser.add_argument("--bindings", required=True, type=Path)
    parser.add_argument("--named-bindings", type=Path)
    args = parser.parse_args()
    blueprint = json.loads(args.blueprint.read_text(encoding="utf-8"))
    bindings = json.loads(args.bindings.read_text(encoding="utf-8"))
    named = json.loads(args.named_bindings.read_text(encoding="utf-8")) if args.named_bindings else {}
    with redirect_stdout(sys.stderr):
        result = verify_replay(args.core, args.rom.read_bytes(), blueprint, bindings, named)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
