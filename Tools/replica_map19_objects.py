"""LXJ-760 map19_objects: 19 map GX_OBJECT .chr objects -> glTF -> UE StaticMeshes + MICs + 20 placements.

Fixed payload only (research extracted/Map/{hwalo01,19_water,b_grass_01}.{chr,mod,anm},
bandi.chr, bandi-light02.{mod,anm}, 19.map, 19.hfl) plus the LXJ-757 data ledgers
(Saved/ReplicaMap/19/map_objects.jsonl) and the LXJ-454 texture asset ledger.

All 20 GX_OBJECT rows of 19.map are .chr:
    hwalo01.chr x4   -> hwalo01.mod + hwalo01.anm (brazier okmunkwan_wharo01 + flame card pf00)
    19_water.chr x3  -> 19_water.mod + 19_water.anm (40 m water plane)
    b_grass_01.chr x1-> b_grass_01.mod + b_grass_01.anm (7 grass quads)
    bandi.chr x12    -> bandi-light02.mod + bandi-light02.anm (2 firefly quads)
The card converts the 4 MODs to glTF and places the 20 actors at their static bind pose; the
ANM animation tracks are decoded and recorded in the plan (anim_research).

LXJ-761 (map19_object_anim part 1/2) plays the ANM tracks through the official material path:
  * hwalo01 pf00 UV flipbook: the ANM frames 0..3 are the v HIGH half, 4..7 the v low half, 8..15
    repeat (30 fps) -> sheet_uv now uses row = (rows - 1 - row_fmod) / rows (was reversed).
  * 19_water (100 frames x 36 vertices, ANM.y - MOD.y in [-22.31, +19.21] cm, x/z == MOD) ->
    T_Map19_WaterWave 36x100 (R = (dz+32)/64*255, TC_HDR/no-mips/nearest) + master
    M_Map19_WaterWave (BaseTex/roughness/two-sided as M_Map19_Base + WPO z = R*64-32; the
    vertex index comes from TexCoord1.x, the frame from fmod(floor(Time*30), 100)).
  * bandi (2 quad blocks x 450 position keys, delta from frame 0 in [-462, +745] cm) ->
    T_Map19_BandiPathA 2x450 (R,G = dx 16-bit hi/lo; B,A = dz 16-bit hi/lo) + T_Map19_BandiPathB
    2x450 (R,G = dy hi/lo), v16 = (delta+1024)/2048*65535 -> master M_Map19_BandiPath (Base part
    as above + WPO: quad = TexCoord1.x, frame = fmod(floor(Time*30), 450), local delta
    (-dx, dz, dy) cm -> MaterialExpressionTransform Local->World).
  * MI_19_water -> M_Map19_WaterWave, MI_ban -> M_Map19_BandiPath (the other 3 MICs unchanged).
  * glTF TEXCOORD_1: b_grass_01 (u = quad*64 + {0 left, 63 right}, v = 1 top / 0 bottom),
    19_water (vertex index), bandi (quad index); hwalo01 has none.  Meshes are re-imported when
    the glTF sha changes (mesh_imports.json).

LXJ-762 (map19_object_anim_uv, part 2/2) plays the b_grass_01 UV sway:
  * b_grass_01 ANM 7 blocks x 80 UV keys @30 fps, MOD UV == frame 0, only the two TOP vertices
    move and only in u (du = ANM.u - frame 0 in [0, 0.05906], dv = 0, f79 == f0) ->
    T_Map19_GrassSway 448x80 (column = quad*64 + k, value = lerp(du_left, du_right, k/63);
    R = du / 0.0625 * 255, TC_HDR/no-mips/sRGB off/bilinear) + masked master M_Map19_GrassSway
    (clone of M_Map19_Masked: BaseTex -> BaseColor + OpacityMask, clip 200/255, roughness 0.8,
    two-sided; UV0 shifted by (du, 0): frame = fmod(floor(Time*30), 80); uv = ((TexCoord1.x +
    0.5)/448, (frame + 0.5)/80); du = R * 0.0625 * TexCoord1.y); MI_n_grass_001 / MI_n_grass_002
    re-parented to it.
  * Per-pixel the offset is du(TexCoord1.x) * TexCoord1.y (bilinear over the quad) while the
    client interpolates the corner UVs per triangle (interior difference
    (du_right - du_left) * x * y <= |du_right - du_left| / 4 <= 0.0075 UV on Plane05).

Placement rule (fixed client, GXObject.cpp SetPosition/ResetPosition):
  * APPLY_HFIELD (flags & 0x4) -> z = HFL(x, z); otherwise the row y is kept (GXOBJECT_CREATE_TYPE
    is parsed from hex in the client: 1000006 -> 0x1000006 = NOT_PICKABLE|APPLY_HFIELD|EFFECT;
    the research ledger stored the token as a decimal int, and 1000006 & 0x4 / & 0x2 is the same
    for both readings on every row in this map).
  * yaw = (180 - deg(angle)) % 360 (axis (0,1,0) on all 20 rows; MOD X mirror, row-vector S*R*T;
    same formula as the 17 map objects, LXJ-534/L114).
  * cast_shadow = not (flags & 0x2) (EFFECT -> EnableAsEffect -> DisableSendShadow).
Geometry: MOD vertices are already the model-space bind pose (the ANM frame-0 positions equal the
NODE_TM pivots for bandi; the b_grass_01 quads form the clump around the origin; the brazier base
sits at y=0), so NODE_TM is NOT applied and the base is NOT baked.  export_mod_gltf.parse cannot
read the billboard meshes (b_grass_01 / bandi: mesh_flag & 0xF0 == 0x30 has no normal block), so
replica_model_gltf.parse_mod does the MOD decode and the glTF is written here with the same
conventions as the accepted 17 exporter (export_mod_gltf.build_gltf): glTF = (-clientX, y, z) *
0.01, X-mirrored winding (a, c, b), per-group UV flip (TIF -> 1-v, TGA/DDS raw, LXJ-583/584),
materials keyed by dwMtlIndex (LXJ-582).  For the two models export_mod_gltf.parse can read
(hwalo01, 19_water) the builder is cross-checked against export_mod_gltf.build_gltf(bake_base=False).

Textures follow the fixed client texture identity (LXJ-482/483/486): a .tif material texture uses
only the __tif asset and is masked (TIF flag -> alpha test); a .tga texture uses dds > tga and is
opaque.  On all 17 map prop materials `opacity non-empty` and `diffuse .tif` coincide exactly;
for 19 b_grass_01 opacity is empty but diffuse is n_grass_001/002.tif, so the TIF rule is used.
skull_flame01.tga is the 4x2 / 30 fps flame sheet (hwalo01.anm's 16 UV keys repeat the same 8
cells as the 17 fire.anm) and binds to M_Map19_Fire (the accepted LXJ-471 M_Map17_Fire recipe:
Additive/Unlit/TwoSided, sheet_uv 4x2 30 fps, emissive 1.6, bottom 6% fade), not a MIC.

Pure Python (no editor):
    py Tools/replica_map19_objects.py --verify-inputs
    py Tools/replica_map19_objects.py --convert
    py Tools/replica_map19_objects.py --verify

Inside the editor (Saved/ReplicaMapObjects/19/command.json selects the mode):
    {"mode":"build-assets"}  5 MICs + M_Map19_Fire + 4 mesh imports + slot binding (10 assets <=12);
                             LXJ-761 adds 3 anim textures + 2 WPO masters + mesh re-import
    {"mode":"build"}         place the 20 MX_OBJ_* StaticMeshActors in L_ReplicaMap19
    {"mode":"verify"}        read assets + placements back, restore the previous level/camera
    {"mode":"rollback","yes":true}  remove the MX_OBJ_* actors (assets stay)
"""
import base64
import hashlib
import json
import math
import os
import re
import struct
import sys

try:
    import unreal
except ImportError:
    unreal = None

if unreal is not None:
    PROJECT = os.path.abspath(unreal.Paths.project_dir())
else:
    PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESEARCH_ROOT = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")
MAP_ID = "19"
DATA_ROOT = os.path.join(PROJECT, "Saved", "ReplicaMap", MAP_ID)
TEXTURE_ASSETS = os.path.join(PROJECT, "Saved", "ReplicaTexture", "assets.jsonl")
LOCAL_ROOT = os.path.join(PROJECT, "Saved", "ReplicaMapObjects", MAP_ID)
GLTF_DIR = os.path.join(LOCAL_ROOT, "gltf")
PLAN = os.path.join(LOCAL_ROOT, "objects_plan.json")
LEDGER = os.path.join(LOCAL_ROOT, "ledger.json")
CONVERSION = os.path.join(LOCAL_ROOT, "conversion.json")
BUILD_LEDGER = os.path.join(LOCAL_ROOT, "build.json")
VERIFY_LEDGER = os.path.join(LOCAL_ROOT, "verify.json")
ASSETS_LEDGER = os.path.join(LOCAL_ROOT, "assets_build.json")
COMMAND = os.path.join(LOCAL_ROOT, "command.json")
ANIM_PLAN = os.path.join(LOCAL_ROOT, "anim_plan.json")
ANIM_LOCAL_DIR = os.path.join(LOCAL_ROOT, "anim")
MESH_LEDGER = os.path.join(LOCAL_ROOT, "mesh_imports.json")
LEVEL_PATH = "/Game/Maps/L_ReplicaMap19"
ASSET_ROOT = "/Game/Replica/Map/19_Objects"
MESH_DIR = ASSET_ROOT + "/Meshes"
MATERIAL_DIR = ASSET_ROOT + "/Materials"
ANIM_DIR = ASSET_ROOT + "/Anim"
MASTER_BASE = "/Game/Replica/Map/19_Materials/M_Map19_Base"
MASTER_MASKED = "/Game/Replica/Map/19_Materials/M_Map19_Masked"
FIRE_MATERIAL = MATERIAL_DIR + "/M_Map19_Fire"
MASTER_WATER_WAVE = MATERIAL_DIR + "/M_Map19_WaterWave"
MASTER_BANDI_PATH = MATERIAL_DIR + "/M_Map19_BandiPath"
TEXTURE_ROOT = "/Game/Replica/Textures/Map"
BASE_TEX_PARAM = "BaseTex"
PROP_LABEL_PREFIX = "MX_OBJ_"
LEVEL_TOTAL_ACTORS = 53          # 29 map meshes + 3 scaffold + 20 MX_OBJ_* + LXJ-766 MX_PLAYERSTART
FLAME_TEXTURE_STEM = "skull_flame01"
FLAME_SHEET = {"cols": 4, "rows": 2, "fps": 30.0, "emissive": 1.6, "bottom_fade": 0.06}

# LXJ-761/762 animation (ANM -> data textures -> WPO / UV-shift masters)
ANIM_FPS = 30.0
WATER_MODEL = "19_water"
WATER_FRAMES = 100
WATER_VERTICES = 36
WATER_TEXTURE = ANIM_DIR + "/T_Map19_WaterWave"
WATER_DZ_MIN = -32.0
WATER_DZ_SPAN = 64.0
BANDI_MODEL = "bandi"
BANDI_QUADS = 2
BANDI_FRAMES = 450
BANDI_PATH_A = ANIM_DIR + "/T_Map19_BandiPathA"
BANDI_PATH_B = ANIM_DIR + "/T_Map19_BandiPathB"
BANDI_DELTA_MIN = -1024.0
BANDI_DELTA_SPAN = 2048.0
GRASS_MODEL = "b_grass_01"
GRASS_QUADS = 7
GRASS_FRAMES = 80
GRASS_UV1_STRIDE = 64
GRASS_SWAY_WIDTH = GRASS_QUADS * GRASS_UV1_STRIDE   # 448 columns, 64 per quad
GRASS_DU_SPAN = 0.0625                              # du in [0, 0.0625] UV0.u (ANM max 0.05906)
GRASS_MASK_CLIP = 200.0 / 255.0                     # same opacity mask clip as M_Map19_Masked
GRASS_SWAY_TEXTURE = ANIM_DIR + "/T_Map19_GrassSway"
GRASS_TEXTURE_OPTIONS = {"srgb": False, "nearest": False, "hdr": True, "no_mips": True}
MASTER_GRASS_SWAY = MATERIAL_DIR + "/M_Map19_GrassSway"
ANIM_BASE_ROUGHNESS = 0.8
ANIM_TEXTURE_OPTIONS = {"srgb": False, "nearest": True, "hdr": True, "no_mips": True}
ANIM_TEXTURE_KEYS = ("water_wave", "bandi_path_a", "bandi_path_b", "grass_sway")
ANIM_MASTERS = (("water", MASTER_WATER_WAVE), ("bandi", MASTER_BANDI_PATH),
                ("grass", MASTER_GRASS_SWAY))
# material stem (from the MOD material table) -> animated master
ANIM_TEXTURE_MASTER = {"19_water": MASTER_WATER_WAVE, "ban": MASTER_BANDI_PATH,
                       "n_grass_001": MASTER_GRASS_SWAY, "n_grass_002": MASTER_GRASS_SWAY}
ANIM_MASKED_STEMS = ("n_grass_001", "n_grass_002")

MODELS = ("hwalo01", "19_water", "b_grass_01", "bandi")
MODEL_MOD = {
    "hwalo01": "hwalo01",
    "19_water": "19_water",
    "b_grass_01": "b_grass_01",
    "bandi": "bandi-light02",
}

INPUTS = {
    "hwalo01.chr": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "hwalo01.chr"),
                    "cc98094e66eb3155adc49949d871237d524d723c1ac799b7039c81dd884a2f92"),
    "hwalo01.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "hwalo01.mod"),
                    "8f48eddf2118b971720dd1eafdd20fa8e58f15087eff3a903624d054fc135486"),
    "hwalo01.anm": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "hwalo01.anm"),
                    "7fecd53a49c7e4788436374ebbf2920c9e0b239b5d094bdb339e4914a69b3c52"),
    "19_water.chr": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "19_water.chr"),
                     "cd8b6614c2dcd6af9b23fbb486f4d19f126ba3f2da3ad7daa1b4896871c07660"),
    "19_water.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "19_water.mod"),
                     "b3957d4d5f10af085ec466d6cd122181bdc0f4066496def075ed9e662cd6ed61"),
    "19_water.anm": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "19_water.anm"),
                     "8af4640f980ed324a06f4fc9acb56c7f2fc7bfc9e8c17c411810405f7f42f717"),
    "b_grass_01.chr": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "b_grass_01.chr"),
                       "24e35ff4580a682c934e288f7f5a655153c13118fd1130d3ca33b01684abe3d1"),
    "b_grass_01.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "b_grass_01.mod"),
                       "6c60edba1d0ddb0b8be31768557c857385ef87cb07cbf67f7be170629ca66c8f"),
    "b_grass_01.anm": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "b_grass_01.anm"),
                       "56687e092ed35ce37fca25c791463a698296fced82bdf81f63c6e7e026c73ff1"),
    "bandi.chr": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "bandi.chr"),
                  "773b231f596ed3c9c95964b8cd80c553cc1154b9d6fa7d18135d248bd32ea9a6"),
    "bandi-light02.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "bandi-light02.mod"),
                          "f87062f91b647489b58c56cba991d900c41fd5cbdfa702966a75e64e062f773d"),
    "bandi-light02.anm": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "bandi-light02.anm"),
                          "a969163ac7d4f6a081b9731035df4b5aea518ae6fc209ad82fcc5deebed52bf8"),
    "19.map": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "19.map"),
               "f73ae2ba44f09afc97e646313bbb103cb69f9faf328db3877bcbe641f5bf3163"),
    "19.hfl": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "19.hfl"),
               "ae440a0f22faa63d612e0046b645477e54fa5f78ee5d008c1dd6ef3fe536bf28"),
    "map_objects.jsonl": (os.path.join(DATA_ROOT, "map_objects.jsonl"),
                          "d1cb22d0a2940daf6f33d4e93d113c22f3f87c25a8a26d3998c43e0af77d2d98"),
    "texture_assets.jsonl": (TEXTURE_ASSETS,
                             "d5db9fa13ecb0442af369e57ec6b1f7bc611430f4195695afeb65219df7aaabd"),
}

INTERCHANGE_INVALID = "\"' ,/.:|&!~\n\r\t@#(){}[]=;^%$`"
EXPORTER_EQUIVALENCE_MODELS = ("hwalo01", "19_water")


def log(message):
    print(message, flush=True)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, sort_keys=True, indent=1)
        handle.write("\n")


def read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def read_command(default_mode="status"):
    if os.path.exists(COMMAND):
        try:
            data = read_json(COMMAND)
            if isinstance(data, dict):
                return data
        except ValueError:
            pass
    return {"mode": default_mode}


def normalize_object_path(path):
    text = str(path)
    if "." in text.rsplit("/", 1)[-1]:
        return text.rsplit(".", 1)[0]
    return text


def sanitize_interchange_name(name):
    return "".join("_" if ch in INTERCHANGE_INVALID else ch for ch in str(name)) or "Null"


def sanitize_texture_stem(stem):
    return "".join(ch if (ch.isascii() and (ch.isalnum() or ch in "_-")) else "_"
                   for ch in str(stem))


def tools_dir():
    path = os.path.join(PROJECT, "Tools")
    if path not in sys.path:
        sys.path.insert(0, path)
    return path


# --------------------------------------------------------------------------- data side

def check_inputs():
    hashes = {}
    mismatches = []
    for name, (path, expected) in INPUTS.items():
        actual = sha256_file(path) if os.path.exists(path) else None
        hashes[name] = actual
        if actual != expected:
            mismatches.append(name)
    return hashes, mismatches


def texture_index():
    rows = read_jsonl(INPUTS["texture_assets.jsonl"][0])
    index = {}
    for row in rows:
        path = str(row.get("object_path", ""))
        if not path.startswith(TEXTURE_ROOT + "/"):
            continue
        name = path.rsplit("/", 1)[-1]
        if "__" not in name:
            continue
        stem, ext = name.rsplit("__", 1)
        index.setdefault(stem.lower(), {}).setdefault(ext.lower(), []).append(path)
    return index


def resolve_texture(name, index):
    """(chosen asset or None, problem or None) by the fixed client texture identity."""
    base = os.path.basename(str(name).replace("\\", "/"))
    raw_stem, extension = os.path.splitext(base)
    extension = extension.lower()
    stem = sanitize_texture_stem(raw_stem).lower()
    if extension == ".tif":
        preference = ("tif",)
    elif extension == ".tga":
        preference = ("dds", "tga")
    else:
        preference = ("dds", "tif", "tga")
    bucket = index.get(stem, {})
    for ext in preference:
        rows = bucket.get(ext) or []
        if len(rows) == 1:
            return rows[0], None
        if len(rows) > 1:
            return None, "ambiguous_%s" % ext
    return None, "missing_texture"


def load_heights():
    with open(INPUTS["19.hfl"][0], "rb") as handle:
        data = handle.read()
    left, top, right, bottom, face_size = struct.unpack_from("<5f", data, 4)
    nx, nz = struct.unpack_from("<2I", data, 56)
    heights = struct.unpack_from("<%df" % (nx * nz), data, 112)
    return {"left": left, "top": top, "face_size": face_size, "nx": nx, "nz": nz,
            "heights": heights}


def terrain_height(terrain, x, z):
    fx = (x - terrain["left"]) / terrain["face_size"]
    fz = (z - terrain["top"]) / terrain["face_size"]
    nx, nz = terrain["nx"], terrain["nz"]
    if fx < 0 or fz < 0 or fx >= nx - 1 or fz >= nz - 1:
        return None
    ix = int(math.floor(fx))
    iz = int(math.floor(fz))
    tx = fx - ix
    tz = fz - iz
    h = terrain["heights"]
    h00 = h[ix + iz * nx]
    h10 = h[ix + 1 + iz * nx]
    h01 = h[ix + (iz + 1) * nx]
    h11 = h[ix + 1 + (iz + 1) * nx]
    return h00 * (1 - tx) * (1 - tz) + h10 * tx * (1 - tz) + h01 * (1 - tx) * tz \
        + h11 * tx * tz


