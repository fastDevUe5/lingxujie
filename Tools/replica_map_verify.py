"""LXJ-466/LXJ-758: read the imported map glTF buckets + terrain back from UE and verify them.

Map 17 (Lanzhou, LXJ-466..486) is the default; map 19 (Yumen, LXJ-758) is selected with
`select_map("19")` / `--map 19` / env LXJ_REPLICA_MAP=19.  The 17 constants are the LXJ-466..486
contract; the 19 contract is the geometry-verification level (29 meshes + 3 scaffold actors).

Pure Python (no editor) modes used by Tools/replica_map_import.py:
  * source glTF parsing and expectations (positions/UVs/indices/material names)
  * the data-side freeze check (ledger hash, inputs, outputs, counts)

Editor / commandlet modes (command.json in Saved/ReplicaMapImport/<map>):
  * "verify": verify all static meshes under /Game/Replica/Map/<map> against their glTF
  * "level":  reopen /Game/Maps/L_ReplicaMap<map>, count its actors, then restore the previous
              level and viewport camera

Measured contract (UE 5.8.4, read back from the LXJ-464 imported asset
/Game/Replica/Characters/Character/11000; pilot re-measures it on the 17 map):
  position  UE = (gltf.x, gltf.z, gltf.y) * 100            (InterchangeGltfPrivate.h:24)
  vertex id UE vertex i == glTF POSITION i
  triangle  UE corner order == glTF index order (no reversal)
  UV        UE UV == glTF UV (no V flip)
  colour    source COLOR_0 becomes UE vertex colours (sRGB->linear, GLTFMeshFactory.cpp:720-723)
"""
import base64
import hashlib
import json
import os
import struct
import sys
import time

try:  # the plain-Python modes (plan / data-side checks) must work without the editor
    import unreal
except ImportError:  # pragma: no cover - only the editor has unreal
    unreal = None

if unreal is not None:
    # run_python/uepy has no __file__; the project dir comes from the official Paths API.
    PROJECT = os.path.abspath(unreal.Paths.project_dir())
else:
    PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESEARCH_ROOT = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")
DEFAULT_MAP = "17"
# Per-map UE import contract, frozen from Saved/ReplicaMap/<map>/ledger.json.
#   "17" = LXJ-466..486 (Lanzhou): 105 STM buckets + terrain; the verification level carries the
#          full LXJ-469 lighting set, LXJ-470 props, LXJ-471 fx, LXJ-472 scatter and LXJ-480
#          PlayerStart.  Update that contract together with replica_map_lighting.py.
#   "19" = LXJ-758 (Yumen): 28 STM buckets + terrain; first UE card = geometry verification level
#          (29 identity StaticMeshActors + 3 scaffold actors Sun/SkyLight/SkyAtmosphere; 19.map
#          has GX_LIGHT 0 / no GX_ZONE, no props/fx/scatter/PlayerStart yet).
MAP_CONFIGS = {
    "17": {
        "ledger_sha256": "1b03013cd66770fcdb8ee59b224b53333be8d52c7bb2312ab760c87769a6297b",
        "stm_buckets": 105, "terrain": 1, "assets": 106,
        "bucket_vertices": 124397, "bucket_triangles": 64743,
        "terrain_vertices": 263169, "terrain_triangles": 524288,
        "inputs": 11, "outputs": 115,
        "pilot_slots": (0, 2, 4, 24, 40, 52, 74, 96, 100, 101, 104),
        "asset_root": "/Game/Replica/Map/17",
        "level_path": "/Game/Maps/L_ReplicaMap17",
        "level_lighting_classes": ("DirectionalLight", "SkyLight", "SkyAtmosphere", "PointLight",
                                   "PostProcessVolume", "ExponentialHeightFog"),
        "expected_level_lighting": {"DirectionalLight": 2, "SkyLight": 1, "SkyAtmosphere": 1,
                                    "PointLight": 17, "PostProcessVolume": 1,
                                    "ExponentialHeightFog": 1},
        "expected_level_lighting_actors": 23,
        "expected_level_prop_actors": 121,
        "prop_label_prefix": "MX_OBJ_",
        "prop_mesh_root": "/Game/Replica/Map/17_Objects/Meshes",
        "expected_level_fx_actors": 32,
        "fx_label_prefixes": ("MX_FLAME_", "MX_SMOKE_"),
        "fx_mesh_root": "/Game/Replica/Map/17_Objects/FX",
        # LXJ-472: the four world-baked Map_17_* vegetation layers are four identity actors.
        "expected_level_scatter_actors": 4,
        "scatter_label_prefix": "MX_SCATTER_",
        "scatter_mesh_root": "/Game/Replica/Map/17_Objects/Scatter/Meshes",
        "expected_level_player_start_actors": 1,
        "player_start_label": "MX_PLAYERSTART",
        "expected_counts": {
            "STM_OBJECTS": 1563, "STM_VERTICES": 89013, "STM_FACES": 64743,
            "STM_MATERIALS": 105, "STM_COLLISION_BYTES": 212708, "HFL_SAMPLES_X": 513,
            "HFL_SAMPLES_Z": 513, "HFL_FACES_X": 512, "HFL_FACES_Z": 512,
            "HFL_CELLS": 65536, "HFL_TEXTURES": 70, "VCL_COLORS": 89013,
            "VCH_COLORS": 278784, "GX_OBJECTS": 137, "GX_LIGHTS": 17, "GX_TRIGGERS": 0,
            "GX_ZONES": 32, "TERRAIN_TRIANGLES": 524288},
    },
    "19": {
        "ledger_sha256": "3b7e04d49d756866f3afb2f5cc4b947bd499398b478b39c3a41121e1f2ba8ce3",
        "stm_buckets": 28, "terrain": 1, "assets": 29,
        "bucket_vertices": 76278, "bucket_triangles": 58567,
        "terrain_vertices": 263169, "terrain_triangles": 524288,
        "inputs": 11, "outputs": 38,
        # 11 buckets + terrain: slots 0 and 27 (ends), slot 1 (max 21,341 v / 15,607 t), slots
        # 12/14 (min 18 t), slot 17 (smallest 34 v), .tif/.TIF/.tga/.TGA names, gate/stone/quest.
        "pilot_slots": (0, 1, 2, 8, 9, 12, 14, 17, 25, 26, 27),
        "asset_root": "/Game/Replica/Map/19",
        "level_path": "/Game/Maps/L_ReplicaMap19",
        "level_lighting_classes": ("DirectionalLight", "SkyLight", "SkyAtmosphere"),
        "expected_level_lighting": {"DirectionalLight": 1, "SkyLight": 1, "SkyAtmosphere": 1},
        "expected_level_lighting_actors": 3,
        # LXJ-760: 20 MX_OBJ_* StaticMeshActors from the 20 GX_OBJECT .chr rows (4 models).
        "expected_level_prop_actors": 20,
        "prop_label_prefix": "MX_OBJ_",
        "prop_mesh_root": "/Game/Replica/Map/19_Objects/Meshes",
        "expected_level_fx_actors": 0,
        "fx_label_prefixes": ("MX_FLAME_", "MX_SMOKE_"),
        "fx_mesh_root": "/Game/Replica/Map/19_Objects/FX",
        "expected_level_scatter_actors": 0,
        "scatter_label_prefix": "MX_SCATTER_",
        "scatter_mesh_root": "/Game/Replica/Map/19_Objects/Scatter/Meshes",
        "expected_level_player_start_actors": 0,
        "player_start_label": "MX_PLAYERSTART",
        "expected_counts": {
            "STM_OBJECTS": 590, "STM_VERTICES": 60584, "STM_FACES": 58567,
            "STM_MATERIALS": 28, "STM_COLLISION_BYTES": 80380, "HFL_SAMPLES_X": 513,
            "HFL_SAMPLES_Z": 513, "HFL_FACES_X": 512, "HFL_FACES_Z": 512,
            "HFL_CELLS": 65536, "HFL_TEXTURES": 39, "VCL_COLORS": 60584,
            "VCH_COLORS": 278784, "GX_OBJECTS": 20, "GX_LIGHTS": 0, "GX_TRIGGERS": 0,
            "GX_ZONES": 0, "TERRAIN_TRIANGLES": 524288},
    },
}
GLTF_UNIT_SCALE = 100.0
POSITION_TOLERANCE = 0.01          # cm (float32 at ~50000 cm quantises to ~0.004)
UV_TOLERANCE = 1e-4
BOUNDS_RELATIVE_TOLERANCE = 1e-6


