"""LXJ-522: read the fixed client's login dialog (IDDlg.bin, MT_LOGINDLG) into the project.

Sources (read-only, fixed CN2025 client under the research area):

    Image/InterfaceScript/IDDlg.bin   CMHFile version 20152059 type 42 cp949
                                      sha256 4e6cbd94006bb1d5e0160dd64ad5f24ca7c8bd91dca78e087d978eaa7295c418
                                      decoded sha256 e5531d5dfb084226af6049efd0c21309f6ce6bb15f2ba87c44a9641cc0324a91
    Image/image_msg.bin               UI message table (ids 170/23/24/25/224)

Outputs:

    Assets/UI/char_login/IDDlg.decoded.txt      decoded script text (UTF-8, LF)
    Assets/UI/char_login/char_login_layout.json every constant the widget uses + resolved texts + hashes

The dialog is the client's original login panel ($DLG MT_LOGINDLG, 197x150): title 170 (连接), labels 23
(账号) / 24 (密码), two edit boxes (the second is #SECRET 1), buttons 25 (登录) and 224 (取消), on atlas
page 0 rect (702,0)-(899,150) = /Game/UI/CharMake/T_CharMakeAtlas (already imported).

    py Tools/prepare_login_ui.py
    py Tools/prepare_login_ui.py --check   # recompute and compare with the files on disk
    # -> CHAR_LOGIN_UI_PREPARE: PASS (IDDlg 197x150, 2 editboxes, 2 buttons, texts 170/23/24/25/224)
"""

import hashlib
import json
import os
import re
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDY = os.environ.get("MOXIANG_STUDY") or r"C:\Users\tk\Desktop\moxiang-study"
RESEARCH_TOOLS = os.path.join(STUDY, "Tools")
CLIENT = os.path.join(STUDY, "client")
OUT_DIR = os.path.join(PROJECT, "Assets", "UI", "char_login")
TXT_OUT = os.path.join(OUT_DIR, "IDDlg.decoded.txt")
LAYOUT_OUT = os.path.join(OUT_DIR, "char_login_layout.json")

SCRIPT_REL = "Image/InterfaceScript/IDDlg.bin"
MESSAGE_REL = "Image/image_msg.bin"
SCRIPT_SHA = "4e6cbd94006bb1d5e0160dd64ad5f24ca7c8bd91dca78e087d978eaa7295c418"
DECODED_SHA = "e5531d5dfb084226af6049efd0c21309f6ce6bb15f2ba87c44a9641cc0324a91"
MESSAGE_DECODED_SHA = "185524df0360608fb353cc85c7ca72cd8d5db5e71b50e86da551c634f57028a0"

TEXT_IDS = (170, 23, 24, 25, 224)
EXPECTED_TEXTS = {
    170: "连接",
    23: "账号",
    24: "密码",
    25: "登录",
    224: "取消",
}

# LXJ-727 / LXJ-728: #FONTIDX -> pixel height.  The research client initializes
# cWindowManager with FONT0 lfHeight -11 and FONT2 lfHeight -14
# (Docs/reports/LXJ-727-login-text-attributes.md).  Elements without #FONTIDX
# use index 0 (cWindow.cpp m_wFontIdx = 0).
FONT_PX = {0: 11, 2: 14}
# SlateFontInfo.h:15 RenderDPI = 96; FontCacheFreeType.cpp:119-135 ComputeFontPixelSize
# computes pixel = ((pt * RenderDPI) + 36) / 72, so pt = px * 72 / RenderDPI.
RENDER_DPI = 96


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def font_fields(body):
    """font / font_px / font_pt for one script block (missing #FONTIDX means index 0)."""
    match = re.search(r"#FONTIDX\s+(\d+)", body)
    index = int(match.group(1)) if match else 0
    if index not in FONT_PX:
        raise SystemExit("unregistered #FONTIDX %d" % index)
    px = FONT_PX[index]
    return {"font": index, "font_px": px, "font_pt": px * 72.0 / RENDER_DPI}


def three_state_color(values):
    """#BTNTEXT carries 9 color components: normal RGB, over RGB, press RGB (cScriptManager.cpp)."""
    if len(values) != 9:
        raise SystemExit("#BTNTEXT expects 9 color values, got %s" % values)
    return [values[0:3], values[3:6], values[6:9]]


