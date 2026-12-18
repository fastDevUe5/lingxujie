"""LXJ-531: land the two animated fixed-client map-97 objects as skinned glTF 2.0 + anim layout.

Sources (read-only fixed CN2025 payloads under the research area, hashes frozen below):
    extracted/Map/star_001.mod / star_001.anm       5 mesh objects (mindle01..05), 5 position tracks
    extracted/Map/97_titan_mang.mod / .anm          10 bones + skinned mesh c, 6 rotation tracks
The same four hashes are also recorded in Assets/Map/scene97/97_objects_layout.json source.sha256.

Outputs (text, tracked):
    Assets/Moxiang/ue_import/select_scene97/star_001_anim.gltf
    Assets/Moxiang/ue_import/select_scene97/97_titan_mang_anim.gltf
    Assets/Map/scene97/97_anim_layout.json

The glTF export reuses the accepted LXJ-507 animated prop pipeline
(Tools/prepare_103_prop_anim.py: build_model / verify_bind_geometry: Root joint + bones / driven mesh
objects as joints, rigid pieces weighted 1.0, ANM local keys at 30 fps, q_gltf = (-qx,qy,qz,qw),
single animation), relabels asset.generator, and corrects one measured defect of that shared
exporter (LXJ-532): build_model writes each inverseBindMatrices entry as the row-vector inverse
flattened row-major, which is the transpose of the glTF 2.0 column-major matrix, so Unreal's
Interchange skinning multiplied vertices by a wrong matrix (titan pieces stretched into a huge blue
wing, stars misplaced). Since the glTF node transforms are standard, transposing every 4x4 IBM back
gives world_bind(joint) * IBM = identity (checked here: skin_bind_max_error <= 1e-3); the shared
exporter is left untouched. vertex/normal/uv of the bind pose must equal both the static exporter
and the landed LXJ-528 static glTFs (checked here, tolerance 1e-5). Animations are NOT imported into
Unreal in this script; fire.anm / wood_lamp01.anm mesh/UV tracks are out of scope.

    py Tools/prepare_select_scene97_anim.py
    py Tools/prepare_select_scene97_anim.py --check
    # -> SELECT_SCENE97_ANIM_PREPARE: PASS (2 models: star_001 20v/10tri 5ch 599f 19.9333s, 97_titan_mang 158v/208tri 6ch 85f 2.8000s; 10 animated placements; bind geometry == static)
"""

import base64
import hashlib
import json
import math
import os
import struct
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDY = os.environ.get("MOXIANG_STUDY") or r"C:\Users\tk\Desktop\moxiang-study"
MAP_DIR = os.path.join(STUDY, "extracted", "Map")
TOOLS = os.path.dirname(os.path.abspath(__file__))
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
GLTF_DIR = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "select_scene97")
STATIC_LAYOUT = os.path.join(PROJECT, "Assets", "Map", "scene97", "97_objects_layout.json")
LAYOUT_OUT = os.path.join(PROJECT, "Assets", "Map", "scene97", "97_anim_layout.json")
GENERATOR = "LingXuJie 97 object anim exporter"

SOURCE_HASHES = {
    "star_001.mod": "9a0220b0c64885126a0cc24613945e1d72c32a8773b85170b19e6242fb1f162c",
    "star_001.anm": "a1ef5d15810b8d5ad31614d639cc8545a4c6dcb1c64d1e695ea41485c04d69d3",
    "97_titan_mang.mod": "6d02f8b03d64cbf2cde5d7f2ad78ea1b3c80e57f02fbfcf739bf8b99341061bd",
    "97_titan_mang.anm": "399e3a7b56862066a8e554f4095d82a32874c1c12f6114323e1a97fb1064b1c5",
}
MODELS = ("star_001", "97_titan_mang")
EXPECTED = {
    "star_001": {
        "joints": 6, "bones": 0, "object_joints": 5, "rigid_pieces": 5, "skinned_pieces": 0,
        "animated_joints": 5, "channels": 5, "frames": 599, "fps": 30, "duration_s": 19.933333,
        "vertices": 20, "triangles": 10, "primitives": 5, "materials": ["star_001.tga"],
    },
    "97_titan_mang": {
        "joints": 11, "bones": 10, "object_joints": 0, "rigid_pieces": 0, "skinned_pieces": 1,
        "animated_joints": 6, "channels": 6, "frames": 85, "fps": 30, "duration_s": 2.8,
        "vertices": 158, "triangles": 208, "primitives": 2, "materials": ["titanA_v3_c.tif"],
    },
}
TOLERANCE = 1e-5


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


