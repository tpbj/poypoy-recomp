# Contributor guide

For people and automated agents who change this repository. Players' front page:
[README](../README.md). Current state and what nobody has checked: [STATUS.md](../STATUS.md).

The framework's own guides (`psxrecomp/AGENTS.md`, `psxrecomp/CLAUDE.md`) refer to its
maintainers' machines, paths and issue tracker; ignore those parts. Their engineering rules
apply here too.

## The five commands

```sh
./scripts/build.sh                                   # build build-release/PoyPoy_Recompiled
./scripts/build.sh --run                             # build, then the start screen (needs game data)
tools/test/gate/gate.sh                              # regression gate, 5 min, must end GATE PASS
POYPOY_CHD=/path/copy.chd tools/test/startscreen/walk.sh OUT     # every page; must end "banned-word lines: 0"
tools/test/identity/compare_builds.sh build-base     # frame-for-frame identity with an older build
```

Game data: `POYPOY_DISC=/path/poypoy.cue`, or `disc/poypoy.cue` in the repository, or
`build-release/gamedata/poypoy.chd`. Machine-specific settings go in an untracked
`local-env.sh`. See [BUILDING.md](BUILDING.md) and [TESTING.md](TESTING.md).

## Hard rules

- **Never hand-edit `generated/`.** It is recompiler output. Change `seeds/`, `game.toml` or
  the recompiler and regenerate (`./scripts/build.sh --regen`).
- **Never commit game data, saves or packages.** No `.chd`, `.cue`, `.bin`, no BIOS dumps, no
  `dist/`, nothing from `saves/`. The only saves in git are the six under `completion/`.
  Never `git add -A`; add paths.
- **No personal information in anything tracked**: no user name, home path, host name or
  local e-mail. `tools/test/packages/privacy_scan.py` checks a tree or an unpacked package.
- **Nothing is pushed or uploaded without the repository owner doing the sign-in himself.**
  The working repository's history is private; publication goes through
  `scripts/make_publish_export.sh` ([RELEASING.md](RELEASING.md)).
- **Unknown is fine, guessing is not.** Add a seed only if the program image or a runtime
  report justifies it: a wrong seed decodes data as code. Mark names `guessed` unless a
  signature match or a run proves them.
- **No stubs to get past a failure.** Find the missing hardware or BIOS behaviour. A clean
  exit with `native BIOS service unavailable: VV:FF` names the missing call; implement it in
  `psxrecomp/runtime/src/native_bios_services.c`.
- **Framework changes are commits on the submodules' `poypoy` branches**, small and written
  for upstream, authored with the public identity. Do not move the submodules to other
  upstream commits unless asked.
- **The original game comes before changes to it.** Optional game changes ship switched off,
  and "off" must be the stock game, proven with the identity test.
- **Nothing a player can read may say** memory card, BIOS, disc, emulator or a framework
  word. `walk.sh` checks.
- **Report what you observed.** A build that configured is not a build that ran; a title
  screen is not a working game; "ran under Wine" is not "works on Windows". Say which
  evidence is a screenshot you looked at, which is a counter, and what is unverified.

## Traps that have already cost time

- **`--help` opens a window.** The program ignores unknown flags and starts normally, on the
  desktop. Read flags from `psxrecomp/runtime/src/main.cpp`. Always unset `DISPLAY` and
  `WAYLAND_DISPLAY` when starting it from a script.
- **Kill by pid, with SIGKILL.** `pkill -f pattern` and `pgrep -f pattern | xargs kill`
  match your own shell. A plain SIGTERM has left an instance hung on the debug port. Use
  `tools/test/headless/stop_headless.sh` or `pgrep -a -x PoyPoy_Recompil` then `kill -9`.
  Kill the game, not a `timeout` wrapper: the orphan keeps the port and answers the next
  test with stale state.
- **A private save folder per instance** (`--memcard-dir`), always. The save changes the
  game from its first frames, and a shared folder is rewritten by every instance.
- **Never test in `build-release/`**, and check `pgrep -a PoyPoy` before rebuilding it:
  somebody may be playing from it. Its `settings.toml`, `keybinds.ini`, `input.ini` and
  `mods/state.toml` are the player's. Leave the option switches as you found them.
- **A private copy needs `licenses/psxrecomp-LICENSE`**, or the runtime takes the first
  parent folder with a `.git` as the project root and writes `saves/` there.
- **Wait on guest frames, not wall time**, and look at screenshots: the title rolls into an
  attract demo, and a fixed-wait route has produced "PASS" on a black frame before.
- **A rebuild re-stages `game.toml`** into the build folder, overwriting edits made there.
- **Never run a build with `sudo`.**
- **Wine links its Desktop to the real one** and writes menu entries into the home folder
  unless isolated; use only `tools/test/packages/*` (they go through `wine-env.sh`).
- **One build at a time**; headless instances take one core each.

## Where things are

| Need | Look at |
|---|---|
| How it fits together, what each folder is, the framework forks | [ARCHITECTURE.md](ARCHITECTURE.md) |
| Addresses, structs, state machines, save format | [GAME_INTERNALS.md](GAME_INTERNALS.md), `symbols.toml`, `bot/ram.py` |
| Driving the game, debug commands, button masks, known routes | [TESTING.md](TESTING.md) |
| The bot, the computer players, a custom NPC | [AI_AND_BOT.md](AI_AND_BOT.md), `bot/README.md` |
| The optional game changes | [MODS.md](MODS.md) |
| Packages and releases | [BUILDING.md](BUILDING.md), [RELEASING.md](RELEASING.md) |
| Start-screen code | `launcher/poypoy_launcher.c`; framework side `recomp-ui/src/common/backends/imgui/launcher_simple_home.inc`, `recomp-ui/src/common/save_profiles.*`; standalone switch `g_standalone` in `psxrecomp/runtime/src/main.cpp` |

A working browser (WebAssembly) prototype exists on the local branch `web`; it is not part of
this release.

## At the end of a session

Update [STATUS.md](../STATUS.md): what changed, what was verified by running it and how,
what is unverified or blocked. Report your own slips (a window that opened, a file written
outside your area) rather than leaving them to be found.
