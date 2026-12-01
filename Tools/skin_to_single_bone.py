"""Turn a static glTF into a one-bone skinned glTF, so it can be a SkeletalMesh on its own bone.

Why: the client draws the face as its own object under the head bone matrix (GXObject::PostAttach stores
that matrix and computes no offset), which means the face vertices are authored in head-bone local space.
In UE a StaticMesh cannot be attached to a SkeletalMeshComponent (the engine refuses it, measured
2026-12-01), but a SkeletalMesh can be attached to a bone. A mesh with a single identity bone renders its
own vertices unchanged, and attaching that component to "Bip01 Head" applies exactly the bone matrix the
client applies.

Usage:
  py Tools/skin_to_single_bone.py <in.gltf> <out.gltf> [--bone root]
"""

import json
import os
import struct
import sys

TYPE_COUNT = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    src, dst = argv[1], argv[2]
    bone = "root"
    if "--bone" in argv:
        bone = argv[argv.index("--bone") + 1]

    data = json.load(open(src, encoding="utf-8"))
    src_bin = os.path.join(os.path.dirname(os.path.abspath(src)), data["buffers"][0]["uri"])
    blob = bytearray(open(src_bin, "rb").read())

    # One joint node at the origin; its parent is a new armature-like node so the skin has a skeleton root.
    nodes = data.setdefault("nodes", [])
    scene_root = nodes[0]
    bone_index = len(nodes)
    nodes.append({"name": bone})
    skin_index = len(data.setdefault("skins", []))
    ibm_values = [1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 1.0]

    def add_view(payload, target=None):
        while len(blob) % 4:
            blob.append(0)
        view = {"buffer": 0, "byteOffset": len(blob), "byteLength": len(payload)}
        if target:
            view["target"] = target
        data.setdefault("bufferViews", []).append(view)
        blob.extend(payload)
        return len(data["bufferViews"]) - 1

    def add_accessor(view, count, kind, component=5126, minmax=None):
        accessor = {"bufferView": view, "componentType": component, "count": count, "type": kind}
        if minmax:
            accessor["min"], accessor["max"] = minmax
        data.setdefault("accessors", []).append(accessor)
        return len(data["accessors"]) - 1

    ibm_view = add_view(struct.pack("<16f", *ibm_values))
    ibm_accessor = add_accessor(ibm_view, 1, "MAT4")

    for mesh in data["meshes"]:
        for prim in mesh["primitives"]:
            count = data["accessors"][prim["attributes"]["POSITION"]]["count"]
            joints_view = add_view(struct.pack("<4H", 0, 0, 0, 0) * count)
            weights_view = add_view(struct.pack("<4f", 1.0, 0.0, 0.0, 0.0) * count)
            prim["attributes"]["JOINTS_0"] = add_accessor(joints_view, count, "VEC4", 5123)
            prim["attributes"]["WEIGHTS_0"] = add_accessor(weights_view, count, "VEC4")
        mesh["primitives"] = mesh["primitives"]
        for node in nodes:
            if node.get("mesh") == data["meshes"].index(mesh):
                node["skin"] = skin_index

    data["skins"].append({"joints": [bone_index], "inverseBindMatrices": ibm_accessor, "skeleton": bone_index})
    data["buffers"][0]["byteLength"] = len(blob)

    bin_path = os.path.splitext(dst)[0] + ".bin"
    open(bin_path, "wb").write(blob)
    data["buffers"][0]["uri"] = os.path.basename(bin_path)
    json.dump(data, open(dst, "w", encoding="utf-8"), indent=1)
    print("wrote %s + %s (1 joint '%s', %d primitives skinned)" % (
        dst, os.path.basename(bin_path), bone, len(data["meshes"][0]["primitives"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