# LXJ-729: text drawing attributes parsed by cScriptManager.cpp.  Initial values
# (cScriptManager.cpp:2574-2648): active/nonactiveTextColor = {0,0,0}, fgColor = {0,0,0},
# textXY = {5,6} (:2618), nTextAlign = TXT_LEFT|TXT_TOP (:2626; cWindowDef.h:105-109
# TXT_LEFT=1, TXT_RIGHT=2, TXT_CENTER=4, TXT_TOP=128), shadowTextX/Y = 0 (:2645-2646),
# dwShadowColor = {10,10,10} (:2647), bShadow = FALSE (:2648).
# Parser: #TEXTXY :2784-2786, #TEXTCOLOR :2854-2860 (active RGB then nonactive RGB),
# #FGCOLOR :2866-2869, #SHADOW :2912-2913, #SHADOWCOLOR :2915-2918, #SHADOWTEXTXY :2920-2922,
# #TEXTALIGN :2987-2991 (0 -> TXT_LEFT, 1 -> TXT_RIGHT, 2 -> TXT_CENTER).
# Application sites: WT_STATIC :3711-3715 (textXY, align, fgColor, shadow*);
# WT_PUSHUPBUTTON :3754-3759 (textXY, align, shadow*); WT_EDITBOX :3836-3851 (align,
# active/nonactive text color; no textXY/shadow*); WT_CHECKBOX :3812-3823 (fgColor only;
# no textXY/align/shadow*).
TEXT_ALIGN_NAMES = {0: "left", 1: "right", 2: "center"}


def text_align_name(body):
    """align_name from raw #TEXTALIGN; missing keeps TXT_LEFT|TXT_TOP (left)."""
    match = re.search(r"#TEXTALIGN\s+(-?\d+)", body)
    if not match:
        return "left"
    value = int(match.group(1))
    if value not in TEXT_ALIGN_NAMES:
        raise SystemExit("unregistered #TEXTALIGN %d" % value)
    return TEXT_ALIGN_NAMES[value]


def text_xy_fields(body):
    """text_xy from #TEXTXY; missing keeps textXY = {5,6} (cScriptManager.cpp:2618)."""
    match = re.search(r"#TEXTXY\s+(-?\d+)\s+(-?\d+)", body)
    if not match:
        return [5, 6]
    return [int(match.group(1)), int(match.group(2))]


def shadow_fields(body):
    """shadow / shadow_color / shadow_xy; defaults bShadow=FALSE, {10,10,10}, {0,0}."""
    shadow = re.search(r"#SHADOW\s+(\d+)", body)
    color = re.search(r"#SHADOWCOLOR\s+(\d+)\s+(\d+)\s+(\d+)", body)
    xy = re.search(r"#SHADOWTEXTXY\s+(-?\d+)\s+(-?\d+)", body)
    return {
        "shadow": bool(shadow and int(shadow.group(1))),
        "shadow_color": [int(value) for value in color.groups()] if color else [10, 10, 10],
        "shadow_xy": [int(value) for value in xy.groups()] if xy else [0, 0],
    }


def color_or_default(body, tag, default):
    values = int_list(body, tag)
    return values[:3] if values else list(default)


def decode_script():
    sys.path.insert(0, RESEARCH_TOOLS)
    from mhfile_codec import decode_record  # noqa: E402

    data = open(os.path.join(CLIENT, SCRIPT_REL), "rb").read()
    actual_sha = sha256(data)
    if actual_sha != SCRIPT_SHA:
        raise SystemExit("IDDlg.bin sha256 %s != %s" % (actual_sha, SCRIPT_SHA))
    status, reason, info, decoded = decode_record(data)
    if status != "decoded" or decoded is None:
        raise SystemExit("IDDlg.bin not decoded: %s %s" % (status, reason))
    decoded_sha = sha256(decoded)
    if decoded_sha != DECODED_SHA:
        raise SystemExit("IDDlg decoded sha256 %s != %s" % (decoded_sha, DECODED_SHA))
    return decoded.decode("cp949"), actual_sha, decoded_sha, info


