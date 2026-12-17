"""Import the character-creation parts and give each one its own material, in one editor pass.

Prerequisite (run in a normal shell first):

    py Tools/export_creation_parts.py

This tool imports the 17 glTFs it wrote into /Game/Moxiang/Skeletal/CreationParts/ and assigns materials with
the same rules Tools/build_character.py uses for the player (texture name read from the .mod material
block, worn layers pushed out, alpha-cut cloth masked) - it loads those helpers from that file instead of
copying them, so a fix there reaches both.

    bash Tools/uepy.sh Tools/build_creation_parts.py
    bash Tools/uepy.sh Tools/build_creation_parts.py --check
    bash Tools/uepy.sh Tools/import_creation_base.py     # only the base (7 stance clips), the live scene's path

`--only <stem[,stem]>` selects stems and `--dest <path>` overrides the destination; note that uepy has no
argv channel, so the base-only run goes through Tools/import_creation_base.py (which sets sys.argv).

Why separate assets per part: the creation screen swaps hair and face live. In the merged player mesh a
hairstyle is only a material slot, which cannot be swapped for a different shape.

The base carries all 7 stance clips (stand_default + the six weapon stances used by the creation
motion switch); the hair/face parts keep their single stand clip and follow the base pose through
Leader Pose. The player's own rig (SK_Man) keeps its clips.
"""

import json
import os
import sys

import unreal

PROJECT = os.path.normpath(unreal.Paths.project_dir().rstrip("/\\"))
TOOLS = os.path.join(PROJECT, "Tools")
GLTF_DIR = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "batch", "creation")
MANIFEST = os.path.join(PROJECT, "Assets", "UI", "character_creation_parts.json")
# The male library is the live scene's /Game/Moxiang/Skeletal/CreationParts; the female library is
# CreationPartsW. Both destinations come from the manifest that creation_part_lists.py derives
# from the fixed client (the old /Game/Moxiang/Skeletal/Creation namespace is superseded).
DEST_ROOT = "/Game/Moxiang/Skeletal/CreationParts"


def load_libraries():
    if not os.path.exists(MANIFEST):
        raise SystemExit("missing %s; run py Tools/creation_part_lists.py --write" % MANIFEST)
    with open(MANIFEST, encoding="utf-8") as handle:
        return json.load(handle)["libraries"]


def library_stems(profile):
    return [profile["base_stem"]] + list(profile["hair"]) + list(profile["face"])


def log(text):
    unreal.log("[LingXuJie] CREATION: %s" % text)
    print(text)


def rescan(*folders):
    """Make freshly created packages visible to the asset registry.

    Without this, LoadAsset of a material that was created moments earlier fails with "could not be
    found in the Asset Registry" (measured 2026-11-29 for M_Char_m_hair02..08), and the slot assignment
    silently loses the material.
    """
    paths = [folder for folder in folders if folder]
    if not paths:
        return
    try:
        unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(paths, True, False)
    except Exception as error:  # noqa: BLE001 - the scan is a convenience, not a requirement
        log("registry rescan failed: %s" % error)


def load_helpers():
    """Exec build_character.py with its main() suppressed, and hand back its namespace."""
    path = os.path.join(TOOLS, "build_character.py")
    namespace = {"LXJ_IMPORT_ONLY": True, "__name__": "build_character_helpers", "__file__": path}
    if TOOLS not in sys.path:
        sys.path.insert(0, TOOLS)
    with open(path, encoding="utf-8") as handle:
        source = handle.read()
    exec(compile(source, path, "exec"), namespace)  # noqa: S102 - our own tool, run in the editor
    return namespace


def import_options():
    """glTF import options with animation import off."""
    try:
        options = unreal.GLTFImportOptions()
    except Exception as error:  # noqa: BLE001
        log("no GLTFImportOptions available (%s); importing with defaults" % error)
        return None
    # Each part glTF carries the same stand_default animation authored against its own skeleton.
    # Importing it gives every part its own clip, which is the only reliable way to pose parts whose
    # skeletons differ (a shared clip from another rig does not retarget just by being "compatible").
    for name, value in (("import_animations", True), ("import_skeletal_meshes", True)):
        try:
            options.set_editor_property(name, value)
        except Exception:  # noqa: BLE001 - property names differ between engine versions
            pass
    return options


