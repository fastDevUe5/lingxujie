"""Place the map's own object layer: bamboo, grass, bushes, trees, and later fire and smoke.

The city arrives as static geometry grouped by texture; the map's *objects* are separate .mod
models placed one by one (137 on map 17). Without them Lanzhou reads as bare walls: the client's
own screenshot is a green street lined with bamboo and trees, ours had none.

Positions come from `map_objects.csv` (map_id, model, x, y, z, scale). The table's y is the world
height - it matches the heightfield to a centimetre - and the engine's Y is the negated map z,
the same convention the city meshes and lights use.

Materials come from each model's own .mod material block: the block is a fixed 1444 bytes starting
at file offset 28, with the texture name at +0x9C and the material name at +0x50C (see the research
workspace's Docs/mod-format.md). The model's texture is imported from the extracted client set and
assigned to every slot, which replaces the flat category colours.

Positions come from `map_objects.csv` (map_id, model, x, y, z, scale). The table's y is the world
height - it matches the heightfield to a centimetre - and the engine's Y is the negated map z,
the same convention the city meshes and lights use.
"""

import moxiang_coords
import csv
import json
import math
import os
import struct
import sys

import unreal

_TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)

STUDY = "C:/Users/tk/Desktop/moxiang-study"
MOD_DIR = os.path.join(STUDY, "resources", "mod")
TEXTURE_DIRS = [
    os.path.join(STUDY, "resources", "dds"),
    os.path.join(STUDY, "resources", "tga"),
    os.path.join(STUDY, "resources", "tif"),
]
IMPORT_DIR = "C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/objects"
ASSET_DIR = "/Game/Moxiang/Props"
MATERIAL_DIR = "/Game/Moxiang/Props/Materials"
TEXTURE_ASSET_DIR = "/Game/Moxiang/Props/Textures"
# The client's .dds files are rejected by Interchange (see Tools/dds_to_png.py), so they are
# decoded to PNG here first. Saved is not in git; the PNGs are a cache that can be regenerated.
CONVERTED_DIR = "C:/Users/tk/Desktop/lingxujie/Saved/converted_textures"
IMPORT_MARKER = "C:/Users/tk/Desktop/lingxujie/Saved/object_import.json"
OBJECT_LEDGER = "C:/Users/tk/Desktop/lingxujie/Saved/ReplicaMap/17/map_objects.jsonl"

# Interchange import is heavy (a 64-chunk tree compiles 64 primitives), so a level rebuild only
# converts a few new models and leaves the rest for the next rebuild.
MAX_IMPORTS_PER_RUN = 400

# The four map_17_* models are the map's own forest patches: each has a single CSV row at the
# origin (0, 0, 0) and its vertices are already in map world centimetres (spread ~450 m), so they
# need no per-row placement. Placed as-is they read as enormous trees hanging over the gate and
# roofs (the mesh chunks are 12-35 m wide), so they stay off until their real scale is known.
EXCLUDED = ("map_17_greenbush", "map_17_greentree", "map_17_redbush", "map_17_redtree")
imports_left = MAX_IMPORTS_PER_RUN
deferred = set()

# A .mod holds several meshes and each mesh carries its own material. The research table only
# names the first material, so assigning it to every slot puts bark on leaves and leaves on bark
# (bamboo bark is teal, so the branches turned blue). Keep flat colours until the per-mesh mapping
# is built; the texture import path below is kept because it is the right half of that work.
# The client renders props in a left-handed basis, so the vegetation reads mirrored in UE.
# Kept as one explicit flag (per the coordinate contract) so the decision lives in one place.
MIRROR_VEGETATION_X = False
# Extra yaw applied to vegetation after the mirror; the client's card layout runs 90 degrees
# from ours. One number, one place - same rule as the coordinate contract.
VEGETATION_YAW_OFFSET = 0.0

# The client applies the table quaternion in the opposite sense, so every prop has to be turned
# 180 degrees after the basis change; without it the whole prop layer faces away from the original.
PROP_YAW_FLIP = 0.0

# Props that straddle a slope cannot sit flush on both sides: Unreal's own Snap to Ground puts the
# bounds bottom on one point, so one edge floats. Level artists bury such pieces a few centimetres,
# which is a placement decision, not a data one - keep it per category and keep vegetation at 0.
# Distance between the whole model's lowest point and the point that actually touches the ground
# (the trunk / stem). The exporter bakes the pivot at the model minimum, so a model whose leaves
# hang below the trunk floats by this much once the pivot is snapped to the surface. Values come
# from the source files: min(whole model) - min(trunk chunk).
CONTACT_OFFSET_CM = {
    # trunk / stalk minimum minus whole-model minimum, straight from the .mod files
    "baboo_01": 15.0,
    "baboo_02": 35.0,
    "baboo_03": 50.0,
    "baboo_04": 20.0,
    "basic_bush_01": 85.0,
    "basic_bush_02": 85.0,
    "basic_tree_01": 70.0,
    "basic_tree_04": 80.0,
}

CELL_CM = 100.0


def surface_height(x, depth):
    """Bilinear height of the rendered ground at (x, depth), in centimetres.

    The table y is the height field value at the grid node, while the mesh interpolates between
    nodes, so a prop placed at the table height can float or sink by tens of centimetres on slopes.
    """
    import math
    import moxiang_coords

    gx = math.floor(x / CELL_CM) * CELL_CM
    gz = math.floor(depth / CELL_CM) * CELL_CM
    fx = (x - gx) / CELL_CM
    fz = (depth - gz) / CELL_CM
    values = [
        moxiang_coords.terrain_height(gx, gz),
        moxiang_coords.terrain_height(gx + CELL_CM, gz),
        moxiang_coords.terrain_height(gx, gz + CELL_CM),
        moxiang_coords.terrain_height(gx + CELL_CM, gz + CELL_CM),
    ]
    if None in values:
        return None
    h00, h10, h01, h11 = values
    return h00 * (1 - fx) * (1 - fz) + h10 * fx * (1 - fz) + h01 * (1 - fx) * fz + h11 * fx * fz


