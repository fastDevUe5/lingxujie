"""LXJ-597/770: run the C++ roster-driven select-seat check in the live L_CharSelect PIE world.

Run inside the editor while PIE is active on L_CharSelect:
    bash Tools/uepy.sh Tools/select_char_check.py
Expected without characters: SELECT_CHAR: PASS seats=0 roster=0 actors=0 names= materials=0/0
Expected with N characters:  SELECT_CHAR: PASS seats=N roster=N actors=3N names=.. materials=../..
Each roster entry gets exactly one base+hair+face trio on its seat (some sit on blue-cloth stools,
seat 2 sits on the floor mat in the centre aisle); no ambient guests and no standing duplicate.
LXJ-770: the playing Sel clip depends on the selection state - the selected slot loops
SelNAfterstop (or plays the one-shot SelNAfter), every other slot loops SelNBefore (or the
one-shot SelNBack); the per-seat INFO line prints clip= (playing) and expected= (base loop).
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
