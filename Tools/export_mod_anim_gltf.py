"""Export a mod plus an anm as a single glTF carrying both the skinned mesh and the animation.

The two formats are separately verified, and the bone names line up: the bird's mod declares
Bone01 through Bone09 and its anm declares the same nine plus two objects that are not bones.
So this is assembly, not discovery.

Time comes from ticks over four thousand eight hundred, which is the constant that makes the
measured one hundred sixty ticks per frame land on exactly thirty frames per second.

    python Tools/export_mod_anim_gltf.py <mod> <anm> <out.gltf>
"""

import json
import math
import os
import struct
import sys

MOD_HEADER = 8
MOD_MESH_MARKER = 0xF4000000
MOD_BONE_MARKER = 0xF5000000
MOD_BASE_OBJECT = 324
MOD_MESH_HEADER = 48
MOD_PHYSIQUE_HEADER = 12
MOD_PHYSIQUE_VERTEX = 5
MOD_BONE_SIZE = 44
MOD_ROOT_PARENT = 0xFFFFFFFF

# mesh_flag bit fields, from the client's mesh_flag.h.
SHADE_TYPE_LIGHT_MAP = 0x03      # light texture instead of normals
TRANSFORM_TYPE_ALIGN_VIEW = 0x30  # billboard; also no normals

ANM_MARKER = b"\x00\xF0\x00\x00"
ANM_OBJECT_HEADER = 152
ANM_POS_KEY = 20
ANM_ROT_KEY = 24
ANM_SCALE_KEY = 36   # u32 ticks + u32 frame + VECTOR3 scale + VECTOR3 axis + float angle

TICKS_PER_SECOND = 4800.0


def read_name(data, offset, length=128):
    raw = data[offset:offset + length]
    end = raw.find(b"\x00")
    if end > 0:
        raw = raw[:end]
    try:
        return raw.decode("gbk")
    except UnicodeDecodeError:
        return raw.decode("latin-1", errors="replace")


# ---------------------------------------------------------------- mod ----------

def parse_mod(path):
    data = open(path, "rb").read()
    objects = []
    offset = 28
    while offset + 12 <= len(data):
        marker = struct.unpack_from("<I", data, offset)[0]
        size = struct.unpack_from("<I", data, offset + 4)[0]
        if size <= 0 or offset + MOD_HEADER + size > len(data) + 4:
            break
        payload = offset + MOD_HEADER
        if marker in (MOD_BONE_MARKER, MOD_MESH_MARKER):
            entry = {
                "marker": marker,
                "index": struct.unpack_from("<I", data, payload)[0],
                "parent": struct.unpack_from("<I", data, payload + 192)[0],
                "name": read_name(data, payload + 196),
                "node_tm": struct.unpack_from("<13f", data, payload + 4),
                "node_matrix": struct.unpack_from("<16f", data, payload + 4 + 56),
            }
            if marker == MOD_MESH_MARKER:
                entry.update(read_mod_mesh(data, payload))
            objects.append(entry)
        offset = payload + size
    return objects


def recompute_normals(positions, triangles, normals):
    """Repair the client's normals when they are zero or point inward.

    Measured on m_body01: 72 of 355 vertex normals are zero-length and roughly half of the faces
    disagree with the stored normals, which renders as hard black patches on the skin in UE (the
    client does not use them the same way). When either defect is present, rebuild smooth normals
    from the triangles, orienting every face away from the mesh centre so the result is outward.
    Meshes with sane normals are returned untouched.
    """
    zero = sum(1 for n in normals if n[0] * n[0] + n[1] * n[1] + n[2] * n[2] < 1e-8)
    inward = 0
    total = 0
    for triangle in triangles:
        try:
            a, b, c = triangle
            pa, pb, pc = positions[a], positions[b], positions[c]
        except (IndexError, ValueError):
            continue
        ux, uy, uz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
        vx, vy, vz = pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        length = (nx * nx + ny * ny + nz * nz) ** 0.5
        if length < 1e-6:
            continue
        mx = (normals[a][0] + normals[b][0] + normals[c][0]) / 3.0
        my = (normals[a][1] + normals[b][1] + normals[c][1]) / 3.0
        mz = (normals[a][2] + normals[b][2] + normals[c][2]) / 3.0
        total += 1
        if mx * nx + my * ny + mz * nz < 0:
            inward += 1
    if zero == 0 and (total == 0 or inward < total * 0.2):
        return normals

    center = [sum(p[i] for p in positions) / len(positions) for i in range(3)]
    accumulated = [[0.0, 0.0, 0.0] for _ in positions]
    for triangle in triangles:
        try:
            a, b, c = triangle
            pa, pb, pc = positions[a], positions[b], positions[c]
        except (IndexError, ValueError):
            continue
        ux, uy, uz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
        vx, vy, vz = pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        cx = (pa[0] + pb[0] + pc[0]) / 3.0
        cy = (pa[1] + pb[1] + pc[1]) / 3.0
        cz = (pa[2] + pb[2] + pc[2]) / 3.0
        if nx * (cx - center[0]) + ny * (cy - center[1]) + nz * (cz - center[2]) < 0:
            nx, ny, nz = -nx, -ny, -nz
        for vertex in (a, b, c):
            accumulated[vertex][0] += nx
            accumulated[vertex][1] += ny
            accumulated[vertex][2] += nz
    rebuilt = []
    for normal in accumulated:
        length = (normal[0] ** 2 + normal[1] ** 2 + normal[2] ** 2) ** 0.5
        if length < 1e-8:
            rebuilt.append((0.0, 0.0, 1.0))
        else:
            rebuilt.append((normal[0] / length, normal[1] / length, normal[2] / length))
    return rebuilt


def read_mod_mesh(data, payload):
    """Read one mesh block, degrading rather than failing when a block is short.

    A handful of files claim a block that runs a few bytes past the end of the data, which makes
    every packed read at the tail throw. Those files still have usable geometry - the positions and
    indices are fine - so the reads are guarded and anything missing is substituted. A batch that
    stops on the seventh file tells you less than one that exports it approximately and says so.
    """
    def safe_unpack(fmt, offset, fallback):
        try:
            return struct.unpack_from(fmt, data, offset)
        except struct.error:
            return fallback

    cursor = payload + MOD_BASE_OBJECT
    header = safe_unpack("<9I", cursor, (0, 0, 0, 0, 0, 0, 0, 0, 0))
    (max_v, vertex_num, orig_v, ext_v, tex_v, mtl,
     face_group_num, mesh_flag, grid) = header
    cursor += MOD_MESH_HEADER

    if vertex_num <= 0 or vertex_num > 500000:
        raise ValueError("vertex count implausible: %d" % vertex_num)

    positions = []
    for i in range(vertex_num):
        values = safe_unpack("<3f", cursor + i * 12, (0.0, 0.0, 0.0))
        positions.append(values)
    cursor += 12 * vertex_num

    uvs = []
    for i in range(tex_v):
        values = safe_unpack("<2f", cursor + i * 8, (0.0, 0.0))
        uvs.append(values)
    cursor += 8 * tex_v
    cursor += 4 * ext_v

    # Each face group names its own material. Keeping the groups separate is what allows one
    # primitive per material, and therefore more than one slot in the engine.
    triangles = []
    groups = []
    truncated = False
    for _ in range(face_group_num):
        group = safe_unpack("<7I", cursor, None)
        if group is None:
            truncated = True
            break
        (g_mtl, g_index, faces_num, max_faces, vindex, light1, light2) = group
        cursor += 28
        group_triangles = []
        for i in range(faces_num):
            tri = safe_unpack("<3H", cursor + i * 6, None)
            if tri is None:
                truncated = True
                break
            triangles.append(tri)
            group_triangles.append(tri)
        cursor += 2 * faces_num * 3
        cursor += 8 * light1 + 8 * light2
        if group_triangles:
            groups.append({"material": g_mtl, "slot": g_index, "triangles": group_triangles})

    phy = safe_unpack("<3I", cursor, (0, 0, 0))
    phy_verts, phy_bones, phy_alloc = phy
    cursor += MOD_PHYSIQUE_HEADER

    starts = []
    for _ in range(phy_verts):
        bones_num = data[cursor] if cursor < len(data) else 0
        start = safe_unpack("<I", cursor + 1, (0,))[0]
        starts.append((bones_num, start))
        cursor += MOD_PHYSIQUE_VERTEX

    records = []
    # Most meshes store 44-byte influence records, but m_shoes01 uses 32-byte ones. Reading the
    # wrong stride produced garbage bone indices (e.g. 3224002256) and detached shoes. Pick the
    # stride whose first eight bytes look like (bone index, weight) for the most records.
    def score_stride(stride):
        good = 0
        for index in range(phy_bones):
            offset = cursor + index * stride
            bone, weight = safe_unpack("<If", offset, (1 << 30, -1.0))
            if 0 <= bone < 512 and 0.0 <= weight <= 1.0:
                good += 1
        return good

    strides = (44, 32, 16, 8)
    record_stride = max(strides, key=score_stride)
    # m_shoes01 says 50 bones in the header but its 68 start entries point at records 0..67. Reading
    # only phy_bones leaves the last 18 vertices without a record (they stay at the bind pose and one
    # shoe floats). Read as many records as the starts actually address.
    needed = phy_bones
    if starts:
        needed = max(needed, max(start + count for count, start in starts))
    for _ in range(needed):
        values = safe_unpack("<If3f", cursor, (0, 0.0, 0.0, 0.0, 0.0))
        # BONE is (index, weight, v3Offset, v3NormalOffset, v3TangentOffset).
        # Keep the authored bone-local position as well as the blend weight.
        records.append((values[0], values[1], values[2:5]))
        cursor += record_stride

    # Normals are conditional, not unconditional. The client reads them only when the mesh is
    # neither light-mapped nor view-aligned:
    #
    #   if (shadeType == SHADE_TYPE_LIGHT_MAP)                 read a light texture instead
    #   else if (transformType != TRANSFORM_TYPE_ALIGN_VIEW)   read the normals
    #
    # Reading them anyway runs past the end of the mesh, which is what the batch failures were.
    shade_type = mesh_flag & 0x0000000F
    transform_type = mesh_flag & 0x000000F0
    has_normals = (shade_type != SHADE_TYPE_LIGHT_MAP
                   and transform_type != TRANSFORM_TYPE_ALIGN_VIEW
                   and cursor + 12 * vertex_num <= len(data))

    if has_normals:
        normals = [struct.unpack_from("<3f", data, cursor + i * 12)
                   for i in range(vertex_num)]
    else:
        # A mesh without normals still needs the attribute for glTF, so it gets a constant up
        # vector. Shading will be flat, which is what the source says by omitting them.
        normals = [(0.0, 0.0, 1.0)] * vertex_num

    normals = recompute_normals(positions, triangles, normals)
    return {"vertex_num": vertex_num, "positions": positions, "uvs": uvs,
            "triangles": triangles, "groups": groups,
            "influence_starts": starts,
            "bone_records": records, "normals": normals,
            "has_normals": has_normals, "mesh_flag": mesh_flag,
            "truncated": truncated}


