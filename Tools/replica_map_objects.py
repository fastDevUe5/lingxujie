"""LXJ-470 map_rebuild: 10 placed MOD prop models -> glTF -> UE StaticMeshes + MICs -> 121 placements.

Fixed payload only (research extracted/Map/*.mod, 17.map) plus the LXJ-465 data ledgers and the
LXJ-454 texture asset ledger.  The four Map_17_* MODs (translation 0,0,0 runtime scatter) and the
12 CHR effect records (10 fire + 2 smoke) are NOT placed here; they are recorded as skipped.

Pure Python (no editor):
    py Tools/replica_map_objects.py --verify-inputs
    py Tools/replica_map_objects.py --convert
    py Tools/replica_map_objects.py --verify

Inside the editor / official commandlet (Saved/ReplicaMapObjects/17/command.json):
    {"mode":"pilot"}          create 3 MICs + import 2 meshes (5 assets, GUI <=12) and read back
    {"mode":"build-assets"}   create all 19 MICs + import all 10 meshes + bind every slot
    {"mode":"build"}          place the 121 MX_OBJ_* StaticMeshActors in L_ReplicaMap17
    {"mode":"verify"}         read assets + placements back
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
MAP_ID = "17"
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
LEVEL_PATH = "/Game/Maps/L_ReplicaMap17"
ASSET_ROOT = "/Game/Replica/Map/17_Objects"
MESH_DIR = ASSET_ROOT + "/Meshes"
MATERIAL_DIR = ASSET_ROOT + "/Materials"
MASTER_BASE = "/Game/Replica/Map/17_Materials/M_Map17_Base"
MASTER_MASKED = "/Game/Replica/Map/17_Materials/M_Map17_Masked"
TEXTURE_ROOT = "/Game/Replica/Textures/Map"
BASE_TEX_PARAM = "BaseTex"
PROP_LABEL_PREFIX = "MX_OBJ_"
PILOT_MODELS = ("basic_grass_01", "basic_grass_02")

MODELS = ("baboo_01", "baboo_02", "baboo_03", "baboo_04",
          "basic_bush_01", "basic_bush_02", "basic_grass_01", "basic_grass_02",
          "basic_tree_01", "basic_tree_04")

# Old accepted placement (LXJ-476; from Tools/place_objects.py CONTACT_OFFSET_CM and the
# NEXT-SESSION 195/265/270 ground rules).  The exported model origin sits at the lowest leaf
# tip; the trunk / stem starts this far above it.  The old pipeline planted the trunk on the
# HFL surface (then sank grass 20 cm and bamboo 15 cm to hide the flat card edges / culm caps)
# and the human confirmed the look.  LXJ-470/474 dropped both offsets and changed z to the
# client flags; that left all culms floating 15-50 cm and buried the two flags=0 bamboo
# (line 23/125) 3.1 m / 25.9 m below the terrain.  LXJ-476 restores the old rule.
CONTACT_OFFSET_CM = {
    "baboo_01": 15.0,
    "baboo_02": 35.0,
    "baboo_03": 50.0,
    "baboo_04": 20.0,
    "basic_bush_01": 85.0,
    "basic_bush_02": 85.0,
    "basic_tree_01": 70.0,
    "basic_tree_04": 80.0,
}
CATEGORY_SINK_CM = {"grass": 20.0, "baboo": 15.0}

# LXJ-544 / L114: the client actor rotation is axis+angle (CoGXObject::SetDirection cos/sin,
# axis (0,1,0) for every map row), applied as the fixed Executive row-vector S*R*T.  This MOD
# export negates X (glTF = (-clientX, clientHeight, clientZ)) and UE's Interchange glTF import
# maps (x,y,z) -> UE (x,z,y), so the actor yaw solving cos(yaw) = -cos(angle), sin(yaw) = sin(angle)
# is (180 - deg(angle)) % 360, not deg(angle) + 180 (they only coincide for angle = 0).  LXJ-479
# tried changing the exporter to Z negation; positions/UVs matched but the rendered grass changed,
# so the exporter stays X-negated and the formula is fixed on the actor yaw instead.
PROP_MIRROR_YAW_DEG = 180.0

INPUTS = {
    "baboo_01.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "baboo_01.mod"),
                     "4dd2d7270745fc3fa6760d50a792df04cf14d3bbf3cfb7d8e8c1e935b4c796df"),
    "baboo_02.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "baboo_02.mod"),
                     "14a4cb33fd1751abe1413694408302c3adc1de3c1e6f41fdbac03fd60adf4e8e"),
    "baboo_03.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "baboo_03.mod"),
                     "eb2032fb18e0f70d6b149fc82ab3b24159d4e6afe70ea764b443f61a14513c0b"),
    "baboo_04.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "baboo_04.mod"),
                     "6cc18815cef558e7ea93e32fa943fdf071390fef6b9ad58176db69cfb0e6a69d"),
    "basic_bush_01.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "basic_bush_01.mod"),
                          "49847bfe1364372b7b7095268c683207de4121668803cc78c68fa83c194dd2c6"),
    "basic_bush_02.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "basic_bush_02.mod"),
                          "9b8bf1260835dfa8057e5513c20b328791f8c318e20214bde40b7a1370d67314"),
    "basic_grass_01.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "basic_grass_01.mod"),
                           "6e5ea0d77390fbec5224281b33aaef6c5dbe1ac20d7c1d157f2f1921e9c8e5a2"),
    "basic_grass_02.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "basic_grass_02.mod"),
                           "cd00fcadac24603002a83f6e6f96aec682e582bdf89de82f6260a12c7d8f81af"),
    "basic_tree_01.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "basic_tree_01.mod"),
                          "0757299dde2bd3f077d407aff36231767056e50f4659ba7d77dc5d43b87ec1f5"),
    "basic_tree_04.mod": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "basic_tree_04.mod"),
                          "949196ad71a47871aa0b9ff0f812ffa4cca155dfaa2c3acce19b851f01ce4f29"),
    "17.map": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "17.map"),
               "2f2a2ff8f092a9592696e6b906ca02bafc52801c8dff4318e6407c333f66cbfe"),
    "17.hfl": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "17.hfl"),
               "2cd9795b1d85715c1c68461b13347ab720c73793b12a41dc78d3cb07a415e5b8"),
    "map_objects.jsonl": (os.path.join(DATA_ROOT, "map_objects.jsonl"),
                          "ceb0d99769820b15bf47f28448bf5db544c5ba458f7cee15024af61428127bb9"),
    "texture_assets.jsonl": (TEXTURE_ASSETS,
                             "d5db9fa13ecb0442af369e57ec6b1f7bc611430f4195695afeb65219df7aaabd"),
}

INTERCHANGE_INVALID = "\"' ,/.:|&!~\n\r\t@#(){}[]=;^%$`"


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


def exporter():
    tools_dir = os.path.join(PROJECT, "Tools")
    if tools_dir not in sys.path:
        sys.path.insert(0, tools_dir)
    import export_mod_gltf  # noqa: E402 - pure Python verified MOD layout
    return export_mod_gltf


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
    best = {}
    priority = {"dds": 3, "tif": 2, "tiff": 2, "tga": 1}
    for row in rows:
        path = str(row.get("object_path", ""))
        if not path.startswith(TEXTURE_ROOT + "/"):
            continue
        name = path.rsplit("/", 1)[-1]
        if "__" not in name:
            continue
        stem, ext = name.rsplit("__", 1)
        rank = priority.get(ext.lower(), 0)
        key = stem.lower()
        if rank and (key not in best or rank > best[key][0]):
            best[key] = (rank, path)
    return {key: value[1] for key, value in best.items()}


def load_heights():
    """Bilinear height of the client height field (17.hfl); the client's APPLY_HFIELD source."""
    with open(INPUTS["17.hfl"][0], "rb") as handle:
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


