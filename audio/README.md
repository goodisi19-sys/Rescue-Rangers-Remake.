# PAL soundtrack integration — current verified increment

This branch is stacked on PR #14 (expansion/codex-native-playthrough). The
stock profile is a temporary stage soundtrack for the twelve authored
blueprints, not new compositions. The assignments are project choices based
on original area IDs, not NSF track ordinals. The profile uses nine distinct
stock commands. Original ROM remains untouched; no ROM or extracted audio is
stored in GitHub.

## Build
Compile the campaign catalog with tools/compile_campaign.py. With the local
native config manifest (stage ID -> config file) and optional expanded
pre-route cartridge, invoke:
```bash
python tools/music_campaign_entry.py original.nes catalog.json native-configs.json personal-expansion.nes --cartridge local-expanded-pre-route.nes
```
The adapter resolves the exact source's stock music bytes using
pal_campaign_data.py, modifies only byte 19 of each native stage config,
and installs the normal independent route. All twelve configs must be
provided. The current native selector limit is twelve; do not silently
truncate future extended campaigns.

## Verification
```bash
python tools/test_music_campaign_entry.py
python tools/music_probe_pal.py /local/nestopia_libretro.so original.nes
python tools/music_probe_pal.py /local/nestopia_libretro.so original.nes --transition
```
The local diagnostic equivalent was run with exact Europe ROM SHA-256
317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da and
Nestopia revision 42058b8d0dd3f1cad84dce3ada9cc42724b57e69 (verified archive checksums).
Nine music config commands 03,04,05,06,07,08,09,0B,0C tested for 1250 frames
each; original repeated once. After frame 720: 508729 stereo sample frames
per run, nine different PCM hashes, identical video hashes. Baseline
repeat identical. PAL 50.00698 fps, output 48 kHz. No audio dumped.

Second experiment: two native slots, original completion hook and controller
input. Only the second configuration's music byte differs (03 vs 07).
1250 frames per variant; first room at frame 686, native route step advances
745, second room 768, first differing PCM frame 769. All pre-769 PCM frame
hashes, full video hashes and observed game state/camera/route traces
identical. 481 differing PCM frame hashes thereafter. Both use identical
geometry; the experiment is not a full authored level traversal.

These are real local experiments with equivalent standalone diagnostic
scripts; the committed probe imports the project's helpers and awaits
independent reproduction. CI runs host contract tests without proprietary ROM.

## Remaining
- Verify actual authored levels and exits as they become executable.
- Compose and encode new NES music after native driver format and channel
  priority are verified. No MP3 overlays.
- Bind boss intro/fight, rescue, story, clear and ending cues to actual
  runtime events; verify loop boundaries, death/pause/restart and SFX priority.
- Verify Android audio and save-state behavior. No public ROM distribution.
