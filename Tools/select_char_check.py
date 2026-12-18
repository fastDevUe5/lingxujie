"""LXJ-539: run the C++ select-character check in the live L_CharSelect PIE world and print its report.

Run inside the editor while PIE is active on L_CharSelect:
    bash Tools/uepy.sh Tools/select_char_check.py
Expected without a committed character: SELECT_CHAR: PASS no_def actors=0
Expected with a committed character:    SELECT_CHAR: PASS actors=3|4 name=.. sex=.. hair=.. face=..
    weapon=.. clip=stand_default feet=0.0 yaw=267.1 scale=(..) materials=../..  (inn spot 3160,-1880,0)
"""

import os

import unreal

REPORT = os.path.join(unreal.Paths.project_saved_dir(), "scratch", "select_char_check.txt")

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
if world is None:
    print("SELECT_CHAR: FAIL no PIE world (start PIE on L_CharSelect first)")
else:
    if os.path.exists(REPORT):
        os.remove(REPORT)
    unreal.SystemLibrary.execute_console_command(world, "LingXuJie.SelectCharCheck")
    if os.path.exists(REPORT):
        with open(REPORT, "r", encoding="utf-8") as handle:
            text = handle.read()
        print(text.replace("\n", " | "))
    else:
        print("SELECT_CHAR: FAIL report file not written")
