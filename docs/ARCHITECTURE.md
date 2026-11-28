# Architecture

## The idea in one paragraph

A PlayStation game is a program for a MIPS R3000A processor plus data on a disc. An emulator
interprets that program instruction by instruction while it runs. This port does the
translation **once, ahead of time**: a recompiler reads the game's program file and writes
the same program as C. That C is compiled by an ordinary compiler and linked with a runtime
that plays the part of the console's hardware. The result is a normal PC executable. It still
needs the disc's data (graphics, sound, video), which it reads from the player's own game
data file while it runs.

## The pipeline

```
 Poy Poy (USA) disc image                      what is in git
 ------------------------                      ---------------
   SLUS_004.86  (the program, 580 KB MIPS) --+
   everything else (graphics, sound, video)  |
            |                                |  seeds/ghidra_funcs.txt   function entry points
            |                                |  game.toml [recompiler]   hook sites, options
            |                                v
            |                      psxrecomp recompiler  (build-recompiler/, built from psxrecomp/)
            |                                |
            |                                v
            |                      generated/*.c          126 files, 4.76 M lines   (committed)
            |                                |
            |          +---------------------+----------------------------+
            |          |  psxrecomp/runtime     console hardware in C/C++ |
            |          |  OpenBIOS              open-source system ROM    |
            |          |  recomp-ui/            start-screen toolkit      |
            |          |  launcher/             Poy Poy start-screen part |
            |          |  mods/src/             optional game changes     |
            |          +---------------------+----------------------------+
            |                                |  CMake + Ninja (scripts/build.sh)
            |                                v
            +---- read at run time --->  PoyPoy_Recompiled   (build-release/)
```

1. **Recompiler** (`psxrecomp/recompiler`). Starting from the seeds (the program's entry
   point and every proven function start), it follows the code, and writes one C function per
   MIPS function plus a dispatch table from original addresses to C functions (for calls
   through pointers). Run by `./scripts/build.sh --regen`; takes under a minute.
2. **Generated C** (`generated/`). Committed, so a build needs no game data and every build
   compiles the same code. Never edited by hand: see [generated/README.md](../generated/README.md).
3. **Runtime** (`psxrecomp/runtime`). CPU state, memory map, GPU (software rasteriser and an
   OpenGL renderer), SPU sound, CD-ROM, MDEC video, controllers and multitap, memory cards, a
   native implementation of the BIOS services the game calls, save states, a TCP debug
   server, and the mod system. If the game ever jumps to code the recompiler did not
   translate, the runtime can compile or interpret it on the spot; in every test so far that
   count was zero (see [TESTING.md](TESTING.md)).
4. **Start screen** (`recomp-ui/` + `launcher/poypoy_launcher.c`). What the program opens on:
   saves, controls, settings, PLAY. `recomp-ui` draws it (Dear ImGui on SDL3); the file in
   `launcher/` supplies the Poy Poy specifics.
5. **Build** (`CMakeLists.txt`, `scripts/build.sh`). One executable.

## Two presentations of the same program

`game.toml`, `[runtime] standalone = true`, makes the program present itself as an ordinary
PC game: a plain start screen and pause menu, fullscreen on first run, saves as named files,
the game data taken from a `gamedata` folder beside the program, and no console or emulation
vocabulary anywhere a player can reach. This is what players get.

Setting `PSX_STANDALONE=0` in the environment shows the framework's full interface instead
(its dashboard, video and input settings, mod list, save states, memory-card slots). That is
the developer view; nothing else about the program changes.

Rule for anything a player can read: none of the words memory card, BIOS, disc, emulator, or
any framework term. `tools/test/startscreen/walk.sh` checks every page for them.

## Top-level folders

