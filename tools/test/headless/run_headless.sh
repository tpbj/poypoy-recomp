#!/usr/bin/env bash
# Start ONE fast headless test instance.  Run it as a BACKGROUND terminal job; it stays in the
# foreground of that job and is hard-killed after LIMIT seconds.
#
#   tools/test/headless/run_headless.sh [PORT=4372] [LIMIT_SECONDS=900] [BUILD_DIR=build-re]
#
# Then drive it:  PSX_DBG_PORT=4372 tools/dbg.py frame
# Stop it:        tools/test/headless/stop_headless.sh 4372     (kills the game pid itself;
#                 `kill %1` on the timeout wrapper orphans the game, which then keeps the port
#                 and silently answers the next run's debug commands)
set -euo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
cd "$(dirname "$0")/../../.."
port=${1:-4372}; limit=${2:-900}; dir=${3:-build-re}
case "$dir" in *build-release*) echo "use a private build copy, not build-release" >&2; exit 2;; esac
if pgrep -a -x PoyPoy_Recompil | grep -q -- "--debug-port $port "; then
  echo "an instance already owns debug port $port:" >&2
  pgrep -a -x PoyPoy_Recompil | grep -- "--debug-port $port " >&2
  exit 1
fi
mkdir -p "$POYPOY_SCRATCH/perf"
# PSX_INTERNAL_RESOLUTION=native : software surface at 1x even if settings.toml is missing/4x
# --memcard-dir saves-PORT       : private memory cards (relative = next to the executable)
exec env PSX_DEBUG_SERVER=1 PSX_INTERNAL_RESOLUTION=native \
  timeout -s KILL "$limit" "$dir/PoyPoy_Recompiled" --no-launcher --headless \
  --debug-port "$port" --memcard-dir "saves-$port" \
  --disc "$POYPOY_DISC" \
  > "$POYPOY_SCRATCH/perf/headless-$port.log" 2>&1
