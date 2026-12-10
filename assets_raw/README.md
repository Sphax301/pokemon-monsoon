# Raw Assets Directory

Store uncompiled source art, concept references, and audio files here before exporting GBA-ready files into `graphics/` and `sound/`.

## Subfolders
- `tilesets/` — Aseprite/PNG source sheets for Southeast Asian tilesets (palms, stilt houses, rice terraces, temple stones)
- `sprites/` — Trainer, overworld NPC, and custom Pokémon/form sprites (`.aseprite` / `.png`)
- `maps_concepts/` — Hand-drawn region map sketches and town layout mockups
- `music/` — Original MIDI / DAW exports before `mid2agb` conversion

## GBA Asset Rules Reminder
- **Indexed 4bpp PNGs:** Max 16 colors per palette (index `0` is transparency).
- **Tiles:** Multiples of `8x8` pixels (metatiles are `16x16` pixels).
- **Overworld sprites:** Standard sizes `16x32`, `16x16`, `32x32`.
