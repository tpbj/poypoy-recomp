#!/usr/bin/env bash
# Prove that a newly built game behaves exactly like an older build, frame by
# frame, with the optional game changes off, and that the "Easier dive" option
# itself did not change.
#
#   tools/test/identity/compare_builds.sh OLD_BUILD_DIR [NEW_BUILD_DIR=build-release] [MATCH_END_FRAME=30000]
#
# OLD_BUILD_DIR is a copy of a build folder made before the change (for
# example `cp -r build-release build-base`). Both builds are copied to private
# folders under $POYPOY_SCRATCH/identity; neither build folder is written to.
#
# What is compared (the frame fingerprints of ident.sh / fp.py / fpcmp.py):
#   normal.script   Practice arena: walk, turn, pick up, throw, duck, jumps and
#                   one ordinary dive. old(off) = new(off) = new(mild) = new(generous)
#   control.script  the same plus ONE input that only the option turns into a
#                   dive. old(mild) = new(mild)
#   match.script    a whole scripted Iceberg match with three computer players.
#                   old(off) = new(off)
# Last line: IDENTITY PASS or IDENTITY FAIL. Ports 4380-4383, about 6 minutes.
set -uo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
cd "$POYPOY_ROOT"
OLD="${1:?old build folder}"; NEW="${2:-build-release}"; HI="${3:-30000}"
unset DISPLAY WAYLAND_DISPLAY
W="$POYPOY_SCRATCH/identity"; rm -rf "$W"; mkdir -p "$W"
I=tools/test/identity

# copy NAME SRC MODE : private slim copy of a build folder with the option set
copy() {
  local d="$W/build-$1"; mkdir -p "$d"
  ( cd "$2" && cp -r PoyPoy_Recompiled PoyPoy_Recompiled.execution.json assets bios bios.cfg \
      cache game.toml game_options.toml mods overlay_toolchain overlay_captures.json \
      overlay_captures.json.d psx_execution input.ini psx_game_version.txt "$d/" )
  cp config/keybinds.ini "$d/keybinds.ini"
  printf 'format_version = 2\n' > "$d/mods/state.toml"
  [ "$3" = off ] || POYPOY_BUILD_DIR="$d" python3 tools/mods.py dive "$3" >/dev/null
}
copy old-off "$OLD" off;  copy old-mild "$OLD" mild
copy new-off "$NEW" off;  copy new-mild "$NEW" mild;  copy new-generous "$NEW" generous

run() { $I/ident.sh "$W/build-$1" "$2" "$I/$3" "$4" "$5" "$6" > "$W/$2.txt" 2>&1; }
run old-off normal-old normal.script 2600 3900 4380 &
run new-off normal-new normal.script 2600 3900 4381 &
run new-mild normal-mild normal.script 2600 3900 4382 &
wait
run new-generous normal-generous normal.script 2600 3900 4380 &
run old-mild control-old control.script 2600 3960 4381 &
run new-mild control-new control.script 2600 3960 4382 &
wait
run old-off match-old match.script 2600 "$HI" 4380 &
run new-off match-new match.script 2600 "$HI" 4381 &
wait

fail=0
cmp() {
  echo "== $1 vs $2"
  python3 $I/fpcmp.py "$W/fp-$1.json" "$W/fp-$2.json" || fail=1
}
cmp normal-old normal-new
cmp normal-new normal-mild
cmp normal-new normal-generous
cmp control-old control-new
cmp match-old match-new
# The option must actually have fired in the control run, or the comparison
# above proves nothing about it.
if python3 $I/fpcmp.py "$W/fp-normal-mild.json" "$W/fp-control-new.json" >/dev/null 2>&1; then
  echo "control run does not differ from the normal run: the option did not fire"; fail=1
fi
[ "$fail" = 0 ] && echo "IDENTITY PASS" || echo "IDENTITY FAIL"
exit $fail
