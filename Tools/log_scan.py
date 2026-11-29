"""Read the editor log the way it should be read: grouped, deduplicated, and against a known-good list.

Every real answer in this project has come out of this file at least once, and each time it was found by
remembering to look rather than by a process:

    "Invalid material [M_FireGlow] used on Nanite static mesh"   -> why the glow disc never rendered
    "Ensure condition failed: K2Result != NotValidated"          -> why a validator looked registered but dead
    "M_FireSubUV rebuilt: ... at 30 fps"                         -> proof the rebuild applied the change
    "niagara fires removed: 0"                                   -> needed interpreting, not alarming

A raw grep is useless because the log is 20k lines with thousands of repeats. This groups messages,
counts them, separates hard failures (ensures, tracebacks, fatal) from noise, and compares against
Assets/Map/log_allowlist.json for problems that are known and accepted. Anything new is what you read.

    py Tools/log_scan.py                 # newest log, from the last rebuild
    py Tools/log_scan.py --session       # from the last editor start
    py Tools/log_scan.py --whole-log     # everything
    py Tools/log_scan.py --top 15        # more rows per section
    py Tools/log_scan.py --all           # include allowlisted items, with their counts

Exit code = number of problems that are neither hard-failure-classified nor allowlisted.
"""

import json
import os
import re
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(PROJECT, "Saved", "Logs")
ALLOW = os.path.join(PROJECT, "Assets", "Map", "log_allowlist.json")

# Lines that are always worth reading, whatever the allowlist says.
HARD = (
    "Ensure condition failed",
    "Assertion failed",
    "Fatal error",
    "Access violation",
    "LogPython: Error",
    "Traceback (most recent call last)",
    "=== Critical error",
)

LINE = re.compile(r"^\[(?P<time>[\d.\-:]+)\]\[\s*(?P<frame>\d+)\](?P<category>[^:]+):\s*"
                  r"(?P<severity>Warning|Error|Display|Log|Verbose)?:?\s*(?P<message>.*)$")
# Engine messages embed object addresses, ids and counts; strip them so repeats collapse into one row.
NOISE = (
    (re.compile(r"0x[0-9A-Fa-f]{6,}"), "0xADDR"),
    (re.compile(r"\b\d{6,}\b"), "N"),
    (re.compile(r"/[A-Za-z0-9_./+-]+\.uasset"), "PATH.uasset"),
    (re.compile(r"pid \d+"), "pid N"),
)


def newest_log():
    if not os.path.isdir(LOG_DIR):
        return None
    logs = [os.path.join(LOG_DIR, name) for name in os.listdir(LOG_DIR)
            if name.lower().endswith(".log")]
    return max(logs, key=os.path.getmtime) if logs else None


def normalize(message):
    text = message.strip()
    for pattern, replacement in NOISE:
        text = pattern.sub(replacement, text)
    return text[:220]


def load_allowlist():
    if not os.path.exists(ALLOW):
        return []
    with open(ALLOW, encoding="utf-8") as handle:
        return json.load(handle).get("known", [])


def allowlisted(message, known):
    for item in known:
        if item["pattern"] in message:
            return item
    return None


