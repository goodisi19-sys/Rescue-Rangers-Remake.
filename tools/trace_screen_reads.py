#!/usr/bin/env python3
"""Instrument a private Nestopia checkout to trace verified restaurant screen ranges.

The trace contains CPU bus addresses and the CPU's current PC, without
cartridge bytes. This is a local diagnostic for the pinned Nestopia revision
used by the project. Build the instrumented core and run the PAL replay.
"""
import argparse
from pathlib import Path

from restaurant_screens import STRIDE, screen_offset

BOARD_SOURCE = Path("source/core/board/NstBoard.cpp")
PRG_READER = "NES_PEEK_A(Board,Prg_8) { return prg[0][address - 0x8000]; }"


def instrument(source):
    if source.count(PRG_READER) != 1:
        raise ValueError("Expected the unmodified pinned Nestopia PRG reader")
    # iNES offsets include the 16-byte header. Bank zero is at CPU $8000.
    first = 0x8000 + screen_offset(5) - 16
    end = 0x8000 + screen_offset(7) - 16 + STRIDE
    reader = f'''NES_PEEK_A(Board,Prg_8)
            {{
                if (address >= 0x{first:04X} && address < 0x{end:04X} &&
                    prg.GetBank<SIZE_16K,0>() == 0)
                    std::fprintf(stderr, "PRG 0 %04X %04X\\n",
                                 unsigned(address), unsigned(cpu.GetPC()));
                return prg[0][address - 0x8000];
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
