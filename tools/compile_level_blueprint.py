#!/usr/bin/env python3
"""Allocate isolated design-screen data in a separate authoring bundle.
This is not a ROM patch. Runtime placement, collision and object IDs remain unverified.
"""
import argparse
import json
from pathlib import Path
from validate_blueprints import validate

# Geometry and objects are deliberately separate. These are authoring IDs,
# NOT the original game's metatile or object IDs.
TERRAIN={".":0,"#":1,"=":2,"~":3}
MARKERS={"P","X","b","e","*","D","C","!"}

def compile_blueprint(data):
    validate(data)
    screens=[]
    for screen in data["screens"]:
        tiles=[]
        objects=[]
        for y,row in enumerate(screen["rows"]):
            for x,ch in enumerate(row):
                if ch in TERRAIN:
                    tiles.append(TERRAIN[ch])
                elif ch in MARKERS:
                    tiles.append(TERRAIN["."])
                    objects.append({"x":x,"y":y,"kind":ch})
                else:
                    raise ValueError("No semantic encoding: "+ch)
        if len(tiles)!=240:
            raise ValueError("Invalid screen length")
        screens.append({"id":screen["id"],"role":screen["role"],
                        "terrain_hex":bytes(tiles).hex(),"markers":objects})
    return {"schema":1,"kind":"unbound_authoring_bundle",
            "stage":data["stage"],"status":"not_runtime_data",
            "dimensions":data["dimensions"],"terrain_codes":TERRAIN,
            "screens":screens,"links":data["links"],"exitTo":data["exitTo"]}

def reconstruct(bundle):
    result={}
    inverse={v:k for k,v in TERRAIN.items()}
    for screen in bundle["screens"]:
        a=[inverse[v] for v in bytes.fromhex(screen["terrain_hex"])]
        if len(a)!=240: raise ValueError("Invalid terrain")
        for marker in screen["markers"]:
            x,y,k=marker["x"],marker["y"],marker["kind"]
            if not (0<=x<16 and 0<=y<15) or k not in MARKERS or a[y*16+x]!=".":
                raise ValueError("Invalid marker")
            a[y*16+x]=k
        result[screen["id"]]=["".join(a[i:i+16]) for i in range(0,240,16)]
    return result

def verify_roundtrip(src,bundle):
    if reconstruct(bundle)!={s["id"]:s["rows"] for s in src["screens"]}:
        raise AssertionError("Authoring bundle changed geometry or markers")
    if bundle["links"]!=src["links"] or bundle["exitTo"]!=src["exitTo"]:
        raise AssertionError("Authoring bundle changed route")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blueprint",type=Path)
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    src=json.loads(args.blueprint.read_text(encoding="utf-8"))
    bundle=compile_blueprint(src)
    verify_roundtrip(src,bundle)
    if args.out:
        if args.out.resolve()==args.blueprint.resolve() or args.out.suffix!=".json":
            raise ValueError("Use a separate JSON output")
        args.out.write_text(json.dumps(bundle,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("PASS:",bundle["stage"],len(bundle["screens"]),"screens",
          sum(len(s["markers"]) for s in bundle["screens"]),"semantic markers,",
          240*len(bundle["screens"]),"terrain bytes; exact roundtrip; NOT ROM data")
if __name__=="__main__":
    main()
