"""Give the player character a surface: import its four textures and assign the eight slots.

The character is five .mod files on one skeleton (body, hair, face, hand, shoe), merged into one glTF
by Tools/export_mod_anim_gltf.py. That list is not a guess: the client's own character definition
`resources/chx/man.chx` declares exactly these five parts for the male player -
M_HAIR01.MOD / M_face01.MOD / M_Body01.MOD / M_hand01.MOD / M_shoes01.MOD.

Two more parts are the player's default equipment, and they are not in man.chx because they are
worn, not built in. For the CN2025 decoded item table, col32 is the effective model-list index
into Resource/Client/ModList_M.bin (verified by Tools/character_source_schema.py). The older
research note's col3 numbering predates that full-table audit and is not used as a fallback.

    24250 衡山云雾衣 (default garment) -> ModList_M[152] = 23250.mod -> texture sm_dress01
    28250 土布鞋   (default shoes)     -> ModList_M[210] = 27250.mod -> texture m_kinrin_s

Those two files were never extracted before; Tools/extract_pak_entry.py pulls them out of
Character.pak by name. Note m_shoes01 is the bare foot (texture m_foots), which is why the equipped
shoes are a separate part rather than a texture swap.

Each part names its own texture in its material blocks, so the slot mapping is read from the data
rather than guessed:

    slot name "m_body01_mat5"  ->  part m_body01, material block 5  ->  m_nude.tga
    slot name "m_hair01_mat0"  ->  part m_hair01, material block 0  ->  m_hair01.tif
    slot name "m_face01_mat0"  ->  part m_face01, material block 0  ->  m_face01.tif
    slot name "m_hand01_mat1"  ->  part m_hand01, material block 1  ->  m_hands.tga
    slot name "m_shoes01_mat1" ->  part m_shoes01, material block 1 ->  m_foots.tga
    slot name "23250_mat5"     ->  part 23250, material block 5     ->  sm_dress01.tga (garment)
    slot name "27250_mat0"     ->  part 27250, material block 0     ->  m_kinrin_s.tif (shoes)

The block index in the slot name is 1-based for most files and 0-based for the hair and face files,
which is why the lookup falls back instead of assuming one convention: a part with a single material
block uses it for every slot, and otherwise the index is tried as 1-based then as 0-based.

Export (run from a normal shell, before this):
    python Tools/export_mod_anim_gltf.py <study>/resources/mod/m_body01.mod \\
        <study>/resources/anm/stand_default.anm \\
        Assets/Moxiang/ue_import/batch/m_character_stand.gltf \\
        <study>/resources/mod/m_hair01.mod <study>/resources/mod/m_face01.mod \\
        <study>/resources/mod/m_hand01.mod <study>/resources/mod/m_shoes01.mod \\
        <study>/resources/mod/23250.mod <study>/resources/mod/27250.mod

The face has no physique block - the client hangs it rigidly on the head bone instead of skinning it -
so the exporter weights those parts 1.0 to Bip01 Head; left unweighted they collapse to the origin.

Then, in the editor:
    powershell -ExecutionPolicy Bypass -File Tools\\run_python.ps1 -Path Tools\\build_character.py

Idempotent: textures re-import when their source changes, materials rebuild in place, slots are
reassigned every run.
"""

import hashlib
import json
import os
import struct
import sys

import unreal

_TOOLS_DIR = os.path.dirname(os.path.abspath(globals().get("__file__") or
                                            "C:/Users/tk/Desktop/lingxujie/Tools/build_character.py"))
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)

import dds_to_png  # noqa: E402
import lxj_sources  # noqa: E402 - research checkout deleted; store/extraction resolver
import tif_to_png  # noqa: E402 - LXJ-518: the .tif variant of a client texture

STUDY = "C:/Users/tk/Desktop/moxiang-study"
MOD_DIR = os.path.join(STUDY, "resources", "mod")
TEXTURE_DIRS = [os.path.join(STUDY, "resources", n) for n in ("dds", "tga", "tif")]
CONVERTED_DIR = "C:/Users/tk/Desktop/lingxujie/Saved/converted_textures"

