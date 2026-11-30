"""Place the creation preview in L_CharMake so the editor viewport shows it without PIE.

    bash Tools/uepy.sh Tools/build_charmake_preview.py

The creation character is otherwise spawned by the GameMode at runtime, which is why the editor viewport is
empty. This puts a real SkeletalMeshActor in the map (mesh/animation set in the editor, i.e. the same CDO-like
path the player uses) so the scene can be framed and previewed in place.
"""

import unreal

MAP = "/Game/Maps/L_CharMake"
MESH = ("/Game/Moxiang/Skeletal/Characters/m_character_stand/SkeletalMeshes/SK_ManImport/"
        "m_character_stand/SkeletalMeshes/SK_Man.SK_Man")
ANIM = ("/Game/Moxiang/Skeletal/Characters/m_character_stand/SkeletalMeshes/SK_ManImport/"
        "m_character_stand/SkeletalMeshes/SK_Manstand_default.SK_Manstand_default")
LABEL = "MX_CREATION_PREVIEW"
TAG = "CreationPreview"
SCALE = 1.743
ROLL = 90.0

# Hair and face are followers: the body is the leader and they reuse its pose. All creation skeletons were
# checked to have the same 95 bone names in the same order (2026-11-30), so leader pose is valid even though
# each import produced its own USkeleton asset.
FOLLOWERS = (
    ("MX_CREATION_HAIR", "CreationPreviewHair",
     "/Game/Moxiang/Skeletal/Creation/m_hair01/m_hair01/SkeletalMeshes/SK_CreationMHair01.SK_CreationMHair01"),
    ("MX_CREATION_FACE", "CreationPreviewFace",
     "/Game/Moxiang/Skeletal/Creation/m_face01/m_face01/SkeletalMeshes/SK_CreationMFace01.SK_CreationMFace01"),
)

levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
view = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

if not levels.load_level(MAP):
    raise SystemExit("cannot load %s" % MAP)

for actor in list(actors.get_all_level_actors()):
    if actor.get_actor_label() == LABEL or TAG in [str(t) for t in actor.tags]:
        actors.destroy_actor(actor)
        print("removed old %s" % actor.get_name())

mesh = unreal.load_object(None, MESH)
anim = unreal.load_object(None, ANIM)
if mesh is None:
    raise SystemExit("missing mesh %s" % MESH)

actor = actors.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0.0, 0.0, 0.0),
                                      unreal.Rotator(pitch=0.0, yaw=0.0, roll=ROLL))
if actor is None:
    raise SystemExit("could not spawn the preview actor")
actor.set_actor_label(LABEL)
actor.set_editor_property("tags", [unreal.Name(TAG)])

component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
component.set_skeletal_mesh_asset(mesh)
component.set_relative_scale3d(unreal.Vector(SCALE, SCALE, SCALE))
if anim is not None:
    component.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    component.set_animation(anim)
    component.play(True)

# Hair and face as pose followers of the body (SetLeaderPoseComponent, the official part composition).
for follower_label, follower_tag, follower_mesh_path in FOLLOWERS:
    for existing in list(actors.get_all_level_actors()):
        if existing.get_actor_label() == follower_label or follower_tag in [str(t) for t in existing.tags]:
            actors.destroy_actor(existing)
            print("removed old %s" % existing.get_name())

    follower_mesh = unreal.load_object(None, follower_mesh_path)
    if follower_mesh is None:
        print("MISSING follower mesh %s" % follower_mesh_path)
        continue
    follower = actors.spawn_actor_from_class(unreal.SkeletalMeshActor, unreal.Vector(0.0, 0.0, 0.0),
                                             unreal.Rotator(pitch=0.0, yaw=0.0, roll=ROLL))
    follower.set_actor_label(follower_label)
    follower.set_editor_property("tags", [unreal.Name(follower_tag)])
    follower_component = follower.get_component_by_class(unreal.SkeletalMeshComponent)
    follower_component.set_skeletal_mesh_asset(follower_mesh)
    follower_component.set_relative_scale3d(unreal.Vector(SCALE, SCALE, SCALE))
    follower_component.set_leader_pose_component(component)
    print("follower %s mesh=%s leader=%s" % (follower.get_name(), follower_mesh.get_name(),
                                             component.get_name()))

origin, extent = actor.get_actor_bounds(False)
print("preview %s at %s bounds_origin=%s extent=%s anim=%s" %
      (actor.get_name(), actor.get_actor_location(), origin, extent, anim.get_name() if anim else "MISSING"))

# --- panel: an instance of the native actor, whose widget component lives in the class CDO -----------------
for existing in list(actors.get_all_level_actors()):
    if existing.get_actor_label() == "MX_CREATION_PANEL" or "CreationPanel" in [str(t) for t in existing.tags]:
        actors.destroy_actor(existing)
        print("removed old panel %s" % existing.get_name())

panel_location = unreal.Vector(origin.x - 170.0, origin.y + 10.0, origin.z + 70.0)
panel = actors.spawn_actor_from_class(unreal.LXJCharMakePanelActor, panel_location,
                                      unreal.Rotator(pitch=0.0, yaw=-90.0, roll=0.0))
if panel is None:
    raise SystemExit("could not spawn LXJCharMakePanelActor (was the module rebuilt?)")
panel.set_actor_label("MX_CREATION_PANEL")
panel.set_editor_property("tags", [unreal.Name("CreationPanel")])
print("panel %s at %s rotation %s" % (panel.get_name(), panel.get_actor_location(),
                                      panel.get_actor_rotation()))

# Frame the character in the editor viewport: camera in front (-Y) looking at the mesh centre.
camera = unreal.Vector(origin.x, origin.y - max(520.0, extent.z * 4.0), origin.z + 30.0)
view.set_level_viewport_camera_info(camera, unreal.Rotator(pitch=-4.0, yaw=90.0, roll=0.0))
levels.save_current_level()
print("saved %s, camera %s" % (MAP, camera))
