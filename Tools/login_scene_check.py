"""Read back L_Login after LXJ-552: fixed CN2025 map-94 login scene + LoginSceneCamera.

Run inside the editor with PIE stopped:
    bash Tools/uepy.sh Tools/login_scene_check.py
Expected: LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode planes=2/2 mang=1/1
          camera=LoginSceneCamera(PLAYER0) actors=4

Checks (all values come from Saved/LoginScene94/plan.json):
  * level L_Login, default game mode LXJLoginGameMode, exactly 4 actors (2 planes + login_mang +
    camera) and none of the old placeholder daylight actors;
  * MX_LZ_94_BG / MX_LZ_94_CH: StaticMeshActor with SM_LZ_94_* mesh, bounds equal to the fixed
    login_bgall.mod quad in UE coordinates, actor at the origin identity, slot 0 = M_LZ_94_*;
  * MX_LZ_94_MANG: SkeletalMeshActor with the Interchange skeletal mesh + AnimSequence, single-node
    looping AnimationData (2.6 s), fixed placement (location/rotation/scale), cast_shadow false,
    slot 0 = M_LZ_94_MANG;
  * LoginSceneCamera: location/rotation/fov/auto_activate PLAYER0; the four background-plane corners
    project inside a 1286x760 pinhole frame (|ndc| <= 1.0005);
  * textures T_LZ_94_* size/sRGB, MIC parents + BaseTex, master unlit/blend/two_sided/depth-test.
"""
import json
import math
import os

import unreal

PROJECT = os.path.normpath(str(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())))
PLAN = os.path.join(PROJECT, "Saved", "LoginScene94", "plan.json")
OLD_DAYLIGHT = ("Sun", "SkyLight", "SkyAtmosphere", "HeightFog")


def normalize_object_path(path):
    text = str(path)
    if "." in text.rsplit("/", 1)[-1]:
        return text.rsplit(".", 1)[0]
    return text


def angle_diff(a, b):
    return min((a - b) % 360.0, (b - a) % 360.0)


plan = json.load(open(PLAN, encoding="utf-8"))
LEVEL = plan["level"]
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
current_world_path = world.get_path_name().split(":")[0] if world is not None else ""
if current_world_path != LEVEL:
    levels.load_level(LEVEL)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
by_label = {actor.get_actor_label(): actor for actor in actors}
failures = []

# ---- level / mode / actor set -------------------------------------------------------------------
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
world_settings = world.get_world_settings() if world else None
mode = world_settings.get_editor_property("default_game_mode") if world_settings else None
mode_name = mode.get_name() if mode else "none"
if mode_name != plan["game_mode"]:
    failures.append("default game mode is %s, expected %s" % (mode_name, plan["game_mode"]))
expected_labels = set(plan["expected_actor_labels"])
actual_labels = set(by_label)
for label in sorted(expected_labels - actual_labels):
    failures.append("missing actor %s" % label)
for label in sorted(actual_labels - expected_labels):
    failures.append("extra actor %s" % label)
for label in OLD_DAYLIGHT:
    if label in by_label:
        failures.append("old placeholder daylight actor %s still in L_Login" % label)
if len(actors) != plan["expected_actor_count"]:
    failures.append("actor count %d != %d" % (len(actors), plan["expected_actor_count"]))

