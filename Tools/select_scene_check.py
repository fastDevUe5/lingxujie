"""Read back L_CharSelect after LXJ-540: fixed client map-103 inn scene + SelectSceneCamera.

Run inside the editor with PIE stopped:
    bash Tools/uepy.sh Tools/select_scene_check.py
Expected: SELECT_SCENE: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=20/20
          props=36/36 lights=4 camera=SelectSceneCamera(PLAYER0) actors=62

Checks:
  * all 20 arch actors from Assets/Moxiang/ue_import/103_arch.json exist;
  * terrain actor + ground material/textures; 4 daylight actors (Sun/SkyLight/SkyAtmosphere/HeightFog);
  * the 36 placements from Saved/CharMakeProps/plan.json match label, mesh asset, location, rotation,
    scale, cast_shadow and the animation data of the 11 animated props; no extra prop actor;
  * every prop mesh asset has its material slots bound to the planned M_LZ_103_PROP_* MICs;
  * SelectSceneCamera exists at CAMERA_EYE looking at CAMERA_TARGET, HFOV 44.84 MaintainXFOV
    (LXJ-784 true-camera fit), PLAYER0 auto-activate,
    with the six LXJ-776 pipeline-identity post-process switches (tone curve / expand gamut /
    blue correction / auto exposure bias / bloom / vignette = 0, INFO pp=6/6);
  * default game mode LXJSelectGameMode; no creation preview actors and no old 97 scene actors;
  * actor count equals 20 arch + 36 props + terrain + 4 lights + camera.
"""
import json
import os

import unreal

PROJECT = os.path.normpath(str(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())))
LEVEL = "/Game/Maps/L_CharSelect"
MANIFEST = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "103_arch.json")
PLAN = os.path.join(PROJECT, "Saved", "CharMakeProps", "plan.json")
ANIM_PLAN = os.path.join(PROJECT, "Saved", "CharMakePropAnim", "plan.json")
ANIM_ROOT = "/Game/Moxiang/Skeletal/CharMakeProps"
ANIM_MESH_PREFIX = "SK_LZ_103_PROP_"
TERRAIN = "MX_LZ_103_TERRAIN"
PROP_PREFIX = "MX_LZ_103_PROP_"
GROUND_MATERIAL = "/Game/Moxiang/M_LZ_103_GroundTile"
GROUND_TEXTURES = {
    "index": "/Game/Moxiang/T_LZ_103_GroundIndex",
    "atlas": "/Game/Moxiang/T_LZ_103_GroundAtlas",
    "macro": "/Game/Moxiang/T_LZ_103_GroundMacro",
    "shade": "/Game/Moxiang/T_LZ_103_GroundShade",
}
CAMERA_LABEL = "SelectSceneCamera"
# LXJ-589: high oblique shot of the left inn room (floor00), fit to owner screenshot 05
# (Saved/scratch/lxj589_cam/W1_x1920_y1013_z420_yawm70p2_pm20p4_vis.png).
# LXJ-784: re-solved against the 2026 baseline orig5_1440x900.png via SIFT + 103-geometry PnP
# (315/512 inliers, median ~0.4-1 px): eye (1857.5,-935.3,359.9), yaw -68.33, pitch -15.00,
# horizontal FOV 44.84 (vertical 28.92) pinned with MaintainXFOV.
CAMERA_EYE = (1857.5, -935.3, 359.9)
CAMERA_TARGET = (2214.2, -1833.0, 101.1)
CAMERA_FOV = 44.84
EXPECTED_LIGHTS = {
    "Sun": "DirectionalLight",
    "SkyLight": "SkyLight",
    "SkyAtmosphere": "SkyAtmosphere",
    "HeightFog": "ExponentialHeightFog",
}
FORBIDDEN_LABELS = ("MX_CREATION_PREVIEW", "MX_CREATION_PREVIEW_SWORD",
                    "MX_CREATION_PREVIEW_HAIR", "MX_CREATION_PREVIEW_FACE",
                    "MX_CREATION_CHARACTER")


