"""Preflight: before any task, prove the editor log and the tooling are clean, and clean them first if not.

The owner's rule (2026-11-29): every task starts by checking whether the logs report a problem, and a reported
problem is fixed before new work begins - using the engine's own documented approach rather than a workaround.

This runs the existing gates and turns them into one verdict, so the check cannot be skipped by forgetting
which script to run:

    1. Tools/log_scan.py          - hard failures plus new errors/warnings since the last rebuild
    2. Tools/audit_workflow.py    - banned workflow patterns, editor-restart rate
    3. Tools/retro.py check       - the lesson file stays valid
    4. Docs/workflow/current.json - the handoff pointer parses and its task card exists
    5. Tools/kb_status.py --changed - every UE5 note you touched carries a status line

    py Tools/preflight.py            # verdict, exit code = number of problem groups
    py Tools/preflight.py --quiet    # one line, for use inside other scripts

Exit codes: 0 clean, 1 log, 2 workflow, 3 lessons, 4 handoff pointer, 5 knowledge base.
"""

import json
import os
import re
import subprocess
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HANDOFF = os.path.join(PROJECT, "Docs", "workflow", "current.json")
HANDOFF_STATUSES = ("ready", "in_progress", "blocked", "done")
# Tools/bin/py is a shell wrapper, so subprocess cannot exec it: prefer a real python.exe and fall
# back to the interpreter that is running this script.
PY = os.path.join(PROJECT, "Tools", "bin", "py.exe")
if not os.path.exists(PY):
    PY = sys.executable


def run(script, args=()):
    result = subprocess.run([PY, os.path.join(PROJECT, "Tools", script)] + list(args),
                            cwd=PROJECT, capture_output=True, text=True)
    return result.returncode, (result.stdout or "") + (result.stderr or "")


def count(text, pattern):
    match = re.search(pattern, text)
    return int(match.group(1)) if match else None


def check_handoff():
    """Docs/workflow/current.json is the 'what now' pointer (borrowed from the Wuxia workflow).

    It only has to be parseable and point at a task card that exists; the evidence stays in
    NEXT-SESSION.md and the task card itself.
    """
    if not os.path.exists(HANDOFF):
        return 1, ["missing Docs/workflow/current.json"]
    try:
        with open(HANDOFF, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as error:
        return 1, ["Docs/workflow/current.json is not valid JSON: %s" % error]

    problems = []
    status = data.get("status")
    if status not in HANDOFF_STATUSES:
        problems.append("status %r is not one of %s" % (status, "/".join(HANDOFF_STATUSES)))
    if status == "blocked":
        blocked = data.get("blocked")
        if not isinstance(blocked, dict) or not blocked.get("reason"):
            problems.append("status=blocked needs blocked.reason")
    if status != "done":
        task = data.get("next_task") or {}
        path = task.get("file")
        if not path:
            problems.append("next_task.file is empty")
        elif not os.path.exists(os.path.join(PROJECT, path)):
            problems.append("next_task.file does not exist: %s" % path)
        if not task.get("objective"):
            problems.append("next_task.objective is empty")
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

    total = log_problems + flow_problems + retro_problems + handoff_problems + kb_problems
    if quiet:
        print("PREFLIGHT: %s (log %d, workflow %d, retro %d, handoff %d, kb %d)"
              % ("ready" if total == 0 else "blocked", log_problems, flow_problems,
                 retro_problems, handoff_problems, kb_problems))
        return 0 if total == 0 else max(1, log_problems or flow_problems or retro_problems
                                        or handoff_problems or kb_problems)

    print("== preflight ==")
    print("  log problems      : %d" % log_problems)
    print("  workflow problems : %d" % flow_problems)
    print("  retro problems    : %d" % retro_problems)
    print("  handoff problems  : %d" % handoff_problems)
    print("  kb status problems: %d" % kb_problems)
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
    print()
    if not (log_problems or flow_problems or retro_problems or handoff_problems or kb_problems):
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
    return 5


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
