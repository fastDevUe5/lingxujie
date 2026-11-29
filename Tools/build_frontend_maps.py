"""Create the three front-end maps and point each one at its own GameMode.

Scenes are separate maps with their own GameMode (Docs/SCENE-ARCHITECTURE.md). This tool does the boring
part: creates the map if missing, sets World Settings > Default Game Mode, and for the creation scene lays
down the preview character the camera orbits.

    bash Tools/uepy.sh Tools/build_frontend_maps.py
    bash Tools/uepy.sh Tools/build_frontend_maps.py --check     # report only

The creation scene's room (map 103's inn cluster) and the login background are NOT built here - the maps are
deliberately bare so the architecture can be verified without any art.
"""

import os
import sys

import unreal

MAP_DIR = "/Game/Maps"
SCENES = (
    ("L_Login", "LXJLoginGameMode"),
    ("L_CharMake", "LXJCharMakeGameMode"),
    ("L_CharSelect", "LXJSelectGameMode"),
)

# The player mesh stands in for the character being made; the parts library (hair/face swapping) comes next.
PREVIEW_MESH = ("/Game/Moxiang/Skeletal/Characters/m_character_stand/SkeletalMeshes/"
                "SK_ManImport/m_character_stand/SkeletalMeshes/SK_Man.SK_Man")
PREVIEW_SPOT = unreal.Vector(0.0, 0.0, 0.0)
PREVIEW_TAG = "CreationPreview"
MODEL_ROLL = 90.0
MODEL_SCALE = 1.743


def log(text):
    unreal.log("[LingXuJie] MAPS: %s" % text)
    print(text)


def game_mode_class(name):
    path = "/Script/LingXuJie.%s" % name
    loaded = unreal.load_class(None, path)
    if loaded is None:
        log("MISSING class %s (was the module rebuilt?)" % path)
    return loaded


def map_path(name):
    return "%s/%s" % (MAP_DIR, name)


def ensure_map(name, mode_name, check_only):
    path = map_path(name)
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    exists = unreal.EditorAssetLibrary.does_asset_exist(path)
    if check_only:
        log("%-12s exists=%s" % (name, exists))
        return exists

    if not exists:
        created = levels.new_level(path)
        log("%-12s created -> %s" % (name, created))
    else:
        levels.load_level(path)
        log("%-12s loaded" % name)

    mode = game_mode_class(mode_name)
    if mode is None:
        return False

    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    settings = world.get_world_settings()
    settings.set_editor_property("default_game_mode", mode)
    log("%-12s DefaultGameMode -> %s" % (name, mode.get_name()))

    # Every front-end scene gets the daylight: an unlit map renders black, which reads as "the agent did
    # nothing" (measured repeatedly on 2026-11-29). Content comes later; light does not wait for it.
    build_daylight()

    if name == "L_CharMake":
        # The preview character is NOT placed here on purpose: the client's creation state creates the
        # character at runtime (CCharMake::Init -> CHARMAKEMGR->CreateNewCharacter), so the map must be
        # empty before the player has chosen anything. Pass --preview only for a throwaway visual check.
        if "--preview" in sys.argv[1:]:
            build_preview()
    levels.save_current_level()
    log("%-12s saved" % name)
    return True


def build_daylight():
    """The project's existing daylight, so the scene is not pitch black.

    A bare map has no lights at all: the first version of this tool created an empty level and the preview
    character rendered into blackness (measured 2026-11-29). Same numbers as Tools/build_level.py.
    """
    def spawn(cls, location, pitch=0.0, yaw=0.0, roll=0.0, label=None):
        actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
            cls, unreal.Vector(*location), unreal.Rotator(pitch=pitch, yaw=yaw, roll=roll))
        if actor is not None and label:
            actor.set_actor_label(label)
        return actor

    for actor in list(unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()):
        if actor.get_actor_label().startswith(("Sun", "SkyLight", "SkyAtmosphere", "HeightFog")):
            unreal.get_editor_subsystem(unreal.EditorActorSubsystem).destroy_actor(actor)

    sun = spawn(unreal.DirectionalLight, (0.0, 0.0, 1200.0), pitch=-42.0, yaw=35.0, label="Sun")
    if sun is not None:
        component = sun.get_component_by_class(unreal.DirectionalLightComponent)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        component.set_editor_property("intensity", 7.5)
        component.set_editor_property("light_color", unreal.Color(r=255, g=243, b=230, a=255))
        component.set_editor_property("atmosphere_sun_light", True)

    sky = spawn(unreal.SkyLight, (0.0, 0.0, 400.0), label="SkyLight")
    if sky is not None:
        component = sky.get_component_by_class(unreal.SkyLightComponent)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        component.set_editor_property("real_time_capture", True)
        component.set_editor_property("intensity", 1.25)
        component.set_editor_property("light_color", unreal.Color(r=165, g=190, b=235, a=255))

    spawn(unreal.SkyAtmosphere, (0.0, 0.0, 0.0), label="SkyAtmosphere")
    spawn(unreal.ExponentialHeightFog, (0.0, 0.0, 0.0), label="HeightFog")
    log("daylight added (sun + sky atmosphere + sky light + fog)")


def build_preview():
    """One character mesh tagged CreationPreview: what ALXJCharMakePawn orbits and turns."""
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in list(subsystem.get_all_level_actors()):
        if actor.get_actor_label() == "MX_CREATION_PREVIEW":
            subsystem.destroy_actor(actor)

    mesh = unreal.EditorAssetLibrary.load_asset(PREVIEW_MESH)
    if mesh is None:
        log("preview mesh missing: %s" % PREVIEW_MESH)
        return

    actor = subsystem.spawn_actor_from_class(
        unreal.SkeletalMeshActor, PREVIEW_SPOT, unreal.Rotator(pitch=0.0, yaw=0.0, roll=MODEL_ROLL))
    if actor is None:
        log("could not spawn the preview character")
        return
    actor.set_actor_label("MX_CREATION_PREVIEW")
    actor.set_editor_property("tags", [unreal.Name(PREVIEW_TAG)])
    component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    component.set_skeletal_mesh_asset(mesh)
    component.set_relative_scale3d(unreal.Vector(MODEL_SCALE, MODEL_SCALE, MODEL_SCALE))
    log("preview character placed at (0,0,0) with tag %s" % PREVIEW_TAG)


def main(argv):
    check_only = "--check" in argv
    results = [ensure_map(name, mode_name, check_only) for name, mode_name in SCENES]
    log("%d of %d scene(s) %s" % (sum(1 for ok in results if ok), len(results),
                                 "present" if check_only else "ready"))
    if not check_only and results[0]:
        # Leave the editor on the login scene: it is the flow's entry point, so that is what the owner
        # should see after a build (the creation scene is one Enter away).
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(map_path("L_Login"))


try:
    main(sys.argv[1:])
except Exception as error:  # noqa: BLE001
    import traceback
    log("FATAL: %r" % error)
    log(traceback.format_exc())
