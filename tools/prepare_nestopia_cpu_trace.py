#!/usr/bin/env python3
"""Prepare a private Nestopia checkout with 6502 PC/RAM-write tracing.

The pinned production core is never edited.  This tool patches a scratch
checkout so every CPU store records the instruction PC, address and value;
the resulting log can be correlated with RAM snapshots and bank reads.
"""
from __future__ import annotations

import argparse
from pathlib import Path

CPU = Path("source/core/NstCpu.cpp")

STORE_MEM = """\t\tinline void Cpu::StoreMem(const uint address,const uint data)
\t\t{
\t\t\tPokeBus( address, data );
\t\t\tcycles.count += cycles.clock[0];
\t\t}"""
STORE_ZPG = """\t\tinline void Cpu::StoreZpg(const uint address,const uint data)
\t\t{
\t\t\tPokeRam( address, data );
\t\t}"""

def instrument(path: Path) -> None:
    source = path.read_text(encoding="utf-8")
    if source.count(STORE_MEM) != 1 or source.count(STORE_ZPG) != 1:
        raise SystemExit("unexpected pinned NstCpu.cpp; refusing to patch")
    mem = """\t\tinline void Cpu::StoreMem(const uint address,const uint data)
\t\t{
\t\t\tif (address < 0x0800 || (address >= 0x6000 && address < 0x8000))
\t\t\t\tstd::fprintf(stderr, "CPU-WR PC=%04X A=%04X D=%02X\\n", unsigned(pc), unsigned(address), unsigned(data & 0xFF));
\t\t\tPokeBus( address, data );
\t\t\tcycles.count += cycles.clock[0];
\t\t}"""
    zpg = """\t\tinline void Cpu::StoreZpg(const uint address,const uint data)
\t\t{
\t\t\tstd::fprintf(stderr, "CPU-WR PC=%04X A=%04X D=%02X\\n", unsigned(pc), unsigned(address & 0x7FF), unsigned(data & 0xFF));
\t\t\tPokeRam( address, data );
\t\t}"""
    source = source.replace(STORE_MEM, mem).replace(STORE_ZPG, zpg)
    source = "#include <cstdio>\n" + source
    path.write_text(source, encoding="utf-8")

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("checkout", type=Path, help="scratch copy of pinned Nestopia")
    args = ap.parse_args()
    instrument(args.checkout / CPU)

if __name__ == "__main__":
    main()
