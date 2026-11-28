#!/usr/bin/env bash
# Check all packages in an output folder as far as this Linux machine can: structure,
# then real runs (Windows files under wine, AppImages natively), all headless and inside
# pkg-work. Prints PASS / FAIL / INFO lines; the screenshots it names must be LOOKED AT
# (a counter that advances is not a picture of a match).
#
#   verify_packages.sh [OUT_DIR=dist/ beside the repository] [SOURCE_TREE=this tree]
#
# Uses debug ports 4390-4396. Takes about 15 minutes.
# "PASS ... under wine" means exactly that. Nothing here is a test on Windows.
set -uo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$(readlink -f "${1:-$(dirname "$POYPOY_ROOT")/dist}")"
SRC="$(readlink -f "${2:-$HERE/../../..}")"
PW="$POYPOY_PKG_WORK"
OD="${MINGW_HOME:-$PW/mingw}/bin/x86_64-w64-mingw32-objdump"
V="$PW/wt/verify"; SHOTS="$V/shots"
rm -rf "$V"; mkdir -p "$SHOTS"
fail=0
ok()   { echo "PASS  $*"; }
bad()  { echo "FAIL  $*"; fail=1; }
info() { echo "INFO  $*"; }
one()  { ls $1 2>/dev/null | head -1; }

