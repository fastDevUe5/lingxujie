"""LXJ-552 data side: fixed CN2025 map 94 (login scene) -> import-ready assets + placement plan (pure stdlib).

Inputs (read-only, SHA-256 frozen in prepare_login_scene94.SOURCE_HASHES):
  * moxiang-study/extracted/Map/login_bg.dds     DXT1 1024x1024 (mip 0 decoded to RGBA)
  * moxiang-study/extracted/Map/login_ch.tif     uncompressed RGBA8 1024x1024 (alpha preserved)
  * moxiang-study/extracted/Map/login_mang.tif   uncompressed RGBA8 256x256 (alpha preserved)
  * moxiang-study/extracted/Map/login_bgall.mod  Plane02 (login_bg opaque) / Plane01 (login_ch masked)
                                                 + Camera01 NODE_TM (camera position)
  * moxiang-study/extracted/Map/login_mang.mod   + login_mang.anm  (10 bones, 79 keyed frames @30 fps)
  * moxiang-study/extracted/Map/94.map           (the one placed login_mang row, line 18)

Outputs (not versioned, under Saved/LoginScene94/):
  textures/login_bg.png, login_ch.png, login_mang.png   RGBA PNGs (alpha kept for the two masked ones)
  login_bg.obj, login_ch.obj                            the two quads (v=(x, z, y) -> UE (x,-z,y); raw vt
                                                        because Unreal's OBJ importer flips V)
  gltf/login_mang.gltf                                  skinned mesh + 79-frame animation (props convention:
                                                        gltf=(-clientX/100, H/100, Z/100), uv 1-v,
                                                        rotation q=(-qx,qy,qz,qw))
  plan.json                                             assets, placements, camera, hashes, open questions

Pure Python (no unreal):
    py Tools/prepare_login_scene94_assets.py            # write the outputs
    py Tools/prepare_login_scene94_assets.py --check    # recompute and compare byte for byte
    # -> LOGIN_SCENE94_ASSETS: PASS (...)
"""

import base64
import hashlib
import json
import math
import os
import struct
import sys
import zlib

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import prepare_login_scene94 as layout94  # noqa: E402 - SOURCE_HASHES / MAP_DIR / STUDY

OUT_DIR = os.path.join(PROJECT, "Saved", "LoginScene94")
TEX_DIR = os.path.join(OUT_DIR, "textures")
GLTF_DIR = os.path.join(OUT_DIR, "gltf")
PLAN_PATH = os.path.join(OUT_DIR, "plan.json")
ASSET_DIR = "/Game/Moxiang"
ANIM_ROOT = "/Game/Moxiang/Skeletal/LoginScene94"
ANIM_PREFIX = "SK_LZ_94_"
TICKS_PER_SECOND = 4800.0
TICKS_PER_FRAME = 160
PIE_ASPECT = (1286.0, 760.0)  # floating PIE window in the project layout


# ------------------------------------------------------------------ decoders ----