def ground_texture_problems(texture, key):
    problems = []
    if texture is None or not isinstance(texture, unreal.Texture2D):
        return ["texture %s missing/not Texture2D" % key]
    specs = {
        "index": (False, unreal.TextureFilter.TF_NEAREST, unreal.TextureCompressionSettings.TC_HDR,
                  unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS),
        "atlas": (True, unreal.TextureFilter.TF_DEFAULT, unreal.TextureCompressionSettings.TC_DEFAULT,
                  unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE),
        "macro": (True, unreal.TextureFilter.TF_DEFAULT, unreal.TextureCompressionSettings.TC_DEFAULT,
                  unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE),
        "shade": (False, unreal.TextureFilter.TF_DEFAULT, unreal.TextureCompressionSettings.TC_HDR,
                  unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS),
    }[key]
    actual = (bool(texture.get_editor_property("srgb")), texture.get_editor_property("filter"),
              texture.get_editor_property("compression_settings"),
              texture.get_editor_property("mip_gen_settings"))
    if actual != specs:
        problems.append("texture %s options %s != %s" % (key, actual, specs))
    return problems


def material_texture_refs(material):
    refs = set()
    try:
        expressions = unreal.MaterialEditingLibrary.get_material_expressions(material)
    except Exception:  # noqa: BLE001
        return refs
    for expression in expressions:
        if expression.get_class().get_name() not in (
                "MaterialExpressionTextureSample", "MaterialExpressionTextureSampleParameter2D"):
            continue
        try:
            texture = expression.get_editor_property("texture")
        except Exception:  # noqa: BLE001
            texture = None
        if texture is not None:
            refs.add(normalize_object_path(texture.get_path_name()))
    return refs


def normalize_object_path(path):
    text = str(path)
    if "." in text.rsplit("/", 1)[-1]:
        return text.rsplit(".", 1)[0]
    return text


def look_at_degrees(eye, target):
    dx = target[0] - eye[0]
    dy = target[1] - eye[1]
    dz = target[2] - eye[2]
    import math
    horizontal = (dx * dx + dy * dy) ** 0.5
    return math.degrees(math.atan2(dy, dx)), math.degrees(math.atan2(dz, horizontal))


def angle_diff(a, b):
    return min((a - b) % 360.0, (b - a) % 360.0)


levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
current_world_path = world.get_path_name().split(":")[0] if world is not None else ""
if current_world_path != LEVEL:
    levels.load_level(LEVEL)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
by_label = {actor.get_actor_label(): actor for actor in actors}
failures = []

manifest = json.load(open(MANIFEST, encoding="utf-8"))
arch_labels = [group["label"] for group in manifest["groups"]]
for label in arch_labels:
    if label not in by_label:
        failures.append("missing arch actor %s" % label)

# LXJ-568 root cause regression: the arch actors must use the 103.vcl-coloured glTF mesh
# (SM_LZ_103C_*) and the gamma-space Unlit material whose parent is M_LZ_103C_ARCH_Baked.
# LXJ-741: the three alpha-carrying arch groups use the Masked sibling BakedMasked instead.
ARCH_MASKED_SLUGS = ("103_daco00", "103_daco01", "54_nanju_water00")
_arch_colors_path = os.path.join(PROJECT, "Assets", "Map", "scene103", "103_arch_colors.json")
_arch_colors = json.load(open(_arch_colors_path, encoding="utf-8")) if os.path.exists(_arch_colors_path) else {"groups": []}
_color_by_slug = {g["slug"]: g for g in _arch_colors.get("groups", [])}
if len(_color_by_slug) != 20:
    failures.append("103_arch_colors.json groups %d != 20" % len(_color_by_slug))
for _group in manifest["groups"]:
    _label = _group["label"]
    _actor = by_label.get(_label)
    if _actor is None:
        continue
    _component = _actor.get_component_by_class(unreal.StaticMeshComponent)
    _mesh = _component.get_editor_property("static_mesh") if _component else None
    _mesh_name = _mesh.get_name() if _mesh else "none"
    if not _mesh_name.startswith("SM_LZ_103C_"):
        failures.append("arch %s mesh %s != SM_LZ_103C_*" % (_label, _mesh_name))
    _material = _component.get_material(0) if _component else None
    _parent = None
    if _material is not None:
        try:
            _parent = _material.get_editor_property("parent")
        except Exception:  # noqa: BLE001
            _parent = None
    _parent_name = _parent.get_name() if _parent else "none"
    _parent_expected = "M_LZ_103C_ARCH_BakedMasked" if _group["slug"] in ARCH_MASKED_SLUGS else "M_LZ_103C_ARCH_Baked"
    if _parent_name != _parent_expected:
        failures.append("arch %s material parent %s != %s" % (_label, _parent_name, _parent_expected))
    _colour = _color_by_slug.get(_group["slug"])
    _white = bool(_colour) and _colour.get("color_min") == [255, 255, 255] and _colour.get("color_max") == [255, 255, 255]
    if _colour is not None and not _white and _mesh is not None:
        if not bool(unreal.EditorStaticMeshLibrary.has_vertex_colors(_mesh)):
            failures.append("arch %s has no vertex colour (VCL is not all-white)" % _label)

