"""Mirror an OBJ the same way the glTF exporter mirrors .mod geometry.

The architecture OBJs come from the study tool `export_mod_obj.py`, which predates the mirror rule,
so every building (the outer wall included) is mirrored in X. Rather than editing the study repo,
this rewrites an OBJ in place-equivalent form:

    v  x -> -x
    vn x -> -x
    f  a/b/c -> a/c/b      (winding flipped so faces keep pointing outward)

Usage:
    python Tools/mirror_obj.py <src.obj> <dst.obj>
    python Tools/mirror_obj.py <srcdir> <dstdir>     # every .obj in the folder
"""

import os
import sys


def mirror_line(line):
    if line.startswith("v ") or line.startswith("vn "):
        parts = line.split()
        if len(parts) > 1:
            parts[1] = "%.6f" % (-float(parts[1]))
        return " ".join(parts) + "\n"
    if line.startswith("f "):
        parts = line.split()
        out = [parts[0]]
        for token in parts[1:]:
            pieces = token.split("/")
            if len(pieces) >= 3:
                out.append("/".join(pieces))
            else:
                out.append(token)
        if len(out) >= 4:
            out = [out[0], out[1], out[3], out[2]] + out[4:]
        return " ".join(out) + "\n"
    return line


def mirror_file(src, dst):
    with open(src, encoding="utf-8", errors="replace") as handle:
        lines = handle.readlines()
    mirrored = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("f "):
            parts = stripped.split()
            body = parts[1:]
            if len(body) >= 3:
                body = [body[0], body[2], body[1]] + body[3:]
            mirrored.append("f " + " ".join(body) + "\n")
        else:
            mirrored.append(mirror_line(line))
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    with open(dst, "w", encoding="utf-8", newline="\n") as handle:
        handle.writelines(mirrored)
    return len([line for line in mirrored if line.startswith("f ")])


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    src, dst = sys.argv[1], sys.argv[2]
    if os.path.isdir(src):
        total = 0
        for name in sorted(os.listdir(src)):
            if not name.lower().endswith(".obj"):
                continue
            faces = mirror_file(os.path.join(src, name), os.path.join(dst, name))
            total += 1
            print("%-40s %d faces" % (name, faces))
        print("mirrored %d obj files -> %s" % (total, dst))
        return 0
    faces = mirror_file(src, dst)
    print("mirrored %s -> %s (%d faces)" % (src, dst, faces))
    return 0


if __name__ == "__main__":
    sys.exit(main())
