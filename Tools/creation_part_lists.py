"""Derive the character-creation preview part tables from the fixed client's own lists.

The creation screen shows a fixed set of parts per sex. The fixed client declares them in
woman.chx / man.chx (the five base parts), HairList_M/W and FaceList_M/W (the 8 hairstyles and 8
faces, in the option order), and the default cloth/boot come from the creation table's options
through ItemList.col32 -> ModList_M/W (the same rule as Tools/character_inventory.py). The option's
dwData is the item id the client wears (LXJ-780: 24250 衡山云雾衣 / 28250 衡山云雾靴), see
resolve_option_item(). The ModList name is kept verbatim, including a `_lodN` suffix: for 24250 it is
`23250_lod2.mod` whose main mesh `M_Kinrin` (1100 v / 1012 tris, texture m_kinrin.tif, red-gold armor)
is the creation preview outfit of the 2026 reference 07/08 - the bare `23250.mod` is an older robe
(sm_dress01) and `mod_inspect.report` only shows the first mesh block (the 68-tri proxy m_kirin2).
The base mesh is [dress, hand, shoes] because the client replaces the Body and Foot parts with the
worn dress/shoes; centre_part (the body) keeps the shared pivot.

    py Tools/creation_part_lists.py --write   # write Assets/UI/character_creation_parts.json
    py Tools/creation_part_lists.py --check   # regenerate and compare; verify every .mod exists

The `.bin` list files are not plain text. HairList/FaceList use the fixed client's "simple" record
shape (three u32 header fields, crc byte, per-byte/per-record rolling subtraction) and ItemList /
ModList use its AES-256-ECB record shape with the empty zero-padded key; both are CRC-checked here
with the algorithm recovered in the research area (.scratch/decode_known.py). A CRC failure stops
the run; the tables are never guessed from file names.
"""

import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDY = r"C:\Users\tk\Desktop\moxiang-study"
CLIENT = os.path.join(STUDY, "client", "Resource", "Client")
ITEMLIST = os.path.join(STUDY, "client", "Resource", "ItemList.bin")
CHARACTER = os.path.join(STUDY, "extracted", "Character")
CREATION_TABLE = os.path.join(PROJECT, "Assets", "UI", "char_make_options.json")
OUT = os.path.join(PROJECT, "Assets", "UI", "character_creation_parts.json")
OPENSSL = r"C:\Program Files\Git\usr\bin\openssl.exe"

SIMPLE_BASE = 20040308
AES_BASE = 20230131

LIBRARY_SPECS = (
    # sex, chx, hair list, face list, modlist, dest, base_stem, rig rule
    ("male", "man.chx", "HairList_M.bin", "FaceList_M.bin", "ModList_M.bin",
     "/Game/Moxiang/Skeletal/CreationParts", "creation_base", "body"),
    ("female", "woman.chx", "HairList_W.bin", "FaceList_W.bin", "ModList_W.bin",
     "/Game/Moxiang/Skeletal/CreationPartsW", "creation_base_w", "hair-first"),
)

