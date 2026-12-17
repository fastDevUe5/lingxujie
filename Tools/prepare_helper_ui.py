"""LXJ-514: read the fixed client's character-creation helper (香香) data into the project.

Sources (read-only, fixed CN2025 client under the research area):

    Image/2D/helper.tif                     512x128 RGBA (4 samples, uncompressed), 6 frames 60x80
    Image/image_path.bin                    text table: index 22 -> ./image/2D/helper.tif 512 128
    Image/InterfaceScript/Helper.bin        $HELPER: #SCREENBASE 4 #WINDOWBASE 4 #OFFSET 10 116
                                            #HELPERINFO 10 500 60 80 5000, $MOTION 0 with 6 #ADDSPRITE
                                            22 (rect) 100
    Image/InterfaceScript/34.bin            $HELPERSPEECHDLG: #POINT 100 100 225 391, anchor 4,
                                            #OFFSET 10 -50, #ACTIVE 0, #AUTOCLOSE 0, #LINEHEIGHT 20,
                                            #TEXTRECT 10 15 202 385, balloon 9-slice (border 8) + tail,
                                            $BTN HSI_EXITBTN 13x13 (normal / over / press)
    Image/HelperSpeech_List.bin             $SPEECH: 150 pages, #PAGEINFO n 1 0 + #DIALOGUE n
    Image/Helper_Msg.bin                    blocked: CMHFile version base 15042016 has no known key,
                                            so the 150 dialogue texts stay undecodable (the balloon
                                            text area is left empty; nothing is guessed)

Decoded with the research area's CMHFile codec (Tools/mhfile_codec.py, read-only).  Outputs:

    Assets/UI/char_make/T_HelperSprite.png   512x128 RGBA PNG (raw TIFF strips -> PNG, same as the
                                             login bars in prepare_login_bars.py)
    Assets/UI/char_make/helper_ui.json       every constant the widget uses, with the source hashes

    py Tools/prepare_helper_ui.py
    py Tools/prepare_helper_ui.py --check     # recompute and compare with the files on disk
    # -> HELPER_UI_PREPARE: PASS (512x128 RGBA, 6 frames, 150 speech pages, weapon helper 2,4,3,5,6,7)
"""

import hashlib
import json
import os
import re
import struct
import sys
import zlib

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDY = os.environ.get("MOXIANG_STUDY") or r"C:\Users\tk\Desktop\moxiang-study"
RESEARCH_TOOLS = os.path.join(STUDY, "Tools")
CLIENT = os.path.join(STUDY, "client")
OUT_DIR = os.path.join(PROJECT, "Assets", "UI", "char_make")
PNG_OUT = os.path.join(OUT_DIR, "T_HelperSprite.png")
BALLOON_PNG = os.path.join(OUT_DIR, "T_HelperBalloon.png")
BALLOON_SIZE = 33      # 8 px border + 17 px centre + 8 px border (border from #BALLOONIMAGEBORDER)
BALLOON_CENTRE = 17
JSON_OUT = os.path.join(OUT_DIR, "helper_ui.json")
TSV = os.path.join(OUT_DIR, "char_make_options.tsv")

SOURCES = {
    "helper_tif": ("Image/2D/helper.tif",
                   "a5300044f4cb9b0edb40c3b04556bd324f4b7cfbac0f8e6f05051751d73e72ff"),
    "atlas_tif": ("Image/2D/1.tif",
                  "5b560d791dc7b76d40bbfd9f10c75d95e6801b67242c15b3f765c64d6b7bf04d"),
    "image_path": ("Image/image_path.bin",
                   "a1209a94a9600dd55956b46969ddd6201a6af4c7edfb9053366f397333fd9d7c"),
    "helper_bin": ("Image/InterfaceScript/Helper.bin",
                   "7e2270f8704d96b24c02c13cd201e7c67c385195d33881813dd8f88fa95c9290"),
    "speech_dlg": ("Image/InterfaceScript/34.bin",
                   "6d75d92823f1fc2030db69edfcddebad33b3f41531f7aa3a034cc73745e9f094"),
    "speech_list": ("Image/HelperSpeech_List.bin",
                    "245d692c04ac221ae1c67a5f11af1b37bdf0738e279800331e54968ff81a027a"),
    "helper_msg": ("Image/Helper_Msg.bin",
                   "3e85fae017c680715ef992085892aebd831ea1d66a5b7082d439a6085d4ab6c7"),
}
EXPECTED_SIZE = (512, 128)
EXPECTED_WEAPON_HELPER = [2, 4, 3, 5, 6, 7]


