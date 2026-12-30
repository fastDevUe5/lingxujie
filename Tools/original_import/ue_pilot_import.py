"""Official headless Unreal import/readback for the P1-03 staging pilot.

Run only through Tools/original_import/import_ue.py (which pins the plan and
checks the isolated targets before launching UnrealEditor-Cmd.exe).

The script uses Unreal's official AssetImportTask and Interchange pipeline
override. It imports the two P1-02 glTF staging jobs into isolated
/Game/OriginalClient/P1/<job> paths, saves through the importer, then performs
a read-only registry + load_object readback. It never creates substitute assets.
"""
from __future__ import annotations

import hashlib
import json
import os
import traceback
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[2]
SPEC_PATH = ROOT / "Saved" / "OriginalClient" / "p1-03" / "run-spec.json"
OUT_PATH = ROOT / "Saved" / "OriginalClient" / "p1-03" / "import-output.json"
ALLOWED_ROOT = "/Game/OriginalClient/P1/"


def log(text: str) -> None:
    unreal.log("[LingXuJie] P1_UE_PILOT: " + text)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def asset_data_list(registry, root: str):
    try:
        registry.scan_paths_synchronous([root], True)
    except Exception as exc:  # readback should not hide a scan error as empty
        log("registry scan warning for %s: %s" % (root, exc))
    return list(registry.get_assets_by_path(root, recursive=True))


def asset_info(asset_data) -> dict:
    package = str(asset_data.package_name)
    name = str(asset_data.asset_name)
    class_name = str(asset_data.asset_class_path.asset_name)
    object_path = "%s.%s" % (package, name)
    obj = unreal.load_object(None, object_path)
    if obj is None:
        raise RuntimeError("readback load_object returned None: %s" % object_path)
    info = {
        "package": package,
        "asset_name": name,
        "asset_class": class_name,
        "object_path": obj.get_path_name(),
    }
    if isinstance(obj, unreal.SkeletalMesh):
        skeleton = obj.get_editor_property("skeleton")
        slots = list(obj.get_editor_property("materials"))
        slot_names = [str(entry.get_editor_property("material_slot_name")) for entry in slots]
        slot_bindings = []
        for entry in slots:
            material = entry.get_editor_property("material_interface")
            slot_bindings.append(material.get_path_name() if material is not None else None)
        info["skeleton_path"] = skeleton.get_path_name() if skeleton is not None else None
        info["material_slots"] = len(slots)
        info["material_slot_names"] = slot_names
        info["material_slot_bindings"] = slot_bindings
        info["bound_material_slots"] = sum(1 for item in slot_bindings if item is not None)
    elif isinstance(obj, unreal.Skeleton):
        info["bone_count"] = len(obj.get_editor_property("bone_tree"))
    elif isinstance(obj, unreal.AnimSequence):
        info["sequence_length"] = float(obj.get_editor_property("sequence_length"))
    return info


