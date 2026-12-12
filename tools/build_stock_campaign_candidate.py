"""Private stock-config campaign candidate; no extracted game data in source."""
import argparse,json
from pathlib import Path
from restaurant_layout import TABLE,word,records,BANK_BIAS
from rom_patch import validate_rom,digest
from build_engine import build
from native_campaign_build import install
from engine_pack import CONFIG_STRIDE, TABLE_BASE, TRIGGER_PAGE
from expand_prg import BANK
ROOT=Path(__file__).resolve().parents[1]

def _engine_tables(plan,total):
    bank=bytearray(b'\xff'*BANK)
    step=0; rows=[]
    for stage in plan['stages']:
        count=len(stage['sections'])
        rows.append(bytes((step,count,step,step+count-1,0,0,0,0)))
        step += count
    base=TABLE_BASE['stage']-0x8000
    bank[base:base+8*len(rows)]=b''.join(rows)
    # Observed PAL room edge: camera 0, player X 58 for walking input. This is a native
    # boundary trigger, evaluated by the engine on normal controller input.
    roles=[section['role'] for stage in plan['stages'] for section in stage['sections']]
    triggers=[(4 if roles[index]=='boss' else 1, 0, 58,
               index+1 if index+1<total else 0xff, 0)
              for index in range(total)]
    for field in range(10):
        page=bytearray(b'\0'*TRIGGER_PAGE)
        for index,trigger in enumerate(triggers):
            page[index]=trigger[field % 5] if field < 5 else 0
        start=TABLE_BASE['trigger']-0x8000+field*TRIGGER_PAGE
        bank[start:start+TRIGGER_PAGE]=page
    return bytes(bank)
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
    route_bank=_engine_tables(plan,len(configs))
    cart,_=install(source,{'banks':{13:route_bank},'configs':b''.join(configs)},engine,enable_tick_hook=True)
    assert cart[16:16+7*16384]==source[16:16+7*16384]
    assert cart[16+16*16384:]==source[16+8*16384:]
    return cart,report
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('rom',type=Path);p.add_argument('plan',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    cart,report=compile_route(a.rom.read_bytes(),json.loads(a.plan.read_text()));a.output.write_bytes(cart);print(json.dumps({'route':report,'sha256':digest(cart)},indent=2))
