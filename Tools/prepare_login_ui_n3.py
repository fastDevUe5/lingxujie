"""LXJ-555: owner-authorized 2026 official reference -> login UI sources for IDDlg_N3.

Read-only inputs (owner 2026-12-26 allowed using the installed official 新墨香 as reference; the
CN2025 fixed client stays the normal source, these are the newer official install + owner shot):
  * C:\\MoyoI\\新墨香\\Image\\InterfaceScript\\IDDlg_N3.bin  (sha 9f399962…; decodes: 196x150,
    labels y32/60, edit boxes y31/59, top buttons MT_BTN_SITE/MT_BTN_REGIST at (25,-30)/(102,-30)
    70x21 with atlas (700,692)-(770,713) / press (700,734)-(770,755), checkbox MT_CB_IDSAVE at
    (24,86,16,16) with CHECKIMAGE (751,18)-(769,36) / CHECKBOXIMAGE (751,0)-(769,18) / SETCHECK 0,
    text ids 1198 游戏官网 / 1199 账号注册 / 1698 保存账号)
  * C:\\MoyoI\\新墨香\\Image\\image_msg.bin                (sha 4ff1aab0…; has 1698 保存账号)
  * moxiang-study\\client\\Image\\image_msg.bin           (sha bf81d0d0…; has 1198/1199, no 1698)
  * moxiang-study\\client\\Image\\image_path.bin          (index 201 -> ./image/2D/6.tif)
  * moxiang-study\\client\\Image\\2D\\6.tif               (page 201, RGBA 1024x1024, unchecked top cell,
                                                         checked bottom cell at (751,0)-(769,36))
  * Docs/reference/login_flow/01_server_list.png        (owner shot; 16+ CADPA badge cropped at
                                                         (1319,47)-(1413,166), rounded alpha mask r8)

Outputs (Assets/UI/login_ui/):
  * IDDlg_N3.decoded.txt      decoded script text (UTF-8, LF)
  * login_ui_layout.json      constants + texts + source hashes + badge crop/source facts
  * T_LoginCheckbox.png       18x36 RGBA: unchecked cell (top 18 rows) + checked cell (bottom 18)
  * T_AgeBadge.png            94x119 RGBA: owner shot badge crop with a rounded-rect alpha mask

    py Tools/prepare_login_ui_n3.py
    py Tools/prepare_login_ui_n3.py --check   # recompute, compare bytes on disk
    # -> LOGIN_UI_N3_PREPARE: PASS (...)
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
LIVE = os.environ.get("LXJ_LIVE_INSTALL") or r"C:\MoyoI\新墨香"
OUT_DIR = os.path.join(PROJECT, "Assets", "UI", "login_ui")
REF_SHOT = os.path.join(PROJECT, "Docs", "reference", "login_flow", "01_server_list.png")

sys.path.insert(0, os.path.join(STUDY, "Tools"))
sys.path.insert(0, os.path.join(PROJECT, "Tools"))

IDDLG_N3 = os.path.join(LIVE, "Image", "InterfaceScript", "IDDlg_N3.bin")
LIVE_MSG = os.path.join(LIVE, "Image", "image_msg.bin")
CN2025_MSG = os.path.join(STUDY, "client", "Image", "image_msg.bin")
CN2025_PATHS = os.path.join(STUDY, "client", "Image", "image_path.bin")
CN2025_TIF6 = os.path.join(STUDY, "client", "Image", "2D", "6.tif")

SHA_IDDLG_N3 = "9f39996244b873ebc4c0a8cd9cf0e8d075e4965da233313a552a0e797ed5bb62"
SHA_IDDLG_N3_DECODED = "11398b29e699a13db271ec67305c0ec01978ab09758334ad229e297aaae5a045"
SHA_LIVE_MSG = "4ff1aab0ff2b848913526fc7515c96270c67971658a5ece907bc7b12af24fe3c"
SHA_LIVE_MSG_DECODED = "9c609db935dfb2df2d4437e9c0790c593ce745f213a84b6415af8e37b64ef931"
SHA_CN2025_MSG = "bf81d0d098c7255231dd1969cbc91e6934059752c1a32cc24c62ca7b424a9af8"
SHA_CN2025_PATHS = "a1209a94a9600dd55956b46969ddd6201a6af4c7edfb9053366f397333fd9d7c"
SHA_CN2025_TIF6 = "47d0bd0f81214e5b1cd9a7557e89bb968a9dc02f917495b066225a509901ae6a"
SHA_REF_SHOT = "14c8feebb08cb084b93e7897629d33512e1c70525d80804e1ce7666c4e902c8b"

EXPECTED_LIVE_TEXTS = {1198: "游戏官网", 1199: "账号注册", 1698: "保存账号",
                       170: "连接", 23: "账号", 24: "密码", 25: "登录", 224: "取消"}
EXPECTED_CN2025_TEXTS = {1198: "游戏官网", 1199: "账号注册", 170: "连接", 23: "账号", 24: "密码",
                         25: "登录", 224: "取消"}

# Badge crop in the owner screenshot (full image coords 1441x921; 24 px window title bar at top).
BADGE_RECT = (1319, 47, 1413, 166)
BADGE_RADIUS = 8
BADGE_CONTENT_TOP = 23          # 47 - 24
BADGE_RIGHT_MARGIN = 1441 - 1413  # 28
CHECKBOX_CELL = (751, 0, 769, 36)  # unchecked (0..18) above checked (18..36)

# LXJ-727 / LXJ-728: #FONTIDX -> pixel height.  The research client initializes
# cWindowManager with FONT0 lfHeight -11 and FONT2 lfHeight -14
# (Docs/reports/LXJ-727-login-text-attributes.md).  SlateFontInfo.h:15 RenderDPI = 96;
# FontCacheFreeType.cpp:119-135 ComputeFontPixelSize -> pt = px * 72 / RenderDPI.
FONT_PX = {0: 11, 2: 14}
RENDER_DPI = 96
# Top buttons #BTNTEXT (N3 raw): normal (225,225,225), over (255,255,255), press (255,255,50).
TOP_BUTTON_THREE_STATE = [[225, 225, 225], [255, 255, 255], [255, 255, 50]]
# Owner ruling LXJ-724: when N3 and CN2025 disagree, the CN2025 fixed client wins.
# IDDlg.decoded.txt writes MT_OKBTN / MT_ENDBTN #BTNTEXT 25/224 as
# (225,225,225)/(255,255,255)/(255,255,255); IDDlg_N3 writes (255,255,150)/(255,255,0) instead.
BOTTOM_BUTTON_CN2025_THREE_STATE = [[225, 225, 225], [255, 255, 255], [255, 255, 255]]
N3_BOTTOM_BUTTON_RAW_THREE_STATE = [[225, 225, 225], [255, 255, 150], [255, 255, 0]]


def font_fields(index):
    if index not in FONT_PX:
        raise SystemExit("unregistered #FONTIDX %d" % index)
    px = FONT_PX[index]
    return {"font": index, "font_px": px, "font_pt": px * 72.0 / RENDER_DPI}


def button_three_state(script_text, button_id):
    """#BTNTEXT of the $BTN block with this #ID: normal RGB, over RGB, press RGB."""
    match = re.search(r"\$BTN\s*\{([^{}]*#ID\s+" + re.escape(button_id) + r"\b[^{}]*)\}", script_text)
    if not match:
        raise SystemExit("missing $BTN %s in IDDlg_N3" % button_id)
    btn_text = re.search(r"#BTNTEXT\s+(\d+)\s+([\d\s]+)", match.group(1))
    if not btn_text:
        raise SystemExit("$BTN %s has no #BTNTEXT" % button_id)
    values = [int(value) for value in btn_text.group(2).split()]
    if len(values) != 9:
        raise SystemExit("$BTN %s #BTNTEXT expects 9 values, got %s" % (button_id, values))
    return [values[0:3], values[3:6], values[6:9]]


