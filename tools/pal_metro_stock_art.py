"""Private stock PAL metro and express room recipes; no release allocation."""
from hashlib import sha256
from pal_bakery_art_v2 import make_room as diagnostic_room
SHA='317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da'
PALETTES={'3-1':bytes.fromhex('0f0010200f0111210f0717270f081828'), '3-2':bytes.fromhex('0f0010200f0616260f0111210f081828')}
# Original metatile IDs only. Upper-wall motifs avoid the jump corridor.
MOTIFS={'window':((0x40,0x42,0x43),(0x44,0x45,0x48)), 'vent':((0x4d,0x4e,0x4f),(0x50,0x51,0x52)), 'door':((0x63,0x64),(0x63,0x65),(0x67,0x68)), 'pipe':((0x6e,0x6f,0x70),(0x81,0x82,0x6d)), 'panel':((0x58,0x59,0x5b),(0x5c,0x5d,0x5a))}
SCENES={'3-1':[
 [('door',2,3),('vent',10,2)], [('window',2,3),('window',10,3)], [('door',1,3),('window',6,3),('door',13,3)], [('pipe',2,2),('vent',9,4)], [('window',3,2),('panel',11,4)], [('pipe',1,3),('panel',6,2),('vent',12,3)], [('window',2,3),('window',7,3),('door',13,3)], [('door',6,3),('panel',11,2)], [('window',4,3),('vent',11,2)]], '3-2':[
 [('door',2,3),('window',8,3)], [('panel',2,3),('vent',11,2)], [('door',1,3),('door',13,3)], [('window',2,3),('window',7,3),('window',12,3)], [('window',2,3),('panel',9,3)], [('pipe',2,2),('panel',10,3)], [('vent',3,3),('vent',10,3)], [('window',2,3),('door',12,3)], [('panel',2,2),('window',10,3)], [('door',3,3),('window',10,3)], [('vent',4,2),('panel',10,3)]]}
def compile_art(source, blueprint):
    if sha256(source).hexdigest()!=SHA: raise ValueError('Wrong PAL ROM')
    stage=blueprint['stage']; scenes=SCENES[stage]; rooms=blueprint['screens']
    if len(rooms)!=len(scenes): raise ValueError('Room count mismatch')
    pages={}
    for room,props in zip(rooms,scenes):
        rows=room['rows']; page=bytearray({'#':0xd3,'=':0xc0}.get(c,0x93) for row in rows for c in row)
        for motif,x,y in props:
            for dy,line in enumerate(MOTIFS[motif]):
                for dx,m in enumerate(line):
                    xx=x+dx; yy=y+dy
                    if rows[yy][xx]=='.': page[yy*16+xx]=m
        pages[room['id']]=bytes(page)
    cart=bytearray(source); cart[0xf12e:0xf13e]=PALETTES[stage]
    return bytes(cart),pages,{'stage':stage,'config_offset':0xb9c5,'chr_page':15,'palette':PALETTES[stage].hex(),'dimensions':[16,15],'ids':sorted(set().union(*(set(p) for p in pages.values()))),'classes':{'solid':0xd3,'one_way':0xc0,'empty_hazard_diagnostic':0x93},'new_chr':0,'scope':'isolated diagnostic; runtime and actor profile pending'}
def make_room(source,blueprint,name,art=True,compiled=None):
    return diagnostic_room(source,blueprint,name,art,compiled or compile_art(source,blueprint))