def decode_message_texts():
    sys.path.insert(0, RESEARCH_TOOLS)
    from mhfile_codec import decode_record  # noqa: E402

    data = open(os.path.join(CLIENT, MESSAGE_REL), "rb").read()
    status, reason, info, decoded = decode_record(data)
    if status != "decoded" or decoded is None:
        raise SystemExit("image_msg.bin not decoded: %s %s" % (status, reason))
    decoded_sha = sha256(decoded)
    if decoded_sha != MESSAGE_DECODED_SHA:
        raise SystemExit("image_msg decoded sha256 %s != %s" % (decoded_sha, MESSAGE_DECODED_SHA))
    table = {}
    for encoding in ("utf-8", "gbk", "cp949"):
        try:
            text = decoded.decode(encoding)
        except UnicodeDecodeError:
            continue
        for line in text.splitlines():
            parts = line.split("\t")
            if len(parts) >= 2 and parts[0].strip().isdigit():
                table[int(parts[0].strip())] = parts[1].strip()
        if all(table.get(text_id) == expected for text_id, expected in EXPECTED_TEXTS.items()):
            return {str(text_id): table[text_id] for text_id in TEXT_IDS}, sha256(data)
    raise SystemExit("image_msg.bin does not contain the expected login text ids")


def block(text, marker, start=0):
    """The {...} body of the next '$marker' block at or after start (brace-balanced)."""
    match = re.search(r"^\s*\$" + marker + r"\b[^{]*\{", text[start:], re.M)
    if not match:
        raise SystemExit("missing $%s block" % marker)
    begin = start + match.end()
    depth = 1
    index = begin
    while index < len(text) and depth:
        char = text[index]
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
        index += 1
    if depth:
        raise SystemExit("unbalanced braces after $%s" % marker)
    return text[begin:index - 1], begin, index


def point(body):
    match = re.search(r"#POINT\s+(-?\d+)\s+(-?\d+)\s+(\d+)\s+(\d+)", body)
    if not match:
        raise SystemExit("missing #POINT")
    return [int(value) for value in match.groups()]


def image(body, tag="#BASICIMAGE"):
    match = re.search(tag + r"\s*\(\s*(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s*\)", body)
    if not match:
        return None
    values = [int(value) for value in match.groups()]
    return {"page": values[0], "rect": values[1:]}


def int_list(text, tag):
    match = re.search(tag + r"\s+([\d\s]+)", text)
    if not match:
        return None
    return [int(value) for value in match.group(1).split()]


def iter_blocks(text, marker):
    cursor = 0
    while True:
        match = re.search(r"^\s*\$" + marker + r"\b[^{]*\{", text[cursor:], re.M)
        if not match:
            return
        body, begin, end = block(text, marker, cursor + match.start())
        yield body
        cursor = end


