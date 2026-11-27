"""Place the map's own object layer: bamboo, grass, bushes, trees, and later fire and smoke.

The city arrives as static geometry grouped by texture; the map's *objects* are separate .mod
models placed one by one (137 on map 17). Without them Lanzhou reads as bare walls: the client's
own screenshot is a green street lined with bamboo and trees, ours had none.

Positions come from `map_objects.csv` (map_id, model, x, y, z, scale). The table's y is the world
height - it matches the heightfield to a centimetre - and the engine's Y is the negated map z,
the same convention the city meshes and lights use.

Materials are flat colours for now. The models carry their own material blocks and textures, but
mapping those is a separate task; colour per category is enough to judge density and silhouette.
"""

import csv
import os

import unreal

STUDY = "C:/Users/tk/Desktop/moxiang-study"
IMPORT_DIR = "C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/objects"
ASSET_DIR = "/Game/Moxiang/Props"
MATERIAL_DIR = "/Game/Moxiang/Props/Materials"

# Flat stand-in colours until the object textures are mapped.
CATEGORY_COLOUR = {
    "baboo": (0.33, 0.52, 0.18),
    "grass": (0.40, 0.58, 0.20),
    "bush": (0.24, 0.42, 0.16),
    "tree": (0.28, 0.46, 0.18),
    "green": (0.20, 0.44, 0.14),
    "red": (0.55, 0.24, 0.12),
    "default": (0.45, 0.45, 0.45),
}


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


def _ensure_material(stem):
    category = _category(stem)
    name = "M_Veg_" + category
    path = MATERIAL_DIR + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.EditorAssetLibrary.load_asset(path)

    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(name, MATERIAL_DIR, unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        return None
    library = unreal.MaterialEditingLibrary
    colour = CATEGORY_COLOUR.get(category, CATEGORY_COLOUR["default"])
    base = library.create_material_expression(material, unreal.MaterialExpressionConstant3Vector, -400, 0)
    base.set_editor_property("constant", unreal.LinearColor(colour[0], colour[1], colour[2], 1.0))
    library.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    roughness = library.create_material_expression(material, unreal.MaterialExpressionConstant, -400, 200)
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


def _ensure_mesh(stem):
    mesh = _find_mesh(stem)
    if mesh is not None:
        return mesh

    source = os.path.join(IMPORT_DIR, stem + ".gltf")
    if not os.path.exists(source):
        return None
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", source)
    task.set_editor_property("destination_path", ASSET_DIR)
    task.set_editor_property("destination_name", stem)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    task.set_editor_property("replace_existing", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return _find_mesh(stem)


def place_all():
    path = os.path.join(STUDY, "tables", "map_objects.csv")
    if not os.path.exists(path):
        log("no object table")
        return 0

    rows = []
    with open(path, encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            if row.get("map_id") != "17":
                continue
            rows.append(row)

    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    meshes = {}
    materials = {}
    placed = 0
    missing = set()
    for index, row in enumerate(rows):
        stem = os.path.splitext(row["model"])[0].lower()
        if stem not in meshes:
            meshes[stem] = _ensure_mesh(stem)
            materials[stem] = _ensure_material(stem)
        mesh = meshes[stem]
        if mesh is None:
            missing.add(stem)
            continue
        try:
            location = unreal.Vector(float(row["x"]), -float(row["z"]), float(row["y"]))
            scale = unreal.Vector(float(row["scale_x"]), float(row["scale_y"]), float(row["scale_z"]))
        except (KeyError, ValueError):
            continue

        if isinstance(mesh, unreal.SkeletalMesh):
            actor = subsystem.spawn_actor_from_class(unreal.SkeletalMeshActor, location,
                                                     unreal.Rotator(0.0, 0.0, 0.0))
            if actor is None:
                continue
            component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
            if component is not None:
                component.set_skeletal_mesh_asset(mesh)
        else:
            actor = subsystem.spawn_actor_from_class(unreal.StaticMeshActor, location,
                                                     unreal.Rotator(0.0, 0.0, 0.0))
            if actor is None:
                continue
            component = actor.get_component_by_class(unreal.StaticMeshComponent)
            if component is not None:
                component.set_static_mesh(mesh)
        actor.set_actor_label("MX_OBJ_%s_%03d" % (stem, index))
        actor.set_actor_scale3d(scale)
        material = materials.get(stem)
        if material is not None and component is not None:
            for slot in range(component.get_num_materials()):
                component.set_material(slot, material)
        placed += 1

    log("objects: %d of %d placed (%d model types missing)"
        % (placed, len(rows), len(missing)))
    if missing:
        log("missing models: %s" % ", ".join(sorted(missing)))
    return placed
