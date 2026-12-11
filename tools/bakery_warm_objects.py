"""Private two-screen PAL bakery art/stock object integration pilot.
No original graphics embedded; classic ROM remains immutable.
"""
from hashlib import sha256
from PIL import Image, ImageDraw

PAL_SHA='317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da'
BLOCK=0xc010
CHR=16+8*16384
PALETTE=0xf12e
PAGE=27
# Preserve both original prize subpalettes. Art palettes 2/3 are warm.
WARM=bytes((15,7,23,39,15,7,39,55))

def tile_bytes(im):
    p=list(im.getdata())
    return bytes(sum(((p[y*8+x]>>plane)&1)<<(7-x) for x in range(8)) for plane in range(2) for y in range(8))

def picture(w,h,fill=1):
    im=Image.new('L',(16*w,16*h),fill)
    return im,ImageDraw.Draw(im)

def wall():
    im,d=picture(1,1,1)
    d.line((0,15,15,15),fill=0);d.line((0,7,15,7),fill=0)
    d.line((7,0,7,6),fill=0);d.line((2,8,2,14),fill=0)
    d.line((8,0,15,0),fill=2);d.line((3,8,15,8),fill=2)
    return im

def molding():
    im,d=picture(1,1,1)
    d.rectangle((0,0,15,5),fill=0);d.line((0,5,15,5),fill=2);d.line((0,7,15,7),fill=3)
    return im

def shelf():
    im,d=picture(4,3,1)
    d.rectangle((0,0,63,47),fill=0,outline=2,width=2)
    for y in (0,16,32):
        d.rectangle((2,y+2,61,y+14),fill=1)
        for x in (4,20,36,52):
            d.ellipse((x,y+4,x+8,y+12),fill=3);d.line((x+3,y+5,x+4,y+9),fill=2)
        d.rectangle((0,y+13,63,y+15),fill=2);d.line((0,y+13,63,y+13),fill=3)
    return im

def arch():
    im,d=picture(4,4,1)
    d.rounded_rectangle((1,1,62,62),radius=10,fill=2,outline=0,width=2)
    d.rounded_rectangle((6,6,57,56),radius=6,fill=0,outline=3,width=2)
    d.ellipse((41,10,52,21),fill=3);d.ellipse((45,8,55,18),fill=0)
    for x,y in ((13,15),(25,12),(34,21),(11,34),(49,31),(20,38)):d.point((x,y),fill=3)
    for x,y,w in ((7,37,11),(18,43,9),(27,35,13),(40,43,17)):
        d.rectangle((x,y,x+w,56),fill=1);d.line((x,y,x+w,y),fill=2)
        for xx in range(x+3,x+w,5):d.point((xx,y+4),fill=3)
    d.rectangle((30,6,33,56),fill=2);d.rectangle((6,29,57,32),fill=2)
    d.rectangle((0,58,63,61),fill=3)
    return im

def oven():
    im,d=picture(4,4,1)
    d.rectangle((1,1,62,62),fill=2,outline=0,width=2)
    d.rectangle((4,4,59,59),outline=3)
    for y in (8,32):
        d.rounded_rectangle((7,y,56,y+20),radius=3,fill=0,outline=1,width=2)
        for x in (10,26,42):
            d.ellipse((x,y+6,x+9,y+15),fill=3);d.line((x+3,y+8,x+6,y+6),fill=2)
        d.rectangle((22,y+21,41,y+23),fill=3)
    return im

def counter():
    im,d=picture(4,2,1)
    d.rectangle((0,0,63,31),fill=2,outline=0,width=2)
    d.rectangle((3,4,60,25),fill=1,outline=3)
    for x in (4,20,36,52):
        d.ellipse((x,8,x+9,20),fill=3);d.line((x+3,10,x+6,8),fill=2)
    d.rectangle((0,27,63,30),fill=2)
    return im

def utensils():
    im,d=picture(3,2,1)
    d.rectangle((0,3,47,5),fill=2)
    for x in (7,23,39):
        d.line((x,6,x,18),fill=2,width=2);d.ellipse((x-3,18,x+3,26),fill=2,outline=3)
    return im

def floor():
    im,d=picture(1,1,1)
    d.rectangle((0,0,15,2),fill=3);d.rectangle((0,3,15,6),fill=2)
    d.line((0,11,15,11),fill=0);d.line((7,12,7,15),fill=0)
    return im

def platform():
    im,d=picture(1,1,1)
    d.rectangle((0,0,15,2),fill=3);d.rectangle((0,3,15,5),fill=2)
    d.rectangle((0,6,15,8),fill=0);d.line((0,10,15,10),fill=2)
    return im

SCENES={
'S01':[(arch,2,1,2),(shelf,2,6,2),(shelf,2,11,2),(counter,2,6,7),(utensils,2,1,8)],
'S02':[(oven,1,1,2),(shelf,2,6,2),(counter,2,11,3),(utensils,2,7,7)]}

