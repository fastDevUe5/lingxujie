"""Keep the collaboration workflow self-improving.

Every time we hit a mistake worth remembering, add a lesson. A lesson must name the evidence, the
rule that prevents it, and - whenever possible - a machine check that proves the rule. The tool
regenerates Docs/WORKFLOW-CORE.md from the lesson file, so the next session reads the distilled core
instead of rediscovering it.

    py Tools/retro.py add --area character --title "..." --evidence "..." \
        --rule "..." --check "Tools/character_check.py -> TOTAL: OK"
    py Tools/retro.py check
    py Tools/retro.py report
    py Tools/retro.py stats

Data lives in Docs/workflow/lessons.json (UTF-8, reviewable in git). Status:
  enforced   - a tool or gate enforces the rule
  documented - written down, not machine-checked yet
  debt       - known gap, must be paid down; shown in the core doc
"""

import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LESSONS = os.path.join(ROOT, "Docs", "workflow", "lessons.json")
CORE = os.path.join(ROOT, "Docs", "WORKFLOW-CORE.md")
STATUSES = ("enforced", "documented", "debt")
LEVELS = ("measured", "reproduced", "observed", "hypothesis")


def load():
    if not os.path.exists(LESSONS):
        return []
    with open(LESSONS, encoding="utf-8") as handle:
        return json.load(handle)


