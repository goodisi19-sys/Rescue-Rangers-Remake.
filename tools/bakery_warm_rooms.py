"""Ten-room warm-art private PAL diagnostic. Reuses stock prize graphics."""
from hashlib import sha256
from PIL import Image, ImageDraw
from compile_level_blueprint import compile_blueprint
from native_stage_records import encode_screens
from bakery_warm_objects import (PAL_SHA,BLOCK,CHR,PALETTE,PAGE,tile_bytes,picture,
    molding,shelf,arch,oven,counter,utensils,floor,platform)

WARM = bytes((0x0F, 0x27, 0x17, 0x37, 0x0F, 0x07, 0x18, 0x38))
PIT=0x40  # sampled passable ID; full collision proof pending

def wall():
    im,d=picture(1,1,1)
    # Sparse plaster seams leave the route surfaces visually dominant.
    d.line((0, 15, 15, 15), fill=2)
    d.line((7, 11, 7, 14), fill=2)
    d.point((4, 5), fill=2)
    return im

def flour():
    im,d=picture(2,2,1)
    for x in (0,16):
        d.polygon([(x+5,3),(x+10,3),(x+9,7),(x+14,12),(x+15,27),(x+11,30),(x+4,30),(x,27),(x+1,13),(x+6,7)],fill=3,outline=2)
        d.line((x+4,7,x+11,7),fill=0);d.line((x+6,16,x+9,20),fill=2)
    return im

def vent():
    im,d=picture(2,2,1)
    d.rectangle((1,1,30,30),fill=2,outline=0,width=2)
    d.rectangle((4,4,27,27),outline=3)
    for y in range(7,25,4):d.line((7,y,24,y),fill=0,width=2)
    return im

def door():
    im,d=picture(2,3,1)
    d.rounded_rectangle((1,1,30,47),radius=6,fill=2,outline=0,width=2)
    d.rounded_rectangle((5,5,26,47),radius=4,fill=0)
    d.rectangle((7,9,24,46),fill=1);d.rectangle((20,29,22,32),fill=3)
    return im

def mixer():
    im,d=picture(3,3,1)
    d.rounded_rectangle((5,5,42,18),radius=4,fill=3,outline=2,width=2)
    d.rectangle((35,16,42,43),fill=2);d.rectangle((19,18,22,28),fill=0)
    d.polygon([(6,27),(31,27),(27,40),(10,40)],fill=3,outline=2)
    d.rectangle((4,41,43,45),fill=2)
    return im

def cart():
    im,d=picture(3,2,1)
    d.rectangle((0,0,47,3),fill=3);d.rectangle((0,4,47,7),fill=2)
    d.rectangle((0,8,47,23),fill=1);d.rectangle((2,9,45,19),outline=2)
    for x in (4,35):d.ellipse((x,22,x+8,31),fill=0,outline=2);d.point((x+4,26),fill=3)
    return im

# Coordinates are metatiles; every decorative rectangle is checked against terrain.
SCENES={
'S01':[(arch,2,1,2),(shelf,2,6,2),(shelf,2,11,2),(counter,2,6,7),(utensils,2,1,8)],
'S02':[(oven,1,1,2),(shelf,2,6,2),(counter,2,11,3),(utensils,2,7,7)],
'S03':[(flour,2,1,3),(flour,2,4,3),(shelf,2,7,2),(door,3,12,5),(flour,2,1,8)],
'S04':[(oven,1,1,3),(oven,1,6,3),(oven,1,11,3),(vent,2,7,1)],
'S05':[(shelf,2,1,2),(counter,2,6,2),(shelf,2,11,2),(counter,2,6,5),(utensils,2,2,6)],
'S06':[(arch,2,1,2),(mixer,2,6,4),(shelf,2,11,2),(flour,2,12,7)],
'S07':[(vent,2,1,2),(vent,2,7,2),(vent,2,13,2),(oven,1,1,5),(oven,1,11,5)],
'S08':[(shelf,2,1,2),(utensils,2,6,2),(counter,2,11,2),(flour,2,1,7)],
'S09':[(arch,2,1,2),(shelf,2,6,2),(flour,2,1,9),(door,3,12,10)],
'B01':[(shelf,2,1,1),(shelf,2,6,1),(shelf,2,11,1),(counter,2,1,5),(flour,2,13,8),(door,3,1,10)]}


