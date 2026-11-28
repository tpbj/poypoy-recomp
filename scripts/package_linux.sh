#!/usr/bin/env bash
# Build the Linux package of Poy Poy: ONE AppImage file.
#
#   scripts/package_linux.sh [options]                         PUBLIC variant
#   scripts/package_linux.sh --standalone-data FILE [options]  PRIVATE variant
#
#   PUBLIC  (no game data; the start screen says once where to put it)  -> <out>/public/
#       PoyPoy-linux-x86_64.AppImage
#     The public file name carries no version number, so that the download
#     link .../releases/latest/download/<name> stays valid for every release.
#   PRIVATE (a build that includes your own game data, for personal use only;
#            starts with no question)                                    -> <out>/private/
#       PoyPoy-<ver>-linux-x86_64-standalone.AppImage
#     The private file contains the publisher's copyrighted game data: never
#     commit, upload or publish it.
#
# The public AppImage is the framework's own release (scripts/package_release.sh:
# regenerates the game C from the disc named in game.toml, trains the compiler
# with a 600-frame headless boot, verifies the result). The private one is that
# same image unpacked, plus the data file, packed again with the same tool.
#
# Options
#   --source DIR           source tree (default: the tree this script is in)
#   --out DIR              output root (default: $POYPOY_DIST or <source>/dist)
#   --work DIR             build area (default: $POYPOY_PKG_WORK or <source>/../pkg-work);
#                          the compile happens in <work>/linux-build
#   --standalone-data FILE disc image to bundle (.chd, or .cue with its .bin beside it)
#   --version X            version in the file name (default: <source>/VERSION)
#   --jobs N               compile jobs (default 3)
#   --reuse-build          do not compile; reuse the AppImage of the previous run
#                          (must be the same source commit)
#   --allow-dirty          build although tracked files have uncommitted changes
set -euo pipefail

# Where bundled game data lives inside the image, below usr/share/<payload_dir>/.
# Must match bundled_dir in packaging/linux/AppRun.
BUNDLED_DATA_DIR="${POYPOY_BUNDLED_DATA_DIR:-gamedata}"
BUNDLED_DATA_NAME="${POYPOY_BUNDLED_DATA_NAME:-}"     # empty = poypoy.<ext of the given file>
BASENAME="PoyPoy"

SRC="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${POYPOY_DIST:-}"
WORK="${POYPOY_PKG_WORK:-}"
DATA=""; VERSION=""; JOBS=3; REUSE=0; ALLOW_DIRTY=0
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
    -h|--help) sed -n '2,30p' "$0"; exit 0;;
    *) echo "unknown option: $1" >&2; exit 2;;
  esac
done
[ -n "$OUT" ] || OUT="$SRC/dist"
[ -n "$WORK" ] || WORK="$(dirname "$SRC")/pkg-work"
if [ -f "$SRC/local-env.sh" ]; then . "$SRC/local-env.sh"; fi   # machine-specific PATH (untracked)
unset DISPLAY WAYLAND_DISPLAY          # nothing here may open a window
export XDG_CACHE_HOME="$WORK/cache"    # pinned AppImage tools are fetched once into here

die() { echo "package_linux: $*" >&2; exit 1; }
[ -f "$SRC/packaging/release.toml" ] || die "$SRC is not the game source tree"
grep -q "^bundled_dir=$BUNDLED_DATA_DIR\$" "$SRC/packaging/linux/AppRun" \
  || die "packaging/linux/AppRun does not say bundled_dir=$BUNDLED_DATA_DIR; keep the two in step"
SRC_VERSION="$(tr -d '[:space:]' < "$SRC/VERSION")"
[ -n "$VERSION" ] || VERSION="$SRC_VERSION"
COMMIT="$(git -C "$SRC" rev-parse HEAD)"
PAYLOAD_DIR="$(sed -n 's/^payload_dir *= *"\(.*\)"/\1/p' "$SRC/packaging/release.toml" | head -1)"
[ -n "$PAYLOAD_DIR" ] || die "no [linux] payload_dir in packaging/release.toml"
if [ -n "$DATA" ]; then
  [ -f "$DATA" ] || die "--standalone-data: no such file: $DATA"
  DATA="$(readlink -f "$DATA")"; VARIANT=private; SUFFIX="-standalone"
else
  VARIANT=public; SUFFIX=""
fi
B="$WORK/linux-build"
OUTDIR="$OUT/$VARIANT"
mkdir -p "$B" "$OUTDIR"

