"""LXJ-472 map_rebuild: 4 Map_17_* world-baked vegetation MODs -> glTF -> official StaticMesh + 4 actors.

The four `Map_17_*` GX_OBJECT rows carry translation 0 / identity rotation / scale 1.  Their MOD mesh
chunks are already authored in world-space client centimetres: each chunk's raw bbox centre sits on its
NODE_TM translation (measured <= 284 cm for every chunk) and applying NODE_TM a second time would move
the chunk centre by > 9,000 cm.  So the scatter is baked into the model, not a runtime rule.  This tool
exports the raw chunks as world-space glTF (client (x, y, z) -> glTF (x, y, -z) * 0.01, same contract
as LXJ-465/466), reuses the LXJ-470 material rule (opacity texture wins, masked) and places four identity
actors at the world origin.  No NODE_TM application, no X mirror, no pivot re-base.

Pure Python (no editor):
    py Tools/replica_map_scatter.py --verify-inputs
    py Tools/replica_map_scatter.py --convert
    py Tools/replica_map_scatter.py --verify

Inside the running GUI editor (Saved/ReplicaMapScatter/17/command.json):
    {"mode":"build"}    import the 4 meshes, bind the existing MICs, spawn the 4 actors, save the level
    {"mode":"verify"}   read the 4 meshes, 5 MICs and 4 actors back
"""
import base64
import hashlib
import json
import math
import os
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
LOCAL_ROOT = os.path.join(PROJECT, "Saved", "ReplicaMapScatter", MAP_ID)
GLTF_DIR = os.path.join(LOCAL_ROOT, "gltf")
PLAN = os.path.join(LOCAL_ROOT, "scatter_plan.json")
LEDGER = os.path.join(LOCAL_ROOT, "ledger.json")
CONVERSION = os.path.join(LOCAL_ROOT, "conversion.json")
BUILD_LEDGER = os.path.join(LOCAL_ROOT, "build.json")
VERIFY_LEDGER = os.path.join(LOCAL_ROOT, "verify.json")
COMMAND = os.path.join(LOCAL_ROOT, "command.json")
LEVEL_PATH = "/Game/Maps/L_ReplicaMap17"
SCATTER_DIR = "/Game/Replica/Map/17_Objects/Scatter"
MESH_DIR = SCATTER_DIR + "/Meshes"
MATERIAL_DIR = "/Game/Replica/Map/17_Objects/Materials"
MASTER_BASE = "/Game/Replica/Map/17_Materials/M_Map17_Base"
MASTER_MASKED = "/Game/Replica/Map/17_Materials/M_Map17_Masked"
TEXTURE_ROOT = "/Game/Replica/Textures/Map"
BASE_TEX_PARAM = "BaseTex"
SCATTER_LABEL_PREFIX = "MX_SCATTER_"
MODELS = ("map_17_greenbush", "map_17_greentree", "map_17_redbush", "map_17_redtree")

INPUTS = {
    "map_17_greenbush.mod": (
        os.path.join(RESEARCH_ROOT, "extracted", "Map", "map_17_greenbush.mod"),
        "7cc12f3f644d5622bf18d3e670042a5f8451c847302acb0a265f4d6214929aca"),
    "map_17_greentree.mod": (
        os.path.join(RESEARCH_ROOT, "extracted", "Map", "map_17_greentree.mod"),
        "4a9b9c61f6675ac967c26af5e6715cb16aae3611d57f665977c74b3a14d3f63f"),
    "map_17_redbush.mod": (
        os.path.join(RESEARCH_ROOT, "extracted", "Map", "map_17_redbush.mod"),
        "9d88eb116dba150e640dff2d050f39a7299fdcc1ea0fb7d1bb4944458a57dae0"),
    "map_17_redtree.mod": (
        os.path.join(RESEARCH_ROOT, "extracted", "Map", "map_17_redtree.mod"),
        "cadf0296317382e0eb4be05d9cabf9ac06c0842b6e5912506b584d1056419583"),
    "17.hfl": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "17.hfl"),
               "2cd9795b1d85715c1c68461b13347ab720c73793b12a41dc78d3cb07a415e5b8"),
    "17.map": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "17.map"),
               "2f2a2ff8f092a9592696e6b906ca02bafc52801c8dff4318e6407c333f66cbfe"),
    "map_objects.jsonl": (os.path.join(DATA_ROOT, "map_objects.jsonl"),
                          "ceb0d99769820b15bf47f28448bf5db544c5ba458f7cee15024af61428127bb9"),
    "texture_assets.jsonl": (TEXTURE_ASSETS,
                             "d5db9fa13ecb0442af369e57ec6b1f7bc611430f4195695afeb65219df7aaabd"),
}

# Frozen measurements from LXJ-471 (`Docs/MAP-FX-17.md` §6) plus the per-model row identity and the
# instance composition measured for LXJ-472.  A change here means the fixed payload moved.
EXPECTED = {
    "map_17_greenbush": {
        "kind": "bush", "chunks": 19, "vertices": 36404, "triangles": 18202,
        "instances": 19, "chunks_per_instance": 1,
        "bounds_min": [3424.9, 2619.5, 6340.2], "bounds_max": [46447.8, 7368.7, 46165.6],
        "row": {"line": 20, "flags": 1000006, "source_name": "Map_17_GreenBush.MOD"},
    },
    "map_17_greentree": {
        "kind": "tree", "chunks": 64, "vertices": 57568, "triangles": 30304,
        "instances": 16, "chunks_per_instance": 4,
        "bounds_min": [2972.5, 1122.8, 1954.6], "bounds_max": [30357.4, 7664.7, 46485.7],
        "row": {"line": 21, "flags": 1000002, "source_name": "Map_17_GreenTree.MOD"},
    },
    "map_17_redbush": {
        "kind": "bush", "chunks": 20, "vertices": 38216, "triangles": 19108,
        "instances": 20, "chunks_per_instance": 1,
        "bounds_min": [3295.1, 1899.3, 8796.2], "bounds_max": [44982.7, 6775.2, 46520.3],
        "row": {"line": 22, "flags": 1000002, "source_name": "Map_17_RedBush.MOD"},
    },
    "map_17_redtree": {
        "kind": "tree", "chunks": 92, "vertices": 76590, "triangles": 40480,
        "instances": 23, "chunks_per_instance": 4,
        "bounds_min": [2864.9, 1080.6, 1473.3], "bounds_max": [44234.3, 8825.1, 47318.1],
        "row": {"line": 56, "flags": 1000002, "source_name": "Map_17_RedTree.MOD"},
    },
}

