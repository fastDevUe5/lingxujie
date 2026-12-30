"""P2-01 (LXJ-714) headless UE map construction, staging only.

Runs inside UnrealEditor-Cmd.exe -run=pythonscript (headless, -nullrhi, hidden).
Reads Saved/OriginalClient/p2-01/map/run-spec.json, creates the isolated map
/Game/Maps/OriginalClient/L_OriginalClient_P2Character via the official
LevelEditorSubsystem.new_level / EditorActorSubsystem.spawn_actor_from_class
APIs and saves it with save_current_level. Writes
Saved/OriginalClient/p2-01/map/map-output.json. Never touches any existing
map, never creates placeholder assets, never adds a camera/FOV claim.
"""
import json
import traceback
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[2]
SPEC_REL = "Saved/OriginalClient/p2-01/map/run-spec.json"
OUT_REL = "Saved/OriginalClient/p2-01/map/map-output.json"
ALLOWED_MAP_ROOT = "/Game/Maps/OriginalClient/"


def log(text):
    unreal.log("[LingXuJie] P2_UE_MAP: " + str(text))


def write_out(doc):
    path = ROOT / OUT_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(doc, handle, ensure_ascii=False, indent=2)


def vec(v):
    return [float(v.x), float(v.y), float(v.z)]


def actor_record(actor):
    return {
        "label": str(actor.get_actor_label()),
        "class": str(actor.get_class().get_name()),
        "object_path": str(actor.get_path_name()),
        "location": vec(actor.get_actor_location()),
    }


