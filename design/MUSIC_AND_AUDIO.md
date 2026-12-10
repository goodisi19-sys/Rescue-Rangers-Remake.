# Music and audio — Operation Golden Passage (stock-only, user approved)

User rejected the experimental original compositions on 2026-12-10. Use ONLY
the original Rescue Rangers 2 NES soundtrack and sound effects, unchanged
in arrangement, pitch, tempo, instruments and driver. No new songs, remixes,
MP3 overlays or replacement APU sequencer. Previous audition code is archived
research only; do not include it in game builds or active audio tests.
This document supersedes all earlier music suggestions in level design,
status and work-item descriptions. The classic campaign remains untouched.

## Stage soundtrack (approved direction; thematic assignments)
The source areas are the original nine main PAL area identities used by
inspect_pal_music.py, not soundtrack-list ordinals or arbitrary command IDs.
The track names and original stage identities are cross-checked with
https://www.zophar.net/music/nintendo-nes-nsf/chip-n-dale-rescue-rangers-2
and https://ru.wikipedia.org/wiki/Chip_%E2%80%99n_Dale_Rescue_Rangers_2 .
The selection is a design decision; final listening in actual authored
levels is still required.

| New stage | Original track | Original area | Cue |
|---|---|---|---|
| 1-1 Night bakery | Restaurant | 1-1 | bakery |
| 1-2 Cellar | Warehouse | 5-1 | cellar |
| 2-1 Rooftops | Western World | 7-1 | rooftop_chase |
| 2-2 Collectors | Sewer | 2-1 | sewer |
| 3-1 Metro | Freezer | 4-1 | metro_station |
| 3-2 Express | Harbor | 3-1 | underground_express |
| 4-1 Scrapyard | Warehouse | 5-1 | warehouse |
| 4-2 Assembly line | Clock Tower | 6-1 | assembly_line |
| 5-1 Test range | Future World | 8-1 | future_world |
| 5-2 Clock tower | Clock Tower | 6-1 | clock_tower |
| 6-1 Airship exterior | Harbor | 3-1 | airship_exterior |
| 6-2 Reactor | The Secret Passage | 9-1 | airship_reactor |

Use audio/pal_stock_profile.json (PR #16) as the authoritative machine-readable
mapping. It resolves config byte 19 from the exact locally supplied Europe
ROM and changes only the new campaign stage configs. No adjacent stages use
the same assigned area. Additional levels, if approved, must receive distinct
context-appropriate stock cues and pass the expanded route capacity checks.

## Bosses and story (stock cues only)
| Event | Original track | Trigger |
|---|---|---|
| Mole (2-1) | Boss Confrontation / Boss Intro / Boss | Dialogue, arena entry, active fight |
| Mepps (3-2) | Boss Intro / Boss | Arena entry, active fight |
| Robo-Cat (5-1) | Stages 5 & 6 Boss | Active fight; reserve Fatcat Robot for finale |
| Fat Cat (6-2) | Boss Confrontation / Boss Intro / Stage 7 Boss (Fatcat Robot) | Dialogue, arena entry, entire fight; no arbitrary restart on phase change |
| Opening museum theft | Opening ~ News Story | Opening scene |
| Investigation and clues | Stage 5 Intro ~ The Haunted Warehouse | Selected suspenseful scene; avoid restarting on each text page |
| Capture or threat | Stage 3 Ending ~ Trapped by Fatcat! | Major threat scene |
| Zipper freed | Stage 1 Ending part 2 ~ Whew! | Once on verified rescue event |
| Airship launch | Stage 7 Ending ~ Pursuing Fatcat | Launch cutscene |
| Stage completion | Stage Clear / Stage Clear: Extra Life | Original result flow |
| Bonus room | Bonus Stage | Entry; restore stage cue on return through verified native flow |
| Final escape | Ending ~ Escape | Post-boss scene |
| Museum return and credits | The End | Ending/credits |
| Game over | Game Over | Native game-over flow |

Names are catalogue labels only. Boss/scene command bytes and event hooks are
NOT yet verified; never use NSF list numbers as ROM commands. Keep native
fanfares and SFX priority, avoid abrupt restarts, preserve pause/death/retry
and save/restore. Verify actual cues through local PAL PCM comparisons,
including transition, loop boundaries, and sound effects, and on Android.
Stage config audio selection and two-room switching were already verified
in local experiments; playback across all authored stages is not yet proven.
Do not publish ROM or extracted audio. Final private APK needs no extra audio
files or imports. 
