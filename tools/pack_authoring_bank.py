#!/usr/bin/env python3
"""Pack a semantic blueprint in one 16 KiB authoring bank, without ROM writes.
Data format is private project format, not a game engine format. No tile binding.
"""
import argparse
import json
from pathlib import Path
from compile_level_blueprint import compile_blueprint, reconstruct

BANK_SIZE=16384
MAGIC=b"GPB1"
MARKERS="PXbe*DC!"

def encode(src):
    bundle=compile_blueprint(src)
    screens=bundle["screens"]
    if len(screens)>64: raise ValueError("Too many screens")
    header=bytearray(MAGIC+bytes([len(screens)]))
    payload=bytearray()
    for screen in screens:
        sid=screen["id"].encode("ascii")
        if len(sid)!=3: raise ValueError("Expected three-character screen ID")
        markers=screen["markers"]
        if len(markers)>240: raise ValueError("Too many markers")
        data=bytes.fromhex(screen["terrain_hex"])+bytes([len(markers)])
        for marker in markers:
            data+=bytes([marker["y"]*16+marker["x"],MARKERS.index(marker["kind"])])
        header+=sid+len(payload).to_bytes(2,"little")+len(data).to_bytes(2,"little")
        payload+=data
    out=bytes(header+payload)
    if len(out)>BANK_SIZE: raise ValueError("Authoring bank exceeds capacity")
    return out

def decode(blob):
    if len(blob)>BANK_SIZE or blob[:4]!=MAGIC or len(blob)<5: raise ValueError("Invalid bundle")
    count=blob[4]
    if not 1<=count<=64 or len(blob)<5+7*count: raise ValueError("Invalid directory")
    base=5+7*count
    end=0
    screens=[]
    ids=set()
    for i in range(count):
        rec=blob[5+i*7:12+i*7]
        sid=rec[:3].decode("ascii")
        start=int.from_bytes(rec[3:5],"little")
        size=int.from_bytes(rec[5:7],"little")
        if sid in ids or start!=end or size<241 or base+start+size>len(blob): raise ValueError("Invalid record")
        ids.add(sid)
        data=blob[base+start:base+start+size]
        n=data[240]
        if len(data)!=241+2*n: raise ValueError("Invalid markers")
        markers=[]
        for j in range(n):
            pos,kind=data[241+2*j:243+2*j]
            if pos>=240 or kind>=len(MARKERS): raise ValueError("Invalid marker")
            markers.append({"x":pos%16,"y":pos//16,"kind":MARKERS[kind]})
        screens.append({"id":sid,"terrain_hex":data[:240].hex(),"markers":markers})
        end=start+size
    if base+end!=len(blob): raise ValueError("Unexpected trailing bytes")
    return {"screens":screens}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("blueprint",type=Path)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    src=json.loads(a.blueprint.read_text(encoding="utf-8"))
    blob=encode(src)
    assert reconstruct(decode(blob))=={s["id"]:s["rows"] for s in src["screens"]}
    for bad in (blob[:-1],blob+b"\x00",b"WRONG"):
        try: decode(bad)
        except ValueError: pass
        else: raise AssertionError("Invalid bank accepted")
    if a.out:
        if a.out.suffix!=".bin" or a.out.exists(): raise ValueError("Choose new .bin output")
        with a.out.open("xb") as f: f.write(blob)
    print("PASS:",src["stage"],len(blob),"bytes of",BANK_SIZE,"authoring bank; all cells roundtripped; NOT ROM runtime data")
if __name__=="__main__":
    main()
