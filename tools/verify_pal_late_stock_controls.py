"""Original-config late-stage PAL actor/prize differential, not authored art proof."""
import json
import sys
import io
from contextlib import redirect_stdout
from pathlib import Path
from stock_actor_bindings import PROFILE, audit
from verify_pal_stock_banks import diagnostic, CHECKPOINTS
from nes_core_smoke import run
from restaurant_layout import BANK_BIAS

def verify(rom, core):
    catalog = audit(json.loads(PROFILE.read_text()), rom)
    reports = {}
    for stage in ('4-1','4-2','5-1','5-2','6-1','6-2'):
        c = catalog[stage]
        at = c['config_offset']
        results = {}
        for mode in ('empty','actor','prize','both'):
            out = bytearray(diagnostic(rom,c,c['native_enemy_ids'][0] if mode in ('actor','both') else None))
            if mode in ('prize','both'):
                p = 0xff50
                if out[p:p+3] != b'\xff'*3:
                    raise ValueError('occupied diagnostic padding')
                out[at+13:at+15] = (p-BANK_BIAS).to_bytes(2,'little')
                out[p:p+3] = bytes((0x04,0x4c,255))
            states = {}
            def observe(f, ram):
                if str(f) in CHECKPOINTS:
                    states[str(f)] = ram[0x40]
            with redirect_stdout(io.StringIO()):
                r = run(core,bytes(out),825,False,True,observe_ram=observe)
            if any(states.get(f)!=4 for f in CHECKPOINTS):
                raise AssertionError((stage,mode,states))
            results[mode] = r['frames']
        changed = {m:[f for f in CHECKPOINTS if results[m][f]!=results['empty'][f]] for m in ('actor','prize','both')}
        if not all(changed.values()):
            raise AssertionError((stage,changed))
        reports[stage] = {'sprite_bank':c['sprite_bank'],'changed_frames':changed}
    return reports

if __name__ == '__main__':
    print(json.dumps(verify(Path(sys.argv[1]).read_bytes(),Path(sys.argv[2])),indent=2))