# ---------------------------------------------------------------- anm ----------

def anm_first_block(data):
    """Find where the motion blocks really begin.

    The header length is not fixed - a bird animation starts its first block at byte two hundred six
    and an earlier one at two hundred nine - so the scan looks for the block marker. Scanning for
    the marker alone is not enough: some headers contain the same four bytes by coincidence, and
    accepting one of those produces a block whose key counts demand thirteen billion bytes.

    A real block also carries a printable object name, and the longer of two candidate walks is the
    real one. Both checks together separate the two.
    """
    markers = [i for i in range(len(data) - 8) if data[i:i + 4] == ANM_MARKER]
    best = None
    for candidate in markers[:64]:
        size = struct.unpack_from("<I", data, candidate + 4)[0]
        if size < ANM_OBJECT_HEADER or candidate + 8 + size > len(data):
            continue
        payload = candidate + 8
        if not anm_name_plausible(data, payload + 20):
            continue

        offset = candidate
        blocks = 0
        while offset + 8 <= len(data) and data[offset:offset + 4] == ANM_MARKER:
            block_size = struct.unpack_from("<I", data, offset + 4)[0]
            block_payload = offset + 8
            if block_size < ANM_OBJECT_HEADER or block_payload + block_size > len(data):
                break
            (_obj, rot_n, pos_n, scale_n, _mesh) = struct.unpack_from(
                "<5I", data, block_payload)
            required = (ANM_OBJECT_HEADER + pos_n * ANM_POS_KEY + rot_n * ANM_ROT_KEY
                        + scale_n * ANM_SCALE_KEY)
            if required > block_size:
                break
            offset = block_payload + block_size
            blocks += 1
            if blocks > 5000:
                break

        if best is None or blocks > best[1]:
            best = (candidate, blocks)
        if blocks > 0 and candidate == markers[0]:
            # The very first marker that works is almost always the right one; stop early.
            break
    return best[0] if best else None


def anm_name_plausible(data, offset, length=128):
    """A block name is a short printable string, not control codes."""
    raw = data[offset:offset + length]
    if not raw:
        return False
    end = raw.find(b"\x00")
    if end < 0:
        end = len(raw)
    text = raw[:end]
    if len(text) < 2:
        return False
    for byte in text:
        if byte < 0x20:
            return False
    return True


def parse_anm(path):
    data = open(path, "rb").read()
    start = anm_first_block(data)
    if start is None:
        return {}

    tracks = {}
    offset = start
    while offset + 8 <= len(data) and data[offset:offset + 4] == ANM_MARKER:
        size = struct.unpack_from("<I", data, offset + 4)[0]
        payload = offset + 8
        if size < ANM_OBJECT_HEADER or payload + size > len(data):
            break

        header = struct.unpack_from("<5I", data, payload)
        (obj_index, rot_n, pos_n, scale_n, mesh_n) = header

        # Self-check: the declared key counts have to fit inside the block. They need not fill it
        # exactly, because a block with animated mesh keys carries variable-length vertex and UV
        # arrays after the scale keys, whose size depends on the mesh rather than on the counts.
        #
        #   expected = 152 + pos*20 + rot*24 + scale*40
        #   expected <= size      and the remainder belongs to the animated mesh keys
        #
        # Requiring equality stopped the walk at the first such block, which is why files with
        # seventy blocks appeared to contain five.
        required = (ANM_OBJECT_HEADER + pos_n * ANM_POS_KEY + rot_n * ANM_ROT_KEY
                    + scale_n * ANM_SCALE_KEY)
        if required > size:
            break

        name = read_name(data, payload + 20)
        cursor = payload + ANM_OBJECT_HEADER

        positions = []
        for i in range(pos_n):
            ticks, frame, x, y, z = struct.unpack_from("<II3f", data, cursor + i * ANM_POS_KEY)
            positions.append((ticks, (x, y, z)))
        cursor += pos_n * ANM_POS_KEY

        rotations = []
        for i in range(rot_n):
            ticks, frame, qx, qy, qz, qw = struct.unpack_from(
                "<II4f", data, cursor + i * ANM_ROT_KEY)
            rotations.append((ticks, (qx, qy, qz, qw)))
        cursor += rot_n * ANM_ROT_KEY

        scales = []
        for i in range(scale_n):
            ticks, frame, sx, sy, sz = struct.unpack_from(
                "<II3f", data, cursor + i * ANM_SCALE_KEY)
            scales.append((ticks, (sx, sy, sz)))
        cursor += scale_n * ANM_SCALE_KEY

        if positions or rotations or scales:
            tracks[name] = {"positions": positions, "rotations": rotations, "scales": scales}
        offset = payload + size
    return tracks


# ------------------------------------------------------------- gltf -----------

def unit_quat(q):
    """Normalise a quaternion. glTF requires unit quaternions, and Interchange asserts on any node
    whose rotation is not unit length (Node.Transform.IsValid(), GLTFReader.cpp:1304); the client's
    source transforms are not exactly orthonormal, so the raw decomposition sometimes lands at
    0.9966 or 0.7071. Measured 2026-12-01 on character_replica (Bone31/Bone33 were 0.707)."""
    length = math.sqrt(sum(v * v for v in q))
    if length < 1e-8:
        return [0.0, 0.0, 0.0, 1.0]
    return [v / length for v in q]


def axis_angle_quat(axis, angle):
    length = math.sqrt(axis[0] ** 2 + axis[1] ** 2 + axis[2] ** 2)
    if length < 1e-8:
        return (0.0, 0.0, 0.0, 1.0)
    half = angle * 0.5
    s = math.sin(half) / length
    return (axis[0] * s, axis[1] * s, axis[2] * s, math.cos(half))


