#!/usr/bin/env python3
"""Negative self-test for the P1-05 gate ledger (LXJ-712).

Loads the committed p1-gate-ledger.json, re-runs the read-only gate compute and
then proves that 12 false promotions / signature mutations are rejected with the
expected diagnostic.  No Unreal editor, no writes to the ledger or assets.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import gates_p1  # noqa: E402

LEDGER_PATH = ROOT / gates_p1.LEDGER_REL


def _set(container, key, value):
    container[key] = value


def _negatives():
    """(name, mutate(ledger), expected substring in validate_ledger problems)."""
    return [
        ("holdout_a09_verified", lambda l: l["facts"]["holdout"]["A09"].__setitem__("disposition", "verified"), "holdout A09 not fail-closed"),
        ("staging_c03_formal", lambda l: l["facts"]["staging"]["C03"].__setitem__("claim_level", "formal"), "staging C03 not fail-closed"),
        ("formal_adds_a03", lambda l: l["items"]["formal"].append("A03"), "formal allowed set mismatch"),
        ("owner_runtime_admitted", lambda l: _set(l["facts"]["owner"], "runtime_admitted", 1), "owner runtime_admitted not zero"),
        ("owner_decision_not_pending", lambda l: _set(l["facts"]["owner"], "owner_decision_pending", 9), "owner decision not pending"),
        ("runtime_claims_nonzero", lambda l: (_set(l["facts"]["owner"], "runtime_claims", 1), _set(l["counts"], "runtime_claims", 1)), "runtime_claims not zero"),
        ("placeholder_counted_original", lambda l: _set(l["facts"]["placeholder"], "original_material_binding_proven_jobs", 1), "placeholder material binding counted as original"),
        ("candidate_entered_inputs", lambda l: _set(l["facts"]["candidate_only"], "in_import_inputs", 1), "candidate-only source entered conversion/import/readback inputs"),
        ("staging_formal_admitted", lambda l: _set(l["facts"]["staging"], "formal_import_admitted_jobs", 1), "staging formal_import_admitted_jobs not zero"),
        ("input_sha_mutated", lambda l: l["inputs"][0].__setitem__("sha256", "0" * 64), "input sha256 mismatch"),
        ("zero_track_not_applicable", lambda l: _set(l["facts"]["zero_tracks"], "m_donew_base", "not_applicable"), "zero-track holdout missing"),
        ("gate_verdict_fail", lambda l: l["gates"][0].__setitem__("verdict", "fail"), "gate formal_allowed_set_fixed not pass"),
    ]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Negative self-test for P1-05 gate ledger (LXJ-712)")
    parser.add_argument("--all", action="store_true", help="positive ledger validation + all negative mutations")
    args = parser.parse_args(argv)
    if not args.all:
        parser.print_help()
        return 2
    if not LEDGER_PATH.is_file():
        print("P1_GATES_AUDIT: FAIL ledger missing: %s" % gates_p1.LEDGER_REL)
        return 1
    try:
        ledger = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        print("P1_GATES_AUDIT: FAIL ledger unreadable: %s" % exc)
        return 1
    docs, hashes = gates_p1.load_inputs()
    recomputed, failures = gates_p1.compute(docs, hashes)
    if failures or recomputed["verdict"] != "pass":
        print("P1_GATES_AUDIT: FAIL recomputed verdict not pass: %s" % "; ".join(failures))
        return 1
    problems = gates_p1.validate_ledger(ledger, recomputed, hashes)
    if problems:
        print("P1_GATES_AUDIT: FAIL ledger rejected: " + "; ".join(problems))
        return 1

    rejected = 0
    for name, mutate, expected in _negatives():
        mutated = copy.deepcopy(ledger)
        mutate(mutated)
        found = gates_p1.validate_ledger(mutated, recomputed, hashes)
        if not any(expected in msg for msg in found):
            print("P1_GATES_AUDIT: FAIL negative %s not rejected with %r (got %r)" % (name, expected, found))
            return 1
        rejected += 1
    if rejected != 12:
        print("P1_GATES_AUDIT: FAIL expected 12 negatives, ran %d" % rejected)
        return 1
    print("P1_GATES_AUDIT: SELF-TEST %d false promotions rejected" % rejected)
    line = gates_p1.summary_line(ledger).replace("P1_GATES: ", "P1_GATES_AUDIT: ")
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
