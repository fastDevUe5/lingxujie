"""Build the character-creation scene in L_CharMake: the client's map-103 inn A-cluster.

CCharMake::Init loads map 103 and stands the character in the inn/shop cluster (A cluster). The
fixed client's 103 geometry and textures are already unpacked under Assets/Moxiang/ue_import:
103_arch_103_*.obj + 103_arch.json (20 groups, of which the A cluster is 8) and 103_terrain.obj
(a flat 512x512 m height, z = 0). This builder places only that A cluster, the flat terrain and the
project's daylight; the exterior Tiananlou cluster (B) and the 36 login props are out of scope for
the creation screen.

The preview is one SkeletalMeshActor tagged CreationPreview in the A-cluster courtyard, in front of
the red lattice wall01 (engine (2000, -2750, 0); the earlier (2650, -1800) center only looked into
the open sky/dark wall in PIE). ALXJCharMakeGameMode reads that actor's location, hides it and spawns
the two sex libraries there at PIE time; the panel, stance and scale logic stay in C++. The actor's
SK_Man mesh is only for editor visibility.

    bash Tools/build_charmake_scene.sh    # official commandlet (imports >12 assets, GUI closed)
    bash Tools/uepy.sh Tools/build_creation_scene.py   # re-place after the assets exist (editor)

Reproducible and placement-safe:
  * existing /Game/Moxiang/103_*.uasset textures are reused (project textures are the fallback);
  * existing M_Moxiang_Building[_Masked] masters are loaded, never rebuilt here (the old
    cache-driven path deleted and recreated them and turned other maps' material instances grey);
  * M_LZ_103_* material instances and SM_LZ_103_* meshes are created only when missing;
  * re-running after the first build is placement-only and never deletes unrelated assets.
"""

import json
import os
import sys

import unreal

ROOT = "C:/Users/tk/Desktop/lingxujie"
TOOLS = os.path.join(ROOT, "Tools")
IMPORT_DIR = os.path.join(ROOT, "Assets", "Moxiang", "ue_import")
TEXTURE_DIRS = (
    os.path.join(IMPORT_DIR, "textures"),
    os.path.join(ROOT, "Assets", "Moxiang", "textures_png"),
)
LEVEL = "/Game/Maps/L_CharMake"
MAP = "103"

# The client's inn/shop cluster in map 103 (the rest of the 20 arch groups is the Tiananlou exterior
# B cluster, not visible from the creation shot). Engine coordinates are (obj.x, -obj.y, obj.z).
A_CLUSTER = (
    "103_daco01", "103_floor00", "103_floor01", "103_light00",
    "103_pillar02", "103_wall01", "103_wall02", "wall_inn_04",
)
CHAR_SPOT = (2000.0, -2750.0, 0.0)
CHAR_GROUND_Z = 0.0          # measured: 103_terrain.obj is flat, z spans exactly 0..0
HEAD_HEIGHT = 160.0
CAMERA_EYE = (2000.0, -3200.0, 200.0)
PREVIEW_MESH = ("/Game/Moxiang/Skeletal/Characters/m_character_stand/SkeletalMeshes/"
                "SK_ManImport/m_character_stand/SkeletalMeshes/SK_Man.SK_Man")
PREVIEW_TAG = "CreationPreview"
PREVIEW_LABEL = "MX_CREATION_PREVIEW"
MODEL_ROLL = 90.0
MODEL_SCALE = 1.743

if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import build_moxiang_map as bm  # noqa: E402 - import only; build() does not run on import


def log(text):
    unreal.log("[LingXuJie] CHARMAKE-SCENE: %s" % text)
    print(text)


def safe_set(obj, name, value):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception as error:  # noqa: BLE001
        log("  could not set %s: %s" % (name, error))
        return False


def spawn(cls, location=(0.0, 0.0, 0.0), pitch=0.0, yaw=0.0, roll=0.0, label=None):
    # Keyword arguments on purpose: unreal.Rotator's positional order is (roll, pitch, yaw).
    actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
        cls, unreal.Vector(*location), unreal.Rotator(pitch=pitch, yaw=yaw, roll=roll))
    if actor is not None and label:
        actor.set_actor_label(label)
    return actor


def asset_path(name):
    return "/Game/Moxiang/%s" % name


def load_existing(name, kind):
    """An existing project asset of the requested kind, or None. Never creates or deletes."""
    path = asset_path(name)
    if not unreal.EditorAssetLibrary.does_asset_exist(path):
        return None
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if asset is not None and isinstance(asset, kind):
        return asset
    log("%-16s %s exists but is not a %s; ignoring" % (name, path, kind.__name__))
    return None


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
    mode = unreal.load_class(None, "/Script/LingXuJie.LXJCharMakeGameMode")
    if mode is None:
        log("missing class /Script/LingXuJie.LXJCharMakeGameMode")
        return
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world is None:
        log("no editor world; cannot set the game mode")
        return
    world.get_world_settings().set_editor_property("default_game_mode", mode)
    log("default game mode -> %s" % mode.get_name())


