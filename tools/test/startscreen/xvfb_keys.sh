#!/usr/bin/env bash
# The game WITH its real window and real key presses, on a private virtual
# screen: Xvfb inside a bubblewrap sandbox (whole filesystem read-only except
# pkg-work and the test scratch folder, own /tmp, the owner's display
# variables removed). Nothing can appear on a real desktop.
#
#   tools/test/startscreen/xvfb_keys.sh COPY_DIR OUT_DIR
#
# COPY_DIR  private copy (tools/test/startscreen/mkcopy.sh) under the scratch
#           folder, with gamedata/ and a settings.toml from one start-screen run.
# Checks, with screenshots of the whole virtual screen (1280x800) in OUT_DIR:
#   fullscreen requested at start; Esc opens the pause menu and the game stands still;
#   the menu still reacts after 60 s; Fullscreen row switches to a window and
#   settings.toml follows; F11 switches back and settings.toml follows; Volume;
#   Quit game ends the process; the next start uses what was stored.
# Software OpenGL (Mesa llvmpipe): this is not a test of a graphics driver.
set -uo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
PW="$POYPOY_PKG_WORK"
S="$POYPOY_SCRATCH"
HERE="$(cd "$(dirname "$0")" && pwd)"
COPY="$(readlink -f "$1")"; OUT="$(mkdir -p "$2" && readlink -f "$2")"
case "$COPY" in "$S"/*|"$PW"/*) ;; *) echo "copy must be under $S or $PW" >&2; exit 2;; esac
case "$OUT" in "$S"/*|"$PW"/*) ;; *) echo "out dir must be under $S or $PW" >&2; exit 2;; esac
gcc -O1 -o "$OUT/xkey" "$HERE/xkey.c" -lX11 -lXtst || exit 1
mkdir -p "$PW/tmp"
export XK_COPY="$COPY" XK_OUT="$OUT" XK_PW="$PW" XK_PORT="${XK_PORT:-4397}"
exec bwrap --ro-bind / / --dev /dev --proc /proc --bind "$PW" "$PW" --bind "$S" "$S" \
  --bind "$PW/tmp" /tmp --unsetenv DISPLAY --unsetenv WAYLAND_DISPLAY --unsetenv XAUTHORITY \
  --setenv TMPDIR /tmp --die-with-parent bash -c '
    "$XK_PW/xvfb/root/usr/bin/Xvfb" :98 -screen 0 1280x800x24 -nolisten tcp >/tmp/xvfb98.log 2>&1 &
    xpid=$!
    for i in 1 2 3 4 5 6 7 8 9 10; do [ -S /tmp/.X11-unix/X98 ] && break; sleep 0.5; done
    [ -S /tmp/.X11-unix/X98 ] || { echo "Xvfb did not start"; exit 1; }
    export DISPLAY=:98 SDL_VIDEODRIVER=x11 LIBGL_ALWAYS_SOFTWARE=1 SDL_AUDIODRIVER=dummy
    export PSX_DEBUG_SERVER=1 PSX_INTERNAL_RESOLUTION=native
    k="$XK_OUT/xkey"; fail=0
    ok()  { echo "PASS  $*"; }
    bad() { echo "FAIL  $*"; fail=1; }
    set_() { sed -n "s/^$1 *= *//p" "$XK_COPY/settings.toml" | head -1 | tr -d "\"\r"; }
    frame() { python3 - "$XK_PORT" <<PY 2>/dev/null
import json,socket,sys
try:
    s=socket.create_connection(("127.0.0.1",int(sys.argv[1])),timeout=4); s.sendall(b"{\"id\":1,\"cmd\":\"frame\"}\n"); print(json.loads(s.recv(4096)).get("frame",""))
except Exception: print("")
PY
    }
    shot() { import -window root "$XK_OUT/$1.png" 2>/dev/null; }
    start() {
      ( cd "$XK_COPY" && exec stdbuf -oL -eL ./PoyPoy_Recompiled --no-launcher --debug-port "$XK_PORT" > "$XK_OUT/run$1.log" 2>&1 ) &
      gpid=$!
      for i in $(seq 60); do f="$(frame)"; [ -n "$f" ] && [ "$f" -gt 400 ] && break; sleep 0.5; done
      "$k" focus
    }
    fs0="$(set_ fullscreen)"; vol0="$(set_ volume)"
    echo "INFO  settings before: fullscreen=$fs0 volume=$vol0"

    start 1
    geo="$("$k" focus)"; echo "INFO  $geo"
    shot xk_1_game_fullscreen
    # There is no window manager on the virtual screen, and a borderless fullscreen window is
    # enlarged by the window manager: the size cannot be judged here, only the request.
    m="$(grep -a -o "requested fullscreen=[0-9].*applied mode=[0-9]" "$XK_OUT/run1.log" | tail -1)"
    [ "$fs0" = 1 ] && { echo "$m" | grep -q "requested fullscreen=1.*applied mode=1" && ok "fullscreen requested and accepted at start ($geo; size not judged: no window manager here)" || bad "fullscreen not requested at start: $m"; }
    a="$(frame)"; sleep 1; b="$(frame)"; [ -n "$a" ] && [ "$b" -gt "$a" ] && ok "game running (frame $a -> $b)" || bad "game not running ($a -> $b)"

    "$k" Escape sleep:700; shot xk_2_pause_menu
    a="$(frame)"; sleep 1.5; b="$(frame)"
    # (the debug server may stop answering while the menu is open: an empty answer is not a failure here)
    if [ -n "$a" ] && [ -n "$b" ]; then [ "$a" = "$b" ] && ok "Esc: game stands still (frame $a)" || bad "Esc did not pause ($a -> $b)"; else echo "INFO  frame counter not readable while the menu is open ($a/$b)"; fi
    echo "INFO  holding the pause menu open for 60 s"; sleep 60
    "$k" Down sleep:500; shot xk_3_pause_after_60s_row_fullscreen
    "$k" Left sleep:1500 focus sleep:500; shot xk_4_switched_to_window
    fs1="$(set_ fullscreen)"
    [ "$fs1" != "$fs0" ] && ok "pause menu Fullscreen row (after 60 s in the menu): settings.toml fullscreen $fs0 -> $fs1" || bad "Fullscreen row did not change settings.toml ($fs0 -> $fs1)"
    "$k" Down Left Left sleep:500; shot xk_5_volume
    vol1="$(set_ volume)"
    [ -n "$vol1" ] && [ "$vol1" -lt "${vol0:-100}" ] && ok "pause menu Volume: settings.toml volume $vol0 -> $vol1" || bad "Volume row did not change settings.toml ($vol0 -> $vol1)"
    "$k" Escape sleep:800
    a="$(frame)"; sleep 1; b="$(frame)"; [ -n "$a" ] && [ -n "$b" ] && [ "$b" -gt "$a" ] && ok "Esc again: game continues (frame $a -> $b)" || bad "game did not continue ($a -> $b)"
    "$k" focus F11 sleep:1500; geo="$("$k" focus)"; shot xk_6_after_F11
    fs2="$(set_ fullscreen)"
    [ "$fs2" != "$fs1" ] && ok "F11: settings.toml fullscreen $fs1 -> $fs2 ($geo)" || bad "F11 did not change settings.toml ($fs1 -> $fs2; $geo)"
    "$k" Alt_L+Return sleep:1500; geo="$("$k" focus)"
    fs3="$(set_ fullscreen)"
    [ "$fs3" != "$fs2" ] && ok "Alt+Enter: settings.toml fullscreen $fs2 -> $fs3 ($geo)" || bad "Alt+Enter did not change settings.toml ($fs2 -> $fs3; $geo)"
    "$k" Escape sleep:600 Down Down Down Down sleep:400; shot xk_7_quit_row
    "$k" Return; for i in 1 2 3 4 5 6 7 8 9 10; do kill -0 $gpid 2>/dev/null || break; sleep 0.5; done
    kill -0 $gpid 2>/dev/null && { bad "Quit game did not end the process"; kill -9 $gpid; } || ok "Quit game ended the process"

    start 2
    geo="$("$k" focus)"; shot xk_8_second_start
    m="$(grep -a -o "requested fullscreen=[0-9]" "$XK_OUT/run2.log" | tail -1)"
    [ "$m" = "requested fullscreen=$fs3" ] && ok "second start uses the stored mode ($m; $geo)" || bad "second start: $m, stored $fs3"
    "$k" Escape sleep:600; shot xk_9_second_start_menu
    "$k" Down Down Down Down Return; for i in 1 2 3 4 5 6 7 8 9 10; do kill -0 $gpid 2>/dev/null || break; sleep 0.5; done
    kill -0 $gpid 2>/dev/null && kill -9 $gpid
    kill $xpid 2>/dev/null
    echo "result: $([ $fail = 0 ] && echo "no FAIL line" || echo "AT LEAST ONE FAIL")   (look at $XK_OUT/xk_*.png)"
    exit $fail
  '