def model_materials(stem, textures):
    """Material slot -> MIC rule.

    The client material only samples the DIFFUSE texture: CoMaterial copies
    header.szTexmapFileName[TEXTURE_MAP_TYPE_DIFFUSE] (4DyuchiGXGeometry__material.cpp:36) and
    CMaterialManager allocates TextureDiffuse/TextureReflect/TextureBump only
    (4DYUCHIGX_RENDER__MaterialManager.cpp:278-299); TEXTURE_MAP_TYPE_OPACITY (slot 6) is never
    referenced.  The diffuse images already carry the cutout alpha (identical to the opacity
    texture's alpha: 0/16384 or 0/65536 differing pixels on every Pfefab/Bamboo leaf pair).

    LXJ-470 used the opacity slot as BaseTex: that turned green Pfefab leaves/grass red/orange
    (LXJ-473) and made all Bamboo Branch cards olive green instead of the three colour variants in
    Bamboo_Branch_01/02/03 (LXJ-474; the old "diffuse is a blue mask" note was a misdiagnosis - the
    blue was Bamboo_Branch_03 loaded correctly).  Colour now always comes from diffuse; the opacity
    field still decides masked/opaque.  Slot names still come from the diffuse name.
    """
    E = exporter()
    path = INPUTS[stem + ".mod"][0]
    records = E.parse_materials(path)
    result = []
    for index, record in enumerate(records):
        diffuse = (record.get("diffuse") or "").strip()
        opacity = (record.get("opacity") or "").strip()
        diffuse_stem = os.path.splitext(diffuse)[0].lower() if diffuse else ""
        opacity_stem = os.path.splitext(opacity)[0].lower() if opacity else ""
        color_source = "diffuse" if diffuse else "opacity"
        chosen = diffuse or opacity
        if not chosen:
            raise ValueError("%s material %d has no diffuse/opacity texture" % (stem, index))
        source_stem = os.path.splitext(chosen)[0].lower()
        if source_stem not in textures:
            raise ValueError("%s material %d texture missing from /Game/Replica/Textures/Map: %s"
                             % (stem, index, chosen))
        gltf_name = diffuse or record.get("name") or "material"
        result.append({
            "index": index,
            "gltf_material_name": gltf_name,
            "slot_name": sanitize_interchange_name(gltf_name),
            "source_material": record.get("name") or "",
            "diffuse": diffuse,
            "opacity": opacity,
            "color_source": color_source,
            "texture_stem": source_stem,
            "texture_asset": textures[source_stem],
            "masked": bool(opacity),
            "mic_asset": MATERIAL_DIR + "/MI_" + source_stem,
        })
    return result


