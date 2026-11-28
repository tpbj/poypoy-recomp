#!/usr/bin/env bash
# Walk every page a player can reach from the start screen, off-screen, and
# write for each one a screenshot and a text dump (the launcher script command
# `dump:`), then search the dumps for console / emulation vocabulary.
#
#   tools/test/startscreen/walk.sh OUT_DIR [BUILD_DIR]
#
# OUT_DIR gets <page>.png + <page>.txt and banned.txt (the search result).
# Needs a game-data file for the "data present" copies: POYPOY_CHD=/path/to.chd
# (a CHD made with chdman from the developer's own disc; never in git).
# Runs in private copies under $WALK_TMP (default: the test scratch folder).
set -euo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
cd "$(dirname "$0")/../../.."
ROOT="$PWD"
out="$(mkdir -p "$1" && cd "$1" && pwd)"; build="${2:-build-release}"
tmp="${WALK_TMP:-$POYPOY_SCRATCH/sa/walk}"
chd="${POYPOY_CHD:?set POYPOY_CHD to a CHD of the game data}"
ui="$ROOT/tools/test/startscreen/ui.sh"
mk() { # mk NAME [nodata]
  "$ROOT/tools/test/startscreen/mkcopy.sh" "$tmp/$1" "$build" >/dev/null
  sed -i '/^disc = /d' "$tmp/$1/game.toml"          # as a player receives it
  if [ "${2:-}" != nodata ]; then mkdir -p "$tmp/$1/gamedata"; ln -f "$chd" "$tmp/$1/gamedata/poypoy.chd" 2>/dev/null || cp "$chd" "$tmp/$1/gamedata/poypoy.chd"; fi
}
run() { # run COPY SCRIPT
  ( cd "$tmp" && NO_DISC=1 FAKE_HOME="$tmp/home" "$ui" "$tmp/$1" "$2" > "$out/log-$1.txt" 2>&1 ) || true
}
sd() { printf 'wait:3;shot:%s/%s.png;dump:%s/%s.txt;wait:2;' "$out" "$1" "$out" "$1"; }
rm -rf "$tmp"; mkdir -p "$tmp/home"
rm -f "$out"/*.txt "$out"/*.png

# ---- A. the pages (data present: no prompt) ---------------------------------
mk pages
s="wait:25;$(sd 01_start_screen)"
s+="view:controls;wait:8;$(sd 02_controls)scroll:420;$(sd 02_controls_b)scroll:900;$(sd 02_controls_c)scroll:0;wait:3;"
s+="click:108,183;wait:6;$(sd 02_controls_test)key:escape;wait:4;"
s+="view:options;wait:8;$(sd 03_settings)scroll:400;$(sd 03_settings_b)scroll:0;wait:3;"
s+="view:controls;wait:6;click:295,183;wait:8;$(sd 04_change_bindings)scroll:500;$(sd 04_change_bindings_b)scroll:1100;$(sd 04_change_bindings_c)scroll:1800;$(sd 04_change_bindings_d)"
# pages of the framework launcher: each request must land on the start screen
for v in dashboard settings mods netplay_mode credits assist_tools; do
  s+="view:home;wait:3;view:$v;wait:6;$(sd 05_blocked_$v)"
done
run pages "${s}quit"

# ---- B. the dialogs of the start screen, one run each ------------------------
dialog() { # dialog NAME CLICK_X,Y [MORE_SCRIPT]
  mk "dlg_$1"; run "dlg_$1" "wait:25;click:$2;wait:8;$(sd "06_$1")${3:-}quit"
}
dialog new_save 96,288
dialog import 232,288
dialog export 468,288
dialog rename 594,288
dialog delete 719,288
dialog skip_confirm 40,642
dialog open_saves_folder 132,564

# ---- C. first run without game data -----------------------------------------
mk nodata nodata
run nodata "wait:25;$(sd 07_data_missing)quit"
mk nodata_pick nodata
printf 'not game data\n' > "$tmp/home/holiday-photos.chd"
# "Choose the file..." is the third button of the prompt
run nodata_pick "wait:25;click:487,417;wait:10;$(sd 07_data_missing_choose_file)quit"

# ---- search ------------------------------------------------------------------
# No exemptions: only folder paths are removed before the search (the test folders have such words in their names).
banned='memory card|memcard|bios|disc|multitap|overlay|recomp|psx|ps1|playstation|emulat|save ?state|rewind|netplay|slus|\.mcd|dashboard|advanced|launcher|\bmods?\b|\biso\b|\brom\b|\bcue\b'
: > "$out/banned.txt"
for f in "$out"/[0-9]*.txt; do
  sed -E 's#/[^ ]*##g' "$f" | grep -n -i -E "$banned" | sed "s|^|$(basename "$f"): |" >> "$out/banned.txt" || true
done
echo "pages: $(ls "$out"/[0-9]*.png | wc -l) screenshots, $(ls "$out"/[0-9]*.txt | wc -l) text dumps"
echo "banned-word lines: $(wc -l < "$out/banned.txt")"
cat "$out/banned.txt"