SINK_CM_BY_HINT = {
    "fence": 6.0,
    "gate": 6.0,
    "wall": 6.0,
    "bench": 4.0,
    "table": 4.0,
    "stand": 4.0,
    "altar": 4.0,
    "lamp": 3.0,
}

VEGETATION_HINTS = ("baboo", "bamboo", "grass", "bush", "tree")

USE_TEXTURES = True

# Fallback flat colours, only used when a model's material block names no resolvable texture.
CATEGORY_COLOUR = {
    "baboo": (0.33, 0.52, 0.18),
    "grass": (0.40, 0.58, 0.20),
    "bush": (0.24, 0.42, 0.16),
    "tree": (0.28, 0.46, 0.18),
    "green": (0.20, 0.44, 0.14),
    "red": (0.55, 0.24, 0.12),
    "default": (0.45, 0.45, 0.45),
}

MATERIAL_BLOCK_AT = 28
TEXTURE_NAME_AT = MATERIAL_BLOCK_AT + 0x9C
MATERIAL_NAME_AT = MATERIAL_BLOCK_AT + 0x50C
NAME_BYTES = 32


def log(text):
    unreal.log("[LingXuJie] OBJ: %s" % text)


def _category(stem):
    if stem.startswith("baboo"):
        return "baboo"
    if "grass" in stem:
        return "grass"
    if "bush" in stem:
        return "bush"
    if "tree" in stem:
        return "tree"
    if "red" in stem:
        return "red"
    if "green" in stem:
        return "green"
    return "default"


def _mod_material(stem):
    """Read the texture and material names out of a .mod file's fixed material block."""
    path = os.path.join(MOD_DIR, stem + ".mod")
    if not os.path.exists(path):
        return "", ""
    raw = open(path, "rb").read()
    if len(raw) < MATERIAL_NAME_AT + NAME_BYTES:
        return "", ""

    def name_at(offset):
        return raw[offset:offset + NAME_BYTES].split(b"\x00")[0].decode("ascii", "ignore").strip()

    return name_at(TEXTURE_NAME_AT), name_at(MATERIAL_NAME_AT)


def _convert_dds(path, stem):
    """Decode a client .dds to PNG; Interchange refuses these files (Tools/dds_to_png.py)."""
    target = os.path.join(CONVERTED_DIR, stem + ".png")
    try:
        import dds_to_png
        os.makedirs(CONVERTED_DIR, exist_ok=True)
        width, height = dds_to_png.convert(path, target)
        log("texture: converted %s (%dx%d) -> png" % (os.path.basename(path), width, height))
        return target
    except Exception as error:  # noqa: BLE001 - fall back to the original file
        log("texture: dds conversion failed for %s: %s" % (path, error))
        return path


def _find_texture_source(name):
    stem = os.path.splitext(os.path.basename(name.replace("\\", "/")))[0]
    if not stem:
        return None
    cached = os.path.join(CONVERTED_DIR, stem + ".png")
    if os.path.exists(cached):
        return cached
    candidates = []
    for folder in TEXTURE_DIRS:
        if not os.path.isdir(folder):
            continue
        for entry in os.listdir(folder):
            if os.path.splitext(entry)[0].lower() == stem.lower():
                candidates.append(os.path.join(folder, entry))
    for path in candidates:
        if not path.lower().endswith(".dds"):
            return path
    if candidates:
        return _convert_dds(candidates[0], stem)
    return None


def _ensure_texture_asset(name):
    """Import the texture, re-importing when its source file changed.

    Tests/combine_leaf_cards.py rewrites the cut-out PNGs, and a texture asset that already exists
    keeps its old pixels (bamboo_branch was first imported from the RGB TIFF, so its alpha was
    missing and every leaf card rendered as an opaque rectangle). The mtime signature makes the
    cached asset refresh instead of being trusted forever.
    """
    stem = os.path.splitext(os.path.basename(name.replace("\\", "/")))[0]
    path = TEXTURE_ASSET_DIR + "/" + stem
    source = _find_texture_source(name)
    markers = {}
    if os.path.exists(IMPORT_MARKER):
        try:
            with open(IMPORT_MARKER, encoding="utf-8") as handle:
                markers = json.load(handle)
        except Exception:  # noqa: BLE001 - a broken marker simply forces a re-import
            markers = {}
    key = "texture:" + stem
    exists = unreal.EditorAssetLibrary.does_asset_exist(path)
    if exists and (source is None or markers.get(key) == _import_signature(source)):
        return unreal.EditorAssetLibrary.load_asset(path)
    if source is None:
        return None
    global imports_left
    if imports_left <= 0:
        deferred.add(stem)
        return None
    imports_left -= 1

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", source)
    task.set_editor_property("destination_path", TEXTURE_ASSET_DIR)
    task.set_editor_property("destination_name", stem)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    task.set_editor_property("replace_existing", True)
    # Official Interchange knob: do not build a material per primitive (a tree has dozens) and do
    # not raise modal error dialogs, which used to stack up in front of the editor.
    try:
        override = unreal.InterchangePipelineStackOverride()
        pipeline = unreal.InterchangeGenericAssetsPipeline()
        pipeline.get_editor_property("material_pipeline").set_editor_property(
            "import_materials", False)
        override.add_pipeline(pipeline)
        task.set_editor_property("options", override)
    except Exception as error:  # noqa: BLE001 - options are an optimisation, not a requirement
        log("import options unavailable: %s" % error)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        markers[key] = _import_signature(source)
        with open(IMPORT_MARKER, "w", encoding="utf-8") as handle:
            json.dump(markers, handle)
        return unreal.EditorAssetLibrary.load_asset(path)
    return None


