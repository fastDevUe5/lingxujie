"""Data side of LXJ-504: the fixed client's 103 exterior login props -> glTF + placement plan.

Inputs (read-only, SHA-256 frozen below):
  * moxiang-study/extracted/Map/103.map        (36 GX_OBJECT rows: `login_flower*`, `login_tree00`,
                                                 `login_light00`, `20_horse_01/02`)
  * moxiang-study/extracted/Map/<stem>.mod     (8 unique models)

Outputs (not versioned):
  * Saved/CharMakeProps/gltf/<stem>.gltf       8 static glTF 2.0 meshes (materials deduped by texture)
  * Saved/CharMakeProps/plan.json              models / material_assets / placements (36 actors)
  * Saved/CharMakeProps/ledger.json            input hashes, gltf hashes, plan hash

Pure Python (no unreal):
    py Tools/prepare_103_props.py            # write gltf + plan + ledger
    py Tools/prepare_103_props.py --verify   # recompute and compare with what is on disk

Conventions (from Docs/MAP-OBJECTS-17.md, measured on map 17):
  * MOD exporter mirrors X (glTF = (-clientX, clientHeight, clientZ)); after UE's glTF import
    (x,y,z) -> UE (x,z,y) the local model is (-clientX, clientZ, clientY).  The fixed Executive
    applies the client axis+angle rotation as row-vector S*R*T (standard Rodrigues matrix rows),
    so solving cos(yaw) = -cos(angle), sin(yaw) = sin(angle) gives actor yaw =
    (180 - deg(angle)) % 360 (LXJ-534 / L114; the old deg(angle) + 180 only matched at angle 0).
  * `rotation_4` is axis + angle in radians, axis is (0, 1, 0) for all 36 rows.
  * Client coordinates are (X, Y up, Z).  UE location = (x, -z, y); UE local axes after the MOD
    import are (x=-clientX, y=clientZ, z=clientY), so the non-uniform client scale (sx, sy_up, sz)
    maps to actor scale (sx, sz, sy).  (Map 17 only had uniform scales, so its scale=scale_3 order
    did not show this.)
  * flags: 0x2 EFFECT -> cast_shadow=false (map 17 rule); 0x4 APPLY_HFIELD -> z = HFL(x, z).
    103.hfl is flat (all heights 0) and the z values agree either way; the plan records both.
  * login props keep their own local origin (bake_base=False): `login_tree00` and `login_light00`
    are centred on their origin and placed at y 620 / 750; baking the lowest vertex to the origin
    would raise/shift them ~8-9 m.
"""
import base64
import hashlib
import json
import math
import os
import re
import struct
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESEARCH_ROOT = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")
MAP_DIR = os.path.join(RESEARCH_ROOT, "extracted", "Map")
OUT_DIR = os.path.join(PROJECT, "Saved", "CharMakeProps")
GLTF_DIR = os.path.join(OUT_DIR, "gltf")
PLAN = os.path.join(OUT_DIR, "plan.json")
LEDGER = os.path.join(OUT_DIR, "ledger.json")

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

ASSET_DIR = "/Game/Moxiang"
TEXTURE_ASSET_DIR = "/Game/Replica/Textures/Map"
MASTER_OPAQUE = "/Game/Moxiang/M_Moxiang_Building"
MASTER_MASKED = "/Game/Moxiang/M_Moxiang_Building_Masked"
PROP_MESH_PREFIX = "SM_LZ_103_PROP_"
PROP_MIC_PREFIX = "M_LZ_103_PROP_"
PROP_LABEL_PREFIX = "MX_LZ_103_PROP_"
PROP_YAW_BASE_DEG = 180.0

