#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="$ROOT/.venv/bin:$PATH"
mkdir -p "$ROOT/evidence"
trap 's=$?; printf "%s\n" "$s" > "$ROOT/evidence/core-build.exit"' EXIT
python -m pip install 'cmake==3.31.10' ninja
# Populate only pinned upstream source dependencies; no system packages.
git -C "$ROOT/vendor/core" submodule update --init --recursive --jobs 6
cmake -S "$ROOT/vendor/core" -B "$ROOT/build/core-candidate" -G Ninja \
  -DCMAKE_OSX_ARCHITECTURES=x86_64 -DCMAKE_OSX_DEPLOYMENT_TARGET=26.0 \
  -DCMAKE_BUILD_TYPE=Release -DENABLE_SYSTEM_VULKAN=ON \
  -DENABLE_DISCORD_RPC=OFF -DENABLE_UPDATER=OFF \
  -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
cmake --build "$ROOT/build/core-candidate" --target shadps4 --parallel 6
