"""LXJ-785: geometric contact audit between a staged character mesh and the fixed-source 103 scene.

Shared by Tools/audit_stage_contacts.py (gate) and Tools/fit_select_seats.py (constrained refit).
All inputs are read-only:
  * scene  = Assets/Moxiang/ue_import/creation_scene103_arch/*.gltf   (CN2025 103.stm groups, same
             geometry L_CharSelect / L_CharMake / L_Login import; world cm = (gx*100, gz*100, gy*100));
  * character = Saved/scratch/seat_anim/seated_{male,female}.gltf (Tools/prepare_seated_anims.py output:
             KINRIN base parts + every select clip, the same skeleton the game loads);
  * seat specs = the SELECT_SEAT_SPECS table + SelectSeatActorZ in Source/LingXuJie/LXJFrontEndModes.cpp
             and CAMERA_EYE in Tools/build_creation_scene.py (single source of truth, parsed strictly).

Contact definition (mesh-vs-mesh surface intersection): a character triangle edge that strictly crosses
a scene triangle means the two surfaces intersect -> the limb/body is inside or through that piece of
geometry.  Coplanar / resting contact is not a violation, so a palm resting on a tabletop passes; a hand
passing through a tabletop / apron / wall is reported.

Scene triangles are classified from the geometry itself (no hand-copied coordinates):
  * floor   (cat 1)  the big horizontal quad(s) of 103_floor00 at z < 50  -> FLOOR_Z (0.0464 cm... 0.046 cm)
  * cushion (cat 2)  103_daco01 / 103_light00 cloth+board triangles of the blue stools (centroid z < 62,
                     within CUSHION_RADIUS of a stool cushion top) -> soft seat: compression allowed
  * rigid   (cat 0)  everything else (tables top/apron/legs, pillars, walls, arch, other furniture)
"""
import base64
import glob
import json
import math
import os
import re
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PYLIBS = os.path.join(PROJECT, "Saved", "scratch", "pylibs312")
if _PYLIBS not in sys.path:
    sys.path.insert(0, _PYLIBS)
import numpy as np
SCENE_DIR = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "creation_scene103_arch")
SEATED_GLTF = os.path.join(PROJECT, "Saved", "scratch", "seat_anim", "seated_%s.gltf")
FRONTEND_CPP = os.path.join(PROJECT, "Source", "LingXuJie", "LXJFrontEndModes.cpp")
BUILD_SCRIPT = os.path.join(PROJECT, "Tools", "build_creation_scene.py")
CELL = 40.0  # cm, XY grid cell for scene triangles
CLOTH_SLUGS = ("103_daco01", "103_light00")   # blue stool cloth + wooden stool board
CUSHION_RADIUS = 30.0  # cm around a cushion-top centroid that still counts as the same stool
CUSHION_TOP_Z = (49.5, 52.5)  # cm, stool seat-top triangles (board 50.48 / cloth 50.85)
CUSHION_TOP_AREA = (500.0, 3000.0)  # cm^2, one stool-top triangle
CUSHION_BELOW = 62.0  # cm, stool cloth drape / frame stays below this
FLOOR_SINK_TOL = 1.0  # cm a character may dip below FLOOR_Z (sole thickness / grazing)
SUPPORT_TOL = 1.5     # cm above the floor still counts as standing on it
CUSHION_REST_TOL = 2.0  # cm above the stool cloth top still counts as standing on the cushion
CUSHION_SLAB_DOWN = 14.0  # cm below the stool cloth top: seated-contact slab for the butt-anchor rule
CUSHION_SLAB_UP = 8.0     # cm above
BUTT_OVERLAP_MIN = 20     # cushion-slab mesh vertices that must lie over the stool hull (butt on stool)
BUTT_MARGIN_MIN = 1.0     # cm inside the hull for the centroid of that overlap patch
REST_TOL = 3.5        # cm a limb resting ON a rigid surface may settle into it, dwell states
                      # (Before/AfterStop): fixed-source sit clips put the resting palm 1.1-2.5 cm below
                      # the 87 cm tabletop plane at the soles-root ActorZ - a resting contact, not a crossing
REST_TOL_TRANS = 10.0 # cm swept by the one-shot transition clips (After/Back) for a few frames: the
                      # fixed-source stand<->sit clips swing the female skirt hem (bones Bone15/Bone19)
                      # 8.9 cm through the table under-frame mid-transition (seat1 w297 f21-24); the old
                      # seat1 hand-through-apron sweep reached 11.1-12.5 cm and is still flagged
