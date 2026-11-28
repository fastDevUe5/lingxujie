"""Group overlapping map objects and drop any group that floats as a whole.

A single object is the wrong unit: a fence is a post plus a panel, and both can float together even
though the panel's base is lower than the post's. What matters is the group's lowest base. If that
lowest base sits above the terrain, the whole group is floating and every member should come down by
the same amount; groups that already touch the ground (lowest gap ~0) are left alone, which keeps
stacked structures such as brackets and roof tiles where they belong.

    python Tools/find_ground_groups.py
"""

import glob
import json
import os
import struct

STUDY = r"C:/Users/tk/Desktop/moxiang-study"
STM = os.path.join(STUDY, "stm_exact")
HFL = os.path.join(STUDY, "resources", "hfl", "17.hfl")
OUT = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/ground_fix.json"
GRID = 513
CELL = 100.0
MIN_GAP = 5.0
MAX_GAP = 400.0


def main():
    raw = open(HFL, "rb").read()
    heights = struct.unpack_from("<%df" % (GRID * GRID), raw, 112)

    def terrain(x, depth):
        col = min(GRID - 1, max(0, int(round(x / CELL))))
        row = min(GRID - 1, max(0, int(round(depth / CELL))))
        return heights[row * GRID + col]

    objects = []
    for path in sorted(glob.glob(os.path.join(STM, "17_*.obj"))):
        xs, ys, zs = [], [], []
        for line in open(path, encoding="utf-8", errors="replace"):
            if line.startswith("v "):
                a, b, c = (float(t) for t in line.split()[1:4])
                xs.append(a)
                ys.append(b)
                zs.append(c)
        if not xs:
            continue
        objects.append({
            "name": os.path.basename(path),
            "min_x": min(xs), "max_x": max(xs),
            "min_z": min(zs), "max_z": max(zs),
            "base": min(ys),
            "cx": (min(xs) + max(xs)) / 2.0,
            "cz": (min(zs) + max(zs)) / 2.0,
        })

    parent = list(range(len(objects)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb

    for i, a in enumerate(objects):
        for j in range(i + 1, len(objects)):
            b = objects[j]
            if (a["min_x"] < b["max_x"] and a["max_x"] > b["min_x"]
                    and a["min_z"] < b["max_z"] and a["max_z"] > b["min_z"]):
                union(i, j)

    groups = {}
    for index in range(len(objects)):
        groups.setdefault(find(index), []).append(index)

    fix = {}
    group_count = 0
    for members in groups.values():
        lowest = min(objects[m]["base"] for m in members)
        centre = objects[members[0]]
        gap = lowest - terrain(centre["cx"], centre["cz"])
        if not (MIN_GAP < gap < MAX_GAP):
            continue
        group_count += 1
        for m in members:
            fix[objects[m]["name"]] = round(gap, 2)

    json.dump({"objects": [{"name": k, "drop_cm": v} for k, v in sorted(fix.items())]},
              open(OUT, "w"), indent=1)
    print("objects: %d, groups: %d" % (len(objects), len(groups)))
    print("groups that float as a whole: %d, objects affected: %d" % (group_count, len(fix)))
    for name, drop in list(sorted(fix.items()))[:10]:
        print("   %-14s drop %6.1f cm" % (name, drop))
    for probe in ("17_0613.obj", "17_0614.obj", "17_0638.obj", "17_0639.obj"):
        print("   %s -> %s" % (probe, fix.get(probe, "not moved")))


main()
