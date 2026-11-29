"""Give each front-end scene a sensible default viewport framing and save it with the map.

Composition follows the creation screen itself: the camera faces the character, and the character sits slightly
left of centre so the right quarter of the frame stays free - that is where the $CHARMAKEDLG panel is drawn (学
owner's note, 2026-12-01: the default view should face the panel side, not orbit from behind).

    bash Tools/uepy.sh Tools/set_scene_views.py
"""

import unreal

# Character-facing composition: camera 420 cm in front of the stage on -Y, nudged +X so the figure lands left of
# centre, looking at chest height.
CHARACTER_CAMERA = unreal.Vector(70.0, -420.0, 140.0)
CHARACTER_LOOK = unreal.Rotator(pitch=-4.0, yaw=90.0, roll=0.0)

VIEWS = {
    # Login: stand back from the stage so the title/button area has room in frame.
    "L_Login": (unreal.Vector(-700.0, -260.0, 240.0), unreal.Rotator(pitch=-8.0, yaw=12.0, roll=0.0)),
    # Creation and select share the character framing (facing the character, panel side free).
    "L_CharMake": (CHARACTER_CAMERA, CHARACTER_LOOK),
    "L_CharSelect": (CHARACTER_CAMERA, CHARACTER_LOOK),
}

levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
view = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

for name, (location, rotation) in VIEWS.items():
    path = "/Game/Maps/%s" % name
    if not levels.load_level(path):
        print("SKIP %s (not loadable)" % name)
        continue
    view.set_level_viewport_camera_info(location, rotation)
    levels.save_current_level()
    now, rot = view.get_level_viewport_camera_info()
    print("%-12s camera %.0f/%.0f/%.0f yaw %.0f pitch %.0f saved" %
          (name, now.x, now.y, now.z, rot.yaw, rot.pitch))

levels.load_level("/Game/Maps/L_CharMake")
print("editor left on /Game/Maps/L_CharMake")
