"""P1-04 / LXJ-711 read-only UE native readback (official headless pythonscript).

This script NEVER imports, saves, renames, deletes or modifies any package.
It only enumerates the already-staged P1-03 packages through the Asset Registry,
loads them read-only with unreal.load_object, and reports measured editor-side
facts: object paths/classes, Skeleton bone_tree length and reference-pose bone
names (unreal.Skeleton.get_reference_pose -> unreal.AnimPoseExtensions.get_bone_names),
SkeletalMesh -> Skeleton binding, material slots, AnimSequence length/skeleton
binding and animation track names (unreal.AnimationLibrary.get_animation_track_names,
get_num_frames, get_num_keys). Bone parents/roots are read through
USkeletalMeshEditorSubsystem.get_bone_parent/get_bone_children, but only for bone
names that actually exist in the Skeleton reference pose (calling them with
unknown names logs LogSkeletalMeshEditorSubsystem errors and fails the commandlet).

Input : Saved/OriginalClient/p1-04/ue/readback-input.json (written by readback_native.py)
Output: Saved/OriginalClient/p1-04/ue/readback-output.json
"""

import json
import traceback
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[2]
INPUT_REL = "Saved/OriginalClient/p1-04/ue/readback-input.json"
OUTPUT_REL = "Saved/OriginalClient/p1-04/ue/readback-output.json"
DONE_MARKER = "P1_NATIVE_READBACK: DONE jobs=2 packages=7"
TRACK_COUNT_SOURCE = (
    "unreal.AnimationLibrary.get_animation_track_names (AnimationBlueprintLibrary.h:80, "
    "UCLASS meta ScriptName=AnimationLibrary) -> Array[Name] length"
)
BONE_NAMES_SOURCE = (
    "unreal.Skeleton.get_reference_pose -> unreal.AnimPoseExtensions.get_bone_names "
    "(AnimPose.h:181; Skeleton.h ScriptMethod get_reference_pose -> AnimPose)"
)
PARENT_SOURCE = (
    "USkeletalMeshEditorSubsystem.get_bone_parent/get_bone_children "
    "(SkeletalMeshEditorSubsystem.h:234/:242) called only on reference-pose bone names"
)


def log(text):
    unreal.log("[LingXuJie] " + str(text))


def _as_name(value):
    text = str(value)
    if text in ("None", "", "NAME_None", "NoneNone"):
        return ""
    return text


def _clean_names(items):
    out = []
    for item in items:
        name = _as_name(item)
        if name:
            out.append(name)
    return out


def collect_bone_names(mesh, bone_names):
    """Walk the real mesh bone hierarchy from the root using reference-pose bone names.

    Names come from the Skeleton reference pose (AnimPose.get_bone_names); the
    SkeletalMeshEditorSubsystem parent/children calls are only issued for those
    existing bone names.
    """
    names = _clean_names(bone_names)
    parents = {}
    for name in names:
        try:
            parents[name] = _as_name(mesh.get_bone_parent(name))
        except Exception as exc:
            parents[name] = "__error__:%s" % exc
    roots = [name for name in names if parents.get(name) == ""]
    visited = []
    seen = set()
    children_map = {}
    queue = list(roots)
    index = 0
    while index < len(queue):
        current = queue[index]
        index += 1
        if current in seen:
            continue
        seen.add(current)
        visited.append(current)
        try:
            children = _clean_names(mesh.get_bone_children(current))
        except Exception:
            children = []
        children_map[current] = children
        for child in children:
            if child not in seen:
                queue.append(child)
    return {
        "roots": roots,
        "visited": visited,
        "visited_count": len(visited),
        "children_map": children_map,
        "parents": parents,
        "pose_names": names,
    }


def _asset_data_map(registry, target_path):
    registry.scan_paths_synchronous([target_path], True)
    result = {}
    for asset in list(registry.get_assets_by_path(target_path, recursive=True)):
        pkg = str(asset.package_name)
        name = str(asset.asset_name)
        cls = str(asset.asset_class_path.asset_name)
        result[pkg] = {
            "package": pkg,
            "asset_name": name,
            "asset_class": cls,
            "object_path": "%s.%s" % (pkg, name),
        }
    return result


