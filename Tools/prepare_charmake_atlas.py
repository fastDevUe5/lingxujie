"""Extract the CharMake UI atlas (Image/2D/1.tif, page 0) as an RGBA PNG.

Source: the installed 2026 client (D41 acceptance baseline, LXJ-764 re-take) -
LXJ_LIVE_INSTALL or C:\\MoyoI\\新墨香, Image/2D/1.tif (sha256 ab650b69..., 1024x1024 RGBA8 TIFF).
Data question (LXJ-756): the 2026 1.tif differs from the 2025 fixed source (5b560d79...) only in
the ALPHA channel inside the rects the implementation uses: dialog plates 179 -> 195, a few corner
pixels -> 0; RGB is identical.  Pass another TIFF path as argv[1] to extract that one instead
(LXJ-764: `py Tools/prepare_charmake_atlas.py <2025 path> <out>` reproduces the old d6d21c8f PNG).

Why: the client's TIF pages are uncompressed 8-bit RGB with four samples per pixel; the fourth channel is
the opacity used by the UI (ExtraSamples=0 means "unspecified" to Pillow, which drops it, so Pillow alone
would turn the transparent dialog body and leaf arrows opaque). The research area measured this
(Reports/image-census: tiff_unspecified_fourth_channel); for the dialog page the fourth channel is
verified here: the dialog body is (76,76,76,195) and the area around a leaf arrow is alpha 0.

The output is the import source for /Game/UI/CharMake/T_CharMakeAtlas. Only stdlib on purpose (engine py
has no Pillow); it reads the one uncompressed single-strip layout that the client's 2D pages use and
refuses anything else instead of guessing.

    py Tools/prepare_charmake_atlas.py
    # -> Assets/UI/char_make/T_CharMakeAtlas.png (294913 bytes, sha256 d3ee52fa...) + printed size/sha
"""
import hashlib
import os
import struct
import sys
import zlib

SOURCE = os.path.join(os.environ.get("LXJ_LIVE_INSTALL") or r"C:\MoyoI\新墨香",
                      "Image", "2D", "1.tif")
OUTPUT = r"Assets\UI\char_make\T_CharMakeAtlas.png"
EXPECTED_SIZE = (1024, 1024)


def read_ifd(data):
    if data[:4] != b"II*\x00":
        raise SystemExit("not a little-endian TIFF: %r" % data[:4])
    offset = struct.unpack_from("<I", data, 4)[0]
    count = struct.unpack_from("<H", data, offset)[0]
    tags = {}
    for index in range(count):
        entry = offset + 2 + index * 12
        tag, kind, n = struct.unpack_from("<HHI", data, entry)
        if kind == 3:
            size = n * 2
            start = entry + 8 if size <= 4 else struct.unpack_from("<I", data, entry + 8)[0]
            values = struct.unpack_from("<%dH" % n, data, start)
        elif kind == 4:
            size = n * 4
            start = entry + 8 if size <= 4 else struct.unpack_from("<I", data, entry + 8)[0]
            values = struct.unpack_from("<%dI" % n, data, start)
        else:
            continue
        tags[tag] = values[0] if n == 1 else values
    return tags


def png_rgba(width, height, rgba):
    def chunk(kind, payload):
        body = kind + payload
        return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    stride = width * 4
    raw = b"".join(b"\x00" + rgba[y * stride:(y + 1) * stride] for y in range(height))
    out = b"\x89PNG\r\n\x1a\n"
    out += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
    out += chunk(b"IDAT", zlib.compress(raw, 9))
    out += chunk(b"IEND", b"")
    return out


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else SOURCE
    out_path = sys.argv[2] if len(sys.argv) > 2 else OUTPUT
    data = open(path, "rb").read()
    tags = read_ifd(data)
    width = tags.get(256)
    height = tags.get(257)
    bits = tags.get(258)
    compression = tags.get(259)
    samples = tags.get(277)
    planar = tags.get(284)
    offsets = tags.get(273)
    counts = tags.get(279)
    if (width, height) != EXPECTED_SIZE:
        raise SystemExit("unexpected TIFF size %sx%s" % (width, height))
    if bits != (8, 8, 8, 8) or samples != 4 or compression != 1 or planar != 1:
        raise SystemExit("not the expected 8-bit 4-sample uncompressed layout: bits=%s samples=%s "
                         "compression=%s planar=%s" % (bits, samples, compression, planar))
    if not isinstance(offsets, int):
        offsets, counts = offsets[0], counts[0]
    if counts != width * height * 4:
        raise SystemExit("strip bytes %s != %s" % (counts, width * height * 4))
    rgba = data[offsets:offsets + counts]
    if len(rgba) != counts:
        raise SystemExit("strip is truncated")
    png = png_rgba(width, height, rgba)
    import os
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "wb") as handle:
        handle.write(png)
    print("TIFF %dx%d samples=%d extra=%s" % (width, height, samples, tags.get(338)))
    print("wrote %s (%d bytes) sha256=%s" % (out_path, len(png), hashlib.sha256(png).hexdigest()))
    print("RGBA sha256=%s" % hashlib.sha256(rgba).hexdigest())
    print("alpha sample: dialog body=%d titlebar=%d" % (
        rgba[(0 + 200) * width * 4 + (253 + 125) * 4 + 3],
        rgba[(0 + 5) * width * 4 + (253 + 125) * 4 + 3]))


if __name__ == "__main__":
    main()