def parse_chr(path):
    with open(path, "rb") as handle:
        text = handle.read().decode("cp949", errors="replace")
    mod = re.search(r"\*MOD_FILE_NAME\s+(\S+)", text)
    motions = re.search(r"\*MOTION_NUM\s+(\d+)", text)
    anms = re.findall(r"^\s*(\S+\.ANM)\s*$", text, re.IGNORECASE | re.MULTILINE)
    materials = re.search(r"\*MATERIAL_NUM\s+(\d+)", text)
    return {
        "mod": mod.group(1) if mod else None,
        "motion_num": int(motions.group(1)) if motions else None,
        "animations": anms,
        "material_num": int(materials.group(1)) if materials else None,
    }


def anm_name(data, offset, length=128):
    raw = data[offset:offset + length]
    end = raw.find(b"\x00")
    if end >= 0:
        raw = raw[:end]
    try:
        return raw.decode("gbk")
    except UnicodeDecodeError:
        return raw.decode("latin-1", errors="replace")


def _uv_rect(uvs):
    us = [uv[0] for uv in uvs]
    vs = [uv[1] for uv in uvs]
    return (round(min(us), 4), round(max(us), 4), round(min(vs), 4), round(max(vs), 4))


def parse_anm(path):
    """Decode the ANM structure (160-byte header, 152-byte block headers, key tracks)."""
    data = open(path, "rb").read()
    (version, ticks, first_frame, last_frame, frame_speed, object_num, key_step,
     _pointer) = struct.unpack_from("<8I", data, 0)
    cursor = 160
    blocks = []
    for _ in range(object_num):
        marker, size = struct.unpack_from("<2I", data, cursor)
        cursor += 8
        if marker != 0x0000F000:
            raise ValueError("%s: ANM block marker %#x" % (os.path.basename(path), marker))
        start = cursor
        index, rot_n, pos_n, scale_n, anim_n = struct.unpack_from("<5I", data, cursor)
        cursor += 20
        name = anm_name(data, cursor)
        cursor += 128
        motion_flag = struct.unpack_from("<I", data, cursor)[0]
        cursor += 4
        cursor += pos_n * 20 + rot_n * 24 + scale_n * 36
        animated_vertices = 0
        animated_uvs = 0
        frames = []
        rects = []
        for _key in range(anim_n):
            _ticks, frame, vn, tn = struct.unpack_from("<4I", data, cursor)
            cursor += 24
            cursor += vn * 12
            uvs = [struct.unpack_from("<2f", data, cursor + i * 8) for i in range(tn)]
            cursor += tn * 8
            animated_vertices += vn
            animated_uvs += tn
            frames.append(frame)
            if tn == 4 and vn == 0:
                rects.append(_uv_rect(uvs))
        if cursor - start != size:
            raise ValueError("%s: ANM block %s payload %d != size %d"
                             % (os.path.basename(path), name, cursor - start, size))
        if animated_vertices:
            kind = "vertex_keys"
        elif animated_uvs:
            kind = "uv_keys"
        elif pos_n or rot_n or scale_n:
            kind = "trs_keys"
        else:
            kind = "none"
        block = {
            "name": name, "index": index, "motion_flag": motion_flag,
            "position_keys": pos_n, "rotation_keys": rot_n, "scale_keys": scale_n,
            "animated_mesh_keys": anim_n, "animated_vertices": animated_vertices,
            "animated_uvs": animated_uvs, "kind": kind,
        }
        if kind == "uv_keys" and rects:
            unique = []
            for rect in rects:
                if rect not in unique:
                    unique.append(rect)
            cols = len({(rect[0], rect[1]) for rect in unique})
            rows = len({(rect[2], rect[3]) for rect in unique})
            repeat_from = None
            if len(set(rects)) == len(unique) and len(rects) > len(unique):
                half = len(rects) // 2
                if rects[:half] == rects[half:2 * half]:
                    repeat_from = half
            block["uv_frames"] = len(rects)
            block["uv_unique_rects"] = len(unique)
            if cols * rows == len(unique) and cols <= 16 and rows <= 16:
                block["uv_sheet"] = {"cols": cols, "rows": rows, "cells": len(unique),
                                     "frames": len(rects), "repeat_from": repeat_from}
            block["frames"] = frames
        elif kind == "trs_keys":
            block["frames"] = [first_frame, last_frame]
        blocks.append(block)
    if cursor != len(data):
        raise ValueError("%s: ANM trailing bytes %d != %d"
                         % (os.path.basename(path), cursor, len(data)))
    return {
        "version": version, "ticks_per_frame": ticks, "first_frame": first_frame,
        "last_frame": last_frame, "frame_speed": frame_speed, "object_num": object_num,
        "key_frame_step": key_step, "blocks": blocks,
        "animated": any(block["kind"] != "none" for block in blocks),
        "kinds": sorted({block["kind"] for block in blocks if block["kind"] != "none"}),
    }


def parse_anm_full(path):
    """ANM with the full key payloads (mesh keys: verts + uvs; pos keys: frame + xyz)."""
    data = open(path, "rb").read()
    (version, ticks, first_frame, last_frame, frame_speed, object_num,
     key_step, _pointer) = struct.unpack_from("<8I", data, 0)
    cursor = 160
    blocks = []
    for _ in range(object_num):
        marker, size = struct.unpack_from("<2I", data, cursor)
        cursor += 8
        if marker != 0x0000F000:
            raise ValueError("%s: ANM block marker %#x" % (os.path.basename(path), marker))
        start = cursor
        index, rot_n, pos_n, scale_n, anim_n = struct.unpack_from("<5I", data, cursor)
        cursor += 20
        name = anm_name(data, cursor)
        cursor += 128
        cursor += 4  # motion flag
        pos_keys = []
        for _i in range(pos_n):
            _t, frame, x, y, z = struct.unpack_from("<II3f", data, cursor)
            cursor += 20
            pos_keys.append((frame, (x, y, z)))
        cursor += rot_n * 24 + scale_n * 36
        mesh_keys = []
        for _key in range(anim_n):
            _t, frame, vn, tn = struct.unpack_from("<4I", data, cursor)
            cursor += 24
            verts = [struct.unpack_from("<3f", data, cursor + i * 12) for i in range(vn)]
            cursor += vn * 12
            uvs = [struct.unpack_from("<2f", data, cursor + i * 8) for i in range(tn)]
            cursor += tn * 8
            mesh_keys.append({"frame": frame, "verts": verts, "uvs": uvs})
        if cursor - start != size:
            raise ValueError("%s: ANM block %s payload %d != size %d"
                             % (os.path.basename(path), name, cursor - start, size))
        blocks.append({"name": name, "index": index, "pos_keys": pos_keys,
                       "mesh_keys": mesh_keys})
    if cursor != len(data):
        raise ValueError("%s: ANM trailing bytes %d != %d"
                         % (os.path.basename(path), cursor, len(data)))
    return {"version": version, "ticks_per_frame": ticks, "first_frame": first_frame,
            "last_frame": last_frame, "frame_speed": frame_speed, "object_num": object_num,
            "key_frame_step": key_step, "blocks": blocks}


def parse_model_objects(mod_path):
    """replica_model_gltf.parse_mod -> export_mod_gltf-shaped mesh objects (no NODE_TM)."""
    import replica_model_gltf as M  # noqa: E402 - verified MOD layout (billboard aware)
    parsed = M.parse_mod(mod_path)
    out = []
    for obj in parsed["objects"]:
        if obj["marker"] != 0xF4000000:
            continue
        triangles = []
        groups = []
        for group in obj["groups"]:
            indices = group["indices"]
            start = len(triangles)
            faces = len(indices) // 3
            for k in range(faces):
                triangles.append((indices[3 * k], indices[3 * k + 1], indices[3 * k + 2]))
            groups.append((group["material"], start, faces))
        flag = int(obj.get("mesh_flag") or 0)
        out.append({
            "marker": 0xF4000000, "index": obj["index"], "parent": obj["parent"],
            "children": obj.get("child_count", 0), "name": obj["name"],
            "node_tm": obj["node_tm"], "vertex_num": obj["vertex_num"],
            "positions": obj["positions"], "normals": obj["normals"], "uvs": obj["uvs"],
            "triangles": triangles, "groups": groups,
            "influence_starts": obj.get("influence_starts") or [],
            "bone_records": obj.get("bone_records") or [],
            "mesh_flag": flag, "billboard": (flag & 0xF0) == 0x30,
            "normals_source": obj.get("normals_source"),
        })
    return parsed, out


def model_materials(mod_path, index):
    """Material slot -> asset rule (client texture identity + TIF mask rule)."""
    import export_mod_gltf as E  # noqa: E402 - verified MOD material table layout
    records = E.parse_materials(mod_path)
    result = []
    for record in records:
        diffuse = (record.get("diffuse") or "").strip()
        opacity = (record.get("opacity") or "").strip()
        chosen = diffuse or opacity
        if not chosen:
            raise ValueError("%s material %d has no diffuse/opacity texture"
                             % (os.path.basename(mod_path), record.get("index", -1)))
        texture_asset, problem = resolve_texture(chosen, index)
        if texture_asset is None:
            raise ValueError("%s material %r texture %s: %s"
                             % (os.path.basename(mod_path), record.get("name"), chosen, problem))
        stem = sanitize_texture_stem(os.path.splitext(os.path.basename(chosen))[0]).lower()
        masked = chosen.lower().endswith(".tif")
        gltf_name = diffuse or record.get("name") or "material"
        if stem == FLAME_TEXTURE_STEM:
            kind = "flame"
            asset = FIRE_MATERIAL
        else:
            kind = "mic"
            asset = MATERIAL_DIR + "/MI_" + stem
        result.append({
            "index": record.get("index"),
            "source_material": record.get("name") or "",
            "diffuse": diffuse,
            "opacity": opacity,
            "gltf_material_name": gltf_name,
            "slot_name": sanitize_interchange_name(gltf_name),
            "texture_stem": stem,
            "texture_asset": texture_asset,
            "masked": masked,
            "kind": kind,
            "material_asset": asset,
        })
    return result


def flame_uv_rect(mod_path, mesh_objects, materials, flame_position):
    """Raw UV sub-region of the flame card quad (the material remaps it to 0..1 before SubUV)."""
    import export_mod_gltf as E  # noqa: E402
    records = E.parse_materials(mod_path)
    us = []
    vs = []
    for obj in mesh_objects:
        uvs = obj["uvs"]
        for group_mtl, start, faces in obj["groups"]:
            index = E.record_index_for_group(records, group_mtl)
            if index is None:
                index = len(records) - 1 - group_mtl
            if index != flame_position:
                continue
            for tri in obj["triangles"][start:start + faces]:
                for vertex in tri:
                    u, v = uvs[vertex]
                    us.append(u)
                    vs.append(v)
    if not us:
        raise ValueError("flame material has no face group in %s" % mod_path)
    return {"min": [round(min(us), 6), round(min(vs), 6)],
            "max": [round(max(us), 6), round(max(vs), 6)]}


# ------------------------------------------------------------------------ LXJ-761 animation data

def encode_u8(value, low, span):
    return max(0, min(255, int(round((value - low) / span * 255.0))))


def decode_u8(byte, low, span):
    return byte / 255.0 * span + low


def encode_u16(value, low, span):
    return max(0, min(65535, int(round((value - low) / span * 65535.0))))


def decode_u16(high, low_byte, low, span):
    return ((high << 8) | low_byte) / 65535.0 * span + low


def _rel_project(path):
    return os.path.relpath(path, PROJECT).replace("\\", "/")