def save(lessons):
    os.makedirs(os.path.dirname(LESSONS), exist_ok=True)
    with open(LESSONS, "w", encoding="utf-8") as handle:
        json.dump(lessons, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def add(args):
    lessons = load()
    next_id = "L%03d" % (len(lessons) + 1)
    lesson = {
        "id": next_id,
        "date": args.date or datetime.date.today().isoformat(),
        "area": args.area,
        "title": args.title,
        "evidence": args.evidence,
        "rule": args.rule,
        "check": args.check or "",
        "repro": args.repro or "",
        "second_check": args.second_check or "",
        "evidence_level": args.evidence_level,
        "status": args.status,
        "repeats": 1,
    }
    lessons.append(lesson)
    save(lessons)
    print("added %s: %s" % (next_id, args.title))
    return 0


def check(_args):
    lessons = load()
    problems = []
    ids = set()
    for lesson in lessons:
        for field in ("id", "date", "area", "title", "evidence", "rule", "status"):
            if not lesson.get(field):
                problems.append("%s missing %s" % (lesson.get("id", "?"), field))
        if lesson.get("id") in ids:
            problems.append("duplicate id %s" % lesson.get("id"))
        ids.add(lesson.get("id"))
        if lesson.get("status") not in STATUSES:
            problems.append("%s bad status %s" % (lesson.get("id"), lesson.get("status")))
        level = lesson.get("evidence_level", "observed")
        if level not in LEVELS:
            problems.append("%s bad evidence_level %s" % (lesson.get("id"), level))
        if lesson.get("status") == "enforced":
            if level not in ("measured", "reproduced"):
                problems.append("%s enforced but evidence_level=%s (need measured/reproduced)" % (
                    lesson.get("id"), level))
            if not lesson.get("check"):
                problems.append("%s enforced but has no check" % lesson.get("id"))
            if not lesson.get("repro"):
                problems.append("%s enforced but has no repro command" % lesson.get("id"))
            if not lesson.get("second_check"):
                problems.append("%s enforced but has no independent second_check" % lesson.get("id"))
        if level == "hypothesis" and lesson.get("status") != "debt":
            problems.append("%s hypothesis must be status=debt (never a rule)" % lesson.get("id"))
    debt = [lesson["id"] for lesson in lessons if lesson.get("status") == "debt"]
    print("lessons: %d (enforced=%d, documented=%d, debt=%d)" % (
        len(lessons),
        sum(1 for lesson in lessons if lesson.get("status") == "enforced"),
        sum(1 for lesson in lessons if lesson.get("status") == "documented"),
        len(debt)))
    if debt:
        print("debt: %s" % " ".join(debt))
    if problems:
        for problem in problems:
            print("PROBLEM: %s" % problem)
        print("RESULT: %d problem(s)" % len(problems))
        return 1
    print("RESULT: OK")
    return 0


def report(_args):
    lessons = load()
    by_area = {}
    for lesson in lessons:
        by_area.setdefault(lesson["area"], []).append(lesson)
    lines = [
        "# 协作工作流核心（由 Tools/retro.py report 生成）",
        "",
        "> 每会话开工先读这一页。它是 `Docs/workflow/lessons.json` 的蒸馏版；",
        "> 改规则请 `py Tools/retro.py add ...` 后重跑 `report`，不要只改这里。",
        "",
        "> **证据标准**：只有 `measured`（直接测量）或 `reproduced`（独立复现）",
        "> 才能成为 `enforced` 规则；`observed` 只能写 `documented`，",
        "> `hypothesis` 只能进 `debt`，永远不会出现在下面的规则表里。",
        "",
        "## 最高优先规则",
        "",
    ]
    status_order = {"enforced": 0, "documented": 1, "debt": 2}
    for area in sorted(by_area):
        rules = [lesson for lesson in by_area[area]
                 if lesson.get("evidence_level", "observed") != "hypothesis"]
        if not rules:
            continue
        lines.append("### %s" % area)
        lines.append("")
        lines.append("| ID | 证据 | 教训 | 规则 | 检查 / 独立验证 | 状态 |")
        lines.append("| --- | --- | --- | --- | --- | --- |")
        for lesson in sorted(rules, key=lambda item: (status_order[item["status"]], item["id"])):
            checks = lesson["check"].replace("|", "/") or "—"
            if lesson.get("second_check"):
                checks += " + " + lesson["second_check"].replace("|", "/")
            lines.append("| %s | %s | %s | %s | %s | %s |" % (
                lesson["id"], lesson.get("evidence_level", "observed"),
                lesson["title"].replace("|", "/"),
                lesson["rule"].replace("|", "/"),
                checks,
                lesson["status"]))
        lines.append("")
    hypotheses = [lesson for lesson in lessons
                  if lesson.get("evidence_level", "observed") == "hypothesis"]
    if hypotheses:
        lines.append("## 假设（不得当规则）")
        lines.append("")
        for lesson in hypotheses:
            lines.append("- **%s** %s：%s（证据：%s）" % (
                lesson["id"], lesson["title"], lesson["rule"], lesson["evidence"]))
        lines.append("")
    debt = [lesson for lesson in lessons if lesson["status"] == "debt"]
    if debt:
        lines.append("## 未还的技术债")
        lines.append("")
        for lesson in debt:
            lines.append("- **%s** %s：%s" % (lesson["id"], lesson["title"], lesson["rule"]))
        lines.append("")
    lines.append("## 重复错误升级")
    lines.append("")
    lines.append("同一 area 出现两条以上 `enforced` 教训时，`stats` 会提示；")
    lines.append("第三条同类错误必须升级为硬规则或新增机器检查，不能只写文档。")
    lines.append("")
    with open(CORE, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    print("wrote %s (%d lessons)" % (CORE, len(lessons)))
    return 0


def stats(_args):
    lessons = load()
    areas = {}
    for lesson in lessons:
        areas.setdefault(lesson["area"], []).append(lesson)
    for area in sorted(areas):
        enforced = sum(1 for lesson in areas[area] if lesson["status"] == "enforced")
        print("%-14s lessons=%d enforced=%d" % (area, len(areas[area]), enforced))
        if enforced >= 3:
            print("  ESCALATE: %s has %d enforced lessons - add a single hard gate" % (area, enforced))
    print("RESULT: OK")
    return 0


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    add_parser = sub.add_parser("add")
    add_parser.add_argument("--area", required=True)
    add_parser.add_argument("--title", required=True)
    add_parser.add_argument("--evidence", required=True)
    add_parser.add_argument("--rule", required=True)
    add_parser.add_argument("--check", default="")
    add_parser.add_argument("--repro", default="",
                            help="command that reproduces the measurement")
    add_parser.add_argument("--second-check", default="",
                            help="independent check (different tool/path) for a key rule")
    add_parser.add_argument("--evidence-level", choices=LEVELS, default="observed",
                            help="measured/reproduced can become enforced; observed/hypothesis cannot")
    add_parser.add_argument("--status", choices=STATUSES, default="documented")
    add_parser.add_argument("--date")
    add_parser.set_defaults(func=add)
    for name, func in (("check", check), ("report", report), ("stats", stats)):
        sub.add_parser(name).set_defaults(func=func)
    args = parser.parse_args(argv[1:])
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
