"""Import the 8 merged creation-preview characters and assign their materials.

Prerequisite: py Tools/export_creation_previews.py

Destinations: /Game/Characters/CreationPreview/<stem>/ (one whole character per male hairstyle).
Materials use the same rules as the rest of the character pipeline (texture named by the .mod's
material block, hair two-sided), loaded from Tools/build_character.py rather than copied.

    bash Tools/uepy.sh Tools/build_creation_previews.py
    bash Tools/uepy.sh Tools/build_creation_previews.py --check
    bash Tools/uepy.sh Tools/build_creation_previews.py --hair 3   # one preview only
"""

import json
import os
import sys

import unreal

PROJECT = os.path.normpath(unreal.Paths.project_dir().rstrip("/\\"))
TOOLS = os.path.join(PROJECT, "Tools")
GLTF_DIR = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "batch", "creation_preview")
DEST_ROOT = "/Game/Characters/CreationPreview"
STEMS = ["m_hair%02d" % index for index in range(1, 9)]
REPORT = os.path.join(PROJECT, "Saved", "scratch", "creation_previews_state.json")


def log(text):
    unreal.log("[LingXuJie] PREVIEWS: %s" % text)
    print(text)


def rescan(*folders):
    paths = [folder for folder in folders if folder]
    if not paths:
        return
    try:
        unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(paths, True, False)
    except Exception as error:  # noqa: BLE001
        log("registry rescan failed: %s" % error)


def load_helpers():
    path = os.path.join(TOOLS, "build_character.py")
    namespace = {"LXJ_IMPORT_ONLY": True, "__name__": "build_character_helpers", "__file__": path}
    if TOOLS not in sys.path:
        sys.path.insert(0, TOOLS)
    with open(path, encoding="utf-8") as handle:
        source = handle.read()
    exec(compile(source, path, "exec"), namespace)  # noqa: S102 - our own tool, run in the editor
    return namespace


def import_part(stem):
    source = os.path.join(GLTF_DIR, stem + ".gltf")
    if not os.path.exists(source):
        log("%-8s MISSING %s" % (stem, source))
        return None
    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = "%s/%s" % (DEST_ROOT, stem)
    task.destination_name = "SK_CreationPreview" + stem[-2:]
    task.automated = True
    task.save = True
    task.replace_existing = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    mesh = None
    for path in task.imported_object_paths or []:
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(asset, unreal.SkeletalMesh):
            mesh = asset
            break
    if mesh is None:
        log("%-8s imported nothing usable (%d path(s))" % (stem, len(task.imported_object_paths or [])))
    return mesh


def assign_materials(mesh, helpers, stem):
    slots = mesh.get_editor_property("materials")
    names = [str(entry.get_editor_property("material_slot_name")) for entry in slots]
    cache = {}
    chosen = {}
    for index, entry in enumerate(slots):
        part, slot = helpers["parse_slot"](names[index])
        if part is None:
            continue
        if part not in cache:
            cache[part] = helpers["material_blocks"](part)
        raw_texture = helpers["texture_for_part"](cache[part], slot)
        texture_name = os.path.splitext(raw_texture)[0]
        texture_ext = os.path.splitext(raw_texture)[1]
        if not texture_name:
            continue
        texture = helpers["ensure_texture"](texture_name, texture_ext)
        two_sided = any(part.startswith(prefix) for prefix in helpers["TWO_SIDED_PARTS"])
        masked = texture_name.lower() in helpers["MASKED_TEXTURES"]
        material = helpers["ensure_material"](texture_name, texture, two_sided or masked, 0.0, masked)
        if material is not None:
            chosen[index] = material

    rebuilt = []
    for index, entry in enumerate(slots):
        item = unreal.SkeletalMaterial()
        item.set_editor_property("material_slot_name", names[index])
        item.set_editor_property("material_interface", chosen.get(index))
        rebuilt.append(item)
    mesh.set_editor_property("materials", rebuilt)
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    return [{"slot": names[index],
             "material": chosen[index].get_name() if index in chosen else None} for index in range(len(slots))]


def describe(mesh, stem):
    skeleton = mesh.get_editor_property("skeleton")
    bounds = mesh.get_bounds()
    materials = []
    for entry in mesh.get_editor_property("materials"):
        material = entry.get_editor_property("material_interface")
        materials.append({
            "slot": str(entry.get_editor_property("material_slot_name")),
            "material": material.get_name() if material else None,
            "class": material.get_class().get_name() if material else None,
        })
    return {
        "stem": stem,
        "mesh": mesh.get_name(),
        "path": mesh.get_path_name(),
        "skeleton": skeleton.get_name() if skeleton else None,
        "bounds_origin": [bounds.origin.x, bounds.origin.y, bounds.origin.z],
        "bounds_extent": [bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z],
        "materials": materials,
    }


def main(argv):
    check_only = "--check" in argv
    hair = None
    for index, argument in enumerate(argv):
        if argument == "--hair" and index + 1 < len(argv):
            hair = int(argv[index + 1])
    stems = ["m_hair%02d" % hair] if hair else STEMS
    helpers = load_helpers()
    rescan(helpers["MATERIAL_DIR"], DEST_ROOT, helpers["TEXTURE_DIR"])
    report = []
    ok = 0
    for stem in stems:
        if check_only:
            folder = "%s/%s" % (DEST_ROOT, stem)
            found = [path for path in unreal.EditorAssetLibrary.list_assets(folder, recursive=True)
                     if isinstance(unreal.EditorAssetLibrary.load_asset(path), unreal.SkeletalMesh)]
            log("%-8s %s" % (stem, found[0] if found else "MISSING"))
            ok += bool(found)
            continue
        mesh = import_part(stem)
        if mesh is None:
            continue
        rescan(helpers["MATERIAL_DIR"])
        assign_materials(mesh, helpers, stem)
        info = describe(mesh, stem)
        report.append(info)
        ok += 1
        log("%-8s %-22s %d slot(s) bounds=%.0f/%.0f/%.0f" % (
            stem, mesh.get_name(), len(info["materials"]),
            info["bounds_extent"][0], info["bounds_extent"][1], info["bounds_extent"][2]))

    if not check_only:
        os.makedirs(os.path.dirname(REPORT), exist_ok=True)
        with open(REPORT, "w", encoding="utf-8") as handle:
            json.dump(report, handle, ensure_ascii=False, indent=1)
        print("WROTE " + REPORT)
    log("%d of %d preview(s) %s" % (ok, len(stems), "present" if check_only else "imported"))
    print("RESULT: creation previews %s" % ("present" if check_only else "imported"))
    return 0 if ok == len(stems) else 1


try:
    main(sys.argv[1:])
except Exception as error:  # noqa: BLE001
    import traceback
    log("FATAL: %r" % error)
    log(traceback.format_exc())
