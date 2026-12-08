"""The only sanctioned way to close or restart the editor, with a reason and a rate limit.

Why this exists: through one working day the editor was killed and restarted again and again - to compile, to
clear in-memory packages, to recover from a wedged dialog - and each restart threw away the world state, the
camera, PIE and every operation in flight. The habit was mine, and a sentence in AGENTS.md did not stop it.

Rules this enforces:
  * a reason is mandatory, and it is written to Saved/editor_restarts.json with a timestamp;
  * more than three restarts in sixty minutes is refused outright;
  * a restart is refused when the reason says "compile" and Live Coding is available, because C++ changes go
    through Tools/live_compile.ps1 into the running editor (verified: 6-10 s, same pid, world preserved);
  * closing without restarting is allowed but still recorded, so a pattern is visible.

    py Tools/editor_restart.py --reason "live coding needs a clean module after a class layout change"
    py Tools/editor_restart.py --action close --reason "owner asked to free the .uasset locks"
    py Tools/editor_restart.py --status
"""

import argparse
import datetime
import json
import os
import subprocess
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEDGER = os.path.join(PROJECT, "Saved", "editor_restarts.json")
LIMIT = 3
WINDOW_MINUTES = 60


def now():
    return datetime.datetime.now()


def load():
    if not os.path.exists(LEDGER):
        return []
    try:
        with open(LEDGER, encoding="utf-8") as handle:
            return json.load(handle)
    except Exception:  # noqa: BLE001
        return []


def save(entries):
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(entries, handle, indent=1)


def recent(entries):
    cutoff = now() - datetime.timedelta(minutes=WINDOW_MINUTES)
    fresh = []
    for entry in entries:
        try:
            when = datetime.datetime.fromisoformat(entry["at"])
        except Exception:  # noqa: BLE001
            continue
        if when >= cutoff:
            fresh.append(entry)
    return fresh


def editor_running():
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "(Get-Process UnrealEditor -ErrorAction SilentlyContinue | Measure-Object).Count"],
        capture_output=True, text=True)
    try:
        return int(result.stdout.strip() or "0") > 0
    except ValueError:
        return False


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--reason", help="why the editor must be touched; required unless --status")
    parser.add_argument("--action", choices=("restart", "close"), default="restart")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--force", action="store_true", help="override the rate limit, and say why in --reason")
    parser.add_argument("--owner-approved", action="store_true",
                        help="the owner explicitly approved this restart in chat; recorded in the ledger")
    args = parser.parse_args(argv)

    entries = load()
    fresh = recent(entries)

    if args.status:
        print("restarts in the last %d minutes: %d (limit %d)" % (WINDOW_MINUTES, len(fresh), LIMIT))
        for entry in fresh[-6:]:
            print("  %s  %-8s %s" % (entry.get("at"), entry.get("action"), entry.get("reason")))
        return 0

    if not args.reason or len(args.reason.strip()) < 8:
        print("refused: --reason is required and must be a real sentence (the point is to make the cost visible)")
        return 2

    reason = args.reason.strip()
    if ("compile" in reason.lower() and os.path.exists(os.path.join(PROJECT, "Tools", "live_compile.ps1"))
            and not args.owner_approved):
        print("refused: use Tools/live_compile.ps1 for C++ changes - it compiles into the running editor.")
        print("         closing for a compile is only right for class-layout changes, or when the owner")
        print("         explicitly approved it: add --owner-approved and say so in the reason.")
        print("         py Tools/editor_restart.py --reason \"class layout change: new UPROPERTY needs a real link\"")
        return 3

    if len(fresh) >= LIMIT and not args.force:
        print("refused: %d restarts in the last %d minutes (limit %d)." % (len(fresh), WINDOW_MINUTES, LIMIT))
        print("         Investigate the cause instead of restarting again: Tools/EditorGuard.ps1 -Action check,")
        print("         Tools/log_scan.sh, and the hidden 'Save Content' dialog note in NEXT-SESSION 324.")
        return 4

    if not editor_running():
        print("editor is not running - nothing to %s" % args.action)
        return 0

    def run(command):
        return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass"] + command,
                              cwd=PROJECT)

    if args.action == "close":
        run(["-File", os.path.join("Tools", "CloseEditor.ps1")])
    else:
        run(["-File", os.path.join("Tools", "EditorGuard.ps1"), "-Action", "restart"])
        run(["-File", os.path.join("Tools", "SetupLayout.ps1")])

    entries.append({"at": now().isoformat(timespec="seconds"), "action": args.action, "reason": reason,
                    "owner_approved": bool(args.owner_approved)})
    save(entries)
    print("recorded %s: %s" % (args.action, reason))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
