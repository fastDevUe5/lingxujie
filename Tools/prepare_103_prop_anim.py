"""LXJ-507 data side: 103 login props with .anm -> skinned animated glTF (pure stdlib).

Inputs (read-only, SHA-256 frozen below):
  * moxiang-study/extracted/Map/<stem>.mod   7 animated models:
      login_flower00/01/02 (no bones; ANM drives each mesh object directly),
      login_tree00, login_light00 (bones + rigid meshes parented to bones),
      20_horse_01/02 (skinned body + rigid add mesh parented to a bone)
  * moxiang-study/extracted/Map/<anm>.anm    login_flower00.anm is shared by flower00/01/02;
                                             tree00/light00/horse01/horse02 use their own.
  * 103.map (36 GX_OBJECT rows) for the animated/static placement split (via prepare_103_props).

Outputs (not versioned):
  * Saved/CharMakePropAnim/gltf/<stem>.gltf  7 skinned glTF 2.0 (mesh + skin + one animation)
  * Saved/CharMakePropAnim/plan.json         models / placements (animated=11, static=25)
  * Saved/CharMakePropAnim/ledger.json       input hashes, gltf hashes, plan hash

Conventions (all measured on the 7 fixed files; see NEXT-SESSION 549):
  * Geometry, normals, UVs, winding, chunk transforms and material dedupe are copied from the
    static exporter path (prepare_103_props.parse_mod_objects + export_mod_gltf.build_gltf) so the
    bind pose of every animated prop equals the static mesh it replaces, vertex for vertex.
  * glTF axes equal the static prop convention: gltf = (-clientX*0.01, clientY*0.01, clientZ*0.01)
    (client MOD data is X/Z ground, Y up, centimetres).
  * Animation quaternion keys: the client multiplies points as row vectors by the quaternion's
    column-vector matrix, so the spatial rotation is q^-1; reflecting X into glTF gives
    q_gltf = (-qx, qy, qz, qw). Verified against node_matrix at frame 0 for every track.
  * Times: (ticks - 160) / 4800 (ticks per frame 160, 30 fps, frame 0 is tick 160); duration =
    lastFrame / frameSpeed from the ANM outer header.
  * Joints: one identity "Root" joint, the MOD bones, and (flower models) the mesh objects the
    ANM drives by name. Rigid pieces weight 1.0 to their parent joint; the horse body mesh uses
    the MOD physique records.
  * Inverse bind matrices: glTF 2.0 stores MAT4 column-major. LXJ-533: the original writer put the
    row-vector inverse row-major (its transpose), which deformed Unreal skinning (found on the 97
    scene in LXJ-532); the fix writes inv[r*4+c] at column c / row r and build_model checks
    world_bind(node TRS) * IBM == identity (skin_bind_max_error <= 1e-3).
  * A joint whose bind scale is not 1 and whose track has no scale keys gets a constant scale
    channel at the bind scale (the flower petals are scaled ~0.6 in their MOD node matrix).
  * LXJ-570 + LXJ-573: EVERY animated prop rigid piece is ALREADY in model space (raw positions
    are the model-space bind pose; anim node_matrix carries the bone/chunk world pivot).
    export_mod_gltf.needs_chunk_transform only tested |center| < 1000 cm and wrongly applied the
    mesh-local NODE_TM a second time to 26 pieces: light00 18 lanterns (LXJ-570), login_tree00
    6 branch/blossom pieces and the 2 horse cargo add meshes (LXJ-573). That threw lanterns into
    clusters, tore branches off the cherry tree and exploded the horse cargo. The animated
    exporter now never applies chunk NODE_TM to these model-space pieces (LXJ-570's centroid<50cm
    gate only happened to match the lanterns); the static exporter keeps its own heuristic.

Pure Python (no unreal):
    py Tools/prepare_103_prop_anim.py            # write gltf + plan + ledger
    py Tools/prepare_103_prop_anim.py --verify   # recompute and compare with what is on disk
"""
import base64
import hashlib
import json
import math
import os
import struct
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESEARCH_ROOT = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")
MAP_DIR = os.path.join(RESEARCH_ROOT, "extracted", "Map")
OUT_DIR = os.path.join(PROJECT, "Saved", "CharMakePropAnim")
GLTF_DIR = os.path.join(OUT_DIR, "gltf")
PLAN = os.path.join(OUT_DIR, "plan.json")
LEDGER = os.path.join(OUT_DIR, "ledger.json")

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)
import export_mod_anim_gltf as anim  # noqa: E402 - verified ANM parser (parse_anm / parse_mod)
import export_mod_gltf as static  # noqa: E402 - needs_chunk_transform / transform_points
import prepare_103_props as props  # noqa: E402 - 103.map / MOD material / static glTF path