def flame_sheet_cell(frame, cols, rows):
    """LXJ-761 row order: ANM pf00 frames 0..3 = v high half, 4..7 = v low half (30 fps)."""
    col = frame % cols
    row_from_top = (frame // cols) % rows
    return col, rows - 1 - row_from_top


def flame_uv_order(anm_path):
    """The material SubUV formula (sheet_uv with the reversed row) against the ANM pf00 UV keys."""
    full = parse_anm_full(anm_path)
    cols = int(FLAME_SHEET["cols"])
    rows = int(FLAME_SHEET["rows"])
    block = None
    for candidate in full["blocks"]:
        if candidate["mesh_keys"] and all(
                len(key["uvs"]) == 4 and not key["verts"] for key in candidate["mesh_keys"]):
            block = candidate
            break
    if block is None:
        raise ValueError("%s: no UV-only mesh keys" % anm_path)
    keys = block["mesh_keys"]
    frames = [key["frame"] for key in keys]
    if frames != list(range(len(keys))):
        raise ValueError("%s: flame UV frames not sequential: %r" % (anm_path, frames))
    if full["frame_speed"] != int(FLAME_SHEET["fps"]):
        raise ValueError("%s: frame speed %s != %s" % (anm_path, full["frame_speed"], FLAME_SHEET["fps"]))
    matches = 0
    details = []
    for key in keys:
        rect = _uv_rect(key["uvs"])
        u_c = (rect[0] + rect[1]) * 0.5
        v_c = (rect[2] + rect[3]) * 0.5
        anm_col = int(math.floor(u_c * cols))
        anm_row = int(math.floor(v_c * rows))
        want_col, want_row = flame_sheet_cell(key["frame"], cols, rows)
        ok = anm_col == want_col and anm_row == want_row
        matches += 1 if ok else 0
        details.append({"frame": key["frame"], "anm_col": anm_col, "anm_row": anm_row,
                        "material_col": want_col, "material_row": want_row, "ok": ok,
                        "u": [rect[0], rect[1]], "v": [rect[2], rect[3]]})
    rects = [_uv_rect(key["uvs"]) for key in keys]
    period = len(rects) // 2
    repeat = bool(period) and len(rects) % 2 == 0 and rects[:period] == rects[period:2 * period]
    return {"block": block["name"], "frames": len(keys), "matches": matches,
            "cols": cols, "rows": rows, "fps": int(FLAME_SHEET["fps"]),
            "row_order": "row = (rows - 1 - row_fmod) / rows (frame 0 = v high half)",
            "repeat_from": period if repeat else None, "details": details}


def bake_water():
    import replica_texture_png as RTP  # noqa: E402 - same PNG encoder as the map materials
    anm = parse_anm_full(INPUTS["19_water.anm"][0])
    _parsed, objects = parse_model_objects(INPUTS["19_water.mod"][0])
    if len(objects) != 1 or objects[0]["vertex_num"] != WATER_VERTICES:
        raise ValueError("19_water.mod: expected 1 mesh object with %d vertices" % WATER_VERTICES)
    mod_positions = objects[0]["positions"]
    blocks = anm["blocks"]
    if len(blocks) != 1:
        raise ValueError("19_water.anm: expected 1 block, got %d" % len(blocks))
    keys = blocks[0]["mesh_keys"]
    frames = [key["frame"] for key in keys]
    if len(keys) != WATER_FRAMES or frames != list(range(WATER_FRAMES)):
        raise ValueError("19_water.anm: mesh keys not sequential 0..%d" % (WATER_FRAMES - 1))
    if anm["frame_speed"] != int(ANIM_FPS):
        raise ValueError("19_water.anm: frame speed %s != %s" % (anm["frame_speed"], ANIM_FPS))
    pixels = bytearray(WATER_VERTICES * WATER_FRAMES * 4)
    xz_mismatch = 0
    dmin = float("inf")
    dmax = float("-inf")
    max_err = 0.0
    for f, key in enumerate(keys):
        verts = key["verts"]
        if len(verts) != WATER_VERTICES:
            raise ValueError("19_water.anm frame %d: %d vertices" % (f, len(verts)))
        for i, (x, y, z) in enumerate(verts):
            mx, my, mz = mod_positions[i]
            if abs(x - mx) > 1e-3 or abs(z - mz) > 1e-3:
                xz_mismatch += 1
            dz = y - my
            dmin = min(dmin, dz)
            dmax = max(dmax, dz)
            byte = encode_u8(dz, WATER_DZ_MIN, WATER_DZ_SPAN)
            max_err = max(max_err, abs(decode_u8(byte, WATER_DZ_MIN, WATER_DZ_SPAN) - dz))
            offset = (f * WATER_VERTICES + i) * 4
            pixels[offset] = byte
            pixels[offset + 1] = 0
            pixels[offset + 2] = 0
            pixels[offset + 3] = 255
    loop_mismatch = 0
    for i in range(WATER_VERTICES):
        first = keys[0]["verts"][i]
        last = keys[WATER_FRAMES - 1]["verts"][i]
        if max(abs(first[k] - last[k]) for k in range(3)) > 1e-3:
            loop_mismatch += 1
    os.makedirs(ANIM_LOCAL_DIR, exist_ok=True)
    path = os.path.join(ANIM_LOCAL_DIR, "T_Map19_WaterWave.png")
    png = RTP.png_encode(bytes(pixels), WATER_VERTICES, WATER_FRAMES)
    with open(path, "wb") as handle:
        handle.write(png)
    return {
        "block": blocks[0]["name"],
        "frames": WATER_FRAMES, "vertices": WATER_VERTICES,
        "x_z_mismatch": xz_mismatch,
        "loop_mismatch": loop_mismatch,
        "dz_min_cm": round(dmin, 4), "dz_max_cm": round(dmax, 4),
        "encode": {"channel": "R", "low": WATER_DZ_MIN, "span": WATER_DZ_SPAN,
                   "rule": "R = (dz - low) / span * 255; dz = ANM.y - MOD.y (cm); WPO z = R*64 - 32"},
        "roundtrip_max_err_cm": round(max_err, 4),
        "texture": {
            "asset": WATER_TEXTURE, "name": "T_Map19_WaterWave",
            "file": _rel_project(path), "width": WATER_VERTICES, "height": WATER_FRAMES,
            "options": dict(ANIM_TEXTURE_OPTIONS), "sha256": sha256_bytes(png),
        },
    }


def bake_bandi():
    import replica_texture_png as RTP  # noqa: E402
    anm = parse_anm_full(INPUTS["bandi-light02.anm"][0])
    _parsed, objects = parse_model_objects(INPUTS["bandi-light02.mod"][0])
    if len(objects) != BANDI_QUADS:
        raise ValueError("bandi-light02.mod: expected %d mesh objects, got %d"
                         % (BANDI_QUADS, len(objects)))
    blocks = anm["blocks"]
    if len(blocks) != BANDI_QUADS:
        raise ValueError("bandi-light02.anm: expected %d blocks, got %d" % (BANDI_QUADS, len(blocks)))
    if anm["frame_speed"] != int(ANIM_FPS):
        raise ValueError("bandi-light02.anm: frame speed %s != %s" % (anm["frame_speed"], ANIM_FPS))
    pixels_a = bytearray(BANDI_QUADS * BANDI_FRAMES * 4)
    pixels_b = bytearray(BANDI_QUADS * BANDI_FRAMES * 4)
    quads = []
    for q in range(BANDI_QUADS):
        block = blocks[q]
        if block["name"] != objects[q]["name"]:
            raise ValueError("bandi block %r != MOD object %r"
                             % (block["name"], objects[q]["name"]))
        keys = block["pos_keys"]
        frames = [frame for frame, _pos in keys]
        if len(keys) != BANDI_FRAMES or frames != list(range(BANDI_FRAMES)):
            raise ValueError("bandi-light02.anm block %s: pos keys not sequential 0..%d"
                             % (block["name"], BANDI_FRAMES - 1))
        base = keys[0][1]
        mins = [float("inf")] * 3
        maxs = [float("-inf")] * 3
        max_err = 0.0
        for f, (_frame, (x, y, z)) in enumerate(keys):
            delta = (x - base[0], y - base[1], z - base[2])
            for k in range(3):
                mins[k] = min(mins[k], delta[k])
                maxs[k] = max(maxs[k], delta[k])
            ix = encode_u16(delta[0], BANDI_DELTA_MIN, BANDI_DELTA_SPAN)
            iy = encode_u16(delta[1], BANDI_DELTA_MIN, BANDI_DELTA_SPAN)
            iz = encode_u16(delta[2], BANDI_DELTA_MIN, BANDI_DELTA_SPAN)
            max_err = max(
                max_err,
                abs(decode_u16(ix >> 8, ix & 255, BANDI_DELTA_MIN, BANDI_DELTA_SPAN) - delta[0]),
                abs(decode_u16(iy >> 8, iy & 255, BANDI_DELTA_MIN, BANDI_DELTA_SPAN) - delta[1]),
                abs(decode_u16(iz >> 8, iz & 255, BANDI_DELTA_MIN, BANDI_DELTA_SPAN) - delta[2]))
            offset = (f * BANDI_QUADS + q) * 4
            pixels_a[offset] = ix >> 8
            pixels_a[offset + 1] = ix & 255
            pixels_a[offset + 2] = iz >> 8
            pixels_a[offset + 3] = iz & 255
            pixels_b[offset] = iy >> 8
            pixels_b[offset + 1] = iy & 255
            pixels_b[offset + 2] = 0
            pixels_b[offset + 3] = 255
        last = keys[-1][1]
        loop = max(abs(last[k] - base[k]) for k in range(3))
        quads.append({
            "block": block["name"], "keys": len(keys),
            "base_cm": [round(value, 4) for value in base],
            "delta_min_cm": [round(value, 4) for value in mins],
            "delta_max_cm": [round(value, 4) for value in maxs],
            "loop_closure_cm": round(loop, 4),
            "roundtrip_max_err_cm": round(max_err, 4),
        })
    os.makedirs(ANIM_LOCAL_DIR, exist_ok=True)
    path_a = os.path.join(ANIM_LOCAL_DIR, "T_Map19_BandiPathA.png")
    path_b = os.path.join(ANIM_LOCAL_DIR, "T_Map19_BandiPathB.png")
    png_a = RTP.png_encode(bytes(pixels_a), BANDI_QUADS, BANDI_FRAMES)
    png_b = RTP.png_encode(bytes(pixels_b), BANDI_QUADS, BANDI_FRAMES)
    with open(path_a, "wb") as handle:
        handle.write(png_a)
    with open(path_b, "wb") as handle:
        handle.write(png_b)
    return {
        "quads": quads,
        "encode": {"low": BANDI_DELTA_MIN, "span": BANDI_DELTA_SPAN,
                   "rule": "v16 = (delta - low) / span * 65535; PathA R,G = dx hi/lo; B,A = dz "
                           "hi/lo; PathB R,G = dy hi/lo; delta = pos key - frame 0 (cm); UE "
                           "local delta = (-dx, dz, dy)"},
        "textures": {
            "bandi_path_a": {"asset": BANDI_PATH_A, "name": "T_Map19_BandiPathA",
                             "file": _rel_project(path_a), "width": BANDI_QUADS,
                             "height": BANDI_FRAMES, "options": dict(ANIM_TEXTURE_OPTIONS),
                             "sha256": sha256_bytes(png_a)},
            "bandi_path_b": {"asset": BANDI_PATH_B, "name": "T_Map19_BandiPathB",
                             "file": _rel_project(path_b), "width": BANDI_QUADS,
                             "height": BANDI_FRAMES, "options": dict(ANIM_TEXTURE_OPTIONS),
                             "sha256": sha256_bytes(png_b)},
        },
    }


def bake_grass():
    """b_grass_01 ANM UV sway: top two vertices slide in u (du in [0, 0.05906], dv = 0)."""
    import replica_texture_png as RTP  # noqa: E402
    anm = parse_anm_full(INPUTS["b_grass_01.anm"][0])
    _parsed, objects = parse_model_objects(INPUTS["b_grass_01.mod"][0])
    if len(objects) != GRASS_QUADS:
        raise ValueError("b_grass_01.mod: expected %d mesh objects, got %d"
                         % (GRASS_QUADS, len(objects)))
    blocks = anm["blocks"]
    if len(blocks) != GRASS_QUADS:
        raise ValueError("b_grass_01.anm: expected %d blocks, got %d" % (GRASS_QUADS, len(blocks)))
    if anm["frame_speed"] != int(ANIM_FPS):
        raise ValueError("b_grass_01.anm: frame speed %s != %s" % (anm["frame_speed"], ANIM_FPS))
    pixels = bytearray(GRASS_SWAY_WIDTH * GRASS_FRAMES * 4)
    quads = []
    roundtrip = 0.0
    for q in range(GRASS_QUADS):
        block = blocks[q]
        if block["name"] != objects[q]["name"]:
            raise ValueError("grass block %r != MOD object %r"
                             % (block["name"], objects[q]["name"]))
        keys = block["mesh_keys"]
        frames = [key["frame"] for key in keys]
        if len(keys) != GRASS_FRAMES or frames != list(range(GRASS_FRAMES)):
            raise ValueError("b_grass_01.anm block %s: mesh keys not sequential 0..%d"
                             % (block["name"], GRASS_FRAMES - 1))
        base = keys[0]["uvs"]
        mod_uv = objects[q]["uvs"]
        if len(base) != 4:
            raise ValueError("b_grass_01.anm block %s: %d uvs at frame 0" % (block["name"], len(base)))
        bind_diff = max(max(abs(a - b) for a, b in zip(mod_uv[i], base[i])) for i in range(4))
        if bind_diff > 1e-6:
            raise ValueError("b_grass_01 block %s: MOD UV != ANM frame 0 (%g)"
                             % (block["name"], bind_diff))
        fixed_bottom_moved = 0
        dv_moved = 0
        left = []
        right = []
        for f, key in enumerate(keys):
            uvs = key["uvs"]
            if len(uvs) != 4:
                raise ValueError("b_grass_01.anm block %s frame %d: %d uvs"
                                 % (block["name"], f, len(uvs)))
            for i in range(4):
                du = uvs[i][0] - base[i][0]
                dv = uvs[i][1] - base[i][1]
                if abs(dv) > 1e-6:
                    dv_moved += 1
                if i < 2 and abs(du) > 1e-6:
                    fixed_bottom_moved += 1
            du_left = uvs[2][0] - base[2][0]
            du_right = uvs[3][0] - base[3][0]
            left.append(du_left)
            right.append(du_right)
            row_base = f * GRASS_SWAY_WIDTH * 4
            for k in range(GRASS_UV1_STRIDE):
                value = du_left + (du_right - du_left) * (k / float(GRASS_UV1_STRIDE - 1))
                byte = encode_u8(value, 0.0, GRASS_DU_SPAN)
                roundtrip = max(roundtrip, abs(decode_u8(byte, 0.0, GRASS_DU_SPAN) - value))
                offset = row_base + (q * GRASS_UV1_STRIDE + k) * 4
                pixels[offset] = byte
                pixels[offset + 1] = 0
                pixels[offset + 2] = 0
                pixels[offset + 3] = 255
        for side, values in (("left", left), ("right", right)):
            if min(values) < 0.0 or max(values) > GRASS_DU_SPAN:
                raise ValueError("b_grass_01 block %s %s du out of [0, %g]: %.5f..%.5f"
                                 % (block["name"], side, GRASS_DU_SPAN, min(values), max(values)))
        last = keys[GRASS_FRAMES - 1]["uvs"]
        loop = max(max(abs(last[i][0] - base[i][0]), abs(last[i][1] - base[i][1]))
                   for i in range(4))
        quads.append({
            "block": block["name"], "frames": len(keys),
            "bind_diff": round(bind_diff, 6),
            "du_left_min": round(min(left), 5), "du_left_max": round(max(left), 5),
            "du_right_min": round(min(right), 5), "du_right_max": round(max(right), 5),
            "fixed_bottom_moved": fixed_bottom_moved, "dv_moved": dv_moved,
            "loop_closure": round(loop, 6),
        })
    os.makedirs(ANIM_LOCAL_DIR, exist_ok=True)
    path = os.path.join(ANIM_LOCAL_DIR, "T_Map19_GrassSway.png")
    png = RTP.png_encode(bytes(pixels), GRASS_SWAY_WIDTH, GRASS_FRAMES)
    with open(path, "wb") as handle:
        handle.write(png)
    return {
        "quads": quads,
        "encode": {"channel": "R", "low": 0.0, "span": GRASS_DU_SPAN,
                   "rule": "R = du / span * 255; du = ANM.u - frame 0 (= MOD UV) added to UV0.u; "
                           "column = quad*64 + k (lerp(du_left, du_right, k/63)); row = frame; "
                           "UV = UV0 + (R*0.0625*TexCoord1.y, 0)"},
        "roundtrip_max_err_uv": round(roundtrip, 6),
        "texture": {
            "asset": GRASS_SWAY_TEXTURE, "name": "T_Map19_GrassSway",
            "file": _rel_project(path), "width": GRASS_SWAY_WIDTH, "height": GRASS_FRAMES,
            "options": dict(GRASS_TEXTURE_OPTIONS), "sha256": sha256_bytes(png),
        },
    }


def bake_anim():
    os.makedirs(ANIM_LOCAL_DIR, exist_ok=True)
    flame = flame_uv_order(INPUTS["hwalo01.anm"][0])
    water = bake_water()
    bandi = bake_bandi()
    grass = bake_grass()
    textures = {"water_wave": water.pop("texture")}
    textures.update(bandi.pop("textures"))
    textures["grass_sway"] = grass.pop("texture")
    flame_ok = flame["matches"] == flame["frames"] == 16 and flame["repeat_from"] == 8
    water_ok = (water["x_z_mismatch"] == 0 and water["loop_mismatch"] == 0
                and water["frames"] == WATER_FRAMES and water["vertices"] == WATER_VERTICES)
    bandi_ok = len(bandi["quads"]) == BANDI_QUADS and all(
        quad["keys"] == BANDI_FRAMES and quad["loop_closure_cm"] <= 0.5
        for quad in bandi["quads"])
    grass_ok = len(grass["quads"]) == GRASS_QUADS and all(
        quad["frames"] == GRASS_FRAMES and quad["bind_diff"] <= 1e-6
        and quad["fixed_bottom_moved"] == 0 and quad["dv_moved"] == 0
        and quad["loop_closure"] <= 1e-6 for quad in grass["quads"])
    ledger = {
        "schema_version": 1, "map": MAP_ID, "fps": ANIM_FPS,
        "frame_rule": "frame = fmod(floor(Time * fps), frames); TexCoord1.x = vertex/quad index",
        "textures": textures,
        "masters": {"water": MASTER_WATER_WAVE, "bandi": MASTER_BANDI_PATH,
                    "grass": MASTER_GRASS_SWAY},
        "flame": flame,
        "water": water,
        "bandi": bandi,
        "grass": grass,
        "matches": {"flame_uv_order": flame["matches"], "flame_frames": flame["frames"],
                    "water_vertices": water["vertices"], "water_frames": water["frames"],
                    "bandi_keys": "%dx%d" % (len(bandi["quads"]), BANDI_FRAMES),
                    "grass_keys": "%dx%d" % (len(grass["quads"]), GRASS_FRAMES)},
        "ok": {"flame_uv_order": flame_ok, "water": water_ok, "bandi": bandi_ok,
               "grass": grass_ok},
    }
    write_json(ANIM_PLAN, ledger)
    return ledger


def anim_contract():
    """Playback contract recorded in the plan (constants only; keys are in anim_plan.json)."""
    return {
        "fps": ANIM_FPS,
        "frame_rule": "frame = fmod(floor(Time * fps), frames)",
        "row_order_rule": "sheet_uv row = (rows - 1 - row_fmod) / rows "
                          "(ANM pf00 frames 0..3 = v high half, 4..7 = v low half)",
        "textures": {
            "water_wave": {"asset": WATER_TEXTURE, "width": WATER_VERTICES,
                           "height": WATER_FRAMES,
                           "encoding": "R = (dz + 32) / 64 * 255; dz = ANM.y - MOD.y (cm) -> WPO z "
                                       "= R * 64 - 32; TexCoord1.x = vertex index"},
            "bandi_path_a": {"asset": BANDI_PATH_A, "width": BANDI_QUADS, "height": BANDI_FRAMES,
                             "encoding": "R,G = dx 16-bit hi/lo; B,A = dz 16-bit hi/lo; "
                                         "v16 = (delta + 1024) / 2048 * 65535 (delta = key - f0 cm)"},
            "bandi_path_b": {"asset": BANDI_PATH_B, "width": BANDI_QUADS, "height": BANDI_FRAMES,
                             "encoding": "R,G = dy 16-bit hi/lo; TexCoord1.x = quad index"},
            "grass_sway": {"asset": GRASS_SWAY_TEXTURE, "width": GRASS_SWAY_WIDTH,
                           "height": GRASS_FRAMES,
                           "encoding": "R = du / 0.0625 * 255; du = ANM.u - frame 0 added to UV0.u; "
                                       "column = quad*64 + k (lerp du_left..du_right); row = frame"},
        },
        "masters": {"water": MASTER_WATER_WAVE, "bandi": MASTER_BANDI_PATH,
                    "grass": MASTER_GRASS_SWAY},
        "mic_master": dict(ANIM_TEXTURE_MASTER),
        "wpo": {
            "water": "vertex = TexCoord1.x; frame = fmod(floor(Time*30), 100); sample "
                     "T_Map19_WaterWave((v+0.5)/36, (f+0.5)/100) -> WPO = (0, 0, R*64 - 32)",
            "bandi": "quad = TexCoord1.x; frame = fmod(floor(Time*30), 450); sample PathA/B "
                     "((q+0.5)/2, (f+0.5)/450) -> local delta (-dx, dz, dy) cm -> Transform "
                     "Local->World -> WPO",
        },
        "grass_uv1": {"model": GRASS_MODEL,
                      "rule": "u = quad*64 + (63 right / 0 left), v = 1 top / 0 bottom",
                      "note": "UV1 is the per-pixel coordinate for the grass UV sway"},
        "grass_sway": {
            "model": GRASS_MODEL,
            "rule": "masked clone of M_Map19_Masked (BaseTex -> BaseColor + OpacityMask, clip "
                    "200/255, roughness 0.8, two-sided) + UV0 shifted by (du, 0): frame = "
                    "fmod(floor(Time*30), 80); sample T_Map19_GrassSway(((TexCoord1.x+0.5)/448, "
                    "(frame+0.5)/80)); du = R * 0.0625 * TexCoord1.y",
        },
    }


def build_plan():
    hashes, mismatches = check_inputs()
    if mismatches:
        raise ValueError("input hash mismatch: %s" % mismatches)
    textures = texture_index()
    terrain = load_heights()
    chr_docs = {}
    models = []
    material_assets = {}
    flame_material = None
    for stem in MODELS:
        chr_doc = parse_chr(INPUTS[stem + ".chr"][0])
        mod_stem = MODEL_MOD[stem]
        expected_mod = (chr_doc["mod"] or "").lower()
        if expected_mod != mod_stem + ".mod":
            raise ValueError("%s.chr references %r, expected %s.mod"
                             % (stem, chr_doc["mod"], mod_stem))
        anims = [os.path.splitext(name)[0].lower() for name in chr_doc["animations"]]
        if anims != [mod_stem]:
            raise ValueError("%s.chr animations %r, expected %s.anm"
                             % (stem, chr_doc["animations"], mod_stem))
        chr_docs[stem] = chr_doc
        mod_path = INPUTS[mod_stem + ".mod"][0]
        parsed_mod, mesh_objects = parse_model_objects(mod_path)
        if not mesh_objects:
            raise ValueError("%s.mod has no mesh object" % mod_stem)
        materials = model_materials(mod_path, textures)
        for position, material in enumerate(materials):
            if material["kind"] == "flame":
                flame_material = {
                    "stem": material["texture_stem"],
                    "asset": FIRE_MATERIAL,
                    "texture_asset": material["texture_asset"],
                    "masked": False,
                    "kind": "flame",
                    "sheet": FLAME_SHEET,
                    "uv_rect": flame_uv_rect(mod_path, mesh_objects, materials, position),
                }
                continue
            master = MASTER_MASKED if material["masked"] else MASTER_BASE
            if material["texture_stem"] in ANIM_TEXTURE_MASTER:
                wanted_masked = material["texture_stem"] in ANIM_MASKED_STEMS
                if bool(material["masked"]) != wanted_masked:
                    raise ValueError("animated texture %s masked=%s, master expects masked=%s"
                                     % (material["texture_stem"], material["masked"],
                                        wanted_masked))
                master = ANIM_TEXTURE_MASTER[material["texture_stem"]]
            entry = {
                "stem": material["texture_stem"],
                "asset": material["material_asset"],
                "name": material["material_asset"].rsplit("/", 1)[-1],
                "texture_asset": material["texture_asset"],
                "masked": material["masked"],
                "master": master,
            }
            old = material_assets.get(material["texture_stem"])
            if old is not None and old["masked"] != entry["masked"]:
                raise ValueError("texture %s used as both masked and opaque"
                                 % material["texture_stem"])
            material_assets[material["texture_stem"]] = entry
        anim = parse_anm(INPUTS[mod_stem + ".anm"][0])
        mesh_rows = []
        for obj in mesh_objects:
            mesh_rows.append({
                "name": obj["name"], "vertices": obj["vertex_num"],
                "triangles": sum(faces for _mtl, _start, faces in obj["groups"]),
                "groups": len(obj["groups"]),
                "mesh_flag": hex(obj["mesh_flag"]),
                "billboard": obj["billboard"],
                "normals_source": obj["normals_source"],
                "node_tm_pivot_cm": [round(value, 3) for value in obj["node_tm"][1:4]],
            })
        models.append({
            "name": stem,
            "chr": stem + ".chr",
            "chr_parsed": chr_doc,
            "mod": mod_stem + ".mod",
            "anm": mod_stem + ".anm",
            "gltf": "gltf/%s.gltf" % stem,
            "mesh_asset": MESH_DIR + "/" + stem,
            "mesh_objects": mesh_rows,
            "materials": materials,
            "anim": anim,
        })

    rows = read_jsonl(INPUTS["map_objects.jsonl"][0])
    placed = []
    for index, row in enumerate(rows):
        name = str(row.get("source_name", ""))
        stem, extension = os.path.splitext(name)
        stem = stem.lower()
        extension = extension.lower()
        if extension != ".chr" or stem not in MODELS:
            raise ValueError("unexpected GX_OBJECT %r at row %d" % (name, index))
        axis = [float(value) for value in row["rotation_4"][:3]]
        if axis != [0.0, 1.0, 0.0]:
            raise ValueError("unexpected rotation axis %r for %s" % (axis, name))
        angle = float(row["rotation_4"][3])
        x, y, z = [float(value) for value in row["translation_3"]]
        sx, sy, sz = [float(value) for value in row["scale_3"]]
        flags = int(row.get("flags") or 0)
        apply_hfield = bool(flags & 0x4)
        effect = bool(flags & 0x2)
        ground = terrain_height(terrain, x, z)
        if ground is None:
            raise ValueError("object %r at row %d is outside the HFL" % (name, index))
        placed_z = ground if apply_hfield else y
        client_yaw = math.degrees(angle)
        actor_yaw = (180.0 - client_yaw) % 360.0
        placed.append({
            "row_index": index,
            "source_line": row.get("line"),
            "source_name": name,
            "model": stem,
            "label": "%s%s_%03d" % (PROP_LABEL_PREFIX, stem, index),
            "location": [round(x, 4), round(-z, 4), round(placed_z, 4)],
            "rotation": [0.0, 0.0, round(actor_yaw, 4)],
            "rotation_rule": "actor yaw = (180 - deg(angle)) % 360 (MOD X mirror, row-vector S*R*T)",
            "research_yaw_deg": round(client_yaw, 4),
            "scale": [round(sx, 4), round(sy, 4), round(sz, 4)],
            "rotation_4": row["rotation_4"],
            "flags": flags,
            "apply_hfield": apply_hfield,
            "effect": effect,
            "cast_shadow": not effect,
            "z_rule": "HFL (flags & 0x4 APPLY_HFIELD)" if apply_hfield else "table y (no APPLY_HFIELD)",
            "table_y": round(y, 4),
            "hfl_cm": round(ground, 4),
            "table_y_minus_hfl_cm": round(y - ground, 4),
            "mesh_asset": MESH_DIR + "/" + stem,
        })
    if len(rows) != 20 or len(placed) != 20:
        raise ValueError("object counts differ: rows=%d placed=%d" % (len(rows), len(placed)))

    yaw_180_rows = [row for row in placed
                    if abs((row["rotation"][2] % 360.0) - 180.0) < 0.01]
    yaw_formula_rows = [row for row in placed
                        if abs(row["rotation"][2]
                               - round((180.0 - math.degrees(row["rotation_4"][3])) % 360.0,
                                       4)) < 1e-4]
    mode_counts = {}
    for row in placed:
        mode_counts[row["model"]] = mode_counts.get(row["model"], 0) + 1
    material_records = sum(len(model["materials"]) for model in models)
    counts = {
        "rows": len(rows),
        "placed": len(placed),
        "models": len(models),
        "material_records": material_records,
        "textures": len(material_assets) + (1 if flame_material else 0),
        "mic_assets": len(material_assets),
        "flame_material": 1 if flame_material else 0,
        "apply_hfield_rows": sum(1 for row in placed if row["apply_hfield"]),
        "table_y_rows": sum(1 for row in placed if not row["apply_hfield"]),
        "effect_rows": sum(1 for row in placed if row["effect"]),
        "shadow_off_rows": sum(1 for row in placed if not row["cast_shadow"]),
        "shadow_on_rows": sum(1 for row in placed if row["cast_shadow"]),
        "yaw_180_rows": len(yaw_180_rows),
        "yaw_other_rows": len(placed) - len(yaw_180_rows),
        "yaw_formula_rows": len(yaw_formula_rows),
        "animated_models": sum(1 for model in models if model["anim"]["animated"]),
        "by_model": mode_counts,
    }
    research = json.loads(json.dumps(models, default=str))
    for model in research:
        for key in ("chr_parsed", "anim"):
            model.pop(key, None)
    plan = {
        "schema_version": 1,
        "map": MAP_ID,
        "inputs": hashes,
        "coordinate_contract": "UE location = (client x, -client z, z); z = HFL(x, client z) "
                               "when flags & 0x4 (APPLY_HFIELD, GXObject.cpp:390) else the row "
                               "table y.  No NODE_TM, no base bake: the MOD vertices are the "
                               "model-space bind pose (ANM frame-0 positions == NODE_TM pivots; "
                               "b_grass_01 quads already form the clump around the origin).",
        "rotation_contract": "actor yaw = (180 - deg(angle)) % 360 (axis (0,1,0) all 20 rows; "
                             "MOD X-mirror + row-vector S*R*T; same rule as replica_map_objects.py)",
        "material_contract": "client texture identity (LXJ-482/483/486): .tif -> __tif only + "
                             "masked (TIF flag); .tga -> dds > tga + opaque; glTF UV: TIF 1-v / "
                             "TGA raw (LXJ-583/584); material keyed by dwMtlIndex (LXJ-582); "
                             "skull_flame01 -> M_Map19_Fire (LXJ-471 M_Map17_Fire recipe)",
        "chr": chr_docs,
        "models": models,
        "material_assets": [material_assets[key] for key in sorted(material_assets)],
        "flame_material": flame_material,
        "placements": placed,
        "placement_research": {
            "z_rule": "HFL when flags & 0x4 (APPLY_HFIELD) else table y (GXObject.cpp:390)",
            "rotation_rule": "actor yaw = (180 - deg(angle)) % 360 (MOD X mirror, row-vector S*R*T)",
            "cast_shadow_rule": "not (flags & 0x2 EFFECT) (EnableAsEffect -> DisableSendShadow)",
            "flags_note": "map text flags are parsed as hex by the client (1000006 = "
                          "0x1000006 NOT_PICKABLE|APPLY_HFIELD|EFFECT); the ledger stores the "
                          "token as a decimal int; 1000006 & 4 / & 2 is identical under both "
                          "readings for every row here",
            "yaw_180_rows": len(yaw_180_rows),
            "yaw_other_rows": len(placed) - len(yaw_180_rows),
            "yaw_formula_deg": 180.0,
            "yaw_formula_rows": len(yaw_formula_rows),
            "apply_hfield_rows": counts["apply_hfield_rows"],
            "table_y_rows": counts["table_y_rows"],
            "effect_rows": counts["effect_rows"],
            "table_y_rows_detail": [
                {"line": row["source_line"], "model": row["model"],
                 "table_y": row["table_y"], "hfl_cm": row["hfl_cm"],
                 "table_y_minus_hfl_cm": row["table_y_minus_hfl_cm"]}
                for row in placed if not row["apply_hfield"]],
        },
        "anim_research": {
            "note": "ANM structure summary; playback contract = plan.anim + anim_plan.json "
                    "(LXJ-761: flame row order + water/bandi WPO; LXJ-762: grass UV sway)",
            "models": {model["name"]: model["anim"] for model in models},
        },
        "anim": anim_contract(),
        "counts": counts,
    }
    return plan


def plan_sha(plan):
    return sha256_bytes(canonical(plan).encode("utf-8"))


# ------------------------------------------------------------------------ glTF export

def convert_position(point):
    return (-point[0] * 0.01, point[1] * 0.01, point[2] * 0.01)


def convert_normal(normal):
    return (-normal[0], normal[1], normal[2])


def uv1_sets_for(stem, objects):
    """LXJ-761 TEXCOORD_1 per model (None = no UV1, e.g. hwalo01)."""
    if stem == GRASS_MODEL:
        if len(objects) != GRASS_QUADS:
            raise ValueError("b_grass_01.mod: expected %d mesh objects, got %d"
                             % (GRASS_QUADS, len(objects)))
        sets = []
        for quad, obj in enumerate(objects):
            xs = [point[0] for point in obj["positions"]]
            ys = [point[1] for point in obj["positions"]]
            mid_x = (min(xs) + max(xs)) * 0.5
            mid_y = (min(ys) + max(ys)) * 0.5
            rows = []
            for point in obj["positions"]:
                right = point[0] > mid_x
                top = point[1] > mid_y
                u = float(quad * GRASS_UV1_STRIDE + (GRASS_UV1_STRIDE - 1 if right else 0))
                rows.append((u, 1.0 if top else 0.0))
            sets.append(rows)
        return sets
    if stem == WATER_MODEL:
        if len(objects) != 1 or objects[0]["vertex_num"] != WATER_VERTICES:
            raise ValueError("19_water.mod: expected 1 mesh object with %d vertices" % WATER_VERTICES)
        return [[(float(index), 0.0) for index in range(WATER_VERTICES)]]
    if stem == BANDI_MODEL:
        if len(objects) != BANDI_QUADS:
            raise ValueError("bandi-light02.mod: expected %d mesh objects, got %d"
                             % (BANDI_QUADS, len(objects)))
        return [[(float(quad), 0.0)] * obj["vertex_num"] for quad, obj in enumerate(objects)]
    return None


def build_gltf(model_objects, source_name, records, uv1_sets=None):
    """Same conventions as export_mod_gltf.build_gltf (no NODE_TM, no base bake)."""
    import export_mod_gltf as E  # noqa: E402
    materials = []
    if records:
        for item in records:
            materials.append({
                "name": item.get("diffuse") or item.get("name") or "material",
                "doubleSided": True,
                "pbrMetallicRoughness": {"baseColorFactor": [1.0, 1.0, 1.0, 1.0]},
            })
    else:
        materials.append({
            "name": "default", "doubleSided": True,
            "pbrMetallicRoughness": {"baseColorFactor": [1.0, 1.0, 1.0, 1.0]},
        })

    def material_index_for_group(group_mtl):
        index = E.record_index_for_group(records, group_mtl)
        if index is None:
            index = len(records) - 1 - group_mtl if records else 0
        if index < 0 or index >= len(materials):
            index = 0
        return index

    def group_flip_v(group_mtl):
        index = material_index_for_group(group_mtl)
        record = records[index] if records else None
        return E.material_record_needs_v_flip(record)

    binary = bytearray()
    buffer_views = []
    accessors = []

    def add_view(raw, target=None):
        while len(binary) % 4:
            binary.append(0)
        view = {"buffer": 0, "byteOffset": len(binary), "byteLength": len(raw)}
        if target:
            view["target"] = target
        binary.extend(raw)
        buffer_views.append(view)
        return len(buffer_views) - 1

    def add_accessor(view, component_type, count, kind, extra=None):
        accessor = {"bufferView": view, "componentType": component_type, "count": count,
                    "type": kind}
        if extra:
            accessor.update(extra)
        accessors.append(accessor)
        return len(accessors) - 1

    primitives = []
    for mesh_index, mesh in enumerate(model_objects):
        vertex_num = mesh["vertex_num"]
        converted = [convert_position(point) for point in mesh["positions"]]
        raw_positions = b"".join(struct.pack("<3f", *point) for point in converted)
        pos_view = add_view(raw_positions, 34962)
        pos_min = [min(point[i] for point in converted) for i in range(3)]
        pos_max = [max(point[i] for point in converted) for i in range(3)]
        pos_acc = add_accessor(pos_view, 5126, vertex_num, "VEC3",
                               {"min": pos_min, "max": pos_max})
        raw_normals = b"".join(struct.pack("<3f", *convert_normal(normal))
                               for normal in mesh["normals"])
        norm_view = add_view(raw_normals, 34962)
        norm_acc = add_accessor(norm_view, 5126, vertex_num, "VEC3")
        triangles = mesh["triangles"]
        groups = mesh.get("groups") or [(0, 0, len(triangles))]
        uv_accessors = {}

        def uv_accessor(use_flip):
            raw_uvs = b"".join(struct.pack("<2f", u, (1.0 - v) if use_flip else v)
                               for u, v in mesh["uvs"][:vertex_num])
            while len(raw_uvs) < vertex_num * 8:
                raw_uvs += struct.pack("<2f", 0.0, 0.0)
            uv_view = add_view(raw_uvs, 34962)
            return add_accessor(uv_view, 5126, vertex_num, "VEC2")

        needed = sorted({group_flip_v(group[0]) for group in groups if group[2] > 0}) or [False]
        for use_flip in needed:
            uv_accessors[use_flip] = uv_accessor(use_flip)
        attributes = {"POSITION": pos_acc, "NORMAL": norm_acc,
                      "TEXCOORD_0": uv_accessors[needed[0]]}
        if uv1_sets is not None and uv1_sets[mesh_index] is not None:
            uv1_rows = uv1_sets[mesh_index]
            if len(uv1_rows) != vertex_num:
                raise ValueError("%s mesh %d: %d UV1 rows != %d vertices"
                                 % (source_name, mesh_index, len(uv1_rows), vertex_num))
            raw_uv1 = b"".join(struct.pack("<2f", float(u), float(v)) for u, v in uv1_rows)
            uv1_view = add_view(raw_uv1, 34962)
            attributes["TEXCOORD_1"] = add_accessor(uv1_view, 5126, vertex_num, "VEC2")
        for group_mtl, group_start, group_faces in groups:
            flat = []
            for tri in triangles[group_start:group_start + group_faces]:
                flat.extend((tri[0], tri[2], tri[1]))  # flipped winding after the X mirror
            if not flat:
                continue
            raw_indices = b"".join(struct.pack("<H", index) for index in flat)
            index_view = add_view(raw_indices, 34963)
            index_acc = add_accessor(index_view, 5123, len(flat), "SCALAR")
            primitive_attributes = dict(attributes)
            primitive_attributes["TEXCOORD_0"] = uv_accessors[group_flip_v(group_mtl)]
            primitives.append({"attributes": primitive_attributes, "indices": index_acc,
                               "material": material_index_for_group(group_mtl)})
    if not primitives:
        raise ValueError("%s has no triangles" % source_name)
    gltf = {
        "asset": {"version": "2.0",
                  "generator": "LingXuJie replica map19 objects exporter (LXJ-761)"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": model_objects[0]["name"] or "mesh", "mesh": 0}],
        "meshes": [{"name": source_name, "primitives": primitives}],
        "materials": materials,
        "bufferViews": buffer_views,
        "accessors": accessors,
        "buffers": [{"byteLength": len(binary)}],
    }
    return gltf, bytes(binary)


def model_stats(stem, gltf, encoded, uv1_sets=None):
    primitives = gltf["meshes"][0]["primitives"]
    position_accessors = sorted({item["attributes"]["POSITION"] for item in primitives})
    # Interchange duplicates a shared POSITION accessor once per primitive section (L040).
    vertices = sum(gltf["accessors"][item["attributes"]["POSITION"]]["count"]
                   for item in primitives)
    triangles = sum(gltf["accessors"][item["indices"]]["count"] // 3 for item in primitives)
    material_names = [item["name"] for item in gltf.get("materials", [])]
    used_materials = sorted({item.get("material", 0) for item in primitives})
    used_names = [material_names[index] for index in used_materials
                  if index < len(material_names)]
    lows = [min(gltf["accessors"][index]["min"][axis] for index in position_accessors)
            for axis in range(3)]
    highs = [max(gltf["accessors"][index]["max"][axis] for index in position_accessors)
             for axis in range(3)]
    uv1_expected = None
    if uv1_sets is not None:
        uv1_expected = [[float(u), float(v)] for rows in uv1_sets for u, v in rows]
    return {
        "gltf": "gltf/%s.gltf" % stem,
        "gltf_sha256": sha256_bytes(encoded),
        "bytes": len(encoded),
        "vertices": vertices,
        "triangles": triangles,
        "primitive_count": len(primitives),
        "material_names": material_names,
        "used_slot_names": [sanitize_interchange_name(name) for name in used_names],
        "bounds_min": [round(value, 6) for value in lows],
        "bounds_max": [round(value, 6) for value in highs],
        "uv1": uv1_expected is not None,
        "uv1_expected": uv1_expected,
        "uv1_primitives": None if uv1_sets is None else
            [item["attributes"].get("TEXCOORD_1") is not None for item in primitives],
    }


def convert_model(stem):
    mod_path = INPUTS[MODEL_MOD[stem] + ".mod"][0]
    parsed_mod, objects = parse_model_objects(mod_path)
    import export_mod_gltf as E  # noqa: E402
    records = E.parse_materials(mod_path)
    uv1_sets = uv1_sets_for(stem, objects)
    gltf, blob = build_gltf(objects, stem, records, uv1_sets=uv1_sets)
    gltf["buffers"][0]["uri"] = "data:application/octet-stream;base64," \
        + base64.b64encode(blob).decode("ascii")
    encoded = json.dumps(gltf, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    return stem, encoded, model_stats(stem, gltf, encoded, uv1_sets), gltf, objects, records


def exporter_equivalence(stem):
    """Our builder vs the accepted 17 exporter (export_mod_gltf.build_gltf, bake_base=False).

    Only valid for models export_mod_gltf.parse can read (no billboard flag) and whose chunks
    needs_chunk_transform leaves alone (hwalo01, 19_water).  The generator string and the
    buffer uri are ignored; everything else must match.
    """
    import export_mod_gltf as E  # noqa: E402
    mod_path = INPUTS[MODEL_MOD[stem] + ".mod"][0]
    records = E.parse_materials(mod_path)
    _parsed, objects = parse_model_objects(mod_path)
    mine_gltf, mine_blob = build_gltf(objects, stem, records)
    ref_objects = E.parse(mod_path)
    ref_gltf, ref_blob = E.build_gltf(ref_objects, stem, records, flip_v=None, bake_base=False)
    mine = json.loads(json.dumps(mine_gltf))
    ref = json.loads(json.dumps(ref_gltf))
    mine["asset"].pop("generator", None)
    ref["asset"].pop("generator", None)
    return mine == ref and mine_blob == ref_blob


def write_conversion(plan, models_stats):
    os.makedirs(GLTF_DIR, exist_ok=True)
    for stem in MODELS:
        _stem, encoded, _stats, _gltf, _objects, _records = convert_model(stem)
        with open(os.path.join(GLTF_DIR, stem + ".gltf"), "wb") as handle:
            handle.write(encoded)
    ledger = {
        "schema_version": 1,
        "map": MAP_ID,
        "plan_sha256": plan_sha(plan),
        "models": models_stats,
        "totals": {
            "models": len(models_stats),
            "primitives": sum(row["primitive_count"] for row in models_stats.values()),
            "vertices": sum(row["vertices"] for row in models_stats.values()),
            "triangles": sum(row["triangles"] for row in models_stats.values()),
        },
        "exporter_equivalence": {
            stem: exporter_equivalence(stem) for stem in EXPORTER_EQUIVALENCE_MODELS
        },
    }
    write_json(CONVERSION, ledger)
    return ledger


def prepare():
    plan = build_plan()
    write_json(PLAN, plan)
    write_json(LEDGER, {
        "schema_version": 1, "map": MAP_ID, "inputs": plan["inputs"],
        "plan_sha256": plan_sha(plan), "counts": plan["counts"],
    })
    stats = {}
    for stem in MODELS:
        _stem, _encoded, stats_row, _gltf, _objects, _records = convert_model(stem)
        stats[stem] = stats_row
    ledger = write_conversion(plan, stats)
    bake_anim()
    return plan, ledger


def mode_verify_inputs():
    hashes, mismatches = check_inputs()
    if mismatches:
        log("INPUT_HASH_MISMATCH: %d" % len(mismatches))
        log("INPUTS: FAIL (changed: %s)" % ", ".join(mismatches))
        return 1
    plan = build_plan()
    write_json(PLAN, plan)
    write_json(LEDGER, {
        "schema_version": 1, "map": MAP_ID, "inputs": hashes,
        "plan_sha256": plan_sha(plan), "counts": plan["counts"],
    })
    counts = plan["counts"]
    log("INPUT_HASH_MISMATCH: 0")
    log("OBJECT_ROWS: %d" % counts["rows"])
    log("PLACED: %d" % counts["placed"])
    log("MODELS: %d" % counts["models"])
    log("MATERIAL_RECORDS: %d" % counts["material_records"])
    log("TEXTURES: %d (MIC=%d MATERIAL=%d)"
        % (counts["textures"], counts["mic_assets"], counts["flame_material"]))
    log("APPLY_HFIELD_ROWS: %d / TABLE_Y_ROWS: %d"
        % (counts["apply_hfield_rows"], counts["table_y_rows"]))
    log("EFFECT_ROWS: %d / SHADOW_OFF_ROWS: %d / SHADOW_ON_ROWS: %d"
        % (counts["effect_rows"], counts["shadow_off_rows"], counts["shadow_on_rows"]))
    log("ROTATION_RULE: actor yaw = (180 - deg(angle)) % 360 (MOD X mirror, row-vector S*R*T)")
    log("YAW_180_ROWS: %d / YAW_OTHER_ROWS: %d / YAW_FORMULA_ROWS: %d"
        % (counts["yaw_180_rows"], counts["yaw_other_rows"], counts["yaw_formula_rows"]))
    log("ANIMATED_MODELS: %d" % counts["animated_models"])
    log("INPUTS: PASS")
    return 0


def mode_convert():
    plan, ledger = prepare()
    log("MODELS: %d" % len(ledger["models"]))
    log("GLTF_WRITTEN: %d" % len(ledger["models"]))
    log("GLTF_PRIMITIVES: %d" % ledger["totals"]["primitives"])
    log("GLTF_VERTICES: %d" % ledger["totals"]["vertices"])
    log("GLTF_TRIANGLES: %d" % ledger["totals"]["triangles"])
    uv1_models = [stem for stem in MODELS if ledger["models"][stem].get("uv1")]
    log("UV1: %d (%s)" % (len(uv1_models), ", ".join(uv1_models)))
    equivalence = ledger["exporter_equivalence"]
    ok_equiv = all(equivalence.values())
    log("EXPORTER_EQUIVALENCE: %s (%s)"
        % ("PASS" if ok_equiv else "FAIL", ", ".join(sorted(equivalence))))
    anim = read_json(ANIM_PLAN)
    texture_specs = [anim["textures"][key] for key in ANIM_TEXTURE_KEYS]
    log("ANIM_TEXTURES: %d (%s)" % (
        len(texture_specs),
        ", ".join("%s %dx%d" % (spec["name"], spec["width"], spec["height"])
                  for spec in texture_specs)))
    anim_ok = all(anim["ok"].values())
    matches = anim["matches"]
    log("ANIM_MATCH: %s (flame_uv_order %d/%d, water_vertices %dx%d, bandi_keys %s, "
        "grass_keys %s)" % (
            "PASS" if anim_ok else "FAIL", matches["flame_uv_order"], matches["flame_frames"],
            matches["water_vertices"], matches["water_frames"], matches["bandi_keys"],
            matches["grass_keys"]))
    log("PLAN_SHA256: %s" % plan_sha(plan))
    log("CONVERT: %s" % ("PASS" if ok_equiv and anim_ok else "FAIL"))
    return 0 if ok_equiv and anim_ok else 1


def mode_verify_data():
    previous_plan = None
    previous_ledger = None
    previous_anim = None
    if os.path.exists(PLAN):
        try:
            previous_plan = plan_sha(read_json(PLAN))
        except ValueError:
            previous_plan = None
    if os.path.exists(CONVERSION):
        try:
            previous_ledger = read_json(CONVERSION)
        except ValueError:
            previous_ledger = None
    if os.path.exists(ANIM_PLAN):
        try:
            previous_anim = read_json(ANIM_PLAN)
        except ValueError:
            previous_anim = None
    plan, ledger = prepare()
    changed = 0
    if previous_plan != plan_sha(plan):
        changed += 1
    if previous_ledger != ledger:
        changed += 1
    anim = read_json(ANIM_PLAN)
    if previous_anim != anim:
        changed += 1
    on_disk = 0
    for stem in MODELS:
        path = os.path.join(GLTF_DIR, stem + ".gltf")
        if os.path.exists(path) and sha256_file(path) == ledger["models"][stem]["gltf_sha256"]:
            on_disk += 1
    if on_disk != len(MODELS):
        changed += 1
    anim_on_disk = 0
    for key in ANIM_TEXTURE_KEYS:
        spec = anim["textures"][key]
        path = os.path.join(PROJECT, *spec["file"].split("/"))
        if os.path.exists(path) and sha256_file(path) == spec["sha256"]:
            anim_on_disk += 1
    if anim_on_disk != len(ANIM_TEXTURE_KEYS):
        changed += 1
    log("RERUN_CHANGED: %d" % changed)
    log("PLAN_SHA256: %s" % plan_sha(plan))
    log("GLTF_ON_DISK: %d/%d" % (on_disk, len(MODELS)))
    log("ANIM_ON_DISK: %d/%d" % (anim_on_disk, len(ANIM_TEXTURE_KEYS)))
    log("OBJECTS_PLAN_VERIFY: %s" % ("PASS" if changed == 0 else "FAIL"))
    return 0 if changed == 0 else 1


# --------------------------------------------------------------------------- UE side

def asset_exists(path):
    return bool(unreal.EditorAssetLibrary.does_asset_exist(path))


def asset_path(asset):
    return normalize_object_path(asset.get_path_name()) if asset is not None else None


def asset_registry_under(root):
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    try:
        registry.scan_paths_synchronous([root], True, False)
    except Exception:  # noqa: BLE001 - refresh only, never a hard gate
        pass
    found = {}
    try:
        entries = registry.get_assets_by_path(root, recursive=True)
    except Exception as error:  # noqa: BLE001 - report the real API problem
        log("  REGISTRY_ERROR: %s: %s" % (type(error).__name__, error))
        entries = []
    for entry in entries:
        found[normalize_object_path(entry.package_name)] = str(entry.asset_class_path.asset_name)
    return found


def current_level():
    world = unreal.EditorLevelLibrary.get_editor_world()
    if world is None:
        return None
    return world.get_path_name().split(".", 1)[0]


def make_override():
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    pipeline.set_editor_property("pipeline_display_name", "LXJ760 map19 objects no materials")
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


def material_texture_references(material):
    """Textures referenced by TextureSample expressions (works in commandlet too)."""
    try:
        expressions = unreal.MaterialEditingLibrary.get_material_expressions(material)
    except Exception as error:  # noqa: BLE001
        log("  MATERIAL_EXPRESSIONS_ERROR: %s: %s" % (type(error).__name__, error))
        return set()
    refs = set()
    for expression in expressions:
        if expression.get_class().get_name() not in (
                "MaterialExpressionTextureSample", "MaterialExpressionTextureSampleParameter2D"):
            continue
        try:
            texture = expression.get_editor_property("texture")
        except Exception:  # noqa: BLE001
            texture = None
        if texture is not None:
            refs.add(asset_path(texture))
    return refs


def connect(mel, source, source_out, target, target_in, note=""):
    if not mel.connect_material_expressions(source, source_out, target, target_in):
        raise RuntimeError("connect failed: %s.%s -> %s.%s %s"
                           % (source.get_name(), source_out or "(default)",
                              target.get_name(), target_in or "(default)", note))
    return True


def connect_property(mel, source, source_out, property_name):
    if not mel.connect_material_property(source, source_out,
                                         getattr(unreal.MaterialProperty, property_name)):
        raise RuntimeError("connect_property failed: %s.%s -> %s"
                           % (source.get_name(), source_out or "(default)", property_name))


def sheet_uv(mel, material, cols, rows, fps, uv_node, top=0):
    """The LXJ-471 frame-sheet UV graph over a 0..1 UV input (Time * fps -> cell offset)."""
    time = mel.create_material_expression(material, unreal.MaterialExpressionTime, -1600, top)
    rate = mel.create_material_expression(material, unreal.MaterialExpressionConstant,
                                          -1600, top + 120)
    rate.set_editor_property("r", float(fps))
    ticks = mel.create_material_expression(material, unreal.MaterialExpressionMultiply,
                                           -1400, top)
    counter = mel.create_material_expression(material, unreal.MaterialExpressionFloor, -1250, top)
    frames = mel.create_material_expression(material, unreal.MaterialExpressionConstant,
                                            -1250, top + 120)
    frames.set_editor_property("r", float(cols))
    col_fmod = mel.create_material_expression(material, unreal.MaterialExpressionFmod, -1050, top)
    col = mel.create_material_expression(material, unreal.MaterialExpressionDivide, -900, top)
    row_frames = mel.create_material_expression(material, unreal.MaterialExpressionDivide,
                                                -1050, top + 220)
    row_floor = mel.create_material_expression(material, unreal.MaterialExpressionFloor,
                                               -900, top + 220)
    rows_rule = mel.create_material_expression(material, unreal.MaterialExpressionConstant,
                                               -1050, top + 340)
    rows_rule.set_editor_property("r", float(rows))
    row_fmod = mel.create_material_expression(material, unreal.MaterialExpressionFmod,
                                              -750, top + 220)
    rows_minus_one = mel.create_material_expression(material, unreal.MaterialExpressionConstant,
                                                    -900, top + 340)
    rows_minus_one.set_editor_property("r", float(rows - 1))
    row_inv = mel.create_material_expression(material, unreal.MaterialExpressionSubtract,
                                             -750, top + 100)
    row = mel.create_material_expression(material, unreal.MaterialExpressionDivide,
                                         -600, top + 220)
    connect(mel, time, "", ticks, "A")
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
    # LXJ-761 row order: ANM pf00 frames 0..3 are the v HIGH half -> row = (rows-1-row_fmod)/rows
    connect(mel, rows_minus_one, "", row_inv, "A")
    connect(mel, row_fmod, "", row_inv, "B")
    connect(mel, row_inv, "", row, "A")
    connect(mel, rows_rule, "", row, "B")
    scale = mel.create_material_expression(material, unreal.MaterialExpressionConstant2Vector,
                                           -1400, top + 640)
    scale.set_editor_property("r", 1.0 / cols)
    scale.set_editor_property("g", 1.0 / rows)
    uv_mul = mel.create_material_expression(material, unreal.MaterialExpressionMultiply,
                                            -1000, top + 520)
    cell = mel.create_material_expression(material, unreal.MaterialExpressionAppendVector,
                                          -450, top + 120)
    offset = mel.create_material_expression(material, unreal.MaterialExpressionAdd, -750, top + 520)
    connect(mel, uv_node, "", uv_mul, "A")
    connect(mel, scale, "", uv_mul, "B")
    connect(mel, col, "", cell, "A")
    connect(mel, row, "", cell, "B")
    connect(mel, uv_mul, "", offset, "A")
    connect(mel, cell, "", offset, "B")
    sample = mel.create_material_expression(material, unreal.MaterialExpressionTextureSample,
                                            -300, top + 400)
    connect(mel, offset, "", sample, "UVs")
    return sample


def fire_material_texture():
    return TEXTURE_ROOT + "/" + FLAME_TEXTURE_STEM + "__dds"


def _expression_key(expression):
    return expression.get_path_name() if expression is not None else None


def _is_const(expression, value, tol=1e-4):
    if expression is None or expression.get_class().get_name() != "MaterialExpressionConstant":
        return False
    return abs(float(expression.get_editor_property("r")) - float(value)) < tol


def fire_row_order_ok(material, rows):
    """LXJ-761: row = (rows - 1 - row_fmod) / rows, i.e. ANM frame 0 samples the v high half.

    Graph walk (official MaterialEditingLibrary.get_inputs_for_material_expression):
    Subtract(A = Constant(rows - 1), B = Fmod(A, B = Constant(rows))) -> Divide(A, B =
    Constant(rows)) -> AppendVector(B) (the row half of the SubUV cell).
    """
    library = unreal.MaterialEditingLibrary
    try:
        expressions = library.get_material_expressions(material)
    except Exception as error:  # noqa: BLE001
        return False, "expressions:%s" % error

    def inputs(expression):
        try:
            return list(library.get_inputs_for_material_expression(material, expression))
        except Exception:  # noqa: BLE001
            return []

    for subtract in expressions:
        if subtract.get_class().get_name() != "MaterialExpressionSubtract":
            continue
        sub_in = inputs(subtract)
        if len(sub_in) < 2 or not _is_const(sub_in[0], rows - 1):
            continue
        fmod = sub_in[1]
        if fmod is None or fmod.get_class().get_name() != "MaterialExpressionFmod":
            continue
        fmod_in = inputs(fmod)
        if len(fmod_in) < 2 or not _is_const(fmod_in[1], rows):
            continue
        sub_key = _expression_key(subtract)
        for divide in expressions:
            if divide.get_class().get_name() != "MaterialExpressionDivide":
                continue
            div_in = inputs(divide)
            if (len(div_in) < 2 or _expression_key(div_in[0]) != sub_key
                    or not _is_const(div_in[1], rows)):
                continue
            div_key = _expression_key(divide)
            for cell in expressions:
                if cell.get_class().get_name() != "MaterialExpressionAppendVector":
                    continue
                cell_in = inputs(cell)
                if len(cell_in) >= 2 and _expression_key(cell_in[1]) == div_key:
                    return True, None
    return False, "row_order"


def fire_material_ok(material, uv_rect):
    if material is None:
        return False, "load"
    if not isinstance(material, unreal.Material):
        return False, "class"
    if material.get_editor_property("blend_mode") != unreal.BlendMode.BLEND_ADDITIVE:
        return False, "blend_mode"
    if material.get_editor_property("shading_model") != unreal.MaterialShadingModel.MSM_UNLIT:
        return False, "shading_model"
    if not bool(material.get_editor_property("two_sided")):
        return False, "two_sided"
    used = material_texture_references(material)
    if used != {normalize_object_path(fire_material_texture())}:
        return False, "textures:%s" % sorted(str(item) for item in used)
    try:
        expressions = unreal.MaterialEditingLibrary.get_material_expressions(material)
    except Exception as error:  # noqa: BLE001
        return False, "expressions:%s" % error
    vectors = []
    for expression in expressions:
        if expression.get_class().get_name() == "MaterialExpressionConstant2Vector":
            vectors.append((float(expression.get_editor_property("r")),
                            float(expression.get_editor_property("g"))))
    raw_min_u = float(uv_rect["min"][0])
    raw_min_v = float(uv_rect["min"][1])
    span_u = float(uv_rect["max"][0]) - raw_min_u
    span_v = float(uv_rect["max"][1]) - raw_min_v
    if not any(abs(a - raw_min_u) < 1e-3 and abs(b - raw_min_v) < 1e-3 for a, b in vectors):
        return False, "uv_min_constant"
    if not any(abs(a - span_u) < 1e-3 and abs(b - span_v) < 1e-3 for a, b in vectors):
        return False, "uv_span_constant"
    ok, why = fire_row_order_ok(material, int(FLAME_SHEET["rows"]))
    if not ok:
        return False, why
    return True, None


def _build_fire_material(material, uv_rect):
    """LXJ-471 M_Map17_Fire recipe + LXJ-530 raw-UV sub-region remap ((uv - min) / span)."""
    mel = unreal.MaterialEditingLibrary
    mel.delete_all_material_expressions(material)
    for expression in mel.get_material_expressions(material):
        mel.delete_material_expression(material, expression)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    material.set_editor_property("two_sided", True)
    texture = unreal.load_asset(fire_material_texture())
    if texture is None:
        raise RuntimeError("texture missing: %s" % fire_material_texture())
    raw_min_u = float(uv_rect["min"][0])
    raw_min_v = float(uv_rect["min"][1])
    span_u = float(uv_rect["max"][0]) - raw_min_u
    span_v = float(uv_rect["max"][1]) - raw_min_v
    log("  FIRE_UV_RECT min=(%.6f, %.6f) span=(%.6f, %.6f)"
        % (raw_min_u, raw_min_v, span_u, span_v))
    coord = mel.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate,
                                           -2200, 500)
    raw_min = mel.create_material_expression(material, unreal.MaterialExpressionConstant2Vector,
                                             -2200, 620)
    raw_min.set_editor_property("r", raw_min_u)
    raw_min.set_editor_property("g", raw_min_v)
    span = mel.create_material_expression(material, unreal.MaterialExpressionConstant2Vector,
                                          -2200, 720)
    span.set_editor_property("r", span_u)
    span.set_editor_property("g", span_v)
    shifted = mel.create_material_expression(material, unreal.MaterialExpressionSubtract,
                                             -2000, 560)
    connect(mel, coord, "", shifted, "A")
    connect(mel, raw_min, "", shifted, "B")
    uv_norm = mel.create_material_expression(material, unreal.MaterialExpressionDivide,
                                             -1850, 560)
    connect(mel, shifted, "", uv_norm, "A")
    connect(mel, span, "", uv_norm, "B")
    sample = sheet_uv(mel, material, FLAME_SHEET["cols"], FLAME_SHEET["rows"],
                      FLAME_SHEET["fps"], uv_norm, 0)
    sample.set_editor_property("texture", texture)
    gain = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, 0, 500)
    level = mel.create_material_expression(material, unreal.MaterialExpressionConstant, 0, 640)
    level.set_editor_property("r", float(FLAME_SHEET["emissive"]))
    connect(mel, sample, "RGB", gain, "A")
    connect(mel, level, "", gain, "B")
    mask_v = mel.create_material_expression(material, unreal.MaterialExpressionComponentMask,
                                            -600, 700)
    mask_v.set_editor_property("r", False)
    mask_v.set_editor_property("g", True)
    mask_v.set_editor_property("b", False)
    mask_v.set_editor_property("a", False)
    fade_inv = mel.create_material_expression(material, unreal.MaterialExpressionConstant,
                                              -450, 860)
    fade_inv.set_editor_property("r", 1.0 / FLAME_SHEET["bottom_fade"])
    fade_scaled = mel.create_material_expression(material, unreal.MaterialExpressionMultiply,
                                                 -300, 760)
    fade = mel.create_material_expression(material, unreal.MaterialExpressionSaturate, -150, 760)
    faded = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, 60, 660)
    connect(mel, uv_norm, "", mask_v, "")
    connect(mel, mask_v, "", fade_scaled, "A")
    connect(mel, fade_inv, "", fade_scaled, "B")
    connect(mel, fade_scaled, "", fade, "")
    connect(mel, gain, "", faded, "A")
    connect(mel, fade, "", faded, "B")
    connect_property(mel, faded, "", "MP_EMISSIVE_COLOR")
    try:
        material.set_editor_property("disable_depth_test", True)
    except Exception as error:  # noqa: BLE001
        log("  FIRE_MATERIAL_NOTE disable_depth_test: %s" % error)
    mel.layout_material_expressions(material)
    mel.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)