# LXJ-729: text drawing attributes parsed by cScriptManager.cpp.  Initial values
# (cScriptManager.cpp:2574-2648): active/nonactiveTextColor = {0,0,0}, fgColor = {0,0,0},
# textXY = {5,6} (:2618), nTextAlign = TXT_LEFT|TXT_TOP (:2626; cWindowDef.h:105-109
# TXT_LEFT=1, TXT_RIGHT=2, TXT_CENTER=4, TXT_TOP=128), shadowTextX/Y = 0 (:2645-2646),
# dwShadowColor = {10,10,10} (:2647), bShadow = FALSE (:2648).
# Parser: #TEXTXY :2784-2786, #TEXTCOLOR :2854-2860, #FGCOLOR :2866-2869, #SHADOW :2912-2913,
# #SHADOWCOLOR :2915-2918, #SHADOWTEXTXY :2920-2922, #TEXTALIGN :2987-2991.
# Application sites: WT_STATIC :3711-3715 (textXY, align, fgColor, shadow*);
# WT_PUSHUPBUTTON :3754-3759 (textXY, align, shadow*); WT_EDITBOX :3836-3851 (align,
# active/nonactive text color; no textXY/shadow*); WT_CHECKBOX :3812-3823 (fgColor only;
# no textXY/align/shadow*).  Same facts as Tools/prepare_login_ui.py.
TEXT_ALIGN_NAMES = {0: "left", 1: "right", 2: "center"}