CONTENT_W, CONTENT_H = 1434.0, 894.0   # orig5_1440x900 client area (3,6)-(1437,900)
CONTENT_HFOV = 44.95                    # LXJ-784 PnP solve at the 1434x894 client
FIT_LANDMARKS = os.path.join(PROJECT, "Saved", "AgentScratch", "lxj606_fit", "fit_pose.py")


def _load_gltf_tris(path):
    g = json.load(open(path, encoding="utf-8"))
    bufs = []
    for b in g["buffers"]:
        uri = b["uri"]
        bufs.append(base64.b64decode(uri.split(",", 1)[1]) if uri.startswith("data:")
                    else open(os.path.join(os.path.dirname(path), uri), "rb").read())

    def acc(i):
        a = g["accessors"][i]; bv = g["bufferViews"][a["bufferView"]]
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        CT = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32}
        NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
        return np.frombuffer(bufs[bv["buffer"]], dtype=CT[a["componentType"]],
                             count=a["count"] * NC[a["type"]],
                             offset=off).reshape(a["count"], NC[a["type"]]).astype(np.float64)

    tris = []
    for me in g["meshes"]:
        for pr in me["primitives"]:
            P = acc(pr["attributes"]["POSITION"]); I = acc(pr["indices"]).reshape(-1, 3).astype(int)
            U = np.stack([P[:, 0] * 100.0, P[:, 2] * 100.0, P[:, 1] * 100.0], axis=-1)
            tris.append(U[I])
    return tris


def _ue(p):
    """glTF joint/vertex (m, z down) -> actor-local UE cm (z up), same mapping as the exporter."""
    return np.stack([p[..., 0] * 100.0, p[..., 1] * 100.0, -p[..., 2] * 100.0], axis=-1)


def _rotz(yaw_deg, v):
    a = math.radians(yaw_deg); c, s = math.cos(a), math.sin(a)
    return np.stack([v[..., 0] * c - v[..., 1] * s, v[..., 0] * s + v[..., 1] * c, v[..., 2]], axis=-1)


def _load_gltf_anim(path):
    """(gltf, accessor reader) for glTF with external .bin buffers (seated_*.gltf)."""
    g = json.load(open(path, encoding="utf-8"))
    base = os.path.dirname(path)
    bufs = [open(os.path.join(base, b["uri"]), "rb").read() for b in g["buffers"]]
    CT = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5125: np.uint32}
    NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}

    def acc(i):
        a = g["accessors"][i]
        bv = g["bufferViews"][a["bufferView"]]
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        comp = NC[a["type"]]
        dt = CT[a["componentType"]]
        stride = bv.get("byteStride", np.dtype(dt).itemsize * comp)
        buf = bufs[bv["buffer"]]
        if stride == np.dtype(dt).itemsize * comp:
            arr = np.frombuffer(buf, dtype=dt, count=a["count"] * comp, offset=off).reshape(a["count"], comp)
        else:
            arr = np.array([np.frombuffer(buf, dtype=dt, count=comp, offset=off + k * stride)
                            for k in range(a["count"])])
        return arr.astype(np.float64) if dt == np.float32 else arr

    return g, acc


def _trs(t, r, s):
    x, y, z, w = r
    R = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])
    M = np.eye(4)
    M[:3, :3] = R * np.array(s)[None, :]
    M[:3, 3] = t
    return M


