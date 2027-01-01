"""LXJ-467/LXJ-759: bind materials/textures to the replica map (17: 105 STM + terrain; 19: 28 STM + terrain).

Map 17 (Lanzhou, LXJ-467..486) is the default; map 19 (Yumen, LXJ-759) is selected with
`--map 19` / env LXJ_REPLICA_MAP=19 / `select_map("19")` (the editor wrapper
Tools/replica_map19_materials.py does the same inside run_python).

Plain Python (no editor) modes:
    py Tools/replica_map_materials.py --verify-inputs [--map 19]   freeze inputs, build the plan
    py Tools/replica_map_materials.py --plan [--map 19]            rebuild + print the plan summary
    py Tools/replica_map_materials.py --bake [--map 19]            bake the 4 ground PNGs + ledger
    py Tools/replica_map_materials.py --verify [--map 19]          data-side determinism / accounting

Editor / commandlet modes (Saved/ReplicaMapMaterials/<map>/command.json selects the mode):
    {"mode":"pilot"}     <=12 saved assets in the running GUI editor (pilot)
    {"mode":"build"}     official pythonscript commandlet: rest of the assets + slot binding
    {"mode":"verify"}    read back every slot / instance / texture / terrain material
    {"mode":"rollback","yes":true}  delete the new asset root + local ledgers

Contracts (LXJ-465/466 data side is read-only here):
  * STM material name (168-byte record in 17.stm, parsed by replica_map_convert.py) is resolved to
    a texture asset under /Game/Replica/Textures/Map from the LXJ-454 ledger.  LXJ-482/483 fixed
    the client-runtime identity: the fixed CN2025 CTextureManager::AddTexture loads .tif/.TIF
    directly through its TIF branch and flips the image rows (SS3DRendererForMuk.dll 0x6400ba70),
    with no DDS fallback; it tries DDS then TGA for .tga/.TGA materials.  Therefore STM .tif
    slots require the TIF candidate, STM .tga slots use dds > tga, and only HFL/other fallbacks
    keep the old dds > tif > tga candidate order.  test4.TIF has no payload anywhere in the fixed
    inputs and gets MI_unresolved.
  * masked follows the fixed client (LXJ-485/486): every resolved STM material whose source name is
    .tif/.TIF uses M_Map17_Masked; the fixed client TIF AddTexture branch sets texture flag
    0x10000000, the material builder propagates it to dwAlpha, and the render path enables
    ALPHATESTENABLE with ALPHAREF=200/ALPHAFUNC=GREATER plus SRCALPHA/INVSRCALPHA blend.  .tga
    stays Opaque base (all STM materials have TRANSP_TYPE_FILTER, but only TIF textures carry the
    0x10000000 opacity flag).  The UE Masked master matches the alpha-test threshold (clip
    200/255) but does not replicate the extra blend.  The old alpha_min < 128 and semi <= 30%
    histogram heuristic (LXJ-467..485) is retired; see Docs/MAP-TEXTURE-V-TRUTH-17.md §7B/§8.
  * HFL tile table: cell low 14 bits = texture-table slot, high 2 bits = direction 0..3.  Missing
    tiles fall back to the most common used slot (slot 0 tile_54-01.dds), exactly like the old
    bake_ground.py.  Ground PNGs: index (256x256 R=atlas slot G=direction), atlas (8x8 tiles of
    64x64), macro (256x256 average colour per cell), shade (513x513 from vch.bin, per HFL object
    block of (faces_per_obj+1)^2).
  * Readback in a pythonscript commandlet: MaterialEditingLibrary.get_material_used_textures
    returned an empty array for a graph that get_material_expressions shows has 4 TextureSample
    textures (measured 2026-12-16 on M_Map17_Ground), so the material graph readback uses
    get_material_expressions + each TextureSample's texture property (work in editor and
    commandlet).  Deleting a still-loaded asset in the same process fails with an ObjectTools
    ForceDeleteObjects ensure; in the editor collect_garbage() first, in a commandlet clean up
    after the process exits.
"""
import collections
import hashlib
import json
import os
import struct
import sys

try:
    import unreal
except ImportError:  # plain Python modes run without the editor
    unreal = None

if unreal is not None:
    PROJECT = os.path.abspath(unreal.Paths.project_dir())
    _TOOLS = os.path.join(PROJECT, "Tools")
else:
    PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    _TOOLS = os.path.dirname(os.path.abspath(__file__))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import replica_texture_png as RTP  # noqa: E402

RESEARCH_ROOT = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")
DEFAULT_MAP = "17"
# Per-map material/texture contract frozen from Saved/ReplicaMap/<map>/.
#   "17" = LXJ-467..486 (Lanzhou): 105 STM buckets (96 stems, 95 resolved, 1 missing test4.TIF),
#          70 HFL slots (55 used, 22 used slots missing), pilot slots 0/35.
#   "19" = LXJ-759 (Yumen): 28 STM buckets (21 stems, all resolved, 0 missing; 7 TIF stems ->
#          masked), 39 HFL slots (36 used, 0 missing), pilot slots 0 (n_tree_002.tif masked) and
#          9 (19_gate.tga opaque).  All 19 textures are Map.pak shared entries (2026 identical).
MAP_CONFIGS = {
    "17": {
        "expected_materials": 105,
        "expected_material_missing": 1,
        "expected_stm_stems": 96,
        "expected_hfl_slots": 70,
        "expected_hfl_used": 55,
        "expected_hfl_missing_used": 22,
        "expected_atlas_tiles": 55,
        "pilot_stm_slots": (0, 35),  # slot 0 jp_roof02 (opaque), slot 35 n_grass_002 (masked)
        "frozen_project": {
            "Saved/ReplicaMap/17/materials.json": "571fefc7ace50a0dd52e862ad6e4bc2098255c5cbf64d56eec5c5420b84f40cd",
            "Saved/ReplicaMap/17/hfl.json": "7f2ff851a8f407ed73dcc7ba2ba35e43d83f18cf79e202d384f38a1baf9cd71e",
            "Saved/ReplicaMap/17/vch.bin": "5c07a8b386b75aa44891183157dbb55e467a9b583ccfdbf94fcb02e52eb9172c",
            "Saved/ReplicaTexture/assets.jsonl": "d5db9fa13ecb0442af369e57ec6b1f7bc611430f4195695afeb65219df7aaabd",
        },
        "frozen_research": {
            "Reports/image-census-records.jsonl": "97dbb9a76479bfbf258d4ca8fe6cb6dcd8424d0b8cd8ef99b819a7f9e82fbf0e",
        },
    },
    "19": {
        "expected_materials": 28,
        "expected_material_missing": 0,
        "expected_stm_stems": 21,
        "expected_hfl_slots": 39,
        "expected_hfl_used": 36,
        "expected_hfl_missing_used": 0,
        "expected_atlas_tiles": 36,
        "pilot_stm_slots": (0, 9),  # slot 0 n_tree_002.tif (masked), slot 9 19_gate.tga (opaque)
        "frozen_project": {
            "Saved/ReplicaMap/19/materials.json": "3e955d0e84a6724ff6d6e19e793e6557eac08fce608faaf14c2dbd1f5be645ea",
            "Saved/ReplicaMap/19/hfl.json": "5d9e61ca762d2b4cc5c36fa5758fa26e7c0effd698a2a28de6b022964596b32d",
            "Saved/ReplicaMap/19/vch.bin": "5073234ec007fb387cc839505c2f0fb54361df1fa9af60b9173b1ec0c30a7d9d",
            "Saved/ReplicaTexture/assets.jsonl": "d5db9fa13ecb0442af369e57ec6b1f7bc611430f4195695afeb65219df7aaabd",
        },
        "frozen_research": {
            "Reports/image-census-records.jsonl": "97dbb9a76479bfbf258d4ca8fe6cb6dcd8424d0b8cd8ef99b819a7f9e82fbf0e",
        },
    },
}
TEXTURE_LEDGER = os.path.join(PROJECT, "Saved", "ReplicaTexture", "assets.jsonl")
CENSUS_RECORDS = os.path.join(RESEARCH_ROOT, "Reports", "image-census-records.jsonl")
TEXTURE_PREFIX = "/Game/Replica/Textures/Map/"
TEXTURE_PREFERENCE = ("dds", "tif", "tga")
ATLAS_COLUMNS = 8
TILE_SIZE = 64
GROUND_EXTENT = 51200.0

BASE_TEX_PARAM = "BaseTex"
FLAT_COLOR = (0.18, 0.17, 0.15)
FLAT_ROUGHNESS = 0.9
BASE_ROUGHNESS = 0.8
MASK_CLIP = 200.0 / 255.0

GROUND_TEXTURE_KEYS = ("index", "atlas", "macro", "shade")
GROUND_TEXTURE_OPTIONS = {
    "index": {"srgb": False, "nearest": True, "hdr": True, "no_mips": True, "mips": False},
    "atlas": {"srgb": True, "nearest": False, "hdr": False, "no_mips": False, "mips": True},
    "macro": {"srgb": True, "nearest": False, "hdr": False, "no_mips": False, "mips": True},
    "shade": {"srgb": False, "nearest": False, "hdr": True, "no_mips": True, "mips": False},
}


def select_map(map_id):
    """Select the map configuration; the default map 17 keeps the LXJ-467..486 contract."""
    global MAP_ID, DATA_ROOT, LOCAL_ROOT, GROUND_DIR, PLAN, GROUND_PLAN, COMMAND
    global PILOT_LEDGER, BUILD_LEDGER, VERIFY_LEDGER, ASSET_ROOT, TERRAIN_MESH_ASSET
    global MATERIAL_ROOT, GROUND_TEX_DIR, MIC_DIR, MASTER_BASE, MASTER_MASKED, MASTER_FLAT
    global MASTER_GROUND, MI_UNRESOLVED, EXPECTED_MATERIALS, EXPECTED_MATERIAL_MISSING
    global EXPECTED_STM_STEMS, EXPECTED_HFL_SLOTS, EXPECTED_HFL_USED
    global EXPECTED_HFL_MISSING_USED, EXPECTED_ATLAS_TILES, PILOT_STM_SLOTS
    global FROZEN_PROJECT, FROZEN_RESEARCH, GROUND_TEXTURE_NAMES
    if map_id not in MAP_CONFIGS:
        raise ValueError("unsupported map id %r (supported: %s)"
                         % (map_id, ", ".join(sorted(MAP_CONFIGS))))
    cfg = MAP_CONFIGS[map_id]
    MAP_ID = map_id
    DATA_ROOT = os.path.join(PROJECT, "Saved", "ReplicaMap", MAP_ID)
    LOCAL_ROOT = os.path.join(PROJECT, "Saved", "ReplicaMapMaterials", MAP_ID)
    GROUND_DIR = os.path.join(LOCAL_ROOT, "ground")
    PLAN = os.path.join(LOCAL_ROOT, "materials_plan.json")
    GROUND_PLAN = os.path.join(LOCAL_ROOT, "ground_plan.json")
    COMMAND = os.path.join(LOCAL_ROOT, "command.json")
    PILOT_LEDGER = os.path.join(LOCAL_ROOT, "pilot.json")
    BUILD_LEDGER = os.path.join(LOCAL_ROOT, "build.json")
    VERIFY_LEDGER = os.path.join(LOCAL_ROOT, "verify.json")
    ASSET_ROOT = "/Game/Replica/Map/%s" % MAP_ID
    TERRAIN_MESH_ASSET = ASSET_ROOT + "/terrain"
    MATERIAL_ROOT = "/Game/Replica/Map/%s_Materials" % MAP_ID
    GROUND_TEX_DIR = MATERIAL_ROOT + "/Ground"
    MIC_DIR = MATERIAL_ROOT + "/Instances"
    MASTER_BASE = MATERIAL_ROOT + "/M_Map%s_Base" % MAP_ID
    MASTER_MASKED = MATERIAL_ROOT + "/M_Map%s_Masked" % MAP_ID
    MASTER_FLAT = MATERIAL_ROOT + "/M_Map%s_Flat" % MAP_ID
    MASTER_GROUND = MATERIAL_ROOT + "/M_Map%s_Ground" % MAP_ID
    MI_UNRESOLVED = MIC_DIR + "/MI_unresolved"
    EXPECTED_MATERIALS = cfg["expected_materials"]
    EXPECTED_MATERIAL_MISSING = cfg["expected_material_missing"]
    EXPECTED_STM_STEMS = cfg["expected_stm_stems"]
    EXPECTED_HFL_SLOTS = cfg["expected_hfl_slots"]
    EXPECTED_HFL_USED = cfg["expected_hfl_used"]
    EXPECTED_HFL_MISSING_USED = cfg["expected_hfl_missing_used"]
    EXPECTED_ATLAS_TILES = cfg["expected_atlas_tiles"]
    PILOT_STM_SLOTS = tuple(cfg["pilot_stm_slots"])
    FROZEN_PROJECT = dict(cfg["frozen_project"])
    FROZEN_RESEARCH = dict(cfg["frozen_research"])
    GROUND_TEXTURE_NAMES = {
        "index": "T_Map%s_GroundIndex" % MAP_ID,
        "atlas": "T_Map%s_GroundAtlas" % MAP_ID,
        "macro": "T_Map%s_GroundMacro" % MAP_ID,
        "shade": "T_Map%s_GroundShade" % MAP_ID,
    }


