#!/usr/bin/env python3
"""Regression check for native first-boss damage in the PAL ROM.

This harness only supplies controller buttons and reads exposed CPU RAM.  It
does not write RAM, alter actor health, or change the level step.  The save
state is captured immediately before the arena experiment so the test is
repeatable without replaying the preceding rooms.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from nes_core_smoke import run
from restaurant_layout import TABLE, word


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rom", required=True, type=Path)
    ap.add_argument("--core", required=True, type=Path)
    ap.add_argument("--slot", type=int, default=37)
    ap.add_argument("--capture-frame", type=int, default=2040)
    ap.add_argument("--frames", type=int, default=1200)
    args = ap.parse_args()

    source = args.rom.read_bytes()
    image = bytearray(source)
    image[TABLE : TABLE + 2] = word(source, TABLE + 2 * args.slot).to_bytes(2, "little")
    captured: dict[str, bytes] = {}

    # Ordinary input used to reach the selected stock arena.  This is only
    # used for state capture; no RAM is touched by the harness.
    def boot_input(frame: int) -> set[int]:
        if 120 <= frame <= 640 and frame % 90 < 12:
            return {3}  # Select
        if frame >= 730:
            return {7, 8} if frame % 80 < 38 else {7}  # right + jump
        return set()

    def save_state(frame: int, blob: bytes) -> None:
        if frame == args.capture_frame:
            captured["state"] = bytes(blob)

    run(args.core, bytes(image), args.capture_frame + 1, False,
        input_schedule=boot_input, observe_state=save_state)
    if "state" not in captured:
        raise SystemExit("arena save-state capture missed")

    def policy(frame: int, ram: bytes) -> set[int]:
        px, py = ram[0xC0], ram[0xC2]
        boss = None
        obj = None
        for slot in range(2, 12):
            actor_type = ram[0x02F0 + slot]
            ax, ay = ram[0x0314 + slot], ram[0x02FC + slot]
            if actor_type == 0x06 and boss is None:
                boss = (ax, ay)
            # 0x49 is the landed, throwable stock object.  0x43 is the
            # airborne child and must not be chased as if it were pickupable.
            elif actor_type == 0x49 and obj is None:
                obj = (ax, ay)

        # Pick up and throw a landed stock object.  When no object is present,
        # stay just outside the boss contact hitbox and pulse B in its native
        # vulnerable window.  The jump is an ordinary button press, not a
        # state change.
        target = obj or boss
        buttons: set[int] = set()
        if target is not None:
            ax, ay = target
            stop = 12 if obj is not None else 50
            if px < ax - stop:
                buttons.add(7)
            elif px > ax + stop:
                buttons.add(6)
            if obj is not None and abs(px - ax) < 18 and abs(py - ay) < 35:
                if frame % 10 < 3:
                    buttons.add(0)  # B, edge-pulsed pickup/throw
            elif boss is not None and abs(px - ax) < 72 and abs(py - ay) < 72:
                if frame % 10 < 3:
                    buttons.add(0)
        elif frame > 230 and px > 180:
            buttons.add(6)
        return buttons

    events: list[dict[str, int]] = []
    previous_health: int | None = None

    def observe(frame: int, ram: bytes) -> None:
        nonlocal previous_health
        actor3_type = ram[0x02F3]
        health = ram[0x03D7] if actor3_type == 0x06 else None
        if health is not None and previous_health is not None and health < previous_health:
            events.append({
                "frame": frame,
                "health_before": previous_health,
                "health_after": health,
                "player_hp": ram[0x00A7],
                "step": ram[0x0073],
                "actor3_type": actor3_type,
                "actor3_flags": ram[0x0347],
                "actor4_type": ram[0x02F4],
            })
        previous_health = health if health is not None else previous_health

    run(args.core, bytes(image), args.frames, False,
        initial_state=captured["state"], adaptive_schedule=policy,
        observe_ram=observe)
    result = {
        "rom_sha256": hashlib.sha256(source).hexdigest(),
        "slot": args.slot,
        "capture_frame": args.capture_frame,
        "frames": args.frames,
        "native_boss_hit_events": events,
        "host_ram_writes": 0,
        "step_advanced": any(event["step"] != 0 for event in events),
        "note": "Harness supplies controller input and reads RAM only; it never writes RAM or forces a level step.",
    }
    print(json.dumps(result, indent=2))
    if not events:
        raise SystemExit("no native boss-health decrement observed")


if __name__ == "__main__":
    main()

