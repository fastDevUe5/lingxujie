"""Inspect one client .mod without Unreal.

Answers the questions that guessing kept getting wrong: how many material blocks and which
textures they use, how many bones/vertices/triangles there are, whether the influence records use
the usual 44-byte stride or a smaller one, and whether the stored normals are zero or point inward.

    py Tools/mod_inspect.py C:\\Users\\tk\\Desktop\\moxiang-study\\resources\\mod\\m_shoes01.mod
    py Tools/mod_inspect.py <mod> --json Saved\\mods\\m_shoes01.json

Pure stdlib; the parsing itself lives in Tools/export_mod_anim_gltf.py, this is the report layer.
"""

import argparse
import json
import math
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_mod_anim_gltf as mod  # noqa: E402

MATERIAL_MARKER = 0x00F00000
BONE_MARKER = 0xF5000000
MESH_MARKER = 0xF4000000


def material_blocks(path):
    data = open(path, "rb").read()
    offset = 28
    blocks = []
    while offset + 8 <= len(data):
        marker, size = struct.unpack_from("<II", data, offset)
        payload = offset + 8
        if payload + size > len(data):
            break
        if marker == MATERIAL_MARKER:
            def text(at):
                raw = data[payload + at:payload + at + 32]
                return raw.split(b"\x00")[0].decode("ascii", "ignore").strip()
            blocks.append({
                "texture": text(0x9C),
                "second_texture": text(0x31C),
                "name": text(0x50C),
                "colour": struct.unpack_from("<I", data, payload + 0x04)[0],
            })
        offset = payload + size
    return blocks


def normal_report(positions, triangles, normals):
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
        length = math.sqrt(nx * nx + ny * ny + nz * nz)
        if length < 1e-6:
            continue
        mx = (normals[a][0] + normals[b][0] + normals[c][0]) / 3.0
        my = (normals[a][1] + normals[b][1] + normals[c][1]) / 3.0
        mz = (normals[a][2] + normals[b][2] + normals[c][2]) / 3.0
        total += 1
        if mx * nx + my * ny + mz * nz < 0:
            inward += 1
    return {"zero": zero, "inward": inward, "triangles": total,
            "inward_ratio": round(inward / total, 3) if total else 0.0}


def find_mesh_payload(data):
    offset = 28
    while offset + 8 <= len(data):
        marker, size = struct.unpack_from("<II", data, offset)
        payload = offset + 8
        if payload + size > len(data):
            break
        if marker == MESH_MARKER:
            return payload
        offset = payload + size
    return None


def report(path):
    objects = mod.parse_mod(path)
    bones = [o for o in objects if o.get("marker") == BONE_MARKER]
    meshes = [o for o in objects if o.get("marker") == MESH_MARKER]
    mesh = meshes[0] if meshes else None
    result = {
        "path": path,
        "materials": material_blocks(path),
        "bones": len(bones),
        "bone_names_missing_mesh": [],
        "vertex_num": mesh["vertex_num"] if mesh else 0,
        "triangles": len(mesh["triangles"]) if mesh else 0,
        "groups": len(mesh["groups"]) if mesh else 0,
        "mesh_flag": hex(mesh["mesh_flag"]) if mesh else None,
        "influence_starts": len(mesh["influence_starts"]) if mesh else 0,
        "influence_records": len(mesh["bone_records"]) if mesh else 0,
    }
    if mesh:
        result["bounds"] = {
            "min": [round(min(p[i] for p in mesh["positions"]), 2) for i in range(3)],
            "max": [round(max(p[i] for p in mesh["positions"]), 2) for i in range(3)],
        }
        result["normals"] = normal_report(mesh["positions"], mesh["triangles"], mesh["normals"])
        # Which stride the exporter actually chose: recover it from the first record pair and the
        # number of records, then report whether every pair is plausible.
        bone_count = max(len(bones), 1)
        best = {"stride": None, "valid": -1}
        data = open(path, "rb").read()
        payload = find_mesh_payload(data)
        if payload is not None:
            cursor = payload + 324
            header = struct.unpack_from("<9I", data, cursor)
            vertex_num, tex_v, ext_v, group_num = header[1], header[4], header[3], header[6]
            cursor += 48 + 12 * vertex_num + 8 * tex_v + 4 * ext_v
            for _ in range(group_num):
                group = struct.unpack_from("<7I", data, cursor)
                cursor += 28 + group[2] * 6 + 8 * group[5] + 8 * group[6]
            phy_verts, phy_bones = struct.unpack_from("<2I", data, cursor)[:2]
            cursor += 12 + 5 * phy_verts
            for stride in (44, 32, 16, 8):
                valid = 0
                for index in range(max(phy_bones, phy_verts)):
                    offset = cursor + index * stride
                    if offset + 8 > len(data):
                        break
                    bone, weight = struct.unpack_from("<If", data, offset)
                    if 0 <= bone < bone_count and 0.0 <= weight <= 1.0:
                        valid += 1
                if valid > best["valid"]:
                    best = {"stride": stride, "valid": valid}
            result["record_stride"] = best
    result["verdict"] = verdict(result)
    return result


def verdict(result):
    problems = []
    if not result["vertex_num"]:
        problems.append("no mesh")
    if result["normals"]["zero"]:
        problems.append("%d zero normals" % result["normals"]["zero"])
    if result["normals"]["inward_ratio"] > 0.2:
        problems.append("%.0f%% inward normals" % (result["normals"]["inward_ratio"] * 100))
    if result.get("record_stride", {}).get("stride") not in (None, 44):
        problems.append("influence stride %s (not 44)" % result["record_stride"]["stride"])
    if not result["materials"]:
        problems.append("no material blocks")
    return "OK" if not problems else "CHECK: " + "; ".join(problems)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mod")
    parser.add_argument("--json")
    args = parser.parse_args(argv[1:])
    result = report(args.mod)
    print("mod       : %s" % result["path"])
    print("bones     : %d" % result["bones"])
    print("mesh      : %d verts, %d tris, %d groups, flag %s" % (
        result["vertex_num"], result["triangles"], result["groups"], result["mesh_flag"]))
    print("bounds    : %s .. %s" % (result["bounds"]["min"], result["bounds"]["max"]))
    print("normals   : zero=%d inward=%d/%d (%.0f%%)" % (
        result["normals"]["zero"], result["normals"]["inward"],
        result["normals"]["triangles"], result["normals"]["inward_ratio"] * 100))
    print("influence : starts=%d records=%d stride=%s valid=%s" % (
        result["influence_starts"], result["influence_records"],
        result["record_stride"]["stride"], result["record_stride"]["valid"]))
    for index, block in enumerate(result["materials"]):
        print("material %d: %-24s colour=%08X" % (index, block["texture"], block["colour"]))
    print("RESULT: %s" % result["verdict"])
    if args.json:
        directory = os.path.dirname(args.json)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(result, handle, indent=2)
        print("wrote %s" % args.json)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
