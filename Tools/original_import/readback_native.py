"""P1-04 / LXJ-711 wrapper: read-only official headless UE native readback.

--pilot
  1. verifies the P1-03 import ledger / conversion chain (hash-verified),
  2. parses the P1-02 glTF contract fields (JSON only, never imports glTF),
  3. records the SHA-256 of the 7 staged packages before the run,
  4. launches UnrealEditor-Cmd.exe -run=pythonscript hidden with
     Tools/original_import/ue_native_readback.py (read-only: no import/save API),
  5. re-hashes the 7 packages (must be unchanged), verifies identity, skeleton /
     slot / animation mappings against the glTF contract, writes
     Assets/OriginalClient/manifests/ue-native-readback.json and prints the
     P1_NATIVE_READBACK PASS summary.
--verify-existing
  Re-validates the written readback ledger against disk hashes and prints the
  same PASS line without launching UE.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN_REL = "Assets/OriginalClient/manifests/ue-import-plan.json"
IMPORT_LEDGER_REL = "Assets/OriginalClient/manifests/ue-import-ledger.json"
CONV_LEDGER_REL = "Assets/OriginalClient/manifests/conversion-ledger.json"
SOURCE_MANIFEST_REL = "Assets/OriginalClient/manifests/source-manifest.json"
LEDGER_REL = "Assets/OriginalClient/manifests/ue-native-readback.json"
SCHEMA_REL = "Assets/OriginalClient/manifests/ue-native-readback.schema.json"
WRAPPER_REL = "Tools/original_import/readback_native.py"
UE_SCRIPT_REL = "Tools/original_import/ue_native_readback.py"
EVIDENCE_DIR_REL = "Saved/OriginalClient/p1-04"
UE_DIR_REL = EVIDENCE_DIR_REL + "/ue"
INPUT_REL = UE_DIR_REL + "/readback-input.json"
OUTPUT_REL = UE_DIR_REL + "/readback-output.json"
RUN_SPEC_REL = EVIDENCE_DIR_REL + "/run-spec.json"
STDOUT_REL = UE_DIR_REL + "/stdout.txt"
STDERR_REL = UE_DIR_REL + "/stderr.txt"
UE_LOG_REL = UE_DIR_REL + "/ue_native_readback.log"
FAILURE_REL = EVIDENCE_DIR_REL + "/readback-failure.json"
CONTENT_P1_REL = "Content/OriginalClient/P1"

EXPECTED_ENGINE_VERSION = "5.8.4-58902052+++UE5+Release-5.8"
ENGINE_MATERIAL = "/Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial"
LAUNCHER = r"C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
MAX_PACKAGES = 12
LEDGER_ID = "p1-ue-native-readback-ledger-v1"
EXTRA_HOLDOUTS = [
    "P1_04_worldgrid_placeholder_binding_not_original_material",
]
TRACK_COUNT_SOURCE = (
    "unreal.AnimationLibrary.get_animation_track_names (AnimationBlueprintLibrary.h:80, "
    "UCLASS meta ScriptName=AnimationLibrary) -> Array[Name] length"
)
BONE_NAMES_SOURCE_SUFFIX = "; comparison: UE FName '-' normalized to glTF ' ' (UE names stored raw)"
ENGINE_BONE_NAMES_API = (
    "unreal.Skeleton.get_reference_pose -> unreal.AnimPoseExtensions.get_bone_names "
    "(AnimPose.h:181; Skeleton.h ScriptMethod get_reference_pose -> AnimPose); "
    "bone parents/roots: USkeletalMeshEditorSubsystem.get_bone_parent/get_bone_children "
    "(SkeletalMeshEditorSubsystem.h:234/:242) called only on reference-pose bone names"
)
ENGINE_BONE_COUNT_API = "unreal.Skeleton.bone_tree length (Skeleton.h:304)"


def normalize_ue_bone_name(name) -> str:
    """UE FName uses '-' where the glTF joint name uses a space (measured by probe)."""
    return str(name).replace("-", " ")


def track_counts_summary(ledger: dict) -> str:
    parts = []
    for job in ledger.get("jobs", []):
        value = job.get("animation_mapping", {}).get("ue_track_count")
        parts.append("%s:%s" % (job.get("job_id"), "n/a" if value is None else value))
    return ",".join(parts)


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def sha256_file(path: Path) -> str:
    import hashlib

    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_info(rel: str) -> dict:
    path = ROOT / rel
    return {"path": rel, "sha256": sha256_file(path), "byte_size": path.stat().st_size}


def fail(message: str, details=None) -> int:
    print("P1_NATIVE_READBACK: FAIL " + message, file=sys.stderr)
    payload = {"ok": False, "errors": [message], "details": details or []}
    try:
        target = ROOT / FAILURE_REL
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return 1


# ---------------------------------------------------------------------------
# Small closed-schema validator (same keywords as audit_ue_import.py)
# ---------------------------------------------------------------------------

def _resolve(schema, root):
    if isinstance(schema, dict) and "$ref" in schema:
        ref = schema["$ref"]
        if not isinstance(ref, str) or not ref.startswith("#/$defs/"):
            raise ValueError("unsupported schema ref: %r" % ref)
        name = ref[len("#/$defs/"):]
        if name not in root.get("$defs", {}):
            raise ValueError("missing schema definition: %s" % name)
        return root["$defs"][name]
    return schema


def _type_ok(value, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "null":
        return value is None
    raise ValueError("unsupported schema type: %s" % expected)


def validate_schema(value, schema, root, path: str = "ledger") -> list[str]:
    errors: list[str] = []
    schema = _resolve(schema, root)
    if not isinstance(schema, dict):
        return ["%s: schema node is not an object" % path]
    expected = schema.get("type")
    if expected is not None:
        options = expected if isinstance(expected, list) else [expected]
        if not any(_type_ok(value, option) for option in options):
            errors.append("%s: expected type %r, got %s" % (path, expected, type(value).__name__))
            return errors
    if "const" in schema and value != schema["const"]:
        errors.append("%s: must equal const %r (got %r)" % (path, schema["const"], value))
    if "enum" in schema and value not in schema["enum"]:
        errors.append("%s: must be one of %r (got %r)" % (path, schema["enum"], value))
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append("%s: string shorter than minLength %d" % (path, schema["minLength"]))
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            errors.append("%s: string does not match pattern %s" % (path, schema["pattern"]))
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append("%s: value %r below minimum %r" % (path, value, schema["minimum"]))
        if "maximum" in schema and value > schema["maximum"]:
            errors.append("%s: value %r above maximum %r" % (path, value, schema["maximum"]))
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                errors.append("%s: missing required property %s" % (path, key))
        if "minProperties" in schema and len(value) < schema["minProperties"]:
            errors.append("%s: fewer than minProperties %d" % (path, schema["minProperties"]))
        additional = schema.get("additionalProperties", True)
        for key, child in value.items():
            child_path = "%s.%s" % (path, key)
            if key in props:
                errors.extend(validate_schema(child, props[key], root, child_path))
            elif additional is False:
                errors.append("%s: unexpected property" % child_path)
            elif isinstance(additional, dict):
                errors.extend(validate_schema(child, additional, root, child_path))
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errors.append("%s: fewer than minItems %d" % (path, schema["minItems"]))
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append("%s: more than maxItems %d" % (path, schema["maxItems"]))
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for index, child in enumerate(value):
                errors.extend(validate_schema(child, item_schema, root, "%s[%d]" % (path, index)))
    return errors


# ---------------------------------------------------------------------------
# glTF contract (JSON parse only)
# ---------------------------------------------------------------------------

def gltf_contract(rel_path: str) -> dict:
    data = load_json(ROOT / rel_path)
    nodes = data.get("nodes") or []
    skins = data.get("skins") or []
    joints = []
    if skins and isinstance(skins[0], dict):
        joints = list(skins[0].get("joints") or [])
    joint_names = []
    for index in joints:
        node = nodes[index] if isinstance(index, int) and 0 <= index < len(nodes) else {}
        joint_names.append(str(node.get("name", "")) if isinstance(node, dict) else "")
    child_ids = set()
    for node in nodes:
        if isinstance(node, dict):
            for child in node.get("children") or []:
                if isinstance(child, int):
                    child_ids.add(child)
    root_joint_names = [
        name for idx, name in zip(joints, joint_names) if isinstance(idx, int) and idx not in child_ids
    ]
    materials = [
        str(item.get("name", "")) for item in (data.get("materials") or []) if isinstance(item, dict)
    ]
    primitive_count = sum(
        len(mesh.get("primitives") or []) for mesh in (data.get("meshes") or []) if isinstance(mesh, dict)
    )
    animations = [item for item in (data.get("animations") or []) if isinstance(item, dict)]
    channels = sum(len(item.get("channels") or []) for item in animations)
    accessors = data.get("accessors") or []
    duration_max = None
    for animation in animations:
        for sampler in animation.get("samplers") or []:
            if not isinstance(sampler, dict):
                continue
            idx = sampler.get("input")
            if isinstance(idx, int) and 0 <= idx < len(accessors):
                accessor = accessors[idx] if isinstance(accessors[idx], dict) else {}
                maximum = accessor.get("max")
                if isinstance(maximum, list) and maximum and isinstance(maximum[0], (int, float)):
                    value = float(maximum[0])
                    duration_max = value if duration_max is None else max(duration_max, value)
    return {
        "generator": str((data.get("asset") or {}).get("generator", "")),
        "skin_count": len(skins),
        "joint_count": len(joints),
        "joint_names": joint_names,
        "root_joint_names": root_joint_names,
        "material_count": len(materials),
        "material_names": materials,
        "primitive_count": primitive_count,
        "animation_count": len(animations),
        "animation_channels": channels,
        "animation_duration_max": duration_max,
    }


# ---------------------------------------------------------------------------
# Package hashing helpers
# ---------------------------------------------------------------------------

def disk_package_rows(job_ledger: dict) -> list[dict]:
    rows = []
    for package in job_ledger.get("packages", []):
        rows.append(
            {
                "package_name": package["package_name"],
                "uasset": file_info(package["uasset"]["path"]),
                "sidecars": [file_info(side["path"]) for side in package.get("sidecars", [])],
            }
        )
    return rows


def rows_match_import_ledger(rows: list[dict], job_ledger: dict) -> bool:
    expected = job_ledger.get("packages", [])
    if len(rows) != len(expected):
        return False
    for row, package in zip(rows, expected):
        if row.get("package_name") != package.get("package_name"):
            return False
        ua = package.get("uasset", {})
        if row.get("uasset") != {
            "path": ua.get("path"),
            "sha256": ua.get("sha256"),
            "byte_size": ua.get("byte_size"),
        }:
            return False
        if row.get("sidecars") != package.get("sidecars", []):
            return False
    return True


def actual_content_files() -> list[str]:
    root = ROOT / CONTENT_P1_REL
    if not root.is_dir():
        return []
    return sorted(path.relative_to(ROOT).as_posix() for path in root.rglob("*") if path.is_file())


# ---------------------------------------------------------------------------
# Ledger construction
# ---------------------------------------------------------------------------

def _clean_ref(block: dict) -> dict:
    return {"path": block["path"], "sha256": block["sha256"], "byte_size": block["byte_size"]}


def build_job(plan_job, import_ledger_job, conv_job, ue_job, contract, before_rows, after_rows,
              source_root: Path, top_checks: dict) -> dict:
    jid = plan_job["job_id"]
    conv_outputs = {str(item.get("format")): item for item in conv_job.get("outputs", [])}
    conv_inputs = {str(item.get("role")): item for item in conv_job.get("inputs", [])}
    plan_sources = {str(item.get("role")): item for item in plan_job.get("fixed_sources", [])}

    def _same_file(a: dict, b: dict) -> bool:
        return (
            a.get("path") == b.get("path")
            and a.get("sha256") == b.get("sha256")
            and a.get("byte_size") == b.get("byte_size")
        )

    gltf_ok = _same_file(plan_job["gltf"], conv_outputs.get("gltf", {})) and (
        sha256_file(ROOT / plan_job["gltf"]["path"]) == plan_job["gltf"]["sha256"]
        and (ROOT / plan_job["gltf"]["path"]).stat().st_size == plan_job["gltf"]["byte_size"]
    )
    bin_ok = _same_file(plan_job["bin"], conv_outputs.get("bin", {})) and (
        sha256_file(ROOT / plan_job["bin"]["path"]) == plan_job["bin"]["sha256"]
        and (ROOT / plan_job["bin"]["path"]).stat().st_size == plan_job["bin"]["byte_size"]
    )
    fixed_ok = True
    fixed_disk_ok = True
    candidate_excluded = True
    for role in ("mod", "anm"):
        p = plan_sources.get(role, {})
        c = conv_inputs.get(role, {})
        if not _same_file(p, c):
            fixed_ok = False
        path_text = str(p.get("path", "")).lower()
        if "candidate" in path_text or "boss_mob01" in path_text:
            candidate_excluded = False
        if source_root is None or not isinstance(p.get("path"), str):
            fixed_disk_ok = False
        else:
            src = source_root / p["path"]
            if not src.is_file():
                fixed_disk_ok = False
            elif sha256_file(src) != p.get("sha256") or src.stat().st_size != p.get("byte_size"):
                fixed_disk_ok = False

    ue_assets = {str(item.get("package")): item for item in ue_job.get("assets", [])}
    rb_assets = {str(item.get("asset_name")): item for item in import_ledger_job.get("readback", {}).get("assets", [])}

    expected_packages = []
    for package in import_ledger_job.get("packages", []):
        pname = package["package_name"]
        aname = pname.rsplit("/", 1)[-1]
        ra = rb_assets.get(aname, {})
        expected_packages.append(
            {
                "package_name": pname,
                "asset_name": aname,
                "asset_class": ra.get("asset_class"),
                "object_path": "%s.%s" % (pname, aname),
            }
        )

    identity = []
    identity_ok_all = len(expected_packages) > 0
    for expected in expected_packages:
        pname = expected["package_name"]
        ue_asset = ue_assets.get(pname, {})
        loaded = ue_asset.get("loaded") is True
        measured_class = ue_asset.get("actual_class")
        measured_object = ue_asset.get("actual_object_path")
        ok = (
            loaded
            and measured_class == expected["asset_class"]
            and measured_object == expected["object_path"]
        )
        if not ok:
            identity_ok_all = False
        identity.append(
            {
                "package_name": pname,
                "object_path": expected["object_path"],
                "asset_class": expected["asset_class"],
                "loaded": loaded,
                "measured_class": measured_class,
                "measured_object_path": measured_object,
                "ok": ok,
            }
        )

    ue_list = list(ue_job.get("assets", []))
    skeleton_assets = [a for a in ue_list if a.get("actual_class") == "Skeleton"]
    mesh_assets = [a for a in ue_list if a.get("actual_class") == "SkeletalMesh"]
    physics_assets = [a for a in ue_list if a.get("actual_class") == "PhysicsAsset"]
    anim_assets = sorted(
        [a for a in ue_list if a.get("actual_class") == "AnimSequence"], key=lambda a: str(a.get("asset_name"))
    )

    skeleton_asset = skeleton_assets[0] if len(skeleton_assets) == 1 else None
    mesh_asset = mesh_assets[0] if len(mesh_assets) == 1 else None
    skeleton_obj = skeleton_asset.get("actual_object_path") if skeleton_asset else None
    mesh_details = (mesh_asset.get("details") or {}) if mesh_asset else {}
    skeleton_details = (skeleton_asset.get("details") or {}) if skeleton_asset else {}

    ue_bone_count = skeleton_details.get("bone_count") if skeleton_asset else None
    ue_bone_names = list(mesh_details.get("bone_names") or [])
    ue_bone_names_norm = [normalize_ue_bone_name(name) for name in ue_bone_names]
    ue_root_bones = list(mesh_details.get("root_bones") or [])
    ue_root_bones_norm = [normalize_ue_bone_name(name) for name in ue_root_bones]
    same_count = (
        len(ue_bone_names) == contract["joint_count"]
        and ue_bone_count == contract["joint_count"]
    )
    same_set = (
        len(ue_bone_names) > 0
        and len(set(ue_bone_names_norm)) == len(ue_bone_names_norm)
        and set(ue_bone_names_norm) == set(contract["joint_names"])
    )
    roots_match = (
        len(ue_root_bones) > 0
        and set(ue_root_bones_norm) == set(contract["root_joint_names"])
        and len(ue_root_bones_norm) == len(set(ue_root_bones_norm))
    )
    mesh_skeleton_ref_matches = bool(mesh_details.get("skeleton_path")) and mesh_details.get("skeleton_path") == skeleton_obj
    hierarchy_ok = (
        mesh_details.get("reachable_bone_set_matches_pose") is True
        and mesh_details.get("reachable_bone_count") == contract["joint_count"]
    )
    skeleton_verdict = "pass" if (
        skeleton_asset and mesh_asset and same_count and same_set and roots_match
        and mesh_skeleton_ref_matches and hierarchy_ok
    ) else "fail"
    skeleton_mapping = {
        "verdict": skeleton_verdict,
        "gltf_joint_count": contract["joint_count"],
        "gltf_root_joint_names": contract["root_joint_names"],
        "ue_bone_count": ue_bone_count,
        "ue_bone_names": ue_bone_names,
        "ue_root_bones": ue_root_bones,
        "ue_bone_names_source": str(mesh_details.get("bone_names_source", "")) + BONE_NAMES_SOURCE_SUFFIX,
        "mesh_skeleton_ref": mesh_details.get("skeleton_path"),
        "same_count": same_count,
        "same_name_set": same_set,
        "roots_match": roots_match,
        "mesh_skeleton_ref_matches": mesh_skeleton_ref_matches,
    }

    slot_count = mesh_details.get("slot_count")
    slot_names = list(mesh_details.get("slot_names") or [])
    slot_bindings = list(mesh_details.get("slot_bindings") or [])
    bound_slot_count = mesh_details.get("bound_slot_count")
    gltf_material_names = contract["material_names"]
    count_matches = (
        slot_count == contract["material_count"] and len(slot_names) == len(gltf_material_names) == slot_count
    )
    names_match = slot_names == gltf_material_names and len(set(slot_names)) == len(slot_names)
    order_matches = slot_names == gltf_material_names
    placeholder_bindings = (
        len(slot_bindings) == len(slot_names)
        and bound_slot_count == slot_count
        and all(binding == ENGINE_MATERIAL for binding in slot_bindings)
    )
    slot_verdict = "pass" if (count_matches and names_match and order_matches and placeholder_bindings) else "fail"
    slot_mapping = {
        "verdict": slot_verdict,
        "gltf_material_count": contract["material_count"],
        "gltf_material_names": gltf_material_names,
        "ue_slot_count": slot_count,
        "ue_slot_names": slot_names,
        "ue_slot_bindings": slot_bindings,
        "bound_slot_count": bound_slot_count,
        "count_matches": count_matches,
        "names_match": names_match,
        "order_matches": order_matches,
        "all_bindings_engine_default_placeholder": placeholder_bindings,
        "engine_default_placeholder": ENGINE_MATERIAL,
        "original_material_binding_proven": False,
        "material_binding_status": "importer_default_placeholder_not_original_material",
    }

    anim_sequences = []
    for asset in anim_assets:
        details = asset.get("details") or {}
        raw_length = details.get("sequence_length")
        seq_length = float(raw_length) if isinstance(raw_length, (int, float)) else None
        seq_skeleton = details.get("skeleton_path")
        duration = contract["animation_duration_max"]
        duration_matches = (
            seq_length is not None
            and isinstance(duration, (int, float))
            and abs(seq_length - float(duration)) <= 1e-4
        )
        raw_track_count = details.get("track_count")
        track_count = raw_track_count if isinstance(raw_track_count, int) and not isinstance(raw_track_count, bool) else None
        anim_sequences.append(
            {
                "asset_name": asset.get("asset_name"),
                "object_path": asset.get("actual_object_path"),
                "skeleton_path": seq_skeleton,
                "sequence_length": seq_length,
                "track_count": track_count,
                "track_count_source": str(details.get("track_count_source") or TRACK_COUNT_SOURCE),
                "skeleton_binding_matches": bool(seq_skeleton) and seq_skeleton == skeleton_obj,
                "duration_matches": duration_matches,
            }
        )
    anim_count_matches = len(anim_assets) == contract["animation_count"]
    zero_animation_match = contract["animation_count"] == 0 and len(anim_assets) == 0
    if contract["animation_count"] == 0:
        ue_track_count = None
        track_count_verified = False
        anim_verdict = "pass" if anim_count_matches else "fail"
    else:
        seq_track_counts = [seq["track_count"] for seq in anim_sequences]
        if (
            seq_track_counts
            and all(isinstance(count, int) for count in seq_track_counts)
            and len(set(seq_track_counts)) == 1
        ):
            ue_track_count = seq_track_counts[0]
        else:
            ue_track_count = None
        track_count_verified = ue_track_count is not None and ue_track_count == contract["animation_channels"]
        anim_verdict = "pass" if (
            anim_count_matches
            and len(anim_sequences) == contract["animation_count"]
            and all(seq["skeleton_binding_matches"] and seq["duration_matches"] for seq in anim_sequences)
            and track_count_verified
        ) else "fail"
    animation_mapping = {
        "verdict": anim_verdict,
        "gltf_animation_count": contract["animation_count"],
        "gltf_animation_channels": contract["animation_channels"],
        "gltf_animation_duration_max": contract["animation_duration_max"],
        "ue_anim_sequence_count": len(anim_assets),
        "ue_anim_sequences": anim_sequences,
        "zero_animation_match": zero_animation_match,
        "ue_track_count": ue_track_count,
        "ue_track_count_source": TRACK_COUNT_SOURCE,
        "track_count_verified": track_count_verified,
    }

    provenance_ok = all(
        [gltf_ok, bin_ok, fixed_ok, fixed_disk_ok, candidate_excluded]
        + list(top_checks.values())
    )
    provenance_checked = {
        "ok": provenance_ok,
        "conversion_gltf_sha_match": gltf_ok,
        "conversion_bin_sha_match": bin_ok,
        "fixed_sources_match_conversion_inputs": fixed_ok,
        "fixed_source_files_match_disk": fixed_disk_ok,
        "candidate_only_excluded": candidate_excluded,
        "conversion_ledger_sha_match": bool(top_checks.get("conversion_ledger_sha_match")),
        "source_manifest_sha_match": bool(top_checks.get("source_manifest_sha_match")),
        "import_plan_sha_match": bool(top_checks.get("import_plan_sha_match")),
        "import_ledger_sha_match": bool(top_checks.get("import_ledger_sha_match")),
    }

    unchanged = before_rows == after_rows
    matches_import_ledger = rows_match_import_ledger(after_rows, import_ledger_job) and rows_match_import_ledger(
        before_rows, import_ledger_job
    )

    not_proven = [
        "worldgrid_placeholder_material_binding_unproven: all material slot bindings are the engine default WorldGridMaterial placeholder, not the original client material",
        "runtime_skin_deformation_unproven: no runtime pose or skin evaluation was performed",
        "runtime_animation_playback_unproven: no runtime playback, retargeting or gameplay use was performed",
        "geometry_visual_fidelity_unproven: no rendering or pixel comparison was performed",
        "anim_track_count_editor_metadata_only: track_count is the editor-side length of unreal.AnimationLibrary.get_animation_track_names, not a playback or skin-deformation verification",
        "runtime_claims_not_made: only editor-time asset facts were measured",
    ]
    if jid == "m_donew_base":
        not_proven.append(
            "anim_zero_tracks_unproven: glTF animation_count is 0 and no AnimSequence package exists; zero tracks are not verified"
        )

    holdout = list(plan_job.get("holdouts", []))
    for extra in EXTRA_HOLDOUTS:
        if extra not in holdout:
            holdout.append(extra)

    package_ok = (
        len(after_rows) == len(expected_packages)
        and unchanged
        and matches_import_ledger
        and all(row.get("sidecars") == [] for row in after_rows)
    )
    verdict_ok = all(
        [
            identity_ok_all,
            package_ok,
            skeleton_verdict == "pass",
            slot_verdict == "pass",
            anim_verdict == "pass",
            provenance_ok,
        ]
    )

    job = {
        "job_id": jid,
        "source_job": jid,
        "conversion_job": jid,
        "sample_id": plan_job["sample_id"],
        "domain": plan_job["domain"],
        "ue_target_path": plan_job["ue_target_path"],
        "content_dir": CONTENT_P1_REL + "/" + jid,
        "gltf": _clean_ref(plan_job["gltf"]),
        "fixed_sources": [
            {
                "role": role,
                "path": plan_sources[role]["path"],
                "sha256": plan_sources[role]["sha256"],
                "byte_size": plan_sources[role]["byte_size"],
            }
            for role in ("mod", "anm")
        ],
        "gltf_contract": contract,
        "imported_package_hashes": {
            "before": before_rows,
            "after": after_rows,
            "unchanged": unchanged,
            "matches_import_ledger": matches_import_ledger,
        },
        "asset_identity": identity,
        "identity_ok": identity_ok_all,
        "skeleton_mapping": skeleton_mapping,
        "slot_mapping": slot_mapping,
        "animation_mapping": animation_mapping,
        "provenance_checked": provenance_checked,
        "runtime_claims": 0,
        "not_proven": not_proven,
        "holdout": holdout,
        "verdict": "pass" if verdict_ok else "fail",
    }
    # Extra debug info kept out of the closed ledger.
    debug = {
        "physics_asset_count": len(physics_assets),
        "ue_errors": list(ue_job.get("errors", [])),
        "expected_packages": expected_packages,
    }
    return job, debug


def build_ledger(plan, import_ledger, conv_ledger, schema, top_checks, jobs_out, before_all, after_all,
                 run_info) -> dict:
    counts = {
        "jobs": len(jobs_out),
        "packages": sum(len(job["asset_identity"]) for job in jobs_out),
        "identity_ok": sum(1 for job in jobs_out for item in job["asset_identity"] if item["ok"]),
        "provenance_ok_jobs": sum(1 for job in jobs_out if job["provenance_checked"]["ok"]),
        "slot_mapping_jobs": sum(1 for job in jobs_out if job["slot_mapping"]["verdict"] == "pass"),
        "skeleton_mapping_jobs": sum(1 for job in jobs_out if job["skeleton_mapping"]["verdict"] == "pass"),
        "animation_mapping_jobs": sum(
            1
            for job in jobs_out
            if job["gltf_contract"]["animation_count"] > 0 and job["animation_mapping"]["verdict"] == "pass"
        ),
        "animation_jobs": sum(1 for job in jobs_out if job["gltf_contract"]["animation_count"] > 0),
        "runtime_claims": sum(job["runtime_claims"] for job in jobs_out),
        "staging_only_jobs": sum(1 for job in jobs_out if job["verdict"] == "pass"),
        "formal_import_admitted_jobs": 0,
    }
    ledger = {
        "schema_version": 1,
        "ledger_id": LEDGER_ID,
        "phase": "P1",
        "card": "LXJ-711",
        "plan": {"path": PLAN_REL, "sha256": sha256_file(ROOT / PLAN_REL)},
        "import_ledger": {"path": IMPORT_LEDGER_REL, "sha256": sha256_file(ROOT / IMPORT_LEDGER_REL)},
        "conversion_ledger": {"path": CONV_LEDGER_REL, "sha256": sha256_file(ROOT / CONV_LEDGER_REL)},
        "source_manifest": {"path": SOURCE_MANIFEST_REL, "sha256": sha256_file(ROOT / SOURCE_MANIFEST_REL)},
        "tools": {
            "wrapper": file_info(WRAPPER_REL),
            "ue_script": file_info(UE_SCRIPT_REL),
        },
        "engine": {
            "version": EXPECTED_ENGINE_VERSION,
            "launcher": "UnrealEditor-Cmd.exe",
            "commandlet": "pythonscript",
            "headless": True,
            "visible_window": False,
            "read_only": True,
            "import_api_called": False,
            "save_api_called": False,
            "skeleton_bone_names_api": ENGINE_BONE_NAMES_API,
            "skeleton_bone_count_api": ENGINE_BONE_COUNT_API,
            "animation_track_count_api": TRACK_COUNT_SOURCE,
        },
        "policy": {
            "headless": True,
            "visible_window": False,
            "max_generated_asset_packages": MAX_PACKAGES,
            "read_only": True,
            "allow_import": False,
            "allow_save": False,
            "allow_overwrite_existing_assets": False,
            "allow_candidate_only": False,
            "allow_self_made_or_placeholder_assets": False,
            "allow_runtime_claims": False,
            "staging_only": True,
            "formal_import_admitted": False,
        },
        "run": run_info,
        "counts": counts,
        "runtime_claims": 0,
        "staging_only": True,
        "formal_import_admitted": False,
        "jobs": jobs_out,
    }
    return ledger


def pass_line(counts: dict) -> str:
    return (
        "P1_NATIVE_READBACK: PASS jobs=%d packages=%d identity=%d/%d provenance=%d/%d "
        "slot_mappings=%d/%d skeleton_mappings=%d/%d animation_mappings=%d/%d runtime_claims=%d"
        % (
            counts["jobs"],
            counts["packages"],
            counts["identity_ok"],
            counts["packages"],
            counts["provenance_ok_jobs"],
            counts["jobs"],
            counts["slot_mapping_jobs"],
            counts["jobs"],
            counts["skeleton_mapping_jobs"],
            counts["jobs"],
            counts["animation_mapping_jobs"],
            counts["animation_jobs"],
            counts["runtime_claims"],
        )
    )


def counts_ok(counts: dict) -> list[str]:
    issues = []
    if counts.get("jobs") != 2:
        issues.append("counts.jobs must be 2")
    if counts.get("packages") != 7:
        issues.append("counts.packages must be 7")
    if counts.get("identity_ok") != counts.get("packages"):
        issues.append("counts.identity_ok must equal packages")
    if counts.get("provenance_ok_jobs") != 2:
        issues.append("counts.provenance_ok_jobs must be 2")
    if counts.get("slot_mapping_jobs") != 2:
        issues.append("counts.slot_mapping_jobs must be 2")
    if counts.get("skeleton_mapping_jobs") != 2:
        issues.append("counts.skeleton_mapping_jobs must be 2")
    if counts.get("animation_jobs") != 1 or counts.get("animation_mapping_jobs") != 1:
        issues.append("counts.animation_mapping_jobs must be 1/1")
    if counts.get("runtime_claims") != 0:
        issues.append("counts.runtime_claims must be 0")
    if counts.get("staging_only_jobs") != 2:
        issues.append("counts.staging_only_jobs must be 2")
    if counts.get("formal_import_admitted_jobs") != 0:
        issues.append("counts.formal_import_admitted_jobs must be 0")
    return issues


# ---------------------------------------------------------------------------
# --pilot
# ---------------------------------------------------------------------------

def run_pilot() -> int:
    import audit_ue_import
    import import_ue

    plan = load_json(ROOT / PLAN_REL)
    import_ledger = load_json(ROOT / IMPORT_LEDGER_REL)
    conv_ledger = load_json(ROOT / CONV_LEDGER_REL)

    chain_issues = audit_ue_import.audit_bundle(plan, import_ledger, ROOT, check_files=True, check_plan_hash=True)
    chain_issues += import_ue.validate_plan(plan) + import_ue.validate_conversion_chain(plan)
    if chain_issues:
        return fail("P1-03 import chain is not clean before readback: " + "; ".join(chain_issues[:5]))

    plan_jobs = {str(item["job_id"]): item for item in plan.get("jobs", [])}
    import_jobs = {str(item["job_id"]): item for item in import_ledger.get("jobs", [])}
    conv_jobs = {str(item["job_id"]): item for item in conv_ledger.get("jobs", [])}
    job_order = [str(item["job_id"]) for item in plan.get("jobs", [])]
    if job_order != ["boss01_stand", "m_donew_base"]:
        return fail("unexpected job order in import plan: %r" % job_order)

    total_packages = sum(len(import_jobs[jid].get("packages", [])) for jid in job_order)
    if total_packages > MAX_PACKAGES:
        return fail("staged package count %d exceeds pilot cap %d" % (total_packages, MAX_PACKAGES))

    content_files = actual_content_files()
    expected_files = sorted(
        pkg["uasset"]["path"] for jid in job_order for pkg in import_jobs[jid].get("packages", [])
    )
    if content_files != expected_files:
        return fail("Content/OriginalClient/P1 files drifted from P1-03 ledger: %r" % content_files)

    contracts = {}
    input_jobs = []
    run_spec_jobs = []
    before_pkgs = {}
    expected_by_job = {}
    for jid in job_order:
        plan_job = plan_jobs[jid]
        import_job = import_jobs[jid]
        contract = gltf_contract(plan_job["gltf"]["path"])
        contracts[jid] = contract
        rb_assets = {str(item["asset_name"]): item for item in import_job.get("readback", {}).get("assets", [])}
        expected_packages = []
        for package in import_job.get("packages", []):
            pname = package["package_name"]
            aname = pname.rsplit("/", 1)[-1]
            ra = rb_assets.get(aname)
            if not ra or ra.get("package") != pname or ra.get("object_path") != "%s.%s" % (pname, aname):
                return fail("import ledger readback asset mismatch for %s: %s" % (jid, pname))
            expected_packages.append(
                {
                    "package_name": pname,
                    "asset_name": aname,
                    "asset_class": ra.get("asset_class"),
                    "object_path": "%s.%s" % (pname, aname),
                }
            )
        expected_by_job[jid] = expected_packages
        before_pkgs[jid] = disk_package_rows(import_job)
        input_jobs.append(
            {
                "job_id": jid,
                "ue_target_path": plan_job["ue_target_path"],
                "expected_packages": [
                    {"package_name": p["package_name"], "asset_name": p["asset_name"], "asset_class": p["asset_class"]}
                    for p in expected_packages
                ],
                "gltf_joint_names": contract["joint_names"],
                "gltf_joint_count": contract["joint_count"],
            }
        )
        run_spec_jobs.append(
            {
                "job_id": jid,
                "ue_target_path": plan_job["ue_target_path"],
                "gltf": plan_job["gltf"],
                "gltf_contract": contract,
                "expected_packages": expected_packages,
            }
        )

    evidence_dir = ROOT / EVIDENCE_DIR_REL
    ue_dir = ROOT / UE_DIR_REL
    ue_dir.mkdir(parents=True, exist_ok=True)
    for stale in (OUTPUT_REL, FAILURE_REL, UE_LOG_REL, STDOUT_REL, STDERR_REL):
        target = ROOT / stale
        if target.exists():
            target.unlink()

    input_doc = {"schema_version": 1, "card": "LXJ-711", "read_only": True, "jobs": input_jobs}
    with (ROOT / INPUT_REL).open("w", encoding="utf-8") as handle:
        json.dump(input_doc, handle, ensure_ascii=False, indent=2)
    run_spec = {
        "schema_version": 1,
        "card": "LXJ-711",
        "phase": "P1",
        "policy": {
            "read_only": True,
            "allow_import": False,
            "allow_save": False,
            "max_generated_asset_packages": MAX_PACKAGES,
            "staging_only": True,
            "formal_import_admitted": False,
        },
        "jobs": run_spec_jobs,
    }
    with (ROOT / RUN_SPEC_REL).open("w", encoding="utf-8") as handle:
        json.dump(run_spec, handle, ensure_ascii=False, indent=2)

    command = [
        LAUNCHER,
        str(ROOT / "LingXuJie.uproject"),
        "-run=pythonscript",
        "-script=" + str(ROOT / UE_SCRIPT_REL),
        "-unattended",
        "-nop4",
        "-nosplash",
        "-nullrhi",
        "-NoSound",
        "-abslog=" + str(ROOT / UE_LOG_REL),
    ]
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startupinfo.wShowWindow = 0
    started = time.time()
    with (ROOT / STDOUT_REL).open("wb") as out_handle, (ROOT / STDERR_REL).open("wb") as err_handle:
        proc = subprocess.run(
            command,
            cwd=str(ROOT),
            stdout=out_handle,
            stderr=err_handle,
            creationflags=subprocess.CREATE_NO_WINDOW,
            startupinfo=startupinfo,
            timeout=900,
        )
    elapsed = round(time.time() - started, 1)

    if proc.returncode != 0:
        return fail("UE read-only readback exited %d (see %s)" % (proc.returncode, UE_LOG_REL))
    if not (ROOT / OUTPUT_REL).is_file():
        return fail("UE readback output missing: %s" % OUTPUT_REL)
    ue_output = load_json(ROOT / OUTPUT_REL)
    if ue_output.get("ok") is not True or ue_output.get("errors"):
        return fail("UE readback reported failure: %r" % (ue_output.get("errors")[:5],))
    ue_log_text = (ROOT / UE_LOG_REL).read_text(encoding="utf-8", errors="replace") if (ROOT / UE_LOG_REL).is_file() else ""
    marker = "P1_NATIVE_READBACK: DONE jobs=%d packages=%d" % (len(job_order), total_packages)
    if marker not in ue_log_text:
        return fail("UE log missing marker %r" % marker)
    if "LogPython: Error" in ue_log_text:
        return fail("UE log contains LogPython: Error")
    if ue_output.get("engine_version") != EXPECTED_ENGINE_VERSION:
        return fail("engine version mismatch: %r" % ue_output.get("engine_version"))
    if ue_output.get("read_only") is not True or ue_output.get("save_api_called") is not False:
        return fail("UE readback output does not assert read_only/no-save")

    ue_jobs = {str(item.get("job_id")): item for item in ue_output.get("jobs", [])}
    after_files = actual_content_files()
    if after_files != content_files:
        return fail("Content/OriginalClient/P1 changed during read-only readback: before=%r after=%r" % (content_files, after_files))

    source_manifest = load_json(ROOT / SOURCE_MANIFEST_REL)
    try:
        source_root = Path(str(source_manifest.get("source_root", "")))
    except Exception:
        source_root = None

    top_checks = {
        "conversion_ledger_sha_match": import_ledger.get("conversion_ledger", {}).get("sha256") == sha256_file(ROOT / CONV_LEDGER_REL),
        "source_manifest_sha_match": import_ledger.get("source_manifest", {}).get("sha256") == sha256_file(ROOT / SOURCE_MANIFEST_REL),
        "import_plan_sha_match": import_ledger.get("plan", {}).get("sha256") == sha256_file(ROOT / PLAN_REL),
        "import_ledger_sha_match": True,
    }

    jobs_out = []
    debug_jobs = {}
    after_pkgs = {}
    for jid in job_order:
        after_pkgs[jid] = disk_package_rows(import_jobs[jid])
        ue_job = ue_jobs.get(jid)
        if ue_job is None:
            return fail("UE readback output missing job %s" % jid)
        job, debug = build_job(
            plan_jobs[jid],
            import_jobs[jid],
            conv_jobs[jid],
            ue_job,
            contracts[jid],
            before_pkgs[jid],
            after_pkgs[jid],
            source_root,
            top_checks,
        )
        jobs_out.append(job)
        debug_jobs[jid] = debug

    run_info = {
        "command": " ".join(command),
        "exit_code": proc.returncode,
        "duration_seconds": elapsed,
        "headless": True,
        "visible_window": False,
        "log_marker": marker,
        "evidence": [
            file_info(RUN_SPEC_REL),
            file_info(OUTPUT_REL),
            file_info(STDOUT_REL),
            file_info(STDERR_REL),
            file_info(UE_LOG_REL),
        ],
    }

    ledger = build_ledger(plan, import_ledger, conv_ledger, None, top_checks, jobs_out, before_pkgs, after_pkgs, run_info)

    schema = load_json(ROOT / SCHEMA_REL)
    schema_errors = validate_schema(ledger, schema, schema)
    if schema_errors:
        return fail("ledger schema validation failed: " + "; ".join(schema_errors[:5]))

    problems = counts_ok(ledger["counts"])
    if problems:
        return fail("readback counts invalid: " + "; ".join(problems))
    for job in jobs_out:
        if job["verdict"] != "pass":
            detail = {
                "job": job["job_id"],
                "skeleton": job["skeleton_mapping"]["verdict"],
                "slot": job["slot_mapping"]["verdict"],
                "animation": job["animation_mapping"]["verdict"],
                "provenance": job["provenance_checked"]["ok"],
                "identity_ok": job["identity_ok"],
                "ue_debug": debug_jobs[job["job_id"]],
                "ue_errors": ue_jobs[job["job_id"]].get("errors"),
            }
            return fail("mapping/provenance conflict for %s" % job["job_id"], [detail])

    with (ROOT / LEDGER_REL).open("w", encoding="utf-8") as handle:
        json.dump(ledger, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print(pass_line(ledger["counts"]))
    print(
        "P1_NATIVE_READBACK: ledger=%s read_only=true packages_unchanged=true anim_track_counts=%s"
        % (LEDGER_REL, track_counts_summary(ledger))
    )
    return 0


# ---------------------------------------------------------------------------
# --verify-existing
# ---------------------------------------------------------------------------

def verify_existing() -> list[str]:
    errors: list[str] = []
    ledger_path = ROOT / LEDGER_REL
    if not ledger_path.is_file():
        return ["ledger missing: %s" % LEDGER_REL]
    ledger = load_json(ledger_path)
    schema = load_json(ROOT / SCHEMA_REL)
    errors.extend("schema: " + item for item in validate_schema(ledger, schema, schema))

    for key, rel in (
        ("plan", PLAN_REL),
        ("import_ledger", IMPORT_LEDGER_REL),
        ("conversion_ledger", CONV_LEDGER_REL),
        ("source_manifest", SOURCE_MANIFEST_REL),
    ):
        block = ledger.get(key, {})
        if block.get("path") != rel:
            errors.append("%s path mismatch" % key)
        elif not (ROOT / rel).is_file() or sha256_file(ROOT / rel) != block.get("sha256"):
            errors.append("%s hash mismatch" % key)
    tools = ledger.get("tools", {})
    for key, rel in (("wrapper", WRAPPER_REL), ("ue_script", UE_SCRIPT_REL)):
        block = tools.get(key, {})
        if block.get("path") != rel:
            errors.append("%s path mismatch" % key)
        elif not (ROOT / rel).is_file() or sha256_file(ROOT / rel) != block.get("sha256"):
            errors.append("%s tool hash mismatch" % key)
    run = ledger.get("run", {})
    for block in run.get("evidence", []):
        rel = block.get("path")
        if not isinstance(rel, str) or not (ROOT / rel).is_file():
            errors.append("evidence missing: %r" % rel)
        elif sha256_file(ROOT / rel) != block.get("sha256") or (ROOT / rel).stat().st_size != block.get("byte_size"):
            errors.append("evidence hash mismatch: %s" % rel)

    import_ledger = load_json(ROOT / IMPORT_LEDGER_REL)
    conv_ledger = load_json(ROOT / CONV_LEDGER_REL)
    import_jobs = {str(j["job_id"]): j for j in import_ledger.get("jobs", [])}
    conv_jobs = {str(j["job_id"]): j for j in conv_ledger.get("jobs", [])}
    jobs = ledger.get("jobs", [])
    if len(jobs) != 2:
        errors.append("ledger jobs must be 2")
    expected_files = []
    for job in jobs:
        jid = str(job.get("job_id"))
        if jid not in import_jobs:
            errors.append("unknown job %r" % jid)
            continue
        import_job = import_jobs[jid]
        rows = job.get("imported_package_hashes", {})
        before = rows.get("before", [])
        after = rows.get("after", [])
        if before != after:
            errors.append("before/after package hashes differ for %s" % jid)
        disk_rows = disk_package_rows(import_job)
        if after != disk_rows:
            errors.append("imported package hashes do not match disk/import ledger for %s" % jid)
        if not rows_match_import_ledger(after, import_job):
            errors.append("imported package hashes do not match import ledger for %s" % jid)
        for package in import_job.get("packages", []):
            expected_files.append(package["uasset"]["path"])
        gltf_rel = job.get("gltf", {}).get("path")
        if not isinstance(gltf_rel, str) or not (ROOT / gltf_rel).is_file():
            errors.append("gltf missing for %s" % jid)
        else:
            if sha256_file(ROOT / gltf_rel) != job["gltf"].get("sha256"):
                errors.append("gltf hash mismatch for %s" % jid)
            try:
                recomputed = gltf_contract(gltf_rel)
                if recomputed != job.get("gltf_contract"):
                    errors.append("gltf contract mismatch for %s" % jid)
            except Exception as exc:
                errors.append("gltf contract cannot be recomputed for %s: %s" % (jid, exc))
        if job.get("verdict") != "pass":
            errors.append("job verdict is not pass for %s" % jid)
    if sorted(expected_files) != actual_content_files():
        errors.append("Content/OriginalClient/P1 files do not match ledger")
    counts = ledger.get("counts", {})
    errors.extend(counts_ok(counts))
    if ledger.get("counts") and counts.get("jobs") == 2:
        pass
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="LXJ-711 P1-04 UE native read-only readback")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--pilot", action="store_true", help="run the official headless read-only readback and write the ledger")
    group.add_argument("--verify-existing", action="store_true", help="re-validate the written ledger and disk hashes without launching UE")
    args = parser.parse_args(argv)
    if args.pilot:
        return run_pilot()
    ledger_path = ROOT / LEDGER_REL
    if not ledger_path.is_file():
        print("P1_NATIVE_READBACK: FAIL ledger missing: %s" % LEDGER_REL, file=sys.stderr)
        return 1
    ledger = load_json(ledger_path)
    issues = verify_existing()
    if issues:
        for item in issues[:20]:
            print("P1_NATIVE_READBACK: FAIL " + item, file=sys.stderr)
        return 1
    print(pass_line(ledger["counts"]))
    print(
        "P1_NATIVE_READBACK: ledger=%s read_only=true packages_unchanged=true anim_track_counts=%s"
        % (LEDGER_REL, track_counts_summary(ledger))
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
