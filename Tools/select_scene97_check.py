"""LXJ-527 / LXJ-529 / LXJ-530 / LXJ-535 / LXJ-537: verify the L_CharSelect map-97 scene (editor-side readback).

Run in the editor (loads L_CharSelect if needed):
    bash Tools/uepy.sh Tools/select_scene97_check.py
Expected: SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18
  objects=19/19 lights=none camera=SelectScene97Camera(PLAYER0) actors=38
"""

import base64
import hashlib
import json
import math
import os
import struct

import unreal

ROOT = "C:/Users/tk/Desktop/lingxujie"
ARCH_JSON = os.path.join(ROOT, "Assets", "Moxiang", "ue_import", "97_arch.json")
ARCH_COLORS_JSON = os.path.join(ROOT, "Assets", "Map", "scene97", "97_arch_colors.json")
ARCH_MASTER = "M_LZ_97_ARCH_Baked"
ARCH_GAIN = 1.0
CAMERA_LOCATION = (11800.0, -7400.0, 900.0)
CAMERA_TARGET = (11277.0, -12373.0, 900.0)
OBJECTS_JSON = os.path.join(ROOT, "Assets", "Map", "scene97", "97_objects_layout.json")
ANIM_JSON = os.path.join(ROOT, "Assets", "Map", "scene97", "97_anim_layout.json")
FIRE_GLTF = os.path.join(ROOT, "Assets", "Moxiang", "ue_import", "select_scene97", "fire.gltf")
ANIM_ROOT = "/Game/Moxiang/Skeletal/SelectScene97"
ANIM_MESH_PREFIX = "SK_LZ_97_OBJ_"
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
INVENTED_DAYLIGHT_LABELS = ("Sun", "SkyLight", "SkyAtmosphere", "HeightFog")
INVENTED_DAYLIGHT_CLASSES = ("DirectionalLight", "SkyLight", "SkyAtmosphere", "ExponentialHeightFog")
GAMMA_BYTE_EXPONENT = 1.0 / 2.2
LINEAR_DISPLAY_EXPONENT = 2.2
OBJ_BAKED_MASTER = "M_LZ_97_OBJ_Baked"
OBJ_BAKED_FACTOR = 1.0
OBJ_BAKED_FACTORS = {
    "dg_lamp04": 0.1255,
    "lamp_wood": 0.1255,
    "lamp_wood2": 0.1255,
    "titana_v3_c": 0.0425,
}
OBJ_BAKED_FACTOR_TOL = {"titana_v3_c": 1e-4}

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
ESM = unreal.EditorStaticMeshLibrary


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

# LXJ-535: coloured arch manifest + baked-light master material.
arch_colors = json.load(open(ARCH_COLORS_JSON, encoding="utf-8")) if \
    os.path.isfile(ARCH_COLORS_JSON) else {}
color_groups = {g["slug"]: g for g in arch_colors.get("groups", [])}
check(len(color_groups) == 18, "97_arch_colors.json groups=%d != 18" % len(color_groups))
check(arch_colors.get("totals", {}).get("vertices") == 10607,
      "97_arch_colors totals vertices=%s != 10607" % arch_colors.get("totals", {}).get("vertices"))
check(arch_colors.get("totals", {}).get("triangles") == 11059,
      "97_arch_colors totals triangles=%s != 11059"
      % arch_colors.get("totals", {}).get("triangles"))
for entry in groups:
    manifest_group = color_groups.get(entry["slug"])
    check(manifest_group is not None, "97_arch_colors.json missing group %s" % entry["slug"])
    if manifest_group is None:
        continue
    check(manifest_group["texture"] == entry["texture"],
          "group %s manifest texture=%s != %s"
          % (entry["slug"], manifest_group["texture"], entry["texture"]))
    check(manifest_group["vertices"] == entry["vertices"]
          and manifest_group["triangles"] == entry["triangles"],
          "group %s manifest counts %s/%s != %s/%s"
          % (entry["slug"], manifest_group["vertices"], manifest_group["triangles"],
             entry["vertices"], entry["triangles"]))
    gltf_path = os.path.join(ROOT, manifest_group["gltf"])
    check(os.path.isfile(gltf_path), "group %s glTF missing: %s" % (entry["slug"], gltf_path))
    if os.path.isfile(gltf_path):
        digest = hashlib.sha256(open(gltf_path, "rb").read()).hexdigest()
        check(digest == manifest_group["gltf_sha256"],
              "group %s glTF sha256 differs from manifest" % entry["slug"])

