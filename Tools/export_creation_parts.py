"""Export the character-creation part libraries: one glTF per swappable part, all on the sex's rig.

The creation screen swaps hair and face live, so each option is its own asset. Parts come from the
part manifest that Tools/creation_part_lists.py derives from the fixed client:

    Assets/UI/character_creation_parts.json
        male    base m_body01+hand01+shoes01+23250+27250, 8 hair m_hair01..05/m_hair_11..13, 8 faces
        female  base w_body01+hand01+shoes01+w23250+w27250, 8 hair w_hair01..05/w_hair_11..13,
                8 faces w_face01..08

The creation base carries the 7 stance clips (stand_default + the six weapon stances) taken from the
character's own motion list (LXJ-515: man.chx/woman.chx slots 1 and 4..9, exported as m001/m004..009
and w001/w004..009 and renamed back with --clip-names). LXJ-587 adds the world player's other three
clips to the same base: walk_default/run_default (slots 2/3: m002/w002, m003/w003) and the sword swing
m_gum_01 (slot 282: m_gum_01/w_gum_01), so the world player can show the creation base without a
second skeleton. The female
body mod declares its 96-bone rig twice (192 bone entries, weights reference the second chain), so
the female base is exported onto the 96-bone female rig with the exporter's --rig re-index. Faces
declare no skeleton and use --bones <rig>; hair files carry the 96-bone rig and must match it.

    py Tools/export_creation_parts.py                       # export both libraries
    py Tools/export_creation_parts.py --library female      # only the female library
    py Tools/export_creation_parts.py --library male --only m_hair_11,m_hair_12,m_hair_13
    py Tools/export_creation_parts.py --library all --check # verify what is already exported

Output goes to Assets/Moxiang/ue_import/batch/creation/ (glTF tracked text + git-ignored .bin);
Tools/build_creation_parts.py imports them through the official Interchange path.
"""

import glob
import json
import os
import subprocess
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT, "Tools"))
import lxj_sources  # noqa: E402

OUT = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "batch", "creation")
MANIFEST = os.path.join(PROJECT, "Assets", "UI", "character_creation_parts.json")
EXPORTER = os.path.join(PROJECT, "Tools", "export_mod_anim_gltf.py")

# The creation base carries every weapon stance. The client switches the creation motion with
# ChangeMotion(eMotion_Battle_Gum_Standard + weapon) and the weapon options are
# 剑/拳/刀/枪/弓/暗器; the clips' own names give the matching stance.
STANCE_CLIPS = ("stand_default", "stand_gum", "stand_kwon", "stand_do", "stand_chang",
                "stand_gung", "stand_amki")
# LXJ-587: the world player's walk/run/sword clips, exported onto the same creation-base skeleton.
WORLD_CLIPS = ("walk_default", "run_default", "m_gum_01")
BASE_CLIPS = STANCE_CLIPS + WORLD_CLIPS
PART_CLIPS = ("stand_default",)

# LXJ-515: the base's clips are the character's own motion-list entries, NOT the stand_*.anm files
# in Titan.pak. Those belong to the scaled Titan model and their cloth-helper-bone keys are
# 136-141 deg (max 180) away from the 96-bone bind, which folds 23000's robe chains into a spike.
# man.chx / woman.chx list 466 motion slots (MotionNum = 1-based slot); slot 1 is the default
# stand (ChangeMotion(1)) and slots 4..9 are eMotion_Battle_Gum_Standard + 0..5 in weapon-row order
# 剑/拳/刀/枪/弓/暗器 (m005 is the raised-fist guard, m009 the throwing pose; slots 10..15 are the
# six walks and 16..21 the six runs). Each of these has cloth-bone keys within 26/44 deg of bind.
# The slot numbers are measured from the man.chx/woman.chx list order and the pak entry numbers
# (m001=Character.pak #2813 .. m009=#2821, w001=#4847 .. w009=#4855); Tools/creation_motions_check.py
# gates the sources and the exported glTF on that compatibility.
STANCE_MOTION_SOURCES = {
    "male": {"stand_default": "m001", "stand_gum": "m004", "stand_kwon": "m005", "stand_do": "m006",
             "stand_chang": "m007", "stand_gung": "m008", "stand_amki": "m009",
             "walk_default": "m002", "run_default": "m003", "m_gum_01": "m_gum_01"},
    "female": {"stand_default": "w001", "stand_gum": "w004", "stand_kwon": "w005", "stand_do": "w006",
               "stand_chang": "w007", "stand_gung": "w008", "stand_amki": "w009",
               "walk_default": "w002", "run_default": "w003", "m_gum_01": "w_gum_01"},
}

import export_mod_anim_gltf as exporter  # noqa: E402


