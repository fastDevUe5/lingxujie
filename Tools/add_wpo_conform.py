"""Conform a merged bucket to the terrain with a World Position Offset gap mask.

A bucket holds hundreds of objects, so there is no per-object pivot to snap. Instead this measures,
per vertex, how far it sits above the terrain: a floating pillar base is 200 cm up, a grounded base
is ~0, and a pillar top is far above. Pulling down only the band 0..250 cm lands the floating bases
without touching the grounded ones (offset 0) or the tops (out of band).

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/add_wpo_conform.py").read())
"""

import unreal

HEIGHT = "/Game/Moxiang/T_HeightField17"
WORLD_CM = 51200.0
HEIGHT_CM = 9269.0
BAND_LOW = 150.0      # ignore vertices this close to the ground (already seated)
BAND_HIGH = 265.0    # ignore anything higher than this (it is structure, not a base)
FEATHER = 20.0


def main(material_path):
    library = unreal.MaterialEditingLibrary
    material = unreal.EditorAssetLibrary.load_asset(material_path)
    height = unreal.EditorAssetLibrary.load_asset(HEIGHT)
    if material is None or height is None:
        print("missing material or height texture")
        return

    def constant(x, y, value, vector=False):
        klass = unreal.MaterialExpressionConstant3Vector if vector else unreal.MaterialExpressionConstant
        node = library.create_material_expression(material, klass, x, y)
        if vector:
            node.set_editor_property("constant", unreal.LinearColor(value, value, value, 1.0))
        else:
            node.set_editor_property("r", value)
        return node

    def mask(node, r=False, g=False, b=False):
        out = library.create_material_expression(material, unreal.MaterialExpressionComponentMask, -1, -1)
        out.set_editor_property("r", r)
        out.set_editor_property("g", g)
        out.set_editor_property("b", b)
        out.set_editor_property("a", False)
        library.connect_material_expressions(node, "", out, "")
        return out

    world = library.create_material_expression(material, unreal.MaterialExpressionWorldPosition, -2200, 900)
    xy = mask(world, r=True, g=True)
    divide = library.create_material_expression(material, unreal.MaterialExpressionDivide, -2000, 900)
    library.connect_material_expressions(xy, "", divide, "A")
    library.connect_material_expressions(constant(-2050, 1000, WORLD_CM), "", divide, "B")
    sample = library.create_material_expression(material, unreal.MaterialExpressionTextureSample, -1850, 900)
    sample.set_editor_property("texture", height)
    library.connect_material_expressions(divide, "", sample, "UVs")
    scale = library.create_material_expression(material, unreal.MaterialExpressionMultiply, -1650, 900)
    library.connect_material_expressions(sample, "R", scale, "A")
    library.connect_material_expressions(constant(-1850, 1000, HEIGHT_CM), "", scale, "B")

    z = mask(world, b=True)
    gap = library.create_material_expression(material, unreal.MaterialExpressionSubtract, -1450, 900)
    library.connect_material_expressions(z, "", gap, "A")
    library.connect_material_expressions(scale, "", gap, "B")

    # rising edge: 0 at the ground, 1 once clearly above it
    rise = library.create_material_expression(material, unreal.MaterialExpressionSubtract, -1250, 780)
    library.connect_material_expressions(gap, "", rise, "A")
    library.connect_material_expressions(constant(-1250, 880, BAND_LOW), "", rise, "B")
    rise_s = library.create_material_expression(material, unreal.MaterialExpressionDivide, -1050, 780)
    library.connect_material_expressions(rise, "", rise_s, "A")
    library.connect_material_expressions(constant(-1050, 880, FEATHER), "", rise_s, "B")
    rise_c = library.create_material_expression(material, unreal.MaterialExpressionClamp, -850, 780)
    library.connect_material_expressions(rise_s, "", rise_c, "")

    # falling edge: 1 inside the band, 0 above it
    fall = library.create_material_expression(material, unreal.MaterialExpressionSubtract, -1250, 1020)
    library.connect_material_expressions(constant(-1250, 1120, BAND_HIGH), "", fall, "A")
    library.connect_material_expressions(gap, "", fall, "B")
    fall_s = library.create_material_expression(material, unreal.MaterialExpressionDivide, -1050, 1020)
    library.connect_material_expressions(fall, "", fall_s, "A")
    library.connect_material_expressions(constant(-1050, 1120, FEATHER), "", fall_s, "B")
    fall_c = library.create_material_expression(material, unreal.MaterialExpressionClamp, -850, 1020)
    library.connect_material_expressions(fall_s, "", fall_c, "")

    weight = library.create_material_expression(material, unreal.MaterialExpressionMultiply, -650, 900)
    library.connect_material_expressions(rise_c, "", weight, "A")
    library.connect_material_expressions(fall_c, "", weight, "B")

    pull = library.create_material_expression(material, unreal.MaterialExpressionMultiply, -450, 900)
    library.connect_material_expressions(gap, "", pull, "A")
    library.connect_material_expressions(weight, "", pull, "B")
    negative = library.create_material_expression(material, unreal.MaterialExpressionMultiply, -250, 900)
    library.connect_material_expressions(pull, "", negative, "A")
    library.connect_material_expressions(constant(-450, 1000, -1.0), "", negative, "B")

    append = library.create_material_expression(material, unreal.MaterialExpressionAppendVector, -50, 900)
    zero = library.create_material_expression(material, unreal.MaterialExpressionConstant2Vector, -250, 1000)
    zero.set_editor_property("r", 0.0)
    zero.set_editor_property("g", 0.0)
    library.connect_material_expressions(zero, "", append, "A")
    library.connect_material_expressions(negative, "", append, "B")

    library.connect_material_property(append, "", unreal.MaterialProperty.MP_WORLD_POSITION_OFFSET)
    library.recompile_material(material)
    unreal.EditorAssetLibrary.save_asset(material_path.rsplit(".", 1)[0])
    print("gap-mask WPO applied to", material_path)


main("/Game/Moxiang/Props/Materials/M_Obj_jp_pillar02")
