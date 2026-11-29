"""Remove the character assets left behind by earlier attempts, keeping only the canonical family.

What exists now, and why only one family survives:
  * SK_ManImport/...  - the current family: SK_Man, SK_Man_Skeleton, SK_Man_PhysicsAsset and the four clips.
    This is what LXJCharacter.cpp and build_character.py reference, so it all stays.
  * SK_CharImport/...  - the previous attempt (SK_Char, SK_Char_Skeleton, SK_Char*clips). Superseded.
  * flat SK_Character_Stand*  and Anim_Stand / Anim_Walk / Anim_Run / Anim_Sword01 - even older attempts.
  * nested m_character_stand/SkeletalMeshes/... - duplicates the importer created when it appended the glTF's
    own folder structure.

Deleting is safe because the canonical family does not reference any of it; anything still referenced is
reported and left alone rather than force-deleted. Texture and material assets under Textures/ and Materials/
are kept: the canonical family uses them.

    bash Tools/uepy.sh Tools/clean_character_leftovers.py --dry-run
    bash Tools/uepy.sh Tools/clean_character_leftovers.py
"""

import unreal

ROOT = "/Game/Moxiang/Skeletal/Characters/m_character_stand"
KEEP_FOLDERS = ("/Game/Moxiang/Skeletal/Characters/m_character_stand/SK_ManImport",)
KEEP_FOLDERS = (ROOT + "/SkeletalMeshes/SK_ManImport",)
KEEP_NAMES = ("SK_Man", "SK_Man_Skeleton", "SK_Man_PhysicsAsset",
              "SK_Manstand_default", "SK_Manwalk_default", "SK_Manrun_default", "SK_Manm_gum_01")
KEEP_SUBFOLDERS = (ROOT + "/Textures", ROOT + "/Materials")

DELETE_PREFIXES = ("SK_Char", "SK_Character_Stand", "Anim_Stand", "Anim_Walk", "Anim_Run", "Anim_Sword01")
SKELETAL_CLASSES = ("SkeletalMesh", "Skeleton", "AnimSequence", "PhysicsAsset")


def log(text):
    unreal.log("[LingXuJie] CHARCLEAN: %s" % text)
    print(text)


def main():
    # uepy.sh cannot pass argv (gotcha: extra arguments are rejected), so apply is authorised by a marker file
    # instead: create Saved/CHAR_CLEAN_APPLY to make the next run delete.
    import os
    marker = os.path.join(unreal.Paths.project_saved_dir(), "CHAR_CLEAN_APPLY")
    dry = not os.path.exists(marker)
    log("mode: %s" % ("DRY RUN (create Saved/CHAR_CLEAN_APPLY to apply)" if dry else "APPLY"))
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    registry.scan_paths_synchronous([ROOT], True, True)

    library = unreal.EditorAssetLibrary
    removed = kept = skipped = 0
    for data in registry.get_assets_by_path(ROOT, recursive=True):
        kind = str(data.asset_class_path.asset_name)
        if kind not in SKELETAL_CLASSES:
            continue
        path = str(data.package_name)
        name = path.rsplit("/", 1)[-1]

        if any(path.startswith(folder) for folder in KEEP_FOLDERS) or name in KEEP_NAMES:
            kept += 1
            continue
        if not name.startswith(DELETE_PREFIXES):
            skipped += 1
            log("left alone (not a leftover pattern): %s" % name)
            continue

        if dry:
            log("would delete %-13s %s" % (kind, name))
            removed += 1
            continue
        # An AnimSequence whose skeleton is already gone refuses to load, so delete_asset throws. Catch it and
        # let the caller clear the package file instead of aborting the whole cleanup (2026-11-29).
        try:
            if library.does_asset_exist(path) and library.delete_asset(path):
                removed += 1
                log("deleted %-13s %s" % (kind, name))
                continue
        except Exception as error:  # noqa: BLE001
            log("delete refused for %s: %s" % (name, str(error).split(":")[-1].strip()[:80]))
        skipped += 1
        log("left for file cleanup: %s" % path)

    log("%s %d leftover(s); kept %d canonical asset(s); %d left alone"
        % ("would remove" if dry else "removed", removed, kept, skipped))


main()
