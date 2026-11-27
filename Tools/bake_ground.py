"""Bake a map's ground from the tile table stored inside its .hfl.

Where the ground layout lives (client source, `HeightField.cpp`):

    CoHeightField::ReadFile
        DWORD version
        ReadHFieldDesc        - HFIELD_DESC + the Y-factor list
        ReadTextureTable      - DWORD count + count * TEXTURE_TABLE
                                TEXTURE_TABLE = WORD wIndex + char szTextureName[128]
        ReadTileTable         - DWORD tileNumX, DWORD tileNumZ,
                                WORD[tileNumX * tileNumZ] tile indices
        ReadAlphaMapHeader    ...

So the .hfl is not just heights: it carries the ground texture set and, per 200 cm cell, which
tile that cell uses. `CTileObject::GetTile` reads the table as
`worldTileTable[(tilePosX + x) + (tilePosZ + z) * pitch]`, i.e. row-major with the map's own
pitch. The entry is a WORD: the low 14 bits are the tile index, the top 2 bits are a direction
(0-3) that the client applies as a 0/90/180/270 degree rotation of the 64x64 tile
(`CTileObject::GetTileDir`, `d3d_helper.cpp::SetHFieldTexMatrix4`). Map 17 uses all four
directions on about a quarter of its cells. The .am2 files carry no alpha maps in the retail
client (all eleven are ~68-byte stubs with dwAlphaMapNum = 0), so there is no sub-cell blend.

The client samples each 64x64 tile once per 200 cm cell, with mipmaps. One downscaled composite
cannot reproduce that: at 4096 the whole 512 m square is 12.5 cm per pixel, so every tile is
reduced to about 5x5 texels. This bake ships the pieces the material needs instead:

    ground_<map>_index.png   256x256, R = atlas slot, G = tile direction (0-3)
    ground_<map>_atlas.png   8x8 grid of the used tiles at their native 64x64
    ground_<map>_macro.png   256x256, per-cell average colour of each tile
    ground_<map>_shade.png   the .vch vertex colours (513x513 for map 17)

The material uses the atlas for everything up close (native tile texels) and fades to the macro
texture with distance, so far ground cannot alias into a per-cell mosaic.

Pure stdlib: the tiles are DXT1 .dds and are decoded by Tools/dds_to_png.py.

    python Tools/bake_ground.py --map 17
"""

import argparse
import collections
import os
import struct

import dds_to_png

STUDY = "C:/Users/tk/Desktop/moxiang-study"
TEXTURE_DIRS = [
    os.path.join(STUDY, "resources", "dds"),
    os.path.join(STUDY, "resources", "tga"),
    os.path.join(STUDY, "resources", "tif"),
]
GRID_EXPECTED = 256
NAME_LEN = 128
ENTRY = 2 + NAME_LEN      # TEXTURE_TABLE
TILE_SIZE = 64
FLIP_TILE_V = False   # test: DDS rows may be bottom-up
ATLAS_COLUMNS = 8
ATLAS_SLOTS = ATLAS_COLUMNS * ATLAS_COLUMNS
OUT_DIR = "C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/tiles%s"


def _read_texture_table(raw, start, count):
    names = {}
    for i in range(count):
        off = start + i * ENTRY
        index = struct.unpack_from("<H", raw, off)[0]
        name = raw[off + 2:off + ENTRY].split(b"\x00")[0].decode("ascii", "ignore")
        names[index] = name
    return names


def _find_layout(raw):
    """Locate the texture table and the tile grid without hard-coded offsets."""
    for pos in range(len(raw) - 8):
        count = struct.unpack_from("<I", raw, pos)[0]
        if not 1 <= count <= 200:
            continue
        start = pos + 4
        if start + count * ENTRY > len(raw):
            continue
        printable = 0
        for i in range(count):
            off = start + i * ENTRY
            name = raw[off + 2:off + ENTRY].split(b"\x00")[0]
            if name and all(32 <= b < 127 for b in name):
                printable += 1
        if printable < count * 0.8:
            continue
        grid_pos = start + count * ENTRY
        if grid_pos + 8 > len(raw):
            continue
        nx, nz = struct.unpack_from("<II", raw, grid_pos)
        if nx != GRID_EXPECTED or nz != GRID_EXPECTED:
            continue
        if grid_pos + 8 + nx * nz * 2 > len(raw):
            continue
        grid = struct.unpack_from("<%dH" % (nx * nz), raw, grid_pos + 8)
        if max(v & 0xFF for v in grid) >= count:
            continue
        return _read_texture_table(raw, start, count), nx, nz, grid
    raise SystemExit("no texture table + tile grid found in this .hfl")


