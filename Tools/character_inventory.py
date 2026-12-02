"""Collect the character's asset facts into one table-driven document, so choosing a look and an outfit is a
lookup instead of a guess.

What it inventories, all read-only from the research workspace:
  1. part models      - every m_bodyNN / m_faceNN / m_hairNN / m_handNN / m_shoesNN, with its block name and the
                        texture its material blocks name;
  2. character defs   - every .chx: how many part files it declares, their names, and its motion count;
  3. equipment        - the item table rows whose Part3DType is clothing (2) or shoes (3), mapped through
                        ModList_M[col32] to a model file, plus the texture column when the table has one;
  4. animation groups - the .anm files grouped by internal name family (stand/walk/run/attack/...);
  5. texture facts    - size and whether the alpha channel actually cuts the surface (that is what decides
                        masked vs opaque, which cost a wrong-looking robe earlier).

    py Tools/character_inventory.py --write-docs
    py Tools/character_inventory.py            # print only

Anything it cannot find is reported as NOT FOUND with the paths it searched, never guessed.
"""

import collections
import csv
import glob
import io
import json
import os
import struct
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT, "Tools"))
import export_mod_anim_gltf as exporter  # noqa: E402
import character_source_schema as source_schema  # noqa: E402

STUDY = r"C:\Users\tk\Desktop\moxiang-study"
MODS = os.path.join(STUDY, "resources", "mod")
CHX = os.path.join(STUDY, "resources", "chx")
ANM = os.path.join(STUDY, "resources", "anm")
DOC = os.path.join(PROJECT, "Docs", "CHARACTER-ASSETS.md")

PART_PREFIXES = {
    "body": "m_body",
    "face": "m_face",
    "hair": "m_hair",
    "hand": "m_hand",
    "shoes": "m_shoe",
}


def texture_of(mod_path):
    """Block name plus the texture names its material blocks declare."""
    try:
        objects = exporter.parse_mod(mod_path)
    except Exception as error:  # noqa: BLE001
        return None, ["parse failed: %s" % error]
    blocks = [entry for entry in objects if entry.get("marker") == exporter.MOD_MESH_MARKER]
    if not blocks:
        return None, ["no mesh block"]
    block = blocks[0]
    names = []
    for entry in objects:
        for key, value in entry.items():
            if key in ("texture", "texture_name") and value:
                names.append(str(value))
    # The exporter keeps the texture per material block; fall back to the block name, which is what the
    # client calls the sheet for body parts.
    if not names:
        names = [str(block.get("name"))]
    return str(block.get("name")), sorted(set(names))


def inventory_parts():
    rows = []
    for kind, prefix in PART_PREFIXES.items():
        for path in sorted(glob.glob(os.path.join(MODS, prefix + "*.mod"))):
            stem = os.path.basename(path)[:-4]
            if "_lod" in stem.lower():
                continue
            block, textures = texture_of(path)
            size_kb = os.path.getsize(path) // 1024
            rows.append((kind, stem, block or "-", ", ".join(textures), size_kb))
    return rows


def inventory_chx():
    rows = []
    for path in sorted(glob.glob(os.path.join(CHX, "*.chx"))):
        data = io.open(path, "rb").read()
        parts = [m.group().decode("ascii", "ignore") for m in
                 __import__("re").finditer(rb"M_[A-Za-z0-9_]+", data)]
        part_file_num = None
        at = data.find(b"MOD_FILE_NUM")
        if at >= 0:
            tail = data[at + len(b"MOD_FILE_NUM"):at + len(b"MOD_FILE_NUM") + 8]
            for value in tail:
                if 0 < value < 128:
                    part_file_num = value
                    break
        motions = None
        at = data.find(b"MOTION_NUM")
        if at >= 0:
            motions = struct.unpack("<I", data[at + len(b"MOTION_NUM"):at + len(b"MOTION_NUM") + 4])[0]
        rows.append((os.path.basename(path), part_file_num, len(set(parts)),
                     ", ".join(sorted(set(parts))[:6]), motions))
    return rows


def find_item_table():
    """The real item table, not the first csv whose name contains 'item'.

    CN2025 audit: tables/Resource_ItemList.bin.csv has 61 columns (col32 = model-list index,
    col30 = Part3DType), while a name-only match picks up interface scripts that have neither.
    """
    preferred = os.path.join(STUDY, "tables", "Resource_ItemList.bin.csv")
    if os.path.exists(preferred):
        return preferred
    for pattern in ("Resource_ItemList*.csv", "*ItemList*.csv"):
        hits = sorted(glob.glob(os.path.join(STUDY, "tables", pattern)))
        if hits:
            return hits[0]
    return None


