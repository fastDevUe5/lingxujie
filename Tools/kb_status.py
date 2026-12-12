"""Knowledge-base status gate for Docs/UE5-*.md and Docs/UE5-Knowledge/*.md.

The 2026-11-26/27 learning sprint left 100+ notes. Some describe the project as it was
("this project uses Canvas HUD", "switch to UMG at A5") and later notes overturn earlier ones
(LUMEN-05 overturns LUMEN-04, NANITE2 overturns SCENE-02, PHYS-02 overturns PHYS-01). Without a
status line a reader cannot tell which note still holds, and the stale sentence gets copied back
into code.

Convention - one line right under the H1:

    > **状态：现行｜2026-12-12 复核**

Leading word must be one of: 现行 / 历史 / 快照 / 已被推翻 / 已作废 / 已过时.

    py Tools/kb_status.py              # full scan: counts by status, retired-phrase check
    py Tools/kb_status.py --changed    # only Docs files changed vs HEAD (the preflight gate)
    py Tools/kb_status.py --list       # list every note missing a status line
    py Tools/kb_status.py --strict     # every note must carry a status line

Exit code = number of problems. Last line: RESULT: clean / RESULT: N problem(s).
"""

import os
import re
import subprocess
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(PROJECT, "Docs")
KNOWLEDGE = os.path.join(DOCS, "UE5-Knowledge")

STATUS_RE = re.compile(r"^>\s*\*\*状态[：:]\s*(.+?)\*\*", re.MULTILINE)
STATUS_WORDS = ("现行", "历史", "快照", "已被推翻", "已作废", "已过时")

# A note that still claims to be current may not repeat guidance the project has retired.
RETIRED = (
    "本项目用的是 Canvas HUD",
    "到 A5 再换",
)

# UE5-Gotchas.md is a living list: each entry carries its own note, the file has no single status.
EXEMPT = {"UE5-Gotchas.md"}


def note_paths():
    paths = []
    for name in sorted(os.listdir(DOCS)):
        if name.startswith("UE5-") and name.endswith(".md"):
            paths.append(os.path.join(DOCS, name))
    if os.path.isdir(KNOWLEDGE):
        for name in sorted(os.listdir(KNOWLEDGE)):
            if name.endswith(".md"):
                paths.append(os.path.join(KNOWLEDGE, name))
    return paths


def read(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read()


def status_of(text):
    """Return the status value, or None. Only the head of the note counts (H1 + a few lines)."""
    head = "\n".join(text.splitlines()[:24])
    match = STATUS_RE.search(head)
    return match.group(1).strip() if match else None


def rel(path):
    return os.path.relpath(path, PROJECT).replace("\\", "/")


def git(args):
    result = subprocess.run(["git"] + args, cwd=PROJECT, capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    if result.returncode != 0:
        return []
    return [line.strip() for line in (result.stdout or "").splitlines() if line.strip()]


def changed_notes():
    names = git(["diff", "--name-only", "HEAD", "--", "Docs"])
    names += git(["ls-files", "--others", "--exclude-standard", "--", "Docs"])
    keep = []
    for name in names:
        base = os.path.basename(name)
        if name.startswith("Docs/UE5-Knowledge/") and name.endswith(".md"):
            keep.append(os.path.join(PROJECT, name))
        elif name.startswith("Docs/UE5-") and name.endswith(".md") and "/" not in name[len("Docs/"):]:
            keep.append(os.path.join(PROJECT, name))
    return sorted(set(keep))


def inspect(paths):
    """Return (counts, missing, problems). Missing status is only a problem in --changed/--strict."""
    problems = []
    counts = {"现行": 0, "历史": 0, "快照": 0, "已推翻/作废/过时": 0, "缺状态": 0}
    missing = []
    for path in paths:
        name = os.path.basename(path)
        text = read(path)
        status = status_of(text)
        if name in EXEMPT:
            continue
        if status is None:
            counts["缺状态"] += 1
            missing.append(path)
            continue
        word = next((w for w in STATUS_WORDS if status.startswith(w)), None)
        if word is None:
            problems.append("%s: status does not start with one of %s"
                            % (rel(path), "/".join(STATUS_WORDS)))
            continue
        if word == "现行":
            counts["现行"] += 1
        elif word in ("历史", "快照"):
            counts["历史"] += 1
        else:
            counts["已推翻/作废/过时"] += 1
        if word == "现行":
            for phrase in RETIRED:
                if phrase in text:
                    problems.append("%s: status is 现行 but still says a retired line: %s"
                                    % (rel(path), phrase))
    return counts, missing, problems


def main(argv):
    only_changed = "--changed" in argv
    strict = "--strict" in argv
    want_list = "--list" in argv

    paths = changed_notes() if only_changed else note_paths()
    if only_changed and not paths:
        print("kb status (changed): no UE5 note touched")
        print("RESULT: clean")
        return 0

    counts, missing, problems = inspect(paths)
    if only_changed:
        print("kb status (changed): %d note(s)" % len(paths))
    else:
        print("kb status: %d note(s) | 现行 %d | 历史/快照 %d | 已推翻/作废/过时 %d | 缺状态 %d"
              % (len(paths), counts["现行"], counts["历史"],
                 counts["已推翻/作废/过时"], counts["缺状态"]))

    if strict:
        problems += ["%s: --strict requires a status line" % rel(p) for p in missing]
    elif only_changed:
        problems += ["%s: a note you touched has no status line" % rel(p) for p in missing]

    for problem in problems:
        print("  PROBLEM " + problem)
    if want_list and missing:
        print("  notes missing a status line (shrink this list when you touch them):")
        for path in missing:
            print("   - " + rel(path))
    print("RESULT: %s" % ("clean" if not problems else "%d problem(s)" % len(problems)))
    return len(problems)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
