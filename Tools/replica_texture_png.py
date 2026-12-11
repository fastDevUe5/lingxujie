"""Lossless base-surface -> PNG conversion for the LXJ-454 texture replica import.

Pure standard library only (no Pillow, no numpy): this module is imported by scripts that run
inside the editor's bundled Python 3.11, which ships neither.

The decoder formulas are the ones the research side measured byte-exact against Pillow 12.3.0 on
35,773 surfaces (`moxiang-study/Tools/image_pixels.py`, revisited here without numpy). Note that
`Tools/dds_to_png.py` uses a different 5/6-bit expansion and does NOT reproduce the census hash;
that file is used by the character pipeline and must not be changed or reused here.

Contract:
  * `decode_base_surface(record, payload)` returns visual top-to-bottom RGBA8 bytes for the base
    (mip 0 / first) surface only, exactly the byte string the census hashed.
  * `png_encode` writes 8-bit RGBA, non-interlaced, filter 0 (None) rows, so our own PNGs decode
    without the slower Paeth/Up paths.
  * `png_decode` accepts 8-bit RGB/RGBA non-interlaced PNGs with any of the five filters, because
    the official UTextureExporterPNG output uses libpng's filter heuristic.
"""

import hashlib
import json
import os
import re
import struct
import zlib

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESEARCH_ROOT = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")
CENSUS_RECORDS = os.path.join(RESEARCH_ROOT, "Reports", "image-census-records.jsonl")
CENSUS_SUMMARY = os.path.join(RESEARCH_ROOT, "Reports", "image-census.json")
ASSET_ROOT = "/Game/Replica/Textures"
LOCAL_ROOT = os.path.join(PROJECT_ROOT, "Saved", "ReplicaTexture")

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_KEEP = re.compile(r"[A-Za-z0-9_-]")


class ConversionError(Exception):
    pass


# --------------------------------------------------------------------------------------- identity

def parse_identity(identity):
    """Split `loose:<logical>` / `pak:<pak>#<index>:<logical>` into (bucket, logical, index)."""
    if identity.startswith("loose:"):
        return "Loose", identity[len("loose:"):], None
    if not identity.startswith("pak:"):
        raise ConversionError("unknown identity: %r" % identity)
    body = identity[len("pak:"):]
    head, logical = body.split(":", 1)
    pak, index = head.rsplit("#", 1)
    return os.path.splitext(pak)[0], logical, int(index)


def sanitize(text):
    """Keep [A-Za-z0-9_-]; encode every other character deterministically.

    The task card said "replace every other character with _", but the census contains four
    Korean paths and two of them (monster.pak #72/#73) collapse to the same `________tga` under a
    plain underscore replacement (measured 2026-12-11). The owner chose `u<hex>` encoding for
    non-ASCII characters so the mapping stays unique and reversible; every ASCII character still
    follows the card rule.
    """
    out = []
    for ch in text:
        if _KEEP.match(ch):
            out.append(ch)
        elif ord(ch) > 127:
            out.append("u%04X" % ord(ch))
        else:
            out.append("_")
    return "".join(out)


def object_path(identity):
    """Pack-qualified asset path: /Game/Replica/Textures/<Bucket>/<dirs>/<stem>__<ext>."""
    bucket, logical, _ = parse_identity(identity)
    logical = logical.replace("\\", "/")
    parts = [p for p in logical.split("/") if p]
    filename = parts[-1]
    dirs = [sanitize(p) for p in parts[:-1]]
    stem, ext = os.path.splitext(filename)
    name = sanitize(stem) + "__" + ext.lstrip(".").lower()
    return "/".join([ASSET_ROOT, bucket] + dirs + [name])


def asset_folder_and_name(identity):
    path = object_path(identity)
    folder, name = path.rsplit("/", 1)
    return folder, name


def png_relative_path(identity):
    """Local PNG mirror of the asset path (always with a .png extension: UTextureFactory picks
    the importer from the file extension, so an extensionless PNG is rejected silently)."""
    path = object_path(identity)
    return os.path.relpath(path, ASSET_ROOT).replace("\\", "/") + ".png"


def payload_path(record):
    """Research-area payload file for one census record (see research Tools/payloads.py)."""
    if record["kind"] == "loose":
        return os.path.join(RESEARCH_ROOT, "client", record["logical_path"])
    pak = record["identity"][len("pak:"):].split("#", 1)[0]
    stem = os.path.splitext(pak)[0]
    return os.path.join(RESEARCH_ROOT, "extracted", stem, record["logical_path"])