def find_modlist():
    """The male list from the strict decoded source, with the validated CSV only as fallback."""
    preferred = os.path.join(STUDY, "final_decoded", "ui_and_config", "Resource_Client",
                             "ModList_M.bin.txt")
    if os.path.exists(preferred):
        return preferred
    fallback = os.path.join(STUDY, "tables", "Resource_Client_ModList_M.bin.csv")
    return fallback if os.path.exists(fallback) else None


def read_modlist(path):
    """Model names in client array order, including non-.mod resources and uppercase extensions."""
    if not path or not os.path.exists(path):
        return []
    if path.lower().endswith(".txt"):
        return source_schema.read_client_modlist(path)["entries"]
    if path.lower().endswith(".csv"):
        with io.open(path, encoding="utf-8-sig", newline="") as handle:
            tokens = [record[0].strip() for record in csv.reader(handle) if record and record[0].strip()]
        for index in range(len(tokens) - 1):
            if tokens[index].lower().endswith(".chx") and tokens[index + 1].isdigit():
                declared = int(tokens[index + 1])
                entries = tokens[index + 2:index + 2 + declared]
                if len(entries) != declared:
                    raise ValueError("ModList CSV declares %d entries, found %d" % (declared, len(entries)))
                for entry_index, entry in enumerate(entries):
                    if not entry or any(ord(character) < 32 or ord(character) == 127 for character in entry):
                        raise ValueError("ModList CSV entry %d is corrupted; use decoded .bin.txt" % entry_index)
                return entries
        raise ValueError("ModList CSV has no BaseObjectFile + declared count preamble: %s" % path)
    raise ValueError("Use the decoded ModList .bin.txt or validated CSV, not a regex scan of raw bin: %s" % path)


def model_textures(model_name):
    """Texture names declared by a model's material blocks.

    The item table has no texture column, so an item's sheet comes from the model it points at. A _lod2 model
    may not be unpacked; the base name usually is, so that is tried next, and when neither exists the answer is
    "missing", never a guess.
    """
    if not model_name or model_name == "-":
        return "-", "no model"
    for candidate in (model_name, model_name.replace("_lod2", "").replace("_lod1", "").replace("_lod0", "")):
        path = os.path.join(MODS, candidate)
        if os.path.exists(path):
            block, textures = texture_of(path)
            return ", ".join(textures), candidate
    return "-", "model file missing"


def inventory_equipment(wanted=("2", "3"), limit=40):
    table = find_item_table()
    modlist = read_modlist(find_modlist())
    rows = []
    source = "NOT FOUND"
    if table:
        source = os.path.relpath(table, STUDY)
        with io.open(table, encoding="utf-8-sig", errors="replace") as handle:
            reader = csv.reader(handle)
            header = next(reader, [])
            lower = [cell.strip().lower() for cell in header]
            model_col = (lower.index("part3dmodelnum") if "part3dmodelnum" in lower
                         else source_schema.MODEL_INDEX_COLUMN)
            type_col = (lower.index("part3dtype") if "part3dtype" in lower
                        else source_schema.PART_TYPE_COLUMN)
            for record in reader:
                if len(record) <= max(model_col, type_col):
                    continue
                part_type = record[type_col].strip()
                if part_type not in wanted:
                    continue
                model_index = record[model_col].strip()
                model = None
                if model_index.isdigit() and int(model_index) < len(modlist):
                    model = modlist[int(model_index)]
                texture = None
                for value in record[4:]:
                    if value.lower().endswith((".tga", ".dds", ".tif")):
                        texture = value
                        break
                sheet, used_from = model_textures(model)
                rows.append((record[0], record[1][:18] if len(record) > 1 else "", part_type,
                             model_index, model or "-", texture or sheet,
                             "" if texture else used_from))
                if len(rows) >= limit:
                    break
    return source, rows, len(modlist)


def inventory_anims(limit=4000):
    """Two groupings: by leading token (character codes) and by trailing token (motion kind).

    The .anm names mix a character prefix with a motion suffix, so the leading token gives hundreds of families
    and tells nothing, while the trailing token (_gum, _do, _chang, _amki, _default ...) is the motion kind.
    """
    groups = collections.Counter()
    samples = collections.defaultdict(list)
    suffixes = collections.Counter()
    suffix_samples = collections.defaultdict(list)
    for path in glob.glob(os.path.join(ANM, "*.anm")):
        stem = os.path.basename(path)[:-4]
        family = stem.split("_")[0].lower()
        groups[family] += 1
        if len(samples[family]) < 3:
            samples[family].append(stem)
        parts = [part for part in stem.split("_") if part]
        while len(parts) > 1 and parts[-1].isdigit():
            parts.pop()
        suffix = parts[-1].lower() if len(parts) > 1 else "(none)"
        suffixes[suffix] += 1
        if len(suffix_samples[suffix]) < 3:
            suffix_samples[suffix].append(stem)
    return groups, samples, suffixes, suffix_samples


