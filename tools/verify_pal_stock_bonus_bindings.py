#!/usr/bin/env python3
"""Local, read-only PAL check for original bonus-room resource preservation.

This never exports proprietary data or modifies the user's ROM. The in-memory
expanded control must pass, and the current authored-geometry diagnostic must
be rejected if it overwrites stock bonus layout/scroll. That diagnostic is NOT
an acceptance test for the playable expansion.
"""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from expand_prg import expand
from music_stock_rooms import replay_room_cues
from pal_campaign_geometry_image import build_private_image
from rom_patch import validate_rom
from stock_bonus_bindings import ROOM_SLOTS, StockBonusError, check_preserved

ROOT = Path(__file__).resolve().parents[1]


def verify(core: Path, source: bytes):
    validate_rom(source)
    stock = replay_room_cues(core, source)
    # The byte-preserving expanded control does not allocate/patch anything.
    expanded = expand(source)
    controls = [check_preserved(source, expanded, room) for room in ROOM_SLOTS]
    blueprints = [json.loads(p.read_text(encoding="utf-8"))
                  for p in sorted((ROOT / "design/blueprints").glob("*.json"))]
    # This is an existing geometry-only diagnostic with hazard pits flattened;
    # it has NOT relocated the stock bonus rooms' shared 64-byte layout tables.
    image, _ = build_private_image(source, blueprints, diagnostic_pits=True)
    conflicts = {}
    for room in ROOM_SLOTS:
        try:
            check_preserved(source, image, room)
        except StockBonusError as exc:
            conflicts[room] = str(exc)
    if set(conflicts) != set(ROOM_SLOTS):
        raise RuntimeError("Stock bonus dependency conflict changed; re-audit relocation")
    return {
        "stock_room_replays": [{"slot": r["slot"], "audible_pcm_frames": r["nonzero_pcm_frames"]}
                               for r in stock["rooms"] if r["slot"] in ROOM_SLOTS.values()],
        "unaltered_expanded_control": controls,
        "existing_diagnostic_geometry_conflicts": conflicts,
        "integration_status": "blocked until original room tables are protected or relocated",
        "scope": "real PAL direct room boot, not authentic new-campaign bonus entry/exit/rewards",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rom", type=Path, required=True)
    p.add_argument("--core", type=Path, required=True)
    a = p.parse_args()
    with redirect_stdout(sys.stderr):
        report = verify(a.core, a.rom.read_bytes())
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
