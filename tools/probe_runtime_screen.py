#!/usr/bin/env python3
"""Exercise a guarded screen-6 bank read during the local PAL gameplay replay.

Diagnostic only. This never writes the ROM and rejects pixel differences
at the replay checkpoints. A failure is evidence against using this hook
as a release patch.
"""
import argparse
from pathlib import Path

from expand_prg import BANK, HEADER, expand
from nes_core_smoke import run
from restaurant_experiment import make_patch
from restaurant_screens import STRIDE, screen, screen_offset
from rom_patch import apply_ips, digest, validate_rom

STUB = 0xFEF0
SITES = (
    (0xCA81, 3, "a092d24785a474165d918233aef5943e78b3eb4c7b3ce0616ead8c478529000f"),
    (0xCB91, 17, "b0e27c02536ff9cff1f2fe51347f0980023bc95ba65c179d999db0665036d95d"),
)


def jsr(address):
    return b"\x20" + address.to_bytes(2, "little")


def make_probe(source, terrain):
    validate_rom(source)
    if len(terrain) != STRIDE:
        raise ValueError("Expected 240 metatiles")
    rom = bytearray(expand(source))
    fixed = HEADER + 15 * BANK

    # Both original callers leave Y as the cell index. A and N/Z reflect
    # the loaded tile. The first caller additionally transfers A to X.
    lookup = jsr(STUB + 5) + bytes.fromhex("aa 60")
    code = lookup + bytes.fromhex(
        "08 "                    # PHP
        "a5 26 d0 26 "           # Only consider the original bank-zero path
        "a5 0e c9 b0 d0 20 "     # Screen 6 starts at $86B0
        "a5 0f c9 86 d0 1a "
        "c0 f0 b0 16 "           # Require Y below 240
        "e6 27 "                 # Hold the mapper lock across the entire read
        "a9 08 20 c5 c2 "
        "b1 0e 48 "              # Preserve the loaded tile while restoring bank 0
        "a9 00 20 c5 c2 "
        "c6 27 68 28 09 00 60 "  # PLP, recompute N/Z without changing C or V
        "28 b1 0e 60"            # Unmodified fallback
    )
    column_address = STUB + len(code)
    column_guard = bytes.fromhex(
        "a5 26 d0 26 a5 0e c9 b0 d0 20 "
        "a5 0f c9 86 d0 1a c0 10 b0 16"
    )
    select = bytes.fromhex("e6 27 a9 08 20 c5 c2")
    restore = bytes.fromhex("08 48 a9 00 20 c5 c2 c6 27 68 28 60")
    copy_address = column_address + len(column_guard) + len(select) + 3 + len(restore)
    copy_column = bytes.fromhex("a2 00 b1 0e 9d 2a 05 98 18 69 10 a8 e8 e0 0f 90 f1 60")
    code += column_guard + select + jsr(copy_address) + restore + copy_column
    start = fixed + STUB - 0xC000
    if rom[start:start + len(code)] != b"\xff" * len(code):
        raise ValueError("Diagnostic padding differs")
    rom[start:start + len(code)] = code
    for (address, count, expected), entry in zip(SITES, (STUB, column_address)):
        offset = fixed + address - 0xC000
        if digest(rom[offset:offset + count]) != expected:
            raise ValueError("Unexpected screen read site")
        rom[offset:offset + count] = jsr(entry) + b"\xea" * (count - 3)
    target = 8 * BANK + screen_offset(6)
    rom[target:target + STRIDE] = terrain
    return bytes(rom)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("core", type=Path)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--terrain", type=Path, help="Local 240-byte compiled metatile screen")
    args = parser.parse_args()
    source = args.rom.read_bytes()
    validate_rom(source)
    if args.terrain:
        terrain = args.terrain.read_bytes()
        if len(terrain) != STRIDE:
            parser.error("Expected a 240-byte metatile screen")
        offset = screen_offset(6)
        modified = source[:offset] + terrain + source[offset + STRIDE:]
        label = "compiled terrain"
    else:
        modified = apply_ips(source, make_patch(source))
        label = "raised chair"
    failures = []
    references = []
    for label, reference in (("original", source), (label, modified)):
        expected = run(args.core, reference, 1250, False, True)
        references.append(expected["frames"])
        observed = run(args.core, make_probe(source, screen(reference, 6)), 1250, False, True)
        changed = [
            frame for frame, snapshot in expected["frames"].items()
            if snapshot != observed["frames"][frame]
        ]
        if changed:
            failures.append(f"{label}: {', '.join(changed)}")
        else:
            print(f"PASS: {label}, {len(expected['frames'])} matching checkpoints")
    if references[0] == references[1]:
        failures.append("the replay never distinguished the reference maps")
    if failures:
        parser.exit(1, "Runtime probe diverged at frame(s): " + "; ".join(failures) + "\n")


if __name__ == "__main__":
    main()
