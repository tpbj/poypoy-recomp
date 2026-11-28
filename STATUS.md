# Status

Version 0.1.0. Updated at the end of each working session: what works, how that is known,
and what nobody has checked.

## Current state

**The whole original game runs.** Boot film, title, Exhibition on all seven arenas, the
three PoyPoy Cups, the King fight and the ending, shops, options, all 74 gloves, saving and
loading including the game's own error and format prompts. One to four human players.

**How that is known:** automated play without a window (the software renderer, the debug
interface, the `bot/` package), from a blank save to a complete one written by the game
itself; a regression gate rerun on every build; off-screen tests of every start-screen page
and function; the packages run natively (AppImage) and under Wine (Windows). In all of it:
zero calls outside the translated code, zero interpreted instructions.

**On the final tree of this release** (all on Linux, all without a real window):

| Check | Result |
|---|---|
| `tools/test/gate/gate.sh` | GATE PASS |
| `tools/test/identity/compare_builds.sh` against the build from before the clean-up | IDENTITY PASS: 1301-frame Practice script, control script with the dive option firing, 27,401-frame scripted match |
| `tools/test/startscreen/walk.sh` | every page and dialog, 0 lines with console or emulation words |
| `tools/test/startscreen/functional.py` | all checks pass |
| Fresh clone of the publish export, built with the documented commands, then the gate | builds, GATE PASS |
| `tools/test/startscreen/all.sh` (pause menu, settings kept, real key presses on a private virtual screen, developer start) | no failure |
| `tools/test/packages/verify_packages.sh` on the six packages (built with `scripts/package_neutral.sh`) | run after every packaging; the result of the last run is in the session report, not here |
| `tools/test/packages/privacy_scan.py` on the export, both framework branches and the unpacked public packages | 0 hits, apart from a test string in the bundled Python's own `imaplib.py` |

## What nobody has checked

- **Anything on a real Windows PC.** The Windows files were cross-built on Linux and have
  only run under Wine with software OpenGL. Driver, fullscreen, sound, controllers, speed,
  SmartScreen: unknown.
- **A real desktop window on Linux by a test.** True fullscreen size, black bars, hidden
  pointer, the file manager opening from "Open saves folder". (The project owner has played
  the Linux build and reports that it works.)
- **Sound by ear** in a test; **physical controllers and keyboards**, including the
  controller way into the pause menu and button-label detection for Switch and PlayStation
  pads.
- The installer's interactive pages (only silent mode ran); antivirus reactions.
- Reading a real disc with the tools the README names (ImgBurn, cdrdao). Converting an
  existing `.cue` + `.bin` to `.chd` with chdman **was** run and gave a byte-identical file.
- King beaten without assistance; running out of continues; each glove's effect by eye.
- macOS: never built. The browser prototype on the local branch `web`: not part of this
  release, not re-tested.

## Known loose ends

- The original game's own save messages name the memory card, and its screens show the
  console's button symbols. That is the game's picture and is left alone.
- The program folder still shows machinery: the executable is `PoyPoy_Recompiled`, and
  there are `bios/`, `overlay_toolchain/`, `licenses/psxrecomp-LICENSE`, `game.toml`, and
  `[memcard]` / `[disc]` sections in `settings.toml`. Renaming them means changing the
  framework's packager and its checks.
- Number pad `+` is both player 2's Select key and, with `-`, the volume keys.
- While the pause menu is open in a game that has a window, the debug interface stops
  answering (the game is fine). Cause not found; affects tests only.
- The working repository's `AGENTS.md` still describes the layout from before the clean-up
  (`notes/`, the browser build); it is not exported. The current guide is
  `docs/CONTRIBUTING.md`.
- Packages record the working repository's commit id in `RELEASE_MANIFEST.json`
  (`source_commit`); that id does not exist in the published single-commit repository.
- `docs/ci/release.yml.proposal` has never run.

## Short history

| When | What |
|---|---|
| Nov 2026, week 1 | Disc identified; recompiler built; 126 shards of game C generated; first runtime build. Title screen reached; the first missing BIOS call (kanji font lookup) implemented. All three menu routes driven headless. |
| | Function discovery (96 of 112 indirect call sites proven; 342 more entry points, none of them new code), all 1518 functions named (554 confirmed library functions). Input handling and the throw charge reverse-engineered. Headless speed understood (software rasteriser at 4× was the cost). |
| | Optional game changes: throw power bar and button layout. |
| | The whole PoyPoy Cup played to the end by the bot: three cups, King, ending, every shop, 74 gloves; the complete save and five checkpoints. No runtime failure found. |
| | Breadth tests of gloves, modes, options and memory-card cases; fixes for 3 and 4 players (multitap), the game's card messages and format offer. Regression gate written. |
| | Dive timing diagnosed (the original's rule), opposite-direction fix, optional "Easier dive". |
| | Start screen: named saves as files, controls page, first-run flow, all usable with a controller. |
| | Standalone presentation: the program looks like an ordinary PC game. Packages: Windows installer and portable ZIP (cross-built), Linux AppImage, each with and without bundled data; verified under Wine and natively. |
| | Clean-up for publication: browser prototype and working notes moved out, documentation written, personal information removed, framework branches rebuilt as small commits, single-commit publish export. |