def _int_list(body, tag):
    match = re.search(tag + r"\s+([\d\s]+)", body)
    return [int(value) for value in match.group(1).split()] if match else None


def _raw_align(body):
    match = re.search(r"#TEXTALIGN\s+(-?\d+)", body)
    return int(match.group(1)) if match else None


def _align_name(body):
    value = _raw_align(body)
    if value is None:
        return "left"
    if value not in TEXT_ALIGN_NAMES:
        raise SystemExit("unregistered #TEXTALIGN %d" % value)
    return TEXT_ALIGN_NAMES[value]


def _text_xy(body):
    match = re.search(r"#TEXTXY\s+(-?\d+)\s+(-?\d+)", body)
    return [int(match.group(1)), int(match.group(2))] if match else [5, 6]


def _color(body, tag, default):
    values = _int_list(body, tag)
    return values[:3] if values else list(default)


def _shadow_fields(body):
    shadow = re.search(r"#SHADOW\s+(\d+)", body)
    color = re.search(r"#SHADOWCOLOR\s+(\d+)\s+(\d+)\s+(\d+)", body)
    xy = re.search(r"#SHADOWTEXTXY\s+(-?\d+)\s+(-?\d+)", body)
    return {
        "shadow": bool(shadow and int(shadow.group(1))),
        "shadow_color": [int(value) for value in color.groups()] if color else [10, 10, 10],
        "shadow_xy": [int(value) for value in xy.groups()] if xy else [0, 0],
    }


def static_draw(body):
    """STATIC fields applied at WT_STATIC (align, textXY, fgColor)."""
    return {"align": _raw_align(body), "align_name": _align_name(body), "text_xy": _text_xy(body),
            "fg_color": _color(body, "#FGCOLOR", [0, 0, 0])}


def editbox_draw(body):
    """EDITBOX fields applied at WT_EDITBOX (active/nonactive text color, align)."""
    colors = _int_list(body, "#TEXTCOLOR")
    return {"text_color": colors[:3] if colors else [0, 0, 0],
            "text_color_nonactive": colors[3:6] if colors and len(colors) >= 6 else [0, 0, 0],
            "align": _raw_align(body), "align_name": _align_name(body)}


def static_block(script_text, text_id):
    """Body of the $STATIC block carrying #TEXT <text_id>."""
    match = re.search(r"\$STATIC[^{]*\{([^{}]*#TEXT\s+" + str(text_id) + r"\b[^{}]*)\}", script_text)
    if not match:
        raise SystemExit("missing $STATIC #TEXT %d in IDDlg_N3" % text_id)
    return match.group(1)


def control_block(script_text, marker, control_id):
    """Body of the $marker block carrying #ID <control_id>."""
    match = re.search(r"\$" + marker + r"\s*\{([^{}]*#ID\s+" + re.escape(control_id) + r"\b[^{}]*)\}",
                      script_text)
    if not match:
        raise SystemExit("missing $%s %s in IDDlg_N3" % (marker, control_id))
    return match.group(1)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def decode_bin(path, expected_sha, expected_decoded_sha):
    from mhfile_codec import decode_record
    data = open(path, "rb").read()
    if sha256(data) != expected_sha:
        raise SystemExit("%s sha256 %s != %s" % (path, sha256(data), expected_sha))
    status, reason, info, decoded = decode_record(data)
    if status != "decoded" or decoded is None:
        raise SystemExit("%s not decoded: %s %s" % (path, status, reason))
    if sha256(decoded) != expected_decoded_sha:
        raise SystemExit("%s decoded sha %s != %s" % (path, sha256(decoded), expected_decoded_sha))
    return decoded


