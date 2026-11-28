#!/usr/bin/env bash
# Install what is needed to build the game on Debian 12 / Ubuntu 22.04 or
# newer: the compiler, CMake, Ninja, Python, and the development headers that
# SDL3 and the OpenGL renderer are built against. Needs the administrator
# password once (it calls sudo itself; do not run the whole script with sudo,
# and never run the build itself with sudo).
#
#   scripts/install-system-deps.sh
#
# Other distributions: install the equivalent packages by hand.
set -euo pipefail
sudo apt-get update
sudo apt-get install -y \
  git build-essential cmake ninja-build pkg-config python3 \
  libgl1-mesa-dev libegl1-mesa-dev libgles2-mesa-dev \
  libx11-dev libxext-dev libxrandr-dev libxcursor-dev libxfixes-dev libxi-dev \
  libxss-dev libxtst-dev libxkbcommon-dev \
  libwayland-dev libdecor-0-dev libdrm-dev libgbm-dev \
  libasound2-dev libpulse-dev libpipewire-0.3-dev \
  libdbus-1-dev libudev-dev libibus-1.0-dev
echo "Done. Next: ./scripts/build.sh"