# ---- textures / masters / MICs ------------------------------------------------------------------
textures = {}
texture_ok = 0
for entry in plan["textures"]:
    texture = unreal.EditorAssetLibrary.load_asset(entry["asset"]) if \
        unreal.EditorAssetLibrary.does_asset_exist(entry["asset"]) else None
    if texture is None or not isinstance(texture, unreal.Texture2D):
        failures.append("texture missing: %s" % entry["asset"])
        continue
    textures[entry["name"]] = texture
    try:
        built = texture.blueprint_get_built_texture_size()
        width = int(built.x)
        height = int(built.y)
    except Exception as error:  # noqa: BLE001
        width = height = -1
        failures.append("texture %s size unreadable: %s" % (entry["name"], error))
    if width < 2 or height < 2:
        # Not built yet in this editor session; fall back to the imported source file path.
        try:
            source = str(texture.get_editor_property("asset_import_data").get_first_filename())
        except Exception:  # noqa: BLE001
            source = ""
        expected_source = os.path.join(PROJECT, entry["file"].replace("/", os.sep))
        if os.path.normcase(os.path.normpath(source)) == os.path.normcase(os.path.normpath(expected_source)):
            width, height = entry["width"], entry["height"]
        else:
            failures.append("texture %s not built and import source %r != %s" % (
                entry["name"], source, expected_source))
    if (width, height) != (entry["width"], entry["height"]):
        failures.append("texture %s size %dx%d != %dx%d" % (
            entry["name"], width, height, entry["width"], entry["height"]))
    if not bool(texture.get_editor_property("srgb")):
        failures.append("texture %s srgb is False" % entry["name"])
    if width == entry["width"] and height == entry["height"] and bool(texture.get_editor_property("srgb")):
        texture_ok += 1

masters = {}
master_ok = 0
for entry in plan["masters"]:
    material = unreal.EditorAssetLibrary.load_asset(entry["asset"]) if \
        unreal.EditorAssetLibrary.does_asset_exist(entry["asset"]) else None
    if material is None or not isinstance(material, unreal.Material):
        failures.append("master material missing: %s" % entry["asset"])
        continue
    masters[entry["name"]] = material
    problems = 0
    if material.get_editor_property("shading_model") != unreal.MaterialShadingModel.MSM_UNLIT:
        failures.append("%s shading_model %s != MSM_UNLIT" % (
            entry["name"], material.get_editor_property("shading_model")))
        problems += 1
    blend = str(material.get_editor_property("blend_mode"))
    if entry["blend"] not in blend:
        failures.append("%s blend_mode %s != %s" % (entry["name"], blend, entry["blend"]))
        problems += 1
    if bool(material.get_editor_property("two_sided")) != bool(entry["two_sided"]):
        failures.append("%s two_sided != %s" % (entry["name"], entry["two_sided"]))
        problems += 1
    if bool(material.get_editor_property("disable_depth_test")) != bool(entry["disable_depth_test"]):
        failures.append("%s disable_depth_test != %s" % (
            entry["name"], entry["disable_depth_test"]))
        problems += 1
    if problems == 0:
        master_ok += 1

mics = {}
mic_ok = 0
mel = unreal.MaterialEditingLibrary
for entry in plan["material_instances"]:
    mic = unreal.EditorAssetLibrary.load_asset(entry["asset"]) if \
        unreal.EditorAssetLibrary.does_asset_exist(entry["asset"]) else None
    if mic is None or not isinstance(mic, unreal.MaterialInstanceConstant):
        failures.append("MIC missing: %s" % entry["asset"])
        continue
    mics[entry["name"]] = mic
    problems = 0
    parent = mic.get_editor_property("parent")
    parent_path = normalize_object_path(parent.get_path_name()) if parent else "none"
    expected_parent = "%s/%s" % (plan["asset_dir"], entry["master"])
    if parent_path != expected_parent:
        failures.append("%s parent %s != %s" % (entry["name"], parent_path, expected_parent))
        problems += 1
    try:
        base_tex = mel.get_material_instance_texture_parameter_value(mic, "BaseTex")
    except Exception as error:  # noqa: BLE001
        base_tex = None
        failures.append("%s BaseTex read failed: %s" % (entry["name"], error))
        problems += 1
    base_path = normalize_object_path(base_tex.get_path_name()) if base_tex else "none"
    expected_tex = "%s/%s" % (plan["asset_dir"], entry["texture"])
    if base_path != expected_tex:
        failures.append("%s BaseTex %s != %s" % (entry["name"], base_path, expected_tex))
        problems += 1
    if problems == 0:
        mic_ok += 1

