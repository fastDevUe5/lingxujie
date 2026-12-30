"""LXJ-549: read-only evidence check for the creation panel's Cancel semantics and re-entry prefill.

The fixed CN2025 client has no main executable, so two flow details of the character creation
panel cannot be proven from fixed data: what `CM_CharCancelBtnFunc` does, and whether reopening
the creation panel with a committed character prefills the old definition. This tool collects
the fixed evidence behind the blocked verdict (no behavior change):

  * Assets/UI/char_make/CharMakeNewDlg.decoded.txt (decoded from the fixed
    client/Image/InterfaceScript/CharMakeNewDlg.bin):
      - `$BTN @취소 버튼`: `#ID CMID_CharCancel`, `#FUNC CM_CharCancelBtnFunc`, `#BTNTEXT 224`
      - `$BTN @만들기 버튼`: `#ID CMID_CharMake`, `#FUNC CM_CharMakeBtnFunc`, `#BTNTEXT 50`
      - `$EDITBOX @이름에디트` (`CMID_IDEDITBOX`): `#EDITSIZE 100 16`, no default-text field
      - `CMID_SexType` value static: no initial `#TEXT`
      - `CMID_ManHairType` `#ACTIVE 1` / `CMID_WomanHairType` `#ACTIVE 0`
      - `CMID_Height` / `CMID_Width` GUAGEBAR: `#GUAGECURVALUE 50`
  * client/Image/image_msg.bin decoded read-only through the research area's mhfile_codec:
    id 224 = 取消, 50 = 创建, 12 = 确定要删除该角色吗？ (character delete confirmation);
    no message pairs 取消 with 创建/角色/名字/名称 (no creation-cancel confirmation prompt).
  * all fixed InterfaceScript files: only CharMakeNewDlg.bin mentions the cancel / make hooks.
  * research Docs/capability-report.md: the main client executable is not in the installer.
  * project source (LXJ-724, owner ruling 2026-12-30): Cancel is bound to OnCancelClicked, whose
    body calls Flow->CancelCharMake() - CreationCancelled travels CharacterCreation ->
    CharacterSelect and the scene is reopened directly (the original CMID_CharCancel "close the
    dialog" behaviour, no 保存+重置 confirm box, no ResetSelection). LXJCreationWidget.cpp never
    reads GetCharacterDef / HasCharacterDef -> no prefill path. ULXJFlowSubsystem keeps the single
    committed definition.

    py Tools/char_cancel_prefill_evidence.py
    # expected:
    # CANCEL_PREFILL_EVIDENCE: PASS cancel=CMID_CharCancel/CM_CharCancelBtnFunc/text224=取消
    #   make=CMID_CharMake/CM_CharMakeBtnFunc/text50=创建 delete_confirm12=确定要删除该角色吗？
    #   cancel_confirm_msgs=0 editbox_default_text=0 cancel_scripts=1/220
    #   defaults=height50+width50+man_hair_active1 main_exe=absent
    #   project_cancel=CancelCharMake project_prefill=none verdict=owner_ruling_2026-12-30
    #
    # 2026-12-30 (LXJ-724): the research area's mhfile_codec now decodes all 220
    # InterfaceScript files (previously 155/220 with the same 220 files), so the
    # decode-count check now requires every fixed script to decode (220/220).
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
FLOW_HEADER = os.path.join(PROJECT, "Source", "LingXuJie", "LXJFlowSubsystem.h")
FLOW_SOURCE = os.path.join(PROJECT, "Source", "LingXuJie", "LXJFlowSubsystem.cpp")
EXPECTED_MESSAGES = {
    12: "确定要删除该角色吗？",
    50: "创建",
    224: "取消",
}
DEFAULT_TEXT_PATTERN = re.compile(r"#(TEXT|INITTEXT|DEFAULTTEXT|INITSTRING|DEFAULTSTRING)\b", re.I)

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

cancel = find_block(script, "BTN", "CMID_CharCancel")
check(cancel is not None, "CMID_CharCancel button block missing in CharMakeNewDlg.decoded.txt")
cancel = cancel or ""
has_cancel_func = "CM_CharCancelBtnFunc" in cancel
has_text224 = re.search(r"#BTNTEXT\s+224\b", cancel) is not None
check(has_cancel_func, "CM_CharCancelBtnFunc missing in the cancel button block")
check(has_text224, "#BTNTEXT 224 missing in the cancel button block")

make = find_block(script, "BTN", "CMID_CharMake")
check(make is not None, "CMID_CharMake button block missing in CharMakeNewDlg.decoded.txt")
make = make or ""
has_make_func = "CM_CharMakeBtnFunc" in make
has_text50 = re.search(r"#BTNTEXT\s+50\b", make) is not None
check(has_make_func, "CM_CharMakeBtnFunc missing in the make button block")
check(has_text50, "#BTNTEXT 50 missing in the make button block")

editbox = find_block(script, "EDITBOX", "CMID_IDEDITBOX")
check(editbox is not None, "CMID_IDEDITBOX block missing in CharMakeNewDlg.decoded.txt")
editbox = editbox or ""
has_edit_size = re.search(r"#EDITSIZE\s+100\s+16\b", editbox) is not None
editbox_default_fields = len(DEFAULT_TEXT_PATTERN.findall(editbox))
check(has_edit_size, "#EDITSIZE 100 16 missing in the name edit box block")
check(editbox_default_fields == 0,
      "name edit box unexpectedly has a default-text field: %r" % (editbox,))

sex = find_block(script, "STATIC", "CMID_SexType")
check(sex is not None, "CMID_SexType block missing in CharMakeNewDlg.decoded.txt")
sex_default_fields = len(DEFAULT_TEXT_PATTERN.findall(sex or ""))
check(sex_default_fields == 0,
      "CMID_SexType value static unexpectedly has an initial text field: %r" % (sex,))

man_hair = find_block(script, "STATIC", "CMID_ManHairType")
woman_hair = find_block(script, "STATIC", "CMID_WomanHairType")
check(man_hair is not None, "CMID_ManHairType block missing in CharMakeNewDlg.decoded.txt")
check(woman_hair is not None, "CMID_WomanHairType block missing in CharMakeNewDlg.decoded.txt")
man_hair_active = re.search(r"#ACTIVE\s+1\b", man_hair or "") is not None
woman_hair_active = re.search(r"#ACTIVE\s+0\b", woman_hair or "") is not None
check(man_hair_active, "CMID_ManHairType #ACTIVE 1 missing")
check(woman_hair_active, "CMID_WomanHairType #ACTIVE 0 missing")

height_bar = find_block(script, "GUAGEBAR", "CMID_Height")
width_bar = find_block(script, "GUAGEBAR", "CMID_Width")
check(height_bar is not None, "CMID_Height GUAGEBAR block missing in CharMakeNewDlg.decoded.txt")
check(width_bar is not None, "CMID_Width GUAGEBAR block missing in CharMakeNewDlg.decoded.txt")
height50 = re.search(r"#GUAGECURVALUE\s+50\b", height_bar or "") is not None
width50 = re.search(r"#GUAGECURVALUE\s+50\b", width_bar or "") is not None
check(height50, "CMID_Height #GUAGECURVALUE 50 missing")
check(width50, "CMID_Width #GUAGECURVALUE 50 missing")

messages = decode_messages()
for text_id, expected in sorted(EXPECTED_MESSAGES.items()):
    actual = messages.get(text_id)
    check(actual == expected, "image_msg id %d = %r != %r" % (text_id, actual, expected))
cancel_confirm = sorted(
    key for key, value in messages.items()
    if "取消" in value and any(word in value for word in ("创建", "角色", "名字", "名称")))
check(not cancel_confirm,
      "image_msg has creation-cancel confirmation messages: %r" % ([
          (key, messages[key]) for key in cancel_confirm],))

all_scripts = sorted(glob.glob(os.path.join(SCRIPTS, "*.bin")))
decoded_scripts = 0
cancel_scripts = []
make_scripts = []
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
    if text and ("CM_CharCancelBtnFunc" in text or "CMID_CharCancel" in text):
        cancel_scripts.append(os.path.basename(path))
    if text and ("CM_CharMakeBtnFunc" in text or "CMID_CharMake" in text):
        make_scripts.append(os.path.basename(path))
check(cancel_scripts == ["CharMakeNewDlg.bin"],
      "cancel hook found in unexpected scripts: %r" % (cancel_scripts,))
check(make_scripts == ["CharMakeNewDlg.bin"],
      "make hook found in unexpected scripts: %r" % (make_scripts,))
check(decoded_scripts == len(all_scripts) == 220,
      "interface script decode count changed: %d/%d (expected 220/220)" % (
          decoded_scripts, len(all_scripts)))

report_text = open(REPORT, encoding="utf-8").read() if os.path.exists(REPORT) else ""
main_exe_absent = "主客户端可执行体不在安装包内" in report_text
check(main_exe_absent, "capability-report.md no longer states the main executable is absent")

source = open(SOURCE, encoding="utf-8").read()
cancel_match = re.search(r"void ULXJCreationWidget::OnCancelClicked\(\)\s*\{(.*?)\n\}", source, re.S)
cancel_body_text = cancel_match.group(1) if cancel_match else ""
cancel_code_text = re.sub(r"//[^\n]*", "", cancel_body_text)
cancel_body = ("Flow->CancelCharMake();" in cancel_code_text
               and "ResetSelection" not in cancel_code_text)
cancel_bound = "Cancel->OnClicked.AddDynamic(this, &ULXJCreationWidget::OnCancelClicked);" in source
no_prefill = "GetCharacterDef" not in source and "HasCharacterDef" not in source
check(cancel_body, "OnCancelClicked body is not Flow->CancelCharMake() (or still calls ResetSelection)")
check(cancel_bound, "Cancel button is no longer bound to OnCancelClicked")
check(no_prefill, "LXJCreationWidget.cpp now references GetCharacterDef / HasCharacterDef")
flow_header = open(FLOW_HEADER, encoding="utf-8").read() if os.path.exists(FLOW_HEADER) else ""
flow_store = "GetCharacterDef()" in flow_header and "HasCharacterDef()" in flow_header
check(flow_store, "LXJFlowSubsystem.h no longer exposes GetCharacterDef/HasCharacterDef")
flow_source = open(FLOW_SOURCE, encoding="utf-8").read() if os.path.exists(FLOW_SOURCE) else ""
flow_cancel = ("ULXJFlowSubsystem::CancelCharMake()" in flow_source
               and "AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::CreationCancelled" in flow_source
               and "TravelTo(SelectMap());" in flow_source)
check(flow_cancel, "LXJFlowSubsystem::CancelCharMake (CreationCancelled + TravelTo(SelectMap)) missing")

status = "PASS" if not failures else "FAIL"
print("CANCEL_PREFILL_EVIDENCE: %s cancel=%s/%s/text224=%s make=%s/%s/text50=%s delete_confirm12=%s "
      "cancel_confirm_msgs=%d editbox_default_text=%d cancel_scripts=%d/%d defaults=%s main_exe=%s "
      "project_cancel=%s project_prefill=%s verdict=%s" % (
          status,
          "CMID_CharCancel" if cancel else "missing",
          "CM_CharCancelBtnFunc" if has_cancel_func else "missing",
          messages.get(224, "missing"),
          "CMID_CharMake" if make else "missing",
          "CM_CharMakeBtnFunc" if has_make_func else "missing",
          messages.get(50, "missing"),
          messages.get(12, "missing"),
          len(cancel_confirm),
          editbox_default_fields,
          len(cancel_scripts), decoded_scripts,
          "height50+width50+man_hair_active1"
          if height50 and width50 and man_hair_active else "changed",
          "absent" if main_exe_absent else "unknown",
          "CancelCharMake" if cancel_body and cancel_bound and flow_cancel else "changed",
          "none" if no_prefill else "present",
          "owner_ruling_2026-12-30" if not failures else "needs-review"))
print("INFO scripts=%d/%d decoded cancel_scripts=%d make_scripts=%d edit_size=%s sex_default_text=%d "
      "woman_hair_active0=%s gauge_max=%s" % (
          decoded_scripts, len(all_scripts), len(cancel_scripts), len(make_scripts),
          "present" if has_edit_size else "missing",
          sex_default_fields,
          "yes" if woman_hair_active else "no",
          (re.search(r"#GUAGEMAXVALUE\s+(\d+)", height_bar or "")
           or re.match(r"()", "")).group(1)))
sys.exit(1 if failures else 0)