class AnimModel:
    """Minimal glTF skeletal animation sampler (same math as Saved/AgentScratch/lxj606_fit/pose_lib.py,
    kept here so the preflight gate does not depend on scratch helpers)."""

    def __init__(self, path):
        g, acc = _load_gltf_anim(path)
        self.g = g; self.acc = acc
        self.nodes = g["nodes"]
        self.parent = {}
        for i, n in enumerate(self.nodes):
            for c in n.get("children", []):
                self.parent[c] = i
        self.local_default = [(np.array(n.get("translation", [0, 0, 0]), float),
                               np.array(n.get("rotation", [0, 0, 0, 1]), float),
                               np.array(n.get("scale", [1, 1, 1]), float)) for n in self.nodes]
        self.skin = g["skins"][0]
        self.joints = self.skin["joints"]
        self.joint_names = [self.nodes[j].get("name", str(j)) for j in self.joints]
        self.ibm = np.transpose(acc(self.skin["inverseBindMatrices"]).reshape(-1, 4, 4), (0, 2, 1))
        self.amap = {a.get("name"): a for a in g.get("animations", [])}
        self._anim_cache = {}

    def anim_data(self, anim):
        key = id(anim)
        if key not in self._anim_cache:
            chans = []
            for ch in anim["channels"]:
                s = anim["samplers"][ch["sampler"]]
                chans.append((ch["target"]["node"], ch["target"]["path"],
                              self.acc(s["input"]).reshape(-1), self.acc(s["output"])))
            self._anim_cache[key] = chans
        return self._anim_cache[key]

    def sample(self, anim, t):
        vals = {}
        for node, path, inp, outp in self.anim_data(anim):
            if t <= inp[0]:
                v = outp[0]
            elif t >= inp[-1]:
                v = outp[-1]
            else:
                k = int(np.searchsorted(inp, t)) - 1
                f = (t - inp[k]) / (inp[k + 1] - inp[k]) if inp[k + 1] > inp[k] else 0.0
                a, b = outp[k], outp[k + 1]
                if path == "rotation":
                    da = float(np.dot(a, b))
                    if da < 0:
                        b = -b; da = -da
                    da = min(1.0, da)
                    if da > 0.9995:
                        v = a + f * (b - a)
                    else:
                        th = math.acos(da)
                        v = (math.sin((1 - f) * th) * a + math.sin(f * th) * b) / math.sin(th)
                    v = v / np.linalg.norm(v)
                else:
                    v = a + f * (b - a)
            cur = vals.setdefault(node, [None, None, None])
            if path == "translation":
                cur[0] = v
            elif path == "rotation":
                cur[1] = v
            elif path == "scale":
                cur[2] = v
        return vals

    def world_matrices(self, name, t):
        anim = self.amap[name]
        local = [list(x) for x in self.local_default]
        for node, (tt, rr, ss) in self.sample(anim, t).items():
            if tt is not None:
                local[node][0] = tt
            if rr is not None:
                local[node][1] = rr
            if ss is not None:
                local[node][2] = ss
        world = [None] * len(self.nodes)

        def get(i):
            if world[i] is not None:
                return world[i]
            M = _trs(*local[i])
            if i in self.parent:
                M = get(self.parent[i]) @ M
            world[i] = M
            return M

        for i in range(len(self.nodes)):
            get(i)
        return world


def _convex_hull(points):
    """Andrew monotone chain: counter-clockwise XY convex hull of (n,2) points."""
    pts = sorted(set((round(float(x), 4), round(float(y), 4)) for x, y in points))
    if len(pts) <= 2:
        return np.array(pts)

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return np.array(lower[:-1] + upper[:-1])


def point_in_poly(poly, x, y):
    """Convex polygon (ccw or cw) containment; returns signed inside clearance in cm (+ inside)."""
    n = len(poly); s = 1e9
    area2 = 0.0
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]
        area2 += a[0] * b[1] - b[0] * a[1]
    orient = 1.0 if area2 > 0 else -1.0
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]
        ex, ey = b[0] - a[0], b[1] - a[1]
        el = math.hypot(ex, ey) or 1.0
        d = ((x - a[0]) * ey - (y - a[1]) * ex) / el * orient  # + inside
        s = min(s, -d)
    return s


