#!/usr/bin/env python3
"""
Builds the authentic GBA secondary tileset `data/tilesets/secondary/monsoon_starter/`
(tiles.png, 16 JASC palettes, metatiles.bin, metatile_attributes.bin) AND the
20x20 `data/layouts/LittlerootTown/` map.bin & border.bin from our Thai starter
town 4bpp assets, plus renders a pixel-accurate GBA verification PNG.
"""

from __future__ import annotations

import shutil
import struct
from pathlib import Path
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
ASSETS = REPO / "assets_raw" / "tilesets" / "thai_starter_gba"
TS_OUT = REPO / "data" / "tilesets" / "secondary" / "monsoon_starter"
PAL_OUT = TS_OUT / "palettes"
LAYOUT_OUT = REPO / "data" / "layouts" / "LittlerootTown"

TS_OUT.mkdir(parents=True, exist_ok=True)
PAL_OUT.mkdir(parents=True, exist_ok=True)

NUM_TILES_IN_PRIMARY = 512
NUM_METATILES_IN_PRIMARY = 512
MAX_SECONDARY_TILES = 512

# Metatile layer types (Emerald)
LAYER_NORMAL = 0   # Bottom on BG2 (under player), Top on BG1 (OVER player!)
LAYER_COVERED = 1  # Bottom on BG3 (under player), Top on BG2 (under player)

# Metatile behaviors (include/constants/metatile_behaviors.h)
MB_NORMAL = 0x00
MB_POND_WATER = 0x10
MB_NON_ANIMATED_DOOR = 0x60

# Palette slots in Secondary Tileset (Emerald loads secondary palettes 6..12)
PAL_TERRAIN = 6
PAL_HOUSE = 7
PAL_LAB = 8
PAL_PROPS = 9