def ensure_fire_material(uv_rect):
    created = 0
    if asset_exists(FIRE_MATERIAL):
        material = unreal.load_asset(FIRE_MATERIAL)
        ok, why = fire_material_ok(material, uv_rect)
        if ok:
            return 0, None
        log("  FIX_FIRE_MATERIAL (%s)" % why)
        _build_fire_material(material, uv_rect)
        ok, why = fire_material_ok(unreal.load_asset(FIRE_MATERIAL), uv_rect)
        if not ok:
            return 0, "fire material still wrong: %s" % why
        return 0, None
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "M_Map19_Fire", MATERIAL_DIR, unreal.Material, unreal.MaterialFactoryNew())
    if material is None:
        return 0, "create_asset failed for M_Map19_Fire"
    created = 1
    _build_fire_material(material, uv_rect)
    ok, why = fire_material_ok(unreal.load_asset(FIRE_MATERIAL), uv_rect)
    if not ok:
        return created, "fire material wrong after create: %s" % why
    return created, None


def _texture_factory(options):
    factory = unreal.TextureFactory()
    factory.set_editor_property("create_material", False)
    factory.set_editor_property(
        "compression_settings",
        unreal.TextureCompressionSettings.TC_HDR if options.get("hdr")
        else unreal.TextureCompressionSettings.TC_DEFAULT)
    factory.set_editor_property(
        "mip_gen_settings",
        unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS if options.get("no_mips")
        else unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    return factory


def _apply_texture_options(texture, options):
    texture.set_editor_property("srgb", bool(options.get("srgb", True)))
    texture.set_editor_property("filter", unreal.TextureFilter.TF_NEAREST if options.get("nearest")
                                else unreal.TextureFilter.TF_DEFAULT)
    texture.set_editor_property(
        "compression_settings",
        unreal.TextureCompressionSettings.TC_HDR if options.get("hdr")
        else unreal.TextureCompressionSettings.TC_DEFAULT)
    texture.set_editor_property(
        "mip_gen_settings",
        unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS if options.get("no_mips")
        else unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)


def texture_ok(texture, options):
    if texture is None:
        return False, "load"
    if not isinstance(texture, unreal.Texture2D):
        return False, "class:%s" % texture.get_class().get_name()
    if bool(texture.get_editor_property("srgb")) != bool(options.get("srgb", True)):
        return False, "srgb"
    wanted_filter = (unreal.TextureFilter.TF_NEAREST if options.get("nearest")
                     else unreal.TextureFilter.TF_DEFAULT)
    if texture.get_editor_property("filter") != wanted_filter:
        return False, "filter"
    wanted_compression = (unreal.TextureCompressionSettings.TC_HDR if options.get("hdr")
                          else unreal.TextureCompressionSettings.TC_DEFAULT)
    if texture.get_editor_property("compression_settings") != wanted_compression:
        return False, "compression"
    wanted_mip = (unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS if options.get("no_mips")
                  else unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE)
    if texture.get_editor_property("mip_gen_settings") != wanted_mip:
        return False, "mip_gen"
    return True, None


def ensure_anim_texture(spec):
    asset = spec["asset"]
    name = spec["name"]
    options = spec["options"]
    if asset_exists(asset):
        texture = unreal.load_asset(asset)
        ok, why = texture_ok(texture, options)
        if ok:
            return 0, None
        log("  FIX_ANIM_TEXTURE %s (%s) -> delete + reimport" % (name, why))
        if not unreal.EditorAssetLibrary.delete_asset(asset):
            return 0, "delete_asset failed for %s" % asset
    png_path = os.path.join(PROJECT, *spec["file"].split("/"))
    if not os.path.exists(png_path):
        return 0, "anim PNG missing: %s (run --convert first)" % png_path
    task = unreal.AssetImportTask()
    task.filename = png_path
    task.destination_path = ANIM_DIR
    task.destination_name = name
    task.automated = True
    task.save = True
    task.replace_existing = False
    task.replace_existing_settings = False
    task.factory = _texture_factory(options)
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as error:  # noqa: BLE001
        return 0, "anim texture import %s: %s: %s" % (name, type(error).__name__, error)
    if not asset_exists(asset):
        return 0, "anim texture import produced nothing: %s" % name
    texture = unreal.load_asset(asset)
    _apply_texture_options(texture, options)
    unreal.EditorAssetLibrary.save_loaded_asset(texture)
    texture = unreal.load_asset(asset)
    ok, why = texture_ok(texture, options)
    if not ok:
        return 0, "anim texture options wrong after import: %s (%s)" % (name, why)
    log("  CREATED_ANIM_TEXTURE %s" % name)
    return 1, None


def _anim_master_refs(kind):
    if kind == "water":
        return {normalize_object_path(WATER_TEXTURE)}
    if kind == "grass":
        return {normalize_object_path(GRASS_SWAY_TEXTURE)}
    return {normalize_object_path(BANDI_PATH_A), normalize_object_path(BANDI_PATH_B)}


def _texture_refs_without_base_param(material):
    """material_texture_references minus the BaseTex parameter node's default texture.

    A TextureSampleParameter2D carries the engine DefaultTexture as its `texture` property until
    a default is set; that is the parameter's default, not a graph reference (the MIC sets the
    real BaseTex).  The data-texture samples are plain TextureSample nodes.
    """
    refs = set(material_texture_references(material))
    library = unreal.MaterialEditingLibrary
    try:
        base_node = library.get_material_property_input_node(
            material, unreal.MaterialProperty.MP_BASE_COLOR)
        if base_node is not None and base_node.get_class().get_name() == \
                "MaterialExpressionTextureSampleParameter2D":
            texture = base_node.get_editor_property("texture")
            if texture is not None:
                refs.discard(asset_path(texture))
    except Exception:  # noqa: BLE001
        pass
    return refs


def anim_master_ok(material, kind):
    if kind == "grass":
        return grass_master_ok(material)
    if material is None:
        return False, "load"
    if not isinstance(material, unreal.Material):
        return False, "class"
    if material.get_editor_property("blend_mode") != unreal.BlendMode.BLEND_OPAQUE:
        return False, "blend_mode"
    if not bool(material.get_editor_property("two_sided")):
        return False, "two_sided"
    library = unreal.MaterialEditingLibrary
    base_node = library.get_material_property_input_node(
        material, unreal.MaterialProperty.MP_BASE_COLOR)
    if (base_node is None
            or base_node.get_class().get_name() != "MaterialExpressionTextureSampleParameter2D"):
        return False, "base_color_node"
    if str(base_node.get_editor_property("parameter_name")) != BASE_TEX_PARAM:
        return False, "base_color_param"
    rough_node = library.get_material_property_input_node(
        material, unreal.MaterialProperty.MP_ROUGHNESS)
    if rough_node is None or rough_node.get_class().get_name() != "MaterialExpressionConstant":
        return False, "roughness_node"
    if abs(float(rough_node.get_editor_property("r")) - ANIM_BASE_ROUGHNESS) > 1e-4:
        return False, "roughness_value"
    wpo_node = library.get_material_property_input_node(
        material, unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    if wpo_node is None:
        return False, "wpo_input"
    if kind == "water":
        if wpo_node.get_class().get_name() != "MaterialExpressionAppendVector":
            return False, "wpo_node"
        wanted = (ANIM_FPS, float(WATER_FRAMES), WATER_DZ_SPAN, -WATER_DZ_MIN)
    else:
        if wpo_node.get_class().get_name() != "MaterialExpressionTransform":
            return False, "wpo_node"
        try:
            source = wpo_node.get_editor_property("transform_source_type")
            target = wpo_node.get_editor_property("transform_type")
        except Exception as error:  # noqa: BLE001
            return False, "transform_props:%s" % error
        if source != unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL:
            return False, "transform_source"
        if target != unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD:
            return False, "transform_target"
        wanted = (ANIM_FPS, float(BANDI_FRAMES), BANDI_DELTA_SPAN, -BANDI_DELTA_MIN)
    used = _texture_refs_without_base_param(material)
    if used != _anim_master_refs(kind):
        return False, "textures:%s" % sorted(str(item) for item in used)
    try:
        expressions = library.get_material_expressions(material)
    except Exception as error:  # noqa: BLE001
        return False, "expressions:%s" % error
    constants = [float(expression.get_editor_property("r")) for expression in expressions
                 if expression.get_class().get_name() == "MaterialExpressionConstant"]
    for value, label in zip(wanted, ("fps", "frames", "span", "low")):
        if not any(abs(item - value) < 1e-3 for item in constants):
            return False, "constant_%s" % label
    uv_nodes = [expression for expression in expressions
                if expression.get_class().get_name() == "MaterialExpressionTextureCoordinate"]
    if not any(int(expression.get_editor_property("coordinate_index")) == 1
               for expression in uv_nodes):
        return False, "texcoord1"
    return True, None


def _decode16(mel, material, hi_node, hi_out, lo_node, lo_out, x, y):
    """v16 = round(R*255)*256 + round(G*255); delta = v16 / 65535 * 2048 - 1024 (cm)."""
    k255 = mel.create_material_expression(material, unreal.MaterialExpressionConstant, x, y + 200)
    k255.set_editor_property("r", 255.0)
    k256 = mel.create_material_expression(material, unreal.MaterialExpressionConstant, x + 150, y + 200)
    k256.set_editor_property("r", 256.0)
    hi_scaled = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, x, y)
    connect(mel, hi_node, hi_out, hi_scaled, "A")
    connect(mel, k255, "", hi_scaled, "B")
    hi_round = mel.create_material_expression(material, unreal.MaterialExpressionRound, x + 150, y)
    connect(mel, hi_scaled, "", hi_round, "")
    hi_val = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, x + 300, y)
    connect(mel, hi_round, "", hi_val, "A")
    connect(mel, k256, "", hi_val, "B")
    lo_scaled = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, x, y + 320)
    connect(mel, lo_node, lo_out, lo_scaled, "A")
    connect(mel, k255, "", lo_scaled, "B")
    lo_round = mel.create_material_expression(material, unreal.MaterialExpressionRound, x + 150, y + 320)
    connect(mel, lo_scaled, "", lo_round, "")
    v16 = mel.create_material_expression(material, unreal.MaterialExpressionAdd, x + 450, y)
    connect(mel, hi_val, "", v16, "A")
    connect(mel, lo_round, "", v16, "B")
    k65535 = mel.create_material_expression(material, unreal.MaterialExpressionConstant, x + 450, y + 200)
    k65535.set_editor_property("r", 65535.0)
    scaled = mel.create_material_expression(material, unreal.MaterialExpressionDivide, x + 600, y)
    connect(mel, v16, "", scaled, "A")
    connect(mel, k65535, "", scaled, "B")
    kspan = mel.create_material_expression(material, unreal.MaterialExpressionConstant, x + 600, y + 200)
    kspan.set_editor_property("r", BANDI_DELTA_SPAN)
    span = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, x + 750, y)
    connect(mel, scaled, "", span, "A")
    connect(mel, kspan, "", span, "B")
    klow = mel.create_material_expression(material, unreal.MaterialExpressionConstant, x + 750, y + 200)
    klow.set_editor_property("r", -BANDI_DELTA_MIN)
    delta = mel.create_material_expression(material, unreal.MaterialExpressionSubtract, x + 900, y)
    connect(mel, span, "", delta, "A")
    connect(mel, klow, "", delta, "B")
    return delta


