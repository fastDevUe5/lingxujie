"""map_rebuild data side: fixed <map>.stm/hfl/vch/vcl/map -> data ledgers + UE-importable glTF.

Map 17 (Lanzhou) is the LXJ-465 baseline and the default; map 19 (Yumen) is LXJ-757 (`--map 19`).
Inputs are the fixed research payloads under `<research>/extracted/Map` plus the research reports
whose SHA-256 values are frozen per map below.  Nothing is read from the missing legacy study
folders (`stm_exact/`, `maps/`, `terrain/`, `tables/`, `resources/`), and no material/texture
identity is claimed: STM material names and HFL texture-table slots are recorded as strings only.

Outputs under `Saved/ReplicaMap/<map>/` (not versioned):
  * ledger.json             summary counts, input hashes and output file hashes
  * objects.jsonl           per STM object record (counts, groups, bbox, offsets)
  * materials.json          the STM material records
  * stm/stm_material_###.gltf   geometry bucketed by STM material slot (glTF 2.0, embedded buffer)
  * terrain.gltf            HFL height field 513x513 samples -> 512x512 cells -> 524,288 triangles
  * hfl.json                HFL header, texture-table entries, tile/cell table
  * map_meta.json / map_objects.jsonl / lights.jsonl / zones.jsonl   decoded <map>.map
  * vcl.bin / vch.bin       raw 4-byte vertex-colour records (0xAARRGGBB, alpha=0xFF)

Coordinate contract for the glTF files: glTF is in METERS (glTF 2.0 units),
glTF = (client X, client height Y, -client Z) * 0.01.  Interchange multiplies glTF units by 100
(GltfUnitConversionMultiplier, InterchangeGltfPrivate.h:24) and maps (x,z,y), so the UE result is
(client X, -client Z, client height) cm, matching the old OBJ pipeline and the research ledger.
STM normals get the same Z negation as STM positions.  UVs are written as stored in the source
(no flip), except every STM material whose name ends in .tif/.TIF: the fixed CN2025 client's
CTextureManager::AddTexture TIF branch flips the image rows at load (SS3DRendererForMuk.dll
0x6400ba70, verified in LXJ-482), so those slots write V = 1-v for the unflipped UE TIF texture.
The client stores
Direct3D left-handed CLOCKWISE front faces (old OBJ pipelines
emitted every face reversed: build_map_obj.py:281-283, build_arch_all_models.py:111-112,
export_mod_gltf.py:463); glTF 2.0 front faces are counter-clockwise, so every STM triangle is
written reversed (a,b,c -> c,b,a) - the same rule as the old OBJ pipeline.  LXJ-468.

Commands:
    py Tools/replica_map_convert.py --verify-inputs            # map 17 (default, LXJ-465)
    py Tools/replica_map_convert.py --convert
    py Tools/replica_map_convert.py --verify
    py Tools/replica_map_convert.py --map 19 --verify-inputs   # map 19 (LXJ-757)
    py Tools/replica_map_convert.py --map 19 --convert
    py Tools/replica_map_convert.py --map 19 --verify
"""

import argparse
import base64
import hashlib
import json
import math
import os
import re
import shutil
import struct
import sys
from array import array
from collections import Counter

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESEARCH_ROOT = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")
DEFAULT_MAP = "17"
MAP_ID = DEFAULT_MAP
OUT_DIR = os.path.join(PROJECT, "Saved", "ReplicaMap", MAP_ID)
# glTF 2.0 positions are metres; the client (and the old OBJ pipeline) uses centimetres.  The
# Interchange glTF importer multiplies mesh positions by GltfUnitConversionMultiplier = 100
# (Engine/Plugins/Interchange/Runtime/Source/Import/Private/Gltf/InterchangeGltfPrivate.h:24,
# InterchangeGltfMesh.cpp:318), so writing cm here would make the imported map 100x too large.
GLTF_METERS_PER_CM = 0.01
# LXJ-482/LXJ-483: fixed client SS3DRendererForMuk.dll CTextureManager::AddTexture loads .tif/.TIF
# through FUN_6400ba70 (0x6400ba70), which flips image rows; the material resolution must therefore
# bind the client's TIF (not a DDS fallback) and the glTF UV must be V = 1 - raw for every STM
# material whose name ends in .tif/.TIF.  The old NO_V_FLIP list (only slots 35/43) missed the other
# TIF slots and is not the client rule.  Non-TIF (TGA/DDS) slots keep the raw UV.

# Frozen inputs per map.
#   "17" = LXJ-465 (Lanzhou), unchanged: 11 inputs incl. the research dispatch manifest pin
#          96bfea43… (the manifest has since moved; see "19").
#   "19" = LXJ-757 (Yumen): the same 5 payloads + 5 reports, and Docs/replica-manifest.json at its
#          current hash 883c4cfb… — the research manifest drifted from the LXJ-465 pin
#          96bfea43… (pre-existing BLK-001 in audit_data, not introduced by LXJ-757); it is a
#          dispatch gate, not a map payload.
MAP_INPUTS = {
    "17": {
        "extracted/Map/17.stm":
            "86b9a29a423b4bbce2a013e20660941014fcafb3fd2ee12d67c853105a383701",
        "extracted/Map/17.hfl":
            "2cd9795b1d85715c1c68461b13347ab720c73793b12a41dc78d3cb07a415e5b8",
        "extracted/Map/17.vch":
            "5c07a8b386b75aa44891183157dbb55e467a9b583ccfdbf94fcb02e52eb9172c",
        "extracted/Map/17.vcl":
            "fe2909b151cb8e9d20f26bd63eca73bb8fb15198fd29a22c88e08cb4769ef282",
        "extracted/Map/17.map":
            "2f2a2ff8f092a9592696e6b906ca02bafc52801c8dff4318e6407c333f66cbfe",
        "Reports/scene-semantics.json":
            "df570fa716638c024296bc08268d33407adbbd1edc92523f925ed7eb7e12e3d4",
        "Reports/scene-semantics-records.jsonl":
            "d4aecf6840beb71d33fae23f997b6a9139e85e4b79f457e2bbd58760c10d980c",
        "Reports/map-transform.json":
            "3adbf962bf29f3a56a656f19880cd28c71e251606b85ddf8b9491fded9f93581",
        "Reports/map-transform-objects.jsonl":
            "3e33f0cb26648291e5dc34fbb37f7328e678bf6dee5a48e3e7a1b1af4ef3097f",
        "Reports/ghidra-scene-semantics.json":
            "dc20bda2082d5fd487fc2250d11e022c6c7bb63e1bbb6db36062c5fbfe7723d8",
        "Docs/replica-manifest.json":
            "96bfea439d824d8282a3c02e31589dc0c439aa708f0b9696b29b5131a39c6a4a",
    },
    "19": {
        "extracted/Map/19.stm":
            "743b3cb168f53521abbb1f5b682c8bd03b429a46f9080b2c072bcccd051b9334",
        "extracted/Map/19.hfl":
            "ae440a0f22faa63d612e0046b645477e54fa5f78ee5d008c1dd6ef3fe536bf28",
        "extracted/Map/19.vch":
            "5073234ec007fb387cc839505c2f0fb54361df1fa9af60b9173b1ec0c30a7d9d",
        "extracted/Map/19.vcl":
            "3a14a024b644c2062762ed570f2561768462ed38c24934da4ee67c8b3815857a",
        "extracted/Map/19.map":
            "f73ae2ba44f09afc97e646313bbb103cb69f9faf328db3877bcbe641f5bf3163",
        "Reports/scene-semantics.json":
            "df570fa716638c024296bc08268d33407adbbd1edc92523f925ed7eb7e12e3d4",
        "Reports/scene-semantics-records.jsonl":
            "d4aecf6840beb71d33fae23f997b6a9139e85e4b79f457e2bbd58760c10d980c",
        "Reports/map-transform.json":
            "3adbf962bf29f3a56a656f19880cd28c71e251606b85ddf8b9491fded9f93581",
        "Reports/map-transform-objects.jsonl":
            "3e33f0cb26648291e5dc34fbb37f7328e678bf6dee5a48e3e7a1b1af4ef3097f",
        "Reports/ghidra-scene-semantics.json":
            "dc20bda2082d5fd487fc2250d11e022c6c7bb63e1bbb6db36062c5fbfe7723d8",
        "Docs/replica-manifest.json":
            "883c4cfb25d84f682a00ce32d8c25912931663c8c99d1d871a4d3646d6bf1e08",
    },
}