ZP="$(one "$OUT/public/*windows-x64-portable.zip")";  SP="$(one "$OUT/public/*windows-x64-setup.exe")"
ZS="$(one "$OUT/private/*standalone-portable.zip")";  SS="$(one "$OUT/private/*standalone-setup.exe")"
AP="$(one "$OUT/public/*linux-x86_64.AppImage")";     AS="$(one "$OUT/private/*standalone.AppImage")"

echo "== 1. files and checksums"
for f in "$ZP" "$SP" "$AP" "$ZS" "$SS" "$AS"; do
  [ -n "$f" ] && [ -f "$f" ] || { bad "missing artefact"; continue; }
  ( cd "$(dirname "$f")" && sha256sum -c --quiet "$(basename "$f").sha256" ) \
    && ok "$(basename "$f")  $(stat -c %s "$f") bytes  sha256 $(cut -c1-64 "$f.sha256")" || bad "checksum of $f"
done
[ -f "$OUT/private/README-PRIVATE.txt" ] && ok "private/README-PRIVATE.txt present" || bad "README-PRIVATE.txt missing"

echo "== 2. Windows program folder (public portable ZIP)"
mkdir -p "$V/public" "$V/private"
unzip -q "$ZP" -d "$V/public"; unzip -q "$ZS" -d "$V/private"
P="$(dirname "$(one "$V/public/*/PoyPoy_Recompiled.exe")")"; Q="$(dirname "$(one "$V/private/*/PoyPoy_Recompiled.exe")")"
EXE="$P/PoyPoy_Recompiled.exe"
file -b "$EXE" | grep -q "PE32+ executable (GUI) x86-64" && ok "exe is 64-bit, Windows GUI subsystem (no console window)" || bad "exe type: $(file -b "$EXE")"
SYS=" advapi32.dll bcrypt.dll comdlg32.dll d2d1.dll dbghelp.dll dwrite.dll gdi32.dll imm32.dll kernel32.dll msvcrt.dll ole32.dll oleaut32.dll opengl32.dll setupapi.dll shell32.dll user32.dll version.dll winmm.dll ws2_32.dll "
imps="$("$OD" -p "$EXE" | awk '/DLL Name/{print tolower($3)}' | sort -u | tr '\n' ' ')"
other=""; for d in $imps; do case "$SYS" in *" $d "*) ;; *) other="$other $d";; esac; done
[ -z "$other" ] && ok "exe imports only Windows system DLLs: $imps" || bad "exe imports DLLs outside the known system list:$other"
echo "$imps" | grep -q -E "libstdc|libgcc|libwinpthread|sdl" && bad "runtime DLL import (not static)" || ok "C++/GCC/pthread runtime and SDL3 are linked in (no libstdc++/libgcc/libwinpthread/SDL import)"
r="$(7z l "$EXE" 2>/dev/null)"
echo "$r" | grep -q "rsrc/version.txt" && ok "version resource: $(echo "$r" | grep -m1 '^ProductVersion:' | tr -d '\r')" || bad "no version resource"
echo "$r" | grep -q "rsrc/ICON/" && ok "application icon present" || bad "no icon resource"
[ -z "$(grep -rl -a -e "/home/$USER" -e "$(hostname)" "$P" 2>/dev/null | head -1)" ] && ok "no /home/$USER path and no host name anywhere in the folder" || bad "build-machine path or host name in: $(grep -rl -a -e "/home/$USER" -e "$(hostname)" "$P" | head -3 | tr '\n' ' ')"
grep -q '^disc[[:space:]]*=' "$P/game.toml" && bad "shipped game.toml names a disc path" || ok "shipped game.toml has no disc path"
data="$(find "$P" -iname '*.chd' -o -iname '*.cue' -o -iname '*.iso' -o -iname '*.img' -o \( -iname '*.bin' ! -name openbios.bin \) -o -iname '*.mcd' | head -3)"
[ -z "$data" ] && ok "public folder: no disc image, no save file" || bad "public folder contains: $data"
grep -q '"source_dirty": false' "$P/RELEASE_MANIFEST.json" && ok "manifest: clean source, commit $(sed -n 's/.*"source_commit": "\(.*\)",/\1/p' "$P/RELEASE_MANIFEST.json" | head -1)" || bad "manifest says source_dirty"
d="$(diff -rq "$P" "$Q" | sed "s|$V/||g" | tr '\n' ';')"
info "private folder differs from public by: $d"
[ -n "$(find "$Q" -iname '*.chd' -o -iname '*.cue' | head -1)" ] && ok "private folder has bundled data: $(find "$Q" \( -iname '*.chd' -o -iname '*.cue' -o -iname '*.bin' \) ! -name openbios.bin | sed "s|$Q/||" | tr '\n' ' ')" || bad "private folder has no data"

echo "== 3. installers (structure)"
for s in "$SP" "$SS"; do
  l="$(7z l "$s" 2>/dev/null)"
  file -b "$s" | grep -q "Nullsoft Installer" && ok "$(basename "$s"): NSIS, $(file -b "$s" | cut -d, -f1), $(echo "$l" | tail -1 | awk '{print $(NF-1), $NF}')" || bad "$(basename "$s") is not an NSIS installer"
  echo "$l" | grep -q "PoyPoy_Recompiled.exe" || bad "$(basename "$s"): game exe not listed"
done
# (listing kept in a variable: with pipefail, "7z | grep -q" fails when grep stops reading early)
lp="$(7z l "$SP" 2>/dev/null)"; ls_="$(7z l "$SS" 2>/dev/null)"
echo "$lp" | grep -i '\.chd' >/dev/null && bad "PUBLIC installer contains a .chd" || ok "public installer: no game data inside"
echo "$ls_" | grep -i 'gamedata/poypoy\.chd' >/dev/null && ok "private installer: game data inside (gamedata/poypoy.chd)" || bad "private installer has no gamedata/poypoy.chd"

echo "== 4. installers under wine (silent install / uninstall)"
"$HERE/wine_test_installer.sh" "$SP" "$PW/wt/prefix-verify-public"  | sed 's/^/   public   /'; [ "${PIPESTATUS[0]}" = 0 ] || fail=1
"$HERE/wine_test_installer.sh" "$SS" "$PW/wt/prefix-verify-private" | sed 's/^/   private  /'; [ "${PIPESTATUS[0]}" = 0 ] || fail=1

drive() {   # PORT TAG : wait for the debug port, play the known route, report
  local port="$1" tag="$2" i a b
  for i in $(seq 90); do ss -ltn | grep -q ":$port " && break; sleep 2; done
  ss -ltn | grep -q ":$port " || { bad "$tag: debug port $port never opened"; return; }
  ( cd "$SRC" && export PSX_DBG_PORT="$port" PP_SHOTS="$SHOTS"
    timeout 400 python3 "$HERE/../headless/to_match.py" "$port" "$SHOTS" "$tag" 2>&1 | sed 's/^/INFO  /'
    a="$(python3 tools/dbg.py frame | sed 's/.*"frame": \([0-9]*\).*/\1/')"; sleep 3
    b="$(python3 tools/dbg.py frame | sed 's/.*"frame": \([0-9]*\).*/\1/')"
    [ -n "$a" ] && [ -n "$b" ] && [ "$b" -gt "$a" ] && echo "PASS  $tag: running, guest frame $a -> $b in 3 s" || echo "FAIL  $tag: frame counter not advancing ($a -> $b)"
    python3 tools/dbg.py dispatch_stats | grep -q '"miss_total": 0,' && echo "PASS  $tag: dispatch misses 0 (all executed game code was precompiled)" || echo "FAIL  $tag: dispatch misses: $(python3 tools/dbg.py dispatch_stats)"
    echo "INFO  $tag: on-the-fly compiler: $(python3 tools/dbg.py autocompile_status | grep -o '"runs": [0-9]*, "fails": [0-9]*, "rescans": [0-9]*, "last_exit": [0-9-]*')"
  ) | tee "$V/$tag.result"
  grep -q '^FAIL' "$V/$tag.result" && fail=1
  [ -f "$SHOTS/$tag-4-match.png" ] && info "$tag: screenshots $SHOTS/$tag-*.png" || bad "$tag: no screenshots"
}

