#!/usr/bin/env bash
set -euo pipefail

echo "=== Checking Pokémon Monsoon Build Environment ==="
MISSING=0

check_cmd() {
    local cmd="$1"
    local required="$2"
    if command -v "$cmd" >/dev/null 2>&1; then
        echo "  [OK]   $cmd ($(command -v "$cmd"))"
    else
        if [ "$required" = "yes" ]; then
            echo "  [MISS] $cmd (REQUIRED to compile ROM)"
            MISSING=1
        else
            echo "  [OPT]  $cmd (recommended for mapping/scripting/testing)"
        fi
    fi
}

check_cmd make yes
check_cmd gcc yes
check_cmd g++ yes
check_cmd arm-none-eabi-gcc yes
check_cmd python3 yes
check_cmd porymap no
check_cmd poryscript no
check_cmd mgba-qt no

if [ "$MISSING" -ne 0 ]; then
    echo ""
    echo "Missing required build tools. Run ./scripts/setup-arch.sh to install them."
    exit 1
fi

echo ""
echo "All required ROM build tools are installed!"
