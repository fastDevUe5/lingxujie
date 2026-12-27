"""Export a mod file to glTF, including skinning, so the engine can import it.

Every structure is now known from the client source and verified byte-exactly on four files, so this
is engineering rather than reverse engineering. The pieces:

    - node tree from dwParentObjectIndex, with 0xFFFFFFFF meaning root
    - transforms from NODE_TM, which is one hundred eighty-four bytes inside the base header
    - positions, normals, uvs and triangle indices
    - skin weights, where each vertex has a variable number of influences that must be padded to four

The padding is the only part that is not a straight copy: glTF requires exactly four joint and
weight entries per vertex, while the source allows one to three.

    python Tools/export_mod_gltf.py <mod path> [output path]
"""

import json
import math
import os
import struct
import sys

HEADER = 8
MESH_MARKER = 0xF4000000
BONE_MARKER = 0xF5000000

BASE_OBJECT = 324
MESH_HEADER = 48
FACE_GROUP_HEADER = 28
PHYSIQUE_HEADER = 12
PHYSIQUE_VERTEX = 5
BONE_SIZE = 44
ROOT_PARENT = 0xFFFFFFFF

# Map props never animate, and mixing a skinned chunk (stem) with an unskinned one (leaf cards) in
# one glTF makes Unreal skin every primitive: the cards lost their weights, were bound to bone 0
# and drifted away from the stem. Exporting the bind pose as a static mesh keeps every chunk where
# the vertices already are.
EXPORT_SKIN = False


def read_name(data, offset, length=128):
    raw = data[offset:offset + length]
    end = raw.find(b"\x00")
    if end >= 0:
        raw = raw[:end]
    try:
        return raw.decode("gbk")
    except UnicodeDecodeError:
        return raw.decode("latin-1", errors="replace")


MATERIAL_BLOCK = 1452
TEXTURE_MAP_TYPE_DIFFUSE = 1
TEXTURE_MAP_TYPE_OPACITY = 6


def parse_materials(path):
    """Read the model's material table (FILE_MATERIAL_HEADER, 1444 bytes + tag/size).

    The table count is header[2]; each block starts at 28 + i * 1452 and its payload at +8.
    Texture slot names are 10 x 128 bytes starting at payload + 28, so DIFFUSE is slot 1
    (payload + 156) and OPACITY slot 6 (payload + 796); the material name sits at payload + 1308.
    """
    data = open(path, "rb").read()
    header = struct.unpack_from("<7I", data, 0)
    count = header[2]
    materials = []
    for i in range(count):
        payload = 28 + i * MATERIAL_BLOCK + 8
        if payload + 1444 > len(data):
            break
        materials.append({
            "name": read_name(data, payload + 1308),
            "diffuse": read_name(data, payload + 28 + TEXTURE_MAP_TYPE_DIFFUSE * 128),
            "opacity": read_name(data, payload + 28 + TEXTURE_MAP_TYPE_OPACITY * 128),
            # LXJ-582: FILE_MATERIAL_HEADER.dwIndex (after szTexmapFileName[10][128] + szMtlName[128]).
            # The client stores the table by this key and binds a face group's dwMtlIndex to it directly.
            "index": struct.unpack_from("<I", data, payload + 1436)[0],
        })
    return materials


def record_index_for_group(model_materials, group_mtl):
    """LXJ-582: map a face group's dwMtlIndex to its record position by the record's dwIndex.

    The client stores materials in a table keyed by FILE_MATERIAL_HEADER.dwIndex and reads it as
    pMtlList->GetMaterial(faceGroup->GetMtlIndex()) - a direct key, not a positional formula.
    103 props use dwIndex = n..1 (1-based); other MODs use n-1..0. The old
    ``len - 1 - group_mtl`` only matched the 0-based files: for the horses it put the 106-face
    head chunk (dwMtlIndex 6) on record 1 = the cargo atlas (the b_horse01 record is index 2).
    Return None when no record carries that index so callers can keep their old fallback.
    """
    for position, record in enumerate(model_materials or []):
        if record.get("index") == group_mtl:
            return position
    return None


