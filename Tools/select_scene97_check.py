"""LXJ-527 / LXJ-529 / LXJ-530: verify the L_CharSelect map-97 scene (editor-side readback).

Run in the editor (loads L_CharSelect if needed):
    bash Tools/uepy.sh Tools/select_scene97_check.py
Expected: SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18
  objects=19/19 lights=Sun,SkyLight,SkyAtmosphere,HeightFog camera=SelectScene97Camera(PLAYER0)
  actors=42
"""

import base64
import json
import os
import struct

import unreal

ROOT = "C:/Users/tk/Desktop/lingxujie"
ARCH_JSON = os.path.join(ROOT, "Assets", "Moxiang", "ue_import", "97_arch.json")
OBJECTS_JSON = os.path.join(ROOT, "Assets", "Map", "scene97", "97_objects_layout.json")
FIRE_GLTF = os.path.join(ROOT, "Assets", "Moxiang", "ue_import", "select_scene97", "fire.gltf")
LEVEL = "/Game/Maps/L_CharSelect"
MESH_PREFIX = "SM_LZ_97_ARCH_"
TEX_PREFIX = "T_LZ_97_ARCH_"
MAT_PREFIX = "M_LZ_97_ARCH_"
LABEL_PREFIX = "MX_LZ_97_ARCH_"
OBJ_MESH_PREFIX = "SM_LZ_97_OBJ_"
OBJ_TEX_PREFIX = "T_LZ_97_OBJ_"
OBJ_MAT_PREFIX = "M_LZ_97_OBJ_"
OBJ_LABEL_PREFIX = "MX_LZ_97_OBJ_"
CAMERA_LABEL = "SelectScene97Camera"
EXPECTED_LIGHTS = ("Sun", "SkyLight", "SkyAtmosphere", "HeightFog")

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary


def norm(value):
    text = str(value)
    if "." in text.rsplit("/", 1)[-1]:
        return text.rsplit(".", 1)[0]
    return text


levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
loaded = levels.load_level(LEVEL)
failures = 0
notes = []


def check(condition, message):
    global failures
    if not condition:
        failures += 1
        notes.append("FAIL " + message)


groups = json.load(open(ARCH_JSON, encoding="utf-8")).get("groups", [])
check(loaded, "could not load %s" % LEVEL)
check(len(groups) == 18, "97_arch.json groups=%d != 18" % len(groups))

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
settings = world.get_world_settings() if world else None
mode = settings.get_editor_property("default_game_mode") if settings else None
check(mode is not None and "/Script/LingXuJie.LXJSelectGameMode" in mode.get_path_name(),
      "default_game_mode=%s != LXJSelectGameMode" % (mode.get_path_name() if mode else None))

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = list(sub.get_all_level_actors())
by_label = {actor.get_actor_label(): actor for actor in actors}
check(len(actors) == 42, "actors=%d != 42" % len(actors))

for label in EXPECTED_LIGHTS:
    check(label in by_label, "light actor missing: %s" % label)
camera = by_label.get(CAMERA_LABEL)
check(camera is not None and camera.get_class().get_name() == "CameraActor",
      "camera actor %s missing/not CameraActor" % CAMERA_LABEL)
if camera is not None:
    auto = camera.get_editor_property("auto_activate_for_player")
    check(auto == unreal.AutoReceiveInput.PLAYER0,
          "camera auto_activate_for_player=%s != PLAYER0" % auto)

arch_ok = 0
detail = []
for entry in groups:
    slug = entry["slug"]
    upper = slug.upper()
    label = LABEL_PREFIX + upper
    actor = by_label.get(label)
    if actor is None or actor.get_class().get_name() != "StaticMeshActor":
        check(False, "%s actor missing/not StaticMeshActor" % label)
        continue
    comp = actor.get_component_by_class(unreal.StaticMeshComponent)
    mesh = comp.get_editor_property("static_mesh") if comp else None
    if mesh is None:
        check(False, "%s has no static mesh" % label)
        continue
    mesh_path = norm(mesh.get_path_name())
    check(mesh_path == "/Game/Moxiang/" + MESH_PREFIX + upper,
          "%s mesh=%s != %s%s" % (label, mesh_path, "/Game/Moxiang/", MESH_PREFIX + upper))
    bounds = mesh.get_bounds()
    extents = (bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z)
    check(max(extents) > 0 and min(extents) >= 0, "%s mesh bounds empty" % label)
    slots = mesh.get_editor_property("static_materials")
    check(len(slots) >= 1, "%s has no material slots" % label)
    # bm.place assigns the MIC as the component's material slot override, not the asset default.
    material = comp.get_material(0) if comp else None
    mat_path = norm(material.get_path_name()) if material else "none"
    check(mat_path == "/Game/Moxiang/" + MAT_PREFIX + upper,
          "%s material=%s != %s%s" % (label, mat_path, "/Game/Moxiang/", MAT_PREFIX + upper))
    if isinstance(material, unreal.MaterialInstanceConstant):
        base = MEL.get_material_instance_texture_parameter_value(material, "BaseTex")
        base_path = norm(base.get_path_name()) if base else "none"
        check(base_path == "/Game/Moxiang/" + TEX_PREFIX + upper,
              "%s BaseTex=%s != %s%s" % (label, base_path, "/Game/Moxiang/", TEX_PREFIX + upper))
    else:
        check(False, "%s material is not a MaterialInstanceConstant" % label)
    tex = EAL.load_asset("/Game/Moxiang/" + TEX_PREFIX + upper)
    check(isinstance(tex, unreal.Texture2D), "%s texture asset missing" % (TEX_PREFIX + upper))
    if isinstance(tex, unreal.Texture2D):
        check(bool(tex.get_editor_property("srgb")), "%s texture not sRGB" % (TEX_PREFIX + upper))
    arch_ok += 1

