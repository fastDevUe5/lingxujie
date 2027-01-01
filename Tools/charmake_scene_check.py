"""Read back L_CharMake: 103 arch (20 groups) + 36 login props + terrain + preview + game mode.

Run inside the editor with PIE stopped:
    bash Tools/uepy.sh Tools/charmake_scene_check.py
Expected: CHARMAKE_SCENE: PASS failures=0

Checks:
  * all 20 arch actors from Assets/Moxiang/ue_import/103_arch.json exist;
  * terrain actor, preview stand-in at (3423,-2273,0) with the CreationPreview tag, no stale
    MX_CREATION_CHARACTER, default game mode LXJCharMakeGameMode;
  * the 36 placements from Saved/CharMakeProps/plan.json (Tools/prepare_103_props.py) match their
    StaticMeshActor label, mesh asset, location (0.01), rotation (0.01 deg), scale (0.0001) and
    cast_shadow, and no extra MX_LZ_103_PROP_* actor exists;
  * every prop mesh asset has its material slots bound to the planned M_LZ_103_PROP_* MICs.
"""
import json
import os

import unreal

PROJECT = os.path.normpath(str(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())))
LEVEL = "/Game/Maps/L_CharMake"
MANIFEST = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "103_arch.json")
PLAN = os.path.join(PROJECT, "Saved", "CharMakeProps", "plan.json")
ANIM_PLAN = os.path.join(PROJECT, "Saved", "CharMakePropAnim", "plan.json")
ANIM_ROOT = "/Game/Moxiang/Skeletal/CharMakeProps"
ANIM_MESH_PREFIX = "SK_LZ_103_PROP_"
TERRAIN = "MX_LZ_103_TERRAIN"
PREVIEW = "MX_CREATION_PREVIEW"
# LXJ-589: right inn room, on the aisle between the table rows; owner screenshot 07 is the target.
# LXJ-595: the old (3632,-1954) spot was only 5.5 cm from Object19's stool (the character overlapped
# the furniture). The preview now stands at (3628.7,-1934.1,0): LXJ-787 re-solved it with the fixed
# camera from the 2026 baseline reference 07 (SIFT character affine ours->ref07 -> ref ground origin
# pixel (716.3,782.5) -> z=0); min 2D distance of the spot to the 103.stm furniture is 35.9 cm.
SPOT = (3628.7, -1934.1, 0.0)
# LXJ-780: the creation preview base wears the creation table's own default items (dwData 24250 衡山云雾衣 /
# 28250 衡山云雾靴): ModList_M[152] 23250_lod2.mod (main mesh M_Kinrin, m_kinrin.tif) + 27250.mod
# (M_kirin_s, m_kinrin_s.tif), matching the 2026 baseline reference 07/08. The LXJ-511 blue robe
# (23000 轻罗衣 / 27000 土布鞋) is now the stale set.
CREATION_BASE = ("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/"
                 "SK_CreationBase.SK_CreationBase")
BASE_SLOT_PLAN = {"23250_lod2_mat": "M_Char_m_kinrin_push",
                  "m_hand01_mat": "M_Char_m_hands",
                  "27250_mat": "M_Char_M_kinrin_s_push"}
STALE_BASE_SLOT_PREFIXES = ("23000_", "27000_")
FEMALE_CREATION_BASE = ("/Game/Moxiang/Skeletal/CreationPartsW/creation_base_w/creation_base_w/"
                        "SkeletalMeshes/SK_CreationBaseW.SK_CreationBaseW")
FEMALE_BASE_SLOT_PLAN = {"w23250_lod2_mat": "M_Char_w_kirin_push",
                         "w_hand01_mat": "M_Char_W_handfoot",
                         "w27250_mat": "M_Char_w_kirin_s_push"}
STALE_FEMALE_SLOT_PREFIXES = ("w23000_", "w27000_")
PROP_PREFIX = "MX_LZ_103_PROP_"
GROUND_MATERIAL = "/Game/Moxiang/M_LZ_103_GroundTile"
GROUND_TEXTURES = {
    "index": "/Game/Moxiang/T_LZ_103_GroundIndex",
    "atlas": "/Game/Moxiang/T_LZ_103_GroundAtlas",
    "macro": "/Game/Moxiang/T_LZ_103_GroundMacro",
    "shade": "/Game/Moxiang/T_LZ_103_GroundShade",
}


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

preview = by_label.get(PREVIEW)
if preview is None:
    failures.append("missing preview actor %s" % PREVIEW)