def read_sources():
    for name, expected in SOURCE_HASHES.items():
        path = os.path.join(MAP_DIR, name)
        if not os.path.isfile(path):
            raise SystemExit("missing fixed-client source %s" % path)
        actual = sha256_file(path)
        if actual != expected:
            raise SystemExit("%s sha256 %s != %s" % (name, actual, expected))


def read_static_layout():
    with open(STATIC_LAYOUT, encoding="utf-8") as handle:
        static = json.load(handle)
    static_sha = static.get("source", {}).get("sha256", {})
    for name, expected in SOURCE_HASHES.items():
        if static_sha.get(name) != expected:
            raise SystemExit("97_objects_layout.json source hash mismatch for %s: %s != %s"
                             % (name, static_sha.get(name), expected))
    placements = {"animated": [], "static": []}
    counts = {"animated": 0, "static": 0}
    for row in static.get("placements", []):
        stem = row["model"]
        label = "MX_LZ_97_OBJ_%s_L%d" % (stem.upper(), row["line"])
        if stem in MODELS:
            placements["animated"].append({
                "line": row["line"], "model": stem, "label": label,
                "anim": "Assets/Moxiang/ue_import/select_scene97/%s_anim.gltf" % stem,
            })
        else:
            placements["static"].append({"line": row["line"], "model": stem, "label": label})
        counts[stem] = counts.get(stem, 0) + 1
    counts["animated"] = len(placements["animated"])
    counts["static"] = len(placements["static"])
    if counts["animated"] != 10 or counts["static"] != 9 or counts.get("star_001") != 9 \
            or counts.get("97_titan_mang") != 1 or counts.get("fire") != 8 \
            or counts.get("wood_lamp01") != 1:
        raise SystemExit("unexpected placement split: %s" % counts)
    return placements, counts, sha256_file(STATIC_LAYOUT)


def read_accessor(doc, blob, accessor_index, components):
    accessor = doc["accessors"][accessor_index]
    view = doc["bufferViews"][accessor["bufferView"]]
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    size = components * struct.calcsize("<f")
    count = accessor["count"]
    return [struct.unpack_from("<%df" % components, blob, offset + index * size)
            for index in range(count)]


def attribute_groups(doc, blob):
    groups = []
    seen = set()
    for primitive in doc["meshes"][0]["primitives"]:
        key = primitive["attributes"]["POSITION"]
        if key in seen:
            continue
        seen.add(key)
        groups.append({
            name: read_accessor(doc, blob, primitive["attributes"][name], components)
            for name, components in (("POSITION", 3), ("NORMAL", 3), ("TEXCOORD_0", 2))
        })
    return groups


def compare_with_landed_static(stem, gltf):
    landed_path = os.path.join(GLTF_DIR, "%s.gltf" % stem)
    with open(landed_path, encoding="utf-8") as handle:
        landed = json.load(handle)
    landed_blob = base64.b64decode(landed["buffers"][0]["uri"].split(",", 1)[1])
    ours_blob = base64.b64decode(gltf["buffers"][0]["uri"].split(",", 1)[1])
    ours = attribute_groups(gltf, ours_blob)
    theirs = attribute_groups(landed, landed_blob)
    if len(ours) != len(theirs):
        raise ValueError("%s: %d attribute groups vs landed static %d"
                         % (stem, len(ours), len(theirs)))
    worst = {"POSITION": 0.0, "NORMAL": 0.0, "TEXCOORD_0": 0.0}
    for left, right in zip(ours, theirs):
        for name in worst:
            if len(left[name]) != len(right[name]):
                raise ValueError("%s: %s vertex count %d vs landed %d"
                                 % (stem, name, len(left[name]), len(right[name])))
            for a, b in zip(left[name], right[name]):
                worst[name] = max(worst[name], max(abs(x - y) for x, y in zip(a, b)))
    if max(worst.values()) > TOLERANCE:
        raise ValueError("%s: bind geometry differs from landed static: %s" % (stem, worst))
    return {name: round(value, 9) for name, value in worst.items()}


