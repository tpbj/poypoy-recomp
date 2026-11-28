#!/usr/bin/env bash
# Build the packages from a path that does not contain your user name.
#
#   scripts/package_neutral.sh [options of package_all.sh except --source/--out/--work]
#   e.g. scripts/package_neutral.sh --data /path/to/poypoy.chd --jobs 3
#
# Why: one helper program inside the Linux package (the small C compiler in
# overlay_toolchain/) records the absolute path of the folder it was built in.
# Built under /home/<you>/..., the public AppImage would carry your user name.
#
# How: bubblewrap (the `bwrap` command, Debian package "bubblewrap") shows this
# repository's parent folder at /srv inside a private view of the file system
# and runs scripts/package_all.sh there. Nothing is copied; the rest of the
# file system is read-only inside that view and no window can open.
#
#   <parent>/<this repository>  ->  /srv/<this repository>   (source)
#   <parent>/pkg-work           ->  /srv/pkg-work            (tools, build area)
#   <parent>/dist               ->  /srv/dist                (packages)
#
# Build folders made earlier under the real path are removed first, because
# CMake refuses a cache made from another path and the helper compiler must be
# rebuilt to get the neutral path.
set -euo pipefail
SRC="$(cd "$(dirname "$0")/.." && pwd)"
PARENT="$(dirname "$SRC")"; NAME="$(basename "$SRC")"
MOUNT="${POYPOY_NEUTRAL_MOUNT:-/srv}"
command -v bwrap >/dev/null || { echo "package_neutral: bwrap not found (install bubblewrap)" >&2; exit 1; }
[ -d "$MOUNT" ] || { echo "package_neutral: $MOUNT does not exist" >&2; exit 1; }
# Only the mounted folder is writable in there: temporary files go to
# pkg-work/tmp or to a private in-memory /tmp (the installer compiler insists
# on /tmp), and a compiler cache in the home folder is switched off.
mkdir -p "$PARENT/pkg-work/tmp" "$PARENT/dist"
STAMP="$PARENT/pkg-work/neutral-path.txt"
if [ "$(cat "$STAMP" 2>/dev/null)" != "$MOUNT" ]; then
  rm -rf "$PARENT/pkg-work/linux-build/fw-work/linux" \
         "$PARENT/pkg-work/linux-build/fw-work/dl-cache/tcc_linux_build" \
         "$PARENT/pkg-work/linux-build/built-commit.txt" \
         "$PARENT/pkg-work/win-build/fw-work/windows" \
         "$PARENT/pkg-work/win-build/built-commit.txt"
  echo "$MOUNT" > "$STAMP"
fi
exec bwrap --ro-bind / / --dev /dev --proc /proc --tmpfs /tmp --bind "$PARENT" "$MOUNT" \
  --unsetenv DISPLAY --unsetenv WAYLAND_DISPLAY --die-with-parent \
  --setenv TMPDIR "$MOUNT/pkg-work/tmp" --setenv CCACHE_DISABLE 1 \
  --chdir "$MOUNT/$NAME" \
  bash "$MOUNT/$NAME/scripts/package_all.sh" --source "$MOUNT/$NAME" \
    --out "$MOUNT/dist" --work "$MOUNT/pkg-work" "$@"