MODELS = (
    ("login_flower00", "login_flower00"),
    ("login_flower01", "login_flower00"),
    ("login_flower02", "login_flower00"),
    ("login_tree00", "login_tree00"),
    ("login_light00", "login_light00"),
    ("20_horse_01", "20_horse_01"),
    ("20_horse_02", "20_horse_02"),
)
INPUT_SHA256 = {
    "login_flower00.mod": "c4144fa1d73680afc2eefe2a65894de2a299f3c9a7b7fa8d49bb41d2b56123bc",
    "login_flower01.mod": "68002fcef8293aafa8a261b04b4e069f773a91473cd5eabfc5a72b2a61d4ce52",
    "login_flower02.mod": "75bdb897322844225903e30084da3db447eff412f8f4a25c83fd89fc93e96936",
    "login_tree00.mod": "1eb3d602800be72298cebc7c5808683612da472edb28c73c2edaee49705ef4f3",
    "login_light00.mod": "ae8fc6723d4e15eb469e4e9472ad8867225afbaac045e2402d0bcd30a2fcc6e6",
    "20_horse_01.mod": "be413e062ab7146e655934a9dfca48470b552e2581e829e2c5be4e11c3328a08",
    "20_horse_02.mod": "a57292716f45b7ac976460268223189b53bdf92ac4530f1f2f0e409f7ea1bdaf",
    "login_flower00.anm": "7ae0288f8f5463662ea4c935b5abf37e8f7f8d60fd0fb0a6f93583228c9fb398",
    "login_tree00.anm": "f5085e0200a2163427f7120f57c4458380f2778737c9ef26b34755c65f009801",
    "login_light00.anm": "0768efe0efaa607aa8e00e4d6f9f4c61b703c1c1d5891128b74cc1bc916ff027",
    "20_horse_01.anm": "63afe662127d332807eed214d90e625b5f9d7973462c01fbe0ee45e9c45df30c",
    "20_horse_02.anm": "a67f346370c5a0b5643b2a3a428340857db509d67df2a72e8bffd5ccf671ec61",
}
TICKS_PER_SECOND = 4800.0
TICKS_PER_FRAME = 160
SIGNS = (-1.0, 1.0, 1.0)
ROOT_JOINT_NAME = "Root"
ROOT_PARENT = 0xFFFFFFFF
# AXES: gltf = (-clientX*0.01, clientY*0.01, clientZ*0.01)
ANIMATED_MODELS = {stem for stem, _ in MODELS}
EXPECTED_ANIMATED = 11
EXPECTED_STATIC = 25


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def pretty(value):
    return json.dumps(value, ensure_ascii=False, indent=1, sort_keys=True) + "\n"


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


# ------------------------------------------------------------ matrix math ----------

def mat_mul(a, b):
    return [sum(a[r * 4 + k] * b[k * 4 + c] for k in range(4)) for r in range(4) for c in range(4)]


def mat_inverse(m):
    a = [list(m[r * 4:r * 4 + 4]) + [1.0 if r == c else 0.0 for c in range(4)] for r in range(4)]
    for col in range(4):
        pivot = max(range(col, 4), key=lambda r: abs(a[r][col]))
        a[col], a[pivot] = a[pivot], a[col]
        div = a[col][col]
        if abs(div) < 1e-12:
            raise ValueError("singular matrix")
        a[col] = [v / div for v in a[col]]
        for r in range(4):
            if r != col:
                factor = a[r][col]
                a[r] = [x - factor * y for x, y in zip(a[r], a[col])]
    out = []
    for r in range(4):
        out.extend(a[r][4:])
    return out


def quat_of_matrix(r):
    trace = r[0][0] + r[1][1] + r[2][2]
    if trace > 0.0:
        s = math.sqrt(trace + 1.0) * 2.0
        w = 0.25 * s
        x = (r[2][1] - r[1][2]) / s
        y = (r[0][2] - r[2][0]) / s
        z = (r[1][0] - r[0][1]) / s
    elif r[0][0] > r[1][1] and r[0][0] > r[2][2]:
        s = math.sqrt(1.0 + r[0][0] - r[1][1] - r[2][2]) * 2.0
        w = (r[2][1] - r[1][2]) / s
        x = 0.25 * s
        y = (r[0][1] + r[1][0]) / s
        z = (r[0][2] + r[2][0]) / s
    elif r[1][1] > r[2][2]:
        s = math.sqrt(1.0 + r[1][1] - r[0][0] - r[2][2]) * 2.0
        w = (r[0][2] - r[2][0]) / s
        x = (r[0][1] + r[1][0]) / s
        y = 0.25 * s
        z = (r[1][2] + r[2][1]) / s
    else:
        s = math.sqrt(1.0 + r[2][2] - r[0][0] - r[1][1]) * 2.0
        w = (r[1][0] - r[0][1]) / s
        x = (r[0][2] + r[2][0]) / s
        y = (r[1][2] + r[2][1]) / s
        z = 0.25 * s
    return unit_quat((x, y, z, w))


def unit_quat(q):
    length = math.sqrt(sum(v * v for v in q))
    if length < 1e-8:
        return (0.0, 0.0, 0.0, 1.0)
    return tuple(v / length for v in q)


def identity_matrix():
    return [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0,
            0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]


def gltf_matrix(world_row):
    """Source row-vector world (cm) -> glTF row-vector matrix (m, X reflected into right-handed)."""
    out = [0.0] * 16
    for r in range(4):
        for c in range(4):
            sr = SIGNS[r] if r < 3 else 1.0
            sc = SIGNS[c] if c < 3 else 1.0
            out[r * 4 + c] = sr * world_row[r * 4 + c] * sc
    out[12] *= 0.01
    out[13] *= 0.01
    out[14] *= 0.01
    return out


