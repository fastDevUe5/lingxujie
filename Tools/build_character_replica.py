"""Build the character replica from the client's own .mod parts, in a clean scene.

This replaces the 45 experiment folders that had piled up under Characters/ (backup:
Saved/backup_characters_20261201). One mesh, built from the five parts the client's man.chx
declares, imported into its own namespace, with materials traced back to the .mod texture names.

    py Tools/export_mod_anim_gltf.py <study>/resources/mod/m_body01.mod \
        <study>/resources/anm/stand_default.anm Assets/Moxiang/ue_import/character/character_replica.gltf \
        <study>/resources/mod/m_hair01.mod <study>/resources/mod/m_face01.mod \
        <study>/resources/mod/m_hand01.mod <study>/resources/mod/m_shoes01.mod --u-islands

    bash Tools/uepy.sh Tools/build_character_replica.py

Scene: /Game/Maps/L_Character - a studio level (floor + the project's proven daylight recipe),
so the character is evaluated under the same light it will be seen in game.

Verification (append after a run):
    bash Tools/uepy.sh Tools/character_check.py   # TOTAL: OK
    bash Tools/log_scan.sh                        # RESULT: 0
"""

import json
import math
import os
import struct
import sys

import unreal

sys.path.insert(0, os.path.dirname(os.path.abspath(globals().get("__file__") or
                                                "C:/Users/tk/Desktop/lingxujie/Tools/build_character_replica.py")))
import lxj_sources  # noqa: E402 - resolver shared with the other character tools

# The research checkout is gone (NEXT-SESSION 439); lxj_sources finds the same files in the
# current package's extraction or the project store. STUDY stays as the log label.
STUDY = "C:/Users/tk/Desktop/moxiang-study"
MOD_DIR = os.path.join(STUDY, "resources", "mod")
TEXTURE_DIRS = [os.path.join(STUDY, "resources", n) for n in ("dds", "tga", "tif")]
CONVERTED_DIR = "C:/Users/tk/Desktop/lingxujie/Saved/converted_textures"

ROOT = "/Game/Characters/Replica"
MESH_DIR = ROOT + "/SkeletalMeshes"
TEXTURE_DIR = ROOT + "/Textures"
MATERIAL_DIR = ROOT + "/Materials"
# Keep the 112-joint family whose root and animation matrices were verified in NEXT-SESSION 428-432.
# Hair03 and the complete face/head use the same reflected helper chain for the original-client
# screen-left fringe while preserving their relative placement; the body keeps the original chain.
MESH_NAME = "SK_Character_Replica112"
MESH_PATH = MESH_DIR + "/" + MESH_NAME + "." + MESH_NAME

GLTF = "C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/character/character_replica.gltf"
LEVEL = "/Game/Maps/L_Character"

TWO_SIDED_PARTS = ("m_hair", "m_face")

MATERIAL_BLOCK_MARKER = 0x00F00000
MATERIAL_BLOCK_AT = 28
TEXTURE_NAME_AT = 0x9C
NAME_BYTES = 32

CHAR_LABEL = "MX_CHAR_REPLICA"
CHAR_TAG = "CharacterReplica"
# Also tagged as the creation screen's preview target: LXJCharMakeGameMode/Pawn look this tag up and reuse
# the pre-placed actor instead of spawning a second character (fixed camera, 2026-12-01).
PREVIEW_TAG = "CreationPreview"
# Leader-pose followers on the replica's own 79-bone rig (re-exported with --rig m_body04.mod). They are
# attached in ALXJCreationPreviewActor::OnConstruction, which needs them on the actor before it is spawned.
FOLLOWER_PATHS = [
    "/Game/Characters/Replica/Parts/hair01_rig/SkeletalMeshes/SK_ReplicaHair01.SK_ReplicaHair01",
    "/Game/Characters/Replica/Parts/face01_rig/SkeletalMeshes/SK_ReplicaFace01.SK_ReplicaFace01",
]
# The .mod rig lies along its own Y axis, face towards -X: roll 90 stands it up, yaw 180 turns the
# face onto +X (measured on the player mesh, NEXT-SESSION 277).
CHAR_ROTATION = unreal.Rotator(pitch=0.0, yaw=0.0, roll=90.0)
# 0 = keep the authored size. The exporter writes metres (mod cm / 100) and UE imports a metre as 100 cm,
# so scale 1.0 reproduces the client's own scale; the earlier 161 cm was a project assumption, not data.
TARGET_HEIGHT_CM = 0.0
FLOOR_Z = 0.0


