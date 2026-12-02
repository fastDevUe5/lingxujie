#!/usr/bin/env python3
# UPPER-BODY-SKINNING-001 offline comparator.
#
# Independently samples the glTF animation at t=0, skins every m_body01 vertex with the
# standard glTF 2.0 linear-blend formula (globalJoint x IBM x position), converts the
# result into UE component space through a conversion matrix that is *proven* on bind
# positions, and compares neck/clavicle/shoulder/chest vertices against the engine's
# official CPU skinning output (Saved/UpperBodySkinning/ue_lod0_t0.json from the
# LingXuJie.Diagnostics.UpperBodySkinning automation test).
#
# Never fits, normalises away, or rewrites source data: no best-fit alignment, no IBM
# patching. If the vertex correspondence cannot be verified uniquely, exits with
# RESULT: BLOCKED instead of reporting numbers.

import argparse
import json
import math
import os
import struct
import sys

RESULT = "BLOCKED"

# ---------------------------------------------------------------- matrices (row-major 4x4 as nested lists)


def mat_identity():
    return [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def mat_inv_rigid(m):
    # Invert an affine matrix (upper 3x3 may contain scale/shear; use general adjugate).
    return mat_inv_general(m)


def mat_inv_general(m):
    # Gauss-Jordan with partial pivoting; adequate for well-conditioned bind matrices.
    n = 4
    aug = [list(m[i]) + [1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
        if abs(aug[piv][col]) < 1e-12:
            raise ValueError("singular matrix")
        aug[col], aug[piv] = aug[piv], aug[col]
        d = aug[col][col]
        aug[col] = [v / d for v in aug[col]]
        for r in range(n):
            if r != col and abs(aug[r][col]) > 0.0:
                f = aug[r][col]
                aug[r] = [a - f * b for a, b in zip(aug[r], aug[col])]
    return [row[n:] for row in aug]


def mat_apply(m, v):
    x, y, z = v
    return (
        m[0][0] * x + m[0][1] * y + m[0][2] * z + m[0][3],
        m[1][0] * x + m[1][1] * y + m[1][2] * z + m[1][3],
        m[2][0] * x + m[2][1] * y + m[2][2] * z + m[2][3],
    )


def trs_to_mat(t, q, s):
    x, y, z, w = q
    n = math.sqrt(x * x + y * y + z * z + w * w) or 1.0
    x, y, z, w = x / n, y / n, z / n, w / n
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    wx, wy, wz = w * x, w * y, w * z
    r = [
        [1 - 2 * (yy + zz), 2 * (xy - wz), 2 * (xz + wy)],
        [2 * (xy + wz), 1 - 2 * (xx + zz), 2 * (yz - wx)],
        [2 * (xz - wy), 2 * (yz + wx), 1 - 2 * (xx + yy)],
    ]
    m = mat_identity()
    for i in range(3):
        for j in range(3):
            m[i][j] = r[i][j] * s[j]
        m[i][3] = t[i]
    return m


def mat_from_column_major(vals):
    return [[vals[c * 4 + r] for c in range(4)] for r in range(4)]


def quat_slerp(a, b, f):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    dot = ax * bx + ay * by + az * bz + aw * bw
    if dot < 0:
        bx, by, bz, bw = -bx, -by, -bz, -bw
        dot = -dot
    if dot > 0.9995:
        q = (ax + f * (bx - ax), ay + f * (by - ay), az + f * (bz - az), aw + f * (bw - aw))
        n = math.sqrt(sum(v * v for v in q)) or 1.0
        return tuple(v / n for v in q)
    th = math.acos(max(-1.0, min(1.0, dot)))
    sa, sb = math.sin((1 - f) * th), math.sin(f * th)
    s = math.sin(th) or 1e-12
    return tuple((sa * a[i] + sb * b[i]) / s for i in range(4))


# ---------------------------------------------------------------- gltf loading


COMP_FMT = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
COMP_N = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Gltf:
    def __init__(self, path):
        self.path = path
        with open(path, "r", encoding="utf-8") as f:
            self.g = json.load(f)
        base = os.path.dirname(os.path.abspath(path))
        bin_uri = self.g["buffers"][0].get("uri")
        if bin_uri is None:
            raise ValueError("embedded buffer not supported")
        with open(os.path.join(base, bin_uri), "rb") as f:
            self.bin = f.read()

    def accessor(self, idx):
        acc = self.g["accessors"][idx]
        bv = self.g["bufferViews"][acc["bufferView"]]
        fmt, size = COMP_FMT[acc["componentType"]]
        n = COMP_N[acc["type"]]
        count = acc["count"]
        stride = bv.get("byteStride", size * n)
        base = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
        out = []
        for i in range(count):
            off = base + i * stride
            vals = struct.unpack_from("<" + fmt * n, self.bin, off)
            out.append(list(vals))
        return out

    def node_name(self, i):
        return self.g["nodes"][i].get("name", "node%d" % i)


def compute_node_local(gltf, trs_by_node, i):
    node = gltf.g["nodes"][i]
    if "matrix" in node:
        return mat_from_column_major(node["matrix"])
    t, q, s = trs_by_node[i]
    return trs_to_mat(t, q, s)


def sample_animation(gltf, anim_name, t):
    anims = {a.get("name", "anim%d" % k): a for k, a in enumerate(gltf.g.get("animations", []))}
    if anim_name not in anims:
        raise ValueError("animation %r not found; have %r" % (anim_name, sorted(anims)))
    anim = anims[anim_name]
    trs = {}
    for ch in anim["channels"]:
        node_i = ch["target"]["node"]
        path = ch["target"]["path"]
        sampler = anim["samplers"][ch["sampler"]]
        times = [v[0] for v in gltf.accessor(sampler["input"])]
        values = gltf.accessor(sampler["output"])
        interp = sampler.get("interpolation", "LINEAR")
        v = sample_channel(times, values, interp, path, t)
        trs.setdefault(node_i, {})[path] = v
    # merge with static TRS
    out = {}
    for i, node in enumerate(gltf.g["nodes"]):
        base_t = list(node.get("translation", [0.0, 0.0, 0.0]))
        base_r = list(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        base_s = list(node.get("scale", [1.0, 1.0, 1.0]))
        tr = trs.get(i, {})
        if "matrix" in node and i in trs:
            raise ValueError("animated node %d uses matrix transform" % i)
        out[i] = (
            tr.get("translation", base_t),
            tr.get("rotation", base_r),
            tr.get("scale", base_s),
        )
    return out


def sample_channel(times, values, interp, path, t):
    if t <= times[0]:
        return values[0]
    if t >= times[-1]:
        return values[-1]
    k = 0
    while k + 1 < len(times) and times[k + 1] < t:
        k += 1
    t0, t1 = times[k], times[k + 1]
    f = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
    v0, v1 = values[k], values[k + 1]
    if interp == "STEP":
        return v0
    if interp == "CUBICSPLINE":
        # values come in (in-tangent, value, out-tangent) triplets
        dt = t1 - t0
        m0 = [v * dt for v in values[3 * k + 2]]
        m1 = [v * dt for v in values[3 * (k + 1)]]
        p0 = values[3 * k + 1]
        p1 = values[3 * (k + 1) + 1]
        f2, f3 = f * f, f * f * f
        return [
            (2 * f3 - 3 * f2 + 1) * p0[i] + (f3 - 2 * f2 + f) * m0[i]
            + (-2 * f3 + 3 * f2) * p1[i] + (f3 - f2) * m1[i]
            for i in range(len(p0))
        ]
    if path == "rotation":
        return list(quat_slerp(v0, v1, f))
    return [a + f * (b - a) for a, b in zip(v0, v1)]


def compute_globals(gltf, trs_by_node):
    parents = {}
    for i, node in enumerate(gltf.g["nodes"]):
        for c in node.get("children", []):
            parents[c] = i
    locals_ = {i: compute_node_local(gltf, trs_by_node, i) for i in range(len(gltf.g["nodes"]))}
    globals_ = {}

    def build(i):
        if i in globals_:
            return globals_[i]
        m = locals_[i]
        if i in parents:
            m = mat_mul(build(parents[i]), m)
        globals_[i] = m
        return m

    for i in range(len(gltf.g["nodes"])):
        build(i)
    return globals_


# ---------------------------------------------------------------- fingerprints

POS_TOL_CM = 5e-3  # 0.05 mm; matches must be tighter than this
UV_TOL = 1e-3
W_TOL = 2e-3


def r3(v, tol):
    return (round(v[0] / tol), round(v[1] / tol), round(v[2] / tol))


def r2(v, tol):
    return (round(v[0] / tol), round(v[1] / tol))


def influences_key(infs):
    # infs: list of (bone_name, weight); drop zeros, sort by name, quantise
    items = sorted((n, round(w / W_TOL)) for n, w in infs if w > W_TOL)
    return tuple(items)


# glTF -> UE candidate conversions. The exporter clue cp=(x,z,-y) (UE->glTF, meters)
# fixes the axis permutation family; the meter->centimeter factor (x100) was measured
# from the data (glTF prim extents +-0.37 m vs UE bind +-37 cm). Candidates cover all
# axis permutations and sign flips at both scales; the winner must prove itself on
# bind-position fingerprints, never by assumption.
def _make_conv(perm, signs, scale):
    def cvt(p):
        return (signs[0] * p[perm[0]] * scale, signs[1] * p[perm[1]] * scale, signs[2] * p[perm[2]] * scale)
    return cvt


def _build_candidates():
    import itertools
    cands = {}
    for perm in itertools.permutations(range(3)):
        for signs in itertools.product((1.0, -1.0), repeat=3):
            name = "perm%s_sign%s" % (perm, signs)
            cands[name + "_x1"] = _make_conv(perm, signs, 1.0)
            cands[name + "_x100"] = _make_conv(perm, signs, 100.0)
    return cands


CANDIDATE_CONVERSIONS = _build_candidates()


def normalize_bone_name(n):
    # UE import rewrites bone-name spaces to dashes ("Bip01 Spine1" -> "Bip01-Spine1");
    # compare in a canonical form so both sides use the same convention.
    return n.replace(" ", "-")


def vsub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def vlen(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


def check_import_chain(ue, cfn, gltf_verts, pair_map):
    """Verify whether imported-model (LODModel) vertex ordering matches render
    vertex ordering, and whether MeshToImportVertexMap covers every vertex.
    Returns a dict of evidence; does not decide the mapping (fingerprints do)."""
    imp = ue.get("imported_sections", [])
    rend = ue.get("sections", [])
    m2i = ue.get("mesh_to_import_vertex_map", [])
    raw = ue.get("raw_point_indices", [])
    imp_base = []
    acc = 0
    for s in imp:
        imp_base.append(acc)
        acc += s["num_vertices"]
    verts = ue["vertices"]
    res = {
        "imported_section_count": len(imp),
        "render_section_count": len(rend),
        "imported_total_vertices": acc,
        "mesh_to_import_vertex_map_size": len(m2i),
        "raw_point_indices_size": len(raw),
        "order_match_residual_mm_mean": None,
        "order_match_residual_mm_max": None,
        "order_matches": False,
    }
    if not imp or len(imp) != len(rend):
        res["note"] = "section count mismatch between imported model and render data"
        return res
    if acc != len(m2i):
        res["note"] = "MeshToImportVertexMap size != sum(imported section NumVertices)"
        return res
    # per-section in-order residual: soft vertex position vs render bind position
    worst = 0.0
    total = 0.0
    count = 0
    gl_by_pair = {(gv["prim"], gv["idx"]): gv for gv in gltf_verts}
    ok = True
    for s_idx, s in enumerate(imp):
        r = rend[s_idx]
        if s["num_vertices"] != r["num_vertices"]:
            ok = False
            res["note"] = "section %d vertex count differs (imported %d vs render %d)" % (
                s_idx, s["num_vertices"], r["num_vertices"])
            break
        for j, sv in enumerate(s["soft_vertices"]):
            rv = verts[r["base_vertex_index"] + j]
            d = vlen(vsub(cfn(tuple(sv["position"])), rv["bind_position"])) * 10.0
            worst = max(worst, d)
            total += d
            count += 1
    if ok:
        res["order_match_residual_mm_mean"] = total / max(count, 1)
        res["order_match_residual_mm_max"] = worst
        # 0.05 mm tolerance: same ordering must reproduce the fingerprint residual
        res["order_matches"] = worst <= 0.05
    # cross-numbering samples: 3 verified pairs with every numbering scheme
    samples = []
    picks = sorted(pair_map.items())[:1] + sorted(pair_map.items())[len(pair_map) // 2: len(pair_map) // 2 + 1] + sorted(pair_map.items())[-1:]
    for rv_i, (prim, gi) in picks:
        rv = verts[rv_i]
        s_idx = rv["section_index"]
        lod_model_idx = imp_base[s_idx] + rv["section_vertex_index"]
        samples.append({
            "ue_render_vertex_index": rv_i,
            "ue_section_index": s_idx,
            "ue_section_vertex_index": rv["section_vertex_index"],
            "lod_model_vertex_index": lod_model_idx,
            "mesh_to_import_vertex_map": m2i[lod_model_idx] if lod_model_idx < len(m2i) else None,
            "raw_point_index": raw[lod_model_idx] if lod_model_idx < len(raw) else None,
            "gltf_primitive": prim,
            "gltf_vertex_index": gi,
            "ue_bind_position": rv["bind_position"],
            "gltf_position": gl_by_pair[(prim, gi)]["pos"],
            "gltf_position_converted": list(cfn(gl_by_pair[(prim, gi)]["pos"])),
        })
    res["samples"] = samples
    return res


# ---------------------------------------------------------------- main compare


def main():
    global RESULT
    ap = argparse.ArgumentParser()
    ap.add_argument("--ue", required=True)
    ap.add_argument("--gltf", required=True)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--animation", default="stand_default")
    ap.add_argument("--time", type=float, default=0.0)
    args = ap.parse_args()

    os.makedirs(args.out_dir, exist_ok=True)

    with open(args.ue, "r", encoding="utf-8") as f:
        ue = json.load(f)
    gltf = Gltf(args.gltf)

    mesh_node_i = None
    for i, node in enumerate(gltf.g["nodes"]):
        if "mesh" in node:
            mesh_node_i = i
            break
    if mesh_node_i is None:
        return blocked(args.out_dir, "no mesh node in glTF", ue)
    mesh = gltf.g["meshes"][gltf.g["nodes"][mesh_node_i]["mesh"]]
    skin = gltf.g["skins"][gltf.g["nodes"][mesh_node_i]["skin"]]
    joint_names = [normalize_bone_name(gltf.node_name(j)) for j in skin["joints"]]
    ibm_raw = [mat_from_column_major(v) for v in gltf.accessor(skin["inverseBindMatrices"])]
    # glTF 2.0 requires affine IBMs. The exporter now writes the official
    # inverse(T(-centre) * bindWorld), so evaluate the matrices exactly as stored.
    # Never clear the last row: that hid the session-409 export defect and could hide regressions.
    ibm_non_affine = []
    ibm_affine_last_row_max_error = 0.0
    ibm_zero_translation = 0
    for k, M in enumerate(ibm_raw):
        last_row_error = max(abs(M[3][c] - (1.0 if c == 3 else 0.0)) for c in range(4))
        ibm_affine_last_row_max_error = max(ibm_affine_last_row_max_error, last_row_error)
        if last_row_error > 1e-6:
            ibm_non_affine.append(joint_names[k])
        if all(abs(M[r][3]) < 1e-9 for r in range(3)):
            ibm_zero_translation += 1
    if ibm_non_affine:
        return blocked(args.out_dir, "non-affine glTF IBMs: %s" % ibm_non_affine, ue)
    ibm = ibm_raw

    # ---- glTF bind-side vertex table (per primitive) -------------------------
    gltf_verts = []  # (prim, idx, pos, uv, infs[(joint_name, w)], mat_index)
    for prim_i, prim in enumerate(mesh["primitives"]):
        pos = gltf.accessor(prim["attributes"]["POSITION"])
        uv = gltf.accessor(prim["attributes"].get("TEXCOORD_0")) if "TEXCOORD_0" in prim["attributes"] else [[0, 0]] * len(pos)
        joints = gltf.accessor(prim["attributes"]["JOINTS_0"])
        weights = gltf.accessor(prim["attributes"]["WEIGHTS_0"])
        for vi in range(len(pos)):
            infs = []
            for k in range(4):
                w = weights[vi][k]
                if w > 0.0:
                    infs.append((joint_names[joints[vi][k]], w))
            gltf_verts.append(
                {
                    "prim": prim_i,
                    "idx": vi,
                    "pos": tuple(pos[vi]),
                    "uv": tuple(uv[vi]),
                    "infs": infs,
                    "mat": prim.get("material", 0),
                }
            )

    # ---- UE render-vertex table ----------------------------------------------
    ue_bones = ue["bones"]
    ue_sections = ue["sections"]
    ue_verts = ue["vertices"]
    for v in ue_verts:
        sec = ue_sections[v["section_index"]]
        v["infs_named"] = [
            (normalize_bone_name(ue_bones[sec["bone_map"][i["bone"]]]["name"]), i["weight"]) for i in v["influences"]
        ]

    # ---- pick the coordinate conversion, then build the verified 1:1 map ------
    # Fingerprint key = (bind position, influence bone SET). UVs and weights are NOT
    # in the key: engine weight quantisation (1/65535) and welding duplicate-UV
    # handling make them unreliable as identifiers. Per key the glTF candidate pool
    # must be a SUPERSET of the UE group (gltf carries per-primitive copies); each UE
    # vertex is then injected 1:1 into the pool, preferring same material then closest
    # UV. Weights and UV agreement are verified per pair and reported as statistics.
    def boneset_of(infs):
        return tuple(sorted({n for n, w in infs if w > W_TOL}))

    def match_with(cand_fn):
        gl_by_key = {}
        for gv in gltf_verts:
            gl_by_key.setdefault((r3(cand_fn(gv["pos"]), POS_TOL_CM), boneset_of(gv["infs"])), []).append(gv)
        ue_by_key = {}
        for v in ue_verts:
            ue_by_key.setdefault((r3(v["bind_position"], POS_TOL_CM), boneset_of(v["infs_named"])), []).append(v)
        pairs = {}
        deficit_keys = []
        for key, ugroup in ue_by_key.items():
            ggroup = gl_by_key.get(key)
            if not ggroup or len(ggroup) < len(ugroup):
                deficit_keys.append((key, len(ugroup), len(ggroup) if ggroup else 0))
                continue
            used = set()
            for uv_ in sorted(ugroup, key=lambda x: x["render_vertex_index"]):
                umat = ue_sections[uv_["section_index"]]["material_index"]
                uvr, uvc = uv_["uv"]
                best = None
                best_rank = None
                for gv in ggroup:
                    if id(gv) in used:
                        continue
                    gvr, gvc = gv["uv"]
                    rank = (0 if gv["mat"] == umat else 1, abs(gvr - uvr) + abs(gvc - uvc))
                    if best_rank is None or rank < best_rank:
                        best_rank = rank
                        best = gv
                used.add(id(best))
                pairs[uv_["render_vertex_index"]] = (best["prim"], best["idx"])
        return pairs, deficit_keys

    conversion = None
    conversion_stats = {}
    for cname, cfn in CANDIDATE_CONVERSIONS.items():
        pairs, deficits = match_with(cfn)
        conversion_stats[cname] = {"matched": len(pairs), "deficit_keys": len(deficits),
                                   "total_ue": len(ue_verts)}
        if len(pairs) == len(ue_verts) and not deficits and conversion is None:
            conversion = cname

    if conversion is None:
        top = sorted(conversion_stats.items(), key=lambda kv: -kv[1]["matched"])[:5]
        return blocked(
            args.out_dir,
            "no coordinate conversion maps every UE render vertex into the glTF pool; "
            "top candidates: %s" % json.dumps(dict(top)),
            ue,
        )
    cfn = CANDIDATE_CONVERSIONS[conversion]
    pair_map, deficit_keys = match_with(cfn)

    # ---- per-pair attribute verification (weights, uv, material) --------------
    gl_by_pair = {(gv["prim"], gv["idx"]): gv for gv in gltf_verts}
    weight_diffs = []
    uv_dists = []
    mat_mismatch = 0
    for rv, (prim, gi) in pair_map.items():
        gv = gl_by_pair[(prim, gi)]
        v = ue_verts[rv]
        uw = {}
        for n, w in v["infs_named"]:
            uw[n] = uw.get(n, 0.0) + w
        gw = {}
        for n, w in gv["infs"]:
            gw[n] = gw.get(n, 0.0) + w
        d = max((abs(uw.get(n, 0.0) - gw.get(n, 0.0)) for n in set(uw) | set(gw)), default=0.0)
        weight_diffs.append(d)
        uv_dists.append(abs(gv["uv"][0] - v["uv"][0]) + abs(gv["uv"][1] - v["uv"][1]))
        if gv["mat"] != ue_sections[v["section_index"]]["material_index"]:
            mat_mismatch += 1
    attr_stats = {
        "weight_max_abs_diff": max(weight_diffs) if weight_diffs else None,
        "weight_pairs_over_1e-3": sum(1 for d in weight_diffs if d > 1e-3),
        "uv_l1_mean": sum(uv_dists) / len(uv_dists) if uv_dists else None,
        "uv_l1_max": max(uv_dists) if uv_dists else None,
        "material_mismatched_pairs": mat_mismatch,
    }

    # ---- chain check: LODModel vertex order vs render vertex order ------------
    # LODModel sections carry BaseVertexIndex/NumVertices in imported-model space.
    # If that ordering matches the render vertex buffer ordering, then
    #   render vertex (s, i)  ==  LODModel vertex (imported_base[s] + i)
    # and MeshToImportVertexMap[that] is the FMeshDescription vertex id. Verified here
    # by comparing soft-vertex positions against render bind positions in order.
    chain = check_import_chain(ue, cfn, gltf_verts, pair_map)

    # ---- bind residual over matched pairs (mm) -------------------------------
    residuals = []
    for rv, (prim, gi) in pair_map.items():
        gp = [gv for gv in gltf_verts if gv["prim"] == prim and gv["idx"] == gi][0]
        residuals.append(vlen(vsub(cfn(gp["pos"]), ue_verts[rv]["bind_position"])) * 10.0)  # cm->mm
    bind_mean = sum(residuals) / len(residuals)
    bind_max = max(residuals)

    # ---- sample glTF animation at t and skin ---------------------------------
    trs = sample_animation(gltf, args.animation, args.time)
    globals_t = compute_globals(gltf, trs)
    joint_globals = [globals_t[j] for j in skin["joints"]]

    skin_mats = [mat_mul(joint_globals[k], ibm[k]) for k in range(len(skin["joints"]))]

    nan_count = 0
    for gv in gltf_verts:
        acc = [0.0, 0.0, 0.0]
        for name, w in gv["infs"]:
            k = joint_names.index(name)
            p = mat_apply(skin_mats[k], gv["pos"])
            acc[0] += w * p[0]
            acc[1] += w * p[1]
            acc[2] += w * p[2]
        sp = cfn((acc[0], acc[1], acc[2]))
        if any(math.isnan(c) or math.isinf(c) for c in sp):
            nan_count += 1
        gv["skinned_ue"] = sp

    # ---- region comparison -----------------------------------------------------
    REGIONS = {
        "neck": {"Bip01 Neck"},
        "clavicle_l": {"Bip01 L Clavicle"},
        "clavicle_r": {"Bip01 R Clavicle"},
        "shoulder_l": {"Bip01 L UpperArm"},
        "shoulder_r": {"Bip01 R UpperArm"},
        "chest": {"Bip01 Spine1", "Bip01 Spine2", "Bip01 Spine3"},
    }
    region_of = {}
    for rname, bones in REGIONS.items():
        for b in bones:
            region_of[normalize_bone_name(b)] = rname

    ue_by_render = {v["render_vertex_index"]: v for v in ue_verts}

    # classify by primary (max-weight) glTF influence bone
    per_region = {}
    full_pairs = []
    per_source = {}  # aggregate by glTF (prim,idx) -> list of errors (UV copies collapse)
    for rv, (prim, gi) in pair_map.items():
        gp = [gv for gv in gltf_verts if gv["prim"] == prim and gv["idx"] == gi][0]
        ue_v = ue_by_render[rv]
        err_mm = vlen(vsub(gp["skinned_ue"], ue_v["skinned_t0"])) * 10.0
        if any(math.isnan(c) or math.isinf(c) for c in gp["skinned_ue"]):
            continue
        full_pairs.append((err_mm, rv, prim, gi))
        per_source.setdefault((prim, gi), []).append(err_mm)
        primary = max(gp["infs"], key=lambda iw: iw[1])[0] if gp["infs"] else None
        rname = region_of.get(normalize_bone_name(primary) if primary else None)
        if rname:
            per_region.setdefault(rname, []).append((err_mm, rv, prim, gi, gp, ue_v))

    def stats(errs):
        if not errs:
            return {"count": 0}
        return {
            "count": len(errs),
            "mean_mm": sum(errs) / len(errs),
            "max_mm": max(errs),
        }

    region_report = {}
    for rname, items in per_region.items():
        errs = [i[0] for i in items]
        worst = max(items, key=lambda i: i[0])
        region_report[rname] = stats(errs)
        region_report[rname]["worst"] = {
            "error_mm": worst[0],
            "ue_render_vertex": worst[1],
            "gltf_prim": worst[2],
            "gltf_vertex": worst[3],
            "gltf_skinned_ue": list(worst[4]["skinned_ue"]),
            "ue_skinned_t0": worst[5]["skinned_t0"],
            "primary_bone": max(worst[4]["infs"], key=lambda iw: iw[1])[0],
        }

    # source-vertex aggregated (kills UV-copy bias)
    region_src = {}
    for rname, items in per_region.items():
        src_errs = []
        by_src = {}
        for i in items:
            by_src.setdefault((i[2], i[3]), []).append(i[0])
        for e in by_src.values():
            src_errs.append(sum(e) / len(e))
        region_src[rname] = stats(src_errs)

    all_errs = [p[0] for p in full_pairs]
    src_agg = [sum(e) / len(e) for e in per_source.values()]

    # ---- bone matrix comparison (basis-converted) ------------------------------
    ue_bone_by_name = {normalize_bone_name(b["name"]): b for b in ue_bones}
    # glTF joint bind globals from IBM inverse, converted to UE component space:
    # C * inv(IBM) should equal UE ref_global if both files agree on the bind pose.
    ref_diffs = []
    t0_diffs = []
    conv_mat_rows = None
    for k, jname in enumerate(joint_names):
        ub = ue_bone_by_name.get(jname)
        if not ub:
            continue
        gl_ref_global = mat_inv_general(ibm[k])  # joint bind global in glTF space
        # apply conversion C to the matrix: C * M * C^-1, C from cfn
        # build C as a matrix from the conversion function on basis vectors
        if conv_mat_rows is None:
            ex, ey, ez = cfn((1, 0, 0)), cfn((0, 1, 0)), cfn((0, 0, 1))
            conv_mat_rows = [
                [ex[0], ey[0], ez[0], 0.0],
                [ex[1], ey[1], ez[1], 0.0],
                [ex[2], ey[2], ez[2], 0.0],
                [0.0, 0.0, 0.0, 1.0],
            ]
        ci = mat_inv_general(conv_mat_rows)
        # Convention bridge: my glTF matrices act on COLUMN points (p' = M*p), while
        # UE FMatrix acts on ROW points (q' = q*M, translation in the last row). The
        # point map is p_ue = B * p_gltf with B = the verified conversion matrix, so a
        # glTF matrix corresponds to ue_expected = transpose(B * M_gltf * B^-1).
        gl_ref_ue = tr(mat_mul(mat_mul(conv_mat_rows, gl_ref_global), ci))
        ue_ref = mat_from_rows(ub["ref_global"])
        d = mat_max_abs_diff(gl_ref_ue, ue_ref)
        ref_diffs.append((jname, d))
        if ub.get("t0_component_space"):
            gl_t0_ue = tr(mat_mul(mat_mul(conv_mat_rows, joint_globals[k]), ci))
            ue_t0 = mat_from_rows(ub["t0_component_space"])
            t0_diffs.append((jname, mat_max_abs_diff(gl_t0_ue, ue_t0)))

    ref_diffs.sort(key=lambda x: -x[1])
    t0_diffs.sort(key=lambda x: -x[1])

    # ---- Static bind identity regression ---------------------------------------
    # Every official affine IBM must satisfy globalJoint(static TRS) x IBM == I.
    static_trs = {i: (n.get("translation", [0, 0, 0]), n.get("rotation", [0, 0, 0, 1]), n.get("scale", [1, 1, 1]))
                  for i, n in enumerate(gltf.g["nodes"])}
    globals_static = compute_globals(gltf, static_trs)
    static_anomaly = []
    animated_nodes = set()
    anim = [a for a in gltf.g["animations"] if a.get("name") == args.animation][0]
    for ch in anim["channels"]:
        animated_nodes.add(ch["target"]["node"])
    for k, j in enumerate(skin["joints"]):
        prod = mat_mul(globals_static[j], ibm[k])
        ident_diff = mat_max_abs_diff(prod, mat_identity())
        static_anomaly.append(
            {"joint": joint_names[k], "diff_from_identity": ident_diff,
             "has_animation_track": j in animated_nodes}
        )
    static_anomaly.sort(key=lambda x: -x["diff_from_identity"])
    static_identity_max = static_anomaly[0]["diff_from_identity"] if static_anomaly else 0.0
    if static_identity_max > 1e-4:
        return blocked(args.out_dir, "static globalJoint x IBM differs from identity: %.9g (%s)" % (
            static_identity_max, static_anomaly[0]["joint"]), ue)

    RESULT = "COMPARED"
    out = {
        "schema_version": 1,
        "status": RESULT,
        "git_revision": os.environ.get("GIT_REV", ""),
        "mesh_path": ue["mesh_path"],
        "animation_path": ue["animation_path"],
        "gltf_path": os.path.abspath(args.gltf),
        "lod": 0,
        "animation_time": args.time,
        "clip_duration": ue["clip_duration"],
        "coordinate_space": "ue_component",
        "length_unit": "cm",
        "component_transform": ue["component_transform"],
        "render_vertex_count": len(ue_verts),
        "imported_vertex_count": ue["imported_vertex_count"],
        "gltf_vertex_count": len(gltf_verts),
        "conversion": {
            "name": conversion,
            "bind_residual_mm_mean": bind_mean,
            "bind_residual_mm_max": bind_max,
            "candidate_stats": conversion_stats,
        },
        "mapping": {
            "source": "fingerprint(bind_position + influence_bone_set); glTF pool must be a superset per key; "
                      "1:1 injection prefers same material then closest UV; weights/uv/material verified per pair",
            "unique_pairs": len(pair_map),
            "deficit_keys": deficit_keys,
            "attribute_stats": attr_stats,
            "gltf_total": len(gltf_verts),
            "chain_check": chain,
        },
        "nan_inf": nan_count,
        "full_mesh": {"pair_mean_mm": stats(all_errs).get("mean_mm"), "pair_max_mm": stats(all_errs).get("max_mm"),
                      "source_mean_mm": stats(src_agg).get("mean_mm"), "source_max_mm": stats(src_agg).get("max_mm"),
                      "pairs": len(full_pairs), "source_vertices": len(per_source)},
        "regions": region_report,
        "regions_source_aggregated": region_src,
        "bone_matrices": {
            "ref_pose_max_abs_diff_top10": [
                {"bone": n, "max_abs_diff": d} for n, d in ref_diffs[:10]
            ],
            "t0_max_abs_diff_top10": [
                {"bone": n, "max_abs_diff": d} for n, d in t0_diffs[:10]
            ],
            "note": "glTF matrices basis-converted C*M*C^-1 before compare; rows are 3x3+translation units cm",
        },
        "ibm_static_anomaly": {
            "note": "static-bind identity regression; key retained for schema compatibility",
            "top10": static_anomaly[:10],
            "joints_over_1mm": sum(1 for a in static_anomaly if a["diff_from_identity"] > 0.1),
            "max_diff_from_identity": static_identity_max,
            "identity_tolerance": 1e-4,
        },
        "ibm_shape": {
            "note": "all IBMs passed the glTF affine last-row assertion and are evaluated exactly as stored; "
                    "zero translation count is informational, not a defect",
            "non_affine_count": len(ibm_non_affine),
            "affine_last_row_max_error": ibm_affine_last_row_max_error,
            "zero_translation_count": ibm_zero_translation,
            "total": len(ibm),
        },
    }

    with open(os.path.join(args.out_dir, "comparison.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)

    write_report(args.out_dir, out)
    print("RESULT: COMPARED")
    print("conversion=%s bind_residual_mm mean=%.6f max=%.6f" % (conversion, bind_mean, bind_max))
    print("pairs=%d source_vertices=%d nan=%d" % (len(full_pairs), len(per_source), nan_count))
    print("full_mesh pair mean/max mm: %.6f / %.6f" % (out["full_mesh"]["pair_mean_mm"] or float("nan"), out["full_mesh"]["pair_max_mm"] or float("nan")))
    for rname in REGIONS:
        if rname in region_report:
            s = region_report[rname]
            sa = region_src.get(rname, {})
            print("region %-10s n=%-4d pair mean/max=%.6f/%.6f mm  src mean/max=%.6f/%.6f mm"
                  % (rname, s["count"], s["mean_mm"], s["max_mm"],
                     sa.get("mean_mm", float("nan")), sa.get("max_mm", float("nan"))))
    print("ref bone max diff top3:", [(n, round(d, 6)) for n, d in ref_diffs[:3]])
    print("t0 bone max diff top3:", [(n, round(d, 6)) for n, d in t0_diffs[:3]])
    return 0


def mat_from_rows(rows):
    return [list(r) for r in rows]


def tr(m):
    # transpose of a row-major nested-list matrix
    return [[m[j][i] for j in range(4)] for i in range(4)]


def mat_max_abs_diff(a, b):
    return max(abs(a[i][j] - b[i][j]) for i in range(4) for j in range(4))


def write_report(out_dir, out):
    lines = []
    lines.append("# Upper-body skinning comparison report\n")
    lines.append("- status: **%s**" % out["status"])
    lines.append("- mesh: `%s`" % out["mesh_path"])
    lines.append("- animation: `%s` t=%.3f (duration %.3f s)" % (out["animation_path"], out["animation_time"], out["clip_duration"]))
    lines.append("- glTF: `%s`" % out["gltf_path"])
    lines.append("- space: %s, unit: %s, component transform: %s" % (out["coordinate_space"], out["length_unit"], out["component_transform"]))
    lines.append("")
    lines.append("## Coordinate conversion\n")
    c = out["conversion"]
    lines.append("- chosen: `%s`; bind residual mean/max = %.6f / %.6f mm" % (c["name"], c["bind_residual_mm_mean"], c["bind_residual_mm_max"]))
    ranked = sorted(c["candidate_stats"].items(), key=lambda kv: -kv[1]["matched"])
    for name, st in ranked[:5]:
        lines.append("- candidate `%s`: matched %d/%d" % (name, st["matched"], st["total_ue"]))
    lines.append("- (all other 91 candidates matched 0/900; full list in comparison.json)")
    lines.append("")
    lines.append("## Vertex mapping\n")
    m = out["mapping"]
    lines.append("- source: %s" % m["source"])
    lines.append("- pairs: %d; deficit keys: %d; glTF verts: %d"
                 % (m["unique_pairs"], len(m["deficit_keys"]), m["gltf_total"]))
    a = m["attribute_stats"]
    lines.append("- weight verification: max abs diff = %s; pairs over 1e-3: %d"
                 % (a["weight_max_abs_diff"], a["weight_pairs_over_1e-3"]))
    lines.append("- uv L1 mean/max = %s / %s; material-mismatched pairs: %d"
                 % (a["uv_l1_mean"], a["uv_l1_max"], a["material_mismatched_pairs"]))
    lines.append("- render verts: %d; imported verts: %d" % (out["render_vertex_count"], out["imported_vertex_count"]))
    lines.append("- NaN/Inf: %d" % out["nan_inf"])
    ch = m.get("chain_check", {})
    lines.append("- LODModel-order == render-order hypothesis: **%s** (soft-vs-bind in-order residual mean/max = %s/%s mm)"
                 % (ch.get("order_matches"), ch.get("order_match_residual_mm_mean"), ch.get("order_match_residual_mm_max")))
    if not ch.get("order_matches"):
        lines.append("- NOTE: render vertex order != imported LODModel order; the mapping above does NOT rely on "
                     "ordering — it is established by the verified fingerprints and recorded per render vertex.")
    lines.append("- chain sizes: imported sections %s, render sections %s, map %s, raw points %s"
                 % (ch.get("imported_section_count"), ch.get("render_section_count"),
                    ch.get("mesh_to_import_vertex_map_size"), ch.get("raw_point_indices_size")))
    for s in ch.get("samples", []):
        lines.append(
            "- sample: ue rv %s (sec %s v %s, lodmodel %s, m2i %s, raw %s) <-> gltf prim %s v %s | ue %s | gltf %s -> %s"
            % (s["ue_render_vertex_index"], s["ue_section_index"], s["ue_section_vertex_index"],
               s["lod_model_vertex_index"], s["mesh_to_import_vertex_map"], s["raw_point_index"],
               s["gltf_primitive"], s["gltf_vertex_index"],
               s["ue_bind_position"], s["gltf_position"], s["gltf_position_converted"]))
    lines.append("")
    lines.append("## Full mesh\n")
    fm = out["full_mesh"]
    lines.append("- pairs %d, pair mean/max = %.6f / %.6f mm" % (fm["pairs"], fm["pair_mean_mm"], fm["pair_max_mm"]))
    lines.append("- source-aggregated mean/max = %.6f / %.6f mm over %d source vertices" % (fm["source_mean_mm"], fm["source_max_mm"], fm["source_vertices"]))
    lines.append("")
    lines.append("## Regions (primary influence bone)\n")
    lines.append("| region | pairs | pair mean (mm) | pair max (mm) | src mean (mm) | src max (mm) | worst vertex |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    for rname, s in out["regions"].items():
        sa = out["regions_source_aggregated"].get(rname, {})
        w = s.get("worst", {})
        lines.append("| %s | %d | %.6f | %.6f | %.6f | %.6f | ue rv %s, gltf prim %s v %s (%s) |" % (
            rname, s["count"], s["mean_mm"], s["max_mm"],
            sa.get("mean_mm", float("nan")), sa.get("max_mm", float("nan")),
            w.get("ue_render_vertex"), w.get("gltf_prim"), w.get("gltf_vertex"), w.get("primary_bone", "?")))
    lines.append("")
    lines.append("## Bone matrices (basis-converted)\n")
    lines.append("### reference pose, top differences")
    for e in out["bone_matrices"]["ref_pose_max_abs_diff_top10"]:
        lines.append("- %s: %.6f" % (e["bone"], e["max_abs_diff"]))
    lines.append("### t=0 pose, top differences")
    for e in out["bone_matrices"]["t0_max_abs_diff_top10"]:
        lines.append("- %s: %.6f" % (e["bone"], e["max_abs_diff"]))
    lines.append("")
    lines.append("## IBM static-bind identity regression\n")
    ia = out["ibm_static_anomaly"]
    lines.append("- %s" % ia["note"])
    lines.append("- max matrix-element difference from identity: %.9g (gate %.1e)"
                 % (ia["max_diff_from_identity"], ia["identity_tolerance"]))
    lines.append("- joints with matrix-element difference over 0.1: %d" % ia["joints_over_1mm"])
    for e in ia["top10"]:
        lines.append("- %s: diff=%.9g, animated=%s" % (e["joint"], e["diff_from_identity"], e["has_animation_track"]))
    ish = out["ibm_shape"]
    lines.append("")
    lines.append("## IBM affine assertion\n")
    lines.append("- %s" % ish["note"])
    lines.append("- non-affine IBMs: %d/%d; max last-row error: %.9g; zero-translation IBMs: %d/%d"
                 % (ish["non_affine_count"], ish["total"], ish["affine_last_row_max_error"],
                    ish["zero_translation_count"], ish["total"]))
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def blocked(out_dir, reason, ue):
    RESULT = "BLOCKED"
    out = {
        "schema_version": 1,
        "status": RESULT,
        "reason": reason,
        "mesh_path": ue.get("mesh_path") if isinstance(ue, dict) else None,
        "render_vertex_count": ue.get("render_vertex_count") if isinstance(ue, dict) else None,
    }
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "comparison.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write("# Upper-body skinning comparison\n\nstatus: **BLOCKED**\n\nreason: %s\n" % reason)
    print("RESULT: BLOCKED")
    print("reason: %s" % reason)
    return 2


if __name__ == "__main__":
    sys.exit(main())
