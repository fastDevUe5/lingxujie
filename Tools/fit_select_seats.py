"""LXJ-785: contact-constrained refit of the select seat placements (SELECT_SEAT_SPECS).

Why: the LXJ-606/784 seat placements were fitted from 2D landmarks only; at the fixed-source desk/stool
geometry some arms/hands land inside the fixed-source tables (seat0/1/2) and the seat-3 stander overlaps
the 103 column.  This tool optimises each seat's (x, y, male yaw, female yaw) with

    objective = landmark RMS(orig5 landmarks, true select camera, reference clip, best loop frame,
                             weighted 2D-similarity residual - the LXJ-784 measure)
              + PEN_RIGID * (rigid scene-triangle crossings over sampled frames of all four state clips,
                             both sexes, Tools/stage_contacts.py rules)
              + PEN_HULL  * (seat outside the fixed-source stool cushion-top hull)
              + small move regulariser

so the placement is simultaneously as close as possible to the orig5 landmark fit and free of rigid
penetration.  The tool only prints the proposed SELECT_SEAT_SPECS rows / yaw offsets (it never edits
source); Tools/audit_stage_contacts.py is the gate that must then pass.

LXJ-787: the landmark residual uses the game's real body-height semantics - HeightScale s in
[0.9, 1.1] (FLXJCharacterDef::HeightScale) stretches the character's vertical axis only and the
actor Z is SelectSeatActorZ * s (so the soles stay on the floor).  The LXJ-785/786 fit scaled the
joints uniformly about the origin at a fixed actor Z, which let the optimiser float the body above
the floor to fit landmarks (seat4 s=0.91 = +9.1 cm, seat0 s=0.88 = +11.5 cm) and inflated the
residuals.  Contact penalties stay on the default body (HeightScale 1.0), like the audit gate.

    py Tools/fit_select_seats.py --seats 0,1,2          # proposed rows for the chosen seats
    py Tools/fit_select_seats.py --seats 3 --coarse     # extra yaw starts (seat 3 has no landmark fit for w302)
"""
import argparse
import math
import os
import subprocess
import sys

_PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PYLIBS = os.path.join(_PROJECT, "Saved", "scratch", "pylibs312")  # cp312 wheels (numpy/scipy)
if _PYLIBS not in sys.path:
    sys.path.insert(0, _PYLIBS)
try:
    import numpy  # noqa: F401
    import scipy  # noqa: F401
