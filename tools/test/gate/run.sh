#!/usr/bin/env bash
# Start one headless instance from the private copy build-fx/ (run as a BACKGROUND job).
#   tools/test/gate/run.sh PORT(4372..4379) [LIMIT_SECONDS=1800] [CARD_DIR=saves-PORT] [extra args]
# CARD_DIR is relative to build-fx/ unless absolute.  Extra env: FX_DEBUG=0 starts without the
# debug server.  Log: $POYPOY_SCRATCH/fx/headless-PORT.log
# Stop: tools/test/headless/stop_headless.sh PORT
set -euo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
cd "$(dirname "$0")/../../.."
port=${1:?port}; limit=${2:-1800}; mem=${3:-saves-$port}; shift $(( $# > 3 ? 3 : $# ))
case "$port" in 437[2-9]) ;; *) echo "ports 4372..4379 only" >&2; exit 2;; esac
if pgrep -a -x PoyPoy_Recompil | grep -q -- "--debug-port $port "; then
  echo "an instance already owns debug port $port" >&2; exit 1
fi
mkdir -p "$POYPOY_SCRATCH/fx"
exec env PSX_DEBUG_SERVER="${FX_DEBUG:-1}" PSX_INTERNAL_RESOLUTION=native \
  timeout -s KILL "$limit" "${FX_BUILD:-build-fx}"/PoyPoy_Recompiled --no-launcher --headless \
  --debug-port "$port" --memcard-dir "$mem" \
  --disc "$POYPOY_DISC" "$@" \
  > "$POYPOY_SCRATCH/fx/headless-$port.log" 2>&1
