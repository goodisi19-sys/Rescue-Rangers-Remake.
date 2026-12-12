import json
from pathlib import Path

def test_uses_real_blueprint():
    root=Path('art/bakery-handcrafted'); layout=json.loads((root/'layout.json').read_text())
    bp=json.loads(Path('design/blueprints/1-1-bakery.json').read_text())
    assert layout['source_blueprint']=='design/blueprints/1-1-bakery.json'
    assert list(layout['screens'])==[s['id'] for s in bp['screens']]
    assert all(v['geometry_source']=='design/blueprints/1-1-bakery.json' for v in layout['screens'].values())

def test_explicit_multi_tile_resources():
    meta=json.loads(Path('art/bakery-handcrafted/build/metatiles.json').read_text())['metatiles']
    assert len(meta)==11 and all(v['width']==2 and v['height']==2 for v in meta.values())
    assert len(set(tile for v in meta.values() for tile in v['tiles'])) >= 20
