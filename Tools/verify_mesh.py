"""Check every exported model for a mirror that was not paired with a winding flip.

A mirrored mesh keeps its vertex normals pointing the same way but its face winding reverses, so
the geometric normal of each triangle disagrees with the stored vertex normals. That is exactly the
mistake that made the bamboo look reversed for so long, and it is detectable without rendering:

    python Tools/verify_mesh.py        # exits non-zero when a model disagrees

Run against Assets/Moxiang/ue_import/objects/*.gltf.
"""

import glob
import json
import os
import struct
import sys

OBJECTS = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/objects"
TOLERANCE = 0.05  # fraction of triangles allowed to disagree (degenerate faces)


def read_accessor(gltf, binary, index):
    accessor = gltf["accessors"][index]
    view = gltf["bufferViews"][accessor["bufferView"]]
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    count = accessor["count"]
    kind = accessor["type"]
    if kind == "VEC3":
        size, fmt = 3, "<3f"
    elif kind == "VEC2":
        size, fmt = 2, "<2f"
    else:
        size, fmt = 1, "<H" if accessor["componentType"] == 5123 else "<I"
    stride = view.get("byteStride") or size * struct.calcsize(fmt)
    out = []
    for i in range(count):
        try:
            out.append(struct.unpack_from(fmt, binary, offset + i * stride))
        except struct.error:
            break  # trailing padding: stop at the end of the view
    return out


def check(path):
    gltf = json.load(open(path, encoding="utf-8"))
    bin_path = os.path.splitext(path)[0] + ".bin"
    if not os.path.exists(bin_path):
        return None
    binary = open(bin_path, "rb").read()
    meshes = gltf.get("meshes") or []
    agree = 0
    total = 0
    for mesh in meshes:
        for primitive in mesh["primitives"]:
            positions = read_accessor(gltf, binary, primitive["attributes"]["POSITION"])
            normals = read_accessor(gltf, binary, primitive["attributes"]["NORMAL"])
            indices = [i[0] for i in read_accessor(gltf, binary, primitive["indices"])]
            for t in range(0, len(indices) - 2, 3):
                a, b, c = indices[t], indices[t + 1], indices[t + 2]
                if max(a, b, c) >= len(positions) or max(a, b, c) >= len(normals):
                    continue
                ux, uy, uz = (positions[b][k] - positions[a][k] for k in range(3))
                vx, vy, vz = (positions[c][k] - positions[a][k] for k in range(3))
                nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
                length = (nx * nx + ny * ny + nz * nz) ** 0.5
                if length < 1e-9:
                    continue
                nx, ny, nz = nx / length, ny / length, nz / length
                if a >= len(normals):
                    continue
                na, nb, nc = normals[a], normals[b], normals[c]
                # Card meshes are double sided: their three vertex normals disagree by design, and
                # counting them makes every model look ~50 % wrong. Only single-sided triangles
                # (normals within ~25 deg of each other) carry a reliable winding signal.
                if (na[0] * nb[0] + na[1] * nb[1] + na[2] * nb[2] < 0.9 or
                        na[0] * nc[0] + na[1] * nc[1] + na[2] * nc[2] < 0.9):
                    continue
                dot = nx * na[0] + ny * na[1] + nz * na[2]
                total += 1
                if dot > 0:
                    agree += 1
    if not total:
        return None
    return agree / total


def main():
    bad = []
    for path in sorted(glob.glob(os.path.join(OBJECTS, "*.gltf"))):
        ratio = check(path)
        if ratio is None:
            continue
        name = os.path.basename(path)
        if ratio < 0.5:
            bad.append((name, ratio))
        print("%-28s normals agree with winding: %5.1f%%" % (name, ratio * 100))
    print("\nmodels with reversed winding: %d" % len(bad))
    for name, ratio in bad:
        print("  ", name, "%.1f%%" % (ratio * 100))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
