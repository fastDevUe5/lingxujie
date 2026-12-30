"""LXJ-696 read-back verification for the boss01 original-client sample.

Run headless with UnrealEditor-Cmd:

  UnrealEditor-Cmd.exe LingXuJie.uproject -run=pythonscript \
      -script=Tools/lxj696_verify.py -unattended -nop4 -nosplash -nullrhi -NoSound

It does not modify assets. It loads the dedicated map, inspects the saved
SkeletalMesh/AnimSequence/Texture2D/Material, and writes Saved/LXJ696/verify.json.
"""

import json
import os
import traceback

import unreal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "/Game/OriginalClient/Boss01"
LEVEL = "/Game/Maps/L_OriginalClientBoss01"
ACTOR_LABEL = "OriginBoss01"
MESH = "/Game/OriginalClient/Boss01/boss01_stand/SkeletalMeshes/Boss01"
ANIM = "/Game/OriginalClient/Boss01/boss01_stand/SkeletalMeshes/Boss01_Anim"
TEXTURE = "/Game/OriginalClient/Boss01/Textures/T_Boss01_Body"
MATERIAL = "/Game/OriginalClient/Boss01/Materials/M_Boss01"
OUT_DIR = os.path.join(ROOT, "Saved", "LXJ696")
OUT_JSON = os.path.join(OUT_DIR, "verify.json")
EXPECT_BONES = 66
EXPECT_SLOTS = 41


def log(text):
    unreal.log("[LingXuJie] LXJ696_VERIFY: %s" % text)


def record(data):
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)


def object_path(package_path):
    short = package_path.rsplit("/", 1)[-1]
    return "%s.%s" % (package_path, short)


def load_asset(package_path):
    asset = unreal.load_object(None, object_path(package_path))
    if asset is None:
        asset = unreal.EditorAssetLibrary.load_asset(package_path)
    if asset is None:
        raise RuntimeError("could not load asset %s" % package_path)
    return asset


def registry_counts(path):
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    counts = {}
    paths = []
    for item in registry.get_assets_by_path(path, recursive=True):
        class_name = str(item.asset_class_path.asset_name)
        counts[class_name] = counts.get(class_name, 0) + 1
        paths.append("%s|%s" % (class_name, item.package_name))
    return counts, sorted(paths)


