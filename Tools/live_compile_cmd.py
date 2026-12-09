"""Ask the running editor's Live Coding module to compile, through its own console command.

Why not Ctrl+Alt+F11: the hot key is a RawInput message window (LiveCodingModule2.cpp:119-139), so a
synthetic keybd_event from a script never produces WM_INPUT and the hot key does not fire. The module
registers an async console command for exactly this case (LiveCodingModule.cpp:430-435).

`LiveCoding.CompileSync` also exists (LiveCodingModule.cpp:437) but it blocks the game thread until the
patch is applied, which is the wrong trade for an editor that should keep running.

    bash Tools/uepy.sh Tools/live_compile_cmd.py
"""

import unreal

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if world is None:
    print("RESULT: no editor world (is the editor running?)")
    raise SystemExit(2)

unreal.SystemLibrary.execute_console_command(world, "LiveCoding.Compile")
print("RESULT: LiveCoding.Compile requested (async)")