def select_map(map_id):
    """Select the map configuration; the default map 17 keeps the LXJ-466..486 contract."""
    global MAP_ID, DATA_ROOT, LOCAL_ROOT, LEDGER, PLAN, COMMAND, VERIFY_LEDGER, LEVEL_LEDGER
    global ASSET_ROOT, LEVEL_PATH, EXPECTED_LEDGER_SHA256, EXPECTED_STM_BUCKETS, EXPECTED_TERRAIN
    global EXPECTED_ASSETS, EXPECTED_BUCKET_VERTICES, EXPECTED_BUCKET_TRIANGLES
    global EXPECTED_TERRAIN_VERTICES, EXPECTED_TERRAIN_TRIANGLES, EXPECTED_INPUTS
    global EXPECTED_OUTPUTS, PILOT_SLOTS, PILOT_GLTFS, LEVEL_LIGHTING_CLASSES
    global EXPECTED_LEVEL_LIGHTING, EXPECTED_LEVEL_LIGHTING_ACTORS, EXPECTED_LEVEL_PROP_ACTORS
    global PROP_LABEL_PREFIX, PROP_MESH_ROOT, EXPECTED_LEVEL_FX_ACTORS, FX_LABEL_PREFIXES
    global FX_MESH_ROOT, EXPECTED_LEVEL_SCATTER_ACTORS, SCATTER_LABEL_PREFIX, SCATTER_MESH_ROOT
    global EXPECTED_LEVEL_PLAYER_START_ACTORS, PLAYER_START_LABEL, EXPECTED_COUNTS
    if map_id not in MAP_CONFIGS:
        raise ValueError("unsupported map id %r (supported: %s)"
                         % (map_id, ", ".join(sorted(MAP_CONFIGS))))
    cfg = MAP_CONFIGS[map_id]
    MAP_ID = map_id
    DATA_ROOT = os.path.join(PROJECT, "Saved", "ReplicaMap", MAP_ID)
    LOCAL_ROOT = os.path.join(PROJECT, "Saved", "ReplicaMapImport", MAP_ID)
    LEDGER = os.path.join(DATA_ROOT, "ledger.json")
    PLAN = os.path.join(LOCAL_ROOT, "import_plan.json")
    COMMAND = os.path.join(LOCAL_ROOT, "command.json")
    VERIFY_LEDGER = os.path.join(LOCAL_ROOT, "verify.json")
    LEVEL_LEDGER = os.path.join(LOCAL_ROOT, "level.json")
    ASSET_ROOT = cfg["asset_root"]
    LEVEL_PATH = cfg["level_path"]
    EXPECTED_LEDGER_SHA256 = cfg["ledger_sha256"]
    EXPECTED_STM_BUCKETS = cfg["stm_buckets"]
    EXPECTED_TERRAIN = cfg["terrain"]
    EXPECTED_ASSETS = cfg["assets"]
    EXPECTED_BUCKET_VERTICES = cfg["bucket_vertices"]
    EXPECTED_BUCKET_TRIANGLES = cfg["bucket_triangles"]
    EXPECTED_TERRAIN_VERTICES = cfg["terrain_vertices"]
    EXPECTED_TERRAIN_TRIANGLES = cfg["terrain_triangles"]
    EXPECTED_INPUTS = cfg["inputs"]
    EXPECTED_OUTPUTS = cfg["outputs"]
    PILOT_SLOTS = tuple(cfg["pilot_slots"])
    PILOT_GLTFS = tuple("stm/stm_material_%03d.gltf" % slot for slot in PILOT_SLOTS) + (
        "terrain.gltf",)
    LEVEL_LIGHTING_CLASSES = tuple(cfg["level_lighting_classes"])
    EXPECTED_LEVEL_LIGHTING = dict(cfg["expected_level_lighting"])
    EXPECTED_LEVEL_LIGHTING_ACTORS = cfg["expected_level_lighting_actors"]
    EXPECTED_LEVEL_PROP_ACTORS = cfg["expected_level_prop_actors"]
    PROP_LABEL_PREFIX = cfg["prop_label_prefix"]
    PROP_MESH_ROOT = cfg["prop_mesh_root"]
    EXPECTED_LEVEL_FX_ACTORS = cfg["expected_level_fx_actors"]
    FX_LABEL_PREFIXES = tuple(cfg["fx_label_prefixes"])
    FX_MESH_ROOT = cfg["fx_mesh_root"]
    EXPECTED_LEVEL_SCATTER_ACTORS = cfg["expected_level_scatter_actors"]
    SCATTER_LABEL_PREFIX = cfg["scatter_label_prefix"]
    SCATTER_MESH_ROOT = cfg["scatter_mesh_root"]
    EXPECTED_LEVEL_PLAYER_START_ACTORS = cfg["expected_level_player_start_actors"]
    PLAYER_START_LABEL = cfg["player_start_label"]
    EXPECTED_COUNTS = dict(cfg["expected_counts"])


