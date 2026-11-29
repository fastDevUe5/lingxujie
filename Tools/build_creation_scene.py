"""Build the character-creation scene: the client's login map 103, lit with the project's own daylight.

Data comes from the client, and the import sources are already on disk:

    py Tools/build_map_obj.py --map 103      # manual, done 2026-11-29
      -> Assets/Moxiang/ue_import/103_terrain.obj, 103_arch_103_*.obj, 103_arch.json

The scene is the client's: `CCharMake::Init` calls MAP->InitMap(103) - the login map - and stands the new
character at (16021.42, 0, 12884.08) facing 40 degrees. The arch and terrain come from the same recovered
data as Lanzhou, so this file reuses Tools/build_moxiang_map.py's import/placement helpers instead of
re-deriving them (the module does not run its own build() when imported).

Lighting is deliberately NOT the client's: the owner asked for the project's existing daylight, so this
uses the same sun / SkyAtmosphere / SkyLight / fog numbers as Tools/build_level.py.

    bash Tools/uepy.sh Tools/build_creation_scene.py
    bash Tools/uepy.sh Tools/build_creation_scene.py --check     # report what is in the level

Idempotent: the level is emptied and rebuilt from the source data on every run.
"""

import json
import os
import sys

import unreal

ROOT = "C:/Users/tk/Desktop/lingxujie"
STUDY = "C:/Users/tk/Desktop/moxiang-study"
TOOLS = os.path.join(ROOT, "Tools")
IMPORT_DIR = os.path.join(ROOT, "Assets", "Moxiang", "ue_import")
LEVEL = "/Game/Maps/LXJCharMake"
MAP = "103"          # overridden by --map; the client loads 103 for creation and 97 for selection

# Measured in this engine's copy of map 103 (client_src's numbers - (16021,0,12884) / eye
# (16307,30.6,12567) - land 8 km away in another build of the map, so they cannot be used):
#   * the 天安楼 building complex is at UE x ~18900, y ~-5200;
#   * the inn interior is its own volume around x ~1800, y ~-2000, where the map's FLOOR00/FLOOR01 and
#     the wall_inn_04 group sit - measured with Saved/scratch/probe_inn_groups.py.
CHAR_SPOT = unreal.Vector(1770.0, -1785.0, 0.0)
CHAR_YAW = 90.0
CAMERA_EYE = unreal.Vector(1770.0, -2235.0, 200.0)
HEAD_HEIGHT = 160.0        # the character is 161 cm tall (LXJCharacter.cpp) - aim at the head, not the feet

# The .mod model is Y-up, so it needs the same roll the player character applies (LXJCharacter.cpp:91,
# FRotator(0, 180, 90)). On a SkeletalMeshActor the mesh *is* the root component, so a relative rotation
# is silently ignored - measured: six candidate relative rotations all produced identical bounds. The
# roll therefore goes on the actor itself.
MODEL_ROLL = 90.0
MODEL_SCALE = 1.743

if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import build_moxiang_map as bm  # noqa: E402


def log(text):
    unreal.log("[LingXuJie] CREATE-SCENE: %s" % text)
    print(text)


def safe_set(obj, name, value):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception as error:  # noqa: BLE001
        log("  could not set %s: %s" % (name, error))
        return False


def spawn(cls, location=(0.0, 0.0, 0.0), pitch=0.0, yaw=0.0, roll=0.0, label=None):
    # Keyword arguments on purpose: unreal.Rotator's positional order is (roll, pitch, yaw), so
    # `Rotator(0, 40, 90)` is pitch 40 / yaw 90, not what the code reads as. Measured 2026-11-29:
    # the character came out lying on its back because of exactly that.
    actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
        cls, unreal.Vector(*location), unreal.Rotator(pitch=pitch, yaw=yaw, roll=roll))
    if actor is not None and label:
        actor.set_actor_label(label)
    return actor


def ensure_level():
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
        levels.load_level(LEVEL)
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
    log("cleared %d actor(s)" % removed)


def build_terrain():
    mesh = bm.import_obj(os.path.join(IMPORT_DIR, "%s_terrain.obj" % MAP), "SM_LZ_%s_TERRAIN" % MAP)
    if mesh is None:
        log("terrain import failed")
        return None
    material = bm.make_surface_material("M_LZ_%s_Ground" % MAP, (0.21, 0.27, 0.14), 0.95)
    placed = bm.place(mesh, material, "MX_LZ_%s_TERRAIN" % MAP, quiet=True)
    log("terrain %s" % ("placed" if placed is not None else "NOT placed"))
    return placed


def texture_source_for(slug):
    """A file Unreal can import for this texture slug.

    103_arch.json carries `png: null` for every group because Tools/build_map_obj.py converts client
    textures with Pillow, which this machine's Python does not have (measured: no PIL in either the engine
    Python or the PATH one). All twenty sources do exist though - four are .TIF, sixteen are client .DDS
    (measured, Saved/scratch/find_textures.py) - and Unreal reads TIF directly while .DDS needs the
    project's own converter (Tools/dds_to_png.py, pure Python, the same one build_character uses).
    """
    for folder in ("tga", "tif"):
        for extension in (".TGA", ".tga", ".TIF", ".tif"):
            path = os.path.join(STUDY, "resources", folder, slug + extension)
            if os.path.exists(path):
                return path

    dds = os.path.join(STUDY, "resources", "dds", slug + ".dds")
    if os.path.exists(dds):
        target = os.path.join(IMPORT_DIR, "textures", slug + ".png")
        if os.path.exists(target):
            return target
        try:
            import dds_to_png
            os.makedirs(os.path.dirname(target), exist_ok=True)
            width, height = dds_to_png.convert(dds, target)
            log("converted %s.dds -> png (%dx%d)" % (slug, width, height))
            return target
        except Exception as error:  # noqa: BLE001 - a missing texture is not fatal, the part stays plain
            log("could not convert %s.dds: %s" % (slug, error))
            return None

    for folder in ("tga", "tif"):
        path = os.path.join(STUDY, "resources", folder, slug + ".bmp")
        if os.path.exists(path):
            return path
    return None