def decompose_local(local_row):
    """Row-vector local (client cm) -> glTF translation, rotation quat, scale."""
    g = gltf_matrix(local_row)
    cols = [[g[c * 4 + 0], g[c * 4 + 1], g[c * 4 + 2]] for c in range(3)]
    lengths = [math.sqrt(sum(v * v for v in col)) or 1.0 for col in cols]
    r_col = [[cols[c][r] / lengths[c] for c in range(3)] for r in range(3)]
    q = quat_of_matrix(r_col)
    return [g[12], g[13], g[14]], list(q), list(lengths)


def quat_to_matrix(q):
    x, y, z, w = q
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]


def convert_position(p):
    return (-p[0] * 0.01, p[1] * 0.01, p[2] * 0.01)


def convert_normal(n):
    return (-n[0], n[1], n[2])


def convert_translation_key(p):
    return (-p[0] * 0.01, p[1] * 0.01, p[2] * 0.01)


def convert_rotation_key(q):
    # client spatial rotation is q^-1; X reflection maps the axis to (-qx, qy, qz)
    return unit_quat((-q[0], q[1], q[2], q[3]))


def convert_scale_key(s):
    return (s[0], s[1], s[2])


# ------------------------------------------------------------ per-model build ----------

def model_materials(mod_path):
    """Replicates export_mod_gltf.build_gltf + prepare_103_props.convert_model material dedupe."""
    records = static.parse_materials(mod_path)
    _, entries = props.material_metadata(mod_path)
    name_to_key = {entry["gltf_material_name"]: entry["texture_stem"] for entry in entries}
    materials = []
    index_of_key = {}
    remap = {}
    for old_index, record in enumerate(records):
        name = record.get("diffuse") or record.get("name") or "material"
        key = name_to_key.get(name, str(name).lower())
        if key not in index_of_key:
            index_of_key[key] = len(materials)
            materials.append({
                "name": name,
                "doubleSided": True,
                "pbrMetallicRoughness": {"baseColorFactor": [1.0, 1.0, 1.0, 1.0]},
            })
        remap[old_index] = index_of_key[key]
    return records, materials, remap


def node_trs_matrix(node):
    """Standard glTF column-vector TRS matrix."""
    tx, ty, tz = [float(v) for v in node.get("translation", [0.0, 0.0, 0.0])]
    x, y, z, w = [float(v) for v in node.get("rotation", [0.0, 0.0, 0.0, 1.0])]
    sx, sy, sz = [float(v) for v in node.get("scale", [1.0, 1.0, 1.0])]
    r = [[1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y - z * w), 2.0 * (x * z + y * w)],
         [2.0 * (x * y + z * w), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z - x * w)],
         [2.0 * (x * z - y * w), 2.0 * (y * z + x * w), 1.0 - 2.0 * (x * x + y * y)]]
    matrix = [[r[row][0] * sx, r[row][1] * sy, r[row][2] * sz, (tx, ty, tz)[row]]
              for row in range(3)]
    matrix.append([0.0, 0.0, 0.0, 1.0])
    return matrix


def bind_world_matrices(nodes):
    """World matrix of every glTF node from its bind TRS (standard column-vector composition)."""
    parent = {}
    for index, node in enumerate(nodes):
        for child in node.get("children", []):
            parent[child] = index
    cache = {}

    def world(index):
        if index in cache:
            return cache[index]
        matrix = node_trs_matrix(nodes[index])
        if index in parent:
            p = world(parent[index])
            matrix = [[sum(p[r][k] * matrix[k][c] for k in range(4)) for c in range(4)]
                      for r in range(4)]
        cache[index] = matrix
        return matrix

    return [world(index) for index in range(len(nodes))]


def skin_bind_max_error(gltf):
    """Standard glTF column-vector check: world_bind(joint) * inverseBindMatrix == identity."""
    blob = base64.b64decode(gltf["buffers"][0]["uri"].split(",", 1)[1])
    nodes = gltf["nodes"]
    parent = {}
    for index, node in enumerate(nodes):
        for child in node.get("children", []):
            parent[child] = index
    cache = {}

    def world(index):
        if index in cache:
            return cache[index]
        node = nodes[index]
        tx, ty, tz = [float(v) for v in node.get("translation", [0.0, 0.0, 0.0])]
        x, y, z, w = [float(v) for v in node.get("rotation", [0.0, 0.0, 0.0, 1.0])]
        sx, sy, sz = [float(v) for v in node.get("scale", [1.0, 1.0, 1.0])]
        r = [[1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y - z * w), 2.0 * (x * z + y * w)],
             [2.0 * (x * y + z * w), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z - x * w)],
             [2.0 * (x * z - y * w), 2.0 * (y * z + x * w), 1.0 - 2.0 * (x * x + y * y)]]
        matrix = [[r[row][0] * sx, r[row][1] * sy, r[row][2] * sz, (tx, ty, tz)[row]]
                  for row in range(3)]
        matrix.append([0.0, 0.0, 0.0, 1.0])
        if index in parent:
            p = world(parent[index])
            matrix = [[sum(p[r][k] * matrix[k][c] for k in range(4)) for c in range(4)]
                      for r in range(4)]
        cache[index] = matrix
        return matrix

    skin = gltf["skins"][0]
    accessor = gltf["accessors"][skin["inverseBindMatrices"]]
    view = gltf["bufferViews"][accessor["bufferView"]]
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    worst = 0.0
    for position, node_index in enumerate(skin["joints"]):
        values = struct.unpack_from("<16f", blob, start + position * 64)
        ibm = [[values[col * 4 + row] for col in range(4)] for row in range(4)]
        w = world(node_index)
        product = [[sum(w[r][k] * ibm[k][c] for k in range(4)) for c in range(4)] for r in range(4)]
        worst = max(worst, max(abs(product[r][c] - (1.0 if r == c else 0.0))
                               for r in range(4) for c in range(4)))
    return worst


