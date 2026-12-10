# Contributing to Pokémon Monsoon

## Branching & Git Workflow
- **`main`**: Always builds cleanly (`make -j$(nproc)`). Protected via GitHub Actions CI.
- **`dev`**: Active integration branch for ongoing milestones.
- **Feature branches**: Create short-lived branches per area:
  - `map/<location-name>` (e.g. `map/floating-market-town`)
  - `dex/<scope>` (e.g. `dex/early-route-encounters`)
  - `story/<arc>` (e.g. `story/intro-monsoon-storm`)
  - `feat/<mechanic>` (e.g. `feat/dynamic-monsoon-weather`)

## Pull Upstream Engine Updates
The `upstream` remote points to `rh-hideout/pokeemerald-expansion`:
```bash
git fetch upstream
git checkout -b chore/sync-upstream
git merge upstream/master
```
Keep game-specific documentation inside `monsoon_docs/` and raw art inside `assets_raw/` to minimize merge conflicts with upstream.

## ROM Hacking Best Practices
1. **Never commit `.gba` files or emulator saves** (`.sav`, `.ss*`) — `.gitignore` already excludes them.
2. **Use Porymap** for map layouts, tileset metatiles, warps, and wild encounters (`data/maps/`).
3. **Prefer Poryscript (`.pory`)** for readable story/NPC scripts rather than hand-writing raw bytecode macros when possible.
4. **Keep palettes GBA-safe:** Indexed 16-color PNGs (color index 0 = transparency) for sprites and tilesets.
5. **Test locally** with `./scripts/build.sh` and mGBA before opening a Pull Request.