def parse_placements(terrain):
    rows = read_jsonl(INPUTS["map_objects.jsonl"][0])
    placed = []
    skipped_scatter = []
    skipped_fx = []
    for index, row in enumerate(rows):
        name = str(row.get("source_name", ""))
        stem, ext = os.path.splitext(name)
        stem = stem.lower()
        ext = ext.lower()
        if name.lower().startswith("map_17_"):
            skipped_scatter.append({"row_index": index, "source_line": row.get("line"),
                                    "source_name": name})
            continue
        if ext == ".chr":
            skipped_fx.append({"row_index": index, "source_line": row.get("line"),
                               "source_name": name})
            continue
        if ext != ".mod" or stem not in MODELS:
            raise ValueError("unexpected GX_OBJECT %r at row %d" % (name, index))
        axis = [float(v) for v in row["rotation_4"][:3]]
        angle = float(row["rotation_4"][3])
        if axis != [0.0, 1.0, 0.0]:
            raise ValueError("unexpected rotation axis %r for %s" % (axis, name))
        x, y, z = [float(v) for v in row["translation_3"]]
        sx, sy, sz = [float(v) for v in row["scale_3"]]
        flags = int(row.get("flags") or 0)
        # Client loader: flags are parsed with "%x"; CoGXObject::SetPosition applies the height
        # field only when APPLY_HFIELD (0x4) is set (GXObject.cpp:390), otherwise the row y is kept.
        apply_hfield = bool(flags & 0x4)
        ground = terrain_height(terrain, x, z)
        if ground is None:
            raise ValueError("object %r at row %d is outside the HFL" % (name, index))
        client_rule_z = ground if apply_hfield else y
        contact_offset = CONTACT_OFFSET_CM.get(stem, 0.0)
        category_sink = 20.0 if "grass" in stem else (15.0 if "baboo" in stem else 0.0)
        # LXJ-476: restore the old accepted ground rule for every row (not the client flags z).
        placed_z = ground - contact_offset - category_sink
        client_yaw = math.degrees(angle)
        actor_yaw = (PROP_MIRROR_YAW_DEG - client_yaw) % 360.0
        placed.append({
            "row_index": index,
            "source_line": row.get("line"),
            "source_name": name,
            "model": stem,
            "label": "%s%s_%03d" % (PROP_LABEL_PREFIX, stem, index),
            "location": [round(x, 4), round(-z, 4), round(placed_z, 4)],
            "rotation": [0.0, 0.0, round(actor_yaw, 4)],
            "rotation_rule": "actor yaw = (180 - deg(angle)) % 360 (MOD X mirror, row-vector S*R*T)",
            "yaw_formula": "180 - deg(angle)",
            "research_yaw_deg": round(client_yaw, 4),
            "scale": [round(sx, 4), round(sy, 4), round(sz, 4)],
            "rotation_4": row["rotation_4"],
            "flags": flags,
            "apply_hfield": apply_hfield,
            "cast_shadow": not bool(flags & 0x2),
            "contact_offset_cm": round(contact_offset, 4),
            "category_sink_cm": round(category_sink, 4),
            "z_rule": "HFL - CONTACT_OFFSET - CATEGORY_SINK (LXJ-476 old accepted)",
            "client_rule_z_cm": round(client_rule_z, 4),
            "z_delta_vs_client_cm": round(placed_z - client_rule_z, 4),
            "table_y": round(y, 4),
            "hfl_cm": round(ground, 4),
            "table_y_minus_hfl_cm": round(y - ground, 4),
            "mesh_asset": MESH_DIR + "/" + stem,
        })
    return rows, placed, skipped_scatter, skipped_fx


