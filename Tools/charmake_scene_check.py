"""Read back L_CharMake: 103 arch (20 groups) + 36 login props + terrain + preview + game mode.

Run inside the editor with PIE stopped:
    bash Tools/uepy.sh Tools/charmake_scene_check.py
Expected: CHARMAKE_SCENE: PASS failures=0

Checks:
  * all 20 arch actors from Assets/Moxiang/ue_import/103_arch.json exist;
  * terrain actor, preview stand-in at (2000,-2750,0) with the CreationPreview tag, no stale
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
TERRAIN = "MX_LZ_103_TERRAIN"
PREVIEW = "MX_CREATION_PREVIEW"
SPOT = (2000.0, -2750.0, 0.0)
PROP_PREFIX = "MX_LZ_103_PROP_"


def normalize_object_path(path):
    text = str(path)
    if "." in text.rsplit("/", 1)[-1]:
        return text.rsplit(".", 1)[0]
    return text


levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
levels.load_level(LEVEL)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
by_label = {actor.get_actor_label(): actor for actor in actors}
failures = []

manifest = json.load(open(MANIFEST, encoding="utf-8"))
arch_labels = [group["label"] for group in manifest["groups"]]
for label in arch_labels:
    if label not in by_label:
        failures.append("missing arch actor %s" % label)

preview = by_label.get(PREVIEW)
if preview is None:
    failures.append("missing preview actor %s" % PREVIEW)
else:
    location = preview.get_actor_location()
    if (abs(location.x - SPOT[0]) > 1.0 or abs(location.y - SPOT[1]) > 1.0
            or abs(location.z - SPOT[2]) > 1.0):
        failures.append("preview at %.1f,%.1f,%.1f expected %.0f,%.0f,%.0f" % (
            location.x, location.y, location.z, SPOT[0], SPOT[1], SPOT[2]))
    if not any(str(tag) == "CreationPreview" for tag in preview.tags):
        failures.append("preview lacks the CreationPreview tag")
if TERRAIN not in by_label:
    failures.append("missing terrain actor %s" % TERRAIN)
for stale in ("MX_CREATION_CHARACTER",):
    if stale in by_label:
        failures.append("stale actor %s" % stale)

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
world_settings = world.get_world_settings() if world else None
mode = world_settings.get_editor_property("default_game_mode") if world_settings else None
mode_name = mode.get_name() if mode else "none"
if mode_name != "LXJCharMakeGameMode":
    failures.append("default game mode is %s, expected LXJCharMakeGameMode" % mode_name)

plan = json.load(open(PLAN, encoding="utf-8"))
expected_prop_labels = {row["label"] for row in plan["placements"]}
actual_prop_labels = {label for label in by_label if label.startswith(PROP_PREFIX)}
for label in sorted(expected_prop_labels - actual_prop_labels):
    failures.append("missing prop actor %s" % label)
for label in sorted(actual_prop_labels - expected_prop_labels):
    failures.append("extra prop actor %s" % label)

prop_ok = 0
for row in plan["placements"]:
    actor = by_label.get(row["label"])
    if actor is None:
        continue
    if actor.get_class().get_name() != "StaticMeshActor":
        failures.append("%s is not a StaticMeshActor" % row["label"])
        continue
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component is None:
        failures.append("%s has no StaticMeshComponent" % row["label"])
        continue
    mesh = component.get_editor_property("static_mesh")
    mesh_path = normalize_object_path(mesh.get_path_name()) if mesh else "none"
    location = actor.get_actor_location()
    rotation = actor.get_actor_rotation()
    scale = actor.get_actor_scale3d()
    cast_shadow = bool(component.get_editor_property("cast_shadow"))
    here = [round(location.x, 4), round(location.y, 4), round(location.z, 4)]
    row_problems = 0
    if mesh_path != normalize_object_path(row["mesh_asset"]):
        failures.append("%s mesh %s != %s" % (row["label"], mesh_path, row["mesh_asset"]))
        row_problems += 1
    if any(abs(a - b) > 0.01 for a, b in zip(here, row["location"])):
        failures.append("%s location %s != %s" % (row["label"], here, row["location"]))
        row_problems += 1
    if (abs(rotation.roll) > 0.01 or abs(rotation.pitch) > 0.01
            or min((rotation.yaw - row["rotation"][2]) % 360.0,
                   (row["rotation"][2] - rotation.yaw) % 360.0) > 0.01):
        failures.append("%s rotation roll=%.2f pitch=%.2f yaw=%.2f != %s" % (
            row["label"], rotation.roll, rotation.pitch, rotation.yaw, row["rotation"]))
        row_problems += 1
    scl = [scale.x, scale.y, scale.z]
    if any(abs(a - b) > 0.0001 for a, b in zip(scl, row["scale"])):
        failures.append("%s scale %s != %s" % (row["label"], scl, row["scale"]))
        row_problems += 1
    if cast_shadow != bool(row["cast_shadow"]):
        failures.append("%s cast_shadow %s != %s" % (row["label"], cast_shadow, row["cast_shadow"]))
        row_problems += 1
    if row_problems == 0:
        prop_ok += 1

mesh_ok = 0
for model in plan["models"]:
    mesh = unreal.EditorAssetLibrary.load_asset(model["mesh_asset"])
    if mesh is None or not isinstance(mesh, unreal.StaticMesh):
        failures.append("prop mesh missing: %s" % model["mesh_asset"])
        continue
    by_name = {}
    for entry in model["materials"]:
        by_name[entry["slot_name"].lower()] = normalize_object_path(entry["mic_asset"])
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

print("level=%s actors=%d arch=%d/%d props=%d/%d prop_ok=%d mesh_ok=%d/%d preview=%s mode=%s" % (
    LEVEL, len(actors), sum(1 for label in arch_labels if label in by_label), len(arch_labels),
    len(actual_prop_labels), len(expected_prop_labels), prop_ok, mesh_ok, len(plan["models"]),
    preview is not None, mode_name))
print("CHARMAKE_SCENE: %s failures=%d" % ("PASS" if not failures else "FAIL", len(failures)))
for failure in failures[:40]:
    print("FAIL", failure)