def _create_anim_master(asset_path, kind):
    """Base part as M_Map19_Base (BaseTex param + roughness 0.8 + two-sided) + the ANM WPO."""
    name = asset_path.rsplit("/", 1)[-1]
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(name, MATERIAL_DIR, unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        raise RuntimeError("create_asset failed for %s" % name)
    mel = unreal.MaterialEditingLibrary
    material.set_editor_property("two_sided", True)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    sample = mel.create_material_expression(material, unreal.MaterialExpressionTextureSampleParameter2D,
                                            -520, 0)
    sample.set_editor_property("parameter_name", BASE_TEX_PARAM)
    if not mel.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR):
        raise RuntimeError("connect base color failed for %s" % name)
    rough = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -520, 240)
    rough.set_editor_property("r", float(ANIM_BASE_ROUGHNESS))
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    # ---- WPO: frame = fmod(floor(Time * fps), frames); uv = ((index + 0.5) / width, (frame + 0.5) / frames)
    time = mel.create_material_expression(material, unreal.MaterialExpressionTime, -2400, 400)
    rate = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -2400, 520)
    rate.set_editor_property("r", float(ANIM_FPS))
    ticks = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -2200, 400)
    connect(mel, time, "", ticks, "A")
    connect(mel, rate, "", ticks, "B")
    counter = mel.create_material_expression(material, unreal.MaterialExpressionFloor, -2050, 400)
    connect(mel, ticks, "", counter, "")
    frames = BANDI_FRAMES if kind == "bandi" else WATER_FRAMES
    width = BANDI_QUADS if kind == "bandi" else WATER_VERTICES
    frames_c = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -2050, 520)
    frames_c.set_editor_property("r", float(frames))
    frame = mel.create_material_expression(material, unreal.MaterialExpressionFmod, -1900, 400)
    connect(mel, counter, "", frame, "A")
    connect(mel, frames_c, "", frame, "B")
    uv1 = mel.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate,
                                         -2400, 680)
    uv1.set_editor_property("coordinate_index", 1)
    index_mask = mel.create_material_expression(material, unreal.MaterialExpressionComponentMask,
                                                -2200, 680)
    index_mask.set_editor_property("r", True)
    index_mask.set_editor_property("g", False)
    index_mask.set_editor_property("b", False)
    index_mask.set_editor_property("a", False)
    connect(mel, uv1, "", index_mask, "")
    half = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -2050, 800)
    half.set_editor_property("r", 0.5)
    idx_half = mel.create_material_expression(material, unreal.MaterialExpressionAdd, -1900, 680)
    connect(mel, index_mask, "", idx_half, "A")
    connect(mel, half, "", idx_half, "B")
    width_c = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -1900, 800)
    width_c.set_editor_property("r", float(width))
    u = mel.create_material_expression(material, unreal.MaterialExpressionDivide, -1750, 680)
    connect(mel, idx_half, "", u, "A")
    connect(mel, width_c, "", u, "B")
    frame_half = mel.create_material_expression(material, unreal.MaterialExpressionAdd, -1750, 400)
    connect(mel, frame, "", frame_half, "A")
    connect(mel, half, "", frame_half, "B")
    v = mel.create_material_expression(material, unreal.MaterialExpressionDivide, -1600, 400)
    connect(mel, frame_half, "", v, "A")
    connect(mel, frames_c, "", v, "B")
    uvtex = mel.create_material_expression(material, unreal.MaterialExpressionAppendVector, -1450, 520)
    connect(mel, u, "", uvtex, "A")
    connect(mel, v, "", uvtex, "B")
    texture_a_path = WATER_TEXTURE if kind == "water" else BANDI_PATH_A
    texture_a = unreal.load_asset(texture_a_path)
    if texture_a is None:
        raise RuntimeError("anim texture missing: %s" % texture_a_path)
    sample_data = mel.create_material_expression(material, unreal.MaterialExpressionTextureSample,
                                                 -1250, 520)
    sample_data.set_editor_property("texture", texture_a)
    connect(mel, uvtex, "", sample_data, "UVs")
    if kind == "water":
        kspan = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -1000, 400)
        kspan.set_editor_property("r", WATER_DZ_SPAN)
        dz_scaled = mel.create_material_expression(material, unreal.MaterialExpressionMultiply,
                                                   -850, 400)
        connect(mel, sample_data, "R", dz_scaled, "A")
        connect(mel, kspan, "", dz_scaled, "B")
        klow = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -850, 520)
        klow.set_editor_property("r", -WATER_DZ_MIN)
        dz = mel.create_material_expression(material, unreal.MaterialExpressionSubtract, -700, 400)
        connect(mel, dz_scaled, "", dz, "A")
        connect(mel, klow, "", dz, "B")
        zero = mel.create_material_expression(material, unreal.MaterialExpressionConstant2Vector,
                                              -700, 520)
        zero.set_editor_property("r", 0.0)
        zero.set_editor_property("g", 0.0)
        wpo = mel.create_material_expression(material, unreal.MaterialExpressionAppendVector,
                                             -400, 400)
        connect(mel, zero, "", wpo, "A")
        connect(mel, dz, "", wpo, "B")
        if not mel.connect_material_property(
                wpo, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
            raise RuntimeError("connect WPO failed for %s" % name)
    else:
        texture_b = unreal.load_asset(BANDI_PATH_B)
        if texture_b is None:
            raise RuntimeError("anim texture missing: %s" % BANDI_PATH_B)
        sample_b = mel.create_material_expression(material, unreal.MaterialExpressionTextureSample,
                                                  -1250, 1100)
        sample_b.set_editor_property("texture", texture_b)
        connect(mel, uvtex, "", sample_b, "UVs")
        dx = _decode16(mel, material, sample_data, "R", sample_data, "G", -1000, 400)
        dz = _decode16(mel, material, sample_data, "B", sample_data, "A", -1000, 800)
        dy = _decode16(mel, material, sample_b, "R", sample_b, "G", -1000, 1200)
        neg_one = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -100, 520)
        neg_one.set_editor_property("r", -1.0)
        neg_dx = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, 60, 400)
        connect(mel, dx, "", neg_dx, "A")
        connect(mel, neg_one, "", neg_dx, "B")
        xy = mel.create_material_expression(material, unreal.MaterialExpressionAppendVector, 220, 400)
        connect(mel, neg_dx, "", xy, "A")
        connect(mel, dz, "", xy, "B")
        local = mel.create_material_expression(material, unreal.MaterialExpressionAppendVector, 380, 400)
        connect(mel, xy, "", local, "A")
        connect(mel, dy, "", local, "B")
        transform = mel.create_material_expression(material, unreal.MaterialExpressionTransform, 540, 400)
        transform.set_editor_property(
            "transform_source_type", unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL)
        transform.set_editor_property(
            "transform_type", unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD)
        connect(mel, local, "", transform, "")
        if not mel.connect_material_property(
                transform, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET):
            raise RuntimeError("connect WPO failed for %s" % name)
    mel.layout_material_expressions(material)
    mel.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material


