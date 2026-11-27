"""Build the recovered 墨香 map inside the engine.

The geometry was exported from the client in world centimetres with the axes already swapped into the engine's
convention, so importing it is a matter of loading the OBJ files as static meshes and placing them at the origin. No
scaling is applied: the client's map is a fifty-one thousand centimetre square and the meshes were exported at the
positions they occupy in it.

Two meshes are imported - the height field as the land, and the merged static meshes as the architecture - and then the
map's own light list is replayed as point lights, subsampled because a thousand of them in one place is more than the
renderer needs to convey the layout.

Everything here runs inside the editor through the Python plugin, called from build_level.py.
"""

import importlib
import json
import os
import sys

import unreal

# Object-layer placement lives in its own module so edits take effect without a restart.
if "place_objects" in sys.modules:
    importlib.reload(sys.modules["place_objects"])
import place_objects

ROOT = "C:/Users/tk/Desktop/lingxujie"
STUDY = "C:/Users/tk/Desktop/moxiang-study"
# The map OBJs are engine import sources, so they live with the engine assets rather than in the
# research workspace. Tools/build_map_obj.py writes them here.
IMPORT_DIR = os.path.join(ROOT, "Assets", "Moxiang", "ue_import")
ASSET_DIR = "/Game/Moxiang"

log = unreal.log

# Import cache. Most rebuilds change nothing in the source files, yet the old code deleted and
# re-imported 96 OBJs, 95 textures and 95 material instances on every run - 125 of the 128 seconds
# a rebuild took. A signature (source size + mtime + this version string) per asset makes the
# common case a load instead of an import. Bump CACHE_VERSION whenever the import or material
# setup below changes, otherwise the engine keeps the old result.
CACHE_VERSION = "2"
_CACHE = None
_CACHE_DIRTY = False


def _cache_path():
    return os.path.join(unreal.Paths.project_saved_dir(), "import_cache.json")


def _cache():
    global _CACHE
    if _CACHE is None:
        try:
            with open(_cache_path(), encoding="utf-8") as handle:
                _CACHE = json.load(handle)
        except Exception:  # noqa: BLE001 - a missing or broken cache just means a full rebuild
            _CACHE = {}
    return _CACHE


def _source_signature(path):
    try:
        stat = os.stat(path)
    except OSError:
        return None
    return "%s|%d|%d|%s" % (CACHE_VERSION, stat.st_size, int(stat.st_mtime), os.path.basename(path))


def _is_cached(asset_path, signature):
    if signature is None:
        return False
    if not unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        return False
    return _cache().get(asset_path) == signature


def _remember(asset_path, signature):
    global _CACHE_DIRTY
    if signature is None:
        return
    _cache()[asset_path] = signature
    _CACHE_DIRTY = True


def flush_cache():
    """Persist the signatures once, at the end of a build that imported something."""
    if _CACHE_DIRTY and _CACHE is not None:
        try:
            with open(_cache_path(), "w", encoding="utf-8") as handle:
                json.dump(_CACHE, handle)
        except Exception as error:  # noqa: BLE001
            log("[LingXuJie] import cache not saved: %s" % error)


def import_obj(path, name):
    """Import an OBJ as a static mesh and return the asset, or None.

    An existing asset is deleted first. Asking the importer to replace it is not enough: it sees the
    asset already present and skips the work, so a changed OBJ silently keeps the old geometry and
    the triangle count never moves.
    """
    if not os.path.exists(path):
        log("[LingXuJie] missing %s" % path)
        return None

    asset_path = "%s/%s" % (ASSET_DIR, name)
    signature = _source_signature(path)
    if _is_cached(asset_path, signature):
        return unreal.EditorAssetLibrary.load_asset(asset_path)

    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        unreal.EditorAssetLibrary.delete_asset(asset_path)
        log("[LingXuJie] removed the previous %s" % name)

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", path)
    task.set_editor_property("destination_path", ASSET_DIR)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as exc:  # noqa: BLE001
        log("[LingXuJie] import failed for %s: %s" % (name, exc))
        return None

    if not unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        log("[LingXuJie] import produced nothing for %s" % name)
        return None
    _remember(asset_path, signature)
    return unreal.EditorAssetLibrary.load_asset(asset_path)


