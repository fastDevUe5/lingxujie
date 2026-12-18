"""LXJ-543: read-only evidence for the front-end button click sounds (#BTNCLICKSOUND).

Fixed CN2025 UI scripts name a SoundList id on some buttons:

  * Assets/UI/char_make/CharMakeNewDlg.decoded.txt: the 8 active option arrows
    (CMID_SexLeft/Right, CMID_HairLeft/Right, CMID_FaceLeft/Right, CMID_WeaponLeft/Right)
    have #BTNCLICKSOUND 55; CMID_CharMake / CMID_CharCancel / CMID_OverlapCheck have none.
  * Assets/UI/char_login/IDDlg.decoded.txt: MT_OKBTN #BTNCLICKSOUND 53, MT_ENDBTN #BTNCLICKSOUND 54.
  * Assets/UI/char_select/CharSelectDlg.decoded.txt: no #BTNCLICKSOUND at all.

SoundList.bin (client/Sound/SoundList.bin, CMHFile decoded read-only through the research
area's mhfile_codec) maps 55 -> interface\\IN_Ch_up.wav, 53 -> interface\\IN_button_OK.wav,
54 -> interface\\IN_button_Cancel.wav. Those WAVs were imported by LXJ-455 as
/Game/Replica/Audio/Loose/interface/{in_ch_up,in_button_ok,in_button_cancel}.

    py Tools/frontend_button_sound_evidence.py
    # expected:
    # UI_SOUND_EVIDENCE: PASS make_arrows=8x55->interface/IN_Ch_up.wav
    #   login_ok=53->interface/IN_button_OK.wav login_cancel=54->interface/IN_button_Cancel.wav
    #   make_other=0 select=0 assets=3/3
"""

import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESEARCH = r"C:\Users\tk\Desktop\moxiang-study"
DECODED = {
    "make": os.path.join(PROJECT, "Assets", "UI", "char_make", "CharMakeNewDlg.decoded.txt"),
    "login": os.path.join(PROJECT, "Assets", "UI", "char_login", "IDDlg.decoded.txt"),
    "select": os.path.join(PROJECT, "Assets", "UI", "char_select", "CharSelectDlg.decoded.txt"),
}
SOUNDLIST = os.path.join(RESEARCH, "client", "Sound", "SoundList.bin")
MAKE_ARROWS = {
    "CMID_SexLeft": 55, "CMID_SexRight": 55,
    "CMID_HairLeft": 55, "CMID_HairRight": 55,
    "CMID_FaceLeft": 55, "CMID_FaceRight": 55,
    "CMID_WeaponLeft": 55, "CMID_WeaponRight": 55,
}
EXPECTED_FILES = {
    55: ("interface\\IN_Ch_up.wav", "in_ch_up"),
    53: ("interface\\IN_button_OK.wav", "in_button_ok"),
    54: ("interface\\IN_button_Cancel.wav", "in_button_cancel"),
}

failures = []


def check(condition, message):
    if not condition:
        failures.append(message)
        print("FAIL", message)


def parse_buttons(path):
    lines = [line for line in open(path, encoding="utf-8").read().splitlines()
             if not line.lstrip().startswith("@")]
    text = "\n".join(lines)
    buttons = {}
    for match in re.finditer(r"\$BTN[^{]*\{([^}]*)\}", text, re.S):
        body = match.group(1)
        ident = re.search(r"#ID\s+(\S+)", body)
        sound = re.search(r"#BTNCLICKSOUND\s+(\d+)", body)
        if ident:
            buttons[ident.group(1)] = int(sound.group(1)) if sound else None
    return buttons


make = parse_buttons(DECODED["make"])
login = parse_buttons(DECODED["login"])
select_raw = open(DECODED["select"], encoding="utf-8").read()
select_active = [line for line in select_raw.splitlines() if not line.lstrip().startswith("@")]
select_sounds = [line.strip() for line in select_active if "#BTNCLICKSOUND" in line]

make_with_sound = {name: sound for name, sound in make.items() if sound is not None}
check(make_with_sound == MAKE_ARROWS,
      "CharMakeNewDlg active #BTNCLICKSOUND buttons %r != %r" % (make_with_sound, MAKE_ARROWS))
for name in ("CMID_CharMake", "CMID_CharCancel", "CMID_OverlapCheck"):
    check(name in make and make[name] is None,
          "%s should exist in CharMakeNewDlg with no #BTNCLICKSOUND" % name)
check(login == {"MT_OKBTN": 53, "MT_ENDBTN": 54},
      "IDDlg buttons %r != MT_OKBTN 53 / MT_ENDBTN 54" % (login,))
check(not select_sounds, "CharSelectDlg unexpectedly has #BTNCLICKSOUND lines: %r" % (select_sounds,))

tools = os.path.join(RESEARCH, "Tools")
if tools not in sys.path:
    sys.path.insert(0, tools)
from mhfile_codec import decode_record  # noqa: E402 - research codec, read only

status, reason, info, decoded = decode_record(open(SOUNDLIST, "rb").read())
check(status == "decoded" and decoded is not None, "SoundList.bin not decoded: %s %s" % (status, reason))
rows = {}
for line in (decoded.decode("gbk", errors="strict") if decoded else "").splitlines():
    parts = line.split("\t")
    if parts and parts[0].strip().isdigit():
        rows[int(parts[0].strip())] = parts[1].strip() if len(parts) > 1 else ""
for sound_id, (expected_path, _) in sorted(EXPECTED_FILES.items()):
    actual = rows.get(sound_id)
    check(actual == expected_path, "SoundList id %d = %r != %r" % (sound_id, actual, expected_path))

assets_ok = 0
for sound_id, (wav_path, asset_stem) in sorted(EXPECTED_FILES.items()):
    source = os.path.join(RESEARCH, "client", "Sound", wav_path.replace("\\", os.sep))
    check(os.path.exists(source), "fixed wav missing: %s" % source)
    asset = os.path.join(PROJECT, "Content", "Replica", "Audio", "Loose", "interface", asset_stem + ".uasset")
    if os.path.exists(asset):
        assets_ok += 1
    else:
        check(False, "imported SoundWave asset missing: %s" % asset)

status = "PASS" if not failures else "FAIL"
make_other_sounds = len([name for name, sound in make.items()
                         if sound is not None and name not in MAKE_ARROWS])
print("UI_SOUND_EVIDENCE: %s make_arrows=%dx55->%s login_ok=53->%s login_cancel=54->%s make_other=%d select=%d assets=%d/%d" % (
    status,
    len(make_with_sound), rows.get(55, "missing"),
    rows.get(53, "missing"), rows.get(54, "missing"),
    make_other_sounds, len(select_sounds), assets_ok, len(EXPECTED_FILES)))
print("INFO login_buttons=%d make_buttons=%d" % (len(login), len(make)))
sys.exit(1 if failures else 0)
