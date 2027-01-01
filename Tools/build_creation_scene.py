"""Build the character-creation scene in L_CharMake: the client's map-103 geometry + 36 login props.

CCharMake::Init loads map 103.  L_CharMake carries the whole 103 geometry (103_arch.json's 20
texture groups: the A inn/shop cluster of 8 and the exterior Tiananlou B cluster of 12), the flat
103 terrain, the project's daylight and the 36 login props from the fixed client's 103.map
(36 GX_OBJECT rows -> 8 MOD models converted to glTF by Tools/prepare_103_props.py).

The preview is one SkeletalMeshActor tagged CreationPreview inside the A-cluster inn hall at
(3423, -2273, 0) (LXJ-567: the wooden-floor interior shot facing the lattice walls; the earlier
(3160,-1880) LXJ-508 shot looked east at open sky; (2000,-2750) and (2650,-1800) were rejected). ALXJCharMakeGameMode
reads that actor's location, hides it and spawns the two sex libraries there at PIE time; the panel,
stance and scale logic stay in C++. The actor's SK_Man mesh is only for editor visibility.

    bash Tools/build_charmake_scene.sh    # official commandlet (imports >12 assets, GUI closed)
    bash Tools/uepy.sh Tools/build_creation_scene.py   # re-place after the assets exist (editor)

Reproducible and placement-safe:
  * existing /Game/Moxiang/103_*.uasset textures are reused (project textures are the fallback);
  * existing M_Moxiang_Building[_Masked] masters are loaded, never rebuilt here (the old
    cache-driven path deleted and recreated them and turned other maps' material instances grey);
  * M_LZ_103_* material instances and SM_LZ_103_* meshes are created only when missing;
  * login props reuse the existing /Game/Replica/Textures/Map/* textures from the map-17 texture
    import and create M_LZ_103_PROP_* MICs + SM_LZ_103_PROP_* meshes only when missing;
  * the flower00 texture is opaque (DXT1 has no alpha, and raw MOD UVs only cover the painted
    petals); its props use an independent Unlit material so petals do not turn dark under the
    shared lit building master, which stays untouched;
  * re-running after the first build is placement-only and never deletes unrelated assets.
"""

import hashlib
import json
import os
import sys

import unreal

ROOT = "C:/Users/tk/Desktop/lingxujie"
TOOLS = os.path.join(ROOT, "Tools")
IMPORT_DIR = os.path.join(ROOT, "Assets", "Moxiang", "ue_import")
TEXTURE_DIRS = (
    os.path.join(IMPORT_DIR, "textures"),
    os.path.join(ROOT, "Assets", "Moxiang", "textures_png"),
)
LEVEL = "/Game/Maps/L_CharMake"
# LXJ-540: the same fixed map-103 inn scene is also built into L_CharSelect. Owner's original
# client screenshots 4 (creation) and 5 (selection) are both the indoor inn (wood floor, long
# tables/stools, wine jars, pillars, lanterns, stairs = the 103 A-cluster hall). The 97 Titan
# cave that L_CharSelect used before was inferred from the TW source CharSelect.cpp, which the
# owner ruled out as evidence; fixed CN2025 data does not link map 97 to character select.
SELECT_MODE = "--select" in sys.argv[1:]
# LXJ-554: owner 2026-12-26 login-pre screenshots show the live client's login/server/connect/
# second-password background is map 103's Tiananlou EXTERIOR (blossom trees, wine flags, horses),
# not the 94 golden-island picture LXJ-552 built from the TW-source MainTitle hint.  Same precedent
# as LXJ-540 (owner screenshot wins over the TW source): rebuild L_Login from the fixed 103 scene
# with the exterior login camera + a front-lit sun.  The 94 data/assets stay on disk as history.
LOGIN_MODE = "--login" in sys.argv[1:]
if SELECT_MODE:
    LEVEL = "/Game/Maps/L_CharSelect"
elif LOGIN_MODE:
    LEVEL = "/Game/Maps/L_Login"
GAME_MODE_PATH = ("/Script/LingXuJie.LXJSelectGameMode" if SELECT_MODE
                  else "/Script/LingXuJie.LXJLoginGameMode" if LOGIN_MODE
                  else "/Script/LingXuJie.LXJCharMakeGameMode")
SELECT_CAMERA_LABEL = "SelectSceneCamera"
SELECT_CAMERA_FOV = 44.84  # horizontal FOV (MaintainXFOV) at 16:10 (LXJ-784)
LOGIN_CAMERA_LABEL = "LoginSceneCamera"
# LXJ-773 (owner 2027-01-01 "感觉不够精准"): the login camera is re-measured from the reference 01
# capture (Docs/reference/login_flow/01_server_list.png; its 3D viewport is 1434x742 at (5,103)
# inside the 1441x921 screenshot).  Pixels measured directly on that image:
#   plaque 103_door01: 162 x 55 px, centre (710, 404.5)   [3D 370 x 125 cm at y -4400, z 923.5]
#   door 103_door00:   x 576..847 (271 px), bottom row 812 [3D 693.8 cm at y -4976.2, z 1]
#   horse hooves bottom row ~807 (sanity check)
# Fitting eye / yaw / pitch / horizontal FOV to the plaque + door measurements gives the "tryD"
# camera below; PIE readback (LXJ772_tryD_landmark.png) lands at plaque x 627..790 (target
# 627..788), door x 572..845 (target 574..845), door bottom row 786.5 (target 788.5) in the
# 1440x900 render frame (residual <= 2 px); whole-image grayscale correlation against reference 01
# is 0.558 (LXJ-771's centred D42 camera tryC1: 0.514, plaque centre 10 px right and 15 px high,
# door bottom 22 px high; LXJ-589's off-axis solve tryB: 0.350).  Camera y -457.7 (in front of
# the log props, inside the 103.hfl terrain UE y <= 0), z 215.3, pitch +8.01, horizontal FOV 44.09.
# History: LXJ-746's geometry-derived camera (eye y 712, vertical FOV 40) was rejected in LXJ-771
# because (1) UCameraComponent::FieldOfView is the HORIZONTAL FOV (CameraComponent.h:37-44; the
# projection path CameraStackTypes.cpp:321-341), and the engine default (BaseEngine.ini
# AspectRatioAxisConstraint=MaintainYFOV + CameraComponent AspectRatio 16:9) turned 40 into
# vertical 23.1 / horizontal 36.3 deg and cut the roof and wings off (LXJ746_pie_login_1440.png);
# (2) applied as vertical 40 deg at 16:10 it runs past the 103.hfl terrain (UE y <= 0) and the
# sky_creation00 backdrop quad (x 15549.3..22394.6, z -199.5..4418.8 at y -7846.9).
# MaintainXFOV stays pinned (override_aspect_ratio_axis_constraint=True): the LocalPlayer default
# is MaintainYFOV.  Every frame corner stays inside the sky quad and terrain (widest half-angle
# 22.05 deg at depth 7389 -> x 15991..21975; top edge z 3231 < 4418.8).  No camera record exists in
# the fixed source (103.map GX_LIGHT 0, no camera object, no camera.cfg) - this is a 2026-baseline
# measurement (new-client choice; Docs/reports/LXJ-773-login-camera-tryD.md).
LOGIN_CAMERA_EYE = (18983.19, -457.69, 215.29)
LOGIN_CAMERA_YAW = -89.79
LOGIN_CAMERA_PITCH = 8.01
LOGIN_CAMERA_FOV = 44.09  # horizontal FOV (UE FieldOfView); 2026 baseline measurement (LXJ-773)
# LXJ-775: the fixed CN2025 client draws map 103 with the D3D8 fixed-function gamma-space
# pipeline (tex * vertex colour -> back buffer; no tone curve, bloom or vignette).  L_Login is a
# Unlit emissive reproduction whose emissive values already carry the fixed-source texture bytes
# (M_LZ_103C_ARCH_Baked emits pow(pow(BaseTex,1/2.2)*VC,2.2); the ground tiles are sRGB textures
# multiplied by the linear shade; the prop/flower Unlit masters emit the sRGB-decoded BaseTex).
# UE's default post-process then applies the Filmic curve (Scene.cpp:445-449 Slope 0.88 / Toe
# 0.55 / Shoulder 0.26, ExpandGamut 1.0, BlueCorrection 0.6) plus Bloom 0.675 and Vignette 0.4,
# which brightens and desaturates the whole frame (LXJ-772 measured render ~= texture^(1/2.2):
# door wood fixed tex (132,20,8) rendered (211,105,30); ground band ref (182,156,146) rendered
# (203,190,183); reference pixels match fixed-source tex*vcl directly, e.g. door wood
# (700,700) ref (173,89,24) vs tex (184,97,30); wall (150,700) ref (236,219,188) vs tex
# (230,219,181)).  Scene.h:1592 documents the official switch: ToneCurveAmount=0 with
# ExpandGamut=0 fully disables the tone curve; BlueCorrection=0 removes the BlueCorrect round
# trip (ComputeFilmColorNoGamma lerps BlueCorrect/BlueCorrectInv with the same weight, which is
# not an identity pair once the curve is off).  Bloom and the default lens vignette do not exist
# in the fixed client either -> 0.  With the curve off the engine default AutoExposureBias 1.0
# (SceneView.cpp r.DefaultFeature.AutoExposure.Bias = 1.0, Scene.cpp:519) still applies a +1 stop
# (x2) exposure on top of the fixed min=max=1 brightness (PostProcessEyeAdaptation.cpp
# GetAutoExposureCompensationFromSettings -> 2^bias; measured: identity output = (emissive*2)^(1/2.2),
# ground band (236,212,200) and the 230 wall clipped to 255) -> bias 0.0 = no exposure scaling.
# These are pipeline-identity switches, NOT a fit to reference colours: the LXJ-589 fitted EV /
# white-temp / saturation colour grading stays removed (white temp / saturation overrides False;
# the bias is pinned to the neutral 0.0, not to the fitted -0.65 EV).
# LXJ-776: the same six switches are shared by every 103 Unlit view camera: the login camera, the
# select camera (L_CharSelect SelectSceneCamera, built below) and the creation camera
# (ALXJCharMakePawn::Camera in C++, which applies the identical six values in its constructor).
UNLIT_VIEW_PP_IDENTITY = (
    ("override_tone_curve_amount", True), ("tone_curve_amount", 0.0),
    ("override_expand_gamut", True), ("expand_gamut", 0.0),
    ("override_blue_correction", True), ("blue_correction", 0.0),
    ("override_auto_exposure_bias", True), ("auto_exposure_bias", 0.0),
    ("override_bloom_intensity", True), ("bloom_intensity", 0.0),
    ("override_vignette_intensity", True), ("vignette_intensity", 0.0),
)
# Backwards-compatible alias for the LXJ-775 name used by existing scripts/notes.
LOGIN_CAMERA_PP_IDENTITY = UNLIT_VIEW_PP_IDENTITY
MAP = "103"