# Measured tolerances (see Docs/MAP-SCATTER-17.md): chunk bbox centre vs NODE_TM translation
# max 284.0 cm; applying NODE_TM a second time moves the centre by at least 9,097 cm.
WORLD_CENTER_TOLERANCE_CM = 300.0
DOUBLE_TRANSFORM_MIN_CM = 2000.0
INSTANCE_CLUSTER_CM = 300.0
INSTANCE_MIN_SEPARATION_CM = 600.0
# Tree bases measured at -445..+42 cm against the HFL terrain (roots are buried a few metres);
# bushes sit on/near STM structures so only a wide sanity range is recorded, not gated as terrain.
TREE_GROUND_RANGE_CM = (-500.0, 50.0)
BUSH_GROUND_RANGE_CM = (-900.0, 1500.0)

INTERCHANGE_INVALID = "\"' ,/.:|&!~\n\r\t@#(){}[]=;^%$`"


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


def sanitize_interchange_name(name):
    return "".join("_" if ch in INTERCHANGE_INVALID else ch for ch in str(name)) or "Null"


def exporter():
    tools_dir = os.path.join(PROJECT, "Tools")
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import export_mod_gltf  # noqa: E402 - verified MOD layout used by LXJ-470
    return export_mod_gltf


# --------------------------------------------------------------------------- data side

def check_inputs():
    hashes = {}
    mismatches = []
    for name, (path, expected) in INPUTS.items():
        actual = sha256_file(path) if os.path.exists(path) else None
        hashes[name] = actual
        if actual != expected:
            mismatches.append(name)
    return hashes, mismatches


def texture_index():
    rows = read_jsonl(INPUTS["texture_assets.jsonl"][0])
    priority = {"dds": 3, "tif": 2, "tiff": 2, "tga": 1}
    best = {}
    for row in rows:
        path = str(row.get("object_path", ""))
        if not path.startswith(TEXTURE_ROOT + "/"):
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


def load_heights():
    with open(INPUTS["17.hfl"][0], "rb") as handle:
        data = handle.read()
    left, top, right, bottom, face_size = struct.unpack_from("<5f", data, 4)
    nx, nz = struct.unpack_from("<2I", data, 56)
    heights = struct.unpack_from("<%df" % (nx * nz), data, 112)
    return {"left": left, "top": top, "right": right, "bottom": bottom,
            "face_size": face_size, "nx": nx, "nz": nz, "heights": heights}


def terrain_height(terrain, x, z):
    fx = (x - terrain["left"]) / terrain["face_size"]
    fz = (z - terrain["top"]) / terrain["face_size"]
    nx, nz = terrain["nx"], terrain["nz"]
    if fx < 0 or fz < 0 or fx >= nx - 1 or fz >= nz - 1:
        return None
    ix = int(math.floor(fx))
    iz = int(math.floor(fz))
    tx = fx - ix
    tz = fz - iz
    h = terrain["heights"]
    h00 = h[ix + iz * nx]
    h10 = h[ix + 1 + iz * nx]
    h01 = h[ix + (iz + 1) * nx]
    h11 = h[ix + 1 + (iz + 1) * nx]
    return h00 * (1 - tx) * (1 - tz) + h10 * tx * (1 - tz) + h01 * (1 - tx) * tz \
        + h11 * tx * tz


def model_materials(stem, textures):
    """Diffuse carries the colour for the scatter leaves; opacity is the mask (same alpha channel).

    LXJ-470 used the opacity texture as BaseTex, which turned the green Pfefab variants (diffuse
    leaves_6..9) red (opacity leaves_1..4).  Alpha channels of each Pfefab leaf pair are identical
    (measured 0/16384 pixels differing by >8), so masked + BaseTex = diffuse is enough.  The red
    variants have diffuse == opacity and keep their existing MICs; the bark also has diffuse == opacity.
    """
    E = exporter()
    records = E.parse_materials(INPUTS[stem + ".mod"][0])
    result = []
    seen_slots = set()
    for index, record in enumerate(records):
        diffuse = (record.get("diffuse") or "").strip()
        opacity = (record.get("opacity") or "").strip()
        diffuse_stem = os.path.splitext(diffuse)[0].lower() if diffuse else ""
        opacity_stem = os.path.splitext(opacity)[0].lower() if opacity else ""
        if diffuse_stem and opacity_stem and diffuse_stem != opacity_stem \
                and not diffuse_stem.startswith(("pfefab_tree_leaves_", "pfefab_grass_")):
            raise ValueError("%s material %d unexpected colour pair diffuse=%r opacity=%r"
                             % (stem, index, diffuse, opacity))
        chosen = diffuse or opacity
        if not chosen:
            raise ValueError("%s material %d has no diffuse/opacity texture" % (stem, index))
        source_stem = os.path.splitext(chosen)[0].lower()
        if source_stem not in textures:
            raise ValueError("%s material %d texture missing from %s: %s"
                             % (stem, index, TEXTURE_ROOT, chosen))
        gltf_name = diffuse or record.get("name") or "material"
        slot_name = sanitize_interchange_name(gltf_name)
        if slot_name in seen_slots:
            raise ValueError("%s duplicate slot name %r" % (stem, slot_name))
        seen_slots.add(slot_name)
        result.append({
            "index": index,
            "gltf_material_name": gltf_name,
            "slot_name": slot_name,
            "source_material": record.get("name") or "",
            "diffuse": diffuse,
            "opacity": opacity,
            "color_source": "diffuse" if diffuse else "opacity",
            "texture_stem": source_stem,
            "texture_asset": textures[source_stem],
            "masked": bool(opacity),
            "mic_asset": MATERIAL_DIR + "/MI_" + source_stem,
        })
    return result


