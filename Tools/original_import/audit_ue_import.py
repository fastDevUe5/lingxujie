"""Audit LXJ-710 P1-03 UE headless import staging evidence.

Independent, read-only checks for the closed ledger schema, real file hashes,
headless/official-import provenance, per-job readback invariants, and 12
negative cases that must be rejected by the audit rules.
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
LEDGER_REL = "Assets/OriginalClient/manifests/ue-import-ledger.json"
SCHEMA_REL = "Assets/OriginalClient/manifests/ue-import-ledger.schema.json"
CONV_LEDGER_REL = "Assets/OriginalClient/manifests/conversion-ledger.json"
CONV_PLAN_REL = "Assets/OriginalClient/manifests/conversion-plan.json"
SOURCE_MANIFEST_REL = "Assets/OriginalClient/manifests/source-manifest.json"
CONV_AUDIT_REL = "Tools/original_import/audit_conversion.py"
WRAPPER_REL = "Tools/original_import/import_ue.py"
UE_SCRIPT_REL = "Tools/original_import/ue_pilot_import.py"
CONTENT_P1_REL = "Content/OriginalClient/P1"

EXPECTED_ENGINE_VERSION = "5.8.4-58902052+++UE5+Release-5.8"
IMPORTER_CLASS = "unreal.AssetImportTask + unreal.InterchangeGenericAssetsPipeline"
PIPELINE_OVERRIDE_CLASS = "unreal.InterchangePipelineStackOverride"
ENGINE_MATERIAL = "/Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial"

EXPECTED_EVIDENCE = [
    "Saved/OriginalClient/p1-03/run-spec.json",
    "Saved/OriginalClient/p1-03/import-output.json",
    "Saved/OriginalClient/p1-03/ue/stdout.txt",
    "Saved/OriginalClient/p1-03/ue/stderr.txt",
    "Saved/OriginalClient/p1-03/ue/ue_pilot.log",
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
        "bones": 66,
        "slots": 41,
    },
    "m_donew_base": {
        "sample_id": "m_donew",
        "domain": "character",
        "packages": {
            "m_donew": "SkeletalMesh",
            "m_donew_PhysicsAsset": "PhysicsAsset",
            "m_donew_Skeleton": "Skeleton",
        },
        "bones": 2,
        "slots": 4,
    },
}

REQUIRED_HOLDOUTS = {
    "boss01_stand": {
        "P1_03_staging_only_not_formal_import",
        "P1_03_ue_mesh_fidelity_not_pixel_verified",
        "P1_02_material_binding_unproven",
        "P1_02_animation_runtime_unproven",
        "P1_02_skin_weights_unproven",
        "P1_02_candidate_dds_excluded",
    },
    "m_donew_base": {
        "P1_03_staging_only_not_formal_import",
        "P1_03_ue_mesh_fidelity_not_pixel_verified",
        "P1_02_material_binding_unproven",
        "P1_02_skin_weights_unproven",
        "P1_02_anim_zero_tracks_unproven",
    },
}

FORBIDDEN_PACKAGE_RE = re.compile(r"(candidate|placeholder|boss_mob01|temp|dummy|self_made)", re.I)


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
    throw = ValueError("unsupported schema type: %s" % expected)
    raise throw


def validate_schema(value, schema, root, path: str = "ledger") -> list[str]:
    """Small closed-set validator for the JSON-Schema keywords we author here."""
    errors: list[str] = []
    schema = _resolve(schema, root)
    if not isinstance(schema, dict):
        return ["%s: schema node is not an object" % path]

    if "oneOf" in schema:
        matches = 0
        for branch in schema["oneOf"]:
            branch_errors = validate_schema(value, branch, root, path)
            if not branch_errors:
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


def _tool_hash(repo: Path, block: dict, expected_rel: str) -> list[str]:
    issues = []
    if not isinstance(block, dict) or block.get("path") != expected_rel:
        issues.append("tool path mismatch: %r" % (block.get("path") if isinstance(block, dict) else block))
        return issues
    path = repo / expected_rel
    if not path.is_file():
        issues.append("tool file missing: %s" % expected_rel)
    elif sha256_file(path) != block.get("sha256"):
        issues.append("tool hash mismatch: %s" % expected_rel)
    return issues


def audit_bundle(plan: dict, ledger: dict, repo: Path = ROOT, check_files: bool = True, check_plan_hash: bool = True) -> list[str]:
    errors: list[str] = []
    if not isinstance(plan, dict) or not isinstance(ledger, dict):
        return ["plan and ledger must be JSON objects"]

    schema_path = repo / SCHEMA_REL
    try:
        schema = load_json(schema_path)
        for item in validate_schema(ledger, schema, schema):
            errors.append("schema: " + item)
    except Exception as exc:
        errors.append("schema cannot be loaded: %s: %s" % (type(exc).__name__, exc))

    err(errors, ledger.get("schema_version") == 1 and ledger.get("ledger_id") == "p1-ue-headless-import-ledger-v1" and ledger.get("phase") == "P1" and ledger.get("card") == "LXJ-710", "ledger identity mismatch")
    err(errors, plan.get("schema_version") == 1 and plan.get("plan_id") == "p1-ue-headless-import-v1" and plan.get("phase") == "P1" and plan.get("card") == "LXJ-710", "plan identity mismatch")

    eng = ledger.get("engine") if isinstance(ledger.get("engine"), dict) else {}
    pol = ledger.get("policy") if isinstance(ledger.get("policy"), dict) else {}
    run = ledger.get("run") if isinstance(ledger.get("run"), dict) else {}
    err(errors, eng.get("headless") is True and pol.get("headless") is True and run.get("headless") is True, "headless must be true in engine, policy and run")
    err(errors, eng.get("visible_window") is False and pol.get("visible_window") is False and run.get("visible_window") is False, "visible_window must be false in engine, policy and run")
    err(errors, eng.get("launcher") == "UnrealEditor-Cmd.exe" and eng.get("commandlet") == "pythonscript", "engine launcher/commandlet must be UnrealEditor-Cmd.exe/pythonscript")
    err(errors, eng.get("version") == EXPECTED_ENGINE_VERSION, "engine version mismatch")
    err(errors, eng.get("importer_class") == IMPORTER_CLASS and eng.get("pipeline_override_class") == PIPELINE_OVERRIDE_CLASS, "engine importer_class/pipeline_override_class mismatch")
    err(errors, eng.get("import_materials") is False and eng.get("import_textures") is False, "import_materials and import_textures must be false")

    err(errors, pol.get("max_generated_asset_packages") == 12, "max_generated_asset_packages must be 12")
    err(errors, pol.get("allow_overwrite_existing_assets") is False and pol.get("allow_candidate_only") is False and pol.get("allow_self_made_or_placeholder_assets") is False, "policy must forbid overwrite, candidate-only and self-made/placeholder assets")
    err(errors, pol.get("staging_only") is True and pol.get("formal_import_admitted") is False, "policy staging_only must be true and formal_import_admitted false")

    command = str(run.get("command", ""))
    required_command = ["UnrealEditor-Cmd.exe", "LingXuJie.uproject", "-run=pythonscript", "-script=" + UE_SCRIPT_REL, "-unattended", "-nop4", "-nosplash", "-nullrhi", "-NoSound"]
    err(errors, all(token in command for token in required_command) and "UnrealEditor.exe" not in command, "headless run command must launch UnrealEditor-Cmd.exe with official headless flags")
    err(errors, run.get("exit_code") == 0, "run exit_code must be 0")
    err(errors, "P1_UE_IMPORT_RUN: OK jobs=2 assets=7" in str(run.get("log_marker", "")), "run log_marker must record P1_UE_IMPORT_RUN: OK jobs=2 assets=7")
    evidence = run.get("evidence") if isinstance(run.get("evidence"), list) else []
    err(errors, [item.get("path") for item in evidence if isinstance(item, dict)] == EXPECTED_EVIDENCE, "run evidence paths mismatch")
    if check_files:
        for item in evidence:
            for issue in _file_matches(item, repo):
                errors.append("run evidence: " + issue)
        log = repo / "Saved/OriginalClient/p1-03/ue/ue_pilot.log"
        if log.is_file():
            log_text = log.read_text(encoding="utf-8", errors="replace")
            err(errors, "P1_UE_IMPORT_RUN: OK jobs=2 assets=7" in log_text, "UE log missing passing P1_UE_IMPORT_RUN marker")
            err(errors, "LogPython: Error" not in log_text, "UE log contains LogPython: Error")

    tools = ledger.get("tools") if isinstance(ledger.get("tools"), dict) else {}
    for key, expected_rel in (("wrapper", WRAPPER_REL), ("ue_script", UE_SCRIPT_REL)):
        issues = _tool_hash(repo, tools.get(key), expected_rel)
        for issue in issues:
            errors.append("%s %s mismatch" % (key, "tool hash") if issue.startswith("tool hash mismatch") else "%s tool %s" % (key, issue))

    top_refs = {"conversion_ledger": CONV_LEDGER_REL, "conversion_plan": CONV_PLAN_REL, "source_manifest": SOURCE_MANIFEST_REL}
    for key, expected_rel in top_refs.items():
        block = ledger.get(key)
        if not isinstance(block, dict) or block.get("path") != expected_rel:
            errors.append("%s path mismatch" % key)
            continue
        if check_files:
            issues = _file_matches(block, repo, expected_rel)
            for issue in issues:
                errors.append("%s: %s" % (key, issue))
    plan_ref = ledger.get("plan")
    if not isinstance(plan_ref, dict) or plan_ref.get("path") != PLAN_REL:
        errors.append("plan path mismatch")
    elif check_plan_hash:
        plan_path = repo / PLAN_REL
        if not plan_path.is_file() or sha256_file(plan_path) != plan_ref.get("sha256"):
            errors.append("plan hash mismatch")

    try:
        conv_ledger = load_json(repo / CONV_LEDGER_REL)
        conv_jobs = {str(item.get("job_id")): item for item in conv_ledger.get("jobs", []) if isinstance(item, dict)}
    except Exception as exc:
        errors.append("conversion ledger cannot be loaded: %s: %s" % (type(exc).__name__, exc))
        conv_jobs = {}
    try:
        source_manifest = load_json(repo / SOURCE_MANIFEST_REL)
        source_root = Path(str(source_manifest.get("source_root", "")))
    except Exception as exc:
        errors.append("source manifest cannot be loaded: %s: %s" % (type(exc).__name__, exc))
        source_root = None

    plan_jobs_list = plan.get("jobs") if isinstance(plan.get("jobs"), list) else []
    pjobs = {}
    for item in plan_jobs_list:
        if isinstance(item, dict) and isinstance(item.get("job_id"), str):
            if item["job_id"] in pjobs:
                errors.append("plan has duplicate job_id: %s" % item["job_id"])
            pjobs[item["job_id"]] = item
    err(errors, len(plan_jobs_list) == 2 and set(pjobs) == set(EXPECTED_JOBS), "plan jobs must be exactly the pinned two jobs")

    jobs = ledger.get("jobs") if isinstance(ledger.get("jobs"), list) else []
    err(errors, len(jobs) == 2, "ledger jobs count must be 2")
    seen_jobs: list[str] = []
    total_packages = 0
    readback_ok_jobs = 0
    provenance_ok_jobs = 0
    staging_only_jobs = 0
    formal_admitted_jobs = 0
    expected_asset_files: list[str] = []

    for jindex, job in enumerate(jobs):
        if not isinstance(job, dict):
            errors.append("jobs[%d] is not an object" % jindex)
            continue
        jid = job.get("job_id")
        seen_jobs.append(str(jid))
        if jid not in EXPECTED_JOBS:
            errors.append("job identity is not a pinned P1-03 job: %r" % jid)
            continue
        spec = EXPECTED_JOBS[jid]
        pjob = pjobs.get(jid, {})
        err(errors, job.get("conversion_job") == jid and pjob.get("conversion_job") == jid, "conversion_job mismatch for %s" % jid)
        err(errors, job.get("sample_id") == spec["sample_id"] and pjob.get("sample_id") == spec["sample_id"], "sample_id mismatch for %s" % jid)
        err(errors, job.get("domain") == spec["domain"] and pjob.get("domain") == spec["domain"], "domain mismatch for %s" % jid)
        err(errors, job.get("ue_target_path") == "/Game/OriginalClient/P1/" + jid and pjob.get("ue_target_path") == "/Game/OriginalClient/P1/" + jid, "ue_target_path must be the isolated staging path for %s" % jid)
        err(errors, job.get("content_dir") == CONTENT_P1_REL + "/" + jid, "content_dir must be the staging content dir for %s" % jid)

        cj = conv_jobs.get(jid, {})
        conv_outputs = {str(item.get("format")): item for item in cj.get("outputs", []) if isinstance(item, dict)} if isinstance(cj, dict) else {}
        for key in ("gltf", "bin"):
            block = job.get(key) if isinstance(job.get(key), dict) else {}
            pblock = pjob.get(key) if isinstance(pjob.get(key), dict) else {}
            cblock = conv_outputs.get(key) if isinstance(conv_outputs.get(key), dict) else {}
            err(errors, isinstance(block.get("sha256"), str) and block.get("sha256") == pblock.get("sha256") == cblock.get("sha256"), "%s hash mismatch for %s" % (key, jid))
            err(errors, block.get("path") == pblock.get("path") == cblock.get("path"), "%s path mismatch for %s" % (key, jid))
            err(errors, block.get("byte_size") == pblock.get("byte_size") == cblock.get("byte_size"), "%s byte_size mismatch for %s" % (key, jid))
            if check_files:
                for issue in _file_matches(block, repo):
                    errors.append("job %s %s: %s" % (jid, key, issue))

        conv_inputs = {str(item.get("role")): item for item in cj.get("inputs", []) if isinstance(item, dict)} if isinstance(cj, dict) else {}
        psrcs = {str(item.get("role")): item for item in pjob.get("fixed_sources", []) if isinstance(item, dict)} if isinstance(pjob.get("fixed_sources"), list) else {}
        jsrcs_list = job.get("fixed_sources") if isinstance(job.get("fixed_sources"), list) else []
        jsrcs = {str(item.get("role")): item for item in jsrcs_list if isinstance(item, dict)}
        err(errors, len(jsrcs_list) == 2 and set(jsrcs) == {"mod", "anm"} and set(psrcs) == {"mod", "anm"}, "fixed_sources must contain exactly mod and anm for %s" % jid)
        for role in ("mod", "anm"):
            s = jsrcs.get(role, {})
            ps = psrcs.get(role, {})
            cs = conv_inputs.get(role, {})
            err(errors, s.get("path") == ps.get("path") == cs.get("path") and s.get("sha256") == ps.get("sha256") == cs.get("sha256") and s.get("byte_size") == ps.get("byte_size") == cs.get("byte_size"), "%s fixed source hash mismatch for %s" % (role, jid))
            if role == "mod" and ("candidate" in str(s.get("path", "")).lower() or "boss_mob01.dds" in str(s.get("path", "")).lower()):
                errors.append("candidate-only DDS cannot enter fixed_sources for %s" % jid)
            if check_files and source_root is not None and isinstance(s.get("path"), str):
                src = source_root / s["path"]
                if not src.is_file() or sha256_file(src) != s.get("sha256") or src.stat().st_size != s.get("byte_size"):
                    errors.append("source fixed file hash/size mismatch for %s: %s" % (jid, s["path"]))

        packages = job.get("packages") if isinstance(job.get("packages"), list) else []
        total_packages += len(packages)
        err(errors, 1 <= len(packages) <= 12, "per-job package count must be 1..12 for %s" % jid)
        expected_pkgs = spec["packages"]
        seen_pkgs: set[str] = set()
        for package in packages:
            if not isinstance(package, dict):
                errors.append("package is not an object for %s" % jid)
                continue
            name = str(package.get("package_name", ""))
            base = name.rsplit("/", 1)[-1]
            if FORBIDDEN_PACKAGE_RE.search(name):
                errors.append("candidate/placeholder package is not admitted for %s: %s" % (jid, name))
            err(errors, name == "/Game/OriginalClient/P1/%s/%s" % (jid, base) and base in expected_pkgs, "package path/name mismatch for %s: %s" % (jid, name))
            err(errors, base not in seen_pkgs, "duplicate package name for %s: %s" % (jid, base))
            seen_pkgs.add(base)
            ua = package.get("uasset") if isinstance(package.get("uasset"), dict) else {}
            expected_ua = "%s/%s/%s.uasset" % (CONTENT_P1_REL, jid, base)
            err(errors, ua.get("path") == expected_ua, "uasset path mismatch for %s: %r" % (jid, ua.get("path")))
            err(errors, package.get("sidecars") == [], "unexpected sidecars in staging package %s" % name)
            expected_asset_files.append(expected_ua)
            if check_files:
                for issue in _file_matches(ua, repo, expected_ua):
                    errors.append("package %s: %s" % (name, issue))
        err(errors, seen_pkgs == set(expected_pkgs), "package set mismatch for %s: %r" % (jid, sorted(seen_pkgs)))

        rb = job.get("readback") if isinstance(job.get("readback"), dict) else {}
        assets = rb.get("assets") if isinstance(rb.get("assets"), list) else []
        err(errors, rb.get("ok") is True, "readback ok must be true for %s" % jid)
        err(errors, rb.get("asset_count") == len(assets) == len(packages), "readback asset_count mismatch for %s" % jid)
        err(errors, rb.get("errors") == [], "readback errors must be empty for %s" % jid)
        actual_classes: dict[str, int] = {}
        for asset in assets:
            if isinstance(asset, dict):
                cls = str(asset.get("asset_class", ""))
                actual_classes[cls] = actual_classes.get(cls, 0) + 1
        expected_classes: dict[str, int] = {}
        for cls in expected_pkgs.values():
            expected_classes[cls] = expected_classes.get(cls, 0) + 1
        expected_classes = dict(sorted(expected_classes.items()))
        err(errors, rb.get("asset_classes") == actual_classes == expected_classes, "readback asset_classes mismatch for %s" % jid)
        asset_packages = []
        for asset in assets:
            if not isinstance(asset, dict):
                errors.append("readback asset is not an object for %s" % jid)
                continue
            aname = str(asset.get("asset_name", ""))
            pkg = str(asset.get("package", ""))
            asset_packages.append(pkg)
            err(errors, pkg == "/Game/OriginalClient/P1/%s/%s" % (jid, aname), "readback asset package mismatch for %s: %s" % (jid, pkg))
            err(errors, asset.get("object_path") == "%s.%s" % (pkg, aname), "readback object_path mismatch for %s: %s" % (jid, aname))
            acls = asset.get("asset_class")
            err(errors, expected_pkgs.get(aname) == acls, "readback asset_class mismatch for %s: %s" % (aname, acls))
            if acls == "Skeleton":
                err(errors, asset.get("bone_count") == spec["bones"], "Skeleton bone_count mismatch for %s" % jid)
            if acls == "SkeletalMesh":
                if jid == "boss01_stand":
                    skeleton_obj = "/Game/OriginalClient/P1/boss01_stand/boss01_stand_Skeleton.boss01_stand_Skeleton"
                else:
                    skeleton_obj = "/Game/OriginalClient/P1/m_donew_base/m_donew_Skeleton.m_donew_Skeleton"
                err(errors, asset.get("skeleton_path") == skeleton_obj, "SkeletalMesh skeleton_path mismatch for %s" % jid)
                names = asset.get("material_slot_names") if isinstance(asset.get("material_slot_names"), list) else []
                binds = asset.get("material_slot_bindings") if isinstance(asset.get("material_slot_bindings"), list) else []
                slots = asset.get("material_slots")
                bound = asset.get("bound_material_slots")
                err(errors, slots == spec["slots"] and bound == slots and len(names) == slots and len(binds) == slots, "material_slots mismatch for %s" % jid)
                err(errors, len(set(names)) == len(names), "material_slot_names duplicate for %s" % jid)
                err(errors, len(binds) == len(names) and all(b == ENGINE_MATERIAL for b in binds), "material_binding must be engine default WorldGridMaterial for %s (no self-made/placeholder material)" % jid)
            if acls == "AnimSequence":
                err(errors, jid == "boss01_stand", "zero-track m_donew animation must not be admitted")
                err(errors, isinstance(asset.get("sequence_length"), (int, float)) and abs(float(asset["sequence_length"]) - 2.0) <= 1e-9, "AnimSequence sequence_length mismatch for %s" % jid)
        err(errors, len(asset_packages) == len(packages) and set(asset_packages) == {p.get("package_name") for p in packages if isinstance(p, dict)}, "readback asset packages must match imported packages exactly for %s" % jid)

        rb_ok = rb.get("ok") is True and rb.get("errors") == [] and rb.get("asset_count") == len(assets)
        if rb_ok:
            readback_ok_jobs += 1
        prov_ok = job.get("provenance_ok") is True
        if prov_ok:
            provenance_ok_jobs += 1
        err(errors, prov_ok and job.get("provenance_ok") is True, "provenance_ok must be true for %s" % jid)
        err(errors, job.get("staging_only") is True, "staging_only must be true for %s" % jid)
        if job.get("staging_only") is True:
            staging_only_jobs += 1
        err(errors, job.get("formal_import_admitted") is False, "formal_import_admitted must be false for %s" % jid)
        if job.get("formal_import_admitted") is True:
            formal_admitted_jobs += 1

        holdouts = job.get("holdouts") if isinstance(job.get("holdouts"), list) else []
        plan_holdouts = pjob.get("holdouts") if isinstance(pjob.get("holdouts"), list) else []
        err(errors, len(holdouts) > 0 and len(set(holdouts)) == len(holdouts), "holdouts must be non-empty unique for %s" % jid)
        err(errors, holdouts == plan_holdouts, "holdouts must match plan for %s" % jid)
        for required in sorted(REQUIRED_HOLDOUTS[jid]):
            if required not in holdouts:
                if required == "P1_02_anim_zero_tracks_unproven":
                    errors.append("zero tracks holdout missing for %s: %s" % (jid, required))
                else:
                    errors.append("required holdout missing for %s: %s" % (jid, required))

    err(errors, seen_jobs == ["boss01_stand", "m_donew_base"], "ledger jobs must be exactly boss01_stand then m_donew_base")
    err(errors, total_packages <= 12, "total imported packages exceed pilot cap 12")

    if check_files:
        p1_root = repo / CONTENT_P1_REL
        actual_files = sorted(path.relative_to(repo).as_posix() for path in p1_root.rglob("*") if path.is_file()) if p1_root.is_dir() else []
        expected_sorted = sorted(expected_asset_files)
        err(errors, actual_files == expected_sorted, "staging content files must equal ledger packages exactly (no extra, orphan, sidecar or self-made assets)")

    counts = ledger.get("counts") if isinstance(ledger.get("counts"), dict) else {}
    err(errors, counts.get("jobs") == len(jobs) == 2, "counts.jobs mismatch")
    err(errors, counts.get("imported_asset_packages") == total_packages, "counts.imported_asset_packages mismatch")
    err(errors, counts.get("readback_jobs") == readback_ok_jobs == 2, "counts.readback_jobs mismatch")
    err(errors, counts.get("provenance_ok_jobs") == provenance_ok_jobs == 2, "counts.provenance_ok_jobs mismatch")
    err(errors, counts.get("staging_only_jobs") == staging_only_jobs == 2, "counts.staging_only_jobs mismatch")
    err(errors, counts.get("formal_import_admitted_jobs") == formal_admitted_jobs == 0, "counts.formal_import_admitted_jobs mismatch")
    err(errors, ledger.get("formal_import_admitted") is False, "formal_import_admitted must be false")

    return errors


def negative_cases(plan: dict, ledger: dict):
    cases = []

    def one(name: str, mutate, expected: str):
        p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
        mutate(p, l)
        cases.append((name, [(p, l)], expected))

    def headless_false(p, l):
        l["engine"]["headless"] = False
        l["policy"]["headless"] = False
        l["run"]["headless"] = False
    one("headless_or_gui_false", headless_false, "headless")

    def cap_exceeded(p, l):
        l["policy"]["max_generated_asset_packages"] = 13
        l["counts"]["imported_asset_packages"] = 13
    one("pilot_cap_exceeded", cap_exceeded, "max_generated_asset_packages")

    def formal_true(p, l):
        l["formal_import_admitted"] = True
    one("formal_admitted_true", formal_true, "formal_import_admitted must be false")

    def staging_false(p, l):
        l["jobs"][0]["staging_only"] = False
    one("staging_only_false", staging_false, "staging_only must be true")

    def candidate_added(p, l):
        extra = copy.deepcopy(l["jobs"][0]["packages"][0])
        extra["package_name"] = "/Game/OriginalClient/P1/boss01_stand/boss_mob01"
        extra["uasset"]["path"] = "Content/OriginalClient/P1/boss01_stand/boss_mob01.uasset"
        l["jobs"][0]["packages"].append(extra)
    one("candidate_or_placeholder_package", candidate_added, "candidate/placeholder package")

    def readback_missing(p, l):
        l["jobs"][0]["readback"]["ok"] = True
        l["jobs"][0]["readback"]["asset_count"] = 0
        l["jobs"][0]["readback"]["asset_classes"] = {}
        l["jobs"][0]["readback"]["errors"] = []
        l["jobs"][0]["readback"]["assets"] = []
    one("readback_missing_but_claimed", readback_missing, "readback")

    def self_made_material(p, l):
        for asset in l["jobs"][0]["readback"]["assets"]:
            if asset.get("asset_class") == "SkeletalMesh":
                asset["material_slot_bindings"][0] = "/Game/OriginalClient/P1/boss01_stand/M_SelfMade"
    one("self_made_material_binding", self_made_material, "material_binding")

    def wrong_package_path(p, l):
        l["jobs"][1]["packages"][0]["package_name"] = "/Game/OriginalClient/P1/other/m_donew"
    one("package_path_escape", wrong_package_path, "package path")

    def gltf_hash_tamper(p, l):
        l["jobs"][0]["gltf"]["sha256"] = "0" * 64
    one("gltf_hash_tamper", gltf_hash_tamper, "gltf hash mismatch")

    def ue_tool_tamper(p, l):
        l["tools"]["ue_script"]["sha256"] = "0" * 64
    one("ue_script_tool_hash_tamper", ue_tool_tamper, "ue_script tool hash mismatch")

    def target_escape(p, l):
        l["jobs"][0]["ue_target_path"] = "/Game/OriginalClient/P2/boss01_stand"
    one("staging_target_escape", target_escape, "ue_target_path")

    def zero_track_holdout_removed(p, l):
        l["jobs"][1]["holdouts"] = [x for x in l["jobs"][1]["holdouts"] if x != "P1_02_anim_zero_tracks_unproven"]
    one("zero_track_holdout_removed", zero_track_holdout_removed, "zero tracks holdout missing")
    return cases


def run_negative_selftest(plan: dict, ledger: dict, repo: Path = ROOT):
    failures = []
    cases = negative_cases(plan, ledger)
    for name, variants, expected in cases:
        for index, (mut_plan, mut_ledger) in enumerate(variants):
            errors = audit_bundle(mut_plan, mut_ledger, repo=repo, check_files=False, check_plan_hash=False)
            if not errors:
                failures.append("%s[%d]: mutated claim was accepted" % (name, index))
            elif not any(expected in item for item in errors):
                failures.append("%s[%d]: expected rule '%s' fired nowhere; got %r" % (name, index, expected, errors[:4]))
    return len(cases), failures


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Audit LXJ-710 P1-03 UE headless import staging evidence")
    parser.add_argument("--all", action="store_true", help="run real evidence audit plus 12 negative claim tests")
    args = parser.parse_args(argv)
    if not args.all:
        parser.print_usage(sys.stderr)
        return 2
    required_paths = [ROOT / PLAN_REL, ROOT / LEDGER_REL, ROOT / SCHEMA_REL]
    if any(not p.is_file() for p in required_paths):
        print("P1_UE_IMPORT_AUDIT: FAIL missing plan, ledger or schema", file=sys.stderr)
        return 1
    plan = load_json(ROOT / PLAN_REL)
    ledger = load_json(ROOT / LEDGER_REL)
    total, failures = run_negative_selftest(plan, ledger, ROOT)
    if failures:
        for failure in failures:
            print("P1_UE_IMPORT_AUDIT: SELFTEST FAIL " + failure, file=sys.stderr)
        return 1
    print("P1_UE_IMPORT_AUDIT: SELF-TEST %d false claims rejected" % total)
    errors = audit_bundle(plan, ledger, ROOT, check_files=True, check_plan_hash=True)
    try:
        import import_ue
        for issue in import_ue.validate_plan(plan) + import_ue.validate_conversion_chain(plan):
            errors.append("wrapper plan validation: " + issue)
    except Exception as exc:
        errors.append("wrapper plan validation error: %s: %s" % (type(exc).__name__, exc))
    if errors:
        for item in errors[:40]:
            print("P1_UE_IMPORT_AUDIT: FAIL " + item, file=sys.stderr)
        if len(errors) > 40:
            print("P1_UE_IMPORT_AUDIT: FAIL ... and %d more" % (len(errors) - 40), file=sys.stderr)
        return 1
    print("P1_UE_IMPORT_AUDIT: PASS jobs=2 imported_assets=7<=12 readback=2/2 provenance_ok=2/2 staging_only=2/2 formal_import_admitted=0")
    print("P1_UE_IMPORT_AUDIT: schema=closed evidence=hash-verified package_files=7")
    return 0


if __name__ == "__main__":
    sys.exit(main())