# All 20 texture groups of map 103: the A inn/shop cluster (8) plus the Tiananlou exterior B cluster
# (12, including the sky backdrop sky_creation00). Engine coordinates are (obj.x, -obj.y, obj.z).
A_CLUSTER = (
    "103_daco01", "103_floor00", "103_floor01", "103_light00",
    "103_pillar02", "103_wall01", "103_wall02", "wall_inn_04",
)
B_CLUSTER = (
    "103_daco00", "103_door00", "103_door01", "103_house00", "103_pillar00", "103_pillar01",
    "103_wall00", "54_nanju_water00", "58_event_wall01", "bukkung_01", "sky_creation00", "store_02",
)
ARCH_CLUSTER = A_CLUSTER + B_CLUSTER
# Two legacy mesh assets (`SM_LZ_STORE_02`, `SM_LZ_54_NANJU_WATER00`) exist from the old creation
# scene with different geometry/bounds; they are left untouched and the 103 OBJ is imported under a
# fresh SM_LZ_103_* name instead.
STALE_MESH_SLUGS = ("54_nanju_water00", "store_02")
# LXJ-568 root cause: 103.map has GX_LIGHT 0 and 103.vcl has 47,355 baked vertex-colour records;
# the old OBJ arch import dropped them and the scenes used a made-up daylight. Use the fixed 103.vcl
# colours (coloured glTF by Tools/prepare_creation_scene103_arch.py) and the 97-proven gamma-space
# unlit graph for the 20 arch groups.  Old SM_LZ_103_* / M_LZ_103_* assets are left untouched.
ARCH_COLORS_JSON = os.path.join(ROOT, "Assets", "Map", "scene103", "103_arch_colors.json")
ARCH_GLTF_DIR = os.path.join(IMPORT_DIR, "creation_scene103_arch")
ARCH_BAKED_MESH_PREFIX = "SM_LZ_103C_"
ARCH_BAKED_MAT_PREFIX = "M_LZ_103C_"
ARCH_BAKED_MASTER = "M_LZ_103C_ARCH_Baked"
ARCH_BAKED_MASKED_MASTER = "M_LZ_103C_ARCH_BakedMasked"
# LXJ-741: arch groups whose fixed-source texture carries cut-out alpha (alpha < 128 pixels):
# 103_daco00 (wine flag / lantern / leaf cards, 38.5% transparent), 103_daco01 (6.0%),
# 54_nanju_water00 (69.1%, semi-transparent water strip alpha 118 + binary posts).
# Audit of all 20 groups: Saved/AgentScratch/lxj747_alpha20.json (16 DDS DXT1 + sky TIF = alpha
# 255 everywhere).  Alpha is cut at 0.5 (water's 118/255 must be rejected; UE default 0.333
# would keep it opaque, which rendered the teal water quad seen behind the right horses).
ARCH_MASKED_SLUGS = ("103_daco00", "103_daco01", "54_nanju_water00")
ARCH_OPACITY_MASK_CLIP = 0.5
ARCH_BAKED_GAIN = 1.0
GAMMA_BYTE_EXPONENT = 1.0 / 2.2
LINEAR_DISPLAY_EXPONENT = 2.2
# LXJ-589: owner screenshot 07 is the RIGHT inn room (floor01, x3332..4295, y-2606..-1641): a full
# lattice-window wall with one big orange pillar left of centre, two hanging lanterns and tables.
# LXJ-567 had guessed the wrong room/camera. The fixed shot now uses OrbitYaw -66.37 and
# CharacterYaw -156.35; the solved eye (LXJ-593) is (3429.81,-1474.86,167.02), looking
# south-west across the lantern pillar and the two lattice walls.
# PIE reads this location from the tagged stand-in actor (ALXJCharMakeGameMode::SpawnPreviewCharacter).
# LXJ-593: reference 07 was solved as a single-view geometry problem (16:10, FOV 44.39). Five
# scene landmarks (pillar base seam, table21 barrel base, table20 teapot base, table21 far/near-left
# top corners) fit at RMS 9.24 px. The floor point under the reference character's root pixel was
# (3631.8,-1954.4,0); LXJ-595 moved the stand-in to (3625,-1895,0) (the old spot sat next to the
# Object19 stool).
# LXJ-787: the fixed shot and the preview spot were re-solved from the 2026 baseline reference 07/08
# (SIFT ref07 <-> Shipping LXJ780_packaged_charmake, back-projected onto 103.stm with the measured
# runtime projection; Saved/scratch/lxj787/solve_cam.py): ref07 eye (3426.68,-1475.14,150.78) yaw
# -66.120 pitch -5.896 hfov 44.947, ref08 (3426.62,-1475.14,150.69) yaw -66.114 pitch -5.928 hfov
# 44.959 -> shared eye (3426.65,-1475.14,150.73), yaw -66.117, pitch -5.912, horizontal FOV 44.953
# (pinned MaintainXFOV in ALXJCharMakePawn; before this the pawn had no constraint override and the
# LocalPlayer MaintainYFOV with the 16:9 camera AspectRatio turned FieldOfView 44.39 into an
# effective 40.33 deg horizontal FOV). The reference character's ground origin (SIFT character
# affine ours->ref07, 49 inliers, scale 1.020) lands at ref pixel (716.3, 782.5) -> ground point
# (3628.7,-1934.1,0); min 2D distance to the 103.stm furniture at body height is 35.9 cm (stool
# seat z 33.5..41.1).
CHAR_SPOT = (3628.7, -1934.1, 0.0)
CHAR_GROUND_Z = 0.0          # measured: 103_terrain.obj is flat, z spans exactly 0..0
HEAD_HEIGHT = 160.0
# Editor viewport = the PIE fixed shot (yaw -66.117, pitch -5.912, CharacterYaw -156.35). PIE
# authors the same shot in ALXJCharMakeGameMode::StartPlay / ALXJCharMakePawn::ApplyCamera; the
# select camera keeps the separate CAMERA_EYE pair. LXJ-787 solved camera eye (3426.65,-1475.14,
# 150.73); target is 1000 units along yaw -66.117 / pitch -5.912 from it.
CHARMAKE_CAMERA_EYE = (3426.65, -1475.14, 150.73)
CHARMAKE_CAMERA_TARGET = (3829.4, -2384.7, 47.7)
STANDIN_YAW = -156.35
# L_CharSelect camera (LXJ-589): owner screenshot 05 is the LEFT inn room (floor00) seen from a
# high oblique angle: staircase upper-left, red wine-jar rack centre, tall wooden shelf centre-right,
# big pillar + lantern right, tables in front.  W1 fit (Saved/scratch/lxj589_cam/W1_*_vis.png).
# LXJ-784: the LXJ-589 W1 eye was a by-eye candidate.  Re-solved against the 2026 baseline
# orig5_1440x900.png (client content 1434x894 at (3,6)): SIFT matches orig5 <-> our render on the
# 103 room, back-projected onto the fixed-source 103 arch glTF (Assets/Moxiang/ue_import/
# creation_scene103_arch), PnP (315/512 inliers, median reprojection ~0.4-1 px):
#   eye (1857.5,-935.3,359.9), yaw -68.33 deg, pitch -15.00 deg, vertical FOV 28.92 deg
#   (horizontal 44.95 deg at the 1434x894 client; 44.84 deg at 1440x900 -> SELECT_CAMERA_FOV).
# The old (1920,-1013,420) / yaw -70.21 / pitch -20.44 / FieldOfView 50 (read as vertical 29.36
# through the 16:9 AspectRatio under MaintainYFOV) sat ~1.1 m off, looked ~5.4 deg further down
# and framed the room ~25-70 px off (shelf/stairs/pillar doubled in a 50% blend with orig5).
# SELECT_CAMERA_FOV is pinned with MaintainXFOV like the login camera (LXJ-771/773).
CAMERA_EYE = (1857.5, -935.3, 359.9)
CAMERA_TARGET = (2214.2, -1833.0, 101.1)
# LXJ-510: the editor-world stand-in is the real default creation base (same mesh/materials as
# PIE), standing in the default sword stance with the sword on Bone_R, feet on the floor. The old
# SK_Man (scale 1.743) was buried up to the chest at the inn spot when viewed in the editor.
PREVIEW_MESH = ("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/"
                "SK_CreationBase.SK_CreationBase")
PREVIEW_STANCE_CLIP = ("/Game/Moxiang/Skeletal/CreationParts/creation_base/creation_base/SkeletalMeshes/"
                       "SK_CreationBasestand_gum.SK_CreationBasestand_gum")
# LXJ-517: the male sword is the bone-local mirrored mesh the PIE preview uses (raw * inv(node_matrix)),
# so the editor stand-in shows the same grip/orientation as the client formula.
PREVIEW_SWORD = ("/Game/Moxiang/Skeletal/CharMakeWeapons/11210/"
                 "SM_CreationWeaponSwordM.SM_CreationWeaponSwordM")
# LXJ-511: the base mesh is [dress, hand, shoes] (the client replaces the Body and Foot parts with
# the worn dress/shoes), so the editor stand-in carries the default hair/face parts as Leader Pose
# followers, the same SK_CreationMHair01 / SK_CreationMFace01 PIE spawns for option 0.
PREVIEW_HAIR_MESH = ("/Game/Moxiang/Skeletal/CreationParts/m_hair01/m_hair01/SkeletalMeshes/"
                     "SK_CreationMHair01.SK_CreationMHair01")
PREVIEW_FACE_MESH = ("/Game/Moxiang/Skeletal/CreationParts/m_face01/m_face01/SkeletalMeshes/"
                     "SK_CreationMFace01.SK_CreationMFace01")
PREVIEW_TAG = "CreationPreview"
PREVIEW_EXTRA_TAG = "CreationEditorPreview"
PREVIEW_SWORD_LABEL = "MX_CREATION_PREVIEW_SWORD"
PREVIEW_HAIR_LABEL = "MX_CREATION_PREVIEW_HAIR"
PREVIEW_FACE_LABEL = "MX_CREATION_PREVIEW_FACE"
PREVIEW_LABEL = "MX_CREATION_PREVIEW"
MODEL_ROLL = 90.0
MODEL_SCALE = 1.0
# LXJ-507: the 7 animated login-prop models (11 placements) live under this Interchange import root;
# the other 6 static models (flower03 x25) stay StaticMeshActors.
ANIM_ROOT = "/Game/Moxiang/Skeletal/CharMakeProps"
ANIM_MESH_PREFIX = "SK_LZ_103_PROP_"
# LXJ-774: login weather petal effect.  Fixed source: Resource/Client/WeatherEffect.bin decodes
# to "Snow.chx\r\nflower.chx"; Effect.pak flower.chx -> flower.mod (34 petal meshes f01..f36,
# 46 verts each) + flower.anm (150 keys / 4.97 s loop) + flower00.dds (same bytes as
# Map/flower00.dds).  Tools/prepare_flower_weather.py exports the animated glTF; L_Login attaches
# one SkeletalMeshActor to LoginSceneCamera and loops it (new-client placement: camera-attached
# weather layer; the protected client exe's attach logic is not readable).
WEATHER_FLOWER_STEM = "flower_weather"
WEATHER_FLOWER_GLTF = "Saved/FlowerWeather/gltf/flower_weather.gltf"
WEATHER_FLOWER_LABEL = "LoginWeatherFlower"
WEATHER_FLOWER_MIC = "/Game/Moxiang/M_LZ_103_PROP_FLOWER00"
# Relative offset from LoginSceneCamera (camera local axes: X forward, Y right, Z up): the flower.anm
# petal volume spans x -265..188, y -229..190, z -160..440 cm around the model origin; placed ahead
# of / slightly below the eye so the petals fall through the frame like reference 01.
WEATHER_FLOWER_RELATIVE = (500.0, 0.0, -120.0)
# LXJ-778: login bottom foreground layer = "石台沿带 + 花瓣地面" replicated from the static
# content of reference 01/02/04 (owner 2026-12-26 captures of the 2026 baseline client).
# Measured: the strip rows 786..823 + the bar rows are static across 01/02/04 (mean abs diff
# 0.5..0.8) while the falling petals move; the band + petal floor occlude the world scene
# everywhere except the gate-door cut-out (px 566..845, floor starts at row 786..791).  The
# visible floor is NOT the 103.hfl ground: fitting Tile_103_floor01 / Tile_58_00 at world scales
# 100..6400 cm gives pink correlation <= 0.36, and the reference has no 200 cm tiling period
# (our HFL ground material tiles floor01 every 200 cm -> ~100 px period).  2026 Map.pak is
# blocked and no matching asset exists in the readable fixed source -> new-client foreground
# layer replicated from the static reference pixels (D47/D48; prototype period, replace before
# release).  Tools/prepare_login_foreground.py writes:
#   Assets/UI/login_foreground/T_LoginForegroundRef.png  (1440x140 RGBA, rows 760..899, alpha =
#       per-column ledge top edge measured from the references; gap cols 566..845 from row 786;
#       rows 824..899 replicate row 823, they sit behind the 76 px login bar)
#   Saved/LoginForeground/gltf/login_foreground_quad.gltf  (camera-local quad, depth 800 cm =
#       beyond the weather-flower petal volume 235..688 cm so the falling petals draw in front)
# The quad is attached to LoginSceneCamera at relative (0,0,0), identity rotation, scale 1, and
# uses the masked Unlit prop master (BaseTex -> Emissive, OpacityMask = BaseTex.A) so the alpha
# cut-out lets the world scene show above the measured ledge edge.
LOGIN_FOREGROUND_GLTF = "Saved/LoginForeground/gltf/login_foreground_quad.gltf"
LOGIN_FOREGROUND_MESH = "SM_LZ_LOGIN_FOREGROUND_REF"
LOGIN_FOREGROUND_LABEL = "LoginForegroundBand"
LOGIN_FOREGROUND_TEXTURE_PNG = "Assets/UI/login_foreground/T_LoginForegroundRef.png"
LOGIN_FOREGROUND_TEXTURE = "T_LoginForegroundRef"
LOGIN_FOREGROUND_TEXTURE_SHA256 = "5969b1ab948694e6bc77cc9cfa49bdee1461d417196b6091a977833c44b8a079"
LOGIN_FOREGROUND_TEXTURE_STAMP = "Saved/LoginForeground/imported_texture_sha256.txt"
LOGIN_FOREGROUND_TEXTURE_SIZE = (1440, 140)
LOGIN_FOREGROUND_MIC = "/Game/Moxiang/M_LZ_LOGIN_FOREGROUND_REF"
LOGIN_FOREGROUND_RELATIVE = (0.0, 0.0, 0.0)
LOGIN_FOREGROUND_SCALE = (1.0, 1.0, 1.0)

if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import build_moxiang_map as bm  # noqa: E402 - import only; build() does not run on import
import prepare_103_props as props_data  # noqa: E402 - pure Python data side (glTF + plan)
import prepare_103_prop_anim as prop_anim  # noqa: E402 - LXJ-507 animated prop data side

FLOWER_PETAL_TEXTURES = {"flower00.tga"}
FLOWER_PETAL_MASTER = "M_LZ_103_PROP_UNLIT"
PROP_UNLIT_MASTER = FLOWER_PETAL_MASTER
PROP_UNLIT_MASKED_MASTER = "M_LZ_103_PROP_UNLIT_MASKED"