echo "== 5. Windows exe headless under wine (public folder + the $POYPOY_DISC image)"
"$HERE/wine_run_game.sh" "$P" 4390 500 & drive 4390 wine-public; "$HERE/wine_stop_game.sh" 4390 >/dev/null; wait
echo "== 6. Windows exe headless under wine (private folder, its own bundled data)"
"$HERE/wine_run_game.sh" "$Q" 4391 500 & drive 4391 wine-private; "$HERE/wine_stop_game.sh" 4391 >/dev/null; wait
grep -q "^disc argument: none" "$PW/wt/game-4391.log" && grep -a -q "psxrecomp: game data: .*gamedata.poypoy.chd" "$PW/wt/game-4391.log" \
  && ok "private run: no --disc argument, the game found $(grep -a -m1 -o 'game data: .*' "$PW/wt/game-4391.log" | tr -d '\r')" || bad "private run: $(head -1 "$PW/wt/game-4391.log"); $(grep -a -m1 'game data' "$PW/wt/game-4391.log")"

unmount_mine() { for m in $(mount | awk '/\.mount_PoyPoy/{print $3}'); do fusermount -u "$m" 2>/dev/null; done; }
echo "== 7. public AppImage headless (with the $POYPOY_DISC image)"
"$HERE/appimage_run.sh" "$AP" 4392 400 & drive 4392 appimage-public; "$HERE/appimage_stop.sh" 4392 >/dev/null; wait; unmount_mine
echo "== 8. private AppImage headless (NO disc argument: must find its own data)"
"$HERE/appimage_run.sh" "$AS" 4393 400 & drive 4393 appimage-private; "$HERE/appimage_stop.sh" 4393 >/dev/null; wait; unmount_mine
grep -a -q "psxrecomp: game data: $PW/wt/ai-4393/data/gamedata/poypoy.chd" "$PW/wt/appimage-4393.log" && ok "private AppImage: the game found its bundled data ($(grep -a -m1 -o 'game data: .*' "$PW/wt/appimage-4393.log"))" || bad "private AppImage: $(grep -a -m1 'game data' "$PW/wt/appimage-4393.log")"
grep -q '^disc[[:space:]]*=' "$PW/wt/ai-4393/data/game.toml" && bad "private AppImage wrote a disc path into game.toml" || ok "private AppImage: game.toml untouched (no path written)"

# ---- start screens, with their window but never on a real desktop --------------------------
BANNED='memory card|memcard|bios|disc|multitap|overlay|recomp|psx|ps1|playstation|emulat|save ?state|rewind|netplay|slus|\.mcd|dashboard|advanced|launcher|\bmods?\b|\biso\b|\brom\b|\bcue\b'
screen() {   # TAG DUMP WANT(present|missing) : judge one start-screen text dump
  local tag="$1" dump="$2" want="$3" n
  [ -s "$dump" ] || { bad "$tag: no text dump of the start screen ($dump)"; return; }
  if [ "$want" = present ]; then
    grep -q "Game data is missing" "$dump" && bad "$tag: asks for game data" || ok "$tag: no game-data prompt"
    grep -q "PLAY" "$dump" && grep -q "YOUR SAVES" "$dump" && ok "$tag: start screen with YOUR SAVES and PLAY" || bad "$tag: start screen text not as expected"
  else
    [ "$(grep -c "Game data is missing" "$dump")" = 1 ] && ok "$tag: shows the single 'Game data is missing' message" || bad "$tag: 'Game data is missing' appears $(grep -c "Game data is missing" "$dump") times"
  fi
  # folder paths are removed before the search (test folders have such words in their names)
  n="$(sed -E 's#[A-Za-z]:\\[^ ]*##g; s#/[^ ]*##g' "$dump" | grep -c -i -E "$BANNED")"
  [ "$n" = 0 ] && ok "$tag: 0 lines with console / emulation words" || bad "$tag: $n banned-word lines: $(sed -E 's#[A-Za-z]:\\[^ ]*##g; s#/[^ ]*##g' "$dump" | grep -i -E "$BANNED" | head -3 | tr '\n' '|')"
}
winpath() { printf 'Z:%s' "$(printf '%s' "$1" | sed 's|/|\\|g')"; }
echo "== 9. Windows start screens under wine, private virtual screen (Xvfb in a sandbox)"
# fresh copies, so each is a first run
rm -rf "$V/ui-public" "$V/ui-private"; cp -a "$P" "$V/ui-public"; cp -a "$Q" "$V/ui-private"
"$HERE/wine_xvfb_run.sh" "$V/ui-private" "wait:90;shot:$(winpath "$SHOTS/wine-private-start.png");dump:$(winpath "$V/wine-private-start.txt");wait:5;quit" 240 >/dev/null 2>&1
screen "wine private start screen" "$V/wine-private-start.txt" present
"$HERE/wine_xvfb_run.sh" "$V/ui-public" "wait:90;shot:$(winpath "$SHOTS/wine-public-start.png");dump:$(winpath "$V/wine-public-start.txt");wait:5;quit" 240 >/dev/null 2>&1
screen "wine public start screen" "$V/wine-public-start.txt" missing
grep -q 'fullscreen *= *1' "$V/ui-private/settings.toml" 2>/dev/null && ok "wine private: first run stored fullscreen as the default" || bad "wine private: settings.toml has no fullscreen = 1"
[ -f "$V/ui-private/saves/player/New save.sav" ] && ok "wine private: first save created as saves/player/New save.sav" || bad "wine private: no saves/player/New save.sav"

