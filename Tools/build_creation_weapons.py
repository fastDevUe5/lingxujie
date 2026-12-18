"""LXJ-513: import the creation-preview weapon models (rows 0-5) and give each one its material.

Prerequisite (normal shell first):

    py Tools/export_creation_weapons.py

What it does, once per run (idempotent):

  * 7 materials in /Game/Moxiang/Skeletal/CharMakeWeapons/Materials, built on the same rules as the
    player sword (Tools/build_player_weapon.py): BaseColor <- the source texture, Roughness 0.85,
    Specular constant 0 when the MOD material block's fShineStrength is 0 (M_Char_*_nospec) and the
    UE default when it is not (21210 shine 7.0, gum2 block 0 shine 0.8), two_sided from dwFlag bit
    0x100 (MATERIAL_TYPE_2SIDE), opaque, StaticMesh usage (k01 also SkeletalMesh);
  * 14 models imported through the official Interchange glTF path with a pipeline override
    (import_materials off, flat destination, asset name from the table) into
    /Game/Moxiang/Skeletal/CharMakeWeapons/<stem>/<asset>;
  * every material slot points at the matching M_Char_* asset (static_materials /
    SkeletalMaterial array), the skinned 拳 pair gets its Importer PhysicsAsset reference cleared
    (preview parts do not simulate physics; LXJ-512 measured how an Interchange PhysicsAsset
    inflates the component bounds).
  * LXJ-517: male sword 11210 -> SM_CreationWeaponSwordM (bone-local mirrored mesh); LXJ-520: female
    sword w11210 -> SM_CreationWeaponSwordW (same bone-local mirrored rule); their two gum2 blocks
    pick M_Char_gum2 (shine 0.8) / M_Char_gum2_nospec (shine 0) by the block's shine.

        py Tools/build_creation_weapons.py --verify-inputs       # no editor: source blocks vs table
        bash Tools/uepy.sh Tools/build_creation_weapons.py --check
        bash Tools/uepy.sh Tools/build_creation_weapons.py --only 15210,19210   # pilot
        Tools/import_creation_weapons.sh                         # commandlet, GUI closed (14 models)

Expected last line: CREATION_WEAPONS_BUILD: PASS (14/14).
"""

import os
import re
import struct
import sys

try:
    import unreal
except ImportError:  # --verify-inputs runs without the editor
    unreal = None

try:
    _PROJECT_FROM_FILE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
except NameError:
    _PROJECT_FROM_FILE = None
if _PROJECT_FROM_FILE:
    PROJECT = _PROJECT_FROM_FILE
elif unreal is not None:
    PROJECT = os.path.normpath(unreal.Paths.project_dir())
else:
    PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(sys.argv[0])))