def log(text):
    unreal.log("[LingXuJie] CHARMAKE-SCENE: %s" % text)
    print(text)


def safe_set(obj, name, value):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception as error:  # noqa: BLE001
        log("  could not set %s: %s" % (name, error))
        return False


def apply_unlit_view_post_process(component):
    """LXJ-775/776: write the six pipeline-identity PostProcessSettings overrides on a view camera.

    Shared by L_Login (LoginSceneCamera) and L_CharSelect (SelectSceneCamera); ALXJCharMakePawn's
    camera applies the same six values in C++.  Returns the number of pairs written.
    """
    pp = component.get_editor_property("post_process_settings")
    for pp_name, pp_value in UNLIT_VIEW_PP_IDENTITY:
        pp.set_editor_property(pp_name, pp_value)
    component.set_editor_property("post_process_settings", pp)
    return len(UNLIT_VIEW_PP_IDENTITY) // 2


def spawn(cls, location=(0.0, 0.0, 0.0), pitch=0.0, yaw=0.0, roll=0.0, label=None):
    # Keyword arguments on purpose: unreal.Rotator's positional order is (roll, pitch, yaw).
    actor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).spawn_actor_from_class(
        cls, unreal.Vector(*location), unreal.Rotator(pitch=pitch, yaw=yaw, roll=roll))
    if actor is not None and label:
        actor.set_actor_label(label)
    return actor


def asset_path(name):
    return "/Game/Moxiang/%s" % name


def load_existing(name, kind):
    """An existing project asset of the requested kind, or None. Never creates or deletes."""
    path = asset_path(name)
    if not unreal.EditorAssetLibrary.does_asset_exist(path):
        return None
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if asset is not None and isinstance(asset, kind):
        return asset
    log("%-16s %s exists but is not a %s; ignoring" % (name, path, kind.__name__))
    return None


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
    mode = unreal.load_class(None, GAME_MODE_PATH)
    if mode is None:
        log("missing class %s" % GAME_MODE_PATH)
        return
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world is None:
        log("no editor world; cannot set the game mode")
        return
    world.get_world_settings().set_editor_property("default_game_mode", mode)
    log("default game mode -> %s" % mode.get_name())


def mesh_for(entry):
    name = entry["mesh"]
    if entry["slug"] in STALE_MESH_SLUGS:
        name = "SM_LZ_103_%s" % entry["slug"].upper()
        mesh = load_existing(name, unreal.StaticMesh)
        if mesh is not None:
            return mesh
        source = os.path.join(IMPORT_DIR, entry["obj"])
        if not os.path.exists(source):
            log("%-14s MISSING source %s" % (entry["slug"], source))
            return None
        mesh = bm.import_obj(source, name)
        log("%-14s imported fresh mesh %s (%s; legacy %s left alone)"
            % (entry["slug"], name, entry["obj"], entry["mesh"]))
        return mesh
    mesh = load_existing(name, unreal.StaticMesh)
    if mesh is not None:
        log("%-14s existing mesh %s" % (entry["slug"], name))
        return mesh
    source = os.path.join(IMPORT_DIR, entry["obj"])
    if not os.path.exists(source):
        log("%-14s MISSING source %s" % (entry["slug"], source))
        return None
    mesh = bm.import_obj(source, name)
    log("%-14s imported mesh %s (%s)" % (entry["slug"], name, entry["obj"]))
    return mesh


def normalize_object_path(value):
    text = str(value)
    if "." in text.rsplit("/", 1)[-1]:
        return text.rsplit(".", 1)[0]
    return text


def texture_import_source(texture):
    try:
        data = texture.get_editor_property("asset_import_data")
        if data is not None:
            return str(data.get_first_filename()).replace("\\", "/")
    except Exception:  # noqa: BLE001
        pass
    return ""


def material_uses_texture(material, texture):
    try:
        current = unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(
            material, "BaseTex")
    except Exception:  # noqa: BLE001
        return True
    if current is None:
        return False
    return normalize_object_path(current.get_path_name()) == normalize_object_path(texture.get_path_name())


def ensure_color_texture(texture, slug):
    """A blue-dominant sky image is auto-detected as a normal map by the importer; force colour.

    Measured on sky_creation00: T_LZ_103_SKY_CREATION00 came in as TC_NORMALMAP / srgb=False /
    TEXTUREGROUP_WORLD_NORMAL_MAP and rendered the sky plane green; the legacy TIF import had the
    same normal-map settings.  The material samples it as BaseTex, so it must be sRGB colour.
    """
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
        log("%-14s %s forced to colour texture settings (sRGB / TC_DEFAULT / TEXTUREGROUP_WORLD)"
            % (slug, texture.get_name()))
    return texture


def project_texture_source(slug):
    for folder in TEXTURE_DIRS:
        for extension in (".png", ".PNG"):
            candidate = os.path.join(folder, slug + extension)
            if os.path.exists(candidate):
                return candidate
    return None


def texture_asset_is_stale(name, source):
    """True when the project PNG is newer than the saved .uasset (first import or changed PNG)."""
    try:
        asset_file = os.path.join(ROOT, "Content", "Moxiang", name + ".uasset")
        return (not os.path.exists(asset_file)
                or os.stat(source).st_mtime > os.stat(asset_file).st_mtime)
    except OSError:
        return True


def reimport_texture_in_place(name, source):
    """Official AssetImportTask reimport (replace_existing) without deleting the asset.

    LXJ-741: bm.import_texture deletes + recreates; this keeps the UTexture2D identity so every
    MIC BaseTex override stays valid while the pixel data (now RGBA) is replaced.
    """
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", source)
    task.set_editor_property("destination_path", "/Game/Moxiang")
    task.set_editor_property("destination_name", name)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("replace_existing_settings", False)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as error:  # noqa: BLE001
        log("%-24s texture reimport failed: %s: %s" % (name, type(error).__name__, error))
        return None
    texture = load_existing(name, unreal.Texture2D)
    if texture is None:
        log("%-24s texture reimport produced no Texture2D" % name)
        return None
    # An RGB import may have flagged CompressionNoAlpha; the RGBA PNG needs the alpha channel.
    try:
        if texture.get_editor_property("compression_no_alpha"):
            texture.set_editor_property("compression_no_alpha", False)
            unreal.EditorAssetLibrary.save_loaded_asset(texture)
    except Exception as error:  # noqa: BLE001
        log("%-24s could not clear CompressionNoAlpha: %s" % (name, error))
    log("%-14s reimported %s <- %s (in place, replace_existing)" % (name, name, source))
    return texture


def texture_for_slug(slug):
    texture = load_existing(slug, unreal.Texture2D)
    project_source = project_texture_source(slug)
    if slug in ARCH_MASKED_SLUGS and project_source is not None:
        # LXJ-741: alpha-cutout group.  The fresh RGBA PNG lives in Assets/Moxiang/textures_png;
        # reimport in place whenever it is newer than the saved asset (keeps BaseTex valid).
        legacy = (texture is not None
                  and "moxiang-study/resources/" in texture_import_source(texture))
        target_name = ("T_LZ_103_%s" % slug.upper()) if legacy else slug
        asset = load_existing(target_name, unreal.Texture2D)
        if asset is None:
            asset = bm.import_texture(target_name, project_source)
            if asset is not None:
                log("%-14s imported fresh texture %s <- %s" % (slug, target_name, project_source))
        elif texture_asset_is_stale(target_name, project_source):
            asset = reimport_texture_in_place(target_name, project_source) or asset
        return ensure_color_texture(asset, slug)
    if texture is not None and "moxiang-study/resources/" not in texture_import_source(texture):
        return texture
    if texture is not None:
        # A legacy /Game/Moxiang/<slug> texture imported from the removed research resources/
        # directory (sky_creation00 renders green instead of the blue sky).  Prefer a fresh asset
        # imported from the project's PNG; the legacy asset is left untouched.
        fresh_name = "T_LZ_103_%s" % slug.upper()
        fresh = load_existing(fresh_name, unreal.Texture2D)
        if fresh is not None:
            return ensure_color_texture(fresh, slug)
        for folder in TEXTURE_DIRS:
            for extension in (".png", ".PNG"):
                source = os.path.join(folder, slug + extension)
                if not os.path.exists(source):
                    continue
                fresh = bm.import_texture(fresh_name, source)
                if fresh is not None:
                    log("%-14s imported fresh texture %s <- %s (legacy %s was from removed research resources)"
                        % (slug, fresh_name, source, slug))
                    return ensure_color_texture(fresh, slug)
        return texture
    for folder in TEXTURE_DIRS:
        for extension in (".png", ".PNG"):
            source = os.path.join(folder, slug + extension)
            if not os.path.exists(source):
                continue
            texture = bm.import_texture(slug, source)
            if texture is not None:
                log("%-14s imported texture %s <- %s" % (slug, slug, source))
                return texture
    log("%-14s no texture source (plain material fallback)" % slug)
    return None


def master_material(name, masked):
    material = load_existing(name, unreal.Material)
    if material is not None:
        return material
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path(name)):
        log("%-16s exists but is not a Material; leaving it alone" % name)
        return None
    # Existing masters are never rebuilt: deleting/recreating M_Moxiang_Building invalidates other
    # maps' material instances (the old builder's cache behaviour turned the JP city grey).
    return bm.make_building_master(name, masked)


def material_for(entry, texture, masters):
    name = entry["material"]
    material = load_existing(name, unreal.MaterialInstanceConstant)
    if material is not None:
        if texture is not None and not material_uses_texture(material, texture):
            unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(
                material, "BaseTex", texture)
            unreal.EditorAssetLibrary.save_loaded_asset(material)
            log("%-14s repointed MIC %s <- %s" % (entry["slug"], name, texture.get_name()))
        return material
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path(name)):
        log("%-16s exists but is not a MaterialInstanceConstant; leaving it alone" % name)
        return None
    master = masters["masked" if entry.get("masked") else "opaque"]
    if master is None or texture is None:
        return None
    material = bm.make_texture_instance(name, master, texture)
    log("%-14s created material instance %s <- %s" % (entry["slug"], name, texture.get_name()))
    return material


def plain_material():
    material = load_existing("M_LZ_103_Stone", unreal.Material)
    if material is None:
        material = bm.make_surface_material("M_LZ_103_Stone", (0.42, 0.40, 0.37), 0.9)
    ensure_nanite_usage(material, "M_LZ_103_Stone")
    return material


def ensure_nanite_usage(material, name):
    """A commandlet-created material does not get the editor's lazy usage flags; MapCheck warns."""
    if material is None:
        return
    try:
        if material.get_editor_property("used_with_nanite"):
            return
        material.set_editor_property("used_with_nanite", True)
        unreal.EditorAssetLibrary.save_loaded_asset(material)
        log("material %s: enabled Nanite usage" % name)
    except Exception as error:  # noqa: BLE001
        log("material %s: could not set Nanite usage: %s" % (name, error))


def ensure_skeletal_usage(material, name):
    """LXJ-524: the animated login props are SkeletalMeshActors; their MICs need the SkeletalMesh flag.

    A commandlet-created MIC does not get the editor's lazy usage flag (same gap as L065); without it
    the engine logs "missing usage flag SkeletalMesh! Default Material will be used in game" and the
    animated prop renders with the default material. Usage flags on a MaterialInstanceConstant are
    overrides (BasePropertyOverrides, UMaterialEditingLibrary::SetMaterialUsageOverride)."""
    if material is None:
        return
    try:
        if isinstance(material, unreal.Material):
            # A material asset stores usage on itself; SetMaterialUsageOverride only accepts a
            # MaterialInstanceConstant (passing a Material raises a nativize TypeError).
            if material.get_editor_property("used_with_skeletal_mesh"):
                return
            material.set_editor_property("used_with_skeletal_mesh", True)
            unreal.EditorAssetLibrary.save_loaded_asset(material)
            log("material %s: enabled SkeletalMesh usage" % name)
            return
        library = unreal.MaterialEditingLibrary
        usage = unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH
        if library.has_material_usage(material, usage):
            return
        library.set_material_usage_override(material, usage, True, True)
        unreal.EditorAssetLibrary.save_loaded_asset(material)
        log("material %s: enabled SkeletalMesh usage" % name)
    except Exception as error:  # noqa: BLE001
        log("material %s: could not set SkeletalMesh usage: %s" % (name, error))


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


def sync_arch_gain(material, mel):
    changed = False
    for expression in mel.get_material_expressions(material):
        if expression.get_class().get_name() == "MaterialExpressionScalarParameter" and \
                str(expression.get_editor_property("parameter_name")) == "Gain":
            if abs(float(expression.get_editor_property("default_value")) - ARCH_BAKED_GAIN) > 1e-4:
                expression.set_editor_property("default_value", float(ARCH_BAKED_GAIN))
                changed = True
    if changed:
        mel.recompile_material(material)
        unreal.EditorAssetLibrary.save_loaded_asset(material)
    return changed


def connect_arch_node(mel, source, source_out, target, target_in):
    if not mel.connect_material_expressions(source, source_out or "", target, target_in or ""):
        raise RuntimeError("arch baked graph connect failed: %s.%s -> %s.%s" % (
            source.get_name(), source_out or "(default)", target.get_name(), target_in or "(default)"))