def load_jasc_pal(path: Path) -> list[tuple[int, int, int]]:
    lines = [ln.strip() for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert lines[0] == "JASC-PAL"
    count = int(lines[2])
    colors = []
    for ln in lines[3 : 3 + count]:
        r, g, b = map(int, ln.split())
        colors.append((r, g, b))
    return colors


class SecondaryTilePacker:
    """Packs unique 8x8 4bpp tiles with exact + H/V flip deduplication into <= 512 GBA tiles."""

    def __init__(self) -> None:
        self.tiles: list[bytes] = []
        self.lookup: dict[bytes, tuple[int, int, int]] = {}  # key -> (local_tile_id, hflip, vflip)
        # Always reserve tile 0 as empty transparent tile
        empty = bytes(64)
        self._register_new(empty)

    @staticmethod
    def flip_h(tile: bytes) -> bytes:
        out = bytearray(64)
        for y in range(8):
            row = tile[y * 8 : y * 8 + 8]
            out[y * 8 : y * 8 + 8] = row[::-1]
        return bytes(out)

    @staticmethod
    def flip_v(tile: bytes) -> bytes:
        out = bytearray(64)
        for y in range(8):
            out[(7 - y) * 8 : (7 - y) * 8 + 8] = tile[y * 8 : y * 8 + 8]
        return bytes(out)

    def _register_new(self, tile: bytes) -> int:
        tid = len(self.tiles)
        self.tiles.append(tile)
        fh = self.flip_h(tile)
        fv = self.flip_v(tile)
        fhv = self.flip_h(fv)
        self.lookup.setdefault(tile, (tid, 0, 0))
        self.lookup.setdefault(fh, (tid, 1, 0))
        self.lookup.setdefault(fv, (tid, 0, 1))
        self.lookup.setdefault(fhv, (tid, 1, 1))
        return tid

    def add_tile(self, tile: bytes, pal_slot: int) -> int:
        """Returns packed 16-bit GBA BG tilemap entry."""
        if tile in self.lookup:
            local_id, hf, vf = self.lookup[tile]
        else:
            if len(self.tiles) < MAX_SECONDARY_TILES:
                local_id = self._register_new(tile)
                hf = vf = 0
            else:
                # Near-duplicate fallback if we ever hit the 512-tile hardware ceiling
                local_id, hf, vf = self._find_closest(tile)
        tile_id = NUM_TILES_IN_PRIMARY + local_id
        return (tile_id & 0x3FF) | (hf << 10) | (vf << 11) | ((pal_slot & 0xF) << 12)

    def _find_closest(self, tile: bytes) -> tuple[int, int, int]:
        best_score = 10**9
        best_res = (0, 0, 0)
        for idx, cand in enumerate(self.tiles):
            diff = sum(1 for a, b in zip(tile, cand) if a != b)
            if diff < best_score:
                best_score = diff
                best_res = (idx, 0, 0)
                if diff == 0:
                    break
        return best_res

    def save_tiles_png(self, path: Path) -> int:
        num_tiles = len(self.tiles)
        rows = (num_tiles + 15) // 16
        img = Image.new("P", (128, rows * 8), 0)
        # Standard 16-shade grayscale palette (Emerald tiles.png convention; indices 0..15 carry 4bpp data)
        gray_pal = []
        for i in range(16):
            v = 255 - i * 17
            gray_pal.extend([v, v, v])
        gray_pal.extend([0] * (256 * 3 - len(gray_pal)))
        img.putpalette(gray_pal)

        pix = img.load()
        for tid, tdata in enumerate(self.tiles):
            tx = (tid % 16) * 8
            ty = (tid // 16) * 8
            for y in range(8):
                for x in range(8):
                    pix[tx + x, ty + y] = tdata[y * 8 + x]

        img.save(path)
        return num_tiles


def extract_8x8(img: Image.Image, x0: int, y0: int) -> bytes:
    pix = img.load()
    buf = bytearray(64)
    for y in range(8):
        for x in range(8):
            if 0 <= x0 + x < img.width and 0 <= y0 + y < img.height:
                buf[y * 8 + x] = pix[x0 + x, y0 + y] & 0x0F
    return bytes(buf)


def extract_16x16_quad(packer: SecondaryTilePacker, img: Image.Image, mx: int, my: int, pal_slot: int) -> tuple[int, int, int, int]:
    """Extracts TL, TR, BL, BR 8x8 tilemap entries for the 16x16 block at pixel (mx*16, my*16)."""
    x0, y0 = mx * 16, my * 16
    return (
        packer.add_tile(extract_8x8(img, x0, y0), pal_slot),
        packer.add_tile(extract_8x8(img, x0 + 8, y0), pal_slot),
        packer.add_tile(extract_8x8(img, x0, y0 + 8), pal_slot),
        packer.add_tile(extract_8x8(img, x0 + 8, y0 + 8), pal_slot),
    )


class MetatileBuilder:
    def __init__(self, packer: SecondaryTilePacker) -> None:
        self.packer = packer
        self.metatiles: list[tuple[int, int, int, int, int, int, int, int]] = []
        self.attrs: list[int] = []
        self.empty_entry = NUM_TILES_IN_PRIMARY  # local tile 0 (transparent), pal 0

    def add(
        self,
        bottom: tuple[int, int, int, int],
        top: tuple[int, int, int, int] | None = None,
        layer: int = LAYER_COVERED,
        behavior: int = MB_NORMAL,
    ) -> int:
        if top is None:
            e = self.empty_entry
            top = (e, e, e, e)
        mid = NUM_METATILES_IN_PRIMARY + len(self.metatiles)
        self.metatiles.append((*bottom, *top))
        self.attrs.append((behavior & 0xFF) | ((layer & 0xF) << 12))
        return mid

    def save(self, mt_path: Path, attr_path: Path) -> None:
        mt_bytes = bytearray()
        for entry in self.metatiles:
            mt_bytes.extend(struct.pack("<8H", *entry))
        mt_path.write_bytes(mt_bytes)

        attr_bytes = struct.pack(f"<{len(self.attrs)}H", *self.attrs)
        attr_path.write_bytes(attr_bytes)


def pack_block(metatile_id: int, impassable: bool = False, elevation: int = 3) -> int:
    coll = 1 if impassable else 0
    return (metatile_id & 0x3FF) | (coll << 10) | ((elevation & 0xF) << 12)


def render_verification_png(
    tiles_png: Path,
    pals: dict[int, list[tuple[int, int, int]]],
    metatiles: list[tuple[int, int, int, int, int, int, int, int]],
    attrs: list[int],
    grid: list[list[int]],
    out_path: Path,
) -> None:
    """Renders the exact 20x20 map directly from the binary GBA tileset & map.bin data!"""
    tiles_im = Image.open(tiles_png)
    tpix = tiles_im.load()
    canvas = Image.new("RGB", (20 * 16, 20 * 16), (0, 0, 0))
    cpix = canvas.load()

    def draw_tile_8x8(entry: int, dx: int, dy: int, skip_zero: bool) -> None:
        tid = (entry & 0x3FF) - NUM_TILES_IN_PRIMARY
        if tid < 0:
            return
        hf = (entry >> 10) & 1
        vf = (entry >> 11) & 1
        pal_id = (entry >> 12) & 0xF
        pal = pals.get(pal_id, pals[PAL_TERRAIN])
        tx = (tid % 16) * 8
        ty = (tid // 16) * 8
        for y in range(8):
            sy = (7 - y) if vf else y
            for x in range(8):
                sx = (7 - x) if hf else x
                idx = tpix[tx + sx, ty + sy]
                if skip_zero and idx == 0:
                    continue
                cpix[dx + x, dy + y] = pal[idx]

    for my in range(20):
        for mx in range(20):
            mid = (grid[my][mx] & 0x3FF) - NUM_METATILES_IN_PRIMARY
            if mid < 0 or mid >= len(metatiles):
                continue
            mt = metatiles[mid]
            # Bottom layer (4 tiles)
            draw_tile_8x8(mt[0], mx * 16, my * 16, skip_zero=False)
            draw_tile_8x8(mt[1], mx * 16 + 8, my * 16, skip_zero=False)
            draw_tile_8x8(mt[2], mx * 16, my * 16 + 8, skip_zero=False)
            draw_tile_8x8(mt[3], mx * 16 + 8, my * 16 + 8, skip_zero=False)
            # Top layer (4 tiles, transparent index 0)
            draw_tile_8x8(mt[4], mx * 16, my * 16, skip_zero=True)
            draw_tile_8x8(mt[5], mx * 16 + 8, my * 16, skip_zero=True)
            draw_tile_8x8(mt[6], mx * 16, my * 16 + 8, skip_zero=True)
            draw_tile_8x8(mt[7], mx * 16 + 8, my * 16 + 8, skip_zero=True)

    canvas.resize((canvas.width * 3, canvas.height * 3), Image.Resampling.NEAREST).save(out_path)


def main() -> None:
    # 1. Load source 4bpp assets & copy palettes into secondary slots 6..9
    terrain_im = Image.open(ASSETS / "thai_terrain_foliage_128x96_4bpp.png")
    house_im = Image.open(ASSETS / "thai_house_80x64_4bpp.png")
    lab_im = Image.open(ASSETS / "thai_lab_96x80_4bpp.png")
    props_im = Image.open(ASSETS / "thai_poles_props_128x96_4bpp.png")

    # Copy base petalburg palettes as safe defaults for unused slots 0..5, 10..15
    petal_pals = REPO / "data" / "tilesets" / "secondary" / "petalburg" / "palettes"
    for i in range(16):
        shutil.copyfile(petal_pals / f"{i:02d}.pal", PAL_OUT / f"{i:02d}.pal")

    # Overwrite secondary slots 6..9 with our Thai palettes!
    shutil.copyfile(ASSETS / "palettes" / "00_terrain_foliage.pal", PAL_OUT / "06.pal")
    shutil.copyfile(ASSETS / "palettes" / "01_thai_house.pal", PAL_OUT / "07.pal")
    shutil.copyfile(ASSETS / "palettes" / "02_thai_lab.pal", PAL_OUT / "08.pal")
    shutil.copyfile(ASSETS / "palettes" / "03_thai_poles_props.pal", PAL_OUT / "09.pal")

    pals_rgb = {
        PAL_TERRAIN: load_jasc_pal(PAL_OUT / "06.pal"),
        PAL_HOUSE: load_jasc_pal(PAL_OUT / "07.pal"),
        PAL_LAB: load_jasc_pal(PAL_OUT / "08.pal"),
        PAL_PROPS: load_jasc_pal(PAL_OUT / "09.pal"),
    }

    packer = SecondaryTilePacker()
    mb = MetatileBuilder(packer)

    # -----------------------------------------------------------------------
    # 2. Extract reusable ground quads from thai_terrain_foliage_128x96_4bpp.png
    # Row 0: (0,0) sand-TL, (1,0) sand-plain, (2,0) sand-top, (3,0) sand-right-curve, (4,0) grass-flowers, (5,0) wooden-bridge
    # Row 1: (0,1) grass-bot-edge, (1,1) sand-bot-T, (2,1) sand-bot-edge, (3,1) grass-plain, (4,1) pond-TL, (5,1) pond-TR
    # Row 2: (0,2) canal-left-lotus, (1,2) canal-mid-grass, (2,2) canal-mid-plain, (3,2) canal-right-lotus, (4,2) pond-BL, (5,2) pond-BR
    # -----------------------------------------------------------------------
    q_sand = extract_16x16_quad(packer, terrain_im, 1, 0, PAL_TERRAIN)
    q_sand_top = extract_16x16_quad(packer, terrain_im, 2, 0, PAL_TERRAIN)
    q_sand_bot = extract_16x16_quad(packer, terrain_im, 2, 1, PAL_TERRAIN)
    q_grass = extract_16x16_quad(packer, terrain_im, 3, 1, PAL_TERRAIN)
    q_grass_flw = extract_16x16_quad(packer, terrain_im, 4, 0, PAL_TERRAIN)
    q_bridge = extract_16x16_quad(packer, terrain_im, 5, 0, PAL_TERRAIN)
    q_canal_l = extract_16x16_quad(packer, terrain_im, 0, 2, PAL_TERRAIN)
    q_canal_m1 = extract_16x16_quad(packer, terrain_im, 1, 2, PAL_TERRAIN)
    q_canal_m2 = extract_16x16_quad(packer, terrain_im, 2, 2, PAL_TERRAIN)
    q_canal_r = extract_16x16_quad(packer, terrain_im, 3, 2, PAL_TERRAIN)

    # Pure open canal water (bottom half of canal tiles repeated cleanly for row 19)
    q_water_deep = (
        packer.add_tile(extract_8x8(terrain_im, 16, 40), PAL_TERRAIN),
        packer.add_tile(extract_8x8(terrain_im, 24, 40), PAL_TERRAIN),
        packer.add_tile(extract_8x8(terrain_im, 32, 40), PAL_TERRAIN),
        packer.add_tile(extract_8x8(terrain_im, 40, 40), PAL_TERRAIN),
    )

    # Base ground metatiles
    MT_GRASS = mb.add(q_grass, layer=LAYER_COVERED)
    MT_GRASS_FLW = mb.add(q_grass_flw, layer=LAYER_COVERED)
    MT_SAND = mb.add(q_sand, layer=LAYER_COVERED)
    MT_SAND_TOP = mb.add(q_sand_top, layer=LAYER_COVERED)
    MT_SAND_BOT = mb.add(q_sand_bot, layer=LAYER_COVERED)
    MT_BRIDGE = mb.add(q_bridge, layer=LAYER_COVERED)
    MT_CANAL_L = mb.add(q_canal_l, layer=LAYER_COVERED, behavior=MB_POND_WATER)
    MT_CANAL_M1 = mb.add(q_canal_m1, layer=LAYER_COVERED, behavior=MB_POND_WATER)
    MT_CANAL_M2 = mb.add(q_canal_m2, layer=LAYER_COVERED, behavior=MB_POND_WATER)
    MT_CANAL_R = mb.add(q_canal_r, layer=LAYER_COVERED, behavior=MB_POND_WATER)
    MT_WATER_DEEP = mb.add(q_water_deep, layer=LAYER_COVERED, behavior=MB_POND_WATER)

    # Potted plants & props on grass
    q_pot_pink = extract_16x16_quad(packer, terrain_im, 6, 0, PAL_TERRAIN)
    q_pot_green = extract_16x16_quad(packer, terrain_im, 7, 0, PAL_TERRAIN)
    MT_POT_PINK = mb.add(q_grass, q_pot_pink, layer=LAYER_COVERED)
    MT_POT_GREEN = mb.add(q_grass, q_pot_green, layer=LAYER_COVERED)

    # Signpost, bamboo fence, Spirit House (San Phra Phum)
    q_sign = extract_16x16_quad(packer, props_im, 5, 2, PAL_PROPS)
    q_fence_l = extract_16x16_quad(packer, props_im, 0, 4, PAL_PROPS)
    q_fence_m = extract_16x16_quad(packer, props_im, 1, 4, PAL_PROPS)
    q_fence_r = extract_16x16_quad(packer, props_im, 3, 4, PAL_PROPS)
    q_shrine_top = extract_16x16_quad(packer, props_im, 4, 1, PAL_PROPS)
    q_shrine_bot = extract_16x16_quad(packer, props_im, 4, 2, PAL_PROPS)

    MT_SIGN_GRASS = mb.add(q_grass, q_sign, layer=LAYER_COVERED)
    MT_SIGN_SAND = mb.add(q_sand, q_sign, layer=LAYER_COVERED)
    MT_FENCE_L = mb.add(q_grass, q_fence_l, layer=LAYER_COVERED)
    MT_FENCE_M = mb.add(q_grass, q_fence_m, layer=LAYER_COVERED)
    MT_FENCE_R = mb.add(q_grass, q_fence_r, layer=LAYER_COVERED)
    MT_SHRINE_TOP = mb.add(q_grass, q_shrine_top, layer=LAYER_NORMAL)
    MT_SHRINE_BOT = mb.add(q_grass, q_shrine_bot, layer=LAYER_COVERED)

    # Coconut Palm (2x3 metatiles at cols 0..1, rows 3..5 of terrain_im)
    MT_PALM: list[list[int]] = []
    for r in range(3):
        row_ids = []
        for c in range(2):
            q = extract_16x16_quad(packer, terrain_im, c, 3 + r, PAL_TERRAIN)
            row_ids.append(mb.add(q_grass, q, layer=LAYER_NORMAL if r == 0 else LAYER_COVERED))
        MT_PALM.append(row_ids)

    # Tropical Canopy Border Tree (2x3 metatiles at cols 5..6, rows 3..5 of terrain_im)
    MT_TREE: list[list[int]] = []
    for r in range(3):
        row_ids = []
        for c in range(2):
            q = extract_16x16_quad(packer, terrain_im, 5 + c, 3 + r, PAL_TERRAIN)
            row_ids.append(mb.add(q_grass, q, layer=LAYER_NORMAL if r == 0 else LAYER_COVERED))
        MT_TREE.append(row_ids)

    # Thai Residential Stilt House (5x4 metatiles)
    # Bottom row sits over sand path; upper 3 rows over grass. Door at (col=2, row=3) has MB_NON_ANIMATED_DOOR!
    MT_HOUSE: list[list[int]] = []
    for r in range(4):
        row_ids = []
        for c in range(5):
            q = extract_16x16_quad(packer, house_im, c, r, PAL_HOUSE)
            bg = q_sand if r == 3 else q_grass
            beh = MB_NON_ANIMATED_DOOR if (r == 3 and c == 2) else MB_NORMAL
            lyr = LAYER_NORMAL if r == 0 else LAYER_COVERED
            row_ids.append(mb.add(bg, q, layer=lyr, behavior=beh))
        MT_HOUSE.append(row_ids)

    # Thai Professor's Emerald-Teal Lab (6x5 metatiles)
    # Doors at (col=2, row=4) and (col=3, row=4) -> col 3 maps directly to Birch's Lab warp (7, 16)!
    MT_LAB: list[list[int]] = []
    for r in range(5):
        row_ids = []
        for c in range(6):
            q = extract_16x16_quad(packer, lab_im, c, r, PAL_LAB)
            bg = q_sand if r == 4 else q_grass
            beh = MB_NON_ANIMATED_DOOR if (r == 4 and c in (2, 3)) else MB_NORMAL
            lyr = LAYER_NORMAL if r == 0 else LAYER_COVERED
            row_ids.append(mb.add(bg, q, layer=lyr, behavior=beh))
        MT_LAB.append(row_ids)

    # Thai Concrete Electricity Poles (left pole at col 0, rows 0..3; right pole with transformer at col 3, rows 0..3)
    # Overhead cables between poles at cols 1..2, row 0..1!
    # Built on LAYER_NORMAL so player walks UNDERNEATH overhead cross-arms and sagging black power cables!
    MT_POLE_L_GRASS = [
        mb.add(q_grass, extract_16x16_quad(packer, props_im, 0, r, PAL_PROPS), layer=LAYER_NORMAL if r < 3 else LAYER_COVERED)
        for r in range(4)
    ]
    MT_POLE_L_SAND = [
        mb.add(q_sand, extract_16x16_quad(packer, props_im, 0, r, PAL_PROPS), layer=LAYER_NORMAL if r < 3 else LAYER_COVERED)
        for r in range(4)
    ]
    MT_POLE_R_GRASS = [
        mb.add(q_grass, extract_16x16_quad(packer, props_im, 3, r, PAL_PROPS), layer=LAYER_NORMAL if r < 3 else LAYER_COVERED)
        for r in range(4)
    ]
    MT_POLE_R_SAND = [
        mb.add(q_sand, extract_16x16_quad(packer, props_im, 3, r, PAL_PROPS), layer=LAYER_NORMAL if r < 3 else LAYER_COVERED)
        for r in range(4)
    ]

    # Overhead sagging Thai telecom & power cables on BG Top Layer (PASSABLE!)
    q_wire_top_l = extract_16x16_quad(packer, props_im, 1, 0, PAL_PROPS)
    q_wire_top_r = extract_16x16_quad(packer, props_im, 2, 0, PAL_PROPS)
    q_wire_mid_l = extract_16x16_quad(packer, props_im, 1, 1, PAL_PROPS)
    q_wire_mid_r = extract_16x16_quad(packer, props_im, 2, 1, PAL_PROPS)

    MT_WIRE_SAND_TL = mb.add(q_sand, q_wire_top_l, layer=LAYER_NORMAL)
    MT_WIRE_SAND_TR = mb.add(q_sand, q_wire_top_r, layer=LAYER_NORMAL)
    MT_WIRE_SAND_BL = mb.add(q_sand, q_wire_mid_l, layer=LAYER_NORMAL)
    MT_WIRE_SAND_BR = mb.add(q_sand, q_wire_mid_r, layer=LAYER_NORMAL)
    MT_WIRE_GRASS_TL = mb.add(q_grass, q_wire_top_l, layer=LAYER_NORMAL)
    MT_WIRE_GRASS_TR = mb.add(q_grass, q_wire_top_r, layer=LAYER_NORMAL)

    # Save tiles.png, metatiles.bin, metatile_attributes.bin
    num_tiles = packer.save_tiles_png(TS_OUT / "tiles.png")
    mb.save(TS_OUT / "metatiles.bin", TS_OUT / "metatile_attributes.bin")
    print(f"Packed {num_tiles} unique 8x8 tiles (limit {MAX_SECONDARY_TILES}) and {len(mb.metatiles)} metatiles.")

    # -----------------------------------------------------------------------
    # 3. Assemble 20x20 LittlerootTown Layout (matching ALL warps, signs & cutscenes!)
    # Warps: Brendan's House (5,8), May's House (14,8), Birch's Lab (7,16)
    # Signs: Town Sign (15,13), Lab Sign (6,17), Brendan Sign (7,8), May Sign (12,8)
    # North exit to Route 101: cols 10..11, rows 0..1
    # -----------------------------------------------------------------------
    grid = [[pack_block(MT_GRASS, False, 3) for _ in range(20)] for _ in range(20)]

    def set_cell(x: int, y: int, mt_id: int, solid: bool = False, elev: int = 3) -> None:
        if 0 <= x < 20 and 0 <= y < 20:
            grid[y][x] = pack_block(mt_id, solid, elev)

    # Scattered tropical wildflowers on grass
    for fx, fy in [(2, 4), (8, 4), (17, 4), (3, 11), (13, 12), (16, 15), (2, 16), (12, 16), (17, 16)]:
        set_cell(fx, fy, MT_GRASS_FLW, False)

    # North Route 101 sandy footpath (cols 10..11, rows 0..17)
    for y in range(0, 18):
        set_cell(10, y, MT_SAND, False)
        set_cell(11, y, MT_SAND, False)

    # Main horizontal town lane (rows 9..10, cols 2..17) — clear for Truck Intro & Mom cutscene!
    for x in range(2, 18):
        set_cell(x, 9, MT_SAND, False)
        set_cell(x, 10, MT_SAND, False)

    # Secondary path in front of Lab & Town Sign (row 17, cols 6..15)
    for x in range(6, 16):
        set_cell(x, 17, MT_SAND, False)
    for y in range(11, 17):
        set_cell(14, y, MT_SAND, False)

    # Southern Lotus Canal (rows 18..19) — continuous seamless bank on row 18, deep lotus water on row 19 + Wooden Dock at cols 10..11!
    for x in range(20):
        c_mt = MT_CANAL_M1 if x % 2 == 0 else MT_CANAL_M2
        set_cell(x, 18, c_mt, True, elev=1)
        set_cell(x, 19, MT_WATER_DEEP, True, elev=1)
    for x in (10, 11):
        set_cell(x, 18, MT_BRIDGE, False, elev=3)
        set_cell(x, 19, MT_BRIDGE, True, elev=3)  # Southern dock edge

    # Border Tropical Canopy Trees & Coconut Palms around North, West, and East edges
    def place_tree(x: int, y: int, palm: bool = False) -> None:
        arr = MT_PALM if palm else MT_TREE
        for r in range(3):
            for c in range(2):
                # Top canopy row (r==0) is passable/overhead; lower trunk rows are solid
                set_cell(x + c, y + r, arr[r][c], solid=(r >= 1))

    # North border leaving cols 10..11 open for Route 101!
    for tx, palm in [(0, False), (2, True), (4, False), (6, False), (8, True), (12, True), (14, False), (16, False), (18, False)]:
        place_tree(tx, 0, palm=palm)

    # West & East borders
    for ty, palm in [(3, False), (6, True), (11, False), (14, True)]:
        place_tree(0, ty, palm=palm)
        place_tree(18, ty, palm=palm)

    # Place Player's Thai Stilt House (cols 3..7, rows 5..8 -> Door at (5, 8)!)
    for r in range(4):
        for c in range(5):
            is_door = (r == 3 and c == 2)
            set_cell(3 + c, 5 + r, MT_HOUSE[r][c], solid=(not is_door))

    # Place Rival's Thai Stilt House (cols 12..16, rows 5..8 -> Door at (14, 8)!)
    for r in range(4):
        for c in range(5):
            is_door = (r == 3 and c == 2)
            set_cell(12 + c, 5 + r, MT_HOUSE[r][c], solid=(not is_door))

    # Place Professor's Thai Emerald-Teal Lab (cols 4..9, rows 12..16 -> Door at (7, 16)!)
    for r in range(5):
        for c in range(6):
            is_door = (r == 4 and c in (2, 3))
            set_cell(4 + c, 12 + r, MT_LAB[r][c], solid=(not is_door))

    # Place Golden Thai Spirit House (San Phra Phum) beside the Lab at (12, 13..14)
    set_cell(12, 13, MT_SHRINE_TOP, solid=False)
    set_cell(12, 14, MT_SHRINE_BOT, solid=True)

    # Place Potted Bougainvillea & Bamboo Fences
    set_cell(2, 14, MT_POT_PINK, solid=True)
    set_cell(3, 14, MT_POT_GREEN, solid=True)
    set_cell(2, 17, MT_FENCE_L, solid=True)
    set_cell(3, 17, MT_FENCE_M, solid=True)
    set_cell(4, 17, MT_FENCE_R, solid=True)
    set_cell(16, 17, MT_FENCE_L, solid=True)
    set_cell(17, 17, MT_FENCE_R, solid=True)

    # Place Wooden Town Sign at (15, 13) & Lab Sign at (6, 17)
    set_cell(15, 13, MT_SIGN_GRASS, solid=True)
    set_cell(6, 17, MT_SIGN_SAND, solid=True)

    # Place Iconic Thai PEA Concrete Electricity Poles + Overhead Sagging Black Wires!
    # Placed at rows 9..12 so BOTH Thai houses (rows 5..8) are 100% unobstructed and the
    # sagging overhead black cables span cleanly over the sandy road (rows 9..10)!
    def place_pole(x: int, top_y: int, with_transformer: bool, on_sand_rows: set[int]) -> None:
        arr_grass = MT_POLE_R_GRASS if with_transformer else MT_POLE_L_GRASS
        arr_sand = MT_POLE_R_SAND if with_transformer else MT_POLE_L_SAND
        for r in range(4):
            y = top_y + r
            mt = arr_sand[r] if y in on_sand_rows else arr_grass[r]
            # Only the concrete footing (r==3) is solid; upper cross-arms & cables draw OVER the player!
            set_cell(x, y, mt, solid=(r == 3))

    place_pole(8, 8, with_transformer=False, on_sand_rows={9, 10})
    place_pole(13, 9, with_transformer=True, on_sand_rows={9, 10})
    place_pole(16, 11, with_transformer=True, on_sand_rows=set())

    # Sagging black Thai power & telecom wire spans crossing RIGHT OVER the sandy main road (cols 9..12, rows 9..10)!
    # All wire tiles are PASSABLE on LAYER_NORMAL so the player walks underneath them!
    set_cell(9, 9, MT_WIRE_SAND_TL, solid=False)
    set_cell(10, 9, MT_WIRE_SAND_TR, solid=False)
    set_cell(11, 9, MT_WIRE_SAND_TL, solid=False)
    set_cell(12, 9, MT_WIRE_SAND_TR, solid=False)
    set_cell(9, 10, MT_WIRE_SAND_BL, solid=False)
    set_cell(10, 10, MT_WIRE_SAND_BR, solid=False)
    set_cell(11, 10, MT_WIRE_SAND_BL, solid=False)
    set_cell(12, 10, MT_WIRE_SAND_BR, solid=False)

    # Save map.bin (20x20 u16) and border.bin (2x2 repeating tropical tree border)
    flat_grid = [grid[y][x] for y in range(20) for x in range(20)]
    (LAYOUT_OUT / "map.bin").write_bytes(struct.pack(f"<{len(flat_grid)}H", *flat_grid))

    border_blocks = [
        pack_block(MT_TREE[1][0], True, 0),
        pack_block(MT_TREE[1][1], True, 0),
        pack_block(MT_TREE[2][0], True, 0),
        pack_block(MT_TREE[2][1], True, 0),
    ]
    (LAYOUT_OUT / "border.bin").write_bytes(struct.pack("<4H", *border_blocks))

    # Render exact binary-verified GBA map PNG!
    verify_png = REPO / "assets_raw" / "maps_concepts" / "littleroot_ingame_gba_render.png"
    render_verification_png(TS_OUT / "tiles.png", pals_rgb, mb.metatiles, mb.attrs, grid, verify_png)
    print(f"Wrote map.bin, border.bin, and GBA binary verification preview: {verify_png}")


if __name__ == "__main__":
    main()
