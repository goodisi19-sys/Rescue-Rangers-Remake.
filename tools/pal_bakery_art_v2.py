"""Hand-composed ten-room Bakery artwork, private diagnostic only."""
from PIL import Image, ImageDraw
from hashlib import sha256
from pal_bakery_art import BG_PAGE, tile_bytes, FONT
PAL_SHA = "317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da"

PALETTE = bytes([15,1,17,33, 15,7,23,39, 15,6,22,54, 15,0,16,32])
# All motifs align to 16px NES attribute cells, with stock sprite CHR untouched.
def canvas(w,h,fill=0):
    im=Image.new('L',(16*w,16*h),fill)
    return im,ImageDraw.Draw(im)

def backdrop(kind):
    im,d=canvas(1,1,1)
    if kind=='brick':
        d.line((0,15,15,15),fill=0); d.line((7,0,7,14),fill=0)
        d.line((0,0,6,0),fill=1); d.line((8,0,15,0),fill=1)
    elif kind=='panel':
        d.line((15,0,15,15),fill=0);d.line((0,15,15,15),fill=0);d.line((14,2,14,13),fill=1)
    elif kind=='dark':
        d.line((0,15,15,15),fill=0);d.line((15,0,15,15),fill=0)
    return im

def window():
    im,d=canvas(3,3,1)
    d.rounded_rectangle((1,1,46,46),7,fill=2,outline=0,width=2)
    d.rounded_rectangle((5,5,42,41),4,fill=0,outline=3,width=1)
    d.rectangle((6,16,41,40),fill=1)
    d.ellipse((30,8,39,17),fill=3); d.ellipse((34,6,42,14),fill=0)
    for p in [(12,9),(20,13),(10,22),(35,25)]:d.point(p,fill=3)
    for x,y,w in [(6,29,9),(15,34,8),(26,26,10),(36,33,6)]:
        d.rectangle((x,y,x+w-1,41),fill=0);d.line((x,y,x+w-1,y),fill=2)
        d.point((x+3,y+3),fill=3)
    d.rectangle((22,5,25,42),fill=2);d.line((22,5,22,42),fill=3)
    d.rectangle((5,22,42,25),fill=2);d.line((5,22,42,22),fill=3)
    d.rectangle((0,44,47,46),fill=3)
    return im

def sign():
    im,d=canvas(4,1,1)
    d.rounded_rectangle((1,0,62,15),4,fill=0,outline=3,width=1)
    for j,c in enumerate('BAKERY'):
        for y,r in enumerate(FONT[c]):
            for x,v in enumerate(r):
                if v=='1':d.point((14+j*6+x,4+y),fill=3)
    for x in (8,55):
        d.line((x,4,x,11),fill=2);d.line((x-2,6,x+2,8),fill=2)
    return im

def shelf():
    im,d=canvas(3,2,0)
    for y in (0,16):
        d.rectangle((0,y,47,y+15),outline=2)
        for x in (3,19,35):
            d.ellipse((x,y+4,x+10,y+11),fill=2,outline=3)
            d.line((x+3,y+7,x+6,y+5),fill=3)
        d.rectangle((0,y+12,47,y+14),fill=2);d.line((0,y+12,47,y+12),fill=3)
    return im

def oven():
    im,d=canvas(3,3,1)
    d.rectangle((0,0,47,47),fill=2,outline=0,width=2)
    d.rectangle((3,3,44,44),outline=3)
    d.rectangle((6,8,41,28),fill=0,outline=3,width=2)
    d.rectangle((9,13,38,25),fill=1)
    for x in (10,20,30):
        d.ellipse((x,17,x+7,24),fill=2);d.line((x+2,19,x+4,17),fill=3)
    d.rectangle((15,30,32,32),fill=3);d.rectangle((6,36,41,41),fill=0)
    for x in (9,17,33):d.rectangle((x,37,x+3,39),fill=3)
    return im

def cabinet():
    im,d=canvas(3,3,1)
    d.rectangle((1,1,46,46),fill=2,outline=0,width=2)
    d.rectangle((4,4,43,43),outline=3)
    for x in (5,25):
        d.rectangle((x,6,x+17,28),fill=1,outline=0,width=2)
        d.line((x+2,8,x+15,8),fill=3);d.rectangle((x+11,17,x+13,20),fill=3)
    d.rectangle((5,31,42,40),fill=1,outline=0);d.line((17,34,30,34),fill=3)
    return im

def vent():
    im,d=canvas(3,2,1)
    d.rectangle((1,1,46,30),fill=2,outline=0,width=2)
    d.rectangle((4,4,43,27),outline=3)
    for y in range(7,25,4):d.rectangle((7,y,40,y+1),fill=0)
    for x,y in [(3,3),(44,3),(3,28),(44,28)]:d.point((x,y),fill=3)
    return im

