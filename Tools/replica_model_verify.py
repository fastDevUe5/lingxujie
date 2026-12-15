"""LXJ-464: read every imported character model back from the editor and verify it.

Run inside the editor:

    bash Tools/uepy.sh Tools/replica_model_verify.py

Mode comes from Saved/ReplicaModels/command.json ({"mode":"verify"}).  The gate enumerates
/Game/Replica/Characters from the mapping ledger, checks classes, Skeleton/PhysicsAsset paths,
bone names, material slot names, vertex counts and bounds.  Bone names are read through the
official USkeletalMeshComponent::GetBoneName API (verified in UE 5.8: Skeleton BoneTree
FBoneNode.Name is deprecated and protected in Python).  Interchange sanitises joint names at
import (InterchangeHelper.cpp:58-86); the conversion ledger carries the exact expected names.

Acceptance after owner decision A (6 duplicate-bone records blocked, 1 empty skipped; UE
GetNumVerts is recorded as the render count and is not compared to glTF POSITION):
  ASSETS: SKELETALMESH=1932 SKELETON=1932 PHYSICSASSET=1932 STATICMESH=2390
  MISSING: 0   EXTRA: 0   MATERIAL_ASSETS_CREATED: 0
  SKELETON_BONE_MISMATCH: 0   MATERIAL_SLOT_MISMATCH: 0
  VERTEX_COUNT_API_FAIL: 0   BOUNDS_MISMATCH: 0
  BLOCKED_DUPLICATE_BONE_RECORDS: 6   BLOCKED_ASSETS_IMPORTED: 0
  RERUN_CHANGED: 0   LEDGER_SHA256: <mapping ledger sha256>
  MODEL_IMPORT: PASS
"""

import json
import os
import sys
from collections import Counter

try:
    import unreal
except ImportError:
    unreal = None

if unreal is not None:
    _TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
else:
    _TOOLS = os.path.dirname(os.path.abspath(__file__))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
sys.modules.pop("replica_model_gltf", None)
import replica_model_gltf as R  # noqa: E402

EXPECTED_SKELETAL = 1932
EXPECTED_STATIC = 2390
EXPECTED_SKELETON = 1932
EXPECTED_PHYSICS = 1932
EXPECTED_PRIMARY = EXPECTED_SKELETAL + EXPECTED_STATIC
EXPECTED_BLOCKED = 6
BOUNDS_TOLERANCE = 0.01
BOUNDS_RELATIVE_TOLERANCE = 1e-6

_BONE_COMPONENT = None
_SKEL_SUBSYSTEM = None


def log(message):
    print(message, flush=True)


def normalize_object_path(path):
    return str(path).split(".")[0]


def bone_component():
    global _BONE_COMPONENT
    if _BONE_COMPONENT is None:
        _BONE_COMPONENT = unreal.SkeletalMeshComponent()
    return _BONE_COMPONENT


def skel_subsystem():
    global _SKEL_SUBSYSTEM
    if _SKEL_SUBSYSTEM is None:
        _SKEL_SUBSYSTEM = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
    return _SKEL_SUBSYSTEM


def release_bone_component():
    """Drop the readback component's mesh reference before unloading its package."""
    global _BONE_COMPONENT
    if _BONE_COMPONENT is None:
        return
    try:
        _BONE_COMPONENT.set_editor_property("skeletal_mesh_asset", None)
    except Exception:  # noqa: BLE001 - best effort; the package list below still works
        pass
    _BONE_COMPONENT = None


def unload_asset_paths(paths):
    """Unload verified asset packages so a full readback does not keep 8,186 assets resident."""
    packages = []
    seen = set()
    for path in paths:
        if not path:
            continue
        asset = unreal.load_asset(path)
        if asset is None:
            continue
        package = asset.get_package()
        if package is None:
            continue
        key = package.get_name()
        if key in seen:
            continue
        seen.add(key)
        packages.append(package)
    if not packages:
        return True
    try:
        result = unreal.EditorLoadingAndSavingUtils.unload_packages(packages)
    except Exception as error:  # noqa: BLE001
        log("VERIFY_UNLOAD_API_FAIL: %s: %s" % (type(error).__name__, error))
        return False
    unloaded = result[0] if isinstance(result, tuple) else bool(result)
    if not unloaded:
        log("VERIFY_UNLOAD_FAIL: %d package(s)" % len(packages))
    return bool(unloaded)


