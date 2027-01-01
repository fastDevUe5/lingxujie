"""Extract the character source files from the current CN2025 pak into the project.

The research checkout is gone (owner deleted it on 2026-12-08, no backup, and its decoded
Resource/Client lists cannot be recovered). Everything the character pipeline actually reads is
still inside the installer's Character.pak, so this tool copies that subset into the project store
`Assets/Moxiang/client_sources/<kind>/` that Tools/lxj_sources.py already prefers after the legacy
checkout.

Two passes:
  1. the .mod files that make up the player and the creation-part library, plus stand clips;
  2. every texture those .mod files name in their material blocks (the source is authoritative, so
     no texture name is guessed), looked up as .dds/.tif/.tga/.bmp/.png.

    py Tools/extract_character_sources.py                 # extract into the store
    py Tools/extract_character_sources.py --check         # only report what is present
    py Tools/extract_character_sources.py --pak <path>    # override the pak
    py Tools/extract_character_sources.py --out <dir>     # override the store

Idempotent: an entry is rewritten only when its bytes differ. Duplicate pak entries with different
payloads are reported as conflicts instead of being silently picked.
"""

import argparse
import fnmatch
import hashlib
import json
import os
import struct
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT, "Tools"))
from extract_pak_entry import mod_walk  # noqa: E402

PACK_HEADER = 92
ENTRY_HEADER = 32

# LXJ-515: the creation preview's stance clips come from the character's own motion list
# (man.chx / woman.chx slot 1 = stand_default, slots 4..9 = eMotion_Battle_Gum_Standard + 0..5 =
# 剑/拳/刀/枪/弓/暗器). LXJ-516: slots 2..3 are the default walk/run (m002/m003; the male world
# player uses them). LXJ-587: the same woman.chx slots 2/3 and 282 (W_gum_01.ANM) are needed for the
# female creation base's world clips; they live in Character.pak. Character.pak carries m001..m009,
# w001/w004..w009 (LXJ-515) and, as of LXJ-587, w002/w003/w_gum_01.
CHARACTER_MOTION_ANMS = [
    "m001.anm", "m002.anm", "m003.anm", "m004.anm", "m005.anm", "m006.anm", "m007.anm", "m008.anm", "m009.anm",
    "w001.anm", "w002.anm", "w003.anm", "w004.anm", "w005.anm", "w006.anm", "w007.anm", "w008.anm", "w009.anm",
    "w_gum_01.anm",
]

PACK_PATTERNS = [
    "m_body0*.mod", "m_hand*.mod", "m_shoes*.mod",
    "m_hair*.mod", "w_hair*.mod", "m_face*.mod", "w_face*.mod",
    "23250*.mod", "27250*.mod",
    # LXJ-780: the female creation preview wears the KINRIN set too: ModList_W[152] w23250_lod2.mod
    # (w_kirin.tif) and ModList_W[210] w27250.mod (w_kirin_s.tif). Their textures are extracted by
    # pass 2 because the store then resolves both the mods and the .tif variant (rows flipped).
    "w23250*.mod", "w27250*.mod",
    "stand_default.anm", "stand_gum.anm",
] + CHARACTER_MOTION_ANMS

TEXTURE_EXTENSIONS = ("dds", "tif", "tga", "bmp", "png")

MATERIAL_BLOCK_MARKER = 0x00F00000
MATERIAL_BLOCK_AT = 28
TEXTURE_NAME_AT = 0x9C
NAME_BYTES = 32


def newest_pak():
    root = os.path.join(PROJECT, "Saved", "CharacterExtraction")
    folders = sorted((path for path in os.listdir(root)
                      if os.path.isdir(os.path.join(root, path))), reverse=True)
    for folder in folders:
        candidate = os.path.join(root, folder, "client", "Character.pak")
        if os.path.isfile(candidate):
            return candidate
    raise SystemExit("no Character.pak under Saved/CharacterExtraction")


