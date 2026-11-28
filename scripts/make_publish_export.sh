#!/usr/bin/env bash
# Make the publish-ready copy of this repository: a fresh git repository that
# holds exactly the files tracked here, as ONE commit, with the two framework
# submodules recorded at the commits this tree uses.
#
#   scripts/make_publish_export.sh [DEST]
#
#   DEST   default: ../publish/poypoy-recomp (beside this repository)
#
# Why: the working repository's history is private (old commits carry local
# paths and working notes). The public repository starts from one clean
# commit. Run this again after any later change, then push DEST (see
# docs/RELEASING.md). Nothing is pushed or uploaded by this script.
#
# Not exported: the files named in PUBLISH_EXCLUDE (default: AGENTS.md and
# CLAUDE.md, the working repository's own agent instructions, which describe
# one machine's private setup). The public contributor guide is
# docs/CONTRIBUTING.md.
#
# Environment (defaults in brackets):
#   PUBLISH_NAME   [tpbj]                              author and committer name
#   PUBLISH_EMAIL  [tpbj@users.noreply.github.com]     author and committer e-mail
#   PUBLISH_MSG    [Poy Poy native port <VERSION>]     commit message
set -euo pipefail
SRC="$(cd "$(dirname "$0")/.." && pwd)"
DEST="${1:-$(dirname "$SRC")/publish/poypoy-recomp}"
NAME="${PUBLISH_NAME:-tpbj}"
EMAIL="${PUBLISH_EMAIL:-tpbj@users.noreply.github.com}"
VERSION="$(tr -d '[:space:]' < "$SRC/VERSION")"
MSG="${PUBLISH_MSG:-Poy Poy native port $VERSION}"
EXCLUDE="${PUBLISH_EXCLUDE-AGENTS.md CLAUDE.md}"

die() { echo "make_publish_export: $*" >&2; exit 1; }
cd "$SRC"
[ -z "$(git status --porcelain --untracked-files=no)" ] \
  || die "tracked files have uncommitted changes; commit first"
bash scripts/sync_release_config.sh --check >/dev/null \
  || die "packaging/release/game.toml is out of date (scripts/sync_release_config.sh)"

# The submodule commits recorded in HEAD, and proof that each is what the
# submodule's `poypoy` branch points at (that branch is what gets pushed).
SUBS="$(git ls-tree HEAD | awk '$2 == "commit" { print $4 "=" $3 }')"
for s in $SUBS; do
  path="${s%%=*}"; sha="${s##*=}"
  [ "$(git -C "$path" rev-parse HEAD)" = "$sha" ] || die "$path is not at the commit recorded in HEAD"
  [ "$(git -C "$path" rev-parse poypoy)" = "$sha" ] || die "$path: branch poypoy is not the recorded commit"
done

case "$DEST" in "$SRC"|"$SRC"/*) die "DEST must be outside the source tree";; esac
rm -rf "$DEST"; mkdir -p "$DEST"
git archive HEAD | tar -x -C "$DEST"
for f in $EXCLUDE; do rm -f "$DEST/$f"; done

cd "$DEST"
git init -q -b main
git config user.name "$NAME"
git config user.email "$EMAIL"
# -f: the saves under completion/ are tracked on purpose although *.mcd is ignored.
git add -A -f .
for s in $SUBS; do
  path="${s%%=*}"; sha="${s##*=}"
  rmdir "$path" 2>/dev/null || true
  git update-index --add --cacheinfo "160000,$sha,$path"
done
TZ=UTC GIT_AUTHOR_NAME="$NAME" GIT_AUTHOR_EMAIL="$EMAIL" \
  GIT_COMMITTER_NAME="$NAME" GIT_COMMITTER_EMAIL="$EMAIL" \
  git commit -q -m "$MSG"

# The export must list exactly what the source tracks, minus the exclusions.
keep() { awk -v ex=" $EXCLUDE " '{ if (index(ex, " " $4 " ") == 0) print }' | sort; }
if ! diff <(git -C "$SRC" ls-tree -r HEAD | keep) <(git ls-tree -r HEAD | keep) >/dev/null; then
  die "the export's tree differs from the source's HEAD tree"
fi
for f in $EXCLUDE; do [ ! -e "$f" ] || die "$f is in the export"; done
echo "export:  $DEST"
echo "commit:  $(git rev-parse HEAD)  ($(git log -1 --format='%an <%ae>, %s'))"
echo "files:   $(git ls-files | wc -l)   (not exported: ${EXCLUDE:-nothing})"
for s in $SUBS; do echo "gitlink: ${s%%=*} -> ${s##*=}"; done