def decode_dxt1(data, width, height, offset=128):
    out = bytearray(width * height * 4)
    pos = offset
    for by in range(0, height, 4):
        for bx in range(0, width, 4):
            c0, c1, bits = struct.unpack_from("<HHI", data, pos)
            pos += 8

            def rgb565(c):
                r = (c >> 11) & 31
                g = (c >> 5) & 63
                b = c & 31
                return ((r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2))

            p0, p1 = rgb565(c0), rgb565(c1)
            if c0 > c1:
                palette = [p0 + (255,), p1 + (255,),
                           tuple((2 * a + b) // 3 for a, b in zip(p0, p1)) + (255,),
                           tuple((a + 2 * b) // 3 for a, b in zip(p0, p1)) + (255,)]
            else:
                palette = [p0 + (255,), p1 + (255,),
                           tuple((a + b) // 2 for a, b in zip(p0, p1)) + (255,),
                           (0, 0, 0, 0)]
            for py in range(4):
                for px in range(4):
                    idx = (bits >> (2 * (py * 4 + px))) & 3
                    x = bx + px
                    y = by + py
                    if x < width and y < height:
                        o = (y * width + x) * 4
                        out[o:o + 4] = bytes(palette[idx])
    return bytes(out)


def decode_tiff_rgba(data):
    """Uncompressed little-endian RGBA8 TIFF, orientation 1 (the two fixed login textures)."""
    if data[:4] != b"II*\x00":
        raise SystemExit("not a little-endian TIFF")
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
    width, height, samples = tags[256], tags[257], tags[277]
    if tags.get(259, 1) != 1 or tags.get(274, 1) != 1 or samples != 4 or bits != [8, 8, 8, 8]:
        raise SystemExit("unexpected TIFF layout: comp=%s orient=%s samples=%s bits=%s"
                         % (tags.get(259), tags.get(274), samples, bits))
    offset = tags[273]
    raw = data[offset:offset + width * height * 4]
    if len(raw) != width * height * 4:
        raise SystemExit("TIFF pixel data truncated")
    return width, height, raw


def write_png_rgba(width, height, rgba):
    def chunk(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF))
    stride = width * 4
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(rgba[y * stride:(y + 1) * stride])
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + chunk(b"IEND", b""))


# ------------------------------------------------------------------ helpers -----

def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def read_source(name):
    path = os.path.join(layout94.MAP_DIR, name)
    if not os.path.isfile(path):
        raise SystemExit("missing fixed-client source %s" % path)
    data = open(path, "rb").read()
    actual = sha256_bytes(data)
    if actual != layout94.SOURCE_HASHES[name]:
        raise SystemExit("%s sha256 %s != %s" % (name, actual, layout94.SOURCE_HASHES[name]))
    return data


def round4(values):
    return [round(value, 4) for value in values]


def bounds(points):
    return {"min": [round(min(p[a] for p in points), 4) for a in range(3)],
            "max": [round(max(p[a] for p in points), 4) for a in range(3)]}


def pretty(value):
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=False) + "\n"


# ------------------------------------------------------------------ planes ------

def plane_obj_text(mesh):
    """OBJ for one fixed quad: v=(x, z, y) -> UE (x,-z,y); reversed winding.

    V is written RAW here. Unreal's OBJ importer flips V (v_ue = 1 - v_obj) and the fixed MOD
    plane UVs are bottom-up (v=0 on the bottom edge), so raw v gives v_ue = 1 - v_client (image
    rows top-down) = upright. Verified 2026-12-19 (LXJ-552): writing 1-v (the 103 arch exporter's
    rule, calibrated for arch data whose V was already top-down) rendered both planes vertically
    flipped in PIE (screenshot row-profile correlation: flipped 0.859 vs normal 0.496).
    """
    positions = mesh["positions"]
    uvs = mesh["uvs"]
    triangles = mesh["triangles"]
    lines = ["# LXJ-552 fixed CN2025 %s (login_bgall.mod), vertex order kept" % mesh["name"]]
    for x, y, z in positions:
        lines.append("v %.6f %.6f %.6f" % (x, z, y))
    for u, v in uvs[:len(positions)]:
        lines.append("vt %.6f %.6f" % (u, float(v)))
    for tri in triangles:
        face = list(reversed(tri))
        lines.append("f " + " ".join("%d/%d" % (i + 1, i + 1) for i in face))
    return "\n".join(lines) + "\n"


def plane_ue_points(mesh):
    return [(x, -z, y) for x, y, z in mesh["positions"]]


# ------------------------------------------------------------ login_mang glTF ---

def build_login_mang_gltf(ppa, anim, stat, props_mod, mod_path, anm_path):
    """Adapted from prepare_103_prop_anim.build_model for the single 10-bone login_mang model."""
    objects = props_mod.parse_mod_objects(mod_path)
    anim_objects = {item["index"]: item for item in anim.parse_mod(mod_path)}
    tracks_all = anim.parse_anm(anm_path)
    anm_raw = open(anm_path, "rb").read()
    outer = struct.unpack_from("<7I", anm_raw, 0)
    version, ticks_per_frame, first_frame, last_frame, frame_speed, object_num, key_step = outer[:7]
    if (version, ticks_per_frame, frame_speed) != (1, 160, 30):
        raise SystemExit("unexpected login_mang.anm header %r" % (outer,))
    duration = (last_frame - first_frame) / float(frame_speed)

    records, materials, remap = ppa.model_materials(mod_path)
    bones = [o for o in objects if o["marker"] == stat.BONE_MARKER]
    meshes = [o for o in objects if o["marker"] == stat.MESH_MARKER]
    if len(bones) != 10 or len(meshes) != 1:
        raise SystemExit("unexpected login_mang.mod objects: bones=%d meshes=%d"
                         % (len(bones), len(meshes)))

    joints = [{"index": None, "kind": "root", "name": ppa.ROOT_JOINT_NAME,
               "world": ppa.identity_matrix(), "parent": None}]
    for bone in sorted(bones, key=lambda b: b["index"]):
        joints.append({"index": bone["index"], "kind": "bone", "name": bone["name"],
                       "world": list(anim_objects[bone["index"]]["node_matrix"]),
                       "parent": bone["parent"]})
    joint_of_index = {}
    for position, joint in enumerate(joints):
        if joint["index"] is not None:
            joint_of_index[joint["index"]] = position
    for position, joint in enumerate(joints):
        if joint["kind"] == "root":
            joint["parent_joint"] = None
        else:
            joint["parent_joint"] = joint_of_index.get(joint["parent"], 0)

    nodes = []
    for position, joint in enumerate(joints):
        parent = joint["parent_joint"]
        if parent is None:
            local = joint["world"]
        else:
            local = ppa.mat_mul(joint["world"], ppa.mat_inverse(joints[parent]["world"]))
        translation, rotation, scale = ppa.decompose_local(local)
        joint["local"] = (translation, rotation, scale)
        node = {"name": joint["name"], "translation": translation, "rotation": rotation,
                "scale": scale}
        nodes.append(node)
        if parent is not None:
            nodes[parent].setdefault("children", []).append(position)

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

    def add_accessor(view, ctype, count, kind, extra=None):
        item = {"bufferView": view, "componentType": ctype, "count": count, "type": kind}
        if extra:
            item.update(extra)
        accessors.append(item)
        return len(accessors) - 1

    primitives = []
    vertex_total = 0
    triangle_total = 0
    for mesh in meshes:
        count = mesh["vertex_num"]
        positions = mesh["positions"]
        normals = mesh["normals"]
        converted = [ppa.convert_position(p) for p in positions]
        raw_positions = b"".join(struct.pack("<3f", *p) for p in converted)
        pos_acc = add_accessor(add_view(raw_positions, 34962), 5126, count, "VEC3", {
            "min": [min(p[i] for p in converted) for i in range(3)],
            "max": [max(p[i] for p in converted) for i in range(3)],
        })
        raw_normals = b"".join(struct.pack("<3f", *ppa.convert_normal(n)) for n in normals)
        norm_acc = add_accessor(add_view(raw_normals, 34962), 5126, count, "VEC3")
        uvs = mesh["uvs"][:count]
        raw_uv = b"".join(struct.pack("<2f", u, 1.0 - v) for u, v in uvs)
        raw_uv += struct.pack("<2f", 0.0, 0.0) * (count - len(uvs))
        uv_acc = add_accessor(add_view(raw_uv, 34962), 5126, count, "VEC2")

        starts = mesh.get("influence_starts") or []
        records_bone = mesh.get("bone_records") or []
        if not (starts and records_bone):
            raise SystemExit("login_mang mesh has no physique weights")
        target = joint_of_index.get(mesh["index"], 0)
        join_pairs = []
        weight_pairs = []
        for v in range(count):
            bones_num, start = starts[v] if v < len(starts) else (0, 0)
            js, ws = [], []
            for k in range(bones_num):
                ridx = start + k
                if 0 <= ridx < len(records_bone):
                    bone_idx, weight = records_bone[ridx][0], records_bone[ridx][1]
                    mapped = joint_of_index.get(bone_idx)
                    if mapped is not None:
                        js.append(mapped)
                        ws.append(weight)
            if not js:
                js, ws = [target], [1.0]
            while len(js) < 4:
                js.append(0)
                ws.append(0.0)
            total = sum(ws)
            if total > 1e-6:
                ws = [w / total for w in ws]
            join_pairs.append(js[:4])
            weight_pairs.append(ws[:4])
        joint_acc = add_accessor(add_view(b"".join(struct.pack("<4H", *j) for j in join_pairs),
                                         34962), 5123, count, "VEC4")
        weight_acc = add_accessor(add_view(b"".join(struct.pack("<4f", *w) for w in weight_pairs),
                                           34962), 5126, count, "VEC4")
        attributes = {"POSITION": pos_acc, "NORMAL": norm_acc, "TEXCOORD_0": uv_acc,
                      "JOINTS_0": joint_acc, "WEIGHTS_0": weight_acc}
        triangles = mesh["triangles"]
        groups = mesh.get("groups") or [(0, 0, len(triangles))]
        for group_mtl, group_start, group_faces in groups:
            flat = []
            for tri in triangles[group_start:group_start + group_faces]:
                flat.extend((tri[0], tri[2], tri[1]))
            if not flat:
                continue
            idx_acc = add_accessor(add_view(b"".join(struct.pack("<H", i) for i in flat), 34963),
                                   5123, len(flat), "SCALAR")
            old_index = len(records) - 1 - group_mtl if records else 0
            if old_index < 0 or old_index >= len(records):
                old_index = 0
            primitives.append({"attributes": attributes, "indices": idx_acc,
                               "material": remap.get(old_index, 0)})
            triangle_total += len(flat) // 3
        vertex_total += count

    bind_worlds = ppa.bind_world_matrices(nodes)
    while len(binary) % 4:
        binary.append(0)
    ibm_start = len(binary)
    binary.extend(b"\x00" * (64 * len(joints)))
    for position in range(len(joints)):
        world = bind_worlds[position]
        flat = [world[r][c] for r in range(4) for c in range(4)]
        inv = ppa.mat_inverse(flat)
        column_major = [inv[r * 4 + c] for c in range(4) for r in range(4)]
        binary[ibm_start + position * 64:ibm_start + position * 64 + 64] = \
            struct.pack("<16f", *column_major)
    views.append({"buffer": 0, "byteOffset": ibm_start, "byteLength": 64 * len(joints)})
    ibm_acc = len(accessors)
    accessors.append({"bufferView": len(views) - 1, "componentType": 5126,
                      "count": len(joints), "type": "MAT4"})

    all_ticks = []
    for name in tracks_all:
        for key in ("positions", "rotations", "scales"):
            for k in tracks_all[name].get(key) or []:
                all_ticks.append(k[0])
    base_ticks = min(all_ticks)
    if base_ticks != 2 * TICKS_PER_FRAME or max(all_ticks) != 2 * TICKS_PER_FRAME + int(round(duration * TICKS_PER_SECOND)):
        raise SystemExit("unexpected login_mang.anm tick range %d..%d for %.3fs"
                         % (base_ticks, max(all_ticks), duration))

    channels = []
    samplers = []
    animated_joints = 0
    frame0_error = 0.0

    def add_sampler(times, values, kind, entries, interpolation="LINEAR"):
        t_acc = add_accessor(add_view(b"".join(struct.pack("<f", t) for t in times), None),
                             5126, len(times), "SCALAR", {"min": [min(times)], "max": [max(times)]})
        v_acc = add_accessor(add_view(b"".join(struct.pack("<%df" % entries, *v) for v in values),
                                      None), 5126, len(values), kind)
        samplers.append({"input": t_acc, "output": v_acc, "interpolation": interpolation})
        return len(samplers) - 1

    for position, joint in enumerate(joints):
        track = tracks_all.get(joint["name"])
        if not track:
            continue
        node_has_channel = False
        if track.get("positions") and len(track["positions"]) >= 2:
            times = [(k[0] - base_ticks) / TICKS_PER_SECOND for k in track["positions"]]
            values = [ppa.convert_translation_key(k[1]) for k in track["positions"]]
            samplers_idx = add_sampler(times, values, "VEC3", 3)
            channels.append({"sampler": samplers_idx,
                             "target": {"node": position, "path": "translation"}})
            node_has_channel = True
        if track.get("rotations") and len(track["rotations"]) >= 2:
            times = [(k[0] - base_ticks) / TICKS_PER_SECOND for k in track["rotations"]]
            values = []
            prev = None
            for key in track["rotations"]:
                q = ppa.convert_rotation_key(key[1])
                if prev is not None and sum(a * b for a, b in zip(prev, q)) < 0.0:
                    q = tuple(-v for v in q)
                values.append(q)
                prev = q
            samplers_idx = add_sampler(times, values, "VEC4", 4)
            channels.append({"sampler": samplers_idx,
                             "target": {"node": position, "path": "rotation"}})
            node_has_channel = True
            bind_q = joint["local"][1]
            q0 = values[0]
            diff = min(max(abs(a - b) for a, b in zip(bind_q, q0)),
                       max(abs(a + b) for a, b in zip(bind_q, q0)))
            frame0_error = max(frame0_error, diff)
        if track.get("scales") and len(track["scales"]) >= 2:
            times = [(k[0] - base_ticks) / TICKS_PER_SECOND for k in track["scales"]]
            values = [ppa.convert_scale_key(k[1]) for k in track["scales"]]
            samplers_idx = add_sampler(times, values, "VEC3", 3)
            channels.append({"sampler": samplers_idx,
                             "target": {"node": position, "path": "scale"}})
            node_has_channel = True
        elif any(abs(s - 1.0) > 1e-4 for s in joint["local"][2]):
            values = [tuple(joint["local"][2]), tuple(joint["local"][2])]
            samplers_idx = add_sampler([0.0, duration], values, "VEC3", 3)
            channels.append({"sampler": samplers_idx,
                             "target": {"node": position, "path": "scale"}})
            node_has_channel = True
        if node_has_channel:
            animated_joints += 1

    for sampler in samplers:
        acc = accessors[sampler["input"]]
        if acc["min"][0] < -1e-4 or acc["max"][0] > duration + 1e-3:
            raise SystemExit("key times outside [0, %.4f]: %s..%s"
                             % (duration, acc["min"][0], acc["max"][0]))

    mesh_node_index = len(nodes)
    nodes.append({"name": "login_mang", "mesh": 0, "skin": 0})
    gltf = {
        "asset": {"version": "2.0", "generator": "LingXuJie login scene94 asset exporter"},
        "scene": 0,
        "scenes": [{"nodes": [0, mesh_node_index]}],
        "nodes": nodes,
        "meshes": [{"name": "login_mang", "primitives": primitives}],
        "materials": materials,
        "skins": [{"joints": list(range(len(joints))), "inverseBindMatrices": ibm_acc}],
        "bufferViews": views,
        "accessors": accessors,
        "buffers": [{"byteLength": len(binary),
                     "uri": "data:application/octet-stream;base64,"
                            + base64.b64encode(bytes(binary)).decode("ascii")}],
        "animations": [{"name": "login_mang", "channels": channels, "samplers": samplers}],
    }
    skin_error = ppa.skin_bind_max_error(gltf)
    if skin_error > 1e-3:
        raise SystemExit("login_mang skin bind is not identity: %.4g" % skin_error)
    stats = {
        "vertices": vertex_total,
        "triangles": triangle_total,
        "primitives": len(primitives),
        "joints": len(joints),
        "bones": len(bones),
        "animated_joints": animated_joints,
        "channels": len(channels),
        "frames": last_frame - first_frame + 1,
        "fps": frame_speed,
        "duration_s": round(duration, 6),
        "base_ticks": base_ticks,
        "frame0_max_error": round(frame0_error, 4),
        "skin_bind_max_error": round(skin_error, 9),
        "materials": [m["name"] for m in materials],
    }
    return gltf, stats


# ------------------------------------------------------------------ build ------

def build():
    for name in layout94.SOURCE_HASHES:
        read_source(name)

    study_tools = os.path.join(layout94.STUDY, "Tools")
    if study_tools not in sys.path:
        sys.path.insert(0, study_tools)
    import export_mod_gltf as stat  # noqa: E402 - project MOD parser (pure Python)
    import export_mod_anim_gltf as anim  # noqa: E402 - ANM parser (pure Python)
    import prepare_103_prop_anim as ppa  # noqa: E402 - prop glTF conventions/helpers
    import prepare_103_props as props_mod  # noqa: E402 - MOD object parser
    from legacy_maps import parse_map  # noqa: E402

    # ---- textures -------------------------------------------------------------------------------
    bg_w, bg_h, bg_rgba = 1024, 1024, decode_dxt1(read_source("login_bg.dds"), 1024, 1024)
    ch_w, ch_h, ch_rgba = decode_tiff_rgba(read_source("login_ch.tif"))
    mang_w, mang_h, mang_rgba = decode_tiff_rgba(read_source("login_mang.tif"))
    if (bg_w, bg_h, ch_w, ch_h, mang_w, mang_h) != (1024, 1024, 1024, 1024, 256, 256):
        raise SystemExit("unexpected login texture sizes")
    textures = {
        "login_bg.png": write_png_rgba(bg_w, bg_h, bg_rgba),
        "login_ch.png": write_png_rgba(ch_w, ch_h, ch_rgba),
        "login_mang.png": write_png_rgba(mang_w, mang_h, mang_rgba),
    }
    alpha_stats = {}
    for name, rgba in (("login_bg", bg_rgba), ("login_ch", ch_rgba), ("login_mang", mang_rgba)):
        alpha = rgba[3::4]
        zero = alpha.count(0)
        full = alpha.count(255)
        alpha_stats[name] = {"zero": zero, "full": full, "semi": len(alpha) - zero - full,
                             "alpha_used": zero + (len(alpha) - zero - full) > 0}

    # ---- planes from login_bgall.mod ------------------------------------------------------------
    bg_mod = os.path.join(layout94.MAP_DIR, "login_bgall.mod")
    bg_objects = stat.parse(bg_mod)
    meshes = {mesh["name"]: mesh for mesh in bg_objects}
    if sorted(meshes) != ["Plane01", "Plane02"]:
        raise SystemExit("unexpected login_bgall.mod meshes: %s" % sorted(meshes))
    obj_files = {}
    plane_entries = []
    for mesh_name, png_name, label, mesh_asset, mic in (
            ("Plane02", "login_bg.png", "MX_LZ_94_BG", "SM_LZ_94_BG", "M_LZ_94_BG"),
            ("Plane01", "login_ch.png", "MX_LZ_94_CH", "SM_LZ_94_CH", "M_LZ_94_CH")):
        mesh = meshes[mesh_name]
        obj_files[mesh_name] = plane_obj_text(mesh)
        plane_entries.append({
            "mesh_source": mesh_name,
            "label": label,
            "mesh": mesh_asset,
            "mesh_asset": "%s/%s" % (ASSET_DIR, mesh_asset),
            "obj": "Saved/LoginScene94/%s.obj" % png_name.replace(".png", ""),
            "material": mic,
            "material_asset": "%s/%s" % (ASSET_DIR, mic),
            "texture": "T_LZ_94_" + png_name.split(".")[0].split("_")[1].upper(),
            "vertices": len(mesh["positions"]),
            "triangles": len(mesh["triangles"]),
            "location": [0.0, 0.0, 0.0],
            "rotation": [0.0, 0.0, 0.0],
            "scale": [1.0, 1.0, 1.0],
            "bounds_ue": bounds(plane_ue_points(mesh)),
        })
    # Background plane centre drives the camera aim and FOV.
    bg_mesh = meshes["Plane02"]
    bg_pts = bg_mesh["positions"]
    bg_ue = bounds(plane_ue_points(bg_mesh))
    target = [
        round((bg_pts[0][0] + bg_pts[1][0]) / 2.0, 4),
        round(-bg_pts[0][2], 4),
        round((min(p[1] for p in bg_pts) + max(p[1] for p in bg_pts)) / 2.0, 4),
    ]

    # ---- camera from login_bgall.mod Camera01 NODE_TM ------------------------------------------
    camera_raw = None
    data = read_source("login_bgall.mod")
    offset = 28
    while offset + 8 <= len(data):
        marker, size = struct.unpack_from("<2I", data, offset)
        payload = offset + 8
        if marker == 0xF2000000:
            tm = struct.unpack_from("<13f", data, payload + 4)
            camera_raw = tm
        offset = payload + size
    if camera_raw is None:
        raise SystemExit("login_bgall.mod has no camera object")
    eye = [round(camera_raw[1], 4), round(-camera_raw[3], 4), round(camera_raw[2], 4)]
    dx = target[0] - eye[0]
    dy = target[1] - eye[1]
    dz = target[2] - eye[2]
    horizontal = math.sqrt(dx * dx + dy * dy)
    distance = math.sqrt(dx * dx + dy * dy + dz * dz)
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, horizontal))

    # FOV: smallest horizontal fov that keeps all four background-plane corners inside a 1286x760
    # pinhole frame, plus a 0.5% margin (fits the 530x499 plane height into the 16:9 PIE view).
    yaw_r, pitch_r = math.radians(yaw), math.radians(pitch)
    forward = (math.cos(pitch_r) * math.cos(yaw_r), math.cos(pitch_r) * math.sin(yaw_r),
               math.sin(pitch_r))
    right = (-math.sin(yaw_r), math.cos(yaw_r), 0.0)
    up = (-math.sin(pitch_r) * math.cos(yaw_r), -math.sin(pitch_r) * math.sin(yaw_r),
          math.cos(pitch_r))
    aspect = PIE_ASPECT[0] / PIE_ASPECT[1]
    corners_cam = []
    for p in plane_ue_points(bg_mesh):
        v = (p[0] - eye[0], p[1] - eye[1], p[2] - eye[2])
        depth = sum(a * b for a, b in zip(v, forward))
        corners_cam.append((sum(a * b for a, b in zip(v, right)),
                            sum(a * b for a, b in zip(v, up)), depth))
    tan_h_required = max(max(abs(cx) / depth, abs(cy) * aspect / depth)
                         for cx, cy, depth in corners_cam)
    tan_h = tan_h_required / 0.995
    fov = 2.0 * math.degrees(math.atan(tan_h))
    tan_v = tan_h / aspect
    max_ndc = 0.0
    for cx, cy, depth in corners_cam:
        max_ndc = max(max_ndc, abs(cx) / depth / tan_h, abs(cy) / depth / tan_v)
    if max_ndc > 1.0:
        raise SystemExit("background plane corner outside the frame: max |ndc| = %.4f" % max_ndc)

    camera = {
        "label": "LoginSceneCamera",
        "eye": eye,
        "target": target,
        "yaw": round(yaw, 4),
        "pitch": round(pitch, 4),
        "fov": round(fov, 2),
        "aspect": [PIE_ASPECT[0], PIE_ASPECT[1]],
        "projection_max_abs_ndc": round(max_ndc, 4),
        "auto_activate": "PLAYER0",
        "source": ("eye from login_bgall.mod Camera01 NODE_TM translation (client (-8.9345, 0, 11.7283) "
                   "-> UE (x,-z,y)); target = Plane02 centre; fov = background height fits a 1286x760 "
                   "16:9 view (inference; the fixed data has no runtime camera)"),
    }

    # ---- login_mang row + animated glTF ---------------------------------------------------------
    map_parsed = parse_map(read_source("94.map"))
    placed_rows = [row for row in map_parsed["objects"]
                   if row["translation_3"] != [0.0, 0.0, 0.0]]
    if len(placed_rows) != 1 or len(map_parsed["objects"]) != 6:
        raise SystemExit("unexpected 94.map login_mang rows")
    row = placed_rows[0]
    angle = float(row["rotation_4"][3])
    x, height, z = row["translation_3"]
    sx, sy, sz = row["scale_3"]
    mang_location = [round(x, 4), round(-z, 4), round(height, 4)]
    mang_rotation = [0.0, 0.0, round((180.0 - math.degrees(angle)) % 360.0, 4)]
    mang_scale = [round(sx, 4), round(sz, 4), round(sy, 4)]

    gltf, mang_stats = build_login_mang_gltf(
        ppa, anim, stat, props_mod,
        os.path.join(layout94.MAP_DIR, "login_mang.mod"),
        os.path.join(layout94.MAP_DIR, "login_mang.anm"))
    gltf_text = pretty(gltf)

    mang_mesh_asset = "%s/%s/%s/SkeletalMeshes/%s%s" % (
        ANIM_ROOT, "login_mang", "login_mang", ANIM_PREFIX, "LOGIN_MANG")
    mang_anim_asset = "%s_Anim" % mang_mesh_asset

    plan = {
        "schema": "lingxujie.login_scene94.assets.v1",
        "note": "generated by Tools/prepare_login_scene94_assets.py from fixed CN2025 map 94 data; do not hand edit",
        "level": "/Game/Maps/L_Login",
        "game_mode": "LXJLoginGameMode",
        "asset_dir": ASSET_DIR,
        "source_sha256": layout94.SOURCE_HASHES,
        "textures": [
            {"name": "T_LZ_94_BG", "asset": "%s/T_LZ_94_BG" % ASSET_DIR,
             "file": "Saved/LoginScene94/textures/login_bg.png", "source": "login_bg.dds",
             "width": bg_w, "height": bg_h, "masked": False, "alpha": alpha_stats["login_bg"],
             "sha256": sha256_bytes(textures["login_bg.png"])},
            {"name": "T_LZ_94_CH", "asset": "%s/T_LZ_94_CH" % ASSET_DIR,
             "file": "Saved/LoginScene94/textures/login_ch.png", "source": "login_ch.tif",
             "width": ch_w, "height": ch_h, "masked": True, "alpha": alpha_stats["login_ch"],
             "sha256": sha256_bytes(textures["login_ch.png"])},
            {"name": "T_LZ_94_MANG", "asset": "%s/T_LZ_94_MANG" % ASSET_DIR,
             "file": "Saved/LoginScene94/textures/login_mang.png", "source": "login_mang.tif",
             "width": mang_w, "height": mang_h, "masked": True, "alpha": alpha_stats["login_mang"],
             "sha256": sha256_bytes(textures["login_mang.png"])},
        ],
        "masters": [
            {"name": "M_LZ_94_Unlit", "asset": "%s/M_LZ_94_Unlit" % ASSET_DIR,
             "blend": "OPAQUE", "shading": "UNLIT", "two_sided": True, "disable_depth_test": False},
            {"name": "M_LZ_94_Unlit_Masked", "asset": "%s/M_LZ_94_Unlit_Masked" % ASSET_DIR,
             "blend": "MASKED", "shading": "UNLIT", "two_sided": True, "disable_depth_test": False},
            {"name": "M_LZ_94_Unlit_Front", "asset": "%s/M_LZ_94_Unlit_Front" % ASSET_DIR,
             "blend": "TRANSLUCENT", "shading": "UNLIT", "two_sided": True, "disable_depth_test": True},
        ],
        "material_instances": [
            {"name": "M_LZ_94_BG", "asset": "%s/M_LZ_94_BG" % ASSET_DIR,
             "master": "M_LZ_94_Unlit", "texture": "T_LZ_94_BG"},
            {"name": "M_LZ_94_CH", "asset": "%s/M_LZ_94_CH" % ASSET_DIR,
             "master": "M_LZ_94_Unlit_Masked", "texture": "T_LZ_94_CH"},
            {"name": "M_LZ_94_MANG", "asset": "%s/M_LZ_94_MANG" % ASSET_DIR,
             "master": "M_LZ_94_Unlit_Front", "texture": "T_LZ_94_MANG"},
        ],
        "planes": plane_entries,
        "animated": {
            "label": "MX_LZ_94_MANG",
            "stem": "login_mang",
            "gltf": "Saved/LoginScene94/gltf/login_mang.gltf",
            "import_root": ANIM_ROOT,
            "mesh_asset": mang_mesh_asset,
            "anim_asset": mang_anim_asset,
            "material": "M_LZ_94_MANG",
            "material_asset": "%s/M_LZ_94_MANG" % ASSET_DIR,
            "location": mang_location,
            "rotation": mang_rotation,
            "scale": mang_scale,
            "cast_shadow": False,
            "yaw_formula": "actor yaw = (180 - deg(angle)) % 360 (MOD X mirror, row-vector S*R*T)",
            "source_row": row,
            "zero_transform_rows_skipped": 5,
            "stats": mang_stats,
        },
        "camera": camera,
        "expected_actor_count": 4,
        "expected_actor_labels": ["MX_LZ_94_BG", "MX_LZ_94_CH", "MX_LZ_94_MANG", "LoginSceneCamera"],
        "untextured_fallback": "none - all three surfaces carry a fixed texture",
        "open_questions": [
            "camera: eye from login_bgall.mod Camera01 NODE_TM; aim (Plane02 centre) and fov (54.x at 1286x760) "
            "are geometry inferences - the fixed data has no runtime login camera",
            "5 zero-transform login_mang rows in 94.map are not placed (runtime meaning unknown)",
            "M_LZ_94_Unlit_Front disable_depth_test reproduces the flags 0x2 (EFFECT) draw-on-top/screen hint "
            "(research copy GXObject.cpp EnableAsEffect: self-illumin + ZOrder 9); not proven from fixed data",
            "no lights in 94.map: planes and cloak are unlit (the 4 placeholder daylight actors of the old "
            "L_Login are removed by the rebuild)",
            "tile z-order between the two planes comes from depth (Plane01 login_ch at client z=658.5 in front "
            "of Plane02 login_bg at z=817.2)",
        ],
    }
    plan_text = pretty(plan)
    return textures, obj_files, gltf_text, plan_text, plan


