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
