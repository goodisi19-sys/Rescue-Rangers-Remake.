#!/usr/bin/env python3
"""Real PAL core regression for original APU audition tracks, no commercial ROM."""
import argparse
from pathlib import Path
from music_original import TRACKS, cartridge
from nes_core_smoke import run

def verify(core):
    for name,(ticks,_,_) in TRACKS.items():
        boundaries=[]
        previous=None
        def observe(frame,ram):
            nonlocal previous
            loop=ram[1]
            if previous is not None and loop!=previous and loop in (1,2):
                boundaries.append(frame)
            previous=loop
        run(core,cartridge(name),2*ticks*128+100,False,observe_ram=observe)
        if len(boundaries)!=2 or boundaries[1]-boundaries[0]!=ticks*128:
            raise RuntimeError(f"{name}: loop timing mismatch {boundaries}")
        print(f"PASS {name}: {boundaries[1]-boundaries[0]} PAL frames per music loop")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("core",type=Path)
    verify(p.parse_args().core)
