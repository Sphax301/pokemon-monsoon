# Pokémon Monsoon

A Generation 3 **Pokémon Emerald** ROM hack set in a **Southeast Asia–inspired region**, built on [`pokeemerald-expansion`](https://github.com/rh-hideout/pokeemerald-expansion) and featuring a curated regional Pokédex composed mostly of existing Pokémon across generations.

---

## Project Vision
- **Setting:** A lush Southeast Asian–inspired region spanning coastal fishing villages, terraced rice highlands, floating river markets, monsoon-swept rainforests, ancient mossy stone temples, coral archipelagos, and volcanic peaks.
- **Pokédex:** A carefully curated regional Pokédex primarily featuring existing Pokémon suited to tropical, coastal, riverine, volcanic, and storm-driven biomes (with optional regional variants/custom forms later).
- **Engine:** Built on `pokeemerald-expansion` (Gen 1–9 Pokémon/moves/abilities, Physical/Special split, Fairy type, modern QoL configuration headers, and full Porymap/Poryscript support).

---

## Repository Layout

```text
pokemon-monsoon/
├── monsoon_docs/                 # Game design bible, Regional Pokédex, world map & progression docs
│   ├── DESIGN_BIBLE.md           # Region theme, story, weather mechanics, & tone
│   ├── REGIONAL_DEX.md           # Curated Southeast Asia biome Pokédex planner
│   └── WORLD_MAP_PLAN.md         # Towns, routes, gyms, dungeons, and map ID tracker
├── assets_raw/                   # Uncompiled source art (.aseprite, concept PNGs, MIDIs)
├── scripts/                      # Arch/Linux setup, build, test, and Porymap helper scripts
├── include/config/               # Engine feature toggles (battle, overworld, pokemon, general)
├── data/maps/                    # Overworld & interior maps (edited with Porymap)
├── data/scripts/                 # Event & story scripts (Poryscript / ASM)
├── src/                          # C source code (engine, encounters, trainers, species data)
├── graphics/                     # GBA-formatted sprites, tilesets, UI, palettes
├── sound/                        # Music sequences, samples, and cries
└── .github/workflows/            # GitHub Actions CI build pipeline
```

---

## Quick Start (Linux / Arch / CachyOS)

### 1. Install Toolchain & ROM Hacking Tools
Run the included setup helper (prints/installs the required `pacman` & AUR packages):
```bash
./scripts/setup-arch.sh
```
Or install manually:
```bash
# Core GBA build toolchain
sudo pacman -S base-devel arm-none-eabi-binutils arm-none-eabi-gcc arm-none-eabi-newlib git libpng python

# Recommended map editor, scripting compiler, and emulator (AUR / pacman)
sudo pacman -S mgba-qt
yay -S porymap poryscript-bin   # or paru -S porymap poryscript-bin
```

### 2. Build the ROM
```bash
./scripts/build.sh
```
Outputs `pokemon_monsoon.gba` in the repository root (gitignored).

### 3. Build & Launch in mGBA
```bash
./scripts/run.sh
```

### 4. Connect to Your GitHub Repository
This repo keeps `upstream` pointed at `rh-hideout/pokeemerald-expansion` so you can pull engine fixes later. When you create your GitHub repo:
```bash
git remote add origin git@github.com:<your-username>/pokemon-monsoon.git
git push -u origin main
```

---

## Credits & Legal
- Built on **[`pokeemerald-expansion`](https://github.com/rh-hideout/pokeemerald-expansion)** by the **RH-Hideout** team and **[`pret/pokeemerald`](https://github.com/pret/pokeemerald)** by the **pret** decompilation community. See [CREDITS.md](CREDITS.md) for full engine credits.
- This repository contains **source code and original assets only** — compiled `.gba` ROMs are never committed or distributed.
