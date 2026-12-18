"""LXJ-487 / LXJ-519: bind the fixed client's default sword (11210 + gum2) to the player character.

The fixed client's creation table (Assets/UI/char_make_options.json, CMID_WeaponType) starts with
12050 "sword", which the project's item-to-model table resolves to 11210.mod.  The sword is an
independent rigid model; the client attaches the object to the character's right-hand bone
"Bone_R" (WEAPON_ATTACH_BONENAME_R, AppearanceManager.cpp:2082 etc.) with no extra offset, and
draws it as raw * inv(node_matrix) * bone result (LXJ-517).

LXJ-519: the world player is now exported X-mirrored like the creation parts, so SM_PlayerSword is
imported through the official Interchange path from the same bone-local mirrored export as the
creation male sword, batch/creation_weapons/11210.gltf (raw * inv(node_matrix), then mirror-x).
The old duplicate of /Game/Replica/Characters/Character/11210 was the model-space centred mesh
(mean-centred, wrong rotation/offset on Bone_R).  The source texture and material plan are
unchanged: slots 11210_mat0/1 -> M_Char_gum2 / M_Char_gum2_nospec (gum2__dds, opaque, single-sided,
StaticMesh + Nanite usage).

Inputs (read-only, fixed CN2025 extraction):
  C:\\Users\\tk\\Desktop\\moxiang-study\\extracted\\Character\\11210.mod   (no bones, 190 verts)
  C:\\Users\\tk\\Desktop\\moxiang-study\\extracted\\Character\\gum2.dds   (both material blocks)
  Assets/Moxiang/ue_import/batch/creation_weapons/11210.gltf  (py Tools/export_creation_weapons.py)

Modes:
  py Tools/build_player_weapon.py --verify-inputs   # no editor needed: hashes + material flags
  bash Tools/uepy.sh Tools/build_player_weapon.py   # editor: import bone-local 11210, build gum2 materials
  bash Tools/uepy.sh Tools/build_player_weapon.py   # run again -> RERUN_CHANGED: 0

The materials are created in the player's existing material folder so the sword shares the
character material conventions; the imported /Game/Replica/Characters/Character/11210 stays
untouched (LXJ-464's import ledger keeps its original state).
"""

import hashlib
import json
import os
import struct
import sys

try:
    import unreal
except ImportError:  # direct py run: --verify-inputs does not need the editor
    unreal = None

try:
    _PROJECT_FROM_FILE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
except NameError:  # run_python exec() has no __file__
    _PROJECT_FROM_FILE = None
if _PROJECT_FROM_FILE:
    PROJECT = _PROJECT_FROM_FILE
elif unreal is not None:
    PROJECT = os.path.normpath(unreal.Paths.project_dir())
else:
    PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[0])))

# The project lives at C:\Users\tk\Desktop\lingxujie; the fixed extraction is a sibling.
STUDY = os.path.join(os.path.dirname(PROJECT), "moxiang-study")
SOURCE_MOD = os.path.join(STUDY, "extracted", "Character", "11210.mod")
SOURCE_DDS = os.path.join(STUDY, "extracted", "Character", "gum2.dds")
EXPECTED_MOD_SHA = "3f9c64023e50d91a453cb193440654d1a459e687518efd91c3c50582b8d0e9c9"
EXPECTED_DDS_SHA = "a0138d4387706243dfad93d5164cb34f053a210efc3d5d33dfbae0041f766bc3"

SRC_MESH_ASSET = "/Game/Replica/Characters/Character/11210"
SWORD_TEXTURE = "/Game/Replica/Textures/Character/gum2__dds"
DEST_MESH_DIR = "/Game/Moxiang/Skeletal/Characters/m_character_stand/Meshes"
DEST_MESH_NAME = "SM_PlayerSword"
DEST_MESH_PATH = DEST_MESH_DIR + "/" + DEST_MESH_NAME
DEST_MATERIAL_DIR = "/Game/Moxiang/Skeletal/Characters/m_character_stand/Materials"
# LXJ-519: same bone-local mirrored export as the creation male sword (SM_CreationWeaponSwordM).
SWORD_GLTF = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "batch", "creation_weapons",
                          "11210.gltf")
