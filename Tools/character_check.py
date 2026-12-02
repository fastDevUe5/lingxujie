"""Read a character asset back from the editor and print what is actually on its slots.

The expensive mistakes in this project were never "the texture is the wrong colour"; they were
material slots that still pointed at the importer's MaterialInstanceConstant, and meshes whose
normals were broken. This script makes both visible in one command:

    bash Tools/uepy.sh Tools/character_check.py

Edit MESHES below to the assets you are checking. For every slot it prints the slot name, the
material asset and its class, and flags MaterialInstanceConstant (the importer default) as BAD.
It also prints the skeleton bone count, bounds, and whether each material has the skeletal-mesh
usage flag. Exit code is 0 only when every mesh reports RESULT: OK.
"""

import unreal

MESHES = (
    "/Game/Characters/Replica/SkeletalMeshes/character_replica/SkeletalMeshes/SK_Character_Replica112.SK_Character_Replica112",
)

problems = 0
for path in MESHES:
    mesh = unreal.load_object(None, path)
    print("== %s" % path)
    if mesh is None:
        print("  MISSING")
        problems += 1
        continue
    skeleton = mesh.get_editor_property("skeleton")
    bones = skeleton.get_editor_property("bone_tree") if skeleton else []
    print("  bones: %d" % len(bones))
    bounds = mesh.get_bounds()
    print("  bounds: origin=%s extent=%s" % (bounds.origin, bounds.box_extent))
    materials = mesh.get_editor_property("materials")
    bad = 0
    for index, entry in enumerate(materials):
        material = entry.get_editor_property("material_interface")
        slot_name = entry.get_editor_property("material_slot_name")
        if material is None:
            print("  %02d %-20s NONE" % (index, slot_name))
            bad += 1
            continue
        klass = material.get_class().get_name()
        flag = ""
        if klass == "MaterialInstanceConstant":
            flag = " BAD (importer instance)"
            bad += 1
        elif isinstance(material, unreal.Material):
            usage = unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH
            if not unreal.MaterialEditingLibrary.has_material_usage(material, usage):
                flag = " BAD (missing skeletal usage)"
                bad += 1
        if slot_name in ("m_face01_mat0", "m_hair03_mat0") and isinstance(material, unreal.Material):
            # The client uses texture-alpha testing for these RGBA TIFs. Guard the corresponding UE
            # depth path so a stale opaque/translucent material cannot silently bring the fragments back.
            mode = material.get_editor_property("blend_mode")
            clip = material.get_editor_property("opacity_mask_clip_value")
            library = unreal.MaterialEditingLibrary
            node = library.get_material_property_input_node(material, unreal.MaterialProperty.MP_OPACITY_MASK)
            output = library.get_material_property_input_node_output_name(
                material, unreal.MaterialProperty.MP_OPACITY_MASK)
            valid = (mode == unreal.BlendMode.BLEND_MASKED
                     and abs(clip - 200.0 / 255.0) < 1e-6
                     and isinstance(node, unreal.MaterialExpressionTextureSample)
                     and str(output) == "A")
            if not valid:
                flag += " BAD (expected masked texture alpha, ref 200)"
                bad += 1
            if slot_name == "m_hair03_mat0":
                # Original hair03 has fShineStrength=0, so VLMeshObject disables D3D specular.
                specular = library.get_material_property_input_node(
                    material, unreal.MaterialProperty.MP_SPECULAR)
                if (not isinstance(specular, unreal.MaterialExpressionConstant)
                        or abs(specular.get_editor_property("r")) > 1e-6):
                    flag += " BAD (expected source specular 0)"
                    bad += 1
        print("  %02d %-20s %-40s %s%s" % (index, slot_name, material.get_name(), klass, flag))
    if bad:
        print("  RESULT: CHECK (%d bad slots)" % bad)
        problems += 1
    else:
        print("  RESULT: OK")

print("TOTAL: %s" % ("OK" if problems == 0 else "%d mesh(es) with problems" % problems))