class Scene:
    """103 scene triangles (world cm), classified, with an XY grid for edge-vs-triangle tests."""

    def __init__(self, scene_dir=SCENE_DIR):
        tris = []; slugs = []
        for path in sorted(glob.glob(os.path.join(scene_dir, "*.gltf"))):
            slug = os.path.splitext(os.path.basename(path))[0]
            for t in _load_gltf_tris(path):
                tris.append(t); slugs += [slug] * len(t)
        self.tris = np.concatenate(tris)
        self.slugs = np.array(slugs)
        self.grid = {}
        lo = self.tris[:, :, :2].min(axis=1); hi = self.tris[:, :, :2].max(axis=1)
        c0 = np.floor(lo / CELL).astype(int); c1 = np.floor(hi / CELL).astype(int)
        for i in range(len(self.tris)):
            for cx in range(c0[i, 0], c1[i, 0] + 1):
                for cy in range(c0[i, 1], c1[i, 1] + 1):
                    self.grid.setdefault((cx, cy), []).append(i)
        self.grid = {k: np.array(v, dtype=int) for k, v in self.grid.items()}
        self._classify()

    def _classify(self):
        C = self.tris.mean(axis=1)
        n = np.cross(self.tris[:, 1] - self.tris[:, 0], self.tris[:, 2] - self.tris[:, 0])
        self.centroids = C
        self.area = 0.5 * np.linalg.norm(n, axis=1)
        self.nz = n[:, 2] / (2.0 * self.area + 1e-9)
        self.normals = n / (2.0 * self.area[:, None] + 1e-9)  # unit normals (winding sign, |nz| is what we use)
        self.tri_zmax = self.tris[:, :, 2].max(axis=1)
        horiz = np.abs(self.nz) > 0.95
        floor_sel = (self.slugs == "103_floor00") & horiz & (self.area > 1e4) & (C[:, 2] < 50.0)
        if int(floor_sel.sum()) < 1:
            raise SystemExit("stage_contacts: 103_floor00 floor quad not found")
        self.floor_z = float(np.round(C[floor_sel, 2].mean(), 4))
        self.cat = np.zeros(len(self.tris), dtype=int)  # 0 rigid, 1 floor, 2 cushion
        self.cat[floor_sel] = 1
        soft = np.isin(self.slugs, CLOTH_SLUGS)
        top_sel = (soft & horiz & (C[:, 2] >= CUSHION_TOP_Z[0]) & (C[:, 2] <= CUSHION_TOP_Z[1])
                   & (self.area >= CUSHION_TOP_AREA[0]) & (self.area <= CUSHION_TOP_AREA[1]))
        top_idx = np.where(top_sel)[0]
        if len(top_idx) == 0:
            raise SystemExit("stage_contacts: no stool cushion-top triangles found")
        # cluster cushion tops into stools (single linkage, 30 cm)
        tc = C[top_idx]
        label = -np.ones(len(tc), dtype=int); stools = []
        for i in range(len(tc)):
            if label[i] >= 0:
                continue
            k = len(stools); stack = [i]; label[i] = k; members = []
            while stack:
                a = stack.pop(); members.append(a)
                for b in range(len(tc)):
                    if label[b] < 0 and np.hypot(*(tc[a, :2] - tc[b, :2])) < CUSHION_RADIUS:
                        label[b] = k; stack.append(b)
            stools.append(members)
        self.stools = []
        for members in stools:
            tids = top_idx[members]
            verts = self.tris[tids][:, :, :2].reshape(-1, 2)
            self.stools.append(dict(cx=float(verts[:, 0].mean()), cy=float(verts[:, 1].mean()),
                                    top_z=float(self.tris[tids][:, :, 2].max()),
                                    board_z=float(C[tids[self.slugs[tids] == "103_light00"], 2].max())
                                    if np.any(self.slugs[tids] == "103_light00") else None,
                                    hull=_convex_hull(verts), tris=tids))
        # cushion: soft cloth/board triangles below CUSHION_BELOW within CUSHION_RADIUS of a top centroid
        cand = np.where(soft & (C[:, 2] < CUSHION_BELOW) & (self.area < 4000.0))[0]
        if len(cand):
            d = np.hypot(C[cand, 0][:, None] - tc[:, 0][None, :], C[cand, 1][:, None] - tc[:, 1][None, :]).min(axis=1)
            self.cat[cand[d < CUSHION_RADIUS]] = 2

    def stool_at(self, x, y):
        """Index of the stool whose cushion-top hull contains (x, y) (with 3 cm margin), else None."""
        best = None; bd = 0.0
        for i, s in enumerate(self.stools):
            d = point_in_poly(s["hull"], x, y)
            if d > 3.0 and (best is None or d > bd):
                best = i; bd = d
        return best

    def nearest_stool(self, x, y):
        """Index of the stool whose cushion-top hull gives (x, y) the largest inside margin."""
        best = None; bm = -1e9
        for i, s in enumerate(self.stools):
            m = point_in_poly(s["hull"], x, y)
            if m > bm:
                best, bm = i, m
        return best

    def cushion_patch(self, V, stool):
        """(pts, margins): mesh vertices of the seat-contact slab around the stool cushion top and
        their hull margins (cm, + inside).  The butt anchor: the seated body must actually sit on
        the stool (>= BUTT_OVERLAP_MIN verts over the hull, overlap centroid inside the hull) -
        the actor root itself may sit off the cushion centre because the pose offsets the pelvis."""
        s = self.stools[stool]
        slab = (V[:, 2] > s["top_z"] - CUSHION_SLAB_DOWN) & (V[:, 2] < s["top_z"] + CUSHION_SLAB_UP)
        pts = V[slab]
        if len(pts) == 0:
            return pts, np.zeros(0)
        margins = np.array([point_in_poly(s["hull"], float(x), float(y)) for x, y in pts[:, :2]])
        return pts, margins

    def cross_edges(self, V, E):
        """Strict crossings of character edges E (m,2) on V (n,3) through scene triangles.

        Returns (edge_idx, tri_idx) arrays.  Segment-triangle Moeller-Trumbore; a segment shorter
        than 0.02 cm or grazing within 1e-4 of an endpoint is ignored (resting contact).
        """
        if len(E) == 0:
            return np.zeros(0, int), np.zeros(0, int)
        p0 = V[E[:, 0]]; p1 = V[E[:, 1]]
        mid = (p0 + p1) * 0.5
        cell = np.floor(mid[:, :2] / CELL).astype(int)
        hit_e = []; hit_t = []
        order = np.lexsort((cell[:, 1], cell[:, 0]))
        cs = cell[order]
        breaks = np.r_[0, np.where(np.any(cs[1:] != cs[:-1], axis=1))[0] + 1, len(order)]
        for bi in range(len(breaks) - 1):
            idx = order[breaks[bi]:breaks[bi + 1]]
            tris = self.grid.get((int(cs[breaks[bi], 0]), int(cs[breaks[bi], 1])))
            if tris is None:
                continue
            T = self.tris[tris]
            A = p0[idx][:, None, :]; D = (p1[idx] - p0[idx])[:, None, :]
            e1 = T[None, :, 1] - T[None, :, 0]
            e2 = T[None, :, 2] - T[None, :, 0]
            Pv = np.cross(D, e2)
            det = (e1 * Pv).sum(-1)
            ok = np.abs(det) > 1e-7
            inv = np.zeros_like(det); inv[ok] = 1.0 / det[ok]
            Tv = A - T[None, :, 0]
            u = (Tv * Pv).sum(-1) * inv
            Qv = np.cross(Tv, e1)
            v = (D * Qv).sum(-1) * inv
            t = (e2 * Qv).sum(-1) * inv
            hit = ok & (u >= -1e-5) & (v >= -1e-5) & (u + v <= 1 + 1e-5) & (t > 1e-4) & (t < 1 - 1e-4)
            ii, jj = np.nonzero(hit)
            for a, b in zip(ii, jj):
                hit_e.append(int(idx[a])); hit_t.append(int(tris[b]))
        return np.array(hit_e, dtype=int), np.array(hit_t, dtype=int)

    def rigid_pairs(self, V, E):
        """(edge_idx, tri_idx) restricted to rigid (cat 0) scene triangles."""
        he, ht = self.cross_edges(V, E)
        if len(he) == 0:
            return he, ht
        keep = self.cat[ht] == 0
        return he[keep], ht[keep]

    def pair_depth(self, V, E, he, ht):
        """Penetration depth (cm) of each crossing pair against its scene triangle.

        Horizontal rigid surfaces (|nz| > 0.95: tabletop, shelf): depth = how far the below-side
        endpoint of the crossing edge lies under the surface plane (a palm resting on the tabletop
        that dips 1-2 cm is shallow; a limb passing through has a deep below-side endpoint).
        Other rigid surfaces (apron, legs, column, wall): the 103 meshes are double-sided (front and
        back shells), so the winding normal cannot say which side is solid; depth = max over the two
        edge endpoints of min(|distance to plane|, tri_top_z - z) - a limb that dips only a few cm
        under the edge of a tabletop skirt (the skirt's top is the tabletop) is resting, a limb
        buried in an apron / column reaches both large plane distance and deep below the tri top.
        """
        if len(he) == 0:
            return np.zeros(0)
        p0 = V[E[he, 0]]; p1 = V[E[he, 1]]
        T0 = self.tris[ht, 0]; N = self.normals[ht]
        d0 = ((p0 - T0) * N).sum(1); d1 = ((p1 - T0) * N).sum(1)
        horiz = np.abs(N[:, 2]) > 0.95
        hz = T0[:, 2]
        dh0 = np.where(p0[:, 2] < hz, hz - p0[:, 2], 0.0)
        dh1 = np.where(p1[:, 2] < hz, hz - p1[:, 2], 0.0)
        depth_h = np.maximum(dh0, dh1)
        zmax = self.tri_zmax[ht]
        v0 = np.minimum(np.abs(d0), np.maximum(zmax - p0[:, 2], 0.0))
        v1 = np.minimum(np.abs(d1), np.maximum(zmax - p1[:, 2], 0.0))
        depth_v = np.maximum(v0, v1)
        return np.where(horiz, depth_h, depth_v)

    def rigid_contact(self, V, E, rest_tol=REST_TOL):
        """Rigid-surface contact report: deep crossings (depth > rest_tol) vs shallow resting ones.

        Also reports cushion (soft stool cloth/board) crossings, which are allowed and only counted.
        """
        empty = dict(edges=0, deep=0, deep_max=0.0, pen=0.0, rest=0, rest_max=0.0, cushion=0,
                     he=np.zeros(0, int), ht=np.zeros(0, int), depth=np.zeros(0), deep_mask=np.zeros(0, bool))
        he, ht = self.cross_edges(V, E)
        if len(he) == 0:
            return empty
        cat = self.cat[ht]
        cushion = int(len(np.unique(he[cat == 2])))
        keep = cat == 0
        he = he[keep]; ht = ht[keep]
        if len(he) == 0:
            out = dict(empty); out["cushion"] = cushion
            return out
        depth = self.pair_depth(V, E, he, ht)
        deep = depth > rest_tol
        return dict(edges=int(len(set(he.tolist()))), deep=int(deep.sum()),
                    deep_max=float(depth[deep].max()) if deep.any() else 0.0,
                    pen=float(np.maximum(depth - rest_tol, 0.0).sum()),
                    rest=int((~deep).sum()), rest_max=float(depth[~deep].max()) if (~deep).any() else 0.0,
                    cushion=cushion, he=he, ht=ht, depth=depth, deep_mask=deep)