except Exception:  # engine Python 3.11 cannot load the cp312 wheels: re-exec under Python 3.12
    _cands = [os.environ.get("LXJ_IMG_PY", ""),
              os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Python", "Python312", "python.exe")]
    for _c in _cands:
        if _c and os.path.exists(_c) and os.path.normcase(_c) != os.path.normcase(sys.executable):
            sys.exit(subprocess.run([_c, os.path.abspath(__file__)] + sys.argv[1:]).returncode)
    print("fit_select_seats: numpy/scipy unavailable here and no Python 3.12 found (set LXJ_IMG_PY)")
    sys.exit(2)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_contacts as SC  # noqa: E402
import numpy as np  # noqa: E402  (after SC adds Saved/scratch/pylibs312)
from scipy.optimize import minimize  # noqa: E402

SCALES = np.linspace(0.90, 1.10, 21)  # HeightScale grid = FLXJCharacterDef::HeightScale() range (0.9..1.1)
PEN_RIGID = 8.0     # objective units (px-equivalent) per rigid crossing edge
PEN_DEPTH = 0.8     # per cm of excess penetration depth beyond REST_TOL (smooth guide to clearance)
PEN_HULL = 6.0      # per cm outside the stool cushion-top hull
MOVE_REG = 0.004    # per cm moved / per degree turned (tie-break: prefer staying on the stool centre)


class SeatProblem:
    def __init__(self, spec, zformula, cam_eye, scene, chars, lm, camera):
        self.spec = spec
        self.idx = spec["index"]
        self.zf = zformula
        self.cam_eye = cam_eye
        self.scene = scene
        self.chars = chars
        self.camera = camera
        self.p0 = [spec["seat"][0], spec["seat"][1]]
        self.z = {sex: SC.seat_placement(spec, zformula, cam_eye, sex)[2] for sex in ("male", "female")}
        self.yaw0 = {sex: SC.seat_placement(spec, zformula, cam_eye, sex)[3] for sex in ("male", "female")}
        # seat 3: there is no female landmark fit (orig5 row 4 is the male m302); the old female offset
        # 35.6 (abs yaw -107.5) is a LXJ-605/606 leftover that turns w302 into the column.  Seats
        # 0/1/2/4 all face both sexes the same way, so start the female yaw at the male fitted yaw.
        self.yaw_old = dict(self.yaw0)
        if spec["standing"] and spec["seat_top_z"] <= 1.0:
            self.yaw0["female"] = self.yaw0["male"]
            self.spec = dict(spec)
            self.spec["female_off"] = self.spec["male_off"]
        self.base0 = SC.base_yaw(spec, cam_eye)
        self.ref_sex = lm[self.idx]["sex"]
        self.ref_slot = spec["clips"]["Before"]
        self.ref_clip = ("w" if self.ref_sex == "female" else "m") + self.ref_slot
        self.lm_names = [n for n in lm[self.idx]["names"] if n in chars[self.ref_sex]._ids]
        keep = [i for i, n in enumerate(lm[self.idx]["names"]) if n in self.lm_names]
        self.q = lm[self.idx]["q"][keep]
        self.w = lm[self.idx]["w"][keep]
        self.wsum = float(self.w.sum())
        ch = chars[self.ref_sex]
        nf = len(ch.clip_times(self.ref_clip))
        self.L = np.stack([ch.joint_local(self.ref_clip, f, self.lm_names) for f in range(nf)])
        # constraint frames: loop phases + transition mid points, both sexes
        self.frames = {}
        for sex in ("male", "female"):
            chs = chars[sex]
            items = []
            # Before: 7 loop phases (the hand sweeping over a tabletop peaks between coarse phases: seat1
            # m294 f38 4.0 cm); After/Back: dense transition samples (the sit<->stand one-shots sweep the
            # hand / skirt hem past the table edges mid-way: seat1 m295 f24, w297 f21-24, seat3 w305 f43)
            for state, fracs in (("Before", (0.0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9)),
                                 ("After", (0.0, 0.15, 0.3, 0.45, 0.6)),
                                 ("AfterStop", (0.0, 0.5)), ("Back", (0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0))):
                clip = ("w" if sex == "female" else "m") + spec["clips"][state]
                n = len(chs.clip_times(clip))
                tol = SC.REST_TOL if state in ("Before", "AfterStop") else SC.REST_TOL_TRANS
                for fr in sorted(set(int(round(f * (n - 1))) for f in fracs)):
                    items.append((state, clip, fr, chs.local_vertices(clip, fr), tol))
            self.frames[sex] = items
        self.stool = scene.stool_at(*self.p0) if spec["seat_top_z"] > 1.0 else None
        if spec["seat_top_z"] > 1.0 and self.stool is None:
            self.stool = scene.nearest_stool(*self.p0)
        # butt anchor: local xy offset (pose frame) of the contact patch the seated body puts on the
        # stool cushion (same slab / hull-overlap selection as the audit R4 rule)
        self.butt_local = None
        if self.stool is not None:
            chs = chars[self.ref_sex]
            pl0 = SC.seat_placement(spec, zformula, cam_eye, self.ref_sex)
            V0 = chs.world_vertices(self.ref_clip, 0, pl0)
            pts, marg = scene.cushion_patch(V0, self.stool)
            sel = pts[marg > -2.0]
            if len(sel) >= SC.BUTT_OVERLAP_MIN:
                loc = SC._rotz(-pl0[3], sel - np.array([pl0[0], pl0[1], 0.0]))
                self.butt_local = loc[:, :2].mean(axis=0)
            if self.butt_local is None:
                raise SystemExit("fit_select_seats: seat %d has no butt patch on stool %d" % (self.idx, self.stool))

    def landmark_details(self, x, y, yaw):
        """(rms, s, frame, proj) for the direct landmark residual (px) with the reference body height free.

        LXJ-787: the reference roster characters carry their own Height slider, and the game applies it
        as FLXJCharacterDef::HeightScale() in [0.9, 1.1]: the character's vertical axis is stretched by s
        (component scale (Build, Height, Build); stage_contacts.Character.world_vertices scales z by
        height_scale) and the actor Z is SelectSeatActorZ * s.  The earlier fit scaled the joints about
        the origin at a fixed actor Z (feet pushed under the floor, so the grid could not use s > 1 and
        the residual was inflated: seat2 20.2 px at s~1.01 vs 11.8 px at HeightScale 1.10).  Only the
        height s and the loop frame are free; the projected joints must land ON the orig5 pixels."""
        z = self.z[self.ref_sex]
        R = SC._rotz(yaw, self.L)                                # (nf, k, 3) local joints, rotation only
        best = (1e9, None, None, None)
        for s in SCALES:
            Rs = R * np.array([1.0, 1.0, s])
            sp = SC.project(self.camera, Rs + np.array([x, y, z * s]))
            rms = np.sqrt((self.w[None] * ((sp - self.q[None]) ** 2).sum(2)).sum(1) / self.wsum)
            k = int(rms.argmin())
            if rms[k] < best[0]:
                best = (float(rms[k]), float(s), k, sp[k])
        return best

    def landmark_rms(self, x, y, yaw):
        return self.landmark_details(x, y, yaw)[0]

    def rigid_edges(self, x, y, yaw, sex):
        """(deep crossing edges, depth penalty cm) over the sampled constraint frames.

        deep = edges crossing a rigid triangle deeper than the state tolerance (REST_TOL dwell /
        REST_TOL_TRANS transition); pen = sum of the excess depth (continuous guide to clearance)."""
        ch = self.chars[sex]
        n = 0
        pen = 0.0
        pos = np.array([x, y, self.z[sex]])
        for state, clip, fr, Vl, tol in self.frames[sex]:
            V = SC._rotz(yaw, Vl) + pos
            rep = self.scene.rigid_contact(V, ch.edges, rest_tol=tol)
            n += rep["deep"]
            pen += rep["pen"]
        return n, pen

    def scan_all(self, v):
        """Exhaustive scan: every frame of every clip, both sexes -> list of violating frames.

        Cutting-plane step: the optimiser only samples a fixed frame subset, so a narrow sweep peak
        between samples (seat1 m294 f66-74 4.0 cm) survives; those frames are added to the constraint
        set and the solution is refined again until the full scan is clean."""
        x, y, yaw_m, yaw_f = v
        yaw = {"male": yaw_m, "female": yaw_f}
        bad = []
        for sex in ("male", "female"):
            ch = self.chars[sex]
            pos = np.array([x, y, self.z[sex]])
            for state in ("Before", "After", "AfterStop", "Back"):
                clip = ("w" if sex == "female" else "m") + self.spec["clips"][state]
                tol = SC.REST_TOL if state in ("Before", "AfterStop") else SC.REST_TOL_TRANS
                for fr in range(len(ch.clip_times(clip))):
                    V = SC._rotz(yaw[sex], ch.local_vertices(clip, fr)) + pos
                    rep = self.scene.rigid_contact(V, ch.edges, rest_tol=tol)
                    if rep["deep"]:
                        bad.append((sex, state, clip, fr, rep["deep"], rep["deep_max"]))
        return bad

    def add_frame(self, sex, state, clip, fr):
        ch = self.chars[sex]
        if any(c == clip and f == fr for _, c, f, _, _ in self.frames[sex]):
            return False
        tol = SC.REST_TOL if state in ("Before", "AfterStop") else SC.REST_TOL_TRANS
        self.frames[sex].append((state, clip, fr, ch.local_vertices(clip, fr), tol))
        return True

    def objective(self, v, debug=False):
        x, y, yaw_m, yaw_f = v
        yaw = {"male": yaw_m, "female": yaw_f}
        rms = self.landmark_rms(x, y, yaw[self.ref_sex])
        rp = {sex: self.rigid_edges(x, y, yaw[sex], sex) for sex in ("male", "female")}
        rid = {sex: rp[sex][0] for sex in ("male", "female")}
        pen = rp["male"][1] + rp["female"][1]
        pen_hull = 0.0
        if self.stool is not None and self.butt_local is not None:
            off = SC._rotz(yaw[self.ref_sex], np.array([[self.butt_local[0], self.butt_local[1], 0.0]]))[0]
            margin = SC.point_in_poly(self.scene.stools[self.stool]["hull"], x + off[0], y + off[1])
            if margin < 3.0:
                pen_hull = (3.0 - margin) * PEN_HULL
        reg = 0.0
        reg += MOVE_REG * (abs(x - self.p0[0]) + abs(y - self.p0[1]))
        for sex in ("male", "female"):
            dyaw = abs(((yaw[sex] - self.yaw0[sex] + 180.0) % 360.0) - 180.0)
            reg += MOVE_REG * dyaw
        val = rms + PEN_RIGID * (rid["male"] + rid["female"]) + PEN_DEPTH * pen + pen_hull + reg
        if debug:
            return dict(value=float(val), rms=float(rms), rigid=rid, pen=float(pen), pen_hull=float(pen_hull),
                        reg=float(reg))
        return float(val)

    def refine(self, v, bounds, step0=(1.5, 1.5, 1.5, 1.5), min_step=0.05, rounds=60):
        """Coordinate pattern search polishing a Powell solution (step function objective)."""
        v = np.array(v, float)
        best = self.objective(v)
        step = np.array(step0, float)
        for _ in range(rounds):
            improved = False
            for i in range(4):
                for sgn in (1.0, -1.0):
                    w = v.copy()
                    w[i] = min(max(w[i] + sgn * step[i], bounds[i][0]), bounds[i][1])
                    if abs(w[i] - v[i]) < 1e-9:
                        continue
                    val = self.objective(w)
                    if val < best - 1e-6:
                        v, best, improved = w, val, True
            if not improved:
                step *= 0.5
                if step.max() < min_step:
                    break
        return v

    def solve(self, yaw_starts=None, maxiter=4, warm=None):
        # stool seats stay on the 103 cushion (hull penalty + <= 14 cm); free standers (seat 3 in front
        # of the column) may move further to clear the column (feasible from ~18 cm west, probe2)
        reach = 22.0 if self.stool is not None else 30.0
        bounds = [(self.p0[0] - reach, self.p0[0] + reach), (self.p0[1] - reach, self.p0[1] + reach)]
        ref_yaw0 = self.yaw0[self.ref_sex]
        other = "female" if self.ref_sex == "male" else "male"
        bounds += [(ref_yaw0 - 20.0, ref_yaw0 + 20.0),
                   (self.yaw0[other] - 30.0, self.yaw0[other] + 30.0)]
        starts = [[self.p0[0], self.p0[1], self.yaw0["male"], self.yaw0["female"]]]
        if warm:
            starts.insert(0, list(warm))
        if yaw_starts:
            for yf in yaw_starts:
                starts.append([self.p0[0] - 6.0, self.p0[1], self.yaw0["male"], yf])
        best = None
        for s in starts:
            s = [min(max(s[i], bounds[i][0]), bounds[i][1]) for i in range(4)]
            r = minimize(self.objective, s, method="Powell", bounds=bounds,
                         options=dict(maxiter=maxiter, xtol=0.05, ftol=1e-4))
            v = self.refine(r.x, bounds)
            d = self.objective(v, debug=True)
            if best is None or d["value"] < best[0]["value"]:
                best = (d, np.array(v))
        v = np.array(best[1], float)
        for _ in range(6):
            bad = self.scan_all(v)
            if not bad:
                break
            print("   cutting-plane: +%d frame(s) %s" % (
                len(bad), ", ".join("%s f%d(%.1fcm)" % (b[2], b[3], b[5]) for b in bad[:8])), flush=True)
            for sex, state, clip, fr, d, dm in bad:
                self.add_frame(sex, state, clip, fr)
            r = minimize(self.objective, v, method="Powell", bounds=bounds,
                         options=dict(maxiter=1, xtol=0.05, ftol=1e-4))
            v = self.refine(r.x, bounds)
        return v, self.objective(v, debug=True)

    def report(self, v, tag="refit"):
        x, y, yaw_m, yaw_f = v
        d = self.objective(v, debug=True)
        spec = self.spec
        base_new = SC.facing_yaw((x, y), self.cam_eye) if spec["face_camera"] else SC.facing_yaw((x, y), spec["lookat"])
        off_m = yaw_m - base_new; off_f = yaw_f - base_new
        base_old = self.base0
        d0 = self.objective([self.p0[0], self.p0[1], self.yaw_old["male"], self.yaw_old["female"]], debug=True)
        ref_yaw_new = yaw_m if self.ref_sex == "male" else yaw_f
        ref_yaw_old = self.yaw_old[self.ref_sex]
        rn = self.landmark_details(x, y, ref_yaw_new)
        ro = self.landmark_details(self.p0[0], self.p0[1], ref_yaw_old)
        print("== seat %d %s" % (self.idx, tag))
        print("   old: seat (%.2f,%.2f) base %.2f  yaw m %.2f (off %+.2f) f %.2f (off %+.2f)  rms %.2f (HeightScale %.2f frame %s) rigid %s" % (
            self.p0[0], self.p0[1], base_old, self.yaw_old["male"], spec["male_off"], self.yaw_old["female"],
            spec["female_off"], d0["rms"], ro[1], ro[2], d0["rigid"]))
        print("   new: seat (%.2f,%.2f) base %.2f  yaw m %.2f (off %+.2f) f %.2f (off %+.2f)  rms %.2f (HeightScale %.2f frame %s) rigid %s hull_pen %.2f" % (
            x, y, base_new, yaw_m, off_m, yaw_f, off_f, d["rms"], rn[1], rn[2], d["rigid"], d["pen_hull"]))
        if self.stool is not None and self.butt_local is not None:
            s = self.scene.stools[self.stool]
            o_old = SC._rotz(self.yaw_old[self.ref_sex], np.array([[self.butt_local[0], self.butt_local[1], 0.0]]))[0]
            ref_yaw_new = yaw_m if self.ref_sex == "male" else yaw_f
            o_new = SC._rotz(ref_yaw_new, np.array([[self.butt_local[0], self.butt_local[1], 0.0]]))[0]
            print("   stool %d centre (%.1f,%.1f) top_z %.2f butt(cushion contact) hull margin old %.2f cm -> new %.2f cm" % (
                self.stool, s["cx"], s["cy"], s["top_z"],
                SC.point_in_poly(s["hull"], self.p0[0] + o_old[0], self.p0[1] + o_old[1]),
                SC.point_in_poly(s["hull"], x + o_new[0], y + o_new[1])))
        zrow = ("{ FVector(%.1ff, %.1ff, 0.f), FVector(%.1ff, %.1ff, %.1ff), %gf, %s, %s,\n\t\t"
                "TEXT(\"%s\"), TEXT(\"%s\"), TEXT(\"%s\"), TEXT(\"%s\"), %.1ff, %.1ff },") % (
            x, y, spec["lookat"][0], spec["lookat"][1], spec["lookat"][2], spec["seat_top_z"],
            "true" if spec["face_camera"] else "false", "true" if spec["standing"] else "false",
            spec["clips"]["Before"], spec["clips"]["After"], spec["clips"]["AfterStop"], spec["clips"]["Back"],
            off_m, off_f)
        print("   C++: " + zrow)
        return dict(seat=[float(x), float(y)], male_off=float(off_m), female_off=float(off_f),
                    yaw_male=float(yaw_m), yaw_female=float(yaw_f), base=float(base_new),
                    rms=float(d["rms"]), rigid=d["rigid"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seats", default="0,1,2,3,4")
    ap.add_argument("--maxiter", type=int, default=3)
    ap.add_argument("--coarse", action="store_true", help="extra female-yaw starts (seat 3)")
    ap.add_argument("--json", default="")
    ap.add_argument("--warm", default="", help="x,y,yaw_male,yaw_female warm start for the solved seat(s)")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    specs, zformula, cam_eye = SC.parse_specs()
    scene = SC.Scene()
    chars = {sex: SC.Character(sex) for sex in ("male", "female")}
    lm = SC.load_landmarks()
    camera = SC.parse_camera()
    print("camera eye=%s yaw=%.2f pitch=%.2f hfov=%.2f content %gx%g" % (
        camera["eye"], camera["yaw"], camera["pitch"], camera["hfov"], camera["cw"], camera["ch"]))
    out = {}
    for idx in [int(s) for s in args.seats.split(",") if s]:
        prob = SeatProblem(specs[idx], zformula, cam_eye, scene, chars, lm, camera)
        ystarts = None
        if args.coarse:
            ystarts = list(range(-180, 180, 30))
        warm = [float(t) for t in args.warm.split(",")] if args.warm else None
        v, d = prob.solve(yaw_starts=ystarts, maxiter=args.maxiter, warm=warm)
        out[idx] = prob.report(v)
    if args.json:
        import json
        json.dump(out, open(args.json, "w"), indent=1)
        print("wrote", args.json)
    return 0


if __name__ == "__main__":
    sys.exit(main())
