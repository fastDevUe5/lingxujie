"""LXJ-464 MOD -> glTF conversion and conversion-gate helpers (pure standard library).

The MOD container and mesh semantics are the ones verified by the research package block 4AD and
the existing Tools/export_mod_anim_gltf.py.  This module adds the things LXJ-464 needs that the
character exporter does not do:

  * every F4 mesh block of one MOD is exported (the character exporter used the first block only);
  * the mesh-object child index list is skipped before the mesh header (research layout:
    base object + 4*childCount); the old character exporter used a fixed 324 offset and mis-reads
    files whose mesh has children (measured on Character.pak#1021 ef_kwongold_r.mod);
  * material records are read and face groups are mapped by the material record's own `index`
    field (e.g. Character.pak#1245 250_2 stores indices {2,1}); glTF materials are kept in file
    order with names <Name>_mat<file index>, and the source index/name mapping goes into the ledger;
  * a vertex with more than four influences is narrowed to its four largest weights and
    renormalised, because the UE 5.8 glTF reader supports only JOINTS_0/WEIGHTS_0
    (GLTFMesh.cpp:437-450, GLTFAccessor.h:128-149).  Counts are reported, never hidden;
  * vertices without a physique entry stay 0/0,0,0,0,0 (no invented bone);
  * no character-only mirror / U-island flip / --rig / --bones / --single-bone / --centre option;
  * no material or texture binding; glTF PBR values are placeholders only.

Frozen inputs are the six files named in Docs/tasks/LXJ-464-character-model-import.md.  The
ledger rows under Saved/ReplicaModels are local, resumable state; no unreal import is here.

Run directly (pure Python) for inputs/names/convert, or inside the editor through
Tools/uepy.sh Tools/replica_model_import.py for the same modes.
"""

import hashlib
import json
import math
import os
import re
import struct
import sys
from array import array

try:
    import unreal as _unreal
except ImportError:
    _unreal = None

if _unreal is not None:
    _TOOLS_DIR = os.path.join(_unreal.Paths.project_dir(), "Tools")
else:
    _TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if _TOOLS_DIR not in sys.path:
    sys.path.insert(0, _TOOLS_DIR)
import export_mod_anim_gltf as _verified  # noqa: E402 - verified MOD/normal helpers

PROJECT_ROOT = os.path.dirname(_TOOLS_DIR)
RESEARCH_ROOT = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")
LEDGER = os.path.join(RESEARCH_ROOT, "Reports", "model-semantics-records.jsonl")

SOURCES = ("Character.pak", "monster.pak", "NPC.pak", "Pet.pak", "Titan.pak")
PAK_STEMS = {"Character.pak": "Character", "monster.pak": "monster", "NPC.pak": "NPC",
             "Pet.pak": "Pet", "Titan.pak": "Titan"}
EXPECTED_SOURCE_COUNTS = {"Character.pak": 3632, "monster.pak": 446, "NPC.pak": 71,
                          "Pet.pak": 61, "Titan.pak": 119}
MODEL_RECORD_COUNT = 4329
SKINNED_RECORD_COUNT = 1938
STATIC_RECORD_COUNT = 2390
EMPTY_RECORD_COUNT = 1

ASSET_ROOT = "/Game/Replica/Characters"
LOCAL_ROOT = os.path.join(PROJECT_ROOT, "Saved", "ReplicaModels")
GLTF_ROOT = os.path.join(LOCAL_ROOT, "gltf")
INPUTS = os.path.join(LOCAL_ROOT, "inputs.json")
CONVERSION = os.path.join(LOCAL_ROOT, "conversion.jsonl")
CONVERSION_FAILURES = os.path.join(LOCAL_ROOT, "conversion_failures.jsonl")
ASSETS = os.path.join(LOCAL_ROOT, "assets.jsonl")
IMPORTS = os.path.join(LOCAL_ROOT, "imports.jsonl")
IMPORT_FAILURES = os.path.join(LOCAL_ROOT, "import_failures.jsonl")
VERIFY = os.path.join(LOCAL_ROOT, "verify.jsonl")
VERIFY_STATE = os.path.join(LOCAL_ROOT, "verify_state.json")
COMMAND = os.path.join(LOCAL_ROOT, "command.json")

EXPECTED_INPUTS = {
    "Docs/source-manifest.json":
        "bb6e30b2427625bd92f82793d1ce77fc64e6c7662b7602583e1eb0a307e26348",
    "Docs/extraction-verification.json":
        "78d68a9fa5d4a5675f86df4c274f4874432fd3bd66846f993b990b0b6dfce406",
    "Reports/model-animation-semantics.json":
        "2b30ea9a3f985135b91cc6185e63650196f90b4ce091936aba8e2fad6ade9a41",
    "Reports/model-semantics-records.jsonl":
        "379729bc14f1702d6b091fae660da639f0a090979734eaef9ff74e518397f36a",
    "Reports/model-animation-semantics-validation.json":
        "a1c2f1fc41d3a3ae89098b2cbc26d957a4f94972490dac85787ffb4ca6f7892a",
    "Docs/replica-manifest.json":
        "96bfea439d824d8282a3c02e31589dc0c439aa708f0b9696b29b5131a39c6a4a",
}

MOD_HEADER = 8
MOD_MATERIAL_MARKER = 0x00F00000
MOD_MATERIAL_SIZE = 1444
MOD_BONE_MARKER = 0xF5000000
MOD_MESH_MARKER = 0xF4000000
MOD_LIGHT_MARKER = 0xF1000000
MOD_CAMERA_MARKER = 0xF2000000
MOD_CAMERA_TARGET_MARKER = 0xF3000000
MOD_OBJECT_MARKERS = {MOD_LIGHT_MARKER, MOD_CAMERA_MARKER, MOD_CAMERA_TARGET_MARKER,
                      MOD_MESH_MARKER, MOD_BONE_MARKER}
MOD_BASE_OBJECT = 324
MOD_MESH_HEADER = 48
MOD_PHYSIQUE_HEADER = 12
MOD_PHYSIQUE_VERTEX = 5
MOD_ROOT_PARENT = 0xFFFFFFFF
MATERIAL_TEXTURE_SLOTS = 10
MATERIAL_NAME_OFFSET = 1308
MATERIAL_INDEX_OFFSET = 1436

_NAME_KEEP = re.compile(r"[A-Za-z0-9_-]")
_INTERCHANGE_INVALID = "\"' ,/.:|&!~\n\r\t@#(){}[]=;^%$`"


class ModelError(Exception):
    pass


# ------------------------------------------------------------------------------------ small helpers

def log(message):
    print(message, flush=True)


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path, chunk_size=1024 * 1024):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def ensure_dirs():
    os.makedirs(LOCAL_ROOT, exist_ok=True)
    os.makedirs(GLTF_ROOT, exist_ok=True)


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, path)


def append_jsonl(path, row):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def canonical_sha(rows):
    lines = [json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows]
    lines.sort()
    return hashlib.sha256(("\n".join(lines) + "\n").encode("utf-8")).hexdigest()


def read_command(default_mode="status"):
    mode = default_mode
    limit = None
    if os.path.exists(COMMAND):
        try:
            with open(COMMAND, encoding="utf-8-sig") as handle:
                payload = json.load(handle)
        except (OSError, json.JSONDecodeError):
            payload = {}
        mode = payload.get("mode") or mode
        if payload.get("limit") is not None:
            limit = payload.get("limit")
        if payload.get("yes"):
            mode = mode  # yes is read by the caller through command_yes()
    return mode, (int(limit) if limit is not None else None)


def command_yes():
    if not os.path.exists(COMMAND):
        return False
    try:
        with open(COMMAND, encoding="utf-8-sig") as handle:
            return bool(json.load(handle).get("yes"))
    except (OSError, json.JSONDecodeError):
        return False


# --------------------------------------------------------------------------------------- identity

def parse_identity(identity):
    if not identity.startswith("pak:"):
        raise ModelError("unexpected identity: %r" % identity)
    body = identity[len("pak:"):]
    head, logical = body.split(":", 1)
    pak, index = head.rsplit("#", 1)
    return pak, int(index), logical


