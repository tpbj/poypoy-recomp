#!/usr/bin/env bash
# Slim private copy of the build directory for launcher tests: the executable
# plus what it reads beside itself, with its own settings and saves/.
#   tools/test/startscreen/mkcopy.sh DEST [BUILD_DIR]
set -euo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
cd "$(dirname "$0")/../../.."
dest="$1"; src="${2:-build-release}"
rm -rf "$dest"; mkdir -p "$dest"
for f in PoyPoy_Recompiled PoyPoy_Recompiled.execution.json game.toml game_options.toml \
         psx_game_version.txt assets bios mods; do
  [ -e "$src/$f" ] && cp -r "$src/$f" "$dest/"
done
cp config/keybinds.ini "$dest/keybinds.ini"
# Make the copy its own project root, as a packaged game is. Without this the
# runtime walks up to the first folder with a .git / .gitignore / CMakeLists.txt
# and puts "saves/" THERE (it created ~/saves once, because ~/.git exists).
mkdir -p "$dest/licenses"; : > "$dest/licenses/psxrecomp-LICENSE"
# NO_DISC=1: as a player receives it, with no disc path in game.toml.
if [ "${NO_DISC:-0}" = 1 ]; then sed -i '/^disc = /d' "$dest/game.toml"; fi
echo "$dest"