# The card's expected counters; the research ledger is checked against the decoded values too.
MAP_EXPECTED_COUNTS = {
    "17": {
        "STM_OBJECTS": 1563, "STM_VERTICES": 89013, "STM_FACES": 64743,
        "STM_MATERIALS": 105, "STM_COLLISION_BYTES": 212708,
        "HFL_SAMPLES_X": 513, "HFL_SAMPLES_Z": 513,
        "HFL_FACES_X": 512, "HFL_FACES_Z": 512,
        "HFL_CELLS": 65536, "HFL_TEXTURES": 70,
        "VCL_COLORS": 89013, "VCH_COLORS": 278784,
        "GX_OBJECTS": 137, "GX_LIGHTS": 17, "GX_TRIGGERS": 0, "GX_ZONES": 32,
        "TERRAIN_TRIANGLES": 524288,
    },
    "19": {
        "STM_OBJECTS": 590, "STM_VERTICES": 60584, "STM_FACES": 58567,
        "STM_MATERIALS": 28, "STM_COLLISION_BYTES": 80380,
        "HFL_SAMPLES_X": 513, "HFL_SAMPLES_Z": 513,
        "HFL_FACES_X": 512, "HFL_FACES_Z": 512,
        "HFL_CELLS": 65536, "HFL_TEXTURES": 39,
        "VCL_COLORS": 60584, "VCH_COLORS": 278784,
        "GX_OBJECTS": 20, "GX_LIGHTS": 0, "GX_TRIGGERS": 0, "GX_ZONES": 0,
        "TERRAIN_TRIANGLES": 524288,
    },
}

# Research repository commit recorded in the ledger for each map (informational label).
MAP_RESEARCH_BASELINE = {"17": "607c9f4", "19": "17779c2"}

# Ledger notes that only apply to one map.
MAP_NOTES = {
    "19": [
        "19.map has no GX_ZONE section; the absent optional section is recorded as 0 zone rows.",
        "Docs/replica-manifest.json is frozen at its current hash 883c4cfb... (the research "
        "manifest drifted from the LXJ-465 pin 96bfea43...; pre-existing BLK-001); it is a "
        "dispatch gate, not a map payload.",
    ],
}

INPUTS = MAP_INPUTS[MAP_ID]
EXPECTED_COUNTS = MAP_EXPECTED_COUNTS[MAP_ID]


def select_map(map_id):
    """Switch the module-level map configuration; the default map 17 keeps LXJ-465 behaviour."""
    global MAP_ID, OUT_DIR, INPUTS, EXPECTED_COUNTS
    if map_id not in MAP_INPUTS:
        raise ConvertError("unsupported map id %r (supported: %s)"
                           % (map_id, ", ".join(sorted(MAP_INPUTS))))
    MAP_ID = map_id
    OUT_DIR = os.path.join(PROJECT, "Saved", "ReplicaMap", MAP_ID)
    INPUTS = MAP_INPUTS[map_id]
    EXPECTED_COUNTS = MAP_EXPECTED_COUNTS[map_id]


class ConvertError(Exception):
    pass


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


def research_path(relative):
    return os.path.join(RESEARCH_ROOT, *relative.replace("/", os.sep).split(os.sep))


def read_input(relative):
    path = research_path(relative)
    if not os.path.isfile(path):
        raise ConvertError("input missing: %s" % path)
    with open(path, "rb") as handle:
        return handle.read()


def verify_inputs(announce=True):
    problems = 0
    for relative, expected in sorted(INPUTS.items()):
        path = research_path(relative)
        if not os.path.isfile(path):
            log("  MISSING: %s" % relative)
            problems += 1
            continue
        actual = sha256_file(path)
        if actual != expected:
            log("  HASH MISMATCH: %s expected %s got %s" % (relative, expected, actual))
            problems += 1
    if announce:
        log("INPUT_HASH_MISMATCH: %d / INPUTS: %s"
            % (problems, "PASS" if problems == 0 else "FAIL"))
    return problems == 0


def _name_at(data, offset, size=128):
    raw = data[offset:offset + size]
    if len(raw) != size:
        raise ConvertError("truncated CP949 name at %d" % offset)
    return raw.split(b"\0", 1)[0].decode("cp949", errors="strict")


