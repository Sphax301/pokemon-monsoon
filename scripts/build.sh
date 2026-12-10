#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

"$ROOT_DIR/scripts/check-env.sh"

JOBS="$(nproc 2>/dev/null || echo 4)"
echo "Building Pokémon Monsoon with $JOBS parallel jobs..."
make -j"$JOBS" -O "$@"
echo ""
echo "Build complete: $ROOT_DIR/pokemon_monsoon.gba"
