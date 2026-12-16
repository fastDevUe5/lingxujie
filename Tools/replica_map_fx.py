"""LXJ-471 map_rebuild: 12 CHR effects (10 fire + 2 smoke) -> official Material/MIC/StaticMesh cards -> 32 actors.

Data side (fixed payload): research extracted/Map/{fire,titan_smoke}.{chr,mod,anm}, 17.hfl, the
LXJ-465 map_objects.jsonl and the LXJ-454 texture asset ledger.  The four Map_17_* scatter MODs are
read and recorded (chunks/bounds/scale) but NOT placed: their scatter semantics are not proven.

Pure Python:
    py Tools/replica_map_fx.py --verify-inputs
    py Tools/replica_map_fx.py --convert
    py Tools/replica_map_fx.py --verify

Inside the running GUI editor (Saved/ReplicaMapFx/17/command.json):
    {"mode":"build"}    build 2 materials + 3 MICs + 2 card meshes + 32 actors, save the level
    {"mode":"verify"}   read the 7 assets and 32 actors back

The effect is a sprite-sheet card (the client's fire.mod / titan_smoke.mod are 4/8-vertex quads), so
the official UE path used here is UMaterial (Time-driven UV flipbook) on a StaticMesh card; the
visual numbers follow the previously accepted Tools/build_fx.py (owner removed its Niagara attempt).
"""
import base64
import hashlib
import json
import math
import os
import re
import struct
import sys

try:
    import unreal
except ImportError:
    unreal = None

if unreal is not None:
    PROJECT = os.path.abspath(unreal.Paths.project_dir())
else:
    PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESEARCH_ROOT = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")
MAP_ID = "17"
DATA_ROOT = os.path.join(PROJECT, "Saved", "ReplicaMap", MAP_ID)
TEXTURE_ASSETS = os.path.join(PROJECT, "Saved", "ReplicaTexture", "assets.jsonl")
LOCAL_ROOT = os.path.join(PROJECT, "Saved", "ReplicaMapFx", MAP_ID)
GLTF_DIR = os.path.join(LOCAL_ROOT, "gltf")
PLAN = os.path.join(LOCAL_ROOT, "fx_plan.json")
LEDGER = os.path.join(LOCAL_ROOT, "ledger.json")
CONVERSION = os.path.join(LOCAL_ROOT, "conversion.json")
BUILD_LEDGER = os.path.join(LOCAL_ROOT, "build.json")
VERIFY_LEDGER = os.path.join(LOCAL_ROOT, "verify.json")
MESH_LEDGER = os.path.join(LOCAL_ROOT, "mesh_imports.json")
COMMAND = os.path.join(LOCAL_ROOT, "command.json")
LEVEL_PATH = "/Game/Maps/L_ReplicaMap17"
FX_DIR = "/Game/Replica/Map/17_Objects/FX"
MAT_FIRE = FX_DIR + "/M_Map17_Fire"
MAT_SMOKE = FX_DIR + "/M_Map17_Smoke"
MESH_FIRE = FX_DIR + "/SM_Map17_FireCard"
MESH_SMOKE = FX_DIR + "/SM_Map17_SmokeCard"
MIC_PREFIX = FX_DIR + "/MI_Map17_Fire_Card"
TEX_FIRE = "/Game/Replica/Textures/Map/skull_flame01__dds"
TEX_SMOKE = "/Game/Replica/Textures/Map/smoke__dds"
FIRE_LABEL_PREFIX = "MX_FLAME_"
SMOKE_LABEL_PREFIX = "MX_SMOKE_"
# LXJ-472 world-baked vegetation actors also live in L_ReplicaMap17; they are not owned by this
# tool but count toward the level total/class contract.
SCATTER_LABEL_PREFIX = "MX_SCATTER_"
SCATTER_MESH_DIR = "/Game/Replica/Map/17_Objects/Scatter/Meshes"

INPUTS = {
    "fire.chr": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "fire.chr"),
                 "fb371102d009a6d585b34f6705e61b9669ef915977c82a1b6b50e6664635f3fd"),
    "fire.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "fire.mod"),
                 "1f49b1726f2c6f7e48fa651f502814698c240993b3f32b006ca4a80bbc973063"),
    "fire.anm": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "fire.anm"),
                 "ba02223b39f099cb771afd93489c776a6c514fe30f823dad5965e715b7665b8c"),
    "titan_smoke.chr": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "titan_smoke.chr"),
                        "64674a5e3a1254be9453ea6d20dabea1e5efc5f6d4e802e5e9cc1e484ac8d8ac"),
    "titan_smoke.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "titan_smoke.mod"),
                        "78ea847bdbdf34d24d6bee79c1e46e983cc5d22296cc545e73de11ae4711ff1c"),
    "titan_smoke.anm": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "titan_smoke.anm"),
                        "ccbafd526306828c36c02e27fd59f3e6f5bd19f3e32500c5a48a15fcca9f9cab"),
    "17.hfl": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "17.hfl"),
               "2cd9795b1d85715c1c68461b13347ab720c73793b12a41dc78d3cb07a415e5b8"),
    "map_objects.jsonl": (os.path.join(DATA_ROOT, "map_objects.jsonl"),
                          "ceb0d99769820b15bf47f28448bf5db544c5ba458f7cee15024af61428127bb9"),
    "texture_assets.jsonl": (TEXTURE_ASSETS,
                             "d5db9fa13ecb0442af369e57ec6b1f7bc611430f4195695afeb65219df7aaabd"),
    "map_17_greenbush.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "map_17_greenbush.mod"),
                             "7cc12f3f644d5622bf18d3e670042a5f8451c847302acb0a265f4d6214929aca"),
    "map_17_greentree.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "map_17_greentree.mod"),
                             "4a9b9c61f6675ac967c26af5e6715cb16aae3611d57f665977c74b3a14d3f63f"),
    "map_17_redbush.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "map_17_redbush.mod"),
                           "9d88eb116dba150e640dff2d050f39a7299fdcc1ea0fb7d1bb4944458a57dae0"),
    "map_17_redtree.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "map_17_redtree.mod"),
                           "cadf0296317382e0eb4be05d9cabf9ac06c0842b6e5912506b584d1056419583"),
}

VISUAL = {
    "fire": {
        "sheet_cols": 4, "sheet_rows": 2, "fps": 30.0, "emissive": 1.6,
        "bottom_fade": 0.06, "lift_cm": -18.0, "card_yaw_step": 60.0,
        "card_scales": [1.0, 1.06, 1.12], "phases": [0.0, 0.37, 0.71],
        "label_prefix": FIRE_LABEL_PREFIX, "material": MAT_FIRE, "mesh": MESH_FIRE,
    },
    "smoke": {
        "sheet_cols": 8, "sheet_rows": 4, "fps": 6.0, "opacity": 6.0, "emissive": 0.5,
        "rgb_weights": [0.30, 0.60, 0.10], "card_scale": 1.3, "source_cm": 100.0,
        "sheet_empty_bottom": 0.26, "lift_cm": 0.0,
        "label_prefix": SMOKE_LABEL_PREFIX, "material": MAT_SMOKE, "mesh": MESH_SMOKE,
    },
}
SCATTER_MODELS = ("map_17_greenbush", "map_17_greentree", "map_17_redbush", "map_17_redtree")


