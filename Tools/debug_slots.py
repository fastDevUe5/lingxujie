"""Colour-code the character's material slots so a screenshot identifies each part unambiguously.

The repeated mistake in this project was guessing which slot was the front panel, a sleeve, or
the skirt, then flipping the wrong UV. This script gives slots 5-10 six distinct debug colours and
prints the slot -> colour table. It creates the debug materials only when they do not exist, so it
does not spam the log with failed load_object calls.

    bash Tools/uepy.sh Tools/debug_slots.py

Then capture the viewport with MCP CaptureViewport. Every visible colour maps to exactly one slot.
"""

import unreal

ACTOR_LABEL = "MX_CREATION_PREVIEW"
SLOTS = (5, 6, 7, 8, 9, 10)
MAT_DIR = "/Game/Moxiang/Skeletal/Characters/m_character_stand/Materials"
COLORS = (
    ("M_DebugRed", (1.0, 0.0, 0.0)),
    ("M_DebugGreen2", (0.0, 1.0, 0.0)),
    ("M_DebugBlue", (0.0, 0.2, 1.0)),
    ("M_DebugYellow", (1.0, 1.0, 0.0)),
    ("M_DebugMagenta", (1.0, 0.0, 1.0)),
    ("M_DebugCyan", (0.0, 1.0, 1.0)),
)


def ensure_material(name, rgb):
    path = MAT_DIR + "/" + name + "." + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_object(None, path)
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    library = unreal.MaterialEditingLibrary
    color = library.create_material_expression(material, unreal.MaterialExpressionVectorParameter, -400, 0)
    color.set_editor_property("parameter_name", "Color")
    color.set_editor_property("default_value", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1.0))
    library.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_OPAQUE)
    usage = unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH
    if not library.has_material_usage(material, usage):
        library.set_material_usage(material, usage)
    unreal.EditorAssetLibrary.save_loaded_asset(material)
    library.recompile_material(material)
    return material


def find_actor():
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for actor in actors.get_all_level_actors():
        if actor.get_actor_label() == ACTOR_LABEL:
            return actor
    return None


actor = find_actor()
if actor is None:
    print("ERROR: no actor labelled %s in the current level" % ACTOR_LABEL)
    print("RESULT: FAIL")
    raise SystemExit(1)

component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
materials = [ensure_material(name, rgb) for name, rgb in COLORS]
for slot, material in zip(SLOTS, materials):
    component.set_material(slot, material)
    print("slot %d -> %s" % (slot, material.get_name()))
print("RESULT: OK")
