"""Resolve the client's creation options into the parts this project exports.

The table is the client's own: moxiang-study/tables/char_make_options.csv (43 rows). Every row carries a
category, an index (1-based in the UI), a label and a value. The value is what we need:

  CMID_ManHairType / CMID_WomanHairType   value 0..7  -> m_hairNN.mod (NN = value + 1)
  CMID_ManFaceType / CMID_WomanFaceType   value 0..7  -> m_faceNN.mod
  CMID_ClothType                          value 24250 -> 23250.mod  (item -> model, item-model-to-mod.md)
  CMID_BootType                           value 28250 -> 27250.mod
  CMID_WeaponType                         value is an item id; weapons are separate models (see doc)

Usage:
  py Tools/character_options.py                      # print the table and the current selection
  py Tools/character_options.py --hair 3 --face 2     # select by UI index (1-based, as the client shows)
  py Tools/character_options.py --hair 3 --face 2 --run   # also export + rebuild

The selection is stored in Assets/Moxiang/ue_import/character/character_options.json so the state of the
preview is never only in someone's head.
"""

import argparse
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDY = r"C:\Users\tk\Desktop\moxiang-study"
TABLE = os.path.join(STUDY, "tables", "char_make_options.csv")
MODS = os.path.join(STUDY, "resources", "mod")
ANMS = os.path.join(STUDY, "resources", "anm")
OUT_DIR = os.path.join(ROOT, "Assets", "Moxiang", "ue_import", "character")
GLTF = os.path.join(OUT_DIR, "character_replica.gltf")
SELECTION = os.path.join(OUT_DIR, "character_options.json")

# item id -> model file, from moxiang-study/Docs/item-model-to-mod.md
ITEM_TO_MODEL = {
    24250: "23250",   # 衡山云雾衣 (the default robe; the creation UI hides the clothing row)
    28250: "27250",   # 土布鞋
    12050: "11210",   # 剑
}

WEAPON_CATEGORIES = ("CMID_WeaponType",)


def read_table(path=TABLE):
    rows = []
    with open(path, encoding="utf-8-sig") as handle:
        header = handle.readline().strip().split(",")
        for line in handle:
            parts = line.strip().split(",")
            if len(parts) < len(header):
                continue
            rows.append(dict(zip(header, parts)))
    return rows


def options(rows, category):
    return [row for row in rows if row["category"] == category]


def part_for(row, pattern):
    """value 0 -> NN 1; the .mod files are 1-based while the table's value is 0-based."""
    return pattern % (int(row["value"]) + 1)


def resolve(rows, sex, hair_index, face_index):
    prefix = "CMID_Man" if sex == "man" else "CMID_Woman"
    hair = options(rows, prefix + "HairType")
    face = options(rows, prefix + "FaceType")
    chosen = {}
    if not 1 <= hair_index <= len(hair):
        raise SystemExit("hair index %d out of range 1..%d" % (hair_index, len(hair)))
    if not 1 <= face_index <= len(face):
        raise SystemExit("face index %d out of range 1..%d" % (face_index, len(face)))
    hair_row = hair[hair_index - 1]
    face_row = face[face_index - 1]
    chosen["hair"] = {"index": hair_index, "label": hair_row["label"], "mod": part_for(hair_row, "m_hair%02d")}
    chosen["face"] = {"index": face_index, "label": face_row["label"], "mod": part_for(face_row, "m_face%02d")}
    for category, key in (("CMID_ClothType", "cloth"), ("CMID_BootType", "boot")):
        entries = options(rows, category)
        if entries:
            row = entries[0]
            model = ITEM_TO_MODEL.get(int(row["value"]))
            chosen[key] = {"label": row["label"], "item": int(row["value"]), "mod": model}
    return chosen


def export_command(selection, out_path=GLTF):
    def mod(name):
        return os.path.join(MODS, name + ".mod")

    args = [
        sys.executable, os.path.join(ROOT, "Tools", "export_mod_anim_gltf.py"),
        mod("m_body01"), os.path.join(ANMS, "stand_default.anm"), out_path,
        mod(selection["hair"]["mod"]), mod(selection["face"]["mod"]),
        mod("m_hand01"), mod("m_shoes01"), "--u-islands",
    ]
    return args


def main(argv=None):
    # The table's labels are Chinese; the Windows console defaults to cp936 and mangles them.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sex", choices=("man", "woman"), default="man")
    parser.add_argument("--hair", type=int, default=None, help="1-based UI index")
    parser.add_argument("--face", type=int, default=None, help="1-based UI index")
    parser.add_argument("--run", action="store_true", help="export the glTF and rebuild the preview")
    parser.add_argument("--show", action="store_true", help="print every option in the table")
    args = parser.parse_args(argv)

    rows = read_table()
    if args.show:
        for row in rows:
            print("%-20s %2s  %-12s %s" % (row["category"], row["index"], row["label"], row["value"]))

    current = {}
    if os.path.exists(SELECTION):
        with open(SELECTION, encoding="utf-8") as handle:
            current = json.load(handle)
    hair = args.hair if args.hair is not None else current.get("hair", {}).get("index", 1)
    face = args.face if args.face is not None else current.get("face", {}).get("index", 1)

    selection = resolve(rows, args.sex, hair, face)
    selection["sex"] = args.sex
    selection["note"] = ("Resolved from the client's char_make_options.csv. The creation UI has no clothing "
                         "row (it is commented out in the client script), so the character is man.chx's five "
                         "parts; cloth/boot are recorded for a later equipment pass, not exported.")
    print("hair : %2d %-12s -> %s.mod" % (selection["hair"]["index"], selection["hair"]["label"], selection["hair"]["mod"]))
    print("face : %2d %-12s -> %s.mod" % (selection["face"]["index"], selection["face"]["label"], selection["face"]["mod"]))
    for key in ("cloth", "boot"):
        entry = selection.get(key)
        if entry:
            print("%-5s: %-12s item %d -> %s" % (key, entry["label"], entry["item"], entry.get("mod")))

    with open(SELECTION, "w", encoding="utf-8") as handle:
        json.dump(selection, handle, ensure_ascii=False, indent=1)
    print("selection: %s" % SELECTION)

    command = export_command(selection)
    print("export  : " + subprocess.list2cmdline(command))
    if not args.run:
        return 0

    result = subprocess.run(command)
    if result.returncode != 0:
        print("export failed (%d)" % result.returncode)
        return result.returncode
    import shutil
    bash = shutil.which("bash") or r"C:\Program Files\Git\bin\bash.exe"
    build = [bash, os.path.join(ROOT, "Tools", "uepy.sh"), os.path.join(ROOT, "Tools", "build_character_replica.py")]
    print("build   : " + " ".join(build))
    return subprocess.run(build).returncode


if __name__ == "__main__":
    raise SystemExit(main())
