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


def _resolved_base_texture(material):
    """The texture a material instance actually samples through its BaseTex parameter.

    A binding change is invisible to label/position comparisons: the grass bucket kept its name, place
    and masked material while pointing at a vertically flipped copy of the texture and sampling bark
    (2026-11-29). Recording the resolved path is what lets the diff see that.
    """
    guard = 0
    current = material
    while isinstance(current, unreal.MaterialInstance) and guard < 8:
        try:
            for value in current.get_editor_property("texture_parameter_values"):
                if str(value.parameter_info.name) == "BaseTex" and value.parameter_value:
                    return value.parameter_value.get_path_name()
        except Exception:  # noqa: BLE001 - a material without parameters is not an error
            pass
        try:
            current = current.get_editor_property("parent")
        except Exception:  # noqa: BLE001
            return None
        guard += 1
    return None


def _materials(actor):
    """The material bound to each slot, plus the texture it resolves to when there is one."""
    result = []
    try:
        components = actor.get_components_by_class(unreal.StaticMeshComponent)
    except Exception:  # noqa: BLE001
        return result
    for component in components:
        try:
            slots = component.get_editor_property("override_materials")
        except Exception:  # noqa: BLE001
            continue
        for material in slots:
            if material is None:
                result.append(None)
                continue
            entry = {"material": material.get_path_name()}
            texture = _resolved_base_texture(material)
            if texture:
                entry["texture"] = texture
            result.append(entry)
        break
    return result


def _light(actor):
    """The numbers that decide what a light looks like; the P1 regression was intensity 25 vs 60."""
    try:
        components = actor.get_components_by_class(unreal.LightComponent)
    except Exception:  # noqa: BLE001
        return None
    for component in components:
        values = {}
        for key in ("intensity", "attenuation_radius", "cast_shadows"):
            try:
                value = component.get_editor_property(key)
            except Exception:  # noqa: BLE001 - not every light class has every field
                continue
            values[key] = round(float(value), 2) if key != "cast_shadows" else bool(value)
        return values or None
    return None


def _mesh(actor):
    """The mesh asset and its triangle count: a geometry swap keeps every other field identical."""
    try:
        components = actor.get_components_by_class(unreal.StaticMeshComponent)
    except Exception:  # noqa: BLE001
        return None
    for component in components:
        try:
            mesh = component.get_editor_property("static_mesh")
        except Exception:  # noqa: BLE001
            return None
        if mesh is None:
            return None
        entry = {"name": mesh.get_name()}
        try:
            entry["tris"] = mesh.get_num_triangles(0)
        except Exception:  # noqa: BLE001
            pass
        return entry
    return None


def snapshot():
    """Every actor in the current level: what it is, where it stands, what it wears.

    Materials and light values are included because a rebuild can keep the label, the class and the
    position while changing what the actor looks like - which is exactly how the grass bucket and the
    seventeen lamps regressed without a single "lost actor" line.
    """
    actors = []
    for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if actor is None:
            continue
        location = actor.get_actor_location()
        try:
            actor_class = actor.get_class().get_name()
        except Exception:  # noqa: BLE001 - a dying actor should not break the snapshot
            actor_class = "?"
        entry = {
            "label": str(actor.get_actor_label()),
            "class": actor_class,
            "x": round(location.x, 1),
            "y": round(location.y, 1),
            "z": round(location.z, 1),
        }
        # Rotation and scale are recorded because the hand-tweak delta needs a baseline for them too: a
        # human who rotates a prop must be able to see "this deviates from what the builder placed", and
        # a human who reverts it must be seen as having reverted (2026-11-29, NEXT-SESSION 308).
        try:
            rotation = actor.get_actor_rotation()
            entry["pitch"] = round(rotation.pitch, 2)
            entry["yaw"] = round(rotation.yaw, 2)
            entry["roll"] = round(rotation.roll, 2)
        except Exception:  # noqa: BLE001 - not every actor exposes a rotation
            pass
        try:
            scale = actor.get_actor_scale3d()
            entry["scale"] = [round(scale.x, 3), round(scale.y, 3), round(scale.z, 3)]
        except Exception:  # noqa: BLE001
            pass
        materials = _materials(actor)
        if materials:
            entry["materials"] = materials
        mesh = _mesh(actor)
        if mesh:
            entry["mesh"] = mesh
        light = _light(actor)
        if light:
            entry["light"] = light
        actors.append(entry)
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
    """Labels that disappeared or appeared, moved more than 1 cm, or changed what they wear.

    The `added` line used to read `new[label] for label in sorted(set(old) - set(new))` - the wrong set,
    looked up in the other map. Every rebuild that removed an actor therefore raised KeyError inside the
    report, the build_level except clause swallowed it, `Saved/level_manifest_lost.json` was never written,
    and the shell gate that exists to fail on a loss passed silently. A delete-only case is now exercised by
    Tools/test_manifest_diff.py precisely because this class of bug disables the safety net rather than
    reporting it (found 2026-11-29 through Tools/log_scan.py, not by the gate).
    """
    old, new = _by_label(before), _by_label(after)
    removed = [old[label] for label in sorted(set(old) - set(new))]
    added = [new[label] for label in sorted(set(new) - set(old))]

    def _describe(values):
        """Compact text for a material slot list, used in the change report.

        The last two path segments are kept because that is what distinguishes the two copies of the
        same texture: Props/Textures/n_grass_002 versus Moxiang/n_grass_002.
        """
        parts = []
        for value in values or []:
            if not value:
                parts.append("None")
                continue
            texture = value.get("texture")
            name = value.get("material", "?").rsplit("/", 1)[-1]
            if texture:
                short = "/".join(texture.split("/")[-3:])
            else:
                short = "-"
            parts.append("%s[%s]" % (name, short))
        return ", ".join(parts)

    moved = []
    changed = []
    for label in sorted(set(old) & set(new)):
        a, b = old[label], new[label]
        if max(abs(a["x"] - b["x"]), abs(a["y"] - b["y"]), abs(a["z"] - b["z"])) > 1.0:
            moved.append((label, a, b))
        for key in ("materials", "light", "rotation", "scale"):
            if a.get(key) != b.get(key):
                changed.append({
                    "label": label,
                    "key": key,
                    "before": _describe(a.get(key)) if key == "materials" else a.get(key),
                    "after": _describe(b.get(key)) if key == "materials" else b.get(key),
                })
                break
    return {"removed": removed, "added": added, "moved": moved, "changed": changed}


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

    # A change of material or texture keeps the label, the class and the position, so it never shows up
    # as a loss - the grass bucket sampled bark through an entire "P1 restored" pass that way. Report it
    # the same way and record it, so a rebuild that re-binds something is visible in the build log.
    changed = result["changed"]
    if changed:
        log("CHANGED %d actor(s) appearance: %s"
            % (len(changed), summarise(changed)))
        for entry in changed[:limit]:
            log("   changed %-26s %s: %s -> %s"
                % (entry["label"], entry["key"], entry["before"], entry["after"]))
    else:
        log("nothing changed")

    CHANGED_FILE = os.path.join(SAVED_DIR, "level_manifest_changed.json")
    if changed:
        with open(CHANGED_FILE, "w", encoding="utf-8") as handle:
            json.dump({"count": len(changed), "changed": changed}, handle, indent=1)
    elif os.path.exists(CHANGED_FILE):
        os.remove(CHANGED_FILE)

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