def log(message):
    print(message, flush=True)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, sort_keys=True, indent=1)


def read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def read_command(default_mode="status"):
    if os.path.exists(COMMAND):
        try:
            data = read_json(COMMAND)
            if isinstance(data, dict):
                return data
        except ValueError:
            pass
    return {"mode": default_mode}


def normalize_object_path(path):
    text = str(path)
    if "." in text.rsplit("/", 1)[-1]:
        return text.rsplit(".", 1)[0]
    return text


def parse_chr(path):
    with open(path, "rb") as handle:
        text = handle.read().decode("cp949", errors="replace")
    mod = re.search(r"\*MOD_FILE_NAME\s+(\S+)", text)
    motions = re.search(r"\*MOTION_NUM\s+(\d+)", text)
    anms = re.findall(r"^\s*(\S+\.ANM)\s*$", text, re.IGNORECASE | re.MULTILINE)
    materials = re.search(r"\*MATERIAL_NUM\s+(\d+)", text)
    return {
        "mod": mod.group(1) if mod else None,
        "motion_num": int(motions.group(1)) if motions else None,
        "animations": anms,
        "material_num": int(materials.group(1)) if materials else None,
    }


def resolve_tex_asset(texture_name, texture_index_map):
    stem = os.path.splitext(texture_name)[0].lower()
    if stem not in texture_index_map:
        raise ValueError("texture %s not found under /Game/Replica/Textures/Map" % texture_name)
    return texture_index_map[stem]


def texture_index_from_ledger():
    rows = read_jsonl(INPUTS["texture_assets.jsonl"][0])
    priority = {"dds": 3, "tif": 2, "tiff": 2, "tga": 1}
    best = {}
    for row in rows:
        path = str(row.get("object_path", ""))
        if not path.startswith("/Game/Replica/Textures/Map/"):
            continue
        name = path.rsplit("/", 1)[-1]
        if "__" not in name:
            continue
        stem, ext = name.rsplit("__", 1)
        rank = priority.get(ext.lower(), 0)
        key = stem.lower()
        if rank and (key not in best or rank > best[key][0]):
            best[key] = (rank, path)
    return {key: value[1] for key, value in best.items()}


def parse_model(name, texture_index_map):
    tools_dir = os.path.join(PROJECT, "Tools")
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import replica_model_gltf as M  # noqa: E402
    path = INPUTS[name + ".mod"][0]
    parsed = M.parse_mod(path)
    meshes = [obj for obj in parsed["objects"] if obj["marker"] == 0xF4000000]
    if not meshes:
        raise ValueError("%s has no mesh" % name)
    all_positions = []
    for mesh in meshes:
        all_positions.extend(mesh["positions"])
    low = [min(p[i] for p in all_positions) for i in range(3)]
    high = [max(p[i] for p in all_positions) for i in range(3)]
    texture_names = []
    for material in parsed["materials"]:
        for value in material.get("texture_names", []):
            if value:
                texture_names.append(value)
    if not texture_names:
        raise ValueError("%s has no material texture name" % name)
    texture_name = texture_names[0]
    return {
        "name": name,
        "mod": name + ".mod",
        "meshes": len(meshes),
        "vertices": sum(len(mesh["positions"]) for mesh in meshes),
        "triangles": sum(len(group["indices"]) for mesh in meshes
                         for group in mesh.get("groups", [])) // 3,
        "bounds_min_cm": [round(v, 4) for v in low],
        "bounds_max_cm": [round(v, 4) for v in high],
        "size_cm": [round(high[i] - low[i], 4) for i in range(3)],
        "texture_name": texture_name,
        "texture_asset": resolve_tex_asset(texture_name, texture_index_map),
    }


def load_heights():
    with open(INPUTS["17.hfl"][0], "rb") as handle:
        data = handle.read()
    left, top, right, bottom, face_size = struct.unpack_from("<5f", data, 4)
    nx, nz = struct.unpack_from("<2I", data, 56)
    count = nx * nz
    heights = struct.unpack_from("<%df" % count, data, 112)
    return {"left": left, "top": top, "face_size": face_size, "nx": nx, "nz": nz,
            "heights": heights}


def terrain_height(terrain, x, z):
    fx = (x - terrain["left"]) / terrain["face_size"]
    fz = (z - terrain["top"]) / terrain["face_size"]
    nx, nz = terrain["nx"], terrain["nz"]
    ix = max(0, min(int(math.floor(fx)), nx - 2))
    iz = max(0, min(int(math.floor(fz)), nz - 2))
    tx = fx - ix
    tz = fz - iz
    h = terrain["heights"]
    h00 = h[ix + iz * nx]
    h10 = h[ix + 1 + iz * nx]
    h01 = h[ix + (iz + 1) * nx]
    h11 = h[ix + 1 + (iz + 1) * nx]
    return h00 * (1 - tx) * (1 - tz) + h10 * tx * (1 - tz) + h01 * (1 - tx) * tz + h11 * tx * tz


def scatter_research():
    tools_dir = os.path.join(PROJECT, "Tools")
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import replica_model_gltf as M  # noqa: E402
    rows = read_jsonl(INPUTS["map_objects.jsonl"][0])
    by_model = {}
    for row in rows:
        stem = os.path.splitext(str(row.get("source_name", "")))[0].lower()
        if stem in SCATTER_MODELS:
            by_model[stem] = row
    result = []
    for name in SCATTER_MODELS:
        parsed = M.parse_mod(INPUTS[name + ".mod"][0])
        meshes = [obj for obj in parsed["objects"] if obj["marker"] == 0xF4000000]
        positions = [p for mesh in meshes for p in mesh["positions"]]
        low = [min(p[i] for p in positions) for i in range(3)]
        high = [max(p[i] for p in positions) for i in range(3)]
        scales = sorted({(round(mesh["node_tm"][7], 3), round(mesh["node_tm"][8], 3),
                          round(mesh["node_tm"][9], 3)) for mesh in meshes})
        row = by_model.get(name, {})
        result.append({
            "model": name,
            "chunks": len(meshes),
            "vertices": sum(len(mesh["positions"]) for mesh in meshes),
            "triangles": sum(len(group["indices"]) for mesh in meshes
                             for group in mesh.get("groups", [])) // 3,
            "raw_bounds_min_cm": [round(v, 2) for v in low],
            "raw_bounds_max_cm": [round(v, 2) for v in high],
            "node_tm_scale_min": list(min(scales)) if scales else None,
            "node_tm_scale_max": list(max(scales)) if scales else None,
            "source_row_translation": row.get("translation_3"),
            "source_row_flags": row.get("flags"),
            "placed": False,
            "reason": "vertices already span the whole map in world cm; scatter rule/scale semantics unproven; "
                      "old accepted pipeline excluded them; research has no scatter field/trigger for GX_OBJECT",
        })
    return result


