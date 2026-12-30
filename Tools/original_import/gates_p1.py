#!/usr/bin/env python3
"""P1-05 holdout / staging / owner gates (LXJ-712).

Read-only machine gate over the P1 entry contract
(Docs/recon/p1-entry-list.json), the recon contract/owner ledgers and the four
P1 asset ledgers.  No Unreal editor, no import, no save, no asset writes.
Deterministic output: no timestamps, fixed key order, LF newlines.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER_REL = "Assets/OriginalClient/manifests/p1-gate-ledger.json"
SCHEMA_REL = "Assets/OriginalClient/manifests/p1-gate-ledger.schema.json"

INPUTS = (
    ("p1_entry_list", "Docs/recon/p1-entry-list.json"),
    ("p0_stage_acceptance", "Docs/recon/p0-stage-acceptance.json"),
    ("b_needs_owner", "Docs/recon/b-needs-owner.json"),
    ("hfl_contracts", "Docs/recon/hfl-material-consumer-contracts.json"),
    ("ui_contracts", "Docs/recon/ui-tree-contracts.json"),
    ("bin_audio_contracts", "Docs/recon/bin-staging-audio-contracts.json"),
    ("geometry_skinning_contracts", "Docs/recon/geometry-skinning-contracts.json"),
    ("source_manifest", "Assets/OriginalClient/manifests/source-manifest.json"),
    ("conversion_ledger", "Assets/OriginalClient/manifests/conversion-ledger.json"),
    ("ue_import_ledger", "Assets/OriginalClient/manifests/ue-import-ledger.json"),
    ("ue_readback_ledger", "Assets/OriginalClient/manifests/ue-native-readback.json"),
)

ALLOWED_FORMAL = ["C01", "A01", "A02", "A04", "A05", "A06", "A07", "A08", "A10"]
STAGING_ONLY = ["C02", "C03", "A03", "A12"]
EXCLUDED = ["A03"]
AC_HOLDOUT = ["A09", "A11", "C04"]
OWNER_REQUIRED = ["B%02d" % i for i in range(1, 11)]
HOLDOUT_NOT_FORMAL = AC_HOLDOUT + OWNER_REQUIRED
CANDIDATE_PATH = "extracted/monster/boss_mob01.dds"
PLACEHOLDER_BINDING_STATUS = "importer_default_placeholder_not_original_material"
LEDGER_ID = "p1-holdout-staging-owner-gates-v1"

TOP_KEYS = (
    "schema_version", "ledger_id", "phase", "card", "task", "policy",
    "inputs", "gates", "items", "facts", "counts", "verdict",
)
GATE_KEYS = ("id", "title", "verdict", "checks")
INPUT_KEYS = ("key", "path", "sha256")
GATE_IDS = (
    "formal_allowed_set_fixed",
    "holdout_fail_closed",
    "staging_only_preserved",
    "owner_b_needs_owner",
    "placeholder_or_self_made_not_formal",
    "zero_track_unproven_preserved",
)
POLICY = {
    "read_only": True,
    "formal_semantics": ALLOWED_FORMAL,
    "staging_only": STAGING_ONLY,
    "excluded_semantics": EXCLUDED,
    "holdout_not_formal": HOLDOUT_NOT_FORMAL,
    "owner_required": OWNER_REQUIRED,
    "runtime_admitted_requires_owner_approval": True,
    "placeholder_or_self_made_counts_as_original": False,
    "candidate_only_formal": False,
}
HEX = set("0123456789abcdef")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load_inputs():
    docs = {}
    hashes = {}
    for key, rel in INPUTS:
        path = ROOT / rel
        if not path.is_file():
            raise SystemExit("P1_GATES: FAIL missing input %s" % rel)
        docs[key] = json.loads(path.read_text(encoding="utf-8"))
        hashes[rel] = sha256_file(path)
    return docs, hashes


def _is_sha(value) -> bool:
    return isinstance(value, str) and len(value) == 64 and all(c in HEX for c in value)


def _candidate_occurrences(jobs) -> int:
    return json.dumps(jobs, ensure_ascii=False).count("boss_mob01")


def compute(docs, hashes):
    entry = docs["p1_entry_list"]
    p0 = docs["p0_stage_acceptance"]
    b = docs["b_needs_owner"]
    hfl = docs["hfl_contracts"]
    ui = docs["ui_contracts"]
    bin_c = docs["bin_audio_contracts"]["contracts"]
    geo = docs["geometry_skinning_contracts"]["contracts"]
    manifest = docs["source_manifest"]
    conv = docs["conversion_ledger"]
    imp = docs["ue_import_ledger"]
    rb = docs["ue_readback_ledger"]

    p0_items = {it["id"]: it for it in p0.get("items", [])}
    failures = {gid: [] for gid in GATE_IDS}
    checks = {gid: 0 for gid in GATE_IDS}

    def check(gid, ok, message):
        checks[gid] += 1
        if not ok:
            failures[gid].append(message)
        return bool(ok)

    # ---- G1 formal allowed set fixed -------------------------------------
    g1 = "formal_allowed_set_fixed"
    check(g1, entry.get("stage") == "P1", "entry stage is not P1")
    check(g1, entry.get("allowed_formal_semantics") == ALLOWED_FORMAL,
          "allowed_formal_semantics differs from fixed set")
    check(g1, entry.get("staging_only") == STAGING_ONLY, "staging_only differs from fixed set")
    check(g1, entry.get("holdout_not_formal") == HOLDOUT_NOT_FORMAL,
          "holdout_not_formal differs from fixed set")
    check(g1, entry.get("excluded_semantics") == EXCLUDED, "excluded_semantics differs from fixed set")
    check(g1, entry.get("owner_required") == OWNER_REQUIRED, "owner_required differs from fixed set")
    overlap = (set(ALLOWED_FORMAL) & (set(STAGING_ONLY) | set(HOLDOUT_NOT_FORMAL) | set(EXCLUDED)))
    check(g1, not overlap, "formal set overlaps staging/holdout/excluded: %s" % sorted(overlap))
    covered = set(ALLOWED_FORMAL) | set(STAGING_ONLY) | set(HOLDOUT_NOT_FORMAL)
    check(g1, covered == set(p0_items), "formal+staging+holdout does not partition p0 items")
    check(g1, not (set(OWNER_REQUIRED) - set(HOLDOUT_NOT_FORMAL)), "owner items not inside holdout set")

    # ---- G2 holdout fail-closed -----------------------------------------
    g2 = "holdout_fail_closed"
    holdout_facts = {}
    pipeline_runtime = {
        "A09": bool(hfl.get("runtime_admitted", True)),
        "A11": bool(ui.get("runtime_admitted", True)),
        "C04": bool(
            geo["C04"].get("runtime_camera_proven")
            or geo["C04"].get("runtime_height_proven")
            or geo["C04"].get("runtime_scale_unit_proven")
            or not geo["C04"].get("runtime_camera_height_scale_blocked")
        ),
    }
    for hid in AC_HOLDOUT:
        item = p0_items.get(hid, {})
        holdout_facts[hid] = {
            "static_status": item.get("static_status"),
            "disposition": item.get("disposition"),
            "holdout_count": len(item.get("remaining_holdouts") or []),
            "runtime_admitted": pipeline_runtime[hid],
        }
        check(g2, item.get("disposition") == "blocked_with_explicit_holdout",
              "holdout %s disposition is not blocked_with_explicit_holdout" % hid)
        check(g2, item.get("static_status") in ("hypothesis_only", "partial", "blocked"),
              "holdout %s static_status is not fail-closed" % hid)
        check(g2, len(item.get("remaining_holdouts") or []) > 0,
              "holdout %s has empty remaining_holdouts" % hid)
        check(g2, pipeline_runtime[hid] is False, "holdout %s runtime_admitted is not false" % hid)
        check(g2, hid in entry.get("holdout_not_formal", []), "holdout %s missing from holdout_not_formal" % hid)
    hfl_holdouts = hfl.get("holdouts") or []
    check(g2, hfl.get("claim_level") == "static_only", "hfl claim_level is not static_only")
    check(g2, hfl.get("runtime_admitted") is False, "hfl runtime_admitted is not false")
    check(g2, all(h.get("runtime_admitted") is False for h in hfl_holdouts),
          "hfl holdout admits runtime")
    check(g2, all(h.get("status") in ("hypothesis_only", "blocked") for h in hfl_holdouts),
          "hfl holdout status is not hypothesis_only/blocked")
    check(g2, len(hfl_holdouts) >= 5, "hfl holdouts missing")
    ui_holdouts = ui.get("holdouts") or []
    check(g2, ui.get("runtime_admitted") is False, "ui runtime_admitted is not false")
    check(g2, all(h.get("runtime_admitted") is False for h in ui_holdouts),
          "ui holdout admits runtime")
    check(g2, all(h.get("status") in ("hypothesis_only", "blocked") for h in ui_holdouts),
          "ui holdout status is not hypothesis_only/blocked")
    check(g2, len(ui_holdouts) >= 12, "ui holdouts missing")
    c04 = geo["C04"]
    check(g2, c04.get("claim_level") == "diagnostic_only", "C04 claim_level is not diagnostic_only")
    check(g2, c04.get("runtime_camera_height_scale_blocked") is True,
          "C04 camera/height/scale is not blocked")
    check(g2, all(h.get("runtime_admitted") is False for h in (c04.get("holdouts") or [])),
          "C04 holdout admits runtime")
    check(g2, c04.get("raw_mesh_local_only") is True, "C04 bbox is not mesh-local diagnostic only")

    # ---- G3 staging-only preserved --------------------------------------
    g3 = "staging_only_preserved"
    c03 = bin_c["C03"]
    a12 = bin_c["A12"]
    a03 = geo["A03"]
    c03_holdouts = c03.get("holdout") or []
    a12_holdouts = a12.get("holdout") or []
    c03_policy = c03.get("ue_import_policy") or {}
    c03_runtime = bool(c03.get("runtime_binding_executed") or c03.get("runtime_output_observed")
                       or any(h.get("runtime_admitted") for h in c03_holdouts))
    a12_runtime = bool(
        a12.get("runtime_binding_executed") or a12.get("runtime_output_observed")
        or any(h.get("runtime_admitted") for h in a12_holdouts)
        or any(h.get("status") not in ("hypothesis_only", "blocked") for h in a12_holdouts)
    )
    check(g3, p0_items.get("C02", {}).get("disposition") == "contract_closed_with_holdout",
          "C02 disposition not contract_closed_with_holdout")
    check(g3, "staging" in str(p0_items.get("C02", {}).get("landing_scope", "")).lower(),
          "C02 landing_scope lost staging-only marker")
    check(g3, p0_items.get("C03", {}).get("disposition") == "contract_closed_with_holdout",
          "C03 disposition not contract_closed_with_holdout")
    check(g3, "staging" in str(p0_items.get("C03", {}).get("landing_scope", "")).lower(),
          "C03 landing_scope lost staging-only marker")
    check(g3, c03.get("claim_level") == "staging_only", "C03 claim_level is not staging_only")
    check(g3, c03.get("ue_import_behavior_proven") is False, "C03 ue_import_behavior_proven is not false")
    check(g3, c03_runtime is False, "C03 staging admits runtime")
    check(g3, c03_policy.get("route") == "decoded_rows_to_staging_json_only",
          "C03 ue_import_policy route lost staging-only")
    check(g3, "UDataTable" in (c03_policy.get("forbidden_outputs") or []),
          "C03 UDataTable forbidden output missing")
    check(g3, c03_policy.get("column_identity_proven") is False, "C03 column identity proven")
    check(g3, c03_policy.get("column_names_proven") is False, "C03 column names proven")
    check(g3, a12.get("claim_level") == "static_only", "A12 claim_level is not static_only")
    check(g3, a12.get("runtime_binding_executed") is False, "A12 runtime_binding_executed is not false")
    check(g3, a12.get("runtime_output_observed") is False, "A12 runtime_output_observed is not false")
    check(g3, a12_runtime is False, "A12 event mapping admits runtime")
    check(g3, p0_items.get("A12", {}).get("disposition") == "blocked_with_explicit_holdout",
          "A12 disposition is not blocked_with_explicit_holdout")
    check(g3, a03.get("excluded_from_slice") is True, "A03 excluded_from_slice is not true")
    check(g3, a03.get("corpus_plane_samples") == 0, "A03 corpus_plane_samples is not 0")
    check(g3, a03.get("sample_policy") == "excluded_no_fabrication",
          "A03 sample_policy is not excluded_no_fabrication")
    check(g3, "A03" in entry.get("excluded_semantics", []), "A03 missing from excluded_semantics")
    check(g3, "A03" in entry.get("staging_only", []), "A03 missing from staging_only")

    conv_jobs = conv.get("jobs") or []
    imp_jobs = imp.get("jobs") or []
    rb_jobs = rb.get("jobs") or []
    check(g3, conv.get("formal_import_admitted") is False, "conversion ledger admits formal import")
    check(g3, all(j.get("staging_only") is True and j.get("formal_import_admitted") is False
                  for j in conv_jobs), "conversion job not staging_only")
    check(g3, conv.get("counts", {}).get("staging_only_jobs") == len(conv_jobs)
          and conv.get("counts", {}).get("formal_import_admitted_jobs") == 0,
          "conversion counts not staging_only")
    check(g3, imp.get("formal_import_admitted") is False, "import ledger admits formal import")
    check(g3, imp.get("policy", {}).get("staging_only") is True
          and imp.get("policy", {}).get("formal_import_admitted") is False,
          "import policy lost staging_only")
    check(g3, all(j.get("staging_only") is True and j.get("formal_import_admitted") is False
                  for j in imp_jobs), "import job not staging_only")
    check(g3, imp.get("counts", {}).get("staging_only_jobs") == len(imp_jobs)
          and imp.get("counts", {}).get("formal_import_admitted_jobs") == 0,
          "import counts not staging_only")
    check(g3, rb.get("formal_import_admitted") is False and rb.get("staging_only") is True,
          "readback ledger lost staging_only")
    check(g3, rb.get("policy", {}).get("staging_only") is True
          and rb.get("policy", {}).get("formal_import_admitted") is False,
          "readback policy lost staging_only")
    check(g3, all(j.get("formal_import_admitted", None) in (None, False)
                  and "P1_03_staging_only_not_formal_import" in (j.get("holdout") or [])
                  for j in rb_jobs), "readback job lost staging holdout")
    check(g3, rb.get("counts", {}).get("staging_only_jobs") == len(rb_jobs)
          and rb.get("counts", {}).get("formal_import_admitted_jobs") == 0,
          "readback counts not staging_only")

    # ---- G4 owner B01-B10 needs_owner -----------------------------------
    g4 = "owner_b_needs_owner"
    b_entries = b.get("entries") or []
    check(g4, b.get("status") == "needs_owner", "b-needs-owner status is not needs_owner")
    check(g4, b.get("runtime_permitted") is False, "b-needs-owner runtime_permitted is not false")
    check(g4, b.get("owner_approval_required") is True,
          "b-needs-owner owner_approval_required is not true")
    check(g4, b.get("observed_runtime_evidence") == [], "b-needs-owner has runtime evidence")
    check(g4, [e.get("id") for e in b_entries] == OWNER_REQUIRED, "b entry ids differ from B01..B10")
    for e in b_entries:
        check(g4, e.get("status") == "needs_owner", "owner %s status not needs_owner" % e.get("id"))
        check(g4, e.get("owner_decision") == "pending", "owner %s decision not pending" % e.get("id"))
        check(g4, e.get("runtime_observation_recorded") is False,
              "owner %s runtime observation recorded" % e.get("id"))
        check(g4, e.get("runtime_admitted") is False, "owner %s runtime admitted" % e.get("id"))
        check(g4, bool(e.get("does_not_block")), "owner %s does_not_block missing" % e.get("id"))
        check(g4, bool(e.get("extension_card_rule")), "owner %s extension rule missing" % e.get("id"))
    check(g4, entry.get("owner_required") == OWNER_REQUIRED, "entry owner_required differs from B01..B10")
    check(g4, rb.get("runtime_claims") == 0, "readback runtime_claims is not 0")
    check(g4, all(j.get("runtime_claims") == 0 for j in rb_jobs),
          "readback job runtime_claims is not 0")
    check(g4, rb.get("policy", {}).get("allow_runtime_claims") is False,
          "readback policy allows runtime claims")

    # ---- G5 placeholder / self-made / candidate not formal --------------
    g5 = "placeholder_or_self_made_not_formal"
    cands = manifest.get("candidates_excluded") or []
    check(g5, manifest.get("fixed_source_only") is True, "source manifest is not fixed_source_only")
    check(g5, manifest.get("counts", {}).get("samples") == 2, "source manifest samples != 2")
    check(g5, manifest.get("counts", {}).get("candidate_only_files") == 1,
          "source manifest candidate_only_files != 1")
    check(g5, manifest.get("counts", {}).get("unresolved_references") == 0,
          "source manifest unresolved_references != 0")
    check(g5, manifest.get("batch_policy", {}).get("placeholder_or_self_made_allowed") is False,
          "source manifest allows placeholder/self-made")
    check(g5, manifest.get("batch_policy", {}).get("original_client_execution_allowed") is False,
          "source manifest allows original client execution")
    check(g5, manifest.get("batch_policy", {}).get("network_allowed") is False,
          "source manifest allows network")
    check(g5, len(cands) == 1 and cands[0].get("path") == CANDIDATE_PATH,
          "candidate-only excluded source mismatch")
    check(g5, bool(cands) and cands[0].get("formal_identity_admitted") is False,
          "candidate-only source formally admitted")
    check(g5, imp.get("policy", {}).get("allow_candidate_only") is False,
          "import policy allows candidate-only")
    check(g5, imp.get("policy", {}).get("allow_self_made_or_placeholder_assets") is False,
          "import policy allows self-made/placeholder assets")
    check(g5, imp.get("policy", {}).get("allow_overwrite_existing_assets") is False,
          "import policy allows overwrite")
    check(g5, rb.get("policy", {}).get("allow_candidate_only") is False,
          "readback policy allows candidate-only")
    check(g5, rb.get("policy", {}).get("allow_self_made_or_placeholder_assets") is False,
          "readback policy allows self-made/placeholder assets")
    check(g5, _candidate_occurrences(conv_jobs) == 0, "candidate-only source entered conversion inputs")
    check(g5, _candidate_occurrences(imp_jobs) == 0, "candidate-only source entered import inputs")
    check(g5, _candidate_occurrences(rb_jobs) == 0, "candidate-only source entered readback inputs")
    slot_rows = []
    for j in rb_jobs:
        sm = j.get("slot_mapping") or {}
        slot_rows.append(sm)
        check(g5, sm.get("ue_slot_count") == sm.get("bound_slot_count") and sm.get("ue_slot_count", 0) > 0,
              "job %s slot bindings incomplete" % j.get("job_id"))
        check(g5, sm.get("all_bindings_engine_default_placeholder") is True,
              "job %s bindings are not all engine default placeholder" % j.get("job_id"))
        check(g5, sm.get("original_material_binding_proven") is False,
              "job %s original material binding claimed proven" % j.get("job_id"))
        check(g5, sm.get("material_binding_status") == PLACEHOLDER_BINDING_STATUS,
              "job %s material_binding_status is not importer placeholder" % j.get("job_id"))
        check(g5, any(str(x).startswith("worldgrid_placeholder_material_binding_unproven")
                      for x in (j.get("not_proven") or [])),
              "job %s not_proven lost placeholder material entry" % j.get("job_id"))

    # ---- G6 zero-track / unproven holdout preserved ---------------------
    g6 = "zero_track_unproven_preserved"
    conv_by_id = {j.get("job_id"): j for j in conv_jobs}
    rb_by_id = {j.get("job_id"): j for j in rb_jobs}
    boss_c = conv_by_id.get("boss01_stand", {})
    donew_c = conv_by_id.get("m_donew_base", {})
    boss_r = rb_by_id.get("boss01_stand", {})
    donew_r = rb_by_id.get("m_donew_base", {})
    check(g6, "P1_02_animation_runtime_unproven" in (boss_c.get("holdouts") or []),
          "boss01 conversion lost animation runtime holdout")
    check(g6, "P1_02_anim_zero_tracks_unproven" in (donew_c.get("holdouts") or []),
          "m_donew conversion lost zero-track holdout")
    check(g6, "P1_02_material_binding_unproven" in (boss_c.get("holdouts") or []),
          "boss01 conversion lost material binding holdout")
    check(g6, "P1_02_anim_zero_tracks_unproven" in (donew_r.get("holdout") or []),
          "m_donew readback lost zero-track holdout")
    check(g6, "P1_04_worldgrid_placeholder_binding_not_original_material" in (donew_r.get("holdout") or []),
          "m_donew readback lost placeholder holdout")
    donew_anim = donew_r.get("animation_mapping") or {}
    check(g6, donew_anim.get("ue_anim_sequence_count") == 0
          and donew_anim.get("gltf_animation_count") == 0
          and donew_anim.get("zero_animation_match") is True
          and donew_anim.get("track_count_verified") is False,
          "m_donew readback zero-track facts changed")
    boss_anim = boss_r.get("animation_mapping") or {}
    check(g6, boss_anim.get("verdict") == "pass" and boss_anim.get("ue_anim_sequence_count") == 1
          and isinstance(boss_anim.get("ue_track_count"), int) and boss_anim.get("ue_track_count") > 0,
          "boss01 readback animation facts changed")
    check(g6, "P1_02_animation_runtime_unproven" in (boss_r.get("holdout") or []),
          "boss01 readback lost animation runtime holdout")

    # ---- facts / items / counts -----------------------------------------
    items = {
        "formal": list(entry.get("allowed_formal_semantics") or []),
        "staging_only": list(entry.get("staging_only") or []),
        "holdout_not_formal": list(entry.get("holdout_not_formal") or []),
        "owner_required": list(entry.get("owner_required") or []),
        "excluded": list(entry.get("excluded_semantics") or []),
    }
    placeholder_jobs = sum(
        1 for sm in slot_rows
        if sm.get("all_bindings_engine_default_placeholder") is True
        and sm.get("original_material_binding_proven") is False
        and sm.get("material_binding_status") == PLACEHOLDER_BINDING_STATUS
    )
    original_proven_jobs = sum(1 for sm in slot_rows if sm.get("original_material_binding_proven") is True)
    facts = {
        "holdout": holdout_facts,
        "staging": {
            "C02": {
                "disposition": p0_items.get("C02", {}).get("disposition"),
                "landing_scope": p0_items.get("C02", {}).get("landing_scope"),
            },
            "C03": {
                "claim_level": c03.get("claim_level"),
                "runtime_admitted": c03_runtime,
                "ue_import_behavior_proven": c03.get("ue_import_behavior_proven"),
                "udatatables_blocked": "UDataTable" in (c03_policy.get("forbidden_outputs") or []),
                "route": c03_policy.get("route"),
            },
            "A03": {
                "excluded_from_slice": a03.get("excluded_from_slice"),
                "corpus_plane_samples": a03.get("corpus_plane_samples"),
                "sample_policy": a03.get("sample_policy"),
            },
            "A12": {
                "claim_level": a12.get("claim_level"),
                "runtime_binding_executed": a12.get("runtime_binding_executed"),
                "runtime_event_mapping_admitted": a12_runtime,
            },
            "conversion_jobs": len(conv_jobs),
            "import_jobs": len(imp_jobs),
            "readback_jobs": len(rb_jobs),
            "conversion_staging_only_jobs": sum(1 for j in conv_jobs if j.get("staging_only") is True),
            "import_staging_only_jobs": sum(1 for j in imp_jobs if j.get("staging_only") is True),
            "readback_staging_only_jobs": sum(
                1 for j in rb_jobs if "P1_03_staging_only_not_formal_import" in (j.get("holdout") or [])),
            "formal_import_admitted_jobs": (
                conv.get("counts", {}).get("formal_import_admitted_jobs", 1)
                + imp.get("counts", {}).get("formal_import_admitted_jobs", 1)
                + rb.get("counts", {}).get("formal_import_admitted_jobs", 1)
            ),
        },
        "owner": {
            "entries": len(b_entries),
            "runtime_admitted": sum(1 for e in b_entries if e.get("runtime_admitted") is not False),
            "owner_decision_pending": sum(1 for e in b_entries if e.get("owner_decision") == "pending"),
            "runtime_permitted": b.get("runtime_permitted"),
            "runtime_claims": rb.get("runtime_claims"),
        },
        "placeholder": {
            "jobs": len(slot_rows),
            "bound_slots": sum(int(sm.get("bound_slot_count") or 0) for sm in slot_rows),
            "placeholder_jobs": placeholder_jobs,
            "original_material_binding_proven_jobs": original_proven_jobs,
        },
        "candidate_only": {
            "paths": [c.get("path") for c in cands],
            "formal_identity_admitted": any(c.get("formal_identity_admitted") is not False for c in cands),
            "in_conversion_inputs": _candidate_occurrences(conv_jobs),
            "in_import_inputs": _candidate_occurrences(imp_jobs),
            "in_readback_inputs": _candidate_occurrences(rb_jobs),
        },
        "zero_tracks": {
            "m_donew_base": (
                "anim_zero_tracks_unproven"
                if "P1_02_anim_zero_tracks_unproven" in (donew_c.get("holdouts") or [])
                else "missing"
            ),
            "readback_zero_anim_sequences_m_donew_base": (
                donew_anim.get("ue_anim_sequence_count") == 0
                and donew_anim.get("zero_animation_match") is True
            ),
            "boss01_stand_animation_runtime_unproven": (
                "P1_02_animation_runtime_unproven" in (boss_r.get("holdout") or [])
            ),
        },
    }

    gates = []
    for gid in GATE_IDS:
        gates.append({
            "id": gid,
            "title": {
                "formal_allowed_set_fixed": "P1 formal allowed set matches fixed entry contract and partitions P0 items",
                "holdout_fail_closed": "A09 HFL / A11 UI / C04 camera-scale holdouts stay fail-closed in recon contracts",
                "staging_only_preserved": "C02/C03/A03/A12 stay staging-only/excluded and all P1 ledgers stay staging_only",
                "owner_b_needs_owner": "B01-B10 stay needs_owner pending with zero runtime admission and non-blocking rule",
                "placeholder_or_self_made_not_formal": "engine placeholder bindings, candidate-only DDS and self-made sources never count as original formal assets",
                "zero_track_unproven_preserved": "m_donew zero-track and animation-runtime unproven holdouts are preserved across ledgers",
            }[gid],
            "verdict": "pass" if not failures[gid] else "fail",
            "checks": checks[gid],
        })
    counts = {
        "gates": len(gates),
        "formal_semantics": len(items["formal"]),
        "staging_only": len(items["staging_only"]),
        "holdout_ac": len(AC_HOLDOUT),
        "holdout_not_formal": len(items["holdout_not_formal"]),
        "owner_required": len(items["owner_required"]),
        "runtime_claims": facts["owner"]["runtime_claims"],
        "placeholder_or_self_made_formal": facts["placeholder"]["original_material_binding_proven_jobs"],
    }
    all_failures = [msg for gid in GATE_IDS for msg in failures[gid]]
    ledger = {
        "schema_version": 1,
        "ledger_id": LEDGER_ID,
        "phase": "P1",
        "card": "LXJ-712",
        "task": "P1-05",
        "policy": POLICY,
        "inputs": [{"key": key, "path": rel, "sha256": hashes[rel]} for key, rel in INPUTS],
        "gates": gates,
        "items": items,
        "facts": facts,
        "counts": counts,
        "verdict": "pass" if not all_failures and all(g["verdict"] == "pass" for g in gates) else "fail",
    }
    return ledger, all_failures


def summary_line(ledger) -> str:
    c = ledger["counts"]
    return (
        "P1_GATES: PASS gates=%d formal=%d staging=%d holdout=%d owner=%d "
        "runtime_claims=%d placeholder_or_self_made_formal=%d"
        % (
            c["gates"],
            c["formal_semantics"],
            c["staging_only"],
            c["holdout_ac"],
            c["owner_required"],
            c["runtime_claims"],
            c["placeholder_or_self_made_formal"],
        )
    )


def validate_ledger(ledger, recomputed, hashes):
    problems = []
    if not isinstance(ledger, dict):
        return ["schema: ledger is not an object"]
    if tuple(ledger.keys()) != TOP_KEYS:
        problems.append("schema: top-level keys mismatch")
    if ledger.get("schema_version") != 1:
        problems.append("schema: schema_version is not 1")
    if ledger.get("ledger_id") != LEDGER_ID:
        problems.append("schema: ledger_id mismatch")
    if ledger.get("phase") != "P1" or ledger.get("card") != "LXJ-712" or ledger.get("task") != "P1-05":
        problems.append("schema: phase/card/task mismatch")
    if ledger.get("verdict") != "pass":
        problems.append("schema: ledger verdict is not pass")
    if ledger.get("policy") != POLICY:
        problems.append("schema: policy differs from fixed policy")
    inputs = ledger.get("inputs")
    if not isinstance(inputs, list) or len(inputs) != len(INPUTS):
        problems.append("schema: inputs list mismatch")
    else:
        for row, (key, rel) in zip(inputs, INPUTS):
            if not isinstance(row, dict) or tuple(row.keys()) != INPUT_KEYS:
                problems.append("schema: input row keys mismatch")
                continue
            if row.get("key") != key or row.get("path") != rel:
                problems.append("input path mismatch: %s" % row.get("path"))
                continue
            if not _is_sha(row.get("sha256")):
                problems.append("input sha256 malformed: %s" % rel)
            elif row.get("sha256") != hashes.get(rel):
                problems.append("input sha256 mismatch: %s" % rel)

    gates = ledger.get("gates")
    if not isinstance(gates, list) or [g.get("id") if isinstance(g, dict) else None for g in gates] != list(GATE_IDS):
        problems.append("schema: gates list mismatch")
    else:
        for g in gates:
            if tuple(g.keys()) != GATE_KEYS:
                problems.append("schema: gate keys mismatch")
            if g.get("verdict") != "pass":
                problems.append("gate %s not pass" % g.get("id"))
            if not isinstance(g.get("checks"), int) or g.get("checks") <= 0:
                problems.append("schema: gate %s checks invalid" % g.get("id"))

    items = ledger.get("items")
    if not isinstance(items, dict):
        problems.append("schema: items is not an object")
        items = {}
    if items.get("formal") != ALLOWED_FORMAL:
        problems.append("formal allowed set mismatch")
    if items.get("staging_only") != STAGING_ONLY:
        problems.append("staging_only set mismatch")
    if items.get("holdout_not_formal") != HOLDOUT_NOT_FORMAL:
        problems.append("holdout_not_formal set mismatch")
    if items.get("owner_required") != OWNER_REQUIRED:
        problems.append("owner_required set mismatch")
    if items.get("excluded") != EXCLUDED:
        problems.append("excluded set mismatch")

    facts = ledger.get("facts")
    if not isinstance(facts, dict):
        problems.append("schema: facts is not an object")
        facts = {}
    holdout = facts.get("holdout") if isinstance(facts.get("holdout"), dict) else {}
    for hid in AC_HOLDOUT:
        f = holdout.get(hid) if isinstance(holdout.get(hid), dict) else None
        if f is None:
            problems.append("holdout %s missing" % hid)
            continue
        if (f.get("disposition") != "blocked_with_explicit_holdout"
                or f.get("static_status") not in ("hypothesis_only", "partial", "blocked")
                or int(f.get("holdout_count") or 0) < 1
                or f.get("runtime_admitted") is not False):
            problems.append("holdout %s not fail-closed" % hid)
    staging = facts.get("staging") if isinstance(facts.get("staging"), dict) else {}
    c02 = staging.get("C02") if isinstance(staging.get("C02"), dict) else {}
    if c02.get("disposition") != "contract_closed_with_holdout" or "staging" not in str(c02.get("landing_scope", "")).lower():
        problems.append("staging C02 not fail-closed")
    c03f = staging.get("C03") if isinstance(staging.get("C03"), dict) else {}
    if (c03f.get("claim_level") != "staging_only" or c03f.get("runtime_admitted") is not False
            or c03f.get("ue_import_behavior_proven") is not False or c03f.get("udatatables_blocked") is not True
            or c03f.get("route") != "decoded_rows_to_staging_json_only"):
        problems.append("staging C03 not fail-closed")
    a03f = staging.get("A03") if isinstance(staging.get("A03"), dict) else {}
    if a03f.get("excluded_from_slice") is not True or a03f.get("corpus_plane_samples") != 0:
        problems.append("staging A03 excluded marker missing")
    a12f = staging.get("A12") if isinstance(staging.get("A12"), dict) else {}
    if (a12f.get("claim_level") != "static_only" or a12f.get("runtime_binding_executed") is not False
            or a12f.get("runtime_event_mapping_admitted") is not False):
        problems.append("staging A12 not fail-closed")
    if staging.get("formal_import_admitted_jobs") != 0:
        problems.append("staging formal_import_admitted_jobs not zero")
    for key in ("conversion_staging_only_jobs", "import_staging_only_jobs", "readback_staging_only_jobs"):
        if staging.get(key) != staging.get(key.split("_staging_only_jobs")[0] + "_jobs"):
            problems.append("staging jobs not staging_only: %s" % key)
    owner = facts.get("owner") if isinstance(facts.get("owner"), dict) else {}
    if owner.get("runtime_admitted") != 0:
        problems.append("owner runtime_admitted not zero")
    if owner.get("owner_decision_pending") != owner.get("entries") or owner.get("entries") != 10:
        problems.append("owner decision not pending for all entries")
    if owner.get("runtime_permitted") is not False:
        problems.append("owner runtime_permitted not false")
    if owner.get("runtime_claims") != 0:
        problems.append("runtime_claims not zero")
    placeholder = facts.get("placeholder") if isinstance(facts.get("placeholder"), dict) else {}
    if placeholder.get("original_material_binding_proven_jobs") != 0:
        problems.append("placeholder material binding counted as original")
    if placeholder.get("jobs", 0) < 1 or placeholder.get("placeholder_jobs") != placeholder.get("jobs"):
        problems.append("placeholder coverage incomplete")
    cand = facts.get("candidate_only") if isinstance(facts.get("candidate_only"), dict) else {}
    if cand.get("paths") != [CANDIDATE_PATH]:
        problems.append("candidate-only excluded path mismatch")
    if cand.get("formal_identity_admitted") is not False:
        problems.append("candidate-only source formally admitted")
    if cand.get("in_conversion_inputs") or cand.get("in_import_inputs") or cand.get("in_readback_inputs"):
        problems.append("candidate-only source entered conversion/import/readback inputs")
    zt = facts.get("zero_tracks") if isinstance(facts.get("zero_tracks"), dict) else {}
    if zt.get("m_donew_base") != "anim_zero_tracks_unproven":
        problems.append("zero-track holdout missing")
    if zt.get("readback_zero_anim_sequences_m_donew_base") is not True:
        problems.append("zero-track readback facts not preserved")
    if zt.get("boss01_stand_animation_runtime_unproven") is not True:
        problems.append("animation runtime holdout missing")

    counts = ledger.get("counts") if isinstance(ledger.get("counts"), dict) else {}
    if counts.get("runtime_claims") != 0:
        problems.append("counts runtime_claims not zero")
    if counts.get("placeholder_or_self_made_formal") != 0:
        problems.append("counts placeholder_or_self_made_formal not zero")
    if counts != recomputed["counts"]:
        problems.append("counts differ from recomputed inputs")
    if facts != recomputed["facts"]:
        diff = sorted(k for k in set(facts) | set(recomputed["facts"]) if facts.get(k) != recomputed["facts"].get(k))
        problems.append("facts differ from recomputed inputs: %s" % ",".join(diff))
    if gates != recomputed["gates"]:
        problems.append("gates differ from recomputed inputs")
    if items != recomputed["items"]:
        problems.append("items differ from recomputed inputs")
    if recomputed["verdict"] != "pass":
        problems.append("recomputed verdict is not pass")
    return problems


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="P1-05 holdout/staging/owner gates (LXJ-712)")
    parser.add_argument("--write", action="store_true", help="write p1-gate-ledger.json from read-only inputs")
    parser.add_argument("--check", action="store_true", help="recompute and check existing p1-gate-ledger.json")
    args = parser.parse_args(argv)
    if not args.write and not args.check:
        parser.print_help()
        return 2
    docs, hashes = load_inputs()
    ledger, failures = compute(docs, hashes)
    if failures or ledger["verdict"] != "pass":
        print("P1_GATES: FAIL " + "; ".join(failures) if failures else "P1_GATES: FAIL verdict not pass")
        return 1
    path = ROOT / LEDGER_REL
    if args.write:
        path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        print("P1_GATES: WRITE %s" % LEDGER_REL)
    if args.check or args.write:
        if not path.is_file():
            print("P1_GATES: FAIL ledger missing: %s" % LEDGER_REL)
            return 1
        existing = json.loads(path.read_text(encoding="utf-8"))
        problems = validate_ledger(existing, ledger, hashes)
        if problems:
            print("P1_GATES: FAIL " + "; ".join(problems))
            return 1
        print(summary_line(existing))
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