INPUT_SHA256 = {
    "103.map": "dd71cb72fc44b202ad341f7565cc09fb4cd06ce7690b6c8ccb49a7de856aa4ab",
    "login_flower00.mod": "c4144fa1d73680afc2eefe2a65894de2a299f3c9a7b7fa8d49bb41d2b56123bc",
    "login_flower01.mod": "68002fcef8293aafa8a261b04b4e069f773a91473cd5eabfc5a72b2a61d4ce52",
    "login_flower02.mod": "75bdb897322844225903e30084da3db447eff412f8f4a25c83fd89fc93e96936",
    "login_flower03.mod": "a7619621db91e8225654de692414dff09543495b3ecd6a62c7723a5c566d392e",
    "login_tree00.mod": "1eb3d602800be72298cebc7c5808683612da472edb28c73c2edaee49705ef4f3",
    "login_light00.mod": "ae8fc6723d4e15eb469e4e9472ad8867225afbaac045e2402d0bcd30a2fcc6e6",
    "20_horse_01.mod": "be413e062ab7146e655934a9dfca48470b552e2581e829e2c5be4e11c3328a08",
    "20_horse_02.mod": "a57292716f45b7ac976460268223189b53bdf92ac4530f1f2f0e409f7ea1bdaf",
}
MODELS = ("login_flower00", "login_flower01", "login_flower02", "login_flower03",
          "login_tree00", "login_light00", "20_horse_01", "20_horse_02")
EXPECTED_PLACEMENTS = {
    "login_flower03": 25, "login_flower01": 4, "login_flower00": 2, "login_tree00": 1,
    "login_light00": 1, "login_flower02": 1, "20_horse_01": 1, "20_horse_02": 1,
}
EXPECTED_OPTIONS = 36
INTERCHANGE_INVALID = "\"' ,/.:|&!~\n\r\t@#(){}[]=;^%$`"


