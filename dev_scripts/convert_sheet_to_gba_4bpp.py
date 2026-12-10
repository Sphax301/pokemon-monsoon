#!/usr/bin/env python3
"""
Converts assets_raw/tilesets/thai_starter_tileset_sheet.png into authentic GBA-spec
4bpp indexed 16-color PNGs (15-bit RGB555 hardware precision, index 0 transparent)
and JASC-PAL (.pal) files ready to import into Porymap / pokeemerald-expansion.
"""

from collections import deque
from pathlib import Path
from PIL import Image

REPO = Path(__file__).resolve().parents[1]
SRC_SHEET = REPO / "assets_raw" / "tilesets" / "thai_starter_tileset_sheet.png"
OUT_DIR = REPO / "assets_raw" / "tilesets" / "thai_starter_gba"
PAL_DIR = OUT_DIR / "palettes"
OUT_DIR.mkdir(parents=True, exist_ok=True)
PAL_DIR.mkdir(parents=True, exist_ok=True)

TRANSPARENT_KEY = (248, 0, 248)  # Standard GBA magenta transparency key (index 0)


def snap_rgb555(rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    return ((rgb[0] // 8) * 8, (rgb[1] // 8) * 8, (rgb[2] // 8) * 8)


def write_jasc_pal(path: Path, colors: list[tuple[int, int, int]]) -> None:
    assert len(colors) == 16
    lines = ["JASC-PAL", "0100", "16"] + [f"{r} {g} {b}" for r, g, b in colors]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def flood_remove_bg(crop: Image.Image, bg_rgb: tuple[int, int, int], tol: int = 42) -> Image.Image:
    """
    Flood-fills from all 4 borders to remove only exterior dark-teal background pixels,
    preserving interior dark-teal pixels (such as the Lab's emerald-teal roof tiles).
    """
    rgba = crop.convert("RGBA")
    w, h = rgba.size
    pix = rgba.load()
    visited = [[False] * w for _ in range(h)]
    q: deque[tuple[int, int]] = deque()

    def is_bg(x: int, y: int) -> bool:
        r, g, b, _ = pix[x, y]
        return abs(r - bg_rgb[0]) + abs(g - bg_rgb[1]) + abs(b - bg_rgb[2]) <= tol

    for x in range(w):
        for y in (0, h - 1):
            if is_bg(x, y) and not visited[y][x]:
                visited[y][x] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg(x, y) and not visited[y][x]:
                visited[y][x] = True
                q.append((x, y))

    while q:
        cx, cy = q.popleft()
        pix[cx, cy] = (0, 0, 0, 0)
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx] and is_bg(nx, ny):
                visited[ny][nx] = True
                q.append((nx, ny))

    return rgba


def resize_pixel_crisp(rgba: Image.Image, target_size: tuple[int, int], alpha_threshold: int = 110) -> Image.Image:
    """Downscale cleanly and harden alpha so sprites have crisp GBA edges."""
    resized = rgba.resize(target_size, Image.Resampling.BOX)
    pix = resized.load()
    w, h = resized.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = pix[x, y]
            if a < alpha_threshold:
                pix[x, y] = (0, 0, 0, 0)
            else:
                pix[x, y] = (r, g, b, 255)
    return resized


def quantize_to_gba_4bpp(rgba: Image.Image) -> tuple[Image.Image, list[tuple[int, int, int]]]:
    """
    Quantize an RGBA image to a 16-color indexed GBA 4bpp image:
    - Index 0 is TRANSPARENT_KEY (248, 0, 248)
    - Indices 1..15 are median-cut colors snapped to 15-bit GBA RGB555 precision.
    """
    w, h = rgba.size
    pix = rgba.load()

    # Collect opaque pixels into a compact strip for high-quality 15-color quantization
    opaque_pixels = [
        (pix[x, y][0], pix[x, y][1], pix[x, y][2])
        for y in range(h)
        for x in range(w)
        if pix[x, y][3] >= 128
    ]
    if not opaque_pixels:
        pal = [TRANSPARENT_KEY] + [(0, 0, 0)] * 15
        out = Image.new("P", (w, h), 0)
        flat = [v for c in pal for v in c] + [0] * (256 * 3 - 48)
        out.putpalette(flat)
        return out, pal

    sample = Image.new("RGB", (len(opaque_pixels), 1))
    sample.putdata(opaque_pixels)
    q_sample = sample.quantize(colors=15, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    raw_pal = q_sample.getpalette()[:45]

    colors: list[tuple[int, int, int]] = [TRANSPARENT_KEY]
    for i in range(15):
        r, g, b = raw_pal[i * 3 : i * 3 + 3]
        colors.append(snap_rgb555((r, g, b)))

    # Map every pixel to nearest color in indices 1..15 (or 0 if transparent)
    out = Image.new("P", (w, h), 0)
    flat = [v for c in colors for v in c] + [0] * (256 * 3 - 48)
    out.putpalette(flat)
    out_pix = out.load()

    cache: dict[tuple[int, int, int], int] = {}
    for y in range(h):
        for x in range(w):
            r, g, b, a = pix[x, y]
            if a < 128:
                out_pix[x, y] = 0
                continue
            key = (r, g, b)
            idx = cache.get(key)
            if idx is None:
                best_i = 1
                best_d = 10**9
                for ci in range(1, 16):
                    cr, cg, cb = colors[ci]
                    d = (r - cr) ** 2 + (g - cg) ** 2 + (b - cb) ** 2
                    if d < best_d:
                        best_d = d
                        best_i = ci
                idx = best_i
                cache[key] = idx
            out_pix[x, y] = idx

    return out, colors


def main() -> None:
    sheet = Image.open(SRC_SHEET).convert("RGB")
    bg_rgb = sheet.getpixel((5, 5))

    def extract(box: tuple[int, int, int, int], target: tuple[int, int], keep_bg: bool = False, alpha_threshold: int = 110) -> Image.Image:
        crop = sheet.crop(box)
        rgba = crop.convert("RGBA") if keep_bg else flood_remove_bg(crop, bg_rgb)
        return resize_pixel_crisp(rgba, target, alpha_threshold=alpha_threshold)

    # 1. Thai Residential Stilt House (80x64 -> 5x4 metatiles)
    house_rgba = extract((44, 36, 472, 388), (80, 64))
    house_4bpp, pal_house = quantize_to_gba_4bpp(house_rgba)
    house_4bpp.save(OUT_DIR / "thai_house_80x64_4bpp.png")
    write_jasc_pal(PAL_DIR / "01_thai_house.pal", pal_house)

    # 2. Thai Professor's Lab (96x80 -> 6x5 metatiles)
    lab_rgba = extract((548, 40, 980, 384), (96, 80))
    lab_4bpp, pal_lab = quantize_to_gba_4bpp(lab_rgba)
    lab_4bpp.save(OUT_DIR / "thai_lab_96x80_4bpp.png")
    write_jasc_pal(PAL_DIR / "02_thai_lab.pal", pal_lab)

    # 3. Thai Concrete Electricity Poles + Overhead Wires + Spirit House + Sign + Fence
    props_canvas = Image.new("RGBA", (128, 96), (0, 0, 0, 0))
    # Lower alpha threshold preserves crisp 1px overhead cables between the Thai concrete poles!
    poles_rgba = extract((24, 404, 332, 728), (64, 64), alpha_threshold=32)
    wire_a_rgba = extract((348, 436, 504, 496), (32, 16), alpha_threshold=28)
    wire_b_rgba = extract((352, 520, 504, 580), (32, 16), alpha_threshold=28)
    shrine_rgba = extract((40, 728, 112, 884), (16, 32))
    sign_rgba = extract((136, 788, 232, 880), (16, 16))
    fence_rgba = extract((20, 916, 320, 980), (64, 16))

    props_canvas.alpha_composite(poles_rgba, (0, 0))
    props_canvas.alpha_composite(wire_a_rgba, (64, 0))
    props_canvas.alpha_composite(wire_b_rgba, (96, 0))
    props_canvas.alpha_composite(shrine_rgba, (64, 16))
    props_canvas.alpha_composite(sign_rgba, (80, 32))
    props_canvas.alpha_composite(fence_rgba, (0, 64))

    props_4bpp, pal_props = quantize_to_gba_4bpp(props_canvas)
    props_4bpp.save(OUT_DIR / "thai_poles_props_128x96_4bpp.png")
    write_jasc_pal(PAL_DIR / "03_thai_poles_props.pal", pal_props)

    # 4. Terrain & Foliage Sheet (128x96 -> 18 seamless ground/water metatiles + Palm + Banana + Tree)
    terrain_canvas = Image.new("RGBA", (128, 96), (0, 0, 0, 0))
    # Inset by 3px inside each tile box so edges tile seamlessly with zero grid seams
    tile_cols = [(428, 500), (522, 594), (616, 688), (720, 792), (822, 894), (924, 996)]
    tile_rows = [(692, 764), (796, 868), (898, 970)]
    for ri, (y0, y1) in enumerate(tile_rows):
        for ci, (x0, x1) in enumerate(tile_cols):
            t_rgba = extract((x0, y0, x1, y1), (16, 16), keep_bg=True)
            terrain_canvas.alpha_composite(t_rgba, (ci * 16, ri * 16))

    # Foliage: Coconut palm (cleanly excluding adjacent planter), Banana cluster, Tropical Canopy Tree
    palm_rgba = extract((536, 416, 650, 620), (32, 48))
    banana_rgba = extract((684, 432, 840, 656), (48, 48))
    tree_rgba = extract((848, 444, 976, 620), (32, 48))
    pot_pink_rgba = extract((292, 784, 364, 884), (16, 16))
    pot_green_rgba = extract((236, 808, 296, 884), (16, 16))

    terrain_canvas.alpha_composite(pot_pink_rgba, (96, 0))
    terrain_canvas.alpha_composite(pot_green_rgba, (112, 0))
    terrain_canvas.alpha_composite(palm_rgba, (0, 48))
    terrain_canvas.alpha_composite(banana_rgba, (32, 48))
    terrain_canvas.alpha_composite(tree_rgba, (80, 48))

    terrain_4bpp, pal_terrain = quantize_to_gba_4bpp(terrain_canvas)
    terrain_4bpp.save(OUT_DIR / "thai_terrain_foliage_128x96_4bpp.png")
    write_jasc_pal(PAL_DIR / "00_terrain_foliage.pal", pal_terrain)

    # 5. Crisp 3x Contact Sheet Preview (showing exact GBA 4bpp hardware pixels!)
    preview = Image.new("RGBA", (280, 200), (19, 50, 52, 255))

    def paste_indexed(dst: Image.Image, indexed: Image.Image, pos: tuple[int, int]) -> None:
        rgba = indexed.convert("RGBA")
        px = rgba.load()
        for y in range(rgba.height):
            for x in range(rgba.width):
                if px[x, y][:3] == TRANSPARENT_KEY:
                    px[x, y] = (0, 0, 0, 0)
        dst.alpha_composite(rgba, pos)

    paste_indexed(preview, house_4bpp, (8, 8))
    paste_indexed(preview, lab_4bpp, (104, 4))
    paste_indexed(preview, props_4bpp, (8, 96))
    paste_indexed(preview, terrain_4bpp, (144, 96))

    preview.resize((preview.width * 3, preview.height * 3), Image.Resampling.NEAREST).save(
        OUT_DIR / "gba_4bpp_tileset_preview_3x.png"
    )
    print(f"Exported authentic GBA 4bpp tilesets and JASC palettes to: {OUT_DIR}")


if __name__ == "__main__":
    main()