def log(text):
    unreal.log("[LingXuJie] REPLICA: %s" % text)
    print(text)


def safe_set(obj, name, value):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception as error:  # noqa: BLE001
        log("could not set %s: %r" % (name, error))
        return False


# ------------------------------------------------------------------ source data ----

def material_blocks(stem):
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
    slot_name = str(slot_name)
    if "_mat" not in slot_name:
        return None, None
    part, _, index = slot_name.rpartition("_mat")
    try:
        return part, int(index)
    except ValueError:
        return part, None


def gltf_material_names():
    with open(GLTF, encoding="utf-8") as handle:
        document = json.load(handle)
    return [material["name"] for material in document.get("materials", [])]


# ---------------------------------------------------------------------- assets ----

def texture_source(stem):
    # hair01's material names a .tga, but the client tries the same-name DDS first. That DDS is the
    # short-hair atlas; the same-name TIF is different long-hair art and must not populate this cache.
    # Decode the DDS rows directly: the client loads DDS without a TGA/TIF transform and the exporter
    # keeps the client's top-left UV origin. Always regenerate this small cache so stale art cannot win.
    if stem == "m_hair01":
        source = lxj_sources.sources.find("dds", stem + ".dds")
        if not source:
            log("texture source missing: %s.dds" % stem)
            return None
        cached = os.path.join(CONVERTED_DIR, stem + "_dds.png")
        os.makedirs(CONVERTED_DIR, exist_ok=True)
        import dds_to_png
        dds_to_png.convert(source, cached)
        log("decoded authored DDS without row flip %s -> %s" %
            (os.path.basename(source), os.path.basename(cached)))
        return cached
    # face01, hair02 and hair03 have authored TIF alpha. Their old cached PNGs are fully opaque, which
    # discards the client's TEX_FLAG_ALPHA_OPASITY path. Preserve TIF RGBA losslessly and use the
    # established TIF row flip before the official UE texture import; do not change the verified UVs.
    # hair02 joined this path on 2026-12-08: NEXT-SESSION 439 measured its TIF alpha 8..255 with 3801
    # non-255 texels while the same-name DDS is fully opaque - an opaque hair card would be a solid sheet.
    if stem in ("m_face01", "m_hair02", "m_hair03"):
        source = lxj_sources.sources.find("tif", stem + ".tif")
        if not source:
            log("texture source missing: %s.tif" % stem)
            return None
        cached = os.path.join(CONVERTED_DIR, stem + "_rgba.png")
        if stem in ("m_hair02", "m_hair03") or not os.path.exists(cached):
            os.makedirs(CONVERTED_DIR, exist_ok=True)
            import tif_to_png
            tif_to_png.convert(source, cached, flip=True)
            log("converted RGBA %s -> %s" % (os.path.basename(source), cached))
        return cached
    cached = os.path.join(CONVERTED_DIR, stem + ".png")
    if os.path.exists(cached):
        return cached
    path = lxj_sources.sources.texture(stem)
    if path:
        if not path.lower().endswith(".dds"):
            return path
        os.makedirs(CONVERTED_DIR, exist_ok=True)
        import dds_to_png
        dds_to_png.convert(path, cached)
        log("converted %s -> %s" % (os.path.basename(path), cached))
        return cached
    return None


