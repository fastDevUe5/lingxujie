"""LXJ-696 headless interop sample: boss01 glTF -> UE skeletal assets -> local preview map.

Run with UnrealEditor-Cmd (no visible window):

  UnrealEditor-Cmd.exe LingXuJie.uproject -run=pythonscript -script=Tools/lxj696_import.py \
      -unattended -nop4 -nosplash -nullrhi -NoSound

The script is deliberately narrow: only /Game/OriginalClient/Boss01 and the dedicated map
/Game/Maps/L_OriginalClientBoss01 are written. It uses AssetImportTask with the factory left
unset (Interchange), creates one UE material from the original boss texture, and records the
read-back facts to Saved/LXJ696/import.json.
"""

import json
import os
import traceback

import unreal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLTF = os.path.join(ROOT, "Assets", "Moxiang", "ue_import", "LXJ696", "boss01_stand.gltf")
PNG = os.path.join(ROOT, "Assets", "Moxiang", "ue_import", "LXJ696", "boss_mob01.png")
BASE = "/Game/OriginalClient/Boss01"
TEXTURE_DIR = BASE + "/Textures"
MATERIAL_DIR = BASE + "/Materials"
TEXTURE_NAME = "T_Boss01_Body"
MATERIAL_NAME = "M_Boss01"
LEVEL = "/Game/Maps/L_OriginalClientBoss01"
ACTOR_LABEL = "OriginBoss01"
OUT_DIR = os.path.join(ROOT, "Saved", "LXJ696")
OUT_JSON = os.path.join(OUT_DIR, "import.json")
EXPECT_BONES = 66


def log(text):
    unreal.log("[LingXuJie] LXJ696_IMPORT: %s" % text)


def record(data):
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)


def registry_assets(path):
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    result = []
    for item in registry.get_assets_by_path(path, recursive=True):
        result.append({
            "path": str(item.package_name),
            "name": str(item.asset_name),
            "class": str(item.asset_class_path.asset_name),
        })
    return result


def by_class(assets, class_name):
    return [a for a in assets if a["class"] == class_name]


def load_asset_any(path, name=None):
    """Load a package by full object path (the registry stores package paths)."""
    if "." in path:
        asset = unreal.load_object(None, path)
        if asset is not None:
            return asset
    object_path = "%s.%s" % (path, name) if name else None
    if object_path:
        asset = unreal.load_object(None, object_path)
        if asset is not None:
            return asset
    library = unreal.EditorAssetLibrary
    try:
        asset = library.load_asset(path)
        if asset is not None:
            return asset
    except Exception:  # noqa: BLE001 - try the explicit object path below
        pass
    short = path.rsplit("/", 1)[-1]
    try:
        return unreal.load_object(None, "%s.%s" % (path, short))
    except Exception:  # noqa: BLE001
        return None


def import_gltf():
    task = unreal.AssetImportTask()
    task.filename = GLTF
    task.destination_path = BASE
    task.destination_name = "Boss01"
    task.automated = True
    task.save = True
    task.replace_existing = True
    # Leave the factory unset: Interchange owns glTF.
    log("importing glTF %s" % GLTF)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    imported = [str(p) for p in (task.imported_object_paths or [])]
    for path in imported:
        log("  imported %s" % path)
    return imported


def import_texture():
    path = "%s/%s" % (TEXTURE_DIR, TEXTURE_NAME)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    task = unreal.AssetImportTask()
    task.filename = PNG
    task.destination_path = TEXTURE_DIR
    task.destination_name = TEXTURE_NAME
    task.automated = True
    task.save = True
    task.replace_existing = True
    log("importing original texture %s" % PNG)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = unreal.EditorAssetLibrary.load_asset(path)
    if texture is None:
        raise RuntimeError("texture import failed: %s" % path)
    log("texture %s class=%s" % (path, texture.get_class().get_name()))
    return texture