ROOT = "/Game/Moxiang/Skeletal/Characters/m_character_stand"
# The four-clip import lands nested (the importer appends the glTF's own folder structure), and its mesh,
# skeleton and clips all reference each other consistently. Renaming that family onto the older flat names is
# blocked by two engine rules - AnimSequence.skeleton and SkeletalMesh.skeleton are read-only, and a rename
# cannot target a package that is resident in memory - so the project points at the family as imported
# (2026-11-29). A later tidy-up pass can rename it after a restart, when the old packages are not loaded.
# Five parts only, exactly what man.chx declares (MOD_FILE_NUM = 5): M_Body01, M_hair01,
# M_face01, M_hand01, M_shoes01. The garment mods 23250/27250 an earlier version added are not part
# of the player character and made the outfit wrong (2026-11-29).
MESH = "/Game/Moxiang/Skeletal/Characters/m_character_stand/SkeletalMeshes/SK_ManImport/m_character_stand/SkeletalMeshes/SK_Man"
TEXTURE_DIR = ROOT + "/Textures"
MATERIAL_DIR = ROOT + "/Materials"
GLTF = "C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/batch/m_character_stand.gltf"

MATERIAL_BLOCK_MARKER = 0x00F00000
MATERIAL_BLOCK_AT = 28
TEXTURE_NAME_AT = 0x9C
NAME_BYTES = 32

# Hair cards read better with both faces drawn; nothing else on a body needs it. The creation
# library's female hair stems use the same w_hair prefix (LXJ-490).
TWO_SIDED_PARTS = ("m_hair", "w_hair")

# The source rig lies on its own Y axis with its face towards -X, so the imported mesh needs a roll
# of 90 to stand up and a yaw of 180 to put the face on the owner's forward axis (+X). Measured, not
# guessed: two instances with yaw 0 and yaw 180 photographed from the same camera - 180 shows the
# chest, 0 shows the back (Saved/Screenshots/p2_turn180_close.png vs p2_turn0_close.png).
# On an actor whose root is the mesh this is the actor rotation; on a Character it belongs on the
# mesh component's relative rotation.
STAND_UP = unreal.Rotator(pitch=0.0, yaw=180.0, roll=90.0)

LOOK_LABEL = "MX_CHAR_LOOK"
# The plaza preview is off: the owner asked that the character stay out of the scene while the
# creation screen is being built, and two characters in PIE (preview + pawn) is exactly the
# confusion it caused (2026-11-29). Turn it on with PLACE_PREVIEW = True for a one-off look.
PLACE_PREVIEW = False

LOOK_LOCATION = (9410.0, -6200.0)
# Ground height under the plaza, measured by tracing the terrain rather than remembered. The previous value
# was a hard-coded 3675 from an earlier layout, while the built ground is about 3746, which is why the
# character's feet sat ~71 cm under the soil (owner, 2026-11-29).
GROUND_Z_FALLBACK = 3746.0


def ground_z(x, y, fallback=GROUND_Z_FALLBACK):
    """Terrain height at (x, y): props ignored, so a rock or a tree cannot answer for the ground."""
    try:
        world = unreal.EditorLevelLibrary.get_editor_world()
        subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        ignores = [actor for actor in subsystem.get_all_level_actors()
                   if actor.get_actor_label().startswith(("MX_OBJ_", "MX_FLAME", "MX_EMBER", "MX_SMOKE"))]
        hit = unreal.SystemLibrary.line_trace_single(
            world, unreal.Vector(x, y, 20000.0), unreal.Vector(x, y, -20000.0),
            unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ignores, unreal.DrawDebugTrace.NONE, True)
        ok, _hit = hit.to_tuple()[0], hit.to_tuple()[4]
        if ok:
            return _hit.z
    except Exception as error:  # noqa: BLE001
        log("ground trace failed at (%.0f, %.0f): %r" % (x, y, error))
    return fallback
