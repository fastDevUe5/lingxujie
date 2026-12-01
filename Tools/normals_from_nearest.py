"""Give a part's small islands the normal of the nearest vertex on its main surface.

Why: on m_face01 the eye islands carry normals pointing down (-0.91 in Z) while the face plate points
forward and up (-0.35 in Y, +0.31 in Z), so the eyes are lit from below and read as dark patches
(measured 2026-12-01). The exporter's normals repair only fires when a part is mostly zero or inward, and
8 triangles out of 182 never reach that threshold.

Usage:
  py Tools/normals_from_nearest.py <gltf> <part prefix> [--max-island 16]

Islands are found by triangle connectivity; every island with at most --max-island vertices copies the
normal of its nearest vertex in the largest island. Prints the mean normal of each island before and after.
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


def mean(vecs):
    n = len(vecs)
    return tuple(round(sum(v[i] for v in vecs) / n, 3) for i in range(3))


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    path, prefix = argv[1], argv[2]
    max_island = 16
    if "--max-island" in argv:
        max_island = int(argv[argv.index("--max-island") + 1])

    data, buffer, buffer_path = load(path)
    changed = 0
    for mesh in data["meshes"]:
        for prim in mesh["primitives"]:
            name = data["materials"][prim["material"]]["name"]
            if not name.startswith(prefix):
                continue
            positions, _ = read(data, buffer, prim["attributes"]["POSITION"])
            normals, normal_start = read(data, buffer, prim["attributes"]["NORMAL"])
            indices = [int(v[0]) for v in read(data, buffer, prim["indices"])[0]]
            groups = islands(len(positions), indices)
            if len(groups) < 2:
                continue
            reference = groups[0]
            print("%-14s reference island n=%d mean normal %s" % (name, len(reference), mean([normals[i] for i in reference])))
            for members in groups[1:]:
                if len(members) > max_island:
                    continue
                print("  island n=%-3d mean normal before %s" % (len(members), mean([normals[i] for i in members])))
                for index in members:
                    p = positions[index]
                    best = min(reference, key=lambda r: sum((positions[r][k] - p[k]) ** 2 for k in range(3)))
                    normals[index] = list(normals[best])
                    changed += 1
                print("  island n=%-3d mean normal after  %s" % (len(members), mean([normals[i] for i in members])))
            flat = [c for v in normals for c in v]
            struct.pack_into("<" + "f" * len(flat), buffer, normal_start, *flat)

    if not changed:
        print("nothing matched")
        return 1
    open(buffer_path, "wb").write(buffer)
    json.dump(data, open(path, "w", encoding="utf-8"), indent=1)
    print("rewrote %d normal(s); wrote %s" % (changed, path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
