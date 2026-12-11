"""Private route-v2 visual pass; preserve native crate graphics and terrain."""
from PIL import Image,ImageDraw
from bakery_route_art import build as build_route
from bakery_warm_objects import BLOCK,CHR,PAGE,tile_bytes

VARIANTS=range(0xc1,0xc8)

def shape(mid):
    im=Image.new('L',(16,16),1);d=ImageDraw.Draw(im)
    # All variants keep identical landing surface y=0; the underside is visual only.
    d.rectangle((0,0,15,2),fill=3);d.rectangle((0,3,15,5),fill=2)
    if mid in (0xc1,0xc2):
        x=0 if mid==0xc1 else 12
        d.rectangle((x,3,x+3,10),fill=2);d.line((x,11,x+3,11),fill=0)
        d.line((0,6,15,6),fill=0)
    elif mid==0xc3:
        d.line((0,6,15,6),fill=0);d.line((1,8,14,8),fill=2)
        d.rectangle((5,10,10,12),fill=2)
    elif mid==0xc4:
        d.rectangle((0,6,15,9),fill=2);d.line((0,10,15,10),fill=0)
        d.line((2,7,13,7),fill=3)
    elif mid in (0xc5,0xc6):
        x=0 if mid==0xc5 else 12
        d.rectangle((x,3,x+3,9),fill=3);d.line((0,10,15,10),fill=0)
        d.line((0,7,15,7),fill=2)
    elif mid==0xc7:
        d.line((0,6,15,6),fill=0);d.line((0,8,15,8),fill=2)
        for x in (2,10):d.point((x,7),fill=3)
    return im

def decorate(source,blueprint,names,*,objects=True,collectibles=False,extra_art=()):
    original,stats=build_route(source,blueprint,names,objects=objects,collectibles=collectibles,extra_art=extra_art)
    out=bytearray(original);base=CHR+PAGE*4096
    offsets=[]
    all_names = (*names, *extra_art)
    for i in range(len(all_names)):
        n=5+i;hi=source[0x110+n-1];lo=source[0x10+n-1]
        offsets.append(16+(hi>>6)*16384+((hi&63)<<8)+lo)
    active={m for p in offsets for m in out[p:p+240]}|set(range(0xf0,0x100))|{0x93,0xd3,0xc0}
    if active.intersection(VARIANTS):raise ValueError('Platform IDs already in use')
    used={out[BLOCK+256*k+m] for k in range(4) for m in active}|set(range(32))
    known={bytes(out[base+16*i:base+16*i+16]):i for i in sorted(used)}
    free=iter(i for i in range(32,256) if i not in used);new=[]
    for mid in VARIANTS:
        im=shape(mid)
        for k,(x,y) in enumerate(((0,0),(8,0),(0,8),(8,8))):
            b=tile_bytes(im.crop((x,y,x+8,y+8)))
            if b not in known:
                tid=next(free,None)
                if tid is None:raise ValueError('Insufficient CHR for platform art')
                known[b]=tid;new.append(tid);out[base+16*tid:base+16*tid+16]=b
            out[BLOCK+k*256+mid]=known[b]
        a=BLOCK+0x400+mid//4;s=(mid%4)*2;out[a]=(out[a]&~(3<<s))|(3<<s)
    changed=0
    for name,p in zip(all_names,offsets):
        page=bytes(out[p:p+240])
        for i,v in enumerate(page):
            if v!=0xc0:continue
            left=i%16>0 and page[i-1]==0xc0
            right=i%16<15 and page[i+1]==0xc0
            if name in ('S04','S05','S07'):
                mid=0xc5 if not left else 0xc6 if not right else 0xc7
            else:
                mid=0xc1 if not left else 0xc2 if not right else 0xc4 if name in ('S02','S06') else 0xc3
            out[p+i]=mid;changed+=1
        assert all((a==b) or (a==0xc0 and b in VARIANTS) for a,b in zip(page,out[p:p+240]))
    assert all(out[base+16*i:base+16*i+16]==original[base+16*i:base+16*i+16] for i in used)
    assert all(out[BLOCK+256*k+0xf0:BLOCK+256*k+0x100]==original[BLOCK+256*k+0xf0:BLOCK+256*k+0x100] for k in range(4))
    assert out[BLOCK+0x43c:BLOCK+0x440]==original[BLOCK+0x43c:BLOCK+0x440]
    return bytes(out),dict(stats,platform_cells=changed,platform_new_tiles=len(new))
