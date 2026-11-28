"""Assign each bamboo primitive the material its chunk semantics call for.

The face-group index orders differ per model (baboo_01/02 list branches first, baboo_04 lists
barks first), so a single forward/reverse rule cannot serve all four. This reads the source .mod,
classifies every chunk (name says bark/branch; the thin single cards are leaves), then rewrites the
glTF so leaf primitives point at an alpha-carrying branch material and stems at a bark material.

    python Tools/fix_bamboo_materials.py            # patch every baboo_*.gltf
    python Tools/fix_bamboo_materials.py --report    # only print the mapping
"""

import glob
import json
import os
import struct
import sys

STUDY = r"C:/Users/tk/Desktop/moxiang-study"
MOD = os.path.join(STUDY, "resources", "mod")
OBJ = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/objects"

sys.path.insert(0, r"C:/Users/tk/Desktop/lingxujie/Tools")
import export_mod_gltf as ex  # noqa: E402


def chunk_aspect(obj):
    xs = [p[0] for p in obj["positions"]]
    ys = [p[1] for p in obj["positions"]]
    zs = [p[2] for p in obj["positions"]]
    dims = sorted((max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)))
    small = max(dims[0], 1e-3)
    return dims[2] / small


def classify(obj):
    name = str(obj.get("name") or "").lower()
    if "bark" in name:
        return "bark"
    if "branch" in name:
        return "branch"
    # single cards: a long thin quad is a leaf blade, a stubby one is a culm patch
    return "branch" if chunk_aspect(obj) >= 2.5 else "bark"


def main():
    report = "--report" in sys.argv
    for mod_path in sorted(glob.glob(os.path.join(MOD, "baboo_*.mod"))):
        stem = os.path.splitext(os.path.basename(mod_path))[0]
        gltf_path = os.path.join(OBJ, stem + ".gltf")
        if not os.path.exists(gltf_path):
            print(stem, "no gltf")
            continue
        materials = ex.parse_materials(mod_path)
        has_alpha = [bool(m.get("opacity")) for m in materials]
        branch_slots = [i for i, a in enumerate(has_alpha) if a]
        bark_slots = [i for i, a in enumerate(has_alpha) if not a]
        gltf = json.load(open(gltf_path, encoding="utf-8"))
        # glTF materials are indexed in the same order as the .mod material table
        prims = [p for m in gltf["meshes"] for p in m["primitives"]]
        chunks = [o for o in ex.parse(mod_path) if o["marker"] == ex.MESH_MARKER]
        plan = []
        for chunk in chunks:
            kind = classify(chunk)
            for _ in chunk["groups"]:
                plan.append(kind)
        if len(plan) != len(prims):
            print("%-10s primitives %d != chunk groups %d, skipped" % (stem, len(prims), len(plan)))
            continue
        bi = ki = 0
        out = []
        for kind in plan:
            if kind == "branch" and branch_slots:
                slot = branch_slots[bi % len(branch_slots)]
                bi += 1
            elif bark_slots:
                slot = bark_slots[ki % len(bark_slots)]
                ki += 1
            else:
                slot = bi % max(1, len(branch_slots))
                bi += 1
            out.append(slot)
        if report:
            print(stem, "->", list(zip([c["name"] for c in chunks], plan, out))[:6])
            continue
        for prim, slot in zip(prims, out):
            prim["material"] = slot
        with open(gltf_path, "w", encoding="utf-8") as handle:
            json.dump(gltf, handle, indent=1)
        print("%-10s patched %d primitives (branch %d, bark %d)"
              % (stem, len(out), plan.count("branch"), plan.count("bark")))


if __name__ == "__main__":
    main()
