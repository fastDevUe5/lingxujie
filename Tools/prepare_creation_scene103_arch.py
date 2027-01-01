"""LXJ-568: export the fixed client's map-103 STATIC_MODEL (103.stm) as 20 coloured glTF groups.

Sources (read-only fixed CN2025 payloads under the research area, hashes frozen below):
  * extracted/Map/103.stm    version 1, 20 materials, 361 mesh objects, 47355 vertices / 28803 faces,
                            positions + UVs + normals per object, collision blob, 4-byte zero trailer
  * extracted/Map/103.vcl    189420 bytes = 47355 x 4-byte vertex colour records (0xAARRGGBB, alpha
                             0xFF) in STM object order (measured baked scene lighting; mean RGB 208,198,183;
                             wall01 (154,135,107), wall02 (167,149,122), light00 (191,177,155))
Outputs (text, tracked):
  * Assets/Moxiang/ue_import/creation_scene103_arch/<slug>.gltf  20 single-primitive glTF 2.0 files
        attributes POSITION / NORMAL / TEXCOORD_0 / COLOR_0 (float RGBA), indices UNSIGNED_SHORT
        glTF axes (clientX, clientY height, -clientZ) * 0.01 -> after UE glTF import (x,z,y) the same
        world placement the old OBJ export produced; TEXCOORD_0 = raw STM (u, v) for the measured
        RAW_UV_SLUGS (16 groups: 103_house00, 103_door00, 103_door01, bukkung_01, 103_wall00,
        103_pillar01, 103_pillar00, 58_event_wall01, 103_light00, 103_pillar02, and LXJ-787
        103_floor00, 103_floor01, 103_wall01, 103_wall02, wall_inn_04, store_02) and (u, 1 - v)
        for the 4 flip_v groups (103_daco00, 103_daco01, 54_nanju_water00, sky_creation00);
        COLOR_0 = R/255,G/255,B/255.
        Triangles emitted (i0, i2, i1) reversed as in the 97 exporter.
  * Assets/Map/scene103/103_arch_colors.json  hashes, per-group stats and the color model notes

This is the 97 pipeline of Tools/prepare_select_scene97_arch.py applied to map 103 (LXJ-568 root cause):
the old OBJ export kept geometry but dropped the 103.vcl vertex colours; 103.map has GX_LIGHT 0.
The old 103_arch.json is the count cross-check (20 groups, 47339 used vertices, 28803 triangles).

    py Tools/prepare_creation_scene103_arch.py
    py Tools/prepare_creation_scene103_arch.py --check
    # -> CREATION_SCENE103_ARCH_COLORS_PREPARE: PASS (20 groups 47339v 28803tri; vcl 47355 records;
    #    gltfs 20; matches 103_arch.json)
"""

