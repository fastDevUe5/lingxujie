"""Audit the V orientation of the 103 MOD prop glTFs against the client UVs.

LXJ-580/583: the .mod face-group material and UV data are fixed client data. This gate checks that
each generated glTF carries either raw (u, v) or v' = 1 - v according to the texture format:

* DDS/TGA textures use the top-left origin shared by glTF/Unreal -> MOD UVs are exported raw.
* TIF textures are stored bottom-up relative to the MOD UVs (build_character.py converts them with
  tif_to_png.convert(..., flip=True)) -> MOD UVs are exported with v' = 1 - v.

Per-model output lists the texture extension, expected orientation, coverage of raw and flipped
MOD UV keys, and PASS/FAIL. Exit code = number of problems.

    py Tools/audit_prop_uv_orientation.py
"""
import base64
import json
import os
import struct
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Tools"))
import export_mod_anim_gltf as animated  # noqa: E402 - verified MOD parser
import export_mod_gltf as static  # noqa: E402 - material table parser

MAP_DIR = r"C:\Users\tk\Desktop\moxiang-study\extracted\Map"
TIF = (".tif", ".tiff")
FLAT = (".dds", ".tga", ".bmp", ".jpg", ".jpeg", ".png")
ROUND = 5


def key(u, v):
    return (round(float(u), ROUND), round(float(v), ROUND))


def expected_orientation(records):
    kinds = {}
    for record in records or []:
        for field in ("diffuse", "name"):
            ext = os.path.splitext(str(record.get(field) or ""))[1].lower()
            if ext in TIF:
                kinds["flip"] = ext
            elif ext in FLAT:
                kinds["raw"] = ext
    if len(kinds) > 1:
        raise ValueError("mixed TIF and DDS/TGA textures in one MOD")
    return "flip" if "flip" in kinds else "raw", sorted(set(kinds.values()))


def mod_uv_keys(path):
    objects = animated.parse_mod(path)
    if not objects:
        raise ValueError("no objects in %s" % path)
    keys = set()
    for obj in objects:
        for u, v in obj.get("uvs") or []:
            keys.add(key(u, v))
    return keys


def gltf_uv_keys(path):
    doc = json.load(open(path, encoding="utf-8"))
    blob = base64.b64decode(doc["buffers"][0]["uri"].split(",", 1)[1])
    keys = set()
    for mesh in doc.get("meshes") or []:
        for primitive in mesh.get("primitives") or []:
            accessor_index = (primitive.get("attributes") or {}).get("TEXCOORD_0")
            if accessor_index is None:
                continue
            accessor = doc["accessors"][accessor_index]
            if accessor.get("componentType") != 5126 or accessor.get("type") != "VEC2":
                raise ValueError("unsupported TEXCOORD_0 accessor in %s" % path)
            view = doc["bufferViews"][accessor["bufferView"]]
            offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
            stride = view.get("byteStride", 8)
            for index in range(accessor["count"]):
                u, v = struct.unpack_from("<2f", blob, offset + index * stride)
                keys.add(key(u, v))
    return keys


def coverage(keys, reference):
    return len(keys & reference) / float(len(reference)) if reference else 0.0


def audit(label, gltf_path, mod_path):
    records = static.parse_materials(mod_path)
    expected, exts = expected_orientation(records)
    raw = mod_uv_keys(mod_path)
    flipped = {(u, round(1.0 - v, ROUND)) for u, v in raw}
    actual = gltf_uv_keys(os.path.join(ROOT, gltf_path))
    raw_cov = coverage(actual, raw)
    flip_cov = coverage(actual, flipped)
    ok = (raw_cov == 1.0) if expected == "raw" else (flip_cov == 1.0)
    problems = 0
    if not ok:
        problems = 1
    print("%-16s %-6s ext=%-8s expect=%-4s raw=%5.1f%% flip=%5.1f%%  %s" % (
        label, "static" if "CharMakeProps" in gltf_path else "anim", ",".join(exts), expected,
        raw_cov * 100.0, flip_cov * 100.0, "PASS" if ok else "FAIL"))
    return ok, expected


def main():
    checks = []
    for plan_path in ("Saved/CharMakeProps/plan.json", "Saved/CharMakePropAnim/plan.json"):
        full = os.path.join(ROOT, plan_path)
        if not os.path.exists(full):
            print("PROP_UV_ORIENTATION: FAIL missing %s" % plan_path)
            return 2
        plan = json.load(open(full, encoding="utf-8"))
        for model in plan.get("models") or []:
            checks.append((model["name"], model["gltf"], os.path.join(MAP_DIR, model["name"] + ".mod")))
    bad = 0
    raw_count = 0
    flip_count = 0
    for label, gltf_path, mod_path in checks:
        ok, expected = audit(label, gltf_path, mod_path)
        bad += 0 if ok else 1
        raw_count += 1 if expected == "raw" else 0
        flip_count += 1 if expected == "flip" else 0
    print("PROP_UV_ORIENTATION: %s (%d/%d glTFs; raw=%d flip=%d; problems=%d)" % (
        "PASS" if bad == 0 else "FAIL", len(checks) - bad, len(checks), raw_count, flip_count, bad))
    return bad


if __name__ == "__main__":
    raise SystemExit(main())
