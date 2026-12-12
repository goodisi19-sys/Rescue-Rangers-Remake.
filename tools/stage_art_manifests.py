"""Generate stage-local diagnostic manifests; never export graphics or ROM bytes."""
import argparse
import importlib
import json
from pathlib import Path

MODULES = {'4-1':'pal_scrapyard_stock_art','4-2':'pal_assembly_line_stock_art','5-1':'pal_test_range_stock_art','5-2':'pal_clock_tower_stock_art','6-1':'pal_airship_stock_art','6-2':'pal_airship_stock_art'}

def manifests(source, root):
    result = {}
    for stage, module in MODULES.items():
        bp = next((root/'design/blueprints').glob(stage+'-*.json'))
        rom, pages, meta = importlib.import_module(module).compile_art(source,json.loads(bp.read_text()))
        result[stage] = dict(meta, recipe=module, blueprint=bp.name, dimensions=[16,15], diagnostic_config='stock stage-1 loader', palette=list(rom[0xF12E:0xF13E]), metatile_classes={'solid':[211,216],'one_way':[192],'neutral':[147]}, dependencies=['runtime release config and collision proof','stock actor sprite compatibility','native mechanisms and boss integration'], bonus_scope='diagnostic only; stock special rooms owned by story/audio')
    return result

if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom',required=True,type=Path)
    a=p.parse_args()
    print(json.dumps(manifests(a.rom.read_bytes(),Path(__file__).resolve().parents[1]),indent=2))
