"""Import the per-model architecture OBJs and bind each slot's texture.

`Tools/build_arch_by_model.py` writes `<model>.obj` (one usemtl group per source texture) and
`<model>.json` (`{"slots": [...]}`) in slot order. Unreal creates one material slot per usemtl
group, in file order, so this imports the OBJ, spawns it (the geometry already carries world
coordinates) and assigns the texture listed for each slot.

Run inside the editor:

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/import_arch_models.py", encoding="utf-8").read())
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


def main():
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    imported = 0
    painted = 0
    slots_total = 0
    for path in sorted(glob.glob(os.path.join(SRC, "*.obj"))):
        model = os.path.splitext(os.path.basename(path))[0]
        name = "AR_" + model
        asset = "%s/%s" % (DEST, name)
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
            continue
        imported += 1
        actor = subsystem.spawn_actor_from_class(unreal.StaticMeshActor,
                                                unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        component.set_static_mesh(mesh)
        actor.set_actor_label("MX_AR_" + model)
        sidecar = os.path.join(SRC, model + ".json")
        if not os.path.exists(sidecar):
            continue
        with open(sidecar, encoding="utf-8") as handle:
            slots = json.load(handle).get("slots", [])
        slots_total += len(slots)
        bound = 0
        for index, texture in enumerate(slots):
            if index >= component.get_num_materials():
                break
            material = po._ensure_texture_material(texture, "building")
            if material is not None:
                component.set_material(index, material)
                bound += 1
        if bound:
            painted += 1
    print("arch models imported %d, painted %d, slots total %d" % (imported, painted, slots_total))


main()
