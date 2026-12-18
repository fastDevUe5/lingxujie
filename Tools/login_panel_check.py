"""LXJ-523: run the C++ login-panel check in the live L_Login PIE world and print its report.

Run inside the editor while PIE is active on L_Login:
    bash Tools/uepy.sh Tools/login_panel_check.py
Expected: LOGIN_PANEL: PASS failures=0
"""

import os

import unreal

REPORT = os.path.join(unreal.Paths.project_saved_dir(), "scratch", "login_panel_check.txt")

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
if world is None:
    print("LOGIN_PANEL: FAIL no PIE world (start PIE on L_Login first)")
else:
    if os.path.exists(REPORT):
        os.remove(REPORT)
    unreal.SystemLibrary.execute_console_command(world, "LingXuJie.LoginPanelCheck")
    if os.path.exists(REPORT):
        with open(REPORT, "r", encoding="utf-8") as handle:
            text = handle.read()
        print(text.replace("\n", " | "))
    else:
        print("LOGIN_PANEL: FAIL report file not written")
