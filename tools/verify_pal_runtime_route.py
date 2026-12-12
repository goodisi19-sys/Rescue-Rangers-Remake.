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
    cartridge, manifest = build_private_image(source, blueprints(), diagnostic_pits=True)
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

    capture, paths = _capture_writer(frames_dir) if frames_dir else (None, [])
    run(core, cartridge, 2450, False, input_schedule=controller, observe_ram=observe,
        observe_video=capture)
    route = [item["step"] for item in events]
    if route[:3] != [0, 3, 4]:
        raise RuntimeError(f"Normal controller did not traverse Bakery to Cellar: {events}")
    return {"scope": "real PAL Nestopia, normal controller; diagnostic empty hazard cells",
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


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", required=True, type=Path)
    ap.add_argument("--core", required=True, type=Path)
    ap.add_argument("--pilot-native-streams", action="store_true")
    ap.add_argument("--frames-dir", type=Path, help="Private real PAL screenshots; never commit")
    a = ap.parse_args()
    try:
        source = a.rom.read_bytes()
        with redirect_stdout(sys.stderr):
            result = verify_route(a.core, source, frames_dir=a.frames_dir)
            if a.pilot_native_streams:
                result["stock_stream_pilot"] = verify_streams(a.core, source)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError, RuntimeError) as error:
        ap.exit(1, str(error) + "\n")


if __name__ == "__main__":
    main()
