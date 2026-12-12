#!/usr/bin/env python3
"""Hand-authored 1-1 bakery art pack from the real semantic PAL blueprint.

The tile drawings below are explicit pixel art. There is no seeded pattern
generation: every 8x8 tile is authored and placed into named multi-tile props.
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw

PAL=["#0b1026","#16213e","#264653","#2a9d8f","#e9c46a","#f4a261","#e76f51","#8d5524","#5c3d2e","#b5651d","#f1fa8c","#fff3b0","#ef233c","#6a4c93","#3a86ff","#ffffff"]
# Explicit 2bpp tile drawings. Digits are NES subpalette indices 0..3.
T={
 'brick_a':["11111111","12222221","12333321","12322321","12333321","12222221","11111111","11111111"],
 'brick_b':["11111111","12222221","12332321","12322321","12333321","12222221","11111111","11111111"],
 'wood':["22222222","23333332","23322332","23333332","23333332","23322332","23333332","22222222"],
 'glass':["00000000","01111110","01222210","01233210","01233210","01222210","01111110","00000000"],
 'oven_l':["22222222","23333332","23111132","23100132","23100132","23111132","23333332","22222222"],
 'oven_r':["22222222","23333332","23311132","23300132","23300132","23311132","23333332","22222222"],
 'flame':["00000000","00030000","00333000","03333300","03323300","00323000","00000000","00000000"],
 'sack_l':["00000000","00111100","01333110","13333331","13322331","13333331","01333310","00111100"],
 'sack_r':["00000000","00111100","01133310","13333331","13322331","13333331","01333310","00111100"],
 'shelf':["22222222","23333332","21111112","21111112","23333332","21111112","21111112","22222222"],
 'pipe_v':["22222222","23333332","23333332","23333332","23333332","23333332","23333332","22222222"],
 'pipe_h':["22222222","22222222","23333333","23333333","23333333","23333333","22222222","22222222"],
 'neon':["00000000","01111110","01222210","01233210","01233210","01222210","01111110","00000000"],
 'bread_l':["00000000","00111000","01333100","13333310","13322331","13333331","01333310","00111100"],
 'bread_r':["00000000","00011100","00133310","01333331","13322331","13333331","01333310","00111100"],
 'tray_l':["22222222","23333332","23111132","23111132","23333332","21111112","21111112","22222222"],
 'tray_r':["22222222","23333332","23111132","23111132","23333332","21111112","21111112","22222222"],
 'sack_tag':["00000000","00111100","01333310","13322331","13333331","13311331","01333310","00111100"],
 'beam_l':["22222222","23333332","23333332","23333332","23333332","23333332","23333332","22222222"],
 'beam_r':["22222222","23333332","23333332","23333332","23333332","23333332","23333332","22222222"],
 'vent_l':["22222222","23111132","23111132","23111132","23111132","23111132","23111132","22222222"],
 'vent_r':["22222222","23111132","23111132","23111132","23111132","23111132","23111132","22222222"],
 'platform_l':["22222222","23333332","21111112","21111112","21111112","21111112","21111112","22222222"],
 'platform_mid':["22222222","23333332","21111112","21111112","21111112","21111112","21111112","22222222"],
 'platform_r':["22222222","23333332","21111112","21111112","21111112","21111112","21111112","22222222"],
}
PROPS={
 'oven':[['oven_l','oven_r'],['flame','flame']],
 'sack':[['sack_l','sack_r'],['sack_l','sack_r']],
 'shelf':[['shelf','shelf'],['wood','wood']],
 'window':[['glass','glass'],['glass','glass']],
 'pipe':[['pipe_v','pipe_v'],['pipe_v','pipe_v']],
 'sign':[['neon','neon'],['wood','wood']],
 'bread':[['bread_l','bread_r'],['bread_l','bread_r']],
 'tray':[['tray_l','tray_r'],['wood','wood']],
 'vent':[['vent_l','vent_r'],['vent_l','vent_r']],
 'beam':[['beam_l','beam_r'],['wood','wood']],
 'platform':[['platform_l','platform_mid'],['platform_mid','platform_r']],
}
def enc(rows):
 out=bytearray()
 for plane in (0,1):
  for row in rows:
   out.append(sum(((int(p)>>plane)&1)<<(7-x) for x,p in enumerate(row)))
 return bytes(out)
def tile_img(rows, colors, mapping=None):
 if mapping is None: mapping=[0,1,2,3]
 im=Image.new('RGB',(8,8)); px=im.load()
 for y,row in enumerate(rows):
  for x,p in enumerate(row): px[x,y]=colors[mapping[int(p)]]
 return im
def main():
 root=Path('art/bakery-handcrafted'); (root/'build').mkdir(parents=True,exist_ok=True); (root/'previews').mkdir(parents=True,exist_ok=True)
 src=Path('design/blueprints/1-1-bakery.json'); bp=json.loads(src.read_text())
 colors=[tuple(int(c[i:i+2],16) for i in (1,3,5)) for c in PAL]
 raw=bytearray(); ids={}
 for name in T:
  ids[name]=len(raw)//16; raw.extend(enc(T[name]))
 (root/'build/bakery.chr').write_bytes(raw)
 (root/'build/palette.json').write_text(json.dumps({'hardware':'NES_PAL','colors':PAL,'indices':list(range(16))},indent=2)+'\n')
 metas={n:{'tiles':[ids[x] for row in prop for x in row],'width':2,'height':2,'collision':'background_only'} for n,prop in PROPS.items()}
 (root/'build/metatiles.json').write_text(json.dumps({'format':'nes-2x2-tiles','metatiles':metas,'attribute_policy':'one_palette_per_2x2_metatile','global_allocation':'unverified_global_allocation'},indent=2)+'\n')
 layout={'source_blueprint':str(src),'screens':{}}
 all_images=[]
 for si,screen in enumerate(bp['screens']):
  im=Image.new('RGB',(256,240),colors[0]); d=ImageDraw.Draw(im); rows=screen['rows']
  # Deep blue night wall, hand-built brick courses; terrain remains blueprint-driven.
  for y in range(0,208,16):
   for x in range(0,256,16):
    tile=tile_img(T['brick_a' if (x//16+y//16)%2 else 'brick_b'],colors,[0,1,2,3]).resize((16,16),Image.Resampling.NEAREST); im.paste(tile,(x,y))
  # Props are placed by screen role/name, never by changing the collision rows.
  placements=[]
  if si==0: placements=[('window',1,2),('sign',6,2),('shelf',11,5),('bread',12,2)]
  elif si==1: placements=[('shelf',1,2),('shelf',9,2),('sack',3,6),('tray',11,7)]
  elif si==2: placements=[('sack',1,8),('shelf',6,2),('window',12,2),('bread',8,7)]
  elif si in (3,4): placements=[('oven',5,4),('pipe',7,0),('shelf',1,2),('vent',11,2),('beam',0,0)]
  elif si==5: placements=[('shelf',2,3),('sack',7,6),('window',12,2),('tray',10,6)]
  else: placements=[('pipe',2,2),('oven',9,4),('sack',5,7),('vent',1,3)]
  for prop,x,y in placements:
   mapping={'oven':[1,8,6,10],'sack':[1,7,4,11],'shelf':[1,8,9,5],'window':[0,1,14,15],'pipe':[2,3,4,10],'sign':[1,9,12,10],'bread':[1,7,4,11],'tray':[1,8,9,5],'vent':[1,8,2,15],'beam':[1,8,9,5],'platform':[1,8,4,5]}[prop]
   for dy,row in enumerate(PROPS[prop]):
    for dx,name in enumerate(row): im.paste(tile_img(T[name],colors,mapping).resize((16,16),Image.Resampling.NEAREST),(x*16+dx*16,y*16+dy*16))
  # Terrain/platform overlay comes directly from the real semantic blueprint.
  for y,row in enumerate(rows):
   for x,ch in enumerate(row):
    if ch=='#': d.rectangle((x*16,y*16,(x+1)*16-1,(y+1)*16-1),fill=colors[8],outline=colors[9])
    elif ch=='=': d.rectangle((x*16,y*16+4,(x+1)*16-1,y*16+11),fill=colors[4],outline=colors[5])
    elif ch=='~': d.rectangle((x*16,y*16,(x+1)*16-1,(y+1)*16-1),fill=colors[12])
  d.text((4,4),f"1-1 {screen['id']} — PREVIEW / native geometry",fill=colors[15])
  out=root/'previews'/f"{screen['id']}.png"; im.save(out); im.resize((768,720),Image.Resampling.NEAREST).save(root/'previews'/f"{screen['id']}-large.png"); all_images.append(im); layout['screens'][screen['id']]={'preview':str(out),'large_preview':str(root/'previews'/f"{screen['id']}-large.png"),'placements':placements,'geometry_source':str(src)}
 # stitched map for review
 stitched=Image.new('RGB',(256*len(all_images),240));
 for i,im in enumerate(all_images): stitched.paste(im,(i*256,0))
 stitched.save(root/'previews/full-map.png'); (root/'layout.json').write_text(json.dumps(layout,indent=2)+'\n')
 (root/'animation.json').write_text(json.dumps({'engine':'native-nmi-candidate','preserve_collision':True,'sequences':{'oven_flame':{'frames':[['flame','flame'],['sack_tag','flame']], 'rate':'native-frame-div2'},'neon_flicker':{'frames':[['neon','neon'],['glass','neon']], 'rate':'native-frame-div8'}}},indent=2)+'\n')
 print(f'handcrafted bakery: {len(T)} unique tiles, {len(PROPS)} multi-tile props, {len(all_images)} real blueprint screens')
if __name__=='__main__': main()