arch_master = EAL.load_asset("/Game/Moxiang/" + ARCH_MASTER)
check(isinstance(arch_master, unreal.Material), "arch master %s missing" % ARCH_MASTER)
if isinstance(arch_master, unreal.Material):
    check(arch_master.get_editor_property("shading_model") == unreal.MaterialShadingModel.MSM_UNLIT,
          "arch master shading_model != MSM_UNLIT")
    check(arch_master.get_editor_property("blend_mode") == unreal.BlendMode.BLEND_OPAQUE,
          "arch master blend_mode != BLEND_OPAQUE")
    check(bool(arch_master.get_editor_property("two_sided")), "arch master not two_sided")
    expressions = MEL.get_material_expressions(arch_master)
    classes = [e.get_class().get_name() for e in expressions]
    has_base = any(c == "MaterialExpressionTextureSampleParameter2D"
                   and str(e.get_editor_property("parameter_name")) == "BaseTex"
                   for c, e in zip(classes, expressions))
    has_vertex_color = any(c == "MaterialExpressionVertexColor" for c in classes)
    has_gain = False
    for c, e in zip(classes, expressions):
        if c == "MaterialExpressionScalarParameter" and \
                str(e.get_editor_property("parameter_name")) == "Gain":
            if abs(float(e.get_editor_property("default_value")) - ARCH_GAIN) <= 1e-4:
                has_gain = True
    check(has_base, "arch master missing BaseTex TextureSampleParameter2D")
    check(has_vertex_color, "arch master missing VertexColor expression")
    check(has_gain, "arch master missing ScalarParameter Gain=%.2f" % ARCH_GAIN)
    check(classes.count("MaterialExpressionMultiply") >= 2,
          "arch master needs two Multiply expressions (BaseTex*VertexColor*Gain)")
    check(classes.count("MaterialExpressionPower") >= 2,
          "arch master missing gamma-space Power nodes (LXJ-537)")
    check(classes.count("MaterialExpressionSaturate") >= 1,
          "arch master missing Saturate (LXJ-537)")
    exponents = [float(e.get_editor_property("const_exponent"))
                 for c, e in zip(classes, expressions) if c == "MaterialExpressionPower"]
    check(any(abs(x - GAMMA_BYTE_EXPONENT) <= 1e-3 for x in exponents),
          "arch master missing pow(1/2.2) node in %s" % exponents)
    check(any(abs(x - LINEAR_DISPLAY_EXPONENT) <= 1e-3 for x in exponents),
          "arch master missing pow(2.2) node in %s" % exponents)

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
settings = world.get_world_settings() if world else None
mode = settings.get_editor_property("default_game_mode") if settings else None
check(mode is not None and "/Script/LingXuJie.LXJSelectGameMode" in mode.get_path_name(),
      "default_game_mode=%s != LXJSelectGameMode" % (mode.get_path_name() if mode else None))

sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
actors = list(sub.get_all_level_actors())
by_label = {actor.get_actor_label(): actor for actor in actors}
check(len(actors) == 38, "actors=%d != 38" % len(actors))

for label in INVENTED_DAYLIGHT_LABELS:
    check(label not in by_label, "invented daylight actor present: %s" % label)
for actor in actors:
    class_name = actor.get_class().get_name()
    check(class_name not in INVENTED_DAYLIGHT_CLASSES,
          "light/sky/fog actor present: %s (%s)" % (actor.get_actor_label(), class_name))
camera = by_label.get(CAMERA_LABEL)
check(camera is not None and camera.get_class().get_name() == "CameraActor",
      "camera actor %s missing/not CameraActor" % CAMERA_LABEL)
if camera is not None:
    auto = camera.get_editor_property("auto_activate_for_player")
    check(auto == unreal.AutoReceiveInput.PLAYER0,
          "camera auto_activate_for_player=%s != PLAYER0" % auto)
    eye = camera.get_actor_location()
    check(abs(eye.x - CAMERA_LOCATION[0]) <= 1.0 and abs(eye.y - CAMERA_LOCATION[1]) <= 1.0
          and abs(eye.z - CAMERA_LOCATION[2]) <= 1.0,
          "camera location=(%.1f,%.1f,%.1f) != %s"
          % (eye.x, eye.y, eye.z, CAMERA_LOCATION))
    dx = CAMERA_TARGET[0] - CAMERA_LOCATION[0]
    dy = CAMERA_TARGET[1] - CAMERA_LOCATION[1]
    dz = CAMERA_TARGET[2] - CAMERA_LOCATION[2]
    horizontal = (dx * dx + dy * dy) ** 0.5
    want_yaw = math.degrees(math.atan2(dy, dx))
    want_pitch = math.degrees(math.atan2(dz, horizontal))
    cam_rot = camera.get_actor_rotation()
    yaw_delta = (cam_rot.yaw - want_yaw + 180.0) % 360.0 - 180.0
    check(abs(yaw_delta) <= 0.5 and abs(cam_rot.pitch - want_pitch) <= 0.5,
          "camera rotation yaw=%.2f pitch=%.2f != %.2f/%.2f"
          % (cam_rot.yaw, cam_rot.pitch, want_yaw, want_pitch))

