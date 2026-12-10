#!/usr/bin/env python3
"""Build a private PAL cart with an independent stage-config dispatch table.

The private cart starts from the original title and reads its own area-zero
route. Custom configs use an unused caller-checked span of PRG bank 14. This
adapter does not alter the original ROM file or supply native map streams.
"""

import argparse
import json
from pathlib import Path

from expand_prg import BANK, EXPANDED_SIZE, HEADER, expand
from inspect_pal_music import CONFIG_SIZE, TABLE_ENTRIES
from restaurant_layout import TABLE, word
from rom_patch import validate_rom

FIXED_BANK = 15
DISPATCH_SITE = 0xD8BD
CONFIG_BANK_SITES = (0xD907, 0xD9AD, 0xD9CF)
SELECTOR = 0xFF70
SELECT_BANK = 0xFF98
ROUTE_TABLE = 0xFFB8
CONFIG_BANK = 14
CONFIG_START = 0xB000
CONFIG_END = 0xB200
NATIVE_BANK = 2
MAX_ROUTE = 12


def _rom_offset(bank, address, cpu_base):
    return HEADER + bank * BANK + address - cpu_base


def _call(address):
    return b"\x20" + address.to_bytes(2, "little")


def _selector(count):
    # The original dispatcher has already put area_base + 2*step in X.
    # Area zero has base 0. Preserve the processor status until the original
    # low-byte (A) / high-byte (Y) loads so the BMI still reads Y's sign.
    return bytes.fromhex("08 a5 72 d0 0e a5 73") + bytes((0xC9, count)) + bytes.fromhex(
        "b0 08 28 bd b8 ff bc b9 ff 60 28 bd 46 da bc 47 da 60"
    )


def _bank_selector():
    # The native routine already saved the returned config address in $00/$01.
    # Tail-jump to the original mapper routine so it returns to the loader.
    return bytes.fromhex(
        "a5 01 c9 b0 90 09 c9 b2 b0 05 a9 0e 4c c5 c2 a9 02 4c c5 c2"
    )


def _apply_checked(image, offset, expected, replacement):
    if len(expected) != len(replacement) or image[offset:offset + len(expected)] != expected:
        raise ValueError(f"PAL hook guard failed at file offset {offset:#x}")
    image[offset:offset + len(replacement)] = replacement


def _write_reserved(image, offset, payload):
    _apply_checked(image, offset, b"\xff" * len(payload), payload)


def build_entry(source, route, *, cartridge=None):
    """Return a separate expanded cartridge with up to 12 explicit route entries.

    An entry is an original config pointer from the verified PAL table or a
    25-byte native config. Map layout, object and prize pointers still use
    their native stream-bank conventions. Unlisted steps and areas fall
    through to the original selector.
    """
    validate_rom(source)
    if not 1 <= len(route) <= MAX_ROUTE:
        raise ValueError(f"Expected 1–{MAX_ROUTE} route entries")
    if source[TABLE + 2 * TABLE_ENTRIES] != 0:
        raise ValueError("Unexpected original area-zero route base")

    original_entries = {
        word(source, TABLE + 2 * index) for index in range(TABLE_ENTRIES)
    }
    original_configs = {pointer for pointer in original_entries if 0x8000 <= pointer <= 0xC000 - CONFIG_SIZE}
    if any(CONFIG_START <= pointer < CONFIG_END for pointer in original_configs):
        raise ValueError("Custom config address range overlaps original configs")

    expanded = expand(source) if cartridge is None else cartridge
    if len(expanded) != EXPANDED_SIZE or expanded[4] != 16:
        raise ValueError("Expected expanded PAL cartridge geometry")
    output = bytearray(expanded)
    config_pos = CONFIG_START
    addresses = []
    for entry in route:
        if isinstance(entry, bytes) and len(entry) == CONFIG_SIZE:
            if entry[2] >= 8 or entry[3] >= 8:
                raise ValueError("Config start lies outside the native layout")
            offset = _rom_offset(CONFIG_BANK, config_pos, 0x8000)
            _write_reserved(output, offset, entry)
            addresses.append(config_pos)
            config_pos += CONFIG_SIZE
        elif type(entry) is int and entry in original_configs:
            addresses.append(entry)
        else:
            raise ValueError("Expected native config bytes or a verified original config pointer")

    for address, payload in (
        (SELECTOR, _selector(len(route))),
        (SELECT_BANK, _bank_selector()),
        (ROUTE_TABLE, b"".join(address.to_bytes(2, "little") for address in addresses)),
    ):
        _write_reserved(output, _rom_offset(FIXED_BANK, address, 0xC000), payload)

    hooks = [(DISPATCH_SITE, 6, SELECTOR)]
    hooks.extend((site, 5, SELECT_BANK) for site in CONFIG_BANK_SITES)
    for site, length, hook in hooks:
        original = _rom_offset(7, site, 0xC000)
        fixed = _rom_offset(FIXED_BANK, site, 0xC000)
        replacement = _call(hook) + b"\xea" * (length - 3)
        _apply_checked(output, fixed, source[original:original + length], replacement)
    return bytes(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("route", type=Path, help="Local JSON array of config pointers or {config: filename}")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        entries = json.loads(args.route.read_text(encoding="utf-8"))
        if not isinstance(entries, list):
            raise ValueError("Expected a JSON array")
        route = [
            (args.route.parent / entry["config"]).read_bytes() if isinstance(entry, dict) else entry
            for entry in entries
        ]
        image = build_entry(args.rom.read_bytes(), route)
        if args.output.suffix.lower() != ".nes":
            raise ValueError("Choose a separate .nes output")
        with args.output.open("xb") as file:
            file.write(image)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print("Private PAL route written. Tested stage content is a separate requirement.")


if __name__ == "__main__":
    main()
