"""Apply the hand-tweak deltas recorded in Assets/Map/hand_tweaks.json.

This is the project's version of what Epic calls manual editing / Data Overrides in UE 5.8's PCG: the
builder produces the bulk, a human adjustment is stored as a persistent delta, and the delta is
re-applied after regeneration instead of being discarded (researched in NEXT-SESSION 307).

Semantics:
  * `set` always wins - it is the value the human chose, and the file is the record of intent.
  * `generated` is what the builder placed when the tweak was captured. If the builder now produces
    something different, the tweak sits on a baseline that has moved: the value is still applied, but a
    warning names it and Saved/hand_tweaks_stale.json is written so the shell layer can report it. That
    is the dangerous case in Epic's model too - an override silently outliving the code it deviated from.
  * A label that no longer exists is skipped with a warning, never silently ignored.

Fields a tweak may set: location, rotation, scale, light.{intensity, attenuation_radius, cast_shadows}.
"""

import json
import math
import os

import unreal

TWEAKS_PATH = os.path.join(unreal.Paths.project_dir(), "Assets", "Map", "hand_tweaks.json")
STALE_PATH = os.path.join(unreal.Paths.project_saved_dir(), "hand_tweaks_stale.json")

POSITION_TOLERANCE = 0.5   # cm
ROTATION_TOLERANCE = 0.1   # degrees
SCALE_TOLERANCE = 0.001
LIGHT_TOLERANCE = 0.01


def log(text):
    unreal.log("[LingXuJie] TWEAKS: %s" % text)


def load():
    if not os.path.exists(TWEAKS_PATH):
        return []
    try:
        with open(TWEAKS_PATH, encoding="utf-8") as handle:
            return json.load(handle).get("tweaks", [])
    except Exception as error:  # noqa: BLE001 - a broken file must be loud, not fatal
        log("could not read %s: %s" % (TWEAKS_PATH, error))
        return []


def _current(actor, key):
    if key == "location":
        location = actor.get_actor_location()
        return [location.x, location.y, location.z]
    if key == "rotation":
        rotation = actor.get_actor_rotation()
        return [rotation.pitch, rotation.yaw, rotation.roll]
    if key == "scale":
        scale = actor.get_actor_scale3d()
        return [scale.x, scale.y, scale.z]
    return None


def _differs(key, a, b):
    if a is None or b is None:
        return True
    if key == "location":
        return max(abs(a[i] - b[i]) for i in range(3)) > POSITION_TOLERANCE
    if key == "rotation":
        return max(abs(a[i] - b[i]) for i in range(3)) > ROTATION_TOLERANCE
    return max(abs(a[i] - b[i]) for i in range(3)) > SCALE_TOLERANCE


def _apply_light(actor, values):
    for component in actor.get_components_by_class(unreal.LightComponent):
        for field, value in values.items():
            try:
                component.set_editor_property(field, value)
            except Exception as error:  # noqa: BLE001
                log("could not set light %s on %s: %s" % (field, actor.get_actor_label(), error))
        return True
    return False


def apply_tweaks():
    """Apply every recorded delta. Returns (applied, stale, missing)."""
    tweaks = load()
    if not tweaks:
        log("no recorded deltas")
        return 0, [], []

    by_label = {}
    for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        by_label[str(actor.get_actor_label())] = actor

    applied = 0
    stale = []
    missing = []

    for entry in tweaks:
        label = entry.get("label")
        actor = by_label.get(label)
        if actor is None:
            missing.append(label)
            log("MISSING %s - the delta refers to an actor the builder no longer creates" % label)
            continue

        values = entry.get("set") or {}
        generated = entry.get("generated") or {}

        # Baseline check before overwriting: compare what the builder placed with what was recorded.
        for key in ("location", "rotation", "scale"):
            if key in values:
                now = _current(actor, key)
                if key in generated and _differs(key, now, generated[key]):
                    stale.append({"label": label, "field": key,
                                  "generated": generated[key], "builder_now": now})
                    log("BASE MOVED %s.%s: recorded %s, builder now %s - review the delta"
                        % (label, key, generated[key], now))

        if "location" in values:
            actor.set_actor_location(unreal.Vector(*values["location"]), False, False)
        if "rotation" in values:
            actor.set_actor_rotation(unreal.Rotator(*values["rotation"]), False)
        if "scale" in values:
            actor.set_actor_scale3d(unreal.Vector(*values["scale"]))
        if "light" in values:
            if not _apply_light(actor, values["light"]):
                log("no light component on %s" % label)
        applied += 1

    if os.path.exists(STALE_PATH):
        os.remove(STALE_PATH)
    if stale:
        with open(STALE_PATH, "w", encoding="utf-8") as handle:
            json.dump({"count": len(stale), "stale": stale}, handle, indent=1)

    log("applied %d delta(s), %d with a moved baseline, %d missing actor(s)"
        % (applied, len(stale), len(missing)))
    return applied, stale, missing


# No __main__ guard needed: this module is imported by build_level (it never runs itself).
