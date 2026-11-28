#!/usr/bin/env bash
# packaging/release/game.toml is the configuration a package ships: game.toml
# without the developer-only `disc = ...` line and the comment above it
# (packaging/release.toml, player_game_toml). It must follow every change to
# game.toml.
#
#   scripts/sync_release_config.sh           rewrite packaging/release/game.toml
#   scripts/sync_release_config.sh --check   exit 1 if it is out of date or
#                                            contains a local path
set -euo pipefail
cd "$(dirname "$0")/.."
out=packaging/release/game.toml
want=$(grep -v -e '^disc[[:space:]]*=' -e "^# Developer's own game data" \
              -e '^# poypoy.bin beside it' -e '^# docs/BUILDING.md). Players never' game.toml)
if [ "${1:-}" = "--check" ]; then
  if [ ! -f "$out" ] || [ "$want" != "$(cat "$out")" ]; then
    echo "error: $out is out of date; run scripts/sync_release_config.sh and commit it" >&2
    exit 1
  fi
  if grep -nE '(/home/|/Users/|[A-Za-z]:\\\\|^disc[[:space:]]*=)' "$out" >&2; then
    echo "error: $out contains a local path or a disc line" >&2
    exit 1
  fi
  echo "$out is in step with game.toml"
  exit 0
fi
printf '%s\n' "$want" > "$out"
echo "wrote $out"