MATERIAL_TABLE = os.path.join(STUDY, "Docs", "MoXiang", "models", "mod_materials.csv")
_table = None


def _material_table():
    """Model -> first texture, from the research workspace's parsed material table."""
    global _table
    if _table is None:
        _table = {}
        if os.path.exists(MATERIAL_TABLE):
            with open(MATERIAL_TABLE, encoding="utf-8-sig") as handle:
                for row in csv.DictReader(handle):
                    model = (row.get("model") or "").strip().lower()
                    textures = (row.get("textures") or "").strip()
                    first = textures.split("|")[0].strip() if textures else ""
                    if model and first:
                        _table[model] = first
    return _table


def _model_texture(stem):
    name = _material_table().get(stem + ".mod", "")
    if name:
        return name
    texture, _ = _mod_material(stem)
    return texture


def _mesh_parts(stem):
    """Mesh chunk names in export order; the glTF importer keeps one material slot per chunk."""
    path = os.path.join(MOD_DIR, stem + ".mod")
    if not os.path.exists(path):
        return []
    try:
        import export_mod_gltf
        objects = export_mod_gltf.parse(path)
        return [o.get("name", "") for o in objects
                if o["marker"] == export_mod_gltf.MESH_MARKER]
    except Exception as error:  # noqa: BLE001 - parts are an improvement, not a requirement
        log("parts unavailable for %s: %s" % (stem, error))
        return []


def _foliage_texture(stem):
    """Which leaf texture a model's non-bark chunks should wear.

    The .mod stores a single material block, so the table only knows the bark (or grass) texture.
    The mesh chunk names carry the rest: Leaf/Leaves/Bottom_Leaf chunks get the client leaf set,
    bamboo Branch/Object chunks get the bamboo branch texture; red trees use the autumn leaves.
    """
    if "baboo" in stem or "bamboo" in stem:
        # bamboo_branch.tif is the green leaf card; Bamboo_Branch_03.tif is the blue variant
        # the first pass picked, which is what turned every bamboo clump blue (2026-11-28).
        return "bamboo_branch.tif"
    if "red" in stem or stem.endswith("_04"):
        return "Pfefab_tree_leaves_4.tif"
    return "Pfefab_tree_leaves_9.tif"


def _ensure_material(stem):
    return _ensure_texture_material(
        _model_texture(stem) if USE_TEXTURES else "", _category(stem))


def _png_has_alpha(path):
    """True when the PNG is RGBA (colour type 6), without needing Pillow inside the editor."""
    try:
        with open(path, "rb") as handle:
            head = handle.read(26)
    except OSError:
        return False
    if len(head) < 26 or head[12:16] != b"IHDR":
        return False
    return head[25] == 6


def _is_masked(texture_name):
    """Alpha-tested when the art is a cut-out card.

    The client alpha-tests every prop against its opacity map, and our converted card textures
    carry that mask in the alpha channel. Leaving a masked texture opaque paints its transparent
    areas black - that is what put a black cone over every tree (basic_tree_bark_01 is 90 %
    transparent).
    """
    source = _find_texture_source(texture_name)
    if source and source.lower().endswith(".png"):
        return _png_has_alpha(source)
    lowered = os.path.splitext(os.path.basename(str(texture_name)))[0].lower()
    return any(word in lowered for word in ("leaf", "leaves", "branch", "grass", "tree", "bush"))


def _ensure_texture_material(texture_name, category="default"):
    """One material per texture, shared by every chunk that names it.

    Foliage textures carry an alpha channel (the .tif files are RGBA) and the leaf cards need it:
    an opaque material renders every card as a solid slab, which is why the tree crowns used to
    read as dark blocks. Those materials get blend mode Masked and the texture alpha drives the
    opacity mask. Materials that already exist with the wrong blend mode are rebuilt.
    """
    texture = _ensure_texture_asset(texture_name) if texture_name else None
    texture_stem = (os.path.splitext(os.path.basename(texture_name.replace("\\", "/")))[0].lower()
                    if texture_name else "")
    # One decision, used both by the "already correct?" check below and by the material build.
    # They used to disagree: creation also OR-ed in _is_masked(), so every tree/bark material was
    # created MASKED while the check expected OPAQUE, and each call deleted and rebuilt it - which
    # left the slots that pointed at the deleted object empty (basic_tree_04's bark slot).
    masked = texture is not None and _is_masked(texture_name or "")
    name = "M_Obj_" + (texture_stem if texture is not None else "flat_" + category)
    path = MATERIAL_DIR + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        existing = unreal.EditorAssetLibrary.load_asset(path)
        if existing is not None:
            current = existing.get_editor_property("blend_mode")
            wanted = unreal.BlendMode.BLEND_MASKED if masked else unreal.BlendMode.BLEND_OPAQUE
            if current == wanted:
                if masked:
                    existing.set_editor_property("opacity_mask_clip_value", 200.0 / 255.0)
                return existing
        unreal.EditorAssetLibrary.delete_asset(path)

    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(name, MATERIAL_DIR, unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        return None
    library = unreal.MaterialEditingLibrary

    if texture is not None:
        sample = library.create_material_expression(
            material, unreal.MaterialExpressionTextureSample, -400, 0)
        sample.set_editor_property("texture", texture)
        library.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        if masked:
            library.connect_material_property(sample, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
            material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
            # The client compares the texture alpha against DEFAULT_ALPHA_REF_VALUE = 200
            # (typedef.h:77) and passes it to the pixel shader as dwAlphaRef / 255
            # (PLMeshObject.cpp). UE's default clip of 0.333 keeps twice as much of the
            # semi-transparent edge, which made the cards read as fat, fuzzy leaves.
            material.set_editor_property("opacity_mask_clip_value", 200.0 / 255.0)
    else:
        colour = CATEGORY_COLOUR.get(category, CATEGORY_COLOUR["default"])
        base = library.create_material_expression(
            material, unreal.MaterialExpressionConstant3Vector, -400, 0)
        base.set_editor_property("constant",
                                 unreal.LinearColor(colour[0], colour[1], colour[2], 1.0))
        library.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)

    roughness = library.create_material_expression(
        material, unreal.MaterialExpressionConstant, -400, 200)
    roughness.set_editor_property("r", 0.9)
    library.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)
    material.set_editor_property("two_sided", True)
    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material


