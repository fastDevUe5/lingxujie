"""Export the client's leaf-card TIFFs as RGBA PNGs, alpha included.

The leaf and grass cards ship as 32-bit TIFFs whose fourth channel is the cutout mask, but the
file leaves ExtraSamples at 0 ("unspecified"), so Pillow decodes the image as RGB and silently
drops the mask. Marking the tag as 1 (associated alpha) in a copy makes the channel readable;
this tool does that and writes `<stem>.png` into Saved/converted_textures, where
Tools/place_objects.py already looks first.

Run with a Python that has Pillow (the DSH bundled runtime; the editor's Python does not):

    python Tools/tif_alpha_png.py bamboo_branch bamboo_branch_01
"""

import os
import struct
import sys

from PIL import Image

STUDY = r"C:/Users/tk/Desktop/moxiang-study"
OUT = r"C:/Users/tk/Desktop/lingxujie/Saved/converted_textures"
DIRS = [os.path.join(STUDY, "resources", n) for n in ("tif", "tga")]


def patch_extra_samples(data):
    """Set TIFF tag 338 to 1 so the fourth channel is read as alpha."""
    data = bytearray(data)
    little = data[0:2] == b"II"
    endian = "<" if little else ">"
    ifd = struct.unpack_from(endian + "I", data, 4)[0]
    entries = struct.unpack_from(endian + "H", data, ifd)[0]
    for i in range(entries):
        off = ifd + 2 + i * 12
        tag = struct.unpack_from(endian + "H", data, off)[0]
        if tag == 338:
            struct.pack_into(endian + "H", data, off + 8, 1)
            return data, True
    return data, False


def find(stem):
    for folder in DIRS:
        if not os.path.isdir(folder):
            continue
        for entry in os.listdir(folder):
            if os.path.splitext(entry)[0].lower() == stem.lower():
                return os.path.join(folder, entry)
    return None


def main():
    stems = sys.argv[1:]
    if not stems:
        print("give at least one texture stem")
        return 1
    os.makedirs(OUT, exist_ok=True)
    for stem in stems:
        source = find(stem)
        if not source:
            print("%-24s missing" % stem)
            continue
        raw = open(source, "rb").read()
        if source.lower().endswith((".tif", ".tiff")):
            raw, patched = patch_extra_samples(raw)
        else:
            patched = False
        tmp = os.path.join(OUT, "_tmp_" + stem + os.path.splitext(source)[1])
        open(tmp, "wb").write(raw)
        image = Image.open(tmp)
        mode = image.mode
        image = image.convert("RGBA")
        target = os.path.join(OUT, stem + ".png")
        image.save(target)
        os.remove(tmp)
        alpha = image.split()[3]
        values = alpha.getdata()
        transparent = sum(1 for v in values if v < 8) / float(len(values))
        print("%-24s %s %s -> %s (%.0f%% transparent)" % (
            stem, os.path.splitext(source)[1], mode, os.path.basename(target), transparent * 100))
    return 0


if __name__ == "__main__":
    sys.exit(main())
