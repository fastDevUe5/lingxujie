"""Extract the fixed client's login bars (Image/2D/login_bar_{tm,bm}_1024.tif) as RGBA PNGs.

CCharMake::AfterRender draws two login bars over the creation scene:
    m_imageLoginBarTop.RenderSprite(..., (0, 0));
    m_imageLoginBarBottom.RenderSprite(..., (0, 640));
on the 1024x768 design screen.  The fixed client ships them as 1024x128 uncompressed 8-bit TIFFs
with four samples per pixel (the fourth channel is alpha, same layout as the UI atlas 1.tif):
    login_bar_tm_1024.tif  top:    rows 0..75 opaque, 76..127 transparent
    login_bar_bm_1024.tif  bottom: rows 0..51 transparent, 52..127 opaque
login_bar_bm_logo_1024.tif is the bottom bar WITH the publisher logos (moyo + eyasoft).  LXJ-777:
reference 01/05/07/08 show that logo bar on the login / select / char-make screens (logo pixel
widths and offsets match the texture 1:1), so the login screens use T_LoginBarBottomLogo; the
plain login_bar_bm_1024.tif stays as the no-logo variant.

    py Tools/prepare_login_bars.py
    # -> Assets/UI/char_make/T_LoginBarTop.png, T_LoginBarBottom.png, T_LoginBarBottomLogo.png
"""
import hashlib
import os
import struct
import sys
import zlib

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = r"C:\Users\tk\Desktop\moxiang-study\client\Image\2D"
OUT_DIR = os.path.join(PROJECT, "Assets", "UI", "char_make")
EXPECTED_SIZE = (1024, 128)
BARS = (
    ("top", "login_bar_tm_1024.tif", "T_LoginBarTop.png",
     "00c25ddf22aa9eac1be68a65cb893e62490d35dfc1fedbef99e15b59a34d3b8f",
     "ba618cb97f80a96a0d9984021e035a24efc48e8d81cf6eca424337fee0c2fd3b", (0, 75)),
    ("bottom", "login_bar_bm_1024.tif", "T_LoginBarBottom.png",
     "3271c6c35f0ac3e8f162da567dcba3d89d64dd02ed25ca80f4cc343a88f1c46c",
     "4e6157968f6c57459064fae2f206f55e883db40f474d755692dd327f134d827e", (52, 127)),
    ("bottom_logo", "login_bar_bm_logo_1024.tif", "T_LoginBarBottomLogo.png",
     "8ad5490e3b3c7bf94b7181afad4a09671b8111d460d7b191f4b17d8d2b20d64c",
     "4ae30953aac5af9b0ee559eefa645948fc6b80f843f2457e9c399659fb4f13c6", (52, 127)),
)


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
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    os.makedirs(OUT_DIR, exist_ok=True)
    problems = []
    for which, src_name, out_name, src_sha, out_sha, opaque_rows in BARS:
        path = os.path.join(SRC_DIR, src_name)
        if not os.path.exists(path):
            problems.append("missing source %s" % path)
            continue
        data = open(path, "rb").read()
        if hashlib.sha256(data).hexdigest() != src_sha:
            problems.append("unexpected sha256 for %s" % src_name)
            continue
        tags = read_ifd(data)
        width, height = tags.get(256), tags.get(257)
        if (width, height) != EXPECTED_SIZE:
            problems.append("%s size %sx%s != %s" % (src_name, width, height, EXPECTED_SIZE))
            continue
        if (tags.get(258) != (8, 8, 8, 8) or tags.get(277) != 4
                or tags.get(259) != 1 or tags.get(284) != 1):
            problems.append("%s unexpected TIFF layout" % src_name)
            continue
        offsets, counts = tags.get(273), tags.get(279)
        if not isinstance(offsets, int):
            offsets = offsets[0]
        if not isinstance(counts, int):
            counts = counts[0]
        if counts != width * height * 4:
            problems.append("%s strip bytes %s != %s" % (src_name, counts, width * height * 4))
            continue
        rgba = data[offsets:offsets + counts]
        if len(rgba) != counts:
            problems.append("%s strip truncated" % src_name)
            continue
        rows = [y for y in range(height)
                if any(rgba[(y * width + x) * 4 + 3] > 0 for x in range(0, width, 8))]
        span = (min(rows), max(rows)) if rows else None
        if span != opaque_rows:
            problems.append("%s opaque rows %s != %s" % (src_name, span, opaque_rows))
        png = png_rgba(width, height, rgba)
        png_sha = hashlib.sha256(png).hexdigest()
        if png_sha != out_sha:
            problems.append("%s PNG sha256 %s != frozen %s" % (out_name, png_sha, out_sha))
        out_path = os.path.join(OUT_DIR, out_name)
        with open(out_path, "wb") as handle:
            handle.write(png)
        print("%-6s <- %s (%dx%d, opaque rows %d..%d) -> %s sha256=%s" % (
            which, src_name, width, height, span[0], span[1], out_name, png_sha))
    if problems:
        for problem in problems:
            print("LOGIN_BARS_PROBLEM:", problem)
        print("LOGIN_BARS: FAIL problems=%d" % len(problems))
        return 1
    print("wrote %d bar textures to %s" % (len(BARS), OUT_DIR))
    print("LOGIN_BARS: PASS bars=%d" % len(BARS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