arch_ok = 0
arch_tris_total = 0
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
    try:
        tris = int(mesh.get_num_triangles(0))
        verts = int(mesh.get_num_vertices(0))
    except Exception:  # noqa: BLE001
        tris = verts = -1
    check(tris == int(entry["triangles"]),
          "%s mesh triangles=%d != %d" % (label, tris, entry["triangles"]))
    check(verts > 0, "%s mesh has no vertices" % label)
    try:
        has_colors = bool(ESM.has_vertex_colors(mesh))
    except Exception:  # noqa: BLE001
        has_colors = False
    check(has_colors, "%s mesh has no vertex colours (COLOR_0)" % label)
    arch_tris_total += max(tris, 0)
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
        parent = material.get_editor_property("parent")
        parent_path = norm(parent.get_path_name()) if parent else "none"
        check(parent_path == "/Game/Moxiang/" + ARCH_MASTER,
              "%s MIC parent=%s != /Game/Moxiang/%s" % (label, parent_path, ARCH_MASTER))
    else:
        check(False, "%s material is not a MaterialInstanceConstant" % label)
    tex = EAL.load_asset("/Game/Moxiang/" + TEX_PREFIX + upper)
    check(isinstance(tex, unreal.Texture2D), "%s texture asset missing" % (TEX_PREFIX + upper))
    if isinstance(tex, unreal.Texture2D):
        check(bool(tex.get_editor_property("srgb")), "%s texture not sRGB" % (TEX_PREFIX + upper))
    arch_ok += 1
check(arch_tris_total == 11059, "arch mesh triangles total=%d != 11059" % arch_tris_total)

# LXJ-529: 4 object meshes + 6 textures/MICs + 19 placed objects (static bind pose).
layout = json.load(open(OBJECTS_JSON, encoding="utf-8"))
models = layout.get("models", {})
placements = layout.get("placements", [])
check(len(models) == 4, "97_objects_layout models=%d != 4" % len(models))
check(len(placements) == 19, "97_objects_layout placements=%d != 19" % len(placements))
check(len(layout.get("textures", [])) == 6, "97_objects_layout textures=%d != 6" % len(layout.get("textures", [])))
anim_layout = json.load(open(ANIM_JSON, encoding="utf-8"))
anim_models = anim_layout.get("models", {})
anim_rows = anim_layout.get("animated_placements", [])
anim_lines = {row["line"] for row in anim_rows}
static_by_line = {row["line"]: row for row in placements}
check(len(anim_models) == 2, "97_anim_layout models=%d != 2" % len(anim_models))
check(len(anim_rows) == 10, "97_anim_layout animated placements=%d != 10" % len(anim_rows))
check(len(anim_layout.get("static_placements", [])) == 9,
      "97_anim_layout static placements=%d != 9" % len(anim_layout.get("static_placements", [])))
check(set(anim_models) == {"star_001", "97_titan_mang"}, "97_anim_layout models=%s" % sorted(anim_models))


def anim_asset_paths(stem):
    gltf_stem = stem + "_anim"
    name = ANIM_MESH_PREFIX + gltf_stem.upper()
    folder = "%s/%s/%s/SkeletalMeshes" % (ANIM_ROOT, gltf_stem, gltf_stem)
    return ("%s/%s" % (folder, name), "%s/%s_Anim" % (folder, name))


def slot_key(text):
    return "".join(ch if ch.isalnum() else "_" for ch in str(text).lower())

obj_tex_ok = 0
ADDITIVE_STEMS = ("skull_flame01", "star_001")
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


additive_master = EAL.load_asset("/Game/Moxiang/" + OBJ_ADDITIVE_MASTER)
check(isinstance(additive_master, unreal.Material), "additive master %s missing" % OBJ_ADDITIVE_MASTER)
if isinstance(additive_master, unreal.Material):
    check(additive_master.get_editor_property("blend_mode") == unreal.BlendMode.BLEND_ADDITIVE,
          "additive master blend_mode != BLEND_ADDITIVE")
    check(additive_master.get_editor_property("shading_model") == unreal.MaterialShadingModel.MSM_UNLIT,
          "additive master shading_model != MSM_UNLIT")
    check(bool(additive_master.get_editor_property("two_sided")), "additive master not two_sided")

