"""Build L_CharSelect from the fixed client's map 97 static architecture and its 19 placed objects.

Inputs (read-only, landed by LXJ-526 / LXJ-528 / LXJ-534):
  * Assets/Map/scene97/97_arch_colors.json    18 texture groups: slug/texture/gltf/vertices/triangles
                                              (LXJ-534; 10607v / 11059tri, 97.stm + 97.vcl)
  * Assets/Moxiang/ue_import/select_scene97_arch/<slug>.gltf  coloured arch glTF 2.0
                                              (POSITION/NORMAL/TEXCOORD_0/COLOR_0; 97.vcl baked light)
  * Assets/Moxiang/textures_png/<texture>.png 18 texture PNGs (LXJ-526 verifies all present)
  * Assets/Map/scene97/97_objects_layout.json 4 static glTF models + 6 texture PNGs + 19 placements
  * Assets/Map/scene97/97_anim_layout.json    animated placements (star_001, 97_titan_mang)
  * Assets/Moxiang/ue_import/select_scene97/<stem>.gltf  object glTF (LXJ-528 / LXJ-531)

LXJ-535 changes:
  * the 18 arch meshes are imported from the coloured glTF through the official Interchange glTF
    pipeline (same no-materials / no-recompute-normals / no-Nanite / no-collision override as the
    object meshes) instead of the old OBJ files. The UE 5.8 OBJ importer silently dropped triangles
    (e.g. l181 2523/3051, wall_1 888/1052); Interchange keeps all 11059. Existing
    SM_LZ_97_ARCH_<SLUG> assets are removed and rebuilt.
  * new arch master material M_LZ_97_ARCH_Baked (LXJ-535, graph corrected in LXJ-537): Unlit
    two-sided; Emissive(linear) = pow(saturate(pow(BaseTex, 1/2.2) * VertexColor.RGB * Gain),
    2.2). The fixed renderer SS3DRendererForMuk.dll (4DyuchiGXRenderer, Eya 2007) imports
    d3d8.dll and multiplies the raw 8-bit texture bytes by the raw 8-bit VCL vertex colour in
    gamma space (D3D8 fixed-function D3DTOP_MODULATE 1x), so the graph converts the sRGB sample
    back to byte space, multiplies by VCL byte/255, saturates and converts to linear emissive.
    ScalarParameter Gain default 1.0. The 18 M_LZ_97_ARCH_<SLUG> MICs use this master.
  * camera on the south side looking north (+Z; LXJ-536, derived from the fire/star card planes and
    the diorama's SE wall/roof cutaway): circular stage centred, shrine + west fires left, Titan
    left of centre, L181 blue crystal shrine right (CAMERA_LOCATION/CAMERA_TARGET; 97.map has no
    camera or lights).
  * all object/animation placement transforms come from the LXJ-534 layouts (row-vector S*R*T yaw:
    Titan mantle line 13 = 124.4231, star line 30 = 290.0078).

Outputs (Content/ is not committed):
  * /Game/Moxiang/T_LZ_97_ARCH_<SLUG>         18 textures (forced sRGB / TC_DEFAULT / TEXTUREGROUP_WORLD)
  * /Game/Moxiang/SM_LZ_97_ARCH_<SLUG>        18 static meshes (Interchange glTF, with vertex colours)
  * /Game/Moxiang/M_LZ_97_ARCH_Baked          arch baked-light master material
  * /Game/Moxiang/M_LZ_97_ARCH_<SLUG>         18 material instances (M_LZ_97_ARCH_Baked + BaseTex)
  * /Game/Moxiang/T_LZ_97_OBJ_<TEXTURE>        6 object textures (same colour settings)
  * /Game/Moxiang/M_LZ_97_OBJ_Additive         LXJ-538: unlit additive two-sided master with the
                                              fixed-CN BillBoard path (0x6400a2a0: lighting off,
                                              FVF 0x102 no diffuse, stage0 MODULATE, additive
                                              SRCALPHA/ONE): Emissive = pow(saturate(
                                              pow(BaseTex.RGB,1/2.2) * BaseTex.A), 2.2).
                                              The LXJ-530 M_LZ_97_OBJ_FireCard / M_LZ_97_OBJ_FIRE
                                              assets are legacy/unused for map 97 (no SubUV, no
                                              1.6 gain, no bottom fade in the fixed billboard path).
  * /Game/Moxiang/M_LZ_97_OBJ_Baked            LXJ-537/538: unlit two-sided gamma-space object master
                                              pow(saturate(pow(BaseTex, 1/2.2) * Factor), 2.2)
  * /Game/Moxiang/M_LZ_97_OBJ_<TEXTURE>        6 object material instances (skull_flame01/star_001
                                              additive; dg_lamp04/lamp_wood/lamp_wood2/titana_v3_c
                                              baked master with Factor from EFFECT self-illum
                                              Emissive=Diffuse + material ambient * global ambient
                                              0xff202020: titana_v3_c 0.1327, lamps 1.0)
  * /Game/Moxiang/SM_LZ_97_OBJ_<MODEL>         4 static meshes (official Interchange glTF pipeline,
                                              no materials / no Nanite / no collision; slots bound to
                                              the MICs and saved on the mesh asset)
  * /Game/Maps/L_CharSelect                   18 arch actors MX_LZ_97_ARCH_<SLUG>
                                              + 19 object actors MX_LZ_97_OBJ_<MODEL>_L<line>
                                              + camera SelectScene97Camera (38 actors)

LXJ-537: 97.map has GX_LIGHT 0 and no sky/fog fields, so the LXJ-527 placeholder daylight
(Sun/SkyLight/SkyAtmosphere/HeightFog) is removed; the background is the engine default clear
(black, D3D8 default clear colour inferred). The camera remains a constrained inference and the
Gain / Factor scalars are inferred from the fixed renderer metadata and .mod material ambient.

Official commandlet (GUI editor closed; 18 textures + 18 meshes + 18 MICs + 4 glTF + 6 textures +
6 MICs > 12 assets):
    bash Tools/build_select_scene97.sh
Expected: SELECT_SCENE97_BUILD: PASS (arch=18/18 textures=18/18 materials=18/18 objects=19/19
  obj_textures=6/6 obj_materials=6/6 lights=0 camera=1 mode=True actors=38 saved=True)
Placement-only rerun in the open editor (assets exist and are cached):
    bash Tools/uepy.sh Tools/build_select_scene97.py
"""

import base64
import json
import math
import os
import struct

import unreal

