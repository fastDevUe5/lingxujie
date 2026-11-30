"""Frame the creation scene on the actual preview actor and save it with L_CharMake only.

The camera is derived from the preview actor's mesh bounds, never from hard-coded coordinates: the creation
base and the merged player mesh sit at different offsets, and a fixed camera is how the viewport ended up
pointing at empty space (owner, 2026-11-30). The character is placed slightly left of centre so the right
quarter of the frame stays free for the panel.

    bash Tools/uepy.sh Tools/set_charmake_view.py
"""

import unreal

SCENE = "L_CharMake"
PREVIEW_TAG = "CreationPreview"

levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
view = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

path = "/Game/Maps/%s" % SCENE
if not levels.load_level(path):
    print("SKIP %s (not loadable)" % SCENE)
    raise SystemExit(1)

target = None
for actor in actors.get_all_level_actors():
    if PREVIEW_TAG in [str(tag) for tag in actor.tags]:
        target = actor
        break

if target is None:
    print("no actor tagged %s in %s - run Tools/build_charmake_preview.py first" % (PREVIEW_TAG, SCENE))
    raise SystemExit(1)

origin, extent = target.get_actor_bounds(False)
height = max(extent.z * 2.0, 100.0)
distance = max(height * 1.8, 420.0)

# Aim to screen-right of the character so it lands left of centre. With yaw 90 (forward +Y) the camera's
# right axis is -X, so screen-right is -X; the old +X aim put the panel on the left.
look_at = origin + unreal.Vector(-height * 0.35, 0.0, 0.0)
camera = look_at + unreal.Vector(0.0, -distance, height * 0.1)
rotation = unreal.MathLibrary.find_look_at_rotation(camera, look_at)

view.set_level_viewport_camera_info(camera, rotation)
levels.save_current_level()
now, rot = view.get_level_viewport_camera_info()
print("%s preview %s bounds_origin=%s extent=%s" % (SCENE, target.get_name(), origin, extent))
print("%s camera %.0f/%.0f/%.0f yaw %.0f pitch %.0f saved" %
      (SCENE, now.x, now.y, now.z, rot.yaw, rot.pitch))
