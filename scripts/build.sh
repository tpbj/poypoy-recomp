#!/usr/bin/env bash
# Build the game on Linux. The one command a developer needs.
#
#   ./scripts/build.sh            build build-release/PoyPoy_Recompiled
#   ./scripts/build.sh --run      build, then open the start screen
#   ./scripts/build.sh --play     build, then start the game directly
#   ./scripts/build.sh --regen    regenerate generated/ from the game data first
#                                 (only after a change to seeds/ or to the
#                                 [recompiler] part of game.toml)
#
# The first run also builds the recompiler tools (build-recompiler/, about a
# minute). Everything is compiled from the committed generated/ C; the game
# data is needed only to RUN the game and for --regen.
#
# Game data for --run / --play / --regen, first match wins:
#   1. build-release/gamedata/poypoy.chd (or any .chd / .cue there): the same
#      place a player uses; --run then starts exactly as a player's copy does
#   2. the file named by the environment variable POYPOY_DISC
#   3. disc/poypoy.cue (with poypoy.bin beside it) in this repository;
#      disc/ is ignored by git
#
# If a file local-env.sh exists in the repository root it is sourced first
# (untracked; for PATH additions and POYPOY_DISC on your machine).
# Details: docs/BUILDING.md.
set -euo pipefail
cd "$(dirname "$0")/.."
if [ -f local-env.sh ]; then . ./local-env.sh; fi
DISC="${POYPOY_DISC:-$PWD/disc/poypoy.cue}"

REGEN=0; RUN=0; DIRECT=0
for a in "$@"; do
  case "$a" in
    --regen) REGEN=1 ;;
    --run) RUN=1 ;;
    --play) RUN=1; DIRECT=1 ;;
    -h|--help) sed -n '2,24p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown argument: $a (try --help)" >&2; exit 2 ;;
  esac
done

if [ ! -f psxrecomp/psxrecomp_cli.py ]; then
  echo "psxrecomp/ is empty. Run: git submodule update --init --recursive" >&2
  exit 1
fi

# The recompiler tools (also used by the build to produce the bundled
# open-source BIOS code).
if [ ! -d build-recompiler ]; then
  ./psxrecomp/tools/ci/build_emitters.sh
fi

if [ "$REGEN" = 1 ]; then
  [ -f "$DISC" ] || { echo "--regen needs the game data: $DISC not found (set POYPOY_DISC)" >&2; exit 1; }
  python3 psxrecomp/psxrecomp_cli.py generate \
    --config game.toml --project-root . --disc "$DISC"
fi

# A build folder whose configure step failed has no build.ninja; remove it so
# its stale CMake cache cannot poison the retry.
if [ -d build-release ] && [ ! -f build-release/build.ninja ]; then
  rm -rf build-release
fi

python3 psxrecomp/psxrecomp_cli.py rebuild \
  --config game.toml --project-root . --build-dir build-release --no-pgo

if [ "$RUN" = 1 ]; then
  exe="build-release/$(cat build-release/psxrecomp_exe_name-psx-runtime.txt)"
  [ -x "$exe" ] || { echo "the built program was not found: $exe" >&2; exit 1; }
  if ls build-release/gamedata/*.chd build-release/gamedata/*.cue >/dev/null 2>&1; then
    # Game data is where a player would put it: start as a player's copy does.
    if [ "$DIRECT" = 1 ]; then exec "$exe" --no-launcher; fi
    exec "$exe" --launcher
  fi
  [ -f "$DISC" ] || { echo "no game data: put poypoy.chd in build-release/gamedata/ or set POYPOY_DISC (docs/BUILDING.md)" >&2; exit 1; }
  if [ "$DIRECT" = 1 ]; then exec "$exe" --no-launcher --disc "$DISC"; fi
  exec "$exe" --launcher --disc "$DISC"
fi