def write_outputs(textures, obj_files, gltf_text, plan_text):
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(GLTF_DIR, exist_ok=True)
    for name, data in textures.items():
        with open(os.path.join(TEX_DIR, name), "wb") as handle:
            handle.write(data)
    with open(os.path.join(OUT_DIR, "login_bg.obj"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(obj_files["Plane02"])
    with open(os.path.join(OUT_DIR, "login_ch.obj"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(obj_files["Plane01"])
    with open(os.path.join(GLTF_DIR, "login_mang.gltf"), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(gltf_text)
    with open(PLAN_PATH, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(plan_text)


def expected_files(textures, obj_files, gltf_text, plan_text):
    expected = {}
    for name, data in textures.items():
        expected[os.path.join(TEX_DIR, name)] = data
    expected[os.path.join(OUT_DIR, "login_bg.obj")] = obj_files["Plane02"].encode("utf-8")
    expected[os.path.join(OUT_DIR, "login_ch.obj")] = obj_files["Plane01"].encode("utf-8")
    expected[os.path.join(GLTF_DIR, "login_mang.gltf")] = gltf_text.encode("utf-8")
    expected[PLAN_PATH] = plan_text.encode("utf-8")
    return expected


def main(argv):
    check_only = "--check" in argv
    textures, obj_files, gltf_text, plan_text, plan = build()
    problems = []
    if check_only:
        for path, data in expected_files(textures, obj_files, gltf_text, plan_text).items():
            if not os.path.isfile(path):
                problems.append("missing %s" % os.path.relpath(path, PROJECT))
                continue
            if open(path, "rb").read() != data:
                problems.append("%s differs from recomputation" % os.path.relpath(path, PROJECT))
    else:
        write_outputs(textures, obj_files, gltf_text, plan_text)
    mang = plan["animated"]["stats"]
    summary = ("textures 3 (1024x1024x2 + 256x256 RGBA), planes 2 (4v/2tri each), login_mang %dv %dtri %d bones "
               "%d channels %.1fs, camera eye %s fov %.2f max|ndc|=%.4f"
               % (mang["vertices"], mang["triangles"], mang["bones"], mang["channels"],
                  mang["duration_s"], plan["camera"]["eye"], plan["camera"]["fov"],
                  plan["camera"]["projection_max_abs_ndc"]))
    if problems:
        for item in problems:
            print("  PROBLEM: %s" % item)
        print("LOGIN_SCENE94_ASSETS: FAIL (%s)" % summary)
        return 1
    print("  login_mang: joints=%d bones=%d channels=%d frames=%d fps=%d duration=%.3fs "
          "skin_bind_err=%.2e frame0_err=%.4f material=%s"
          % (mang["joints"], mang["bones"], mang["channels"], mang["frames"], mang["fps"],
             mang["duration_s"], mang["skin_bind_max_error"], mang["frame0_max_error"],
             ",".join(mang["materials"])))
    print("  placements: MANG loc=%s rot=%s scale=%s cast_shadow=%s; camera %s -> %s yaw=%.2f pitch=%.2f fov=%.2f"
          % (plan["animated"]["location"], plan["animated"]["rotation"], plan["animated"]["scale"],
             plan["animated"]["cast_shadow"], plan["camera"]["eye"], plan["camera"]["target"],
             plan["camera"]["yaw"], plan["camera"]["pitch"], plan["camera"]["fov"]))
    print("LOGIN_SCENE94_ASSETS: PASS (%s)" % summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
