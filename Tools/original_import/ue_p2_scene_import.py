"""Official headless Unreal import for the P2-02 scene props sample (LXJ-715).

Run only through Tools/original_import/p2_scene.py (which pins the plan and
prepares the run-spec). Uses the same official path as P1/P2-01: AssetImportTask +
InterchangePipelineStackOverride + InterchangeGenericAssetsPipeline, with
import_materials=false / import_textures=false / import_animations=false /
import_skeletal_meshes=false and replace_existing=false. Imports the 8 fixed-source
103 MOD glTF props into the isolated /Game/OriginalClient/P2/scene103 path and
saves through the importer. Never creates substitute assets, never touches
P1/P2-01 packages. No textures or materials enter the project.
"""
from __future__ import annotations

import hashlib
import json
import traceback
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[2]
SPEC_PATH = ROOT / "Saved" / "OriginalClient" / "p2-02" / "import" / "run-spec.json"
OUT_PATH = ROOT / "Saved" / "OriginalClient" / "p2-02" / "import" / "import-output.json"
ALLOWED_ROOT = "/Game/OriginalClient/P2/scene103"
MARKER = "P2_UE_SCENE_IMPORT_RUN"
MAX_PACKAGES = 12


def log(text: str) -> None:
    unreal.log("[LingXuJie] P2_UE_SCENE_IMPORT: " + text)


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
    if isinstance(obj, unreal.StaticMesh):
        slots = list(obj.get_editor_property("static_materials"))
        slot_names = [str(entry.get_editor_property("material_slot_name")) for entry in slots]
        bindings = []
        for entry in slots:
            material = entry.get_editor_property("material_interface")
            bindings.append(material.get_path_name() if material is not None else None)
        info["material_slots"] = len(slots)
        info["material_slot_names"] = slot_names
        info["material_slot_bindings"] = bindings
    return info


def main() -> None:
    if not SPEC_PATH.is_file():
        raise RuntimeError("missing run-spec: %s" % SPEC_PATH)
    with SPEC_PATH.open("r", encoding="utf-8") as handle:
        spec = json.load(handle)
    job = spec.get("job", {})
    target = str(job.get("ue_target_path", ""))
    target_norm = target.rstrip("/")
    if not (target_norm == ALLOWED_ROOT or target_norm.startswith(ALLOWED_ROOT + "/")) or "/../" in target or ".." in Path(target).name:
        raise RuntimeError("unsafe UE target path: %s" % target)
    outputs = spec.get("outputs", [])
    if not isinstance(outputs, list) or not outputs:
        raise RuntimeError("run-spec has no outputs")
    if len(outputs) > MAX_PACKAGES:
        raise RuntimeError("run-spec asks for more than %d outputs" % MAX_PACKAGES)

    engine_version = str(unreal.SystemLibrary.get_engine_version())
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
    existing_target = asset_data_list(registry, target_norm)
    if existing_target:
        raise RuntimeError("P2 scene target is not empty before import: %d packages" % len(existing_target))

    sources = []
    for entry in outputs:
        source = (ROOT / entry["gltf_path"]).resolve()
        if not source.is_file() or sha256_file(source) != entry["gltf_sha256"]:
            raise RuntimeError("glTF source missing or hash mismatch: %s" % source)
        sources.append((entry, source))

    imported = []
    for entry, source in sources:
        pipeline = unreal.InterchangeGenericAssetsPipeline()
        pipeline.set_editor_property("pipeline_display_name", "P2-02 scene props sample headless import")
        pipeline.set_editor_property("use_source_name_for_asset", True)
        pipeline.set_editor_property("asset_name", "")
        pipeline.set_editor_property("scene_name_sub_folder", False)
        pipeline.set_editor_property("asset_type_sub_folders", False)

        common_meshes = pipeline.get_editor_property("common_meshes_properties")
        common_meshes.set_editor_property("recompute_normals", False)
        mesh_pipeline = pipeline.get_editor_property("mesh_pipeline")
        mesh_pipeline.set_editor_property("import_static_meshes", True)
        mesh_pipeline.set_editor_property("import_skeletal_meshes", False)
        # UInterchangeGenericMeshPipeline::bBuildNanite (InterchangeGenericMeshPipeline.h:134)
        mesh_pipeline.set_editor_property("build_nanite", False)
        material_pipeline = pipeline.get_editor_property("material_pipeline")
        material_pipeline.set_editor_property("import_materials", False)
        texture_pipeline = material_pipeline.get_editor_property("texture_pipeline")
        texture_pipeline.set_editor_property("import_textures", False)
        animation_pipeline = pipeline.get_editor_property("animation_pipeline")
        animation_pipeline.set_editor_property("import_animations", False)

        override = unreal.InterchangePipelineStackOverride()
        override.add_pipeline(pipeline)
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", str(source))
        task.set_editor_property("destination_path", target_norm)
        task.set_editor_property("destination_name", str(entry["stem"]))
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", False)
        task.set_editor_property("replace_existing_settings", False)
        task.set_editor_property("save", True)
        task.set_editor_property("options", override)
        keep_alive = (pipeline, override)
        log("importing %s -> %s/%s" % (source, target_norm, entry["stem"]))
        asset_tools.import_asset_tasks([task])
        paths = [str(item) for item in (task.get_editor_property("imported_object_paths") or [])]
        imported.append({"stem": str(entry["stem"]), "gltf_path": str(entry["gltf_path"]), "imported_object_paths": paths})

    assets = asset_data_list(registry, target_norm)
    if not assets:
        raise RuntimeError("official import produced no registry assets for %s" % target_norm)
    if len(assets) > MAX_PACKAGES:
        raise RuntimeError("asset package cap exceeded (>%d generated packages): %d" % (MAX_PACKAGES, len(assets)))
    readback = [asset_info(item) for item in assets]
    outside = [
        item["package"]
        for item in readback
        if not (item["package"].split(".")[0] == ALLOWED_ROOT or item["package"].split(".")[0].startswith(ALLOWED_ROOT + "/"))
    ]
    if outside:
        raise RuntimeError("import created packages outside target root: %s" % outside)

    output = {
        "schema_version": 1,
        "card": "LXJ-715",
        "status": "ok",
        "engine_version": engine_version,
        "importer_class": "unreal.AssetImportTask + unreal.InterchangeGenericAssetsPipeline",
        "pipeline_override_class": "unreal.InterchangePipelineStackOverride",
        "import_materials": False,
        "import_textures": False,
        "import_animations": False,
        "import_skeletal_meshes": False,
        "replace_existing": False,
        "ue_target_path": target_norm,
        "sources": [{"stem": e["stem"], "gltf_path": str(e["gltf_path"]), "gltf_sha256": sha256_file(s)} for e, s in sources],
        "imported_object_paths": imported,
        "asset_count": len(readback),
        "assets": readback,
    }
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as handle:
        json.dump(output, handle, ensure_ascii=False, indent=2)
    log("%s: OK assets=%d" % (MARKER, len(readback)))


try:
    main()
except Exception as exc:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    failure = {"status": "failed", "error": "%s: %s" % (type(exc).__name__, exc), "traceback": traceback.format_exc()}
    with OUT_PATH.open("w", encoding="utf-8") as handle:
        json.dump(failure, handle, ensure_ascii=False, indent=2)
    log("%s: FAILED %s" % (MARKER, failure["error"]))
    unreal.log_error("[LingXuJie] %s: FAILED %s" % (MARKER, failure["traceback"]))
    raise
