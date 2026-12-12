#!/usr/bin/env python3
"""Reproduce audit checks with the exact privately supplied PAL and real core.
Logs stay outside Git. This runner does not equate diagnostic PASS with release
acceptance. A nonzero exit is retained and never rewritten to make a test pass.
"""
import argparse,concurrent.futures,json,os,subprocess,time
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--rom',required=True,type=Path);p.add_argument('--core',required=True,type=Path)
 p.add_argument('--private-dir',required=True,type=Path);p.add_argument('--only')
 a=p.parse_args();root=Path(__file__).resolve().parents[1]
 if a.private_dir.resolve().is_relative_to(root):p.error('Keep raw logs outside repository')
 a.private_dir.mkdir(parents=True,exist_ok=True)
 rom=str(a.rom.resolve());core=str(a.core.resolve())
 positional=['verify_pal_stock_actors','verify_pal_stock_banks','verify_pal_native_prizes',
  'verify_pal_stock_prize_interactions','verify_pal_stock_s04','verify_pal_stock_s04_pickup']
 named=['verify_pal_stock_bonus_bindings','verify_pal_expansion_dialogue_audio',
  'verify_pal_expansion_mechanism_audio','verify_pal_bakery_art_v6','verify_pal_cellar_art_v2',
  'verify_pal_rooftop_art','verify_pal_sewer_art','verify_pal_scrapyard_stock_art',
  'verify_pal_assembly_line_stock_art','verify_pal_test_range_stock_art',
  'verify_pal_clock_tower_stock_art','verify_pal_bank0_combat','verify_pal_sewer_scroll']
 jobs=[(n,['python3','tools/'+n+'.py',rom,core]) for n in positional]
 jobs += [(n,['python3','tools/'+n+'.py','--rom',rom,'--core',core]) for n in named]
 for stage,bp in [('6-1','6-1-airship-exterior.json'),('6-2','6-2-bridge-reactor.json')]:
  jobs.append(('art-'+stage,['python3','tools/verify_pal_airship_stock_art.py','--rom',rom,
   '--core',core,'--blueprint','design/blueprints/'+bp]))
 jobs += [('runtime-route',['python3','tools/verify_pal_runtime_route.py','--rom',rom,'--core',core,'--pilot-native-streams']),
  ('active-build',['python3','tools/pal_campaign_geometry_image.py',rom,
    *map(str,sorted((root/'design/blueprints').glob('*.json'))),'--pilot-native-streams']),
  ('bakery-route-v2',['python3','tools/verify_bakery_route_v2.py','--rom',rom,'--core',core]),
  ('collision-profile',['python3','tools/pal_collision_profile.py','--rom',rom,'--core',core]),
  ('unit-tests',['python3','-m','unittest','discover','-s','tools','-p','test_*.py','-v']),
  ('capture-format',['python3','qa/probe_capture_format.py'])]
 if a.only:
  jobs=[j for j in jobs if j[0]==a.only]
  if not jobs:p.error('Unknown --only name')
 def run(job):
  n,cmd=job;t=time.monotonic()
  try:
   proc=subprocess.run(cmd,cwd=root,capture_output=True,timeout=300,
     env={**os.environ,'PAL_ROM':rom,'PYTHONPATH':str(root/'tools')})
   (a.private_dir/(n+'.stdout')).write_bytes(proc.stdout)
   (a.private_dir/(n+'.stderr')).write_bytes(proc.stderr)
   result=dict(name=n,exit_code=proc.returncode,seconds=round(time.monotonic()-t,3))
  except Exception as exc:result=dict(name=n,error=str(exc))
  print(json.dumps(result),flush=True);return result
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(run,jobs))
 (a.private_dir/'command-results.json').write_text(json.dumps(results,indent=2))
 raise SystemExit(1 if any(r.get('exit_code',1)!=0 for r in results) else 0)

if __name__=='__main__':main()
