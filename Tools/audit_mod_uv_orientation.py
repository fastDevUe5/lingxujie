"""Audit V orientation of every generated MOD-prop glTF, per primitive and material.

LXJ-584: a model may mix TIF leaf cards and TGA bark (17 baboo_01..04), so checking one UV set for
the whole mesh is not enough. For each glTF primitive this reads the UVs of the vertices actually
used by that primitive, finds the material's texture format from the fixed .mod record (or the
material name), and requires:

  TIF/TIFF -> v' = 1 - v      (TIF rows are bottom-up relative to the client .mod UVs)
  DDS/TGA/... -> raw (u, v)   (the client DDS loader does not flip rows)

Covered consumers: 103 props (static + animated), map-17 objects + scatter, 97 legacy objects
(static + animated) and the 94 animated cloak. STM architecture has separate per-slug/per-slot
pipelines and is intentionally outside this MOD audit.

    py Tools/audit_mod_uv_orientation.py
"""
import base64
import json
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAP_DIR = r"C:\Users\tk\Desktop\moxiang-study\extracted\Map"
sys.path.insert(0, os.path.join(ROOT, "Tools"))
import export_mod_anim_gltf as animated  # noqa: E402 - fixed MOD parser
import export_mod_gltf as static  # noqa: E402 - material table parser

TIF = (".tif", ".tiff")
FLAT = (".dds", ".tga", ".bmp", ".jpg", ".jpeg", ".png")
ROUND = 5
COMPONENT = {
    5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2),
    5125: ("I", 4), 5126: ("f", 4),
}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def key(u, v):
    return (round(float(u), ROUND), round(float(v), ROUND))


def texture_kind(value):
    name = str(value or "").replace("\\", "/")
    ext = os.path.splitext(os.path.basename(name))[1].lower()
    if ext in TIF:
        return "flip"
    if ext in FLAT:
        return "raw"
    return None


def mod_data(path):
    records = static.parse_materials(path)
    raw = set()
    for obj in animated.parse_mod(path):
        for u, v in obj.get("uvs") or []:
            raw.add(key(u, v))
    flipped = {(u, round(1.0 - v, ROUND)) for u, v in raw}
    by_stem = {}
    for record in records:
        for field in ("diffuse", "name"):
            value = record.get(field)
            kind = texture_kind(value)
            if kind is None:
                continue
            stem = os.path.splitext(os.path.basename(str(value).replace("\\", "/")))[0].lower()
            previous = by_stem.get(stem)
            if previous is not None and previous != kind:
                raise ValueError("same texture stem %r is both TIF and DDS/TGA" % stem)
            by_stem[stem] = kind
    return raw, flipped, by_stem


def read_accessor(doc, blob, index):
    accessor = doc["accessors"][index]
    view = doc["bufferViews"][accessor["bufferView"]]
    fmt, size = COMPONENT[accessor["componentType"]]
    ncomp = NCOMP[accessor["type"]]
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    stride = view.get("byteStride") or (size * ncomp)
    values = []
    for i in range(accessor["count"]):
        values.append(struct.unpack_from("<" + fmt * ncomp, blob, offset + i * stride))
    return values


def audit_file(label, gltf_path, mod_path):
    raw, flipped, by_stem = mod_data(mod_path)
    doc = json.load(open(gltf_path, encoding="utf-8"))
    blob = base64.b64decode(doc["buffers"][0]["uri"].split(",", 1)[1])
    materials = doc.get("materials") or []
    total = 0
    raw_prim = 0
    flip_prim = 0
    problems = []
    for mesh_index, mesh in enumerate(doc.get("meshes") or []):
        for prim_index, primitive in enumerate(mesh.get("primitives") or []):
            attributes = primitive.get("attributes") or {}
            if "TEXCOORD_0" not in attributes:
                problems.append("mesh %d prim %d has no TEXCOORD_0" % (mesh_index, prim_index))
                continue
            material_index = primitive.get("material", 0)
            material = materials[material_index] if 0 <= material_index < len(materials) else {}
            material_name = material.get("name", "")
            kind = texture_kind(material_name)
            if kind is None:
                stem = os.path.splitext(os.path.basename(str(material_name).replace("\\", "/")))[0].lower()
                kind = by_stem.get(stem)
            if kind is None:
                problems.append("mesh %d prim %d material %r has unknown texture format" % (
                    mesh_index, prim_index, material_name))
                continue
            uv = read_accessor(doc, blob, attributes["TEXCOORD_0"])
            if "indices" in primitive:
                indices = [row[0] for row in read_accessor(doc, blob, primitive["indices"])]
            else:
                indices = list(range(len(uv)))
            used = sorted(set(indices))
            if not used:
                problems.append("mesh %d prim %d uses no vertices" % (mesh_index, prim_index))
                continue
            actual = {key(uv[i][0], uv[i][1]) for i in used if 0 <= i < len(uv)}
            target = raw if kind == "raw" else flipped
            missing = actual - target
            total += 1
            raw_prim += 1 if kind == "raw" else 0
            flip_prim += 1 if kind == "flip" else 0
            if missing:
                problems.append(
                    "mesh %d prim %d mat %r expected %s: %d/%d UVs match" % (
                        mesh_index, prim_index, material_name, kind,
                        len(actual) - len(missing), len(actual)))
    ok = not problems
    print("%-34s %-7s prims=%-3d raw=%-3d flip=%-3d %s" % (
        label, "PASS" if ok else "FAIL", total, raw_prim, flip_prim, "ok" if ok else problems[0]))
    return ok, total, raw_prim, flip_prim, problems