def channel_rows(gltf):
    blob = base64.b64decode(gltf["buffers"][0]["uri"].split(",", 1)[1])
    names = [node.get("name") for node in gltf["nodes"]]
    animation = gltf["animations"][0]
    rows = []
    for channel in animation["channels"]:
        sampler = animation["samplers"][channel["sampler"]]
        node = names[channel["target"]["node"]]
        path = channel["target"]["path"]
        times = [value[0] for value in read_accessor(gltf, blob, sampler["input"], 1)]
        if path == "translation":
            values = read_accessor(gltf, blob, sampler["output"], 3)
            closure = round(math.dist(values[0], values[-1]), 6)
            travel = round(max(math.dist(values[0], value) for value in values), 6)
            rows.append({"node": node, "path": path, "keys": len(times),
                         "t_start": round(times[0], 6), "t_end": round(times[-1], 6),
                         "closure": closure, "unit": "m", "max_from_first": travel})
        elif path == "rotation":
            values = read_accessor(gltf, blob, sampler["output"], 4)

            def angle(a, b):
                dot = abs(sum(x * y for x, y in zip(a, b)))
                return math.degrees(2.0 * math.acos(min(1.0, dot)))

            closure = round(angle(values[0], values[-1]), 4)
            swing = round(max(angle(values[0], value) for value in values), 4)
            rows.append({"node": node, "path": path, "keys": len(times),
                         "t_start": round(times[0], 6), "t_end": round(times[-1], 6),
                         "closure": closure, "unit": "deg", "max_from_first": swing})
        else:
            raise ValueError("unexpected animation path %s" % path)
    return rows


