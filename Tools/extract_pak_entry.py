"""Pull one named entry out of a client .pak, locating the payload by the entry's own name string.

The offset in pak_entries_exact.csv points at the entry record, which is a short header followed by
the file name and then the payload - not at the payload itself. So the slice is read from the record,
the ASCII name is located inside it, and the payload starts after the name's terminator. The result
is validated by walking the .mod container to its end: a wrong start leaves a non-zero tail.

Written for the player's default garment: item 24250 -> ModList_M[152] = 23250_lod2.mod -> base mesh
23250.mod, which the original extraction never pulled out of Character.pak.

    python Saved/scratch/extract_pak_entry.py Character.pak 23250.mod <out dir>
"""

import csv
import os
import struct
import sys
import zlib

STUDY = r"C:\Users\tk\Desktop\moxiang-study"
TABLE = os.path.join(STUDY, "tables", "pak_entries_exact.csv")
PAKS = os.path.join(STUDY, "client_paks")

MESH_MARKER = 0xF4000000
BONE_MARKER = 0xF5000000
MATERIAL_MARKER = 0x00F00000


def find(pak, name):
    with open(TABLE, encoding="utf-8-sig", errors="replace") as handle:
        for row in csv.reader(handle):
            if len(row) < 7 or row[0] != pak:
                continue
            if row[2].lower() == name.lower():
                return {"index": int(row[1]), "name": row[2],
                        "total_size": int(row[4]), "real_size": int(row[5]),
                        "offset": int(row[6])}
    return None


def mod_walk(data, start=0):
    """Return (blocks, end_offset) for a .mod container, or None when the header makes no sense.

    Only the version and the object count are checked here. Requiring materials + meshes + bones to
    add up to the total rejected a garment whose header reads (1, 82, 4, 1, 0, 0, 81), so the block
    walk - which must land within a few bytes of the end - is the real test.
    """
    if len(data) - start < 28:
        return None
    version, total, materials, meshes, _a, _b, bones = struct.unpack_from("<7I", data, start)
    if not (0 < version < 100 and 0 < total < 20000):
        return None
    offset = start + 28
    blocks = 0
    while offset + 12 <= len(data):
        marker = struct.unpack_from("<I", data, offset)[0]
        size = struct.unpack_from("<I", data, offset + 4)[0]
        if size <= 0 or offset + 8 + size > len(data) + 4:
            break
        if marker not in (MESH_MARKER, BONE_MARKER, MATERIAL_MARKER):
            break
        offset = offset + 8 + size
        blocks += 1
    return blocks, offset


def main(argv):
    if len(argv) < 4:
        print("usage: extract_pak_entry.py <pak> <entry name> <out dir>")
        return 1
    pak, name, out_dir = argv[1], argv[2], argv[3]
    entry = find(pak, name)
    if entry is None:
        print("entry %r not found in %s" % (name, TABLE))
        return 1
    print("entry: %s (#%d) offset=%d stored=%d real=%d"
          % (entry["name"], entry["index"], entry["offset"],
             entry["total_size"], entry["real_size"]))

    with open(os.path.join(PAKS, pak), "rb") as handle:
        handle.seek(entry["offset"])
        record = handle.read(entry["total_size"])
    print("read %d bytes of the record" % len(record))

    # Where does the payload start? Right after the entry's own name, when the name is present.
    needle = entry["name"].encode("ascii")
    position = record.find(needle)
    if 0 <= position < 128:
        start = position + len(needle) + 1
        print("name found at +%d; payload starts at +%d" % (position, start))
    else:
        start = 0
        print("no name inside the record; trying the slice from its first byte")

    candidates = [start, 0]
    payload = None
    for candidate in candidates:
        body = record[candidate:]
        walk = mod_walk(body)
        if walk is None:
            continue
        blocks, end = walk
        tail = len(body) - end
        print("  candidate +%d: %d blocks, ends at %d of %d (tail %d)"
              % (candidate, blocks, end, len(body), tail))
        if tail <= 3:
            payload = body[:end]
            print("  accepted candidate +%d" % candidate)
            break
        if payload is None:
            payload = body  # keep the first parseable one if none is exact

    if payload is None:
        print("no candidate parsed as a .mod; trying zlib on the raw record")
        try:
            payload = zlib.decompress(record)
        except zlib.error as error:
            print("  zlib failed: %s" % error)
            return 1

    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, entry["name"])
    with open(target, "wb") as handle:
        handle.write(payload)
    print("wrote %s (%d bytes)" % (target, len(payload)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
