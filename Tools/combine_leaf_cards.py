"""Combine each leaf material's DIFFUSE colour with its OPACITY cutout.

The client alpha-tests prop cards against their opacity texture, so a leaf material has two images:
the diffuse carries the colour and the opacity image carries the cutout. Our Unreal material only
samples one texture, so this bakes them into one RGBA PNG:

    R,G,B = diffuse
    A     = alpha of the opacity TIFF (its fourth channel; see tif_alpha_png.py)

Output goes to Saved/converted_textures as <diffuse>__<opacity>.png, which is the name
place_objects looks up for that slot.

Run with a Python that has Pillow:

    python Tools/combine_leaf_cards.py
"""

import io
import json
import os
import struct
import sys

from PIL import Image

import sys as _sys

_sys.path.insert(0, r"C:/Users/tk/Desktop/lingxujie/Tools")
from tif_alpha_png import bleed_rgb  # noqa: E402  (same directory, shared helper)

STUDY = r"C:/Users/tk/Desktop/moxiang-study"
OUT = r"C:/Users/tk/Desktop/lingxujie/Saved/converted_textures"
SIDECARS = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/objects"
DIRS = [os.path.join(STUDY, "resources", n) for n in ("tif", "tga", "dds")]


def patch_extra_samples(data):
    data = bytearray(data)
    if data[0:2] != b"II" and data[0:2] != b"MM":
        return data
    little = data[0:2] == b"II"
    endian = "<" if little else ">"
    ifd = struct.unpack_from(endian + "I", data, 4)[0]
    entries = struct.unpack_from(endian + "H", data, ifd)[0]
    for i in range(entries):
        offset = ifd + 2 + i * 12
        tag = struct.unpack_from(endian + "H", data, offset)[0]
        if tag == 338:
            struct.pack_into(endian + "H", data, offset + 8, 1)
            break
    return data


def find(name):
    stem = os.path.splitext(name)[0].lower()
    for folder in DIRS:
        if not os.path.isdir(folder):
            continue
        for entry in os.listdir(folder):
            if os.path.splitext(entry)[0].lower() == stem:
                return os.path.join(folder, entry)
    return None


def load_rgba(path):
    raw = open(path, "rb").read()
    if path.lower().endswith((".tif", ".tiff")):
        raw = patch_extra_samples(raw)
    tmp = os.path.join(OUT, "_tmp" + os.path.splitext(path)[1])
    open(tmp, "wb").write(raw)
    image = Image.open(tmp).convert("RGBA")
    os.remove(tmp)
    return image


def pairs():
    seen = set()
    for entry in sorted(os.listdir(SIDECARS)):
        if not entry.endswith(".materials.json"):
            continue
        with io.open(os.path.join(SIDECARS, entry), encoding="utf-8") as handle:
            slots = json.load(handle).get("slots", [])
        for item in slots:
            diffuse = (item.get("diffuse") or "").strip()
            opacity = (item.get("opacity") or "").strip()
            if not diffuse or not opacity:
                continue
            if os.path.splitext(diffuse)[0].lower() == os.path.splitext(opacity)[0].lower():
                continue
            seen.add((diffuse, opacity))
    return sorted(seen)


def main():
    os.makedirs(OUT, exist_ok=True)
    made = 0
    for diffuse, opacity in pairs():
        colour_path = find(diffuse)
        alpha_path = find(opacity)
        if not colour_path or not alpha_path:
            print("%-28s + %-28s missing source" % (diffuse, opacity))
            continue
        colour = load_rgba(colour_path)
        alpha = load_rgba(alpha_path)
        if alpha.size != colour.size:
            alpha = alpha.resize(colour.size)
        # Colour bleeds into the transparent border first, so filtering cannot average black in.
        colour = bleed_rgb(colour)
        red, green, blue, _ = colour.split()
        _, _, _, mask = alpha.split()
        combined = Image.merge("RGBA", (red, green, blue, mask))
        name = os.path.splitext(diffuse)[0] + "__" + os.path.splitext(opacity)[0] + ".png"
        combined.save(os.path.join(OUT, name))
        values = list(mask.getdata())
        transparent = sum(1 for value in values if value < 128) / float(len(values))
        print("%-28s + %-28s -> %s (%.0f%% cut away)"
              % (diffuse, opacity, name, transparent * 100))
        made += 1
    print("combined %d leaf cards" % made)


if __name__ == "__main__":
    main()