TOOLS = os.path.join(PROJECT, "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import export_creation_weapons as export  # noqa: E402
import lxj_sources  # noqa: E402

DEST_ROOT = "/Game/Moxiang/Skeletal/CharMakeWeapons"
MATERIAL_DIR = DEST_ROOT + "/Materials"
TEXTURE_ROOT = "/Game/Replica/Textures/Character"
GLTF_DIR = export.OUT

MATERIAL_BLOCK_MARKER = 0x00F00000
MATERIAL_BLOCK_SIZE = 1444
MATERIAL_TYPE_2SIDE = 0x100

# Material plan: texture stem -> (asset name, two_sided, Specular constant or None for UE default,
# skeletal usage). Source facts (verify-inputs re-reads them from the fixed .mod files):
#   gum2   flag 0x1   shine 0.8  single-sided, UE default specular (11210 block 0, LXJ-517)
#   gum2   flag 0x1   shine 0    single-sided, no specular (11210 block 1, LXJ-517)
#   k01    flag 0x101 shine 0    two-sided, no specular (13210 / w13210, 2 blocks each)
#   do2    flag 0x1   shine 0    single-sided, no specular (15210 / w15210)
#   17250  flag 0x101 shine 0    two-sided, no specular (17250 / w_17250)
#   19210  flag 0x101 shine 0    two-sided, no specular (19210 / w19210)
#   21210  flag 0x101 shine 7.0  two-sided, UE default specular (21210_r/_l, w21210_r/_l)
MATERIAL_SPECS = (
    {"name": "M_Char_gum2", "texture": "gum2", "two_sided": False, "specular": None,
     "skeletal": False},
    {"name": "M_Char_gum2_nospec", "texture": "gum2", "two_sided": False, "specular": 0.0,
     "skeletal": False},
    {"name": "M_Char_k01_2s_nospec", "texture": "k01", "two_sided": True, "specular": 0.0,
     "skeletal": True},
    {"name": "M_Char_do2_nospec", "texture": "do2", "two_sided": False, "specular": 0.0,
     "skeletal": False},
    {"name": "M_Char_17250_2s_nospec", "texture": "17250", "two_sided": True, "specular": 0.0,
     "skeletal": False},
    {"name": "M_Char_19210_2s_nospec", "texture": "19210", "two_sided": True, "specular": 0.0,
     "skeletal": False},
    {"name": "M_Char_21210_2s", "texture": "21210", "two_sided": True, "specular": None,
     "skeletal": False},
)
SPECS_BY_TEXTURE = {}
for _spec in MATERIAL_SPECS:
    SPECS_BY_TEXTURE.setdefault(_spec["texture"], []).append(_spec)
SLOT_RE = re.compile(r"^(.*)_mat(\d+)$")
# Measured after the first commandlet import: male 13210 -> 95 bones (second root 'Bip01 Footsteps'
# is dropped, exactly like SK_CreationBase 95), female w13210 -> 96 (like SK_CreationBaseW 96).
EXPECTED_BONES = {"13210": 95, "w13210": 96}


def log(text):
    unreal.log("[LingXuJie] WEAPON: %s" % text) if unreal is not None else None
    print(text, flush=True)


def parse_material_blocks(path):
    """MOD material table: 7 scalars at +0, ten 128-byte texture slots, name + flag (+0x5A0)."""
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


_BLOCKS = {}


def source_blocks(stem):
    if stem not in _BLOCKS:
        path = lxj_sources.sources.mod(stem)
        if not path:
            raise SystemExit("source %s.mod not found" % stem)
        _BLOCKS[stem] = parse_material_blocks(path)
    return _BLOCKS[stem]


def spec_for_texture(texture, block=None):
    """Material spec for a MOD block. LXJ-517: gum2 has two blocks with the same texture (shine
    0.8 -> default Specular, shine 0 -> Specular 0), so the block's shine picks the spec."""
    stem = os.path.splitext(texture)[0].lower()
    candidates = SPECS_BY_TEXTURE.get(stem) or []
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]
    if block is not None:
        for spec in candidates:
            if (block["shine_strength"] > 0.0) == (spec["specular"] is None):
                return spec
    return None


def material_spec_for_slot(slot_name):
    """Slot name <stem>_mat<file index> -> material spec from that MOD block index."""
    match = SLOT_RE.match(slot_name)
    if not match:
        return None, None
    stem, index = match.group(1), int(match.group(2))
    blocks = source_blocks(stem)
    if index >= len(blocks):
        return None, None
    return spec_for_texture(blocks[index]["texture"], blocks[index]), blocks[index]


def asset_path(spec):
    return "%s/%s/%s.%s" % (DEST_ROOT, spec["stem"], spec["asset"], spec["asset"])


def gltf_path(spec):
    return os.path.join(GLTF_DIR, spec["stem"] + ".gltf")


# ---------------------------------------------------------------- no editor

