"""Import the character's four clips and put them on the canonical paths, in one pass.

History worth keeping (2026-11-29): the glTF carries four animations, but
  * importing with destination_name equal to the mesh name yields ONE clip;
  * importing with a different destination name yields all four, named <destination><clip>;
  * the importer appends the glTF's own folder structure, so assets land in
    SkeletalMeshes/m_character_stand/SkeletalMeshes/;
  * renaming onto a path whose package was deleted earlier in the same editor session fails, because the
    deleted package is still in memory. That is why the previous attempt left the character incomplete and
    needed an editor restart.

So the recipe is: a fresh editor session, import once, then rename each asset onto its canonical path with
exact paths and no existence checks.

    bash Tools/uepy.sh Tools/import_character_gltf.py

Run Tools/build_character.py afterwards: the import resets the mesh's material slots.
"""

import os

import unreal

SOURCE = os.path.join(unreal.Paths.project_dir(), "Assets", "Moxiang", "ue_import", "batch",
                      "m_character_stand.gltf")
FLAT = "/Game/Moxiang/Skeletal/Characters/m_character_stand/SkeletalMeshes"
NEST = FLAT + "/m_character_stand/SkeletalMeshes"
STEM = "SK_Character_Stand"

RENAMES = (
    (NEST + "/" + STEM, FLAT + "/SK_Character_Stand"),
    (NEST + "/" + STEM + "_Skeleton", FLAT + "/SK_Character_Stand_Skeleton"),
    (NEST + "/" + STEM + "_PhysicsAsset", FLAT + "/SK_Character_Stand_PhysicsAsset"),
    (NEST + "/" + STEM + "stand_default", FLAT + "/SK_Character_Stand_Anim"),
    (NEST + "/" + STEM + "walk_default", FLAT + "/Anim_Walk"),
    (NEST + "/" + STEM + "run_default", FLAT + "/Anim_Run"),
    (NEST + "/" + STEM + "m_gum_01", FLAT + "/Anim_Sword01"),
)

EXPECTED = (
    (FLAT + "/SK_Character_Stand", "mesh"),
    (FLAT + "/SK_Character_Stand_Skeleton", "skeleton"),
    (FLAT + "/SK_Character_Stand_PhysicsAsset", "physics"),
    (FLAT + "/SK_Character_Stand_Anim", "clip"),
    (FLAT + "/Anim_Walk", "clip"),
    (FLAT + "/Anim_Run", "clip"),
    (FLAT + "/Anim_Sword01", "clip"),
)


def log(text):
    unreal.log("[LingXuJie] IMPORTC: %s" % text)
    print(text)


def main():
    if not os.path.exists(SOURCE):
        log("source missing: %s" % SOURCE)
        return

    library = unreal.EditorAssetLibrary
    for target, _kind in EXPECTED:
        if library.does_asset_exist(target):
            library.delete_asset(target)
            log("cleared existing %s" % target.rsplit("/", 1)[-1])

    task = unreal.AssetImportTask()
    task.filename = SOURCE
    task.destination_path = FLAT
    task.destination_name = STEM
    task.automated = True
    task.save = True
    task.replace_existing = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    log("import produced %d asset(s)" % len(task.imported_object_paths or []))

    for source, target in RENAMES:
        try:
            moved = library.rename_asset(source, target)
        except Exception as error:  # noqa: BLE001
            log("rename raised for %s: %s" % (source.rsplit("/", 1)[-1], error))
            continue
        log("%s %-40s -> %s" % ("moved " if moved else "FAILED",
                                source.rsplit("/", 1)[-1], target.rsplit("/", 1)[-1]))

    log("== verification ==")
    ok = 0
    for target, kind in EXPECTED:
        exists = library.does_asset_exist(target)
        line = "  %-14s %-34s %s" % (kind, target.rsplit("/", 1)[-1], "present" if exists else "MISSING")
        if exists:
            ok += 1
            asset = library.load_asset(target)
            if kind == "clip" and isinstance(asset, unreal.AnimSequence):
                line += "  %.2fs" % asset.get_editor_property("sequence_length")
        log(line)
    log("%d of %d expected assets present" % (ok, len(EXPECTED)))


main()
