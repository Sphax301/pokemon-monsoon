#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
"$ROOT_DIR/scripts/build.sh" "$@"

if command -v mgba-qt >/dev/null 2>&1; then
    exec mgba-qt "$ROOT_DIR/pokemon_monsoon.gba"
elif command -v mgba >/dev/null 2>&1; then
    exec mgba "$ROOT_DIR/pokemon_monsoon.gba"
else
    echo "ROM built at $ROOT_DIR/pokemon_monsoon.gba, but mGBA is not installed."
    echo "Install it with: sudo pacman -S mgba-qt"
    exit 1
fi
