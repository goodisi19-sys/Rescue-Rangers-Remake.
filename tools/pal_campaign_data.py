#!/usr/bin/env python3
"""Resolve the campaign catalog's music using verified stock PAL area configs.

The local JSON profile maps each authored cue to an original area, for
example {"bakery": "1-1"}. The output contains one engine configuration
byte per stage in catalog order. It contains no music sequences or
instrument data. Integrators can set byte 19 of a native stage config.
"""
import argparse
import json
from pathlib import Path

from compile_campaign import campaign_order
from inspect_pal_music import CONFIG_SIZE, MUSIC_INDEX, inspect_music


def build_stage_music(catalog, profile, source_rom):
    """Return PAL music bytes in the compiled route's entry-to-finale order."""
    if not isinstance(catalog, dict) or type(catalog.get("schema")) is not int or catalog["schema"] != 1:
        raise ValueError("Expected campaign catalog schema 1")
    if catalog.get("unresolvedNext") is not None:
        raise ValueError("PAL music table requires a complete campaign route")
    stages = catalog["stages"]
    order, _ = campaign_order(stages, catalog["entry"], allow_incomplete=False)
    if order != catalog["order"]:
        raise ValueError("Catalog order does not match the compiled route")
    if not isinstance(profile, dict) or any(
        not isinstance(cue, str) or not cue.strip() or not isinstance(area, str)
        for cue, area in profile.items()
    ):
        raise ValueError("Expected a mapping from cue names to original PAL areas")
    music = inspect_music(source_rom)
    for cue, area in profile.items():
        if area not in music:
            raise ValueError(f"{cue}: unknown original PAL area {area}")
    commands = bytearray()
    for stage in order:
        cue = stages[stage]["assignments"].get("music")
        if not isinstance(cue, str) or cue not in profile:
            raise ValueError(f"{stage}: unbound music cue {cue!r}")
        commands.append(music[profile[cue]]["music_byte"])
    return bytes(commands)


def set_config_music(config, command):
    """Update a native stage configuration while preserving its other bytes."""
    if not isinstance(config, bytes) or len(config) != CONFIG_SIZE:
        raise ValueError(f"Expected a {CONFIG_SIZE}-byte PAL stage config")
    if type(command) is not int or not 0 <= command <= 255:
        raise ValueError("Expected a PAL stage configuration byte")
    return config[:MUSIC_INDEX] + bytes([command]) + config[MUSIC_INDEX + 1:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path, help="Local exact Europe PAL ROM")
    parser.add_argument("catalog", type=Path, help="Generated campaign catalog.json")
    parser.add_argument("profile", type=Path, help="Local JSON mapping from cue to original PAL area")
    parser.add_argument("--out", type=Path, required=True, help="New stage-ordered binary music table")
    args = parser.parse_args()
    try:
        catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
        profile = json.loads(args.profile.read_text(encoding="utf-8"))
        table = build_stage_music(catalog, profile, args.rom.read_bytes())
        with args.out.open("xb") as output:
            output.write(table)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(f"Bound stock PAL music for {len(table)} stages")


if __name__ == "__main__":
    main()
