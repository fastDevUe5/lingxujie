"""LXJ-480 / LXJ-766 map collision: STM collision-blob audit + walkable collision + PlayerStart + minimal PIE.

Default map = 17 (LXJ-480, unchanged); `--map 19` / `LXJ_REPLICA_MAP=19` = 19 (LXJ-766, Yumen).

The fixed <map>.stm ends with a `COLLISION_MODEL_DESC` blob.  The client reader
(`4DyuchiGXGeometry__CoStaticModel.cpp:1046 ReadCollisionMesh`) loads
`DWORD bytes + sizeof(COLLISION_MODEL_DESC)`; the struct contains a model-level
COLLISION_MESH_OBJECT_DESC, a count, and one COLLISION_MESH_OBJECT_DESC per STM
object (bounding box/sphere/cylinder only).  There are NO triangles in the blob.
The client separately tries `<stm>.col` (CCollisionStaticModel, triangle static
collision); neither the fixed 17 nor the fixed/2026 19 payload has a .col.  For UE
walkability we therefore use the old main-map accepted fix:
CTF_USE_COMPLEX_AS_SIMPLE on every STM bucket and the terrain (triangle collision),
NOT the per-object bounding boxes (those would reproduce the old main-map
convex-hull spawn trap).

Data-side modes (no UE):
    py Tools\\replica_map_collision.py --verify-inputs
    py Tools\\replica_map_collision.py --convert
    py Tools\\replica_map_collision.py --verify
    py Tools\\replica_map_collision.py --map 19 --verify-inputs   (or LXJ_REPLICA_MAP=19)

UE modes (inside the editor):
    {"mode":"build"}   apply CTF_USE_COMPLEX_AS_SIMPLE + spawn/update MX_PLAYERSTART
    {"mode":"verify"}  verify the trace flags, map components, PlayerStart
    {"mode":"pie-check"}  while PIE runs: player standing / MOVE_WALKING + optional move delta
    {"mode":"pie-walk"}   while PIE runs: add one forward input (call pie-check after a tick)
    {"mode":"status"}  data-side verify
Map 19 inside the editor goes through the wrapper Tools/replica_map19_collision.py
(reads Saved/ReplicaMapCollision/19/command.json); the module default stays 17.
"""

import hashlib
import json
import math
import os
import struct
import sys

try:
    import unreal
except ImportError:  # data-side runs
    unreal = None

try:
    PROJECT_DIR = os.path.abspath(unreal.Paths.project_dir())
except Exception:  # noqa: BLE001 - run_python/uepy has no __file__
    PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT_DIR, "Tools"))
import replica_map_convert as C  # noqa: E402

RESEARCH_ROOT = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")
DEFAULT_MAP = "17"
# Per-map contract.
#   "17" = LXJ-480 (Lanzhou): 105 STM buckets + terrain = 106 assets; blob 212,708 B = 1,563
#          bounding volumes; PlayerStart (8950,-6200,3875) yaw 0 (old main-map accepted spot);
#          287 level actors (106 mesh + 23 lighting + 121 props + 32 FX + 4 scatter + PlayerStart).
#   "19" = LXJ-766 (Yumen): 28 STM buckets + terrain = 29 assets; blob 80,380 B = 590 bounding
#          volumes; 19.stm SHA-256 == the 2026 Map.pak entry (byte-identical, no 19.col);
#          PlayerStart = centroid of the four hwalo01 fire pans (34938.2,-22914.9), z =
#          HFL(746.95) + 200, yaw 0 (new-client choice; nearest STM vertex at player height
#          999 cm, an overhead vertex sits at z 2604);
#          53 level actors (29 mesh + 3 scaffold + 20 MX_OBJ_* + PlayerStart).
MAP_CONFIGS = {
    "17": {
        "stm_rel": "extracted/Map/17.stm",
        "stm_sha256": "86b9a29a423b4bbce2a013e20660941014fcafb3fd2ee12d67c853105a383701",
        "hfl_rel": "extracted/Map/17.hfl",
        "expected_collision_bytes": 212708,
        "expected_object_count": 1563,
        "level_path": "/Game/Maps/L_ReplicaMap17",
        "terrain_asset": "/Game/Replica/Map/17/terrain",
        "player_start_location": (8950.0, -6200.0, 3875.0),
        "player_start_yaw": 0.0,
        "expected_level_actors": 287,
    },
    "19": {
        "stm_rel": "extracted/Map/19.stm",
        "stm_sha256": "743b3cb168f53521abbb1f5b682c8bd03b429a46f9080b2c072bcccd051b9334",
        "hfl_rel": "extracted/Map/19.hfl",
        "expected_collision_bytes": 80380,
        "expected_object_count": 590,
        "level_path": "/Game/Maps/L_ReplicaMap19",
        "terrain_asset": "/Game/Replica/Map/19/terrain",
        "player_start_location": (34938.2, -22914.9, 947.0),
        "player_start_yaw": 0.0,
        "expected_level_actors": 53,
    },
}
COLLISION_TRACE = "CTF_USE_COMPLEX_AS_SIMPLE"
PLAYER_START_LABEL = "MX_PLAYERSTART"
EXPECTED_DESCRIPTOR_BYTES = 136


