#!/usr/bin/env python3
"""Compare the current replica with the client's own MOD/ANM frame-0 result.

The source target is reconstructed independently from BONE.v3Offset and the rigid
head attachment. Hair03 and the complete face/head use the coordinated source-X
view mirror; hair-only reflection is never a valid target. No source or asset is
modified. Known body/eye authoring adjustments are reported, not hidden by a
best-fit alignment.
"""

import argparse
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDY = "C:/Users/tk/Desktop/moxiang-study"
sys.path.insert(0, ROOT + "/Tools")
import compare_upper_body_skinning as comp
import export_mod_anim_gltf as exporter

IDENTITY = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0,
            0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]


def multiply(a, b):
    return [sum(a[r * 4 + k] * b[k * 4 + c] for k in range(4))
            for r in range(4) for c in range(4)]


def inverse(m):
    a, b, c = m[0], m[1], m[2]
    d, e, f = m[4], m[5], m[6]
    g, h, i = m[8], m[9], m[10]
    det = a * (e*i - f*h) - b * (d*i - f*g) + c * (d*h - e*g)
    assert abs(det) > 1e-12
    inv = 1.0 / det
    r = [(e*i-f*h)*inv, (c*h-b*i)*inv, (b*f-c*e)*inv,
         (f*g-d*i)*inv, (a*i-c*g)*inv, (c*d-a*f)*inv,
         (d*h-e*g)*inv, (b*g-a*h)*inv, (a*e-b*d)*inv]
    tx, ty, tz = m[12], m[13], m[14]
    return [r[0], r[1], r[2], 0.0, r[3], r[4], r[5], 0.0, r[6], r[7], r[8], 0.0,
            -(tx*r[0]+ty*r[3]+tz*r[6]), -(tx*r[1]+ty*r[4]+tz*r[7]),
            -(tx*r[2]+ty*r[5]+tz*r[8]), 1.0]


def point(p, m):
    return (p[0]*m[0] + p[1]*m[4] + p[2]*m[8] + m[12],
            p[0]*m[1] + p[1]*m[5] + p[2]*m[9] + m[13],
            p[0]*m[2] + p[1]*m[6] + p[2]*m[10] + m[14])


def quat_matrix(q):
    x, y, z, w = q
    length = math.sqrt(sum(v*v for v in q))
    x, y, z, w = x/length, y/length, z/length, w/length
    # CN SS3DGFunc.dll MatrixFromQuaternion@8, RVA 0x2A00.
    return [1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w), 0.0,
            2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w), 0.0,
            2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y), 0.0,
            0.0, 0.0, 0.0, 1.0]


def axis_matrix(axis, angle):
    length = math.sqrt(sum(v*v for v in axis))
    if length < 1e-12 or abs(angle) < 1e-12:
        return IDENTITY
    s = math.sin(angle * 0.5) / length
    return quat_matrix((axis[0]*s, axis[1]*s, axis[2]*s, math.cos(angle*0.5)))


def reflect(points, enabled):
    return [(-p[0], p[1], p[2]) if enabled else tuple(p) for p in points]


