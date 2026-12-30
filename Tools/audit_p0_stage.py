#!/usr/bin/env python3
"""Read-only P0 stage acceptance gate (LXJ-707).

Checks the P0 stage ledger, the P1 entry list, the plan gap matrix, the
needs_owner ledger and the files they cite. It never runs the original client,
never imports assets, never edits files and never contacts the network.
"""
from __future__ import annotations

import copy
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAGE_PATH = "Docs/recon/p0-stage-acceptance.json"
P1_PATH = "Docs/recon/p1-entry-list.json"
GAPS_PATH = "Docs/plans/original-client-replica-gaps.json"
B_PATH = "Docs/recon/b-needs-owner.json"
REPORT_PATH = "Docs/reports/LXJ-707-p0-stage-report.md"

STATIC_IDS = [f"C{i:02d}" for i in range(1, 5)] + [f"A{i:02d}" for i in range(1, 13)]
B_IDS = [f"B{i:02d}" for i in range(1, 11)]
ITEM_IDS = STATIC_IDS + B_IDS
CARD_IDS = [f"LXJ-{i}" for i in range(697, 708)]
TASK_IDS = [f"P1-{i:02d}" for i in range(1, 7)]
ALLOWED_DISPOSITIONS = {
    "contract_closed",
    "contract_closed_with_holdout",
    "blocked_with_explicit_holdout",
    "needs_owner",
}
PHASES = {"P1", "P2", "P3", "P4"}
HEX_RE = re.compile(r"^[0-9a-f]{7,40}$")


