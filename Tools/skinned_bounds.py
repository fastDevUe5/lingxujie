"""Report skinned (bind-pose) bounds of parts, so cross-part positions can be compared.

Why this exists: a part without bones (m_face01) is exported with its own vertex space and a rigid weight to
one joint, while a skinned part (m_body01) carries character-space vertices. Comparing their raw POSITION
arrays says nothing about how they end up on the body - the inverse bind matrix decides that. This tool
applies the same skinning the engine would: pos' = sum(w_i * (globalJoint_i * inverseBind_i) * pos).

Usage:
  py Tools/skinned_bounds.py <gltf> [prefix ...]

With no prefix it reports every primitive. Output per primitive: vertex count and the skinned bounds in
metres, plus the world-space Y (depth) and Z (height) ranges - the two numbers needed to judge occlusion.
"""

import json
import math
import os
import struct
import sys


def load(path):
    data = json.load(open(path, encoding="utf-8"))
    buffer_path = os.path.join(os.path.dirname(os.path.abspath(path)), data["buffers"][0]["uri"])
    return data, open(buffer_path, "rb").read()


TYPE_COUNT = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read(data, buffer, index):
    accessor = data["accessors"][index]
    view = data["bufferViews"][accessor["bufferView"]]
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    count = accessor["count"]
    width = TYPE_COUNT[accessor["type"]]
    fmt = {5126: "f", 5125: "I", 5123: "H", 5121: "B"}[accessor["componentType"]]
    values = struct.unpack_from("<" + fmt * (count * width), buffer, start)
    return [values[i * width:(i + 1) * width] for i in range(count)]


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def node_matrix(node):
    if "matrix" in node:
        m = node["matrix"]
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t = node.get("translation", [0, 0, 0])
    r = node.get("rotation", [0, 0, 0, 1])
    s = node.get("scale", [1, 1, 1])
    x, y, z, w = r
    rot = [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 0],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 0],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), 0],
        [0, 0, 0, 1],
    ]
    for i in range(3):
        for j in range(3):
            rot[i][j] *= s[j]
    rot[0][3], rot[1][3], rot[2][3] = t
    return rot


def global_matrices(data):
    nodes = data["nodes"]
    parent = {}
    for index, node in enumerate(nodes):
        for child in node.get("children", []):
            parent[child] = index
    cache = {}

    def world(index):
        if index in cache:
            return cache[index]
        local = node_matrix(nodes[index])
        result = mat_mul(world(parent[index]), local) if index in parent else local
        cache[index] = result
        return result

    return world, nodes


def transform(m, p):
    x, y, z = p[0], p[1], p[2]
    return (
        m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3],
        m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3],
        m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3],
    )


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    path = argv[1]
    prefixes = argv[2:]
    data, buffer = load(path)
    skin = data["skins"][0]
    world, nodes = global_matrices(data)
    skin_mats = []
    for joint, ibm_index in enumerate(skin["joints"]):
        ibm_flat = read(data, buffer, skin["inverseBindMatrices"])[joint]
        ibm = [[ibm_flat[c * 4 + r] for c in range(4)] for r in range(4)]
        skin_mats.append(mat_mul(world(ibm_index), ibm))

    for mesh in data["meshes"]:
        for prim in mesh["primitives"]:
            name = data["materials"][prim["material"]]["name"]
            if prefixes and not any(name.startswith(p) for p in prefixes):
                continue
            pos = read(data, buffer, prim["attributes"]["POSITION"])
            joints = read(data, buffer, prim["attributes"]["JOINTS_0"])
            weights = read(data, buffer, prim["attributes"]["WEIGHTS_0"])
            xs, ys, zs = [], [], []
            for p, js, ws in zip(pos, joints, weights):
                px = py = pz = 0.0
                total = 0.0
                for k in range(4):
                    w = ws[k]
                    if w <= 0.0:
                        continue
                    q = transform(skin_mats[int(js[k])], p)
                    px += q[0] * w
                    py += q[1] * w
                    pz += q[2] * w
                    total += w
                if total > 0:
                    xs.append(px / total)
                    ys.append(py / total)
                    zs.append(pz / total)
            if not xs:
                continue
            print("%-16s n=%-4d X %6.2f..%6.2f  Y(depth) %6.2f..%6.2f  Z(up) %6.2f..%6.2f" % (
                name, len(xs), min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