def grass_master_ok(material):
    """LXJ-762 masked sway master: M_Map19_Masked clone + UV0 shift from T_Map19_GrassSway."""
    if material is None:
        return False, "load"
    if not isinstance(material, unreal.Material):
        return False, "class"
    if material.get_editor_property("blend_mode") != unreal.BlendMode.BLEND_MASKED:
        return False, "blend_mode"
    if not bool(material.get_editor_property("two_sided")):
        return False, "two_sided"
    try:
        clip = float(material.get_editor_property("opacity_mask_clip_value"))
    except Exception as error:  # noqa: BLE001
        return False, "clip_prop:%s" % error
    if abs(clip - GRASS_MASK_CLIP) > 1e-4:
        return False, "opacity_mask_clip"
    library = unreal.MaterialEditingLibrary
    base_node = library.get_material_property_input_node(
        material, unreal.MaterialProperty.MP_BASE_COLOR)
    if (base_node is None
            or base_node.get_class().get_name() != "MaterialExpressionTextureSampleParameter2D"):
        return False, "base_color_node"
    if str(base_node.get_editor_property("parameter_name")) != BASE_TEX_PARAM:
        return False, "base_color_param"
    mask_node = library.get_material_property_input_node(
        material, unreal.MaterialProperty.MP_OPACITY_MASK)
    if (mask_node is None
            or mask_node.get_class().get_name() != "MaterialExpressionTextureSampleParameter2D"):
        return False, "opacity_mask_node"
    if str(mask_node.get_editor_property("parameter_name")) != BASE_TEX_PARAM:
        return False, "opacity_mask_param"
    if _expression_key(mask_node) != _expression_key(base_node):
        return False, "opacity_mask_not_base"
    rough_node = library.get_material_property_input_node(
        material, unreal.MaterialProperty.MP_ROUGHNESS)
    if rough_node is None or rough_node.get_class().get_name() != "MaterialExpressionConstant":
        return False, "roughness_node"
    if abs(float(rough_node.get_editor_property("r")) - ANIM_BASE_ROUGHNESS) > 1e-4:
        return False, "roughness_value"
    if library.get_material_property_input_node(
            material, unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET) is not None:
        return False, "unexpected_wpo"
    used = _texture_refs_without_base_param(material)
    if used != _anim_master_refs("grass"):
        return False, "textures:%s" % sorted(str(item) for item in used)
    try:
        expressions = library.get_material_expressions(material)
        uv_inputs = list(library.get_inputs_for_material_expression(material, base_node))
    except Exception as error:  # noqa: BLE001
        return False, "expressions:%s" % error
    constants = [float(expression.get_editor_property("r")) for expression in expressions
                 if expression.get_class().get_name() == "MaterialExpressionConstant"]
    for value, label in ((ANIM_FPS, "fps"), (float(GRASS_FRAMES), "frames"),
                         (float(GRASS_SWAY_WIDTH), "width"), (0.5, "half"),
                         (GRASS_DU_SPAN, "span")):
        if not any(abs(item - value) < 1e-4 for item in constants):
            return False, "constant_%s" % label
    uv_nodes = [expression for expression in expressions
                if expression.get_class().get_name() == "MaterialExpressionTextureCoordinate"]
    indices = {int(expression.get_editor_property("coordinate_index")) for expression in uv_nodes}
    if 0 not in indices or 1 not in indices:
        return False, "texcoord:%s" % sorted(indices)
    if (not uv_inputs or uv_inputs[0] is None
            or uv_inputs[0].get_class().get_name() != "MaterialExpressionAdd"):
        return False, "base_uv_input"
    return True, None