def _find_mesh(stem):
    for path in unreal.EditorAssetLibrary.list_assets(ASSET_DIR, recursive=True, include_folder=False):
        if stem.lower() not in path.lower():
            continue
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(asset, (unreal.StaticMesh, unreal.SkeletalMesh)):
            return asset
    return None


def _import_signature(path):
    stat = os.stat(path)
    return "%d:%d" % (stat.st_size, int(stat.st_mtime))


def _ensure_mesh(stem):
    """Import the model, re-importing when its glTF has changed.

    The glTF changes whenever the exporter changes (it used to emit only the first mesh chunk),
    and an unchanged asset would keep the old geometry, so each source's size and mtime are kept
    in a marker file under Saved.
    """
    source = os.path.join(IMPORT_DIR, stem + ".gltf")
    if not os.path.exists(source):
        return None

    markers = {}
    if os.path.exists(IMPORT_MARKER):
        try:
            with open(IMPORT_MARKER, encoding="utf-8") as handle:
                markers = json.load(handle)
        except Exception:  # noqa: BLE001 - a broken marker simply forces a re-import
            markers = {}

    signature = _import_signature(source)
    if markers.get(stem) == signature:
        mesh = _find_mesh(stem)
        if mesh is not None:
            return mesh

    global imports_left
    if imports_left <= 0:
        deferred.add(stem)
        return None
    imports_left -= 1

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", source)
    task.set_editor_property("destination_path", ASSET_DIR)
    task.set_editor_property("destination_name", stem)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    task.set_editor_property("replace_existing", True)
    # Official Interchange knob: do not build a material per primitive (a tree has dozens) and do
    # not raise modal error dialogs, which used to stack up in front of the editor.
    try:
        override = unreal.InterchangePipelineStackOverride()
        pipeline = unreal.InterchangeGenericAssetsPipeline()
        pipeline.get_editor_property("material_pipeline").set_editor_property(
            "import_materials", False)
        override.add_pipeline(pipeline)
        task.set_editor_property("options", override)
    except Exception as error:  # noqa: BLE001 - options are an optimisation, not a requirement
        log("import options unavailable: %s" % error)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    mesh = _find_mesh(stem)
    if mesh is not None:
        markers[stem] = signature
        with open(IMPORT_MARKER, "w", encoding="utf-8") as handle:
            json.dump(markers, handle)
    return mesh


def _object_rotation(row):
    """Rotation for one placement, from the map table's quaternion.

    The client's scene line is `<model> <flag> <sx sy sz> <x y z> <qx qy qz qw> <mode>`, and the
    quaternion is in the client basis (X right, Y up, Z forward). Every Lanzhou prop carries
    (0, 1, 0, 0) - 180 degrees about Y - and the placement used to ignore it entirely, so the
    whole prop layer faced backwards. Convert the basis with a +90 degree turn about X (the same
    mapping the positions use: UE = (x, -z, y)) and let the engine build the rotator.
    """
    try:
        qx, qy, qz, qw = (float(row.get(key, "0") or 0.0)
                          for key in ("rot_x", "rot_y", "rot_z", "rot_w"))
    except (TypeError, ValueError):
        return unreal.Rotator(0.0, 0.0, 0.0)
    length = math.sqrt(qx * qx + qy * qy + qz * qz + qw * qw)
    if length < 1e-6:
        return unreal.Rotator(0.0, 0.0, 0.0)
    qx, qy, qz, qw = qx / length, qy / length, qz / length, qw / length

    s = 0.7071067811865476        # sin/cos of 45 degrees

    def mul(a, b):
        ax, ay, az, aw = a
        bx, by, bz, bw = b
        return (aw * bx + ax * bw + ay * bz - az * by,
                aw * by - ax * bz + ay * bw + az * bx,
                aw * bz + ax * by - ay * bx + az * bw,
                aw * bw - ax * bx - ay * by - az * bz)

    turned = mul(mul((s, 0.0, 0.0, s), (qx, qy, qz, qw)), (s, 0.0, 0.0, -s))
    return unreal.Quat(x=turned[0], y=turned[1], z=turned[2], w=turned[3]).rotator()


