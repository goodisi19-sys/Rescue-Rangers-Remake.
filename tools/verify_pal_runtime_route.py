#!/usr/bin/env python3
"""Reproducible real-PAL normal-controller Bakery -> Cellar runtime acceptance.

Uses the user's exact local PAL source. No RAM writes, direct slot selection,
teleports, forced wins, or synthetic NES fixtures are used. Hazards are
explicitly replaced with empty ground (diagnostic mode), so this is not a
completed gameplay/hazard acceptance. The object/prize option validates
stock-record installation but does not claim an active-enemy full clear.
"""

import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys

from pal_bakery_segments import GAP_JUMPS
from pal_campaign_geometry_image import (
    build_private_image, CONFIG_BASE, CONFIG_STRIDE, CONFIG_PER_BANK,
    CONFIG_BANKS, HEADER, BANK, PILOT_STREAM_BEGIN, PILOT_STREAM_END,
)
from pal_route_transition import AREA, CAMERA_X, GAME_STATE, STEP
from nes_core_smoke import run
from rom_patch import validate_rom

ROOT = Path(__file__).resolve().parents[1]


def blueprints():
    return [json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((ROOT / "design/blueprints").glob("*.json"))]


def controller(frame):
    # START is the stock PAL game's normal title/story flow.
    if 120 <= frame <= 640 and frame % 90 < 12:
        return {3}
    # Same normal-controller jump windows as the verified Bakery traversal.
    if 1135 <= frame < 1770:
        return {7, 8} if any(a <= frame < b for a, b in GAP_JUMPS) else {7}
    if 730 <= frame < 1770 and (frame - 730) % 55 < 27:
        return {7, 8}
    return {7} if 730 <= frame < 2300 else ()


