# PAL boss native-progress record

This record is based on the unmodified private Europe PAL ROM (SHA-256
`317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da`) and the
pinned Nestopia PAL core revision `42058b8d0dd3f1cad84dce3ada9cc42724b57e69`.
The ROM and save states are deliberately kept outside the repository.

## Reproducible native damage

`tools/verify_pal_boss_hits.py` captures the original slot 37 arena and supplies
controller input while reading (never writing) CPU RAM.  In the 1200-frame
replay the stock actor in slot 3 (type `$06`) owns health `$03D7`:

| frame | health | player HP | thrown child |
| ---: | :---: | ---: | ---: |
| 928 | 8 -> 7 | 2 | slot 4, type `$43` |
| 1038 | 7 -> 6 | 2 | slot 4, type `$43` |

The run reports `host_ram_writes=0` and `$0073` remains unchanged.  These are
native collision/health updates caused by ordinary controller buttons, not a
test write or a synthetic victory flag.

## Current stopping point

Longer read-only adaptive runs can produce additional native hits, but every
tested policy eventually receives contact/projectile damage; the stock arena
reinitializes and the player dies before `$03D7` reaches zero.  No run has yet
shown the native defeat animation, exit opening, or a step 5 -> 6 transition.

This is an explicit negative result.  The current branch still contains the
separate table-driven runtime documented in `design/NATIVE_ENGINE.md`; it does
not yet provide the PAL reader/object/scheduler bridge needed to run the
expansion through Capcom's native context.  The DSH child-actor findings
(`$86/$87/$C7/$47/$80` through the shared scheduler) are therefore diagnostic
inputs for that bridge, not a replacement boss implementation.

## Acceptance conditions for the next bridge

The first production proof must show, in the same native PAL run and with no
host RAM writes:

1. `$03D7` decreases from 8 to 0;
2. the actor- and audio-side defeat sequence occurs;
3. the stock exit handler advances the level step;
4. a repeated entry after player death does not inherit the defeated state.

Until all four are observed, the expansion must not claim a completed boss or
campaign playthrough.

