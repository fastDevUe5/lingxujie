#!/usr/bin/env python
"""LXJ-709 deterministic original-client MOD/ANM -> glTF staging conversion.

Reads Assets/OriginalClient/manifests/conversion-plan.json and the P1-01
source manifest, validates every formal input by hash, runs the existing
export_mod_anim_gltf.py in two isolated directories with the same output
basename, compares glTF and bin bytes, and writes only a verified staging
ledger. It never imports into UE and never writes Content/.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN_PATH = ROOT / "Assets/OriginalClient/manifests/conversion-plan.json"
LEDGER_PATH = ROOT / "Assets/OriginalClient/manifests/conversion-ledger.json"
CONVERTED_ROOT = ROOT / "Assets/OriginalClient/converted"
SCRATCH = ROOT / "Saved/OriginalClient/p1-02"
LOGS = ROOT / "Saved/AgentScratch/p1-02-convert"


class ConversionError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ConversionError(message)


def require_keys(obj, expected, label: str) -> None:
    require(isinstance(obj, dict), f"{label}: expected object")
    require(set(obj) == set(expected), f"{label}: keys {sorted(obj)} != {sorted(expected)}")


def validate_plan_shape(plan) -> None:
    require_keys(plan, ["schema_version", "plan_id", "phase", "card", "source_manifest", "exporter", "policy", "jobs"], "plan")
    require(plan["schema_version"] == 1, "plan.schema_version != 1")
    require(plan["phase"] == "P1" and plan["card"] == "LXJ-709", "plan phase/card mismatch")
    for key in ("source_manifest", "exporter"):
        require_keys(plan[key], ["path", "sha256"], f"plan.{key}")
        require(isinstance(plan[key]["path"], str) and plan[key]["path"], f"plan.{key}.path")
        require(isinstance(plan[key]["sha256"], str) and len(plan[key]["sha256"]) == 64, f"plan.{key}.sha256")
    require_keys(plan["policy"], ["independent_runs", "same_output_basename", "byte_for_byte", "reject_candidate_only", "holdout_required", "staging_only", "formal_import_admitted"], "plan.policy")
    require(plan["policy"] == {
        "independent_runs": 2, "same_output_basename": True, "byte_for_byte": True,
        "reject_candidate_only": True, "holdout_required": True, "staging_only": True,
        "formal_import_admitted": False,
    }, "plan.policy is not the P1-02 fail-closed policy")
    require(isinstance(plan["jobs"], list) and len(plan["jobs"]) == 2, "plan.jobs must contain exactly 2 jobs")
    stats_keys = ["nodes", "meshes", "primitives", "vertices", "triangles", "materials", "skins", "joints", "animations", "animation_channels"]
    job_keys = ["job_id", "sample_id", "domain", "inputs", "output_basename", "output_relative_dir", "expected_stats", "staging_only", "formal_import_admitted", "holdouts", "flags"]
    for job in plan["jobs"]:
        require_keys(job, job_keys, "plan.job")
        require(isinstance(job["job_id"], str) and job["job_id"], "plan.job.job_id")
        require(job["staging_only"] is True, f"{job['job_id']}: staging_only must be true")
        require(job["formal_import_admitted"] is False, f"{job['job_id']}: formal_import_admitted must be false")
        require(isinstance(job["holdouts"], list) and job["holdouts"] and all(isinstance(x, str) and x for x in job["holdouts"]), f"{job['job_id']}: holdouts required")
        require(isinstance(job["flags"], list) and len(job["flags"]) >= 2, f"{job['job_id']}: flags required")
        require_keys(job["expected_stats"], stats_keys, f"{job['job_id']}.expected_stats")
        require(all(isinstance(job["expected_stats"][k], int) and job["expected_stats"][k] >= 0 for k in stats_keys), f"{job['job_id']}: expected_stats must be non-negative integers")
        require(isinstance(job["inputs"], list) and len(job["inputs"]) == 2, f"{job['job_id']}: exactly two inputs required")
        for inp in job["inputs"]:
            require_keys(inp, ["path", "role"], f"{job['job_id']}.input")
            require(inp["role"] in ("mod", "anm"), f"{job['job_id']}: input role")
        require(isinstance(job["output_basename"], str) and job["output_basename"] and "/" not in job["output_basename"] and "\\" not in job["output_basename"], f"{job['job_id']}: bad output basename")
        rel = job["output_relative_dir"]
        require(isinstance(rel, str) and rel, f"{job['job_id']}: output_relative_dir")
        pp = Path(rel)
        require(not pp.is_absolute() and ".." not in pp.parts, f"{job['job_id']}: output_relative_dir escapes")
        require(pp.parts and pp.parts[0] in ("monster", "character"), f"{job['job_id']}: output_relative_dir root")
    require(len({j["job_id"] for j in plan["jobs"]}) == 2, "plan jobs: duplicate job_id")
    require(len({j["sample_id"] for j in plan["jobs"]}) == 2, "plan jobs: duplicate sample_id")


def get_manifest_file(manifest, sample_id: str, path: str, role: str):
    sample = next((s for s in manifest.get("samples", []) if s.get("sample_id") == sample_id), None)
    require(sample is not None, f"{sample_id}: sample not in source manifest")
    candidates = {c.get("path") for c in manifest.get("candidates_excluded", []) if isinstance(c, dict)}
    require(path not in candidates, f"{sample_id}: candidate_only path refused: {path}")
    entry = next((f for f in sample.get("files", []) if f.get("path") == path), None)
    require(entry is not None, f"{sample_id}: input not in formal manifest: {path}")
    require(entry.get("role") == role, f"{sample_id}: role mismatch for {path}: {entry.get('role')} != {role}")
    require(entry.get("format") == role, f"{sample_id}: format mismatch for {path}")
    require(entry.get("formal_identity_admitted") is True, f"{sample_id}: input not formal identity admitted: {path}")
    return sample, entry


def gltf_stats(gltf) -> dict:
    meshes = gltf.get("meshes", [])
    accessors = gltf.get("accessors", [])
    animations = gltf.get("animations", [])
    skins = gltf.get("skins", [])
    primitives = sum(len(m.get("primitives", [])) for m in meshes)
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
    joints = len(skins[0].get("joints", [])) if skins else 0
    return {
        "nodes": len(gltf.get("nodes", [])),
        "meshes": len(meshes),
        "primitives": primitives,
        "vertices": vertices,
        "triangles": triangles,
        "materials": len(gltf.get("materials", [])),
        "skins": len(skins),
        "joints": joints,
        "animations": len(animations),
        "animation_channels": sum(len(a.get("channels", [])) for a in animations),
    }


def validate_output_pair(gltf_path: Path, bin_path: Path, basename: str, expected: dict) -> dict:
    require(gltf_path.is_file(), f"missing glTF output: {gltf_path}")
    require(bin_path.is_file(), f"missing bin output: {bin_path}")
    gltf = load_json(gltf_path)
    require(isinstance(gltf, dict), f"{gltf_path.name}: glTF is not an object")
    buffers = gltf.get("buffers", [])
    require(buffers and buffers[0].get("uri") == basename + ".bin", f"{basename}: glTF buffer URI must be {basename}.bin")
    require(int(buffers[0].get("byteLength", -1)) == bin_path.stat().st_size, f"{basename}: bin byteLength mismatch")
    stats = gltf_stats(gltf)
    require(stats == expected, f"{basename}: stats mismatch {stats} != {expected}")
    return stats


def run_job(job: dict, manifest: dict, source_root: Path) -> dict:
    job_id = job["job_id"]
    sample, entries = None, []
    for inp in job["inputs"]:
        sample, entry = get_manifest_file(manifest, job["sample_id"], inp["path"], inp["role"])
        full = (source_root / inp["path"]).resolve()
        require(source_root in full.parents, f"{job_id}: source path escapes source root: {inp['path']}")
        require(full.is_file(), f"{job_id}: formal source missing: {full}")
        require(full.stat().st_size == entry.get("byte_size"), f"{job_id}: byte_size mismatch: {inp['path']}")
        actual = sha256_file(full)
        require(actual == entry.get("sha256"), f"{job_id}: source hash mismatch: {inp['path']}")
        entries.append((inp, entry, full, actual))
    require(sample is not None, f"{job_id}: no sample resolved")
    require(job["domain"] == sample.get("domain"), f"{job_id}: domain mismatch")
    by_role = {inp["role"]: (inp, entry, full) for inp, entry, full, _ in entries}
    require(set(by_role) == {"mod", "anm"}, f"{job_id}: MOD and ANM inputs required")
    mod_path = by_role["mod"][2]
    anm_path = by_role["anm"][2]

    scratch_job = SCRATCH / "jobs" / job_id
    if scratch_job.exists():
        shutil.rmtree(scratch_job)
    LOGS.mkdir(parents=True, exist_ok=True)
    runs = []
    for run_no in (1, 2):
        run_dir = scratch_job / f"run{run_no}"
        run_dir.mkdir(parents=True, exist_ok=True)
        gltf_path = run_dir / (job["output_basename"] + ".gltf")
        bin_path = run_dir / (job["output_basename"] + ".bin")
        cmd = [sys.executable, str(ROOT / "Tools/export_mod_anim_gltf.py"), str(mod_path), str(anm_path), str(gltf_path)]
        proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
        log_path = LOGS / f"{job_id}-run{run_no}.log"
        log_path.write_text(("CMD: " + " ".join(cmd) + "\nRC: " + str(proc.returncode) + "\nSTDOUT:\n" + proc.stdout + "\nSTDERR:\n" + proc.stderr), encoding="utf-8")
        require(proc.returncode == 0, f"{job_id} run{run_no}: exporter rc={proc.returncode}; see {log_path}")
        stats = validate_output_pair(gltf_path, bin_path, job["output_basename"], job["expected_stats"])
        runs.append({
            "run": run_no,
            "gltf_sha256": sha256_file(gltf_path),
            "bin_sha256": sha256_file(bin_path),
            "gltf_byte_size": gltf_path.stat().st_size,
            "bin_byte_size": bin_path.stat().st_size,
            "stats": stats,
            "gltf_path": gltf_path,
            "bin_path": bin_path,
        })
    require(runs[0]["gltf_sha256"] == runs[1]["gltf_sha256"], f"{job_id}: glTF bytes differ between isolated runs")
    require(runs[0]["bin_sha256"] == runs[1]["bin_sha256"], f"{job_id}: bin bytes differ between isolated runs")
    require(runs[0]["gltf_byte_size"] == runs[1]["gltf_byte_size"] and runs[0]["bin_byte_size"] == runs[1]["bin_byte_size"], f"{job_id}: output sizes differ between isolated runs")
    require(runs[0]["stats"] == runs[1]["stats"], f"{job_id}: output stats differ between isolated runs")

    out_dir = CONVERTED_ROOT / job["output_relative_dir"]
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    final_gltf = out_dir / (job["output_basename"] + ".gltf")
    final_bin = out_dir / (job["output_basename"] + ".bin")
    shutil.copyfile(runs[0]["gltf_path"], final_gltf)
    shutil.copyfile(runs[0]["bin_path"], final_bin)
    require(sha256_file(final_gltf) == runs[0]["gltf_sha256"] and sha256_file(final_bin) == runs[0]["bin_sha256"], f"{job_id}: staging copy hash mismatch")
    rel_dir = out_dir.relative_to(ROOT).as_posix()
    output_records = []
    for fmt, path, sha in (("gltf", final_gltf, runs[0]["gltf_sha256"]), ("bin", final_bin, runs[0]["bin_sha256"])):
        output_records.append({
            "format": fmt,
            "path": path.relative_to(ROOT).as_posix(),
            "sha256": sha,
            "byte_size": path.stat().st_size,
            "runs": [
                {"run": 1, "sha256": runs[0]["gltf_sha256" if fmt == "gltf" else "bin_sha256"], "byte_size": runs[0]["gltf_byte_size" if fmt == "gltf" else "bin_byte_size"]},
                {"run": 2, "sha256": runs[1]["gltf_sha256" if fmt == "gltf" else "bin_sha256"], "byte_size": runs[1]["gltf_byte_size" if fmt == "gltf" else "bin_byte_size"]},
            ],
        })
    return {
        "job_id": job_id,
        "sample_id": job["sample_id"],
        "domain": job["domain"],
        "output_basename": job["output_basename"],
        "output_dir": rel_dir,
        "inputs": [
            {"path": inp["path"], "role": inp["role"], "sha256": actual, "byte_size": entry["byte_size"]}
            for inp, entry, full, actual in entries
        ],
        "outputs": output_records,
        "stats": runs[0]["stats"],
        "determinism": {
            "run_count": 2,
            "isolated_run_dirs": [f"Saved/OriginalClient/p1-02/jobs/{job_id}/run1", f"Saved/OriginalClient/p1-02/jobs/{job_id}/run2"],
            "same_output_basename": job["output_basename"],
            "gltf_sha256_runs": [runs[0]["gltf_sha256"], runs[1]["gltf_sha256"]],
            "bin_sha256_runs": [runs[0]["bin_sha256"], runs[1]["bin_sha256"]],
            "gltf_byte_size_runs": [runs[0]["gltf_byte_size"], runs[1]["gltf_byte_size"]],
            "bin_byte_size_runs": [runs[0]["bin_byte_size"], runs[1]["bin_byte_size"]],
            "identical": True,
        },
        "staging_only": True,
        "formal_import_admitted": False,
        "holdouts": list(job["holdouts"]),
        "flags": list(job["flags"]),
    }


def main() -> int:
    try:
        require(PLAN_PATH.is_file(), f"missing plan: {PLAN_PATH}")
        plan = load_json(PLAN_PATH)
        validate_plan_shape(plan)
        manifest_path = ROOT / plan["source_manifest"]["path"]
        exporter_path = ROOT / plan["exporter"]["path"]
        require(manifest_path.is_file(), f"missing source manifest: {manifest_path}")
        require(exporter_path.is_file(), f"missing exporter: {exporter_path}")
        require(sha256_file(manifest_path) == plan["source_manifest"]["sha256"], "plan source_manifest sha256 does not match actual source-manifest.json")
        require(sha256_file(exporter_path) == plan["exporter"]["sha256"], "plan exporter sha256 does not match actual exporter")
        manifest = load_json(manifest_path)
        require(manifest.get("manifest_id") == "p1-source-manifest-v1", "unexpected source manifest id")
        source_root = Path(manifest["source_root"]).resolve()
        require(source_root.is_dir(), f"source_root missing: {source_root}")
        if LEDGER_PATH.exists():
            LEDGER_PATH.unlink()
        if SCRATCH.exists():
            shutil.rmtree(SCRATCH)
        CONVERTED_ROOT.mkdir(parents=True, exist_ok=True)
        jobs = [run_job(job, manifest, source_root) for job in plan["jobs"]]
        require(len(jobs) == 2, "expected exactly 2 converted jobs")
        wrapper_path = ROOT / "Tools/original_import/convert.py"
        ledger = {
            "schema_version": 1,
            "ledger_id": "p1-deterministic-conversion-ledger-v1",
            "phase": "P1",
            "card": "LXJ-709",
            "plan": {"path": PLAN_PATH.relative_to(ROOT).as_posix(), "sha256": sha256_file(PLAN_PATH)},
            "source_manifest": {"path": plan["source_manifest"]["path"], "sha256": sha256_file(manifest_path)},
            "exporter": {"path": plan["exporter"]["path"], "sha256": sha256_file(exporter_path)},
            "wrapper": {"path": "Tools/original_import/convert.py", "sha256": sha256_file(wrapper_path)},
            "counts": {
                "jobs": len(jobs),
                "runs_per_job": 2,
                "outputs": sum(len(j["outputs"]) for j in jobs),
                "deterministic_jobs": sum(1 for j in jobs if j["determinism"]["identical"] is True),
                "staging_only_jobs": sum(1 for j in jobs if j["staging_only"] is True),
                "formal_import_admitted_jobs": sum(1 for j in jobs if j["formal_import_admitted"] is True),
            },
            "formal_import_admitted": False,
            "jobs": jobs,
        }
        require(ledger["counts"] == {"jobs": 2, "runs_per_job": 2, "outputs": 4, "deterministic_jobs": 2, "staging_only_jobs": 2, "formal_import_admitted_jobs": 0}, "ledger counts unexpected")
        tmp = LEDGER_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, LEDGER_PATH)
        print("P1_CONVERSION: PASS jobs=2 runs=2/2 outputs=4 deterministic=2/2 staging_only=2 formal_import_admitted=0")
        return 0
    except ConversionError as exc:
        print("P1_CONVERSION: FAIL " + str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
