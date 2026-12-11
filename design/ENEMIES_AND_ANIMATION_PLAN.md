# Enemies, animations and placements for the twelve stages

This is the working record for Codex. It uses only **real native object IDs**
from the stock PAL object streams (CadEditor LevelRec), not invented IDs.
Behaviour and animation belong to the stock object ID; the list below assigns
stock IDs to authored markers and describes what to expect.

## Native ID evidence

Extracted from `Settings_ChipAndDale2-All.cs` and the exact ROM:

| Stock level | Objects | IDs used |
| --- | --- | --- |
| 1-1 | 0xE401, 12 | 39 x6, 37 x5, 33 (exit) |
| 1-2 | 0xE426, 15 | 38 x5, 36 x5, 8 x3, 31, 33 |
| 2-1 | 0xE475, 10 | 42 x5, 40, 41, 10, 11, 33 |
| 2-2 | 0xE494, 13 | 41 x3, 43 x2, 42 x3, 40 x4, 33 |
| 3-1 | 0xE4C0, 28 | 57 x9, 60 x5, 61 x3, 44 x6, 7, 12, 26, 29, 32, 33 |
| 4-1 | 0xE5BB, 25 | 49 x6, 48 x4, 50 x7, 13 x7, 33 |
| 5-1 | 0xE55B, 14 | 21, 32, 40, 60, 61, 77, 88, 94, 104, 110, 120, 124, 126, 33 |
| 5-2 | 0xE588, 15 | 62 x5, 45 x4, 46, 35, 47, 33, 64 |
| 6-1 | 0xE519, 21 | 51 x7, 15 x6, 56 x3, 16 x2, 17 x2, 33 |

`33` closes 1-1, 1-2, 2-1, 2-2, 3-1, 4-1 and 6-1: it is the native level
exit/door. Boss levels end with IDs 63–70.

## Marker bindings

`design/native_object_bindings.json` assigns one stock object ID to `b`
(throwable/box) and one to `e` (enemy) per stage, and prize type `1` to `*`.
The authored marker coordinates are the placement source:

- object byte 0 = `16 * layout_cell_x + marker_x`
- object byte 1 = `16 * layout_cell_y + marker_y`
- object byte 2 = native object ID
- prize byte 0 = `16 * ordinal + marker_x`
- prize byte 1 = `16 * marker_y + prize_id`
- records end with `$FF`.

Counts per screen already exist in the blueprints (for example 1-1 S02 has
2 enemies, 3 boxes; 2-1 S06 has 2 enemies, 1 box; 6-1 S08 has 2 enemies).
Codex should encode them with `tools/native_stage_records.py` and point the
stage config object/prize pointers at the generated streams.

## Per-stage enemy roster and animation

| Stage | Enemy IDs (e) | Box IDs (b) | Animation / behaviour |
| --- | --- | --- | --- |
| 1-1 bakery | 39 | 37 | ground patrol, walk cycle with edge turn; boxes are throwables |
| 1-2 cellar | 38, 8 | 36 | slow ground patrol + small pest scuttle; boxes at shelves |
| 2-1 rooftops | 42, 40 | 41 | roof patroller with short hops; wind pushes boxes |
| 2-2 sewers | 42, 43 | 40 | water-line patroller; emerge/submerge cycle |
| 3-1 metro | 57, 60 | 44 | rail walker; sparking/electrified variant |
| 3-2 express | 61, 60 | 44 | fast carriage patroller; ceiling drop |
| 4-1 scrapyard | 49, 50 | 48 | slow heavy robot; magnetic crane hazard |
| 4-2 assembly | 55, 54 | 54 | conveyor rider; press-timed patrol |
| 5-1 test range | 60, 61 | 61 | electric-floor walker; moving-platform guard |
| 5-2 clock tower | 62, 45 | 45 | pendulum/gear guard; vertical patrol |
| 6-1 airship | 51, 15 | 56 | flying/steam vent enemy; wind gusts |
| 6-2 reactor | 51, 56 | 56 | reactor guard; steam and electric traps |

Animation note: these IDs carry their own stock animation tables. Do not
re-author frames; verify the visible sprite/behaviour per ID in Nestopia and
swap the binding if an ID turns out to be scenery instead of an enemy.

## Background animated objects

Use the existing nine mechanisms (`engine/actors.s`) and stock animated
objects; do not create a new animation engine.

| Stage | Animated background | Mechanism / stock source |
| --- | --- | --- |
| 1-1 | oven glow, window light, steam from pots | palette cycle + steam valve (1) |
| 1-2 | dripping pipes, swinging lamp, barrel lids | stock object IDs 8/31 + wind (9) |
| 2-1 | blinking windows, antenna, wind | palette cycle + wind (9) |
| 2-2 | flowing/rising water, valve | rising water (3) + steam valve (1) |
| 3-1 | train lights, electric rail, conveyor | electric trap (6) + conveyor (4) |
| 3-2 | moving carriage platform, press, sparks | moving platform (2), press (5), electric (6) |
| 4-1 | crane magnet, gears, sparks | magnetic crane (8), gear (7), electric (6) |
| 4-2 | conveyor, press, robot arms | conveyor (4), press (5), gear (7) |
| 5-1 | electric floor, test pistons, steam | electric (6), press (5), steam (1) |
| 5-2 | gears, pendulum, clock hands | gear (7), press (5), moving platform (2) |
| 6-1 | propellers, wind, steam vents | wind (9), steam (1), crane (8) |
| 6-2 | reactor arcs, steam, rotating gears | electric (6), steam (1), gear (7) |

For animations that are **background tiles** in the stock game (water,
windows, gears), prefer palette cycling or the stock animated object IDs; do
not add new CHR unless a themed tile is missing.

## Placement rules

- `e`: place on a standable cell at least 3 cells from the entry `P`, never
  inside a hazard; keep two enemies apart by ≥4 cells.
- `b`: place on a wide floor or a platform top; keep one box within reach of
  each boss arena entrance.
- `*`: place along the intended route, at least two cells above a floor.
- `D`: door cells use the authored marker; the exit object 33 stays at the
  final cell of the row.
- Do not move collision terrain to make markers fit; move the markers.

## Codex checklist

1. Encode every stage with `native_stage_records.py` using the bindings JSON.
2. Place the streams in bank 3 (object/prize pointers in config bytes 15/13)
   and keep each stage's stream span disjoint.
3. Spawn each stock ID in Nestopia and record its visible animation; replace a
   binding if it is scenery.
4. Verify boxes are throwable and enemies damage/are damageable.
5. Add the background mechanisms per the table and verify fair warnings.
6. Re-capture screenshots for all twelve stages after placement.
