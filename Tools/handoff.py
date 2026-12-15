"""Record a finished block in one command: NEXT-SESSION section + current.json, then the pointer commit.

The block is done when its work is committed. Run this once to:

    1. append the new NEXT-SESSION section (number = max existing + 1) from a body file;
    2. rewrite Docs/workflow/current.json (last_completed / next_task / next_candidates / status);
    3. validate the pointer with the same rules as Tools/preflight.py;
    4. commit only Docs/NEXT-SESSION.md and Docs/workflow/current.json as the pointer commit.

    py Tools/handoff.py --spec Saved/scratch/handoff.json
    py Tools/handoff.py --check          # validate the current pointer, change nothing

Spec (UTF-8 JSON; see Docs/tasks/TEMPLATE.md):

    {
      "task": "LXJ-465",                       # required, becomes last_completed.id
      "card_file": "Docs/tasks/LXJ-465-...md",  # optional; auto-found from the task id when omitted
      "status": "done",                         # ready|in_progress|blocked|done (required)
      "work_commit": "<sha>",                   # optional; the commit with the work, default HEAD
      "phase": "...",
      "summary": "...",                         # required
      "verified": "...",                        # required
      "next_task": {"id": "...", "file": "...", "objective": "..."},  # or null
      "next_candidates": [{"scope": "map_rebuild", "reason": "..."}],
      "blocked": {"reason": "..."},
      "owner_instruction": "...",
      "session": {
        "title": "LXJ-465 完成：...（2026-12-15）",   # section number is added automatically
        "body_file": "Saved/scratch/section.md"
      }
    }

The work tree must be clean before the handoff (commit the work first). `--allow-dirty` overrides;
the commit always stages only the two handoff files.
"""

import argparse
import datetime
import glob
import json
import os
import re
import subprocess
import sys

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(TOOLS_DIR)
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import preflight  # noqa: E402 - reuse the same pointer/card rules

CURRENT = os.path.join(PROJECT, "Docs", "workflow", "current.json")
SESSION = os.path.join(PROJECT, "Docs", "NEXT-SESSION.md")
HANDOFF_FILES = ("Docs/NEXT-SESSION.md", "Docs/workflow/current.json")
SECTION_RE = re.compile(r"^##\s*(\d+)\.")


