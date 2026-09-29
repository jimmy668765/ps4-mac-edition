#!/bin/bash
# SPDX-License-Identifier: GPL-2.0-or-later
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="$ROOT/.venv/bin:$PATH"
mkdir -p "$ROOT/evidence"
trap 's=$?; printf "%s\n" "$s" > "$ROOT/evidence/core-build.exit"' EXIT
# Git checkouts initialize their pinned submodules. Full source archives already
# contain dependencies and intentionally omit .git; never use an ancestor repo.
if [[ -e "$ROOT/vendor/core/.git" ]]; then
  git -C "$ROOT/vendor/core" submodule update --init --recursive --jobs 6
fi
python3 "$ROOT/tools/check_source_dependencies.py" "$ROOT/vendor/core"
python -m pip install 'cmake==3.31.10' ninja
cmake -S "$ROOT/vendor/core" -B "$ROOT/build/core" -G Ninja \
  -DCMAKE_OSX_ARCHITECTURES=x86_64 -DCMAKE_OSX_DEPLOYMENT_TARGET=26.0 \
  -DCMAKE_BUILD_TYPE=Release -DENABLE_SYSTEM_VULKAN=ON \
  -DENABLE_DISCORD_RPC=OFF -DENABLE_UPDATER=OFF \
  -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
cmake --build "$ROOT/build/core" --target shadps4 --parallel 6
