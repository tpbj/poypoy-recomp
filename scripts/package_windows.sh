#!/usr/bin/env bash
# Build the Windows packages of Poy Poy ON LINUX (MinGW-w64 cross
# compiler + NSIS, both user-space installs; see docs/BUILDING.md).
#
#   scripts/package_windows.sh [options]                         PUBLIC variant
#   scripts/package_windows.sh --standalone-data FILE [options]  PRIVATE variant
#
# Each run writes ONE variant, two files plus .sha256 files:
#   PUBLIC  (no game data; the start screen says once where to put it)  -> <out>/public/
#       PoyPoy-windows-x64-setup.exe      installer, one file
#       PoyPoy-windows-x64-portable.zip   unzip anywhere and run
#     The public file names carry no version number, so that the download
#     links .../releases/latest/download/<name> stay valid for every release.
#   PRIVATE (a build that includes your own game data, for personal use only;
#            starts with no question)                           -> <out>/private/
#       PoyPoy-<ver>-windows-x64-standalone-setup.exe
#       PoyPoy-<ver>-windows-x64-standalone-portable.zip
#     The private files contain the publisher's copyrighted game data: never
#     commit, upload or publish them.
#
# Options
#   --source DIR           source tree to build (default: the tree this script is in)
#   --out DIR              output root (default: $POYPOY_DIST or <source>/dist)
#   --work DIR             tools + build area (default: $POYPOY_PKG_WORK or
#                          <source>/../pkg-work); the compile happens in
#                          <work>/win-build, never inside the source tree
#   --standalone-data FILE disc image to bundle (.chd, or .cue with its .bin
#                          beside it); selects the PRIVATE variant
#   --version X            version in file names / installer (default: <source>/VERSION)
#   --jobs N               compile jobs (default 3)
#   --reuse-build          do not compile; repackage the program built by the
#                          previous run (must be the same source commit)
#   --allow-dirty          build although tracked files have uncommitted changes
#                          (the package is then marked as not publishable)
#   --stub NAME            NSIS stub: x86-unicode (default) or amd64-unicode
#
# Tools (override with environment variables):
#   MINGW_HOME   default <work>/mingw       bin/x86_64-w64-mingw32-gcc ...
#   NSIS_HOME    default <work>/nsis/root/usr   bin/makensis, share/nsis
#   cmake, ninja, python3 (3.11+) on PATH; <source>/local-env.sh is sourced if present.
set -euo pipefail

# ---- the one place that says where bundled game data lives in the program
# folder. The game takes "<program folder>/gamedata/poypoy.chd" (any .chd/.cue
# in that folder) without asking: game.toml [runtime] game_data. Change here
# when that location changes.
BUNDLED_DATA_DIR="${POYPOY_BUNDLED_DATA_DIR:-gamedata}"
BUNDLED_DATA_NAME="${POYPOY_BUNDLED_DATA_NAME:-}"     # empty = poypoy.<ext of the given file>
TOP_FOLDER="PoyPoy"                        # folder inside the portable ZIP
BASENAME="PoyPoy"

SRC="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${POYPOY_DIST:-}"
WORK="${POYPOY_PKG_WORK:-}"
DATA=""; VERSION=""; JOBS=3; REUSE=0; ALLOW_DIRTY=0; STUB="x86-unicode"
while [ $# -gt 0 ]; do
  case "$1" in
    --source) SRC="$(cd "$2" && pwd)"; shift 2;;
    --out) OUT="$2"; shift 2;;
    --work) WORK="$2"; shift 2;;
    --standalone-data) DATA="$2"; shift 2;;
    --version) VERSION="$2"; shift 2;;
    --jobs) JOBS="$2"; shift 2;;
    --reuse-build) REUSE=1; shift;;
    --allow-dirty) ALLOW_DIRTY=1; shift;;
    --stub) STUB="$2"; shift 2;;
    -h|--help) sed -n '2,40p' "$0"; exit 0;;
    *) echo "unknown option: $1" >&2; exit 2;;
  esac
