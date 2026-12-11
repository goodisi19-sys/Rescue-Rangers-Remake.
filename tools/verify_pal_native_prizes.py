#!/usr/bin/env python3
"""Real PAL prize encoding, pickup and throw probe; no ROM data exported."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
from contextlib import redirect_stdout
import sys

from native_stage_records import encode_screens
from nes_core_smoke import run

PAL_SHA = "317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da"
CARRY = 0x347  # Observed held-object marker in this isolated probe, not a general ABI.
X = 0xC0
GAME_STATE = 0x40
CELL = 0x4FE  # Observed in the isolated row-2 first-screen diagnostic only.
BLOCKS = 0xC010
BACKGROUND = 15


def make_probe(source, rows):
    if sha256(source).hexdigest() != PAL_SHA:
        raise ValueError("Wrong exact Europe cartridge")
    out = bytearray(source)
    out[0x5D0:0x5D0+240] = bytes([0x93]*208+[0xD3]*32)
    out[0xDE7A:0xDEBA] = bytes(16)+bytes([5])+bytes(47)
    out[0xE0BA:0xE0FA] = bytes(64)
    out[0xB9C7:0xB9CB] = bytes((0,2,24,208))
    if source[0xFF3E:0xFFF0] != b"\xff"*178:
        raise ValueError("Occupied diagnostic stream span")
    out[0xB9D4:0xB9D6] = (0xFF3E-0x4010).to_bytes(2,"little")
    out[0xB9D2:0xB9D4] = (0xFF3F-0x4010).to_bytes(2,"little")
    payload = b"".join(bytes(row) for row in rows)+b"\xff"
    if len(payload)>0xFFF0-0xFF3F:
        raise ValueError("Too many probe records")
    out[0xFF3F:0xFF3F+len(payload)] = payload
    return bytes(out)


def stock_prize_tile_ids(source):
    """Keep the original graphics for all sixteen native prize metatiles."""
    if sha256(source).hexdigest() != PAL_SHA:
        raise ValueError("Wrong exact Europe cartridge")
    return sorted({source[BLOCKS+plane*256+mid]
                   for plane in range(4) for mid in range(0xF0,0x100)})


def verify(core,source):
    bundle={"screens":[{"id":"probe","markers":[{"kind":"b","x":4,"y":12}]}]}
    records=encode_screens(bundle,{"probe":(0,2,0)},{"b":("prizes",4)})["prizes"]
    if records != [(4,0x4C)]:
        raise RuntimeError("Prize encoder has regressed")
    def controller(frame,pick,throw):
        if 120<=frame<=640 and frame%90<12:
            return {3}
        if 750<=frame<815:
            return {7,0} if pick and 780<=frame<795 else {7}
        if throw and 815<=frame<820:
            return {0}
        return ()
    def trace(rows,frames,pick=False,throw=False):
        result=[]
        run(core,make_probe(source,rows),frames,False,
            input_schedule=lambda f:controller(f,pick,throw),
            observe_ram=lambda f,ram:result.append(ram))
        return result
    no_pick=trace(records,870)
    carry=trace(records,870,True)
    thrown=trace(records,870,True,True)
    if any(t[779][GAME_STATE]!=4 or t[779][CELL]!=0xF4 for t in (no_pick,carry,thrown)):
        raise RuntimeError("Crate not observed at its diagnostic cell")
    if not (no_pick[814][X]==58 and no_pick[814][CARRY]==0
            and carry[814][X]==124 and carry[814][CARRY]==12
            and carry[869][CARRY]==12 and thrown[814][CARRY]==12
            and thrown[820][CARRY]==0 and thrown[869][CARRY]==0
            and thrown[814][CELL]==0x93 and no_pick[814][CELL]==0xF4):
        raise RuntimeError("Pickup/throw did not distinguish the controls")
    # Rendering-type lookup uses an F0+type overlay in this stock screen.
    types={}
    for t in range(16):
        # Observe before movement can interact with the placement.
        result=trace([(4,(t<<4)|12)],740)
        mid=result[739][CELL]
        if mid!=0xF0+t:
            raise RuntimeError(f"Unexpected native overlay for type {t}: {mid:#x}")
        types[t]=mid
    collected = trace([(4, 0x9C)], 870)
    untouched = []
    run(core, make_probe(source, [(4, 0x9C)]), 870, False,
        input_schedule=lambda f: {3} if 120<=f<=640 and f%90<12 else (),
        observe_ram=lambda f, ram: untouched.append(ram))
    if (collected[739][CELL] != 0xF9 or collected[779][CELL] != 0x93
            or collected[779][X] <= 64 or untouched[779][CELL] != 0xF9):
        raise RuntimeError("The PAL type-9 prize was not collected by normal contact")
    return {"record":records[0],"observed_overlay":types,"contact_collectible_type":9,
            "reserved_chr_tiles":stock_prize_tile_ids(source),
            "pickup_x":carry[814][X],"blocked_without_pickup_x":no_pick[814][X],
            "carry_before_throw":thrown[814][CARRY],"carry_after_throw":thrown[820][CARRY],
            "scope":"original stock graphic diagnostic; not proof of full art integration or bonus value"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom",type=Path)
    p.add_argument("core",type=Path)
    args=p.parse_args()
    with redirect_stdout(sys.stderr):
        result=verify(args.core,args.rom.read_bytes())
    print(json.dumps(result,indent=2))
