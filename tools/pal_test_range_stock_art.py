#!/usr/bin/env python3
"""5-1 Test range: stage-only PAL visual recipe from original Capcom IDs.

Does not install the new campaign stage, boss, traps, ROM or shared banks.
"""
from pal_scrapyard_stock_art import compile_stock_stage
from pal_bakery_art_v2 import make_room as _diagnostic_room

# Cold blue steel, light warning yellow, deep laboratory alcoves.
PALETTE = bytes((0x0F, 0x01, 0x11, 0x21,
                 0x0F, 0x00, 0x10, 0x20,
                 0x0F, 0x02, 0x12, 0x22,
                 0x0F, 0x07, 0x17, 0x27))

# All decorations come from original stock metatile ID patterns; bosses,
# moving machinery and HUD markings are not painted into the background.
ROOMS = {
    'S01': ('lab', [('cabin',1,3),('gantry',7,2),('metal',11,5),('grille',3,7)]),
    'S02': ('lab', [('column',2,3),('hatch',6,3),('pipe',10,6),('grille',1,8)]),
    'S03': ('lab', [('gantry',1,3),('metal',8,3),('cog',11,5),('column',4,7)]),
    'S04': ('lab', [('cabin',2,3),('column',7,4),('column',12,4),('joints',5,8)]),
    'S05': ('workshop', [('cabin',1,2),('cabin',9,2),('pipe',4,6),('grille',11,8)]),
    'S06': ('lab', [('gantry',1,2),('column',4,5),('cog',10,4),('pipe',9,8)]),
    'S07': ('workshop', [('cabin',2,2),('metal',9,3),('grille',3,7),('drum',11,8)]),
    'S08': ('lab', [('column',1,3),('column',13,3),('cog',6,2),('gantry',4,7)]),
    'S09': ('lab', [('hatch',10,2),('grille',2,3),('metal',7,6),('pipe',11,8)]),
    'B01': ('cache', [('grille',2,2),('cabin',7,3),('pipe',11,6),('drum',3,8)]),
}


def compile_art(source, blueprint):
    return compile_stock_stage(source, blueprint, '5-1', ROOMS, PALETTE)


def make_room(source, blueprint, name, art=True, compiled=None):
    compiled = compiled or compile_art(source, blueprint)
    if name not in compiled[1]:
        raise ValueError('Unknown test range screen')
    return _diagnostic_room(source, blueprint, name, art, compiled)
