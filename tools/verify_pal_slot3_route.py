#!/usr/bin/env python3
"""Read-only slot-3 stock route probe; does not establish Monty healing."""
import argparse
from pathlib import Path
from restaurant_layout import TABLE
from verify_pal_bonus_ui_audio import trace, title
from rom_patch import validate_rom

def verify(core, source):
    validate_rom(source)
    image = bytearray(source)
    image[TABLE:TABLE+2] = source[TABLE+6:TABLE+8]
    results = {}
    for name, keys in (("idle", set()), ("right", {7}), ("left", {6})):
        rows, pcm = trace(core, bytes(image), 1200,
                          lambda f: title(f) if f < 730 else keys)
        assert all(r[0x40] == 4 and r[0xb6] == 3 for r in rows[700:])
        assert all(r[0xa7] == 3 for r in rows[700:])
        edges = [i for i in range(700,1200) if rows[i][0x73] != rows[i-1][0x73]]
        assert len(edges) == 1 and rows[-1][0x73] == 1
        assert any(p[1] for p in pcm[700:])
        results[name] = (edges[0], rows[-1][0x314])
    return results

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rom", type=Path, required=True)
    p.add_argument("--core", type=Path, required=True)
    a = p.parse_args()
    print(verify(a.core, a.rom.read_bytes()))