def build_plan():
    hashes = {}
    mismatches = []
    for name, (path, expected) in INPUTS.items():
        actual = sha256_file(path) if os.path.exists(path) else None
        hashes[name] = actual
        if actual != expected:
            mismatches.append(name)
    if mismatches:
        raise ValueError("input hash mismatch: %s" % mismatches)
    chr_fire = parse_chr(INPUTS["fire.chr"][0])
    chr_smoke = parse_chr(INPUTS["titan_smoke.chr"][0])
    if (chr_fire["mod"] or "").lower() != "fire.mod" or chr_fire["motion_num"] != 1 \
            or len(chr_fire["animations"]) != 1 or chr_fire["material_num"] != 0:
        raise ValueError("unexpected fire.chr: %r" % chr_fire)
    if (chr_smoke["mod"] or "").lower() != "titan_smoke.mod" or chr_smoke["motion_num"] != 1 \
            or len(chr_smoke["animations"]) != 1 or chr_smoke["material_num"] != 0:
        raise ValueError("unexpected titan_smoke.chr: %r" % chr_smoke)
    textures = texture_index_from_ledger()
    fire_model = parse_model("fire", textures)
    smoke_model = parse_model("titan_smoke", textures)
    if fire_model["texture_name"].lower() != "skull_flame01.tga":
        raise ValueError("fire.mod texture changed: %s" % fire_model["texture_name"])
    if smoke_model["texture_name"].lower() != "smoke.tga":
        raise ValueError("titan_smoke.mod texture changed: %s" % smoke_model["texture_name"])
    terrain = load_heights()
    rows = read_jsonl(INPUTS["map_objects.jsonl"][0])
    fire_rows = [row for row in rows if str(row.get("source_name", "")).lower() == "fire.chr"]
    smoke_rows = [row for row in rows if str(row.get("source_name", "")).lower() == "titan_smoke.chr"]
    if len(fire_rows) != 10 or len(smoke_rows) != 2:
        raise ValueError("FX row counts differ: fire=%d smoke=%d" % (len(fire_rows), len(smoke_rows)))
    fire_cards = []
    for ordinal, row in enumerate(fire_rows):
        x, y, z = [float(v) for v in row["translation_3"]]
        if [float(v) for v in row["rotation_4"][:3]] != [0.0, 1.0, 0.0]:
            raise ValueError("unexpected fire rotation axis")
        for card_index, (scale_factor, phase) in enumerate(
                zip(VISUAL["fire"]["card_scales"], VISUAL["fire"]["phases"])):
            fire_cards.append({
                "label": "%s%02d_%d" % (FIRE_LABEL_PREFIX, ordinal, card_index),
                "source_line": row.get("line"),
                "card_index": card_index,
                "location": [round(x, 4), round(-z, 4), round(y + VISUAL["fire"]["lift_cm"], 4)],
                "rotation": [0.0, 0.0, round(card_index * VISUAL["fire"]["card_yaw_step"]
                                             + math.degrees(float(row["rotation_4"][3])), 4)],
                "scale": [scale_factor, 1.0, scale_factor],
                "mesh_asset": MESH_FIRE,
                "material_asset": "%s%d" % (MIC_PREFIX, card_index),
                "phase": phase,
            })
    smoke_cards = []
    smoke_height = smoke_model["size_cm"][1] * VISUAL["smoke"]["card_scale"]
    for ordinal, row in enumerate(smoke_rows):
        x, y, z = [float(v) for v in row["translation_3"]]
        ground = terrain_height(terrain, x, z)
        base = ground + VISUAL["smoke"]["source_cm"] + VISUAL["smoke"]["lift_cm"] \
            - smoke_height * VISUAL["smoke"]["sheet_empty_bottom"]
        smoke_cards.append({
            "label": "%s%02d" % (SMOKE_LABEL_PREFIX, ordinal),
            "source_line": row.get("line"),
            "location": [round(x, 4), round(-z, 4), round(base, 4)],
            "ground_z": round(ground, 4),
            "rotation": [0.0, 0.0, round(math.degrees(float(row["rotation_4"][3])), 4)],
            "scale": [VISUAL["smoke"]["card_scale"], 1.0, VISUAL["smoke"]["card_scale"]],
            "mesh_asset": MESH_SMOKE,
            "material_asset": MAT_SMOKE,
            "row_scale_ignored": row.get("scale_3"),
        })
    plan = {
        "schema_version": 1,
        "map": MAP_ID,
        "inputs": hashes,
        "chr": {"fire": chr_fire, "titan_smoke": chr_smoke},
        "models": {"fire": fire_model, "titan_smoke": smoke_model},
        "visual": VISUAL,
        "fire_cards": fire_cards,
        "smoke_cards": smoke_cards,
        "assets": {
            "materials": [MAT_FIRE, MAT_SMOKE],
            "meshes": [MESH_FIRE, MESH_SMOKE],
            "mics": ["%s%d" % (MIC_PREFIX, index) for index in range(3)],
            "textures": [fire_model["texture_asset"], smoke_model["texture_asset"]],
        },
        "scatter_research": scatter_research(),
        "counts": {
            "fire_rows": len(fire_rows), "smoke_rows": len(smoke_rows),
            "fire_cards": len(fire_cards), "smoke_cards": len(smoke_cards),
            "fx_actors": len(fire_cards) + len(smoke_cards),
            "scatter_rows": len(SCATTER_MODELS), "scatter_placed": 0,
        },
    }
    return plan


def plan_sha(plan):
    return sha256_bytes(canonical(plan).encode("utf-8"))


