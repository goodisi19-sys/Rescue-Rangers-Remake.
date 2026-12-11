# Solo campaign — visual finish pass, 2026-12-11

## Verified gameplay baseline
- Run 48807539684 found and independently replayed a continuous input route through all 12 new levels and four boss fights.
- Fixed input replay 48809003481 verified 109 main rooms, 20,425 gameplay frames, three lives preserved, final save persisted.
- Runs 48809355260, 48811337314 and 48811934285 passed the same complete controller replay following the actor-animation and foreground art changes.
- Run 48811512297 independently navigated from each authored level spawn to its secret door and replayed the entry and return via keyboard input: 12/12. This proves entry/return, not collection of every bonus.

## Visual changes
- Added finish_0.svg through finish_3.svg: all 121 rooms, material-specific foreground tile detailing, metallic rivets, brick/wood/slate/stone surface accents, readability of actual collision top edges.
- Added room-specific decorations, bakery oven racks and baked goods, mixers, cellar casks and bottles, industrial gauges and valves, metro equipment, train fittings, gear and clock details.
- Replaced placeholder sign glyphs with explicit 3x5 pixel lettering.
- Eight actor types have independent movement/anticipation/attack poses; added boss hit flash, defeat sparks, enemy defeat particles. No change to physical bounds or authored level layout.
- Captures from run 48811934137: 121 runtime-rendered PNGs, artifact 16537329919. These are visual fixtures, not a video of the entire playthrough.
- The artwork remains a custom retro approximation. Do not equate complete rendering and regression tests with final artistic approval.

## Android
- Unified Godot 4.5.1 + Nestopia build 48809355143 completed; all ARM64 PT_LOAD segments verified at 0x4000 alignment and full solo replay passed on 4.5.1.
- Local personal packaging on that baseline succeeded: exact PAL hash, APK v2/v3 signature, 16 KiB zip and ELF alignment. No ROM or private signing key is committed.
- Latest visual build 48811934160 must complete before calling that APK validated. The reusable personal packaging tool is tools/package_personal_apk.py.
- No physical Android 17/iQOO test, stable measured device FPS or native audio playback validation yet. Stock landing SFX is the only independently mapped new-campaign effect. Complete original SFX mapping remains open.
- Solo play is the only development priority; do not extend cooperative gameplay.