def requested_map(argv=None):
    """Map id from `--map <id>` / `--map=<id>` (plain-Python argv) or env LXJ_REPLICA_MAP."""
    if argv is None:
        try:
            argv = sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else []
        except Exception:  # noqa: BLE001 - run_python may not expose sys.argv
            argv = []
    for index, token in enumerate(argv):
        if token == "--map" and index + 1 < len(argv):
            return argv[index + 1]
        if token.startswith("--map="):
            return token.split("=", 1)[1]
    return os.environ.get("LXJ_REPLICA_MAP") or MAP_ID


select_map(DEFAULT_MAP)


def log(message):
    print(message, flush=True)


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, sort_keys=True, indent=1)
        handle.write("\n")


def write_bytes(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(data)


def read_jsonl(path):
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def normalize_object_path(path):
    text = str(path)
    if "." in text.rsplit("/", 1)[-1]:
        return text.rsplit(".", 1)[0]
    return text


# ------------------------------------------------------------------------------- frozen inputs

def check_frozen():
    """Verify the frozen input hashes. Returns (mismatches, rows)."""
    mismatches = 0
    rows = []
    for relative, expected in sorted(FROZEN_PROJECT.items()):
        path = os.path.join(PROJECT, *relative.split("/"))
        actual = sha256_file(path) if os.path.exists(path) else None
        ok = actual == expected
        if not ok:
            mismatches += 1
        rows.append({"scope": "project", "path": relative, "expected": expected,
                     "actual": actual, "ok": ok})
    for relative, expected in sorted(FROZEN_RESEARCH.items()):
        path = os.path.join(RESEARCH_ROOT, *relative.split("/"))
        actual = sha256_file(path) if os.path.exists(path) else None
        ok = actual == expected
        if not ok:
            mismatches += 1
        rows.append({"scope": "research", "path": relative, "expected": expected,
                     "actual": actual, "ok": ok})
    return mismatches, rows


def load_census():
    census = {}
    for row in read_jsonl(CENSUS_RECORDS):
        census[row["identity"]] = row
    return census


def load_texture_index():
    """Map-bucket entry list + {stem: {ext: [entry, ...]}}; duplicate guard recorded."""
    entries = []
    index = {}
    duplicates = []
    for row in read_jsonl(TEXTURE_LEDGER):
        path = row["object_path"]
        if not path.startswith(TEXTURE_PREFIX):
            continue
        relative = path[len(TEXTURE_PREFIX):]
        name = relative.rsplit("/", 1)[-1]
        stem, sep, ext = name.rpartition("__")
        if not sep:
            raise ValueError("texture asset name without __ext: %s" % path)
        entry = {
            "object_path": path, "identity": row["identity"], "stem": stem.lower(),
            "ext": ext, "width": row["width"], "height": row["height"],
            "png_sha256": row["png_sha256"], "rgba_sha256": row["rgba_sha256"],
        }
        entries.append(entry)
        bucket = index.setdefault(entry["stem"], {})
        bucket.setdefault(ext, []).append(entry)
    for stem, bucket in index.items():
        for ext, rows in bucket.items():
            if len(rows) > 1:
                duplicates.append({"stem": stem, "ext": ext,
                                   "paths": sorted(row["object_path"] for row in rows)})
    return entries, index, sorted(duplicates)


_DECODE_CACHE = {}


class DecodeProblem(Exception):
    pass


def decode_entry(entry, census):
    key = entry["identity"]
    if key in _DECODE_CACHE:
        return _DECODE_CACHE[key]
    record = census.get(key)
    if record is None:
        raise DecodeProblem("census record missing for %s" % key)
    payload_path = RTP.payload_path(record)
    if not os.path.exists(payload_path):
        raise DecodeProblem("payload missing: %s" % payload_path)
    with open(payload_path, "rb") as handle:
        payload = handle.read()
    if sha256_bytes(payload) != record.get("sha256"):
        raise DecodeProblem("payload sha256 mismatch for %s" % key)
    try:
        width, height, rgba = RTP.decode_base_surface(record, payload)
    except Exception as error:  # noqa: BLE001 - report the real decoder problem
        raise DecodeProblem("decode failed for %s: %s: %s" % (key, type(error).__name__, error))
    if sha256_bytes(rgba) != entry["rgba_sha256"]:
        raise DecodeProblem("rgba sha256 mismatch against LXJ-454 ledger for %s" % key)
    _DECODE_CACHE[key] = (width, height, rgba)
    return width, height, rgba


def alpha_stats(rgba):
    alphas = rgba[3::4]
    count = len(alphas)
    zero = sum(1 for value in alphas if value == 0)
    full = sum(1 for value in alphas if value == 255)
    semi = count - zero - full
    return {
        "pixels": count, "alpha_zero": zero, "alpha_full": full, "alpha_semi": semi,
        "alpha_min": min(alphas) if alphas else None, "alpha_max": max(alphas) if alphas else None,
        "semi_percent": round(100.0 * semi / count, 2) if count else 0.0,
    }


def resolve_texture(index, name, client_preference=None):
    """(chosen entry or None, problem or None, candidates list)."""
    base = os.path.basename(name.replace("\\", "/"))
    stem = os.path.splitext(base)[0].lower()
    bucket = index.get(stem, {})
    candidates = []
    for ext in sorted(bucket):
        for entry in sorted(bucket[ext], key=lambda item: item["object_path"]):
            candidates.append({"ext": ext, "object_path": entry["object_path"],
                               "identity": entry["identity"]})
    preference = client_preference or TEXTURE_PREFERENCE
    for ext in preference:
        rows = bucket.get(ext) or []
        if len(rows) == 1:
            return rows[0], None, candidates
        if len(rows) > 1:
            return None, "ambiguous_%s" % ext, candidates
    return None, "missing_texture", candidates


def stm_texture_preference(name):
    """Client CTextureManager::AddTexture branch for this STM material name.

    .tif/.TIF loads the TIF branch only (no DDS fallback); .tga/.TGA tries DDS then TGA.
    The fixed client's TIF loader flips rows, which the converter compensates with V=1-v.
    """
    extension = os.path.splitext(os.path.basename(name.replace("\\", "/")))[1].lower()
    if extension == ".tif":
        return ("tif",)
    if extension == ".tga":
        return ("dds", "tga")
    return None


def sanitize_asset_stem(stem):
    return "".join(ch if (ch.isalnum() or ch in "_-") else "_" for ch in stem)


def mic_asset(stem):
    return MIC_DIR + "/MI_" + sanitize_asset_stem(stem)


# ------------------------------------------------------------------------------------- plan

def build_plan():
    """Resolve the material/texture plan from the frozen inputs (pure Python)."""
    materials_doc = read_json(os.path.join(DATA_ROOT, "materials.json"))
    hfl = read_json(os.path.join(DATA_ROOT, "hfl.json"))
    census = load_census()
    entries, index, duplicates = load_texture_index()
    entries_by_path = {entry["object_path"]: entry for entry in entries}

    problems = []
    if duplicates:
        problems.append("duplicate (stem, ext) rows in the Map texture bucket: %s" % duplicates[:3])

    # ---- STM material table
    materials = sorted(materials_doc["materials"], key=lambda item: item["index"])
    if [item["index"] for item in materials] != list(range(EXPECTED_MATERIALS)):
        problems.append("STM material indices are not 0..%d" % (EXPECTED_MATERIALS - 1))
    stm_rows = []
    stems = {}
    missing_stems = []
    for material in materials:
        name = material["name"]
        base = os.path.basename(name.replace("\\", "/"))
        stem = os.path.splitext(base)[0].lower()
        source_is_tif = os.path.splitext(base)[1].lower() == ".tif"
        chosen, problem, candidates = resolve_texture(
            index, name, stm_texture_preference(name))
        alpha = None
        masked = False
        if chosen is not None:
            try:
                _width, _height, rgba = decode_entry(chosen, census)
                alpha = alpha_stats(rgba)
                masked = source_is_tif
                if source_is_tif and chosen["ext"] != "tif":
                    problems.append("TIF material %s resolved to non-TIF texture %s"
                                    % (name, chosen["ext"]))
            except DecodeProblem as error:
                chosen = None
                problem = str(error)
        if chosen is None and stem not in missing_stems:
            missing_stems.append(stem)
        stems[stem] = {"stem": stem, "masked": masked, "alpha": alpha,
                       "texture_asset": chosen["object_path"] if chosen else None}
        stm_rows.append({
            "slot": material["index"],
            "material_name": name,
            "stem": stem,
            "mesh_asset": "%s/stm_material_%03d" % (ASSET_ROOT, material["index"]),
            "candidates": candidates,
            "chosen": chosen["object_path"] if chosen else None,
            "chosen_identity": chosen["identity"] if chosen else None,
            "ext": chosen["ext"] if chosen else None,
            "texture_asset": chosen["object_path"] if chosen else None,
            "width": chosen["width"] if chosen else None,
            "height": chosen["height"] if chosen else None,
            "alpha": alpha,
            "masked": masked,
            "problem": problem,
            "material_asset": MI_UNRESOLVED if chosen is None else mic_asset(stem),
            "master": "flat" if chosen is None else ("masked" if masked else "base"),
        })

    # instances: one MIC per unique resolved stem; guard mic-name collisions
    instances = []
    mic_names = {}
    for stem in sorted(stems):
        info = stems[stem]
        if info["texture_asset"] is None:
            continue
        name = mic_asset(stem).rsplit("/", 1)[-1]
        if name in mic_names and mic_names[name] != stem:
            problems.append("MIC name collision: %s for %s and %s"
                            % (name, mic_names[name], stem))
        mic_names[name] = stem
        instances.append({
            "stem": stem, "name": name, "asset": mic_asset(stem),
            "master": "masked" if info["masked"] else "base",
            "texture_asset": info["texture_asset"], "masked": info["masked"],
        })

    # ---- HFL texture table
    textures = hfl["textures"]
    if len(textures) != EXPECTED_HFL_SLOTS:
        problems.append("HFL texture table has %d entries (expected %d)"
                        % (len(textures), EXPECTED_HFL_SLOTS))
    cells = hfl["cells"]["values"]
    cell_counts = collections.Counter(value & 0x3FFF for value in cells)
    used_slots = sorted(cell_counts)
    if len(used_slots) != EXPECTED_HFL_USED:
        problems.append("HFL used slots = %d (expected %d)" % (len(used_slots), EXPECTED_HFL_USED))
    fallback_slot = max(cell_counts.items(), key=lambda item: (item[1], -item[0]))[0]
    slot_of = {slot: index_in_atlas for index_in_atlas, slot in enumerate(used_slots)}
    fallback_name = textures[fallback_slot]["name"]
    fallback_entry, _fallback_problem, _fallback_candidates = resolve_texture(index, fallback_name)
    hfl_rows = []
    hfl_missing_used = []
    missing_cells = 0
    for slot, texture in enumerate(textures):
        name = texture["name"]
        base = os.path.basename(name.replace("\\", "/"))
        stem = os.path.splitext(base)[0].lower() if os.path.splitext(base)[1] else base.lower()
        chosen, problem, candidates = resolve_texture(index, name)
        cells_count = cell_counts.get(slot, 0)
        used = cells_count > 0
        missing = chosen is None
        if missing and used:
            hfl_missing_used.append(slot)
            missing_cells += cells_count
        row = {
            "slot": slot, "name": name, "stem": stem, "cells": cells_count, "used": used,
            "candidates": candidates,
            "chosen": chosen["object_path"] if chosen else None,
            "chosen_identity": chosen["identity"] if chosen else None,
            "texture_asset": chosen["object_path"] if chosen else None,
            "missing": missing, "problem": problem,
            "atlas_slot": slot_of.get(slot) if used else None,
            "fallback": None,
        }
        if missing and used:
            row["fallback"] = {
                "slot": fallback_slot, "name": fallback_name,
                "texture_asset": fallback_entry["object_path"] if fallback_entry else None,
            }
        hfl_rows.append(row)

    if len(used_slots) > ATLAS_COLUMNS * ATLAS_COLUMNS:
        problems.append("used HFL tiles %d > atlas slots %d"
                        % (len(used_slots), ATLAS_COLUMNS * ATLAS_COLUMNS))

    # ---- ground files/options summary (written by --bake; hashes added there)
    ground = {
        "files": {
            key: "Saved/ReplicaMapMaterials/%s/ground/ground_%s_%s.png"
                 % (MAP_ID, MAP_ID, key)
            for key in GROUND_TEXTURE_KEYS
        },
        "textures": {key: GROUND_TEX_DIR + "/" + GROUND_TEXTURE_NAMES[key]
                     for key in GROUND_TEXTURE_KEYS},
        "options": GROUND_TEXTURE_OPTIONS,
        "cell_width": hfl["header"]["tile_num_x"],
        "cell_height": hfl["header"]["tile_num_z"],
        "tile_size": hfl["header"]["tile_size"],
        "extent": hfl["header"]["width"],
        "face_size": hfl["header"]["face_size"],
        "atlas": {"columns": ATLAS_COLUMNS, "tile_size": TILE_SIZE,
                  "width": ATLAS_COLUMNS * TILE_SIZE, "height": ATLAS_COLUMNS * TILE_SIZE,
                  "tiles": len(used_slots)},
        "index": {"width": hfl["header"]["tile_num_x"], "height": hfl["header"]["tile_num_z"]},
        "macro": {"width": hfl["header"]["tile_num_x"], "height": hfl["header"]["tile_num_z"]},
        "shade": {"width": hfl["header"]["obj_x"] * hfl["header"]["faces_per_obj"] + 1,
                  "height": hfl["header"]["obj_z"] * hfl["header"]["faces_per_obj"] + 1},
        "fallback_slot": fallback_slot,
        "fallback_name": fallback_name,
        "fallback_texture_asset": fallback_entry["object_path"] if fallback_entry else None,
        "missing_cells": missing_cells,
        "missing_used_slots": hfl_missing_used,
        "vch_records": hfl["vertex_color"]["count"],
        "total_cells": len(cells),
    }

    plan = {
        "map": MAP_ID,
        "rule": {
            "texture_resolution": "LXJ-482/483 client identity: STM .tif requires .tif (the fixed "
                                  "client AddTexture TIF branch has no DDS fallback and flips "
                                  "image rows); STM .tga uses dds > tga; HFL/other fallbacks keep "
                                  "dds > tif > tga.  Map bucket only.",
            "masked": "LXJ-485/486 fixed client: STM source name .tif/.TIF -> masked (TIF texture "
                      "flag 0x10000000 -> material dwAlpha -> ALPHATESTENABLE with ALPHAREF=200/"
                      "ALPHAFUNC=GREATER plus SRCALPHA/INVSRCALPHA blend); .tga stays base.  UE "
                      "Masked master matches the test threshold only; blend is not replicated",
            "hfl_missing_tiles": "fall back to the most common used slot (%d: %s)"
                                 % (fallback_slot, fallback_name),
            "ground_coordinates": "uv = (WorldPosition.x, -WorldPosition.y) / %d; "
                                  "cell = floor(uv * %d); R=atlas slot, G=direction"
                                  % (hfl["header"]["width"], hfl["header"]["tile_num_x"]),
        },
        "frozen": {
            "project": FROZEN_PROJECT, "research": FROZEN_RESEARCH,
        },
        "texture_bucket": {
            "prefix": TEXTURE_PREFIX, "assets": len(entries), "stems": len(index),
            "duplicates": duplicates,
        },
        "stm": {
            "slots": len(stm_rows),
            "unique_stems": len(stems),
            "resolved_unique": len([value for value in stems.values()
                                    if value["texture_asset"] is not None]),
            "missing_unique": len(missing_stems),
            "missing_stems": sorted(missing_stems),
            "masked_unique": len([value for value in stems.values() if value["masked"]]),
            "masked_stems": sorted(stem for stem, value in stems.items() if value["masked"]),
            "rows": stm_rows,
            "stems": {stem: stems[stem] for stem in sorted(stems)},
        },
        "hfl": {
            "slots": len(hfl_rows),
            "used_slots": len(used_slots),
            "missing_used": len(hfl_missing_used),
            "missing_used_slots": hfl_missing_used,
            "missing_cells": missing_cells,
            "rows": hfl_rows,
        },
        "materials": {
            "root": MATERIAL_ROOT,
            "masters": {"base": MASTER_BASE, "masked": MASTER_MASKED,
                        "flat": MASTER_FLAT, "ground": MASTER_GROUND},
            "ground_textures": {key: GROUND_TEX_DIR + "/" + GROUND_TEXTURE_NAMES[key]
                                for key in GROUND_TEXTURE_KEYS},
            "base": {"roughness": BASE_ROUGHNESS, "two_sided": True,
                     "texture_parameter": BASE_TEX_PARAM},
            "masked": {"roughness": BASE_ROUGHNESS, "two_sided": True,
                       "texture_parameter": BASE_TEX_PARAM,
                       "opacity_mask_clip": round(MASK_CLIP, 6)},
            "flat": {"color": list(FLAT_COLOR), "roughness": FLAT_ROUGHNESS,
                     "two_sided": True},
            "instances": instances,
            "unresolved": {
                "stems": sorted(missing_stems), "asset": MI_UNRESOLVED,
                "master": "flat", "name": MI_UNRESOLVED.rsplit("/", 1)[-1],
            },
            "terrain_mesh": TERRAIN_MESH_ASSET,
            "mesh_root": ASSET_ROOT,
        },
        "ground": ground,
        "problems": problems,
    }
    return plan, {
        "missing_used_slots": hfl_missing_used,
        "census": census,
        "entries_by_path": entries_by_path,
        "hfl": hfl,
    }


# ------------------------------------------------------------------------------------ baking

def _resize_rgba(width, height, pixels, target):
    out = bytearray(target * target * 4)
    for y in range(target):
        source_y = min(height - 1, y * height // target)
        for x in range(target):
            source_x = min(width - 1, x * width // target)
            source = (source_y * width + source_x) * 4
            target_index = (y * target + x) * 4
            out[target_index:target_index + 4] = pixels[source:source + 4]
    return bytes(out)


def average_colour(pixels):
    total = [0, 0, 0]
    count = 0
    for offset in range(0, len(pixels), 4 * 16):
        total[0] += pixels[offset]
        total[1] += pixels[offset + 1]
        total[2] += pixels[offset + 2]
        count += 1
    return tuple(int(value / count) for value in total)


def build_shade(hfl, vch_bytes):
    header = hfl["header"]
    obj_x, obj_z = header["obj_x"], header["obj_z"]
    faces = header["faces_per_obj"]
    side = faces + 1
    grid = obj_x * faces + 1
    total = obj_x * obj_z * side * side
    if len(vch_bytes) != total * 4:
        raise ValueError("vch.bin is %d bytes, expected %d" % (len(vch_bytes), total * 4))
    values = struct.unpack_from("<%dI" % total, vch_bytes, 0)
    pixels = bytearray(grid * grid * 4)
    index = 0
    for oz in range(obj_z):
        for ox in range(obj_x):
            for lz in range(side):
                for lx in range(side):
                    value = values[index]
                    index += 1
                    target = ((oz * faces + lz) * grid + ox * faces + lx) * 4
                    pixels[target] = (value >> 16) & 0xFF
                    pixels[target + 1] = (value >> 8) & 0xFF
                    pixels[target + 2] = value & 0xFF
                    pixels[target + 3] = 255
    return grid, grid, bytes(pixels)


def bake_ground(plan, info, write=True):
    """Bake the 4 ground PNGs from the plan + frozen HFL/VCH. Returns the ground ledger."""
    hfl = info["hfl"]
    census = info["census"]
    files = {}
    width = hfl["header"]["tile_num_x"]
    height = hfl["header"]["tile_num_z"]
    used_rows = [row for row in plan["hfl"]["rows"] if row["used"]]
    used_rows.sort(key=lambda row: row["slot"])
    slot_of = {row["slot"]: slot_index for slot_index, row in enumerate(used_rows)}
    fallback_slot = plan["ground"]["fallback_slot"]
    fallback_row = next(row for row in plan["hfl"]["rows"] if row["slot"] == fallback_slot)
    fallback_entry = info["entries_by_path"].get(fallback_row["texture_asset"])
    if fallback_entry is None:
        raise ValueError("fallback tile texture asset missing from ledger: %s"
                         % fallback_row["texture_asset"])
    _fw, _fh, fallback_pixels = decode_entry(fallback_entry, census)
    if len(fallback_pixels) != TILE_SIZE * TILE_SIZE * 4:
        raise ValueError("fallback tile is %dx%d, expected %dx%d"
                         % (_fw, _fh, TILE_SIZE, TILE_SIZE))
    tiles = {}
    tile_rows = []
    missing_pixels = 0
    decoded_missing = 0
    for row in used_rows:
        entry = info["entries_by_path"].get(row["texture_asset"]) if row["chosen"] else None
        if entry is None:
            pixels = fallback_pixels
            decoded_missing += 1
            missing_pixels += row["cells"]
        else:
            tw, th, pixels = decode_entry(entry, census)
            if (tw, th) != (TILE_SIZE, TILE_SIZE):
                pixels = _resize_rgba(tw, th, pixels, TILE_SIZE)
        tiles[row["slot"]] = pixels
        tile_rows.append({
            "slot": row["slot"], "name": row["name"], "atlas_slot": slot_of[row["slot"]],
            "texture_asset": row["texture_asset"], "missing": not bool(row["chosen"]),
            "cells": row["cells"],
            "usage": "fallback(%s)" % plan["ground"]["fallback_name"]
            if not row["chosen"] else "resolved",
        })
    atlas_width = ATLAS_COLUMNS * TILE_SIZE
    atlas = bytearray(atlas_width * atlas_width * 4)
    for slot in used_rows:
        row = slot
        column = slot_of[slot["slot"]] % ATLAS_COLUMNS
        line = slot_of[slot["slot"]] // ATLAS_COLUMNS
        pixels = tiles[slot["slot"]]
        for y in range(TILE_SIZE):
            target_row = (line * TILE_SIZE + y) * atlas_width + column * TILE_SIZE
            source_row = y * TILE_SIZE
            atlas[target_row * 4:(target_row + TILE_SIZE) * 4] = \
                pixels[source_row * 4:(source_row + TILE_SIZE) * 4]
    slot_colour = {slot: average_colour(tiles[slot]) for slot in tiles}
    index_pixels = bytearray(width * height * 4)
    macro_pixels = bytearray(width * height * 4)
    cells = hfl["cells"]["values"]
    directions = collections.Counter()
    for z in range(height):
        for x in range(width):
            value = cells[x + z * width]
            cell = value & 0x3FFF
            direction = (value >> 14) & 0x3
            directions[direction] += 1
            slot = slot_of.get(cell, slot_of.get(fallback_slot))
            target = (z * width + x) * 4
            index_pixels[target] = slot
            index_pixels[target + 1] = direction
            index_pixels[target + 2] = 0
            index_pixels[target + 3] = 255
            red, green, blue = slot_colour.get(used_rows[slot]["slot"], (90, 110, 60))
            macro_pixels[target] = red
            macro_pixels[target + 1] = green
            macro_pixels[target + 2] = blue
            macro_pixels[target + 3] = 255
    with open(os.path.join(DATA_ROOT, "vch.bin"), "rb") as handle:
        vch_bytes = handle.read()
    shade_w, shade_h, shade_pixels = build_shade(hfl, vch_bytes)
    blobs = {
        "index": (width, height, bytes(index_pixels)),
        "atlas": (atlas_width, atlas_width, bytes(atlas)),
        "macro": (width, height, bytes(macro_pixels)),
        "shade": (shade_w, shade_h, shade_pixels),
    }
    shas = {}
    for key in GROUND_TEXTURE_KEYS:
        blob_w, blob_h, blob = blobs[key]
        encoded = RTP.png_encode(blob, blob_w, blob_h)
        shas[key] = sha256_bytes(encoded)
        if write:
            path = os.path.join(PROJECT, *plan["ground"]["files"][key].split("/"))
            write_bytes(path, encoded)
        files[key] = {"path": plan["ground"]["files"][key], "width": blob_w,
                      "height": blob_h, "sha256": shas[key]}
    ledger = {
        "map": MAP_ID,
        "files": files,
        "atlas_slots": len(used_rows),
        "atlas_columns": ATLAS_COLUMNS,
        "tiles": tile_rows,
        "fallback_slot": fallback_slot,
        "fallback_name": plan["ground"]["fallback_name"],
        "missing_used_slots": sorted(row["slot"] for row in used_rows if not row["chosen"]),
        "missing_cells": missing_pixels,
        "decoded_missing_tiles": decoded_missing,
        "directions": {str(key): value for key, value in sorted(directions.items())},
        "shade_tiles": "vch.bin: %d x %d object blocks of (%d+1)^2, grid %dx%d"
                       % (hfl["header"]["obj_x"], hfl["header"]["obj_z"],
                          hfl["header"]["faces_per_obj"], shade_w, shade_h),
        "cell_directions": {str(key): value for key, value in
                            sorted(collections.Counter(
                                (value >> 14) & 3 for value in cells).items())},
    }
    if write:
        write_json(GROUND_PLAN, ledger)
    return ledger


# ------------------------------------------------------------------------------- plain modes

def mode_verify_inputs():
    mismatches, rows = check_frozen()
    for row in rows:
        if not row["ok"]:
            log("INPUT_MISMATCH: %s %s expected %s actual %s"
                % (row["scope"], row["path"], row["expected"], row["actual"]))
    plan, info = build_plan()
    write_json(PLAN, plan)
    for problem in plan["problems"]:
        log("PLAN_PROBLEM: %s" % problem)
    missing_slots = [row["slot"] for row in plan["stm"]["rows"] if row["chosen"] is None]
    log("INPUT_HASH_MISMATCH: %d" % mismatches)
    log("MATERIALS: %d" % plan["stm"]["slots"])
    log("RESOLVED: %d" % (plan["stm"]["slots"] - len(missing_slots)))
    log("MISSING: %d" % len(missing_slots))
    for slot in missing_slots:
        row = next(item for item in plan["stm"]["rows"] if item["slot"] == slot)
        log("  MISSING_SLOT: %d %s (stem %s)" % (slot, row["material_name"], row["stem"]))
    ok = mismatches == 0 and not plan["problems"] and len(missing_slots) == EXPECTED_MATERIAL_MISSING
    log("INPUTS: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_plan():
    plan, _info = build_plan()
    write_json(PLAN, plan)
    for problem in plan["problems"]:
        log("PLAN_PROBLEM: %s" % problem)
    log("STM_SLOTS: %d" % plan["stm"]["slots"])
    log("UNIQUE_STEMS: %d" % plan["stm"]["unique_stems"])
    log("RESOLVED_UNIQUE: %d" % plan["stm"]["resolved_unique"])
    log("MISSING_UNIQUE: %d" % plan["stm"]["missing_unique"])
    log("MASKED: %d" % plan["stm"]["masked_unique"])
    log("HFL_SLOTS: %d" % plan["hfl"]["slots"])
    log("HFL_USED: %d" % plan["hfl"]["used_slots"])
    log("HFL_MISSING: %d" % plan["hfl"]["missing_used"])
    log("HFL_MISSING_CELLS: %d" % plan["hfl"]["missing_cells"])
    log("MIC_COUNT: %d" % len(plan["materials"]["instances"]))
    ok = (not plan["problems"] and plan["stm"]["slots"] == EXPECTED_MATERIALS
          and plan["stm"]["unique_stems"] == EXPECTED_STM_STEMS
          and plan["stm"]["missing_unique"] == EXPECTED_MATERIAL_MISSING
          and plan["hfl"]["used_slots"] == EXPECTED_HFL_USED
          and plan["hfl"]["missing_used"] == EXPECTED_HFL_MISSING_USED)
    log("PLAN: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_bake():
    plan, info = build_plan()
    write_json(PLAN, plan)
    ledger = bake_ground(plan, info, write=True)
    files = ledger["files"]
    for key in GROUND_TEXTURE_KEYS:
        log("GROUND_%s: %dx%d sha256 %s" % (key.upper(), files[key]["width"],
                                            files[key]["height"], files[key]["sha256"]))
    log("GROUND_ATLAS_TILES: %d/%d" % (ledger["atlas_slots"], ATLAS_COLUMNS * ATLAS_COLUMNS))
    log("GROUND_FALLBACK_CELLS: %d" % ledger["missing_cells"])
    log("GROUND_MISSING_SLOTS: %d" % len(ledger["missing_used_slots"]))
    ok = (not plan["problems"]
          and ledger["atlas_slots"] == EXPECTED_ATLAS_TILES
          and len(ledger["missing_used_slots"]) == EXPECTED_HFL_MISSING_USED
          and ledger["missing_cells"] == plan["hfl"]["missing_cells"])
    log("BAKE: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_verify_data():
    """Recompute plan + ground in memory and compare against what is on disk."""
    changed = 0
    problems = []
    plan, info = build_plan()
    if not os.path.exists(PLAN):
        problems.append("plan file missing; run --verify-inputs first")
    else:
        on_disk = read_json(PLAN)
        if on_disk != plan:
            changed += 1
            problems.append("plan differs from recomputation")
    if not os.path.exists(GROUND_PLAN):
        problems.append("ground ledger missing; run --bake first")
    else:
        old = read_json(GROUND_PLAN)
        ledger = bake_ground(plan, info, write=False)
        if old.get("files") != ledger.get("files"):
            changed += 1
            problems.append("ground PNG hashes differ from the on-disk ledger")
        for key in GROUND_TEXTURE_KEYS:
            path = os.path.join(PROJECT, *plan["ground"]["files"][key].split("/"))
            if not os.path.exists(path):
                changed += 1
                problems.append("ground PNG missing: %s" % path)
            elif sha256_file(path) != ledger["files"][key]["sha256"]:
                changed += 1
                problems.append("ground PNG differs from recomputation: %s" % key)
    for problem in problems:
        log("VERIFY_PROBLEM: %s" % problem)
    plan_sha = sha256_file(PLAN) if os.path.exists(PLAN) else "missing"
    log("RERUN_CHANGED: %d" % changed)
    log("PLAN_SHA256: %s" % plan_sha)
    log("MATERIAL_PLAN_VERIFY: %s" % ("PASS" if changed == 0 and not problems else "FAIL"))
    return 0 if changed == 0 and not problems else 1


# ---------------------------------------------------------------------------------- UE modes

def read_command(default_mode="status"):
    if os.path.exists(COMMAND):
        try:
            data = read_json(COMMAND)
            if isinstance(data, dict):
                return data
        except ValueError:
            pass
    return {"mode": default_mode}


def cli():
    try:
        argv = sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else []
    except Exception:  # noqa: BLE001 - run_python may not expose sys.argv
        argv = []
    mode = None
    yes = False
    skip_next = False
    for token in argv:
        if skip_next:
            skip_next = False
            continue
        if token == "--map":
            skip_next = True
        elif token.startswith("--map="):
            continue
        elif token == "--yes":
            yes = True
        elif token.startswith("--"):
            mode = token[2:]
    if mode is None:
        command = read_command()
        mode = command.get("mode", "status")
        yes = yes or bool(command.get("yes"))
    return mode, yes


def asset_exists(path):
    return bool(unreal.EditorAssetLibrary.does_asset_exist(path))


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


def path_of(asset):
    return normalize_object_path(asset.get_path_name()) if asset is not None else None


def material_texture_references(material):
    """Textures referenced by TextureSample expressions of a UMaterial (graph readback).

    In a pythonscript commandlet `MaterialEditingLibrary.get_material_used_textures` returns an
    empty array even for a material whose graph clearly has TextureSample nodes (measured
    2026-12-16 on M_Map17_Ground: 70 expressions, 4 TextureSample textures, used=0).  Reading the
    graph with the official get_material_expressions works in both the editor and the
    commandlet, so it is the readback used here.  Returns an empty set (and logs) when the API
    itself errors.
    """
    try:
        expressions = unreal.MaterialEditingLibrary.get_material_expressions(material)
    except Exception as error:  # noqa: BLE001 - report the real API problem
        log("  MATERIAL_EXPRESSIONS_ERROR: %s: %s" % (type(error).__name__, error))
        return set()
    refs = set()
    for expression in expressions:
        if expression.get_class().get_name() not in (
                "MaterialExpressionTextureSample", "MaterialExpressionTextureSampleParameter2D"):
            continue
        try:
            texture = expression.get_editor_property("texture")
        except Exception:  # noqa: BLE001 - expression without a texture pin
            texture = None
        if texture is not None:
            refs.add(path_of(texture))
    return refs


def expression_parameter_name(expression):
    try:
        return str(expression.get_editor_property("parameter_name"))
    except Exception:  # noqa: BLE001 - not a parameter expression
        return None


def master_ok(material, masked):
    """Check the official UMaterial master graph we build. Returns (ok, why)."""
    if material is None:
        return False, "load"
    if not isinstance(material, unreal.Material):
        return False, "class:%s" % material.get_class().get_name()
    if not bool(material.get_editor_property("two_sided")):
        return False, "two_sided"
    wanted = unreal.BlendMode.BLEND_MASKED if masked else unreal.BlendMode.BLEND_OPAQUE
    if material.get_editor_property("blend_mode") != wanted:
        return False, "blend_mode"
    if masked:
        clip = float(material.get_editor_property("opacity_mask_clip_value"))
        if abs(clip - MASK_CLIP) > 1e-4:
            return False, "opacity_mask_clip"
    library = unreal.MaterialEditingLibrary
    base_node = library.get_material_property_input_node(
        material, unreal.MaterialProperty.MP_BASE_COLOR)
    if base_node is None:
        return False, "base_color_input"
    if base_node.get_class().get_name() != "MaterialExpressionTextureSampleParameter2D":
        return False, "base_color_node"
    if expression_parameter_name(base_node) != BASE_TEX_PARAM:
        return False, "base_color_param"
    rough_node = library.get_material_property_input_node(
        material, unreal.MaterialProperty.MP_ROUGHNESS)
    if rough_node is None or rough_node.get_class().get_name() != "MaterialExpressionConstant":
        return False, "roughness_node"
    if abs(float(rough_node.get_editor_property("r")) - BASE_ROUGHNESS) > 1e-4:
        return False, "roughness_value"
    if masked:
        mask_node = library.get_material_property_input_node(
            material, unreal.MaterialProperty.MP_OPACITY_MASK)
        if mask_node is None:
            return False, "opacity_mask_input"
        if mask_node.get_class().get_name() != "MaterialExpressionTextureSampleParameter2D":
            return False, "opacity_mask_node"
        if expression_parameter_name(mask_node) != BASE_TEX_PARAM:
            return False, "opacity_mask_param"
    return True, None


def flat_ok(material):
    if material is None:
        return False, "load"
    if not isinstance(material, unreal.Material):
        return False, "class"
    if not bool(material.get_editor_property("two_sided")):
        return False, "two_sided"
    if material.get_editor_property("blend_mode") != unreal.BlendMode.BLEND_OPAQUE:
        return False, "blend_mode"
    library = unreal.MaterialEditingLibrary
    base_node = library.get_material_property_input_node(
        material, unreal.MaterialProperty.MP_BASE_COLOR)
    if base_node is None or base_node.get_class().get_name() != "MaterialExpressionConstant3Vector":
        return False, "base_color_node"
    colour = base_node.get_editor_property("constant")
    if (abs(colour.r - FLAT_COLOR[0]) > 1e-3 or abs(colour.g - FLAT_COLOR[1]) > 1e-3
            or abs(colour.b - FLAT_COLOR[2]) > 1e-3):
        return False, "base_color_value"
    rough_node = library.get_material_property_input_node(
        material, unreal.MaterialProperty.MP_ROUGHNESS)
    if rough_node is None or rough_node.get_class().get_name() != "MaterialExpressionConstant":
        return False, "roughness_node"
    if abs(float(rough_node.get_editor_property("r")) - FLAT_ROUGHNESS) > 1e-4:
        return False, "roughness_value"
    return True, None


def _create_master(asset_path, masked):
    name = asset_path.rsplit("/", 1)[-1]
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(name, MATERIAL_ROOT, unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        raise RuntimeError("create_asset failed for %s" % name)
    library = unreal.MaterialEditingLibrary
    sample = library.create_material_expression(
        material, unreal.MaterialExpressionTextureSampleParameter2D, -520, 0)
    sample.set_editor_property("parameter_name", BASE_TEX_PARAM)
    if not library.connect_material_property(
            sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR):
        raise RuntimeError("connect base color failed for %s" % name)
    roughness = library.create_material_expression(
        material, unreal.MaterialExpressionConstant, -520, 240)
    roughness.set_editor_property("r", BASE_ROUGHNESS)
    if not library.connect_material_property(
            roughness, "", unreal.MaterialProperty.MP_ROUGHNESS):
        raise RuntimeError("connect roughness failed for %s" % name)
    material.set_editor_property("two_sided", True)
    if masked:
        if not library.connect_material_property(
                sample, "A", unreal.MaterialProperty.MP_OPACITY_MASK):
            raise RuntimeError("connect opacity mask failed for %s" % name)
        material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
        material.set_editor_property("opacity_mask_clip_value", MASK_CLIP)
    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material


def ensure_master(asset_path, masked):
    """Returns the number of newly created assets (0 when the existing one is correct)."""
    name = asset_path.rsplit("/", 1)[-1]
    if asset_exists(asset_path):
        material = unreal.load_asset(asset_path)
        ok, why = master_ok(material, masked)
        if ok:
            return 0
        log("  FIX_MASTER %s (%s) -> delete + recreate" % (name, why))
        if not unreal.EditorAssetLibrary.delete_asset(asset_path):
            raise RuntimeError("delete_asset failed for %s" % asset_path)
    material = _create_master(asset_path, masked)
    ok, why = master_ok(material, masked)
    if not ok:
        raise RuntimeError("master still wrong after create: %s (%s)" % (asset_path, why))
    log("  CREATED_MASTER %s masked=%s" % (name, masked))
    return 1


def _create_flat(asset_path):
    name = asset_path.rsplit("/", 1)[-1]
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(name, MATERIAL_ROOT, unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        raise RuntimeError("create_asset failed for %s" % name)
    library = unreal.MaterialEditingLibrary
    base = library.create_material_expression(
        material, unreal.MaterialExpressionConstant3Vector, -400, 0)
    base.set_editor_property("constant", unreal.LinearColor(
        FLAT_COLOR[0], FLAT_COLOR[1], FLAT_COLOR[2], 1.0))
    library.connect_material_property(base, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = library.create_material_expression(
        material, unreal.MaterialExpressionConstant, -400, 200)
    rough.set_editor_property("r", FLAT_ROUGHNESS)
    library.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    material.set_editor_property("two_sided", True)
    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    return material


def ensure_flat_master(asset_path):
    name = asset_path.rsplit("/", 1)[-1]
    if asset_exists(asset_path):
        material = unreal.load_asset(asset_path)
        ok, why = flat_ok(material)
        if ok:
            return 0
        log("  FIX_MASTER %s (%s) -> delete + recreate" % (name, why))
        if not unreal.EditorAssetLibrary.delete_asset(asset_path):
            raise RuntimeError("delete_asset failed for %s" % asset_path)
    material = _create_flat(asset_path)
    ok, why = flat_ok(material)
    if not ok:
        raise RuntimeError("flat master still wrong after create: %s (%s)" % (asset_path, why))
    log("  CREATED_MASTER %s flat" % name)
    return 1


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
    if options.get("nearest"):
        texture.set_editor_property("filter", unreal.TextureFilter.TF_NEAREST)
    else:
        texture.set_editor_property("filter", unreal.TextureFilter.TF_DEFAULT)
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


def ensure_ground_texture(plan, key):
    asset_path = plan["ground"]["textures"][key]
    name = asset_path.rsplit("/", 1)[-1]
    options = plan["ground"]["options"][key]
    if asset_exists(asset_path):
        texture = unreal.load_asset(asset_path)
        ok, why = texture_ok(texture, options)
        if ok:
            return 0
        log("  FIX_TEXTURE %s (%s) -> delete + reimport" % (name, why))
        if not unreal.EditorAssetLibrary.delete_asset(asset_path):
            raise RuntimeError("delete_asset failed for %s" % asset_path)
    png_path = os.path.join(PROJECT, *plan["ground"]["files"][key].split("/"))
    if not os.path.exists(png_path):
        raise RuntimeError("ground PNG missing: %s (run --bake first)" % png_path)
    task = unreal.AssetImportTask()
    task.filename = png_path
    task.destination_path = GROUND_TEX_DIR
    task.destination_name = name
    task.automated = True
    task.save = True
    task.replace_existing = False
    task.replace_existing_settings = False
    task.factory = _texture_factory(options)
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    except Exception as error:  # noqa: BLE001 - report the real import failure
        raise RuntimeError("texture import failed for %s: %s: %s"
                           % (name, type(error).__name__, error))
    if not asset_exists(asset_path):
        raise RuntimeError("texture import produced nothing for %s (paths %r)"
                           % (name, list(task.imported_object_paths)))
    texture = unreal.load_asset(asset_path)
    _apply_texture_options(texture, options)
    unreal.EditorAssetLibrary.save_loaded_asset(texture)
    texture = unreal.load_asset(asset_path)
    ok, why = texture_ok(texture, options)
    if not ok:
        raise RuntimeError("ground texture options wrong after import: %s (%s)" % (name, why))
    log("  CREATED_TEXTURE %s" % name)
    return 1


def _node(library, material, cls, x, y):
    return library.create_material_expression(material, cls, x, y)


def ground_shading_ok(material, want_unlit):
    """True when an existing ground material already has the requested shading model.

    UNLIT_GROUND (LXJ-741): the 103 tile atlas + macro + VCH shade carry the original
    client's baked lighting, so the DefaultLit recipe gets re-lit by our warm sun and
    reads dark orange instead of the reference light grey-pink stone.  The fix is a
    map-local decision on the new client's /Game/Moxiang ground material; the shared
    /Game/Replica master of map 17 is never touched.
    """
    if material is None:
        return False
    try:
        library = unreal.MaterialEditingLibrary
        shading = material.get_editor_property("shading_model")
        emissive = library.get_material_property_input_node(
            material, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
        base = library.get_material_property_input_node(
            material, unreal.MaterialProperty.MP_BASE_COLOR)
    except Exception:  # noqa: BLE001 - older assets may lack the reflected accessors
        return False
    if want_unlit:
        # LXJ-775: the unlit recipe connects the colour Multiply node (Lerp(atlas, macro) *
        # shade) straight to Emissive.  The shading check alone let a stale asset with an extra
        # Power node between (a 2027-01-01 16:40 uncommitted experiment left pow(colour, 2.2))
        # pass as up-to-date, so require the Multiply node itself as the Emissive input.
        return (shading == unreal.MaterialShadingModel.MSM_UNLIT and emissive is not None
                and emissive.get_class().get_name() == "MaterialExpressionMultiply")
    return shading != unreal.MaterialShadingModel.MSM_UNLIT and base is not None


def make_ground_material(plan):
    """Official UMaterial graph, copied from the proven old M_Moxiang_Ground recipe.

    Only the UV source changes: the LXJ-466 terrain glTF has zero UV0, so uv is derived from the
    absolute world position on this identity-transform mesh:
        uv = (WorldPosition.xy) * (1/51200, -1/51200)
    (UE terrain positions are (clientX, -clientZ, height) cm).  Everything else (256 cell grid,
    8x8 atlas, direction 0/90/180/270, per-cell derivative smoothing, macro fade, VCH shade
    texture) follows build_moxiang_map.make_client_ground_material.
    """
    paths = plan["materials"]["ground_textures"]
    textures = {}
    for key in GROUND_TEXTURE_KEYS:
        texture = unreal.load_asset(paths[key])
        if texture is None or not isinstance(texture, unreal.Texture2D):
            raise RuntimeError("ground texture asset missing: %s" % paths[key])
        textures[key] = texture
    material = unreal.EditorAssetLibrary.load_asset(MASTER_GROUND) if asset_exists(
        MASTER_GROUND) else None
    expected_paths = {normalize_object_path(paths[key]) for key in GROUND_TEXTURE_KEYS}
    want_unlit = bool(plan.get("ground", {}).get("unlit"))
    if material is not None:
        used = material_texture_references(material)
        if used == expected_paths and ground_shading_ok(material, want_unlit):
            return 0
        log("  FIX_GROUND_MATERIAL used=%s" % sorted(str(item) for item in used))
        if not unreal.EditorAssetLibrary.delete_asset(MASTER_GROUND):
            raise RuntimeError("delete_asset failed for %s" % MASTER_GROUND)
    name = MASTER_GROUND.rsplit("/", 1)[-1]
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    material = tools.create_asset(name, MATERIAL_ROOT, unreal.Material,
                                  unreal.MaterialFactoryNew())
    if material is None:
        raise RuntimeError("create_asset failed for %s" % name)
    library = unreal.MaterialEditingLibrary

    def node(cls, x, y):
        return _node(library, material, cls, x, y)

    def link(source, output, target, pin, label):
        result = library.connect_material_expressions(source, output, target, pin)
        if not result:
            raise RuntimeError("ground material link failed: %s (%s -> %s.%s)"
                               % (label, output, target.get_class().get_name(), pin))
        return result

    def number(value, x, y):
        item = node(unreal.MaterialExpressionConstant, x, y)
        item.set_editor_property("r", float(value))
        return item

    def combine(cls, a, b, x, y, label):
        result = node(cls, x, y)
        link(a, "", result, "A", label + "_a")
        link(b, "", result, "B", label + "_b")
        return result

    def dot2(source, values, x, y, label):
        const = node(unreal.MaterialExpressionConstant2Vector, x, y)
        const.set_editor_property("r", float(values[0]))
        const.set_editor_property("g", float(values[1]))
        product = node(unreal.MaterialExpressionDotProduct, x + 150, y)
        link(source, "", product, "A", label + "_a")
        link(const, "", product, "B", label + "_b")
        return product

    def byte_channel(sample, channel_name, x, y, label):
        scaled = node(unreal.MaterialExpressionMultiply, x, y)
        link(sample, channel_name, scaled, "A", label + "_scaled")
        link(number(255.0, x - 150, y - 90), "", scaled, "B", label + "_255")
        rounded = node(unreal.MaterialExpressionAdd, x + 150, y)
        link(scaled, "", rounded, "A", label + "_round_a")
        link(number(0.5, x, y - 170), "", rounded, "B", label + "_round_b")
        floored = node(unreal.MaterialExpressionFloor, x + 290, y)
        link(rounded, "", floored, "", label + "_floor")
        return floored

    cell_count = float(plan["ground"]["cell_width"])
    atlas_columns = float(plan["ground"]["atlas"]["columns"])
    eight = number(atlas_columns, -1980, -430)

    world = node(unreal.MaterialExpressionWorldPosition, -2900, 40)
    uv_scale = node(unreal.MaterialExpressionConstant2Vector, -2900, 160)
    uv_scale.set_editor_property("r", 1.0 / plan["ground"]["extent"])
    uv_scale.set_editor_property("g", -1.0 / plan["ground"]["extent"])
    uv = node(unreal.MaterialExpressionMultiply, -2700, 80)
    link(world, "XY", uv, "A", "uv_world_xy")
    link(uv_scale, "", uv, "B", "uv_scale")

    index_sample = node(unreal.MaterialExpressionTextureSample, -2300, -300)
    index_sample.set_editor_property("texture", textures["index"])
    link(uv, "", index_sample, "UVs", "index_uv")
    slot = byte_channel(index_sample, "R", -2080, -340, "slot")
    direction = byte_channel(index_sample, "G", -2080, -160, "dir")

    uv_cells = combine(unreal.MaterialExpressionMultiply, uv,
                       number(cell_count, -2300, 140), -2130, 140, "cell")
    cell_frac = node(unreal.MaterialExpressionFrac, -1970, 140)
    link(uv_cells, "", cell_frac, "", "cell_frac")
    cell_u = dot2(cell_frac, (1.0, 0.0), -1800, 60, "cell_u")
    cell_v = dot2(cell_frac, (0.0, 1.0), -1800, 200, "cell_v")

    swap = combine(unreal.MaterialExpressionFmod, direction, number(2.0, -1800, 320),
                   -1640, 300, "swap")
    swapped_u = node(unreal.MaterialExpressionLinearInterpolate, -1470, 60)
    link(cell_u, "", swapped_u, "A", "swap_u_a")
    link(cell_v, "", swapped_u, "B", "swap_u_b")
    link(swap, "", swapped_u, "Alpha", "swap_u_alpha")
    swapped_v = node(unreal.MaterialExpressionLinearInterpolate, -1470, 200)
    link(cell_v, "", swapped_v, "A", "swap_v_a")
    link(cell_u, "", swapped_v, "B", "swap_v_b")
    link(swap, "", swapped_v, "Alpha", "swap_v_alpha")

    half_dir = combine(unreal.MaterialExpressionMultiply, direction,
                       number(0.5, -1800, 440), -1640, 420, "half_dir")
    flip_u = node(unreal.MaterialExpressionFloor, -1470, 420)
    link(half_dir, "", flip_u, "", "flip_u")
    flip_product = combine(unreal.MaterialExpressionMultiply, swap, flip_u,
                           -1800, 520, "flip_product")
    flip_twice = combine(unreal.MaterialExpressionMultiply, flip_product,
                         number(2.0, -1800, 600), -1640, 560, "flip_product2")
    flip_sum = combine(unreal.MaterialExpressionAdd, swap, flip_u,
                       -1640, 520, "flip_sum")
    flip_v = combine(unreal.MaterialExpressionSubtract, flip_sum, flip_twice,
                     -1470, 520, "flip_v")

    one_minus_u = combine(unreal.MaterialExpressionSubtract, number(1.0, -1470, -120),
                          swapped_u, -1310, 60, "one_minus_u")
    final_u = node(unreal.MaterialExpressionLinearInterpolate, -1150, 60)
    link(swapped_u, "", final_u, "A", "flip_u_a")
    link(one_minus_u, "", final_u, "B", "flip_u_b")
    link(flip_u, "", final_u, "Alpha", "flip_u_alpha")

    one_minus_v = combine(unreal.MaterialExpressionSubtract, number(1.0, -1470, 300),
                          swapped_v, -1310, 240, "one_minus_v")
    final_v = node(unreal.MaterialExpressionLinearInterpolate, -1150, 240)
    link(swapped_v, "", final_v, "A", "flip_v_a")
    link(one_minus_v, "", final_v, "B", "flip_v_b")
    link(flip_v, "", final_v, "Alpha", "flip_v_alpha")

    cell_uv = node(unreal.MaterialExpressionAppendVector, -960, 160)
    link(final_u, "", cell_uv, "A", "cell_uv_a")
    link(final_v, "", cell_uv, "B", "cell_uv_b")

    inset_scaled = combine(unreal.MaterialExpressionMultiply, cell_uv,
                           number(0.9765625, -260, 380), -100, 340, "inset")
    inset = combine(unreal.MaterialExpressionAdd, inset_scaled,
                    number(0.0078125, -260, 460), 60, 380, "inset_add")

    column = combine(unreal.MaterialExpressionFmod, slot, eight, -1650, -880, "col")
    row_div = node(unreal.MaterialExpressionDivide, -1650, -760)
    link(slot, "", row_div, "A", "row_a")
    link(eight, "", row_div, "B", "row_b")
    row = node(unreal.MaterialExpressionFloor, -1490, -760)
    link(row_div, "", row, "", "row_floor")
    colrow = node(unreal.MaterialExpressionAppendVector, -1490, -880)
    link(column, "", colrow, "A", "colrow_a")
    link(row, "", colrow, "B", "colrow_b")
    shifted = node(unreal.MaterialExpressionAdd, -740, -740)
    link(inset, "", shifted, "A", "shift_cell")
    link(colrow, "", shifted, "B", "shift_colrow")
    atlas_uv = node(unreal.MaterialExpressionDivide, -580, -740)
    link(shifted, "", atlas_uv, "A", "atlas_a")
    link(eight, "", atlas_uv, "B", "atlas_b")

    smooth = combine(unreal.MaterialExpressionMultiply, uv,
                     number(cell_count / atlas_columns, -2300, 420), -2130, 420, "smooth")
    ddx = node(unreal.MaterialExpressionDDX, -1960, 380)
    link(smooth, "", ddx, "Value", "ddx_in")
    ddy = node(unreal.MaterialExpressionDDY, -1960, 520)
    link(smooth, "", ddy, "Value", "ddy_in")

    detail = node(unreal.MaterialExpressionTextureSample, -380, -520)
    detail.set_editor_property("texture", textures["atlas"])
    detail.set_editor_property("mip_value_mode",
                               unreal.TextureMipValueMode.TMVM_DERIVATIVE)
    link(atlas_uv, "", detail, "UVs", "atlas_uv")
    link(ddx, "", detail, "DDX(UVs)", "ddx")
    link(ddy, "", detail, "DDY(UVs)", "ddy")

    macro = node(unreal.MaterialExpressionTextureSample, -380, -820)
    macro.set_editor_property("texture", textures["macro"])
    link(uv, "", macro, "UVs", "macro_uv")

    depth = node(unreal.MaterialExpressionPixelDepth, -1960, 700)
    near = combine(unreal.MaterialExpressionSubtract, depth,
                   number(6000.0, -1960, 820), -1780, 760, "fade_near")
    span = combine(unreal.MaterialExpressionMultiply, near,
                   number(0.0000714, -1960, 900), -1600, 800, "fade_span")
    positive = combine(unreal.MaterialExpressionMax, span,
                       number(0.0, -1600, 940), -1430, 820, "fade_positive")
    fade = combine(unreal.MaterialExpressionMin, positive,
                   number(1.0, -1430, 960), -1260, 860, "fade")

    blended = node(unreal.MaterialExpressionLinearInterpolate, -60, -700)
    link(detail, "RGB", blended, "A", "near_rgb")
    link(macro, "RGB", blended, "B", "far_rgb")
    link(fade, "", blended, "Alpha", "fade_alpha")

    shade = node(unreal.MaterialExpressionTextureSample, -380, 300)
    shade.set_editor_property("texture", textures["shade"])
    link(uv, "", shade, "UVs", "shade_uv")
    colour = node(unreal.MaterialExpressionMultiply, 200, 100)
    link(blended, "", colour, "A", "detail_rgb")
    link(shade, "RGB", colour, "B", "shade_rgb")
    if want_unlit:
        # The tile/macro/shade textures already contain the baked client lighting, so feed
        # the colour straight to Emissive and make the material UNLIT (the baked arch
        # master uses the same convention).  Applies to the map-local /Game/Moxiang
        # material only; map 17's /Game/Replica master stays DefaultLit.
        material.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
        if not library.connect_material_property(
                colour, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
            raise RuntimeError("connect ground emissive failed")
    else:
        if not library.connect_material_property(
                colour, "", unreal.MaterialProperty.MP_BASE_COLOR):
            raise RuntimeError("connect ground base color failed")
        roughness = node(unreal.MaterialExpressionConstant, 200, 320)
        roughness.set_editor_property("r", 0.9)
        if not library.connect_material_property(
                roughness, "", unreal.MaterialProperty.MP_ROUGHNESS):
            raise RuntimeError("connect ground roughness failed")
    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    used = material_texture_references(material)
    if used != expected_paths:
        raise RuntimeError("ground material used textures %s != expected %s"
                           % (sorted(str(item) for item in used),
                              sorted(str(item) for item in expected_paths)))
    log("  CREATED_GROUND_MATERIAL %s" % name)
    return 1


def mic_ok(mic, master_path, texture_asset):
    if mic is None:
        return False, "load"
    if not isinstance(mic, unreal.MaterialInstanceConstant):
        return False, "class:%s" % mic.get_class().get_name()
    parent = mic.get_editor_property("parent")
    if parent is None:
        return False, "no_parent"
    if path_of(parent) != normalize_object_path(master_path):
        return False, "parent"
    if texture_asset:
        texture = unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(
            mic, BASE_TEX_PARAM)
        if texture is None:
            return False, "no_base_tex"
        if path_of(texture) != normalize_object_path(texture_asset):
            return False, "base_tex"
    return True, None


def ensure_mic(asset_path, master_path, texture_asset):
    name = asset_path.rsplit("/", 1)[-1]
    master = unreal.load_asset(master_path)
    if master is None:
        raise RuntimeError("master material missing: %s" % master_path)
    texture = None
    if texture_asset:
        texture = unreal.load_asset(texture_asset)
        if texture is None:
            raise RuntimeError("texture asset missing: %s" % texture_asset)
    library = unreal.MaterialEditingLibrary
    if asset_exists(asset_path):
        mic = unreal.load_asset(asset_path)
        ok, why = mic_ok(mic, master_path, texture_asset)
        if ok:
            return 0
        log("  FIX_MIC %s (%s)" % (name, why))
        library.set_material_instance_parent(mic, master)
        if texture is not None:
            library.set_material_instance_texture_parameter_value(
                mic, BASE_TEX_PARAM, texture)
        unreal.EditorAssetLibrary.save_loaded_asset(mic)
        ok, why = mic_ok(unreal.load_asset(asset_path), master_path, texture_asset)
        if not ok:
            raise RuntimeError("MIC still wrong after fix: %s (%s)" % (asset_path, why))
        return 0
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mic = tools.create_asset(name, MIC_DIR, unreal.MaterialInstanceConstant,
                             unreal.MaterialInstanceConstantFactoryNew())
    if mic is None:
        raise RuntimeError("create_asset failed for %s" % name)
    library.set_material_instance_parent(mic, master)
    if texture is not None:
        library.set_material_instance_texture_parameter_value(mic, BASE_TEX_PARAM, texture)
    unreal.EditorAssetLibrary.save_loaded_asset(mic)
    ok, why = mic_ok(unreal.load_asset(asset_path), master_path, texture_asset)
    if not ok:
        raise RuntimeError("MIC wrong after create: %s (%s)" % (asset_path, why))
    log("  CREATED_MIC %s" % name)
    return 1


def mesh_slot_materials(mesh):
    slots = mesh.get_editor_property("static_materials")
    names = []
    materials = []
    for slot in slots:
        names.append(str(slot.get_editor_property("material_slot_name")))
        material = slot.get_editor_property("material_interface")
        materials.append(path_of(material) if material is not None else None)
    return names, materials


def assign_slot(mesh_asset, material_asset):
    """Set the single material slot with UStaticMesh::SetMaterial (returns changed 0/1)."""
    mesh = unreal.load_asset(mesh_asset)
    if mesh is None or not isinstance(mesh, unreal.StaticMesh):
        raise RuntimeError("mesh asset missing: %s" % mesh_asset)
    material = unreal.load_asset(material_asset)
    if material is None:
        raise RuntimeError("material asset missing: %s" % material_asset)
    _names, materials = mesh_slot_materials(mesh)
    if len(materials) != 1:
        raise RuntimeError("%s has %d material slots (expected 1)"
                           % (mesh_asset, len(materials)))
    if materials[0] == normalize_object_path(material_asset):
        return 0
    mesh.set_material(0, material)
    unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    _names, after = mesh_slot_materials(mesh)
    if len(after) != 1 or after[0] != normalize_object_path(material_asset):
        raise RuntimeError("SetMaterial did not stick on %s (got %r)"
                           % (mesh_asset, after))
    return 1


def verify_mesh_slot(mesh_asset, material_asset):
    mesh = unreal.load_asset(mesh_asset)
    if mesh is None or not isinstance(mesh, unreal.StaticMesh):
        return False, "mesh_missing"
    _names, materials = mesh_slot_materials(mesh)
    if len(materials) != 1:
        return False, "slot_count"
    actual = materials[0]
    if actual is None:
        return False, "slot_empty"
    if actual == normalize_object_path(material_asset):
        return True, actual
    if "WorldGridMaterial" in actual:
        return False, "worldgrid"
    return False, "other_material:%s" % actual


def expected_material_assets(plan):
    assets = {
        plan["materials"]["masters"]["base"], plan["materials"]["masters"]["masked"],
        plan["materials"]["masters"]["flat"], plan["materials"]["masters"]["ground"],
    }
    assets.update(plan["materials"]["ground_textures"].values())
    assets.add(plan["materials"]["unresolved"]["asset"])
    for instance in plan["materials"]["instances"]:
        assets.add(instance["asset"])
    return assets


def mode_pilot():
    if unreal is None:
        log("PILOT: FAIL (needs the editor)")
        return 1
    if not os.path.exists(PLAN) or not os.path.exists(GROUND_PLAN):
        log("PILOT: FAIL (run --verify-inputs and --bake first)")
        return 1
    plan = read_json(PLAN)
    rows_by_slot = {row["slot"]: row for row in plan["stm"]["rows"]}
    masters = plan["materials"]["masters"]
    created = 0
    created += ensure_master(MASTER_BASE, False)
    created += ensure_master(MASTER_MASKED, True)
    for key in GROUND_TEXTURE_KEYS:
        created += ensure_ground_texture(plan, key)
    created += make_ground_material(plan)
    for slot in PILOT_STM_SLOTS:
        row = rows_by_slot[slot]
        created += ensure_mic(row["material_asset"], masters[row["master"]],
                              row["texture_asset"])
    changed = 0
    for slot in PILOT_STM_SLOTS:
        row = rows_by_slot[slot]
        changed += assign_slot(row["mesh_asset"], row["material_asset"])
    changed += assign_slot(plan["materials"]["terrain_mesh"], masters["ground"])

    failures = []
    passed = 0
    for slot in PILOT_STM_SLOTS:
        row = rows_by_slot[slot]
        ok, detail = verify_mesh_slot(row["mesh_asset"], row["material_asset"])
        ok2, why2 = mic_ok(unreal.load_asset(row["material_asset"]),
                           masters[row["master"]], row["texture_asset"])
        if ok and ok2:
            passed += 1
        else:
            failures.append("slot %d: mesh=%s mic=%s" % (slot, detail, why2))
    ok, detail = verify_mesh_slot(plan["materials"]["terrain_mesh"], masters["ground"])
    ground_ok = True
    if ok:
        material = unreal.load_asset(MASTER_GROUND)
        expected = {normalize_object_path(path)
                    for path in plan["materials"]["ground_textures"].values()}
        used = material_texture_references(material)
        ground_ok = used == expected
        if not ground_ok:
            failures.append("terrain material textures mismatch")
    else:
        failures.append("terrain slot: %s" % detail)
    if ground_ok:
        passed += 1
    master_checks = 0
    # 12 targets: 2 masters + 4 ground textures + 1 ground material + 2 MICs + 2 STM slots + terrain
    targets = 12
    for path, masked in ((MASTER_BASE, False), (MASTER_MASKED, True)):
        ok, why = master_ok(unreal.load_asset(path), masked) if asset_exists(path) else (
            False, "missing")
        if ok:
            master_checks += 1
        else:
            failures.append("%s: %s" % (path, why))
    for key in GROUND_TEXTURE_KEYS:
        path = plan["ground"]["textures"][key]
        tex = unreal.load_asset(path) if asset_exists(path) else None
        ok, why = texture_ok(tex, plan["ground"]["options"][key])
        if ok:
            master_checks += 1
        else:
            failures.append("%s: %s" % (path, why))
    if asset_exists(MASTER_GROUND):
        material = unreal.load_asset(MASTER_GROUND)
        expected = {normalize_object_path(path)
                    for path in plan["materials"]["ground_textures"].values()}
        used = material_texture_references(material)
        if used == expected:
            master_checks += 1
        else:
            failures.append("ground material used textures mismatch")
    else:
        failures.append("ground material missing")
    for slot in PILOT_STM_SLOTS:
        row = rows_by_slot[slot]
        ok, why = mic_ok(unreal.load_asset(row["material_asset"]),
                         masters[row["master"]], row["texture_asset"]) \
            if asset_exists(row["material_asset"]) else (False, "missing")
        if ok:
            master_checks += 1
        else:
            failures.append("%s: %s" % (row["material_asset"], why))
    # mesh slot checks were counted in `passed`; add them to the 12-target count
    total_passed = master_checks + passed
    for failure in failures:
        log("PILOT_FAIL: %s" % failure)
    write_json(PILOT_LEDGER, {
        "slots": list(PILOT_STM_SLOTS), "created": created, "slot_changed": changed,
        "targets": targets, "passed": total_passed, "failures": failures,
    })
    log("PILOT_CREATED: %d" % created)
    log("PILOT_SLOT_CHANGED: %d" % changed)
    log("PILOT: %d/%d saved, %d failed" % (total_passed, targets, len(failures)))
    log("PILOT: %s" % ("PASS" if total_passed == targets and not failures else "FAIL"))
    return 0 if total_passed == targets and not failures else 1


def mode_build():
    if unreal is None:
        log("BUILD: FAIL (needs the editor/commandlet)")
        return 1
    if not os.path.exists(PLAN) or not os.path.exists(GROUND_PLAN):
        log("BUILD: FAIL (run --verify-inputs and --bake first)")
        return 1
    plan = read_json(PLAN)
    masters = plan["materials"]["masters"]
    rows = plan["stm"]["rows"]
    created = 0
    created += ensure_flat_master(MASTER_FLAT)
    for key in GROUND_TEXTURE_KEYS:
        created += ensure_ground_texture(plan, key)
    created += make_ground_material(plan)
    created += ensure_master(MASTER_BASE, False)
    created += ensure_master(MASTER_MASKED, True)
    for instance in plan["materials"]["instances"]:
        created += ensure_mic(instance["asset"], masters[instance["master"]],
                              instance["texture_asset"])
    unresolved = plan["materials"]["unresolved"]
    created += ensure_mic(unresolved["asset"], masters["flat"], None)
    changed = 0
    failures = []
    ok_meshes = 0
    for row in rows:
        try:
            changed += assign_slot(row["mesh_asset"], row["material_asset"])
            ok, detail = verify_mesh_slot(row["mesh_asset"], row["material_asset"])
            if ok:
                ok_meshes += 1
            else:
                failures.append("%s: %s" % (row["mesh_asset"], detail))
        except Exception as error:  # noqa: BLE001 - collect every asset failure
            failures.append("%s: %s: %s" % (row["mesh_asset"], type(error).__name__, error))
    terrain_ok = 0
    try:
        changed += assign_slot(plan["materials"]["terrain_mesh"], masters["ground"])
        ok, detail = verify_mesh_slot(plan["materials"]["terrain_mesh"], masters["ground"])
        if ok:
            terrain_ok = 1
        else:
            failures.append("terrain: %s" % detail)
    except Exception as error:  # noqa: BLE001
        failures.append("terrain: %s: %s" % (type(error).__name__, error))
    expected = expected_material_assets(plan)
    registry = asset_registry_under(MATERIAL_ROOT)
    missing = sorted(expected - set(registry))
    extra = sorted(set(registry) - expected)
    for item in missing[:10]:
        failures.append("missing asset: %s" % item)
    for item in extra[:10]:
        failures.append("extra asset: %s" % item)
    write_json(BUILD_LEDGER, {
        "created": created, "slot_changed": changed, "meshes_ok": ok_meshes,
        "terrain_ok": terrain_ok, "expected_assets": len(expected),
        "registry_assets": len(registry), "missing": missing, "extra": extra,
        "failures": failures,
    })
    for failure in failures[:20]:
        log("BUILD_FAIL: %s" % failure)
    log("MATERIALS_CREATED: %d" % created)
    log("MATERIALS_EXPECTED: %d" % len(expected))
    log("MATERIALS_REGISTRY: %d" % len(registry))
    log("MESHES_SLOT_SET: %d" % changed)
    log("MESHES_OK: %d/%d" % (ok_meshes, len(rows)))
    log("TERRAIN_OK: %d" % terrain_ok)
    log("BUILD_FAILURES: %d" % len(failures))
    log("MATERIAL_BIND_BUILD: %s"
        % ("PASS" if not failures and ok_meshes == len(rows) and terrain_ok == 1 else "FAIL"))
    return 0 if not failures and ok_meshes == len(rows) and terrain_ok == 1 else 1


def mode_verify_ue():
    if unreal is None:
        log("MATERIAL_BIND: FAIL (needs the editor)")
        return 1
    if not os.path.exists(PLAN):
        log("MATERIAL_BIND: FAIL (no plan; run --verify-inputs first)")
        return 1
    plan = read_json(PLAN)
    masters = plan["materials"]["masters"]
    library = unreal.MaterialEditingLibrary
    problems = []

    # masters + textures
    master_problems = 0
    for path, masked in ((MASTER_BASE, False), (MASTER_MASKED, True)):
        material = unreal.load_asset(path) if asset_exists(path) else None
        ok, why = master_ok(material, masked)
        if not ok:
            master_problems += 1
            problems.append("master %s: %s" % (path, why))
    flat = unreal.load_asset(MASTER_FLAT) if asset_exists(MASTER_FLAT) else None
    ok, why = flat_ok(flat)
    if not ok:
        master_problems += 1
        problems.append("flat master %s: %s" % (MASTER_FLAT, why))
    ground_problems = 0
    for key in GROUND_TEXTURE_KEYS:
        path = plan["ground"]["textures"][key]
        texture = unreal.load_asset(path) if asset_exists(path) else None
        ok, why = texture_ok(texture, plan["ground"]["options"][key])
        if not ok:
            ground_problems += 1
            problems.append("ground texture %s: %s" % (path, why))
    ground_material = unreal.load_asset(MASTER_GROUND) if asset_exists(MASTER_GROUND) else None
    ground_material_ok = False
    if ground_material is None:
        ground_problems += 1
        problems.append("ground material missing")
    else:
        expected = {normalize_object_path(path)
                    for path in plan["materials"]["ground_textures"].values()}
        used = material_texture_references(ground_material)
        ground_material_ok = used == expected
        if not ground_material_ok:
            ground_problems += 1
            problems.append("ground material used textures mismatch: %s"
                            % sorted(str(item) for item in used))

    # material instances
    parent_mismatch = 0
    texture_mismatch = 0
    mic_missing = 0
    for instance in plan["materials"]["instances"]:
        mic = unreal.load_asset(instance["asset"]) if asset_exists(instance["asset"]) else None
        if mic is None:
            mic_missing += 1
            problems.append("MIC missing: %s" % instance["asset"])
            continue
        ok, why = mic_ok(mic, masters[instance["master"]], instance["texture_asset"])
        if not ok:
            if why in ("parent", "no_parent"):
                parent_mismatch += 1
            else:
                texture_mismatch += 1
            problems.append("MIC %s: %s" % (instance["asset"], why))
    unresolved = plan["materials"]["unresolved"]
    mic = unreal.load_asset(unresolved["asset"]) if asset_exists(unresolved["asset"]) else None
    if mic is None:
        mic_missing += 1
        problems.append("unresolved MIC missing: %s" % unresolved["asset"])
    else:
        ok, why = mic_ok(mic, masters["flat"], None)
        if not ok:
            parent_mismatch += 1
            problems.append("unresolved MIC %s: %s" % (unresolved["asset"], why))

    # mesh slots
    rows = plan["stm"]["rows"]
    slots_ok = 0
    worldgrid = 0
    wrong_material = []
    for row in rows:
        ok, detail = verify_mesh_slot(row["mesh_asset"], row["material_asset"])
        if ok:
            slots_ok += 1
        else:
            if detail == "worldgrid":
                worldgrid += 1
            wrong_material.append("%s: %s" % (row["mesh_asset"], detail))
            problems.append("mesh %s: %s" % (row["mesh_asset"], detail))
    terrain_ok, terrain_detail = verify_mesh_slot(plan["materials"]["terrain_mesh"],
                                                  masters["ground"])
    if not terrain_ok:
        problems.append("terrain slot: %s" % terrain_detail)

    # asset registry accounting
    expected_assets = expected_material_assets(plan)
    registry = asset_registry_under(MATERIAL_ROOT)
    missing_assets = sorted(expected_assets - set(registry))
    extra_assets = sorted(set(registry) - expected_assets)
    for item in missing_assets:
        problems.append("missing asset: %s" % item)
    for item in extra_assets:
        problems.append("extra asset: %s" % item)
    # LXJ-466 gate: nothing from this card may live under the mesh asset root
    mesh_root_registry = asset_registry_under(ASSET_ROOT)
    material_under_mesh_root = sorted(
        "%s [%s]" % (path, klass) for path, klass in mesh_root_registry.items()
        if klass in ("Material", "MaterialInstanceConstant", "MaterialInstanceDynamic",
                     "Texture2D"))
    for item in material_under_mesh_root:
        problems.append("unexpected asset under %s: %s" % (ASSET_ROOT, item))

    ledger_rows = []
    for row in rows:
        mesh = unreal.load_asset(row["mesh_asset"])
        materials = mesh_slot_materials(mesh)[1] if mesh is not None else []
        ledger_rows.append({"mesh": row["mesh_asset"], "slot": row["slot"],
                            "material": row["material_asset"],
                            "actual": materials[0] if materials else None})
    terrain_mesh = unreal.load_asset(plan["materials"]["terrain_mesh"])
    terrain_materials = mesh_slot_materials(terrain_mesh)[1] if terrain_mesh is not None else []
    ledger_rows.append({"mesh": plan["materials"]["terrain_mesh"], "slot": None,
                        "material": masters["ground"],
                        "actual": terrain_materials[0] if terrain_materials else None})
    ledger_sha = sha256_bytes(json.dumps(
        ledger_rows, ensure_ascii=False, sort_keys=True).encode("utf-8"))
    previous_sha = None
    if os.path.exists(VERIFY_LEDGER):
        try:
            previous_sha = read_json(VERIFY_LEDGER).get("ledger_sha256")
        except ValueError:
            previous_sha = None
    rerun_changed = "N/A (first verify)" if previous_sha is None else (
        0 if previous_sha == ledger_sha else 1)
    write_json(VERIFY_LEDGER, {
        "ledger_sha256": ledger_sha, "rows": ledger_rows,
        "masters_ok": master_problems == 0, "ground_problems": ground_problems,
        "parent_mismatch": parent_mismatch, "texture_mismatch": texture_mismatch,
        "mic_missing": mic_missing, "slots_ok": slots_ok, "worldgrid": worldgrid,
        "wrong_material": wrong_material, "terrain_ok": terrain_ok,
        "missing_assets": missing_assets, "extra_assets": extra_assets,
        "material_under_mesh_root": material_under_mesh_root,
        "problems": problems,
    })
    for problem in problems[:20]:
        log("VERIFY_PROBLEM: %s" % problem)
    log("MESHES: %d" % len(rows))
    log("SLOTS_OK: %d/%d" % (slots_ok, len(rows)))
    log("WORLDGRID: %d" % worldgrid)
    log("MIC_PARENT_MISMATCH: %d" % parent_mismatch)
    log("MIC_TEX_MISMATCH: %d" % (texture_mismatch + mic_missing))
    log("MASTER_PROBLEMS: %d" % master_problems)
    log("GROUND_PROBLEMS: %d" % ground_problems)
    log("TERRAIN_MATERIAL: %s" % ("PASS" if terrain_ok and ground_material_ok else "FAIL"))
    log("ASSETS: expected=%d registry=%d missing=%d extra=%d"
        % (len(expected_assets), len(registry), len(missing_assets), len(extra_assets)))
    log("RERUN_CHANGED: %s   LEDGER_SHA256: %s" % (rerun_changed, ledger_sha))
    ok = (not problems and slots_ok == len(rows) and worldgrid == 0
          and parent_mismatch == 0 and texture_mismatch == 0 and mic_missing == 0
          and master_problems == 0 and ground_problems == 0 and terrain_ok
          and ground_material_ok and not missing_assets and not extra_assets
          and not material_under_mesh_root
          and rerun_changed in (0, "N/A (first verify)"))
    log("MATERIAL_BIND: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_rollback(yes):
    if not yes:
        log("ROLLBACK: refused (set yes=true in command.json or pass --yes)")
        return 1
    if unreal is None:
        log("ROLLBACK: FAIL (needs the editor/commandlet)")
        return 1
    deleted = False
    if unreal.EditorAssetLibrary.does_directory_exist(MATERIAL_ROOT):
        deleted = bool(unreal.EditorAssetLibrary.delete_directory(MATERIAL_ROOT))
    world_grid = unreal.load_asset("/Engine/EngineMaterials/WorldGridMaterial")
    reset = 0
    if world_grid is not None and os.path.exists(PLAN):
        plan = read_json(PLAN)
        targets = [row["mesh_asset"] for row in plan["stm"]["rows"]]
        targets.append(plan["materials"]["terrain_mesh"])
        for mesh_asset in targets:
            mesh = unreal.load_asset(mesh_asset)
            if mesh is None:
                continue
            _names, materials = mesh_slot_materials(mesh)
            if (len(materials) == 1 and materials[0] is not None
                    and materials[0].startswith(MATERIAL_ROOT)):
                mesh.set_material(0, world_grid)
                unreal.EditorAssetLibrary.save_loaded_asset(mesh)
                reset += 1
    removed = 0
    for name in ("pilot.json", "build.json", "verify.json", "ground_plan.json"):
        path = os.path.join(LOCAL_ROOT, name)
        if os.path.exists(path):
            os.remove(path)
            removed += 1
    log("ROLLBACK: root_deleted=%s meshes_reset=%d local_files_removed=%d"
        % (deleted, reset, removed))
    return 0


def mode_status():
    log("STATUS: plan=%s ground=%s pilot=%s build=%s verify=%s" % (
        os.path.exists(PLAN), os.path.exists(GROUND_PLAN), os.path.exists(PILOT_LEDGER),
        os.path.exists(BUILD_LEDGER), os.path.exists(VERIFY_LEDGER)))
    if unreal is not None:
        registry = asset_registry_under(MATERIAL_ROOT)
        log("STATUS: assets_under_material_root=%d" % len(registry))
    return 0


def main():
    try:
        try:
            select_map(requested_map())
        except ValueError as error:
            log("MAP: %s" % error)
            return 1
        mode, yes = cli()
        if mode == "verify-inputs":
            return mode_verify_inputs()
        if mode == "plan":
            return mode_plan()
        if mode == "bake":
            return mode_bake()
        if mode == "verify":
            if unreal is None:
                return mode_verify_data()
            return mode_verify_ue()
        if mode == "pilot":
            return mode_pilot()
        if mode == "build":
            return mode_build()
        if mode == "rollback":
            return mode_rollback(yes)
        if mode == "status":
            return mode_status()
        log("UNKNOWN MODE: %r (see the module docstring)" % mode)
        return 1
    except Exception as error:  # noqa: BLE001 - always print the real failure
        import traceback
        traceback.print_exc()
        log("ERROR: %s: %s" % (type(error).__name__, error))
        return 1


if __name__ in ("__main__", "__mcp__"):
    _exit_code = main()
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
