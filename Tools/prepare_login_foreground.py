"""LXJ-778: rebuild the login bottom foreground layer ("石台沿带 + 花瓣地面") from the static
content of the reference login screens 01 / 02 / 04.

Evidence behind this approach (see Docs/reports/LXJ-778-login-foreground-ref-strip.md):
  * reference 01/02/04 (owner 2026-12-26 captures of the 2026 baseline client) show, at the bottom
    of the 1440x900 client frame, a full-width stone ledge band (rows ~786..800) with a petal-strewn
    floor in front of it down to the login bar (rows ~800..823).  The band + floor occlude the world
    scene everywhere (cart legs, grass, slabs) except the gate-door cut-out (px ~566..845, where the
    floor starts right under the door bottom, row ~791).
  * fitting the visible floor against the fixed source's Tile_103_floor01 / Tile_58_00 at every
    world scale (100..6400 cm, 8 dihedral x 64 phases) gives pink correlation <= 0.36 and the
    reference floor has no 200 cm tiling period (horizontal autocorrelation has no peak at the
    100..110 px tile period our HFL ground material produces) -> the strip is not the 103.hfl
    ground; it is a foreground layer of the original login screen (2026 Map.pak is blocked, no
    matching asset exists in the readable fixed source) -> new-client foreground layer, replicated
    from the static reference pixels (D47/D48, prototype period; replace before release).
  * rows 786..823 + rows 824..899 are static across 01/02/04 (mean abs diff 0.5..0.8); the falling
    petals differ.  Per-pixel median over the three aligned client frames removes the animated
    petals and keeps the static ledge/floor/petals.

Outputs (not versioned):
  * Assets/UI/login_foreground/T_LoginForegroundRef.png   1440x140 RGBA, rows 760..899 of the
       1440x900 client frame: RGB = median of the aligned references, A = 255 from the measured
       ledge top edge (per-column; gate-door gap px 566..845 from row 786) down, else 0; rows
       824..899 are a plain floor tone (they sit behind the 76 px login bar at 1440x900).
  * Saved/LoginForeground/gltf/login_foreground_quad.gltf  camera-local quad at X = 800 cm that
       covers the full width and rows 760..900 of the 1440x900 frame (HFOV 44.09, f = 1778.8 px):
       Y = +-(720/f)*X, Z = -(row-450)/f*X; UV u = px/1440, v = (row-760)/140.

Pure Python (no PIL / numpy): py Tools/prepare_login_foreground.py
    # expected: LOGIN_FOREGROUND_PREP: PASS strip=1440x140 quad=...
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
REF_DIR = os.path.join(PROJECT, "Docs", "reference", "login_flow")
OUT_PNG_DIR = os.path.join(PROJECT, "Assets", "UI", "login_foreground")
OUT_PNG = os.path.join(OUT_PNG_DIR, "T_LoginForegroundRef.png")
OUT_GLTF_DIR = os.path.join(PROJECT, "Saved", "LoginForeground", "gltf")
OUT_GLTF = os.path.join(OUT_GLTF_DIR, "login_foreground_quad.gltf")
FRAME_W, FRAME_H = 1440, 900
# Client area of each reference window: (left, top, right, bottom) in window pixels (right/bottom
# exclusive).  Measured from the full-width login bars: 01 cols 5..1438 rows 27..920, 02 cols
# 3..1436 rows 28..920, 04 cols 2..1433 rows 23..916.
REFERENCES = (
    ("01_server_list.png", "14c8feebb08cb084b93e7897629d33512e1c70525d80804e1ce7666c4e902c8b",
     (5, 27, 1439, 921)),
    ("02_login_dialog.png", "8b2f12c2a1244d07bde1bd796685f3aa5fd910c58e4449e06bf09562e5127310",
     (3, 28, 1437, 921)),
    ("04_second_password.png", "a3b0420fb7deeef352d751d7fe9f75645c190a7743a6344412f958651996144c",
     (2, 23, 1436, 917)),
)
STRIP_TOP_ROW = 760          # first row of the strip texture (rows 760..899 = 140 rows)
STRIP_ROWS = 140
BAR_TOP_ROW = 824            # UMG login bar top row at 1440x900 (rows 824..899)
GAP_COLS = (566, 845)        # gate-door cut-out: floor starts at row 786 here
BAND_TOP_MAX_ROW = 790
QUAD_DEPTH_CM = 800.0        # camera-local depth of the quad (> weather flower far range ~688 cm)
HFOV_DEG = 44.09
F_PX = (FRAME_W / 2.0) / math.tan(math.radians(HFOV_DEG) / 2.0)


def read_png_rgba(path):
    """Minimal PNG reader: 8-bit RGBA/RGB, non-interlaced (the reference screenshots)."""
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("not a PNG: %s" % path)
    pos = 8
    width = height = None
    color_type = None
    idat = bytearray()
    while pos < len(data):
        length, = struct.unpack_from(">I", data, pos)
        kind = data[pos + 4:pos + 8]
        payload = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, depth, color_type, _comp, _filt, interlace = struct.unpack(">IIBBBBB", payload)
            if depth != 8 or interlace != 0 or color_type not in (2, 6, 3):
                raise SystemExit("unsupported PNG %s: depth=%d color=%d interlace=%d"
                                 % (path, depth, color_type, interlace))
        elif kind == b"PLTE":
            palette = payload
        elif kind == b"IDAT":
            idat.extend(payload)
        elif kind == b"IEND":
            break
    raw = zlib.decompress(bytes(idat))
    channels = {2: 3, 6: 4, 3: 1}[color_type]
    stride = width * channels
    out = bytearray(width * height * 4)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        ft = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if ft == 1:
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 0xFF
        elif ft == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ft == 3:
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ft == 4:
            for i in range(stride):
                a = line[i - channels] if i >= channels else 0
                b = prev[i]
                c = prev[i - channels] if i >= channels else 0
                pa = abs(b - c)
                pb = abs(a - c)
                pc = abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                line[i] = (line[i] + pr) & 0xFF
        elif ft != 0:
            raise SystemExit("bad PNG filter %d" % ft)
        row = y * width * 4
        if channels == 4:
            out[row:row + width * 4] = line
        elif channels == 3:
            for x in range(width):
                out[row + x * 4] = line[x * 3]
                out[row + x * 4 + 1] = line[x * 3 + 1]
                out[row + x * 4 + 2] = line[x * 3 + 2]
                out[row + x * 4 + 3] = 255
        else:
            for x in range(width):
                idx = line[x] * 3
                out[row + x * 4] = palette[idx]
                out[row + x * 4 + 1] = palette[idx + 1]
                out[row + x * 4 + 2] = palette[idx + 2]
                out[row + x * 4 + 3] = 255
        prev = line
    return width, height, out


def align_frame(width, height, rgba, box):
    """Crop the client box and bilinearly resample to 1440x900 RGB floats (list of 3 ints/pixel)."""
    l, t, r, b = box
    cw, ch = min(r, width) - l, min(b, height) - t
    out = [None] * (FRAME_W * FRAME_H)
    xs = []
    for x in range(FRAME_W):
        fx = (x + 0.5) * cw / FRAME_W - 0.5
        x0 = int(fx) if fx >= 0 else -1
        if x0 < 0:
            x0 = 0
        x1 = min(cw - 1, x0 + 1)
        xs.append((x0, x1, fx - x0 if x0 != x1 else 0.0))
    for y in range(FRAME_H):
        fy = (y + 0.5) * ch / FRAME_H - 0.5
        y0 = int(fy) if fy >= 0 else 0
        y1 = min(ch - 1, y0 + 1)
        wy = fy - y0 if y0 != y1 else 0.0
        if y0 < 0:
            y0 = 0
        row0 = (t + y0) * width * 4 + l * 4
        row1 = (t + y1) * width * 4 + l * 4
        base = y * FRAME_W
        for x in range(FRAME_W):
            x0, x1, wx = xs[x]
            o00 = row0 + x0 * 4
            o01 = row0 + x1 * 4
            o10 = row1 + x0 * 4
            o11 = row1 + x1 * 4
            w00 = (1 - wx) * (1 - wy)
            w01 = wx * (1 - wy)
            w10 = (1 - wx) * wy
            w11 = wx * wy
            out[base + x] = (
                int(round(rgba[o00] * w00 + rgba[o01] * w01 + rgba[o10] * w10 + rgba[o11] * w11)),
                int(round(rgba[o00 + 1] * w00 + rgba[o01 + 1] * w01 + rgba[o10 + 1] * w10 + rgba[o11 + 1] * w11)),
                int(round(rgba[o00 + 2] * w00 + rgba[o01 + 2] * w01 + rgba[o10 + 2] * w10 + rgba[o11 + 2] * w11)),
            )
    return out


def encode_png(width, height, rgba):
    def chunk(tag, payload):
        return (struct.pack(">I", len(payload)) + tag + payload +
                struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF))
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        raw.extend(rgba[y * stride:(y + 1) * stride])
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def is_stone(r, g, b):
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    return lum > 128 and (g - b) >= 12 and (r - b) >= 22 and (r - g) < 30 and g > 100


def column_tops(median_px):
    """Per-column top row of the ledge band (measured by the light-stone classifier)."""
    def px(x, y):
        return median_px[y * FRAME_W + x]
    stone = [[False] * FRAME_W for _ in range(FRAME_H)]
    for y in range(756, 816):
        row = median_px[y * FRAME_W:(y + 1) * FRAME_W]
        srow = stone[y]
        for x in range(FRAME_W):
            r, g, b = row[x]
            srow[x] = is_stone(r, g, b)
    closed = [[stone[y][x] or (stone[y - 1][x] and stone[y + 1][x]) for x in range(FRAME_W)]
              for y in range(FRAME_H)]
    tops = [788] * FRAME_W
    for x in range(FRAME_W):
        if GAP_COLS[0] <= x <= GAP_COLS[1]:
            tops[x] = 786
            continue
        runs = []
        start = None
        for y in range(756, 816):
            if closed[y][x]:
                if start is None:
                    start = y
            else:
                if start is not None:
                    runs.append((start, y - 1))
                    start = None
        if start is not None:
            runs.append((start, 815))
        candidates = [run for run in runs if run[1] >= 790 and (run[1] - run[0]) >= 1]
        if not candidates:
            continue
        candidates.sort(key=lambda run: (run[0], -run[1]))
        tops[x] = max(760, min(800, candidates[0][0]))
    # fill narrow notches (classifier misses at petal / grass / bevel pixels): a column whose top
    # is far below its 9-column neighbourhood median takes the neighbourhood value
    filled = tops[:]
    for x in range(FRAME_W):
        if GAP_COLS[0] <= x <= GAP_COLS[1]:
            continue
        window = sorted(tops[max(0, x - 4):min(FRAME_W, x + 5)])
        local = window[len(window) // 2]
        if filled[x] > local + 2:
            filled[x] = local
        if filled[x] > BAND_TOP_MAX_ROW:
            filled[x] = 788   # classifier miss in shadowed stone columns -> band top row
    # 5-column median smoothing (removes single-column noise, keeps the blocks / corner slab)
    smooth = filled[:]
    for x in range(FRAME_W):
        window = sorted(filled[max(0, x - 2):min(FRAME_W, x + 3)])
        smooth[x] = window[len(window) // 2]
    return smooth


def write_gltf():
    f = F_PX
    depth = QUAD_DEPTH_CM
    x_cm = depth
    y_cm = (FRAME_W / 2.0) / f * depth          # half width at depth
    z_top = -(STRIP_TOP_ROW - FRAME_H / 2.0) / f * depth
    z_bot = -(STRIP_TOP_ROW + STRIP_ROWS - FRAME_H / 2.0) / f * depth
    # UE camera-local (X fwd, Y right, Z up) -> glTF: the UE glTF import maps glTF (x, y, z) to
    # UE (x, z, y) (see Assets/Map/scene103/103_arch_colors.json axes), so the inverse is
    # glTF = (UE_x, UE_z, UE_y) / 100.  (UE_x, UE_z, -UE_y) renders mirrored in Y -- measured
    # LXJ-778: the first quad showed the right corner slab at the left edge.)
    def gl(x, y, z):
        return [x / 100.0, z / 100.0, y / 100.0]
    tl = gl(x_cm, -y_cm, z_top)   # px 0, row 760
    tr = gl(x_cm, y_cm, z_top)    # px 1440, row 760
    bl = gl(x_cm, -y_cm, z_bot)   # px 0, row 900
    br = gl(x_cm, y_cm, z_bot)    # px 1440, row 900
    positions = [tl, tr, bl, br]
    normals = [[-1.0, 0.0, 0.0]] * 4   # UE (-1,0,0) faces the camera -> glTF (-1,0,0)
    uvs = [[0.0, 0.0], [1.0, 0.0], [0.0, 1.0], [1.0, 1.0]]
    colors = [[1.0, 1.0, 1.0, 1.0]] * 4
    # triangles CCW seen from the camera side (normal -x = toward the camera), same rule as the
    # arch exporter (winding agrees with the exported normals)
    indices = [0, 2, 1, 1, 2, 3]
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
                      5126, 4, "VEC3",
                      {"min": [min(p[i] for p in positions) for i in range(3)],
                       "max": [max(p[i] for p in positions) for i in range(3)]})
    nrm_acc = add_acc(add_view(b"".join(struct.pack("<3f", *n) for n in normals), 34962), 5126, 4, "VEC3")
    uv_acc = add_acc(add_view(b"".join(struct.pack("<2f", *u) for u in uvs), 34962), 5126, 4, "VEC2")
    col_acc = add_acc(add_view(b"".join(struct.pack("<4f", *c) for c in colors), 34962), 5126, 4, "VEC4")
    idx_acc = add_acc(add_view(b"".join(struct.pack("<H", i) for i in indices), 34963), 5123, 6, "SCALAR")
    gltf = {
        "asset": {"version": "2.0", "generator": "LingXuJie login foreground strip exporter (LXJ-778)"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "login_foreground_quad", "mesh": 0}],
        "meshes": [{"name": "login_foreground_quad", "primitives": [{
            "attributes": {"POSITION": pos_acc, "NORMAL": nrm_acc,
                           "TEXCOORD_0": uv_acc, "COLOR_0": col_acc},
            "indices": idx_acc, "material": 0}]}],
        "materials": [{"name": "login_foreground_ref", "doubleSided": True}],
        "bufferViews": views,
        "accessors": accessors,
        "buffers": [{"byteLength": len(binary),
                     "uri": "data:application/octet-stream;base64,"
                            + base64.b64encode(bytes(binary)).decode("ascii")}],
    }
    os.makedirs(OUT_GLTF_DIR, exist_ok=True)
    encoded = json.dumps(gltf, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    with open(OUT_GLTF, "wb") as handle:
        handle.write(encoded)
    return positions, encoded


def main():
    frames = []
    for file_name, expected_sha, box in REFERENCES:
        path = os.path.join(REF_DIR, file_name)
        if not os.path.exists(path):
            raise SystemExit("missing reference %s" % path)
        digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
        if digest != expected_sha:
            raise SystemExit("reference sha mismatch %s: %s != %s" % (file_name, digest, expected_sha))
        width, height, rgba = read_png_rgba(path)
        print("  read %s %dx%d -> client box %s" % (file_name, width, height, box))
        frames.append(align_frame(width, height, rgba, box))
    # per-pixel median over the three aligned frames
    median_px = [None] * (FRAME_W * FRAME_H)
    for i in range(FRAME_W * FRAME_H):
        a = frames[0][i]
        b = frames[1][i]
        c = frames[2][i]
        median_px[i] = (sorted((a[0], b[0], c[0]))[1], sorted((a[1], b[1], c[1]))[1],
                        sorted((a[2], b[2], c[2]))[1])
    tops = column_tops(median_px)
    # plain floor tone for the rows behind the 76 px login bar (824..899): averaged over the
    # non-petal floor pixels of rows 806..823 instead of replicating a row (no petal stripes)
    samples = []
    for y in range(806, 824):
        for x in range(0, FRAME_W, 4):
            r, g, b = median_px[y * FRAME_W + x]
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            if 120 < lum < 190 and (r - g) < 25 and (g - b) < 20:
                samples.append((r, g, b))
    fill = tuple(int(round(sum(s[i] for s in samples) / float(len(samples)))) for i in range(3))
    # compose the 1440x140 RGBA strip (rows 760..899)
    rgba = bytearray(FRAME_W * STRIP_ROWS * 4)
    for y in range(STRIP_ROWS):
        src_row = STRIP_TOP_ROW + y
        dst = y * FRAME_W * 4
        if src_row >= BAR_TOP_ROW:
            for x in range(FRAME_W):
                o = dst + x * 4
                rgba[o] = fill[0]
                rgba[o + 1] = fill[1]
                rgba[o + 2] = fill[2]
                rgba[o + 3] = 255
            continue
        src = median_px[src_row * FRAME_W:(src_row + 1) * FRAME_W]
        for x in range(FRAME_W):
            r, g, b = src[x]
            o = dst + x * 4
            rgba[o] = r
            rgba[o + 1] = g
            rgba[o + 2] = b
            rgba[o + 3] = 255 if src_row >= (tops[x] - 1) else 0
    os.makedirs(OUT_PNG_DIR, exist_ok=True)
    png = encode_png(FRAME_W, STRIP_ROWS, rgba)
    with open(OUT_PNG, "wb") as handle:
        handle.write(png)
    positions, gltf_bytes = write_gltf()
    covered = sum(1 for x in range(FRAME_W) if tops[x] <= BAND_TOP_MAX_ROW)
    print("strip top rows: min=%d max=%d (columns <=%d: %d), gap %s -> row 786, bar fill=%s" % (
        min(tops), max(tops), BAND_TOP_MAX_ROW, covered, GAP_COLS, fill))
    print("png %s sha256=%s bytes=%d" % (OUT_PNG, hashlib.sha256(png).hexdigest(), len(png)))
    print("gltf %s sha256=%s bytes=%d" % (OUT_GLTF, hashlib.sha256(gltf_bytes).hexdigest(), len(gltf_bytes)))
    print("LOGIN_FOREGROUND_PREP: PASS strip=%dx%d rows %d..%d quad depth=%.0fcm corners=%s" % (
        FRAME_W, STRIP_ROWS, STRIP_TOP_ROW, STRIP_TOP_ROW + STRIP_ROWS - 1, QUAD_DEPTH_CM,
        [[round(v, 3) for v in p] for p in (positions[0], positions[3])]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
