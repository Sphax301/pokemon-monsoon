# Pokémon Monsoon — Region & Game Design Bible

> Working design document for **Pokémon Monsoon** (Gen 3 Emerald ROM Hack).

---

## 1. High-Level Concept
- **Title:** Pokémon Monsoon
- **Base Engine:** `pokeemerald-expansion` (Gen 3 GBA)
- **Region Name:** *(TBD — working ideas: **Surya**, **Nusara**, **Lantana**, **Malaya**, **Vayu**)*
- **Core Theme:** **Balance with the Seasonal Winds** — how coastal, riverine, and highland communities live alongside the intense beauty and power of the monsoon cycle.

---

## 2. Southeast Asia Cultural & Biome Pillars
Draw inspiration from across Southeast Asia (Thailand, Vietnam, Indonesia, Philippines, Malaysia, Cambodia, Myanmar, Laos, Singapore):

| Biome | Real-World Inspiration | Visual & Gameplay Identity |
| :--- | :--- | :--- |
| **Stilt-House Coastal Town** | Mekong Delta / Kampung Ayer / Palawan | Wooden boardwalks over turquoise water, fishing boats, starter town vibes |
| **Floating Market City** | Damnoen Saduak / Banjarmasin | Canals navigable by Surf, vibrant stalls, Berry & Herb traders |
| **Terraced Emerald Highlands** | Banaue / Sapa / Tegallalang | Multi-elevation rice terraces, misty waterfalls, Grass/Water/Flying trainers |
| **Ancient Mossy Temple Ruins** | Angkor Wat / Borobudur / Bagan | Overgrown banyan roots, stone puzzles, Psychic/Ghost/Grass lore |
| **Neon Harbor Metropolis** | Singapore / Bangkok / Kuala Lumpur | Sky-gardens blending tropical greenery with dense modern towers & ports |
| **Tropical Rainforest Canopy** | Borneo / Sumatra / Taman Negara | Dense tall grass, heavy rain weather, Bug/Poison/Grass/Dragon encounters |
| **Volcanic Ring & Caldera** | Mount Bromo / Mount Mayon / Krakatoa | Ashfall routes, hot springs, Fire/Rock/Ground endgame dungeons |
| **Coral Archipelago & Reefs** | Raja Ampat / Ha Long Bay / El Nido | Limestone karst islands, Dive trenches, maritime exploration |

---

## 3. Signature Mechanics & Engine Tweaks (`include/config/`)
- **Dynamic Monsoon Weather:** Regional weather cycles shifting between bright tropical sun, misty overcast, and heavy monsoon downpours (leveraging Emerald's existing weather system!).
- **Modern Gen 3 QoL (via `pokeemerald-expansion` configs):**
  - Physical/Special split & Fairy type enabled
  - Reusable TMs, modern Exp. Share toggle, faster text/battle pacing, optional Level Caps
  - Following Pokémon / modern Bag pockets (configure in `include/config/overworld.h` & `item.h`)
- **Starter Trio:** *(TBD — e.g., classic Grass/Fire/Water existing starters or a curated regional starter trio from Gen 1–9!)*

---

## 4. Story & Progression Outline *(Fill In)*
- **Starting Town:** Stilt-house harbor village on the southern coast.
- **Professor:** *(TBD — specializes in tropical meteorology & Pokémon ecology)*
- **Rival(s):** *(TBD)*
- **Antagonist Team:** *(TBD — e.g., an industrial syndicate attempting to control or weaponize the monsoon tides/winds)*
- **8 Gyms & League:** *(Map each Gym to a distinct Southeast Asian city/biome in `WORLD_MAP_PLAN.md`)*
