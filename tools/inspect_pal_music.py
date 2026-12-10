#!/usr/bin/env python3
"""Read the documented music byte of each original main PAL area.

Area identities use the CadEditor v4.8 layout and object-list addresses,
with the 5-1 object-list address corrected for the exact PAL image. The ROM stays local. The resulting byte
values identify config assignments, without identifying songs or confirming
audio playback.

https://github.com/spiiin/CadEditor/blob/v4.8/CadEditor/settings_chip_and_dale_2/Settings_ChipAndDale2-All.cs
https://github.com/spiiin/CadEditor/blob/v4.8/CadEditor/settings_chip_and_dale_2/cad2_level_format.txt
"""

import argparse
import json
from pathlib import Path

from restaurant_layout import BANK_BIAS, TABLE, read_range, word
from rom_patch import validate_rom

CONFIG_SIZE = 25
CONFIG_POINTER_START = 0x8000
CONFIG_POINTER_END = 0xC000
# This span is specific to the SHA-validated PAL image. Some entries are
# control words outside the config pointer window.
TABLE_ENTRIES = 51
MUSIC_INDEX = 19

MAIN_AREA_ADDRESSES = {
    # original area: (8x8 layout ROM offset, object stream ROM offset)
    "1-1": (0xDE7A, 0xE401),
    "2-1": (0xDEBA, 0xE475),
    "3-1": (0xDEFA, 0xE4C0),
    "4-1": (0xDFBA, 0xE5BB),
    # CadEditor lists 0xE55B, inside the preceding stream on this image.
    # The PAL config points to 0xE55D after the 0xE55C terminator.
    "5-1": (0xDF7A, 0xE55D),
    "6-1": (0xDF3A, 0xE519),
    "7-1": (0xDFFA, 0xE607),
    "8-1": (0xE03A, 0xE672),
    "9-1": (0xE07A, 0xE6D0),
}


def inspect_music(rom):
    validate_rom(rom)
    matches = {area: {} for area in MAIN_AREA_ADDRESSES}
    areas_by_addresses = {
        addresses: area for area, addresses in MAIN_AREA_ADDRESSES.items()
    }
    for index in range(TABLE_ENTRIES):
        pointer = word(rom, TABLE + 2 * index)
        if not CONFIG_POINTER_START <= pointer <= CONFIG_POINTER_END - CONFIG_SIZE:
            continue
        config_offset = pointer + 16
        layout = word(rom, config_offset + 7) + BANK_BIAS
        objects = word(rom, config_offset + 15) + BANK_BIAS
        area = areas_by_addresses.get((layout, objects))
        if area is not None:
            config = read_range(rom, config_offset, CONFIG_SIZE)
            matches[area][config_offset] = config[MUSIC_INDEX]

    result = {}
    for area, configs in matches.items():
        if len(configs) != 1:
            raise ValueError(f"{area}: expected one distinct configuration, got {len(configs)}")
        config_offset, music = next(iter(configs.items()))
        result[area] = {"music_byte": music, "config_offset": f"0x{config_offset:X}"}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path, help="Local exact Europe PAL ROM")
    args = parser.parse_args()
    try:
        music = inspect_music(args.rom.read_bytes())
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(music, indent=2))


if __name__ == "__main__":
    main()
