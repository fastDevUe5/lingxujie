"""Export the character-creation part library: one glTF per swappable part, all on the same rig.

The creation screen needs to show a different hair style and face the moment the player picks one, so
each option has to be its own asset. Merging them (as Tools/build_character.py does for the player) would
make the hair a material slot, not something you can swap.

Parts come from the client's own character definition and its selection table:

    man.chx          M_Body01 / M_hand01 / M_shoes01         (the body the player stands in)
    char_make_options  CMID_ManHairType 1..8  -> m_hair01..08
                       CMID_ManFaceType 1..8  -> m_face01..08
    item table       24250 琛″北浜戦浘琛?-> 23250.mod, 28250 鍦熷竷闉?-> 27250.mod  (default worn set)

Bones: the face .mod files declare **no skeleton at all** (the client parents them rigidly to the head),
so they are exported with `--bones m_body01.mod`; the exporter then weights them 1.0 to Bip01 Head.
The hair files do carry the full 96-bone rig, and this tool refuses to continue unless it is identical
to the body's, because a merged rig with a different bone order would skin the part to the wrong joints.

    py Tools/export_creation_parts.py            # write the glTFs, print a table
    py Tools/export_creation_parts.py --check    # only verify what is already exported

Output goes to Assets/Moxiang/ue_import/batch/creation/ (glTF + .bin, both text/binary assets that are
git-ignored like the rest of Assets/); Tools/build_creation_parts.py imports them in the editor.
"""

import os
import subprocess
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT, "Tools"))
import lxj_sources  # noqa: E402 - the research checkout is gone; see NEXT-SESSION 439/444

OUT = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "batch", "creation")
EXPORTER = os.path.join(PROJECT, "Tools", "export_mod_anim_gltf.py")

BODY = "m_body01"
BASE_PARTS = ("m_body01", "m_hand01", "m_shoes01", "23250", "27250")
HAIR = tuple("m_hair%02d" % index for index in range(1, 9))
FACE = tuple("m_face%02d" % index for index in range(1, 9))

import export_mod_anim_gltf as exporter  # noqa: E402


def bones_of(part):
    path = lxj_sources.sources.mod(part)
    if not path:
        return None
    return [o["name"] for o in exporter.parse_mod(path)
            if o["marker"] == exporter.MOD_BONE_MARKER]


def body_centre():
    """One centre for every part, taken from body01's vertices.

    Parts are imported as separate meshes and placed at one actor transform, so they must share the
    same origin. Without --centre each export centres on its own vertices, which put the face and hair
    at the body's waist (measured 2026-12-09: bounds 102-137 vs body 39-227).
    """
    path = lxj_sources.sources.mod(BODY)
    objects = exporter.parse_mod(path) if path else []
    meshes = [item for item in objects if item["marker"] == exporter.MOD_MESH_MARKER]
    points = [point for mesh in meshes for point in mesh["positions"]]
    if not points:
        return None
    return [sum(point[i] for point in points) / len(points) for i in range(3)]


def output_path(stem):
    return os.path.join(OUT, stem + ".gltf")


def export(stem, parts, centre, bone_source=None):
    """Run the exporter for one part group; parts[0] supplies the mesh (and bones unless overridden)."""
    paths = [lxj_sources.sources.mod(part) for part in parts]
    missing = [part for part, path in zip(parts, paths) if not path]
    if missing:
        print("  %-10s MISSING %s" % (stem, ", ".join(part + ".mod" for part in missing)))
        return False
    anim = lxj_sources.sources.anm("stand_default")
    if not anim:
        print("  %-10s MISSING stand_default.anm" % stem)
        return False
    command = [sys.executable, EXPORTER, paths[0], anim, output_path(stem)] + paths[1:] + ["--u-islands"]
    if centre:
        command += ["--centre"] + ["%.6f" % value for value in centre]
    if bone_source:
        bone_path = lxj_sources.sources.mod(bone_source)
        if not bone_path:
            print("  %-10s MISSING %s.mod" % (stem, bone_source))
            return False
        command += ["--bones", bone_path]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0 or "wrote " not in result.stdout:
        print("  %-10s FAILED" % stem)
        for line in (result.stdout + result.stderr).strip().splitlines()[-6:]:
            print("      %s" % line)
        return False
    print("  %-10s ok  %s" % (stem, ", ".join(parts)))
    return True


def main(argv):
    check_only = "--check" in argv

    body_bones = bones_of(BODY)
    if not body_bones:
        print("body part missing: %s.mod (%s)" % (BODY, lxj_sources.sources.describe()))
        return 1
    print("body rig: %d bones" % len(body_bones))

    centre = body_centre()
    if not centre:
        print("body part has no vertices; cannot compute the shared centre")
        return 1
    print("shared centre (source cm): %.6f %.6f %.6f" % tuple(centre))

    # A hair part must ride the same rig; a different order would skin it to the wrong joints.
    for part in HAIR:
        bones = bones_of(part)
        if bones is None:
            print("  %-10s MISSING" % part)
            return 1
        if bones != body_bones:
            print("  %-10s rig differs from the body (%d bones vs %d) - refusing"
                  % (part, len(bones), len(body_bones)))
            return 1

    jobs = [("creation_base", BASE_PARTS, None)] + \
           [(part, (part,), None) for part in HAIR] + \
           [(part, (part,), BODY) for part in FACE]

    if check_only:
        missing = []
        for stem, _parts, _bones in jobs:
            for suffix in (".gltf", ".bin"):
                path = os.path.join(OUT, stem + suffix)
                if not os.path.exists(path):
                    missing.append(os.path.basename(path))
        if missing:
            print("missing outputs: %s" % ", ".join(missing))
            print("run py Tools/export_creation_parts.py")
            return 1
        print("%d part glTF(s) present in %s" % (len(jobs), OUT))
        return 0

    os.makedirs(OUT, exist_ok=True)
    failures = 0
    for stem, parts, bone_source in jobs:
        if not export(stem, parts, centre, bone_source):
            failures += 1

    print("")
    print("%d of %d exported" % (len(jobs) - failures, len(jobs)))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