def main() -> None:
    if not SPEC_PATH.is_file():
        raise RuntimeError("missing run-spec: %s" % SPEC_PATH)
    with SPEC_PATH.open("r", encoding="utf-8") as handle:
        spec = json.load(handle)
    jobs = spec.get("jobs", [])
    if len(jobs) != 2:
        raise RuntimeError("run-spec must contain exactly 2 jobs")

    engine_version = unreal.SystemLibrary.get_engine_version()
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    existing_p1 = asset_data_list(registry, ALLOWED_ROOT.rstrip("/"))
    if existing_p1:
        raise RuntimeError("P1 pilot root is not empty before import: %d packages" % len(existing_p1))

    results = []
    for job in jobs:
        job_id = str(job["job_id"])
        target = str(job["ue_target_path"])
        source = (ROOT / job["gltf_path"]).resolve()
        if not target.startswith(ALLOWED_ROOT) or "/../" in target or ".." in Path(target).name:
            raise RuntimeError("unsafe UE target path: %s" % target)
        if not source.is_file() or sha256_file(source) != job["gltf_sha256"]:
            raise RuntimeError("glTF source missing or hash mismatch: %s" % source)
        if asset_data_list(registry, target):
            raise RuntimeError("target already has packages (refusing overwrite): %s" % target)

        pipeline = unreal.InterchangeGenericAssetsPipeline()
        pipeline.set_editor_property("pipeline_display_name", "P1-03 staging headless import")
        pipeline.set_editor_property("use_source_name_for_asset", True)
        pipeline.set_editor_property("asset_name", "")
        pipeline.set_editor_property("scene_name_sub_folder", False)
        pipeline.set_editor_property("asset_type_sub_folders", False)

        common_meshes = pipeline.get_editor_property("common_meshes_properties")
        common_meshes.set_editor_property("recompute_normals", False)
        mesh_pipeline = pipeline.get_editor_property("mesh_pipeline")
        mesh_pipeline.set_editor_property("import_skeletal_meshes", True)
        material_pipeline = pipeline.get_editor_property("material_pipeline")
        material_pipeline.set_editor_property("import_materials", False)
        # UInterchangeGenericTexturePipeline is an instanced child of the
        # material pipeline in UE 5.8 (InterchangeGenericMaterialPipeline.h:125),
        # not a direct member of UInterchangeGenericAssetsPipeline.
        texture_pipeline = material_pipeline.get_editor_property("texture_pipeline")
        texture_pipeline.set_editor_property("import_textures", False)
        animation_pipeline = pipeline.get_editor_property("animation_pipeline")
        animation_pipeline.set_editor_property("import_animations", True)

        override = unreal.InterchangePipelineStackOverride()
        override.add_pipeline(pipeline)
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", str(source))
        task.set_editor_property("destination_path", target)
        task.set_editor_property("destination_name", "")
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", False)
        task.set_editor_property("replace_existing_settings", False)
        task.set_editor_property("save", True)
        task.set_editor_property("options", override)
        keep_alive = (pipeline, override)
        log("importing %s -> %s" % (source, target))
        asset_tools.import_asset_tasks([task])

        # The task object is documented to expose imported_object_paths; record it
        # verbatim and treat an empty list as a failed import even when UE exits 0.
        imported_paths = [str(item) for item in (task.get_editor_property("imported_object_paths") or [])]
        assets = asset_data_list(registry, target)
        if not assets:
            raise RuntimeError("official import produced no registry assets: %s" % job_id)
        if len(asset_data_list(registry, ALLOWED_ROOT.rstrip("/"))) > 12:
            raise RuntimeError("pilot cap exceeded (>12 generated asset packages) after %s" % job_id)
        readback = [asset_info(item) for item in assets]
        results.append(
            {
                "job_id": job_id,
                "source_file": str(source),
                "source_sha256": sha256_file(source),
                "ue_target_path": target,
                "imported_object_paths": imported_paths,
                "asset_count": len(readback),
                "assets": readback,
                "status": "imported",
            }
        )
        log("job %s imported_assets=%d imported_object_paths=%d" % (job_id, len(readback), len(imported_paths)))

    output = {
        "status": "ok",
        "engine_version": engine_version,
        "importer_class": "unreal.AssetImportTask + unreal.InterchangeGenericAssetsPipeline",
        "pipeline_override_class": "unreal.InterchangePipelineStackOverride",
        "import_materials": False,
        "import_textures": False,
        "jobs": results,
        "imported_asset_packages": sum(item["asset_count"] for item in results),
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as handle:
        json.dump(output, handle, ensure_ascii=False, indent=2)
    log("P1_UE_IMPORT_RUN: OK jobs=%d assets=%d" % (len(results), output["imported_asset_packages"]))


try:
    main()
except Exception as exc:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    failure = {"status": "failed", "error": "%s: %s" % (type(exc).__name__, exc), "traceback": traceback.format_exc()}
    with OUT_PATH.open("w", encoding="utf-8") as handle:
        json.dump(failure, handle, ensure_ascii=False, indent=2)
    log("P1_UE_IMPORT_RUN: FAILED %s" % failure["error"])
    unreal.log_error("[LingXuJie] P1_UE_IMPORT_RUN: FAILED " + failure["traceback"])
    raise
