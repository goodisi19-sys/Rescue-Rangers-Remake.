# Development status — 2026-12-10

## Verified baseline
- Branch: remake/visual-first.
- GitHub Actions run 48531223100 completed successfully at commit 20cb362290a6ab3849f137e71250fcfe0dcd8b89.
- Native Godot restaurant trial, ARM64 debug APK, local Ogg picker, vertical throws, crate cover, six individually editable touch controls. The original forest scene is a regression fixture.
- Prior ROM inspection observed the first restaurant screen and ten character metasprites. It did not establish the full level map or exact physics. The repository excludes the supplied ROM.

## Verified visual capture baseline
- Run 48532920983 succeeded for 7dd7e283cab72c944a203c38fe7ce09beb7dae26. Runtime screenshot capture under Xvfb/OpenGL: Chip, Dale, jump, control editor. Screenshot artifact 16399572055 and signed ARM64 debug APK artifact 16399074193 were published in the same run.
- Reject blank or unexpectedly flat captures; attach four PNGs to the workflow.
- Regression tests for independent layout editing, persistence and reset.
- Screenshots are evidence of rendering, not automatic certification of artistic quality.

## Review follow-up (verified)
- Coordination PR #1 comment 7584289028: addressed test layout isolation via unique per-test paths and restored-opacity assertion.
- Added explicit grounded/airborne/selected-control assertions and pixel-difference checks restricted to character and editor regions, rather than accepting four identical complex frames.
- CI run 48536818209 completed successfully, including strengthened graphical checks and isolated settings tests. Visually inspected the previous Chip-start PNG: artwork remains flat and the hero is small; not accepted as final HD art.

## Expanded original-map research (2026-12-10; verified in CI)
- Local diagnostic trace of supplied ROM, frames 719–899, advanced horizontal scroll to 222 NES pixels. Stitched 59 visible whole columns (472 px, 1770 tiles); 84 repeated tile observations differed. This is partial evidence, not a complete or cycle-accurate map.
- Added levels/restaurant_observed_section.json with measured visible platforms and red crate locations. Expanded trial width to 1062 logical pixels, drew two lower chairs and the next table edge, implemented bounded horizontal camera and aligned trial crate positions with the observed map. Movable-object classification and collision geometry remain approximations. The temporary exit is not the original level end.
- Added traversal and camera-boundary tests. CI run 48538253085 succeeded at 6002dd0.

## Visual readability pass (verified in CI)
- 7356b1c: reduced wallpaper contrast, directional warm room lighting.
- 5de8934: larger player rendering, grounding shadow, adjusted carried crate height, health hearts, score display and active touch-button highlights. Collision dimensions and physics were not changed.
- Run 48539688783 completed successfully: 12 base gameplay, 25 restaurant and 8 visual state/difference assertions; APK v1/v2/v3 signature verification succeeded. PNG artifact 16402537797, APK artifact 16402854305. Inspected actual Chip-start frame; improved readability, but vector art is still interim, not production quality.
- Attempted to extend diagnostic ROM trace beyond the earlier 472px capture; execution time limit prevented a new verified result. No new map geometry claimed.

## Remaining
- Production-quality coherent character art and animation; inspect runtime screenshots before claiming HD quality.
- Full original maps, original enemy and boss behavior and physics validation.
- Original soundtrack local extraction/import; physical Android file-picker verification.
- Additional original levels, campaign progression, menu, localization, save/continue, gamepad configuration.
- Stable signing identity; no keys in Git.
- Physical device tests and performance measurement.
- Do not claim completion until these criteria are fulfilled and tested.

## Next actionable work
Inspect the latest GitHub Actions result and runtime screenshots. Correct rendering or CI failures, then prioritize art and evidence-based original level reconstruction. Do not equate a successful APK export with a completed remake.
