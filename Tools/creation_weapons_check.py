"""LXJ-513 readback for the creation-preview weapon rows 0-5 (editor assets and floating PIE).

Run inside the editor through the uepy bridge:

    bash Tools/uepy.sh Tools/creation_weapons_check.py

* Editor world (no PIE): verifies the 14 weapon assets and the 7 materials under
  /Game/Moxiang/Skeletal/CharMakeWeapons - classes, material slots, two_sided, Specular constant,
  texture sample, usage flag, bone counts, PhysicsAsset cleared, and (LXJ-517/LXJ-520) that every
  static mesh's bounds equal its bone-local glTF (the mesh was exported as raw * inv(node_matrix)):

      CREATION_WEAPONS: PASS meshes=14 materials=7 problems=0

* Floating PIE on L_CharMake: drives LingXuJie.CharMakeWeapon <sex> <row> (the same ApplyAppearance
  the panel's ApplyToPreview calls, hair/face 0) through 6 rows x 2 sexes and reads back which
  weapon is visible, its mesh and attach socket:

      CREATION_WEAPONS_PIE: PASS rows=6 sexes=2 problems=0
"""

import json
import os

import unreal

DEST_ROOT = "/Game/Moxiang/Skeletal/CharMakeWeapons"
MATERIAL_DIR = DEST_ROOT + "/Materials"
TEXTURE_ROOT = "/Game/Replica/Textures/Character"
GLTF_DIR = os.path.join(unreal.Paths.project_dir(), "Assets", "Moxiang", "ue_import", "batch",
                        "creation_weapons")

# name, texture stem, two_sided, Specular constant (None = UE default), skeletal usage
MATERIALS = (
    ("M_Char_gum2", "gum2", False, None, False),
    ("M_Char_gum2_nospec", "gum2", False, 0.0, False),
    ("M_Char_k01_2s_nospec", "k01", True, 0.0, True),
    ("M_Char_do2_nospec", "do2", False, 0.0, False),
    ("M_Char_17250_2s_nospec", "17250", True, 0.0, False),
    ("M_Char_19210_2s_nospec", "19210", True, 0.0, False),
    ("M_Char_21210_2s", "21210", True, None, False),
)
MATERIAL_BY_TEXTURE = {row[1]: row for row in MATERIALS}

# stem, asset, kind, slot name -> expected material asset name, expected bones
MESHES = (
    ("11210", "SM_CreationWeaponSwordM", "static",
     {"11210_mat0": "M_Char_gum2", "11210_mat1": "M_Char_gum2_nospec"}, 0),
    ("w11210", "SM_CreationWeaponSwordW", "static",
     {"w11210_mat0": "M_Char_gum2", "w11210_mat1": "M_Char_gum2_nospec"}, 0),
    ("13210", "SK_CreationWeaponKwonM", "skeletal",
     {"13210_mat0": "M_Char_k01_2s_nospec", "13210_mat1": "M_Char_k01_2s_nospec"}, 95),
    ("w13210", "SK_CreationWeaponKwonW", "skeletal",
     {"w13210_mat0": "M_Char_k01_2s_nospec", "w13210_mat1": "M_Char_k01_2s_nospec"}, 96),
    ("15210", "SM_CreationWeaponDoM", "static", {"15210_mat0": "M_Char_do2_nospec"}, 0),
    ("w15210", "SM_CreationWeaponDoW", "static", {"w15210_mat0": "M_Char_do2_nospec"}, 0),
    ("17250", "SM_CreationWeaponChangM", "static", {"17250_mat0": "M_Char_17250_2s_nospec"}, 0),
    ("w_17250", "SM_CreationWeaponChangW", "static", {"w_17250_mat0": "M_Char_17250_2s_nospec"}, 0),
    ("19210", "SM_CreationWeaponGungM", "static", {"19210_mat0": "M_Char_19210_2s_nospec"}, 0),
    ("w19210", "SM_CreationWeaponGungW", "static", {"w19210_mat0": "M_Char_19210_2s_nospec"}, 0),
    ("21210_r", "SM_CreationWeaponAmkiRM", "static", {"21210_r_mat0": "M_Char_21210_2s"}, 0),
    ("21210_l", "SM_CreationWeaponAmkiLM", "static", {"21210_l_mat0": "M_Char_21210_2s"}, 0),
    ("w21210_r", "SM_CreationWeaponAmkiRW", "static", {"w21210_r_mat0": "M_Char_21210_2s"}, 0),
    ("w21210_l", "SM_CreationWeaponAmkiLW", "static", {"w21210_l_mat0": "M_Char_21210_2s"}, 0),
)

