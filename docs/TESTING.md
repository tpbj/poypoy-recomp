# Testing

Everything here runs without a window and without a person: the game through its *headless*
mode and the runtime's debug interface, the start screen through SDL's offscreen video
driver, real windows only on a private virtual screen inside a sandbox. That is how the whole
game was played through and how every release is checked.

What this cannot tell you is listed at the end. Read that list before claiming something
"works".

## Setting up

The test scripts live in `tools/test/` and share `tools/test/common.sh`:

| Variable | Meaning | Default |
|---|---|---|
| `POYPOY_DISC` | your game data, `.cue` (+ `.bin`) or `.chd` | `disc/poypoy.cue` in the repository |
| `POYPOY_CHD` | a **copy** of the game data as `.chd`, needed by the start-screen tests (they hard-link it into private copies) | none; must be set |
| `POYPOY_SCRATCH` | where private copies, logs and screenshots go | `$TMPDIR/poypoy-test` or `/tmp/poypoy-test` |
| `POYPOY_PKG_WORK` | packaging tool set and build area (package tests) | `pkg-work/` beside the repository |

`local-env.sh` in the repository root, if present, is sourced first.

## Hard rules (each one cost somebody an afternoon)

- **Never start the program with `--help` or any flag you have not read in the source.**
  Unknown flags are ignored and a real window opens. Flags are parsed in
  `psxrecomp/runtime/src/main.cpp`.
- **Unset `DISPLAY` and `WAYLAND_DISPLAY`** in anything that starts the program from a
  script. The scripts here do.
- **Kill by process id, with SIGKILL.** Never `pkill -f` / `pgrep -f pattern | xargs kill`:
  the pattern is part of your own shell's command line and the shell kills itself. A plain
  SIGTERM has left a hung instance holding the debug port. Use the stop scripts, or
  `pgrep -a -x PoyPoy_Recompil` (process names are cut at 15 characters) and `kill -9 <pid>`.
  Packaged runs appear as `.PoyPoy_Recompi`; `pgrep -a PoyPoy` shows both kinds.
- **Kill the game, not a `timeout` wrapper.** A killed wrapper leaves the game alive on the
  debug port, where it answers the next test's commands with stale state. A measurement that
  shows "no change" may be an orphan answering.
- **One private save folder per instance** (`--memcard-dir`). The save changes the game's
  behaviour from the first frames, and every instance rewrites a shared one, including the
  one you play with.
- **Never test in `build-release/`.** It holds your own settings and may be running. Tests
  copy it (`mkcopy.sh`, `gate.sh`, `compare_builds.sh` all do).
- **A private copy must contain `licenses/psxrecomp-LICENSE`**, or the runtime walks up to
  the first folder with a `.git` and puts `saves/` there (`mkcopy.sh` creates the file).
- **Wait on guest frames, never on wall time.** Headless speed depends on the scene.
- **Look at the screenshots.** A frame counter that advances is not a picture of a match.

## Driving the game headless

```sh
cp -r build-release build-re                    # a private copy, while nothing is being built
tools/test/headless/run_headless.sh 4372 &      # background; ports 4372-4379; killed after 900 s
PSX_DBG_PORT=4372 tools/drive.py wait:1900 start wait:120 cross shot:menu
tools/test/headless/stop_headless.sh 4372
```

- `run_headless.sh [PORT] [SECONDS] [BUILD_DIR=build-re]` starts
  `PoyPoy_Recompiled --no-launcher --headless --debug-port PORT --memcard-dir saves-PORT --disc $POYPOY_DISC`
  with `PSX_DEBUG_SERVER=1 PSX_INTERNAL_RESOLUTION=native`.
- `tools/drive.py` runs a small step script: button names press for 6 frames, `wait:N`
  waits N guest frames, `shot:NAME` writes a screenshot (`$PP_SHOTS`, default
  `$POYPOY_SCRATCH/shots`).
- `tools/dbg.py CMD key=value...` sends one debug command and prints the reply.
- `tools/lobby.py zone shop|terminal|exit|backdoor|usher` walks the PoyPoy Cup lobby player
  to a trigger. A lobby trigger fires only inside its circle **and** facing the right way,
  so walking there needs position feedback from RAM.
- `python3 -m bot ...` is the full automated player ([AI_AND_BOT.md](AI_AND_BOT.md)).
- `tools/test/headless/mt.py` drives one to four human seats (`status`, `match N`,
  `isolate N NAME`); `to_match.py PORT OUT NAME` goes from boot to an Exhibition match
  waiting on the game's own scene numbers; `mc.py info FILE` decodes a save file.

