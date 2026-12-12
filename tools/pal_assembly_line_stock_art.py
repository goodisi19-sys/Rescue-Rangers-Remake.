#!/usr/bin/env python3
"""4-2 Assembly line: isolated PAL proof using only original metatile indices.

No commercial graphics stored in the repository; no CHR/bank reservations.
Dynamic press/conveyor mechanics are **not** implemented by this art worker.
"""
from pal_scrapyard_stock_art import compile_stock_stage
from pal_bakery_art_v2 import make_room as _diagnostic_room

# Industrial iron with brighter bronze warning fixtures. Stage-local only.
PALETTE = bytes((0x0F,0x00,0x10,0x20,  # distant structural steel
                 0x0F,0x00,0x10,0x30,  # platforms and floor
                 0x0F,0x06,0x17,0x27,  # machines and amber warnings
                 0x0F,0x01,0x11,0x21)) # cooled metal

# Logical 16x15 NES metatile coordinates; 10 mutually distinct rooms.
# Ceiling stamps never create collisions; machine surfaces remain authored '#/='.
ROOMS = {
    'S01': ('factory', [('grille',1,2),('cabin',8,2),('pipe',5,5),('metal',11,6)]),
    'S02': ('factory', [('gantry',1,2),('pipe',9,2),('column',2,5),('drum',11,6)]),
    'S03': ('factory', [('gantry',3,1),('column',6,3),('hatch',10,3),('joints',1,6)]),
    'S04': ('factory', [('column',2,2),('column',11,2),('gantry',4,1),('pipe',5,6)]),
    'S05': ('factory', [('cabin',2,2),('metal',8,2),('grille',2,6),('hatch',11,5)]),
    'S06': ('factory', [('gantry',1,2),('gantry',9,2),('metal',5,4),('pipe',10,7)]),
    'S07': ('factory', [('grille',1,1),('column',4,2),('cog',10,3),('pipe',5,6)]),
    'S08': ('factory', [('pipe',1,2),('pipe',9,2),('gantry',4,4),('drum',11,7)]),
    'S09': ('factory', [('cabin',1,2),('grille',6,2),('hatch',10,4),('pipe',2,7)]),
    'B01': ('cache', [('grille',2,2),('metal',7,2),('pipe',11,4),('drum',3,7)]),
}


def compile_art(source, blueprint):
    return compile_stock_stage(source, blueprint, '4-2', ROOMS, PALETTE)


def make_room(source, blueprint, name, art=True, compiled=None):
    compiled = compiled or compile_art(source, blueprint)
    if name not in compiled[1]:
        raise ValueError('Unknown assembly-line room')
    return _diagnostic_room(source, blueprint, name, art, compiled)