def load_manifest():
    if not os.path.exists(MANIFEST):
        raise SystemExit("missing %s; run py Tools/creation_part_lists.py --write" % MANIFEST)
    with open(MANIFEST, encoding="utf-8") as handle:
        return json.load(handle)


def library_jobs(profile):
    """One export profile per manifest library: base, hair and face jobs with their rig rules."""
    base_rig = profile.get("base_rig") or None
    sex = "female" if profile["base_stem"] == "creation_base_w" else "male"
    jobs = [{"stem": profile["base_stem"], "parts": tuple(profile["base_parts"]),
             "clips": BASE_CLIPS, "bones": None, "rig": base_rig,
             "motions": STANCE_MOTION_SOURCES[sex]}]
    for part in profile["hair"]:
        jobs.append({"stem": part, "parts": (part,), "clips": PART_CLIPS, "bones": None, "rig": None})
    for part in profile["face"]:
        jobs.append({"stem": part, "parts": (part,), "clips": PART_CLIPS,
                     "bones": profile["rig"], "rig": None})
    return jobs


def bone_names(part):
    """Unique bone names in declaration order; None when the .mod does not exist."""
    path = lxj_sources.sources.mod(part)
    if not path:
        return None
    names = []
    for item in exporter.parse_mod(path):
        if item["marker"] == exporter.MOD_BONE_MARKER and item["name"] not in names:
            names.append(item["name"])
    return names


def body_centre(part):
    """One centre for every part, taken from the body part's vertices (shared actor origin)."""
    path = lxj_sources.sources.mod(part)
    objects = exporter.parse_mod(path) if path else []
    meshes = [item for item in objects if item["marker"] == exporter.MOD_MESH_MARKER]
    points = [point for mesh in meshes for point in mesh["positions"]]
    if not points:
        return None
    return [sum(point[i] for point in points) / len(points) for i in range(3)]


def output_path(stem):
    return os.path.join(OUT, stem + ".gltf")


def clip_path(name):
    """Project extraction first, then the fixed research extraction (read-only)."""
    found = lxj_sources.sources.anm(name)
    if found:
        return found
    research = os.path.join(lxj_sources.LEGACY_STUDY, "extracted")
    matches = []
    for root in sorted(glob.glob(os.path.join(research, "*"))):
        candidate = os.path.join(root, name + ".anm")
        if os.path.isfile(candidate):
            matches.append(candidate)
    if len(matches) == 1:
        return matches[0]
    if not matches:
        return None
    raise SystemExit("ambiguous clip %s: %s" % (name, matches))