MATERIAL_SPECS = (
    # slot name in the source mesh, new material name, source fShineStrength, UE Specular input
    ("11210_mat0", "M_Char_gum2", 0.8, None),      # specular enabled in source; keep UE default
    ("11210_mat1", "M_Char_gum2_nospec", 0.0, 0.0),  # source disables D3D specular
)
MATERIAL_BLOCK_MARKER = 0x00F00000
MATERIAL_BLOCK_SIZE = 1444


def log(text):
    print(text, flush=True)
    if unreal is not None:
        unreal.log("[LingXuJie] PLAYER_WEAPON: %s" % text)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def gltf_expected_bounds():
    """(origin, extent) in UE cm of the bone-local glTF: Interchange maps axes (x, z, y)."""
    if not os.path.isfile(SWORD_GLTF):
        return None
    with open(SWORD_GLTF, encoding="utf-8") as handle:
        gltf = json.load(handle)
    mins = [1e9, 1e9, 1e9]
    maxs = [-1e9, -1e9, -1e9]
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            acc = gltf["accessors"][prim["attributes"]["POSITION"]]
            for i in range(3):
                mins[i] = min(mins[i], acc["min"][i])
                maxs[i] = max(maxs[i], acc["max"][i])
    center = [(mins[i] + maxs[i]) * 50.0 for i in range(3)]
    extent = [(maxs[i] - mins[i]) * 50.0 for i in range(3)]
    # glTF (x, y, z) -> UE (x, z, y)
    return (center[0], center[2], center[1]), (extent[0], extent[2], extent[1])


def bounds_match(mesh, tolerance=0.6):
    expected = gltf_expected_bounds()
    if expected is None or mesh is None:
        return False
    expected_origin, expected_extent = expected
    bounds = mesh.get_bounds()
    got_origin = (bounds.origin.x, bounds.origin.y, bounds.origin.z)
    got_extent = (bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z)
    return (all(abs(a - b) <= tolerance for a, b in zip(got_origin, expected_origin)) and
            all(abs(a - b) <= tolerance for a, b in zip(got_extent, expected_extent)))


def parse_material_blocks(path):
    """Read the MOD material table: 7 scalars at +0, ten 128-byte texture slots, name + flag."""
    data = open(path, "rb").read()
    offset = 28
    blocks = []
    while offset + 8 <= len(data):
        marker, size = struct.unpack_from("<II", data, offset)
        payload = offset + 8
        if marker == MATERIAL_BLOCK_MARKER and size == MATERIAL_BLOCK_SIZE and payload + size <= len(data):
            def text(at):
                raw = data[payload + at:payload + at + 32]
                return raw.split(b"\x00")[0].decode("ascii", "ignore").strip()
            blocks.append({
                "texture": text(0x9C),
                "name": text(0x51C),
                "flag": struct.unpack_from("<I", data, payload + 0x5A0)[0],
                "shine_strength": struct.unpack_from("<f", data, payload + 0x18)[0],
                "transparency": struct.unpack_from("<f", data, payload + 0x10)[0],
            })
        if size <= 0:
            break
        offset = payload + size
    return blocks