def build(objects, animations, source_name, extra_objects=None, single_bone=False, mirror_whole=False,
          centre_override=None, part_mirror=True):
    bones = [o for o in objects if o["marker"] == MOD_BONE_MARKER]
    meshes = [o for o in objects if o["marker"] == MOD_MESH_MARKER]
    mesh = meshes[0]

    def restore_hair02_positions(each, source_bones):
        """Use the client's runtime BONE.v3Offset position for this measured hair02 source delta."""
        restored = list(each["positions"])
        moved = []
        for vertex, (count, start) in enumerate(each["influence_starts"]):
            if count != 1:
                continue
            record = each["bone_records"][start]
            matrix = source_bones[record[0]]["node_matrix"]
            p = record[2]
            restored[vertex] = (
                p[0] * matrix[0] + p[1] * matrix[4] + p[2] * matrix[8] + matrix[12],
                p[0] * matrix[1] + p[1] * matrix[5] + p[2] * matrix[9] + matrix[13],
                p[0] * matrix[2] + p[1] * matrix[6] + p[2] * matrix[10] + matrix[14])
            moved.append(math.dist(each["positions"][vertex], restored[vertex]))
        each["positions"] = restored
        print("  restored hair02 positions from authored bone offsets; max=%.6f cm; vertex=%d"
              % (max(moved), moved.index(max(moved))))

    # CN2025 hair02 vertex 108 has a measured 0.0704 cm difference between the ordinary position
    # array and BONE.v3Offset. The client's DLL transforms the latter, not the former. Do this for
    # hair02 whether it is the base part or a merged extra; the verified hair03 path below is intact.
    for each in meshes:
        if each.get("name") == "m_hair02":
            restore_hair02_positions(each, {bone["index"]: bone for bone in bones})

    # A character is five .mod files on one skeleton (hair, face, body, hand, shoes), and the engine
    # will not let a SkeletalMesh adopt another asset's Skeleton from Python ("Property 'Skeleton'
    # ... is read-only"). Importing them separately also centres each file on its own vertices, so
    # the hair would sit at the origin instead of on the head. Merging them here, before export,
    # gives one skinned mesh with one shared centre and one animation.
    extra_objects = extra_objects or []
    canonical_by_name = {}
    for bone in bones:
        if bone.get("name"):
            canonical_by_name[bone["name"]] = bone["index"]
    for others in extra_objects:
        extra_bones = [o for o in others if o["marker"] == MOD_BONE_MARKER]
        index_map = {}
        for bone in extra_bones:
            canonical = canonical_by_name.get(bone.get("name"))
            if canonical is not None:
                index_map[bone["index"]] = canonical
        extra_meshes = [o for o in others if o["marker"] == MOD_MESH_MARKER]
        for each in extra_meshes:
            if each.get("name") == "m_hair03":
                # Official source behaviour: CPhysique transforms BONE.v3Offset, not the mesh's
                # position array (typedef.h:787-794; Physique.cpp:234-243). Some hair03 world
                # positions differ from that authored skin data: reconstructing the offsets moves them
                # by up to 1.7487 source units. Rebuild only this affected part before re-indexing;
                # its own bind matrices are the ones that produced those offsets.
                source_bones = {bone["index"]: bone for bone in extra_bones}
                restored = list(each["positions"])
                for vertex, (count, start) in enumerate(each["influence_starts"]):
                    if count != 1:
                        continue
                    record = each["bone_records"][start]
                    matrix = source_bones[record[0]]["node_matrix"]
                    p = record[2]
                    restored[vertex] = (
                        p[0] * matrix[0] + p[1] * matrix[4] + p[2] * matrix[8] + matrix[12],
                        p[0] * matrix[1] + p[1] * matrix[5] + p[2] * matrix[9] + matrix[13],
                        p[0] * matrix[2] + p[1] * matrix[6] + p[2] * matrix[10] + matrix[14])
                each["positions"] = restored
                print("  restored hair03 positions from authored bone offsets")
            if each.get("name") == "m_hair02":
                restore_hair02_positions(each, {bone["index"]: bone for bone in extra_bones})
            # Re-index every skin influence onto the body's bone list; unknown bones fall back to
            # the root, which is the same thing the engine does when skeletons are compatible.
            each["bone_records"] = [
                (index_map.get(record[0], 0), record[1])
                for record in each["bone_records"]
            ]
        print("  merged %d block(s) from an extra part (%d/%d bones matched)"
              % (len(extra_meshes), len(index_map), len(extra_bones)))
        meshes.extend(extra_meshes)

    def cp(p):
        return (p[0] * 0.01, p[2] * 0.01, -p[1] * 0.01)

    def cn(n):
        return (n[0], n[2], -n[1])

    binary = bytearray()
    views = []
    accessors = []

    def add_view(raw, target=None):
        while len(binary) % 4:
            binary.append(0)
        view = {"buffer": 0, "byteOffset": len(binary), "byteLength": len(raw)}
        if target:
            view["target"] = target
        binary.extend(raw)
        views.append(view)
        return len(views) - 1

    def add_accessor(view, ctype, count, kind, extra=None):
        accessor = {"bufferView": view, "componentType": ctype, "count": count, "type": kind}
        if extra:
            accessor.update(extra)
        accessors.append(accessor)
        return len(accessors) - 1

    def emit_mesh(each, shared_centre, joint_of, rigid_joint=None, mirror_head_group=False):
        """Write one mesh block as a primitive; each block carries its own skin data.

        Two transforms are needed and both were missing at first.

        The object carries a NODE_TM whose mat4 holds rotation, scale and translation together. A
        character's parts are placed by it - one mesh sits a hundred and twelve centimetres up and
        another is rotated a hundred fifteen degrees around Y - so skipping it leaves the pieces
        scattered, and the model lies flat. The matrix is row-vector convention, so a point
        transforms as [x y z 1] times the matrix.

        The vertices are already in world space. Mesh blocks carry a NODE_TM matrix like everything
        else, and applying it looked right - it does place each part - but measurement says
        otherwise: with the matrix the whole model spans 192 x 434 x 152 cm and without it 297 x 272
        x 208 cm, and the spread between part centres goes from a balanced 181 x 191 x 105 to a
        stretched 159 x 383 x 75. The matrix doubles the model along one axis.

        Bones are the opposite: their mat4 is a genuine world transform, which is why consecutive
        spine bones read Y of ninety-four, one hundred twelve, one hundred twenty-seven. So bones
        keep theirs and meshes do not.

        A centre is still subtracted, shared across every block, so the model sits at the origin and
        the actor's own transform means what it says.
        """
        count = each["vertex_num"]

        # Match the original-client view: hair03's fringe and long side locks point screen-left.
        # Option A of LXJ-450 (owner, 2026-12-09): the whole preview is mirrored together - body,
        # garment, hands, shoes, hair and face. Mirroring only hair03+face01 left the face/hair on the
        # other side of an unmirrored body (measured 93 cm apart in the reference pose).
        mirror_geometry = mirror_head_group and (
            mirror_whole or each.get("part") in ("m_hair03", "m_face01"))
        transformed = [(-p[0] if mirror_geometry else p[0], p[1], p[2])
                       for p in each["positions"]]
        normals = [(-n[0] if mirror_geometry else n[0], n[1], n[2])
                   for n in each["normals"]]
        triangles = [tuple(reversed(tri)) for tri in each["triangles"]] if mirror_geometry else each["triangles"]

        block_positions = [cp((p[0] - shared_centre[0], p[1] - shared_centre[1],
                               p[2] - shared_centre[2]))
                           for p in transformed]
        block_pos = add_accessor(
            add_view(b"".join(struct.pack("<3f", *p) for p in block_positions), 34962),
            5126, count, "VEC3",
            {"min": [min(p[i] for p in block_positions) for i in range(3)],
             "max": [max(p[i] for p in block_positions) for i in range(3)]})
        block_norm = add_accessor(
            add_view(b"".join(struct.pack("<3f", *cn(n)) for n in normals), 34962),
            5126, count, "VEC3")

        block_uvs = each["uvs"][:count]
        # The client's .mod UVs already use the top-left origin that glTF (and UE) sample with, so the V axis
        # must NOT be flipped. The previous 1.0 - v put every texel on the mirrored row, which on a garment
        # atlas (sm_dress01 holds robe, sash, cuffs and skin on one 256x256 sheet) lands each piece on the
        # wrong part of the body - the blotchy character the owner kept pointing at (2026-11-29).
        raw_uvs = b"".join(struct.pack("<2f", u, v) for u, v in block_uvs)
        raw_uvs += struct.pack("<2f", 0.0, 0.0) * (count - len(block_uvs))
        block_uv = add_accessor(add_view(raw_uvs, 34962), 5126, count, "VEC2")

        flat = [i for tri in triangles for i in tri]
        block_indices = add_accessor(
            add_view(b"".join(struct.pack("<H", i) for i in flat), 34963),
            5123, len(flat), "SCALAR")

        # Per-group index buffers, so each face group becomes its own primitive with its own
        # material. glTF allows primitives to share vertex attributes and differ only in indices,
        # which keeps this cheap.
        group_indices = []
        for group in each.get("groups") or []:
            group_triangles = ([tuple(reversed(tri)) for tri in group["triangles"]]
                               if mirror_geometry else group["triangles"])
            group_flat = [i for tri in group_triangles for i in tri]
            if not group_flat:
                continue
            accessor = add_accessor(
                add_view(b"".join(struct.pack("<H", i) for i in group_flat), 34963),
                5123, len(group_flat), "SCALAR")
            group_indices.append((group.get("material", 0), accessor))

        block_joints = []
        block_weights = []
        block_starts = each["influence_starts"]
        block_records = each["bone_records"]
        # A face has no physique block at all: the client parents it rigidly to the head bone
        # instead of skinning it. Left unweighted its vertices fall to joint 0 with weight 0, which
        # collapses the part to the origin, so those parts get weight 1.0 on the head bone.
        rigid = rigid_joint if not block_starts and not block_records else None
        active_joint_of = joint_of
        if mirror_geometry and mirror_joint_of_bone:
            active_joint_of = {source: joint_of[mirror]
                               for source, mirror in mirror_joint_of_bone.items()}
        if rigid is not None:
            if mirror_whole and mirror_geometry and mirror_joint_of_bone:
                # rigid_joint is a joint position, while active_joint_of is keyed by source bone
                # index; map the rigid face's head joint through the same reflection by position.
                mirror_joint_of_joint = {joint_of[source]: joint_of[mirror]
                                         for source, mirror in mirror_joint_of_bone.items()}
                rigid = mirror_joint_of_joint.get(rigid, rigid)
            else:
                rigid = active_joint_of.get(rigid, rigid)
        for v in range(count):
            if rigid is not None:
                block_joints.append([rigid, 0, 0, 0])
                block_weights.append([1.0, 0.0, 0.0, 0.0])
                continue
            bones_num, bone_start = block_starts[v] if v < len(block_starts) else (0, 0)
            js = []
            ws = []
            for k in range(bones_num):
                idx = bone_start + k
                if 0 <= idx < len(block_records):
                    mapped = active_joint_of.get(block_records[idx][0])
                if mapped is not None:
                    js.append(mapped)
                    ws.append(block_records[idx][1])
            while len(js) < 4:
                js.append(0)
                ws.append(0.0)
            total = sum(ws)
            if total > 1e-6:
                ws = [w / total for w in ws]
            block_joints.append(js[:4])
            block_weights.append(ws[:4])

        block_joint = add_accessor(
            add_view(b"".join(struct.pack("<4H", *j) for j in block_joints), 34962),
            5123, count, "VEC4")
        block_weight = add_accessor(
            add_view(b"".join(struct.pack("<4f", *w) for w in block_weights), 34962),
            5126, count, "VEC4")

        attributes = {"POSITION": block_pos, "NORMAL": block_norm, "TEXCOORD_0": block_uv,
                      "JOINTS_0": block_joint, "WEIGHTS_0": block_weight}
        return attributes, block_indices, group_indices

    # Drop blocks whose geometry spans an implausible distance. A character file also carries
    # background and effect geometry, and some of it has vertices tens of kilometres apart - a boss
    # two metres tall produced bounds fourteen kilometres across. Every block here is skinned, so
    # bone records do not separate them; size does.
    #
    # A hundred metres is generous for any single piece of a character, and the alternative is an
    # asset whose bounds make it unusable in the editor.
    def block_extent(each):
        matrix = each.get("node_matrix")
        points = []
        for p in each["positions"]:
            if matrix:
                points.append((
                    p[0] * matrix[0] + p[1] * matrix[4] + p[2] * matrix[8] + matrix[12],
                    p[0] * matrix[1] + p[1] * matrix[5] + p[2] * matrix[9] + matrix[13],
                    p[0] * matrix[2] + p[1] * matrix[6] + p[2] * matrix[10] + matrix[14],
                ))
            else:
                points.append(p)
        if not points:
            return 0.0
        return max(max(q[i] for q in points) - min(q[i] for q in points)
                   for i in range(3))

    keep = []
    dropped = 0
    for each in meshes:
        if block_extent(each) > 10000.0:
            dropped += 1
            continue
        keep.append(each)
    if keep:
        meshes = keep
    elif dropped:
        # Every block was oversized, so filtering everything out leaves an empty mesh - three models
        # did exactly that and exported with a zero extent. Keeping the smallest block preserves
        # something rather than nothing, and the report above already flags the file as unusual.
        smallest = min(meshes, key=block_extent)
        meshes = [smallest]
        dropped -= 1
    if dropped:
        print("  dropped %d block(s) larger than 100 m" % dropped)

    # One centre for the whole model, computed over every transformed vertex, so the pieces keep
    # their arrangement relative to each other.
    # Raw vertices, because the emitter no longer applies the mesh matrix; the centre has to be
    # computed from the same points it is subtracted from.
    all_points = []
    for each in meshes:
        all_points.extend(each["positions"])
    if all_points:
        shared_centre = [sum(p[i] for p in all_points) / len(all_points) for i in range(3)]
    else:
        shared_centre = [0.0, 0.0, 0.0]
    # --centre: part-based creation characters are imported as separate meshes and placed at one
    # actor transform, so they must share one centre. Without it each part is centred on itself
    # (measured 2026-12-09: face/hair land at the body's waist when all actors sit at the same spot).
    if centre_override is not None:
        shared_centre = [float(value) for value in centre_override]

    # The joint list is the bones sorted by their own index, and a vertex's joint attribute
    # is its position here rather than the bone index, because those indices are sparse.
    if single_bone:
        # One identity bone: the vertices keep their authored values, so in UE the mesh can be a
        # SkeletalMesh attached to a bone and drawn under that bone's matrix - which is how the client
        # draws the face (an object attached to Bip01 Head, with the bone matrix doing all the placement).
        identity = [1.0 if i % 5 == 0 else 0.0 for i in range(16)]
        bones = [{"marker": MOD_BONE_MARKER, "index": 0, "parent": MOD_ROOT_PARENT, "name": "root",
                  "node_tm": (0.0,) * 13, "node_matrix": identity}]

    # Reflected helper chain in the verified 112-joint root/IBM layout. Hair03 and the rigidly
    # attached face/head reference the same chain whenever mirror_geometry is true, so their relative
    # placement is preserved. Removing the chain produced a different root/animation result
    # (NEXT-SESSION 431). This is a view-conversion chain, not an original-client mechanism:
    # B'=S*B*S and C'=S*C*S with S=diag(-1,1,1).
    mirror_joint_of_bone = {}
    hair03_meshes = [each for each in meshes if each.get("part") == "m_hair03"]
    if hair03_meshes and not single_bone and part_mirror:
        bone_by_source_index = {bone["index"]: bone for bone in bones}
        # Option A of LXJ-450: only the merged creation preview mirrors the whole character, so the
        # reflected chain must cover every part's bones. The single-character export keeps the
        # verified hair03+face-only mirror (mirror_whole defaults to False).
        used = {record[0] for each in (meshes if mirror_whole else hair03_meshes)
                for record in each.get("bone_records", [])}
        required = set(used)
        pending = list(used)
        while pending:
            bone = bone_by_source_index.get(pending.pop())
            if bone and bone["parent"] in bone_by_source_index and bone["parent"] not in required:
                required.add(bone["parent"])
                pending.append(bone["parent"])
        next_index = max(bone_by_source_index) + 1

        def reflect_source_x(matrix):
            signs = (-1.0, 1.0, 1.0, 1.0)
            return [matrix[r * 4 + c] * signs[r] * signs[c]
                    for r in range(4) for c in range(4)]

        for source_index in sorted(required):
            source_bone = bone_by_source_index[source_index]
            mirror_index = next_index
            next_index += 1
            mirror_joint_of_bone[source_index] = mirror_index
            duplicate = dict(source_bone)
            duplicate["index"] = mirror_index
            duplicate["name"] = source_bone["name"] + "__hair03_mirror"
            duplicate["mirror_source"] = source_bone["name"]
            duplicate["node_matrix"] = reflect_source_x(source_bone["node_matrix"])
            bones.append(duplicate)
        for source_index, mirror_index in mirror_joint_of_bone.items():
            # The new records are in `bones`, not the original lookup; find the appended duplicate.
            duplicate = next(bone for bone in bones if bone["index"] == mirror_index)
            source_parent = bone_by_source_index[source_index]["parent"]
            duplicate["parent"] = mirror_joint_of_bone.get(source_parent, source_parent)
        # Interchange chooses the shallowest entry in skin.joints as the skeleton root
        # (InterchangeGltfMesh.cpp:34-54), and its skeleton matching accepts only one root
        # (InterchangeGenericAssetsPipeline.cpp:1011-1029). Put both chains under one identity
        # joint so the mirrored chain is imported instead of silently remaining a separate root.
        common_index = next_index
        identity = [1.0 if i % 5 == 0 else 0.0 for i in range(16)]
        known_indices = {bone["index"] for bone in bones}
        for bone in bones:
            if bone["parent"] == MOD_ROOT_PARENT or bone["parent"] not in known_indices:
                bone["parent"] = common_index
        bones.append({"marker": MOD_BONE_MARKER, "index": common_index,
                      "parent": MOD_ROOT_PARENT, "name": "CharacterRoot",
                      "node_tm": (0.0,) * 13, "node_matrix": identity})
        print("  hair03 mirrored skin joints: %d (used + ancestors), one identity root"
              % len(mirror_joint_of_bone))

    ordered_bones = sorted(bones, key=lambda b: b["index"])
    joint_of_bone = {b["index"]: i for i, b in enumerate(ordered_bones)}

    # Bones a rigid part can hang from, by the name the client's .chx/man.chx uses.
    rigid_names = {"head": "Bip01 Head"}
    rigid_joint = None
    for bone in ordered_bones:
        if bone["name"].strip().lower() == rigid_names["head"].lower():
            rigid_joint = joint_of_bone[bone["index"]]
            break
    if rigid_joint is None:
        print("  no 'Bip01 Head' bone; unskinned parts will not be weighted")
    if single_bone:
        rigid_joint = 0

    # The joint list is the bones sorted by their own index, and a vertex's joint attribute
    # is its position here rather than the bone index, because those indices are sparse.

    primitives = []
    used_materials = []
    # Hair03's coordinated mirror is the only verified view exception. Option A (LXJ-450): the
    # complete preview (body/garment/hands/shoes/hair/face) uses the reflected chain together, so no
    # part is left on the authored side.
    mirror_head_group = part_mirror and any(each.get("part") == "m_hair03" for each in meshes)
    if mirror_head_group:
        print("  whole preview: every part uses the coordinated source-X mirror")
    elif any(each.get("part") == "m_face01" for each in meshes):
        print("  face01: no hair03 in this export; keeping authored orientation (no mirror)")
    for each in meshes:
        # A material is identified by the part it came from as well as its index, because the
        # index is only unique inside one .mod. Body, hair, hand and shoe files each number their
        # material blocks from one, so keying on the index alone made the hands and the shoes share
        # the body's slot - two different textures on one slot, and no way to tell which is which
        # after import. Tagging the source part keeps every slot unambiguous.
        part = each.get("part") or source_name
        attributes, indices, groups = emit_mesh(each, shared_centre, joint_of_bone, rigid_joint,
                                                mirror_head_group)
        if groups:
            # One primitive per face group, each naming its material.
            for material_index, accessor in groups:
                primitive = {"attributes": attributes, "indices": accessor}
                key = (part, material_index)
                if key not in used_materials:
                    used_materials.append(key)
                primitive["material"] = used_materials.index(key)
                primitives.append(primitive)
        else:
            primitives.append({"attributes": attributes, "indices": indices})

    # Nodes.
    #
    # The node transform must be the bone's LOCAL transform, but NODE_TM's mat4 is its world
    # transform. Building nodes from fPos and fRotAng was wrong twice over: those fields do not even
    # reproduce mat4 (a spine bone reads a position of (13.9, 0, 0) where mat4 says
    # (-32.4, 94.4, -11.2)), and the matrix is already world. So each node's local transform is
    # inverse(parentWorld) * world, decomposed into translation, rotation and scale for glTF.
    ordered = sorted(bones, key=lambda b: b["index"])
    node_of = {b["index"]: i for i, b in enumerate(ordered)}

    def bone_world(bone):
        matrix = bone.get("node_matrix")
        if matrix is None:
            return [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0,
                    0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]
        return matrix

    def invert_affine(m):
        a, b, c = m[0], m[1], m[2]
        d, e, f = m[4], m[5], m[6]
        g, h, i = m[8], m[9], m[10]
        det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
        if abs(det) < 1e-12:
            return None
        inv_det = 1.0 / det
        r = [
            (e * i - f * h) * inv_det, (c * h - b * i) * inv_det, (b * f - c * e) * inv_det,
            (f * g - d * i) * inv_det, (a * i - c * g) * inv_det, (c * d - a * f) * inv_det,
            (d * h - e * g) * inv_det, (b * g - a * h) * inv_det, (a * e - b * d) * inv_det,
        ]
        tx, ty, tz = m[12], m[13], m[14]
        return [
            r[0], r[1], r[2], 0.0,
            r[3], r[4], r[5], 0.0,
            r[6], r[7], r[8], 0.0,
            -(tx * r[0] + ty * r[3] + tz * r[6]),
            -(tx * r[1] + ty * r[4] + tz * r[7]),
            -(tx * r[2] + ty * r[5] + tz * r[8]),
            1.0,
        ]

    def multiply(a, b):
        out = [0.0] * 16
        for r in range(4):
            for c in range(4):
                out[r * 4 + c] = sum(a[r * 4 + k] * b[k * 4 + c] for k in range(4))
        return out

    def decompose(m, centre):
        """Translation, quaternion and scale from a world matrix, in glTF's Y-up metres."""
        tx = m[12] - centre[0]
        ty = m[13] - centre[1]
        tz = m[14] - centre[2]
        translation = cp((tx, ty, tz))

        # Column lengths are the scale; normalise to get the rotation.
        cols = [(m[0], m[1], m[2]), (m[4], m[5], m[6]), (m[8], m[9], m[10])]
        lengths = [math.sqrt(sum(v * v for v in col)) or 1.0 for col in cols]
        basis = [[cols[c][r] / lengths[c] for c in range(3)] for r in range(3)]

        # Convert the basis to glTF axes: X stays, Y takes source Z, Z takes -source Y.
        gx = (basis[0][0], basis[1][0], basis[2][0])
        gy = (basis[0][2], basis[1][2], basis[2][2])
        gz = (-basis[0][1], -basis[1][1], -basis[2][1])
        # Source points are row vectors, while glTF uses column vectors. Each converted
        # source basis vector is therefore a COLUMN here: (x,z,-y), not another matrix row.
        rot = [
            gx[0], gy[0], gz[0],
            gx[2], gy[2], gz[2],
            -gx[1], -gy[1], -gz[1],
        ]
        trace = rot[0] + rot[4] + rot[8]
        if trace > 0.0:
            s = math.sqrt(trace + 1.0) * 2.0
            w = 0.25 * s
            x = (rot[7] - rot[5]) / s
            y = (rot[2] - rot[6]) / s
            z = (rot[3] - rot[1]) / s
        elif rot[0] > rot[4] and rot[0] > rot[8]:
            s = math.sqrt(1.0 + rot[0] - rot[4] - rot[8]) * 2.0
            w = (rot[7] - rot[5]) / s
            x = 0.25 * s
            y = (rot[1] + rot[3]) / s
            z = (rot[2] + rot[6]) / s
        elif rot[4] > rot[8]:
            s = math.sqrt(1.0 + rot[4] - rot[0] - rot[8]) * 2.0
            w = (rot[2] - rot[6]) / s
            x = (rot[1] + rot[3]) / s
            y = 0.25 * s
            z = (rot[5] + rot[7]) / s
        else:
            s = math.sqrt(1.0 + rot[8] - rot[0] - rot[4]) * 2.0
            w = (rot[3] - rot[1]) / s
            x = (rot[2] + rot[6]) / s
            y = (rot[5] + rot[7]) / s
            z = 0.25 * s
        gltf_scale = [lengths[0], lengths[2], lengths[1]]
        return list(translation), unit_quat([x, y, z, w]), gltf_scale

    nodes = []
    for bone in ordered:
        world = bone_world(bone)
        parent = bone["parent"]
        if parent in node_of or (parent in {b["index"] for b in ordered}):
            parent_world = bone_world(next(b for b in ordered if b["index"] == parent))
            inverse_parent = invert_affine(parent_world)
            local = multiply(world, inverse_parent) if inverse_parent else world
        else:
            local = world

        # GLTFReader.cpp:1349-1360 accumulates each joint's transform through its parents. The
        # scene root must carry the same -shared_centre as the mesh and the IBM, in both bind pose
        # and animation; otherwise the animated result is exactly one centre away from the target.
        scene_root = parent == MOD_ROOT_PARENT or parent not in node_of
        root_centre = shared_centre if scene_root else [0.0, 0.0, 0.0]
        translation, rotation, scale = decompose(local, root_centre)
        if bone["name"] == "CharacterRoot":
            # Mesh positions and the skeleton share one pivot. Keeping the mesh centred while
            # leaving this common root at the origin makes a conforming inverse bind matrix
            # incompatible with the client's current-world result.
            translation = [-value for value in cp(shared_centre)]
        node = {
            "name": bone["name"] or ("bone_%d" % bone["index"]),
            "translation": translation,
            "rotation": rotation,
            "scale": scale,
        }
        children = [node_of[b["index"]] for b in ordered
                    if b["parent"] == bone["index"]]
        if children:
            node["children"] = children
        nodes.append(node)

    mesh_node = len(nodes)
    nodes.append({"name": mesh["name"] or "mesh", "mesh": 0, "skin": 0})

    joint_nodes = [node_of[b["index"]] for b in ordered]
    roots = [node_of[b["index"]] for b in ordered
             if b["parent"] == MOD_ROOT_PARENT or b["parent"] not in node_of]

    # glTF 2.0 skins use column-vector globalJoint * inverseBind * meshPosition.
    # NODE_TM mat4 is already the source world bind, so do not accumulate it through parents.
    # CharacterRoot carries the same centre subtraction as the mesh; therefore each IBM is
    # inverse(T(-centre) * bindWorld), converted to glTF axes and stored column-major.
    # This also gives GLTFReader.cpp:1330-1411 a valid affine matrix for its local bind poses.
    def multiply(a, b):
        out = [0.0] * 16
        for r in range(4):
            for c in range(4):
                out[r * 4 + c] = sum(a[r * 4 + k] * b[k * 4 + c] for k in range(4))
        return out

    def invert(m):
        a, b, c = m[0], m[1], m[2]
        d, e, f = m[4], m[5], m[6]
        g, h, i = m[8], m[9], m[10]
        det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
        if abs(det) < 1e-12:
            return None
        inv_det = 1.0 / det
        r = [
            (e * i - f * h) * inv_det, (c * h - b * i) * inv_det, (b * f - c * e) * inv_det,
            (f * g - d * i) * inv_det, (a * i - c * g) * inv_det, (c * d - a * f) * inv_det,
            (d * h - e * g) * inv_det, (b * g - a * h) * inv_det, (a * e - b * d) * inv_det,
        ]
        tx, ty, tz = m[12], m[13], m[14]
        return [
            r[0], r[1], r[2], 0.0,
            r[3], r[4], r[5], 0.0,
            r[6], r[7], r[8], 0.0,
            -(tx * r[0] + ty * r[3] + tz * r[6]),
            -(tx * r[1] + ty * r[4] + tz * r[7]),
            -(tx * r[2] + ty * r[5] + tz * r[8]),
            1.0,
        ]

    bone_by_index = {b["index"]: b for b in ordered}
    world_cache = {}

    def bind_world(bone, depth=0):
        """A bone's bind transform.

        NODE_TM's mat4 is already the bone's world transform - consecutive spine bones read
        (-32, 94, -11), (-31, 112, -15), (-28, 127, -19), marching up in Y by a comfortable
        amount for a spine. Treating it as a local transform and multiplying up the parent chain
        squares it, which put the bones ten metres away from a two-metre body and made the
        inverse bind matrices meaningless.
        """
        index = bone["index"]
        if index in world_cache:
            return world_cache[index]
        world = bone.get("node_matrix")
        if world is None:
            world = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0,
                     0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]
        world_cache[index] = world
        return world

    while len(binary) % 4:
        binary.append(0)
    ibm_view = {"buffer": 0, "byteOffset": len(binary),
                "byteLength": 64 * len(joint_nodes)}
    ibm_start = len(binary)
    binary.extend(b"\x00" * (64 * len(joint_nodes)))

    for position, bone in enumerate(ordered):
        world = bind_world(bone)
        inverse = invert(world)
        if inverse is None:
            inverse = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0,
                       0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]
        # The common root is T(-centre), so IBM = inverse(T(-centre) * bindWorld)
        # = inverse(bindWorld) * T(centre). Apply the centre in the source row-vector
        # space first, then convert every basis column into glTF's column-vector axes.
        inverse[12:15] = [shared_centre[0] * inverse[0] + shared_centre[1] * inverse[4] +
                          shared_centre[2] * inverse[8] + inverse[12],
                          shared_centre[0] * inverse[1] + shared_centre[1] * inverse[5] +
                          shared_centre[2] * inverse[9] + inverse[13],
                          shared_centre[0] * inverse[2] + shared_centre[1] * inverse[6] +
                          shared_centre[2] * inverse[10] + inverse[14]]
        origin = cp((inverse[12], inverse[13], inverse[14]))
        converted = [[0.0] * 4 for _ in range(4)]
        for column, basis in enumerate(((100.0, 0.0, 0.0),
                                        (0.0, 0.0, 100.0),
                                        (0.0, -100.0, 0.0))):
            transformed = cp((basis[0] * inverse[0] + basis[1] * inverse[4] + basis[2] * inverse[8],
                              basis[0] * inverse[1] + basis[1] * inverse[5] + basis[2] * inverse[9],
                              basis[0] * inverse[2] + basis[1] * inverse[6] + basis[2] * inverse[10]))
            for row in range(3):
                converted[row][column] = transformed[row]
        for row in range(3):
            converted[row][3] = origin[row]
        converted[3][3] = 1.0
        column_major = [converted[row][column] for column in range(4) for row in range(4)]
        start = ibm_start + position * 64
        binary[start:start + 64] = struct.pack("<16f", *column_major)
    views.append(ibm_view)
    ibm_acc = len(accessors)
    accessors.append({"bufferView": len(views) - 1, "componentType": 5126,
                      "count": len(joint_nodes), "type": "MAT4"})

    gltf = {
        "asset": {"version": "2.0", "generator": "LingXuJie mod+anm exporter"},
        "scene": 0,
        "scenes": [{"nodes": roots + [mesh_node]}],
        "nodes": nodes,
        "meshes": [{"name": source_name, "primitives": primitives}],
        "materials": [
            # The name records the source part and its material index, so a slot in the engine can
            # be traced back to the .mod block (and therefore the texture) that produced it.
            {"name": "%s_mat%d" % (part, slot),
             "pbrMetallicRoughness": {"baseColorFactor": [0.8, 0.8, 0.8, 1.0],
                                      "metallicFactor": 0.0,
                                      "roughnessFactor": 0.8}}
            for part, slot in (used_materials or [(source_name, 0)])
        ],
        "skins": [{"joints": joint_nodes, "inverseBindMatrices": ibm_acc}],
        "bufferViews": views,
        "accessors": accessors,
        "buffers": [{"byteLength": len(binary)}],
    }

    # Animation: one channel set per bone that has tracks, repeated for every clip in the list.
    gltf_animations = []
    for animation_name, animation_tracks in animations:
      channels = []
      samplers = []
      for bone in ordered:
        mirror_source = bone.get("mirror_source")
        track = animation_tracks.get(mirror_source or bone["name"])
        if not track:
            continue
        node_index = node_of[bone["index"]]

        def add_track(keys, path, convert, kind, entries):
            if len(keys) < 2:
                return
            times = [k[0] / TICKS_PER_SECOND for k in keys]
            values = [convert(k[1]) for k in keys]
            time_acc = add_accessor(
                add_view(b"".join(struct.pack("<f", t) for t in times), None),
                5126, len(times), "SCALAR",
                {"min": [min(times)], "max": [max(times)]})
            value_acc = add_accessor(
                add_view(b"".join(struct.pack("<%df" % entries, *v) for v in values), None),
                5126, len(values), kind)
            samplers.append({"input": time_acc, "output": value_acc,
                             "interpolation": "LINEAR"})
            channels.append({"sampler": len(samplers) - 1,
                             "target": {"node": node_index, "path": path}})

        # S*(Scale*Rot*Pos)*S: source-X translations and quaternion Y/Z components reflect;
        # scale is unchanged. The usual source-to-glTF conversion follows this conjugation.
        scene_root = bone["parent"] == MOD_ROOT_PARENT or bone["parent"] not in node_of
        if mirror_source:
            position_convert = lambda p: cp((-p[0], p[1], p[2]))
        elif scene_root:
            # The animation channel replaces the root's static translation, so it must apply the
            # same pivot as decompose() above rather than restoring the uncentred source position.
            position_convert = lambda p: cp((p[0] - shared_centre[0],
                                               p[1] - shared_centre[1],
                                               p[2] - shared_centre[2]))
        else:
            position_convert = cp
        add_track(track["positions"], "translation", position_convert, "VEC3", 3)
        add_track(track["scales"], "scale", lambda s: (s[0], s[2], s[1]), "VEC3", 3)

        if track["rotations"]:
            # CN SS3DGFunc.dll MatrixFromQuaternion@8 (RVA 0x2A00) stores
            # M01=2*(xy-zw), M02=2*(xz+wy), M12=2*(yz-wx): the old exporter used its
            # transpose. Source points are row vectors and glTF points are columns, so the
            # rotation must be inverted as well as basis-converted. Exhaustive verification
            # over all 42 animated bones gives max error 4.44e-16 for these mappings.
            if mirror_source:
                converted = [(t, unit_quat((-q[0], q[2], -q[1], q[3]))) for t, q in track["rotations"]]
            else:
                converted = [(t, unit_quat((-q[0], -q[2], q[1], q[3]))) for t, q in track["rotations"]]
            if len(converted) >= 2:
                times = [t / TICKS_PER_SECOND for t, _ in converted]
                time_acc = add_accessor(
                    add_view(b"".join(struct.pack("<f", t) for t in times), None),
                    5126, len(times), "SCALAR",
                    {"min": [min(times)], "max": [max(times)]})
                value_acc = add_accessor(
                    add_view(b"".join(struct.pack("<4f", *q) for _, q in converted), None),
                    5126, len(converted), "VEC4")
                samplers.append({"input": time_acc, "output": value_acc,
                                 "interpolation": "LINEAR"})
                channels.append({"sampler": len(samplers) - 1,
                                 "target": {"node": node_index, "path": "rotation"}})

      if channels:
        gltf_animations.append({"name": animation_name,
                                "channels": channels,
                                "samplers": samplers})

    if gltf_animations:
        gltf["animations"] = gltf_animations

    # The byte length has to be taken after every accessor has appended to the binary. Reading it
    # at dictionary construction time undercounts by exactly the animation data, and the importer
    # reports that as a buffer size mismatch.
    gltf["buffers"][0]["byteLength"] = len(binary)

    return gltf, bytes(binary)