def build_model(stem, anm_stem):
    mod_path = os.path.join(MAP_DIR, stem + ".mod")
    anm_path = os.path.join(MAP_DIR, anm_stem + ".anm")
    objects = props.parse_mod_objects(mod_path)
    anim_objects = {item["index"]: item for item in anim.parse_mod(mod_path)}
    tracks_all = anim.parse_anm(anm_path)
    anm_raw = open(anm_path, "rb").read()
    outer = struct.unpack_from("<7I", anm_raw, 0)
    ticks_per_frame, first_frame, last_frame, frame_speed = outer[1], outer[2], outer[3], outer[4]
    if ticks_per_frame != TICKS_PER_FRAME or first_frame != 0:
        raise ValueError("%s: unexpected ANM time header %r" % (anm_stem, outer))
    duration = last_frame / float(frame_speed)

    records, materials, remap = model_materials(mod_path)
    # LXJ-583: DDS/TGA models (horses, flowers) keep raw MOD UVs; TIF models (tree, light) need
    # the V flip because the TIF rows are stored bottom-up relative to the MOD UVs.
    flip_v = props.needs_tif_v_flip(records)
    bones = [o for o in objects if o["marker"] == static.BONE_MARKER]
    meshes = [o for o in objects if o["marker"] == static.MESH_MARKER]
    bone_index = {b["index"] for b in bones}

    # Joints: Root, then bones, then mesh objects the ANM drives by name (flower petals).
    object_joints = [m for m in meshes if m["name"] in tracks_all]
    joints = [{"index": None, "kind": "root", "name": ROOT_JOINT_NAME, "world": identity_matrix(),
               "parent": None}]
    for bone in sorted(bones, key=lambda b: b["index"]):
        joints.append({"index": bone["index"], "kind": "bone", "name": bone["name"],
                       "world": list(anim_objects[bone["index"]]["node_matrix"]),
                       "parent": bone["parent"]})
    for mesh in sorted(object_joints, key=lambda m: m["index"]):
        joints.append({"index": mesh["index"], "kind": "object", "name": mesh["name"],
                       "world": list(anim_objects[mesh["index"]]["node_matrix"]),
                       "parent": ROOT_PARENT})
    joint_of_index = {}
    for position, joint in enumerate(joints):
        if joint["index"] is not None:
            joint_of_index[joint["index"]] = position
    for joint in joints:
        if joint["kind"] == "root":
            joint["parent_joint"] = None
        else:
            # A node whose parent is not a joint (ROOT or an unanimated mesh) hangs from Root.
            joint["parent_joint"] = joint_of_index.get(joint["parent"], 0)

    # Node transforms (local = world * inverse(parent world), row-vector convention).
    nodes = []
    for position, joint in enumerate(joints):
        parent = joint["parent_joint"]
        if parent is None:
            local = joint["world"]
        else:
            local = mat_mul(joint["world"], mat_inverse(joints[parent]["world"]))
        translation, rotation, scale = decompose_local(local)
        joint["local"] = (translation, rotation, scale)
        node = {"name": joint["name"], "translation": translation, "rotation": rotation,
                "scale": scale}
        nodes.append(node)
        if parent is not None:
            nodes[parent].setdefault("children", []).append(position)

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
        item = {"bufferView": view, "componentType": ctype, "count": count, "type": kind}
        if extra:
            item.update(extra)
        accessors.append(item)
        return len(accessors) - 1

    def mesh_joint_target(mesh):
        parent = mesh["parent"]
        if parent == ROOT_PARENT:
            return joint_of_index.get(mesh["index"], 0)
        if parent in joint_of_index:
            return joint_of_index[parent]
        return 0

    primitives = []
    vertex_total = 0
    triangle_total = 0
    rigid_pieces = 0
    skinned_pieces = 0
    already_world_skipped = 0
    for mesh in meshes:
        count = mesh["vertex_num"]
        positions = mesh["positions"]
        normals = mesh["normals"]
        if not mesh.get("bone_records") and static.needs_chunk_transform(mesh):
            # LXJ-570 + LXJ-573 root cause: ALL animated prop rigid pieces are authored in model
            # space (their raw positions are the model-space bind pose; the anim node_matrix
            # carries the bone/chunk world pivot).  The static needs_chunk_transform heuristic
            # only tests |center| < 1000 cm, so it wrongly flagged 26 animated-prop pieces:
            #   * login_light00: 18 lantern/tassel pieces (LXJ-570; centroid ~= node_matrix
            #     translation within 34 cm because a lantern hangs just ~0.65 m below its bone);
            #   * login_tree00: 6 branch / blossom pieces (centres 550-770 cm, raw already in the
            #     model-space tree; their centroid is up to 1736 cm from the node pivot);
            #   * 20_horse_01/02: the 2 cargo add meshes (centroid 71/62 cm from the bone pivot,
            #     just the saddle sitting on the horses back).
            # Applying the mesh-local NODE_TM to those raw positions a second time scattered the
            # lanterns into clusters, tore branches off the cherry tree and exploded the horse
            # cargo.  For animated props the raw positions are already the bind pose, so the
            # chunk NODE_TM is never applied here (the centroid<50cm gate of LXJ-570 was a
            # property of the lantern only and missed tree/horse).  The static exporter keeps
            # its own needs_chunk_transform heuristic.
            already_world_skipped += 1
        converted = [convert_position(p) for p in positions]
        raw_positions = b"".join(struct.pack("<3f", *p) for p in converted)
        pos_view = add_view(raw_positions, 34962)
        pos_acc = add_accessor(pos_view, 5126, count, "VEC3", {
            "min": [min(p[i] for p in converted) for i in range(3)],
            "max": [max(p[i] for p in converted) for i in range(3)],
        })
        raw_normals = b"".join(struct.pack("<3f", *convert_normal(n)) for n in normals)
        norm_acc = add_accessor(add_view(raw_normals, 34962), 5126, count, "VEC3")
        uvs = mesh["uvs"][:count]
        # LXJ-583: DDS/TGA use the raw top-left UVs (horse head v 0.56..1.00 = chestnut face);
        # TIF textures are bottom-up relative to the MOD UVs and keep 1-v (tree/light).
        raw_uv = b"".join(struct.pack("<2f", u, (1.0 - v) if flip_v else v) for u, v in uvs)
        raw_uv += struct.pack("<2f", 0.0, 0.0) * (count - len(uvs))
        uv_acc = add_accessor(add_view(raw_uv, 34962), 5126, count, "VEC2")

        starts = mesh.get("influence_starts") or []
        records_bone = mesh.get("bone_records") or []
        if starts and records_bone:
            skinned_pieces += 1
        else:
            rigid_pieces += 1
        target = mesh_joint_target(mesh)
        join_pairs = []
        weight_pairs = []
        for v in range(count):
            if starts and records_bone:
                bones_num, start = starts[v] if v < len(starts) else (0, 0)
                js, ws = [], []
                for k in range(bones_num):
                    ridx = start + k
                    if 0 <= ridx < len(records_bone):
                        bone_idx, weight = records_bone[ridx][0], records_bone[ridx][1]
                        mapped = joint_of_index.get(bone_idx)
                        if mapped is not None:
                            js.append(mapped)
                            ws.append(weight)
                while len(js) < 4:
                    js.append(0)
                    ws.append(0.0)
                total = sum(ws)
                if total > 1e-6:
                    ws = [w / total for w in ws]
                join_pairs.append(js[:4])
                weight_pairs.append(ws[:4])
            else:
                join_pairs.append([target, 0, 0, 0])
                weight_pairs.append([1.0, 0.0, 0.0, 0.0])
        joint_acc = add_accessor(add_view(b"".join(struct.pack("<4H", *j) for j in join_pairs),
                                         34962), 5123, count, "VEC4")
        weight_acc = add_accessor(add_view(b"".join(struct.pack("<4f", *w) for w in weight_pairs),
                                           34962), 5126, count, "VEC4")

        attributes = {"POSITION": pos_acc, "NORMAL": norm_acc, "TEXCOORD_0": uv_acc,
                      "JOINTS_0": joint_acc, "WEIGHTS_0": weight_acc}
        triangles = mesh["triangles"]
        groups = mesh.get("groups") or [(0, 0, len(triangles))]
        for group_mtl, group_start, group_faces in groups:
            flat = []
            for tri in triangles[group_start:group_start + group_faces]:
                flat.extend((tri[0], tri[2], tri[1]))
            if not flat:
                continue
            idx_acc = add_accessor(add_view(b"".join(struct.pack("<H", i) for i in flat), 34963),
                                   5123, len(flat), "SCALAR")
            # LXJ-582: the face group's dwMtlIndex is the record's FILE_MATERIAL_HEADER.dwIndex
            # (103 MODs number the table n..1, 1-based). The old len-1-group_mtl put the horse head
            # (group 6) on record 1 = cargo atlas instead of record 2 = b_horse01/02.
            old_index = None
            for record_position, record in enumerate(records or []):
                if record.get("index") == group_mtl:
                    old_index = record_position
                    break
            if old_index is None:
                old_index = len(records) - 1 - group_mtl if records else 0
            if old_index < 0 or old_index >= len(records):
                old_index = 0
            primitives.append({"attributes": attributes, "indices": idx_acc,
                               "material": remap.get(old_index, 0)})
            triangle_total += len(flat) // 3
        vertex_total += count

    # Inverse bind matrices: IBM = inverse((gltf_matrix(world))^T), column-major.
    # Inverse bind matrices from the reconstructed glTF node TRS hierarchy (LXJ-533): glTF 2.0 stores
    # MAT4 column-major and skinning needs world_bind * IBM == identity. The original code inverted
    # the MOD joint world directly and wrote it transposed; flowers also had up to 0.16 residual
    # between the MOD world and the decomposed node TRS, which using the node hierarchy removes.
    bind_worlds = bind_world_matrices(nodes)
    ibm_start = len(binary)
    while len(binary) % 4:
        binary.append(0)
    ibm_start = len(binary)
    binary.extend(b"\x00" * (64 * len(joints)))
    for position, joint in enumerate(joints):
        world = bind_worlds[position]
        flat = [world[r][c] for r in range(4) for c in range(4)]
        inv = mat_inverse(flat)
        column_major = [inv[r * 4 + c] for c in range(4) for r in range(4)]
        binary[ibm_start + position * 64:ibm_start + position * 64 + 64] = \
            struct.pack("<16f", *column_major)
    ibm_view = {"buffer": 0, "byteOffset": ibm_start, "byteLength": 64 * len(joints)}
    views.append(ibm_view)
    ibm_acc = len(accessors)
    accessors.append({"bufferView": len(views) - 1, "componentType": 5126,
                      "count": len(joints), "type": "MAT4"})

    # Animation channels.
    channels = []
    samplers = []
    animated_joints = 0
    frame0_error = 0.0

    def add_sampler(times, values, kind, entries, interpolation="LINEAR"):
        t_acc = add_accessor(add_view(b"".join(struct.pack("<f", t) for t in times), None),
                             5126, len(times), "SCALAR", {"min": [min(times)], "max": [max(times)]})
        v_acc = add_accessor(add_view(b"".join(struct.pack("<%df" % entries, *v) for v in values),
                                      None), 5126, len(values), kind)
        samplers.append({"input": t_acc, "output": v_acc, "interpolation": interpolation})
        return len(samplers) - 1

    for position, joint in enumerate(joints):
        track = tracks_all.get(joint["name"])
        if not track:
            continue
        node_has_channel = False
        if track["positions"] and len(track["positions"]) >= 2:
            times = [(k[0] - TICKS_PER_FRAME) / TICKS_PER_SECOND for k in track["positions"]]
            values = [convert_translation_key(k[1]) for k in track["positions"]]
            samplers_idx = add_sampler(times, values, "VEC3", 3)
            channels.append({"sampler": samplers_idx,
                             "target": {"node": position, "path": "translation"}})
            node_has_channel = True
            first = values[0]
            bind = joint["local"][0]
            frame0_error = max(frame0_error, max(abs(a - b) for a, b in zip(first, bind)))
        if track["rotations"] and len(track["rotations"]) >= 2:
            times = [(k[0] - TICKS_PER_FRAME) / TICKS_PER_SECOND for k in track["rotations"]]
            values = []
            prev = None
            for key in track["rotations"]:
                q = convert_rotation_key(key[1])
                if prev is not None and sum(a * b for a, b in zip(prev, q)) < 0.0:
                    q = tuple(-v for v in q)
                values.append(q)
                prev = q
            samplers_idx = add_sampler(times, values, "VEC4", 4)
            channels.append({"sampler": samplers_idx,
                             "target": {"node": position, "path": "rotation"}})
            node_has_channel = True
            bind_q = joint["local"][1]
            q0 = values[0]
            diff = min(max(abs(a - b) for a, b in zip(bind_q, q0)),
                       max(abs(a + b) for a, b in zip(bind_q, q0)))
            frame0_error = max(frame0_error, diff)
        if track["scales"] and len(track["scales"]) >= 2:
            times = [(k[0] - TICKS_PER_FRAME) / TICKS_PER_SECOND for k in track["scales"]]
            values = [convert_scale_key(k[1]) for k in track["scales"]]
            samplers_idx = add_sampler(times, values, "VEC3", 3)
            channels.append({"sampler": samplers_idx,
                             "target": {"node": position, "path": "scale"}})
            node_has_channel = True
        elif any(abs(s - 1.0) > 1e-4 for s in joint["local"][2]):
            # Preserve the bind scale when the track animates only translation/rotation.
            values = [tuple(joint["local"][2]), tuple(joint["local"][2])]
            samplers_idx = add_sampler([0.0, duration], values, "VEC3", 3)
            channels.append({"sampler": samplers_idx,
                             "target": {"node": position, "path": "scale"}})
            node_has_channel = True
        if node_has_channel:
            animated_joints += 1

    # Time sanity: every channel must span [0, duration] within a tick.
    for sampler in samplers:
        acc = accessors[sampler["input"]]
        if acc["min"][0] < -1e-4 or acc["max"][0] > duration + 1e-3:
            raise ValueError("%s: key times outside [0, %.4f]: %s..%s"
                             % (stem, duration, acc["min"][0], acc["max"][0]))

    # Mesh node carrying every primitive; one skin for the whole model.
    mesh_node_index = len(nodes)
    nodes.append({"name": stem, "mesh": 0, "skin": 0})
    roots = [0] + [mesh_node_index]
    # Root may already be a child-less node; make sure it is in the scene once.
    gltf = {
        "asset": {"version": "2.0", "generator": "LingXuJie 103 prop anim exporter"},
        "scene": 0,
        "scenes": [{"nodes": roots}],
        "nodes": nodes,
        "meshes": [{"name": stem, "primitives": primitives}],
        "materials": materials,
        "skins": [{"joints": list(range(len(joints))), "inverseBindMatrices": ibm_acc}],
        "bufferViews": views,
        "accessors": accessors,
        "buffers": [{"byteLength": len(binary)}],
    }
    if channels:
        gltf["animations"] = [{"name": stem, "channels": channels, "samplers": samplers}]
    gltf["buffers"][0]["byteLength"] = len(binary)
    gltf["buffers"][0]["uri"] = "data:application/octet-stream;base64," \
        + base64.b64encode(bytes(binary)).decode("ascii")
    skin_error = skin_bind_max_error(gltf)
    if skin_error > 1e-3:
        raise ValueError("%s: skin bind is not identity: %.4g" % (stem, skin_error))

    stats = {
        "name": stem,
        "anm": anm_stem + ".anm",
        "gltf": "Saved/CharMakePropAnim/gltf/%s.gltf" % stem,
        "vertices": vertex_total,
        "triangles": triangle_total,
        "primitives": len(primitives),
        "joints": len(joints),
        "bones": len(bones),
        "object_joints": len(object_joints),
        "rigid_pieces": rigid_pieces,
        "skinned_pieces": skinned_pieces,
        "already_world_skipped_chunk_transform": already_world_skipped,
        "animated_joints": animated_joints,
        "channels": len(channels),
        "frames": last_frame + 1,
        "fps": frame_speed,
        "duration_s": round(duration, 6),
        "frame0_max_error": round(frame0_error, 4),
        "skin_bind_max_error": round(skin_error, 9),
        "materials": [m["name"] for m in materials],
    }
    return gltf, stats, objects