def walk_pak(path, patterns):
    """Return {pattern: [entries]} with the payload offset inside the record."""
    wanted = [pattern.lower() for pattern in patterns]
    matches = {pattern: [] for pattern in wanted}
    size = os.path.getsize(path)
    with open(path, "rb") as handle:
        version, declared = struct.unpack("<2I", handle.read(8))
        offset = PACK_HEADER
        seen = 0
        while offset + ENTRY_HEADER <= size and seen < declared:
            handle.seek(offset)
            header = handle.read(ENTRY_HEADER)
            total_size, real_size, name_len, data_offset = struct.unpack_from("<4I", header)
            if total_size < ENTRY_HEADER or name_len == 0 or offset + total_size > size:
                raise SystemExit("broken pak entry at %d (total=%d name=%d)" % (offset, total_size, name_len))
            record = handle.read(total_size - ENTRY_HEADER)
            name_raw = record[:name_len].split(b"\x00", 1)[0]
            name = name_raw.decode("gbk", "replace")
            key = name.lower()
            for pattern in wanted:
                if fnmatch.fnmatchcase(key, pattern):
                    name_at = record[:128].find(name_raw)
                    if name_at < 0:
                        raise SystemExit("entry name not near its record header: %r" % name)
                    payload_at = name_at + len(name_raw) + 1
                    payload = record[payload_at:]
                    matches[pattern].append({
                        "index": seen, "name": name, "offset": offset,
                        "payload_at": payload_at, "payload": payload,
                        "sha256": hashlib.sha256(payload).hexdigest(),
                    })
            offset += total_size
            seen += 1
    return matches, {"pak": os.path.abspath(path), "version": version,
                     "declared": declared, "walked": seen, "bytes": size}


def valid_mod(payload):
    walked = mod_walk(payload)
    return walked is not None and walked[1] == len(payload)


def texture_names_of(mod_payload):
    """Texture names in a .mod's material blocks (the same layout build_character.py reads)."""
    names = []
    offset = MATERIAL_BLOCK_AT
    while offset + 12 <= len(mod_payload):
        marker, size = struct.unpack_from("<II", mod_payload, offset)
        if size <= 0 or offset + 8 + size > len(mod_payload) + 4:
            break
        payload_at = offset + 8
        if marker == MATERIAL_BLOCK_MARKER and payload_at + TEXTURE_NAME_AT + NAME_BYTES <= len(mod_payload):
            raw = mod_payload[payload_at + TEXTURE_NAME_AT:payload_at + TEXTURE_NAME_AT + NAME_BYTES]
            name = raw.split(b"\x00")[0].decode("ascii", "ignore").strip()
            if name:
                names.append(name)
        offset = payload_at + size
    return names


def store_path(kind, name):
    _, extension = os.path.splitext(name.lower())
    # lxj_sources looks textures up per extension folder (dds/tif/tga/bmp/png) and mods/anms by kind.
    folder = extension.lstrip(".") if kind == "texture" else kind
    return os.path.join(PROJECT, "Assets", "Moxiang", "client_sources", folder, name.lower())


