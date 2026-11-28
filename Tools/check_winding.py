"""Check whether the architecture geometry is inside-out.

For each object, compare every triangle's geometric normal with the direction from the object's
centroid to that triangle. A correct solid has most normals pointing away from the centroid; a
mirrored / inside-out mesh has most pointing towards it.
"""

import glob
import os
import sys

SRC = r"C:/Users/tk/Desktop/moxiang-study/stm_exact"


def analyse(path):
    verts = []
    tris = []
    for line in open(path, encoding="utf-8", errors="replace"):
        if line.startswith("v "):
            verts.append(tuple(float(t) for t in line.split()[1:4]))
        elif line.startswith("f "):
            idx = []
            for tok in line.split()[1:]:
                i = int(tok.split("/")[0]) - 1
                idx.append(i)
            for k in range(1, len(idx) - 1):
                a, b, c = idx[0], idx[k], idx[k + 1]
                if 0 <= a < len(verts) and 0 <= b < len(verts) and 0 <= c < len(verts):
                    tris.append((a, b, c))
    if not tris:
        return None
    cx = sum(v[0] for v in verts) / len(verts)
    cy = sum(v[1] for v in verts) / len(verts)
    cz = sum(v[2] for v in verts) / len(verts)
    outward = inward = 0
    for a, b, c in tris:
        pa, pb, pc = verts[a], verts[b], verts[c]
        u = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
        v = (pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2])
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        length = (n[0] ** 2 + n[1] ** 2 + n[2] ** 2) ** 0.5
        if length < 1e-9:
            continue
        d = ((pa[0] + pb[0] + pc[0]) / 3 - cx,
             (pa[1] + pb[1] + pc[1]) / 3 - cy,
             (pa[2] + pb[2] + pc[2]) / 3 - cz)
        dot = n[0] * d[0] + n[1] * d[1] + n[2] * d[2]
        if dot > 0:
            outward += 1
        elif dot < 0:
            inward += 1
    total = outward + inward
    return (outward / total, total) if total else None


def main():
    files = sorted(glob.glob(os.path.join(SRC, "17_*.obj")))
    good = bad = 0
    samples = []
    for path in files:
        result = analyse(path)
        if result is None:
            continue
        ratio, total = result
        if ratio >= 0.5:
            good += 1
        else:
            bad += 1
            if len(samples) < 5:
                samples.append((os.path.basename(path), round(ratio, 2), total))
    print("objects analysed:", good + bad)
    print("outward-facing (ratio >= 0.5):", good)
    print("inward-facing (inside-out):", bad)
    for s in samples:
        print("   ", s)


if __name__ == "__main__":
    main()