else:
    location = preview.get_actor_location()
    if abs(location.x - SPOT[0]) > 1.0 or abs(location.y - SPOT[1]) > 1.0:
        failures.append("preview at %.1f,%.1f expected %.0f,%.0f" % (
            location.x, location.y, SPOT[0], SPOT[1]))
    if not any(str(tag) == "CreationPreview" for tag in preview.tags):
        failures.append("preview lacks the CreationPreview tag")
    # LXJ-510: the editor stand-in is the real creation base standing on the floor in the sword
    # stance (the old SK_Man 1.743x stand-in was buried to the chest in the creation view).
    try:
        origin, extent = preview.get_actor_bounds(False)
        feet = origin.z - extent.z
        if abs(feet) > 1.5:
            failures.append("preview feet z %.2f != 0 (not standing on the floor)" % feet)
    except Exception as error:  # noqa: BLE001
        failures.append("preview bounds unknown: %s" % error)
    preview_component = preview.get_component_by_class(unreal.SkeletalMeshComponent)
    preview_mesh = preview_component.get_skeletal_mesh_asset() if preview_component else None
    preview_mesh_name = preview_mesh.get_name() if preview_mesh else "none"
    if preview_mesh_name != "SK_CreationBase":
        failures.append("preview mesh %s != SK_CreationBase" % preview_mesh_name)
    preview_scale = preview.get_actor_scale3d()
    if (abs(preview_scale.x - 1.0) > 0.001 or abs(preview_scale.y - 1.0) > 0.001
            or abs(preview_scale.z - 1.0) > 0.001):
        failures.append("preview scale %.3f,%.3f,%.3f != 1" % (
            preview_scale.x, preview_scale.y, preview_scale.z))
    sword_actor = by_label.get("MX_CREATION_PREVIEW_SWORD")
    sword_mesh_name = "none"
    if sword_actor is not None:
        sword_component = sword_actor.get_component_by_class(unreal.StaticMeshComponent)
        if sword_component is not None:
            sword_mesh = sword_component.get_editor_property("static_mesh")
            sword_mesh_name = sword_mesh.get_name() if sword_mesh else "none"
            sword_parent = sword_component.get_attach_parent()
            sword_socket = str(sword_component.get_attach_socket_name())
            if sword_parent is None or preview_component is None or \
                    sword_parent.get_name() != preview_component.get_name() or sword_socket != "Bone_R":
                failures.append("preview sword parent/socket %s/%s expected preview/%s" % (
                    sword_parent.get_name() if sword_parent else "none", sword_socket, "Bone_R"))
    if sword_mesh_name != "SM_CreationWeaponSwordM":
        failures.append("preview sword %s != SM_CreationWeaponSwordM" % sword_mesh_name)
    # LXJ-511: the base mesh is [dress, hand, shoes], so the stand-in carries the default hair/face as
    # Leader Pose followers (the same parts PIE spawns for option 0).
    for follower_label, follower_mesh in (("MX_CREATION_PREVIEW_HAIR", "SK_CreationMHair01"),
                                          ("MX_CREATION_PREVIEW_FACE", "SK_CreationMFace01")):
        follower_actor = by_label.get(follower_label)
        if follower_actor is None:
            failures.append("missing preview follower actor %s" % follower_label)
            continue
        follower_component = follower_actor.get_component_by_class(unreal.SkeletalMeshComponent)
        follower_mesh_asset = follower_component.get_skeletal_mesh_asset() if follower_component else None
        follower_mesh_name = follower_mesh_asset.get_name() if follower_mesh_asset else "none"
        if follower_mesh_name != follower_mesh:
            failures.append("preview follower %s mesh %s != %s" % (
                follower_label, follower_mesh_name, follower_mesh))
        leader = follower_component.get_editor_property("leader_pose_component") \
            if follower_component is not None else None
        if leader is None or preview_component is None or leader.get_name() != preview_component.get_name():
            failures.append("preview follower %s leader pose %s != preview component" % (
                follower_label, leader.get_name() if leader else "none"))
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
for stale in ("MX_CREATION_CHARACTER",):
    if stale in by_label:
        failures.append("stale actor %s" % stale)

base_mesh = unreal.EditorAssetLibrary.load_asset(CREATION_BASE) if \
    unreal.EditorAssetLibrary.does_asset_exist(CREATION_BASE) else None
