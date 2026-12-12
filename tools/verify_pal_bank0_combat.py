"""Bank0 stock enemy impact controls on the original PAL restaurant fixture."""
import argparse
from pathlib import Path
import verify_pal_enemy_impact_audio as impact

def verify(core, rom):
    original = impact.fixture
    results = {}
    try:
        for native_id, frame in ((0x25,828),(0x27,821)):
            def fixture(source, enemy):
                image = bytearray(original(source, enemy))
                if enemy:
                    image[0xff40] = native_id
                return bytes(image)
            impact.fixture = fixture
            held, _ = impact.replay(core, rom, True, False)
            hit, _ = impact.replay(core, rom, True, True)
            assert not impact.impact_frames(held)
            assert impact.impact_frames(hit) == [frame]
            assert held[850][0x3cc] == 1 and hit[850][0x3cc] == 0
            assert held[899][0xa7] == hit[899][0xa7] == 3
            results[hex(native_id)] = frame
    finally:
        impact.fixture = original
    return results

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rom", type=Path, required=True)
    p.add_argument("--core", type=Path, required=True)
    a = p.parse_args()
    print(verify(a.core, a.rom.read_bytes()))
