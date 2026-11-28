"""Build the ground as one mesh per map tile, straight from the client's own data.

The .hfl carries a 256x256 grid of tile indices (low byte of each WORD; see
Tools/bake_ground.py for the file layout, which comes from HeightField.cpp). Each cell is 200 cm
and the client draws it with one 64x64 texture, tiled once per cell. Baking all of that into a
single 4096 image made the ground blurry (12.5 cm per pixel), so this writes one OBJ per tile
index instead: each cell becomes a quad with UV 0..1, which puts the original 64x64 texture back at
its native 3 cm per pixel and keeps the exact layout.

    python Tools/build_ground_tiles.py --map 17

Outputs, in Assets/Moxiang/ue_import:
    ground_<index>.obj      quads that use that tile
    ground_manifest.json    index -> texture file, triangle count, cell count
"""

import argparse
import json
import os
import struct
import sys

STUDY = "C:/Users/tk/Desktop/moxiang-study"
OUT = "C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import"
WORLD = 51200.0
CELL = WORLD / 256.0            # 200 cm per tile cell
FACE = 100.0                    # the heightfield's own face size
STEP = int(CELL / FACE)         # 2 x 2 faces per cell

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bake_ground  # noqa: E402 - reuse the verified .hfl parser


def read_heights(map_id):
    path = os.path.join(STUDY, "terrain", "%s.hfl.csv" % map_id)
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                rows.append([float(value) for value in line.split(",")])
    return rows


def load_palette():
    """Index -> texture name, from the .pal embedded in the client's Map.pak.

    The height field's own TEXTURE_TABLE stores a bare number for some entries (literally "1"), and
    the client resolves those through the map editor palette. Map.pak carries it as 01_102.pal:
    a "TILE_NUM n" line followed by "<index> <file>" pairs.
    """
    pak = os.path.join(STUDY, "client_paks", "Map.pak")
    if not os.path.exists(pak):
        return {}
    raw = open(pak, "rb").read()
    start = raw.find(b"TILE_NUM")
    if start < 0:
        return {}
    blob = raw[start:start + 40000].split(b"\x00\x00")[0]
    table = {}
    for line in blob.decode("ascii", "ignore").splitlines()[1:]:
        parts = line.split()
        if len(parts) == 2 and parts[0].isdigit():
            table[int(parts[0])] = parts[1]
    return table


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--map", default="17")
    args = parser.parse_args()

    raw = open(os.path.join(STUDY, "resources", "hfl", "%s.hfl" % args.map), "rb").read()
    names, nx, nz, grid = bake_ground._find_layout(raw)
    heights = read_heights(args.map)
    print("tiles %dx%d, heights %d rows" % (nx, nz, len(heights)))

    # Collect quads per tile index first so each index becomes one file.
    quads = {}
    palette = load_palette()
    print("palette entries: %d" % len(palette))
    for cz in range(nz):
        for cx in range(nx):
            index = grid[cx + cz * nz] & 0xFF
            path = bake_ground._find_texture(names.get(index, ""))
            if path is None:
                # The height field stores a bare number for these entries; the client resolves it
                # through the map editor palette, so do the same instead of dropping the cell.
                name = names.get(index, "")
                if name.isdigit():
                    alt = palette.get(int(name))
                    if alt:
                        path = bake_ground._find_texture(alt)
                if path is None:
                    continue
            quads.setdefault(index, {"texture": path, "cells": []})
            quads[index]["cells"].append((cx, cz))

    os.makedirs(OUT, exist_ok=True)
    manifest = {"groups": []}
    for index, entry in sorted(quads.items()):
        lines = ["# ground tile %d from %s" % (index, os.path.basename(entry["texture"]))]
        vertex = 0
        faces = []
        for (cx, cz) in entry["cells"]:
            base = vertex
            for j in range(STEP + 1):
                for i in range(STEP + 1):
                    x = cx * CELL + i * FACE
                    z = cz * CELL + j * FACE
                    col = min(int(round(x / FACE)), len(heights[0]) - 1)
                    row = min(int(round(z / FACE)), len(heights) - 1)
                    height = heights[row][col]
                    # UE is left-handed with Y pointing the other way from the map's z.
                    lines.append("v %.3f %.3f %.3f" % (x, z, height))
                    u = i * 0.5
                    v = 1.0 - j * 0.5          # OBJ V is bottom-up; one tile per cell
                    lines.append("vt %.4f %.4f" % (u, v))
                    vertex += 1
            stride = STEP + 1
            for j in range(STEP):
                for i in range(STEP):
                    a = base + j * stride + i + 1
                    b = a + 1
                    c = a + stride
                    d = c + 1
                    faces.append("f %d/%d/1 %d/%d/1 %d/%d/1" % (a, a, b, b, c, c))
                    faces.append("f %d/%d/1 %d/%d/1 %d/%d/1" % (b, b, d, d, c, c))
        # The ground is horizontal, so one up normal is correct; without it Unreal has to guess and
        # the tiles render unlit (see Docs/NEXT-SESSION.md section 190).
        lines.append("vn 0 1 0")
        lines.extend(faces)
        obj_name = "ground_%03d.obj" % index
        with open(os.path.join(OUT, obj_name), "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines) + "\n")
        manifest["groups"].append({
            "index": index,
            "obj": obj_name,
            "texture": entry["texture"],
            "cells": len(entry["cells"]),
            "triangles": len(faces),
        })
        print("  %s: %d cells, %d triangles" % (obj_name, len(entry["cells"]), len(faces)))

    with open(os.path.join(OUT, "ground_manifest.json"), "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=1)
    print("wrote %d groups" % len(manifest["groups"]))


if __name__ == "__main__":
    main()