def parse_stm(data):
    position = 0
    version = struct.unpack_from("<I", data, position)[0]
    position += 4
    material_count = struct.unpack_from("<I", data, position)[0]
    position += 4
    materials = []
    for array_position in range(material_count):
        start = position
        texture_num, index_field, text_num, diffuse, ambient, specular = struct.unpack_from(
            "<6I", data, start)
        transparency, shine, shine_strength = struct.unpack_from("<3f", data, start + 24)
        name = _name_at(data, start + 36)
        flag = struct.unpack_from("<I", data, start + 164)[0]
        materials.append({
            "array_position": array_position, "index": index_field, "texture_num": texture_num,
            "texture_count": text_num, "name": name, "flag": flag, "transparency": transparency,
            "shine": shine, "shine_strength": shine_strength, "diffuse": diffuse,
            "ambient": ambient, "specular": specular,
        })
        position += 168
    object_count = struct.unpack_from("<I", data, position)[0]
    position += 4
    objects = []
    for number in range(object_count):
        start = position
        index_field = struct.unpack_from("<I", data, position)[0]
        position += 4
        position += 184  # 324-byte base header remainder (opaque here)
        child_count, parent = struct.unpack_from("<2I", data, position)
        position += 8
        name = _name_at(data, position)
        position += 128
        children = list(struct.unpack_from("<%dI" % child_count, data, position)) \
            if child_count else []
        position += child_count * 4
        (max_vertex, vertex_count, original, ext, tex, mtl, face_group_count, flag,
         grid) = struct.unpack_from("<9I", data, position)
        position += 36
        position += 12  # three opaque words after the mesh header (as in research scene_semantics)
        positions = struct.unpack_from("<%df" % (vertex_count * 3), data, position) \
            if vertex_count else ()
        position += vertex_count * 12
        uvs = struct.unpack_from("<%df" % (tex * 2), data, position) if tex else ()
        position += tex * 8
        ext_words = struct.unpack_from("<%dI" % ext, data, position) if ext else ()
        position += ext * 4
        groups = []
        faces = 0
        for _ in range(face_group_count):
            group = struct.unpack_from("<7I", data, position)
            position += 28
            material_slot, second_field, face_count, face_count2, zero_field, tail5, tail6 = group
            index_count = face_count * 3
            indices = struct.unpack_from("<%dH" % index_count, data, position) \
                if index_count else ()
            position += face_count * 6
            tail5_bytes = data[position:position + tail5 * 8]
            position += tail5 * 8
            tail6_bytes = data[position:position + tail6 * 8]
            position += tail6 * 8
            if face_count != face_count2:
                raise ConvertError("object %d group face counts differ" % number)
            if zero_field:
                raise ConvertError("object %d group zero_field is %d" % (number, zero_field))
            if tail5 or tail6:
                raise ConvertError("object %d has non-empty group tail arrays" % number)
            groups.append({
                "material_slot": material_slot, "second_field": second_field,
                "face_count": face_count, "indices": indices,
            })
            faces += face_count
        physique_vertex, physique_bones, _alloc = struct.unpack_from("<3I", data, position)
        position += 12
        if physique_vertex:
            position += physique_vertex * 5 + physique_bones * (44 if version >= 2 else 32)
        normals = None
        normal_mode = "none"
        if (flag & 0xF) == 3:
            planes = struct.unpack_from("<I", data, position)[0]
            position += 12 + planes * 100
            normal_mode = "planes:%d" % planes
        elif (flag & 0xF0) != 0x30:
            normals = struct.unpack_from("<%df" % (vertex_count * 3), data, position) \
                if vertex_count else ()
            position += vertex_count * 12
            normal_mode = "vertex_normals"
        else:
            normal_mode = "billboard_no_normals"
        if position <= start:
            raise ConvertError("STM object %d made no progress" % number)
        if tex != vertex_count:
            raise ConvertError("object %d tex count %d != vertex count %d" % (
                number, tex, vertex_count))
        bbox = None
        if vertex_count:
            xs = positions[0::3]
            ys = positions[1::3]
            zs = positions[2::3]
            bbox = [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)]
        objects.append({
            "object": number, "index": index_field, "name": name, "parent": parent,
            "child_count": child_count, "children": children, "vertex_count": vertex_count,
            "tex_count": tex, "ext_count": ext, "max_vertex": max_vertex,
            "original": original, "mtl": mtl, "flag": flag, "grid": grid,
            "face_group_count": face_group_count, "faces": faces, "groups": groups,
            "positions": positions, "uvs": uvs, "normals": normals, "normal_mode": normal_mode,
            "ext_words": ext_words, "physique_vertices": physique_vertex,
            "physique_bones": physique_bones, "bbox": bbox, "start_offset": start,
        })
    collision_size = struct.unpack_from("<I", data, position)[0]
    position += 4
    collision_offset = position
    collision_hash = sha256_bytes(data[position:position + collision_size])
    position += collision_size
    trailer = data[position:position + 4]
    position += 4
    if trailer != b"\0\0\0\0":
        raise ConvertError("STM trailer is not four zero bytes: %r" % trailer)
    if position != len(data):
        raise ConvertError("STM trailing bytes: %d" % (len(data) - position))
    return {
        "version": version, "materials": materials, "object_count": object_count,
        "objects": objects, "collision_bytes": collision_size,
        "collision_offset": collision_offset,
        "collision_sha256": collision_hash, "size": len(data),
    }


def parse_hfl(data):
    version = struct.unpack_from("<I", data, 0)[0]
    left, top, right, bottom, face_size = struct.unpack_from("<5f", data, 4)
    faces_per_obj, obj_x, obj_z = struct.unpack_from("<3I", data, 24)
    detail_level, reserved0, reserved1, blend_enable = struct.unpack_from("<4B", data, 36)
    index_buffer_lv0 = struct.unpack_from("<I", data, 40)[0]
    tile_texture_num = struct.unpack_from("<I", data, 48)[0]
    yf_num_x, yf_num_z = struct.unpack_from("<2I", data, 56)
    width, height = struct.unpack_from("<2f", data, 64)
    faces_x, faces_z, tri_per_obj, vertices_per_obj = struct.unpack_from("<4I", data, 72)
    faces_per_tile, tile_per_obj_axis = struct.unpack_from("<2I", data, 92)
    tile_num_x, tile_num_z = struct.unpack_from("<2I", data, 100)
    tile_size = struct.unpack_from("<f", data, 108)[0]
    if faces_x != obj_x * faces_per_obj or faces_z != obj_z * faces_per_obj:
        raise ConvertError("HFL face/object grid relation failed")
    if yf_num_x != faces_x + 1 or yf_num_z != faces_z + 1:
        raise ConvertError("HFL height grid relation failed")
    if abs(width - faces_x * face_size) > 1e-3 or abs(height - faces_z * face_size) > 1e-3:
        raise ConvertError("HFL world extent relation failed")
    if tile_num_x != tile_per_obj_axis * obj_x or tile_num_z != tile_per_obj_axis * obj_z:
        raise ConvertError("HFL tile/object relation failed")
    if abs(tile_size - faces_per_tile * face_size) > 1e-3:
        raise ConvertError("HFL tile-size relation failed")
    if faces_per_obj != tile_per_obj_axis * faces_per_tile:
        raise ConvertError("HFL tile decomposition failed")
    height_offset = 112
    height_count = yf_num_x * yf_num_z
    heights = struct.unpack_from("<%df" % height_count, data, height_offset)
    if not all(math.isfinite(value) for value in heights):
        raise ConvertError("HFL height grid has non-finite values")
    position = height_offset + height_count * 4
    texture_count = struct.unpack_from("<I", data, position)[0]
    position += 4
    if texture_count != tile_texture_num:
        raise ConvertError("HFL texture count mismatch")
    textures = []
    for _ in range(texture_count):
        prefix = struct.unpack_from("<H", data, position)[0]
        name = _name_at(data, position + 2)
        textures.append({"prefix": prefix, "name": name})
        position += 130
    cell_w, cell_h = struct.unpack_from("<2I", data, position)
    position += 8
    if (cell_w, cell_h) != (tile_num_x, tile_num_z):
        raise ConvertError("HFL tile dimensions differ from header")
    cell_count = cell_w * cell_h
    cells = struct.unpack_from("<%dH" % cell_count, data, position) if cell_count else ()
    position += cell_count * 2
    if any((value & 0x3FFF) >= texture_count for value in cells):
        raise ConvertError("HFL tile table has out-of-range texture slots")
    directions = Counter((value >> 14) & 0x3 for value in cells)
    return {
        "version": version, "left": left, "top": top, "right": right, "bottom": bottom,
        "face_size": face_size, "faces_per_obj": faces_per_obj, "obj_x": obj_x, "obj_z": obj_z,
        "detail_level": detail_level, "blend_enable": blend_enable,
        "index_buffer_lv0": index_buffer_lv0, "texture_count": texture_count,
        "yf_num_x": yf_num_x, "yf_num_z": yf_num_z, "width": width, "height": height,
        "faces_x": faces_x, "faces_z": faces_z, "tri_per_obj": tri_per_obj,
        "vertices_per_obj": vertices_per_obj, "faces_per_tile": faces_per_tile,
        "tile_per_obj_axis": tile_per_obj_axis, "tile_num_x": tile_num_x,
        "tile_num_z": tile_num_z, "tile_size": tile_size,
        "heights": heights, "textures": textures,
        "cell_width": cell_w, "cell_height": cell_h, "cells": cells,
        "cell_directions": {str(key): value for key, value in sorted(directions.items())},
        "tail_bytes": len(data) - position, "size": len(data),
    }