def verify_inputs():
    problems = []
    checked = 0
    for spec in export.WEAPONS:
        try:
            blocks = source_blocks(spec["stem"])
        except SystemExit as error:
            problems.append("%s: %s" % (spec["stem"], error))
            continue
        if not blocks:
            problems.append("%s: no material blocks" % spec["stem"])
            continue
        for index, block in enumerate(blocks):
            material = spec_for_texture(block["texture"], block)
            if material is None:
                problems.append("%s block %d: texture %r not in the material plan"
                                % (spec["stem"], index, block["texture"]))
                continue
            two_sided = bool(block["flag"] & MATERIAL_TYPE_2SIDE)
            if two_sided != material["two_sided"]:
                problems.append("%s block %d: two_sided %s != plan %s (flag 0x%x)"
                                % (spec["stem"], index, two_sided, material["two_sided"], block["flag"]))
            if (block["shine_strength"] > 0.0) != (material["specular"] is None):
                problems.append("%s block %d: shine %.3f vs plan specular %s"
                                % (spec["stem"], index, block["shine_strength"], material["specular"]))
            if not os.path.exists(gltf_path(spec)):
                problems.append("%s: missing %s" % (spec["stem"], gltf_path(spec)))
            checked += 1
        log("%-10s %d block(s): %s" % (spec["stem"], len(blocks), "; ".join(
            "%s flag=0x%x shine=%.1f -> %s" % (b["texture"], b["flag"], b["shine_strength"],
                                              (spec_for_texture(b["texture"], b) or {}).get("name", "?"))
            for b in blocks)))
    log("weapon mod sources: %d models, %d material blocks checked, %d materials in plan"
        % (len(export.WEAPONS), checked, len(MATERIAL_SPECS)))
    for problem in problems:
        log("  INPUT_PROBLEM: %s" % problem)
    log("CREATION_WEAPONS_INPUTS: %s" % ("PASS" if not problems else "FAIL"))
    return 1 if problems else 0


# ---------------------------------------------------------------- editor helpers

def rescan(*folders):
    paths = [folder for folder in folders if folder]
    if not paths:
        return
    try:
        unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(paths, True, False)
    except Exception as error:  # noqa: BLE001
        log("registry rescan failed: %s" % error)


def same_asset(a, b):
    return a is not None and b is not None and a.get_path_name() == b.get_path_name()


def material_state(material, spec, texture, check_flags=True):
    problems = []
    if not isinstance(material, unreal.Material):
        return ["not a UMaterial (%s)" % (material.get_class().get_name() if material else "None")]
    library = unreal.MaterialEditingLibrary
    samples = [e for e in library.get_material_expressions(material)
               if isinstance(e, unreal.MaterialExpressionTextureSample)]
    if not any(same_asset(sample.get_editor_property("texture"), texture) for sample in samples):
        problems.append("no texture sample for %s" % (texture.get_path_name() if texture else None))
    spec_node = library.get_material_property_input_node(material, unreal.MaterialProperty.MP_SPECULAR)
    if spec["specular"] is not None:
        if not isinstance(spec_node, unreal.MaterialExpressionConstant):
            problems.append("Specular input is not a constant")
        elif abs(spec_node.get_editor_property("r") - spec["specular"]) > 1e-6:
            problems.append("Specular constant %.3f != %.1f"
                            % (spec_node.get_editor_property("r"), spec["specular"]))
    if material.get_editor_property("blend_mode") != unreal.BlendMode.BLEND_OPAQUE:
        problems.append("blend mode is not opaque")
    if bool(material.get_editor_property("two_sided")) != bool(spec["two_sided"]):
        problems.append("two_sided %s != %s" % (material.get_editor_property("two_sided"),
                                               spec["two_sided"]))
    if check_flags:
        if spec["skeletal"]:
            if not library.has_material_usage(material, unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH):
                problems.append("missing MATUSAGE_SKELETAL_MESH")
        else:
            if not library.has_material_usage(material, unreal.MaterialUsage.MATUSAGE_STATIC_MESH):
                problems.append("missing MATUSAGE_STATIC_MESH")
            # Interchange imports the static weapon meshes Nanite-enabled; a material without the
            # Nanite usage flag makes PIE log "missing usage flag Nanite! Default Material will be
            # used in game" (measured LXJ-513 first PIE; same lazy-flag pattern as M_LZ_103_Ground).
            if not bool(material.get_editor_property("used_with_nanite")):
                problems.append("missing used_with_nanite")
    return problems


