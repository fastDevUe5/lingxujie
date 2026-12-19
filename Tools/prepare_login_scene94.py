"""LXJ-551: land the fixed CN2025 client's map 94 (title/login scene) data into the project.

Sources (read-only, fixed client payloads under the research area):

    extracted/Map/94.map           GX_MAP text (CP949): STATIC_MODEL 94.stm, HEIGHT_FIELD NA,
                                   BOX_MIN/BOX_MAX, 6 GX_OBJECT rows (all login_mang.chr),
                                   0 GX_LIGHT, 0 GX_TRIGGER, 0 GX_ZONE
    extracted/Map/94.stm           version 1, 2 material slots (login_bg.tga, login_ch.tif),
                                   2 candidate plane nodes Plane02 / Plane01
    extracted/Map/94.lm            empty (0 bytes)
    extracted/Map/94.vcl           32 bytes raw (all 0xff; hash only)
    extracted/Map/login_bgall.mod  camera + camera_target (both named Camera01) + 2 mesh planes
                                   (Plane02 login_bg, Plane01 login_ch via the reversed dwMtlIndex)
    extracted/Map/login_mang.chr   1 model login_mang.MOD + 1 motion login_mang.ANM
    extracted/Map/login_mang.mod   10 bones + mesh 'c' (158 vertices, 208 triangles), login_mang.tif
    extracted/Map/login_mang.anm   frames 1..79 @30 fps, 6 bones with 79 rotation keys
    extracted/Map/login_bg.dds     DXT1 1024x1024, 9 mips
    extracted/Map/login_ch.tif     1024x1024 RGBA8 (real alpha: 805664 zero / 127183 semi / 115729 full)
    extracted/Map/login_mang.tif   256x256 RGBA8 (alpha 0/255 only: 4897 zero / 60639 full)

Existing project textures checked read-only (headers only):

    Assets/Moxiang/textures_png/login_bg.png    1024x1024 color type 6 (RGBA)
    Assets/Moxiang/textures_png/login_ch.png    1024x1024 color type 2 (RGB; alpha dropped)
    Assets/Moxiang/textures_png/login_mang.png  256x256 color type 2 (RGB; alpha dropped)

Outputs (text, tracked):

    Assets/Map/scene94/94.map.decoded.txt    decoded CP949 text (UTF-8, LF)
    Assets/Map/scene94/94_scene_layout.json  hashes + map/stm/bg_mod/placement/texture facts + open questions

No C++/level/content/editor changes: this is the data side for a later scene-build card. The camera
NODE_TM, the five zero-transform login_mang rows, the reversed dwMtlIndex rule and the transform
conventions are recorded raw and listed under open_questions; they are not claimed as verified.

    py Tools/prepare_login_scene94.py
    py Tools/prepare_login_scene94.py --check
    # -> LOGIN_SCENE94_PREPARE: PASS (94.map 6 objects (1 placed + 5 zero-transform), 94.stm 2 materials / 2 plane nodes, login_bgall.mod 2 meshes 8v 4tri + camera/camera_target, login_mang.mod 158v 208tri 10 bones / anm 79 frames @30fps, no height_field)
"""

import collections
import hashlib
import json
import math
import os
import struct
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDY = os.environ.get("MOXIANG_STUDY") or r"C:\Users\tk\Desktop\moxiang-study"
MAP_DIR = os.path.join(STUDY, "extracted", "Map")
TOOLS = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(PROJECT, "Assets", "Map", "scene94")
TXT_OUT = os.path.join(OUT_DIR, "94.map.decoded.txt")
JSON_OUT = os.path.join(OUT_DIR, "94_scene_layout.json")
PROJECT_TEXTURES = os.path.join(PROJECT, "Assets", "Moxiang", "textures_png")

SOURCE_HASHES = {
    "94.lm": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "94.map": "02b6e8e32d1b55697a55aa8bf31eb418073b285f4bc187a31e7371428368b91c",
    "94.stm": "030f3c1f4bf6b3e0f08a5b4b6fd0fd8a238394aed6f5585885887c92fda9899e",
    "94.vcl": "af9613760f72635fbdb44a5a0a63c39f12af30f950a6ee5c971be188e89c4051",
    "login_bg.dds": "403101f87d52ded482e6c2119650d1218ab0e4e14fbf9f73b43e746ff5729a5d",
    "login_bgall.mod": "f32b81941e5c0c756cf7bdec55acd430df798ec17b70a79bf93e46f9293f7166",
    "login_ch.tif": "74e591cd39768946e99813ba68c681f8e4a0316fca9cb5d709cae7b68c24205e",
    "login_mang.anm": "14e8d29091e8342a28f87f5781deef40d5ac12eb0686f933b55911c7d5dbe998",
    "login_mang.chr": "e4b2c659f213fa61b7050e9136b0401f04527b127c3dbf1942552ff36ed052c2",
    "login_mang.mod": "63f330e27fa868bae37c5d303478743a782763b10d7fc8eb06ed3372b89db46b",
    "login_mang.tif": "48d7f58675fc2cfa468e9501bde7dec37e265072a997c41caa63835c3a2a8ffd",
}