def verify_bind_geometry(stem, gltf, objects):
    """Our positions/normals/uvs must equal the static prop glTF's, vertex for vertex."""
    records_full = static.parse_materials(os.path.join(MAP_DIR, stem + ".mod"))
    # LXJ-570 + LXJ-573: the static reference is built by the same needs_chunk_transform
    # heuristic that wrongly re-applies the mesh-local NODE_TM to the animated props' model-space
    # pieces (18 light00 + 6 tree + 2 horse-cargo = 26). It is not a valid reference after the
    # fix; build it with the chunk transform skipped (the __NO_TM__ name prefix is the static
    # exporter's documented "already world" opt-out).
    import copy as _copy
    objects = _copy.deepcopy(objects)
    for item in objects:
        if item.get("positions") and not item.get("bone_records"):
            item["name"] = "__NO_TM__" + str(item.get("name", ""))
    static_gltf, static_blob = static.build_gltf(objects, stem, records_full, bake_base=False,
                                                 flip_v=props.needs_tif_v_flip(records_full))
    our_blob = base64.b64decode(gltf["buffers"][0]["uri"].split(",", 1)[1])

    def read(doc, blob, accessor_index, comps, fmt):
        acc = doc["accessors"][accessor_index]
        view = doc["bufferViews"][acc["bufferView"]]
        start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        size = comps * struct.calcsize(fmt)
        count = acc["count"]
        return [struct.unpack_from("<%d%s" % (comps, fmt), blob, start + i * size)
                for i in range(count)]

    static_meshes = static_gltf["meshes"][0]["primitives"]
    our_attr = []
    seen = set()
    for prim in gltf["meshes"][0]["primitives"]:
        key = prim["attributes"]["POSITION"]
        if key not in seen:
            seen.add(key)
            our_attr.append(prim["attributes"])
    static_attr = []
    seen = set()
    for prim in static_meshes:
        key = prim["attributes"]["POSITION"]
        if key not in seen:
            seen.add(key)
            static_attr.append(prim["attributes"])
    if len(our_attr) != len(static_attr):
        raise ValueError("%s: %d mesh attribute sets vs static %d"
                         % (stem, len(our_attr), len(static_attr)))
    max_pos = max_norm = max_uv = 0.0
    for ours, theirs in zip(our_attr, static_attr):
        ours_pos = read(gltf, our_blob, ours["POSITION"], 3, "f")
        theirs_pos = read(static_gltf, static_blob, theirs["POSITION"], 3, "f")
        if len(ours_pos) != len(theirs_pos):
            raise ValueError("%s: vertex count %d vs static %d"
                             % (stem, len(ours_pos), len(theirs_pos)))
        for a, b in zip(ours_pos, theirs_pos):
            max_pos = max(max_pos, max(abs(x - y) for x, y in zip(a, b)))
        for a, b in zip(read(gltf, our_blob, ours["NORMAL"], 3, "f"),
                        read(static_gltf, static_blob, theirs["NORMAL"], 3, "f")):
            max_norm = max(max_norm, max(abs(x - y) for x, y in zip(a, b)))
        for a, b in zip(read(gltf, our_blob, ours["TEXCOORD_0"], 2, "f"),
                        read(static_gltf, static_blob, theirs["TEXCOORD_0"], 2, "f")):
            max_uv = max(max_uv, max(abs(x - y) for x, y in zip(a, b)))
    if max_pos > 1e-5 or max_norm > 1e-5 or max_uv > 1e-5:
        raise ValueError("%s: bind geometry differs from static (pos %.2g norm %.2g uv %.2g)"
                         % (stem, max_pos, max_norm, max_uv))
    return max_pos, max_norm, max_uv