def build_plan():
    hashes, mismatches = check_inputs()
    if mismatches:
        raise ValueError("input hash mismatch: %s" % mismatches)
    textures = texture_index()
    terrain = load_heights()
    models = []
    material_assets = {}
    for stem in MODELS:
        materials = model_materials(stem, textures)
        for material in materials:
            key = material["texture_stem"]
            entry = {
                "stem": key,
                "asset": material["mic_asset"],
                "name": "MI_" + key,
                "texture_asset": material["texture_asset"],
                "masked": material["masked"],
                "master": MASTER_MASKED if material["masked"] else MASTER_BASE,
            }
            old = material_assets.get(key)
            if old is not None and old["masked"] != entry["masked"]:
                raise ValueError("texture %s used as both masked and opaque" % key)
            material_assets[key] = entry
        models.append({
            "name": stem,
            "mod": stem + ".mod",
            "gltf": "gltf/%s.gltf" % stem,
            "mesh_asset": MESH_DIR + "/" + stem,
            "materials": materials,
        })
    rows, placed, skipped_scatter, skipped_fx = parse_placements(terrain)
    if len(rows) != 137 or len(placed) != 121 or len(skipped_scatter) != 4 \
            or len(skipped_fx) != 12:
        raise ValueError("object counts differ: rows=%d placed=%d scatter=%d fx=%d"
                         % (len(rows), len(placed), len(skipped_scatter), len(skipped_fx)))
    for row in placed:
        # The trunk/stem base (model origin + contact offset) must sit category_sink below the
        # HFL for every row; this is the old accepted contact rule, independent of the flags.
        trunk_base = row["location"][2] + row["contact_offset_cm"]
        target = row["hfl_cm"] - row["category_sink_cm"]
        if abs(trunk_base - target) > 0.02:
            raise ValueError("trunk contact check failed for %s: %.3f vs %.3f"
                             % (row["label"], trunk_base, target))
    hfield_rows = [row for row in placed if row["apply_hfield"]]
    table_rows = [row for row in placed if not row["apply_hfield"]]
    yaw_180_rows = [row for row in placed
                    if abs((row["rotation"][2] % 360.0) - 180.0) < 0.01]
    yaw_other_rows = [row for row in placed if row not in yaw_180_rows]
    yaw_formula_rows = [row for row in placed
                        if abs(row["rotation"][2]
                               - round((180.0 - math.degrees(row["rotation_4"][3])) % 360.0, 4)) < 1e-4]
    plan = {
        "schema_version": 1,
        "map": MAP_ID,
        "inputs": hashes,
        "coordinate_contract": "UE location = (client x, -client z, z); z = HFL(x, client z) - "
                               "CONTACT_OFFSET_CM[stem] - category sink (grass 20, bamboo 15) for "
                               "all 121 rows (old accepted LXJ-195/265/270 rule; restored by LXJ-476). "
                               "This intentionally overrides the client flags APPLY_HFIELD z "
                               "(GXObject.cpp:390) for the 9 non-HFL rows; flags are still recorded "
                               "and used for cast_shadow (0x2).",
        "rotation_contract": "TRUE RULE (LXJ-478 axis+angle; LXJ-534/L114 row-vector fix): the "
                             "client actor rotation is axis+angle, CoGXObject::SetDirection "
                             "(GXObject.cpp:586) uses cos/sin of the fourth float; (0,1,0,0) is "
                             "identity.  The fixed Executive applies it as row-vector S*R*T with "
                             "the standard Rodrigues matrix (Reports/ghidra-scene-semantics.json "
                             "0x6500fb80/0x6500f630).  This MOD exporter writes glTF (-x, y, z) "
                             "(X negated); after UE's glTF (x,y,z) -> UE (x,z,y) import the MOD "
                             "local geometry is (-clientX, clientZ, clientY).  Solving "
                             "cos(yaw) = -cos(angle), sin(yaw) = sin(angle) gives actor yaw = "
                             "(180 - deg(angle)) % 360: the 119 zero-angle rows stay 180, the two "
                             "Basic_Grass_02 rows change from 232.1392/236.7228 (old +180) to "
                             "127.8608/123.2772.  LXJ-479 tested changing the exporter to Z "
                             "negation; positions/UVs matched but the rendered grass changed, so "
                             "the exporter stays X-negated.  No longer use "
                             "Saved/scratch/rotation_convention_proof.py (it compared two exports "
                             "without the client matrix).",
        "models": models,
        "material_assets": [material_assets[key] for key in sorted(material_assets)],
        "placements": placed,
        "skipped": {"map17_scatter": skipped_scatter, "chr_fx": skipped_fx},
        "placement_research": {
            "z_rule": "HFL - CONTACT_OFFSET_CM - category sink (all rows, old accepted)",
            "rotation_rule": "actor yaw = (180 - deg(angle)) % 360 (MOD X mirror, row-vector S*R*T)",
            "yaw_formula": "180 - deg(angle)",
            "yaw_180_rows": len(yaw_180_rows),
            "yaw_other_rows": len(yaw_other_rows),
            "yaw_formula_deg": PROP_MIRROR_YAW_DEG,
            "yaw_formula_rows": len(yaw_formula_rows),
            "contact_offset_cm": CONTACT_OFFSET_CM,
            "category_sink_cm": CATEGORY_SINK_CM,
            "flags_z_overridden_rows": len(table_rows),
            "contact_offset_rows": sum(1 for row in placed if row["contact_offset_cm"]),
            "bamboo_sink_rows": sum(1 for row in placed if row["category_sink_cm"] == 15.0),
            "grass_sink_rows": sum(1 for row in placed if row["category_sink_cm"] == 20.0),
            "apply_hfield_rows": len(hfield_rows),
            "table_y_rows": len(table_rows),
            "max_table_y_minus_hfl_on_hfield_rows_cm":
                round(max(abs(row["table_y_minus_hfl_cm"]) for row in hfield_rows), 3),
            "table_y_rows_detail": [
                {"line": row["source_line"], "model": row["model"],
                 "table_y": row["table_y"], "hfl_cm": row["hfl_cm"],
                 "table_y_minus_hfl_cm": row["table_y_minus_hfl_cm"]}
                for row in table_rows],
        },
        "counts": {
            "rows": len(rows),
            "placed": len(placed),
            "skipped_map17_scatter": len(skipped_scatter),
            "skipped_chr_fx": len(skipped_fx),
            "models": len(models),
            "materials": len(material_assets),
            "apply_hfield_rows": len(hfield_rows),
            "table_y_rows": len(table_rows),
            "cast_shadow_off_rows": sum(1 for row in placed if not row["cast_shadow"]),
            "cast_shadow_on_rows": sum(1 for row in placed if row["cast_shadow"]),
            "flags_z_overridden_rows": len(table_rows),
            "contact_offset_rows": sum(1 for row in placed if row["contact_offset_cm"]),
            "bamboo_sink_rows": sum(1 for row in placed if row["category_sink_cm"] == 15.0),
            "grass_sink_rows": sum(1 for row in placed if row["category_sink_cm"] == 20.0),
            "yaw_180_rows": len(yaw_180_rows),
            "yaw_other_rows": len(yaw_other_rows),
            "yaw_formula_rows": len(yaw_formula_rows),
            "by_model": {stem: sum(1 for row in placed if row["model"] == stem)
                         for stem in MODELS},
        },
    }
    return plan