def parse_specs():
    """Parse SELECT_SEAT_SPECS, SelectSeatActorZ and CAMERA_EYE from source (fail loudly on drift)."""
    text = open(FRONTEND_CPP, encoding="utf-8").read()
    m = re.search(r"const FSelectSeatSpec SELECT_SEAT_SPECS\[\] = \{(.*?)\n\t\};", text, re.S)
    if not m:
        raise SystemExit("stage_contacts: SELECT_SEAT_SPECS table not found")
    rows = re.findall(
        r'\{\s*FVector\(([-\d.]+)f,\s*([-\d.]+)f,\s*([-\d.]+)f\),\s*'
        r'FVector\(([-\d.]+)f,\s*([-\d.]+)f,\s*([-\d.]+)f\),\s*([\d.]+)f,\s*(true|false),\s*(true|false),\s*'
        r'TEXT\("(\w+)"\),\s*TEXT\("(\w+)"\),\s*TEXT\("(\w+)"\),\s*TEXT\("(\w+)"\),\s*([-\d.]+)f,\s*([-\d.]+)f\s*\}',
        m.group(1))
    if len(rows) != 5:
        raise SystemExit("stage_contacts: parsed %d seat rows, expected 5" % len(rows))
    specs = []
    for i, r in enumerate(rows):
        specs.append(dict(index=i, seat=(float(r[0]), float(r[1])), lookat=(float(r[3]), float(r[4]), float(r[5])),
                          seat_top_z=float(r[6]), face_camera=(r[7] == "true"), standing=(r[8] == "true"),
                          clips=dict(Before=r[9], After=r[10], AfterStop=r[11], Back=r[12]),
                          male_off=float(r[13]), female_off=float(r[14])))
    z = re.search(r"float SelectSeatActorZ\(.*?\n\t\{(.*?)\n\t\}", text, re.S)
    if not z:
        raise SystemExit("stage_contacts: SelectSeatActorZ not found")
    zb = z.group(1)
    # LXJ-785: exactly two branches - (1) the floor-sit SeatTopZ <= 1 branch (m257/w257) and
    # (2) the final return shared by the standing clips and the stool sits (soles 94.1 / 95.9 cm
    # below the root).  A third per-stool formula would be a drift: fail loudly.
    rets = [(mm.start(), float(mm.group(1)), float(mm.group(2))) for mm in re.finditer(
        r"return \(Sex == SEX_FEMALE \? ([\d.]+)f : ([\d.]+)f\) \* HeightScale", zb)]
    fi = zb.find("SeatTopZ <= 1.f")
    if len(rets) != 2 or fi < 0 or not (fi < rets[0][0] < fi + 260) or rets[1][0] < rets[0][0]:
        raise SystemExit("stage_contacts: SelectSeatActorZ constants not parsed (expected floor-sit branch + "
                         "shared standing/stool soles return, found %d returns)" % len(rets))
    zformula = dict(floor_female=rets[0][1], floor_male=rets[0][2],
                    soles_female=rets[1][1], soles_male=rets[1][2])
    cam = re.search(r"^CAMERA_EYE = \(([-\d.]+), ([-\d.]+), ([-\d.]+)\)",
                    open(BUILD_SCRIPT, encoding="utf-8").read(), re.M)
    if not cam:
        raise SystemExit("stage_contacts: CAMERA_EYE not found in build_creation_scene.py")
    cam_eye = (float(cam.group(1)), float(cam.group(2)), float(cam.group(3)))
    return specs, zformula, cam_eye