def import_part(stem, options):
    source = os.path.join(GLTF_DIR, stem + ".gltf")
    if not os.path.exists(source):
        log("%-14s MISSING %s" % (stem, source))
        return None
    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = "%s/%s" % (DEST_ROOT, stem)
    task.destination_name = "SK_Creation" + stem.replace("creation_base", "Base").title().replace("_", "")
    task.automated = True
    task.save = True
    task.replace_existing = True
    if options is not None:
        task.options = options
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])

    mesh = None
    for path in task.imported_object_paths or []:
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(asset, unreal.SkeletalMesh):
            mesh = asset
            break
    if mesh is None:
        log("%-14s imported nothing usable (%d path(s))" % (stem, len(task.imported_object_paths or [])))
    return mesh


def find_existing_mesh(stem):
    """The SkeletalMesh already imported for this stem (LXJ-518 --materials-only, no re-import)."""
    folder = "%s/%s" % (DEST_ROOT, stem)
    rescan(folder)
    for path in unreal.EditorAssetLibrary.list_assets(folder, recursive=True):
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(asset, unreal.SkeletalMesh):
            return asset
    return None


def report_animations(stem):
    """Read back the AnimSequence assets Interchange created for this stem and log their names."""
    folder = "%s/%s" % (DEST_ROOT, stem)
    rescan(folder)
    names = []
    for path in unreal.EditorAssetLibrary.list_assets(folder, recursive=True):
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(asset, unreal.AnimSequence):
            names.append(asset.get_name())
    names.sort()
    log("%-14s %d animation(s): %s" % (stem, len(names), ", ".join(names) if names else "none"))
    return names


def assign_materials(mesh, helpers, stem):
    """Same slot logic as the player: slot name -> part/material block -> texture name -> material."""
    slots = mesh.get_editor_property("materials")
    if not slots:
        log("%-14s has no material slots" % stem)
        return 0
    names = [str(entry.get_editor_property("material_slot_name")) for entry in slots]

    cache = {}
    chosen = {}
    assigned = 0
    for index, entry in enumerate(slots):
        slot_name = names[index]
        part, slot = helpers["parse_slot"](slot_name)
        if part is None:
            log("  [%d] %-20s unparseable slot name, left alone" % (index, slot_name))
            continue
        if part not in cache:
            cache[part] = helpers["material_blocks"](part)
        raw_texture = helpers["texture_for_part"](cache[part], slot)
        texture_name = os.path.splitext(raw_texture)[0]
        texture_ext = os.path.splitext(raw_texture)[1]
        # LXJ-508: the default outfit must match the original-client reference crops (teal sash / blue
        # trousers, dark cloth boots). build_character.TEXTURE_OVERRIDES holds the verified mapping
        # (23250 -> sm_dress02, 27250 -> m_foots) that the player build already uses.
        if part in helpers.get("TEXTURE_OVERRIDES", {}):
            texture_name = helpers["TEXTURE_OVERRIDES"][part]
            texture_ext = None
        if not texture_name:
            log("  [%d] %-20s no texture named by the source block" % (index, slot_name))
            continue
        # LXJ-518: the block's extension picks the texture variant (.tif flipped / .tga -> .dds).
        texture = helpers["ensure_texture"](texture_name, texture_ext)
        two_sided = any(part.startswith(prefix) for prefix in helpers["TWO_SIDED_PARTS"])
        push = helpers["PUSH_CM"] if part in helpers["WEARABLE_PARTS"] else 0.0
        masked = texture_name.lower() in helpers["MASKED_TEXTURES"]
        material = helpers["ensure_material"](texture_name, texture, two_sided or masked, push, masked)
        if material is None:
            continue
        chosen[index] = material
        assigned += 1

    helpers["rebuild_slots"](mesh, chosen, names)
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    return assigned


