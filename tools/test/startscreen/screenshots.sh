#!/usr/bin/env bash
# Take the start-screen pictures used in the README (docs/images/), off-screen.
#
#   POYPOY_CHD=/path/to/copy.chd tools/test/startscreen/screenshots.sh OUT_DIR [BUILD_DIR]
#
# The start screen prints the saves folder's full path, so a picture taken in
# a working folder would show the user name of whoever took it. This script
# therefore runs a private copy of the build inside a bubblewrap sandbox in
# which that copy appears as /home/player/Games/PoyPoy.
# Writes start-screen.png, settings.png, controls.png and data-missing.png.
set -euo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
cd "$(dirname "$0")/../../.."
out="$(mkdir -p "$1" && cd "$1" && pwd)"; build="${2:-build-release}"
chd="${POYPOY_CHD:?set POYPOY_CHD to a CHD of the game data}"
command -v bwrap >/dev/null || { echo "screenshots: bwrap not found (install bubblewrap)" >&2; exit 1; }
tmp="$POYPOY_SCRATCH/sa/shots"
shoot() { # shoot COPY SCRIPT
  bwrap --ro-bind / / --dev /dev --proc /proc --tmpfs /home \
    --bind "$1" /home/player/Games/PoyPoy --bind "$out" /home/player/out \
    --unsetenv DISPLAY --unsetenv WAYLAND_DISPLAY --setenv HOME /home/player \
    --setenv SDL_VIDEODRIVER offscreen --setenv SDL_AUDIODRIVER dummy \
    --setenv LIBGL_ALWAYS_SOFTWARE 1 --setenv LNG_TEST_HIDDEN 1 \
    --setenv RECOMP_UI_BUILTIN_FILE_PICKER 1 --setenv LNG_SCRIPT "$2" \
    --die-with-parent --chdir /home/player/Games/PoyPoy \
    timeout -s KILL 90 ./PoyPoy_Recompiled >/dev/null 2>&1 || true
}
o=/home/player/out
NO_DISC=1 tools/test/startscreen/mkcopy.sh "$tmp/data" "$build" >/dev/null
mkdir -p "$tmp/data/gamedata"; cp "$chd" "$tmp/data/gamedata/poypoy.chd"
shoot "$tmp/data" "wait:40;shot:$o/start-screen.png;view:options;wait:8;shot:$o/settings.png;view:controls;wait:8;shot:$o/controls.png;wait:2;quit"
NO_DISC=1 tools/test/startscreen/mkcopy.sh "$tmp/nodata" "$build" >/dev/null
shoot "$tmp/nodata" "wait:40;shot:$o/data-missing.png;wait:2;quit"
rm -rf "$tmp"
ls -l "$out"/start-screen.png "$out"/settings.png "$out"/controls.png "$out"/data-missing.png