def material_record_needs_v_flip(record):
    """LXJ-584: texture formats whose rows are bottom-up relative to the MOD UVs.

    TIF textures are stored bottom-up relative to the client UVs in this project's converted
    texture set; the character pipeline flips those rows at conversion time
    (build_character.py:214/233). DDS/TGA rows match the client's top-left UV origin. Callers that
    export a mixed model (17 baboo_01..04: TIF leaf cards + TGA bark) must pick this per face
    group instead of applying one global V flip to the whole mesh.
    """
    for field in ("diffuse", "name"):
        ext = os.path.splitext(str((record or {}).get(field) or ""))[1].lower()
        if ext in (".tif", ".tiff"):
            return True
        if ext in (".dds", ".tga", ".bmp", ".jpg", ".jpeg", ".png"):
            return False
    return False


def parse(path):
    """Return the object list with mesh and skin data, using the verified layout."""
    data = open(path, "rb").read()
    objects = []

    offset = 28
    while offset + 12 <= len(data):
        marker = struct.unpack_from("<I", data, offset)[0]
        size = struct.unpack_from("<I", data, offset + 4)[0]
        if size <= 0 or offset + HEADER + size > len(data) + 4:
            break
        payload = offset + HEADER

        if marker in (BONE_MARKER, MESH_MARKER):
            entry = {
                "marker": marker,
                "index": struct.unpack_from("<I", data, payload)[0],
                "parent": struct.unpack_from("<I", data, payload + 192)[0],
                "children": struct.unpack_from("<I", data, payload + 188)[0],
                "name": read_name(data, payload + 196),
                "node_tm": struct.unpack_from("<13f", data, payload + 4),
            }
            if marker == MESH_MARKER:
                entry.update(read_mesh(data, payload))
            objects.append(entry)
        offset = payload + size

    return objects


def read_mesh(data, payload):
    cursor = payload + BASE_OBJECT
    (max_v, vertex_num, orig_v, ext_v, tex_v, mtl,
     face_group_num, flag, grid) = struct.unpack_from("<9I", data, cursor)
    cursor += MESH_HEADER

    positions = []
    for i in range(vertex_num):
        positions.append(struct.unpack_from("<3f", data, cursor + i * 12))
    cursor += 12 * vertex_num

    uvs = []
    for i in range(tex_v):
        uvs.append(struct.unpack_from("<2f", data, cursor + i * 8))
    cursor += 8 * tex_v

    cursor += 4 * ext_v

    triangles = []
    groups = []
    for _ in range(face_group_num):
        (g_mtl, g_index, faces_num, max_faces, vindex, light1, light2) = \
            struct.unpack_from("<7I", data, cursor)
        groups.append((g_mtl, len(triangles), faces_num))
        cursor += FACE_GROUP_HEADER
        for i in range(faces_num):
            triangles.append(struct.unpack_from("<3H", data, cursor + i * 6))
        cursor += 2 * faces_num * 3
        cursor += 8 * light1
        cursor += 8 * light2

    phy_verts, phy_bones, phy_alloc = struct.unpack_from("<3I", data, cursor)
    cursor += PHYSIQUE_HEADER

    influence_starts = []
    for i in range(phy_verts):
        bones_num = data[cursor]
        start = struct.unpack_from("<I", data, cursor + 1)[0]
        influence_starts.append((bones_num, start))
        cursor += PHYSIQUE_VERTEX

    bone_records = []
    for i in range(phy_bones):
        bone_index = struct.unpack_from("<I", data, cursor)[0]
        weight = struct.unpack_from("<f", data, cursor + 4)[0]
        bone_records.append((bone_index, weight))
        cursor += BONE_SIZE

    normals = []
    for i in range(vertex_num):
        normals.append(struct.unpack_from("<3f", data, cursor + i * 12))

    return {
        "vertex_num": vertex_num,
        "positions": positions,
        "uvs": uvs,
        "triangles": triangles,
        "groups": groups,
        "influence_starts": influence_starts,
        "bone_records": bone_records,
        "normals": normals,
    }


Z_UP_QUAT = (0.7071067811865476, 0.0, 0.0, 0.7071067811865476)  # +90 deg about X


def swap_to_z_up(point):
    """Client space is Y-up; Unreal is Z-up through +90 deg about X: (x, y, z) -> (x, -z, y).

    The opposite sign maps +Y to -Z, which buried every baked model under the ground: the exported
    bounds came out as z in -11.6 .. 0.2 m for an 11.6 m bamboo.
    """
    return (point[0], -point[2], point[1])


