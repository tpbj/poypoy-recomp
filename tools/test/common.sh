# Common settings for the test scripts in tools/test/. Sourced, never run.
#
# After sourcing, these are set and exported:
#   POYPOY_ROOT      the repository root
#   POYPOY_DISC      the developer's game data: a .cue (with its .bin) or .chd
#                    (default: <root>/disc/poypoy.cue)
#   POYPOY_SCRATCH   where tests put private copies, logs and screenshots
#                    (default: $TMPDIR/poypoy-test, or /tmp/poypoy-test)
#   POYPOY_PKG_WORK  the packaging tool set and build area
#                    (default: <root>/../pkg-work; see docs/BUILDING.md)
#
# A file local-env.sh in the repository root (untracked) is sourced first if
# it exists; put machine-specific PATH additions and POYPOY_DISC there.
POYPOY_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
if [ -f "$POYPOY_ROOT/local-env.sh" ]; then . "$POYPOY_ROOT/local-env.sh"; fi
: "${POYPOY_DISC:=$POYPOY_ROOT/disc/poypoy.cue}"
: "${POYPOY_SCRATCH:=${TMPDIR:-/tmp}/poypoy-test}"
: "${POYPOY_PKG_WORK:=$(dirname "$POYPOY_ROOT")/pkg-work}"
export POYPOY_ROOT POYPOY_DISC POYPOY_SCRATCH POYPOY_PKG_WORK
mkdir -p "$POYPOY_SCRATCH"
