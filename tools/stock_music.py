#!/usr/bin/env python3
"""Resolve authored music cues to verified stock PAL area bytes.

The cue → original-area profile comes from the audio integration branch; the
area → config-byte table is the locally verified mapping recorded during that
review.  Only nine bytes are stored: no sequences, instruments or ROM data.
With a local cartridge the caller should prefer ``pal_campaign_data`` so the
bytes are re-derived from the exact image.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class MusicError(ValueError):
    """Raised for unknown cues or areas."""


def load_profile():
    profile = json.loads((ROOT / "audio/pal_stock_profile.json").read_text(encoding="utf-8"))
    areas = json.loads((ROOT / "design/stock_music_bytes.json").read_text(encoding="utf-8"))["areas"]
    return profile, {area: int(byte) for area, byte in areas.items()}


def resolve(blueprints):
    profile, bytes_by_area = load_profile()
    music = {}
    for blueprint in blueprints:
        stage = blueprint["stage"]
        cue = blueprint.get("assignments", {}).get("music")
        if not isinstance(cue, str) or cue not in profile:
            raise MusicError(f"{stage}: unbound or unknown cue {cue!r}")
        area = profile[cue]
        if area not in bytes_by_area:
            raise MusicError(f"{stage}: no verified byte for area {area}")
        music[stage] = bytes_by_area[area]
    if len(music) != 12:
        raise MusicError(f"Expected 12 stage cues, got {len(music)}")
    return music


def self_test():
    blueprints = [json.loads(path.read_text(encoding="utf-8"))
                  for path in sorted((ROOT / "design/blueprints").glob("*.json"))]
    music = resolve(blueprints)
    assert music["1-1"] == 3 and music["6-2"] == 12
    assert music["2-2"] == 4 and music["3-2"] == 5
    assert music["2-1"] == 8 and music["5-1"] == 9
    assert all(0 < byte < 256 for byte in music.values())
    print(f"PASS: stock music bytes for {len(music)} stages: {music}")


if __name__ == "__main__":
    self_test()
