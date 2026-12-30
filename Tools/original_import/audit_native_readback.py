"""Audit LXJ-711 P1-04 UE native read-only readback evidence.

Independent, read-only checks for the closed ledger schema, real file/ledger
hashes, headless read-only provenance, raw UE readback recomputation,
skeleton/slot/animation mapping consistency, and 12 negative cases that must
be rejected by the audit rules.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN_REL = "Assets/OriginalClient/manifests/ue-import-plan.json"
IMPORT_LEDGER_REL = "Assets/OriginalClient/manifests/ue-import-ledger.json"
LEDGER_REL = "Assets/OriginalClient/manifests/ue-native-readback.json"
SCHEMA_REL = "Assets/OriginalClient/manifests/ue-native-readback.schema.json"
CONV_LEDGER_REL = "Assets/OriginalClient/manifests/conversion-ledger.json"
SOURCE_MANIFEST_REL = "Assets/OriginalClient/manifests/source-manifest.json"
WRAPPER_REL = "Tools/original_import/readback_native.py"
UE_SCRIPT_REL = "Tools/original_import/ue_native_readback.py"
OUTPUT_REL = "Saved/OriginalClient/p1-04/ue/readback-output.json"
LOG_REL = "Saved/OriginalClient/p1-04/ue/ue_native_readback.log"
CONTENT_P1_REL = "Content/OriginalClient/P1"

EXPECTED_ENGINE_VERSION = "5.8.4-58902052+++UE5+Release-5.8"
ENGINE_MATERIAL = "/Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial"
TRACK_API_FRAGMENT = "get_animation_track_names"
BONE_NAMES_API_FRAGMENT = "AnimPoseExtensions.get_bone_names"
BONE_PARENT_API_FRAGMENT = "USkeletalMeshEditorSubsystem.get_bone_parent/get_bone_children"
BONE_COUNT_API_FRAGMENT = "Skeleton.bone_tree"
BONE_SOURCE_SUFFIX = "; comparison: UE FName '-' normalized to glTF ' ' (UE names stored raw)"
MATERIAL_BINDING_STATUS = "importer_default_placeholder_not_original_material"
FORBIDDEN_PACKAGE_RE = re.compile(r"(candidate|placeholder|boss_mob01|temp|dummy|self_made)", re.I)
UNPROVEN_PREFIX_RE = re.compile(r"^([a-z0-9_]+)\s*:")

EXPECTED_EVIDENCE = [
    "Saved/OriginalClient/p1-04/run-spec.json",
    "Saved/OriginalClient/p1-04/ue/readback-output.json",
    "Saved/OriginalClient/p1-04/ue/stdout.txt",
    "Saved/OriginalClient/p1-04/ue/stderr.txt",
    "Saved/OriginalClient/p1-04/ue/ue_native_readback.log",
]

EXPECTED_JOBS = {
    "boss01_stand": {
        "sample_id": "boss01",
        "domain": "monster",
        "packages": {
            "boss01_stand": "SkeletalMesh",
            "boss01_stand_Anim": "AnimSequence",
            "boss01_stand_PhysicsAsset": "PhysicsAsset",
            "boss01_stand_Skeleton": "Skeleton",
        },
        "mesh_asset": "boss01_stand",
        "skeleton_asset": "boss01_stand_Skeleton",
        "bones": 66,
        "slots": 41,
        "animation_sequences": 1,
        "animation_channels": 52,
        "animation_duration": 2.0,
        "root_joints": ["Bip01"],
        "required_not_proven": {
            "worldgrid_placeholder_material_binding_unproven",
            "runtime_skin_deformation_unproven",
            "runtime_animation_playback_unproven",
            "geometry_visual_fidelity_unproven",
            "anim_track_count_editor_metadata_only",
            "runtime_claims_not_made",
        },
        "forbidden_not_proven": {"anim_zero_tracks_unproven"},
        "required_holdouts": {
            "P1_03_staging_only_not_formal_import",
            "P1_03_ue_mesh_fidelity_not_pixel_verified",
            "P1_02_material_binding_unproven",
            "P1_02_animation_runtime_unproven",
            "P1_02_skin_weights_unproven",
            "P1_02_candidate_dds_excluded",
            "P1_04_worldgrid_placeholder_binding_not_original_material",
        },
    },
    "m_donew_base": {
        "sample_id": "m_donew",
        "domain": "character",
        "packages": {
            "m_donew": "SkeletalMesh",
            "m_donew_PhysicsAsset": "PhysicsAsset",
            "m_donew_Skeleton": "Skeleton",
        },
        "mesh_asset": "m_donew",
        "skeleton_asset": "m_donew_Skeleton",
        "bones": 2,
        "slots": 4,
        "animation_sequences": 0,
        "animation_channels": 0,
        "animation_duration": None,
        "root_joints": ["Bone01"],
        "required_not_proven": {
            "worldgrid_placeholder_material_binding_unproven",
            "runtime_skin_deformation_unproven",
            "runtime_animation_playback_unproven",
            "geometry_visual_fidelity_unproven",
            "anim_track_count_editor_metadata_only",
            "anim_zero_tracks_unproven",
            "runtime_claims_not_made",
        },
        "forbidden_not_proven": set(),
        "required_holdouts": {
            "P1_03_staging_only_not_formal_import",
            "P1_03_ue_mesh_fidelity_not_pixel_verified",
            "P1_02_material_binding_unproven",
            "P1_02_skin_weights_unproven",
            "P1_02_anim_zero_tracks_unproven",
            "P1_04_worldgrid_placeholder_binding_not_original_material",
        },
    },
}

EXPECTED_COUNTS = {
    "jobs": 2,
    "packages": 7,
    "identity_ok": 7,
    "provenance_ok_jobs": 2,
    "slot_mapping_jobs": 2,
    "skeleton_mapping_jobs": 2,
    "animation_mapping_jobs": 1,
    "animation_jobs": 1,
    "runtime_claims": 0,
    "staging_only_jobs": 2,
    "formal_import_admitted_jobs": 0,
}

REQUIRED_COMMAND_TOKENS = [
    "UnrealEditor-Cmd.exe",
    "LingXuJie.uproject",
    "-run=pythonscript",
    "-script=",
    UE_SCRIPT_REL,
    "-unattended",
    "-nop4",
    "-nosplash",
    "-nullrhi",
    "-NoSound",
]


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def err(errors: list, condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)


def normalize_ue_bone_name(name) -> str:
    return str(name).replace("-", " ")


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


def _type_ok(value, expected) -> bool:
    if isinstance(expected, list):
        return any(_type_ok(value, one) for one in expected)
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
    """Small closed-set validator for the JSON-Schema keywords we author here."""
    errors: list[str] = []
    schema = _resolve(schema, root)
    if not isinstance(schema, dict):
        return ["%s: schema node is not an object" % path]

    if "oneOf" in schema:
        matches = 0
        for branch in schema["oneOf"]:
            if not validate_schema(value, branch, root, path):
                matches += 1
        if matches != 1:
            errors.append("%s: oneOf matched %d branches (expected exactly 1)" % (path, matches))

    expected = schema.get("type")
    if expected is not None and not _type_ok(value, expected):
        errors.append("%s: expected type %s, got %s" % (path, expected, type(value).__name__))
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
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            errors.append("%s: value %r must exceed %r" % (path, value, schema["exclusiveMinimum"]))

    if isinstance(value, dict):
        props = schema.get("properties", {})
        required = schema.get("required", [])
        for key in required:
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


def _file_matches(block: dict, repo: Path, rel_expected: str | None = None):
    issues = []
    if not isinstance(block, dict):
        return ["not an object"]
    rel = block.get("path")
    if not isinstance(rel, str) or (rel_expected is not None and rel != rel_expected):
        issues.append("path mismatch: %r" % rel)
        return issues
    path = repo / rel
    if not path.is_file():
        issues.append("file missing on disk: %s" % rel)
        return issues
    if sha256_file(path) != block.get("sha256"):
        issues.append("hash mismatch: %s" % rel)
    if "byte_size" in block and path.stat().st_size != block.get("byte_size"):
        issues.append("byte_size mismatch: %s" % rel)
    return issues


def _tool_hash(repo: Path, block, expected_rel: str, label: str) -> list[str]:
    issues = []
    if not isinstance(block, dict) or block.get("path") != expected_rel:
        issues.append("%s tool path mismatch: %r" % (label, block.get("path") if isinstance(block, dict) else block))
        return issues
    path = repo / expected_rel
    if not path.is_file():
        issues.append("%s tool file missing: %s" % (label, expected_rel))
        return issues
    if sha256_file(path) != block.get("sha256"):
        issues.append("%s tool hash mismatch: %s" % (label, expected_rel))
    if "byte_size" in block and path.stat().st_size != block.get("byte_size"):
        issues.append("%s tool byte_size mismatch: %s" % (label, expected_rel))
    return issues


def gltf_contract_from_file(path: Path) -> dict:
    """Recompute the glTF-side contract directly from the converted source file."""
    g = load_json(path)
    nodes = g.get("nodes", []) if isinstance(g.get("nodes"), list) else []
    skins = g.get("skins", []) if isinstance(g.get("skins"), list) else []
    joint_indexes = []
    for skin in skins:
        for idx in skin.get("joints", []) or []:
            if isinstance(idx, int) and 0 <= idx < len(nodes) and idx not in joint_indexes:
                joint_indexes.append(idx)
    joint_names = [str(nodes[idx].get("name", "")) for idx in joint_indexes]
    parent = {}
    for idx, node in enumerate(nodes):
        for child in node.get("children", []) or []:
            if isinstance(child, int):
                parent[child] = idx
    joint_set = set(joint_indexes)
    root_joint_names = [
        str(nodes[idx].get("name", ""))
        for idx in joint_indexes
        if parent.get(idx) not in joint_set
    ]
    materials = g.get("materials", []) if isinstance(g.get("materials"), list) else []
    material_names = [str(m.get("name", "")) for m in materials]
    meshes = g.get("meshes", []) if isinstance(g.get("meshes"), list) else []
    primitive_count = sum(len(m.get("primitives", []) or []) for m in meshes)
    animations = g.get("animations", []) if isinstance(g.get("animations"), list) else []
    channels = sum(len(a.get("channels", []) or []) for a in animations)
    accessors = g.get("accessors", []) if isinstance(g.get("accessors"), list) else []
    duration_max = None
    for anim in animations:
        for sampler in anim.get("samplers", []) or []:
            inp = sampler.get("input")
            if isinstance(inp, int) and 0 <= inp < len(accessors):
                mx = accessors[inp].get("max")
                if isinstance(mx, list) and mx and isinstance(mx[0], (int, float)):
                    value = float(mx[0])
                    duration_max = value if duration_max is None else max(duration_max, value)
    return {
        "generator": (g.get("asset") or {}).get("generator", ""),
        "skin_count": len(skins),
        "joint_count": len(joint_indexes),
        "joint_names": joint_names,
        "root_joint_names": root_joint_names,
        "material_count": len(materials),
        "material_names": material_names,
        "primitive_count": primitive_count,
        "animation_count": len(animations),
        "animation_channels": channels,
        "animation_duration_max": duration_max,
    }


def _contract_equal(ledger_contract, recomputed) -> bool:
    if not isinstance(ledger_contract, dict):
        return False
    for key in ("skin_count", "joint_count", "material_count", "primitive_count", "animation_count", "animation_channels"):
        if ledger_contract.get(key) != recomputed.get(key):
            return False
    for key in ("joint_names", "root_joint_names", "material_names"):
        if list(ledger_contract.get(key, [])) != list(recomputed.get(key, [])):
            return False
    if str(ledger_contract.get("generator", "")) != str(recomputed.get("generator", "")):
        return False
    a = ledger_contract.get("animation_duration_max")
    b = recomputed.get("animation_duration_max")
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    return abs(float(a) - float(b)) <= 1e-6


def _raw_job(raw: dict, job_id: str):
    for job in raw.get("jobs", []) if isinstance(raw.get("jobs"), list) else []:
        if isinstance(job, dict) and job.get("job_id") == job_id:
            return job
    return None


def _raw_assets(job: dict) -> dict:
    assets = {}
    for asset in job.get("assets", []) if isinstance(job.get("assets"), list) else []:
        if isinstance(asset, dict) and isinstance(asset.get("asset_name"), str):
            assets[asset["asset_name"]] = asset
    return assets


def _unproven_prefixes(entries) -> set:
    out = set()
    if not isinstance(entries, list):
        return out
    for item in entries:
        if isinstance(item, str):
            m = UNPROVEN_PREFIX_RE.match(item)
            if m:
                out.add(m.group(1))
    return out


def audit_ledger(ledger: dict, repo: Path = ROOT, check_files: bool = True) -> list[str]:
    errors: list[str] = []
    if not isinstance(ledger, dict):
        return ["ledger must be a JSON object"]

    schema_path = repo / SCHEMA_REL
    try:
        schema = load_json(schema_path)
        for item in validate_schema(ledger, schema, schema):
            errors.append("schema: " + item)
    except Exception as exc:
        errors.append("schema cannot be loaded: %s: %s" % (type(exc).__name__, exc))

    err(
        errors,
        ledger.get("schema_version") == 1
        and ledger.get("ledger_id") == "p1-ue-native-readback-ledger-v1"
        and ledger.get("phase") == "P1"
        and ledger.get("card") == "LXJ-711",
        "ledger identity mismatch",
    )

    # --- top-level referenced files -------------------------------------
    top_refs = {
        "plan": PLAN_REL,
        "import_ledger": IMPORT_LEDGER_REL,
        "conversion_ledger": CONV_LEDGER_REL,
        "source_manifest": SOURCE_MANIFEST_REL,
    }
    for key, expected_rel in top_refs.items():
        block = ledger.get(key)
        if not isinstance(block, dict) or block.get("path") != expected_rel:
            errors.append("%s path mismatch" % key)
            continue
        if check_files:
            for issue in _file_matches(block, repo, expected_rel):
                errors.append("%s: %s" % (key, issue))

    tools = ledger.get("tools") if isinstance(ledger.get("tools"), dict) else {}
    for item in _tool_hash(repo, tools.get("wrapper"), WRAPPER_REL, "wrapper"):
        errors.append(item)
    for item in _tool_hash(repo, tools.get("ue_script"), UE_SCRIPT_REL, "ue_script"):
        errors.append(item)

    # --- engine / policy --------------------------------------------------
    eng = ledger.get("engine") if isinstance(ledger.get("engine"), dict) else {}
    pol = ledger.get("policy") if isinstance(ledger.get("policy"), dict) else {}
    run = ledger.get("run") if isinstance(ledger.get("run"), dict) else {}
    err(errors, eng.get("version") == EXPECTED_ENGINE_VERSION, "engine version mismatch")
    err(errors, eng.get("launcher") == "UnrealEditor-Cmd.exe" and eng.get("commandlet") == "pythonscript", "engine launcher/commandlet must be UnrealEditor-Cmd.exe/pythonscript")
    err(errors, eng.get("headless") is True and pol.get("headless") is True and run.get("headless") is True, "headless must be true in engine, policy and run")
    err(errors, eng.get("visible_window") is False and pol.get("visible_window") is False and run.get("visible_window") is False, "visible_window must be false in engine, policy and run")
    err(errors, eng.get("read_only") is True and pol.get("read_only") is True, "read_only must be true in engine and policy")
    err(errors, eng.get("import_api_called") is False and eng.get("save_api_called") is False, "import/save API must not be called during readback")
    err(errors, BONE_NAMES_API_FRAGMENT in str(eng.get("skeleton_bone_names_api", "")), "engine skeleton_bone_names_api must cite AnimPoseExtensions.get_bone_names")
    err(errors, BONE_COUNT_API_FRAGMENT in str(eng.get("skeleton_bone_count_api", "")), "engine skeleton_bone_count_api must cite Skeleton.bone_tree")
    err(errors, TRACK_API_FRAGMENT in str(eng.get("animation_track_count_api", "")), "engine animation_track_count_api must cite get_animation_track_names")

    err(errors, pol.get("max_generated_asset_packages") == 12, "max_generated_asset_packages must be 12")
    err(errors, pol.get("allow_import") is False and pol.get("allow_save") is False and pol.get("allow_overwrite_existing_assets") is False, "policy must forbid import, save and overwrite")
    err(errors, pol.get("allow_candidate_only") is False and pol.get("allow_self_made_or_placeholder_assets") is False and pol.get("allow_runtime_claims") is False, "policy must forbid candidate, self-made/placeholder assets and runtime claims")
    err(errors, pol.get("staging_only") is True and pol.get("formal_import_admitted") is False, "policy staging_only must be true and formal_import_admitted false")

    ledger_runtime = ledger.get("runtime_claims")
    err(errors, ledger_runtime == 0, "runtime_claims must be 0")
    err(errors, ledger.get("staging_only") is True, "staging_only must be true")
    err(errors, ledger.get("formal_import_admitted") is False, "formal_import_admitted must be false")

    # --- run / evidence ----------------------------------------------------
    command = str(run.get("command", "")).replace("\\", "/")
    missing = [tok for tok in REQUIRED_COMMAND_TOKENS if tok not in command]
    err(errors, not missing, "headless run command missing required tokens: %s" % ", ".join(missing))
    err(errors, "UnrealEditor.exe" not in command, "headless run command must not launch UnrealEditor.exe")
    err(errors, "import_ue.py" not in command and "ue_pilot_import.py" not in command, "readback command must not call the import wrapper")
    err(errors, run.get("exit_code") == 0, "run exit_code must be 0")
    err(errors, isinstance(run.get("duration_seconds"), (int, float)) and not isinstance(run.get("duration_seconds"), bool) and run.get("duration_seconds") >= 0, "run duration_seconds must be a non-negative number")
    err(errors, "P1_NATIVE_READBACK: DONE jobs=2 packages=7" in str(run.get("log_marker", "")), "run log_marker must record P1_NATIVE_READBACK: DONE jobs=2 packages=7")
    evidence = run.get("evidence") if isinstance(run.get("evidence"), list) else []
    err(errors, [item.get("path") for item in evidence if isinstance(item, dict)] == EXPECTED_EVIDENCE, "run evidence paths mismatch")
    if check_files:
        for item in evidence:
            for issue in _file_matches(item, repo):
                errors.append("run evidence: " + issue)
        log_path = repo / LOG_REL
        if log_path.is_file():
            log_text = log_path.read_text(encoding="utf-8", errors="replace")
            err(errors, "P1_NATIVE_READBACK: DONE jobs=2 packages=7" in log_text, "UE log missing passing P1_NATIVE_READBACK marker")
            err(errors, "LogPython: Error" not in log_text, "UE log contains LogPython: Error")
        else:
            errors.append("UE log missing on disk: %s" % LOG_REL)

    # --- load reference documents ----------------------------------------
    plan = None
    import_ledger = None
    conv_ledger = None
    source_manifest = None
    raw = None
    try:
        plan = load_json(repo / PLAN_REL)
    except Exception as exc:
        errors.append("import plan cannot be loaded: %s: %s" % (type(exc).__name__, exc))
    try:
        import_ledger = load_json(repo / IMPORT_LEDGER_REL)
    except Exception as exc:
        errors.append("import ledger cannot be loaded: %s: %s" % (type(exc).__name__, exc))
    try:
        conv_ledger = load_json(repo / CONV_LEDGER_REL)
    except Exception as exc:
        errors.append("conversion ledger cannot be loaded: %s: %s" % (type(exc).__name__, exc))
    try:
        source_manifest = load_json(repo / SOURCE_MANIFEST_REL)
    except Exception as exc:
        errors.append("source manifest cannot be loaded: %s: %s" % (type(exc).__name__, exc))
    try:
        raw = load_json(repo / OUTPUT_REL)
    except Exception as exc:
        errors.append("raw UE readback output cannot be loaded: %s: %s" % (type(exc).__name__, exc))

    plan_jobs = {}
    if isinstance(plan, dict):
        for item in plan.get("jobs", []) if isinstance(plan.get("jobs"), list) else []:
            if isinstance(item, dict) and isinstance(item.get("job_id"), str):
                plan_jobs[item["job_id"]] = item
        err(errors, list(plan_jobs) == list(EXPECTED_JOBS), "import plan jobs must be exactly boss01_stand then m_donew_base")

    import_jobs = {}
    if isinstance(import_ledger, dict):
        for item in import_ledger.get("jobs", []) if isinstance(import_ledger.get("jobs"), list) else []:
            if isinstance(item, dict) and isinstance(item.get("job_id"), str):
                import_jobs[item["job_id"]] = item

    conv_jobs = {}
    if isinstance(conv_ledger, dict):
        for item in conv_ledger.get("jobs", []) if isinstance(conv_ledger.get("jobs"), list) else []:
            if isinstance(item, dict) and isinstance(item.get("job_id"), str):
                conv_jobs[item["job_id"]] = item

    raw_errors = []
    if isinstance(raw, dict):
        err(raw_errors, raw.get("ok") is True, "raw readback output ok is not true")
        err(raw_errors, raw.get("read_only") is True, "raw readback output read_only is not true")
        err(raw_errors, raw.get("import_api_called") is False and raw.get("save_api_called") is False, "raw readback output called import/save API")
        err(raw_errors, raw.get("errors") == [], "raw readback output reports errors: %r" % (raw.get("errors"),))
        err(raw_errors, raw.get("engine_version") == EXPECTED_ENGINE_VERSION, "raw readback output engine version mismatch")
    else:
        raw_errors.append("raw readback output unavailable")
    for item in raw_errors:
        errors.append("raw: " + item)

    candidate_paths = set()
    source_root = None
    if isinstance(source_manifest, dict):
        for item in source_manifest.get("candidates_excluded", []) if isinstance(source_manifest.get("candidates_excluded"), list) else []:
            if isinstance(item, dict) and isinstance(item.get("path"), str):
                candidate_paths.add(item["path"])
        try:
            source_root = Path(str(source_manifest.get("source_root", "")))
        except Exception:
            source_root = None
        err(errors, len(candidate_paths) == 1 and any("boss_mob01.dds" in p for p in candidate_paths), "source manifest must pin exactly one candidate-only file boss_mob01.dds")

    # --- jobs -------------------------------------------------------------
    jobs = ledger.get("jobs") if isinstance(ledger.get("jobs"), list) else []
    err(errors, len(jobs) == 2, "ledger jobs count must be 2")
    job_ids = [j.get("job_id") for j in jobs if isinstance(j, dict)]
    err(errors, job_ids == list(EXPECTED_JOBS), "ledger job ids/order must be boss01_stand, m_donew_base")

    recomputed_counts = {
        "jobs": len(jobs),
        "packages": 0,
        "identity_ok": 0,
        "provenance_ok_jobs": 0,
        "slot_mapping_jobs": 0,
        "skeleton_mapping_jobs": 0,
        "animation_mapping_jobs": 0,
        "animation_jobs": 0,
        "runtime_claims": 0,
        "staging_only_jobs": 0,
        "formal_import_admitted_jobs": 0,
    }

    total_packages = 0
    for job in jobs:
        if not isinstance(job, dict):
            errors.append("job entry is not an object")
            continue
        job_id = job.get("job_id") if isinstance(job.get("job_id"), str) else ""
        if job_id not in EXPECTED_JOBS:
            errors.append("unexpected job_id: %r" % job.get("job_id"))
            continue
        exp = EXPECTED_JOBS[job_id]
        target = "/Game/OriginalClient/P1/%s" % job_id
        content_dir = "%s/%s" % (CONTENT_P1_REL, job_id)

        err(errors, job.get("source_job") == job_id and job.get("conversion_job") == job_id, "job %s source_job/conversion_job mismatch" % job_id)
        err(errors, job.get("sample_id") == exp["sample_id"] and job.get("domain") == exp["domain"], "job %s sample_id/domain mismatch" % job_id)
        err(errors, job.get("ue_target_path") == target, "job %s ue_target_path mismatch" % job_id)
        err(errors, job.get("content_dir") == content_dir, "job %s content_dir mismatch" % job_id)
        err(errors, job.get("verdict") == "pass", "job %s verdict must be pass" % job_id)
        err(errors, job.get("runtime_claims") == 0, "job %s runtime_claims must be 0" % job_id)
        recomputed_counts["runtime_claims"] += job.get("runtime_claims") if isinstance(job.get("runtime_claims"), int) and not isinstance(job.get("runtime_claims"), bool) else 1

        # --- plan linkage ------------------------------------------------
        pjob = plan_jobs.get(job_id) if isinstance(plan_jobs, dict) else None
        if not isinstance(pjob, dict):
            errors.append("plan job missing: %s" % job_id)
        else:
            err(errors, pjob.get("sample_id") == exp["sample_id"] and pjob.get("domain") == exp["domain"], "job %s plan sample_id/domain mismatch" % job_id)
            err(errors, pjob.get("ue_target_path") == target, "job %s plan ue_target_path mismatch" % job_id)

        # --- glTF contract and file ---------------------------------------
        gltf_block = job.get("gltf") if isinstance(job.get("gltf"), dict) else {}
        gltf_rel = gltf_block.get("path") if isinstance(gltf_block.get("path"), str) else ""
        gltf_path = repo / gltf_rel if gltf_rel else None
        contract_recomputed = None
        if gltf_path is not None and gltf_path.is_file():
            try:
                contract_recomputed = gltf_contract_from_file(gltf_path)
            except Exception as exc:
                errors.append("job %s glTF cannot be parsed: %s: %s" % (job_id, type(exc).__name__, exc))
        else:
            errors.append("job %s glTF file missing: %s" % (job_id, gltf_rel))
        ledger_contract = job.get("gltf_contract") if isinstance(job.get("gltf_contract"), dict) else {}
        if contract_recomputed is not None:
            err(errors, _contract_equal(ledger_contract, contract_recomputed), "job %s gltf_contract does not match recomputed glTF file" % job_id)
            err(errors, contract_recomputed["joint_count"] == exp["bones"], "job %s gltf joint_count must equal %d" % (job_id, exp["bones"]))
            err(errors, contract_recomputed["root_joint_names"] == exp["root_joints"], "job %s gltf root_joint_names must equal %r" % (job_id, exp["root_joints"]))
            err(errors, contract_recomputed["material_count"] == exp["slots"], "job %s gltf material_count must equal %d" % (job_id, exp["slots"]))
            err(errors, contract_recomputed["animation_count"] == exp["animation_sequences"], "job %s gltf animation_count must equal %d" % (job_id, exp["animation_sequences"]))
            err(errors, contract_recomputed["animation_channels"] == exp["animation_channels"], "job %s gltf animation_channels must equal %d" % (job_id, exp["animation_channels"]))
            if exp["animation_duration"] is None:
                err(errors, contract_recomputed["animation_duration_max"] is None, "job %s gltf must have no animation duration" % job_id)
            else:
                err(errors, contract_recomputed["animation_duration_max"] is not None and abs(contract_recomputed["animation_duration_max"] - exp["animation_duration"]) <= 1e-6, "job %s gltf animation duration must equal %r" % (job_id, exp["animation_duration"]))

        if isinstance(pjob, dict) and isinstance(pjob.get("gltf"), dict):
            pg = pjob["gltf"]
            err(errors, gltf_block.get("path") == pg.get("path") and gltf_block.get("sha256") == pg.get("sha256") and gltf_block.get("byte_size") == pg.get("byte_size"), "job %s gltf reference mismatch against import plan" % job_id)
        if check_files and gltf_path is not None and gltf_path.is_file():
            err(errors, sha256_file(gltf_path) == gltf_block.get("sha256"), "job %s gltf hash mismatch against disk file" % job_id)
            err(errors, gltf_path.stat().st_size == gltf_block.get("byte_size"), "job %s gltf byte_size mismatch against disk file" % job_id)

        # --- conversion ledger linkage ------------------------------------
        conv_job = conv_jobs.get(job_id) if isinstance(conv_jobs, dict) else None
        if not isinstance(conv_job, dict):
            errors.append("job %s conversion ledger job missing" % job_id)
        else:
            conv_outputs = conv_job.get("outputs") if isinstance(conv_job.get("outputs"), list) else []
            conv_gltf = next((o for o in conv_outputs if isinstance(o, dict) and o.get("format") == "gltf"), None)
            if isinstance(conv_gltf, dict):
                err(errors, conv_gltf.get("path") == gltf_block.get("path"), "job %s gltf path mismatch against conversion ledger" % job_id)
                err(errors, conv_gltf.get("sha256") == gltf_block.get("sha256"), "job %s gltf sha256 mismatch against conversion ledger" % job_id)
                err(errors, conv_gltf.get("byte_size") == gltf_block.get("byte_size"), "job %s gltf byte_size mismatch against conversion ledger" % job_id)
            else:
                errors.append("job %s conversion ledger has no glTF output row" % job_id)
            conv_inputs = conv_job.get("inputs") if isinstance(conv_job.get("inputs"), list) else []
            fixed_sources = job.get("fixed_sources") if isinstance(job.get("fixed_sources"), list) else []
            conv_input_by_path = {i.get("path"): i for i in conv_inputs if isinstance(i, dict)}
            err(errors, len(fixed_sources) == 2 and len({f.get("role") for f in fixed_sources if isinstance(f, dict)}) == 2, "job %s fixed_sources must be exactly mod+anm" % job_id)
            for fs in fixed_sources:
                if not isinstance(fs, dict):
                    errors.append("job %s fixed_source entry is not an object" % job_id)
                    continue
                ci = conv_input_by_path.get(fs.get("path"))
                if not isinstance(ci, dict):
                    errors.append("job %s fixed_source %r not in conversion inputs" % (job_id, fs.get("path")))
                    continue
                err(errors, (ci.get("role"), ci.get("sha256"), ci.get("byte_size")) == (fs.get("role"), fs.get("sha256"), fs.get("byte_size")), "job %s fixed_source %s mismatch against conversion inputs" % (job_id, fs.get("path")))
                for candidate in candidate_paths:
                    if fs.get("path") == candidate:
                        errors.append("job %s candidate-only source %s must not be a fixed input" % (job_id, candidate))
                if isinstance(pjob, dict) and isinstance(pjob.get("fixed_sources"), list):
                    plan_fs = next((x for x in pjob["fixed_sources"] if isinstance(x, dict) and x.get("path") == fs.get("path")), None)
                    err(errors, isinstance(plan_fs, dict) and plan_fs.get("sha256") == fs.get("sha256") and plan_fs.get("role") == fs.get("role") and plan_fs.get("byte_size") == fs.get("byte_size"), "job %s fixed_source %s mismatch against import plan" % (job_id, fs.get("path")))
                if check_files and source_root is not None:
                    disk = source_root / str(fs.get("path", ""))
                    if disk.is_file():
                        err(errors, sha256_file(disk) == fs.get("sha256"), "job %s fixed source disk hash mismatch: %s" % (job_id, fs.get("path")))
                        err(errors, disk.stat().st_size == fs.get("byte_size"), "job %s fixed source disk byte_size mismatch: %s" % (job_id, fs.get("path")))
                    else:
                        errors.append("job %s fixed source file missing on disk: %s" % (job_id, fs.get("path")))

        # --- raw readback per job -----------------------------------------
        rjob = _raw_job(raw, job_id) if isinstance(raw, dict) else None
        rassets = _raw_assets(rjob) if isinstance(rjob, dict) else {}
        if isinstance(rjob, dict):
            err(errors, rjob.get("errors") == [], "job %s raw readback reports errors: %r" % (job_id, rjob.get("errors")))
            err(errors, rjob.get("ue_target_path") == target, "job %s raw readback ue_target_path mismatch" % job_id)
        else:
            errors.append("job %s missing from raw readback output" % job_id)

        registry = rjob.get("registry_packages") if isinstance(rjob, dict) and isinstance(rjob.get("registry_packages"), dict) else {}

        # --- imported package hashes --------------------------------------
        iph = job.get("imported_package_hashes") if isinstance(job.get("imported_package_hashes"), dict) else {}
        before = iph.get("before") if isinstance(iph.get("before"), list) else []
        after = iph.get("after") if isinstance(iph.get("after"), list) else []
        expected_pkgs = {("%s/%s" % (target, name)): cls for name, cls in exp["packages"].items()}
        err(errors, len(before) == len(expected_pkgs) and len(after) == len(expected_pkgs), "job %s imported package count mismatch (expected %d)" % (job_id, len(expected_pkgs)))
        err(errors, [p.get("package_name") for p in before if isinstance(p, dict)] == list(expected_pkgs), "job %s before package set/order mismatch" % job_id)
        err(errors, [p.get("package_name") for p in after if isinstance(p, dict)] == list(expected_pkgs), "job %s after package set/order mismatch" % job_id)
        err(errors, before == after, "job %s imported_package_hashes before/after mismatch" % job_id)
        err(errors, iph.get("unchanged") is True, "job %s imported_package_hashes.unchanged must be true" % job_id)
        err(errors, iph.get("matches_import_ledger") is True, "job %s imported_package_hashes.matches_import_ledger must be true" % job_id)
        total_packages += len(after)

        import_job = import_jobs.get(job_id) if isinstance(import_jobs, dict) else None
        import_pkgs = {}
        if isinstance(import_job, dict):
            import_pkgs = {p.get("package_name"): p for p in import_job.get("packages", []) if isinstance(p, dict)}
        expected_files = set()
        for row in after:
            if not isinstance(row, dict):
                errors.append("job %s after package row is not an object" % job_id)
                continue
            pkg_name = row.get("package_name")
            if FORBIDDEN_PACKAGE_RE.search(str(pkg_name or "")):
                errors.append("job %s forbidden candidate/placeholder package path: %s" % (job_id, pkg_name))
            asset_short = str(pkg_name).rsplit("/", 1)[-1] if isinstance(pkg_name, str) else ""
            rel_uasset = "%s/%s.uasset" % (content_dir, asset_short)
            uasset = row.get("uasset") if isinstance(row.get("uasset"), dict) else {}
            err(errors, uasset.get("path") == rel_uasset, "job %s package %s uasset path mismatch" % (job_id, asset_short))
            err(errors, row.get("sidecars") == [], "job %s package %s must have no sidecars" % (job_id, asset_short))
            expected_files.add("%s.uasset" % asset_short)
            if check_files and isinstance(uasset.get("path"), str):
                disk = repo / uasset["path"]
                if disk.is_file():
                    err(errors, sha256_file(disk) == uasset.get("sha256"), "job %s package %s disk hash mismatch" % (job_id, asset_short))
                    err(errors, disk.stat().st_size == uasset.get("byte_size"), "job %s package %s disk byte_size mismatch" % (job_id, asset_short))
                else:
                    errors.append("job %s package file missing on disk: %s" % (job_id, uasset["path"]))
            imp_row = import_pkgs.get(pkg_name) if isinstance(import_pkgs, dict) else None
            if isinstance(imp_row, dict):
                imp_uasset = imp_row.get("uasset") if isinstance(imp_row.get("uasset"), dict) else {}
                err(errors, (imp_uasset.get("path"), imp_uasset.get("sha256"), imp_uasset.get("byte_size")) == (uasset.get("path"), uasset.get("sha256"), uasset.get("byte_size")), "job %s package %s no longer matches import ledger" % (job_id, asset_short))
            else:
                errors.append("job %s package %s not present in import ledger" % (job_id, asset_short))

        if check_files:
            content_dir_disk = repo / content_dir
            if content_dir_disk.is_dir():
                actual_files = {p.name for p in content_dir_disk.iterdir() if p.is_file()}
                err(errors, actual_files == expected_files, "job %s content dir files %r do not equal expected package set %r" % (job_id, sorted(actual_files), sorted(expected_files)))
            else:
                errors.append("job %s content dir missing on disk: %s" % (job_id, content_dir))

        # --- asset identity -----------------------------------------------
        identity = job.get("asset_identity") if isinstance(job.get("asset_identity"), list) else []
        err(errors, len(identity) == len(expected_pkgs), "job %s asset_identity count mismatch" % job_id)
        recomputed_counts["identity_ok"] += sum(1 for row in identity if isinstance(row, dict) and row.get("ok") is True and row.get("loaded") is True)
        for row in identity:
            if not isinstance(row, dict):
                errors.append("job %s asset_identity entry is not an object" % job_id)
                continue
            pkg_name = row.get("package_name")
            if FORBIDDEN_PACKAGE_RE.search(str(pkg_name or "")):
                errors.append("job %s forbidden candidate/placeholder package path in asset_identity: %s" % (job_id, pkg_name))
            asset_short = str(pkg_name).rsplit("/", 1)[-1] if isinstance(pkg_name, str) else ""
            expected_class = exp["packages"].get(asset_short)
            err(errors, pkg_name in expected_pkgs, "job %s unexpected asset package %r" % (job_id, pkg_name))
            err(errors, row.get("asset_class") == expected_class and row.get("measured_class") == expected_class, "job %s package %s class mismatch (expected %s)" % (job_id, asset_short, expected_class))
            expected_object = "%s.%s" % (pkg_name, asset_short)
            err(errors, row.get("object_path") == expected_object and row.get("measured_object_path") == expected_object, "job %s package %s object_path mismatch" % (job_id, asset_short))
            err(errors, row.get("loaded") is True and row.get("ok") is True, "job %s package %s not loaded/ok" % (job_id, asset_short))
            reg = registry.get(pkg_name) if isinstance(registry, dict) else None
            if isinstance(reg, dict):
                err(errors, reg.get("asset_class") == expected_class and reg.get("object_path") == expected_object, "job %s package %s registry mismatch vs raw readback" % (job_id, asset_short))
            else:
                errors.append("job %s package %s absent from raw readback registry_packages" % (job_id, asset_short))
            raw_asset = rassets.get(expected_object.rsplit(".", 1)[-1]) if asset_short else None
            if isinstance(raw_asset, dict):
                err(errors, raw_asset.get("actual_class") == expected_class and raw_asset.get("object_path") == expected_object, "job %s package %s raw asset mismatch" % (job_id, asset_short))
            else:
                errors.append("job %s package %s absent from raw readback assets" % (job_id, asset_short))
        err(errors, job.get("identity_ok") is True, "job %s identity_ok must be true" % job_id)

        # --- recomputed raw-derived facts ---------------------------------
        mesh_raw = rassets.get(exp["mesh_asset"]) if isinstance(rassets, dict) else None
        skel_raw = rassets.get(exp["skeleton_asset"]) if isinstance(rassets, dict) else None
        mesh_det = mesh_raw.get("details") if isinstance(mesh_raw, dict) and isinstance(mesh_raw.get("details"), dict) else {}
        skel_det = skel_raw.get("details") if isinstance(skel_raw, dict) and isinstance(skel_raw.get("details"), dict) else {}
        raw_skeleton_object = skel_raw.get("object_path") if isinstance(skel_raw, dict) else None
        raw_bone_names = mesh_det.get("bone_names") if isinstance(mesh_det.get("bone_names"), list) else []
        raw_slot_names = mesh_det.get("slot_names") if isinstance(mesh_det.get("slot_names"), list) else []
        raw_slot_bindings = mesh_det.get("slot_bindings") if isinstance(mesh_det.get("slot_bindings"), list) else []
        raw_mesh_skeleton_path = mesh_det.get("skeleton_path")

        # --- skeleton mapping ---------------------------------------------
        sk = job.get("skeleton_mapping") if isinstance(job.get("skeleton_mapping"), dict) else {}
        err(errors, sk.get("ue_bone_count") == len(raw_bone_names) == len(skel_det.get("pose_bone_names", []) if isinstance(skel_det.get("pose_bone_names"), list) else []) == skel_det.get("bone_count") == exp["bones"], "job %s skeleton bone count mismatch vs UE readback" % job_id)
        err(errors, sk.get("ue_bone_names") == raw_bone_names, "job %s skeleton_mapping.ue_bone_names mismatch vs UE readback" % job_id)
        err(errors, sk.get("ue_root_bones") == mesh_det.get("root_bones"), "job %s skeleton_mapping.ue_root_bones mismatch vs UE readback" % job_id)
        err(errors, mesh_det.get("reachable_bone_set_matches_pose") is True and mesh_det.get("reachable_bone_count") == exp["bones"], "job %s raw mesh reachable bone set does not match pose" % job_id)
        err(errors, sk.get("mesh_skeleton_ref") == raw_skeleton_object and raw_mesh_skeleton_path == raw_skeleton_object, "job %s skeleton_mapping.mesh_skeleton_ref mismatch vs UE readback" % job_id)
        err(errors, str(sk.get("ue_bone_names_source", "")).endswith(BONE_SOURCE_SUFFIX) and str(sk.get("ue_bone_names_source", "")).startswith(str(mesh_det.get("bone_names_source", ""))) and BONE_NAMES_API_FRAGMENT in str(sk.get("ue_bone_names_source", "")), "job %s skeleton_mapping.ue_bone_names_source mismatch" % job_id)
        err(errors, BONE_PARENT_API_FRAGMENT in str(mesh_det.get("bone_parent_source", "")), "job %s raw bone_parent_source missing SkeletalMeshEditorSubsystem API" % job_id)
        err(errors, BONE_NAMES_API_FRAGMENT in str(skel_det.get("pose_bone_names_source", "")), "job %s raw Skeleton pose_bone_names_source missing AnimPose API" % job_id)
        err(errors, BONE_COUNT_API_FRAGMENT in str(skel_det.get("bone_count_source", "")), "job %s raw Skeleton bone_count_source missing bone_tree API" % job_id)
        err(errors, sk.get("gltf_joint_count") == exp["bones"] and len(raw_bone_names) == exp["bones"], "job %s skeleton_mapping.gltf_joint_count must equal the measured UE/glTF %d" % (job_id, exp["bones"]))
        err(errors, sk.get("gltf_root_joint_names") == exp["root_joints"], "job %s skeleton_mapping.gltf_root_joint_names mismatch" % job_id)
        norm_names = [normalize_ue_bone_name(n) for n in raw_bone_names]
        contract_names = contract_recomputed["joint_names"] if isinstance(contract_recomputed, dict) else []
        roots_ok = [normalize_ue_bone_name(n) for n in (mesh_det.get("root_bones") or [])] == exp["root_joints"]
        err(errors, sorted(norm_names) == sorted(contract_names), "job %s normalized UE bone names do not match glTF joint names" % job_id)
        err(errors, sk.get("same_count") is True, "job %s skeleton_mapping.same_count must be true" % job_id)
        err(errors, sk.get("same_name_set") is True, "job %s skeleton_mapping.same_name_set must be true" % job_id)
        err(errors, sk.get("roots_match") is True and roots_ok, "job %s skeleton_mapping.roots_match must be true and match glTF roots" % job_id)
        err(errors, sk.get("mesh_skeleton_ref_matches") is True, "job %s skeleton_mapping.mesh_skeleton_ref_matches must be true" % job_id)
        err(errors, sk.get("verdict") == "pass", "job %s skeleton_mapping.verdict must be pass" % job_id)

        # --- slot mapping -------------------------------------------------
        sm = job.get("slot_mapping") if isinstance(job.get("slot_mapping"), dict) else {}
        err(errors, sm.get("ue_slot_count") == mesh_det.get("slot_count") == len(raw_slot_names) == exp["slots"], "job %s slot_mapping.ue_slot_count mismatch vs UE readback" % job_id)
        err(errors, sm.get("ue_slot_names") == raw_slot_names, "job %s slot_mapping.ue_slot_names mismatch vs UE readback" % job_id)
        err(errors, sm.get("ue_slot_bindings") == raw_slot_bindings, "job %s slot_mapping.ue_slot_bindings mismatch vs UE readback" % job_id)
        err(errors, sm.get("bound_slot_count") == mesh_det.get("bound_slot_count") == exp["slots"], "job %s slot_mapping.bound_slot_count mismatch" % job_id)
        err(errors, mesh_det.get("material_slots_struct") == "SkeletalMaterial", "job %s raw material_slots_struct must be SkeletalMaterial" % job_id)
        err(errors, sm.get("gltf_material_count") == exp["slots"] and contract_recomputed is not None and len(contract_recomputed["material_names"]) == exp["slots"], "job %s slot_mapping.gltf_material_count must equal %d" % (job_id, exp["slots"]))
        err(errors, sm.get("gltf_material_names") == (contract_recomputed["material_names"] if isinstance(contract_recomputed, dict) else None), "job %s slot_mapping.gltf_material_names mismatch vs glTF" % job_id)
        err(errors, raw_slot_names == (contract_recomputed["material_names"] if isinstance(contract_recomputed, dict) else None), "job %s UE slot names do not match glTF material names" % job_id)
        err(errors, sm.get("count_matches") is True and sm.get("names_match") is True and sm.get("order_matches") is True, "job %s slot_mapping count/names/order flags must be true" % job_id)
        all_placeholder = bool(raw_slot_bindings) and all(binding == ENGINE_MATERIAL for binding in raw_slot_bindings)
        err(errors, all_placeholder, "job %s UE slot bindings must be the engine default placeholder %s" % (job_id, ENGINE_MATERIAL))
        err(errors, sm.get("all_bindings_engine_default_placeholder") is True and all_placeholder, "job %s slot_mapping.all_bindings_engine_default_placeholder must be true and match UE readback" % job_id)
        for binding in sm.get("ue_slot_bindings", []) if isinstance(sm.get("ue_slot_bindings"), list) else []:
            if binding != ENGINE_MATERIAL:
                errors.append("job %s slot binding is not the engine default placeholder: %s" % (job_id, binding))
        err(errors, sm.get("engine_default_placeholder") == ENGINE_MATERIAL, "job %s slot_mapping.engine_default_placeholder mismatch" % job_id)
        err(errors, sm.get("original_material_binding_proven") is False, "job %s slot_mapping.original_material_binding_proven must be false" % job_id)
        err(errors, sm.get("material_binding_status") == MATERIAL_BINDING_STATUS, "job %s slot_mapping.material_binding_status mismatch" % job_id)
        err(errors, sm.get("verdict") == "pass", "job %s slot_mapping.verdict must be pass" % job_id)

        # --- animation mapping --------------------------------------------
        am = job.get("animation_mapping") if isinstance(job.get("animation_mapping"), dict) else {}
        raw_seq_assets = [
            a for a in (rassets.values() if isinstance(rassets, dict) else [])
            if isinstance(a, dict) and a.get("actual_class") == "AnimSequence"
        ]
        err(errors, am.get("gltf_animation_count") == exp["animation_sequences"] and (contract_recomputed["animation_count"] if isinstance(contract_recomputed, dict) else None) == exp["animation_sequences"], "job %s animation_mapping.gltf_animation_count mismatch" % job_id)
        err(errors, am.get("gltf_animation_channels") == exp["animation_channels"] and (contract_recomputed["animation_channels"] if isinstance(contract_recomputed, dict) else None) == exp["animation_channels"], "job %s animation_mapping.gltf_animation_channels mismatch" % job_id)
        if exp["animation_duration"] is None:
            err(errors, am.get("gltf_animation_duration_max") is None, "job %s animation_mapping.gltf_animation_duration_max must be null" % job_id)
        else:
            got = am.get("gltf_animation_duration_max")
            err(errors, isinstance(got, (int, float)) and not isinstance(got, bool) and abs(float(got) - exp["animation_duration"]) <= 1e-6, "job %s animation_mapping.gltf_animation_duration_max mismatch" % job_id)
        err(errors, am.get("ue_anim_sequence_count") == len(raw_seq_assets) == exp["animation_sequences"], "job %s animation_mapping.ue_anim_sequence_count mismatch vs UE readback" % job_id)
        seq_rows = am.get("ue_anim_sequences") if isinstance(am.get("ue_anim_sequences"), list) else []
        err(errors, len(seq_rows) == len(raw_seq_assets), "job %s animation_mapping.ue_anim_sequences count mismatch vs UE readback" % job_id)
        raw_by_name = {a.get("asset_name"): a for a in raw_seq_assets}
        for row in seq_rows:
            if not isinstance(row, dict):
                errors.append("job %s animation sequence row is not an object" % job_id)
                continue
            asset_name = row.get("asset_name")
            raw_seq = raw_by_name.get(asset_name)
            if raw_seq is None:
                errors.append("job %s animation sequence %r absent from UE readback" % (job_id, asset_name))
                continue
            d = raw_seq.get("details") if isinstance(raw_seq.get("details"), dict) else {}
            err(errors, row.get("object_path") == raw_seq.get("object_path"), "job %s sequence %s object_path mismatch" % (job_id, asset_name))
            err(errors, row.get("skeleton_path") == raw_skeleton_object and d.get("skeleton_path") == raw_skeleton_object, "job %s sequence %s skeleton_path mismatch vs UE readback" % (job_id, asset_name))
            err(errors, row.get("skeleton_binding_matches") is True, "job %s sequence %s skeleton_binding_matches must be true" % (job_id, asset_name))
            raw_track = d.get("track_count")
            err(errors, row.get("track_count") == raw_track, "job %s animation_mapping sequence %s track_count mismatch vs UE readback" % (job_id, asset_name))
            err(errors, row.get("track_count_source") == d.get("track_count_source") and TRACK_API_FRAGMENT in str(row.get("track_count_source", "")), "job %s sequence %s track_count_source mismatch" % (job_id, asset_name))
            got_len = d.get("sequence_length")
            exp_len = exp["animation_duration"]
            if exp_len is not None and isinstance(got_len, (int, float)) and not isinstance(got_len, bool):
                err(errors, abs(float(got_len) - exp_len) <= 1e-6, "job %s sequence %s raw sequence_length mismatch" % (job_id, asset_name))
            err(errors, row.get("sequence_length") == got_len, "job %s sequence %s sequence_length mismatch vs UE readback" % (job_id, asset_name))
            err(errors, row.get("duration_matches") is True, "job %s sequence %s duration_matches must be true" % (job_id, asset_name))

        if exp["animation_sequences"] == 0:
            err(errors, seq_rows == [], "job %s must have no animation sequence rows" % job_id)
            err(errors, raw_seq_assets == [], "job %s raw readback must have no AnimSequence asset" % job_id)
            err(errors, am.get("zero_animation_match") is True, "job %s animation_mapping.zero_animation_match must be true" % job_id)
            err(errors, am.get("ue_track_count") is None and "ue_track_count" in am, "job %s animation_mapping.ue_track_count must be null when there is no animation" % job_id)
            err(errors, am.get("track_count_verified") is False, "job %s animation_mapping.track_count_verified must be false when there is no animation" % job_id)
            recomputed_counts["animation_jobs"] += 0
        else:
            err(errors, am.get("zero_animation_match") is False, "job %s animation_mapping.zero_animation_match must be false" % job_id)
            raw_tracks = [raw_by_name[a.get("asset_name")].get("details", {}).get("track_count") for a in seq_rows if a.get("asset_name") in raw_by_name]
            err(errors, len(set(raw_tracks)) == 1 and raw_tracks[0] == exp["animation_channels"], "job %s raw UE track counts %r do not equal glTF animation_channels %d" % (job_id, raw_tracks, exp["animation_channels"]))
            first_raw = list(raw_by_name.values())[0] if raw_by_name else None
            raw_track_source = str((first_raw.get("details") or {}).get("track_count_source")) if isinstance(first_raw, dict) else ""
            err(errors, bool(raw_tracks) and am.get("ue_track_count") == exp["animation_channels"] and am.get("ue_track_count") == raw_tracks[0], "job %s animation_mapping.ue_track_count mismatch vs UE readback/glTF" % job_id)
            err(errors, bool(raw_by_name) and TRACK_API_FRAGMENT in str(am.get("ue_track_count_source", "")) and am.get("ue_track_count_source") == raw_track_source, "job %s animation_mapping.ue_track_count_source mismatch" % job_id)
            err(errors, am.get("track_count_verified") is True, "job %s animation_mapping.track_count_verified must be true" % job_id)
            recomputed_counts["animation_jobs"] += 1
        err(errors, am.get("verdict") == "pass", "job %s animation_mapping.verdict must be pass" % job_id)

        # --- provenance / not-proven / holdouts ----------------------------
        prov = job.get("provenance_checked") if isinstance(job.get("provenance_checked"), dict) else {}
        err(errors, prov.get("ok") is True, "job %s provenance_checked.ok must be true" % job_id)
        expected_prov_keys = [
            "conversion_gltf_sha_match", "conversion_bin_sha_match", "fixed_sources_match_conversion_inputs",
            "fixed_source_files_match_disk", "candidate_only_excluded", "conversion_ledger_sha_match",
            "source_manifest_sha_match", "import_plan_sha_match", "import_ledger_sha_match",
        ]
        for key in expected_prov_keys:
            err(errors, prov.get(key) is True, "job %s provenance_checked.%s must be true" % (job_id, key))

        unproven = _unproven_prefixes(job.get("not_proven"))
        for key in sorted(exp["required_not_proven"]):
            err(errors, key in unproven, "job %s not_proven missing %s" % (job_id, key))
        for key in sorted(exp["forbidden_not_proven"]):
            err(errors, key not in unproven, "job %s not_proven must not include %s" % (job_id, key))
        err(errors, not any("anim_track_count_unavailable" in str(x) for x in (job.get("not_proven") or [])), "job %s not_proven still claims track count is unavailable" % job_id)

        holdout = job.get("holdout") if isinstance(job.get("holdout"), list) else []
        holdout_set = set(h for h in holdout if isinstance(h, str))
        for key in sorted(exp["required_holdouts"]):
            err(errors, key in holdout_set, "job %s holdout missing required %s" % (job_id, key))
        err(errors, "P1_03_staging_only_not_formal_import" in holdout_set, "job %s staging-only holdout missing" % job_id)
        recomputed_counts["staging_only_jobs"] += 1 if "P1_03_staging_only_not_formal_import" in holdout_set else 0
        err(errors, job.get("verdict") == "pass" and job.get("runtime_claims") == 0, "job %s must be staging-only pass with zero runtime claims" % job_id)

        # --- tallies -------------------------------------------------------
        recomputed_counts["packages"] += len(after)
        recomputed_counts["provenance_ok_jobs"] += 1 if prov.get("ok") is True else 0
        recomputed_counts["slot_mapping_jobs"] += 1 if sm.get("verdict") == "pass" else 0
        recomputed_counts["skeleton_mapping_jobs"] += 1 if sk.get("verdict") == "pass" else 0
        recomputed_counts["animation_mapping_jobs"] += 1 if (exp["animation_sequences"] > 0 and am.get("verdict") == "pass") else 0

    # --- counts -------------------------------------------------------------
    counts = ledger.get("counts") if isinstance(ledger.get("counts"), dict) else {}
    for key, expected_value in EXPECTED_COUNTS.items():
        err(errors, counts.get(key) == expected_value, "counts.%s must be %r (got %r)" % (key, expected_value, counts.get(key)))
        err(errors, counts.get(key) == recomputed_counts.get(key), "counts.%s must equal recomputed value %r (got %r)" % (key, recomputed_counts.get(key), counts.get(key)))
    err(errors, total_packages == EXPECTED_COUNTS["packages"], "total packages must be %d (got %d)" % (EXPECTED_COUNTS["packages"], total_packages))
    err(errors, sum(1 for _ in jobs) == EXPECTED_COUNTS["jobs"], "ledger must contain exactly 2 jobs")

    # staging/formal at ledger scope
    err(errors, ledger.get("formal_import_admitted") is False, "formal_import_admitted must be false")
    err(errors, ledger.get("staging_only") is True, "staging_only must be true")

    return errors


def negative_cases(base: dict):
    """Each case mutates a deep copy so the ledger falsely claims a pass; the audit must reject it."""
    cases = []

    def add(name, expected, mutate):
        cases.append((name, expected, mutate))

    add(
        "staging promoted to formal",
        "formal_import_admitted",
        lambda d: d.__setitem__("formal_import_admitted", True),
    )
    add(
        "runtime claim injected",
        "runtime_claims",
        lambda d: (d["jobs"][0].__setitem__("runtime_claims", 1), d["counts"].__setitem__("runtime_claims", 1)),
    )
    add(
        "visible GUI window claimed",
        "visible_window",
        lambda d: (
            d["engine"].__setitem__("visible_window", True),
            d["policy"].__setitem__("visible_window", True),
            d["run"].__setitem__("visible_window", True),
        ),
    )
    add(
        "package cap exceeded",
        "max_generated_asset_packages",
        lambda d: d["policy"].__setitem__("max_generated_asset_packages", 13),
    )
    add(
        "candidate-only package injected",
        "forbidden",
        lambda d: (
            d["jobs"][0]["asset_identity"][0].__setitem__("package_name", "/Game/OriginalClient/P1/boss01_stand/boss_mob01"),
            d["jobs"][0]["asset_identity"][0].__setitem__("object_path", "/Game/OriginalClient/P1/boss01_stand/boss_mob01.boss_mob01"),
            d["jobs"][0]["asset_identity"][0].__setitem__("measured_object_path", "/Game/OriginalClient/P1/boss01_stand/boss_mob01.boss_mob01"),
        ),
    )
    add(
        "gltf hash tampered",
        "gltf sha256 mismatch",
        lambda d: d["jobs"][0]["gltf"].__setitem__("sha256", "0" * 64),
    )
    add(
        "wrapper tool hash tampered",
        "wrapper tool hash mismatch",
        lambda d: d["tools"]["wrapper"].__setitem__("sha256", "0" * 64),
    )
    add(
        "package changed between before and after",
        "before/after",
        lambda d: d["jobs"][0]["imported_package_hashes"]["after"][0]["uasset"].__setitem__("sha256", "0" * 64),
    )
    add(
        "UE root bone falsified",
        "ue_root_bones",
        lambda d: d["jobs"][0]["skeleton_mapping"].__setitem__("ue_root_bones", ["Bone01"]),
    )
    add(
        "animation track count faked to zero",
        "track_count",
        lambda d: (
            d["jobs"][0]["animation_mapping"]["ue_anim_sequences"][0].__setitem__("track_count", 0),
            d["jobs"][0]["animation_mapping"].__setitem__("ue_track_count", 0),
        ),
    )
    add(
        "zero-track holdout removed",
        "holdout",
        lambda d: d["jobs"][1]["holdout"].remove("P1_02_anim_zero_tracks_unproven"),
    )
    add(
        "placeholder slot binding relabelled as self-made material",
        "placeholder",
        lambda d: d["jobs"][0]["slot_mapping"]["ue_slot_bindings"].__setitem__(0, "/Game/OriginalClient/P1/boss01_stand/M_SelfMade"),
    )
    return cases


def run_negative_selftest(base: dict, repo: Path) -> tuple[int, int, list]:
    cases = negative_cases(base)
    rejected = 0
    accepted = []
    for name, expected, mutate in cases:
        candidate = copy.deepcopy(base)
        mutate(candidate)
        errors = audit_ledger(candidate, repo=repo, check_files=False)
        if errors and any(expected in item for item in errors):
            rejected += 1
        else:
            accepted.append("%s (errors=%r)" % (name, errors[:3]))
    if accepted:
        print("SELF-TEST FAILED: accepted false claims: %s" % "; ".join(accepted))
    return len(cases), rejected, accepted


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Audit P1-04 UE native read-only readback ledger")
    parser.add_argument("--all", action="store_true", help="audit real evidence plus 12 false-claim negative tests")
    args = parser.parse_args(argv)
    try:
        ledger = load_json(ROOT / LEDGER_REL)
    except Exception as exc:
        print("P1_NATIVE_READBACK_AUDIT: FAIL ledger unreadable: %s" % exc)
        return 1
    errors = audit_ledger(ledger, ROOT, check_files=True)
    if errors:
        for item in errors[:40]:
            print("FAIL: " + item)
        if len(errors) > 40:
            print("... %d more failures" % (len(errors) - 40))
        print("P1_NATIVE_READBACK_AUDIT: FAIL errors=%d" % len(errors))
        return 1
    if args.all:
        total, rejected, accepted = run_negative_selftest(ledger, ROOT)
        if total != 12 or rejected != 12:
            print("P1_NATIVE_READBACK_AUDIT: FAIL selftest total=%d rejected=%d accepted=%d" % (total, rejected, len(accepted)))
            return 1
        print("SELF-TEST 12 false claims rejected")
    counts = ledger["counts"]
    print(
        "P1_NATIVE_READBACK_AUDIT: PASS jobs=%d packages=%d identity=%d/%d provenance=%d/%d slot_mappings=%d/%d skeleton_mappings=%d/%d animation_mappings=%d/%d runtime_claims=%d"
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