def _create_grass_master(asset_path):
    """Masked clone of M_Map19_Masked + UV0 shift: UV0 += (R(T_Map19_GrassSway)*0.0625*UV1.y, 0)."""
    name = asset_path.rsplit("/", 1)[-1]
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(name, MATERIAL_DIR, unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        raise RuntimeError("create_asset failed for %s" % name)
    mel = unreal.MaterialEditingLibrary
    material.set_editor_property("two_sided", True)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    material.set_editor_property("opacity_mask_clip_value", GRASS_MASK_CLIP)
    # ---- frame = fmod(floor(Time * fps), frames); uv = ((TexCoord1.x + 0.5) / 448, (frame + 0.5) / 80)
    time = mel.create_material_expression(material, unreal.MaterialExpressionTime, -2200, 0)
    rate = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -2200, 120)
    rate.set_editor_property("r", float(ANIM_FPS))
    ticks = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -2000, 0)
    connect(mel, time, "", ticks, "A")
    connect(mel, rate, "", ticks, "B")
    counter = mel.create_material_expression(material, unreal.MaterialExpressionFloor, -1850, 0)
    connect(mel, ticks, "", counter, "")
    frames_c = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -1850, 120)
    frames_c.set_editor_property("r", float(GRASS_FRAMES))
    frame = mel.create_material_expression(material, unreal.MaterialExpressionFmod, -1700, 0)
    connect(mel, counter, "", frame, "A")
    connect(mel, frames_c, "", frame, "B")
    uv1 = mel.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate,
                                         -2200, 260)
    uv1.set_editor_property("coordinate_index", 1)
    mask_r = mel.create_material_expression(material, unreal.MaterialExpressionComponentMask,
                                            -2000, 260)
    mask_r.set_editor_property("r", True)
    mask_r.set_editor_property("g", False)
    mask_r.set_editor_property("b", False)
    mask_r.set_editor_property("a", False)
    connect(mel, uv1, "", mask_r, "")
    mask_g = mel.create_material_expression(material, unreal.MaterialExpressionComponentMask,
                                            -2000, 380)
    mask_g.set_editor_property("r", False)
    mask_g.set_editor_property("g", True)
    mask_g.set_editor_property("b", False)
    mask_g.set_editor_property("a", False)
    connect(mel, uv1, "", mask_g, "")
    half = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -1850, 500)
    half.set_editor_property("r", 0.5)
    idx_half = mel.create_material_expression(material, unreal.MaterialExpressionAdd, -1700, 260)
    connect(mel, mask_r, "", idx_half, "A")
    connect(mel, half, "", idx_half, "B")
    width_c = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -1700, 380)
    width_c.set_editor_property("r", float(GRASS_SWAY_WIDTH))
    u = mel.create_material_expression(material, unreal.MaterialExpressionDivide, -1550, 260)
    connect(mel, idx_half, "", u, "A")
    connect(mel, width_c, "", u, "B")
    frame_half = mel.create_material_expression(material, unreal.MaterialExpressionAdd, -1550, 0)
    connect(mel, frame, "", frame_half, "A")
    connect(mel, half, "", frame_half, "B")
    v = mel.create_material_expression(material, unreal.MaterialExpressionDivide, -1400, 0)
    connect(mel, frame_half, "", v, "A")
    connect(mel, frames_c, "", v, "B")
    uvtex = mel.create_material_expression(material, unreal.MaterialExpressionAppendVector, -1250, 120)
    connect(mel, u, "", uvtex, "A")
    connect(mel, v, "", uvtex, "B")
    texture = unreal.load_asset(GRASS_SWAY_TEXTURE)
    if texture is None:
        raise RuntimeError("anim texture missing: %s" % GRASS_SWAY_TEXTURE)
    sway = mel.create_material_expression(material, unreal.MaterialExpressionTextureSample, -1050, 120)
    sway.set_editor_property("texture", texture)
    connect(mel, uvtex, "", sway, "UVs")
    kspan = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -850, 0)
    kspan.set_editor_property("r", GRASS_DU_SPAN)
    du_scaled = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -700, 120)
    connect(mel, sway, "R", du_scaled, "A")
    connect(mel, kspan, "", du_scaled, "B")
    du = mel.create_material_expression(material, unreal.MaterialExpressionMultiply, -550, 120)
    connect(mel, du_scaled, "", du, "A")
    connect(mel, mask_g, "", du, "B")
    zero = mel.create_material_expression(material, unreal.MaterialExpressionConstant, -550, 260)
    zero.set_editor_property("r", 0.0)
    shift = mel.create_material_expression(material, unreal.MaterialExpressionAppendVector, -400, 120)
    connect(mel, du, "", shift, "A")
    connect(mel, zero, "", shift, "B")
    coord0 = mel.create_material_expression(material, unreal.MaterialExpressionTextureCoordinate,
                                            -400, 260)
    shifted = mel.create_material_expression(material, unreal.MaterialExpressionAdd, -250, 180)
    connect(mel, coord0, "", shifted, "A")
    connect(mel, shift, "", shifted, "B")
    sample = mel.create_material_expression(material, unreal.MaterialExpressionTextureSampleParameter2D,
                                            0, 0)
    sample.set_editor_property("parameter_name", BASE_TEX_PARAM)
    connect(mel, shifted, "", sample, "UVs")
    if not mel.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR):
        raise RuntimeError("connect base color failed for %s" % name)
    if not mel.connect_material_property(sample, "A", unreal.MaterialProperty.MP_OPACITY_MASK):
        raise RuntimeError("connect opacity mask failed for %s" % name)
    rough = mel.create_material_expression(material, unreal.MaterialExpressionConstant, 0, 240)
    rough.set_editor_property("r", float(ANIM_BASE_ROUGHNESS))
    mel.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mel.layout_material_expressions(material)
    mel.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material


def ensure_anim_master(asset_path, kind):
    name = asset_path.rsplit("/", 1)[-1]
    if asset_exists(asset_path):
        material = unreal.load_asset(asset_path)
        ok, why = anim_master_ok(material, kind)
        if ok:
            return 0, None
        log("  FIX_ANIM_MASTER %s (%s) -> delete + recreate" % (name, why))
        if not unreal.EditorAssetLibrary.delete_asset(asset_path):
            return 0, "delete_asset failed for %s" % asset_path
    try:
        if kind == "grass":
            _create_grass_master(asset_path)
        else:
            _create_anim_master(asset_path, kind)
    except Exception as error:  # noqa: BLE001
        return 0, "create anim master %s: %s: %s" % (name, type(error).__name__, error)
    ok, why = anim_master_ok(unreal.load_asset(asset_path), kind)
    if not ok:
        return 0, "anim master still wrong after create: %s (%s)" % (asset_path, why)
    log("  CREATED_ANIM_MASTER %s kind=%s" % (name, kind))
    return 1, None


def mic_ok(mic, master_path, texture_path):
    if mic is None or not isinstance(mic, unreal.MaterialInstanceConstant):
        return False, "class"
    parent = mic.get_editor_property("parent")
    if asset_path(parent) != normalize_object_path(master_path):
        return False, "parent"
    texture = unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(
        mic, BASE_TEX_PARAM)
    if asset_path(texture) != normalize_object_path(texture_path):
        return False, "base_tex"
    return True, None


def ensure_mic(entry):
    asset = entry["asset"]
    name = entry["name"]
    master = unreal.load_asset(entry["master"])
    texture = unreal.load_asset(entry["texture_asset"])
    if master is None:
        raise RuntimeError("master material missing: %s" % entry["master"])
    if texture is None:
        raise RuntimeError("texture asset missing: %s" % entry["texture_asset"])
    library = unreal.MaterialEditingLibrary
    if asset_exists(asset):
        mic = unreal.load_asset(asset)
        ok, why = mic_ok(mic, entry["master"], entry["texture_asset"])
        if ok:
            return 0, None
        log("  FIX_MIC %s (%s)" % (name, why))
        library.set_material_instance_parent(mic, master)
        library.set_material_instance_texture_parameter_value(mic, BASE_TEX_PARAM, texture)
        unreal.EditorAssetLibrary.save_loaded_asset(mic)
        ok, why = mic_ok(unreal.load_asset(asset), entry["master"], entry["texture_asset"])
        if not ok:
            return 0, "mic still wrong: %s (%s)" % (asset, why)
        return 0, None
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mic = tools.create_asset(name, MATERIAL_DIR, unreal.MaterialInstanceConstant,
                             unreal.MaterialInstanceConstantFactoryNew())
    if mic is None:
        return 0, "create_asset failed for %s" % name
    library.set_material_instance_parent(mic, master)
    library.set_material_instance_texture_parameter_value(mic, BASE_TEX_PARAM, texture)
    unreal.EditorAssetLibrary.save_loaded_asset(mic)
    ok, why = mic_ok(unreal.load_asset(asset), entry["master"], entry["texture_asset"])
    if not ok:
        return 0, "mic wrong after create: %s (%s)" % (asset, why)
    return 1, None


def load_mesh_ledger():
    if os.path.exists(MESH_LEDGER):
        try:
            data = read_json(MESH_LEDGER)
            if isinstance(data, dict):
                return data
        except ValueError:
            pass
    return {}


def import_mesh(stem):
    """Import the glTF unless the asset exists and was imported from the same glTF bytes.

    Returns (made, problem, reimported): made=1 whenever the mesh was (re)imported.
    The sha ledger (mesh_imports.json) is how LXJ-761 re-imports the UV1 meshes in place
    (replace_existing=True, same convention as replica_map_fx.ensure_meshes).
    """
    asset = MESH_DIR + "/" + stem
    gltf_path = os.path.join(GLTF_DIR, stem + ".gltf")
    if not os.path.exists(gltf_path):
        return 0, "gltf missing: %s (run --convert first)" % gltf_path, False
    gltf_sha = sha256_file(gltf_path)
    ledger = load_mesh_ledger()
    exists = asset_exists(asset)
    if exists and ledger.get(stem) == gltf_sha:
        mesh = unreal.load_asset(asset)
        if mesh is not None and isinstance(mesh, unreal.StaticMesh):
            return 0, None, False
    task = unreal.AssetImportTask()
    task.filename = gltf_path
    task.destination_path = MESH_DIR
    task.destination_name = stem
    task.automated = True
    task.save = True
    task.replace_existing = bool(exists)
    task.replace_existing_settings = False
    task.set_editor_property("options", make_override())
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as error:  # noqa: BLE001
        return 0, "import_asset_tasks: %s: %s" % (type(error).__name__, error), False
    mesh = unreal.load_asset(asset)
    if mesh is None or not isinstance(mesh, unreal.StaticMesh):
        return 0, "import failed: %s" % asset, False
    ledger[stem] = gltf_sha
    write_json(MESH_LEDGER, ledger)
    return 1, None, exists


def mesh_slots(mesh):
    slots = mesh.get_editor_property("static_materials")
    rows = []
    for slot in slots:
        name = str(slot.get_editor_property("material_slot_name"))
        material = slot.get_editor_property("material_interface")
        rows.append((name, asset_path(material)))
    return rows


def bind_slots(model):
    mesh = unreal.load_asset(model["mesh_asset"])
    if mesh is None or not isinstance(mesh, unreal.StaticMesh):
        return 0, ["mesh missing: %s" % model["mesh_asset"]]
    by_name = {}
    for material in model["materials"]:
        by_name[material["slot_name"]] = material["material_asset"]
        by_name[material["slot_name"].lower()] = material["material_asset"]
    slots = mesh_slots(mesh)
    changed = 0
    problems = []
    for index, (name, current) in enumerate(slots):
        material_path = by_name.get(name) or by_name.get(name.lower())
        if material_path is None:
            problems.append("%s slot %d %r has no planned material" % (model["name"], index, name))
            continue
        material = unreal.load_asset(material_path)
        if material is None:
            problems.append("%s slot %d material missing %s"
                            % (model["name"], index, material_path))
            continue
        if current != normalize_object_path(material_path):
            mesh.set_material(index, material)
            changed += 1
    if changed:
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    after = mesh_slots(mesh)
    for index, (name, current) in enumerate(after):
        material_path = by_name.get(name) or by_name.get(name.lower())
        if material_path is None or current != normalize_object_path(material_path):
            problems.append("%s slot %d not bound to planned material (%s -> %s)"
                            % (model["name"], index, name, current))
    return changed, problems


def verify_assets(plan, subset=None, check_geometry=True):
    problems = []
    mesh_present = 0
    mic_present = 0
    flame_ok = True
    anim_textures_ok = 0
    anim_texture_total = len(ANIM_TEXTURE_KEYS)
    anim_masters_ok = 0
    anim_ledger = None
    if os.path.exists(ANIM_PLAN):
        try:
            anim_ledger = read_json(ANIM_PLAN)
        except ValueError:
            anim_ledger = None
    if anim_ledger is None:
        problems.append("anim plan missing: %s (run --convert first)" % ANIM_PLAN)
    else:
        for key in ANIM_TEXTURE_KEYS:
            spec = anim_ledger["textures"].get(key)
            if spec is None:
                problems.append("anim texture %s missing from anim plan" % key)
                continue
            texture = unreal.load_asset(spec["asset"]) if asset_exists(spec["asset"]) else None
            ok, why = texture_ok(texture, spec["options"])
            if ok:
                anim_textures_ok += 1
            else:
                problems.append("anim texture %s: %s" % (spec["asset"], why))
    for kind, master_path in ANIM_MASTERS:
        material = unreal.load_asset(master_path) if asset_exists(master_path) else None
        ok, why = anim_master_ok(material, kind)
        if ok:
            anim_masters_ok += 1
        else:
            problems.append("anim master %s: %s" % (master_path, why))
    model_names = [model["name"] for model in plan["models"]
                   if subset is None or model["name"] in subset]
    conversion = read_json(CONVERSION)["models"] if os.path.exists(CONVERSION) else {}
    for entry in plan["material_assets"]:
        mic = unreal.load_asset(entry["asset"]) if asset_exists(entry["asset"]) else None
        ok, why = mic_ok(mic, entry["master"], entry["texture_asset"])
        if ok:
            mic_present += 1
        else:
            problems.append("MIC %s: %s" % (entry["asset"], why))
    flame = plan.get("flame_material")
    if flame:
        material = unreal.load_asset(flame["asset"]) if asset_exists(flame["asset"]) else None
        ok, why = fire_material_ok(material, flame.get("uv_rect") or {"min": [0, 0], "max": [1, 1]})
        if not ok:
            flame_ok = False
            problems.append("fire material %s: %s" % (flame["asset"], why))
    uv_detail = {}
    uv_problem = 0
    for model in plan["models"]:
        if model["name"] not in model_names:
            continue
        stem = model["name"]
        mesh = unreal.load_asset(model["mesh_asset"]) if asset_exists(model["mesh_asset"]) \
            else None
        if mesh is None or not isinstance(mesh, unreal.StaticMesh):
            problems.append("mesh missing: %s" % model["mesh_asset"])
            continue
        mesh_present += 1
        slots = mesh_slots(mesh)
        expected = {}
        for material in model["materials"]:
            expected[material["slot_name"]] = material["material_asset"]
        if not slots:
            problems.append("%s has no material slots" % stem)
        for index, (name, current) in enumerate(slots):
            material_path = expected.get(name)
            if material_path is None or current != normalize_object_path(material_path):
                problems.append("%s slot %d wrong: %s -> %s (expected %s)"
                                % (stem, index, name, current, material_path))
        if check_geometry and stem in conversion:
            expected_slots = sorted(set(conversion[stem]["used_slot_names"]))
            actual_names = sorted(set(name for name, _current in slots))
            if actual_names != expected_slots:
                problems.append("%s slot names %s != %s" % (stem, actual_names, expected_slots))
            try:
                description = mesh.get_static_mesh_description(0)
                vertex_count = description.get_vertex_count()
                triangle_count = description.get_triangle_count()
                if vertex_count != conversion[stem]["vertices"]:
                    problems.append("%s vertices %d != %d"
                                    % (stem, vertex_count, conversion[stem]["vertices"]))
                if triangle_count != conversion[stem]["triangles"]:
                    problems.append("%s triangles %d != %d"
                                    % (stem, triangle_count, conversion[stem]["triangles"]))
                bounds = mesh.get_bounds()
                got_min = [bounds.origin.x - bounds.box_extent.x,
                           bounds.origin.y - bounds.box_extent.y,
                           bounds.origin.z - bounds.box_extent.z]
                got_max = [bounds.origin.x + bounds.box_extent.x,
                           bounds.origin.y + bounds.box_extent.y,
                           bounds.origin.z + bounds.box_extent.z]
                lo = conversion[stem]["bounds_min"]
                hi = conversion[stem]["bounds_max"]
                exp_min = [lo[0] * 100.0, lo[2] * 100.0, lo[1] * 100.0]
                exp_max = [hi[0] * 100.0, hi[2] * 100.0, hi[1] * 100.0]
                if any(abs(a - b) > 2.0 for a, b in zip(got_min, exp_min)) or any(
                        abs(a - b) > 2.0 for a, b in zip(got_max, exp_max)):
                    problems.append("%s local bounds %s..%s != %s..%s"
                                    % (stem, [round(v, 2) for v in got_min],
                                       [round(v, 2) for v in got_max],
                                       [round(v, 2) for v in exp_min],
                                       [round(v, 2) for v in exp_max]))
            except Exception as error:  # noqa: BLE001
                problems.append("%s geometry API: %s: %s" % (stem, type(error).__name__, error))
            # LXJ-761 UV channels: 2 for the animated meshes (UV1 values), 1 for hwalo01
            try:
                editor_mesh = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
                if editor_mesh is None:
                    raise RuntimeError("StaticMeshEditorSubsystem is not available")
                channels = int(editor_mesh.get_num_uv_channels(mesh, 0))
                expected_uv1 = conversion[stem].get("uv1_expected")
                want_channels = 2 if expected_uv1 else 1
                if channels != want_channels:
                    uv_problem += 1
                    problems.append("%s UV channels %d != %d" % (stem, channels, want_channels))
                pairs = set()
                bad = 0
                if expected_uv1:
                    desc_uv = mesh.get_static_mesh_description(0)
                    for triangle_id in range(desc_uv.get_triangle_count()):
                        instances = desc_uv.get_triangle_vertex_instances(
                            unreal.TriangleID(triangle_id))
                        for instance in instances:
                            vertex_id = desc_uv.get_vertex_instance_vertex(instance).id_value
                            uv = desc_uv.get_vertex_instance_uv(instance, 1)
                            pairs.add((round(uv.x, 3), round(uv.y, 3)))
                            if (vertex_id < 0 or vertex_id >= len(expected_uv1)
                                    or abs(uv.x - expected_uv1[vertex_id][0]) > 1e-3
                                    or abs(uv.y - expected_uv1[vertex_id][1]) > 1e-3):
                                bad += 1
                    if bad:
                        uv_problem += 1
                        problems.append("%s UV1 mismatched corners: %d" % (stem, bad))
                uv_detail[stem] = {"channels": channels, "pairs": len(pairs), "bad": bad}
            except Exception as error:  # noqa: BLE001
                uv_problem += 1
                problems.append("%s UV check API: %s: %s" % (stem, type(error).__name__, error))
    expected_assets = {model["mesh_asset"] for model in plan["models"]}
    expected_assets.update(entry["asset"] for entry in plan["material_assets"])
    if plan.get("flame_material"):
        expected_assets.add(plan["flame_material"]["asset"])
    expected_assets.update(master_path for _kind, master_path in ANIM_MASTERS)
    if anim_ledger:
        expected_assets.update(spec["asset"] for spec in anim_ledger["textures"].values())
    registry = asset_registry_under(ASSET_ROOT) if unreal is not None else {}
    expected_norm = {normalize_object_path(item) for item in expected_assets}
    registry_norm = {normalize_object_path(item) for item in registry}
    missing = sorted(expected_norm - registry_norm)
    extra = sorted(registry_norm - expected_norm)
    for item in missing:
        problems.append("registry missing %s" % item)
    for item in extra:
        problems.append("registry extra %s" % item)
    uv_summary = "skipped"
    if uv_detail:
        units = {GRASS_MODEL: "pairs", WATER_MODEL: "verts", BANDI_MODEL: "quads"}
        order = [GRASS_MODEL, WATER_MODEL, BANDI_MODEL]
        order += [stem for stem in sorted(uv_detail) if stem not in order]
        parts = []
        for stem in order:
            if stem not in uv_detail:
                continue
            info = uv_detail[stem]
            if info["channels"] == 1 and stem not in units:
                parts.append("%s channels=%d" % (stem, info["channels"]))
            else:
                parts.append("%s %d %s" % (stem, info["pairs"], units.get(stem, "pairs")))
        uv_summary = " / ".join(parts)
    return {"models": len(model_names), "mesh_present": mesh_present,
            "mic_present": mic_present, "flame_ok": flame_ok,
            "anim_textures_ok": anim_textures_ok, "anim_texture_total": anim_texture_total,
            "anim_masters_ok": anim_masters_ok, "anim_master_total": len(ANIM_MASTERS),
            "registry": {"expected": len(expected_norm), "found": len(registry_norm),
                         "missing": len(missing), "extra": len(extra)},
            "uv": uv_detail, "uv_summary": uv_summary, "uv_problem": uv_problem,
            "problems": problems}