def quad_gltf(width_cm, height_cm, name):
    w = width_cm * 0.01
    h = height_cm * 0.01
    positions = [(-w / 2.0, 0.0, 0.0), (w / 2.0, 0.0, 0.0),
                 (w / 2.0, h, 0.0), (-w / 2.0, h, 0.0)]
    normals = [(0.0, 0.0, 1.0)] * 4
    # bottom UV V=0, top V=1: the old accepted OBJ card had v=1 at the bottom and the OBJ
    # importer flipped it, so in UE its bottom is V=0; the glTF importer keeps UVs as written.
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    indices = [0, 1, 2, 0, 2, 3]
    blob = bytearray()
    views = []
    accessors = []

    def add_view(raw, target=None):
        while len(blob) % 4:
            blob.append(0)
        view = {"buffer": 0, "byteOffset": len(blob), "byteLength": len(raw)}
        if target:
            view["target"] = target
        blob.extend(raw)
        views.append(view)
        return len(views) - 1

    def add_accessor(view, component, count, kind, extra=None):
        accessor = {"bufferView": view, "componentType": component, "count": count, "type": kind}
        if extra:
            accessor.update(extra)
        accessors.append(accessor)
        return len(accessors) - 1

    pos_view = add_view(b"".join(struct.pack("<3f", *p) for p in positions), 34962)
    pos_acc = add_accessor(pos_view, 5126, 4, "VEC3", {
        "min": [min(p[i] for p in positions) for i in range(3)],
        "max": [max(p[i] for p in positions) for i in range(3)]})
    normal_view = add_view(b"".join(struct.pack("<3f", *n) for n in normals), 34962)
    normal_acc = add_accessor(normal_view, 5126, 4, "VEC3")
    uv_view = add_view(b"".join(struct.pack("<2f", *u) for u in uvs), 34962)
    uv_acc = add_accessor(uv_view, 5126, 4, "VEC2")
    index_view = add_view(b"".join(struct.pack("<H", i) for i in indices), 34963)
    index_acc = add_accessor(index_view, 5123, 6, "SCALAR")
    gltf = {
        "asset": {"version": "2.0", "generator": "LingXuJie LXJ-471 FX card"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": name, "mesh": 0}],
        "meshes": [{"name": name, "primitives": [{
            "attributes": {"POSITION": pos_acc, "NORMAL": normal_acc, "TEXCOORD_0": uv_acc},
            "indices": index_acc, "material": 0}]}],
        "materials": [{"name": name, "doubleSided": True,
                       "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1]}}],
        "bufferViews": views,
        "accessors": accessors,
        "buffers": [{"byteLength": len(blob)}],
    }
    gltf["buffers"][0]["uri"] = "data:application/octet-stream;base64," \
        + base64.b64encode(bytes(blob)).decode("ascii")
    return json.dumps(gltf, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":")).encode("utf-8")


def conversion_data(plan):
    fire = quad_gltf(plan["models"]["fire"]["size_cm"][0],
                     plan["models"]["fire"]["size_cm"][1], "SM_Map17_FireCard")
    smoke = quad_gltf(plan["models"]["titan_smoke"]["size_cm"][0],
                      plan["models"]["titan_smoke"]["size_cm"][1], "SM_Map17_SmokeCard")
    return {
        "models": {
            "fire": {"gltf": "gltf/fire_card.gltf", "gltf_sha256": sha256_bytes(fire),
                     "width_cm": plan["models"]["fire"]["size_cm"][0],
                     "height_cm": plan["models"]["fire"]["size_cm"][1]},
            "titan_smoke": {"gltf": "gltf/smoke_card.gltf", "gltf_sha256": sha256_bytes(smoke),
                            "width_cm": plan["models"]["titan_smoke"]["size_cm"][0],
                            "height_cm": plan["models"]["titan_smoke"]["size_cm"][1]},
        },
        "bytes": {"gltf/fire_card.gltf": fire, "gltf/smoke_card.gltf": smoke},
    }


def write_data():
    plan = build_plan()
    write_json(PLAN, plan)
    write_json(LEDGER, {
        "schema_version": 1, "map": MAP_ID, "inputs": plan["inputs"],
        "plan_sha256": plan_sha(plan), "counts": plan["counts"],
        "scatter_research": plan["scatter_research"],
    })
    os.makedirs(GLTF_DIR, exist_ok=True)
    conv = conversion_data(plan)
    for rel, raw in conv["bytes"].items():
        with open(os.path.join(LOCAL_ROOT, *rel.split("/")), "wb") as handle:
            handle.write(raw)
    ledger = {"schema_version": 1, "map": MAP_ID, "plan_sha256": plan_sha(plan),
              "models": conv["models"]}
    write_json(CONVERSION, ledger)
    return plan, ledger


def mode_verify_inputs():
    plan, _ledger = write_data()
    counts = plan["counts"]
    log("INPUT_HASH_MISMATCH: 0")
    log("FIRE_ROWS: %d" % counts["fire_rows"])
    log("SMOKE_ROWS: %d" % counts["smoke_rows"])
    log("FX_ROWS: %d" % (counts["fire_rows"] + counts["smoke_rows"]))
    log("SCATTER_ROWS: %d" % counts["scatter_rows"])
    log("MAP17_SCATTER_NOT_PLACED: %d" % (counts["scatter_rows"] - counts["scatter_placed"]))
    log("FIRE_CARDS: %d / SMOKE_CARDS: %d / FX_ACTORS: %d"
        % (counts["fire_cards"], counts["smoke_cards"], counts["fx_actors"]))
    log("INPUTS: PASS")
    return 0


def mode_convert():
    plan, ledger = write_data()
    log("GLTF_WRITTEN: %d" % len(ledger["models"]))
    log("FX_PLAN_SHA256: %s" % plan_sha(plan))
    log("CONVERT: PASS")
    return 0


def mode_verify_data():
    previous_plan = None
    previous_conv = None
    if os.path.exists(PLAN):
        try:
            previous_plan = plan_sha(read_json(PLAN))
        except ValueError:
            previous_plan = None
    if os.path.exists(CONVERSION):
        try:
            previous_conv = read_json(CONVERSION)
        except ValueError:
            previous_conv = None
    plan, ledger = write_data()
    changed = 0
    if previous_plan != plan_sha(plan):
        changed += 1
    if previous_conv != ledger:
        changed += 1
    on_disk = 0
    for name, row in ledger["models"].items():
        path = os.path.join(LOCAL_ROOT, *row["gltf"].split("/"))
        if os.path.exists(path) and sha256_file(path) == row["gltf_sha256"]:
            on_disk += 1
    if on_disk != len(ledger["models"]):
        changed += 1
    log("RERUN_CHANGED: %d" % changed)
    log("FX_PLAN_SHA256: %s" % plan_sha(plan))
    log("GLTF_ON_DISK: %d/%d" % (on_disk, len(ledger["models"])))
    log("FX_PLAN_VERIFY: %s" % ("PASS" if changed == 0 else "FAIL"))
    return 0 if changed == 0 else 1


# --------------------------------------------------------------------------- UE side

def asset_exists(path):
    return bool(unreal.EditorAssetLibrary.does_asset_exist(path))


def asset_path(asset):
    return normalize_object_path(asset.get_path_name()) if asset is not None else None


def current_level():
    world = unreal.EditorLevelLibrary.get_editor_world()
    if world is None:
        return None
    return world.get_path_name().split(".", 1)[0]


def make_override():
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    pipeline.set_editor_property("pipeline_display_name", "LXJ471 FX cards")
    pipeline.set_editor_property("use_source_name_for_asset", True)
    pipeline.set_editor_property("asset_name", "")
    pipeline.set_editor_property("scene_name_sub_folder", False)
    pipeline.set_editor_property("asset_type_sub_folders", False)
    pipeline.get_editor_property("material_pipeline").set_editor_property("import_materials", False)
    common = pipeline.get_editor_property("common_meshes_properties")
    common.set_editor_property("recompute_normals", False)
    mesh_pipeline = pipeline.get_editor_property("mesh_pipeline")
    mesh_pipeline.set_editor_property("build_nanite", False)
    mesh_pipeline.set_editor_property("collision", False)
    override = unreal.InterchangePipelineStackOverride()
    override.add_pipeline(pipeline)
    return override


def connect(mel, source, source_out, target, target_in, note=""):
    if not mel.connect_material_expressions(source, source_out, target, target_in):
        raise RuntimeError("connect failed: %s.%s -> %s.%s %s"
                           % (source.get_name(), source_out or "(default)",
                              target.get_name(), target_in or "(default)", note))
    return True


def connect_property(mel, source, source_out, property_name):
    if not mel.connect_material_property(source, source_out,
                                         getattr(unreal.MaterialProperty, property_name)):
        raise RuntimeError("connect_property failed: %s.%s -> %s"
                           % (source.get_name(), source_out or "(default)", property_name))


def prepare_material(material, blend):
    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(material)
    for expression in mel.get_material_expressions(material):
        mel.delete_material_expression(material, expression)
    material.set_editor_property("blend_mode", blend)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", True)
    return mel


def sheet_uv(mel, material, cols, rows, fps, phase, top=0):
    time = mel.create_material_expression(material, unreal.MaterialExpressionTime, -1600, top)
    clock = time
    if phase is not None:
        shifted = mel.create_material_expression(material, unreal.MaterialExpressionAdd, -1450, top)
        connect(mel, time, "", shifted, "A")
        connect(mel, phase, "", shifted, "B")
        clock = shifted
    rate = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -1600, top + 120)
    rate.set_editor_property("r", float(fps))
    ticks = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -1400, top)
    counter = mel.create_material_expression(material, unreal.MaterialExpressionFloor, -1250, top)
    frames = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -1250, top + 120)
    frames.set_editor_property("r", float(cols))
    col_fmod = mel.create_material_expression(material, unreal.MaterialExpressionFmod, -1050, top)
    col = mel.create_material_expression(material, unreal.MaterialExpressionDivide, -900, top)
    row_frames = mel.create_material_expression(material, unreal.MaterialExpressionDivide, -1050, top + 220)
    row_floor = mel.create_material_expression(material, unreal.MaterialExpressionFloor, -900, top + 220)
    rows_rule = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -1050, top + 340)
    rows_rule.set_editor_property("r", float(rows))
    row_fmod = mel.create_material_expression(material, unreal.MaterialExpressionFmod, -750, top + 220)
    row = mel.create_material_expression(material, unreal.MaterialExpressionDivide, -600, top + 220)
    connect(mel, clock, "", ticks, "A")
    connect(mel, rate, "", ticks, "B")
    connect(mel, ticks, "", counter, "")
    connect(mel, counter, "", col_fmod, "A")
    connect(mel, frames, "", col_fmod, "B")
    connect(mel, col_fmod, "", col, "A")
    connect(mel, frames, "", col, "B")
    connect(mel, counter, "", row_frames, "A")
    connect(mel, frames, "", row_frames, "B")
    connect(mel, row_frames, "", row_floor, "")
    connect(mel, row_floor, "", row_fmod, "A")
    connect(mel, rows_rule, "", row_fmod, "B")
    connect(mel, row_fmod, "", row, "A")
    connect(mel, rows_rule, "", row, "B")
    uv = mel.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate, -1400, top + 500)
    scale = mel.create_material_expression(material, unreal.MaterialExpressionConstant2Vector, -1400, top + 640)
    scale.set_editor_property("r", 1.0 / cols)
    scale.set_editor_property("g", 1.0 / rows)
    uv_mul = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -1000, top + 520)
    cell = mel.create_material_expression(material, unreal.MaterialExpressionAppendVector, -450, top + 120)
    offset = mel.create_material_expression(material, unreal.MaterialExpressionAdd, -750, top + 520)
    connect(mel, uv, "", uv_mul, "A")
    connect(mel, scale, "", uv_mul, "B")
    connect(mel, col, "", cell, "A")
    connect(mel, row, "", cell, "B")
    connect(mel, uv_mul, "", offset, "A")
    connect(mel, cell, "", offset, "B")
    sample = mel.create_material_expression(material, unreal.MaterialExpressionTextureSample, -300, top + 400)
    connect(mel, offset, "", sample, "UVs")
    return sample