echo "== 9b. Windows private build under wine WITH its window (virtual screen): PLAY on the start screen, then a match"
# The start-screen script clicks PLAY (the button's centre in the 1280x774 window); the game then
# runs in its own OpenGL window (Mesa software) and is driven through the debug port.
( PSX_DEBUG_SERVER=1 PSX_INTERNAL_RESOLUTION=native "$HERE/wine_xvfb_run.sh" "$V/ui-private" "wait:60;click:1150,712;wait:30" 400 -- --debug-port 4396 >/dev/null 2>&1 & )
drive 4396 wine-window-private
grep -a -q "OpenGL context created" "$PW/wt/xvfb-run.log" && ok "wine window: $(grep -a -m1 -o 'OpenGL context created.*' "$PW/wt/xvfb-run.log" | tr -d '\r'); $(grep -a -m1 -o 'requested fullscreen=[0-9].*applied mode=[0-9]' "$PW/wt/xvfb-run.log")" || bad "wine window: no OpenGL context line in the log"
WINE_PREFIX_DIR="$PW/wt/prefix-xvfb" "$HERE/wine_stop_game.sh" 4396 >/dev/null 2>&1; sleep 2
# the stop script also ends the sandbox shell, which leaves its virtual screen behind: end that one too
for pid in $(pgrep -x Xvfb); do
  case "$(tr '\0' ' ' < /proc/$pid/cmdline 2>/dev/null)" in "$PW/xvfb/root/usr/bin/Xvfb :97 "*) kill "$pid" 2>/dev/null;; esac
done

echo "== 10. AppImage start screens, off-screen (SDL offscreen driver), pretend home"
LNG_SCRIPT="wait:60;shot:$SHOTS/appimage-private-start.png;dump:$V/appimage-private-start.txt;wait:5;quit" "$HERE/appimage_run.sh" "$AS" 4394 120 >/dev/null 2>&1; unmount_mine
screen "private AppImage start screen" "$V/appimage-private-start.txt" present
NO_DISC=1 LNG_SCRIPT="wait:60;shot:$SHOTS/appimage-public-start.png;dump:$V/appimage-public-start.txt;wait:5;quit" "$HERE/appimage_run.sh" "$AP" 4395 120 >/dev/null 2>&1; unmount_mine
screen "public AppImage start screen" "$V/appimage-public-start.txt" missing
# The message names the folder beside the AppImage file; the data directory's gamedata/ works too.
named="$(grep -o '^/[^ ]*gamedata$' "$V/appimage-public-start.txt" | head -1)"
[ "$named" = "$(dirname "$AP")/gamedata" ] && ok "public AppImage: the message names the folder beside the AppImage file ($named)" || bad "public AppImage: folder named in the message: ${named:-none}"
[ -e "$(dirname "$AP")/gamedata" ] && bad "the test left a gamedata folder beside the public AppImage" || ok "nothing was created beside the public AppImage"

echo "== result: $([ $fail = 0 ] && echo 'no FAIL line' || echo 'AT LEAST ONE FAIL')   (now look at $SHOTS/*.png)"
exit $fail