def facing_yaw(seat, target):
    return math.degrees(math.atan2(target[0] - seat[0], -(target[1] - seat[1])))


def base_yaw(spec, cam_eye):
    return facing_yaw(spec["seat"], cam_eye) if spec["face_camera"] else facing_yaw(spec["seat"], spec["lookat"])


def seat_placement(spec, zformula, cam_eye, sex, height_scale=1.0):
    base = base_yaw(spec, cam_eye)
    yaw = base + (spec["female_off"] if sex == "female" else spec["male_off"])
    if not spec["standing"] and spec["seat_top_z"] <= 1.0:
        z = (zformula["floor_female"] if sex == "female" else zformula["floor_male"]) * height_scale
    else:
        # standing on the floor (m302/w302) and sitting on a stool (m290/m294/m298): soles below root
        z = (zformula["soles_female"] if sex == "female" else zformula["soles_male"]) * height_scale
    return spec["seat"][0], spec["seat"][1], z, yaw


def parse_camera():
    """Select camera from Tools/build_creation_scene.py + the LXJ-784 PnP content projection."""
    text = open(BUILD_SCRIPT, encoding="utf-8").read()
    eye = re.search(r"^CAMERA_EYE = \(([-\d.]+), ([-\d.]+), ([-\d.]+)\)", text, re.M)
    tgt = re.search(r"^CAMERA_TARGET = \(([-\d.]+), ([-\d.]+), ([-\d.]+)\)", text, re.M)
    if not (eye and tgt):
        raise SystemExit("stage_contacts: CAMERA_EYE/CAMERA_TARGET not found")
    e = tuple(float(eye.group(i)) for i in (1, 2, 3))
    t = tuple(float(tgt.group(i)) for i in (1, 2, 3))
    dx, dy, dz = t[0] - e[0], t[1] - e[1], t[2] - e[2]
    yaw = math.degrees(math.atan2(dy, dx))
    pitch = math.degrees(math.atan2(dz, math.hypot(dx, dy)))
    return dict(eye=e, yaw=yaw, pitch=pitch, hfov=CONTENT_HFOV, cw=CONTENT_W, ch=CONTENT_H)


