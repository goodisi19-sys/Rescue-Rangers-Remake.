# PAL soundtrack integration — current verified increment

This branch is stacked on PR #14 (expansion/codex-native-playthrough). The
stock profile is the selected stage soundtrack for the twelve authored
blueprints. User explicitly chose stock-only audio; see design/MUSIC_AND_AUDIO.md. The assignments are project choices based
on original area IDs, not NSF track ordinals. The profile uses eight distinct
stock area assignments, with nine original commands tested independently. Original ROM remains untouched; no ROM or extracted audio is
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
- Use stock music exclusively. Do not compose or integrate new music, replacement drivers or MP3 overlays.
- Bind boss intro/fight, rescue, story, clear and ending cues to actual
  runtime events; verify loop boundaries, death/pause/restart and SFX priority.
- Verify Android audio and save-state behavior. No public ROM distribution.

## Archived, rejected original music audition (2026-12-10)
User rejected these tracks; retained solely as historical research, excluded from active CI and game builds. The following notes describe past experiments, not pending work.
- tools/music_original.py (8ebcd92): original eight-bar motif, two repetitions, three arrangements; two pulse voices, triangle bass and noise percussion. 128 note steps each. PAL timer periods, bounded register values and NMI-synchronized sequencer on an entirely synthetic NROM test cart. No commercial content. The first polling-based draft drifted by four frames per bakery loop; NMI synchronization corrected it.
- Local pinned Nestopia revision 42058b8d0dd3f1cad84dce3ada9cc42724b57e69, archive checksums verified. Two loops per track executed, 50.006978908188586 fps. Exact measured loop lengths: bakery 1536 frames (1474354 stereo sample frames, peak 13726); airship 1792 (1720080, peak 13730); final_boss 1152 (1105766, peak 15129). Audible PCM generated from actual APU, not an external synth; non-silent, varied PCM values checked. This does not certify seamless audio boundaries, subjective quality or in-game sound-effect priority. MP3 previews made locally for user listening only, not game assets.
- tools/test_music_apu.py (cad5a3a) checks loop counter in RAM on a real PAL core; workflow 8300d09 adds synthetic score self-test and pinned-core loop check. These new CI runs are pending at time of writing.
- The synthetic sequencer writes APU registers directly and cannot be dropped into the original game unmodified: it would conflict with its audio driver and interrupts. Do not integrate this score. Only investigate original command dispatch and event hooks for stock cues.
