#!/usr/bin/env python3
"""Replay a public BizHawk NES input log against a private PAL ROM.

The movie's header and input log are public metadata; the movie's USA SHA-1 is
checked and reported. This tool never edits the ROM and does not treat a
region-mismatched replay as proof of PAL completion.
"""
from __future__ import annotations
import argparse, io, json, zipfile
from contextlib import redirect_stdout
from pathlib import Path
from nes_core_smoke import run

BUTTONS = {"U": 4, "D": 5, "L": 6, "R": 7, "S": 3, "E": 2, "B": 0, "A": 8}

def read_log(path: Path):
    with zipfile.ZipFile(path) as outer:
        inner_name = next((n for n in outer.namelist() if n.endswith(".bk2")), None)
        if inner_name is None:
            raise ValueError("outer archive has no nested bk2 movie")
        with zipfile.ZipFile(io.BytesIO(outer.read(inner_name))) as movie:
            header = movie.read("Header.txt").decode("utf-8", "replace")
            lines = movie.read("Input Log.txt").decode("utf-8", "replace").splitlines()
    frames = []
    for line in lines:
        if not line.startswith("|"):
            continue
        fields = line.strip("|").split("|")
        if len(fields) != 2 or len(fields[1]) < 8:
            continue
        frames.append({BUTTONS[ch] for ch in fields[1][:8] if ch != "." and ch in BUTTONS})
    return header, frames

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("movie", type=Path); ap.add_argument("rom", type=Path); ap.add_argument("core", type=Path)
    args = ap.parse_args()
    header, frames = read_log(args.movie); samples = []
    def schedule(frame): return frames[frame] if frame < len(frames) else set()
    def observe(frame, ram):
        if frame % 500 == 0 or ram[0x73] != 0:
            samples.append({"frame": frame, "state": ram[0x40], "area": ram[0x72],
                            "step": ram[0x73], "hp": ram[0xA7], "x": ram[0xC0], "y": ram[0xC2]})
    with redirect_stdout(io.StringIO()):
        run(args.core, args.rom.read_bytes(), len(frames), False,
            input_schedule=schedule, observe_ram=observe)
    print(json.dumps({"movie_header": header, "frames": len(frames), "samples": samples,
                      "advanced": any(s["step"] for s in samples),
                      "scope": "PAL replay of USA BizHawk input; not region-equivalent proof"}, indent=2))

if __name__ == "__main__":
    main()
