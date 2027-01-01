"""LXJ-785 gate: staged select characters must not penetrate rigid fixed-source 103 geometry.

Checks every seat (SELECT_SEAT_SPECS parsed from Source/LingXuJie/LXJFrontEndModes.cpp) for both sexes
and all four state clips (Before / After / AfterStop / Back, sampled frames) on the default body
(HeightScale 1.0, BuildScale 1.0): the skinned KINRIN-base mesh (Saved/scratch/seat_anim/seated_{sex}.gltf)
against the 103 arch glTFs (Assets/Moxiang/ue_import/creation_scene103_arch).  See Tools/stage_contacts.py.

Rules (thresholds are the four constants in stage_contacts.py; everything else is measured from the
geometry):
  R1 rigid contact    a character triangle edge must not cross a rigid scene triangle (table top / apron
                      / legs, column, wall, arch, any furniture that is not the soft stool cushion) deeper
                      than REST_TOL (3.5 cm) in the dwell states Before/AfterStop, or deeper than
                      REST_TOL_TRANS (10.0 cm) in the one-shot transitions After/Back.  Shallow crossings
                      are resting contacts - the fixed-source sit clips rest the palm 1.1-2.5 cm into the
                      87 cm tabletop and the stand<->sit transitions sweep the skirt hem 8.9 cm through
                      the table under-frame.  Checked in all four states.  Depth: horizontal surfaces =
                      how far the below-side edge vertex is under the surface plane; other surfaces =
                      max endpoint distance capped by the triangle top z.
  R2 floor            (dwell states Before / AfterStop) the lowest vertex must not dip below the floor
                      plane by more than FLOOR_SINK_TOL (1 cm).  The one-shot transition clips (After /
                      Back) are fixed-source animations whose knees/legs swing through the floor plane
                      mid-transition (up to 5.2 cm: seat4 m256 f19); those are reported as NOTE transient
                      dips, not placement violations.
  R3 support          (dwell states) the lowest vertex must rest on the floor (<= floor + SUPPORT_TOL 1.5 cm)
                      or on a stool cushion (within CUSHION_REST_TOL 2.0 cm of the stool cloth top); a
                      floating character is a VIOLATION.  KNOWN_FLOAT records the fixed-source root offset
                      of seat4's female standing clips w001/w256 (soles 1.022 m below the root, floor-sit
                      root 111.5 cm -> 9.3 cm above the floor; LXJ-784, original clip data, not a
                      placement choice).
  R4 stool anchor     a stool seat (SeatTopZ > 1) must actually sit on a 103 blue stool: in the Before loop
                      at least BUTT_OVERLAP_MIN (20) mesh vertices of the cushion slab (cloth top -14 / +8 cm)
                      must lie over the stool cushion-top hull and their centroid must be >= 1 cm inside it.
                      (The actor root may sit off the cushion centre: the seated pose offsets the pelvis.)
  cushion contact     stool cloth/board triangles are soft: compression is allowed and only reported.

    py Tools/audit_stage_contacts.py            # gate: exit 1 on any violation
    py Tools/audit_stage_contacts.py --frames N # frames sampled per clip (default 3: first / mid / last)
    py Tools/audit_stage_contacts.py --all      # every frame of every clip (slow evidence run)
    py Tools/audit_stage_contacts.py --info     # also print one line per (seat, sex, state)
Expected: STAGE_CONTACTS: PASS seats=5 clips=40 frames=... rigid=0 floor_sunk=0 floating=0 ... rest_edges=...
"""
import argparse
import os
import subprocess
import sys

_PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PYLIBS = os.path.join(_PROJECT, "Saved", "scratch", "pylibs312")  # cp312 wheels (numpy/scipy/PIL/cv2)
if _PYLIBS not in sys.path:
    sys.path.insert(0, _PYLIBS)
try:
    import numpy  # noqa: F401
