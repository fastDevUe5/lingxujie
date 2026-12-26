"""LXJ-558: build the local launcher preview assets from the fixed CN2025 launcher skin.

Read-only inputs (moxiang-study/client/Image/Autopatch/CN/):
  * skin.txt   GBK block script (850 B): 1 dialog, 4 button, 1 progressbar, 1 combobox, 1 htmlview
  * bg.tga (1149x667 RGBA, 32bpp top-left), GameStart.tga (585x68 = 3 x 195x68 states),
    Close.tga / Minimization.tga (48x16 = 3 x 16x16 states), bar.tga (565x14), Resolution.tga
    (153x20), scrollbar.tga (117x39), Choice.tga (40x20 = unchecked 20x20 + checked 20x20).
  bg.tga's pure-red pixels are the launcher's colour key -> alpha 0 here.
  LXJ-560: the #0063B1 sampled at owner screenshot 03 (5,5) is the owner's pure-colour DESKTOP
  showing through that key, NOT a window fill.  The native Launcher draws pure red as the key and
  uses WS_EX_LAYERED + LWA_COLORKEY; it never fills blue.  (The retired HTML reference still
  paints #0063B1 as a stand-in for the desktop; don't copy that into the native exe.)

Outputs (Docs/launcher_preview/):
  * assets/*.png       RGBA PNG of the eight TGA files (bg keyed to alpha)
  * skin.decoded.txt   GBK -> UTF-8 text of the fixed skin.txt
  * launcher_layout.json  the skin constants + source hashes + the owner-shot measurements

    py Tools/prepare_launcher_preview.py
    py Tools/prepare_launcher_preview.py --check
    # -> LAUNCHER_PREVIEW_PREPARE: PASS (...)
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
SRC = os.path.join(STUDY, "client", "Image", "Autopatch", "CN")
OUT = os.path.join(PROJECT, "Docs", "launcher_preview")
ASSETS = os.path.join(OUT, "assets")
OWNER_SHOT = os.path.join(PROJECT, "Docs", "reference", "login_flow", "03_launcher.png")
WINDOW = (1149, 667)  # native bg.tga / skin size; the owner attachment was normalised to 1142x658 by the chat client
BG_COLOR = (0, 99, 177)  # owner desktop sample, retired-HTML stand-in only (LXJ-560: NOT a window fill)
TGAS = ("bg", "GameStart", "Close", "Minimization", "bar", "Resolution", "scrollbar", "Choice")
OWNER_SHOT_SHA = "3b40f33847a2db35001aa651583ee52f1c6ff45a841ecbf06a321a913b7a7bde"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_tga(path):
    data = open(path, "rb").read()
    id_length, color_map, image_type = struct.unpack_from("BBB", data, 0)
    width, height = struct.unpack_from("<HH", data, 12)
    bpp, desc = data[16], data[17]
    if color_map != 0 or image_type != 2 or bpp not in (24, 32):
        raise SystemExit("%s: not an uncompressed truecolour TGA (type=%s bpp=%s)" % (path, image_type, bpp))
    step = bpp // 8
    start = 18 + id_length
    rows = [bytearray(data[start + y * width * step:start + (y + 1) * width * step]) for y in range(height)]
    top_down = bool(desc & 0x20)
    if not top_down:
        rows.reverse()
    rgba = bytearray(width * height * 4)
    for y, row in enumerate(rows):
        o = y * width * 4
        if step == 4:
            for x in range(width):
                b, g, r, a = row[x * 4:x * 4 + 4]
                rgba[o + x * 4:o + x * 4 + 4] = bytes((r, g, b, a))
        else:
            for x in range(width):
                b, g, r = row[x * 3:x * 3 + 3]
                rgba[o + x * 4:o + x * 4 + 4] = bytes((r, g, b, 255))
    return width, height, bytes(rgba), len(data)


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


def key_bg(rgba):
    """bg.tga's pure-red (255,0,0) is the window colour key; alpha it out."""
    out = bytearray(rgba)
    count = 0
    for i in range(0, len(out), 4):
        if out[i] == 255 and out[i + 1] == 0 and out[i + 2] == 0 and out[i + 3] == 255:
            out[i + 3] = 0
            count += 1
    return bytes(out), count