def select_map(map_id):
    """Switch the module-level map contract; the default map 17 keeps LXJ-480 behaviour."""
    global MAP_ID, STM_REL, STM_SHA256, HFL_REL, OUT_DIR, PLAN_PATH, COLLISION_JSON
    global LEDGER, BUILD_LEDGER, PIE_BEFORE, COMMAND_PATH, LEVEL_PATH, TERRAIN_ASSET
    global PLAYER_START_LOCATION, PLAYER_START_YAW, EXPECTED_COLLISION_BYTES
    global EXPECTED_OBJECT_COUNT, EXPECTED_LEVEL_ACTORS
    if map_id not in MAP_CONFIGS:
        raise ValueError("unsupported map id %r (supported: %s)"
                         % (map_id, ", ".join(sorted(MAP_CONFIGS))))
    cfg = MAP_CONFIGS[map_id]
    MAP_ID = map_id
    STM_REL = cfg["stm_rel"]
    STM_SHA256 = cfg["stm_sha256"]
    HFL_REL = cfg["hfl_rel"]
    EXPECTED_COLLISION_BYTES = cfg["expected_collision_bytes"]
    EXPECTED_OBJECT_COUNT = cfg["expected_object_count"]
    LEVEL_PATH = cfg["level_path"]
    TERRAIN_ASSET = cfg["terrain_asset"]
    PLAYER_START_LOCATION = tuple(cfg["player_start_location"])
    PLAYER_START_YAW = cfg["player_start_yaw"]
    EXPECTED_LEVEL_ACTORS = cfg["expected_level_actors"]
    OUT_DIR = os.path.join(PROJECT_DIR, "Saved", "ReplicaMapCollision", MAP_ID)
    PLAN_PATH = os.path.join(PROJECT_DIR, "Saved", "ReplicaMapImport", MAP_ID, "import_plan.json")
    COLLISION_JSON = os.path.join(OUT_DIR, "collision.json")
    LEDGER = os.path.join(OUT_DIR, "ledger.json")
    BUILD_LEDGER = os.path.join(OUT_DIR, "build_ledger.json")
    PIE_BEFORE = os.path.join(OUT_DIR, "pie_walk_before.json")
    COMMAND_PATH = os.path.join(OUT_DIR, "command.json")


def requested_map(args=None):
    """Map id from `--map <id>` / `--map=<id>` (plain-Python argv) or env LXJ_REPLICA_MAP."""
    if args is None:
        args = sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else []
    for index, token in enumerate(args):
        if token == "--map" and index + 1 < len(args):
            return args[index + 1]
        if token.startswith("--map="):
            return token.split("=", 1)[1]
    return os.environ.get("LXJ_REPLICA_MAP") or DEFAULT_MAP


select_map(DEFAULT_MAP)

def log(message):
    print(message, flush=True)


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path, payload):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_desc(raw, base):
    box = [struct.unpack_from("<3f", raw, base + i * 12) for i in range(8)]
    lo = [min(point[i] for point in box) for i in range(3)]
    hi = [max(point[i] for point in box) for i in range(3)]
    sx, sy, sz, sr = struct.unpack_from("<4f", raw, base + 96)
    cx, cy, cz, cr, ca = struct.unpack_from("<5f", raw, base + 112)
    obj_index = struct.unpack_from("<I", raw, base + 132)[0]
    return {
        "box_min": [round(v, 4) for v in lo],
        "box_max": [round(v, 4) for v in hi],
        "sphere": {"center": [round(sx, 4), round(sy, 4), round(sz, 4)], "radius": round(sr, 4)},
        "cylinder": {"center": [round(cx, 4), round(cy, 4), round(cz, 4)],
                     "radius": round(cr, 4), "axis": round(ca, 4)},
        "object_index": obj_index,
    }