def ensure_usage_flags(material, spec):
    """Set the usage flags the mesh kind needs; returns the flags it had to add (saves when changed)."""
    library = unreal.MaterialEditingLibrary
    changed = []
    if spec["skeletal"]:
        usage = unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH
        if not bool(material.get_editor_property("used_with_skeletal_mesh")):
            material.set_editor_property("used_with_skeletal_mesh", True)
            changed.append("used_with_skeletal_mesh")
    else:
        usage = unreal.MaterialUsage.MATUSAGE_STATIC_MESH
        if not bool(material.get_editor_property("used_with_static_mesh")):
            material.set_editor_property("used_with_static_mesh", True)
            changed.append("used_with_static_mesh")
        if not bool(material.get_editor_property("used_with_nanite")):
            material.set_editor_property("used_with_nanite", True)
            changed.append("used_with_nanite")
    if not library.has_material_usage(material, usage):
        library.set_material_usage(material, usage)
        changed.append(str(usage))
    if changed:
        library.recompile_material(material)
        unreal.EditorAssetLibrary.save_loaded_asset(material)
    return changed


def ensure_material(spec, texture):
    """Create the material once; an existing material is never rebuilt (it may already be rooted).

    A flag-only repair (usage/Nanite bits) on an existing material is allowed and saved in place,
    the same way build_character.ensure_material enables the SkeletalMesh flag.
    """
    path = "%s/%s" % (MATERIAL_DIR, spec["name"])
    existing = (unreal.EditorAssetLibrary.load_asset(path)
                if unreal.EditorAssetLibrary.does_asset_exist(path) else None)
    if existing is not None:
        problems = material_state(existing, spec, texture, check_flags=False)
        log("material %s exists: %s" % (spec["name"], "ok" if not problems else "; ".join(problems)))
        if problems:
            return None
        added = ensure_usage_flags(existing, spec)
        if added:
            log("material %s: enabled %s" % (spec["name"], ", ".join(added)))
        return existing
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        spec["name"], MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if material is None:
        log("could not create %s" % path)
        return None
    library = unreal.MaterialEditingLibrary
    sample = library.create_material_expression(material, unreal.MaterialExpressionTextureSample, -400, 0)
    sample.set_editor_property("texture", texture)
    library.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    roughness = library.create_material_expression(material, unreal.MaterialExpressionConstant, -400, 200)
    roughness.set_editor_property("r", 0.85)
    library.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)
    if spec["specular"] is not None:
        constant = library.create_material_expression(
            material, unreal.MaterialExpressionConstant, -400, 320)
        constant.set_editor_property("r", float(spec["specular"]))
        library.connect_material_property(constant, "", unreal.MaterialProperty.MP_SPECULAR)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    material.set_editor_property("two_sided", bool(spec["two_sided"]))
    ensure_usage_flags(material, spec)
    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("material %s <- %s (two_sided=%s, specular=%s, %s)" % (
        spec["name"], texture.get_name(), spec["two_sided"],
        "default" if spec["specular"] is None else "%.1f" % spec["specular"],
        "skeletal" if spec["skeletal"] else "static"))
    return material


def make_override(asset_name):
    """Official Interchange pipeline override: no materials, flat folder, fixed asset name."""
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    pipeline.set_editor_property("pipeline_display_name", "LXJ513 weapon import")
    pipeline.set_editor_property("use_source_name_for_asset", False)
    pipeline.set_editor_property("asset_name", asset_name)
    pipeline.set_editor_property("scene_name_sub_folder", False)
    pipeline.set_editor_property("asset_type_sub_folders", False)
    material_pipeline = pipeline.get_editor_property("material_pipeline")
    material_pipeline.set_editor_property("import_materials", False)
    common = pipeline.get_editor_property("common_meshes_properties")
    common.set_editor_property("recompute_normals", False)
    override = unreal.InterchangePipelineStackOverride()
    override.add_pipeline(pipeline)
    return override, pipeline


