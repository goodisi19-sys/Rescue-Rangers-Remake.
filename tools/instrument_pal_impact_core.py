#!/usr/bin/env python3
"""Instrument a disposable copy of the pinned Nestopia source; no ROM needed."""
import argparse
from pathlib import Path

def instrument(root):
    p = root / "source/core/NstCpu.cpp"
    s = p.read_text()
    def replace(old, new):
        nonlocal s
        if s.count(old) != 1:
            raise ValueError("Unexpected source or already instrumented: " + old)
        s = s.replace(old, new, 1)
    replace('#include <cstring>', '#include <cstring>\n#include <cstdio>\nstatic unsigned trace_pc;\nstatic unsigned hist[128], hpos;')
    replace('(*this.*opcodes[opcode=FetchPc8()])();', 'trace_pc = pc;\n            hist[hpos++ & 127] = pc;\n            if (pc == 0xEE1E) std::fprintf(stderr,"OVERLAP C=%u X=%02X Y=%02X A=%02X\\\\n",flags.c,x,y,a);\n            (*this.*opcodes[opcode=FetchPc8()])();')
    replace('busData = busDataInternal = data & 0xFF;\n\t\t\tmap.Poke8( address, data );', '''busData = busDataInternal = data & 0xFF;
            if ((address == 0x3cb || address == 0x3cc || address == 0x347) && ram.mem[address] != (data & 255))
                std::fprintf(stderr,"TRACE %04X %04X %02X %02X A=%02X X=%02X Y=%02X SP=%02X\\n",trace_pc,address,ram.mem[address],data & 255,a,x,y,sp);
            if (trace_pc == 0xEE67 && address == 0x3cc && ram.mem[address] == 1 && data == 0) {
                for(unsigned i=0;i<128;++i) std::fprintf(stderr," %04X",hist[(hpos+i)&127]);
                std::fprintf(stderr,"\\n");
            }
            map.Poke8( address, data );''')
    p.write_text(s)

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    instrument(p.parse_args().source)