def pak_stem(record):
    source = record["source"]
    if source not in PAK_STEMS:
        raise ModelError("source not in the five character domains: %r" % source)
    return PAK_STEMS[source]


def payload_path(record):
    return os.path.join(RESEARCH_ROOT, "extracted", pak_stem(record), record["logical_path"])


def sanitize_name(logical_path):
    stem = logical_path
    if stem.lower().endswith(".mod"):
        stem = stem[:-4]
    return "".join(ch if _NAME_KEEP.fullmatch(ch) else "_" for ch in stem)


def sanitize_interchange_name(name, is_joint=False):
    """Same rules as UE::Interchange::SanitizeName (InterchangeHelper.cpp:58-86).

    The glTF reader calls SanitizeName(Obj.Name) with bIsJoint=false (GLTFAsset.cpp:32), so the
    space in a joint name becomes '_'.  The bIsJoint=true variant (space -> '-') is kept here so a
    measured pilot can tell which rule UE actually applied to the imported skeleton.
    """
    if is_joint:
        name = name.replace(" ", "-").replace("+", "_")
    name = "".join("_" if ch in _INTERCHANGE_INVALID else ch for ch in name)
    return name or "Null"


def asset_name(record):
    return sanitize_name(record["logical_path"])


def object_path(record):
    return "%s/%s/%s" % (ASSET_ROOT, pak_stem(record), asset_name(record))


def asset_folder_and_name(record):
    path = object_path(record)
    return path.rsplit("/", 1)


def gltf_relative_path(record):
    return "gltf/%s/%s.gltf" % (pak_stem(record), asset_name(record))


def gltf_paths(record):
    root = os.path.join(LOCAL_ROOT, *gltf_relative_path(record).split("/"))
    return root, os.path.splitext(root)[0] + ".bin"


def model_class(record):
    types = record.get("object_types") or {}
    if not types.get("mesh"):
        return "SKIP_EMPTY"
    if types.get("bone"):
        return "SkeletalMesh"
    return "StaticMesh"


def blocked_reason_for_record(record, conversion_row=None):
    """A's blocking rule: skewed UE skeleton names are not renamed; the record is blocked."""
    if model_class(record) != "SkeletalMesh":
        return None
    if conversion_row is not None:
        reason = conversion_row.get("blocked_reason")
        if reason:
            return reason
        names = conversion_row.get("joint_names_ue")
        if names is None:
            names = conversion_row.get("joint_names")
            if names is not None:
                names = [sanitize_interchange_name(name, True) for name in names]
        if names:
            if len(set(names)) != len(names):
                return "duplicate_bone_names"
            return None
    parsed = parse_mod(payload_path(record))
    names = [sanitize_interchange_name(bone["name"], True)
             for bone in parsed["objects"] if bone["marker"] == MOD_BONE_MARKER]
    if len(set(names)) != len(names):
        return "duplicate_bone_names"
    return None


