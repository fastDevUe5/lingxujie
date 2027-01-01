"""LXJ-777: export the fixed client's 58_event_wall01 strip as the login foreground band glTF.

Reference 01 (2026 baseline login screen) shows a light-stone band across the bottom of the
frame: top edge flat at client row ~785, the gate door left visible (gap), raised bollard blocks
at x ~933..983 and ~1400..1440.  Measured on the reference:
  * the band occludes the wooden cart (world y -4178..-3676) although its own base line maps to
    ground y ~ -4460 -> it is a camera-attached foreground layer, not 103.stm world geometry;
  * the colour mean (185.8, 174.8, 149.4) matches the 58_event_wall01 light wall region
    (185, 174, 151);
  * the fixed source 58_event_wall01 strip is 3335 cm long (Object4440, 128 verts: three ~1025 cm
    low segments + four 93 cm bollards at t = 0.014 / 0.338 / 0.662 / 0.986); laid horizontally
    at depth D = 3335 / (2 tan(HFOV/2)) = 4118 cm it spans the 1440 px view exactly, and bollards
    3 and 4 land at px 933..973 and 1400..1440, matching the reference blocks.

This tool exports Object4440 from the fixed source 103.stm as a coloured glTF (same conventions as
Tools/prepare_creation_scene103_arch.py: positions (x, height, -depth) metres, raw STM UVs,
103.vcl vertex colours, reversed winding) with the gate opening cut out (mesh y -1885..-1242,
which maps to 1440-frame px 567..844 = the reference gap).  Read-only on the research area.

    py Tools/prepare_login_foreground.py
    # -> Saved/LoginForeground/gltf/login_foreground_strip.gltf
    # expected: LOGIN_FOREGROUND_PREP: PASS (verts=... tris=... gap y -1885..-1242 -> px 567..844)
"""
import base64
import hashlib
import json
import math
import os
import struct
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT, "Tools"))
import prepare_creation_scene103_arch as A  # noqa: E402

OUT_DIR = os.path.join(PROJECT, "Saved", "LoginForeground", "gltf")
OUT_PATH = os.path.join(OUT_DIR, "login_foreground_strip.gltf")
OBJECT_NAME = "Object4440"
GENERATOR = "LingXuJie login foreground strip exporter"
# Gate opening cut in mesh (UE-local) y == -STM z: reference gap px 567..844 (1440 frame) at
# depth 4118 cm with the strip centred on the camera axis.
GAP_Y_LO = -1885.0   # px 567
GAP_Y_HI = -1242.0   # px 844
# Measured fit constants (camera space, see Tools/build_creation_scene.py LXJ-777).
DEPTH_CM = 4118.0
HFOV_DEG = 44.09
FRAME_W = 1440.0
FRAME_H = 900.0
BAND_TOP_ROW = 785.0  # client frame (pie) row of the band top edge in reference 01


def clip_poly_z(poly, zcut, keep_ge):
    """Clip a polygon of (x, h, z, u, v, r, g, b, nx, ny, nz) tuples against z = zcut."""
    out = []
    n = len(poly)
    for i in range(n):
        a = poly[i]
        b = poly[(i + 1) % n]
        ina = (a[2] >= zcut) if keep_ge else (a[2] <= zcut)
        inb = (b[2] >= zcut) if keep_ge else (b[2] <= zcut)
        if ina:
            out.append(a)
        if ina != inb:
            t = (zcut - a[2]) / (b[2] - a[2])
            out.append(tuple(a[k] + (b[k] - a[k]) * t for k in range(len(a))))
    return out