def _slot_lookup(stem):
    """Material slot name -> texture, from the exporter's sidecar.

    export_mod_gltf names each glTF material after its DIFFUSE texture, and Unreal keeps that name
    as the slot's material_slot_name, so slots can be bound by name instead of by index (the
    importer does not have to keep the primitive order we emitted). For leaf cards the coloured
    art lives in the OPACITY slot and the diffuse is a blue mask, so a non-empty opacity name wins.
    """
    path = os.path.join(IMPORT_DIR, stem + ".materials.json")
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as handle:
            slots = json.load(handle).get("slots", [])
    except Exception as error:  # noqa: BLE001 - fall back to the old chunk-name rule
        log("slot table unreadable for %s: %s" % (stem, error))
        return {}
    lookup = {}
    for item in slots:
        diffuse = (item.get("diffuse") or "").strip()
        opacity = (item.get("opacity") or "").strip()
        if not diffuse:
            continue
        key = _normalise_slot(diffuse)
        # The client takes the colour from the DIFFUSE image and the cutout from the OPACITY one,
        # but a material here samples a single texture. Tools/combine_leaf_cards.py bakes the pair
        # into <diffuse>__<opacity>.png; use it when it exists.
        material_name = (item.get("material") or "").lower()
        combined = ""
        # Bamboo leaf cards keep the coloured art in the OPACITY slot; their diffuse is a flat
        # blue mask, so for the Branch_* materials the opacity texture is the colour itself.
        if opacity and material_name.startswith("branch"):
            lookup[key] = opacity
            continue
        if opacity and os.path.splitext(opacity)[0].lower() != os.path.splitext(diffuse)[0].lower():
            candidate = "%s__%s.png" % (os.path.splitext(diffuse)[0],
                                        os.path.splitext(opacity)[0])
            if os.path.exists(os.path.join(CONVERTED_DIR, candidate)):
                combined = candidate
        if combined:
            lookup[key] = combined
        else:
            material_name = (item.get("material") or "").lower()
            if opacity and material_name.startswith("branch"):
                lookup[key] = opacity
            else:
                lookup[key] = diffuse
    return lookup


def _normalise_slot(name):
    """Slot keys compare equal on both sides.

    Unreal turns the glTF material name "bamboo_bark_01.tga" into the slot name
    "bamboo_bark_01_tga", so strip an extension-looking suffix before comparing.
    """
    text = str(name).lower()
    for suffix in ("_tga", "_tif", "_tiff", "_dds", "_png", "_bmp", ".tga", ".tif", ".dds"):
        if text.endswith(suffix):
            return text[: -len(suffix)]
    return text


def _mesh_material_slots(mesh):
    """Material slot names of an imported mesh, in slot order.

    SkeletalMesh exposes "materials", but on StaticMesh that property is protected and the
    equivalent is "static_materials" (UE 5.8 raises "Property 'Materials' is protected").
    """
    slots = None
    for attribute in ("static_materials", "materials"):
        try:
            slots = mesh.get_editor_property(attribute)
            break
        except Exception:  # noqa: BLE001 - try the next attribute name
            continue
    if slots is None:
        return []
    names = []
    for item in slots:
        try:
            names.append(str(item.get_editor_property("material_slot_name")))
        except Exception:  # noqa: BLE001
            names.append("")
    return names


def _bake_pivot_to_feet(mesh, stem):
    """Move the mesh pivot to the model's lowest point, once, on the asset.

    Unreal's own answer to "plant this on the ground" is the pivot, not a per-spawn offset. The
    offset comes from the exported vertex bounds in the sidecar, which is the geometry the importer
    actually received.
    """
    # The imported bounds are the authority here: for skinned meshes they follow the reference
    # pose, which does not match the exported POSITION min/max. Read them after the asset exists.
    try:
        bounds = mesh.get_bounds()
        low = float(bounds.origin.z - bounds.box_extent.z)
    except Exception:  # noqa: BLE001
        low = _model_min_z(stem)
    if abs(low) < 0.5:
        return False
    try:
        mesh.set_editor_property("pivot_offset", unreal.Vector(0.0, 0.0, low))
    except Exception:  # noqa: BLE001 - skeletal meshes may refuse; the spawn offset still applies
        return False
    return True


def _model_min_z(stem):
    """Lowest point of the exported model, in centimetres, from the sidecar bounds.

    The post-import bounds are not the geometry: on skinned meshes they follow the reference pose,
    which is why planting by them left every bush about 2.2 m underground. The sidecar records the
    exported POSITION min/max in metres, so this is the number the placement has to use.
    """
    path = os.path.join(IMPORT_DIR, stem + ".materials.json")
    if not os.path.exists(path):
        return 0.0
    try:
        with open(path, encoding="utf-8") as handle:
            bounds = json.load(handle).get("bounds") or {}
    except Exception:  # noqa: BLE001
        return 0.0
    low = bounds.get("min") or []
    if len(low) < 3:
        return 0.0
    return float(low[1]) * 100.0


def _mesh_ground_offset(mesh):
    """How far a model's lowest point sits below its own origin, in centimetres.

    The CSV height is the ground the prop stands on, but several models (every bush, some bamboo)
    keep their vertices around the middle of the plant, so spawning them at the table height sank
    them about 3 m into the terrain. Shifting by this offset plants them on the surface.
    """
    try:
        bounds = mesh.get_bounds()
        extent = bounds.box_extent
        origin = bounds.origin
        return float(origin.z - extent.z)
    except Exception:  # noqa: BLE001
        return 0.0


def _model_centre(stem):
    """Horizontal centre of the exported model, in centimetres (client axes x and z).

    Several models are not centred on their own origin - baboo_04 sits 2.8 m along its local Z -
    so spawning at the table position puts the visible plant somewhere else than the data says.
    """
    path = os.path.join(IMPORT_DIR, stem + ".materials.json")
    if not os.path.exists(path):
        return (0.0, 0.0)
    try:
        with open(path, encoding="utf-8") as handle:
            bounds = json.load(handle).get("bounds") or {}
    except Exception:  # noqa: BLE001
        return (0.0, 0.0)
    low = bounds.get("min") or []
    high = bounds.get("max") or []
    if len(low) < 3 or len(high) < 3:
        return (0.0, 0.0)
    return ((low[0] + high[0]) * 50.0, (low[2] + high[2]) * 50.0)


def _model_footprint(stem):
    """Horizontal half-extents of the exported model, in centimetres (client x and z)."""
    path = os.path.join(IMPORT_DIR, stem + ".materials.json")
    if not os.path.exists(path):
        return (0.0, 0.0)
    try:
        with open(path, encoding="utf-8") as handle:
            bounds = json.load(handle).get("bounds") or {}
    except Exception:  # noqa: BLE001
        return (0.0, 0.0)
    low = bounds.get("min") or []
    high = bounds.get("max") or []
    if len(low) < 3 or len(high) < 3:
        return (0.0, 0.0)
    return (abs(high[0] - low[0]) * 50.0, abs(high[2] - low[2]) * 50.0)


