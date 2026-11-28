"""Add up-facing normals to the ground tile OBJs.

The ground OBJs were written without `vn`, so Unreal had no lighting normal and the tiles rendered
flat white. They are horizontal surfaces, so a single up normal is correct in client space (+Y is
the height axis); the importer maps it to Unreal's +Z.

    python Tools/add_ground_normals.py            # rewrite every ground_*.obj
"""

import glob
import os

SRC = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import"


def convert(path):
    out_lines = []
    added = 0
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if line.startswith("v ") or line.startswith("vt ") or line.startswith("vn "):
                out_lines.append(line if line.endswith("\n") else line + "\n")
            elif line.startswith("f "):
                parts = []
                for token in line.split()[1:]:
                    pieces = token.split("/")
                    if len(pieces) == 1:
                        parts.append("%s//1" % pieces[0])
                    elif len(pieces) == 2:
                        parts.append("%s/%s/1" % (pieces[0], pieces[1]))
                    else:
                        parts.append("%s/%s/%s" % (pieces[0], pieces[1], pieces[2] or "1"))
                out_lines.append("f " + " ".join(parts) + "\n")
                added += 1
            elif line.startswith("vn "):
                continue
            else:
                out_lines.append(line if line.endswith("\n") else line + "\n")
    # insert one normal before the first face so indices stay valid
    try:
        first_face = next(i for i, line in enumerate(out_lines) if line.startswith("f "))
    except StopIteration:
        return 0
    out_lines.insert(first_face, "vn 0 1 0\n")
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.writelines(out_lines)
    return added


def main():
    total = 0
    files = sorted(glob.glob(os.path.join(SRC, "ground_*.obj")))
    for path in files:
        faces = convert(path)
        total += faces
        print("  %-22s faces rewritten %6d" % (os.path.basename(path), faces))
    print("files: %d, faces: %d" % (len(files), total))


if __name__ == "__main__":
    main()