# ---------------------------------------------------------------- TIFF (4-sample RGBA8)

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


def read_sprite_tiff(path, expected_size=None, label="helper.tif"):
    data = open(path, "rb").read()
    tags = read_ifd(data)
    width, height = tags.get(256), tags.get(257)
    if expected_size is not None and (width, height) != expected_size:
        raise SystemExit("%s size %sx%s != %s" % (label, width, height, expected_size))
    if tags.get(258) != (8, 8, 8, 8) or tags.get(277) != 4 or tags.get(259) != 1 or tags.get(284) != 1:
        raise SystemExit("%s unexpected TIFF layout (samples/compression)" % label)
    offsets, counts = tags.get(273), tags.get(279)
    if not isinstance(offsets, int):
        offsets = offsets[0]
    if not isinstance(counts, int):
        counts = counts[0]
    if counts != width * height * 4 or offsets + counts > len(data):
        raise SystemExit("%s strip bytes %s at %s out of range" % (label, counts, offsets))
    return width, height, data[offsets:offsets + counts]


def compose_balloon(atlas, atlas_width, speech):
    """Fold the 9 one-pixel-thin atlas pieces into one 33x33 9-slice texture for UMG's Box brush.

    FSlateBrush UV regions over the raw pieces are 1 px wide/tall and Slate filters bilinearly:
    stretching them directly diluted the white fill into a translucent haze (measured in the first
    LXJ-514 PIE screenshot). A 33x33 tile with an 8 px border and a 17x17 centre, drawn with
    DrawAs=Box and Margin 8/33, has solid texels under the filter.
    """
    border = int(speech["balloon_border"])
    if border != 8:
        raise SystemExit("balloon border %d != 8" % border)
    size = border + BALLOON_CENTRE + border
    if size != BALLOON_SIZE:
        raise SystemExit("balloon texture size %d != %d" % (size, BALLOON_SIZE))
    rows = [speech["balloon_top"], speech["balloon_middle"], speech["balloon_bottom"]]
    out = bytearray(size * size * 4)
    for ty in range(size):
        if ty < border:
            piece_row, sy = 0, ty
        elif ty < border + BALLOON_CENTRE:
            piece_row, sy = 1, 0
        else:
            piece_row, sy = 2, ty - border - BALLOON_CENTRE
        for tx in range(size):
            if tx < border:
                piece_col, sx = 0, tx
            elif tx < border + BALLOON_CENTRE:
                piece_col, sx = 1, 0
            else:
                piece_col, sx = 2, tx - border - BALLOON_CENTRE
            _page, x1, y1, x2, y2 = rows[piece_row][piece_col]
            px = min(x1 + sx, x2 - 1)
            py = min(y1 + sy, y2 - 1)
            src = (py * atlas_width + px) * 4
            dst = (ty * size + tx) * 4
            out[dst:dst + 4] = atlas[src:src + 4]
    return size, bytes(out)


def alpha_bbox(rgba, width, rect):
    x1, y1, x2, y2 = rect
    min_x = min_y = None
    max_x = max_y = None
    for y in range(y1, y2):
        for x in range(x1, x2):
            if rgba[(y * width + x) * 4 + 3] > 0:
                min_x = x if min_x is None else min(min_x, x)
                max_x = x if max_x is None else max(max_x, x)
                min_y = y if min_y is None else min(min_y, y)
                max_y = y if max_y is None else max(max_y, y)
    if min_x is None:
        return None
    return [min_x, min_y, max_x + 1, max_y + 1]


# ---------------------------------------------------------------- client tables

def decode_source(key):
    sys.path.insert(0, RESEARCH_TOOLS)
    from mhfile_codec import decode_record  # noqa: E402

    rel, expected_sha = SOURCES[key]
    path = os.path.join(CLIENT, rel)
    data = open(path, "rb").read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != expected_sha:
        raise SystemExit("sha256 mismatch for %s: %s != %s" % (rel, digest, expected_sha))
    status, reason, info, decoded = decode_record(data)
    return status, reason, info, decoded