def configure_baked_arch_material(material, mel, masked=False):
    """D3D8 fixed-function gamma-space modulate, as UE linear shader graph (LXJ-537/97 proven):

        display = saturate( pow(BaseTex, 1/2.2) * VertexColor.RGB * Gain )
        Emissive(linear) = pow(display, 2.2)

    LXJ-741: the masked variant is the same graph with Blend Mode = Masked and the texture's
    alpha (TextureSample A) wired to the Opacity Mask material property.
    """
    material.set_editor_property(
        "blend_mode", unreal.BlendMode.BLEND_MASKED if masked else unreal.BlendMode.BLEND_OPAQUE)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", True)
    sample = mel.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, -1200, 0)
    sample.set_editor_property("parameter_name", "BaseTex")
    to_gamma = mel.create_material_expression(
        material, unreal.MaterialExpressionPower, -950, 0)
    to_gamma.set_editor_property("const_exponent", float(GAMMA_BYTE_EXPONENT))
    connect_arch_node(mel, sample, "RGB", to_gamma, "Base")
    vertex_color = mel.create_material_expression(
        material, unreal.MaterialExpressionVertexColor, -1200, 220)
    color_mask = mel.create_material_expression(
        material, unreal.MaterialExpressionComponentMask, -1000, 220)
    color_mask.set_editor_property("r", True)
    color_mask.set_editor_property("g", True)
    color_mask.set_editor_property("b", True)
    color_mask.set_editor_property("a", False)
    connect_arch_node(mel, vertex_color, "", color_mask, "")
    tex_mul = mel.create_material_expression(
        material, unreal.MaterialExpressionMultiply, -700, 100)
    connect_arch_node(mel, to_gamma, "", tex_mul, "A")
    connect_arch_node(mel, color_mask, "", tex_mul, "B")
    scalar = mel.create_material_expression(
        material, unreal.MaterialExpressionScalarParameter, -700, 360)
    scalar.set_editor_property("parameter_name", "Gain")
    scalar.set_editor_property("default_value", float(ARCH_BAKED_GAIN))
    scaled = mel.create_material_expression(
        material, unreal.MaterialExpressionMultiply, -500, 220)
    connect_arch_node(mel, tex_mul, "", scaled, "A")
    connect_arch_node(mel, scalar, "", scaled, "B")
    saturated = mel.create_material_expression(
        material, unreal.MaterialExpressionSaturate, -350, 220)
    connect_arch_node(mel, scaled, "", saturated, "")
    to_linear = mel.create_material_expression(
        material, unreal.MaterialExpressionPower, -200, 220)
    to_linear.set_editor_property("const_exponent", float(LINEAR_DISPLAY_EXPONENT))
    connect_arch_node(mel, saturated, "", to_linear, "Base")
    if not mel.connect_material_property(
            to_linear, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError("connect failed: gamma emissive -> MP_EMISSIVE_COLOR")
    if masked:
        material.set_editor_property("opacity_mask_clip_value", float(ARCH_OPACITY_MASK_CLIP))
        if not mel.connect_material_property(
                sample, "A", unreal.MaterialProperty.MP_OPACITY_MASK):
            raise RuntimeError("connect failed: BaseTex alpha -> MP_OPACITY_MASK")


def ensure_baked_arch_material(name=None, masked=False):
    """103 arch master (LXJ-568): Unlit two-sided gamma-space BaseTex * VertexColor * Gain.

    LXJ-741: also builds the Masked sibling (`M_LZ_103C_ARCH_BakedMasked`) for the three
    alpha-cutout groups; the opaque master is untouched for the other 17.
    """
    mel = unreal.MaterialEditingLibrary
    if name is None:
        name = ARCH_BAKED_MASKED_MASTER if masked else ARCH_BAKED_MASTER
    path = asset_path(name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        existing = unreal.EditorAssetLibrary.load_asset(path)
        if not isinstance(existing, unreal.Material):
            log("%s exists but is not a Material; leaving it alone" % name)
            return None
        blend_ok = (existing.get_editor_property("blend_mode")
                    == (unreal.BlendMode.BLEND_MASKED if masked else unreal.BlendMode.BLEND_OPAQUE))
        if is_gamma_emissive_graph(existing, mel) and blend_ok:
            if sync_arch_gain(existing, mel):
                log("%s: Gain default updated to %.2f" % (name, ARCH_BAKED_GAIN))
            return existing
        clear_material_expressions(existing, mel)
        configure_baked_arch_material(existing, mel, masked)
        mel.layout_material_expressions(existing)
        mel.recompile_material(existing)
        unreal.EditorAssetLibrary.save_loaded_asset(existing)
        log("rebuilt baked arch master %s with gamma-space graph" % name)
        return existing
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, "/Game/Moxiang", unreal.Material, unreal.MaterialFactoryNew())
    if material is None:
        log("could not create %s" % name)
        return None
    configure_baked_arch_material(material, mel, masked)
    mel.layout_material_expressions(material)
    mel.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("created baked arch master %s (Unlit two-sided, gamma-space BaseTex^(1/2.2) * "
        "VertexColor.RGB * Gain %.2f -> saturate -> ^2.2%s)" % (
            name, ARCH_BAKED_GAIN,
            ", Blend Masked + OpacityMask=A, clip %.2f" % ARCH_OPACITY_MASK_CLIP if masked else ""))
    return material


def import_baked_arch_mesh(slug):
    """Import one 103.vcl-coloured arch glTF through the official Interchange glTF pipeline."""
    name = ARCH_BAKED_MESH_PREFIX + slug.upper()
    existing = load_existing(name, unreal.StaticMesh)
    if existing is not None:
        return existing
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path(name)):
        log("%-24s exists but is not a StaticMesh; leaving it alone" % name)
        return None
    source = os.path.join(ARCH_GLTF_DIR, "%s.gltf" % slug)
    if not os.path.exists(source):
        log("%-24s MISSING coloured arch glTF %s (run py Tools/prepare_creation_scene103_arch.py)"
            % (name, source))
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
    mesh = unreal.EditorAssetLibrary.load_asset(asset_path(name))
    if mesh is None or not isinstance(mesh, unreal.StaticMesh):
        log("%-24s arch glTF import produced no StaticMesh" % name)
        return None
    log("%-24s imported coloured arch glTF <- %s" % (name, source))
    return mesh


def baked_arch_material_for(entry, texture, master, masked_master=None):
    slug = entry["slug"]
    name = ARCH_BAKED_MAT_PREFIX + slug.upper()
    wanted_master = masked_master if slug in ARCH_MASKED_SLUGS else master
    material = load_existing(name, unreal.MaterialInstanceConstant)
    if material is not None:
        # LXJ-741: existing MICs were all parented to the opaque master.  Move the alpha-cutout
        # groups to the Masked master (keeps the BaseTex override, which shares the parameter
        # name) and re-assert BaseTex so a stale texture pointer can never survive a reimport.
        changed = False
        current_parent = material.get_editor_property("parent")
        if wanted_master is not None and (
                current_parent is None
                or normalize_object_path(current_parent.get_path_name())
                != normalize_object_path(wanted_master.get_path_name())):
            unreal.MaterialEditingLibrary.set_material_instance_parent(material, wanted_master)
            changed = True
        if texture is not None and not material_uses_texture(material, texture):
            unreal.MaterialEditingLibrary.set_material_instance_texture_parameter_value(
                material, "BaseTex", texture)
            changed = True
        if changed:
            unreal.MaterialEditingLibrary.update_material_instance(material)
            unreal.EditorAssetLibrary.save_loaded_asset(material)
            log("%-14s MIC %s synced -> parent %s texture %s" % (
                slug, name,
                wanted_master.get_name() if wanted_master is not None else "none",
                texture.get_name() if texture is not None else "none"))
        return material
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path(name)):
        log("%-24s exists but is not a MaterialInstanceConstant; leaving it alone" % name)
        return None
    if wanted_master is None or texture is None:
        return None
    material = bm.make_texture_instance(name, wanted_master, texture)
    if material is not None:
        log("%-14s created baked MIC %s <- %s" % (slug, name, texture.get_name()))
    return material


def build_arch():
    groups = [group for group in bm.load_city_manifest(os.path.join(IMPORT_DIR, "%s_arch.json" % MAP))
              if group.get("slug") in ARCH_CLUSTER]
    if len(groups) != len(ARCH_CLUSTER):
        log("manifest has %d of the %d 103 arch groups" % (len(groups), len(ARCH_CLUSTER)))
    if not os.path.exists(ARCH_COLORS_JSON):
        log("MISSING %s (run py Tools/prepare_creation_scene103_arch.py)" % ARCH_COLORS_JSON)
        return 0
    colors = json.load(open(ARCH_COLORS_JSON, encoding="utf-8"))
    colored_by_slug = {g["slug"]: g for g in colors.get("groups", [])}
    if len(colored_by_slug) != len(ARCH_CLUSTER):
        log("103_arch_colors.json has %d groups, expected %d" % (
            len(colored_by_slug), len(ARCH_CLUSTER)))
        return 0
    master = ensure_baked_arch_material()
    if master is None:
        log("missing baked arch master %s" % ARCH_BAKED_MASTER)
        return 0
    masked_master = ensure_baked_arch_material(masked=True)
    if masked_master is None:
        log("missing baked arch masked master %s" % ARCH_BAKED_MASKED_MASTER)
        return 0
    placed = 0
    textured = 0
    for entry in groups:
        slug = entry["slug"]
        mesh = import_baked_arch_mesh(slug)
        if mesh is None:
            log("%-14s missing/failed coloured arch mesh" % slug)
            continue
        texture = texture_for_slug(slug)
        material = baked_arch_material_for(entry, texture, master, masked_master)
        if material is not None:
            textured += 1
        actor = bm.place(mesh, material, entry["label"], quiet=True)
        if actor is not None:
            placed += 1
        # LXJ-746: no sky stretch.  The extracted sky quad keeps its source transform (x 15549.3..
        # 22394.6, y -7846.9, z -199.5..4418.8); the old X*1.25 + offset -4743 was a new-client
        # edit of extracted geometry made to hide the quad's edges behind a fitted FOV 70 camera.
        try:
            tris = int(mesh.get_num_triangles(0))
        except Exception:  # noqa: BLE001
            tris = -1
        log("%-14s placed=%s mesh=%s tris=%s/%s material=%s texture=%s" % (
            slug, actor is not None, ARCH_BAKED_MESH_PREFIX + slug.upper(), tris,
            colored_by_slug[slug]["triangles"],
            material.get_name() if material is not None else "none",
            texture.get_name() if texture is not None else "none"))
    log("arch: %d of %d 103 group(s) placed (%d textured; %s, VCL colour)" % (
        placed, len(groups), textured, ARCH_BAKED_MASTER))
    return placed


def make_gltf_override():
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    pipeline.set_editor_property("pipeline_display_name", "LingXuJie 103 prop static mesh no materials")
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


def normalize_object_path(path):
    text = str(path)
    if "." in text.rsplit("/", 1)[-1]:
        return text.rsplit(".", 1)[0]
    return text


def mesh_slots(mesh):
    rows = []
    for slot in mesh.get_editor_property("static_materials"):
        name = str(slot.get_editor_property("material_slot_name"))
        material = slot.get_editor_property("material_interface")
        rows.append((name, normalize_object_path(material.get_path_name()) if material else None))
    return rows


def prop_material_for(asset_entry, masters):
    # LXJ-746: fixed source 103.map has no light record (GX_LIGHT 0), the prop .mod files carry no
    # lightmap/vertex-colour data, flower00.dds is DXT1 with no alpha and the 2025 FILTER material
    # (fTransparency=0) degrades to opaque.  Every 103 prop MIC therefore shows the extracted
    # texture unlit, through the new-client Unlit masters (never through the shared lit
    # M_Moxiang_Building masters, which are left untouched).
    name = asset_entry["name"]
    masked = bool(asset_entry.get("masked"))
    wanted_master = masters["unlit_masked" if masked else "unlit"]
    material = load_existing(name, unreal.MaterialInstanceConstant)
    if material is not None:
        if wanted_master is not None and material.get_editor_property("parent") != wanted_master:
            unreal.MaterialEditingLibrary.set_material_instance_parent(material, wanted_master)
            unreal.MaterialEditingLibrary.update_material_instance(material)
            unreal.EditorAssetLibrary.save_loaded_asset(material)
            log("%-30s reparented MIC <- %s" % (name, wanted_master.get_name()))
        ensure_skeletal_usage(material, name)
        return material, False
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path(name)):
        log("%-30s exists but is not a MaterialInstanceConstant; leaving it alone" % name)
        return None, False
    texture = unreal.EditorAssetLibrary.load_asset(asset_entry["texture_asset"])
    if texture is None or not isinstance(texture, unreal.Texture2D):
        log("%-30s MISSING texture %s" % (name, asset_entry["texture_asset"]))
        return None, False
    master = wanted_master
    if master is None:
        return None, False
    material = bm.make_texture_instance(name, master, texture)
    if material is not None:
        ensure_skeletal_usage(material, name)
        log("%-30s created MIC <- %s%s" % (name, asset_entry["texture_asset"],
                                          " (unlit masked)" if masked else " (unlit)"))
    return material, True


