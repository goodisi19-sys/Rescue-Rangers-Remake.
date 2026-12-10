# Stock PAL completion cues (real-core diagnostics)

Exact Europe ROM SHA-256 317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da; Nestopia archive checksums reverified. Repeated local controller replays on 2026-12-10. Temporary first-route pointer substitutions and guarded diagnostic tick call to the original completion routine $D5D7; no output ROM.

| Fixture | Observed state / cue progression |
|---|---|
| Stock sublevel | frame 745, state 4, area 0, step 1, cue 03; no results screen during 1300 frames |
| Stock boss slot 5 | 820 fight 1E; 827 state 5; 850 cue 1B; 1194 state 6 cue 10; 1814 state 3 cue 17 |
| Stock final slot 50 | 820 state 5 cue 1F; 843 cue 1B; 1139 state 6 cue 10; 1759 state 3 cue 18; 3494 cue 19; 9495 cue 1A |

No-hook control replays for slots 0, 5 and 50 did not reach results or advance area/step in 1300 frames. Boss and final tests are diagnostic completion calls, not legitimate combat wins. Final fixture explicitly sets native final area and step; never use that shortcut in the expansion runtime. Native ending story graphics and text are not approved expansion content.

Integration: keep stock 1B/10 on actual stage results only, not intermediate segment transitions. Use 18/19/1A for the authored finale when genuine story milestones are available; avoid forcing original story or reset. Native music command interface is $CE20. Do not invent victory events or alter sound driver. Actual new-campaign results and finale remain unverified.

## Exact-ROM installation blockers found in latest DeepSeek handoff
At 1d920ce the proposed fixed area FEC0-FFF9 is not all padding. The actual contiguous FF run is FEDF-FFDF inclusive (257 bytes); outside it original bytes are present. Font region first 640 bytes in stock 8 KiB CHR bank 15 contains nonzero data (185 zero bytes out of the first 640 bytes; the remaining bytes must not be overwritten). Preserve all original graphics; use verified new CHR capacity or a proven unused allocation, not overwriting the existing bank. A synthetic memory-map test alone cannot establish real ROM availability. Fail closed pending safe placement.