def _bbox(points):
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    zs = [p[2] for p in points]
    return [min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)], \
        [(min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5]


def analyze_model(stem, terrain, textures):
    E = exporter()
    spec = EXPECTED[stem]
    objects = E.parse(INPUTS[stem + ".mod"][0])
    if any(o["marker"] != E.MESH_MARKER for o in objects):
        raise ValueError("%s has non-mesh objects" % stem)
    materials = model_materials(stem, textures)
    chunks = []
    offsets = []
    double_moves = []
    total_vertices = 0
    total_triangles = 0
    all_positions = []
    for o in objects:
        positions = o["positions"]
        total_vertices += o["vertex_num"]
        all_positions.extend(positions)
        low, high, centre = _bbox(positions)
        tm = o["node_tm"]
        own = [abs(centre[0] - tm[1]), abs(centre[2] - tm[3])]
        offsets.append(max(own))
        moved = E.transform_points(positions, tm, True)
        _low2, _high2, centre2 = _bbox(moved)
        double_moves.append(math.dist(centre, centre2))
        triangles = 0
        # group material index counts from the end (verified by LXJ-470 and here by chunk names:
        # Bark/Root chunks resolve to the bark diffuse, Leaf/Bush chunks to leaf diffuses).
        chunk_is_bark = "bark" in o["name"].lower() or o["name"].lower().startswith("root")
        for group_mtl, group_start, group_faces in o["groups"]:
            index = len(materials) - 1 - group_mtl
            if not 0 <= index < len(materials):
                raise ValueError("%s chunk %s group %d out of material range"
                                 % (stem, o["name"], group_mtl))
            is_bark = "bark" in materials[index]["diffuse"].lower()
            if is_bark != chunk_is_bark:
                raise ValueError("%s chunk %s maps to %s (bark mismatch)"
                                 % (stem, o["name"], materials[index]["diffuse"]))
            triangles += group_faces
        total_triangles += triangles
        chunks.append({
            "name": o["name"],
            "anchor": [tm[1], tm[3]],
            "chunks": o["vertex_num"],
            "triangles": triangles,
            "bounds_min_cm": [round(v, 2) for v in low],
            "bounds_max_cm": [round(v, 2) for v in high],
            "node_tm_translation": [round(tm[1], 2), round(tm[2], 2), round(tm[3], 2)],
            "centre_offset_cm": round(max(own), 2),
        })
    if len(chunks) != spec["chunks"] or total_vertices != spec["vertices"] \
            or total_triangles != spec["triangles"]:
        raise ValueError("%s counts differ: chunks=%d vertices=%d triangles=%d"
                         % (stem, len(chunks), total_vertices, total_triangles))
    raw_low, raw_high, _centre = _bbox(all_positions)
    if any(abs(raw_low[i] - spec["bounds_min"][i]) > 0.05 for i in range(3)) \
            or any(abs(raw_high[i] - spec["bounds_max"][i]) > 0.05 for i in range(3)):
        raise ValueError("%s raw bounds differ: %s..%s" % (stem, raw_low, raw_high))
    if max(offsets) > WORLD_CENTER_TOLERANCE_CM:
        raise ValueError("%s chunk centre is > %.0f cm from NODE_TM translation (%.1f)"
                         % (stem, WORLD_CENTER_TOLERANCE_CM, max(offsets)))
    if min(double_moves) < DOUBLE_TRANSFORM_MIN_CM:
        raise ValueError("%s applying NODE_TM again moves a chunk by only %.1f cm"
                         % (stem, min(double_moves)))
    # Instance clusters by NODE_TM x/z anchor.
    clusters = []
    for chunk in chunks:
        x, z = chunk["anchor"]
        for cluster in clusters:
            if abs(cluster["anchor"][0] - x) <= INSTANCE_CLUSTER_CM \
                    and abs(cluster["anchor"][1] - z) <= INSTANCE_CLUSTER_CM:
                cluster["chunks"].append(chunk)
                break
        else:
            clusters.append({"anchor": [x, z], "chunks": [chunk]})
    separation = min((math.hypot(a["anchor"][0] - b["anchor"][0],
                                a["anchor"][1] - b["anchor"][1])
                      for i, a in enumerate(clusters) for b in clusters[i + 1:]), default=0.0)
    if separation <= INSTANCE_MIN_SEPARATION_CM:
        raise ValueError("%s instance anchors only %.1f cm apart" % (stem, separation))
    if len(clusters) != spec["instances"]:
        raise ValueError("%s instances %d != %d" % (stem, len(clusters), spec["instances"]))
    instances = []
    residuals = []
    for cluster in clusters:
        names = sorted(chunk["name"] for chunk in cluster["chunks"])
        if len(cluster["chunks"]) != spec["chunks_per_instance"]:
            raise ValueError("%s instance %s has %d chunks" % (stem, names, len(cluster["chunks"])))
        points_y = [chunk["bounds_min_cm"][1] for chunk in cluster["chunks"]]
        high_y = max(chunk["bounds_max_cm"][1] for chunk in cluster["chunks"])
        ground = terrain_height(terrain, cluster["anchor"][0], cluster["anchor"][1])
        if ground is None:
            raise ValueError("%s instance at %s outside HFL" % (stem, cluster["anchor"]))
        residual = min(points_y) - ground
        residuals.append(residual)
        instances.append({
            "anchor_cm": [round(cluster["anchor"][0], 2), round(cluster["anchor"][1], 2)],
            "chunk_count": len(names),
            "chunk_names": names,
            "bounds_min_cm": [round(min(c["bounds_min_cm"][i] for c in cluster["chunks"]), 2)
                              for i in range(3)],
            "bounds_max_cm": [round(max(c["bounds_max_cm"][i] for c in cluster["chunks"]), 2)
                              for i in range(3)],
            "base_y_cm": round(min(points_y), 2),
            "top_y_cm": round(high_y, 2),
            "hfl_cm": round(ground, 2),
            "base_minus_hfl_cm": round(residual, 2),
        })
    low_range, high_range = TREE_GROUND_RANGE_CM if spec["kind"] == "tree" else BUSH_GROUND_RANGE_CM
    if min(residuals) < low_range or max(residuals) > high_range:
        raise ValueError("%s instance ground residuals %.0f..%.0f outside %.0f..%.0f"
                         % (stem, min(residuals), max(residuals), low_range, high_range))
    row = next((item for item in read_jsonl(INPUTS["map_objects.jsonl"][0])
                if str(item.get("source_name", "")).lower() == spec["row"]["source_name"].lower()), None)
    if row is None:
        raise ValueError("%s row %s missing" % (stem, spec["row"]["source_name"]))
    expected_row = spec["row"]
    if row.get("line") != expected_row["line"] or row.get("flags") != expected_row["flags"] \
            or [float(v) for v in row.get("translation_3", [])] != [0.0, 0.0, 0.0] \
            or [float(v) for v in row.get("scale_3", [])] != [1.0, 1.0, 1.0] \
            or [float(v) for v in row.get("rotation_4", [])] != [0.0, 1.0, 0.0, 0.0]:
        raise ValueError("%s GX_OBJECT row is not identity: %r" % (stem, row))
    return {
        "name": stem,
        "mod": stem + ".mod",
        "gltf": "gltf/%s.gltf" % stem,
        "mesh_asset": MESH_DIR + "/" + stem,
        "kind": spec["kind"],
        "chunks": len(chunks),
        "vertices": total_vertices,
        "triangles": total_triangles,
        "bounds_min_cm": [round(v, 2) for v in raw_low],
        "bounds_max_cm": [round(v, 2) for v in raw_high],
        "world_baked": {
            "centre_offset_max_cm": round(max(offsets), 2),
            "double_transform_min_cm": round(min(double_moves), 2),
            "centre_tolerance_cm": WORLD_CENTER_TOLERANCE_CM,
        },
        "instances_count": len(instances),
        "chunks_per_instance": spec["chunks_per_instance"],
        "instance_separation_min_cm": round(separation, 2),
        "instances": instances,
        "ground_residual_cm": {"min": round(min(residuals), 2), "max": round(max(residuals), 2)},
        "materials": materials,
        "source_row": {"line": row.get("line"), "flags": row.get("flags"),
                       "source_name": row.get("source_name"),
                       "translation_3": row.get("translation_3"),
                       "rotation_4": row.get("rotation_4"), "scale_3": row.get("scale_3")},
    }


def build_plan():
    hashes, mismatches = check_inputs()
    if mismatches:
        raise ValueError("input hash mismatch: %s" % mismatches)
    textures = texture_index()
    terrain = load_heights()
    models = []
    material_assets = {}
    for stem in MODELS:
        model = analyze_model(stem, terrain, textures)
        models.append(model)
        for material in model["materials"]:
            key = material["texture_stem"]
            entry = {
                "stem": key,
                "asset": material["mic_asset"],
                "name": "MI_" + key,
                "texture_asset": material["texture_asset"],
                "masked": material["masked"],
                "master": MASTER_MASKED if material["masked"] else MASTER_BASE,
            }
            old = material_assets.get(key)
            if old is not None and old["masked"] != entry["masked"]:
                raise ValueError("texture %s used as both masked and opaque" % key)
            material_assets[key] = entry
    actors = []
    for model in models:
        low = model["bounds_min_cm"]
        high = model["bounds_max_cm"]
        actors.append({
            "label": SCATTER_LABEL_PREFIX + model["name"],
            "model": model["name"],
            "mesh_asset": model["mesh_asset"],
            "location": [0.0, 0.0, 0.0],
            "rotation": [0.0, 0.0, 0.0],
            "scale": [1.0, 1.0, 1.0],
            "cast_shadow": not bool(int(model.get("source_row", {}).get("flags") or 0) & 0x2),
            # UE = (client x, -client z, client y); an identity actor must report exactly this box.
            "bounds_origin": [round((low[0] + high[0]) * 0.5, 2),
                              round(-(low[2] + high[2]) * 0.5, 2),
                              round((low[1] + high[1]) * 0.5, 2)],
            "bounds_extent": [round((high[0] - low[0]) * 0.5, 2),
                              round((high[2] - low[2]) * 0.5, 2),
                              round((high[1] - low[1]) * 0.5, 2)],
        })
    plan = {
        "schema_version": 1,
        "map": MAP_ID,
        "inputs": hashes,
        "coordinate_contract": "UE location = (client x, -client z, client y); MOD chunk vertices are world "
                               "client cm; glTF = (x, y, -z) * 0.01; no NODE_TM, no pivot re-base, no X mirror; "
                               "triangle reversed (a,b,c -> a,c,b); UV = (u, 1-v)",
        "models": models,
        "material_assets": [material_assets[key] for key in sorted(material_assets)],
        "actors": actors,
        "counts": {
            "models": len(models),
            "chunks": sum(model["chunks"] for model in models),
            "vertices": sum(model["vertices"] for model in models),
            "triangles": sum(model["triangles"] for model in models),
            "instances": sum(model["instances_count"] for model in models),
            "slots": sum(len(model["materials"]) for model in models),
            "mics": len(material_assets),
            "actors": len(actors),
            "cast_shadow_off": sum(1 for actor in actors if not actor["cast_shadow"]),
            "cast_shadow_on": sum(1 for actor in actors if actor["cast_shadow"]),
        },
    }
    return plan


def plan_sha(plan):
    return sha256_bytes(canonical(plan).encode("utf-8"))


# --------------------------------------------------------------------------------------- glTF

def _gltf_material(name):
    return {
        "name": name,
        "doubleSided": True,
        "pbrMetallicRoughness": {"baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                                 "metallicFactor": 0.0, "roughnessFactor": 1.0},
    }


def build_gltf(model, objects):
    E = exporter()
    materials = model["materials"]
    bins = {}
    for obj in objects:
        vertex_num = obj["vertex_num"]
        uv_list = obj["uvs"][:vertex_num]
        if len(uv_list) < vertex_num:
            uv_list = uv_list + [(0.0, 0.0)] * (vertex_num - len(uv_list))
        for group_mtl, group_start, group_faces in obj["groups"]:
            index = len(materials) - 1 - group_mtl
            triangles = obj["triangles"][group_start:group_start + group_faces]
            if not triangles:
                continue
            bucket = bins.setdefault(index, {"positions": [], "normals": [], "uvs": [],
                                             "indices": [], "count": 0})
            base = bucket["count"]
            bucket["positions"].extend(
                value for p in obj["positions"] for value in (p[0] * 0.01, p[1] * 0.01, -p[2] * 0.01))
            bucket["normals"].extend(
                value for n in obj["normals"] for value in (n[0], n[1], -n[2]))
            bucket["uvs"].extend(
                value for u, v in uv_list for value in (u, 1.0 - v))
            bucket["indices"].extend(
                value for tri in triangles for value in (base + tri[0], base + tri[2], base + tri[1]))
            bucket["count"] += vertex_num
    if not bins:
        raise ValueError("%s has no triangles" % model["name"])
    binary = bytearray()
    views = []
    accessors = []

    def add_view(raw, target=None):
        while len(binary) % 4:
            binary.append(0)
        view = {"buffer": 0, "byteOffset": len(binary), "byteLength": len(raw)}
        if target:
            view["target"] = target
        binary.extend(raw)
        views.append(view)
        return len(views) - 1

    def add_accessor(view, component_type, count, kind, extra=None):
        accessor = {"bufferView": view, "componentType": component_type,
                    "count": count, "type": kind}
        if extra:
            accessor.update(extra)
        accessors.append(accessor)
        return len(accessors) - 1

    def floats(values):
        return struct.pack("<%df" % len(values), *values)

    primitives = []
    stats = {"vertices": 0, "triangles": 0, "primitive_count": 0, "used_slots": set(),
             "bounds_min": [float("inf")] * 3, "bounds_max": [float("-inf")] * 3}
    for index in sorted(bins):
        bucket = bins[index]
        count = bucket["count"]
        positions = bucket["positions"]
        pos_min = [min(positions[i::3]) for i in range(3)]
        pos_max = [max(positions[i::3]) for i in range(3)]
        pos_view = add_view(floats(positions), 34962)
        pos_acc = add_accessor(pos_view, 5126, count, "VEC3", {"min": pos_min, "max": pos_max})
        norm_view = add_view(floats(bucket["normals"]), 34962)
        norm_acc = add_accessor(norm_view, 5126, count, "VEC3")
        uv_view = add_view(floats(bucket["uvs"]), 34962)
        uv_acc = add_accessor(uv_view, 5126, count, "VEC2")
        indices = bucket["indices"]
        max_index = max(indices)
        if max_index <= 0xFFFF:
            index_bytes = struct.pack("<%dH" % len(indices), *indices)
            index_type = 5123
        else:
            index_bytes = struct.pack("<%dI" % len(indices), *indices)
            index_type = 5125
        idx_view = add_view(index_bytes, 34963)
        idx_acc = add_accessor(idx_view, index_type, len(indices), "SCALAR")
        primitives.append({"attributes": {"POSITION": pos_acc, "NORMAL": norm_acc,
                                          "TEXCOORD_0": uv_acc},
                           "indices": idx_acc, "material": index, "mode": 4})
        stats["vertices"] += count
        stats["triangles"] += len(indices) // 3
        stats["primitive_count"] += 1
        stats["used_slots"].add(materials[index]["slot_name"])
        for axis in range(3):
            stats["bounds_min"][axis] = min(stats["bounds_min"][axis], pos_min[axis])
            stats["bounds_max"][axis] = max(stats["bounds_max"][axis], pos_max[axis])
    source_name = model["name"]
    gltf = {
        "asset": {"version": "2.0", "generator": "LingXuJie replica map scatter exporter (LXJ-472)"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": source_name, "mesh": 0}],
        "meshes": [{"name": source_name, "primitives": primitives}],
        "materials": [_gltf_material(m["gltf_material_name"]) for m in materials],
        "accessors": accessors,
        "bufferViews": views,
        "buffers": [{"byteLength": len(binary),
                     "uri": "data:application/octet-stream;base64,"
                            + base64.b64encode(bytes(binary)).decode("ascii")}],
    }
    return gltf, stats


def convert_model(model):
    E = exporter()
    objects = E.parse(INPUTS[model["mod"]][0])
    gltf, stats = build_gltf(model, objects)
    encoded = json.dumps(gltf, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    stats["gltf"] = model["gltf"]
    stats["gltf_sha256"] = sha256_bytes(encoded)
    stats["bytes"] = len(encoded)
    stats["material_names"] = [m["gltf_material_name"] for m in model["materials"]]
    stats["used_slot_names"] = sorted(stats["used_slots"])
    del stats["used_slots"]
    stats["bounds_min"] = [round(v, 6) for v in stats["bounds_min"]]
    stats["bounds_max"] = [round(v, 6) for v in stats["bounds_max"]]
    return encoded, stats


def write_data():
    plan = build_plan()
    os.makedirs(GLTF_DIR, exist_ok=True)
    models = {}
    for model in plan["models"]:
        encoded, stats = convert_model(model)
        with open(os.path.join(PROJECT, LOCAL_ROOT, model["gltf"]), "wb") as handle:
            handle.write(encoded)
        models[model["name"]] = stats
    write_json(PLAN, plan)
    write_json(LEDGER, {
        "schema_version": 1, "map": MAP_ID, "inputs": plan["inputs"],
        "plan_sha256": plan_sha(plan), "counts": plan["counts"],
    })
    conversion = {
        "schema_version": 1,
        "map": MAP_ID,
        "plan_sha256": plan_sha(plan),
        "models": models,
        "totals": {
            "models": len(models),
            "gltf_vertices": sum(row["vertices"] for row in models.values()),
            "gltf_triangles": sum(row["triangles"] for row in models.values()),
            "primitives": sum(row["primitive_count"] for row in models.values()),
            "gltf_sha256": {name: row["gltf_sha256"] for name, row in sorted(models.items())},
        },
    }
    write_json(CONVERSION, conversion)
    return plan, conversion


def mode_verify_inputs():
    hashes, mismatches = check_inputs()
    if mismatches:
        log("INPUT_HASH_MISMATCH: %d" % len(mismatches))
        log("INPUTS: FAIL (changed: %s)" % ", ".join(mismatches))
        return 1
    plan = build_plan()
    write_json(PLAN, plan)
    write_json(LEDGER, {
        "schema_version": 1, "map": MAP_ID, "inputs": hashes,
        "plan_sha256": plan_sha(plan), "counts": plan["counts"],
    })
    counts = plan["counts"]
    offset_max = max(model["world_baked"]["centre_offset_max_cm"] for model in plan["models"])
    double_min = min(model["world_baked"]["double_transform_min_cm"] for model in plan["models"])
    tree_ranges = [model["ground_residual_cm"] for model in plan["models"] if model["kind"] == "tree"]
    bush_ranges = [model["ground_residual_cm"] for model in plan["models"] if model["kind"] == "bush"]
    log("INPUT_HASH_MISMATCH: 0")
    log("MODELS: %d" % counts["models"])
    log("CHUNKS: %d" % counts["chunks"])
    log("VERTICES: %d" % counts["vertices"])
    log("TRIANGLES: %d" % counts["triangles"])
    log("INSTANCES: %d" % counts["instances"])
    log("WORLD_CENTER_OFFSET_MAX_CM: %.1f" % offset_max)
    log("DOUBLE_TRANSFORM_MIN_CM: %.1f" % double_min)
    log("TREE_GROUND_RESIDUAL_CM: %.0f..%.0f" % (
        min(row["min"] for row in tree_ranges), max(row["max"] for row in tree_ranges)))
    log("BUSH_GROUND_RESIDUAL_CM: %.0f..%.0f" % (
        min(row["min"] for row in bush_ranges), max(row["max"] for row in bush_ranges)))
    log("SLOTS: %d" % counts["slots"])
    log("MICS: %d" % counts["mics"])
    log("SHADOW_OFF: %d / SHADOW_ON: %d" % (counts["cast_shadow_off"], counts["cast_shadow_on"]))
    log("TEXTURES_MISSING: 0")
    log("WORLD_BAKED: PASS")
    log("INPUTS: PASS")
    return 0


def mode_convert():
    plan, conversion = write_data()
    log("GLTF_WRITTEN: %d" % conversion["totals"]["models"])
    log("GLTF_VERTICES: %d" % conversion["totals"]["gltf_vertices"])
    log("GLTF_TRIANGLES: %d" % conversion["totals"]["gltf_triangles"])
    log("PRIMITIVES: %d" % conversion["totals"]["primitives"])
    log("SCATTER_PLAN_SHA256: %s" % plan_sha(plan))
    log("CONVERT: PASS")
    return 0


def mode_verify_data():
    previous_plan = None
    previous_conversion = None
    if os.path.exists(PLAN):
        previous_plan = read_json(PLAN)
    if os.path.exists(CONVERSION):
        previous_conversion = read_json(CONVERSION)
    plan, conversion = write_data()
    changed = 0
    if previous_plan is not None and canonical(previous_plan) != canonical(plan):
        changed = 1
    if previous_conversion is not None and canonical(previous_conversion) != canonical(conversion):
        changed = 1
    log("RERUN_CHANGED: %d" % changed)
    log("SCATTER_PLAN_SHA256: %s" % plan_sha(plan))
    log("GLTF_SHA256: %s" % ",".join(
        "%s=%s" % (name, row["gltf_sha256"]) for name, row in sorted(conversion["models"].items())))
    log("SCATTER_PLAN_VERIFY: %s" % ("PASS" if changed == 0 else "FAIL"))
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
    pipeline.set_editor_property("pipeline_display_name", "LXJ472 map scatter world-baked")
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


def mic_ok(mic, entry):
    if mic is None or not isinstance(mic, unreal.MaterialInstanceConstant):
        return False, "class"
    parent = mic.get_editor_property("parent")
    if asset_path(parent) != normalize_object_path(entry["master"]):
        return False, "parent"
    texture = unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(
        mic, BASE_TEX_PARAM)
    if asset_path(texture) != normalize_object_path(entry["texture_asset"]):
        return False, "base_tex"
    return True, None


def mesh_slots(mesh):
    slots = mesh.get_editor_property("static_materials")
    rows = []
    for slot in slots:
        name = str(slot.get_editor_property("material_slot_name"))
        material = slot.get_editor_property("material_interface")
        rows.append((name, asset_path(material)))
    return rows


def import_mesh(model):
    asset = model["mesh_asset"]
    if asset_exists(asset):
        mesh = unreal.load_asset(asset)
        if mesh is not None and isinstance(mesh, unreal.StaticMesh):
            return 0, None
        return 0, "existing asset is not a StaticMesh: %s" % asset
    task = unreal.AssetImportTask()
    task.filename = os.path.join(PROJECT, LOCAL_ROOT, model["gltf"])
    task.destination_path = MESH_DIR
    task.destination_name = model["name"]
    task.automated = True
    task.save = True
    task.replace_existing = False
    task.set_editor_property("options", make_override())
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as error:  # noqa: BLE001
        return 0, "import_asset_tasks: %s: %s" % (type(error).__name__, error)
    mesh = unreal.load_asset(asset)
    if mesh is None or not isinstance(mesh, unreal.StaticMesh):
        return 0, "import failed: %s" % asset
    return 1, None


def bind_slots(model):
    mesh = unreal.load_asset(model["mesh_asset"])
    if mesh is None or not isinstance(mesh, unreal.StaticMesh):
        return 0, ["mesh missing: %s" % model["mesh_asset"]]
    by_name = {}
    for material in model["materials"]:
        by_name[material["slot_name"]] = material["mic_asset"]
        by_name[material["slot_name"].lower()] = material["mic_asset"]
    slots = mesh_slots(mesh)
    changed = 0
    problems = []
    for index, (name, current) in enumerate(slots):
        mic_path = by_name.get(name) or by_name.get(name.lower())
        if mic_path is None:
            problems.append("%s slot %d %r has no planned MIC" % (model["name"], index, name))
            continue
        if current != normalize_object_path(mic_path):
            mic = unreal.load_asset(mic_path)
            if mic is None:
                problems.append("%s slot %d MIC missing %s" % (model["name"], index, mic_path))
                continue
            mesh.set_material(index, mic)
            changed += 1
    if changed:
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    after = mesh_slots(mesh)
    for index, (name, current) in enumerate(after):
        mic_path = by_name.get(name) or by_name.get(name.lower())
        if mic_path is None or current != normalize_object_path(mic_path):
            problems.append("%s slot %d not bound to planned MIC (%s -> %s)"
                            % (model["name"], index, name, current))
    return changed, problems


def verify_assets(plan, check_geometry=True):
    problems = []
    mic_ok_count = 0
    for entry in plan["material_assets"]:
        mic = unreal.load_asset(entry["asset"]) if asset_exists(entry["asset"]) else None
        ok, why = mic_ok(mic, entry)
        if ok:
            mic_ok_count += 1
        else:
            problems.append("MIC %s: %s" % (entry["asset"], why))
    conversion = read_json(CONVERSION)["models"] if os.path.exists(CONVERSION) else {}
    mesh_count = 0
    slot_count = 0
    for model in plan["models"]:
        stem = model["name"]
        mesh = unreal.load_asset(model["mesh_asset"]) if asset_exists(model["mesh_asset"]) else None
        if mesh is None or not isinstance(mesh, unreal.StaticMesh):
            problems.append("mesh missing: %s" % model["mesh_asset"])
            continue
        mesh_count += 1
        slots = mesh_slots(mesh)
        expected = {material["slot_name"]: material["mic_asset"] for material in model["materials"]}
        expected_names = sorted(expected)
        actual_names = sorted(name for name, _current in slots)
        if actual_names != expected_names:
            problems.append("%s slot names %s != %s" % (stem, actual_names, expected_names))
        for index, (name, current) in enumerate(slots):
            mic_path = expected.get(name)
            if mic_path is None or current != normalize_object_path(mic_path):
                problems.append("%s slot %d wrong: %s -> %s (expected %s)"
                                % (stem, index, name, current, mic_path))
            else:
                slot_count += 1
        if check_geometry and stem in conversion:
            try:
                description = mesh.get_static_mesh_description(0)
                vertex_count = description.get_vertex_count()
                triangle_count = description.get_triangle_count()
                if vertex_count != conversion[stem]["vertices"]:
                    problems.append("%s vertices %d != %d"
                                    % (stem, vertex_count, conversion[stem]["vertices"]))
                if triangle_count != conversion[stem]["triangles"]:
                    problems.append("%s triangles %d != %d"
                                    % (stem, triangle_count, conversion[stem]["triangles"]))
            except Exception as error:  # noqa: BLE001
                problems.append("%s geometry API: %s: %s" % (stem, type(error).__name__, error))
    return {"meshes": mesh_count, "mics": mic_ok_count, "slots": slot_count, "problems": problems}


def remove_scatter_actors():
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    removed = 0
    for actor in list(actors.get_all_level_actors()):
        if actor.get_actor_label().startswith(SCATTER_LABEL_PREFIX):
            if actors.destroy_actor(actor):
                removed += 1
    return removed


def verify_placements(plan):
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = subsystem.get_all_level_actors()
    by_label = {actor.get_actor_label(): actor for actor in actors}
    scatter_labels = {actor.get_actor_label() for actor in actors
                      if actor.get_actor_label().startswith(SCATTER_LABEL_PREFIX)}
    expected_labels = {row["label"] for row in plan["actors"]}
    problems = []
    shadow_mismatch = 0
    rows = []
    for row in plan["actors"]:
        actor = by_label.get(row["label"])
        if actor is None or actor.get_class().get_name() != "StaticMeshActor":
            problems.append("%s missing/wrong class" % row["label"])
            continue
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if component is None:
            problems.append("%s no StaticMeshComponent" % row["label"])
            continue
        mesh = component.get_editor_property("static_mesh")
        mesh_path = asset_path(mesh)
        location = actor.get_actor_location()
        rotation = actor.get_actor_rotation()
        scale = actor.get_actor_scale3d()
        cast_shadow = component.get_editor_property("cast_shadow")
        here = [round(location.x, 4), round(location.y, 4), round(location.z, 4)]
        rot = [round(rotation.roll, 4), round(rotation.pitch, 4), round(rotation.yaw, 4)]
        scl = [round(scale.x, 4), round(scale.y, 4), round(scale.z, 4)]
        if mesh_path != normalize_object_path(row["mesh_asset"]):
            problems.append("%s mesh %s != %s" % (row["label"], mesh_path, row["mesh_asset"]))
        if any(abs(a - b) > 0.01 for a, b in zip(here, row["location"])):
            problems.append("%s location %s != %s" % (row["label"], here, row["location"]))
        if any(abs(a - b) > 0.01 for a, b in zip(rot, row["rotation"])):
            problems.append("%s rotation %s != %s" % (row["label"], rot, row["rotation"]))
        if any(abs(a - b) > 0.0001 for a, b in zip(scl, row["scale"])):
            problems.append("%s scale %s != %s" % (row["label"], scl, row["scale"]))
        if bool(cast_shadow) != bool(row["cast_shadow"]):
            shadow_mismatch += 1
            problems.append("%s cast_shadow %s != %s"
                            % (row["label"], bool(cast_shadow), row["cast_shadow"]))
        bounds_origin = None
        bounds_extent = None
        try:
            bounds = actor.get_actor_bounds(False)
            origin, extent = bounds[0], bounds[1]
            bounds_origin = [round(origin.x, 2), round(origin.y, 2), round(origin.z, 2)]
            bounds_extent = [round(extent.x, 2), round(extent.y, 2), round(extent.z, 2)]
            if any(abs(a - b) > 1.0 for a, b in zip(bounds_origin, row["bounds_origin"])):
                problems.append("%s bounds origin %s != %s"
                                % (row["label"], bounds_origin, row["bounds_origin"]))
            if any(abs(a - b) > 1.0 for a, b in zip(bounds_extent, row["bounds_extent"])):
                problems.append("%s bounds extent %s != %s"
                                % (row["label"], bounds_extent, row["bounds_extent"]))
        except Exception as error:  # noqa: BLE001
            problems.append("%s get_actor_bounds: %s: %s"
                            % (row["label"], type(error).__name__, error))
        rows.append({"label": row["label"], "mesh": mesh_path, "location": here,
                     "rotation": rot, "scale": scl, "bounds_origin": bounds_origin,
                     "bounds_extent": bounds_extent, "cast_shadow": bool(cast_shadow)})
    extra = sorted(scatter_labels - expected_labels)
    for label in extra:
        problems.append("extra scatter actor %s" % label)
    rows.sort(key=lambda item: item["label"])
    return {"scatter_actors": len(scatter_labels), "extra": extra, "problems": problems,
            "shadow_mismatch": shadow_mismatch,
            "actors": rows, "level_actors": len(actors)}


def verify_ue(plan):
    assets = verify_assets(plan, check_geometry=True)
    placement = verify_placements(plan)
    class_counts = {}
    for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        name = actor.get_class().get_name()
        class_counts[name] = class_counts.get(name, 0) + 1
    expected_counts = {"StaticMeshActor": 263, "DirectionalLight": 2, "SkyLight": 1,
                       "SkyAtmosphere": 1, "PointLight": 17, "PostProcessVolume": 1,
                       "ExponentialHeightFog": 1}
    class_mismatch = sum(1 for key, value in expected_counts.items()
                         if class_counts.get(key, 0) != value)
    problems = assets["problems"] + placement["problems"]
    manifest = {
        "meshes": assets["meshes"], "mics": assets["mics"], "slots": assets["slots"],
        "actors": placement["actors"], "class_counts": class_counts,
        "plan_sha256": plan_sha(plan),
    }
    manifest_sha = sha256_bytes(canonical(manifest).encode("utf-8"))
    return {"manifest": manifest, "manifest_sha256": manifest_sha, "problems": problems,
            "meshes": assets["meshes"], "mics": assets["mics"], "slots": assets["slots"],
            "scatter_actors": placement["scatter_actors"], "extra": placement["extra"],
            "shadow_mismatch": placement["shadow_mismatch"],
            "level_actors": placement["level_actors"], "class_mismatch": class_mismatch}


def ensure_level():
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if current_level() != LEVEL_PATH:
        if not levels.load_level(LEVEL_PATH):
            return None
    return levels


def mode_build():
    if unreal is None:
        log("SCATTER_BUILD: FAIL (needs the editor)")
        return 1
    try:
        plan, _conversion = write_data()
    except Exception as error:  # noqa: BLE001
        log("SCATTER_BUILD: FAIL (data side: %s: %s)" % (type(error).__name__, error))
        return 1
    levels = ensure_level()
    if levels is None:
        log("SCATTER_BUILD: FAIL (level not loaded)")
        return 1
    failures = []
    imported = 0
    for model in plan["models"]:
        try:
            made, problem = import_mesh(model)
            imported += made
            if problem:
                failures.append(problem)
        except Exception as error:  # noqa: BLE001
            failures.append("mesh %s: %s: %s" % (model["name"], type(error).__name__, error))
    changed_slots = 0
    for model in plan["models"]:
        try:
            count, problems = bind_slots(model)
            changed_slots += count
            failures.extend(problems)
        except Exception as error:  # noqa: BLE001
            failures.append("slots %s: %s: %s" % (model["name"], type(error).__name__, error))
    assets = verify_assets(plan, check_geometry=True)
    failures.extend(assets["problems"])
    if assets["meshes"] != len(plan["models"]) or assets["mics"] != len(plan["material_assets"]):
        for item in failures[:20]:
            log("  SCATTER_PROBLEM: %s" % item)
        log("SCATTER_BUILD: FAIL (assets not ready)")
        return 1
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    removed = remove_scatter_actors()
    spawned = 0
    for row in plan["actors"]:
        mesh = unreal.load_asset(row["mesh_asset"])
        if mesh is None:
            failures.append("mesh missing %s" % row["mesh_asset"])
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
        component.set_editor_property("cast_shadow", row["cast_shadow"])
        actor.set_actor_scale3d(unreal.Vector(*row["scale"]))
        spawned += 1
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
    log("SCATTER_ACTORS_REMOVED: %d" % removed)
    log("MESHES_IMPORTED: %d / SLOTS_BOUND: %d" % (imported, changed_slots))
    log("ACTORS_SPAWNED: %d" % spawned)
    log("MESHES: %d/%d / MICS: %d/%d / SLOTS: %d/%d"
        % (result["meshes"], len(plan["models"]), result["mics"], len(plan["material_assets"]),
           result["slots"], plan["counts"]["slots"]))
    log("SCATTER_ACTORS: %d" % result["scatter_actors"])
    log("SCATTER_SHADOW_OFF: %d / SHADOW_MISMATCH: %d" % (
        sum(1 for row in plan["actors"] if not row["cast_shadow"]), result["shadow_mismatch"]))
    log("SCATTER_MISMATCH: %d / PROBLEMS: %d" % (
        len(result["extra"]) + sum(1 for p in result["problems"] if "missing" in p or "extra" in p),
        len(result["problems"])))
    log("LEVEL_TOTAL_ACTORS: %d / CLASS_MISMATCH: %d"
        % (result["level_actors"], result["class_mismatch"]))
    for item in (failures + result["problems"])[:20]:
        log("  SCATTER_PROBLEM: %s" % item)
    log("LEVEL_SAVED: %s" % saved)
    log("SCATTER_RERUN_CHANGED: %s   SCATTER_LEDGER_SHA256: %s"
        % (rerun_changed, result["manifest_sha256"]))
    write_json(BUILD_LEDGER, {
        "schema_version": 1, "map": MAP_ID, "level": LEVEL_PATH,
        "removed": removed, "imported": imported, "spawned": spawned,
        "manifest_sha256": result["manifest_sha256"], "plan_sha256": plan_sha(plan),
        "problems": failures + result["problems"], "manifest": result["manifest"], "saved": saved,
    })
    ok = (not failures and not result["problems"] and spawned == len(plan["actors"]) and saved
          and result["scatter_actors"] == len(plan["actors"])
          and result["meshes"] == len(plan["models"])
          and result["mics"] == len(plan["material_assets"])
          and result["slots"] == plan["counts"]["slots"]
          and result["level_actors"] == 287 and result["class_mismatch"] == 0
          and rerun_changed in (0, "N/A (first build)"))
    log("SCATTER_BUILD: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_verify_ue():
    if unreal is None:
        log("SCATTER_VERIFY: FAIL (needs the editor)")
        return 1
    try:
        plan, _conversion = write_data()
    except Exception as error:  # noqa: BLE001
        log("SCATTER_VERIFY: FAIL (data side: %s: %s)" % (type(error).__name__, error))
        return 1
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    previous_world = unreal.EditorLevelLibrary.get_editor_world()
    previous_level = previous_world.get_path_name().split(".", 1)[0] if previous_world else None
    previous_camera = editor.get_level_viewport_camera_info() if editor else None
    if current_level() != LEVEL_PATH:
        if not levels.load_level(LEVEL_PATH):
            log("SCATTER_VERIFY: FAIL (level not loaded)")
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
    log("ASSETS: %d/%d" % (result["meshes"], len(plan["models"])))
    log("MICS: %d/%d" % (result["mics"], len(plan["material_assets"])))
    log("SLOTS: %d/%d" % (result["slots"], plan["counts"]["slots"]))
    log("SCATTER_ACTORS: %d" % result["scatter_actors"])
    log("SCATTER_SHADOW_OFF: %d / SHADOW_MISMATCH: %d" % (
        plan["counts"]["cast_shadow_off"], result["shadow_mismatch"]))
    log("SCATTER_MISMATCH: %d / PROBLEMS: %d"
        % (len(result["extra"]) + sum(1 for p in result["problems"]
                                      if "missing" in p or "extra" in p),
           len(result["problems"])))
    log("LEVEL_TOTAL_ACTORS: %d / CLASS_MISMATCH: %d"
        % (result["level_actors"], result["class_mismatch"]))
    for item in result["problems"][:20]:
        log("  SCATTER_VERIFY_PROBLEM: %s" % item)
    log("RERUN_CHANGED: %s   SCATTER_LEDGER_SHA256: %s"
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
    ok = (not result["problems"] and result["meshes"] == len(plan["models"])
          and result["mics"] == len(plan["material_assets"])
          and result["slots"] == plan["counts"]["slots"]
          and result["scatter_actors"] == len(plan["actors"])
          and result["level_actors"] == 287 and result["class_mismatch"] == 0
          and rerun_changed in (0, "N/A (first verify)")
          and bool(restored_level) and restored_camera == 0)
    log("SCATTER_VERIFY: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_status():
    log("PLAN: %s" % ("exists" if os.path.exists(PLAN) else "missing"))
    log("CONVERSION: %s" % ("exists" if os.path.exists(CONVERSION) else "missing"))
    log("BUILD_LEDGER: %s" % ("exists" if os.path.exists(BUILD_LEDGER) else "missing"))
    log("VERIFY_LEDGER: %s" % ("exists" if os.path.exists(VERIFY_LEDGER) else "missing"))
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
    return str(mode).replace("-", "_")


def main():
    try:
        mode = cli()
        if mode == "verify_inputs":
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
