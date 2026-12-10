#!/usr/bin/env python3
"""Build the dialogue payload, event/story tables and font CHR for the engine.

Reuses the host compiler from the dialogue branch unchanged:
compile_dialogue_font -> encode_campaign_dialogue -> pack_dialogue_events, then
adds the runtime trigger table (dialogue_story).  Everything is validated before
it is placed in the engine bank.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import campaign_memory
import dialogue_story
from build_campaign_dialogue import build as build_host
from pack_dialogue_events import pack_events

ROOT = Path(__file__).resolve().parents[1]


class DialogueAssetError(ValueError):
    """Raised when dialogue assets do not fit the shared memory map."""


def build(catalog, font, story, stage_order):
    if not stage_order or len(stage_order) != len(set(stage_order)):
        raise DialogueAssetError("Invalid stage order")
    chr_data, payload, manifest = build_host(catalog, font, first_tile=0, width=24)
    events, flag_bits = pack_events(manifest, stage_order)
    story_bytes, story_manifest = dialogue_story.build(catalog, story, stage_order, flag_bits)
    boss_count = len(stage_order)
    boss = bytearray(b"\xff" * boss_count)
    for index, mask in story_manifest["bossFlags"].items():
        boss[int(index)] = mask
    if len(payload) > campaign_memory.PRG["dialogue.payload"].end - campaign_memory.PRG["dialogue.payload"].start:
        raise DialogueAssetError("Dialogue payload does not fit its region")
    if len(events) > campaign_memory.PRG["dialogue.events"].end - campaign_memory.PRG["dialogue.events"].start:
        raise DialogueAssetError("Event table does not fit its region")
    if len(story_bytes) > campaign_memory.PRG["dialogue.story"].end - campaign_memory.PRG["dialogue.story"].start:
        raise DialogueAssetError("Story table does not fit its region")
    if boss_count > 16:
        raise DialogueAssetError("Boss flag table exceeds 16 stages")
    if len(chr_data) != 16 * len(manifest["glyphs"]):
        raise DialogueAssetError("Font CHR size mismatch")
    if len(chr_data) > campaign_memory.CHR["font"].end - campaign_memory.CHR["font"].start:
        raise DialogueAssetError("Font CHR exceeds its reserved area")
    return {
        "chr": chr_data,
        "payload": payload,
        "events": events,
        "story": story_bytes,
        "boss": bytes(boss),
        "manifest": {
            "schema": 1,
            "scenes": manifest["scenes"],
            "glyphs": manifest["glyphs"],
            "eventFlags": flag_bits,
            "placements": {
                "payload": {"bank": 13, "offset": campaign_memory.PRG["dialogue.payload"].start},
                "events": {"bank": 13, "offset": campaign_memory.PRG["dialogue.events"].start},
                "story": {"bank": 13, "offset": campaign_memory.PRG["dialogue.story"].start},
                "boss": {"bank": 13, "offset": campaign_memory.PRG["dialogue.boss"].start
                         if "dialogue.boss" in campaign_memory.PRG else 0},
                "chr": {"bank": campaign_memory.FONT_CHR_BANK, "tile": 0},
            },
            "story": story_manifest,
            "sizes": {"chr": len(chr_data), "payload": len(payload),
                      "events": len(events), "story": len(story_bytes)},
        },
    }


def load_defaults(stage_order):
    catalog = json.loads((ROOT / "localization/golden_passage_ru.json").read_text(encoding="utf-8"))
    font = json.loads((ROOT / "localization/font_ru_uppercase_8x8.json").read_text(encoding="utf-8"))
    story = json.loads((ROOT / "design/dialogue_story.json").read_text(encoding="utf-8"))
    return build(catalog, font, story, stage_order)


def self_test():
    order = ["1-1", "1-2", "2-2", "3-2", "6-2"]
    catalog = json.loads((ROOT / "localization/golden_passage_ru.json").read_text(encoding="utf-8"))
    font = json.loads((ROOT / "localization/font_ru_uppercase_8x8.json").read_text(encoding="utf-8"))
    story = json.loads((ROOT / "design/dialogue_story.json").read_text(encoding="utf-8"))
    # The real catalogue covers twelve stages; use its own order.
    order = ["1-1", "1-2", "2-1", "2-2", "3-1", "3-2",
             "4-1", "4-2", "5-1", "5-2", "6-1", "6-2"]
    assets = build(catalog, font, story, order)
    assert assets["manifest"]["sizes"]["chr"] == 640
    assert assets["manifest"]["eventFlags"] == {
        "fatcat_defeated": 1, "mepps_defeated": 2, "zipper_free": 4}
    assert len(assets["boss"]) == 12
    assert assets["manifest"]["story"]["stageOverrides"]["mole_defeated"] == {
        "catalog": "2-1", "runtime": "2-2"}
    for name, limit in (("payload", 0x600), ("events", 0x100), ("story", 0x100)):
        assert len(assets[name]) <= limit, name
    print("PASS: dialogue payload, events, story, boss flags and font fit the memory map")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["self-test", "build"])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.command == "self-test":
        self_test()
        return
    order = ["1-1", "1-2", "2-1", "2-2", "3-1", "3-2",
             "4-1", "4-2", "5-1", "5-2", "6-1", "6-2"]
    assets = load_defaults(order)
    if not args.out:
        raise SystemExit("--out is required")
    if args.out.exists():
        raise SystemExit("Choose a new output directory")
    args.out.mkdir()
    (args.out / "font.chr").write_bytes(assets["chr"])
    (args.out / "dialogue.bin").write_bytes(assets["payload"])
    (args.out / "events.bin").write_bytes(assets["events"])
    (args.out / "story.bin").write_bytes(assets["story"])
    (args.out / "boss.bin").write_bytes(assets["boss"])
    (args.out / "manifest.json").write_text(
        json.dumps(assets["manifest"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("PASS: dialogue assets written")


if __name__ == "__main__":
    main()