ANIM = "/Game/Moxiang/Skeletal/Characters/m_character_stand/SkeletalMeshes/SK_ManImport/m_character_stand/SkeletalMeshes/SK_Manstand_default"
TEST_PREFIXES = ("MX_CHAR_LOOK", "MX_CHARACTER", "MX_CHAR_TURN", "MX_CHAR_FACE")


def log(text):
    unreal.log("[LingXuJie] CHAR: %s" % text)


# ------------------------------------------------------------------ source data ----

def slot_names():
    """The slot names, read from the glTF rather than from the imported asset.

    The importer names each slot after the glTF material, but that is a side effect, not a
    guarantee: rebuilding the array with a struct that lacks a name wipes it, and then the slot
    can no longer be traced to a texture. Reading the names from the glTF makes the run
    self-repairing - a lost name is restored instead of being skipped.
    """
    import json
    with open(GLTF, encoding="utf-8") as handle:
        document = json.load(handle)
    return [material["name"] for material in document.get("materials", [])]


def material_blocks(stem):
    """Texture names of one .mod, in material-block order."""
    path = lxj_sources.sources.mod(stem)
    if not path:
        log("source model missing: %s.mod (%s)" % (stem, lxj_sources.sources.describe()))
        return []
    data = open(path, "rb").read()
    names = []
    offset = MATERIAL_BLOCK_AT
    while offset + 12 <= len(data):
        marker = struct.unpack_from("<I", data, offset)[0]
        size = struct.unpack_from("<I", data, offset + 4)[0]
        if size <= 0 or offset + 8 + size > len(data) + 4:
            break
        payload = offset + 8
        if marker == MATERIAL_BLOCK_MARKER and payload + TEXTURE_NAME_AT + NAME_BYTES <= len(data):
            raw = data[payload + TEXTURE_NAME_AT:payload + TEXTURE_NAME_AT + NAME_BYTES]
            names.append(raw.split(b"\x00")[0].decode("ascii", "ignore").strip())
        offset = payload + size
    return names


def texture_for_part(blocks, slot):
    """The texture a material slot names, tolerating 0-based and 1-based block indices."""
    if not blocks:
        return ""
    if len(blocks) == 1:
        return blocks[0]
    if 0 < slot <= len(blocks):
        return blocks[slot - 1]
    if 0 <= slot < len(blocks):
        return blocks[slot]
    return ""


def parse_slot(slot_name):
    """'m_body01_mat5' -> ('m_body01', 5). The engine hands back a Name, not a str."""
    slot_name = str(slot_name)
    if "_mat" not in slot_name:
        return None, None
    part, _, index = slot_name.rpartition("_mat")
    try:
        return part, int(index)
    except ValueError:
        return part, None


# ---------------------------------------------------------------------- assets ----

def texture_variant(stem, ext):
    """LXJ-518: the converted PNG of the texture variant a mod material block names, or None.

    A mod material block names its texture file with an extension, and the .tif and .dds files of
    the same stem are different pictures (m_hair01.tif is a flat sheet, m_hair01.dds the detailed
    dark hair; m_face01.dds an eyeless atlas, m_face01.tif the face with eyes):
      .tif        -> the .tif picture; it is stored bottom-up relative to the mod UVs, so rows flip
      .tga / .dds -> the .dds picture (tga-sourced textures ship as dds), rows as stored
    The result is cached as <stem>__<variant>[_flip].png.  Returns None when ext is missing, is
    another kind, or the named variant file is not on disk (callers fall back to texture_source).
    """
    if not ext:
        return None
    kind = ext.lower().lstrip(".")
    variant = "tif" if kind == "tif" else ("dds" if kind in ("tga", "dds") else None)
    if variant is None:
        return None
    source = lxj_sources.find(variant, stem + "." + variant)
    if not source:
        return None
    tag = variant + "_flip" if variant == "tif" else variant
    cached = os.path.join(CONVERTED_DIR, "%s__%s.png" % (stem, tag))
    if (not os.path.exists(cached)) or os.path.getmtime(cached) < os.path.getmtime(source):
        os.makedirs(CONVERTED_DIR, exist_ok=True)
        if variant == "tif":
            tif_to_png.convert(source, cached, flip=True)
        else:
            dds_to_png.convert(source, cached)
        log("converted %s (%s%s) -> %s" % (os.path.basename(source), variant,
                                            ", flipped" if variant == "tif" else "", cached))
    return cached


