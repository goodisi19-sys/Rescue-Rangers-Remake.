"""Private stock-config campaign candidate; no extracted game data in source."""
import argparse,json
from pathlib import Path
from restaurant_layout import TABLE,word,records,BANK_BIAS
from rom_patch import validate_rom,digest
from build_engine import build
from native_campaign_build import install
from engine_pack import CONFIG_STRIDE
ROOT=Path(__file__).resolve().parents[1]
def compile_route(source,plan):
    validate_rom(source)
    stages=plan['stages']; assert [s['stage'] for s in stages]==[f'{i}-{j}' for i in range(1,7) for j in (1,2)]
    configs=[]; report=[]
    for stage in stages:
        for section in stage['sections']:
            slot=section['slot']; offset=word(source,TABLE+2*slot)+16
            if offset!=int(section['config_offset'],16): raise ValueError('config mismatch')
            c=source[offset:offset+25]
            for key,field,stride in [('objects',15,3),('prizes',13,2)]:
                if len(records(source,int.from_bytes(c[field:field+2],"little")+BANK_BIAS,stride))!=section[key]: raise ValueError(key+' count mismatch')
            if c[1]!=section['sprite_bank']: raise ValueError('sprite bank mismatch')
            report.append({'stage':stage['stage'],'step':len(configs),'slot':slot,'role':section['role']})
            configs.append(c.ljust(CONFIG_STRIDE,b'\0'))
    engine=build({'total':len(configs),'stages':list(range(12))},ROOT)
    # The stock configuration candidate must exercise the same transition
    # dispatcher as the campaign build.  Leaving the tick hook disabled makes
    # the image bootable but strands the player in the source room forever.
    cart,_=install(source,{'banks':{},'configs':b''.join(configs)},engine,enable_tick_hook=True)
    assert cart[16:16+7*16384]==source[16:16+7*16384]
    assert cart[16+16*16384:]==source[16+8*16384:]
    return cart,report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('rom',type=Path);p.add_argument('plan',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    cart,report=compile_route(a.rom.read_bytes(),json.loads(a.plan.read_text()));a.output.write_bytes(cart);print(json.dumps({'route':report,'sha256':digest(cart)},indent=2))