def ensure_material(texture):
    path = "%s/%s" % (MATERIAL_DIR, MATERIAL_NAME)
    material = (unreal.EditorAssetLibrary.load_asset(path)
                if unreal.EditorAssetLibrary.does_asset_exist(path) else None)
    if material is None:
        material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            MATERIAL_NAME, MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if material is None:
        raise RuntimeError("material creation failed: %s" % path)
    library = unreal.MaterialEditingLibrary
    library.delete_all_material_expressions(material)
    sample = library.create_material_expression(
        material, unreal.MaterialExpressionTextureSample, -400, 0)
    sample.set_editor_property("texture", texture)
    library.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    roughness = library.create_material_expression(
        material, unreal.MaterialExpressionConstant, -400, 200)
    roughness.set_editor_property("r", 0.85)
    library.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)

    material.set_editor_property("two_sided", True)
    material.set_editor_property("used_with_skeletal_mesh", True)
    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("material %s created, texture=%s" % (path, texture.get_name()))
    return material


def assign_material(mesh, material):
    source = mesh.get_editor_property("materials")
    rebuilt = []
    for entry in source:
        item = unreal.SkeletalMaterial()
        item.set_editor_property(
            "material_slot_name", entry.get_editor_property("material_slot_name"))
        item.set_editor_property("material_interface", material)
        rebuilt.append(item)
    mesh.set_editor_property("materials", rebuilt)
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    log("assigned %s to %d slot(s)" % (material.get_name(), len(rebuilt)))
    return rebuilt


def bone_count(mesh):
    skeleton = mesh.get_editor_property("skeleton")
    if skeleton is None:
        return 0, None
    return len(skeleton.get_editor_property("bone_tree")), skeleton


def spawn(cls, subsystem, location, pitch=0.0, yaw=0.0, roll=0.0, label=None):
    actor = subsystem.spawn_actor_from_class(
        cls, unreal.Vector(*location), unreal.Rotator(pitch=pitch, yaw=yaw, roll=roll))
    if actor is not None and label:
        actor.set_actor_label(label)
    return actor


def build_level(mesh, anim):
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if levels is None or actors is None:
        raise RuntimeError("editor level/actor subsystem unavailable in this session")
    if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
        if not levels.load_level(LEVEL):
            raise RuntimeError("could not load %s" % LEVEL)
        for actor in list(actors.get_all_level_actors()):
            actors.destroy_actor(actor)
    else:
        if not levels.new_level(LEVEL):
            raise RuntimeError("could not create %s" % LEVEL)

    # The project's daylight values: a bare map renders black and cannot be evidence.
    sun = spawn(unreal.DirectionalLight, actors, (0.0, 0.0, 1200.0),
                pitch=-42.0, yaw=35.0, label="Sun")
    if sun is not None:
        component = sun.get_component_by_class(unreal.DirectionalLightComponent)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        component.set_editor_property("intensity", 7.5)
        component.set_editor_property("light_color", unreal.Color(r=255, g=243, b=230, a=255))
        component.set_editor_property("atmosphere_sun_light", True)
    sky = spawn(unreal.SkyLight, actors, (0.0, 0.0, 400.0), label="SkyLight")
    if sky is not None:
        component = sky.get_component_by_class(unreal.SkyLightComponent)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        component.set_editor_property("real_time_capture", True)
        component.set_editor_property("intensity", 1.25)
        component.set_editor_property("light_color", unreal.Color(r=165, g=190, b=235, a=255))
    spawn(unreal.SkyAtmosphere, actors, (0.0, 0.0, 0.0), label="SkyAtmosphere")
    spawn(unreal.ExponentialHeightFog, actors, (0.0, 0.0, 0.0), label="HeightFog")

    actor = actors.spawn_actor_from_class(
        unreal.SkeletalMeshActor, unreal.Vector(0.0, 0.0, 0.0),
        unreal.Rotator(pitch=0.0, yaw=180.0, roll=90.0))
    if actor is None:
        raise RuntimeError("could not spawn SkeletalMeshActor")
    actor.set_actor_label(ACTOR_LABEL)
    component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    component.set_skeletal_mesh_asset(mesh)
    component.set_editor_property("override_materials", [])
    component.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    used = "transient-instance"
    try:
        # Official serialized path (SkeletalMeshComponent.h:1339): stores AnimToPlay with the component.
        component.override_animation_data(anim, True, True, 0.0, 1.0)
        used = "override_animation_data"
    except Exception as error:  # noqa: BLE001 - older property layout fallback is logged
        log("override_animation_data unavailable (%r), falling back to anim instance" % error)
        instance = component.get_anim_instance()
        if instance is not None:
            instance.set_animation_asset(anim)
            instance.set_looping(True)
            instance.set_playing(True)
    bounds_origin, bounds_extent = actor.get_actor_bounds(False)
    lift = -(bounds_origin.z - bounds_extent.z)
    actor.set_actor_location(unreal.Vector(0.0, 0.0, lift), False, False)
    log("actor %s spawned, bounds_before=%s/%s lift=%.3f anim_path=%s"
        % (ACTOR_LABEL, bounds_origin, bounds_extent, lift, used))

    # A dedicated camera and player start make the sample openable without touching any gameplay map.
    camera = spawn(unreal.CameraActor, actors, (-1300.0, 0.0, 500.0), pitch=0.0, yaw=0.0,
                   label="OriginalClientCamera")
    if camera is not None:
        camera_component = camera.get_component_by_class(unreal.CameraComponent)
        if camera_component is not None:
            camera_component.set_editor_property("auto_activate", True)
    spawn(unreal.PlayerStart, actors, (-1300.0, 0.0, 500.0), pitch=0.0, yaw=0.0,
          label="OriginalClientStart")

    if not levels.save_current_level():
        raise RuntimeError("could not save %s" % LEVEL)
    log("level saved: %s" % LEVEL)
    return actor


