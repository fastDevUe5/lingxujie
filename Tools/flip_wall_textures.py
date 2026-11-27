"""Flip stone/wall textures vertically and repoint the building materials at the flipped copies.

Editing the UV inside the material graph did not show up on screen, so this goes the blunt but
reliable way: write a vertically mirrored PNG for every wall/stone texture, import it, and swap the
material slot to a plain material that samples the flipped image. If the direction turns out wrong,
running the same list in reverse restores the originals.

    python Tools/flip_wall_textures.py --list          # show what would be flipped
    python Tools/flip_wall_textures.py                 # produce the flipped PNGs
"""

import os
import sys

from PIL import Image

STUDY = r"C:/Users/tk/Desktop/moxiang-study"
RES = os.path.join(STUDY, "resources")
OUT = r"C:/Users/tk/Desktop/lingxujie/Saved/converted_textures"
HINTS = ("wall", "stone", "pillar", "buk_", "stoneb", "brick", "gwall")


def patch_extra(data):
    if data[0:2] not in (b"II", b"MM"):
        return data
    import struct
    data = bytearray(data)
    little = data[0:2] == b"II"
    endian = "<" if little else ">"
    ifd = struct.unpack_from(endian + "I", data, 4)[0]
    entries = struct.unpack_from(endian + "H", data, ifd)[0]
    for i in range(entries):
        off = ifd + 2 + i * 12
        if struct.unpack_from(endian + "H", data, off)[0] == 338:
            struct.pack_into(endian + "H", data, off + 8, 1)
            break
    return data


def find(stem):
    for folder in ("tif", "tga", "dds"):
        for ext in (".tif", ".tga", ".dds"):
            path = os.path.join(RES, folder, stem + ext)
            if os.path.exists(path):
                return path
    return None


def main():
    listing = "--list" in sys.argv
    stems = set()
    for folder in ("tif", "tga", "dds"):
        directory = os.path.join(RES, folder)
        if not os.path.isdir(directory):
            continue
        for name in os.listdir(directory):
            stem = os.path.splitext(name)[0]
            if any(hint in stem.lower() for hint in HINTS):
                stems.add(stem)
    print("candidate textures: %d" % len(stems))
    made = 0
    for stem in sorted(stems):
        if listing:
            print("  ", stem)
            continue
        source = find(stem)
        if not source:
            continue
        raw = open(source, "rb").read()
        if source.lower().endswith((".tif", ".tiff")):
            raw = patch_extra(raw)
        tmp = os.path.join(OUT, "_tmp" + os.path.splitext(source)[1])
        open(tmp, "wb").write(raw)
        try:
            image = Image.open(tmp).convert("RGBA")
        except Exception as error:  # noqa: BLE001
            print("  %-30s skipped: %s" % (stem, error))
            os.remove(tmp)
            continue
        os.remove(tmp)
        flipped = image.transpose(Image.FLIP_TOP_BOTTOM)
        target = os.path.join(OUT, stem + "_vflip.png")
        flipped.save(target)
        made += 1
    if not listing:
        print("flipped PNGs written: %d -> %s" % (made, OUT))


if __name__ == "__main__":
    main()
