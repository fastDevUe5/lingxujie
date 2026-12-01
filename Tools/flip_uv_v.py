"""Flip the V coordinate of one part's UVs in place.

Why a standalone tool: the face plate is the only part that samples its texture upside down (measured
2026-12-01). Its eye band vertices carry v = 0.86-0.87, while the eye in m_face01.png sits near v = 0.12;
flipping v puts them back on the eye. The body, hair, hands and shoes are correct as exported, so this is
per part, not a global convention change.

Usage:
  py Tools/flip_uv_v.py <gltf> <part prefix> [--dry-run]

The tool prints the v range before and after for the matching primitives, so the change is measurable.
"""

import json
import os
import struct
import sys

TYPE_COUNT = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def load(path):
    data = json.load(open(path, encoding="utf-8"))
    buffer_path = os.path.join(os.path.dirname(os.path.abspath(path)), data["buffers"][0]["uri"])
    return data, bytearray(open(buffer_path, "rb").read()), buffer_path


def accessor_start(data, buffer, index):
    accessor = data["accessors"][index]
    view = data["bufferViews"][accessor["bufferView"]]
    return view.get("byteOffset", 0) + accessor.get("byteOffset", 0), accessor


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    path, prefix = argv[1], argv[2]
    dry = "--dry-run" in argv
    data, buffer, buffer_path = load(path)

    touched = 0
    for mesh in data["meshes"]:
        for prim in mesh["primitives"]:
            name = data["materials"][prim["material"]]["name"]
            if not name.startswith(prefix):
                continue
            start, accessor = accessor_start(data, buffer, prim["attributes"]["TEXCOORD_0"])
            count = accessor["count"]
            values = list(struct.unpack_from("<" + "f" * (count * 2), buffer, start))
            before = (min(values[1::2]), max(values[1::2]))
            for i in range(count):
                values[i * 2 + 1] = 1.0 - values[i * 2 + 1]
            after = (min(values[1::2]), max(values[1::2]))
            if not dry:
                struct.pack_into("<" + "f" * len(values), buffer, start, *values)
            print("%-18s v %.3f..%.3f -> %.3f..%.3f" % (name, before[0], before[1], after[0], after[1]))
            touched += 1

    if not touched:
        print("no primitive matches %r" % prefix)
        return 1
    if not dry:
        open(buffer_path, "wb").write(buffer)
        json.dump(data, open(path, "w", encoding="utf-8"), indent=1)
        print("wrote %s and %s" % (path, buffer_path))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