def parse_layout(text, texts):
    head, _, _ = block(text, "DLG")
    dialog_point = point(head)
    if dialog_point != [412, 279, 197, 150]:
        raise SystemExit("unexpected dialog point %s" % dialog_point)
    plate = image(head)
    if plate != {"page": 0, "rect": [702, 0, 899, 150]}:
        raise SystemExit("unexpected dialog plate %s" % plate)
    dialog_id = re.search(r"#ID\s+(\S+)", head)
    screen_base = re.search(r"#SCREENBASE\s+(\d+)", head)
    window_base = re.search(r"#WINDOWBASE\s+(\d+)", head)
    offset = re.search(r"#OFFSET\s+(-?\d+)\s+(-?\d+)", head)
    caption = re.search(r"#CAPTIONRECT\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)", head)
    moveable = re.search(r"#MOVEABLE\s+(\d+)", head)
    active = re.search(r"#ACTIVE\s+(\d+)", head)
    if not (dialog_id and dialog_id.group(1) == "MT_LOGINDLG" and screen_base and window_base and
            offset and caption and moveable and active):
        raise SystemExit("dialog header constants missing/unexpected")
    if (int(screen_base.group(1)), int(window_base.group(1)), int(offset.group(1)), int(offset.group(2)),
            int(moveable.group(1)), int(active.group(1))) != (5, 5, 0, -30, 1, 0):
        raise SystemExit("dialog anchor/moveable/active constants changed")

    statics = []
    for body in iter_blocks(text, "STATIC"):
        text_match = re.search(r"#TEXT\s+(\d+)", body)
        if text_match:
            entry = {
                "point": point(body),
                "text_id": int(text_match.group(1)),
                "align": int_list(body, "#TEXTALIGN")[0] if int_list(body, "#TEXTALIGN") else None,
                "align_name": text_align_name(body),
                "text_xy": text_xy_fields(body),
                "fg_color": color_or_default(body, "#FGCOLOR", [0, 0, 0]),
            }
            entry.update(font_fields(body))
            entry.update(shadow_fields(body))
            statics.append(entry)
    if [entry["point"] for entry in statics] != [[15, 3, 0, 0], [20, 42, 30, 18], [20, 74, 30, 18]]:
        raise SystemExit("unexpected static points %s" % [entry["point"] for entry in statics])
    title, label_id, label_pwd = statics
    if title["text_id"] != 170 or label_id["text_id"] != 23 or label_pwd["text_id"] != 24:
        raise SystemExit("unexpected static text ids")
    if label_id["align"] != 1 or label_pwd["align"] != 1:
        raise SystemExit("unexpected label alignment")

    editboxes = []
    for body in iter_blocks(text, "EDITBOX"):
        box_id = re.search(r"#ID\s+(\S+)", body)
        func = re.search(r"#FUNC\s+(\S+)", body)
        edit_size = int_list(body, "#EDITSIZE")
        secret = re.search(r"#SECRET\s+(\d+)", body)
        text_color = int_list(body, "#TEXTCOLOR")
        entry = {
            "id": box_id.group(1) if box_id else None,
            "func": func.group(1) if func else None,
            "point": point(body),
            "image": image(body),
            "edit_size": edit_size,
            "text_color": text_color[:3] if text_color else [0, 0, 0],
            "text_color_nonactive": (text_color[3:6] if text_color and len(text_color) >= 6
                                     else [0, 0, 0]),
            "align": int_list(body, "#TEXTALIGN")[0] if int_list(body, "#TEXTALIGN") else None,
            "align_name": text_align_name(body),
        }
        entry.update(font_fields(body))
        entry["secret"] = bool(secret and int(secret.group(1)) == 1)
        editboxes.append(entry)
    if [entry["point"] for entry in editboxes] != [[58, 41, 120, 21], [58, 73, 120, 21]]:
        raise SystemExit("unexpected editbox points %s" % [entry["point"] for entry in editboxes])
    if [entry["id"] for entry in editboxes] != ["MT_IDEDITBOX", "MT_PWDEDITBOX"]:
        raise SystemExit("unexpected editbox ids %s" % [entry["id"] for entry in editboxes])
    if [entry["edit_size"] for entry in editboxes] != [[300, 200], [100, 16]]:
        raise SystemExit("unexpected editbox sizes")
    if [entry["secret"] for entry in editboxes] != [False, True]:
        raise SystemExit("unexpected editbox secret flags")
    if any(entry["image"] != {"page": 0, "rect": [852, 195, 972, 216]} for entry in editboxes):
        raise SystemExit("unexpected editbox image rects")

    buttons = []
    for body in iter_blocks(text, "BTN"):
        func = re.search(r"#FUNC\s+(\S+)", body)
        if not func or func.group(1) not in ("MT_LogInOkBtnFunc", "MT_ExitBtnFunc"):
            continue
        btn_id = re.search(r"#ID\s+(\S+)", body)
        btn_text = re.search(r"#BTNTEXT\s+(\d+)\s+([\d\s]+)", body)
        text_xy = re.search(r"#TEXTXY\s+(\d+)\s+(\d+)", body)
        text_align = re.search(r"#TEXTALIGN\s+(\d+)", body)
        three_state = three_state_color([int(value) for value in btn_text.group(2).split()]) if btn_text else None
        entry = {
            "id": btn_id.group(1) if btn_id else None,
            "func": func.group(1),
            "point": point(body),
            "text_id": int(btn_text.group(1)) if btn_text else None,
            "text_xy": [int(text_xy.group(1)), int(text_xy.group(2))] if text_xy else None,
            "text_align": int(text_align.group(1)) if text_align else None,
            "align_name": text_align_name(body),
            "text_color": three_state[0] if three_state else None,
            "text_color_three_state": three_state,
        }
        entry.update(font_fields(body))
        entry.update(shadow_fields(body))
        entry["normal"] = image(body, "#BASICIMAGE")
        entry["over"] = image(body, "#OVERIMAGE")
        entry["press"] = image(body, "#PRESSIMAGE")
        buttons.append(entry)
    if [entry["func"] for entry in buttons] != ["MT_LogInOkBtnFunc", "MT_ExitBtnFunc"]:
        raise SystemExit("unexpected button funcs %s" % [entry["func"] for entry in buttons])
    if [entry["point"] for entry in buttons] != [[37, 114, 56, 19], [107, 114, 56, 19]]:
        raise SystemExit("unexpected button points %s" % [entry["point"] for entry in buttons])
    if [entry["text_id"] for entry in buttons] != [25, 224]:
        raise SystemExit("unexpected button text ids")
    for entry in buttons:
        if (entry["normal"], entry["over"], entry["press"]) != (
                {"page": 0, "rect": [791, 152, 847, 171]},
                {"page": 0, "rect": [791, 171, 847, 190]},
                {"page": 0, "rect": [791, 191, 847, 209]}):
            raise SystemExit("unexpected button atlas rects")
        if entry["text_color"] != [225, 225, 225]:
            raise SystemExit("unexpected button text color %s" % entry["text_color"])
    for entry in buttons:
        entry["text"] = texts.get(str(entry["text_id"]))

    return {
        "source": {
            "script": SCRIPT_REL,
            "script_sha256": SCRIPT_SHA,
            "decoded_sha256": DECODED_SHA,
            "message_table": MESSAGE_REL,
            "message_decoded_sha256": MESSAGE_DECODED_SHA,
        },
        "dialog": {
            "id": dialog_id.group(1),
            "point": dialog_point,
            "screen_base": int(screen_base.group(1)),
            "window_base": int(window_base.group(1)),
            "offset": [int(offset.group(1)), int(offset.group(2))],
            "plate": plate,
            "caption_rect": [int(value) for value in caption.groups()],
            "moveable": int(moveable.group(1)),
            "active": int(active.group(1)),
        },
        "texts": texts,
        "title": title,
        "labels": [label_id, label_pwd],
        "editboxes": editboxes,
        "buttons": buttons,
    }