# LXJ-529: 4 object meshes + 6 textures/MICs + 19 placed objects (static bind pose).
layout = json.load(open(OBJECTS_JSON, encoding="utf-8"))
models = layout.get("models", {})
placements = layout.get("placements", [])
check(len(models) == 4, "97_objects_layout models=%d != 4" % len(models))
check(len(placements) == 19, "97_objects_layout placements=%d != 19" % len(placements))
check(len(layout.get("textures", [])) == 6, "97_objects_layout textures=%d != 6" % len(layout.get("textures", [])))

obj_tex_ok = 0
ADDITIVE_STEMS = ("skull_flame01", "star_001")
MASTER_OPAQUE = "M_Moxiang_Building"
MASTER_MASKED = "M_Moxiang_Building_Masked"
OBJ_ADDITIVE_MASTER = "M_LZ_97_OBJ_Additive"
OBJ_FIRE_MASTER = "M_LZ_97_OBJ_FireCard"
OBJ_FIRE_MIC = "M_LZ_97_OBJ_FIRE"


def fire_uv_bounds():
    """Independent read of fire.gltf TEXCOORD_0 min/max for the skull_flame01 primitive."""
    data = json.load(open(FIRE_GLTF, encoding="utf-8"))
    blob = base64.b64decode(data["buffers"][0]["uri"].split(",", 1)[1])
    us = []
    vs = []
    for mesh in data.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            mat_index = primitive.get("material")
            mat_name = data["materials"][mat_index]["name"] if mat_index is not None else ""
            if mat_name.lower() != "skull_flame01":
                continue
            accessor_index = primitive.get("attributes", {}).get("TEXCOORD_0")
            if accessor_index is None:
                continue
            accessor = data["accessors"][accessor_index]
            view = data["bufferViews"][accessor["bufferView"]]
            offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
            stride = view.get("byteStride", 8)
            for item in range(accessor["count"]):
                u, v = struct.unpack_from("<2f", blob, offset + item * stride)
                us.append(u)
                vs.append(v)
    if not us:
        raise RuntimeError("no skull_flame01 UVs in %s" % FIRE_GLTF)
    return min(us), min(vs), max(us), max(vs)


masked_by_stem = {}
for model in models.values():
    for entry in model.get("materials", []):
        key = entry["texture_stem"].lower()
        masked_by_stem[key] = masked_by_stem.get(key, False) or bool(entry.get("masked"))
additive_master = EAL.load_asset("/Game/Moxiang/" + OBJ_ADDITIVE_MASTER)
check(isinstance(additive_master, unreal.Material), "additive master %s missing" % OBJ_ADDITIVE_MASTER)
if isinstance(additive_master, unreal.Material):
    check(additive_master.get_editor_property("blend_mode") == unreal.BlendMode.BLEND_ADDITIVE,
          "additive master blend_mode != BLEND_ADDITIVE")
    check(additive_master.get_editor_property("shading_model") == unreal.MaterialShadingModel.MSM_UNLIT,
          "additive master shading_model != MSM_UNLIT")
    check(bool(additive_master.get_editor_property("two_sided")), "additive master not two_sided")