def registry_assets():
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    found = {}
    for entry in registry.get_assets_by_path(R.ASSET_ROOT, recursive=True):
        found[str(entry.package_name)] = str(entry.asset_class_path.asset_name)
    return found


def material_assets_under_root():
    return sorted("%s [%s]" % (package, klass)
                  for package, klass in registry_assets().items()
                  if klass in ("Material", "MaterialInstanceConstant", "MaterialInstanceDynamic"))


def expected_ue_bounds(conversion_row, model_class):
    bounds = None
    if model_class == "StaticMesh":
        bounds = conversion_row.get("bounds_gltf_used")
    if not bounds:
        bounds = conversion_row.get("bounds_gltf")
    if not bounds:
        return None, None
    gmin, gmax = bounds["min"], bounds["max"]
    origin = [
        (gmin[0] + gmax[0]) * 50.0,
        (gmin[2] + gmax[2]) * 50.0,
        (gmin[1] + gmax[1]) * 50.0,
    ]
    extent = [
        (gmax[0] - gmin[0]) * 50.0,
        (gmax[2] - gmin[2]) * 50.0,
        (gmax[1] - gmin[1]) * 50.0,
    ]
    return origin, extent


def expected_aux_paths(mapping_row):
    if mapping_row["model_class"] != "SkeletalMesh":
        return None, None
    base = mapping_row["object_path"]
    return base + "_Skeleton", base + "_PhysicsAsset"


def _slot_names(slots):
    return [str(entry.get_editor_property("material_slot_name")) for entry in slots]