def decode_text(key):
    status, reason, info, decoded = decode_source(key)
    if status != "decoded" or decoded is None:
        raise SystemExit("%s not decoded: %s %s" % (SOURCES[key][0], status, reason))
    for encoding in ("utf-8", "cp949"):
        try:
            return info, decoded.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise SystemExit("%s payload is neither utf-8 nor cp949" % SOURCES[key][0])


def parse_helper_script(text):
    def one(pattern, group=1):
        match = re.search(pattern, text)
        if not match:
            raise SystemExit("Helper.bin: missing %s" % pattern)
        return match.group(group)

    sprite = re.findall(r"#ADDSPRITE\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)", text)
    motion = re.search(r"#MOTIONINFO\s+(\d+)\s+(\d+)", text)
    info = re.search(r"#HELPERINFO\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)", text)
    if not info or not motion:
        raise SystemExit("Helper.bin: #HELPERINFO/#MOTIONINFO missing")
    frames = [[int(a), int(b), int(c), int(d), int(e), int(f)] for a, b, c, d, e, f in sprite]
    return {
        "screen_base": int(one(r"#SCREENBASE\s+(-?\d+)")),
        "window_base": int(one(r"#WINDOWBASE\s+(-?\d+)")),
        "offset": [int(one(r"#OFFSET\s+(-?\d+)")), int(re.search(r"#OFFSET\s+(-?\d+)\s+(-?\d+)", text).group(2))],
        "info": [int(v) for v in info.groups()],
        "motion_index": int(motion.group(1)),
        "motion_count": int(motion.group(2)),
        "sprites": frames,
    }


def parse_speech_dialog(text):
    dialog_part, _, button_part = text.partition("$BTN")
    if not button_part:
        raise SystemExit("34.bin: no $BTN block")

    def imgs(line):
        return [[int(v) for v in match] for match in
                re.findall(r"\(\s*(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s*\)", line)]

    def line_value(name):
        match = re.search(r"#%s\s+([^\r\n]*)" % name, dialog_part)
        if not match:
            raise SystemExit("34.bin: missing #%s" % name)
        return match.group(1)

    def ints(value, count):
        return [int(v) for v in value.split()[:count]]

    point = re.search(r"#POINT\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)", dialog_part)
    offset = re.search(r"#OFFSET\s+(-?\d+)\s+(-?\d+)", dialog_part)
    text_rect = re.search(r"#TEXTRECT\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)", dialog_part)
    if not (point and offset and text_rect):
        raise SystemExit("34.bin: #POINT/#OFFSET/#TEXTRECT missing")
    exit_point = re.search(r"#POINT\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)\s+(-?\d+)", button_part)
    return {
        "point": [int(v) for v in point.groups()],
        "screen_base": ints(line_value("SCREENBASE"), 1)[0],
        "window_base": ints(line_value("WINDOWBASE"), 1)[0],
        "offset": [int(v) for v in offset.groups()],
        "active": ints(line_value("ACTIVE"), 1)[0],
        "autoclose": ints(line_value("AUTOCLOSE"), 1)[0],
        "line_height": ints(line_value("LINEHEIGHT"), 1)[0],
        "text_rect": [int(v) for v in text_rect.groups()],
        "balloon_border": ints(line_value("BALLOONIMAGEBORDER"), 1)[0],
        "balloon_top": imgs(line_value("BALLOONIMAGETOP")),
        "balloon_middle": imgs(line_value("BALLOONIMAGEMIDDLE")),
        "balloon_bottom": imgs(line_value("BALLOONIMAGEBOTTOM")),
        "balloon_tail": imgs(line_value("BALLOONIMAGETAIL")),
        "exit_button": {
            "id": re.search(r"#ID\s+(\S+)", button_part).group(1),
            "func": re.search(r"#FUNC\s+(\S+)", button_part).group(1),
            "point": [int(v) for v in exit_point.groups()] if exit_point else None,
            "normal": imgs(re.search(r"#BASICIMAGE\s+([^\r\n]*)", button_part).group(1))[0],
            "over": imgs(re.search(r"#OVERIMAGE\s+([^\r\n]*)", button_part).group(1))[0],
            "press": imgs(re.search(r"#PRESSIMAGE\s+([^\r\n]*)", button_part).group(1))[0],
        },
    }


