"""LXJ-534: export the fixed client's map-97 STATIC_MODEL (97.stm) as 18 coloured glTF groups.

Sources (read-only fixed CN2025 payloads under the research area, hashes frozen below):
  * extracted/Map/97.stm    version 1, 18 materials, 32 mesh objects, 10611 vertices / 11059 faces,
                            positions + UVs + normals per object, collision blob, 4-byte zero trailer
  * extracted/Map/97.vcl    42444 bytes = 10611 x 4-byte vertex colour records (0xAARRGGBB, alpha
                            0xFF) in STM object order; measured as the baked scene lighting of the
                            static model: mean RGB near the fire rows <=300 cm is (230,130,122)
                            and falls to (85,90,87) at 2-5 m, brightness also falls with distance
                            to the star_001 rows (all fixed-client spawn positions)
Existing project file checked read-only (counts only):
  * Assets/Moxiang/ue_import/97_arch.json   18 groups / 10607v / 11059tri (old OBJ export)

Outputs (text, tracked):
  * Assets/Moxiang/ue_import/select_scene97_arch/<slug>.gltf   18 single-primitive glTF 2.0 files
        attributes POSITION / NORMAL / TEXCOORD_0 / COLOR_0 (float RGBA), indices UNSIGNED_SHORT
        glTF axes: (clientX, clientY height, -clientZ) * 0.01 -> with UE's glTF (x,z,y) import an
        identity actor lands at UE (clientX, -clientZ, clientY), the same world placement the old
        OBJ export produced (bm.import_obj negated Y).
        TEXCOORD_0 = (u, 1 - v) exactly like the accepted old arch OBJ (verified against
        97_arch_wall_1.obj) and export_mod_gltf.build_gltf's MOD UV convention.
        COLOR_0 = (R/255, G/255, B/255, 1) from the STM vertex's VCL record (raw bytes; interpreted
        as a linear light intensity by the UE material BaseTex * VertexColor * Gain).
        Triangles emitted (i0, i2, i1): the STM triangles are CW in the client's left-handed space
        and the Z mirror + glTF CCW front faces need the reversal (the same reversal
        export_mod_gltf.build_gltf applies for its X mirror); cross(b-a,c-a) then agrees with the
        vertex normals on 11046/11059 faces, the 13 remaining are original STM normal anomalies.
        The 4 sentinel vertices (-431602080) are unreferenced by faces and are dropped (10607 used).
  * Assets/Map/scene97/97_arch_colors.json   hashes, per-group stats and the color model notes

The old OBJ path lost geometry in Unreal (LXJ-534 probe: SELECTED SM_LZ_97_ARCH_* meshes held
e.g. l181 2523/3051 triangles, wall_1 888/1052, titana_v3_a 993/1190; a fresh OBJ import of
titana_v3_a also gave 993/1190); the official Interchange glTF import keeps all triangles
(LXJ-529 object meshes match their glTF counts exactly), so the next card replaces the 18 arch
meshes with these glTF sources.

    py Tools/prepare_select_scene97_arch.py
    py Tools/prepare_select_scene97_arch.py --check
    # -> SELECT_SCENE97_ARCH_COLORS_PREPARE: PASS (18 groups 10607v 11059tri; vcl 10611 records;
    #    gltfs 18; matches 97_arch.json)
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
OUT_DIR = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "select_scene97_arch")
MANIFEST_OUT = os.path.join(PROJECT, "Assets", "Map", "scene97", "97_arch_colors.json")
ARCH_JSON = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "97_arch.json")
GENERATOR = "LingXuJie 97 arch color exporter"
SENTINEL_LIMIT = 1.0e6
SOURCE_HASHES = {
    "97.stm": "f77b6ce8331f210620123f6d6b06608cb12021126a4fdff8defcd3815b7d24ad",
    "97.vcl": "cbec0890e87b4391fa33bbcaff88d8e0af2c95c9d9be4a4ad408d31dbdf7309d",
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
    """Walk 97.stm exactly (same layout as research scene_semantics.parse_stm + normals)."""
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
    stm_data = read_source("97.stm")
    vcl_data = read_source("97.vcl")
    stm = parse_stm(stm_data)
    if len(stm["materials"]) != 18 or len(stm["objects"]) != 32:
        raise SystemExit("unexpected 97.stm: materials=%d objects=%d"
                         % (len(stm["materials"]), len(stm["objects"])))
    records = parse_vcl(vcl_data, stm["objects"])
    if records != 10611 or len(vcl_data) != 42444:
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
                            if not (0.5 <= length <= 1.5):
                                raise SystemExit("%s vertex %d: normal length %.4f"
                                                 % (obj["name"], vi, length))
                            normals.append([nx / length, ny / length, -nz / length])
                            u, v = obj["uvs"][vi]
                            if not (math.isfinite(u) and math.isfinite(v) and abs(u) < 100 and abs(v) < 100):
                                raise SystemExit("%s vertex %d: bad uv %r" % (obj["name"], vi, (u, v)))
                            uvs.append([u, 1.0 - v])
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
            "gltf": "Assets/Moxiang/ue_import/select_scene97_arch/%s.gltf" % slug,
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

    if total_vertices != 10607 or total_triangles != 11059 or sentinel_dropped != 4:
        raise SystemExit("unexpected arch totals: v=%d tri=%d sentinel=%d"
                         % (total_vertices, total_triangles, sentinel_dropped))
    # old project export cross-check (counts only)
    old = json.load(open(ARCH_JSON, encoding="utf-8")).get("groups", [])
    old_by_slug = {g["slug"]: g for g in old}
    if len(old_by_slug) != 18:
        raise SystemExit("97_arch.json groups=%d != 18" % len(old_by_slug))
    if set(old_by_slug) != {g["slug"] for g in layout_groups}:
        raise SystemExit("arch slugs differ from 97_arch.json: %s"
                         % sorted(set(old_by_slug) ^ {g["slug"] for g in layout_groups}))
    for group in layout_groups:
        ref = old_by_slug[group["slug"]]
        if ref["texture"] != group["texture"] or ref["vertices"] != group["vertices"] \
                or ref["triangles"] != group["triangles"]:
            raise SystemExit("group %s differs from 97_arch.json: %s vs %s"
                             % (group["slug"], (group["texture"], group["vertices"], group["triangles"]),
                                (ref["texture"], ref["vertices"], ref["triangles"])))

    manifest = {
        "schema": "lingxujie.scene97.arch_colors.v1",
        "note": "generated by Tools/prepare_select_scene97_arch.py from fixed client 97.stm + 97.vcl; "
                "do not hand edit",
        "source": {"sha256": dict(SOURCE_HASHES)},
        "axes": {
            "gltf": "(clientX, clientY height, -clientZ) * 0.01; UE glTF import (x,z,y) with identity "
                    "actor -> UE (clientX, -clientZ, clientY) cm",
            "uv": "TEXCOORD_0 = (u, 1 - v) (same as old arch OBJ and MOD glTF export)",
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
        print("SELECT_SCENE97_ARCH_COLORS_PREPARE: FAIL (%s)" % summary)
        return 1
    print("  totals: %s; sentinel dropped %d; winding anomalies %d; manifest %s" % (
        totals, totals["sentinel_vertices_dropped"], totals["winding_anomalies"],
        os.path.basename(MANIFEST_OUT)))
    print("SELECT_SCENE97_ARCH_COLORS_PREPARE: PASS (%s; matches 97_arch.json)" % summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