### The debug interface

`PSX_DEBUG_SERVER=1` opens a TCP server on `127.0.0.1` (port 4370, or `--debug-port N`). One
JSON object per line: `{"id":1,"cmd":"frame"}`. The full command list is
`psxrecomp/docs/TCP_COMMANDS.md`. The ones used most here:

| Command | Use |
|---|---|
| `frame` | guest frame counter (counts vertical blanks: 60 per guest second) |
| `set_input buttons=0xFFF7 port=1`, `clear_input` | hold a pad word on a seat (`port` 1..5 = seat) |
| `input_route_append` / `input_route_start at_frame=N` | frame-exact input scripts |
| `screenshot path=...` | PNG of the current frame |
| `read` / `write` memory | RAM inspection |
| `wtrace_range`, `wtrace_dump` | who wrote this address, and when |
| `dispatch_stats`, `unknown_dispatch_log`, `dirty_ram_stats` | health: all three must stay at zero (no call landed outside the translated code, nothing was interpreted) |
| `frame_fingerprint` | per-frame digest of everything the game wrote; basis of the identity test |
| `savestate op=save|load slot=N` | framework save states (files in the instance's save folder) |
| `mod_counters` | counters of the optional game changes (`poypoy.*`) |

Button words are active-low 16-bit masks (0 = pressed); AND them to combine:

| Button | Mask | Button | Mask | Button | Mask | Button | Mask |
|---|---|---|---|---|---|---|---|
| Select | `FFFE` | Up | `FFEF` | L2 | `FEFF` | Triangle | `EFFF` |
| Start | `FFF7` | Right | `FFDF` | R2 | `FDFF` | Circle | `DFFF` |
| | | Down | `FFBF` | L1 | `FBFF` | Cross | `BFFF` |
| | | Left | `FF7F` | R1 | `F7FF` | Square | `7FFF` |

A seat counts as plugged in from its first injected input on, so send
`set_input buttons=0xFFFF port=N` for every human seat before PLAYER SET UP. A python client
whose function takes a parameter called `port` for the TCP port will swallow the debug
command's own `port` argument: call it `tcp_port`.

### Known routes (all verified headless)

- Title, **Start** → MODE SELECT (Exhibition / PoyPoy Cup / Options).
- Exhibition: Cross ×4 → STAGE SELECT (Up / Down) → Cross → match. Practice is preselected;
  Start leaves Practice.
- PoyPoy Cup: Down, Cross, Cross → lobby → `lobby.py goto 200 1700`, hold Up → usher room →
  `lobby.py zone usher` → Cross (Junior Cup) → Cross through intro and stage roulette → match.
- Save: `lobby.py zone terminal`, Up, Cross. Options: Down, Down, Cross; Triangle exits.
- The title screen rolls into an attract demo when idle; Start there only returns to the
  title. Re-check with a screenshot before sending a menu sequence.

## The regression gate

```sh
tools/test/gate/gate.sh            # about 5 minutes; last line GATE PASS or GATE FAIL
```

On a private copy of `build-release/` (or `GATE_BUILD=dir`), with the complete save as the
only save: boot, title, an Exhibition match on Flat Land played by the bot until player 1
fires a glove special, soft reset, PoyPoy Cup CHARACTER SELECT (must show CLASS KING), lobby,
save at the terminal; then dispatch misses, unknown dispatches and interpreted instructions
must all be zero and the saved file must check out. Writes no RAM. Screenshots and
`gate_sheet.png` (a contact sheet) go to `$OUT` (default `$POYPOY_SCRATCH/fx/gate`).

Run it after every change to the runtime, to `game.toml`, or to the generated code.

## Behaviour identity between two builds

```sh
cp -r build-release build-base     # before the change
# ... change, rebuild ...
tools/test/identity/compare_builds.sh build-base build-release
```

Feeds both builds the same pad word on every frame from boot and compares the per-frame
fingerprints: a Practice script (1301 frames), a control script in which the "Easier dive"
option must fire identically in both builds, and a whole scripted Iceberg match with three
computer players (27,401 frames). Also checks that the new build is identical with the
option off, mild and generous when no assisted input occurs. Last line `IDENTITY PASS`.
About 6 minutes. This is the proof to demand for any change that claims "behaviour
unchanged", and for "off is the stock game" after touching `mods/`.

## Start-screen tests

All in private copies, off-screen. Set `POYPOY_CHD` to a copy of the game data.

| Script | What it does |
|---|---|
| `startscreen/mkcopy.sh DEST [BUILD]` | slim private copy of a build folder (`NO_DISC=1`: as a player first receives it) |
| `startscreen/ui.sh COPY "script"` | runs the start screen off-screen with a script: `wait:N; shot:FILE; dump:FILE; click:X,Y; text:...; key:...; view:home|controls|settings; scroll:...; vpad:add|btn|axis|del; quit` (`recomp-ui/src/common/launcher_debug.h`) |
| `startscreen/walk.sh OUT [BUILD]` | visits every page and dialog a player can reach, writes a screenshot and a text dump of each, and searches the dumps for console and emulation words. Must end with `banned-word lines: 0`. Run it after any change to player-visible text. |
| `startscreen/functional.py OUT [BUILD]` | 23 checks: first start with and without data, wrong file refused, saves (new, rename, delete, add the included one, import a whole file and a single save, export), settings, and that the game loads the marked save |
| `startscreen/game.sh COPY PORT [SECONDS]` | starts the game headless the way a package does (no `--disc`, no `--memcard-dir`) |
| `startscreen/which_save.py PORT OUT.png` | drives to CHARACTER SELECT and reports which save the game loaded |
| `startscreen/pause_menu.py PORT OUT [quit]` | pause menu on a headless instance |
| `startscreen/persist.py COPY PORT OUT` | fullscreen and volume changed in the pause menu survive a restart |
| `startscreen/xvfb_keys.sh COPY OUT` | the game with its real window and real key presses (Esc, F11, Alt+Enter, Quit) on a private virtual X screen inside a bubblewrap sandbox; needs Xvfb under `$POYPOY_PKG_WORK/xvfb`, `gcc`, libX11 and libXtst headers |
| `startscreen/all.sh [OUT] [BUILD]` | all of the above plus the gate, one summary line each; about 10 minutes |

Known limit of the test channel: while the pause menu is open in a game that has a window,
the debug server stops answering (the game is fine; real key presses work). Use
`xvfb_keys.sh` for that case.

## Package checks

```sh
tools/test/packages/verify_packages.sh [DIST_DIR]      # about 15 minutes; PASS / FAIL / INFO lines
```

Structure (checksums, the exe's imports, icon, version resource, no data in the public
files), both installers silently under Wine (per-user install, shortcuts, uninstall keeps
saves), the Windows program headless under Wine from boot to a match, both start screens
(Windows ones under Wine on a private virtual screen, AppImages off-screen in a pretend
home), and a before/after listing of the real desktop and menu folders to prove nothing
leaked out. Look at the screenshots it names.

All Wine use goes through `$POYPOY_PKG_WORK/wine/wine-env.sh`, which points `HOME` into the
work folder and disables Wine's menu builder: by default Wine links its Desktop to the real
one and writes menu entries into the home folder.

`tools/test/packages/privacy_scan.py PATH...` searches unpacked packages, or any tree, for
the build machine's user name, home path, host name and local e-mail forms, for disc images
and for save files. See [RELEASING.md](RELEASING.md).

## Speeds (measured, Debian 12, 4-core / 8-thread desktop CPU from 2015)

- The frame counter counts guest vertical blanks, so frames per wall second ÷ 60 is the
  real-time ratio.
- Headless always uses the software rasteriser and is never paced. At the player default of
  4× internal resolution it runs at about 0.6× real time in a match; with
  `PSX_INTERNAL_RESOLUTION=native` (what the scripts set) about 3×. Boot runs at several
  hundred frames per second.
- One instance uses one core. Three instances in parallel keep about 90 % of their speed
  each on four physical cores.
- `idle_skip` (a framework option) made this game slower; leave it off.
- Memory rises to about 670 MB during the first hour and then stays flat: fixed-size
  diagnostic buffers filling once, not a leak.
- Speed in a real window with the OpenGL renderer has not been measured by a test.

## What no test here has checked

- Anything on a real Windows PC. The Windows files have only run under Wine with software
  OpenGL.
- A real desktop window on Linux: true fullscreen size, black bars, hidden pointer, the file
  manager opening from "Open saves folder" (the call is logged, nothing more).
- Sound by ear. Counters show audio being produced; nobody listened.
- Physical controllers and keyboards, including the controller way into the pause menu and
  the button-label detection for Switch and PlayStation pads.
- The installer's interactive pages (only the silent mode ran), SmartScreen, antivirus.
- Reading a real disc with the tools the README names.
- King beaten without assistance; running out of continues; glove effects by eye.
