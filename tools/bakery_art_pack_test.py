import json
from pathlib import Path
from bakery_art_pack import encode

def test_pack_contract():
    src=json.loads(Path('art/bakery/source/pixels.json').read_text())
    assert len(src['palette'])==16
    assert all(len(t)==8 and all(len(r)==8 for r in t) for t in src['motifs'].values())
    assert all(len(encode(t))==16 for t in src['motifs'].values())

def test_pal_slot():
    cfg=json.loads(Path('art/bakery/test/pal_1-1.json').read_text())
    assert cfg['source_config_offset']=='0xb9c5' and cfg['preserve_native_config']
    assert len(cfg['screens'])==7
