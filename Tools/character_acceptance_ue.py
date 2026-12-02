"""Acquire fresh official CPU-skinning data without the automation controller."""
import json
import os
import unreal

ROOT = "C:/Users/tk/Desktop/lingxujie"
OUT = ROOT + "/Saved/UpperBodySkinning/ue_lod0_t0.json"
if os.path.exists(OUT):
    os.remove(OUT)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
assert world is not None, "editor world is required"
unreal.SystemLibrary.execute_console_command(world, "LingXuJie.DumpUpperBodySkinning")
assert os.path.isfile(OUT), "direct skinning command did not write " + OUT
with open(OUT, encoding="utf-8") as handle:
    data = json.load(handle)
assert data["status"] == "ok"
assert data["mesh_name"] == "SK_Character_Replica112", data["mesh_path"]
assert data["bone_count"] == 112, data["bone_count"]
assert data["render_vertex_count"] > 0
print("ACQUISITION_JSON", json.dumps({
    "mesh": data["mesh_name"], "bones": data["bone_count"],
    "render_vertices": data["render_vertex_count"], "path": OUT}))
print("RESULT: fresh official CPU skinning acquired")