| Path | What it is | Generated? |
|---|---|---|
| `generated/` | The game program as C | **Yes**, by the recompiler. Never edit. |
| `psx_symbols.h` | Function names as C macros | **Yes**, by `tools/sync_symbols.py` from `symbols.toml`. |
| `packaging/release/game.toml` | The configuration shipped to players | **Yes**, by `scripts/sync_release_config.sh` from `game.toml`. |
| `psxrecomp/` | Framework: recompiler, runtime, packager (submodule, branch `poypoy` of this project's fork) | no |
| `recomp-ui/` | Framework: start-screen toolkit (submodule, branch `poypoy` of this project's fork) | no |
| `game.toml` | Configuration for recompiler, build and run time | no |
| `game_options.toml` | Framework file for persisting in-game options; empty template, read by build and packager | no |
| `seeds/ghidra_funcs.txt` | 1242 function entry points given to the recompiler | no |
| `symbols.toml` | A name, status and note for each of the 1518 functions | no |
| `codegen_setup.c/.h` | Framework glue stamped by its project generator: tells the first-run setup code this title's names | no |
| `launcher/` | Poy Poy side of the start screen; `bin2c.cmake` embeds two files in the executable | no |
| `mods/` | The optional game changes: plugin source and the package manifest | no |
| `config/keybinds.ini` | Default keyboard layout (compiled in, written beside the program on first start) | no |
| `assets/` | Program icon (the framework's default icon) | no |
| `bot/` | Python package that observes and plays the game through the debug server | no |
| `completion/` | The complete save, checkpoints, progress log, glove list | no (written by the game itself during the automated play-through) |
| `tools/` | `dbg.py` (one debug command), `drive.py`, `lobby.py`, `mods.py`, `sync_symbols.py`, `hostprof.py`; `tools/test/` the test suites | no |
| `scripts/` | Build, packaging, publish-export scripts | no |
| `packaging/` | Installer script, AppImage entry point, texts shipped to players, release configuration | no |
| `docs/` | This documentation | no |

Not in git, created locally: `build-release/` (the build; also holds your settings and, for
running, `gamedata/`), `build-recompiler/`, `saves/` (your saves in a developer checkout),
`disc/` (optional place for your own game data), `dist/` (packages).

## What a build folder contains

`build-release/` after a build, and equally the program folder of a package:

| Item | Purpose |
|---|---|
| `PoyPoy_Recompiled` | the program |
| `game.toml`, `game_options.toml` | configuration, staged from the repository |
| `bios/` | the bundled open-source system ROM (OpenBIOS) |
| `mods/` | the mod catalogue (`bundled/`) and the player's choices (`state.toml`) |
| `overlay_toolchain/` | a small compiler set the runtime uses if it meets untranslated code |
| `cache/` | what that compiler produced |
| `assets/`, `licenses/` | icon, licence texts |
| `settings.toml`, `keybinds.ini`, `input.ini` | the player's settings, keyboard keys and controller mapping (created on first start) |
| `gamedata/` | where the player puts the game data file |
| `saves/player/*.sav` | the player's saves (in a developer checkout: `<repository>/saves/`) |
| `saves/internal/` | what the program keeps for itself (second card slot, save states) |

Some names in that folder still show the machinery (`bios`, `overlay_toolchain`,
`licenses/psxrecomp-LICENSE`, `[memcard]` and `[disc]` sections in `settings.toml`, the
executable's name). Renaming them means changing the framework's packager and its checks, so
they were left; a player who uses the shortcut and "Open saves folder" does not meet them.

## The framework forks

Both frameworks are used as git submodules pinned to a branch named `poypoy` in this
project's forks. Each `poypoy` branch is a short series of commits on top of an unmodified
upstream commit, written so that upstream could take them.

### psxrecomp: `github.com/tpbj/psxrecomp`, branch `poypoy`

Upstream: <https://github.com/mstan/psxrecomp>, base commit `126ec7f2`.
Licence: PolyForm Noncommercial 1.0.0 with additional permissions.

| # | Commit subject | What and why |
|---|---|---|
| 1 | Native BIOS: implement B0:51 Krom2RawAdd (kanji font address lookup) | The game asks the BIOS for a font address when leaving the title screen; the native kernel did not have the call and the program exited. |
| 2 | Debug server: set_input / press / clear_input for seats 3 and above | Test-only: lets headless tests drive multitap pads C and D. |
| 3 | Native memory card: timeout for an empty slot, NEW for an unformatted card, events for format | The game's own "no card", "not formatted" and format paths now behave as on the console (the format offer used to hang). |
| 4 | Local pads: resolve opposite D-pad directions before they reach the guest | A keyboard can hold Left+Right; a real pad cannot. The game then steered and dived towards "down". Last pressed wins. |
| 5 | Runtime: LAUNCHER_SETUP_SOURCES hook so a title can configure the launcher | Lets `launcher/poypoy_launcher.c` be compiled in and called before the start screen opens. |
| 6 | Standalone presentation: a title can present itself as an ordinary PC game | The `standalone` and `game_data` keys: plain pause menu, keyboard-only hotkeys, game data beside the program, fullscreen on first run. |
| 7 | Standalone: keep the program's own files in saves/internal | Second card slot, save states and similar move out of the player's saves folder. |

### recomp-ui: `github.com/tpbj/recomp-ui`, branch `poypoy`

Upstream: <https://github.com/RetroPortingToolKit/recomp-ui>, base commit `66ac636`.
Licence: MIT.

| # | Commit subject | What and why |
|---|---|---|
| 1 | Save profiles: file operations for named memory-card profiles, with test | Named saves as separate files: list, create, rename, delete to a `Deleted` folder, import, export. Unit test in `tests/save_profiles_test.cpp`. |
| 2 | Launcher script: virtual gamepad, key hold, body scroll, home and controls views | Test hooks so the start screen can be driven without a window. |
| 3 | Launcher input: gamepad axis values and button-label family | Lets the Controls page show live sticks and name buttons the Xbox / Switch / PlayStation way. |
| 4 | Simple start screen: save profiles, controls table, controller list and input test | The start screen itself (`launcher_simple_home.inc`). |
| 5 | Simple start screen: one-column saves page reachable by keyboard and gamepad, plain first-run disc prompt, disc auto-detect beside the program | First-run flow. |
| 6 | Simple start screen: gamepad-friendly file browser, plainer disc messages, skip note | |
| 7 | Simple start screen: a newly attached controller goes to the first free player | |
| 8 | Simple start screen: standalone presentation, plain Settings page, saves as .sav files with migration, text dump for tests | The player-facing wording and the Settings page. |
| 9 | Standalone start screen: plain file-type line in the choosers, no console name on the Controls page | |

The nested submodules of psxrecomp (`lib/recomp-net`, `lib/retcomm-rbengine`) are unmodified
upstream commits. Netplay is not enabled in this port.

A working **browser (WebAssembly) prototype** of the port exists on the local branch `web`
(in the game repository and in psxrecomp). It is not part of this release and not in the
public repositories.

## Controllers and seats

The game only understands digital pads and needs a multitap for players 3 and 4. The runtime
is therefore built for five pads (`MAX_PLAYERS 5` in `CMakeLists.txt`) with a multitap in
port 1, and `game.toml [controller]` locks every seat to digital. Seats 1 to 4 are the
multitap's pads A to D. Each seat's keyboard keys are added to whatever device that seat uses,
which is why the default layout gives keys to players 1 and 2 only (two players sharing keys
would both move).
