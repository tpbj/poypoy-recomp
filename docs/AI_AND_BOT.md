# The automated player and the game's computer players

Three things live here: the `bot/` package that plays the game from outside, what is known
about how the game's own computer players decide, and where a custom computer player could
be hooked in. The first exists and was used; the second is a reading of the code; the third
is a design that has **not been built or tested**.

## 1. `bot/`: playing the game from outside

A Python package that observes the game through the debug interface and presses pad buttons.
It played the whole PoyPoy Cup progression for the test of this port
([completion/PROGRESS.md](../completion/PROGRESS.md)) and is kept as the starting point for
bots and in-game computer players. Full description: [bot/README.md](../bot/README.md).

```sh
tools/test/headless/run_headless.sh 4372 &          # an instance to talk to (TESTING.md)
PSX_DBG_PORT=4372 python3 -m bot status             # where the game is, profile, players
PSX_DBG_PORT=4372 python3 -m bot cup junior         # play a whole cup from the usher's desk
python3 -m bot.card completion/06-complete.mcd      # decode a save file (no game needed)
```

| Layer | File | Role |
|---|---|---|
| transport | `client.py` | one socket to the debug server: frame counter, RAM, pad, screenshot |
| addresses | `ram.py` | every RAM address used, in one place, each marked observed or read |
| observation | `observe.py` | `observe(client) -> World`: players, items, hazards, phase, clock, scores; two bulk reads (about 8 ms) |
| actions | `actions.py` | a set of button names per frame; `dpad_for(angle, cam_yaw)` |
| policy | `policy.py` | `Policy.decide(world, me_index) -> buttons`; a pure function of the observation plus a little memory |
| loop | `runner.py` | observe → decide → act once per game tick; `Assist` holds the optional heart pokes, kept apart from the policy |
| navigation | `nav.py` | menus, lobby walking by position feedback, shops, save terminal, usher |
| driver | `cup.py` | a whole cup, screen by screen |

What the policy does, in order: mash when held by an opponent; when carrying, fire the glove
if affordable and a target is in front, slam or suplex at close range, otherwise throw with
a charge chosen from the launch formula; sidestep incoming objects; otherwise walk to the
best liftable item, collecting pickups on the way.

How good it is (measured in the play-through): it won the whole Junior Cup by pad input alone
but needed about 15 stage tries for 6 stages; 3 Senior stages in 12 tries; 2 Master stages in
6 tries; it lost all 11 one-on-one fights against King. It out-hits the computer players but
does not stay alive: it knows nothing about arena hazards or glove effects. The complete save
was therefore earned with assistance on the harder stages (own hearts kept full, opponents'
drained to one, the last hit real); the log says which stage got what.

Limits: it polls, so it reacts within one or two frames rather than on an exact frame, and
runs are not reproducible. `completion/scripts/` holds the exact scripts of the play-through
as they were run (set `POYPOY_CUP_WORK` to a private build copy with its save folder).

## 2. How the game's computer players decide

**Static reading only**: nobody has traced these routines in a running game beyond seeing
the synthetic pad words appear. Names are the guessed names in `symbols.toml`. Everything,
routine by routine with addresses: [reference/cpu-players.md](reference/cpu-players.md),
[cpu-players-pseudocode.md](reference/cpu-players-pseudocode.md),
[cpu-players-data.md](reference/cpu-players-data.md).

- **A computer player is a virtual pad.** A seat is human when the s16 at `ctl+6` is −1
  (`ctl = 0x800DCC84 + 0x14·player`). Otherwise `Player_Update` calls
  `Cpu_UpdateInput(ctl, player)` (`0x800353EC`), which writes a held word to `ctl+0x0C` and
  a newly-pressed word to `ctl+0x10`. From there the path is the same as for a human: the
  same state handlers, the same button rows. The AI never changes a player's state directly.