def conjugate_quat(q, r):
    """r * q * conj(r): express a rotation authored in one basis in another."""
    rx, ry, rz, rw = r
    qx, qy, qz, qw = q
    # r * q
    ix = rw * qx + rx * qw + ry * qz - rz * qy
    iy = rw * qy - rx * qz + ry * qw + rz * qx
    iz = rw * qz + rx * qy - ry * qx + rz * qw
    iw = rw * qw - rx * qx - ry * qy - rz * qz
    # (r * q) * conj(r)
    ox = iw * -rx + ix * rw + iy * -rz - iz * -ry
    oy = iw * -ry - ix * -rz + iy * rw + iz * -rx
    oz = iw * -rz + ix * -ry - iy * -rx + iz * rw
    ow = iw * rw - ix * -rx - iy * -ry - iz * -rz
    return (ox, oy, oz, ow)


def quaternion_from_axis_angle(axis, angle):
    length = math.sqrt(axis[0] ** 2 + axis[1] ** 2 + axis[2] ** 2)
    if length < 1e-8:
        return (0.0, 0.0, 0.0, 1.0)
    half = angle * 0.5
    s = math.sin(half) / length
    return (axis[0] * s, axis[1] * s, axis[2] * s, math.cos(half))


def rotation_matrix(node_tm):
    """3x3 rotation from a NODE_TM (angle about axis)."""
    angle = node_tm[0]
    axis = (node_tm[4], node_tm[5], node_tm[6])
    x, y, z, w = quaternion_from_axis_angle(axis, angle)
    return (
        (1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)),
        (2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)),
        (2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)),
    )


# Models whose chunk NODE_TM carries a scale the client does not use. baboo_04's bark chunks are
# 30 cm wide raw; NODE_TM scales them by 3.23 and the "bamboo" becomes a 1 m thick striped column
# (NEXT-SESSION 147, A/B renders baboo04_A_scale.png / baboo04_B_noscale.png). Translation and
# rotation still apply - only the scale is skipped.
NO_CHUNK_SCALE = {"baboo_04"}


