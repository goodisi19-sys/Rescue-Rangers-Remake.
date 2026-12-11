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
from verify_bakery_route_v2 import NEW as BAKERY_ROUTE, route_controller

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
        if only == "two_platforms":
            actors["stages"]["1-1"] = [
                dict(platform, cell=[4, 12]),
                dict(platform, cell=[6, 11]),
            ]
        if only == "background_palette":
            actors["stages"]["1-1"] = [{"type": "mechanism", "behavior": only,
                                       "row": 0, "cell": [2, 4], "params": [15, 0x16, 0x27]}]
        return build_private_image(source, maps, diagnostic_pits=True, actors=actors, tick_hook=True)

    def replay(cart, walk_off=False):
        samples = []
        def controller(frame):
            if 120 <= frame <= 640 and frame % 90 < 12:
                return {3}
            if 750 <= frame < 783:
                return {7, 8}
            if walk_off and 900 <= frame < 917:
                return {7}
            if not walk_off and 950 <= frame < 975:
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
    if vertical[offset:offset + 3] != b"\xae\x7f\x60":
        raise RuntimeError("The PAL OAM allocator entry changed")
    exhausted = bytearray(vertical)
    exhausted[offset:offset + 2] = b"\x18\x60"  # CLC/RTS: no sprite group available.

    intro = verify_intro_frames(core, source, vertical)
    horiz, _ = replay(horizontal)
    vert, visible = replay(vertical)
    without, _ = replay(no_platform)
    no_oam, hidden = replay(bytes(exhausted))
    walked, _ = replay(vertical, walk_off=True)
    if walked[940][2] != 208 or walked[940][1] <= walked[900][1]:
        raise RuntimeError("The PAL player did not walk off the platform and land on the floor")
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
    player_two = verify_second_player(core, vertical, conveyor, steam)
    two_platforms, _ = image(1, only="two_platforms")
    verify_two_platforms(core, two_platforms)
    connected = verify_connected_bakery(core, source, maps, json.loads(actor_path.read_bytes()))
    return {"horizontal_pixels": [min(horizontal_x), max(horizontal_x)],
            "vertical_pixels": [min(y_samples), max(y_samples)],
            "matched_intro_frames": intro, "oam_failure_trajectory_equal": True,
            "jump_off_verified": True, "walk_off_verified": True, "stock_vblank_palette_verified": True, "simultaneous_platforms_verified": True, **effects, **player_two, **connected}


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


def verify_second_player(core, image, conveyor, steam):
    samples = []

    def first_controller(frame):
        if frame == 405:
            return {5}  # Select 2 players in the stock title menu.
        return {3} if 120 <= frame <= 550 and frame % 90 < 12 else ()

    def second_controller(frame):
        if 750 <= frame < 771:
            return {7, 8}
        return {8} if 950 <= frame < 975 else ()

    run(core, image, 1000, False, input_schedule=first_controller,
        second_input_schedule=second_controller, observe_ram=lambda _, r:
        samples.append((r[0xC0], r[0xC1], r[0xC3], r[0x03D5])))
    carried = [y for _, _, y, _ in samples[805:940]]
    if (samples[745] != (24, 48, 208, 3) or samples[805][1] <= 48
            or max(carried) - min(carried) < 6 or max(carried) > 200
            or min(y for _, _, y, _ in samples[950:980]) >= 168
            or any(x != 24 for x, _, _, _ in samples[805:980])):
        raise RuntimeError(f"Second-controller platform replay failed: {samples[745:980:30]}")
    def effects(cart, release, frames):
        history = []
        run(core, cart, frames, False, input_schedule=first_controller,
            second_input_schedule=lambda f: {7} if 750 <= f < release else (),
            observe_ram=lambda _, r: history.append((r[0xC0], r[0xC1], r[0x03D4], r[0x03D5])))
        return history

    belt = effects(conveyor, 774, 850)
    hazard = effects(steam, 785, 1200)
    if belt[-1][1] <= belt[774][1] or any(hp1 != 3 for _, _, hp1, _ in hazard[750:]):
        raise RuntimeError("The PAL second-player belt or independent HP guard failed")
    if min(hp2 for _, _, _, hp2 in hazard[750:]) != 0 or hazard[-1][3] != 3:
        raise RuntimeError("Expected the second player to take steam damage and respawn")
    return {"second_player_vertical_pixels": [min(carried), max(carried)],
            "second_player_jump_off_verified": True,
            "second_player_conveyor_idle_x": [belt[774][1], belt[-1][1]],
            "second_player_steam_respawn_verified": True}


def verify_two_platforms(core, image):
    samples = []

    def first_controller(frame):
        if frame == 405:
            return {5}
        if 750 <= frame < 783:
            return {7, 8}
        return {3} if 120 <= frame <= 550 and frame % 90 < 12 else ()

    run(core, image, 940, False, input_schedule=first_controller,
        second_input_schedule=lambda frame: {7, 8} if 750 <= frame < 783 else (),
        observe_ram=lambda _, r: samples.append((r[0xC2], r[0xC3])))
    y1 = [a for a, _ in samples[805:940]]
    y2 = [b for _, b in samples[805:940]]
    if not (min(y1) >= 181 and max(y1) <= 197 and max(y1) - min(y1) >= 6
            and min(y2) >= 165 and max(y2) <= 181 and max(y2) - min(y2) >= 6):
        raise RuntimeError(f"PAL players did not ride different platforms: {min(y1), max(y1), min(y2), max(y2)}")


def verify_connected_bakery(core, source, maps, actors):
    bakery = json.loads(BAKERY_ROUTE.read_bytes())
    blueprints = [bakery if bp["stage"] == "1-1" else bp for bp in maps]
    cart, manifest = build_private_image(
        source, blueprints, diagnostic_pits=True, actors=actors, tick_hook=True,
    )
    tail = next(slot for slot, config in manifest["segments"].items()
                if config["row"] == "1-1/layout/1")
    cellar = next(slot for slot, config in manifest["segments"].items()
                  if config["row"] == "1-2/layout/0")
    history = []
    first_controller = route_controller(bakery, history, objects=False)

    def controller(frame):
        if not history or history[-1][0x73] == 0:
            return first_controller(frame)
        if history[-1][0x73] == tail:
            return {7, 8} if history[-1][0xC0] < 145 and frame % 52 < 27 else {7}
        return ()

    run(core, cart, 2100, False, input_schedule=controller,
        observe_ram=lambda _, r: history.append(r))
    row = manifest["segments"][0]["start"][1]
    visited = {}
    cellar_frame = None
    tail_frame = None
    for frame, r in enumerate(history):
        if frame < 686 or r[0x40] != 4 or r[0x72] != 0:
            continue
        step, camera, camera_y, x, y = (r[a] for a in (0x73, 0x13, 0x19, 0xC0, 0xC2))
        if step == 0 and camera_y == row:
            visited.setdefault(camera, frame)
        if tail_frame is None and step == tail and (camera, camera_y, x, y) == manifest["segments"][tail]["start"]:
            tail_frame = frame
        if cellar_frame is None and step == cellar and (camera, camera_y, x, y) == manifest["segments"][cellar]["start"]:
            cellar_frame = frame
    if list(visited) != list(range(8)) or tail_frame is None or cellar_frame is None:
        raise RuntimeError(f"Connected native Bakery route failed: {visited}, {tail_frame=}, {cellar_frame=}")
    return {"mechanics_route_bakery_camera_entries": visited, "mechanics_route_s09": tail_frame,
            "mechanics_route_cellar": cellar_frame}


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