def ensure_texture(stem):
    if not stem:
        return None
    asset_name = "T_" + stem + ("_rgba" if stem in ("m_face01", "m_hair02") else "")
    path = TEXTURE_DIR + "/" + asset_name
    source = texture_source(stem)
    if source is None:
        log("texture source missing: %s" % stem)
        return None
    # Reimport corrected hair sources even when the asset exists: hair01 had the wrong long-hair cache,
    # hair03's old texture was fully opaque, and hair02's old asset was the opaque DDS. Stable asset names
    # keep every existing material reference.
    if stem not in ("m_hair01", "m_hair02", "m_hair03") and unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.EditorAssetLibrary.load_asset(path)
    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = TEXTURE_DIR
    task.destination_name = asset_name
    task.automated = True
    task.save = True
    task.replace_existing = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = unreal.EditorAssetLibrary.load_asset(path)
    log("texture %s <- %s" % (path, os.path.basename(source)))
    return texture


def ensure_material(stem, texture, two_sided, push_cm=0.0):
    if texture is None:
        return None
    # face01's source eye cards are intentionally narrow and sit in deep shadow under the hair. Use a
    # separate, deterministic material with a small same-texture emissive fill so the pupil remains readable
    # under the studio light; the rest of the face keeps the normal lit Base Color path.
    eye_fill = stem == "m_face01"
    name = ("M_Replica_" + stem + ("_m" if two_sided else "") + ("_push" if push_cm else "")
            + ("_open_alpha" if eye_fill else ""))
    path = MATERIAL_DIR + "/" + name
    material = unreal.EditorAssetLibrary.load_asset(path)
    if material is None:
        material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name, MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
        if material is None:
            log("could not create %s" % path)
            return None
        library = unreal.MaterialEditingLibrary
        sample = library.create_material_expression(
            material, unreal.MaterialExpressionTextureSample, -400, 0)
        sample.set_editor_property("texture", texture)
        library.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
        roughness = library.create_material_expression(
            material, unreal.MaterialExpressionConstant, -400, 200)
        roughness.set_editor_property("r", 0.85)
        library.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)
        if eye_fill:
            # The original face material resolves to opaque depth rendering (dwAlpha=255), with
            # alpha test reference 200. UMaterial::BLEND_Masked is the corresponding UE path:
            # discard texels below OpacityMaskClipValue while retaining depth testing/writes.
            # (Engine Material.h:531-536; client MaterialManager.cpp:257-263 and typedef.h:77.)
            material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
            material.set_editor_property("opacity_mask_clip_value", 200.0 / 255.0)
            library.connect_material_property(sample, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
            amount = library.create_material_expression(
                material, unreal.MaterialExpressionConstant, -400, 400)
            amount.set_editor_property("r", 0.35)
            fill = library.create_material_expression(
                material, unreal.MaterialExpressionMultiply, -180, 300)
            library.connect_material_expressions(sample, "RGB", fill, "A")
            library.connect_material_expressions(amount, "", fill, "B")
            library.connect_material_property(fill, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        if push_cm:
            # Offset along the vertex normal: negative sinks the under-body inside the robe so it cannot
            # poke through at the waist, chest and hem (measured 2026-12-01: orange skin patches).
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
        material.set_editor_property("two_sided", bool(two_sided))
        library.recompile_material(material)
        unreal.EditorAssetLibrary.save_loaded_asset(material)
        log("material %s <- %s (two_sided=%s, push=%.1f)" % (name, texture.get_name(), bool(two_sided), push_cm))
    if eye_fill or stem in ("m_hair02", "m_hair03"):
        # Migrate existing assets too: ensure_material reuses them. The client enables texture-alpha
        # testing whenever the loaded diffuse texture has TEX_FLAG_ALPHA_OPASITY (MaterialManager.cpp
        # 278-285 and d3d_helper.cpp 157-165). UE's official equivalent is UMaterial::BLEND_Masked.
        library = unreal.MaterialEditingLibrary
        samples = [node for node in library.get_material_expressions(material)
                   if isinstance(node, unreal.MaterialExpressionTextureSample)]
        if samples:
            material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
            material.set_editor_property("opacity_mask_clip_value", 200.0 / 255.0)
            library.connect_material_property(samples[0], "A", unreal.MaterialProperty.MP_OPACITY_MASK)
            if stem in ("m_hair02", "m_hair03"):
                # The authored material has fShineStrength=0 (MOD material payload+0x18). The client
                # consequently sets D3DRS_SPECULARENABLE=FALSE (VLMeshObject.cpp:297-300). UE's default
                # Specular=0.5 is not equivalent: explicitly set the official UMaterial Specular input to 0.
                specular = library.get_material_property_input_node(
                    material, unreal.MaterialProperty.MP_SPECULAR)
                if not isinstance(specular, unreal.MaterialExpressionConstant):
                    specular = library.create_material_expression(
                        material, unreal.MaterialExpressionConstant, -400, 520)
                specular.set_editor_property("r", 0.0)
                library.connect_material_property(specular, "", unreal.MaterialProperty.MP_SPECULAR)
            library.recompile_material(material)
            unreal.EditorAssetLibrary.save_loaded_asset(material)
            log("%s depth path: MASKED, alpha ref 200" % stem)
    usage = unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH
    if not unreal.MaterialEditingLibrary.has_material_usage(material, usage):
        unreal.MaterialEditingLibrary.set_material_usage(material, usage)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material


# ------------------------------------------------------------------- import mesh ----

# Part placement is computed, not guessed: Tools/assemble_character.py aligns bone-weighted vertex sets
# and asserts the interfaces. See <gltf>.assembly.json for the numbers and their basis.


def import_mesh():
    if not os.path.exists(GLTF):
        log("glTF missing: %s (run the export line in the docstring first)" % GLTF)
        return None, None
    task = unreal.AssetImportTask()
    task.filename = GLTF
    task.destination_path = MESH_DIR
    task.destination_name = MESH_NAME
    task.automated = True
    task.save = True
    task.replace_existing = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    mesh = None
    anim = None
    for path in task.get_editor_property("imported_object_paths"):
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(asset, unreal.SkeletalMesh):
            mesh = asset
        elif isinstance(asset, unreal.AnimSequence):
            anim = asset
    log("imported mesh=%s anim=%s" % (mesh.get_name() if mesh else "MISSING",
                                      anim.get_name() if anim else "MISSING"))
    return mesh, anim


def assign_materials(mesh):
    names = gltf_material_names()
    slots = mesh.get_editor_property("materials")
    log("mesh has %d slot(s); glTF names %d" % (len(slots), len(names)))
    cache = {}
    chosen = {}
    for index in range(len(slots)):
        slot_name = names[index] if index < len(names) else ""
        part, slot = parse_slot(slot_name)
        if part is None:
            log("  [%d] unparseable slot %r" % (index, slot_name))
            continue
        if part not in cache:
            cache[part] = material_blocks(part)
        texture_name = os.path.splitext(texture_for_part(cache[part], slot))[0]
        if not texture_name:
            log("  [%d] %-20s no texture in the source block" % (index, slot_name))
            continue
        two_sided = any(part.startswith(prefix) for prefix in TWO_SIDED_PARTS)
        # The bare body is worn UNDER the robe. Without an inward offset its thighs, chest and shoulders
        # poke through the cloth as orange patches (measured 2026-12-01).
        push = 0.3 if part.startswith("m_body04") else 0.0
        material = ensure_material(texture_name, ensure_texture(texture_name), two_sided, push)
        if material is None:
            continue
        chosen[index] = material
        log("  [%d] %-20s -> %s" % (index, slot_name, material.get_name()))

    rebuilt = []
    for index, entry in enumerate(slots):
        item = unreal.SkeletalMaterial()
        item.set_editor_property("material_slot_name",
                                 names[index] if index < len(names) else
                                 entry.get_editor_property("material_slot_name"))
        item.set_editor_property("material_interface", chosen.get(index))
        rebuilt.append(item)
    mesh.set_editor_property("materials", rebuilt)
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    empty = [i for i, entry in enumerate(mesh.get_editor_property("materials"))
             if entry.get_editor_property("material_interface") is None]
    log("assigned %d of %d slot(s); empty=%s" % (len(chosen), len(slots), empty))

    for path in unreal.EditorAssetLibrary.list_assets(MESH_DIR, recursive=True, include_folder=False):
        name = path.rsplit("/", 1)[-1].split(".")[0]
        if name.startswith("M_Replica_") or name.startswith("M_Char_"):
            continue
        cls = unreal.EditorAssetLibrary.find_asset_data(path).asset_class_path.asset_name
        if str(cls) == "MaterialInstanceConstant":
            unreal.EditorAssetLibrary.delete_asset(path)
            log("removed importer instance %s" % path)


# ----------------------------------------------------------------------- scene ----

def spawn(cls, location, rotation=(0.0, 0.0, 0.0), label=None):
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = subsystem.spawn_actor_from_class(
        cls, location, unreal.Rotator(roll=rotation[0], pitch=rotation[1], yaw=rotation[2]))
    if actor is not None and label:
        actor.set_actor_label(label)
    return actor


def set_grade(settings, name, value):
    """Set one PostProcessSettings value and its bOverride_ flag (gotcha #55: the value alone is ignored)."""
    if safe_set(settings, name, value):
        safe_set(settings, "override_" + name, True)


def build_lighting():
    sun = spawn(unreal.DirectionalLight, (0.0, 0.0, 1200.0), rotation=(0.0, -42.0, 35.0), label="Sun")
    if sun:
        component = sun.get_component_by_class(unreal.DirectionalLightComponent)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        safe_set(component, "intensity", 7.5)
        safe_set(component, "light_color", unreal.Color(r=255, g=243, b=230, a=255))
        safe_set(component, "atmosphere_sun_light", True)
        safe_set(component, "light_source_angle", 1.4)
        # No cast shadows: the preview is a character on a flat floor and the cast shadow only adds a dark
        # blob next to it (2026-12-01, asked for).
        safe_set(component, "cast_shadows", False)

    # Sun only. The sky atmosphere, sky light, rim light and height fog were removed on 2026-12-01: this is
    # a character preview on a neutral floor, so they only decorated the background. A sky light with no
    # sky to capture also makes the engine print a warning every frame, which polluted the log.


    # Fixed exposure for the shot: the project runs with auto exposure off, and the daylight recipe is
    # calibrated for a landscape, not for a subject 2.6 m from the camera. Without this the skin (face,
    # hands) clips to white while the robe stays blue - measured 2026-12-01, the "white hands" were
    # overexposure, not UVs: halving the key light rendered skin correctly.
    # Placed far below the floor: 'unbound' makes the volume affect every pixel, and putting it out of
    # frame keeps its editor wireframe out of the screenshots (CaptureViewport draws it).
    volume = spawn(unreal.PostProcessVolume, (0.0, 0.0, -2000.0), label="PostProcess")
    if volume:
        safe_set(volume, "unbound", True)
        settings = unreal.PostProcessSettings()
        set_grade(settings, "auto_exposure_bias", -1.5)
        safe_set(volume, "settings", settings)


FLOOR_COLOUR = unreal.LinearColor(0.035, 0.04, 0.05, 1.0)


def build_floor():
    plane = unreal.load_object(None, "/Engine/BasicShapes/Plane.Plane")
    if plane is None:
        log("engine plane missing")
        return
    library = unreal.MaterialEditingLibrary
    material = unreal.EditorAssetLibrary.load_asset(MATERIAL_DIR + "/M_CharLab_Floor")
    if material is None:
        material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "M_CharLab_Floor", MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
        colour = library.create_material_expression(
            material, unreal.MaterialExpressionConstant3Vector, -400, 0)
        library.connect_material_property(colour, "", unreal.MaterialProperty.MP_BASE_COLOR)
        roughness = library.create_material_expression(
            material, unreal.MaterialExpressionConstant, -400, 200)
        roughness.set_editor_property("r", 0.95)
        library.connect_material_property(roughness, "", unreal.MaterialProperty.MP_ROUGHNESS)

    # Re-apply the colour every run: the asset survives between runs, the wanted value may not.
    for expression in library.get_material_expressions(material):
        if isinstance(expression, unreal.MaterialExpressionConstant3Vector):
            expression.set_editor_property("constant", FLOOR_COLOUR)
    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)

    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    # Sunk 2 cm below the character's ground: at exactly z=0 the editor grid z-fights with the plane.
    actor = subsystem.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(0.0, 0.0, FLOOR_Z - 2.0),
                                             unreal.Rotator(0.0, 0.0, 0.0))
    actor.set_actor_label("LabFloor")
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    component.set_static_mesh(plane)
    component.set_material(0, material)
    # Engine plane is 100 cm across; 30x makes a 30 m studio floor.
    actor.set_actor_scale3d(unreal.Vector(30.0, 30.0, 1.0))


