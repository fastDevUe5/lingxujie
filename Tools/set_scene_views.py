"""Give each front-end scene a sensible default viewport framing and save it with the map.

The editor remembers the last viewport transform per map, so setting it and saving the map is what makes the
scene open nicely instead of pointing at the horizon.

    bash Tools/uepy.sh Tools/set_scene_views.py
"""

import math

import unreal

# yaw 132 / pitch -6 at 420 cm around the stage centre - the same framing ALXJCharMakePawn uses, so the
# editor view and the in-game creation camera agree.
YAW = 132.0
PITCH = -6.0
DISTANCE = 420.0
TARGET = unreal.Vector(0.0, 0.0, 90.0)

VIEWS = {
    # Login: stand back from the stage so the title/button area has room in frame.
    "L_Login": (unreal.Vector(-700.0, -260.0, 240.0), unreal.Rotator(pitch=-8.0, yaw=12.0, roll=0.0)),
    # Creation and select share the character framing.
    "L_CharMake": (None, unreal.Rotator(pitch=PITCH, yaw=YAW, roll=0.0)),
    "L_CharSelect": (None, unreal.Rotator(pitch=PITCH, yaw=YAW, roll=0.0)),
}

yaw_rad = math.radians(YAW)
pitch_rad = math.radians(PITCH)
forward = unreal.Vector(math.cos(pitch_rad) * math.cos(yaw_rad),
                        math.cos(pitch_rad) * math.sin(yaw_rad),
                        math.sin(pitch_rad))
ORBIT_CAMERA = TARGET - forward * DISTANCE

levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
view = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

for name, (location, rotation) in VIEWS.items():
    path = "/Game/Maps/%s" % name
    if not levels.load_level(path):
        print("SKIP %s (not loadable)" % name)
        continue
    view.set_level_viewport_camera_info(location if location is not None else ORBIT_CAMERA, rotation)
    levels.save_current_level()
    now, rot = view.get_level_viewport_camera_info()
    print("%-12s camera %.0f/%.0f/%.0f yaw %.0f pitch %.0f saved" %
          (name, now.x, now.y, now.z, rot.yaw, rot.pitch))

# Leave the editor on the creation scene: that is the scene under work.
levels.load_level("/Game/Maps/L_CharMake")
print("editor left on /Game/Maps/L_CharMake")