def mode_build_assets():
    if unreal is None:
        log("ASSETS_BUILD: FAIL (needs the editor)")
        return 1
    try:
        plan, _ledger = prepare()
    except Exception as error:  # noqa: BLE001
        log("ASSETS_BUILD: FAIL (data side: %s: %s)" % (type(error).__name__, error))
        return 1
    failures = []
    anim_textures_created = 0
    anim_masters_created = 0
    anim_ledger = None
    if os.path.exists(ANIM_PLAN):
        try:
            anim_ledger = read_json(ANIM_PLAN)
        except ValueError:
            anim_ledger = None
    if anim_ledger is None:
        failures.append("anim plan missing: %s" % ANIM_PLAN)
    else:
        for key in ANIM_TEXTURE_KEYS:
            spec = anim_ledger["textures"].get(key)
            if spec is None:
                failures.append("anim texture %s missing from anim plan" % key)
                continue
            try:
                made, problem = ensure_anim_texture(spec)
                anim_textures_created += made
                if problem:
                    failures.append(problem)
            except Exception as error:  # noqa: BLE001
                failures.append("anim texture %s: %s: %s"
                                % (spec["asset"], type(error).__name__, error))
    for kind, master_path in ANIM_MASTERS:
        try:
            made, problem = ensure_anim_master(master_path, kind)
            anim_masters_created += made
            if problem:
                failures.append(problem)
        except Exception as error:  # noqa: BLE001
            failures.append("anim master %s: %s: %s"
                            % (master_path, type(error).__name__, error))
    mics_created = 0
    mesh_imported = 0
    mesh_reimported = 0
    slots_changed = 0
    for entry in plan["material_assets"]:
        try:
            made, problem = ensure_mic(entry)
            mics_created += made
            if problem:
                failures.append(problem)
        except Exception as error:  # noqa: BLE001
            failures.append("MIC %s: %s: %s" % (entry["asset"], type(error).__name__, error))
    fire_created = 0
    if plan.get("flame_material"):
        try:
            fire_created, problem = ensure_fire_material(plan["flame_material"]["uv_rect"])
            if problem:
                failures.append(problem)
        except Exception as error:  # noqa: BLE001
            failures.append("fire material: %s: %s" % (type(error).__name__, error))
    for model in plan["models"]:
        try:
            made, problem, reimported = import_mesh(model["name"])
            mesh_imported += made
            if reimported:
                mesh_reimported += 1
            if problem:
                failures.append(problem)
        except Exception as error:  # noqa: BLE001
            failures.append("mesh %s: %s: %s" % (model["name"], type(error).__name__, error))
    for model in plan["models"]:
        try:
            count, problems = bind_slots(model)
            slots_changed += count
            failures.extend(problems)
        except Exception as error:  # noqa: BLE001
            failures.append("slots %s: %s: %s" % (model["name"], type(error).__name__, error))
    result = verify_assets(plan, check_geometry=True)
    manifest = {
        "schema_version": 1, "map": MAP_ID,
        "meshes": sorted({model["mesh_asset"] for model in plan["models"]}),
        "mics": sorted({entry["asset"] for entry in plan["material_assets"]}),
        "flame_material": plan["flame_material"]["asset"] if plan.get("flame_material") else None,
        "anim_textures": sorted(spec["asset"] for spec in anim_ledger["textures"].values())
        if anim_ledger else [],
        "anim_masters": sorted(master_path for _kind, master_path in ANIM_MASTERS),
        "plan_sha256": plan_sha(plan),
        "conversion_sha256": sha256_file(CONVERSION) if os.path.exists(CONVERSION) else None,
        "anim_plan_sha256": sha256_file(ANIM_PLAN) if os.path.exists(ANIM_PLAN) else None,
    }
    manifest_sha = sha256_bytes(canonical(manifest).encode("utf-8"))
    previous = None
    if os.path.exists(ASSETS_LEDGER):
        try:
            previous = read_json(ASSETS_LEDGER).get("manifest_sha256")
        except ValueError:
            previous = None
    rerun_changed = "N/A (first build)" if previous is None else (
        0 if previous == manifest_sha else 1)
    log("MESHES_IMPORTED: %d" % mesh_imported)
    log("MESHES_REIMPORTED: %d" % mesh_reimported)
    log("MICS_CREATED: %d" % mics_created)
    log("FIRE_MATERIAL_CREATED: %d" % fire_created)
    log("ANIM_TEXTURES_CREATED: %d" % anim_textures_created)
    log("ANIM_MASTERS_CREATED: %d" % anim_masters_created)
    log("SLOTS_CHANGED: %d" % slots_changed)
    log("MESH_ASSETS: %d/%d" % (result["mesh_present"], len(plan["models"])))
    log("MIC_ASSETS: %d/%d" % (result["mic_present"], len(plan["material_assets"])))
    log("FIRE_MATERIAL: %s" % ("PASS" if result["flame_ok"] else "FAIL"))
    log("ANIM_TEXTURES: %d/%d" % (result["anim_textures_ok"], result["anim_texture_total"]))
    log("ANIM_MASTERS: %d/%d" % (result["anim_masters_ok"], result["anim_master_total"]))
    if result["uv"]:
        log("UV1: %s (%s)" % ("PASS" if result["uv_problem"] == 0 else "FAIL",
                              result["uv_summary"]))
    log("REGISTRY: expected=%d registry=%d missing=%d extra=%d" % (
        result["registry"]["expected"], result["registry"]["found"],
        result["registry"]["missing"], result["registry"]["extra"]))
    for item in (failures + result["problems"])[:20]:
        log("  ASSETS_PROBLEM: %s" % item)
    log("ASSETS_RERUN_CHANGED: %s   ASSETS_LEDGER_SHA256: %s" % (rerun_changed, manifest_sha))
    write_json(ASSETS_LEDGER, {
        "schema_version": 1, "map": MAP_ID, "manifest_sha256": manifest_sha,
        "meshes_imported": mesh_imported, "meshes_reimported": mesh_reimported,
        "mics_created": mics_created, "fire_material_created": fire_created,
        "anim_textures_created": anim_textures_created,
        "anim_masters_created": anim_masters_created,
        "slots_changed": slots_changed, "uv_summary": result["uv_summary"],
        "registry": result["registry"], "problems": failures + result["problems"],
        "manifest": manifest,
    })
    ok = (not failures and not result["problems"] and result["flame_ok"]
          and result["mesh_present"] == len(plan["models"])
          and result["mic_present"] == len(plan["material_assets"])
          and result["anim_textures_ok"] == result["anim_texture_total"]
          and result["anim_masters_ok"] == result["anim_master_total"]
          and result["registry"]["missing"] == 0 and result["registry"]["extra"] == 0
          and rerun_changed in (0, "N/A (first build)"))
    log("ASSETS_BUILD: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def remove_prop_actors():
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    removed = 0
    for actor in list(actors.get_all_level_actors()):
        if actor.get_actor_label().startswith(PROP_LABEL_PREFIX):
            if actors.destroy_actor(actor):
                removed += 1
    return removed


def verify_placements(plan):
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = subsystem.get_all_level_actors()
    by_label = {actor.get_actor_label(): actor for actor in actors}
    prop_labels = {actor.get_actor_label() for actor in actors
                   if actor.get_actor_label().startswith(PROP_LABEL_PREFIX)}
    expected_labels = {row["label"] for row in plan["placements"]}
    problems = []
    shadow_mismatch = 0
    rows = []
    for row in plan["placements"]:
        actor = by_label.get(row["label"])
        if actor is None or actor.get_class().get_name() != "StaticMeshActor":
            problems.append("%s missing/wrong class" % row["label"])
            continue
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if component is None:
            problems.append("%s no StaticMeshComponent" % row["label"])
            continue
        mesh = component.get_editor_property("static_mesh")
        mesh_path = asset_path(mesh)
        location = actor.get_actor_location()
        rotation = actor.get_actor_rotation()
        scale = actor.get_actor_scale3d()
        cast_shadow = component.get_editor_property("cast_shadow")
        here = [round(location.x, 4), round(location.y, 4), round(location.z, 4)]
        rot = [round(rotation.roll, 4), round(rotation.pitch, 4), round(rotation.yaw, 4)]
        scl = [round(scale.x, 4), round(scale.y, 4), round(scale.z, 4)]
        if mesh_path != normalize_object_path(row["mesh_asset"]):
            problems.append("%s mesh %s != %s" % (row["label"], mesh_path, row["mesh_asset"]))
        if any(abs(a - b) > 0.01 for a, b in zip(here, row["location"])):
            problems.append("%s location %s != %s" % (row["label"], here, row["location"]))
        if (abs(rot[0]) > 0.01 or abs(rot[1]) > 0.01
                or min((rot[2] - row["rotation"][2]) % 360.0,
                       (row["rotation"][2] - rot[2]) % 360.0) > 0.01):
            problems.append("%s rotation %s != %s" % (row["label"], rot, row["rotation"]))
        if any(abs(a - b) > 0.0001 for a, b in zip(scl, row["scale"])):
            problems.append("%s scale %s != %s" % (row["label"], scl, row["scale"]))
        if bool(cast_shadow) != bool(row["cast_shadow"]):
            shadow_mismatch += 1
            problems.append("%s cast_shadow %s != %s"
                            % (row["label"], bool(cast_shadow), row["cast_shadow"]))
        rows.append({"label": row["label"], "mesh": mesh_path, "location": here,
                     "rotation": rot, "scale": scl, "cast_shadow": bool(cast_shadow)})
    extra = sorted(prop_labels - expected_labels)
    for label in extra:
        problems.append("extra prop actor %s" % label)
    rows.sort(key=lambda item: item["label"])
    manifest = {"placements": rows}
    manifest_sha = sha256_bytes(canonical(manifest).encode("utf-8"))
    return {"prop_actors": len(prop_labels), "extra": extra, "problems": problems,
            "shadow_mismatch": shadow_mismatch, "manifest_sha256": manifest_sha,
            "manifest": manifest, "level_actors": len(actors)}


def ensure_level():
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if current_level() != LEVEL_PATH:
        if not levels.load_level(LEVEL_PATH):
            return None
    return levels


def mode_build():
    if unreal is None:
        log("OBJECTS_BUILD: FAIL (needs the editor)")
        return 1
    try:
        plan, _ledger = prepare()
    except Exception as error:  # noqa: BLE001
        log("OBJECTS_BUILD: FAIL (data side: %s: %s)" % (type(error).__name__, error))
        return 1
    assets = verify_assets(plan, check_geometry=False)
    if assets["problems"] or assets["mesh_present"] != len(plan["models"]) or not assets["flame_ok"]:
        for item in assets["problems"][:10]:
            log("  OBJECTS_ASSET_PROBLEM: %s" % item)
        log("OBJECTS_BUILD: FAIL (assets not ready; run build-assets first)")
        return 1
    levels = ensure_level()
    if levels is None:
        log("OBJECTS_BUILD: FAIL (level not loaded)")
        return 1
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    removed = remove_prop_actors()
    spawned = 0
    failures = []
    for row in plan["placements"]:
        mesh = unreal.load_asset(row["mesh_asset"])
        if mesh is None:
            failures.append("mesh missing %s" % row["mesh_asset"])
            continue
        actor = actors.spawn_actor_from_class(
            unreal.StaticMeshActor,
            unreal.Vector(*row["location"]),
            unreal.Rotator(roll=row["rotation"][0], pitch=row["rotation"][1],
                           yaw=row["rotation"][2]))
        if actor is None:
            failures.append("spawn failed %s" % row["label"])
            continue
        actor.set_actor_label(row["label"])
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if component is None:
            failures.append("no component %s" % row["label"])
            continue
        component.set_static_mesh(mesh)
        component.set_editor_property("cast_shadow", row["cast_shadow"])
        actor.set_actor_scale3d(unreal.Vector(*row["scale"]))
        spawned += 1
    result = verify_placements(plan)
    saved = bool(levels.save_current_level())
    previous = None
    if os.path.exists(BUILD_LEDGER):
        try:
            previous = read_json(BUILD_LEDGER).get("manifest_sha256")
        except ValueError:
            previous = None
    rerun_changed = "N/A (first build)" if previous is None else (
        0 if previous == result["manifest_sha256"] else 1)
    log("LEVEL_PATH: %s" % LEVEL_PATH)
    log("OBJECTS_REMOVED: %d" % removed)
    log("OBJECTS_SPAWNED: %d" % spawned)
    log("PROP_ACTORS: %d" % result["prop_actors"])
    log("OBJECT_MISMATCH: %d" % len(result["problems"]))
    log("SHADOW_MISMATCH: %d" % result["shadow_mismatch"])
    log("LEVEL_TOTAL_ACTORS: %d" % result["level_actors"])
    for item in (failures + result["problems"])[:20]:
        log("  OBJECT_PROBLEM: %s" % item)
    log("OBJECTS_RERUN_CHANGED: %s   OBJECTS_LEDGER_SHA256: %s"
        % (rerun_changed, result["manifest_sha256"]))
    log("LEVEL_SAVED: %s" % saved)
    write_json(BUILD_LEDGER, {
        "schema_version": 1, "map": MAP_ID, "level": LEVEL_PATH,
        "removed": removed, "spawned": spawned, "prop_actors": result["prop_actors"],
        "manifest_sha256": result["manifest_sha256"], "problems": failures + result["problems"],
        "manifest": result["manifest"], "saved": saved,
    })
    ok = (not failures and not result["problems"] and spawned == len(plan["placements"])
          and result["prop_actors"] == len(plan["placements"]) and saved
          and result["level_actors"] == LEVEL_TOTAL_ACTORS
          and rerun_changed in (0, "N/A (first build)"))
    log("OBJECTS_BUILD: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_verify_ue():
    if unreal is None:
        log("OBJECTS_VERIFY: FAIL (needs the editor)")
        return 1
    try:
        plan, _ledger = prepare()
    except Exception as error:  # noqa: BLE001
        log("OBJECTS_VERIFY: FAIL (data side: %s: %s)" % (type(error).__name__, error))
        return 1
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    previous_world = unreal.EditorLevelLibrary.get_editor_world()
    previous_level = previous_world.get_path_name().split(".", 1)[0] if previous_world else None
    previous_camera = editor.get_level_viewport_camera_info() if editor else None
    if current_level() != LEVEL_PATH:
        if not levels.load_level(LEVEL_PATH):
            log("OBJECTS_VERIFY: FAIL (level not loaded)")
            return 1
    assets = verify_assets(plan, check_geometry=True)
    placement = verify_placements(plan)
    class_counts = {}
    for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
        name = actor.get_class().get_name()
        class_counts[name] = class_counts.get(name, 0) + 1
    expected_counts = {"StaticMeshActor": 49, "DirectionalLight": 1, "SkyLight": 1,
                       "SkyAtmosphere": 1, "PlayerStart": 1}
    class_mismatch = sum(1 for key, value in expected_counts.items()
                         if class_counts.get(key, 0) != value)
    problems = assets["problems"] + placement["problems"]
    previous_sha = None
    if os.path.exists(VERIFY_LEDGER):
        try:
            previous_sha = read_json(VERIFY_LEDGER).get("manifest_sha256")
        except ValueError:
            previous_sha = None
    manifest = {"assets": {"meshes": assets["mesh_present"], "mics": assets["mic_present"],
                           "flame": assets["flame_ok"],
                           "anim_textures": assets["anim_textures_ok"],
                           "anim_masters": assets["anim_masters_ok"],
                           "uv1": assets["uv_summary"],
                           "registry": assets["registry"]},
                "placements": placement["manifest"], "class_counts": class_counts,
                "plan_sha256": plan_sha(plan)}
    manifest_sha = sha256_bytes(canonical(manifest).encode("utf-8"))
    rerun_changed = "N/A (first verify)" if previous_sha is None else (
        0 if previous_sha == manifest_sha else 1)
    log("MESH_ASSETS: %d/%d" % (assets["mesh_present"], len(plan["models"])))
    log("MIC_ASSETS: %d/%d" % (assets["mic_present"], len(plan["material_assets"])))
    log("FIRE_MATERIAL: %s" % ("PASS" if assets["flame_ok"] else "FAIL"))
    log("ANIM_TEXTURES: %d/%d" % (assets["anim_textures_ok"], assets["anim_texture_total"]))
    log("ANIM_MASTERS: %d/%d" % (assets["anim_masters_ok"], assets["anim_master_total"]))
    log("UV1: %s (%s)" % ("PASS" if assets["uv_problem"] == 0 else "FAIL",
                          assets["uv_summary"]))
    log("REGISTRY: expected=%d registry=%d missing=%d extra=%d" % (
        assets["registry"]["expected"], assets["registry"]["found"],
        assets["registry"]["missing"], assets["registry"]["extra"]))
    log("PROP_ACTORS: %d" % placement["prop_actors"])
    log("OBJECT_MISMATCH: %d" % len(placement["problems"]))
    log("SHADOW_MISMATCH: %d" % placement["shadow_mismatch"])
    log("ASSET_PROBLEM: %d" % len(assets["problems"]))
    log("LEVEL_TOTAL_ACTORS: %d" % placement["level_actors"])
    log("CLASS_MISMATCH: %d" % class_mismatch)
    for item in problems[:20]:
        log("  OBJECTS_VERIFY_PROBLEM: %s" % item)
    log("RERUN_CHANGED: %s   OBJECTS_LEDGER_SHA256: %s" % (rerun_changed, manifest_sha))
    write_json(VERIFY_LEDGER, {
        "schema_version": 1, "map": MAP_ID, "level": LEVEL_PATH,
        "manifest_sha256": manifest_sha, "mesh_assets": assets["mesh_present"],
        "mic_assets": assets["mic_present"], "flame_material_ok": assets["flame_ok"],
        "anim_textures_ok": assets["anim_textures_ok"],
        "anim_masters_ok": assets["anim_masters_ok"], "uv": assets["uv"],
        "registry": assets["registry"],
        "prop_actors": placement["prop_actors"], "class_counts": class_counts,
        "problems": problems, "assets": manifest["assets"],
        "placements": placement["manifest"],
    })
    restored_level = None
    restored_camera = 0
    if previous_level and previous_level != LEVEL_PATH:
        restored_level = levels.load_level(previous_level)
        if restored_level and previous_camera:
            location, rotation = previous_camera
            editor.set_level_viewport_camera_info(location, rotation)
            now_location, now_rotation = editor.get_level_viewport_camera_info()
            restored_camera = 0 if (
                abs(now_location.x - location.x) < 0.01
                and abs(now_location.y - location.y) < 0.01
                and abs(now_location.z - location.z) < 0.01
                and abs(now_rotation.yaw - rotation.yaw) < 0.01
                and abs(now_rotation.pitch - rotation.pitch) < 0.01) else 1
    else:
        restored_level = True
    log("RESTORED_LEVEL: %s   CAMERA_RESTORED: %s"
        % (previous_level if restored_level else "FAILED", "yes" if restored_camera == 0 else "NO"))
    ok = (not problems
          and assets["mesh_present"] == len(plan["models"])
          and assets["mic_present"] == len(plan["material_assets"])
          and assets["flame_ok"]
          and assets["anim_textures_ok"] == assets["anim_texture_total"]
          and assets["anim_masters_ok"] == assets["anim_master_total"]
          and assets["uv_problem"] == 0
          and assets["registry"]["missing"] == 0 and assets["registry"]["extra"] == 0
          and placement["prop_actors"] == len(plan["placements"])
          and placement["level_actors"] == LEVEL_TOTAL_ACTORS
          and class_mismatch == 0
          and rerun_changed in (0, "N/A (first verify)")
          and bool(restored_level) and restored_camera == 0)
    log("OBJECTS_VERIFY: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_rollback(yes):
    if not yes:
        log("ROLLBACK: refused (set yes=true in command.json or pass --yes)")
        return 1
    if unreal is None:
        log("ROLLBACK: FAIL (needs the editor)")
        return 1
    removed = remove_prop_actors()
    log("ROLLBACK: removed_actors=%d (assets stay under %s)" % (removed, ASSET_ROOT))
    return 0


def mode_status():
    log("STATUS: plan=%s conversion=%s assets=%s placement=%s verify=%s" % (
        os.path.exists(PLAN), os.path.exists(CONVERSION), os.path.exists(ASSETS_LEDGER),
        os.path.exists(BUILD_LEDGER), os.path.exists(VERIFY_LEDGER)))
    if unreal is not None:
        log("STATUS: mesh_exists=%s fire_material_exists=%s" % (
            asset_exists(MESH_DIR + "/hwalo01"), asset_exists(FIRE_MATERIAL)))
    return 0


def cli():
    try:
        argv = sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else []
    except Exception:  # noqa: BLE001
        argv = []
    mode = None
    yes = False
    for token in argv:
        if token == "--yes":
            yes = True
        elif token.startswith("--"):
            mode = token[2:]
    if mode is None:
        command = read_command(default_mode="status")
        mode = command.get("mode", "status")
        yes = yes or bool(command.get("yes"))
    return mode, yes


def main():
    try:
        mode, yes = cli()
        if mode == "verify-inputs":
            return mode_verify_inputs()
        if mode == "convert":
            return mode_convert()
        if mode == "verify":
            if unreal is None:
                return mode_verify_data()
            return mode_verify_ue()
        if mode == "build-assets":
            return mode_build_assets()
        if mode == "build":
            return mode_build()
        if mode == "rollback":
            return mode_rollback(yes)
        if mode == "status":
            return mode_status()
        log("UNKNOWN MODE: %r (see the module docstring)" % mode)
        return 1
    except Exception as error:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        log("ERROR: %s: %s" % (type(error).__name__, error))
        return 1


if __name__ in ("__main__", "__mcp__"):
    _exit_code = main()
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
