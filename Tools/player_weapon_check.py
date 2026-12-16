"""LXJ-487 PIE readback: is the default sword on the player's right-hand Bone_R?

Run while PIE is active in L_ReplicaMap17 (MCP StartPIE with options {}), inside the editor:

    bash Tools/uepy.sh Tools/player_weapon_check.py

It only reads; it never spawns or moves anything.  Expected tail:

    PLAYER_SWORD: PASS ...

Checks:
  * the PIE player has one StaticMeshComponent named PlayerSword;
  * its attach parent is the player's CharacterMesh and the attach socket is Bone_R;
  * its StaticMesh is the duplicated SM_PlayerSword;
  * both material slots are UMaterial (not WorldGridMaterial / MIC) and sample gum2__dds;
  * the component's world transform equals the Bone_R world transform (relative identity), and
    the sword's world bounds are reported next to the hand for the record.
"""

import math

import unreal

TEXTURE_NAME = "gum2__dds"
MESH_NAME = "SM_PlayerSword"
MATERIALS = ("M_Char_gum2", "M_Char_gum2_nospec")


def log(text):
    print(text, flush=True)
    unreal.log("[LingXuJie] PLAYER_SWORD: %s" % text)


def vec(v):
    return (v.x, v.y, v.z)


def main():
    subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    world = subsystem.get_game_world() if hasattr(subsystem, "get_game_world") else None
    if world is None:
        log("FAIL (no PIE world; run MCP StartPIE first)")
        log("PLAYER_SWORD: FAIL")
        return 1
    player = unreal.GameplayStatics.get_player_character(world, 0)
    if player is None:
        log("FAIL (no PIE player character)")
        log("PLAYER_SWORD: FAIL")
        return 1

    mesh = player.get_component_by_class(unreal.SkeletalMeshComponent)
    components = list(player.get_components_by_class(unreal.StaticMeshComponent) or [])
    weapon = next((c for c in components if c.get_name() == "PlayerSword"), None)

    problems = []
    log("PLAYER: %s (%s) / MESH: %s / STATIC_COMPONENTS: %s"
        % (player.get_path_name(), player.get_class().get_name(),
           mesh.get_name() if mesh else None,
           [c.get_name() for c in components]))
    if mesh is None:
        problems.append("player has no SkeletalMeshComponent")
    if weapon is None:
        problems.append("player has no StaticMeshComponent named PlayerSword")
        log("PLAYER_SWORD: FAIL %s" % "; ".join(problems))
        return 1

    parent = weapon.get_attach_parent()
    socket = str(weapon.get_attach_socket_name())
    relative_location = weapon.get_editor_property("relative_location")
    log("ATTACH: parent=%s socket=%s relative_translation=%s"
        % (parent.get_name() if parent else None, socket,
           vec(relative_location)))
    if mesh is not None:
        if parent is None or parent.get_path_name() != mesh.get_path_name():
            problems.append("attach parent %s != player mesh %s"
                            % (parent.get_path_name() if parent else None, mesh.get_path_name()))
    if socket != "Bone_R":
        problems.append("attach socket %r != Bone_R" % socket)

    try:
        mesh_asset = weapon.get_editor_property("static_mesh")
    except Exception:  # noqa: BLE001
        mesh_asset = weapon.static_mesh
    log("SWORD_MESH: %s" % (mesh_asset.get_path_name() if mesh_asset else None))
    if mesh_asset is None or mesh_asset.get_name() != MESH_NAME:
        problems.append("StaticMesh %s != %s" % (mesh_asset.get_name() if mesh_asset else None, MESH_NAME))

    slot_count = weapon.get_num_materials()
    actual_materials = []
    for index in range(slot_count):
        material = weapon.get_material(index)
        actual_materials.append(material)
        name = material.get_name() if material else None
        texture_names = []
        if isinstance(material, unreal.Material):
            for expression in unreal.MaterialEditingLibrary.get_material_expressions(material):
                if isinstance(expression, unreal.MaterialExpressionTextureSample):
                    texture = expression.get_editor_property("texture")
                    texture_names.append(texture.get_name() if texture else None)
        log("SLOT %d: %s (%s) textures=%s"
            % (index, name, material.get_class().get_name() if material else None, texture_names))
        if index < len(MATERIALS) and name != MATERIALS[index]:
            problems.append("slot %d material %s != %s" % (index, name, MATERIALS[index]))
        if not isinstance(material, unreal.Material):
            problems.append("slot %d is not a UMaterial" % index)
        elif TEXTURE_NAME not in texture_names:
            problems.append("slot %d has no %s texture sample" % (index, TEXTURE_NAME))
    if slot_count != len(MATERIALS):
        problems.append("material count %d != %d" % (slot_count, len(MATERIALS)))

    weapon_transform = weapon.get_world_transform()
    weapon_translation = weapon_transform.translation
    bone_name = "Bone_R"
    bone_transform = mesh.get_socket_transform(bone_name) if mesh else None
    bone_translation = bone_transform.translation if bone_transform else None
    log("WEAPON_WORLD_LOCATION: %.3f %.3f %.3f / BONE_R_WORLD_LOCATION: %s"
        % (weapon_translation.x, weapon_translation.y, weapon_translation.z,
           ("%.3f %.3f %.3f" % (bone_translation.x, bone_translation.y, bone_translation.z))
           if bone_translation else None))
    if bone_translation is None:
        problems.append("player skeleton has no Bone_R")
    else:
        distance = math.sqrt((weapon_translation.x - bone_translation.x) ** 2 +
                             (weapon_translation.y - bone_translation.y) ** 2 +
                             (weapon_translation.z - bone_translation.z) ** 2)
        log("WEAPON_TO_BONE_R_DISTANCE_CM: %.6f" % distance)
        if distance > 0.01:
            problems.append("weapon component origin is %.3f cm from Bone_R (expected 0: relative identity)"
                            % distance)

    if mesh_asset is not None:
        bounds = mesh_asset.get_bounds()
        local_origin, local_extent = bounds.origin, bounds.box_extent
        mins = [1e18] * 3
        maxs = [-1e18] * 3
        for mask in range(8):
            corner = unreal.Vector(
                local_origin.x + (local_extent.x if mask & 1 else -local_extent.x),
                local_origin.y + (local_extent.y if mask & 2 else -local_extent.y),
                local_origin.z + (local_extent.z if mask & 4 else -local_extent.z))
            world_point = unreal.MathLibrary.transform_location(weapon_transform, corner)
            for axis, value in enumerate((world_point.x, world_point.y, world_point.z)):
                mins[axis] = min(mins[axis], value)
                maxs[axis] = max(maxs[axis], value)
        log("SWORD_WORLD_BOUNDS: min=(%.2f, %.2f, %.2f) max=(%.2f, %.2f, %.2f)"
            % (mins[0], mins[1], mins[2], maxs[0], maxs[1], maxs[2]))
        player_location = player.get_actor_location()
        capsule = player.get_component_by_class(unreal.CapsuleComponent)
        half = capsule.get_scaled_capsule_half_height() if capsule else None
        log("PLAYER_ACTOR_LOCATION: %.2f %.2f %.2f / CAPSULE_HALF: %s"
            % (player_location.x, player_location.y, player_location.z, half))
        if half is not None:
            ground = player_location.z - half
            if mins[2] > ground + 400.0 or maxs[2] < ground - 100.0:
                problems.append("sword bounds %.1f..%.1f look detached from the player (ground %.1f)"
                                % (mins[2], maxs[2], ground))
    # Local long axis of the imported sword and where it points in the world (for the record).
    rotation = weapon.get_world_rotation()
    try:
        axis_world = rotation.quaternion().rotate_vector(unreal.Vector(0.0, 0.0, 1.0))
        log("SWORD_LOCAL_Z_IN_WORLD: %.3f %.3f %.3f" % (axis_world.x, axis_world.y, axis_world.z))
    except Exception as error:  # noqa: BLE001
        log("SWORD_LOCAL_Z_IN_WORLD: unavailable (%r)" % error)

    try:
        log("ANIM_STATE: %s" % player.get_anim_state_name())
    except Exception:  # noqa: BLE001
        pass

    if problems:
        for item in problems:
            log("  PROBLEM: %s" % item)
        log("PLAYER_SWORD: FAIL")
        return 1
    log("PLAYER_SWORD: PASS materials=%d socket=Bone_R mesh=%s" % (slot_count, MESH_NAME))
    return 0


try:
    main()
except Exception as _error:  # noqa: BLE001
    import traceback
    log("FATAL: %r" % _error)
    log(traceback.format_exc())
    log("PLAYER_SWORD: FAIL")