select_map(DEFAULT_MAP)

# Engine/Source/Runtime/Core/Public/UObject/NameTypes.h:191 INVALID_OBJECTNAME_CHARACTERS
INTERCHANGE_INVALID = "\"' ,/.:|&!~\n\r\t@#(){}[]=;^%$`"
TERRAIN_SLOTS_ALLOWED = ([], ["-1"])

# Problem kinds; each counter counts ASSETS with that problem, not corner occurrences.
PROBLEM_KINDS = ("class", "triangle", "vertex", "bounds", "uv", "winding", "slot",
                 "color", "terrain_uv", "api")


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


def normalize_object_path(path):
    text = str(path)
    if "." in text.rsplit("/", 1)[-1]:
        package, _object = text.rsplit(".", 1)
        return package
    return text


def sanitize_interchange_name(name):
    """UE::Interchange::SanitizeName default branch (InterchangeHelper.cpp:58-99)."""
    result = []
    for ch in name:
        if ch in INTERCHANGE_INVALID:
            result.append("_")
        else:
            result.append(ch)
    text = "".join(result)
    return text or "Null"


def research_path(relative):
    return os.path.join(RESEARCH_ROOT, *relative.replace("\\", "/").split("/"))


def data_path(relative):
    return os.path.join(DATA_ROOT, *relative.replace("\\", "/").split("/"))


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, sort_keys=True, indent=1)


def read_jsonl(path):
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def read_command(default_mode="status"):
    if not os.path.exists(COMMAND):
        return {"mode": default_mode}
    try:
        data = read_json(COMMAND)
    except (OSError, ValueError) as error:
        log("COMMAND: cannot read %s (%s)" % (COMMAND, error))
        return {"mode": "status"}
    if "mode" not in data:
        data["mode"] = default_mode
    return data


# ---------------------------------------------------------------------------- glTF parsing

COMPONENTS = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
COMPONENT_FORMATS = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}


def _accessor(doc, buffer, index):
    accessor = doc["accessors"][index]
    view = doc["bufferViews"][accessor["bufferView"]]
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    component_format = COMPONENT_FORMATS[accessor["componentType"]]
    components = COMPONENTS[accessor["type"]]
    count = accessor["count"]
    values = struct.unpack_from("<%d%s" % (count * components, component_format),
                                buffer, offset)
    if components == 1:
        return list(values)
    return [tuple(values[i * components:(i + 1) * components]) for i in range(count)]


def read_gltf(relative):
    """Parse one of our own glTF files (single mesh, single primitive, embedded buffer)."""
    path = data_path(relative)
    with open(path, encoding="utf-8") as handle:
        doc = json.load(handle)
    buffers = []
    for entry in doc["buffers"]:
        uri = entry["uri"]
        if uri.startswith("data:"):
            buffer = base64.b64decode(uri.split(",", 1)[1])
        else:
            with open(os.path.join(os.path.dirname(path), uri), "rb") as handle:
                buffer = handle.read()
        if len(buffer) != entry.get("byteLength", len(buffer)):
            raise ValueError("buffer byteLength mismatch in %s" % relative)
        buffers.append(buffer)
    buffer = buffers[0]
    primitive = doc["meshes"][0]["primitives"][0]
    attributes = primitive["attributes"]
    positions = _accessor(doc, buffer, attributes["POSITION"])
    indices = _accessor(doc, buffer, primitive["indices"])
    uvs = _accessor(doc, buffer, attributes["TEXCOORD_0"]) if "TEXCOORD_0" in attributes else None
    normals = _accessor(doc, buffer, attributes["NORMAL"]) if "NORMAL" in attributes else None
    colors = None
    colors_all_white = None
    if "COLOR_0" in attributes:
        colors = _accessor(doc, buffer, attributes["COLOR_0"])
        colors_all_white = all(tuple(value) == (255, 255, 255, 255) for value in colors)
        colors = len(colors)
    material_names = [str(material.get("name", "")) for material in doc.get("materials", [])]
    triangles = len(indices) // 3
    vertex_count = len(positions)
    used = sorted(set(indices))
    return {
        "relative": relative,
        "path": path,
        "sha256": sha256_file(path),
        "bytes": os.path.getsize(path),
        "vertex_count": vertex_count,
        "triangle_count": triangles,
        "indices": indices,
        "positions": positions,
        "uvs": uvs,
        "has_normals": normals is not None,
        "has_uvs": uvs is not None,
        "has_colors": colors is not None,
        "color_count": colors,
        "colors_all_white": colors_all_white,
        "material_names": material_names,
        "used_vertex_count": len(used),
        "referenced_vertices": used,
    }


def ue_position(position):
    """glTF (metres, Y up) -> UE (cm, Z up): (x, z, y) * 100."""
    x, y, z = position
    return (x * GLTF_UNIT_SCALE, z * GLTF_UNIT_SCALE, y * GLTF_UNIT_SCALE)


def bounds_of(points):
    if not points:
        return {"min": [0.0, 0.0, 0.0], "max": [0.0, 0.0, 0.0]}
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    zs = [p[2] for p in points]
    return {"min": [min(xs), min(ys), min(zs)], "max": [max(xs), max(ys), max(zs)]}


