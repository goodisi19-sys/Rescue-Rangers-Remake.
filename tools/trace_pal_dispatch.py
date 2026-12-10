#!/usr/bin/env python3
"""Trace route pointer-table accesses in a private pinned Nestopia checkout.

For the exact PAL revision, boot and traverse the first room with the
instrumented core. The trace emits bus addresses and zero-page selectors
to stderr. No cartridge bytes or extracted assets are written.
"""

import argparse
from pathlib import Path

from inspect_pal_music import TABLE_ENTRIES
from restaurant_layout import TABLE

BOARD_SOURCE = Path("source/core/board/NstBoard.cpp")
PRG_READER = "NES_PEEK_A(Board,Prg_C) { return prg[2][address - 0xC000]; }"
# TABLE resides in fixed 16 KiB bank 7 on the original cartridge.
POINTER_START = 0xC000 + (TABLE - 16) % 0x4000
POINTER_END = POINTER_START + 2 * TABLE_ENTRIES
ROUTE_BASE_START = POINTER_END
ROUTE_BASE_COUNT = 9


def instrument(source):
    if source.count(PRG_READER) != 1:
        raise ValueError("Expected the pinned Nestopia fixed-bank PRG reader")
    reader = f'''NES_PEEK_A(Board,Prg_C)
            {{
                if (address >= 0x{POINTER_START:04X} &&
                    address < 0x{ROUTE_BASE_START + ROUTE_BASE_COUNT:04X})
                {{
                    std::fprintf(stderr,
                                 "PAL-ROUTE ADDR=%04X PC=%04X AREA=%02X STEP=%02X\\n",
                                 unsigned(address), unsigned(cpu.GetPC()),
                                 unsigned(cpu.GetRam()[0x72]), unsigned(cpu.GetRam()[0x73]));
                }}
                return prg[2][address - 0xC000];
            }}'''
    return "#include <cstdio>\n" + source.replace(PRG_READER, reader)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("nestopia", type=Path, help="Local scratch copy of pinned Nestopia source")
    args = parser.parse_args()
    board = args.nestopia / BOARD_SOURCE
    updated = instrument(board.read_text(encoding="utf-8"))
    board.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    main()