def project(cam, pts):
    """World points (n,3) -> content pixel coords (1434x894) of the orig5 reference frame."""
    y = math.radians(cam["yaw"]); p = math.radians(cam["pitch"])
    fv = np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)])
    r = np.array([-math.sin(y), math.cos(y), 0.0]); u = np.cross(fv, r)
    d = np.asarray(pts, float) - np.array(cam["eye"])
    z = d @ fv
    xs = math.tan(math.radians(cam["hfov"]) / 2.0); ys = xs * cam["ch"] / cam["cw"]
    return np.stack([cam["cw"] / 2 + (d @ r) / z * (cam["cw"] / 2) / xs,
                     cam["ch"] / 2 - (d @ u) / z * (cam["ch"] / 2) / ys], axis=-1)


def load_landmarks():
    """LXJ-606 landmark pixels (LXJ604 coords) -> content coords (x-3, y-30): {seat: dict(names, q, w, sex, clip)}."""
    sys.path.insert(0, os.path.dirname(FIT_LANDMARKS))
    import fit_pose as F
    out = {}
    for i, s in F.SEATS.items():
        names = list(s["lm"].keys())
        q = np.array([[s["lm"][n][0] - 3.0, s["lm"][n][1] - 30.0] for n in names], float)
        w = np.array([s["lm"][n][2] for n in names], float)
        out[i] = dict(sex=s["sex"], clip=s["clip"], names=names, q=q, w=w)
    return out


