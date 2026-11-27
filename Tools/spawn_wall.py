"""Spawn only the city-wall meshes from the generated architecture records.

`build_map_obj.py` writes one OBJ per texture bucket and a record per bucket, but it never creates
actors. This imports the wall buckets and places each at the origin: the OBJs already carry world
coordinates, so the actor transform stays identity. Filtering by slug keeps the scene limited to the
wall while the rest of the architecture stays out.

Run inside the editor:

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/spawn_wall.py", encoding="utf-8").read())
"""

import json
import os

import unreal

ARCH = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import"
DEST = "/Game/Moxiang/Arch"
PREFIX = "MX_LZ_"
KEYWORDS = ("wall",)


def main():
    path = os.path.join(ARCH, "17_arch.json")
    if not os.path.exists(path):
        print("missing", path)
        return
    with open(path, encoding="utf-8") as handle:
        records = json.load(handle)
    if isinstance(records, dict):
        records = records.get("records", [])

    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    existing = {a.get_actor_label() for a in subsystem.get_all_level_actors()}

    imported = 0
    spawned = 0
    for record in records:
        slug = str(record.get("slug", "")).lower()
        if not any(word in slug for word in KEYWORDS):
            continue
        obj = os.path.join(ARCH, os.path.basename(str(record.get("obj", ""))))
        if not os.path.exists(obj):
            print("missing obj for", slug)
            continue
        asset_path = "%s/%s" % (DEST, str(record.get("mesh", "SM_LZ_" + slug.upper())))
        if not unreal.EditorAssetLibrary.does_asset_exist(asset_path):
            task = unreal.AssetImportTask()
            task.set_editor_property("filename", obj)
            task.set_editor_property("destination_path", DEST)
            task.set_editor_property("destination_name", os.path.basename(asset_path))
            task.set_editor_property("automated", True)
            task.set_editor_property("replace_existing", True)
            task.set_editor_property("save", True)
            unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
            imported += 1
        mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
        if mesh is None:
            print("import failed", slug)
            continue
        label = PREFIX + str(record.get("slug", "")).upper()
        if label in existing:
            continue
        actor = subsystem.spawn_actor_from_class(unreal.StaticMeshActor,
                                                unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        if actor is None:
            continue
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        component.set_static_mesh(mesh)
        actor.set_actor_label(label)
        actor.set_actor_mobility(unreal.ComponentMobility.STATIC)
        spawned += 1
    print("wall: imported %d meshes, spawned %d actors" % (imported, spawned))


main()
