"""Merge the per-object architecture OBJs into one OBJ per model, with correct index offsets.

MANUAL: run by hand, when the client data changes - import-source preparation, not a rebuild step.
py Tools/build_arch_by_model.py

Each source file (`<model>_<n>.obj`) numbers its own vertices and UVs from 1. Concatenating the
arrays without remapping the face indices wires triangles to unrelated vertices, which is what
exploded the gates into giant planes. This records the start offset of every file and shifts each
face index by it.
"""

import io
import os

STUDY = r"C:/Users/tk/Desktop/moxiang-study"
SOURCE = os.path.join(STUDY, "stm_exact")
OUT = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/arch_model"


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


def model_of(name):
    stem = os.path.splitext(name)[0]
    return stem.rsplit("_", 1)[0] if "_" in stem else stem


def main():
    groups = {}
    for name in sorted(os.listdir(SOURCE)):
        if name.lower().endswith(".obj"):
            groups.setdefault(model_of(name), []).append(name)

    for model, files in sorted(groups.items()):
        vertices, texcoords, faces = [], [], []
        v_start = 0
        vt_start = 0
        for name in files:
            path = os.path.join(SOURCE, name)
            materials, local_faces, order = {}, {}, []
            current = None
            with io.open(path, encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    if line.startswith("mtllib "):
                        materials.update(read_mtl(os.path.join(
                            SOURCE, line.split(None, 1)[1].strip())))
                    elif line.startswith("v "):
                        vertices.append(line[2:].strip())
                    elif line.startswith("vt "):
                        texcoords.append(line[3:].strip())
                    elif line.startswith("usemtl "):
                        current = line.split(None, 1)[1].strip()
                    elif line.startswith("f "):
                        texture = os.path.splitext(os.path.basename(
                            materials.get(current, "") or "untextured"))[0] or "untextured"
                        if texture not in local_faces:
                            local_faces[texture] = []
                            order.append(texture)
                        local_faces[texture].append(line[2:].split())
            for texture in order:
                shifted = []
                for face in local_faces[texture]:
                    parts = []
                    for token in face:
                        pieces = token.split("/")
                        v = int(pieces[0]) + v_start
                        if len(pieces) > 1 and pieces[1]:
                            parts.append("%d/%d" % (v, int(pieces[1]) + vt_start))
                        else:
                            parts.append("%d" % v)
                    shifted.append(" ".join(parts))
                faces.append((texture, shifted))
            v_start = len(vertices)
            vt_start = len(texcoords)

        if not faces:
            continue
        with io.open(os.path.join(OUT, model + ".obj"), "w", encoding="utf-8",
                     newline="\n") as out:
            out.write("# model %s merged from %d objects\n" % (model, len(files)))
            for vertex in vertices:
                out.write("v %s\n" % vertex)
            for texcoord in texcoords:
                out.write("vt %s\n" % texcoord)
            for texture, group in faces:
                out.write("usemtl %s\n" % texture)
                for face in group:
                    out.write("f %s\n" % face)
        print("%-8s %2d objects, %6d vertices, %2d groups"
              % (model, len(files), len(vertices), len(faces)))


if __name__ == "__main__":
    main()