# LXJ-537: gamma-space baked object master (non-additive object textures; no scene lights).
baked_obj_master = EAL.load_asset("/Game/Moxiang/" + OBJ_BAKED_MASTER)
check(isinstance(baked_obj_master, unreal.Material), "baked object master %s missing" % OBJ_BAKED_MASTER)
if isinstance(baked_obj_master, unreal.Material):
    check(baked_obj_master.get_editor_property("shading_model") == unreal.MaterialShadingModel.MSM_UNLIT,
          "baked object master shading_model != MSM_UNLIT")
    check(baked_obj_master.get_editor_property("blend_mode") == unreal.BlendMode.BLEND_OPAQUE,
          "baked object master blend_mode != BLEND_OPAQUE")
    check(bool(baked_obj_master.get_editor_property("two_sided")),
          "baked object master not two_sided")
    expressions = MEL.get_material_expressions(baked_obj_master)
    classes = [e.get_class().get_name() for e in expressions]
    has_base = any(c == "MaterialExpressionTextureSampleParameter2D"
                   and str(e.get_editor_property("parameter_name")) == "BaseTex"
                   for c, e in zip(classes, expressions))
    has_factor = any(c == "MaterialExpressionScalarParameter"
                     and str(e.get_editor_property("parameter_name")) == "Factor"
                     and abs(float(e.get_editor_property("default_value")) - OBJ_BAKED_FACTOR) <= 1e-4
                     for c, e in zip(classes, expressions))
    check(has_base, "baked object master missing BaseTex TextureSampleParameter2D")
    check(has_factor, "baked object master missing ScalarParameter Factor=%.2f" % OBJ_BAKED_FACTOR)
    check(classes.count("MaterialExpressionPower") >= 2,
          "baked object master missing gamma-space Power nodes")
    check(classes.count("MaterialExpressionSaturate") >= 1,
          "baked object master missing Saturate")
    check(classes.count("MaterialExpressionMultiply") >= 1,
          "baked object master missing Multiply")
    exponents = [float(e.get_editor_property("const_exponent"))
                 for c, e in zip(classes, expressions) if c == "MaterialExpressionPower"]
    check(any(abs(x - GAMMA_BYTE_EXPONENT) <= 1e-3 for x in exponents),
          "baked object master missing pow(1/2.2) node in %s" % exponents)
    check(any(abs(x - LINEAR_DISPLAY_EXPONENT) <= 1e-3 for x in exponents),
          "baked object master missing pow(2.2) node in %s" % exponents)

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
        else:
            wanted_parent = "/Game/Moxiang/" + OBJ_BAKED_MASTER
            expected_factor = float(OBJ_BAKED_FACTORS.get(stem, OBJ_BAKED_FACTOR))
            tolerance = OBJ_BAKED_FACTOR_TOL.get(stem, 1e-4)
            factor = float(MEL.get_material_instance_scalar_parameter_value(mic, "Factor"))
            check(abs(factor - expected_factor) <= tolerance,
                  "object MIC %s Factor=%.5f != %.5f" % (mic_name, factor, expected_factor))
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

for stem in ("star_001", "titana_v3_c"):
    mic_name = OBJ_MAT_PREFIX + stem.upper()
    mic = EAL.load_asset("/Game/Moxiang/" + mic_name)
    usage = unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH
    check(isinstance(mic, unreal.MaterialInstanceConstant) and MEL.has_material_usage(mic, usage)
          and MEL.has_material_usage_override(mic, usage),
          "object MIC %s missing SkeletalMesh usage override" % mic_name)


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
    key = slot_key(slot_name)
    expected = by_name.get(key)
    if expected is None:
        for name_key, candidate in by_name.items():
            if slot_key(name_key) in key:
                expected = candidate
                break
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

