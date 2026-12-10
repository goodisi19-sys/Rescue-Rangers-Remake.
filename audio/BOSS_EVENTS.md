# Stock soundtrack: boss activation adapter

User approved stock music only. This branch is stacked on PR #15 at 7c98a5a;
it does not modify DeepSeek's working branch. It complements (does not replace)
the stage and bonus config integration in PR #17. Integrator must combine both
changes on the current DeepSeek base; this branch alone does not include #17.

## Implementation
- engine/actors.s: on boss segment activation calls the stock fixed-bank routine
  $CE20 with $0D (intro). On first intro -> attack calls the same routine with
  the chosen fight command indexed by actor_pack.BOSSES:
  mole=1 -> $1E, mepps=2 -> $1E, robo_cat=3 -> $0E, fat_cat=4 -> $1F.
  Selection is a design choice from three verified original fight families.
  NSF catalogue track names have not been independently proven.
- The already-owned actor flags byte uses bit 3 for one-shot fight music.
  Segment activation resets this byte; attack/vulnerable/phase cycles and
  victory do not reissue the cue. No extra RAM, APU writes or new fixed-bank
  stub. Actual actor RAM and retry handling still require PAL verification.
- Private installer verifies exact original source and the 17-byte
  $CE20 digest (cde77aad76009ab8ccffff1207b89a716cddcce966c4a872e17b645d706616ea).
- Synthetic driver and actor harness observe calls in test-only RAM. Tests
  expect intro at actor frame 0, fight at frame 45, only two calls through
  the complete fight and ten further ticks, no calls in a non-boss segment.
  Synthetic intro timing is intentionally the actor's current 45-frame timer;
  the observed original rooms switched at frame 820 after entry at 686.
  Native cutscene/arena timing must still be reconciled in real integration.

## Real PAL audio command test
Ran a local exact Europe ROM (SHA-256
317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da)
using Nestopia revision 42058b8d0dd3f1cad84dce3ada9cc42724b57e69;
core archive checksums verified. Six separate 1250-frame runs with ordinary
START/right/jump input: original control and five one-byte config-19
substitutions $0D, $0E, $1E, $1F, $1C. For each alternative, all 1250 video
frame hashes matched the control, 562 PCM frame hashes differed starting at
frame 688, music latch remained at its selected command throughout frames
700–1249. Five distinct post-entry PCM hash sequences. This proves these
stock commands are executable and distinguishable in actual game runtime.
It does NOT prove the new actor's calls are executed in an actual new boss
arena, or verify death/respawn, SFX priority, fanfare or the finale.
No ROM, audio, or extracted graphics uploaded.

## Integration blockers and coordination
- Approved story places Mole in 2-1 (rooftops), whereas DeepSeek
  design/actors/campaign_actors.json at 7c98a5a assigns Mole to 2-2.
  Keep music bound to actor identity and resolve this discrepancy with the
  level/actor integrator; do not silently change the actor branch.
- Actual sprite/collision/native readers and actor RAM safety remain open.
  No claim of a completed playable boss battle.
- Reconcile PR #17's stage/bonus cue builder with latest packer/installer.
  Keep stock stage-clear/ending flow; victory-specific command remains
  unverified. No new songs or replacement audio driver.
