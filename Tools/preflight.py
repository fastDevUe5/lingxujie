"""Preflight: before any task, prove the editor log and the tooling are clean, and clean them first if not.

The owner's rule (2026-11-29): every task starts by checking whether the logs report a problem, and a reported
problem is fixed before new work begins - using the engine's own documented approach rather than a workaround.

This runs the two existing gates and turns them into one verdict, so the check cannot be skipped by forgetting
which script to run:

    1. Tools/log_scan.py       - hard failures plus new errors/warnings since the last rebuild
    2. Tools/audit_workflow.py - banned workflow patterns, editor-restart rate

    py Tools/preflight.py            # verdict, exit code = number of problems
    py Tools/preflight.py --quiet    # one line, for use inside other scripts

Exit codes: 0 clean, 1 problems reported by the log, 2 problems reported by the workflow audit.
"""

import os
import re
import subprocess
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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

    if quiet:
        total = log_problems + flow_problems + retro_problems
        print("PREFLIGHT: %s (log %d, workflow %d, retro %d)"
              % ("ready" if total == 0 else "blocked", log_problems, flow_problems, retro_problems))
        return 0 if total == 0 else max(1, log_problems or flow_problems or retro_problems)

    print("== preflight ==")
    print("  log problems      : %d" % log_problems)
    print("  workflow problems : %d" % flow_problems)
    print("  retro problems    : %d" % retro_problems)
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
    print()
    if log_problems == 0 and flow_problems == 0 and retro_problems == 0:
        print("PREFLIGHT: ready")
        return 0
    print("PREFLIGHT: blocked")
    if log_problems:
        return 1
    if flow_problems:
        return 2
    return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
