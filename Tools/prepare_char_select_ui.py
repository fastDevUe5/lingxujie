"""LXJ-521: read the fixed client's character-select dialog (CharSelectDlg.bin) into the project.

Sources (read-only, fixed CN2025 client under the research area):

    Image/InterfaceScript/CharSelectDlg.bin   CMHFile version 20153514 type 42 cp949
                                              decoded sha256 980c0db10d5471ee69fed019265f8e425723b842dfc40554a1c7946f0de15640
    Image/image_msg.bin                       UI message table (ids 171/27/26/28/29/30)

Outputs:

    Assets/UI/char_select/CharSelectDlg.decoded.txt   decoded script text (UTF-8, LF)
    Assets/UI/char_select/char_select_layout.json     every constant the widget uses + resolved texts + hashes

The dialog is the client's original select screen panel ($DLG 197x345 bottom-right, atlas page 0 rect
(505,0)-(701,345) which is already imported as /Game/UI/CharMake/T_CharMakeAtlas): title 171
(选择角色), header label 27 (选择角色), two static images, buttons create 26 / delete 28 / connect 29
(yellow) / logout 30, and five push-up character-slot buttons.

    py Tools/prepare_char_select_ui.py
    py Tools/prepare_char_select_ui.py --check   # recompute and compare with the files on disk
    # -> CHAR_SELECT_UI_PREPARE: PASS (CharSelectDlg 197x345, 5 slots, 4 buttons, texts 171/27/26/28/29/30)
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
OUT_DIR = os.path.join(PROJECT, "Assets", "UI", "char_select")
TXT_OUT = os.path.join(OUT_DIR, "CharSelectDlg.decoded.txt")
LAYOUT_OUT = os.path.join(OUT_DIR, "char_select_layout.json")

SCRIPT_REL = "Image/InterfaceScript/CharSelectDlg.bin"
MESSAGE_REL = "Image/image_msg.bin"
SCRIPT_SHA = "a54ce8afaeaf767a0c72301fd9a3b3f4b626a4b65b17cc7b0183ac626df6cfe8"
DECODED_SHA = "980c0db10d5471ee69fed019265f8e425723b842dfc40554a1c7946f0de15640"
MESSAGE_DECODED_SHA = "185524df0360608fb353cc85c7ca72cd8d5db5e71b50e86da551c634f57028a0"

TEXT_IDS = (171, 27, 26, 28, 29, 30)
EXPECTED_TEXTS = {
    171: "选择角色",
    27: "选择角色",
    26: "创建角色",
    28: "删除角色",
    29: "连接",
    30: "注销",
}
EXPECTED_FUNCS = (
    "CS_BtnFuncCreateChar",
    "CS_BtnFuncDeleteChar",
    "CS_BtnFuncFirstChar",
    "CS_BtnFuncSecondChar",
    "CS_BtnFuncThirdChar",
    "CS_BtnFuncFourthchar",
    "CS_BtnFuncFifthchar",
    "CS_BtnFuncEnter",
    "CS_BtnFuncLogOut",
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def decode_script():
    sys.path.insert(0, RESEARCH_TOOLS)
    from mhfile_codec import decode_record  # noqa: E402

    data = open(os.path.join(CLIENT, SCRIPT_REL), "rb").read()
    actual_sha = sha256(data)
    if actual_sha != SCRIPT_SHA:
        raise SystemExit("CharSelectDlg.bin sha256 %s != %s" % (actual_sha, SCRIPT_SHA))
    status, reason, info, decoded = decode_record(data)
    if status != "decoded" or decoded is None:
        raise SystemExit("CharSelectDlg.bin not decoded: %s %s" % (status, reason))
    decoded_sha = sha256(decoded)
    if decoded_sha != DECODED_SHA:
        raise SystemExit("CharSelectDlg decoded sha256 %s != %s" % (decoded_sha, DECODED_SHA))
    text = decoded.decode("cp949")
    return text, actual_sha, decoded_sha, info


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
    raise SystemExit("image_msg.bin does not contain the expected select text ids")


def block(text, marker, start=0, allow_eof=False):
    """The {...} body of the next '$marker' block at or after start (brace-balanced).

    The decoded CharSelectDlg payload omits the final closing brace of the outer $DLG (14 opens,
    13 closes); the client Script parser tolerates it, so the outer body may end at EOF.
    """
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
        if not allow_eof:
            raise SystemExit("unbalanced braces after $%s" % marker)
        return text[begin:], begin, len(text)
    return text[begin:index - 1], begin, index


def point(body):
    match = re.search(r"#POINT\s+(-?\d+)\s+(-?\d+)\s+(\d+)\s+(\d+)", body)
    if not match:
        return None
    return [int(value) for value in match.groups()]


def basic_image(body, tag="#BASICIMAGE"):
    match = re.search(tag + r"\s*\(\s*(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s*\)", body)
    if not match:
        return None
    return [int(value) for value in match.groups()]


def button_entry(body, func):
    point_value = point(body)
    normal = basic_image(body, "#BASICIMAGE")
    over = basic_image(body, "#OVERIMAGE")
    press = basic_image(body, "#PRESSIMAGE")
    if point_value is None or normal is None or over is None or press is None:
        raise SystemExit("button %s lacks point/images" % func)
    text_xy = re.search(r"#TEXTXY\s+(\d+)\s+(\d+)", body)
    btn_text = re.search(r"#BTNTEXT\s+(\d+)\s+([\d\s]+)", body)
    entry = {
        "func": func,
        "point": point_value,
        "normal": {"page": normal[0], "rect": normal[1:]},
        "over": {"page": over[0], "rect": over[1:]},
        "press": {"page": press[0], "rect": press[1:]},
    }
    if text_xy:
        entry["text_xy"] = [int(text_xy.group(1)), int(text_xy.group(2))]
    if btn_text:
        entry["text_id"] = int(btn_text.group(1))
        entry["text_color"] = [int(value) for value in btn_text.group(2).split()][:9]
    return entry


def parse_layout(text, texts):
    head, _, _ = block(text, "DLG", allow_eof=True)
    dialog_point = point(head)
    screen_base = re.search(r"#SCREENBASE\s+(\d+)", head)
    window_base = re.search(r"#WINDOWBASE\s+(\d+)", head)
    offset = re.search(r"#OFFSET\s+(-?\d+)\s+(-?\d+)", head)
    plate = basic_image(head)
    caption = re.search(r"#CAPTIONRECT\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)", head)
    moveable = re.search(r"#MOVEABLE\s+(\d+)", head)
    if dialog_point != [827, 0, 197, 345] or plate != [0, 505, 0, 701, 345]:
        raise SystemExit("unexpected dialog point/plate: %s / %s" % (dialog_point, plate))
    if not (screen_base and window_base and offset and caption and moveable):
        raise SystemExit("dialog header constants missing")

    # Static texts and images: title (TEXT 171 at 15,3), header label (TEXT 27 at 67,107 61x11) and
    # the two header images (14,103 46x19 rect 928,88-974,107 and 136,103 46x19 rect 943,128-989,147).
    statics = []
    cursor = 0
    while True:
        match = re.search(r"^\s*\$STATIC\b[^{]*\{", text[cursor:], re.M)
        if not match:
            break
        body, _, end = block(text, "STATIC", cursor)
        entry = {"point": point(body), "text_id": None, "image": basic_image(body)}
        text_match = re.search(r"#TEXT\s+(\d+)", body)
        if text_match:
            entry["text_id"] = int(text_match.group(1))
        if entry["text_id"] is not None or entry["image"] is not None:
            statics.append(entry)
        cursor = end

    title = next(entry for entry in statics if entry["text_id"] == 171)
    header_label = next(entry for entry in statics if entry["text_id"] == 27)
    header_images = [entry for entry in statics if entry["image"] is not None]
    if title["point"] != [15, 3, 0, 0] or header_label["point"] != [67, 107, 61, 11]:
        raise SystemExit("unexpected title/header label point")
    if [entry["point"] for entry in header_images] != [[14, 103, 46, 19], [136, 103, 46, 19]]:
        raise SystemExit("unexpected header image points: %s" % [entry["point"] for entry in header_images])
    if [entry["image"] for entry in header_images] != [[0, 928, 88, 974, 107], [0, 943, 128, 989, 147]]:
        raise SystemExit("unexpected header image rects: %s" % [entry["image"] for entry in header_images])

    # Functional buttons: $BTN for create/delete/connect/logout and $PUSHUPBTN for the five character slots.
    buttons = []
    for body, _, _ in _iter_blocks(text, ("BTN", "PUSHUPBTN")):
        func_match = re.search(r"#FUNC\s+(\S+)", body)
        if not func_match:
            continue
        func = func_match.group(1)
        if func not in EXPECTED_FUNCS:
            continue
        entry = button_entry(body, func)
        if entry["text_id"] if "text_id" in entry else None:
            entry["text"] = texts.get(str(entry["text_id"]))
        buttons.append(entry)
    if [entry["func"] for entry in buttons] != list(EXPECTED_FUNCS):
        raise SystemExit("unexpected button funcs: %s" % [entry["func"] for entry in buttons])
    if [entry["point"] for entry in buttons] != [
            [24, 37, 146, 19], [24, 62, 146, 19],
            [24, 130, 146, 19], [24, 155, 146, 19], [24, 180, 146, 19], [24, 205, 146, 19], [24, 230, 146, 19],
            [24, 270, 146, 19], [24, 295, 146, 19]]:
        raise SystemExit("unexpected button points: %s" % [entry["point"] for entry in buttons])
    for entry in buttons:
        if (entry["normal"], entry["over"], entry["press"]) != (
                {"page": 0, "rect": [702, 267, 848, 286]},
                {"page": 0, "rect": [702, 286, 848, 305]},
                {"page": 0, "rect": [702, 305, 848, 324]}):
            raise SystemExit("unexpected button atlas rects for %s" % entry["func"])
    colors = {entry["func"]: entry.get("text_color") for entry in buttons}
    if colors["CS_BtnFuncEnter"] is None or colors["CS_BtnFuncEnter"][:3] != [225, 225, 0]:
        raise SystemExit("connect button text color is not yellow")
    if colors["CS_BtnFuncCreateChar"][:3] != [225, 225, 225]:
        raise SystemExit("create button text color is not white")

    return {
        "source": {
            "script": SCRIPT_REL,
            "script_sha256": SCRIPT_SHA,
            "decoded_sha256": DECODED_SHA,
            "message_table": MESSAGE_REL,
            "message_decoded_sha256": MESSAGE_DECODED_SHA,
        },
        "dialog": {
            "point": dialog_point,
            "screen_base": int(screen_base.group(1)),
            "window_base": int(window_base.group(1)),
            "offset": [int(offset.group(1)), int(offset.group(2))],
            "plate": {"page": plate[0], "rect": plate[1:]},
            "caption_rect": [int(value) for value in caption.groups()],
            "moveable": int(moveable.group(1)),
        },
        "texts": texts,
        "title": title,
        "header_label": header_label,
        "header_images": header_images,
        "buttons": buttons,
        "slots": [entry for entry in buttons if entry["func"][len("CS_BtnFunc"):] in
                  ("FirstChar", "SecondChar", "ThirdChar", "Fourthchar", "Fifthchar")],
    }


def _iter_blocks(text, markers):
    pattern = re.compile(r"^\s*\$(" + "|".join(markers) + r")\b[^{]*\{", re.M)
    cursor = 0
    while True:
        match = pattern.search(text, cursor)
        if not match:
            return
        marker = match.group(1)
        body, _, end = block(text, marker, match.start())
        yield body, match.start(), end
        cursor = end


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
    summary = "CharSelectDlg %dx%d, %d slots, %d buttons, texts %s" % (
        layout["dialog"]["point"][2], layout["dialog"]["point"][3],
        len(layout["slots"]), len(layout["buttons"]) - len(layout["slots"]),
        "/".join(str(text_id) for text_id in TEXT_IDS))
    if problems:
        for item in problems:
            print("  PROBLEM: %s" % item)
        print("CHAR_SELECT_UI_PREPARE: FAIL (%s)" % summary)
        return 1
    print("  dialog point=%s offset=%s plate=%s texts=%s" % (
        layout["dialog"]["point"], layout["dialog"]["offset"], layout["dialog"]["plate"]["rect"],
        {key: value for key, value in layout["texts"].items()}))
    print("CHAR_SELECT_UI_PREPARE: PASS (%s)" % summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