import base64
import hashlib
import json
import math
import os
import struct
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDY = os.environ.get("MOXIANG_STUDY") or r"C:\Users\tk\Desktop\moxiang-study"
MAP_DIR = os.path.join(STUDY, "extracted", "Map")
OUT_DIR = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "creation_scene103_arch")
MANIFEST_OUT = os.path.join(PROJECT, "Assets", "Map", "scene103", "103_arch_colors.json")
ARCH_JSON = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "103_arch.json")
GENERATOR = "LingXuJie 103 arch color exporter"
# LXJ-569/571/575/576/577/579/580/590: the 97 (u, 1-v) convention is right for 4 of the 20 arch
# groups (103_daco00 / 103_daco01 / sky_creation00 / 54_nanju_water00; daco00 measured: 1-v shows
# the white 酒 flag; raw sampled the green leaf block).  Sixteen groups use raw STM (u, v):
#   * 103_house00 (LXJ-569): raw v samples the grey roof tile, 1-v the orange timber block;
#   * 103_door00 (LXJ-571): raw is the door leaves as stored (diamonds read mis-drawn upside
#     down); flipping v gives the upright 酒 (left) / 店 (right) of the fixed 103_door00.DDS;
#   * 103_door01 (LXJ-571): flipping v gives the upright 天安樓 plaque of the fixed 103_door01.DDS;
#   * bukkung_01 (LXJ-575): the roof-tile atlas (256x512) has grey tiles + round eave caps at the
#     TOP and a green/pink brick band at the BOTTOM.  PIE deproject -> 103.stm ray hits at the
#     "green eave" rows are Object2165 of bukkung_01 (v_stm 0.066..0.11, u tiled -0.55..2.47);
#     1-v sampled v 0.89..0.93 = the bottom band (green/gold "cut-and-paste" look); raw samples
#     the grey tile rows + 瓦当 like reference 01.  (t4_scan.py / t4_scan2.py)
#   * 103_wall00 (LXJ-576): the wall atlas has a green grass band at its top rows.  After bukkung
#     was fixed the remaining green vertical band was hit by rays as wall00 Object2362 with
#     v_stm 0.007..0.05; 1-v sampled v 0.95..0.99 (dark brown bottom) and the screenshot was
#     green (raw sample (33,52,16) ~ shot (49,79,30)); hide-test: moving MX_LZ_103_WALL00 away
#     removed the band while moving the tree away did not (t5_notree / t5_nowall).  raw -> the
#     white plaster wall as in reference 01.  (t5_wall_raw.png)
#   * 103_pillar01 (LXJ-577): the door-side posts / brackets / carved post-heads (114 ray hits).
#     With 1-v the column-head carved ornament was upside down (t7_before_p01.png); raw puts the
#     ornament mark back at the top of the post and the top/bottom trim lines up as in reference
#     01 (t7_after_p01.png).  The owner reported "门的左右两边明显贴图放倒了，还有最上下两块
#     的纹理没对齐" (2026-12-27).
#   * 103_pillar00 (LXJ-579): owner's two Shipping crops showed the left/right gate rails' post
#     caps and rail ends as pale cream/white, plus black holes either side of the 天安樓 plaque.
#     PIE line trace of the cap pixels (after ignoring the login_tree00 collision) lands on
#     MX_LZ_103_PILLAR00; hiding that actor removes both rails and the timber lintel together.
#     Re-reading LXJ-578's own t8_pillar00_raw.png: RAW has wooden rail caps and a continuous
#     timber lintel, while the flip_v "back" shot is the pale-cap + black-hole one.  LXJ-578 had
#     described the two screenshots the wrong way round and marked pillar00 flip_v/verified;
#     raw is the correct orientation.  (t8_pillar00_raw.png vs t8_pillar00_back.png; PIE
#     line-trace Saved/scratch/lxj579/trace_pie_caps.py + hide test)
#   * 58_event_wall01 (LXJ-580): the long thin strip on the far horizon in the L_CharSelect view
#     (world x~18735, z 0..11; screen rows 219..220).  CharSelect PIE deproject -> 103.stm gives 35
#     hits (u 0.02..0.49, v 0.04..0.47; Object4440).  Predicted-vs-PIE error: raw 29.8 vs flip 96.7;
#     on the high-discrimination subset (sep>=25) raw closer 30/30.  Raw samples the light wall rows
#     the screenshot actually shows; flip_v samples the dark atlas rows.  Hide-test: hiding
#     MX_LZ_58_EVENT_WALL01 removes the line (Saved/scratch/lxj580/hide_58_crop.png).
#   * 103_light00 (LXJ-590): owner reported the old UV problem again in the character scenes.
#     Shipping L_CharMake auto-framed camera (~3489.1,-1598.8,126.4 yaw -62.5 pitch -6) ray at
#     sx80..140,sy300..500 hits Object4429 (the big foreground pillar).  With flip_v the pillar
#     samples the dark bottom-right atlas columns (pred 41,34,21 vs shot 51,38,22) while tables
#     sample the orange top-right columns (pred 148,73,24 vs shot 218,137,43).  Fixed client
#     reference 07_charmake_male / 05_char_select shows the opposite: orange wooden pillar and
#     dark wooden tables.  raw STM samples the orange column texels for the pillar (pred 99,32,0)
#     and the dark texels for table21 (pred 13,8,0).  LXJ-580's "flip_v closer to PIE" was
#     circular: PIE was rendering the same flip_v asset.  All other flip_v groups need the same
#     reference-based re-check (registry downgraded to default_unverified).
#   * LXJ-787 (reference-based re-check, all remaining flip_v groups; Saved/scratch/lxj787/
#     predict_arch.py, solve_cam.py): fixed-source 103.stm rays with a camera solved from the
#     2026 baseline capture sample tex*vcl and compare with the reference pixels under all four
#     UV orientations (raw / flip_u / flip_v / flip_u+v).  Six groups match RAW in the references:
#     103_floor00 (select ref05 median |ref-pred| raw 1.0 vs flip_v 26.2; frac<20 0.89 vs 0.41),
#     103_wall01 (ref05 1.7 vs 15.2; charmake ref07 4.2 vs 22.5), 103_wall02 (ref05 2.3 vs 9.6;
#     ref07 0.9 vs 4.2), wall_inn_04 (ref05 5.8 vs 21.5), 103_floor01 (ref07 1.7 vs 23.1, ref08
#     1.7 vs 24.7), store_02 (login ref01 raw 5-6 vs flip 24-85 at the visible box pixels).  With
#     raw + the ref07 camera the reference itself equals tex*vcl (agree ratio 0.998/0.996/1.004),
#     so the old flip_v selection was the dark/cold scene bug (the inn floor showed the wrong half
#     of the texture).  Kept flip_v with reference evidence: 103_daco00 (ref05 1.3 vs 22.0; ref07
#     8.7 vs 50.2; ref01 47.7 vs 133.2), 103_daco01 (ref05 5.0 vs 15.4; ref07 10.8 vs 25.1),
#     sky_creation00 (ref01 top rows flip_v closer 3587 vs 2964 + LXJ-574/575 upright sky).
#     54_nanju_water00 has 0 ray hits in all three reference views (invisible) -> stays flip_v /
#     default_unverified.
# The orientation registry + audit gate is Assets/Map/scene103/103_arch_uv_orientation.json and
# Tools/audit_arch_uv.py (all 20 groups; raw set here must equal the registry).
# Measured by sampling the fixed DDS/PNG and by the rendered editor-viewport glyph correlation
# (Saved/scratch/lxj571_match_glyph3.py).  Trying raw for all others brought back an orange
# lantern row and turned the 酒 flag green, so this is per-texture, not a TIF/TGA format rule.
RAW_UV_SLUGS = {"103_house00", "103_door00", "103_door01", "bukkung_01", "103_wall00", "103_pillar01",
                "103_pillar00", "58_event_wall01", "103_light00", "103_pillar02",
                "103_floor00", "103_floor01", "103_wall01", "103_wall02", "wall_inn_04", "store_02"}
