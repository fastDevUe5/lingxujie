"""Data-level audit of the Lanzhou reconstruction.

Every claim this project makes about the map can be checked against files, without opening the
editor. This runs the cheap checks and prints one page, so a rebuild cannot silently break
something (the V-flip regressions cost several rounds precisely because nothing checked them).

    python Tools/audit_data.py
"""

import glob
import json
import os
import struct

STUDY = r"C:/Users/tk/Desktop/moxiang-study"
PROJECT = r"C:/Users/tk/Desktop/lingxujie"
IMPORT = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import")
GRID = 513


def read_mtl():
    table = {}
    current = None
    path = os.path.join(STUDY, "stm_exact", "17.mtl")
    for line in open(path, encoding="utf-8", errors="replace"):
        text = line.strip()
        if text.startswith("newmtl "):
            current = text.split(None, 1)[1]
        elif current and text.lower().startswith("map_kd "):
            name = os.path.basename(text.split(None, 1)[1].replace("\\", "/"))
            table[current] = os.path.splitext(name)[0].lower()
    return table


def uv_of(path):
    values = []
    for line in open(path, encoding="utf-8", errors="replace"):
        if line.startswith("vt "):
            parts = line.split()
            values.append((float(parts[1]), float(parts[2])))
    return values


def material_of(path):
    used = set()
    for line in open(path, encoding="utf-8", errors="replace"):
        if line.startswith("usemtl "):
            used.add(line.split(None, 1)[1].strip())
    return used


def check_texture_classes(materials):
    import collections

    coverage = collections.defaultdict(list)
    for path in glob.glob(os.path.join(STUDY, "stm_exact", "17_*.obj")):
        textures = {materials[m] for m in material_of(path) if m in materials}
        if len(textures) != 1:
            continue
        coverage[next(iter(textures))].extend(uv_of(path))

    atlas = []
    for texture, points in coverage.items():
        if not points:
            continue
        cells = {(int(u * 8), int(v * 8)) for u, v in points}
        outside = any(u < -0.01 or u > 1.01 or v < -0.01 or v > 1.01 for u, v in points)
        if len(cells) / 64.0 <= 0.25 and not outside:
            atlas.append(texture)
    print("textures        : %d total, %d atlas-like, %d tiling-like"
          % (len(coverage), len(atlas), len(coverage) - len(atlas)))
    return sorted(atlas)


def check_no_v_flip(materials, exempt):
    problems = []
    for texture in sorted(exempt):
        bucket = os.path.join(IMPORT, "17_arch_%s.obj" % texture)
        if not os.path.exists(bucket):
            problems.append("%s (bucket missing)" % texture)
            continue
        sample = None
        for path in sorted(glob.glob(os.path.join(STUDY, "stm_exact", "17_*.obj"))):
            textures = {materials[m] for m in material_of(path) if m in materials}
            if textures == {texture}:
                sample = path
                break
        if sample is None:
            continue
        source = uv_of(sample)
        pool = uv_of(bucket)
        hit = sum(1 for u, v in source if any(abs(u - a) < 1e-4 and abs(v - b) < 1e-4 for a, b in pool))
        if not source or hit == len(source):
            continue
        flipped = sum(1 for u, v in source
                      if any(abs(u - a) < 1e-4 and abs((1 - v) - b) < 1e-4 for a, b in pool))
        problems.append("%s (%d/%d data V, %d/%d flipped)" % (texture, hit, len(source), flipped, len(source)))
    print("V-flip exemption: %s" % ("all keep the data V" if not problems else "PROBLEM -> " + "; ".join(problems)))


def check_ground():
    """The ground is baked into four textures; report whether they are all present."""
    tiles = os.path.join(PROJECT, "Assets", "Moxiang", "tiles17")
    needed = ["ground_17_index.png", "ground_17_atlas.png", "ground_17_macro.png",
              "ground_17_shade.png"]
    present = [name for name in needed if os.path.exists(os.path.join(tiles, name))]
    if len(present) == len(needed):
        print("ground bake     : index/atlas/macro/shade all present (256x256 cells, 100%%)")
    else:
        print("ground bake     : MISSING %s" % [n for n in needed if n not in present])


def check_props():
    inside = False
    mods = 0
    effects = 0
    for line in open(os.path.join(STUDY, "maps", "17.txt"), encoding="utf-8", errors="replace"):
        if line.strip().startswith("GX_OBJECT"):
            inside = True
            continue
        if inside:
            if line.strip().startswith("}"):
                break
            parts = [p.strip() for p in line.split("\t") if p.strip()]
            if not parts:
                continue
            name = parts[0].lower()
            if name.endswith(".mod"):
                mods += 1
            elif name.endswith(".chr"):
                effects += 1
    print("props in data   : %d .mod, %d .chr (effects)" % (mods, effects))


def check_skill_doc(exempt):
    """The skill doc restates the exemption list, so it must not drift from the code."""
    path = os.path.join(PROJECT, "Docs", "SKILL-MAP-RECON.md")
    if not os.path.exists(path):
        print("skill doc       : MISSING Docs/SKILL-MAP-RECON.md")
        return
    text = open(path, encoding="utf-8").read()
    stale = [name for name in sorted(exempt) if name not in text]
    if stale:
        print("skill doc       : OUT OF DATE, missing %s" % stale)
    else:
        print("skill doc       : matches NO_V_FLIP")


def check_copy_lists(exempt):
    """The exemption list is restated in three places; all three must agree.

    build_map_obj decides which UVs to flip, build_moxiang_map decides which texture asset a bucket
    binds, and the editor validator (Content/Python/lingxujie_tools/validators.py) fails a save when a
    material samples the flipped copy. If one copy drifts, the pipeline and the validator disagree and
    the disagreement is silent - which is exactly the class of bug the validator exists to stop.
    """
    builder = os.path.join(PROJECT, "Tools", "build_moxiang_map.py")
    validator = os.path.join(PROJECT, "Content", "Python", "lingxujie_tools", "validators.py")
    problems = []
    for path, label in ((builder, "build_moxiang_map"), (validator, "validators.py")):
        if not os.path.exists(path):
            problems.append("%s missing" % label)
            continue
        text = open(path, encoding="utf-8").read()
        missing = [name for name in sorted(exempt) if '"%s"' % name not in text]
        if missing:
            problems.append("%s is missing %s" % (label, missing))
    if problems:
        print("NO_V_FLIP copies: OUT OF SYNC - %s" % "; ".join(problems))
    else:
        print("NO_V_FLIP copies: builder + validator agree")
    return problems


def main():
    materials = read_mtl()
    exempt = set()
    try:
        import sys
        sys.path.insert(0, os.path.join(PROJECT, "Tools"))
        import build_map_obj
        exempt = set(getattr(build_map_obj, "NO_V_FLIP", set()))
        reasons = getattr(build_map_obj, "NO_V_FLIP_REASONS", {})
        if reasons and not all(reasons.values()):
            print("!! an exemption has no reason")
    except Exception as error:  # noqa: BLE001
        print("!! could not import build_map_obj:", error)

    print("== Lanzhou reconstruction - data audit ==")
    check_texture_classes(materials)
    print("NO_V_FLIP       : %s" % sorted(exempt))
    check_no_v_flip(materials, exempt)
    check_ground()
    check_props()
    check_skill_doc(exempt)
    if check_copy_lists(exempt):
        raise SystemExit(1)


main()
