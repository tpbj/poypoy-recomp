#!/usr/bin/env bash
# Run every standalone check on the current build (default build-release/) in
# private copies, off-screen. About 10 minutes. Prints one summary line per test.
#   POYPOY_CHD=/path/to/a/COPY/of/poypoy.chd tools/test/startscreen/all.sh [OUT_DIR] [BUILD_DIR]
# OUT_DIR default: $POYPOY_SCRATCH/sa-all. Ports used: 4377, 4384-4389, 4397.
set -uo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
cd "$(dirname "$0")/../../.."
ROOT="$PWD"; OUT="${1:-$POYPOY_SCRATCH/sa-all}"; B="${2:-build-release}"
: "${POYPOY_CHD:?set POYPOY_CHD to a copy of the game data file}"
export POYPOY_CHD
unset DISPLAY WAYLAND_DISPLAY
mkdir -p "$OUT"; S=tools/test/startscreen
copy() {   # NAME : private copy with game data and a settings.toml from one start-screen run
  rm -rf "$OUT/$1"; tools/test/startscreen/mkcopy.sh "$OUT/$1" "$B" >/dev/null
  sed -i '/^disc = /d' "$OUT/$1/game.toml"; mkdir -p "$OUT/$1/gamedata" "$OUT/home"
  ln -f "$POYPOY_CHD" "$OUT/$1/gamedata/poypoy.chd"
  ( cd "$OUT" && NO_DISC=1 FAKE_HOME="$OUT/home" "$ROOT/tools/test/startscreen/ui.sh" "$OUT/$1" "wait:25;quit" >/dev/null 2>&1 )
}
stop() {   # PORT : end the instance this script started on that port
  local p
  for p in $(pgrep -x PoyPoy_Recompil); do
    tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null | grep -q -- "--debug-port $1 " && case "$(readlink /proc/$p/cwd)" in "$OUT"/*) kill -9 "$p";; esac
  done
}
echo "binary: $(sha256sum "$B/PoyPoy_Recompiled" | cut -c1-16)  $(date '+%F %T')"

WALK_TMP="$OUT/walk" $S/walk.sh "$OUT/walk-out" "$B" 2>&1 | grep -E "^pages:|^banned-word lines:" | sed 's/^/walk.sh: /'
python3 $S/functional.py "$OUT/fn-out" "$B" > "$OUT/functional.log" 2>&1
echo "functional.py: $(grep -c '^PASS' "$OUT/functional.log") PASS, $(grep -c '^FAIL' "$OUT/functional.log") FAIL"; grep '^FAIL' "$OUT/functional.log"

copy pause
( $S/game.sh "$OUT/pause" 4387 120 & ); sleep 8
python3 $S/pause_menu.py 4387 "$OUT/pause-out" > "$OUT/pause.log" 2>&1
python3 $S/pause_menu.py 4387 "$OUT/pause-out" quit >> "$OUT/pause.log" 2>&1
grep -E "paused|running|process ended|FAIL" "$OUT/pause.log" | sed 's/^/pause_menu.py: /'; stop 4387

copy persist
timeout 300 python3 $S/persist.py "$OUT/persist" 4386 "$OUT/persist-out" 2>&1 | grep -E "^PASS|^FAIL|failed" | sed 's/^/persist.py: /'

copy xk
timeout 400 $S/xvfb_keys.sh "$OUT/xk" "$OUT/xk-out" 2>&1 | grep -E "^PASS|^FAIL|^result" | sed 's/^/xvfb_keys.sh: /'

rm -rf "$OUT/dev"; tools/test/startscreen/mkcopy.sh "$OUT/dev" "$B" >/dev/null
( DISC=1 $S/game.sh "$OUT/dev" 4388 90 & ); sleep 8
python3 tools/test/headless/to_match.py 4388 "$OUT/dev-out" dev 2>&1 | sed 's/^/developer path (--disc, no gamedata): /'; stop 4388

rm -rf "$OUT/fw"; tools/test/startscreen/mkcopy.sh "$OUT/fw" "$B" >/dev/null; mkdir -p "$OUT/fw-out"
( cd "$OUT" && PSX_STANDALONE=0 FAKE_HOME="$OUT/home" "$ROOT/tools/test/startscreen/ui.sh" "$OUT/fw" "wait:25;dump:$OUT/fw-out/home.txt;wait:2;view:settings;wait:8;shot:$OUT/fw-out/settings.png;dump:$OUT/fw-out/settings.txt;wait:2;quit" >/dev/null 2>&1 )
echo "PSX_STANDALONE=0: Advanced button $(grep -c 'Advanced' "$OUT/fw-out/home.txt"), settings page lines naming BIOS / memory card: $(grep -c -i -E 'bios|memory-card|memory card' "$OUT/fw-out/settings.txt")"

OUT="$OUT/gate" tools/test/gate/gate.sh 4377 > "$OUT/gate.log" 2>&1; grep -E "^GATE" "$OUT/gate.log" | sed 's/^/gate.sh: /'
pgrep -a PoyPoy | grep -F "$OUT" && echo "LEFTOVER INSTANCE (above)"
echo "done $(date '+%T')"