def ensure_material(name, kind):
    path = FX_DIR + "/" + name
    created = 0
    if asset_exists(path):
        material = unreal.load_asset(path)
    else:
        material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name, FX_DIR, unreal.Material, unreal.MaterialFactoryNew())
        if material is None:
            raise RuntimeError("create_asset failed for %s" % name)
        created = 1
    visual = VISUAL["fire"] if kind == "fire" else VISUAL["smoke"]
    texture_path = TEX_FIRE if kind == "fire" else TEX_SMOKE
    texture = unreal.load_asset(texture_path)
    if texture is None:
        raise RuntimeError("texture missing: %s" % texture_path)
    material.set_editor_property("blend_mode",
                                 unreal.BlendMode.BLEND_ADDITIVE if kind == "fire"
                                 else unreal.BlendMode.BLEND_TRANSLUCENT)
    mel = prepare_material(material, unreal.BlendMode.BLEND_ADDITIVE if kind == "fire"
                           else unreal.BlendMode.BLEND_TRANSLUCENT)
    phase = None
    if kind == "fire":
        phase = mel.create_material_expression(material, unreal.MaterialExpressionScalarParameter, -1800, 0)
        phase.set_editor_property("parameter_name", "Phase")
        phase.set_editor_property("default_value", 0.0)
    sample = sheet_uv(mel, material, visual["sheet_cols"], visual["sheet_rows"],
                      visual["fps"], phase, 0)
    sample.set_editor_property("texture", texture)
    if kind == "fire":
        gain = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, 0, 500)
        level = mel.create_material_expression(material, unreal.MaterialExpressionConstant, 0, 640)
        level.set_editor_property("r", float(visual["emissive"]))
        connect(mel, sample, "RGB", gain, "A")
        connect(mel, level, "", gain, "B")
        coord = mel.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate, -760, 700)
        mask_v = mel.create_material_expression(material, unreal.MaterialExpressionComponentMask, -600, 700)
        mask_v.set_editor_property("r", False)
        mask_v.set_editor_property("g", True)
        mask_v.set_editor_property("b", False)
        mask_v.set_editor_property("a", False)
        fade_inv = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -450, 860)
        fade_inv.set_editor_property("r", 1.0 / visual["bottom_fade"])
        fade_scaled = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -300, 760)
        fade = mel.create_material_expression(material, unreal.MaterialExpressionSaturate, -150, 760)
        faded = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, 60, 660)
        connect(mel, coord, "", mask_v, "")
        connect(mel, mask_v, "", fade_scaled, "A")
        connect(mel, fade_inv, "", fade_scaled, "B")
        connect(mel, fade_scaled, "", fade, "")
        connect(mel, gain, "", faded, "A")
        connect(mel, fade, "", faded, "B")
        connect_property(mel, faded, "", "MP_EMISSIVE_COLOR")
        try:
            material.set_editor_property("disable_depth_test", True)
        except Exception as error:  # noqa: BLE001
            log("  FIRE_MATERIAL_NOTE disable_depth_test: %s" % error)
    else:
        weights = mel.create_material_expression(material, unreal.MaterialExpressionConstant3Vector, 0, 200)
        weights.set_editor_property("constant", unreal.LinearColor(0.30, 0.60, 0.10, 1.0))
        density = mel.create_material_expression(material, unreal.MaterialExpressionDotProduct, 200, 200)
        opacity = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, 400, 200)
        strength = mel.create_material_expression(material, unreal.MaterialExpressionConstant, 200, 340)
        strength.set_editor_property("r", float(visual["opacity"]))
        emissive = mel.create_material_expression(material, unreal.MaterialExpressionConstant, 200, 520)
        emissive.set_editor_property("r", float(visual["emissive"]))
        connect(mel, sample, "RGB", density, "A")
        connect(mel, weights, "", density, "B")
        connect(mel, density, "", opacity, "A")
        connect(mel, strength, "", opacity, "B")
        connect_property(mel, opacity, "", "MP_OPACITY")
        connect_property(mel, emissive, "", "MP_EMISSIVE_COLOR")
    mel.layout_material_expressions(material)
    mel.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material, created


