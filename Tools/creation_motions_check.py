"""Gate the creation-preview stance motions (LXJ-515).

The creation preview used to play Titan.pak's stand_*.anm family. Those clips belong to the scaled
Titan model, and their keys for the 96-bone skeleton's cloth-helper bones (Bone01..Bone27, the robe's
twelve hanging chains) sit 136-141 deg (max 180) away from the bind rotation stored in the .mod, so
the 23000 robe folded into a spike. The character's own motion list (man.chx / woman.chx, 466 slots)
holds compatible clips: slot 1 = stand_default, slots 4..9 = eMotion_Battle_Gum_Standard + 0..5.
LXJ-587 adds the world player's three other clips on the same skeleton: slots 2/3 are walk_default/
run_default and slot 282 is the sword swing (m_gum_01/w_gum_01).

This tool checks, with no third-party packages:
  1. the 20 motion files resolve through Tools/lxj_sources.py and match their fixed sha256;
  2. man.chx / woman.chx list slots 1, 2, 3, 4..9 and 282 point at exactly those files;
  3. every motion's keyframes keep the cloth bones used by the base mesh within CLOTH_LIMIT degrees
     of the .mod bind rotation (measured: male max 26.0, female max 43.8; the old Titan clips are
     136-141 mean / 180 max);
  4. the exported creation_base.gltf / creation_base_w.gltf carry the 10 expected clip names and the
     same cloth-bone bound in the glTF's own rotation channels.

    py Tools/creation_motions_check.py
    # expected: CREATION_MOTIONS: PASS sources=14 slots=14 cloth_bones=22/21 male_cloth_max=26.0
    #           female_cloth_max=43.8 gltf_clips=14 gltf_cloth_max=43.8
"""

import glob
import hashlib
import json
import math
import os
import struct
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT, "Tools"))
import lxj_sources  # noqa: E402
import export_mod_anim_gltf as exporter  # noqa: E402

CLOTH_LIMIT_DEG = 60.0
STANCE_CLIPS = ("stand_default", "stand_gum", "stand_kwon", "stand_do", "stand_chang",
                "stand_gung", "stand_amki")
WORLD_CLIPS = ("walk_default", "run_default", "m_gum_01")
BASE_CLIPS = STANCE_CLIPS + WORLD_CLIPS
# LXJ-780: the base dress is the creation table's item 24250 -> ModList[152] 23250_lod2.mod (the
# KINRIN armor M_Kinrin, 12 cloth bones) / female w23250_lod2.mod (w_kirin, 15 cloth bones).
BASE_MODS = {"male": "23250_lod2", "female": "w23250_lod2", "male_gltf": "creation_base", "female_gltf": "creation_base_w"}
SOURCES = {
    "male": {"stand_default": "m001", "stand_gum": "m004", "stand_kwon": "m005", "stand_do": "m006",
             "stand_chang": "m007", "stand_gung": "m008", "stand_amki": "m009",
             "walk_default": "m002", "run_default": "m003", "m_gum_01": "m_gum_01"},
    "female": {"stand_default": "w001", "stand_gum": "w004", "stand_kwon": "w005", "stand_do": "w006",
               "stand_chang": "w007", "stand_gung": "w008", "stand_amki": "w009",
               "walk_default": "w002", "run_default": "w003", "m_gum_01": "w_gum_01"},
}
SLOTS = {"stand_default": 1, "stand_gum": 4, "stand_kwon": 5, "stand_do": 6, "stand_chang": 7,
         "stand_gung": 8, "stand_amki": 9, "walk_default": 2, "run_default": 3, "m_gum_01": 282}