def write_entry(kind, name, payload):
    target = store_path(kind, name)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    if os.path.isfile(target):
        with open(target, "rb") as handle:
            if handle.read() == payload:
                return "unchanged"
    with open(target, "wb") as handle:
        handle.write(payload)
    return "written"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pak", default=None)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)

    pak = args.pak or newest_pak()
    print("pak: %s (%d bytes)" % (pak, os.path.getsize(pak)))

    matches, meta = walk_pak(pak, PACK_PATTERNS)
    # Deduplicate by entry NAME, not by pattern: one pattern matches several files (m_body01..05,
    # lod variants), and a name may also appear more than once inside the pak.
    by_name = {}
    for pattern in PACK_PATTERNS:
        for entry in matches[pattern.lower()]:
            by_name.setdefault(entry["name"].lower(), []).append(entry)

    mods = {}
    anims = {}
    conflicts = []
    for name, entries in sorted(by_name.items()):
        groups = {}
        for entry in entries:
            groups.setdefault(entry["sha256"], []).append(entry)
        if len(groups) > 1:
            conflicts.append({"name": name, "payloads": len(groups)})
            continue
        payload = entries[0]["payload"]
        stem, extension = os.path.splitext(name)
        if extension == ".mod":
            if not valid_mod(payload):
                conflicts.append({"name": name, "reason": "not a complete .mod container"})
                continue
            mods[entries[0]["name"]] = payload
        elif extension == ".anm":
            anims[entries[0]["name"]] = payload
    print("unique mods=%d anims=%d conflicts=%d" % (len(mods), len(anims), len(conflicts)))

    if args.check:
        missing = [name for name in mods if not os.path.isfile(store_path("mod", name))]
        print("mods in pak: %d; missing from store: %d" % (len(mods), len(missing)))
        for name in sorted(missing)[:20]:
            print("  MISSING " + name)
        print("RESULT: %s" % ("store complete" if not missing else "store incomplete"))
        return 0 if not missing else 1

    if args.out:
        global PROJECT
        PROJECT = args.out

    written = {"mod": 0, "anm": 0, "texture": 0}
    unchanged = 0
    for name, payload in mods.items():
        state = write_entry("mod", name, payload)
        written["mod"] += state == "written"
        unchanged += state == "unchanged"
    for name, payload in anims.items():
        state = write_entry("anm", name, payload)
        written["anm"] += state == "written"
        unchanged += state == "unchanged"
    print("mods=%d anm=%d texture_names=%d" % (len(mods), len(anims),
                                               sum(len(texture_names_of(p)) for p in mods.values())))

    # Pass 2: textures named by the extracted mods, exact names only.
    wanted_textures = set()
    for payload in mods.values():
        for name in texture_names_of(payload):
            wanted_textures.add(os.path.splitext(name)[0].lower())
    texture_patterns = sorted({stem + "." + extension
                               for stem in wanted_textures for extension in TEXTURE_EXTENSIONS})
    texture_matches, _ = walk_pak(pak, texture_patterns)
    by_texture_name = {}
    for entries in texture_matches.values():
        for entry in entries:
            by_texture_name.setdefault(entry["name"].lower(), []).append(entry)
    found = set()
    texture_conflicts = []
    for name, entries in sorted(by_texture_name.items()):
        groups = {}
        for entry in entries:
            groups.setdefault(entry["sha256"], []).append(entry)
        if len(groups) > 1:
            texture_conflicts.append({"name": name, "payloads": len(groups)})
            continue
        state = write_entry("texture", entries[0]["name"], entries[0]["payload"])
        written["texture"] += state == "written"
        unchanged += state == "unchanged"
        found.add(name)

    missing_textures = sorted(pattern for pattern in texture_patterns if pattern not in found)

    # stand clips live in Titan.pak, not Character.pak (NEXT-SESSION 439); the 2026-12-08 extraction
    # already unpacked them, so copy them into the store from there rather than scanning another pak.
    anm_source = os.path.join(os.path.dirname(os.path.dirname(pak)), "titan_sources")
    for name in ("stand_default.anm", "stand_gum.anm"):
        if name in anims:
            continue
        direct = os.path.join(anm_source, name)
        if not os.path.isfile(direct):
            direct = os.path.join(os.path.dirname(os.path.dirname(pak)), "creation_motion_sources", name)
        if os.path.isfile(direct):
            with open(direct, "rb") as handle:
                payload = handle.read()
            state = write_entry("anm", name, payload)
            written["anm"] += state == "written"
            unchanged += state == "unchanged"
            anims[name] = payload

    manifest = {
        "note": "Extracted from the CN2025 Character.pak; Assets/ is not versioned. "
                "Tools/lxj_sources.py reads this store when the research checkout is absent.",
        "pak": meta,
        "mods": sorted(mods),
        "anims": sorted(anims),
        "textures_wanted": len(texture_patterns),
        "textures_found": len(found),
        "textures_missing": missing_textures,
        "conflicts": conflicts + texture_conflicts,
        "written": written,
        "unchanged": unchanged,
    }
    manifest_path = os.path.join(PROJECT, "Assets", "Moxiang", "client_sources", "manifest.json")
    os.makedirs(os.path.dirname(manifest_path), exist_ok=True)
    with open(manifest_path, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=1)

    print("written %s; unchanged %d; textures %d/%d; conflicts %d"
          % (written, unchanged, len(found), len(texture_patterns), len(manifest["conflicts"])))
    print("manifest: %s" % manifest_path)
    for conflict in manifest["conflicts"][:10]:
        print("  CONFLICT %s" % conflict)
    return 1 if manifest["conflicts"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