if TERRAIN not in by_label:
    failures.append("missing terrain actor %s" % TERRAIN)
else:
    terrain_component = by_label[TERRAIN].get_component_by_class(unreal.StaticMeshComponent)
    terrain_material = terrain_component.get_material(0) if terrain_component else None
    terrain_material_path = normalize_object_path(terrain_material.get_path_name()) if terrain_material else "none"
    if terrain_material_path != GROUND_MATERIAL:
        failures.append("terrain material %s != %s" % (terrain_material_path, GROUND_MATERIAL))

ground_material = unreal.EditorAssetLibrary.load_asset(GROUND_MATERIAL) if \
    unreal.EditorAssetLibrary.does_asset_exist(GROUND_MATERIAL) else None
if ground_material is None or not isinstance(ground_material, unreal.Material):
    failures.append("ground material missing: %s" % GROUND_MATERIAL)
else:
    expected_refs = {normalize_object_path(path) for path in GROUND_TEXTURES.values()}
    used_refs = material_texture_refs(ground_material)
    if used_refs != expected_refs:
        failures.append("ground material textures %s != %s" % (sorted(used_refs), sorted(expected_refs)))
    ground_shading = ground_material.get_editor_property("shading_model")
    if ground_shading != unreal.MaterialShadingModel.MSM_UNLIT:
        failures.append("ground material shading_model %s != MSM_UNLIT" % (ground_shading,))
for key, path in GROUND_TEXTURES.items():
    texture = unreal.EditorAssetLibrary.load_asset(path) if \
        unreal.EditorAssetLibrary.does_asset_exist(path) else None
    failures.extend(ground_texture_problems(texture, key))

for label, class_name in EXPECTED_LIGHTS.items():
    actor = by_label.get(label)
    if actor is None:
        failures.append("missing light actor %s" % label)
    elif actor.get_class().get_name() != class_name:
        failures.append("light %s is %s, expected %s" % (
            label, actor.get_class().get_name(), class_name))

for label in FORBIDDEN_LABELS:
    if label in by_label:
        failures.append("stale actor %s exists in the select scene" % label)
for label in by_label:
    if label.startswith("MX_LZ_97_"):
        failures.append("old 97 scene actor %s still in the select scene" % label)

camera_actor = by_label.get(CAMERA_LABEL)
camera_note = "none"
pp_note = "none"
if camera_actor is None:
    failures.append("missing camera actor %s" % CAMERA_LABEL)
