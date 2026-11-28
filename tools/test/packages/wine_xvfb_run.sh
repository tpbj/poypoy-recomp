#!/usr/bin/env bash
# Run the Windows exe WITH its window under wine, on a private virtual screen (Xvfb) inside a
# bubblewrap sandbox. Used to look at the start screen of the Windows build without a Windows
# machine and without touching the real desktop:
#   - the sandbox makes the whole filesystem read-only except pkg-work (and the test scratch
#     dir), and gives it its own /tmp, so the real X / Wayland sockets are not even visible
#     and wine cannot write into the home folder;
#   - the virtual screen is display :97 of an Xvfb started inside the sandbox (user-space
#     copy of Debian's xvfb package under pkg-work/xvfb); rendering is Mesa software GL.
# This is NOT a test of a real Windows graphics driver.
#
#   wine_xvfb_run.sh FOLDER "LNG_SCRIPT" [SECONDS=120] [-- extra exe args]
#
# FOLDER      program folder under pkg-work (unzipped portable ZIP)
# LNG_SCRIPT  start-screen script (recomp-ui/src/common/launcher_debug.h), e.g.
#             'wait:60;shot:Z:\home\...\a.png;quit'   ('' = no script)
# Log: pkg-work/wt/xvfb-run.log
set -uo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
PW="$POYPOY_PKG_WORK"
DIR="$(readlink -f "$1")"; SCRIPT="$2"; LIMIT="${3:-120}"; shift; shift; [ $# -gt 0 ] && shift
[ "${1:-}" = "--" ] && shift
case "$DIR" in "$PW"/*) ;; *) echo "folder must be under $PW" >&2; exit 2;; esac
S="$POYPOY_SCRATCH"
mkdir -p "$PW/tmp" "$PW/wt"
export XV_DIR="$DIR" XV_SCRIPT="$SCRIPT" XV_LIMIT="$LIMIT" XV_PW="$PW"
exec bwrap --ro-bind / / --dev /dev --proc /proc --bind "$PW" "$PW" --bind "$S" "$S" \
  --bind "$PW/tmp" /tmp --unsetenv DISPLAY --unsetenv WAYLAND_DISPLAY --unsetenv XAUTHORITY \
  --setenv TMPDIR /tmp --die-with-parent \
  bash -c '
    "$XV_PW/xvfb/root/usr/bin/Xvfb" :97 -screen 0 1280x800x24 -nolisten tcp >/tmp/xvfb.log 2>&1 &
    xpid=$!
    for i in 1 2 3 4 5 6 7 8 9 10; do [ -S /tmp/.X11-unix/X97 ] && break; sleep 0.5; done
    [ -S /tmp/.X11-unix/X97 ] || { echo "Xvfb did not start"; cat /tmp/xvfb.log; exit 1; }
    . "$XV_PW/wine/wine-env.sh" "$XV_PW/wt/prefix-xvfb" && wine_init_prefix || exit 1
    export DISPLAY=:97 LIBGL_ALWAYS_SOFTWARE=1 SDL_AUDIODRIVER=dummy RECOMP_UI_BUILTIN_FILE_PICKER=1
    [ -n "$XV_SCRIPT" ] && export LNG_SCRIPT="$XV_SCRIPT"
    cd "$XV_DIR"
    timeout -s KILL "$XV_LIMIT" "$WINE" ./PoyPoy_Recompiled.exe "$@" > "$XV_PW/wt/xvfb-run.log" 2>&1
    echo "exe exit code: $?"
    "$WINESERVER_BIN" -k 2>/dev/null
    kill $xpid 2>/dev/null
  ' bash "$@"
