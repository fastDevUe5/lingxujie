"""Build L_CharSelect from the fixed client's map 97 static architecture (LXJ-527).

Inputs (read-only, landed by LXJ-526):
  * Assets/Moxiang/ue_import/97_arch.json     18 texture groups (LXJ-526 verifies 10607v / 11059tri)
  * Assets/Moxiang/ue_import/97_arch_*.obj    world-space OBJ per texture group (OBJ axes x, client z, height;
                                              Unreal's OBJ import negates Y -> UE (x, -clientZ, height))
  * Assets/Moxiang/textures_png/<texture>.png 18 texture PNGs (LXJ-526 verifies all present)

Outputs (Content/ is not committed):
  * /Game/Moxiang/T_LZ_97_ARCH_<SLUG>         18 textures (forced sRGB / TC_DEFAULT / TEXTUREGROUP_WORLD)
  * /Game/Moxiang/SM_LZ_97_ARCH_<SLUG>        18 static meshes (bm.import_obj)
  * /Game/Moxiang/M_LZ_97_ARCH_<SLUG>         18 material instances (M_Moxiang_Building + BaseTex)
  * /Game/Maps/L_CharSelect                   18 StaticMeshActors MX_LZ_97_ARCH_<SLUG> + Sun/SkyLight/
                                              SkyAtmosphere/HeightFog + camera SelectScene97Camera

Scope: static architecture + a visible lighting/camera baseline only. The 19 objects from 97.map
(9 star_001, 8 fire, 1 97_titan_mang, 1 wood_lamp01) are a separate card; 97.map has no GX_LIGHT and
no HFL, so daylight and the camera are inferred placeholders, not verified client values.

Official commandlet (GUI editor closed; 18 textures + 18 meshes + 18 MICs > 12 assets):
    bash Tools/build_select_scene97.sh
Expected: SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 lights=4 camera=1 actors=23)
Placement-only rerun in the open editor (assets exist and are cached):
    bash Tools/uepy.sh Tools/build_select_scene97.py
"""

import json
import math
import os

import unreal

ROOT = "C:/Users/tk/Desktop/lingxujie"
TOOLS = os.path.join(ROOT, "Tools")
IMPORT_DIR = os.path.join(ROOT, "Assets", "Moxiang", "ue_import")
TEXTURE_DIR = os.path.join(ROOT, "Assets", "Moxiang", "textures_png")
ARCH_JSON = os.path.join(IMPORT_DIR, "%s_arch.json" % "97")
LEVEL = "/Game/Maps/L_CharSelect"
GAME_MODE = "/Script/LingXuJie.LXJSelectGameMode"
MESH_PREFIX = "SM_LZ_97_ARCH_"
TEX_PREFIX = "T_LZ_97_ARCH_"
MAT_PREFIX = "M_LZ_97_ARCH_"
LABEL_PREFIX = "MX_LZ_97_ARCH_"
CAMERA_LABEL = "SelectScene97Camera"
# Inferred interior viewpoint (LXJ-527): the map has no camera/lights in 97.map. Eyes inside the
# cave looking toward the throne/Titan cluster; rerun placement-only to adjust.
CAMERA_LOCATION = (11500.0, -8400.0, 1400.0)
CAMERA_TARGET = (9200.0, -12400.0, 900.0)
MASTER_OPAQUE = "M_Moxiang_Building"
MASTER_MASKED = "M_Moxiang_Building_Masked"


def log(text):
    unreal.log("[LingXuJie] SELECT_SCENE97: %s" % text)
    print(text)


def safe_set(obj, name, value):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception as error:  # noqa: BLE001
        log("could not set %s: %s" % (name, error))
        return False


def spawn(cls, location=(0.0, 0.0, 0.0), pitch=0.0, yaw=0.0, roll=0.0, label=None):
    actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
        cls, unreal.Vector(*location), unreal.Rotator(pitch=pitch, yaw=yaw, roll=roll))
    if actor is not None and label:
        actor.set_actor_label(label)
    return actor


def ensure_level():
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
        ok = levels.load_level(LEVEL)
        log("loaded %s -> %s" % (LEVEL, ok))
    else:
        created = levels.new_level(LEVEL)
        log("new_level(%s) -> %s" % (LEVEL, created))
    return levels