def build():
    text, script_sha, decoded_sha, info = decode_script()
    texts, message_sha = decode_message_texts()
    layout = parse_layout(text, texts)
    layout["source"]["message_sha256"] = message_sha
    txt_content = text.replace("\r\n", "\n").replace("\r", "\n")
    if not txt_content.endswith("\n"):
        txt_content += "\n"
    json_content = json.dumps(layout, ensure_ascii=False, indent=2) + "\n"
    return txt_content, json_content, layout


def main(argv):
    check_only = "--check" in argv
    txt_content, json_content, layout = build()
    problems = []
    if check_only:
        for path, expected in ((TXT_OUT, txt_content), (LAYOUT_OUT, json_content)):
            if not os.path.isfile(path):
                problems.append("missing %s" % path)
                continue
            actual = open(path, encoding="utf-8", newline="").read()
            if actual.replace("\r\n", "\n") != expected:
                problems.append("%s differs from the decoded source" % path)
    else:
        os.makedirs(OUT_DIR, exist_ok=True)
        with open(TXT_OUT, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(txt_content)
        with open(LAYOUT_OUT, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(json_content)
    summary = "IDDlg %dx%d, %d editboxes, %d buttons, texts %s" % (
        layout["dialog"]["point"][2], layout["dialog"]["point"][3],
        len(layout["editboxes"]), len(layout["buttons"]),
        "/".join(str(text_id) for text_id in TEXT_IDS))
    if problems:
        for item in problems:
            print("  PROBLEM: %s" % item)
        print("CHAR_LOGIN_UI_PREPARE: FAIL (%s)" % summary)
        return 1
    print("  dialog point=%s offset=%s plate=%s editboxes=%s buttons=%s" % (
        layout["dialog"]["point"], layout["dialog"]["offset"], layout["dialog"]["plate"]["rect"],
        [entry["id"] for entry in layout["editboxes"]],
        [(entry["id"], entry["func"]) for entry in layout["buttons"]]))
    print("CHAR_LOGIN_UI_PREPARE: PASS (%s)" % summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