def sha256_file(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def read_source(name):
    path = os.path.join(MAP_DIR, name)
    if not os.path.isfile(path):
        raise SystemExit("missing fixed-client source %s" % path)
    actual = sha256_file(path)
    if actual != SOURCE_HASHES[name]:
        raise SystemExit("%s sha256 %s != %s" % (name, actual, SOURCE_HASHES[name]))
    return open(path, "rb").read()


def rounded(values, digits=4):
    return [round(value, digits) for value in values]


def bounds_of(points, digits=4, axes=3):
    return {
        "min": [round(min(p[axis] for p in points), digits) for axis in range(axes)],
        "max": [round(max(p[axis] for p in points), digits) for axis in range(axes)],
    }


def scan_mod_objects(data):
    """Walk the MOD block stream: 2 material blocks then object blocks with raw NODE_TM/name."""
    header = struct.unpack_from("<7I", data, 0)
    version, object_num, material_num, max_mesh, max_light, max_camera, max_bone = header
    offset = 28
    records = []
    while offset + 8 <= len(data):
        marker, size = struct.unpack_from("<2I", data, offset)
        payload = offset + 8
        if marker == 0x00F00000:
            records.append({"kind": "material", "marker": "0x00f00000", "size": size})
        else:
            index = struct.unpack_from("<I", data, payload)[0]
            node_tm = struct.unpack_from("<13f", data, payload + 4)
            child_count, parent_index = struct.unpack_from("<2I", data, payload + 188)
            raw_name = data[payload + 196:payload + 324]
            name = raw_name.split(b"\x00")[0].decode("gbk", errors="replace")
            tail = size - (324 + 4 * child_count)
            records.append({
                "kind": "object", "marker": "0x%08x" % marker, "size": size,
                "index": index, "name": name, "parent_index": parent_index,
                "child_count": child_count, "tail_bytes": tail,
                "node_tm": rounded(node_tm, 4),
            })
        offset = payload + size
    if offset != len(data):
        raise SystemExit("login_bgall.mod block walk ended at %d of %d" % (offset, len(data)))
    if (object_num, material_num, max_mesh, max_light, max_camera, max_bone) != (4, 2, 2, 0, 1, 0):
        raise SystemExit("unexpected login_bgall.mod header %s" % (header,))
    return version, records


def parse_dds_header(path):
    data = open(path, "rb").read()
    if data[:4] != b"DDS ":
        raise SystemExit("%s is not a DDS file" % path)
    height, width = struct.unpack_from("<2I", data, 12)
    mips = struct.unpack_from("<I", data, 28)[0]
    fourcc = data[84:88]
    return {
        "magic": "DDS ",
        "width": width, "height": height, "mip_count": mips,
        "fourcc": fourcc.decode("ascii", errors="replace"),
        "size": len(data),
    }


def parse_tiff_alpha(path):
    """Minimal IFD0 read for the two uncompressed RGBA8 login textures (width/height/spp/alpha counts)."""
    data = open(path, "rb").read()
    if data[:4] != b"II*\x00":
        raise SystemExit("%s is not a little-endian TIFF" % path)
    ifd = struct.unpack_from("<I", data, 4)[0]
    count = struct.unpack_from("<H", data, ifd)[0]
    tags = {}
    bits = None
    for i in range(count):
        tag, typ, cnt, val = struct.unpack_from("<HHII", data, ifd + 2 + i * 12)
        if tag == 258 and typ == 3 and cnt > 1:
            bits = [struct.unpack_from("<H", data, val + 2 * k)[0] for k in range(cnt)]
        elif typ == 3 and cnt == 1:
            tags[tag] = struct.unpack_from("<H", data, ifd + 2 + i * 12 + 8)[0]
        else:
            tags[tag] = val
    width = tags[256]
    height = tags[257]
    compression = tags.get(259, 1)
    orientation = tags.get(274, 1)
    samples = tags[277]
    offset = tags[273]
    if compression != 1 or samples != 4 or orientation != 1 or bits != [8, 8, 8, 8]:
        raise SystemExit("unexpected TIFF header in %s: compression=%s samples=%s orientation=%s bits=%s"
                         % (path, compression, samples, orientation, bits))
    pixel_bytes = width * height * samples
    raw = data[offset:offset + pixel_bytes]
    if len(raw) != pixel_bytes:
        raise SystemExit("%s pixel data truncated (%d < %d)" % (path, len(raw), pixel_bytes))
    alpha = raw[3::4]
    zero = alpha.count(0)
    full = alpha.count(255)
    distinct = len(set(alpha))
    return {
        "width": width, "height": height, "samples": samples,
        "bits_per_sample": bits, "compression": compression, "orientation": orientation,
        "pixel_offset": offset, "pixel_bytes": pixel_bytes,
        "alpha": {
            "zero": zero, "full": full, "semi": len(alpha) - zero - full,
            "distinct_values": distinct,
        },
    }


def png_header(path):
    if not os.path.isfile(path):
        return {"present": False}
    with open(path, "rb") as handle:
        head = handle.read(33)
    if head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        raise SystemExit("%s is not a PNG with IHDR" % path)
    width, height, depth, color_type, _comp, _filt, _interlace = struct.unpack(">IIBBBBB", head[16:29])
    return {
        "present": True, "width": width, "height": height, "bit_depth": depth,
        "color_type": color_type, "channels": {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(color_type),
        "has_alpha_channel": color_type in (4, 6),
    }


def build():
    # Verify every frozen source first so a changed file cannot be silently half-read.
    for name in SOURCE_HASHES:
        read_source(name)

    if os.path.join(STUDY, "Tools") not in sys.path:
        sys.path.insert(0, os.path.join(STUDY, "Tools"))
    if TOOLS not in sys.path:
        sys.path.insert(0, TOOLS)
    from legacy_maps import parse_map  # noqa: E402 - research read-only parser
    from legacy_scene import parse_stm  # noqa: E402 - research read-only parser
    from model_animation_semantics import parse_anm, parse_mod  # noqa: E402 - research read-only parser
    import export_mod_gltf as mod_export  # noqa: E402 - project MOD parser (pure Python)

    # ---- 94.map -------------------------------------------------------------------------------------
    map_data = read_source("94.map")
    decoded_text = map_data.decode("cp949")
    decoded_text = decoded_text.replace("\r\n", "\n").replace("\r", "\n")
    if not decoded_text.endswith("\n"):
        decoded_text += "\n"
    map_parsed = parse_map(map_data)
    if map_parsed["static_model"] != "94.stm" or map_parsed["height_field_source"] != "NA":
        raise SystemExit("unexpected 94.map STATIC_MODEL/HEIGHT_FIELD: %s / %s"
                         % (map_parsed["static_model"], map_parsed["height_field_source"]))
    if (len(map_parsed["objects"]) != 6 or map_parsed["lights"] or map_parsed["triggers"]
            or map_parsed["zones"]):
        raise SystemExit("unexpected 94.map counts: objects=%d lights=%d triggers=%d zones=%d"
                         % (len(map_parsed["objects"]), len(map_parsed["lights"]),
                            len(map_parsed["triggers"]), len(map_parsed["zones"])))
    object_counts = collections.Counter(entry["source_name"] for entry in map_parsed["objects"])
    if dict(object_counts) != {"login_mang.chr": 6}:
        raise SystemExit("unexpected 94.map object models: %s" % dict(object_counts))
    objects = map_parsed["objects"]
    zero_rows = [row for row in objects
                 if row["scale_3"] == [1.0, 1.0, 1.0] and row["translation_3"] == [0.0, 0.0, 0.0]
                 and row["rotation_4"] == [0.0, 1.0, 0.0, 0.0] and row["flags"] == 0]
    placed_rows = [row for row in objects if row not in zero_rows]
    if len(zero_rows) != 5 or len(placed_rows) != 1:
        raise SystemExit("unexpected login_mang row split: zero=%d placed=%d"
                         % (len(zero_rows), len(placed_rows)))
    placed = placed_rows[0]
    if (placed["scale_3"] != [0.659533, 1.05413, 1.0]
            or placed["translation_3"] != [-497.184357, -222.121735, 2000.515503]
            or placed["rotation_4"] != [0.0, 1.0, 0.0, 1.079999]
            or placed["flags"] != 1000002):
        raise SystemExit("unexpected placed login_mang row: %s" % placed)

    # ---- 94.stm / 94.lm / 94.vcl ---------------------------------------------------------------------
    stm = parse_stm(read_source("94.stm"))
    stm_materials = [{"slot": entry["slot"], "name": entry["name"]} for entry in stm["materials"]]
    if stm["version"] != 1 or stm_materials != [
            {"slot": 0, "name": "login_bg.tga"}, {"slot": 1, "name": "login_ch.tif"}]:
        raise SystemExit("unexpected 94.stm: version=%s materials=%s" % (stm["version"], stm_materials))
    stm_nodes = []
    for node in stm["node_candidates"]:
        stm_nodes.append({
            "name": node["name"], "node_offset": node["node_offset"],
            "position_count": node["word_128_position_count"],
            "uv_count": node["word_132_uv_count"],
            "partition_a": node["word_136_partition_a"],
            "partition_b": node["word_140_partition_b"],
            "normal_count": node["word_144_normal_count"],
            "word_152": node["word_152"],
        })
    if [node["name"] for node in stm_nodes] != ["Plane02", "Plane01"]:
        raise SystemExit("unexpected 94.stm node names: %s" % [n["name"] for n in stm_nodes])
    if any((n["position_count"], n["uv_count"], n["partition_a"], n["partition_b"],
            n["normal_count"]) != (4, 4, 4, 0, 4) for n in stm_nodes):
        raise SystemExit("unexpected 94.stm node counts: %s" % stm_nodes)
    lm_bytes = read_source("94.lm")
    vcl_bytes = read_source("94.vcl")
    if lm_bytes or len(vcl_bytes) != 32 or vcl_bytes != b"\xff" * 32:
        raise SystemExit("unexpected 94.lm/94.vcl: lm=%d vcl=%d" % (len(lm_bytes), len(vcl_bytes)))

    # ---- login_bgall.mod (planes + camera/camera_target) ----------------------------------------------
    bg_path = os.path.join(MAP_DIR, "login_bgall.mod")
    bg_version, bg_records = scan_mod_objects(read_source("login_bgall.mod"))
    bg_objects = [record for record in bg_records if record["kind"] == "object"]
    bg_materials = mod_export.parse_materials(bg_path)
    if [(m["name"], m["diffuse"], m["opacity"]) for m in bg_materials] != [
            ("01 - Default", "login_bg.tga", ""),
            ("03 - Default", "login_ch.tif", "login_ch.tif")]:
        raise SystemExit("unexpected login_bgall.mod materials: %s" % bg_materials)
    if [record["marker"] for record in bg_objects] != [
            "0xf3000000", "0xf2000000", "0xf4000000", "0xf4000000"]:
        raise SystemExit("unexpected login_bgall.mod object markers: %s"
                         % [record["marker"] for record in bg_objects])
    if [record["name"] for record in bg_objects] != ["Camera01", "Camera01", "Plane02", "Plane01"]:
        raise SystemExit("unexpected login_bgall.mod names: %s"
                         % [record["name"] for record in bg_objects])
    cameras = []
    for record in bg_objects[:2]:
        tm = record["node_tm"]
        if not (math.isclose(tm[0], 1.5708, abs_tol=1e-3)
                and all(math.isclose(a, b, abs_tol=1e-3) for a, b in
                        zip(tm[1:4], (-8.9345, 0.0, 11.7283)))
                and all(math.isclose(a, b, abs_tol=1e-3) for a, b in
                        zip(tm[4:7], (-1.0, 0.0, 0.0)))
                and all(math.isclose(a, 1.0, abs_tol=1e-3) for a in tm[7:10])):
            raise SystemExit("unexpected camera NODE_TM: %s" % tm)
        cameras.append({
            "kind": "camera_target" if record["marker"] == "0xf3000000" else "camera",
            "marker": record["marker"], "index": record["index"], "name": record["name"],
            "parent_index": record["parent_index"], "tail_bytes": record["tail_bytes"],
            "node_tm": tm,
        })
    bg_meshes = {}
    for mesh in mod_export.parse(bg_path):
        bg_meshes[mesh["name"]] = mesh
    if sorted(bg_meshes) != ["Plane01", "Plane02"]:
        raise SystemExit("unexpected login_bgall.mod meshes: %s" % sorted(bg_meshes))
    bg_mesh_facts = []
    for name in ("Plane02", "Plane01"):
        mesh = bg_meshes[name]
        if mesh["vertex_num"] != 4 or len(mesh["triangles"]) != 2:
            raise SystemExit("unexpected %s mesh counts: v=%d t=%d"
                             % (name, mesh["vertex_num"], len(mesh["triangles"])))
        groups = []
        for group_mtl, tri_start, tri_count in mesh["groups"]:
            resolved = len(bg_materials) - 1 - group_mtl
            material = bg_materials[resolved] if 0 <= resolved < len(bg_materials) else None
            groups.append({
                "dwMtlIndex_raw": group_mtl, "tri_start": tri_start, "triangles": tri_count,
                "resolved_index": resolved,
                "material_name": material["name"] if material else None,
                "diffuse": material["diffuse"] if material else None,
                "opacity": material["opacity"] if material else None,
                "masked": bool(material and material["opacity"]),
            })
        uvs = mesh["uvs"]
        bg_mesh_facts.append({
            "name": name,
            "vertices": mesh["vertex_num"],
            "triangles": len(mesh["triangles"]),
            "bounds_raw": bounds_of(mesh["positions"]),
            "uv_bounds": bounds_of(uvs, 3, axes=2),
            "constant_axis": "z" if all(abs(p[2] - mesh["positions"][0][2]) < 1e-3
                                        for p in mesh["positions"]) else None,
            "normals": [rounded(n, 3) for n in mesh["normals"]],
            "groups": groups,
            "node_tm": rounded(mesh["node_tm"], 4),
        })
    if (bg_mesh_facts[0]["groups"][0]["diffuse"] != "login_bg.tga"
            or bg_mesh_facts[1]["groups"][0]["diffuse"] != "login_ch.tif"
            or bg_mesh_facts[1]["groups"][0]["masked"] is not True):
        raise SystemExit("unexpected login_bgall.mod plane material resolution: %s" % bg_mesh_facts)

    # ---- login_mang.chr / .mod / .anm -----------------------------------------------------------------
    chr_text = read_source("login_mang.chr").decode("cp949")
    chr_lines = [" ".join(line.split()) for line in chr_text.replace("\r\n", "\n").split("\n")
                 if line.strip()]
    if chr_lines != ["*MOD_FILE_NAME login_mang.MOD", "*MOTION_NUM 1", "login_mang.ANM"]:
        raise SystemExit("unexpected login_mang.chr: %s" % chr_lines)
    mang_mod_path = os.path.join(MAP_DIR, "login_mang.mod")
    mang_parsed = parse_mod(read_source("login_mang.mod"))
    mang_materials = mod_export.parse_materials(mang_mod_path)
    if [(m["name"], m["diffuse"], m["opacity"]) for m in mang_materials] != [
            ("11 - Default", "login_mang.tif", "login_mang.tif")]:
        raise SystemExit("unexpected login_mang.mod materials: %s" % mang_materials)
    mang_objects = mod_export.parse(mang_mod_path)
    mang_meshes = [entry for entry in mang_objects if entry["marker"] == mod_export.MESH_MARKER]
    mang_bones = [entry for entry in mang_objects if entry["marker"] == mod_export.BONE_MARKER]
    if len(mang_meshes) != 1 or len(mang_bones) != 10:
        raise SystemExit("unexpected login_mang.mod objects: meshes=%d bones=%d"
                         % (len(mang_meshes), len(mang_bones)))
    mang_mesh = mang_meshes[0]
    if (mang_mesh["name"] != "c" or mang_mesh["vertex_num"] != 158
            or len(mang_mesh["triangles"]) != 208):
        raise SystemExit("unexpected login_mang.mod mesh: %s v=%d t=%d"
                         % (mang_mesh["name"], mang_mesh["vertex_num"], len(mang_mesh["triangles"])))
    mang_research_mesh = [entry for entry in mang_parsed["objects"] if entry["type"] == "mesh"]
    if len(mang_research_mesh) != 1:
        raise SystemExit("login_mang.mod research parse mesh count %d" % len(mang_research_mesh))
    physique_vertex = mang_research_mesh[0]["physique_vertex"]
    physique_bones = mang_research_mesh[0]["physique_bones"]
    if (physique_vertex, physique_bones) != (158, 171):
        raise SystemExit("unexpected login_mang.mod physique counts: %d/%d"
                         % (physique_vertex, physique_bones))
    mang_anm = parse_anm(read_source("login_mang.anm"))
    if (mang_anm["version"], mang_anm["first_frame"], mang_anm["last_frame"],
            mang_anm["frame_speed"], mang_anm["ticks_per_frame"], mang_anm["key_frame_step"],
            mang_anm["object_num"]) != (1, 1, 79, 30, 160, 1, 11):
        raise SystemExit("unexpected login_mang.anm header: %s"
                         % {k: mang_anm[k] for k in ("version", "first_frame", "last_frame",
                                                     "frame_speed", "ticks_per_frame",
                                                     "key_frame_step", "object_num")})
    anm_blocks = [{
        "name": block["name"], "rotation_keys": block["rotation_keys"],
        "position_keys": block["position_keys"], "scale_keys": block["scale_keys"],
        "animated_mesh_keys": block["animated_mesh_keys"],
    } for block in mang_anm["blocks"]]
    animated = sorted(block["name"] for block in anm_blocks if block["rotation_keys"])
    if len(anm_blocks) != 11 or len(animated) != 6 or sum(b["rotation_keys"] for b in anm_blocks) != 474:
        raise SystemExit("unexpected login_mang.anm blocks: %s" % anm_blocks)

    # ---- textures ------------------------------------------------------------------------------------
    bg_tex = parse_dds_header(os.path.join(MAP_DIR, "login_bg.dds"))
    if (bg_tex["width"], bg_tex["height"], bg_tex["mip_count"], bg_tex["fourcc"]) != (1024, 1024, 9, "DXT1"):
        raise SystemExit("unexpected login_bg.dds header: %s" % bg_tex)
    ch_tex = parse_tiff_alpha(os.path.join(MAP_DIR, "login_ch.tif"))
    if (ch_tex["width"], ch_tex["height"], ch_tex["samples"]) != (1024, 1024, 4):
        raise SystemExit("unexpected login_ch.tif header: %s" % ch_tex)
    if ch_tex["alpha"]["zero"] != 805664 or ch_tex["alpha"]["full"] != 115729 \
            or ch_tex["alpha"]["semi"] != 127183:
        raise SystemExit("unexpected login_ch.tif alpha: %s" % ch_tex["alpha"])
    mang_tex = parse_tiff_alpha(os.path.join(MAP_DIR, "login_mang.tif"))
    if (mang_tex["width"], mang_tex["height"], mang_tex["samples"]) != (256, 256, 4):
        raise SystemExit("unexpected login_mang.tif header: %s" % mang_tex)
    if mang_tex["alpha"]["zero"] != 4897 or mang_tex["alpha"]["full"] != 60639 \
            or mang_tex["alpha"]["semi"] != 0:
        raise SystemExit("unexpected login_mang.tif alpha: %s" % mang_tex["alpha"])

    project_pngs = {}
    for name in ("login_bg.png", "login_ch.png", "login_mang.png"):
        info = png_header(os.path.join(PROJECT_TEXTURES, name))
        if not info["present"]:
            raise SystemExit("missing project texture %s" % name)
        project_pngs[name] = info
    if (project_pngs["login_bg.png"]["color_type"] != 6
            or project_pngs["login_ch.png"]["color_type"] != 2
            or project_pngs["login_mang.png"]["color_type"] != 2):
        raise SystemExit("unexpected project login PNG color types: %s" % project_pngs)

    layout = {
        "schema": "lingxujie.scene94.v1",
        "source": {
            "map_dir": "moxiang-study/extracted/Map",
            "sha256": SOURCE_HASHES,
        },
        "map": {
            "sha256": SOURCE_HASHES["94.map"],
            "box_min": map_parsed["box_min"],
            "box_max": map_parsed["box_max"],
            "static_model": map_parsed["static_model"],
            "height_field": map_parsed["height_field"],
            "height_field_source": map_parsed["height_field_source"],
            "declared": {
                "objects": map_parsed["declared_object_count"],
                "lights": map_parsed["declared_light_count"],
                "triggers": map_parsed["declared_trigger_count"],
                "zones": map_parsed["declared_zone_count"],
            },
            "object_counts": dict(sorted(object_counts.items())),
            "objects": objects,
            "object_rows_split": {"zero_transform": 5, "placed": 1},
            "placed_object": placed,
            "lights": map_parsed["lights"],
            "triggers": map_parsed["triggers"],
            "zones": map_parsed["zones"],
            "issues": map_parsed["issues"],
            "transform_note": "rotation_4 recorded raw (axis-angle); runtime semantics unproven",
        },
        "stm": {
            "sha256": SOURCE_HASHES["94.stm"],
            "version": stm["version"],
            "material_count": stm["material_count"],
            "materials": stm_materials,
            "structure_state": stm["structure_state"],
            "semantic_state": stm["semantic_state"],
            "node_candidates": stm_nodes,
            "note": "research parser: fixed header/material table decoded; node stream partial",
        },
        "sidecars": {
            "lm": {"sha256": SOURCE_HASHES["94.lm"], "bytes": len(lm_bytes)},
            "vcl": {"sha256": SOURCE_HASHES["94.vcl"], "bytes": len(vcl_bytes), "all_ff": True},
        },
        "bg_mod": {
            "sha256": SOURCE_HASHES["login_bgall.mod"],
            "version": bg_version,
            "objects": len(bg_objects),
            "meshes": len(bg_mesh_facts),
            "vertices": sum(m["vertices"] for m in bg_mesh_facts),
            "triangles": sum(m["triangles"] for m in bg_mesh_facts),
            "material_count": len(bg_materials),
            "materials": [{"name": m["name"], "diffuse": m["diffuse"], "opacity": m["opacity"],
                           "masked": bool(m["opacity"])} for m in bg_materials],
            "meshes_detail": bg_mesh_facts,
            "cameras": cameras,
            "note": ("dwMtlIndex resolved with the project MOD exporter's reversed-index rule "
                     "(index = material_count - 1 - dwMtlIndex); raw values recorded"),
        },
        "placement_model": {
            "chr": {"sha256": SOURCE_HASHES["login_mang.chr"], "lines": chr_lines},
            "mod": {
                "sha256": SOURCE_HASHES["login_mang.mod"],
                "version": mang_parsed["version"],
                "objects": mang_parsed["object_num"],
                "bones": len(mang_bones),
                "bone_names": sorted(entry["name"] for entry in mang_bones),
                "mesh": {
                    "name": mang_mesh["name"],
                    "vertices": mang_mesh["vertex_num"],
                    "triangles": len(mang_mesh["triangles"]),
                    "groups": [{"dwMtlIndex_raw": g[0], "tri_start": g[1], "triangles": g[2]}
                               for g in mang_mesh["groups"]],
                    "bounds_raw": bounds_of(mang_mesh["positions"]),
                    "node_tm": rounded(mang_mesh["node_tm"], 4),
                },
                "physique_vertices": physique_vertex,
                "physique_bones": physique_bones,
                "materials": [{"name": m["name"], "diffuse": m["diffuse"], "opacity": m["opacity"],
                               "masked": bool(m["opacity"])} for m in mang_materials],
            },
            "anm": {
                "sha256": SOURCE_HASHES["login_mang.anm"],
                "version": mang_anm["version"],
                "first_frame": mang_anm["first_frame"],
                "last_frame": mang_anm["last_frame"],
                "frame_speed": mang_anm["frame_speed"],
                "ticks_per_frame": mang_anm["ticks_per_frame"],
                "key_frame_step": mang_anm["key_frame_step"],
                "object_num": mang_anm["object_num"],
                "blocks": anm_blocks,
                "animated_bones": animated,
                "total_rotation_keys": sum(b["rotation_keys"] for b in anm_blocks),
            },
        },
        "textures": {
            "login_bg.dds": {"sha256": SOURCE_HASHES["login_bg.dds"], **bg_tex},
            "login_ch.tif": {"sha256": SOURCE_HASHES["login_ch.tif"], **ch_tex},
            "login_mang.tif": {"sha256": SOURCE_HASHES["login_mang.tif"], **mang_tex},
            "note": "alpha stats are derived from the raw RGBA8 pixels of the fixed TIFFs",
        },
        "project_textures": {
            "dir": "Assets/Moxiang/textures_png",
            "files": project_pngs,
            "note": ("login_ch.png and login_mang.png are RGB (color type 2): the conversion dropped "
                     "the fixed TIFF alpha; login_bg.png is RGBA (color type 6) while login_bg.dds is DXT1"),
        },
        "open_questions": [
            "camera: login_bgall.mod stores camera (0xf2000000 index 2) and camera_target (0xf3000000 index 3), both named Camera01, with identical raw NODE_TM (angle 1.5708 rad about axis (-1,0,0), translation (-8.9345, 0, 11.7283), scale 1); 94.map has no camera field and whether the client login scene uses this camera is not established by fixed data",
            "login_mang rows: rows 0-4 of 94.map are zero-transform/flags 0 and row 5 is placed (translation_3 [-497.184357,-222.121735,2000.515503], scale_3 [0.659533,1.05413,1.0], rotation_4 axis (0,1,0) angle 1.08, flags 1000002 = 0xf4242); the runtime meaning of the five zero-transform rows is unknown",
            "material binding: Plane02->login_bg.tga (opaque) and Plane01->login_ch.tif (opacity=login_ch.tif) come from the reversed dwMtlIndex rule; not rendered/tested on this map yet",
            "transform semantics: rotation_4 axis-angle and scale_3 ordering follow the map-17/103 export convention (LXJ-544 / L114); not re-tested on map 94",
            "geometry only: 94.map has no GX_LIGHT, GX_TRIGGER or GX_ZONE and no height field (HEIGHT_FIELD NA, 94.lm 0 bytes); lighting/camera/ground are not in the fixed data",
            "textures: login_ch.tif and login_mang.tif carry real alpha in the fixed data (login_ch 127183 semi-transparent px; login_mang 1-bit mask); the scene-build card must preserve it (direct .tif import or re-export RGBA PNG)",
            "login_bg material names login_bg.tga while the extracted payload is login_bg.dds (fixed client texture manager checks DDS before TGA for .tga names; project precedent LXJ-482/483)",
        ],
    }
    json_content = json.dumps(layout, ensure_ascii=False, indent=2) + "\n"
    return decoded_text, json_content, layout


def main(argv):
    check_only = "--check" in argv
    decoded_text, json_content, layout = build()
    problems = []
    if check_only:
        for path, expected in ((TXT_OUT, decoded_text), (JSON_OUT, json_content)):
            if not os.path.isfile(path):
                problems.append("missing %s" % path)
                continue
            actual = open(path, encoding="utf-8", newline="").read()
            if actual.replace("\r\n", "\n") != expected:
                problems.append("%s differs from the recomputed data" % path)
    else:
        os.makedirs(OUT_DIR, exist_ok=True)
        with open(TXT_OUT, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(decoded_text)
        with open(JSON_OUT, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(json_content)
    map_part = layout["map"]
    bg = layout["bg_mod"]
    mang = layout["placement_model"]
    summary = ("94.map %d objects (%d placed + %d zero-transform), 94.stm %d materials / %d plane nodes, "
               "login_bgall.mod %d meshes %dv %dtri + camera/camera_target, login_mang.mod %dv %dtri %d bones "
               "/ anm %d frames @%dfps, %s"
               % (len(map_part["objects"]), map_part["object_rows_split"]["placed"],
                  map_part["object_rows_split"]["zero_transform"], len(layout["stm"]["materials"]),
                  len(layout["stm"]["node_candidates"]), bg["meshes"], bg["vertices"], bg["triangles"],
                  mang["mod"]["mesh"]["vertices"], mang["mod"]["mesh"]["triangles"],
                  mang["mod"]["bones"], mang["anm"]["last_frame"] - mang["anm"]["first_frame"] + 1,
                  mang["anm"]["frame_speed"],
                  "no height_field" if map_part["height_field"] is None else "height_field"))
    if problems:
        for item in problems:
            print("  PROBLEM: %s" % item)
        print("LOGIN_SCENE94_PREPARE: FAIL (%s)" % summary)
        return 1
    print("  objects=%s; lights=%d triggers=%d zones=%d; placed row=%s"
          % (map_part["object_counts"], len(map_part["lights"]), len(map_part["triggers"]),
             len(map_part["zones"]), map_part["placed_object"]["translation_3"]))
    print("  bg_mod: Plane02->%s(masked=%s) Plane01->%s(masked=%s); cameras=%s"
          % (bg["meshes_detail"][0]["groups"][0]["diffuse"],
             bg["meshes_detail"][0]["groups"][0]["masked"],
             bg["meshes_detail"][1]["groups"][0]["diffuse"],
             bg["meshes_detail"][1]["groups"][0]["masked"],
             [c["node_tm"][:10] for c in bg["cameras"][:1]]))
    print("  anm: animated bones=%s; textures: login_ch alpha zero/semi/full=%d/%d/%d, "
          "login_mang alpha zero/full=%d/%d; project png color types=%s"
          % (mang["anm"]["animated_bones"],
             layout["textures"]["login_ch.tif"]["alpha"]["zero"],
             layout["textures"]["login_ch.tif"]["alpha"]["semi"],
             layout["textures"]["login_ch.tif"]["alpha"]["full"],
             layout["textures"]["login_mang.tif"]["alpha"]["zero"],
             layout["textures"]["login_mang.tif"]["alpha"]["full"],
             {k: v["color_type"] for k, v in layout["project_textures"]["files"].items()}))
    print("LOGIN_SCENE94_PREPARE: PASS (%s)" % summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
