#!/usr/bin/env bash
set -euo pipefail

echo "=== Pokémon Monsoon — Arch / CachyOS Toolchain Setup ==="
echo "This will install the ARM GBA compiler toolchain and mGBA emulator via pacman."
echo ""

sudo pacman -S --needed \
    base-devel \
    arm-none-eabi-binutils \
    arm-none-eabi-gcc \
    arm-none-eabi-newlib \
    git \
    libpng \
    python \
    mgba-qt

echo ""
echo "Core toolchain installed!"
if command -v paru >/dev/null 2>&1; then
    echo "Optional ROM-hacking GUI tools (run manually if desired):"
    echo "  paru -S porymap poryscript-bin"
elif command -v yay >/dev/null 2>&1; then
    echo "Optional ROM-hacking GUI tools (run manually if desired):"
    echo "  yay -S porymap poryscript-bin"
else
    echo "Optional ROM-hacking GUI tools: install 'porymap' and 'poryscript-bin' from the AUR or GitHub releases."
fi