def verify_inputs():
    problems = []
    if not os.path.isfile(SOURCE_MOD):
        problems.append("missing %s" % SOURCE_MOD)
    if not os.path.isfile(SOURCE_DDS):
        problems.append("missing %s" % SOURCE_DDS)
    if not os.path.isfile(SWORD_GLTF):
        problems.append("missing %s (run py Tools/export_creation_weapons.py)" % SWORD_GLTF)
    if problems:
        for item in problems:
            log("  INPUT_PROBLEM: %s" % item)
        log("INPUTS: FAIL")
        return 1

    mod_sha = sha256_file(SOURCE_MOD)
    dds_sha = sha256_file(SOURCE_DDS)
    if mod_sha != EXPECTED_MOD_SHA:
        problems.append("11210.mod sha256 %s != %s" % (mod_sha, EXPECTED_MOD_SHA))
    if dds_sha != EXPECTED_DDS_SHA:
        problems.append("gum2.dds sha256 %s != %s" % (dds_sha, EXPECTED_DDS_SHA))
    blocks = parse_material_blocks(SOURCE_MOD)
    if len(blocks) != len(MATERIAL_SPECS):
        problems.append("material block count %d != %d" % (len(blocks), len(MATERIAL_SPECS)))
    for index, block in enumerate(blocks):
        log("  block %d name=%s texture=%s flag=0x%x shine_strength=%.6f transparency=%.6f"
            % (index, block["name"], block["texture"], block["flag"],
               block["shine_strength"], block["transparency"]))
        if index < len(MATERIAL_SPECS):
            expected_shine = MATERIAL_SPECS[index][2]
            if abs(block["shine_strength"] - expected_shine) > 1e-5:
                problems.append("block %d shine_strength %.6f != %.1f"
                                % (index, block["shine_strength"], expected_shine))
        if block["texture"].lower().split(".")[0] != "gum2":
            problems.append("block %d texture %r is not gum2" % (index, block["texture"]))
        if block["flag"] & 0x100:
            problems.append("block %d flag 0x%x has MATERIAL_TYPE_2SIDE; update the material plan"
                            % (index, block["flag"]))
    log("SWORD_INPUTS: mod_sha256=%s dds_sha256=%s blocks=%d" % (mod_sha, dds_sha, len(blocks)))
    expected = gltf_expected_bounds()
    if expected is not None:
        log("SWORD_GLTF: bone_local origin=(%.2f, %.2f, %.2f) extent=(%.2f, %.2f, %.2f)"
            % (expected[0] + expected[1]))
    if problems:
        for item in problems:
            log("  INPUT_PROBLEM: %s" % item)
        log("INPUTS: FAIL")
        return 1
    log("INPUTS: PASS")
    return 0


# ---------------------------------------------------------------- editor ----

def load_asset(path):
    return unreal.EditorAssetLibrary.load_asset(path)


def same_asset(a, b):
    return a is not None and b is not None and a.get_path_name() == b.get_path_name()


def material_state(material, texture, specular, check_flags=True):
    """Return (ok, description) without mutating anything."""
    problems = []
    if not isinstance(material, unreal.Material):
        return False, "not a UMaterial (%s)" % (material.get_class().get_name() if material else "None")
    samples = []
    for expression in unreal.MaterialEditingLibrary.get_material_expressions(material):
        if isinstance(expression, unreal.MaterialExpressionTextureSample):
            samples.append(expression)
    if not any(same_asset(sample.get_editor_property("texture"), texture) for sample in samples):
        problems.append("no texture sample for %s" % texture.get_path_name())
    spec_node = unreal.MaterialEditingLibrary.get_material_property_input_node(
        material, unreal.MaterialProperty.MP_SPECULAR)
    if specular is not None:
        if not isinstance(spec_node, unreal.MaterialExpressionConstant):
            problems.append("Specular input is not a constant")
        elif abs(spec_node.get_editor_property("r") - specular) > 1e-6:
            problems.append("Specular constant %.3f != %.3f" % (spec_node.get_editor_property("r"), specular))
    if material.get_editor_property("blend_mode") != unreal.BlendMode.BLEND_OPAQUE:
        problems.append("blend mode is not opaque")
    if bool(material.get_editor_property("two_sided")):
        problems.append("material is two-sided but source flag is 0x1")
    if not unreal.MaterialEditingLibrary.has_material_usage(
            material, unreal.MaterialUsage.MATUSAGE_STATIC_MESH):
        problems.append("missing MATUSAGE_STATIC_MESH")
    if check_flags and not bool(material.get_editor_property("used_with_nanite")):
        # LXJ-519: the Interchange import of the bone-local glTF creates a Nanite static mesh (same
        # as LXJ-513's weapon import); without this usage flag PIE logs "missing usage flag Nanite".
        problems.append("missing used_with_nanite")
    return (not problems), "; ".join(problems) if problems else "ok"