def gltf_animation_names(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    return [animation.get("name") for animation in data.get("animations", [])]


def export(job, centre):
    stem = job["stem"]
    parts = job["parts"]
    clips = job["clips"]
    paths = [lxj_sources.sources.mod(part) for part in parts]
    missing = [part for part, path in zip(parts, paths) if not path]
    if missing:
        print("  %-14s MISSING %s" % (stem, ", ".join(part + ".mod" for part in missing)))
        return False
    # LXJ-515: base jobs take their stance clips (and LXJ-587 the world walk/run/sword clips) from the
    # character's own motion list (slot stems in STANCE_MOTION_SOURCES) and keep the logical clip names
    # with --clip-names; part jobs keep the
    # single stand_default clip as before.
    motions = job.get("motions")
    if motions:
        anims = [lxj_sources.sources.anm(motions[clip]) for clip in clips]
        missing_clips = [motions[clip] + ".anm" for clip, path in zip(clips, anims) if not path]
    else:
        anims = [clip_path(clip) for clip in clips]
        missing_clips = [clip + ".anm" for clip, path in zip(clips, anims) if not path]
    if missing_clips:
        print("  %-14s MISSING %s" % (stem, ", ".join(missing_clips)))
        return False
    # LXJ-512: the creation parts keep their authored UVs (no --u-islands: the per-island U mirror
    # was a texture-only patch for the mirrored display) and are reflected across X at export time
    # (--mirror-x) so UE shows them in the client's own left/right. --no-part-mirror disables the
    # hair03-only internal mirror chain; the whole part is reflected uniformly instead.
    command = [sys.executable, EXPORTER, paths[0], ",".join(anims), output_path(stem)] + \
              paths[1:] + ["--mirror-x", "--no-part-mirror"]
    if motions:
        command += ["--clip-names", ",".join(clips)]
    if centre:
        command += ["--centre"] + ["%.6f" % value for value in centre]
    if job["bones"]:
        bone_path = lxj_sources.sources.mod(job["bones"])
        if not bone_path:
            print("  %-14s MISSING %s.mod (bones)" % (stem, job["bones"]))
            return False
        command += ["--bones", bone_path]
    if job["rig"]:
        rig_path = lxj_sources.sources.mod(job["rig"])
        if not rig_path:
            print("  %-14s MISSING %s.mod (rig)" % (stem, job["rig"]))
            return False
        command += ["--rig", rig_path]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0 or "wrote " not in result.stdout:
        print("  %-14s FAILED" % stem)
        for line in (result.stdout + result.stderr).strip().splitlines()[-6:]:
            print("      %s" % line)
        return False
    names = gltf_animation_names(output_path(stem))
    if names != list(clips):
        print("  %-14s FAILED clips in glTF: %s (expected %s)" % (stem, names, list(clips)))
        return False
    if job["rig"]:
        for line in result.stdout.splitlines():
            if line.startswith("rig from "):
                print("  %-14s %s" % (stem, line))
    print("  %-14s ok  %s  clips=%s" % (stem, ", ".join(parts), ",".join(names)))
    return True


def option_value(argv, name):
    if name not in argv:
        return None
    index = argv.index(name)
    if index + 1 >= len(argv):
        raise SystemExit("%s needs a value" % name)
    return argv[index + 1]


def main(argv):
    check_only = "--check" in argv
    wanted_library = option_value(argv, "--library") or "all"
    only_value = option_value(argv, "--only")
    only = {item.strip() for item in only_value.split(",") if item.strip()} if only_value else set()

    manifest = load_manifest()
    libraries = manifest["libraries"]
    if wanted_library == "all":
        selected = list(libraries)
    elif wanted_library in libraries:
        selected = [wanted_library]
    else:
        print("unknown library %r (choose male, female or all)" % wanted_library)
        return 2

    jobs = []
    centres = {}
    for sex in selected:
        profile = libraries[sex]
        rig_bones = bone_names(profile["rig"])
        if not rig_bones:
            print("%s: rig %s missing (%s)" % (sex, profile["rig"], lxj_sources.sources.describe()))
            return 1
        print("%s rig: %s (%d bones)" % (sex, profile["rig"], len(rig_bones)))
        # LXJ-511: the base mesh is [dress, hand, shoes] (the dress replaces the Body part in the
        # client), but the shared centre must stay the body part's so the already-imported hair/face
        # follower parts keep the same pivot.
        centre_part = profile.get("centre_part") or profile["base_parts"][0]
        centre = body_centre(centre_part)
        if not centre:
            print("%s: centre part %s has no vertices" % (sex, centre_part))
            return 1
        centres[sex] = centre
        print("%s shared centre (source cm): %.6f %.6f %.6f" % ((sex,) + tuple(centre)))
        # A hair part must ride the same rig; a different bone order would skin it to the wrong joints.
        for part in profile["hair"]:
            bones = bone_names(part)
            if bones is None:
                print("  %-14s MISSING" % part)
                return 1
            if bones != rig_bones:
                print("  %-14s rig differs from %s (%d bones vs %d) - refusing"
                      % (part, profile["rig"], len(bones), len(rig_bones)))
                return 1
        for job in library_jobs(profile):
            job["library"] = sex
            job["centre"] = centre
            jobs.append(job)

    known = {job["stem"] for job in jobs}
    unknown_only = sorted(only - known)
    if unknown_only:
        print("--only names not in the selected libraries: %s" % ", ".join(unknown_only))
        return 2
    if only:
        jobs = [job for job in jobs if job["stem"] in only]

    if check_only:
        missing = []
        wrong_clips = []
        for job in jobs:
            for suffix in (".gltf", ".bin"):
                path = os.path.join(OUT, job["stem"] + suffix)
                if not os.path.exists(path):
                    missing.append(os.path.basename(path))
            gltf = output_path(job["stem"])
            if os.path.exists(gltf):
                names = gltf_animation_names(gltf)
                if names != list(job["clips"]):
                    wrong_clips.append("%s: %s != %s" % (job["stem"], names, list(job["clips"])))
        if missing:
            print("missing outputs: %s" % ", ".join(missing))
            print("run py Tools/export_creation_parts.py --library %s" % wanted_library)
            return 1
        if wrong_clips:
            print("wrong animation clips: %s" % "; ".join(wrong_clips))
            return 1
        for sex in selected:
            base_stem = libraries[sex]["base_stem"]
            if os.path.exists(output_path(base_stem)):
                print("%s clips: %s" % (base_stem, ", ".join(gltf_animation_names(output_path(base_stem)))))
        print("%d part glTF(s) present in %s" % (len(jobs), OUT))
        return 0

    os.makedirs(OUT, exist_ok=True)
    failures = 0
    for job in jobs:
        if not export(job, job["centre"]):
            failures += 1

    print("")
    print("%d of %d exported" % (len(jobs) - failures, len(jobs)))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
