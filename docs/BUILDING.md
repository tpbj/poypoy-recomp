# Building and packaging

Three things are described here: building the game on Linux, building the Windows program
on Linux, and making the download packages. Nothing in this document needs the game data
except *running* the result and two clearly marked steps.

## 1. Build on Linux

Verified on Debian 12 (GCC 12.2, Python 3.11). CMake 3.24 or newer is required.

```sh
git clone --recursive https://github.com/tpbj/poypoy-recomp.git
cd poypoy-recomp
./scripts/install-system-deps.sh     # once; Debian / Ubuntu; asks for the administrator password
./scripts/build.sh
```

If you cloned without `--recursive`: `git submodule update --init --recursive`.

`scripts/build.sh` first builds the recompiler tools into `build-recompiler/` (about a
minute), then compiles the game into `build-release/PoyPoy_Recompiled`. A first build
compiles 4.7 million lines of generated C and downloads SDL3 and a few small libraries
through CMake; allow 10 to 20 minutes. Later builds only recompile what changed. The build
uses every processor core; to leave some free, set the number of compile jobs first:
`CMAKE_BUILD_PARALLEL_LEVEL=3 ./scripts/build.sh`.

Never run the build with `sudo`. Root-owned files in the tree break later builds.

### Running what you built

The program needs your own game data (README, "What you need to bring"). Any of:

| Where | Notes |
|---|---|
| `build-release/gamedata/poypoy.chd` (or a `.cue` + `.bin` there) | The same place a player uses. `./scripts/build.sh --run` then starts exactly as a player's copy does. |
| the environment variable `POYPOY_DISC=/path/to/poypoy.cue` (or `.chd`) | Used by `build.sh --run / --play / --regen` and by every test script. |
| `disc/poypoy.cue` + `disc/poypoy.bin` in the repository | The default when `POYPOY_DISC` is not set. `disc/` is ignored by git; symbolic links are fine. |

```sh
./scripts/build.sh --run     # build, then open the start screen
./scripts/build.sh --play    # build, then start the game directly
```

Machine-specific settings (extra `PATH` entries for a user-space CMake, `POYPOY_DISC`) can go
into a file `local-env.sh` in the repository root. It is sourced by `build.sh`, the packaging
scripts and the test scripts, and is ignored by git.

Saves of a developer checkout are in `saves/` at the repository root (ignored by git); your
settings are in `build-release/` (`settings.toml`, `keybinds.ini`, `input.ini`,
`mods/state.toml`) and survive rebuilds.

### Regenerating the game C

Only after a change to `seeds/ghidra_funcs.txt` or to the `[recompiler]` section of
`game.toml` (for example `mod_instruction_sites`). **Needs the game data.**

```sh
POYPOY_DISC=/path/to/poypoy.cue ./scripts/build.sh --regen
```

Then commit the changed files in `generated/`. See [generated/README.md](../generated/README.md).

### After a change to `game.toml`

```sh
scripts/sync_release_config.sh       # rewrites packaging/release/game.toml; commit it
```

The packaging scripts refuse to run when the shipped copy is out of step.

### After a change to `symbols.toml`

```sh
python3 tools/sync_symbols.py        # rewrites psx_symbols.h; commit it
```

## 2. Packages

All packages are made on Linux, including the Windows ones (cross-compiled with MinGW-w64).

```sh
# the three public packages
scripts/package_all.sh --jobs 3

# also the three private ones: builds that include your own game data, for personal use only
scripts/package_all.sh --data /path/to/poypoy.chd --jobs 3
```

Output, by default in `dist/` inside the repository (`--out DIR` to change):

| File | Variant |
|---|---|
| `public/PoyPoy-windows-x64-setup.exe` | Windows installer, no game data |
| `public/PoyPoy-windows-x64-portable.zip` | Windows portable folder, no game data |
| `public/PoyPoy-linux-x86_64.AppImage` | Linux, no game data |
| `private/PoyPoy-<version>-windows-x64-standalone-setup.exe` | installer with your game data inside |
| `private/PoyPoy-<version>-windows-x64-standalone-portable.zip` | portable folder with your game data inside |
| `private/PoyPoy-<version>-linux-x86_64-standalone.AppImage` | AppImage with your game data inside |

Each file gets a `.sha256` beside it. The public names carry no version number on purpose:
the README links to `releases/latest/download/<name>`, which must not change from release to
release. The version is in `VERSION`, in the installer, in the Windows file properties and in
`RELEASE_MANIFEST.json` inside each package.

**The private files contain the publisher's copyrighted game data. They are for your own use
on your own machines. Never commit, upload or publish them.** `.gitignore` covers `dist/`,
`*.exe`, `*.AppImage`, `*.zip` and `*.chd`.

What the scripts insist on:

