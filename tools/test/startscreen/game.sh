#!/usr/bin/env bash
# Start the game headless from a private copy, as a packaged game starts: no
# --disc (the copy's gamedata/ folder supplies the data) and no --memcard-dir
# (the save marked on the start screen is loaded). Run as a background job.
#   tools/test/startscreen/game.sh COPY_DIR PORT [SECONDS] [extra args]
# DISC=1 adds "--disc $POYPOY_DISC" (the developer path).
set -euo pipefail
copy="$1"; port="$2"; limit="${3:-300}"; shift; shift; [ $# -gt 0 ] && shift
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
unset DISPLAY WAYLAND_DISPLAY
cd "$copy"
disc=(); [ "${DISC:-0}" = 1 ] && disc=(--disc "$POYPOY_DISC")
exec env PSX_DEBUG_SERVER=1 PSX_INTERNAL_RESOLUTION=native \
  timeout -s KILL "$limit" ./PoyPoy_Recompiled --no-launcher --headless \
  --debug-port "$port" "${disc[@]}" "$@" > "game-$port.log" 2>&1
