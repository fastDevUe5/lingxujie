"""Add wind (SimpleGrassWind) to the leaf materials.

The client animated bamboo with bones; UE5's equivalent is a World Position Offset wind function
on the material, which costs nothing per instance and works for static meshes.

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/add_grass_wind.py").read())
"""

import unreal

MAT = "/Game/Moxiang/Props/Materials"
FUNCTION = "/Engine/Functions/Engine_MaterialFunctions01/WorldPositionOffset/SimpleGrassWind"
INTENSITY = 12.0
WEIGHT = 0.6
SPEED = 1.0


def add_wind(material, function):
    library = unreal.MaterialEditingLibrary
    call = library.create_material_expression(
        material, unreal.MaterialExpressionMaterialFunctionCall, -300, 320)
    call.set_editor_property("material_function", function)
    constants = []
    for index, (row, value) in enumerate(((320, INTENSITY), (400, WEIGHT), (480, SPEED))):
        constant = library.create_material_expression(
            material, unreal.MaterialExpressionConstant, -520, row)
        constant.set_editor_property("r", value)
        constants.append(constant)
    names = ("WindIntensity", "WindWeight", "WindSpeed")
    connected = 0
    for constant, name in zip(constants, names):
        try:
            if library.connect_material_expressions(constant, "", call, name):
                connected += 1
        except Exception:  # noqa: BLE001 - names differ between engine versions
            pass
    library.connect_material_property(call, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    library.recompile_material(material)
    return connected


def main():
    function = unreal.EditorAssetLibrary.load_asset(FUNCTION)
    if function is None:
        print("SimpleGrassWind not found")
        return
    names = [a for a in unreal.EditorAssetLibrary.list_assets(MAT, recursive=False, include_folder=False)]
    leaf = [a for a in names if any(k in str(a).lower() for k in ("grass", "leaf", "leaves", "branch"))]
    done = 0
    for path in leaf:
        material = unreal.EditorAssetLibrary.load_asset(path)
        if material is None:
            continue
        try:
            if material.get_editor_property("blend_mode") != unreal.BlendMode.BLEND_MASKED:
                continue
        except Exception:  # noqa: BLE001
            continue
        connected = add_wind(material, function)
        unreal.EditorAssetLibrary.save_asset(path)
        done += 1
        if done <= 3:
            print("  %-50s inputs wired %d" % (material.get_name(), connected))
    print("materials given wind:", done)


main()