def load_json(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def is_file(rel: str) -> bool:
    return isinstance(rel, str) and bool(rel) and not Path(rel).is_absolute() and (ROOT / rel).is_file()


def has_truthy_runtime_fields(value, path="") -> list[str]:
    """Reject any affirmative runtime admission/observation marker."""
    errors: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = f"{path}.{key}" if path else key
            if key in {"runtime_admitted", "runtime_observation_recorded", "runtime_permitted"}:
                if child is True:
                    errors.append(f"{child_path} must not be true")
            errors.extend(has_truthy_runtime_fields(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            errors.extend(has_truthy_runtime_fields(child, f"{path}[{index}]"))
    return errors


def validate(stage, p1, gaps, b) -> list[str]:
    errors: list[str] = []
    if not isinstance(stage, dict) or not isinstance(p1, dict):
        return ["stage ledger and P1 entry list must be JSON objects"]

    # --- stage top-level -------------------------------------------------
    if stage.get("schema_version") != 1:
        errors.append("stage.schema_version must be 1")
    if stage.get("stage") != "P0":
        errors.append("stage.stage must be P0")
    if stage.get("gate_status") != "pass":
        errors.append("stage.gate_status must be pass for the stage gate")
    if stage.get("runtime_permitted") is not False:
        errors.append("stage.runtime_permitted must be false")
    if stage.get("runtime_observations") != 0:
        errors.append("stage.runtime_observations must be 0")
    if stage.get("card_count") != 11:
        errors.append("stage.card_count must be 11")
    if stage.get("p1_entry_list") != P1_PATH:
        errors.append(f"stage.p1_entry_list must be {P1_PATH}")
    errors.extend(has_truthy_runtime_fields(stage, "stage"))
    errors.extend(has_truthy_runtime_fields(p1, "p1"))

    # --- plan gap matrix baseline ---------------------------------------
    gap_rows = gaps.get("gaps", [])
    if len(gap_rows) != 26:
        errors.append("plan gap ledger must contain exactly 26 gaps")
    if len(gaps.get("dimensions", [])) != 8:
        errors.append("plan gap ledger must contain exactly 8 dimensions")
    gap_by_id = {row.get("id"): row for row in gap_rows}
    if set(gap_by_id) != set(ITEM_IDS):
        errors.append("plan gap ledger IDs must equal C01-C04 + A01-A12 + B01-B10")
    if len(gaps.get("phases", [])) != 5:
        errors.append("plan gap ledger must contain 5 phases")

    # --- cards -----------------------------------------------------------
    cards = stage.get("cards", [])
    if not isinstance(cards, list) or len(cards) != 11:
        errors.append("stage.cards must contain exactly 11 cards")
        cards = cards if isinstance(cards, list) else []
    card_ids = [card.get("id") for card in cards]
    if card_ids != CARD_IDS:
        errors.append("stage.cards IDs must be exactly LXJ-697..LXJ-707 in order")
    if len(set(card_ids)) != len(card_ids):
        errors.append("stage.cards contains duplicate card IDs")
    for card in cards:
        cid = card.get("id", "?")
        if card.get("status") != "done":
            errors.append(f"{cid}: card status must be done")
        if not is_file(card.get("card", "")):
            errors.append(f"{cid}: task card file missing: {card.get('card')}")
        if not is_file(card.get("report", "")):
            errors.append(f"{cid}: report file missing: {card.get('report')}")
        commit = card.get("commit", "")
        if cid == "LXJ-707" and commit == "pending_handoff":
            pass
        elif not isinstance(commit, str) or not HEX_RE.match(commit):
            errors.append(f"{cid}: commit must be a hex hash or pending_handoff (LXJ-707 only)")
        if cid != "LXJ-707" and commit == "pending_handoff":
            errors.append(f"{cid}: only LXJ-707 may use pending_handoff")

    # --- items -----------------------------------------------------------
    items = stage.get("items", [])
    if not isinstance(items, list):
        errors.append("stage.items must be a list")
        items = []
    item_ids = [item.get("id") for item in items]
    if len(items) != 26:
        errors.append(f"stage.items must contain exactly 26 items (got {len(items)})")
    if len(set(item_ids)) != len(item_ids):
        errors.append("stage.items contains duplicate IDs")
    if set(item_ids) != set(ITEM_IDS) or item_ids != ITEM_IDS:
        errors.append("stage.items IDs must be exactly C01-C04 + A01-A12 + B01-B10 in order")
    item_by_id = {item.get("id"): item for item in items if isinstance(item, dict)}
    if len(item_by_id) != len(items):
        errors.append("stage.items must be objects with unique IDs")

    disposition_counts: Counter = Counter()
    static_count = 0
    owner_count = 0
    for item in items:
        if not isinstance(item, dict):
            errors.append("stage.items entries must be objects")
            continue
        iid = item.get("id", "?")
        gap = gap_by_id.get(iid)
        if gap is None:
            continue
        if item.get("category") != gap.get("category"):
            errors.append(f"{iid}: category {item.get('category')} != plan {gap.get('category')}")
        if item.get("static_status") != gap.get("static_status"):
            errors.append(f"{iid}: static_status {item.get('static_status')} != plan {gap.get('static_status')}")
        if item.get("p0_card") != gap.get("p0_task"):
            errors.append(f"{iid}: p0_card {item.get('p0_card')} != plan {gap.get('p0_task')}")
        disposition = item.get("disposition")
        if disposition not in ALLOWED_DISPOSITIONS:
            errors.append(f"{iid}: invalid disposition {disposition!r}")
        else:
            disposition_counts[disposition] += 1
        if gap.get("category") == "B":
            owner_count += 1
            if disposition != "needs_owner":
                errors.append(f"{iid}: B item must be needs_owner, got {disposition!r}")
            if item.get("needs_owner") is not True:
                errors.append(f"{iid}: B item needs_owner must be true")
            if item.get("landing_phase") != "P0":
                errors.append(f"{iid}: B item landing_phase must be P0 (registration only)")
            if item.get("runtime_admitted") is True:
                errors.append(f"{iid}: B item runtime_admitted must remain false")
            if item.get("static_status") != "needs_owner":
                errors.append(f"{iid}: B static_status must be needs_owner")
        else:
            static_count += 1
            if disposition == "needs_owner":
                errors.append(f"{iid}: static item must not be needs_owner")
            if item.get("needs_owner") is True:
                errors.append(f"{iid}: static item must not set needs_owner=true")
            phase = item.get("landing_phase")
            if not isinstance(phase, str) or not phase:
                errors.append(f"{iid}: landing_phase is required")
            else:
                tokens = phase.split("/")
                if not tokens or any(token not in PHASES for token in tokens):
                    errors.append(f"{iid}: landing_phase must use P1/P2/P3/P4 tokens, got {phase!r}")
                if len(set(tokens)) != len(tokens):
                    errors.append(f"{iid}: landing_phase has duplicate tokens")
            if disposition == "contract_closed":
                # No current A/C item is completely free of explicit holdouts.
                errors.append(f"{iid}: contract_closed is not admissible; use an explicit holdout disposition")
            if disposition in {"contract_closed_with_holdout", "blocked_with_explicit_holdout"}:
                holds = item.get("remaining_holdouts")
                if not isinstance(holds, list) or not holds or any(not isinstance(h, str) or not h.strip() for h in holds):
                    errors.append(f"{iid}: explicit holdout disposition requires non-empty remaining_holdouts")
        if not item.get("p0_followup"):
            errors.append(f"{iid}: p0_followup is required")
        if not item.get("landing_scope"):
            errors.append(f"{iid}: landing_scope is required")
        evidence = item.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            errors.append(f"{iid}: evidence list is required")
        else:
            for path in evidence:
                if not is_file(path):
                    errors.append(f"{iid}: evidence file missing: {path}")

    # Critical unresolved items may never be promoted to closed/verified.
    blocked_required = {"C04", "A09", "A11", "A12"}
    for iid in sorted(blocked_required):
        item = item_by_id.get(iid)
        if item is None:
            continue
        if item.get("disposition") != "blocked_with_explicit_holdout":
            errors.append(f"{iid}: must remain blocked_with_explicit_holdout")
        holds = item.get("remaining_holdouts")
        if not isinstance(holds, list) or not holds:
            errors.append(f"{iid}: blocked item requires explicit remaining_holdouts")
    for iid in ("A09", "A11"):
        item = item_by_id.get(iid)
        if item is not None and item.get("static_status") != "hypothesis_only":
            errors.append(f"{iid}: static_status must remain hypothesis_only")
    c04 = item_by_id.get("C04")
    if c04 is not None and c04.get("static_status") != "partial":
        errors.append("C04: static_status must remain partial")

    # Counts must agree with the actual items.
    expected_counts = {
        "static": 16,
        "needs_owner": 10,
        "total": 26,
        "contract_closed": disposition_counts.get("contract_closed", 0),
        "contract_closed_with_holdout": disposition_counts.get("contract_closed_with_holdout", 0),
        "blocked_with_explicit_holdout": disposition_counts.get("blocked_with_explicit_holdout", 0),
        "needs_owner_disposition": disposition_counts.get("needs_owner", 0),
    }
    if static_count != 16 or owner_count != 10:
        errors.append(f"computed item counts must be static=16 needs_owner=10 (got {static_count}/{owner_count})")
    counts = stage.get("item_counts", {})
    if counts != expected_counts:
        errors.append(f"stage.item_counts mismatch: {counts} != {expected_counts}")

    # --- dimensions ------------------------------------------------------
    dims = stage.get("dimensions", [])
    if not isinstance(dims, list) or len(dims) != 8:
        errors.append("stage.dimensions must contain exactly 8 dimensions")
        dims = dims if isinstance(dims, list) else []
    if [d.get("id") for d in dims] != [f"D{i}" for i in range(1, 9)]:
        errors.append("stage.dimensions IDs must be exactly D1..D8 in order")
    gap_dims = {d.get("id"): d for d in gaps.get("dimensions", [])}
    valid_task_ids = {task.get("id") for task in p1.get("first_tasks", []) if isinstance(task, dict)}
    for dim in dims:
        did = dim.get("id", "?")
        base = gap_dims.get(did)
        if base is None:
            errors.append(f"{did}: missing from plan dimensions")
            continue
        if dim.get("name") != base.get("name"):
            errors.append(f"{did}: name mismatch")
        if dim.get("primary_phase") != base.get("primary_phase"):
            errors.append(f"{did}: primary_phase mismatch")
        if set(dim.get("supporting_phases", [])) != set(base.get("supporting_phases", [])):
            errors.append(f"{did}: supporting_phases mismatch")
        p0_refs = dim.get("p0_evidence")
        if not isinstance(p0_refs, list) or not p0_refs or any(ref not in ITEM_IDS for ref in p0_refs):
            errors.append(f"{did}: p0_evidence must be non-empty known item IDs")
        p1_refs = dim.get("p1_entry_refs")
        if not isinstance(p1_refs, list) or any(ref not in valid_task_ids for ref in p1_refs):
            errors.append(f"{did}: p1_entry_refs must reference P1 first_tasks IDs")
        owner_needs = dim.get("owner_needs")
        if not isinstance(owner_needs, list) or any(ref not in B_IDS for ref in owner_needs):
            errors.append(f"{did}: owner_needs must reference B01..B10 IDs")
        if isinstance(p1_refs, list) and not p1_refs and (not isinstance(owner_needs, list) or not owner_needs):
            errors.append(f"{did}: needs either p1_entry_refs or explicit owner_needs")

    # --- P0 -> B consistency --------------------------------------------
    b_policy = stage.get("b_policy", {})
    if b_policy.get("status") != "needs_owner":
        errors.append("stage.b_policy.status must be needs_owner")
    if b_policy.get("count") != 10 or b_policy.get("ids") != B_IDS:
        errors.append("stage.b_policy must list exactly B01..B10")
    if b_policy.get("runtime_permitted") is not False:
        errors.append("stage.b_policy.runtime_permitted must be false")
    if b_policy.get("runtime_observations") not in (None, 0):
        errors.append("stage.b_policy.runtime_observations must be 0")
    if b_policy.get("runtime_observation_recorded") is not False or b_policy.get("runtime_admitted") is not False:
        errors.append("stage.b_policy must keep runtime flags false")
    if b_policy.get("owner_decision") != "pending":
        errors.append("stage.b_policy.owner_decision must be pending")
    if b_policy.get("count") != len(b.get("entries", [])):
        errors.append("stage.b_policy.count must equal the B ledger entries count")

    # --- B ledger --------------------------------------------------------
    if b.get("status") != "needs_owner":
        errors.append("B ledger status must be needs_owner")
    if b.get("runtime_permitted") is not False:
        errors.append("B ledger runtime_permitted must be false")
    if b.get("owner_approval_required") is not True:
        errors.append("B ledger owner_approval_required must be true")
    observed = b.get("observed_runtime_evidence", [])
    if observed not in ([], None):
        errors.append("B ledger observed_runtime_evidence must be empty")
    entries = b.get("entries", [])
    if [e.get("id") for e in entries] != B_IDS:
        errors.append("B ledger entries must be exactly B01..B10 in order")
    for entry in entries:
        eid = entry.get("id", "?")
        if entry.get("status") != "needs_owner":
            errors.append(f"{eid}: B ledger status must be needs_owner")
        if entry.get("owner_decision") != "pending":
            errors.append(f"{eid}: B ledger owner_decision must be pending")
        if entry.get("runtime_observation_recorded") is not False:
            errors.append(f"{eid}: B ledger runtime_observation_recorded must be false")
        if entry.get("runtime_admitted") is not False:
            errors.append(f"{eid}: B ledger runtime_admitted must be false")
        if "runtime_evidence" in entry or "observation_record" in entry:
            errors.append(f"{eid}: B ledger must not contain runtime evidence fields")

    # --- P1 entry --------------------------------------------------------
    if p1.get("stage") != "P1":
        errors.append("P1 entry stage must be P1")
    if p1.get("status") != "ready_not_started":
        errors.append("P1 entry status must be ready_not_started")
    if p1.get("entry_gate") != "P0_STAGE: PASS":
        errors.append("P1 entry_gate must be P0_STAGE: PASS")
    for path in p1.get("p0_gate_evidence", []):
        if not is_file(path):
            errors.append(f"P1 p0_gate_evidence missing: {path}")
    required_inputs = p1.get("required_inputs", [])
    if not required_inputs:
        errors.append("P1 required_inputs must not be empty")
    input_paths = []
    for entry in required_inputs:
        path = entry.get("path") if isinstance(entry, dict) else None
        if not path or not entry.get("role"):
            errors.append("P1 required_inputs entries need path and role")
            continue
        input_paths.append(path)
        if not is_file(path):
            errors.append(f"P1 required input missing: {path}")
    if len(set(input_paths)) != len(input_paths):
        errors.append("P1 required_inputs contains duplicate paths")

    first_tasks = p1.get("first_tasks", [])
    if not isinstance(first_tasks, list) or len(first_tasks) != 6:
        errors.append("P1 must list exactly 6 first_tasks")
        first_tasks = first_tasks if isinstance(first_tasks, list) else []
    if [task.get("id") for task in first_tasks] != TASK_IDS:
        errors.append("P1 first_tasks IDs must be exactly P1-01..P1-06 in order")
    for task in first_tasks:
        if not task.get("title") or not task.get("requirement"):
            errors.append(f"{task.get('id', '?')}: P1 task needs title and requirement")

    allowed = p1.get("allowed_formal_semantics", [])
    staging = p1.get("staging_only", [])
    holdout = p1.get("holdout_not_formal", [])
    excluded = p1.get("excluded_semantics", [])
    owner_required = p1.get("owner_required", [])
    for name, value in (("allowed_formal_semantics", allowed), ("staging_only", staging), ("holdout_not_formal", holdout), ("excluded_semantics", excluded), ("owner_required", owner_required)):
        if not isinstance(value, list) or any(ref not in ITEM_IDS for ref in value):
            errors.append(f"P1 {name} must contain only C/A/B item IDs")
    if any(ref in {"A09", "A11", "C04"} or ref.startswith("B") for ref in allowed):
        errors.append("P1 allowed_formal_semantics must not admit A09/A11/C04 or any B item")
    if any(ref in {"A09", "A11", "C04"} for ref in staging):
        errors.append("P1 staging_only must not contain A09/A11/C04 (they are holdout_not_formal)")
    if not {"C02", "C03"}.issubset(set(staging)):
        errors.append("P1 staging_only must include C02 and C03")
    if not {"A09", "A11", "C04"}.issubset(set(holdout)):
        errors.append("P1 holdout_not_formal must include A09, A11 and C04")
    if set(owner_required) != set(B_IDS):
        errors.append("P1 owner_required must be exactly B01..B10")
    if not set(B_IDS).issubset(set(holdout)):
        errors.append("P1 holdout_not_formal must include all B01..B10")
    if "A03" not in excluded:
        errors.append("P1 excluded_semantics must include A03")
    if set(allowed) & set(holdout):
        errors.append("P1 allowed_formal_semantics intersects holdout_not_formal")
    if set(allowed) & set(staging):
        errors.append("P1 allowed_formal_semantics intersects staging_only")
    if not p1.get("constraints"):
        errors.append("P1 constraints must not be empty")

    # --- P0 restrictions and stage report ------------------------------
    restrictions = " | ".join(str(x) for x in stage.get("restrictions", []))
    for needle in ("A09", "A11", "C02/C03", "C04", "A12", "B01-B10"):
        if needle not in restrictions:
            errors.append(f"stage.restrictions must explicitly mention {needle}")
    if stage.get("next_phase_goal", {}).get("status") != "ready_not_started":
        errors.append("stage.next_phase_goal.status must be ready_not_started")
    if not is_file(REPORT_PATH):
        errors.append(f"stage report missing: {REPORT_PATH}")

    return errors


def run_self_tests(stage, p1, gaps, b) -> tuple[int, list[str]]:
    """Apply 14 false-pass mutations to in-memory copies; none may pass validate()."""

    def mutate(fn):
        s, q, g, n = copy.deepcopy(stage), copy.deepcopy(p1), copy.deepcopy(gaps), copy.deepcopy(b)
        fn(s, q, g, n)
        return validate(s, q, g, n)

    cases = []
    cases.append(("gate not pass", lambda s, q, g, n: s.__setitem__("gate_status", "fail")))
    cases.append(("card not done", lambda s, q, g, n: s["cards"][0].__setitem__("status", "in_progress")))
    cases.append(("card report missing", lambda s, q, g, n: s["cards"][0].__setitem__("report", "Docs/reports/does-not-exist.md")))

    def delete_item(s, q, g, n):
        s["items"] = [item for item in s["items"] if item.get("id") != "A09"]
    cases.append(("item deleted", delete_item))
    cases.append(("item duplicated", lambda s, q, g, n: s["items"].append(copy.deepcopy(s["items"][0]))))

    def promote(s, iid):
        for item in s["items"]:
            if item.get("id") == iid:
                item["disposition"] = "contract_closed"
                item["static_status"] = "verified"
                item["remaining_holdouts"] = []

    cases.append(("A09 promoted verified", lambda s, q, g, n: promote(s, "A09")))
    cases.append(("A11 promoted verified", lambda s, q, g, n: promote(s, "A11")))

    def close_c04(s, q, g, n):
        for item in s["items"]:
            if item.get("id") == "C04":
                item["disposition"] = "contract_closed"
                item["remaining_holdouts"] = []
    cases.append(("C04 camera closed", close_c04))
    cases.append(("B owner approved", lambda s, q, g, n: n["entries"][0].__setitem__("status", "approved")))
    cases.append(("B runtime true", lambda s, q, g, n: n["entries"][0].__setitem__("runtime_observation_recorded", True)))

    def clear_holdout(s, q, g, n):
        for item in s["items"]:
            if item.get("id") == "A01":
                item["remaining_holdouts"] = []
    cases.append(("holdout emptied", clear_holdout))

    def bad_landing(s, q, g, n):
        for item in s["items"]:
            if item.get("id") == "C01":
                item["landing_phase"] = "P9"
    cases.append(("invalid landing phase", bad_landing))
    cases.append(("P1 required input missing", lambda s, q, g, n: q["required_inputs"][0].__setitem__("path", "Docs/recon/does-not-exist.md")))
    cases.append(("P1 HFL formal admitted", lambda s, q, g, n: q["allowed_formal_semantics"].append("A09")))

    failures = []
    for name, fn in cases:
        try:
            found = mutate(fn)
        except Exception as exc:  # a mutation that crashes is not a valid rejection
            failures.append(f"{name}: validator crashed: {exc}")
            continue
        if not found:
            failures.append(f"{name}: accepted a false gate")
    if failures:
        return len(cases), failures
    return len(cases) - len(failures), []


def main() -> int:
    if any(arg != "--all" for arg in sys.argv[1:]):
        print("usage: py Tools/audit_p0_stage.py --all", file=sys.stderr)
        return 2
    try:
        stage = load_json(STAGE_PATH)
        p1 = load_json(P1_PATH)
        gaps = load_json(GAPS_PATH)
        b = load_json(B_PATH)
    except Exception as exc:
        print(f"P0_STAGE: FAIL cannot load inputs: {exc}")
        return 1
    rejected, failures = run_self_tests(stage, p1, gaps, b)
    if failures:
        for failure in failures:
            print(f"SELF-TEST: {failure}", file=sys.stderr)
        print("P0_STAGE: SELF-TEST FAILED")
        return 1
    print(f"P0_STAGE: SELF-TEST {rejected} false gates rejected")
    errors = validate(stage, p1, gaps, b)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        print(f"P0_STAGE: FAIL errors={len(errors)}")
        return 1
    print("P0_STAGE: PASS cards=11 items=26 static=16 needs_owner=10 gate=pass p1_ready=true")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
