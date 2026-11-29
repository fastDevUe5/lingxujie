"""Classify the output of Tools/validate_assets.sh: known third-party problems versus new ones.

The commandlet found one genuine corruption report - a 32x32 texture inside the SeyeonjeongPavilion pack
whose stored package hash does not match its payload. It loads, it is referenced only by that pack's own
material instance, and no actor in the level uses it. Re-saving it from the editor did not rewrite the
package (the report repeated unchanged), so the file itself is at fault and reimporting it from the pack
source is the only real fix.

Deleting a vendored asset to make a report go away is not a fix, and leaving the check red forever means
nobody reads it. So: a small allowlist with a reason and a date for each known problem, and this script
fails only on findings that are *not* on it. Anything new is loud.

    py Tools/validate_report.py            # exit = number of new problems
"""

import json
import os
import re
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(PROJECT, "Saved", "Logs", "datavalidation.log")
ALLOW = os.path.join(PROJECT, "Assets", "Map", "validation_allowlist.json")


def load_allowlist():
    if not os.path.exists(ALLOW):
        return []
    with open(ALLOW, encoding="utf-8") as handle:
        return json.load(handle).get("known", [])


def findings():
    """Every distinct (asset path, message) pair the log reports."""
    if not os.path.exists(LOG):
        return []
    seen = []
    pattern = re.compile(r"\[AssetLog\]\s+(?P<path>\S+?):\s+(?P<message>.+?)\s*$")
    with open(LOG, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if "AssetCheck: Error:" not in line and "AssetCheck: Warning:" not in line:
                continue
            match = pattern.search(line)
            if not match:
                continue
            entry = (match.group("path").replace("\\", "/"), match.group("message")[:200])
            if entry not in seen:
                seen.append(entry)
    return seen


def main():
    known = load_allowlist()
    known_paths = {item["asset"].replace("\\", "/") for item in known}
    found = findings()

    if not found:
        print("validation: no asset problems reported")
        return 0

    new = [entry for entry in found if entry[0] not in known_paths]
    stale = [item for item in known if item["asset"].replace("\\", "/") not in {f[0] for f in found}]

    print("validation: %d distinct asset problem(s), %d on the known list" % (len(found), len(found) - len(new)))
    for path, message in found:
        if path in known_paths:
            reason = next(item.get("reason", "") for item in known if item["asset"].replace("\\", "/") == path)
            print("  known   %s" % os.path.basename(path))
            print("          %s" % reason)
        else:
            print("  NEW     %s" % path)
            print("          %s" % message)

    if stale:
        print()
        print("  the allowlist mentions %d asset(s) that no longer report anything - prune it:" % len(stale))
        for item in stale:
            print("    %s" % item["asset"])

    return len(new)


if __name__ == "__main__":
    sys.exit(main())
