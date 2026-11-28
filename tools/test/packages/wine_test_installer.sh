#!/usr/bin/env bash
# Test a Windows installer (setup.exe from scripts/package_windows.sh) under wine, silently,
# in a throw-away prefix. No window, nothing outside pkg-work (see pkg-work/wine/wine-env.sh
# for why that needs three guards).
#
#   wine_test_installer.sh SETUP.exe [PREFIX_DIR]
#
# Checks: silent install -> files, Start-menu + desktop shortcut, uninstall registry entry;
# default silent uninstall keeps saves/settings and removes everything else;
# uninstall with /DELETEUSERDATA removes the folder; the real home folder got nothing.
# Prints PASS/FAIL lines; exit code 1 if any FAIL.
set -uo pipefail
. "$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/common.sh"
SETUP="$(readlink -f "$1")"
REAL_HOME="$HOME"
PW="$POYPOY_PKG_WORK"
PREFIX="${2:-$PW/wt/prefix-installer-test}"
[ -f "$SETUP" ] || { echo "no such file: $1" >&2; exit 2; }
case "$PREFIX" in "$PW"/wt/*) ;; *) echo "prefix must be under $PW/wt" >&2; exit 2;; esac
rm -rf "$PREFIX"; mkdir -p "$PW/wt"; MARK="$PW/wt/.installer-test-marker"; touch "$MARK"; sleep 1
fail=0
ok()  { echo "PASS  $*"; }
bad() { echo "FAIL  $*"; fail=1; }
(
  . "$PW/wine/wine-env.sh" "$PREFIX" && wine_init_prefix || { echo "FAIL  wine prefix setup"; exit 1; }
  U="$WINEPREFIX/drive_c/users/$USER"
  I="$U/AppData/Local/Programs/Poy Poy"
  WI='C:\users\'"$USER"'\AppData\Local\Programs\Poy Poy'
  fail=0
  ok()  { echo "PASS  $*"; }
  bad() { echo "FAIL  $*"; fail=1; }
  install() { ( cd "$(dirname "$SETUP")" && timeout 900 "$WINE" "$(basename "$SETUP")" /S ); local rc=$?; "$WINESERVER_BIN" -w; return $rc; }
  uninstall() { ( cd "$I" && timeout 300 "$WINE" Uninstall.exe /S "$@" "_?=$WI" ); local rc=$?; "$WINESERVER_BIN" -w; return $rc; }

  install && ok "silent install exit 0 ($("$WINE" cmd /c ver 2>/dev/null | tr -d '\r' | grep -i windows))" || bad "silent install exit code"
  n=$(find "$I" -type f 2>/dev/null | wc -l)
  [ -f "$I/PoyPoy_Recompiled.exe" ] && [ -f "$I/Uninstall.exe" ] && [ -f "$I/licenses/psxrecomp-LICENSE" ] \
    && ok "installed per-user under AppData/Local/Programs: $n files, $(du -sm "$I" | cut -f1) MB" || bad "installed files missing"
  data=$(find "$I/gamedata" -type f 2>/dev/null | wc -l); echo "INFO  bundled game-data files in gamedata/: $data"
  [ -f "$U/AppData/Roaming/Microsoft/Windows/Start Menu/Programs/Poy Poy.lnk" ] && ok "Start-menu shortcut named \"Poy Poy\"" || bad "Start-menu shortcut"
  [ -f "$U/Desktop/Poy Poy.lnk" ] && ok "desktop shortcut named \"Poy Poy\" (inside the prefix)" || bad "desktop shortcut"
  grep -q 'Uninstall\\\\PoyPoyRecompiled\]' "$WINEPREFIX/user.reg" && ok "uninstall entry under HKCU: $(grep -A12 'Uninstall\\\\PoyPoyRecompiled\]' "$WINEPREFIX/user.reg" | grep DisplayVersion | tr -d '\r')" || bad "uninstall registry entry"
  grep -q 'PoyPoyRecompiled' "$WINEPREFIX/system.reg" && bad "something was written to HKLM" || ok "nothing under HKLM (no admin rights used)"
  [ -z "$(find "$WINEPREFIX/drive_c/Program Files" "$WINEPREFIX/drive_c/Program Files (x86)" -iname '*poy*' 2>/dev/null)" ] && ok "nothing under Program Files" || bad "files under Program Files"

  # what a player leaves behind after playing
  mkdir -p "$I/saves/player" "$I/saves/internal" "$I/cache/x"
  echo save > "$I/saves/player/My save.sav"; echo two > "$I/saves/internal/slot2.dat"; echo s > "$I/settings.toml"; echo m > "$I/mods/state.toml"
  echo c > "$I/cache/x/shard.bin"; echo r > "$I/psx_last_run_report.json"
  keep="$( [ "$data" -gt 0 ] || echo "./gamedata/poypoy.chd " )./mods/state.toml ./saves/internal/slot2.dat ./saves/player/My save.sav ./settings.toml "
  [ "$data" -gt 0 ] || { mkdir -p "$I/gamedata"; echo d > "$I/gamedata/poypoy.chd"; }   # public: the file the player supplied
  uninstall && ok "silent uninstall exit 0" || bad "silent uninstall exit code"
  left="$(cd "$I" 2>/dev/null && find . -type f | sort | tr '\n' ' ')"
  [ "$left" = "$keep" ] \
    && ok "default uninstall kept exactly: $left" || bad "after default uninstall the folder holds: ${left:-<nothing>}"
  [ -z "$(find "$U" -name 'Poy Poy*.lnk')" ] && ok "shortcuts removed" || bad "shortcut left behind"
  grep -q 'PoyPoyRecompiled' "$WINEPREFIX/user.reg" && bad "registry entry left behind" || ok "registry entries removed"

  install && [ "$(cat "$I/saves/player/My save.sav" 2>/dev/null)" = save ] && [ "$(cat "$I/settings.toml")" = s ] \
    && ok "reinstall over the old folder kept the save and settings" || bad "reinstall lost or changed player files"
  uninstall /DELETEUSERDATA
  left="$(cd "$I" 2>/dev/null && find . -type f | sort | tr '\n' ' ')"
  if [ "$data" -gt 0 ]; then
    [ ! -e "$I" ] && ok "uninstall /DELETEUSERDATA removed the whole folder" || bad "after /DELETEUSERDATA left: $left"
  else
    [ "$left" = "./gamedata/poypoy.chd " ] && ok "uninstall /DELETEUSERDATA removed everything except the game data file the player supplied" || bad "after /DELETEUSERDATA left: ${left:-<nothing>}"
  fi
  exit $fail
) || fail=1
stray="$(find "$REAL_HOME/Desktop" "$REAL_HOME/.local/share/applications" "$REAL_HOME/.config/menus" "$REAL_HOME/.local/share/icons" \
  "$REAL_HOME/.local/share/desktop-directories" -newer "$MARK" \( -iname '*wine*' -o -iname '*poy*' \) 2>/dev/null)"
[ -z "$stray" ] && ok "real home folder untouched (Desktop, menus, icons)" || bad "files appeared in the real home: $stray"
[ "$HOME" = "$REAL_HOME" ] || bad "HOME leaked"
exit $fail
