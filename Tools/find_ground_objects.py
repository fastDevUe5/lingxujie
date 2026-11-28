"""Find the objects that should sit on the ground but float above it.

The client decides per object whether the height field overrides its y
(`GXOBJECT_CREATE_TYPE_APPLY_HFIELD`). Static-model objects carry no such flag, so this reproduces
the intent geometrically: an object is "bottom of a stack" when nothing else overlaps it in XZ and
sits lower. Those are the ones that should touch the terrain; everything above them is structure.

    python Tools/find_ground_objects.py
"""

import glob
import json
import math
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
BELOW_MARGIN = 20.0


def load_heights():
    raw = open(HFL, "rb").read()
    return struct.unpack_from("<%df" % (GRID * GRID), raw, 112)


def main():
    heights = load_heights()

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

    fix = []
    for index, obj in enumerate(objects):
        gap = obj["base"] - terrain(obj["cx"], obj["cz"])
        if not (MIN_GAP < gap < MAX_GAP):
            continue
        blocked = False
        for other_index, other in enumerate(objects):
            if other_index == index:
                continue
            overlaps = (other["min_x"] < obj["max_x"] and other["max_x"] > obj["min_x"]
                        and other["min_z"] < obj["max_z"] and other["max_z"] > obj["min_z"])
            if overlaps and other["base"] < obj["base"] - BELOW_MARGIN:
                blocked = True  # something sits below it: it is structure, not a base
                break
        if blocked:
            continue
        fix.append({"name": obj["name"], "drop_cm": round(gap, 2)})

    json.dump({"objects": fix}, open(OUT, "w"), indent=1)
    print("objects scanned: %d" % len(objects))
    print("objects that should sit on the ground: %d" % len(fix))
    for item in fix[:10]:
        print("   %-14s drop %6.1f cm" % (item["name"], item["drop_cm"]))


main()
