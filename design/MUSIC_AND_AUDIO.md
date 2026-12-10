# Music and audio direction — Operation Golden Passage

Design only; no new soundtrack has been composed or integrated yet. Preserve the complete original campaign's music, timing, instruments and sound effects unchanged. Use the original NES APU and sound driver where feasible; avoid MP3 overlays, orchestral remixes or modern percussion. PAL timing must match the exact Europe ROM.

## Level cues (proposed)
Track names are references, not verified ROM command IDs. Original soundtrack catalogue: https://www.zophar.net/music/nintendo-nes-nsf/chip-n-dale-rescue-rangers-2 . Verify each cue's actual sound command and banks in local ROM before patching.

| Stage | Musical direction | Type |
|---|---|---|
| 1-1 Night bakery | Warm, playful kitchen theme; use original Restaurant as temporary cue | New original melody, same NES palette |
| 1-2 Cellar | Quieter exploratory theme, staccato bass and alternating pulse voices | New |
| 2-1 Rooftops | Agile night chase, bouncing syncopated rhythm | New |
| 2-2 Flooded collectors | Original Sewer | Existing |
| 3-1 Metro station | Mysterious, spare pulse melody and low triangle bass | New |
| 3-2 Underground express | Rhythmic rail pulse, increasing momentum; distinct Mepps boss cue | New |
| 4-1 Scrapyard | Original Warehouse as initial cue, test suitability | Existing |
| 4-2 Assembly line | Mechanical noise percussion and bright pulse stabs | New |
| 5-1 Test range | Original Future World as initial cue; Robo-Cat battle has own cue | Existing |
| 5-2 Clock tower | Original Clock Tower | Existing |
| 6-1 Airship exterior | Airy heroic ascent, recurring original Golden Passage motif | New |
| 6-2 Bridge/reactor | Tense engine-room cue before final confrontation | New |

## Bosses and story
- Mole: original Boss Intro and Boss theme as first choice; begin when arena locks.
- Mepps: new nimble boss loop, briefly stop it when Zipper is rescued.
- Robo-Cat: original Fatcat Robot theme as initial cue; verify fight duration/loop.
- Fat Cat steam mech: new two-section final boss theme, with short recognizable original Golden Passage motif; transition only at actual phase boundary. If the driver cannot support phase transitions safely, use a single loop.
- Opening theft/museum scene: original Opening ~ News Story as initial cue; transition into a new compact campaign motif.
- Clues/brief dialogue: low-intensity cue; no repeated abrupt restarts when text advances.
- Zipper rescue: short new hopeful motif; after fanfare continue scene/next level.
- Stage complete: original Stage Clear and Extra Life cues where applicable.
- Final chronometer return: new warm resolution theme; original credits music remains in classic campaign.
- Pause/resume, death, retry, game over: preserve original semantics; test sound channel ownership and restoration.

## Technical gate
1. Map music byte in verified stage configs (byte index 19) and locate sound command dispatch, music/SFX priority, driver sequence format, instrument tables, bank switching, loop commands and PAL tick rate. NSF catalogue ordinals are NOT ROM music IDs.
2. First implement cue routing using verified existing in-ROM tracks. Keep classic stage config and story cues unchanged; avoid any global modification shared with classic.
3. Compose new short original NES-compatible loops (rough target 30–60 seconds at game tempo), with unique melodies and a common original campaign motif. Use two pulse channels, triangle bass, noise percussion, and DPCM only if verified supported/needed. Ensure effects can interrupt the appropriate channel without losing music state. No external soundtrack files in APK; no copyrighted extracts in repository.
4. Encode new music into driver-compatible data or verified minimal extension, allocate banks with proof of safe capacity; test original playback before/after. Do not promise new cues until actual driver support is verified.
5. For each of 12 stages, four bosses and story transitions capture local emulator audio and state traces; verify cue starts once, loops without gaps, no stuck notes, correct stop/fanfare, SFX priority, PAL pitch/tempo, pause/resume/save restoration, and Android audio underruns. Never infer audio correctness from video frames alone.
6. Final acceptance: all classic soundtrack unchanged, new cues contextually appropriate and distinct, coherent scene transitions, no requirement to download music.
