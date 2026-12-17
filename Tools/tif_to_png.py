"""Convert a client .tif texture to a plain PNG Unreal accepts (pure stdlib, like dds_to_png.py).

Lossless: all channels are kept unchanged (the face TIFs carry an alpha channel the same-name DXT1
DDS lacks; LXJ-410 used it for the translucent face material), `--flip` only reverses the row order.

The fixed client's .tif character textures are uncompressed 8-bit RGB/RGBA strips.  LXJ-518
measured that the .tif and .dds files of the same stem are different pictures, and that the .tif
variant is stored bottom-up relative to the mod's UVs: m_face01/02, m_hair03 and w_hair01 show
their real features only when the rows are flipped (Saved/scratch/lxj518/conv_test.png).  The
caller therefore asks for `flip=True` / `--flip`; the .dds variant is used unflipped.

    python Tools/tif_to_png.py <input.tif> <output.png> [--flip]

Supported: classic TIFF (II/MM), compression 1 (none), photometric 2 (RGB), planar 1, 8 bits per
channel, 3 or 4 samples (RGB / RGBA), one or more strips.  Anything else raises.
"""

import os
import struct
import sys

_TOOLS = os.path.dirname(os.path.abspath(__file__))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

import dds_to_png  # noqa: E402 - reuse write_png and flip_rows


def _read_ifd(data, endian):
    magic, ifd = struct.unpack_from(endian + "HI", data, 2)
    if magic != 42:
        raise ValueError("not a classic TIFF (magic %d)" % magic)
    count = struct.unpack_from(endian + "H", data, ifd)[0]
    tags = {}
    widths = {1: 1, 2: 1, 3: 2, 4: 4}
    codes = {1: "B", 3: "H", 4: "I"}
    for index in range(count):
        offset = ifd + 2 + index * 12
        tag, kind, number = struct.unpack_from(endian + "HHI", data, offset)
        if kind not in codes:
            continue
        total = widths[kind] * number
        at = offset + 8 if total <= 4 else struct.unpack_from(endian + "I", data, offset + 8)[0]
        tags[tag] = list(struct.unpack_from(endian + codes[kind] * number, data, at))
    return tags


def decode(path):
    with open(path, "rb") as handle:
        data = handle.read()
    if data[:2] == b"II":
        endian = "<"
    elif data[:2] == b"MM":
        endian = ">"
    else:
        raise ValueError("not a TIFF file: %s" % path)
    tags = _read_ifd(data, endian)
    width = tags[256][0]
    height = tags[257][0]
    bits = tags.get(258, [8, 8, 8])
    samples = tags.get(277, [len(bits)])[0]
    compression = tags.get(259, [1])[0]
    photometric = tags.get(262, [2])[0]
    planar = tags.get(284, [1])[0]
    if compression != 1:
        raise ValueError("unsupported TIFF compression %d (only none)" % compression)
    if photometric != 2:
        raise ValueError("unsupported TIFF photometric %d (only RGB)" % photometric)
    if planar != 1:
        raise ValueError("unsupported TIFF planar config %d" % planar)
    if any(bit != 8 for bit in bits):
        raise ValueError("unsupported TIFF bit depths %s (only 8)" % bits)
    if samples not in (3, 4):
        raise ValueError("unsupported TIFF samples %d (only RGB/RGBA)" % samples)
    offsets = tags[273]
    counts = tags[279]
    rows_per_strip = tags.get(278, [height])[0]
    pixels = bytearray(width * height * 4)
    row = 0
    for offset, count in zip(offsets, counts):
        chunk = data[offset:offset + count]
        rows = min(rows_per_strip, height - row)
        for y in range(rows):
            source = y * width * samples
            target = (row + y) * width * 4
            for x in range(width):
                s = source + x * samples
                d = target + x * 4
                pixels[d] = chunk[s]
                pixels[d + 1] = chunk[s + 1]
                pixels[d + 2] = chunk[s + 2]
                pixels[d + 3] = chunk[s + 3] if samples == 4 else 255
        row += rows
    if row != height:
        raise ValueError("TIFF strips cover %d of %d rows" % (row, height))
    return width, height, pixels, samples


def read_rgba(path):
    """(width, height, RGBA pixels) of an 8-bit RGBA TIFF - the pre-LXJ-518 entry point kept."""
    width, height, pixels, samples = decode(path)
    if samples != 4:
        raise ValueError("only 8-bit RGBA TIFF is supported")
    return width, height, pixels


def convert(source, target, flip=False):
    width, height, pixels, _samples = decode(source)
    if flip:
        pixels = dds_to_png.flip_rows(pixels, width, height)
    dds_to_png.write_png(target, width, height, pixels)
    return width, height


def main(argv):
    args = [item for item in argv[1:] if item != "--flip"]
    if len(args) < 2:
        print("usage: tif_to_png.py <input.tif> <output.png> [--flip]")
        return 1
    _width, _height, _pixels, samples = decode(args[0])
    width, height = convert(args[0], args[1], "--flip" in argv)
    print("tif_to_png: %dx%d RGBA (samples=%d) flip=%s -> %s"
          % (width, height, samples, "--flip" in argv, args[1]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