def clear_physics_asset(mesh, stem):
    """Preview weapons do not simulate physics; drop the Interchange-generated PhysicsAsset reference.

    LXJ-512 measured: an Interchange PhysicsAsset makes USkeletalMeshComponent::CalcBounds report
    PhysicsAsset->CalcAABB instead of the mesh bounds, which pushed the PIE framing camera behind a
    wall for the female base. Preview parts keep mesh bounds only.
    """
    physics = mesh.get_editor_property("physics_asset")
    if physics is None:
        return
    mesh.set_editor_property("physics_asset", None)
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    log("%-10s cleared physics asset %s (preview bounds)" % (stem, physics.get_name()))


def import_model(spec):
    stem = spec["stem"]
    source = gltf_path(spec)
    if not os.path.exists(source):
        log("%-10s MISSING %s" % (stem, source))
        return None
    folder = "%s/%s" % (DEST_ROOT, stem)
    override, pipeline = make_override(spec["asset"])
    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = folder
    task.destination_name = spec["asset"]
    task.automated = True
    task.save = True
    task.replace_existing = True
    task.set_editor_property("options", override)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    paths = list(task.imported_object_paths or [])
    mesh = None
    want = unreal.SkeletalMesh if spec["kind"] == "skeletal" else unreal.StaticMesh
    for path in paths:
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(asset, want):
            mesh = asset
    log("%-10s imported %d path(s): %s" % (stem, len(paths), ", ".join(
        str(p).rsplit("/", 1)[-1] for p in paths)))
    if mesh is None:
        log("%-10s imported no %s (%s)" % (stem, spec["kind"], paths))
        return None
    rescan(MATERIAL_DIR, folder)
    return mesh


def assign_static_materials(mesh, spec, materials_by_name):
    slots = list(mesh.get_editor_property("static_materials"))
    wanted = []
    problems = []
    for entry in slots:
        slot_name = str(entry.get_editor_property("material_slot_name"))
        material_spec, _block = material_spec_for_slot(slot_name)
        material = materials_by_name.get(material_spec["name"]) if material_spec else None
        if material is None:
            problems.append("slot %s has no material" % slot_name)
        item = unreal.StaticMaterial()
        item.set_editor_property("material_slot_name", slot_name)
        item.set_editor_property("material_interface", material)
        wanted.append(item)
    if problems:
        for item in problems:
            log("  %-10s %s" % (spec["stem"], item))
        return []
    mesh.set_editor_property("static_materials", wanted)
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    return [str(entry.get_editor_property("material_slot_name")) for entry in slots]


def assign_skeletal_materials(mesh, spec, materials_by_name):
    source = mesh.get_editor_property("materials")
    names = [str(entry.get_editor_property("material_slot_name")) for entry in source]
    rebuilt = []
    problems = []
    for index, entry in enumerate(source):
        slot_name = names[index]
        material_spec, _block = material_spec_for_slot(slot_name)
        material = materials_by_name.get(material_spec["name"]) if material_spec else None
        if material is None:
            problems.append("slot %s has no material" % slot_name)
        item = unreal.SkeletalMaterial()
        item.set_editor_property("material_slot_name", slot_name)
        item.set_editor_property("material_interface", material)
        rebuilt.append(item)
    if problems:
        for item in problems:
            log("  %-10s %s" % (spec["stem"], item))
        return []
    mesh.set_editor_property("materials", rebuilt)
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    return names


