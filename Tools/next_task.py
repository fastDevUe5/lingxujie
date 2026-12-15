r"""Show the research dispatch scopes next to the engineering task cards, read-only.

The research checkout is the single source of truth for what is dispatchable
(`<research>/Docs/replica-manifest.json` -> dispatch.ready / dispatch.blocked). This tool never
writes there; it only answers "which ready scope has no engineering card yet?" so the next
task is selected from evidence instead of memory.

    py Tools/next_task.py           # one table
    py Tools/next_task.py --json    # machine-readable

Research root: LXJ_RESEARCH_ROOT, then MOXIANG_STUDY, then ~/Desktop/moxiang-study.
A scope is mapped to a card by the card's `> scope：\`<scope>\`` line, or by a scope token in
its H1 title (older cards have no scope line). A card's state comes from its `> 状态：\`...\`` line.
"""

import argparse
import glob
import json
import os
import re
import sys

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(TOOLS_DIR)
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import preflight  # noqa: E402 - same status parser as the handoff gate

RESEARCH_ROOT = (os.environ.get("LXJ_RESEARCH_ROOT") or os.environ.get("MOXIANG_STUDY")
                 or os.path.join(os.path.expanduser("~"), "Desktop", "moxiang-study"))
MANIFEST = os.path.join(RESEARCH_ROOT, "Docs", "replica-manifest.json")
TASKS = os.path.join(PROJECT, "Docs", "tasks")
TOKEN = re.compile(r"[a-z0-9]+(?:_[a-z0-9]+)+")


def card_scope(text, known):
    match = re.search(r"^>\s*scope[：:]\s*`?([A-Za-z0-9_]+)", text, re.M)
    if match:
        return match.group(1)
    lines = text.splitlines()
    head = lines[0] if lines else ""
    for token in TOKEN.findall(head):
        if token in known:
            return token
    return None


def load_cards(known):
    cards = []
    for path in sorted(glob.glob(os.path.join(TASKS, "LXJ-*.md"))):
        try:
            with open(path, encoding="utf-8") as handle:
                text = handle.read()
        except OSError:
            continue
        scope = card_scope(text, known)
        if not scope:
            continue
        head = text.splitlines()[0] if text.splitlines() else ""
        ids = re.findall(r"LXJ-\d+", os.path.basename(path) + " " + head)
        cards.append({
            "id": ids[0] if ids else os.path.basename(path),
            "file": os.path.relpath(path, PROJECT).replace("\\", "/"),
            "scope": scope,
            "status": (preflight.card_status(text)
                       if preflight.card_status(text) in preflight.HANDOFF_STATUSES else "unknown"),
        })
    return cards


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--json", action="store_true", help="print JSON instead of a table")
    args = parser.parse_args(argv)
    if not os.path.exists(MANIFEST):
        print("NEXT_TASK: research manifest not found: %s" % MANIFEST)
        return 1
    with open(MANIFEST, encoding="utf-8") as handle:
        manifest = json.load(handle)
    dispatch = manifest.get("dispatch") or {}
    ready = [entry.get("scope") for entry in dispatch.get("ready", []) if entry.get("scope")]
    blocked = [entry.get("scope") for entry in dispatch.get("blocked", []) if entry.get("scope")]
    known = set(ready) | set(blocked)
    cards = load_cards(known)
    by_scope = {}
    for card in cards:
        by_scope.setdefault(card["scope"], []).append(card)

    def card_text(scope):
        items = by_scope.get(scope) or []
        if not items:
            return "NO CARD"
        return ", ".join("%s (%s)" % (item["id"], item["status"]) for item in items)

    rows = [{"scope": scope, "dispatch": "ready", "cards": by_scope.get(scope, [])}
            for scope in ready]
    rows += [{"scope": scope, "dispatch": "blocked", "cards": by_scope.get(scope, [])}
             for scope in blocked]
    if args.json:
        print(json.dumps({"manifest": MANIFEST, "ready": ready, "blocked": blocked,
                          "rows": rows}, ensure_ascii=False, indent=2))
        return 0

    print("RESEARCH_DISPATCH: ready=%d blocked=%d (%s)" % (len(ready), len(blocked), MANIFEST))
    print("READY_SCOPES:")
    for scope in ready:
        print("  %-28s %s" % (scope, card_text(scope)))
    print("BLOCKED_SCOPES:")
    for scope in blocked:
        print("  %-28s %s" % (scope, card_text(scope)))
    unmapped = [scope for scope in ready if not by_scope.get(scope)]
    print("READY_WITHOUT_CARD: %s" % (", ".join(unmapped) if unmapped else "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