def texture_source(stem, ext=None):
    """Path to a PNG Unreal will accept, converting a client texture first if needed.

    With ext the mod material's variant rule (LXJ-518, texture_variant) comes first; without an
    extension - or when the named variant file is not on disk - this is the legacy path unchanged.
    """
    variant = texture_variant(stem, ext)
    if variant:
        return variant
    cached = os.path.join(CONVERTED_DIR, stem + ".png")
    if os.path.exists(cached):
        return cached
    path = lxj_sources.sources.texture(stem)
    if not path:
        return None
    if not path.lower().endswith(".dds"):
        return path
    os.makedirs(CONVERTED_DIR, exist_ok=True)
    dds_to_png.convert(path, cached)
    log("converted %s -> %s" % (os.path.basename(path), cached))
    return cached


TEXTURE_STAMP = os.path.join(CONVERTED_DIR, "imported_textures.json")


def texture_stamp():
    """stem -> sha1 of the PNG the T_<stem> asset was last imported from (LXJ-518)."""
    if not os.path.exists(TEXTURE_STAMP):
        return {}
    try:
        with open(TEXTURE_STAMP, encoding="utf-8") as handle:
            return json.load(handle)
    except Exception:  # noqa: BLE001 - a broken stamp only means "import again"
        return {}


def save_texture_stamp(stamp):
    os.makedirs(CONVERTED_DIR, exist_ok=True)
    with open(TEXTURE_STAMP, "w", encoding="utf-8") as handle:
        json.dump(stamp, handle, indent=1, sort_keys=True)


def source_signature(source):
    digest = hashlib.sha1()
    with open(source, "rb") as handle:
        digest.update(handle.read())
    return digest.hexdigest()


def ensure_texture(stem, ext=None):
    if not stem:
        return None
    path = TEXTURE_DIR + "/T_" + stem
    bound = texture_variant(stem, ext) is not None
    source = texture_source(stem, ext)
    if source is None:
        log("texture source missing: %s" % stem)
        return None
    stamp = texture_stamp()
    signature = source_signature(source)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        # Rule-bound textures re-import only when the PNG behind them changed since the last import;
        # legacy-path textures keep the old behaviour (the asset is left alone).
        if not bound or stamp.get(stem) == signature:
            return unreal.EditorAssetLibrary.load_asset(path)
        log("reimport %s: %s changed (%s)" % (path, os.path.basename(source), signature[:10]))

    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = TEXTURE_DIR
    task.destination_name = "T_" + stem
    task.automated = True
    task.save = True
    task.replace_existing = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = unreal.EditorAssetLibrary.load_asset(path)
    if texture is None:
        log("texture import failed: %s" % stem)
        return None
    if bound:
        stamp = texture_stamp()
        stamp[stem] = signature
        save_texture_stamp(stamp)
    log("imported %s from %s" % (path, os.path.basename(source)))
    return texture


def material_is_current(material, texture, two_sided):
    """True when this material already samples `texture` and has the wanted two-sided flag.

    Rebuilding a material is destructive (delete every expression), and once the level holds a
    skeletal mesh that uses it, MaterialEditingLibrary asserts inside the engine:
    "Assertion failed: !IsRooted()" - measured 2026-11-29, the editor died mid-run. So a material
    that is already correct is left completely alone, and only a missing or wrong one is built.
    """
    if material is None:
        return False
    if bool(material.get_editor_property("two_sided")) != bool(two_sided):
        return False
    try:
        expressions = unreal.MaterialEditingLibrary.get_material_expressions(material)
    except Exception:  # noqa: BLE001 - fall back to a rebuild
        return False
    for expression in expressions:
        if not isinstance(expression, unreal.MaterialExpressionTextureSample):
            continue
        sample = expression.get_editor_property("texture")
        if sample is not None and sample.get_path_name() == texture.get_path_name():
            return True
    return False


