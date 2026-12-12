"""Opt-in low-density pilot, without changing authored blueprints or runtime."""
import copy
from stock_actor_bindings import bind_stage

# Coordinates are existing markers only; empty rooms are intentional controls.
PILOT = {
 '1-1': {'S01': [(5,12,'b')], 'S02': [(8,12,'b'),(5,12,'e')], 'S03': [], 'S04': [(6,10,'e'),(10,10,'b')], 'S05': [], 'S06': [(13,12,'b')], 'S07': [(9,9,'e')], 'S08': [(10,12,'b')], 'S09': [], 'B01': []},
 '1-2': {'S01': [], 'S02': [(2,12,'b'),(7,12,'e')], 'S03': [(6,12,'b')], 'S04': [(7,12,'e')], 'S05': [], 'S06': [(4,11,'b')], 'S07': [(3,12,'b'),(12,12,'e')], 'S08': [], 'B01': []},
}

def pilot_blueprint(stage, blueprint):
    if stage not in PILOT or blueprint.get('stage') != stage:
        raise ValueError('Pilot only supports bakery and cellar')
    bp = copy.deepcopy(blueprint)
    if set(PILOT[stage]) != {s['id'] for s in bp['screens']}:
        raise ValueError('Pilot screen set changed; review placements')
    for screen in bp['screens']:
        keep = set(PILOT[stage][screen['id']])
        found = {(x,y,c) for y,row in enumerate(screen['rows']) for x,c in enumerate(row) if c in 'eb*'}
        if not keep <= found:
            raise ValueError('Pilot marker moved; review placements')
        screen['rows'] = [''.join(c if c not in 'eb*' or (x,y,c) in keep else '.' for x,c in enumerate(row)) for y,row in enumerate(screen['rows'])]
    return bp

def bind_pilot(stage, blueprint, slots, profile, rom):
    return bind_stage(stage, pilot_blueprint(stage, blueprint), slots, profile, rom)