def build_arch():
    groups = bm.load_city_manifest(os.path.join(IMPORT_DIR, "%s_arch.json" % MAP))
    if not groups:
        log("no arch manifest; the login map has no static buildings to place")
        return 0
    plain = bm.make_surface_material("M_LZ_%s_Stone" % MAP, (0.42, 0.40, 0.37), 0.9)
    masters = {
        "opaque": bm.make_building_master("M_Moxiang_Building", False),
        "masked": bm.make_building_master("M_Moxiang_Building_Masked", True),
    }
    placed = 0
    textured = 0
    for entry in groups:
        mesh = bm.import_obj(os.path.join(IMPORT_DIR, entry["obj"]), entry["mesh"])
        if mesh is None:
            continue
        material = plain
        source = texture_source_for(entry["slug"]) if entry.get("png") is not None \
            else texture_source_for(entry["slug"])
        if source is not None:
            texture = bm.import_texture(entry["slug"], source)
            if texture is not None:
                key = "masked" if entry.get("masked") else "opaque"
                material = bm.make_texture_instance(entry["material"], masters[key], texture)
                textured += 1
        if bm.place(mesh, material, entry["label"], quiet=True) is not None:
            placed += 1
    log("arch: %d of %d group(s) placed (%d textured)" % (placed, len(groups), textured))
    return placed


def build_daylight():
    """The project's golden-hour daylight, copied from Tools/build_level.py:build_lighting()."""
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


def find_asset(name_part, kind=unreal.SkeletalMesh):
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    for asset in registry.get_assets_by_path("/Game/Moxiang/Skeletal", recursive=True):
        if name_part.lower() not in str(asset.asset_name).lower():
            continue
        loaded = unreal.EditorAssetLibrary.load_asset(str(asset.package_name) + "." + str(asset.asset_name))
        if isinstance(loaded, kind):
            return loaded
    return None


def ground_height(x, y):
    """Terrain height under a spot, so the character stands on the land instead of at z=0."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    start = unreal.Vector(x, y, 6000.0)
    end = unreal.Vector(x, y, -6000.0)
    hit = unreal.SystemLibrary.line_trace_single(
        world, start, end, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, [],
        unreal.DrawDebugTrace.NONE, True)
    # HitResult exposes is_valid + location in Python; blocking_hit is not exposed as an attribute.
    if hit is not None and getattr(hit, "is_valid", False):
        return hit.location.z
    return 0.0


def build_character():
    """Stand the player's mesh on the client's spot. Parts swap comes later (see NEXT-SESSION 331)."""
    mesh = find_asset("SK_Man")
    if mesh is None:
        log("SK_Man not found; no character in the scene")
        return None
    z = ground_height(CHAR_SPOT.x, CHAR_SPOT.y)
    actor = spawn(unreal.SkeletalMeshActor, (CHAR_SPOT.x, CHAR_SPOT.y, z),
                  yaw=CHAR_YAW, roll=MODEL_ROLL, label="MX_CREATION_CHARACTER")
    if actor is None:
        return None
    component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    component.set_skeletal_mesh_asset(mesh)
    component.set_relative_scale3d(unreal.Vector(MODEL_SCALE, MODEL_SCALE, MODEL_SCALE))
    clip = find_asset("stand_default", unreal.AnimSequence)
    if clip is not None:
        component.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        component.play_animation(clip, True)
    log("character at %.0f, %.0f, %.0f facing %.0f (clip %s)"
        % (CHAR_SPOT.x, CHAR_SPOT.y, z, CHAR_YAW, clip.get_name() if clip else "none"))
    return actor


def look_at(eye, target):
    """A rotator that points from eye to target (UE: yaw about Z, pitch about Y, negative = down)."""
    delta = target - eye
    horizontal = (delta.x * delta.x + delta.y * delta.y) ** 0.5
    yaw = unreal.MathLibrary.atan2(delta.y, delta.x) * 180.0 / 3.141592653589793
    pitch = unreal.MathLibrary.atan2(delta.z, horizontal) * 180.0 / 3.141592653589793
    return unreal.Rotator(pitch=pitch, yaw=yaw, roll=0.0)


def set_camera():
    subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    target = unreal.Vector(CHAR_SPOT.x, CHAR_SPOT.y, ground_height(CHAR_SPOT.x, CHAR_SPOT.y) + HEAD_HEIGHT)
    rotation = look_at(CAMERA_EYE, target)
    subsystem.set_level_viewport_camera_info(CAMERA_EYE, rotation)
    location, current = subsystem.get_level_viewport_camera_info()
    log("camera at %.0f, %.0f, %.0f yaw %.1f pitch %.1f (looking at the character's head)"
        % (location.x, location.y, location.z, current.yaw, current.pitch))


def main(argv):
    global MAP
    if "--map" in argv:
        MAP = argv[argv.index("--map") + 1]
        log("building map %s" % MAP)
    levels = ensure_level()
    if "--check" in argv:
        actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
        log("%s holds %d actor(s)" % (LEVEL, len(actors)))
        return

    empty_level()
    build_terrain()
    build_arch()
    build_daylight()
    build_character()
    levels.save_current_level()
    log("saved %s" % LEVEL)
    set_camera()


try:
    main(sys.argv[1:])
except Exception as error:  # noqa: BLE001
    import traceback
    log("FATAL: %r" % error)
    log(traceback.format_exc())
