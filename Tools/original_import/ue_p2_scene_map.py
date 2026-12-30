"""P2-02 (LXJ-715) headless UE map construction for the 103 props staging sample.

Runs headless in UnrealEditor-Cmd.exe -run=pythonscript. Reads
Saved/OriginalClient/p2-02/map/run-spec.json and creates the isolated map
/Game/Maps/OriginalClient/L_OriginalClient_P2Scene via official editor APIs:
LevelEditorSubsystem.new_level / EditorActorSubsystem.spawn_actor_from_class
(unreal.StaticMeshActor, unreal.CameraActor, unreal.DirectionalLight,
unreal.SkyLight) + save_current_level. Writes
Saved/OriginalClient/p2-02/map/map-output.json. 36 StaticMeshActors carry the
103.map placement transforms (location cm, yaw, scale (sx,sz,sy)); the camera is
diagnostic only (no original camera/FOV/height claim). Never touches existing
maps, never creates placeholder assets, never imports or saves any other asset.
"""
from __future__ import annotations

import json
import traceback
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[2]
SPEC_REL = "Saved/OriginalClient/p2-02/map/run-spec.json"
OUT_REL = "Saved/OriginalClient/p2-02/map/map-output.json"
OUT_PATH = ROOT / OUT_REL
ALLOWED_MAP_ROOT = "/Game/Maps/OriginalClient/"
ALLOWED_MESH_ROOT = "/Game/OriginalClient/P2/scene103/"
MARKER = "P2_SCENE_UE_MAP"


def log(text) -> None:
    unreal.log("[LingXuJie] P2_SCENE_UE_MAP: " + str(text))


def vec(v):
    return [float(v.x), float(v.y), float(v.z)]


def actor_rot(v):
    return [float(v.pitch), float(v.yaw), float(v.roll)]


def actor_record(actor):
    return {
        "label": str(actor.get_actor_label()),
        "class": str(actor.get_class().get_name()),
        "object_path": str(actor.get_path_name()),
        "location": vec(actor.get_actor_location()),
        "rotation": actor_rot(actor.get_actor_rotation()),
        "scale": vec(actor.get_actor_scale3d()),
    }


