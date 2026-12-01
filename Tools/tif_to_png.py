"""Losslessly convert an uncompressed 8-bit RGBA TIFF to a PNG for UE import.

The original m_face01.tif carries alpha that the same-name DXT1 DDS does not. This converter keeps all
four channels unchanged; --flip only changes row order to match the existing DDS-derived character input.

    py Tools/tif_to_png.py <input.tif> <output.png> --flip

Verification for the character source:
    py Saved/scratch/eye_research/compare_alpha.py
    # Original TIF fourth channel: non_255_count=2428, zero_count=276.
"""

import os
import struct
import sys

from dds_to_png import flip_rows, write_png


def read_rgba(path):
    data = open(path, "rb").read()
    if data[:2] not in (b"II", b"MM"):
        raise ValueError("not a TIFF")
    endian = "<" if data[:2] == b"II" else ">"
    if struct.unpack_from(endian + "H", data, 2)[0] != 42:
        raise ValueError("unsupported TIFF magic")
    ifd = struct.unpack_from(endian + "I", data, 4)[0]
    count = struct.unpack_from(endian + "H", data, ifd)[0]
    tags = {}
    sizes = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8}
    formats = {1: "B", 3: "H", 4: "I"}
    for i in range(count):
        offset = ifd + 2 + i * 12
        tag, kind, n = struct.unpack_from(endian + "HHI", data, offset)
        raw = data[offset + 8:offset + 12]
        size = sizes.get(kind, 1) * n
        payload = raw[:size] if size <= 4 else data[struct.unpack(endian + "I", raw)[0]:struct.unpack(endian + "I", raw)[0] + size]
        fmt = formats.get(kind)
        if fmt:
            tags[tag] = list(struct.unpack(endian + fmt * n, payload))
    width, height = tags[256][0], tags[257][0]
    if tags.get(258) != [8, 8, 8, 8] or tags.get(277) != [4]:
        raise ValueError("only 8-bit RGBA TIFF is supported")
    if tags.get(259) != [1] or tags.get(262) != [2] or tags.get(284, [1]) != [1]:
        raise ValueError("only uncompressed chunky RGB TIFF is supported")
    pixels = bytearray()
    for offset, size in zip(tags[273], tags[279]):
        pixels.extend(data[offset:offset + size])
    if len(pixels) != width * height * 4:
        raise ValueError("unexpected TIFF pixel count")
    return width, height, pixels


def convert(source, target, flip=False):
    width, height, pixels = read_rgba(source)
    if flip:
        pixels = flip_rows(pixels, width, height)
    write_png(target, width, height, pixels)
    return width, height


def main(argv):
    args = [item for item in argv[1:] if item != "--flip"]
    if len(args) != 2:
        print("usage: py Tools/tif_to_png.py <input.tif> <output.png> [--flip]")
        return 1
    width, height = convert(args[0], args[1], "--flip" in argv)
    print("converted %dx%d RGBA%s -> %s" % (width, height, " (flipped)" if "--flip" in argv else "", args[1]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