def clear_physics_asset(mesh, stem):
    """Preview parts do not simulate physics; drop the Interchange-generated PhysicsAsset reference.

    LXJ-512 measured: after the mirrored re-import the female base's generated PhysicsAsset made
    USkeletalMeshComponent::CalcBounds report 253 cm for a 149 cm mesh (PhysicsAsset->CalcAABB in
    CalcMeshBound), so the PIE framing camera backed into the wall and the viewport rendered black.
    With the reference cleared the component bounds equal the mesh bounds (149 cm, camera target
    log "feet 0, head 149").
    """
    try:
        physics = mesh.get_editor_property("physics_asset")
        if physics is None:
            return
        mesh.set_editor_property("physics_asset", None)
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
        log("%-14s cleared physics asset %s (preview bounds)" % (stem, physics.get_name()))
    except Exception as error:  # noqa: BLE001
        log("%-14s physics asset clear failed: %s" % (stem, error))


def main(argv):
    global DEST_ROOT
    check_only = "--check" in argv
    materials_only = "--materials-only" in argv
    only = set()
    wanted_library = "male"
    dest_override = None
    for index, argument in enumerate(argv):
        if argument == "--dest" and index + 1 < len(argv):
            dest_override = argv[index + 1]
        if argument == "--library" and index + 1 < len(argv):
            wanted_library = argv[index + 1]
        if argument == "--only" and index + 1 < len(argv):
            only = {item.strip() for item in argv[index + 1].split(",") if item.strip()}
    libraries = load_libraries()
    if wanted_library == "all":
        selected = list(libraries)
    elif wanted_library in libraries:
        selected = [wanted_library]
    else:
        log("unknown --library %r (choose male, female or all)" % wanted_library)
        return 2
    known = {stem for sex in selected for stem in library_stems(libraries[sex])}
    unknown = sorted(only - known)
    if unknown:
        log("--only names not in the selected libraries: %s" % ", ".join(unknown))
        return 2

    helpers = load_helpers()
    options = import_options()

    imported = []
    for sex in selected:
        profile = libraries[sex]
        DEST_ROOT = dest_override or profile["dest"]
        rescan(helpers["MATERIAL_DIR"], DEST_ROOT, helpers["TEXTURE_DIR"])
        log("library %s -> %s" % (sex, DEST_ROOT))
        for stem in library_stems(profile):
            if only and stem not in only:
                continue
            if check_only:
                folder = "%s/%s" % (DEST_ROOT, stem)
                found = [path for path in unreal.EditorAssetLibrary.list_assets(folder, recursive=True)
                         if isinstance(unreal.EditorAssetLibrary.load_asset(path), unreal.SkeletalMesh)]
                log("%-14s %s" % (stem, found[0] if found else "MISSING"))
                report_animations(stem)
                imported.append(bool(found))
                continue
            if materials_only:
                mesh = find_existing_mesh(stem)
                if mesh is None:
                    log("%-14s MISSING existing mesh under %s/%s (materials-only)" % (stem, DEST_ROOT, stem))
                    imported.append(False)
                    continue
            else:
                mesh = import_part(stem, options)
                if mesh is None:
                    imported.append(False)
                    continue
            # New materials are only visible to load_asset after a registry scan.
            rescan(helpers["MATERIAL_DIR"])
            assigned = assign_materials(mesh, helpers, stem)
            if not materials_only:
                clear_physics_asset(mesh, stem)
            report_animations(stem)
            log("%-14s %-58s %d slot(s)" % (stem, mesh.get_path_name().rsplit("/", 1)[-1], assigned))
            imported.append(True)

    log("%d of %d part(s) %s" % (sum(1 for ok in imported if ok), len(imported),
                                 "present" if check_only else ("refreshed" if materials_only else "imported")))
    log("CREATION_PARTS_BUILD: %s (%d/%d)" % (
        "PASS" if imported and all(imported) else "FAIL",
        sum(1 for ok in imported if ok), len(imported)))
    return 0 if all(imported) else 1


try:
    main(sys.argv[1:])
except Exception as error:  # noqa: BLE001
    import traceback
    log("FATAL: %r" % error)
    log(traceback.format_exc())
