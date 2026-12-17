"""Data side of LXJ-505: bake the fixed client's 103 ground tile textures.

Inputs (read-only, SHA-256 frozen below; research extracted/Map):
  * 103.hfl   HFL header + texture table + 256x256-cell tile table (200 cm cells, extent 51200)
  * 103.vch   vertex colours (16x16 object blocks of (32+1)^2)
  * tile_58_00.dds, tile_103_floor01/02/03.dds   the 4 tiles the table references (64x64 DXT1)

Outputs:
  * Assets/Moxiang/tiles103/ground_103_{index,atlas,macro,shade}.png  (not versioned)
  * Saved/CharMakeGround/ledger.json
  * Products (Tools/build_charmake_ground.py imports them and builds the material):
      index  256x256  R = atlas slot, G = tile direction (0..3), B = 0, A = 255
      atlas  512x512  8x8 grid of 64x64 tiles (slots sorted by HFL slot id)
      macro  256x256  per-cell average tile colour
      shade  513x513  vch vertex colours

    py Tools/prepare_103_ground.py            # bake + write ledger
    py Tools/prepare_103_ground.py --verify   # recompute and compare bytes/hashes on disk

The material recipe (world-position UV, 256 cells, 8x8 atlas, direction bits, macro fade, vch
shade) lives in Tools/replica_map_materials.py (make_ground_material) and is reused by the builder.
"""
import collections
import hashlib
import json
import os
import struct
import sys
import zlib

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

RESEARCH_ROOT = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")
MAP_DIR = os.path.join(RESEARCH_ROOT, "extracted", "Map")
OUT_DIR = os.path.join(PROJECT, "Assets", "Moxiang", "tiles103")
LEDGER_DIR = os.path.join(PROJECT, "Saved", "CharMakeGround")
LEDGER = os.path.join(LEDGER_DIR, "ledger.json")
MAP_ID = "103"
TILE_SIZE = 64
ATLAS_COLUMNS = 8

INPUT_SHA256 = {
    "103.hfl": "60333632dc3326728014b61d4a530d6f3d6c53ac62601606b706b35b236e45c9",
    "103.vch": "95a7a6d549d5cd07f5c9e0ce4b127d231ca8270fa2162fd2fec4f52482beed06",
    "tile_58_00.dds": "aaa546140e30644b80535f6e11fd372ba5914a3236084d2c0cdc620557eede5e",
    "tile_103_floor01.dds": "197ffa474eb7b1eac0bd1470cbaef4e60ce1ba16bfe5d3c03289fec0ba09490f",
    "tile_103_floor02.dds": "0b993eacb4dea161e5934845cea0bb051502c1a470605afc98cd06c4c1326f7a",
    "tile_103_floor03.dds": "b37d1251bfa9e7772255789824449be970b05d44181d15925e3fd0728fad21fb",
}
EXPECTED_TEXTURES = [
    ("Tile_58_00.TGA", "tile_58_00.dds"),
    ("Tile_103_floor01.TGA", "tile_103_floor01.dds"),
    ("Tile_103_floor02.TGA", "tile_103_floor02.dds"),
    ("Tile_103_floor03.TGA", "tile_103_floor03.dds"),
]
EXPECTED_CELLS = 256 * 256
OUTPUT_KEYS = ("index", "atlas", "macro", "shade")


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    return sha256_bytes(open(path, "rb").read())


def _chunk(tag, payload):
    return (struct.pack(">I", len(payload)) + tag + payload +
            struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF))


def encode_png(width, height, pixels):
    stride = width * 4
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        raw.extend(pixels[y * stride:(y + 1) * stride])
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header) +
            _chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + _chunk(b"IEND", b""))


