"""Flip the U coordinate of one architecture bucket's OBJ in place.

The client paints plaques and flags with one texture shared by both faces, so the back face is drawn
with a mirrored U. The OBJ keeps those UVs as authored, and Unreal only swaps the axes on import,
so the text ends up reversed. Rewriting `vt u` as `1 - u` for just those buckets fixes the reading
direction without touching any other building.

Usage (inside the editor, after which the bucket is re-imported):

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/flip_uv_u.py", encoding="utf-8").read())
"""

import glob
import os

import unreal

ARCH = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import"
DEST = "/Game/Moxiang/Arch"
BUCKETS = ("jp_sign00", "jp_sign01", "jp_flag01", "tx_map101_altardoor")


def flip(path):
    lines = []
    changed = 0
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if line.startswith("vt "):
                parts = line.split()
                parts[1] = "%.6f" % (1.0 - float(parts[1]))
                changed += 1
                lines.append(" ".join(parts) + "\n")
            else:
                lines.append(line)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.writelines(lines)
    return changed


def main():
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    tags = {a.get_actor_label() for a in subsystem.get_all_level_actors()}
    done = 0
    for stem in BUCKETS:
        path = os.path.join(ARCH, "17_arch_%s.obj" % stem)
        if not os.path.exists(path):
            print("no obj for", stem)
            continue
        uv_count = flip(path)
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
        label = "MX_LZ_" + stem.upper()
        for actor in subsystem.get_all_level_actors():
            if actor.get_actor_label() != label:
                continue
            component = actor.get_component_by_class(unreal.StaticMeshComponent)
            mesh = unreal.EditorAssetLibrary.load_asset(asset)
            if mesh is not None:
                component.set_static_mesh(mesh)
                done += 1
            break
        print("%-24s flipped %d uv, actor updated: %s" % (stem, uv_count, label in tags))
    print("buckets updated:", done)


main()