def place_character(mesh, anim):
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in list(subsystem.get_all_level_actors()):
        if CHAR_TAG in [str(tag) for tag in actor.tags]:
            subsystem.destroy_actor(actor)

    # The native preview class configures mesh + clip in its constructor (CDO), which is the only way the
    # animation survives a map save and a PIE copy; setting them from script does not (measured 2026-12-01).
    preview_class = unreal.load_class(None, "/Script/LingXuJie.LXJCreationPreviewActor")
    if preview_class:
        # Spawn copies the CDO, and OnConstruction runs during the spawn, so the follower list has to be
        # on the CDO before this call.
        unreal.get_default_object(preview_class).set_editor_property("follower_mesh_paths", FOLLOWER_PATHS)
    spawn_class = preview_class or unreal.SkeletalMeshActor
    actor = subsystem.spawn_actor_from_class(spawn_class, unreal.Vector(0.0, 0.0, 0.0), CHAR_ROTATION)
    actor.set_actor_label(CHAR_LABEL)
    safe_set(actor, "tags", [unreal.Name(CHAR_TAG), unreal.Name(PREVIEW_TAG)])
    component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    # Always set both explicitly: the class constructor resolves its mesh from the on-disk module, and a
    # Live Coding session that changed that path keeps the new code only in memory, so the CDO can still
    # point at the previous asset until the next UBT build (measured 2026-12-01). The CDO still carries the
    # clip for PIE; this only makes the editor viewport match the asset that was just imported.
    if component.get_skeletal_mesh_asset() != mesh:
        log("preview mesh was %s, expected %s; setting it on the component"
            % (component.get_skeletal_mesh_asset().get_name() if component.get_skeletal_mesh_asset() else "None",
               mesh.get_name()))
        component.set_skeletal_mesh_asset(mesh)
    if anim is not None:
        component.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        component.set_animation(anim)
        component.play(True)

    origin, extent = actor.get_actor_bounds(False)
    height = extent.z * 2.0
    if height <= 1.0:
        log("mesh bounds are empty (%s); check the import" % ((origin, extent),))
        return actor
    scale = (TARGET_HEIGHT_CM / height) if TARGET_HEIGHT_CM > 0 else 1.0
    actor.set_actor_scale3d(unreal.Vector(scale, scale, scale))
    origin, extent = actor.get_actor_bounds(False)
    lift = FLOOR_Z - (origin.z - extent.z)
    location = actor.get_actor_location()
    actor.set_actor_location(unreal.Vector(location.x, location.y, location.z + lift), False, False)
    origin, extent = actor.get_actor_bounds(False)
    log("%s at (%.1f, %.1f, %.1f) scale %.3f height %.1f bottom %.1f" % (
        CHAR_LABEL, origin.x, origin.y, origin.z, scale, extent.z * 2.0, origin.z - extent.z))
    return actor