# Measured 2026-11-30: sm_dress01's alpha is a silhouette that cuts holes in the robe where the UV islands
# leave it; the garment mesh is already the robe shape, so it must be opaque. Masking it was what made the
# blue robe look like patches.
MASKED_TEXTURES = ()

# LXJ-780: the old overrides {"23250": "sm_dress02", "27250": "m_foots"} came from a gameplay screenshot
# of another character (2026-11-30). The 2026 baseline creation screen (reference 07/08) wears the red-gold
# KINRIN set, which is what the source material blocks already name: 23250_lod2.mod -> M_kinrin.tif and
# 27250.mod -> M_kinrin_s.tif (female w23250_lod2 -> w_kirin.tif, w27250 -> w_kirin_s.tif). No overrides.
TEXTURE_OVERRIDES = {}

PUSH_CM = 0.4
# Worn layers sit on top of the body/limb parts, so they get the outward vertex-normal push.
WEARABLE_PARTS = ("23250_lod2", "w23250_lod2", "27250", "w27250",
                  "23250", "w23250", "23000", "27000", "w23000", "w27000")

def ensure_material(stem, texture, two_sided, push_cm=0.0, masked=False):
    """Build the material once; leave it alone when it is already correct.

    push_cm pushes the surface outwards along the vertex normal. Worn layers (dress, boots) are modelled on top
    of the body, so without it the two meshes fight for the same pixels and the character looks blotchy.
    """
    if texture is None:
        return None
    # The name records the push, so a material built without it is not reused for a worn part.
    name = "M_Char_" + stem + ("_push" if push_cm else "") + ("_m" if masked else "")
    path = MATERIAL_DIR + "/" + name
    # Check existence before loading: a first-time creation otherwise logs "LoadAsset failed ...
    # could not be found in the Asset Registry" for every new material, which polluted the first
    # female commandlet import log and made the engine exit 1 even though the import succeeded.
    material = (unreal.EditorAssetLibrary.load_asset(path)
                if unreal.EditorAssetLibrary.does_asset_exist(path) else None)
    if material is not None and material_is_current(material, texture, two_sided):
        # The editor GUI adds the SkeletalMesh usage flag when a material is rendered on a skeletal mesh;
        # a pythonscript commandlet does not (2026-12-16: LXJ-490 female materials came out without it,
        # PIE logged "missing usage flag SkeletalMesh! Default Material will be used in game" and the
        # whole female preview rendered grey). Set it explicitly, both for new and pre-existing materials.
        if not bool(material.get_editor_property("used_with_skeletal_mesh")):
            material.set_editor_property("used_with_skeletal_mesh", True)
            unreal.MaterialEditingLibrary.recompile_material(material)
            unreal.EditorAssetLibrary.save_loaded_asset(material)
            log("material %s: enabled SkeletalMesh usage" % name)
        return material
    if material is None:
        material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name, MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
        if material is None:
            log("could not create %s" % path)
            return None

    library = unreal.MaterialEditingLibrary
    library.delete_all_material_expressions(material)

    sample = library.create_material_expression(
        material, unreal.MaterialExpressionTextureSample, -400, 0)
    sample.set_editor_property("texture", texture)
    library.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    roughness = library.create_material_expression(
        material, unreal.MaterialExpressionConstant, -400, 200)
    roughness.set_editor_property("r", 0.85)
    library.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)

    if push_cm:
        normal = library.create_material_expression(
            material, unreal.MaterialExpressionVertexNormalWS, -600, 420)
        amount = library.create_material_expression(
            material, unreal.MaterialExpressionConstant, -600, 540)
        amount.set_editor_property("r", float(push_cm))
        offset = library.create_material_expression(
            material, unreal.MaterialExpressionMultiply, -400, 480)
        library.connect_material_expressions(normal, "", offset, "A")
        library.connect_material_expressions(amount, "", offset, "B")
        library.connect_material_property(
            offset, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)

    if masked:
        material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        material.set_editor_property("opacity_mask_clip_value", 0.33)
        library.connect_material_property(sample, "A", unreal.MaterialProperty.MP_OPACITY_MASK)

    material.set_editor_property("two_sided", bool(two_sided))
    material.set_editor_property("used_with_skeletal_mesh", True)
    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("material %s <- %s (two_sided=%s, push=%.1f cm, masked=%s)"
        % (name, texture.get_name(), bool(two_sided), push_cm, masked))
    return material