def mirror_u_islands(gltf, blob):
    """Mirror U inside character UV islands, except parts verified to use authored U.

    The client's robe UVs are stored mirrored inside each island: on the robe the 虎 glyph rendered
    horizontally reversed, and the UVs run u up with world +X while +X is screen-left when the character
    faces the camera. A global u = 1 - u is wrong - it moves each island to a different part of the atlas
    (measured 2026-12-01: the blue robe turned white/gold) - so the mirror has to be about each island's
    own U range. Vertex positions, normals, weights and the atlas regions are untouched.

    That glyph calibration does not prove every part needs mirroring. hair01's asymmetric fringe was
    checked against its authored UVs and the original-client reference: keep its U unchanged while the
    robe and the other established character corrections retain the island mirror.

    Returns (new blob, number of islands flipped).
    """
    buffer = bytearray(blob)
    components = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
    formats = {5126: "f", 5125: "I", 5123: "H", 5121: "B"}

    def layout(index):
        accessor = gltf["accessors"][index]
        view = gltf["bufferViews"][accessor["bufferView"]]
        start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        return accessor, start, components[accessor["type"]], formats[accessor["componentType"]]

    flipped = 0
    for mesh in gltf.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            material_index = primitive.get("material")
            material_name = (gltf.get("materials", [])[material_index].get("name", "")
                             if material_index is not None else "")
            # Hair keeps the UVs stored by the original artist. The robe-only U correction has
            # no basis in the client's hair path; hair01 was verified previously and hair03 is
            # restored here without changing its vertex-to-atlas association.
            # hair02 was tried WITHOUT the mirror on 2026-12-08 after the owner reported its head
            # shape read as reversed; the owner then compared both fixed-camera candidates and chose
            # the mirrored version, so hair02 stays on the island mirror. Do not generalise the
            # hair01/hair03 exception to other hair parts - it is per-part evidence.
            if material_name in {"m_hair01_mat0", "m_hair03_mat0"}:
                continue
            # LXJ-511: the starter outfit 23000 轻罗衣 / 27000 土布鞋 already uses its authored UVs
            # (rendered raw they match Docs/reference/charmake_front.png: collar diagonal and teal
            # sash tail on the character's left; NEXT-SESSION 355: "23000_lod1 的正确外观是原始 UV").
            # Mirroring also corrupted this mesh: its 6 material groups share one TEXCOORD_0 accessor,
            # so the per-primitive pass mirrored shared vertices once per primitive into garbage.
            if (material_name.startswith("23000_mat") or material_name.startswith("27000_mat")
                    or material_name.startswith("w23000_mat")
                    or material_name.startswith("w27000_mat")):
                continue
            uv_accessor, uv_start, uv_comps, uv_fmt = layout(primitive["attributes"]["TEXCOORD_0"])
            values = struct.unpack_from("<" + uv_fmt * (uv_accessor["count"] * uv_comps), buffer, uv_start)
            uvs = [list(values[i * uv_comps:(i + 1) * uv_comps]) for i in range(uv_accessor["count"])]

            index_accessor, index_start, _, index_fmt = layout(primitive["indices"])
            indices = struct.unpack_from("<" + index_fmt * index_accessor["count"], buffer, index_start)

            parent = list(range(len(uvs)))

            def find(node):
                while parent[node] != node:
                    parent[node] = parent[parent[node]]
                    node = parent[node]
                return node

            def union(a, b):
                ra, rb = find(a), find(b)
                if ra != rb:
                    parent[rb] = ra

            for i in range(0, len(indices) - 2, 3):
                union(indices[i], indices[i + 1])
                union(indices[i + 1], indices[i + 2])

            islands = {}
            for index in range(len(uvs)):
                islands.setdefault(find(index), []).append(index)
            for members in islands.values():
                us = [uvs[index][0] for index in members]
                umin, umax = min(us), max(us)
                if umax - umin < 1e-4:
                    continue
                for index in members:
                    uvs[index][0] = umin + umax - uvs[index][0]
                flipped += 1

            packed = b"".join(struct.pack("<2f", u, v) for u, v in uvs)
            buffer[uv_start:uv_start + len(packed)] = packed
            uv_accessor.pop("min", None)
            uv_accessor.pop("max", None)
    return bytes(buffer), flipped