def hide_icons():
    """Turn off editor-only billboard/arrow icons so CaptureViewport shows the scene, not gizmos."""
    hidden = 0
    for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        for component in actor.get_components_by_class(unreal.ActorComponent):
            if component.get_class().get_name() in ("BillboardComponent", "ArrowComponent"):
                component.set_visibility(False)
                hidden += 1
    log("hid %d editor icon component(s)" % hidden)


def frame_view(actor):
    """The creation screen's fixed shot: same numbers as ALXJCharMakeGameMode::StartPlay, so the editor
    viewport and PIE show the same composition. Distance/pitch are the 2026-12-01 authored values."""
    view = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    origin, extent = actor.get_actor_bounds(False)
    pitch_rad, yaw_rad = math.radians(-6.0), math.radians(90.0)
    forward = unreal.Vector(math.cos(pitch_rad) * math.cos(yaw_rad),
                            math.cos(pitch_rad) * math.sin(yaw_rad),
                            math.sin(pitch_rad))
    target = unreal.Vector(origin.x, origin.y, origin.z)
    # Same lateral composition as ALXJCharMakePawn::ApplyCamera: the panel sits on the right edge, so the
    # look-at point is 30 cm to screen-right and the character reads slightly left of centre.
    screen_right = unreal.Vector(-math.sin(yaw_rad), math.cos(yaw_rad), 0.0)
    look_at = target + screen_right * 30.0
    camera = look_at - forward * 260.0
    rotation = unreal.MathLibrary.find_look_at_rotation(camera, look_at)
    view.set_level_viewport_camera_info(camera, rotation)
    log("camera %.0f/%.0f/%.0f yaw %.0f pitch %.0f" % (
        camera.x, camera.y, camera.z, rotation.yaw, rotation.pitch))


