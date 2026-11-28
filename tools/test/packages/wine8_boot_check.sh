#!/usr/bin/env bash
# Second-opinion boot of the Windows exe under Debian's wine 8 (64-bit only, reports
# Windows 7): headless, 40 seconds, private saves. Background job; then take a screenshot
# with PSX_DBG_PORT=PORT tools/drive.py shot:NAME.
#   wine8_boot_check.sh FOLDER PORT
set -uo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
PW="$POYPOY_PKG_WORK"
DIR="$(readlink -f "$1")"; PORT="$2"
DISC="$POYPOY_DISC"
export WINE_FLAVOR=8
. "$PW/wine/wine-env.sh" "$PW/wt/prefix-w8" && wine_init_prefix || exit 1
cd "$DIR"
PSX_DEBUG_SERVER=1 PSX_INTERNAL_RESOLUTION=native timeout -s KILL 40 "$WINE" ./PoyPoy_Recompiled.exe \
  --no-launcher --headless --debug-port "$PORT" --memcard-dir "saves-w8" --disc "Z:${DISC//\//\\}" \
  > "$PW/wt/game-w8.log" 2>&1
"$WINESERVER_BIN" -k 2>/dev/null
