# bot/ : an automated Poy Poy player

A small Python package that plays the native port through the runtime's TCP debug server. It was
written to drive the whole PoyPoy Cup progression without a human (see `completion/PROGRESS.md`)
and is kept as the starting point for bots and in-game computer players.

It talks to a headless instance started with `PSX_DEBUG_SERVER=1` (see `docs/TESTING.md`):

```sh
PSX_DBG_PORT=4370 python3 -m bot status            # where the game is, profile, players
PSX_DBG_PORT=4370 python3 -m bot steps start wait:120 cross shot:menu
PSX_DBG_PORT=4370 python3 -m bot lobby zone shop   # walk the Cup lobby player to a trigger
PSX_DBG_PORT=4370 python3 -m bot cup junior        # usher -> whole cup -> back in the lobby
PSX_DBG_PORT=4370 python3 -m bot save              # lobby save terminal
python3 -m bot.card completion/01-junior-cup.mcd   # decode a memory-card image (read only)
```

## Layout

| File | Layer | What it is |
|---|---|---|
| `client.py` | transport | One persistent socket to the debug server: guest frame counter, RAM read/write, pad override, screenshot. No game knowledge. |
| `ram.py` | addresses | Every RAM address used, in one place. |
| `observe.py` | **observation** | `observe(client) -> World`: players, items / hazards, match phase, HUD values, scores. Two bulk reads per call (about 8 ms), so it can run every game tick. |
| `actions.py` | **actions** | A pad action is a set of button names for one guest frame. `Pad.set()` sends it as the PS1 pad word; `dpad_for(angle, cam_yaw)` turns a world heading into D-pad buttons. |
| `policy.py` | **match policy** | `Policy.decide(world, me_index) -> buttons`. Pure function of the observation plus a little memory; never touches RAM. |
| `runner.py` | loop | `play_round()`: observe -> decide -> act once per game tick. `Assist` holds the optional level-B pokes, kept apart from the policy. |
| `nav.py` | **navigation / menus** | Boot -> title -> MODE SELECT, Cup character select, lobby walking by position feedback, glove shop, tune-up shop, Shady Guy, save terminal, usher. |
| `cup.py` | driver | `CupDriver`: usher -> every screen of a cup -> lobby, with per-stage records. |
| `card.py` | check | Reads a `.mcd` image and decodes the Poy Poy save (class, money, gloves, checksum). |
| `__main__.py` | CLI | The commands above. |

`tools/drive.py` and `tools/lobby.py` are thin wrappers over this package, so there is one
implementation of the transport, the waits, the pad and the lobby walking. The exact scripts of the completion run (cup runner
with level-A-then-B fallback, money cups, shopping plan, Shady Guy visits, checkpoint, fresh-boot
verification) are kept as run in `completion/scripts/`.

## Observation interface

`World` (one per call):