ROOT = "C:/Users/tk/Desktop/lingxujie"
TOOLS = os.path.join(ROOT, "Tools")
IMPORT_DIR = os.path.join(ROOT, "Assets", "Moxiang", "ue_import")
TEXTURE_DIR = os.path.join(ROOT, "Assets", "Moxiang", "textures_png")
ARCH_JSON = os.path.join(IMPORT_DIR, "%s_arch.json" % "97")
LEVEL = "/Game/Maps/L_CharSelect"
GAME_MODE = "/Script/LingXuJie.LXJSelectGameMode"
MESH_PREFIX = "SM_LZ_97_ARCH_"
TEX_PREFIX = "T_LZ_97_ARCH_"
MAT_PREFIX = "M_LZ_97_ARCH_"
LABEL_PREFIX = "MX_LZ_97_ARCH_"
CAMERA_LABEL = "SelectScene97Camera"
# Inferred interior viewpoint (LXJ-527; re-framed in LXJ-535; corrected in LXJ-536 to the fixed-data
# direction): 97.map has no camera field. Fixed client data fixes the look direction: fire.mod cards
# lie in the client X-Y plane (normal +/-client Z) and all 8 fire.chr rows in 97.map have
# rotation_4 = (0,1,0,0), and star_001.mod's 5 mindle cards are X-Y planes too, so the select camera
# views along +/-Z (a diagonal camera sees the flame cards foreshortened/edge-on). Around the
# platform centre (12575.6, 11980.0) wall_1 / wall_2 / roof only cover azimuth 0..270 deg (SE
# quadrant 280..350 is the stage cutaway), so the camera stands on the south side (az ~260 deg,
# inside the walled sweep near the cut edge) looking north (+Z): shrine + west fires on the left,
# Titan left of centre, circular medallion stage centred, L181 blue crystal shrine on the right,
# roof oculus above, and the SE cutaway behind/out of frame.
CAMERA_LOCATION = (11800.0, -7400.0, 900.0)
CAMERA_TARGET = (11277.0, -12373.0, 900.0)
ARCH_COLORS_JSON = os.path.join(ROOT, "Assets", "Map", "scene97", "97_arch_colors.json")
ARCH_GLTF_DIR = os.path.join(IMPORT_DIR, "select_scene97_arch")
OBJ_ARCH_BAKED_MASTER = "M_LZ_97_ARCH_Baked"
# LXJ-537: Gain 1.0 = D3D8 fixed-function D3DTOP_MODULATE default (1x) in gamma space; the fixed
# renderer SS3DRendererForMuk.dll (4DyuchiGXRenderer.dll, Eya 2007) imports d3d8.dll.
BAKED_GAIN = 1.0
OBJ_BAKED_MASTER = "M_LZ_97_OBJ_Baked"
OBJ_BAKED_FACTOR = 1.0
# LXJ-538: fixed-CN SS3DRendererForMuk.dll VLMesh Render (0x64004450) copies the 17-dword
# D3DMATERIAL8 from the MOD material (diffuse/ambient/specular/emissive/power), enables
# D3DRS_LIGHTING (0x6400480c) with no map lights (97.map GX_LIGHT 0, D3DRS_AMBIENT =
# 0xff202020 set at init 0x6400d3a0), and when the material has no SELF_ILLUMIN property it
# replaces Emissive with Diffuse if the render flag has RENDER_TYPE_SELF_ILLUMIN (0x80) or with
# the renderer default emissive (renderer+0x400 = 0). All 97.map rows with GXOBJECT_CREATE_TYPE_EFFECT
# (flags & 0x2: titan, west 4 fire, star x9, wood_lamp01 = 15/19 rows) go through EnableAsEffect ->
# EnableSelfIllumin. So VL output = Diffuse + Ambient * 0x202020 + Emissive default 0:
#   97_titan_mang.mod material table (reversed g_mtl mapping, export_mod_gltf.py): g_mtl=1 -> 142
#   faces -> material[0] diffuse 0x171717 (23), ambient 0x7a7a7a (122); g_mtl=0 -> 66 faces ->
#   material[1] diffuse 0x171717 (23), ambient 0x0a0a0a (10). Per-channel vertex value
#   (23 + ambient*32/255)/255 -> mat0 0.150242, mat1 0.095117; face-weighted
#   (142*0.150242 + 66*0.095117)/208 = 0.132746 -> 0.1327. Single UE MIC weighted approximation
#   (glTF collapsed the duplicate texture).
#   wood_lamp01.mod VL materials dg_lamp04/lamp_wood/lamp_wood2 diffuse=ambient=0xffffff:
#   1 + 32/255 = 1.1255, clamped to 1.0 -> Factor 1.0.
OBJ_BAKED_FACTORS = {
    "dg_lamp04": 1.0,
    "lamp_wood": 1.0,
    "lamp_wood2": 1.0,
    "titana_v3_c": 0.1327,
}
OBJECTS_JSON = os.path.join(ROOT, "Assets", "Map", "scene97", "97_objects_layout.json")
OBJ_IMPORT_DIR = os.path.join(IMPORT_DIR, "select_scene97")
OBJ_MESH_PREFIX = "SM_LZ_97_OBJ_"
OBJ_TEX_PREFIX = "T_LZ_97_OBJ_"
OBJ_MAT_PREFIX = "M_LZ_97_OBJ_"
OBJ_LABEL_PREFIX = "MX_LZ_97_OBJ_"
SLOT_INVALID = "\"' ,/.:|&!~\n\r\t@#(){}[]=;^%$`"
# LXJ-529 measured: with the opaque lit M_Moxiang_Building the fire/star cards showed as black quads
# (RGBA sprites: skull_flame01 is the 4x2 flame atlas, star_001 a 64x64 starburst on black). The MOD
# material blocks record flag 0x104 for skull_flame01 (fire, wood_lamp01) and 0x10000104 for
# star_001, against 0x1 for the lamp wood textures and 0x101 for titan; the project's accepted map-17
# fire uses an additive unlit two-sided material (Docs/MAP-FX-17.md). Those two textures therefore get
# a new additive unlit master (M_LZ_97_OBJ_Additive: BaseTex RGB -> Emissive, TwoSided) instead of the
# opaque master.
# LXJ-530: the fire card (model "fire") gets its own master M_LZ_97_OBJ_FireCard with the accepted
# map-17 fire behaviour (replica_map_fx.VISUAL["fire"] / ensure_material): 4x2 sheet at 30 fps SubUV,
# emissive x1.6, bottom fade 6%, disable_depth_test, additive unlit two-sided, Phase parameter. Its
# raw MOD UVs cover a single atlas cell, so the graph first remaps the glTF TEXCOORD_0 range read from
# fire.gltf to 0..1, then applies the sheet cell; the canvas v axis there is 0 at the flame top and 1
# at the bottom, so the bottom fade uses (1 - v). wood_lamp01's skull_flame01 cone keeps its full 0..1
# UV and the plain M_LZ_97_OBJ_SKULL_FLAME01 additive MIC (unchanged in this card).
OBJ_ADDITIVE_MASTER = "M_LZ_97_OBJ_Additive"
ADDITIVE_TEXTURES = ("skull_flame01", "star_001")
OBJ_FIRE_MASTER = "M_LZ_97_OBJ_FireCard"
OBJ_FIRE_MIC = "M_LZ_97_OBJ_FIRE"
FIRE_GLTF = os.path.join(OBJ_IMPORT_DIR, "fire.gltf")
FIRE_SHEET_COLS = 4
FIRE_SHEET_ROWS = 2
FIRE_FPS = 30.0
FIRE_EMISSIVE = 1.6
FIRE_BOTTOM_FADE = 0.06
# LXJ-532: star_001 (9 placements) and 97_titan_mang (1 placement) are animated (LXJ-531 glTFs), so
# their glTF models are imported through the accepted LXJ-507 Interchange path as SkeletalMesh +
# AnimSequence and placed as looping SkeletalMeshActors. The two MICs used by those skeletal meshes
# need the SkeletalMesh usage override (LXJ-524 / L104). The 9 other placements (fire, wood_lamp01)
# stay StaticMeshActors; the old static SM_LZ_97_OBJ_STAR_001 / 97_TITAN_MANG assets are kept.
ANIM_JSON = os.path.join(ROOT, "Assets", "Map", "scene97", "97_anim_layout.json")
ANIM_ROOT = "/Game/Moxiang/Skeletal/SelectScene97"
ANIM_MESH_PREFIX = "SK_LZ_97_OBJ_"
SKELETAL_USAGE_TEXTURES = ("star_001", "titana_v3_c")


def log(text):
    unreal.log("[LingXuJie] SELECT_SCENE97: %s" % text)
    print(text)


def safe_set(obj, name, value):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception as error:  # noqa: BLE001
        log("could not set %s: %s" % (name, error))
        return False


def spawn(cls, location=(0.0, 0.0, 0.0), pitch=0.0, yaw=0.0, roll=0.0, label=None):
    actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
        cls, unreal.Vector(*location), unreal.Rotator(pitch=pitch, yaw=yaw, roll=roll))
    if actor is not None and label:
        actor.set_actor_label(label)
    return actor


def ensure_level():
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
        ok = levels.load_level(LEVEL)
        log("loaded %s -> %s" % (LEVEL, ok))
    else:
        created = levels.new_level(LEVEL)
        log("new_level(%s) -> %s" % (LEVEL, created))
    return levels


def empty_level():
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    removed = 0
    for actor in list(subsystem.get_all_level_actors()):
        if subsystem.destroy_actor(actor):
            removed += 1
    log("cleared %d actor(s) (the level is rebuilt from the source data)" % removed)


def ensure_game_mode():
    mode = unreal.load_class(None, GAME_MODE)
    if mode is None:
        log("missing class %s" % GAME_MODE)
        return False
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world is None:
        log("no editor world; cannot set the game mode")
        return False
    world.get_world_settings().set_editor_property("default_game_mode", mode)
    log("default game mode -> %s" % mode.get_name())
    return True