else:
    location = camera_actor.get_actor_location()
    rotation = camera_actor.get_actor_rotation()
    expected_yaw, expected_pitch = look_at_degrees(CAMERA_EYE, CAMERA_TARGET)
    if (abs(location.x - CAMERA_EYE[0]) > 1.0 or abs(location.y - CAMERA_EYE[1]) > 1.0
            or abs(location.z - CAMERA_EYE[2]) > 1.0):
        failures.append("camera location %.1f,%.1f,%.1f != %.0f,%.0f,%.0f" % (
            location.x, location.y, location.z, CAMERA_EYE[0], CAMERA_EYE[1], CAMERA_EYE[2]))
    if angle_diff(rotation.yaw, expected_yaw) > 0.5 or abs(rotation.pitch - expected_pitch) > 0.5:
        failures.append("camera rotation yaw %.2f pitch %.2f != %.2f/%.2f" % (
            rotation.yaw, rotation.pitch, expected_yaw, expected_pitch))
    camera_component = camera_actor.get_component_by_class(unreal.CameraComponent)
    fov = float(camera_component.get_editor_property("field_of_view")) if camera_component else -1.0
    if abs(fov - CAMERA_FOV) > 0.01:
        failures.append("camera fov %.2f != %.1f" % (fov, CAMERA_FOV))
    # LXJ-784: the FOV value is a horizontal FOV; pin the axis constraint explicitly (MaintainXFOV)
    # like the login camera so it does not depend on the LocalPlayer default (MaintainYFOV).
    if camera_component is None or not bool(
            camera_component.get_editor_property("override_aspect_ratio_axis_constraint")) or             camera_component.get_editor_property("aspect_ratio_axis_constraint") !=             unreal.AspectRatioAxisConstraint.ASPECT_RATIO_MAINTAIN_XFOV:
        failures.append("camera aspect ratio axis constraint must be overridden to MaintainXFOV")
    # LXJ-588: ACameraActor defaults constrain_aspect_ratio=True (16:9).  At 1440x900 this makes
    # 45 px black bars and puts AddToPlayerScreen UMG in 1440x810, shifting a top-anchored dialog
    # from y=90 to y=135.  The fixed client fills the window, so this must stay false.
    if camera_component is None or bool(
            camera_component.get_editor_property("constrain_aspect_ratio")):
        failures.append("camera constrain_aspect_ratio must be False (letterboxes 16:9 and shifts UMG)")
    # LXJ-776: same six pipeline-identity switches as the login camera (LXJ-775 D45) so the
    # Unlit 103 inn displays the fixed-source tex*vcl bytes 1:1 (no filmic curve, no default
    # +1 stop bias, no bloom, no vignette).
    pp_note = "none"
    if camera_component is not None:
        pp = camera_component.get_editor_property("post_process_settings")
        identity_ok = 0
        for flag, value_name in (("override_tone_curve_amount", "tone_curve_amount"),
                                 ("override_expand_gamut", "expand_gamut"),
                                 ("override_blue_correction", "blue_correction"),
                                 ("override_auto_exposure_bias", "auto_exposure_bias"),
                                 ("override_bloom_intensity", "bloom_intensity"),
                                 ("override_vignette_intensity", "vignette_intensity")):
            enabled = bool(pp.get_editor_property(flag))
            value = float(pp.get_editor_property(value_name))
            if enabled and abs(value) <= 1e-4:
                identity_ok += 1
            else:
                failures.append("camera post process %s override=%s %s=%.3f (want True / 0)"
                                % (flag, enabled, value_name, value))
        pp_note = "%d/6" % identity_ok
    auto_receive = camera_actor.get_editor_property("auto_activate_for_player")
    auto_name = str(auto_receive).split(".")[-1].split(":")[0]
    if auto_receive != unreal.AutoReceiveInput.PLAYER0:
        failures.append("camera auto_activate_for_player %s != PLAYER0" % auto_receive)
        auto_name = "none"
    camera_note = "%s(%s)" % (CAMERA_LABEL, auto_name)

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
world_settings = world.get_world_settings() if world else None
mode = world_settings.get_editor_property("default_game_mode") if world_settings else None
mode_name = mode.get_name() if mode else "none"
if mode_name != "LXJSelectGameMode":
    failures.append("default game mode is %s, expected LXJSelectGameMode" % mode_name)

plan = json.load(open(PLAN, encoding="utf-8"))
anim_plan = json.load(open(ANIM_PLAN, encoding="utf-8"))
animated_models = set(anim_plan["animated_models"])
anim_model_info = {model["name"]: model for model in anim_plan["models"]}
expected_prop_labels = {row["label"] for row in plan["placements"]}
actual_prop_labels = {label for label in by_label if label.startswith(PROP_PREFIX)}
for label in sorted(expected_prop_labels - actual_prop_labels):
    failures.append("missing prop actor %s" % label)
for label in sorted(actual_prop_labels - expected_prop_labels):
    failures.append("extra prop actor %s" % label)

expected_actors = (len(arch_labels) + len(expected_prop_labels) + 1 + len(EXPECTED_LIGHTS)
                   + 1)
if len(actors) != expected_actors:
    failures.append("actor count %d != %d (20 arch + 36 props + terrain + 4 lights + camera)" % (
        len(actors), expected_actors))


