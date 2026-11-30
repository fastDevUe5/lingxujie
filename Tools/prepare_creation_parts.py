"""Give every creation hair/face material the SkeletalMesh usage flag and save it.

Swapping a follower to a hair/face mesh whose material lacks MATUSAGE_SKELETAL_MESH makes the engine recompile
that material on every editor launch (LogSkeletalMesh/LogMaterial warnings, 2026-11-30). The official fix is
the material asset's Usage flag; this walks all 8 hair and 8 face meshes, so every variant is ready before it
is ever selected.

    bash Tools/uepy.sh Tools/prepare_creation_parts.py
"""

import unreal

MESH_ROOT = {
    "hair": ("/Game/Moxiang/Skeletal/Creation/m_hair%02d/m_hair%02d/SkeletalMeshes/"
             "SK_CreationMHair%02d.SK_CreationMHair%02d"),
    "face": ("/Game/Moxiang/Skeletal/Creation/m_face%02d/m_face%02d/SkeletalMeshes/"
             "SK_CreationMFace%02d.SK_CreationMFace%02d"),
}
LIBRARY = unreal.MaterialEditingLibrary
ASSETS = unreal.EditorAssetLibrary
USAGE = unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH

fixed = 0
missing = 0
for kind, pattern in MESH_ROOT.items():
    for index in range(1, 9):
        path = pattern % (index, index, index, index)
        mesh = unreal.load_object(None, path)
        if mesh is None:
            print("MISSING %s" % path)
            missing += 1
            continue
        for slot, entry in enumerate(mesh.get_editor_property("materials")):
            material = entry.get_editor_property("material_interface")
            if material is None:
                continue
            if LIBRARY.has_material_usage(material, USAGE):
                continue
            LIBRARY.set_material_usage(material, USAGE)
            ASSETS.save_loaded_asset(material)
            print("%-4s %02d slot %d: %s usage set" % (kind, index, slot, material.get_name()))
            fixed += 1

print("fixed=%d missing=%d" % (fixed, missing))