def _snap_footprint(x, y, z, half_x, half_z):
    """Lowest ground height under the model's footprint, plus how uneven that footprint is.

    A single centre ray only describes one point: a two-metre wide fence placed by its centre
    floats on the uphill side. Sampling the four corners and taking the lowest hit keeps every
    corner on or in the ground; a large spread means this spot is not a good place for the prop.
    """
    offsets = ((0.0, 0.0), (-half_x, -half_z), (half_x, -half_z),
               (-half_x, half_z), (half_x, half_z))
    heights = []
    for dx, dz in offsets:
        hit = _snap_to_ground(x + dx, y, z + dz)
        if hit is not None:
            heights.append(hit)
    if not heights:
        return (None, 0.0)
    return (min(heights), max(heights) - min(heights))


def _snap_to_terrain(x, y, z):
    """Height of the ground mesh the player sees, at the prop's own X/Y.

    The level's terrain mesh is a 4080-triangle approximation of the 513x513 height field, so the
    field sample can sit 30-90 cm above or below the visible surface on slopes - that is exactly
    the "floating grass" the owner reported. Trace a short window around the field value instead:
    starting just above it and stopping just below reaches the ground without catching a roof.
    Props are ignored so a neighbouring bush cannot answer; buckets/rocks are kept, so a prop that
    stands on stone still lands on the stone.
    """
    world = unreal.EditorLevelLibrary.get_editor_world()
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    ignores = [a for a in subsystem.get_all_level_actors()
               if a.get_actor_label().startswith("MX_OBJ_")]
    # Start above both the table height and the field sample. A trace that starts inside the
    # terrain exits through its underside and reports a ledge metres below the real surface -
    # that is how one bamboo was placed 5.8 m under a cliff.
    field = surface_height(x, z)
    base = max(y, field) if field is not None else y
    # Both windows are traced and the highest hit wins. The near window keeps the trace away from
    # roofs, but when the mesh sits far above the field value its start can already be inside the
    # terrain and it reports the underside (a ledge metres below) - that is what buried one grass
    # clump completely. The wide window starts above both and its first hit is the real surface.
    hits = []
    for top, bottom in ((150.0, 350.0), (700.0, 1500.0)):
        start = unreal.Vector(x, -z, base + top)
        end = unreal.Vector(x, -z, base - bottom)
        hit = unreal.SystemLibrary.line_trace_single(
            world, start, end, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ignores,
            unreal.DrawDebugTrace.NONE, True)
        if hit is not None and hit.to_tuple()[0]:
            hits.append(float(hit.to_tuple()[4].z))
    return max(hits) if hits else None


def _lowest_ground(x, ue_y, base, radius=150.0):
    """Lowest terrain height under a small footprint around the prop, in UE coordinates.

    A grass clump is a set of wide, vertical cards whose bottom edges are one horizontal line.
    On a slope that line leaves a visible air gap on the downhill side, so the clump is planted on
    the lowest corner of its footprint instead of its centre. Buckets are ignored: the search is
    for terrain, not for the top of a rock that happens to stand nearby.
    """
    world = unreal.EditorLevelLibrary.get_editor_world()
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    ignores = [a for a in subsystem.get_all_level_actors()
               if a.get_actor_label().startswith(("MX_OBJ_", "MX_LZ_"))]
    best = None
    for dx, dy in ((0.0, 0.0), (-radius, -radius), (radius, -radius),
                   (-radius, radius), (radius, radius)):
        hits = []
        for top, bottom in ((150.0, 350.0), (700.0, 1500.0)):
            hit = unreal.SystemLibrary.line_trace_single(
                world, unreal.Vector(x + dx, ue_y + dy, base + top),
                unreal.Vector(x + dx, ue_y + dy, base - bottom),
                unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ignores,
                unreal.DrawDebugTrace.NONE, True)
            if hit is not None and hit.to_tuple()[0]:
                hits.append(float(hit.to_tuple()[4].z))
        if hits:
            value = max(hits)  # the topmost hit is the real surface, not an underside
            best = value if best is None else min(best, value)
    return best


def _snap_to_ground(x, y, z):
    """Official ground snap: trace down onto the terrain and use the hit point.

    The editor's Snap to Ground does exactly this. Sampling the height field at the origin instead
    put props on slopes a few tens of centimetres off; the hit point is the real surface under the
    prop. Props are ignored so a rock or a tree cannot answer for the ground.
    """
    world = unreal.EditorLevelLibrary.get_editor_world()
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    ignores = [a for a in subsystem.get_all_level_actors()
               if a.get_actor_label().startswith("MX_OBJ_")]
    start = unreal.Vector(x, -z, y + 500.0)
    end = unreal.Vector(x, -z, y - 1500.0)
    hit = unreal.SystemLibrary.line_trace_single(
        world, start, end, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ignores,
        unreal.DrawDebugTrace.NONE, True)
    if hit is None or not hit.to_tuple()[0]:
        return None
    return float(hit.to_tuple()[4].z)


