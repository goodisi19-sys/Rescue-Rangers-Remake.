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

## Review follow-up (pending CI)
- Coordination PR #1 comment 7584289028: addressed test layout isolation via unique per-test paths and restored-opacity assertion.
- Added explicit grounded/airborne/selected-control assertions and pixel-difference checks restricted to character and editor regions, rather than accepting four identical complex frames.
- The new checks require a successful subsequent CI run; artistic review of the screenshot images remains outstanding.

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
