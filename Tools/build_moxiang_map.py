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

# Teardown mode (2026-11-27): build only the recovered terrain and keep the sky, clearing the
# city, props, map lights and the old aura lights. Set to False to rebuild the full city; the
# ground material and data path are unchanged either way.
GROUND_ONLY = True

# Debug: force every cell's tile direction (None = use the client's 2-bit direction). Set to 0
# to test how much of the visible cell grid comes from the per-cell rotation.
FORCE_TILE_DIR = None

# Debug: extra mip levels applied to the ground atlas (0 = native detail).
MIP_BIAS = 1.0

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


def _configure_texture(asset, linear=False, nearest=False, uncompressed=False, no_mips=False,
                       mips=False):
    """Apply import settings the ground index/atlas/shade textures depend on."""
    if asset is None:
        return None
    changed = False
    try:
        if linear and asset.get_editor_property("srgb"):
            asset.set_editor_property("srgb", False)
            changed = True
        if nearest and asset.get_editor_property("filter") != unreal.TextureFilter.TF_NEAREST:
            asset.set_editor_property("filter", unreal.TextureFilter.TF_NEAREST)
            changed = True
        if uncompressed:
            wanted = unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP
            if asset.get_editor_property("compression_settings") != wanted:
                asset.set_editor_property("compression_settings", wanted)
                changed = True
        if no_mips:
            wanted = unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS
            if asset.get_editor_property("mip_gen_settings") != wanted:
                asset.set_editor_property("mip_gen_settings", wanted)
                changed = True
        elif mips:
            wanted = unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE
            if asset.get_editor_property("mip_gen_settings") != wanted:
                asset.set_editor_property("mip_gen_settings", wanted)
                changed = True
    except Exception as error:  # noqa: BLE001 - options are an optimisation
        log("[LingXuJie] texture options for %s failed: %s" % (asset.get_name(), error))
    if changed:
        unreal.EditorAssetLibrary.save_loaded_asset(asset)
    return asset


def import_texture(name, path, **options):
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
        return _configure_texture(unreal.EditorAssetLibrary.load_asset(asset_path), **options)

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
    return _configure_texture(unreal.EditorAssetLibrary.load_asset(asset_path), **options)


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


def _grade_green(library, material, colour, mask=None):
    """Tint grass and dirt separately to the client's measured colours.

    The client's grass reads (134,132,75) while the same data in this renderer reads saturated
    green (105,163,46); the grass tint (1.45, 0.67, 2.40) in linear space lands at 129,135,58.
    The dirt end of the lerp is the measured (0.35, 0.48, 0.24); measured against the client's
    gate square the dirt read (217,190,162) against (161,154,97) before that calibration.

    The mask is normally supplied per cell by the caller (the index texture's B channel).
    Classifying each *pixel* by G - R let mixed grass/dirt tiles and light green tiles cross the
    threshold texel by texel; the channel tint then pushed red and blue past green, which is
    exactly where the pink patches came from. The fallback path derives the mask from the colour
    because the baked macro texture has no class channel.
    Keep this calibration tied to the current lighting: it was measured before the P1 light pass.
    """
    if mask is None:
        balance = library.create_material_expression(
            material, unreal.MaterialExpressionConstant3Vector, 120, 300)
        balance.set_editor_property("constant", unreal.LinearColor(-1.0, 1.0, 0.0, 1.0))
        diff = library.create_material_expression(
            material, unreal.MaterialExpressionDotProduct, 260, 300)
        # Math nodes have a single unnamed output; "RGB" is only valid on the texture sample.
        library.connect_material_expressions(colour, "", diff, "A")
        library.connect_material_expressions(balance, "", diff, "B")
        gain = library.create_material_expression(
            material, unreal.MaterialExpressionConstant, 260, 380)
        gain.set_editor_property("r", 20.0)
        boosted = library.create_material_expression(
            material, unreal.MaterialExpressionMultiply, 380, 320)
        library.connect_material_expressions(diff, "", boosted, "A")
        library.connect_material_expressions(gain, "", boosted, "B")
        zero = library.create_material_expression(
            material, unreal.MaterialExpressionConstant, 380, 420)
        zero.set_editor_property("r", 0.0)
        one = library.create_material_expression(
            material, unreal.MaterialExpressionConstant, 380, 480)
        one.set_editor_property("r", 1.0)
        # Clamp's "Input" pin cannot be addressed from Python ("Missing Clamp input"), so saturate
        # is min(max(x, 0), 1) with the binary Max/Min nodes.
        positive = library.create_material_expression(
            material, unreal.MaterialExpressionMax, 440, 300)
        library.connect_material_expressions(boosted, "", positive, "A")
        library.connect_material_expressions(zero, "", positive, "B")
        mask = library.create_material_expression(
            material, unreal.MaterialExpressionMin, 540, 300)
        library.connect_material_expressions(positive, "", mask, "A")
        library.connect_material_expressions(one, "", mask, "B")
    tint = library.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, 500, 420)
    tint.set_editor_property("constant", unreal.LinearColor(1.45, 0.67, 2.40, 1.0))
    dirt = library.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, 500, 520)
    dirt.set_editor_property("constant", unreal.LinearColor(0.35, 0.48, 0.24, 1.0))
    grade = library.create_material_expression(
        material, unreal.MaterialExpressionLinearInterpolate, 640, 420)
    library.connect_material_expressions(dirt, "", grade, "A")
    library.connect_material_expressions(tint, "", grade, "B")
    library.connect_material_expressions(mask, "", grade, "Alpha")
    graded = library.create_material_expression(
        material, unreal.MaterialExpressionMultiply, 780, 160)
    library.connect_material_expressions(colour, "", graded, "A")
    library.connect_material_expressions(grade, "", graded, "B")
    return graded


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

    graded = _grade_green(library, material, colour)
    library.connect_material_property(graded, "", unreal.MaterialProperty.MP_BASE_COLOR)

    roughness = library.create_material_expression(
        material, unreal.MaterialExpressionConstant, -400, 600)
    roughness.set_editor_property("r", 0.95)
    library.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)

    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("[LingXuJie] ground material: baked map ground (%s), detail=%s"
        % (texture.get_name(), detail is not None))
    return material


