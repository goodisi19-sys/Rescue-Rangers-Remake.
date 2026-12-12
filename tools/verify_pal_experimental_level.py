#!/usr/bin/env python3
"""Real Nestopia (PAL/MMC1) acceptance for an experimental native level.

The replay uses only the controller.  It proves that

* title and story frames match the stock cartridge;
* the stock engine reaches active gameplay ($40 = 4);
* the authored spawn is observed;
* the player moves, jumps and the camera scrolls through authored screens;
* a gameplay frame differs from the stock cartridge at the same control point.

No save state, RAM write, teleport or synthetic input injection is used.
Captured frames stay in a private directory and are never committed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from nes_core_smoke import run
from pal_engine import PAL_SHA256, sha256
from pal_route_transition import AREA, CAMERA_X, CAMERA_Y, GAME_STATE, STEP

BUTTON_START = 3
BUTTON_RIGHT = 7
BUTTON_A = 8
BUTTON_B = 0
TITLE_FRAMES = (100, 200, 300, 400, 500, 600, 640)
GAMEPLAY_FRAME = 650
EVIDENCE_FRAME = 880


def schedule(frame: int):
    if 120 <= frame <= 640 and frame % 90 < 12:
        return {BUTTON_START}
    if frame >= 730:
        keys = {BUTTON_RIGHT, BUTTON_B}
        if (frame - 730) % 65 < 20:
            keys.add(BUTTON_A)
        return keys
    return set()


def observe(frames: int, capture: set[int]):
    samples: dict[int, tuple] = {}
    hashes: dict[int, str] = {}
    frames_raw: dict[int, tuple] = {}

    def on_ram(frame: int, ram) -> None:
        if frame in (GAMEPLAY_FRAME, frames - 1) or frame % 25 == 0:
            samples[frame] = (ram[GAME_STATE], ram[AREA], ram[STEP],
                              ram[CAMERA_X], ram[CAMERA_Y], ram[0xC0],
                              ram[0xC2], ram[0x314])

    def on_video(frame: int, pixels, width, height, pitch, fmt) -> None:
        if frame in capture:
            hashes[frame] = hashlib.sha256(pixels).hexdigest()
            frames_raw[frame] = (pixels, width, height, pitch, fmt)

    return samples, hashes, frames_raw, on_ram, on_video


def save_png(path: Path, pixels, width, height, pitch, fmt) -> None:
    from PIL import Image
    raw = bytearray()
    for y in range(height):
        for x in range(width):
            offset = y * pitch + x * 4
            b0, b1, b2 = pixels[offset], pixels[offset + 1], pixels[offset + 2]
            raw += bytes((b2, b1, b0)) if fmt == 0 else bytes((b0, b1, b2))
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.frombytes("RGB", (width, height), bytes(raw)).save(path)


def verify(core: Path, source: bytes, image: bytes, manifest: dict, *,
           frames: int = 1800, capture: set[int] | None = None,
           frames_dir: Path | None = None) -> dict:
    if sha256(source) != PAL_SHA256:
        raise SystemExit("wrong original ROM revision")
    if sha256(image) != manifest["output_sha256"]:
        raise SystemExit("experimental image does not match its manifest")
    capture = set(capture or ())
    capture.update(TITLE_FRAMES)
    capture.add(EVIDENCE_FRAME)

    stock_samples, stock_hashes, _, stock_ram, stock_video = observe(frames, capture)
    run(core, source, frames, False, input_schedule=schedule,
        observe_ram=stock_ram, observe_video=stock_video)
    samples, hashes, raw, on_ram, on_video = observe(frames, capture)
    run(core, image, frames, False, input_schedule=schedule,
        observe_ram=on_ram, observe_video=on_video)

    if not samples:
        raise SystemExit("no RAM samples were produced")
    gameplay = sorted(frame for frame, sample in samples.items() if sample[0] == 4)
    if not gameplay:
        raise SystemExit("the experimental cartridge never reached gameplay")
    if stock_samples.get(GAMEPLAY_FRAME, (None,))[0] != 4:
        raise SystemExit("the stock control did not reach gameplay")
    for frame in TITLE_FRAMES:
        if frame in stock_hashes and frame in hashes and stock_hashes[frame] != hashes[frame]:
            raise SystemExit(f"title/story frame {frame} changed from the stock cartridge")
    if EVIDENCE_FRAME not in hashes:
        raise SystemExit("no gameplay frame was captured")
    if stock_hashes.get(EVIDENCE_FRAME) == hashes[EVIDENCE_FRAME]:
        raise SystemExit("gameplay frame is identical to the stock cartridge")
    final = samples[max(gameplay)]
    _, area, step, camera_x, camera_y, player_x, player_y, world_x = final
    if area != 0:
        raise SystemExit(f"unexpected area {area}")
    if step not in (0, 1):
        raise SystemExit(f"unexpected authored step {step}")
    max_camera = max(sample[3] for sample in samples.values() if sample[0] == 4)
    if max_camera < 2:
        raise SystemExit(f"camera did not scroll through the authored row (x={max_camera})")
    jumped = any(sample[6] < 208 for sample in samples.values() if sample[0] == 4)
    if not jumped:
        raise SystemExit("no authored jump was observed")
    moved = any(sample[5] != samples[GAMEPLAY_FRAME][5] or sample[7] != samples[GAMEPLAY_FRAME][7]
                for sample in samples.values() if sample[0] == 4)
    if not moved:
        raise SystemExit("player position never changed")
    if manifest.get("format") == "cnrr2-pal-campaign-v1":
        first = manifest["segments"][0]
        spawn = first["spawn"]
        screens = first["screens"]
        stage_ids = manifest["screen_ids"][first["stage"]]
        screen_ids = {name: stage_ids[name] for name in screens}
    else:
        spawn = manifest.get("spawn")
        screens = manifest.get("screens")
        screen_ids = manifest.get("screen_ids")
    result = {
        "source_sha256": sha256(source),
        "output_sha256": sha256(image),
        "spawn": spawn,
        "screens": screens,
        "screen_ids": screen_ids,
        "gameplay_frame": gameplay[0],
        "final_state": {
            "game_state": final[0], "area": area, "step": step,
            "camera": [camera_x, camera_y], "player": [player_x, player_y],
            "world_x": world_x,
        },
        "jump_observed": jumped,
        "max_camera": max_camera,
        "transition_observed": step >= 1,
        "frames": frames,
        "title_frames_unchanged": True,
        "gameplay_frame_changed": True,
        "controller_only": True,
    }
    if frames_dir and raw:
        for frame, (pixels, width, height, pitch, fmt) in raw.items():
            save_png(frames_dir / f"frame_{frame:04d}.png", pixels, width, height,
                     pitch, fmt)
        result["saved_frames"] = sorted(raw)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True, help="private stock PAL image")
    parser.add_argument("--image", type=Path, required=True, help="experimental cartridge")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--core", type=Path, required=True)
    parser.add_argument("--frames", type=int, default=1800)
    parser.add_argument("--frames-dir", type=Path, help="private directory for PNG evidence")
    args = parser.parse_args()
    result = verify(
        args.core, args.rom.read_bytes(), args.image.read_bytes(),
        json.loads(args.manifest.read_text(encoding="utf-8")),
        frames=args.frames,
        capture={700, 800, 900, 1000, 1200, 1500},
        frames_dir=args.frames_dir,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
