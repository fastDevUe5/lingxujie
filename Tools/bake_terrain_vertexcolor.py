"""Bake the height field vertex colours into the terrain mesh as glTF COLOR_0.

The material currently samples a 513x513 image by world position, which is a stand-in. Unreal, like
the client, can carry the colour on the vertices instead, so this writes the terrain mesh once with
the .vch colours attached and lets the material read VertexColor directly.

    python Tools/bake_terrain_vertexcolor.py
"""

import json
import struct

OBJ = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/17_terrain.obj"
VCH = r"C:/Users/tk/Desktop/moxiang-study/resources/vch/17.vch"
OUT = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/17_terrain_vc.gltf"
GRID = 513
CELL = 100.0
OBJECTS = 16
PER = 33


def read_colours():
    raw = open(VCH, "rb").read()
    grid = [[(1.0, 1.0, 1.0)] * GRID for _ in range(GRID)]
    pos = 0
    for oz in range(OBJECTS):
        for ox in range(OBJECTS):
            values = struct.unpack_from("<%dI" % (PER * PER), raw, pos)
            pos += PER * PER * 4
            for iz in range(PER):
                for ix in range(PER):
                    word = values[iz * PER + ix]
                    red = (word & 0xFF) / 255.0
                    green = ((word >> 8) & 0xFF) / 255.0
                    blue = ((word >> 16) & 0xFF) / 255.0
                    gx = ox * (PER - 1) + ix
                    gz = oz * (PER - 1) + iz
                    if gx < GRID and gz < GRID:
                        grid[gz][gx] = (red, green, blue)
    return grid


def main():
    grid = read_colours()
    positions = []
    colours = []
    faces = []
    with open(OBJ, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if line.startswith("v "):
                x, depth, height = (float(t) for t in line.split()[1:4])
                positions.append((x * 0.01, -depth * 0.01, height * 0.01))  # metres, UE axes
                col = min(GRID - 1, max(0, int(round(x / CELL))))
                row = min(GRID - 1, max(0, int(round(depth / CELL))))
                colours.append(grid[row][col])
            elif line.startswith("f "):
                idx = []
                for token in line.split()[1:]:
                    idx.append(int(token.split("/")[0]) - 1)
                if len(idx) == 3:
                    faces.append(tuple(idx))
    print("vertices %d, triangles %d" % (len(positions), len(faces)))

    normals = [(0.0, 0.0, 1.0)] * len(positions)
    pos_bytes = b"".join(struct.pack("<3f", *p) for p in positions)
    nrm_bytes = b"".join(struct.pack("<3f", *n) for n in normals)
    col_bytes = b"".join(struct.pack("<3f", *c) for c in colours)
    idx_bytes = b"".join(struct.pack("<3I", *f) for f in faces)
    blob = pos_bytes + nrm_bytes + col_bytes + idx_bytes
    pos_len, nrm_len, col_len, idx_len = len(pos_bytes), len(nrm_bytes), len(col_bytes), len(idx_bytes)

    path = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/17_terrain_vc.bin"
    open(path, "wb").write(blob)

    doc = {
        "asset": {"version": "2.0", "generator": "lingxujie bake_terrain_vertexcolor"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": "terrain"}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "COLOR_0": 2},
                                    "indices": 3, "mode": 4}]}],
        "buffers": [{"uri": "17_terrain_vc.bin", "byteLength": len(blob)}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": pos_len, "target": 34962},
            {"buffer": 0, "byteOffset": pos_len, "byteLength": nrm_len, "target": 34962},
            {"buffer": 0, "byteOffset": pos_len + nrm_len, "byteLength": col_len, "target": 34962},
            {"buffer": 0, "byteOffset": pos_len + nrm_len + col_len, "byteLength": idx_len, "target": 34963},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": len(positions), "type": "VEC3",
             "min": [min(p[0] for p in positions), min(p[1] for p in positions), min(p[2] for p in positions)],
             "max": [max(p[0] for p in positions), max(p[1] for p in positions), max(p[2] for p in positions)]},
            {"bufferView": 1, "componentType": 5126, "count": len(positions), "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": len(colours), "type": "VEC3"},
            {"bufferView": 3, "componentType": 5125, "count": len(faces) * 3, "type": "SCALAR"},
        ],
    }
    open(OUT, "w", encoding="utf-8").write(json.dumps(doc, separators=(",", ":")))
    print("wrote", OUT)


main()