def prop_unlit_master(masked=False):
    """New-client Unlit master for the fixed-source 103 prop textures (LXJ-746).

    Display = extracted BaseTex RGB straight to Emissive (MSM_UNLIT, two-sided).  The masked
    sibling uses Blend Mode Masked + OpacityMask = BaseTex.A with clip 0.5 (the same cut value as
    the 103 arch masked master).  The 2025 renderer's FILTER material with fTransparency=0
    degrades to opaque and flower00.dds is DXT1 with no alpha; no prop .mod carries lighting data.
    These materials only show the painted/textured colour; the shared lit masters
    M_Moxiang_Building / M_Moxiang_Building_Masked are never edited or replaced.
    """
    name = PROP_UNLIT_MASKED_MASTER if masked else PROP_UNLIT_MASTER
    material = load_existing(name, unreal.Material)
    if material is not None:
        ensure_skeletal_usage(material, name)
        return material
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path(name)):
        log("%-30s exists but is not a Material; leaving it alone" % name)
        return None
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(name, "/Game/Moxiang", unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        log("%-30s could not create prop unlit material" % name)
        return None
    library = unreal.MaterialEditingLibrary
    sample = library.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, -520, 0)
    sample.set_editor_property("parameter_name", "BaseTex")
    library.connect_material_property(
        sample, "RGB", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property(
        "blend_mode", unreal.BlendMode.BLEND_MASKED if masked else unreal.BlendMode.BLEND_OPAQUE)
    material.set_editor_property("two_sided", True)
    if masked:
        material.set_editor_property("opacity_mask_clip_value", 0.5)
        library.connect_material_property(
            sample, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    library.layout_material_expressions(material)
    library.recompile_material(material)
    ensure_skeletal_usage(material, name)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    log("%-30s created Unlit prop master%s" % (
        name, " (masked, clip 0.5, OpacityMask=A)" if masked else ""))
    return material


def flower_petal_master():
    """Kept name: the opaque 103 prop Unlit master (created by LXJ-797)."""
    return prop_unlit_master(False)


def import_prop_mesh(model):
    name = model["mesh_asset"].rsplit("/", 1)[-1]
    asset = model["mesh_asset"]
    existing = load_existing(name, unreal.StaticMesh)
    if existing is not None:
        return existing, False
    if unreal.EditorAssetLibrary.does_asset_exist(asset):
        log("%-30s exists but is not a StaticMesh; leaving it alone" % name)
        return None, False
    source = os.path.join(ROOT, model["gltf"])
    if not os.path.exists(source):
        log("%-30s MISSING glTF %s (run py Tools/prepare_103_props.py)" % (name, source))
        return None, False
    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = os.path.dirname(asset)
    task.destination_name = name
    task.automated = True
    task.save = True
    task.replace_existing = False
    task.replace_existing_settings = False
    task.set_editor_property("options", make_gltf_override())
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as error:  # noqa: BLE001
        log("%-30s glTF import failed: %s: %s" % (name, type(error).__name__, error))
        return None, False
    mesh = unreal.EditorAssetLibrary.load_asset(asset)
    if mesh is None or not isinstance(mesh, unreal.StaticMesh):
        log("%-30s glTF import produced no StaticMesh" % name)
        return None, False
    log("%-30s imported mesh <- %s" % (name, model["gltf"]))
    return mesh, True


def bind_prop_slots(model, mesh):
    by_name = {}
    for entry in model["materials"]:
        by_name[entry["slot_name"]] = entry["mic_asset"]
        by_name[entry["slot_name"].lower()] = entry["mic_asset"]
    changed = 0
    for index, (slot_name, current) in enumerate(mesh_slots(mesh)):
        mic_path = by_name.get(slot_name) or by_name.get(slot_name.lower())
        if mic_path is None:
            continue
        mic = unreal.EditorAssetLibrary.load_asset(mic_path)
        if mic is None:
            continue
        if current != normalize_object_path(mic_path):
            mesh.set_material(index, mic)
            changed += 1
    if changed:
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    problems = []
    for index, (slot_name, current) in enumerate(mesh_slots(mesh)):
        mic_path = by_name.get(slot_name) or by_name.get(slot_name.lower())
        if mic_path is None or current != normalize_object_path(mic_path):
            problems.append("%s slot %d %r not bound (slot=%s -> %s planned=%s)" % (
                model["name"], index, slot_name, current, mic_path))
    if not mesh_slots(mesh):
        problems.append("%s has no material slots" % model["name"])
    return changed, problems


def anim_asset_paths(stem):
    """Interchange glTF layout measured by the LXJ-507 pilot: <root>/<stem>/<stem>/SkeletalMeshes/."""
    name = ANIM_MESH_PREFIX + stem.upper()
    folder = "%s/%s/%s/SkeletalMeshes" % (ANIM_ROOT, stem, stem)
    return ("%s/%s.%s" % (folder, name, name),
            "%s/%s_Anim.%s_Anim" % (folder, name, name))


def anim_assets_in_folder(stem):
    folder = "%s/%s" % (ANIM_ROOT, stem)
    mesh = anim_asset = None
    for path in unreal.EditorAssetLibrary.list_assets(folder, recursive=True, include_folder=False):
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(asset, unreal.SkeletalMesh) and mesh is None:
            mesh = asset
        elif isinstance(asset, unreal.AnimSequence) and anim_asset is None:
            anim_asset = asset
    return mesh, anim_asset


def import_anim_prop(model):
    """Import one animated prop glTF through Interchange; existing assets are reused, never rebuilt."""
    stem = model["name"]
    mesh_path, anim_path = anim_asset_paths(stem)
    mesh = unreal.EditorAssetLibrary.load_asset(mesh_path) if \
        unreal.EditorAssetLibrary.does_asset_exist(mesh_path) else None
    anim_asset = unreal.EditorAssetLibrary.load_asset(anim_path) if \
        unreal.EditorAssetLibrary.does_asset_exist(anim_path) else None
    if isinstance(mesh, unreal.SkeletalMesh) and isinstance(anim_asset, unreal.AnimSequence):
        return mesh, anim_asset, False
    if unreal.EditorAssetLibrary.does_asset_exist(mesh_path):
        log("%-16s %s exists but is not the expected SkeletalMesh; leaving it alone" % (stem, mesh_path))
        return None, None, False
    source = os.path.join(ROOT, model["gltf"])
    if not os.path.exists(source):
        log("%-16s MISSING glTF %s (run py Tools/prepare_103_prop_anim.py)" % (stem, source))
        return None, None, False
    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = "%s/%s" % (ANIM_ROOT, stem)
    task.destination_name = ANIM_MESH_PREFIX + stem.upper()
    task.automated = True
    task.save = True
    task.replace_existing = False
    task.replace_existing_settings = False
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as error:  # noqa: BLE001
        log("%-16s animated glTF import failed: %s: %s" % (stem, type(error).__name__, error))
        return None, None, False
    try:
        unreal.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(
            ["%s/%s" % (ANIM_ROOT, stem)], True, False)
    except Exception:  # noqa: BLE001 - the scan is a convenience
        pass
    mesh = unreal.EditorAssetLibrary.load_asset(mesh_path) if \
        unreal.EditorAssetLibrary.does_asset_exist(mesh_path) else None
    anim_asset = unreal.EditorAssetLibrary.load_asset(anim_path) if \
        unreal.EditorAssetLibrary.does_asset_exist(anim_path) else None
    if not isinstance(mesh, unreal.SkeletalMesh) or not isinstance(anim_asset, unreal.AnimSequence):
        mesh, anim_asset = anim_assets_in_folder(stem)
    if not isinstance(mesh, unreal.SkeletalMesh) or not isinstance(anim_asset, unreal.AnimSequence):
        log("%-16s animated glTF import produced mesh=%s anim=%s" % (
            stem, mesh, anim_asset))
        return None, None, False
    log("%-16s imported animated mesh <- %s" % (stem, model["gltf"]))
    return mesh, anim_asset, True


def bind_anim_slots(model, mesh):
    """Point the skeletal mesh's material slots at the projected M_LZ_103_PROP_* MICs."""
    by_name = {}
    for entry in model["materials"]:
        by_name[entry["slot_name"].lower()] = normalize_object_path(entry["mic_asset"])
    changed = 0
    rebuilt = []
    for slot in mesh.get_editor_property("materials"):
        slot_name = str(slot.get_editor_property("material_slot_name"))
        current = slot.get_editor_property("material_interface")
        current_path = normalize_object_path(current.get_path_name()) if current else None
        planned = by_name.get(slot_name.lower())
        mic = unreal.EditorAssetLibrary.load_asset(planned) if planned else None
        item = unreal.SkeletalMaterial()
        item.set_editor_property("material_slot_name", slot_name)
        if mic is not None and current_path != planned:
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
        problems.append("%s has no material slots" % model["name"])
    for index, slot in enumerate(slots):
        slot_name = str(slot.get_editor_property("material_slot_name"))
        current = slot.get_editor_property("material_interface")
        current_path = normalize_object_path(current.get_path_name()) if current else "none"
        planned = by_name.get(slot_name.lower())
        if planned is None or current_path != planned:
            problems.append("%s slot %d %r -> %s (planned %s)" % (
                model["name"], index, slot_name, current_path, planned))
    return changed, problems


def build_login_weather(camera_actor):
    """LXJ-774: SkeletalMeshActor playing the flower.chx weather effect, attached to the login camera."""
    if camera_actor is None:
        log("login weather: no camera actor")
        return None
    mesh, anim_asset, _created = import_anim_prop(
        {"name": WEATHER_FLOWER_STEM, "gltf": WEATHER_FLOWER_GLTF})
    if mesh is None or anim_asset is None:
        log("login weather: flower weather mesh/anim missing (run py Tools/prepare_flower_weather.py)")
        return None
    mic = unreal.EditorAssetLibrary.load_asset(WEATHER_FLOWER_MIC) if \
        unreal.EditorAssetLibrary.does_asset_exist(WEATHER_FLOWER_MIC) else None
    if mic is None:
        log("login weather: missing flower MIC %s" % WEATHER_FLOWER_MIC)
        return None
    slots = mesh.get_editor_property("materials")
    rebuilt = []
    changed = False
    for slot in slots:
        item = unreal.SkeletalMaterial()
        item.set_editor_property("material_slot_name", slot.get_editor_property("material_slot_name"))
        current = slot.get_editor_property("material_interface")
        if current is None or current.get_path_name() != mic.get_path_name():
            item.set_editor_property("material_interface", mic)
            changed = True
        else:
            item.set_editor_property("material_interface", current)
        rebuilt.append(item)
    if changed:
        mesh.set_editor_property("materials", rebuilt)
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor, failure = place_animated_prop(subsystem, {
        "label": WEATHER_FLOWER_LABEL, "location": (0.0, 0.0, 0.0),
        "rotation": (0.0, 0.0, 0.0), "scale": (1.0, 1.0, 1.0), "cast_shadow": False},
        mesh, anim_asset)
    if actor is None:
        log("login weather: spawn failed %s" % failure)
        return None
    actor.attach_to_actor(
        camera_actor, "", unreal.AttachmentRule.KEEP_RELATIVE,
        unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_WORLD, False)
    actor.set_actor_relative_location(unreal.Vector(*WEATHER_FLOWER_RELATIVE), False, False)
    actor.set_actor_relative_rotation(unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0), False, False)
    log("login weather: %s attached to %s anim=%s length=%.3fs slots=%d changed=%d looping=True" % (
        WEATHER_FLOWER_LABEL, camera_actor.get_actor_label(), anim_asset.get_name(),
        anim_asset.get_editor_property("sequence_length"), len(slots), 1 if changed else 0))
    return actor


def import_login_foreground_mesh():
    """LXJ-777: import the cut 58_event_wall01 strip glTF through the official Interchange path."""
    name = LOGIN_FOREGROUND_MESH
    existing = load_existing(name, unreal.StaticMesh)
    if existing is not None:
        return existing
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path(name)):
        log("%-24s exists but is not a StaticMesh; leaving it alone" % name)
        return None
    source = os.path.join(ROOT, LOGIN_FOREGROUND_GLTF)
    if not os.path.exists(source):
        log("%-24s MISSING login foreground glTF %s (run py Tools/prepare_login_foreground.py)"
            % (name, source))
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
        log("%-24s login foreground glTF import failed: %s: %s" % (name, type(error).__name__, error))
        return None
    mesh = unreal.EditorAssetLibrary.load_asset(asset_path(name))
    if mesh is None or not isinstance(mesh, unreal.StaticMesh):
        log("%-24s login foreground glTF import produced no StaticMesh" % name)
        return None
    log("%-24s imported login foreground glTF <- %s" % (name, source))
    return mesh


