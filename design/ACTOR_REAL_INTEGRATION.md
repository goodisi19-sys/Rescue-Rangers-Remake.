# Actor runtime on the exact PAL ROM

## Proven

The actor runtime is installed in a private PAL image with the tick hook and
the stock-loader geometry. Instrumented WRAM writes show `eng_actors_update`
executing in normal gameplay:

- PC `$A2CF` writes the frame counter at `$6002`;
- PC `$A2D9` clears `S_HIT` at `$6006`;
- the bakery publishes a moving-platform rect: count 1-2, rect0
  `(x=0x68, y=0xC8, type=2 platform, size=1)`.

So mechanisms are computed by real 6502 code in the PAL engine. The state block
is at `$6000-$607F` in cartridge WRAM and is not part of the 2 KiB CPU RAM.

## Why nothing is visible yet

A diagnostic OAM write at slot 60 ($06F0) did not survive: the stock game
builds the full OAM page during its own tick, after our `fx_tick` actor update,
and the NMI DMA copies that page. The runtime publishes rects but has no sprite
adapter.

## Required adapter (next implementation)

1. Move actor side effects to **after** the stock tick:
   - change `fx_tick`'s `jmp ORIGINAL_TICK` to `jsr ORIGINAL_TICK`;
   - after it returns, select engine bank, call `ENG_ACTORS_POST`, restore the
     caller bank and return.
2. `ENG_ACTORS_POST` in bank 13:
   - write OAM entries for each published rect into the **game OAM buffer page
     `$0600`** (DMA source is page 6, confirmed at `$C014`);
   - carry the player on platform/conveyor rects by writing the native player
     source variables (`$0314` X, `$02FC` Y) after physics;
   - apply `S_FORCE_X/Y` and trigger native damage/death using the stock hit
     path (still to be traced).
3. Free fixed-bank space: the native geometry does not use `fx_screen`, so a
   private `fixed_actors.s` can omit it and reuse ~55 bytes for the post hook.
4. Verify in Nestopia: sprite visible, player rides, hazard damages, respawn.
5. Then add the themed props (steam, water, cranes, gears, propellers) as
   sprite/nametable animations driven by the same actor table.

No claim of working visible mechanisms is made by this document.

## Working visible mechanism (conveyor)

The post-DMA adapter is implemented and verified:

- `fx_dma` in `engine/fixed_actors.s` hooks the verified `$4014` site
  (`$C012`), selects bank 13, calls `eng_oam_post`, restores the caller bank
  and performs the OAM DMA.
- `eng_oam_post` clears OAM slots 0-15, draws up to four published rects
  (32x8, tile `$97`) and applies `S_FORCE_X` to the native player source
  `$0314/$0320`.
- The conveyor boundary check was fixed for the exact `BY-8 == foot` case.
- The bakery conveyor was moved to the floor cell for the live test.

Real PAL result: two mechanism bars are visible; after walking onto the belt
the player is pushed from X=126 to X=140 with no further input. Actor tests and
`sim_actors` still pass. A 15-frame GIF is local at
`/sdcard/Download/DSH-Go/rr2-mechanics/conveyor.gif`.

Not yet: moving-platform carry, hazard damage/death, background PPU updates,
remaining mechanisms and bosses.

## Safe OAM ownership and platform attempt (current)

`eng_oam_post` now keeps a WRAM record of the 16-slot range it wrote last
frame. At the next call it releases only that range, scans the full OAM page
for a run of 16 all-offscreen slots, and draws there; if no run is free it
draws nothing and never touches a stock sprite. The DMA hook saves/restores the
caller bank, and the adapter saves A/X/Y/P; the bank select is the same native
routine used by the tick wrapper.

Verified on PAL: the conveyor still pushes the player (X 126 -> 140) with the
new allocator, and the moving-platform rect travels (x 66 -> 67 -> ...).
The carry code (`$0314/$0320` delta and foot snap) runs, but the observed
player X did not follow the platform in the current test; carry remains
unverified. Steam damage, background PPU animation and bosses are not done.

## OAM ownership result and carry blocker

The allocator now scans the OAM page after the stock builder and releases only
its own previous range. The bakery scene uses stock sprite slots 1-11, so the
allocator can pick a free four-sprite group; no stock sprite is cleared.

Platform carry still does not move the player. Watchpoints show the only write
to `$0314` in a frame is the camera correction at `PC $EFB4`, which rewrites
the world X before `$A8DC` copies it to `$C0`. Adding the platform delta in the
DMA hook (after the correction) is overwritten on the next frame. The carry
must be applied earlier, in the player/physics or camera phase, or by changing
the scroll delta `$9F/$A0` rather than `$0314`.

Authoring note: the bakery conveyor/moving-platform cells at y=13 put the
sprite rows at y=216, below the floor and HUD; move them to y=12 (rect y=200,
surface 192) for visible platforms and jump-on tests.

## Working moving platform

The broken scan was checking all OAM bytes instead of sprite Y bytes. The
adapter now allocates one free four-sprite group (Y bytes only), releases only
that group, and draws rect0. The bakery moving platform was moved to cell
[4,12] (rect y=200, surface 192).

Verified on PAL with controller input: the player jumps onto the platform,
lands at Y=192, rides it while X changes 72->79, and reverses with the
platform (X 78->72). Horizontal carry uses the rect delta and foot snap; the
platform is drawn only by the DMA hook, physics is separate.

