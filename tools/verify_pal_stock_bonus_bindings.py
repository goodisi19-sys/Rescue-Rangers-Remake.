#!/usr/bin/env python3
"""Local, read-only PAL check for original bonus-room resource preservation.

This never exports proprietary data or modifies the user's ROM. Both the
unmodified expanded control and the integrated authored geometry must preserve
the original bonus data. This does NOT prove in-game entry/return/rewards.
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
    image, _ = build_private_image(source, blueprints, diagnostic_pits=True)
    preserved = [check_preserved(source, image, room) for room in ROOM_SLOTS]
    # The guard must still reject intentional corruption, without touching or
    # exporting the source ROM or persisting any modified private image.
    from stock_bonus_bindings import dependencies
    corrupted = bytearray(image)
    layout = dependencies(source, "red_ball")["layout"][0]
    corrupted[layout] ^= 1
    negative_checks = []
    for room in ROOM_SLOTS:
        try:
            check_preserved(source, bytes(corrupted), room)
        except StockBonusError:
            negative_checks.append(room)
    if set(negative_checks) != set(ROOM_SLOTS):
        raise RuntimeError("Bonus preservation negative control unexpectedly passed")
    return {
        "stock_room_replays": [{"slot": r["slot"], "audible_pcm_frames": r["nonzero_pcm_frames"]}
                               for r in stock["rooms"] if r["slot"] in ROOM_SLOTS.values()],
        "unaltered_expanded_control": controls,
        "campaign_geometry_preserved_bonus_resources": preserved,
        "negative_corruption_controls_rejected": negative_checks,
        "integration_status": "bonus resources preserved; native entry/return/reward NOT VERIFIED",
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