# -------------------------------------------------------------------------------------- decoders

def _expand565(color):
    red = (color >> 11) & 31
    green = (color >> 5) & 63
    blue = color & 31
    return ((red << 3) | (red >> 2), (green << 2) | (green >> 4), (blue << 3) | (blue >> 2))


def decode_dxt1(payload, width, height):
    blocks_x = (width + 3) // 4
    blocks_y = (height + 3) // 4
    expected = blocks_x * blocks_y * 8
    if len(payload) != expected:
        raise ConversionError("DXT1 payload %d != %d" % (len(payload), expected))
    stride = blocks_x * 16
    canvas = bytearray(stride * blocks_y * 4)
    unpack = struct.unpack_from
    pos = 0
    for by in range(blocks_y):
        base = by * 4 * stride
        for bx in range(blocks_x):
            c0, c1, bits = unpack("<HHI", payload, pos)
            pos += 8
            r0, g0, b0 = _expand565(c0)
            r1, g1, b1 = _expand565(c1)
            if c0 > c1:
                palette = (
                    bytes((r0, g0, b0, 255)),
                    bytes((r1, g1, b1, 255)),
                    bytes(((2 * r0 + r1) // 3, (2 * g0 + g1) // 3, (2 * b0 + b1) // 3, 255)),
                    bytes(((r0 + 2 * r1) // 3, (g0 + 2 * g1) // 3, (b0 + 2 * b1) // 3, 255)),
                )
            else:
                palette = (
                    bytes((r0, g0, b0, 255)),
                    bytes((r1, g1, b1, 255)),
                    bytes(((r0 + r1) // 2, (g0 + g1) // 2, (b0 + b1) // 2, 255)),
                    bytes((0, 0, 0, 0)),
                )
            offset = base + bx * 16
            for row in range(4):
                indices = (bits >> (row * 8)) & 0xFF
                canvas[offset:offset + 16] = (
                    palette[indices & 3] + palette[(indices >> 2) & 3]
                    + palette[(indices >> 4) & 3] + palette[(indices >> 6) & 3])
                offset += stride
    if width % 4 == 0 and height % 4 == 0:
        return bytes(canvas)
    row_bytes = width * 4
    full_row = blocks_x * 16
    out = bytearray(row_bytes * height)
    for y in range(height):
        src = y * full_row
        out[y * row_bytes:(y + 1) * row_bytes] = canvas[src:src + row_bytes]
    return bytes(out)


def decode_bgra8888(payload, width, height):
    if len(payload) != width * height * 4:
        raise ConversionError("BGRA8888 payload %d != %d" % (len(payload), width * height * 4))
    stride = width * 4
    out = bytearray(stride * height)
    for y in range(height):
        src = payload[y * stride:(y + 1) * stride]
        row = bytearray(stride)
        row[0::4] = src[2::4]
        row[1::4] = src[1::4]
        row[2::4] = src[0::4]
        row[3::4] = src[3::4]
        out[y * stride:(y + 1) * stride] = row
    return bytes(out)


def decode_tga(data, layout):
    width, height = layout["width"], layout["height"]
    depth = layout["depth"]
    channels = depth // 8
    start = layout["pixel_offset"]
    size = layout["pixel_size"]
    row_bytes = width * channels
    raw = data[start:start + size]
    if len(raw) != size:
        raise ConversionError("TGA pixel range truncated")
    out = bytearray(width * height * 4)
    for y in range(height):
        source_row = (height - 1 - y) if layout["bottom_to_top"] else y
        src = raw[source_row * row_bytes:(source_row + 1) * row_bytes]
        row = bytearray(width * 4)
        if layout["right_to_left"]:
            src = b"".join(src[i:i + channels]
                           for i in range((width - 1) * channels, -1, -channels))
        if channels == 4:
            row[0::4] = src[2::4]
            row[1::4] = src[1::4]
            row[2::4] = src[0::4]
            row[3::4] = src[3::4]
        else:
            row[0::4] = src[2::3]
            row[1::4] = src[1::3]
            row[2::4] = src[0::3]
            row[3::4] = b"\xff" * width
        out[y * width * 4:(y + 1) * width * 4] = row
    return bytes(out)


def _tiff_orientation(rgba, width, height, orientation):
    """Apply TIFF orientation. The census measured orientation=1 for all 1,100 surfaces; any other
    value is rejected instead of being guessed, because a wrong guess would change the hash."""
    if orientation != 1:
        raise ConversionError("TIFF orientation %d was never measured; refusing to guess"
                              % orientation)
    return rgba


def decode_tiff(data, surface):
    width, height, samples = surface["width"], surface["height"], surface["samples"]
    rows_per_strip = surface["rows_per_strip"]
    row_bytes = width * samples
    pixels = bytearray(row_bytes * height)
    for strip, (offset, size) in enumerate(surface["ranges"]):
        rows = min(rows_per_strip, height - strip * rows_per_strip)
        expected = row_bytes * rows
        if size != expected:
            raise ConversionError("TIFF strip %d bytes %d != %d" % (strip, size, expected))
        start = strip * rows_per_strip * row_bytes
        pixels[start:start + expected] = data[offset:offset + expected]
    if samples == 3:
        rgba = bytearray(width * height * 4)
        rgba[0::4] = pixels[0::3]
        rgba[1::4] = pixels[1::3]
        rgba[2::4] = pixels[2::3]
        rgba[3::4] = b"\xff" * (width * height)
    elif samples == 4:
        rgba = bytes(pixels)
    else:
        raise ConversionError("TIFF samples %d unsupported" % samples)
    if surface["orientation"] != 1:
        rgba = _tiff_orientation(rgba, width, height, surface["orientation"])
    return bytes(rgba)


def decode_base_surface(record, payload):
    """Decode the base surface the census hashed. Returns (width, height, rgba bytes)."""
    pixel = record["pixels"][0]
    layout = record["container"]
    kind = layout["kind"]
    if kind == "dds":
        surface = layout["surfaces"][pixel["surface"]]
        if surface["level"] != 0:
            raise ConversionError("DDS first surface is mip %d" % surface["level"])
        offset, size = surface["offset"], surface["size"]
        chunk = payload[offset:offset + size]
        if layout["profile"] == "DXT1":
            rgba = decode_dxt1(chunk, surface["width"], surface["height"])
        else:
            rgba = decode_bgra8888(chunk, surface["width"], surface["height"])
    elif kind == "tga":
        rgba = decode_tga(payload, layout)
    elif kind == "tiff":
        surface = layout["surfaces"][pixel["surface"]]
        rgba = decode_tiff(payload, surface)
    else:
        raise ConversionError("unknown container kind %r" % kind)
    width, height = pixel["width"], pixel["height"]
    if len(rgba) != width * height * 4:
        raise ConversionError("decoded %d bytes, expected %d" % (len(rgba), width * height * 4))
    return width, height, rgba


# -------------------------------------------------------------------------------------- PNG I/O

def _png_chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def png_encode(rgba, width, height):
    if len(rgba) != width * height * 4:
        raise ConversionError("png_encode size mismatch")
    stride = width * 4
    rows = bytearray((stride + 1) * height)
    for y in range(height):
        at = y * (stride + 1)
        rows[at:at + stride + 1] = b"\x00" + rgba[y * stride:(y + 1) * stride]
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (PNG_SIGNATURE + _png_chunk(b"IHDR", header)
            + _png_chunk(b"IDAT", zlib.compress(bytes(rows), 6))
            + _png_chunk(b"IEND", b""))


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def _unfilter(raw, width, height, bpp):
    stride = width * bpp
    out = bytearray(stride * height)
    previous = bytearray(stride)
    pos = 0
    for y in range(height):
        filter_type = raw[pos]
        pos += 1
        line = bytearray(raw[pos:pos + stride])
        pos += stride
        if filter_type == 0:
            pass
        elif filter_type == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 255
        elif filter_type == 2:
            for i in range(stride):
                line[i] = (line[i] + previous[i]) & 255
        elif filter_type == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + previous[i]) >> 1)) & 255
        elif filter_type == 4:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                up = previous[i]
                upper_left = previous[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + _paeth(left, up, upper_left)) & 255
        else:
            raise ConversionError("PNG filter type %d unsupported" % filter_type)
        out[y * stride:(y + 1) * stride] = line
        previous = line
    return out


def png_decode(blob):
    """Decode an 8-bit RGB/RGBA non-interlaced PNG to (width, height, RGBA bytes)."""
    if blob[:8] != PNG_SIGNATURE:
        raise ConversionError("not a PNG")
    pos = 8
    width = height = depth = color_type = interlace = None
    idat = []
    while pos < len(blob):
        length = struct.unpack_from(">I", blob, pos)[0]
        tag = blob[pos + 4:pos + 8]
        data = blob[pos + 8:pos + 8 + length]
        pos += 12 + length
        if tag == b"IHDR":
            width, height, depth, color_type, _compression, _filter, interlace = struct.unpack(
                ">IIBBBBB", data)
        elif tag == b"IDAT":
            idat.append(data)
        elif tag == b"IEND":
            break
    if width is None:
        raise ConversionError("PNG has no IHDR")
    if depth != 8 or interlace != 0 or color_type not in (0, 2, 4, 6):
        raise ConversionError("PNG depth/type/interlace %d/%d/%d unsupported"
                              % (depth, color_type, interlace))
    bpp = {0: 1, 2: 3, 4: 2, 6: 4}[color_type]
    raw = zlib.decompress(b"".join(idat))
    stride = width * bpp
    if len(raw) != (stride + 1) * height:
        raise ConversionError("PNG raw size %d != %d" % (len(raw), (stride + 1) * height))
    pixels = _unfilter(raw, width, height, bpp)
    if color_type == 6:
        return width, height, bytes(pixels)
    rgba = bytearray(width * height * 4)
    if color_type == 2:
        rgba[0::4] = pixels[0::3]
        rgba[1::4] = pixels[1::3]
        rgba[2::4] = pixels[2::3]
        rgba[3::4] = b"\xff" * (width * height)
    elif color_type == 0:
        rgba[0::4] = pixels
        rgba[1::4] = pixels
        rgba[2::4] = pixels
        rgba[3::4] = b"\xff" * (width * height)
    else:  # 4 = grayscale + alpha
        rgba[0::4] = pixels[0::2]
        rgba[1::4] = pixels[0::2]
        rgba[2::4] = pixels[0::2]
        rgba[3::4] = pixels[1::2]
    return width, height, bytes(rgba)


# --------------------------------------------------------------------------------------- helpers

def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path, chunk_size=1024 * 1024):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


# ---------------------------------------------------------------------------------------- ledger

INPUTS = os.path.join(LOCAL_ROOT, "inputs.json")
CONVERSION = os.path.join(LOCAL_ROOT, "conversion.jsonl")
CONVERSION_FAILURES = os.path.join(LOCAL_ROOT, "conversion_failures.jsonl")
ASSETS = os.path.join(LOCAL_ROOT, "assets.jsonl")
IMPORT_FAILURES = os.path.join(LOCAL_ROOT, "import_failures.jsonl")
VERIFY = os.path.join(LOCAL_ROOT, "verify.jsonl")
VERIFY_STATE = os.path.join(LOCAL_ROOT, "verify_state.json")
COMMAND = os.path.join(LOCAL_ROOT, "command.json")
PNG_ROOT = os.path.join(LOCAL_ROOT, "png")
EXPORT_ROOT = os.path.join(LOCAL_ROOT, "exported")


def ensure_dirs():
    for folder in (LOCAL_ROOT, PNG_ROOT, EXPORT_ROOT):
        os.makedirs(folder, exist_ok=True)


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path, rows):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, path)


