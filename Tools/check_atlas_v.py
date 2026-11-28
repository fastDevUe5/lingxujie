"""Crop each atlas-class texture both ways so the V direction can be judged by content.

For every texture in `atlas_textures.json` this picks the object with the most UVs, cuts the region
that object would sample under "data V" and under "flipped V", and writes one side-by-side strip per
texture plus a combined contact sheet.

    python Tools/check_atlas_v.py
"""

import glob
import json
import os

from PIL import Image, ImageDraw

STUDY = r"C:/Users/tk/Desktop/moxiang-study"
OUT = r"C:/Users/tk/Desktop/lingxujie/Saved/Screenshots"
ATLAS = os.path.join(r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import", "atlas_textures.json")
CELL = 128


def find_texture(stem):
    for folder in ("dds", "tga", "tif"):
        for extension in (".dds", ".tga", ".tif", ".TGA", ".TIF", ".DDS"):
            path = os.path.join(STUDY, "resources", folder, stem + extension)
            if os.path.exists(path):
                return path
    return None


def mtl_map():
    table = {}
    current = None
    for line in open(os.path.join(STUDY, "stm_exact", "17.mtl"), encoding="utf-8", errors="replace"):
        text = line.strip()
        if text.startswith("newmtl "):
            current = text.split(None, 1)[1]
        elif current and text.lower().startswith("map_kd "):
            name = os.path.basename(text.split(None, 1)[1].replace("\\", "/"))
            table[current] = os.path.splitext(name)[0].lower()
    return table


def main():
    materials = mtl_map()
    wanted = set(json.load(open(ATLAS)))
    best = {}
    for path in glob.glob(os.path.join(STUDY, "stm_exact", "17_*.obj")):
        used = set()
        for line in open(path, encoding="utf-8", errors="replace"):
            if line.startswith("usemtl "):
                used.add(line.split(None, 1)[1].strip())
        textures = {materials[m] for m in used if m in materials}
        if len(textures) != 1:
            continue
        texture = next(iter(textures))
        if texture not in wanted:
            continue
        uvs = []
        for line in open(path, encoding="utf-8", errors="replace"):
            if line.startswith("vt "):
                parts = line.split()
                uvs.append((float(parts[1]), float(parts[2])))
        if not uvs:
            continue
        if texture not in best or len(uvs) > best[texture][0]:
            best[texture] = (len(uvs), path, uvs)

    rows = []
    for texture in sorted(best):
        count, path, uvs = best[texture]
        source = find_texture(texture)
        if source is None:
            print("%-28s texture file missing" % texture)
            continue
        atlas = Image.open(source).convert("RGB")
        width, height = atlas.size
        us = [u for u, _ in uvs]
        vs = [v for _, v in uvs]
        strips = []
        for flip in (False, True):
            v0, v1 = min(vs), max(vs)
            if flip:
                v0, v1 = 1 - v1, 1 - v0
            box = (int(min(us) * width), int((1 - v1) * height),
                   max(1, int(max(us) * width)), max(1, int((1 - v0) * height)))
            crop = atlas.crop(box).resize((CELL, CELL))
            strips.append(crop)
        row = Image.new("RGB", (CELL * 2 + 8, CELL), (24, 24, 24))
        row.paste(strips[0], (0, 0))
        row.paste(strips[1], (CELL + 8, 0))
        rows.append((texture, row))
        print("%-28s %-16s uv %d" % (texture, os.path.basename(path), count))

    sheet = Image.new("RGB", (CELL * 2 + 220, (CELL + 6) * len(rows)), (18, 18, 18))
    draw = ImageDraw.Draw(sheet)
    for index, (texture, row) in enumerate(rows):
        y = index * (CELL + 6)
        sheet.paste(row, (210, y))
        draw.text((6, y + CELL // 2), texture, fill=(230, 230, 230))
    draw.text((214, 2), "data V", fill=(255, 200, 120))
    draw.text((214 + CELL + 8, 2), "flipped V", fill=(120, 200, 255))
    path = os.path.join(OUT, "atlas_v_check.png")
    sheet.save(path)
    print("contact sheet:", path, sheet.size, "rows:", len(rows))


main()