def mesh_for(entry):
    name = entry["mesh"]
    mesh = load_existing(name, unreal.StaticMesh)
    if mesh is not None:
        log("%-14s existing mesh %s" % (entry["slug"], name))
        return mesh
    source = os.path.join(IMPORT_DIR, entry["obj"])
    if not os.path.exists(source):
        log("%-14s MISSING source %s" % (entry["slug"], source))
        return None
    mesh = bm.import_obj(source, name)
    log("%-14s imported mesh %s (%s)" % (entry["slug"], name, entry["obj"]))
    return mesh


def texture_for_slug(slug):
    texture = load_existing(slug, unreal.Texture2D)
    if texture is not None:
        return texture
    for folder in TEXTURE_DIRS:
        for extension in (".png", ".PNG"):
            source = os.path.join(folder, slug + extension)
            if not os.path.exists(source):
                continue
            texture = bm.import_texture(slug, source)
            if texture is not None:
                log("%-14s imported texture %s <- %s" % (slug, slug, source))
                return texture
    log("%-14s no texture source (plain material fallback)" % slug)
    return None


def master_material(name, masked):
    material = load_existing(name, unreal.Material)
    if material is not None:
        return material
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path(name)):
        log("%-16s exists but is not a Material; leaving it alone" % name)
        return None
    # Existing masters are never rebuilt: deleting/recreating M_Moxiang_Building invalidates other
    # maps' material instances (the old builder's cache behaviour turned the JP city grey).
    return bm.make_building_master(name, masked)


def material_for(entry, texture, masters):
    name = entry["material"]
    material = load_existing(name, unreal.MaterialInstanceConstant)
    if material is not None:
        return material
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path(name)):
        log("%-16s exists but is not a MaterialInstanceConstant; leaving it alone" % name)
        return None
    master = masters["masked" if entry.get("masked") else "opaque"]
    if master is None or texture is None:
        return None
    material = bm.make_texture_instance(name, master, texture)
    log("%-14s created material instance %s <- %s" % (entry["slug"], name, texture.get_name()))
    return material


def plain_material():
    material = load_existing("M_LZ_103_Stone", unreal.Material)
    if material is None:
        material = bm.make_surface_material("M_LZ_103_Stone", (0.42, 0.40, 0.37), 0.9)
    ensure_nanite_usage(material, "M_LZ_103_Stone")
    return material


def ensure_nanite_usage(material, name):
    """A commandlet-created material does not get the editor's lazy usage flags; MapCheck warns."""
    if material is None:
        return
    try:
        if material.get_editor_property("used_with_nanite"):
            return
        material.set_editor_property("used_with_nanite", True)
        unreal.EditorAssetLibrary.save_loaded_asset(material)
        log("material %s: enabled Nanite usage" % name)
    except Exception as error:  # noqa: BLE001
        log("material %s: could not set Nanite usage: %s" % (name, error))


def build_arch():
    groups = [group for group in bm.load_city_manifest(os.path.join(IMPORT_DIR, "%s_arch.json" % MAP))
              if group.get("slug") in A_CLUSTER]
    if len(groups) != len(A_CLUSTER):
        log("manifest has %d of the %d A-cluster groups" % (len(groups), len(A_CLUSTER)))
    masters = {
        "opaque": master_material("M_Moxiang_Building", False),
        "masked": master_material("M_Moxiang_Building_Masked", True),
    }
    plain = plain_material()
    placed = 0
    textured = 0
    for entry in groups:
        mesh = mesh_for(entry)
        if mesh is None:
            continue
        texture = texture_for_slug(entry["slug"])
        material = material_for(entry, texture, masters) if texture is not None else None
        if material is not None:
            textured += 1
        else:
            material = plain
        actor = bm.place(mesh, material, entry["label"], quiet=True)
        if actor is not None:
            placed += 1
        log("%-14s placed=%s mesh=%s material=%s texture=%s" % (
            entry["slug"], actor is not None, entry["mesh"],
            material.get_name() if material is not None else "none",
            texture.get_name() if texture is not None else "none"))
    log("arch: %d of %d A-cluster group(s) placed (%d textured)" % (placed, len(groups), textured))
    return placed


def build_terrain():
    name = "SM_LZ_103_TERRAIN"
    mesh = load_existing(name, unreal.StaticMesh)
    if mesh is None:
        source = os.path.join(IMPORT_DIR, "%s_terrain.obj" % MAP)
        if not os.path.exists(source):
            log("terrain source missing: %s" % source)
            return None
        mesh = bm.import_obj(source, name)
        log("imported terrain mesh %s" % name)
    material = load_existing("M_LZ_103_Ground", unreal.Material)
    if material is None:
        material = bm.make_surface_material("M_LZ_103_Ground", (0.21, 0.27, 0.14), 0.95)
    ensure_nanite_usage(material, "M_LZ_103_Ground")
    placed = bm.place(mesh, material, "MX_LZ_103_TERRAIN", quiet=True)
    log("terrain %s (103 terrain is flat z=0)" % ("placed" if placed is not None else "NOT placed"))
    return placed


