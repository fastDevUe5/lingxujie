"""Rebuild the architecture from the per-texture OBJs and paint it in one pass.

`build_map_obj` now emits one OBJ per texture (96 of them), so this imports each, spawns it at the
origin (the OBJs carry world coordinates), and binds the texture named in the manifest. Old
`MX_LZ_*` actors are cleared first so the single-bucket meshes do not linger.

Run inside the editor:

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/rebuild_arch.py", encoding="utf-8").read())
"""

import glob
import json
import os
import sys

import unreal

TOOLS = r"C:/Users/tk/Desktop/lingxujie/Tools"
ARCH = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import"
DEST = "/Game/Moxiang/Arch"
SKIP = {"17_arch", "17_arch_untextured", "17_arch_test4"}

if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import place_objects as po


def manifest():
    with open(os.path.join(ARCH, "17_arch.json"), encoding="utf-8") as handle:
        data = json.load(handle)
    return {str(item.get("slug", "")).lower(): item.get("texture")
            for item in data.get("groups", [])}


def main():
    textures = manifest()
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in list(subsystem.get_all_level_actors()):
        if actor.get_actor_label().startswith("MX_LZ_"):
            subsystem.destroy_actor(actor)

    files = [f for f in sorted(glob.glob(os.path.join(ARCH, "17_arch_*.obj")))
             if os.path.splitext(os.path.basename(f))[0] not in SKIP]
    spawned = 0
    painted = 0
    for path in files:
        stem = os.path.splitext(os.path.basename(path))[0][len("17_arch_"):]
        name = "A_" + stem.upper()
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
        actor = subsystem.spawn_actor_from_class(unreal.StaticMeshActor,
                                                unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        component.set_static_mesh(mesh)
        actor.set_actor_label("MX_LZ_" + stem.upper())
        spawned += 1
        texture = textures.get(stem.lower())
        if texture:
            material = po._ensure_texture_material(texture, "building")
            if material is not None:
                for slot in range(component.get_num_materials()):
                    component.set_material(slot, material)
                painted += 1
    print("architecture: spawned %d, painted %d" % (spawned, painted))


main()