def parse_collision_blob(data, stm):
    offset = stm["collision_offset"]
    size = stm["collision_bytes"]
    blob = data[offset:offset + size]
    if len(blob) != size:
        raise ValueError("collision blob is truncated")
    if size < 140:
        raise ValueError("collision blob too small: %d" % size)
    count = struct.unpack_from("<I", blob, 136)[0]
    body_count = (size - 140) // EXPECTED_DESCRIPTOR_BYTES
    if (size - 140) % EXPECTED_DESCRIPTOR_BYTES != 0:
        raise ValueError("collision blob descriptor tail is not a whole 136-byte struct")
    model = parse_desc(blob, 0)
    objects = []
    for i in range(body_count):
        desc = parse_desc(blob, 140 + i * EXPECTED_DESCRIPTOR_BYTES)
        objects.append(desc)
    if count != body_count:
        raise ValueError("collision count field %d != descriptors %d" % (count, body_count))
    return {
        "collision_bytes": size,
        "collision_sha256": stm["collision_sha256"],
        "descriptor_bytes": EXPECTED_DESCRIPTOR_BYTES,
        "count_field": count,
        "model": model,
        "objects": objects,
        "raw_count": body_count,
    }


def prepare_data():
    path = C.research_path(STM_REL)
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    with open(path, "rb") as handle:
        data = handle.read()
    if sha256_bytes(data) != STM_SHA256:
        raise ValueError("%s SHA-256 mismatch" % STM_REL)
    stm = C.parse_stm(data)
    blob = parse_collision_blob(data, stm)
    return {
        "stm_sha256": STM_SHA256,
        "stm_bytes": len(data),
        "stm": stm,
        "blob": blob,
    }


def build_collision_record(prepared):
    stm = prepared["stm"]
    blob = prepared["blob"]
    names = {row["index"]: row["name"] for row in stm["objects"]}
    object_rows = []
    index_mismatch = 0
    seen = set()
    for position, desc in enumerate(blob["objects"]):
        idx = desc["object_index"]
        if idx in seen:
            index_mismatch += 1
        seen.add(idx)
        if idx not in names:
            index_mismatch += 1
        object_rows.append(dict(desc, object_name=names.get(idx), order=position))
    missing = sorted(set(names) - seen)
    extra = sorted(seen - set(names))
    # Compare the collision box with the STM object's own bbox when both exist.
    stm_box = {row["index"]: row["bbox"] for row in stm["objects"]}
    max_box_diff = 0.0
    box_diff_objects = 0
    for desc in blob["objects"]:
        idx = desc["object_index"]
        box = stm_box.get(idx)
        if not box:
            continue
        # stm bbox is [minx,miny,minz,maxx,maxy,maxz]
        expected = ([box[0], box[1], box[2]], [box[3], box[4], box[5]])
        object_diff = max(max(abs(desc["box_min"][axis] - expected[0][axis]),
                              abs(desc["box_max"][axis] - expected[1][axis]))
                          for axis in range(3))
        max_box_diff = max(max_box_diff, object_diff)
        if object_diff > 1.0:
            box_diff_objects += 1
    return {
        "schema_version": 1,
        "map": MAP_ID,
        "stm_sha256": prepared["stm_sha256"],
        "stm_bytes": prepared["stm_bytes"],
        "collision_bytes": blob["collision_bytes"],
        "collision_sha256": blob["collision_sha256"],
        "descriptor_bytes": blob["descriptor_bytes"],
        "count_field": blob["count_field"],
        "model": blob["model"],
        "object_count": len(object_rows),
        "objects": object_rows,
        "objects_missing_from_blob": missing,
        "objects_extra_in_blob": extra,
        "object_index_mismatch": index_mismatch,
        "collision_box_vs_stm_bbox_max_diff_cm": round(max_box_diff, 4),
        "collision_box_vs_stm_bbox_diff_objects": box_diff_objects,
    }


