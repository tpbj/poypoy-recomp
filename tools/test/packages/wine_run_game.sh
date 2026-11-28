#!/usr/bin/env bash
# Start the Windows game exe HEADLESS under wine from a program folder; run this as a
# BACKGROUND job, drive it with tools/drive.py (PSX_DBG_PORT=PORT), stop it with
# wine_stop_game.sh PORT. No window can open: wine-env.sh removes the display variables and
# the game runs with --headless (software renderer, no SDL window, no sound device).
#
#   wine_run_game.sh FOLDER PORT [SECONDS=600] [DISC]
#
# FOLDER  a Linux path holding PoyPoy_Recompiled.exe (unzipped portable ZIP, or an installed
#         copy inside a wine prefix); it must lie under pkg-work.
# PORT    debug port, 4390-4393 for these tests.
# DISC    Linux path of a game-data image. Default: none at all when FOLDER/gamedata holds a
#         .chd/.cue (the private variant: the game must find it by itself), else
#         $POYPOY_DISC passed with --disc.
# WINE_PREFIX_DIR  prefix to use (default pkg-work/wt/prefix-game-PORT).
# Log: pkg-work/wt/game-PORT.log.  Saves go to FOLDER/saves-PORT (private per test).
set -uo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
PW="$POYPOY_PKG_WORK"
DIR="$(readlink -f "$1")"; PORT="$2"; LIMIT="${3:-600}"; DISC="${4:-}"
case "$DIR" in "$PW"/*) ;; *) echo "folder must be under $PW" >&2; exit 2;; esac
[ -f "$DIR/PoyPoy_Recompiled.exe" ] || { echo "no PoyPoy_Recompiled.exe in $DIR" >&2; exit 2; }
ARGS=()
if [ -z "$DISC" ] && [ -z "$(ls "$DIR"/gamedata/*.chd "$DIR"/gamedata/*.cue 2>/dev/null | head -1)" ]; then
  DISC="$POYPOY_DISC"
fi
if [ -n "$DISC" ]; then DISC="$(readlink -f "$DISC")"; ARGS=(--disc "Z:${DISC//\//\\}"); fi
if ss -ltn 2>/dev/null | grep -q ":$PORT "; then echo "port $PORT is already in use" >&2; exit 1; fi
PREFIX="${WINE_PREFIX_DIR:-$PW/wt/prefix-game-$PORT}"
. "$PW/wine/wine-env.sh" "$PREFIX" && wine_init_prefix || exit 1
cd "$DIR"
echo "disc argument: ${DISC:-none (the game finds its own data)}" > "$PW/wt/game-$PORT.log"
exec env PSX_DEBUG_SERVER=1 PSX_INTERNAL_RESOLUTION=native \
  timeout -s KILL "$LIMIT" "$WINE" ./PoyPoy_Recompiled.exe --no-launcher --headless \
  --debug-port "$PORT" --memcard-dir "saves-$PORT" "${ARGS[@]}" \
  >> "$PW/wt/game-$PORT.log" 2>&1
