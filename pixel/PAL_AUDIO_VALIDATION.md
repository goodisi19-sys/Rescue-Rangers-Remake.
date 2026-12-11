# Godot + original PAL sound driver integration, 2026-12-11

## Verified actual core execution

Private source: exact user-provided 262160-byte Europe ROM, SHA-256
317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da.
Nestopia host core obtained from successful repository CI artifact 16409170719;
revision 42058b8d0dd3f1cad84dce3ada9cc42724b57e69, archive checksums verified.

The SoundRom.java harness installs 135 bytes at verified FF padding FEF0,
changes only the reset vector of an in-memory copy, initializes the stock MMC1
mapping, calls the original command dispatcher CE20, and executes the original
bank-6 sound update at 8000 once per VBlank. The source cartridge is not modified.
No extracted audio files or commercial cartridge data are committed.

Each selected cue was run for 250 frames on the actual PAL core. After
discarding startup frames, each yielded 225568 stereo sample frames at 48 kHz.
All 19 selected cues had distinct PCM hashes and audible, nonzero RMS:
01, 02, 03, 04, 05, 06, 07, 08, 09, 0B, 0C, 0D, 0E, 1B, 1C, 1E, 1F, 18, 1A.
Original command 0F yielded near silence in this harness, so the opening
dialogue uses verified original command 02. Do not treat 0F as a song.
For every tested cue, RAM B6 matched its command.

| Stage command | 60.1 s actual PCM, minimum RMS across one-second windows |
|---|---:|
| 03 | 4581.8 |
| 07 | 3379.8 |
| 08 | 4565.9 |
| 04 | 4034.4 |
| 0B | 2891.5 |
| 05 | 4446.4 |
| 06 | 4024.1 |
| 09 | 4524.2 |
| 0C | 3966.3 |

The nine distinct stage cues continued producing sound throughout the
60-second probes, covering all twelve new stage assignments. These checks
establish actual sound-driver output, not perceptual comparison on Android
or proof of perfectly gapless looping. Android AudioTrack delivery, JNI
launch, pause timing and device stability still require device QA.
A private sound-driver harness supports the verified original landing effect.
It takes a single virtual NES A input for one frame, queues command $72 through
the stock driver's $F0 effect slot, and keeps the current music latch. The
classic emulator continues to handle its own sound effects.

Two controlled original jumps returned to floor height on frames 738 and 761.
In each case the stock effect slot reported $72 one frame before the return
and $F2 on the return. The no-jump control retained $83 at those frames.
On the pinned PAL core, two virtual A pulses at frames 80 and 105 changed
PCM starting at each corresponding frame for music commands $03 and $07.
The music latch retained its selected cue throughout both runs.

Call `MusicSession.playEffect("land")` from the Godot Android bridge on the
gameplay transition from airborne to grounded. It returns false for unmapped
events or an inactive session. The worker combines repeated requests before
its next sound update and keeps pending requests during session startup.
The campaign trigger and Android device playback still require validation.
Jump onset, crate, enemy and player hit, and pickup effects still need
independent command mappings.

## Native campaign and classic integration

The unified APK includes the existing pinned Nestopia classic frontend
and Godot's new campaign. They share the application but the classic
activity runs in an isolated process. The private ROM can be packaged
locally into the APK asset original-europe.nes, avoiding publication of
the commercial ROM in Git history. CI artifacts intentionally exclude it.

CI run 48759135080 passed controller-only geometry replay across all
12 levels and all four boss collision/exit gates. The geometry replay
disables enemies and moving mechanisms; it is not an uninterrupted
combat playthrough. Boss tests use collision fixtures, not completed
normal-controller battles. Do not label the complete campaign finished.