def sack():
    im,d=canvas(2,2,1)
    d.polygon([(10,3),(22,3),(20,7),(27,13),(29,27),(25,30),(6,30),(3,26),(5,13),(12,7)],fill=2,outline=0)
    d.line((10,3,22,3),fill=3);d.line((8,13,12,9),fill=3)
    d.rectangle((9,17,23,22),fill=0);d.line((12,19,20,19),fill=3)
    return im

def door():
    im,d=canvas(2,3,1)
    d.rounded_rectangle((0,0,31,47),6,fill=2,outline=0,width=2)
    d.rounded_rectangle((5,5,26,47),4,fill=0)
    d.rectangle((7,9,24,46),fill=1);d.rectangle((20,27,22,30),fill=3)
    d.rectangle((0,44,31,47),fill=3)
    return im

def worktop():
    im,d=canvas(1,1,1)
    d.rectangle((0,0,15,2),fill=3);d.rectangle((0,3,15,5),fill=2)
    d.rectangle((0,6,15,15),fill=0);d.line((2,7,13,7),fill=1)
    return im

def floor():
    im,d=canvas(1,1,1)
    d.rectangle((0,0,15,2),fill=3);d.rectangle((0,3,15,5),fill=2)
    d.line((0,10,15,10),fill=0);d.line((7,11,7,15),fill=0)
    return im

# Explicit compositions. Nothing copied from another stock room.
SCENES={
'S01':('panel', [('window',0,1,2),('sign',1,6,1),('shelf',1,11,5),('cabinet',1,5,6)]),
'S02':('panel', [('cabinet',1,1,3),('oven',2,6,2),('shelf',1,11,5),('sack',3,1,9)]),
'S03':('brick', [('window',0,1,1),('sack',3,2,7),('sack',3,5,7),('door',1,12,5)]),
'S04':('brick', [('oven',2,1,4),('oven',2,6,4),('oven',2,11,4),('vent',3,6,1)]),
'S05':('dark', [('vent',3,1,1),('oven',2,2,4),('oven',2,10,4),('shelf',1,6,6)]),
'S06':('panel', [('window',0,1,2),('cabinet',1,6,3),('shelf',1,11,3),('sack',3,12,8)]),
'S07':('dark', [('vent',3,1,2),('vent',3,6,2),('vent',3,11,2),('oven',2,1,6),('oven',2,12,6)]),
'S08':('brick', [('cabinet',1,1,2),('shelf',1,6,3),('cabinet',1,11,2),('sack',3,5,7)]),
'S09':('dark', [('vent',3,2,2),('sack',3,2,8),('cabinet',1,7,3),('door',1,12,9)]),
'B01':('panel', [('shelf',1,1,1),('shelf',1,6,1),('shelf',1,11,1),('cabinet',1,1,6),('sack',3,13,8),('door',1,1,10)])}
MOTIFS={f.__name__:f for f in (window,sign,shelf,oven,cabinet,vent,sack,door)}

def trim(kind):
    im,d=canvas(1,1,1)
    if kind=='top':
        d.rectangle((0,0,15,5),fill=0);d.line((0,5,15,5),fill=2);d.line((0,7,15,7),fill=3)
    elif kind=='rail':
        d.rectangle((0,0,15,3),fill=2);d.line((0,0,15,0),fill=3);d.line((0,4,15,4),fill=0)
        d.line((15,5,15,15),fill=0)
    elif kind=='plinth':
        d.rectangle((0,0,15,15),fill=0);d.line((0,1,15,1),fill=2);d.line((0,12,15,12),fill=1)
    elif kind=='pipe':
        d.rectangle((0,4,15,11),fill=2);d.line((0,4,15,4),fill=3);d.line((0,11,15,11),fill=0);d.line((7,4,7,11),fill=1)
    elif kind=='leg':
        d.rectangle((4,0,11,15),fill=2);d.line((4,0,4,15),fill=3);d.line((11,0,11,15),fill=0)
    return im