def make_surface_material(name, colour, roughness=0.85):
    """A plain surface material, created if it is not already there."""
    path = "%s/%s" % (ASSET_DIR, name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.EditorAssetLibrary.load_asset(path)

    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(name, ASSET_DIR, unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        return None
    base = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, -400, 0)
    base.set_editor_property("constant", colour)
    unreal.MaterialEditingLibrary.connect_material_property(
        base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = unreal.MaterialEditingLibrary.create_material_expression(
        material, unreal.MaterialExpressionConstant, -400, 200)
    rough.set_editor_property("r", roughness)
    unreal.MaterialEditingLibrary.connect_material_property(
        rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    unreal.MaterialEditingLibrary.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material


def place(mesh, material, label, quiet=False):
    """Spawn one static mesh actor at the world origin, with collision.

    The imported OBJ carries no collision setup of its own, so without this the character falls
    straight through the land and the camera ends up under it looking at the sky.
    """
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = subsystem.spawn_actor_from_class(
        unreal.StaticMeshActor, unreal.Vector(0.0, 0.0, 0.0))
    if actor is None:
        log("[LingXuJie] could not spawn %s" % label)
        return None
    actor.set_actor_label(label)
    component = actor.static_mesh_component
    component.set_static_mesh(mesh)
    if material is not None:
        component.set_material(0, material)
    # Make the surface solid to the character. The mesh arrives Nanite-enabled, and a Nanite mesh
    # serves no complex collision, so the character falls straight through it. Turning the setting
    # off on the asset is not enough - the mesh has to be rebuilt for the change to take, which is
    # what the editor subsystem call does.
    try:
        subsystem_mesh = unreal.get_editor_subsystem(
            unreal.StaticMeshEditorSubsystem)
        if subsystem_mesh is not None:
            settings = subsystem_mesh.get_nanite_settings(mesh)
            # Only rebuild the mesh when the setting actually changes. set_nanite_settings
            # rebuilds the mesh, and doing that for 96 unchanged meshes every rebuild was
            # paying the same cost twice.
            if settings.get_editor_property("enabled"):
                settings.set_editor_property("enabled", False)
                subsystem_mesh.set_nanite_settings(mesh, settings)
                if not quiet:
                    log("[LingXuJie] nanite disabled on %s" % label)
            # enable_section_collision used to be called here with a bool for the section index;
            # the binding rejects it every run (TypeError), so it never did anything. Collision
            # comes from the body setup below.
    except Exception as exc:  # noqa: BLE001
        log("[LingXuJie] nanite disable failed for %s: %s" % (label, exc))
    try:
        body = mesh.get_editor_property("body_setup")
        if body is not None:
            body.set_editor_property(
                "collision_trace_flag",
                unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
            if not quiet:
                log("[LingXuJie] complex-as-simple set on %s" % label)
    except Exception as exc:  # noqa: BLE001
        log("[LingXuJie] body setup failed for %s: %s" % (label, exc))
    try:
        component.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
        component.set_collision_profile_name("BlockAll")
    except Exception as exc:  # noqa: BLE001
        log("[LingXuJie] collision setup failed for %s: %s" % (label, exc))
    # A single mesh this large would otherwise be culled as one unit.
    try:
        component.set_editor_property("cast_shadow", True)
    except Exception:  # noqa: BLE001
        pass
    return actor


def light_specs():
    """Read map 17's own light list: colour, position, radius, intensity.

    The table comes from the client's map file (GX_LIGHT). The old version read
    `extra_lights.csv` and filtered a map id of `22.` - a different map - so it never matched a
    single light for Lanzhou.

    The stored Y is not an absolute height: the lights sit at 500-3000 while the terrain under
    them is ~3484, so reading it as world Z buries every light underground. The object table
    confirms the convention used elsewhere (object Y == terrain height), so here the stored value
    is treated as height above the ground and added to the heightfield sample.
    """
    path = os.path.join(STUDY, "tables", "world_lights.csv")
    if not os.path.exists(path):
        return []
    import csv

    specs = []
    with open(path, encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            if row.get("map") != "17.map":
                continue
            try:
                colour = int(row["field1"], 16)
                position = [float(value) for value in row["field2"].split()]
                radius = float(row["field3"])
                intensity = float(row["field4"]) if row.get("field4") else 1000.0
            except (KeyError, ValueError):
                continue
            if len(position) != 3:
                continue
            specs.append((position[0], position[1], position[2], colour, radius, intensity))
    return specs


_HEIGHTFIELD = None
# Street-lamp height above the sampled ground, plus the intensity and radius that read as lamp
# pools rather than washing the street out. The table's own intensity (1000) and radius (3000 cm)
# are from the client's renderer and do not translate: at those values 17 overlapping lights
# turned the whole street near-white. Tuned by eye against a fixed camera.
LIGHT_HEIGHT = 420.0
LIGHT_INTENSITY = 60.0
LIGHT_RADIUS = 900.0


def terrain_height(x, z):
    """Height of the map's own heightfield at a world position, in centimetres.

    The grid is 513x513 samples over the 51200 cm square: row = z / 100, column = x / 100. Checked
    against the object table, where a placed tree's Y matches this sample to within a centimetre.
    """
    global _HEIGHTFIELD
    if _HEIGHTFIELD is None:
        path = os.path.join(STUDY, "terrain", "17.hfl.csv")
        try:
            with open(path, encoding="utf-8") as handle:
                _HEIGHTFIELD = [[float(v) for v in line.split(",")]
                                for line in handle.read().splitlines() if line.strip()]
        except Exception as error:  # noqa: BLE001
            log("[LingXuJie] heightfield unreadable: %s" % error)
            _HEIGHTFIELD = []
    if not _HEIGHTFIELD:
        return 0.0
    row = int(round(z / 100.0))
    column = int(round(x / 100.0))
    row = max(0, min(row, len(_HEIGHTFIELD) - 1))
    column = max(0, min(column, len(_HEIGHTFIELD[row]) - 1))
    return _HEIGHTFIELD[row][column]


def build_lights(compensation=1.0):
    """Replay map 17's own lights as point lights."""
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    specs = light_specs()
    spawned = 0
    for x, above, z, colour, radius, intensity in specs:
        # Importer negates Y when reading the OBJ, so the world Y is -z (see the map notes).
        # The stored Y does not behave like a world height (it puts lamps 10-15 m in the air), so
        # the lamp height comes from the ground sample; the table's intensity and radius are
        # replaced by LIGHT_INTENSITY / LIGHT_RADIUS, which read as lamp pools.
        ground = terrain_height(x, z)
        actor = subsystem.spawn_actor_from_class(
            unreal.PointLight,
            unreal.Vector(x, -z, (ground + LIGHT_HEIGHT) * compensation))
        if actor is None:
            continue
        actor.set_actor_label("MX_LIGHT_%04d" % spawned)
        light = actor.point_light_component
        red = ((colour >> 16) & 0xFF) / 255.0
        green = ((colour >> 8) & 0xFF) / 255.0
        blue = (colour & 0xFF) / 255.0
        light.set_editor_property("light_color",
                                  unreal.Color(r=int(red * 255),
                                               g=int(green * 255),
                                               b=int(blue * 255), a=255))
        light.set_editor_property("intensity", LIGHT_INTENSITY)
        light.set_editor_property("attenuation_radius", LIGHT_RADIUS)
        light.set_editor_property("cast_shadows", False)
        spawned += 1
    log("[LingXuJie] lights: %d of the map's own list" % spawned)
    return spawned


# Map 17's atmosphere from tables/map_environment.csv: fog colour 108 242 249 and fog end 33000 cm.
# The client uses linear fog and UE only offers exponential height fog, so the density is the one
# that reaches ~95% opacity at the map's own end distance. fog_start in the table is corrupt, so it
# is not used.
MAP_FOG_COLOR = (108.0 / 255.0, 242.0 / 255.0, 249.0 / 255.0)
MAP_FOG_END = 33000.0
MAP_FOG_DENSITY = 3.0 / MAP_FOG_END


def apply_map_fog():
    """Give the level the map's own fog colour and depth."""
    for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        if actor.get_class().get_name() != "ExponentialHeightFog":
            continue
        component = actor.get_component_by_class(unreal.ExponentialHeightFogComponent)
        if component is None:
            continue
        component.set_editor_property("fog_density", MAP_FOG_DENSITY)
        component.set_editor_property("fog_inscattering_luminance",
                                      unreal.LinearColor(*MAP_FOG_COLOR, 1.0))
        component.set_editor_property("enable_volumetric_fog", False)
        log("[LingXuJie] fog: %.2f %.2f %.2f colour, density %.5f (map end %.0f cm)"
            % (MAP_FOG_COLOR[0], MAP_FOG_COLOR[1], MAP_FOG_COLOR[2],
               MAP_FOG_DENSITY, MAP_FOG_END))
        return 1
    log("[LingXuJie] fog: no ExponentialHeightFog in the level")
    return 0


def spawn_player_start():
    """Put the player on the ground at the middle of the map.

    The height there is read from the same grid the terrain mesh was built from, so the camera
    starts just above the surface rather than inside it or under it.
    """
    x, y = 25600.0, -25600.0
    height = 4748.0
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = subsystem.spawn_actor_from_class(
        unreal.PlayerStart, unreal.Vector(x, y, height + 180.0))
    if actor is not None:
        actor.set_actor_label("MX_PLAYERSTART")
        log("[LingXuJie] player start at %.0f, %.0f, %.0f"
            % (x, y, height + 180.0))
    return actor


TILE_SOURCE = os.path.join(ROOT, "Assets", "Moxiang")
# The city's textures, converted from the client's DDS by Tools/build_map_obj.py.
BUILDING_DIR = os.path.join(TILE_SOURCE, "textures")


def import_texture(name, path):
    """Import one of the client's textures as a texture asset.

    The client ships most of them as DDS with a header the engine's translator refuses, so they are
    converted to PNG by Tools/build_map_obj.py on the way in; the map's own tiles are a few hundred
    pixels square, which is all the detail the original art has.
    """
    if not os.path.exists(path):
        log("[LingXuJie] missing texture %s" % path)
        return None
    asset_path = "%s/%s" % (ASSET_DIR, name)
    signature = _source_signature(path)
    if _is_cached(asset_path, signature):
        return unreal.EditorAssetLibrary.load_asset(asset_path)

    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        unreal.EditorAssetLibrary.delete_asset(asset_path)

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", path)
    task.set_editor_property("destination_path", ASSET_DIR)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as exc:  # noqa: BLE001
        log("[LingXuJie] texture import failed for %s: %s" % (name, exc))
        return None
    if not unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        log("[LingXuJie] texture import produced nothing for %s" % name)
        return None
    _remember(asset_path, signature)
    return unreal.EditorAssetLibrary.load_asset(asset_path)


def make_building_master(name, masked=False):
    """The single shader family the city needs: a base colour texture and nothing else.

    Every building texture the client uses is a diffuse map, so one material with a texture
    parameter covers all of them and each of the ninety-six textures becomes a material instance
    instead of its own separately compiled shader.

    Many of the pieces are single-sided walls and roof undersides, so the master is two-sided; the
    masked variant is for the handful of textures that carry cut-out alpha (tree cards, flags).

    Cached like the instances: deleting and recreating the master on every rebuild silently
    invalidated all 95 material instances that pointed at it, and the whole city turned grey
    (seen 2026-11-27 - the cache itself was fine, the dependency was the problem).
    """
    path = "%s/%s" % (ASSET_DIR, name)
    signature = "master|%s|%s|%s" % (CACHE_VERSION, name, masked)
    if _is_cached(path, signature):
        return unreal.EditorAssetLibrary.load_asset(path)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)

    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(name, ASSET_DIR, unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        log("[LingXuJie] could not create %s" % name)
        return None

    library = unreal.MaterialEditingLibrary
    sample = library.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, -520, 0)
    sample.set_editor_property("parameter_name", "BaseTex")
    library.connect_material_property(
        sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    roughness = library.create_material_expression(
        material, unreal.MaterialExpressionConstant, -520, 240)
    roughness.set_editor_property("r", 0.8)
    library.connect_material_property(
        roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)

    material.set_editor_property("two_sided", True)
    if masked:
        library.connect_material_property(
            sample, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
        material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)

    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    _remember(path, signature)
    log("[LingXuJie] building master %s (masked=%s)" % (name, masked))
    return material


def make_texture_instance(name, master, texture):
    """A material instance that points the master at one texture.

    Rebuilt only when the inputs change: the old code deleted and recreated all 95 instances on
    every rebuild, which is a large part of why a no-op rebuild took two minutes.
    """
    path = "%s/%s" % (ASSET_DIR, name)
    if master is None:
        return None
    signature = "mat|%s|%s|%s|%s" % (
        CACHE_VERSION, name, master.get_path_name(),
        texture.get_path_name() if texture is not None else "")
    if _is_cached(path, signature):
        return unreal.EditorAssetLibrary.load_asset(path)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)

    tools = unreal.AssetToolsHelpers.get_asset_tools()
    instance = tools.create_asset(name, ASSET_DIR, unreal.MaterialInstanceConstant,
                                  unreal.MaterialInstanceConstantFactoryNew())
    if instance is None:
        log("[LingXuJie] could not create instance %s" % name)
        return None
    library = unreal.MaterialEditingLibrary
    library.set_material_instance_parent(instance, master)
    library.set_material_instance_texture_parameter_value(
        instance, "BaseTex", texture)
    unreal.EditorAssetLibrary.save_loaded_asset(instance)
    _remember(path, signature)
    return instance


def load_city_manifest(path):
    """The list of texture groups Tools/build_map_obj.py wrote for the city."""
    if not os.path.exists(path):
        log("[LingXuJie] MX: no build manifest at %s" % path)
        return []
    import json
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle).get("groups", [])
    except Exception as exc:  # noqa: BLE001
        log("[LingXuJie] MX: manifest unreadable: %s" % exc)
        return []


def make_ground_material(texture, texture2=None, tiles=140.0, tiles2=113.0):
    """A ground material that repeats the client's grass tiles across the whole map.

    The mesh carries a 0..1 texture coordinate across the full fifty-one thousand centimetres, so
    the repeat count sets the physical size of one tile. Ninety-six repeats was five metres a
    tile, and the client's tile is only 64x64 - at that size the ground read as blur. Two tiles
    at different, non-multiple repeats (300 and 223) are blended with a low-frequency noise so the
    grid does not line up with itself; a tint brings the dark source art up to the brightness the
    original screenshots show.
    """
    name = "M_Moxiang_Ground"
    path = "%s/%s" % (ASSET_DIR, name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)

    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(name, ASSET_DIR, unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        return None

    library = unreal.MaterialEditingLibrary

    def sample_for(tex, tiling, y):
        coords = library.create_material_expression(
            material, unreal.MaterialExpressionTextureCoordinate, -900, y)
        coords.set_editor_property("u_tiling", tiling)
        coords.set_editor_property("v_tiling", tiling)
        sample = library.create_material_expression(
            material, unreal.MaterialExpressionTextureSample, -650, y)
        sample.set_editor_property("texture", tex)
        library.connect_material_expressions(coords, "", sample, "UVs")
        return sample

    first = sample_for(texture, tiles, 0)
    second = sample_for(texture2, tiles2, 200) if texture2 is not None else None

    if second is not None:
        # Noise mask over world space, so the blend is not a visible mirror of the UV grid.
        alpha = None
        try:
            world = library.create_material_expression(
                material, unreal.MaterialExpressionWorldPosition, -900, 420)
            noise = library.create_material_expression(
                material, unreal.MaterialExpressionNoise, -650, 420)
            noise.set_editor_property("scale", 0.006)
            noise.set_editor_property("quality", 1)
            library.connect_material_expressions(world, "", noise, "Position")
            alpha = noise
        except Exception as error:  # noqa: BLE001 - fall back to an even mix
            log("[LingXuJie] ground noise mask unavailable: %s" % error)
        blend = library.create_material_expression(
            material, unreal.MaterialExpressionLinearInterpolate, -380, 60)
        library.connect_material_expressions(first, "RGB", blend, "A")
        library.connect_material_expressions(second, "RGB", blend, "B")
        if alpha is not None:
            library.connect_material_expressions(alpha, "", blend, "Alpha")
        else:
            half = library.create_material_expression(
                material, unreal.MaterialExpressionConstant, -650, 620)
            half.set_editor_property("r", 0.5)
            library.connect_material_expressions(half, "", blend, "Alpha")
        colour = blend
    else:
        colour = first

    # The source tiles are dark; the client's screenshots are a much brighter green.
    tint = library.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, -380, 320)
    tint.set_editor_property("constant", unreal.LinearColor(1.02, 1.06, 0.98, 1.0))
    multiply = library.create_material_expression(
        material, unreal.MaterialExpressionMultiply, -160, 120)
    # Arithmetic nodes (blend, multiply) output on the default pin, not "RGB" - that pin only
    # exists on texture samples, and using it here silently left the base colour black.
    library.connect_material_expressions(colour, "", multiply, "A")
    library.connect_material_expressions(tint, "", multiply, "B")
    library.connect_material_property(
        multiply, "", unreal.MaterialProperty.MP_BASE_COLOR)

    roughness = library.create_material_expression(
        material, unreal.MaterialExpressionConstant, -160, 400)
    roughness.set_editor_property("r", 0.95)
    library.connect_material_property(
        roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)

    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("[LingXuJie] ground material: %.0f + %.0f repeats (two tiles)"
        % (tiles, tiles2 if second is not None else 0))
    return material


def make_baked_ground_material(name, texture, detail=None):
    """Terrain material that puts the baked map ground across the whole square.

    The texture already contains the map's own tile layout at 256x256 cells, so the macro layer is
    not tiled: the mesh's 0..1 UV maps the whole bake onto the ground. At 8192 that is 6.25 cm per
    pixel, which still reads soft up close, so a grass tile is multiplied over it. The repeat is
    256 across the 512 m square, i.e. exactly one 200 cm cell per repeat: the client samples its
    64x64 tile once per cell, and matching that grid is what makes the detail read at the same
    frequency instead of as a wash.
    """
    path = "%s/%s" % (ASSET_DIR, name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)

    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(name, ASSET_DIR, unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        return None

    library = unreal.MaterialEditingLibrary
    macro = library.create_material_expression(
        material, unreal.MaterialExpressionTextureSample, -600, 0)
    macro.set_editor_property("texture", texture)

    colour = macro
    if detail is not None:
        coords = library.create_material_expression(
            material, unreal.MaterialExpressionTextureCoordinate, -900, 260)
        coords.set_editor_property("u_tiling", 256.0)
        coords.set_editor_property("v_tiling", 256.0)
        fine = library.create_material_expression(
            material, unreal.MaterialExpressionTextureSample, -650, 260)
        fine.set_editor_property("texture", detail)
        library.connect_material_expressions(coords, "", fine, "UVs")

        # The detail tile is green; multiplying its RGB in tints the whole ground towards
        # saturated green (measured 102,167,44 against the client's 134,132,75). Keep only its
        # brightness, so the macro bake keeps its own hue. (The Desaturation node's input pin
        # cannot be addressed from Python - "Missing Desaturation input" - so use a luminance dot
        # product instead, whose A/B pins do connect.)
        luma = library.create_material_expression(
            material, unreal.MaterialExpressionConstant3Vector, -760, 400)
        luma.set_editor_property(
            "constant", unreal.LinearColor(0.299, 0.587, 0.114, 1.0))
        grey = library.create_material_expression(
            material, unreal.MaterialExpressionDotProduct, -540, 340)
        library.connect_material_expressions(fine, "RGB", grey, "A")
        library.connect_material_expressions(luma, "", grey, "B")

        scale = library.create_material_expression(
            material, unreal.MaterialExpressionConstant, -430, 360)
        scale.set_editor_property("r", 1.2)
        scaled = library.create_material_expression(
            material, unreal.MaterialExpressionMultiply, -260, 320)
        library.connect_material_expressions(grey, "", scaled, "A")
        library.connect_material_expressions(scale, "", scaled, "B")

        bias = library.create_material_expression(
            material, unreal.MaterialExpressionConstant, -430, 480)
        bias.set_editor_property("r", 0.4)
        factor = library.create_material_expression(
            material, unreal.MaterialExpressionAdd, -110, 380)
        library.connect_material_expressions(scaled, "", factor, "A")
        library.connect_material_expressions(bias, "", factor, "B")

        colour = library.create_material_expression(
            material, unreal.MaterialExpressionMultiply, 60, 120)
        library.connect_material_expressions(macro, "RGB", colour, "A")
        library.connect_material_expressions(factor, "", colour, "B")

    # Colour grade. The client's grass reads olive (measured 134,132,75) while the same bake in
    # this renderer reads saturated green (105,163,46). Tint only the green-dominant pixels so the
    # tan roads stay untouched: mask = saturate((G - R) * 6), then lerp white -> tint by mask.
    # G - R in one dot product; the ComponentMask input pin cannot be addressed from Python
    # (it compiles with a black input instead of failing), which silently disabled the grade.
    balance = library.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, 120, 300)
    balance.set_editor_property("constant", unreal.LinearColor(-1.0, 1.0, 0.0, 1.0))
    diff = library.create_material_expression(
        material, unreal.MaterialExpressionDotProduct, 260, 300)
    # Math nodes have a single unnamed output; "RGB" is only valid on the texture sample.
    links = []

    def link(source, output, target, pin, label):
        result = library.connect_material_expressions(source, output, target, pin)
        links.append("%s=%s" % (label, result))
        return result

    link(colour, "", diff, "A", "dot_colour")
    link(balance, "", diff, "B", "dot_balance")
    gain = library.create_material_expression(
        material, unreal.MaterialExpressionConstant, 260, 380)
    # The bake's grass is dark in linear space (about 0.09, 0.16), so G-R is only ~0.07; gain 6
    # left the mask around 0.4 and the grade barely showed. 20 saturates grass without touching
    # the tan roads, where G < R and the difference stays negative.
    gain.set_editor_property("r", 20.0)
    boosted = library.create_material_expression(
        material, unreal.MaterialExpressionMultiply, 380, 320)
    link(diff, "", boosted, "A", "boost_a")
    link(gain, "", boosted, "B", "boost_b")
    zero = library.create_material_expression(
        material, unreal.MaterialExpressionConstant, 380, 420)
    zero.set_editor_property("r", 0.0)
    one = library.create_material_expression(
        material, unreal.MaterialExpressionConstant, 380, 480)
    one.set_editor_property("r", 1.0)
    # Clamp's "Input" pin cannot be addressed from Python either ("Missing Clamp input"), so
    # saturate = min(max(x, 0), 1) with the binary Max/Min nodes.
    positive = library.create_material_expression(
        material, unreal.MaterialExpressionMax, 440, 300)
    link(boosted, "", positive, "A", "max_a")
    link(zero, "", positive, "B", "max_b")
    mask = library.create_material_expression(
        material, unreal.MaterialExpressionMin, 540, 300)
    link(positive, "", mask, "A", "min_a")
    link(one, "", mask, "B", "min_b")

    tint = library.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, 500, 420)
    # Applied in linear space, so the numbers are the linear-space answer to the sRGB target
    # (client grass 134,132,75): measured 105,163,46 -> tinted 133,130,77.
    tint.set_editor_property("constant", unreal.LinearColor(1.45, 0.67, 2.40, 1.0))
    white = library.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, 500, 520)
    white.set_editor_property("constant", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
    grade = library.create_material_expression(
        material, unreal.MaterialExpressionLinearInterpolate, 640, 420)
    link(white, "", grade, "A", "lerp_a")
    link(tint, "", grade, "B", "lerp_b")
    link(mask, "", grade, "Alpha", "lerp_alpha")
    graded = library.create_material_expression(
        material, unreal.MaterialExpressionMultiply, 780, 160)
    link(colour, "", graded, "A", "grade_a")
    link(grade, "", graded, "B", "grade_b")

    library.connect_material_property(graded, "", unreal.MaterialProperty.MP_BASE_COLOR)
    log("[LingXuJie] ground grade links: %s" % ", ".join(links))

    roughness = library.create_material_expression(
        material, unreal.MaterialExpressionConstant, -400, 600)
    roughness.set_editor_property("r", 0.95)
    library.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)

    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("[LingXuJie] ground material: baked map ground (%s), detail=%s"
        % (texture.get_name(), detail is not None))
    return material


def build():
    """Rebuild the Lanzhou map: the real terrain and the city's own architecture.

    Map 17 is Lanzhou, confirmed from the client's MapKindInfo table, which lists every map by
    number and name. It carries fifteen hundred mesh objects - the whole city, not a sample - and
    the client kept one texture per face group, so the city arrives as one mesh per texture. The
    height field becomes the land, each texture group becomes a mesh with its own material, and
    both are already in world centimetres.
    """
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    cleared = 0
    for actor in list(subsystem.get_all_level_actors()):
        label = actor.get_actor_label()
        if isinstance(actor, unreal.PlayerStart) or label.startswith("MX_"):
            subsystem.destroy_actor(actor)
            cleared += 1
    log("[LingXuJie] MX: cleared %d old spawn and map actors" % cleared)

    terrain = import_obj(os.path.join(IMPORT_DIR, "17_terrain.obj"),
                         "SM_Lanzhou_Terrain")
    if terrain is None:
        log("[LingXuJie] MX: terrain import failed")
        return 0
    log("[LingXuJie] MX: terrain imported")

    # The ground is baked from the map's own tile table: the .hfl carries a 256x256 grid of tile
    # indices (see Tools/bake_ground.py), turned into one 4096 texture. That makes the grass/dirt
    # layout the original one instead of a single tile repeated over the whole square.
    baked = import_texture("ground_17",
                           os.path.join(ROOT, "Assets", "Moxiang", "tiles17", "ground_17.png"))
    detail = import_texture("tile_17_nanju_01",
                            os.path.join(ROOT, "Assets", "Moxiang", "tiles17", "tile_17_nanju_01.png"))
    ground = (make_baked_ground_material("M_Moxiang_Ground", baked, detail)
              if baked is not None else None)
    if ground is None:
        ground = make_surface_material("M_Moxiang_Ground",
                                       unreal.LinearColor(0.20, 0.19, 0.14, 1.0),
                                       0.92)
    stone = make_surface_material("M_Lanzhou_Stone",
                                  unreal.LinearColor(0.42, 0.39, 0.34, 1.0), 0.85)

    if place(terrain, ground, "MX_TERRAIN") is None:
        log("[LingXuJie] MX: could not place the terrain")
        return 0
    placed = 1

    # The city: one mesh per texture at its own world position, each wearing a material instance
    # over the texture the client used for that group. Tools/build_map_obj.py writes both the OBJs
    # and the manifest this loop reads.
    groups = load_city_manifest(os.path.join(IMPORT_DIR, "17_arch.json"))
    textured = 0
    untextured = 0
    failed = 0
    triangles = 0
    if groups:
        masters = {
            "opaque": make_building_master("M_Moxiang_Building", False),
            "masked": make_building_master("M_Moxiang_Building_Masked", True),
        }
        for entry in groups:
            mesh = import_obj(os.path.join(IMPORT_DIR, entry["obj"]),
                              entry["mesh"])
            if mesh is None:
                failed += 1
                continue
            material = None
            if entry.get("png"):
                texture = import_texture(
                    entry["slug"], os.path.join(BUILDING_DIR, entry["png"]))
                if texture is not None:
                    key = "masked" if entry.get("masked") else "opaque"
                    material = make_texture_instance(
                        entry["material"], masters[key], texture)
            if material is None:
                material = stone
                untextured += 1
            else:
                textured += 1
            if place(mesh, material, entry["label"], quiet=True) is not None:
                placed += 1
                triangles += entry.get("triangles", 0)
    else:
        # Older builds carried the whole city as one untextured mesh; keep that path so the map
        # still opens if the manifest is missing.
        arch = import_obj(os.path.join(IMPORT_DIR, "17_arch.obj"),
                          "SM_Lanzhou_Arch")
        if arch is not None and place(arch, stone, "MX_LANZHOU") is not None:
            placed += 1
    log("[LingXuJie] MX: city %d texture groups (%d textured, %d plain, %d failed), "
        "%d triangles" % (placed - 1, textured, untextured, failed, triangles))

    # The map's own object layer: bamboo, grass, bushes, trees.
    place_objects.place_all()

    # The map's own lights, replayed as point lights. They are part of the map data, not a
    # lighting choice we are making: 17 for Lanzhou.
    build_lights()
    apply_map_fog()

    # The plaza cell (8950, -6200) is the most open cell the city geometry offers; its ground is
    # 3675 cm. Two placement rules came out of testing this: the old start at (4000, -8800) was
    # flat in the heightfield but inside a building (PIE opened black), and a start at the ground
    # height is half-buried, which makes FindPlayerStart rate it negative ("NO PLAYERSTART with
    # positive rating") and the pawn spawns at the world origin instead. The start is the capsule
    # centre, so it has to sit above the floor.
    start = subsystem.spawn_actor_from_class(
        unreal.PlayerStart, unreal.Vector(8950.0, -6200.0, 3875.0))
    if start is not None:
        start.set_actor_label("MX_PLAYERSTART")
        log("[LingXuJie] MX: player start at 8950, -6200, 3875 (200 cm above the plaza floor)")

    # A stand-in at the plaza so scale can be judged in the editor without starting the game.
    # Moved off the start cell so the pawn does not spawn inside it.
    character = spawn_stand_in(subsystem, unreal.Vector(8700.0, -6200.0, 3675.0))
    log("[LingXuJie] MX: stand-in character = %s" % (character is not None))

    log("[LingXuJie] MX: Lanzhou placed, %d surfaces" % placed)
    flush_cache()
    return placed


def spawn_stand_in(subsystem, location):
    """Put the game's own character in the level so a doorway has a person beside it.

    Tries the C++ class first and falls back to the blueprint, because whether the class is
    exposed to Python depends on whether the module was loaded when the editor started.
    """
    for name in ("LXJCharacter", "LXJCharacter_C"):
        cls = getattr(unreal, name, None)
        if cls is None:
            continue
        actor = subsystem.spawn_actor_from_class(
            cls, location, unreal.Rotator(0.0, 0.0, 180.0))
        if actor is not None:
            actor.set_actor_label("MX_CHARACTER")
            log("[LingXuJie] MX: character from %s at %.0f, %.0f, %.0f"
                % (name, location.x, location.y, location.z))
            return actor
    log("[LingXuJie] MX: character class not found in unreal module")
    return None
