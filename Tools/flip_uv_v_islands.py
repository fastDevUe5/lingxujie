"""Flip V for selected UV islands of one part.

Why islands and not the whole part: the face plate (98 of 118 vertices) samples its texture correctly,
but the two 10-vertex eye islands carry v = 0.02..0.15, which lands on the bottom of m_face01.png (skin),
while the eye in that texture sits at v = 0.73..0.95 (measured 2026-12-01 by sampling both boxes:
the eye box averages (157,112,88) with 1011 dark pixels, the eye islands' box averages (206,143,108)
with 411 dark pixels out of 3861 - i.e. skin). Flipping only those islands puts them on the eye.

Usage:
  py Tools/flip_uv_v_islands.py <gltf> <part prefix> [--max-v 0.25] [--dry-run]

An island is selected when its whole v range is below --max-v, so the rule is "islands that live in the
unused bottom band of the texture", not a hard-coded island index.
"""

import json
import os
import struct
import sys

TYPE_COUNT = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def load(path):
    data = json.load(open(path, encoding="utf-8"))
    buffer_path = os.path.join(os.path.dirname(os.path.abspath(path)), data["buffers"][0]["uri"])
    return data, bytearray(open(buffer_path, "rb").read()), buffer_path


def read_accessor(data, buffer, index):
    accessor = data["accessors"][index]
    view = data["bufferViews"][accessor["bufferView"]]
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    count = accessor["count"]
    width = TYPE_COUNT[accessor["type"]]
    fmt = {5126: "f", 5125: "I", 5123: "H", 5121: "B"}[accessor["componentType"]]
    values = struct.unpack_from("<" + fmt * (count * width), buffer, start)
    return [values[i * width:(i + 1) * width] for i in range(count)], start, count


def islands(vertex_count, indices):
    parent = list(range(vertex_count))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for t in range(0, len(indices), 3):
        a, b, c = indices[t], indices[t + 1], indices[t + 2]
        ra, rb, rc = find(a), find(b), find(c)
        parent[ra] = rb
        parent[find(c)] = rb

    groups = {}
    for i in range(vertex_count):
        groups.setdefault(find(i), []).append(i)
    return list(groups.values())


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    path, prefix = argv[1], argv[2]
    max_v = 0.25
    if "--max-v" in argv:
        max_v = float(argv[argv.index("--max-v") + 1])
    dry = "--dry-run" in argv

    data, buffer, buffer_path = load(path)
    flipped = 0
    for mesh in data["meshes"]:
        for prim in mesh["primitives"]:
            name = data["materials"][prim["material"]]["name"]
            if not name.startswith(prefix):
                continue
            positions, _, _ = read_accessor(data, buffer, prim["attributes"]["POSITION"])
            indices = [int(v[0]) for v in read_accessor(data, buffer, prim["indices"])[0]]
            uv, start, count = read_accessor(data, buffer, prim["attributes"]["TEXCOORD_0"])
            values = [c for pair in uv for c in pair]

            for members in islands(count, indices):
                vs = [uv[i][1] for i in members]
                if max(vs) >= max_v:
                    continue
                heights = [-positions[i][2] for i in members]
                print("%-14s island n=%-3d v %.3f..%.3f height %.2f..%.2f -> flipped" % (
                    name, len(members), min(vs), max(vs), min(heights), max(heights)))
                for i in members:
                    values[i * 2 + 1] = 1.0 - values[i * 2 + 1]
                flipped += 1

            if not dry and flipped:
                struct.pack_into("<" + "f" * len(values), buffer, start, *values)

    if not flipped:
        print("no island matched (all v ranges >= %.2f)" % max_v)
        return 1
    if not dry:
        open(buffer_path, "wb").write(buffer)
        json.dump(data, open(path, "w", encoding="utf-8"), indent=1)
        print("wrote %s and %s" % (path, buffer_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
