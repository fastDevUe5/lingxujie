"""The sanctioned way to close or restart the editor: a reason is mandatory and recorded.

Owner 2027-01-02: the restart ceiling is cancelled - "编辑器重启限制取消吧，只要合理需要就可以".
A restart is allowed whenever it is reasonable and needed (the ledger in Saved/editor_restarts.json keeps
the cost visible, so give a real reason).  What stays:
  * a reason is mandatory, and it is written to Saved/editor_restarts.json with a timestamp;
  * closing without restarting is allowed but still recorded;
  * still prefer Tools/live_compile.ps1 for plain C++ edits (verified: 6-10 s, same pid, world preserved);
    a disk build + restart is needed for static-const table changes, class layout changes, commandlets or
    packaging.  If the reason mentions "compile" the tool only prints that hint and proceeds;
  * restarts always go through this tool (never taskkill/Stop-Process in scripts: audit_workflow.py still
    flags direct restarts inside scripts).

    py Tools/editor_restart.py --reason "class layout change: new UPROPERTY needs a real link"
    py Tools/editor_restart.py --action close --reason "package Shipping after ..."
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
WINDOW_MINUTES = 60  # visibility window of --status only (no limit)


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
        print("restarts in the last %d minutes: %d (no limit - owner 2027-01-02)" % (WINDOW_MINUTES, len(fresh)))
        for entry in fresh[-6:]:
            print("  %s  %-8s %s" % (entry.get("at"), entry.get("action"), entry.get("reason")))
        return 0

    if not args.reason or len(args.reason.strip()) < 8:
        print("refused: --reason is required and must be a real sentence (the point is to make the cost visible)")
        return 2

    reason = args.reason.strip()
    if ("compile" in reason.lower() and os.path.exists(os.path.join(PROJECT, "Tools", "live_compile.ps1"))
            and not args.owner_approved):
        print("note: Tools/live_compile.ps1 handles plain C++ edits in place (6-10 s, same pid); a disk")
        print("      build + restart is right for static-const tables, class-layout changes, commandlets or")
        print("      packaging - proceeding (owner 2027-01-02 cancelled the restart ceiling).")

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