def gltf_expectations(gltf, entry):
    """Everything the UE asset must show, from the source glTF."""
    positions = [ue_position(position) for position in gltf["positions"]]
    used_positions = [positions[i] for i in gltf["referenced_vertices"]]
    used = set(gltf["referenced_vertices"])
    indices = gltf["indices"]
    source_tris = {}
    for tri in range(len(indices) // 3):
        key = (indices[3 * tri], indices[3 * tri + 1], indices[3 * tri + 2])
        source_tris[key] = source_tris.get(key, 0) + 1
    if entry["kind"] == "stm":
        expected_slots = [sanitize_interchange_name(name) for name in gltf["material_names"]]
        if len(expected_slots) != 1:
            raise ValueError("%s: expected exactly one material, got %r" % (
                gltf["relative"], gltf["material_names"]))
    else:
        expected_slots = gltf["material_names"]
    return {
        "positions": positions,
        "used_bounds": bounds_of(used_positions),
        "all_bounds": bounds_of(positions),
        "source_tris": source_tris,
        "expected_slots": expected_slots,
        "expected_uv_channels": 1,
        # The editor API HasVertexColors (StaticMeshEditorSubsystem.cpp:1907-1942) returns true
        # only when some vertex instance colour is not white; the 17 map VCL is all 0xFFFFFFFF,
        # the 19 map VCL is not (139 distinct values, so 19 expects has_vertex_colors=True).
        "expected_colors": bool(gltf["has_colors"] and not gltf["colors_all_white"]),
        "source_colors_all_white": gltf["colors_all_white"],
        "used_vertex_count": len(used),
    }


# ---------------------------------------------------------------------------- data side

def check_data_side():
    """Freeze the data side of the selected map: ledger hash, inputs, outputs, counts."""
    problems = []
    if not os.path.exists(LEDGER):
        return None, {"problems": ["missing ledger %s" % LEDGER], "ledger_sha": None,
                      "input_mismatch": EXPECTED_INPUTS, "output_mismatch": EXPECTED_OUTPUTS}
    ledger_sha = sha256_file(LEDGER)
    if ledger_sha != EXPECTED_LEDGER_SHA256:
        problems.append("ledger sha256 %s != frozen %s" % (ledger_sha, EXPECTED_LEDGER_SHA256))
    try:
        ledger = read_json(LEDGER)
    except ValueError as error:
        return None, {"problems": ["ledger is not JSON: %s" % error],
                      "ledger_sha": ledger_sha, "input_mismatch": EXPECTED_INPUTS,
                      "output_mismatch": EXPECTED_OUTPUTS}
    if len(ledger.get("inputs", {})) != EXPECTED_INPUTS:
        problems.append("ledger inputs %d != %d" % (len(ledger.get("inputs", {})), EXPECTED_INPUTS))
    input_mismatch = 0
    for relative, info in ledger.get("inputs", {}).items():
        path = research_path(relative)
        if not os.path.isfile(path) or os.path.getsize(path) != info.get("bytes") \
                or sha256_file(path) != info.get("sha256"):
            input_mismatch += 1
    output_mismatch = 0
    if len(ledger.get("outputs", {})) != EXPECTED_OUTPUTS:
        problems.append("ledger outputs %d != %d" % (len(ledger.get("outputs", {})),
                                                     EXPECTED_OUTPUTS))
    for relative, info in ledger.get("outputs", {}).items():
        path = data_path(relative)
        if not os.path.isfile(path) or os.path.getsize(path) != info.get("bytes") \
                or sha256_file(path) != info.get("sha256"):
            output_mismatch += 1
    if input_mismatch:
        problems.append("%d input file hashes differ from the ledger" % input_mismatch)
    if output_mismatch:
        problems.append("%d output file hashes differ from the ledger" % output_mismatch)
    counts = ledger.get("counts", {})
    for key, want in EXPECTED_COUNTS.items():
        if counts.get(key) != want:
            problems.append("ledger counts %s = %r != %r" % (key, counts.get(key), want))
    buckets = ledger.get("stm_buckets", [])
    if len(buckets) != EXPECTED_STM_BUCKETS:
        problems.append("ledger stm_buckets %d != %d" % (len(buckets), EXPECTED_STM_BUCKETS))
    if sum(row.get("vertices", 0) for row in buckets) != EXPECTED_BUCKET_VERTICES:
        problems.append("bucket vertex total != %d" % EXPECTED_BUCKET_VERTICES)
    if sum(row.get("triangles", 0) for row in buckets) != EXPECTED_BUCKET_TRIANGLES:
        problems.append("bucket triangle total != %d" % EXPECTED_BUCKET_TRIANGLES)
    if sorted(row.get("material_slot") for row in buckets) != list(range(EXPECTED_STM_BUCKETS)):
        problems.append("bucket material slots are not 0..%d" % (EXPECTED_STM_BUCKETS - 1))
    return ledger, {"problems": problems, "ledger_sha": ledger_sha,
                    "input_mismatch": input_mismatch, "output_mismatch": output_mismatch}


def asset_entries(ledger):
    """The expected UE assets for the selected map, from its data ledger."""
    entries = []
    for row in sorted(ledger["stm_buckets"], key=lambda item: item["material_slot"]):
        gltf = row["gltf"]
        name = os.path.splitext(os.path.basename(gltf))[0]
        entries.append({
            "kind": "stm",
            "name": name,
            "asset": "%s/%s" % (ASSET_ROOT, name),
            "gltf": gltf,
            "material_slot": row["material_slot"],
            "material_name": row["material_name"],
            "expected_slots": [sanitize_interchange_name(row["material_name"])],
            "gltf_sha256": ledger["outputs"][gltf]["sha256"],
        })
    terrain_gltf = "terrain.gltf"
    entries.append({
        "kind": "terrain",
        "name": "terrain",
        "asset": "%s/terrain" % ASSET_ROOT,
        "gltf": terrain_gltf,
        "material_slot": None,
        "material_name": None,
        "expected_slots": None,
        "gltf_sha256": ledger["outputs"][terrain_gltf]["sha256"],
    })
    return entries


def build_plan(entries):
    """Parse all map glTFs and produce the import plan (deterministic, local)."""
    plan = []
    for entry in entries:
        gltf = read_gltf(entry["gltf"])
        if gltf["sha256"] != entry["gltf_sha256"]:
            raise ValueError("%s sha256 differs from the ledger" % entry["gltf"])
        expectations = gltf_expectations(gltf, entry)
        plan.append({
            "kind": entry["kind"],
            "name": entry["name"],
            "asset": entry["asset"],
            "gltf": entry["gltf"],
            "gltf_sha256": gltf["sha256"],
            "vertex_count": gltf["vertex_count"],
            "used_vertex_count": gltf["used_vertex_count"],
            "triangle_count": gltf["triangle_count"],
            "has_normals": gltf["has_normals"],
            "has_uvs": gltf["has_uvs"],
            "has_colors": gltf["has_colors"],
            "material_names": gltf["material_names"],
            "expected_slots": entry["expected_slots"],
            "used_bounds_ue": expectations["used_bounds"],
            "all_bounds_ue": expectations["all_bounds"],
        })
    return plan


def prepare_data_side(write_plan=True):
    ledger, info = check_data_side()
    ok = not info["problems"] and info["input_mismatch"] == 0 and info["output_mismatch"] == 0
    log("INPUT_HASH_MISMATCH: %d / OUTPUT_HASH_MISMATCH: %d"
        % (info["input_mismatch"], info["output_mismatch"]))
    log("LEDGER_SHA256: %s" % (info["ledger_sha"] or "missing"))
    for problem in info["problems"]:
        log("PROBLEM: %s" % problem)
    entries = []
    if ledger is not None:
        entries = asset_entries(ledger)
        stm = sum(1 for entry in entries if entry["kind"] == "stm")
        terrain = sum(1 for entry in entries if entry["kind"] == "terrain")
        log("PLAN_ASSETS: %d (STM_BUCKETS=%d TERRAIN=%d)" % (len(entries), stm, terrain))
        if ok:
            try:
                plan = build_plan(entries)
                vertices = sum(row["vertex_count"] for row in plan)
                triangles = sum(row["triangle_count"] for row in plan)
                log("PLAN_VERTICES: %d / PLAN_TRIANGLES: %d" % (vertices, triangles))
                if write_plan:
                    write_json(PLAN, {"schema_version": 1, "map": MAP_ID,
                                      "data_ledger_sha256": info["ledger_sha"],
                                      "asset_count": len(plan), "assets": plan})
            except Exception as error:  # noqa: BLE001 - report the real failure
                ok = False
                log("PROBLEM: plan build failed: %s: %s" % (type(error).__name__, error))
    log("INPUTS: %s" % ("PASS" if ok else "FAIL"))
    return (0 if ok else 1), ledger, entries, info


# ---------------------------------------------------------------------------- UE readback

def registry_assets():
    if unreal is None:
        return {}
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    found = {}
    if not unreal.EditorAssetLibrary.does_directory_exist(ASSET_ROOT):
        return found
    try:
        # A fresh commandlet/editor already sees what is on disk; after an import in the same
        # process the registry can lag behind the saved packages.
        registry.scan_paths_synchronous([ASSET_ROOT], True, False)
    except Exception:  # noqa: BLE001 - the directory scan is a refresh, never a hard gate
        pass
    for entry in registry.get_assets_by_path(ASSET_ROOT, recursive=True):
        found[normalize_object_path(entry.package_name)] = str(entry.asset_class_path.asset_name)
    return found


def material_assets_under_root(registry=None):
    registry = registry if registry is not None else registry_assets()
    classes = ("Material", "MaterialInstanceConstant", "MaterialInstanceDynamic")
    return sorted("%s [%s]" % (path, klass) for path, klass in registry.items()
                  if klass in classes)


def _bounds_from_vertices(positions):
    return bounds_of(positions)


def verify_asset(entry, gltf, expectations, editor_api=True):
    """Compare one StaticMesh asset with the glTF source. Returns (problem_kinds, detail).

    ``editor_api=False`` skips the editor-subsystem checks (vertex-colour presence and UV
    channel count): in the pythonscript commandlet ``get_editor_subsystem`` returns None, and
    those two checks are covered by the GUI-editor verify after the re-import (LXJ-468).
    """
    detail = {"asset": entry["asset"], "kind": entry["kind"], "gltf": entry["gltf"],
              "source_vertex_count": gltf["vertex_count"],
              "source_triangle_count": gltf["triangle_count"]}
    problems = set()
    if unreal is None:
        return {"api"}, detail
    mesh = unreal.load_asset(entry["asset"])
    if mesh is None:
        detail["problem"] = "load_asset None"
        return {"api"}, detail
    detail["class"] = mesh.get_class().get_name()
    if not isinstance(mesh, unreal.StaticMesh):
        return {"class"}, detail
    try:
        desc = mesh.get_static_mesh_description(0)
        vertex_count = desc.get_vertex_count()
        triangle_count = desc.get_triangle_count()
        instance_count = desc.get_vertex_instance_count()
    except Exception as error:  # noqa: BLE001
        detail["problem"] = "mesh description API: %s: %s" % (type(error).__name__, error)
        return {"api"}, detail
    detail.update({"ue_vertex_count": vertex_count, "ue_triangle_count": triangle_count,
                   "ue_vertex_instance_count": instance_count,
                   "ue_render_triangle_count": int(mesh.get_num_triangles(0))})
    if vertex_count != gltf["vertex_count"]:
        problems.add("vertex")
    if triangle_count != gltf["triangle_count"]:
        problems.add("triangle")
    if instance_count != triangle_count * 3:
        problems.add("triangle")

    # Vertex positions, in vertex-id order.  The importer creates one vertex per POSITION in
    # order (GLTFMeshFactory.cpp:417-437); the pilot checks the order, this checks the values.
    expected_positions = expectations["positions"]
    position_bad = 0
    for vertex_id in range(min(vertex_count, len(expected_positions))):
        actual = desc.get_vertex_position(unreal.VertexID(vertex_id))
        expected = expected_positions[vertex_id]
        if (abs(actual.x - expected[0]) > POSITION_TOLERANCE
                or abs(actual.y - expected[1]) > POSITION_TOLERANCE
                or abs(actual.z - expected[2]) > POSITION_TOLERANCE):
            position_bad += 1
            if position_bad <= 3:
                detail.setdefault("position_samples", []).append(
                    {"vertex": vertex_id, "ue": [actual.x, actual.y, actual.z],
                     "expected": list(expected)})
    if position_bad:
        problems.add("vertex")
    detail["position_bad"] = position_bad

    # Triangles: vertex-id order must equal the glTF index order (winding preserved).
    source_tris = dict(expectations["source_tris"])
    source_reversed = {}
    for key, count in source_tris.items():
        reversed_key = (key[2], key[1], key[0])
        source_reversed[reversed_key] = source_reversed.get(reversed_key, 0) + count
    triangle_bad = 0
    winding_bad = 0
    for triangle_id in range(triangle_count):
        instances = desc.get_triangle_vertex_instances(unreal.TriangleID(triangle_id))
        if len(instances) != 3:
            triangle_bad += 1
            continue
        vertex_ids = tuple(desc.get_vertex_instance_vertex(instance).id_value
                           for instance in instances)
        if source_tris.get(vertex_ids, 0) > 0:
            source_tris[vertex_ids] -= 1
        elif source_reversed.get(vertex_ids, 0) > 0:
            winding_bad += 1
        else:
            triangle_bad += 1
        if triangle_bad > 1000000:
            break
    if triangle_bad:
        problems.add("triangle")
    if winding_bad:
        problems.add("winding")
    detail["triangle_bad"] = triangle_bad
    detail["winding_bad"] = winding_bad

    # UVs: per corner, UE UV must equal the source per-vertex UV (no flip); terrain has no
    # glTF UVs and the factory fills UV0 with zeros (GLTFMeshFactory.cpp:658-664).
    uv_bad = 0
    terrain_uv_bad = 0
    for triangle_id in range(triangle_count):
        instances = desc.get_triangle_vertex_instances(unreal.TriangleID(triangle_id))
        for instance in instances:
            vertex_id = desc.get_vertex_instance_vertex(instance).id_value
            uv = desc.get_vertex_instance_uv(instance, 0)
            if gltf["has_uvs"]:
                expected = gltf["uvs"][vertex_id]
                if (abs(uv.x - expected[0]) > UV_TOLERANCE
                        or abs(uv.y - expected[1]) > UV_TOLERANCE):
                    uv_bad += 1
            elif abs(uv.x) > UV_TOLERANCE or abs(uv.y) > UV_TOLERANCE:
                terrain_uv_bad += 1
    if uv_bad:
        problems.add("uv")
    if terrain_uv_bad:
        problems.add("terrain_uv")
    detail["uv_bad"] = uv_bad
    detail["terrain_uv_bad"] = terrain_uv_bad

    # Material slots: glTF material name sanitised by Interchange (GLTFAsset.cpp:32).
    try:
        slots = mesh.get_editor_property("static_materials")
        slot_names = [str(entry.get_editor_property("material_slot_name")) for entry in slots]
    except Exception as error:  # noqa: BLE001
        slot_names = None
        detail["problem"] = "material slot API: %s: %s" % (type(error).__name__, error)
        problems.add("api")
    detail["material_slots"] = slot_names
    if slot_names is not None:
        if entry["kind"] == "terrain":
            if slot_names not in TERRAIN_SLOTS_ALLOWED:
                problems.add("slot")
        elif slot_names != expectations["expected_slots"]:
            problems.add("slot")

    # Vertex colour channel presence (value level is sRGB->linear in the factory, not read back).
    has_colors = None
    uv_channels = None
    if editor_api:
        try:
            editor_mesh = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
            if editor_mesh is None:
                raise RuntimeError("StaticMeshEditorSubsystem is not available in this process")
            has_colors = bool(editor_mesh.has_vertex_colors(mesh))
            uv_channels = int(editor_mesh.get_num_uv_channels(mesh, 0))
        except Exception as error:  # noqa: BLE001
            has_colors = None
            uv_channels = None
            detail["problem"] = "vertex colour / UV API: %s: %s" % (type(error).__name__, error)
            problems.add("api")
    else:
        detail["editor_api_skipped"] = True
    detail["has_vertex_colors"] = has_colors
    detail["uv_channels"] = uv_channels
    detail["source_colors_all_white"] = expectations["source_colors_all_white"]
    if has_colors is not None and has_colors != expectations["expected_colors"]:
        problems.add("color")
    if uv_channels is not None and uv_channels != expectations["expected_uv_channels"]:
        problems.add("terrain_uv" if entry["kind"] == "terrain" else "uv")

    # Bounds: a StaticMesh's own bounds are computed from the referenced vertices (LXJ-464).
    try:
        bounds = mesh.get_bounds()
        actual_origin = [bounds.origin.x, bounds.origin.y, bounds.origin.z]
        actual_extent = [bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z]
        expected = expectations["used_bounds"]
        expected_origin = [(expected["min"][i] + expected["max"][i]) / 2.0 for i in range(3)]
        expected_extent = [(expected["max"][i] - expected["min"][i]) / 2.0 for i in range(3)]
        scale = max(abs(value) for value in expected_origin + expected_extent)
        tolerance = max(POSITION_TOLERANCE, BOUNDS_RELATIVE_TOLERANCE * scale)
        detail.update({"bounds_origin": actual_origin, "bounds_extent": actual_extent,
                       "expected_bounds_origin": expected_origin,
                       "expected_bounds_extent": expected_extent,
                       "bounds_tolerance": tolerance})
        if (any(abs(actual_origin[i] - expected_origin[i]) > tolerance for i in range(3))
                or any(abs(actual_extent[i] - expected_extent[i]) > tolerance
                       for i in range(3))):
            problems.add("bounds")
    except Exception as error:  # noqa: BLE001
        detail["problem"] = "bounds API: %s: %s" % (type(error).__name__, error)
        problems.add("api")

    return problems, detail


def mode_verify():
    if unreal is None:
        log("VERIFY: FAIL (needs the editor)")
        return 1
    code, ledger, entries, info = prepare_data_side(write_plan=False)
    if code != 0 or not entries:
        log("MAP_IMPORT_VERIFY: FAIL (data side)")
        return 1
    counters = {kind: 0 for kind in PROBLEM_KINDS}
    rows = []
    details = {}
    material_bad = 0
    started = time.time()
    for entry in entries:
        gltf = read_gltf(entry["gltf"])
        expectations = gltf_expectations(gltf, entry)
        problems, detail = verify_asset(entry, gltf, expectations)
        for problem in problems:
            counters[problem] = counters.get(problem, 0) + 1
        if "api" in problems or "problem" in detail:
            log("VERIFY_DETAIL %s: %s" % (entry["asset"], json.dumps(
                {k: v for k, v in detail.items() if k in (
                    "problem", "class", "ue_vertex_count", "source_vertex_count",
                    "ue_triangle_count", "source_triangle_count")}, default=str)))
        row = {
            "asset": entry["asset"], "kind": entry["kind"], "gltf": entry["gltf"],
            "gltf_sha256": entry["gltf_sha256"],
            "problems": sorted(problems),
            "vertex_bad": detail.get("position_bad", 0),
            "triangle_bad": detail.get("triangle_bad", 0),
            "winding_bad": detail.get("winding_bad", 0),
            "uv_bad": detail.get("uv_bad", 0),
            "terrain_uv_bad": detail.get("terrain_uv_bad", 0),
        }
        rows.append(row)
        if problems:
            details[entry["asset"]] = detail
    registry = registry_assets()
    expected_paths = {entry["asset"] for entry in entries}
    missing = sorted(path for path in expected_paths if path not in registry)
    extra = sorted(path for path in registry if path not in expected_paths)
    materials = material_assets_under_root(registry)
    static_meshes = sum(1 for path in expected_paths if registry.get(path) == "StaticMesh")
    material_bad = len(materials)

    payload = {
        "schema_version": 1, "map": MAP_ID, "asset_root": ASSET_ROOT,
        "assets": rows,
        "counters": counters,
        "missing": missing, "extra": extra, "materials_created": materials,
        "static_mesh_assets": static_meshes,
        "data_ledger_sha256": info["ledger_sha"],
    }
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    ledger_sha = sha256_bytes(encoded.encode("utf-8"))
    previous = None
    if os.path.exists(VERIFY_LEDGER):
        try:
            previous = read_json(VERIFY_LEDGER)
        except ValueError:
            previous = None
    if previous is None:
        rerun_changed = "N/A (first verify)"
    else:
        old_sha = previous.get("ledger_sha256")
        rerun_changed = 0 if old_sha == ledger_sha else 1
    payload["ledger_sha256"] = ledger_sha
    write_json(VERIFY_LEDGER, payload)

    ok = (not missing and not extra and not materials
          and all(value == 0 for value in counters.values())
          and static_meshes == EXPECTED_ASSETS
          and rerun_changed in (0, "N/A (first verify)"))
    log("ASSETS: STATICMESH=%d" % static_meshes)
    log("MISSING: %d   EXTRA: %d   MATERIAL_ASSETS_CREATED: %d"
        % (len(missing), len(extra), material_bad))
    log("CLASS_MISMATCH: %d   TRIANGLE_MISMATCH: %d   VERTEX_MISMATCH: %d"
        % (counters["class"], counters["triangle"], counters["vertex"]))
    log("BOUNDS_MISMATCH: %d   UV_MISMATCH: %d   WINDING_MISMATCH: %d   SLOT_MISMATCH: %d"
        % (counters["bounds"], counters["uv"], counters["winding"], counters["slot"]))
    log("COLOR_PRESENT_MISMATCH: %d   TERRAIN_UV_MISMATCH: %d   API_PROBLEM: %d"
        % (counters["color"], counters["terrain_uv"], counters["api"]))
    log("RERUN_CHANGED: %s   LEDGER_SHA256: %s" % (rerun_changed, ledger_sha))
    log("VERIFY_SECONDS: %.1f" % (time.time() - started))
    if details:
        first = sorted(details.items())[0]
        log("VERIFY_DETAIL_FIRST %s: %s" % (first[0], json.dumps(first[1], default=str)[:2000]))
    log("MAP_IMPORT_VERIFY: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


# ---------------------------------------------------------------------------- level reopen check

def _actor_manifest(actors, expected_meshes):
    rows = []
    mesh_actors = 0
    prop_actors = 0
    fx_actors = 0
    scatter_actors = 0
    player_start_actors = 0
    scaffold = {klass: 0 for klass in LEVEL_LIGHTING_CLASSES}
    mesh_mismatch = 0
    extra_mesh = 0
    for actor in actors:
        klass = actor.get_class().get_name()
        label = actor.get_actor_label()
        location = actor.get_actor_location()
        rotation = actor.get_actor_rotation()
        scale = actor.get_actor_scale3d()
        row = {
            "class": klass, "label": label,
            "location": [round(location.x, 4), round(location.y, 4), round(location.z, 4)],
            "rotation": [round(rotation.roll, 4), round(rotation.pitch, 4), round(rotation.yaw, 4)],
            "scale": [round(scale.x, 4), round(scale.y, 4), round(scale.z, 4)],
        }
        if klass == "StaticMeshActor":
            component = actor.static_mesh_component
            mesh = component.get_editor_property("static_mesh") if component else None
            mesh_path = normalize_object_path(mesh.get_path_name()) if mesh else None
            row["mesh"] = mesh_path
            identity = (abs(location.x) < 1e-3 and abs(location.y) < 1e-3
                        and abs(location.z) < 1e-3
                        and abs(rotation.roll) < 1e-3 and abs(rotation.pitch) < 1e-3
                        and abs(rotation.yaw) < 1e-3
                        and abs(scale.x - 1.0) < 1e-4 and abs(scale.y - 1.0) < 1e-4
                        and abs(scale.z - 1.0) < 1e-4)
            if label.startswith(PROP_LABEL_PREFIX) and mesh_path \
                    and mesh_path.startswith(PROP_MESH_ROOT):
                prop_actors += 1
            elif label.startswith(FX_LABEL_PREFIXES) and mesh_path \
                    and mesh_path.startswith(FX_MESH_ROOT):
                fx_actors += 1
            elif label.startswith(SCATTER_LABEL_PREFIX) and mesh_path \
                    and mesh_path.startswith(SCATTER_MESH_ROOT):
                scatter_actors += 1
            elif mesh_path in expected_meshes and identity:
                mesh_actors += 1
            else:
                mesh_mismatch += 1
        elif klass in scaffold:
            scaffold[klass] += 1
        elif klass == "PlayerStart" and label == PLAYER_START_LABEL:
            player_start_actors += 1
        rows.append(row)
    rows.sort(key=lambda item: (item["class"], item["label"]))
    payload = json.dumps(rows, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return ({"mesh_actors": mesh_actors, "prop_actors": prop_actors, "fx_actors": fx_actors,
             "scatter_actors": scatter_actors,
             "player_start_actors": player_start_actors,
             "scaffold": scaffold,
             "mesh_mismatch": mesh_mismatch,
             "rows": rows, "sha256": sha256_bytes(payload.encode("utf-8"))},
            mesh_actors, scaffold, mesh_mismatch)


def _level_expected_meshes():
    ledger = read_json(LEDGER)
    return {entry["asset"] for entry in asset_entries(ledger)}


def mode_level():
    if unreal is None:
        log("LEVEL_REOPEN: FAIL (needs the editor)")
        return 1
    code, _ledger, entries, _info = prepare_data_side(write_plan=False)
    if code != 0:
        log("LEVEL_REOPEN: FAIL (data side)")
        return 1
    expected_meshes = {entry["asset"] for entry in entries}
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    previous_world = unreal.EditorLevelLibrary.get_editor_world()
    previous_level = previous_world.get_path_name().split(".", 1)[0] if previous_world else None
    previous_camera = editor.get_level_viewport_camera_info()
    loaded = levels.load_level(LEVEL_PATH)
    if not loaded:
        log("LEVEL_REOPEN: FAIL (load_level %s -> False)" % LEVEL_PATH)
        return 1
    manifest, mesh_actors, scaffold, mesh_mismatch = _actor_manifest(
        actors.get_all_level_actors(), expected_meshes)
    prop_actors = manifest["prop_actors"]
    fx_actors = manifest["fx_actors"]
    scatter_actors = manifest["scatter_actors"]
    player_start_actors = manifest["player_start_actors"]
    ok = (mesh_actors == EXPECTED_ASSETS and mesh_mismatch == 0
          and prop_actors == EXPECTED_LEVEL_PROP_ACTORS
          and fx_actors == EXPECTED_LEVEL_FX_ACTORS
          and scatter_actors == EXPECTED_LEVEL_SCATTER_ACTORS
          and player_start_actors == EXPECTED_LEVEL_PLAYER_START_ACTORS
          and scaffold == EXPECTED_LEVEL_LIGHTING
          and len(manifest["rows"]) == EXPECTED_ASSETS + EXPECTED_LEVEL_LIGHTING_ACTORS
          + EXPECTED_LEVEL_PROP_ACTORS + EXPECTED_LEVEL_FX_ACTORS
          + EXPECTED_LEVEL_SCATTER_ACTORS + EXPECTED_LEVEL_PLAYER_START_ACTORS)
    log("LEVEL_ACTORS: %d   LEVEL_PROPS: %d   LEVEL_FX: %d   LEVEL_SCATTER: %d   "
        "LEVEL_SCAFFOLD_ACTORS: %d   LEVEL_MESH_MISMATCH: %d"
        % (mesh_actors, prop_actors, fx_actors, scatter_actors, sum(scaffold.values()),
           mesh_mismatch))
    log("LEVEL_PLAYERSTART: %d" % player_start_actors)
    log("LEVEL_EXTRA_ACTORS: %d   LEVEL_MANIFEST_SHA256: %s"
        % (len(manifest["rows"]) - mesh_actors - prop_actors - fx_actors - scatter_actors
           - sum(scaffold.values()) - player_start_actors,
           manifest["sha256"]))
    restored_level = None
    restored_camera = 0
    if previous_level and previous_level != LEVEL_PATH:
        restored_level = levels.load_level(previous_level)
        if restored_level and previous_camera:
            location, rotation = previous_camera
            editor.set_level_viewport_camera_info(location, rotation)
            now_location, now_rotation = editor.get_level_viewport_camera_info()
            restored_camera = 0 if (
                abs(now_location.x - location.x) < 1e-2 and abs(now_location.y - location.y) < 1e-2
                and abs(now_location.z - location.z) < 1e-2
                and abs(now_rotation.yaw - rotation.yaw) < 1e-2
                and abs(now_rotation.pitch - rotation.pitch) < 1e-2) else 1
    else:
        restored_level = True
    log("RESTORED_LEVEL: %s   CAMERA_RESTORED: %s"
        % (previous_level if restored_level else "FAILED", "yes" if restored_camera == 0 else "NO"))
    ok = ok and bool(restored_level) and restored_camera == 0
    log("LEVEL_REOPEN: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


# ---------------------------------------------------------------------------- CLI

def requested_map(args=None):
    """Map id from `--map <id>` / `--map=<id>` (plain-Python argv) or env LXJ_REPLICA_MAP."""
    if args is None:
        args = sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else []
    for index, token in enumerate(args):
        if token == "--map" and index + 1 < len(args):
            return args[index + 1]
        if token.startswith("--map="):
            return token.split("=", 1)[1]
    return os.environ.get("LXJ_REPLICA_MAP") or MAP_ID


def cli_mode():
    args = sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else []
    mode = None
    for token in args:
        if token in ("--verify", "--level", "--verify-inputs"):
            mode = token[2:]
    select_map(requested_map(args))
    command = read_command(default_mode="verify")
    if mode is None:
        mode = command.get("mode", "verify")
    return mode


def main():
    try:
        mode = cli_mode()
    except ValueError as error:
        log("MAP: %s" % error)
        return 1
    if mode == "verify-inputs":
        code, _ledger, _entries, _info = prepare_data_side(write_plan=True)
        return code
    if mode == "verify":
        return mode_verify()
    if mode == "level":
        return mode_level()
    log("UNKNOWN MODE: %r (use --verify / --level / --verify-inputs or command.json)" % mode)
    return 1


if __name__ in ("__main__", "__mcp__"):
    _exit_code = main()
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