# ---------------------------------------------------------------- 1. build
STAMP="$B/built-commit.txt"
BASE="$B/base.AppImage"
if [ "$REUSE" = 1 ]; then
  [ -f "$STAMP" ] && [ -f "$BASE" ] || die "--reuse-build: nothing was built yet in $B"
  if [ "$(cat "$STAMP")" != "$COMMIT $SRC_VERSION" ]; then
    # POYPOY_REUSE_ANY=1: repackage an older build on purpose (packaging-only changes since).
    [ "${POYPOY_REUSE_ANY:-0}" = 1 ] || die "--reuse-build: $B holds '$(cat "$STAMP")', the source is '$COMMIT $SRC_VERSION'; run without --reuse-build"
    echo "warning: repackaging the build of '$(cat "$STAMP")', not of $COMMIT" >&2
  fi
else
  rm -rf "$B/fw-dist"; mkdir -p "$B/fw-dist"; rm -f "$STAMP"
  DIRTY=(); [ "$ALLOW_DIRTY" = 1 ] && DIRTY=(--allow-dirty)
  ( cd "$SRC" && nice -n 10 bash "$SRC/scripts/package_release.sh" --channel public --platform linux \
      --jobs "$JOBS" --out-dir "$B/fw-dist" --work-dir "$B/fw-work" "${DIRTY[@]}" ) 2>&1 \
    | tee "$B/build.log" | grep -E '^(==|VERIFIED|PACKAGED|PACKAGING|Build-stage|AppImage:|error|FAILED)' || true
  FW="$(ls "$B/fw-dist"/*.AppImage 2>/dev/null | head -1)"
  [ -n "$FW" ] || die "the framework packager produced no AppImage; see $B/build.log"
  cp -f "$FW" "$BASE"; chmod 0755 "$BASE"
  echo "$COMMIT $SRC_VERSION" > "$STAMP"
fi

# ---------------------------------------------------------------- 2. variant
if [ "$VARIANT" = public ]; then NAMEVER=""; else NAMEVER="-$VERSION"; fi
FINAL="$OUTDIR/$BASENAME$NAMEVER-linux-x86_64$SUFFIX.AppImage"
rm -f "$FINAL"
if [ "$VARIANT" = public ]; then
  cp -f "$BASE" "$FINAL"
else
  TOOL="$XDG_CACHE_HOME/recomp-appimage-tools/appimagetool-x86_64.AppImage"
  [ -x "$TOOL" ] || die "appimagetool not found at $TOOL (it is fetched by a normal build; run once without --reuse-build)"
  X="$B/private-extract"; rm -rf "$X"; mkdir -p "$X"
  ( cd "$X" && "$BASE" --appimage-extract >/dev/null )
  ROOT="$X/squashfs-root"
  DEST="$ROOT/usr/share/$PAYLOAD_DIR/$BUNDLED_DATA_DIR"
  [ -d "$ROOT/usr/share/$PAYLOAD_DIR" ] || die "unexpected AppImage layout (no usr/share/$PAYLOAD_DIR)"
  mkdir -p "$DEST"
  ext="${DATA##*.}"; name="${BUNDLED_DATA_NAME:-poypoy.$(printf %s "$ext" | tr A-Z a-z)}"
  cp "$DATA" "$DEST/$name"
  case "$DATA" in
    *.cue|*.CUE)
      grep -i '^[[:space:]]*FILE' "$DATA" | sed -E 's/^[[:space:]]*FILE[[:space:]]+"([^"]+)".*/\1/' | while IFS= read -r track; do
        [ -f "$(dirname "$DATA")/$track" ] || die "cue sheet names $track, not found beside it"
        cp "$(dirname "$DATA")/$track" "$DEST/$track"
      done;;
  esac
  chmod -R a+rX "$DEST"
  printf '%s\n' "PRIVATE COPY - do not share or upload." \
    "This AppImage contains Konami's game data; it is for the owner's personal use only." \
    > "$ROOT/usr/share/$PAYLOAD_DIR/PRIVATE-COPY.txt"
  export SOURCE_DATE_EPOCH=0
  find "$ROOT" -exec touch -h -d "@0" {} +
  # The data is already compressed (CHD) but squashfs handles that; same tool
  # and options as the framework's own packaging step.
  ARCH=x86_64 nice -n 10 "$TOOL" --appimage-extract-and-run \
    --mksquashfs-opt -processors --mksquashfs-opt "$JOBS" "$ROOT" "$FINAL" > "$B/appimagetool-private.log" 2>&1 \
    || { tail -20 "$B/appimagetool-private.log" >&2; die "appimagetool failed"; }
  rm -rf "$X"
  printf '%s\n' "The files in this folder contain Konami's copyrighted Poy Poy game data and are for the owner's own use only." \
    "They must never be put in the public repository or on any public download page; share only the files from the public folder." \
    > "$OUTDIR/README-PRIVATE.txt"
fi
chmod 0755 "$FINAL"
( cd "$OUTDIR" && sha256sum "$(basename "$FINAL")" > "$(basename "$FINAL").sha256" )
echo "variant: $VARIANT   source: $COMMIT   version: $VERSION"
ls -l "$FINAL"; cat "$FINAL.sha256"