def _find_texture(name):
    stem = os.path.splitext(os.path.basename(name.replace("\\", "/")))[0]
    for folder in TEXTURE_DIRS:
        if not os.path.isdir(folder):
            continue
        for entry in os.listdir(folder):
            if os.path.splitext(entry)[0].lower() == stem.lower():
                return os.path.join(folder, entry)
    return None


def _resize_rgba(width, height, pixels, target):
    """Nearest-neighbour resize to target x target (the client tiles are 64x64 already)."""
    out = bytearray(target * target * 4)
    for y in range(target):
        source_y = min(height - 1, y * height // target)
        for x in range(target):
            source_x = min(width - 1, x * width // target)
            source = (source_y * width + source_x) * 4
            target_index = (y * target + x) * 4
            out[target_index:target_index + 4] = pixels[source:source + 4]
    return out


def load_tile(path):
    """Decode a client tile to 64x64 RGBA. Only DXT1/DXT5 .dds are expected here."""
    if path.lower().endswith(".dds"):
        width, height, pixels = dds_to_png.decode(path)
        if width != TILE_SIZE or height != TILE_SIZE:
            pixels = _resize_rgba(width, height, pixels, TILE_SIZE)
        return pixels
    raise ValueError("unsupported tile format: %s" % path)


def average_colour(pixels):
    """The mean RGB of a tile, used for the distance fallback."""
    total = [0, 0, 0]
    count = 0
    for offset in range(0, len(pixels), 4 * 16):
        total[0] += pixels[offset]
        total[1] += pixels[offset + 1]
        total[2] += pixels[offset + 2]
        count += 1
    return tuple(int(value / count) for value in total)


def vertex_shading(raw_hfl, map_id):
    """The .vch vertex colours as a square RGBA image, one texel per heightfield vertex."""
    path = os.path.join(STUDY, "resources", "vch", "%s.vch" % map_id)
    if not os.path.exists(path):
        print("no vertex colours at %s" % path)
        return None
    faces, objx, objz = struct.unpack_from("<3I", raw_hfl, 24)
    side = faces + 1
    total = objx * objz * side * side
    raw = open(path, "rb").read()
    if len(raw) < total * 4:
        print("vertex colour file too short (%d < %d)" % (len(raw), total * 4))
        return None
    colors = struct.unpack_from("<%dI" % total, raw, 0)
    grid_side = objx * faces + 1
    pixels = bytearray(grid_side * grid_side * 4)
    i = 0
    for oz in range(objz):
        for ox in range(objx):
            for lz in range(side):
                for lx in range(side):
                    value = colors[i]
                    i += 1
                    target = ((oz * faces + lz) * grid_side + ox * faces + lx) * 4
                    pixels[target] = (value >> 16) & 0xFF
                    pixels[target + 1] = (value >> 8) & 0xFF
                    pixels[target + 2] = value & 0xFF
                    pixels[target + 3] = 255
    return grid_side, grid_side, pixels


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--map", default="17")
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    hfl = os.path.join(STUDY, "resources", "hfl", "%s.hfl" % args.map)
    raw = open(hfl, "rb").read()
    names, nx, nz, grid = _find_layout(raw)
    print("hfl %s: %d x %d cells, %d textures declared" % (hfl, nx, nz, len(names)))

    used = sorted({v & 0x3FFF for v in grid})
    counts = collections.Counter(v & 0x3FFF for v in grid)
    common_index = counts.most_common(1)[0][0]
    print("tiles used: %d, most common: %d (%s)"
          % (len(used), common_index, names.get(common_index, "<no name>")))
    if len(used) > ATLAS_SLOTS:
        raise SystemExit("%d tiles do not fit in the %d-slot atlas" % (len(used), ATLAS_SLOTS))

    slot_of = {index: slot for slot, index in enumerate(used)}

    # Decode every used tile once; a missing texture reuses the most common tile, which is what
    # the client does with a texture it cannot find (grey would read as a hole).
    tiles = {}
    missing = []
    fallback_pixels = None
    fallback_path = _find_texture(names.get(common_index, ""))
    if fallback_path is not None:
        fallback_pixels = load_tile(fallback_path)
    for index in used:
        path = _find_texture(names.get(index, ""))
        if path is None:
            missing.append(index)
            continue
        try:
            tiles[index] = load_tile(path)
        except Exception as error:  # noqa: BLE001 - report and fall back per tile
            print("tile %d (%s) failed: %s" % (index, names.get(index), error))
            missing.append(index)
    if fallback_pixels is None:
        fallback_pixels = bytearray([90, 110, 60, 255]) * (TILE_SIZE * TILE_SIZE)

    atlas_width = TILE_SIZE * ATLAS_COLUMNS
    atlas = bytearray(atlas_width * atlas_width * 4)
    for index in used:
        pixels = tiles.get(index, fallback_pixels)
        slot = slot_of[index]
        column = slot % ATLAS_COLUMNS
        row = slot // ATLAS_COLUMNS
        for y in range(TILE_SIZE):
            target_row = (row * TILE_SIZE + y) * atlas_width + column * TILE_SIZE
            source_row = (TILE_SIZE - 1 - y) * TILE_SIZE if FLIP_TILE_V else y * TILE_SIZE
            atlas[target_row * 4:(target_row + TILE_SIZE) * 4] = \
                pixels[source_row * 4:(source_row + TILE_SIZE) * 4]
    print("atlas: %d slots, fallback slot %d, missing %s"
          % (len(used), slot_of[common_index], missing))

    slot_colour = {slot_of[index]: average_colour(tiles.get(index, fallback_pixels))
                   for index in used}

    index_pixels = bytearray(nx * nz * 4)
    macro_pixels = bytearray(nx * nz * 4)
    for z in range(nz):
        for x in range(nx):
            value = grid[x + z * nx]
            cell = value & 0x3FFF
            direction = (value >> 14) & 0x3
            slot = slot_of.get(cell, slot_of[common_index])
            target = (z * nx + x) * 4
            index_pixels[target] = slot
            index_pixels[target + 1] = direction
            index_pixels[target + 2] = 0
            index_pixels[target + 3] = 255
            red, green, blue = slot_colour.get(slot, (90, 110, 60))
            macro_pixels[target] = red
            macro_pixels[target + 1] = green
            macro_pixels[target + 2] = blue
            macro_pixels[target + 3] = 255

    out_dir = args.out or (OUT_DIR % args.map)
    os.makedirs(out_dir, exist_ok=True)
    index_path = os.path.join(out_dir, "ground_%s_index.png" % args.map)
    atlas_path = os.path.join(out_dir, "ground_%s_atlas.png" % args.map)
    macro_path = os.path.join(out_dir, "ground_%s_macro.png" % args.map)
    shade_path = os.path.join(out_dir, "ground_%s_shade.png" % args.map)
    dds_to_png.write_png(index_path, nx, nz, index_pixels)
    dds_to_png.write_png(atlas_path, atlas_width, atlas_width, atlas)
    dds_to_png.write_png(macro_path, nx, nz, macro_pixels)
    print("wrote %s, %s and %s" % (index_path, atlas_path, macro_path))

    shade = vertex_shading(raw, args.map)
    if shade is not None:
        width, height, pixels = shade
        dds_to_png.write_png(shade_path, width, height, pixels)
        print("wrote %s (%d x %d)" % (shade_path, width, height))


if __name__ == "__main__":
    main()