def empty_level():
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    removed = 0
    for actor in list(subsystem.get_all_level_actors()):
        if subsystem.destroy_actor(actor):
            removed += 1
    log("cleared %d actor(s) (the level is rebuilt from the source data)" % removed)


def ensure_game_mode():
    mode = unreal.load_class(None, GAME_MODE)
    if mode is None:
        log("missing class %s" % GAME_MODE)
        return False
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world is None:
        log("no editor world; cannot set the game mode")
        return False
    world.get_world_settings().set_editor_property("default_game_mode", mode)
    log("default game mode -> %s" % mode.get_name())
    return True


def ensure_color_texture(texture, slug):
    """Force colour sampling for the PNGs (same as build_creation_scene.ensure_color_texture)."""
    if texture is None:
        return texture
    changed = False
    try:
        wanted_compression = unreal.TextureCompressionSettings.TC_DEFAULT
        if texture.get_editor_property("compression_settings") != wanted_compression:
            texture.set_editor_property("compression_settings", wanted_compression)
            changed = True
        if not texture.get_editor_property("srgb"):
            texture.set_editor_property("srgb", True)
            changed = True
        if texture.get_editor_property("lod_group") != unreal.TextureGroup.TEXTUREGROUP_WORLD:
            texture.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
            changed = True
    except Exception as error:  # noqa: BLE001
        log("%-14s could not force colour texture settings: %s" % (slug, error))
        return texture
    if changed:
        unreal.EditorAssetLibrary.save_loaded_asset(texture)
        log("%-14s forced colour texture settings (sRGB / TC_DEFAULT / TEXTUREGROUP_WORLD)" % slug)
    return texture


def build_arch(bm):
    groups = json.load(open(ARCH_JSON, encoding="utf-8")).get("groups", [])
    if len(groups) != 18:
        log("97_arch.json has %d groups, expected 18" % len(groups))
        return 0, 0, 0
    masters = {
        False: unreal.EditorAssetLibrary.load_asset("/Game/Moxiang/" + MASTER_OPAQUE),
        True: unreal.EditorAssetLibrary.load_asset("/Game/Moxiang/" + MASTER_MASKED),
    }
    if masters[False] is None:
        log("missing master %s" % MASTER_OPAQUE)
        return 0, 0, 0
    placed = 0
    textures_ok = 0
    materials_ok = 0
    for entry in groups:
        slug = entry["slug"]
        upper = slug.upper()
        source_texture = os.path.join(TEXTURE_DIR, "%s.png" % entry["texture"])
        texture = bm.import_texture(TEX_PREFIX + upper, source_texture)
        if texture is not None:
            ensure_color_texture(texture, slug)
            textures_ok += 1
        else:
            log("%-14s MISSING texture source %s" % (slug, source_texture))

        source_obj = os.path.join(IMPORT_DIR, entry["obj"])
        mesh = bm.import_obj(source_obj, MESH_PREFIX + upper)
        if mesh is None:
            log("%-14s MISSING/failed mesh import %s" % (slug, source_obj))
            continue

        material = None
        if texture is not None:
            masked = bool(entry.get("masked")) and masters[True] is not None
            material = bm.make_texture_instance(MAT_PREFIX + upper,
                                                masters[masked], texture)
            if material is not None:
                materials_ok += 1
        actor = bm.place(mesh, material, LABEL_PREFIX + upper, quiet=True)
        if actor is not None:
            placed += 1
        log("%-14s placed=%s mesh=%s material=%s texture=%s" % (
            slug, actor is not None, MESH_PREFIX + upper,
            material.get_name() if material is not None else "none",
            texture.get_name() if texture is not None else "none"))
    log("arch: %d of %d group(s) placed (%d textured, %d materials)" % (
        placed, len(groups), textures_ok, materials_ok))
    return placed, textures_ok, materials_ok