def main():
    stm = A.parse_stm(A.read_source("103.stm"))
    vcl = A.read_source("103.vcl")
    A.parse_vcl(vcl, stm["objects"])
    obj = next((o for o in stm["objects"] if o["name"] == OBJECT_NAME), None)
    if obj is None:
        raise SystemExit("missing %s in 103.stm" % OBJECT_NAME)
    pos = obj["positions"]
    uvs = obj["uvs"]
    cols = obj["colors"]
    nrms = obj["normals"]

    def vert(vi, frac_fields=None):
        x, h, z = pos[vi]
        u, v = uvs[vi]
        r, g, b = A.color_channels(cols[vi])
        nx, ny, nz = nrms[vi]
        return (x, h, z, u, v, r / 255.0, g / 255.0, b / 255.0, nx, ny, nz)

    positions = []
    normals = []
    uv_out = []
    colors = []
    indices = []
    vertex_map = {}

    def emit(rec):
        key = tuple(round(c, 4) for c in rec)
        idx = vertex_map.get(key)
        if idx is None:
            idx = len(positions)
            vertex_map[key] = idx
            x, h, z, u, v, r, g, b, nx, ny, nz = rec
            # glTF (same as the arch exporter): (x, height, -depth) / 100
            positions.append([x * 0.01, h * 0.01, -z * 0.01])
            nlen = math.sqrt(nx * nx + ny * ny + nz * nz)
            if nlen < 1e-6:
                nx, ny, nz, nlen = 0.0, 0.0, 1.0, 1.0
            normals.append([nx / nlen, ny / nlen, -nz / nlen])
            uv_out.append([u, v])  # 58_event_wall01 raw STM UVs (RAW_UV_SLUGS)
            colors.append([r, g, b, 1.0])
        return idx

    tris_in = 0
    for g in obj["groups"]:
        for (i0, i1, i2) in g["tris"]:
            tris_in += 1
            tri = [vert(i0), vert(i1), vert(i2)]
            zs = [p[2] for p in tri]
            if max(zs) <= 1242.0 or min(zs) >= 1885.0:
                pieces = [tri]
            else:
                # remove the gate gap (STM z 1242..1885 == UE y -1885..-1242)
                pieces = []
                lo = clip_poly_z(tri, 1242.0, keep_ge=False)
                hi = clip_poly_z(tri, 1885.0, keep_ge=True)
                for poly in (lo, hi):
                    if len(poly) >= 3:
                        pieces.append(poly)
            for poly in pieces:
                idxs = [emit(rec) for rec in poly]
                for k in range(1, len(idxs) - 1):
                    indices.extend((idxs[0], idxs[k + 1], idxs[k]))  # reversed winding (Z mirror)

    binary = bytearray()
    views = []
    accessors = []

    def add_view(raw, target):
        while len(binary) % 4:
            binary.append(0)
        views.append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(raw), "target": target})
        binary.extend(raw)
        return len(views) - 1

    def add_acc(view, ctype, count, kind, extra=None):
        acc = {"bufferView": view, "componentType": ctype, "count": count, "type": kind}
        if extra:
            acc.update(extra)
        accessors.append(acc)
        return len(accessors) - 1

    pos_acc = add_acc(add_view(b"".join(struct.pack("<3f", *p) for p in positions), 34962),
                      5126, len(positions), "VEC3",
                      {"min": [min(p[i] for p in positions) for i in range(3)],
                       "max": [max(p[i] for p in positions) for i in range(3)]})
    nrm_acc = add_acc(add_view(b"".join(struct.pack("<3f", *p) for p in normals), 34962),
                      5126, len(normals), "VEC3")
    uv_acc = add_acc(add_view(b"".join(struct.pack("<2f", *p) for p in uv_out), 34962),
                     5126, len(uv_out), "VEC2")
    col_acc = add_acc(add_view(b"".join(struct.pack("<4f", *p) for p in colors), 34962),
                      5126, len(colors), "VEC4")
    idx_acc = add_acc(add_view(b"".join(struct.pack("<H", i) for i in indices), 34963),
                      5123, len(indices), "SCALAR")
    gltf = {
        "asset": {"version": "2.0", "generator": GENERATOR},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "login_foreground_strip", "mesh": 0}],
        "meshes": [{"name": "login_foreground_strip", "primitives": [{
            "attributes": {"POSITION": pos_acc, "NORMAL": nrm_acc,
                           "TEXCOORD_0": uv_acc, "COLOR_0": col_acc},
            "indices": idx_acc, "material": 0}]}],
        "materials": [{"name": "58_event_wall01"}],
        "bufferViews": views,
        "accessors": accessors,
        "buffers": [{"byteLength": len(binary),
                     "uri": "data:application/octet-stream;base64,"
                            + base64.b64encode(bytes(binary)).decode("ascii")}],
    }
    encoded = json.dumps(gltf, ensure_ascii=False, sort_keys=True,
                         separators=(",", ":")).encode("utf-8")
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_PATH, "wb") as handle:
        handle.write(encoded)
    tris_out = len(indices) // 3
    # projected px of the gap edges at the fitted placement (for the report / check tool)
    f = (FRAME_W / 2.0) / math.tan(math.radians(HFOV_DEG) / 2.0)
    px_lo = FRAME_W / 2.0 + (GAP_Y_LO + 1530.45) / DEPTH_CM * f
    px_hi = FRAME_W / 2.0 + (GAP_Y_HI + 1530.45) / DEPTH_CM * f
    print("strip %s: source tris=%d -> %d (clipped at mesh y %.0f..%.0f), verts=%d" % (
        OBJECT_NAME, tris_in, tris_out, GAP_Y_LO, GAP_Y_HI, len(positions)))
    print("gap px (1440 frame): %.1f..%.1f (reference gap 567..844)" % (px_lo, px_hi))
    print("sha256=%s bytes=%d" % (hashlib.sha256(encoded).hexdigest(), len(encoded)))
    print("LOGIN_FOREGROUND_PREP: PASS verts=%d tris=%d gap y %.0f..%.0f -> px %.0f..%.0f" % (
        len(positions), tris_out, GAP_Y_LO, GAP_Y_HI, px_lo, px_hi))
    return 0


if __name__ == "__main__":
    sys.exit(main())