SHA256 = {
    "m002": "0a3dec67495f7e621496e493e0250275762976f207299a82e80171daa0536fcb",
    "m003": "2cf59d071de0fd56d632025827b00032fff0d4ff4b3a2a151705246575690f93",
    "m_gum_01": "48877edea71601c4af90e29ca7efc624b26d6aa2b097d82db1e96f5b4c1aa82e",
    "w002": "88202220cfde23bf0cdb0aa5e427132bf896069f6c4eb12435eb8f0e5078c68e",
    "w003": "8d42628f9cb4a74c702d9a941d3af09105896307c31363d4400ed319699fdfd1",
    "w_gum_01": "d4e045212c19ea666bc0efb570eb10b6b78ae73727cb4c5991460fb3f4e0e248",
    "m001": "b89829a4bb35131625c0652bbc71fe98453bda6f6fd91fc63dd1e2440770a236",
    "m004": "c947861a31216aa8ac056e7e8a5449406833468517433918fbec31f71b63aff8",
    "m005": "9ea2e626bfa029b1c499a09595b93bdafd93dce6135036a72a9d879d2c86f366",
    "m006": "60c148d822d114e62296c281bb801c584ca59d6aa53283817981e1186ebefd62",
    "m007": "b4286e98c981543a8e38583d92dbf60314357cbaf421dfc14531f976a74420ef",
    "m008": "5d81c830a35228993bdc1881c6e2c6f9d300d30217b33725489c577459e87bfd",
    "m009": "fe5a84ef3d4a6a8cfd2ff76f3e897ba53c973a65deebb48c9bd3024f539255ef",
    "w001": "00b467e50636a3035f0257f38112359ceb5beb0a9eeaa62d0841ab654d84f28c",
    "w004": "bbeb1360a1fb1e0278d7ed6bd0664bed1973e12542f01db9922a1a5e4a437efa",
    "w005": "7b0b67ee701621d11f85b8eb8f35291285ee6c42e10eaf2dff0431e8a3db7962",
    "w006": "9ec0c2310262945f5a5d52ea20b6078daa6c2978e98361030638e895c22dce5f",
    "w007": "ea91f53386d935253ea753462e13a779837e16b13bef55b706502a138fa549f1",
    "w008": "60602494f2c83ff52744de37e59fb3a52e373ad2ac4d1171584ab08a96eae71b",
    "w009": "d98e60ed60754d0d90cfa89357c3294c85678a7de3972f13cb3ed1784d02db62",
}
GLTF_DIR = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "batch", "creation")


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def find_chx(name):
    for root in lxj_sources.extraction_roots():
        for sub in ("motion_sources", "sources", ""):
            candidate = os.path.join(root, sub, name) if sub else os.path.join(root, name)
            if os.path.isfile(candidate):
                return candidate
    for candidate in (os.path.join(lxj_sources.RESEARCH_EXTRACTED, "Character", name),
                      os.path.join(lxj_sources.LEGACY_STUDY, "resources", "chx", name)):
        if os.path.isfile(candidate):
            return candidate
    return None


def chx_motion_list(path):
    """First *MOD_FILE_NAME section's motion list (1-based slot order), lower-case names."""
    text = open(path, "rb").read().decode("gbk", "replace")
    motions = []
    started = False
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("*MOD_FILE_NAME"):
            if started:
                break
            started = True
            continue
        if started and line.lower().endswith(".anm"):
            motions.append(line.lower())
    return motions


def cloth_bones_used(mod_path):
    """(bones by name, sorted cloth-bone names referenced by any mesh block's weights).

    LXJ-780: a `_lod2` mod can hold several mesh objects (23250_lod2.mod: the 68-tri proxy m_kirin2
    plus the 1012-tri armor M_Kinrin). The cloth chains are weighted by the armor mesh, so the union
    over every mesh block is used instead of meshes[0].
    """
    objects = exporter.parse_mod(mod_path)
    by_index = {o["index"]: o for o in objects if o["marker"] == exporter.MOD_BONE_MARKER}
    used = set()
    for mesh in [o for o in objects if o["marker"] == exporter.MOD_MESH_MARKER]:
        for record in mesh["bone_records"]:
            bone = by_index.get(record[0])
            if bone and bone["name"].startswith("Bone") and not bone["name"].startswith("Bone_"):
                used.add(bone["name"])
    return {o["name"]: o for o in by_index.values()}, sorted(used)


def rest_quat(bone):
    """Client bind local rotation as the ANM quaternion convention (-axis*sin(a/2), cos(a/2))."""
    node_tm = bone["node_tm"]
    angle, axis = node_tm[0], node_tm[4:7]
    length = math.sqrt(sum(v * v for v in axis)) or 1.0
    s, c = math.sin(angle / 2.0), math.cos(angle / 2.0)
    return (-axis[0] / length * s, -axis[1] / length * s, -axis[2] / length * s, c)


def quat_angle(q1, q2):
    dot = abs(sum(a * b for a, b in zip(q1, q2)))
    n1 = math.sqrt(sum(a * a for a in q1))
    n2 = math.sqrt(sum(a * a for a in q2))
    if n1 < 1e-12 or n2 < 1e-12:
        return 0.0
    return 2.0 * math.degrees(math.acos(min(1.0, dot / (n1 * n2))))


def check_source_motion(stem, bones_by_name, cloth):
    problems = []
    path = lxj_sources.sources.anm(stem)
    if not path:
        return ["source motion %s.anm not found (run py Tools/extract_character_sources.py)" % stem], 0.0
    digest = sha256_file(path)
    if digest != SHA256[stem]:
        problems.append("%s sha256 %s != expected %s" % (stem, digest[:16], SHA256[stem][:16]))
    tracks = exporter.parse_anm(path)
    worst = 0.0
    for name in cloth:
        track = tracks.get(name)
        if not track or not track["rotations"]:
            continue
        reference = rest_quat(bones_by_name[name])
        for _, q in track["rotations"]:
            worst = max(worst, quat_angle(q, reference))
    if worst > CLOTH_LIMIT_DEG:
        problems.append("%s cloth-bone rotation %.1f deg off bind (limit %.0f)" % (stem, worst, CLOTH_LIMIT_DEG))
    return problems, worst