def build_daylight():
    """Project daylight baseline (same numbers as build_creation_scene.py). Inferred for map 97."""
    sun = spawn(unreal.DirectionalLight, (0.0, 0.0, 1200.0), pitch=-42.0, yaw=35.0, label="Sun")
    if sun is not None:
        component = sun.get_component_by_class(unreal.DirectionalLightComponent)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        safe_set(component, "intensity", 7.5)
        safe_set(component, "light_color", unreal.Color(r=255, g=243, b=230, a=255))
        safe_set(component, "atmosphere_sun_light", True)
        safe_set(component, "light_source_angle", 1.4)
        safe_set(component, "cast_shadows", True)

    sky = spawn(unreal.SkyLight, (0.0, 0.0, 400.0), label="SkyLight")
    if sky is not None:
        component = sky.get_component_by_class(unreal.SkyLightComponent)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        safe_set(component, "real_time_capture", True)
        safe_set(component, "intensity", 2.5)
        safe_set(component, "cast_shadows", False)
        safe_set(component, "light_color", unreal.Color(r=165, g=190, b=235, a=255))

    spawn(unreal.SkyAtmosphere, (0.0, 0.0, 0.0), label="SkyAtmosphere")

    fog = spawn(unreal.ExponentialHeightFog, (0.0, 0.0, 0.0), label="HeightFog")
    if fog is not None:
        component = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
        safe_set(component, "fog_density", 0.004)
        safe_set(component, "fog_height_falloff", 0.05)
        safe_set(component, "fog_inscattering_luminance", unreal.LinearColor(0.55, 0.66, 0.85, 1.0))
    log("daylight: sun + sky atmosphere + sky light + fog")
    return 4


def build_camera():
    """One camera actor for the PIE view (AutoActivateForPlayer=PLAYER0) + the editor viewport."""
    eye = unreal.Vector(*CAMERA_LOCATION)
    target = unreal.Vector(*CAMERA_TARGET)
    dx = target.x - eye.x
    dy = target.y - eye.y
    dz = target.z - eye.z
    horizontal = (dx * dx + dy * dy) ** 0.5
    yaw = math.degrees(math.atan2(dy, dx)) if horizontal > 1e-6 else 0.0
    pitch = math.degrees(math.atan2(dz, horizontal)) if horizontal > 1e-6 else 0.0
    rotation = unreal.Rotator(pitch=pitch, yaw=yaw, roll=0.0)
    actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
        unreal.CameraActor, eye, rotation)
    if actor is None:
        log("camera spawn failed")
        return 0
    actor.set_actor_label(CAMERA_LABEL)
    ok = safe_set(actor, "auto_activate_for_player", unreal.AutoReceiveInput.PLAYER0)
    log("camera %s at (%.0f,%.0f,%.0f) yaw %.1f pitch %.1f auto_activate=%s" % (
        CAMERA_LABEL, eye.x, eye.y, eye.z, yaw, pitch, ok))
    try:
        unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(
            eye, rotation)
    except Exception as error:  # noqa: BLE001 - commandlet has no viewport
        log("editor camera not set: %s" % error)
    return 1 if ok else 0


def main():
    import sys
    if TOOLS not in sys.path:
        sys.path.insert(0, TOOLS)
    import build_moxiang_map as bm  # noqa: E402

    levels = ensure_level()
    empty_level()
    mode_ok = ensure_game_mode()
    placed, textures_ok, materials_ok = build_arch(bm)
    lights = build_daylight()
    camera = build_camera()
    saved = levels.save_current_level()
    bm.flush_cache()
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    ok = (placed == 18 and textures_ok == 18 and materials_ok == 18 and lights == 4
          and camera == 1 and mode_ok and len(actors) == 23 and saved)
    log("SELECT_SCENE97_BUILD: %s (arch=%d/18 textures=%d/18 materials=%d/18 lights=%d camera=%d "
        "mode=%s actors=%d saved=%s)" % (
            "PASS" if ok else "FAIL", placed, textures_ok, materials_ok, lights, camera,
            mode_ok, len(actors), saved))
    if not ok:
        raise SystemExit(1)


try:
    main()
except Exception as error:  # noqa: BLE001
    import traceback
    traceback.print_exc()
    print("SELECT_SCENE97_BUILD: FAIL exception=%s: %s" % (type(error).__name__, error))
    unreal.log_error("[LingXuJie] SELECT_SCENE97_BUILD: FAIL %s" % error)
    raise