# ------------------------------------------------------------------------ main ----

def main():
    for path in (MESH_DIR, TEXTURE_DIR, MATERIAL_DIR):
        if not unreal.EditorAssetLibrary.does_directory_exist(path):
            unreal.EditorAssetLibrary.make_directory(path)

    tools_dir = os.path.dirname(os.path.abspath(globals().get("__file__") or
                                                "C:/Users/tk/Desktop/lingxujie/Tools/build_character_replica.py"))
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import assemble_character
    import importlib
    # The editor's Python keeps imported modules for the whole session, so an edited assembler would not be
    # picked up (the same staleness as gotcha #155). Reload it every run.
    importlib.reload(assemble_character)
    failures = assemble_character.assemble(GLTF)
    if failures:
        log("assembly check FAILED (%d interface(s)); not importing" % failures)
        return

    # face01 stores the eyes as two separate 10-vertex cards. Their original-space geometric normal has +Y
    # up, not down. Align each two-sided card by the acute angle to the face plane and rigidly snap it to the
    # surface. Source Y is height and Z is depth: the old 40 mm Z "drop" moved depth, not height.
    # The 2x pair-separation opening is an owner-approved readability correction, not original client data.
    # Correct the legacy data before the official Interchange import; no custom UE render pass is involved.
    # The UV box is measured from m_face01.png and must not be applied to the different face06-08 layouts.
    import normals_from_nearest
    import remap_island_uvs
    import align_eye_islands
    for module in (normals_from_nearest, remap_island_uvs, align_eye_islands):
        importlib.reload(module)
    eye_steps = (
        (remap_island_uvs, ["remap_island_uvs", GLTF, "m_face01",
                            "--uv-box", "0.672,0.898,0.020,0.137"]),
        # Rotate the actual geometry while its original normals still describe that geometry. Copying the
        # plate normals first hides the required rotation; lighting normals are repaired after alignment.
        (align_eye_islands, ["align_eye_islands", GLTF, "m_face01",
                             "--drop", "0", "--clearance", "0.003", "--rotate", "--open-scale", "2.0"]),
        (normals_from_nearest, ["normals_from_nearest", GLTF, "m_face01"]),
    )
    for tool, args in eye_steps:
        if tool.main(args) != 0:
            log("eye correction FAILED in %s; not importing" % tool.__name__)
            return

    mesh, anim = import_mesh()
    if mesh is None:
        return
    assign_materials(mesh)

    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
        if not levels.load_level(LEVEL):
            log("could not load %s" % LEVEL)
            return
        for actor in list(actors.get_all_level_actors()):
            actors.destroy_actor(actor)
    else:
        if not levels.new_level(LEVEL):
            log("could not create %s" % LEVEL)
            return

    build_lighting()
    build_floor()
    actor = place_character(mesh, anim)
    hide_icons()
    levels.save_current_level()
    if actor is not None:
        frame_view(actor)
    log("done")


# Import-only guard: the creation-parts importer and the hair02 preview reuse this module's source
# readers and material builder instead of copying them (the same pattern as build_character.py).
if not globals().get("LXJ_IMPORT_ONLY"):
    main()