done
[ -n "$OUT" ] || OUT="$SRC/dist"
[ -n "$WORK" ] || WORK="$(dirname "$SRC")/pkg-work"
if [ -f "$SRC/local-env.sh" ]; then . "$SRC/local-env.sh"; fi   # machine-specific PATH (untracked)
MINGW_HOME="${MINGW_HOME:-$WORK/mingw}"
NSIS_HOME="${NSIS_HOME:-$WORK/nsis/root/usr}"
export MINGW_HOME
export PSXRECOMP_FRAMEWORK="$SRC/psxrecomp"
unset DISPLAY WAYLAND_DISPLAY          # nothing here may open a window

die() { echo "package_windows: $*" >&2; exit 1; }
[ -f "$SRC/packaging/release.toml" ] || die "$SRC is not the game source tree"
[ -x "$MINGW_HOME/bin/x86_64-w64-mingw32-gcc" ] || die "no MinGW-w64 compiler under $MINGW_HOME (docs/BUILDING.md, 'Tools')"
[ -x "$NSIS_HOME/bin/makensis" ] || die "no makensis under $NSIS_HOME (docs/BUILDING.md, 'Tools')"
for t in cmake ninja python3 unzip; do command -v "$t" >/dev/null || die "$t not on PATH"; done
SRC_VERSION="$(tr -d '[:space:]' < "$SRC/VERSION")"
[ -n "$VERSION" ] || VERSION="$SRC_VERSION"
[ "$VERSION" = "$SRC_VERSION" ] || echo "note: --version $VERSION differs from $SRC/VERSION ($SRC_VERSION); the exe's own version resource says $SRC_VERSION" >&2
COMMIT="$(git -C "$SRC" rev-parse HEAD)"

if [ -n "$DATA" ]; then
  [ -f "$DATA" ] || die "--standalone-data: no such file: $DATA"
  VARIANT=private; SUFFIX="-standalone"
else
  VARIANT=public; SUFFIX=""
fi
B="$WORK/win-build"                     # everything this script generates
OUTDIR="$OUT/$VARIANT"
mkdir -p "$B" "$OUTDIR"

# ---------------------------------------------------------------- 1. build
STAMP="$B/built-commit.txt"
if [ "$REUSE" = 1 ]; then
  [ -f "$STAMP" ] || die "--reuse-build: nothing was built yet in $B"
  if [ "$(cat "$STAMP")" != "$COMMIT $SRC_VERSION" ]; then
    # POYPOY_REUSE_ANY=1: repackage an older build on purpose (packaging-only changes since).
    [ "${POYPOY_REUSE_ANY:-0}" = 1 ] || die "--reuse-build: $B holds '$(cat "$STAMP")', the source is '$COMMIT $SRC_VERSION'; run without --reuse-build"
    echo "warning: repackaging the build of '$(cat "$STAMP")', not of $COMMIT" >&2
  fi