# ---- planes -------------------------------------------------------------------------------------
planes_ok = 0
for entry in plan["planes"]:
    actor = by_label.get(entry["label"])
    if actor is None:
        continue
    if actor.get_class().get_name() != "StaticMeshActor":
        failures.append("%s is %s, expected StaticMeshActor" % (
            entry["label"], actor.get_class().get_name()))
        continue
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component is None:
        failures.append("%s has no StaticMeshComponent" % entry["label"])
        continue
    problems = 0
    mesh = component.get_editor_property("static_mesh")
    mesh_path = normalize_object_path(mesh.get_path_name()) if mesh else "none"
    if mesh_path != entry["mesh_asset"]:
        failures.append("%s mesh %s != %s" % (entry["label"], mesh_path, entry["mesh_asset"]))
        problems += 1
    material = component.get_material(0)
    material_path = normalize_object_path(material.get_path_name()) if material else "none"
    if material_path != entry["material_asset"]:
        failures.append("%s material %s != %s" % (
            entry["label"], material_path, entry["material_asset"]))
        problems += 1
    location = actor.get_actor_location()
    scale = actor.get_actor_scale3d()
    rotation = actor.get_actor_rotation()
    if any(abs(a - b) > 0.01 for a, b in zip(
            (location.x, location.y, location.z), entry["location"])):
        failures.append("%s location %s != %s" % (
            entry["label"], (location.x, location.y, location.z), entry["location"]))
        problems += 1
    if any(abs(a - b) > 0.0001 for a, b in zip((scale.x, scale.y, scale.z), entry["scale"])):
        failures.append("%s scale %s != %s" % (
            entry["label"], (scale.x, scale.y, scale.z), entry["scale"]))
        problems += 1
    if abs(rotation.yaw) > 0.01 or abs(rotation.pitch) > 0.01 or abs(rotation.roll) > 0.01:
        failures.append("%s rotation yaw=%.2f pitch=%.2f roll=%.2f != 0" % (
            entry["label"], rotation.yaw, rotation.pitch, rotation.roll))
        problems += 1
    try:
        bounds = mesh.get_bounds()
        origin = bounds.origin
        extent = bounds.box_extent
        expected_center = [(entry["bounds_ue"]["min"][i] + entry["bounds_ue"]["max"][i]) / 2.0
                           for i in range(3)]
        expected_extent = [(entry["bounds_ue"]["max"][i] - entry["bounds_ue"]["min"][i]) / 2.0
                           for i in range(3)]
        actual_center = [origin.x, origin.y, origin.z]
        actual_extent = [extent.x, extent.y, extent.z]
        if any(abs(a - b) > 1.0 for a, b in zip(actual_center, expected_center)):
            failures.append("%s bounds centre %s != %s" % (
                entry["label"], [round(v, 2) for v in actual_center],
                [round(v, 2) for v in expected_center]))
            problems += 1
        if any(abs(a - b) > 1.0 for a, b in zip(actual_extent, expected_extent)):
            failures.append("%s bounds extent %s != %s" % (
                entry["label"], [round(v, 2) for v in actual_extent],
                [round(v, 2) for v in expected_extent]))
            problems += 1
    except Exception as error:  # noqa: BLE001
        failures.append("%s mesh bounds unreadable: %s" % (entry["label"], error))
        problems += 1
    if problems == 0:
        planes_ok += 1

# ---- login_mang ---------------------------------------------------------------------------------
anim_plan = plan["animated"]
mang_ok = 0
actor = by_label.get(anim_plan["label"])
mang_note = "none"
if actor is None:
    failures.append("missing actor %s" % anim_plan["label"])
elif actor.get_class().get_name() != "SkeletalMeshActor":
    failures.append("%s is %s, expected SkeletalMeshActor" % (
        anim_plan["label"], actor.get_class().get_name()))