def parse_colors(data, label):
    if len(data) % 4:
        raise ConvertError("%s length %d is not a multiple of 4" % (label, len(data)))
    records = struct.unpack_from("<%dI" % (len(data) // 4), data, 0)
    return records


def parse_map_text(raw):
    text = raw.decode("cp949", errors="strict")
    sections = {}
    current = None
    header = re.compile(r"^GX_([A-Z_]+)(?:\s+(\d+))?\s*$")
    for line_number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if current is None:
            match = header.match(stripped)
            if match:
                name = match.group(1)
                declared = int(match.group(2)) if match.group(2) is not None else None
                current = {"name": name, "declared": declared, "lines": []}
                sections[name] = current
                continue
            if stripped and stripped not in ("{", "}"):
                raise ConvertError("unexpected MAP line %d: %r" % (line_number, stripped))
        else:
            if stripped == "{":
                continue
            if stripped == "}":
                current = None
                continue
            if stripped:
                current["lines"].append((line_number, stripped))
    if current is not None:
        raise ConvertError("unterminated MAP section %s" % current["name"])
    # GX_ZONE is optional: 19.map has no ZONE section (recorded as 0 zone rows).
    for name in ("METADATA", "MAP", "OBJECT", "LIGHT", "TRIGGER"):
        if name not in sections:
            raise ConvertError("MAP is missing required section GX_%s" % name)
    metadata = {}
    for _, line in sections["METADATA"]["lines"]:
        parts = line.split()
        if parts[0] not in ("BOX_MAX", "BOX_MIN") or len(parts) != 4:
            raise ConvertError("bad GX_METADATA line: %r" % line)
        metadata[parts[0]] = [float(value) for value in parts[1:]]
    map_refs = {}
    for _, line in sections["MAP"]["lines"]:
        parts = line.split()
        if len(parts) != 2:
            raise ConvertError("bad GX_MAP line: %r" % line)
        map_refs[parts[0]] = parts[1]

    def check_declared(name):
        declared = sections[name]["declared"]
        actual = len(sections[name]["lines"])
        if declared is None or declared != actual:
            raise ConvertError("GX_%s declared %r but has %d rows" % (name, declared, actual))

    check_declared("OBJECT")
    check_declared("LIGHT")
    check_declared("TRIGGER")
    if "ZONE" in sections:
        check_declared("ZONE")
    objects = []
    for line_number, line in sections["OBJECT"]["lines"]:
        tokens = line.split()
        if len(tokens) != 13:
            raise ConvertError("GX_OBJECT line %d has %d tokens" % (line_number, len(tokens)))
        objects.append({
            "line": line_number, "source_name": tokens[0], "id": int(tokens[1]),
            "scale_3": [float(value) for value in tokens[2:5]],
            "translation_3": [float(value) for value in tokens[5:8]],
            "rotation_4": [float(value) for value in tokens[8:12]],
            "flags": int(tokens[12]),
        })
    lights = []
    for line_number, line in sections["LIGHT"]["lines"]:
        tokens = line.split()
        if len(tokens) != 6:
            raise ConvertError("GX_LIGHT line %d has %d tokens" % (line_number, len(tokens)))
        lights.append({
            "line": line_number, "argb_hex": tokens[0], "argb": int(tokens[0], 16),
            "position": [float(value) for value in tokens[1:4]],
            "radius": float(tokens[4]), "intensity": float(tokens[5]),
        })
    triggers = [line for _, line in sections["TRIGGER"]["lines"]]
    zones = []
    for line_number, line in (sections["ZONE"]["lines"] if "ZONE" in sections else ()):
        tokens = line.split()
        if len(tokens) != 2:
            raise ConvertError("GX_ZONE line %d has %d tokens" % (line_number, len(tokens)))
        zones.append({"line": line_number, "values": [int(tokens[0]), int(tokens[1])]})
    if triggers:
        raise ConvertError("GX_TRIGGER rows are not expected in map %s: %r" % (MAP_ID, triggers))
    return {
        "metadata": metadata, "map_refs": map_refs, "objects": objects, "lights": lights,
        "zones": zones, "triggers": triggers,
        "declared": {name: sections[name]["declared"] for name in sections},
    }


def decode_all():
    stm = parse_stm(read_input("extracted/Map/%s.stm" % MAP_ID))
    hfl = parse_hfl(read_input("extracted/Map/%s.hfl" % MAP_ID))
    vcl = parse_colors(read_input("extracted/Map/%s.vcl" % MAP_ID), "vcl")
    vch = parse_colors(read_input("extracted/Map/%s.vch" % MAP_ID), "vch")
    map_data = parse_map_text(read_input("extracted/Map/%s.map" % MAP_ID))
    expected_refs = {"STATIC_MODEL": "%s.stm" % MAP_ID, "HEIGHT_FIELD": "%s.hfl" % MAP_ID}
    if map_data["map_refs"] != expected_refs:
        raise ConvertError("GX_MAP refs %r != %r" % (map_data["map_refs"], expected_refs))
    for index, obj in enumerate(stm["objects"]):
        for group in obj["groups"]:
            if not 0 <= group["material_slot"] < len(stm["materials"]):
                raise ConvertError("object %d group material slot %d out of range" % (
                    index, group["material_slot"]))
            for vertex in group["indices"]:
                if vertex >= obj["vertex_count"]:
                    raise ConvertError("object %d face index %d >= vertex count %d" % (
                        index, vertex, obj["vertex_count"]))
    for name, data, expected_alpha in (("vcl", vcl, True), ("vch", vch, True)):
        if any((value >> 24) != 0xFF for value in data):
            raise ConvertError("%s has a record whose alpha byte is not 0xFF" % name)
    offsets = []
    offset = 0
    for obj in stm["objects"]:
        offsets.append(offset)
        obj["global_vertex_offset"] = offset
        offset += obj["vertex_count"]
    if len(vcl) != offset:
        raise ConvertError("VCL records %d != STM vertices %d" % (len(vcl), offset))
    if len(vch) != hfl["obj_x"] * hfl["obj_z"] * hfl["vertices_per_obj"]:
        raise ConvertError("VCH records %d != HFL object vertices %d" % (
            len(vch), hfl["obj_x"] * hfl["obj_z"] * hfl["vertices_per_obj"]))
    return {"stm": stm, "hfl": hfl, "vcl": vcl, "vch": vch, "map": map_data,
            "offsets": offsets}


def compare_research(decoded):
    """Cross-check the independent decode against the research ledgers."""
    problems = []
    with open(research_path("Reports/scene-semantics-records.jsonl"), encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle if line.strip()]

    def research_row(logical_path):
        for row in rows:
            if row.get("logical_path") == logical_path:
                return row
        raise ConvertError("research scene-semantics-records has no row for %s" % logical_path)

    stm_row = research_row("%s.stm" % MAP_ID)
    hfl_row = research_row("%s.hfl" % MAP_ID)
    stm = decoded["stm"]
    hfl = decoded["hfl"]

    def check(label, actual, expected):
        if actual != expected:
            problems.append("%s: ours=%r research=%r" % (label, actual, expected))

    check("stm.object_count", stm["object_count"], stm_row["object_count"])
    check("stm.vertex_count", sum(obj["vertex_count"] for obj in stm["objects"]),
          stm_row["vertex_count"])
    check("stm.faces", sum(obj["faces"] for obj in stm["objects"]), stm_row["faces"])
    check("stm.material_count", len(stm["materials"]), stm_row["material_count"])
    check("stm.collision_bytes", stm["collision_bytes"], stm_row["collision_bytes"])
    check("stm.size", stm["size"], stm_row["size"])
    check("stm.vcl_records", len(decoded["vcl"]), stm_row["vcl_color_records"])
    check("hfl.cell_count", hfl["cell_width"] * hfl["cell_height"], hfl_row["cell_count"])
    check("hfl.cell_directions", hfl["cell_directions"], hfl_row["cell_directions"])
    check("hfl.texture_count", hfl["texture_count"], hfl_row["texture_count"])
    check("hfl.face_size", hfl["face_size"], hfl_row["face_size"])
    check("hfl.faces_x", hfl["faces_x"], hfl_row["faces_x"])
    check("hfl.faces_z", hfl["faces_z"], hfl_row["faces_z"])
    check("hfl.obj_x", hfl["obj_x"], hfl_row["obj_x"])
    check("hfl.obj_z", hfl["obj_z"], hfl_row["obj_z"])
    check("hfl.faces_per_obj", hfl["faces_per_obj"], hfl_row["faces_per_obj"])
    check("hfl.yf_num_x", hfl["yf_num_x"], hfl_row["yf_num_x"])
    check("hfl.yf_num_z", hfl["yf_num_z"], hfl_row["yf_num_z"])
    check("hfl.vch_records", len(decoded["vch"]), hfl_row["vch_color_records"])
    # map transforms
    with open(research_path("Reports/map-transform-objects.jsonl"), encoding="utf-8") as handle:
        transform_rows = [json.loads(line) for line in handle if line.strip()]
    research_objects = [row for row in transform_rows
                        if str(row.get("map", "")).endswith(":%s.map" % MAP_ID)]
    objects = decoded["map"]["objects"]
    check("map.objects", len(objects), len(research_objects))
    if len(objects) == len(research_objects):
        for ours, theirs in zip(objects, research_objects):
            if ours.get("line") != theirs.get("line"):
                problems.append("map line mismatch: ours=%r research=%r" % (
                    ours.get("line"), theirs.get("line")))
            if ours["source_name"] != theirs.get("source_name"):
                problems.append("map name mismatch at line %s: %r != %r" % (
                    ours["line"], ours["source_name"], theirs.get("source_name")))
            if ours["id"] != theirs.get("id"):
                problems.append("map id mismatch at line %s" % ours["line"])
            for key in ("scale_3", "translation_3", "rotation_4"):
                a = ours[key]
                b = theirs.get(key) or []
                if len(a) != len(b) or any(abs(x - y) > 1e-4 for x, y in zip(a, b)):
                    problems.append("map %s mismatch at line %s" % (key, ours["line"]))
    counts = decoded_counts(decoded)
    for key, expected in EXPECTED_COUNTS.items():
        if counts[key] != expected:
            problems.append("count %s: ours=%r expected=%r" % (key, counts[key], expected))
    if problems:
        for problem in problems:
            log("PROBLEM: " + problem)
    return problems


def decoded_counts(decoded):
    stm = decoded["stm"]
    hfl = decoded["hfl"]
    map_data = decoded["map"]
    return {
        "STM_OBJECTS": stm["object_count"],
        "STM_VERTICES": sum(obj["vertex_count"] for obj in stm["objects"]),
        "STM_FACES": sum(obj["faces"] for obj in stm["objects"]),
        "STM_MATERIALS": len(stm["materials"]),
        "STM_COLLISION_BYTES": stm["collision_bytes"],
        "HFL_SAMPLES_X": hfl["yf_num_x"], "HFL_SAMPLES_Z": hfl["yf_num_z"],
        "HFL_FACES_X": hfl["faces_x"], "HFL_FACES_Z": hfl["faces_z"],
        "HFL_CELLS": hfl["cell_width"] * hfl["cell_height"],
        "HFL_TEXTURES": hfl["texture_count"],
        "VCL_COLORS": len(decoded["vcl"]),
        "VCH_COLORS": len(decoded["vch"]),
        "GX_OBJECTS": len(map_data["objects"]),
        "GX_LIGHTS": len(map_data["lights"]),
        "GX_TRIGGERS": len(map_data["triggers"]),
        "GX_ZONES": len(map_data["zones"]),
        "TERRAIN_TRIANGLES": hfl["faces_x"] * hfl["faces_z"] * 2,
    }


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            + "\n").encode("utf-8")


def jsonl_bytes(rows):
    return b"".join(json_bytes(row) for row in rows)


def _aligned(buffer):
    while len(buffer) % 4:
        buffer.append(0)


def build_gltf(positions, normals, uvs, colors, indices, material=None, name="mesh",
               extras=None):
    """Write one glTF 2.0 mesh with an embedded base64 buffer.

    positions/normals/uvs are flat float arrays, colors is a bytearray RGBA (or None),
    indices is a list of triangle vertex indices.
    """
    vertex_count = len(positions) // 3
    buffer = bytearray()
    buffer_views = []
    accessors = []

    def add_view(data, target=None):
        _aligned(buffer)
        offset = len(buffer)
        buffer.extend(data)
        view = {"buffer": 0, "byteOffset": offset, "byteLength": len(data)}
        if target:
            view["target"] = target
        buffer_views.append(view)
        return len(buffer_views) - 1

    pos_array = array("f", positions)
    pos_view = add_view(pos_array.tobytes(), 34962)
    xs, ys, zs = positions[0::3], positions[1::3], positions[2::3]
    accessors.append({
        "bufferView": pos_view, "componentType": 5126, "count": vertex_count, "type": "VEC3",
        "min": [min(xs), min(ys), min(zs)], "max": [max(xs), max(ys), max(zs)],
    })
    attributes = {"POSITION": len(accessors) - 1}
    if normals is not None:
        normal_view = add_view(array("f", normals).tobytes(), 34962)
        accessors.append({"bufferView": normal_view, "componentType": 5126,
                          "count": vertex_count, "type": "VEC3"})
        attributes["NORMAL"] = len(accessors) - 1
    if uvs is not None:
        uv_view = add_view(array("f", uvs).tobytes(), 34962)
        accessors.append({"bufferView": uv_view, "componentType": 5126,
                          "count": vertex_count, "type": "VEC2"})
        attributes["TEXCOORD_0"] = len(accessors) - 1
    if colors is not None:
        if len(colors) != vertex_count * 4:
            raise ConvertError("color byte count %d != %d" % (len(colors), vertex_count * 4))
        color_view = add_view(bytes(colors), 34962)
        accessors.append({"bufferView": color_view, "componentType": 5121, "normalized": True,
                          "count": vertex_count, "type": "VEC4"})
        attributes["COLOR_0"] = len(accessors) - 1
    max_index = max(indices) if indices else 0
    if max_index <= 0xFFFF:
        index_array = array("H", indices)
        index_type = 5123
    else:
        index_array = array("I", indices)
        index_type = 5125
    index_view = add_view(index_array.tobytes(), 34963)
    accessors.append({"bufferView": index_view, "componentType": index_type,
                      "count": len(indices), "type": "SCALAR"})
    primitive = {"attributes": attributes, "indices": len(accessors) - 1, "mode": 4}
    gltf_materials = []
    if material is not None:
        gltf_material = {
            "name": material.get("name") or ("material_%03d" % material.get("slot", 0)),
            "pbrMetallicRoughness": {
                "baseColorFactor": [1.0, 1.0, 1.0, 1.0],
                "metallicFactor": 0.0, "roughnessFactor": 1.0,
            },
        }
        extras_merged = dict(material.get("extras") or {})
        if extras_merged:
            gltf_material["extras"] = extras_merged
        gltf_materials.append(gltf_material)
        primitive["material"] = 0
    gltf = {
        "asset": {"version": "2.0", "generator": "LingXuJie replica_map_convert"},
        "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"name": name, "mesh": 0}],
        "meshes": [{"name": name, "primitives": [primitive]}],
        "accessors": accessors, "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(buffer),
                     "uri": "data:application/octet-stream;base64,"
                            + base64.b64encode(bytes(buffer)).decode("ascii")}],
    }
    if gltf_materials:
        gltf["materials"] = gltf_materials
    if extras:
        gltf["extras"] = extras
    return gltf


