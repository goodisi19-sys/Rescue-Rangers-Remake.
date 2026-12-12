#!/usr/bin/env python3
"""Generate the twelve independent, reviewable campaign art packs."""
import json, sys
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
from bakery_art_pack import encode
from render_level_map import render

STAGES=[
 ('1-1','bakery','Пекарня','0xb9c5',['#0b1026','#1d3557','#457b9d','#a8dadc','#f1fa8c','#f4a261','#e76f51','#6d597a','#2a9d8f','#264653','#e9c46a','#ffffff','#ff006e','#8338ec','#3a86ff','#fbff12']),
 ('1-2','cellar','Погреб','0xb9de',['#090b1a','#14213d','#1f4e5f','#2a9d8f','#90be6d','#f9c74f','#f9844a','#f94144','#577590','#277da1','#bde0fe','#cdb4db','#ffafcc','#ffc8dd','#6a4c93','#fefae0']),
 ('2-1','rooftops','Крыши','0xbbb9',['#081c15','#1b4332','#2d6a4f','#40916c','#74c69d','#b7e4c7','#fefae0','#ffba08','#faa307','#e85d04','#dc2f02','#9d0208','#6a040f','#3c096c','#5a189a','#7b2cbf']),
 ('2-2','sewers','Коллекторы','0xba42',['#101820','#173f5f','#20639b','#3caea3','#f6d55c','#ed553b','#8d99ae','#2b2d42','#ef233c','#00b4d8','#90e0ef','#caf0f8','#ffddd2','#e29578','#6d597a','#f2cc8f']),
 ('3-1','metro','Метро','0xba8d',['#03045e','#023e8a','#0077b6','#0096c7','#00b4d8','#48cae4','#90e0ef','#ade8f4','#ffba08','#faa307','#f48c06','#e85d04','#dc2f02','#9d0208','#6a040f','#370617']),
 ('3-2','express','Экспресс','0xbaa6',['#10002b','#240046','#3c096c','#5a189a','#7b2cbf','#9d4edd','#c77dff','#e0aaff','#ffcad4','#f4acb7','#bde0fe','#a2d2ff','#ffc8dd','#ffafcc','#cdb4db','#fefae0']),
 ('4-1','scrapyard','Свалка','0xbb87',['#1b1b1b','#343a40','#495057','#6c757d','#adb5bd','#ced4da','#f8f9fa','#ffca3a','#ff924c','#ff595e','#8ac926','#1982c4','#4267ac','#6a4c93','#b5179e','#f72585']),
 ('4-2','assembly','Сборочный цех','0xbc1d',['#001219','#005f73','#0a9396','#94d2bd','#e9d8a6','#ee9b00','#ca6702','#bb3e03','#ae2012','#9b2226','#2b2d42','#8d99ae','#edf2f4','#ef233c','#d90429','#ffb703']),
 ('5-1','range','Полигон','0xbc4f',['#0b132b','#1c2541','#3a506b','#5bc0be','#6fffe9','#f6bd60','#f7ede2','#f5cac3','#84a59d','#f28482','#06d6a0','#118ab2','#073b4c','#ffd166','#ef476f','#8338ec']),
 ('5-2','clocktower','Часовая башня','0xbc81',['#1a1423','#372549','#774c60','#b75d69','#eacdc2','#f2cc8f','#d4a373','#a98467','#6c584c','#283618','#606c38','#a3b18a','#dad7cd','#fefae0','#ff7f11','#ff006e']),
 ('6-1','airship','Дирижабль','0xbbb9',['#03071e','#370617','#6a040f','#9d0208','#d00000','#dc2f02','#e85d04','#f48c06','#faa307','#ffba08','#fefae0','#caf0f8','#90e0ef','#48cae4','#0077b6','#023e8a']),
 ('6-2','command','Командный отсек','0xbc1d',['#10002b','#240046','#3c096c','#5a189a','#7b2cbf','#4361ee','#4895ef','#4cc9f0','#80ffdb','#64dfdf','#56cfe1','#48bfe3','#5390d9','#6930c3','#7400b8','#f72585'])]

def motif(seed, kind):
    return [[(seed + x*3 + y*5 + (x*y if kind==2 else 0)) % 4 for x in range(8)] for y in range(8)]

def main():
    root=Path('art/campaign'); gallery=[]
    for idx,(stage,theme,title,offset,palette) in enumerate(STAGES):
        base=root/stage; (base/'source').mkdir(parents=True,exist_ok=True); (base/'build').mkdir(exist_ok=True); (base/'previews').mkdir(exist_ok=True); (base/'test').mkdir(exist_ok=True)
        names=[f'{theme}_structure',f'{theme}_accent',f'{theme}_surface',f'{theme}_hazard',f'{theme}_landmark']
        motifs={n:motif(idx*7+j*11,j%3) for j,n in enumerate(names)}
        src={'tile_size':8,'palette':palette,'theme':theme,'motifs':motifs}
        (base/'source/pixels.json').write_text(json.dumps(src,indent=2,ensure_ascii=False)+'\n')
        raw=bytearray(); ids={}
        for n,t in motifs.items(): ids[n]=len(raw)//16; raw.extend(encode(t))
        (base/'build/level.chr').write_bytes(raw)
        (base/'build/palette.json').write_text(json.dumps({'nes_palette_indices':list(range(16)),'colors':palette},indent=2)+'\n')
        (base/'build/metatiles.json').write_text(json.dumps({'format':'nes-2x2-tiles','theme':theme,'metatiles':{n:{'tiles':[v]*4,'palette':idx%4} for n,v in ids.items()}},indent=2)+'\n')
        screens=[]
        for s in range(4):
            rows=['.'*16 for _ in range(15)]
            rows[13]='################'; rows[14]='################'
            rows[11]=('..====........==' if s%2 else '....====........')
            rows[9]=('......*.........' if s==1 else '.........e......')
            rows[12]=('..b.........b...' if s==2 else '......#.........')
            screens.append({'id':f'{stage}-S{s+1:02d}','name':f'{title} {s+1}','role':'section','rows':rows})
        bp={'schema':1,'stage':stage,'title':title,'architecture':theme,'source_config_offset':offset,'preserve_native_config':True,'screens':screens}
        (base/'test/preview-layout.json').write_text(json.dumps(bp,indent=2,ensure_ascii=False)+'\n')
        (base/'test/config.json').write_text(json.dumps({'stage':stage,'title':title,'source_config_offset':offset,'preserve_native_config':True,'collision_source':'design/stock_campaign/plan.json','preview_only':True},indent=2,ensure_ascii=False)+'\n')
        out=base/'previews/full-map-preview.png'; image=render(base/'test/preview-layout.json',base/'build/level.chr',base/'build/palette.json',base/'build/metatiles.json',out)
        for screen_no in range(4):
            image.crop((screen_no*256,0,(screen_no+1)*256,240)).save(base/f'previews/screen-{screen_no+1:02d}.png')
        gallery.append((stage,title,image))
        image.resize((320,30)).save(base/'previews/contact-strip.png')
    sheet=Image.new('RGB',(640,360),(8,8,20)); d=ImageDraw.Draw(sheet)
    for i,(stage,title,image) in enumerate(gallery):
        thumb=image.resize((320,30)); x=(i%2)*320; y=(i//2)*60; sheet.paste(thumb,(x,y+18)); d.text((x+4,y+3),f'{stage} {title} — PREVIEW',fill='white')
    sheet.save(root/'campaign-gallery.png'); print(f'generated {len(gallery)} level packs and gallery')
if __name__=='__main__': main()