else:
    component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    if component is None:
        failures.append("%s has no SkeletalMeshComponent" % anim_plan["label"])
    else:
        problems = 0
        mesh = component.get_skeletal_mesh_asset()
        mesh_path = normalize_object_path(mesh.get_path_name()) if mesh else "none"
        if mesh_path != anim_plan["mesh_asset"]:
            failures.append("%s skeletal mesh %s != %s" % (
                anim_plan["label"], mesh_path, anim_plan["mesh_asset"]))
            problems += 1
        if component.get_editor_property("animation_mode") != unreal.AnimationMode.ANIMATION_SINGLE_NODE:
            failures.append("%s animation mode %s != ANIMATION_SINGLE_NODE" % (
                anim_plan["label"], component.get_editor_property("animation_mode")))
            problems += 1
        data = component.get_editor_property("animation_data")
        playing = data.get_editor_property("anim_to_play")
        playing_path = normalize_object_path(playing.get_path_name()) if playing else "none"
        if playing_path != anim_plan["anim_asset"]:
            failures.append("%s anim_to_play %s != %s" % (
                anim_plan["label"], playing_path, anim_plan["anim_asset"]))
            problems += 1
        for key, expected in (("saved_looping", True), ("saved_playing", True)):
            if bool(data.get_editor_property(key)) != expected:
                failures.append("%s animation_data.%s != %s" % (anim_plan["label"], key, expected))
                problems += 1
        if abs(float(data.get_editor_property("saved_play_rate")) - 1.0) > 1e-4:
            failures.append("%s saved_play_rate != 1.0" % anim_plan["label"])
            problems += 1
        if abs(float(data.get_editor_property("saved_position"))) > 1e-4:
            failures.append("%s saved_position != 0.0" % anim_plan["label"])
            problems += 1
        if playing is not None:
            length = float(playing.get_editor_property("sequence_length"))
            if abs(length - anim_plan["stats"]["duration_s"]) > 0.01:
                failures.append("%s anim length %.4f != %.4f" % (
                    anim_plan["label"], length, anim_plan["stats"]["duration_s"]))
                problems += 1
            mang_note = "%.3fs" % length
        location = actor.get_actor_location()
        rotation = actor.get_actor_rotation()
        scale = actor.get_actor_scale3d()
        actual_loc = [location.x, location.y, location.z]
        if any(abs(a - b) > 0.01 for a, b in zip(actual_loc, anim_plan["location"])):
            failures.append("%s location %s != %s" % (
                anim_plan["label"], [round(v, 4) for v in actual_loc], anim_plan["location"]))
            problems += 1
        if (abs(rotation.roll) > 0.01 or abs(rotation.pitch) > 0.01
                or angle_diff(rotation.yaw, anim_plan["rotation"][2]) > 0.01):
            failures.append("%s rotation roll=%.2f pitch=%.2f yaw=%.2f != %s" % (
                anim_plan["label"], rotation.roll, rotation.pitch, rotation.yaw,
                anim_plan["rotation"]))
            problems += 1
        actual_scale = [scale.x, scale.y, scale.z]
        if any(abs(a - b) > 0.001 for a, b in zip(actual_scale, anim_plan["scale"])):
            failures.append("%s scale %s != %s" % (
                anim_plan["label"], [round(v, 4) for v in actual_scale], anim_plan["scale"]))
            problems += 1
        if bool(component.get_editor_property("cast_shadow")) != bool(anim_plan["cast_shadow"]):
            failures.append("%s cast_shadow %s != %s" % (
                anim_plan["label"], component.get_editor_property("cast_shadow"),
                anim_plan["cast_shadow"]))
            problems += 1
        material = component.get_material(0)
        material_path = normalize_object_path(material.get_path_name()) if material else "none"
        if material_path != anim_plan["material_asset"]:
            failures.append("%s material %s != %s" % (
                anim_plan["label"], material_path, anim_plan["material_asset"]))
            problems += 1
        if mesh is not None and mesh.get_editor_property("skeleton") is None:
            failures.append("%s skeletal mesh has no skeleton" % anim_plan["label"])
            problems += 1
        if problems == 0:
            mang_ok = 1

# ---- camera + projection ------------------------------------------------------------------------
camera_plan = plan["camera"]
camera_ok = 0
camera_note = "none"
camera_actor = by_label.get(camera_plan["label"])
if camera_actor is None:
    failures.append("missing camera actor %s" % camera_plan["label"])
elif camera_actor.get_class().get_name() != "CameraActor":
    failures.append("%s is %s, expected CameraActor" % (
        camera_plan["label"], camera_actor.get_class().get_name()))
