#!/usr/bin/env python3
"""Exercise the native PAL platform adapter with ordinary controller input."""
import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from build_engine import build
from expand_prg import BANK, HEADER
from nes_core_smoke import run
from pal_campaign_geometry_image import build_private_image, verify_intro_frames

ROOT = Path(__file__).resolve().parents[1]


def verify(core, source):
    maps = [json.loads(p.read_bytes()) for p in (ROOT / "design/blueprints").glob("*.json")]
    actor_path = ROOT / "design/actors/campaign_actors.json"

    def image(axis, omit_platform=False, only=None):
        actors = json.loads(actor_path.read_bytes())
        platform = actors["stages"]["1-1"][0]
        if platform["behavior"] != "moving_platform":
            raise ValueError("Expected the published Bakery moving platform")
        platform["params"][0] = axis
        if omit_platform:
            actors["stages"]["1-1"].pop(0)
        if only is not None:
            actors["stages"]["1-1"] = [
                actor for actor in actors["stages"]["1-1"] if actor["behavior"] == only
            ]
        if only == "background_palette":
            actors["stages"]["1-1"] = [{"type": "mechanism", "behavior": only,
                                       "row": 0, "cell": [2, 4], "params": [15, 0x16, 0x27]}]
        return build_private_image(source, maps, diagnostic_pits=True, actors=actors, tick_hook=True)

    def replay(cart):
        samples = []
        def controller(frame):
            if 120 <= frame <= 640 and frame % 90 < 12:
                return {3}
            if 750 <= frame < 783:
                return {7, 8}
            if 950 <= frame < 975:
                return {8}
            return ()

        captures = run(core, cart, 1000, False, input_schedule=controller, capture_frames={815, 840},
                       observe_ram=lambda _, r: samples.append(tuple(r[a] for a in (0x40, 0xC0, 0xC2))))
        return samples, captures

    vertical, manifest = image(1)
    horizontal, _ = image(0)
    no_platform, _ = image(1, omit_platform=True)
    engine = build({"total": manifest["configured_segments"], "stages": list(range(len(maps)))},
                   ROOT, fixed_name="fixed_actors.s")
    allocator = engine["bank"].symbols["native_find_oam_group"]
    offset = HEADER + 13 * BANK + allocator - 0x8000
    if vertical[offset:offset + 2] != b"\xa2\x00":
        raise RuntimeError("The PAL OAM allocator entry changed")
    exhausted = bytearray(vertical)
    exhausted[offset:offset + 2] = b"\x18\x60"  # CLC/RTS: no sprite group available.

    intro = verify_intro_frames(core, source, vertical)
    horiz, _ = replay(horizontal)
    vert, visible = replay(vertical)
    without, _ = replay(no_platform)
    no_oam, hidden = replay(bytes(exhausted))
    if vert != no_oam or visible == hidden:
        raise RuntimeError("The PAL platform trajectory depends on successful OAM allocation")
    horizontal_x = [x for _, x, y in horiz[805:940] if y == 192]
    y_samples = [y for _, _, y in vert[805:940]]
    if (len(horizontal_x) != 135 or max(horizontal_x) - min(horizontal_x) < 6
            or max(y_samples) - min(y_samples) < 6 or max(y_samples) > 200
            or any(y != 208 for _, _, y in without[805:940])
            or min(y for _, _, y in vert[950:980]) >= 168):
        raise RuntimeError("Expected PAL landing, two-axis carry, no-platform control, and jump-off")
    conveyor, _ = image(0, only="conveyor")
    steam, _ = image(0, only="steam_valve")
    without_actors, _ = image(0, only="")
    effects = verify_effects(core, conveyor, steam, without_actors)
    palette, _ = image(0, only="background_palette")
    verify_background_palette(core, palette, without_actors)
    return {"horizontal_pixels": [min(horizontal_x), max(horizontal_x)],
            "vertical_pixels": [min(y_samples), max(y_samples)],
            "matched_intro_frames": intro, "oam_failure_trajectory_equal": True,
            "jump_off_verified": True, "stock_vblank_palette_verified": True, **effects}


def verify_effects(core, conveyor, steam, control):
    def replay(cart, release, frames):
        states = []

        def controller(frame):
            if 120 <= frame <= 640 and frame % 90 < 12:
                return {3}
            return {7} if 750 <= frame < release else ()

        run(core, cart, frames, False, input_schedule=controller, observe_ram=lambda _, r:
            states.append((r[0xC0], r[0xC2], r[0x03D4])))
        return states

    conveyor_states = replay(conveyor, 786, 850)
    conveyor_control = replay(control, 786, 850)
    if conveyor_states[-1][0] <= conveyor_states[786][0] or conveyor_control[-1][0] != conveyor_control[786][0]:
        raise RuntimeError("The PAL conveyor did not move the idle player")
    steam_states = replay(steam, 797, 1200)
    steam_control = replay(control, 797, 1200)
    hits = [frame for frame in range(750, 1200) if steam_states[frame][2] < steam_states[frame - 1][2]]
    if (len(hits) != 3 or any(right - left < 90 for left, right in zip(hits, hits[1:]))
            or steam_states[hits[-1]][2] != 0 or steam_states[-1] != (24, 208, 3)
            or any(hp != 3 for _, _, hp in steam_control[750:])):
        raise RuntimeError("Expected native HP loss, cooldown, death and respawn from PAL steam")
    return {"conveyor_idle_x": [conveyor_states[786][0], conveyor_states[-1][0]],
            "steam_hit_frames": hits, "steam_native_respawn_verified": True}


def verify_background_palette(core, image, control):
    def replay(cart):
        colors = []
        frames = run(core, cart, 785, False,
                     input_schedule=lambda f: {3} if 120 <= f <= 640 and f % 90 < 12 else (),
                     observe_ram=lambda f, r: colors.append(r[0x59D]) if f >= 720 else None,
                     capture_frames={740, 756})
        return frames, colors

    frames, colors = replay(image)
    original, control_colors = replay(control)
    if set(colors) != {0x16, 0x27} or colors == control_colors or frames == original:
        raise RuntimeError("The native VBlank palette upload did not render the configured cycle")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("core", type=Path)
    args = parser.parse_args()
    with redirect_stdout(sys.stderr):
        result = verify(args.core, args.rom.read_bytes())
    print(json.dumps(result))


if __name__ == "__main__":
    main()
