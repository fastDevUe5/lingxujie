"""Find each model's real contact height: where most of its vertices sit.

The pivot is baked at the model's lowest vertex, but for grass and bamboo that lowest vertex is a
single drooping leaf tip. Unreal's Edit Pivot tool exists precisely to move the pivot to the surface
the mesh actually stands on. This measures that surface as the height where the vertex density peaks
(a few centimetre bin), so placement can use it instead of the extreme minimum.
"""

import collections
import os
import sys

sys.path.insert(0, r"C:/Users/tk/Desktop/lingxujie/Tools")
import export_mod_gltf as ex  # noqa: E402

MOD = r"C:/Users/tk/Desktop/moxiang-study/resources/mod"
BIN = 5.0  # centimetres


def contact_height(stem):
    path = os.path.join(MOD, stem + ".mod")
    if not os.path.exists(path):
        return None
    heights = []
    for obj in ex.parse(path):
        if obj["marker"] != ex.MESH_MARKER:
            continue
        for vertex in obj["positions"]:
            heights.append(vertex[1])
    if not heights:
        return None
    lowest = min(heights)
    highest = max(heights)
    bins = collections.Counter()
    for value in heights:
        bins[round((value - lowest) / BIN)] += 1
    # only consider the bottom 15% of the model: that is where a contact surface can be
    cutoff = (highest - lowest) * 0.15
    candidates = [(count, offset) for offset, count in bins.items() if offset * BIN <= cutoff]
    if not candidates:
        return lowest, lowest, 0.0
    count, offset = max(candidates)
    return lowest, lowest + offset * BIN, offset * BIN


def main():
    stems = ("baboo_01", "baboo_02", "baboo_03", "baboo_04",
             "basic_grass_01", "basic_grass_02", "basic_bush_01", "basic_bush_02",
             "basic_tree_01", "basic_tree_04")
    print("%-16s %10s %10s %10s" % ("model", "lowest", "contact", "offset"))
    for stem in stems:
        result = contact_height(stem)
        if result is None:
            print("%-16s missing" % stem)
            continue
        lowest, contact, offset = result
        print("%-16s %10.1f %10.1f %10.1f" % (stem, lowest, contact, offset))


if __name__ == "__main__":
    main()
