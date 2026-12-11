#!/usr/bin/env python3
"""Bind authored scenes to gameplay triggers and emit the runtime story table.

The existing dialogue compiler owns payloads and event records; this module only
decides *when* a scene may start:

    kind 0  boot (intro, stage index 255)
    kind 1  stage entry
    kind 2  boss defeated in the current stage
    kind 3  stage exit (played before the transition to the next stage)

Records keep the catalogue order so the scene index matches the event table.
The boss flag table maps a stage index to the story flag set on victory (or 255).
"""
from __future__ import annotations

import argparse
import json

KIND_BOOT, KIND_STAGE, KIND_BOSS, KIND_EXIT = 0, 1, 2, 3
TRIGGERS = {"boot": KIND_BOOT, "stage": KIND_STAGE, "boss": KIND_BOSS,
            "exit": KIND_EXIT}
NO_FLAG = 0xFF
# Native PAL scene cues observed in original-game traces; not NSF ordinals.
SCENE_MUSIC = {"opening": 0x0F, "interlude": 0x17, "ending": 0x18}
SCENE_MUSIC_BINDINGS = {"intro": "opening", "zipper_rescue": "interlude", "finale": "ending"}


class StoryError(ValueError):
    """Raised for invalid or unreachable story bindings."""


def build(catalog, story, stage_order, flag_bits):
    if story.get("schema") != 1:
        raise StoryError("Story schema must be 1")
    bindings = story.get("scenes")
    if not isinstance(bindings, dict):
        raise StoryError("Story scenes must be an object")
    scenes = catalog["scenes"]
    ids = [scene["id"] for scene in scenes]
    if len(ids) != len(set(ids)):
        raise StoryError("Duplicate scene ID")
    if set(bindings) != set(ids):
        missing = set(ids) - set(bindings)
        extra = set(bindings) - set(ids)
        raise StoryError(f"Story bindings differ: missing={sorted(missing)} extra={sorted(extra)}")
    if len(stage_order) > 255:
        raise StoryError("Too many stages")
    boss_flags = [NO_FLAG] * len(stage_order)
    table = bytearray([len(scenes)])
    seen_flags = set()
    overrides = {}
    music = {}
    for index, scene in enumerate(scenes):
        binding = bindings[scene["id"]]
        if not isinstance(binding, dict) or set(binding) - {"trigger", "stage", "flag", "music"}:
            raise StoryError(f"{scene['id']}: invalid binding")
        kind = TRIGGERS.get(binding.get("trigger"))
        if kind is None:
            raise StoryError(f"{scene['id']}: unknown trigger")
        if kind == KIND_BOOT:
            stage_index = 255
            if "stage" in binding:
                raise StoryError(f"{scene['id']}: boot scene has a stage")
            if scene.get("stage") is not None:
                raise StoryError(f"{scene['id']}: boot scene must not be stage-scoped")
        else:
            stage = binding.get("stage")
            if stage not in stage_order:
                raise StoryError(f"{scene['id']}: unknown stage {stage!r}")
            stage_index = stage_order.index(stage)
            if scene.get("stage") not in (None, stage):
                # The authored catalogue predates the final boss placement; the
                # story binding is authoritative and the difference is exported.
                overrides[scene["id"]] = {"catalog": scene.get("stage"), "runtime": stage}
        flag = binding.get("flag")
        mask = NO_FLAG
        if flag is not None:
            if flag not in flag_bits:
                raise StoryError(f"{scene['id']}: unknown story flag {flag!r}")
            mask = flag_bits[flag]
            if kind != KIND_BOSS:
                raise StoryError(f"{scene['id']}: only boss scenes set flags")
            if kind == KIND_BOOT:
                raise StoryError(f"{scene['id']}: boot scenes cannot set flags")
            if boss_flags[stage_index] != NO_FLAG:
                raise StoryError(f"{scene['id']}: two boss flags for stage {stage_index}")
            boss_flags[stage_index] = mask
        cue_name = binding.get("music")
        cue = 0
        if cue_name is not None:
            if cue_name != SCENE_MUSIC_BINDINGS.get(scene["id"]) or cue_name not in SCENE_MUSIC:
                raise StoryError(f"{scene['id']}: unsupported scene music {cue_name!r}")
            if kind != (KIND_BOOT if cue_name == "opening" else KIND_BOSS):
                raise StoryError(f"{scene['id']}: incorrect trigger for scene music")
            cue = SCENE_MUSIC[cue_name]
            music[scene["id"]] = cue
        table.extend((kind, stage_index, index, cue, 0, 0, 0, 0))
        seen_flags.update(scene.get("requires", []))
    # Reachability: every required flag is either a boss flag or set by an earlier scene.
    producible = {flag for mask in boss_flags if mask != NO_FLAG for flag in flag_bits if flag_bits[flag] == mask}
    for index, scene in enumerate(scenes):
        required = set(scene.get("requires", []))
        missing = required - producible
        if missing:
            raise StoryError(f"{scene['id']}: unreachable requirements {sorted(missing)}")
        producible.update(scene.get("sets", []))
    if "zipper_free" in flag_bits:
        rescue = next((scene for scene in scenes if "zipper_free" in scene.get("sets", [])), None)
        if rescue is None:
            raise StoryError("Zipper is never freed")
    return bytes(table) + bytes(boss_flags), {
        "scenes": len(scenes), "bossFlags": {str(i): mask for i, mask in enumerate(boss_flags)
                                             if mask != NO_FLAG},
        "flags": sorted(producible), "stageOverrides": overrides, "sceneMusic": music,
    }


