"""Convert a client .dds texture to a plain PNG so Unreal's importer accepts it.

Unreal 5.8 routes .dds files through Interchange, and Interchange's DDS translator rejects the
client set's files: they are legacy DXT1 with a partial mip chain (the log says
"DDS DXGIFormat not supported: 71 : BC1_UNORM" and "must either be a single base mip, or a full
mip chain, not a partial mip chain"). The result is no texture asset at all and a flat-coloured
bamboo material. This decodes the base mip in pure stdlib Python and writes an RGBA PNG, which the
importer handles without complaints.

    python Tools/dds_to_png.py <input.dds> <output.png>

Supported: DXT1 (BC1) and DXT5 (BC3), legacy fourCC or a DX10 header. Only the base mip is used.
"""

import os
import struct
import sys
import zlib

MAGIC = b"DDS "
HEADER_SIZE = 128
DX10_SIZE = 20

DXGI_BC1 = 71
DXGI_BC3 = 77


def _rgb565(value):
    red = (value >> 11) & 0x1F
    green = (value >> 5) & 0x3F
    blue = value & 0x1F
    return (
        (red * 255 + 15) // 31,
        (green * 255 + 31) // 63,
        (blue * 255 + 15) // 31,
    )


def _mix(first, second, weight):
    return tuple(int(first[i] * (1.0 - weight) + second[i] * weight + 0.5) for i in range(3))


def _decode_colour_block(data, offset, transparent_mode):
    """Return the 16 RGBA colours of one 4x4 colour block, row-major."""
    colour0, colour1, bits = struct.unpack_from("<HHI", data, offset)
    a = _rgb565(colour0)
    b = _rgb565(colour1)
    if colour0 > colour1:
        palette = (a + (255,), b + (255,), _mix(a, b, 1.0 / 3.0) + (255,),
                   _mix(a, b, 2.0 / 3.0) + (255,))
    else:
        palette = (a + (255,), b + (255,), _mix(a, b, 0.5) + (255,), (0, 0, 0, 0))
    out = []
    for index in range(16):
        code = (bits >> (2 * index)) & 0x3
        out.append(palette[code])
    return out


def _decode_alpha_block(data, offset):
    a0, a1 = data[offset], data[offset + 1]
    bits = int.from_bytes(data[offset + 2:offset + 8], "little")
    if a0 > a1:
        palette = [a0, a1] + [((7 - i) * a0 + i * a1) // 7 for i in range(1, 7)]
    else:
        palette = [a0, a1] + [((5 - i) * a0 + i * a1) // 5 for i in range(1, 5)] + [0, 255]
    out = []
    for index in range(16):
        out.append(palette[(bits >> (3 * index)) & 0x7])
    return out


def _read_header(data):
    if len(data) < HEADER_SIZE or data[:4] != MAGIC:
        raise ValueError("not a DDS file")
    height, width = struct.unpack_from("<II", data, 12)
    fourcc = data[84:88]
    offset = HEADER_SIZE
    dxgi = None
    if fourcc == b"DX10":
        if len(data) < HEADER_SIZE + DX10_SIZE:
            raise ValueError("truncated DX10 header")
        dxgi = struct.unpack_from("<I", data, HEADER_SIZE)[0]
        offset = HEADER_SIZE + DX10_SIZE
    if fourcc == b"DXT1" or dxgi == DXGI_BC1:
        return width, height, "bc1", offset
    if fourcc == b"DXT5" or dxgi == DXGI_BC3:
        return width, height, "bc3", offset
    raise ValueError("unsupported DDS format %r dxgi=%r" % (fourcc, dxgi))


def decode(path):
    with open(path, "rb") as handle:
        data = handle.read()
    width, height, kind, offset = _read_header(data)
    pixels = bytearray(width * height * 4)
    blocks_x = (width + 3) // 4
    blocks_y = (height + 3) // 4
    block_size = 8 if kind == "bc1" else 16
    cursor = offset
    for by in range(blocks_y):
        for bx in range(blocks_x):
            if kind == "bc1":
                colours = _decode_colour_block(data, cursor, True)
            else:
                alphas = _decode_alpha_block(data, cursor)
                colours = _decode_colour_block(data, cursor + 8, False)
                colours = [colours[i][:3] + (alphas[i],) for i in range(16)]
            cursor += block_size
            for py in range(4):
                y = by * 4 + py
                if y >= height:
                    continue
                for px in range(4):
                    x = bx * 4 + px
                    if x >= width:
                        continue
                    r, g, b, a = colours[py * 4 + px]
                    base = (y * width + x) * 4
                    pixels[base:base + 4] = bytes((r, g, b, a))
    return width, height, pixels


def _chunk(tag, payload):
    return (struct.pack(">I", len(payload)) + tag + payload +
            struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF))


def write_png(path, width, height, pixels):
    stride = width * 4
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header) +
           _chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + _chunk(b"IEND", b""))
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(path, "wb") as handle:
        handle.write(png)


def flip_rows(pixels, width, height):
    """Return the pixel buffer with the image flipped vertically.

    The client's textures are authored bottom-up (research area
    Docs/MoXiang/textures/README.md: "上下颠倒（bottom-up）存放"), so a texture read as a plain DDS is upside
    down. Character textures are atlases and must be flipped; the caller asks for this with --flip.
    """
    stride = width * 4
    flipped = bytearray(len(pixels))
    for y in range(height):
        source = (height - 1 - y) * stride
        flipped[y * stride:(y + 1) * stride] = pixels[source:source + stride]
    return flipped


def convert(source, target, flip=False):
    width, height, pixels = decode(source)
    if flip:
        pixels = flip_rows(pixels, width, height)
    write_png(target, width, height, pixels)
    return width, height


def main(argv):
    args = [item for item in argv[1:] if item != "--flip"]
    if len(args) < 2:
        print("usage: dds_to_png.py <input.dds> <output.png> [--flip]")
        return 1
    width, height = convert(args[0], args[1], "--flip" in argv)
    print("converted %dx%d%s -> %s" % (width, height, " (flipped)" if "--flip" in argv else "", args[1]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
