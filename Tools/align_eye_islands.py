"""Place a part's small islands on the face plate: drop, orient, snap.

The face's eye islands are authored about 40 mm too high (measured 2026-12-01 by rendering them alone:
the patches show up on the forehead, and lowering them by 40 mm puts both at eye level). They are also
flat patches that do not follow the face's curvature, and their normals pointed down (fixed separately).

This tool does the three steps in one pass, per small island:
  1. DROP     - translate down by --drop (height is -Z, so the translation is +Z);
  2. ORIENT   - rotate the island about its centroid so its mean normal matches the nearest plate normal;
  3. SNAP     - translate along that normal until the mean signed distance equals --clearance.

Every step prints the numbers it measured, so a run can be checked without looking at pixels.

Usage:
  py Tools/align_eye_islands.py <gltf> <part prefix> [--drop 0.04] [--clearance 0.001] [--max-island 16]
"""

import json
import math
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


def mean(values):
    n = len(values)
    return [sum(v[k] for v in values) / n for k in range(3)]


def normalise(v):
    length = math.sqrt(sum(c * c for c in v))
    return [c / length for c in v] if length > 1e-9 else [0.0, 0.0, 1.0]


def rotate_about(points, centre, axis, angle):
    """Rodrigues rotation of every point about `centre` around `axis` by `angle` radians."""
    x, y, z = normalise(axis)
    c, s = math.cos(angle), math.sin(angle)
    for p in points:
        vx, vy, vz = p[0] - centre[0], p[1] - centre[1], p[2] - centre[2]
        dot = vx * x + vy * y + vz * z
        rx = vx * c + (y * vz - z * vy) * s + x * dot * (1 - c)
        ry = vy * c + (z * vx - x * vz) * s + y * dot * (1 - c)
        rz = vz * c + (x * vy - y * vx) * s + z * dot * (1 - c)
        p[0], p[1], p[2] = centre[0] + rx, centre[1] + ry, centre[2] + rz


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    path, prefix = argv[1], argv[2]

    def option(name, default):
        return float(argv[argv.index(name) + 1]) if name in argv else default

    drop_original = option("--drop", 0.04)
    drop = drop_original
    clearance = option("--clearance", 0.001)
    max_island = int(option("--max-island", 16))
    # Off by default: the Rodrigues step produced a 128 degree rotation between normals that differ by ~27
    # degrees, so the maths needs fixing before it can be trusted (measured 2026-12-01).
    do_rotate = "--rotate" in argv

    data, buffer, buffer_path = load(path)
    # The drop is a delta, so record how much has already been applied; otherwise every rebuild would drop
    # the islands another 40 mm (the builder runs this on each pass).
    applied = float(data.get("extras", {}).get("lx_eye_drop", 0.0))
    if abs(applied - drop) < 1e-6:
        drop = 0.0
    moved = 0
    for mesh in data["meshes"]:
        for prim in mesh["primitives"]:
            name = data["materials"][prim["material"]]["name"]
            if not name.startswith(prefix):
                continue
            positions, pos_start = read(data, buffer, prim["attributes"]["POSITION"])
            normals, normal_start = read(data, buffer, prim["attributes"]["NORMAL"])
            indices = [int(v[0]) for v in read(data, buffer, prim["indices"])[0]]
            groups = islands(len(positions), indices)
            if len(groups) < 2:
                continue
            reference = groups[0]
            for members in groups[1:]:
                if len(members) > max_island:
                    continue
                centre = mean([positions[i] for i in members])
                for i in members:
                    positions[i][2] += drop          # +Z lowers the part (height = -Z)
                print("%-14s island n=%-3d dropped by %.1f mm" % (name, len(members), drop * 1000))

                island_normal = normalise(mean([normals[i] for i in members]))
                nearest = min(reference, key=lambda r: sum(
                    (positions[r][k] - centre[k]) ** 2 for k in range(3)))
                plate_normal = normals[nearest]
                axis = [island_normal[1] * plate_normal[2] - island_normal[2] * plate_normal[1],
                        island_normal[2] * plate_normal[0] - island_normal[0] * plate_normal[2],
                        island_normal[0] * plate_normal[1] - island_normal[1] * plate_normal[0]]
                axis_len = math.sqrt(sum(c * c for c in axis))
                dot = sum(island_normal[k] * plate_normal[k] for k in range(3))
                angle = math.atan2(axis_len, max(-1.0, min(1.0, dot)))
                if do_rotate and axis_len > 1e-6 and angle > 1e-4:
                    rotate_about([positions[i] for i in members], centre, axis, angle)
                    for i in members:
                        n = normals[i]
                        rotated = [n[0], n[1], n[2]]
                        rotate_about([rotated], [0.0, 0.0, 0.0], axis, angle)
                        normals[i] = rotated
                    print("%-14s island n=%-3d rotated %.1f deg onto the plate normal" % (
                        name, len(members), math.degrees(angle)))

                offsets = []
                for i in members:
                    best = min(reference, key=lambda r: sum(
                        (positions[r][k] - positions[i][k]) ** 2 for k in range(3)))
                    q, n = positions[best], normals[best]
                    offsets.append(sum((positions[i][k] - q[k]) * n[k] for k in range(3)))
                signed = sum(offsets) / len(offsets)
                for i in members:
                    best = min(reference, key=lambda r: sum(
                        (positions[r][k] - positions[i][k]) ** 2 for k in range(3)))
                    n = normals[best]
                    for k in range(3):
                        positions[i][k] += n[k] * (clearance - signed)
                print("%-14s island n=%-3d snapped %.1f mm onto the surface" % (
                    name, len(members), (clearance - signed) * 1000))
                moved += len(members)

            flat = [c for p in positions for c in p]
            struct.pack_into("<" + "f" * len(flat), buffer, pos_start, *flat)
            flat_n = [c for n in normals for c in n]
            struct.pack_into("<" + "f" * len(flat_n), buffer, normal_start, *flat_n)
            acc = data["accessors"][prim["attributes"]["POSITION"]]
            for axis in range(3):
                values = [p[axis] for p in positions]
                acc["min"][axis] = min(values)
                acc["max"][axis] = max(values)

    if not moved:
        print("no island matched")
        return 1
    data.setdefault("extras", {})["lx_eye_drop"] = applied + drop_original
    open(buffer_path, "wb").write(buffer)
    json.dump(data, open(path, "w", encoding="utf-8"), indent=1)
    print("placed %d vertices; wrote %s" % (moved, path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