def parse_speech_list(text):
    pages = re.findall(r"#PAGEINFO\s+(\d+)\s+(\d+)\s+(\d+)\s+#DIALOGUE\s+(\d+)", text)
    if not pages:
        # tolerate newlines/comments between the two lines
        blocks = re.findall(r"#PAGEINFO\s+(\d+)\s+(\d+)\s+(\d+)[^}]*?#DIALOGUE\s+(\d+)", text, re.S)
        pages = blocks
    return [[int(a), int(d)] for a, _b, _c, d in pages]


def parse_image_path(text):
    lines = [line for line in text.replace("\r\n", "\n").splitlines() if line.strip()]
    count = int(lines[0].split("\t")[0])
    entries = {}
    for line in lines[1:1 + count]:
        fields = line.split("\t")
        entries[int(fields[0])] = (fields[1], int(fields[2]), int(fields[3]))
    return count, entries


def weapon_helper_data():
    values = []
    with open(TSV, encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("#") or not line.strip():
                continue
            fields = line.rstrip("\n").split("\t")
            if fields[0] == "CMID_WeaponType":
                values.append(int(fields[4]))
    return values


def collect():
    status, reason, _info, _decoded = decode_source("helper_msg")
    if status != "blocked" or reason != "unknown_aes_key_version_15042016":
        raise SystemExit("Helper_Msg.bin changed state: %s %s" % (status, reason))

    width, height, rgba = read_sprite_tiff(os.path.join(CLIENT, SOURCES["helper_tif"][0]),
                                            EXPECTED_SIZE, "helper.tif")
    atlas_width, atlas_height, atlas_rgba = read_sprite_tiff(
        os.path.join(CLIENT, SOURCES["atlas_tif"][0]), (1024, 1024), "1.tif")
    _info, image_text = decode_text("image_path")
    count, entries = parse_image_path(image_text)
    image_entry = entries.get(22)
    if not image_entry or image_entry[0].lower() != "./image/2d/helper.tif" or image_entry[1:] != (512, 128):
        raise SystemExit("image_path.bin index 22 = %r, expected ./image/2D/helper.tif 512 128" % (image_entry,))
    _info, helper_text = decode_text("helper_bin")
    helper = parse_helper_script(helper_text)
    _info, dialog_text = decode_text("speech_dlg")
    speech = parse_speech_dialog(dialog_text)
    _info, list_text = decode_text("speech_list")
    pages = parse_speech_list(list_text)
    weapon_helper = weapon_helper_data()

    frames = []
    for image_index, x1, y1, x2, y2, delay in helper["sprites"]:
        if image_index != 22:
            raise SystemExit("Helper.bin #ADDSPRITE image index %d != 22" % image_index)
        if (x2 - x1, y2 - y1) != (60, 80):
            raise SystemExit("Helper.bin frame %s is not 60x80" % ([x1, y1, x2, y2],))
        bbox = alpha_bbox(rgba, width, (x1, y1, x2, y2))
        if bbox is None:
            raise SystemExit("Helper.bin frame %s is empty in helper.tif" % ([x1, y1, x2, y2],))
        frames.append({"image": image_index, "rect": [x1, y1, x2, y2], "delay": delay})
    if len(frames) != helper["motion_count"]:
        raise SystemExit("Helper.bin %d sprites but #MOTIONINFO says %d" % (len(frames), helper["motion_count"]))
    if weapon_helper != EXPECTED_WEAPON_HELPER:
        raise SystemExit("weapon helper data %s != %s" % (weapon_helper, EXPECTED_WEAPON_HELPER))
    if len(pages) != 150 or [p[0] for p in pages] != list(range(1, 151)) or \
            any(p[0] != p[1] for p in pages):
        raise SystemExit("HelperSpeech_List pages unexpected: %d pages, first %s" % (len(pages), pages[:3]))

    data = {
        "source": {key: {"path": rel, "sha256": sha} for key, (rel, sha) in SOURCES.items()},
        "helper_msg": "blocked: unknown_aes_key_version_15042016 (texts not decoded, balloon text left empty)",
        "sprite": {
            "image_path": image_entry[0], "image_index": 22, "size": [width, height],
            "frames": frames, "frame_size": [60, 80], "motion_index": helper["motion_index"],
        },
        "helper": {
            "screen_base": helper["screen_base"], "window_base": helper["window_base"],
            "offset": helper["offset"], "info": helper["info"],
            "alpha_bbox": list(alpha_bbox(rgba, width, (0, 0, width, height))),
        },
        "speech": dict(speech, pages=len(pages)),
        "speech_pages": pages[:5],
        "speech_page_count": len(pages),
        "weapon_helper": weapon_helper,
        "image_path_count": count,
    }
    balloon_size, balloon_rgba = compose_balloon(atlas_rgba, atlas_width, speech)
    # sanity: the centre of the balloon tile must be the opaque white fill piece (240,240,240,255)
    centre = balloon_rgba[((balloon_size // 2) * balloon_size + balloon_size // 2) * 4:
                          ((balloon_size // 2) * balloon_size + balloon_size // 2) * 4 + 4]
    if tuple(centre) != (240, 240, 240, 255):
        raise SystemExit("composed balloon centre is %r, expected opaque white (240,240,240,255)" % (tuple(centre),))
    data["balloon_texture"] = {
        "size": [balloon_size, balloon_size], "border": speech["balloon_border"],
        "centre": BALLOON_CENTRE, "margin": [round(speech["balloon_border"] / float(balloon_size), 6)] * 4,
        "centre_rgba": list(centre),
    }
    png = png_rgba(width, height, rgba)
    balloon_png = png_rgba(balloon_size, balloon_size, balloon_rgba)
    return data, png, balloon_png


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    data, png, balloon_png = collect()
    problems = []
    if "--check" in argv:
        for path, content, label in ((PNG_OUT, png, "TIFF-derived PNG"),
                                     (BALLOON_PNG, balloon_png, "atlas-derived 9-slice PNG")):
            if not os.path.exists(path):
                problems.append("missing %s" % path)
            elif open(path, "rb").read() != content:
                problems.append("%s differs from the %s" % (os.path.basename(path), label))
        if not os.path.exists(JSON_OUT):
            problems.append("missing %s" % JSON_OUT)
        else:
            with open(JSON_OUT, encoding="utf-8") as handle:
                on_disk = json.load(handle)
            if on_disk != data:
                problems.append("%s differs from the decoded values" % os.path.basename(JSON_OUT))
    else:
        os.makedirs(OUT_DIR, exist_ok=True)
        for path, content in ((PNG_OUT, png), (BALLOON_PNG, balloon_png)):
            with open(path, "wb") as handle:
                handle.write(content)
            print("wrote %s (%d bytes, sha256 %s)" % (os.path.relpath(path, PROJECT), len(content),
                                                      hashlib.sha256(content).hexdigest()))
        with open(JSON_OUT, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        print("wrote %s" % os.path.relpath(JSON_OUT, PROJECT))
    for problem in problems:
        print("HELPER_UI_PROBLEM:", problem)
    sprite = data["sprite"]
    print("helper: anchor %d offset %s info %s; sprite %dx%d, %d frames %dx%d delay %d; alpha bbox %s" % (
        data["helper"]["screen_base"], data["helper"]["offset"], data["helper"]["info"],
        sprite["size"][0], sprite["size"][1], len(sprite["frames"]), sprite["frame_size"][0],
        sprite["frame_size"][1], sprite["frames"][0]["delay"], data["helper"]["alpha_bbox"]))
    print("speech: anchor %d offset %s point %s active %d border %d line %d text_rect %s pages %d; "
          "exit %s %s; tail %s" % (
              data["speech"]["screen_base"], data["speech"]["offset"], data["speech"]["point"],
              data["speech"]["active"], data["speech"]["balloon_border"], data["speech"]["line_height"],
              data["speech"]["text_rect"], data["speech_page_count"],
              data["speech"]["exit_button"]["id"], data["speech"]["exit_button"]["normal"],
              data["speech"]["balloon_tail"]))
    print("weapon helper data: %s" % ",".join(str(v) for v in data["weapon_helper"]))
    balloon = data["balloon_texture"]
    print("balloon tile: %dx%d (border %d, centre %d, margin %.6f, centre rgba %s)" % (
        balloon["size"][0], balloon["size"][1], balloon["border"], balloon["centre"],
        balloon["margin"][0], balloon["centre_rgba"]))
    ok = not problems
    print("HELPER_UI_PREPARE: %s (%dx%d RGBA, %d frames, %d speech pages, weapon helper %s)" % (
        "PASS" if ok else "FAIL", sprite["size"][0], sprite["size"][1], len(sprite["frames"]),
        data["speech_page_count"], ",".join(str(v) for v in data["weapon_helper"])))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
