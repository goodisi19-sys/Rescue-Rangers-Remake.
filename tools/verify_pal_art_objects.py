"""Private PAL diagnostic: independent actor and crate stream controls."""
import argparse, importlib, json, sys
from pathlib import Path
from stage_art_manifests import MODULES
from nes_core_smoke import run
from contextlib import redirect_stdout
PROFILES={'4-1':(0xbb87,4,0x30),'4-2':(0xbb87,4,0x30),'5-1':(0xbb0a,5,0x2d),'5-2':(0xbc81,8,0x37),'6-1':(0xbad8,6,0x38),'6-2':(0xbc81,8,0x37)}
def fixture(source, room, stage, actor, prize):
    at, bank, ident=PROFILES[stage]; c=0xb9c5
    assert source[at+1]==bank
    assert source[0xff40:0xff48]==b'\xff'*8
    cart=bytearray(room); cart[c+1]=bank
    palette=int.from_bytes(source[at+22:at+24],'little')+0x4010
    assert palette+16<=len(source)
    cart[0xf136:0xf13e]=source[palette+8:palette+16]
    cart[c+13:c+15]=(0xff40-0x4010).to_bytes(2,'little')
    cart[c+15:c+17]=(0xff44-0x4010).to_bytes(2,'little')
    cart[0xff40:0xff43]=bytes((7,0x4b,255)) if prize else b'\xff'*3
    cart[0xff44:0xff48]=bytes((7,0x2c,ident,255)) if actor else b'\xff'*4
    return bytes(cart)
def verify(source, core, root):
    results={}
    for stage,module in MODULES.items():
        bp=json.loads(next((root/'design/blueprints').glob(stage+'-*.json')).read_text()); m=importlib.import_module(module)
        room=m.make_room(source,bp,'S03',True,m.compile_art(source,bp)); variants={}
        for name,a,p in [('empty',False,False),('actor',True,False),('prize',False,True),('both',True,True)]:
            states={}
            def observe(f,ram):
                if f in (750,800,850): states[f]=ram[0x40]
            with redirect_stdout(sys.stderr):
                out=run(core,fixture(source,room,stage,a,p),900,False,True,observe_ram=observe)
            if states!={750:4,800:4,850:4}: raise RuntimeError((stage,name,states))
            variants[name]=out['frames']
        results[stage]={name:[f for f in ('750','800') if variants[name][f]!=variants['empty'][f]] for name in ('actor','prize','both')}
        print(stage,results[stage],file=sys.stderr,flush=True)
    return results
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',type=Path,required=True);p.add_argument('--core',type=Path,required=True);a=p.parse_args()
    print(json.dumps(verify(a.rom.read_bytes(),a.core,Path(__file__).resolve().parents[1]),indent=2))
