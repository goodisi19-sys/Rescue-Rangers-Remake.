#!/usr/bin/env python3
"""Static check only: vertical *proposal*, not evidence of PAL up-scroll."""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT/'design/art/5-2-clock-tower-vertical-plan.json'
BLUE = ROOT/'design/blueprints/5-2-clock-tower.json'


def verify(plan, blueprint):
    if plan['schema']!=1 or plan['stage'] != blueprint['stage'] or plan['status'] != 'pending_nes_runtime_camera_and_dispatcher_proof':
        raise ValueError('Wrong vertical route proposal or unapproved status')
    groups=plan['segments']
    if [g['name'] for g in groups] != ['lower_clockwork','upper_clockwork','dial_secret']:
        raise ValueError('Unexpected groups')
    screens=[s for group in groups for s in group['screens']]
    lookup={s['id']:(group['name'],s['x'],s['y']) for group in groups for s in group['screens']}
    if len(lookup)!=len(screens) or set(lookup)!={s['id'] for s in blueprint['screens']}:
        raise ValueError('Missing/repeated vertical screens')
    width,height=plan['grid']['width'],plan['grid']['height']
    for group in groups:
        coordinates=[(s['x'],s['y']) for s in group['screens']]
        if len(set(coordinates))!=len(coordinates) or any(not(0<=x<width and 0<=y<height) for x,y in coordinates):
            raise ValueError('Native 8x8 grid overflow/collision')
    main=[l for l in blueprint['links'] if l['type']=='main']
    expected=[f'S{n:02}' for n in range(1,10)]
    if [(l['from'],l['to']) for l in main]!=list(zip(expected,expected[1:])):
        raise ValueError('Source main chain diverged from proposed tower climb')
    for group in groups[:2]:
        points=[(s['x'],s['y']) for s in group['screens']]
        if any(x!=nx or ny!=y-1 for (x,y),(nx,ny) in zip(points,points[1:])):
            raise ValueError('Climb is not upwards')
    required={(x['from'],x['to']) for x in plan['requested_transitions']}
    if required!={('S05','S06'),('S08','B01'),('B01','S08')}:
        raise ValueError('Missing dispatcher or bonus return contract')
    return {'stage':plan['stage'],'main_screens':len(expected),'segments':len(groups),
            'requires_runtime_scroll_up_proof':True,'native_dispatcher_boundary':'S05 -> S06'}


def main():
    result=verify(json.loads(PLAN.read_text()),json.loads(BLUE.read_text()))
    print('PASS STATIC:',json.dumps(result,ensure_ascii=False))

if __name__=='__main__':main()
