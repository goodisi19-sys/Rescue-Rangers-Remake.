# PAL adapter proposal — pending runtime approval

## Measured baseline
Run `python tools/verify_pal_enemy_impact_audio.py --rom <private PAL> --core <pinned core>` from the baseline devkit. Local run returned cue 0x2D at frame 821, 29 distinct PCM frames, music latch 3. Four 900-frame runs: enemy+throw, empty+throw, enemy+held, repeat. Fixture enemy state $03CC changes 1 to 0 at impact. This is a stock enemy diagnostic, not a boss hit. The audio cue and fixture slot are observation signals, not safe global hooks.

## Proposed contract for runtime owner
- Identify the actual native thrown-object collision branch and slot lifetime before selecting a hook. Do not infer a hit solely from audio cue or carry marker $0347.
- Validate thrown state, overlap with current vulnerable boss bounds, and one event per projectile lifetime. Set S_INPUT_HIT only from this validated native event; actor update consumes and clears it once. No direct HP writes by the adapter.
- Native player health and invulnerability are authoritative. S_HP/S_IFRAME remain synthetic harness fields until the native damage request path is approved; do not apply both damage sources.
- Rider contact must use previous platform surface, descending foot crossing, horizontal overlap and native collision result. Apply measured displacement once before native movement resolution, not twice via OAM and physics.
- Runtime owner to approve call site, bank restore, A/X/Y/P preservation, frame order, camera coordinate conversion, OAM budget and CHR compatibility. No new address allocation in this proposal.

## Acceptance
One live conveyor or moving platform with rider/non-rider controls; one Mole arena with native thrown crate hit, miss and held-crate controls. Observe actual HP delta, projectile consumption, invulnerability and exit gating. No RAM injection or forced victory. Diagnostic arena entry is distinct from campaign traversal. Capture private PAL frames and report reproducible input. Check classic campaign isolation and no double damage.
