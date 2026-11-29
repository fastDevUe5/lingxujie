"""Import the character glTF and report every clip that came out.

The character's mesh is imported by a one-off command, not by build_character (which only assigns material
slots). That was fine while the glTF carried a single clip; now that it carries four (stand, walk, run, sword)
the import has to be a repeatable step with a report, or a future clip list change would silently import only
the first animation again.

    bash Tools/uepy.sh Tools/import_character_gltf.py
"""

import os

import unreal

SOURCE = os.path.join(unreal.Paths.project_dir(), "Assets", "Moxiang", "ue_import", "batch",
                      "m_character_stand.gltf")
FOLDER = "/Game/Moxiang/Skeletal/Characters/m_character_stand/SkeletalMeshes"
NAME = "SK_Character_Stand"


def log(text):
    unreal.log("[LingXuJie] IMPORTC: %s" % text)


def report():
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    registry.scan_paths_synchronous(["/Game/Moxiang/Skeletal/Characters/m_character_stand"], True, True)
    rows = []
    for data in registry.get_assets_by_path("/Game/Moxiang/Skeletal/Characters/m_character_stand",
                                            recursive=True):
        kind = str(data.asset_class_path.asset_name)
        if kind not in ("AnimSequence", "SkeletalMesh", "Skeleton", "PhysicsAsset"):
            continue
        rows.append((kind, str(data.package_name)))
    return sorted(rows)


def main():
    if not os.path.exists(SOURCE):
        log("source missing: %s" % SOURCE)
        return
    log("source %s (%d KB)" % (os.path.basename(SOURCE), os.path.getsize(SOURCE) // 1024))

    task = unreal.AssetImportTask()
    task.filename = SOURCE
    task.destination_path = FOLDER
    task.destination_name = NAME
    task.automated = True
    task.save = True
    task.replace_existing = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    imported = list(task.imported_object_paths or [])
    log("import produced %d asset path(s)" % len(imported))
    for path in imported:
        log("  %s" % path)

    log("== assets in the character folder ==")
    for kind, path in report():
        line = "  %-14s %s" % (kind, path.rsplit("/", 1)[-1])
        if kind == "AnimSequence":
            sequence = unreal.EditorAssetLibrary.load_asset(path)
            if sequence is not None:
                line += "   %.2fs" % sequence.get_editor_property("sequence_length")
        log(line)


main()
