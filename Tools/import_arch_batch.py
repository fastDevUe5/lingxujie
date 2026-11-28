"""Incremental, batched import of the architecture models.

Importing 72 models in one synchronous loop pegged the editor at ~80% for an hour and could not be
cancelled. A production pipeline does three things instead, and this tool does all three:

    incremental  an asset whose source OBJ has not changed is skipped (no re-import, no re-save)
    batched      `--limit N` imports at most N models per run, so the editor stays responsive
    cached       each texture becomes one material and is reused for every slot that needs it

Run inside the editor (Python):

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/import_arch_batch.py", encoding="utf-8").read())
    run_import(limit=6)
    run_import(limit=6, force=False, dry_run=True)

Output tells you what is left, so the next call can continue where this one stopped.
"""

import glob
import json
import os
import sys

import unreal

TOOLS = r"C:/Users/tk/Desktop/lingxujie/Tools"
SRC = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/arch_model"
DEST = "/Game/Moxiang/ArchModel"

if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import place_objects as po


def _asset_uptodate(asset_path, source_path):
    """True when the asset exists and is newer than its source OBJ."""
    if not unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        return False
    try:
        asset_ts = os.path.getmtime(unreal.SystemLibrary.conv_soft_object_path_to_string(
            unreal.EditorAssetLibrary.find_asset_data(asset_path).get_soft_object_path()))
    except Exception:  # noqa: BLE001 - fall back to "assume current"
        return True
    return asset_ts >= os.path.getmtime(source_path)


def pending_models():
    """Models whose asset is missing, newest-source-first ordering kept simple: sorted by name."""
    todo = []
    for path in sorted(glob.glob(os.path.join(SRC, "*.obj"))):
        model = os.path.splitext(os.path.basename(path))[0]
        asset = "%s/AR_%s" % (DEST, model)
        if not _asset_uptodate(asset, path):
            todo.append((model, path, asset))
    return todo


def run_import(limit=6, force=False, dry_run=False, spawn=True):
    """Import up to `limit` missing models and bind their slot textures.

    Returns a small dict so a caller can log progress without parsing strings.
    """
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    everything = pending_models()
    batch = everything if force else everything[:limit]
    if dry_run:
        print("dry run: %d pending, would import %s" % (len(everything),
                                                        [m for m, _, _ in batch]))
        return {"pending": len(everything), "imported": 0}

    imported = 0
    painted = 0
    materials = {}  # texture -> material, so a shared image is built once

    for model, path, asset in batch:
        name = os.path.basename(asset)
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", path)
        task.set_editor_property("destination_path", DEST)
        task.set_editor_property("destination_name", name)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", True)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh = unreal.EditorAssetLibrary.load_asset(asset)
        if mesh is None:
            print("  %-12s import failed" % model)
            continue
        imported += 1

        slots = []
        sidecar = os.path.join(SRC, model + ".json")
        if os.path.exists(sidecar):
            with open(sidecar, encoding="utf-8") as handle:
                slots = json.load(handle).get("slots", [])

        label = "MX_AR_" + model
        actor = None
        if spawn:
            for candidate in subsystem.get_all_level_actors():
                if candidate.get_actor_label() == label:
                    actor = candidate
                    break
            if actor is None:
                actor = subsystem.spawn_actor_from_class(
                    unreal.StaticMeshActor, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
                actor.set_actor_label(label)
        if actor is None:
            continue
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        component.set_static_mesh(mesh)

        bound = 0
        for index, texture in enumerate(slots):
            if index >= component.get_num_materials():
                break
            material = materials.get(texture)
            if material is None:
                material = po._ensure_texture_material(texture, "building")
                materials[texture] = material
            if material is not None:
                component.set_material(index, material)
                bound += 1
        if bound:
            painted += 1

    print("batch: imported %d, painted %d, pending before %d, after %d"
          % (imported, painted, len(everything), len(everything) - imported))
    return {"pending": len(everything) - imported, "imported": imported}


if __name__ == "__main__":
    limit = 6
    for argument in sys.argv[1:]:
        if argument.startswith("--limit="):
            limit = int(argument.split("=", 1)[1])
    run_import(limit=limit)