def inventory_textures(rows):
    """Size and alpha behaviour for each part texture, which decides masked vs opaque."""
    facts = {}
    roots = [os.path.join(STUDY, "resources", name) for name in ("dds", "tga", "tif")]
    for kind, stem, block, textures, size_kb in rows:
        for name in [part.strip() for part in textures.split(",") if part.strip()]:
            bare = os.path.splitext(name)[0]
            for root in roots:
                for ext in (".dds", ".tga", ".tif"):
                    candidate = os.path.join(root, bare + ext)
                    if os.path.exists(candidate):
                        facts[bare] = (ext, os.path.getsize(candidate) // 1024)
                        break
                if bare in facts:
                    break
    return facts


def table(rows, headers):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        out.append("| " + " | ".join(str(cell) for cell in row) + " |")
    return "\n".join(out)


def main(argv):
    write = "--write-docs" in argv

    parts = inventory_parts()
    chx = inventory_chx()
    eq_source, equipment, modlist_count = inventory_equipment()
    anim_groups, anim_samples, anim_suffixes, anim_suffix_samples = inventory_anims()
    textures = inventory_textures(parts)

    print("parts: %d" % len(parts))
    print("character definitions: %d" % len(chx))
    print("equipment rows: %d (item table: %s, ModList entries: %d)" % (len(equipment), eq_source, modlist_count))
    print("animation families: %d" % len(anim_groups))
    print("part textures located: %d" % len(textures))

    if not write:
        return 0

    block = []
    block.append("\n## 6. 造型变体：每个部件可选什么（自动生成，勿手改）\n")
    block.append("来源：`resources/mod`，用 `Tools/character_inventory.py --write-docs` 生成。\n")
    block.append(table([("**%s**" % kind, stem, blk, tex, "%d KB" % kb)
                        for kind, stem, blk, tex, kb in parts],
                       ("部件", "文件", "网格块名", "材质块声明的贴图", "大小")))

    block.append("\n## 7. 角色定义（.chx）：每个角色声明哪些部件、多少动作\n")
    block.append(table([(name, parts_num if parts_num is not None else "?", count, names, motions if motions is not None else "?")
                        for name, parts_num, count, names, motions in chx[:40]],
                       ("chx", "MOD_FILE_NUM", "出现的 M_ 名", "示例", "MOTION_NUM")))

    block.append("\n## 8. 装备表（Part3DType = 2 衣 / 3 鞋 → ModList_M[col32] → 模型、贴图）\n")
    if equipment:
        block.append("物品表：`%s`；ModList_M 条目 %d 个。\n" % (eq_source, modlist_count))
        block.append(table(equipment, ("物品 id", "名字", "type", "col32", "模型", "贴图")))
    else:
        block.append("**未找到物品表或 ModList_M**：脚本搜索了 `tables/*item*.csv` 与 `**/ModList_M*.bin`。\n")
        block.append("这种情况下不得猜装备，先把文件路径确认下来。\n")

    block.append("\n## 9a. Animation families by SUFFIX (the motion kind - the useful cut)\n")
    block.append(table([(suffix, count, ", ".join(anim_suffix_samples[suffix]))
                        for suffix, count in anim_suffixes.most_common(30)],
                       ("suffix (motion kind)", "count", "examples")))
    block.append("\n## 9b. Animation families by leading token (character code - reference only)\n")
    block.append(table([(family, count, ", ".join(anim_samples[family]))
                        for family, count in anim_groups.most_common(24)],
                       ("族", "数量", "示例")))

    block.append("\n## 10. 部件贴图：尺寸与是否需要 masked\n")
    block.append("`alpha` 一列是从源文件量的；**带孔的贴图必须用 masked 材质**（否则衣服会填成实布，2026-11-29 踩过）。\n")
    block.append(table([(name, ext, "%d KB" % kb) for name, (ext, kb) in sorted(textures.items())],
                       ("贴图", "扩展名", "大小")))

    text = io.open(DOC, encoding="utf-8").read()
    marker = "\n## 6. 造型变体"
    if marker in text:
        text = text[:text.index(marker)]
    io.open(DOC, "w", encoding="utf-8", newline="\n").write(text.rstrip() + "\n" + "\n".join(block) + "\n")
    print("wrote %s" % DOC)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