- the tracked tree is clean (commit first; `--allow-dirty` marks the package as not publishable);
- `packaging/release/game.toml` is in step with `game.toml`;
- for the **Linux** package, the developer's game data is reachable through the `disc` line
  of `game.toml` (that is, `disc/poypoy.cue` with its `.bin`): the framework's packager
  regenerates the game C, and trains the compiler's profile-guided optimisation with a
  600-frame headless start of the game. The Windows package needs no game data.

Individual steps: `scripts/package_windows.sh` and `scripts/package_linux.sh` (run either
with `--help`); `--reuse-build --standalone-data FILE` repackages the program already built
with the data added.

### Build from a path without your user name

One helper program inside the Linux package records the absolute path it was built in. For
files you publish, run the packaging through

```sh
scripts/package_neutral.sh --data /path/to/poypoy.chd --jobs 3
```

which uses bubblewrap to show the repository's parent folder at `/srv` and runs
`package_all.sh` there (packages land in `<parent>/dist`, the build area is
`<parent>/pkg-work`). Then check with `tools/test/packages/privacy_scan.py`
([RELEASING.md](RELEASING.md)).

### Tools for packaging

The build area and the extra tools live in one folder, by default `pkg-work/` beside the
repository (`--work DIR` or `POYPOY_PKG_WORK`). None of this needs root: Debian packages can
be fetched with `apt-get download` and unpacked with `dpkg -x`.

| Tool | Expected at | How to get it without root |
|---|---|---|
| MinGW-w64 GCC, posix threads | `pkg-work/mingw` (`MINGW_HOME`): `bin/x86_64-w64-mingw32-gcc` etc., `root/usr/...` | `apt-get download gcc-mingw-w64-x86-64-posix g++-mingw-w64-x86-64-posix gcc-mingw-w64-x86-64-posix-runtime gcc-mingw-w64-base binutils-mingw-w64-x86-64 mingw-w64-x86-64-dev mingw-w64-common libz-mingw-w64-dev`, `dpkg -x` each into `root/`, then symbolic links in `bin/` from `x86_64-w64-mingw32-<tool>` to `../root/usr/bin/x86_64-w64-mingw32-<tool>` (`-posix` suffix for gcc, g++, cpp) |
| NSIS 3 (installer compiler) | `pkg-work/nsis/root/usr` (`NSIS_HOME`) | `apt-get download nsis nsis-common`, `dpkg -x` into `root/` |
| linuxdeploy, appimagetool | `pkg-work/cache/recomp-appimage-tools` | fetched by the framework on the first Linux package build (pinned by hash) |
| cmake, ninja, python3, unzip | `PATH` | system packages |

With system-wide installs (`sudo apt install gcc-mingw-w64-x86-64-posix g++-mingw-w64-x86-64-posix nsis`)
set `MINGW_HOME` and `NSIS_HOME` to folders laid out as above; this variant has not been tried.

### How the Windows build differs

The framework's packager refuses to make a Windows package on a non-Windows host.
`scripts/cross_package_windows.py` overrides that one check; everything else is the
framework's own code. Consequences:

- the committed `generated/` C is used as is (the Windows recompiler cannot run on Linux);
- no profile-guided optimisation (it needs to run the built program);
- the C++ runtime, libgcc, winpthread and SDL3 are linked statically into the exe, so it
  imports system DLLs only;
- OpenGL is the only renderer (the Vulkan renderer is stubbed out);
- the installer is NSIS with a 32-bit stub (runs on every 64-bit Windows), installs per user
  under `%LOCALAPPDATA%\Programs\Poy Poy`, needs no administrator rights, and keeps saves,
  settings and a `gamedata\poypoy.chd` on uninstall unless asked to remove them.

Known traps: re-configuring an existing cross-build folder fails, so the script always starts
a fresh one; a build area made from another source path poisons the next build (delete
`pkg-work/linux-build/fw-work/linux`).

Measured with 3 jobs and a warm cache: Windows build about 7 minutes, each Windows packaging
step 1 to 2 minutes, Linux package (regenerate, train, AppImage) about 10 minutes.

### Checking the packages

`tools/test/packages/verify_packages.sh` runs every check this Linux machine can do,
including the installers and the Windows program under Wine. See [TESTING.md](TESTING.md).
"Ran under Wine" is the strongest claim available without a Windows PC.

## 3. Where bundled data goes

One name, in four places that must agree: `game_data = "gamedata/poypoy.chd"` in `game.toml`,
`POYPOY_DATA_DIR` / `POYPOY_DATA_FILE` in `launcher/poypoy_launcher.c`, `BUNDLED_DATA_DIR` at
the top of both packaging scripts, and `bundled_dir=` in `packaging/linux/AppRun`
(`package_linux.sh` checks the last one).
