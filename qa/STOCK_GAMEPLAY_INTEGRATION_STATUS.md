# Stock gameplay integration status

Branch: `expansion/stock-gameplay-integration`  
Base: `expansion/central-staging` at `5a618c0c15c32bdd51850a70fb920c5f23a40d9b`  
PAL source: private Europe ROM, SHA-256 `317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da`  
Nestopia: pinned revision `42058b8d0dd3f1cad84dce3ada9cc42724b57e69`

This branch contains no art changes and no changes to the original ROM. The new `design/level-design-v2/1-1-bakery-candidate.json` is an authoring candidate only; it is not the stock PAL configuration schema and is not wired into the campaign build. It must not replace the native PAL route.

## Results on the current staging HEAD

`PAL_ROM=... PYTHONPATH=tools python3 -m unittest discover -s tools -p 'test_*.py' -q`

**131 tests passed.** These are structural, assembler, mapper, synthetic engine, and resource checks. They do not certify a full playthrough.

`python3 tools/pal_campaign_geometry_image.py PAL_ROM design/blueprints/*.json --pilot-native-streams --out private.nes`

**Blocked before emulation:** `S04: terrain code 3 has no native collision binding`.

`python3 tools/verify_pal_runtime_route.py --rom PAL_ROM --core CORE --pilot-native-streams`

The diagnostic route now passes its intended limited check with read-only input: step 0 at frame 630, step 3 at 2721, and Cellar step 4 at 2965. It uses empty diagnostic hazard cells and is not an active campaign clear.

`python3 tools/verify_pal_runtime_route.py --rom PAL_ROM --core CORE --pilot-native-streams --active-route`

The active stock pilot fails closed without removing enemies or prizes. It records HP `3 -> 2` at frame 2347, step 0, camera 5, then the first fall at frame 2431, camera 6, foot Y 237. The run ends before a full Bakery→Cellar clear. This is a reproducible gameplay failure, not a static assertion.

## Integration blockers

1. Hazard code `3` has no verified native collision binding. Mapping it to empty space or to `0xA7` would change the original gameplay semantics and is therefore rejected.
2. The active pilot proves that original stock actor/prize records are present, but the current route still loses health and falls in S07. The exact cause must be localized with native PAL collision/scroll tracing before altering geometry or inputs.
3. The four boss state machines and mechanism state are available as engine-side contracts, but native OAM, collision, thrown-object hit, damage, and victory/exit integration are still not accepted.
4. Bonus-table protection is implemented and tested negatively, but bonus entry, reward, return, checkpoints, death/respawn, and finale remain unverified.

## Required next implementation step

Trace S04/S07 on the original PAL loader with immutable source geometry and read-only RAM/CPU state. Identify the native hazard/scroll/object binding first. Add a guarded PAL binding and an active S04/S07 replay with original enemies and prizes. The acceptance must show normal controller input, HP changes, fall/respawn behavior, camera/step transitions, and no RAM writes. Do not promote the level-design-v2 candidate or diagnostic empty-hazard image into production.

Release status remains **BLOCKED** until the active 1-1→1-2 route, all 12 stages, and all four original-algorithm boss fights pass with the original PAL mechanics.

