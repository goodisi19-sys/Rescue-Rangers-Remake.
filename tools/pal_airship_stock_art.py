"""6-1 exterior and 6-2 bridge: private stock PAL diagnostic recipes."""
from pal_scrapyard_stock_art import compile_stock_stage
from pal_bakery_art_v2 import make_room as _room

EXTERIOR = {
'S01': ('crane', [('gantry',1,5),('hatch',11,7)]),
'S02': ('crane', [('column',2,5),('metal',9,8)]),
'S03': ('yard', [('pipe',2,6),('gantry',9,4)]),
'S04': ('crane', [('column',3,4),('column',10,6)]),
'S05': ('workshop', [('pipe',1,3),('hatch',9,4)]),
'S06': ('crane', [('gantry',2,5),('gantry',10,8)]),
'S07': ('yard', [('grille',3,5),('grille',11,6)]),
'S08': ('crane', [('column',4,3),('hatch',10,2)]),
'S09': ('workshop', [('hatch',7,3),('metal',2,6)]),
'B01': ('cache', [('hatch',3,3),('grille',10,5)]),
}
BRIDGE = {
'S01': ('workshop', [('hatch',2,3),('column',12,4)]),
'S02': ('factory', [('pipe',1,2),('pipe',9,3)]),
'S03': ('factory', [('gantry',2,2),('metal',10,5)]),
'S04': ('lab', [('column',2,3),('column',12,3),('joints',6,5)]),
'S05': ('workshop', [('cog',2,3),('cog',10,3),('pipe',6,7)]),
'S06': ('lab', [('gantry',1,2),('column',8,3)]),
'S07': ('lab', [('cabin',2,2),('cabin',10,2)]),
'S08': ('factory', [('column',1,2),('cog',6,2),('column',13,2)]),
'S09': ('factory', [('gantry',1,1),('gantry',10,1),('cog',6,4)]),
'S10': ('lab', [('column',2,3),('hatch',7,2),('column',12,3)]),
'B01': ('cache', [('grille',2,2),('pipe',9,5)]),
}
PALETTES = {'6-1': bytes((15,1,17,33,15,0,16,32,15,7,23,39,15,12,28,44)),
            '6-2': bytes((15,0,16,32,15,1,17,33,15,6,22,38,15,8,24,40))}

def compile_art(source, blueprint):
    stage = blueprint['stage']
    return compile_stock_stage(source, blueprint, stage, {'6-1':EXTERIOR,'6-2':BRIDGE}[stage], PALETTES[stage])

def make_room(source, blueprint, name, art=True, compiled=None):
    return _room(source, blueprint, name, art, compiled or compile_art(source, blueprint))