def build(source,blueprint,names=('S01','S02'),*,objects=True,art=True):
    if sha256(source).hexdigest()!=PAL_SHA or blueprint['stage']!='1-1':raise ValueError('Wrong source')
    if not names or len(set(names))!=len(names) or set(names)-SCENES.keys():raise ValueError('Unsupported room list')
    original=bytes(source);out=bytearray(source);base=CHR+PAGE*4096;stock=CHR+15*4096
    reserved={source[BLOCK+p*256+m] for p in range(4) for m in range(0xf0,0x100)}
    out[base:base+4096]=source[stock:stock+4096]
    free=iter(i for i in range(32,256) if i not in reserved)
    ids=iter(i for i in range(0x40,0xa0) if i!=0x93);tiles={};metas={}
    def register(im,pal,mid=None):
        key=(pal,im.tobytes())
        if mid is None:
            if key in metas:return metas[key]
            mid=next(ids);metas[key]=mid
        for p,(x,y) in enumerate(((0,0),(8,0),(0,8),(8,8))):
            data=tile_bytes(im.crop((x,y,x+8,y+8)))
            if data not in tiles:
                tid=next(free);tiles[data]=tid;out[base+16*tid:base+16*tid+16]=data
            out[BLOCK+p*256+mid]=tiles[data]
        a=BLOCK+0x400+mid//4;s=2*(mid%4);out[a]=(out[a]&~(3<<s))|(pal<<s)
        return mid
    if art:
        out[0xb9c5]=PAGE;out[PALETTE+8:PALETTE+16]=WARM
        register(wall(),2,0x93);register(floor(),3,0xd3);register(platform(),3,0xc0)
        top=register(molding(),2)
    rooms={s['id']:s['rows'] for s in blueprint['screens']};layout=bytearray(64);scroll=bytearray(64);enemies=[];prizes=[]
    for i,name in enumerate(names):
        rows=rooms[name]
        if len(rows)!=15 or any(len(row)!=16 for row in rows):raise ValueError('Bad geometry')
        grid=[0x93]*240
        if art:
            grid[:16]=[top]*16
            for draw,pal,x,y in SCENES[name]:
                im=draw();w,h=im.width//16,im.height//16
                if any(rows[gy][gx] in '#=~' for gy in range(y,y+h) for gx in range(x,x+w)):raise ValueError('Decor intersects terrain')
                for dy in range(h):
                    for dx in range(w):grid[(y+dy)*16+x+dx]=register(im.crop((dx*16,dy*16,dx*16+16,dy*16+16)),pal)
        for k,ch in enumerate(''.join(rows)):
            x,y=k%16,k//16
            if ch=='#':grid[k]=0xd3
            elif ch=='=':grid[k]=0xc0
            elif ch=='b':
                grid[k]=0x93
                if objects:prizes.append((i*16+x,0x40|y))
            elif ch=='e' and objects:enemies.append((i*16+x,0x20|y,39))
            elif ch=='~':raise ValueError('Pits require distinct cleared-cell art')
        n=5+i;hi=source[0x110+n-1];lo=source[0x10+n-1];p=16+(hi>>6)*16384+((hi&63)<<8)+lo
        out[p:p+240]=bytes(grid);layout[16+i]=n;scroll[16+i]=0x80 if i+1<len(names) else 0
    # Original prize entries, palettes and CHR pixels must survive bit-for-bit.
    if art:
        assert all(out[base+16*t:base+16*t+16]==original[stock+16*t:stock+16*t+16] for t in reserved)
        assert all(out[BLOCK+p*256+0xf0:BLOCK+p*256+0x100]==original[BLOCK+p*256+0xf0:BLOCK+p*256+0x100] for p in range(4))
        assert out[BLOCK+0x43c:BLOCK+0x440]==original[BLOCK+0x43c:BLOCK+0x440]
        assert out[PALETTE:PALETTE+8]==original[PALETTE:PALETTE+8]
    out[0xde7a:0xdeba]=layout;out[0xe0ba:0xe0fa]=scroll
    out[0xb9c7:0xb9cb]=bytes((0,2,24,208))
    start,end=0xff3e,0xfff0
    if source[start:end]!=b'\xff'*(end-start):raise ValueError('Occupied stream space')
    for field,records in ((15,sorted(enemies)),(13,sorted(prizes))):
        data=b''.join(bytes(r) for r in records)+b'\xff'
        if start+len(data)>end:raise ValueError('Streams exceed diagnostic space')
        out[0xb9c5+field:0xb9c7+field]=(start-0x4010).to_bytes(2,'little');out[start:start+len(data)]=data;start+=len(data)
    if not art:out[base:base+4096]=source[base:base+4096]
    return bytes(out),{'art_tiles':len(tiles),'decor_metatiles':len(metas),'reserved_tiles':len(reserved),'prizes':sorted(prizes),'enemies':sorted(enemies)}