def _adaptive_route_controller(blueprints):
    """Use read-only last-frame PAL RAM to schedule ordinary controller jumps.

    This deterministic diagnostic tests the real native route; it is not a
    proof of unreplaced hazard actors or a general-purpose level solver.
    The original engine owns physics, damage and all stage transitions.
    """
    bakery = next(blueprint for blueprint in blueprints if blueprint["stage"] == "1-1")
    main = {screen["id"]: screen for screen in bakery["screens"]}
    names = tuple(f"S{index:02}" for index in range(1, 9))
    if not all(name in main for name in names):
        raise ValueError("Missing authored Bakery screens for diagnostic controller")
    rows = [main[name]["rows"] for name in names]
    last_ram = None
    last_jump = -100
    previous_world_x = None
    stationary = 0

    def terrain(x, y):
        if not (0 <= x < len(rows) * 256 and 0 <= y < 15):
            return "."
        return rows[x // 256][y][(x % 256) // 16]

    def observe(_, ram):
        nonlocal last_ram
        last_ram = ram  # NES CPU RAM: immutable snapshot, no write access.

    def inputs(frame):
        nonlocal last_jump, previous_world_x, stationary
        if 120 <= frame <= 640 and frame % 90 < 12:
            return {3}  # Original title/story START handling.
        if frame < 730 or last_ram is None or last_ram[GAME_STATE] != 4:
            return ()
        if last_ram[AREA] != 0:
            return ()
        # Original PAL camera stores screen + fine-scroll; the player has an
        # independently clamped screen X. This is observation, not injection.
        world_x = last_ram[CAMERA_X] * 256 + last_ram[0x10] + last_ram[0xC0]
        foot_y = last_ram[0xC2]
        stationary = stationary + 1 if world_x == previous_world_x else 0
        previous_world_x = world_x
        row = (foot_y + 1) // 16
        supported = (0 <= row < 15 and abs(foot_y - row * 16) <= 2
                     and any(terrain(world_x + delta, row) in "#="
                             for delta in (-5, 0, 5)))
        upcoming = any(terrain(world_x + delta, row) not in "#="
                       or terrain(world_x + delta, row - 1) == "#"
                       for delta in (12, 34))
        if (frame - last_jump > 31 and supported and
                (upcoming or stationary > 5 or (frame - 730) % 89 < 4)):
            last_jump = frame
        return {7, 8} if frame - last_jump < 28 else {7}

    return inputs, observe


def _capture_writer(folder):
    """Optionally export locally captured real libretro frames, never to GitHub."""
    from PIL import Image

    folder.mkdir(parents=True, exist_ok=True)
    frames = {700, 1400, 1765, 1800, 1912, 1960}
    paths = []
    captured = set()

    def capture(frame, pixels, width, height, pitch, fmt):
        # nes_core_smoke runs a few unscheduled frames for save-state checks.
        # The libretro callback may repeat the last frame label during those
        # steps. Keep the first actual video callback for each requested frame.
        if frame not in frames or frame in captured:
            return
        if fmt == 1:  # RETRO_PIXEL_FORMAT_XRGB8888 (little endian: B,G,R,X)
            image = Image.frombytes("RGB", (width, height), pixels, "raw", "BGRX", pitch, 1)
        elif fmt == 2:  # RETRO_PIXEL_FORMAT_RGB565
            image = Image.frombytes("RGB", (width, height), pixels, "raw", "BGR;16", pitch, 1)
        elif fmt == 0:  # RETRO_PIXEL_FORMAT_0RGB1555
            image = Image.frombytes("RGB", (width, height), pixels, "raw", "BGR;15", pitch, 1)
        else:
            raise RuntimeError(f"Unsupported libretro pixel format {fmt}")
        path = folder / f"pal_runtime_frame_{frame:04d}.png"
        image.save(path)
        captured.add(frame)
        paths.append(str(path))

    return capture, paths


def verify_route(core, source, *, frames_dir=None):
    validate_rom(source)
    authored = blueprints()
    cartridge, manifest = build_private_image(source, authored, diagnostic_pits=True)
    if not manifest["tick_hook"] or manifest["object_and_prize_streams"] != "empty":
        raise RuntimeError("Wrong runtime acceptance configuration")
    events = []
    last = None

    def observe(frame, ram):
        nonlocal last
        state = (ram[GAME_STATE], ram[AREA], ram[STEP])
        if state != last:
            if state[0] == 4 and state[1] == 0:
                events.append({"frame": frame, "step": state[2], "camera": ram[CAMERA_X]})
            last = state

    adaptive_input, read_only_observation = _adaptive_route_controller(authored)
    def record(frame, ram):
        read_only_observation(frame, ram)
        observe(frame, ram)

    capture, paths = _capture_writer(frames_dir) if frames_dir else (None, [])
    run(core, cartridge, 3200, False, input_schedule=adaptive_input, observe_ram=record,
        observe_video=capture)
    route = [item["step"] for item in events]
    if route[:3] != [0, 3, 4]:
        raise RuntimeError(f"Normal controller did not traverse Bakery to Cellar: {events}")
    return {"scope": "real PAL Nestopia, read-only adaptive normal controller; diagnostic empty hazard cells",
            "route": events, "segment_count": manifest["configured_segments"],
            "screens": manifest["allocated_screens"],
            "transition_dispatch": manifest["tick_hook"],
            "no_ram_injection": True, "full_clear": False,
            "local_frame_files": paths}


def verify_streams(core, source):
    validate_rom(source)
    cartridge, manifest = build_private_image(
        source, blueprints(), diagnostic_pits=True, pilot_native_streams=True)
    streams = manifest["object_and_prize_streams"]
    if streams["records"] != {"objects": 6, "prizes": 9}:
        raise RuntimeError(f"Unexpected pilot records {streams['records']}")
    # Guard the full private bank-3 scratch footprint and every pilot config
    # pointer against the manifest; no stock stream is replaced.
    scratch = cartridge[0xFF3E:0xFFF0]
    if len(scratch) != 178 or scratch[0] != 255:
        raise RuntimeError("Scratch sentinel or capacity mismatch")
    for index in (0, 1, 2, 3, 4, 5, 6):
        cfg = manifest["segments"][index]
        if not cfg["row"].startswith(("1-1/", "1-2/")):
            raise RuntimeError("Unexpected pilot segment ordering")
        page, record = divmod(index, CONFIG_PER_BANK)
        start = HEADER + CONFIG_BANKS[page] * BANK + (CONFIG_BASE - 0x8000) + record * CONFIG_STRIDE
        for field in (13, 15):
            value = int.from_bytes(cartridge[start + field:start + field + 2], "little")
            physical = value + 0x4010
            if not PILOT_STREAM_BEGIN <= physical < PILOT_STREAM_END:
                raise RuntimeError(f"Segment {index}: bad stock PAL stream address {physical:#x}")
    state = []

    def observe(frame, ram):
        if frame in (692, 720, 780, 850):
            state.append((frame, ram[GAME_STATE], ram[AREA], ram[STEP]))

    run(core, cartridge, 900, False,
        input_schedule=lambda f: {3} if 120 <= f <= 640 and f % 90 < 12 else (),
        observe_ram=observe)
    if not state or any(item[1:3] != (4, 0) for item in state):
        raise RuntimeError(f"Stock native stream pilot did not remain in gameplay: {state}")
    return {"scope": streams["scope"], "records": streams["records"],
            "scratch_used": streams["used_bytes"], "scratch_capacity": streams["capacity_bytes"],
            "gameplay_checkpoints": state, "full_clear": False}



def verify_active_pilot_route(core, source):
    """Full active stock pilot test; diagnostic empty hazards, no RAM writes."""
    validate_rom(source)
    authored = blueprints()
    cartridge, manifest = build_private_image(source, authored, diagnostic_pits=True,
                                              pilot_native_streams=True)
    inputs, observation = _adaptive_route_controller(authored)
    milestones = []
    hp_changes = []
    first_fall = None
    last_step = None
    last_hp = None
    last_state = None

    def observe(frame, ram):
        nonlocal last_step, last_hp, last_state, first_fall
        observation(frame, ram)
        state = (ram[GAME_STATE], ram[AREA], ram[STEP])
        if state[0] == 4 and state[1] == 0:
            if state[2] != last_step:
                milestones.append({"frame": frame, "step": state[2],
                                   "camera": ram[CAMERA_X]})
                last_step = state[2]
            hp = ram[0xA7]
            if last_hp is not None and hp < last_hp:
                hp_changes.append({"frame": frame, "from": last_hp, "to": hp,
                                   "step": state[2], "camera": ram[CAMERA_X],
                                   "fine_scroll": ram[0x10], "player_x": ram[0xC0],
                                   "foot_y": ram[0xC2]})
            last_hp = hp
            if (first_fall is None and state[2] == 0 and ram[CAMERA_X] == 6
                    and ram[0xC2] >= 232):
                first_fall = {"frame": frame, "camera": ram[CAMERA_X],
                              "fine_scroll": ram[0x10], "foot_y": ram[0xC2]}
        last_state = state

    run(core, cartridge, 3200, False, input_schedule=inputs, observe_ram=observe)
    route = [item["step"] for item in milestones]
    status = {"route": milestones, "hp_loss": hp_changes,
              "first_fall_at_S07": first_fall, "final_state": last_state,
              "stock_records": manifest["object_and_prize_streams"]["records"],
              "hazards": "diagnostic empty pits, not native damage",
              "no_ram_writes": True, "full_clear": False}
    if route[:3] != [0, 3, 4]:
        raise RuntimeError(f"Active pilot route blocked; no enemies removed: {status}")
    status["full_clear"] = True
    return status



def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", required=True, type=Path)
    ap.add_argument("--core", required=True, type=Path)
    ap.add_argument("--pilot-native-streams", action="store_true")
    ap.add_argument("--active-route", action="store_true", help="3200f active-stock pilot acceptance; fails closed")
    ap.add_argument("--frames-dir", type=Path, help="Private real PAL screenshots; never commit")
    a = ap.parse_args()
    try:
        source = a.rom.read_bytes()
        with redirect_stdout(sys.stderr):
            result = verify_active_pilot_route(a.core, source) if a.active_route else verify_route(a.core, source, frames_dir=a.frames_dir)
            if a.pilot_native_streams and not a.active_route:
                result["stock_stream_pilot"] = verify_streams(a.core, source)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, RuntimeError) as error:
        ap.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