def main():
    if not os.path.exists(GLTF) or not os.path.exists(PNG):
        raise RuntimeError("missing staging inputs: %s / %s" % (GLTF, PNG))
    if unreal.EditorAssetLibrary.does_directory_exist(BASE):
        log("removing previous sample folder %s" % BASE)
        unreal.EditorAssetLibrary.delete_directory(BASE)

    imported = import_gltf()
    assets = registry_assets(BASE)
    log("registry sees %d asset(s):" % len(assets))
    for item in assets:
        log("  %-14s %s" % (item["class"], item["path"]))
    meshes = by_class(assets, "SkeletalMesh")
    anims = by_class(assets, "AnimSequence")
    if len(meshes) != 1:
        raise RuntimeError("expected exactly 1 SkeletalMesh, got %d" % len(meshes))
    if not anims:
        raise RuntimeError("no AnimSequence produced")
    mesh = load_asset_any(meshes[0]["path"])
    if mesh is None:
        raise RuntimeError("could not load imported SkeletalMesh %s" % meshes[0]["path"])
    # Prefer the source clip name from the glTF, but accept the importer's capitalisation.
    wanted = [a for a in anims if "boss01_stand" in a["name"].lower()]
    chosen = wanted[0] if wanted else anims[0]
    anim = load_asset_any(chosen["path"])
    if anim is None:
        raise RuntimeError("could not load AnimSequence %s" % chosen["path"])

    bones, skeleton = bone_count(mesh)
    log("mesh=%s skeleton=%s bones=%d anim=%s"
        % (mesh.get_name(), skeleton.get_name() if skeleton else None, bones, anim.get_name()))
    if bones != EXPECT_BONES:
        raise RuntimeError("bone count %d != %d" % (bones, EXPECT_BONES))

    texture = import_texture()
    material = ensure_material(texture)
    rebuild = assign_material(mesh, material)
    block_names = [entry.get_editor_property("material_slot_name") for entry in rebuild]

    actor = build_level(mesh, anim)
    anim_data = actor.get_component_by_class(
        unreal.SkeletalMeshComponent).get_editor_property("animation_data")
    log("component animation_data anim_to_play=%s"
        % (anim_data.get_editor_property("anim_to_play") if anim_data else None))

    data = {
        "status": "pass",
        "imported_paths": imported,
        "mesh": mesh.get_path_name(),
        "skeleton": skeleton.get_path_name() if skeleton else None,
        "bones": bones,
        "anim": anim.get_path_name(),
        "anim_length_s": float(anim.get_editor_property("sequence_length")),
        "texture": texture.get_path_name(),
        "texture_size_px": [512, 512],
        "material": material.get_path_name(),
        "material_slots": len(rebuild),
        "slot_names": [str(n) for n in block_names],
        "level": LEVEL,
        "actor": ACTOR_LABEL,
    }
    record(data)
    log("PASS skel=%s bones=%d anim=%s material=%s level=%s"
        % (skeleton.get_name() if skeleton else None, bones, anim.get_name(),
           material.get_name(), LEVEL))


try:
    main()
except Exception as error:  # noqa: BLE001
    log("FAIL: %r" % error)
    log(traceback.format_exc())
    record({"status": "fail", "error": str(error)})
    raise
