"""LXJ-527: verify the L_CharSelect map-97 static architecture scene (editor-side readback).

Run in the editor (loads L_CharSelect if needed):
    bash Tools/uepy.sh Tools/select_scene97_check.py
Expected: SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode arch=18/18 ...
"""

import json
import os

import unreal

ROOT = "C:/Users/tk/Desktop/lingxujie"
ARCH_JSON = os.path.join(ROOT, "Assets", "Moxiang", "ue_import", "97_arch.json")
LEVEL = "/Game/Maps/L_CharSelect"
MESH_PREFIX = "SM_LZ_97_ARCH_"
TEX_PREFIX = "T_LZ_97_ARCH_"
MAT_PREFIX = "M_LZ_97_ARCH_"
LABEL_PREFIX = "MX_LZ_97_ARCH_"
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
check(len(actors) == 23, "actors=%d != 23" % len(actors))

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

for label in by_label:
    check(not label.startswith("MX_AR_97"), "legacy actor present: %s" % label)
    check(label != "AR_97", "legacy actor present: AR_97")

if failures == 0:
    print("SELECT_SCENE97: PASS failures=0 | level=L_CharSelect mode=LXJSelectGameMode "
          "arch=%d/18 lights=Sun,SkyLight,SkyAtmosphere,HeightFog camera=%s(PLAYER0) actors=%d"
          % (arch_ok, CAMERA_LABEL, len(actors)))
else:
    print("SELECT_SCENE97: FAIL failures=%d | %s" % (failures, " | ".join(notes[:20])))