class Character:
    """One sex's seated glTF: skeleton, primitives and precomputed edges (local-space pose cache)."""

    def __init__(self, sex):
        self.sex = sex
        path = SEATED_GLTF % sex
        if not os.path.exists(path):
            raise SystemExit("stage_contacts: %s missing - run py Tools/prepare_seated_anims.py" % path)
        self.m = AnimModel(path)
        g, acc = self.m.g, self.m.acc
        self.prims = []
        edges = {}
        base = 0
        for me in g["meshes"]:
            for pr in me["primitives"]:
                J = acc(pr["attributes"]["JOINTS_0"]).astype(int)
                W = acc(pr["attributes"]["WEIGHTS_0"]).astype(np.float64)
                P = acc(pr["attributes"]["POSITION"]).astype(np.float64)
                I = acc(pr["indices"]).reshape(-1, 3).astype(int)
                self.prims.append((J, W, P))
                for a, b, c in I:
                    for u, v in ((a, b), (b, c), (c, a)):
                        edges.setdefault((min(u + base, v + base), max(u + base, v + base)), None)
                base += len(P)
        self.edges = np.array(list(edges.keys()), dtype=int)
        self._times = {}
        self._pose = {}
        self._ids = {n: i for i, n in enumerate(self.m.joint_names)}

    def clip_times(self, clip):
        if clip not in self._times:
            an = self.m.amap[clip]
            best = None
            for ch in an["channels"]:
                s = an["samplers"][ch["sampler"]]
                inp = self.m.acc(s["input"]).reshape(-1)
                if best is None or len(inp) > len(best):
                    best = inp
            self._times[clip] = np.unique(best)
        return self._times[clip]

    def frames(self, clip, count):
        times = self.clip_times(clip)
        n = len(times)
        if count >= n:
            return list(range(n))
        if count <= 1:
            return [0]
        return sorted(set(int(round(i * (n - 1) / (count - 1))) for i in range(count)))

    def local_vertices(self, clip, frame):
        """Skinned vertices in actor-local cm (z up, yaw 0) at one clip frame (cached)."""
        key = (clip, frame)
        if key not in self._pose:
            times = self.clip_times(clip)
            t = float(times[min(max(frame, 0), len(times) - 1)])
            world = self.m.world_matrices(clip, t)
            JM = np.zeros((len(self.m.joints), 4, 4))
            for j, node in enumerate(self.m.joints):
                JM[j] = world[node] @ self.m.ibm[j]
            out = []
            for J, W, P in self.prims:
                Pw = np.zeros_like(P)
                for c in range(4):
                    jm = JM[J[:, c]]
                    Pw += W[:, c:c + 1] * (np.einsum("nij,nj->ni", jm[:, :3, :3], P) + jm[:, :3, 3])
                out.append(_ue(Pw))
            self._pose[key] = np.concatenate(out)
        return self._pose[key]

    def joint_local(self, clip, frame, names):
        """Joint positions (k,3) in actor-local cm at one clip frame."""
        times = self.clip_times(clip)
        t = float(times[min(max(frame, 0), len(times) - 1)])
        world = self.m.world_matrices(clip, t)
        P = np.array([world[self.m.joints[self._ids[n]]][:3, 3] for n in names])
        return _ue(P)

    def world_vertices(self, clip, frame, placement, build_scale=1.0, height_scale=1.0):
        """World vertices (cm) for one clip frame at placement (x, y, z, yaw_deg)."""
        V = self.local_vertices(clip, frame) * np.array([build_scale, build_scale, height_scale])
        x, y, z, yaw = placement
        return _rotz(yaw, V) + np.array([x, y, z])