def transpose_inverse_bind_matrices(gltf):
    """Fix build_model's row-vector IBM storage: transpose every 4x4 back to glTF column-major."""
    blob = bytearray(base64.b64decode(gltf["buffers"][0]["uri"].split(",", 1)[1]))
    skin = gltf["skins"][0]
    accessor = gltf["accessors"][skin["inverseBindMatrices"]]
    view = gltf["bufferViews"][accessor["bufferView"]]
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    for index in range(accessor["count"]):
        values = struct.unpack_from("<16f", blob, start + index * 64)
        fixed = [values[(k % 4) * 4 + (k // 4)] for k in range(16)]
        struct.pack_into("<16f", blob, start + index * 64, *fixed)
    gltf["buffers"][0]["uri"] = "data:application/octet-stream;base64," \
        + base64.b64encode(bytes(blob)).decode("ascii")
    gltf["buffers"][0]["byteLength"] = len(blob)


def mat_mul(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def node_local_matrix(node):
    """Standard glTF column-vector TRS matrix."""
    tx, ty, tz = [float(v) for v in node.get("translation", [0.0, 0.0, 0.0])]
    x, y, z, w = [float(v) for v in node.get("rotation", [0.0, 0.0, 0.0, 1.0])]
    sx, sy, sz = [float(v) for v in node.get("scale", [1.0, 1.0, 1.0])]
    r = [[1.0 - 2.0 * (y * y + z * z), 2.0 * (x * y - z * w), 2.0 * (x * z + y * w)],
         [2.0 * (x * y + z * w), 1.0 - 2.0 * (x * x + z * z), 2.0 * (y * z - x * w)],
         [2.0 * (x * z - y * w), 2.0 * (y * z + x * w), 1.0 - 2.0 * (x * x + y * y)]]
    m = [[r[row][0] * sx, r[row][1] * sy, r[row][2] * sz, (tx, ty, tz)[row]] for row in range(3)]
    m.append([0.0, 0.0, 0.0, 1.0])
    return m


def skin_bind_max_error(gltf):
    """Verify standard glTF skinning: world_bind(joint) * inverseBindMatrix == identity."""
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
        matrix = node_local_matrix(nodes[index])
        if index in parent:
            matrix = mat_mul(world(parent[index]), matrix)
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
        product = mat_mul(world(node_index), ibm)
        worst = max(worst, max(abs(product[r][c] - (1.0 if r == c else 0.0))
                               for r in range(4) for c in range(4)))
    return worst


def build():
    read_sources()
    placements, counts, static_layout_sha = read_static_layout()
    import prepare_103_prop_anim as base  # noqa: E402 - verified LXJ-507 animated exporter

    model_rows = {}
    gltf_files = {}
    for stem in MODELS:
        gltf, stats, objects = base.build_model(stem, stem)
        gltf["asset"]["generator"] = GENERATOR
        transpose_inverse_bind_matrices(gltf)
        skin_error = skin_bind_max_error(gltf)
        if skin_error > 1e-3:
            raise ValueError("%s: skin bind is not identity after IBM transpose: %.4g"
                             % (stem, skin_error))
        bind_exporter = base.verify_bind_geometry(stem, gltf, objects)
        if max(bind_exporter) > TOLERANCE:
            raise ValueError("%s: bind geometry differs from static exporter: %s"
                             % (stem, bind_exporter))
        bind_landed = compare_with_landed_static(stem, gltf)
        for key, expected in EXPECTED[stem].items():
            if stats.get(key) != expected:
                raise ValueError("%s: %s=%r != expected %r"
                                 % (stem, key, stats.get(key), expected))
        encoded = canonical(gltf).encode("utf-8")
        gltf_files[stem] = encoded
        model_rows[stem] = {
            "anm": stem + ".anm",
            "gltf": "Assets/Moxiang/ue_import/select_scene97/%s_anim.gltf" % stem,
            "gltf_sha256": hashlib.sha256(encoded).hexdigest(),
            "gltf_bytes": len(encoded),
            "stats": {key: stats[key] for key in (
                "joints", "bones", "object_joints", "rigid_pieces", "skinned_pieces",
                "animated_joints", "channels", "frames", "fps", "duration_s",
                "frame0_max_error", "vertices", "triangles", "primitives", "materials")},
            "channels": channel_rows(gltf),
            "bind_vs_static_exporter": [round(value, 9) for value in bind_exporter],
            "bind_vs_landed_static": bind_landed,
            "skin_bind_max_error": round(skin_error, 9),
            "inverse_bind_matrices": "glTF 2.0 column-major; transposed from prepare_103_prop_anim.build_model's row-vector storage (LXJ-532 fix)",
        }
    layout = {
        "schema": 1,
        "note": "generated by Tools/prepare_select_scene97_anim.py from fixed client .mod/.anm "
                "(prepare_103_prop_anim.build_model, LXJ-507 pipeline); do not hand edit",
        "source": {"sha256": dict(SOURCE_HASHES)},
        "static_layout": {"file": "Assets/Map/scene97/97_objects_layout.json",
                          "sha256": static_layout_sha},
        "models": model_rows,
        "animated_placements": placements["animated"],
        "static_placements": placements["static"],
        "placement_counts": counts,
    }
    return layout, gltf_files


def summary(layout):
    models = layout["models"]
    star = models["star_001"]
    titan = models["97_titan_mang"]
    return ("2 models: star_001 %dv/%dtri %dch %df %.4fs, 97_titan_mang %dv/%dtri %dch %df %.4fs; "
            "%d animated placements" % (
                star["stats"]["vertices"], star["stats"]["triangles"], star["stats"]["channels"],
                star["stats"]["frames"], star["stats"]["duration_s"],
                titan["stats"]["vertices"], titan["stats"]["triangles"], titan["stats"]["channels"],
                titan["stats"]["frames"], titan["stats"]["duration_s"],
                len(layout["animated_placements"])))


def main(argv):
    check_only = "--check" in argv
    layout, gltf_files = build()
    layout_text = pretty(layout)
    expected_files = [(os.path.join(GLTF_DIR, "%s_anim.gltf" % stem), data)
                      for stem, data in gltf_files.items()]
    expected_files.append((LAYOUT_OUT, layout_text.encode("utf-8")))
    if check_only:
        problems = []
        for path, expected in expected_files:
            if not os.path.exists(path):
                problems.append("missing %s" % path)
            elif open(path, "rb").read() != expected:
                problems.append("differs from recomputation: %s" % path)
        if problems:
            for item in problems:
                print("  PROBLEM: %s" % item)
            print("SELECT_SCENE97_ANIM_PREPARE: FAIL (%s)" % summary(layout))
            return 1
        print("SELECT_SCENE97_ANIM_PREPARE: PASS (%s; bind geometry == static)" % summary(layout))
        return 0
    os.makedirs(GLTF_DIR, exist_ok=True)
    for path, data in expected_files:
        with open(path, "wb") as handle:
            handle.write(data)
    for stem in MODELS:
        row = layout["models"][stem]
        stats = row["stats"]
        print("  %-14s gltf=%s bytes=%d joints=%d bones=%d objects=%d animated=%d ch=%d "
              "frames=%d %.4fs verts=%d tris=%d prims=%d bind=%s" % (
                  stem, os.path.basename(row["gltf"]), row["gltf_bytes"], stats["joints"],
                  stats["bones"], stats["object_joints"], stats["animated_joints"],
                  stats["channels"], stats["frames"], stats["duration_s"], stats["vertices"],
                  stats["triangles"], stats["primitives"], row["bind_vs_landed_static"]))
    print("  animated placements=%d static=%d" % (
        len(layout["animated_placements"]), len(layout["static_placements"])))
    print("SELECT_SCENE97_ANIM_PREPARE: WROTE (%s)" % summary(layout))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