fire_master = EAL.load_asset("/Game/Moxiang/" + OBJ_FIRE_MASTER)
check(isinstance(fire_master, unreal.Material), "fire master %s missing" % OBJ_FIRE_MASTER)
if isinstance(fire_master, unreal.Material):
    check(fire_master.get_editor_property("blend_mode") == unreal.BlendMode.BLEND_ADDITIVE,
          "fire master blend_mode != BLEND_ADDITIVE")
    check(fire_master.get_editor_property("shading_model") == unreal.MaterialShadingModel.MSM_UNLIT,
          "fire master shading_model != MSM_UNLIT")
    check(bool(fire_master.get_editor_property("two_sided")), "fire master not two_sided")
    check(bool(fire_master.get_editor_property("disable_depth_test")), "fire master disable_depth_test is False")
    expressions = MEL.get_material_expressions(fire_master)
    check(len(expressions) >= 20, "fire master expressions=%d < 20" % len(expressions))
    has_phase = False
    const2 = []
    for expression in expressions:
        class_name = expression.get_class().get_name()
        if class_name == "MaterialExpressionScalarParameter":
            if str(expression.get_editor_property("parameter_name")) == "Phase":
                has_phase = True
        if class_name == "MaterialExpressionConstant2Vector":
            const2.append((float(expression.get_editor_property("r")),
                           float(expression.get_editor_property("g"))))
    check(has_phase, "fire master missing ScalarParameter Phase")
    uv_min_u, uv_min_v, uv_max_u, uv_max_v = fire_uv_bounds()
    wanted_consts = ((uv_min_u, uv_min_v), (uv_max_u - uv_min_u, uv_max_v - uv_min_v))
    for wanted_u, wanted_v in wanted_consts:
        found = any(abs(a - wanted_u) <= 1e-4 and abs(b - wanted_v) <= 1e-4 for a, b in const2)
        check(found, "fire master missing UV constant (%.6f, %.6f) in %s" % (wanted_u, wanted_v, const2))

for entry in layout.get("textures", []):
    upper = entry["name"].upper()
    stem = entry["name"].lower()
    tex_name = OBJ_TEX_PREFIX + upper
    tex = EAL.load_asset("/Game/Moxiang/" + tex_name)
    check(isinstance(tex, unreal.Texture2D), "object texture %s missing" % tex_name)
    if isinstance(tex, unreal.Texture2D):
        check(bool(tex.get_editor_property("srgb")), "object texture %s not sRGB" % tex_name)
    mic_name = OBJ_MAT_PREFIX + upper
    mic = EAL.load_asset("/Game/Moxiang/" + mic_name)
    check(isinstance(mic, unreal.MaterialInstanceConstant), "object MIC %s missing" % mic_name)
    if isinstance(mic, unreal.MaterialInstanceConstant):
        base = MEL.get_material_instance_texture_parameter_value(mic, "BaseTex")
        base_path = norm(base.get_path_name()) if base else "none"
        check(base_path == "/Game/Moxiang/" + tex_name,
              "object MIC %s BaseTex=%s != %s" % (mic_name, base_path, tex_name))
        parent = mic.get_editor_property("parent")
        parent_path = norm(parent.get_path_name()) if parent else "none"
        if stem in ADDITIVE_STEMS:
            wanted_parent = "/Game/Moxiang/" + OBJ_ADDITIVE_MASTER
        elif masked_by_stem.get(stem):
            wanted_parent = "/Game/Moxiang/" + MASTER_MASKED
        else:
            wanted_parent = "/Game/Moxiang/" + MASTER_OPAQUE
        check(parent_path == wanted_parent,
              "object MIC %s parent=%s != %s" % (mic_name, parent_path, wanted_parent))
    if stem == "skull_flame01":
        fire_mic = EAL.load_asset("/Game/Moxiang/" + OBJ_FIRE_MIC)
        check(isinstance(fire_mic, unreal.MaterialInstanceConstant), "fire MIC %s missing" % OBJ_FIRE_MIC)
        if isinstance(fire_mic, unreal.MaterialInstanceConstant):
            base = MEL.get_material_instance_texture_parameter_value(fire_mic, "BaseTex")
            base_path = norm(base.get_path_name()) if base else "none"
            check(base_path == "/Game/Moxiang/" + tex_name,
                  "fire MIC BaseTex=%s != %s" % (base_path, tex_name))
            parent = fire_mic.get_editor_property("parent")
            parent_path = norm(parent.get_path_name()) if parent else "none"
            check(parent_path == "/Game/Moxiang/" + OBJ_FIRE_MASTER,
                  "fire MIC parent=%s != /Game/Moxiang/%s" % (parent_path, OBJ_FIRE_MASTER))
    obj_tex_ok += 1


def expected_slot_mic(stem, model, slot_name, index, slot_count):
    materials = model["materials"]
    ordered = []
    for entry in materials:
        if stem == "fire" and entry["texture_stem"].lower() == "skull_flame01":
            ordered.append("/Game/Moxiang/" + OBJ_FIRE_MIC)
        else:
            ordered.append("/Game/Moxiang/" + OBJ_MAT_PREFIX + entry["texture_stem"].upper())
    by_name = {entry["texture_stem"].lower(): ordered[position]
               for position, entry in enumerate(materials)}
    expected = by_name.get(slot_name.lower())
    if expected is None and len(ordered) == slot_count:
        expected = ordered[index]
    if expected is None and len(ordered) == 1:
        expected = ordered[0]
    return expected, ordered