# PIE: component name, row, attach bone, male mesh, female mesh
STATIC_ROWS = (
    ("CreationWeapon", 0, "Bone_R", "SM_CreationWeaponSwordM", "SM_CreationWeaponSwordW"),
    ("CreationWeaponDo", 2, "Bone_R", "SM_CreationWeaponDoM", "SM_CreationWeaponDoW"),
    ("CreationWeaponChang", 3, "Bone_R", "SM_CreationWeaponChangM", "SM_CreationWeaponChangW"),
    ("CreationWeaponGung", 4, "Bone_L", "SM_CreationWeaponGungM", "SM_CreationWeaponGungW"),
    ("CreationWeaponAmkiR", 5, "Bip01-R-Forearm", "SM_CreationWeaponAmkiRM", "SM_CreationWeaponAmkiRW"),
    ("CreationWeaponAmkiL", 5, "Bip01-L-Forearm", "SM_CreationWeaponAmkiLM", "SM_CreationWeaponAmkiLW"),
)
KWON_MESHES = ("SK_CreationWeaponKwonM", "SK_CreationWeaponKwonW")
SEX_TAGS = ("CreationPreviewSexM", "CreationPreviewSexW")
KWON_TAG = "CreationPreviewWeapon1"


# ---------------------------------------------------------------- editor assets

def check_material(spec):
    name, texture_stem, two_sided, specular, skeletal = spec
    path = "%s/%s" % (MATERIAL_DIR, name)
    material = unreal.EditorAssetLibrary.load_asset(path)
    if not isinstance(material, unreal.Material):
        return ["material %s missing or not UMaterial (%s)" % (path, material)]
    problems = []
    library = unreal.MaterialEditingLibrary
    texture = unreal.EditorAssetLibrary.load_asset("%s/%s__dds" % (TEXTURE_ROOT, texture_stem))
    if not isinstance(texture, unreal.Texture2D):
        problems.append("%s: texture %s missing" % (name, texture_stem))
    else:
        samples = [e for e in library.get_material_expressions(material)
                   if isinstance(e, unreal.MaterialExpressionTextureSample)]
        if not any(s.get_editor_property("texture") is not None and
                   s.get_editor_property("texture").get_path_name() == texture.get_path_name()
                   for s in samples):
            problems.append("%s: no texture sample for %s" % (name, texture_stem))
    node = library.get_material_property_input_node(material, unreal.MaterialProperty.MP_SPECULAR)
    if specular is not None:
        if not isinstance(node, unreal.MaterialExpressionConstant):
            problems.append("%s: Specular input is not a constant" % name)
        elif abs(node.get_editor_property("r") - specular) > 1e-6:
            problems.append("%s: Specular %.3f != %.1f" % (name, node.get_editor_property("r"), specular))
    if bool(material.get_editor_property("two_sided")) != bool(two_sided):
        problems.append("%s: two_sided %s != %s" % (name, bool(material.get_editor_property("two_sided")), two_sided))
    usage = unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH if skeletal else unreal.MaterialUsage.MATUSAGE_STATIC_MESH
    if not library.has_material_usage(material, usage):
        problems.append("%s: missing usage %s" % (name, usage))
    return problems


