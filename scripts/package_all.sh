#!/usr/bin/env bash
# Build every package in one go (docs/BUILDING.md, "Packages"): the three
# public ones, and with --data FILE also the three private ones that include
# your own game data (for personal use only; never publish those).
#   scripts/package_all.sh --data FILE [--source DIR] [--out DIR] [--work DIR] [--jobs N]
# Without --data only the three public packages are built.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$(cd "$HERE/.." && pwd)"; OUT=""; WORK=""; DATA=""; JOBS=3
while [ $# -gt 0 ]; do
  case "$1" in
    --source) SRC="$(cd "$2" && pwd)"; shift 2;;
    --out) OUT="$2"; shift 2;;
    --work) WORK="$2"; shift 2;;
    --data|--standalone-data) DATA="$2"; shift 2;;
    --jobs) JOBS="$2"; shift 2;;
    *) echo "unknown option: $1" >&2; exit 2;;
  esac
done
COMMON=(--source "$SRC" --jobs "$JOBS")
[ -n "$OUT" ] && COMMON+=(--out "$OUT")
[ -n "$WORK" ] && COMMON+=(--work "$WORK")
S="$SRC/scripts"
echo "### Windows, public";  bash "$S/package_windows.sh" "${COMMON[@]}"
[ -n "$DATA" ] && { echo "### Windows, private"; bash "$S/package_windows.sh" "${COMMON[@]}" --reuse-build --standalone-data "$DATA"; }
echo "### Linux, public";    bash "$S/package_linux.sh" "${COMMON[@]}"
[ -n "$DATA" ] && { echo "### Linux, private"; bash "$S/package_linux.sh" "${COMMON[@]}" --reuse-build --standalone-data "$DATA"; }
echo "### done"