def load_records():
    records = []
    with open(LEDGER, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            if record.get("source") in SOURCES:
                records.append(record)
    return records


def load_inputs():
    if not os.path.exists(INPUTS):
        return None
    with open(INPUTS, encoding="utf-8") as handle:
        return json.load(handle)


def inputs_pass():
    data = load_inputs()
    return bool(data) and data.get("verdict") == "PASS"


def load_conversion():
    return {row["identity"]: row for row in read_jsonl(CONVERSION)}


def load_imports():
    return {row["identity"]: row for row in read_jsonl(IMPORTS)}


def load_assets_mapping():
    return {row["identity"]: row for row in read_jsonl(ASSETS)}


# --------------------------------------------------------------------------------- inputs / names

def verify_inputs():
    ensure_dirs()
    files = {}
    hash_mismatch = 0
    missing = 0
    for relative, expected in EXPECTED_INPUTS.items():
        path = os.path.join(RESEARCH_ROOT, relative.replace("/", os.sep))
        if not os.path.isfile(path):
            files[relative] = {"expected": expected, "actual": None, "ok": False}
            missing += 1
            continue
        actual = sha256_file(path)
        files[relative] = {"expected": expected, "actual": actual, "ok": actual == expected}
        if actual != expected:
            hash_mismatch += 1

    records = load_records()
    payload_missing = 0
    size_mismatch = 0
    sha_mismatch = 0
    by_source = {}
    kinds = {"skinned": 0, "static": 0, "empty": 0}
    examples = []
    for record in records:
        by_source[record["source"]] = by_source.get(record["source"], 0) + 1
        path = payload_path(record)
        if record.get("kind") != "pak":
            payload_missing += 1
            if len(examples) < 5:
                examples.append({"identity": record.get("identity"), "problem": "kind"})
            continue
        if not os.path.isfile(path):
            payload_missing += 1
            if len(examples) < 5:
                examples.append({"identity": record["identity"], "problem": "missing"})
            continue
        if os.path.getsize(path) != record["size"]:
            size_mismatch += 1
            if len(examples) < 5:
                examples.append({"identity": record["identity"], "problem": "size"})
            continue
        if sha256_file(path) != record["sha256"]:
            sha_mismatch += 1
            if len(examples) < 5:
                examples.append({"identity": record["identity"], "problem": "sha256"})
        cls = model_class(record)
        if cls == "SkeletalMesh":
            kinds["skinned"] += 1
        elif cls == "StaticMesh":
            kinds["static"] += 1
        else:
            kinds["empty"] += 1

    counts_ok = (len(records) == MODEL_RECORD_COUNT
                 and all(by_source.get(k) == v for k, v in EXPECTED_SOURCE_COUNTS.items())
                 and kinds["skinned"] == SKINNED_RECORD_COUNT
                 and kinds["static"] == STATIC_RECORD_COUNT
                 and kinds["empty"] == EMPTY_RECORD_COUNT)
    input_mismatch = missing + hash_mismatch + payload_missing + size_mismatch + sha_mismatch
    verdict = "PASS" if (counts_ok and input_mismatch == 0) else "FAIL"
    result = {
        "research_root": RESEARCH_ROOT,
        "files": files,
        "file_missing": missing,
        "file_hash_mismatch": hash_mismatch,
        "record_count": len(records),
        "by_source": by_source,
        "skinned_records": kinds["skinned"],
        "static_records": kinds["static"],
        "empty_records": kinds["empty"],
        "payload_missing": payload_missing,
        "payload_size_mismatch": size_mismatch,
        "payload_sha_mismatch": sha_mismatch,
        "input_hash_mismatch": input_mismatch,
        "payload_examples": examples,
        "verdict": verdict,
    }
    with open(INPUTS, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(result, handle, ensure_ascii=False, sort_keys=True, indent=1)

    log("MODEL_RECORDS: %d" % len(records))
    log("SKINNED_RECORDS: %d   STATIC_RECORDS: %d   EMPTY_RECORDS: %d"
        % (kinds["skinned"], kinds["static"], kinds["empty"]))
    log("INPUT_HASH_MISMATCH: %d   INPUTS: %s" % (input_mismatch, verdict))
    if verdict != "PASS":
        if not counts_ok:
            log("  BY_SOURCE: %s" % json.dumps(by_source, sort_keys=True))
        for example in examples:
            log("  INPUT_PROBLEM: %s (%s)" % (example.get("identity"), example.get("problem")))
    return 0 if verdict == "PASS" else 1


def mode_names():
    if not inputs_pass():
        log("NAMING: BLOCKED (inputs not PASS; run verify-inputs first)")
        return 1
    records = load_records()
    conversion = load_conversion()
    rows = []
    owners = {}
    duplicates = []
    aux_owners = {}
    aux_duplicates = []
    longest = ("", 0)
    primary = []
    blocked_count = 0
    empty_count = 0
    for record in records:
        cls = model_class(record)
        identity = record["identity"]
        if cls == "SKIP_EMPTY":
            rows.append({
                "identity": identity,
                "logical_path": record["logical_path"],
                "pak": pak_stem(record),
                "source_sha256": record["sha256"],
                "model_class": "SKIP_EMPTY",
                "object_path": None,
            })
            empty_count += 1
            continue
        blocked = blocked_reason_for_record(record, conversion.get(identity))
        if blocked:
            rows.append({
                "identity": identity,
                "logical_path": record["logical_path"],
                "pak": pak_stem(record),
                "source_sha256": record["sha256"],
                "model_class": "BLOCKED",
                "object_path": None,
                "blocked_reason": blocked,
                "gltf": gltf_relative_path(record),
            })
            blocked_count += 1
            continue
        name = asset_name(record)
        path = object_path(record)
        row = {
            "identity": identity,
            "logical_path": record["logical_path"],
            "pak": pak_stem(record),
            "source_sha256": record["sha256"],
            "model_class": cls,
            "object_path": path,
            "gltf": gltf_relative_path(record),
        }
        key = path.casefold()
        if key in owners:
            duplicates.append((path, owners[key], identity))
        owners[key] = identity
        if len(path) > longest[1]:
            longest = (path, len(path))
        primary.append((record, path, name))
        rows.append(row)
    for record, path, name in primary:
        if model_class(record) != "SkeletalMesh":
            continue
        folder = path.rsplit("/", 1)[0]
        for suffix in ("_Skeleton", "_PhysicsAsset"):
            aux = "%s/%s%s" % (folder, name, suffix)
            key = aux.casefold()
            if key in aux_owners:
                aux_duplicates.append((aux, aux_owners[key], record["identity"]))
            aux_owners[key] = record["identity"]
    overlap = sorted(set(owners) & set(aux_owners))
    rows.sort(key=lambda row: (row["pak"], (row["object_path"] or "").casefold(), row["identity"]))
    write_jsonl(ASSETS, rows)
    log("NAMED_ASSETS: %d" % len(owners))
    log("BLOCKED_RECORDS: %d" % blocked_count)
    log("EMPTY_RECORDS: %d" % empty_count)
    log("DUPLICATE_PATHS: %d" % len(duplicates))
    log("AUXILIARY_NAME_DUPLICATES: %d" % len(aux_duplicates))
    log("PRIMARY_AUX_COLLISIONS: %d" % len(overlap))
    log("LONGEST_ASSET_PATH: %d" % longest[1])
    ok = (not duplicates and not aux_duplicates and not overlap
          and len(owners) == 4322 and blocked_count == 6 and empty_count == 1)
    log("NAMING: %s" % ("PASS" if ok else "FAIL"))
    for item in duplicates[:5]:
        log("  DUPLICATE: %s | %s | %s" % item)
    for item in aux_duplicates[:5]:
        log("  AUX_DUPLICATE: %s | %s | %s" % item)
    for item in overlap[:5]:
        log("  PRIMARY_AUX_COLLISION: %s" % item)
    return 0 if ok else 1


# --------------------------------------------------------------------------------------- MOD parse

def _decode_name(raw):
    end = raw.find(b"\x00")
    if end >= 0:
        raw = raw[:end]
    try:
        # The research ledger decodes every MOD name field as strict CP949
        # (model_animation_semantics.py:name_at).  A GBK-first attempt turns Korean names into
        # valid-looking Chinese (m_mandoo.mod: "만두" -> "父滴"), which breaks the ledger check.
        return raw.decode("cp949")
    except UnicodeDecodeError:
        try:
            return raw.decode("gbk")
        except UnicodeDecodeError:
            return raw.decode("latin-1", errors="replace")


def _name_at(data, offset, length=128):
    return _decode_name(data[offset:offset + length])


def parse_materials(data):
    if len(data) < 28:
        raise ModelError("MOD shorter than header")
    header = struct.unpack_from("<7I", data, 0)
    version, object_num, material_num = header[0], header[1], header[2]
    if version not in (1, 2):
        raise ModelError("unexpected MOD version %d" % version)
    if material_num > 10000 or object_num > 100000:
        raise ModelError("implausible header counts v=%d o=%d m=%d" % (version, object_num, material_num))
    materials = []
    pos = 28
    for i in range(material_num):
        if pos + 8 > len(data):
            raise ModelError("material header truncated at %d" % i)
        marker, size = struct.unpack_from("<2I", data, pos)
        if marker != MOD_MATERIAL_MARKER or size != MOD_MATERIAL_SIZE:
            raise ModelError("material %d marker/size %#x/%d" % (i, marker, size))
        payload = pos + 8
        if payload + size > len(data):
            raise ModelError("material %d payload truncated" % i)
        texture_num, diffuse, ambient, specular = struct.unpack_from("<4I", data, payload)
        textures = [_name_at(data, payload + 28 + k * 128)
                    for k in range(MATERIAL_TEXTURE_SLOTS)]
        name = _name_at(data, payload + MATERIAL_NAME_OFFSET)
        index, flag = struct.unpack_from("<2I", data, payload + MATERIAL_INDEX_OFFSET)
        materials.append({
            "texture_num": texture_num,
            "texture_names": textures,
            "name": name,
            "index": index,
            "flag": flag,
        })
        pos = payload + size
    return version, object_num, material_num, header, materials, pos


def _vec3(data, offset, count):
    if count == 0:
        return []
    if offset + count * 12 > len(data):
        raise ModelError("vec3 array truncated")
    flat = struct.unpack_from("<%df" % (3 * count), data, offset)
    return [(flat[i], flat[i + 1], flat[i + 2]) for i in range(0, len(flat), 3)]


def _vec2(data, offset, count):
    if count == 0:
        return []
    if offset + count * 8 > len(data):
        raise ModelError("vec2 array truncated")
    flat = struct.unpack_from("<%df" % (2 * count), data, offset)
    return [(flat[i], flat[i + 1]) for i in range(0, len(flat), 2)]


def read_mod_mesh(data, base, end, version):
    if base + MOD_MESH_HEADER > end:
        raise ModelError("mesh header beyond object")
    (max_v, vertex_num, orig_v, ext_v, tex_v, mtl, face_group_num,
     mesh_flag, grid) = struct.unpack_from("<9I", data, base)
    if vertex_num > 500000 or tex_v > 500000 or ext_v > 500000 or face_group_num > 100000:
        raise ModelError("implausible mesh counts v=%d uv=%d ext=%d groups=%d"
                         % (vertex_num, tex_v, ext_v, face_group_num))
    cursor = base + MOD_MESH_HEADER
    need = cursor + vertex_num * 12 + tex_v * 8 + ext_v * 4
    if need > end:
        raise ModelError("mesh arrays beyond object size")
    positions = _vec3(data, cursor, vertex_num)
    nonfinite_positions = 0
    for vertex in range(vertex_num):
        point = positions[vertex]
        if not (math.isfinite(point[0]) and math.isfinite(point[1]) and math.isfinite(point[2])):
            nonfinite_positions += 1
            positions[vertex] = tuple(0.0 if not math.isfinite(value) else value for value in point)
    cursor += vertex_num * 12
    uvs = _vec2(data, cursor, tex_v)
    nonfinite_uvs = 0
    for uv_index in range(len(uvs)):
        uv = uvs[uv_index]
        if not (math.isfinite(uv[0]) and math.isfinite(uv[1])):
            nonfinite_uvs += 1
            uvs[uv_index] = tuple(0.0 if not math.isfinite(value) else value for value in uv)
    cursor += tex_v * 8
    cursor += ext_v * 4
    groups = []
    for group_index in range(face_group_num):
        if cursor + 28 > end:
            raise ModelError("face group %d header beyond object" % group_index)
        g_mtl, g_index, faces_num, max_faces, vertex_index_num, uv1, uv2 = \
            struct.unpack_from("<7I", data, cursor)
        cursor += 28
        if faces_num > 10000000 or uv1 > 10000000 or uv2 > 10000000:
            raise ModelError("implausible face group counts %d/%d/%d" % (faces_num, uv1, uv2))
        need = cursor + faces_num * 6 + uv1 * 8 + uv2 * 8
        if need > end:
            raise ModelError("face group %d data beyond object" % group_index)
        if faces_num:
            flat_indices = list(struct.unpack_from("<%dH" % (3 * faces_num), data, cursor))
        else:
            flat_indices = []
        cursor += faces_num * 6
        cursor += uv1 * 8 + uv2 * 8
        groups.append({"material": g_mtl, "slot": g_index, "indices": flat_indices})
    if cursor + MOD_PHYSIQUE_HEADER > end:
        raise ModelError("physique header beyond object")
    physique_vertices, physique_bones, physique_alloc = struct.unpack_from("<3I", data, cursor)
    cursor += MOD_PHYSIQUE_HEADER
    if physique_vertices > 5000000 or physique_bones > 50000000:
        raise ModelError("implausible physique counts %d/%d" % (physique_vertices, physique_bones))
    if cursor + physique_vertices * MOD_PHYSIQUE_VERTEX > end:
        raise ModelError("physique vertex records beyond object")
    starts = []
    for i in range(physique_vertices):
        bones_num, first_bone = struct.unpack_from("<BI", data, cursor + i * MOD_PHYSIQUE_VERTEX)
        starts.append((bones_num, first_bone))
    cursor += physique_vertices * MOD_PHYSIQUE_VERTEX
    stride = 44 if version >= 2 else 32
    if cursor + physique_bones * stride > end:
        raise ModelError("physique bone records beyond object")
    records = []
    for i in range(physique_bones):
        p_bone, weight = struct.unpack_from("<If", data, cursor + i * stride)
        records.append((p_bone, weight))
    cursor += physique_bones * stride
    shade = mesh_flag & 0x0000000F
    transform = mesh_flag & 0x000000F0
    has_normals = False
    if shade == 3:
        if cursor + 4 > end:
            raise ModelError("light-map count beyond object")
        light_planes = struct.unpack_from("<I", data, cursor)[0]
        if light_planes > 100000:
            raise ModelError("implausible light-plane count %d" % light_planes)
        cursor += 12 + light_planes * 100
        normals = None
    elif transform != 0x30:
        if cursor + vertex_num * 12 > end:
            raise ModelError("normals beyond object")
        normals = _vec3(data, cursor, vertex_num)
        cursor += vertex_num * 12
        has_normals = True
    else:
        normals = None
    if cursor != end:
        raise ModelError("mesh payload size mismatch: parsed %d of %d" % (cursor, end))

    all_indices = []
    for group in groups:
        all_indices.extend(group["indices"])
    if any(index >= vertex_num for index in all_indices):
        raise ModelError("face index out of vertex range")
    triangles = [tuple(all_indices[i:i + 3]) for i in range(0, len(all_indices), 3)]
    nonfinite_normals = 0
    if normals is not None:
        for normal_index in range(vertex_num):
            normal = normals[normal_index]
            if not (math.isfinite(normal[0]) and math.isfinite(normal[1])
                    and math.isfinite(normal[2])):
                nonfinite_normals += 1
                normals[normal_index] = tuple(0.0 if not math.isfinite(value) else value
                                              for value in normal)
    normals_rebuilt = False
    if normals is None:
        normals_source = "absent"
        normals = [(0.0, 0.0, 1.0)] * vertex_num
    else:
        normals_source = "file"
    if vertex_num:
        repaired = _verified.recompute_normals(positions, triangles, normals)
        if repaired != normals:
            normals_rebuilt = True
        normals = repaired
    return {
        "vertex_num": vertex_num,
        "positions": positions,
        "normals": normals,
        "uvs": uvs,
        "groups": groups,
        "influence_starts": starts,
        "bone_records": records,
        "has_normals": has_normals,
        "normals_source": normals_source,
        "normals_rebuilt": normals_rebuilt,
        "nonfinite_positions": nonfinite_positions,
        "nonfinite_normals": nonfinite_normals,
        "nonfinite_uvs": nonfinite_uvs,
        "mesh_flag": mesh_flag,
        "grid": grid,
    }


def parse_mod(path):
    with open(path, "rb") as handle:
        data = handle.read()
    version, object_num, material_num, header, materials, pos = parse_materials(data)
    objects = []
    for object_index in range(object_num):
        if pos + 8 > len(data):
            raise ModelError("object %d header truncated" % object_index)
        marker, size = struct.unpack_from("<2I", data, pos)
        if marker not in MOD_OBJECT_MARKERS:
            raise ModelError("object %d unknown marker %#x" % (object_index, marker))
        payload = pos + 8
        end = payload + size
        if size == 0 or end > len(data) or payload + 324 > end:
            raise ModelError("object %d payload truncated marker=%#x size=%d" % (object_index, marker, size))
        index = struct.unpack_from("<I", data, payload)[0]
        node_tm = struct.unpack_from("<13f", data, payload + 4)
        node_matrix = struct.unpack_from("<16f", data, payload + 4 + 56)
        child_count, parent = struct.unpack_from("<2I", data, payload + 188)
        name = _name_at(data, payload + 196)
        entry = {
            "marker": marker,
            "index": index,
            "parent": parent,
            "child_count": child_count,
            "name": name,
            "node_tm": node_tm,
            "node_matrix": node_matrix,
            "payload": payload,
            "size": size,
        }
        if marker == MOD_MESH_MARKER:
            base = payload + MOD_BASE_OBJECT + child_count * 4
            entry.update(read_mod_mesh(data, base, end, version))
        objects.append(entry)
        pos = end
    if pos != len(data):
        raise ModelError("MOD trailing bytes: parsed %d of %d" % (pos, len(data)))
    return {
        "version": version,
        "object_num": object_num,
        "material_num": material_num,
        "header": header,
        "materials": materials,
        "objects": objects,
    }


# --------------------------------------------------------------------------------------- glTF build

def _cp(p):
    return (p[0] * 0.01, p[2] * 0.01, -p[1] * 0.01)


def _cn(n):
    return (n[0], n[2], -n[1])


def _invert_affine(m):
    a, b, c = m[0], m[1], m[2]
    d, e, f = m[4], m[5], m[6]
    g, h, i = m[8], m[9], m[10]
    det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    if abs(det) < 1e-12:
        return None
    inv_det = 1.0 / det
    r = [
        (e * i - f * h) * inv_det, (c * h - b * i) * inv_det, (b * f - c * e) * inv_det,
        (f * g - d * i) * inv_det, (a * i - c * g) * inv_det, (c * d - a * f) * inv_det,
        (d * h - e * g) * inv_det, (b * g - a * h) * inv_det, (a * e - b * d) * inv_det,
    ]
    tx, ty, tz = m[12], m[13], m[14]
    return [
        r[0], r[1], r[2], 0.0,
        r[3], r[4], r[5], 0.0,
        r[6], r[7], r[8], 0.0,
        -(tx * r[0] + ty * r[3] + tz * r[6]),
        -(tx * r[1] + ty * r[4] + tz * r[7]),
        -(tx * r[2] + ty * r[5] + tz * r[8]),
        1.0,
    ]


def _multiply4(a, b):
    out = [0.0] * 16
    for r in range(4):
        for c in range(4):
            out[r * 4 + c] = sum(a[r * 4 + k] * b[k * 4 + c] for k in range(4))
    return out


def _decompose(m, centre):
    tx = m[12] - centre[0]
    ty = m[13] - centre[1]
    tz = m[14] - centre[2]
    translation = list(_cp((tx, ty, tz)))
    cols = [(m[0], m[1], m[2]), (m[4], m[5], m[6]), (m[8], m[9], m[10])]
    lengths = [math.sqrt(sum(v * v for v in col)) or 1.0 for col in cols]
    basis = [[cols[c][r] / lengths[c] for c in range(3)] for r in range(3)]
    gx = (basis[0][0], basis[1][0], basis[2][0])
    gy = (basis[0][2], basis[1][2], basis[2][2])
    gz = (-basis[0][1], -basis[1][1], -basis[2][1])
    rot = [
        gx[0], gy[0], gz[0],
        gx[2], gy[2], gz[2],
        -gx[1], -gy[1], -gz[1],
    ]
    trace = rot[0] + rot[4] + rot[8]
    if trace > 0.0:
        s = math.sqrt(trace + 1.0) * 2.0
        w = 0.25 * s
        x = (rot[7] - rot[5]) / s
        y = (rot[2] - rot[6]) / s
        z = (rot[3] - rot[1]) / s
    elif rot[0] > rot[4] and rot[0] > rot[8]:
        s = math.sqrt(1.0 + rot[0] - rot[4] - rot[8]) * 2.0
        w = (rot[7] - rot[5]) / s
        x = 0.25 * s
        y = (rot[1] + rot[3]) / s
        z = (rot[2] + rot[6]) / s
    elif rot[4] > rot[8]:
        s = math.sqrt(1.0 + rot[4] - rot[0] - rot[8]) * 2.0
        w = (rot[2] - rot[6]) / s
        x = (rot[1] + rot[3]) / s
        y = 0.25 * s
        z = (rot[5] + rot[7]) / s
    else:
        s = math.sqrt(1.0 + rot[8] - rot[0] - rot[4]) * 2.0
        w = (rot[3] - rot[1]) / s
        x = (rot[2] + rot[6]) / s
        y = (rot[5] + rot[7]) / s
        z = 0.25 * s
    gltf_scale = [lengths[0], lengths[2], lengths[1]]
    return translation, list(_verified.unit_quat([x, y, z, w])), gltf_scale


def build_model(parsed, source_name, bone_local=False):
    """Bake a .mod into glTF.

    bone_local (LXJ-517): static attachables (weapons) are drawn by the client as
    raw * inverse(object node_matrix) * attach-bone result matrix (CBaseObject::SetFrame +
    CMeshObject::ResetTransform/CommitDevice; GXObject::PostAttach points at the bone result
    matrix). The weapon .mod files store node_matrix = the attach bone's bind matrix, so the
    bone-local mesh is raw * inverse(node_matrix), origin at the bone: no vertex-mean centring.
    """
    original_bones = sorted([o for o in parsed["objects"] if o["marker"] == MOD_BONE_MARKER],
                            key=lambda bone: bone["index"])
    original_indices = {bone["index"] for bone in original_bones}
    root_count = 0
    if original_bones:
        root_count = sum(1 for bone in original_bones
                         if bone["parent"] == MOD_ROOT_PARENT or bone["parent"] not in original_indices)
    bones = [dict(bone) for bone in original_bones]
    synthetic_root_added = False
    synthetic_root_name = None
    synthetic_root_index = None
    if root_count > 1:
        used_names = {bone["name"] for bone in bones}
        used_sanitized = {sanitize_interchange_name(bone["name"], True) for bone in bones}
        base_name = source_name + "_Root"
        candidate = base_name
        suffix = 2
        while candidate in used_names or candidate in used_sanitized:
            candidate = "%s_%d" % (base_name, suffix)
            suffix += 1
        synthetic_root_index = max(bone["index"] for bone in bones) + 1
        identity = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0,
                    0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]
        synthetic = {
            "marker": MOD_BONE_MARKER,
            "index": synthetic_root_index,
            "parent": MOD_ROOT_PARENT,
            "name": candidate,
            "node_matrix": identity,
            "node_tm": (0.0,) * 13,
        }
        for bone in bones:
            if bone["parent"] == MOD_ROOT_PARENT or bone["parent"] not in original_indices:
                bone["parent"] = synthetic_root_index
        bones.append(synthetic)
        synthetic_root_added = True
        synthetic_root_name = candidate
    bones.sort(key=lambda bone: bone["index"])
    if synthetic_root_added:
        ordered = [bone for bone in bones if bone["index"] == synthetic_root_index] + \
                  [bone for bone in bones if bone["index"] != synthetic_root_index]
    else:
        ordered = list(bones)
    meshes = [o for o in parsed["objects"] if o["marker"] == MOD_MESH_MARKER]
    materials = parsed["materials"]
    material_num = len(materials)
    if not meshes:
        raise ModelError("no F4 mesh block")

    material_index_field = [m["index"] for m in materials]
    slot_of_index = {}
    for i, index in enumerate(material_index_field):
        if index in slot_of_index:
            raise ModelError("duplicate material index %d" % index)
        slot_of_index[index] = i
    gltf_material_names = ["%s_mat%d" % (source_name, i) for i in range(material_num)]

    total_vertices = 0
    for mesh in meshes:
        total_vertices += mesh["vertex_num"]
    if total_vertices == 0:
        raise ModelError("mesh blocks have zero vertices")
    sums = [0.0, 0.0, 0.0]
    for mesh in meshes:
        for p in mesh["positions"]:
            sums[0] += p[0]
            sums[1] += p[1]
            sums[2] += p[2]
    centre = [sums[0] / total_vertices, sums[1] / total_vertices, sums[2] / total_vertices]
    if bone_local:
        centre = [0.0, 0.0, 0.0]

    joint_of_bone = {bone["index"]: i for i, bone in enumerate(ordered)}
    is_skinned = bool(original_bones)
    binary = bytearray()
    views = []
    accessors = []

    def add_view(raw, target=None):
        while len(binary) % 4:
            binary.append(0)
        view = {"buffer": 0, "byteOffset": len(binary), "byteLength": len(raw)}
        if target:
            view["target"] = target
        binary.extend(raw)
        views.append(view)
        return len(views) - 1

    def add_accessor(view, component_type, count, kind, extra=None):
        accessor = {"bufferView": view, "componentType": component_type,
                    "count": count, "type": kind}
        if extra:
            accessor.update(extra)
        accessors.append(accessor)
        return len(accessors) - 1

    def floats(values):
        return array("f", values).tobytes()

    def u16s(values):
        return array("H", values).tobytes()

    primitives = []
    stats = {
        "vertices": 0,
        "triangles": 0,
        "joints": len(ordered),
        "materials": material_num,
        "mesh_blocks": len(meshes),
        "exported_mesh_blocks": 0,
        "zero_vertex_mesh_blocks": 0,
        "unweighted_vertices": 0,
        "influences_truncated_vertices": 0,
        "influences_dropped": 0,
        "weights_normalized_vertices": 0,
        "normals_rebuilt_mesh_blocks": 0,
        "nonfinite_positions": 0,
        "nonfinite_normals": 0,
        "nonfinite_uvs": 0,
        "material_indices_used": [],
        "joint_names": [bone["name"] for bone in ordered],
        "joint_names_gltf_sanitized": [sanitize_interchange_name(bone["name"], False)
                                       for bone in ordered],
        "joint_names_ue": [sanitize_interchange_name(bone["name"], True)
                           for bone in ordered],
        "root_count": root_count,
        "source_bone_count": len(original_bones),
        "synthetic_root_added": synthetic_root_added,
        "synthetic_root_name": synthetic_root_name,
        "source_material_names": [m["name"] for m in materials],
        "source_material_indices": list(material_index_field),
        "gltf_material_names": gltf_material_names,
        "centre_cm": centre,
        "bone_local": bool(bone_local),
        "bounds_gltf": None,
        "bounds_gltf_used": None,
        "used_vertices": 0,
        "unused_vertices": 0,
        "skinned": is_skinned,
    }
    global_min = [float("inf")] * 3
    global_max = [float("-inf")] * 3
    global_used_min = [float("inf")] * 3
    global_used_max = [float("-inf")] * 3
    used_material_indices = set()

    for mesh in meshes:
        count = mesh["vertex_num"]
        if count == 0:
            if any(len(group["indices"]) for group in mesh["groups"]):
                raise ModelError("zero-vertex mesh has faces")
            stats["zero_vertex_mesh_blocks"] += 1
            continue
        stats["exported_mesh_blocks"] += 1
        stats["vertices"] += count
        stats["nonfinite_positions"] += mesh.get("nonfinite_positions", 0)
        stats["nonfinite_normals"] += mesh.get("nonfinite_normals", 0)
        stats["nonfinite_uvs"] += mesh.get("nonfinite_uvs", 0)
        if mesh["normals_rebuilt"]:
            stats["normals_rebuilt_mesh_blocks"] += 1

        mesh_inverse = None
        if bone_local:
            # row-vector inverse: v' = v * inv(M) (translation already folded into row 3)
            source_matrix = mesh.get("node_matrix")
            mesh_inverse = _invert_affine(list(source_matrix)) if source_matrix else None
            if mesh_inverse is None:
                raise ModelError("bone_local: mesh %r has no invertible node_matrix" % mesh.get("name"))
        transformed = []
        for p in mesh["positions"]:
            if mesh_inverse is not None:
                p = (
                    p[0] * mesh_inverse[0] + p[1] * mesh_inverse[4] + p[2] * mesh_inverse[8] + mesh_inverse[12],
                    p[0] * mesh_inverse[1] + p[1] * mesh_inverse[5] + p[2] * mesh_inverse[9] + mesh_inverse[13],
                    p[0] * mesh_inverse[2] + p[1] * mesh_inverse[6] + p[2] * mesh_inverse[10] + mesh_inverse[14],
                )
            converted = (
                (p[0] - centre[0]) * 0.01,
                (p[2] - centre[2]) * 0.01,
                -(p[1] - centre[1]) * 0.01,
            )
            transformed.append(converted)
        position_data = [value for point in transformed for value in point]
        position_array = array("f", position_data)
        block_min = [float("inf")] * 3
        block_max = [float("-inf")] * 3
        for index in range(0, len(position_array), 3):
            for axis in range(3):
                value = position_array[index + axis]
                if value < block_min[axis]:
                    block_min[axis] = value
                if value > block_max[axis]:
                    block_max[axis] = value
        for axis in range(3):
            if block_min[axis] < global_min[axis]:
                global_min[axis] = block_min[axis]
            if block_max[axis] > global_max[axis]:
                global_max[axis] = block_max[axis]
        pos_view = add_view(position_array.tobytes(), 34962)
        pos_acc = add_accessor(pos_view, 5126, count, "VEC3",
                               {"min": block_min, "max": block_max})
        normal_data = []
        for n in mesh["normals"]:
            if mesh_inverse is not None:
                n = (
                    n[0] * mesh_inverse[0] + n[1] * mesh_inverse[4] + n[2] * mesh_inverse[8],
                    n[0] * mesh_inverse[1] + n[1] * mesh_inverse[5] + n[2] * mesh_inverse[9],
                    n[0] * mesh_inverse[2] + n[1] * mesh_inverse[6] + n[2] * mesh_inverse[10],
                )
                length = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2]) or 1.0
                n = (n[0] / length, n[1] / length, n[2] / length)
            converted = _cn(n)
            normal_data.extend(converted)
        norm_view = add_view(floats(normal_data), 34962)
        norm_acc = add_accessor(norm_view, 5126, count, "VEC3")
        uv_list = mesh["uvs"][:count]
        uv_data = []
        for uv in uv_list:
            uv_data.extend(uv)
        if len(uv_list) < count:
            uv_data.extend([0.0, 0.0] * (count - len(uv_list)))
        uv_view = add_view(floats(uv_data), 34962)
        uv_acc = add_accessor(uv_view, 5126, count, "VEC2")
        attributes = {"POSITION": pos_acc, "NORMAL": norm_acc, "TEXCOORD_0": uv_acc}

        if is_skinned:
            starts = mesh["influence_starts"]
            records = mesh["bone_records"]
            joints_flat = []
            weights_flat = []
            for vertex in range(count):
                pairs = []
                if vertex < len(starts):
                    bones_num, first_bone = starts[vertex]
                    for k in range(bones_num):
                        record_index = first_bone + k
                        if record_index < 0 or record_index >= len(records):
                            raise ModelError("physique record %d beyond %d" % (record_index, len(records)))
                        p_bone, weight = records[record_index]
                        joint = joint_of_bone.get(p_bone)
                        if joint is None:
                            raise ModelError("physique bone %d is not an F5 bone object" % p_bone)
                        if not math.isfinite(weight) or weight < -1e-6 or weight > 1.000001:
                            raise ModelError("weight %r out of range for bone %d" % (weight, p_bone))
                        if weight < 0.0:
                            weight = 0.0
                        pairs.append((weight, joint, k))
                if not pairs:
                    stats["unweighted_vertices"] += 1
                    joints_flat.extend((0, 0, 0, 0))
                    weights_flat.extend((0.0, 0.0, 0.0, 0.0))
                    continue
                if len(pairs) > 4:
                    stats["influences_truncated_vertices"] += 1
                    stats["influences_dropped"] += len(pairs) - 4
                    pairs = sorted(pairs, key=lambda item: (-item[0], item[2]))[:4]
                total = sum(item[0] for item in pairs)
                if total <= 1e-6:
                    stats["unweighted_vertices"] += 1
                    joints_flat.extend((0, 0, 0, 0))
                    weights_flat.extend((0.0, 0.0, 0.0, 0.0))
                    continue
                if abs(total - 1.0) > 1e-6:
                    stats["weights_normalized_vertices"] += 1
                selected_joints = [item[1] for item in pairs]
                selected_weights = [item[0] / total for item in pairs]
                while len(selected_joints) < 4:
                    selected_joints.append(0)
                    selected_weights.append(0.0)
                joints_flat.extend(selected_joints[:4])
                weights_flat.extend(selected_weights[:4])
            joints_view = add_view(u16s(joints_flat), 34962)
            joints_acc = add_accessor(joints_view, 5123, count, "VEC4")
            weights_view = add_view(floats(weights_flat), 34962)
            weights_acc = add_accessor(weights_view, 5126, count, "VEC4")
            attributes["JOINTS_0"] = joints_acc
            attributes["WEIGHTS_0"] = weights_acc

        used_set = set()
        for group in mesh["groups"]:
            flat = group["indices"]
            if not flat:
                continue
            used_set.update(flat)
            faces = len(flat) // 3
            stats["triangles"] += faces
            index_type = 5123 if count <= 65535 else 5125
            if index_type == 5123:
                index_view = add_view(u16s(flat), 34963)
            else:
                index_view = add_view(array("I", flat).tobytes(), 34963)
            index_acc = add_accessor(index_view, index_type, len(flat), "SCALAR")
            primitive = {"attributes": attributes, "indices": index_acc}
            material_index = group["material"]
            slot = slot_of_index.get(material_index)
            if slot is not None:
                primitive["material"] = slot
                used_material_indices.add(material_index)
            elif material_index == 0xFFFFFFFF:
                # Explicit "no material" sentinel (measured on Character.pak#4076:null.mod,
                # the only record with material_num=0: its single face group stores 0xFFFFFFFF).
                pass
            else:
                raise ModelError("face group material %d has no MOD material record" % material_index)
            primitives.append(primitive)
        stats["used_vertices"] += len(used_set)
        stats["unused_vertices"] += count - len(used_set)
        for index in used_set:
            base = index * 3
            for axis in range(3):
                value = position_array[base + axis]
                if value < global_used_min[axis]:
                    global_used_min[axis] = value
                if value > global_used_max[axis]:
                    global_used_max[axis] = value
    if not primitives:
        raise ModelError("no primitives")
    stats["material_indices_used"] = sorted(used_material_indices)
    stats["bounds_gltf"] = {"min": global_min, "max": global_max}
    if global_used_min[0] != float("inf"):
        stats["bounds_gltf_used"] = {"min": global_used_min, "max": global_used_max}

    nodes = []
    node_of_bone = {bone["index"]: i for i, bone in enumerate(ordered)}
    for bone in ordered:
        world = list(bone["node_matrix"])
        parent = bone["parent"]
        if parent in node_of_bone:
            parent_world = list(ordered[node_of_bone[parent]]["node_matrix"])
            inverse_parent = _invert_affine(parent_world)
            local = _multiply4(world, inverse_parent) if inverse_parent else world
        else:
            local = world
        scene_root = parent not in node_of_bone
        root_centre = centre if scene_root else [0.0, 0.0, 0.0]
        translation, rotation, scale = _decompose(local, root_centre)
        node = {"name": bone["name"], "translation": translation,
                "rotation": rotation, "scale": scale}
        children = [node_of_bone[child["index"]] for child in ordered
                    if child["parent"] == bone["index"]]
        if children:
            node["children"] = children
        nodes.append(node)

    mesh_node_index = len(nodes)
    if is_skinned:
        nodes.append({"name": source_name, "mesh": 0, "skin": 0})
    else:
        nodes.append({"name": source_name, "mesh": 0})

    gltf = {
        "asset": {"version": "2.0", "generator": "LingXuJie replica MOD exporter (LXJ-464)"},
        "scene": 0,
        "scenes": [{"nodes": [node_of_bone[bone["index"]] for bone in ordered
                              if bone["parent"] not in node_of_bone] + [mesh_node_index]}],
        "nodes": nodes,
        "meshes": [{"name": source_name, "primitives": primitives}],
        "materials": [
            {"name": name,
             "pbrMetallicRoughness": {"baseColorFactor": [0.8, 0.8, 0.8, 1.0],
                                      "metallicFactor": 0.0, "roughnessFactor": 0.8}}
            for name in gltf_material_names
        ],
        "bufferViews": views,
        "accessors": accessors,
        "buffers": [{"byteLength": 0, "uri": source_name + ".bin"}],
    }

    if is_skinned:
        joint_nodes = [node_of_bone[bone["index"]] for bone in ordered]
        while len(binary) % 4:
            binary.append(0)
        ibm_view = {"buffer": 0, "byteOffset": len(binary), "byteLength": 64 * len(joint_nodes)}
        ibm_start = len(binary)
        binary.extend(b"\x00" * (64 * len(joint_nodes)))
        for position, bone in enumerate(ordered):
            inverse = _invert_affine(list(bone["node_matrix"]))
            if inverse is None:
                inverse = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0,
                           0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]
            inverse[12:15] = [
                centre[0] * inverse[0] + centre[1] * inverse[4] + centre[2] * inverse[8] + inverse[12],
                centre[0] * inverse[1] + centre[1] * inverse[5] + centre[2] * inverse[9] + inverse[13],
                centre[0] * inverse[2] + centre[1] * inverse[6] + centre[2] * inverse[10] + inverse[14],
            ]
            origin = _cp((inverse[12], inverse[13], inverse[14]))
            converted = [[0.0] * 4 for _ in range(4)]
            for column, basis in enumerate(((100.0, 0.0, 0.0),
                                             (0.0, 0.0, 100.0),
                                             (0.0, -100.0, 0.0))):
                transformed = _cp((
                    basis[0] * inverse[0] + basis[1] * inverse[4] + basis[2] * inverse[8],
                    basis[0] * inverse[1] + basis[1] * inverse[5] + basis[2] * inverse[9],
                    basis[0] * inverse[2] + basis[1] * inverse[6] + basis[2] * inverse[10]))
                for row in range(3):
                    converted[row][column] = transformed[row]
            for row in range(3):
                converted[row][3] = origin[row]
            converted[3][3] = 1.0
            column_major = [converted[row][column] for column in range(4) for row in range(4)]
            start = ibm_start + position * 64
            binary[start:start + 64] = struct.pack("<16f", *column_major)
        views.append(ibm_view)
        ibm_accessor = len(accessors)
        accessors.append({"bufferView": len(views) - 1, "componentType": 5126,
                          "count": len(joint_nodes), "type": "MAT4"})
        gltf["skins"] = [{"joints": joint_nodes, "inverseBindMatrices": ibm_accessor}]

    gltf["buffers"][0]["byteLength"] = len(binary)
    return gltf, bytes(binary), stats