def ensure_mic(index, phase, fire_material):
    path = "%s%d" % (MIC_PREFIX, index)
    created = 0
    if asset_exists(path):
        mic = unreal.load_asset(path)
    else:
        mic = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            os.path.basename(path), FX_DIR, unreal.MaterialInstanceConstant,
            unreal.MaterialInstanceConstantFactoryNew())
        if mic is None:
            raise RuntimeError("create MIC failed: %s" % path)
        created = 1
    library = unreal.MaterialEditingLibrary
    parent = mic.get_editor_property("parent")
    if asset_path(parent) != normalize_object_path(MAT_FIRE):
        library.set_material_instance_parent(mic, fire_material)
    library.set_material_instance_scalar_parameter_value(mic, "Phase", float(phase))
    unreal.EditorAssetLibrary.save_loaded_asset(mic)
    return mic, created


def ensure_meshes():
    created = 0
    problems = []
    previous = {}
    if os.path.exists(MESH_LEDGER):
        try:
            previous = read_json(MESH_LEDGER)
        except ValueError:
            previous = {}
    updated = dict(previous)
    for name, rel in (("SM_Map17_FireCard", "gltf/fire_card.gltf"),
                      ("SM_Map17_SmokeCard", "gltf/smoke_card.gltf")):
        path = FX_DIR + "/" + name
        gltf_path = os.path.join(LOCAL_ROOT, *rel.split("/"))
        gltf_sha = sha256_file(gltf_path) if os.path.exists(gltf_path) else None
        if asset_exists(path) and previous.get(name) == gltf_sha:
            mesh = unreal.load_asset(path)
            if isinstance(mesh, unreal.StaticMesh):
                continue
            problems.append("existing %s is not StaticMesh" % path)
            continue
        task = unreal.AssetImportTask()
        task.filename = gltf_path
        task.destination_path = FX_DIR
        task.destination_name = name
        task.automated = True
        task.save = True
        task.replace_existing = bool(asset_exists(path))
        task.set_editor_property("options", make_override())
        try:
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        except Exception as error:  # noqa: BLE001
            problems.append("import %s: %s: %s" % (name, type(error).__name__, error))
            continue
        mesh = unreal.load_asset(path)
        if mesh is None or not isinstance(mesh, unreal.StaticMesh):
            problems.append("import failed: %s" % path)
            continue
        created += 1
        updated[name] = gltf_sha
    write_json(MESH_LEDGER, updated)
    return created, problems


def bind_mesh_material(mesh_path, material):
    mesh = unreal.load_asset(mesh_path)
    material_obj = unreal.load_asset(material)
    if mesh is None or material_obj is None:
        raise RuntimeError("missing mesh/material: %s / %s" % (mesh_path, material))
    mesh.set_material(0, material_obj)
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)


def remove_fx_actors():
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    removed = 0
    for actor in list(actors.get_all_level_actors()):
        label = actor.get_actor_label()
        if label.startswith(FIRE_LABEL_PREFIX) or label.startswith(SMOKE_LABEL_PREFIX):
            if actors.destroy_actor(actor):
                removed += 1
    return removed


def spawn_fx(plan):
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    failures = []
    spawned = 0
    for row in plan["fire_cards"] + plan["smoke_cards"]:
        mesh = unreal.load_asset(row["mesh_asset"])
        material = unreal.load_asset(row["material_asset"])
        if mesh is None or material is None:
            failures.append("missing asset for %s" % row["label"])
            continue
        actor = actors.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(*row["location"]),
            unreal.Rotator(roll=row["rotation"][0], pitch=row["rotation"][1],
                           yaw=row["rotation"][2]))
        if actor is None:
            failures.append("spawn failed %s" % row["label"])
            continue
        actor.set_actor_label(row["label"])
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if component is None:
            failures.append("no component %s" % row["label"])
            continue
        component.set_static_mesh(mesh)
        component.set_material(0, material)
        actor.set_actor_scale3d(unreal.Vector(*row["scale"]))
        spawned += 1
    return spawned, failures


def material_manifest(material_path, kind):
    material = unreal.load_asset(material_path) if asset_exists(material_path) else None
    if material is None:
        return None, ["material missing: %s" % material_path]
    problems = []
    mel = unreal.MaterialEditingLibrary
    blend = material.get_editor_property("blend_mode")
    expected_blend = (unreal.BlendMode.BLEND_ADDITIVE if kind == "fire"
                      else unreal.BlendMode.BLEND_TRANSLUCENT)
    if blend != expected_blend:
        problems.append("%s blend %s" % (material_path, blend))
    if material.get_editor_property("shading_model") != unreal.MaterialShadingModel.MSM_UNLIT:
        problems.append("%s shading not unlit" % material_path)
    if not bool(material.get_editor_property("two_sided")):
        problems.append("%s not two_sided" % material_path)
    expressions = mel.get_material_expressions(material)
    textures = []
    phases = []
    for expression in expressions:
        name = expression.get_class().get_name()
        if name == "MaterialExpressionTextureSample":
            texture = expression.get_editor_property("texture")
            if texture is not None:
                textures.append(asset_path(texture))
        if name == "MaterialExpressionScalarParameter":
            phases.append(str(expression.get_editor_property("parameter_name")))
    expected_texture = normalize_object_path(TEX_FIRE if kind == "fire" else TEX_SMOKE)
    if textures != [expected_texture]:
        problems.append("%s texture sample %s != %s" % (material_path, textures, [expected_texture]))
    if kind == "fire" and "Phase" not in phases:
        problems.append("%s missing Phase parameter" % material_path)
    return {"path": material_path, "kind": kind, "blend": str(blend),
            "expressions": len(expressions), "textures": textures, "phases": phases}, problems


def mic_manifest(index):
    path = "%s%d" % (MIC_PREFIX, index)
    mic = unreal.load_asset(path) if asset_exists(path) else None
    if mic is None:
        return None, ["MIC missing: %s" % path]
    problems = []
    parent = mic.get_editor_property("parent")
    if asset_path(parent) != normalize_object_path(MAT_FIRE):
        problems.append("%s parent %s" % (path, asset_path(parent)))
    phase = unreal.MaterialEditingLibrary.get_material_instance_scalar_parameter_value(mic, "Phase")
    expected = VISUAL["fire"]["phases"][index]
    if phase is None or abs(float(phase) - expected) > 1e-4:
        problems.append("%s Phase %s != %s" % (path, phase, expected))
    return {"path": path, "parent": asset_path(parent),
            "phase": round(float(phase), 4) if phase is not None else None}, problems


def mesh_manifest(mesh_path, material_path):
    mesh = unreal.load_asset(mesh_path) if asset_exists(mesh_path) else None
    if mesh is None or not isinstance(mesh, unreal.StaticMesh):
        return None, ["mesh missing: %s" % mesh_path]
    slots = mesh.get_editor_property("static_materials")
    problems = []
    if len(slots) != 1:
        problems.append("%s slots %d" % (mesh_path, len(slots)))
    else:
        current = slots[0].get_editor_property("material_interface")
        if asset_path(current) != normalize_object_path(material_path):
            problems.append("%s slot material %s != %s" % (mesh_path, asset_path(current), material_path))
    return {"path": mesh_path, "slots": len(slots)}, problems