def rebuild_slots(mesh, materials, names):
    """Write the whole material array at once, with fresh structs.

    Editing the struct returned by get_editor_property and setting the array back is a silent
    no-op - measured: slot 0 still returns the importer's instance afterwards. Building new
    SkeletalMaterial structs and assigning the array does work, which is why this is done in one
    pass instead of per slot. The names come from the caller because a struct built here starts
    with an empty name.
    """
    source = mesh.get_editor_property("materials")
    rebuilt = []
    for index, entry in enumerate(source):
        item = unreal.SkeletalMaterial()
        item.set_editor_property(
            "material_slot_name",
            names[index] if index < len(names) else entry.get_editor_property("material_slot_name"))
        item.set_editor_property("material_interface", materials.get(index))
        rebuilt.append(item)
    mesh.set_editor_property("materials", rebuilt)
    return rebuilt


def drop_importer_instances(keep_prefix="M_Char_"):
    """The importer writes one MaterialInstanceConstant per primitive; ours replace them."""
    removed = 0
    for path in unreal.EditorAssetLibrary.list_assets(
            MATERIAL_DIR, recursive=True, include_folder=False):
        name = path.rsplit("/", 1)[-1].split(".")[0]
        if name.startswith(keep_prefix):
            continue
        unreal.EditorAssetLibrary.delete_asset(path)
        removed += 1
    if removed:
        log("removed %d importer material instance(s)" % removed)
    return removed


def place_look(mesh):
    if not PLACE_PREVIEW:
        return None

    """One instance in the plaza at the measured orientation, playing the stand clip.

    Ground contact comes from the actor bounds, not a hand-tuned Z: the mesh's pivot is somewhere
    near the middle of the body, so the height of the lowest bound changes with the pose.
    """
    anim = unreal.EditorAssetLibrary.load_asset(ANIM)
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in list(subsystem.get_all_level_actors()):
        if any(actor.get_actor_label().startswith(prefix) for prefix in TEST_PREFIXES):
            subsystem.destroy_actor(actor)

    actor = subsystem.spawn_actor_from_class(
        unreal.SkeletalMeshActor,
        unreal.Vector(LOOK_LOCATION[0], LOOK_LOCATION[1],
                      ground_z(LOOK_LOCATION[0], LOOK_LOCATION[1])),
        STAND_UP)
    if actor is None:
        log("could not spawn the look actor")
        return None
    actor.set_actor_label(LOOK_LABEL)
    component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    if component is None:
        log("the spawned actor has no SkeletalMeshComponent")
        return None
    component.set_skeletal_mesh_asset(mesh)
    component.set_editor_property("override_materials", [])

    if anim is not None:
        component.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        instance = component.get_anim_instance()
        if instance is not None:
            instance.set_animation_asset(anim)
            try:
                instance.set_looping(True)
                instance.set_playing(True)
            except Exception as error:  # noqa: BLE001
                log("animation start failed: %r" % error)
        log("playing %s (%.2f s)"
            % (anim.get_name(), anim.get_editor_property("sequence_length")))

    origin, extent = actor.get_actor_bounds(False)
    surface = ground_z(LOOK_LOCATION[0], LOOK_LOCATION[1])
    lift = surface - (origin.z - extent.z)
    log("ground under %s: %.1f (mesh bottom before lift %.1f)" % (LOOK_LABEL, surface, origin.z - extent.z))
    location = actor.get_actor_location()
    actor.set_actor_location(
        unreal.Vector(location.x, location.y, location.z + lift), False, False)
    origin, extent = actor.get_actor_bounds(False)
    log("%s at (%.0f, %.0f, %.0f) yaw=%.0f roll=%.0f height=%.0f bottom=%.0f"
        % (LOOK_LABEL, origin.x, origin.y, origin.z, STAND_UP.yaw, STAND_UP.roll,
           extent.z * 2.0, origin.z - extent.z))
    return actor


