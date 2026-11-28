#!/usr/bin/env bash
# Stop the wine test instance started by wine_run_game.sh on PORT: kill exactly the processes
# whose command line carries "--debug-port PORT" (the timeout wrapper and the game), then the
# prefix's wineserver. Never kills by name, so the owner's own game is not touched.
#   wine_stop_game.sh PORT
set -uo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
PW="$POYPOY_PKG_WORK"
PORT="$1"
for pid in $(pgrep -f -- "PoyPoy_Recompiled.exe .*--debug-port $PORT( |$)"); do
  [ "$pid" = "$$" ] && continue
  case "$(tr '\0' ' ' < /proc/$pid/cmdline 2>/dev/null)" in *build-release*) continue;; esac
  kill -9 "$pid" 2>/dev/null
done
PREFIX="${WINE_PREFIX_DIR:-$PW/wt/prefix-game-$PORT}"
( . "$PW/wine/wine-env.sh" "$PREFIX" && "$WINESERVER_BIN" -k 2>/dev/null ) || true
sleep 1
ss -ltn 2>/dev/null | grep -q ":$PORT " && echo "port $PORT still in use" || echo "stopped $PORT"