anim_model_ok = 0
for stem in sorted(anim_models):
    model = models.get(stem, {})
    mesh_path, anim_path = anim_asset_paths(stem)
    mesh = EAL.load_asset(mesh_path)
    anim = EAL.load_asset(anim_path)
    check(isinstance(mesh, unreal.SkeletalMesh), "animated skeletal mesh missing: %s" % mesh_path)
    check(isinstance(anim, unreal.AnimSequence), "animated AnimSequence missing: %s" % anim_path)
    if isinstance(mesh, unreal.SkeletalMesh):
        skeleton = mesh.get_editor_property("skeleton")
        check(skeleton is not None, "%s animated skeletal mesh has no skeleton" % stem)
        slots = mesh.get_editor_property("materials")
        check(len(slots) >= 1, "%s animated skeletal mesh has no material slots" % stem)
        for index, slot in enumerate(slots):
            slot_name = str(slot.get_editor_property("material_slot_name"))
            material = slot.get_editor_property("material_interface")
            mat_path = norm(material.get_path_name()) if material else "none"
            expected, _ = expected_slot_mic(stem, model, slot_name, index, len(slots))
            check(expected is not None and mat_path == expected,
                  "%s animated slot %d %r material=%s != %s" % (
                      stem, index, slot_name, mat_path, expected))
    if isinstance(anim, unreal.AnimSequence):
        length = float(anim.get_editor_property("sequence_length"))
        wanted = float(anim_layout["models"][stem]["stats"]["duration_s"])
        check(abs(length - wanted) <= 0.01,
              "%s anim length %.4f != %.4f" % (stem, length, wanted))
    anim_model_ok += 1
check(anim_model_ok == 2, "animated model assets checked=%d != 2" % anim_model_ok)

obj_ok = 0
for row in placements:
    if row["line"] in anim_lines:
        continue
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

for row in anim_rows:
    line = row["line"]
    stem = row["model"]
    label = row["label"]
    static_row = static_by_line.get(line)
    check(static_row is not None, "animated placement line %d missing from 97_objects_layout" % line)
    if static_row is None:
        continue
    proposed = static_row["proposed"]
    actor = by_label.get(label)
    if actor is None or actor.get_class().get_name() != "SkeletalMeshActor":
        check(False, "%s actor missing/not SkeletalMeshActor" % label)
        continue
    comp = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    if comp is None:
        check(False, "%s has no SkeletalMeshComponent" % label)
        continue
    mesh_asset = comp.get_skeletal_mesh_asset()
    mesh_path = norm(mesh_asset.get_path_name()) if mesh_asset else "none"
    expected_mesh, expected_anim = anim_asset_paths(stem)
    check(mesh_path == expected_mesh, "%s skeletal mesh=%s != %s" % (label, mesh_path, expected_mesh))
    check(comp.get_editor_property("animation_mode") == unreal.AnimationMode.ANIMATION_SINGLE_NODE,
          "%s animation_mode=%s != ANIMATION_SINGLE_NODE" % (
              label, comp.get_editor_property("animation_mode")))
    data = comp.get_editor_property("animation_data")
    anim = data.get_editor_property("anim_to_play")
    anim_path = norm(anim.get_path_name()) if anim else "none"
    check(anim_path == expected_anim, "%s anim_to_play=%s != %s" % (label, anim_path, expected_anim))
    check(bool(data.get_editor_property("saved_looping")), "%s animation_data.saved_looping is False" % label)
    check(bool(data.get_editor_property("saved_playing")), "%s animation_data.saved_playing is False" % label)
    check(abs(float(data.get_editor_property("saved_play_rate")) - 1.0) <= 1e-4,
          "%s saved_play_rate=%s != 1.0" % (label, data.get_editor_property("saved_play_rate")))
    check(abs(float(data.get_editor_property("saved_position"))) <= 1e-4,
          "%s saved_position=%s != 0.0" % (label, data.get_editor_property("saved_position")))
    if isinstance(anim, unreal.AnimSequence):
        length = float(anim.get_editor_property("sequence_length"))
        wanted = float(anim_layout["models"][stem]["stats"]["duration_s"])
        check(abs(length - wanted) <= 0.01, "%s anim length %.4f != %.4f" % (label, length, wanted))
    model = models.get(stem, {})
    slots = mesh_asset.get_editor_property("materials") if isinstance(mesh_asset, unreal.SkeletalMesh) else []
    check(len(slots) >= 1, "%s skeletal mesh has no material slots" % label)
    for index in range(len(slots)):
        slot_name = str(slots[index].get_editor_property("material_slot_name"))
        material = slots[index].get_editor_property("material_interface")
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
    cast_shadow = bool(comp.get_editor_property("cast_shadow"))
    check(cast_shadow == bool(proposed["cast_shadow"]),
          "%s cast_shadow=%s != %s" % (label, cast_shadow, proposed["cast_shadow"]))
    obj_ok += 1

for label in by_label:
    check(not label.startswith("MX_AR_97"), "legacy actor present: %s" % label)
    check(label != "AR_97", "legacy actor present: AR_97")

if failures == 0:
    print("SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode "
          "arch=%d/18 objects=%d/19 lights=none camera=%s(PLAYER0) "
          "actors=%d" % (arch_ok, obj_ok, CAMERA_LABEL, len(actors)))
else:
    print("SELECT_SCENE97: FAIL failures=%d | %s" % (failures, " | ".join(notes[:20])))
