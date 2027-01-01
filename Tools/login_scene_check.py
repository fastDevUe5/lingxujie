"""Read back L_Login after LXJ-746: fixed client map-103 Tiananlou exterior, Unlit props,
geometry-derived LoginSceneCamera, no self-made daylight.

Run inside the editor with PIE stopped:
    bash Tools/uepy.sh Tools/login_scene_check.py
Expected: LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode arch=20/20
          props=36/36 lights=0 camera=LoginSceneCamera(PLAYER0) actors=60

Checks (the same 103 data as Tools/select_scene_check.py, with the login camera + login game mode):
  * all 20 arch actors from Assets/Moxiang/ue_import/103_arch.json exist;
  * terrain actor + ground material/textures; 0 light actors (fixed 103.map has GX_LIGHT 0);
  * the 36 placements from Saved/CharMakeProps/plan.json match label, mesh asset, location, rotation,
    scale, cast_shadow and the animation data of the 11 animated props; no extra prop actor;
  * every prop mesh asset has its material slots bound to the planned M_LZ_103_PROP_* MICs;
  * every planned M_LZ_103_PROP_* MIC has parent M_LZ_103_PROP_UNLIT[_MASKED] (MSM_UNLIT master);
  * LoginSceneCamera exists at CAMERA_EYE looking at CAMERA_TARGET, horizontal FOV 44.09 with
    MaintainXFOV override (LXJ-773: 2026-baseline framing re-measured from the plaque + door
    landmarks, tryD), PLAYER0 auto-activate; the LXJ-589 colour-grading overrides stay off and
    the LXJ-775 pipeline-identity switches are set (tone curve / expand gamut / blue correction
    / bloom / vignette = 0, auto exposure bias = 0.0 neutral); the ground material's Emissive
    input is the colour Multiply node (LXJ-775);
  * default game mode LXJLoginGameMode; no creation preview actors and no old 94 login actors;
  * LXJ-774: LoginWeatherFlower (flower.chx weather petal effect) exists, is attached to
    LoginSceneCamera at camera-local (500,0,-120), plays the 4.9667 s flower_weather clip
    looping single-node through the Unlit flower MIC, no shadow;
  * LXJ-778: LoginForegroundBand is the replicated bottom foreground strip (stone ledge +
    petal floor, static median of reference 01/02/04) drawn by SM_LZ_LOGIN_FOREGROUND_REF (a
    camera-local quad at depth 800 cm) through the masked Unlit MIC M_LZ_LOGIN_FOREGROUND_REF
    (BaseTex T_LoginForegroundRef 1440x140), attached to LoginSceneCamera at camera-local
    (0,0,0) identity rotation / scale 1, cast_shadow False;
  * actor count equals 20 arch + 36 props + terrain + 0 lights + camera + weather + foreground (= 60).
"""
import json
import os

import unreal