# ------------------------------------------------------------------------ main ----

def prune_preview_actors():
    """Remove the plaza preview actors so the level holds no character at all."""
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    removed = 0
    for actor in list(sub.get_all_level_actors()):
        if actor.get_actor_label().startswith(TEST_PREFIXES):
            if sub.destroy_actor(actor):
                removed += 1
                log("removed preview actor %s" % actor.get_actor_label())
    return removed


def main():
    # direct load_object: the asset registry can be stale right after this mesh's materials were saved, and
    # EditorAssetLibrary.load_asset then returns None for an asset that exists (seen 2026-11-30).
    mesh = unreal.load_object(None, MESH + ".SK_Man")
    if mesh is None:
        log("mesh missing: %s" % MESH)
        return

    slots = mesh.get_editor_property("materials")
    log("mesh has %d slot(s)" % len(slots))
    if not slots:
        return

    names = slot_names()
    if len(names) != len(slots):
        log("glTF says %d material(s) but the mesh has %d slot(s)" % (len(names), len(slots)))
    log("slot names from the glTF: %s" % names)

    cache = {}
    chosen = {}
    assigned = 0
    for index, entry in enumerate(slots):
        slot_name = names[index] if index < len(names) else str(
            entry.get_editor_property("material_slot_name"))
        part, slot = parse_slot(slot_name)
        if part is None:
            log("  [%d] %-20s unparseable slot name, left alone" % (index, slot_name))
            continue
        if part not in cache:
            cache[part] = material_blocks(part)
            log("  %s material blocks: %s" % (part, cache[part]))
        raw_texture = texture_for_part(cache[part], slot)
        texture_name = os.path.splitext(raw_texture)[0]
        texture_ext = os.path.splitext(raw_texture)[1]
        if part in TEXTURE_OVERRIDES:
            texture_name = TEXTURE_OVERRIDES[part]
            texture_ext = None
        if not texture_name:
            log("  [%d] %-20s no texture named by the source block" % (index, slot_name))
            continue
        texture = ensure_texture(texture_name, texture_ext)
        two_sided = any(part.startswith(prefix) for prefix in TWO_SIDED_PARTS)
        # Worn layers are decided by the part they belong to, not by the texture name.
        push = PUSH_CM if part in WEARABLE_PARTS else 0.0
        masked = texture_name.lower() in MASKED_TEXTURES
        two_sided = two_sided or masked  # alpha-cut cloth is never single-sided
        material = ensure_material(texture_name, texture, two_sided, push, masked)
        if material is None:
            continue
        chosen[index] = material
        assigned += 1
        log("  [%d] %-20s -> %-18s %s" % (index, slot_name, texture_name, material.get_name()))

    rebuild_slots(mesh, chosen, names)
    drop_importer_instances()

    empty = [i for i, entry in enumerate(mesh.get_editor_property("materials"))
             if entry.get_editor_property("material_interface") is None]
    log("assigned %d of %d slot(s); %d still empty" % (assigned, len(slots), len(empty)))
    if empty:
        log("slots left empty: %s" % empty)

    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    place_look(mesh)
    level = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    level.save_current_level()
    prune_preview_actors()
    log("done")


# Run on load, unless another script is loading this file only for its helpers: the editor executes
# scripts with __name__ = "__mcp__", so a __main__ guard would stop this tool from ever running. The
# importers (Tools/build_creation_parts.py) exec this file with LXJ_IMPORT_ONLY set instead.
if not globals().get("LXJ_IMPORT_ONLY"):
    try:
        main()
    except Exception as error:  # noqa: BLE001
        import traceback
        log("FATAL: %r" % error)
        log(traceback.format_exc())
