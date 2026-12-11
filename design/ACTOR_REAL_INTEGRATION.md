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