INPUT_FILES = (
    "client/Resource/Client/HairList_M.bin",
    "client/Resource/Client/HairList_W.bin",
    "client/Resource/Client/FaceList_M.bin",
    "client/Resource/Client/FaceList_W.bin",
    "client/Resource/Client/ModList_M.bin",
    "client/Resource/Client/ModList_W.bin",
    "client/Resource/ItemList.bin",
    "extracted/Character/man.chx",
    "extracted/Character/woman.chx",
)


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def decode_bin(data, path):
    """Decode one fixed-client resource record; raise on an unknown shape or CRC mismatch."""
    v, t, s = struct.unpack_from("<3I", data, 0)
    base = v - t - s
    if base == SIMPLE_BASE:
        if len(data) != 14 + s:
            raise ValueError("%s: simple total %d != %d" % (path, len(data), 14 + s))
        crc1 = data[12]
        enc = bytearray(data[13:13 + s])
        crc2 = data[13 + s]
        if crc1 != crc2:
            raise ValueError("%s: simple crc bytes differ" % path)
        crc = t & 0xFF
        for i in range(s):
            crc = (crc + enc[i]) & 0xFF
            b = (enc[i] - (i & 0xFF)) & 0xFF
            if i % t == 0:
                b = (b - t) & 0xFF
            enc[i] = b
        if crc != crc1:
            raise ValueError("%s: simple crcsum mismatch" % path)
        return bytes(enc)
    if base == AES_BASE:
        padded = len(data) - 14
        if padded % 16 or padded < ((s + 15) // 16) * 16:
            raise ValueError("%s: bad AES shape padded=%d size=%d" % (path, padded, s))
        crc1 = data[12]
        enc = data[13:13 + padded]
        crc2 = data[13 + padded]
        key = b"".ljust(32, b"\0")
        if not os.path.exists(OPENSSL):
            raise FileNotFoundError("openssl not found: %s" % OPENSSL)
        with tempfile.TemporaryDirectory() as td:
            inp = os.path.join(td, "in")
            out = os.path.join(td, "out")
            open(inp, "wb").write(enc)
            subprocess.run([OPENSSL, "enc", "-d", "-aes-256-ecb", "-nopad", "-K", key.hex(),
                            "-in", inp, "-out", out], check=True, capture_output=True)
            dec = open(out, "rb").read()
        crc = t & 0xFF
        for b in dec:
            crc = (crc + b) & 0xFF
        if crc1 != crc2 or crc != crc1:
            raise ValueError("%s: AES crc mismatch (%d/%d/%d)" % (path, crc1, crc2, crc))
        return dec[:s]
    raise ValueError("%s: unknown record base %d" % (path, base))


def decode_lines(path):
    text = decode_bin(open(path, "rb").read(), path).decode("cp949", errors="replace")
    return [line.strip() for line in text.splitlines() if line.strip()]


def read_part_list(name):
    lines = decode_lines(os.path.join(CLIENT, name))
    count = int(lines[0])
    entries = lines[1:1 + count]
    if len(entries) != count:
        raise ValueError("%s declares %d entries but has %d" % (name, count, len(entries)))
    stems = []
    for entry in entries:
        low = entry.lower()
        if not low.endswith(".mod"):
            raise ValueError("%s: %r is not a .mod" % (name, entry))
        stems.append(low[:-4])
    return stems


def read_modlist(name):
    lines = decode_lines(os.path.join(CLIENT, name))
    count = int(lines[1])
    entries = lines[2:2 + count]
    if len(entries) != count:
        raise ValueError("%s declares %d entries but has %d" % (name, count, len(entries)))
    return entries


def read_items():
    """ItemList rows: item id -> (GBK name, Part3DType col30, col32).

    The table's name column is GBK (the other columns are plain numbers), so the raw payload is split
    here instead of going through decode_lines(), which decodes the whole file as cp949 and turns the
    names into mojibake.
    """
    raw = decode_bin(open(ITEMLIST, "rb").read(), ITEMLIST)
    items = {}
    for line in raw.split(b"\n"):
        fields = line.split(b"\t")
        if len(fields) < 33 or not fields[0].strip().isdigit():
            continue
        try:
            item = int(fields[0].strip())
            part_type = int(fields[30])
            col32 = int(fields[32])
        except ValueError:
            continue
        name = fields[1].decode("gbk", errors="replace").strip()
        items[item] = (name, part_type, col32)
    return items


def read_item_col32(item_ids):
    items = read_items()
    result = {}
    for item in item_ids:
        if item in items:
            result[item] = items[item][2]
    missing = sorted(item_ids - set(result))
    if missing:
        raise ValueError("ItemList has no row for %s" % missing)
    return result


def resolve_option_item(items, option, expected_type):
    """CharMake option -> ItemList item id: the option's dwData (value) is the worn item id.

    LXJ-780: the clothing/boot rows are commented out (@) in the original CharMakeNewDlg script, so
    the label is only display text and may be stale, while the value is the item the client wears.
    The 2026 baseline reference 07/08 shows the creation preview in the red-gold KINRIN armor set,
    which is exactly what dwData resolves to: cloth 24250 衡山云雾衣 -> ModList_M[152] 23250_lod2.mod
    (main mesh M_Kinrin, texture m_kinrin.tif) and boot 28250 衡山云雾靴 -> ModList_M[210] 27250.mod
    (M_kirin_s, m_kinrin_s.tif). The earlier label-first rule (LXJ-511, item 23000 轻罗衣 / 27000
    土布鞋, blue robe) came from a gameplay screenshot of another character, not the creation screen.
    The value must name an item of the expected Part3DType; the label-only fallback is kept for a
    table whose dwData is empty.
    """
    label = option["label"].strip()
    value = int(option["value"])
    row = items.get(value)
    if row and row[1] == expected_type:
        if row[0] != label:
            print("  %s: CharMake dwData %d is %r (label names a different item) -> using dwData"
                  % (label, value, row[0]))
        return value
    matches = sorted(item for item, (name, part_type, _) in items.items()
                     if name == label and part_type == expected_type)
    if len(matches) != 1:
        raise ValueError("option %r (dwData %d = %r) is not a Part3DType %d item and no single "
                         "item is named %r: %s"
                         % (label, value, row, expected_type, label, matches))
    print("  %s: CharMake dwData %d is %r; label names item %d -> using %d"
          % (label, value, row[0] if row else "missing", matches[0], matches[0]))
    return matches[0]


def read_chx(name):
    data = open(os.path.join(CHARACTER, name), "rb").read()
    stems = []
    for match in re.finditer(rb"([A-Za-z0-9_]+\.mod)", data, re.IGNORECASE):
        stem = match.group(1).decode("ascii").lower()[:-4]
        if stem not in stems:
            stems.append(stem)
    if len(stems) != 5:
        raise ValueError("%s declares %d .mod token(s), expected 5: %s" % (name, len(stems), stems))
    return stems


def directory_index(folder):
    return {name.lower(): name for name in os.listdir(folder)}


def build_libraries():
    creation = json.load(open(CREATION_TABLE, encoding="utf-8"))
    groups = {group["key"]: group for group in creation["groups"]}
    items = read_items()
    cloth_item = resolve_option_item(items, groups["cloth"]["options"][0], 2)
    boot_item = resolve_option_item(items, groups["boot"]["options"][0], 3)
    item_col32 = read_item_col32({cloth_item, boot_item})

    present = directory_index(CHARACTER)
    used = {}
    libraries = {}
    for sex, chx, hair_file, face_file, modlist_file, dest, base_stem, rig_rule in LIBRARY_SPECS:
        parts = read_chx(chx)
        hair = read_part_list(hair_file)
        face = read_part_list(face_file)
        if len(hair) != 8 or len(face) != 8:
            raise ValueError("%s: expected 8 hair and 8 face, got %d/%d" % (sex, len(hair), len(face)))
        chx_hair = next((tip for tip in parts if "hair" in tip), None)
        chx_face = next((tip for tip in parts if "face" in tip), None)
        if chx_hair != hair[0] or chx_face != face[0]:
            raise ValueError("%s: chx starts %s/%s but lists start %s/%s"
                             % (sex, chx_hair, chx_face, hair[0], face[0]))
        base_parts = [tip for tip in parts if "hair" not in tip and "face" not in tip]
        if len(base_parts) != 3:
            raise ValueError("%s: expected body/hand/shoes in chx, got %s" % (sex, base_parts))
        body_part, hand_part, foot_part = base_parts
        modlist = read_modlist(modlist_file)

        def model_for(item):
            index = item_col32[item]
            if index < 0 or index >= len(modlist):
                raise ValueError("%s index %d outside ModList %d" % (item, index, len(modlist)))
            raw = modlist[index].lower()
            if not raw.endswith(".mod"):
                raise ValueError("%s -> %r is not a .mod" % (item, modlist[index]))
            # LXJ-780: keep the ModList name verbatim (no `_lodN` stripping). 24250 -> 23250_lod2.mod
            # is the armor (M_Kinrin); its bare 23250.mod is a different, older robe (sm_dress01).
            if present.get(raw) is None:
                raise ValueError("%s -> %s is not among the extracted Character mods" % (item, raw))
            return raw[:-4]

        # LXJ-511: the client wears the dress/shoes by REPLACING the Body and Foot parts
        # (AppearanceManager::SetCharacterWearedAppearance: ChangePart(PartType>2?PartType:PartType-1)
        # for Part3DType 2 dress / 3 shoes). Keeping the nude body and bare-foot parts under the
        # clothes made body skin poke through the robe. The shared centre still comes from the body
        # part (centre_part) so the existing hair/face follower parts stay aligned on their rigs.
        base_parts = [model_for(cloth_item), hand_part, model_for(boot_item)]
        rig = body_part if rig_rule == "body" else hair[0]
        base_rig = None if rig_rule == "body" else hair[0]
        lib = {
            "dest": dest,
            "base_stem": base_stem,
            "base_parts": base_parts,
            "centre_part": body_part,
            "rig": rig,
            "base_rig": base_rig,
            "hair": hair,
            "face": face,
        }
        for stem in [base_stem] + base_parts + [body_part, foot_part, rig] + hair + face:
            if stem == base_stem:
                continue
            filename = present.get(stem.lower() + ".mod")
            if filename is None:
                raise ValueError("%s: missing source %s.mod in %s" % (sex, stem, CHARACTER))
            used[stem] = filename
        libraries[sex] = lib
    return libraries, sorted(set(used.values()))


def build_manifest():
    libraries, used = build_libraries()
    inputs = {}
    for rel in INPUT_FILES:
        inputs[rel] = sha256(os.path.join(STUDY, rel))
    inputs["Assets/UI/char_make_options.json"] = sha256(CREATION_TABLE)
    note = ("generated by Tools/creation_part_lists.py from the fixed client's man.chx/woman.chx, "
            "HairList/FaceList_M/W, ItemList and ModList_M/W; do not hand edit")
    return {"note": note, "inputs": inputs, "libraries": libraries}, used


def ascii_json(data):
    return json.dumps(data, ensure_ascii=True, indent=1) + "\n"


def main(argv):
    manifest, used = build_manifest()
    if "--write" in argv:
        with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(ascii_json(manifest))
        print("wrote %s" % OUT)
    elif "--check" in argv:
        if not os.path.exists(OUT):
            print("missing %s; run --write" % OUT)
            return 1
        existing = json.load(open(OUT, encoding="utf-8"))
        if ascii_json(existing) != ascii_json(manifest):
            print("CREATION_PART_LISTS: FAIL (manifest differs from the fixed client lists)")
            return 1
    else:
        print(__doc__)
        return 2

    for sex, lib in manifest["libraries"].items():
        print("%-6s base=%s centre=%s rig=%s base_rig=%s" % (
            sex, ",".join(lib["base_parts"]), lib.get("centre_part"), lib["rig"], lib["base_rig"]))
        print("       hair=%s" % ",".join(lib["hair"]))
        print("       face=%s" % ",".join(lib["face"]))
    print("CREATION_PART_LISTS: PASS (%d .mod source(s), both libraries)" % len(used))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
