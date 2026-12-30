#!/usr/bin/env python3
"""LXJ-713 (P1-06) stage gate: read-only cross-ledger audit of the P1 chain.

Verifies the whole P1 original-client staging chain end to end:
frozen source manifest -> deterministic conversion -> headless UE import ->
native readback -> holdout/staging/owner gates -> LXJ-696 boss01 regression,
plus the <=12 pilot batch protocol and cross-ledger provenance.

It never imports assets, writes project files, runs the original client or
uses the network. Every failure is fail-closed; --strict requires the exact
P1 acceptance line in Tools/audit_original_import.py --phase P1 --strict.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import audit_conversion
import audit_ue_import
import audit_native_readback
import gates_p1

MANIFEST_REL = "Assets/OriginalClient/manifests/source-manifest.json"
MANIFEST_SCHEMA_REL = "Assets/OriginalClient/manifests/source-manifest.schema.json"
CONV_PLAN_REL = "Assets/OriginalClient/manifests/conversion-plan.json"
CONV_LEDGER_REL = "Assets/OriginalClient/manifests/conversion-ledger.json"
IMPORT_PLAN_REL = "Assets/OriginalClient/manifests/ue-import-plan.json"
IMPORT_LEDGER_REL = "Assets/OriginalClient/manifests/ue-import-ledger.json"
READBACK_LEDGER_REL = "Assets/OriginalClient/manifests/ue-native-readback.json"
GATE_LEDGER_REL = "Assets/OriginalClient/manifests/p1-gate-ledger.json"
STAGE_GATE_REL = "Assets/OriginalClient/manifests/p1-stage-gate.json"
STAGE_GATE_SCHEMA_REL = "Assets/OriginalClient/manifests/p1-stage-gate.schema.json"
LXJ696_LEDGER_REL = "Saved/LXJ696/conversion.json"

PILOT_MAX_PACKAGES = 12
EXPECTED_CONV_COUNTS = {
    "jobs": 2,
    "runs_per_job": 2,
    "outputs": 4,
    "deterministic_jobs": 2,
    "staging_only_jobs": 2,
    "formal_import_admitted_jobs": 0,
}
EXPECTED_IMPORT_COUNTS = {
    "jobs": 2,
    "imported_asset_packages": 7,
    "readback_jobs": 2,
    "provenance_ok_jobs": 2,
    "staging_only_jobs": 2,
    "formal_import_admitted_jobs": 0,
}
EXPECTED_READBACK_COUNTS = {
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
EXPECTED_GATE_COUNTS = {
    "gates": 6,
    "formal_semantics": 9,
    "staging_only": 4,
    "holdout_ac": 3,
    "holdout_not_formal": 13,
    "owner_required": 10,
    "runtime_claims": 0,
    "placeholder_or_self_made_formal": 0,
}
PROVENANCE_KEYS = (
    "conversion_gltf_sha_match",
    "conversion_bin_sha_match",
    "fixed_sources_match_conversion_inputs",
    "fixed_source_files_match_disk",
    "candidate_only_excluded",
    "conversion_ledger_sha_match",
    "source_manifest_sha_match",
    "import_plan_sha_match",
    "import_ledger_sha_match",
)
CANDIDATE_NAME = "boss_mob01.dds"
PLACEHOLDER_STATUS = "importer_default_placeholder_not_original_material"
MIN_NEGATIVE_CASES = 12
EXPECTED_NEGATIVE_CASES = 33


class StageGateError(ValueError):
    pass


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise StageGateError(f"{path}: {exc}")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _err(errors: list, condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)


def load_bundle(repo: Path = ROOT) -> dict:
    return {
        "manifest": load_json(repo / MANIFEST_REL),
        "manifest_schema": load_json(repo / MANIFEST_SCHEMA_REL),
        "conv_plan": load_json(repo / CONV_PLAN_REL),
        "conv_ledger": load_json(repo / CONV_LEDGER_REL),
        "import_plan": load_json(repo / IMPORT_PLAN_REL),
        "import_ledger": load_json(repo / IMPORT_LEDGER_REL),
        "readback": load_json(repo / READBACK_LEDGER_REL),
        "gate_ledger": load_json(repo / GATE_LEDGER_REL),
        "stage_gate": load_json(repo / STAGE_GATE_REL),
        "stage_gate_schema": load_json(repo / STAGE_GATE_SCHEMA_REL),
        "lxj696": load_json(repo / LXJ696_LEDGER_REL),
    }


def _gate_reference():
    docs, hashes = gates_p1.load_inputs()
    recomputed, gate_failures = gates_p1.compute(docs, hashes)
    return recomputed, hashes, gate_failures


def audit_p1(bundle: dict, repo: Path = ROOT, check_files: bool = True, gate_reference=None) -> tuple[dict, list]:
    errors: list[str] = []

    # ── 1. frozen source manifest ────────────────────────────────────────────
    m_facts = None
    try:
        import audit_original_import as aoi
        m_facts = aoi.validate_manifest(
            bundle["manifest"], bundle["manifest_schema"], repo / aoi.CONTRACT_REL
        )
    except Exception as exc:  # fail closed, keep collecting
        errors.append(f"manifest: {exc}")
    if m_facts is not None:
        _err(errors, m_facts["sources"] == 21, f"manifest: verified sources {m_facts['sources']} != 21")
        _err(errors, m_facts["roots"] == 2, f"manifest: roots {m_facts['roots']} != 2")
        _err(errors, m_facts["candidate_only"] == 1, f"manifest: candidate_only {m_facts['candidate_only']} != 1")
        _err(errors, m_facts["unresolved"] == 0, f"manifest: unresolved references {m_facts['unresolved']} != 0")

    # ── 2. deterministic conversion ledger ──────────────────────────────────
    conv = bundle["conv_ledger"]
    try:
        for e in audit_conversion.audit_bundle(bundle["conv_plan"], conv, repo=repo, check_plan_hash=True):
            errors.append(f"conversion: {e}")
    except Exception as exc:
        errors.append(f"conversion: audit failed: {exc}")
    _err(errors, conv.get("formal_import_admitted") is False, "conversion: formal_import_admitted must be false")
    ccounts = conv.get("counts", {})
    for k, v in EXPECTED_CONV_COUNTS.items():
        _err(errors, ccounts.get(k) == v, f"conversion: counts.{k}={ccounts.get(k)!r} expected {v}")
    cjobs = conv.get("jobs", [])
    _err(errors, len(cjobs) == 2, f"conversion: expected 2 jobs, got {len(cjobs)}")
    for job in cjobs:
        jid = job.get("job_id", "?")
        _err(errors, job.get("staging_only") is True, f"conversion[{jid}]: staging_only must be true")
        _err(errors, job.get("formal_import_admitted") is False, f"conversion[{jid}]: formal_import_admitted must be false")
        det = job.get("determinism", {})
        _err(errors, det.get("identical") is True, f"conversion[{jid}]: determinism.identical must be true")
        _err(errors, det.get("run_count") == 2, f"conversion[{jid}]: determinism.run_count must be 2")
        run_dirs = det.get("isolated_run_dirs")
        _err(errors, isinstance(run_dirs, list) and len(run_dirs) == 2 and len(set(run_dirs)) == 2,
             f"conversion[{jid}]: isolated_run_dirs must list 2 distinct run dirs")
        _err(errors, isinstance(det.get("same_output_basename"), str) and det.get("same_output_basename") == job.get("output_basename"),
             f"conversion[{jid}]: same_output_basename must match output_basename")
        for key in ("gltf_sha256_runs", "bin_sha256_runs"):
            runs = det.get(key, [])
            _err(errors, len(runs) == 2 and runs[0] == runs[1], f"conversion[{jid}]: {key} differ across the 2 runs")
        holdouts = job.get("holdouts", [])
        for hid in ("P1_02_staging_only_not_ue_import", "P1_02_material_binding_unproven"):
            _err(errors, hid in holdouts, f"conversion[{jid}]: holdout {hid} missing")
        for inp in job.get("inputs", []):
            _err(errors, CANDIDATE_NAME not in str(inp.get("path", "")), f"conversion[{jid}]: candidate-only dds in inputs")
    md_job = next((j for j in cjobs if j.get("job_id") == "m_donew_base"), None)
    _err(errors, md_job is not None, "conversion: m_donew_base job missing")
    if md_job is not None:
        _err(errors, "anim_zero_tracks_unproven" in md_job.get("flags", []),
             "conversion[m_donew_base]: anim_zero_tracks_unproven flag missing")
        _err(errors, "P1_02_anim_zero_tracks_unproven" in md_job.get("holdouts", []),
             "conversion[m_donew_base]: anim_zero_tracks holdout missing")

    # ── 3. official headless UE import ledger ───────────────────────────────
    imp = bundle["import_ledger"]
    try:
        for e in audit_ue_import.audit_bundle(
            bundle["import_plan"], imp, repo=repo, check_files=check_files, check_plan_hash=True
        ):
            errors.append(f"import: {e}")
    except Exception as exc:
        errors.append(f"import: audit failed: {exc}")
    _err(errors, imp.get("formal_import_admitted") is False, "import: formal_import_admitted must be false")
    icounts = imp.get("counts", {})
    for k, v in EXPECTED_IMPORT_COUNTS.items():
        _err(errors, icounts.get(k) == v, f"import: counts.{k}={icounts.get(k)!r} expected {v}")
    engine = imp.get("engine", {})
    _err(errors, engine.get("headless") is True, "import: engine.headless must be true")
    _err(errors, engine.get("visible_window") is False, "import: engine.visible_window must be false")
    _err(errors, engine.get("commandlet") == "pythonscript", "import: official pythonscript commandlet required")
    _err(errors, str(engine.get("launcher", "")).replace("\\", "/").endswith("UnrealEditor-Cmd.exe"),
         "import: launcher must be UnrealEditor-Cmd.exe")
    ipolicy = imp.get("policy", {})
    _err(errors, ipolicy.get("headless") is True and ipolicy.get("visible_window") is False,
         "import: policy must be headless without visible window")
    _err(errors, ipolicy.get("max_generated_asset_packages") == PILOT_MAX_PACKAGES,
         f"import: policy pilot limit must be {PILOT_MAX_PACKAGES}")
    _err(errors, ipolicy.get("allow_overwrite_existing_assets") is False, "import: overwrite must be forbidden")
    _err(errors, ipolicy.get("allow_candidate_only") is False, "import: candidate-only must be forbidden")
    _err(errors, ipolicy.get("allow_self_made_or_placeholder_assets") is False,
         "import: self-made/placeholder assets must be forbidden")
    _err(errors, ipolicy.get("staging_only") is True and ipolicy.get("formal_import_admitted") is False,
         "import: policy must keep staging_only and forbid formal admission")
    ijobs = imp.get("jobs", [])
    _err(errors, len(ijobs) == 2, f"import: expected 2 jobs, got {len(ijobs)}")
    packages = sum(len(j.get("packages", [])) for j in ijobs)
    _err(errors, packages == icounts.get("imported_asset_packages") == 7,
         f"import: generated package count mismatch ({packages})")
    if packages > PILOT_MAX_PACKAGES:
        errors.append(
            f"import: {packages} generated packages exceed the {PILOT_MAX_PACKAGES}-asset pilot limit; "
            "a full official closed-editor headless batch is required (not present in P1 staging evidence)"
        )
    for job in ijobs:
        jid = job.get("job_id", "?")
        _err(errors, job.get("staging_only") is True, f"import[{jid}]: staging_only must be true")
        _err(errors, job.get("formal_import_admitted") is False, f"import[{jid}]: formal_import_admitted must be false")
        _err(errors, job.get("provenance_ok") is True, f"import[{jid}]: provenance_ok must be true")
        rbs = job.get("readback", {})
        _err(errors, rbs.get("ok") is True and rbs.get("errors") == [], f"import[{jid}]: import readback not clean")
        _err(errors, len(job.get("packages", [])) > 0, f"import[{jid}]: no imported packages")
        for src in job.get("fixed_sources", []):
            _err(errors, CANDIDATE_NAME not in str(src.get("path", "")), f"import[{jid}]: candidate-only dds in fixed sources")

    # ── 4. native UE readback ledger ────────────────────────────────────────
    rb = bundle["readback"]
    try:
        for e in audit_native_readback.audit_ledger(rb, repo=repo, check_files=check_files):
            errors.append(f"readback: {e}")
    except Exception as exc:
        errors.append(f"readback: audit failed: {exc}")
    _err(errors, rb.get("formal_import_admitted") is False, "readback: formal_import_admitted must be false")
    rcounts = rb.get("counts", {})
    for k, v in EXPECTED_READBACK_COUNTS.items():
        _err(errors, rcounts.get(k) == v, f"readback: counts.{k}={rcounts.get(k)!r} expected {v}")
    rpolicy = rb.get("policy", {})
    _err(errors, rpolicy.get("read_only") is True and rpolicy.get("allow_import") is False
         and rpolicy.get("allow_save") is False, "readback: policy must be read-only without import/save")
    _err(errors, rpolicy.get("allow_runtime_claims") is False, "readback: runtime claims must be forbidden")
    _err(errors, rpolicy.get("staging_only") is True and rpolicy.get("formal_import_admitted") is False,
         "readback: policy must keep staging_only and forbid formal admission")
    _err(errors, rpolicy.get("headless") is True and rpolicy.get("visible_window") is False,
         "readback: policy must be headless without visible window")
    _err(errors, rpolicy.get("max_generated_asset_packages") == PILOT_MAX_PACKAGES,
         f"readback: pilot limit must be {PILOT_MAX_PACKAGES}")
    rbjobs = rb.get("jobs", [])
    _err(errors, len(rbjobs) == 2, f"readback: expected 2 jobs, got {len(rbjobs)}")
    rb_assets = sum(len(j.get("asset_identity", [])) for j in rbjobs)
    _err(errors, rb_assets == 7, f"readback: identity entries {rb_assets} != 7")
    _err(errors, rb_assets == packages, "readback: imported asset count does not match import ledger packages")
    for job in rbjobs:
        jid = job.get("job_id", "?")
        _err(errors, job.get("verdict") == "pass", f"readback[{jid}]: verdict must be pass")
        _err(errors, job.get("identity_ok") is True, f"readback[{jid}]: identity_ok must be true")
        _err(errors, job.get("runtime_claims") == 0, f"readback[{jid}]: runtime_claims must be 0")
        _err(errors, rcounts.get("runtime_claims") == 0, f"readback: counts.runtime_claims={rcounts.get('runtime_claims')!r} expected 0")
        prov = job.get("provenance_checked", {})
        _err(errors, prov.get("ok") is True, f"readback[{jid}]: provenance_checked.ok must be true")
        for key in PROVENANCE_KEYS:
            _err(errors, prov.get(key) is True, f"readback[{jid}]: provenance {key} must be true")
        _err(errors, "P1_03_staging_only_not_formal_import" in job.get("holdout", []),
             f"readback[{jid}]: staging holdout missing")
        sm = job.get("slot_mapping", {})
        _err(errors, sm.get("material_binding_status") == PLACEHOLDER_STATUS,
             f"readback[{jid}]: placeholder material binding must be recorded")
        _err(errors, sm.get("original_material_binding_proven") is False,
             f"readback[{jid}]: original material binding must not be claimed")
        for src in job.get("fixed_sources", []):
            _err(errors, CANDIDATE_NAME not in str(src.get("path", "")), f"readback[{jid}]: candidate-only dds in fixed sources")

    # ── 5. holdout / staging / owner / placeholder gates ────────────────────
    gate = bundle["gate_ledger"]
    if gate_reference is None:
        try:
            gate_reference = _gate_reference()
        except Exception as exc:
            gate_reference = None
            errors.append(f"gates: audit failed: {exc}")
    if gate_reference is not None:
        recomputed, hashes, gate_failures = gate_reference
        for f in gate_failures:
            errors.append(f"gates: {f}")
        try:
            for p in gates_p1.validate_ledger(gate, recomputed, hashes):
                errors.append(f"gates: {p}")
        except Exception as exc:
            errors.append(f"gates: audit failed: {exc}")
    _err(errors, gate.get("verdict") == "pass", "gates: verdict must be pass")
    gates_list = gate.get("gates", [])
    _err(errors, len(gates_list) == 6 and all(g.get("verdict") == "pass" for g in gates_list),
         "gates: all 6 gates must pass")
    gcounts = gate.get("counts", {})
    for k, v in EXPECTED_GATE_COUNTS.items():
        _err(errors, gcounts.get(k) == v, f"gates: counts.{k}={gcounts.get(k)!r} expected {v}")
    gf = gate.get("facts", {})
    owner = gf.get("owner", {})
    _err(errors, owner.get("runtime_claims") == 0, "gates: owner runtime claims must be 0")
    _err(errors, owner.get("entries") == 10 and owner.get("owner_decision_pending") == 10,
         "gates: B01-B10 owner decisions must stay pending")
    _err(errors, owner.get("runtime_permitted") is False, "gates: owner runtime must not be permitted")
    co = gf.get("candidate_only", {})
    _err(errors, co.get("formal_identity_admitted") is False and co.get("in_conversion_inputs") == 0
         and co.get("in_import_inputs") == 0 and co.get("in_readback_inputs") == 0,
         "gates: candidate-only must be excluded everywhere and not formally admitted")
    ph = gf.get("placeholder", {})
    _err(errors, ph.get("original_material_binding_proven_jobs") == 0,
         "gates: placeholder original binding must not be proven")
    st = gf.get("staging", {})
    _err(errors, st.get("formal_import_admitted_jobs") == 0, "gates: formal import admitted jobs must be 0")
    zt = gf.get("zero_tracks", {})
    _err(errors, zt.get("m_donew_base") == "anim_zero_tracks_unproven",
         "gates: m_donew zero-track holdout must be preserved")

    # ── 6. LXJ-696 boss01 sample regression ─────────────────────────────────
    lx = bundle["lxj696"]
    conv_boss = next((j for j in cjobs if j.get("job_id") == "boss01_stand"), None)
    _err(errors, conv_boss is not None, "regression: boss01_stand conversion job missing")
    _err(errors, lx.get("deterministic") is True, "regression: LXJ696 conversion.deterministic must be true")
    _err(errors, lx.get("repeat_export_hashes_match") is True,
         "regression: LXJ696 repeat_export_hashes_match must be true")
    _err(errors, lx.get("status") == "PASS", "regression: LXJ696 conversion status must be PASS")
    gltf_path = Path(str(lx.get("gltf", "")))
    bin_path = gltf_path.with_suffix(".bin")
    if conv_boss is not None:
        outs = {o.get("format"): o for o in conv_boss.get("outputs", [])}
        gltf_out = outs.get("gltf", {})
        bin_out = outs.get("bin", {})
        _err(errors, lx.get("sha256") == gltf_out.get("sha256"),
             "regression: LXJ696 gltf sha256 differs from P1-02 converted gltf")
        _err(errors, lx.get("bin_sha256") == bin_out.get("sha256"),
             "regression: LXJ696 bin sha256 differs from P1-02 converted bin")
        _err(errors, lx.get("bytes") == gltf_out.get("byte_size"),
             "regression: LXJ696 gltf size differs from P1-02 converted gltf")
        _err(errors, lx.get("bin_bytes") == bin_out.get("byte_size"),
             "regression: LXJ696 bin size differs from P1-02 converted bin")
    if check_files:
        if gltf_path.is_file():
            _err(errors, sha256_file(gltf_path) == lx.get("sha256"), "regression: LXJ696 gltf file sha256 mismatch")
            _err(errors, gltf_path.stat().st_size == lx.get("bytes"), "regression: LXJ696 gltf file size mismatch")
        else:
            errors.append(f"regression: LXJ696 gltf file missing: {gltf_path}")
        if bin_path.is_file():
            _err(errors, sha256_file(bin_path) == lx.get("bin_sha256"), "regression: LXJ696 bin file sha256 mismatch")
            _err(errors, bin_path.stat().st_size == lx.get("bin_bytes"), "regression: LXJ696 bin file size mismatch")
        else:
            errors.append(f"regression: LXJ696 bin file missing: {bin_path}")

    # ── 7. cross-ledger provenance + isolation ──────────────────────────────
    conv_by_id = {j.get("job_id"): j for j in cjobs}
    imp_by_id = {j.get("job_id"): j for j in ijobs}
    rb_by_id = {j.get("job_id"): j for j in rbjobs}
    _err(errors, set(conv_by_id) == set(imp_by_id) == set(rb_by_id),
         "cross: job id sets differ across conversion/import/readback ledgers")
    for jid in sorted(set(conv_by_id) & set(imp_by_id) & set(rb_by_id)):
        cjob = conv_by_id[jid]
        ijob = imp_by_id[jid]
        rjob = rb_by_id[jid]
        c_out = {o.get("format"): o for o in cjob.get("outputs", [])}
        c_gltf = c_out.get("gltf", {})
        c_bin = c_out.get("bin", {})
        i_gltf = ijob.get("gltf", {})
        i_bin = ijob.get("bin", {})
        r_gltf = rjob.get("gltf", {})
        _err(errors, i_gltf.get("sha256") == c_gltf.get("sha256") == r_gltf.get("sha256"),
             f"cross[{jid}]: gltf sha256 differs between conversion/import/readback")
        _err(errors, i_gltf.get("path") == c_gltf.get("path") == r_gltf.get("path"),
             f"cross[{jid}]: gltf path differs between conversion/import/readback")
        _err(errors, i_bin.get("sha256") == c_bin.get("sha256"),
             f"cross[{jid}]: bin sha256 differs between conversion and import")
        _err(errors, i_bin.get("path") == c_bin.get("path"),
             f"cross[{jid}]: bin path differs between conversion and import")
        c_ins = sorted((i.get("path"), i.get("role"), i.get("sha256"), i.get("byte_size")) for i in cjob.get("inputs", []))
        i_srcs = sorted((s.get("path"), s.get("role"), s.get("sha256"), s.get("byte_size")) for s in ijob.get("fixed_sources", []))
        r_srcs = sorted((s.get("path"), s.get("role"), s.get("sha256"), s.get("byte_size")) for s in rjob.get("fixed_sources", []))
        _err(errors, c_ins == i_srcs == r_srcs,
             f"cross[{jid}]: fixed source list differs between conversion/import/readback")
        _err(errors, ijob.get("ue_target_path") == f"/Game/OriginalClient/P1/{jid}",
             f"cross[{jid}]: ue_target_path must be /Game/OriginalClient/P1/{jid}")
        _err(errors, ijob.get("content_dir") == f"Content/OriginalClient/P1/{jid}",
             f"cross[{jid}]: content_dir must be isolated under Content/OriginalClient/P1/{jid}")
        _err(errors, rjob.get("ue_target_path") == ijob.get("ue_target_path")
             and rjob.get("content_dir") == ijob.get("content_dir"),
             f"cross[{jid}]: readback target differs from import ledger")
        ipkgs = ijob.get("packages", [])
        for p in ipkgs:
            upath = str(p.get("uasset", {}).get("path", ""))
            _err(errors, upath.startswith(f"Content/OriginalClient/P1/{jid}/"),
                 f"cross[{jid}]: package {upath} outside isolated content dir")
        ipkg_hashes = sorted(
            (p.get("uasset", {}).get("path"), p.get("uasset", {}).get("sha256")) for p in ipkgs
        )
        rbefore = rjob.get("imported_package_hashes", {}).get("before", [])
        rafter = rjob.get("imported_package_hashes", {}).get("after", [])
        _err(errors, ipkg_hashes == sorted(
            (p.get("uasset", {}).get("path"), p.get("uasset", {}).get("sha256")) for p in rbefore),
            f"cross[{jid}]: readback 'before' package hashes differ from import ledger packages")
        if rafter:
            _err(errors, ipkg_hashes == sorted(
                (p.get("uasset", {}).get("path"), p.get("uasset", {}).get("sha256")) for p in rafter),
                f"cross[{jid}]: readback 'after' package hashes differ from import ledger packages")

    # ── 8. formal-admission / placeholder accounting (fail closed) ──────────
    formal_flags = 0
    for ledger in (conv, imp, rb):
        formal_flags += int(ledger.get("formal_import_admitted") is True)
    for group in (cjobs, ijobs, rbjobs):
        formal_flags += sum(1 for job in group if job.get("formal_import_admitted") is True)
    unproven_formal_assets = formal_flags
    placeholder_refs = int(ph.get("original_material_binding_proven_jobs", 0) or 0)
    for job in rbjobs:
        if job.get("slot_mapping", {}).get("original_material_binding_proven") is True:
            placeholder_refs += 1
    _err(errors, placeholder_refs == 0, f"placeholder bindings counted as original: {placeholder_refs}")

    deterministic_jobs = sum(
        1 for j in cjobs
        if j.get("determinism", {}).get("identical") is True
        and j.get("determinism", {}).get("run_count") == 2
    )
    # ── 9. LXJ-713 stage gate record (batch protocol + boss01 regression) ──
    sg = bundle.get("stage_gate", {})
    _err(errors, sg.get("stage") == "P1" and sg.get("task") == "LXJ-713",
         "stage_gate: stage/task must be P1/LXJ-713")
    sp = sg.get("policy", {})
    _err(errors, sp.get("staging_only") is True, "stage_gate: staging_only must be true")
    _err(errors, sp.get("formal_import_admitted") is False, "stage_gate: formal_import_admitted must be false")
    _err(errors, sp.get("network_used") is False, "stage_gate: network_used must be false")
    _err(errors, sp.get("original_client_run") is False, "stage_gate: original_client_run must be false")
    _err(errors, sp.get("gui_editor_used") is False, "stage_gate: gui_editor_used must be false")
    _err(errors, sp.get("self_made_or_placeholder_assets_admitted") is False,
         "stage_gate: self_made_or_placeholder_assets_admitted must be false")
    bp = sg.get("batch_protocol", {})
    _err(errors, bp.get("threshold") == PILOT_MAX_PACKAGES,
         f"stage_gate: batch_protocol threshold must be {PILOT_MAX_PACKAGES}")
    _err(errors, bp.get("max_generated_asset_packages") == PILOT_MAX_PACKAGES,
         f"stage_gate: batch_protocol max_generated_asset_packages must be {PILOT_MAX_PACKAGES}")
    _err(errors, bp.get("pilot_jobs") == len(ijobs), "stage_gate: batch_protocol pilot_jobs mismatch")
    _err(errors, bp.get("pilot_packages") == packages, "stage_gate: batch_protocol pilot_packages mismatch")
    _err(errors, bp.get("full_run_triggered") is False,
         "stage_gate: batch_protocol full_run_triggered must stay false for 7 packages")
    _err(errors, bp.get("editor_gui_batch_save") is False,
         "stage_gate: batch_protocol editor GUI batch save must remain forbidden")
    _err(errors, bp.get("headless_cmd") is True, "stage_gate: batch_protocol headless_cmd must be true")
    br = sg.get("boss01_regression", {})
    _err(errors, br.get("status") == "PASS", "stage_gate[boss01_regression]: status must be PASS")
    _err(errors, br.get("deterministic") is True, "stage_gate[boss01_regression]: deterministic must be true")
    _err(errors, br.get("repeat_export_hashes_match") is True,
         "stage_gate[boss01_regression]: repeat_export_hashes_match must be true")
    _err(errors, br.get("gltf_sha256") == lx.get("sha256"),
         "stage_gate[boss01_regression]: gltf sha mismatch")
    _err(errors, br.get("bin_sha256") == lx.get("bin_sha256"),
         "stage_gate[boss01_regression]: bin sha mismatch")
    _err(errors, br.get("gltf_bytes") == lx.get("bytes"),
         "stage_gate[boss01_regression]: gltf bytes mismatch")
    _err(errors, br.get("bin_bytes") == lx.get("bin_bytes"),
         "stage_gate[boss01_regression]: bin bytes mismatch")
    _err(errors, br.get("bones") == lx.get("joints"),
         "stage_gate[boss01_regression]: bones mismatch")
    _err(errors, br.get("mesh_blocks") == lx.get("mesh_blocks"),
         "stage_gate[boss01_regression]: mesh_blocks mismatch")
    _err(errors, br.get("primitives") == lx.get("primitives"),
         "stage_gate[boss01_regression]: primitives mismatch")
    _err(errors, br.get("verts") == lx.get("verts"), "stage_gate[boss01_regression]: verts mismatch")
    _err(errors, br.get("tris") == lx.get("tris"), "stage_gate[boss01_regression]: tris mismatch")
    _err(errors, br.get("materials") == lx.get("materials"),
         "stage_gate[boss01_regression]: materials mismatch")
    _err(errors, br.get("animation") == lx.get("animation_name"),
         "stage_gate[boss01_regression]: animation mismatch")
    _err(errors, br.get("channels") == lx.get("channels"),
         "stage_gate[boss01_regression]: channels mismatch")
    _err(errors, br.get("targets") == lx.get("target_nodes"),
         "stage_gate[boss01_regression]: targets mismatch")
    _err(errors, br.get("duration_s") == lx.get("duration_s"),
         "stage_gate[boss01_regression]: duration mismatch")
    _err(errors, br.get("matches_p1_02_converted") is True,
         "stage_gate[boss01_regression]: matches_p1_02_converted must be true")
    sgg = sg.get("stage_gate", {})
    _err(errors, sgg.get("verdict") == "pass", "stage_gate: verdict must be pass")
    _err(errors, sgg.get("sources") == (m_facts["sources"] if m_facts else None),
         "stage_gate: sources mismatch")
    _err(errors, sgg.get("roots") == (m_facts["roots"] if m_facts else None),
         "stage_gate: roots mismatch")
    _err(errors, sgg.get("candidate_only") == (m_facts["candidate_only"] if m_facts else None),
         "stage_gate: candidate_only mismatch")
    _err(errors, sgg.get("unresolved") == (m_facts["unresolved"] if m_facts else None),
         "stage_gate: unresolved mismatch")
    _err(errors, sgg.get("imported") == packages, "stage_gate: imported mismatch")
    _err(errors, sgg.get("deterministic") == f"{deterministic_jobs}/{len(cjobs)}",
         "stage_gate: deterministic mismatch")
    _err(errors, sgg.get("unproven_formal_assets") == unproven_formal_assets,
         "stage_gate: unproven_formal_assets mismatch")
    _err(errors, sgg.get("placeholder_refs") == placeholder_refs,
         "stage_gate: placeholder_refs mismatch")
    _err(errors, sgg.get("negative_selftest_cases") == EXPECTED_NEGATIVE_CASES,
         f"stage_gate: negative_selftest_cases must be {EXPECTED_NEGATIVE_CASES}")
    sh = sg.get("holdouts", {})
    for hid in ("A09", "A11", "C04"):
        _err(errors, sh.get(hid) == "blocked_with_explicit_holdout",
             f"stage_gate: holdout {hid} must stay blocked_with_explicit_holdout")
    _err(errors, sh.get("m_donew_zero_tracks") == "anim_zero_tracks_unproven",
         "stage_gate: m_donew zero-track holdout must be preserved")
    _err(errors, sh.get("boss01_runtime_unproven") is True,
         "stage_gate: boss01 runtime must stay unproven")
    so = sg.get("owner", {})
    _err(errors, so.get("count") == 10 and so.get("status") == "needs_owner_non_blocking"
         and so.get("runtime_claims") == 0,
         "stage_gate: B01-B10 owner decisions must stay pending/non-blocking with 0 runtime claims")
    facts = {
        "sources": m_facts["sources"] if m_facts else None,
        "roots": m_facts["roots"] if m_facts else None,
        "candidate_only": m_facts["candidate_only"] if m_facts else None,
        "unresolved": m_facts["unresolved"] if m_facts else None,
        "imported": packages,
        "imported_assets": rb_assets,
        "deterministic_jobs": deterministic_jobs,
        "total_jobs": len(cjobs),
        "deterministic": f"{deterministic_jobs}/{len(cjobs)}",
        "unproven_formal_assets": unproven_formal_assets,
        "placeholder_refs": placeholder_refs,
        "pilot_limit": PILOT_MAX_PACKAGES,
        "gates_passed": sum(1 for g in gates_list if g.get("verdict") == "pass"),
        "boss01_regression": "pass" if (lx.get("deterministic") is True and lx.get("status") == "PASS") else "fail",
    }
    return facts, errors


def _negative_cases():
    def find_job(ledger_key, job_id):
        return lambda b: next(j for j in b[ledger_key]["jobs"] if j.get("job_id") == job_id)

    return [
        # manifest promotions
        ("manifest candidate admitted", lambda b: b["manifest"]["candidates_excluded"][0].__setitem__("formal_identity_admitted", True), "manifest: "),
        ("manifest source count tampered", lambda b: b["manifest"]["counts"].__setitem__("verified_source_files", 20), "manifest: "),
        # conversion claims
        ("candidate dds added to conversion inputs", lambda b: b["conv_ledger"]["jobs"][0]["inputs"].append(
            {"path": "extracted/monster/boss_mob01.dds", "role": "mod", "sha256": "0" * 64, "byte_size": 1}
        ), "candidate-only dds in inputs"),
        ("conversion determinism broken", lambda b: b["conv_ledger"]["jobs"][0]["determinism"]["gltf_sha256_runs"].__setitem__(1, "0" * 64),
         "gltf_sha256_runs differ across the 2 runs"),
        ("conversion staging_only cleared", lambda b: b["conv_ledger"]["jobs"][0].__setitem__("staging_only", False),
         "staging_only must be true"),
        ("conversion job formal admitted", lambda b: b["conv_ledger"]["jobs"][0].__setitem__("formal_import_admitted", True),
         "formal_import_admitted must be false"),
        ("conversion top formal admitted", lambda b: b["conv_ledger"].__setitem__("formal_import_admitted", True),
         "conversion: formal_import_admitted must be false"),
        ("zero-track holdout dropped", lambda b: next(j for j in b["conv_ledger"]["jobs"] if j["job_id"] == "m_donew_base").__setitem__("holdouts", []),
         "anim_zero_tracks holdout missing"),
        # import claims
        ("import package count tampered", lambda b: b["import_ledger"]["counts"].__setitem__("imported_asset_packages", 13),
         "counts.imported_asset_packages"),
        ("import pilot over 12 packages", lambda b: (
            b["import_ledger"]["jobs"][0]["packages"].extend(
                [copy.deepcopy(b["import_ledger"]["jobs"][0]["packages"][0]) for _ in range(9)]
            ),
            b["import_ledger"]["counts"].__setitem__("imported_asset_packages", 16),
        ), f"exceed the {PILOT_MAX_PACKAGES}-asset pilot limit"),
        ("import headless disabled", lambda b: b["import_ledger"]["engine"].__setitem__("headless", False),
         "engine.headless must be true"),
        ("import visible window", lambda b: b["import_ledger"]["policy"].__setitem__("visible_window", True),
         "policy must be headless"),
        ("import overwrite allowed", lambda b: b["import_ledger"]["policy"].__setitem__("allow_overwrite_existing_assets", True),
         "overwrite must be forbidden"),
        ("import job formal admitted", lambda b: b["import_ledger"]["jobs"][0].__setitem__("formal_import_admitted", True),
         "formal_import_admitted must be false"),
        ("import job provenance broken", lambda b: b["import_ledger"]["jobs"][0].__setitem__("provenance_ok", False),
         "provenance_ok must be true"),
        # readback claims
        ("readback identity failed", lambda b: b["readback"]["jobs"][0].__setitem__("identity_ok", False),
         "identity_ok must be true"),
        ("readback runtime claims raised", lambda b: (
            b["readback"]["counts"].__setitem__("runtime_claims", 3),
            b["readback"]["jobs"][0].__setitem__("runtime_claims", 3),
        ), "runtime_claims must be 0"),
        ("readback placeholder counted original",
         lambda b: b["readback"]["jobs"][0]["slot_mapping"].__setitem__("original_material_binding_proven", True),
         "original material binding must not be claimed"),
        ("readback save allowed", lambda b: b["readback"]["policy"].__setitem__("allow_save", True),
         "readback: policy must be read-only"),
        # gate ledger claims
        ("gate verdict flipped", lambda b: b["gate_ledger"]["gates"][0].__setitem__("verdict", "fail"),
         "gates: all 6 gates must pass"),
        ("gate holdout A09 promoted", lambda b: b["gate_ledger"]["facts"]["holdout"]["A09"].__setitem__("disposition", "formal"),
         "gates: "),
        ("gate owner pending cleared", lambda b: b["gate_ledger"]["facts"]["owner"].__setitem__("owner_decision_pending", 0),
         "gates: "),
        # regression / cross-ledger provenance
        ("regression deterministic false", lambda b: b["lxj696"].__setitem__("deterministic", False),
         "regression: LXJ696 conversion.deterministic must be true"),
        ("regression sha mismatch", lambda b: b["lxj696"].__setitem__("sha256", "0" * 64),
         "regression: LXJ696 gltf sha256 differs"),
        ("cross-ledger gltf sha drift", lambda b: b["import_ledger"]["jobs"][0]["gltf"].__setitem__("sha256", "0" * 64),
         "cross[boss01_stand]: gltf sha256 differs"),
        ("cross-ledger fixed sources drift", lambda b: b["import_ledger"]["jobs"][0]["fixed_sources"].pop(),
         "fixed source list differs"),
        # stage gate record claims (LXJ-713)
        ("batch threshold lowered", lambda b: b["stage_gate"]["batch_protocol"].__setitem__("threshold", 11),
         "stage_gate: batch_protocol threshold must be 12"),
        ("batch full run claimed without trigger",
         lambda b: b["stage_gate"]["batch_protocol"].__setitem__("full_run_triggered", True),
         "stage_gate: batch_protocol full_run_triggered must stay false"),
        ("batch GUI save claimed",
         lambda b: b["stage_gate"]["batch_protocol"].__setitem__("editor_gui_batch_save", True),
         "stage_gate: batch_protocol editor GUI batch save must remain forbidden"),
        ("stage gate boss01 deterministic false",
         lambda b: b["stage_gate"]["boss01_regression"].__setitem__("deterministic", False),
         "stage_gate[boss01_regression]: deterministic must be true"),
        ("stage gate policy formal admitted",
         lambda b: b["stage_gate"]["policy"].__setitem__("formal_import_admitted", True),
         "stage_gate: formal_import_admitted must be false"),
        ("stage gate self-made asset admitted",
         lambda b: b["stage_gate"]["policy"].__setitem__("self_made_or_placeholder_assets_admitted", True),
         "stage_gate: self_made_or_placeholder_assets_admitted must be false"),
        ("stage gate pilot packages inflated",
         lambda b: b["stage_gate"]["batch_protocol"].__setitem__("pilot_packages", 12),
         "stage_gate: batch_protocol pilot_packages mismatch"),
    ]


def run_negative_selftest(bundle: dict, repo: Path = ROOT, gate_reference=None) -> tuple[int, list]:
    cases = _negative_cases()
    if len(cases) < MIN_NEGATIVE_CASES:
        return len(cases), [f"too few negative cases: {len(cases)} < {MIN_NEGATIVE_CASES}"]
    if len(cases) != EXPECTED_NEGATIVE_CASES:
        return len(cases), [f"negative case count {len(cases)} != expected {EXPECTED_NEGATIVE_CASES}"]
    if gate_reference is None:
        try:
            gate_reference = _gate_reference()
        except Exception as exc:
            return len(cases), [f"cannot build gate reference: {exc}"]
    failures: list[str] = []
    for label, mutate, expected in cases:
        candidate = copy.deepcopy(bundle)
        try:
            mutate(candidate)
        except Exception as exc:
            failures.append(f"{label}: mutation failed: {exc}")
            continue
        errs, _ = None, None
        try:
            _, errs = audit_p1(candidate, repo=repo, check_files=False, gate_reference=gate_reference)
        except Exception as exc:
            failures.append(f"{label}: audit raised unexpectedly: {exc}")
            continue
        if not errs:
            failures.append(f"{label}: mutated claim was accepted")
        elif not any(expected in e for e in errs):
            failures.append(f"{label}: expected rule '{expected}' did not fire; got {errs[:3]}")
    return len(cases), failures


def run(repo: Path = ROOT, manifest: dict | None = None, manifest_schema: dict | None = None) -> tuple[dict, list, int, list]:
    bundle = load_bundle(repo)
    if manifest is not None:
        bundle["manifest"] = manifest
    if manifest_schema is not None:
        bundle["manifest_schema"] = manifest_schema
    try:
        gate_reference = _gate_reference()
    except Exception as exc:
        gate_reference = None
        gate_build_error = str(exc)
    else:
        gate_build_error = None
    facts, errors = audit_p1(bundle, repo=repo, check_files=True, gate_reference=gate_reference)
    if gate_build_error is not None:
        errors.append(f"gates: audit failed: {gate_build_error}")
    total, selftest_failures = run_negative_selftest(bundle, repo=repo, gate_reference=gate_reference)
    return facts, errors, total, selftest_failures


def summary_line(facts: dict) -> str:
    return (
        f"ORIGINAL_IMPORT_P1: PASS sources={facts['sources']} imported={facts['imported']} "
        f"deterministic={facts['deterministic']} unproven_formal_assets={facts['unproven_formal_assets']} "
        f"placeholder_refs={facts['placeholder_refs']}"
    )