def check_model(spec, textures):
    problems = []
    path = asset_path(spec)
    mesh = unreal.EditorAssetLibrary.load_asset(path)
    want = unreal.SkeletalMesh if spec["kind"] == "skeletal" else unreal.StaticMesh
    if mesh is None or not isinstance(mesh, want):
        return ["%s missing or not %s (%s)" % (path, spec["kind"], mesh)]
    if spec["kind"] == "static":
        entries = list(mesh.get_editor_property("static_materials"))
        slots = [(str(e.get_editor_property("material_slot_name")),
                  e.get_editor_property("material_interface")) for e in entries]
        for slot_name, material in slots:
            material_spec, _block = material_spec_for_slot(slot_name)
            if material_spec is None:
                problems.append("slot %s unknown" % slot_name)
                continue
            if material is None or material.get_name() != material_spec["name"]:
                problems.append("slot %s material %s != %s"
                                % (slot_name, material.get_name() if material else None,
                                   material_spec["name"]))
                continue
            for item in material_state(material, material_spec, textures.get(material_spec["texture"])):
                problems.append("slot %s %s" % (slot_name, item))
        bounds = mesh.get_bounds()
        if bounds.box_extent.x <= 0 or bounds.box_extent.y <= 0 or bounds.box_extent.z <= 0:
            problems.append("degenerate bounds %s" % bounds.box_extent)
        log("%-10s static   %-24s slots=%d bounds_extent=(%.2f,%.2f,%.2f)" % (
            spec["stem"], mesh.get_name(), len(slots),
            bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z))
    else:
        entries = list(mesh.get_editor_property("materials"))
        slots = [(str(e.get_editor_property("material_slot_name")),
                  e.get_editor_property("material_interface")) for e in entries]
        for slot_name, material in slots:
            material_spec, _block = material_spec_for_slot(slot_name)
            if material_spec is None:
                problems.append("slot %s unknown" % slot_name)
                continue
            if material is None or material.get_name() != material_spec["name"]:
                problems.append("slot %s material %s != %s"
                                % (slot_name, material.get_name() if material else None,
                                   material_spec["name"]))
                continue
            for item in material_state(material, material_spec, textures.get(material_spec["texture"])):
                problems.append("slot %s %s" % (slot_name, item))
        skeleton = mesh.get_editor_property("skeleton")
        bones = skeleton.get_reference_pose().get_bone_names() if skeleton else []
        # Interchange keeps the hierarchy under the first root bone: the male 13210 declares
        # 'Bip01 Footsteps' as a second root, so its imported skeleton has 95 bones like
        # SK_CreationBase (95); the female w13210 has it under Bip01 and keeps 96 like
        # SK_CreationBaseW. The forearm bones the gauntlets weight to are present in both.
        expected_bones = EXPECTED_BONES.get(spec["stem"], 96)
        if len(bones) != expected_bones:
            problems.append("bones %d != %d" % (len(bones), expected_bones))
        bone_names = {str(name) for name in bones}
        for needed in ("Bip01-R-Forearm", "Bip01-L-Forearm"):
            if needed not in bone_names:
                problems.append("missing bone %s" % needed)
        if mesh.get_editor_property("physics_asset") is not None:
            problems.append("physics_asset still set (%s)" % mesh.get_editor_property("physics_asset").get_name())
        log("%-10s skeletal %-24s slots=%d bones=%d physics=%s" % (
            spec["stem"], mesh.get_name(), len(slots), len(bones),
            mesh.get_editor_property("physics_asset")))
    return problems