def make_atlas_ground_material(name, index_texture, atlas_texture, shade_texture):
    """Terrain material that samples the client's own 64x64 tile once per 200 cm cell.

    The bake ships a 256x256 slot map (R = atlas slot, G = tile direction 0-3), an 8x8 atlas of
    the used tiles at native 64x64, and the .vch vertex colours. With uv in 0..1 over the map:

        cellUV  = frac(uv * 256)
        rotated = rotate(cellUV, 90 degrees * G) about the cell centre
        atlasUV = ((slot % 8) + rotated.x, (slot / 8) + rotated.y) / 8

    The direction is the top two bits of the client's tile entry (GetTileDir); the retail .am2
    files carry no alpha maps, so the client does not blend cells and there is no neighbour mix
    here either. The index texture must be imported linear + nearest + uncompressed, or the slot
    and direction numbers get filtered into something else.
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
    links = []

    def node(cls, x, y):
        return library.create_material_expression(material, cls, x, y)

    def link(source, output, target, pin, label):
        result = library.connect_material_expressions(source, output, target, pin)
        links.append("%s=%s" % (label, result))
        return result

    def constant(value, x, y):
        item = node(unreal.MaterialExpressionConstant, x, y)
        item.set_editor_property("r", value)
        return item

    eight = constant(8.0, -1450, -260)

    uv = node(unreal.MaterialExpressionTextureCoordinate, -1700, 0)
    uv.set_editor_property("u_tiling", 1.0)
    uv.set_editor_property("v_tiling", 1.0)

    def index_slot(uv_source, x, y, label):
        sample = node(unreal.MaterialExpressionTextureSample, x, y)
        sample.set_editor_property("texture", index_texture)
        link(uv_source, "", sample, "UVs", label + "_uv")
        scaled = node(unreal.MaterialExpressionMultiply, x + 160, y - 60)
        link(sample, "R", scaled, "A", label + "_a")
        link(constant(255.0, x, y - 130), "", scaled, "B", label + "_b")
        added = node(unreal.MaterialExpressionAdd, x + 270, y - 60)
        link(scaled, "", added, "A", label + "_add_a")
        link(constant(0.5, x + 160, y - 200), "", added, "B", label + "_add_b")
        floored = node(unreal.MaterialExpressionFloor, x + 380, y - 60)
        link(added, "", floored, "", label + "_floor")
        return floored

    def atlas_sample(slot, cell_uv, x, y, label):
        column = node(unreal.MaterialExpressionFmod, x, y)
        link(slot, "", column, "A", label + "_col_a")
        link(eight, "", column, "B", label + "_col_b")
        divided = node(unreal.MaterialExpressionDivide, x, y + 80)
        link(slot, "", divided, "A", label + "_row_a")
        link(eight, "", divided, "B", label + "_row_b")
        row = node(unreal.MaterialExpressionFloor, x + 120, y + 80)
        link(divided, "", row, "", label + "_row_floor")
        colrow = node(unreal.MaterialExpressionAppendVector, x + 120, y + 180)
        link(column, "", colrow, "A", label + "_colrow_a")
        link(row, "", colrow, "B", label + "_colrow_b")
        added = node(unreal.MaterialExpressionAdd, x + 260, y + 160)
        link(cell_uv, "", added, "A", label + "_add_cell")
        link(colrow, "", added, "B", label + "_add_colrow")
        atlas_uv = node(unreal.MaterialExpressionDivide, x + 380, y + 160)
        link(added, "", atlas_uv, "A", label + "_uv_a")
        link(eight, "", atlas_uv, "B", label + "_uv_b")
        sample = node(unreal.MaterialExpressionTextureSample, x + 520, y)
        sample.set_editor_property("texture", atlas_texture)
        # Explicit derivatives from the smooth UV pick the mip; the per-cell atlas UV's own
        # derivatives jump at every cell edge and would draw a blurry seam along it.
        sample.set_editor_property("mip_value_mode",
                                   unreal.TextureMipValueMode.TMVM_DERIVATIVE)
        link(atlas_uv, "", sample, "UVs", label + "_atlas_uv")
        # GetInputName() calls the derivative pins "DDX(UVs)" / "DDY(UVs)".
        link(ddx, "", sample, "DDX(UVs)", label + "_ddx")
        link(ddy, "", sample, "DDY(UVs)", label + "_ddy")
        return sample

    # cell = frac(uv * 256), inset so bilinear filtering never reaches the neighbouring atlas
    # tile. The safe range is texel 0's centre to texel 63's left edge: 0.5/64 .. 63/64. Using
    # 63.5/64 as the old inset did weights texel 63 and texel 64 (the next tile) equally and drew
    # a dark seam along every 200 cm cell edge.
    cell_scaled = node(unreal.MaterialExpressionMultiply, -1400, 120)
    link(uv, "", cell_scaled, "A", "cell_a")
    link(constant(256.0, -1550, 80), "", cell_scaled, "B", "cell_b")
    cell = node(unreal.MaterialExpressionFrac, -1260, 120)
    link(cell_scaled, "", cell, "", "cell_frac")
    inset_scaled = node(unreal.MaterialExpressionMultiply, -1120, 160)
    link(cell, "", inset_scaled, "A", "inset_a")
    link(constant(0.9765625, -1260, 200), "", inset_scaled, "B", "inset_b")
    cell_inset = node(unreal.MaterialExpressionAdd, -980, 180)
    link(inset_scaled, "", cell_inset, "A", "insetadd_a")
    link(constant(0.0078125, -1120, 240), "", cell_inset, "B", "insetadd_b")

    def combine(cls, a, b, x, y, label):
        result = node(cls, x, y)
        link(a, "", result, "A", label + "_a")
        link(b, "", result, "B", label + "_b")
        return result

    def dot2(source, values, x, y, label):
        const = node(unreal.MaterialExpressionConstant2Vector, x, y)
        const.set_editor_property("r", values[0])
        const.set_editor_property("g", values[1])
        product = node(unreal.MaterialExpressionDotProduct, x + 150, y)
        link(source, "", product, "A", label + "_a")
        link(const, "", product, "B", label + "_b")
        return product

    def index_direction(uv_source, x, y, label):
        """G carries the client's 2-bit tile direction; linear nearest keeps it exact."""
        sample = node(unreal.MaterialExpressionTextureSample, x, y)
        sample.set_editor_property("texture", index_texture)
        link(uv_source, "", sample, "UVs", label + "_uv")
        scaled = node(unreal.MaterialExpressionMultiply, x + 160, y - 60)
        link(sample, "G", scaled, "A", label + "_g")
        link(constant(255.0, x, y - 130), "", scaled, "B", label + "_255")
        floored = node(unreal.MaterialExpressionFloor, x + 270, y - 60)
        link(scaled, "", floored, "", label + "_floor")
        return floored

    def index_grass(uv_source, x, y, label):
        """B is the per-cell grass flag written by bake_ground (255 grass, 0 dirt)."""
        sample = node(unreal.MaterialExpressionTextureSample, x, y)
        sample.set_editor_property("texture", index_texture)
        link(uv_source, "", sample, "UVs", label + "_uv")
        scaled = node(unreal.MaterialExpressionMultiply, x + 160, y - 60)
        link(sample, "B", scaled, "A", label + "_b")
        link(constant(1.0, x, y - 130), "", scaled, "B", label + "_one")
        return scaled

    # The atlas sample uses (frac(uv*256) + slot) / 8 per cell, so its smooth scale is uv * 32.
    # Feeding the derivative of that to the sampler picks a mip that blurs with distance like the
    # client's mip chains do, without the seams the frac'ed UV would produce.
    smooth_uv = combine(unreal.MaterialExpressionMultiply, uv,
                        constant(32.0 * (2.0 ** MIP_BIAS), -1550, 420), -1400, 420,
                        "smooth_uv")
    ddx = node(unreal.MaterialExpressionDDX, -1240, 380)
    link(smooth_uv, "", ddx, "Value", "ddx_in")
    ddy = node(unreal.MaterialExpressionDDY, -1240, 500)
    link(smooth_uv, "", ddy, "Value", "ddy_in")

    grass_mask = index_grass(uv, -1400, -720, "grass")
    base_slot = index_slot(uv, -1400, -180, "slot")
    if FORCE_TILE_DIR is None:
        direction = index_direction(uv, -1400, -420, "dir")
    else:
        direction = constant(float(FORCE_TILE_DIR), -1400, -420)

    # The client rotates each cell's 64x64 tile by dir * 90 degrees (the tile entry's top two
    # bits; RotateSelecteTile increments them). Rotate the cell UV about its centre before
    # sampling the atlas. There is no neighbour mix: the retail .am2 files carry no alpha maps,
    # so the client's borders step per 200 cm cell and ours should too.
    # The Sine/Cosine expressions take their input in periods (Period = 1 means sin(2*pi*x)),
    # not radians - feeding dir * pi/2 here skewed the matrix and sampled outside the tile.
    angle = combine(unreal.MaterialExpressionMultiply, direction,
                    constant(0.25, -1400, -480), -1260, -420, "angle")
    cos_angle = node(unreal.MaterialExpressionCosine, -1100, -480)
    link(angle, "", cos_angle, "", "cos")
    sin_angle = node(unreal.MaterialExpressionSine, -1100, -380)
    link(angle, "", sin_angle, "", "sin")

    cell_x = dot2(cell_inset, (1.0, 0.0), -980, -560, "cellx")
    cell_y = dot2(cell_inset, (0.0, 1.0), -980, -440, "celly")
    dx = combine(unreal.MaterialExpressionSubtract, cell_x,
                 constant(0.5, -980, -640), -800, -560, "dx")
    dy = combine(unreal.MaterialExpressionSubtract, cell_y,
                 constant(0.5, -980, -720), -800, -440, "dy")
    dx_cos = combine(unreal.MaterialExpressionMultiply, dx, cos_angle, -640, -600, "dxcos")
    dy_sin = combine(unreal.MaterialExpressionMultiply, dy, sin_angle, -640, -480, "dysin")
    dx_sin = combine(unreal.MaterialExpressionMultiply, dx, sin_angle, -640, -360, "dxsin")
    dy_cos = combine(unreal.MaterialExpressionMultiply, dy, cos_angle, -640, -240, "dycos")
    rot_x = combine(unreal.MaterialExpressionSubtract, dx_cos, dy_sin, -480, -600, "rotx")
    rot_y = combine(unreal.MaterialExpressionAdd, dx_sin, dy_cos, -480, -360, "roty")
    rot_x_centred = combine(unreal.MaterialExpressionAdd, rot_x,
                            constant(0.5, -480, -680), -320, -600, "rotxc")
    rot_y_centred = combine(unreal.MaterialExpressionAdd, rot_y,
                            constant(0.5, -480, -440), -320, -360, "rotyc")
    rotated_cell = node(unreal.MaterialExpressionAppendVector, -160, -500)
    link(rot_x_centred, "", rotated_cell, "A", "rot_append_a")
    link(rot_y_centred, "", rotated_cell, "B", "rot_append_b")

    base = atlas_sample(base_slot, rotated_cell, -800, -300, "base")

    shade_sample = node(unreal.MaterialExpressionTextureSample, 200, 980)
    shade_sample.set_editor_property("texture", shade_texture)
    link(uv, "", shade_sample, "UVs", "shade_uv")
    colour = node(unreal.MaterialExpressionMultiply, 720, 80)
    link(base, "", colour, "A", "detail_rgb")
    link(shade_sample, "RGB", colour, "B", "shade_rgb")

    graded = _grade_green(library, material, colour, grass_mask)
    # The atlas path has no detail-layer darkening, so the tiles render brighter than the client:
    # measured 169,176,76 against 134,132,75. Linear-space correction lands on the target.
    correction = node(unreal.MaterialExpressionConstant3Vector, 1000, 200)
    correction.set_editor_property("constant", unreal.LinearColor(0.60, 0.53, 0.97, 1.0))
    final = node(unreal.MaterialExpressionMultiply, 1140, 160)
    link(graded, "", final, "A", "final_a")
    link(correction, "", final, "B", "final_b")
    library.connect_material_property(final, "", unreal.MaterialProperty.MP_BASE_COLOR)

    roughness = node(unreal.MaterialExpressionConstant, 400, 320)
    roughness.set_editor_property("r", 0.95)
    library.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)

    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("[LingXuJie] ground material: atlas (%s / %s / %s)"
        % (index_texture.get_name(), atlas_texture.get_name(), shade_texture.get_name()))
    log("[LingXuJie] atlas links: %s" % ", ".join(links))
    return material


