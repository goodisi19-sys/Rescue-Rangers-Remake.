"""Diagnostic stock actor/crate differential on the eight-screen bakery prefix."""
import json
import sys
from pathlib import Path
from native_repack import pack
from pal_collision_profile import EMPTY
from stock_actor_pilot import bind_pilot
from stock_actor_bindings import PROFILE, blueprint_for_stage
from pal_level_mechanics import install_for_replay
from restaurant_layout import first_stage
from nes_core_smoke import run
from verify_pal_bakery_art_v5 import row_controller


def verify(rom, core):
    bp = blueprint_for_stage("1-1")
    profile = json.loads(PROFILE.read_text())
    base, plan = pack(rom, bp, screens=8, hazard_tile=EMPTY)
    slots = {s: (i, 2, i) for i, s in enumerate(plan["screens"])}
    rows = bind_pilot("1-1", bp, slots, profile, rom)
    results = {}
    for mode in ("empty", "crates", "actors", "both", "s04", "other"):
        prizes = rows["prizes"] if mode in ("crates", "both") else []
        if mode in ("s04", "other"):
            prizes = [r for r in rows["prizes"] if (r[0] >> 4 == 3) == (mode == "s04")]
        streams = {"objects": rows["objects"] if mode in ("actors", "both") else [],
                   "prizes": prizes}
        patched = install_for_replay(rom, streams)
        out = bytearray(base)
        c = first_stage(rom)["config"]
        out[c+13:c+17] = patched[c+13:c+17]
        out[0xff3e:0xfff0] = patched[0xff3e:0xfff0]
        trace = []
        run(core, bytes(out), 1770, False, input_schedule=row_controller,
            observe_ram=lambda f,r: trace.append((f,r[0x40],r[0x13],r[0xc0],r[0xc2],r[0xa7])))
        active = [t for t in trace if t[0] >= 730 and t[1] == 4]
        results[mode] = {"max_camera": max(t[2] for t in active),
                         "s04_entry": next((t for t in active if t[2] == 3), None),
                         "s04_fall": next((t for t in active if t[2] == 3 and t[4] >= 230), None)}
    for mode in ("empty", "actors"):
        assert results[mode]["max_camera"] == 7 and results[mode]["s04_fall"] is None
    for mode in ("crates", "both", "s04"):
        assert results[mode]["s04_fall"] == (1361,4,3,126,232,2)
    assert results["other"]["s04_fall"] is None
    return results


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1]).read_bytes(), Path(sys.argv[2])), indent=2))