SENTINEL_LIMIT = 1.0e6
SOURCE_HASHES = {
    "103.stm": "44206aa07b1887058344a6cc481348eb3087a53225606c33393e08ef572bd074",
    "103.vcl": "3549ce54e45284d782f6988ede8eee79c5dffe64d447f09750ad3e359768cf4e",
}


def sha256_file(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def read_source(name):
    path = os.path.join(MAP_DIR, name)
    if not os.path.isfile(path):
        raise SystemExit("missing fixed-client source %s" % path)
    data = open(path, "rb").read()
    actual = hashlib.sha256(data).hexdigest()
    if actual != SOURCE_HASHES[name]:
        raise SystemExit("%s sha256 %s != %s" % (name, actual, SOURCE_HASHES[name]))
    return data


def parse_stm(data):
    """Walk 103.stm exactly (same layout as research scene_semantics.parse_stm + normals)."""
    pos = 0
    version, material_count = struct.unpack_from("<2I", data, pos)
    pos += 8
    if version != 1:
        raise ValueError("unexpected STM version %s" % version)
    materials = []
    for _ in range(material_count):
        vals = struct.unpack_from("<6I", data, pos)
        name = data[pos + 36:pos + 36 + 128].split(b"\0", 1)[0].decode("latin1")
        flag = struct.unpack_from("<I", data, pos + 164)[0]
        materials.append({"name": name, "flag": flag, "vals": vals})
        pos += 168
    object_count = struct.unpack_from("<I", data, pos)[0]
    pos += 4
    objects = []
    for _ in range(object_count):
        index = struct.unpack_from("<I", data, pos)[0]
        pos += 4 + 184
        child_count, parent = struct.unpack_from("<2I", data, pos)
        pos += 8
        name = data[pos:pos + 128].split(b"\0", 1)[0].decode("cp949", errors="replace")
        pos += 128
        pos += child_count * 4
        (max_v, vertex_count, original, ext, tex, mtl, face_group_count,
         flag, grid) = struct.unpack_from("<9I", data, pos)
        pos += 48
        positions = [struct.unpack_from("<3f", data, pos + i * 12) for i in range(vertex_count)]
        pos += vertex_count * 12
        uvs = [struct.unpack_from("<2f", data, pos + i * 8) for i in range(tex)] if tex else []
        pos += tex * 8
        pos += ext * 4
        groups = []
        for _ in range(face_group_count):
            g = struct.unpack_from("<7I", data, pos)
            g_mtl, g_index, faces, max_faces, vindex, light1, light2 = g
            pos += 28
            tris = [struct.unpack_from("<3H", data, pos + i * 6) for i in range(faces)]
            pos += faces * 6 + light1 * 8 + light2 * 8
            groups.append({"mtl": g_mtl, "slot": g_index, "tris": tris})
        physique_vertices, physique_bones, _alloc = struct.unpack_from("<3I", data, pos)
        pos += 12
        if physique_vertices:
            pos += physique_vertices * 5 + physique_bones * (44 if version >= 2 else 32)
        if (flag & 0xF) == 3:
            planes = struct.unpack_from("<I", data, pos)[0]
            pos += 12 + planes * 100
        normals = [struct.unpack_from("<3f", data, pos + i * 12) for i in range(vertex_count)]
        pos += vertex_count * 12
        if tex != vertex_count:
            raise ValueError("STM object %s: tex %d != vertex_count %d" % (name, tex, vertex_count))
        objects.append({
            "index": index, "name": name, "parent": parent, "vertex_count": vertex_count,
            "flag": flag, "mtl": mtl, "positions": positions, "uvs": uvs, "groups": groups,
            "normals": normals, "original": original, "ext": ext, "max_v": max_v,
            "grid": grid,
        })
    collision_size = struct.unpack_from("<I", data, pos)[0]
    pos += 4 + collision_size
    trailer = data[pos:pos + 4]
    pos += 4
    if trailer != b"\0\0\0\0" or pos != len(data):
        raise ValueError("STM trailer/EOF mismatch: trailer=%s end=%d len=%d"
                         % (trailer.hex(), pos, len(data)))
    return {"version": version, "materials": materials, "objects": objects,
            "collision_bytes": collision_size}


def parse_vcl(data, objects):
    """Assign the VCL 4-byte records to STM objects in file order (colour-requiring objects)."""
    cursor = 0
    for obj in objects:
        obj["colors"] = None
        if (obj["flag"] & 0xF) == 3 or (obj["flag"] & 0xF0) == 0x30:
            continue
        count = obj["vertex_count"]
        chunk = data[cursor:cursor + count * 4]
        if len(chunk) != count * 4:
            raise ValueError("VCL truncated at object %s" % obj["name"])
        for i in range(count):
            if chunk[i * 4 + 3] != 0xFF:
                raise ValueError("VCL alpha != 0xFF at object %s vertex %d" % (obj["name"], i))
        obj["colors"] = [struct.unpack_from("<I", chunk, i * 4)[0] for i in range(count)]
        cursor += count * 4
    if cursor != len(data):
        raise ValueError("VCL bytes %d != consumed %d" % (len(data), cursor))
    return cursor // 4


def color_channels(word):
    """Fixed SS3DGFunc COLORtoDWORD layout 0xAARRGGBB -> (R, G, B)."""
    return ((word >> 16) & 0xFF, (word >> 8) & 0xFF, word & 0xFF)


def build():
    stm_data = read_source("103.stm")
    vcl_data = read_source("103.vcl")
    stm = parse_stm(stm_data)
    if len(stm["materials"]) != 20 or len(stm["objects"]) != 361:
        raise SystemExit("unexpected 103.stm: materials=%d objects=%d"
                         % (len(stm["materials"]), len(stm["objects"])))
    records = parse_vcl(vcl_data, stm["objects"])
    if records != 47355 or len(vcl_data) != 189420:
        raise SystemExit("unexpected VCL: records=%d bytes=%d" % (records, len(vcl_data)))

    # Group objects by material (each object must use one material in all its face groups).
    by_mtl = {}
    for obj in stm["objects"]:
        mtls = {g["mtl"] for g in obj["groups"]}
        if len(mtls) != 1:
            raise SystemExit("object %s uses several materials %s" % (obj["name"], sorted(mtls)))
        mtl = mtls.pop()
        if obj["colors"] is None:
            raise SystemExit("object %s has no VCL records" % obj["name"])
        by_mtl.setdefault(mtl, []).append(obj)

    gltf_files = {}
    layout_groups = []
    total_vertices = total_triangles = 0
    total_winding_anomalies = 0
    sentinel_dropped = 0
    zero_normal_fixed = 0
    for mtl in sorted(by_mtl):
        material = stm["materials"][mtl]
        stem = os.path.splitext(os.path.basename(material["name"].replace("\\", "/")))[0]
        slug = stem.lower()
        objects = by_mtl[mtl]
        vertex_map = {}
        positions = []
        normals = []
        uvs = []
        colors = []
        indices = []
        triangles = 0
        for obj in objects:
            for group in obj["groups"]:
                for tri in group["tris"]:
                    if max(tri) >= obj["vertex_count"]:
                        raise SystemExit("%s: triangle index out of range" % obj["name"])
                    out = []
                    for vi in tri:
                        pos = obj["positions"][vi]
                        if max(abs(v) for v in pos) > SENTINEL_LIMIT:
                            raise SystemExit("%s: face references sentinel vertex %d" % (obj["name"], vi))
                        key = (id(obj), vi)
                        mapped = vertex_map.get(key)
                        if mapped is None:
                            mapped = len(positions)
                            vertex_map[key] = mapped
                            x, y, z = pos
                            positions.append([x * 0.01, y * 0.01, -z * 0.01])
                            nx, ny, nz = obj["normals"][vi]
                            length = math.sqrt(nx * nx + ny * ny + nz * nz)
                            if length < 1e-6:
                                # LXJ-568: 103 has 18 zero STM normals, 2 of them referenced
                                # (Object2248 v209/v210) and both belong only to degenerate
                                # zero-area faces. Reuse the normal of a valid vertex at the
                                # same position (measured: v209->v106, v210->v110); this keeps
                                # the two triangles and all counts (the arch is unlit anyway).
                                for other_vi, other_pos in enumerate(obj["positions"]):
                                    if other_vi != vi and all(
                                            abs(other_pos[k] - pos[k]) < 1e-4 for k in range(3)):
                                        ox, oy, oz = obj["normals"][other_vi]
                                        other_len = math.sqrt(ox * ox + oy * oy + oz * oz)
                                        if other_len >= 0.5:
                                            nx, ny, nz = ox, oy, oz
                                            length = other_len
                                            break
                                if length < 1e-6:
                                    raise SystemExit("%s vertex %d: zero normal, no coincident valid normal"
                                                     % (obj["name"], vi))
                                zero_normal_fixed += 1
                            elif not (0.5 <= length <= 1.5):
                                raise SystemExit("%s vertex %d: normal length %.4f"
                                                 % (obj["name"], vi, length))
                            normals.append([nx / length, ny / length, -nz / length])
                            u, v = obj["uvs"][vi]
                            if not (math.isfinite(u) and math.isfinite(v) and abs(u) < 100 and abs(v) < 100):
                                raise SystemExit("%s vertex %d: bad uv %r" % (obj["name"], vi, (u, v)))
                            # LXJ-569: 97 convention (u, 1-v) for all but the measured house00
                            # exception, which needs raw STM (u, v) - see RAW_UV_SLUGS.
                            uvs.append([u, v] if slug in RAW_UV_SLUGS else [u, 1.0 - v])
                            r, g, b = color_channels(obj["colors"][vi])
                            colors.append([r / 255.0, g / 255.0, b / 255.0, 1.0])
                        out.append(mapped)
                    # STM triangles are CW in the client's left-handed space; the Z mirror puts
                    # them CCW in glTF after this reversal (matches export_mod_gltf's flip).
                    indices.extend((out[0], out[2], out[1]))
                    triangles += 1
        # winding self-check against the exported vertex normals
        anomalies = 0
        for i in range(0, len(indices), 3):
            a, b, c = (positions[indices[i + k]] for k in range(3))
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            dot = 0.0
            for k in range(3):
                n = normals[indices[i + k]]
                dot += nx * n[0] + ny * n[1] + nz * n[2]
            if dot <= 0.0:
                anomalies += 1
        total_winding_anomalies += anomalies
        # pack buffers
        binary = bytearray()
        buffer_views = []
        accessors = []

        def add_view(raw, target=None):
            while len(binary) % 4:
                binary.append(0)
            view = {"buffer": 0, "byteOffset": len(binary), "byteLength": len(raw)}
            if target is not None:
                view["target"] = target
            binary.extend(raw)
            buffer_views.append(view)
            return len(buffer_views) - 1

        def add_accessor(view, component_type, count, kind, extra=None):
            accessor = {"bufferView": view, "componentType": component_type,
                        "count": count, "type": kind}
            if extra:
                accessor.update(extra)
            accessors.append(accessor)
            return len(accessors) - 1

        pos_acc = add_accessor(add_view(b"".join(struct.pack("<3f", *p) for p in positions), 34962),
                               5126, len(positions), "VEC3",
                               {"min": [min(p[i] for p in positions) for i in range(3)],
                                "max": [max(p[i] for p in positions) for i in range(3)]})
        nrm_acc = add_accessor(add_view(b"".join(struct.pack("<3f", *n) for n in normals), 34962),
                               5126, len(normals), "VEC3")
        uv_acc = add_accessor(add_view(b"".join(struct.pack("<2f", *t) for t in uvs), 34962),
                              5126, len(uvs), "VEC2")
        col_acc = add_accessor(add_view(b"".join(struct.pack("<4f", *c) for c in colors), 34962),
                               5126, len(colors), "VEC4")
        idx_acc = add_accessor(
            add_view(b"".join(struct.pack("<H", i) for i in indices), 34963),
            5123, len(indices), "SCALAR")
        gltf = {
            "asset": {"version": "2.0", "generator": GENERATOR},
            "scene": 0,
            "scenes": [{"nodes": [0]}],
            "nodes": [{"name": slug, "mesh": 0}],
            "meshes": [{"name": slug, "primitives": [{
                "attributes": {"POSITION": pos_acc, "NORMAL": nrm_acc,
                               "TEXCOORD_0": uv_acc, "COLOR_0": col_acc},
                "indices": idx_acc, "material": 0}]}],
            "materials": [{"name": stem}],
            "bufferViews": buffer_views,
            "accessors": accessors,
            "buffers": [{"byteLength": len(binary),
                         "uri": "data:application/octet-stream;base64,"
                                + base64.b64encode(bytes(binary)).decode("ascii")}],
        }
        encoded = json.dumps(gltf, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode("utf-8")
        gltf_files[slug] = encoded
        raw_colors = [((int(round(c[0] * 255)) << 16) | (int(round(c[1] * 255)) << 8)
                       | int(round(c[2] * 255))) for c in colors]
        chans = [color_channels(word) for word in raw_colors]
        layout_groups.append({
            "slug": slug,
            "texture": stem,
            "gltf": "Assets/Moxiang/ue_import/creation_scene103_arch/%s.gltf" % slug,
            "gltf_sha256": hashlib.sha256(encoded).hexdigest(),
            "gltf_bytes": len(encoded),
            "objects": [obj["name"] for obj in objects],
            "vertices": len(positions),
            "triangles": triangles,
            "vcl_records": sum(obj["vertex_count"] for obj in objects),
            "color_min": [min(c[i] for c in chans) for i in range(3)],
            "color_max": [max(c[i] for c in chans) for i in range(3)],
            "color_mean": [round(sum(c[i] for c in chans) / len(chans), 2) for i in range(3)],
            "winding_anomalies": anomalies,
            "bounds_gltf_m": [
                [round(min(p[i] for p in positions), 4) for i in range(3)],
                [round(max(p[i] for p in positions), 4) for i in range(3)],
            ],
            "used_vertex_indices": len(vertex_map),
        })
        total_vertices += len(positions)
        total_triangles += triangles
        sentinel_dropped += sum(1 for obj in objects for p in obj["positions"]
                                if max(abs(v) for v in p) > SENTINEL_LIMIT)

    if total_vertices != 47339 or total_triangles != 28803 or sentinel_dropped != 16 \
            or zero_normal_fixed != 2:
        raise SystemExit("unexpected arch totals: v=%d tri=%d sentinel=%d zero-normals=%d"
                         % (total_vertices, total_triangles, sentinel_dropped, zero_normal_fixed))
    # old project export cross-check (counts only)
    old = json.load(open(ARCH_JSON, encoding="utf-8")).get("groups", [])
    old_by_slug = {g["slug"]: g for g in old}
    if len(old_by_slug) != 20:
        raise SystemExit("103_arch.json groups=%d != 20" % len(old_by_slug))
    if set(old_by_slug) != {g["slug"] for g in layout_groups}:
        raise SystemExit("arch slugs differ from 103_arch.json: %s"
                         % sorted(set(old_by_slug) ^ {g["slug"] for g in layout_groups}))
    declared_vertices = 0
    for group in layout_groups:
        ref = old_by_slug[group["slug"]]
        declared_vertices += ref["vertices"]
        # The old OBJ manifest counted every STM vertex (47,339 incl. vertices no face uses);
        # the glTF keeps only referenced vertices (46,593).  Triangles and texture must match
        # exactly — only the unused vertices are omitted.
        if ref["texture"] != group["texture"] or ref["triangles"] != group["triangles"] \
                or group["vertices"] > ref["vertices"]:
            raise SystemExit("group %s differs from 103_arch.json: %s vs %s"
                             % (group["slug"], (group["texture"], group["vertices"], group["triangles"]),
                                (ref["texture"], ref["vertices"], ref["triangles"])))

    manifest = {
        "schema": "lingxujie.scene103.arch_colors.v1",
        "note": "generated by Tools/prepare_creation_scene103_arch.py from fixed client 103.stm + 103.vcl; "
                "do not hand edit",
        "source": {"sha256": dict(SOURCE_HASHES)},
        "axes": {
            "gltf": "(clientX, clientY height, -clientZ) * 0.01; UE glTF import (x,z,y) with identity "
                    "actor -> UE (clientX, -clientZ, clientY) cm",
            "uv": "LXJ-569/571/575/576/577/579/580/590: 97 convention (u,1-v) for 11 slugs; 103_house00, "
                   "103_door00, 103_door01, bukkung_01, 103_wall00, 103_pillar01, 103_pillar00 and "
                   "58_event_wall01 and 103_light00 are RAW (u,v) - "
                   "the measured per-texture exceptions (house00 raw -> grey roof tile, 1-v -> "
                   "orange timber block; door00 raw -> upright 酒/店, 1-v -> upside-down glyphs; "
                   "door01 raw -> upright 天安樓, 1-v -> upside-down; bukkung_01 raw -> grey roof "
                   "tiles + round eave caps, 1-v -> bottom green/pink brick band; wall00 raw -> "
                   "white plaster wall, 1-v -> green grass band/dark bottom; pillar01 raw -> post-head "
                   "ornament at the top, 1-v upside down; pillar00 raw -> wooden rail caps and timber "
                   "lintel, 1-v -> pale caps + black holes; 58_event_wall01 raw -> light wall rows "
                   "at the horizon line, 1-v -> dark atlas rows; daco00 1-v -> white 酒 flag, raw -> green "
                   "leaf block; 103_light00 raw -> orange wooden pillar/dark table texels matching "
                   "reference 05/07, 1-v swapped the atlas halves). Full 20-group table: "
                   "Assets/Map/scene103/103_arch_uv_orientation.json",
            "winding": "triangles emitted (i0, i2, i1) -> CCW in glTF / agrees with exported normals",
        },
        "colors": {
            "record": "4-byte little-endian DWORD 0xAARRGGBB (alpha 0xFF), per STM object in file "
                      "order for objects with (flag & 0xF) != 3 and (flag & 0xF0) != 0x30",
            "records": records,
            "gltf_color0": "(R/255, G/255, B/255, 1) raw VCL bytes as a linear light intensity",
            "meaning": "measured baked scene lighting (bright warm near the fire rows, falls off "
                       "with distance to fire/star rows); the exact engine render equation is not "
                       "proven and the UE material gain is an inferred parameter (LXJ-535)",
        },
        "groups": layout_groups,
        "totals": {
            "groups": len(layout_groups), "vertices": total_vertices,
            "triangles": total_triangles, "vcl_records": records,
            "sentinel_vertices_dropped": sentinel_dropped,
            "old_obj_declared_vertices": declared_vertices,
            "unreferenced_vertices_omitted": declared_vertices - total_vertices,
            "zero_normals_filled_from_coincident_vertex": zero_normal_fixed,
            "winding_anomalies": total_winding_anomalies,
        },
    }
    manifest_text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    return gltf_files, manifest_text, manifest


def main(argv):
    check_only = "--check" in argv
    gltf_files, manifest_text, manifest = build()
    expected = [(os.path.join(OUT_DIR, slug + ".gltf"), data) for slug, data in gltf_files.items()]
    expected.append((MANIFEST_OUT, manifest_text.encode("utf-8")))
    problems = []
    if check_only:
        for path, data in expected:
            if not os.path.isfile(path):
                problems.append("missing %s" % path)
            elif open(path, "rb").read() != data:
                problems.append("%s differs from the recomputed data" % path)
    else:
        os.makedirs(OUT_DIR, exist_ok=True)
        os.makedirs(os.path.dirname(MANIFEST_OUT), exist_ok=True)
        for path, data in expected:
            with open(path, "wb") as handle:
                handle.write(data)
    totals = manifest["totals"]
    summary = ("%d groups %dv %dtri; vcl %d records; gltfs %d"
               % (totals["groups"], totals["vertices"], totals["triangles"],
                  totals["vcl_records"], len(gltf_files)))
    if problems:
        for item in problems:
            print("  PROBLEM: %s" % item)
        print("CREATION_SCENE103_ARCH_COLORS_PREPARE: FAIL (%s)" % summary)
        return 1
    print("  totals: %s; sentinel dropped %d; winding anomalies %d; manifest %s" % (
        totals, totals["sentinel_vertices_dropped"], totals["winding_anomalies"],
        os.path.basename(MANIFEST_OUT)))
    print("CREATION_SCENE103_ARCH_COLORS_PREPARE: PASS (%s; matches 103_arch.json)" % summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
