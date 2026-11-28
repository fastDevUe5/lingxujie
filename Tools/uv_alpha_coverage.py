"""Measure how much of a chunk's UV area falls on opaque texels of each candidate texture.

A leaf card must sample mostly transparent texels of the opacity map (that is what cuts the leaf
shape). Comparing coverage per candidate tells which texture pairing is the right one, without
rendering anything.
"""

import os
import struct
import sys

from PIL import Image

sys.path.insert(0, r"C:/Users/tk/Desktop/lingxujie/Tools")
import export_mod_gltf as ex  # noqa: E402

RES = r"C:/Users/tk/Desktop/moxiang-study/resources"
MOD = os.path.join(RES, "mod")


def load(tex):
    stem = os.path.splitext(os.path.basename(tex))[0]
    for folder in ("tif", "tga", "dds"):
        for ext in (".tif", ".TIF", ".tga", ".TGA", ".dds", ".DDS"):
            path = os.path.join(RES, folder, stem + ext)
            if not os.path.exists(path):
                continue
            raw = open(path, "rb").read()
            if raw[0:2] in (b"II", b"MM"):
                data = bytearray(raw)
                little = data[0:2] == b"II"
                endian = "<" if little else ">"
                try:
                    ifd = struct.unpack_from(endian + "I", data, 4)[0]
                    count = struct.unpack_from(endian + "H", data, ifd)[0]
                    for i in range(count):
                        off = ifd + 2 + i * 12
                        if struct.unpack_from(endian + "H", data, off)[0] == 338:
                            struct.pack_into(endian + "H", data, off + 8, 1)
                            break
                except Exception:
                    pass
                raw = bytes(data)
            tmp = os.path.join(r"C:/Users/tk/Desktop/lingxujie/Saved/converted_textures", "_c" + os.path.splitext(path)[1].lower())
            open(tmp, "wb").write(raw)
            try:
                img = Image.open(tmp)
                img.load()
                return img.convert("RGBA")
            except Exception:
                return None
            finally:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
    return None


def coverage(img, us, vs):
    x0 = max(0, min(img.width - 1, int(min(us) * img.width)))
    x1 = max(1, min(img.width, int(max(us) * img.width) + 1))
    y0 = max(0, min(img.height - 1, int((1 - max(vs)) * img.height)))
    y1 = max(1, min(img.height, int((1 - min(vs)) * img.height) + 1))
    if x1 <= x0 or y1 <= y0:
        return None
    region = img.crop((x0, y0, x1, y1)).split()[-1]
    data = list(region.getdata())
    if not data:
        return None
    return 100.0 * sum(1 for v in data if v > 128) / len(data)


def main():
    for stem in ("baboo_02", "baboo_03"):
        path = os.path.join(MOD, stem + ".mod")
        materials = ex.parse_materials(path)
        print("===", stem)
        for obj in [o for o in ex.parse(path) if o["marker"] == ex.MESH_MARKER]:
            us = [u[0] for u in obj["uvs"]]
            vs = [u[1] for u in obj["uvs"]]
            row = []
            for index, mat in enumerate(materials):
                tex = mat.get("opacity") or mat.get("diffuse")
                if not tex:
                    continue
                img = load(tex)
                if img is None:
                    continue
                cov = coverage(img, us, vs)
                row.append("%s=%.0f%%" % (os.path.splitext(os.path.basename(tex))[0][:14], cov if cov is not None else -1))
            print("   %-10s tris %3d  %s" % (str(obj["name"])[:10], len(obj["triangles"]), "  ".join(row)))


if __name__ == "__main__":
    main()
