#!/usr/bin/env python3
"""Capture actual Nestopia frames in a private directory outside the checkout."""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

from bakery_platform_art import decorate
from nes_core_smoke import run
from verify_bakery_populated_route import upper_controller
from verify_bakery_route_v2 import NEW, ROOT
from verify_bakery_warm_rooms import room_input


def decode_frame(frame):
    width, height, pitch, pixel_format, pixels = frame
    if pixel_format != 1:
        raise RuntimeError("The PAL capture requires Nestopia's XRGB8888 video mode")
    return Image.frombytes("RGB", (width, height), pixels, "raw", "BGRX", pitch, 1)


def capture(core, source, blueprint, output):
    if output.is_relative_to(ROOT):
        raise ValueError("Choose a private directory outside the repository")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    screens = blueprint["screens"]
    sheet = Image.new("RGB", (1024, ((len(screens) + 1) // 2) * 256), (27, 21, 24))
    labels = ImageDraw.Draw(sheet)
    for index, screen in enumerate(screens):
        name = screen["id"]
        for column, collectibles in enumerate((False, True)):
            cartridge, _ = decorate(source, blueprint, (name,), objects=True, collectibles=collectibles)
            frames = run(core, cartridge, 801, False, input_schedule=room_input, capture_frames={800})
            frame = decode_frame(frames[800])
            label = "populated" if collectibles else "no-bonus"
            frame.save(output / f"{name}-{label}.png")
            x, y = 256 * (2 * (index % 2) + column), 256 * (index // 2)
            sheet.paste(frame, (x, y + 16))
            labels.text((x + 4, y + 2), f"{name} · {label}", fill="white")
    sheet.save(output / "bakery-pal-sheet.png")
    cartridge, _ = decorate(source, blueprint, ("S01",), objects=True, collectibles=True)
    capture_frames = range(744, 900, 2)
    replay = run(core, cartridge, 900, False, input_schedule=upper_controller,
                 capture_frames=capture_frames)
    clip = [decode_frame(replay[frame]) for frame in capture_frames]
    clip[0].save(output / "bakery-pal-upper-route.gif", save_all=True,
                 append_images=clip[1:], duration=40, loop=0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("core", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    capture(args.core, args.rom.read_bytes(), json.loads(NEW.read_bytes()), args.out.resolve())


if __name__ == "__main__":
    main()