def stats(errors):
    return {"count": len(errors), "mean_mm": sum(errors) / len(errors) if errors else None,
            "max_mm": max(errors) if errors else None,
            "over_0_1mm": sum(e > 0.1 for e in errors),
            "over_1mm": sum(e > 1.0 for e in errors)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gltf", default=ROOT + "/Assets/Moxiang/ue_import/character/character_replica.gltf")
    parser.add_argument("--ue", default=ROOT + "/Saved/UpperBodySkinning/ue_lod0_t0.json")
    parser.add_argument("--out", default=ROOT + "/Saved/CharacterAcceptance/original_comparison.json")
    args = parser.parse_args()

    selection_path = ROOT + "/Assets/Moxiang/ue_import/character/character_options.json"
    with open(selection_path, encoding="utf-8-sig") as handle:
        selection = json.load(handle)
    hair_name = selection["hair"]["mod"]
    face_name = selection["face"]["mod"]
    coordinated_mirror = hair_name == "m_hair03"

    def mod_path(name):
        return os.path.join(STUDY, "resources", "mod", name + ".mod")

    body_objects = exporter.parse_mod(mod_path("m_body01"))
    hair_objects = exporter.parse_mod(mod_path(hair_name))
    face_objects = exporter.parse_mod(mod_path(face_name))
    tracks = exporter.parse_anm(os.path.join(STUDY, "resources", "anm", "stand_default.anm"))
    body_bones = [o for o in body_objects if o["marker"] == exporter.MOD_BONE_MARKER]
    hair_bones = [o for o in hair_objects if o["marker"] == exporter.MOD_BONE_MARKER]
    body_mesh = next(o for o in body_objects if o["marker"] == exporter.MOD_MESH_MARKER)
    hair_mesh = next(o for o in hair_objects if o["marker"] == exporter.MOD_MESH_MARKER)
    face_mesh = next(o for o in face_objects if o["marker"] == exporter.MOD_MESH_MARKER)
    body_by_index = {b["index"]: b for b in body_bones}
    body_by_name = {b["name"]: b for b in body_bones}
    hair_by_index = {b["index"]: b for b in hair_bones}

    def local_matrix(bone, frame0):
        tm = bone["node_tm"]
        track = tracks.get(bone["name"], {}) if frame0 else {}
        rot = (quat_matrix(track["rotations"][0][1]) if track.get("rotations")
               else axis_matrix(tm[4:7], -tm[0]))
        pos = track["positions"][0][1] if track.get("positions") else tm[1:4]
        scale = track["scales"][0][1] if track.get("scales") else tm[7:10]
        scaling = IDENTITY[:]
        scaling[0], scaling[5], scaling[10] = scale
        translation = IDENTITY[:]
        translation[12:15] = pos
        return multiply(multiply(scaling, rot), translation)

    def worlds(frame0):
        cache = {}
        def visit(bone):
            if bone["index"] in cache:
                return cache[bone["index"]]
            local = local_matrix(bone, frame0)
            parent = body_by_index.get(bone["parent"])
            result = multiply(local, visit(parent)) if parent else local
            cache[bone["index"]] = result
            return result
        for bone in body_bones:
            visit(bone)
        return cache

    bind = worlds(False)
    frame0 = worlds(True)
    bind_error = max(abs(bind[b["index"]][axis] - b["node_matrix"][axis])
                     for b in body_bones for axis in range(16))
    if bind_error > 1e-3:
        raise RuntimeError("source bind reconstruction failed: %g" % bind_error)

    head = body_by_name["Bip01 Head"]
    face_skin = multiply(inverse(bind[head["index"]]), frame0[head["index"]])
    face_target = reflect([point(p, face_skin) for p in face_mesh["positions"]], coordinated_mirror)
    face_bind = reflect(face_mesh["positions"], coordinated_mirror)

    def skin_from_offsets(mesh, source_bones, mirrored=False):
        result, bind_result, primary = [], [], []
        for vertex, p in enumerate(mesh["positions"]):
            count, start = (mesh["influence_starts"][vertex]
                            if vertex < len(mesh["influence_starts"]) else (0, 0))
            if not count:
                result.append(tuple(p))
                bind_result.append(tuple(p))
                primary.append("unweighted")
                continue
            out, bind_out = [0.0] * 3, [0.0] * 3
            strongest = None
            for k in range(count):
                bone_index, weight, offset = mesh["bone_records"][start + k]
                source_bone = source_bones[bone_index]
                body_bone = body_by_name[source_bone["name"]]
                q = point(offset, frame0[body_bone["index"]])
                b = point(offset, source_bone["node_matrix"])
                for axis in range(3):
                    out[axis] += q[axis] * weight
                    bind_out[axis] += b[axis] * weight
                if strongest is None or weight > strongest[1]:
                    strongest = (body_bone["name"], weight)
            if mirrored:
                out[0], bind_out[0] = -out[0], -bind_out[0]
            result.append(tuple(out))
            bind_result.append(tuple(bind_out))
            primary.append(strongest[0])
        return result, bind_result, primary

    body_target, body_bind, body_primary = skin_from_offsets(body_mesh, body_by_index)
    hair_target, _, hair_primary = skin_from_offsets(hair_mesh, hair_by_index, coordinated_mirror)
    hair_bind = []
    for vertex in range(hair_mesh["vertex_num"]):
        count, start = hair_mesh["influence_starts"][vertex]
        accum = [0.0, 0.0, 0.0]
        for k in range(count):
            bone_index, weight, offset = hair_mesh["bone_records"][start + k]
            p = point(offset, hair_by_index[bone_index]["node_matrix"])
            for axis in range(3):
                accum[axis] += p[axis] * weight
        hair_bind.append(tuple(accum))
    hair_bind = reflect(hair_bind, coordinated_mirror)

    gltf = comp.Gltf(args.gltf)
    mesh_node = next(n for n in gltf.g["nodes"] if "mesh" in n)
    mesh = gltf.g["meshes"][mesh_node["mesh"]]
    skin = gltf.g["skins"][mesh_node["skin"]]
    materials = gltf.g["materials"]
    face_material = face_name + "_mat0"
    hair_material = hair_name + "_mat0"
    material_ids = {
        "m_nude": [i for i, m in enumerate(materials) if m["name"].startswith("m_body01_mat")],
        face_material: [next(i for i, m in enumerate(materials) if m["name"] == face_material)],
        hair_material: [next(i for i, m in enumerate(materials) if m["name"] == hair_material)],
    }
    primitives = {}
    for part, material in material_ids.items():
        selected = [p for p in mesh["primitives"] if p.get("material") in material]
        assert selected and len({json.dumps(p["attributes"], sort_keys=True) for p in selected}) == 1
        primitives[part] = selected[0]

    def source_from_bind_gltf(p):
        return (p[0] * 100.0, -p[2] * 100.0, p[1] * 100.0)

    hair_positions = gltf.accessor(primitives[hair_material]["attributes"]["POSITION"])
    centres = [tuple(hair_bind[i][a] - source_from_bind_gltf(hair_positions[i])[a] for a in range(3))
               for i in range(len(hair_bind))]
    centre = [sum(p[a] for p in centres) / len(centres) for a in range(3)]
    centre_spread = max(math.dist(p, centre) for p in centres)
    if centre_spread >= 1e-3:
        raise RuntimeError("shared-centre recovery failed: %g" % centre_spread)

    trs = comp.sample_animation(gltf, "stand_default", 0.0)
    globals0 = comp.compute_globals(gltf, trs)
    ibms = [comp.mat_from_column_major(v) for v in gltf.accessor(skin["inverseBindMatrices"])]
    skin_matrices = [comp.mat_mul(globals0[j], ibms[k]) for k, j in enumerate(skin["joints"])]
    with open(args.ue, encoding="utf-8") as handle:
        ue = json.load(handle)
    ue_bones, ue_sections = ue["bones"], ue["sections"]

    def cp(p):
        return (p[0] * 0.01, p[2] * 0.01, -p[1] * 0.01)

    def ue_cm(p):
        return (p[0] * 100.0, p[2] * 100.0, p[1] * 100.0)

    parts = {
        "m_nude": (body_mesh, body_target, body_bind, body_primary),
        face_material: (face_mesh, face_target, face_bind, ["Bip01 Head"] * len(face_target)),
        hair_material: (hair_mesh, hair_target, hair_bind, hair_primary),
    }
    report = {"schema_version": 1, "status": "COMPARED",
              "source": "CN MOD BONE.v3Offset * stand_default currentWorld; rigid face attachment",
              "hair": hair_name, "face": face_name, "coordinated_mirror": coordinated_mirror,
              "animation": "stand_default", "time": 0.0, "source_bind_matrix_max_error": bind_error,
              "shared_centre_spread": centre_spread, "parts": {}, "body_head": {}}
    all_gltf_errors, all_ue_errors = [], []
    for part, (source_mesh, target, authored_bind, primary) in parts.items():
        attrs = primitives[part]["attributes"]
        positions = gltf.accessor(attrs["POSITION"])
        joints = gltf.accessor(attrs["JOINTS_0"])
        weights = gltf.accessor(attrs["WEIGHTS_0"])
        uvs = gltf.accessor(attrs["TEXCOORD_0"])
        assert len(positions) == len(target) == source_mesh["vertex_num"]
        expected_gltf = [cp(tuple(p[a] - centre[a] for a in range(3))) for p in target]
        expected_bind = [cp(tuple(p[a] - centre[a] for a in range(3))) for p in authored_bind]
        skinned = []
        for p, js, ws in zip(positions, joints, weights):
            out = [0.0, 0.0, 0.0]
            for j, w in zip(js, ws):
                if w:
                    q = comp.mat_apply(skin_matrices[j], p)
                    for axis in range(3):
                        out[axis] += q[axis] * w
            skinned.append(tuple(out))
        bind_errors = [math.dist(p, q) * 1000 for p, q in zip(positions, expected_bind)]
        gltf_errors = [math.dist(p, q) * 1000 for p, q in zip(skinned, expected_gltf)]

        ue_part = [v for v in ue["vertices"]
                   if ue_sections[v["section_index"]]["material_index"] in material_ids[part]]
        ue_by_key = {}
        for v in ue_part:
            names = tuple(sorted({comp.normalize_bone_name(
                ue_bones[ue_sections[v["section_index"]]["bone_map"][i["bone"]]]["name"])
                for i in v["influences"] if i["weight"] > comp.W_TOL}))
            key = (comp.r3(v["bind_position"], comp.POS_TOL_CM), names)
            ue_by_key.setdefault(key, []).append(v)
        ue_errors, used, missing = [], set(), []
        for i, (p, js, ws) in enumerate(zip(positions, joints, weights)):
            names = tuple(sorted({comp.normalize_bone_name(gltf.node_name(skin["joints"][j]))
                                  for j, w in zip(js, ws) if w > comp.W_TOL}))
            candidates = [v for v in ue_by_key.get((comp.r3(ue_cm(p), comp.POS_TOL_CM), names), [])
                          if v["render_vertex_index"] not in used]
            if not candidates:
                missing.append(i)
                continue
            v = min(candidates, key=lambda item: abs(item["uv"][0] - uvs[i][0]) + abs(item["uv"][1] - uvs[i][1]))
            used.add(v["render_vertex_index"])
            ue_errors.append(math.dist(v["skinned_t0"], ue_cm(expected_gltf[i])) * 10.0)
        if missing or len(used) != len(target):
            raise RuntimeError("UE mapping failed for %s: missing=%s used=%d/%d" %
                               (part, missing, len(used), len(target)))
        report["parts"][part] = {
            "vertices": len(target), "ue_render_vertices": len(ue_part),
            "authored_bind_vs_export_bind_mm": stats(bind_errors),
            "gltf_vs_original_mm": stats(gltf_errors), "ue_vs_original_mm": stats(ue_errors)}
        all_gltf_errors.extend(gltf_errors)
        all_ue_errors.extend(ue_errors)
        if part == "m_nude":
            indices = [i for i, name in enumerate(primary) if name == "Bip01 Head"]
            report["body_head"] = {
                "vertices": len(indices),
                "gltf_vs_original_mm": stats([gltf_errors[i] for i in indices]),
                "ue_vs_original_mm": stats([ue_errors[i] for i in indices]),
                "authored_bind_vs_export_bind_mm": stats([bind_errors[i] for i in indices])}
    report["all"] = {"gltf_vs_original_mm": stats(all_gltf_errors),
                     "ue_vs_original_mm": stats(all_ue_errors)}
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    hair = report["parts"][hair_material]
    print("RESULT: COMPARED")
    print("hair=%s face=%s coordinated_mirror=%s" % (hair_name, face_name, coordinated_mirror))
    print("hair glTF/source max=%.9g mm; UE/source max=%.9g mm; over_0.1mm=%d" %
          (hair["gltf_vs_original_mm"]["max_mm"], hair["ue_vs_original_mm"]["max_mm"],
           hair["ue_vs_original_mm"]["over_0_1mm"]))
    print("OUTPUT", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
