#!/usr/bin/env bash
# Start an AppImage of the game HEADLESS in a clean pretend home under pkg-work (never the
# real ~/.local/share/poypoy). Run as a BACKGROUND job; drive with tools/drive.py
# (PSX_DBG_PORT=PORT); stop with appimage_stop.sh PORT.
#
#   appimage_run.sh APPIMAGE PORT [SECONDS=600] [DISC]
#
# DISC  omit it for the private standalone AppImage: the image must find its own bundled data.
#       For the public AppImage pass the disc image (default $POYPOY_DISC is
#       used when the image has no bundled data and DISC is not given).
# LNG_SCRIPT set in the environment: run the START SCREEN off-screen instead (SDL offscreen
#       driver, software GL) with that script, e.g. 'wait:60;shot:/abs/a.png;quit'.
# Log: pkg-work/wt/appimage-PORT.log; data dir: pkg-work/wt/ai-PORT/data
set -uo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
PW="$POYPOY_PKG_WORK"
IMG="$(readlink -f "$1")"; PORT="$2"; LIMIT="${3:-600}"; DISC="${4:-}"
REAL_HOME="$HOME"
T="$PW/wt/ai-$PORT"; rm -rf "$T"; mkdir -p "$T/home" "$T/data"
unset DISPLAY WAYLAND_DISPLAY
export HOME="$T/home" XDG_DATA_HOME="$T/home/.local/share" XDG_CONFIG_HOME="$T/home/.config" XDG_CACHE_HOME="$T/home/.cache"
export POYPOYRECOMP_DATA_DIR="$T/data"
ARGS=()
# NO_DISC=1: never pass a disc (the public image as a player first starts it).
case "$(basename "$IMG")" in *standalone*) ;; *) [ -n "$DISC" ] || [ "${NO_DISC:-0}" = 1 ] || DISC="$POYPOY_DISC";; esac
[ -n "$DISC" ] && ARGS+=(--disc "$DISC")
cd "$T"
if [ -n "${LNG_SCRIPT:-}" ]; then
  export SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy LIBGL_ALWAYS_SOFTWARE=1 LNG_TEST_HIDDEN=1 RECOMP_UI_BUILTIN_FILE_PICKER=1
  exec timeout -s KILL "$LIMIT" "$IMG" "${ARGS[@]}" > "$PW/wt/appimage-$PORT.log" 2>&1
fi
exec env PSX_DEBUG_SERVER=1 PSX_INTERNAL_RESOLUTION=native timeout -s KILL "$LIMIT" "$IMG" \
  --no-launcher --headless --debug-port "$PORT" --memcard-dir "saves-$PORT" "${ARGS[@]}" \
  > "$PW/wt/appimage-$PORT.log" 2>&1