def expected_anim_paths(stem):
    name = ANIM_MESH_PREFIX + stem.upper()
    folder = "%s/%s/%s/SkeletalMeshes" % (ANIM_ROOT, stem, stem)
    return "%s/%s" % (folder, name), "%s/%s_Anim" % (folder, name)


def check_pose(actor, component, row):
    problems = 0
    location = actor.get_actor_location()
    rotation = actor.get_actor_rotation()
    scale = actor.get_actor_scale3d()
    here = [round(location.x, 4), round(location.y, 4), round(location.z, 4)]
    scl = [scale.x, scale.y, scale.z]
    if any(abs(a - b) > 0.01 for a, b in zip(here, row["location"])):
        failures.append("%s location %s != %s" % (row["label"], here, row["location"]))
        problems += 1
    if (abs(rotation.roll) > 0.01 or abs(rotation.pitch) > 0.01
            or angle_diff(rotation.yaw, row["rotation"][2]) > 0.01):
        failures.append("%s rotation roll=%.2f pitch=%.2f yaw=%.2f != %s" % (
            row["label"], rotation.roll, rotation.pitch, rotation.yaw, row["rotation"]))
        problems += 1
    if any(abs(a - b) > 0.0001 for a, b in zip(scl, row["scale"])):
        failures.append("%s scale %s != %s" % (row["label"], scl, row["scale"]))
        problems += 1
    if bool(component.get_editor_property("cast_shadow")) != bool(row["cast_shadow"]):
        failures.append("%s cast_shadow %s != %s" % (
            row["label"], component.get_editor_property("cast_shadow"), row["cast_shadow"]))
        problems += 1
    return problems


prop_ok = 0
anim_ok = 0
static_ok = 0
for row in plan["placements"]:
    actor = by_label.get(row["label"])
    if actor is None:
        continue
    animated = row["model"] in animated_models
    expected_class = "SkeletalMeshActor" if animated else "StaticMeshActor"
    if actor.get_class().get_name() != expected_class:
        failures.append("%s is %s, expected %s" % (
            row["label"], actor.get_class().get_name(), expected_class))
        continue
    if animated:
        component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
        if component is None:
            failures.append("%s has no SkeletalMeshComponent" % row["label"])
            continue
        mesh = component.get_skeletal_mesh_asset()
        mesh_path = normalize_object_path(mesh.get_path_name()) if mesh else "none"
        expected_mesh, expected_anim = expected_anim_paths(row["model"])
        row_problems = 0
        if mesh_path != expected_mesh:
            failures.append("%s skeletal mesh %s != %s" % (row["label"], mesh_path, expected_mesh))
            row_problems += 1
        if component.get_editor_property("animation_mode") != unreal.AnimationMode.ANIMATION_SINGLE_NODE:
            failures.append("%s animation mode %s != ANIMATION_SINGLE_NODE" % (
                row["label"], component.get_editor_property("animation_mode")))
            row_problems += 1
        data = component.get_editor_property("animation_data")
        playing_anim = data.get_editor_property("anim_to_play")
        playing_path = normalize_object_path(playing_anim.get_path_name()) if playing_anim else "none"
        if playing_path != expected_anim:
            failures.append("%s anim_to_play %s != %s" % (row["label"], playing_path, expected_anim))
            row_problems += 1
        if not bool(data.get_editor_property("saved_looping")):
            failures.append("%s animation_data.saved_looping is False" % row["label"])
            row_problems += 1
        if not bool(data.get_editor_property("saved_playing")):
            failures.append("%s animation_data.saved_playing is False" % row["label"])
            row_problems += 1
        if abs(float(data.get_editor_property("saved_play_rate")) - 1.0) > 1e-4:
            failures.append("%s animation_data.saved_play_rate %s != 1.0" % (
                row["label"], data.get_editor_property("saved_play_rate")))
            row_problems += 1
        if abs(float(data.get_editor_property("saved_position"))) > 1e-4:
            failures.append("%s animation_data.saved_position %s != 0.0" % (
                row["label"], data.get_editor_property("saved_position")))
            row_problems += 1
        if playing_anim is not None:
            expected_length = anim_model_info[row["model"]]["duration_s"]
            length = float(playing_anim.get_editor_property("sequence_length"))
            if abs(length - expected_length) > 0.01:
                failures.append("%s anim length %.4f != %.4f" % (
                    row["label"], length, expected_length))
                row_problems += 1
        row_problems += check_pose(actor, component, row)
        if row_problems == 0:
            prop_ok += 1
            anim_ok += 1
        continue
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component is None:
        failures.append("%s has no StaticMeshComponent" % row["label"])
        continue
    mesh = component.get_editor_property("static_mesh")
    mesh_path = normalize_object_path(mesh.get_path_name()) if mesh else "none"
    row_problems = 0
    if mesh_path != normalize_object_path(row["mesh_asset"]):
        failures.append("%s mesh %s != %s" % (row["label"], mesh_path, row["mesh_asset"]))
        row_problems += 1
    row_problems += check_pose(actor, component, row)
    if row_problems == 0:
        prop_ok += 1
        static_ok += 1

