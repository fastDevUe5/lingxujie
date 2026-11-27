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
pitch. The entry is a WORD; the low byte is the tile index, the high byte is a flag byte (0, 64,
128, 192 in map 17) that the renderer uses for blending.

Nothing here reads the client's renderer state at runtime - it only replays the file format, which
is why the result is the original layout and not an interpretation of it.

    python Tools/bake_ground.py --map 17
"""

import argparse
import collections
import os
import struct

from PIL import Image

STUDY = "C:/Users/tk/Desktop/moxiang-study"
TEXTURE_DIRS = [
    os.path.join(STUDY, "resources", "dds"),
    os.path.join(STUDY, "resources", "tga"),
    os.path.join(STUDY, "resources", "tif"),
]
CELL_PIXELS = 16          # 256 cells over the 51200 cm square -> 200 cm per cell, 16 px each = 4096
GRID_EXPECTED = 256
NAME_LEN = 128
ENTRY = 2 + NAME_LEN      # TEXTURE_TABLE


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


def _apply_vertex_colours(sheet, raw_hfl, map_id):
    """Multiply the baked ground by the map's .vch vertex colours.

    `CHFieldObject::ReadVertexColor` reads one DWORD per heightfield vertex, D3DCOLOR packed as
    0xAARRGGBB with red in the second byte of the little-endian word. The vertices are laid out
    per object: objNumX * objNumZ objects of (facesPerObjAxis + 1) squared vertices, which for map
    17 is 16 x 16 objects of 33 x 33 = 278,784 vertices over a 513 x 513 grid.
    """
    path = os.path.join(STUDY, "resources", "vch", "%s.vch" % map_id)
    if not os.path.exists(path):
        print("no vertex colours at %s" % path)
        return sheet

    faces, objx, objz = struct.unpack_from("<3I", raw_hfl, 24)
    side = faces + 1
    total = objx * objz * side * side
    raw = open(path, "rb").read()
    if len(raw) < total * 4:
        print("vertex colour file too short (%d < %d)" % (len(raw), total * 4))
        return sheet

    colors = struct.unpack_from("<%dI" % total, raw, 0)
    grid_side = objx * faces + 1
    shade = Image.new("RGB", (grid_side, grid_side), (255, 255, 255))
    pixels = shade.load()
    i = 0
    for oz in range(objz):
        for ox in range(objx):
            for lz in range(side):
                for lx in range(side):
                    value = colors[i]
                    i += 1
                    r = (value >> 16) & 0xFF
                    g = (value >> 8) & 0xFF
                    b = value & 0xFF
                    pixels[ox * faces + lx, oz * faces + lz] = (r, g, b)

    shade = shade.resize(sheet.size, Image.BILINEAR)
    from PIL import ImageChops
    return ImageChops.multiply(sheet, shade)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--map", default="17")
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    hfl = os.path.join(STUDY, "resources", "hfl", "%s.hfl" % args.map)
    raw = open(hfl, "rb").read()
    names, nx, nz, grid = _find_layout(raw)
    print("hfl %s: %d x %d cells, %d textures declared" % (hfl, nx, nz, len(names)))

    used = sorted({v & 0xFF for v in grid})
    missing = [i for i in used if _find_texture(names.get(i, "")) is None]
    print("tiles used: %d, missing textures: %s" % (len(used), missing))

    counts = collections.Counter(v & 0xFF for v in grid)
    common_index = counts.most_common(1)[0][0]
    common_path = _find_texture(names.get(common_index, ""))
    fallback = (Image.open(common_path).convert("RGB").resize((CELL_PIXELS, CELL_PIXELS))
                if common_path else Image.new("RGB", (CELL_PIXELS, CELL_PIXELS), (90, 110, 60)))

    cache = {}
    size = nx * CELL_PIXELS
    sheet = Image.new("RGB", (size, size))
    for index in used:
        path = _find_texture(names.get(index, ""))
        if path is None:
            # A handful of entries carry no usable name (the table has "1" placeholders and a few
            # tile_17_mou_* textures are not in the extracted set). Fill them with the most common
            # tile rather than grey, which would read as a hole in the ground.
            cache[index] = fallback
            continue
        cache[index] = Image.open(path).convert("RGB").resize((CELL_PIXELS, CELL_PIXELS))

    for z in range(nz):
        for x in range(nx):
            cell = grid[x + z * nx] & 0xFF
            sheet.paste(cache[cell], (x * CELL_PIXELS, z * CELL_PIXELS))

    sheet = _apply_vertex_colours(sheet, raw, args.map)

    out = args.out or os.path.join(
        "C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/tiles%s" % args.map,
        "ground_%s.png" % args.map)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.save(out)
    print("wrote %s (%d x %d)" % (out, size, size))


if __name__ == "__main__":
    main()
