# Bakery route v2 — genuine level-design revision

Owner requested less simplified layouts and more varied platforming, not just another art pass. The original verified blueprint is unchanged. The new candidate is design/variants/bakery-route-v2.json, with the same ten screen IDs, story, two-way secret link and exit to 1-2. No extra campaign levels.

## Changes
- S01 gentle raised worktop and three upper shelves; S02 stepped counter and upper ledges; S03 stepped flour store and climb to the existing secret door.
- S04/S05 split long pits with solid intermediate islands and staggered shelves; S06 quiet multi-level workbench and an underpass; S07 offset pits and higher crossing; S08 retains the actual solid cart footprints and adds shelving; S09 staged descent to the original exit marker; B01 three ascending shelves.
- Upper-region terrain (metatile rows 0–8) increases from 10 to 70 cells, authored bonus marker count 8 to 14. Preserve 15 crate and 8 enemy markers. All new markers have support; every horizontal boundary retains the same low floor. Bonus markers are still design markers, NOT proven collectibles. No new custom mechanism or background animation yet.
- Warm artwork adjusted to avoid intersecting terrain; tools/bakery_route_art.py uses the optional scene_map in bakery_warm_rooms.py. Stock item graphics/palettes retained. First row 185/205 available art tiles. Foreground motifs are still too repetitive; refine silhouettes into shelves, tables and equipment without changing the tested masks.

## Measured real PAL results (exact user ROM, pinned Nestopia)
ROM SHA256 317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da, core revision 42058b8d0dd3f1cad84dce3ada9cc42724b57e69, archive checksums OK.
All ten original and redesigned room-entry diagnostics entered game state 4 at frame 720. Local contact sheet consists of actual emulator output.
A deterministic feedback controller reads prior-frame CPU RAM, chooses RIGHT, A, B only; no RAM writes or teleport. The camera entries below exclude the introduction (initial gameplay starts frame 686).
- Neutral art, no objects, 2900 frames: camera 0–7 entered at 686,928,1056,1184,1312,1440,1568,1696; no fall observed.
- Neutral art with real crate/enemy streams: 686,928,1056,1184,1350,1478,1612,1740; no fall observed.
- Warm art, no objects, 1850 frames: 686,928,1056,1184,1312,1440,1568,1696; no foot Y >224 in active gameplay; reaches camera7/x238.
- Warm art with 14 real crates and 8 native enemies, 1850 frames: 686,928,1056,1184,1350,1478,1641,1769; no foot Y >224 in active gameplay; reaches camera7/x238.
- A simple periodic jump input previously failed in the first pit; this is evidence timing matters, not proof human difficulty is ideal. Optional upper route traversal, all pickups/hits, secret door interaction, S09 continuation, exit to Cellar, and human difficulty still pending. No claim of full-stage completion.

Reproduce structure without ROM: python tools/verify_bakery_route_v2.py
Optional private real-core verification: python tools/verify_bakery_route_v2.py --rom ROM --core CORE
Actual local equivalent ctypes harness executed; shared repository verifier not independently run. ROM-free CI now includes structural checks; inspect its result before merging. Existing art test harness and geometry route are untouched. Do not copy previous timed jump schedules blindly. Codex should integrate this optional variant after native transition/bonus and difficulty QA, preserve classic cartridge. Apply the design principle to the remaining eleven stages individually, not a single repeated layout generator.