def main() -> None:
    out = {
        "schema_version": 1,
        "card": "LXJ-715",
        "ok": False,
        "method": "LevelEditorSubsystem.new_level + EditorActorSubsystem.spawn_actor_from_class + save_current_level",
        "engine_version": None,
        "package_path": None,
        "umap_rel": None,
        "created_level": False,
        "saved": False,
        "actors": [],
        "static_mesh_actor_count": 0,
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
        actor_specs = spec.get("actors", [])
        cam_spec = spec.get("diagnostic_camera", {})
        light_specs = spec.get("lights", [])
        placeholder_roots = [str(x) for x in spec.get("placeholder_asset_roots", [])]
        if not isinstance(actor_specs, list) or len(actor_specs) != 36:
            raise RuntimeError("run-spec actors must be a list of 36 placements, got %r" % (len(actor_specs) if isinstance(actor_specs, list) else actor_specs))
        if not package_path.startswith(ALLOWED_MAP_ROOT) or ".." in package_path:
            raise RuntimeError("unsafe map package path: %s" % package_path)
        if unreal.EditorAssetLibrary.does_asset_exist(package_path):
            raise RuntimeError("map already exists; refusing to overwrite: %s" % package_path)
        if "/Engine/BasicShapes/" in " ".join(placeholder_roots):
            pass
        # Load every mesh first and fail closed on any missing / non-P2 / placeholder asset
        meshes = {}
        for item in actor_specs:
            mesh_path = str(item["mesh"])
            if not mesh_path.startswith(ALLOWED_MESH_ROOT):
                raise RuntimeError("mesh outside P2 scene103 root: %s" % mesh_path)
            for bad in placeholder_roots:
                if bad and bad in mesh_path:
                    raise RuntimeError("placeholder mesh root referenced: %s" % mesh_path)
            if mesh_path not in meshes:
                mesh = unreal.load_asset(mesh_path)
                if mesh is None or not isinstance(mesh, unreal.StaticMesh):
                    raise RuntimeError("P2 scene mesh not loadable: %r" % mesh_path)
                meshes[mesh_path] = mesh
        log("loaded %d unique scene meshes" % len(meshes))

        levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        actors_sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        if levels is None or actors_sub is None:
            raise RuntimeError("editor subsystems unavailable (LevelEditorSubsystem=%r EditorActorSubsystem=%r)" % (levels, actors_sub))
        created = bool(levels.new_level(package_path))
        out["created_level"] = created
        log("new_level(%s) -> %s" % (package_path, created))
        if not created:
            raise RuntimeError("LevelEditorSubsystem.new_level returned False")

        for item in actor_specs:
            mesh = meshes[str(item["mesh"])]
            loc = item["location_cm"]
            rot = item["rotation"]
            roll = float(rot[0])
            pitch = float(rot[1])
            yaw = float(rot[2])
            actor = actors_sub.spawn_actor_from_class(
                unreal.StaticMeshActor,
                unreal.Vector(float(loc[0]), float(loc[1]), float(loc[2])),
                unreal.Rotator(pitch=pitch, yaw=yaw, roll=roll),
            )
            if actor is None:
                raise RuntimeError("could not spawn StaticMeshActor for %s" % item["label"])
            actor.set_actor_label(str(item["label"]))
            scale = item["scale"]
            actor.set_actor_scale3d(unreal.Vector(float(scale[0]), float(scale[1]), float(scale[2])))
            component = actor.get_component_by_class(unreal.StaticMeshComponent)
            if component is None:
                raise RuntimeError("spawned StaticMeshActor has no StaticMeshComponent: %s" % item["label"])
            component.set_static_mesh(mesh)
            component.set_editor_property("cast_shadow", bool(item.get("cast_shadow", True)))
            record = actor_record(actor)
            record["mesh"] = mesh.get_path_name()
            record["cast_shadow"] = bool(component.get_editor_property("cast_shadow"))
            out["actors"].append(record)
            out["static_mesh_actor_count"] += 1
        log("spawned %d StaticMeshActors" % out["static_mesh_actor_count"])

        cam_label = str(cam_spec.get("label", "P2_SceneDiagCamera"))
        cam_loc = cam_spec.get("location", [21000.0, -1200.0, 2200.0])
        cam_rot = cam_spec.get("rotation", [-25.0, 180.0, 0.0])
        camera = actors_sub.spawn_actor_from_class(
            unreal.CameraActor,
            unreal.Vector(float(cam_loc[0]), float(cam_loc[1]), float(cam_loc[2])),
            unreal.Rotator(pitch=float(cam_rot[0]), yaw=float(cam_rot[1]), roll=float(cam_rot[2])),
        )
        if camera is None:
            raise RuntimeError("could not spawn diagnostic CameraActor")
        camera.set_actor_label(cam_label)
        out["diagnostic_camera"] = {
            "label": str(camera.get_actor_label()),
            "class": str(camera.get_class().get_name()),
            "object_path": str(camera.get_path_name()),
            "location": vec(camera.get_actor_location()),
            "rotation": actor_rot(camera.get_actor_rotation()),
            "diagnostic_only": True,
            "original_camera_or_fov_claim": False,
        }
        out["actors"].append(actor_record(camera))

        for light_spec in light_specs:
            label = str(light_spec.get("label", "P2_SceneDiagLight"))
            kind = str(light_spec.get("kind", "directional"))
            if kind == "directional":
                light = actors_sub.spawn_actor_from_class(
                    unreal.DirectionalLight, unreal.Vector(0.0, 0.0, 900.0),
                    unreal.Rotator(pitch=-40.0, yaw=35.0, roll=0.0))
            else:
                light = actors_sub.spawn_actor_from_class(
                    unreal.SkyLight, unreal.Vector(0.0, 0.0, 400.0), unreal.Rotator(0.0, 0.0, 0.0))
            if light is None:
                raise RuntimeError("could not spawn light %s" % label)
            light.set_actor_label(label)
            out["lights"].append({"label": str(light.get_actor_label()), "class": str(light.get_class().get_name())})
            out["actors"].append(actor_record(light))

        saved = bool(levels.save_current_level())
        out["saved"] = saved
        log("save_current_level -> %s" % saved)
        if not saved:
            raise RuntimeError("save_current_level returned False")
        out["ok"] = True
        log("%s: DONE actors=%d static_mesh=%d" % (MARKER, len(out["actors"]), out["static_mesh_actor_count"]))
    except Exception as exc:  # noqa: BLE001
        out["errors"].append("%s: %s" % (type(exc).__name__, exc))
        out["traceback"] = traceback.format_exc()
        log("%s: FAILED %s: %s" % (MARKER, type(exc).__name__, exc))
        unreal.log_error("[LingXuJie] %s: FAILED %s" % (MARKER, out["traceback"]))
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=2)
    if not out["ok"]:
        raise RuntimeError("P2 scene map failed: %s" % out["errors"])


if __name__ == "__main__":
    main()
