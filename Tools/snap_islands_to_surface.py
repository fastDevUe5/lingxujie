"""Snap a part's small islands onto the surface of its main island.

Why: on m_face01 the two eye islands sit about 5 cm inside the head - they only become visible when pushed
50 mm along the face normal (measured 2026-12-01), while 2 mm and 8 mm stay hidden. Their authored depth is
therefore wrong relative to the face plate, and the client must be placing them with a transform we do not
parse. This tool puts them back where they belong: for every vertex of a small island, find the nearest
main-island vertex and its normal, take the mean signed offset, and translate the island by it plus a small
clearance so it sits just in front of the skin.

Usage:
  py Tools/snap_islands_to_surface.py <gltf> <part prefix> [--max-island 16] [--clearance 0.001]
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
    if len(argv) < 3:
        print(__doc__)
        return 2
    path, prefix = argv[1], argv[2]
    max_island = 16
    if "--max-island" in argv:
        max_island = int(argv[argv.index("--max-island") + 1])
    # 3 mm in front of the plate: at 1 mm the coplanar patch still lost the depth test (measured 2026-12-01).
    # Snap to the surface. Larger offsets were tested and changed nothing until 50 mm, where the islands
    # appear as dark shards - so the clearance is not the missing factor (measured 2026-12-01).
    clearance = 0.001
    if "--clearance" in argv:
        clearance = float(argv[argv.index("--clearance") + 1])

    data, buffer, buffer_path = load(path)
    moved_total = 0
    for mesh in data["meshes"]:
        for prim in mesh["primitives"]:
            name = data["materials"][prim["material"]]["name"]
            if not name.startswith(prefix):
                continue
            positions, pos_start = read(data, buffer, prim["attributes"]["POSITION"])
            normals, _ = read(data, buffer, prim["attributes"]["NORMAL"])
            indices = [int(v[0]) for v in read(data, buffer, prim["indices"])[0]]
            groups = islands(len(positions), indices)
            if len(groups) < 2:
                continue
            reference = groups[0]
            for members in groups[1:]:
                if len(members) > max_island:
                    continue
                nearest = {}
                offsets = []
                for index in members:
                    p = positions[index]
                    best = min(reference, key=lambda r: sum((positions[r][k] - p[k]) ** 2 for k in range(3)))
                    nearest[index] = best
                    q, n = positions[best], normals[best]
                    offsets.append(sum((p[k] - q[k]) * n[k] for k in range(3)))
                mean = sum(offsets) / len(offsets)
                for index in members:
                    n = normals[nearest[index]]
                    for k in range(3):
                        positions[index][k] += n[k] * (clearance - mean)
                moved_total += len(members)
                print("%-14s island n=%-3d mean signed offset %+.4f -> moved by %+.4f along the local normal" % (
                    name, len(members), mean, clearance - mean))
            flat = [c for p in positions for c in p]
            struct.pack_into("<" + "f" * len(flat), buffer, pos_start, *flat)
            acc = data["accessors"][prim["attributes"]["POSITION"]]
            for axis in range(3):
                values = [p[axis] for p in positions]
                acc["min"][axis] = min(values)
                acc["max"][axis] = max(values)

    if not moved_total:
        print("no island matched")
        return 1
    open(buffer_path, "wb").write(buffer)
    json.dump(data, open(path, "w", encoding="utf-8"), indent=1)
    print("snapped %d vertices onto the surface; wrote %s" % (moved_total, path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
