"""Remap a part's small UV islands so each one covers an exact box of the texture.

Why: on m_face01 the two eye islands span u 0.521-0.978 / v 0.021-0.146, but the eye painted in
m_face01.png only occupies u 0.672-0.898 / v 0.020-0.137 (measured 58x30 px at 256 px). The islands
therefore squeeze the eye into a fraction of a 1.9 cm2 patch, which reads as a dark smudge. Mapping each
island's own box onto the eye's box makes the patch show the whole eye.

Usage:
  py Tools/remap_island_uvs.py <gltf> <part prefix> --uv-box 0.672,0.898,0.020,0.137 [--max-island 16]

Islands come from triangle connectivity; only islands with at most --max-island vertices are remapped, and
each is fitted independently, so the two eyes can share the same destination box.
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


def read(data, buffer, index):
    accessor = data["accessors"][index]
    view = data["bufferViews"][accessor["bufferView"]]
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    count = accessor["count"]
    width = TYPE_COUNT[accessor["type"]]
    fmt = {5126: "f", 5125: "I", 5123: "H", 5121: "B"}[accessor["componentType"]]
    values = struct.unpack_from("<" + fmt * (count * width), buffer, start)
    return [list(values[i * width:(i + 1) * width]) for i in range(count)], start


def islands(count, indices):
    parent = list(range(count))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for t in range(0, len(indices), 3):
        for a, b in ((indices[t], indices[t + 1]), (indices[t + 1], indices[t + 2])):
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb
    groups = {}
    for i in range(count):
        groups.setdefault(find(i), []).append(i)
    return sorted(groups.values(), key=len, reverse=True)


def main(argv):
    if len(argv) < 3 or "--uv-box" not in argv:
        print(__doc__)
        return 2
    path, prefix = argv[1], argv[2]
    box = [float(v) for v in argv[argv.index("--uv-box") + 1].split(",")]
    if len(box) != 4:
        print("--uv-box needs u0,u1,v0,v1")
        return 2
    max_island = 16
    if "--max-island" in argv:
        max_island = int(argv[argv.index("--max-island") + 1])

    data, buffer, buffer_path = load(path)
    touched = 0
    for mesh in data["meshes"]:
        for prim in mesh["primitives"]:
            name = data["materials"][prim["material"]]["name"]
            if not name.startswith(prefix):
                continue
            indices = [int(v[0]) for v in read(data, buffer, prim["indices"])[0]]
            uv, uv_start = read(data, buffer, prim["attributes"]["TEXCOORD_0"])
            for members in islands(len(uv), indices):
                if len(members) > max_island:
                    continue
                us = [uv[i][0] for i in members]
                vs = [uv[i][1] for i in members]
                su, sv = max(us) - min(us), max(vs) - min(vs)
                if su <= 0 or sv <= 0:
                    continue
                before = (min(us), max(us), min(vs), max(vs))
                for i in members:
                    uv[i][0] = box[0] + (uv[i][0] - min(us)) / su * (box[1] - box[0])
                    uv[i][1] = box[2] + (uv[i][1] - min(vs)) / sv * (box[3] - box[2])
                print("%-14s island n=%-3d u %.3f..%.3f v %.3f..%.3f -> u %.3f..%.3f v %.3f..%.3f" % (
                    name, len(members), before[0], before[1], before[2], before[3],
                    box[0], box[1], box[2], box[3]))
                touched += 1
            flat = [c for pair in uv for c in pair]
            struct.pack_into("<" + "f" * len(flat), buffer, uv_start, *flat)

    if not touched:
        print("no island matched")
        return 1
    open(buffer_path, "wb").write(buffer)
    json.dump(data, open(path, "w", encoding="utf-8"), indent=1)
    print("remapped %d island(s); wrote %s" % (touched, path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
