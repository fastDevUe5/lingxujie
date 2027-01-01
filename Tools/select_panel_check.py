"""LXJ-521: run the C++ select-panel check in the live L_CharSelect PIE world and print its report.

Run inside the editor while PIE is active on L_CharSelect:
    bash Tools/uepy.sh Tools/select_panel_check.py
Expected: SELECT_PANEL: PASS failures=0
LXJ-782: list rows are standpoint slots 0..4 (reference MT_FIRSTCHOSEBTN+standpoint); an empty
standpoint keeps its row blank and disabled.
"""

import os

import unreal

REPORT = os.path.join(unreal.Paths.project_saved_dir(), "scratch", "select_panel_check.txt")

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
if world is None:
    print("SELECT_PANEL: FAIL no PIE world (start PIE on L_CharSelect first)")
else:
    if os.path.exists(REPORT):
        os.remove(REPORT)
    unreal.SystemLibrary.execute_console_command(world, "LingXuJie.SelectPanelCheck")
    if os.path.exists(REPORT):
        with open(REPORT, "r", encoding="utf-8") as handle:
            text = handle.read()
        print(text.replace("\n", " | "))
    else:
        print("SELECT_PANEL: FAIL report file not written")
