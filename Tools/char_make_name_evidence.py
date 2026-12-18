"""LXJ-542: read-only evidence check for the creation dialog's name / overlap check button.

The creation panel's name row has a 检测 button (`CMID_OverlapCheck`) that the project keeps
disabled because the fixed CN2025 client's main executable is absent. This tool collects the
fixed evidence so the blocked verdict is reproducible instead of re-researched:

  * Assets/UI/char_make/CharMakeNewDlg.decoded.txt (decoded from the fixed
    client/Image/InterfaceScript/CharMakeNewDlg.bin, see Docs/CREATION-UI-ATLAS.md):
    the `$BTN @중복체크` block has `#ID CMID_OverlapCheck`, `#FUNC CM_OverlapCheckBtnFunc` and
    `#BTNTEXT 33`; the `$EDITBOX @이름에디트` block (`CMID_IDEDITBOX`) has `#EDITSIZE 100 16` and no
    length / limit field.
  * client/Image/image_msg.bin decoded read-only through the research area's mhfile_codec:
    id 33 = 检测; ids 13..17 = the name-check / creation result messages.
  * all fixed InterfaceScript files: only CharMakeNewDlg.bin mentions an overlap check hook.
  * research Docs/capability-report.md: the main client executable is not in the installer.
  * project source: the 检测 button is still created disabled with no click handler.

    py Tools/char_make_name_evidence.py
    # expected:
    # NAME_CHECK_EVIDENCE: PASS button=CMID_OverlapCheck func=CM_OverlapCheckBtnFunc text33=检测
    #   msg13=可以使用的角色名称。 msg14=不可使用的角色名称。 msg15=角色创建成功。 msg16=角色创建失败。
    #   msg17=角色已满，不可再创建。 edit_limit=none rules=none main_exe=absent
    #   project_button=disabled verdict=blocked
"""

import glob
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESEARCH = r"C:\Users\tk\Desktop\moxiang-study"
DECODED = os.path.join(PROJECT, "Assets", "UI", "char_make", "CharMakeNewDlg.decoded.txt")
MSG = os.path.join(RESEARCH, "client", "Image", "image_msg.bin")
SCRIPTS = os.path.join(RESEARCH, "client", "Image", "InterfaceScript")
REPORT = os.path.join(RESEARCH, "Docs", "capability-report.md")
SOURCE = os.path.join(PROJECT, "Source", "LingXuJie", "LXJCreationWidget.cpp")
EXPECTED_MESSAGES = {
    13: "可以使用的角色名称。",
    14: "不可使用的角色名称。",
    15: "角色创建成功。",
    16: "角色创建失败。",
    17: "角色已满，不可再创建。",
    33: "检测",
}
LIMIT_PATTERN = re.compile(r"#(LIMITBYTES|MAXLEN|MAXLENGTH|LIMITLEN|LENGTHLIMIT)\b", re.I)

failures = []


def check(condition, message):
    if not condition:
        failures.append(message)
        print("FAIL", message)


def find_block(text, kind, marker):
    match = re.search(r"\$%s[^{]*\{([^}]*%s[^}]*)\}" % (kind, re.escape(marker)), text, re.S)
    return match.group(1) if match else None


def decode_messages():
    tools = os.path.join(RESEARCH, "Tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from mhfile_codec import decode_record  # noqa: E402 - research codec, read only

    status, reason, info, decoded = decode_record(open(MSG, "rb").read())
    check(status == "decoded" and decoded is not None,
          "image_msg.bin not decoded: %s %s" % (status, reason))
    if not decoded:
        return {}
    text = None
    for encoding in ("gbk", "utf-8", "cp949"):
        try:
            text = decoded.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    check(text is not None, "image_msg.bin has no decodable text")
    table = {}
    for line in (text or "").splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0].strip().isdigit():
            table[int(parts[0].strip())] = parts[1].strip()
    return table


