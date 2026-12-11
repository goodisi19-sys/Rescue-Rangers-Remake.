# Actors, bosses and mechanisms (native campaign)

Status: IMPLEMENTED and synthetically VERIFIED on the synthetic mapper-1
cartridge.  Real PAL integration of collision, sprites and boss behaviour is
still BLOCKED on the native reader/sprite hooks described in
`design/NATIVE_ENGINE.md`; this runtime never edits the metatile map and does
not replace the original physics.

## Data and runtime

`design/actors/campaign_actors.json` is the authored campaign configuration.
`tools/actor_pack.py` validates it and emits three tables into engine bank 13:

| Table | Address | Record |
| --- | --- | --- |
| stage actor index | `$9300` | offset (u8), 0, count, boss id |
| actor pool | `$9340` | 12 bytes: type, behaviour, x, y, p0..p5, row, flags |
| row table | `$9A00` | one native row index per campaign step |
| boss phases | `$9B00` | per boss id: hp, phase count, four 6-byte phases |

`engine/actors.s` runs in the engine bank and is called from `fx_tick` before
`eng_tick` on every active gameplay frame.  A guarded state block at
`$6000-$603F` (magic `DS`, configurable at build time) holds:

* frame counter, player HP, invulnerability timer, hit flags, effect flags;
* boss HP, phase, timer, state, flags, exit latch, ammo;
* up to four published rects and the signed push forces.

Actors are bound to a native row: the row table maps the current campaign step
to its native row and only actors with that row run.  Re-entering a segment
resets boss and exit state but keeps player HP and ammo; a new segment
initializes on the first frame (initial step sentinel `$FF`).

## Mechanisms

| Behaviour | Params | Output |
| --- | --- | --- |
| `steam_valve` | period, open frames, vent height | hazard rect, warning effect |
| `moving_platform` | axis, shift, mask | platform rect, triangular motion |
| `rising_water` | start y, shift | water level, hazard at the surface |
| `conveyor` | direction, speed | platform rect, signed horizontal push |
| `press` | period, down frames | crusher hazard, warning effect |
| `electric_trap` | period, on frames | hazard rect, warning effect |
| `gear` | shift, mask | moving hazard |
| `magnetic_crane` | shift, mask | moving platform, lift force |
| `wind_gust` | period, on frames, direction | signed horizontal push |

Motion uses a shift/mask triangle wave (mask must be `2^n-1`), so no division
is required.  Periods are in PAL frames and use the low byte of the frame
counter (cycles up to 255 frames).

## Bosses

Four configurable fights share one state machine
(`intro -> attack -> vulnerable -> intro`), phase data and a single attack
renderer:

| Boss | Behaviour | Notes |
| --- | --- | --- |
| Mole | emerge from cover, thrown box | vulnerable after emerging; 2 phases |
| Mepps | jump, thrown object | rest window; 2 phases |
| Robo-Cat | dash, electric discharge | control block window; 2 phases |
| Fat Cat | slam and steam vent | second phase at half HP, faster |

Rules enforced by the runtime:

* damage is accepted only during a vulnerable window and only through
  `S_INPUT_HIT`, which the native adapter sets when a thrown/stock object hits;
* an accepted hit starts a 40-frame boss invulnerability timer;
* the second phase starts at half HP, adds two ammo units and shortens timers;
* `hp == 0` clears the fight, latches `S_EXIT=1` and stops the state machine;
* the boss-exit trigger (`kind 4`) passes only when `S_EXIT` is set, otherwise
  the boundary does nothing;
* player damage respects a 90-frame invulnerability timer; `HP == 0` sets the
  death bit for the adapter.

## Native adapter contract

The runtime publishes, it does not mutate native state:

```
S_HIT        bit0 player hit, bit7 player death
S_FORCE_X/Y  signed push (conveyor, crane, wind)
S_RECTS      up to 4 x (x, y, type, size): type 1 solid, 2 platform, 3 hazard
             size 0 16x16, 1 32x8, 2 32x24, 3 16x24, 4 32x32
S_WATER      current water level (0 inactive)
S_EXIT       boss defeated, exit open
S_BOSS_*     HP, phase, state, flags for HUD/sprites
```

The adapter (to be written once the native sprite/object hooks are traced)
turns rects into native collision/sprite entries, applies forces to the player
and forwards native object hits through `S_INPUT_HIT`.  This is why the
runtime can be verified without a commercial ROM: only the computation is
native 6502, the presentation boundary is explicit.

## Verification

`tools/sim_actors.py` assembles the same engine sources and calls
`eng_actors_update` frame by frame from a fixed-bank service stub:

* all nine mechanisms (warning, hazard, platform motion, water, force signs);
* all four boss fights to zero HP, including phase two, ammo gain and the exit
  latch;
* the boss-exit gate (closed without victory, open after);
* player damage, invulnerability and death.

Run:

```bash
cd tools
python3 actor_pack.py self-test
python3 sim_actors.py
python3 test_actors.py
```

`tools/sim_engine.py` additionally runs the complete 46-segment campaign with
the actor tables installed and the boss-exit triggers active.

## Remaining work

1. Trace native sprite/object allocation and the thrown-object hit path on the
   exact PAL cartridge; wire `S_RECTS`, forces and `S_INPUT_HIT` to it.
2. Verify mechanism timing and boss telegraphs against PAL frame pacing.
3. Assign the stock rescue-rangers music cues to boss phases (stock only; no
   new compositions, no sound-driver changes).
4. Add the boss HUD and warning animations through the native sprite path.
