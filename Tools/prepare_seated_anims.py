"""LXJ-596/602: export the seated player motions on the CN2025 creation rig.

The stool seats use the chair-sit clips (m298 / w298; LXJ-602: m290/m294 are not chair
poses).  The centre aisle seat is on the floor and uses the cross-legged sit clips
(m037 / w037, static pose; actor Z = bottom of the posed mesh).  This script extracts those
clips from the fixed CN2025 Character.pak and exports them with the same parts/rig/centre
as the creation base, so the resulting glTF skeletons match SK_CreationBase_Skeleton /
SK_CreationBaseW_Skeleton.

    py Tools/prepare_seated_anims.py
    bash Tools/uepy.sh Tools/build_seated_anims.py     # imports onto the existing skeletons

Outputs (not tracked): Saved/scratch/seat_anim/seated_male.gltf/.bin and seated_female.gltf/.bin.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import export_creation_parts as ecp  # noqa: E402
import extract_character_sources as ecs  # noqa: E402
import lxj_sources  # noqa: E402

OUT = os.path.join(ROOT, "Saved", "scratch", "seat_anim")
MALE_CLIPS = ["m290", "m294", "m298", "m136", "m037"]
FEMALE_CLIPS = ["w290", "w294", "w298", "w037"]


def extract_clips():
    os.makedirs(OUT, exist_ok=True)
    names = [c + ".anm" for c in MALE_CLIPS + FEMALE_CLIPS]
    pak = ecs.newest_pak()
    matches, meta = ecs.walk_pak(pak, names)
    for name in names:
        entries = matches.get(name, [])
        if not entries:
            raise SystemExit("missing %s in %s" % (name, pak))
        payload = entries[-1]["payload"]
        if len(payload) < 100 or payload[:4] != b"\x01\x00\x00\x00":
            raise SystemExit("invalid payload header for %s" % name)
        with open(os.path.join(OUT, name), "wb") as handle:
            handle.write(payload)
    print("SEATED_ANIMS extracted %d clip(s) from %s (walked=%d)" % (
        len(names), meta["pak"], meta["walked"]))


def export_sex(sex, clips, stem):
    manifest = ecp.load_manifest()
    profile = manifest["libraries"][sex]
    parts = profile["base_parts"]
    paths = [lxj_sources.sources.mod(part) for part in parts]
    if any(not p for p in paths):
        raise SystemExit("missing base part for %s" % sex)
    rig_path = lxj_sources.sources.mod(profile["rig"])
    centre = ecp.body_centre(profile.get("centre_part") or parts[0])
    files = [os.path.join(OUT, c + ".anm") for c in clips]
    out = os.path.join(OUT, stem + ".gltf")
    cmd = [sys.executable, ecp.EXPORTER, paths[0], ",".join(files), out] + paths[1:] + [
        "--mirror-x", "--no-part-mirror", "--clip-names", ",".join(clips)]
    if rig_path:
        cmd += ["--rig", rig_path]
    if centre:
        cmd += ["--centre"] + ["%.6f" % v for v in centre]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr[-2000:])
        raise SystemExit("export failed for %s" % sex)
    print("SEATED_ANIMS %s parts=%s rig=%s centre=%s clips=%s" % (
        sex, parts, rig_path, centre, clips))


def main():
    extract_clips()
    export_sex("male", MALE_CLIPS, "seated_male")
    export_sex("female", FEMALE_CLIPS, "seated_female")
    print("SEATED_ANIMS: PASS")


if __name__ == "__main__":
    main()
