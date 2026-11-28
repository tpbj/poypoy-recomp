# tools/test : the test suites

Everything here runs without a window. Full description, rules and traps:
[docs/TESTING.md](../../docs/TESTING.md).

| Folder | What | Start with |
|---|---|---|
| `headless/` | start, stop and drive a private headless game instance | `run_headless.sh`, `stop_headless.sh` |
| `gate/` | the regression gate: boot, a match, a glove special, the complete save, saving, zero dispatch misses | `gate.sh` |
| `identity/` | frame-for-frame comparison of two builds, and of the optional game changes off / on | `compare_builds.sh OLD_BUILD` |
| `startscreen/` | the start screen off-screen: every page, every function, pause menu, real key presses on a private virtual screen | `all.sh`, `walk.sh`, `functional.py` |
| `packages/` | the built packages: structure, installers and the Windows program under Wine, AppImages, privacy scan | `verify_packages.sh`, `privacy_scan.py` |

`common.sh` is sourced by every shell script: it sets `POYPOY_ROOT`, `POYPOY_DISC` (your game
data), `POYPOY_SCRATCH` (private copies, logs, screenshots) and `POYPOY_PKG_WORK` (packaging
tools), after sourcing an optional untracked `local-env.sh` from the repository root.

Three rules before anything else: never test in `build-release/` (the scripts copy it), give
every instance its own save folder, and kill instances by process id with `kill -9`.