def self_test():
    order = ["1-1", "2-2", "3-2", "6-2"]
    catalog = {"scenes": [
        {"id": "intro", "stage": None, "lines": [["A", "B"]]},
        {"id": "one", "stage": "1-1", "lines": [["A", "B"]]},
        {"id": "exit1", "stage": "1-1", "lines": [["A", "B"]]},
        {"id": "mole", "stage": "2-1", "lines": [["A", "B"]]},
        {"id": "rescue", "stage": "3-2", "requires": ["mepps"], "sets": ["zipper_free"]},
        {"id": "finale", "stage": "6-2", "requires": ["fatcat", "zipper_free"]},
    ]}
    story = {"schema": 1, "scenes": {
        "intro": {"trigger": "boot", "music": "opening"},
        "one": {"trigger": "stage", "stage": "1-1"},
        "exit1": {"trigger": "exit", "stage": "1-1"},
        "mole": {"trigger": "boss", "stage": "2-2"},
        "rescue": {"trigger": "boss", "stage": "3-2", "flag": "mepps"},
        "finale": {"trigger": "boss", "stage": "6-2", "flag": "fatcat", "music": "ending"},
    }}
    bits = {"mepps": 1, "fatcat": 2, "zipper_free": 4}
    table, manifest = build(catalog, story, order, bits)
    assert table[0] == 6 and len(table) == 1 + 6 * 8 + len(order)
    assert manifest["bossFlags"] == {"2": 1, "3": 2}
    assert manifest["sceneMusic"] == {"intro": 0x0f, "finale": 0x18}
    assert table[4] == 0x0f and table[1 + 5*8 + 3] == 0x18
    assert table[1 + 8 + 3] == 0
    for broken in (
        dict(story, scenes={**story["scenes"], "one": {"trigger": "boot"}}),
        dict(story, scenes={**story["scenes"], "one": {"trigger": "stage", "stage": "1-1", "music": "ending"}}),
        dict(story, scenes={**story["scenes"],
                            "finale": {"trigger": "boss", "stage": "3-2", "flag": "fatcat"}}),
        dict(story, scenes={**story["scenes"], "rescue": {"trigger": "boss", "stage": "3-2"}}),
    ):
        try:
            build(catalog, broken, order, bits)
        except StoryError:
            pass
        else:
            raise AssertionError("Invalid story accepted")
    print("PASS: story triggers, boss flags, reachability and scene coverage")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["self-test"])
    args = parser.parse_args()
    if args.command == "self-test":
        self_test()


if __name__ == "__main__":
    main()