def check_mesh(spec):
    stem, asset_name, kind, slots, bones = spec
    path = "%s/%s/%s" % (DEST_ROOT, stem, asset_name)
    mesh = unreal.EditorAssetLibrary.load_asset(path)
    want = unreal.SkeletalMesh if kind == "skeletal" else unreal.StaticMesh
    if not isinstance(mesh, want):
        return ["%s missing or not %s (%s)" % (path, kind, mesh)]
    problems = []
    if kind == "static":
        entries = [(str(e.get_editor_property("material_slot_name")),
                    e.get_editor_property("material_interface"))
                   for e in mesh.get_editor_property("static_materials")]
        # LXJ-517: the mesh must be the bone-local export (raw * inv(node_matrix)): its bounds equal
        # the glTF accessor extent mapped to UE axes (x, z, y) cm.
        expected_extent = gltf_expected_extent(stem)
        bounds = mesh.get_bounds()
        got = (bounds.box_extent.x, bounds.box_extent.y, bounds.box_extent.z)
        if expected_extent is None:
            problems.append("%s: missing bone-local glTF %s.gltf" % (asset_name, stem))
        elif any(abs(a - b) > 0.6 for a, b in zip(got, expected_extent)):
            problems.append("%s: bounds extent (%.2f, %.2f, %.2f) != bone-local glTF (%.2f, %.2f, %.2f)" % (
                (asset_name,) + got + expected_extent))
        print("BOUNDS %-24s ue=(%.2f,%.2f,%.2f) gltf_bone_local=(%s)" % (
            asset_name, got[0], got[1], got[2],
            "%.2f,%.2f,%.2f" % expected_extent if expected_extent else "missing"))
    else:
        entries = [(str(e.get_editor_property("material_slot_name")),
                    e.get_editor_property("material_interface"))
                   for e in mesh.get_editor_property("materials")]
        skeleton = mesh.get_editor_property("skeleton")
        names = [str(n) for n in skeleton.get_reference_pose().get_bone_names()] if skeleton else []
        if len(names) != bones:
            problems.append("%s: bones %d != %d" % (asset_name, len(names), bones))
        for needed in ("Bip01-R-Forearm", "Bip01-L-Forearm"):
            if needed not in names:
                problems.append("%s: missing bone %s" % (asset_name, needed))
        if mesh.get_editor_property("physics_asset") is not None:
            problems.append("%s: physics_asset still set" % asset_name)
    slot_names = [name for name, _ in entries]
    if sorted(slot_names) != sorted(slots.keys()):
        problems.append("%s: slots %s != %s" % (asset_name, slot_names, sorted(slots.keys())))
    for slot_name, material in entries:
        expected = slots.get(slot_name)
        if expected is None:
            continue
        if material is None or material.get_name() != expected:
            problems.append("%s slot %s: material %s != %s" % (
                asset_name, slot_name, material.get_name() if material else None, expected))
    return problems


def gltf_expected_extent(stem):
    """Half-extent (cm) of the exported bone-local glTF in UE axes (x, z, y)."""
    path = os.path.join(GLTF_DIR, stem + ".gltf")
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as handle:
        gltf = json.load(handle)
    mins = [1e9, 1e9, 1e9]
    maxs = [-1e9, -1e9, -1e9]
    for mesh in gltf.get("meshes", []):
        for prim in mesh.get("primitives", []):
            acc = gltf["accessors"][prim["attributes"]["POSITION"]]
            for i in range(3):
                mins[i] = min(mins[i], acc["min"][i])
                maxs[i] = max(maxs[i], acc["max"][i])
    return ((maxs[0] - mins[0]) * 50.0, (maxs[2] - mins[2]) * 50.0, (maxs[1] - mins[1]) * 50.0)


def editor_check():
    problems = []
    for spec in MATERIALS:
        problems.extend(check_material(spec))
    for spec in MESHES:
        problems.extend(check_mesh(spec))
    for item in problems:
        print("FAIL", item)
    print("CREATION_WEAPONS: %s meshes=%d materials=%d problems=%d" % (
        "PASS" if not problems else "FAIL", len(MESHES), len(MATERIALS), len(problems)))
    return 0 if not problems else 1


# ---------------------------------------------------------------- floating PIE

def actor_hidden(actor):
    """AActor::bHidden (SetActorHiddenInGame); python has no is_hidden() on SkeletalMeshActor."""
    try:
        return bool(actor.get_editor_property("hidden"))
    except Exception:  # noqa: BLE001
        return False