def rebind_materials():
    """Second pass: fix slots the spawn-time binding missed.

    An imported mesh can still report fewer material slots while the actor is spawned (Unreal adds
    the rest asynchronously), so later slots keep WorldGridMaterial, which renders black - on a
    tree it hid the whole canopy behind a black cone. This walks the slot-name list instead of the
    component's current count.
    """
    global imports_left
    # The placement loop shares one import budget; by the time this pass runs it is usually spent,
    # and a slot whose texture never imported is exactly what we are here to repair.
    imports_left = max(imports_left, 64)
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    fixed = 0
    for actor in subsystem.get_all_level_actors():
        label = actor.get_actor_label()
        if not label.startswith("MX_OBJ_"):
            continue
        stem = label[len("MX_OBJ_"):].rsplit("_", 1)[0]
        lookup = _slot_lookup(stem) if USE_TEXTURES else {}
        if not lookup:
            continue
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        mesh = component.get_editor_property("static_mesh") if component else None
        if component is None:
            component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
            mesh = component.get_editor_property("skeletal_mesh") if component else None
        if component is None or mesh is None:
            continue
        names = _mesh_material_slots(mesh)
        for index, name in enumerate(names):
            texture = lookup.get(_normalise_slot(name), "")
            if not texture:
                continue
            current = component.get_material(index) if index < component.get_num_materials() else None
            if current is not None and not current.get_name().startswith("WorldGrid"):
                continue
            material = _ensure_texture_material(texture, _category(stem))
            if material is None:
                continue
            # Repair the mesh asset's default slot as well as the component override: the override
            # write is ignored while the importer is still appending slots (tree_04's bark slot
            # stayed None that way), and instances inherit the asset default.
            if _set_mesh_slot_material(mesh, index, material):
                fixed += 1
            if index < component.get_num_materials():
                component.set_material(index, material)
            still = component.get_material(index)
            if still is None or still.get_name().startswith("WorldGrid"):
                log("[LingXuJie] slot %d of %s did not take (mesh %s)"
                    % (index, label, mesh.get_name()))
    if fixed:
        log("[LingXuJie] rebound %d empty material slots" % fixed)
    return fixed


def force_slots():
    """Assign every slot of every placed prop from its sidecar, unconditionally.

    rebind_materials() only fills slots that are still empty, and an Interchange import can reset a
    slot again while it finishes saving the mesh asset (basic_tree_04's bark slot kept reverting to
    None). Run this once the import has settled - a second MCP call, after the placement call has
    returned - and every slot is written from the same slot-name table.
    """
    global imports_left
    imports_left = max(imports_left, 128)
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    assigned = 0
    for actor in subsystem.get_all_level_actors():
        label = actor.get_actor_label()
        if not label.startswith("MX_OBJ_"):
            continue
        stem = label[len("MX_OBJ_"):].rsplit("_", 1)[0]
        lookup = _slot_lookup(stem) if USE_TEXTURES else {}
        if not lookup:
            continue
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        mesh = component.get_editor_property("static_mesh") if component else None
        if component is None or mesh is None:
            continue
        names = _mesh_material_slots(mesh)
        for index, name in enumerate(names):
            texture = lookup.get(_normalise_slot(name), "")
            if not texture:
                continue
            material = _ensure_texture_material(texture, _category(stem))
            if material is None:
                continue
            _set_mesh_slot_material(mesh, index, material)
            component.set_material(index, material)
            assigned += 1
    log("[LingXuJie] forced %d material slots from the slot tables" % assigned)
    return assigned


def _set_mesh_slot_material(mesh, index, material):
    """Replace one slot's default material on the mesh asset itself."""
    try:
        items = mesh.get_editor_property("static_materials")
    except Exception:  # noqa: BLE001 - only static meshes take this path
        return False
    if index >= len(items):
        return False
    updated = list(items)
    slot_name = updated[index].get_editor_property("material_slot_name")
    updated[index] = unreal.StaticMaterial(material_interface=material,
                                           material_slot_name=slot_name)
    mesh.set_editor_property("static_materials", updated)
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    return True


def _ledger_rows():
    """Map 17's object rows from the frozen ledger (research tables/ is gone, LXJ-547).

    Same rows and order as the old map_objects.csv (see Tools/build_fx.py table_rows):
    model = source_name, x/y/z = translation_3, scale_* = scale_3, rot_x..rot_w = rotation_4.
    The CSV carried the raw four numbers, which _object_rotation reads as the client-basis
    quaternion; that is what produced the accepted 307-actor scene (yaw 180 / 95.4 / 90.58).
    """
    rows = []
    with open(OBJECT_LEDGER, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)
            x, y, z = item["translation_3"]
            sx, sy, sz = item["scale_3"]
            rot = item["rotation_4"]
            rows.append({
                "map_id": "17",
                "model": str(item["source_name"]),
                "x": x, "y": y, "z": z,
                "scale_x": sx, "scale_y": sy, "scale_z": sz,
                "rot_x": rot[0], "rot_y": rot[1], "rot_z": rot[2], "rot_w": rot[3],
            })
    log("[LingXuJie] object table from %s (%d rows)" % (OBJECT_LEDGER, len(rows)))
    return rows