else
  # "Toolchain bin" for the framework packager: Linux wrappers under Windows
  # tool names. The configure call gets the cross toolchain file appended.
  WB="$B/winbin"; rm -rf "$WB"; mkdir -p "$WB"
  CMAKE_REAL="$(command -v cmake)"; NINJA_REAL="$(command -v ninja)"
  printf '#!/bin/sh\nfor a in "$@"; do\n  if [ "$a" = "-S" ]; then\n    exec "%s" "$@" "-DCMAKE_TOOLCHAIN_FILE=%s"\n  fi\ndone\nexec "%s" "$@"\n' \
    "$CMAKE_REAL" "$SRC/packaging/windows/toolchain-user-mingw.cmake" "$CMAKE_REAL" > "$WB/cmake.exe"
  printf '#!/bin/sh\nexec "%s" "$@"\n' "$NINJA_REAL" > "$WB/ninja.exe"
  printf '#!/bin/sh\nexec "%s/bin/x86_64-w64-mingw32-gcc" "$@"\n' "$MINGW_HOME" > "$WB/gcc.exe"
  printf '#!/bin/sh\nexec "%s/bin/x86_64-w64-mingw32-g++" "$@"\n' "$MINGW_HOME" > "$WB/g++.exe"
  printf '#!/bin/sh\nexec "%s/bin/x86_64-w64-mingw32-objdump" "$@"\n' "$MINGW_HOME" > "$WB/objdump.exe"
  chmod +x "$WB"/*.exe
  # The two recompiler tools in overlay_toolchain/ link the MinGW runtime
  # dynamically; the packager stages these three DLLs beside them.
  for dll in libgcc_s_seh-1.dll libstdc++-6.dll libwinpthread-1.dll; do
    f="$(find "$MINGW_HOME/root" -name "$dll" -path '*x86_64*' | grep -v win32 | head -1)"
    [ -n "$f" ] || f="$(find "$MINGW_HOME/root" -name "$dll" -path '*x86_64*' | head -1)"
    [ -n "$f" ] || die "$dll not found under $MINGW_HOME/root"
    cp "$f" "$WB/$dll"
    "$MINGW_HOME/bin/x86_64-w64-mingw32-strip" "$WB/$dll"   # 24 MB of debug info otherwise
  done
  # Release config for a cross build = packaging/release.toml plus three lines:
  # the Windows recompiler cannot run here (so the committed generated/ C is
  # used as is), profile training needs a native build, and CMake must use the
  # Linux Python for its build-time scripts.
  CFG="$B/release-wincross.toml"
  python3 - "$SRC/packaging/release.toml" "$CFG" <<'PY'
import sys
src, dst = sys.argv[1], sys.argv[2]
out, done = [], False
for line in open(src, encoding='utf-8'):
    out.append(line)
    if line.strip() == '[build]' and not done:
        out.append('regenerate = false\nselective_pgo = false\n'
                   'windows_cmake_args = ["-DPSX_PYTHON=%s"]\n' % sys.executable)
        done = True
if not done:
    sys.exit('no [build] table in ' + src)
open(dst, 'w', encoding='utf-8').write(''.join(out))
PY
  bash "$SRC/scripts/sync_release_config.sh" --check
  rm -rf "$B/fw-dist"; mkdir -p "$B/fw-dist"
  # Always configure the cross build in a fresh directory: re-configuring an
  # existing one fails ("The install of the chdr target requires changing an
  # RPATH ..."; observed on the second run, cause not investigated, probably
  # the cross toolchain file not surviving the re-configure). Downloads
  # (fw-work/dl-cache) are kept.
  rm -rf "$B/fw-work/windows" "$STAMP"
  DIRTY=(); [ "$ALLOW_DIRTY" = 1 ] && DIRTY=(--allow-dirty)
  ( cd "$SRC" && nice -n 10 python3 "$SRC/scripts/cross_package_windows.py" package \
      --root "$SRC" --config "$CFG" --channel public --platform windows \
      --toolchain-bin "$WB" --jobs "$JOBS" --out-dir "$B/fw-dist" --work-dir "$B/fw-work" \
      "${DIRTY[@]}" ) 2>&1 | tee "$B/build.log" | grep -E '^(==|\+ |VERIFIED|PACKAGED|PACKAGING|Verified|error|FAILED|.*[Ee]rror[: ])' || true
  FWZIP="$(ls "$B/fw-dist"/*windows-x64.zip 2>/dev/null | head -1)"
  [ -n "$FWZIP" ] || die "the framework packager produced no ZIP; see $B/build.log"
  rm -rf "$B/payload"; mkdir -p "$B/payload"
  unzip -q "$FWZIP" -d "$B/payload"
  [ -f "$B/payload/PoyPoy_Recompiled.exe" ] || die "unexpected ZIP layout in $FWZIP"
  echo "$COMMIT $SRC_VERSION" > "$STAMP"
fi

# ---------------------------------------------------------------- 2. stage
STAGE="$B/stage-$VARIANT"; rm -rf "$STAGE"; mkdir -p "$STAGE"
cp -a "$B/payload" "$STAGE/$TOP_FOLDER"
P="$STAGE/$TOP_FOLDER"
if [ "$VARIANT" = private ]; then
  mkdir -p "$P/$BUNDLED_DATA_DIR"
  ext="${DATA##*.}"; name="${BUNDLED_DATA_NAME:-poypoy.$(printf %s "$ext" | tr A-Z a-z)}"
  cp "$DATA" "$P/$BUNDLED_DATA_DIR/$name"
  case "$DATA" in
    *.cue|*.CUE)   # a cue sheet names its track files: bundle them too
      grep -i '^[[:space:]]*FILE' "$DATA" | sed -E 's/^[[:space:]]*FILE[[:space:]]+"([^"]+)".*/\1/' | while IFS= read -r track; do
        [ -f "$(dirname "$DATA")/$track" ] || die "cue sheet names $track, not found beside it"
        cp "$(dirname "$DATA")/$track" "$P/$BUNDLED_DATA_DIR/$track"
      done;;
  esac
  printf '%s\r\n' "PRIVATE COPY - do not share or upload." \
    "This folder contains Konami's game data (the $BUNDLED_DATA_DIR folder); it is for the owner's personal use only." \
    > "$P/PRIVATE-COPY.txt"