# --------------------------------------------------------------------------------- glTF roundtrip

_COMPONENT = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2),
              5125: ("I", 4), 5126: ("f", 4)}
_NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def accessor_values(gltf, blob, index):
    acc = gltf["accessors"][index]
    view = gltf["bufferViews"][acc["bufferView"]]
    fmt, size = _COMPONENT[acc["componentType"]]
    ncomp = _NCOMP[acc["type"]]
    start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = view.get("byteStride", ncomp * size)
    count = acc["count"]
    if start < 0 or start + (count - 1) * stride + ncomp * size > len(blob) + 1:
        raise ModelError("accessor %d outside buffer" % index)
    out = []
    for i in range(count):
        values = struct.unpack_from("<" + fmt * ncomp, blob, start + i * stride)
        out.append(values if ncomp > 1 else values[0])
    return out, ncomp


def verify_gltf(gltf, blob, record, expected_joint_names, source_name, stats):
    problems = []
    if gltf.get("asset", {}).get("version") != "2.0":
        problems.append("asset.version")
    if gltf.get("animations"):
        problems.append("animations present")
    if len(gltf.get("buffers", [])) != 1:
        problems.append("buffer count")
    elif gltf["buffers"][0].get("byteLength") != len(blob):
        problems.append("buffer byteLength")
    materials = gltf.get("materials", [])
    if len(materials) != record["material_num"]:
        problems.append("materials %d != %d" % (len(materials), record["material_num"]))
    expected_material_names = ["%s_mat%d" % (source_name, i) for i in range(record["material_num"])]
    if [m.get("name") for m in materials] != expected_material_names:
        problems.append("material names")
    source_material_names = [m["name"] for m in gltf.get("materials", [])]
    # The source material names are checked against the parsed MOD by the caller; the ledger stores
    # them in the conversion row.  Here the synthetic glTF names and count are the gate.
    skins = gltf.get("skins", [])
    nodes = gltf.get("nodes", [])
    joint_names = []
    if record["object_types"].get("bone"):
        if len(skins) != 1:
            problems.append("skin count %d" % len(skins))
        else:
            joint_names = [nodes[index].get("name") for index in skins[0].get("joints", [])]
            expected_joint_count = record["object_types"]["bone"] + (
                1 if stats.get("synthetic_root_added") else 0)
            if len(joint_names) != expected_joint_count:
                problems.append("joints %d != %d" % (len(joint_names), expected_joint_count))
            if stats.get("synthetic_root_added") and stats.get("synthetic_root_name") not in joint_names:
                problems.append("synthetic root missing")
            if joint_names != list(expected_joint_names):
                problems.append("joint names")
    else:
        if skins:
            problems.append("static has skin")

    primitives = []
    for mesh in gltf.get("meshes", []):
        primitives.extend(mesh.get("primitives", []))
    if not primitives:
        problems.append("no primitives")
    position_accessors = set()
    used_indices_by_position = {}
    triangle_total = 0
    material_used = set()
    for primitive in primitives:
        attributes = primitive.get("attributes", {})
        for name in ("POSITION", "NORMAL", "TEXCOORD_0"):
            if name not in attributes:
                problems.append("missing attribute %s" % name)
        if record["object_types"].get("bone"):
            for name in ("JOINTS_0", "WEIGHTS_0"):
                if name not in attributes:
                    problems.append("missing attribute %s" % name)
        else:
            for name in ("JOINTS_0", "WEIGHTS_0"):
                if name in attributes:
                    problems.append("static has %s" % name)
        if "POSITION" in attributes:
            position_accessors.add(attributes["POSITION"])
            position_count = gltf["accessors"][attributes["POSITION"]]["count"]
            for name, index in attributes.items():
                if gltf["accessors"][index]["count"] != position_count:
                    problems.append("attribute count mismatch %s" % name)
        if "indices" not in primitive:
            problems.append("missing indices")
            continue
        index_acc = gltf["accessors"][primitive["indices"]]
        if index_acc["count"] % 3:
            problems.append("index count not triangles")
        triangle_total += index_acc["count"] // 3
        indices, _ = accessor_values(gltf, blob, primitive["indices"])
        if indices:
            if max(indices) >= gltf["accessors"][attributes["POSITION"]]["count"]:
                problems.append("face index out of range")
            used_indices_by_position.setdefault(attributes["POSITION"], set()).update(indices)
        if "material" in primitive:
            material_index = primitive["material"]
            if not (0 <= material_index < len(materials)):
                problems.append("material index out of range")
            material_used.add(material_index)
        elif materials:
            problems.append("primitive has no material while materials exist")
    if len(position_accessors) != stats.get("exported_mesh_blocks"):
        problems.append("position accessors %d != mesh blocks %d"
                        % (len(position_accessors), stats.get("exported_mesh_blocks", -1)))
    position_total = 0
    global_min = [float("inf")] * 3
    global_max = [float("-inf")] * 3
    used_global_min = [float("inf")] * 3
    used_global_max = [float("-inf")] * 3
    used_total = 0
    unused_total = 0
    for index in sorted(position_accessors):
        values, _ = accessor_values(gltf, blob, index)
        position_total += len(values)
        used_set = used_indices_by_position.get(index, set())
        used_total += len(used_set)
        unused_total += len(values) - len(used_set)
        acc = gltf["accessors"][index]
        if "min" not in acc or "max" not in acc:
            problems.append("position accessor without min/max")
            continue
        mins = [min(v[axis] for v in values) for axis in range(3)]
        maxs = [max(v[axis] for v in values) for axis in range(3)]
        if any(abs(mins[axis] - acc["min"][axis]) > 1e-6 for axis in range(3)):
            problems.append("position min mismatch")
        if any(abs(maxs[axis] - acc["max"][axis]) > 1e-6 for axis in range(3)):
            problems.append("position max mismatch")
        for axis in range(3):
            if mins[axis] < global_min[axis]:
                global_min[axis] = mins[axis]
            if maxs[axis] > global_max[axis]:
                global_max[axis] = maxs[axis]
        for used_index in used_set:
            point = values[used_index]
            for axis in range(3):
                if point[axis] < used_global_min[axis]:
                    used_global_min[axis] = point[axis]
                if point[axis] > used_global_max[axis]:
                    used_global_max[axis] = point[axis]
    if position_total != record["vertices"]:
        problems.append("positions %d != %d" % (position_total, record["vertices"]))
    if triangle_total != record["faces"]:
        problems.append("triangles %d != %d" % (triangle_total, record["faces"]))
    if stats.get("bounds_gltf") is not None:
        stored = stats["bounds_gltf"]
        for axis in range(3):
            if abs(global_min[axis] - stored["min"][axis]) > 1e-6:
                problems.append("global min mismatch")
            if abs(global_max[axis] - stored["max"][axis]) > 1e-6:
                problems.append("global max mismatch")
    if stats.get("bounds_gltf_used") is not None:
        stored_used = stats["bounds_gltf_used"]
        for axis in range(3):
            if abs(used_global_min[axis] - stored_used["min"][axis]) > 1e-6:
                problems.append("used global min mismatch")
            if abs(used_global_max[axis] - stored_used["max"][axis]) > 1e-6:
                problems.append("used global max mismatch")
    if stats.get("used_vertices") != used_total:
        problems.append("used vertices %s != %d" % (stats.get("used_vertices"), used_total))
    if stats.get("unused_vertices") != unused_total:
        problems.append("unused vertices %s != %d" % (stats.get("unused_vertices"), unused_total))

    if record["object_types"].get("bone"):
        join_accessors = set()
        weight_accessors = set()
        for primitive in primitives:
            attributes = primitive.get("attributes", {})
            if "JOINTS_0" in attributes:
                join_accessors.add(attributes["JOINTS_0"])
            if "WEIGHTS_0" in attributes:
                weight_accessors.add(attributes["WEIGHTS_0"])
        if len(join_accessors) != len(weight_accessors) or not join_accessors:
            problems.append("joint/weight accessor set mismatch")
        for index in sorted(join_accessors):
            joints, _ = accessor_values(gltf, blob, index)
            for values in joints:
                for value in values:
                    if value >= len(joint_names):
                        problems.append("joint index out of range")
                        break
                else:
                    continue
                break
        unweighted = 0
        for index in sorted(weight_accessors):
            weights, _ = accessor_values(gltf, blob, index)
            for values in weights:
                total = sum(values)
                if any(value < -1e-6 for value in values):
                    problems.append("negative weight")
                    break
                if abs(total) <= 1e-6:
                    unweighted += 1
                elif abs(total - 1.0) > 1e-4:
                    problems.append("weight sum %r" % total)
                    break
        if unweighted != stats.get("unweighted_vertices"):
            problems.append("unweighted %d != %d" % (unweighted, stats.get("unweighted_vertices")))
    return problems, {
        "position_total": position_total,
        "triangle_total": triangle_total,
        "bounds": {"min": global_min, "max": global_max},
        "materials_used": sorted(material_used),
        "joint_names": joint_names,
        "source_material_names": source_material_names,
    }