def git(*args, check=True):
    result = subprocess.run(["git"] + list(args), cwd=PROJECT, capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    if check and result.returncode != 0:
        raise SystemExit("git %s failed:\n%s" % (" ".join(args),
                                                (result.stderr or result.stdout).strip()))
    return (result.stdout or "").strip()


def dirty_files():
    files = []
    for line in git("status", "--porcelain").splitlines():
        if not line.strip():
            continue
        path = line[3:].strip()
        if " -> " in path:
            path = path.split(" -> ")[-1]
        files.append(path.replace("\\", "/"))
    return files


def find_card(task, spec):
    if spec.get("card_file"):
        return spec["card_file"].replace("\\", "/")
    matches = sorted(glob.glob(os.path.join(PROJECT, "Docs", "tasks", task + "*.md")))
    if not matches:
        return None
    return os.path.relpath(matches[0], PROJECT).replace("\\", "/")


def build_data(spec):
    old = {}
    if os.path.exists(CURRENT):
        with open(CURRENT, encoding="utf-8") as handle:
            old = json.load(handle)
    work_commit = spec.get("work_commit") or git("rev-parse", "HEAD")
    work_short = git("rev-parse", "--short", work_commit)
    last = {"id": spec["task"]}
    card_file = find_card(spec["task"], spec)
    if card_file:
        last["file"] = card_file
    last["commit"] = work_short
    last["summary"] = spec.get("summary", "")
    last["verified"] = spec.get("verified", "")
    data = {
        "schema_version": old.get("schema_version", 1),
        "project": old.get("project", "LingXuJie"),
        "updated": spec.get("date") or datetime.date.today().isoformat(),
        "status": spec["status"],
        "phase": spec.get("phase", old.get("phase", "")),
        "last_completed": last,
        "next_task": spec.get("next_task"),
        "next_candidates": spec.get("next_candidates", []),
        "blocked": spec.get("blocked"),
        "owner_instruction": spec.get("owner_instruction", old.get("owner_instruction", "")),
    }
    return data


def append_session(session):
    """Append one section to NEXT-SESSION.md; the section number is the next unused one."""
    with open(SESSION, encoding="utf-8") as handle:
        text = handle.read()
    title = session["title"].strip()
    numbers = [int(match.group(1)) for match in re.finditer(r"^##\s*(\d+)\.", text, re.M)]
    number = (max(numbers) + 1) if numbers else 1
    match = re.match(r"^(?:##\s*)?(\d+)[\.、]\s*(.*)$", title)
    if match:
        number = int(match.group(1))
        title = match.group(2).strip()
    if number in numbers:
        raise SystemExit("NEXT-SESSION section %d already exists" % number)
    body_file = session.get("body_file")
    if body_file:
        path = body_file if os.path.isabs(body_file) else os.path.join(PROJECT, body_file)
        with open(path, encoding="utf-8") as handle:
            body = handle.read()
    else:
        body = session.get("body", "")
    new_text = (text.rstrip("\n") + "\n\n## %d. %s\n\n%s\n"
                % (number, title, body.strip()))
    with open(SESSION, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(new_text)
    return number


def check_only():
    if not os.path.exists(CURRENT):
        print("HANDOFF: missing Docs/workflow/current.json")
        return 1
    try:
        with open(CURRENT, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as error:
        print("HANDOFF: current.json is not valid JSON: %s" % error)
        return 1
    problems = preflight.validate_handoff_data(data)
    for problem in problems:
        print("PROBLEM: %s" % problem)
    print("HANDOFF: %s" % ("OK" if not problems else "%d problem(s)" % len(problems)))
    return 1 if problems else 0


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--spec", help="UTF-8 JSON handoff spec (see module docstring)")
    parser.add_argument("--check", action="store_true", help="validate current.json only")
    parser.add_argument("--no-commit", action="store_true", help="write the files, skip the pointer commit")
    parser.add_argument("--allow-dirty", action="store_true", help="do not require a clean work tree")
    args = parser.parse_args(argv)
    if args.check or not args.spec:
        return check_only()

    with open(args.spec, encoding="utf-8") as handle:
        spec = json.load(handle)
    for field in ("task", "status", "summary", "verified"):
        if not spec.get(field):
            print("HANDOFF: spec missing %s" % field)
            return 1
    if spec["status"] not in preflight.HANDOFF_STATUSES:
        print("HANDOFF: bad status %r" % spec["status"])
        return 1

    dirty = [path for path in dirty_files() if path not in HANDOFF_FILES]
    if dirty and not args.allow_dirty:
        print("HANDOFF: work tree is not clean - commit the work first:")
        for path in dirty:
            print("  " + path)
        return 1

    data = build_data(spec)
    problems = preflight.validate_handoff_data(data)
    if problems:
        print("HANDOFF: pointer would be invalid:")
        for problem in problems:
            print("  - " + problem)
        return 1

    with open(CURRENT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    if spec.get("session"):
        number = append_session(spec["session"])
        print("HANDOFF: NEXT-SESSION section %d appended" % number)
    print("HANDOFF: current.json written (status=%s, work_commit=%s)"
          % (data["status"], data["last_completed"]["commit"]))
    if args.no_commit:
        print("HANDOFF: PASS (no commit)")
        return 0

    git("add", *HANDOFF_FILES)
    cached = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=PROJECT)
    if cached.returncode == 0:
        print("HANDOFF: PASS (nothing changed, no commit)")
        return 0
    message = "docs(handoff): point current.json at %s (%s %s)" % (
        data["last_completed"]["commit"], spec["task"], data["status"])
    git("commit", "-m", message)
    print("HANDOFF: PASS (pointer commit %s)" % git("rev-parse", "--short", "HEAD"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