def editor_main(argv):
    only = set()
    for index, argument in enumerate(argv):
        if argument == "--only" and index + 1 < len(argv):
            only = {item.strip() for item in argv[index + 1].split(",") if item.strip()}
    check_only = "--check" in argv
    known = {spec["stem"] for spec in export.WEAPONS}
    unknown = sorted(only - known)
    if unknown:
        log("--only names not in the weapon table: %s" % ", ".join(unknown))
        return 2

    textures = {}
    problems = []
    for material_spec in MATERIAL_SPECS:
        if material_spec["texture"] in {s["texture"] for s in MATERIAL_SPECS}:
            texture_path = "%s/%s__dds" % (TEXTURE_ROOT, material_spec["texture"])
            texture = unreal.EditorAssetLibrary.load_asset(texture_path)
            if not isinstance(texture, unreal.Texture2D):
                problems.append("texture %s missing or not Texture2D" % texture_path)
            textures[material_spec["texture"]] = texture
    if problems:
        for item in problems:
            log("  PROBLEM: %s" % item)
        log("CREATION_WEAPONS_BUILD: FAIL (textures)")
        return 1

    if check_only and "--materials-only" in argv:
        material_problems = []
        for material_spec in MATERIAL_SPECS:
            material = unreal.EditorAssetLibrary.load_asset("%s/%s" % (MATERIAL_DIR, material_spec["name"]))
            for item in material_state(material, material_spec, textures[material_spec["texture"]]):
                material_problems.append("%s: %s" % (material_spec["name"], item))
        for item in material_problems:
            log("  MATERIAL_PROBLEM: %s" % item)
        log("CREATION_WEAPONS_MATERIALS: %s (%d/%d)" % (
            "PASS" if not material_problems else "FAIL",
            len(MATERIAL_SPECS) - len({p.split(":")[0] for p in material_problems}), len(MATERIAL_SPECS)))
        return 1 if material_problems else 0

    if "--materials-only" in argv:
        material_problems = []
        for material_spec in MATERIAL_SPECS:
            material = ensure_material(material_spec, textures[material_spec["texture"]])
            if material is None:
                material_problems.append("%s: could not be created/repaired" % material_spec["name"])
                continue
            for item in material_state(material, material_spec, textures[material_spec["texture"]]):
                material_problems.append("%s: %s" % (material_spec["name"], item))
        for item in material_problems:
            log("  MATERIAL_PROBLEM: %s" % item)
        log("CREATION_WEAPONS_MATERIALS: %s (%d/%d)" % (
            "PASS" if not material_problems else "FAIL",
            len(MATERIAL_SPECS) - len({p.split(":")[0] for p in material_problems}), len(MATERIAL_SPECS)))
        return 1 if material_problems else 0

    if check_only:
        checked = 0
        for spec in export.WEAPONS:
            if only and spec["stem"] not in only:
                continue
            checked += 1
            for item in check_model(spec, textures):
                problems.append("%s: %s" % (spec["stem"], item))
        for item in problems:
            log("  CHECK_PROBLEM: %s" % item)
        log("CREATION_WEAPONS_BUILD: %s (%d/%d)" % (
            "PASS" if not problems else "FAIL",
            checked - len({p.split(":")[0] for p in problems}), checked))
        return 1 if problems else 0

    materials_by_name = {}
    for material_spec in MATERIAL_SPECS:
        material = ensure_material(material_spec, textures[material_spec["texture"]])
        if material is None:
            log("material %s could not be created" % material_spec["name"])
            log("CREATION_WEAPONS_BUILD: FAIL (materials)")
            return 1
        materials_by_name[material_spec["name"]] = material
    rescan(MATERIAL_DIR)

    imported = 0
    selected = 0
    for spec in export.WEAPONS:
        if only and spec["stem"] not in only:
            continue
        selected += 1
        mesh = import_model(spec)
        if mesh is None:
            problems.append("%s: import failed" % spec["stem"])
            continue
        if spec["kind"] == "static":
            slots = assign_static_materials(mesh, spec, materials_by_name)
        else:
            slots = assign_skeletal_materials(mesh, spec, materials_by_name)
            clear_physics_asset(mesh, spec["stem"])
        if not slots:
            problems.append("%s: material assignment failed" % spec["stem"])
            continue
        log("%-10s %-8s %-24s %d slot(s): %s" % (
            spec["stem"], spec["kind"], mesh.get_name(), len(slots), ", ".join(slots)))
        imported += 1

    for spec in export.WEAPONS:
        if only and spec["stem"] not in only:
            continue
        for item in check_model(spec, textures):
            problems.append("%s: %s" % (spec["stem"], item))
    for item in problems:
        log("  BUILD_PROBLEM: %s" % item)
    ok = not problems and imported == selected
    log("CREATION_WEAPONS_BUILD: %s (%d/%d)" % (
        "PASS" if ok else "FAIL", imported if ok else selected - len({p.split(":")[0] for p in problems}),
        selected))
    return 0 if ok else 1


def main(argv):
    if "--verify-inputs" in argv:
        return verify_inputs()
    if unreal is None:
        log("this mode needs the editor: run bash Tools/uepy.sh Tools/build_creation_weapons.py")
        return 2
    return editor_main(argv)


try:
    _RESULT = main(sys.argv[1:])
except Exception as _error:  # noqa: BLE001 - keep the editor-side failure visible
    import traceback
    log("FATAL: %r" % _error)
    log(traceback.format_exc())
    _RESULT = 1
