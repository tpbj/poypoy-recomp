#!/usr/bin/env bash
# Kill the headless instance(s) that own the given debug port(s) (4372..4379 only), by pid.
# Never touches build-release/ instances or port 4370.   Usage: stop_headless.sh 4372 [4373 ...]
set -u
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
for port in "$@"; do
  case "$port" in 437[2-9]) ;; *) echo "refusing port $port" >&2; continue;; esac
  pgrep -a -x PoyPoy_Recompil | grep -v 'build-release/' | grep -- "--debug-port $port " |
  while read -r pid rest; do kill -9 "$pid" && echo "killed $pid ($rest)"; done
done
