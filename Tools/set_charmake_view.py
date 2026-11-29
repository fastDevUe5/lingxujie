"""Set the creation scene's default viewport framing and save it with L_CharMake only.

This is the normal development path while the creation screen is being built: one scene, one camera, no
loading of L_Login / L_CharSelect just to set their cameras (owner, 2026-11-30: scenes are independent and
the editor should stay in the scene being worked on).

    bash Tools/uepy.sh Tools/set_charmake_view.py
"""

import unreal

SCENE = "L_CharMake"
CAMERA = unreal.Vector(70.0, -420.0, 140.0)
LOOK = unreal.Rotator(pitch=-4.0, yaw=90.0, roll=0.0)

levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
view = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

path = "/Game/Maps/%s" % SCENE
if not levels.load_level(path):
    print("SKIP %s (not loadable)" % SCENE)
    raise SystemExit(1)

view.set_level_viewport_camera_info(CAMERA, LOOK)
levels.save_current_level()
now, rot = view.get_level_viewport_camera_info()
print("%s camera %.0f/%.0f/%.0f yaw %.0f pitch %.0f saved" %
      (SCENE, now.x, now.y, now.z, rot.yaw, rot.pitch))
