# The optional game changes

Three changes on top of the unchanged game. All are **off by default**, and with all of them
off the game executes only its original code. In the code and the files they are the mod
package `poypoy.revival`; players meet them as three rows on the Settings page.

| Player-facing name | Feature id | What it does |
|---|---|---|
| **Easier dive** | `easier-dive`, option `window` = `mild` or `generous` | Widens the timing window of the dive for human players. |
| **Throw power bar** | `charge-indicator`, option `players` = `humans` or `all` | Draws a bar above a player's panel while that player charges a throw: green short, orange more than half, blinking when full. It shows the game's real charge counter. |
| **Button layout** | `button-layout`, option `preset` = `stock` or `revival` | "Separate buttons": one job per button for human players. |

Computer players are never changed by any of them.

## Switching

- **Start screen, Settings page.** Takes effect at the next PLAY.
- **Terminal** (developers): `tools/mods.py` edits the same file,
  `build-release/mods/state.toml` (`POYPOY_BUILD_DIR=dir` for another build folder).

```sh
tools/mods.py                    # show what is on
tools/mods.py dive mild          # or: generous, off
tools/mods.py charge on          # or: on all (also for computer players), off
tools/mods.py layout revival     # or: stock
tools/mods.py off                # everything off = the unchanged game
```

## What each one does exactly

### Easier dive

The original rule ([GAME_INTERNALS.md](GAME_INTERNALS.md), "The dive rule"): the jump must be
newly pressed on a tick on which a direction is held that the character has not finished
turning to. That leaves 0.07 s after a diagonal change, 0.13 s after a quarter turn, 0.27 s
after a turn-around, nothing for the direction already faced, and nothing when the jump
comes first.

With the option on, a dive also happens when

- the jump comes up to 3 ticks (mild, 0.10 s) or 6 ticks (generous, 0.20 s) after a **fresh**
  direction, whichever way the character faces;
- a fresh direction comes up to 2 ticks (mild) or 3 ticks (generous) after a plain jump
  started, while it is still in its wind-up on the ground.

"Fresh" means the D-pad changed on that tick. Holding a direction and then jumping is still
a running jump. The hook only edits the inputs of the stock handler (the pressed word, the
state number, the facing angle), so the dive itself is the game's own code.

### Throw power bar

A few flat rectangles (PlayStation GPU command `0x60`) linked to the end of the game's own
drawing list each frame, so it goes through the same path as the game's HUD in every
renderer. Fill = charge counter out of 24 ([GAME_INTERNALS.md](GAME_INTERNALS.md), "The
throw charge").

### Button layout

| Button | Stock (original) | Separate buttons (`revival`) |
|---|---|---|
| Cross | pick up; throw forward (hold = charge); duck when nothing is in reach | same |
| Circle | carrying: backward throw. Empty hands: jump | backward throw only |
| Triangle | carrying: glove special. Empty hands: jump | jump only |
| Square | carrying: slam. Empty hands: jump | slam only |
| R1 | carrying: glove special | glove special (the only button for it) |

It rewrites the human players' button rows after the game has filled them at match start.
The game cannot jump while carrying (its carrying code never looks at the jump row), so no
layout can add that. The button legend drawn in the Practice arena is part of the game's
artwork and still shows the stock buttons.

## How it is built

| Piece | Where |
|---|---|
| Plugin code | `mods/src/poypoy_revival.c`: three plugins, `poypoy.revival.buttons`, `.charge`, `.dive` |
| Layout table | `mods/src/poypoy_layouts.h` |
| Package manifest (features, options, labels) | `mods/preloaded/packages/poypoy.revival/1.0.0/manifest.toml` |
| Hook sites | `game.toml`, `[recompiler] mod_instruction_sites` |
| Settings-page rows | `kOptions` in `launcher/poypoy_launcher.c` |
| Terminal switch | `tools/mods.py` |

The framework's mod system arms a plugin's hooks only when the player's selection enables
its feature. A hook site is an address in the game program at which the recompiler emits one
extra call; with no hook armed it is an early-out on a zero counter.

| Hook site | Where in the game | Used by |
|---|---|---|
| `0x8004B21C` | first instruction after the loop in `0x8004B0A4` that fills the button rows (once per match start) | button layout |
| `0x80011D58` | the second `jal DrawOTag` of the end-of-frame function `0x80011CA8` (main drawing list) | throw power bar |
| `0x8002985C` | `Player_Update`, the instruction that loads the action state just before the state handler is called; held word in `$s0`, newly-pressed word in `$s1` | easier dive |

Each plugin checks the instruction word at its site when it is armed and does nothing if the
word is not the expected one.

## Evidence

Verified headless on the software renderer ([reference/mods-design.md](reference/mods-design.md),
[reference/dive.md](reference/dive.md)): each layout button's effect by action state; the bar
following the counter; the dive windows measured frame by frame (mild −4..+7 frames around
the direction press for every direction, generous −6..+13); and frame-for-frame identity of
off, mild and generous on scripts without an assisted input, including a whole match against
three computer players. `tools/test/identity/compare_builds.sh` repeats that proof.

Not verified: any of it in a real window by a person; the bar with the OpenGL renderer; a
second human player with the dive option.

## Adding a layout

1. Add a row to `POY_LAYOUTS` in `mods/src/poypoy_layouts.h` (seven masks, one per action;
   the comment at the top of that file says what the rows can and cannot do).
2. Add a matching `[[option.choice]]` with the same id to the manifest.
3. To offer it on the Settings page, extend `kLayoutLabels` / `kLayoutValues` in
   `launcher/poypoy_launcher.c`.
4. `./scripts/build.sh`. No regeneration is needed.

## Adding a new game change

1. Find the place in the game program ([GAME_INTERNALS.md](GAME_INTERNALS.md), `symbols.toml`).
   Prefer editing the *inputs* of stock code over replacing it.
2. If it needs a new hook site, add the address to `mod_instruction_sites` in `game.toml`,
   run `scripts/sync_release_config.sh`, and regenerate (`./scripts/build.sh --regen`, needs
   the game data). Only the shards containing that address change. Commit them.
3. Write the plugin beside the existing ones (`psx_mod_register_*` calls at the bottom of
   `poypoy_revival.c` show the pattern: activate, reset, one handler per site) and add a
   feature to the manifest, **default off**.
4. Prove that off is still the stock game: `tools/test/identity/compare_builds.sh` against a
   copy of the build from before your change, then the gate.
5. Add a row to `kOptions` if players should see it, and run
   `tools/test/startscreen/walk.sh` (no console or emulation words on any page).

The framework's own documentation of the mod system: `psxrecomp/psxmod.md` and
`psxrecomp/docs/MOD_FUNCTION_REPLACEMENTS.md`.
