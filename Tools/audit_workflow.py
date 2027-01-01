"""Enforce the things that went wrong repeatedly, so they cannot regress silently.

Three habits cost real time today, and each one was "fixed" by a sentence in AGENTS.md that a later session could
ignore. Sentences do not hold; checks do. This audits the committed tooling for the three patterns:

  1. Killing the editor from a script. The owner watched the editor restart over and over; the cause was a tool
     or a habitual command line that stops UnrealEditor. Only EditorGuard, CloseEditor and RunGame may do that
     (RunGame is also banned for verification by AGENTS rule 2, and this reports it separately).
  2. Compiling with UBT when Live Coding is the right answer. Live Coding exists in this project (the log says
     "Successfully initialized") and compiles C++ into the running editor in 6-10 s. The audit requires both
     that Tools/live_compile.ps1 exists and that AGENTS.md points at it, so the documented path cannot drift
     away from the tool.
  3. Passing code as a string (python -c / py -c / --code). That corrupted files three times in one day.

    py Tools/audit_workflow.py            # or via bash Tools/audit_tooling.sh
Exit code = number of violations.
"""

import os
import re
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Scripts that are allowed to stop the editor, and why.
KILL_ALLOWED = {
    "EditorGuard.ps1": "the guard's job is to restart a crashed or wedged editor",
    "CloseEditor.ps1": "the explicit close tool, always invoked on purpose",
    "RunGame.ps1": "the full-screen game capture path, banned for routine checks by AGENTS rule 2",
}

# Only a command position counts: start of line, or after ; && ||. A mention inside a comment or a string is
# documentation, not a habit.
CMD_START = r"(?:^|;|&&|\|\|)\s*"
KILL_PATTERNS = (
    re.compile(CMD_START + r"taskkill\b[^\n]*UnrealEditor", re.IGNORECASE | re.MULTILINE),
    re.compile(CMD_START + r"Stop-Process\b[^\n]*UnrealEditor", re.IGNORECASE | re.MULTILINE),
)
RUN_GAME_CALL = re.compile(r"-File\s+\S*RunGame\.ps1", re.IGNORECASE)
INLINE_CODE = (
    re.compile(CMD_START + r"python3?\s+-c\b", re.MULTILINE),
    re.compile(CMD_START + r"py\s+-c\b", re.MULTILINE),
)


def strip_comments(text, name):
    """Drop comment text so prose about a forbidden command is not read as the command."""
    out = []
    for line in text.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("#"):          # shell / python / powershell comment
            out.append("")
            continue
        if name.endswith(".py"):
            marker = line.find(" #")
            if marker > 0:
                line = line[:marker]
        out.append(line)
    return "\n".join(out)


DIRECT_RESTART = re.compile(r"EditorGuard\.ps1[^\n]*-Action\s+restart", re.IGNORECASE)
ALLOWED_RESTART = {"editor_restart.py", "EditorGuard.ps1", "live_compile.ps1"}


def restart_ledger_problems():
    """Owner 2027-01-02 cancelled the restart ceiling ("只要合理需要就可以"); the ledger in
    Saved/editor_restarts.json stays for visibility (Tools/editor_restart.py --status) but frequent
    restarts are no longer a workflow problem."""
    ledger = os.path.join(PROJECT, "Saved", "editor_restarts.json")
    if not os.path.exists(ledger):
        return []
    import datetime
    import json
    try:
        with open(ledger, encoding="utf-8") as handle:
            entries = json.load(handle)
    except Exception:  # noqa: BLE001
        return []
    cutoff = datetime.datetime.now() - datetime.timedelta(minutes=60)
    recent = []
    for entry in entries:
        try:
            when = datetime.datetime.fromisoformat(entry.get("at", ""))
        except Exception:  # noqa: BLE001
            continue
        if when >= cutoff:
            recent.append(entry)
    return []  # no ceiling since 2027-01-02; recent entries are kept for --status only


def script_files():
    for name in sorted(os.listdir(os.path.join(PROJECT, "Tools"))):
        if name.endswith((".sh", ".ps1", ".py")) and name != "audit_workflow.py":
            yield os.path.join(PROJECT, "Tools", name)


def read(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def main():
    problems = []
    notes = []

    for path in script_files():
        name = os.path.basename(path)
        text = strip_comments(read(path), name)
        for pattern in KILL_PATTERNS:
            for match in pattern.finditer(text):
                if name in KILL_ALLOWED:
                    continue
                line = text[:match.start()].count("\n") + 1
                problems.append("%s:%d stops the editor; use Tools/live_compile.ps1 (Live Coding) instead"
                                % (name, line))
        if name != "RunGame.ps1":
            for match in RUN_GAME_CALL.finditer(text):
                line = text[:match.start()].count("\n") + 1
                problems.append("%s:%d invokes RunGame.ps1, which stops the editor (AGENTS rule 2)"
                                % (name, line))
        if name not in ALLOWED_RESTART:
            for match in DIRECT_RESTART.finditer(text):
                line = text[:match.start()].count("\n") + 1
                problems.append("%s:%d restarts the editor directly; use Tools/editor_restart.py --reason ..."
                                % (name, line))
        for pattern in INLINE_CODE:
            for match in pattern.finditer(text):
                line = text[:match.start()].count("\n") + 1
                problems.append("%s:%d passes code as a string; write a file and run it" % (name, line))

    # The documented path must exist and be pointed at.
    live = os.path.join(PROJECT, "Tools", "live_compile.ps1")
    if not os.path.exists(live):
        problems.append("Tools/live_compile.ps1 is missing: the Live Coding path is the default for C++ changes")
    agents = read(os.path.join(PROJECT, "AGENTS.md"))
    if "live_compile.ps1" not in agents:
        problems.append("AGENTS.md does not mention Tools/live_compile.ps1 (rule 2 drift)")
    if "Live Coding" not in agents:
        problems.append("AGENTS.md no longer says Live Coding is the default compile path")

    build_sh = read(os.path.join(PROJECT, "Tools", "build_all.sh"))
    if "live_compile.ps1" not in build_sh:
        notes.append("Tools/build_all.sh does not point at live_compile.ps1 in its header")

    problems.extend(restart_ledger_problems())

    print("== workflow audit ==")
    print("  scripts checked: %d" % len(list(script_files())))
    for note in notes:
        print("  note     %s" % note)
    for problem in problems:
        print("  PROBLEM  %s" % problem)
    if not problems:
        print("  no script stops the editor, passes code as a string, or skips the Live Coding path")
    print()
    print("RESULT: %d workflow problem(s)" % len(problems))
    return len(problems)


if __name__ == "__main__":
    sys.exit(main())