obj_mesh_ok = 0
for stem in sorted(models):
    model = models[stem]
    upper = stem.upper()
    mesh_name = OBJ_MESH_PREFIX + upper
    mesh = EAL.load_asset("/Game/Moxiang/" + mesh_name)
    check(isinstance(mesh, unreal.StaticMesh), "object mesh %s missing" % mesh_name)
    if not isinstance(mesh, unreal.StaticMesh):
        continue
    bounds = mesh.get_bounds()
    extents = (bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z)
    check(max(extents) > 0 and min(extents) >= 0, "object mesh %s bounds empty" % mesh_name)
    slots = mesh.get_editor_property("static_materials")
    check(len(slots) >= 1, "object mesh %s has no material slots" % mesh_name)
    for index, slot in enumerate(slots):
        slot_name = str(slot.get_editor_property("material_slot_name"))
        material = slot.get_editor_property("material_interface")
        mat_path = norm(material.get_path_name()) if material else "none"
        expected, _ = expected_slot_mic(stem, model, slot_name, index, len(slots))
        check(expected is not None and mat_path == expected,
              "%s slot %d %r material=%s != %s" % (mesh_name, index, slot_name, mat_path, expected))
    obj_mesh_ok += 1

obj_ok = 0
for row in placements:
    stem = row["model"]
    upper = stem.upper()
    proposed = row["proposed"]
    label = "%s%s_L%d" % (OBJ_LABEL_PREFIX, upper, row["line"])
    actor = by_label.get(label)
    if actor is None or actor.get_class().get_name() != "StaticMeshActor":
        check(False, "%s actor missing/not StaticMeshActor" % label)
        continue
    comp = actor.get_component_by_class(unreal.StaticMeshComponent)
    mesh = comp.get_editor_property("static_mesh") if comp else None
    if mesh is None:
        check(False, "%s has no static mesh" % label)
        continue
    mesh_path = norm(mesh.get_path_name())
    check(mesh_path == "/Game/Moxiang/" + OBJ_MESH_PREFIX + upper,
          "%s mesh=%s != %s%s" % (label, mesh_path, "/Game/Moxiang/", OBJ_MESH_PREFIX + upper))
    model = models.get(stem, {})
    slots = mesh.get_editor_property("static_materials")
    for index in range(len(slots)):
        slot_name = str(slots[index].get_editor_property("material_slot_name"))
        material = comp.get_material(index) if comp else None
        mat_path = norm(material.get_path_name()) if material else "none"
        expected, _ = expected_slot_mic(stem, model, slot_name, index, len(slots))
        check(expected is not None and mat_path == expected,
              "%s slot %d %r material=%s != %s" % (label, index, slot_name, mat_path, expected))
    location = actor.get_actor_location()
    wanted = proposed["ue_location"]
    check(abs(location.x - wanted[0]) <= 0.01 and abs(location.y - wanted[1]) <= 0.01
          and abs(location.z - wanted[2]) <= 0.01,
          "%s location=(%.4f,%.4f,%.4f) != %s" % (label, location.x, location.y, location.z, wanted))
    scale = actor.get_actor_scale3d()
    wanted_scale = proposed["ue_scale"]
    check(abs(scale.x - wanted_scale[0]) <= 0.001 and abs(scale.y - wanted_scale[1]) <= 0.001
          and abs(scale.z - wanted_scale[2]) <= 0.001,
          "%s scale=(%.5f,%.5f,%.5f) != %s" % (label, scale.x, scale.y, scale.z, wanted_scale))
    rotation = actor.get_actor_rotation()
    yaw_delta = (rotation.yaw - float(proposed["ue_yaw_deg"]) + 180.0) % 360.0 - 180.0
    check(abs(yaw_delta) <= 0.1, "%s yaw=%.3f != %.3f" % (label, rotation.yaw, proposed["ue_yaw_deg"]))
    cast_shadow = bool(comp.get_editor_property("cast_shadow")) if comp else None
    check(cast_shadow == bool(proposed["cast_shadow"]),
          "%s cast_shadow=%s != %s" % (label, cast_shadow, proposed["cast_shadow"]))
    obj_ok += 1

for label in by_label:
    check(not label.startswith("MX_AR_97"), "legacy actor present: %s" % label)
    check(label != "AR_97", "legacy actor present: AR_97")

if failures == 0:
    print("SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode "
          "arch=%d/18 objects=%d/19 lights=Sun,SkyLight,SkyAtmosphere,HeightFog camera=%s(PLAYER0) "
          "actors=%d" % (arch_ok, obj_ok, CAMERA_LABEL, len(actors)))
else:
    print("SELECT_SCENE97: FAIL failures=%d | %s" % (failures, " | ".join(notes[:20])))
