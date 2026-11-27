"""Place the first humanoid test actor: the player body with its stand clip.

The map work only ever needed static meshes, so nothing here has proven that a 96-bone character
with skinned weights and a motion clipboard survives the trip into the engine. This module puts
one in the plaza so the answer is a screenshot, not an opinion.

Idempotent: the imported assets are reused if they are already there, and the actor is deleted by
the map builder (label starts with MX_) before being spawned again.

Imported from build_level.py so the reliable MCP rebuild path runs it; typing a console command
is the path that failed twice today.
"""

import os

import unreal

SOURCE = "C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/batch/m_character_stand.gltf"
FOLDER = "/Game/Moxiang/Skeletal/Characters"
NAME = "SK_Character_Stand"
LABEL = "MX_CHAR_TEST"
# The two white stand-ins (animated + bind pose) exist to prove the character mesh survives import.
# They read as clutter in the city view, so they stay out of the level until P2 actually needs
# them again; flip this to True to bring both back.
PLACE_IN_LEVEL = False
LOCATION = unreal.Vector(9250.0, -6200.0, 3684.0)
# Terrain height under the plaza test spot, read from the map data (same value the player start uses).
GROUND_Z = 3675.0


def log(text):
    unreal.log("[LingXuJie] BODY: %s" % text)


def ensure_assets():
    asset_path = "%s/%s" % (FOLDER, NAME)
    mesh = None
    anim = None
    if not unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        if not os.path.exists(SOURCE):
            log("source missing: %s" % SOURCE)
            return None, None
        task = unreal.AssetImportTask()
        task.filename = SOURCE
        task.destination_path = FOLDER
        task.destination_name = NAME
        task.automated = True
        task.save = True
        task.replace_existing = True
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        paths = list(task.imported_object_paths or [])
        log("import produced %d assets" % len(paths))
        for path in paths:
            asset = unreal.EditorAssetLibrary.load_asset(path)
            if asset is None:
                continue
            kind = asset.get_class().get_name()
            log("  %-16s %s" % (kind, path))
            if kind == "SkeletalMesh":
                mesh = asset
            elif kind == "AnimSequence":
                anim = asset
    else:
        # Already imported once: find the mesh and the clip under the same folder.
        for path in unreal.EditorAssetLibrary.list_assets(FOLDER, recursive=True, include_folder=False):
            if NAME not in path:
                continue
            asset = unreal.EditorAssetLibrary.load_asset(path)
            if asset is None:
                continue
            kind = asset.get_class().get_name()
            if kind == "SkeletalMesh":
                mesh = asset
            elif kind == "AnimSequence":
                anim = asset
        log("reusing the earlier import (mesh=%s anim=%s)"
            % (mesh is not None, anim is not None))
    return mesh, anim


def place_all():
    if not PLACE_IN_LEVEL:
        log("test body hidden (PLACE_IN_LEVEL = False)")
        return 0
    mesh, anim = ensure_assets()
    if mesh is None:
        log("no skeletal mesh - skip the humanoid test")
        return 0

    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in list(subsystem.get_all_level_actors()):
        if actor.get_actor_label() in (LABEL, LABEL + "_BIND"):
            subsystem.destroy_actor(actor)

    # Two copies: one plays the clip, one stays in the bind pose. If the bind pose is a human and
    # the animated one is a heap, the fault is the animation conversion, not the skinning.
    #
    # The source rig is authored with its long axis along Y (measured: bounds extent 35 x 65 x 38 cm
    # at rotation zero), so a roll of 90 stands it up. The actor pivot is near the middle of the
    # body, hence the ground snap below rather than a hand-tuned Z.
    spawned = 0
    for label, offset, play in ((LABEL, 0.0, True), (LABEL + "_BIND", 160.0, False)):
        actor = subsystem.spawn_actor_from_class(
            unreal.SkeletalMeshActor,
            unreal.Vector(LOCATION.x + offset, LOCATION.y, LOCATION.z),
            unreal.Rotator(pitch=0.0, yaw=0.0, roll=90.0))
        if actor is None:
            log("could not spawn %s" % label)
            continue
        actor.set_actor_label(label)
        component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
        if component is None:
            log("no SkeletalMeshComponent on %s" % label)
            continue
        component.set_skeletal_mesh_asset(mesh)

        origin, extent = actor.get_actor_bounds(False)
        lift = GROUND_Z - (origin.z - extent.z)
        location = actor.get_actor_location()
        actor.set_actor_location(
            unreal.Vector(location.x, location.y, location.z + lift), False, False)
        origin, extent = actor.get_actor_bounds(False)
        log("%s bounds origin_z=%.1f extent=%.1f,%.1f,%.1f bottom=%.1f lift=%.1f"
            % (label, origin.z, extent.x, extent.y, extent.z, origin.z - extent.z, lift))
        if play and anim is not None:
            component.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
            instance = component.get_anim_instance()
            if instance is not None:
                instance.set_animation_asset(anim)
                try:
                    instance.set_looping(True)
                    instance.set_playing(True)
                except Exception as error:  # noqa: BLE001
                    log("animation setup failed: %r" % error)
        spawned += 1
        log("%s placed at %.0f, %.0f, %.0f (play=%s)"
            % (label, LOCATION.x + offset, LOCATION.y, LOCATION.z, play))
    return spawned
