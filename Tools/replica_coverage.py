"""Replica coverage matrix: validate Docs/plans/replica-coverage.json and render Docs/REPLICA-COVERAGE.md.

The coverage matrix is the single "how much of the client is replicated" ledger
(Docs/plans/replica-global-plan.md).  Each row is one client feature unit, not a task card:

    id / milestone / name / status / evidence_level / baseline_2026 / evidence (+ verify/expect/notes)

Usage:
    py Tools/replica_coverage.py --write    # validate, then render Docs/REPLICA-COVERAGE.md
    py Tools/replica_coverage.py --check    # validate and verify the markdown matches the JSON (default)

Exit 0 when the ledger is valid; 1 on problems.  Expected PASS line:
    REPLICA_COVERAGE: PASS units=<N> m0=<n> m1=<n> m2=<n> m3=<n> x=<n> unverified_claims=0
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "Docs" / "plans" / "replica-coverage.json"
DOC = ROOT / "Docs" / "REPLICA-COVERAGE.md"

STATUS_ORDER = ["not_started", "extracted", "implemented", "readback_verified",
                "original_verified", "blocked"]
VERIFIED = {"readback_verified", "original_verified"}
EVIDENCE_LEVELS = {"static_extract", "derived", "runtime_observed", "none"}
BASELINE_VALUES = {"identical", "pending_diff", "differs", "2026_only", "n/a"}
MILESTONE_IDS = ["M0", "M1", "M2", "M3", "X"]
REQUIRED_UNIT_KEYS = ("id", "milestone", "name", "status", "evidence_level",
                      "baseline_2026", "evidence")
ID_RE = re.compile(r"^[MX][0-9]?\.[A-Z0-9_.]+$")


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def validate(data: dict) -> list[str]:
    problems: list[str] = []
    if data.get("schema_version") != 1:
        problems.append("schema_version must be 1")
    for key in ("project", "updated"):
        if not data.get(key):
            problems.append("missing %s" % key)

    baseline = data.get("baseline") or {}
    for key in ("target", "client_dir", "version", "decision", "equivalent_evidence_source"):
        if not baseline.get(key):
            problems.append("baseline.%s is required" % key)

    statuses = data.get("statuses") or {}
    for status in STATUS_ORDER:
        if not statuses.get(status):
            problems.append("statuses.%s label is required" % status)
    for status in statuses:
        if status not in STATUS_ORDER:
            problems.append("statuses has unknown status %r" % status)

    milestones = data.get("milestones") or []
    ids = [m.get("id") for m in milestones]
    if ids != MILESTONE_IDS:
        problems.append("milestones must be %s in order, got %s" % (MILESTONE_IDS, ids))
    for milestone in milestones:
        for key in ("id", "name", "goal", "exit"):
            if not milestone.get(key):
                problems.append("milestone %s: missing %s" % (milestone.get("id"), key))

    units = data.get("units") or []
    if not units:
        problems.append("units is empty")
    seen: set[str] = set()
    for index, unit in enumerate(units):
        label = unit.get("id") or "units[%d]" % index
        for key in REQUIRED_UNIT_KEYS:
            if key not in unit or unit.get(key) is None:
                problems.append("%s: missing %s" % (label, key))
        uid = unit.get("id") or ""
        if uid in seen:
            problems.append("%s: duplicate id" % label)
        seen.add(uid)
        if uid and not ID_RE.match(uid):
            problems.append("%s: id must look like M0.LOGIN.SCENE or X.BASELINE.DIFF" % label)
        milestone = unit.get("milestone")
        if milestone not in MILESTONE_IDS:
            problems.append("%s: unknown milestone %r" % (label, milestone))
        elif uid and not uid.startswith(milestone + "."):
            problems.append("%s: id prefix does not match milestone %s" % (label, milestone))
        status = unit.get("status")
        if status not in STATUS_ORDER:
            problems.append("%s: invalid status %r" % (label, status))
            continue
        if unit.get("evidence_level") not in EVIDENCE_LEVELS:
            problems.append("%s: invalid evidence_level %r" % (label, unit.get("evidence_level")))
        if unit.get("baseline_2026") not in BASELINE_VALUES:
            problems.append("%s: invalid baseline_2026 %r" % (label, unit.get("baseline_2026")))
        if status in VERIFIED:
            for key in ("verify", "expect"):
                if not (unit.get(key) or "").strip():
                    problems.append("%s: status %s requires %s (command + expected output)" % (label, status, key))
        if status == "original_verified" and unit.get("evidence_level") != "runtime_observed":
            problems.append("%s: original_verified needs evidence_level=runtime_observed" % label)
        if status not in ("not_started", "blocked") and not (unit.get("evidence") or "").strip():
            problems.append("%s: status %s requires evidence" % (label, status))
        if unit.get("verify") and not (unit.get("expect") or "").strip():
            problems.append("%s: verify is set without expect" % label)
    return problems


def summary(data: dict) -> str:
    units = data.get("units") or []
    per = Counter(u.get("milestone") for u in units)
    unverified = sum(1 for u in units if u.get("status") in VERIFIED
                     and not ((u.get("verify") or "").strip() and (u.get("expect") or "").strip()))
    return ("REPLICA_COVERAGE: PASS units=%d m0=%d m1=%d m2=%d m3=%d x=%d unverified_claims=%d"
            % (len(units), per.get("M0", 0), per.get("M1", 0), per.get("M2", 0),
               per.get("M3", 0), per.get("X", 0), unverified))


def cell(value) -> str:
    text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", " ").strip()


def render(data: dict) -> str:
    statuses = data.get("statuses") or {}
    baseline = data.get("baseline") or {}
    milestones = data.get("milestones") or []
    units = data.get("units") or []
    lines: list[str] = []
    lines.append("# 复刻覆盖矩阵 v0（2026 已装版基准）")
    lines.append("")
    lines.append("> **本文件由 `Tools/replica_coverage.py --write` 从 `Docs/plans/replica-coverage.json` 生成，不要手改。**")
    lines.append("> 要更新：改 JSON（单元/状态/证据），再跑 `py Tools/replica_coverage.py --write`，`--check` 验证。")
    lines.append("> 全局计划：`Docs/plans/replica-global-plan.md`；运行时观察清单：`Docs/plans/runtime-observation-checklist.md`。")
    lines.append("")
    lines.append("## 基准")
    lines.append("")
    lines.append("- 验收基准：`%s`（%s，`%s`），决策 `%s`"
                 % (baseline.get("target"), baseline.get("client_dir"),
                    baseline.get("version"), baseline.get("decision")))
    lines.append("- 等价解码证据源：%s" % baseline.get("equivalent_evidence_source"))
    if baseline.get("diff_ledger"):
        lines.append("- 基准差异台账（pak）：`%s`（`py Tools/baseline_diff_2026.py --check`）" % baseline.get("diff_ledger"))
    if baseline.get("loose_diff_ledger"):
        lines.append("- 基准差异台账（散文件）：`%s`（`py Tools/baseline_diff_2026_loose.py --check`）" % baseline.get("loose_diff_ledger"))
    if baseline.get("triage"):
        lines.append("- 差异用途鉴定：`%s`（`py Tools/triage_diff_2026.py --check`）" % baseline.get("triage"))
    if baseline.get("unit_baseline"):
        lines.append("- 逐单元基线核对：`%s`（`py Tools/unit_baseline_reconcile.py --check`）" % baseline.get("unit_baseline"))
    if baseline.get("tables_diff"):
        lines.append("- C03 表 2026 对照：`%s`（`py Tools/c03_tables_2026_diff.py --check`）" % baseline.get("tables_diff"))
    if baseline.get("ui_data"):
        lines.append("- 前端 UI 数据 2026 差异：`%s`（`py Tools/ui_data_2026_diff.py --check`）" % baseline.get("ui_data"))
    lines.append("- 更新：%s" % data.get("updated"))
    lines.append("- `baseline_2026` 含义：`identical` = 该单元所用原版条目已证与 2026 已装包逐字节相同；"
                 "`pending_diff` = 该单元所用具体文件的 2026 差异尚未核对（不得写成 2026 一致）；"
                 "`differs` = 该单元所用原版文件已证 2026 与 2025 不同（需按 2026 重取/核对）；"
                 "`2026_only` = 2026 独有差异条目；`n/a` = 不适用（工程/流程单元）。")
    lines.append("")
    lines.append("## 状态定义")
    lines.append("")
    lines.append("| 状态 | 含义 |")
    lines.append("| --- | --- |")
    for status in STATUS_ORDER:
        lines.append("| `%s` | %s |" % (status, cell(statuses.get(status, ""))))
    lines.append("")
    lines.append("## 汇总")
    lines.append("")
    header = ["里程碑", "单元数"] + STATUS_ORDER
    lines.append("| " + " | ".join(header) + " |")
    lines.append("| " + " | ".join(["---"] * len(header)) + " |")
    counts = Counter()
    for milestone in milestones:
        rows = [u for u in units if u.get("milestone") == milestone.get("id")]
        bucket = Counter(u.get("status") for u in rows)
        counts.update(bucket)
        lines.append("| %s %s | %d | %s |" % (
            milestone.get("id"), cell(milestone.get("name")), len(rows),
            " | ".join(str(bucket.get(s, 0)) for s in STATUS_ORDER)))
    lines.append("| **合计** | **%d** | %s |" % (
        len(units), " | ".join("**%d**" % counts.get(s, 0) for s in STATUS_ORDER)))
    lines.append("")
    for milestone in milestones:
        mid = milestone.get("id")
        rows = [u for u in units if u.get("milestone") == mid]
        lines.append("## %s %s" % (mid, milestone.get("name")))
        lines.append("")
        lines.append("- 目标：%s" % milestone.get("goal"))
        lines.append("- 退出条件：%s" % milestone.get("exit"))
        lines.append("")
        if not rows:
            lines.append("（暂无单元）")
            lines.append("")
            continue
        lines.append("| 单元 | 名称 | 状态 | 级别 | 2026基线 | 验收命令 → 期望 | 证据与备注 |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- |")
        for unit in rows:
            verify = unit.get("verify") or ""
            expect = unit.get("expect") or ""
            if verify:
                gate = "`%s` → `%s`" % (verify, expect) if expect else "`%s`" % verify
            else:
                gate = "—"
            note = unit.get("evidence") or ""
            if (unit.get("notes") or "").strip():
                note = "%s；%s" % (note, unit.get("notes"))
            lines.append("| %s | %s | `%s` | %s | %s | %s | %s |" % (
                cell(unit.get("id")), cell(unit.get("name")), unit.get("status"),
                cell(unit.get("evidence_level")), cell(unit.get("baseline_2026")),
                cell(gate), cell(note)))
        lines.append("")
    lines.append("## 更新规则")
    lines.append("")
    lines.append("1. 单元是客户端功能单元，不是任务卡；新工作落进某个单元，或新增单元。")
    lines.append("2. `readback_verified` / `original_verified` 必须带可复制命令与期望输出；`original_verified` 还必须有 `runtime_observed` 证据（owner 批准的观察）。")
    lines.append("3. 只写已有证据的状态；证据日期/卡号写进 `evidence`。没把握就写 `implemented`/`extracted`，不得写 verified。")
    lines.append("4. `baseline_2026` 只有已证逐字节相同的条目才能写 `identical`；其余 `pending_diff`。")
    lines.append("5. 改完 JSON 跑 `py Tools/replica_coverage.py --write` 重新生成本文件，再 `--check` 确认一致。")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true", help="validate and render Docs/REPLICA-COVERAGE.md")
    parser.add_argument("--check", action="store_true", help="validate and verify the markdown is up to date")
    args = parser.parse_args(argv)
    write = args.write or not args.check

    if not LEDGER.exists():
        print("PROBLEM: missing %s" % LEDGER.relative_to(ROOT))
        print("REPLICA_COVERAGE: FAIL (missing ledger)")
        return 1
    try:
        data = load_json(LEDGER)
    except Exception as exc:  # noqa: BLE001 - audit reports parse failures
        print("PROBLEM: invalid ledger JSON: %s" % exc)
        print("REPLICA_COVERAGE: FAIL (invalid JSON)")
        return 1

    problems = validate(data)
    if problems:
        for problem in problems:
            print("PROBLEM: %s" % problem)
        print("REPLICA_COVERAGE: FAIL (%d issue(s))" % len(problems))
        return 1

    text = render(data)
    if write:
        with open(DOC, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
    else:
        if not DOC.exists():
            print("PROBLEM: missing %s (run --write)" % DOC.relative_to(ROOT))
            print("REPLICA_COVERAGE: FAIL (missing markdown)")
            return 1
        current = DOC.read_text(encoding="utf-8").replace("\r\n", "\n")
        if current != text:
            print("PROBLEM: %s is out of date with the JSON (run --write)" % DOC.relative_to(ROOT))
            print("REPLICA_COVERAGE: FAIL (markdown drift)")
            return 1

    print(summary(data))
    per_status = Counter(u.get("status") for u in data.get("units") or [])
    print("STATUS: " + " ".join("%s=%d" % (s, per_status.get(s, 0)) for s in STATUS_ORDER))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