def place_all():
    path = os.path.join(STUDY, "tables", "map_objects.csv")
    if os.path.exists(path):
        rows = []
        with open(path, encoding="utf-8-sig") as handle:
            for row in csv.DictReader(handle):
                if row.get("map_id") != "17":
                    continue
                rows.append(row)
    elif os.path.exists(OBJECT_LEDGER):
        rows = _ledger_rows()
    else:
        log("no object table")
        return 0

    global imports_left
    imports_left = MAX_IMPORTS_PER_RUN
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    meshes = {}
    # Per model: mesh chunk names in primitive order, the bark/grass texture, the leaf texture.
    detail = {}
    placed = 0
    missing = set()
    pivoted = set()
    offsets = {}
    rough = []
    for index, row in enumerate(rows):
        stem = os.path.splitext(row["model"])[0].lower()
        if stem in EXCLUDED:
            continue
        if stem not in meshes:
            meshes[stem] = _ensure_mesh(stem)
            detail[stem] = (_mesh_parts(stem),
                            _model_texture(stem) if USE_TEXTURES else "",
                            _foliage_texture(stem) if USE_TEXTURES else "")
            detail[stem + ":slots"] = _slot_lookup(stem) if USE_TEXTURES else {}
        mesh = meshes[stem]
        if mesh is None:
            if stem not in deferred:
                missing.add(stem)
            continue
        if stem not in pivoted:
            pivoted.add(stem)
            offsets[stem] = _mesh_ground_offset(mesh)
        try:
            # Plant the model's lowest point on the table height: several models (every bush,
            # some bamboo) keep their vertices around the middle of the plant, so using the table
            # height as the actor origin sank them about 3 m into the terrain.
            location = moxiang_coords.to_ue_location(float(row["x"]), float(row["y"]),
                                                      float(row["z"]))
            # No horizontal centring: the client puts the model's own origin on the table point
            # (GXObject::Render writes m_v3Pos into the transform's translation, GXObject.cpp:795)
            # and the chunks carry their own offsets. The old "geometry centre on the table" rule
            # shifted every prop by its model centre - 2.8 m for baboo_04, and the mirrored local
            # X made the shift double for a 180-degree yaw. See NEXT-SESSION 258/259.
            # Ground contact: the client puts the model origin on the height-field value
            # (APPLY_HFIELD), and the terrain Nanite mesh carries all 513x513 field vertices, so
            # the field sample IS the surface the player sees. (The collision mesh is a coarse
            # fallback - tracing it made the ground look 30-90 cm off and that was a measurement
            # artefact, see NEXT-SESSION 270.)
            field = surface_height(location.x, float(row["z"]))
            ground = field
            if ground is not None and ("grass" in stem or "baboo" in stem):
                # A clump's cards share one horizontal bottom edge and a culm's bottom is a closed
                # cap: both read as hovering when they sit exactly on the surface. Bury a little.
                ground -= 20.0 if "grass" in stem else 15.0
            if ground is None:
                ground = _snap_to_terrain(location.x, float(row["y"]), float(row["z"]))
            if ground is None:
                ground = _snap_to_ground(location.x, float(row["y"]), float(row["z"]))
            if ground is not None:
                location.z = ground - CONTACT_OFFSET_CM.get(stem, 0.0)
            sink = 0.0
            for hint, amount in SINK_CM_BY_HINT.items():
                if hint in stem:
                    sink = amount
                    break
            if sink:
                location.z -= sink
            # The table's y is the terrain height at that point and the model origin is the
            # placement point, exactly like the client. Any extra "contact offset" here lifts
            # bushes and trees by up to 85 cm and is what made them look floating, so none is
            # applied. See Docs/NEXT-SESSION.md section 190.
            scale = unreal.Vector(float(row["scale_x"]), float(row["scale_y"]), float(row["scale_z"]))
            if MIRROR_VEGETATION_X and any(hint in stem for hint in VEGETATION_HINTS):
                scale.x = -scale.x
            rotation = _object_rotation(row)
            rotation.yaw += PROP_YAW_FLIP
            if any(hint in stem for hint in VEGETATION_HINTS):
                rotation.yaw += VEGETATION_YAW_OFFSET
        except (KeyError, ValueError):
            continue

        if isinstance(mesh, unreal.SkeletalMesh):
            actor = subsystem.spawn_actor_from_class(unreal.SkeletalMeshActor, location,
                                                     rotation)
            if actor is None:
                continue
            component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
            if component is not None:
                component.set_skeletal_mesh_asset(mesh)
        else:
            actor = subsystem.spawn_actor_from_class(unreal.StaticMeshActor, location,
                                                     rotation)
            if actor is None:
                continue
            component = actor.get_component_by_class(unreal.StaticMeshComponent)
            if component is not None:
                component.set_static_mesh(mesh)
        actor.set_actor_label("MX_OBJ_%s_%03d" % (stem, index))
        actor.set_actor_scale3d(scale)
        if component is not None:
            parts, default_texture, foliage = detail.get(stem, ([], "", ""))
            lookup = detail.get(stem + ":slots", {})
            names = []
            for item in _mesh_material_slots(mesh):
                names.append(item)
            for slot in range(component.get_num_materials()):
                texture_name = ""
                if slot < len(names):
                    key = _normalise_slot(names[slot])
                    texture_name = lookup.get(key, "")
                if not texture_name:
                    part = parts[slot].lower() if slot < len(parts) else ""
                    texture_name = foliage if part and "bark" not in part and "root" not in part \
                        else default_texture
                material = _ensure_texture_material(texture_name, _category(stem))
                if material is not None:
                    component.set_material(slot, material)
        placed += 1

    log("objects: %d of %d placed (%d model types missing)"
        % (placed, len(rows), len(missing)))
    if missing:
        log("missing models: %s" % ", ".join(sorted(missing)))
    if deferred:
        log("deferred %d model(s) to the next rebuild: %s"
            % (len(deferred), ", ".join(sorted(deferred))))
    rebind_materials()
    if rough:
        log("[LingXuJie] %d props stand on uneven ground (spread > 30 cm)" % len(rough))
        for item in rough[:12]:
            log("    rough: %s at (%d,%d) spread %d cm" % item)

    # The glTF importer creates one material per primitive (map_17_greentree has 64 chunks, so 64
    # materials). Every slot is reassigned above, which leaves those unreferenced; deleting them
    # keeps the content browser from filling with hundreds of assets nobody uses.
    removed = 0
    for stem in meshes:
        folder = "%s/%s/Materials" % (ASSET_DIR, stem)
        for asset_path in unreal.EditorAssetLibrary.list_assets(
                folder, recursive=True, include_folder=False):
            if unreal.EditorAssetLibrary.delete_asset(asset_path):
                removed += 1
    log("objects: removed %d importer-generated materials" % removed)
    return placed
