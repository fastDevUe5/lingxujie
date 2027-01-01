"""Preflight: before any task, prove the editor log and the tooling are clean, and clean them first if not.

The owner's rule (2026-11-29): every task starts by checking whether the logs report a problem, and a reported
problem is fixed before new work begins - using the engine's own documented approach rather than a workaround.

This runs the existing gates and turns them into one verdict, so the check cannot be skipped by forgetting
which script to run:

    1. Tools/log_scan.py          - hard failures plus new errors/warnings since the last rebuild
    2. Tools/audit_workflow.py    - banned workflow patterns (restart ceiling cancelled by owner 2027-01-02)
    3. Tools/retro.py check       - the lesson file stays valid
    4. Docs/workflow/current.json - the handoff pointer parses, its task card is a complete
       contract (required sections, status matches the pointer, runnable acceptance block),
       and a done pointer lists next_candidates instead of leaving the next step implicit
    5. Tools/kb_status.py --changed - every UE5 note you touched carries a status line
    6. Tools/audit_stage_contacts.py --frames 3 - staged select characters vs the fixed-source 103
       geometry (LXJ-785): no rigid penetration, floor / support / stool anchor rules

    py Tools/preflight.py            # verdict, exit code = number of problem groups
    py Tools/preflight.py --quiet    # one line, for use inside other scripts

Exit codes: 0 clean, 1 log, 2 workflow, 3 lessons, 4 handoff pointer, 5 knowledge base, 6 contacts.
"""

import json
import os
import re
import subprocess
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HANDOFF = os.path.join(PROJECT, "Docs", "workflow", "current.json")
HANDOFF_STATUSES = ("ready", "in_progress", "blocked", "done")
CARD_SECTIONS = ("唯一目标", "允许修改", "禁止", "执行步骤", "验收命令与期望",
                 "覆盖范围与盲区", "止损", "交接")
# Tools/bin/py is a shell wrapper, so subprocess cannot exec it: prefer a real python.exe and fall
# back to the interpreter that is running this script.
PY = os.path.join(PROJECT, "Tools", "bin", "py.exe")
if not os.path.exists(PY):
    PY = sys.executable
ORIGINAL_ASSET_LINE = re.compile(r"^>\s*原资产修改[：:]\s*(.+?)\s*$", re.M)


def run(script, args=()):
    result = subprocess.run([PY, os.path.join(PROJECT, "Tools", script)] + list(args),
                            cwd=PROJECT, capture_output=True, text=True)
    return result.returncode, (result.stdout or "") + (result.stderr or "")


def count(text, pattern):
    match = re.search(pattern, text)
    return int(match.group(1)) if match else None


def card_status(text):
    """First backticked token on the '> 状态：' line: ready / in_progress / blocked / done."""
    for line in text.splitlines():
        match = re.match(r"^>\s*状态[：:]\s*`?([^`\s（(]+)", line)
        if match:
            return match.group(1).strip()
    return None


