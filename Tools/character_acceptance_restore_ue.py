"""Restore every replica material section and the real character viewport."""
import json
import unreal

ROOT = "C:/Users/tk/Desktop/lingxujie"
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
targets = []
for actor in actors.get_all_level_actors():
    for component in actor.get_components_by_class(unreal.SkeletalMeshComponent):
        mesh = component.get_skeletal_mesh_asset()
        if mesh is not None and mesh.get_name() == "SK_Character_Replica112":
            targets.append(component)
assert len(targets) == 1, "expected one Replica112 component, got %d" % len(targets)
component = targets[0]
component.show_all_material_sections(0)
visibility = [component.is_material_section_shown(i, 0)
              for i in range(component.get_num_materials())]
assert all(visibility), visibility
view = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
view.set_level_viewport_camera_info(
    unreal.Vector(-29.0, -265.0, 116.0), unreal.Rotator(pitch=-6.0, yaw=90.0, roll=0.0))
location, rotation = view.get_level_viewport_camera_info()
result = {"mesh": component.get_skeletal_mesh_asset().get_name(),
          "sections": visibility,
          "camera_location": [location.x, location.y, location.z],
          "camera_rotation": [rotation.pitch, rotation.yaw, rotation.roll]}
print("VIEWPORT_JSON", json.dumps(result))
print("RESULT: character sections and viewport restored")
