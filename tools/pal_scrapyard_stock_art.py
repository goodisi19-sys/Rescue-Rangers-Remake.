#!/usr/bin/env python3
"""Stage 4-1: stock-Capcom-metatile art, authored per screen.

Private, isolated stage-1 diagnostic only. This DOES NOT install 4-1 into the
campaign, add collision types, reserve CHR/PRG/WRAM, or certify playthrough.
All graphics are reused by ID from the exact user-owned Europe PAL cartridge.
No original graphics bytes, screens, ROMs, IPS or screenshots are distributed.
"""

from hashlib import sha256
from pal_bakery_art_v2 import make_room as _diagnostic_room

SOURCE_SHA = '317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da'
# Original PAL stage-1 background bank 15 and metatile table at ROM $C010.
# Metatile payload stays unchanged. A stage-local bronze/steel palette is
# applied in the private diagnostic copy only (no global palette allocation).
SOURCE_CHR_PAGE = 15
BLOCK_TABLE = 0xC010
# Palette indices are authoring colors, not copied copyrighted graphics.
PALETTE = bytes((0x0F,0x00,0x10,0x20,  # distant steel
                 0x0F,0x00,0x10,0x30,  # neutral structural steel
                 0x0F,0x08,0x18,0x28,  # weathered bronze machinery
                 0x0F,0x01,0x11,0x21)) # cooler highlighted metal
STOCK_PALETTE_DEST = 0xF12E
EMPTY = 0x9E
NEUTRAL = 0x93
SOLID_TOP = 0xD3
SOLID_BASE = 0xD8
ONE_WAY = 0xC0
# IDs 40..9F are candidates for the first-stage PAL diagnostic.
# Neither their global collision classification nor release-stage bank access
# is established; verify each stage under its actual gameplay configuration.
DECOR = frozenset(range(0x40, 0xA0)) - {NEUTRAL}

# Patterns are *only* original metatile indices, never extracted art.  Each
# pattern is small (typically 2x2 or 3x3 metatiles = 32/48px on the NES).
PATTERNS = {
    'cabin': ((0x40, 0x42, 0x43), (0x44, 0x45, 0x48)),
    'gantry': ((0x49, 0x4A, 0x4C, 0x49), (0x46, 0x47, 0x4B, 0x46)),
    'column': ((0x63, 0x64), (0x63, 0x65), (0x67, 0x68)),
    'metal': ((0x58, 0x59, 0x5B), (0x5C, 0x5D, 0x5A)),
    'cog': ((0x73, 0x74, 0x75), (0x76, 0x77, 0x78), (0x79, 0x7A, 0x7B)),
    'scrap': ((0x83, 0x84, 0x85), (0x8B, 0x8C, 0x8D)),
    'pipe': ((0x6E, 0x6F, 0x70), (0x81, 0x82, 0x6D)),
    'joints': ((0x53, 0x54, 0x55), (0x56, 0x57, 0x58)),
    'hatch': ((0x68, 0x69, 0x6A), (0x6B, 0x6C, 0x6D), (0x72, 0x70, 0x71)),
    'grille': ((0x4D, 0x4E, 0x4F), (0x50, 0x51, 0x52)),
    'drum': ((0x7C, 0x7D, 0x7E), (0x7F, 0x80, 0x81)),
}

# Distinct skyline / workshop / scrap-yard treatments and hand-placed features.
# Coordinates are local 16x15 metatile cells. A stamping pass never replaces
# an authored collision cell or a gameplay marker with scenery.
ROOMS = {
    'S01': ('platform', [('cabin',1,2),('metal',8,3),('gantry',5,6),('scrap',11,9)]),
    'S02': ('yard', [('scrap',1,5),('drum',7,4),('joints',11,7),('grille',3,9)]),
    'S03': ('crane', [('gantry',2,1),('gantry',6,1),('column',2,3),('hatch',9,2),('scrap',3,8)]),
    'S04': ('yard', [('metal',1,2),('grille',7,2),('column',12,3),('drum',2,7)]),
    'S05': ('workshop', [('cabin',2,2),('cabin',9,2),('pipe',5,6),('grille',10,7)]),
    'S06': ('crane', [('gantry',1,2),('column',10,3),('scrap',3,5),('drum',11,6)]),
    'S07': ('yard', [('cog',2,3),('cog',10,3),('drum',7,6),('joints',12,8)]),
    'S08': ('workshop', [('pipe',1,2),('hatch',8,3),('column',12,3),('grille',3,7)]),
    'S09': ('workshop', [('gantry',1,1),('metal',6,3),('hatch',11,4),('pipe',2,8)]),
    'B01': ('cache', [('grille',2,2),('scrap',7,3),('drum',11,4),('metal',4,7)]),
}