def build(source,blueprint,names,*,objects=True,art=True,scene_map=None,collectibles=False,extra_art=()):
    scene_map=SCENES if scene_map is None else scene_map
    if sha256(source).hexdigest()!=PAL_SHA or blueprint['stage']!='1-1':raise ValueError('Wrong source')
    if not 1<=len(names)<=8 or len(set(names))!=len(names) or set(names)-SCENES.keys():raise ValueError('Expected 1–8 distinct rooms')
    if len(extra_art) > 2 or set(extra_art) & set(names) or set(extra_art) - SCENES.keys() or len(set(extra_art)) != len(extra_art):
        raise ValueError("Invalid supplemental display pages")
    all_names = (*names, *extra_art)
    out=bytearray(source);base=CHR+PAGE*4096;stock=CHR+15*4096
    reserved={source[BLOCK+p*256+m] for p in range(4) for m in range(0xf0,0x100)}
    free=iter(i for i in range(32,256) if i not in reserved)
    ids=iter(i for i in range(0x41,0xa0) if i!=0x93);tiles={};metas={};allocated=set()
    def register(im,pal,mid=None):
        key=(pal,im.tobytes())
        if mid is None:
            if key in metas:return metas[key]
            mid=next(ids,None)
            if mid is None:raise ValueError('Decor metatile budget exceeded')
            metas[key]=mid
        if mid in allocated or mid>=0xf0:raise ValueError('Invalid art metatile')
        allocated.add(mid)
        for p,(x,y) in enumerate(((0,0),(8,0),(0,8),(8,8))):
            data=tile_bytes(im.crop((x,y,x+8,y+8)))
            if data not in tiles:
                tid=next(free,None)
                if tid is None:raise ValueError('Art tile budget exceeded')
                tiles[data]=tid;out[base+16*tid:base+16*tid+16]=data
            out[BLOCK+p*256+mid]=tiles[data]
        a=BLOCK+0x400+mid//4;s=2*(mid%4);out[a]=(out[a]&~(3<<s))|(pal<<s)
        return mid
    if art:
        out[base:base+4096]=source[stock:stock+4096]
        out[0xb9c5]=PAGE;out[PALETTE+8:PALETTE+16]=WARM
        register(wall(),2,0x93);register(floor(),3,0xd3);register(platform(),3,0xc0)
        register(Image.new('L',(16,16),0),3,PIT);top=register(molding(),2)
        # S08 carts match all six authored solid cells exactly.
        cart_ids=(0xd1,0xd2,0xd4,0xd5,0xd6,0xd7)
        im=cart()
        if 'S08' in all_names:
            for k,mid in enumerate(cart_ids):
                x,y=k%3*16,k//3*16;register(im.crop((x,y,x+16,y+16)),3,mid)
    rooms={s['id']:s['rows'] for s in blueprint['screens']};layout=bytearray(64);scroll=bytearray(64);pages=[]
    for i,name in enumerate(all_names):
        rows=rooms[name]
        if len(rows)!=15 or any(len(row)!=16 for row in rows):raise ValueError('Bad geometry')
        grid=[0x93]*240
        if art:
            grid[:16]=[top]*16
            for draw,pal,x,y in scene_map[name]:
                im=draw();w,h=im.width//16,im.height//16
                if x+w>16 or y+h>15 or any(rows[gy][gx] in '#=~' for gy in range(y,y+h) for gx in range(x,x+w)):raise ValueError(f'{name}: decor {draw.__name__} intersects terrain')
                for dy in range(h):
                    for dx in range(w):grid[(y+dy)*16+x+dx]=register(im.crop((dx*16,dy*16,dx*16+16,dy*16+16)),pal)
        for k,ch in enumerate(''.join(rows)):
            x,y=k%16,k//16
            if ch=='#':
                if art and name=='S08' and y in (11,12) and (3<=x<=5 or 12<=x<=14):grid[k]=cart_ids[(y-11)*3+(x-3 if x<=5 else x-12)]
                else:grid[k]=0xd3
            elif ch=='=':grid[k]=0xc0
            elif ch=='b' or (ch=='*' and collectibles):
                grid[k]=0x93
            elif ch=='~':grid[k]=PIT if art else 0x93
        solid={0xd3,0xd1,0xd2,0xd4,0xd5,0xd6,0xd7}
        if any((v in solid)!=(ch=='#') or (v==0xc0)!=(ch=='=') for v,ch in zip(grid,''.join(rows))):raise ValueError('Changed terrain')
        n=5+i;hi=source[0x110+n-1];lo=source[0x10+n-1];p=16+(hi>>6)*16384+((hi&63)<<8)+lo
        if any(abs(p-q)<240 for q in pages):raise ValueError('Screen page overlap')
        pages.append(p)
        out[p:p+240]=bytes(grid)
        if i < len(names):
            layout[16+i]=n
            scroll[16+i]=0x80 if i+1<len(names) else 0
    if art:
        assert all(out[base+16*t:base+16*t+16]==source[stock+16*t:stock+16*t+16] for t in reserved)
        assert all(out[BLOCK+p*256+0xf0:BLOCK+p*256+0x100]==source[BLOCK+p*256+0xf0:BLOCK+p*256+0x100] for p in range(4))
        assert out[BLOCK+0x43c:BLOCK+0x440]==source[BLOCK+0x43c:BLOCK+0x440]
        assert out[PALETTE:PALETTE+8]==source[PALETTE:PALETTE+8]
    out[0xde7a:0xdeba]=layout;out[0xe0ba:0xe0fa]=scroll
    rows=rooms[names[0]]
    spawn=next(((x*16+8,(y+1)*16) for y,row in enumerate(rows) for x,ch in enumerate(row) if ch=='P'),None)
    if spawn is None:spawn=next((x*16+8,y*16) for y in range(13,1,-1) for x in range(1,15) if rows[y][x] in '#=' and rows[y-1][x]=='.' and rows[y-2][x]=='.')
    if names[0]=='B01':spawn=(152,208)
    out[0xb9c7:0xb9cb]=bytes((0,2,*spawn))
    bindings = {}
    if objects:
        bindings.update(b=("prizes", 4), e=("objects", 39))
    if collectibles:
        bindings["*"] = ("prizes", 9)
    bundle = compile_blueprint(blueprint)
    for screen in bundle["screens"]:
        screen["markers"] = [marker for marker in screen["markers"] if marker["kind"] in bindings]
    streams = encode_screens(bundle, {name: (i, 2, i) for i, name in enumerate(names)}, bindings)
    enemies, prizes = streams["objects"], streams["prizes"]
    start,end=0xff3e,0xfff0
    if source[start:end]!=b'\xff'*(end-start):raise ValueError('Occupied stream space')
    for field,records in ((15,sorted(enemies)),(13,sorted(prizes))):
        data=b''.join(bytes(r) for r in records)+b'\xff'
        if start+len(data)>end:raise ValueError('Streams exceed diagnostic space')
        out[0xb9c5+field:0xb9c7+field]=(start-0x4010).to_bytes(2,'little');out[start:start+len(data)]=data;start+=len(data)
    return bytes(out),{'art_tiles':len(tiles),'decor_metatiles':len(metas),'reserved_tiles':len(reserved),'prizes':sorted(prizes),'enemies':sorted(enemies),'spawn':spawn}