def mode_verify_inputs():
    try:
        prepared = prepare_data()
        record = build_collision_record(prepared)
    except Exception as error:  # noqa: BLE001
        log("INPUTS: FAIL (%s: %s)" % (type(error).__name__, error))
        return 1
    log("STM_COLLISION_BLOB: %d / COLLISION_OBJECTS: %d / COLLISION_MODEL_DESC: 1"
        % (record["collision_bytes"], record["object_count"]))
    log("COLLISION_DESCRIPTOR_BYTES: %d / COLLISION_COUNT_FIELD: %d / OBJECT_INDEX_MISMATCH: %d"
        % (record["descriptor_bytes"], record["count_field"], record["object_index_mismatch"]))
    log("COLLISION_BOX_VS_STM_BBOX_MAX_DIFF_CM: %.3f"
        % record["collision_box_vs_stm_bbox_max_diff_cm"])
    log("COLLISION_BOX_VS_STM_BBOX_DIFF_OBJECTS: %d"
        % record["collision_box_vs_stm_bbox_diff_objects"])
    ok = (record["collision_bytes"] == EXPECTED_COLLISION_BYTES
          and record["object_count"] == EXPECTED_OBJECT_COUNT
          and record["object_index_mismatch"] == 0
          and not record["objects_missing_from_blob"]
          and not record["objects_extra_in_blob"])
    log("INPUTS: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_convert():
    try:
        prepared = prepare_data()
        record = build_collision_record(prepared)
    except Exception as error:  # noqa: BLE001
        log("CONVERT: FAIL (%s: %s)" % (type(error).__name__, error))
        return 1
    write_json(COLLISION_JSON, record)
    write_json(LEDGER, {
        "schema_version": 1,
        "map": MAP_ID,
        "stm_sha256": record["stm_sha256"],
        "collision_sha256": record["collision_sha256"],
        "collision_bytes": record["collision_bytes"],
        "object_count": record["object_count"],
        "collision_json_sha256": sha256_file(COLLISION_JSON),
    })
    ok = (record["collision_bytes"] == EXPECTED_COLLISION_BYTES
          and record["object_count"] == EXPECTED_OBJECT_COUNT
          and record["object_index_mismatch"] == 0)
    log("COLLISION_JSON: %s" % COLLISION_JSON)
    log("COLLISION_OBJECTS: %d / COLLISION_BYTES: %d / COLLISION_BLOB: bounding_volumes_only"
        % (record["object_count"], record["collision_bytes"]))
    log("CONVERT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_verify_data():
    try:
        if not os.path.exists(COLLISION_JSON):
            raise FileNotFoundError(COLLISION_JSON)
        record = read_json(COLLISION_JSON)
        prepared = prepare_data()
        expected = build_collision_record(prepared)
    except Exception as error:  # noqa: BLE001
        log("COLLISION_VERIFY: FAIL (%s: %s)" % (type(error).__name__, error))
        return 1
    ok = (record.get("stm_sha256") == expected["stm_sha256"]
          and record.get("collision_sha256") == expected["collision_sha256"]
          and record.get("collision_bytes") == EXPECTED_COLLISION_BYTES
          and record.get("object_count") == EXPECTED_OBJECT_COUNT
          and record.get("object_index_mismatch") == 0
          and not record.get("objects_missing_from_blob")
          and not record.get("objects_extra_in_blob"))
    log("COLLISION_OBJECTS: %d / COLLISION_BYTES: %d / OBJECT_INDEX_MISMATCH: %d"
        % (record.get("object_count", -1), record.get("collision_bytes", -1),
           record.get("object_index_mismatch", -1)))
    log("COLLISION_BLOB: bounding_volumes_only (no triangles in the STM blob)")
    log("COLLISION_VERIFY: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


# --------------------------------------------------------------------------- UE side

def current_level():
    try:
        world = unreal.EditorLevelLibrary.get_editor_world()
        return world.get_path_name().split(".", 1)[0] if world else None
    except Exception:  # noqa: BLE001
        return None


def asset_path(value):
    return value.get_path_name() if value else None


def load_plan_assets():
    plan = read_json(PLAN_PATH)
    assets = [entry["asset"] for entry in plan["assets"]]
    return assets, plan


def collision_assets():
    assets, plan = load_plan_assets()
    # Map 17 keeps the terrain asset outside the 106 STM plan entries (the map importer appends
    # it); the 19 plan already lists it as the 29th asset, so only append when it is missing.
    if TERRAIN_ASSET not in assets:
        assets = assets + [TERRAIN_ASSET]
    return assets, plan


def mode_build():
    if unreal is None:
        log("COLLISION_BUILD: FAIL (needs the editor)")
        return 1
    assets, plan = collision_assets()
    wanted = getattr(unreal.CollisionTraceFlag, COLLISION_TRACE)
    changed = 0
    failures = []
    for path in assets:
        mesh = unreal.load_asset(path)
        if mesh is None:
            failures.append("missing mesh: %s" % path)
            continue
        body = mesh.get_editor_property("body_setup")
        if body is None:
            failures.append("no body setup: %s" % path)
            continue
        if body.get_editor_property("collision_trace_flag") != wanted:
            body.set_editor_property("collision_trace_flag", wanted)
            unreal.EditorAssetLibrary.save_loaded_asset(mesh)
            changed += 1
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if current_level() != LEVEL_PATH:
        if not levels.load_level(LEVEL_PATH):
            log("COLLISION_BUILD: FAIL (level not loaded: %s)" % LEVEL_PATH)
            return 1
    # Exactly one PlayerStart; other PlayerStart actors are stale duplicates.
    player_starts = [actor for actor in actors.get_all_level_actors()
                     if actor.get_class().get_name() == "PlayerStart"]
    keep = next((actor for actor in player_starts
                 if actor.get_actor_label() == PLAYER_START_LABEL), None)
    removed = 0
    for actor in player_starts:
        if actor is not keep:
            if actors.destroy_actor(actor):
                removed += 1
    if keep is None:
        keep = actors.spawn_actor_from_class(
            unreal.PlayerStart, unreal.Vector(*PLAYER_START_LOCATION),
            unreal.Rotator(roll=0.0, pitch=0.0, yaw=PLAYER_START_YAW))
        if keep is None:
            log("COLLISION_BUILD: FAIL (could not spawn PlayerStart)")
            return 1
    keep.set_actor_label(PLAYER_START_LABEL)
    keep.set_actor_location(unreal.Vector(*PLAYER_START_LOCATION), False, False)
    keep.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=PLAYER_START_YAW), False)
    saved = levels.save_current_level()
    all_actors = actors.get_all_level_actors()
    player_starts_after = [actor for actor in all_actors
                           if actor.get_class().get_name() == "PlayerStart"]
    start = player_starts_after[0] if len(player_starts_after) == 1 else None
    location = start.get_actor_location() if start else None
    ok = (not failures and saved and len(player_starts_after) == 1
          and start is not None and start.get_actor_label() == PLAYER_START_LABEL
          and abs(location.x - PLAYER_START_LOCATION[0]) < 0.01
          and abs(location.y - PLAYER_START_LOCATION[1]) < 0.01
          and abs(location.z - PLAYER_START_LOCATION[2]) < 0.01)
    write_json(BUILD_LEDGER, {
        "schema_version": 1, "map": MAP_ID, "level": LEVEL_PATH,
        "assets": len(assets), "changed": changed, "failures": failures,
        "player_start": PLAYER_START_LABEL,
        "player_start_location": list(PLAYER_START_LOCATION),
        "player_start_removed": removed,
        "level_actors": len(all_actors), "saved": bool(saved),
        "collision_trace_flag": COLLISION_TRACE,
    })
    log("COLLISION_ASSETS: %d / COLLISION_CHANGED: %d / COLLISION_TRACE_FLAG: %s"
        % (len(assets), changed, COLLISION_TRACE))
    log("PLAYERSTART: %s / PLAYERSTART_COUNT: %d / PLAYERSTART_REMOVED: %d"
        % (PLAYER_START_LABEL, len(player_starts_after), removed))
    log("LEVEL_ACTORS: %d / COLLISION_BUILD: %s"
        % (len(all_actors), "PASS" if ok else "FAIL"))
    for item in failures[:10]:
        log("  COLLISION_PROBLEM: %s" % item)
    return 0 if ok else 1


def mode_verify_ue():
    if unreal is None:
        log("COLLISION_VERIFY: FAIL (needs the editor)")
        return 1
    assets, plan = collision_assets()
    wanted = getattr(unreal.CollisionTraceFlag, COLLISION_TRACE)
    bad = []
    for path in assets:
        mesh = unreal.load_asset(path)
        if mesh is None:
            bad.append("missing %s" % path)
            continue
        body = mesh.get_editor_property("body_setup")
        if body is None or body.get_editor_property("collision_trace_flag") != wanted:
            bad.append("trace flag %s" % path)
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    previous_world = unreal.EditorLevelLibrary.get_editor_world()
    previous_level = previous_world.get_path_name().split(".", 1)[0] if previous_world else None
    previous_camera = editor.get_level_viewport_camera_info() if editor else None
    switched = current_level() != LEVEL_PATH
    if switched and not levels.load_level(LEVEL_PATH):
        log("COLLISION_VERIFY: FAIL (level not loaded: %s)" % LEVEL_PATH)
        return 1
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    all_actors = actors.get_all_level_actors()
    by_label = {actor.get_actor_label(): actor for actor in all_actors}
    starts = [actor for actor in all_actors if actor.get_class().get_name() == "PlayerStart"]
    start = by_label.get(PLAYER_START_LABEL)
    component_bad = []
    expected_mesh_paths = set(assets)
    for actor in all_actors:
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if component is None:
            continue
        mesh = component.get_editor_property("static_mesh")
        if asset_path(mesh) not in expected_mesh_paths:
            continue
        if (str(component.get_collision_enabled()) != "CollisionEnabled.QUERY_AND_PHYSICS"
                or component.get_collision_profile_name() != "BlockAll"):
            component_bad.append("%s %s/%s" % (
                actor.get_actor_label(), component.get_collision_enabled(),
                component.get_collision_profile_name()))
    start_problems = []
    if len(starts) != 1 or start is None:
        start_problems.append("PlayerStart count %d" % len(starts))
    else:
        loc = start.get_actor_location()
        if start.get_actor_label() != PLAYER_START_LABEL:
            start_problems.append("label %s" % start.get_actor_label())
        if (abs(loc.x - PLAYER_START_LOCATION[0]) > 0.01
                or abs(loc.y - PLAYER_START_LOCATION[1]) > 0.01
                or abs(loc.z - PLAYER_START_LOCATION[2]) > 0.01):
            start_problems.append("location %s" % loc)
        rot = start.get_actor_rotation()
        if abs(rot.yaw - PLAYER_START_YAW) > 0.01:
            start_problems.append("yaw %s" % rot.yaw)
    ok = (not bad and not component_bad and not start_problems
          and len(all_actors) == EXPECTED_LEVEL_ACTORS)
    log("COLLISION_ASSETS: %d / COLLISION_TRACE_BAD: %d / COMPONENT_BAD: %d"
        % (len(assets), len(bad), len(component_bad)))
    log("PLAYERSTART_COUNT: %d / PLAYERSTART_PROBLEMS: %d / LEVEL_ACTORS: %d"
        % (len(starts), len(start_problems), len(all_actors)))
    restored_level = None
    restored_camera = 0
    if switched and previous_level and previous_level != LEVEL_PATH:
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
    if switched:
        log("RESTORED_LEVEL: %s   CAMERA_RESTORED: %s"
            % (previous_level if restored_level else "FAILED",
               "yes" if restored_camera == 0 else "NO"))
        ok = ok and bool(restored_level) and restored_camera == 0
    log("COLLISION_VERIFY: %s" % ("PASS" if ok else "FAIL"))
    for item in (bad + component_bad + start_problems)[:10]:
        log("  COLLISION_VERIFY_PROBLEM: %s" % item)
    return 0 if ok else 1


def pie_world_player():
    subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    world = subsystem.get_game_world() if hasattr(subsystem, "get_game_world") else None
    if world is None:
        return None, None, None
    player = unreal.GameplayStatics.get_player_character(world, 0)
    return world, player, player.get_component_by_class(unreal.CharacterMovementComponent) \
        if player else None


def mode_pie_check():
    if unreal is None:
        log("PIE_CHECK: FAIL (needs the editor)")
        return 1
    world, player, movement = pie_world_player()
    if world is None or player is None:
        log("PIE_CHECK: FAIL (PIE player not found; StartPIE first)")
        return 1
    location = player.get_actor_location()
    capsule = player.get_component_by_class(unreal.CapsuleComponent)
    half = capsule.get_scaled_capsule_half_height() if capsule else None
    falling = movement.is_falling() if movement else None
    mode = movement.movement_mode if movement else None
    velocity = movement.velocity if movement else None
    # Ground height from the fixed HFL at the plaza start.
    try:
        heap = C.parse_hfl(open(C.research_path(HFL_REL), "rb").read())
        n = heap["yf_num_x"]
        fx = PLAYER_START_LOCATION[0] / heap["face_size"]
        fz = -PLAYER_START_LOCATION[1] / heap["face_size"]
        ix, iz = int(fx), int(fz)
        tx, tz = fx - ix, fz - iz
        h = heap["heights"]
        h00 = h[iz * n + ix]
        h10 = h[iz * n + ix + 1]
        h01 = h[(iz + 1) * n + ix]
        h11 = h[(iz + 1) * n + ix + 1]
        ground = (h00 * (1 - tx) + h10 * tx) * (1 - tz) + (h01 * (1 - tx) + h11 * tx) * tz
    except Exception:  # noqa: BLE001
        ground = None
    expected_z = ground + half if (ground is not None and half is not None) else None
    moved = None
    if os.path.exists(PIE_BEFORE):
        try:
            before = read_json(PIE_BEFORE)
            moved = math.sqrt((location.x - before["x"]) ** 2 +
                              (location.y - before["y"]) ** 2 +
                              (location.z - before["z"]) ** 2)
        except Exception:  # noqa: BLE001
            moved = None
    ok = (falling is False and "MOVE_WALKING" in str(mode)
          and half is not None and abs(half - 90.0) < 0.01
          and expected_z is not None and abs(location.z - expected_z) < 12.0
          and (moved is None or moved > 0.05))
    log("PIE_PLAYER: %s / PIE_WORLD: %s" % (player.get_path_name(), world.get_path_name()))
    log("PIE_PLAYER_LOC: %.3f %.3f %.3f / PIE_GROUND: %s / PIE_EXPECTED_CAPSULE_Z: %s"
        % (location.x, location.y, location.z,
           "%.3f" % ground if ground is not None else "?",
           "%.3f" % expected_z if expected_z is not None else "?"))
    log("PIE_IS_FALLING: %s / PIE_MOVEMENT_MODE: %s / PIE_CAPSULE_HALF: %s"
        % (falling, mode, half))
    if moved is not None:
        log("PIE_WALK_MOVED_CM: %.4f" % moved)
    log("PIE_CHECK: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_pie_walk():
    if unreal is None:
        log("PIE_WALK: FAIL (needs the editor)")
        return 1
    world, player, movement = pie_world_player()
    if world is None or player is None:
        log("PIE_WALK: FAIL (PIE player not found; StartPIE first)")
        return 1
    location = player.get_actor_location()
    write_json(PIE_BEFORE, {"x": location.x, "y": location.y, "z": location.z,
                             "level": world.get_path_name()})
    player.add_movement_input(unreal.Vector(1.0, 0.0, 0.0), 1.0, True)
    log("PIE_WALK_INPUT: forward / BEFORE: %.3f %.3f %.3f"
        % (location.x, location.y, location.z))
    log("PIE_WALK: INPUT_ADDED")
    return 0


def read_command(default_mode="status"):
    if os.path.exists(COMMAND_PATH):
        with open(COMMAND_PATH, encoding="utf-8") as handle:
            return json.load(handle)
    return {"mode": default_mode}


def cli(argv=None):
    if argv is None:
        argv = sys.argv[1:] if sys and str(sys.argv[0]).lower().endswith(".py") else []
    index = 0
    while index < len(argv):
        token = argv[index]
        if token == "--map":
            index += 2
            continue
        if token.startswith("--map="):
            index += 1
            continue
        if token.startswith("--"):
            return token[2:]
        index += 1
    return None


def mode_status():
    return mode_verify_data()


def main():
    try:
        argv = sys.argv[1:] if sys and str(sys.argv[0]).lower().endswith(".py") else []
        select_map(requested_map(argv))
        mode = cli(argv)
        if mode is None:
            mode = read_command(default_mode="status").get("mode", "status")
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
        if mode == "pie-check":
            return mode_pie_check()
        if mode == "pie-walk":
            return mode_pie_walk()
        if mode in ("status", "verify-data"):
            return mode_verify_data()
        log("UNKNOWN MODE: %r" % mode)
        return 1
    except Exception as error:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        log("ERROR: %s: %s" % (type(error).__name__, error))
        return 1


if __name__ in ("__main__", "__mcp__"):
    _entry = main()
    if __name__ != "__mcp__":
        raise SystemExit(_entry)