def build_plan():
    hashes = {}
    for name, expected in INPUT_SHA256.items():
        path = os.path.join(MAP_DIR, name)
        actual = sha256_file(path) if os.path.exists(path) else None
        if actual != expected:
            raise ValueError("input hash mismatch for %s: %s != %s" % (name, actual, expected))
        hashes[name] = actual
    raw_map = open(os.path.join(MAP_DIR, "103.map"), "rb").read()
    rows, _ = props.parse_map_objects(raw_map)
    if len(rows) != props.EXPECTED_OPTIONS:
        raise ValueError("expected 36 GX_OBJECT rows, got %d" % len(rows))
    placements = []
    animated = static_count = 0
    for row in rows:
        stem = os.path.splitext(row["source_name"])[0].lower()
        is_animated = stem in ANIMATED_MODELS
        animated += 1 if is_animated else 0
        static_count += 0 if is_animated else 1
        placements.append({
            "label": "%s%s_%02d" % (props.PROP_LABEL_PREFIX, stem.upper(), row["line"]),
            "model": stem,
            "animated": is_animated,
            "source_line": row["line"],
        })
    if animated != EXPECTED_ANIMATED or static_count != EXPECTED_STATIC:
        raise ValueError("animation split %d/%d != %d/%d"
                         % (animated, static_count, EXPECTED_ANIMATED, EXPECTED_STATIC))

    models = []
    gltf_files = {}
    for stem, anm_stem in MODELS:
        gltf, stats, objects = build_model(stem, anm_stem)
        max_pos, max_norm, max_uv = verify_bind_geometry(stem, gltf, objects)
        stats["bind_pos_error"] = max_pos
        encoded = json.dumps(gltf, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode("utf-8")
        stats["gltf_sha256"] = hashlib.sha256(encoded).hexdigest()
        stats["gltf_bytes"] = len(encoded)
        models.append(stats)
        gltf_files[stem] = encoded
    plan = {
        "schema": 1,
        "note": "generated by Tools/prepare_103_prop_anim.py from fixed client .mod/.anm; do not hand edit",
        "input_hashes": hashes,
        "models": models,
        "placements": placements,
        "animated": animated,
        "static": static_count,
        "animated_models": sorted(ANIMATED_MODELS),
        "static_models": ["login_flower03"],
    }
    return plan, gltf_files


def write_plan(plan, gltf_files):
    os.makedirs(GLTF_DIR, exist_ok=True)
    hashes = {}
    for stem, encoded in gltf_files.items():
        path = os.path.join(GLTF_DIR, stem + ".gltf")
        with open(path, "wb") as handle:
            handle.write(encoded)
        hashes[stem] = hashlib.sha256(encoded).hexdigest()
    plan_text = pretty(plan)
    with open(PLAN, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(plan_text)
    ledger = {
        "plan_path": "Saved/CharMakePropAnim/plan.json",
        "plan_sha256": hashlib.sha256(plan_text.encode("utf-8")).hexdigest(),
        "gltf_sha256": hashes,
        "animated": plan["animated"],
        "static": plan["static"],
    }
    with open(LEDGER, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(pretty(ledger))
    return ledger


def verify():
    problems = []
    plan, gltf_files = build_plan()
    if not os.path.exists(PLAN):
        problems.append("missing %s" % PLAN)
    elif open(PLAN, "rb").read() != pretty(plan).encode("utf-8"):
        problems.append("plan.json differs from recomputation")
    for stem, encoded in gltf_files.items():
        path = os.path.join(GLTF_DIR, stem + ".gltf")
        if not os.path.exists(path):
            problems.append("missing %s" % path)
        elif open(path, "rb").read() != encoded:
            problems.append("gltf differs: %s" % path)
    if not os.path.exists(LEDGER):
        problems.append("missing %s" % LEDGER)
    else:
        ledger = json.loads(open(LEDGER, encoding="utf-8").read())
        if ledger.get("plan_sha256") != hashlib.sha256(pretty(plan).encode("utf-8")).hexdigest():
            problems.append("ledger plan_sha256 differs")
        for stem, encoded in gltf_files.items():
            if ledger.get("gltf_sha256", {}).get(stem) != hashlib.sha256(encoded).hexdigest():
                problems.append("ledger gltf hash differs: %s" % stem)
    if problems:
        for problem in problems:
            print("PROP_ANIM_PROBLEM:", problem)
        print("PROP_ANIM: FAIL problems=%d" % len(problems))
        return 1
    print("PROP_ANIM: PASS models=%d animated=%d static=%d"
          % (len(plan["models"]), plan["animated"], plan["static"]))
    return 0


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--verify" in argv:
        return verify()
    plan, gltf_files = build_plan()
    ledger = write_plan(plan, gltf_files)
    for model in plan["models"]:
        print("%-15s joints=%-2d bones=%-2d objects=%-2d animated=%-2d ch=%-2d frames=%-3d %.4fs "
              "verts=%-4d tris=%-4d f0_err=%.4f %s" % (
                  model["name"], model["joints"], model["bones"], model["object_joints"],
                  model["animated_joints"], model["channels"], model["frames"],
                  model["duration_s"], model["vertices"], model["triangles"],
                  model["frame0_max_error"], ",".join(model["materials"])))
    print("placements: %d animated=%d static=%d" % (
        len(plan["placements"]), plan["animated"], plan["static"]))
    print("wrote %s" % PLAN)
    print("PROP_ANIM: WROTE plan_sha256=%s gltfs=%d" % (ledger["plan_sha256"], len(gltf_files)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