def main():
    out = {
        "schema_version": 1,
        "card": "LXJ-714",
        "ok": False,
        "method": "LevelEditorSubsystem.new_level + EditorActorSubsystem.spawn_actor_from_class + save_current_level",
        "engine_version": None,
        "package_path": None,
        "umap_rel": None,
        "created_level": False,
        "saved": False,
        "actors": [],
        "skeletal_mesh_actor": None,
        "diagnostic_camera": None,
        "lights": [],
        "placeholder_refs": [],
        "errors": [],
    }
    try:
        out["engine_version"] = str(unreal.SystemLibrary.get_engine_version())
        spec_path = ROOT / SPEC_REL
        if not spec_path.is_file():
            raise RuntimeError("missing map run-spec: %s" % spec_path)
        with spec_path.open("r", encoding="utf-8") as handle:
            spec = json.load(handle)
        package_path = str(spec.get("package_path", ""))
        out["package_path"] = package_path
        out["umap_rel"] = str(spec.get("umap_rel", ""))
        mesh_spec = spec.get("skeletal_mesh_actor", {})
        cam_spec = spec.get("diagnostic_camera", {})
        light_labels = [str(x) for x in spec.get("lights", [])]
        if not package_path.startswith(ALLOWED_MAP_ROOT) or ".." in package_path:
            raise RuntimeError("unsafe map package path: %s" % package_path)
        if unreal.EditorAssetLibrary.does_asset_exist(package_path):
            raise RuntimeError("map already exists; refusing to overwrite: %s" % package_path)
        mesh = unreal.load_asset(str(mesh_spec.get("mesh", "")))
        anim = unreal.load_asset(str(mesh_spec.get("animation", "")))
        if mesh is None or not isinstance(mesh, unreal.SkeletalMesh):
            raise RuntimeError("P2 skeletal mesh asset not loadable: %r" % mesh_spec.get("mesh"))
        if anim is None or not isinstance(anim, unreal.AnimSequence):
            raise RuntimeError("P2 animation asset not loadable: %r" % mesh_spec.get("animation"))
        if "/Game/OriginalClient/P2/" not in mesh.get_path_name() or "/Game/OriginalClient/P2/" not in anim.get_path_name():
            raise RuntimeError("mesh/animation are not P2 packages")
        log("mesh=%s anim=%s" % (mesh.get_path_name(), anim.get_path_name()))

        levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        actors_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        if levels is None or actors_sub is None:
            raise RuntimeError("editor subsystems unavailable (LevelEditorSubsystem=%r EditorActorSubsystem=%r)" % (levels, actors_sub))
        created = bool(levels.new_level(package_path))
        out["created_level"] = created
        log("new_level(%s) -> %s" % (package_path, created))
        if not created:
            raise RuntimeError("LevelEditorSubsystem.new_level returned False")

        actor = actors_sub.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0.0, 0.0, 0.0), unreal.Rotator(0.0, 0.0, 0.0))
        if actor is None:
            raise RuntimeError("could not spawn SkeletalMeshActor")
        actor.set_actor_label(str(mesh_spec.get("label", "P2_Boss01_Sample")))
        component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
        if component is None:
            raise RuntimeError("spawned SkeletalMeshActor has no SkeletalMeshComponent")
        component.set_skeletal_mesh_asset(mesh)
        component.set_editor_property("override_materials", [])
        # Official persisted single-node animation path (SkeletalMeshComponent.h:1339):
        # OverrideAnimationData writes FSingleAnimationPlayData (AnimationData) and
        # switches to AnimationSingleNode; it is serialized with the saved map.
        # (SetAnimation/SetAnimationAsset on the instance does not persist AnimToPlay.)
        try:
            component.override_animation_data(anim, True, True, 0.0, 1.0)
        except TypeError:
            component.override_animation_data(anim, True, True)
        instance = component.get_anim_instance()
        anim_data = component.get_editor_property("animation_data")
        out["skeletal_mesh_actor"] = {
            "label": str(actor.get_actor_label()),
            "class": str(actor.get_class().get_name()),
            "object_path": str(actor.get_path_name()),
            "mesh": mesh.get_path_name(),
            "animation_mode": str(component.get_editor_property("animation_mode")),
            "animation_override_api": "unreal.SkeletalMeshComponent.override_animation_data (SkeletalMeshComponent.h:1339)",
            "animation_data_anim_to_play": (
                anim_data.get_editor_property("anim_to_play").get_path_name()
                if anim_data.get_editor_property("anim_to_play") is not None else None
            ),
            "anim_instance_asset": (
                instance.get_animation_asset().get_path_name()
                if instance is not None and instance.get_animation_asset() is not None else None
            ),
        }
        out["actors"].append(actor_record(actor))
        log("spawned SkeletalMeshActor %s" % actor.get_actor_label())

        cam_label = str(cam_spec.get("label", "P2_DiagCamera"))
        camera = actors_sub.spawn_actor_from_class(
            unreal.CameraActor,
            unreal.Vector(420.0, -120.0, 160.0),
            unreal.Rotator(pitch=-8.0, yaw=-20.0, roll=0.0),
        )
        if camera is None:
            raise RuntimeError("could not spawn diagnostic CameraActor")
        camera.set_actor_label(cam_label)
        out["diagnostic_camera"] = {
            "label": str(camera.get_actor_label()),
            "class": str(camera.get_class().get_name()),
            "object_path": str(camera.get_path_name()),
            "diagnostic_only": True,
            "original_camera_or_fov_claim": False,
        }
        out["actors"].append(actor_record(camera))
        log("spawned CameraActor %s" % camera.get_actor_label())

        for label in light_labels:
            if label == light_spec_sun(light_labels):
                light = actors_sub.spawn_actor_from_class(
                    unreal.DirectionalLight, unreal.Vector(0.0, 0.0, 900.0),
                    unreal.Rotator(pitch=-40.0, yaw=35.0, roll=0.0))
            else:
                light = actors_sub.spawn_actor_from_class(unreal.SkyLight, unreal.Vector(0.0, 0.0, 400.0), unreal.Rotator(0.0, 0.0, 0.0))
            if light is None:
                raise RuntimeError("could not spawn light %s" % label)
            light.set_actor_label(label)
            out["lights"].append({"label": str(light.get_actor_label()), "class": str(light.get_class().get_name())})
            out["actors"].append(actor_record(light))
            log("spawned bridge light %s" % light.get_actor_label())

        saved = bool(levels.save_current_level())
        out["saved"] = saved
        log("save_current_level -> %s" % saved)
        if not saved:
            raise RuntimeError("save_current_level returned False")
        out["ok"] = True
        log("P2_MAP: DONE actors=%d skeletal_mesh=%d" % (len(out["actors"]), 1))
    except Exception as exc:  # noqa: BLE001
        out["errors"].append("%s: %s" % (type(exc).__name__, exc))
        out["traceback"] = traceback.format_exc()
        log("P2_MAP: FAILED %s: %s" % (type(exc).__name__, exc))
        unreal.log_error("[LingXuJie] P2_MAP: FAILED %s" % out["traceback"])
    write_out(out)
    if not out["ok"]:
        raise RuntimeError("P2 map failed: %s" % out["errors"])


def light_spec_sun(labels):
    # first light is the directional sun, second is the sky light
    return labels[0] if labels else ""


if __name__ == "__main__":
    main()