def color_bytes(vcl_value):
    red = (vcl_value >> 16) & 0xFF
    green = (vcl_value >> 8) & 0xFF
    blue = vcl_value & 0xFF
    alpha = (vcl_value >> 24) & 0xFF
    return bytes((red, green, blue, alpha))


def build_outputs(decoded):
    stm = decoded["stm"]
    hfl = decoded["hfl"]
    map_data = decoded["map"]
    objects = stm["objects"]
    outputs = {}

    materials_by_index = {material["index"]: material for material in stm["materials"]}
    used_slots = sorted({group["material_slot"] for obj in objects for group in obj["groups"]})
    # LXJ-483: client TIF textures load through the fixed AddTexture TIF branch, whose image loader
    # flips rows (0x6400ba70).  Apply V=1-v to every client .tif material slot, not only the two
    # historical NO_V_FLIP slots.  Derived from the STM material names so the rule stays tied to
    # the fixed payload.
    client_tif_slots = frozenset(
        material["index"] for material in stm["materials"]
        if material["name"].lower().endswith(".tif"))
    bucket_rows = []
    for slot in used_slots:
        material = materials_by_index.get(slot)
        if material is None:
            raise ConvertError("material slot %d has no STM material record" % slot)
        positions = array("f")
        normals = array("f")
        uvs = array("f")
        colors = bytearray()
        indices = []
        all_normals = True
        all_uvs = True
        source_objects = []
        for obj in objects:
            groups = [group for group in obj["groups"] if group["material_slot"] == slot]
            if not groups:
                continue
            base = len(positions) // 3
            raw_positions = obj["positions"]
            for index in range(0, len(raw_positions), 3):
                positions.extend((raw_positions[index] * GLTF_METERS_PER_CM,
                                  raw_positions[index + 1] * GLTF_METERS_PER_CM,
                                  -raw_positions[index + 2] * GLTF_METERS_PER_CM))
            if obj["normals"] is not None:
                raw_normals = obj["normals"]
                for index in range(0, len(raw_normals), 3):
                    normals.extend((raw_normals[index], raw_normals[index + 1],
                                    -raw_normals[index + 2]))
            else:
                all_normals = False
            uv_start = len(uvs)
            uvs.extend(obj["uvs"])
            if slot in client_tif_slots:
                for index in range(uv_start + 1, len(uvs), 2):
                    uvs[index] = 1.0 - uvs[index]
            for local in range(obj["vertex_count"]):
                colors.extend(color_bytes(
                    decoded["vcl"][obj["global_vertex_offset"] + local]))
            for group in groups:
                # LXJ-468: source triangles are clockwise (Direct3D); glTF front faces are CCW,
                # so emit every triangle reversed, exactly like the old OBJ pipeline.  Without
                # this the geometric normal disagreed with the stored vertex normals on 99.9%
                # of vertices and two-sided materials shaded the exterior as a back face (dark).
                source_indices = group["indices"]
                for corner in range(0, len(source_indices), 3):
                    a, b, c = source_indices[corner], source_indices[corner + 1], \
                        source_indices[corner + 2]
                    indices.extend((base + c, base + b, base + a))
            source_objects.append(obj["object"])
        if all_normals is False:
            normals = None
        if not uvs:
            all_uvs = False
        materials_for_gltf = {
            "slot": slot, "name": material["name"],
            "extras": {"material_index": slot, "stm_texture_num": material["texture_num"],
                       "stm_material_index": material["index"],
                       "texture_binding": "recorded only; not resolved"},
        }
        gltf = build_gltf(positions, normals if all_normals else None,
                          uvs if all_uvs else None, colors if colors else None, indices,
                          material=materials_for_gltf,
                          name="stm_material_%03d" % slot,
                          extras={"map": MAP_ID, "material_slot": slot,
                                  "source_objects": source_objects})
        relative = "stm/stm_material_%03d.gltf" % slot
        outputs[relative] = json_bytes(gltf)
        bucket_rows.append({
            "material_slot": slot, "material_name": material["name"],
            "gltf": relative, "objects": len(source_objects),
            "vertices": len(positions) // 3, "triangles": len(indices) // 3,
            "normals": all_normals,
        })

    # terrain: 513x513 shared height samples, 512x512 cells, 524,288 triangles
    yf_x, yf_z = hfl["yf_num_x"], hfl["yf_num_z"]
    faces_x, faces_z = hfl["faces_x"], hfl["faces_z"]
    terrain_positions = array("f")
    for iz in range(yf_z):
        for ix in range(yf_x):
            world_x = hfl["left"] + ix * hfl["face_size"]
            client_z = hfl["top"] + iz * hfl["face_size"]
            height = hfl["heights"][iz * yf_x + ix]
            terrain_positions.extend((world_x * GLTF_METERS_PER_CM, height * GLTF_METERS_PER_CM,
                                      -client_z * GLTF_METERS_PER_CM))
    terrain_indices = array("I")
    for iz in range(faces_z):
        for ix in range(faces_x):
            a = iz * yf_x + ix
            b = a + 1
            c = a + yf_x
            d = c + 1
            terrain_indices.extend((a, b, c, b, d, c))
    terrain = build_gltf(terrain_positions, None, None, None, list(terrain_indices),
                         name="terrain_%s" % MAP_ID,
                         extras={"map": MAP_ID, "source": "%s.hfl" % MAP_ID,
                                 "coordinate_contract":
                                     "gltf meters=(clientX*0.01,height*0.01,-clientZ*0.01); "
                                     "UE after Interchange=(clientX,-clientZ,height) cm",
                                 "color_table": "VCH is kept in vch.bin; this mesh has no COLOR_0"})
    outputs["terrain.gltf"] = json_bytes(terrain)

    hfl_record = {
        "header": {key: hfl[key] for key in (
            "version", "left", "top", "right", "bottom", "face_size", "faces_per_obj",
            "obj_x", "obj_z", "detail_level", "blend_enable", "index_buffer_lv0",
            "texture_count", "yf_num_x", "yf_num_z", "width", "height", "faces_x", "faces_z",
            "tri_per_obj", "vertices_per_obj", "faces_per_tile", "tile_per_obj_axis",
            "tile_num_x", "tile_num_z", "tile_size")},
        "height_samples": len(hfl["heights"]),
        "height_min": min(hfl["heights"]), "height_max": max(hfl["heights"]),
        "textures": hfl["textures"],
        "cells": {"width": hfl["cell_width"], "height": hfl["cell_height"],
                  "count": len(hfl["cells"]),
                  "directions": hfl["cell_directions"],
                  "values": list(hfl["cells"])},
        "tail_bytes": hfl["tail_bytes"], "size": hfl["size"],
        "vertex_color": {"file": "vch.bin", "count": len(decoded["vch"]),
                         "alpha_ff": all((value >> 24) == 0xFF for value in decoded["vch"])},
    }
    outputs["hfl.json"] = json_bytes(hfl_record)

    outputs["materials.json"] = json_bytes({
        "materials": [dict(material, bucket=next(
            (row["gltf"] for row in bucket_rows if row["material_slot"] == material["index"]),
            None)) for material in stm["materials"]],
        "used_slots": used_slots,
    })

    outputs["objects.jsonl"] = jsonl_bytes([{
        "object": obj["object"], "index": obj["index"], "name": obj["name"],
        "parent": obj["parent"], "child_count": obj["child_count"],
        "children": obj["children"], "vertex_count": obj["vertex_count"],
        "face_count": obj["faces"], "flag": obj["flag"],
        "normal_mode": obj["normal_mode"], "physique_vertices": obj["physique_vertices"],
        "physique_bones": obj["physique_bones"], "global_vertex_offset":
        obj["global_vertex_offset"], "bbox": obj["bbox"],
        "groups": [{"material_slot": group["material_slot"],
                    "second_field": group["second_field"],
                    "face_count": group["face_count"]} for group in obj["groups"]],
    } for obj in objects])

    outputs["map_meta.json"] = json_bytes({
        "metadata": map_data["metadata"], "map_refs": map_data["map_refs"],
        "declared": map_data["declared"],
        "trigger_rows": len(map_data["triggers"]),
        "rotation": {"encoding": "axis xyz + fourth angle in radians",
                     "composition": "row-vector S*R*T",
                     "source": "Reports/ghidra-scene-semantics.json"},
        "vertices_are_world_space": "STM vertices are already world coordinates; do not apply GX_OBJECT transforms to STM objects",
    })
    outputs["map_objects.jsonl"] = jsonl_bytes(map_data["objects"])
    outputs["lights.jsonl"] = jsonl_bytes(map_data["lights"])
    outputs["zones.jsonl"] = jsonl_bytes(map_data["zones"])

    outputs["vcl.bin"] = read_input("extracted/Map/%s.vcl" % MAP_ID)
    outputs["vch.bin"] = read_input("extracted/Map/%s.vch" % MAP_ID)
    return outputs, bucket_rows


