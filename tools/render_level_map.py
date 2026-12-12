#!/usr/bin/env python3
"""Headless preview renderer for compiled NES art packs.

This is a review render, not an emulator capture: it uses the generated CHR,
metatile manifest and palette, then overlays the semantic collision blueprint.
"""
import argparse, json
from pathlib import Path
from PIL import Image, ImageDraw

def rgb(hex_color): return tuple(int(hex_color[i:i+2],16) for i in (1,3,5))

def load_chr(path):
    raw=Path(path).read_bytes(); tiles=[]
    for off in range(0,len(raw),16):
        t=Image.new('RGB',(8,8)); px=t.load()
        for y in range(8):
            for x in range(8):
                p=((raw[off+y]>>(7-x))&1)|(((raw[off+8+y]>>(7-x))&1)<<1)
                px[x,y]=p
        tiles.append(t)
    return tiles

def render(blueprint_path, chr_path, palette_path, metatiles_path, out_path):
    bp=json.loads(Path(blueprint_path).read_text()); pal=json.loads(Path(palette_path).read_text())['colors']; colors=[rgb(c) for c in pal]
    tiles=load_chr(chr_path); meta=json.loads(Path(metatiles_path).read_text())['metatiles']; names=list(meta)
    screens=bp['screens']; cell=16; sw,sh=16*cell,15*cell; canvas=Image.new('RGB',(sw*len(screens),sh),colors[0]); d=ImageDraw.Draw(canvas)
    for si,screen in enumerate(screens):
        ox=si*sw; role=screen.get('role','section')
        # Location-specific night gradient keeps the bakery from reading as a flat restaurant wall.
        top=colors[(si*3+1)%16]; bottom=colors[(si*3+5)%16]
        for y in range(sh):
            q=y/max(1,sh-1); c=tuple(int(top[k]*(1-q)+bottom[k]*q) for k in range(3)); d.line((ox,y,ox+sw,y),fill=c)
        # authored architectural rhythm: each screen gets a different structural
        # language, while the semantic blueprint remains the sole collision input.
        if si % 3 == 0:  # window bays / masonry
            for yy in range(24, 160, 24):
                d.line((ox, yy, ox+sw-1, yy), fill=colors[(si+8)%16], width=2)
                for xx in range((yy//24 % 2)*24, sw, 48): d.line((ox+xx, yy-24, ox+xx, yy), fill=colors[(si+9)%16], width=2)
            for xx in (24, 96, 168):
                d.rectangle((ox+xx, 36, ox+xx+32, 84), outline=colors[3], width=3)
                d.line((ox+xx+16,36,ox+xx+16,84), fill=colors[4], width=2)
        elif si % 3 == 1:  # timber beams / production room
            for yy in (32, 112, 176): d.rectangle((ox,yy,ox+sw-1,yy+5),fill=colors[(si+10)%16])
            for xx in (40, 136, 232): d.polygon([(ox+xx,20),(ox+xx+7,20),(ox+xx-12,176),(ox+xx-19,176)],fill=colors[(si+11)%16])
            d.rectangle((ox+176,72,ox+232,152),outline=colors[5],width=4)
            d.rectangle((ox+184,84,ox+224,136),fill=colors[7],outline=colors[6],width=3)
        else:  # cool cellar-like ventilation and pipework
            for yy in (40, 88, 136): d.line((ox,yy,ox+sw-1,yy),fill=colors[(si+2)%16],width=3)
            for xx in (32, 128, 224):
                d.line((ox+xx,20,ox+xx,168),fill=colors[8],width=6)
                d.ellipse((ox+xx-8,28,ox+xx+8,44),outline=colors[10],width=3)
        rows=screen['rows']
        for y,row in enumerate(rows):
            for x,ch in enumerate(row):
                if ch in '#~':
                    col=colors[9 if ch=='#' else 12]; d.rectangle((ox+x*cell,y*cell,ox+(x+1)*cell-1,(y+1)*cell-1),fill=col)
                    if ch=='#': d.line((ox+x*cell,y*cell,ox+(x+1)*cell-1,y*cell),fill=colors[10],width=2)
                elif ch=='=':
                    d.rectangle((ox+x*cell,y*cell+4,ox+(x+1)*cell-1,y*cell+11),fill=colors[8]); d.line((ox+x*cell,y*cell+4,ox+(x+1)*cell-1,y*cell+4),fill=colors[15],width=2)
                elif ch in 'b*e':
                    col={'b':colors[10],'*':colors[15],'e':colors[12]}[ch]; d.rectangle((ox+x*cell+3,y*cell+3,ox+x*cell+12,y*cell+12),fill=col,outline=colors[0])
        # Compiled motif samples: four distinct authoring tiles per screen.
        for j,name in enumerate(names):
            tile=tiles[meta[name]['tiles'][0]]; tile=tile.resize((cell,cell),Image.Resampling.NEAREST)
            px=ox+((j*5+2)%14)*cell; py=((j*3+1)%7)*cell
            canvas.paste(tile,(px,py))
        d.text((ox+4,4),f"{screen['id']}  {screen['name']}",fill=colors[11])
    out=Path(out_path); out.parent.mkdir(parents=True,exist_ok=True); canvas.save(out)
    print(f'wrote {out} ({canvas.width}x{canvas.height})')
    return canvas

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--blueprint',required=True); ap.add_argument('--chr',required=True); ap.add_argument('--palette',required=True); ap.add_argument('--metatiles',required=True); ap.add_argument('--out',required=True); a=ap.parse_args()
    render(a.blueprint,a.chr,a.palette,a.metatiles,a.out)
if __name__=='__main__': main()