def main(argv):
    top = 10
    show_all = "--all" in argv
    whole = "--whole-log" in argv
    session = "--session" in argv
    if "--top" in argv:
        top = int(argv[argv.index("--top") + 1])

    path = newest_log()
    if path is None:
        print("no log file in %s" % LOG_DIR)
        return 2
    size_mb = os.path.getsize(path) / (1024.0 * 1024.0)
    print("log: %s (%.1f MB)" % (os.path.relpath(path, PROJECT), size_mb))

    with open(path, encoding="utf-8", errors="replace") as handle:
        lines = handle.readlines()

    # The log is appended to across rebuilds and editor runs, so scoring the whole file mixes today's
    # problems with ones already fixed. Default: from the last rebuild. --session widens to the editor
    # start, --whole-log to everything.
    start = 0
    scope = "whole log"
    if not whole:
        markers = ("Cleared ",) if not session else ("LogInit: Base Directory:", "LogInit: Engine Version:")
        for index, line in enumerate(lines):
            if "[LingXuJie]" in line and "actors from existing map" in line and not session:
                start = index
            elif session and any(marker in line for marker in markers):
                start = index
        scope = "the last editor start" if session or not start else "the last rebuild"
        if start:
            print("reading from %s (line %d of %d); --session or --whole-log to widen"
                  % (scope, start + 1, len(lines)))
        else:
            print("no rebuild marker found; reading %s" % scope)

    hard = []
    errors = {}
    warnings = {}
    ours = []

    index = start
    while index < len(lines):
        stripped = lines[index].rstrip("\n")
        if "[LingXuJie]" in stripped:
            ours.append(stripped)
        if "Traceback (most recent call last)" in stripped:
            # Fold the whole traceback: one entry, the exception line last.
            block = []
            cursor = index
            while cursor < len(lines):
                inner = lines[cursor].rstrip("\n")
                if "LogPython: Error:" in inner or "Traceback" in inner:
                    block.append(inner)
                    cursor += 1
                    continue
                break
            tail = ""
            for inner in reversed(block):
                if "Error:" in inner:
                    tail = inner.split("Error:", 1)[-1].strip()
                    break
            hard.append("traceback (%d lines): %s" % (len(block), tail or block[-1][:160]))
            index = cursor
            continue
        if "[Callstack]" in stripped:
            # Detail of the ensure above it, never a finding on its own.
            index += 1
            continue
        if "=== Handled ensure" in stripped:
            # Fold the header with the condition line that follows it.
            detail = stripped
            cursor = index + 1
            while cursor < len(lines) and cursor < index + 6:
                candidate = lines[cursor].rstrip("\n")
                if "Ensure condition failed" in candidate:
                    detail = candidate
                    break
                cursor += 1
            hard.append(normalize(detail))
            index = cursor + 1
            continue
        if any(marker in stripped for marker in HARD):
            hard.append(normalize(stripped))
            index += 1
            continue
        index += 1
        if stripped.rstrip().endswith("LogOutputDevice: Stack:") or stripped.rstrip().endswith("LogOutputDevice:"):
            # Tail of an ensure dump: the finding is the ensure line itself, which is already collected.
            index += 1
            continue
        match = LINE.match(stripped)
        if not match:
            index += 1
            continue
        severity = match.group("severity") or ""
        message = normalize("%s: %s" % (match.group("category").strip(), match.group("message")))
        if severity == "Error" or "Error:" in stripped:
            errors[message] = errors.get(message, 0) + 1
        elif severity == "Warning" or "Warning:" in stripped:
            warnings[message] = warnings.get(message, 0) + 1

    known = load_allowlist()

    def report(title, table, hard_table=False):
        # Dump scaffolding, not findings: the ensure itself is collected separately.
        noise = ("LogOutputDevice: Stack:", "LogOutputDevice:", "LogOutputDevice: [Callstack]")
        table = {message: count for message, count in table.items()
                 if not message.strip().startswith(noise)}
        rows = sorted(table.items(), key=lambda pair: -pair[1])
        print()
        print("== %s: %d distinct, %d total ==" % (title, len(rows), sum(table.values())))
        shown = 0
        new_count = 0
        for message, count in rows:
            entry = allowlisted(message, known)
            # An entry with a count permits that many occurrences; more means it came back.
            budget = entry.get("count") if entry else None
            over_budget = bool(entry) and isinstance(budget, int) and count > budget
            if entry and not over_budget and not show_all and not hard_table:
                continue
            if not entry or hard_table or over_budget:
                new_count += 1
            if over_budget:
                label = "OVER "
            else:
                label = "known" if entry else "NEW  "
            if shown < top:
                extra = ""
                if entry and isinstance(budget, int):
                    extra = " (allowed %d)" % budget
                print("  %s x%-5d %s%s" % (label, count, message[:140], extra))
                if entry:
                    print("                %s" % entry.get("reason", "")[:130])
                shown += 1
        if shown == 0:
            print("  (nothing that is not already known)")
        return new_count

    # Hard failures are always read - unless the same known problem is only as common as when it was
    # recorded (a handled ensure that is understood and tracked, for instance).
    hard_counts = {}
    for message in hard:
        hard_counts[message] = hard_counts.get(message, 0) + 1
    hard_unexplained = []
    for message, count in hard_counts.items():
        entry = allowlisted(message, known)
        budget = entry.get("count") if entry else None
        if entry and isinstance(budget, int) and count <= budget:
            continue
        hard_unexplained.append((message, count))
    print()
    print("== hard failures: %d distinct (%d unexplained) =="
          % (len(hard_counts), len(hard_unexplained)))
    for message, count in hard_unexplained[:top]:
        print("  !! x%-4d %s" % (count, message[:170]))

    new_errors = report("errors", errors)
    new_warnings = report("warnings", warnings)

    print()
    print("== our own lines: %d (last 5) ==" % len(ours))
    for line in ours[-5:]:
        message = line.split("[LingXuJie]", 1)[-1].strip()
        print("  %s" % message[:150])

    problems = len(hard_unexplained) + new_errors + new_warnings
    print()
    print("RESULT: %d problem(s) worth reading (hard %d, new errors %d, new warnings %d)"
          % (problems, len(hard_unexplained), new_errors, new_warnings))
    return problems


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
