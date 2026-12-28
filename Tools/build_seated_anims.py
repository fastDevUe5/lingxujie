"""LXJ-596: import the prepared seated clips onto the existing CN2025 creation skeletons.

Run inside the editor after prepare_seated_anims.py:

    bash Tools/uepy.sh Tools/build_seated_anims.py

Interchange imports animation-only tasks, targets the existing SK_CreationBase_Skeleton /
SK_CreationBaseW_Skeleton (never creates a replacement rig), and saves six AnimSequences under
/Game/Moxiang/Skeletal/Seated/AnimCN.  The always-cook rule for this folder is in DefaultGame.ini.
"""
import os
import unreal

ROOT = os.path.normpath(str(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())))
DEST = "/Game/Moxiang/Skeletal/Seated/AnimCN"
MALE_SKELETON = ("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/"
                 "SkeletalMeshes/SK_CreationBase_Skeleton")
FEMALE_SKELETON = ("/Game/Moxiang/Skeletal/CreationPartsW/creation_base_w/creation_base_w/"
                   "SkeletalMeshes/SK_CreationBaseW_Skeleton")
EXPECTED = ("SeatedMalem288", "SeatedMalem290", "SeatedMalem294", "SeatedMalem298", "SeatedMalem136",
"SeatedFemalew288", "SeatedFemalew290", "SeatedFemalew294", "SeatedFemalew298",
"SeatedMalem037", "SeatedFemalew037", "SeatedMalem302", "SeatedFemalew302")


def make_override(skeleton):
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    pipeline.set_editor_property("pipeline_display_name", "LingXuJie seated animations")
    pipeline.set_editor_property("use_source_name_for_asset", False)
    pipeline.set_editor_property("asset_name", "")
    pipeline.set_editor_property("scene_name_sub_folder", False)
    pipeline.set_editor_property("asset_type_sub_folders", False)
    common = pipeline.get_editor_property("common_skeletal_meshes_and_animations_properties")
    common.set_editor_property("import_only_animations", True)
    common.set_editor_property("skeleton", skeleton)
    common.set_editor_property("try_auto_select_skeleton", False)
    try:
        pipeline.get_editor_property("mesh_pipeline").set_editor_property(
            "import_skeletal_meshes", False)
    except Exception as error:
        unreal.log("SEATED_IMPORT mesh option: %s" % error)
    override = unreal.InterchangePipelineStackOverride()
    override.add_pipeline(pipeline)
    return override


def main():
    male = unreal.load_asset(MALE_SKELETON)
    female = unreal.load_asset(FEMALE_SKELETON)
    if not male or not female:
        raise SystemExit("creation base skeletons are missing")
    for stem, destination_name, skeleton in (
            ("seated_male", "SeatedMale", male),
            ("seated_female", "SeatedFemale", female)):
        source = os.path.join(ROOT, "Saved", "scratch", "seat_anim", stem + ".gltf")
        if not os.path.isfile(source):
            raise SystemExit("run prepare_seated_anims.py first: %s" % source)
        task = unreal.AssetImportTask()
        task.filename = source
        task.destination_path = DEST
        task.destination_name = destination_name
        task.automated = True
        task.save = True
        task.replace_existing = True
        task.set_editor_property("options", make_override(skeleton))
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        unreal.log("SEATED_IMPORT %s paths=%d" % (stem, len(task.imported_object_paths or [])))
    missing = []
    wrong = []
    for name in EXPECTED:
        asset = unreal.load_asset(DEST + "/" + name)
        if not isinstance(asset, unreal.AnimSequence):
            missing.append(name)
            continue
        actual = asset.get_skeleton()
        expected = male if name.startswith("SeatedMale") else female
        if actual != expected:
            wrong.append(name)
        unreal.log("SEATED_IMPORT %s skeleton=%s length=%.2f" % (
            name, actual.get_name() if actual else "-", asset.get_play_length()))
    print("SEATED_IMPORT: %s expected=%d missing=%s wrong_skeleton=%s" % (
        "PASS" if not missing and not wrong else "FAIL", len(EXPECTED), missing, wrong))
    if missing or wrong:
        raise SystemExit(1)


main()
