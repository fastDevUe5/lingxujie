"""Check Assets/Map/hand_tweaks.json before it is trusted.

The deltas are applied last by the builder, which means a bad entry silently wins over the code. This
audit exists so a bad entry is loud instead:

  * every label must still exist in Assets/Map/level_snapshot.json (a renamed actor would otherwise keep
    an override that never applies again);
  * every entry must carry a non-empty note - the note is the only part of a human adjustment that cannot
    be recovered mechanically, so an empty one is treated as an error, not a style nit;
  * only the documented fields may be set, and their shapes must be right;
  * the file must parse and its version must be known.

Exit code = number of problems.
"""

import json
import os
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TWEAKS = os.path.join(PROJECT, "Assets", "Map", "hand_tweaks.json")
SNAPSHOT = os.path.join(PROJECT, "Assets", "Map", "level_snapshot.json")

ALLOWED_FIELDS = {"location", "rotation", "scale", "light"}
ALLOWED_LIGHT_FIELDS = {"intensity", "attenuation_radius", "cast_shadows"}


def main():
    if not os.path.exists(TWEAKS):
        print("tweaks: no %s (nothing recorded yet)" % os.path.relpath(TWEAKS, PROJECT))
        return 0

    try:
        with open(TWEAKS, encoding="utf-8") as handle:
            document = json.load(handle)
    except Exception as error:  # noqa: BLE001
        print("tweaks: BROKEN JSON - %s" % error)
        return 1

    problems = []
    version = document.get("version")
    if version != 1:
        problems.append("unknown version %r" % version)

    labels = set()
    if os.path.exists(SNAPSHOT):
        with open(SNAPSHOT, encoding="utf-8") as handle:
            labels = {entry["label"] for entry in json.load(handle)["actors"]}
    else:
        problems.append("no level_snapshot.json - run: bash Tools/snapshot_scene.sh")

    tweaks = document.get("tweaks") or []
    seen = set()
    for index, entry in enumerate(tweaks):
        label = entry.get("label")
        where = "entry %d (%s)" % (index, label or "no label")
        if not label:
            problems.append("%s: no label" % where)
            continue
        if label in seen:
            problems.append("%s: duplicate label" % where)
        seen.add(label)
        if labels and label not in labels:
            problems.append("%s: label not in the scene snapshot (renamed or deleted?)" % where)
        if not (entry.get("note") or "").strip():
            problems.append("%s: empty note - say why the human moved it" % where)
        values = entry.get("set") or {}
        if not values:
            problems.append("%s: empty set" % where)
        for field, value in values.items():
            if field not in ALLOWED_FIELDS:
                problems.append("%s: field %s is not allowed" % (where, field))
                continue
            if field == "light":
                if not isinstance(value, dict):
                    problems.append("%s: light must be an object" % where)
                    continue
                for light_field in value:
                    if light_field not in ALLOWED_LIGHT_FIELDS:
                        problems.append("%s: light field %s is not allowed" % (where, light_field))
                continue
            if not isinstance(value, list) or len(value) != 3:
                problems.append("%s: %s must be a list of three numbers" % (where, field))

    print("tweaks: %d delta(s) in %s" % (len(tweaks), os.path.relpath(TWEAKS, PROJECT)))
    if problems:
        print("RESULT: %d problem(s)" % len(problems))
        for line in problems:
            print("  " + line)
        return len(problems)
    print("RESULT: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
