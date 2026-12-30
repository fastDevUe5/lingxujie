"""P2-01 (LXJ-714) UE-side read-only readback.

Runs inside UnrealEditor-Cmd.exe -run=pythonscript (headless, -nullrhi, hidden).
Reads Saved/OriginalClient/p2-01/readback/ue/readback-input.json and writes
Saved/OriginalClient/p2-01/readback/readback-output.json.

Reads only through official editor APIs (unreal.AnimPoseExtensions.get_anim_pose_at_time,
unreal.AnimationLibrary.*, Skeleton.get_reference_pose, SkeletalMesh bone tree). No import,
no save, no material/texture reads. Runtime playback/skin deformation claims: none.
"""
import json
import traceback
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[2]
INPUT_REL = "Saved/OriginalClient/p2-01/readback/ue/readback-input.json"
OUTPUT_REL = "Saved/OriginalClient/p2-01/readback/readback-output.json"
DONE_MARKER = "P2_READBACK: DONE"
TRACK_COUNT_SOURCE = (
    "unreal.AnimationLibrary.get_animation_track_names (AnimationBlueprintLibrary.h:80, "
    "UCLASS meta ScriptName=AnimationLibrary) -> Array[Name] length"
)
BONE_NAMES_SOURCE = (
    "unreal.Skeleton.get_reference_pose -> unreal.AnimPoseExtensions.get_bone_names "
    "(AnimPose.h; Skeleton.h ScriptMethod get_reference_pose -> AnimPose)"
)
POSE_API_SOURCE = (
    "unreal.AnimPoseExtensions.get_anim_pose_at_time(anim, time, AnimPoseEvaluationOptions) "
    "with AnimDataEvalType.SOURCE + get_bone_pose(pose, bone, AnimPoseSpaces.LOCAL) "
    "(official AnimPose API; raw AnimationLibrary track APIs are deprecated no-ops in 5.8)"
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


def normalize_bone_name(name):
    return str(name).replace("-", " ").strip().lower()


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


def vec(v):
    return [float(x) for x in (v.x, v.y, v.z)]


def quat(q):
    return [float(x) for x in (q.x, q.y, q.z, q.w)]


def main():
    input_path = ROOT / INPUT_REL
    output_path = ROOT / OUTPUT_REL
    result = {
        "schema_version": 1,
        "card": "LXJ-714",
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
        target = str(spec.get("ue_target_path", ""))
        if not target:
            raise ValueError("readback-input missing ue_target_path")
        registry = unreal.AssetRegistryHelpers.get_asset_registry()
        job_out = {
            "job_id": str(spec.get("job_id", "p2_boss01_sample")),
            "ue_target_path": target,
            "registry_packages": _asset_data_map(registry, target),
            "assets": [],
            "errors": [],
        }
        expected = spec.get("expected_packages") or []
        asset_records = {}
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
                        pose = obj.get_reference_pose()
                        pose_names = _clean_names(pose.get_bone_names()) if pose is not None else []
                        details["pose_bone_names"] = pose_names
                        details["pose_bone_names_normalized"] = sorted(normalize_bone_name(n) for n in pose_names)
                        details["pose_bone_names_count"] = len(pose_names)
                        details["pose_bone_names_source"] = BONE_NAMES_SOURCE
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
                        details["skinning_api"] = "unavailable through this UE Python API (no vertex/skin weight accessor exposed); source-side glTF stats only"
                        pose = skel.get_reference_pose() if skel is not None else None
                        pose_names = _clean_names(pose.get_bone_names()) if pose is not None else []
                        details["bone_names"] = pose_names
                        details["bone_names_count"] = len(pose_names)
                        try:
                            parents = {}
                            for bname in pose_names:
                                parents[bname] = _as_name(obj.get_bone_parent(bname))
                            details["root_bones"] = [n for n in pose_names if parents.get(n) == ""]
                            details["bone_parents"] = parents
                        except Exception as exc:  # noqa: BLE001
                            details["bone_hierarchy_error"] = "%s: %s" % (type(exc).__name__, exc)
                    elif cls == "AnimSequence":
                        details["sequence_length"] = float(obj.get_editor_property("sequence_length"))
                        try:
                            skel = obj.get_editor_property("skeleton")
                            details["skeleton_path"] = skel.get_path_name() if skel is not None else None
                        except Exception:  # noqa: BLE001
                            details["skeleton_path"] = None
                        track_names = _clean_names(unreal.AnimationLibrary.get_animation_track_names(obj))
                        details["track_count"] = len(track_names)
                        details["track_names"] = track_names
                        details["track_names_normalized"] = sorted(normalize_bone_name(n) for n in track_names)
                        details["track_count_source"] = TRACK_COUNT_SOURCE
                        details["track_names_source"] = TRACK_COUNT_SOURCE
                        details["num_frames"] = int(unreal.AnimationLibrary.get_num_frames(obj))
                        details["num_keys"] = int(unreal.AnimationLibrary.get_num_keys(obj))
                        details["rate_scale"] = float(unreal.AnimationLibrary.get_rate_scale(obj))
                        details["pose_api_source"] = POSE_API_SOURCE
                    elif cls == "PhysicsAsset":
                        details["constraint_count"] = len(obj.get_constraints(False))
                    asset_records[pkg] = record
                else:
                    record["details"]["load_error"] = "unreal.load_object returned None"
            except Exception as exc:  # noqa: BLE001
                record["details"]["load_error"] = "%s: %s" % (type(exc).__name__, exc)
                job_out["errors"].append("asset %s: %s: %s" % (pkg, type(exc).__name__, exc))
            job_out["assets"].append(record)

        # Skeleton hierarchy: Skeleton.h exposes no script parent API, but the
        # SkeletalMesh bound to this skeleton does (get_bone_parent).
        skeleton_rec = next((r for r in job_out["assets"] if r.get("actual_class") == "Skeleton"), None)
        mesh_rec = next((r for r in job_out["assets"] if r.get("actual_class") == "SkeletalMesh"), None)
        if skeleton_rec is not None and "root_bones" not in skeleton_rec["details"] and mesh_rec is not None:
            mesh_det = mesh_rec["details"]
            if (
                mesh_det.get("skeleton_path") == skeleton_rec.get("object_path")
                and mesh_det.get("bone_parents")
                and mesh_det.get("bone_names_count") == skeleton_rec["details"].get("pose_bone_names_count")
            ):
                skeleton_rec["details"]["root_bones"] = list(mesh_det.get("root_bones") or [])
                skeleton_rec["details"]["bone_parents"] = dict(mesh_det.get("bone_parents") or {})
                skeleton_rec["details"]["bone_hierarchy_source"] = (
                    "unreal.SkeletalMesh.get_bone_parent(bone_name) via the SkeletalMesh bound to this Skeleton "
                    "(Skeleton.h exposes no script parent accessor)"
                )

        expected_pkgs = sorted(str(item.get("package_name", "")) for item in expected)
        actual_pkgs = sorted(job_out["registry_packages"].keys())
        if expected_pkgs != actual_pkgs:
            job_out["errors"].append(
                "registry package set mismatch: expected=%r actual=%r" % (expected_pkgs, actual_pkgs)
            )

        # Pose sampling (official AnimPose evaluation API).
        skeleton_details = None
        for rec in job_out["assets"]:
            if rec["actual_class"] == "Skeleton":
                skeleton_details = rec["details"]
                break
        ref_names = skeleton_details.get("pose_bone_names", []) if skeleton_details else []
        normalized_to_actual = {normalize_bone_name(n): n for n in ref_names}
        pose_samples = []
        for anim_spec in spec.get("animations", []):
            asset_name = str(anim_spec.get("asset_name", ""))
            clip_name = str(anim_spec.get("clip_name", ""))
            object_path = str(anim_spec.get("object_path", ""))
            labels = list(anim_spec.get("sample_labels", []))
            times = [float(t) for t in anim_spec.get("sample_times", [])]
            entry = {
                "clip_name": clip_name,
                "asset_name": asset_name,
                "object_path": object_path,
                "samples": [],
                "errors": [],
                "pose_api_source": POSE_API_SOURCE,
            }
            try:
                anim = unreal.load_object(None, object_path)
                if anim is None:
                    raise ValueError("load_object returned None")
                options = unreal.AnimPoseEvaluationOptions()
                options.set_editor_property("evaluation_type", unreal.AnimDataEvalType.SOURCE)
                options.set_editor_property("should_retarget", False)
                options.set_editor_property("extract_root_motion", False)
                options.set_editor_property("incorporate_root_motion_into_pose", False)
                for label, t in zip(labels, times):
                    pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(anim, t, options)
                    sample = {"label": str(label), "time": float(t), "bones": {}}
                    for norm_name, actual_name in normalized_to_actual.items():
                        tr = unreal.AnimPoseExtensions.get_bone_pose(pose, actual_name, unreal.AnimPoseSpaces.LOCAL)
                        sample["bones"][norm_name] = {
                            "t": vec(tr.translation),
                            "q": quat(tr.rotation),
                            "s": vec(tr.scale3d),
                        }
                    entry["samples"].append(sample)
            except Exception as exc:  # noqa: BLE001
                entry["errors"].append("%s: %s" % (type(exc).__name__, exc))
                entry["traceback"] = traceback.format_exc()
            pose_samples.append(entry)
        job_out["pose_samples"] = pose_samples

        all_errors = list(job_out["errors"])
        for asset in job_out["assets"]:
            if not asset.get("loaded"):
                all_errors.append("asset %s failed to load" % asset.get("package"))
            elif asset.get("actual_class") != asset.get("expected_class"):
                all_errors.append(
                    "class mismatch %s expected=%s actual=%s"
                    % (asset.get("package"), asset.get("expected_class"), asset.get("actual_class"))
                )
        for entry in pose_samples:
            for err in entry.get("errors", []):
                all_errors.append("pose %s: %s" % (entry.get("clip_name"), err))
        result["jobs"].append(job_out)
        result["errors"] = all_errors
        result["ok"] = not all_errors
        log("readback %s packages=%d anims=%d" % ("OK" if result["ok"] else "FAILED", len(expected), len(pose_samples)))
    except Exception as exc:  # noqa: BLE001
        result["ok"] = False
        result["errors"].append("%s: %s" % (type(exc).__name__, exc))
        result["traceback"] = traceback.format_exc()
        log("readback FAILED %s: %s" % (type(exc).__name__, exc))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(result, handle, ensure_ascii=False, indent=2)
    if result["ok"]:
        total_packages = sum(len(j["assets"]) for j in result["jobs"])
        total_samples = sum(len(a.get("samples", [])) for j in result["jobs"] for a in j.get("pose_samples", []))
        log("%s jobs=%d packages=%d samples=%d" % (DONE_MARKER, len(result["jobs"]), total_packages, total_samples))
    else:
        log("P2_READBACK: FAILED " + " | ".join(result["errors"][:3]))
        unreal.log_error("[LingXuJie] P2_READBACK: FAILED")
        raise RuntimeError("P2 readback failed: " + " | ".join(result["errors"][:3]))


if __name__ == "__main__":
    main()
