"""Exercise the Java-generated, original preview cartridge in pinned Nestopia.

Usage: python3 android-nes/preview_core_check.py CORE JAVA_GENERATED_FIXTURE
Run test.sh FIXTURE first. Never pass a commercial cartridge here.
"""
from pathlib import Path
import hashlib
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from nes_core_smoke import run

core, fixture = map(Path, sys.argv[1:])
rom = fixture.read_bytes()
assert len(rom) == 262160 and rom[:8] == b"NES\x1a\x08\x10\x10\x08"
frames, pcm, images = {}, [], {}

def controls(frame):
    return {8} if 100 <= frame < 160 else set()

def observe_ram(frame, ram):
    if frame in (120, 200):
        frames[frame] = ram[0]

def observe_audio(frame, data):
    assert len(data) % 4 == 0
    pcm.append(any(data))

def observe_video(frame, data, width, height, pitch, fmt):
    if frame in (120, 200):
        images[frame] = hashlib.sha256(data).hexdigest()

run(core, rom, 300, True, input_schedule=controls, observe_ram=observe_ram,
    observe_audio=observe_audio, observe_video=observe_video)
assert frames == {120: 1, 200: 0}, frames
assert images[120] != images[200], "A must visibly change the test pattern"
assert sum(pcm) > 250, "Expected nonzero pulse test tone"
print("PASS: preview controller->CPU->video, nonzero PCM, PAL and save/restore; ROM SHA256", hashlib.sha256(rom).hexdigest())
