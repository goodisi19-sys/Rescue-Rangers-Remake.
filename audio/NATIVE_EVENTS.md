# Original PAL music event contract — verified local probe

Source SHA-256: 317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da.
Nestopia pinned revision 42058b8d0dd3f1cad84dce3ada9cc42724b57e69,
core archive checksums verified locally. No cartridge bytes or extracted audio
are distributed.

## Native interface
- Fixed-bank routine `$CE20` takes the music command in A. Its exact 17-byte
  digest is checked by tools/music_native_events.py. The original stage
  loader calls it at `$D99F` after reading config byte 19.
- `$B6` is the retained command latch; `$F0` is the sound command queue
  (also observed carrying driver status/effect-related values).
- Real core, temporary diagnostic reset, NMI/rendering disabled: the exact
  original routine returned the following latch/queue pairs for five inputs:
  previous 03/44, command 03 -> 03/44; previous 03/44, command 07 -> 07/07;
  previous 0F/44, command 0F -> 0F/0F; previous 03/44, command 79 -> 03/79;
  previous 03/44, command 7F -> 03/7F. This proves duplicate suppression,
  the special 0F retrigger and two control values bypassing the latch,
  not the meaning or audio of every control command.
- No new APU writes, music sequencer, or ROM patch in the release build.

## Read-only original game observation
With scripted ordinary START input up to frame 550 (no further skip):
menu state 2 command 01 at frame 294; opening state 3 command 0F at frame
563; later opening state 3 command 02 at frame 1639. These are native scene
observations, not a claim that the full NSF catalogue names have been mapped.
A faster START replay reaches restaurant: state 4, command 03 at frame 686.
With a one-byte config-19 substitution to stock area 5-1 command 07, latch
07 is observed at the same frame. On real core 1250-frame movement replays,
all frame video hashes matched, first PCM difference frame 688, 562 PCM
frame hashes differ. In both runs the respective music latch stays unchanged
through frame 1249 while sound queue values change with ordinary play.
This verifies cue selection and latch behavior; it does not isolate every
effect or prove sound-channel priority, loop continuity, or native boss
and bonus cues.

## Integration rule
Keep the same native music byte for segments of a stage, and use the stock
dispatcher instead of directly writing the latch/queue or APU registers.
Do not reset or retrigger music for every scroll or dialogue event; same-cue
suppression depends on the native loader not resetting the latch. This has
not yet been verified across the new 46-segment dispatcher. Stage
completion may still play its stock fanfare or reset the sound engine.
Map boss/bonus/ending event commands by tracing an actual original event
or a guarded local driver probe and comparing audio, then bind only verified
IDs to explicit native events. The approved stock-only thematic assignments
remain authoritative. Do not invent a numeric ID from NSF track order.

Local reproduction:
```bash
python tools/music_native_events.py /path/to/nestopia_libretro.so /path/to/local.nes
```
Equivalent standalone local probes produced the observations above; the
committed helper uses the shared replay harness and awaits independent
reproduction. No change to DeepSeek's working branch or original cartridge.

## Stock room events (local real core, 2026-12-10)
Exact source and checksum-verified pinned Nestopia. Ten 1200-frame runs,
including original stage and slot 3 controls. Only first route-table pointer
substituted in memory to select the original room; START input unchanged.
Visual inspection of local frames confirms bonus basketball (slot 9),
choose-a-box (slot 10), and multiple stock boss arenas. No extracted images
or PCM distributed. This is direct stock room selection, not full traversal.

| Stock route slot | Config cue at frame 686 | Native fight cue at frame 820 |
|---|---|---|
| 9, 10 (bonus) | 1C | none observed |
| 5, 14, 42 (boss) | 0D | 1E |
| 32, 37 (boss) | 0D | 0E |
| 50 (boss config) | 0D | 1F |

All ten runs produced 460736 stereo sample frames from frame 720 onwards.
Both bonus rooms retained 1C through frame 1199. Slot 5 returned to 0D at
1102 after the fight cue (reason not verified). Commands 0E/1E/1F are native
fight families observed in these original configs, not independently mapped
NSF labels or assignments to new bosses. New bosses must trigger the same
native audio calls on verified state changes; do not force intro at every
segment or guess the phase. Ending commands still unverified.

Private native builds now resolve bonus cue from the exact stock config
slots 9 and 10; all 12 new bonus segments receive 1C. Continuation configs
restore the owning stage cue. This is config wiring, not a verified
new-campaign door traversal. Reproduce the room trace locally with
`python tools/music_stock_rooms.py CORE ROM` (shared harness wrapper of the
standalone local diagnostic). Boss behavior remains DeepSeek's scope.

## Native SFX entry and player damage

Exact PAL ROM and pinned Nestopia: an isolated enemy-contact replay with native object type 39 changed queue `$F0` to `$25` at frame 752, with a player reaction and invulnerability counter. The no-enemy walking control did not issue this cue. Pickup and throw controls observed `$52` and `$24` respectively; a jump-associated `$72` was observed later in the jump trace, not yet identified as takeoff or landing. PCM differs in the corresponding action windows; the stage latch remains `$03`.

Fixed-bank SFX entry `$CE31` (34-byte SHA256 `055f400f2b804a9cfe964c75a17fc5a208df10537857aba336c55c09764d532b`) was verified using a private in-memory reset diagnostic. It leaves music latch `$B6` intact, accepts effects after a processed queue command, and does not replace pending stage music. The expansion actor runtime now requests `$25` once per accepted hazard hit, not per overlap frame. The native driver's existing priority rules remain authoritative. Synthetic actor tests count calls separately from music. Real expansion hazard playback still requires acceptance replay.

## Native enemy impact cue

Exact Europe PAL, pinned Nestopia: a local one-screen diagnostic placed a stock crate at cell 4 and type-39 enemy at cell 14. Normal controller pickup/throw schedule. Queue `$F0` was `$2D` at frame 821; the same throw without an enemy and the enemy fixture without a throw did not produce `$2D` in frames 740–869. Enemy/object state changed at the impact. PCM differed from the no-enemy throw control in 30/30 frames 820–849; music latch remained `$03`. This establishes an original enemy-impact-associated cue, not a separately identified original boss effect. The expansion reuses it on accepted boss damage only, with player damage prioritized when both occur in one frame. Synthetic tests account for every accepted hit across all four bosses. Actual expansion boss encounters still require controller replay.