def verify_identity(mapping_row, conversion_row):
    """Return (problems, detail) for one imported asset."""
    if unreal is None:
        return ["verify needs the editor"], {}
    problems = []
    detail = {}
    expected_class = mapping_row["model_class"]
    path = mapping_row["object_path"]
    mesh = unreal.load_asset(path)
    if mesh is None:
        return ["missing"], {"expected": path}
    actual_class = mesh.get_class().get_name()
    detail["class"] = actual_class
    want_class = unreal.SkeletalMesh if expected_class == "SkeletalMesh" else unreal.StaticMesh
    if not isinstance(mesh, want_class) or actual_class != expected_class:
        problems.append("class %s != %s" % (actual_class, expected_class))
    # Vertex count.
    try:
        if expected_class == "SkeletalMesh":
            actual_verts = skel_subsystem().get_num_verts(mesh, 0)
        else:
            actual_verts = unreal.EditorStaticMeshLibrary.get_number_verts(mesh, 0)
    except Exception as error:  # noqa: BLE001
        actual_verts = None
        problems.append("vertex_count_api %s: %s" % (type(error).__name__, error))
    detail["vertex_count"] = actual_verts
    detail["expected_vertex_count"] = conversion_row.get("vertex_count")
    # A revision: GetNumVerts is the UE render-LOD count (importer-defined) and is recorded,
    # not compared with the glTF POSITION total.  The conversion gate owns the exact geometry count.
    # Bounds.
    exp_origin, exp_extent = expected_ue_bounds(conversion_row, expected_class)
    bounds_source = "bounds_gltf_used" if (
        expected_class == "StaticMesh" and conversion_row.get("bounds_gltf_used")) else "bounds_gltf"
    scale = max([abs(value) for value in (exp_origin or []) + (exp_extent or [])] or [0.0])
    bounds_tolerance = max(BOUNDS_TOLERANCE, BOUNDS_RELATIVE_TOLERANCE * scale)
    try:
        bounds = mesh.get_bounds()
        actual_origin = [bounds.origin.x, bounds.origin.y, bounds.origin.z]
        actual_extent = [bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z]
    except Exception as error:  # noqa: BLE001
        actual_origin = actual_extent = None
        problems.append("bounds_api %s: %s" % (type(error).__name__, error))
    detail["bounds_origin"] = actual_origin
    detail["bounds_extent"] = actual_extent
    detail["expected_bounds_origin"] = exp_origin
    detail["expected_bounds_extent"] = exp_extent
    detail["bounds_source"] = bounds_source
    detail["bounds_tolerance"] = bounds_tolerance
    if actual_origin is not None and exp_origin is not None:
        if (any(abs(actual_origin[i] - exp_origin[i]) > bounds_tolerance for i in range(3))
                or any(abs(actual_extent[i] - exp_extent[i]) > bounds_tolerance for i in range(3))):
            problems.append("bounds")
    # Material slots.
    try:
        if expected_class == "SkeletalMesh":
            slots = mesh.get_editor_property("materials")
            slot_names = _slot_names(slots)
        else:
            slots = mesh.get_editor_property("static_materials")
            slot_names = _slot_names(slots)
    except Exception as error:  # noqa: BLE001
        slot_names = None
        problems.append("material_slot_api %s: %s" % (type(error).__name__, error))
    detail["material_slots"] = slot_names
    expected_slots = conversion_row.get("gltf_material_names", [])
    detail["expected_material_slots"] = expected_slots
    if slot_names is not None:
        default_slot_allowed = (conversion_row.get("material_count") == 0
                                and slot_names == ["-1"])
        detail["material_slot_order_matches"] = slot_names == list(expected_slots)
        detail["material_default_slot_allowed"] = default_slot_allowed
        if not default_slot_allowed and sorted(slot_names) != sorted(expected_slots):
            problems.append("material_slot_names %d vs %d"
                            % (len(slot_names), len(expected_slots)))
    if expected_class == "SkeletalMesh":
        skeleton = mesh.get_editor_property("skeleton")
        physics = mesh.get_editor_property("physics_asset")
        expected_skeleton, expected_physics = expected_aux_paths(mapping_row)
        actual_skeleton = normalize_object_path(skeleton.get_path_name()) if skeleton else None
        actual_physics = normalize_object_path(physics.get_path_name()) if physics else None
        detail["skeleton"] = actual_skeleton
        detail["physics"] = actual_physics
        detail["expected_skeleton"] = expected_skeleton
        detail["expected_physics"] = expected_physics
        if skeleton is None:
            problems.append("skeleton_missing")
        elif actual_skeleton != expected_skeleton:
            problems.append("skeleton_path")
        if physics is None:
            problems.append("physics_missing")
        elif actual_physics != expected_physics:
            problems.append("physics_path")
        try:
            component = bone_component()
            component.set_editor_property("skeletal_mesh_asset", mesh)
            count = component.get_num_bones()
            names = [str(component.get_bone_name(i)) for i in range(count)]
        except Exception as error:  # noqa: BLE001
            count = None
            names = None
            problems.append("bone_api %s: %s" % (type(error).__name__, error))
        # UE 5.8 Interchange applies the joint-name rule (space -> '-', '+' -> '_', invalid chars
        # -> '_') when the skeleton is built.  Measured on the first pilot (Bip01 Footsteps ->
        # Bip01-Footsteps); the raw glTF node names keep the source spelling for the ledger check.
        expected_names = conversion_row.get("joint_names_ue")
        if expected_names is None:
            expected_names = [R.sanitize_interchange_name(name, True)
                              for name in conversion_row.get("joint_names", [])]
        else:
            expected_names = list(expected_names)
        detail["bone_count"] = count
        detail["expected_bone_count"] = len(expected_names)
        detail["synthetic_root_added"] = conversion_row.get("synthetic_root_added", False)
        detail["synthetic_root_name"] = conversion_row.get("synthetic_root_name")
        if count is not None and count != len(expected_names):
            problems.append("bone_count %d != %d" % (count, len(expected_names)))
        if names is not None and expected_names is not None:
            if sorted(names) != sorted(expected_names):
                expected_counts = Counter(expected_names)
                actual_counts = Counter(names)
                detail["bone_names_missing"] = sorted((expected_counts - actual_counts).elements())[:10]
                detail["bone_names_unexpected"] = sorted((actual_counts - expected_counts).elements())[:10]
                problems.append("bone_names")
            else:
                detail["bone_order_matches"] = names == list(expected_names)
                if names != list(expected_names):
                    detail["bone_order_differs"] = True
    else:
        if mapping_row["model_class"] == "StaticMesh":
            detail["skeleton"] = None
    return problems, detail