- **A 15-state plan machine** in `ctl+6` (handler table `0x800793B8`), re-planned by
  `Cpu_Think` (`0x800354C0`) when the plan timer `ctl+8` runs out or the player is knocked
  back.
- **Targets.** With free hands: the nearest pickup if there is one; otherwise, by a
  per-character percentage (50 to 98 %), the nearest liftable item within 3500 units, else a
  player. In the Cup, player 1 is picked on with a probability that rises when the human
  wins rounds.
- **Movement.** Heading to the target, re-aimed every `(256 − level) >> 3` ticks, as one of
  8 camera-relative D-pad directions. After bumping into something: mostly a random heading,
  sometimes a jump.
- **Carrying.** Decide at once or walk closer first; glove special if affordable and a
  per-character percentage (20 to 40 %) hits, otherwise a throw. The throw is held longer
  only while the target is more than 6000 units away. At close range: slam in front, suplex
  behind.
- **Defence.** Only in three of the plans and only while an "alert" bit is set (rolled at
  each re-aim, more likely at higher levels): duck under falling objects, sidestep or dodge
  others.
- **Difficulty** is one level byte `ctl+4` (0..255) plus handicap flags `ctl+5`. Exhibition:
  Options COM Lv 0 / 1 / 2 → level 32 / 96 / 160. Cup: 48·COM + 32·(cup+1) + 8·round, minus
  32 except in the Master Cup, with handicaps in early rounds. Attract demo: level 64, all
  four seats computer-controlled (the demo is live AI, not a recording).
- **Randomness** is the BIOS `rand()`, shared with items and effects.
- **King** (character `0x0E`) does not use any of this: a separate 10-entry state table
  moves and animates him directly.

Six oddities found in the code (a register used before it is set in `Cpu_Think`, a range
test that can use the wrong opponent's distance, and so on) are listed in the reference note
with their addresses. They matter to anyone calling these routines from new code.

## 3. Hooking in a custom computer player

**Untested design.** [reference/custom-npc-hook-design.md](reference/custom-npc-hook-design.md)
has the full proposal; the essentials:

- **Hook point:** the entry of `Cpu_UpdateInput`, `0x800353EC` (first instruction word
  `0x27BDFFE0`; one caller, at `0x8002980C`). Arguments: `$a0` = `ctl`, `$a1` = player index.
  It is called once per tick per computer seat while the round is running, immediately before
  that player's state handler.
- **Contract:** write the u32 held word to `ctl+0x0C` and the u32 newly-pressed word to
  `ctl+0x10`, then return. Build presses from the button rows (`W + row·8 + 2·player`), not
  from fixed buttons: the computer players' throw row is Square, a human's is Cross.
- **Mechanism:** the framework's function-entry replacement (`mod_function_entry_funcs` in
  `game.toml` plus `psx_mod_set_function_replacement` in a plugin; returning 0 falls through
  to the stock AI). That needs a regeneration of `generated/`. The alternative with the
  mechanism this repository already uses is an instruction site at `0x80029814`, right after
  the stock AI ran, overwriting its two words.
- **Observation:** everything `bot/observe.py` reads is ordinary game RAM the plugin can read
  directly with the same addresses (`bot/ram.py`). `Policy.decide()` returns exactly the kind
  of answer the hook needs, so the route is: prove a policy from outside with `bot/`, then
  port `decide()` to C in a plugin beside `mods/src/poypoy_revival.c`.
- **Make it optional** like the existing game changes: a feature in the mod package,
  off by default, and prove "off is the stock game" with
  `tools/test/identity/compare_builds.sh` ([MODS.md](MODS.md), [TESTING.md](TESTING.md)).
- Do not ship anything like `bot/runner.py`'s `Assist`: it writes hearts and exists only for
  the play-through.

Not known: how the framework's function replacement behaves with this game's coroutine
threads; whether camera yaw really rotates D-pad input (it was 0 in almost every sample);
whether `rand()` is ever seeded.
