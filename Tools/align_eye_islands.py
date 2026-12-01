"""Orient a face part's small islands and place them on the main face plate.

The source's Y axis is height and Z is depth. The two eye cards already have their authored left/right and
height coordinates. In the original coordinate system their averaged geometric normal is approximately
(-0.154, +0.981, -0.114): +Y is up, not down. Do not apply the old 40 mm Z "drop": that changed depth, not
height. An optional --drop remains only for explicit diagnostics.

Each two-sided eye card defines an undirected plane. Rotate it by the acute angle onto the nearest plate
plane, then rigidly translate it along the plate normal until its mean signed distance equals --clearance.
The optional --open-scale expands only the five upper/lower vertex-pair separations; pair midpoints, eye
width and UVs stay unchanged. A 2x opening is an owner-approved readability correction, not a claim that the
original client also expanded these vertices. Every step prints its measurements.

Usage:
  py Tools/align_eye_islands.py <gltf> <part prefix> [--drop 0] [--clearance 0.003] [--rotate]
       [--open-scale 2.0]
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

    drop_original = option("--drop", 0.0)
    drop = drop_original
    clearance = option("--clearance", 0.003)
    max_island = int(option("--max-island", 16))
    open_scale = option("--open-scale", 1.0)
    # The directed source/target normals are about 128 degrees apart. The undirected-plane branch below
    # chooses the equivalent -52 degree rotation instead of flipping the eye arch; geometric-normal checks
    # verify the Rodrigues rotation. The flag remains for backwards compatibility.
    do_rotate = "--rotate" in argv

    data, buffer, buffer_path = load(path)
    signature = {
        "drop": drop_original,
        "clearance": clearance,
        "rotate": do_rotate,
        "max_island": max_island,
        "open_scale": open_scale,
        "plane_mode": "two-sided",
    }
    if data.get("extras", {}).get("lx_eye_align") == signature:
        print("eye alignment already applied with the same parameters; nothing to do")
        return 0
    # The drop is a delta. Record the absolute target, not another accumulated offset, so rebuilding an
    # already processed file cannot move the eyes a second time.
    applied = float(data.get("extras", {}).get("lx_eye_drop", 0.0))
    drop = drop_original - applied
    if abs(drop) < 1e-9:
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
                    positions[i][2] += drop          # diagnostic depth offset; source Y is height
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
                # A two-sided eye card defines an undirected plane. Use the acute rotation to -N when the
                # directed normal would rotate by more than 90 degrees and turn the authored eye arch over.
                if angle > math.pi / 2:
                    angle -= math.pi
                if do_rotate:
                    print("  source normal %s target plane %s axis %s dot %.4f" % (
                        [round(v, 4) for v in island_normal], [round(v, 4) for v in plate_normal],
                        [round(v, 4) for v in normalise(axis)], dot))
                if do_rotate and axis_len > 1e-6 and abs(angle) > 1e-4:
                    rotate_about([positions[i] for i in members], centre, axis, angle)
                    for i in members:
                        n = normals[i]
                        rotated = [n[0], n[1], n[2]]
                        rotate_about([rotated], [0.0, 0.0, 0.0], axis, angle)
                        normals[i] = rotated
                    print("%-14s island n=%-3d rotated %.1f deg onto the two-sided plate plane" % (
                        name, len(members), math.degrees(angle)))

                # face01 authors each eye as five upper/lower vertex pairs. Expand only their separation,
                # preserving every pair midpoint, the eye width and the original texture. This is an explicit
                # readability correction requested by the owner, not a claim about the client's geometry.
                if len(members) == 10 and abs(open_scale - 1.0) > 1e-9:
                    ordered = sorted(members)
                    before = []
                    after = []
                    for a, b in zip(ordered[:5], ordered[5:]):
                        pa, pb = positions[a][:], positions[b][:]
                        before.append(math.sqrt(sum((pb[k] - pa[k]) ** 2 for k in range(3))))
                        midpoint = [(pa[k] + pb[k]) * 0.5 for k in range(3)]
                        for i, original in ((a, pa), (b, pb)):
                            positions[i] = [midpoint[k] + (original[k] - midpoint[k]) * open_scale
                                            for k in range(3)]
                        after.append(math.sqrt(sum((positions[b][k] - positions[a][k]) ** 2
                                                   for k in range(3))))
                    print("%-14s island n=10  opened %.2fx; pair mean %.1f -> %.1f mm" % (
                        name, open_scale, sum(before) / 5 * 1000, sum(after) / 5 * 1000))

                # Rigid translation only. Moving each vertex along a different nearest-vertex normal bends the
                # card after rotation (measured 2026-12-01: its geometric normal became +Z instead of the face
                # normal). One shared plate normal preserves the island's shape and orientation.
                offsets = []
                for i in members:
                    best = min(reference, key=lambda r: sum(
                        (positions[r][k] - positions[i][k]) ** 2 for k in range(3)))
                    q = positions[best]
                    offsets.append(sum((positions[i][k] - q[k]) * plate_normal[k] for k in range(3)))
                signed = sum(offsets) / len(offsets)
                for i in members:
                    for k in range(3):
                        positions[i][k] += plate_normal[k] * (clearance - signed)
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
    extras = data.setdefault("extras", {})
    extras["lx_eye_drop"] = drop_original
    extras["lx_eye_align"] = signature
    open(buffer_path, "wb").write(buffer)
    json.dump(data, open(path, "w", encoding="utf-8"), indent=1)
    print("placed %d vertices; wrote %s" % (moved, path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