mesh_ok = 0
static_mesh_total = 0
skeletal_mesh_ok = 0
skeletal_mesh_total = 0
for model in plan["models"]:
    animated = model["name"] in animated_models
    by_name = {}
    for entry in model["materials"]:
        by_name[entry["slot_name"].lower()] = normalize_object_path(entry["mic_asset"])
    if not animated:
        static_mesh_total += 1
        mesh = unreal.EditorAssetLibrary.load_asset(model["mesh_asset"])
        if mesh is None or not isinstance(mesh, unreal.StaticMesh):
            failures.append("prop mesh missing: %s" % model["mesh_asset"])
            continue
        bad = False
        slots = mesh.get_editor_property("static_materials")
        if not slots:
            failures.append("%s has no material slots" % model["name"])
            bad = True
        for slot in slots:
            slot_name = str(slot.get_editor_property("material_slot_name")).lower()
            material = slot.get_editor_property("material_interface")
            current = normalize_object_path(material.get_path_name()) if material else "none"
            planned = by_name.get(slot_name)
            if planned is None or current != planned:
                failures.append("%s slot %s -> %s (planned %s)" % (
                    model["name"], slot_name, current, planned))
                bad = True
        if not bad:
            mesh_ok += 1
        continue
    skeletal_mesh_total += 1
    expected_mesh, expected_anim = expected_anim_paths(model["name"])
    mesh = unreal.EditorAssetLibrary.load_asset(expected_mesh)
    anim = unreal.EditorAssetLibrary.load_asset(expected_anim)
    if mesh is None or not isinstance(mesh, unreal.SkeletalMesh):
        failures.append("animated prop skeletal mesh missing: %s" % expected_mesh)
        continue
    if anim is None or not isinstance(anim, unreal.AnimSequence):
        failures.append("animated prop AnimSequence missing: %s" % expected_anim)
        continue
    bad = False
    slots = mesh.get_editor_property("materials")
    if not slots:
        failures.append("%s has no material slots" % model["name"])
        bad = True
    for slot in slots:
        slot_name = str(slot.get_editor_property("material_slot_name")).lower()
        material = slot.get_editor_property("material_interface")
        current = normalize_object_path(material.get_path_name()) if material else "none"
        planned = by_name.get(slot_name)
        if planned is None or current != planned:
            failures.append("%s slot %s -> %s (planned %s)" % (
                model["name"], slot_name, current, planned))
            bad = True
    skeleton = mesh.get_editor_property("skeleton")
    if skeleton is None:
        failures.append("%s skeletal mesh has no skeleton" % model["name"])
        bad = True
    if not bad:
        skeletal_mesh_ok += 1

print("SELECT_SCENE: %s failures=%d | level=%s mode=%s arch=%d/%d props=%d/%d lights=%d camera=%s actors=%d" % (
    "PASS" if not failures else "FAIL", len(failures), LEVEL.rsplit("/", 1)[-1], mode_name,
    sum(1 for label in arch_labels if label in by_label), len(arch_labels),
    len(actual_prop_labels), len(expected_prop_labels), len(EXPECTED_LIGHTS), camera_note,
    len(actors)))
print("INFO anim=%d/%d static=%d/%d prop_ok=%d mesh_ok=%d/%d skel_mesh_ok=%d/%d pp=%s" % (
    anim_ok, anim_plan["animated"], static_ok, anim_plan["static"], prop_ok, mesh_ok,
    static_mesh_total, skeletal_mesh_ok, skeletal_mesh_total, pp_note))
for failure in failures[:40]:
    print("FAIL", failure)