# ------------------------------------------------------------------------------------ conversion

def _json_bytes(gltf):
    return json.dumps(gltf, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def convert_record(record, source_name=None):
    """Convert one non-empty MOD.  Returns (conversion_row, gltf_bytes, bin_bytes)."""
    if source_name is None:
        source_name = asset_name(record)
    path = payload_path(record)
    parsed_a = parse_mod(path)
    parsed_b = parse_mod(path)
    gltf_a, blob_a, stats_a = build_model(parsed_a, source_name)
    gltf_b, blob_b, stats_b = build_model(parsed_b, source_name)
    json_a = _json_bytes(gltf_a)
    json_b = _json_bytes(gltf_b)
    deterministic = (json_a == json_b and blob_a == blob_b and stats_a == stats_b)
    if not deterministic:
        raise ModelError("two builds differ")
    if [m["name"] for m in parsed_a["materials"]] != record.get("material_names", []):
        raise ModelError("source material names differ from ledger")
    if [m["index"] for m in parsed_a["materials"]] is None:
        raise ModelError("material index missing")
    problems, info = verify_gltf(gltf_a, blob_a, record, stats_a["joint_names"], source_name, stats_a)
    if problems:
        raise ModelError("roundtrip: " + "; ".join(problems))
    joint_names_ue = stats_a["joint_names_ue"]
    blocked_reason = (
        "duplicate_bone_names" if len(set(joint_names_ue)) != len(joint_names_ue) else None)
    gltf_path, bin_path = gltf_paths(record)
    os.makedirs(os.path.dirname(gltf_path), exist_ok=True)
    with open(bin_path, "wb") as handle:
        handle.write(blob_a)
    with open(gltf_path, "wb") as handle:
        handle.write(json_a)
    row = {
        "identity": record["identity"],
        "source_sha256": record["sha256"],
        "model_class": model_class(record),
        "status": "ok",
        "object_path": object_path(record),
        "gltf": gltf_relative_path(record),
        "gltf_sha256": sha256_bytes(json_a),
        "bin_sha256": sha256_bytes(blob_a),
        "deterministic": True,
        "vertex_count": info["position_total"],
        "triangle_count": info["triangle_total"],
        "joint_count": len(stats_a["joint_names"]),
        "joint_names": stats_a["joint_names"],
        "joint_names_gltf_sanitized": stats_a["joint_names_gltf_sanitized"],
        "joint_names_ue": joint_names_ue,
        "root_count": stats_a["root_count"],
        "source_bone_count": stats_a["source_bone_count"],
        "synthetic_root_added": stats_a["synthetic_root_added"],
        "synthetic_root_name": stats_a["synthetic_root_name"],
        "blocked_reason": blocked_reason,
        "material_count": stats_a["materials"],
        "source_material_names": stats_a["source_material_names"],
        "source_material_indices": stats_a["source_material_indices"],
        "gltf_material_names": stats_a["gltf_material_names"],
        "material_indices_used": stats_a["material_indices_used"],
        "mesh_blocks": stats_a["mesh_blocks"],
        "exported_mesh_blocks": stats_a["exported_mesh_blocks"],
        "zero_vertex_mesh_blocks": stats_a["zero_vertex_mesh_blocks"],
        "unweighted_vertices": stats_a["unweighted_vertices"],
        "influences_truncated_vertices": stats_a["influences_truncated_vertices"],
        "influences_dropped": stats_a["influences_dropped"],
        "weights_normalized_vertices": stats_a["weights_normalized_vertices"],
        "normals_rebuilt_mesh_blocks": stats_a["normals_rebuilt_mesh_blocks"],
        "nonfinite_positions": stats_a["nonfinite_positions"],
        "nonfinite_normals": stats_a["nonfinite_normals"],
        "nonfinite_uvs": stats_a["nonfinite_uvs"],
        "centre_cm": stats_a["centre_cm"],
        "bounds_gltf": stats_a["bounds_gltf"],
        "bounds_gltf_used": stats_a["bounds_gltf_used"],
        "used_vertices": stats_a["used_vertices"],
        "unused_vertices": stats_a["unused_vertices"],
        "version": parsed_a["version"],
    }
    return row, json_a, blob_a