def append_jsonl(path, row):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def canonical_sha(rows):
    """Stable hash of a ledger: sorted by identity/object_path, canonical JSON per line."""
    key = "object_path" if rows and "object_path" in rows[0] else "identity"
    lines = [json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows]
    lines.sort()
    return hashlib.sha256(("\n".join(lines) + "\n").encode("utf-8")).hexdigest()


def load_conversion():
    return {row["identity"]: row for row in read_jsonl(CONVERSION)}


def load_assets():
    return {row["identity"]: row for row in read_jsonl(ASSETS)}


def read_command(cli_mode=None, cli_limit=None):
    """Resolve the run mode.

    `Tools/uepy.sh` forwards only a code file (`run_python(code)`), never argv, so a mode passed on
    the shell command line cannot reach the editor. The mode therefore lives in
    `Saved/ReplicaTexture/command.json` ({"mode": "convert", "limit": 300}); a direct
    `py Tools/replica_texture_import.py --convert` still works because argv is honoured when the
    script is launched by Python itself.
    """
    mode, limit = cli_mode, cli_limit
    if os.path.exists(COMMAND):
        try:
            with open(COMMAND, encoding="utf-8-sig") as handle:
                payload = json.load(handle)
        except (OSError, json.JSONDecodeError):
            payload = {}
        mode = mode or payload.get("mode")
        if limit is None:
            limit = payload.get("limit")
    if not mode:
        mode = "status"
    if limit is not None:
        limit = int(limit)
    return mode, limit

