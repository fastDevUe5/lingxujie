"""Audit the original-client replica plan ledger.

Checks the machine-readable plan/ledger consistency only. It does not prove
emulation semantics or inspect UE assets.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "Docs" / "plans" / "original-client-replica-gaps.json"

EXPECTED_PHASES = ["P0", "P1", "P2", "P3", "P4"]
EXPECTED_DIMENSIONS = ["资产加载", "角色", "场景", "动画", "UI", "操作", "玩法", "存档"]
EXPECTED_GAPS = [f"C{i:02d}" for i in range(1, 5)] + [f"A{i:02d}" for i in range(1, 13)] + [f"B{i:02d}" for i in range(1, 11)]
EXPECTED_B = [f"B{i:02d}" for i in range(1, 11)]
EXPECTED_STATIC_A = {
    "A01": "verified", "A02": "verified", "A03": "verified", "A04": "verified",
    "A05": "verified", "A06": "verified", "A07": "verified", "A08": "verified",
    "A09": "hypothesis_only", "A10": "verified", "A11": "hypothesis_only", "A12": "verified",
}
EXPECTED_STATIC_ORDER = ["C01", "C02", "C03", "C04", "A01", "A07", "A08", "A02", "A03", "A04", "A05", "A06", "A10", "A12", "A09", "A11"]
EXPECTED_P0_TASKS = [f"LXJ-{n}" for n in range(697, 708)]
VALID_TASK_STATUS = {"pending", "active", "blocked", "done"}


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strict", action="store_true", help="also require every P0 card done with card/report files")
    args = parser.parse_args()
    problems: list[str] = []

    if not LEDGER.exists():
        print(f"PROBLEM: missing {LEDGER.relative_to(ROOT)}")
        print("ORIGINAL_CLIENT_PLAN: FAIL (missing ledger)")
        return 1
    try:
        data = load_json(LEDGER)
    except Exception as exc:  # noqa: BLE001 - audit reports parse failures
        print(f"PROBLEM: invalid ledger JSON: {exc}")
        print("ORIGINAL_CLIENT_PLAN: FAIL (invalid JSON)")
        return 1

    policy = data.get("asset_policy") or {}
    if policy.get("sole_source") != ["mod", "anm", "tga", "chx", "bin"]:
        problems.append("asset_policy.sole_source must be mod/anm/tga/chx/bin")
    if policy.get("pipeline") != ["deterministic_import", "ue_native_assets", "runtime_consumption"]:
        problems.append("asset_policy.pipeline must be deterministic_import/ue_native_assets/runtime_consumption")
    if policy.get("self_produced_replacement_allowed") is not False:
        problems.append("self-produced replacement must be forbidden")
    if policy.get("placeholder_delivery_allowed") is not False:
        problems.append("placeholder delivery must be forbidden")
    if policy.get("delete_or_migrate_block_fixtures") is not False:
        problems.append("block fixtures must not be deleted or migrated")

    plan_rel = data.get("plan", "")
    plan_path = ROOT / plan_rel
    if not plan_path.exists():
        problems.append(f"plan file missing: {plan_rel}")
        plan_text = ""
    else:
        plan_text = plan_path.read_text(encoding="utf-8-sig")
    for key, rel in (data.get("source_baseline") or {}).items():
        if key == "static_evidence_audit":
            continue
        if not rel or not (ROOT / rel).exists():
            problems.append(f"source_baseline.{key} missing: {rel}")

    phases = data.get("phases") or []
    phase_ids = [p.get("id") for p in phases]
    if phase_ids != EXPECTED_PHASES:
        problems.append(f"phases must be {EXPECTED_PHASES}, got {phase_ids}")
    for phase in phases:
        for field in ("title", "goal", "entry_gate", "exit_gate"):
            if not phase.get(field):
                problems.append(f"phase {phase.get('id')}: missing {field}")

    dimensions = data.get("dimensions") or []
    dim_names = [d.get("name") for d in dimensions]
    if dim_names != EXPECTED_DIMENSIONS:
        problems.append(f"dimensions must be 8 named {EXPECTED_DIMENSIONS}, got {dim_names}")
    dim_ids: set[str] = set()
    for dim in dimensions:
        did = dim.get("id")
        if not did or did in dim_ids:
            problems.append(f"dimension id missing/duplicate: {did!r}")
        dim_ids.add(did)
        primary = dim.get("primary_phase")
        supporting = dim.get("supporting_phases") or []
        if primary not in EXPECTED_PHASES:
            problems.append(f"dimension {did}: invalid primary_phase {primary!r}")
        for phase in supporting:
            if phase not in EXPECTED_PHASES or phase == primary:
                problems.append(f"dimension {did}: invalid supporting phase {phase!r}")
        if not dim.get("gap") or not dim.get("acceptance"):
            problems.append(f"dimension {did}: gap/acceptance required")

    gaps = data.get("gaps") or []
    gap_ids = [g.get("id") for g in gaps]
    if gap_ids != EXPECTED_GAPS:
        problems.append(f"gaps must be exactly 26 canonical ids, got {gap_ids}")
    if len(set(gap_ids)) != len(gap_ids):
        problems.append("duplicate gap ids")
    by_id = {g.get("id"): g for g in gaps}
    b_gaps = [g for g in gaps if g.get("category") == "B"]
    if [g.get("id") for g in b_gaps] != EXPECTED_B:
        problems.append("B gaps must be B01-B10")
    for gap in gaps:
        gid = gap.get("id")
        category = gap.get("category")
        if category not in {"A", "B", "C"}:
            problems.append(f"gap {gid}: invalid category {category!r}")
        if gid and gid[0] != category:
            problems.append(f"gap {gid}: id prefix/category mismatch")
        if gap.get("primary_phase") not in EXPECTED_PHASES:
            problems.append(f"gap {gid}: invalid primary_phase")
        for phase in gap.get("supporting_phases") or []:
            if phase not in EXPECTED_PHASES or phase == gap.get("primary_phase"):
                problems.append(f"gap {gid}: invalid supporting phase {phase!r}")
        for field in ("title", "p0_treatment", "downstream_gate", "static_status"):
            if not gap.get(field):
                problems.append(f"gap {gid}: missing {field}")
        if gid and gid not in plan_text:
            problems.append(f"gap {gid}: not mentioned in plan {plan_rel}")
        if category == "C" and gap.get("static_status") != "partial":
            problems.append(f"gap {gid}: C static_status must stay partial")
        if category == "A" and gap.get("static_status") != EXPECTED_STATIC_A.get(gid):
            problems.append(f"gap {gid}: A static_status must stay {EXPECTED_STATIC_A.get(gid)!r}")
        if category == "B":
            if gap.get("static_status") != "needs_owner" or gap.get("needs_owner") is not True:
                problems.append(f"gap {gid}: B must be needs_owner with needs_owner=true")
            if gap.get("p0_task") != "LXJ-706":
                problems.append(f"gap {gid}: B request must map to LXJ-706")
        elif gap.get("needs_owner") is not False:
            problems.append(f"gap {gid}: non-B must have needs_owner=false")

    static_order = data.get("static_p0_order") or []
    if static_order != EXPECTED_STATIC_ORDER:
        problems.append(f"static_p0_order drifted: {static_order}")
    if len(static_order) != len(set(static_order)):
        problems.append("static_p0_order has duplicate ids")
    if set(static_order) - set(EXPECTED_GAPS):
        problems.append("static_p0_order contains unknown ids")
    if any(gid.startswith("B") for gid in static_order):
        problems.append("static_p0_order must not contain B items")

    tasks = data.get("p0_tasks") or []
    task_ids = [t.get("task_id") for t in tasks]
    if task_ids != EXPECTED_P0_TASKS:
        problems.append(f"p0_tasks must be LXJ-697..LXJ-707 in order, got {task_ids}")
    if len(tasks) != 11:
        problems.append(f"p0_tasks count must be 11, got {len(tasks)}")
    seen_kits: set[str] = set()
    seq_by_task: dict[str, int] = {}
    for index, task in enumerate(tasks, 1):
        tid = task.get("task_id")
        seq_by_task[tid] = index
        if task.get("sequence") != index:
            problems.append(f"task {tid}: sequence must be {index}")
        key = task.get("key")
        if not key or key in seen_kits:
            problems.append(f"task {tid}: missing/duplicate key {key!r}")
        seen_kits.add(key)
        if task.get("status") not in VALID_TASK_STATUS:
            problems.append(f"task {tid}: invalid status {task.get('status')!r}")
        if not task.get("title"):
            problems.append(f"task {tid}: missing title")
        for dep in task.get("depends_on") or []:
            if dep not in seq_by_task:
                # A forward reference is checked after all task ids are known.
                if dep not in EXPECTED_P0_TASKS:
                    problems.append(f"task {tid}: unknown dependency {dep!r}")
            elif seq_by_task[dep] >= index:
                problems.append(f"task {tid}: dependency {dep} is not earlier")
        for field in ("card", "report"):
            rel = task.get(field)
            if not rel:
                problems.append(f"task {tid}: missing {field}")
            elif task.get("status") == "done" and not (ROOT / rel).exists():
                problems.append(f"task {tid}: done but {field} missing: {rel}")
    for dep in ("LXJ-697",):
        if dep not in seq_by_task:
            problems.append(f"required dependency missing: {dep}")
    if data.get("execution_protocol", {}).get("first_card") != "LXJ-697":
        problems.append("execution_protocol.first_card must be LXJ-697")

    for gap in gaps:
        tid = gap.get("p0_task")
        if tid not in seq_by_task:
            problems.append(f"gap {gap.get('id')}: unknown p0_task {tid!r}")
    for phase in EXPECTED_PHASES:
        if f"{phase}：" not in plan_text and f"{phase}:" not in plan_text:
            problems.append(f"phase {phase}: not found in plan text")
    for phrase in ("C 类 4 条", "A 类 12 条", "needs_owner", "150", "不删除", "不迁移"):
        if phrase not in plan_text:
            problems.append(f"plan text missing required phrase/constraint: {phrase}")

    if args.strict:
        for task in tasks:
            if task.get("status") != "done":
                problems.append(f"strict: P0 task {task.get('task_id')} is not done")
            for field in ("card", "report"):
                if not task.get(field) or not (ROOT / task[field]).exists():
                    problems.append(f"strict: P0 task {task.get('task_id')} missing {field}")

    for problem in problems:
        print(f"PROBLEM: {problem}")
    if problems:
        print(f"ORIGINAL_CLIENT_PLAN: FAIL ({len(problems)} problem(s))")
        return 1
    print(
        "ORIGINAL_CLIENT_PLAN: PASS "
        f"dims={len(dimensions)} gaps={len(gaps)} phases={len(phases)} "
        f"p0_static={len(static_order)} needs_owner={len(b_gaps)} p0_tasks={len(tasks)}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