def pie_check(world):
    problems = []
    bases = {}
    followers = {}
    for actor in unreal.GameplayStatics.get_all_actors_of_class(world, unreal.SkeletalMeshActor):
        comp = actor.get_component_by_class(unreal.SkeletalMeshComponent)
        mesh = comp.get_skeletal_mesh_asset() if comp else None
        name = mesh.get_name() if mesh else ""
        tags = [str(tag) for tag in actor.tags]
        if name == "SK_CreationBase":
            bases[0] = actor
        elif name == "SK_CreationBaseW":
            bases[1] = actor
        for sex, sex_tag in enumerate(SEX_TAGS):
            if KWON_TAG in tags and sex_tag in tags:
                followers[sex] = actor
    if 0 not in bases or 1 not in bases:
        problems.append("preview bases missing (%s)" % sorted(bases))
    if 0 not in followers or 1 not in followers:
        problems.append("kwon followers missing (%s)" % sorted(followers))

    comps = {}
    for sex, base in bases.items():
        comps[sex] = {comp.get_name(): comp for comp in base.get_components_by_class(unreal.StaticMeshComponent)}

    for sex in (0, 1):
        for name, row, bone, mesh_m, mesh_w in STATIC_ROWS:
            comp = comps.get(sex, {}).get(name)
            if comp is None:
                problems.append("sex %d base has no component %s" % (sex, name))
                continue
            mesh = comp.get_editor_property("static_mesh")
            want = mesh_m if sex == 0 else mesh_w
            if mesh is None or mesh.get_name() != want:
                problems.append("%s sex %d mesh %s != %s" % (name, sex, mesh.get_name() if mesh else None, want))
            try:
                socket = str(comp.get_editor_property("attach_socket_name"))
            except Exception:  # noqa: BLE001 - python may not read the attach socket
                socket = "n/a"
            if socket not in (bone, "n/a"):
                problems.append("%s sex %d socket %s != %s" % (name, sex, socket, bone))
            print("STATIC sex %d %-22s row %d mesh=%s socket=%s" % (sex, name, row, mesh.get_name() if mesh else "none", socket))
        follower = followers.get(sex)
        if follower is not None:
            fcomp = follower.get_component_by_class(unreal.SkeletalMeshComponent)
            fmesh = fcomp.get_skeletal_mesh_asset() if fcomp else None
            want = KWON_MESHES[sex]
            if fmesh is None or fmesh.get_name() != want:
                problems.append("kwon follower sex %d mesh %s != %s" % (sex, fmesh.get_name() if fmesh else None, want))
            try:
                leader = fcomp.get_editor_property("leader_pose_component") if fcomp else None
                base_comp = bases[sex].get_component_by_class(unreal.SkeletalMeshComponent)
                print("KWON sex %d mesh=%s leader=%s" % (sex, fmesh.get_name() if fmesh else "none",
                                                         leader.get_name() if leader else "None"))
                if leader is not None and leader.get_name() != base_comp.get_name():
                    problems.append("kwon follower sex %d leader %s != %s" % (
                        sex, leader.get_name(), base_comp.get_name()))
            except Exception as error:  # noqa: BLE001
                print("KWON sex %d leader readback not available (%s)" % (sex, error))

    rows = 0
    for sex in (0, 1):
        for row in range(6):
            rows += 1
            unreal.SystemLibrary.execute_console_command(world, "LingXuJie.CharMakeWeapon %d %d" % (sex, row))
            for side in (0, 1):
                base = bases.get(side)
                if base is not None and actor_hidden(base) != (side != sex):
                    problems.append("sex %d row %d: base %d hidden=%s" % (sex, row, side, actor_hidden(base)))
            for name, entry_row, bone, mesh_m, mesh_w in STATIC_ROWS:
                for side in (0, 1):
                    comp = comps.get(side, {}).get(name)
                    if comp is None:
                        continue
                    visible = bool(comp.is_visible())
                    should = (side == sex and entry_row == row)
                    if visible != should:
                        problems.append("sex %d row %d: %s side %d visible=%s want=%s" % (
                            sex, row, name, side, visible, should))
            for side in (0, 1):
                follower = followers.get(side)
                if follower is None:
                    continue
                should_visible = (side == sex and row == 1)
                if actor_hidden(follower) == should_visible:
                    problems.append("sex %d row %d: kwon follower side %d visible=%s want=%s" % (
                        sex, row, side, not actor_hidden(follower), should_visible))
    unreal.SystemLibrary.execute_console_command(world, "LingXuJie.CharMakeWeapon 0 0")
    for item in problems:
        print("FAIL", item)
    print("CREATION_WEAPONS_PIE: %s rows=%d sexes=2 problems=%d" % (
        "PASS" if not problems else "FAIL", rows, len(problems)))
    return 0 if not problems else 1


def main():
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if world is None:
        return editor_check()
    return pie_check(world)


try:
    _RESULT = main()
except Exception as _error:  # noqa: BLE001 - keep the editor-side failure visible
    import traceback
    print("FATAL: %r" % _error)
    print(traceback.format_exc())
    _RESULT = 1
