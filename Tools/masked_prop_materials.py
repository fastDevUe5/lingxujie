"""Build masked materials for props whose texture carries an opacity channel.

The client alpha-tests these materials (dwAlphaRef against the opacity map), and without a masked
material Unreal draws the whole card, which is why leaf cards look like solid plates. Each masked
material samples the combined PNG and feeds its alpha into Opacity Mask.

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/masked_prop_materials.py").read())
"""

import unreal

MAT_DIR = "/Game/Moxiang/Props/Materials"
TEX_DIR = "/Game/Moxiang/Props/Textures"


def ensure_masked(stem):
    """Create (or reuse) a masked material that samples `<stem>` with its alpha as the mask."""
    name = "MM_" + stem
    path = MAT_DIR + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.EditorAssetLibrary.load_asset(path)
    texture = unreal.EditorAssetLibrary.load_asset(TEX_DIR + "/" + stem)
    if texture is None:
        return None
    library = unreal.MaterialEditingLibrary
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, MAT_DIR, unreal.Material, unreal.MaterialFactoryNew())
    sample = library.create_material_expression(material, unreal.MaterialExpressionTextureSample, -400, 0)
    sample.set_editor_property("texture", texture)
    library.connect_material_property(sample, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    library.connect_material_property(sample, "A", unreal.MaterialProperty.MP_OPACITY_MASK)
    material.set_editor_property("blend_mode", unreal.BlendMode.BLEND_MASKED)
    material.set_editor_property("two_sided", True)
    library.recompile_material(material)
    return material


def main():
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    made = bound = 0
    cache = {}
    for actor in subsystem.get_all_level_actors():
        label = actor.get_actor_label()
        if not label.startswith("MX_OBJ_"):
            continue
        component = actor.get_component_by_class(unreal.SkeletalMeshComponent) \
            or actor.get_component_by_class(unreal.StaticMeshComponent)
        if component is None:
            continue
        for index in range(component.get_num_materials()):
            current = component.get_material(index)
            if current is None:
                continue
            stem = current.get_name()
            for prefix in ("M_Obj_", "MM_"):
                if stem.startswith(prefix):
                    stem = stem[len(prefix):]
                    break
            if "__" not in stem:  # only materials with an opacity pair get masked
                continue
            if stem not in cache:
                cache[stem] = ensure_masked(stem)
                if cache[stem] is not None:
                    made += 1
            if cache[stem] is not None:
                component.set_material(index, cache[stem])
                bound += 1
    print("masked materials created: %d, slots rebound: %d" % (made, bound))


main()