def read_accessor(gltf, blob, index):
    accessor = gltf["accessors"][index]
    view = gltf["bufferViews"][accessor["bufferView"]]
    start = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    if accessor["type"] != "VEC4" or accessor["componentType"] != 5126:
        raise ValueError("expected VEC4 float accessor")
    stride = view.get("byteStride", 16)
    values = []
    for i in range(accessor["count"]):
        values.append(struct.unpack_from("<4f", blob, start + i * stride))
    return values


def check_gltf(gltf_stem, cloth_names, problems):
    path = os.path.join(GLTF_DIR, gltf_stem + ".gltf")
    if not os.path.isfile(path):
        problems.append("%s.gltf missing" % gltf_stem)
        return 0, 0.0
    gltf = json.load(open(path, encoding="utf-8"))
    blob = open(os.path.join(GLTF_DIR, gltf_stem + ".bin"), "rb").read()
    names = [a.get("name") for a in gltf.get("animations", [])]
    if names != list(BASE_CLIPS):
        problems.append("%s clips %s != %s" % (gltf_stem, names, list(BASE_CLIPS)))
    nodes = gltf["nodes"]
    # Only the cloth chains the base mesh actually weights (the armor's skirt bones vs the w_hair01
    # rig's wider Bone* set, which also carries hair bones with their own rest).
    cloth_nodes = {i for i, n in enumerate(nodes) if n.get("name", "") in cloth_names}
    worst = 0.0
    clips_ok = 0
    for animation in gltf.get("animations", []):
        clip_worst = 0.0
        channels = 0
        for channel in animation.get("channels", []):
            if channel["target"].get("path") != "rotation":
                continue
            node = channel["target"]["node"]
            if node not in cloth_nodes:
                continue
            channels += 1
            bind = nodes[node].get("rotation", [0.0, 0.0, 0.0, 1.0])
            output = animation["samplers"][channel["sampler"]]["output"]
            for q in read_accessor(gltf, blob, output):
                clip_worst = max(clip_worst, quat_angle(q, bind))
        if channels == 0:
            problems.append("%s %s has no cloth-bone rotation channels" % (gltf_stem, animation.get("name")))
        elif clip_worst > CLOTH_LIMIT_DEG:
            problems.append("%s %s cloth-bone rotation %.1f deg off bind (limit %.0f)"
                            % (gltf_stem, animation.get("name"), clip_worst, CLOTH_LIMIT_DEG))
        else:
            clips_ok += 1
        worst = max(worst, clip_worst)
    return clips_ok, worst


def main():
    problems = []
    slots_ok = 0
    for sex, chx_name in (("male", "man.chx"), ("female", "woman.chx")):
        path = find_chx(chx_name)
        if not path:
            problems.append("%s not found" % chx_name)
            continue
        motions = chx_motion_list(path)
        for clip, stem in SOURCES[sex].items():
            slot = SLOTS[clip]
            if len(motions) < slot or motions[slot - 1] != stem + ".anm":
                got = motions[slot - 1] if len(motions) >= slot else "<missing>"
                problems.append("%s slot %d is %s, expected %s.anm" % (chx_name, slot, got, stem))
            else:
                slots_ok += 1
        print("  %s: %s (%s slots)" % (chx_name, os.path.basename(path), len(motions)))

    cloth_counts = {}
    cloth_sets = {}
    sex_max = {}
    seen = set()
    for sex in ("male", "female"):
        mod_path = lxj_sources.sources.mod(BASE_MODS[sex])
        if not mod_path:
            problems.append("base mod %s not found" % BASE_MODS[sex])
            continue
        bones_by_name, cloth = cloth_bones_used(mod_path)
        cloth_counts[sex] = len(cloth)
        cloth_sets[sex] = set(cloth)
        worst = 0.0
        for clip, stem in SOURCES[sex].items():
            if stem in seen:
                continue
            seen.add(stem)
            found, motion_worst = check_source_motion(stem, bones_by_name, cloth)
            problems.extend(found)
            worst = max(worst, motion_worst)
        sex_max[sex] = worst
        print("  %s cloth bones=%d source max=%.1f deg" % (sex, len(cloth), worst))

    gltf_clips = 0
    gltf_worst = 0.0
    for sex, gltf_stem in (("male", BASE_MODS["male_gltf"]), ("female", BASE_MODS["female_gltf"])):
        ok, worst = check_gltf(gltf_stem, cloth_sets.get(sex, set()), problems)
        gltf_clips += ok
        gltf_worst = max(gltf_worst, worst)
        print("  %s clips ok=%d max=%.1f deg" % (gltf_stem, ok, worst))

    if problems:
        print("CREATION_MOTIONS: FAIL %d problem(s)" % len(problems))
        for problem in problems:
            print("  " + problem)
        return 1
    print("CREATION_MOTIONS: PASS sources=%d slots=%d cloth_bones=%d/%d male_cloth_max=%.1f "
          "female_cloth_max=%.1f gltf_clips=%d gltf_cloth_max=%.1f" % (
              len(seen), slots_ok, cloth_counts.get("male", 0), cloth_counts.get("female", 0),
              sex_max.get("male", 0.0), sex_max.get("female", 0.0), gltf_clips, gltf_worst))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