def build():
    skin_raw = open(os.path.join(SRC, "skin.txt"), "rb").read()
    skin_text = skin_raw.decode("gbk").replace("\r\n", "\n").replace("\r", "\n")
    if not skin_text.endswith("\n"):
        skin_text += "\n"
    outputs = {"skin.decoded.txt": skin_text.encode("utf-8")}
    facts = {}
    for name in TGAS:
        path = os.path.join(SRC, name + ".tga")
        w, h, rgba, size = read_tga(path)
        alpha = None
        if name == "bg":
            rgba, alpha = key_bg(rgba)
        outputs["assets/%s.png" % name] = png_rgba(w, h, rgba)
        facts[name] = {"tga_sha256": sha256(open(path, "rb").read()), "size": [w, h], "bytes": size}
        if alpha is not None:
            facts[name]["keyed_pixels"] = alpha
    layout = {
        "source": {
            "skin": "moxiang-study/client/Image/Autopatch/CN/skin.txt", "skin_sha256": sha256(skin_raw),
            "tgab_dir": "moxiang-study/client/Image/Autopatch/CN/", "tgab": facts,
            "owner_shot": "Docs/reference/login_flow/03_launcher.png", "owner_shot_sha256": OWNER_SHOT_SHA,
            "window": list(WINDOW), "bg_color": list(BG_COLOR),
            "bg_color_meaning": "owner shot 03 (5,5) sample = the owner's pure-colour DESKTOP seen through the colour key, NOT a window fill (LXJ-560); kept only for the retired HTML reference",
            "bg_note": "bg.tga pure-red (255,0,0) is colour-keyed to transparent; native Launcher: WS_EX_LAYERED + LWA_COLORKEY(RGB(255,0,0)), no fill (LXJ-560)",
        },
        "skin": {
            "dialog": "main", "image": "bg.tga", "fontface": "宋体", "fontsize": 12,
            "controls": [
                {"kind": "button", "name": "start", "image": "GameStart.tga", "pos": [887, 495], "size": [195, 68], "states": 3},
                {"kind": "button", "name": "close", "image": "Close.tga", "pos": [1112, 155], "size": [16, 16], "states": 3},
                {"kind": "button", "name": "minimize", "image": "Minimization.tga", "pos": [1082, 155], "size": [16, 16], "states": 3},
                {"kind": "progressbar", "name": "probar", "image": "bar.tga", "pos": [507, 445], "size": [565, 14], "color": [0, 0, 0], "backcolor": [0, 0, 0]},
                {"kind": "combobox", "name": "resolution", "image": "Resolution.tga", "pos": [517, 539], "size": [152, 100],
                 "left": [0, 0, 3, 23], "center": [4, 0, 130, 23], "right": [133, 0, 19, 23], "scroll": "scrollbar.tga"},
                {"kind": "button", "name": "full", "image": "Choice.tga", "style": 1, "pos": [681, 539], "size": [20, 20], "states": 2},
                {"kind": "htmlview", "name": "board", "url": "http://mx.moyoi.cn/launcher1/index.html", "urlMirror": "", "pos": [456, 178], "size": [678, 204]},
            ],
        },
        "owner_shot_texts": {
            "update": "更新完成", "version": "CMK26122301", "slogan": "打击私服　抵制外挂　畅游江湖　共建墨香",
            "resolution_text": "1440 X 900", "window_mode": "窗口模式",
            "note": "texts drawn by the launcher around the skin controls; from owner screenshot 03",
        },
        "board_mirror": {
            "url": "http://mx.moyoi.cn/launcher1/index.html",
            "local": "Docs/launcher_preview/board/index.html",
            "fetched": "2026-12-26",
            "note": "official public launcher webpage mirrored for an offline preview (html/css/js/images); content may differ from the Oct-2026 owner screenshot (live page banner)",
        },
    }
    outputs["launcher_layout.json"] = (json.dumps(layout, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    return outputs, layout


def main(argv):
    check = "--check" in argv
    outputs, layout = build()
    problems = []
    if check:
        for name, data in outputs.items():
            path = os.path.join(OUT, name)
            if not os.path.isfile(path):
                problems.append("missing %s" % name)
            elif open(path, "rb").read() != data:
                problems.append("%s differs from recomputation" % name)
    else:
        for name, data in outputs.items():
            path = os.path.join(OUT, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as handle:
                handle.write(data)
    if os.path.isfile(OWNER_SHOT) and sha256(open(OWNER_SHOT, "rb").read()) != OWNER_SHOT_SHA:
        problems.append("owner screenshot 03 sha differs")
    print("LAUNCHER_PREVIEW_PREPARE: %s (8 TGAs -> docs/launcher_preview/assets PNG; bg keyed %d px; skin 7 controls; window %dx%d)" % (
        "FAIL" if problems else "PASS", layout["source"]["tgab"]["bg"]["keyed_pixels"], WINDOW[0], WINDOW[1]))
    for item in problems:
        print("  PROBLEM:", item)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