def ensure_material(name, texture, specular):
    """Create the material once; an existing material is never rebuilt (it may already be rooted)."""
    path = "%s/%s" % (DEST_MATERIAL_DIR, name)
    existing = load_asset(path)
    if existing is not None:
        ok, why = material_state(existing, texture, specular, check_flags=False)
        log("material %s exists: %s" % (name, why))
        if not ok:
            return None, False
        if not bool(existing.get_editor_property("used_with_nanite")):
            existing.set_editor_property("used_with_nanite", True)
            unreal.MaterialEditingLibrary.recompile_material(existing)
            unreal.EditorAssetLibrary.save_loaded_asset(existing)
            log("material %s: enabled used_with_nanite" % name)
            return existing, True
        return existing, False

    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, DEST_MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if material is None:
        log("could not create %s" % path)
        return None, False

    library = unreal.MaterialEditingLibrary
    sample = library.create_material_expression(material, unreal.MaterialExpressionTextureSample, -400, 0)
    sample.set_editor_property("texture", texture)
    library.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    roughness = library.create_material_expression(material, unreal.MaterialExpressionConstant, -400, 200)
    roughness.set_editor_property("r", 0.85)
    library.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)

    if specular is not None:
        constant = library.create_material_expression(
            material, unreal.MaterialExpressionConstant, -400, 320)
        constant.set_editor_property("r", float(specular))
        library.connect_material_property(constant, "", unreal.MaterialProperty.MP_SPECULAR)

    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    material.set_editor_property("two_sided", False)
    usage = unreal.MaterialUsage.MATUSAGE_STATIC_MESH
    if not library.has_material_usage(material, usage):
        library.set_material_usage(material, usage)
    material.set_editor_property("used_with_nanite", True)
    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("material %s <- %s (specular=%s)" % (name, texture.get_name(),
                                             "default" if specular is None else "%.1f" % specular))
    return material, True


def import_sword_mesh():
    """Official Interchange import of the bone-local mirrored 11210 glTF as SM_PlayerSword."""
    if not os.path.isfile(SWORD_GLTF):
        log("missing %s (run py Tools/export_creation_weapons.py)" % SWORD_GLTF)
        return None
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    pipeline.set_editor_property("pipeline_display_name", "LXJ519 player sword import")
    pipeline.set_editor_property("use_source_name_for_asset", False)
    pipeline.set_editor_property("asset_name", DEST_MESH_NAME)
    pipeline.set_editor_property("scene_name_sub_folder", False)
    pipeline.set_editor_property("asset_type_sub_folders", False)
    material_pipeline = pipeline.get_editor_property("material_pipeline")
    material_pipeline.set_editor_property("import_materials", False)
    common = pipeline.get_editor_property("common_meshes_properties")
    common.set_editor_property("recompute_normals", False)
    override = unreal.InterchangePipelineStackOverride()
    override.add_pipeline(pipeline)
    task = unreal.AssetImportTask()
    task.filename = SWORD_GLTF
    task.destination_path = DEST_MESH_DIR
    task.destination_name = DEST_MESH_NAME
    task.automated = True
    task.save = True
    task.replace_existing = True
    task.set_editor_property("options", override)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    paths = list(task.imported_object_paths or [])
    log("imported %d path(s): %s" % (len(paths), ", ".join(
        str(path).rsplit("/", 1)[-1] for path in paths)))
    try:
        unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([DEST_MESH_DIR], True, False)
    except Exception as error:  # noqa: BLE001
        log("registry rescan failed: %s" % error)
    mesh = load_asset(DEST_MESH_PATH)
    return mesh if isinstance(mesh, unreal.StaticMesh) else None


def build_sword_mesh(materials):
    expected_names = [spec[0] for spec in MATERIAL_SPECS]
    changed = False
    dest = load_asset(DEST_MESH_PATH)
    if not isinstance(dest, unreal.StaticMesh) or not bounds_match(dest):
        # LXJ-519: the old asset was the model-space duplicate of /Game/Replica/.../11210; replace
        # it with the bone-local mirrored glTF.  When the bounds already match the glTF, keep it
        # (second run stays idempotent: RERUN_CHANGED: 0).
        dest = import_sword_mesh()
        if dest is None:
            log("Interchange import of %s failed" % SWORD_GLTF)
            return None, False
        changed = True
    source_slots = list(dest.get_editor_property("static_materials"))
    source_names = [str(entry.get_editor_property("material_slot_name")) for entry in source_slots]
    if source_names != expected_names:
        log("imported slot names %s != expected %s" % (source_names, expected_names))
        return None, False

    current = list(dest.get_editor_property("static_materials"))
    wanted = []
    for index, entry in enumerate(current):
        item = unreal.StaticMaterial()
        name = source_names[index] if index < len(source_names) else str(
            entry.get_editor_property("material_slot_name"))
        item.set_editor_property("material_slot_name", name)
        item.set_editor_property("material_interface", materials[index] if index < len(materials) else None)
        wanted.append(item)
    needs_write = changed or len(current) != len(wanted)
    if not needs_write:
        for index, entry in enumerate(current):
            if not same_asset(entry.get_editor_property("material_interface"), materials[index]):
                needs_write = True
                break
    if needs_write:
        dest.set_editor_property("static_materials", wanted)
        unreal.EditorAssetLibrary.save_loaded_asset(dest)
        changed = True
    return dest, changed


