"""Import the per-model architecture OBJs in small batches.

`build_arch_all_models.py` writes one OBJ per model (72 total, 302 MB) with UVs already V-flipped
and indices remapped. Importing all of them at once pegged the editor for an hour, so this does a
bounded batch per call and reports what is left.

Run inside the editor:

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/import_arch_all.py", encoding="utf-8").read())
    run_batch(6)                       # next 6 models
    run_batch(6, dry_run=True)         # only report what is pending
"""

import json
import os
import sys

import unreal

TOOLS = r"C:/Users/tk/Desktop/lingxujie/Tools"
SRC = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/arch_all"
DEST = "/Game/Moxiang/ArchAll"

if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import place_objects as po


def pending():
    todo = []
    for name in sorted(os.listdir(SRC)):
        if not name.endswith(".json"):
            continue
        model = name[:-5]
        if not unreal.EditorAssetLibrary.does_asset_exist("%s/A_%s" % (DEST, model)):
            todo.append(model)
    return todo


def run_batch(limit=6, dry_run=False, spawn=True):
    todo = pending()
    if dry_run:
        print("pending models: %d -> %s" % (len(todo), todo[:limit]))
        return {"pending": len(todo), "imported": 0}

    batch = todo[:limit]
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    cache = {}
    imported = painted = failed = 0
    for model in batch:
        obj = os.path.join(SRC, model + ".obj")
        asset = "%s/A_%s" % (DEST, model)
        task = unreal.AssetImportTask()
        task.set_editor_property("filename", obj)
        task.set_editor_property("destination_path", DEST)
        task.set_editor_property("destination_name", "A_" + model)
        task.set_editor_property("automated", True)
        task.set_editor_property("replace_existing", True)
        task.set_editor_property("save", False)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        mesh = unreal.EditorAssetLibrary.load_asset(asset)
        if mesh is None:
            failed += 1
            print("  %-8s import failed" % model)
            continue
        imported += 1
        slots = []
        with open(os.path.join(SRC, model + ".json"), encoding="utf-8") as handle:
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
            material = cache.get(texture)
            if material is None:
                material = po._ensure_texture_material(texture, "building")
                cache[texture] = material
            if material is not None:
                component.set_material(index, material)
                bound += 1
        if bound:
            painted += 1
        print("  %-8s slots %2d bound %2d" % (model, component.get_num_materials(), bound))
    left = len(todo) - imported
    print("batch: imported %d, painted %d, failed %d, remaining %d"
          % (imported, painted, failed, left))
    return {"pending": left, "imported": imported, "failed": failed}


if __name__ == "__main__":
    run_batch(6)