def check_card(path, expected_status=None):
    """A task card is a contract: required sections, matching status, runnable acceptance block."""
    if not os.path.exists(path):
        return ["task card does not exist: %s" % path]
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except OSError as error:
        return ["task card cannot be read: %s (%s)" % (path, error)]
    problems = []
    for section in CARD_SECTIONS:
        if not re.search(r"^##\s*" + re.escape(section), text, re.M):
            problems.append("%s missing section: ## %s" % (path, section))
    status = card_status(text)
    if status is None:
        problems.append("%s has no '> 状态：`...`' line" % path)
    elif status not in HANDOFF_STATUSES:
        problems.append("%s status %r is not one of %s"
                        % (path, status, "/".join(HANDOFF_STATUSES)))
    elif expected_status and status != expected_status:
        # Completing a block commits the card as done while current.json still names it as
        # next_task; the handoff pointer commit then moves current.json to done. The reverse
        # (pointer done but card not done) stays a problem.
        if not (status == "done" and expected_status != "done"):
            problems.append("%s status %r does not match current.json status %r"
                            % (path, status, expected_status))
    acceptance = re.search(r"^##\s*验收命令与期望[^\n]*\n(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    if acceptance and "```" not in acceptance.group(1):
        problems.append("%s acceptance section has no fenced command block" % path)
    # 2026-12-31 owner: every card must declare whether it modifies original assets;
    # an honest "是" is only accepted with an explicit owner approval on the same line.
    asset_line = ORIGINAL_ASSET_LINE.search(text)
    if asset_line is None:
        problems.append("%s has no '> 原资产修改：`否`' line (AGENTS.md original-asset rule)" % path)
    else:
        value = asset_line.group(1).strip()
        # strip inline-code / bold decoration so `是` / **是** are read as the answer,
        # not as a literal backtick that would slip past the owner-approval check.
        answer = value.strip("`* \t")
        if answer.startswith("是") and "owner 批准" not in value:
            problems.append("%s declares original-asset modification without 'owner 批准：...' on the same line"
                            % path)
    return problems


def validate_handoff_data(data):
    """Machine rules for the 'what now' pointer."""
    problems = []
    status = data.get("status")
    if status not in HANDOFF_STATUSES:
        problems.append("status %r is not one of %s" % (status, "/".join(HANDOFF_STATUSES)))
    last = data.get("last_completed")
    if (not isinstance(last, dict) or not last.get("id") or not last.get("summary")
            or not last.get("verified")):
        problems.append("last_completed needs id/summary/verified")
    elif last.get("file"):
        # A card-writing block records the new card in last_completed while it is still the
        # next_task (status ready/in_progress/blocked). Only a done pointer must name a done card.
        expected = "done" if status == "done" else None
        problems.extend(check_card(os.path.join(PROJECT, last["file"]), expected))
    if status == "blocked":
        blocked = data.get("blocked")
        if not isinstance(blocked, dict) or not blocked.get("reason"):
            problems.append("status=blocked needs blocked.reason")
    if status == "done":
        if data.get("next_task"):
            problems.append("status=done must not set next_task "
                            "(set status to the next card's status instead)")
        candidates = data.get("next_candidates")
        if candidates is None:
            problems.append("status=done needs next_candidates (list; empty only with owner_instruction)")
        elif not isinstance(candidates, list):
            problems.append("next_candidates must be a list")
        else:
            for candidate in candidates:
                if not isinstance(candidate, dict) or not candidate.get("scope"):
                    problems.append("every next_candidates entry needs scope")
            if not candidates and not (data.get("owner_instruction") or "").strip():
                problems.append("status=done with no next_candidates needs owner_instruction")
    else:
        task = data.get("next_task") or {}
        path = task.get("file")
        if not path:
            problems.append("next_task.file is empty")
        elif not os.path.exists(os.path.join(PROJECT, path)):
            problems.append("next_task.file does not exist: %s" % path)
        else:
            problems.extend(check_card(os.path.join(PROJECT, path), status))
        if not task.get("objective"):
            problems.append("next_task.objective is empty")
    return problems


def check_handoff():
    """Docs/workflow/current.json is the 'what now' pointer (borrowed from the Wuxia workflow).

    The evidence stays in NEXT-SESSION.md and the task card itself; this gate only checks that
    the pointer is usable and that the card it names is a complete contract.
    """
    if not os.path.exists(HANDOFF):
        return 1, ["missing Docs/workflow/current.json"]
    try:
        with open(HANDOFF, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as error:
        return 1, ["Docs/workflow/current.json is not valid JSON: %s" % error]
    problems = validate_handoff_data(data)
    return len(problems), problems


def main(argv):
    quiet = "--quiet" in argv

    log_code, log_out = run("log_scan.py")
    log_problems = count(log_out, r"RESULT:\s*(\d+)\s*problem")
    if log_problems is None:
        log_problems = 1 if log_code != 0 else 0

    flow_code, flow_out = run("audit_workflow.py")
    flow_problems = count(flow_out, r"RESULT:\s*(\d+)\s*workflow problem")
    if flow_problems is None:
        flow_problems = 1 if flow_code != 0 else 0

    retro_code, retro_out = run("retro.py", ["check"])
    retro_problems = count(retro_out, r"RESULT:\s*(\d+)\s*problem")
    if retro_problems is None:
        retro_problems = 1 if retro_code != 0 else 0

    handoff_problems, handoff_lines = check_handoff()

    kb_code, kb_out = run("kb_status.py", ["--changed"])
    kb_problems = count(kb_out, r"RESULT:\s*(\d+)\s*problem")
    if kb_problems is None:
        kb_problems = 1 if kb_code != 0 else 0

    contacts_code, contacts_out = run("audit_stage_contacts.py", ["--frames", "3"])
    contacts_ok = contacts_code == 0 and ("STAGE_CONTACTS: PASS" in contacts_out)
    contacts_problems = 0 if contacts_ok else 1

    total = log_problems + flow_problems + retro_problems + handoff_problems + kb_problems + contacts_problems
    if quiet:
        print("PREFLIGHT: %s (log %d, workflow %d, retro %d, handoff %d, kb %d, contacts %d)"
              % ("ready" if total == 0 else "blocked", log_problems, flow_problems,
                 retro_problems, handoff_problems, kb_problems, contacts_problems))
        return 0 if total == 0 else max(1, log_problems or flow_problems or retro_problems
                                        or handoff_problems or kb_problems or contacts_problems)

    print("== preflight ==")
    print("  log problems      : %d" % log_problems)
    print("  workflow problems : %d" % flow_problems)
    print("  retro problems    : %d" % retro_problems)
    print("  handoff problems  : %d" % handoff_problems)
    print("  kb status problems: %d" % kb_problems)
    print("  contact problems  : %d" % contacts_problems)
    if log_problems:
        print()
        print("  the log gate is not clean - fix these BEFORE starting new work:")
        for line in log_out.splitlines():
            if line.startswith("  !!") or line.strip().startswith(("NEW", "OVER")):
                print("   " + line.rstrip())
        print("  handling order: engine source in Program Files, then official docs, then measurement.")
        print("  a workaround is not a fix; if the cause is unknown, record it as 'not investigated' instead.")
    if flow_problems:
        print()
        print("  the workflow gate is not clean:")
        for line in flow_out.splitlines():
            if "PROBLEM" in line:
                print("   " + line.rstrip())
    if retro_problems:
        print()
        print("  the retro lesson file is not valid (Tools/retro.py check):")
        for line in retro_out.splitlines():
            if "PROBLEM" in line:
                print("   " + line.rstrip())
    if handoff_problems:
        print()
        print("  the handoff pointer is not usable (Docs/workflow/current.json):")
        for line in handoff_lines:
            print("   - " + line)
    if kb_problems:
        print()
        print("  a UE5 note you touched has no status line (Tools/kb_status.py --changed):")
        for line in kb_out.splitlines():
            if "PROBLEM" in line:
                print("   " + line.rstrip())
        print("  add one line under the H1: > **状态：现行｜YYYY-MM-DD 复核**")
    if contacts_problems:
        print()
        print("  a staged select character penetrates fixed-source 103 geometry (Tools/audit_stage_contacts.py):")
        for line in contacts_out.splitlines():
            if line.startswith("VIOLATION") or line.startswith("STAGE_CONTACTS"):
                print("   " + line.rstrip())
        print("  fix the placement in SELECT_SEAT_SPECS / SelectSeatActorZ (Tools/fit_select_seats.py), not the gate.")
    print()
    if not (log_problems or flow_problems or retro_problems or handoff_problems or kb_problems or contacts_problems):
        print("PREFLIGHT: ready")
        return 0
    print("PREFLIGHT: blocked")
    if log_problems:
        return 1
    if flow_problems:
        return 2
    if retro_problems:
        return 3
    if handoff_problems:
        return 4
    if kb_problems:
        return 5
    return 6


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