def foreground_texture_state(texture):
    """Problems with the replicated foreground strip texture (LXJ-778), [] when as planned."""
    if not isinstance(texture, unreal.Texture2D):
        return ["not a Texture2D (%s)" % texture]
    problems = []
    size = (texture.blueprint_get_size_x(), texture.blueprint_get_size_y())
    if size != LOGIN_FOREGROUND_TEXTURE_SIZE:
        problems.append("size %sx%s != %dx%d" % (size[0], size[1],
                                                LOGIN_FOREGROUND_TEXTURE_SIZE[0], LOGIN_FOREGROUND_TEXTURE_SIZE[1]))
    try:
        if texture.get_editor_property("lod_group") != unreal.TextureGroup.TEXTUREGROUP_UI:
            problems.append("lod_group %s != TEXTUREGROUP_UI" % texture.get_editor_property("lod_group"))
        if texture.get_editor_property("mip_gen_settings") != unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS:
            problems.append("mip_gen_settings %s != TMGS_NO_MIPMAPS" % texture.get_editor_property("mip_gen_settings"))
        if texture.get_editor_property("compression_settings") != unreal.TextureCompressionSettings.TC_EDITOR_ICON:
            problems.append("compression_settings %s != TC_EDITOR_ICON" % texture.get_editor_property("compression_settings"))
        if not bool(texture.get_editor_property("srgb")):
            problems.append("srgb is False")
    except Exception as error:  # noqa: BLE001
        problems.append("property read failed: %s" % error)
    return problems


def ensure_login_foreground_texture():
    """Import Assets/UI/login_foreground/T_LoginForegroundRef.png (LXJ-778) into /Game/Moxiang."""
    name = LOGIN_FOREGROUND_TEXTURE
    path = asset_path(name)
    source = os.path.join(ROOT, LOGIN_FOREGROUND_TEXTURE_PNG)
    if not os.path.exists(source):
        log("%-24s MISSING foreground strip PNG %s (run py Tools/prepare_login_foreground.py)"
            % (name, source))
        return None
    digest = hashlib.sha256(open(source, "rb").read()).hexdigest()
    if digest != LOGIN_FOREGROUND_TEXTURE_SHA256:
        log("%-24s foreground strip PNG sha256 %s != %s (re-run py Tools/prepare_login_foreground.py)"
            % (name, digest, LOGIN_FOREGROUND_TEXTURE_SHA256))
        return None
    existing = (unreal.EditorAssetLibrary.load_asset(path)
                if unreal.EditorAssetLibrary.does_asset_exist(path) else None)
    stamp_path = os.path.join(ROOT, LOGIN_FOREGROUND_TEXTURE_STAMP)
    stamp = open(stamp_path, encoding="utf-8").read().strip() if os.path.exists(stamp_path) else ""
    if existing is not None and not foreground_texture_state(existing) and stamp == digest:
        return existing
    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = "/Game/Moxiang"
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = True
    factory = unreal.TextureFactory()
    try:
        factory.set_editor_property("srgb", True)
    except Exception as error:  # noqa: BLE001 - TextureFactory has no srgb property in 5.8.4
        log("foreground texture: factory srgb not set (%s)" % error)
    try:
        factory.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    except Exception as error:  # noqa: BLE001
        log("foreground texture: factory compression_settings not set (%s)" % error)
    task.factory = factory
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = unreal.EditorAssetLibrary.load_asset(path)
    if texture is None:
        log("%-24s foreground strip import produced no texture" % name)
        return None
    try:
        texture.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
        texture.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        texture.set_editor_property("srgb", True)
    except Exception as error:  # noqa: BLE001
        log("%-24s setting texture properties failed: %s" % (name, error))
    unreal.EditorAssetLibrary.save_loaded_asset(texture)
    try:
        os.makedirs(os.path.dirname(stamp_path), exist_ok=True)
        with open(stamp_path, "w", encoding="utf-8") as handle:
            handle.write(digest + "\n")
    except Exception as error:  # noqa: BLE001
        log("foreground texture: could not write stamp (%s)" % error)
    state = foreground_texture_state(texture)
    log("%-24s imported foreground strip PNG <- %s (%s)" % (name, LOGIN_FOREGROUND_TEXTURE_PNG,
                                                             "ok" if not state else "; ".join(state)))
    return texture


def ensure_login_foreground_mic(texture):
    """MIC of the masked Unlit prop master with BaseTex = the replicated foreground strip."""
    master = prop_unlit_master(masked=True)
    if master is None or texture is None:
        log("login foreground: missing masked unlit master or texture")
        return None
    name = LOGIN_FOREGROUND_MIC.rsplit("/", 1)[-1]
    return bm.make_texture_instance(name, master, texture)


def build_login_foreground(camera_actor):
    """LXJ-778: camera-attached foreground strip replicated from reference 01/02/04 (see constants)."""
    if camera_actor is None:
        log("login foreground: no camera actor")
        return None
    texture = ensure_login_foreground_texture()
    if texture is None:
        return None
    mic = ensure_login_foreground_mic(texture)
    if mic is None:
        log("login foreground: could not create MIC %s" % LOGIN_FOREGROUND_MIC)
        return None
    mesh = import_login_foreground_mesh()
    if mesh is None:
        log("login foreground: quad mesh missing (run py Tools/prepare_login_foreground.py)")
        return None
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = subsystem.spawn_actor_from_class(
        unreal.StaticMeshActor, unreal.Vector(0.0, 0.0, 0.0), unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0))
    if actor is None:
        log("login foreground: spawn failed")
        return None
    actor.set_actor_label(LOGIN_FOREGROUND_LABEL)
    component = actor.static_mesh_component
    try:
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
    except Exception as error:  # noqa: BLE001
        log("login foreground: set_mobility failed: %s" % error)
    component.set_static_mesh(mesh)
    component.set_material(0, mic)
    component.set_editor_property("cast_shadow", False)
    actor.attach_to_actor(
        camera_actor, "", unreal.AttachmentRule.KEEP_RELATIVE,
        unreal.AttachmentRule.KEEP_RELATIVE, unreal.AttachmentRule.KEEP_WORLD, False)
    actor.set_actor_relative_location(unreal.Vector(*LOGIN_FOREGROUND_RELATIVE), False, False)
    actor.set_actor_relative_rotation(unreal.Rotator(pitch=0.0, yaw=0.0, roll=0.0), False, False)
    actor.set_actor_relative_scale3d(unreal.Vector(*LOGIN_FOREGROUND_SCALE))
    log("login foreground: %s attached to %s mesh=%s tris=%s mic=%s tex=%s rel=%s scale=%s" % (
        LOGIN_FOREGROUND_LABEL, camera_actor.get_actor_label(), mesh.get_name(),
        mesh.get_num_triangles(0), mic.get_name(), texture.get_name(),
        LOGIN_FOREGROUND_RELATIVE, LOGIN_FOREGROUND_SCALE))
    return actor


def place_animated_prop(subsystem, row, mesh, anim_asset):
    """One animated login prop: SkeletalMeshActor with single-node looping animation saved in AnimationData."""
    location = unreal.Vector(*row["location"])
    rotation = unreal.Rotator(pitch=row["rotation"][1], yaw=row["rotation"][2], roll=row["rotation"][0])
    actor = subsystem.spawn_actor_from_class(unreal.SkeletalMeshActor, location, rotation)
    if actor is None:
        return None, "spawn failed %s" % row["label"]
    actor.set_actor_label(row["label"])
    component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    if component is None:
        return None, "no SkeletalMeshComponent %s" % row["label"]
    component.set_skeletal_mesh_asset(mesh)
    component.set_editor_property("cast_shadow", bool(row["cast_shadow"]))
    component.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    # FSingleAnimationPlayData is the part that serializes with the actor (SkeletalMeshComponent.h:
    # transient Play/SetAnimation state is lost on load; AnimationData is applied by Initialize()).
    data = component.get_editor_property("animation_data")
    data.set_editor_property("anim_to_play", anim_asset)
    data.set_editor_property("saved_looping", True)
    data.set_editor_property("saved_playing", True)
    data.set_editor_property("saved_position", 0.0)
    data.set_editor_property("saved_play_rate", 1.0)
    component.set_editor_property("animation_data", data)
    component.set_animation(anim_asset)
    component.play(True)
    actor.set_actor_scale3d(unreal.Vector(*row["scale"]))
    return actor, None


def build_props():
    plan, gltf_files = props_data.build_plan()
    props_data.write_plan(plan, gltf_files)
    anim_plan, anim_files = prop_anim.build_plan()
    prop_anim.write_plan(anim_plan, anim_files)
    animated_models = set(anim_plan["animated_models"])
    static_models = {m["name"]: m for m in plan["models"]}
    masters = {
        "unlit": prop_unlit_master(False),
        "unlit_masked": prop_unlit_master(True),
    }
    mic_by_name = {}
    created_mics = 0
    for entry in plan["material_assets"]:
        material, created = prop_material_for(entry, masters)
        if material is not None:
            mic_by_name[entry["name"]] = material
            created_mics += 1 if created else 0
    meshes = {}
    created_meshes = 0
    slot_problems = []
    for model in plan["models"]:
        if model["name"] in animated_models:
            continue
        mesh, created = import_prop_mesh(model)
        if mesh is None:
            continue
        created_meshes += 1 if created else 0
        changed, problems = bind_prop_slots(model, mesh)
        slot_problems.extend(problems)
        meshes[model["name"]] = mesh
        log("%-16s static mesh=%s slots=%d changed=%d problems=%d" % (
            model["name"], mesh.get_name(), len(mesh_slots(mesh)), changed, len(problems)))
    anim_meshes = {}
    created_anims = 0
    for model in anim_plan["models"]:
        mesh, anim_asset, created = import_anim_prop(model)
        if mesh is None or anim_asset is None:
            slot_problems.append("%s animated mesh/animation missing" % model["name"])
            continue
        created_anims += 1 if created else 0
        changed, problems = bind_anim_slots(static_models[model["name"]], mesh)
        slot_problems.extend(problems)
        anim_meshes[model["name"]] = (mesh, anim_asset)
        log("%-16s animated mesh=%s anim=%s length=%.4fs slots=%d changed=%d problems=%d" % (
            model["name"], mesh.get_name(), anim_asset.get_name(),
            anim_asset.get_editor_property("sequence_length"), len(mesh.get_editor_property("materials")),
            changed, len(problems)))
    placed = 0
    anim_placed = 0
    static_placed = 0
    failures = []
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for row in plan["placements"]:
        if row["model"] in animated_models:
            pair = anim_meshes.get(row["model"])
            if pair is None:
                failures.append("%s has no animated mesh" % row["label"])
                continue
            actor, failure = place_animated_prop(subsystem, row, pair[0], pair[1])
            if failure:
                failures.append(failure)
                continue
            placed += 1
            anim_placed += 1
            continue
        mesh = meshes.get(row["model"])
        if mesh is None:
            failures.append("%s has no mesh" % row["label"])
            continue
        location = unreal.Vector(*row["location"])
        rotation = unreal.Rotator(pitch=row["rotation"][1], yaw=row["rotation"][2], roll=row["rotation"][0])
        actor = subsystem.spawn_actor_from_class(unreal.StaticMeshActor, location, rotation)
        if actor is None:
            failures.append("spawn failed %s" % row["label"])
            continue
        actor.set_actor_label(row["label"])
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if component is None:
            failures.append("no StaticMeshComponent %s" % row["label"])
            continue
        component.set_static_mesh(mesh)
        component.set_editor_property("cast_shadow", bool(row["cast_shadow"]))
        actor.set_actor_scale3d(unreal.Vector(*row["scale"]))
        placed += 1
        static_placed += 1
    for entry in plan["material_assets"]:
        if entry["name"] not in mic_by_name:
            slot_problems.append("missing MIC %s" % entry["name"])
    log("props: %d of %d placed (anim=%d/%d static=%d/%d; %d static meshes, %d animated meshes, "
        "%d MICs, %d created meshes, %d created MICs, %d created anims, %d problems)" % (
            placed, len(plan["placements"]), anim_placed, anim_plan["animated"], static_placed,
            anim_plan["static"], len(meshes), len(anim_meshes), len(mic_by_name), created_meshes,
            created_mics, created_anims, len(slot_problems) + len(failures)))
    for item in (slot_problems + failures)[:16]:
        log("  PROP_PROBLEM: %s" % item)
    return placed, len(plan["placements"]), len(slot_problems) + len(failures), anim_placed, static_placed


def build_terrain():
    name = "SM_LZ_103_TERRAIN"
    mesh = load_existing(name, unreal.StaticMesh)
    if mesh is None:
        source = os.path.join(IMPORT_DIR, "%s_terrain.obj" % MAP)
        if not os.path.exists(source):
            log("terrain source missing: %s" % source)
            return None
        mesh = bm.import_obj(source, name)
        log("imported terrain mesh %s" % name)
    material = load_existing("M_LZ_103_GroundTile", unreal.Material)
    if material is None:
        material = load_existing("M_LZ_103_Ground", unreal.Material)
    if material is None:
        material = bm.make_surface_material("M_LZ_103_Ground", (0.21, 0.27, 0.14), 0.95)
    ensure_nanite_usage(material, "M_LZ_103_Ground")
    placed = bm.place(mesh, material, "MX_LZ_103_TERRAIN", quiet=True)
    log("terrain placed (material %s; 103 terrain is flat z=0)" % (
        material.get_name() if material is not None else "none"))
    return placed


