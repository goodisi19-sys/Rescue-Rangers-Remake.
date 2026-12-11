#!/usr/bin/env python3
"""ROM-free composition preview, not an emulator screenshot."""
import json
from pathlib import Path
from html import escape
import argparse

ROOT = Path(__file__).resolve().parents[1]
def render():
    blueprint = json.loads((ROOT/"design/blueprints/1-1-bakery.json").read_text())
    decor = json.loads((ROOT/"design/bakery_background_layout.json").read_text())
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="840" height="1380" viewBox="0 0 840 1380">']
    def rect(x,y,w,h,c):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>')
    rect(0,0,840,1380,"#241a17")
    for i,s in enumerate(blueprint["screens"]):
        ox=12+(i%3)*276; oy=30+(i//3)*338
        out.append(f'<text x="{ox}" y="{oy-8}" fill="#f3d19a" font-size="12">{escape(s["id"]+" "+s["name"])}</text>')
        rect(ox,oy,256,240,"#75452d")
        for y in range(0,240,16):
            rect(ox,oy+y,256,1,"#613a29")
            for x in range((y//16%2)*16,256,32):
                rect(ox+x,oy+y,1,16,"#613a29")
        for m in decor["screens"][s["id"]]:
            x=ox+m["x"]*16; y=oy+m["y"]*16; w=m["w"]*16; h=m["h"]*16
            kind=m["motif"]
            rect(x,y,w,h,"#472b23")
            if "shelf" in kind or "rack" in kind:
                for yy in range(y+12,y+h,16):
                    rect(x,yy,w,3,"#a66b36")
                    for xx in range(x+4,x+w-7,13):
                        rect(xx,yy-7,8,7,"#d6a05d")
            elif kind=="oven":
                rect(x+4,y+4,w-8,h-8,"#a66b36")
                rect(x+12,y+h//2,w-24,h//3,"#301c17")
                rect(x+16,y+h//2+8,w-32,8,"#edb969")
            elif kind=="window":
                rect(x+4,y+4,w-8,h-8,"#343044")
                rect(x+w//2-2,y,4,h,"#a66b36")
            else:
                rect(x+3,y+3,w-6,h-6,"#95603a")
            out.append(f'<text x="{x+3}" y="{y+10}" fill="#f3d19a" font-size="8">{escape(kind)}</text>')
        for y,row in enumerate(s["rows"]):
            for x,c in enumerate(row):
                if c in "#=~":
                    rect(ox+x*16,oy+y*16,16,16 if c!="=" else 5,{"#":"#b07b42","=":"#e0b274","~":"#d45a2e"}[c])
                elif c!=".":
                    out.append(f'<text x="{ox+x*16+3}" y="{oy+y*16+12}" fill="white" font-size="12">{escape(c)}</text>')
    out.append("</svg>")
    return "\n".join(out)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path)
    p.parse_args().out.write_text(render(),encoding="utf-8")