def _paint_backdrop(grid, rows, style, ordinal):
    """Low-contrast stock wall/sky, with original beams and grilles."""
    for y in range(13):
        for x in range(16):
            ch = rows[y][x]
            if ch != '.':
                continue
            if style in ('yard', 'crane'):
                # Exposed night sky above a low scrap-works facade.
                if y < 5:
                    value = EMPTY
                elif y < 9:
                    value = (0x50 if x % 6 == 0 else
                             0x5A if x % 6 == 1 else
                             0x51 if (y+x) % 4 else 0x5D)
                else:
                    value = (0x56 if (x+y) % 4 else 0x58)
            elif style == 'factory':
                # The stock first-stage test has no verified factory-wall
                # collision class below the player's jump corridor.
                # Keep the lower eight cells visually open and non-solid.
                if y >= 8:
                    value = EMPTY
                elif y < 2:
                    value = 0x9F
                elif x % 4 == 0:
                    value = 0x50 if y % 2 else 0x68
                else:
                    value = 0x51 if (x+y)%3 else 0x5B
            elif style == 'lab':
                # Cold test-range walls: broad instrument racks alternating
                # with thin stock metal struts. Keep the lower exit lanes
                # unoccupied by background props; collision stays in rows.
                if y < 3:
                    value = EMPTY
                elif y < 9:
                    if x % 7 == 0:
                        value = 0x50 if y % 2 else 0x68
                    elif y % 3 == 0:
                        value = 0x5B if x % 2 else 0x5C
                    else:
                        value = 0x51 if (x+y) % 4 else 0x56
                else:
                    value = (0x51 if x % 6 else 0x50)
            elif style == 'cache':
                value = 0x9F if y < 3 else (0x50 if x % 5 == 0 else 0x51)
            else:
                # Different industrial architecture: continuous frames and
                # two-row wall panels, punctuated by slim factory supports.
                if y < 3:
                    value = 0x9F
                elif x % 5 == 0:
                    value = 0x50 if y % 2 else 0x68
                elif y % 4 == 0:
                    value = 0x5C if x % 2 else 0x5B
                else:
                    value = 0x51 if (x+y) % 6 else 0x56
            # Narrow riveted bands break up repeated flat background rectangles.
            if y in (5, 9) and (x + ordinal) % 4 == 0 and not (style == 'factory' and y >= 8):
                value = 0x5A if style in ('workshop', 'cache') else 0x5C
            grid[16*y+x] = value


def _stamp(grid, rows, motif, sx, sy, stop_y=13):
    pattern = PATTERNS[motif]
    for dy, line in enumerate(pattern):
        for dx, value in enumerate(line):
            x, y = sx+dx, sy+dy
            if 0 <= x < 16 and 0 <= y < stop_y and rows[y][x] == '.':
                grid[y*16+x] = value


def compile_stock_stage(source, blueprint, stage, scene_map, palette):
    """Produce stage-local PAL pages and a *read-only* original-tiles manifest.

    Returned cartridge differs in 16 palette bytes only; no CHR/bank writes.
    Caller may install each page into the stock room *in RAM* for diagnosis.
    """
    if sha256(source).hexdigest() != SOURCE_SHA:
        raise ValueError('Expected exact Europe PAL source ROM')
    if blueprint.get('stage') != stage:
        raise ValueError('Unexpected stage blueprint: '+str(blueprint.get('stage')))
    from validate_blueprints import validate
    validate(blueprint)
    pages = {}
    counts = {}
    marked = set('PXbe*DC!')
    for ordinal, screen in enumerate(blueprint['screens']):
        name, rows = screen['id'], screen['rows']
        if name not in scene_map:
            raise ValueError('Missing authored room: ' + name)
        style, props = scene_map[name]
        grid = [EMPTY] * (16 * 15)
        _paint_backdrop(grid, rows, style, ordinal)
        for motif, x, y in props:
            _stamp(grid, rows, motif, x, y, stop_y=8 if style == 'factory' else 13)
        # Reserve sufficiently empty space behind gameplay entities and signs.
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                k = y*16+x
                if ch in marked:
                    grid[k] = EMPTY
                elif ch == '#':
                    grid[k] = SOLID_BASE if y == 14 else SOLID_TOP
                elif ch == '=':
                    grid[k] = ONE_WAY
                elif ch == '~':
                    grid[k] = NEUTRAL
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                value = grid[y*16+x]
                if ch == '#' and value not in (SOLID_TOP, SOLID_BASE):
                    raise AssertionError(f'{name} solid cell lost')
                if ch == '=' and value != ONE_WAY:
                    raise AssertionError(f'{name} one-way cell lost')
                if ch == '~' and value != NEUTRAL:
                    raise AssertionError(f'{name} hazard cell changed')
                if ch not in '#=~' and value not in DECOR:
                    raise AssertionError(f'{name} non-solid became opaque collision')
        pages[name] = bytes(grid)
        counts[name] = sum(v not in (EMPTY, NEUTRAL, 0x51, 0x56, 0x9F) for v in grid)
    if set(pages) != set(scene_map):
        raise AssertionError('Scene list does not match blueprint screen IDs')
    original_ids = set().union(*(set(page) for page in pages.values()))
    cartridge = bytearray(source)
    cartridge[STOCK_PALETTE_DEST:STOCK_PALETTE_DEST+16] = palette
    return bytes(cartridge), pages, {
        'original_background_chr_page': SOURCE_CHR_PAGE,
        'original_block_table_rom_offset': BLOCK_TABLE,
        'metatile_ids': sorted(original_ids),
        'new_chr_tiles': 0,
        'new_palettes': 1,
        'diagnostic_palette_copy_size': 16,
        'new_prg_banks': 0,
        'new_wram_bytes': 0,
        'screens': {name: {'decorative_cells': count} for name,count in counts.items()},
        'scope': 'isolated PAL-room art diagnostic, not native campaign installation',
    }


def compile_art(source, blueprint):
    """4-1 scrapyard profile: 10 visual scenes on original stage-1 tiles."""
    return compile_stock_stage(source, blueprint, '4-1', ROOMS, PALETTE)


def make_room(source, blueprint, name, art=True, compiled=None):
    compiled = compiled or compile_art(source, blueprint)
    if name not in compiled[1]:
        raise ValueError('Unknown scrapyard screen')
    # Reuse the stock game's stage-1 PAL screen loader without new engine code.
    return _diagnostic_room(source, blueprint, name, art, compiled)
