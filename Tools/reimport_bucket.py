"""Rebuild one architecture bucket and swap the actor over to the freshly imported mesh.

Two pitfalls this exists to avoid:

* Unreal keeps serving the old geometry when an asset with the same name is replaced, so the import
  always lands on a new asset name (`<BUCKET>_<STAMP>`), and the actor is repointed at it.
* A bucket is only correct if `build_map_obj.NO_V_FLIP` is right for its texture, so that list is
  printed before anything happens.

    python Tools/reimport_bucket.py jp_light00
    python Tools/reimport_bucket.py jp_light00 --actor MX_LZ_JP_LIGHT00 --material M_Obj_jp_light00
"""

import argparse
import datetime
import os
import subprocess
import sys

PROJECT = r"C:/Users/tk/Desktop/lingxujie"
IMPORT_DIR = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import")
TOOLS = os.path.join(PROJECT, "Tools")


def rebuild(map_id):
    script = os.path.join(TOOLS, "build_map_obj.py")
    result = subprocess.run([sys.executable, script, "--map", map_id],
                            cwd=PROJECT, capture_output=True, text=True)
    tail = (result.stdout or "").strip().splitlines()[-3:]
    print("build_map_obj exit %d" % result.returncode)
    for line in tail:
        print("   ", line)
    return result.returncode == 0


def import_and_swap(bucket, actor_label, material_name, map_id):
    import unreal

    obj = os.path.join(IMPORT_DIR, "17_arch_%s.obj" % bucket)
    if not os.path.exists(obj):
        print("missing", obj)
        return False
    stamp = datetime.datetime.now().strftime("%H%M%S")
    asset_name = "A_%s_%s" % (bucket.upper(), stamp)

    task = unreal.AssetImportTask()
    task.set_editor_property("filename", obj)
    task.set_editor_property("destination_path", "/Game/Moxiang/Arch")
    task.set_editor_property("destination_name", asset_name)
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    mesh = unreal.EditorAssetLibrary.load_asset("/Game/Moxiang/Arch/" + asset_name)
    if mesh is None:
        print("import failed")
        return False

    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in subsystem.get_all_level_actors():
        if actor.get_actor_label() != actor_label:
            continue
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        component.set_static_mesh(mesh)
        material = unreal.EditorAssetLibrary.load_asset(
            "/Game/Moxiang/Props/Materials/" + material_name)
        if material is not None:
            for index in range(component.get_num_materials()):
                component.set_material(index, material)
        print("actor %s -> %s" % (actor_label, asset_name))
        bounds = mesh.get_bounds()
        print("   bounds centre (%.0f, %.0f, %.0f)" % (bounds.origin.x, bounds.origin.y, bounds.origin.z))
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).save_current_level()
        print("   level saved")
        return True
    print("actor not found:", actor_label)
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("bucket", help="texture stem, e.g. jp_light00")
    parser.add_argument("--actor", default=None)
    parser.add_argument("--material", default=None)
    parser.add_argument("--map", default="17")
    parser.add_argument("--skip-build", action="store_true")
    args = parser.parse_args()

    actor = args.actor or ("MX_LZ_" + args.bucket.upper())
    material = args.material or ("M_Obj_" + args.bucket)

    print("bucket   :", args.bucket)
    print("actor    :", actor)
    print("material :", material)

    sys.path.insert(0, TOOLS)
    try:
        import build_map_obj
        print("NO_V_FLIP:", sorted(getattr(build_map_obj, "NO_V_FLIP", set())))
    except Exception as error:  # noqa: BLE001 - informational only
        print("could not read NO_V_FLIP:", error)

    if not args.skip_build and not rebuild(args.map):
        return 1
    return 0 if import_and_swap(args.bucket, actor, material, args.map) else 1


def run_inside_editor(bucket, actor=None, material=None, skip_build=True):
    """Entry point when exec'd from the editor's Python (unreal is importable there)."""
    actor = actor or ("MX_LZ_" + bucket.upper())
    material = material or ("M_Obj_" + bucket)
    print("bucket   :", bucket)
    print("actor    :", actor)
    print("material :", material)
    print("NO_V_FLIP:", sorted(getattr(__import__("build_map_obj"), "NO_V_FLIP", set()))
          if True else "")
    return import_and_swap(bucket, actor, material, "17")


if __name__ == "__main__":
    sys.exit(main())

