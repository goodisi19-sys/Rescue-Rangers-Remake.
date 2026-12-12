#!/usr/bin/env python3
"""Independent controller-only replay; --diagnostic-pits is explicitly not full
hazard acceptance. Observes CPU RAM read-only. Private PNG output stays out of Git.
"""
import argparse,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from pal_campaign_geometry_image import build_private_image
from nes_core_smoke import run
from verify_pal_runtime_route import blueprints,controller
from capture_frames import writer

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('rom',type=Path);p.add_argument('core',type=Path)
 p.add_argument('--diagnostic-pits',action='store_true');p.add_argument('--with-b',action='store_true')
 p.add_argument('--frames-dir',type=Path);p.add_argument('--adaptive',action='store_true');a=p.parse_args()
 if a.frames_dir and a.frames_dir.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
  p.error('Keep private frames outside repository')
 bps=blueprints();source=a.rom.read_bytes()
 cart,manifest=build_private_image(source,bps,diagnostic_pits=a.diagnostic_pits,pilot_native_streams=True)
 from pal_native_geometry import allocate_geometry
 from pal_collision_profile import EMPTY
 geometry=allocate_geometry(source,bps,hazard_tile=EMPTY if a.diagnostic_pits else None)
 grids={bp['stage']:{s['id']:s['rows'] for s in bp['screens']} for bp in bps}
 latest=None;last_jump=-100;prev=None;stuck=0
 frames=[];events=[];last=None;samples=[]
 def observe(f,r):
  nonlocal last,latest
  latest=r
  state=tuple(r[i] for i in (0x40,0x72,0x73,0x13,0xa7))
  if f>=680 and state!=last:events.append(dict(frame=f,state=state,x=r[0xc0],foot_y=r[0xc2],carry=r[0x347]))
  last=state
  if f>=680 and (f%10==0 or f in (1195,1215,1220,1361,1365)):samples.append(dict(frame=f,state=state,x=r[0xc0],foot_y=r[0xc2],carry=r[0x347]))
 def keys(f):
  nonlocal last_jump,prev,stuck
  if a.adaptive:
   if f<730:return {3} if 120<=f<=640 and f%90<12 else ()
   if latest is None or latest[0x40]!=4:return ()
   r=latest;step=r[0x73];seg=manifest['segments'].get(step)
   if seg is None:return ()
   row=geometry.manifest['rows'][seg['row']];stage=seg['row'].split('/')[0]
   names=row['screens'];wx=r[0x13]*256+r[0x10]+r[0xc0];y=r[0xc2]
   def tile(x,y):
    if not (0<=x<len(names)*256 and 0<=y<15):return '.'
    return grids[stage][names[x//256]][y][(x%256)//16]
   stuck=stuck+1 if prev==(step,wx) else 0;prev=(step,wx)
   floor=(y+1)//16
   supported=0<=floor<15 and abs(y-floor*16)<=2 and any(tile(wx+dx,floor) in '#=' for dx in (-5,0,5))
   ahead=any(tile(wx+dx,floor) not in '#=' or tile(wx+dx,floor-1)=='#' for dx in (12,34))
   if f-last_jump>31 and supported and (ahead or stuck>5 or (f-750)%89<4):last_jump=f
   k={7}
   if f-last_jump<28:k.add(8)
   if (f-740)%37<12:k.add(0)
   return k
  k=set(controller(f))
  if a.with_b and 740<=f<3000 and (f-740)%37<12:k.add(0)
  return k
 cb=None
 if a.frames_dir:
  a.frames_dir.mkdir(parents=True,exist_ok=True)
  cb=writer(a.frames_dir,'pilot-b' if a.with_b else 'pilot',set(range(700,3000,100))|{1195,1215,1220,1361,1365,1765,1912,1960},frames)
 run(a.core,cart,3000,False,input_schedule=keys,observe_ram=observe,observe_video=cb)
 print(json.dumps(dict(scope='diagnostic controller replay; native low-density pilot, not all placements',
   no_ram_writes=True,diagnostic_pits=a.diagnostic_pits,with_b=a.with_b,adaptive=a.adaptive,
   build=manifest,events=events,samples=samples,frames=frames),indent=2))

if __name__=='__main__':main()