def sanitize_interchange_name(name):
    return "".join("_" if ch in INTERCHANGE_INVALID else ch for ch in str(name)) or "Null"


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def pretty(value):
    return json.dumps(value, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_map_objects(raw):
    """Parse 103.map's GX_OBJECT section (`103.map` has no GX_ZONE/GX_TRIGGER sections)."""
    text = raw.decode("cp949", errors="strict")
    sections = {}
    current = None
    header = re.compile(r"^GX_([A-Z_]+)(?:\s+(\d+))?\s*$")
    for line_number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if current is None:
            match = header.match(stripped)
            if match:
                name = match.group(1)
                current = {"name": name,
                           "declared": int(match.group(2)) if match.group(2) is not None else None,
                           "lines": []}
                sections[name] = current
                continue
            if stripped and stripped not in ("{", "}"):
                raise ValueError("unexpected MAP line %d: %r" % (line_number, stripped))
        else:
            if stripped == "{":
                continue
            if stripped == "}":
                current = None
                continue
            if stripped:
                current["lines"].append((line_number, stripped))
    if current is not None:
        raise ValueError("unterminated MAP section %s" % current["name"])
    obj = sections.get("OBJECT")
    if obj is None:
        raise ValueError("103.map has no GX_OBJECT section")
    if obj["declared"] != len(obj["lines"]):
        raise ValueError("GX_OBJECT declared %s but has %d rows" % (obj["declared"], len(obj["lines"])))
    objects = []
    for line_number, line in obj["lines"]:
        tokens = line.split()
        if len(tokens) != 13:
            raise ValueError("GX_OBJECT line %d has %d tokens" % (line_number, len(tokens)))
        objects.append({
            "line": line_number,
            "source_name": tokens[0],
            "id": int(tokens[1]),
            "scale_3": [float(value) for value in tokens[2:5]],
            "translation_3": [float(value) for value in tokens[5:8]],
            "rotation_4": [float(value) for value in tokens[8:12]],
            "flags": int(tokens[12], 16),
        })
    metadata = {}
    for _, line in sections.get("METADATA", {}).get("lines", []):
        parts = line.split()
        if len(parts) == 4 and parts[0] in ("BOX_MAX", "BOX_MIN"):
            metadata[parts[0]] = [float(value) for value in parts[1:]]
    return objects, metadata


def _exporter():
    import export_mod_gltf  # noqa: E402 - pure Python verified MOD layout
    return export_mod_gltf


def parse_mod_objects(path):
    """Static parser first; skinned/modern tail-overrun files fall back to the guarded anim parser."""
    E = _exporter()
    try:
        return E.parse(path)
    except struct.error:
        import export_mod_anim_gltf as A  # noqa: E402
        parsed = A.parse_mod(path)
        objects = []
        for item in parsed:
            marker = E.MESH_MARKER if item["marker"] == A.MOD_MESH_MARKER else E.BONE_MARKER
            entry = {
                "marker": marker,
                "index": item["index"],
                "parent": item["parent"],
                "name": item["name"],
                "node_tm": item["node_tm"],
                "node_matrix": item.get("node_matrix"),
            }
            if item["marker"] == A.MOD_MESH_MARKER:
                triangles = []
                groups = []
                for group in item.get("groups", []):
                    start = len(triangles)
                    triangles.extend(group["triangles"])
                    groups.append((group["material"], start, len(group["triangles"])))
                entry.update({
                    "vertex_num": item["vertex_num"],
                    "positions": item["positions"],
                    "uvs": item["uvs"],
                    "triangles": triangles,
                    "groups": groups,
                    "influence_starts": item.get("influence_starts", []),
                    "bone_records": item.get("bone_records", []),
                    "normals": item.get("normals", []),
                })
            objects.append(entry)
        return objects


def material_metadata(path):
    """Per-record material metadata, keyed by the exact glTF material name build_gltf writes."""
    E = _exporter()
    records = E.parse_materials(path)
    by_name = {}
    entries = []
    for record in records:
        diffuse = (record.get("diffuse") or "").strip()
        opacity = (record.get("opacity") or "").strip()
        chosen = diffuse or opacity
        if not chosen:
            raise ValueError("%s has a material without diffuse/opacity texture" % path)
        gltf_name = record.get("diffuse") or record.get("name") or "material"
        texture_stem_raw, ext = os.path.splitext(os.path.basename(chosen.replace("\\", "/")))
        ext = ext.lstrip(".").lower()
        key = texture_stem_raw.lower()
        # Fixed client CTextureManager tries DDS then TGA for .tga/.TGA material names, and loads
        # .tif directly (no DDS fallback; LXJ-482/483). The /Game/Replica/Textures/Map asset is
        # named after the payload extension that actually exists.
        if ext == "tga":
            resolved_ext = "dds" if os.path.exists(os.path.join(MAP_DIR, texture_stem_raw + ".dds")) else "tga"
        else:
            resolved_ext = ext
        entry = {
            "gltf_material_name": gltf_name,
            "slot_name": sanitize_interchange_name(gltf_name),
            "source_texture": chosen,
            "texture_stem": key,
            "texture_asset": "%s/%s__%s" % (TEXTURE_ASSET_DIR,
                                            sanitize_interchange_name(texture_stem_raw), resolved_ext),
            "masked": bool(opacity),
            "mic_name": PROP_MIC_PREFIX + sanitize_interchange_name(texture_stem_raw).upper(),
            "mic_asset": "%s/%s%s" % (ASSET_DIR, PROP_MIC_PREFIX,
                                      sanitize_interchange_name(texture_stem_raw).upper()),
        }
        if key in by_name and by_name[key] != entry:
            raise ValueError("conflicting metadata for texture %s in %s" % (key, path))
        by_name[key] = entry
        entries.append(entry)
    return records, entries


def unique_materials(entries):
    seen = {}
    ordered = []
    for entry in entries:
        if entry["texture_stem"] not in seen:
            seen[entry["texture_stem"]] = entry
            ordered.append(entry)
    return ordered


def needs_tif_v_flip(records):
    """Whether this MOD's textures need the V flip that the TIF row order requires.

    LXJ-583: client .dds/.tga textures use the top-left origin shared by glTF/Unreal, so their
    MOD UVs must be exported as-is. TIF textures are stored bottom-up relative to those UVs
    (build_character.py converts them with tif_to_png.convert(..., flip=True)), so a model that
    samples TIF textures keeps the historical v' = 1 - v. The 103 set has both kinds: horses and
    flowers use DDS/TGA (raw), tree and light use TIF (flip). Mixed material sets would need a
    per-texture path and are rejected instead of silently sampling one of them upside down.
    """
    kinds = set()
    tif = (".tif", ".tiff")
    flat = (".dds", ".tga", ".bmp", ".jpg", ".jpeg", ".png")
    for record in records or []:
        for field in ("diffuse", "name"):
            ext = os.path.splitext(str(record.get(field) or ""))[1].lower()
            if ext in tif:
                kinds.add("flip")
            elif ext in flat:
                kinds.add("raw")
    if len(kinds) > 1:
        raise ValueError("mixed TIF and DDS/TGA textures in one MOD; per-material V handling unsupported")
    return "flip" in kinds


def convert_model(stem, records, entries):
    E = _exporter()
    source = os.path.join(MAP_DIR, stem + ".mod")
    objects = parse_mod_objects(source)
    # LXJ-583: DDS/TGA .mod UVs are already top-left-origin and must not be flipped; TIF rows
    # are bottom-up relative to the MOD UVs, so those models keep the V flip.
    gltf, blob = E.build_gltf(objects, stem, records, bake_base=False,
                              flip_v=needs_tif_v_flip(records))
    # Collapse duplicate material slots (MOD tables repeat the same texture once per chunk).
    name_to_key = {entry["gltf_material_name"]: entry["texture_stem"] for entry in entries}
    old_materials = gltf.get("materials", [])
    new_materials = []
    index_of_key = {}
    remap = {}
    for index, material in enumerate(old_materials):
        key = name_to_key.get(material.get("name"), str(material.get("name", "")).lower())
        if key not in index_of_key:
            index_of_key[key] = len(new_materials)
            new_materials.append(dict(material))
        remap[index] = index_of_key[key]
    for mesh in gltf.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            if "material" in primitive:
                primitive["material"] = remap[primitive["material"]]
    gltf["materials"] = new_materials
    gltf["buffers"][0]["uri"] = "data:application/octet-stream;base64," \
        + base64.b64encode(blob).decode("ascii")
    encoded = json.dumps(gltf, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    primitives = gltf["meshes"][0]["primitives"]
    position_accessors = sorted({item["attributes"]["POSITION"] for item in primitives})
    vertices = sum(gltf["accessors"][item["attributes"]["POSITION"]]["count"]
                   for item in primitives)
    triangles = sum(gltf["accessors"][item["indices"]]["count"] // 3 for item in primitives)
    lows = [min(gltf["accessors"][index]["min"][axis] for index in position_accessors)
            for axis in range(3)]
    highs = [max(gltf["accessors"][index]["max"][axis] for index in position_accessors)
             for axis in range(3)]
    textures = unique_materials(entries)
    stats = {
        "name": stem,
        "gltf": "Saved/CharMakeProps/gltf/%s.gltf" % stem,
        "gltf_sha256": hashlib.sha256(encoded).hexdigest(),
        "bytes": len(encoded),
        "vertices": vertices,
        "triangles": triangles,
        "primitive_count": len(primitives),
        "material_names": [item["name"] for item in new_materials],
        "materials": textures,
        "bounds_min_m": [round(value, 6) for value in lows],
        "bounds_max_m": [round(value, 6) for value in highs],
        "mesh_asset": "%s/%s%s" % (ASSET_DIR, PROP_MESH_PREFIX, stem.upper()),
    }
    return stats, encoded


def build_plan():
    hashes = {}
    for name, expected in INPUT_SHA256.items():
        path = os.path.join(MAP_DIR, name)
        actual = sha256_file(path) if os.path.exists(path) else None
        if actual != expected:
            raise ValueError("input hash mismatch for %s: %s != %s" % (name, actual, expected))
        hashes[name] = actual
    raw_map = open(os.path.join(MAP_DIR, "103.map"), "rb").read()
    objects, metadata = parse_map_objects(raw_map)
    if len(objects) != EXPECTED_OPTIONS:
        raise ValueError("expected %d GX_OBJECT rows, got %d" % (EXPECTED_OPTIONS, len(objects)))
    counts = {stem: 0 for stem in MODELS}
    placements = []
    for row in objects:
        stem = os.path.splitext(row["source_name"])[0].lower()
        if stem not in EXPECTED_PLACEMENTS:
            raise ValueError("unexpected 103 object %r at line %d" % (row["source_name"], row["line"]))
        counts[stem] += 1
        axis = row["rotation_4"][:3]
        if any(abs(a - b) > 1e-6 for a, b in zip(axis, (0.0, 1.0, 0.0))):
            raise ValueError("unexpected rotation axis %r for %s" % (axis, row["source_name"]))
        angle = float(row["rotation_4"][3])
        x, height, z = row["translation_3"]
        sx, sy, sz = row["scale_3"]
        client_yaw = math.degrees(angle)
        actor_yaw = (PROP_YAW_BASE_DEG - client_yaw) % 360.0
        flags = row["flags"]
        apply_hfield = bool(flags & 0x4)
        placements.append({
            "label": "%s%s_%02d" % (PROP_LABEL_PREFIX, stem.upper(), row["line"]),
            "model": stem,
            "source_name": row["source_name"],
            "source_line": row["line"],
            "location": [round(x, 4), round(-z, 4), round(height, 4)],
            "rotation": [0.0, 0.0, round(actor_yaw, 4)],
            "scale": [round(sx, 4), round(sz, 4), round(sy, 4)],
            "client_translation": row["translation_3"],
            "client_scale": row["scale_3"],
            "client_rotation": row["rotation_4"],
            "research_yaw_deg": round(client_yaw, 4),
            "yaw_formula": "180 - deg(angle)",
            "flags": flags,
            "apply_hfield": apply_hfield,
            "hfl_cm": 0.0,
            "cast_shadow": not bool(flags & 0x2),
            "mesh_asset": "%s/%s%s" % (ASSET_DIR, PROP_MESH_PREFIX, stem.upper()),
            "rotation_rule": "actor yaw = (180 - deg(angle)) % 360 (MOD X mirror, row-vector S*R*T)",
        })
    for stem, expected in EXPECTED_PLACEMENTS.items():
        if counts[stem] != expected:
            raise ValueError("%s count %d != expected %d" % (stem, counts[stem], expected))

    models = []
    gltf_files = {}
    material_assets = {}
    for stem in MODELS:
        mod_path = os.path.join(MAP_DIR, stem + ".mod")
        records, entries = material_metadata(mod_path)
        stats, encoded = convert_model(stem, records, entries)
        models.append(stats)
        gltf_files[stem] = encoded
        for entry in stats["materials"]:
            asset = {
                "name": entry["mic_name"],
                "asset": entry["mic_asset"],
                "master": MASTER_MASKED if entry["masked"] else MASTER_OPAQUE,
                "texture_asset": entry["texture_asset"],
                "masked": entry["masked"],
                "source_texture": entry["source_texture"],
            }
            old = material_assets.get(entry["texture_stem"])
            if old is not None and old != asset:
                raise ValueError("material asset conflict for %s" % entry["texture_stem"])
            material_assets[entry["texture_stem"]] = asset

    plan = {
        "map": "103",
        "note": "generated by Tools/prepare_103_props.py from the fixed client 103.map + MOD files; do not hand edit",
        "input_hashes": hashes,
        "metadata": metadata,
        "models": models,
        "material_assets": [material_assets[key] for key in sorted(material_assets)],
        "placements": placements,
        "counts": counts,
    }
    return plan, gltf_files


def write_plan(plan, gltf_files):
    os.makedirs(GLTF_DIR, exist_ok=True)
    gltf_hashes = {}
    for stem, encoded in gltf_files.items():
        path = os.path.join(GLTF_DIR, stem + ".gltf")
        with open(path, "wb") as handle:
            handle.write(encoded)
        gltf_hashes[stem] = hashlib.sha256(encoded).hexdigest()
    plan_text = pretty(plan)
    with open(PLAN, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(plan_text)
    ledger = {
        "plan_path": "Saved/CharMakeProps/plan.json",
        "plan_sha256": hashlib.sha256(plan_text.encode("utf-8")).hexdigest(),
        "gltf_sha256": gltf_hashes,
        "counts": plan["counts"],
    }
    with open(LEDGER, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(pretty(ledger))
    return ledger


def verify():
    problems = []
    plan, gltf_files = build_plan()
    if not os.path.exists(PLAN):
        problems.append("missing %s" % PLAN)
    else:
        current = open(PLAN, "rb").read()
        expected = pretty(plan).encode("utf-8")
        if current != expected:
            problems.append("plan.json differs from recomputation")
    for stem, encoded in gltf_files.items():
        path = os.path.join(GLTF_DIR, stem + ".gltf")
        if not os.path.exists(path):
            problems.append("missing %s" % path)
        elif open(path, "rb").read() != encoded:
            problems.append("gltf differs: %s" % path)
    if not os.path.exists(LEDGER):
        problems.append("missing %s" % LEDGER)
    else:
        ledger = json.loads(open(LEDGER, encoding="utf-8").read())
        expected_plan_sha = hashlib.sha256(pretty(plan).encode("utf-8")).hexdigest()
        if ledger.get("plan_sha256") != expected_plan_sha:
            problems.append("ledger plan_sha256 differs")
        for stem, encoded in gltf_files.items():
            if ledger.get("gltf_sha256", {}).get(stem) != hashlib.sha256(encoded).hexdigest():
                problems.append("ledger gltf hash differs: %s" % stem)
    if problems:
        for problem in problems:
            print("PROPS_PLAN_PROBLEM:", problem)
        print("PROPS_PLAN: FAIL problems=%d" % len(problems))
        return 1
    print("PROPS_PLAN: PASS models=%d materials=%d placements=%d"
          % (len(plan["models"]), len(plan["material_assets"]), len(plan["placements"])))
    return 0


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--verify" in argv:
        return verify()
    plan, gltf_files = build_plan()
    ledger = write_plan(plan, gltf_files)
    for model in plan["models"]:
        textures = ", ".join("%s%s" % (item["texture_stem"], "*" if item["masked"] else "")
                             for item in model["materials"])
        print("%-16s verts=%4d tris=%4d prims=%2d  %s" % (
            model["name"], model["vertices"], model["triangles"], model["primitive_count"], textures))
    for asset in plan["material_assets"]:
        print("%-30s <- %s (%s)" % (
            asset["name"], asset["texture_asset"], "masked" if asset["masked"] else "opaque"))
    print("placements: %d  %s" % (len(plan["placements"]), " ".join(
        "%s=%d" % (stem, count) for stem, count in sorted(plan["counts"].items()))))
    first = plan["placements"][0]
    print("first placement: %s loc=%s yaw=%.2f scale=%s" % (
        first["label"], first["location"], first["rotation"][2], first["scale"]))
    print("wrote %s" % PLAN)
    print("PROPS_PLAN: WROTE plan_sha256=%s gltfs=%d" % (ledger["plan_sha256"], len(gltf_files)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
