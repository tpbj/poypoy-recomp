#!/usr/bin/env bash
# ident.sh BUILD_DIR LABEL SCRIPT LO HI [PORT=4383]: one deterministic run of an input script (fp.py),
# fingerprints of frames LO..HI saved to $POYPOY_SCRATCH/identity/fp-LABEL.json, then the instance is killed.
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
cd "$POYPOY_ROOT"
dir=$1; label=$2; script=$3; lo=$4; hi=$5; port=${6:-4383}
log="$POYPOY_SCRATCH/identity"; mkdir -p "$log"; rm -rf "$log/cards-$label"
env -u DISPLAY -u WAYLAND_DISPLAY PSX_DEBUG_SERVER=1 PSX_INTERNAL_RESOLUTION=native PSX_DEBUG_FMV_QUIET=0 \
  timeout -s KILL 900 "$dir/PoyPoy_Recompiled" --no-launcher --headless --debug-port "$port" \
  --memcard-dir "$log/cards-$label" --disc "$POYPOY_DISC" \
  > "$log/ident-$label.log" 2>&1 &
sleep 1
python3 tools/test/identity/fp.py "$port" "$script" "$lo" "$hi" "$POYPOY_SCRATCH/identity/fp-$label.json"
pid=$(pgrep -a -x PoyPoy_Recompil | grep -- "--debug-port $port " | cut -d' ' -f1)
[ -n "$pid" ] && kill -9 $pid
grep -h "poypoy.revival" "$log/ident-$label.log" | head -3
