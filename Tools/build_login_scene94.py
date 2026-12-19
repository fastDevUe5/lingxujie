"""Build the fixed CN2025 map-94 login scene in L_Login (LXJ-552).

Reads Saved/LoginScene94/plan.json (written by Tools/prepare_login_scene94_assets.py, pure Python) and
rebuilds /Game/Maps/L_Login from fixed map 94 data:

  * two quads from login_bgall.mod: MX_LZ_94_BG (login_bg, opaque) at UE y=-817.2, MX_LZ_94_CH
    (login_ch, masked) at UE y=-658.5, both with their fixed OBJ coordinates (actor at the origin);
  * MX_LZ_94_MANG: the one placed login_mang row of 94.map (line 18) as a SkeletalMeshActor playing
    the 79-frame single-node looping animation; the five zero-transform rows are NOT placed;
  * LoginSceneCamera: eye from login_bgall.mod Camera01 NODE_TM, aimed at the background plane
    centre, fov fitted to the 1286x760 floating PIE window (scene has no GX_LIGHT: unlit materials);
  * the old placeholder daylight actors (build_frontend_maps.py) are removed by the rebuild.

>12 assets (3 textures, 3 masters, 3 MICs, 2 static meshes, skeletal mesh + anim) -> this script is
meant to run through the official pythonscript commandlet with the GUI editor closed:

    bash Tools/build_login_scene94.sh
    # -> LOGIN_SCENE94_BUILD: PASS (planes=2/2 mang=1/1 camera=1 saved=True problems=0)

Re-running in the editor (bash Tools/uepy.sh Tools/build_login_scene94.py) reuses the existing assets.
"""

import json
import os
import sys

import unreal

ROOT = "C:/Users/tk/Desktop/lingxujie"
TOOLS = os.path.join(ROOT, "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import build_moxiang_map as bm  # noqa: E402 - import only; build() does not run on import

PLAN = os.path.join(ROOT, "Saved", "LoginScene94", "plan.json")
ASSET_DIR = "/Game/Moxiang"


def log(text):
    unreal.log("[LingXuJie] LOGIN-SCENE94: %s" % text)
    print(text)


def safe_set(obj, name, value):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception as error:  # noqa: BLE001
        log("set %s on %s failed: %s" % (name, obj.get_name(), error))
        return False


def asset_path(name):
    return "%s/%s" % (ASSET_DIR, name)


def load_existing(name, kind):
    path = asset_path(name)
    if not unreal.EditorAssetLibrary.does_asset_exist(path):
        return None
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if asset is not None and isinstance(asset, kind):
        return asset
    log("%s exists but is not a %s" % (path, kind.__name__))
    return None


def normalize_object_path(value):
    text = str(value)
    if "." in text.rsplit("/", 1)[-1]:
        return text.rsplit(".", 1)[0]
    return text


def ensure_level():
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ok = levels.load_level(PLAN_DATA["level"])
    log("loaded %s -> %s" % (PLAN_DATA["level"], ok))
    return levels


def empty_level():
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    removed = 0
    for actor in list(subsystem.get_all_level_actors()):
        if subsystem.destroy_actor(actor):
            removed += 1
    log("cleared %d actor(s) (the level is rebuilt from the fixed map 94 data)" % removed)


def ensure_game_mode():
    mode = unreal.load_class(None, "/Script/LingXuJie.%s" % PLAN_DATA["game_mode"])
    if mode is None:
        log("missing class LXJLoginGameMode")
        return False
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world is None:
        log("no editor world; cannot set the game mode")
        return False
    world.get_world_settings().set_editor_property("default_game_mode", mode)
    log("default game mode -> %s" % mode.get_name())
    return True


# ---------------------------------------------------------------- textures -----

def ensure_texture(entry):
    name = entry["name"]
    path = asset_path(name)
    source = os.path.join(ROOT, entry["file"])
    if not os.path.exists(source):
        log("%-14s MISSING source %s" % (name, source))
        return None
    texture = load_existing(name, unreal.Texture2D)
    if texture is None:
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", source)
        task.set_editor_property("destination_path", ASSET_DIR)
        task.set_editor_property("destination_name", name)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", True)
        try:
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        except Exception as error:  # noqa: BLE001
            log("%-14s texture import failed: %s: %s" % (name, type(error).__name__, error))
            return None
        texture = unreal.EditorAssetLibrary.load_asset(path)
        log("%-14s imported texture <- %s" % (name, entry["file"]))
    if texture is None or not isinstance(texture, unreal.Texture2D):
        log("%-14s import produced no Texture2D" % name)
        return None
    changed = False
    try:
        if not bool(texture.get_editor_property("srgb")):
            texture.set_editor_property("srgb", True)
            changed = True
        if texture.get_editor_property("compression_settings") != unreal.TextureCompressionSettings.TC_DEFAULT:
            texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_DEFAULT)
            changed = True
        if texture.get_editor_property("lod_group") != unreal.TextureGroup.TEXTUREGROUP_WORLD:
            texture.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
            changed = True
    except Exception as error:  # noqa: BLE001
        log("%-14s texture option readback failed: %s" % (name, error))
    if changed:
        unreal.EditorAssetLibrary.save_loaded_asset(texture)
    return texture


