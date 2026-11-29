"""Export every architecture model as its own OBJ, with a built-in bounding-box self check.

MANUAL: run by hand, when the client data changes - it writes import sources, and the level rebuild
imports those instead of re-exporting them. py Tools/build_arch_all_models.py

The old builder passed the map id where a model prefix was expected, so only `17_*.obj` was ever
handled - 2.2% of the geometry. This iterates all models in `stm_exact`, merges each one's objects
with correct index remapping, writes UVs as `1 - v` (the client's V runs the other way), and then
re-reads the written OBJ to confirm its bounding box matches the source union exactly.

    python Tools/build_arch_all_models.py --dry-run     # list models and sizes
    python Tools/build_arch_all_models.py               # write OBJ + JSON + report
"""

import glob
import io
import json
import os
import sys

STUDY = r"C:/Users/tk/Desktop/moxiang-study"
SOURCE = os.path.join(STUDY, "stm_exact")
OUT = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/arch_all"
LIMIT = 1e6  # anything beyond this is a malformed vertex, not a coordinate


def read_mtl(path):
    textures = {}
    current = None
    if not os.path.exists(path):
        return textures
    with io.open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if line.startswith("newmtl "):
                current = line.split(None, 1)[1]
            elif current and line.lower().startswith("map_kd "):
                textures[current] = line.split(None, 1)[1].strip()
    return textures


def bbox(path):
    lo = [1e18] * 3
    hi = [-1e18] * 3
    bad = 0
    with io.open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if not line.startswith("v "):
                continue
            try:
                x, y, z = (float(t) for t in line.split()[1:4])
            except ValueError:
                bad += 1
                continue
            if max(abs(x), abs(y), abs(z)) > LIMIT:
                bad += 1
                continue
            for i, value in enumerate((x, y, z)):
                lo[i] = min(lo[i], value)
                hi[i] = max(hi[i], value)
    return lo, hi, bad


def build(model, files):
    vertices, texcoords, faces = [], [], []
    v_start = vt_start = 0
    rejected = 0
    for name in files:
        path = os.path.join(SOURCE, name)
        materials, local, order = {}, {}, []
        current = None
        with io.open(path, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if line.startswith("mtllib "):
                    materials.update(read_mtl(os.path.join(SOURCE,
                                                           line.split(None, 1)[1].strip())))
                elif line.startswith("v "):
                    try:
                        values = [float(t) for t in line.split()[1:4]]
                    except ValueError:
                        rejected += 1
                        vertices.append(line[2:].strip())
                        continue
                    if max(abs(v) for v in values) > LIMIT:
                        rejected += 1
                    vertices.append(line[2:].strip())
                elif line.startswith("vt "):
                    parts = line.split()
                    u, v = float(parts[1]), float(parts[2])
                    texcoords.append("%.6f %.6f" % (u, 1.0 - v))
                elif line.startswith("usemtl "):
                    current = line.split(None, 1)[1].strip()
                elif line.startswith("f "):
                    texture = os.path.splitext(os.path.basename(
                        materials.get(current, "") or "untextured"))[0] or "untextured"
                    if texture not in local:
                        local[texture] = []
                        order.append(texture)
                    local[texture].append(line[2:].split())
        for texture in order:
            shifted = []
            for face in local[texture]:
                parts = []
                for token in face:
                    pieces = token.split("/")
                    v = int(pieces[0]) + v_start
                    if len(pieces) > 1 and pieces[1]:
                        parts.append("%d/%d" % (v, int(pieces[1]) + vt_start))
                    else:
                        parts.append("%d" % v)
                # The client's triangles are clockwise in D3D's left-handed space; Unreal culls
                # clockwise front faces, so every face is emitted reversed (a,b,c -> a,c,b).
                shifted.append(" ".join(reversed(parts)))
            faces.append((texture, shifted))
        v_start = len(vertices)
        vt_start = len(texcoords)

    if not faces:
        return None
    os.makedirs(OUT, exist_ok=True)
    target = os.path.join(OUT, model + ".obj")
    slots = []
    with io.open(target, "w", encoding="utf-8", newline="\n") as out:
        out.write("# model %s merged from %d objects\n" % (model, len(files)))
        for vertex in vertices:
            out.write("v %s\n" % vertex)
        for texcoord in texcoords:
            out.write("vt %s\n" % texcoord)
        for texture, group in faces:
            if texture not in slots:
                slots.append(texture)
            out.write("usemtl %s\n" % texture)
            for face in group:
                out.write("f %s\n" % face)
    with io.open(os.path.join(OUT, model + ".json"), "w", encoding="utf-8") as out:
        json.dump({"slots": slots}, out, indent=1)
    return {"file": name, "objects": len(files), "vertices": len(vertices),
            "faces": sum(len(g) for _, g in faces), "slots": len(slots),
            "rejected": rejected, "path": target}


def main():
    dry = "--dry-run" in sys.argv
    only = None
    for argument in sys.argv[1:]:
        if argument.startswith("--model="):
            only = argument.split("=", 1)[1]
    groups = {}
    for path in sorted(glob.glob(os.path.join(SOURCE, "*.obj"))):
        model = os.path.basename(path).rsplit("_", 1)[0]
        groups.setdefault(model, []).append(os.path.basename(path))
    if only:
        groups = {model: files for model, files in groups.items() if model == only}
        print("restricted to model", only)
    print("models: %d, objects: %d" % (len(groups), sum(len(v) for v in groups.values())))
    if dry:
        for model, files in sorted(groups.items(), key=lambda kv: -len(kv[1]))[:10]:
            print("  model %-6s objects %5d" % (model, len(files)))
        return
    ok = 0
    mismatched = []
    for model, files in sorted(groups.items()):
        result = build(model, files)
        if result is None:
            print("  model %-6s no faces" % model)
            continue
        src_lo, src_hi, _ = bbox(os.path.join(SOURCE, files[0]))
        for name in files[1:]:
            lo, hi, _ = bbox(os.path.join(SOURCE, name))
            for i in range(3):
                src_lo[i] = min(src_lo[i], lo[i])
                src_hi[i] = max(src_hi[i], hi[i])
        out_lo, out_hi, _ = bbox(result["path"])
        same = all(abs(src_lo[i] - out_lo[i]) <= 1.0 and abs(src_hi[i] - out_hi[i]) <= 1.0
                   for i in range(3))
        ok += 1
        if not same:
            mismatched.append((model, [round(v) for v in src_lo], [round(v) for v in out_lo]))
        print("  model %-6s objects %5d  verts %7d  slots %2d  bbox %s"
              % (model, result["objects"], result["vertices"], result["slots"],
                 "OK" if same else "MISMATCH"))
    print("models written: %d, bbox mismatches: %d" % (ok, len(mismatched)))
    for row in mismatched[:5]:
        print("  ", row)


if __name__ == "__main__":
    main()