Video: `/sdcard/Download/DSH-Go/rr2-mechanics/moving_platform.gif`.
Still open: vertical carry, steam damage, background PPU animation, bosses.

## Native damage and death

`$03D4` is the stock P1 hit-point byte (ROM Detectives: P1 HP, `$00A7` lives).
`eng_oam_post` now checks published hazard rects against the player and
decrements `$03D4` with a 90-frame guard. Real PAL run: HP fell 3 -> 0, lives
3 -> 2 and the player entered the native death/respawn path (Y=232). The steam
was moved to cell [7,12] for the next visual test. This uses the game's own HP
and lives, not a custom counter.

## Visible hazard and synced damage

The OAM group now holds two platform sprites (16x8) and two hazard sprites
(16x8). The steam hazard rect (third published rect) is drawn with palette 1,
and the native HP check uses the same 16x8 footprint, so the visible jet and
the damage area agree. A PAL capture shows the red platform, the blue hazard
pair and the reduced heart count; the steam GIF is local.

## Original sprite tiles for mechanisms

The adapter now uses stock sprite tiles instead of the solid `$97`:
`$80` is the horizontal beam/platform, `$89/$8A` are steam clouds alternating
by frame, `$9A` is the small warning puff (palette 2). Damage still uses the
visible 16x8 hazard footprint and the stock HP byte.

## PAL two-axis platform adapter

Bank 13 publishes actor rectangles, applies player support and hazard effects in
separate routines, and renders from the current native OAM buffer. Rendering
scans all aligned groups and writes only to offscreen entries. The fixed DMA
wrapper preserves X/Y and the incoming flags before reproducing the stock
`LDA #$06 / STA $4014`. When the mapper lock is set it takes the stock DMA
path directly.

| Range | Purpose |
| --- | --- |
| `$6000–$603F` | Actor state and published rectangles |
| `$6040–$606F` | Dialogue state |
| `$6070–$607F` | Native adapter scratch, previous surface, foot sample, step and damage cooldown |
| CPU RAM `$0600–$06FF` | Stock OAM DMA buffer, offscreen groups only |
| CPU RAM `$0314/$0320`, `$02FC`, `$035C` | P1 horizontal position, foot and vertical velocity |
| CPU RAM `$B8/$C6`, `$3C`, `$03D4` | Native movement/animation state, pressed input and HP |

Bank 13 code uses 3,783 of the 4,096 bytes at `$A000–$AFFF`. The active fixed
bank variant uses 212 of 257 guarded bytes at `$FEDF–$FFDF`. The bank-13
dialogue payload starts at `$B000`.

`python tools/verify_pal_platforms.py ROM CORE` verifies P1 horizontal
carry (X 85–93), vertical carry (foot Y 185–193), jump from the platform,
the no-platform control, identical movement with forced OAM allocation
failure, and six matching stock intro checkpoints. The isolated conveyor
moves from X100 to X140 after input stops. Steam reduces native HP in three
cooldown-separated hits, then native gameplay respawns the player with HP3.
P2 and VBlank queue integration require separate traces and tests.

The second adapter revision runs native support, conveyor forces and hazard
damage after the original gameplay tick. The NMI hook now renders only.
This revision uses 3,812 bytes of the bank-13 code window and 247 guarded
fixed-bank bytes. The PAL proof observed the conveyor move X102→138 after
release and steam hits at frames 795, 886 and 1038 before the native respawn.

A row-scoped `background_palette` record accepts one nontransparent
background color slot from palette 2 or 3 and two NES colors. Game update
alternates the shadow byte at `$058E + slot`; the original VBlank routine
`$C521` transfers it to the PPU. Real PAL replay confirms both shadow
values and changed frames against the no-cycle control. This proof applies
to palette animation. Tile and nametable animation integration remains open.
The separate stock nametable uploader at `$C34F` consumes records in
`$053B` as address-high, address-low, length and payload, with a zero
address-high terminator. It clears the queue cursor at `$053A` and sets
`$60` after consumption. That queue has not been modified.

The two-controller revision extends adapter WRAM through `$608F`: per-player
foot samples start at `$6080`, per-player cooldowns at `$6082`, and the
second conveyor force at `$6084`. Campaign reset clears the full 144-byte
reservation. The fixed variant remains 247 bytes and bank 13 uses 3,905
of 4,096 executable bytes. OAM allocation now proceeds from the trailing
empty groups for native sprite priority and declines rendering when a
trailing group is occupied.

The exact PAL verification selects two players in the stock menu, drives
controller 2 independently and checks vertical carry, jump-off, conveyor
movement and steam HP/respawn while player 1 stays safe. These are isolated
Bakery gameplay scenarios with one supported platform rectangle.

The adapter now checks each published platform rectangle and samples its
previous surface independently. An exact PAL two-controller replay verified
both players riding different vertical platforms at the same time. Walking
off and landing on the floor is tested separately from jumping off. Previous
platform samples occupy `$6085–$608C`, and the two per-frame support flags
occupy `$608D–$608E`. Bank 13 uses 4,005 of 4,096 executable bytes, so 91
remain. The fixed variant still uses 247 of 257 guarded bytes.
