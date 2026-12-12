#!/usr/bin/env python3
"""Replay short ordinary-input boss probes from one original Nestopia state.

The state is captured after entering the selected native arena, then restored
for each candidate.  No RAM is edited and no candidate is treated as a win
unless the original game itself changes STEP/AREA.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
from nes_core_smoke import run
from restaurant_layout import TABLE, word

STATE_FRAME = 2040
def schedule(kind):
    def keys(f):
        if kind == "left_throw": return ({6, 0, 8} if f % 90 < 30 else {6, 0})
        if kind == "right_throw": return ({7, 0, 8} if f % 90 < 30 else {7, 0})
        if kind == "center_throw": return ({0, 8} if f % 70 < 24 else {0})
        if kind == "jump_throw":
            # Repeated ordinary jump/throw windows while walking toward the
            # arena centre; unlike the old probes this does not hold B every
            # frame, so the native carry/throw edge can be observed.
            phase = f % 96
            return ({7, 8} if phase < 12 else ({7, 0} if phase < 36 else {6}))
        return set()
    return keys

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--rom",required=True,type=Path); ap.add_argument("--core",required=True,type=Path); ap.add_argument("--slot",type=int,default=37); ap.add_argument("--capture-frame",type=int,default=STATE_FRAME)
    a=ap.parse_args(); source=a.rom.read_bytes(); image=bytearray(source); image[TABLE:TABLE+2]=word(source,TABLE+2*a.slot).to_bytes(2,"little")
    captured={}
    def save(f,blob):
        if f==a.capture_frame: captured["blob"]=bytes(blob)
    def noop(_f,_ram): pass
    run(a.core,bytes(image),a.capture_frame+1,False,input_schedule=lambda f: ({3} if 120<=f<=640 and f%90<12 else ({7,8} if f>=730 and (f%80)<38 else {7}) if f>=730 else set()),observe_state=save,observe_ram=noop)
    if "blob" not in captured: raise SystemExit("state capture missed requested frame")
    out=[]
    for name in ("left_throw","right_throw","center_throw","jump_throw"):
        states=[]
        def obs(f,r):
            if f%10==0: states.append((f,r[0x40],r[0x72],r[0x73],r[0xA7]))
        run(a.core,bytes(image),700,False,input_schedule=schedule(name),observe_ram=obs,initial_state=captured["blob"])
        out.append({"probe":name,"states":states[-8:],"advanced":any(x[3]!=0 for x in states)})
    print(json.dumps({"slot":a.slot,"capture_frame":a.capture_frame,"probes":out},indent=2))
if __name__=="__main__": main()