def decode_text(path, expected_sha, expected_decoded_sha):
    decoded = decode_bin(path, expected_sha, expected_decoded_sha)
    for enc in ("utf-8", "gbk", "cp949"):
        try:
            return decoded.decode(enc)
        except UnicodeDecodeError:
            continue
    return decoded.decode("utf-8", "replace")


def message_table(text):
    table = {}
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0].strip().isdigit():
            table[int(parts[0].strip())] = parts[1].strip()
    return table


def read_ifd(data):
    """Same tiny TIFF tag reader as Tools/prepare_charmake_atlas.py."""
    if data[:4] != b"II*\x00":
        raise SystemExit("not a little-endian TIFF")
    offset = struct.unpack_from("<I", data, 4)[0]
    count = struct.unpack_from("<H", data, offset)[0]
    tags = {}
    for index in range(count):
        entry = offset + 2 + index * 12
        tag, kind, n = struct.unpack_from("<HHI", data, entry)
        if kind == 3:
            start = entry + 8 if n * 2 <= 4 else struct.unpack_from("<I", data, entry + 8)[0]
            values = struct.unpack_from("<%dH" % n, data, start)
        elif kind == 4:
            start = entry + 8 if n * 4 <= 4 else struct.unpack_from("<I", data, entry + 8)[0]
            values = struct.unpack_from("<%dI" % n, data, start)
        else:
            continue
        tags[tag] = values[0] if n == 1 else values
    return tags


def decode_tif_rgba(path):
    data = open(path, "rb").read()
    if sha256(data) != SHA_CN2025_TIF6:
        raise SystemExit("6.tif sha mismatch")
    tags = read_ifd(data)
    width, height = tags.get(256), tags.get(257)
    bits, compression, samples, planar = (tags.get(258), tags.get(259), tags.get(277), tags.get(284))
    offsets, counts = tags.get(273), tags.get(279)
    if (width, height) != (1024, 1024):
        raise SystemExit("unexpected 6.tif size %sx%s" % (width, height))
    if bits != (8, 8, 8, 8) or samples != 4 or compression != 1 or planar != 1:
        raise SystemExit("unexpected 6.tif layout bits=%s samples=%s" % (bits, samples))
    if not isinstance(offsets, int):
        offsets, counts = offsets[0], counts[0]
    if counts != width * height * 4:
        raise SystemExit("6.tif strip size %s" % counts)
    rgba = data[offsets:offsets + counts]
    if len(rgba) != counts:
        raise SystemExit("6.tif strip truncated")
    return width, height, rgba


def png_chunk(kind, payload):
    body = kind + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)


def png_rgba(width, height, rgba):
    stride = width * 4
    raw = b"".join(b"\x00" + rgba[y * stride:(y + 1) * stride] for y in range(height))
    return (b"\x89PNG\r\n\x1a\n"
            + png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + png_chunk(b"IDAT", zlib.compress(raw, 9))
            + png_chunk(b"IEND", b""))