def _verify_mode():
    if not R.inputs_pass():
        log("MODEL_IMPORT: FAIL (inputs not PASS)")
        return 1
    if unreal is None:
        log("MODEL_IMPORT: FAIL (needs the editor)")
        return 1
    conversion = R.load_conversion()
    mapping = R.load_assets_mapping()
    imports = R.load_imports()
    if not mapping:
        log("MODEL_IMPORT: FAIL (mapping ledger missing)")
        return 1
    release_bone_component()
    expected_classes = {"SkeletalMesh": EXPECTED_SKELETAL, "Skeleton": EXPECTED_SKELETON,
                        "PhysicsAsset": EXPECTED_PHYSICS, "StaticMesh": EXPECTED_STATIC}
    expected_paths = {}
    primary_identities = []
    blocked_identities = []
    for identity, mapping_row in mapping.items():
        if mapping_row.get("model_class") == "BLOCKED":
            blocked_identities.append(identity)
            continue
        if mapping_row["model_class"] not in ("SkeletalMesh", "StaticMesh"):
            continue
        primary_identities.append(identity)
        expected_paths[mapping_row["object_path"]] = mapping_row["model_class"]
        skeleton, physics = expected_aux_paths(mapping_row)
        if skeleton:
            expected_paths[skeleton] = "Skeleton"
            expected_paths[physics] = "PhysicsAsset"
    registry = registry_assets()
    actual_under_root = {path: klass for path, klass in registry.items() if path.startswith(R.ASSET_ROOT + "/")}
    missing = sorted(set(expected_paths) - set(actual_under_root))
    extra = sorted(set(actual_under_root) - set(expected_paths))
    material_assets = material_assets_under_root()

    counts = {"SkeletalMesh": 0, "Skeleton": 0, "PhysicsAsset": 0, "StaticMesh": 0}
    for klass in actual_under_root.values():
        if klass in counts:
            counts[klass] += 1

    rows = []
    counters = {
        "skeleton_bone_mismatch": 0,
        "material_slot_mismatch": 0,
        "vertex_count_api_fail": 0,
        "bounds_mismatch": 0,
        "class_mismatch": 0,
        "other": 0,
    }
    unload_paths = []
    for record_index, identity in enumerate(sorted(primary_identities), 1):
        mapping_row = mapping[identity]
        conversion_row = conversion.get(identity)
        if not conversion_row or conversion_row.get("status") != "ok":
            counters["other"] += 1
            rows.append({"identity": identity, "object_path": mapping_row["object_path"],
                         "problems": ["conversion_row_missing"], "detail": {}})
            continue
        problems, detail = verify_identity(mapping_row, conversion_row)
        rows.append({"identity": identity, "object_path": mapping_row["object_path"],
                     "model_class": mapping_row["model_class"],
                     "problems": problems, "detail": detail})
        if any(problem.startswith("class") for problem in problems):
            counters["class_mismatch"] += 1
        if any(problem.startswith("bone") or problem in ("skeleton_missing", "skeleton_path")
               for problem in problems):
            counters["skeleton_bone_mismatch"] += 1
        if any(problem.startswith("material_slot") for problem in problems):
            counters["material_slot_mismatch"] += 1
        if any(problem.startswith("vertex_count_api") for problem in problems):
            counters["vertex_count_api_fail"] += 1
        if any(problem == "bounds" or problem.startswith("bounds") for problem in problems):
            counters["bounds_mismatch"] += 1
        if any(problem in ("missing", "physics_missing", "physics_path")
               or problem.startswith("material_slot_api") or problem.startswith("bone_api")
               or problem.startswith("bounds_api")
               for problem in problems):
            counters["other"] += 1
        unload_paths.append(mapping_row["object_path"])
        if mapping_row["model_class"] == "SkeletalMesh":
            skeleton, physics = expected_aux_paths(mapping_row)
            unload_paths.extend([skeleton, physics])
        if record_index % 200 == 0:
            release_bone_component()
            unload_asset_paths(unload_paths)
            unload_paths = []

    if unload_paths:
        release_bone_component()
        unload_asset_paths(unload_paths)

    blocked_imported = sorted(identity for identity in blocked_identities if identity in imports)

    ledger_sha = R.sha256_file(R.ASSETS) if os.path.exists(R.ASSETS) else "MISSING"
    verify_sha = R.canonical_sha(rows) if rows else "EMPTY"
    previous = None
    if os.path.exists(R.VERIFY_STATE):
        try:
            with open(R.VERIFY_STATE, encoding="utf-8") as handle:
                previous = json.load(handle)
        except (OSError, json.JSONDecodeError):
            previous = None
    if previous is None:
        rerun_changed = "N/A (first verify)"
    elif previous.get("verify_sha256") == verify_sha and previous.get("ledger_sha256") == ledger_sha:
        rerun_changed = 0
    else:
        rerun_changed = 1
    R.write_jsonl(R.VERIFY, rows)

    pass_conditions = (
        not missing and not extra and not material_assets
        and counts == expected_classes
        and len(primary_identities) == EXPECTED_PRIMARY
        and counters["skeleton_bone_mismatch"] == 0
        and counters["material_slot_mismatch"] == 0
        and counters["vertex_count_api_fail"] == 0
        and counters["bounds_mismatch"] == 0
        and counters["class_mismatch"] == 0
        and counters["other"] == 0
        and len(imports) == EXPECTED_PRIMARY
        and len(blocked_identities) == EXPECTED_BLOCKED
        and not blocked_imported
        and len(R.read_jsonl(R.IMPORT_FAILURES)) == 0
    )
    state = {
        "verify_sha256": verify_sha,
        "ledger_sha256": ledger_sha,
        "pass_conditions": pass_conditions,
        "counts": counters,
        "asset_counts": counts,
        "missing": missing,
        "extra": extra,
        "material_assets": material_assets,
        "import_ledger": len(imports),
        "blocked_identities": len(blocked_identities),
        "blocked_imported": blocked_imported,
    }
    with open(R.VERIFY_STATE, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(state, handle, ensure_ascii=False, sort_keys=True, indent=1)

    log("ASSETS: SKELETALMESH=%d SKELETON=%d PHYSICSASSET=%d STATICMESH=%d"
        % (counts["SkeletalMesh"], counts["Skeleton"], counts["PhysicsAsset"], counts["StaticMesh"]))
    log("MISSING: %d   EXTRA: %d   MATERIAL_ASSETS_CREATED: %d"
        % (len(missing), len(extra), len(material_assets)))
    log("SKELETON_BONE_MISMATCH: %d   MATERIAL_SLOT_MISMATCH: %d"
        % (counters["skeleton_bone_mismatch"], counters["material_slot_mismatch"]))
    log("VERTEX_COUNT_API_FAIL: %d   BOUNDS_MISMATCH: %d"
        % (counters["vertex_count_api_fail"], counters["bounds_mismatch"]))
    log("BLOCKED_DUPLICATE_BONE_RECORDS: %d   BLOCKED_ASSETS_IMPORTED: %d"
        % (len(blocked_identities), len(blocked_imported)))
    log("CLASS_MISMATCH: %d   OTHER_PROBLEMS: %d"
        % (counters["class_mismatch"], counters["other"]))
    log("IMPORT_LEDGER: %d/%d" % (len(imports), EXPECTED_PRIMARY))
    log("RERUN_CHANGED: %s   LEDGER_SHA256: %s" % (rerun_changed, ledger_sha))
    log("MODEL_IMPORT: %s" % ("PASS" if pass_conditions else "FAIL"))
    if not pass_conditions:
        for path in missing[:5]:
            log("  MISSING: %s" % path)
        for path in extra[:5]:
            log("  EXTRA: %s" % path)
        for item in material_assets[:5]:
            log("  MATERIAL_ASSET: %s" % item)
        # Keep the console output bounded: at most 20 problem lines.
        shown = 0
        for row in rows:
            if row["problems"]:
                log("  PROBLEM: %s %s" % (row["identity"], row["problems"]))
                shown += 1
                if shown >= 20:
                    break
    return 0 if pass_conditions else 1


def cli():
    args = sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else []
    mode = None
    index = 0
    while index < len(args):
        token = args[index]
        if token == "--limit" and index + 1 < len(args):
            index += 2
            continue
        if token.startswith("--"):
            mode = token[2:]
        index += 1
    command_mode, _command_limit = R.read_command(mode)
    if mode is None:
        mode = command_mode
    return mode


def main():
    mode = cli()
    if mode == "verify":
        return _verify_mode()
    log("UNKNOWN MODE: %r" % mode)
    return 1


if __name__ in ("__main__", "__mcp__"):
    _exit_code = main()
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