def _safe_out_dir():
    expected = os.path.join(PROJECT, "Saved", "ReplicaMap", MAP_ID)
    if os.path.abspath(OUT_DIR) != os.path.abspath(expected):
        raise ConvertError("refusing to clean unexpected output directory: %s" % OUT_DIR)
    if not os.path.abspath(OUT_DIR).startswith(os.path.abspath(os.path.join(PROJECT, "Saved"))):
        raise ConvertError("output directory is outside Saved: %s" % OUT_DIR)
    return OUT_DIR


def write_outputs(outputs):
    out_dir = _safe_out_dir()
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    for relative, data in sorted(outputs.items()):
        path = os.path.join(out_dir, *relative.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(data)


def build_ledger(decoded, outputs, bucket_rows):
    counts = decoded_counts(decoded)
    output_hashes = {relative: {"bytes": len(data), "sha256": sha256_bytes(data)}
                     for relative, data in sorted(outputs.items())}
    return {
        "schema_version": 1, "map": MAP_ID,
        "generated_by": "Tools/replica_map_convert.py",
        "research_baseline": MAP_RESEARCH_BASELINE[MAP_ID],
        "inputs": {relative: {"sha256": sha256_file(research_path(relative)),
                              "bytes": os.path.getsize(research_path(relative))}
                   for relative in sorted(INPUTS)},
        "counts": counts, "stm_buckets": bucket_rows,
        "outputs": output_hashes,
        "coordinate_contract": "gltf meters=(clientX*0.01, clientHeight*0.01, -clientZ*0.01); "
                               "UE after Interchange=(clientX, -clientZ, clientHeight) cm; "
        "UV as stored (no flip), except every client .tif/.TIF material slot: V = 1-v "
        "(LXJ-482 fixed CN2025 AddTexture TIF loader flips image rows; LXJ-483 all TIF slots)",
        "notes": [
            "STM vertices are world coordinates; no GX_OBJECT transform is applied to them.",
            "glTF positions are metres (client cm * 0.01); Interchange multiplies glTF by 100 into UE cm.",
            "Materials/textures are recorded, never bound; same-stem DDS candidates are not identity.",
            "VCL is assigned to STM vertices in object/vertex order; VCH is kept raw in vch.bin.",
            "LM/AM2/TTB/BMHM/LFG/OFG/PAL/TST are outside this card and are not consumed.",
        ] + MAP_NOTES.get(MAP_ID, []),
    }


def convert(announce=True):
    if not verify_inputs(announce=announce):
        raise ConvertError("input hash gate failed")
    decoded = decode_all()
    problems = compare_research(decoded)
    if problems:
        raise ConvertError("research ledger mismatch (%d problems)" % len(problems))
    outputs, bucket_rows = build_outputs(decoded)
    write_outputs(outputs)
    ledger = build_ledger(decoded, outputs, bucket_rows)
    ledger_bytes = json_bytes(ledger)
    with open(os.path.join(OUT_DIR, "ledger.json"), "wb") as handle:
        handle.write(ledger_bytes)
    counts = decoded_counts(decoded)
    if announce:
        log("STM_OBJECTS: %d / STM_VERTICES: %d / STM_FACES: %d / STM_MATERIALS: %d / STM_COLLISION_BYTES: %d"
            % (counts["STM_OBJECTS"], counts["STM_VERTICES"], counts["STM_FACES"],
               counts["STM_MATERIALS"], counts["STM_COLLISION_BYTES"]))
        log("HFL_SAMPLES: %dx%d / HFL_FACES: %dx%d / HFL_CELLS: %d / HFL_TEXTURES: %d"
            % (counts["HFL_SAMPLES_X"], counts["HFL_SAMPLES_Z"], counts["HFL_FACES_X"],
               counts["HFL_FACES_Z"], counts["HFL_CELLS"], counts["HFL_TEXTURES"]))
        log("VCL_COLORS: %d / VCH_COLORS: %d" % (counts["VCL_COLORS"], counts["VCH_COLORS"]))
        log("GX_OBJECTS: %d / GX_LIGHTS: %d / GX_TRIGGERS: %d / GX_ZONES: %d"
            % (counts["GX_OBJECTS"], counts["GX_LIGHTS"], counts["GX_TRIGGERS"],
               counts["GX_ZONES"]))
        log("TERRAIN_TRIANGLES: %d" % counts["TERRAIN_TRIANGLES"])
        log("CONVERT: PASS")
    return decoded, outputs, ledger


def snapshot_outputs():
    result = {}
    if not os.path.isdir(OUT_DIR):
        return result
    for root, _dirs, files in os.walk(OUT_DIR):
        for name in files:
            path = os.path.join(root, name)
            relative = os.path.relpath(path, OUT_DIR).replace(os.sep, "/")
            result[relative] = sha256_file(path)
    return result


def read_gltf(path):
    with open(path, encoding="utf-8") as handle:
        gltf = json.load(handle)
    data = gltf["buffers"][0]
    if not data["uri"].startswith("data:application/octet-stream;base64,"):
        raise ConvertError("unexpected buffer uri in %s" % path)
    buffer = base64.b64decode(data["uri"].split(",", 1)[1])
    if len(buffer) != data["byteLength"]:
        raise ConvertError("buffer length mismatch in %s" % path)
    return gltf, buffer


def accessor_values(gltf, buffer, accessor_index, component_format, size):
    accessor = gltf["accessors"][accessor_index]
    view = gltf["bufferViews"][accessor["bufferView"]]
    count = accessor["count"]
    offset = view.get("byteOffset", 0)
    return list(struct.unpack_from("<%d%s" % (count * size, component_format), buffer, offset)), count


def validate_outputs(decoded, bucket_rows):
    out_dir = _safe_out_dir()
    stm = decoded["stm"]
    problems = []
    faces_index_oob = 0
    vertex_color_mismatch = 0
    bbox_out = 0
    total_stm_triangles = 0
    total_bucket_vertices = 0
    winding_agree = 0
    winding_samples = 0
    for row in bucket_rows:
        path = os.path.join(out_dir, *row["gltf"].split("/"))
        gltf, buffer = read_gltf(path)
        primitive = gltf["meshes"][0]["primitives"][0]
        attributes = primitive["attributes"]
        pos_accessor = gltf["accessors"][attributes["POSITION"]]
        vertex_count = pos_accessor["count"]
        if gltf["accessors"][primitive["indices"]]["componentType"] == 5125:
            indices, _count = accessor_values(gltf, buffer, primitive["indices"], "I", 1)
        else:
            indices, _count = accessor_values(gltf, buffer, primitive["indices"], "H", 1)
        # LXJ-468 machine gate: every stored vertex normal must agree with the geometric normal
        # implied by the triangle winding.  Before the reversal this was 0.09% (99.9% opposite).
        if "NORMAL" in attributes:
            positions, _pc = accessor_values(gltf, buffer, attributes["POSITION"], "f", 3)
            normals, _nc = accessor_values(gltf, buffer, attributes["NORMAL"], "f", 3)
            for triangle in range(0, len(indices) - 2, 3):
                a, b, c = indices[triangle], indices[triangle + 1], indices[triangle + 2]
                ax, ay, az = positions[a * 3], positions[a * 3 + 1], positions[a * 3 + 2]
                ux, uy, uz = (positions[b * 3] - ax, positions[b * 3 + 1] - ay,
                              positions[b * 3 + 2] - az)
                vx, vy, vz = (positions[c * 3] - ax, positions[c * 3 + 1] - ay,
                              positions[c * 3 + 2] - az)
                gx, gy, gz = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
                glen = (gx * gx + gy * gy + gz * gz) ** 0.5
                if glen < 1e-12:
                    continue
                gx, gy, gz = gx / glen, gy / glen, gz / glen
                for vertex in (a, b, c):
                    nx, ny, nz = (normals[vertex * 3], normals[vertex * 3 + 1],
                                  normals[vertex * 3 + 2])
                    nlen = (nx * nx + ny * ny + nz * nz) ** 0.5
                    if nlen < 1e-9:
                        continue
                    winding_samples += 1
                    if gx * nx + gy * ny + gz * nz > 0:
                        winding_agree += 1
        faces_index_oob += sum(1 for value in indices if value >= vertex_count)
        total_stm_triangles += len(indices) // 3
        total_bucket_vertices += vertex_count
        if len(indices) % 3:
            problems.append("glTF %s index count is not a multiple of 3" % row["gltf"])
        if "COLOR_0" in attributes:
            color_accessor = gltf["accessors"][attributes["COLOR_0"]]
            if color_accessor["count"] != vertex_count:
                vertex_color_mismatch += 1
        else:
            vertex_color_mismatch += 1
        for key in ("POSITION", "NORMAL", "TEXCOORD_0"):
            if key not in attributes:
                problems.append("glTF %s has no %s" % (row["gltf"], key))
    if total_stm_triangles != decoded_counts(decoded)["STM_FACES"]:
        problems.append("read-back STM triangles %d != %d" % (
            total_stm_triangles, decoded_counts(decoded)["STM_FACES"]))

    terrain_path = os.path.join(out_dir, "terrain.gltf")
    gltf, buffer = read_gltf(terrain_path)
    primitive = gltf["meshes"][0]["primitives"][0]
    pos_accessor = gltf["accessors"][primitive["attributes"]["POSITION"]]
    terrain_indices, _count = accessor_values(gltf, buffer, primitive["indices"], "I", 1)
    faces_index_oob += sum(1 for value in terrain_indices if value >= pos_accessor["count"])
    if len(terrain_indices) // 3 != decoded_counts(decoded)["TERRAIN_TRIANGLES"]:
        problems.append("read-back terrain triangles %d != %d" % (
            len(terrain_indices) // 3, decoded_counts(decoded)["TERRAIN_TRIANGLES"]))

    vcl_path = os.path.join(out_dir, "vcl.bin")
    with open(vcl_path, "rb") as handle:
        vcl_bytes = handle.read()
    vcl_records = struct.unpack_from("<%dI" % (len(vcl_bytes) // 4), vcl_bytes, 0)
    alpha_not_ff = sum(1 for value in vcl_records if (value >> 24) != 0xFF)
    if len(vcl_records) != decoded_counts(decoded)["STM_VERTICES"]:
        vertex_color_mismatch += 1

    box = decoded["map"]["metadata"]
    low = box["BOX_MIN"]
    high = box["BOX_MAX"]
    for obj in stm["objects"]:
        bbox = obj["bbox"]
        if bbox is None:
            continue
        if (bbox[0] < low[0] - 1e-3 or bbox[1] < low[1] - 1e-3 or bbox[2] < low[2] - 1e-3
                or bbox[3] > high[0] + 1e-3 or bbox[4] > high[1] + 1e-3
                or bbox[5] > high[2] + 1e-3):
            bbox_out += 1
            problems.append("object %d bbox %r outside map metadata box" % (obj["object"], bbox))
    return {
        "faces_index_oob": faces_index_oob, "alpha_not_ff": alpha_not_ff,
        "vertex_color_mismatch": vertex_color_mismatch, "bbox_out": bbox_out,
        "problems": problems, "bucket_vertices": total_bucket_vertices,
        "winding_agree": winding_agree, "winding_samples": winding_samples,
    }


def verify():
    before = snapshot_outputs()
    if not before:
        log("PROBLEM: no outputs to verify; run --convert first")
        log("MAP_CONVERT_VERIFY: FAIL")
        return 1
    decoded, outputs, _ledger = convert(announce=False)
    after = snapshot_outputs()
    changed = sum(1 for key in set(before) | set(after)
                  if before.get(key) != after.get(key))
    result = validate_outputs(decoded, _ledger["stm_buckets"])
    for problem in result["problems"]:
        log("PROBLEM: " + problem)
    ledger_sha = sha256_file(os.path.join(OUT_DIR, "ledger.json"))
    log("STM_FACES_INDEX_OOB: %d / VCL_ALPHA_NOT_FF: %d / STM_VERTEX_COLOR_MISMATCH: %d"
        % (result["faces_index_oob"], result["alpha_not_ff"],
           result["vertex_color_mismatch"]))
    winding_share = (result["winding_agree"] / result["winding_samples"]
                     if result["winding_samples"] else 0.0)
    log("STM_WINDING_NORMAL_AGREE: %d/%d (%.2f%%)"
        % (result["winding_agree"], result["winding_samples"], winding_share * 100.0))
    log("OBJECT_BBOX_OUT_OF_WORLD: %d / RERUN_CHANGED: %d / LEDGER_SHA256: %s"
        % (result["bbox_out"], changed, ledger_sha))
    ok = (result["faces_index_oob"] == 0 and result["alpha_not_ff"] == 0
          and result["vertex_color_mismatch"] == 0 and result["bbox_out"] == 0
          and changed == 0 and not result["problems"]
          and result["winding_samples"] > 0 and winding_share >= 0.95)
    log("MAP_CONVERT_VERIFY: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--map", default=DEFAULT_MAP,
                        help="map id to process (default %s; supported: %s)"
                             % (DEFAULT_MAP, ", ".join(sorted(MAP_INPUTS))))
    parser.add_argument("--verify-inputs", action="store_true")
    parser.add_argument("--convert", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    if not (args.verify_inputs or args.convert or args.verify):
        parser.print_help()
        return 2
    try:
        select_map(args.map)
        if args.verify_inputs:
            return 0 if verify_inputs() else 1
        if args.convert:
            convert(announce=True)
            return 0
        return verify()
    except ConvertError as error:
        log("PROBLEM: %s" % error)
        if args.convert:
            log("CONVERT: FAIL")
        elif args.verify:
            log("MAP_CONVERT_VERIFY: FAIL")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