def decode_png_rgba(path):
    """Minimal 8-bit RGBA non-interlaced PNG reader (owner screenshots are RGBA PNG)."""
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("not a PNG: %s" % path)
    pos = 8
    width = height = None
    idat = b""
    while pos < len(data):
        (length,) = struct.unpack_from(">I", data, pos)
        kind = data[pos + 4:pos + 8]
        payload = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            width, height, bitdepth, color, _, _, interlace = struct.unpack(">IIBBBBB", payload)
            if bitdepth != 8 or color != 6 or interlace != 0:
                raise SystemExit("unsupported PNG layout %s" % ((bitdepth, color, interlace),))
        elif kind == b"IDAT":
            idat += payload
        elif kind == b"IEND":
            break
    raw = zlib.decompress(idat)
    stride = width * 4
    out = bytearray()
    prev = bytearray(stride)
    p = 0
    for _y in range(height):
        ft = raw[p]
        p += 1
        row = bytearray(raw[p:p + stride])
        p += stride
        if ft == 1:
            for i in range(4, stride):
                row[i] = (row[i] + row[i - 4]) & 0xFF
        elif ft == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif ft == 3:
            for i in range(stride):
                left = row[i - 4] if i >= 4 else 0
                row[i] = (row[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ft == 4:
            for i in range(stride):
                a = row[i - 4] if i >= 4 else 0
                b = prev[i]
                c = prev[i - 4] if i >= 4 else 0
                pa = abs(b - c)
                pb = abs(a - c)
                pc = abs(a + b - 2 * c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                row[i] = (row[i] + pr) & 0xFF
        elif ft != 0:
            raise SystemExit("bad PNG filter %d" % ft)
        out += row
        prev = row
    return width, height, bytes(out)


def rounded_mask(width, height, radius):
    """alpha 255 inside the rounded rect, 0 outside (integer geometry)."""
    out = bytearray(width * height)
    r = radius
    for y in range(height):
        for x in range(width):
            if x < r and y < r:
                dx, dy = r - x - 1, r - y - 1
                inside = dx * dx + dy * dy <= r * r
            elif x >= width - r and y < r:
                dx, dy = x - (width - r), r - y - 1
                inside = dx * dx + dy * dy <= r * r
            elif x < r and y >= height - r:
                dx, dy = r - x - 1, y - (height - r)
                inside = dx * dx + dy * dy <= r * r
            elif x >= width - r and y >= height - r:
                dx, dy = x - (width - r), y - (height - r)
                inside = dx * dx + dy * dy <= r * r
            else:
                inside = True
            if inside:
                out[y * width + x] = 255
    return bytes(out)


def build():
    script_decoded = decode_bin(IDDLG_N3, SHA_IDDLG_N3, SHA_IDDLG_N3_DECODED)
    script_text = script_decoded.decode("cp949").replace("\r\n", "\n").replace("\r", "\n")
    if not script_text.endswith("\n"):
        script_text += "\n"
    if "#ID\t\tMT_LOGINDLG" not in script_text or "#POINT 		412 279 196 150" not in script_text:
        # whitespace tolerant check for the dialog header
        if not re.search(r"#POINT\s+412\s+279\s+196\s+150", script_text) or "MT_LOGINDLG" not in script_text:
            raise SystemExit("IDDlg_N3 header does not look like the 196x150 login dialog")

    live_text = decode_text(LIVE_MSG, SHA_LIVE_MSG, SHA_LIVE_MSG_DECODED)
    live_table = message_table(live_text)
    cn_text = decode_text(CN2025_MSG, SHA_CN2025_MSG,
                          "185524df0360608fb353cc85c7ca72cd8d5db5e71b50e86da551c634f57028a0")
    cn_table = message_table(cn_text)
    for tid, want in EXPECTED_LIVE_TEXTS.items():
        if live_table.get(tid) != want:
            raise SystemExit("live image_msg %d = %r != %r" % (tid, live_table.get(tid), want))
    for tid, want in EXPECTED_CN2025_TEXTS.items():
        if cn_table.get(tid) != want:
            raise SystemExit("CN2025 image_msg %d = %r != %r" % (tid, cn_table.get(tid), want))
    if 1698 in cn_table:
        raise SystemExit("CN2025 image_msg unexpectedly has 1698")

    paths_decoded = decode_bin(CN2025_PATHS, SHA_CN2025_PATHS,
                               "eb5ddfe22b6953a487546121ddba1310f50f26f1466cebbe5b0d63d5e1def012")
    paths_text = paths_decoded.decode("utf-8", "replace")
    page201 = [ln for ln in paths_text.splitlines() if ln.startswith("201\t")]
    if len(page201) != 1 or "6.tif" not in page201[0].lower():
        raise SystemExit("image_path index 201 is not 6.tif: %r" % page201[:1])
    for token in ("MT_BTN_SITE", "MT_BTN_REGIST", "MT_CB_IDSAVE", "700 692 770 713",
                  "700 734 770 755", "751 18 769 36", "751 0 769 18", "#SETCHECK\t0"):
        if token not in script_text:
            raise SystemExit("IDDlg_N3 lost expected token: %s" % token)

    # LXJ-728: button text colors come straight from the decoded N3 script.
    top_site = button_three_state(script_text, "MT_BTN_SITE")
    top_regist = button_three_state(script_text, "MT_BTN_REGIST")
    if top_site != TOP_BUTTON_THREE_STATE or top_regist != TOP_BUTTON_THREE_STATE:
        raise SystemExit("N3 top button #BTNTEXT changed: %s / %s" % (top_site, top_regist))
    bottom_ok = button_three_state(script_text, "MT_OKBTN")
    bottom_end = button_three_state(script_text, "MT_ENDBTN")
    if bottom_ok != N3_BOTTOM_BUTTON_RAW_THREE_STATE or bottom_end != N3_BOTTOM_BUTTON_RAW_THREE_STATE:
        raise SystemExit("N3 bottom button #BTNTEXT changed: %s / %s" % (bottom_ok, bottom_end))

    # LXJ-729: text drawing attributes come straight from the decoded N3 script.
    title_src = static_block(script_text, 170)
    label_id_src = static_block(script_text, 23)
    label_pwd_src = static_block(script_text, 24)
    label_save_src = static_block(script_text, 1698)
    edit_id_src = control_block(script_text, "EDITBOX", "MT_IDEDITBOX")
    edit_pwd_src = control_block(script_text, "EDITBOX", "MT_PWDEDITBOX")
    checkbox_src = control_block(script_text, "CHECKBOX", "MT_CB_IDSAVE")
    top_site_src = control_block(script_text, "BTN", "MT_BTN_SITE")
    top_regist_src = control_block(script_text, "BTN", "MT_BTN_REGIST")
    ok_src = control_block(script_text, "BTN", "MT_OKBTN")
    end_src = control_block(script_text, "BTN", "MT_ENDBTN")
    if _shadow_fields(title_src) != {"shadow": True, "shadow_color": [10, 10, 10],
                                     "shadow_xy": [1, 1]}:
        raise SystemExit("N3 title #SHADOW changed: %s" % _shadow_fields(title_src))
    for name, body in (("MT_BTN_SITE", top_site_src), ("MT_BTN_REGIST", top_regist_src),
                       ("MT_OKBTN", ok_src), ("MT_ENDBTN", end_src), ("STATIC 23", label_id_src),
                       ("STATIC 24", label_pwd_src), ("STATIC 1698", label_save_src)):
        if _shadow_fields(body) != {"shadow": False, "shadow_color": [10, 10, 10],
                                    "shadow_xy": [0, 0]}:
            raise SystemExit("N3 %s #SHADOW changed: %s" % (name, _shadow_fields(body)))

    width, height, rgba = decode_tif_rgba(CN2025_TIF6)
    x0, y0, x1, y1 = CHECKBOX_CELL
    cw, ch = x1 - x0, y1 - y0
    strip = bytearray()
    for yy in range(y0, y1):
        start = (yy * width + x0) * 4
        strip += rgba[start:start + cw * 4]
    checkbox_png = png_rgba(cw, ch, bytes(strip))

    shot = open(REF_SHOT, "rb").read()
    if sha256(shot) != SHA_REF_SHOT:
        raise SystemExit("owner screenshot 01 sha mismatch: %s" % sha256(shot))
    sw, sh, srgb = decode_png_rgba(REF_SHOT)
    bx0, by0, bx1, by1 = BADGE_RECT
    bw, bh = bx1 - bx0, by1 - by0
    crop = bytearray()
    for yy in range(by0, by1):
        start = (yy * sw + bx0) * 4
        crop += srgb[start:start + bw * 4]
    mask = rounded_mask(bw, bh, BADGE_RADIUS)
    for i, a in enumerate(mask):
        crop[i * 4 + 3] = a
    badge_png = png_rgba(bw, bh, bytes(crop))

    layout = {
        "source": {
            "kind": "owner-authorized 2026 official install reference (not the CN2025 fixed payload)",
            "live_install": r"C:\\MoyoI\\新墨香",
            "script": "Image/InterfaceScript/IDDlg_N3.bin", "script_sha256": SHA_IDDLG_N3,
            "decoded_sha256": SHA_IDDLG_N3_DECODED,
            "live_message_table": "Image/image_msg.bin", "live_message_sha256": SHA_LIVE_MSG,
            "live_message_decoded_sha256": SHA_LIVE_MSG_DECODED,
            "cn2025_message_table": "Image/image_msg.bin", "cn2025_message_sha256": SHA_CN2025_MSG,
            "cn2025_message_decoded_sha256": "185524df0360608fb353cc85c7ca72cd8d5db5e71b50e86da551c634f57028a0",
            "cn2025_image_path_sha256": SHA_CN2025_PATHS,
            "cn2025_tif": "Image/2D/6.tif", "cn2025_tif_sha256": SHA_CN2025_TIF6,
            "owner_shot": "Docs/reference/login_flow/01_server_list.png", "owner_shot_sha256": SHA_REF_SHOT,
            "text_1698_source": "live 2026 image_msg only (CN2025 image_msg has no id 1698)",
        },
        "dialog": {"id": "MT_LOGINDLG", "width": 196, "height": 150, "screen_base": 5, "window_base": 5,
                   "offset": [0, -30], "plate_rect": [702, 0, 898, 150], "caption_rect": [0, 0, 196, 20],
                   "moveable": 1, "active": 0},
        "texts": {str(tid): EXPECTED_LIVE_TEXTS[tid] for tid in (170, 23, 24, 25, 224, 1198, 1199, 1698)},
        "title": {"point": [15, 3, 0, 0], "text_id": 170, **static_draw(title_src),
                  **font_fields(2), **_shadow_fields(title_src)},
        "labels": [{"point": [20, 32, 30, 18], "text_id": 23, **static_draw(label_id_src),
                    **font_fields(0), **_shadow_fields(label_id_src)},
                   {"point": [20, 60, 30, 18], "text_id": 24, **static_draw(label_pwd_src),
                    **font_fields(0), **_shadow_fields(label_pwd_src)}],
        "editboxes": [{"id": "MT_IDEDITBOX", "point": [58, 31, 120, 21], "rect": [852, 195, 972, 216],
                       **editbox_draw(edit_id_src), **font_fields(0)},
                      {"id": "MT_PWDEDITBOX", "point": [58, 59, 120, 21], "rect": [852, 195, 972, 216],
                       "secret": True, **editbox_draw(edit_pwd_src), **font_fields(0)}],
        "bottom_buttons": [
            {"id": "MT_OKBTN", "point": [37, 114, 56, 19], "text_id": 25, "click_sound": 53,
             "normal": [791, 152, 847, 171], "over": [791, 171, 847, 190], "press": [791, 191, 847, 209],
             "text_xy": _text_xy(ok_src), "text_align": _raw_align(ok_src),
             "align_name": _align_name(ok_src), **font_fields(0), **_shadow_fields(ok_src),
             "text_color_three_state": BOTTOM_BUTTON_CN2025_THREE_STATE},
            {"id": "MT_ENDBTN", "point": [107, 114, 56, 19], "text_id": 224, "click_sound": 54,
             "normal": [791, 152, 847, 171], "over": [791, 171, 847, 190], "press": [791, 191, 847, 209],
             "text_xy": _text_xy(end_src), "text_align": _raw_align(end_src),
             "align_name": _align_name(end_src), **font_fields(0), **_shadow_fields(end_src),
             "text_color_three_state": BOTTOM_BUTTON_CN2025_THREE_STATE}],
        "top_buttons": [
            {"id": "MT_BTN_SITE", "func": "MT_BtnCNFunc", "point": [25, -30, 70, 21], "text_id": 1198,
             "normal": [700, 692, 770, 713], "over": [700, 692, 770, 713], "press": [700, 734, 770, 755],
             "text_xy": _text_xy(top_site_src), "text_align": _raw_align(top_site_src),
             "align_name": _align_name(top_site_src), "text_color": [225, 225, 225],
             **font_fields(0), **_shadow_fields(top_site_src),
             "text_color_three_state": top_site},
            {"id": "MT_BTN_REGIST", "func": "MT_BtnCNFunc", "point": [102, -30, 70, 21], "text_id": 1199,
             "normal": [700, 692, 770, 713], "over": [700, 692, 770, 713], "press": [700, 734, 770, 755],
             "text_xy": _text_xy(top_regist_src), "text_align": _raw_align(top_regist_src),
             "align_name": _align_name(top_regist_src), "text_color": [225, 225, 225],
             **font_fields(0), **_shadow_fields(top_regist_src),
             "text_color_three_state": top_regist}],
        "checkbox": {"id": "MT_CB_IDSAVE", "func": "MT_CheckBoxIDSaveFunc", "point": [24, 86, 16, 16],
                     "check_image": [201, 751, 18, 769, 36], "checkbox_image": [201, 751, 0, 769, 18],
                     "setcheck": 0, "text_id": 1698, "text_point": [43, 84, 0, 0],
                     "page_201_file": page201[0].split("\t")[1], "strip_size": [18, 36],
                     "strip_checkbox_top": [0, 0, 18, 18], "strip_check_bottom": [0, 18, 18, 36],
                     "text_font": 0, "text_font_px": FONT_PX[0], "text_font_pt": FONT_PX[0] * 72.0 / RENDER_DPI,
                     "fg_color": _color(checkbox_src, "#FGCOLOR", [0, 0, 0]),
                     "text_align": _raw_align(label_save_src),
                     "text_align_name": _align_name(label_save_src),
                     "text_xy": _text_xy(label_save_src),
                     "text_fg_color": _color(label_save_src, "#FGCOLOR", [0, 0, 0]),
                     "text_shadow": _shadow_fields(label_save_src)["shadow"],
                     "text_shadow_color": _shadow_fields(label_save_src)["shadow_color"],
                     "text_shadow_xy": _shadow_fields(label_save_src)["shadow_xy"]},
        "owner_shot_measurement": {
            "dialog_rect_image_px": [622, 370, 818, 519], "checkbox_image_px": [647, 457, 663, 473],
            "top_button_1_image_px": [647, 340, 716, 360], "top_button_2_image_px": [724, 340, 793, 360],
            "notes": "pixel scan of 02_login_dialog.png (1439x921, 24px window title bar): dialog 196x150, "
                     "checkbox 16x16 at dialog (24,86), top buttons 70x21 at y -30; matches IDDlg_N3."},
        "files": {"IDDlg_N3.decoded.txt": sha256(script_text.encode("utf-8")),
                  "T_LoginCheckbox.png": sha256(checkbox_png),
                  "T_AgeBadge.png": sha256(badge_png)},
        "badge": {"source_rect_image_px": list(BADGE_RECT), "size": [bw, bh], "corner_radius": BADGE_RADIUS,
                  "content_top": BADGE_CONTENT_TOP, "right_margin": BADGE_RIGHT_MARGIN,
                  "note": "owner shot crop; rounded alpha mask geometric (no fixed art/alpha source)"},
    }
    json_text = json.dumps(layout, ensure_ascii=False, indent=2) + "\n"
    return script_text, json_text, checkbox_png, badge_png, layout


def main(argv):
    check = "--check" in argv
    script_text, json_text, checkbox_png, badge_png, layout = build()
    outputs = {"IDDlg_N3.decoded.txt": script_text.encode("utf-8"),
               "login_ui_layout.json": json_text.encode("utf-8"),
               "T_LoginCheckbox.png": checkbox_png, "T_AgeBadge.png": badge_png}
    problems = []
    if check:
        for name, data in outputs.items():
            path = os.path.join(OUT_DIR, name)
            if not os.path.isfile(path):
                problems.append("missing %s" % name)
            elif open(path, "rb").read() != data:
                problems.append("%s differs from recomputation" % name)
    else:
        os.makedirs(OUT_DIR, exist_ok=True)
        for name, data in outputs.items():
            with open(os.path.join(OUT_DIR, name), "wb") as handle:
                handle.write(data)
    summary = ("IDDlg_N3 196x150 labels y32/60 edit y31/59 top-buttons 2 (游戏官网/账号注册) "
               "checkbox 16x16 @(24,86) text 1698 保存账号; T_LoginCheckbox 18x36; T_AgeBadge %dx%d" % (
                   layout["badge"]["size"][0], layout["badge"]["size"][1]))
    for item in problems:
        print("  PROBLEM: %s" % item)
    print("LOGIN_UI_N3_PREPARE: %s (%s)" % ("FAIL" if problems else "PASS", summary))
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
