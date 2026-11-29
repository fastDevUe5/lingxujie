"""Snapshot the level's actors and diff two snapshots, so a rebuild cannot lose work silently.

`build_level.ensure_empty_level()` destroys every actor in the level before rebuilding, which is the
right design for a generated level - but it means anything that only ever existed in the .umap is
gone, and the .umap is not in git, so there is no way back. That is how eleven hand-placed lantern
flame cards disappeared on 2026-11-29 and nobody noticed until a camera comparison three hours later.

The fix is not "be careful": it is to make the loss loud. A snapshot before the wipe and a diff after
the rebuild names every label that did not come back, with its world position, so the question
"did the rebuild drop something?" is answered by the build log itself.

    # inside the editor
    import sys; sys.path.insert(0, r"C:/Users/tk/Desktop/lingxujie/Tools")
    import level_manifest
    level_manifest.dump(level_manifest.BEFORE)
    ... rebuild ...
    level_manifest.dump(level_manifest.AFTER)
    level_manifest.report(level_manifest.BEFORE, level_manifest.AFTER)

Both files live in Saved/, which is not in git, and both are JSON so a human can diff them by hand.
"""

import json
import os

import unreal

SAVED_DIR = os.path.join(unreal.Paths.project_saved_dir())
BEFORE = os.path.join(SAVED_DIR, "level_manifest_before.json")
AFTER = os.path.join(SAVED_DIR, "level_manifest_after.json")


def log(text):
    unreal.log("[LingXuJie] MANIFEST: %s" % text)


def snapshot():
    """Every actor in the current level, reduced to what identifies it and where it stands."""
    actors = []
    for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if actor is None:
            continue
        location = actor.get_actor_location()
        try:
            actor_class = actor.get_class().get_name()
        except Exception:  # noqa: BLE001 - a dying actor should not break the snapshot
            actor_class = "?"
        actors.append({
            "label": str(actor.get_actor_label()),
            "class": actor_class,
            "x": round(location.x, 1),
            "y": round(location.y, 1),
            "z": round(location.z, 1),
        })
    actors.sort(key=lambda entry: entry["label"])
    return {"actor_count": len(actors), "actors": actors}


def dump(path):
    data = snapshot()
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=1)
    log("snapshot %d actors -> %s" % (data["actor_count"], os.path.basename(path)))
    return data


def load(path):
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _by_label(data):
    return {entry["label"]: entry for entry in (data or {}).get("actors", [])}


def diff(before, after):
    """Labels that disappeared, appeared, or moved more than 1 cm."""
    old, new = _by_label(before), _by_label(after)
    removed = [old[label] for label in sorted(set(old) - set(new))]
    added = [new[label] for label in sorted(set(new) - set(old))]
    moved = []
    for label in sorted(set(old) & set(new)):
        a, b = old[label], new[label]
        if max(abs(a["x"] - b["x"]), abs(a["y"] - b["y"]), abs(a["z"] - b["z"])) > 1.0:
            moved.append((label, a, b))
    return {"removed": removed, "added": added, "moved": moved}


def report(before_path=BEFORE, after_path=AFTER, limit=20):
    """Log what the rebuild dropped or added, grouped by label prefix."""
    before, after = load(before_path), load(after_path)
    if before is None or after is None:
        log("no snapshot pair to compare (%s / %s)" % (os.path.exists(before_path), os.path.exists(after_path)))
        return None
    result = diff(before, after)
    log("before %d actors, after %d actors" % (before["actor_count"], after["actor_count"]))

    def summarise(entries):
        groups = {}
        for entry in entries:
            prefix = entry["label"].split("_")[0] + "_" + entry["label"].split("_")[1] \
                if "_" in entry["label"] else entry["label"]
            groups[prefix] = groups.get(prefix, 0) + 1
        return ", ".join("%s x%d" % (key, value) for key, value in sorted(groups.items()))

    removed, added = result["removed"], result["added"]
    if removed:
        log("LOST %d actor(s): %s" % (len(removed), summarise(removed)))
        for entry in removed[:limit]:
            log("   lost %-28s %-18s at (%.0f, %.0f, %.0f)"
                % (entry["label"], entry["class"], entry["x"], entry["y"], entry["z"]))
    else:
        log("nothing lost")

    if added:
        log("NEW %d actor(s): %s" % (len(added), summarise(added)))
    else:
        log("nothing added")

    if result["moved"]:
        log("MOVED %d actor(s) by more than 1 cm" % len(result["moved"]))
        for label, a, b in result["moved"][:limit]:
            log("   moved %-26s dz=%+.0f" % (label, b["z"] - a["z"]))

    # A log line is easy to scroll past. Record the loss in a file the shell layer can gate on:
    # build_level.sh / build_all.sh refuse to report success while this file is non-empty, so a
    # rebuild that drops actors fails the command instead of relying on someone reading the log.
    LOST_FILE = os.path.join(SAVED_DIR, "level_manifest_lost.json")
    if removed:
        with open(LOST_FILE, "w", encoding="utf-8") as handle:
            json.dump({"count": len(removed), "removed": removed}, handle, indent=1)
        log("wrote %s (%d actor(s) did not come back)" % (os.path.basename(LOST_FILE), len(removed)))
    elif os.path.exists(LOST_FILE):
        os.remove(LOST_FILE)
    return result



if __name__ == "__main__":
    log("this module is meant to be imported inside the editor")