def resize_rgba(width, height, pixels, target):
    if width == target and height == target:
        return bytes(pixels)
    out = bytearray(target * target * 4)
    for y in range(target):
        sy = min(height - 1, y * height // target)
        for x in range(target):
            sx = min(width - 1, x * width // target)
            source = (sy * width + sx) * 4
            dst = (y * target + x) * 4
            out[dst:dst + 4] = pixels[source:source + 4]
    return bytes(out)


def average_colour(pixels):
    total = [0, 0, 0]
    count = 0
    for offset in range(0, len(pixels), 4 * 16):
        total[0] += pixels[offset]
        total[1] += pixels[offset + 1]
        total[2] += pixels[offset + 2]
        count += 1
    return tuple(int(value / count) for value in total)


def build_shade(hfl, vch_bytes):
    obj_x, obj_z, faces = hfl["obj_x"], hfl["obj_z"], hfl["faces_per_obj"]
    side = faces + 1
    grid = obj_x * faces + 1
    total = obj_x * obj_z * side * side
    if len(vch_bytes) != total * 4:
        raise ValueError("103.vch is %d bytes, expected %d" % (len(vch_bytes), total * 4))
    values = struct.unpack_from("<%dI" % total, vch_bytes, 0)
    pixels = bytearray(grid * grid * 4)
    index = 0
    for oz in range(obj_z):
        for ox in range(obj_x):
            for lz in range(side):
                for lx in range(side):
                    value = values[index]
                    index += 1
                    target = ((oz * faces + lz) * grid + ox * faces + lx) * 4
                    pixels[target] = (value >> 16) & 0xFF
                    pixels[target + 1] = (value >> 8) & 0xFF
                    pixels[target + 2] = value & 0xFF
                    pixels[target + 3] = 255
    return grid, grid, bytes(pixels)


def bake():
    import dds_to_png  # noqa: E402 - pure Python DXT decode
    import replica_map_convert as C  # noqa: E402 - pure Python parse_hfl

    hashes = {}
    for name, expected in INPUT_SHA256.items():
        path = os.path.join(MAP_DIR, name)
        if not os.path.exists(path):
            raise SystemExit("missing input %s" % path)
        actual = sha256_file(path)
        if actual != expected:
            raise SystemExit("input hash mismatch for %s: %s != %s" % (name, actual, expected))
        hashes[name] = actual

    hfl = C.parse_hfl(open(os.path.join(MAP_DIR, "103.hfl"), "rb").read())
    if (hfl["tile_num_x"], hfl["tile_num_z"]) != (256, 256):
        raise SystemExit("unexpected tile grid %dx%d" % (hfl["tile_num_x"], hfl["tile_num_z"]))
    if abs(hfl["tile_size"] - 200.0) > 1e-4 or abs(hfl["width"] - 51200.0) > 1e-3 \
            or abs(hfl["height"] - 51200.0) > 1e-3:
        raise SystemExit("unexpected HFL geometry: tile_size %s extent %s x %s"
                         % (hfl["tile_size"], hfl["width"], hfl["height"]))
    textures = hfl["textures"]
    if len(textures) != len(EXPECTED_TEXTURES):
        raise SystemExit("expected %d textures, got %d" % (len(EXPECTED_TEXTURES), len(textures)))
    for index, (expected_name, expected_file) in enumerate(EXPECTED_TEXTURES):
        entry = textures[index]
        if entry["prefix"] != index or entry["name"].upper() != expected_name.upper():
            raise SystemExit("texture table mismatch at %d: %r" % (index, entry))
        expected_path = os.path.join(MAP_DIR, expected_file)
        if not os.path.exists(expected_path):
            raise SystemExit("missing tile texture %s" % expected_path)

    width, height = hfl["tile_num_x"], hfl["tile_num_z"]
    cells = hfl["cells"]
    if len(cells) != EXPECTED_CELLS:
        raise SystemExit("expected %d cells, got %d" % (EXPECTED_CELLS, len(cells)))
    used = sorted({value & 0x3FFF for value in cells})
    if any(slot >= len(textures) for slot in used):
        raise SystemExit("cell slot out of texture table range: %r" % used)
    slot_of = {slot: position for position, slot in enumerate(used)}
    counts = collections.Counter(value & 0x3FFF for value in cells)
    directions = collections.Counter((value >> 14) & 0x3 for value in cells)
    if len(used) > ATLAS_COLUMNS * ATLAS_COLUMNS:
        raise SystemExit("%d used slots do not fit the atlas" % len(used))

    tiles = {}
    tile_info = []
    for slot in used:
        file_name = EXPECTED_TEXTURES[slot][1]
        tw, th, pixels = dds_to_png.decode(os.path.join(MAP_DIR, file_name))
        tiles[slot] = resize_rgba(tw, th, pixels, TILE_SIZE)
        tile_info.append({"slot": slot, "atlas_slot": slot_of[slot],
                          "texture_name": textures[slot]["name"], "file": file_name,
                          "source_size": [tw, th], "cells": counts[slot]})

    atlas_side = ATLAS_COLUMNS * TILE_SIZE
    atlas = bytearray(atlas_side * atlas_side * 4)
    for slot in used:
        column = slot_of[slot] % ATLAS_COLUMNS
        row = slot_of[slot] // ATLAS_COLUMNS
        pixels = tiles[slot]
        for y in range(TILE_SIZE):
            target = ((row * TILE_SIZE + y) * atlas_side + column * TILE_SIZE) * 4
            source = y * TILE_SIZE * 4
            atlas[target:target + TILE_SIZE * 4] = pixels[source:source + TILE_SIZE * 4]

    colours = {slot: average_colour(tiles[slot]) for slot in used}
    index_pixels = bytearray(width * height * 4)
    macro_pixels = bytearray(width * height * 4)
    for z in range(height):
        for x in range(width):
            value = cells[x + z * width]
            slot = slot_of[value & 0x3FFF]
            direction = (value >> 14) & 0x3
            target = (z * width + x) * 4
            index_pixels[target] = slot
            index_pixels[target + 1] = direction
            index_pixels[target + 2] = 0
            index_pixels[target + 3] = 255
            red, green, blue = colours[used[slot]]
            macro_pixels[target] = red
            macro_pixels[target + 1] = green
            macro_pixels[target + 2] = blue
            macro_pixels[target + 3] = 255

    vch_bytes = open(os.path.join(MAP_DIR, "103.vch"), "rb").read()
    shade_w, shade_h, shade_pixels = build_shade(hfl, vch_bytes)
    blobs = {
        "index": (width, height, bytes(index_pixels)),
        "atlas": (atlas_side, atlas_side, bytes(atlas)),
        "macro": (width, height, bytes(macro_pixels)),
        "shade": (shade_w, shade_h, shade_pixels),
    }
    encoded = {}
    for key in OUTPUT_KEYS:
        blob_w, blob_h, blob = blobs[key]
        encoded[key] = (blob_w, blob_h, encode_png(blob_w, blob_h, blob))
    ledger = {
        "map": MAP_ID,
        "input_hashes": hashes,
        "atlas_columns": ATLAS_COLUMNS,
        "tile_size": TILE_SIZE,
        "cell_width": width,
        "cell_height": height,
        "extent": hfl["width"],
        "tiles": tile_info,
        "directions": {str(key): value for key, value in sorted(directions.items())},
        "files": {
            key: {
                "path": "Assets/Moxiang/tiles103/ground_103_%s.png" % key,
                "width": encoded[key][0], "height": encoded[key][1],
                "sha256": sha256_bytes(encoded[key][2]),
            } for key in OUTPUT_KEYS
        },
        "shade": {"width": shade_w, "height": shade_h, "vch_bytes": len(vch_bytes)},
    }
    return ledger, encoded


def write(ledger, encoded):
    os.makedirs(OUT_DIR, exist_ok=True)
    for key in OUTPUT_KEYS:
        path = os.path.join(PROJECT, "Assets", "Moxiang", "tiles103", "ground_103_%s.png" % key)
        with open(path, "wb") as handle:
            handle.write(encoded[key][2])
    os.makedirs(LEDGER_DIR, exist_ok=True)
    with open(LEDGER, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(ledger, ensure_ascii=False, indent=1, sort_keys=True) + "\n")


def verify():
    problems = []
    ledger, encoded = bake()
    if not os.path.exists(LEDGER):
        problems.append("missing ledger %s" % LEDGER)
    else:
        current = json.load(open(LEDGER, encoding="utf-8"))
        if current != ledger:
            problems.append("ledger differs from recomputation")
    for key in OUTPUT_KEYS:
        path = os.path.join(PROJECT, "Assets", "Moxiang", "tiles103", "ground_103_%s.png" % key)
        if not os.path.exists(path):
            problems.append("missing %s" % path)
        elif open(path, "rb").read() != encoded[key][2]:
            problems.append("PNG differs from recomputation: %s" % path)
    if problems:
        for problem in problems:
            print("GROUND_BAKE_PROBLEM:", problem)
        print("GROUND_BAKE: FAIL problems=%d" % len(problems))
        return 1
    print("GROUND_BAKE: PASS tiles=%d cells=%d extent=%.0f" % (
        len(ledger["tiles"]), ledger["cell_width"] * ledger["cell_height"], ledger["extent"]))
    return 0


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if "--verify" in argv:
        return verify()
    ledger, encoded = bake()
    write(ledger, encoded)
    for tile in ledger["tiles"]:
        print("slot %d atlas %d  %-22s <- %-22s cells=%d size=%s" % (
            tile["slot"], tile["atlas_slot"], tile["texture_name"], tile["file"],
            tile["cells"], tile["source_size"]))
    print("directions %s" % ledger["directions"])
    for key in OUTPUT_KEYS:
        info = ledger["files"][key]
        print("%-5s %dx%d %s" % (key, info["width"], info["height"], info["sha256"]))
    print("shade %dx%d from 103.vch (%d bytes)" % (
        ledger["shade"]["width"], ledger["shade"]["height"], ledger["shade"]["vch_bytes"]))
    print("wrote %s" % OUT_DIR)
    print("GROUND_BAKE: PASS tiles=%d cells=%d extent=%.0f" % (
        len(ledger["tiles"]), ledger["cell_width"] * ledger["cell_height"], ledger["extent"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