fi

# ---------------------------------------------------------------- 3. ZIP
if [ "$VARIANT" = public ]; then NAMEVER=""; else NAMEVER="-$VERSION"; fi
ZIP="$OUTDIR/$BASENAME$NAMEVER-windows-x64$SUFFIX-portable.zip"
rm -f "$ZIP"
python3 - "$STAGE" "$TOP_FOLDER" "$ZIP" <<'PY'
import os, sys, zipfile
stage, top, out = sys.argv[1:4]
STORED = ('.chd', '.bin', '.zip', '.png', '.pyd', '.xz')
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for root, dirs, files in os.walk(os.path.join(stage, top)):
        dirs.sort()
        for f in sorted(files):
            full = os.path.join(root, f)
            rel = os.path.relpath(full, stage).replace(os.sep, '/')
            big_done = f.lower().endswith(STORED) and os.path.getsize(full) > 8 << 20
            z.write(full, rel, zipfile.ZIP_STORED if big_done else zipfile.ZIP_DEFLATED)
PY

# ---------------------------------------------------------------- 4. installer
SETUP="$OUTDIR/$BASENAME$NAMEVER-windows-x64$SUFFIX-setup.exe"
rm -f "$SETUP"
python3 "$SRC/packaging/windows/gen_nsis_lists.py" "$P" "$B/uninstall-$VARIANT.nsh"
V4="$(printf '%s' "$SRC_VERSION" | sed -E 's/^([0-9]+)\.([0-9]+)\.([0-9]+).*/\1.\2.\3.0/')"
NSIS_DEFS=(-DAPP_VERSION="$VERSION" -DAPP_VERSION4="$V4" -DPAYLOAD="$P" -DOUTFILE="$SETUP"
           -DUNLIST="$B/uninstall-$VARIANT.nsh" -DICON="$SRC/assets/psxrecomp.ico" -DSTUB="$STUB")
[ "$VARIANT" = private ] && NSIS_DEFS+=(-DSTANDALONE)
NSISDIR="$NSIS_HOME/share/nsis" nice -n 10 "$NSIS_HOME/bin/makensis" -V2 -NOCD "${NSIS_DEFS[@]}" \
  "$SRC/packaging/windows/installer.nsi" > "$B/makensis-$VARIANT.log" 2>&1 \
  || { tail -20 "$B/makensis-$VARIANT.log" >&2; die "makensis failed"; }

# ---------------------------------------------------------------- 5. sums
( cd "$OUTDIR" && for f in "$(basename "$ZIP")" "$(basename "$SETUP")"; do sha256sum "$f" > "$f.sha256"; done )
if [ "$VARIANT" = private ]; then
  printf '%s\n' "The files in this folder contain Konami's copyrighted Poy Poy game data and are for the owner's own use only." \
    "They must never be put in the public repository or on any public download page; share only the files from the public folder." \
    > "$OUTDIR/README-PRIVATE.txt"
fi
echo "variant: $VARIANT   source: $COMMIT   version: $VERSION"
ls -l "$ZIP" "$SETUP"
cat "$ZIP.sha256" "$SETUP.sha256"
