"""Turn off the rendering features that make frame comparison noisy, before a capture run.

Epic's Screenshot Comparison Tool has a "Disable Noisy Rendering Features" option that turns off
anti-aliasing, motion blur, screen-space reflections, eye adaptation and contact shadows, "because these
features contribute a lot of noise in the final rendered image if you're explicitly looking for changes".
Our own comparison hit exactly that: two captures of an unchanged scene differed by mean 8.7 (NEXT-SESSION
305). This applies the same idea with console variables, so the two sides of a comparison differ only by
what actually changed.

Always pair with Tools/render_restore.py - these are global console variables in the running editor, and
the owner is looking at that viewport.
"""

import unreal

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

SETTINGS = (
    ("r.AntiAliasingMethod", "0"),          # no TAA/TSR: the largest single source of per-pixel jitter
    ("r.DefaultFeature.AntiAliasing", "0"),
    ("r.DefaultFeature.MotionBlur", "0"),
    ("r.DefaultFeature.AutoExposure", "0"),  # fixed exposure: stops the whole frame drifting in brightness
    ("r.DefaultFeature.Bloom", "1"),         # bloom is deterministic, keep the look
    ("r.SSR.Quality", "0"),
    ("r.ContactShadows", "0"),
    ("r.Lumen.ScreenProbeGather.Temporal", "0"),
)

for name, value in SETTINGS:
    unreal.SystemLibrary.execute_console_command(world, "%s %s" % (name, value))

print("render: quiet mode on (%d console variables)" % len(SETTINGS))
print("  " + ", ".join("%s=%s" % (name.replace("r.", ""), value) for name, value in SETTINGS))
