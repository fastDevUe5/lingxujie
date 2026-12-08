"""Resolve the client's creation options into the parts this project exports.

The table is the client's own: moxiang-study/tables/char_make_options.csv (43 rows). Every row carries a
category, an index (1-based in the UI), a label and a value. The value is what we need:

  CMID_ManHairType / CMID_WomanHairType   value 0..7  -> HairList_M/W[value] (the client's own list)
  CMID_ManFaceType / CMID_WomanFaceType   value 0..7  -> FaceList_M/W[value] (women use W_faceNN)
  CMID_ClothType                          value 24250 -> 23250.mod  (item -> model, item-model-to-mod.md)
  CMID_BootType                           value 28250 -> 27250.mod
  CMID_WeaponType                         value is an item id; weapons are separate models (see doc)

Usage:
  py Tools/character_options.py                      # print the table and the current selection
  py Tools/character_options.py --check              # verify all hair/face options resolve to real .mod files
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
# The client's HairList/FaceList are the authority for file names: hair items
# 6..8 are M_Hair_11/12/13, not m_hair06..08, and women use W_faceNN. The
# decoded text is the research area's canonical decode; the raw .bin is a
# byte-transformed token stream.
def _decoded(sex, stem):
    return os.path.join(STUDY, "final_decoded", "ui_and_config", "Resource_Client",
                        "%s_%s.bin.txt" % (stem, "M" if sex == "man" else "W"))


HAIR_LIST = {sex: _decoded(sex, "HairList") for sex in ("man", "woman")}
FACE_LIST = {sex: _decoded(sex, "FaceList") for sex in ("man", "woman")}
OUT_DIR = os.path.join(ROOT, "Assets", "Moxiang", "ue_import", "character")
GLTF = os.path.join(OUT_DIR, "character_replica.gltf")
SELECTION = os.path.join(OUT_DIR, "character_options.json")

# item id -> model file. CN2025 ItemList col32 -> ModList_M/W[col32];
# see Tools/character_source_schema.py. The older research note's col3 numbering is not the CN2025 rule.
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


def read_model_list(path):
    """Return model names from a decoded client list (count line + one name per line)."""
    with open(path, encoding="utf-8-sig") as handle:
        lines = [line.strip() for line in handle if line.strip()]
    if not lines:
        raise SystemExit("empty model list: %s" % path)
    declared = int(lines[0])
    if declared != len(lines) - 1:
        raise SystemExit("model list %s declares %d entries, found %d" % (path, declared, len(lines) - 1))
    names = []
    for name in lines[1:]:
        lowered = name.lower()
        if lowered.endswith(".mod"):
            lowered = lowered[:-4]
        names.append(lowered)
    return names


def resolve(rows, sex, hair_index, face_index):
    prefix = "CMID_Man" if sex == "man" else "CMID_Woman"
    hair = sorted(options(rows, prefix + "HairType"), key=lambda row: int(row["index"]))
    face = sorted(options(rows, prefix + "FaceType"), key=lambda row: int(row["index"]))
    hair_models = read_model_list(HAIR_LIST[sex])
    face_models = read_model_list(FACE_LIST[sex])
    chosen = {}
    for kind, table, models in (("hair", hair, hair_models), ("face", face, face_models)):
        if len(table) != len(models):
            raise SystemExit("%s %s table has %d rows but the client list has %d entries"
                             % (sex, kind, len(table), len(models)))
    if not 1 <= hair_index <= len(hair_models):
        raise SystemExit("hair index %d out of range 1..%d" % (hair_index, len(hair_models)))
    if not 1 <= face_index <= len(face_models):
        raise SystemExit("face index %d out of range 1..%d" % (face_index, len(face_models)))
    hair_row = hair[hair_index - 1]
    face_row = face[face_index - 1]
    chosen["hair"] = {"index": hair_index, "label": hair_row["label"], "mod": hair_models[hair_index - 1]}
    chosen["face"] = {"index": face_index, "label": face_row["label"], "mod": face_models[face_index - 1]}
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


def check_parts(rows):
    """Verify every hair/face option resolves through the client lists to an existing .mod."""
    failures = 0
    total = 0
    for sex in ("man", "woman"):
        hair_models = read_model_list(HAIR_LIST[sex])
        face_models = read_model_list(FACE_LIST[sex])
        for index in range(1, len(hair_models) + 1):
            total += 1
            entry = resolve(rows, sex, index, 1)["hair"]
            ok = os.path.exists(os.path.join(MODS, entry["mod"] + ".mod"))
            print("%-5s hair %d -> %-14s %s" % (sex, index, entry["mod"], "ok" if ok else "MISSING"))
            failures += 0 if ok else 1
        for index in range(1, len(face_models) + 1):
            total += 1
            entry = resolve(rows, sex, 1, index)["face"]
            ok = os.path.exists(os.path.join(MODS, entry["mod"] + ".mod"))
            print("%-5s face %d -> %-14s %s" % (sex, index, entry["mod"], "ok" if ok else "MISSING"))
            failures += 0 if ok else 1
    print("CHECK: %d/%d parts resolved; %s" % (total - failures, total, "PASS" if failures == 0 else "FAIL"))
    return 0 if failures == 0 else 1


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
    parser.add_argument("--check", action="store_true",
                        help="verify all hair/face options resolve to existing .mod files, then exit")
    args = parser.parse_args(argv)

    # The research checkout was deleted (NEXT-SESSION 439) and its decoded lists are not part of the
    # CN2025 installer; the installer's own Resource/Client/*.bin are obfuscated (NEXT-SESSION 444).
    # Fail with a sentence that names the missing source instead of a FileNotFoundError traceback.
    if not os.path.exists(TABLE):
        print("SOURCE_UNAVAILABLE: %s" % TABLE)
        print("character_options needs the research checkout's decoded char_make_options.csv, "
              "HairList/FaceList and .mod files. They are not in the current package's extraction. "
              "See Docs/NEXT-SESSION.md section 444.")
        return 2

    rows = read_table()
    if args.check:
        return check_parts(rows)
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