def ensure_color_texture(texture, slug):
    """Force colour sampling for the PNGs (same as build_creation_scene.ensure_color_texture)."""
    if texture is None:
        return texture
    changed = False
    try:
        wanted_compression = unreal.TextureCompressionSettings.TC_DEFAULT
        if texture.get_editor_property("compression_settings") != wanted_compression:
            texture.set_editor_property("compression_settings", wanted_compression)
            changed = True
        if not texture.get_editor_property("srgb"):
            texture.set_editor_property("srgb", True)
            changed = True
        if texture.get_editor_property("lod_group") != unreal.TextureGroup.TEXTUREGROUP_WORLD:
            texture.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
            changed = True
    except Exception as error:  # noqa: BLE001
        log("%-14s could not force colour texture settings: %s" % (slug, error))
        return texture
    if changed:
        unreal.EditorAssetLibrary.save_loaded_asset(texture)
        log("%-14s forced colour texture settings (sRGB / TC_DEFAULT / TEXTUREGROUP_WORLD)" % slug)
    return texture


GAMMA_BYTE_EXPONENT = 1.0 / 2.2
LINEAR_DISPLAY_EXPONENT = 2.2


def clear_material_expressions(material, mel):
    """Remove every expression (delete_all alone left stale expressions behind in LXJ-537)."""
    mel.delete_all_material_expressions(material)
    for expression in list(mel.get_material_expressions(material)):
        mel.delete_material_expression(material, expression)


def is_gamma_emissive_graph(material, mel):
    classes = [e.get_class().get_name() for e in mel.get_material_expressions(material)]
    return (classes.count("MaterialExpressionPower") >= 2
            and "MaterialExpressionSaturate" in classes
            and "MaterialExpressionMultiply" in classes)


def sync_scalar_default(material, mel, param_name, value):
    """Keep a saved ScalarParameter default in step with the builder constant on reruns."""
    changed = False
    for expression in mel.get_material_expressions(material):
        if expression.get_class().get_name() == "MaterialExpressionScalarParameter" and \
                str(expression.get_editor_property("parameter_name")) == param_name:
            if abs(float(expression.get_editor_property("default_value")) - value) > 1e-4:
                expression.set_editor_property("default_value", float(value))
                changed = True
    if changed:
        mel.recompile_material(material)
        unreal.EditorAssetLibrary.save_loaded_asset(material)
    return changed