def spawn_plaza_start(subsystem):
    """Put the player on the plaza cell (8950, -6200), the most open cell the city offers.

    The ground there is 3675 cm and the start is the capsule centre, so it sits above the floor;
    a start at exactly the floor height makes FindPlayerStart rate it negative and the pawn
    spawns at the world origin instead.
    """
    start = subsystem.spawn_actor_from_class(
        unreal.PlayerStart, unreal.Vector(8950.0, -6200.0, 3875.0))
    if start is not None:
        start.set_actor_label("MX_PLAYERSTART")
        log("[LingXuJie] MX: player start at 8950, -6200, 3875 (200 cm above the plaza floor)")
    return start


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
        if (isinstance(actor, unreal.PlayerStart) or label.startswith("MX_")
                or label.startswith("QiLight")):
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
    tiles = os.path.join(ROOT, "Assets", "Moxiang", "tiles17")
    index_tex = import_texture("ground_17_index", os.path.join(tiles, "ground_17_index.png"),
                               linear=True, nearest=True, uncompressed=True, no_mips=True)
    # Mips are generated, but the material selects the level from the derivative of a smooth
    # UV (uv * 32) instead of the per-cell atlas UV: the per-cell UV jumps at every 200 cm edge
    # and the hardware would pick a blurry mip there, drawing seam lines.
    atlas_tex = import_texture("ground_17_atlas", os.path.join(tiles, "ground_17_atlas.png"),
                               mips=True)
    shade_tex = import_texture("ground_17_shade", os.path.join(tiles, "ground_17_shade.png"),
                               no_mips=True)
    ground = None
    if index_tex is not None and atlas_tex is not None and shade_tex is not None:
        ground = make_atlas_ground_material("M_Moxiang_Ground", index_tex, atlas_tex, shade_tex)
    if ground is None:
        baked = import_texture("ground_17", os.path.join(tiles, "ground_17.png"))
        detail = import_texture("tile_17_nanju_01", os.path.join(tiles, "tile_17_nanju_01.png"))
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

    if GROUND_ONLY:
        # Teardown check: keep only the sky family, the terrain and the (invisible) player start.
        # The clear above runs before some helpers spawn their actors (the ambient sound is one),
        # so sweep again by class.
        apply_map_fog()
        spawn_plaza_start(subsystem)
        keep_classes = {
            "DirectionalLight", "SkyLight", "SkyAtmosphere", "VolumetricCloud",
            "PostProcessVolume", "ExponentialHeightFog",
        }
        swept = 0
        for actor in list(subsystem.get_all_level_actors()):
            label = actor.get_actor_label()
            if label in ("MX_TERRAIN", "MX_PLAYERSTART"):
                continue
            if actor.get_class().get_name() in keep_classes:
                continue
            subsystem.destroy_actor(actor)
            swept += 1
        log("[LingXuJie] MX: GROUND_ONLY - terrain only; sky, fog and player start kept "
            "(swept %d late actors)" % swept)
        flush_cache()
        return placed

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
    spawn_plaza_start(subsystem)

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