except Exception:  # this interpreter cannot load the cp312 numpy (engine Python 3.11, etc.): re-exec
    _cands = [os.environ.get("LXJ_IMG_PY", ""),
              os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Python", "Python312", "python.exe")]
    for _c in _cands:
        if _c and os.path.exists(_c) and os.path.normcase(_c) != os.path.normcase(sys.executable):
            sys.exit(subprocess.run([_c, os.path.abspath(__file__)] + sys.argv[1:]).returncode)
    print("audit_stage_contacts: numpy unavailable here and no Python 3.12 found (set LXJ_IMG_PY)")
    sys.exit(2)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage_contacts as SC  # noqa: E402
import numpy as np  # noqa: E402  (after SC adds Saved/scratch/pylibs312)

# Fixed-source clip data exception (not a placement choice): seat4 AfterStop/Back female standing clips
# w001/w256 put their soles 1.022/1.023 m below the actor root while the floor-sit root is 111.5 cm.
KNOWN_FLOAT = {(4, "female", "001"): 9.3, (4, "female", "256"): 9.2}
DWELL_STATES = ("Before", "AfterStop")  # loops the character rests in; After/Back are one-shot transitions


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=3, help="frames sampled per clip")
    ap.add_argument("--all", action="store_true", help="every frame of every clip (slow evidence run)")
    ap.add_argument("--states", default="Before,After,AfterStop,Back")
    ap.add_argument("--info", action="store_true")
    args = ap.parse_args()
    if args.all:
        args.frames = 10 ** 6
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    specs, zformula, cam = SC.parse_specs()
    scene = SC.Scene()
    chars = {sex: SC.Character(sex) for sex in ("male", "female")}
    states = [s for s in args.states.split(",") if s]
    violations = []
    checked = 0
    frames_total = 0
    deep_total = 0
    rest_total = 0
    rest_max = 0.0
    floor_sunk = 0
    floating = 0
    cushion_hits = 0
    floor_z = scene.floor_z

    for spec in specs:
        seat_i = spec["index"]
        for sex in ("male", "female"):
            ch = chars[sex]
            placement = SC.seat_placement(spec, zformula, cam, sex)
            butt_checked = False
            for state in states:
                slot = spec["clips"][state]
                clip = ("w" if sex == "female" else "m") + slot
                if clip not in ch.m.amap:
                    violations.append("VIOLATION seat %d %s %s: clip %s missing from seated gltf" % (
                        seat_i, sex, state, clip))
                    continue
                state_deep = 0
                state_rest = 0
                state_cushion = 0
                zmin_state = 1e9
                for fr in ch.frames(clip, args.frames):
                    V = ch.world_vertices(clip, fr, placement)
                    checked += 1
                    frames_total += 1
                    zmin_state = min(zmin_state, float(V[:, 2].min()))
                    if state == "Before" and spec["seat_top_z"] > 1.0 and not butt_checked:
                        butt_checked = True
                        st_i = scene.nearest_stool(placement[0], placement[1])
                        pts, marg = scene.cushion_patch(V, st_i)
                        ins = marg > -2.0
                        cnt = int(ins.sum())
                        if cnt < SC.BUTT_OVERLAP_MIN:
                            violations.append(
                                "VIOLATION butt anchor seat %d %-6s: only %d cushion-slab verts over stool %d "
                                "(need >= %d)" % (seat_i, sex, cnt, st_i, SC.BUTT_OVERLAP_MIN))
                        else:
                            cxy = pts[ins][:, :2].mean(axis=0)
                            cmarg = SC.point_in_poly(scene.stools[st_i]["hull"], float(cxy[0]), float(cxy[1]))
                            if cmarg < SC.BUTT_MARGIN_MIN:
                                violations.append(
                                    "VIOLATION butt anchor seat %d %-6s: contact centroid (%.1f,%.1f) only %.1f cm "
                                    "inside stool %d hull" % (seat_i, sex, cxy[0], cxy[1], cmarg, st_i))
                    tol = SC.REST_TOL if state in DWELL_STATES else SC.REST_TOL_TRANS
                    rep = scene.rigid_contact(V, ch.edges, rest_tol=tol)
                    state_cushion += rep["cushion"]
                    cushion_hits += rep["cushion"]
                    if rep["rest"]:
                        state_rest += rep["rest"]
                        rest_total += rep["rest"]
                        rest_max = max(rest_max, rep["rest_max"])
                    if rep["deep"]:
                        dm = rep["deep_mask"]
                        e_d = rep["he"][dm]
                        t_d = rep["ht"][dm]
                        edges_u = len(np.unique(e_d))
                        mid = V[ch.edges[e_d]].mean(axis=1)
                        tris_u, cnt = np.unique(t_d, return_counts=True)
                        groups = {}
                        for slug in scene.slugs[tris_u]:
                            groups[slug] = groups.get(slug, 0) + 1
                        state_deep = max(state_deep, edges_u)
                        deep_total += edges_u
                        violations.append(
                            "VIOLATION rigid seat %d %-6s %-9s clip=%s frame=%d edges=%d depth_max=%.1fcm tris=%s "
                            "at (%.0f,%.0f,%.1f) z=%.1f..%.1f" % (
                                seat_i, sex, state, clip, fr, edges_u, rep["deep_max"],
                                ",".join("%s:%d" % kv for kv in sorted(groups.items())),
                                float(mid[:, 0].mean()), float(mid[:, 1].mean()), float(mid[:, 2].mean()),
                                float(mid[:, 2].min()), float(mid[:, 2].max())))
                if args.info:
                    print("INFO seat %d %-6s %-9s clip=%-5s zmin=%6.2f deep_edges=%d rest_edges=%d cushion_edges=%d" % (
                        seat_i, sex, state, clip, zmin_state, state_deep, state_rest, state_cushion))
                # R2 floor + R3 support (per state, worst frame; dwell states only)
                if state not in DWELL_STATES:
                    if zmin_state < floor_z - SC.FLOOR_SINK_TOL:
                        print("NOTE transient dip seat %d %-6s %-9s clip=%s zmin=%.2f (fixed-source transition "
                              "clip, below floor %.2f by %.2f cm)" % (
                                  seat_i, sex, state, clip, zmin_state, floor_z, floor_z - zmin_state))
                    continue
                if zmin_state < floor_z - SC.FLOOR_SINK_TOL:
                    floor_sunk += 1
                    violations.append("VIOLATION floor seat %d %-6s %-9s clip=%s zmin=%.2f below floor %.2f-%.1f" % (
                        seat_i, sex, state, clip, zmin_state, floor_z, SC.FLOOR_SINK_TOL))
                else:
                    on_floor = zmin_state <= floor_z + SC.SUPPORT_TOL
                    stool = (scene.nearest_stool(*placement[:2]) if spec["seat_top_z"] > 1.0
                             else scene.stool_at(*placement[:2]))
                    on_cushion = False
                    if stool is not None:
                        on_cushion = abs(zmin_state - scene.stools[stool]["top_z"]) <= SC.CUSHION_REST_TOL
                    if not (on_floor or on_cushion):
                        key = (seat_i, sex, slot)
                        if key in KNOWN_FLOAT and abs((zmin_state - floor_z) - KNOWN_FLOAT[key]) <= 0.5:
                            print("NOTE known fixed-source root offset seat %d %-6s %-9s clip=%s "
                                  "min z=%.2f (+%.1f cm above floor)" % (
                                      seat_i, sex, state, clip, zmin_state, zmin_state - floor_z))
                        else:
                            floating += 1
                            sunk = (stool is not None
                                    and zmin_state < scene.stools[stool]["top_z"] - SC.CUSHION_REST_TOL)
                            violations.append(
                                "VIOLATION %s seat %d %-6s %-9s clip=%s zmin=%.2f (floor %.2f, stool=%s)" % (
                                    "cushion_sunk" if sunk else "floating",
                                    seat_i, sex, state, clip, zmin_state, floor_z,
                                    "%.2f" % scene.stools[stool]["top_z"] if stool is not None else "-"))
    for v in violations:
        print(v)
    ok = not violations and checked > 0
    print("STAGE_CONTACTS: %s seats=%d clips=%d frames=%d rigid=%d floor_sunk=%d floating=%d "
          "rest_edges=%d rest_max=%.1fcm cushion_edges=%d floor_z=%.4f stools=%d" % (
              "PASS" if ok else "FAIL", len(specs), len(specs) * 2 * len(states), frames_total,
              deep_total, floor_sunk, floating, rest_total, rest_max, cushion_hits, floor_z, len(scene.stools)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