def compile_art(source,blueprint):
    if sha256(source).hexdigest()!=PAL_SHA or blueprint['stage']!='1-1':raise ValueError('Wrong PAL source or stage')
    cart=bytearray(source);start=16+8*16384;off=start+BG_PAGE*4096;block=0xc010
    cart[off:off+4096]=source[start+15*4096:start+16*4096]
    cart[0xb9c5]=BG_PAGE;cart[0xf12e:0xf13e]=PALETTE
    tiles={};metas={};free=iter(i for i in range(0x60,0xa0) if i!=0x93)
    def register(im,pal,mid=None):
        key=(pal,im.tobytes())
        if mid is None and key in metas:return metas[key]
        if mid is None:
            mid=next(free);metas[key]=mid
        for plane,(x,y) in enumerate(((0,0),(8,0),(0,8),(8,8))):
            p=tile_bytes(im.crop((x,y,x+8,y+8)))
            if p not in tiles:
                tid=32+len(tiles)
                if tid>=224:raise ValueError('Art tile budget exceeded')
                tiles[p]=tid;cart[off+16*tid:off+16*tid+16]=p
            cart[block+256*plane+mid]=tiles[p]
        a=block+0x400+mid//4;s=2*(mid%4)
        cart[a]=(cart[a]&~(3<<s))|(pal<<s)
        return mid
    walls={'brick':register(backdrop('brick'),1),'panel':register(backdrop('panel'),1),'dark':register(backdrop('dark'),0)}
    register(worktop(),1,0xc0);register(floor(),1,0xd3)
    trim_ids={k:register(trim(k),1) for k in ('top','rail','plinth','leg')}
    pipe_id=register(trim('pipe'),3)
    pit_id=register(Image.new('L',(16,16),0),3,0x93)
    pages={}
    for screen in blueprint['screens']:
        name=screen['id'];rows=screen['rows'];raw=''.join(rows)
        if len(rows)!=15 or any(len(row)!=16 for row in rows):raise ValueError('Bad geometry')
        kind,objects=SCENES[name];grid=[walls[kind]]*240
        for x in range(16):
            grid[x]=trim_ids['top']
            if kind=='dark':grid[16*4+x]=pipe_id
            else:grid[16*10+x]=trim_ids['rail']
            if rows[12][x]=='.':grid[16*12+x]=trim_ids['plinth']
        # Join industrial ovens and cabinets to the architecture instead of floating pictures.
        for motif,pal,x,y in objects:
            if motif in ('oven','cabinet'):
                for col in (x,x+2):
                    for row in range(y+3,min(11,13)):
                        if rows[row][col]=='.':grid[row*16+col]=trim_ids['leg']
        for motif,pal,x,y in objects:
            im=MOTIFS[motif]();w,h=im.width//16,im.height//16
            if x+w>16 or y+h>15:raise ValueError('Motif out of bounds')
            if any(rows[gy][gx] in '#=~' for gy in range(y,y+h) for gx in range(x,x+w)):raise ValueError(f'{name}: motif {motif} intersects terrain')
            for dy in range(h):
                for dx in range(w):
                    grid[(y+dy)*16+x+dx]=register(im.crop((16*dx,16*dy,16*(dx+1),16*(dy+1))),pal)
        for k,ch in enumerate(raw):
            if ch=='#':grid[k]=0xd3
            elif ch=='=':grid[k]=0xc0
            elif ch=='~':grid[k]=pit_id
        if any((v==0xd3)!=(ch=='#') or (v==0xc0)!=(ch=='=') for v,ch in zip(grid,raw)):raise ValueError('Terrain changed')
        pages[name]=bytes(grid)
    if set(pages)!=set(SCENES):raise ValueError('Missing authored rooms')
    return bytes(cart),pages,{'metatiles':len(metas)+3,'tiles':len(tiles)}

def make_room(source,blueprint,name,art=True,compiled=None):
    base,pages,_=compiled or compile_art(source,blueprint)
    cart=bytearray(base if art else source);screen=next(s for s in blueprint['screens'] if s['id']==name);rows=screen['rows']
    page=pages[name] if art else bytes({'#':0xd3,'=':0xc0}.get(ch,0x93) for row in rows for ch in row)
    lo,hi=source[20],source[276];offset=16+(hi>>6)*0x4000+((hi&63)<<8)+lo
    cart[offset:offset+240]=page
    layout=bytearray(64);layout[16]=5;cart[0xde7a:0xdeba]=layout;cart[0xe0ba:0xe0fa]=bytes(64)
    spawn=next(((x*16+8,(y+1)*16) for y,row in enumerate(rows) for x,ch in enumerate(row) if ch=='P'),None)
    if spawn is None:
        spawn=next((x*16+8,y*16) for y in range(13,1,-1) for x in range(1,15) if rows[y][x] in '#=' and rows[y-1][x] not in '#=~' and rows[y-2][x] not in '#=~')
    if source[0xff3e:0xff40]!=b'\xff\xff':raise ValueError('Occupied stream space')
    c=0xb9c5;cart[c+2:c+6]=bytes((0,2,*spawn));cart[c+13:c+15]=(0xff3f-0x4010).to_bytes(2,'little');cart[c+15:c+17]=(0xff3e-0x4010).to_bytes(2,'little');cart[c+19]=3
    return bytes(cart)
