#!/usr/bin/env python3
"""Replay controller input and check ordered CPU-RAM milestones on PAL Nestopia.

The observer receives immutable snapshots. No save state or RAM write is used
to advance the supplied cartridge.
"""
import argparse
import json
from pathlib import Path

from nes_core_smoke import run
from rom_patch import digest

BUTTONS = {"B": 0, "SELECT": 2, "START": 3, "UP": 4,
           "DOWN": 5, "LEFT": 6, "RIGHT": 7, "A": 8}


def prepare(scenario):
    frames = scenario["frames"]
    if type(frames) is not int or not 1 <= frames <= 100000:
        raise ValueError("frames must be between 1 and 100000")
    schedule = [frozenset()] * frames
    end = 0
    for segment in scenario["input"]:
        start, stop, buttons = (segment[key] for key in ("start", "stop", "buttons"))
        if type(start) is not int or type(stop) is not int or not end <= start < stop <= frames:
            raise ValueError("Input segments must be ordered, bounded and disjoint")
        if not isinstance(buttons, list) or any(button not in BUTTONS for button in buttons):
            raise ValueError("Unsupported controller button")
        schedule[start:stop] = [frozenset(BUTTONS[button] for button in buttons)] * (stop - start)
        end = stop
    milestones = scenario["milestones"]
    if not isinstance(milestones, list) or not milestones:
        raise ValueError("At least one RAM milestone is required")
    labels = set()
    for milestone in milestones:
        label, start, stop, expected = (milestone[key] for key in ("name", "start", "stop", "ram"))
        if not isinstance(label, str) or not label or label in labels:
            raise ValueError("Milestones require distinct nonempty names")
        if type(start) is not int or type(stop) is not int or not 0 <= start < stop <= frames:
            raise ValueError(f"{label}: invalid frame interval")
        if not isinstance(expected, dict) or not expected:
            raise ValueError(f"{label}: expected at least one RAM address")
        if any(not 0 <= int(address, 16) < 2048 or type(value) is not int or not 0 <= value <= 255
               for address, value in expected.items()):
            raise ValueError(f"{label}: invalid RAM expectation")
        labels.add(label)
    return schedule, milestones


def verify(core, rom, scenario):
    if digest(rom) != scenario["rom_sha256"]:
        raise ValueError("Replay does not match this cartridge")
    schedule, milestones = prepare(scenario)
    hits = []

    def observe(frame, ram):
        if len(hits) == len(milestones):
            return
        milestone = milestones[len(hits)]
        if milestone["start"] <= frame < milestone["stop"] and all(
            ram[int(address, 16)] == expected for address, expected in milestone["ram"].items()
        ):
            hits.append({"name": milestone["name"], "frame": frame})

    run(core, rom, len(schedule), False, input_schedule=schedule.__getitem__, observe_ram=observe)
    if len(hits) != len(milestones):
        raise RuntimeError(f"Reached {hits}; missing milestone: {milestones[len(hits)]['name']}")
    return hits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core", type=Path)
    parser.add_argument("rom", type=Path)
    parser.add_argument("scenario", type=Path)
    args = parser.parse_args()
    try:
        milestones = verify(args.core, args.rom.read_bytes(),
                            json.loads(args.scenario.read_text(encoding="utf-8")))
    except (OSError, KeyError, TypeError, ValueError, RuntimeError) as error:
        parser.exit(1, str(error) + "\n")
    print(json.dumps(milestones, ensure_ascii=False))


if __name__ == "__main__":
    main()
