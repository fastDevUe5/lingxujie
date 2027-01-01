"""LXJ-596/602/603/770: export the select-stage player motions on the CN2025 creation rig.

The select-stage standpoints use the SelN families of man.chx / woman.chx.  luna-plus
CharSelect.cpp + Motion.h (same engine family) define them per standpoint:
  Before (idle loop on arrival) -> After (transition when the character is selected)
  -> AfterStop (selected base loop) ; Back (transition when deselected) -> Before.
The old Motion.h numbering maps standpoint 1..4 to 290/294/298/302 and standpoint 5 to
37/42/2/40; the fixed pak carries the same numbers for both sexes (slot i -> mNNN.anm /
wNNN.anm, slot 121 is null.anm):
  seat0 m290->m291->m292 / m293 ; seat1 m294->m295->m296 / m297 ;
  seat2 m298->m299->m300 / m301 ; seat3 m302->m303->m304 / m305 ;
  seat4 m041->m042->m002 / m040  (female: the same numbers with a w prefix).
LXJ-783: the Sel5 Before clip is m041/w041 (60-frame 2.0 s loop, upright cross-legged sit with the
hands on the knees) as man.chx slot 41 -> m041.anm; m037/w037 belongs to a separate 37/38/39 sit
family (bowed head, hands together in the lap): m041 end -> m042 start is 0.01 deg continuous, while
m040 end -> m037 start is 90.5 deg off (w040 -> w037 174 deg).  m037/w037 stay listed as earlier
candidates so the already imported assets remain covered.
Native ANM decode measured (LXJ-770): Before = 150 frames @30fps (5.03 s) loops
(Sel5 = 60 frames, 2.0 s), After 1.0-1.9 s, AfterStop 1.7 s (Sel5 0.8 s), Back 0.83-1.57 s;
the end pose of each clip is the start pose of the next one (a pose-continuous machine).
This script extracts those clips from the fixed CN2025 Character.pak and exports them
with the same parts/rig/centre as the creation base, so the resulting glTF skeletons
match SK_CreationBase_Skeleton / SK_CreationBaseW_Skeleton.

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
# LXJ-770: the five SelN families (Before/After/AfterStop/Back) + the earlier candidates
# (m288/m136/w288) kept so the already imported assets stay listed.
MALE_CLIPS = [
    "m288", "m136",
    "m290", "m291", "m292", "m293",
    "m294", "m295", "m296", "m297",
    "m298", "m299", "m300", "m301",
    "m302", "m303", "m304", "m305",
    "m041", "m037", "m042", "m002", "m040",
]
FEMALE_CLIPS = [
    "w288",
    "w290", "w291", "w292", "w293",
    "w294", "w295", "w296", "w297",
    "w298", "w299", "w300", "w301",
    "w302", "w303", "w304", "w305",
    "w041", "w037", "w042", "w002", "w040",
]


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