def needs_chunk_transform(mesh):
    """Whether a chunk's NODE_TM still has to be applied.

    Two placements exist in the client files. Props such as the bamboo store their vertices
    around the origin and carry the placement in NODE_TM. Map trees store vertices already in
    world centimetres (the brick-tree chunks sit around x 4600, not 0), and applying NODE_TM on
    top of that puts a 1.3 km tree over the gate. So a chunk whose vertices are far from the
    origin is taken as already placed.
    """
    positions = mesh["positions"]
    if not positions:
        return False
    if str(mesh.get("name", "")).startswith("__NO_TM__"):
        return False
    xs = [p[0] for p in positions]
    ys = [p[1] for p in positions]
    zs = [p[2] for p in positions]
    center = ((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5)
    # Some chunks already sit where their NODE_TM translation points (vertices authored in model
    # space). Applying that translation again doubles the offset and scatters the clump: baboo_04's
    # culms landed 3 m from the origin instead of 1.5 m, so they read as separate posts.
    tm = mesh.get("node_tm")
    if tm and abs(center[0] - tm[1]) < 10.0 and abs(center[2] - tm[3]) < 10.0:
        return False
    return max(abs(center[0]), abs(center[1]), abs(center[2])) < 1000.0


def transform_points(points, node_tm, use_scale=True):
    """Apply a chunk's own NODE_TM: scale, then rotate, then translate.

    Every mesh chunk in a .mod carries its own transform. Ignoring it stacks all chunks at the
    origin, which turned the tree chunks into planes floating over the gate. Chunks whose vertices
    are already in world space must not be moved; see needs_chunk_transform.
    """
    if not node_tm:
        return points
    position = (node_tm[1], node_tm[2], node_tm[3])
    scale = (node_tm[7], node_tm[8], node_tm[9]) if use_scale else (1.0, 1.0, 1.0)
    rotation = rotation_matrix(node_tm)
    out = []
    for p in points:
        scaled = (p[0] * scale[0], p[1] * scale[1], p[2] * scale[2])
        out.append((
            rotation[0][0] * scaled[0] + rotation[0][1] * scaled[1] + rotation[0][2] * scaled[2] + position[0],
            rotation[1][0] * scaled[0] + rotation[1][1] * scaled[1] + rotation[1][2] * scaled[2] + position[1],
            rotation[2][0] * scaled[0] + rotation[2][1] * scaled[1] + rotation[2][2] * scaled[2] + position[2],
        ))
    return out


def transform_normals(normals, node_tm):
    if not node_tm:
        return normals
    rotation = rotation_matrix(node_tm)
    out = []
    for n in normals:
        v = (rotation[0][0] * n[0] + rotation[0][1] * n[1] + rotation[0][2] * n[2],
             rotation[1][0] * n[0] + rotation[1][1] * n[1] + rotation[1][2] * n[2],
             rotation[2][0] * n[0] + rotation[2][1] * n[1] + rotation[2][2] * n[2])
        length = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1.0
        out.append((v[0] / length, v[1] / length, v[2] / length))
    return out


def build_gltf(objects, source_name, model_materials=None, bake_base=True, flip_v=True):
    """Build a glTF 2.0 document.

    ``flip_v`` defaults to the historical ``1 - v`` output for callers that were calibrated
    against it. LXJ-583 makes the 103 callers choose per texture format: DDS/TGA textures use the
    top-left origin shared by .mod/glTF/Unreal (same rule as export_mod_anim_gltf.py) and export
    raw (u, v) - the extra flip had put the horse head on white leg feathering instead of the
    chestnut face at the bottom-left of b_horse01/02. TIF textures are bottom-up relative to the
    MOD UVs, so those models keep the flip (see prepare_103_props.needs_tif_v_flip).
    ``flip_v=None`` selects the direction per face group from its material record's texture
    extension: TIF -> 1-v, DDS/TGA -> raw. Use this for models that mix both kinds.
    """
    bones = [o for o in objects if o["marker"] == BONE_MARKER]
    meshes = [o for o in objects if o["marker"] == MESH_MARKER]
    if not meshes:
        raise ValueError("no mesh in this file")

    # glTF coordinates: Y up, right handed, metres. The source is Z up, centimetres.
    # A skinned glTF ignores its node transform on import, so the importer's Y-up to Z-up turn
    # never reaches the vertices and every bamboo and grass clump ended up lying on its side
    # (baboo_01 measured 156 x 448 x 161 cm, long axis on Y). Bake the swap into a model whenever
    # any of its chunks is skinned; static models keep relying on the importer's rotation.
    bake_z_up = False  # the importer already turns Y-up into Z-up, skinned meshes included
    use_scale = (source_name or "").lower() not in NO_CHUNK_SCALE

    # Bake the pivot at the model's base, the way Unreal's Edit Pivot tool does it: move the
    # geometry so the origin sits on the lowest point. Every placement can then use the table
    # height as-is, with no per-spawn Z correction.
    base_up = None
    if bake_base:
        for candidate in meshes:
            points = candidate["positions"]
            if not candidate.get("bone_records") and needs_chunk_transform(candidate):
                points = transform_points(points, candidate.get("node_tm"), use_scale)
            for point in points:
                up = point[1] * 0.01
                if base_up is None or up < base_up:
                    base_up = up
    base_up = base_up or 0.0

    def convert_position(p):
        if bake_z_up:
            return (p[0] * 0.01, -p[2] * 0.01, p[1] * 0.01 - base_up)
        # LXJ-478 truth: the client does NOT mirror MOD geometry; it renders the stored
        # (left-handed) vertices directly.  STM/terrain/scatter negate Z
        # (glTF=(clientX, clientHeight, -clientZ)); this MOD exporter has always negated X
        # (glTF=(-clientX, clientHeight, clientZ)).  After UE's (x,z,y) import the MOD local
        # geometry is (-clientX, clientZ, clientY); the fixed Executive applies the client
        # axis+angle rotation as row-vector S*R*T, so MAP-OBJECTS actor yaw is
        # (180 - deg(angle)) % 360 (LXJ-544 / L114; the old +180 only matched angle = 0).
        # LXJ-479 tried aligning this exporter to Z negation; mesh positions/UVs matched but the
        # rendered grass changed (no LODs), so the change was reverted to preserve the accepted
        # look.  Do not change this sign casually.
        return (-p[0] * 0.01, p[1] * 0.01 - base_up, p[2] * 0.01)

    def convert_normal(n):
        if bake_z_up:
            return (n[0], -n[2], n[1])
        return (-n[0], n[1], n[2])

    binary = bytearray()
    buffer_views = []
    accessors = []

    def add_view(raw, target=None):
        while len(binary) % 4:
            binary.append(0)
        view = {"buffer": 0, "byteOffset": len(binary), "byteLength": len(raw)}
        if target:
            view["target"] = target
        binary.extend(raw)
        buffer_views.append(view)
        return len(buffer_views) - 1

    def add_accessor(view, component_type, count, kind, extra=None):
        accessor = {
            "bufferView": view,
            "componentType": component_type,
            "count": count,
            "type": kind,
        }
        if extra:
            accessor.update(extra)
        accessors.append(accessor)
        return len(accessors) - 1

    primitives = []
    materials = []
    if model_materials:
        for item in model_materials:
            materials.append({
                "name": item.get("diffuse") or item.get("name") or "material",
                "doubleSided": True,
                "pbrMetallicRoughness": {"baseColorFactor": [1.0, 1.0, 1.0, 1.0]},
            })
    else:
        materials.append({
            "name": "default",
            "doubleSided": True,
            "pbrMetallicRoughness": {"baseColorFactor": [1.0, 1.0, 1.0, 1.0]},
        })

    def material_index_for_group(group_mtl):
        index = record_index_for_group(model_materials, group_mtl)
        if index is None:
            index = len(model_materials) - 1 - group_mtl if model_materials else 0
        if index < 0 or index >= len(materials):
            index = 0
        return index

    def group_flip_v(group_mtl):
        if flip_v is not None:
            return bool(flip_v)
        index = material_index_for_group(group_mtl)
        record = model_materials[index] if model_materials else None
        return material_record_needs_v_flip(record)

    for mesh_index, mesh in enumerate(meshes):
        vertex_num = mesh["vertex_num"]
        source_positions = mesh["positions"]
        source_normals = mesh["normals"]
        if not mesh.get("bone_records") and needs_chunk_transform(mesh):
            node_tm = mesh.get("node_tm")
            source_positions = transform_points(source_positions, node_tm, use_scale)
            source_normals = transform_normals(source_normals, node_tm)

        # Positions.
        converted = [convert_position(p) for p in source_positions]
        raw_positions = b"".join(struct.pack("<3f", *p) for p in converted)
        pos_view = add_view(raw_positions, 34962)
        pos_min = [min(p[i] for p in converted) for i in range(3)]
        pos_max = [max(p[i] for p in converted) for i in range(3)]
        pos_acc = add_accessor(pos_view, 5126, vertex_num, "VEC3",
                               {"min": pos_min, "max": pos_max})

        # Normals.
        raw_normals = b"".join(struct.pack("<3f", *convert_normal(n)) for n in source_normals)
        norm_view = add_view(raw_normals, 34962)
        norm_acc = add_accessor(norm_view, 5126, vertex_num, "VEC3")

        triangles = mesh["triangles"]
        groups = mesh.get("groups") or [(0, 0, len(triangles))]
        uv_accs = {}

        def add_uv_accessor(use_flip):
            raw_uvs = b"".join(struct.pack("<2f", u, (1.0 - v) if use_flip else v)
                               for u, v in mesh["uvs"][:vertex_num])
            while len(raw_uvs) < vertex_num * 8:
                raw_uvs += struct.pack("<2f", 0.0, 0.0)
            uv_view = add_view(raw_uvs, 34962)
            return add_accessor(uv_view, 5126, vertex_num, "VEC2")

        # LXJ-583: V orientation is explicit. Legacy callers keep the historical flip; 103 MOD
        # props pass the per-texture rule (DDS/TGA raw, TIF flip) from prepare_103_props. The
        # client's raw horse-head v 0.56..1.00 lands on the chestnut face; 1-v landed on white
        # leg feathering. TIF textures are stored bottom-up relative to the MOD UVs.
        # LXJ-584: flip_v=None builds only the TEXCOORD versions this mesh needs and each
        # primitive selects its own, so TIF leaf cards and TGA bark in one bamboo stay correct.
        if flip_v is None:
            needed = sorted({group_flip_v(group[0]) for group in groups if group[2] > 0}) or [False]
            for use_flip in needed:
                uv_accs[use_flip] = add_uv_accessor(use_flip)
            uv_acc = uv_accs[needed[0]]
        else:
            uv_acc = add_uv_accessor(bool(flip_v))
            uv_accs[bool(flip_v)] = uv_acc

        attributes = {
            "POSITION": pos_acc,
            "NORMAL": norm_acc,
            "TEXCOORD_0": uv_acc,
        }

        # Skinning, when this chunk has any: four influences per vertex, padded with zeroes.
        if EXPORT_SKIN and mesh.get("bone_records"):
            joints = []
            weights = []
            starts = mesh["influence_starts"]
            records = mesh["bone_records"]
            for v in range(vertex_num):
                if v < len(starts):
                    bones_num, bone_start = starts[v]
                else:
                    bones_num, bone_start = 0, 0
                entry_joints = []
                entry_weights = []
                for k in range(bones_num):
                    record_index = bone_start + k
                    if 0 <= record_index < len(records):
                        bone_index, weight = records[record_index]
                        entry_joints.append(bone_index)
                        entry_weights.append(weight)
                while len(entry_joints) < 4:
                    entry_joints.append(0)
                    entry_weights.append(0.0)
                total = sum(entry_weights)
                if total > 1e-6:
                    entry_weights = [w / total for w in entry_weights]
                joints.append(entry_joints[:4])
                weights.append(entry_weights[:4])

            raw_joints = b"".join(struct.pack("<4H", *j) for j in joints)
            joint_view = add_view(raw_joints, 34962)
            attributes["JOINTS_0"] = add_accessor(joint_view, 5123, vertex_num, "VEC4")

            raw_weights = b"".join(struct.pack("<4f", *w) for w in weights)
            weight_view = add_view(raw_weights, 34962)
            attributes["WEIGHTS_0"] = add_accessor(weight_view, 5126, vertex_num, "VEC4")

        # One primitive per face group, each with the material its dwMtlIndex names. A model can
        # carry several materials (bamboo: leaf cards + bark), and the group index is the only
        # authoritative mapping - guessing from the chunk name put leaf cards on the stems.
        for group_mtl, group_start, group_faces in groups:
            flat = []
            for tri in triangles[group_start:group_start + group_faces]:
                flat.extend((tri[0], tri[2], tri[1]))  # flipped winding after the X mirror
            if not flat:
                continue
            raw_indices = b"".join(struct.pack("<H", i) for i in flat)
            index_view = add_view(raw_indices, 34963)
            index_acc = add_accessor(index_view, 5123, len(flat), "SCALAR")
            # LXJ-582: dwMtlIndex is the material record's FILE_MATERIAL_HEADER.dwIndex key; the client
            # looks it up directly (pMtlList->GetMaterial(faceGroup->GetMtlIndex())). 103 MODs number
            # dwIndex n..1 (1-based), others n-1..0. The old len-1-group_mtl formula only matched the
            # 0-based tables (bamboo/tree leaf cards) and put the horse head chunk (group 6) on record 1
            # = cargo atlas instead of record 2 = b_horse01/02.
            index = material_index_for_group(group_mtl)
            primitive_attributes = attributes
            if flip_v is None:
                primitive_attributes = dict(attributes)
                primitive_attributes["TEXCOORD_0"] = uv_accs[group_flip_v(group_mtl)]
            primitives.append({
                "attributes": primitive_attributes,
                "indices": index_acc,
                "material": index,
            })

    # Nodes: one per bone plus the mesh.
    nodes = []
    bone_order = sorted(bones, key=lambda b: b["index"])

    # Map source object index to glTF node index.
    node_of = {}
    for i, bone in enumerate(bone_order):
        node_of[bone["index"]] = i

    bone_transforms = {}
    for i, bone in enumerate(bone_order):
        ang = bone["node_tm"][0]
        axis = bone["node_tm"][4:7]
        pos = bone["node_tm"][1:4]
        scale = bone["node_tm"][7:10]
        quat = quaternion_from_axis_angle(axis, ang)
        # Same conversion as the vertices (convert_position): centimetres to metres, no axis
        # swap. The bones used the old (x, z, -y) swap after the vertices stopped doing it, so
        # every skinned prop was deformed into a lattice of detached leaf cards (2026-11-28).
        if bake_z_up:
            pos = swap_to_z_up(pos)
            quat = conjugate_quat(quat, Z_UP_QUAT)
        node = {
            "name": bone["name"] or ("bone_%d" % bone["index"]),
            "translation": [pos[0] * 0.01, pos[1] * 0.01, pos[2] * 0.01],
            "rotation": [quat[0], quat[1], quat[2], quat[3]],
            "scale": [scale[0], scale[1], scale[2]],
        }
        children = [node_of[b["index"]] for b in bone_order
                    if b["parent"] == bone["index"] and b["index"] in node_of]
        if children:
            node["children"] = children
        bone_transforms[i] = (node["translation"], node["rotation"], node["scale"])
        nodes.append(node)

    skinned = EXPORT_SKIN and any(m.get("bone_records") for m in meshes)
    mesh_node = len(nodes)
    node = {
        "name": meshes[0]["name"] or "mesh",
        "mesh": 0,
    }
    if skinned:
        node["skin"] = 0
    nodes.append(node)

    roots = [node_of[b["index"]] for b in bone_order
             if b["parent"] == ROOT_PARENT or b["parent"] not in node_of]

    joint_node_indices = [node_of[b["index"]] for b in bone_order]

    gltf = {
        "asset": {"version": "2.0", "generator": "LingXuJie mod exporter"},
        "scene": 0,
        "scenes": [{"nodes": roots + [mesh_node]}],
        "nodes": nodes,
        "meshes": [{
            "name": source_name,
            "primitives": primitives,
        }],
        "materials": materials,
        "bufferViews": buffer_views,
        "accessors": accessors,
        "buffers": [{"byteLength": len(binary)}],
    }
    if skinned:
        parent_of = {}
        for i, bone in enumerate(bone_order):
            parent_of[i] = node_of.get(bone["parent"])
        gltf["skins"] = [{
            "joints": joint_node_indices,
            "inverseBindMatrices": add_inverse_bind(binary, buffer_views, accessors,
                                                    joint_node_indices, parent_of,
                                                    bone_transforms),
        }]
        # The bind matrices are appended after the buffers array was written, so the declared
        # length has to be refreshed or the importer refuses the file ("buffer size mismatch").
        gltf["bufferViews"] = buffer_views
        gltf["accessors"] = accessors
        gltf["buffers"][0]["byteLength"] = len(binary)
    return gltf, bytes(binary)


def _multiply4(a, b):
    out = [0.0] * 16
    for column in range(4):
        for row in range(4):
            out[column * 4 + row] = sum(a[k * 4 + row] * b[column * 4 + k] for k in range(4))
    return out


def _trs4(translation, rotation, scale):
    x, y, z, w = rotation
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    wx, wy, wz = w * x, w * y, w * z
    m = [0.0] * 16
    m[0] = (1 - 2 * (yy + zz)) * scale[0]
    m[1] = 2 * (xy + wz) * scale[0]
    m[2] = 2 * (xz - wy) * scale[0]
    m[4] = 2 * (xy - wz) * scale[1]
    m[5] = (1 - 2 * (xx + zz)) * scale[1]
    m[6] = 2 * (yz + wx) * scale[1]
    m[8] = 2 * (xz + wy) * scale[2]
    m[9] = 2 * (yz - wx) * scale[2]
    m[10] = (1 - 2 * (xx + yy)) * scale[2]
    m[12], m[13], m[14] = translation
    m[15] = 1.0
    return m


def _inverse4(m):
    rows = [[m[column * 4 + row] for column in range(4)]
            + [1.0 if row == column else 0.0 for column in range(4)]
            for row in range(4)]
    for i in range(4):
        pivot = max(range(i, 4), key=lambda r: abs(rows[r][i]))
        rows[i], rows[pivot] = rows[pivot], rows[i]
        value = rows[i][i]
        if abs(value) < 1e-12:
            return [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0,
                    0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]
        rows[i] = [v / value for v in rows[i]]
        for r in range(4):
            if r == i:
                continue
            factor = rows[r][i]
            rows[r] = [rows[r][c] - factor * rows[i][c] for c in range(8)]
    out = [0.0] * 16
    for row in range(4):
        for column in range(4):
            out[column * 4 + row] = rows[row][4 + column]
    return out


def add_inverse_bind(binary, buffer_views, accessors, joint_node_indices, parent_of, transforms):
    """Inverse bind = inverse of each joint's bind-pose world matrix.

    The .mod vertices are already in the bind pose (.anm carries no bone positions), so at rest
    bone * inverse-bind must be the identity. Identity bind matrices transformed every vertex by
    its bone a second time, which deformed the skinned props.
    """
    while len(binary) % 4:
        binary.append(0)
    view = {"buffer": 0, "byteOffset": len(binary), "byteLength": 64 * len(joint_node_indices)}
    binary.extend(b"\x00" * (64 * len(joint_node_indices)))
    offset = view["byteOffset"]

    world = {}

    def world_of(node):
        if node in world:
            return world[node]
        matrix = _trs4(*transforms[node])
        parent = parent_of.get(node)
        if parent is not None:
            matrix = _multiply4(world_of(parent), matrix)
        world[node] = matrix
        return matrix

    for i, node in enumerate(joint_node_indices):
        bind = _inverse4(world_of(node))
        binary[offset + i * 64:offset + (i + 1) * 64] = struct.pack("<16f", *bind)
    buffer_views.append(view)
    accessors.append({
        "bufferView": len(buffer_views) - 1,
        "componentType": 5126,
        "count": len(joint_node_indices),
        "type": "MAT4",
    })
    return len(accessors) - 1


def write_sidecar(output, meshes, model_materials, bounds=None):
    # Sidecar: one entry per primitive, in slot order, so the importer can bind the right texture
    # to each material slot without guessing from chunk names.
    slots = []
    for mesh in meshes:
        groups = mesh.get("groups") or [(0, 0, len(mesh["triangles"]))]
        for group_mtl, _start, faces in groups:
            if faces <= 0:
                continue
            index = record_index_for_group(model_materials, group_mtl)
            if index is None:
                index = len(model_materials) - 1 - group_mtl if model_materials else 0
            if index < 0 or index >= len(model_materials):
                index = 0
            item = model_materials[index] if model_materials else {}
            slots.append({
                "material": item.get("name", ""),
                "diffuse": item.get("diffuse", ""),
                "opacity": item.get("opacity", ""),
            })
    sidecar = os.path.splitext(output)[0] + ".materials.json"
    with open(sidecar, "w", encoding="utf-8") as handle:
        json.dump({"slots": slots, "bounds": bounds or {}}, handle, indent=1)




def main():
    if len(sys.argv) < 2:
        print("usage: python export_mod_gltf.py <mod path> [out .gltf]")
        return
    source = sys.argv[1]
    output = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(source)[0] + ".gltf"

    objects = parse(source)
    bones = [o for o in objects if o["marker"] == BONE_MARKER]
    meshes = [o for o in objects if o["marker"] == MESH_MARKER]
    print("%s: %d objects (%d bones, %d meshes)"
          % (os.path.basename(source), len(objects), len(bones), len(meshes)))
    if not meshes:
        print("  no mesh; skipping")
        return

    mesh = meshes[0]
    print("  vertex_num=%d triangles=%d influence_records=%d"
          % (mesh["vertex_num"], len(mesh["triangles"]), len(mesh["bone_records"])))

    model_materials = parse_materials(source)
    gltf, blob = build_gltf(objects, os.path.splitext(os.path.basename(source))[0],
                            model_materials)

    folder = os.path.dirname(output)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)

    bin_path = os.path.splitext(output)[0] + ".bin"
    with open(bin_path, "wb") as handle:
        handle.write(blob)
    gltf["buffers"][0]["uri"] = os.path.basename(bin_path)

    with open(output, "w", encoding="utf-8") as handle:
        json.dump(gltf, handle, indent=1)

    low = [1e9, 1e9, 1e9]
    high = [-1e9, -1e9, -1e9]
    for accessor in gltf["accessors"]:
        if accessor.get("type") == "VEC3" and "min" in accessor:
            for axis in range(3):
                low[axis] = min(low[axis], accessor["min"][axis])
                high[axis] = max(high[axis], accessor["max"][axis])
    bounds = {"min": low, "max": high} if low[0] < 1e8 else {}
    write_sidecar(output, meshes, model_materials, bounds)

    print("  wrote %s (%d bytes) and %s (%d bytes)"
          % (output, os.path.getsize(output), bin_path, len(blob)))
    print("  nodes=%d skin joints=%d accessors=%d"
          % (len(gltf["nodes"]),
             len(gltf.get("skins", [{"joints": []}])[0]["joints"]),
             len(gltf["accessors"])))


if __name__ == "__main__":
    main()
