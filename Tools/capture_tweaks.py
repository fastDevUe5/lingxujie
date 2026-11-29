"""Record the human deltas: compare the live scene with the committed snapshot, write what differs.

The counterpart of apply_hand_tweaks: the builder generates, a human moves things, and this turns those
moves into persistent data so the next rebuild re-applies them instead of throwing them away. It only
records what actually differs - the generated value is taken from Assets/Map/level_snapshot.json (the
committed record of the last accepted scene) and the human value from the live level.

Run it after adjusting the scene by hand, review the git diff, write the note, commit:

    bash Tools/capture_tweaks.sh

A tweak whose live value has been put back to the generated value is removed: that is the "restore"
half of Epic's model (an override you undo should stop existing, not linger).

Fields captured: location, rotation, scale, and for light components intensity / attenuation_radius /
cast_shadows.
"""

import json
import os

import unreal

PATH = os.path.join(unreal.Paths.project_dir(), "Assets", "Map", "hand_tweaks.json")
SNAPSHOT = os.path.join(unreal.Paths.project_dir(), "Assets", "Map", "level_snapshot.json")

POSITION_TOLERANCE = 0.5
ROTATION_TOLERANCE = 0.1
SCALE_TOLERANCE = 0.001
LIGHT_TOLERANCE = 0.01


def _snapshot_actors():
    with open(SNAPSHOT, encoding="utf-8") as handle:
        return {entry["label"]: entry for entry in json.load(handle)["actors"]}


def _light_values(actor):
    for component in actor.get_components_by_class(unreal.LightComponent):
        values = {}
        for field in ("intensity", "attenuation_radius"):
            try:
                values[field] = round(float(component.get_editor_property(field)), 2)
            except Exception:  # noqa: BLE001
                continue
        try:
            values["cast_shadows"] = bool(component.get_editor_property("cast_shadows"))
        except Exception:  # noqa: BLE001
            pass
        return values or None
    return None


def main():
    previous = {}
    if os.path.exists(PATH):
        with open(PATH, encoding="utf-8") as handle:
            for entry in json.load(handle).get("tweaks", []):
                if entry.get("label"):
                    previous[entry["label"]] = entry

    snapshot = _snapshot_actors()

    tweaks = []
    moved_out = []
    unchanged = 0

    for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        label = str(actor.get_actor_label())
        base = snapshot.get(label)
        if base is None:
            # An actor the snapshot never saw: a hand-placed actor, which no delta can express because
            # there is nothing generated to deviate from.
            if label in previous:
                continue
            location = actor.get_actor_location()
            moved_out.append("%s (new actor at %.0f, %.0f, %.0f)" % (label, location.x, location.y, location.z))
            continue

        location = actor.get_actor_location()
        rotation = actor.get_actor_rotation()
        scale = actor.get_actor_scale3d()

        generated = {}
        live = {}

        generated_location = [base.get("x", 0.0), base.get("y", 0.0), base.get("z", 0.0)]
        live_location = [round(location.x, 1), round(location.y, 1), round(location.z, 1)]
        if max(abs(generated_location[i] - live_location[i]) for i in range(3)) > POSITION_TOLERANCE:
            generated["location"] = generated_location
            live["location"] = live_location

        if "pitch" in base:
            generated_rotation = [base["pitch"], base["yaw"], base["roll"]]
            live_rotation = [round(rotation.pitch, 2), round(rotation.yaw, 2), round(rotation.roll, 2)]
            if max(abs(generated_rotation[i] - live_rotation[i]) for i in range(3)) > ROTATION_TOLERANCE:
                generated["rotation"] = generated_rotation
                live["rotation"] = live_rotation

        if "scale" in base:
            generated_scale = list(base["scale"])
            live_scale = [round(scale.x, 3), round(scale.y, 3), round(scale.z, 3)]
            if max(abs(generated_scale[i] - live_scale[i]) for i in range(3)) > SCALE_TOLERANCE:
                generated["scale"] = generated_scale
                live["scale"] = live_scale

        light = _light_values(actor)
        if light:
            base_light = base.get("light") or {}
            changed_light = {}
            for field, value in light.items():
                old = base_light.get(field)
                if old is None:
                    continue
                tolerance = LIGHT_TOLERANCE if isinstance(value, float) else 0
                if isinstance(value, bool):
                    if bool(old) != value:
                        changed_light[field] = value
                elif abs(float(old) - float(value)) > tolerance:
                    changed_light[field] = value
            if changed_light:
                generated["light"] = {field: base_light[field] for field in changed_light}
                live["light"] = changed_light

        if not live:
            unchanged += 1
            if label in previous:
                # Back to the generated value: the override is no longer a deviation, so drop it.
                moved_out.append("%s (reverted to the generated value)" % label)
            continue

        entry = {
            "label": label,
            "generated": generated,
            "set": live,
            "note": previous.get(label, {}).get("note", ""),
        }
        tweaks.append(entry)

    document = {
        "version": 1,
        "note": "Hand-tweak deltas: generated by Tools/capture_tweaks.sh, applied last by build_level. "
                "Every entry needs a note saying why the human moved it (audit_tweaks checks).",
        "tweaks": sorted(tweaks, key=lambda item: item["label"]),
    }
    os.makedirs(os.path.dirname(PATH), exist_ok=True)
    with open(PATH, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(document, handle, indent=1)
        handle.write("\n")

    print("capture: %d delta(s) recorded, %d actor(s) unchanged" % (len(tweaks), unchanged))
    for entry in document["tweaks"]:
        fields = ", ".join(sorted(entry["set"].keys()))
        note = entry["note"] or "<EMPTY NOTE - audit_tweaks will fail until you write one>"
        print("  %-26s %s   %s" % (entry["label"], fields, note))
    if moved_out:
        print("  no longer deviations (dropped): %s" % ", ".join(moved_out[:10]))
    print("wrote %s" % PATH)


# No __main__ guard: run_python executes this as __mcp__ (gotcha #155).
main()