PROJECT = os.path.normpath(str(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())))
LEVEL = "/Game/Maps/L_Login"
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
CAMERA_LABEL = "LoginSceneCamera"
# LXJ-773: the login camera is the 2026-baseline framing measured from reference 01 landmarks
# (plaque 162x55 px at (710,404.5); door x 576..847, bottom row 812), fitted as tryD
# (eye 18983.19,-457.69,215.29 / yaw -89.79 / pitch 8.01 / horizontal FOV 44.09; PIE readback
# residual <= 2 px, grayscale correlation 0.558 vs 0.514 for LXJ-771's tryC1).  In UE,
# UCameraComponent::FieldOfView is the HORIZONTAL FOV (CameraComponent.h:37-44), so the camera pins
# override_aspect_ratio_axis_constraint=True + MaintainXFOV (the LocalPlayer default is MaintainYFOV).
# Target = eye + 1000 * (cos(pitch)cos(yaw), cos(pitch)sin(yaw), sin(pitch)).
CAMERA_EYE = (18983.19, -457.69, 215.29)
CAMERA_TARGET = (18986.82, -1447.93, 354.64)
CAMERA_FOV = 44.09  # horizontal FOV (UE FieldOfView)
PROP_UNLIT_MASTER = "M_LZ_103_PROP_UNLIT"
PROP_UNLIT_MASKED_MASTER = "M_LZ_103_PROP_UNLIT_MASKED"
# LXJ-774: flower.chx weather petal layer attached to the login camera (fixed source
# Resource/Client/WeatherEffect.bin -> flower.chx; Effect flower.mod/flower.anm 150 keys 30 fps).
WEATHER_LABEL = "LoginWeatherFlower"
WEATHER_STEM = "flower_weather"
WEATHER_LENGTH = 4.9667
# camera-local offset (X forward, Y right, Z up) of the petal volume; matches
# Tools/build_creation_scene.py WEATHER_FLOWER_RELATIVE (new-client placement).
WEATHER_RELATIVE = (500.0, 0.0, -120.0)
# LXJ-778: camera-attached bottom foreground strip replicated from reference 01/02/04.
FOREGROUND_LABEL = "LoginForegroundBand"
FOREGROUND_MESH = "/Game/Moxiang/SM_LZ_LOGIN_FOREGROUND_REF"
FOREGROUND_MIC = "/Game/Moxiang/M_LZ_LOGIN_FOREGROUND_REF"
FOREGROUND_TEXTURE = "/Game/Moxiang/T_LoginForegroundRef"
FOREGROUND_TEXTURE_SIZE = (1440, 140)
FOREGROUND_RELATIVE = (0.0, 0.0, 0.0)
FOREGROUND_SCALE = (1.0, 1.0, 1.0)
EXPECTED_LIGHTS = {}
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
    # LXJ-775: the unlit recipe connects the colour Multiply (Lerp(atlas, macro) * shade)
    # straight to Emissive; an extra Power node between (the 2027-01-01 16:40 experiment) is not
    # the committed recipe and darkens the ground -> require the Multiply input node.
    try:
        ground_emissive_node = unreal.MaterialEditingLibrary.get_material_property_input_node(
            ground_material, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    except Exception as error:  # noqa: BLE001
        ground_emissive_node = None
        failures.append("ground material emissive read failed: %s" % error)
    ground_emissive = ground_emissive_node.get_class().get_name() if ground_emissive_node else "none"
    if ground_emissive != "MaterialExpressionMultiply":
        failures.append("ground material emissive input %s != MaterialExpressionMultiply" % ground_emissive)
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
        failures.append("stale actor %s exists in the login scene" % label)
for label in by_label:
    if label.startswith("MX_LZ_94_"):
        failures.append("old 94 login scene actor %s still in L_Login" % label)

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
    if abs(fov - CAMERA_FOV) > 0.05:
        failures.append("camera horizontal fov %.2f != %.2f" % (fov, CAMERA_FOV))
    # LXJ-771: the camera must use horizontal-FOV mode explicitly; the engine default
    # (BaseEngine.ini LocalPlayer AspectRatioAxisConstraint=MaintainYFOV + CameraComponent
    # AspectRatio 16:9) would reinterpret the value and cut the Tiananlou roof/wings.
    if camera_component is not None:
        override_axis = bool(camera_component.get_editor_property("override_aspect_ratio_axis_constraint"))
        axis = camera_component.get_editor_property("aspect_ratio_axis_constraint")
        if not override_axis or axis != unreal.AspectRatioAxisConstraint.ASPECT_RATIO_MAINTAIN_XFOV:
            failures.append("camera axis constraint override=%s axis=%s != MaintainXFOV" % (
                override_axis, axis))
    # LXJ-588: ACameraActor defaults constrain_aspect_ratio=True (16:9).  At 1440x900 this makes
    # 45 px black bars and puts AddToPlayerScreen UMG in 1440x810.  The fixed client fills the
    # window, so the login camera must not constrain the aspect ratio.
    if camera_component is None or bool(
            camera_component.get_editor_property("constrain_aspect_ratio")):
        failures.append("camera constrain_aspect_ratio must be False (letterboxes 16:9 and shifts UMG)")
    # LXJ-746: the LXJ-589 fitted colour-grading overrides (7600 K / saturation 1.15) stay off.
    # LXJ-775: the camera instead carries the six pipeline-identity switches (tone curve /
    # expand gamut / blue correction / bloom / vignette = 0 and auto exposure bias 0.0, neutral:
    # the engine default bias 1.0 is a +1 stop = x2 exposure) so the Unlit fixed-source texture
    # colours reach the display 1:1 like the fixed client's D3D8 gamma-space pipeline.
    pp_note = "none"
    if camera_component is not None:
        pp = camera_component.get_editor_property("post_process_settings")
        for flag in ("override_white_temp", "override_color_saturation"):
            if bool(pp.get_editor_property(flag)):
                failures.append("camera post process %s must stay False" % flag)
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

# LXJ-774: flower.chx weather petal layer: one SkeletalMeshActor attached to the login camera,
# playing the fixed-source flower.anm loop single-node through the Unlit flower MIC.
weather_actor = by_label.get(WEATHER_LABEL)
weather_note = "none"
if weather_actor is None:
    failures.append("missing weather actor %s" % WEATHER_LABEL)
else:
    weather_component = weather_actor.get_component_by_class(unreal.SkeletalMeshComponent)
    if weather_component is None:
        failures.append("%s has no SkeletalMeshComponent" % WEATHER_LABEL)
    else:
        parent = weather_actor.get_attach_parent_actor()
        attached = camera_actor is not None and parent == camera_actor
        if not attached:
            failures.append("%s attach parent %s != %s" % (
                WEATHER_LABEL, parent.get_actor_label() if parent else "none", CAMERA_LABEL))
        here = weather_actor.get_actor_location()
        cam_loc = camera_actor.get_actor_location() if camera_actor is not None else None
        if cam_loc is None:
            failures.append("%s location check needs the camera actor" % WEATHER_LABEL)
        else:
            cam_rot = camera_actor.get_actor_rotation()
            fwd = unreal.MathLibrary.get_forward_vector(cam_rot)
            rgt = unreal.MathLibrary.get_right_vector(cam_rot)
            upv = unreal.MathLibrary.get_up_vector(cam_rot)
            rx, ry, rz = WEATHER_RELATIVE
            ex = cam_loc.x + fwd.x * rx + rgt.x * ry + upv.x * rz
            ey = cam_loc.y + fwd.y * rx + rgt.y * ry + upv.y * rz
            ez = cam_loc.z + fwd.z * rx + rgt.z * ry + upv.z * rz
            if abs(here.x - ex) > 0.5 or abs(here.y - ey) > 0.5 or abs(here.z - ez) > 0.5:
                failures.append("%s location %.2f,%.2f,%.2f != camera-local %s -> %.2f,%.2f,%.2f" % (
                    WEATHER_LABEL, here.x, here.y, here.z, WEATHER_RELATIVE, ex, ey, ez))
        mesh = weather_component.get_skeletal_mesh_asset()
        mesh_path = normalize_object_path(mesh.get_path_name()) if mesh else "none"
        w_name = ANIM_MESH_PREFIX + WEATHER_STEM.upper()
        w_folder = "%s/%s/%s/SkeletalMeshes" % (ANIM_ROOT, WEATHER_STEM, WEATHER_STEM)
        weather_mesh = "%s/%s" % (w_folder, w_name)
        weather_anim = "%s/%s_Anim" % (w_folder, w_name)
        if mesh_path != weather_mesh:
            failures.append("%s skeletal mesh %s != %s" % (WEATHER_LABEL, mesh_path, weather_mesh))
        if weather_component.get_editor_property("animation_mode") != \
                unreal.AnimationMode.ANIMATION_SINGLE_NODE:
            failures.append("%s animation mode != ANIMATION_SINGLE_NODE" % WEATHER_LABEL)
        data = weather_component.get_editor_property("animation_data")
        playing = data.get_editor_property("anim_to_play")
        playing_path = normalize_object_path(playing.get_path_name()) if playing else "none"
        if playing_path != weather_anim:
            failures.append("%s anim_to_play %s != %s" % (WEATHER_LABEL, playing_path, weather_anim))
        if not bool(data.get_editor_property("saved_looping")) or not \
                bool(data.get_editor_property("saved_playing")):
            failures.append("%s animation_data must be saved looping+playing" % WEATHER_LABEL)
        if playing is not None:
            length = float(playing.get_editor_property("sequence_length"))
            if abs(length - WEATHER_LENGTH) > 0.02:
                failures.append("%s anim length %.4f != %.4f" % (WEATHER_LABEL, length, WEATHER_LENGTH))
        if bool(weather_component.get_editor_property("cast_shadow")):
            failures.append("%s cast_shadow must be False" % WEATHER_LABEL)
        weather_anim_asset = unreal.EditorAssetLibrary.load_asset(weather_anim)
        weather_mesh_asset = unreal.EditorAssetLibrary.load_asset(weather_mesh)
        if not isinstance(weather_anim_asset, unreal.AnimSequence) or \
                not isinstance(weather_mesh_asset, unreal.SkeletalMesh):
            failures.append("%s weather assets missing (%s / %s)" % (
                WEATHER_LABEL, weather_mesh, weather_anim))
        else:
            slots = weather_mesh_asset.get_editor_property("materials")
            for slot in slots:
                material = slot.get_editor_property("material_interface")
                current = normalize_object_path(material.get_path_name()) if material else "none"
                if current != normalize_object_path("/Game/Moxiang/M_LZ_103_PROP_FLOWER00"):
                    failures.append("%s slot %s -> %s (planned M_LZ_103_PROP_FLOWER00)" % (
                        WEATHER_LABEL, slot.get_editor_property("material_slot_name"), current))
        weather_note = "%s(%s,loop)" % (WEATHER_LABEL, "attached" if attached else "free")

# LXJ-778: login bottom foreground strip: StaticMeshActor attached to the login camera, the
# reference-replicated quad (SM_LZ_LOGIN_FOREGROUND_REF, camera-local at depth 800 cm) through
# the masked Unlit MIC M_LZ_LOGIN_FOREGROUND_REF (BaseTex T_LoginForegroundRef 1440x140),
# camera-local (0,0,0) identity rotation, scale 1, no shadow.
foreground_actor = by_label.get(FOREGROUND_LABEL)
foreground_note = "none"
if foreground_actor is None:
    failures.append("missing foreground actor %s" % FOREGROUND_LABEL)
else:
    fg_component = foreground_actor.get_component_by_class(unreal.StaticMeshComponent)
    if fg_component is None:
        failures.append("%s has no StaticMeshComponent" % FOREGROUND_LABEL)
    else:
        fg_parent = foreground_actor.get_attach_parent_actor()
        fg_attached = camera_actor is not None and fg_parent == camera_actor
        if not fg_attached:
            failures.append("%s attach parent %s != %s" % (
                FOREGROUND_LABEL, fg_parent.get_actor_label() if fg_parent else "none", CAMERA_LABEL))
        here = foreground_actor.get_actor_location()
        cam_loc = camera_actor.get_actor_location() if camera_actor is not None else None
        if cam_loc is None:
            failures.append("%s location check needs the camera actor" % FOREGROUND_LABEL)
        else:
            cam_rot = camera_actor.get_actor_rotation()
            fwd = unreal.MathLibrary.get_forward_vector(cam_rot)
            rgt = unreal.MathLibrary.get_right_vector(cam_rot)
            upv = unreal.MathLibrary.get_up_vector(cam_rot)
            rx, ry, rz = FOREGROUND_RELATIVE
            ex = cam_loc.x + fwd.x * rx + rgt.x * ry + upv.x * rz
            ey = cam_loc.y + fwd.y * rx + rgt.y * ry + upv.y * rz
            ez = cam_loc.z + fwd.z * rx + rgt.z * ry + upv.z * rz
            if abs(here.x - ex) > 0.5 or abs(here.y - ey) > 0.5 or abs(here.z - ez) > 0.5:
                failures.append("%s location %.2f,%.2f,%.2f != camera-local %s -> %.2f,%.2f,%.2f" % (
                    FOREGROUND_LABEL, here.x, here.y, here.z, FOREGROUND_RELATIVE, ex, ey, ez))
        fg_scale = foreground_actor.get_actor_scale3d()
        if (abs(fg_scale.x - FOREGROUND_SCALE[0]) > 0.005 or abs(fg_scale.y - FOREGROUND_SCALE[1]) > 0.005
                or abs(fg_scale.z - FOREGROUND_SCALE[2]) > 0.005):
            failures.append("%s scale %.3f,%.3f,%.3f != %.3f,%.3f,%.3f" % (
                FOREGROUND_LABEL, fg_scale.x, fg_scale.y, fg_scale.z,
                FOREGROUND_SCALE[0], FOREGROUND_SCALE[1], FOREGROUND_SCALE[2]))
        fg_mesh = fg_component.get_editor_property("static_mesh")
        fg_mesh_path = normalize_object_path(fg_mesh.get_path_name()) if fg_mesh else "none"
        if fg_mesh_path != FOREGROUND_MESH:
            failures.append("%s mesh %s != %s" % (FOREGROUND_LABEL, fg_mesh_path, FOREGROUND_MESH))
        fg_mat = fg_component.get_material(0)
        fg_mat_path = normalize_object_path(fg_mat.get_path_name()) if fg_mat else "none"
        if fg_mat_path != FOREGROUND_MIC:
            failures.append("%s material %s != %s" % (FOREGROUND_LABEL, fg_mat_path, FOREGROUND_MIC))
        if bool(fg_component.get_editor_property("cast_shadow")):
            failures.append("%s cast_shadow must be False" % FOREGROUND_LABEL)
        fg_mic_asset = unreal.EditorAssetLibrary.load_asset(FOREGROUND_MIC) \
            if unreal.EditorAssetLibrary.does_asset_exist(FOREGROUND_MIC) else None
        fg_parent_master = None
        if fg_mic_asset is not None:
            fg_parent_master = fg_mic_asset.get_editor_property("parent")
        fg_parent_name = fg_parent_master.get_name() if fg_parent_master else "none"
        if fg_parent_name != "M_LZ_103_PROP_UNLIT_MASKED":
            failures.append("%s MIC parent %s != M_LZ_103_PROP_UNLIT_MASKED" % (FOREGROUND_LABEL, fg_parent_name))
        fg_texture = unreal.EditorAssetLibrary.load_asset(FOREGROUND_TEXTURE) \
            if unreal.EditorAssetLibrary.does_asset_exist(FOREGROUND_TEXTURE) else None
        if fg_texture is None or not isinstance(fg_texture, unreal.Texture2D):
            failures.append("%s missing foreground texture %s" % (FOREGROUND_LABEL, FOREGROUND_TEXTURE))
        else:
            fg_size = (fg_texture.blueprint_get_size_x(), fg_texture.blueprint_get_size_y())
            if fg_size != FOREGROUND_TEXTURE_SIZE:
                failures.append("%s texture size %sx%s != %dx%d" % (
                    FOREGROUND_LABEL, fg_size[0], fg_size[1],
                    FOREGROUND_TEXTURE_SIZE[0], FOREGROUND_TEXTURE_SIZE[1]))
            if fg_mic_asset is not None:
                fg_param = unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(
                    fg_mic_asset, "BaseTex")
                if fg_param is None or normalize_object_path(fg_param.get_path_name()) != FOREGROUND_TEXTURE:
                    failures.append("%s MIC BaseTex %s != %s" % (
                        FOREGROUND_LABEL, fg_param.get_path_name() if fg_param else "none", FOREGROUND_TEXTURE))
        foreground_note = "%s(%s)" % (FOREGROUND_LABEL, "attached" if fg_attached else "free")

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
world_settings = world.get_world_settings() if world else None
mode = world_settings.get_editor_property("default_game_mode") if world_settings else None
mode_name = mode.get_name() if mode else "none"
if mode_name != "LXJLoginGameMode":
    failures.append("default game mode is %s, expected LXJLoginGameMode" % mode_name)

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

# LXJ-746: every planned prop MIC must hang under the new-client Unlit masters (no lit
# M_Moxiang_Building parent) and both masters must be MSM_UNLIT.
for entry in plan["material_assets"]:
    mic = unreal.EditorAssetLibrary.load_asset(entry["asset"]) if \
        unreal.EditorAssetLibrary.does_asset_exist(entry["asset"]) else None
    expected_parent = PROP_UNLIT_MASKED_MASTER if entry.get("masked") else PROP_UNLIT_MASTER
    if mic is None or not isinstance(mic, unreal.MaterialInstanceConstant):
        failures.append("prop MIC missing: %s" % entry["asset"])
        continue
    parent = mic.get_editor_property("parent")
    parent_name = parent.get_name() if parent else "none"
    if parent_name != expected_parent:
        failures.append("prop MIC %s parent %s != %s" % (entry["name"], parent_name, expected_parent))
for master_name in (PROP_UNLIT_MASTER, PROP_UNLIT_MASKED_MASTER):
    master = unreal.EditorAssetLibrary.load_asset("/Game/Moxiang/" + master_name) if \
        unreal.EditorAssetLibrary.does_asset_exist("/Game/Moxiang/" + master_name) else None
    if master is None or not isinstance(master, unreal.Material):
        failures.append("prop unlit master missing: %s" % master_name)
    elif master.get_editor_property("shading_model") != unreal.MaterialShadingModel.MSM_UNLIT:
        failures.append("prop unlit master %s shading_model != MSM_UNLIT" % master_name)

expected_actors = (len(arch_labels) + len(expected_prop_labels) + 1 + len(EXPECTED_LIGHTS)
                   + 1 + 1 + 1)
if len(actors) != expected_actors:
    failures.append("actor count %d != %d (20 arch + 36 props + terrain + %d lights + camera + weather + foreground)" % (
        len(actors), expected_actors, len(EXPECTED_LIGHTS)))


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

print("LOGIN_SCENE: %s failures=%d | level=%s mode=%s arch=%d/%d props=%d/%d lights=%d camera=%s actors=%d" % (
    "PASS" if not failures else "FAIL", len(failures), LEVEL.rsplit("/", 1)[-1], mode_name,
    sum(1 for label in arch_labels if label in by_label), len(arch_labels),
    len(actual_prop_labels), len(expected_prop_labels), len(EXPECTED_LIGHTS), camera_note,
    len(actors)))
print("INFO anim=%d/%d static=%d/%d prop_ok=%d mesh_ok=%d/%d skel_mesh_ok=%d/%d weather=%s foreground=%s pp=%s ground_emissive=%s" % (
    anim_ok, anim_plan["animated"], static_ok, anim_plan["static"], prop_ok, mesh_ok,
    static_mesh_total, skeletal_mesh_ok, skeletal_mesh_total, weather_note, foreground_note,
    pp_note, ground_emissive))
for failure in failures[:40]:
    print("FAIL", failure)