def verify_ue(plan):
    problems = []
    materials = []
    for path, kind in ((MAT_FIRE, "fire"), (MAT_SMOKE, "smoke")):
        row, issues = material_manifest(path, kind)
        problems.extend(issues)
        if row:
            materials.append(row)
    mics = []
    for index in range(3):
        row, issues = mic_manifest(index)
        problems.extend(issues)
        if row:
            mics.append(row)
    meshes = []
    for mesh_path, material_path in ((MESH_FIRE, MAT_FIRE), (MESH_SMOKE, MAT_SMOKE)):
        row, issues = mesh_manifest(mesh_path, material_path)
        problems.extend(issues)
        if row:
            meshes.append(row)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    by_label = {actor.get_actor_label(): actor for actor in actors}
    expected = plan["fire_cards"] + plan["smoke_cards"]
    expected_labels = {row["label"] for row in expected}
    actor_rows = []
    mismatch = 0
    for row in expected:
        actor = by_label.get(row["label"])
        if actor is None or actor.get_class().get_name() != "StaticMeshActor":
            problems.append("%s missing/wrong class" % row["label"])
            mismatch += 1
            continue
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if component is None:
            problems.append("%s no component" % row["label"])
            mismatch += 1
            continue
        mesh = component.get_editor_property("static_mesh")
        material = component.get_material(0)
        location = actor.get_actor_location()
        rotation = actor.get_actor_rotation()
        scale = actor.get_actor_scale3d()
        here = [round(location.x, 4), round(location.y, 4), round(location.z, 4)]
        rot = [round(rotation.roll, 4), round(rotation.pitch, 4), round(rotation.yaw, 4)]
        scl = [round(scale.x, 4), round(scale.y, 4), round(scale.z, 4)]
        ok = True
        if asset_path(mesh) != normalize_object_path(row["mesh_asset"]):
            problems.append("%s mesh %s" % (row["label"], asset_path(mesh)))
            ok = False
        if asset_path(material) != normalize_object_path(row["material_asset"]):
            problems.append("%s material %s != %s"
                            % (row["label"], asset_path(material), row["material_asset"]))
            ok = False
        if any(abs(a - b) > 0.01 for a, b in zip(here, row["location"])):
            problems.append("%s location %s != %s" % (row["label"], here, row["location"]))
            ok = False
        if abs(rot[0]) > 0.01 or abs(rot[1]) > 0.01 or min(
                (rot[2] - row["rotation"][2]) % 360, (row["rotation"][2] - rot[2]) % 360) > 0.01:
            problems.append("%s rotation %s != %s" % (row["label"], rot, row["rotation"]))
            ok = False
        if any(abs(a - b) > 0.0001 for a, b in zip(scl, row["scale"])):
            problems.append("%s scale %s != %s" % (row["label"], scl, row["scale"]))
            ok = False
        if not ok:
            mismatch += 1
        actor_rows.append({"label": row["label"], "mesh": asset_path(mesh),
                           "material": asset_path(material), "location": here,
                           "rotation": rot, "scale": scl})
    extra = sorted(label for label in by_label
                   if (label.startswith(FIRE_LABEL_PREFIX) or label.startswith(SMOKE_LABEL_PREFIX))
                   and label not in expected_labels)
    for label in extra:
        problems.append("extra FX actor %s" % label)
    class_counts = {}
    for actor in actors:
        name = actor.get_class().get_name()
        class_counts[name] = class_counts.get(name, 0) + 1
    scatter_actors = 0
    for actor in actors:
        if not actor.get_actor_label().startswith(SCATTER_LABEL_PREFIX):
            continue
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        mesh = component.get_editor_property("static_mesh") if component else None
        mesh_path = asset_path(mesh)
        if mesh_path and mesh_path.startswith(SCATTER_MESH_DIR):
            scatter_actors += 1
    expected_counts = {"StaticMeshActor": 263, "DirectionalLight": 2, "SkyLight": 1,
                       "SkyAtmosphere": 1, "PointLight": 17, "PostProcessVolume": 1,
                       "ExponentialHeightFog": 1}
    class_mismatch = sum(1 for key, value in expected_counts.items()
                         if class_counts.get(key, 0) != value)
    manifest = {
        "materials": materials, "mics": mics, "meshes": meshes,
        "actors": sorted(actor_rows, key=lambda item: item["label"]),
        "class_counts": class_counts, "plan_sha256": plan_sha(plan),
    }
    manifest_sha = sha256_bytes(canonical(manifest).encode("utf-8"))
    return {"manifest": manifest, "manifest_sha256": manifest_sha, "problems": problems,
            "fire_actors": sum(1 for row in actor_rows if row["label"].startswith(FIRE_LABEL_PREFIX)),
            "smoke_actors": sum(1 for row in actor_rows
                                if row["label"].startswith(SMOKE_LABEL_PREFIX)),
            "fx_actors": len([label for label in by_label
                              if label.startswith(FIRE_LABEL_PREFIX)
                              or label.startswith(SMOKE_LABEL_PREFIX)]),
            "level_actors": len(actors), "class_mismatch": class_mismatch,
            "scatter_actors": scatter_actors,
            "mismatch": mismatch, "extra": extra,
            "materials_ok": len(materials), "mics_ok": len(mics), "meshes_ok": len(meshes)}


def ensure_level():
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if current_level() != LEVEL_PATH:
        if not levels.load_level(LEVEL_PATH):
            return None
    return levels