def cases():
    out = []

    def add(label, gltf_rel, mod_name, base=None):
        gltf_path = gltf_rel if os.path.isabs(gltf_rel) else os.path.join(ROOT, gltf_rel)
        if base is not None:
            gltf_path = os.path.join(base, gltf_rel)
        out.append((label, gltf_path, os.path.join(MAP_DIR, mod_name)))

    p = json.load(open(os.path.join(ROOT, "Saved", "CharMakeProps", "plan.json"), encoding="utf-8"))
    for model in p.get("models") or []:
        add("103/%s/static" % model["name"], model["gltf"], model["name"] + ".mod")
    p = json.load(open(os.path.join(ROOT, "Saved", "CharMakePropAnim", "plan.json"), encoding="utf-8"))
    for model in p.get("models") or []:
        add("103/%s/anim" % model["name"], model["gltf"], model["name"] + ".mod")

    for plan_rel, base_rel, tag in (
            ("Saved/ReplicaMapObjects/17/objects_plan.json", "Saved/ReplicaMapObjects/17", "17/objects"),
            ("Saved/ReplicaMapScatter/17/scatter_plan.json", "Saved/ReplicaMapScatter/17", "17/scatter")):
        plan = json.load(open(os.path.join(ROOT, plan_rel), encoding="utf-8"))
        base = os.path.join(ROOT, base_rel)
        for model in plan.get("models") or []:
            add("%s/%s" % (tag, model["name"]), model["gltf"], model["mod"], base=base)

    p = json.load(open(os.path.join(ROOT, "Assets", "Map", "scene97", "97_objects_layout.json"),
                       encoding="utf-8"))
    for stem, model in (p.get("models") or {}).items():
        add("97/%s/static(old)" % stem, model["gltf"], stem + ".mod")
    p = json.load(open(os.path.join(ROOT, "Assets", "Map", "scene97", "97_anim_layout.json"),
                       encoding="utf-8"))
    for stem, model in (p.get("models") or {}).items():
        add("97/%s/anim(old)" % stem, model["gltf"], stem + ".mod")

    add("94/login_mang(old)", "Saved/LoginScene94/gltf/login_mang.gltf", "login_mang.mod")
    return out


def main():
    all_cases = cases()
    if not all_cases:
        print("MOD_UV_ORIENTATION: FAIL (no MOD prop cases)")
        return 2
    problems = 0
    totals = [0, 0, 0]
    for label, gltf_path, mod_path in all_cases:
        if not os.path.exists(gltf_path):
            print("%-34s FAIL missing %s" % (label, gltf_path))
            problems += 1
            continue
        if not os.path.exists(mod_path):
            print("%-34s FAIL missing %s" % (label, mod_path))
            problems += 1
            continue
        try:
            ok, total, raw, flip, details = audit_file(label, gltf_path, mod_path)
        except Exception as error:  # noqa: BLE001 - report and keep counting
            print("%-34s FAIL %s: %s" % (label, type(error).__name__, error))
            problems += 1
            continue
        problems += 0 if ok else 1
        totals[0] += total
        totals[1] += raw
        totals[2] += flip
    passed = len(all_cases) - problems
    print("MOD_UV_ORIENTATION: %s (%d/%d glTFs; primitives=%d raw=%d flip=%d; problems=%d)" % (
        "PASS" if problems == 0 else "FAIL", passed, len(all_cases),
        totals[0], totals[1], totals[2], problems))
    return problems


if __name__ == "__main__":
    raise SystemExit(main())
