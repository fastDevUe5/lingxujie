"""Put the rendering features back after a capture run (the counterpart of Tools/render_clean.py).

The owner watches this viewport: leaving the editor in quiet mode would be changing their workspace. Every
value here is the engine default for this project; if one of them is later changed on purpose, update it
in both files.
"""

import unreal

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

SETTINGS = (
    ("r.AntiAliasingMethod", "4"),           # TSR
    ("r.DefaultFeature.AntiAliasing", "2"),
    ("r.DefaultFeature.MotionBlur", "1"),
    ("r.DefaultFeature.AutoExposure", "1"),
    ("r.DefaultFeature.Bloom", "1"),
    ("r.SSR.Quality", "3"),
    ("r.ContactShadows", "1"),
    ("r.Lumen.ScreenProbeGather.Temporal", "1"),
)

for name, value in SETTINGS:
    unreal.SystemLibrary.execute_console_command(world, "%s %s" % (name, value))

print("render: quiet mode off, defaults restored (%d console variables)" % len(SETTINGS))