def mirror_gltf_x(gltf, blob):
    """Reflect the whole glTF across its X plane (S = diag(-1, 1, 1)).

    Why (LXJ-512): the .mod source coordinates are a left-handed (D3D8) frame while glTF is
    right-handed. cp() copies source x straight into glTF x, and Interchange's right-to-left-handed
    conversion then makes UE display the model as the mirror image of the original client (measured:
    the sash-tail bone Bone38 sits at source +x = character's left, yet the UE preview shows it on
    the camera's left; the offline raw-UV render of the same data matches the reference screenshot
    Docs/reference/charmake_front.png). Reflecting the data here cancels that display mirror for the
    creation parts while keeping every part consistent:
      * vertex POSITION / NORMAL x negated; triangle winding reversed (accessor min/max updated);
      * every node translation x negated; rotation (x, y, z, w) -> (x, -y, -z, w);
      * animation translation / rotation output tracks treated by the same rules;
      * every inverse bind matrix conjugated S * IBM * S (glTF stores them column-major).
    Together these make the bind pose and every animated frame equal to S * (unmirrored frame), so
    skinning stays consistent across base, hair and face parts. TEXCOORD_0/JOINTS/WEIGHTS/scale are
    untouched. Deduplicates by accessor index because shared attribute accessors are common.
    """
    buffer = bytearray(blob)
    formats = {5126: ("f", 4), 5125: ("I", 4), 5123: ("H", 2), 5121: ("B", 1)}

    def layout(index):
        accessor = gltf["accessors"][index]
        view = gltf["bufferViews"][accessor["bufferView"]]
        return accessor, view.get("byteOffset", 0) + accessor.get("byteOffset", 0)

    def flip_vec3(index):
        accessor, start = layout(index)
        fmt, size = formats[accessor["componentType"]]
        for i in range(accessor["count"]):
            at = start + i * size * 3
            x = struct.unpack_from("<" + fmt, buffer, at)[0]
            struct.pack_into("<" + fmt, buffer, at, -x)
        bounds = accessor.get("min"), accessor.get("max")
        if bounds[0] and bounds[1] and len(bounds[0]) == 3:
            accessor["min"] = [-bounds[1][0], bounds[0][1], bounds[0][2]]
            accessor["max"] = [-bounds[0][0], bounds[1][1], bounds[1][2]]

    def flip_quat4(index):
        accessor, start = layout(index)
        for i in range(accessor["count"]):
            at = start + i * 16
            x, y, z, w = struct.unpack_from("<4f", buffer, at)
            struct.pack_into("<4f", buffer, at, x, -y, -z, w)

    def flip_tangent4(index):
        accessor, start = layout(index)
        for i in range(accessor["count"]):
            at = start + i * 16
            x, y, z, w = struct.unpack_from("<4f", buffer, at)
            struct.pack_into("<4f", buffer, at, -x, y, z, -w)

    def reverse_winding(index):
        accessor, start = layout(index)
        fmt, size = formats[accessor["componentType"]]
        for tri in range(0, accessor["count"] - 2, 3):
            a, b = start + (tri + 1) * size, start + (tri + 2) * size
            va = struct.unpack_from("<" + fmt, buffer, a)[0]
            vb = struct.unpack_from("<" + fmt, buffer, b)[0]
            struct.pack_into("<" + fmt, buffer, a, vb)
            struct.pack_into("<" + fmt, buffer, b, va)

    def conjugate_ibm(index):
        accessor, start = layout(index)
        for m in range(accessor["count"]):
            base = start + m * 64
            vals = list(struct.unpack_from("<16f", buffer, base))
            for k in range(16):
                # row = k % 4, col = k // 4 in the column-major layout: S*M*S negates the
                # entries with exactly one x-index.
                if (k % 4 == 0) != (k // 4 == 0):
                    vals[k] = -vals[k]
            struct.pack_into("<16f", buffer, base, *vals)

    seen = set()
    for mesh in gltf.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            attrs = primitive.get("attributes", {})
            for key, flip in (("POSITION", flip_vec3), ("NORMAL", flip_vec3),
                              ("TANGENT", flip_tangent4)):
                if key in attrs and attrs[key] not in seen:
                    seen.add(attrs[key])
                    flip(attrs[key])
            if "indices" in primitive and primitive["indices"] not in seen:
                seen.add(primitive["indices"])
                reverse_winding(primitive["indices"])
    for node in gltf.get("nodes", []):
        if "translation" in node:
            node["translation"] = [-node["translation"][0]] + list(node["translation"][1:])
        if "rotation" in node:
            x, y, z, w = node["rotation"]
            node["rotation"] = [x, -y, -z, w]
    for skin in gltf.get("skins", []):
        if "inverseBindMatrices" in skin and skin["inverseBindMatrices"] not in seen:
            seen.add(skin["inverseBindMatrices"])
            conjugate_ibm(skin["inverseBindMatrices"])
    for animation in gltf.get("animations", []):
        for channel in animation.get("channels", []):
            path = channel.get("target", {}).get("path")
            out = animation["samplers"][channel["sampler"]].get("output")
            if out is None or out in seen:
                continue
            if path == "translation":
                seen.add(out)
                flip_vec3(out)
            elif path == "rotation":
                seen.add(out)
                flip_quat4(out)
    return bytes(buffer)


def main():
    if len(sys.argv) < 4:
        print("usage: python export_mod_anim_gltf.py <mod> <anm> <out.gltf> [extra.mod ...] [--bones ref.mod]")
        return
    mod_path, anm_path, out_path = sys.argv[1:4]
    rest = sys.argv[4:]

    # Character parts only: see mirror_u_islands. Map props are exported without this flag and their UVs
    # are already correct, so this stays opt-in rather than changing every glTF the project writes.
    u_islands = "--u-islands" in rest
    rest = [entry for entry in rest if entry != "--u-islands"]

    # LXJ-512: reflect the whole exported glTF across X (see mirror_gltf_x) so the client's left/right
    # survives the left-handed .mod -> right-handed glTF -> UE conversion. --no-part-mirror turns off
    # the hair03-only internal mirror chain for pipelines that mirror every part themselves.
    mirror_x = "--mirror-x" in rest
    rest = [entry for entry in rest if entry != "--mirror-x"]
    part_mirror = "--no-part-mirror" not in rest
    rest = [entry for entry in rest if entry != "--no-part-mirror"]

    # One identity bone instead of the part's own skeleton: the vertices keep their authored values, so in
    # UE the mesh can be a SkeletalMesh attached to a bone and drawn under that bone's matrix - which is
    # how the client draws the face (AppearanceManager: face object attached to Bip01 Head, and
    # GXObject::PostAttach stores the bone matrix without computing an offset).
    single_bone = "--single-bone" in rest
    rest = [entry for entry in rest if entry != "--single-bone"]

    # LXJ-450 option A: the merged creation preview mirrors the whole character (body, garment,
    # hands, shoes, hair, face) so no part is left on the unmirrored side. Off by default: the
    # single-character export keeps its verified hair03+face-only mirror.
    mirror_whole = "--mirror-whole" in rest
    rest = [entry for entry in rest if entry != "--mirror-whole"]

    # Shared centre for part-based creation characters (see build()): three floats in source
    # centimetres, e.g. --centre 0 -120 0. Only the part pipeline passes it.
    centre_override = None
    if "--centre" in rest:
        index = rest.index("--centre")
        if index + 3 >= len(rest):
            print("--centre needs x y z in centimetres")
            return
        centre_override = [float(rest[index + 1]), float(rest[index + 2]), float(rest[index + 3])]
        rest = rest[:index] + rest[index + 4:]

    # A part that declares no skeleton of its own (the face .mod files have zero bone blocks - the
    # client parents them rigidly to the head) still has to be exported onto the character's rig, or
    # the importer makes a one-bone skeleton and the part cannot be attached to anything. --bones
    # borrows the bone list from a part that has it, after checking the two agree when both declare.
    # --rig borrows another part's skeleton AND re-indexes this part's skin weights onto it by bone name
    # (unknown bones fall back to the head). Needed to put hair/face on the replica's 79-bone rig, whose
    # bone set is not the 96-bone family the part library was authored on.
    rig_source = None
    if "--rig" in rest:
        index = rest.index("--rig")
        if index + 1 >= len(rest):
            print("--rig needs a .mod path")
            return
        rig_source = rest[index + 1]
        rest = rest[:index] + rest[index + 2:]

    bone_source = None
    if "--bones" in rest:
        index = rest.index("--bones")
        if index + 1 >= len(rest):
            print("--bones needs a .mod path")
            return
        bone_source = rest[index + 1]
        rest = rest[:index] + rest[index + 2:]
    extra_paths = rest

    # LXJ-515: a clip's glTF animation name defaults to the .anm basename. The creation base takes its
    # stance clips from the character's own motion list (m001/m004..m009), whose file names are slot
    # numbers; --clip-names maps them back to the logical names (stand_default, stand_gum, ...) that
    # the engine assets and C++ already use (SK_CreationBasestand_gum etc.).
    clip_names = None
    if "--clip-names" in rest:
        index = rest.index("--clip-names")
        if index + 1 >= len(rest):
            print("--clip-names needs a comma-separated list")
            return
        clip_names = [entry for entry in rest[index + 1].split(",") if entry]
        rest = rest[:index] + rest[index + 2:]
        extra_paths = rest

    animations = []
    anm_paths = [entry for entry in anm_path.split(",") if entry]
    if clip_names is not None and len(clip_names) != len(anm_paths):
        print("--clip-names has %d names for %d .anm files; abort" % (len(clip_names), len(anm_paths)))
        return
    for position, path in enumerate(anm_paths):
        clip_tracks = parse_anm(path)
        clip_name = clip_names[position] if clip_names is not None else os.path.splitext(os.path.basename(path))[0]
        animations.append((clip_name, clip_tracks))
        print("anm %-18s %4d tracks" % (animations[-1][0], len(clip_tracks)))
    if not animations:
        print("no .anm given; abort")
        return
    tracks = animations[0][1]

    objects = parse_mod(mod_path)
    bones = [o for o in objects if o["marker"] == MOD_BONE_MARKER]
    meshes = [o for o in objects if o["marker"] == MOD_MESH_MARKER]
    extra_objects = [parse_mod(path) for path in extra_paths]
    for path in extra_paths:
        print("extra part: %s" % os.path.basename(path))

    if bone_source:
        reference = [o for o in parse_mod(bone_source) if o["marker"] == MOD_BONE_MARKER]
        if not reference:
            print("--bones %s declares no bones; abort" % os.path.basename(bone_source))
            return
        if bones:
            own = [b["name"] for b in bones]
            theirs = [b["name"] for b in reference]
            if own != theirs:
                print("refusing: %s declares %d bones that differ from %s (%d); a merged rig would be wrong"
                      % (os.path.basename(mod_path), len(own), os.path.basename(bone_source), len(theirs)))
                return
        print("bones taken from %s: %d" % (os.path.basename(bone_source), len(reference)))
        objects = [o for o in objects if o["marker"] != MOD_BONE_MARKER] + reference

    if rig_source:
        reference = [o for o in parse_mod(rig_source) if o["marker"] == MOD_BONE_MARKER]
        if not reference:
            print("--rig %s declares no bones; abort" % os.path.basename(rig_source))
            return
        part_names = {b["index"]: b["name"] for b in bones}
        ref_by_name = {b["name"]: b["index"] for b in reference}
        head_index = next((b["index"] for b in reference if b["name"] == "Bip01 Head"), reference[0]["index"])
        remapped = fell_back = 0
        for mesh in meshes:
            records = []
            # bone_records entries are (bone index, weight, bind-space position[, ...]); the old
            # two-value unpack crashed on the female body (ValueError: too many values to unpack).
            # Keep every field after the weight so the bind-position data survives the re-index.
            for record in mesh.get("bone_records", []):
                bone_index, weight = record[0], record[1]
                target = ref_by_name.get(part_names.get(bone_index))
                if target is None:
                    target = head_index
                    fell_back += 1
                else:
                    remapped += 1
                records.append((target, weight) + tuple(record[2:]))
            mesh["bone_records"] = records
        objects = [o for o in objects if o["marker"] != MOD_BONE_MARKER] + reference
        bones = reference
        print("rig from %s: %d bones (remapped %d weight records, %d fell back to head)"
              % (os.path.basename(rig_source), len(reference), remapped, fell_back))

    # Remember which file each block came from: material indices are per file, so this is what
    # keeps two parts from claiming the same material slot.
    for entries, path in ([(objects, mod_path)] +
                          list(zip(extra_objects, extra_paths))):
        stem = os.path.splitext(os.path.basename(path))[0]
        for entry in entries:
            entry["part"] = stem

    matched = [b["name"] for b in bones if b["name"] in tracks]
    print("mod: %d bones, %d meshes" % (len(bones), len(meshes)))
    print("matched bones (first clip): %d of %d -> %s"
          % (len(matched), len(bones), matched))
    if not meshes:
        print("no mesh; abort")
        return

    gltf, blob = build(objects, animations,
                       os.path.splitext(os.path.basename(mod_path))[0],
                       extra_objects, single_bone, mirror_whole, centre_override, part_mirror)

    if u_islands:
        blob, flipped = mirror_u_islands(gltf, blob)
        print("u-islands: mirrored %d UV island(s)" % flipped)

    if mirror_x:
        blob = mirror_gltf_x(gltf, blob)
        print("mirror-x: reflected the whole model across X (positions, winding, nodes, animation, IBM)")

    folder = os.path.dirname(out_path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    bin_path = os.path.splitext(out_path)[0] + ".bin"
    with open(bin_path, "wb") as handle:
        handle.write(blob)
    gltf["buffers"][0]["uri"] = os.path.basename(bin_path)
    with open(out_path, "w", encoding="utf-8") as handle:
        json.dump(gltf, handle, indent=1)

    animation = gltf.get("animations", [{}])[0]
    print("wrote %s (%d bytes) and %s (%d bytes)"
          % (out_path, os.path.getsize(out_path), bin_path, len(blob)))
    print("nodes=%d joints=%d animation channels=%d"
          % (len(gltf["nodes"]), len(gltf["skins"][0]["joints"]),
             len(animation.get("channels", []))))


if __name__ == "__main__":
    main()
