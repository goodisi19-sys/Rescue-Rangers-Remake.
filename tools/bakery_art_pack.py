#!/usr/bin/env python3
"""Compile original indexed bakery motifs into NES 2bpp CHR and metatiles."""
import argparse, json
from pathlib import Path

def encode(tile):
    out=bytearray()
    for plane in (0,1):
        for row in tile:
            v=0
            for x,p in enumerate(row): v |= ((p >> plane) & 1) << (7-x)
            out.append(v)
    return bytes(out)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--source',default='art/bakery/source/pixels.json'); ap.add_argument('--out',default='art/bakery/build'); a=ap.parse_args()
    src=json.loads(Path(a.source).read_text()); out=Path(a.out); out.mkdir(parents=True,exist_ok=True)
    motifs=src['motifs']; chr_data=bytearray(); index={}
    for name,tile in motifs.items(): index[name]=len(chr_data)//16; chr_data.extend(encode(tile))
    (out/'bakery.chr').write_bytes(chr_data)
    metatiles={name:{'tiles':[index[name]]*4,'palette':max(max(row) for row in tile)//4} for name,tile in motifs.items()}
    (out/'metatiles.json').write_text(json.dumps({'format':'nes-2x2-tiles','metatiles':metatiles},indent=2)+'\n')
    (out/'palette.json').write_text(json.dumps({'nes_palette_indices':list(range(16)),'colors':src['palette']},indent=2)+'\n')
    print(f'compiled {len(motifs)} motifs, {len(chr_data)//16} CHR tiles')
if __name__=='__main__': main()
