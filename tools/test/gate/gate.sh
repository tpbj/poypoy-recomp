#!/usr/bin/env bash
# Regression gate for the current build-release/ binary (or the build folder named by GATE_BUILD),
# without touching that folder or saves/:
# slim private copy build-gate/, card dir with completion/06-complete.mcd, one headless instance.
#   tools/test/gate/gate.sh [PORT=4377]        (foreground, about 5 minutes; needs POYPOY_DISC)
# Result: last line GATE PASS / GATE FAIL; screenshots in $OUT (default scratch fx/gate).
set -uo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
cd "$(dirname "$0")"
ROOT=$(cd ../../.. && pwd)
port=${1:-4377}
B=$ROOT/build-gate
OUT=${OUT:-$POYPOY_SCRATCH/fx/gate}
mkdir -p "$OUT"
rm -rf "$B"; mkdir -p "$B/cards"
# Copy what the program reads beside itself. A build that has never been run
# lacks the files a first start creates (cache, input.ini, ...); they are optional.
for f in PoyPoy_Recompiled PoyPoy_Recompiled.execution.json assets bios bios.cfg cache game.toml \
         game_options.toml mods overlay_toolchain overlay_captures.json overlay_captures.json.d \
         psx_execution input.ini psx_game_version.txt; do
  [ -e "${GATE_BUILD:-$ROOT/build-release}/$f" ] && cp -r "${GATE_BUILD:-$ROOT/build-release}/$f" "$B/"
done
cp "$ROOT/config/keybinds.ini" "$B/keybinds.ini"
printf 'format_version = 2\n' > "$B/mods/state.toml"      # mods off
cp "$ROOT/completion/06-complete.mcd" "$B/cards/card1.mcd"
FX_BUILD=$B ./run.sh "$port" 1500 cards &
sleep 10
PSX_DBG_PORT=$port MM_SHOTS=$OUT python3 gate.py gate
rc=$?
python3 "$ROOT/tools/test/headless/mc.py" info "$B/cards/card1.mcd" | head -3
grep -c . "$POYPOY_SCRATCH/fx/headless-$port.log" | sed 's/^/log lines: /'
grep -i -n "unavailable\|error\|fail\|abort\|corrupt" "$POYPOY_SCRATCH/fx/headless-$port.log" | head
pgrep -a -x PoyPoy_Recompil | grep -- "--debug-port $port " | while read -r pid rest; do kill -9 "$pid"; done
cp "$POYPOY_SCRATCH/fx/headless-$port.log" "$OUT/gate.log"
exit $rc