base_slots_ok = 0
if base_mesh is None or not isinstance(base_mesh, unreal.SkeletalMesh):
    failures.append("creation base mesh missing: %s" % CREATION_BASE)
else:
    base_slots = base_mesh.get_editor_property("materials")
    for slot in base_slots:
        slot_name = str(slot.get_editor_property("material_slot_name"))
        wanted = None
        for prefix, material_name in BASE_SLOT_PLAN.items():
            if slot_name.startswith(prefix):
                wanted = material_name
        if wanted is None:
            continue
        material = slot.get_editor_property("material_interface")
        current = material.get_name() if material else "none"
        if current != wanted:
            failures.append("creation base slot %s -> %s (expected %s)" % (slot_name, current, wanted))
        else:
            base_slots_ok += 1
    expected_count = sum(1 for slot in base_slots if any(
        str(slot.get_editor_property("material_slot_name")).startswith(prefix) for prefix in BASE_SLOT_PLAN))
    if expected_count == 0:
        failures.append("creation base has no 23250_lod2/27250 material slots")
    stale_slots = [str(slot.get_editor_property("material_slot_name")) for slot in base_slots
                   if any(str(slot.get_editor_property("material_slot_name")).startswith(prefix)
                          for prefix in STALE_BASE_SLOT_PREFIXES)]
    if stale_slots:
        failures.append("creation base still has stale 23000/27000 slots: %s" % ", ".join(stale_slots))

female_base = unreal.EditorAssetLibrary.load_asset(FEMALE_CREATION_BASE) if \
    unreal.EditorAssetLibrary.does_asset_exist(FEMALE_CREATION_BASE) else None
female_slots_ok = 0
if female_base is None or not isinstance(female_base, unreal.SkeletalMesh):
    failures.append("female creation base mesh missing: %s" % FEMALE_CREATION_BASE)
else:
    female_slots = female_base.get_editor_property("materials")
    for slot in female_slots:
        slot_name = str(slot.get_editor_property("material_slot_name"))
        wanted = None
        for prefix, material_name in FEMALE_BASE_SLOT_PLAN.items():
            if slot_name.startswith(prefix):
                wanted = material_name
        if wanted is None:
            continue
        material = slot.get_editor_property("material_interface")
        current = material.get_name() if material else "none"
        if current != wanted:
            failures.append("female creation base slot %s -> %s (expected %s)" % (slot_name, current, wanted))
        else:
            female_slots_ok += 1
    female_expected = sum(1 for slot in female_slots if any(
        str(slot.get_editor_property("material_slot_name")).startswith(prefix)
        for prefix in FEMALE_BASE_SLOT_PLAN))
    if female_expected == 0:
        failures.append("female creation base has no w23250_lod2/w27250 material slots")
    stale_female = [str(slot.get_editor_property("material_slot_name")) for slot in female_slots
                    if any(str(slot.get_editor_property("material_slot_name")).startswith(prefix)
                           for prefix in STALE_FEMALE_SLOT_PREFIXES)]
    if stale_female:
        failures.append("female creation base still has stale w23000/w27000 slots: %s" % ", ".join(stale_female))

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
world_settings = world.get_world_settings() if world else None
mode = world_settings.get_editor_property("default_game_mode") if world_settings else None
mode_name = mode.get_name() if mode else "none"
if mode_name != "LXJCharMakeGameMode":
    failures.append("default game mode is %s, expected LXJCharMakeGameMode" % mode_name)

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
            or min((rotation.yaw - row["rotation"][2]) % 360.0,
                   (row["rotation"][2] - rotation.yaw) % 360.0) > 0.01):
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

print("level=%s actors=%d arch=%d/%d props=%d/%d prop_ok=%d anim=%d/%d static=%d/%d "
      "mesh_ok=%d/%d skel_mesh_ok=%d/%d base_slots=%d female_base_slots=%d preview=%s mode=%s" % (
          LEVEL, len(actors), sum(1 for label in arch_labels if label in by_label), len(arch_labels),
          len(actual_prop_labels), len(expected_prop_labels), prop_ok, anim_ok, anim_plan["animated"],
          static_ok, anim_plan["static"], mesh_ok, static_mesh_total, skeletal_mesh_ok,
          skeletal_mesh_total, base_slots_ok, female_slots_ok, preview is not None, mode_name))
print("CHARMAKE_SCENE: %s failures=%d" % ("PASS" if not failures else "FAIL", len(failures)))
for failure in failures[:40]:
    print("FAIL", failure)
