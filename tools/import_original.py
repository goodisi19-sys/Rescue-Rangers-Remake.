#!/usr/bin/env python3
"""Reproduce the two playable characters' captured NES metasprites.
Offline research tool only; the user supplies their ROM. No NES runtime in Android.
Requires Python 3 standard library only. Exact European ROM revision required.
"""
import argparse
import hashlib
import struct
import zlib
from pathlib import Path

ROM_SHA = "317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da"
# (width, height, ordered OAM parts: x, y, tile, attributes, expected RGBA SHA256)
FRAMES = {
    "chip_00": (17,24,[(9,0,2,64),(9,8,6,64),(1,0,4,64),(1,8,8,64),(8,8,0,65),(8,16,10,64),(0,16,12,64)],"8ce88242b4acd83734ee6d641cb16eba64d00afcfa0c7775df6b7897f03dff2f"),
    "chip_01": (21,24,[(13,8,14,64),(5,8,16,64),(12,0,2,64),(4,0,4,64),(11,8,0,65),(8,16,18,64),(0,16,20,64)],"6613d6b306199fe0f9d4fe1758d23b2d7ac86fe9b9921cae34ed101ee8d3838e"),
    "chip_02": (21,32,[(13,8,14,64),(5,8,22,64),(12,0,2,64),(4,0,4,64),(11,8,0,65),(8,16,24,64),(0,16,26,64),(1,24,28,64)],"18ebaa448b917e133bc919539f44e4472d490f3571d4133035afb8066ee88f8c"),
    "chip_03": (21,24,[(12,0,2,64),(4,0,4,64),(13,8,14,64),(11,8,0,65),(10,16,3,64),(2,16,5,64),(8,8,30,64),(0,8,1,64)],"2e8d3cd25488a099c87eeeee83375979b1e537bc93f50be625affc07d49b61b2"),
    "chip_04": (25,24,[(17,8,17,64),(9,8,19,64),(1,8,21,64),(12,0,2,64),(4,0,4,64),(0,0,15,64),(11,8,13,65),(9,16,23,64),(1,16,25,64)],"230908f693797a05d1ed3b265103c7faf9521e3d2f500b5f16e8af8623df5f10"),
    "dale_00": (17,24,[(8,0,48,64),(8,8,0,65),(8,16,86,64),(9,8,82,64),(1,8,84,64),(0,0,80,64),(0,16,88,64)],"677ea089cd01882c6a34429d226ea314d6d433e073c4af8ec34f5de193aad29f"),
    "dale_01": (21,24,[(11,0,48,64),(11,8,0,65),(13,8,90,64),(5,8,92,64),(8,16,65,64),(0,16,67,64),(3,0,80,64)],"2110c798ea5824582be767f1c3221d44c656ed4887ca7e056c9f169eefc93bc7"),
    "dale_02": (21,32,[(11,0,48,64),(11,8,0,65),(13,8,90,64),(5,8,69,64),(8,16,71,64),(0,16,26,64),(3,0,80,64),(1,24,28,64)],"4b8269c83d3dd9a07f6c2300514a76f5abb86e7ec6dc35aefd8cd27a662f99e0"),
    "dale_03": (21,24,[(11,0,48,64),(11,8,0,65),(3,0,80,64),(13,8,90,64),(10,16,77,64),(2,16,79,64),(8,8,73,64),(0,8,75,64)],"2ccb3577d0075182f2bcb1ebce8cdc1f9c6235571fa5642ff19fdd92d17114cb"),
    "dale_04": (20,24,[(11,0,87,64),(11,8,13,65),(3,0,80,64),(0,0,15,64),(12,8,89,64),(9,8,91,64),(9,16,95,64),(1,8,93,64),(1,16,96,64)],"31c7df179cb0751751f1353d8e1ffa3f4d2a5326c9e6a5cfe12033b1336a4cc9"),
}
# Observed first-stage sprite palettes, RGB approximation of the original NES output.
PALETTES = [
    ["000000","000000","ECE891","B53120"],
    ["000000","000000","FFFFFF","ADADAD"],
    ["000000","000000","ECE891","FE8170"],
    ["000000","000000","FFFFFF","64B0FF"],
]

def load_chr(path):
    b = Path(path).read_bytes()
    if hashlib.sha256(b).hexdigest() != ROM_SHA:
        raise ValueError("Unsupported ROM revision: expected the verified European file")
    if b[:4] != b"NES\x1a" or (b[6] >> 4 | b[7] & 0xf0) != 1:
        raise ValueError("Expected iNES MMC1")
    start = 16 + (512 if b[6] & 4 else 0) + b[4] * 16384
    return b[start:start+b[5]*8192]

def compose(chr_data, w, h, parts):
    rgba = bytearray(w*h*4)
    for dx,dy,t,attr in reversed(parts):
        tile = chr_data[t*16:t*16+16]
        palette = PALETTES[attr&3]
        for y in range(8):
            row = 7-y if attr&128 else y
            for x in range(8):
                bit = x if attr&64 else 7-x
                value = ((tile[row]>>bit)&1) | (((tile[row+8]>>bit)&1)<<1)
                if value:
                    i = ((dy+y)*w+dx+x)*4
                    rgba[i:i+4] = bytes.fromhex(palette[value]) + b"\xff"
    return bytes(rgba)

def png(w,h,rgba):
    def chunk(t,b):
        return struct.pack(">I",len(b))+t+b+struct.pack(">I",zlib.crc32(t+b)&0xffffffff)
    rows = b"".join(b"\0"+rgba[y*w*4:(y+1)*w*4] for y in range(h))
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(rows,9))+chunk(b"IEND",b"")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("--out",type=Path,default=Path("local_original_art"))
    args=parser.parse_args()
    data=load_chr(args.rom)
    # Verify all frames before writing any file.
    frames=[]
    for name,(w,h,parts,expected) in FRAMES.items():
        rgba=compose(data,w,h,parts)
        actual=hashlib.sha256(rgba).hexdigest()
        if actual!=expected:
            raise RuntimeError(f"{name}: RGBA mismatch {actual}")
        frames.append((name,png(w,h,rgba)))
    args.out.mkdir(parents=True,exist_ok=True)
    for name,p in frames:
        (args.out/(name+".png")).write_bytes(p)
        print("PASS",name)
    print("All 10 original frames verified. These are art references, not final HD assets.")

if __name__=="__main__":
    main()
