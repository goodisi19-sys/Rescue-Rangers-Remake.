"""Generate private stage-local manifests from actual compiled recipes."""
import argparse, importlib, json
from pathlib import Path
from hashlib import sha256

RECIPES=('pal_bakery_art_v6','pal_cellar_art_v2','pal_rooftop_art_v2','pal_sewer_art_v2','pal_metro_stock_art','pal_metro_stock_art')
ROOT=Path(__file__).resolve().parents[1]
def manifests(source):
    if sha256(source).hexdigest()!='317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da':
        raise ValueError('Expected exact Europe PAL ROM')
    for path,module in zip(sorted((ROOT/'design/blueprints').glob('*.json'))[:6],RECIPES):
        bp=json.loads(path.read_text(encoding='utf-8'))
        cart,pages,stats=importlib.import_module(module).compile_art(source,bp)
        classes={}
        for room in bp['screens']:
            page=pages[room['id']]
            if len(page)!=240: raise ValueError('Invalid page size')
            for ch,mid in zip(''.join(room['rows']),page):
                cls={'#':'solid','=':'one_way','~':'diagnostic_hazard'}.get(ch,'other')
                classes.setdefault(cls,set()).add(mid)
        yield {'stage':bp['stage'],'recipe':module,'blueprint':path.name,
               'diagnostic_config_offset':0xb9c5,'config_hex':cart[0xb9c5:0xb9c5+25].hex(),
               'background_chr_page':cart[0xb9c5],'metatile_table_offset':0xc010,
               'palette':cart[0xf12e:0xf13e].hex(),'dimensions':[16,15],
               'classes':{k:sorted(v) for k,v in classes.items()},
               'rooms':list(pages),'stats':stats,
               'dependencies':['release allocator','native actor config','active hazard proof','stock bonus integration'],
               'scope':'diagnostic only'}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',required=True,type=Path)
    print(json.dumps(list(manifests(p.parse_args().rom.read_bytes())),indent=2))
