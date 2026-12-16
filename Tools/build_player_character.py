"""Import the rebuilt player character (LXJ-487) and bind the existing character materials.

Prerequisite: py Tools/export_player_character.py

    bash Tools/uepy.sh Tools/build_player_character.py

Imports Assets/Moxiang/ue_import/character_current/m_character_stand.gltf into
/Game/Moxiang/Skeletal/Characters/PlayerCharacter/SK_ManImport (a NEW namespace; the old
m_character_stand/SK_Man assets stay untouched as the material source and rollback).
The importer creates MaterialInstanceConstant placeholders; they are replaced slot-for-slot
from the old player mesh (same slot names, same M_Char_* materials) and the placeholders are deleted.

Expected tail: PLAYER_CHARACTER_BUILD: PASS ...
"""

import os

import unreal

SOURCE = os.path.join(unreal.Paths.project_dir(), "Assets", "Moxiang", "ue_import", "character_current",
                      "m_character_stand.gltf")
DEST = "/Game/Moxiang/Skeletal/Characters/PlayerCharacter/SK_ManImport"
STEM = "SK_Man"
NEW_DIR = DEST + "/m_character_stand"
NEW_MESH = NEW_DIR + "/SkeletalMeshes/SK_Man.SK_Man"
NEW_SKELETON = NEW_DIR + "/SkeletalMeshes/SK_Man_Skeleton.SK_Man_Skeleton"
NEW_MAT_DIR = NEW_DIR + "/Materials"
OLD_MESH = ("/Game/Moxiang/Skeletal/Characters/m_character_stand/SkeletalMeshes/SK_ManImport/"
            "m_character_stand/SkeletalMeshes/SK_Man.SK_Man")


def log(text):
    print(text, flush=True)
    unreal.log("[LingXuJie] PLAYER_CHARACTER: %s" % text)


def main():
    if not os.path.isfile(SOURCE):
        log("source glTF missing: %s (run py Tools/export_player_character.py)" % SOURCE)
        log("PLAYER_CHARACTER_BUILD: FAIL")
        return 1
    old = unreal.EditorAssetLibrary.load_asset(OLD_MESH)
    if old is None:
        log("old material source missing: %s" % OLD_MESH)
        log("PLAYER_CHARACTER_BUILD: FAIL")
        return 1

    task = unreal.AssetImportTask()
    task.filename = SOURCE
    task.destination_path = DEST
    task.destination_name = STEM
    task.automated = True
    task.save = True
    task.replace_existing = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    log("import produced %d asset(s)" % len(task.imported_object_paths or []))

    new = unreal.EditorAssetLibrary.load_asset(NEW_MESH)
    skeleton = unreal.EditorAssetLibrary.load_asset(NEW_SKELETON)
    if new is None or not isinstance(new, unreal.SkeletalMesh):
        log("new mesh missing: %s" % NEW_MESH)
        log("PLAYER_CHARACTER_BUILD: FAIL")
        return 1

    by_name = {str(entry.get_editor_property("material_slot_name")):
               entry.get_editor_property("material_interface")
               for entry in old.get_editor_property("materials")}
    rebuilt = []
    missing = []
    for entry in new.get_editor_property("materials"):
        name = str(entry.get_editor_property("material_slot_name"))
        material = by_name.get(name)
        if material is None:
            missing.append(name)
        item = unreal.SkeletalMaterial()
        item.set_editor_property("material_slot_name", name)
        item.set_editor_property("material_interface", material)
        rebuilt.append(item)
    if missing:
        log("slots with no old material: %s" % missing)
        log("PLAYER_CHARACTER_BUILD: FAIL")
        return 1
    new.set_editor_property("materials", rebuilt)
    unreal.EditorAssetLibrary.save_loaded_asset(new)

    removed = 0
    for path in unreal.EditorAssetLibrary.list_assets(NEW_MAT_DIR, recursive=False, include_folder=False):
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(asset, unreal.MaterialInstanceConstant):
            unreal.EditorAssetLibrary.delete_asset(path)
            removed += 1
    log("materials: %d slot(s) rebound from the old player, %d importer instance(s) removed"
        % (len(rebuilt), removed))

    bad_material = 0
    for entry in new.get_editor_property("materials"):
        material = entry.get_editor_property("material_interface")
        if not isinstance(material, unreal.Material):
            bad_material += 1
    bones = []
    if skeleton is not None:
        bones = [str(name) for name in skeleton.get_reference_pose().get_bone_names()]
    log("mesh=%s slots=%d bad_material=%d bones=%d Bone_R=%s"
        % (new.get_path_name(), len(rebuilt), bad_material, len(bones), "Bone_R" in bones))
    ok = bad_material == 0 and len(rebuilt) == 15 and "Bone_R" in bones
    log("PLAYER_CHARACTER_BUILD: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


try:
    _RESULT = main()
except Exception as _error:  # noqa: BLE001
    import traceback
    log("FATAL: %r" % _error)
    log(traceback.format_exc())
    log("PLAYER_CHARACTER_BUILD: FAIL")