def mode_build():
    if unreal is None:
        log("FX_BUILD: FAIL (needs the editor)")
        return 1
    try:
        plan, _ledger = write_data()
    except Exception as error:  # noqa: BLE001
        log("FX_BUILD: FAIL (data side: %s: %s)" % (type(error).__name__, error))
        return 1
    levels = ensure_level()
    if levels is None:
        log("FX_BUILD: FAIL (level not loaded)")
        return 1
    failures = []
    created_materials = 0
    try:
        fire_material, made = ensure_material("M_Map17_Fire", "fire")
        created_materials += made
        smoke_material, made = ensure_material("M_Map17_Smoke", "smoke")
        created_materials += made
    except Exception as error:  # noqa: BLE001
        log("FX_BUILD: FAIL (material: %s: %s)" % (type(error).__name__, error))
        return 1
    created_mics = 0
    try:
        for index, phase in enumerate(VISUAL["fire"]["phases"]):
            _mic, made = ensure_mic(index, phase, fire_material)
            created_mics += made
        created_meshes, mesh_problems = ensure_meshes()
        failures.extend(mesh_problems)
        bind_mesh_material(MESH_FIRE, MAT_FIRE)
        bind_mesh_material(MESH_SMOKE, MAT_SMOKE)
    except Exception as error:  # noqa: BLE001
        log("FX_BUILD: FAIL (assets: %s: %s)" % (type(error).__name__, error))
        return 1
    removed = remove_fx_actors()
    spawned, spawn_failures = spawn_fx(plan)
    failures.extend(spawn_failures)
    result = verify_ue(plan)
    saved = bool(levels.save_current_level())
    previous = None
    if os.path.exists(BUILD_LEDGER):
        try:
            previous = read_json(BUILD_LEDGER).get("manifest_sha256")
        except ValueError:
            previous = None
    rerun_changed = "N/A (first build)" if previous is None else (
        0 if previous == result["manifest_sha256"] else 1)
    log("LEVEL_PATH: %s" % LEVEL_PATH)
    log("FX_ACTORS_REMOVED: %d" % removed)
    log("MATERIALS_CREATED: %d / MICS_CREATED: %d / MESHES_IMPORTED: %d"
        % (created_materials, created_mics, created_meshes))
    log("ACTORS_SPAWNED: %d" % spawned)
    log("ASSETS: %d/%d" % (result["materials_ok"] + result["mics_ok"] + result["meshes_ok"], 7))
    log("FIRE_ACTORS: %d / SMOKE_ACTORS: %d / FX_ACTORS: %d"
        % (result["fire_actors"], result["smoke_actors"], result["fx_actors"]))
    log("FX_MISMATCH: %d / PROBLEMS: %d" % (result["mismatch"], len(result["problems"])))
    log("LEVEL_TOTAL_ACTORS: %d / CLASS_MISMATCH: %d"
        % (result["level_actors"], result["class_mismatch"]))
    for item in (failures + result["problems"])[:20]:
        log("  FX_PROBLEM: %s" % item)
    log("LEVEL_SAVED: %s" % saved)
    log("FX_RERUN_CHANGED: %s   FX_LEDGER_SHA256: %s"
        % (rerun_changed, result["manifest_sha256"]))
    write_json(BUILD_LEDGER, {
        "schema_version": 1, "map": MAP_ID, "level": LEVEL_PATH,
        "manifest_sha256": result["manifest_sha256"], "plan_sha256": plan_sha(plan),
        "removed": removed, "spawned": spawned, "failures": failures + result["problems"],
        "manifest": result["manifest"], "saved": saved,
    })
    ok = (not failures and not result["problems"] and saved and spawned == 32
          and result["fx_actors"] == 32 and result["fire_actors"] == 30
          and result["smoke_actors"] == 2 and result["level_actors"] == 286
          and result["scatter_actors"] == 4
          and result["class_mismatch"] == 0
          and rerun_changed in (0, "N/A (first build)"))
    log("FX_BUILD: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_verify_ue():
    if unreal is None:
        log("FX_VERIFY: FAIL (needs the editor)")
        return 1
    try:
        plan, _ledger = write_data()
    except Exception as error:  # noqa: BLE001
        log("FX_VERIFY: FAIL (data side: %s: %s)" % (type(error).__name__, error))
        return 1
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    previous_world = unreal.EditorLevelLibrary.get_editor_world()
    previous_level = previous_world.get_path_name().split(".", 1)[0] if previous_world else None
    previous_camera = editor.get_level_viewport_camera_info() if editor else None
    if current_level() != LEVEL_PATH:
        if not levels.load_level(LEVEL_PATH):
            log("FX_VERIFY: FAIL (level not loaded)")
            return 1
    result = verify_ue(plan)
    previous_sha = None
    if os.path.exists(VERIFY_LEDGER):
        try:
            previous_sha = read_json(VERIFY_LEDGER).get("manifest_sha256")
        except ValueError:
            previous_sha = None
    rerun_changed = "N/A (first verify)" if previous_sha is None else (
        0 if previous_sha == result["manifest_sha256"] else 1)
    log("ASSETS: %d/%d" % (result["materials_ok"] + result["mics_ok"] + result["meshes_ok"], 7))
    log("FIRE_ACTORS: %d / SMOKE_ACTORS: %d / FX_ACTORS: %d"
        % (result["fire_actors"], result["smoke_actors"], result["fx_actors"]))
    log("FX_MISMATCH: %d / PROBLEMS: %d" % (result["mismatch"], len(result["problems"])))
    log("LEVEL_TOTAL_ACTORS: %d / CLASS_MISMATCH: %d"
        % (result["level_actors"], result["class_mismatch"]))
    for item in result["problems"][:20]:
        log("  FX_VERIFY_PROBLEM: %s" % item)
    log("RERUN_CHANGED: %s   FX_LEDGER_SHA256: %s"
        % (rerun_changed, result["manifest_sha256"]))
    write_json(VERIFY_LEDGER, {
        "schema_version": 1, "map": MAP_ID, "level": LEVEL_PATH,
        "manifest_sha256": result["manifest_sha256"], "plan_sha256": plan_sha(plan),
        "problems": result["problems"], "manifest": result["manifest"],
    })
    restored_level = None
    restored_camera = 0
    if previous_level and previous_level != LEVEL_PATH:
        restored_level = levels.load_level(previous_level)
        if restored_level and previous_camera:
            location, rotation = previous_camera
            editor.set_level_viewport_camera_info(location, rotation)
            now_location, now_rotation = editor.get_level_viewport_camera_info()
            restored_camera = 0 if (
                abs(now_location.x - location.x) < 0.01
                and abs(now_location.y - location.y) < 0.01
                and abs(now_location.z - location.z) < 0.01
                and abs(now_rotation.yaw - rotation.yaw) < 0.01
                and abs(now_rotation.pitch - rotation.pitch) < 0.01) else 1
    else:
        restored_level = True
    log("RESTORED_LEVEL: %s   CAMERA_RESTORED: %s"
        % (previous_level if restored_level else "FAILED", "yes" if restored_camera == 0 else "NO"))
    ok = (not result["problems"] and result["materials_ok"] == 2 and result["mics_ok"] == 3
          and result["meshes_ok"] == 2 and result["fx_actors"] == 32
          and result["fire_actors"] == 30 and result["smoke_actors"] == 2
          and result["level_actors"] == 286 and result["scatter_actors"] == 4
          and result["class_mismatch"] == 0
          and rerun_changed in (0, "N/A (first verify)")
          and bool(restored_level) and restored_camera == 0)
    log("FX_VERIFY: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_status():
    log("STATUS: plan=%s conversion=%s build=%s verify=%s" % (
        os.path.exists(PLAN), os.path.exists(CONVERSION), os.path.exists(BUILD_LEDGER),
        os.path.exists(VERIFY_LEDGER)))
    return 0


def cli():
    try:
        argv = sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else []
    except Exception:  # noqa: BLE001
        argv = []
    mode = None
    for token in argv:
        if token.startswith("--"):
            mode = token[2:]
    if mode is None:
        command = read_command(default_mode="verify")
        mode = command.get("mode", "verify")
    return mode


def main():
    try:
        mode = cli()
        if mode == "verify-inputs":
            return mode_verify_inputs()
        if mode == "convert":
            return mode_convert()
        if mode == "verify":
            if unreal is None:
                return mode_verify_data()
            return mode_verify_ue()
        if mode == "build":
            return mode_build()
        if mode == "status":
            return mode_status()
        log("UNKNOWN MODE: %r (see the module docstring)" % mode)
        return 1
    except Exception as error:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        log("ERROR: %s: %s" % (type(error).__name__, error))
        return 1


if __name__ in ("__main__", "__mcp__"):
    _exit_code = main()
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
