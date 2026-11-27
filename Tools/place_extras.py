"""Put back the actors that build_level.py does not create itself.

The level is rebuilt from scratch on every run (new_level), so anything placed by a one-off
script disappears on the next rebuild. This module re-places what is still wanted, idempotently,
and build_level.py calls place_all() before saving the level.

2026-11-27 cleanup: the bird, the bobu reference model and the static boss statue were practice
imports used to debug the skeletal pipeline. They are removed here so a rebuild no longer brings
them back; only the background music stays until the map's own BGM replaces it (P1.2).
"""

import unreal

MUSIC = {
    "label": "MX_AMBIENT_MUSIC",
    "sound": "/Game/Moxiang/Audio/S_bg_login.S_bg_login",
    "location": (8950.0, -6200.0, 3800.0),
    "volume": 0.6,
}

# Labels this module owns. Old practice actors are listed so an existing level gets cleaned even
# if the map builder skipped them for some reason.
LABELS = [MUSIC["label"], "MX_BIRD_TEST", "MX_BOBU_TEST", "MX_BOSS001_STATIC",
          "MX_BODY01_TEST", "MX_BODY01_TEST_BIND"]


def log(text):
    unreal.log("[LingXuJie] EXTRA: %s" % text)


def _remove(subsystem, labels):
    removed = 0
    for actor in subsystem.get_all_level_actors():
        if actor.get_actor_label() in labels:
            subsystem.destroy_actor(actor)
            removed += 1
    return removed


def _place_music(subsystem, spec):
    track = unreal.EditorAssetLibrary.load_asset(spec["sound"])
    if track is None:
        log("%s: sound missing %s" % (spec["label"], spec["sound"]))
        return 0
    location = unreal.Vector(*spec["location"])
    actor = subsystem.spawn_actor_from_class(unreal.AmbientSound, location,
                                             unreal.Rotator(0.0, 0.0, 0.0))
    if actor is None:
        log("%s: spawn returned nothing" % spec["label"])
        return 0
    actor.set_actor_label(spec["label"])

    component = actor.get_component_by_class(unreal.AudioComponent)
    if component is None:
        log("%s: no audio component" % spec["label"])
        return 0
    component.set_editor_property("sound", track)
    component.set_editor_property("auto_activate", True)
    component.set_editor_property("volume_multiplier", spec.get("volume", 1.0))
    return 1


def place_all():
    """Remove the previous copies and place them again. Safe to call on every rebuild."""
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    removed = _remove(subsystem, LABELS)

    placed = _place_music(subsystem, MUSIC)

    log("extras: %d placed (%d removed first)" % (placed, removed))
    return placed
