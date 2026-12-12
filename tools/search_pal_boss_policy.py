#!/usr/bin/env python3
"""Run a RAM-aware, ordinary-input boss policy from one save state."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from nes_core_smoke import run
from restaurant_layout import TABLE, word

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--rom',required=True,type=Path); ap.add_argument('--core',required=True,type=Path); ap.add_argument('--slot',type=int,default=37); ap.add_argument('--capture-frame',type=int,default=2040); ap.add_argument('--frames',type=int,default=1200); ap.add_argument('--target-types',default='06,49,43'); ap.add_argument('--hold-b',action='store_true'); ap.add_argument('--carry-hunt',action='store_true'); a=ap.parse_args()
    src=a.rom.read_bytes(); img=bytearray(src); img[TABLE:TABLE+2]=word(src,TABLE+2*a.slot).to_bytes(2,'little'); cap={}
    def save(f,b):
        if f==a.capture_frame: cap['s']=bytes(b)
    boot=lambda f: ({3} if 120<=f<=640 and f%90<12 else ({7,8} if f>=730 and f%80<38 else {7}) if f>=730 else set())
    run(a.core,bytes(img),a.capture_frame+1,False,input_schedule=boot,observe_state=save)
    if 's' not in cap: raise SystemExit('capture missed')
    def policy(f,raw):
        r=raw; px=r[0xC0]; py=r[0xC2]; target=None
        target_types={int(v,16) for v in a.target_types.split(',') if v}
        if a.carry_hunt:
            # $0347 is context-dependent in the stock engine (it is a held
            # object marker in some rooms, but a boss/actor flag in this
            # arena).  Keep this legacy mode only as an explicit diagnostic;
            # never use it as a production gameplay signal.
            target_types={0x06} if r[0x0347] else {0x49,0x43}
        for x in range(2,12):
            if r[0x02F0+x] in target_types:
                # Horizontal low/high bytes are $0314/$0320; vertical
                # low/high bytes are $02FC/$0308.  Using $0320 as Y made
                # the controller chase a false target.
                ax=r[0x0314+x]; ay=r[0x02fc+x]
                if target is None or abs(ax-px)<abs(target[0]-px): target=(ax,ay)
        if target is None: target=(128,96)
        ax,ay=target; k=set()
        if px<ax-12:k.add(7)
        elif px>ax+12:k.add(6)
        if ay < py-16 and (f%12)<3:
            # Match the native actor's vertical attack window instead of
            # repeatedly walking into its contact damage.
            k.add(8)
        if a.hold_b or a.carry_hunt:
            near = abs(px-ax)<40 and abs(py-ay)<56
            # B is edge-triggered by the native pickup/throw handler. Pulse
            # while aligned instead of holding it through a missed window.
            if a.hold_b or (near and (f%8)<3) or (r[0x0347] and (f%48)<8): k.add(0)
        if abs(px-ax)<48 and (f%48)<18:k.add(8)
        return k
    states=[]
    def obs(f,r):
        if f%20==0: states.append({'f':f,'state':r[0x40],'area':r[0x72],'step':r[0x73],'hp':r[0xA7],'px':r[0xC0],'py':r[0xC2],'carry':r[0x347],'actors':[{'i':i,'t':r[0x2F0+i],'x':r[0x314+i],'y':r[0x2fc+i],'xh':r[0x320+i],'yh':r[0x308+i],'hit':r[0x3c8+i],'flags':r[0x344+i]} for i in range(2,12) if r[0x2F0+i]&0x0F]})
    run(a.core,bytes(img),a.frames,False,initial_state=cap['s'],adaptive_schedule=policy,observe_ram=obs)
    print(json.dumps({'slot':a.slot,'capture_frame':a.capture_frame,'advanced':any(x['step']!=0 for x in states),'states':states[-12:]},indent=2))
if __name__=='__main__': main()

