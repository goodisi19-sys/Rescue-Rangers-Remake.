"""S04 isolated PAL control; no RAM writes or release allocation."""
from verify_pal_stock_s04 import *
from verify_pal_bakery_art_v5 import row_controller

def verify_pickup(rom, core):
    base, _ = pack(rom, blueprint_for_stage("1-1"), screens=8, hazard_tile=EMPTY)
    results = {}
    for kind in (4,5):
        patched = install_for_replay(rom, {"objects": [], "prizes": [(0x3a,kind*16+10)]})
        out = bytearray(base)
        c = first_stage(rom)["config"]
        out[c+13:c+17] = patched[c+13:c+17]
        out[0xff3e:0xfff0] = patched[0xff3e:0xfff0]
        trace = {}
        def keys(f):
            if 1310 <= f < 1345:
                return {7,8}
            return set(row_controller(f)) | ({0} if 1195 <= f < 1205 or 1220 <= f < 1225 else set())
        def observe(f,r):
            if f in (1195,1215,1220,1325,1350,1365):
                trace[f] = tuple(r[i] for i in (0x13,0x14,0xc0,0xc2,0x314,0x320,0x347,0xa7))
        run(core, bytes(out), 1400, False, input_schedule=keys, observe_ram=observe)
        assert trace[1195][6] == trace[1215][6] == 12
        assert trace[1220][6] == 0
        assert trace[1325][0] == trace[1365][0] == 4
        assert trace[1365][3] == 176 and trace[1365][7] == 3
        results[kind] = trace
    return results

if __name__ == "__main__":
    print(json.dumps(verify_pickup(Path(sys.argv[1]).read_bytes(), Path(sys.argv[2])), indent=2))