# ---------------------------------------------------------------- materials ----

def ensure_master(entry):
    name = entry["name"]
    existing = load_existing(name, unreal.Material)
    if existing is not None:
        return existing
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(name, ASSET_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if material is None:
        log("%-22s could not create master" % name)
        return None
    mel = unreal.MaterialEditingLibrary
    sample = mel.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, -520, 0)
    sample.set_editor_property("parameter_name", "BaseTex")
    mel.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    blend = entry["blend"]
    if blend == "MASKED":
        mel.connect_material_property(sample, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
        material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    elif blend == "TRANSLUCENT":
        mel.connect_material_property(sample, "A", unreal.MaterialProperty.MP_OPACITY)
        material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", bool(entry["two_sided"]))
    if entry.get("disable_depth_test"):
        material.set_editor_property("disable_depth_test", True)
    mel.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("%-22s created master (%s unlit two_sided=%s disable_depth_test=%s)" % (
        name, blend, entry["two_sided"], entry.get("disable_depth_test", False)))
    return material


def ensure_mic(entry, masters, textures):
    name = entry["name"]
    master = masters.get(entry["master"])
    texture = textures.get(entry["texture"])
    if master is None or texture is None:
        log("%-14s missing master/texture for MIC" % name)
        return None
    existing = load_existing(name, unreal.MaterialInstanceConstant)
    if existing is not None:
        return existing
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    instance = tools.create_asset(name, ASSET_DIR, unreal.MaterialInstanceConstant,
                                  unreal.MaterialInstanceConstantFactoryNew())
    if instance is None:
        log("%-14s could not create MIC" % name)
        return None
    mel = unreal.MaterialEditingLibrary
    mel.set_material_instance_parent(instance, master)
    mel.set_material_instance_texture_parameter_value(instance, "BaseTex", texture)
    unreal.EditorAssetLibrary.save_loaded_asset(instance)
    log("%-14s created MIC <- %s / %s" % (name, master.get_name(), texture.get_name()))
    return instance


# ---------------------------------------------------------------- meshes -------

def ensure_plane_mesh(entry, mic):
    source = os.path.join(ROOT, entry["obj"])
    mesh = bm.import_obj(source, entry["mesh"])
    if mesh is None:
        log("%-14s OBJ import failed (%s)" % (entry["mesh"], entry["obj"]))
        return None
    if mic is not None:
        slots = mesh.get_editor_property("static_materials")
        current = None
        if slots:
            material = slots[0].get_editor_property("material_interface")
            current = normalize_object_path(material.get_path_name()) if material else None
        if current != normalize_object_path(asset_path(entry["material"])):
            mesh.set_material(0, mic)
            unreal.EditorAssetLibrary.save_loaded_asset(mesh)
            log("%-14s material slot 0 -> %s" % (entry["mesh"], mic.get_name()))
    return mesh


def import_anim(anim_plan):
    stem = anim_plan["stem"]
    mesh_path = anim_plan["mesh_asset"]
    anim_path = anim_plan["anim_asset"]
    mesh = unreal.EditorAssetLibrary.load_asset(mesh_path) if \
        unreal.EditorAssetLibrary.does_asset_exist(mesh_path) else None
    anim_asset = unreal.EditorAssetLibrary.load_asset(anim_path) if \
        unreal.EditorAssetLibrary.does_asset_exist(anim_path) else None
    if isinstance(mesh, unreal.SkeletalMesh) and isinstance(anim_asset, unreal.AnimSequence):
        return mesh, anim_asset
    source = os.path.join(ROOT, anim_plan["gltf"])
    if not os.path.exists(source):
        log("%-14s MISSING glTF %s (run py Tools/prepare_login_scene94_assets.py)" % (stem, source))
        return None, None
    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = "%s/%s" % (anim_plan["import_root"], stem)
    task.destination_name = "SK_LZ_94_" + stem.upper()
    task.automated = True
    task.save = True
    task.replace_existing = False
    task.replace_existing_settings = False
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as error:  # noqa: BLE001
        log("%-14s animated glTF import failed: %s: %s" % (stem, type(error).__name__, error))
        return None, None
    try:
        unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(
            ["%s/%s" % (anim_plan["import_root"], stem)], True, False)
    except Exception:  # noqa: BLE001
        pass
    mesh = unreal.EditorAssetLibrary.load_asset(mesh_path) if \
        unreal.EditorAssetLibrary.does_asset_exist(mesh_path) else None
    anim_asset = unreal.EditorAssetLibrary.load_asset(anim_path) if \
        unreal.EditorAssetLibrary.does_asset_exist(anim_path) else None
    if not isinstance(mesh, unreal.SkeletalMesh) or not isinstance(anim_asset, unreal.AnimSequence):
        folder = "%s/%s" % (anim_plan["import_root"], stem)
        for path in unreal.EditorAssetLibrary.list_assets(folder, recursive=True,
                                                           include_folder=False):
            asset = unreal.EditorAssetLibrary.load_asset(path)
            if isinstance(asset, unreal.SkeletalMesh) and mesh is None:
                mesh = asset
            elif isinstance(asset, unreal.AnimSequence) and anim_asset is None:
                anim_asset = asset
    if not isinstance(mesh, unreal.SkeletalMesh) or not isinstance(anim_asset, unreal.AnimSequence):
        log("%-14s animated glTF produced mesh=%s anim=%s" % (stem, mesh, anim_asset))
        return None, None
    log("%-14s imported skeletal mesh=%s anim=%s length=%.4fs" % (
        stem, mesh.get_path_name(), anim_asset.get_name(),
        float(anim_asset.get_editor_property("sequence_length"))))
    return mesh, anim_asset


def bind_anim_material(mesh, mic):
    if mesh is None or mic is None:
        return 0
    slots = mesh.get_editor_property("materials")
    changed = 0
    rebuilt = []
    for slot in slots:
        slot_name = str(slot.get_editor_property("material_slot_name"))
        item = unreal.SkeletalMaterial()
        item.set_editor_property("material_slot_name", slot_name)
        item.set_editor_property("material_interface", mic)
        rebuilt.append(item)
        current = slot.get_editor_property("material_interface")
        if current is None or normalize_object_path(current.get_path_name()) != \
                normalize_object_path(asset_path(mic.get_name())):
            changed += 1
    if changed:
        mesh.set_editor_property("materials", rebuilt)
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    return changed


# ---------------------------------------------------------------- actors -------

def place_plane(entry, mesh, mic):
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = subsystem.spawn_actor_from_class(
        unreal.StaticMeshActor, unreal.Vector(*entry["location"]))
    if actor is None:
        return None
    actor.set_actor_label(entry["label"])
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component is None:
        return None
    component.set_static_mesh(mesh)
    if mic is not None:
        component.set_material(0, mic)
    component.set_editor_property("cast_shadow", False)
    actor.set_actor_scale3d(unreal.Vector(*entry["scale"]))
    return actor


def place_mang(anim_plan, mesh, anim_asset, mic):
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    location = unreal.Vector(*anim_plan["location"])
    rotation = unreal.Rotator(pitch=anim_plan["rotation"][1], yaw=anim_plan["rotation"][2],
                              roll=anim_plan["rotation"][0])
    actor = subsystem.spawn_actor_from_class(unreal.SkeletalMeshActor, location, rotation)
    if actor is None:
        return None
    actor.set_actor_label(anim_plan["label"])
    component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    if component is None:
        return None
    component.set_skeletal_mesh_asset(mesh)
    component.set_editor_property("cast_shadow", bool(anim_plan["cast_shadow"]))
    if mic is not None:
        component.set_material(0, mic)
    component.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    data = component.get_editor_property("animation_data")
    data.set_editor_property("anim_to_play", anim_asset)
    data.set_editor_property("saved_looping", True)
    data.set_editor_property("saved_playing", True)
    data.set_editor_property("saved_position", 0.0)
    data.set_editor_property("saved_play_rate", 1.0)
    component.set_editor_property("animation_data", data)
    component.set_animation(anim_asset)
    component.play(True)
    actor.set_actor_scale3d(unreal.Vector(*anim_plan["scale"]))
    return actor


def place_camera(camera_plan):
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    eye = unreal.Vector(*camera_plan["eye"])
    rotation = unreal.Rotator(pitch=camera_plan["pitch"], yaw=camera_plan["yaw"], roll=0.0)
    actor = subsystem.spawn_actor_from_class(unreal.CameraActor, eye, rotation)
    if actor is None:
        return None
    actor.set_actor_label(camera_plan["label"])
    component = actor.get_component_by_class(unreal.CameraComponent)
    if component is not None:
        component.set_editor_property("field_of_view", float(camera_plan["fov"]))
    ok = safe_set(actor, "auto_activate_for_player", unreal.AutoReceiveInput.PLAYER0)
    log("camera %s at (%.4f, %.4f, %.4f) yaw %.4f pitch %.4f fov %.2f auto_activate=%s" % (
        camera_plan["label"], eye.x, eye.y, eye.z, rotation.yaw, rotation.pitch,
        camera_plan["fov"], ok))
    return actor if ok else None


def set_editor_view(camera_plan):
    subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    try:
        subsystem.set_level_viewport_camera_info(
            unreal.Vector(*camera_plan["eye"]),
            unreal.Rotator(pitch=camera_plan["pitch"], yaw=camera_plan["yaw"], roll=0.0))
        location, current = subsystem.get_level_viewport_camera_info()
        log("editor camera at %.1f, %.1f, %.1f yaw %.1f pitch %.1f" % (
            location.x, location.y, location.z, current.yaw, current.pitch))
    except Exception as error:  # noqa: BLE001 - a commandlet has no viewport
        log("editor camera not set: %s" % error)


PLAN_DATA = {}


def main():
    global PLAN_DATA
    with open(PLAN, encoding="utf-8") as handle:
        PLAN_DATA = json.load(handle)
    levels = ensure_level()
    empty_level()
    mode_ok = ensure_game_mode()

    textures = {}
    for entry in PLAN_DATA["textures"]:
        texture = ensure_texture(entry)
        if texture is not None:
            textures[entry["name"]] = texture
    masters = {}
    for entry in PLAN_DATA["masters"]:
        master = ensure_master(entry)
        if master is not None:
            masters[entry["name"]] = master
    mics = {}
    for entry in PLAN_DATA["material_instances"]:
        mic = ensure_mic(entry, masters, textures)
        if mic is not None:
            mics[entry["name"]] = mic

    planes_placed = 0
    failures = []
    for entry in PLAN_DATA["planes"]:
        mic = mics.get(entry["material"])
        mesh = ensure_plane_mesh(entry, mic)
        if mesh is None:
            failures.append("%s mesh missing" % entry["label"])
            continue
        actor = place_plane(entry, mesh, mic)
        if actor is None:
            failures.append("%s spawn failed" % entry["label"])
            continue
        planes_placed += 1

    anim_plan = PLAN_DATA["animated"]
    mang_mesh, mang_anim = import_anim(anim_plan)
    mang_placed = 0
    if mang_mesh is None or mang_anim is None:
        failures.append("login_mang skeletal mesh/animation missing")
    else:
        changed = bind_anim_material(mang_mesh, mics.get(anim_plan["material"]))
        log("login_mang material slots rebound=%d" % changed)
        actor = place_mang(anim_plan, mang_mesh, mang_anim, mics.get(anim_plan["material"]))
        if actor is None:
            failures.append("login_mang spawn failed")
        else:
            mang_placed = 1

    camera = place_camera(PLAN_DATA["camera"])
    if camera is None:
        failures.append("camera spawn failed")

    saved = levels.save_current_level()
    log("saved %s (saved=%s)" % (PLAN_DATA["level"], saved))
    try:
        bm.flush_cache()
    except Exception as error:  # noqa: BLE001
        log("import cache not saved: %s" % error)
    set_editor_view(PLAN_DATA["camera"])
    ok = (planes_placed == len(PLAN_DATA["planes"]) and mang_placed == 1 and camera is not None
          and saved and mode_ok and not failures
          and len(textures) == len(PLAN_DATA["textures"])
          and len(masters) == len(PLAN_DATA["masters"])
          and len(mics) == len(PLAN_DATA["material_instances"]))
    log("LOGIN_SCENE94_BUILD: %s (planes=%d/%d mang=%d/1 camera=%d saved=%s mode=%s "
        "textures=%d/%d masters=%d/%d mics=%d/%d problems=%d)" % (
            "PASS" if ok else "FAIL", planes_placed, len(PLAN_DATA["planes"]), mang_placed,
            1 if camera is not None else 0, saved, mode_ok, len(textures),
            len(PLAN_DATA["textures"]), len(masters), len(PLAN_DATA["masters"]), len(mics),
            len(PLAN_DATA["material_instances"]), len(failures)))
    for item in failures:
        log("  PROBLEM: %s" % item)


try:
    main()
except Exception as error:  # noqa: BLE001
    import traceback
    log("FATAL: %r" % error)
    log(traceback.format_exc())
    raise