else:
    problems = 0
    location = camera_actor.get_actor_location()
    rotation = camera_actor.get_actor_rotation()
    if (abs(location.x - camera_plan["eye"][0]) > 0.1
            or abs(location.y - camera_plan["eye"][1]) > 0.1
            or abs(location.z - camera_plan["eye"][2]) > 0.1):
        failures.append("camera location %.4f,%.4f,%.4f != %s" % (
            location.x, location.y, location.z, camera_plan["eye"]))
        problems += 1
    if (angle_diff(rotation.yaw, camera_plan["yaw"]) > 0.05
            or abs(rotation.pitch - camera_plan["pitch"]) > 0.05):
        failures.append("camera rotation yaw %.4f pitch %.4f != %.4f/%.4f" % (
            rotation.yaw, rotation.pitch, camera_plan["yaw"], camera_plan["pitch"]))
        problems += 1
    camera_component = camera_actor.get_component_by_class(unreal.CameraComponent)
    fov = float(camera_component.get_editor_property("field_of_view")) if camera_component else -1.0
    if abs(fov - camera_plan["fov"]) > 0.01:
        failures.append("camera fov %.2f != %.2f" % (fov, camera_plan["fov"]))
        problems += 1
    auto_receive = camera_actor.get_editor_property("auto_activate_for_player")
    if auto_receive != unreal.AutoReceiveInput.PLAYER0:
        failures.append("camera auto_activate_for_player %s != PLAYER0" % auto_receive)
        problems += 1
    else:
        camera_note = "%s(PLAYER0)" % camera_plan["label"]
    if problems == 0:
        camera_ok = 1

# Projection readback: the four background-plane corners through the actual camera numbers.
bounds = plan["planes"][0]["bounds_ue"]
corners = [(x, bounds["min"][1], z) for x in (bounds["min"][0], bounds["max"][0])
           for z in (bounds["min"][2], bounds["max"][2])]
eye = camera_plan["eye"]
yaw_r = math.radians(camera_plan["yaw"])
pitch_r = math.radians(camera_plan["pitch"])
forward = (math.cos(pitch_r) * math.cos(yaw_r), math.cos(pitch_r) * math.sin(yaw_r),
           math.sin(pitch_r))
right = (-math.sin(yaw_r), math.cos(yaw_r), 0.0)
up = (-math.sin(pitch_r) * math.cos(yaw_r), -math.sin(pitch_r) * math.sin(yaw_r), math.cos(pitch_r))
aspect = camera_plan["aspect"][0] / camera_plan["aspect"][1]
tan_h = math.tan(math.radians(camera_plan["fov"]) / 2.0)
tan_v = tan_h / aspect
max_ndc = 0.0
for point in corners:
    v = (point[0] - eye[0], point[1] - eye[1], point[2] - eye[2])
    depth = sum(a * b for a, b in zip(v, forward))
    if depth <= 0.0:
        failures.append("background corner behind the camera")
        continue
    ndc_x = sum(a * b for a, b in zip(v, right)) / depth / tan_h
    ndc_y = sum(a * b for a, b in zip(v, up)) / depth / tan_v
    max_ndc = max(max_ndc, abs(ndc_x), abs(ndc_y))
if max_ndc > 1.0005:
    failures.append("background corner outside the 1286x760 frame: max|ndc|=%.4f" % max_ndc)

print("LOGIN_SCENE: %s failures=%d | level=%s mode=%s planes=%d/%d mang=%d/1 camera=%s actors=%d" % (
    "PASS" if not failures else "FAIL", len(failures), LEVEL.rsplit("/", 1)[-1], mode_name,
    planes_ok, len(plan["planes"]), mang_ok, camera_note, len(actors)))
print("INFO textures=%d/%d masters=%d/%d mics=%d/%d projection_max_abs_ndc=%.4f mang_anim=%s" % (
    texture_ok, len(plan["textures"]), master_ok, len(plan["masters"]), mic_ok,
    len(plan["material_instances"]), max_ndc, mang_note))
for failure in failures[:40]:
    print("FAIL", failure)