# LXJ-787: daylight for the L_CharMake / L_CharSelect character lighting (the only lit objects in
# these scenes; the 103 arch, ground and props are Unlit).  The fixed source has no light record for
# 103 (103.map GX_LIGHT 0) and the original renderer's VL dynamic-object lighting is unknown; the
# earlier invented rig (Sun yaw 35 pitch -42 / 7.5 lux with shadow casting + blue SkyLight + fog)
# left the characters lit only by the blue sky capture inside the building (the unlit arch casts
# the sun shadow) -> dark and cold, ~0.35x the reference character brightness.  Reference 07/08
# character pixels are flat (p50 (144,98,65), p90 (233,201,161) ~= the KINRIN texture bytes p50
# (144,103,77) / p90 (219,180,160)), consistent with the fixed D3D8 client's baked/global lighting
# (no shadow maps).  The rig is therefore: Sun turned to face along the two scene cameras
# (yaw -67.2, pitch -10.5; select -68.33/-15.00, charmake -66.117/-5.912), no shadow casting, no
# atmosphere link (the sky capture stays dark -> no blue ambient), intensity calibrated to the
# reference character pixels (see the report numbers).
SUN_YAW = -67.2
SUN_PITCH = -10.5
SUN_INTENSITY = 6.0
SKY_INTENSITY = 1.25


def build_daylight(sun_yaw=35.0):
    """The project's daylight (yaw 35 for the creation/select shots; LXJ-554 login uses -55).

    LXJ-787: only the lit characters (creation preview, select seats) are affected - the 103 arch,
    ground tiles and props are all Unlit (fixed-source tex*vcl / BaseTex).  Reference 07/08 arch
    pixels equal tex*vcl with zero blue bias (agree ratio 0.998/0.996/1.004, bias -0.1/-0.2/0.0),
    while our HeightFog added +3..+5 blue to the arch (bias +0.0/+0.45/+3.06 after the raw-UV fix);
    fog density is therefore 0 (the actor stays: select_scene_check counts 4 daylight actors).
    """
    sun = spawn(unreal.DirectionalLight, (0.0, 0.0, 1200.0), pitch=SUN_PITCH, yaw=SUN_YAW, label="Sun")
    if sun is not None:
        component = sun.get_component_by_class(unreal.DirectionalLightComponent)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        safe_set(component, "intensity", SUN_INTENSITY)
        safe_set(component, "light_color", unreal.Color(r=255, g=243, b=230, a=255))
        safe_set(component, "atmosphere_sun_light", False)
        safe_set(component, "light_source_angle", 1.4)
        safe_set(component, "cast_shadows", False)

    sky = spawn(unreal.SkyLight, (0.0, 0.0, 400.0), label="SkyLight")
    if sky is not None:
        component = sky.get_component_by_class(unreal.SkyLightComponent)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        safe_set(component, "real_time_capture", True)
        safe_set(component, "intensity", SKY_INTENSITY)
        safe_set(component, "light_color", unreal.Color(r=165, g=190, b=235, a=255))

    spawn(unreal.SkyAtmosphere, (0.0, 0.0, 0.0), label="SkyAtmosphere")

    fog = spawn(unreal.ExponentialHeightFog, (0.0, 0.0, 0.0), label="HeightFog")
    if fog is not None:
        component = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
        safe_set(component, "fog_density", 0.0)
        safe_set(component, "fog_height_falloff", 0.05)
        safe_set(component, "fog_inscattering_luminance", unreal.LinearColor(0.55, 0.66, 0.85, 1.0))
    log("daylight: sun (yaw %.1f pitch %.1f, %.2f lux, no shadow, no atmosphere link) + sky atmosphere + "
        "sky light (%.2f) + fog (density 0, LXJ-787)" % (SUN_YAW, SUN_PITCH, SUN_INTENSITY, SKY_INTENSITY))


def find_actor(label):
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in subsystem.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def build_preview_standin():
    """The tagged actor ALXJCharMakeGameMode reads the spawn location from (the part spawn is C++)."""
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    existing = find_actor(PREVIEW_LABEL)
    if existing is not None:
        subsystem.destroy_actor(existing)
    mesh = unreal.EditorAssetLibrary.load_asset(PREVIEW_MESH)
    if mesh is None:
        log("preview mesh missing: %s" % PREVIEW_MESH)
        return None
    actor = subsystem.spawn_actor_from_class(
        unreal.SkeletalMeshActor,
        unreal.Vector(CHAR_SPOT[0], CHAR_SPOT[1], CHAR_GROUND_Z),
        unreal.Rotator(pitch=0.0, yaw=STANDIN_YAW, roll=MODEL_ROLL))
    if actor is None:
        log("could not spawn the preview stand-in")
        return None
    actor.set_actor_label(PREVIEW_LABEL)
    actor.set_editor_property("tags", [unreal.Name(PREVIEW_TAG)])
    component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    component.set_skeletal_mesh_asset(mesh)
    component.set_relative_scale3d(unreal.Vector(MODEL_SCALE, MODEL_SCALE, MODEL_SCALE))

    # Default sword stance, saved in AnimationData so it also plays when the level is reloaded.
    clip = unreal.EditorAssetLibrary.load_asset(PREVIEW_STANCE_CLIP)
    if clip is not None:
        component.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        data = component.get_editor_property("animation_data")
        data.set_editor_property("anim_to_play", clip)
        data.set_editor_property("saved_looping", True)
        data.set_editor_property("saved_playing", True)
        data.set_editor_property("saved_position", 0.0)
        data.set_editor_property("saved_play_rate", 1.0)
        component.set_editor_property("animation_data", data)
        component.set_animation(clip)
        component.play(True)
    else:
        log("preview stance clip missing: %s" % PREVIEW_STANCE_CLIP)

    # Drop the stand-in onto the floor by its own bounds (the actor carries the PIE spawn point,
    # and SpawnPreviewCharacter zeroes Z because the creation ground is flat z=0).
    stand_z = CHAR_GROUND_Z
    try:
        origin, extent = actor.get_actor_bounds(False)
        stand_z = CHAR_GROUND_Z - (origin.z - extent.z)
        log("preview stand-in bounds feet %.2f -> actor z %.2f" % (origin.z - extent.z, stand_z))
    except Exception as error:  # noqa: BLE001
        log("preview stand-in bounds unavailable: %s" % error)
    actor.set_actor_location(unreal.Vector(CHAR_SPOT[0], CHAR_SPOT[1], stand_z), False, True)

    # Same attachment as the PIE preview (LXJ-509/LXJ-517): SM_CreationWeaponSwordM under Bone_R, relative identity.
    # A separate StaticMeshActor is used because editor Python cannot register a new_object component;
    # it carries CreationEditorPreview so the game mode hides it in PIE (the PIE sword is a child
    # component of the spawned base, LXJ-509).
    sword_mesh = unreal.load_object(None, PREVIEW_SWORD)
    if sword_mesh is not None:
        try:
            sword_actor = subsystem.spawn_actor_from_class(
                unreal.StaticMeshActor,
                unreal.Vector(CHAR_SPOT[0], CHAR_SPOT[1], stand_z),
                unreal.Rotator(pitch=0.0, yaw=STANDIN_YAW, roll=MODEL_ROLL))
            if sword_actor is not None:
                sword_actor.set_actor_label(PREVIEW_SWORD_LABEL)
                sword_actor.set_editor_property("tags", [unreal.Name(PREVIEW_EXTRA_TAG)])
                sword_component = sword_actor.get_component_by_class(unreal.StaticMeshComponent)
                sword_component.set_static_mesh(sword_mesh)
                sword_component.set_editor_property("cast_shadow", True)
                # Spawned StaticMeshActor components default to Static mobility and refuse to attach
                # to a movable skeletal component (attach_to_component returned False; measured).
                sword_component.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
                attached = sword_component.attach_to_component(
                    component, "Bone_R",
                    unreal.AttachmentRule.KEEP_WORLD, unreal.AttachmentRule.KEEP_WORLD,
                    unreal.AttachmentRule.KEEP_WORLD, False)
                sword_component.set_relative_location(unreal.Vector(0.0, 0.0, 0.0), False, False)
                sword_component.set_relative_rotation(unreal.Rotator(0.0, 0.0, 0.0), False, False)
                sword_component.set_relative_scale3d(unreal.Vector(1.0, 1.0, 1.0))
                log("preview sword %s actor %s attached=%s socket=%s" % (
                    sword_mesh.get_name(), sword_actor.get_name(), attached,
                    sword_component.get_attach_socket_name()))
        except Exception as error:  # noqa: BLE001
            log("preview sword attach failed: %s: %s" % (type(error).__name__, error))
    else:
        log("preview sword mesh missing: %s" % PREVIEW_SWORD)

    # Hair/face followers (Leader Pose) so the editor stand-in shows the same default head as PIE;
    # they carry CreationEditorPreview, which the game mode hides during PIE.
    for follower_label, follower_mesh_path in ((PREVIEW_HAIR_LABEL, PREVIEW_HAIR_MESH),
                                               (PREVIEW_FACE_LABEL, PREVIEW_FACE_MESH)):
        existing_follower = find_actor(follower_label)
        if existing_follower is not None:
            subsystem.destroy_actor(existing_follower)
        try:
            follower_mesh = unreal.EditorAssetLibrary.load_asset(follower_mesh_path)
            if follower_mesh is None:
                log("preview follower mesh missing: %s" % follower_mesh_path)
                continue
            follower = subsystem.spawn_actor_from_class(
                unreal.SkeletalMeshActor,
                unreal.Vector(CHAR_SPOT[0], CHAR_SPOT[1], stand_z),
                unreal.Rotator(pitch=0.0, yaw=STANDIN_YAW, roll=MODEL_ROLL))
            if follower is None:
                log("could not spawn preview follower %s" % follower_label)
                continue
            follower.set_actor_label(follower_label)
            follower.set_editor_property("tags", [unreal.Name(PREVIEW_EXTRA_TAG)])
            follower_component = follower.get_component_by_class(unreal.SkeletalMeshComponent)
            follower_component.set_skeletal_mesh_asset(follower_mesh)
            follower_component.set_relative_scale3d(unreal.Vector(MODEL_SCALE, MODEL_SCALE, MODEL_SCALE))
            follower_component.set_leader_pose_component(component, True, False)
            log("preview follower %s mesh %s leader pose set" % (
                follower_label, follower_mesh.get_name()))
        except Exception as error:  # noqa: BLE001
            log("preview follower %s failed: %s: %s" % (follower_label, type(error).__name__, error))

    log("preview stand-in at (%.1f, %.1f, %.1f) mesh %s stance %s tag %s (the game mode hides it "
        "and spawns the part libraries)" % (CHAR_SPOT[0], CHAR_SPOT[1], stand_z,
                                            mesh.get_name(), clip.get_name() if clip else "none",
                                            PREVIEW_TAG))
    return actor


def look_at(eye, target):
    """A rotator that points from eye to target (UE: yaw about Z, pitch about Y, negative = down)."""
    delta = target - eye
    horizontal = (delta.x * delta.x + delta.y * delta.y) ** 0.5
    yaw = unreal.MathLibrary.atan2(delta.y, delta.x) * 180.0 / 3.141592653589793
    pitch = unreal.MathLibrary.atan2(delta.z, horizontal) * 180.0 / 3.141592653589793
    return unreal.Rotator(pitch=pitch, yaw=yaw, roll=0.0)


def set_camera(camera_eye=None, camera_target=None):
    """Editor viewport only: a creation-shot-like camera; PIE uses the pawn's authored fixed shot.

    Default = the LXJ-592 CharMake shot; the --select builder passes the unchanged select pair.
    """
    subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    eye = unreal.Vector(*(camera_eye or CHARMAKE_CAMERA_EYE))
    target = unreal.Vector(*(camera_target or CHARMAKE_CAMERA_TARGET))
    rotation = look_at(eye, target)
    try:
        subsystem.set_level_viewport_camera_info(eye, rotation)
        location, current = subsystem.get_level_viewport_camera_info()
        log("editor camera at %.0f, %.0f, %.0f yaw %.1f pitch %.1f" % (
            location.x, location.y, location.z, current.yaw, current.pitch))
    except Exception as error:  # noqa: BLE001 - a commandlet has no viewport; not a build failure
        log("editor camera not set: %s" % error)


