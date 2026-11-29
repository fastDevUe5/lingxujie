"""Which builder modules does the level pipeline actually run?

Three separate files were written with the note "so a rebuild cannot silently lose it" and none of them
was ever called from build_level - build_fx (43 actors), build_character (the plaza stand-in) and
apply_bucket_offsets (two 18 cm nudges) all disappeared on every rebuild (2026-11-29). A docstring is not
a wire. This check enforces two things:

  * every Tools/build_*.py is either reachable from build_level.py, or says MANUAL: in its docstring
    because it is a one-off;
  * every module build_level imports is cited somewhere in its body (an unused import usually means the
    call was forgotten).

Exit code = number of problems. Keep this file ASCII-only.
"""

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "Tools")
PIPELINE = os.path.join(TOOLS, "build_level.py")


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def imported_modules(text):
    """Module names imported by a python source text."""
    names = set()
    for line in text.splitlines():
        match = re.match(r"^import ([A-Za-z_][A-Za-z0-9_]*)", line.strip())
        if match:
            names.add(match.group(1))
        match = re.match(r"^from ([A-Za-z_][A-Za-z0-9_]*) import", line.strip())
        if match:
            names.add(match.group(1))
    return {name for name in names if not name.startswith("_")}


def main():
    if not os.path.exists(PIPELINE):
        print("no %s" % PIPELINE)
        return 1

    pipeline_text = read(PIPELINE)
    direct = imported_modules(pipeline_text)

    # Anything reachable: build_level's direct imports, plus what those import in turn (one level deep
    # is enough here: the builders are flat, none of them imports another builder).
    reachable = set(direct)
    for name in list(direct):
        path = os.path.join(TOOLS, name + ".py")
        if os.path.exists(path):
            reachable |= imported_modules(read(path))

    problems = []

    print("== build_*.py modules ==")
    for name in sorted(os.listdir(TOOLS)):
        if not (name.startswith("build_") and name.endswith(".py")):
            continue
        module = name[:-3]
        if module == "build_level":
            continue
        text = read(os.path.join(TOOLS, name))
        manual = "MANUAL:" in text
        in_pipeline = module in reachable
        if in_pipeline:
            status = "ok"
        elif manual:
            status = "manual"
        else:
            status = "PROBLEM"
            problems.append("%s is neither imported by build_level.py nor marked MANUAL:" % name)
        print("  %-28s %-8s pipeline=%s manual=%s" % (name, status, in_pipeline, manual))

    print()
    print("== modules build_level.py imports but never uses ==")
    body = pipeline_text.splitlines()
    for name in sorted(direct):
        uses = False
        for index, line in enumerate(body):
            stripped = line.strip()
            if stripped.startswith("import ") or stripped.startswith("from "):
                continue
            if re.search(r"\b%s\." % re.escape(name), stripped):
                uses = True
                break
        if not uses:
            if name in ("os", "sys", "math", "unreal", "importlib", "traceback"):
                continue
            print("  PROBLEM %-24s imported but never called" % name)
            problems.append("%s is imported by build_level.py but never called" % name)
    else:
        pass

    print()
    if problems:
        print("RESULT: %d problem(s)" % len(problems))
        for line in problems:
            print("  " + line)
    else:
        print("RESULT: clean")
    return len(problems)


if __name__ == "__main__":
    sys.exit(main())
