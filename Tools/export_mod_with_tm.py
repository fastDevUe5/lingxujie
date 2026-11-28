"""Export a .mod with each chunk's NODE_TM applied.

The client stores a per-chunk transform (rotation about an axis, position, scale, scale axis) in
NODE_TM; we previously threw it away, which is why baboo_04's ten patches stayed bunched at the
origin instead of forming a plant. `baboo_01/03` have identity transforms, so their output must not
change - that is the regression check.

    python Tools/export_mod_with_tm.py baboo_04 [--out name]
"""

import json
import math
import os
import sys

sys.path.insert(0, r"C:/Users/tk/Desktop/lingxujie/Tools")
import export_mod_gltf as ex  # noqa: E402

MOD = r"C:/Users/tk/Desktop/moxiang-study/resources/mod"
OUT = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/objects"


def rot_matrix(angle_deg, axis):
    ax = [float(v) for v in axis]
    length = math.sqrt(sum(v * v for v in ax))
    if length < 1e-6 or abs(angle_deg) < 1e-6:
        return None
    ax = [v / length for v in ax]
    a = math.radians(angle_deg)
    c, s = math.cos(a), math.sin(a)
    x, y, z = ax
    return [
        [c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
        [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
        [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)],
    ]


def apply_tm(obj):
    tm = list(obj.get("node_tm") or ())
    if len(tm) < 13:
        return obj, False
    angle, pos = tm[0], tm[1:4]
    rot_axis, scale = tm[4:7], tm[7:10]
    if max(abs(v) for v in pos) < 1e-6 and max(abs(s - 1.0) for s in scale) < 1e-6 \
            and abs(angle) < 1e-6:
        return obj, False
    rot = rot_matrix(angle, rot_axis)
    out = dict(obj)
    new_positions = []
    for p in obj["positions"]:
        x, y, z = p[0] * scale[0], p[1] * scale[1], p[2] * scale[2]
        if rot:
            x, y, z = (rot[0][0] * x + rot[0][1] * y + rot[0][2] * z,
                       rot[1][0] * x + rot[1][1] * y + rot[1][2] * z,
                       rot[2][0] * x + rot[2][1] * y + rot[2][2] * z)
        new_positions.append((x + pos[0], y + pos[1], z + pos[2]))
    out["positions"] = new_positions
    return out, True


def main():
    stem = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else stem + "_tm"
    path = os.path.join(MOD, stem + ".mod")
    materials = ex.parse_materials(path)
    objects = [o for o in ex.parse(path) if o["marker"] == ex.MESH_MARKER]
    applied = 0
    transformed = []
    for obj in objects:
        new_obj, changed = apply_tm(obj)
        transformed.append(new_obj)
        applied += 1 if changed else 0
    gltf, blob = ex.build_gltf(transformed, name, materials)
    target = os.path.join(OUT, name + ".gltf")
    open(os.path.splitext(target)[0] + ".bin", "wb").write(blob)
    gltf["buffers"][0]["uri"] = name + ".bin"
    json.dump(gltf, open(target, "w", encoding="utf-8"), indent=1)
    ex.write_sidecar(target, transformed, materials)
    xs = [p[0] for o in transformed for p in o["positions"]]
    ys = [p[1] for o in transformed for p in o["positions"]]
    zs = [p[2] for o in transformed for p in o["positions"]]
    print("%s: chunks %d, transforms applied %d" % (stem, len(transformed), applied))
    print("  bbox %.1f x %.1f x %.1f cm" % (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)))
    print("  wrote", target)


if __name__ == "__main__":
    main()