def build_select_camera():
    """L_CharSelect PIE camera (LXJ-540): the creation-shot composition, because the select dialog
    docks bottom-right like the creation dialog and the client keeps the character in the inn hall.
    The select scene has no pawn; a CameraActor auto-activated for PLAYER0 is the view (the same
    mechanism the previous select scene used)."""
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    existing = find_actor(SELECT_CAMERA_LABEL)
    if existing is not None:
        subsystem.destroy_actor(existing)
    eye = unreal.Vector(*CAMERA_EYE)
    target = unreal.Vector(*CAMERA_TARGET)
    rotation = look_at(eye, target)
    actor = subsystem.spawn_actor_from_class(unreal.CameraActor, eye, rotation)
    if actor is None:
        log("select camera spawn failed")
        return None
    actor.set_actor_label(SELECT_CAMERA_LABEL)
    component = actor.get_component_by_class(unreal.CameraComponent)
    if component is not None:
        component.set_editor_property("field_of_view", SELECT_CAMERA_FOV)
        # LXJ-784: pin SELECT_CAMERA_FOV as a horizontal FOV (MaintainXFOV) so it does not depend
        # on the LocalPlayer default (BaseEngine.ini MaintainYFOV) or the 16:9 AspectRatio default;
        # same explicit switch as the login camera (LXJ-771/773).
        component.set_editor_property("override_aspect_ratio_axis_constraint", True)
        component.set_editor_property("aspect_ratio_axis_constraint",
                                      unreal.AspectRatioAxisConstraint.ASPECT_RATIO_MAINTAIN_XFOV)
        # LXJ-588: ACameraActor's constructor defaults bConstrainAspectRatio=true (16:9;
        # Engine/Source/Runtime/Engine/Private/Camera/CameraActor.cpp:27-28).  At 1440x900 that
        # letterboxes the view to 1440x810 (45 px top/bottom), and AddToPlayerScreen then lays the
        # UMG root out in that 810-high rectangle: the top-anchored dialog lands at y=45+90=135
        # instead of 90, and L_Login/L_CharSelect show black bars.  The fixed client fills the
        # client area; disable the constraint without changing eye/yaw/pitch/FOV.
        component.set_editor_property("constrain_aspect_ratio", False)
        # LXJ-776: same six pipeline-identity switches as the login camera (LXJ-775): the inn is
        # the same Unlit 103 artwork, so the default filmic curve + default bias x2 + bloom +
        # vignette would tint/lift it away from the fixed-source tex*vcl bytes.
        apply_unlit_view_post_process(component)
    ok = safe_set(actor, "auto_activate_for_player", unreal.AutoReceiveInput.PLAYER0)
    log("select camera %s at (%.1f, %.1f, %.1f) yaw %.2f pitch %.2f fov %.2f maintain_xfov auto_activate=%s" % (
        SELECT_CAMERA_LABEL, eye.x, eye.y, eye.z, rotation.yaw, rotation.pitch, SELECT_CAMERA_FOV,
        ok))
    return actor if ok else None


def build_login_camera():
    """L_Login camera (LXJ-771): 2026-baseline framing re-centred on the extracted 103 axis.

    No fixed-source camera record exists for 103.  LXJ-746 tried a geometry-derived camera; LXJ-771
    showed that camera cuts the Tiananlou (FOV semantics) and, once fixed, runs past the extracted
    terrain (y <= 0) and sky backdrop quad.  This camera uses the 2026-baseline reference capture
    measurement (LXJ-589 six-landmark solve) re-centred on x 18972 / yaw -90 (sky quad and main
    door centre), keeps the whole frame inside the restored sky quad and the camera inside the
    terrain.  LOGIN_CAMERA_FOV is the horizontal FOV (UE FieldOfView) and is pinned to the X-FOV
    axis constraint.  The camera's post-process only carries the LXJ-775 identity switches
    (LOGIN_CAMERA_PP_IDENTITY: tone curve / gamut / blue-correction / bloom / vignette off, so the
    Unlit fixed-source colours are displayed byte-for-byte); no colour fit override.
    """
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    existing = find_actor(LOGIN_CAMERA_LABEL)
    if existing is not None:
        subsystem.destroy_actor(existing)
    eye = unreal.Vector(*LOGIN_CAMERA_EYE)
    rotation = unreal.Rotator(pitch=LOGIN_CAMERA_PITCH, yaw=LOGIN_CAMERA_YAW, roll=0.0)
    actor = subsystem.spawn_actor_from_class(unreal.CameraActor, eye, rotation)
    if actor is None:
        log("login camera spawn failed")
        return None
    actor.set_actor_label(LOGIN_CAMERA_LABEL)
    component = actor.get_component_by_class(unreal.CameraComponent)
    if component is not None:
        # LXJ-771: LOGIN_CAMERA_FOV is the horizontal FOV (UE FieldOfView semantics).  Pin the
        # component to the X-FOV axis constraint explicitly so the value does not depend on the
        # LocalPlayer default (BaseEngine.ini MaintainYFOV) or the camera's 16:9 AspectRatio
        # default.
        component.set_editor_property("field_of_view", LOGIN_CAMERA_FOV)
        component.set_editor_property("override_aspect_ratio_axis_constraint", True)
        component.set_editor_property("aspect_ratio_axis_constraint",
                                      unreal.AspectRatioAxisConstraint.ASPECT_RATIO_MAINTAIN_XFOV)
        # LXJ-588: same ACameraActor 16:9 constraint as SelectSceneCamera; without this the
        # 1440x900 login screen is letterboxed to 1440x810 (45 px black bars) and its UMG root
        # is shifted down by 45 px.  Disable only the aspect constraint; camera stays fixed.
        component.set_editor_property("constrain_aspect_ratio", False)
        # LXJ-746: the LXJ-589 post-process calibration (-0.65 EV / 7600 K / saturation 1.15) was
        # fitted to owner screenshot 01 and is removed; the UE default CameraActor PP stays.
        # LXJ-775: instead of a colour fit, switch off the post-process effects the fixed D3D8
        # client never had (tone curve / gamut expansion / blue correction / bloom / vignette /
        # default +1 stop bias) so the Unlit fixed-source texture bytes reach the display 1:1.
        # See UNLIT_VIEW_PP_IDENTITY / apply_unlit_view_post_process.
        apply_unlit_view_post_process(component)
    ok = safe_set(actor, "auto_activate_for_player", unreal.AutoReceiveInput.PLAYER0)
    log("login camera %s at (%.0f, %.0f, %.0f) yaw %.1f pitch %.2f hfov %.2f maintain_xfov "
        "auto_activate=%s" % (
            LOGIN_CAMERA_LABEL, eye.x, eye.y, eye.z, LOGIN_CAMERA_YAW, LOGIN_CAMERA_PITCH,
            LOGIN_CAMERA_FOV, ok))
    return actor if ok else None


def pilot_colored_arch():
    """LXJ-568 pilot (<=12 assets, no level change) before the GUI-closed commandlet import."""
    master = ensure_baked_arch_material()
    log("PILOT master=%s" % (master.get_name() if master is not None else "none"))
    for slug in ("103_wall01", "103_light00"):
        mesh = import_baked_arch_mesh(slug)
        texture = texture_for_slug(slug)
        material = baked_arch_material_for({"slug": slug}, texture, master)
        if mesh is None:
            log("PILOT FAIL %s mesh none" % slug)
            continue
        try:
            has = bool(unreal.EditorStaticMeshLibrary.has_vertex_colors(mesh))
        except Exception as error:  # noqa: BLE001
            has = "ERR %r" % error
        log("PILOT %s mesh=%s has_vertex_colors=%s tris=%s material=%s" % (
            slug, mesh.get_name(), has, mesh.get_num_triangles(0),
            material.get_name() if material is not None else "none"))
    log("LXJ568_PILOT: DONE")


def main(argv):
    if "--pilot" in argv:
        pilot_colored_arch()
        return
    if "--reimport-arch" in argv:
        # LXJ-569 one-group pilot: replace only the SM_LZ_103C_<SLUG> asset (<=12 assets, in editor).
        index = argv.index("--reimport-arch")
        slug = argv[index + 1] if index + 1 < len(argv) else ""
        name = ARCH_BAKED_MESH_PREFIX + slug.upper()
        path = asset_path(name)
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            log("%s: deleting old asset before re-import" % name)
            unreal.EditorAssetLibrary.delete_asset(path)
        mesh = import_baked_arch_mesh(slug)
        log("LXJ569_REIMPORT_ARCH: %s %s mesh=%s" % (
            slug, "PASS" if mesh is not None else "FAIL",
            mesh.get_name() if mesh is not None else "none"))
        return
    levels = ensure_level()
    if "--check" in argv:
        actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
        log("%s holds %d actor(s)" % (LEVEL, len(actors)))
        return
    empty_level()
    ensure_game_mode()
    placed_terrain = build_terrain()
    placed_arch = build_arch()
    placed_props, total_props, prop_problems, anim_placed, static_placed = build_props()
    # LXJ-746: the fixed source has no light record for 103 (GX_LIGHT 0, no light actor in
    # 103.map); the login scene renders every extracted surface through Unlit materials, so it
    # gets no self-made sun/sky/fog.  L_CharMake and L_CharSelect keep their daylight.
    if not LOGIN_MODE:
        build_daylight(35.0)
    if SELECT_MODE:
        camera = build_select_camera()
        saved = levels.save_current_level()
        log("saved %s (saved=%s)" % (LEVEL, saved))
        try:
            bm.flush_cache()
        except Exception as error:  # noqa: BLE001
            log("import cache not saved: %s" % error)
        set_camera(CAMERA_EYE, CAMERA_TARGET)
        ok = (placed_arch == len(ARCH_CLUSTER) and placed_props == total_props
              and prop_problems == 0 and anim_placed == prop_anim.EXPECTED_ANIMATED
              and static_placed == prop_anim.EXPECTED_STATIC and placed_terrain is not None
              and camera is not None and saved)
        log("SELECT_SCENE_BUILD: %s (arch=%d/%d props=%d/%d anim=%d/%d static=%d/%d terrain=%s "
            "camera=%d saved=%s problems=%d)" % (
                "PASS" if ok else "FAIL", placed_arch, len(ARCH_CLUSTER), placed_props, total_props,
                anim_placed, prop_anim.EXPECTED_ANIMATED, static_placed, prop_anim.EXPECTED_STATIC,
                placed_terrain is not None, 1 if camera is not None else 0, saved, prop_problems))
        return
    if LOGIN_MODE:
        camera = build_login_camera()
        weather = build_login_weather(camera)
        foreground = build_login_foreground(camera)
        saved = levels.save_current_level()
        log("saved %s (saved=%s)" % (LEVEL, saved))
        try:
            bm.flush_cache()
        except Exception as error:  # noqa: BLE001
            log("import cache not saved: %s" % error)
        try:
            subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
            subsystem.set_level_viewport_camera_info(
                unreal.Vector(*LOGIN_CAMERA_EYE),
                unreal.Rotator(pitch=LOGIN_CAMERA_PITCH, yaw=LOGIN_CAMERA_YAW, roll=0.0))
            location, current = subsystem.get_level_viewport_camera_info()
            log("editor camera at %.0f, %.0f, %.0f yaw %.1f pitch %.1f" % (
                location.x, location.y, location.z, current.yaw, current.pitch))
        except Exception as error:  # noqa: BLE001 - a commandlet has no viewport; not a build failure
            log("editor camera not set: %s" % error)
        ok = (placed_arch == len(ARCH_CLUSTER) and placed_props == total_props
              and prop_problems == 0 and anim_placed == prop_anim.EXPECTED_ANIMATED
              and static_placed == prop_anim.EXPECTED_STATIC and placed_terrain is not None
              and camera is not None and weather is not None and foreground is not None and saved)
        log("LOGIN_SCENE_BUILD: %s (arch=%d/%d props=%d/%d anim=%d/%d static=%d/%d terrain=%s "
            "camera=%d weather=%d foreground=%d saved=%s problems=%d)" % (
                "PASS" if ok else "FAIL", placed_arch, len(ARCH_CLUSTER), placed_props, total_props,
                anim_placed, prop_anim.EXPECTED_ANIMATED, static_placed, prop_anim.EXPECTED_STATIC,
                placed_terrain is not None, 1 if camera is not None else 0,
                1 if weather is not None else 0, 1 if foreground is not None else 0,
                saved, prop_problems))
        return
    preview = build_preview_standin()
    saved = levels.save_current_level()
    log("saved %s (saved=%s)" % (LEVEL, saved))
    try:
        bm.flush_cache()
    except Exception as error:  # noqa: BLE001
        log("import cache not saved: %s" % error)
    set_camera()
    ok = (placed_arch == len(ARCH_CLUSTER) and placed_props == total_props and prop_problems == 0
          and anim_placed == prop_anim.EXPECTED_ANIMATED
          and static_placed == prop_anim.EXPECTED_STATIC and preview is not None)
    log("CHARMAKE_SCENE_BUILD: %s (arch=%d/%d props=%d/%d anim=%d/%d static=%d/%d terrain=%s "
        "preview=%s problems=%d)" % (
            "PASS" if ok else "FAIL", placed_arch, len(ARCH_CLUSTER), placed_props, total_props,
            anim_placed, prop_anim.EXPECTED_ANIMATED, static_placed, prop_anim.EXPECTED_STATIC,
            placed_terrain is not None, preview is not None, prop_problems))


try:
    main(sys.argv[1:])
except Exception as error:  # noqa: BLE001
    import traceback
    log("FATAL: %r" % error)
    log(traceback.format_exc())