def configure_gamma_baked_material(material, mel, scalar_name, scalar_value, with_vertex_color):
    """D3D8 fixed-function gamma-space modulate, expressed inside UE's linear shader graph:

        display = saturate( pow(BaseTex, 1/2.2) * [VertexColor.RGB] * scalar )
        Emissive(linear) = pow(display, 2.2)

    UE samples an sRGB texture as linear (pow(byte, 2.2)); pow(..., 1/2.2) recovers the raw byte
    value, the multiply happens in gamma space like D3D8 D3DTOP_MODULATE, and pow(..., 2.2)
    converts the modulated display value back to the linear emissive UE expects.
    """
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", True)
    sample = mel.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, -1200, 0)
    sample.set_editor_property("parameter_name", "BaseTex")
    to_gamma = mel.create_material_expression(
        material, unreal.MaterialExpressionPower, -950, 0)
    to_gamma.set_editor_property("const_exponent", float(GAMMA_BYTE_EXPONENT))
    connect(mel, sample, "RGB", to_gamma, "Base", "BaseTex RGB")
    current = to_gamma
    if with_vertex_color:
        vertex_color = mel.create_material_expression(
            material, unreal.MaterialExpressionVertexColor, -1200, 220)
        color_mask = mel.create_material_expression(
            material, unreal.MaterialExpressionComponentMask, -1000, 220)
        color_mask.set_editor_property("r", True)
        color_mask.set_editor_property("g", True)
        color_mask.set_editor_property("b", True)
        color_mask.set_editor_property("a", False)
        connect(mel, vertex_color, "", color_mask, "", "VertexColor RGB")
        tex_mul = mel.create_material_expression(
            material, unreal.MaterialExpressionMultiply, -700, 100)
        connect(mel, to_gamma, "", tex_mul, "A", "BaseTex^(1/2.2)")
        connect(mel, color_mask, "", tex_mul, "B", "VertexColor mask")
        current = tex_mul
    scalar = mel.create_material_expression(
        material, unreal.MaterialExpressionScalarParameter, -700, 360)
    scalar.set_editor_property("parameter_name", scalar_name)
    scalar.set_editor_property("default_value", float(scalar_value))
    scaled = mel.create_material_expression(
        material, unreal.MaterialExpressionMultiply, -500, 220)
    connect(mel, current, "", scaled, "A", "%s multiply" % scalar_name)
    connect(mel, scalar, "", scaled, "B", scalar_name)
    saturated = mel.create_material_expression(
        material, unreal.MaterialExpressionSaturate, -350, 220)
    connect(mel, scaled, "", saturated, "", "saturate")
    to_linear = mel.create_material_expression(
        material, unreal.MaterialExpressionPower, -200, 220)
    to_linear.set_editor_property("const_exponent", float(LINEAR_DISPLAY_EXPONENT))
    connect(mel, saturated, "", to_linear, "Base", "saturate^2.2")
    if not mel.connect_material_property(
            to_linear, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError("connect failed: gamma emissive -> MP_EMISSIVE_COLOR")


def ensure_baked_arch_material():
    """Arch master: Unlit two-sided gamma-space BaseTex * VertexColor * Gain (LXJ-537)."""
    path = "/Game/Moxiang/" + OBJ_ARCH_BAKED_MASTER
    mel = unreal.MaterialEditingLibrary
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        existing = unreal.EditorAssetLibrary.load_asset(path)
        if not isinstance(existing, unreal.Material):
            log("%s exists but is not a Material; leaving it alone" % OBJ_ARCH_BAKED_MASTER)
            return None
        if is_gamma_emissive_graph(existing, mel):
            if sync_scalar_default(existing, mel, "Gain", float(BAKED_GAIN)):
                log("%s: Gain default updated to %.2f" % (OBJ_ARCH_BAKED_MASTER, BAKED_GAIN))
            return existing
        clear_material_expressions(existing, mel)
        configure_gamma_baked_material(existing, mel, "Gain", float(BAKED_GAIN), True)
        mel.layout_material_expressions(existing)
        mel.recompile_material(existing)
        unreal.EditorAssetLibrary.save_loaded_asset(existing)
        log("rebuilt arch baked-light master %s with gamma-space graph (BaseTex^(1/2.2) * "
            "VertexColor.RGB * Gain %.2f, saturate, ^2.2)" % (
                OBJ_ARCH_BAKED_MASTER, BAKED_GAIN))
        return existing
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(OBJ_ARCH_BAKED_MASTER, "/Game/Moxiang", unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        log("could not create %s" % OBJ_ARCH_BAKED_MASTER)
        return None
    configure_gamma_baked_material(material, mel, "Gain", float(BAKED_GAIN), True)
    mel.layout_material_expressions(material)
    mel.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("created arch baked-light master %s (Unlit two-sided, gamma-space BaseTex^(1/2.2) * "
        "VertexColor.RGB * Gain %.2f -> saturate -> ^2.2)" % (OBJ_ARCH_BAKED_MASTER, BAKED_GAIN))
    return material


def ensure_master_skeletal_usage(material, mel):
    """LXJ-539: the select character renders through runtime MIDs of this master: on skeletal meshes
    (base/hair/face/拳) and on the Nanite-enabled static weapon meshes (SM_CreationWeapon*), so the
    master needs both usages; without Nanite the engine logs "missing usage flag Nanite!"."""
    changed = False
    try:
        for prop in ("used_with_skeletal_mesh", "used_with_nanite"):
            if not bool(material.get_editor_property(prop)):
                material.set_editor_property(prop, True)
                changed = True
        if changed:
            mel.recompile_material(material)
            unreal.EditorAssetLibrary.save_loaded_asset(material)
            log("%s: enabled SkeletalMesh/Nanite usage" % OBJ_BAKED_MASTER)
    except Exception as error:  # noqa: BLE001
        log("%s: could not set material usage flags: %s" % (OBJ_BAKED_MASTER, error))


def ensure_baked_obj_material():
    """Baked object master: Unlit two-sided gamma-space BaseTex * Factor (LXJ-537)."""
    path = "/Game/Moxiang/" + OBJ_BAKED_MASTER
    mel = unreal.MaterialEditingLibrary
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        existing = unreal.EditorAssetLibrary.load_asset(path)
        if not isinstance(existing, unreal.Material):
            log("%s exists but is not a Material; leaving it alone" % OBJ_BAKED_MASTER)
            return None
        ensure_master_skeletal_usage(existing, mel)
        if is_gamma_emissive_graph(existing, mel):
            if sync_scalar_default(existing, mel, "Factor", float(OBJ_BAKED_FACTOR)):
                log("%s: Factor default updated to %.2f" % (OBJ_BAKED_MASTER, OBJ_BAKED_FACTOR))
            return existing
        clear_material_expressions(existing, mel)
        configure_gamma_baked_material(existing, mel, "Factor", float(OBJ_BAKED_FACTOR), False)
        mel.layout_material_expressions(existing)
        mel.recompile_material(existing)
        unreal.EditorAssetLibrary.save_loaded_asset(existing)
        log("rebuilt baked object master %s with gamma-space graph (BaseTex^(1/2.2) * Factor %.2f, "
            "saturate, ^2.2)" % (OBJ_BAKED_MASTER, OBJ_BAKED_FACTOR))
        return existing
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(OBJ_BAKED_MASTER, "/Game/Moxiang", unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        log("could not create %s" % OBJ_BAKED_MASTER)
        return None
    configure_gamma_baked_material(material, mel, "Factor", float(OBJ_BAKED_FACTOR), False)
    mel.layout_material_expressions(material)
    mel.recompile_material(material)
    ensure_master_skeletal_usage(material, mel)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("created baked object master %s (Unlit two-sided, gamma-space BaseTex^(1/2.2) * Factor "
        "%.2f -> saturate -> ^2.2)" % (OBJ_BAKED_MASTER, OBJ_BAKED_FACTOR))
    return material


def import_arch_mesh(slug):
    """Import one coloured arch glTF through the official Interchange glTF static-mesh pipeline."""
    name = MESH_PREFIX + slug.upper()
    asset_path = "/Game/Moxiang/" + name
    existing = load_existing(name, unreal.StaticMesh)
    if existing is not None:
        return existing
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        log("%-24s exists but is not a StaticMesh; leaving it alone" % name)
        return None
    source = os.path.join(ARCH_GLTF_DIR, "%s.gltf" % slug)
    if not os.path.exists(source):
        log("%-24s MISSING arch glTF %s (run py Tools/prepare_select_scene97_arch.py)" % (
            name, source))
        return None
    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = "/Game/Moxiang"
    task.destination_name = name
    task.automated = True
    task.save = True
    task.replace_existing = False
    task.replace_existing_settings = False
    task.set_editor_property("options", make_gltf_override())
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as error:  # noqa: BLE001
        log("%-24s arch glTF import failed: %s: %s" % (name, type(error).__name__, error))
        return None
    mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
    if mesh is None or not isinstance(mesh, unreal.StaticMesh):
        log("%-24s arch glTF import produced no StaticMesh" % name)
        return None
    log("%-24s imported arch glTF <- %s" % (name, source))
    return mesh


def build_arch(bm):
    manifest = json.load(open(ARCH_COLORS_JSON, encoding="utf-8"))
    groups = manifest.get("groups", [])
    if len(groups) != 18:
        log("97_arch_colors.json has %d groups, expected 18" % len(groups))
        return 0, 0, 0
    master = ensure_baked_arch_material()
    if master is None:
        log("missing arch master %s" % OBJ_ARCH_BAKED_MASTER)
        return 0, 0, 0
    placed = 0
    textures_ok = 0
    materials_ok = 0
    for entry in groups:
        slug = entry["slug"]
        upper = slug.upper()
        source_texture = os.path.join(TEXTURE_DIR, "%s.png" % entry["texture"])
        texture = bm.import_texture(TEX_PREFIX + upper, source_texture)
        if texture is not None:
            ensure_color_texture(texture, slug)
            textures_ok += 1
        else:
            log("%-14s MISSING texture source %s" % (slug, source_texture))

        mesh = import_arch_mesh(slug)
        if mesh is None:
            log("%-14s MISSING/failed arch mesh import (glTF %s)" % (slug, entry["gltf"]))
            continue

        material = None
        if texture is not None:
            material = bm.make_texture_instance(MAT_PREFIX + upper, master, texture)
            if material is not None:
                materials_ok += 1
                try:
                    mesh.set_material(0, material)
                    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
                except Exception as error:  # noqa: BLE001
                    log("%-14s could not bind the mesh default material: %s" % (slug, error))
        actor = bm.place(mesh, material, LABEL_PREFIX + upper, quiet=True)
        if actor is not None:
            placed += 1
        try:
            tris = int(mesh.get_num_triangles(0))
        except Exception:  # noqa: BLE001
            tris = -1
        log("%-14s placed=%s mesh=%s tris=%s/%s material=%s texture=%s" % (
            slug, actor is not None, MESH_PREFIX + upper, tris, entry["triangles"],
            material.get_name() if material is not None else "none",
            texture.get_name() if texture is not None else "none"))
    log("arch: %d of %d group(s) placed (%d textured, %d materials, master=%s gain=%.2f)" % (
        placed, len(groups), textures_ok, materials_ok, OBJ_ARCH_BAKED_MASTER, BAKED_GAIN))
    return placed, textures_ok, materials_ok


def norm_path(value):
    text = str(value)
    if "." in text.rsplit("/", 1)[-1]:
        return text.rsplit(".", 1)[0]
    return text


def sanitize_slot(name):
    return "".join("_" if ch in SLOT_INVALID else ch for ch in str(name)) or "Null"


def load_existing(name, kind):
    path = "/Game/Moxiang/" + name
    if not unreal.EditorAssetLibrary.does_asset_exist(path):
        return None
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if asset is not None and isinstance(asset, kind):
        return asset
    log("%-24s %s exists but is not a %s; leaving it alone" % (name, path, kind.__name__))
    return None


def make_gltf_override():
    """Official Interchange glTF static-mesh pipeline (same as build_creation_scene.make_gltf_override)."""
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    pipeline.set_editor_property("pipeline_display_name", "LingXuJie 97 object static mesh no materials")
    pipeline.set_editor_property("use_source_name_for_asset", True)
    pipeline.set_editor_property("asset_name", "")
    pipeline.set_editor_property("scene_name_sub_folder", False)
    pipeline.set_editor_property("asset_type_sub_folders", False)
    material_pipeline = pipeline.get_editor_property("material_pipeline")
    material_pipeline.set_editor_property("import_materials", False)
    common = pipeline.get_editor_property("common_meshes_properties")
    common.set_editor_property("recompute_normals", False)
    mesh_pipeline = pipeline.get_editor_property("mesh_pipeline")
    mesh_pipeline.set_editor_property("build_nanite", False)
    mesh_pipeline.set_editor_property("collision", False)
    override = unreal.InterchangePipelineStackOverride()
    override.add_pipeline(pipeline)
    return override


def mesh_slots(mesh):
    return [(str(slot.get_editor_property("material_slot_name")),
             slot.get_editor_property("material_interface"))
            for slot in mesh.get_editor_property("static_materials")]


def import_object_mesh(stem):
    name = OBJ_MESH_PREFIX + stem.upper()
    asset_path = "/Game/Moxiang/" + name
    existing = load_existing(name, unreal.StaticMesh)
    if existing is not None:
        return existing
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        return None
    source = os.path.join(OBJ_IMPORT_DIR, "%s.gltf" % stem)
    if not os.path.exists(source):
        log("%-24s MISSING glTF %s (run py Tools/prepare_select_scene97_objects.py)" % (name, source))
        return None
    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = "/Game/Moxiang"
    task.destination_name = name
    task.automated = True
    task.save = True
    task.replace_existing = False
    task.replace_existing_settings = False
    task.set_editor_property("options", make_gltf_override())
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as error:  # noqa: BLE001
        log("%-24s glTF import failed: %s: %s" % (name, type(error).__name__, error))
        return None
    mesh = unreal.EditorAssetLibrary.load_asset(asset_path)
    if mesh is None or not isinstance(mesh, unreal.StaticMesh):
        log("%-24s glTF import produced no StaticMesh" % name)
        return None
    log("%-24s imported mesh <- %s" % (name, source))
    return mesh


def fire_uv_bounds():
    """Measured TEXCOORD_0 min/max of the skull_flame01 primitive(s) in fire.gltf (read-only)."""
    data = json.load(open(FIRE_GLTF, encoding="utf-8"))
    blob = base64.b64decode(data["buffers"][0]["uri"].split(",", 1)[1])
    us = []
    vs = []
    for mesh in data.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            mat_index = primitive.get("material")
            mat_name = data["materials"][mat_index]["name"] if mat_index is not None else ""
            if mat_name.lower() != "skull_flame01":
                continue
            accessor_index = primitive.get("attributes", {}).get("TEXCOORD_0")
            if accessor_index is None:
                continue
            accessor = data["accessors"][accessor_index]
            view = data["bufferViews"][accessor["bufferView"]]
            offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
            stride = view.get("byteStride", 8)
            for item in range(accessor["count"]):
                u, v = struct.unpack_from("<2f", blob, offset + item * stride)
                us.append(u)
                vs.append(v)
    if not us:
        raise RuntimeError("no skull_flame01 TEXCOORD_0 in %s" % FIRE_GLTF)
    return (min(us), min(vs), max(us), max(vs))


def connect(mel, source, source_out, target, target_in, note=""):
    if not mel.connect_material_expressions(source, source_out or "", target, target_in or ""):
        raise RuntimeError("connect failed: %s.%s -> %s.%s %s" % (
            source.get_name(), source_out or "(default)",
            target.get_name(), target_in or "(default)", note))
    return True


def ensure_fire_material():
    """New fire card master (map-17 accepted graph + raw fire.gltf UV sub-range remap to 0..1)."""
    path = "/Game/Moxiang/" + OBJ_FIRE_MASTER
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        existing = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(existing, unreal.Material):
            return existing
        log("%s exists but is not a Material; leaving it alone" % OBJ_FIRE_MASTER)
        return None
    min_u, min_v, max_u, max_v = fire_uv_bounds()
    span_u = max_u - min_u
    span_v = max_v - min_v
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(OBJ_FIRE_MASTER, "/Game/Moxiang", unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        log("could not create %s" % OBJ_FIRE_MASTER)
        return None
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", True)
    mel = unreal.MaterialEditingLibrary

    # SubUV clock: frame = floor((Time + Phase) * fps); col = frame mod 4 / 4; row = floor(frame / 4) mod 2 / 2
    phase = mel.create_material_expression(material, unreal.MaterialExpressionScalarParameter, -2300, 0)
    phase.set_editor_property("parameter_name", "Phase")
    phase.set_editor_property("default_value", 0.0)
    time = mel.create_material_expression(material, unreal.MaterialExpressionTime, -2300, 140)
    shifted = mel.create_material_expression(material, unreal.MaterialExpressionAdd, -2100, 120)
    connect(mel, time, "", shifted, "A")
    connect(mel, phase, "", shifted, "B")
    rate = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -2100, 260)
    rate.set_editor_property("r", float(FIRE_FPS))
    ticks = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -1900, 130)
    counter = mel.create_material_expression(material, unreal.MaterialExpressionFloor, -1750, 130)
    frames = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -1750, 270)
    frames.set_editor_property("r", float(FIRE_SHEET_COLS))
    col_fmod = mel.create_material_expression(material, unreal.MaterialExpressionFmod, -1550, 130)
    col = mel.create_material_expression(material, unreal.MaterialExpressionDivide, -1400, 130)
    row_frames = mel.create_material_expression(material, unreal.MaterialExpressionDivide, -1550, 350)
    row_floor = mel.create_material_expression(material, unreal.MaterialExpressionFloor, -1400, 350)
    rows_rule = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -1550, 470)
    rows_rule.set_editor_property("r", float(FIRE_SHEET_ROWS))
    row_fmod = mel.create_material_expression(material, unreal.MaterialExpressionFmod, -1200, 350)
    row = mel.create_material_expression(material, unreal.MaterialExpressionDivide, -1050, 350)
    connect(mel, shifted, "", ticks, "A")
    connect(mel, rate, "", ticks, "B")
    connect(mel, ticks, "", counter, "")
    connect(mel, counter, "", col_fmod, "A")
    connect(mel, frames, "", col_fmod, "B")
    connect(mel, col_fmod, "", col, "A")
    connect(mel, frames, "", col, "B")
    connect(mel, counter, "", row_frames, "A")
    connect(mel, frames, "", row_frames, "B")
    connect(mel, row_frames, "", row_floor, "")
    connect(mel, row_floor, "", row_fmod, "A")
    connect(mel, rows_rule, "", row_fmod, "B")
    connect(mel, row_fmod, "", row, "A")
    connect(mel, rows_rule, "", row, "B")

    # Raw MOD UV sub-range -> 0..1 (v=0 at the flame top, v=1 at the flame bottom).
    uv = mel.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate, -2300, 620)
    uv_min = mel.create_material_expression(material, unreal.MaterialExpressionConstant2Vector, -2300, 760)
    uv_min.set_editor_property("r", float(min_u))
    uv_min.set_editor_property("g", float(min_v))
    uv_sub = mel.create_material_expression(material, unreal.MaterialExpressionSubtract, -2100, 660)
    uv_span = mel.create_material_expression(material, unreal.MaterialExpressionConstant2Vector, -2300, 900)
    uv_span.set_editor_property("r", float(span_u))
    uv_span.set_editor_property("g", float(span_v))
    uv_remap = mel.create_material_expression(material, unreal.MaterialExpressionDivide, -1900, 720)
    connect(mel, uv, "", uv_sub, "A")
    connect(mel, uv_min, "", uv_sub, "B")
    connect(mel, uv_sub, "", uv_remap, "A")
    connect(mel, uv_span, "", uv_remap, "B")

    # Cell UV = remapped_uv * (1/cols, 1/rows) + (col, row)
    uv_scale = mel.create_material_expression(material, unreal.MaterialExpressionConstant2Vector, -1900, 980)
    uv_scale.set_editor_property("r", 1.0 / FIRE_SHEET_COLS)
    uv_scale.set_editor_property("g", 1.0 / FIRE_SHEET_ROWS)
    uv_mul = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -1550, 780)
    cell = mel.create_material_expression(material, unreal.MaterialExpressionAppendVector, -850, 120)
    offset = mel.create_material_expression(material, unreal.MaterialExpressionAdd, -1200, 760)
    connect(mel, uv_remap, "", uv_mul, "A")
    connect(mel, uv_scale, "", uv_mul, "B")
    connect(mel, col, "", cell, "A")
    connect(mel, row, "", cell, "B")
    connect(mel, uv_mul, "", offset, "A")
    connect(mel, cell, "", offset, "B")
    sample = mel.create_material_expression(material, unreal.MaterialExpressionTextureSampleParameter2D, -600, 400)
    sample.set_editor_property("parameter_name", "BaseTex")
    connect(mel, offset, "", sample, "UVs")

    # Emissive = tex.RGB * 1.6 * saturate((1 - v) / 0.06)
    gain = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -250, 500)
    level = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -450, 650)
    level.set_editor_property("r", float(FIRE_EMISSIVE))
    connect(mel, sample, "RGB", gain, "A")
    connect(mel, level, "", gain, "B")
    mask_v = mel.create_material_expression(material, unreal.MaterialExpressionComponentMask, -1900, 1120)
    mask_v.set_editor_property("r", False)
    mask_v.set_editor_property("g", True)
    mask_v.set_editor_property("b", False)
    mask_v.set_editor_property("a", False)
    one = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -1900, 1260)
    one.set_editor_property("r", 1.0)
    inv = mel.create_material_expression(material, unreal.MaterialExpressionSubtract, -1700, 1120)
    fade_inv = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -1700, 1260)
    fade_inv.set_editor_property("r", 1.0 / FIRE_BOTTOM_FADE)
    fade_scaled = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -1500, 1140)
    fade = mel.create_material_expression(material, unreal.MaterialExpressionSaturate, -1350, 1140)
    faded = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -80, 650)
    connect(mel, uv_remap, "", mask_v, "")
    connect(mel, one, "", inv, "A")
    connect(mel, mask_v, "", inv, "B")
    connect(mel, inv, "", fade_scaled, "A")
    connect(mel, fade_inv, "", fade_scaled, "B")
    connect(mel, fade_scaled, "", fade, "")
    connect(mel, gain, "", faded, "A")
    connect(mel, fade, "", faded, "B")
    mel.connect_material_property(faded, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    try:
        material.set_editor_property("disable_depth_test", True)
    except Exception as error:  # noqa: BLE001
        log("fire master disable_depth_test not set: %s" % error)
    mel.layout_material_expressions(material)
    mel.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("created fire card master %s (raw uv u %.6f..%.6f v %.6f..%.6f -> 0..1, %dx%d @ %.0f fps, "
        "emissive x%.2f, bottom fade %.0f%%, disables depth test)" % (
            OBJ_FIRE_MASTER, min_u, max_u, min_v, max_v, FIRE_SHEET_COLS, FIRE_SHEET_ROWS,
            FIRE_FPS, FIRE_EMISSIVE, FIRE_BOTTOM_FADE * 100.0))
    return material


def bind_object_slots(stem, model, mesh, mats, overrides=None):
    """Bind the imported mesh's material slots to M_LZ_97_OBJ_* MICs (saved on the mesh asset)."""
    def planned(texture_stem):
        key = texture_stem.lower()
        if overrides and key in overrides:
            return overrides[key]
        return mats.get(key)

    ordered = [planned(entry["texture_stem"]) for entry in model["materials"]]
    by_name = {entry["texture_stem"].lower(): ordered[index]
               for index, entry in enumerate(model["materials"])}
    changed = 0
    for index, (slot_name, current) in enumerate(mesh_slots(mesh)):
        mic = by_name.get(slot_name.lower()) or by_name.get(sanitize_slot(slot_name).lower())
        if mic is None:
            for key, candidate in by_name.items():
                if sanitize_slot(key).lower() == sanitize_slot(slot_name).lower():
                    mic = candidate
                    break
        if mic is None and len(ordered) == len(mesh_slots(mesh)):
            mic = ordered[index]
        if mic is None and len(ordered) == 1:
            mic = ordered[0]
        if mic is None:
            log("%-24s slot %d %r has no matching MIC" % (stem, index, slot_name))
            continue
        current_path = norm_path(current.get_path_name()) if current is not None else ""
        if current_path != norm_path(mic.get_path_name()):
            mesh.set_material(index, mic)
            changed += 1
    if changed:
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    problems = []
    slots = mesh_slots(mesh)
    if not slots:
        problems.append("%s has no material slots" % stem)
    for index, (slot_name, current) in enumerate(slots):
        mic = by_name.get(slot_name.lower()) or by_name.get(sanitize_slot(slot_name).lower())
        if mic is None and len(ordered) == len(slots):
            mic = ordered[index]
        if mic is None and len(ordered) == 1:
            mic = ordered[0]
        current_path = norm_path(current.get_path_name()) if current is not None else "none"
        if mic is None or current_path != norm_path(mic.get_path_name()):
            problems.append("%s slot %d %r -> %s planned=%s" % (
                stem, index, slot_name, current_path,
                norm_path(mic.get_path_name()) if mic is not None else "none"))
    return changed, [name for name, _ in slots], problems


def additive_gamma_graph_ready(material, mel):
    classes = [e.get_class().get_name() for e in mel.get_material_expressions(material)]
    return (classes.count("MaterialExpressionPower") >= 2
            and "MaterialExpressionSaturate" in classes
            and "MaterialExpressionMultiply" in classes
            and "MaterialExpressionTextureSampleParameter2D" in classes)


def configure_additive_gamma_material(material, mel):
    """Fixed-CN BillBoard path (0x6400a2a0): lighting off, FVF 0x102 no diffuse, stage0 MODULATE,
    additive SRCALPHA/ONE -> display = texture RGB * texture alpha (gamma space)."""
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", True)
    try:
        material.set_editor_property("disable_depth_test", False)
    except Exception as error:  # noqa: BLE001
        log("additive master disable_depth_test not cleared: %s" % error)
    sample = mel.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, -1000, 0)
    sample.set_editor_property("parameter_name", "BaseTex")
    to_gamma = mel.create_material_expression(
        material, unreal.MaterialExpressionPower, -760, 0)
    to_gamma.set_editor_property("const_exponent", float(GAMMA_BYTE_EXPONENT))
    connect(mel, sample, "RGB", to_gamma, "Base", "BaseTex RGB")
    scaled = mel.create_material_expression(
        material, unreal.MaterialExpressionMultiply, -520, 80)
    connect(mel, to_gamma, "", scaled, "A", "BaseTex^(1/2.2)")
    connect(mel, sample, "A", scaled, "B", "BaseTex alpha")
    saturated = mel.create_material_expression(
        material, unreal.MaterialExpressionSaturate, -340, 80)
    connect(mel, scaled, "", saturated, "", "saturate")
    to_linear = mel.create_material_expression(
        material, unreal.MaterialExpressionPower, -160, 80)
    to_linear.set_editor_property("const_exponent", float(LINEAR_DISPLAY_EXPONENT))
    connect(mel, saturated, "", to_linear, "Base", "saturate^2.2")
    if not mel.connect_material_property(
            to_linear, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError("connect failed: additive gamma emissive -> MP_EMISSIVE_COLOR")


def ensure_additive_material():
    """Unlit additive two-sided master: fixed BillBoard gamma-space RGB * alpha (LXJ-538)."""
    path = "/Game/Moxiang/" + OBJ_ADDITIVE_MASTER
    mel = unreal.MaterialEditingLibrary
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        existing = unreal.EditorAssetLibrary.load_asset(path)
        if not isinstance(existing, unreal.Material):
            log("%s exists but is not a Material; leaving it alone" % OBJ_ADDITIVE_MASTER)
            return None
        if additive_gamma_graph_ready(existing, mel):
            return existing
        clear_material_expressions(existing, mel)
        configure_additive_gamma_material(existing, mel)
        mel.layout_material_expressions(existing)
        mel.recompile_material(existing)
        unreal.EditorAssetLibrary.save_loaded_asset(existing)
        log("rebuilt additive unlit master %s with gamma-alpha graph "
            "(pow(saturate(pow(BaseTex,1/2.2) * BaseTex.A), 2.2), additive SRCALPHA/ONE)" % (
                OBJ_ADDITIVE_MASTER))
        return existing
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(OBJ_ADDITIVE_MASTER, "/Game/Moxiang", unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        log("could not create %s" % OBJ_ADDITIVE_MASTER)
        return None
    configure_additive_gamma_material(material, mel)
    mel.layout_material_expressions(material)
    mel.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("created additive unlit master %s (gamma-alpha BaseTex^(1/2.2) * BaseTex.A -> "
        "saturate -> ^2.2, additive, two-sided)" % OBJ_ADDITIVE_MASTER)
    return material


def slot_key(text):
    return "".join(ch if ch.isalnum() else "_" for ch in str(text).lower())


def planned_slot_mic(model, ordered, by_name, slot_name, index, slot_count):
    key = slot_key(slot_name)
    mic = by_name.get(key)
    if mic is None:
        for name_key, candidate in by_name.items():
            if slot_key(name_key) in key:
                mic = candidate
                break
    if mic is None and len(ordered) == slot_count:
        mic = ordered[index]
    if mic is None and len(ordered) == 1:
        mic = ordered[0]
    return mic


def ensure_skeletal_usage(material, name):
    """LXJ-524 / L104: a MIC used by a SkeletalMesh needs the SkeletalMesh usage override."""
    if material is None:
        return
    try:
        library = unreal.MaterialEditingLibrary
        usage = unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH
        if library.has_material_usage(material, usage):
            return
        library.set_material_usage_override(material, usage, True, True)
        unreal.EditorAssetLibrary.save_loaded_asset(material)
        log("material %s: enabled SkeletalMesh usage" % name)
    except Exception as error:  # noqa: BLE001
        log("material %s: could not set SkeletalMesh usage: %s" % (name, error))


def anim_asset_paths(gltf_stem):
    """Interchange glTF layout measured by the LXJ-507 pilot: <root>/<stem>/<stem>/SkeletalMeshes/."""
    name = ANIM_MESH_PREFIX + gltf_stem.upper()
    folder = "%s/%s/%s/SkeletalMeshes" % (ANIM_ROOT, gltf_stem, gltf_stem)
    return ("%s/%s.%s" % (folder, name, name), "%s/%s_Anim.%s_Anim" % (folder, name, name))


def anim_assets_in_folder(gltf_stem):
    folder = "%s/%s" % (ANIM_ROOT, gltf_stem)
    mesh = anim_asset = None
    for path in unreal.EditorAssetLibrary.list_assets(folder, recursive=True, include_folder=False):
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(asset, unreal.SkeletalMesh) and mesh is None:
            mesh = asset
        elif isinstance(asset, unreal.AnimSequence) and anim_asset is None:
            anim_asset = asset
    return mesh, anim_asset


def import_object_anim(stem):
    """Import select_scene97/<stem>_anim.gltf through Interchange (LXJ-507 animated prop path).

    Existing SkeletalMesh + AnimSequence are reused, never rebuilt. Returns (mesh, anim, imported).
    """
    gltf_stem = stem + "_anim"
    mesh_path, anim_path = anim_asset_paths(gltf_stem)
    mesh = unreal.EditorAssetLibrary.load_asset(mesh_path) if \
        unreal.EditorAssetLibrary.does_asset_exist(mesh_path) else None
    anim_asset = unreal.EditorAssetLibrary.load_asset(anim_path) if \
        unreal.EditorAssetLibrary.does_asset_exist(anim_path) else None
    if isinstance(mesh, unreal.SkeletalMesh) and isinstance(anim_asset, unreal.AnimSequence):
        return mesh, anim_asset, False
    if unreal.EditorAssetLibrary.does_asset_exist(mesh_path) and not isinstance(mesh, unreal.SkeletalMesh):
        log("%-24s %s exists but is not a SkeletalMesh; leaving it alone" % (stem, mesh_path))
        return None, None, False
    source = os.path.join(OBJ_IMPORT_DIR, "%s.gltf" % gltf_stem)
    if not os.path.exists(source):
        log("%-24s MISSING animated glTF %s (run py Tools/prepare_select_scene97_anim.py)" % (
            stem, source))
        return None, None, False
    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = "%s/%s" % (ANIM_ROOT, gltf_stem)
    task.destination_name = ANIM_MESH_PREFIX + gltf_stem.upper()
    task.automated = True
    task.save = True
    task.replace_existing = False
    task.replace_existing_settings = False
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as error:  # noqa: BLE001
        log("%-24s animated glTF import failed: %s: %s" % (stem, type(error).__name__, error))
        return None, None, False
    try:
        unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(
            ["%s/%s" % (ANIM_ROOT, gltf_stem)], True, False)
    except Exception:  # noqa: BLE001 - the scan is a convenience
        pass
    mesh = unreal.EditorAssetLibrary.load_asset(mesh_path) if \
        unreal.EditorAssetLibrary.does_asset_exist(mesh_path) else None
    anim_asset = unreal.EditorAssetLibrary.load_asset(anim_path) if \
        unreal.EditorAssetLibrary.does_asset_exist(anim_path) else None
    if not isinstance(mesh, unreal.SkeletalMesh) or not isinstance(anim_asset, unreal.AnimSequence):
        mesh, anim_asset = anim_assets_in_folder(gltf_stem)
    if not isinstance(mesh, unreal.SkeletalMesh) or not isinstance(anim_asset, unreal.AnimSequence):
        log("%-24s animated glTF import produced mesh=%s anim=%s" % (stem, mesh, anim_asset))
        return None, None, False
    log("%-24s imported animated mesh=%s anim=%s <- %s" % (
        stem, mesh.get_name(), anim_asset.get_name(), source))
    return mesh, anim_asset, True


def bind_object_anim_slots(stem, model, mesh, mats, overrides=None):
    """Point the skeletal mesh's material slots at the object MICs (saved on the mesh asset)."""
    def planned(texture_stem):
        key = texture_stem.lower()
        if overrides and key in overrides:
            return overrides[key]
        return mats.get(key)

    ordered = [planned(entry["texture_stem"]) for entry in model["materials"]]
    by_name = {entry["texture_stem"].lower(): ordered[index]
               for index, entry in enumerate(model["materials"])}
    slots = mesh.get_editor_property("materials")
    rebuilt = []
    changed = 0
    for index, slot in enumerate(slots):
        slot_name = str(slot.get_editor_property("material_slot_name"))
        current = slot.get_editor_property("material_interface")
        current_path = norm_path(current.get_path_name()) if current is not None else None
        mic = planned_slot_mic(model, ordered, by_name, slot_name, index, len(slots))
        item = unreal.SkeletalMaterial()
        item.set_editor_property("material_slot_name", slot_name)
        if mic is not None and current_path != norm_path(mic.get_path_name()):
            item.set_editor_property("material_interface", mic)
            changed += 1
        else:
            item.set_editor_property("material_interface", current)
        rebuilt.append(item)
    if changed:
        mesh.set_editor_property("materials", rebuilt)
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    problems = []
    slots = mesh.get_editor_property("materials")
    if not slots:
        problems.append("%s animated mesh has no material slots" % stem)
    for index, slot in enumerate(slots):
        slot_name = str(slot.get_editor_property("material_slot_name"))
        current = slot.get_editor_property("material_interface")
        current_path = norm_path(current.get_path_name()) if current is not None else "none"
        mic = planned_slot_mic(model, ordered, by_name, slot_name, index, len(slots))
        planned_path = norm_path(mic.get_path_name()) if mic is not None else "none"
        if mic is None or current_path != planned_path:
            problems.append("%s animated slot %d %r -> %s planned=%s" % (
                stem, index, slot_name, current_path, planned_path))
    return changed, [str(slot.get_editor_property("material_slot_name")) for slot in slots], problems


def place_animated_object(row, mesh, anim_asset):
    """One animated 97 object: SkeletalMeshActor looping its AnimSequence (same as LXJ-507 props)."""
    proposed = row["proposed"]
    label = "%s%s_L%d" % (OBJ_LABEL_PREFIX, row["model"].upper(), row["line"])
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = subsystem.spawn_actor_from_class(
        unreal.SkeletalMeshActor,
        unreal.Vector(*proposed["ue_location"]),
        unreal.Rotator(pitch=0.0, yaw=float(proposed["ue_yaw_deg"]), roll=0.0))
    if actor is None:
        log("animated placement %s spawn failed" % label)
        return None
    actor.set_actor_label(label)
    component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    if component is None:
        log("animated placement %s has no SkeletalMeshComponent" % label)
        return None
    component.set_skeletal_mesh_asset(mesh)
    component.set_editor_property("cast_shadow", bool(proposed["cast_shadow"]))
    component.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    # FSingleAnimationPlayData is what serializes with the actor (LXJ-507): transient Play state is
    # lost on load, AnimationData is applied by Initialize().
    data = component.get_editor_property("animation_data")
    data.set_editor_property("anim_to_play", anim_asset)
    data.set_editor_property("saved_looping", True)
    data.set_editor_property("saved_playing", True)
    data.set_editor_property("saved_position", 0.0)
    data.set_editor_property("saved_play_rate", 1.0)
    component.set_editor_property("animation_data", data)
    component.set_animation(anim_asset)
    component.play(True)
    actor.set_actor_scale3d(unreal.Vector(*proposed["ue_scale"]))
    return actor


def build_objects(bm):
    layout = json.load(open(OBJECTS_JSON, encoding="utf-8"))
    additive = ensure_additive_material()
    if additive is None:
        return 0, 0, 0, ["missing additive master %s" % OBJ_ADDITIVE_MASTER]
    baked_obj = ensure_baked_obj_material()
    if baked_obj is None:
        return 0, 0, 0, ["missing baked object master %s" % OBJ_BAKED_MASTER]
    textures_ok = 0
    materials_ok = 0
    mats = {}
    for entry in layout["textures"]:
        stem = entry["name"].lower()
        upper = stem.upper()
        source_texture = os.path.join(ROOT, entry["texture_png"])
        texture = bm.import_texture(OBJ_TEX_PREFIX + upper, source_texture)
        if texture is None:
            log("obj %-18s MISSING texture %s" % (stem, source_texture))
            continue
        ensure_color_texture(texture, "obj:" + stem)
        textures_ok += 1
        if stem in ADDITIVE_TEXTURES:
            master = additive
            kind = "additive"
        else:
            master = baked_obj
            kind = "baked"
        material = bm.make_texture_instance(OBJ_MAT_PREFIX + upper, master, texture)
        if material is not None:
            if stem not in ADDITIVE_TEXTURES:
                factor = float(OBJ_BAKED_FACTORS.get(stem, OBJ_BAKED_FACTOR))
                mel = unreal.MaterialEditingLibrary
                current = float(mel.get_material_instance_scalar_parameter_value(material, "Factor"))
                if abs(current - factor) > 1e-4:
                    # set_material_instance_scalar_parameter_value returns False even on success
                    # in this binding (LXJ-537 measured); verify by reading the value back.
                    mel.set_material_instance_scalar_parameter_value(material, "Factor", factor)
                    unreal.EditorAssetLibrary.save_loaded_asset(material)
                    readback = float(
                        mel.get_material_instance_scalar_parameter_value(material, "Factor"))
                    if abs(readback - factor) > 1e-4:
                        log("obj %-18s FAILED to set baked Factor %.4f (readback %.4f)" % (
                            stem, factor, readback))
                        continue
                    log("obj %-18s baked Factor -> %.4f" % (stem, factor))
            materials_ok += 1
            mats[stem] = material
            if stem in SKELETAL_USAGE_TEXTURES:
                ensure_skeletal_usage(material, OBJ_MAT_PREFIX + upper)
        log("obj %-18s texture=%s material=%s kind=%s" % (
            stem, texture.get_name(), material.get_name() if material is not None else "none", kind))

    slot_problems = []
    # LXJ-538: fixed CN CBillBoardObject (fire/star/wood pf00) uses raw static texture * alpha
    # additive; the fire mesh binds the same M_LZ_97_OBJ_Additive MIC as the other sprite cards
    # (no FireCard SubUV / 1.6 gain / bottom fade / depth-test disable).
    meshes = {}
    for stem in sorted(layout["models"]):
        model = layout["models"][stem]
        mesh = import_object_mesh(stem)
        if mesh is None:
            slot_problems.append("%s mesh missing" % stem)
            continue
        changed, slot_names, problems = bind_object_slots(stem, model, mesh, mats)
        slot_problems.extend(problems)
        meshes[stem] = mesh
        log("obj %-18s mesh=%s slots=%s changed=%d problems=%d" % (
            stem, mesh.get_name(), slot_names, changed, len(problems)))

    anim_layout = json.load(open(ANIM_JSON, encoding="utf-8"))
    anim_rows = {row["line"]: row for row in anim_layout.get("animated_placements", [])}
    anim_meshes = {}
    for stem in sorted(anim_layout.get("models", {})):
        model = layout["models"].get(stem)
        if model is None:
            slot_problems.append("%s animated model missing from 97_objects_layout.json" % stem)
            continue
        mesh, anim_asset, imported = import_object_anim(stem)
        if mesh is None or anim_asset is None:
            slot_problems.append("%s animated mesh/anim missing" % stem)
            continue
        changed, slot_names, problems = bind_object_anim_slots(stem, model, mesh, mats)
        slot_problems.extend(problems)
        anim_meshes[stem] = (mesh, anim_asset)
        log("obj %-18s animated mesh=%s anim=%s length=%.4fs slots=%s changed=%d problems=%d imported=%s" % (
            stem, mesh.get_name(), anim_asset.get_name(),
            float(anim_asset.get_editor_property("sequence_length")), slot_names, changed,
            len(problems), imported))

    placed = 0
    animated_placed = 0
    static_placed = 0
    for row in layout["placements"]:
        stem = row["model"]
        proposed = row["proposed"]
        label = "%s%s_L%d" % (OBJ_LABEL_PREFIX, stem.upper(), row["line"])
        if row["line"] in anim_rows:
            pair = anim_meshes.get(stem)
            if pair is None:
                log("animated placement %s has no mesh/anim" % label)
                continue
            actor = place_animated_object(row, pair[0], pair[1])
            if actor is None:
                continue
            placed += 1
            animated_placed += 1
            log("placement %s (animated %s) loc=(%.2f,%.2f,%.2f) yaw=%.2f scale=(%.4f,%.4f,%.4f) shadow=%s" % (
                label, pair[1].get_name(), proposed["ue_location"][0], proposed["ue_location"][1],
                proposed["ue_location"][2], proposed["ue_yaw_deg"], proposed["ue_scale"][0],
                proposed["ue_scale"][1], proposed["ue_scale"][2], proposed["cast_shadow"]))
            continue
        mesh = meshes.get(stem)
        if mesh is None:
            log("placement line %d %s has no mesh" % (row["line"], stem))
            continue
        actor = bm.place(mesh, None, label, quiet=True)
        if actor is None:
            log("placement %s spawn failed" % label)
            continue
        actor.set_actor_location(unreal.Vector(*proposed["ue_location"]), False, False)
        actor.set_actor_rotation(
            unreal.Rotator(pitch=0.0, yaw=float(proposed["ue_yaw_deg"]), roll=0.0), False)
        actor.set_actor_scale3d(unreal.Vector(*proposed["ue_scale"]))
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if component is not None:
            component.set_editor_property("cast_shadow", bool(proposed["cast_shadow"]))
        placed += 1
        static_placed += 1
        log("placement %s loc=(%.2f,%.2f,%.2f) yaw=%.2f scale=(%.4f,%.4f,%.4f) shadow=%s" % (
            label, proposed["ue_location"][0], proposed["ue_location"][1],
            proposed["ue_location"][2], proposed["ue_yaw_deg"], proposed["ue_scale"][0],
            proposed["ue_scale"][1], proposed["ue_scale"][2], proposed["cast_shadow"]))
    log("objects: %d of %d placed (animated=%d/%d skeletal, static=%d; %d textures, %d materials, "
        "%d slot problems)" % (
            placed, len(layout["placements"]), animated_placed, len(anim_rows), static_placed,
            textures_ok, materials_ok, len(slot_problems)))
    for item in slot_problems[:16]:
        log("  OBJ_PROBLEM: %s" % item)
    return placed, textures_ok, materials_ok, slot_problems


def build_daylight():
    """LXJ-537: no lights for map 97. The fixed 97.map has GX_LIGHT 0 and no sky/fog fields; the
    LXJ-527 placeholder daylight (Sun/SkyLight/SkyAtmosphere/HeightFog) was invented and has been
    removed. The scene relies on the baked VCL vertex colours + gamma-space unlit materials."""
    log("lights: none (97.map GX_LIGHT 0; placeholder daylight removed in LXJ-537)")
    return 0


def build_camera():
    """One camera actor for the PIE view (AutoActivateForPlayer=PLAYER0) + the editor viewport."""
    eye = unreal.Vector(*CAMERA_LOCATION)
    target = unreal.Vector(*CAMERA_TARGET)
    dx = target.x - eye.x
    dy = target.y - eye.y
    dz = target.z - eye.z
    horizontal = (dx * dx + dy * dy) ** 0.5
    yaw = math.degrees(math.atan2(dy, dx)) if horizontal > 1e-6 else 0.0
    pitch = math.degrees(math.atan2(dz, horizontal)) if horizontal > 1e-6 else 0.0
    rotation = unreal.Rotator(pitch=pitch, yaw=yaw, roll=0.0)
    actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
        unreal.CameraActor, eye, rotation)
    if actor is None:
        log("camera spawn failed")
        return 0
    actor.set_actor_label(CAMERA_LABEL)
    ok = safe_set(actor, "auto_activate_for_player", unreal.AutoReceiveInput.PLAYER0)
    log("camera %s at (%.0f,%.0f,%.0f) yaw %.1f pitch %.1f auto_activate=%s" % (
        CAMERA_LABEL, eye.x, eye.y, eye.z, yaw, pitch, ok))
    try:
        unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(
            eye, rotation)
    except Exception as error:  # noqa: BLE001 - commandlet has no viewport
        log("editor camera not set: %s" % error)
    return 1 if ok else 0


def main():
    import sys
    if TOOLS not in sys.path:
        sys.path.insert(0, TOOLS)
    import build_moxiang_map as bm  # noqa: E402

    levels = ensure_level()
    empty_level()
    mode_ok = ensure_game_mode()
    placed, textures_ok, materials_ok = build_arch(bm)
    objects_placed, obj_textures_ok, obj_materials_ok, slot_problems = build_objects(bm)
    lights = build_daylight()
    camera = build_camera()
    saved = levels.save_current_level()
    bm.flush_cache()
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    ok = (placed == 18 and textures_ok == 18 and materials_ok == 18
          and objects_placed == 19 and obj_textures_ok == 6 and obj_materials_ok == 6
          and not slot_problems and lights == 0 and camera == 1 and mode_ok
          and len(actors) == 38 and saved)
    log("SELECT_SCENE97_BUILD: %s (arch=%d/18 textures=%d/18 materials=%d/18 objects=%d/19 "
        "obj_textures=%d/6 obj_materials=%d/6 lights=%d camera=%d mode=%s actors=%d saved=%s)" % (
            "PASS" if ok else "FAIL", placed, textures_ok, materials_ok, objects_placed,
            obj_textures_ok, obj_materials_ok, lights, camera, mode_ok, len(actors), saved))
    if not ok:
        raise SystemExit(1)


try:
    main()
except Exception as error:  # noqa: BLE001
    import traceback
    traceback.print_exc()
    print("SELECT_SCENE97_BUILD: FAIL exception=%s: %s" % (type(error).__name__, error))
    unreal.log_error("[LingXuJie] SELECT_SCENE97_BUILD: FAIL %s" % error)
    raise
