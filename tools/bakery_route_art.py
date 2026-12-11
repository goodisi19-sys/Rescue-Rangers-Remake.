"""Warm art compositions for the optional redesigned Bakery geometry."""
from bakery_warm_rooms import build as build_base,arch,shelf,oven,counter,utensils,flour,vent,door,mixer
SCENES={
'S01':[(arch,2,1,1),(shelf,2,6,1),(shelf,2,11,1),(counter,2,6,4),(utensils,2,1,6)],
'S02':[(oven,1,1,1),(shelf,2,6,1),(counter,2,11,3),(utensils,2,11,5)],
'S03':[(flour,2,1,2),(flour,2,4,2),(shelf,2,7,1),(door,3,12,5),(flour,2,1,5)],
'S04':[(oven,1,1,1),(oven,1,6,1),(oven,1,11,1),(vent,2,7,5)],
'S05':[(shelf,2,1,1),(counter,2,6,2),(shelf,2,11,1),(counter,2,6,4),(utensils,2,2,5)],
'S06':[(arch,2,1,1),(mixer,2,5,2),(shelf,2,11,1),(flour,2,13,7)],
'S07':[(vent,2,1,1),(vent,2,7,1),(vent,2,13,1),(oven,1,1,4),(oven,1,11,4)],
'S08':[(shelf,2,1,1),(utensils,2,6,1),(counter,2,11,1),(flour,2,1,5)],
'S09':[(arch,2,1,1),(shelf,2,6,1),(flour,2,1,6),(door,3,12,10)],
'B01':[(shelf,2,1,1),(shelf,2,6,1),(shelf,2,11,1),(counter,2,1,5),(flour,2,13,8),(door,3,1,10)]}

def build(source,blueprint,names,*,objects=True,art=True,collectibles=False,extra_art=()):
    return build_base(source,blueprint,names,objects=objects,art=art,scene_map=SCENES,collectibles=collectibles,extra_art=extra_art)
