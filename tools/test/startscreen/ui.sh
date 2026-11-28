#!/usr/bin/env bash
# Run the start screen off-screen (no window on any desktop) and drive it with
# an LNG_SCRIPT (recomp-ui/src/common/launcher_debug.h).
#   tools/test/startscreen/ui.sh COPY_DIR "wait:10;shot:/abs/a.png;quit" [extra args]
# SDL's offscreen video driver + Mesa software GL; DISPLAY / WAYLAND_DISPLAY
# are removed so nothing can reach the owner's session.
set -euo pipefail
copy="$1"; script="$2"; shift 2
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
unset DISPLAY WAYLAND_DISPLAY
export SDL_VIDEODRIVER=offscreen SDL_AUDIODRIVER=dummy LIBGL_ALWAYS_SOFTWARE=1
export LNG_TEST_HIDDEN=1 LNG_NAV_ALWAYS="${LNG_NAV_ALWAYS:-0}"
export RECOMP_UI_BUILTIN_FILE_PICKER=1     # never spawn zenity/kdialog
# The hidden off-screen window never has input focus, and SDL drops gamepad
# button presses of an unfocused application unless told otherwise.
export SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS=1
export LNG_SCRIPT="$script"
# FAKE_HOME=dir: what the file dialogs treat as the player's home folder.
if [ -n "${FAKE_HOME:-}" ]; then export HOME="$FAKE_HOME"; fi
cd "$copy"
# NO_DISC=1: start as a player's first run does, with no disc chosen yet.
if [ "${NO_DISC:-0}" = 1 ]; then
  exec timeout -s KILL "${UI_TIMEOUT:-90}" ./PoyPoy_Recompiled "$@"
fi
exec timeout -s KILL "${UI_TIMEOUT:-90}" ./PoyPoy_Recompiled --launcher --disc "$POYPOY_DISC" "$@"
