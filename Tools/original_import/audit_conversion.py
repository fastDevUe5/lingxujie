#!/usr/bin/env python
"""Read-only fail-closed audit for LXJ-709 deterministic conversion evidence.

Usage: py Tools/original_import/audit_conversion.py --all
Recomputes source, tool, plan, output and run hashes, checks staging/holdout
policy, and runs 12 negative claim tests against the same validator.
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
PLAN_REL = "Assets/OriginalClient/manifests/conversion-plan.json"
LEDGER_REL = "Assets/OriginalClient/manifests/conversion-ledger.json"
MANIFEST_REL = "Assets/OriginalClient/manifests/source-manifest.json"
EXPORTER_REL = "Tools/export_mod_anim_gltf.py"
WRAPPER_REL = "Tools/original_import/convert.py"
CONVERTED_PREFIX = "Assets/OriginalClient/converted"
STATS_KEYS = ["nodes", "meshes", "primitives", "vertices", "triangles", "materials", "skins", "joints", "animations", "animation_channels"]
BASELINE_STATS = {
    "boss01_stand": {"nodes": 67, "meshes": 1, "primitives": 41, "vertices": 4205, "triangles": 1710, "materials": 41, "skins": 1, "joints": 66, "animations": 1, "animation_channels": 52},
    "m_donew_base": {"nodes": 3, "meshes": 1, "primitives": 7, "vertices": 280, "triangles": 384, "materials": 4, "skins": 1, "joints": 2, "animations": 0, "animation_channels": 0},
}
BASELINE_SAMPLE = {"boss01_stand": "boss01", "m_donew_base": "m_donew"}
BASELINE_DOMAIN = {"boss01_stand": "monster", "m_donew_base": "character"}
BASELINE_BASENAME = {"boss01_stand": "boss01_stand", "m_donew_base": "m_donew"}
BASELINE_DIR = {"boss01_stand": "monster/boss01/boss01_stand", "m_donew_base": "character/m_donew/m_donew_base"}
BASELINE_FLAGS = {
    "boss01_stand": ["deterministic_runs", "staging_only", "formal_import_not_admitted", "animation_present"],
    "m_donew_base": ["deterministic_runs", "staging_only", "formal_import_not_admitted", "anim_zero_tracks_unproven"],
}
TOP_KEYS = ["schema_version", "ledger_id", "phase", "card", "plan", "source_manifest", "exporter", "wrapper", "counts", "formal_import_admitted", "jobs"]
JOB_KEYS = ["job_id", "sample_id", "domain", "output_basename", "output_dir", "inputs", "outputs", "stats", "determinism", "staging_only", "formal_import_admitted", "holdouts", "flags"]
INPUT_KEYS = ["path", "role", "sha256", "byte_size"]
OUTPUT_KEYS = ["format", "path", "sha256", "byte_size", "runs"]
RUN_KEYS = ["run", "sha256", "byte_size"]
DETERMINISM_KEYS = ["run_count", "isolated_run_dirs", "same_output_basename", "gltf_sha256_runs", "bin_sha256_runs", "gltf_byte_size_runs", "bin_byte_size_runs", "identical"]


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def is_sha(value) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def err(errors, condition, message):
    if not condition:
        errors.append(message)


def _plan_shape(plan, errors) -> bool:
    if not isinstance(plan, dict):
        errors.append("plan: not an object")
        return False
    if set(plan) != {"schema_version", "plan_id", "phase", "card", "source_manifest", "exporter", "policy", "jobs"}:
        errors.append("plan: top-level keys are not closed")
        return False
    err(errors, plan["schema_version"] == 1, "plan.schema_version")
    err(errors, plan["plan_id"] == "p1-deterministic-conversion-v1", "plan.plan_id")
    err(errors, plan["phase"] == "P1" and plan["card"] == "LXJ-709", "plan phase/card")
    for key in ("source_manifest", "exporter"):
        block = plan[key]
        if not isinstance(block, dict) or set(block) != {"path", "sha256"}:
            errors.append(f"plan.{key}: fields not closed")
            return False
        err(errors, isinstance(block["path"], str) and block["path"], f"plan.{key}.path")
        err(errors, is_sha(block["sha256"]), f"plan.{key}.sha256")
    policy = plan["policy"]
    policy_expected = {"independent_runs": 2, "same_output_basename": True, "byte_for_byte": True, "reject_candidate_only": True, "holdout_required": True, "staging_only": True, "formal_import_admitted": False}
    err(errors, isinstance(policy, dict) and policy == policy_expected, "plan.policy is not the LXJ-709 policy")
    jobs = plan["jobs"]
    if not isinstance(jobs, list) or len(jobs) != 2:
        errors.append("plan.jobs must have exactly 2 jobs")
        return False
    job_keys = ["job_id", "sample_id", "domain", "inputs", "output_basename", "output_relative_dir", "expected_stats", "staging_only", "formal_import_admitted", "holdouts", "flags"]
    seen = set()
    for i, job in enumerate(jobs):
        if not isinstance(job, dict) or set(job) != set(job_keys):
            errors.append(f"plan.jobs[{i}]: fields not closed")
            return False
        jid = job["job_id"]
        err(errors, jid in BASELINE_STATS and jid not in seen, f"plan.jobs[{i}].job_id unexpected or duplicate: {jid}")
        seen.add(jid)
        err(errors, job["sample_id"] == BASELINE_SAMPLE.get(jid), f"plan.jobs[{i}].sample_id baseline")
        err(errors, job["domain"] == BASELINE_DOMAIN.get(jid), f"plan.jobs[{i}].domain baseline")
        err(errors, job["output_basename"] == BASELINE_BASENAME.get(jid), f"plan.jobs[{i}].output_basename baseline")
        rel = job["output_relative_dir"]
        if not isinstance(rel, str) or not re.fullmatch(r"(monster|character)/[a-z0-9_]+/[a-z0-9_]+", rel):
            errors.append(f"plan.jobs[{i}].output_relative_dir unsafe or unexpected: {rel!r}")
        err(errors, rel == BASELINE_DIR.get(jid), f"plan.jobs[{i}].output_relative_dir baseline")
        err(errors, job["staging_only"] is True, f"plan.jobs[{i}].staging_only")
        err(errors, job["formal_import_admitted"] is False, f"plan.jobs[{i}].formal_import_admitted")
        err(errors, job["expected_stats"] == BASELINE_STATS.get(jid), f"plan.jobs[{i}].expected_stats baseline")
        err(errors, job["flags"] == BASELINE_FLAGS.get(jid), f"plan.jobs[{i}].flags baseline")
        err(errors, isinstance(job["holdouts"], list) and len(job["holdouts"]) >= 1 and all(isinstance(x, str) and x for x in job["holdouts"]), f"plan.jobs[{i}].holdouts must be non-empty")
        inputs = job["inputs"]
        if not isinstance(inputs, list) or len(inputs) != 2 or any(not isinstance(x, dict) or set(x) != {"path", "role"} for x in inputs):
            errors.append(f"plan.jobs[{i}].inputs must be 2 closed path/role objects")
            return False
        err(errors, {x["role"] for x in inputs} == {"mod", "anm"}, f"plan.jobs[{i}].inputs roles")
        err(errors, all(isinstance(x["path"], str) and x["path"] and ".." not in Path(x["path"]).parts and not Path(x["path"]).is_absolute() for x in inputs), f"plan.jobs[{i}].inputs unsafe path")
    return not errors


def audit_bundle(plan, ledger, repo: Path = ROOT, check_plan_hash: bool = True):
    errors = []
    if not _plan_shape(plan, errors):
        return errors
    plan_path = repo / PLAN_REL
    manifest_path = repo / MANIFEST_REL
    exporter_path = repo / EXPORTER_REL
    wrapper_path = repo / WRAPPER_REL
    err(errors, plan["source_manifest"]["path"] == MANIFEST_REL, "plan.source_manifest.path baseline")
    err(errors, plan["exporter"]["path"] == EXPORTER_REL, "plan.exporter.path baseline")
    if not manifest_path.is_file() or not exporter_path.is_file() or not wrapper_path.is_file():
        errors.append("audit inputs missing (manifest/exporter/wrapper)")
        return errors
    manifest_sha = sha256_file(manifest_path)
    exporter_sha = sha256_file(exporter_path)
    err(errors, manifest_sha == plan["source_manifest"]["sha256"], "source manifest hash differs from plan")
    err(errors, exporter_sha == plan["exporter"]["sha256"], "exporter hash differs from plan")
    if not isinstance(ledger, dict) or set(ledger) != set(TOP_KEYS):
        errors.append("ledger: top-level keys are not closed")
        return errors
    err(errors, ledger["schema_version"] == 1 and ledger["ledger_id"] == "p1-deterministic-conversion-ledger-v1" and ledger["phase"] == "P1" and ledger["card"] == "LXJ-709", "ledger identity")
    if not isinstance(ledger["plan"], dict) or set(ledger["plan"]) != {"path", "sha256"}:
        errors.append("ledger.plan fields not closed")
        return errors
    err(errors, ledger["plan"]["path"] == PLAN_REL, "ledger.plan.path baseline")
    if check_plan_hash:
        err(errors, is_sha(ledger["plan"]["sha256"]) and ledger["plan"]["sha256"] == sha256_file(plan_path), "ledger plan hash mismatch")
    if not isinstance(ledger["source_manifest"], dict) or set(ledger["source_manifest"]) != {"path", "sha256"}:
        errors.append("ledger.source_manifest fields not closed")
        return errors
    err(errors, ledger["source_manifest"]["path"] == MANIFEST_REL and ledger["source_manifest"]["sha256"] == manifest_sha, "ledger source_manifest hash/path mismatch")
    if not isinstance(ledger["exporter"], dict) or set(ledger["exporter"]) != {"path", "sha256"}:
        errors.append("ledger.exporter fields not closed")
        return errors
    err(errors, ledger["exporter"]["path"] == EXPORTER_REL and ledger["exporter"]["sha256"] == exporter_sha, "ledger exporter hash/path mismatch")
    if not isinstance(ledger["wrapper"], dict) or set(ledger["wrapper"]) != {"path", "sha256"}:
        errors.append("ledger.wrapper fields not closed")
        return errors
    err(errors, ledger["wrapper"]["path"] == WRAPPER_REL and ledger["wrapper"]["sha256"] == sha256_file(wrapper_path), "ledger wrapper hash mismatch")
    err(errors, ledger.get("formal_import_admitted") is False, "ledger formal_import_admitted must be false")
    expected_counts = {"jobs": 2, "runs_per_job": 2, "outputs": 4, "deterministic_jobs": 2, "staging_only_jobs": 2, "formal_import_admitted_jobs": 0}
    err(errors, ledger.get("counts") == expected_counts, "ledger counts mismatch")
    ledger_jobs = ledger.get("jobs")
    if not isinstance(ledger_jobs, list) or len(ledger_jobs) != 2:
        errors.append("ledger jobs: expected exactly 2 jobs")
        return errors
    ledger_ids = [j.get("job_id") if isinstance(j, dict) else None for j in ledger_jobs]
    err(errors, len(set(ledger_ids)) == 2, "ledger jobs: duplicate or missing job_id")
    err(errors, set(ledger_ids) == set(BASELINE_STATS), "ledger jobs: job set differs from plan baseline")
    manifest = load_json(manifest_path)
    err(errors, manifest.get("manifest_id") == "p1-source-manifest-v1", "source manifest id")
    source_root = Path(manifest.get("source_root", "")).resolve()
    err(errors, source_root.is_dir(), "source_root missing")
    candidate_paths = {c.get("path") for c in manifest.get("candidates_excluded", []) if isinstance(c, dict)}
    plan_jobs = {j["job_id"]: j for j in plan["jobs"]}
    for i, ljob in enumerate(ledger_jobs):
        if not isinstance(ljob, dict) or set(ljob) != set(JOB_KEYS):
            errors.append(f"ledger.jobs[{i}]: fields not closed")
            continue
        jid = ljob["job_id"]
        if jid not in plan_jobs:
            errors.append(f"ledger.jobs[{i}]: unexpected job_id {jid}")
            continue
        pjob = plan_jobs[jid]
        for field in ("sample_id", "domain", "output_basename"):
            err(errors, ljob[field] == pjob[field], f"{jid}: {field} differs from plan")
        expected_dir = CONVERTED_PREFIX + "/" + pjob["output_relative_dir"]
        err(errors, ljob["output_dir"] == expected_dir, f"{jid}: output_dir differs from plan or escapes converted root")
        err(errors, ljob["output_dir"].startswith(CONVERTED_PREFIX + "/") and ".." not in Path(ljob["output_dir"]).parts, f"{jid}: output_dir unsafe")
        err(errors, ljob["staging_only"] is True, f"{jid}: staging_only must be true")
        err(errors, ljob["formal_import_admitted"] is False, f"{jid}: formal_import_admitted must be false")
        err(errors, ljob["holdouts"] == pjob["holdouts"] and isinstance(ljob["holdouts"], list) and len(ljob["holdouts"]) > 0, f"{jid}: holdouts must be non-empty and equal plan")
        err(errors, ljob["flags"] == pjob["flags"], f"{jid}: flags differ from plan")
        if jid == "m_donew_base":
            err(errors, isinstance(ljob["flags"], list) and "anim_zero_tracks_unproven" in ljob["flags"], "m_donew_base: anim_zero_tracks_unproven flag required")
            err(errors, isinstance(ljob["holdouts"], list) and "P1_02_anim_zero_tracks_unproven" in ljob["holdouts"], "m_donew_base: zero animation holdout required")
        # inputs
        lin = ljob["inputs"]
        if not isinstance(lin, list) or len(lin) != 2 or any(not isinstance(x, dict) or set(x) != set(INPUT_KEYS) for x in lin):
            errors.append(f"{jid}: ledger inputs must be 2 closed records")
            lin = []
        lbyrole = {x.get("role"): x for x in lin}
        pbyrole = {x["role"]: x["path"] for x in pjob["inputs"]}
        for role in ("mod", "anm"):
            ppath = pbyrole.get(role)
            if ppath not in candidate_paths:
                pass
            if ppath in candidate_paths:
                errors.append(f"{jid}: candidate_only input refused: {ppath}")
                continue
            sample = next((s for s in manifest.get("samples", []) if s.get("sample_id") == pjob["sample_id"]), None)
            if sample is None:
                errors.append(f"{jid}: sample not in manifest")
                continue
            entry = next((f for f in sample.get("files", []) if f.get("path") == ppath), None)
            if entry is None:
                errors.append(f"{jid}: input not in formal manifest: {ppath}")
                continue
            err(errors, entry.get("role") == role and entry.get("format") == role, f"{jid}: input role/format mismatch in manifest: {ppath}")
            err(errors, entry.get("formal_identity_admitted") is True, f"{jid}: input not formally admitted: {ppath}")
            linput = lbyrole.get(role)
            if linput is None:
                errors.append(f"{jid}: missing ledger input role {role}")
                continue
            err(errors, linput.get("path") == ppath, f"{jid}: input path differs from plan: {ppath}")
            full = (source_root / ppath).resolve()
            if not full.is_file() or source_root not in full.parents:
                errors.append(f"{jid}: formal source missing or escapes root: {ppath}")
                continue
            actual = sha256_file(full)
            err(errors, actual == entry.get("sha256"), f"{jid}: input hash mismatch: {ppath}")
            err(errors, linput.get("sha256") == actual, f"{jid}: ledger input hash mismatch: {ppath}")
            err(errors, linput.get("byte_size") == entry.get("byte_size") == full.stat().st_size, f"{jid}: input byte_size mismatch: {ppath}")
        # outputs
        louts = ljob["outputs"]
        if not isinstance(louts, list) or len(louts) != 2 or any(not isinstance(x, dict) or set(x) != set(OUTPUT_KEYS) for x in louts):
            errors.append(f"{jid}: ledger outputs must be 2 closed records")
            continue
        out_by_fmt = {x.get("format"): x for x in louts}
        err(errors, set(out_by_fmt) == {"gltf", "bin"}, f"{jid}: output formats must be gltf and bin")
        for fmt in ("gltf", "bin"):
            out = out_by_fmt.get(fmt)
            if out is None:
                continue
            expected_path = f"{expected_dir}/{pjob['output_basename']}.{fmt}"
            err(errors, out.get("path") == expected_path, f"{jid}: output path differs from plan: {out.get('path')}")
            full = repo / expected_path
            if not full.is_file():
                errors.append(f"{jid}: output file missing: {expected_path}")
                continue
            actual_sha = sha256_file(full)
            actual_size = full.stat().st_size
            err(errors, out.get("sha256") == actual_sha, f"{jid}: output hash mismatch: {expected_path}")
            err(errors, out.get("byte_size") == actual_size, f"{jid}: output byte_size mismatch: {expected_path}")
            runs = out.get("runs")
            if not isinstance(runs, list) or len(runs) != 2 or any(not isinstance(r, dict) or set(r) != set(RUN_KEYS) for r in runs):
                errors.append(f"{jid}: runs must be 2 closed records for {fmt}")
                continue
            err(errors, [r.get("run") for r in runs] == [1, 2], f"{jid}: run numbers for {fmt}")
            err(errors, runs[0].get("sha256") == runs[1].get("sha256"), f"{jid}: run hashes differ for {fmt}")
            err(errors, runs[0].get("sha256") == actual_sha and runs[1].get("sha256") == actual_sha, f"{jid}: run hash differs from output for {fmt}")
            err(errors, runs[0].get("byte_size") == runs[1].get("byte_size") == actual_size, f"{jid}: run byte_size mismatch for {fmt}")
        det = ljob["determinism"]
        if not isinstance(det, dict) or set(det) != set(DETERMINISM_KEYS):
            errors.append(f"{jid}: determinism fields not closed")
            continue
        err(errors, det.get("run_count") == 2, f"{jid}: determinism run_count")
        expected_iso = [f"Saved/OriginalClient/p1-02/jobs/{jid}/run1", f"Saved/OriginalClient/p1-02/jobs/{jid}/run2"]
        err(errors, det.get("isolated_run_dirs") == expected_iso, f"{jid}: isolated_run_dirs not distinct/expected")
        err(errors, det.get("same_output_basename") == pjob["output_basename"], f"{jid}: determinism basename mismatch")
        err(errors, det.get("identical") is True, f"{jid}: determinism identical must be true")
        for fmt in ("gltf", "bin"):
            out = out_by_fmt.get(fmt)
            if out and isinstance(out.get("runs"), list) and len(out["runs"]) == 2:
                err(errors, det.get(fmt + "_sha256_runs") == [r.get("sha256") for r in out["runs"]], f"{jid}: determinism {fmt} sha runs mismatch")
                err(errors, det.get(fmt + "_byte_size_runs") == [r.get("byte_size") for r in out["runs"]], f"{jid}: determinism {fmt} size runs mismatch")
        # stats
        gltf_path = repo / (expected_dir + "/" + pjob["output_basename"] + ".gltf")
        bin_path = repo / (expected_dir + "/" + pjob["output_basename"] + ".bin")
        if gltf_path.is_file() and bin_path.is_file():
            try:
                gltf = load_json(gltf_path)
                if not isinstance(gltf, dict):
                    raise ValueError("glTF root is not an object")
                stats = gltf_stats(gltf)
                err(errors, stats == BASELINE_STATS[jid], f"{jid}: actual glTF stats differ from baseline: {stats}")
                err(errors, ljob["stats"] == stats, f"{jid}: stats differ from actual glTF: {ljob['stats']}")
                err(errors, ljob["stats"] == pjob["expected_stats"], f"{jid}: stats differ from plan expected")
                buffers = gltf.get("buffers", [])
                err(errors, bool(buffers) and buffers[0].get("uri") == pjob["output_basename"] + ".bin", f"{jid}: glTF buffer URI mismatch")
                err(errors, bool(buffers) and int(buffers[0].get("byteLength", -1)) == bin_path.stat().st_size, f"{jid}: glTF bin byteLength mismatch")
                if jid == "m_donew_base":
                    err(errors, stats["animations"] == 0 and stats["animation_channels"] == 0, "m_donew_base: zero animation tracks must remain unproven (animations/channels must be 0)")
            except Exception as exc:
                errors.append(f"{jid}: glTF stats read failed: {exc}")
        else:
            errors.append(f"{jid}: glTF/bin unavailable for stats recomputation")
    return errors


def gltf_stats(gltf) -> dict:
    meshes = gltf.get("meshes", [])
    accessors = gltf.get("accessors", [])
    animations = gltf.get("animations", [])
    skins = gltf.get("skins", [])
    vertices = 0
    triangles = 0
    for mesh in meshes:
        for prim in mesh.get("primitives", []):
            pos = prim.get("attributes", {}).get("POSITION")
            if isinstance(pos, int) and 0 <= pos < len(accessors):
                vertices += int(accessors[pos].get("count", 0))
            idx = prim.get("indices")
            if isinstance(idx, int) and 0 <= idx < len(accessors):
                triangles += int(accessors[idx].get("count", 0)) // 3
    return {
        "nodes": len(gltf.get("nodes", [])),
        "meshes": len(meshes),
        "primitives": sum(len(m.get("primitives", [])) for m in meshes),
        "vertices": vertices,
        "triangles": triangles,
        "materials": len(gltf.get("materials", [])),
        "skins": len(skins),
        "joints": len(skins[0].get("joints", [])) if skins else 0,
        "animations": len(animations),
        "animation_channels": sum(len(a.get("channels", [])) for a in animations),
    }


def negative_cases(plan, ledger):
    cases = []

    def case(name, variants, expected):
        cases.append((name, variants, expected))

    def variants_one(mutate):
        p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
        mutate(p, l)
        return [(p, l)]

    # 1. source integrity: input hash mismatch and input missing from manifest
    vs = []
    p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
    l["jobs"][0]["inputs"][0]["sha256"] = "0" * 64
    vs.append((p, l, "input hash mismatch"))
    p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
    p["jobs"][0]["inputs"][0]["path"] = "extracted/monster/not_in_formal_manifest.mod"
    vs.append((p, l, "formal manifest"))
    case("input_source_tamper", vs, "manifest")

    # 2. candidate_only input
    p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
    p["jobs"][0]["inputs"][0]["path"] = "extracted/monster/boss_mob01.dds"
    case("candidate_only_input", [(p, l)], "candidate_only")

    # 3. independent run divergence
    p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
    l["jobs"][0]["outputs"][0]["runs"][1]["sha256"] = "0" * 64
    case("run_hash_divergence", [(p, l)], "run hashes differ")

    # 4. output tamper
    p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
    for out in l["jobs"][0]["outputs"]:
        out["sha256"] = "0" * 64
        for run in out["runs"]:
            run["sha256"] = "0" * 64
    case("output_tamper", [(p, l)], "output hash mismatch")

    # 5. stats mismatch
    p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
    l["jobs"][0]["stats"]["vertices"] += 1
    case("stats_mismatch", [(p, l)], "stats")

    # 6. formal admission
    p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
    l["jobs"][0]["formal_import_admitted"] = True
    case("formal_admitted_true", [(p, l)], "formal_import_admitted")

    # 7. staging false
    p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
    l["jobs"][0]["staging_only"] = False
    case("staging_false", [(p, l)], "staging_only")

    # 8. holdouts empty
    p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
    l["jobs"][0]["holdouts"] = []
    case("holdouts_empty", [(p, l)], "holdouts")

    # 9. jobs missing or duplicate
    vs = []
    p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
    l["jobs"] = l["jobs"][:-1]
    vs.append((p, l))
    p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
    l["jobs"].append(copy.deepcopy(l["jobs"][0]))
    vs.append((p, l))
    case("jobs_missing_or_duplicate", vs, "jobs")

    # 10. path escape in plan
    p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
    p["jobs"][0]["output_relative_dir"] = "monster/boss01/../../escape"
    case("output_path_escape", [(p, l)], "output_relative_dir")

    # 11. wrapper hash tamper
    p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
    l["wrapper"]["sha256"] = "0" * 64
    case("wrapper_hash_tamper", [(p, l)], "wrapper")

    # 12. zero animation tracks promoted to proven
    p, l = copy.deepcopy(plan), copy.deepcopy(ledger)
    l["jobs"][1]["flags"] = [x for x in l["jobs"][1]["flags"] if x != "anim_zero_tracks_unproven"]
    case("zero_tracks_claimed_verified", [(p, l)], "anim_zero_tracks_unproven")

    return cases


def run_negative_selftest(plan, ledger, repo=ROOT):
    failures = []
    cases = negative_cases(plan, ledger)
    for name, variants, expected in cases:
        for idx, variant in enumerate(variants):
            if len(variant) == 3:
                p, l, expected_this = variant
            else:
                p, l = variant
                expected_this = expected
            errs = audit_bundle(p, l, repo=repo, check_plan_hash=False)
            if not errs:
                failures.append(f"{name}[{idx}]: mutated claim was accepted")
            elif not any(expected_this in e for e in errs):
                failures.append(f"{name}[{idx}]: expected rule '{expected_this}' did not fire; got {errs[:3]}")
    total = len(cases)
    if failures:
        return total, failures
    return total, []


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Audit LXJ-709 deterministic conversion evidence")
    parser.add_argument("--all", action="store_true", help="run source/output audit plus 12 negative claim tests")
    args = parser.parse_args(argv)
    if not args.all:
        parser.print_usage(sys.stderr)
        return 2
    if not (ROOT / PLAN_REL).is_file() or not (ROOT / LEDGER_REL).is_file():
        print("P1_CONVERSION_AUDIT: FAIL missing plan or ledger", file=sys.stderr)
        return 1
    plan = load_json(ROOT / PLAN_REL)
    ledger = load_json(ROOT / LEDGER_REL)
    total, failures = run_negative_selftest(plan, ledger, ROOT)
    if failures:
        for f in failures:
            print("P1_CONVERSION_AUDIT: SELFTEST FAIL " + f, file=sys.stderr)
        return 1
    print(f"P1_CONVERSION_AUDIT: SELF-TEST {total} false claims rejected")
    errors = audit_bundle(plan, ledger, ROOT, check_plan_hash=True)
    if errors:
        for e in errors:
            print("P1_CONVERSION_AUDIT: FAIL " + e, file=sys.stderr)
        return 1
    counts = ledger["counts"]
    print(f"P1_CONVERSION_AUDIT: PASS jobs={counts['jobs']} outputs={counts['outputs']} deterministic={counts['deterministic_jobs']}/{counts['jobs']} staging_only={counts['staging_only_jobs']} formal_import_admitted={counts['formal_import_admitted_jobs']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