script = open(DECODED, encoding="utf-8").read()
button = find_block(script, "BTN", "CMID_OverlapCheck")
check(button is not None, "CMID_OverlapCheck button block missing in CharMakeNewDlg.decoded.txt")
button = button or ""
has_func = "CM_OverlapCheckBtnFunc" in button
has_text33 = re.search(r"#BTNTEXT\s+33\b", button) is not None
check(has_func, "CM_OverlapCheckBtnFunc missing in the overlap button block")
check(has_text33, "#BTNTEXT 33 missing in the overlap button block")

editbox = find_block(script, "EDITBOX", "CMID_IDEDITBOX")
check(editbox is not None, "CMID_IDEDITBOX block missing in CharMakeNewDlg.decoded.txt")
editbox = editbox or ""
has_edit_size = "#EDITSIZE" in editbox
has_limit = LIMIT_PATTERN.search(editbox) is not None
check(has_edit_size, "#EDITSIZE missing in the name edit box block")
check(not has_limit, "name edit box unexpectedly has a length limit field")

messages = decode_messages()
for text_id, expected in sorted(EXPECTED_MESSAGES.items()):
    actual = messages.get(text_id)
    check(actual == expected, "image_msg id %d = %r != %r" % (text_id, actual, expected))

all_scripts = sorted(glob.glob(os.path.join(SCRIPTS, "*.bin")))
decoded_scripts = 0
overlap_scripts = []
for path in all_scripts:
    tools = os.path.join(RESEARCH, "Tools")
    if tools not in sys.path:
        sys.path.insert(0, tools)
    from mhfile_codec import decode_record  # noqa: E402

    status, reason, info, decoded = decode_record(open(path, "rb").read())
    if status != "decoded" or not decoded:
        continue
    decoded_scripts += 1
    text = None
    for encoding in ("cp949", "gbk", "utf-8"):
        try:
            text = decoded.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    if text and ("CM_OverlapCheckBtnFunc" in text or "CMID_OverlapCheck" in text):
        overlap_scripts.append(os.path.basename(path))
check(overlap_scripts == ["CharMakeNewDlg.bin"],
      "overlap check hook found in unexpected scripts: %r" % (overlap_scripts,))

report_text = open(REPORT, encoding="utf-8").read() if os.path.exists(REPORT) else ""
main_exe_absent = "主客户端可执行体不在安装包内" in report_text
check(main_exe_absent, "capability-report.md no longer states the main executable is absent")

source = open(SOURCE, encoding="utf-8").read()
button_disabled = "Overlap->SetIsEnabled(false)" in source
no_handler = "OnOverlapCheck" not in source and "OverlapCheck->OnClicked" not in source
check(button_disabled, "project 检测 button is no longer disabled with SetIsEnabled(false)")
check(no_handler, "project source unexpectedly has an overlap-check click handler")

status = "PASS" if not failures else "FAIL"
print("NAME_CHECK_EVIDENCE: %s button=%s func=%s text33=%s msg13=%s msg14=%s msg15=%s msg16=%s msg17=%s "
      "edit_limit=%s rules=%s main_exe=%s project_button=%s verdict=%s" % (
          status,
          "CMID_OverlapCheck" if button else "missing",
          "CM_OverlapCheckBtnFunc" if has_func else "missing",
          messages.get(33, "missing"),
          messages.get(13, "missing"),
          messages.get(14, "missing"),
          messages.get(15, "missing"),
          messages.get(16, "missing"),
          messages.get(17, "missing"),
          "present" if has_limit else "none",
          "none" if overlap_scripts == ["CharMakeNewDlg.bin"] else "unexpected",
          "absent" if main_exe_absent else "unknown",
          "disabled" if button_disabled and no_handler else "changed",
          "blocked" if not failures else "needs-review"))
print("INFO scripts=%d/%d decoded overlap_scripts=%d edit_size=%s" % (
    decoded_scripts, len(all_scripts), len(overlap_scripts),
    "present" if has_edit_size else "missing"))
sys.exit(1 if failures else 0)