def main():
    input_path = ROOT / INPUT_REL
    output_path = ROOT / OUTPUT_REL
    result = {
        "schema_version": 1,
        "card": "LXJ-711",
        "ok": False,
        "read_only": True,
        "import_api_called": False,
        "save_api_called": False,
        "engine_version": None,
        "jobs": [],
        "errors": [],
    }
    try:
        result["engine_version"] = str(unreal.SystemLibrary.get_engine_version())
        with input_path.open("r", encoding="utf-8") as handle:
            spec = json.load(handle)
        jobs = spec.get("jobs") if isinstance(spec, dict) else None
        if not isinstance(jobs, list) or not jobs:
            raise ValueError("readback-input has no jobs")

        registry = unreal.AssetRegistryHelpers.get_asset_registry()
        for job_spec in jobs:
            job_id = str(job_spec.get("job_id", ""))
            target = str(job_spec.get("ue_target_path", ""))
            job_out = {
                "job_id": job_id,
                "ue_target_path": target,
                "registry_packages": {},
                "assets": [],
                "errors": [],
            }
            try:
                registry_map = _asset_data_map(registry, target)
                job_out["registry_packages"] = registry_map
                expected = job_spec.get("expected_packages") or []
                candidate_names = [str(x) for x in (job_spec.get("gltf_joint_names") or [])]
                for item in expected:
                    pkg = str(item.get("package_name", ""))
                    name = str(item.get("asset_name", ""))
                    object_path = "%s.%s" % (pkg, name)
                    record = {
                        "package": pkg,
                        "asset_name": name,
                        "object_path": object_path,
                        "expected_class": str(item.get("asset_class", "")),
                        "loaded": False,
                        "actual_class": None,
                        "actual_object_path": None,
                        "details": {},
                    }
                    try:
                        obj = unreal.load_object(None, object_path)
                        if obj is not None:
                            record["loaded"] = True
                            record["actual_class"] = str(obj.get_class().get_name())
                            record["actual_object_path"] = str(obj.get_path_name())
                            cls = record["actual_class"]
                            details = record["details"]
                            if cls == "Skeleton":
                                bone_tree = obj.get_editor_property("bone_tree")
                                details["bone_count"] = len(bone_tree)
                                details["bone_count_source"] = "Skeleton.bone_tree length (Skeleton.h:304)"
                                try:
                                    pose = obj.get_reference_pose()
                                    pose_names = _clean_names(pose.get_bone_names()) if pose is not None else []
                                    details["pose_bone_names"] = pose_names
                                    details["pose_bone_names_count"] = len(pose_names)
                                    details["pose_bone_names_source"] = BONE_NAMES_SOURCE
                                except Exception as exc:
                                    details["pose_bone_names_error"] = "%s: %s" % (type(exc).__name__, exc)
                            elif cls == "SkeletalMesh":
                                skel = obj.get_editor_property("skeleton")
                                details["skeleton_path"] = skel.get_path_name() if skel is not None else None
                                slots = list(obj.get_editor_property("materials"))
                                slot_names = []
                                slot_bindings = []
                                for slot in slots:
                                    slot_names.append(str(slot.get_editor_property("material_slot_name")))
                                    mat = slot.get_editor_property("material_interface")
                                    slot_bindings.append(mat.get_path_name() if mat is not None else "")
                                details["slot_count"] = len(slots)
                                details["slot_names"] = slot_names
                                details["slot_bindings"] = slot_bindings
                                details["bound_slot_count"] = sum(1 for b in slot_bindings if b)
                                details["material_slots_struct"] = "SkeletalMaterial"
                                try:
                                    pose = skel.get_reference_pose() if skel is not None else None
                                    pose_names = _clean_names(pose.get_bone_names()) if pose is not None else []
                                    details["bone_names"] = pose_names
                                    details["bone_names_count"] = len(pose_names)
                                    details["bone_names_source"] = BONE_NAMES_SOURCE
                                    if pose_names:
                                        traversal = collect_bone_names(obj, pose_names)
                                        details["root_bones"] = traversal["roots"]
                                        details["reachable_bone_count"] = traversal["visited_count"]
                                        details["reachable_bone_set_matches_pose"] = set(traversal["visited"]) == set(pose_names)
                                        details["bone_parents"] = traversal["parents"]
                                        details["bone_parent_source"] = PARENT_SOURCE
                                except Exception as exc:
                                    details["bone_names_error"] = "%s: %s" % (type(exc).__name__, exc)
                            elif cls == "AnimSequence":
                                details["sequence_length"] = float(obj.get_editor_property("sequence_length"))
                                try:
                                    skel = obj.get_editor_property("skeleton")
                                    details["skeleton_path"] = skel.get_path_name() if skel is not None else None
                                except Exception as exc:
                                    details["skeleton_path"] = None
                                    details["skeleton_error"] = "%s: %s" % (type(exc).__name__, exc)
                                details["track_count"] = None
                                details["track_count_source"] = TRACK_COUNT_SOURCE
                                try:
                                    track_names = _clean_names(unreal.AnimationLibrary.get_animation_track_names(obj))
                                    details["track_names"] = track_names
                                    details["track_count"] = len(track_names)
                                except Exception as exc:
                                    details["track_error"] = "%s: %s" % (type(exc).__name__, exc)
                                try:
                                    details["num_frames"] = int(unreal.AnimationLibrary.get_num_frames(obj))
                                except Exception as exc:
                                    details["num_frames_error"] = "%s: %s" % (type(exc).__name__, exc)
                                try:
                                    details["num_keys"] = int(unreal.AnimationLibrary.get_num_keys(obj))
                                except Exception as exc:
                                    details["num_keys_error"] = "%s: %s" % (type(exc).__name__, exc)
                            elif cls == "PhysicsAsset":
                                try:
                                    details["constraint_count"] = len(obj.get_constraints())
                                except Exception:
                                    details["constraint_count"] = None
                        else:
                            record["details"]["load_error"] = "unreal.load_object returned None"
                    except Exception as exc:
                        record["details"]["load_error"] = "%s: %s" % (type(exc).__name__, exc)
                        job_out["errors"].append("asset %s: %s: %s" % (pkg, type(exc).__name__, exc))
                    job_out["assets"].append(record)
                expected_pkgs = sorted(str(item.get("package_name", "")) for item in expected)
                actual_pkgs = sorted(registry_map.keys())
                if expected_pkgs != actual_pkgs:
                    job_out["errors"].append(
                        "registry package set mismatch: expected=%r actual=%r" % (expected_pkgs, actual_pkgs)
                    )
            except Exception as exc:
                job_out["errors"].append("%s: %s" % (type(exc).__name__, exc))
            result["jobs"].append(job_out)

        all_errors = []
        for job_out in result["jobs"]:
            all_errors.extend("%s: %s" % (job_out["job_id"], e) for e in job_out["errors"])
            for asset in job_out["assets"]:
                if not asset.get("loaded"):
                    all_errors.append("%s: asset %s failed to load" % (job_out["job_id"], asset.get("package")))
                elif asset.get("actual_class") != asset.get("expected_class"):
                    all_errors.append(
                        "%s: class mismatch %s expected=%s actual=%s"
                        % (job_out["job_id"], asset.get("package"), asset.get("expected_class"), asset.get("actual_class"))
                    )
        result["errors"] = all_errors
        result["ok"] = not all_errors
        package_count = sum(len(job_out["assets"]) for job_out in result["jobs"])
        log(
            "readback %s jobs=%d packages=%d"
            % ("OK" if result["ok"] else "FAILED", len(result["jobs"]), package_count)
        )
    except Exception as exc:
        result["ok"] = False
        result["errors"].append("%s: %s" % (type(exc).__name__, exc))
        result["traceback"] = traceback.format_exc()
        log("readback FAILED %s: %s" % (type(exc).__name__, exc))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    if result["ok"]:
        package_count = sum(len(job_out["assets"]) for job_out in result["jobs"])
        log("P1_NATIVE_READBACK: DONE jobs=%d packages=%d" % (len(result["jobs"]), package_count))
    else:
        log("P1_NATIVE_READBACK: FAILED " + " | ".join(result["errors"][:3]))
        unreal.log_error("[LingXuJie] P1_NATIVE_READBACK: FAILED")
        raise RuntimeError("P1 readback failed: " + " | ".join(result["errors"][:3]))


if __name__ == "__main__":
    main()
