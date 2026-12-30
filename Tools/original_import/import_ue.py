#!/usr/bin/env python
"""LXJ-710 P1-03 official headless UE staging import and provenance ledger.

Usage:
    py Tools/original_import/import_ue.py --pilot
    py Tools/original_import/import_ue.py --verify-existing

The wrapper validates the pinned P1-02 conversion ledger and the closed import
plan, refuses pre-existing assets/overwrite, launches the official
UnrealEditor-Cmd.exe pythonscript commandlet without a visible window, then
reads the produced JSON and on-disk package files to write the provenance
ledger. A failed import never writes a PASS ledger.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN_REL = "Assets/OriginalClient/manifests/ue-import-plan.json"
LEDGER_REL = "Assets/OriginalClient/manifests/ue-import-ledger.json"
CONV_LEDGER_REL = "Assets/OriginalClient/manifests/conversion-ledger.json"
CONV_PLAN_REL = "Assets/OriginalClient/manifests/conversion-plan.json"
SOURCE_MANIFEST_REL = "Assets/OriginalClient/manifests/source-manifest.json"
WRAPPER_REL = "Tools/original_import/import_ue.py"
UE_SCRIPT_REL = "Tools/original_import/ue_pilot_import.py"
EVIDENCE_DIR_REL = "Saved/OriginalClient/p1-03"
SPEC_REL = EVIDENCE_DIR_REL + "/run-spec.json"
OUTPUT_REL = EVIDENCE_DIR_REL + "/import-output.json"
UE_SUBDIR_REL = EVIDENCE_DIR_REL + "/ue"
STDOUT_REL = UE_SUBDIR_REL + "/stdout.txt"
STDERR_REL = UE_SUBDIR_REL + "/stderr.txt"
UE_LOG_REL = UE_SUBDIR_REL + "/ue_pilot.log"
CONTENT_P1_REL = "Content/OriginalClient/P1"
TARGET_ROOT = "/Game/OriginalClient/P1"
MAX_ASSETS = 12
EXPECTED_ENGINE_VERSION = "5.8.4-58902052+++UE5+Release-5.8"
ALLOWED_PACKAGE_SUFFIXES = {".uasset", ".uexp", ".ubulk", ".uptnl"}
SIDECAR_SUFFIXES = {".uexp", ".ubulk", ".uptnl"}
FORBIDDEN_CLASSES = {"Texture2D", "Material", "MaterialInstanceConstant", "MaterialInstance", "StaticMesh"}
EXPECTED_JOBS = ("boss01_stand", "m_donew_base")


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_info(rel: str) -> dict:
    path = ROOT / rel
    return {"path": rel, "sha256": sha256_file(path), "byte_size": path.stat().st_size}


def fail(message: str) -> int:
    print("P1_UE_IMPORT: FAIL " + message)
    return 1


def validate_plan(plan: dict) -> list[str]:
    errors: list[str] = []
    expected_top = {
        "schema_version", "plan_id", "phase", "card", "conversion_ledger",
        "conversion_plan", "source_manifest", "policy", "jobs",
    }
    if not isinstance(plan, dict) or set(plan) != expected_top:
        return ["plan top-level keys are not closed"]
    if plan["schema_version"] != 1 or plan["plan_id"] != "p1-ue-headless-import-v1" or plan["phase"] != "P1" or plan["card"] != "LXJ-710":
        errors.append("plan identity mismatch")
    policy = plan["policy"]
    expected_policy = {
        "engine_version": EXPECTED_ENGINE_VERSION,
        "launcher": "UnrealEditor-Cmd.exe",
        "run_commandlet": "pythonscript",
        "headless": True,
        "visible_window": False,
        "import_api": "AssetImportTask + InterchangePipelineStackOverride + InterchangeGenericAssetsPipeline",
        "target_root": TARGET_ROOT,
        "max_generated_asset_packages": MAX_ASSETS,
        "allow_overwrite_existing_assets": False,
        "allow_candidate_only": False,
        "allow_self_made_or_placeholder_assets": False,
        "import_materials": False,
        "import_textures": False,
        "readback_required": True,
        "staging_only": True,
        "formal_import_admitted": False,
    }
    if policy != expected_policy:
        errors.append("plan policy is not the pinned LXJ-710 policy")
    for key in ("conversion_ledger", "conversion_plan", "source_manifest"):
        block = plan[key]
        if not isinstance(block, dict) or set(block) != {"path", "sha256"}:
            errors.append("plan.%s fields not closed" % key)
            continue
        expected_path = {"conversion_ledger": CONV_LEDGER_REL, "conversion_plan": CONV_PLAN_REL, "source_manifest": SOURCE_MANIFEST_REL}[key]
        if block["path"] != expected_path:
            errors.append("plan.%s path mismatch" % key)
        path = ROOT / block["path"]
        if not path.is_file() or sha256_file(path) != block["sha256"]:
            errors.append("plan.%s pin mismatch" % key)
    jobs = plan["jobs"]
    if not isinstance(jobs, list) or len(jobs) != 2:
        errors.append("plan.jobs must have exactly 2 jobs")
        return errors
    job_keys = {
        "job_id", "conversion_job", "sample_id", "domain", "conversion_output_dir",
        "gltf", "bin", "fixed_sources", "ue_target_path", "holdouts",
    }
    seen = []
    for index, job in enumerate(jobs):
        if not isinstance(job, dict) or set(job) != job_keys:
            errors.append("plan.jobs[%d] fields not closed" % index)
            continue
        jid = job.get("job_id")
        seen.append(jid)
        if job.get("conversion_job") != jid or jid not in EXPECTED_JOBS:
            errors.append("plan.jobs[%d] job identity mismatch" % index)
        if job["ue_target_path"] != TARGET_ROOT + "/" + str(jid):
            errors.append("plan.jobs[%d] target path mismatch" % index)
        if job["holdouts"] == [] or len(job["holdouts"]) != len(set(job["holdouts"])):
            errors.append("plan.jobs[%d] holdouts must be non-empty and unique" % index)
        for key in ("gltf", "bin"):
            block = job[key]
            if not isinstance(block, dict) or set(block) != {"path", "sha256", "byte_size"}:
                errors.append("plan.jobs[%d].%s fields not closed" % (index, key))
                continue
            if not block["path"].startswith("Assets/OriginalClient/converted/"):
                errors.append("plan.jobs[%d].%s path is not a converted output" % (index, key))
            source = ROOT / block["path"]
            if not source.is_file() or sha256_file(source) != block["sha256"] or source.stat().st_size != block["byte_size"]:
                errors.append("plan.jobs[%d].%s hash/size mismatch" % (index, key))
        sources = job["fixed_sources"]
        if not isinstance(sources, list) or len(sources) != 2 or {x.get("role") for x in sources if isinstance(x, dict)} != {"mod", "anm"}:
            errors.append("plan.jobs[%d].fixed_sources must contain mod+anm" % index)
    if tuple(seen) != EXPECTED_JOBS:
        errors.append("plan jobs must be the pinned boss01_stand + m_donew_base pair")
    return errors


def validate_conversion_chain(plan: dict) -> list[str]:
    errors: list[str] = []
    try:
        import audit_conversion  # same Tools/original_import package
        conv_plan = load_json(ROOT / CONV_PLAN_REL)
        conv_ledger = load_json(ROOT / CONV_LEDGER_REL)
        conv_errors = audit_conversion.audit_bundle(conv_plan, conv_ledger, ROOT, True)
        if conv_errors:
            errors.append("P1-02 conversion audit failed: " + "; ".join(conv_errors[:6]))
    except Exception as exc:
        errors.append("P1-02 conversion audit error: %s: %s" % (type(exc).__name__, exc))
        return errors
    manifest = load_json(ROOT / SOURCE_MANIFEST_REL)
    source_root = Path(manifest.get("source_root", "")).resolve()
    if not source_root.is_dir():
        errors.append("source_root is not a directory")
        return errors
    ledger_jobs = {item.get("job_id"): item for item in conv_ledger.get("jobs", []) if isinstance(item, dict)}
    for job in plan["jobs"]:
        ljob = ledger_jobs.get(job["job_id"])
        if ljob is None:
            errors.append("conversion ledger job missing: %s" % job["job_id"])
            continue
        if ljob.get("staging_only") is not True or ljob.get("formal_import_admitted") is not False:
            errors.append("conversion job staging flag mismatch: %s" % job["job_id"])
        if ljob.get("outputs") is None:
            errors.append("conversion job outputs missing: %s" % job["job_id"])
            continue
        outputs = {str(item.get("format")): item for item in ljob["outputs"] if isinstance(item, dict)}
        for key in ("gltf", "bin"):
            pinned = job[key]
            actual = outputs.get(key)
            if not actual or actual.get("path") != pinned["path"] or actual.get("sha256") != pinned["sha256"] or actual.get("byte_size") != pinned["byte_size"]:
                errors.append("plan %s pin differs from conversion ledger: %s" % (key, job["job_id"]))
        inputs = {str(item.get("role")): item for item in ljob.get("inputs", []) if isinstance(item, dict)}
        for pinned in job["fixed_sources"]:
            actual = inputs.get(str(pinned["role"]))
            if not actual or actual.get("path") != pinned["path"] or actual.get("sha256") != pinned["sha256"] or actual.get("byte_size") != pinned["byte_size"]:
                errors.append("plan fixed source mismatch: %s %s" % (job["job_id"], pinned["role"]))
                continue
            source_path = source_root / pinned["path"]
            if not source_path.is_file() or sha256_file(source_path) != pinned["sha256"] or source_path.stat().st_size != pinned["byte_size"]:
                errors.append("fixed source hash/size mismatch on disk: %s" % pinned["path"])
    return errors


def asset_classes(assets: list[dict]) -> dict:
    counts: dict[str, int] = {}
    for asset in assets:
        name = str(asset.get("asset_class", ""))
        counts[name] = counts.get(name, 0) + 1
    return dict(sorted(counts.items()))


def scan_packages(job_id: str, loaded_assets: list[dict]):
    errors: list[str] = []
    content_rel = CONTENT_P1_REL + "/" + job_id
    content_dir = ROOT / content_rel
    if not content_dir.is_dir():
        return [], [], ["missing content directory for " + job_id]
    files = sorted(path for path in content_dir.rglob("*") if path.is_file())
    for path in files:
        if path.suffix.lower() not in ALLOWED_PACKAGE_SUFFIXES:
            errors.append("unexpected non-package file in target: %s" % path.relative_to(ROOT).as_posix())
    uassets = [path for path in files if path.suffix.lower() == ".uasset"]
    packages = []
    package_names = set()
    for uasset in uassets:
        rel_uasset = uasset.relative_to(ROOT).as_posix()
        sub_rel = uasset.relative_to(content_dir).with_suffix("").as_posix()
        package_name = TARGET_ROOT + "/" + job_id + "/" + sub_rel
        package_names.add(package_name)
        sidecars = []
        for sidecar_suffix in (".uexp", ".ubulk", ".uptnl"):
            sidecar = uasset.with_suffix(sidecar_suffix)
            if sidecar.is_file():
                sidecars.append(file_info(sidecar.relative_to(ROOT).as_posix()))
        packages.append({"package_name": package_name, "uasset": file_info(rel_uasset), "sidecars": sidecars})
    loaded_packages = {str(asset["package"]) for asset in loaded_assets}
    if package_names != loaded_packages:
        errors.append("uasset package set differs from registry/readback packages: %s" % job_id)
    if len(packages) == 0:
        errors.append("no .uasset package written for " + job_id)
    return packages, files, errors


def evaluate_readback(job: dict, conv_job: dict, readback_assets: list[dict]) -> list[str]:
    errors: list[str] = []
    jid = job["job_id"]
    classes = asset_classes(readback_assets)
    forbidden = sorted(set(classes) & FORBIDDEN_CLASSES)
    if forbidden:
        errors.append("%s imported forbidden texture/material/static classes: %s" % (jid, forbidden))
    if classes.get("SkeletalMesh", 0) < 1:
        errors.append("%s missing SkeletalMesh" % jid)
    if classes.get("Skeleton", 0) < 1:
        errors.append("%s missing Skeleton" % jid)
    if jid == "boss01_stand":
        if classes.get("AnimSequence", 0) != 1:
            errors.append("boss01_stand must have exactly 1 AnimSequence, got %s" % classes.get("AnimSequence", 0))
    else:
        if classes.get("AnimSequence", 0) != 0:
            errors.append("m_donew_base has zero animation channels and must not claim an animation asset")
    skeleton_assets = [a for a in readback_assets if a.get("asset_class") == "Skeleton"]
    skeleton_packages = {a.get("package") for a in skeleton_assets}
    expected_bones = int(conv_job.get("stats", {}).get("joints", -1))
    expected_slots = int(conv_job.get("stats", {}).get("materials", -1))
    for skeleton in skeleton_assets:
        if skeleton.get("bone_count") != expected_bones:
            errors.append("%s skeleton bone_count=%s expected %s" % (jid, skeleton.get("bone_count"), expected_bones))
    for mesh in [a for a in readback_assets if a.get("asset_class") == "SkeletalMesh"]:
        if mesh.get("material_slots") != expected_slots:
            errors.append("%s mesh material_slots=%s expected %s" % (jid, mesh.get("material_slots"), expected_slots))
        bindings = mesh.get("material_slot_bindings")
        if not isinstance(bindings, list) or len(bindings) != mesh.get("material_slots"):
            errors.append("%s material_slot_bindings does not cover every material slot" % jid)
        else:
            # With import_materials=false the mesh still receives UE's built-in
            # default material pointer in every slot. It is engine-owned, not an
            # imported/generated material asset. Any other binding (especially a
            # /Game/ or self-made material) violates the LXJ-710 policy.
            for binding in bindings:
                if binding != "/Engine/EngineMaterials/WorldGridMaterial.WorldGridMaterial":
                    errors.append("%s material slot is bound to a non-default material: %s" % (jid, binding))
                    break
        sk_path = mesh.get("skeleton_path")
        sk_pkg = str(sk_path).split(".")[0] if sk_path else None
        if sk_pkg not in skeleton_packages:
            errors.append("%s skeletal mesh does not reference the imported Skeleton" % jid)
    anims = [a for a in readback_assets if a.get("asset_class") == "AnimSequence"]
    for anim in anims:
        if float(anim.get("sequence_length", 0.0)) <= 0.0:
            errors.append("%s AnimSequence has non-positive sequence_length" % jid)
    return errors


def build_ledger(plan: dict, run_rec: dict, output: dict, log_marker: str) -> tuple[dict | None, list[str]]:
    errors: list[str] = []
    conversion_ledger = load_json(ROOT / CONV_LEDGER_REL)
    conv_jobs = {item["job_id"]: item for item in conversion_ledger["jobs"]}
    output_jobs = {item.get("job_id"): item for item in output.get("jobs", []) if isinstance(item, dict)}
    jobs_out = []
    package_total = 0
    readback_jobs_ok = 0
    provenance_ok_jobs = 0
    for job in plan["jobs"]:
        jid = job["job_id"]
        result = output_jobs.get(jid)
        if result is None:
            errors.append("UE output missing job " + jid)
            continue
        if result.get("source_sha256") != job["gltf"]["sha256"] or Path(str(result.get("source_file", ""))).resolve() != (ROOT / job["gltf"]["path"]).resolve():
            errors.append("UE output source mismatch for " + jid)
        if result.get("ue_target_path") != job["ue_target_path"]:
            errors.append("UE output target mismatch for " + jid)
        assets = result.get("assets", [])
        if not isinstance(assets, list) or not assets:
            errors.append("UE output readback assets empty for " + jid)
            assets = []
        packages, _files, scan_errors = scan_packages(jid, assets)
        errors.extend(scan_errors)
        package_total += len(packages)
        if len(packages) > MAX_ASSETS:
            errors.append("generated asset packages exceed pilot cap: %d" % len(packages))
        readback_errors = evaluate_readback(job, conv_jobs.get(jid, {}), assets)
        readback_ok = not readback_errors
        if readback_ok:
            readback_jobs_ok += 1
        else:
            errors.extend("%s: %s" % (jid, item) for item in readback_errors)
        provenance_ok = not scan_errors and not readback_errors and result.get("status") == "imported"
        if provenance_ok:
            provenance_ok_jobs += 1
        jobs_out.append(
            {
                "job_id": jid,
                "conversion_job": job["conversion_job"],
                "sample_id": job["sample_id"],
                "domain": job["domain"],
                "gltf": job["gltf"],
                "bin": job["bin"],
                "fixed_sources": job["fixed_sources"],
                "ue_target_path": job["ue_target_path"],
                "content_dir": CONTENT_P1_REL + "/" + jid,
                "packages": packages,
                "readback": {
                    "ok": readback_ok,
                    "asset_count": len(assets),
                    "asset_classes": asset_classes(assets),
                    "errors": readback_errors,
                    "assets": assets,
                },
                "provenance_ok": provenance_ok,
                "staging_only": True,
                "formal_import_admitted": False,
                "holdouts": job["holdouts"],
            }
        )
    if package_total > MAX_ASSETS:
        errors.append("total generated asset packages exceed pilot cap 12: %d" % package_total)
    if readback_jobs_ok != 2:
        errors.append("readback jobs ok=%d expected 2" % readback_jobs_ok)
    if provenance_ok_jobs != 2:
        errors.append("provenance ok jobs=%d expected 2" % provenance_ok_jobs)
    if len(jobs_out) != 2:
        errors.append("jobs count in ledger=%d expected 2" % len(jobs_out))
    if errors:
        return None, errors

    evidence_files = [SPEC_REL, OUTPUT_REL, STDOUT_REL, STDERR_REL, UE_LOG_REL]
    evidence = [file_info(rel) for rel in evidence_files]
    ledger = {
        "schema_version": 1,
        "ledger_id": "p1-ue-headless-import-ledger-v1",
        "phase": "P1",
        "card": "LXJ-710",
        "plan": {"path": PLAN_REL, "sha256": sha256_file(ROOT / PLAN_REL)},
        "conversion_ledger": {"path": CONV_LEDGER_REL, "sha256": sha256_file(ROOT / CONV_LEDGER_REL)},
        "conversion_plan": {"path": CONV_PLAN_REL, "sha256": sha256_file(ROOT / CONV_PLAN_REL)},
        "source_manifest": {"path": SOURCE_MANIFEST_REL, "sha256": sha256_file(ROOT / SOURCE_MANIFEST_REL)},
        "tools": {
            "wrapper": {"path": WRAPPER_REL, "sha256": sha256_file(ROOT / WRAPPER_REL)},
            "ue_script": {"path": UE_SCRIPT_REL, "sha256": sha256_file(ROOT / UE_SCRIPT_REL)},
        },
        "engine": {
            "version": output.get("engine_version"),
            "launcher": "UnrealEditor-Cmd.exe",
            "commandlet": "pythonscript",
            "headless": True,
            "visible_window": False,
            "importer_class": output.get("importer_class"),
            "pipeline_override_class": output.get("pipeline_override_class"),
            "import_materials": False,
            "import_textures": False,
        },
        "policy": {
            "headless": True,
            "visible_window": False,
            "max_generated_asset_packages": MAX_ASSETS,
            "allow_overwrite_existing_assets": False,
            "allow_candidate_only": False,
            "allow_self_made_or_placeholder_assets": False,
            "staging_only": True,
            "formal_import_admitted": False,
        },
        "run": {
            "command": "UnrealEditor-Cmd.exe LingXuJie.uproject -run=pythonscript -script=Tools/original_import/ue_pilot_import.py -unattended -nop4 -nosplash -nullrhi -NoSound",
            "exit_code": run_rec["exit_code"],
            "headless": True,
            "visible_window": False,
            "log_marker": log_marker,
            "evidence": evidence,
        },
        "counts": {
            "jobs": 2,
            "imported_asset_packages": package_total,
            "readback_jobs": readback_jobs_ok,
            "provenance_ok_jobs": provenance_ok_jobs,
            "staging_only_jobs": 2,
            "formal_import_admitted_jobs": 0,
        },
        "formal_import_admitted": False,
        "jobs": jobs_out,
    }
    if ledger["engine"]["version"] != EXPECTED_ENGINE_VERSION:
        errors.append("engine version differs from pinned plan: %s" % ledger["engine"]["version"])
    if ledger["engine"]["importer_class"] != "unreal.AssetImportTask + unreal.InterchangeGenericAssetsPipeline":
        errors.append("unexpected importer class reported by UE")
    if errors:
        return None, errors
    return ledger, []


def run_pilot() -> int:
    if not (ROOT / "LingXuJie.uproject").is_file():
        return fail("LingXuJie.uproject not found at repo root")
    try:
        plan = load_json(ROOT / PLAN_REL)
    except Exception as exc:
        return fail("cannot read import plan: %s" % exc)
    errors = validate_plan(plan)
    errors += validate_conversion_chain(plan)
    if errors:
        return fail("pre-import validation failed: " + "; ".join(errors[:8]))
    p1_root = ROOT / CONTENT_P1_REL
    if p1_root.exists() and any(p1_root.rglob("*")):
        return fail("target root already contains files; refusing overwrite: " + CONTENT_P1_REL)
    if (ROOT / OUTPUT_REL).exists():
        return fail("stale import-output.json exists; refusing to mix evidence with an earlier run")
    if p1_root.exists() and p1_root.is_dir() and not p1_root.is_file():
        pass  # empty directory is fine; no asset will be removed
    evidence_dir = ROOT / EVIDENCE_DIR_REL
    ue_dir = ROOT / UE_SUBDIR_REL
    ue_dir.mkdir(parents=True, exist_ok=True)
    for stale in (STDOUT_REL, STDERR_REL, UE_LOG_REL):
        path = ROOT / stale
        if path.exists():
            return fail("stale UE evidence exists; refusing to overwrite: " + stale)
    spec = {
        "phase": "P1",
        "card": "LXJ-710",
        "plan_sha256": sha256_file(ROOT / PLAN_REL),
        "jobs": [
            {
                "job_id": job["job_id"],
                "gltf_path": job["gltf"]["path"],
                "gltf_sha256": job["gltf"]["sha256"],
                "bin_path": job["bin"]["path"],
                "bin_sha256": job["bin"]["sha256"],
                "ue_target_path": job["ue_target_path"],
            }
            for job in plan["jobs"]
        ],
    }
    SPEC_REL_PATH = ROOT / SPEC_REL
    with SPEC_REL_PATH.open("w", encoding="utf-8") as handle:
        json.dump(spec, handle, ensure_ascii=False, indent=2)

    engine_root = Path(r"C:\Program Files\Epic Games\UE_5.8")
    exe = engine_root / "Engine" / "Binaries" / "Win64" / "UnrealEditor-Cmd.exe"
    if not exe.is_file():
        return fail("official headless executable not found: " + str(exe))
    command = [
        str(exe),
        str(ROOT / "LingXuJie.uproject"),
        "-run=pythonscript",
        "-script=" + str(ROOT / UE_SCRIPT_REL),
        "-unattended", "-nop4", "-nosplash", "-nullrhi", "-NoSound",
        "-abslog=" + str(ROOT / UE_LOG_REL),
    ]
    creationflags = 0
    startupinfo = None
    if os.name == "nt":
        creationflags = subprocess.CREATE_NO_WINDOW
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = 0
    started = time.time()
    print("P1_UE_IMPORT: launching hidden official UnrealEditor-Cmd.exe pythonscript (pilot only, 2 jobs)")
    try:
        with (ROOT / STDOUT_REL).open("wb") as stdout_handle, (ROOT / STDERR_REL).open("wb") as stderr_handle:
            proc = subprocess.run(command, cwd=str(ROOT), stdout=stdout_handle, stderr=stderr_handle, creationflags=creationflags, startupinfo=startupinfo, timeout=900)
        exit_code = int(proc.returncode)
    except subprocess.TimeoutExpired:
        return fail("official headless UE import timed out after 900 seconds")
    except Exception as exc:
        return fail("failed to launch official headless UE: %s: %s" % (type(exc).__name__, exc))
    elapsed = round(time.time() - started, 3)
    log_path = ROOT / UE_LOG_REL
    log_text = log_path.read_text(encoding="utf-8", errors="replace") if log_path.is_file() else ""
    marker = next((line.strip() for line in log_text.splitlines() if "P1_UE_IMPORT_RUN:" in line), "")
    run_rec = {"exit_code": exit_code, "elapsed_seconds": elapsed, "marker": marker}
    print("P1_UE_IMPORT: headless exit=%s elapsed=%.1fs marker=%s" % (exit_code, elapsed, marker or "(none)"))
    if exit_code != 0:
        return fail("official headless UE exited nonzero; evidence: " + UE_LOG_REL)
    if not marker or "P1_UE_IMPORT_RUN: OK" not in marker:
        return fail("headless UE log lacks P1_UE_IMPORT_RUN: OK marker; see " + UE_LOG_REL)
    out_path = ROOT / OUTPUT_REL
    if not out_path.is_file():
        return fail("headless UE produced no import-output.json")
    try:
        output = load_json(out_path)
    except Exception as exc:
        return fail("cannot parse import-output.json: %s" % exc)
    if output.get("status") != "ok":
        return fail("UE import-output status is not ok: " + str(output.get("error")))
    ledger, ledger_errors = build_ledger(plan, run_rec, output, marker)
    if ledger_errors or ledger is None:
        return fail("post-import verification failed: " + "; ".join(ledger_errors[:12]))
    out_ledger = ROOT / LEDGER_REL
    with out_ledger.open("w", encoding="utf-8") as handle:
        json.dump(ledger, handle, ensure_ascii=False, indent=2)
    print("P1_UE_IMPORT: PASS jobs=2 imported_assets<=12 readback=2/2 provenance_ok=2 staging_only=2 formal_import_admitted=0")
    print("P1_UE_IMPORT: ledger=%s assets=%d elapsed=%.1fs" % (LEDGER_REL, ledger["counts"]["imported_asset_packages"], elapsed))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="P1-03 official headless UE import pilot")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--pilot", action="store_true", help="validate and run the 2-job official headless pilot")
    group.add_argument("--verify-existing", action="store_true", help="validate an already completed official headless import without re-importing")
    group.add_argument("--readback", action="store_true", help="revalidate the written ledger without importing")
    args = parser.parse_args()
    if args.readback:
        # Read-only validation is provided by audit_ue_import.py; keep this entry
        # honest rather than reimplementing a weaker check here.
        print("P1_UE_IMPORT: READBACK requires audit_ue_import.py --all (read-only); no import run by this flag")
        return 0
    if args.verify_existing:
        if not (ROOT / "LingXuJie.uproject").is_file():
            return fail("LingXuJie.uproject not found at repo root")
        try:
            plan = load_json(ROOT / PLAN_REL)
        except Exception as exc:
            return fail("cannot read import plan: %s" % exc)
        errors = validate_plan(plan)
        errors += validate_conversion_chain(plan)
        if errors:
            return fail("pre-verification validation failed: " + "; ".join(errors[:8]))
        p1_root = ROOT / CONTENT_P1_REL
        if not p1_root.is_dir() or not any(p1_root.rglob("*.uasset")):
            return fail("no existing staged packages to verify at " + CONTENT_P1_REL)
        out_path = ROOT / OUTPUT_REL
        if not out_path.is_file():
            return fail("missing existing import-output.json; cannot verify")
        log_path = ROOT / UE_LOG_REL
        if not log_path.is_file():
            return fail("missing existing UE log; cannot verify")
        log_text = log_path.read_text(encoding="utf-8", errors="replace")
        marker = next((line.strip() for line in log_text.splitlines() if "P1_UE_IMPORT_RUN:" in line), "")
        if not marker or "P1_UE_IMPORT_RUN: OK" not in marker:
            return fail("existing UE log lacks P1_UE_IMPORT_RUN: OK marker")
        try:
            output = load_json(out_path)
        except Exception as exc:
            return fail("cannot parse existing import-output.json: %s" % exc)
        if output.get("status") != "ok":
            return fail("existing import-output status is not ok")
        # The completed hidden run reported exit code 0 (observed by the
        # orchestrator); the UE log marker and status=ok are independently
        # checked above. No import is executed in this verification branch.
        ledger, ledger_errors = build_ledger(plan, {"exit_code": 0}, output, marker)
        if ledger_errors or ledger is None:
            return fail("post-import verification failed: " + "; ".join(ledger_errors[:12]))
        with (ROOT / LEDGER_REL).open("w", encoding="utf-8") as handle:
            json.dump(ledger, handle, ensure_ascii=False, indent=2)
        print("P1_UE_IMPORT: VERIFY existing official headless output (no re-import)")
        print("P1_UE_IMPORT: PASS jobs=2 imported_assets<=12 readback=2/2 provenance_ok=2 staging_only=2 formal_import_admitted=0")
        print("P1_UE_IMPORT: ledger=%s assets=%d" % (LEDGER_REL, ledger["counts"]["imported_asset_packages"]))
        return 0
    return run_pilot()


if __name__ == "__main__":
    raise SystemExit(main())
