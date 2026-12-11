#!/usr/bin/env python3
"""Real PAL platform landing probe. Requires private exact ROM and pinned core."""
import argparse
import json
from pathlib import Path
from bakery_platform_art import decorate, VARIANTS
from nes_core_smoke import run

FIELDS=(0x40,0x13,0xc0,0xc2)
def verify(core,source,blueprint):
    cart,_=decorate(source,blueprint,('S01',),objects=False)
    n=5
    hi=source[0x110+n-1];lo=source[0x10+n-1]
    p=16+(hi>>6)*16384+((hi&63)<<8)+lo
    g=[0x93]*208+[0xd3]*32
    for x in range(2,13):g[11*16+x]=0xc0
    def trace(mid):
        c=bytearray(cart)
        c[p:p+240]=bytes(mid if x==0xc0 else x for x in g)
        def action(f):
            if 120<=f<=640 and f%90<12:return {3}
            if 750<=f<765:return {7}
            if 765<=f<792:return {7,8}
            return ()
        rs=[]
        run(core,bytes(c),950,False,input_schedule=action,
            observe_ram=lambda f,r:rs.append(tuple(r[i] for i in FIELDS)))
        return rs
    a=trace(0xc0)
    if a[760]!=(4,0,44,208) or a[-1]!=(4,0,108,176) or min(r[3] for r in a[750:950])!=141:
        raise RuntimeError("Reference did not jump from floor through shelf and land on top")
    for mid in VARIANTS:
        if trace(mid)!=a:raise RuntimeError(f"Native platform {mid:#x} changed jump or landing")
    return {"platform_ids":[hex(i) for i in VARIANTS],"frames_per_run":950,
            "landing_y":176,"jump_min_y":141,"scope":"isolated one-way platform fixture"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom",type=Path)
    p.add_argument("core",type=Path)
    p.add_argument("blueprint",type=Path)
    a=p.parse_args()
    print(json.dumps(verify(a.core,a.rom.read_bytes(),json.loads(a.blueprint.read_text(encoding="utf-8"))),indent=2))