| Field | Meaning |
|---|---|
| `scene`, `step` | scene machine: 5 = match, 7 = lobby, ... (`ram.SCENES`) |
| `phase` | 0 intro / between rounds, 1 round running (players accept input), 2 round over |
| `time_left` | round clock in ticks, 30 per second (starts at 3600 = 2:00) |
| `stage` | arena id (`ram.ARENAS`: 1 Flat Land .. 6 Iceberg, 7 King's stage, 0 Practice) |
| `cam_yaw` | camera yaw; the game rotates D-pad input by it |
| `players[i]` | `Player` records, index 0 = player 1 |
| `items` | `Obj` records for the live slots 4..51: rocks, bombs, pickups, hazards, scenery |
| `scores`, `hits`, `coins`, `order` | stage score so far and this round's counters per player |
| `cup`, `cup_stage`, `winner`, `continued` | Cup bookkeeping |

`Obj`: `index`, `x y z` (y negative = up), `yaw` (0..4095; facing `a` looks along `(-sin a, -cos a)`:
0 down, 1024 left, 2048 up, 3072 right), `state`, `type`, `flags`, `timer`, `vx vy vz`, `weight`,
`parent` / `held` (carrier / carried object address), `owner` (thrower + 1 of a flying item), `kind`
(pickup kind), `extent` (collision size). `Player` adds `hp`, `hp_max`, `psy`, `psy_max`, `speed`,
`strength`, `char`, `glove_type`, `glove_level`, `human`, `cpu_state`.

Player states (`observe.ST_*`): 0 free, 1 grabbing, 2 lifting, 3 carrying, 4 charging a throw
(`timer` = charge 0..24), 5 throwing, 6 knocked back, 7 duck, 8 grabbed, 9 carried, 14 jump,
25..42 glove special. Item states: 0 rest, 1 carried, 2 thrown, 3 dropped, 6 exploding, 7+ glove
special in flight.

## Action interface

Buttons: `up down left right cross square circle triangle l1 r1 l2 r2 start select`. With the
stock layout (mods off) a human player has: Cross = pick up / duck / throw (hold to charge),
Square = slam while carrying, Circle = suplex (backward throw) while carrying, Triangle or R1 =
glove special while carrying, Triangle / Circle / Square = jump with empty hands. One decision per
game tick (2 guest frames) is enough; edges matter, so a "press" is one tick down, one tick up.

## The policy, in short

1. Held by an opponent: mash.
2. Carrying: glove special when the PSY gauge allows and a target is roughly in front; inside
   ~800 units slam (target in front) or suplex (target behind), as the CPU players do; otherwise a
   throw when lined up, charged for the distance (`charge_for`, from the launch formula in
   `docs/reference/input-and-throw.md`).
3. Something flying at me, or an armed / grabbing opponent close by: sidestep.
4. Otherwise walk to the best liftable item (rocks and bombs I am strong enough for), collecting
   coins, hearts and PSY pickups on the way.

Measured strength (`completion/PROGRESS.md`): with HARRY and the starting glove it won the whole
Junior Cup but needed about 15 stage tries for the 6 stages; in the Senior Cup it won 3 stages in
12 tries; with the EARTH glove it won 2 Master Cup stages in 6 tries; it lost all 11 one-on-one
fights against King. It out-hits the CPU players but does not stay alive: it knows nothing about
hazards and glove effects.

## RAM addresses and how each was checked

"Observed" = the bot or an earlier test changed something in the running game and watched the
value follow. "Read" = taken from the disassembly of `SLUS_004.86` and consistent with everything
the bot does with it. All addresses are in the boot EXE's data; no overlay.

| Address | What | Check |
|---|---|---|
| 0x800CE62C / 0x800CE634 / 0x800CE63C | scene id / scene step / sub-step (dialog step) | Observed: logged across every screen of three cups; menus are driven by waiting on them |
| 0x800CE624 | game-loop tick counter | Observed: the runner uses it to act once per tick |
| 0x800CE4CC | camera yaw | Read (camera record 0x800CE4A8 + 0x24); sampled during play on Moai Land, Park and Robots: 0 (once 2), and the D-pad moved the player along the world axes, so the rotation of D-pad input by this value is **not verified** |
| 0x800DB090 (`W`) + 0x00..0x30 | button-mask rows | Observed (docs/reference/input-and-throw.md) |
| W+0x39 | player count (2 in the King fight) | Observed: `players` shrinks to 2 on King's stage |
| W+0x3C | match phase 0 / 1 / 2 | Observed: every round start and end |
| W+0x38 bit 7 | a continue was used in this cup | Read (Scene12_Step3 0x8001FA68); behaviour observed: King fight offered on a no-continue Master Cup |
| W+0x48 | round clock, 30 ticks per second | Observed against the on-screen timer |
| W+0x50 | arena id | Observed: changes with the roulette |
| 0x800DB164 + 0x80*i | object records: +0x18/1C/20 position, +0x5A yaw, +0x48 parent, +0x78 held / carrier, +0x54 actor, +0x61 anim, +0x64.. extents, +0x6D owner | Observed (docs/reference/input-and-throw.md; movement test: 35 units per frame in the direction pressed) |
| actor +0x0C type, +0x0E flags, +0x24.. velocity, +0x42 state, +0x50 timer / charge, +0x64 pickup kind | | Observed for players and thrown items; pickup kinds from the dispatch table 0x80079330 (Read) |
| 0x800DCB64 + 0x18*p | stats: +2 heart max, +4 hearts, +8 speed, +0x0A strength, +0x0C PSY max, +0x0E PSY, +0x15 character, +0x16 glove type, +0x17 glove level | Observed: hearts match the HUD and the round ends at 0; CHASE2 special took PSY 20000 -> 11009 |
| 0x800DCBB4 + 4*i | object weight | Read; consistent with which rocks the bot can lift |
| 0x800DCC84 + 0x14*p | CPU controller record (+6 AI state, -1 = human) | Observed |
| W+0x1C4C / 4D | cup id / cup stage counter (6 = King fight) | Observed |
| W+0x1C50 / 58 / 5C / 60 | knock-out order bonus / hits landed / coins / stage score, per player | Read (MatchEnd tally 0x8001C1E4.., 0x8001D760..) and observed: score grows by hits + 2*coins + order bonus (0, 2, 5, 7) + 5*hearts fraction, times (cup + 1) |
| W+0x1CD5 | winner index | Read |
| 0x800DCCFC | Cup profile: +0 money (thousands), +4 low 2 bits class, +6 six 14-bit owned-glove rows (glove id = row*14 + bit), +0x14 owned count | Observed: money and bits change with every purchase, class with every cup; same bytes found at +0x194 of the save file |
| 0x800DB164 (lobby) | lobby player: +0x18 x, +0x20 z, +0x66 room, +0x74 zone | Observed (walking by feedback) |
| W+0x1CE4 | dialog / list cursor | Observed: all shop navigation is by feedback on it |
| 0x800DCD71 | current lobby message id (index into the lobby text table) | Observed: 0x36 = "Data saved successfully.", 0x2A = "Thanks. See Ya." |
| [W+0x1C48]+0x58 | MODE SELECT cursor (0 Exhibition, 1 PoyPoy Cup, 2 Options) | Observed by RAM diff |
| 0x80170000 + [0x80170040] | glove price table while the lobby is loaded (75 u16, thousands) | Observed: equals the prices charged |
| 0x8007A0F0 | glove names, 12 bytes each, 75 entries | Read (ROM); matches the names on screen |

Lobby zone positions and facings are in `nav.ZONES` (tables 0x80010CB8 / 0x80010D08 / 0x80010D14,
Read, and every zone was triggered by walking there).

## Reusing it for an in-game computer player

The game already runs its CPU players through the same pad interface: `Player_Update`
(0x800296E8) asks the AI (`Cpu_UpdateInput`, 0x800353EC) for synthetic *held* and *pressed* words
(controller record +0x0C / +0x10) and feeds them to the same state handlers a human pad drives,
using the per-player button rows at `W`. `Policy.decide()` returns exactly that kind of answer
(a button set per tick), and `World` contains only game state the AI code can read directly. So:

- **Outside the game (now):** drive any pad port with `Pad(client, port=N)` and
  `decide(world, me_index=N-1)`; several bots can share one `observe()` per tick.
- **Inside the game (later):** port `decide()` to C in a mod plugin, hook the entry of
  `Cpu_UpdateInput` (`mod_function_entry_funcs`, see `mods/` and `docs/reference/custom-npc-hook-design.md`),
  fill the observation from the same addresses, and write the two words into the controller
  record instead of sending a pad mask. The button row of each action is `W + row*8 + 2*player`,
  so the plugin presses "the throw row" rather than a fixed button (CPU rows differ from human
  rows: CPU throw is Square).
- Keep `Assist` out of anything shipped: it writes hearts and exists only for the completion run.

## Limits

- Timing is by polling: the debug server has no frame step, so the loop reacts within one or two
  guest frames, not on an exact frame. Results are not reproducible run to run.
- The policy knows nothing about arena shapes, hazards or what each glove special does; it only
  checks that the special fired.
- `cam_yaw` handling is untested (the value stayed 0 in every sample).
