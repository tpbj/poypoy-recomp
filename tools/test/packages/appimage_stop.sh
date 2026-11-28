#!/usr/bin/env bash
# Stop the AppImage test instance on PORT (started by appimage_run.sh): kills only processes
# whose command line carries "--debug-port PORT" and whose data dir is pkg-work/wt/ai-PORT.
#   appimage_stop.sh PORT
set -uo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
PORT="$1"
for pid in $(pgrep -f -- "--debug-port $PORT( |\$)"); do
  [ "$pid" = "$$" ] && continue
  cmd="$(tr '\0' ' ' < /proc/$pid/cmdline 2>/dev/null)"
  case "$cmd" in *build-release*) continue;; esac
  case "$cmd" in *"/wt/ai-$PORT/"*|*AppImage*|*"timeout -s KILL"*) kill -9 "$pid" 2>/dev/null;; esac
done
sleep 1
ss -ltn 2>/dev/null | grep -q ":$PORT " && echo "port $PORT still in use" || echo "stopped $PORT"