def check_mesh(mesh, texture):
    problems = []
    if mesh is None or not isinstance(mesh, unreal.StaticMesh):
        return ["mesh missing or not StaticMesh"]
    slots = list(mesh.get_editor_property("static_materials"))
    if len(slots) != len(MATERIAL_SPECS):
        problems.append("slot count %d != %d" % (len(slots), len(MATERIAL_SPECS)))
    for index, entry in enumerate(slots):
        name = str(entry.get_editor_property("material_slot_name"))
        material = entry.get_editor_property("material_interface")
        if index < len(MATERIAL_SPECS):
            expected_name, expected_mat, _shine, specular = MATERIAL_SPECS[index]
            if name != expected_name:
                problems.append("slot %d name %s != %s" % (index, name, expected_name))
            if material is None or material.get_name() != expected_mat:
                problems.append("slot %d material %s != %s"
                                % (index, material.get_name() if material else None, expected_mat))
                continue
            ok, why = material_state(material, texture, specular)
            if not ok:
                problems.append("slot %d %s: %s" % (index, expected_mat, why))
    expected = gltf_expected_bounds()
    bounds = mesh.get_bounds()
    got = (bounds.origin.x, bounds.origin.y, bounds.origin.z,
           bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z)
    if expected is None:
        problems.append("missing bone-local glTF %s" % SWORD_GLTF)
    else:
        want = expected[0] + expected[1]
        if any(abs(a - b) > 0.6 for a, b in zip(got, want)):
            problems.append("bounds origin/extent (%.2f,%.2f,%.2f)/(%.2f,%.2f,%.2f) != bone-local glTF "
                            "(%.2f,%.2f,%.2f)/(%.2f,%.2f,%.2f)" % (got + want))
    return problems


def editor_main():
    texture = load_asset(SWORD_TEXTURE)
    if not isinstance(texture, unreal.Texture2D):
        log("texture %s missing or not a Texture2D" % SWORD_TEXTURE)
        log("PLAYER_WEAPON: FAIL")
        return 1

    materials = []
    changed = 0
    for _slot_name, material_name, _shine, specular in MATERIAL_SPECS:
        material, created = ensure_material(material_name, texture, specular)
        if material is None:
            log("PLAYER_WEAPON: FAIL (material %s)" % material_name)
            return 1
        materials.append(material)
        changed += 1 if created else 0

    mesh, mesh_changed = build_sword_mesh(materials)
    if mesh is None:
        log("PLAYER_WEAPON: FAIL")
        return 1
    changed += 1 if mesh_changed else 0

    problems = check_mesh(mesh, texture)
    if problems:
        for item in problems:
            log("  CHECK_PROBLEM: %s" % item)
        log("PLAYER_WEAPON: FAIL")
        return 1
    bounds = mesh.get_bounds()
    expected = gltf_expected_bounds()
    log("SWORD_MESH: %s slots=%d bounds_origin=(%.3f,%.3f,%.3f) bounds_extent=(%.3f,%.3f,%.3f) "
        "gltf_expected=%s"
        % (mesh.get_path_name(), len(mesh.get_editor_property("static_materials")),
           bounds.origin.x, bounds.origin.y, bounds.origin.z,
           bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z,
           ("(%.2f,%.2f,%.2f)/(%.2f,%.2f,%.2f)" % (expected[0] + expected[1]))
           if expected else "missing"))
    log("RERUN_CHANGED: %d" % changed)
    log("PLAYER_WEAPON: PASS")
    return 0


def main(argv):
    if "--verify-inputs" in argv:
        return verify_inputs()
    if unreal is None:
        log("this mode needs the editor: run bash Tools/uepy.sh Tools/build_player_weapon.py")
        return 2
    return editor_main()


try:
    _RESULT = main(sys.argv[1:])
except Exception as _error:  # noqa: BLE001 - keep the editor-side failure visible
    import traceback
    log("FATAL: %r" % _error)
    log(traceback.format_exc())
    _RESULT = 1
