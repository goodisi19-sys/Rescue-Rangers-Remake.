#!/usr/bin/env python3
"""Run a RAM-aware, ordinary-input boss policy from one save state."""
from __future__ import annotations
import argparse, json
from pathlib import Path
from nes_core_smoke import run
from restaurant_layout import TABLE, word

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--rom',required=True,type=Path); ap.add_argument('--core',required=True,type=Path); ap.add_argument('--slot',type=int,default=37); ap.add_argument('--capture-frame',type=int,default=2040); ap.add_argument('--frames',type=int,default=1200); a=ap.parse_args()
    src=a.rom.read_bytes(); img=bytearray(src); img[TABLE:TABLE+2]=word(src,TABLE+2*a.slot).to_bytes(2,'little'); cap={}
    def save(f,b):
        if f==a.capture_frame: cap['s']=bytes(b)
    boot=lambda f: ({3} if 120<=f<=640 and f%90<12 else ({7,8} if f>=730 and f%80<38 else {7}) if f>=730 else set())
    run(a.core,bytes(img),a.capture_frame+1,False,input_schedule=boot,observe_state=save)
    if 's' not in cap: raise SystemExit('capture missed')
    def policy(f,raw):
        r=raw; px=r[0xC0]; py=r[0xC2]; target=None
        for x in range(2,12):
            if (r[0x02F0+x]&0x0F)==1:
                # Horizontal low/high bytes are $0314/$0320; vertical
                # low/high bytes are $02FC/$0308.  Using $0320 as Y made
                # the controller chase a false target.
                ax=r[0x0314+x]; ay=r[0x02fc+x]
                if target is None or abs(ax-px)<abs(target[0]-px): target=(ax,ay)
        if target is None: target=(128,96)
        ax,ay=target; k=set()
        if px<ax-12:k.add(7)
        elif px>ax+12:k.add(6)
        k.add(0)
        if abs(px-ax)<48 and (f%48)<18:k.add(8)
        return k
    states=[]
    def obs(f,r):
        if f%20==0: states.append({'f':f,'state':r[0x40],'area':r[0x72],'step':r[0x73],'hp':r[0xA7],'px':r[0xC0],'py':r[0xC2],'actors':[{'i':i,'t':r[0x2F0+i],'x':r[0x314+i],'y':r[0x2fc+i],'xh':r[0x320+i],'yh':r[0x308+i],'hit':r[0x3c8+i],'flags':r[0x344+i]} for i in range(2,12) if r[0x2F0+i]&0x0F]})
    run(a.core,bytes(img),a.frames,False,initial_state=cap['s'],adaptive_schedule=policy,observe_ram=obs)
    print(json.dumps({'slot':a.slot,'capture_frame':a.capture_frame,'advanced':any(x['step']!=0 for x in states),'states':states[-12:]},indent=2))
if __name__=='__main__': main()