def build_daylight():
    """The project's daylight, the same numbers as build_frontend_maps.py / build_level.py."""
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
        safe_set(component, "intensity", 1.25)
        safe_set(component, "light_color", unreal.Color(r=165, g=190, b=235, a=255))

    spawn(unreal.SkyAtmosphere, (0.0, 0.0, 0.0), label="SkyAtmosphere")

    fog = spawn(unreal.ExponentialHeightFog, (0.0, 0.0, 0.0), label="HeightFog")
    if fog is not None:
        component = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
        safe_set(component, "fog_density", 0.004)
        safe_set(component, "fog_height_falloff", 0.05)
        safe_set(component, "fog_inscattering_luminance", unreal.LinearColor(0.55, 0.66, 0.85, 1.0))
    log("daylight: sun + sky atmosphere + sky light + fog")


def find_actor(label):
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in subsystem.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def build_preview_standin():
    """The tagged actor ALXJCharMakeGameMode reads the spawn location from (the part spawn is C++)."""
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    existing = find_actor(PREVIEW_LABEL)
    if existing is not None:
        subsystem.destroy_actor(existing)
    mesh = unreal.EditorAssetLibrary.load_asset(PREVIEW_MESH)
    if mesh is None:
        log("preview mesh missing: %s" % PREVIEW_MESH)
        return None
    actor = subsystem.spawn_actor_from_class(
        unreal.SkeletalMeshActor,
        unreal.Vector(CHAR_SPOT[0], CHAR_SPOT[1], CHAR_GROUND_Z),
        unreal.Rotator(pitch=0.0, yaw=0.0, roll=MODEL_ROLL))
    if actor is None:
        log("could not spawn the preview stand-in")
        return None
    actor.set_actor_label(PREVIEW_LABEL)
    actor.set_editor_property("tags", [unreal.Name(PREVIEW_TAG)])
    component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    component.set_skeletal_mesh_asset(mesh)
    component.set_relative_scale3d(unreal.Vector(MODEL_SCALE, MODEL_SCALE, MODEL_SCALE))
    log("preview stand-in at (%.0f, %.0f, %.0f) tag %s (the game mode hides it and spawns the part libraries)"
        % (CHAR_SPOT[0], CHAR_SPOT[1], CHAR_GROUND_Z, PREVIEW_TAG))
    return actor


def look_at(eye, target):
    """A rotator that points from eye to target (UE: yaw about Z, pitch about Y, negative = down)."""
    delta = target - eye
    horizontal = (delta.x * delta.x + delta.y * delta.y) ** 0.5
    yaw = unreal.MathLibrary.atan2(delta.y, delta.x) * 180.0 / 3.141592653589793
    pitch = unreal.MathLibrary.atan2(delta.z, horizontal) * 180.0 / 3.141592653589793
    return unreal.Rotator(pitch=pitch, yaw=yaw, roll=0.0)


def set_camera():
    """Editor viewport only: a creation-shot-like camera; PIE uses the pawn's authored fixed shot."""
    subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    eye = unreal.Vector(*CAMERA_EYE)
    target = unreal.Vector(CHAR_SPOT[0], CHAR_SPOT[1], CHAR_GROUND_Z + HEAD_HEIGHT)
    rotation = look_at(eye, target)
    try:
        subsystem.set_level_viewport_camera_info(eye, rotation)
        location, current = subsystem.get_level_viewport_camera_info()
        log("editor camera at %.0f, %.0f, %.0f yaw %.1f pitch %.1f" % (
            location.x, location.y, location.z, current.yaw, current.pitch))
    except Exception as error:  # noqa: BLE001 - a commandlet has no viewport; not a build failure
        log("editor camera not set: %s" % error)


def main(argv):
    levels = ensure_level()
    if "--check" in argv:
        actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
        log("%s holds %d actor(s)" % (LEVEL, len(actors)))
        return
    empty_level()
    ensure_game_mode()
    placed_terrain = build_terrain()
    placed_arch = build_arch()
    build_daylight()
    preview = build_preview_standin()
    saved = levels.save_current_level()
    log("saved %s (saved=%s)" % (LEVEL, saved))
    try:
        bm.flush_cache()
    except Exception as error:  # noqa: BLE001
        log("import cache not saved: %s" % error)
    set_camera()
    ok = placed_arch == len(A_CLUSTER) and preview is not None
    log("CHARMAKE_SCENE_BUILD: %s (arch=%d/%d terrain=%s preview=%s)" % (
        "PASS" if ok else "FAIL", placed_arch, len(A_CLUSTER),
        placed_terrain is not None, preview is not None))


try:
    main(sys.argv[1:])
except Exception as error:  # noqa: BLE001
    import traceback
    log("FATAL: %r" % error)
    log(traceback.format_exc())