def main():
    counts, paths = registry_counts(BASE)
    log("registry counts: %s" % counts)
    if counts.get("SkeletalMesh") != 1:
        raise RuntimeError("expected 1 SkeletalMesh, got %r" % counts.get("SkeletalMesh"))
    if counts.get("AnimSequence", 0) < 1:
        raise RuntimeError("no AnimSequence in registry")
    if counts.get("Texture2D", 0) < 1:
        raise RuntimeError("no Texture2D in registry")
    if counts.get("Material", 0) < 1:
        raise RuntimeError("no Material in registry")

    mesh = load_asset(MESH)
    anim = load_asset(ANIM)
    texture = load_asset(TEXTURE)
    material = load_asset(MATERIAL)
    if not isinstance(mesh, unreal.SkeletalMesh):
        raise RuntimeError("mesh is not SkeletalMesh: %s" % mesh.get_class().get_name())
    if not isinstance(anim, unreal.AnimSequence):
        raise RuntimeError("animation is not AnimSequence: %s" % anim.get_class().get_name())
    if not isinstance(texture, unreal.Texture2D):
        raise RuntimeError("texture is not Texture2D: %s" % texture.get_class().get_name())
    if not isinstance(material, unreal.Material):
        raise RuntimeError("material is not Material: %s" % material.get_class().get_name())

    skeleton = mesh.get_editor_property("skeleton")
    if skeleton is None:
        raise RuntimeError("mesh has no skeleton")
    bones = len(skeleton.get_editor_property("bone_tree"))
    slots = mesh.get_editor_property("materials")
    slot_names = [str(entry.get_editor_property("material_slot_name")) for entry in slots]
    slot_materials = [entry.get_editor_property("material_interface") for entry in slots]
    bound = sum(1 for item in slot_materials if item is not None and item.get_path_name() == material.get_path_name())
    log("mesh class=%s bones=%d slots=%d bound_to_M_Boss01=%d"
        % (mesh.get_class().get_name(), bones, len(slots), bound))
    if bones != EXPECT_BONES:
        raise RuntimeError("bone count %d != %d" % (bones, EXPECT_BONES))
    if len(slots) != EXPECT_SLOTS:
        raise RuntimeError("material slot count %d != %d" % (len(slots), EXPECT_SLOTS))
    if bound != len(slots):
        raise RuntimeError("only %d/%d slots bound to %s" % (bound, len(slots), MATERIAL))

    # nullrhi commandlets do not build material shaders, so GetUsedTextures can be empty.
    # Verify the saved graph instead: base-colour input must be a TextureSample holding
    # the original texture, and roughness must be connected as well.
    library = unreal.MaterialEditingLibrary
    base_node = library.get_material_property_input_node(
        material, unreal.MaterialProperty.MP_BASE_COLOR)
    rough_node = library.get_material_property_input_node(
        material, unreal.MaterialProperty.MP_ROUGHNESS)
    expression_count = library.get_num_material_expressions(material)
    base_texture = (base_node.get_editor_property("texture")
                    if isinstance(base_node, unreal.MaterialExpressionTextureSample) else None)
    log("material graph: expressions=%d base=%s texture=%s roughness=%s"
        % (expression_count,
           base_node.get_name() if base_node else None,
           base_texture.get_path_name() if base_texture else None,
           rough_node.get_name() if rough_node else None))
    if expression_count < 2 or base_node is None or rough_node is None:
        raise RuntimeError("%s is missing its base-colour or roughness graph" % MATERIAL)
    if base_texture is None or base_texture.get_path_name() != texture.get_path_name():
        raise RuntimeError("%s base colour is not wired to %s" % (MATERIAL, TEXTURE))

    sequence_length = float(anim.get_editor_property("sequence_length"))
    log("animation=%s length=%.3fs" % (anim.get_path_name(), sequence_length))
    if sequence_length <= 0.0:
        raise RuntimeError("animation has non-positive length")

    world = unreal.EditorLoadingAndSavingUtils.load_map(LEVEL)
    if world is None:
        raise RuntimeError("could not load map %s" % LEVEL)
    actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = list(actor_subsystem.get_all_level_actors())
    labels = sorted(str(actor.get_actor_label()) for actor in actors)
    log("map actors: %s" % labels)
    target = None
    camera = None
    for actor in actors:
        label = str(actor.get_actor_label())
        if label == ACTOR_LABEL:
            target = actor
        elif label == "OriginalClientCamera":
            camera = actor
    if target is None:
        raise RuntimeError("map has no actor labelled %s" % ACTOR_LABEL)
    if camera is None:
        raise RuntimeError("map has no OriginalClientCamera")

    component = target.get_component_by_class(unreal.SkeletalMeshComponent)
    if component is None:
        raise RuntimeError("actor has no SkeletalMeshComponent")
    component_mesh = component.get_editor_property("skeletal_mesh_asset")
    if component_mesh is None or component_mesh.get_path_name() != mesh.get_path_name():
        raise RuntimeError("component mesh is not %s" % MESH)
    animation_mode = component.get_editor_property("animation_mode")
    anim_data = component.get_editor_property("animation_data")
    anim_to_play = anim_data.get_editor_property("anim_to_play") if anim_data is not None else None
    log("actor component: mesh=%s mode=%s anim_to_play=%s"
        % (component_mesh.get_name(), animation_mode, anim_to_play))
    if anim_to_play is None or anim_to_play.get_path_name() != anim.get_path_name():
        raise RuntimeError("component AnimToPlay is not %s" % ANIM)
    if animation_mode != unreal.AnimationMode.ANIMATION_SINGLE_NODE:
        raise RuntimeError("component animation mode is not single node: %s" % animation_mode)
    overrides = component.get_editor_property("override_materials")
    if len(overrides) != 0:
        raise RuntimeError("component has unexpected material overrides: %r" % overrides)

    location = target.get_actor_location()
    bounds_origin, bounds_extent = target.get_actor_bounds(False)
    camera_location = camera.get_actor_location()
    data = {
        "status": "pass",
        "registry_counts": counts,
        "registry_paths": paths,
        "mesh": mesh.get_path_name(),
        "skeleton": skeleton.get_path_name(),
        "bones": bones,
        "slots": len(slots),
        "slot_names": slot_names,
        "bound_to_M_Boss01": bound,
        "material": material.get_path_name(),
        "material_expression_count": expression_count,
        "material_base_node": base_node.get_path_name(),
        "material_base_texture": base_texture.get_path_name(),
        "material_roughness_node": rough_node.get_path_name(),
        "texture": texture.get_path_name(),
        "anim": anim.get_path_name(),
        "anim_length_s": sequence_length,
        "level": LEVEL,
        "actor": ACTOR_LABEL,
        "actor_location": [location.x, location.y, location.z],
        "actor_bounds_origin": [bounds_origin.x, bounds_origin.y, bounds_origin.z],
        "actor_bounds_extent": [bounds_extent.x, bounds_extent.y, bounds_extent.z],
        "camera_location": [camera_location.x, camera_location.y, camera_location.z],
        "component_mesh": component_mesh.get_path_name(),
        "animation_mode": str(animation_mode),
        "animation_data_anim_to_play": anim_to_play.get_path_name(),
        "actor_labels": labels,
    }
    record(data)
    log("PASS bones=%d slots=%d anims=1 textures=%d materials=%d actor=%s"
        % (bones, len(slots), counts.get("Texture2D", 0), counts.get("Material", 0), ACTOR_LABEL))


try:
    main()
except Exception as error:  # noqa: BLE001
    log("FAIL: %r" % error)
    log(traceback.format_exc())
    record({"status": "fail", "error": str(error)})
    raise
