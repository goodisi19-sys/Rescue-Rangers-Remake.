"""5-2 stock art; diagnostic context only, no vertical loader changes."""
from pal_scrapyard_stock_art import compile_stock_stage
from pal_bakery_art_v2 import make_room as _diagnostic_room

PALETTE = bytes((15,1,17,33, 15,0,16,32, 15,8,24,40, 15,7,23,39))
ROOMS = {
    'S01': ('workshop', [('cog',2,3),('column',7,2),('pipe',11,5)]),
    'S02': ('lab', [('column',1,2),('column',12,2),('cog',6,3)]),
    'S03': ('lab', [('gantry',5,1),('column',6,3),('cog',11,4)]),
    'S04': ('workshop', [('cog',1,2),('cog',11,5),('column',6,2)]),
    'S05': ('workshop', [('hatch',6,2),('column',2,3),('column',12,3)]),
    'S06': ('lab', [('gantry',1,1),('gantry',10,1),('column',7,3)]),
    'S07': ('workshop', [('cog',3,2),('cog',9,2),('pipe',6,6)]),
    'S08': ('lab', [('cog',6,2),('column',2,3),('column',12,3)]),
    'S09': ('crane', [('gantry',1,5),('gantry',10,5),('hatch',7,7)]),
    'B01': ('cache', [('cog',6,2),('grille',2,5),('metal',11,5)]),
}

def compile_art(source, blueprint):
    return compile_stock_stage(source, blueprint, '5-2', ROOMS, PALETTE)

def make_room(source, blueprint, name, art=True, compiled=None):
    return _diagnostic_room(source, blueprint, name, art, compiled or compile_art(source, blueprint))