def plan_sha(plan):
    return sha256_bytes(canonical(plan).encode("utf-8"))


def convert_model(stem):
    E = exporter()
    path = INPUTS[stem + ".mod"][0]
    objects = E.parse(path)
    records = E.parse_materials(path)
    # LXJ-584: bamboo mixes TIF leaf cards (1-v) and TGA bark (raw). Select V per face group
    # from the material record instead of applying one global flip to the whole model.
    gltf, blob = E.build_gltf(objects, stem, records, flip_v=None)
    gltf["buffers"][0]["uri"] = "data:application/octet-stream;base64," \
        + base64.b64encode(blob).decode("ascii")
    encoded = json.dumps(gltf, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    primitives = gltf["meshes"][0]["primitives"]
    position_accessors = sorted({item["attributes"]["POSITION"] for item in primitives})
    # UE duplicates the shared POSITION accessor once per primitive section, so the readback
    # vertex count is the sum over primitives (measured in the LXJ-470 pilot: 576 not 192).
    vertices = sum(gltf["accessors"][item["attributes"]["POSITION"]]["count"]
                   for item in primitives)
    triangles = sum(gltf["accessors"][item["indices"]]["count"] // 3 for item in primitives)
    material_names = [item["name"] for item in gltf.get("materials", [])]
    used_materials = sorted({item.get("material", 0) for item in primitives})
    used_names = [material_names[index] for index in used_materials if index < len(material_names)]
    lows = [min(gltf["accessors"][index]["min"][axis] for index in position_accessors)
            for axis in range(3)]
    highs = [max(gltf["accessors"][index]["max"][axis] for index in position_accessors)
             for axis in range(3)]
    stats = {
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
    }
    return stem, encoded, stats


def write_conversion(plan, models_stats):
    os.makedirs(GLTF_DIR, exist_ok=True)
    for stem in MODELS:
        _, encoded, _stats = convert_model(stem)
        path = os.path.join(GLTF_DIR, stem + ".gltf")
        with open(path, "wb") as handle:
            handle.write(encoded)
    ledger = {
        "schema_version": 1,
        "map": MAP_ID,
        "plan_sha256": plan_sha(plan),
        "models": models_stats,
        "totals": {
            "models": len(models_stats),
            "vertices": sum(row["vertices"] for row in models_stats.values()),
            "triangles": sum(row["triangles"] for row in models_stats.values()),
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
        _, _encoded, stats_row = convert_model(stem)
        stats[stem] = stats_row
    ledger = write_conversion(plan, stats)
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
    log("SKIPPED_MAP17_SCATTER: %d" % counts["skipped_map17_scatter"])
    log("SKIPPED_CHR_FX: %d" % counts["skipped_chr_fx"])
    log("MODELS: %d" % counts["models"])
    log("MATERIALS: %d" % counts["materials"])
    log("APPLY_HFIELD_ROWS: %d" % counts["apply_hfield_rows"])
    log("TABLE_Y_ROWS: %d" % counts["table_y_rows"])
    log("Z_RULE: HFL - CONTACT_OFFSET - SINK (all rows, old accepted)")
    log("FLAGS_Z_OVERRIDDEN_ROWS: %d" % counts["flags_z_overridden_rows"])
    log("CONTACT_OFFSET_ROWS: %d" % counts["contact_offset_rows"])
    log("BAMBOO_SINK_ROWS: %d / GRASS_SINK_ROWS: %d"
        % (counts["bamboo_sink_rows"], counts["grass_sink_rows"]))
    log("TRUNK_CONTACT_CHECK: PASS")
    log("ROTATION_RULE: actor yaw = (180 - deg(angle)) % 360 (MOD X mirror, row-vector S*R*T)")
    log("YAW_180_ROWS: %d / YAW_OTHER_ROWS: %d / YAW_FORMULA_ROWS: %d"
        % (counts["yaw_180_rows"], counts["yaw_other_rows"],
           counts["yaw_formula_rows"]))
    log("SHADOW_OFF_ROWS: %d" % counts["cast_shadow_off_rows"])
    log("SHADOW_ON_ROWS: %d" % counts["cast_shadow_on_rows"])
    log("TEXTURES_MISSING: 0")
    log("INPUTS: PASS")
    return 0


def mode_convert():
    plan, ledger = prepare()
    log("MODELS: %d" % len(ledger["models"]))
    log("GLTF_WRITTEN: %d" % len(ledger["models"]))
    log("GLTF_VERTICES: %d" % ledger["totals"]["vertices"])
    log("GLTF_TRIANGLES: %d" % ledger["totals"]["triangles"])
    log("PLAN_SHA256: %s" % plan_sha(plan))
    log("CONVERT: PASS")
    return 0


def mode_verify_data():
    previous_plan = None
    previous_ledger = None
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
    plan, ledger = prepare()
    changed = 0
    if previous_plan != plan_sha(plan):
        changed += 1
    if previous_ledger != ledger:
        changed += 1
    on_disk = 0
    for stem in MODELS:
        path = os.path.join(GLTF_DIR, stem + ".gltf")
        if os.path.exists(path) and sha256_file(path) == ledger["models"][stem]["gltf_sha256"]:
            on_disk += 1
    if on_disk != len(MODELS):
        changed += 1
    log("RERUN_CHANGED: %d" % changed)
    log("PLAN_SHA256: %s" % plan_sha(plan))
    log("GLTF_ON_DISK: %d/%d" % (on_disk, len(MODELS)))
    log("OBJECTS_PLAN_VERIFY: %s" % ("PASS" if changed == 0 else "FAIL"))
    return 0 if changed == 0 else 1


# --------------------------------------------------------------------------- UE side

def asset_exists(path):
    return bool(unreal.EditorAssetLibrary.does_asset_exist(path))


def asset_path(asset):
    return normalize_object_path(asset.get_path_name()) if asset is not None else None


def current_level():
    world = unreal.EditorLevelLibrary.get_editor_world()
    if world is None:
        return None
    return world.get_path_name().split(".", 1)[0]


def make_override():
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    pipeline.set_editor_property("pipeline_display_name", "LXJ470 map props no materials")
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


def import_mesh(stem, force=False):
    asset = MESH_DIR + "/" + stem
    if asset_exists(asset) and not force:
        mesh = unreal.load_asset(asset)
        if mesh is not None and isinstance(mesh, unreal.StaticMesh):
            return 0, None
        return 0, "existing asset is not a StaticMesh: %s" % asset
    task = unreal.AssetImportTask()
    task.filename = os.path.join(GLTF_DIR, stem + ".gltf")
    task.destination_path = MESH_DIR
    task.destination_name = stem
    task.automated = True
    task.save = True
    task.replace_existing = bool(force)
    task.replace_existing_settings = False
    task.set_editor_property("options", make_override())
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as error:  # noqa: BLE001
        return 0, "import_asset_tasks: %s: %s" % (type(error).__name__, error)
    mesh = unreal.load_asset(asset)
    if mesh is None or not isinstance(mesh, unreal.StaticMesh):
        return 0, "import failed: %s" % asset
    return 1, None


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
        by_name[material["slot_name"]] = material["mic_asset"]
        by_name[material["slot_name"].lower()] = material["mic_asset"]
    slots = mesh_slots(mesh)
    changed = 0
    problems = []
    for index, (name, current) in enumerate(slots):
        mic_path = by_name.get(name) or by_name.get(name.lower())
        if mic_path is None:
            problems.append("%s slot %d %r has no planned MIC" % (model["name"], index, name))
            continue
        mic = unreal.load_asset(mic_path)
        if mic is None:
            problems.append("%s slot %d MIC missing %s" % (model["name"], index, mic_path))
            continue
        if current != normalize_object_path(mic_path):
            mesh.set_material(index, mic)
            changed += 1
    if changed:
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    after = mesh_slots(mesh)
    for index, (name, current) in enumerate(after):
        mic_path = by_name.get(name) or by_name.get(name.lower())
        if mic_path is None or current != normalize_object_path(mic_path):
            problems.append("%s slot %d not bound to planned MIC (%s -> %s)"
                            % (model["name"], index, name, current))
    return changed, problems


def verify_assets(plan, subset=None, check_geometry=True):
    problems = []
    mesh_present = 0
    mic_present = 0
    model_names = [model["name"] for model in plan["models"]
                   if subset is None or model["name"] in subset]
    conversion = read_json(CONVERSION)["models"] if os.path.exists(CONVERSION) else {}
    for entry in plan["material_assets"]:
        if subset is not None:
            needed = {material["texture_stem"] for model in plan["models"]
                      if model["name"] in model_names for material in model["materials"]}
            if entry["stem"] not in needed:
                continue
        mic = unreal.load_asset(entry["asset"]) if asset_exists(entry["asset"]) else None
        ok, why = mic_ok(mic, entry["master"], entry["texture_asset"])
        if ok:
            mic_present += 1
        else:
            problems.append("MIC %s: %s" % (entry["asset"], why))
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
            expected[material["slot_name"]] = material["mic_asset"]
        if not slots:
            problems.append("%s has no material slots" % stem)
        for index, (name, current) in enumerate(slots):
            mic_path = expected.get(name)
            if mic_path is None or current != normalize_object_path(mic_path):
                problems.append("%s slot %d wrong: %s -> %s (expected %s)"
                                % (stem, index, name, current, mic_path))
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
                # Local orientation guard (LXJ-479): the mesh asset must match the glTF's
                # Z-negation convention (glTF (x,y,z) -> UE local (x,z,y)); a stale X-negation
                # mesh still has the old counts but a different local bounding box.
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
                    problems.append("%s local bounds %s..%s != %s..%s (stale import / wrong "
                                    "handedness?)" % (stem, [round(v, 2) for v in got_min],
                                                      [round(v, 2) for v in got_max],
                                                      [round(v, 2) for v in exp_min],
                                                      [round(v, 2) for v in exp_max]))
            except Exception as error:  # noqa: BLE001
                problems.append("%s geometry API: %s: %s" % (stem, type(error).__name__, error))
    return {"models": len(model_names), "mesh_present": mesh_present, "mic_present": mic_present,
            "problems": problems}


def build_assets_for(models, check_geometry):
    plan = read_json(PLAN)
    created = 0
    imported = 0
    changed = 0
    failures = []
    needed_mics = {}
    for model in plan["models"]:
        if model["name"] not in models:
            continue
        for material in model["materials"]:
            needed_mics[material["mic_asset"]] = material["texture_stem"]
    by_asset = {entry["asset"]: entry for entry in plan["material_assets"]}
    for asset, _stem in sorted(needed_mics.items()):
        try:
            made, problem = ensure_mic(by_asset[asset])
            created += made
            if problem:
                failures.append(problem)
        except Exception as error:  # noqa: BLE001
            failures.append("MIC %s: %s: %s" % (asset, type(error).__name__, error))
    for model in plan["models"]:
        if model["name"] not in models:
            continue
        try:
            made, problem = import_mesh(model["name"])
            imported += made
            if problem:
                failures.append(problem)
        except Exception as error:  # noqa: BLE001
            failures.append("mesh %s: %s: %s" % (model["name"], type(error).__name__, error))
    for model in plan["models"]:
        if model["name"] not in models:
            continue
        try:
            count, problems = bind_slots(model)
            changed += count
            failures.extend(problems)
        except Exception as error:  # noqa: BLE001
            failures.append("slots %s: %s: %s" % (model["name"], type(error).__name__, error))
    return created, imported, changed, failures


def mode_pilot():
    if unreal is None:
        log("PILOT: FAIL (needs the editor)")
        return 1
    try:
        plan, _ledger = prepare()
    except Exception as error:  # noqa: BLE001
        log("PILOT: FAIL (data side: %s: %s)" % (type(error).__name__, error))
        return 1
    created, imported, changed, failures = build_assets_for(PILOT_MODELS, True)
    result = verify_assets(plan, subset=set(PILOT_MODELS), check_geometry=True)
    log("PILOT_ASSETS: %d (MESH=%d MIC=%d)"
        % (len(PILOT_MODELS) + result["mic_present"], result["mesh_present"], result["mic_present"]))
    log("PILOT_CREATED: %d   PILOT_IMPORTED: %d   PILOT_SLOTS_CHANGED: %d"
        % (created, imported, changed))
    for item in (failures + result["problems"])[:10]:
        log("  PILOT_PROBLEM: %s" % item)
    ok = (not failures and not result["problems"]
          and result["mesh_present"] == len(PILOT_MODELS))
    log("PILOT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_build_assets():
    if unreal is None:
        log("ASSETS_BUILD: FAIL (needs the editor/commandlet)")
        return 1
    try:
        plan, _ledger = prepare()
    except Exception as error:  # noqa: BLE001
        log("ASSETS_BUILD: FAIL (data side: %s: %s)" % (type(error).__name__, error))
        return 1
    created, imported, changed, failures = build_assets_for(set(MODELS), False)
    result = verify_assets(plan, check_geometry=False)
    log("MESHES_IMPORTED: %d" % imported)
    log("MICS_CREATED: %d" % created)
    log("SLOTS_CHANGED: %d" % changed)
    log("MESH_ASSETS: %d/%d" % (result["mesh_present"], len(plan["models"])))
    log("MIC_ASSETS: %d/%d" % (result["mic_present"], len(plan["material_assets"])))
    for item in (failures + result["problems"])[:20]:
        log("  ASSETS_PROBLEM: %s" % item)
    manifest = {
        "schema_version": 1, "map": MAP_ID, "meshes": sorted(
            {model["mesh_asset"] for model in plan["models"]}),
        "mics": sorted({entry["asset"] for entry in plan["material_assets"]}),
        "plan_sha256": plan_sha(plan), "conversion_sha256": sha256_file(CONVERSION)
        if os.path.exists(CONVERSION) else None,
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
    write_json(ASSETS_LEDGER, {
        "schema_version": 1, "map": MAP_ID, "manifest_sha256": manifest_sha,
        "created": created, "imported": imported, "slots_changed": changed,
        "failures": failures + result["problems"], "manifest": manifest,
    })
    log("ASSETS_RERUN_CHANGED: %s   ASSETS_LEDGER_SHA256: %s" % (rerun_changed, manifest_sha))
    ok = (not failures and not result["problems"]
          and result["mesh_present"] == len(plan["models"])
          and result["mic_present"] == len(plan["material_assets"])
          and rerun_changed in (0, "N/A (first build)"))
    log("ASSETS_BUILD: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_reimport():
    """LXJ-479: re-import the 10 static meshes in place (replace_existing), then rebind slots.

    Needed once when the exporter's handedness convention changes (X negation -> Z negation).
    Existing assets are kept and replaced at the same path, so the 121 level actors keep their
    references.  The local-bounds guard in verify_assets refuses a stale X-negated mesh.
    """
    if unreal is None:
        log("REIMPORT: FAIL (needs the editor)")
        return 1
    try:
        plan, _ledger = prepare()
    except Exception as error:  # noqa: BLE001
        log("REIMPORT: FAIL (data side: %s: %s)" % (type(error).__name__, error))
        return 1
    imported = 0
    failures = []
    for model in plan["models"]:
        try:
            made, problem = import_mesh(model["name"], force=True)
            imported += made
            if problem:
                failures.append(problem)
        except Exception as error:  # noqa: BLE001
            failures.append("%s: %s: %s" % (model["name"], type(error).__name__, error))
    changed = 0
    for model in plan["models"]:
        try:
            count, problems = bind_slots(model)
            changed += count
            failures.extend(problems)
        except Exception as error:  # noqa: BLE001
            failures.append("slots %s: %s: %s" % (model["name"], type(error).__name__, error))
    result = verify_assets(plan, check_geometry=True)
    failures.extend(result["problems"])
    log("MESHES_REIMPORTED: %d" % imported)
    log("SLOTS_CHANGED: %d" % changed)
    log("MESH_ASSETS: %d/%d" % (result["mesh_present"], len(plan["models"])))
    log("MIC_ASSETS: %d/%d" % (result["mic_present"], len(plan["material_assets"])))
    for item in failures[:20]:
        log("  REIMPORT_PROBLEM: %s" % item)
    ok = (not failures and result["mesh_present"] == len(plan["models"])
          and result["mic_present"] == len(plan["material_assets"]))
    log("REIMPORT: %s" % ("PASS" if ok else "FAIL"))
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
            "shadow_mismatch": shadow_mismatch,
            "manifest_sha256": manifest_sha, "manifest": manifest,
            "level_actors": len(actors)}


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
    if assets["problems"] or assets["mesh_present"] != len(plan["models"]):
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
          and result["level_actors"] == 287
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
    # LXJ-471 added 32 FX actors and LXJ-472 added 4 scatter actors; the contract is synced to the
    # current L_ReplicaMap17 total (106 map meshes + 121 props + 32 FX + 4 scatter = 263).
    expected_counts = {"StaticMeshActor": 263, "DirectionalLight": 2, "SkyLight": 1,
                       "SkyAtmosphere": 1, "PointLight": 17, "PostProcessVolume": 1,
                       "ExponentialHeightFog": 1}
    class_mismatch = sum(1 for key, value in expected_counts.items()
                         if class_counts.get(key, 0) != value)
    problems = assets["problems"] + placement["problems"]
    previous_sha = None
    if os.path.exists(VERIFY_LEDGER):
        try:
            previous_sha = read_json(VERIFY_LEDGER).get("manifest_sha256")
        except ValueError:
            previous_sha = None
    manifest = {"assets": {"meshes": assets["mesh_present"], "mics": assets["mic_present"]},
                "placements": placement["manifest"], "class_counts": class_counts,
                "plan_sha256": plan_sha(plan)}
    manifest_sha = sha256_bytes(canonical(manifest).encode("utf-8"))
    rerun_changed = "N/A (first verify)" if previous_sha is None else (
        0 if previous_sha == manifest_sha else 1)
    log("MESH_ASSETS: %d/%d" % (assets["mesh_present"], len(plan["models"])))
    log("MIC_ASSETS: %d/%d" % (assets["mic_present"], len(plan["material_assets"])))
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
        "mic_assets": assets["mic_present"], "prop_actors": placement["prop_actors"],
        "class_counts": class_counts, "problems": problems, "assets": manifest["assets"],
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
          and placement["prop_actors"] == len(plan["placements"])
          and placement["level_actors"] == 287
          and class_mismatch == 0
          and rerun_changed in (0, "N/A (first verify)")
          and bool(restored_level) and restored_camera == 0)
    log("OBJECTS_VERIFY: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_status():
    log("STATUS: plan=%s conversion=%s assets=%s placement=%s verify=%s" % (
        os.path.exists(PLAN), os.path.exists(CONVERSION), os.path.exists(ASSETS_LEDGER),
        os.path.exists(BUILD_LEDGER), os.path.exists(VERIFY_LEDGER)))
    if unreal is not None:
        log("STATUS: mesh_exists=%s mic_exists=%s" % (
            asset_exists(MESH_DIR + "/baboo_01"),
            asset_exists(MATERIAL_DIR + "/MI_pfefab_grass_02")))
    return 0


def cli():
    try:
        argv = sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else []
    except Exception:  # noqa: BLE001
        argv = []
    mode = None
    for token in argv:
        if token.startswith("--"):
            mode = token[2:]
    if mode is None:
        command = read_command(default_mode="status")
        mode = command.get("mode", "status")
    return mode


def main():
    try:
        mode = cli()
        if mode == "verify-inputs":
            return mode_verify_inputs()
        if mode == "convert":
            return mode_convert()
        if mode == "verify":
            if unreal is None:
                return mode_verify_data()
            return mode_verify_ue()
        if mode == "pilot":
            return mode_pilot()
        if mode == "build-assets":
            return mode_build_assets()
        if mode == "reimport":
            return mode_reimport()
        if mode == "build":
            return mode_build()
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
