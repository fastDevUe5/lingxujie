"""Add a high-frequency detail layer to the ground tile materials.

Docs/UE5-MATERIALS.md records the diagnosis from the earlier ground pass: the blocky look is not a
tiling mistake, it is a resolution problem, and the fix that worked was an extra layer that repeats
the tile many times. Each cell quad only shows its 64x64 texture once across 200 cm, so the ground
reads as flat colour patches; sampling the same texture again at 128 cm intervals puts the grain
back at a scale the eye sees.

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/add_ground_detail.py").read())
"""

import unreal

MAT_DIR = "/Game/Moxiang/Props/Materials"
DETAIL_PERIOD = 128.0          # centimetres per detail repeat
DETAIL_STRENGTH = 0.45         # 0 = flat, 1 = fully replaces the base colour


def find_texture_sample(material, library):
    for node in library.get_material_expressions(material):
        if node.get_class().get_name() == "MaterialExpressionTextureSample":
            texture = node.get_editor_property("texture")
            if texture is not None:
                return texture
    return None


def main():
    library = unreal.MaterialEditingLibrary
    names = [a for a in unreal.EditorAssetLibrary.list_assets(MAT_DIR, recursive=False, include_folder=False)
             if "tile_" in str(a).lower()]
    done = 0
    for path in names:
        material = unreal.EditorAssetLibrary.load_asset(path)
        if material is None:
            continue
        texture = find_texture_sample(material, library)
        if texture is None:
            continue
        base = library.get_material_property_input_node(material, unreal.MaterialProperty.MP_BASE_COLOR)
        if base is None:
            continue

        world = library.create_material_expression(material, unreal.MaterialExpressionWorldPosition, -1400, 620)
        period = library.create_material_expression(material, unreal.MaterialExpressionConstant, -1400, 720)
        period.set_editor_property("r", DETAIL_PERIOD)
        divide = library.create_material_expression(material, unreal.MaterialExpressionDivide, -1200, 620)
        library.connect_material_expressions(world, "", divide, "A")
        library.connect_material_expressions(period, "", divide, "B")

        mask = library.create_material_expression(material, unreal.MaterialExpressionComponentMask, -1050, 620)
        mask.set_editor_property("r", True)
        mask.set_editor_property("g", True)
        mask.set_editor_property("b", False)
        mask.set_editor_property("a", False)
        library.connect_material_expressions(divide, "", mask, "")

        detail = library.create_material_expression(material, unreal.MaterialExpressionTextureSample, -880, 620)
        detail.set_editor_property("texture", texture)
        library.connect_material_expressions(mask, "", detail, "UVs")

        strength = library.create_material_expression(material, unreal.MaterialExpressionConstant, -880, 720)
        strength.set_editor_property("r", DETAIL_STRENGTH)
        lerp = library.create_material_expression(material, unreal.MaterialExpressionLinearInterpolate, -700, 620)
        one = library.create_material_expression(material, unreal.MaterialExpressionConstant3Vector, -880, 820)
        one.set_editor_property("constant", unreal.LinearColor(1.0, 1.0, 1.0, 1.0))
        library.connect_material_expressions(one, "", lerp, "A")          # keep the base brightness
        library.connect_material_expressions(detail, "RGB", lerp, "B")   # detail colour
        library.connect_material_expressions(strength, "", lerp, "Alpha")

        combine = library.create_material_expression(material, unreal.MaterialExpressionMultiply, -480, 400)
        library.connect_material_expressions(base, "", combine, "A")
        library.connect_material_expressions(lerp, "", combine, "B")
        library.connect_material_property(combine, "", unreal.MaterialProperty.MP_BASE_COLOR)

        library.recompile_material(material)
        unreal.EditorAssetLibrary.save_asset(path)
        done += 1
    print("tile materials with a detail layer: %d" % done)


main()
