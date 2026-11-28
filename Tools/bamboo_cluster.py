"""Cluster the bark vertices of each bamboo model on the XZ plane.

If a bark chunk is one trunk, its vertices form a single ring. If it is a clump of culms, the
points fall into several small rings. This prints the clusters so the answer comes from geometry,
not from guessing.
"""

import sys

sys.path.insert(0, r"C:/Users/tk/Desktop/lingxujie/Tools")
import export_mod_gltf as ex  # noqa: E402

MOD = r"C:/Users/tk/Desktop/moxiang-study/resources/mod"


def clusters(points, radius=8.0):
    n = len(points)
    parent = list(range(n))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(i, j):
        a, b = find(i), find(j)
        if a != b:
            parent[a] = b

    for i in range(n):
        for j in range(i + 1, n):
            dx = points[i][0] - points[j][0]
            dz = points[i][2] - points[j][2]
            if dx * dx + dz * dz <= radius * radius:
                union(i, j)
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(points[i])
    out = []
    for g in groups.values():
        xs = [p[0] for p in g]
        zs = [p[2] for p in g]
        ys = [p[1] for p in g]
        cx = sum(xs) / len(xs)
        cz = sum(zs) / len(zs)
        r = max(((x - cx) ** 2 + (z - cz) ** 2) ** 0.5 for x, z in zip(xs, zs))
        out.append((len(g), round(cx, 1), round(cz, 1), round(r, 1), round(min(ys), 1), round(max(ys), 1)))
    out.sort(key=lambda t: -t[0])
    return out


def main():
    for stem in ("baboo_01", "baboo_02", "baboo_03", "baboo_04"):
        print("===", stem)
        path = MOD + "/" + stem + ".mod"
        for obj in [o for o in ex.parse(path) if o["marker"] == ex.MESH_MARKER]:
            name = str(obj.get("name") or "")
            if "bark" not in name.lower() and "bamboo" not in name.lower():
                continue
            cs = clusters(obj["positions"])
            print("   %-10s verts %3d -> %d clusters" % (name[:10], len(obj["positions"]), len(cs)))
            for c in cs[:8]:
                print("      verts %3d  centre (%.1f, %.1f)  radius %.1f  y %.1f..%.1f"
                      % (c[0], c[1], c[2], c[3], c[4], c[5]))


if __name__ == "__main__":
    main()
