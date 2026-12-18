"""Export the current player character (LXJ-487) from the fixed client extraction.

The old player glTF (2026-11-29) was exported before the exporter fixes that make extra
parts (garments, hands, shoes, hair, face) skin correctly; its imported SK_Man renders as an
exploded heap in PIE.  This re-exports the same seven parts with the current exporter and the
current fixed-client clips into a new namespace that Tools/build_player_character.py imports.

LXJ-516: the four clips are the character's own motion-list entries (man.chx / Character.pak),
not the scaled Titan model's stand_*.anm family. The Titan stand_default/walk_default/run_default
carry a ~1.4 m root translation offset and cloth-bone keys 136-141 deg off the 96-bone bind;
slot 1/2/3 of man.chx are the default stand/walk/run (m001/m002/m003, Character.pak #2813..2815)
and slot 282 is the sword motion m_gum_01 (Character.pak #3684). --clip-names keeps the glTF
animation names (and so the SK_Man<clip> asset names) unchanged.

LXJ-519: the same seven parts are now exported like the creation parts (LXJ-512): reflected
across X (--mirror-x) with the authored UVs (no --u-islands; the per-island U mirror was only
a patch for the mirrored display) and --no-part-mirror.  The unmirrored export displayed the
player as the client's mirror image and put bone Bone_R on the wrong side, so one bone-local
sword mesh could not serve both the mirrored creation rig and the world player.

    py Tools/export_player_character.py
    py Tools/export_player_character.py --check   # mirrored glTF == S * raw build, authored UVs

Output: Assets/Moxiang/ue_import/character_current/m_character_stand.gltf (+ .bin)
Expected tail: PLAYER_CHARACTER_EXPORT: PASS ... / PLAYER_CHARACTER_CHECK: PASS ...
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(PROJECT, "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import export_creation_weapons as weapon_export  # noqa: E402 - mirror_problems (LXJ-519)
import lxj_sources  # noqa: E402
import replica_model_gltf as replica  # noqa: E402

OUT_DIR = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "character_current")
OUT = os.path.join(OUT_DIR, "m_character_stand.gltf")
EXPORTER = os.path.join(TOOLS, "export_mod_anim_gltf.py")

PARTS = ("m_body01", "m_hair01", "m_face01", "m_hand01", "m_shoes01", "23250", "27250")
CLIPS = ("stand_default", "walk_default", "run_default", "m_gum_01")
# man.chx slot -> Character.pak file: 1 stand, 2 walk, 3 run (default, unarmed), 282 m_gum_01.
CLIP_MOTIONS = {
    "stand_default": "m001",
    "walk_default": "m002",
    "run_default": "m003",
    "m_gum_01": "m_gum_01",
}
# LXJ-519: X mirror + authored UVs (no --u-islands), matching the creation parts (LXJ-512).
EXPORT_FLAGS = ["--mirror-x", "--no-part-mirror"]
RAW_FLAGS = ["--no-part-mirror"]


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def resolve_inputs():
    parts = []
    for part in PARTS:
        path = lxj_sources.sources.mod(part)
        if not path:
            raise SystemExit("missing part %s.mod (%s)" % (part, lxj_sources.sources.describe()))
        parts.append(path)
    clips = []
    for clip in CLIPS:
        stem = CLIP_MOTIONS[clip]
        path = lxj_sources.sources.anm(stem)
        if not path:
            raise SystemExit("missing motion %s.anm for clip %s (run py Tools/extract_character_sources.py)"
                             % (stem, clip))
        if os.path.basename(path).lower() != stem + ".anm":
            raise SystemExit("clip %s resolved to %s, expected %s.anm" % (clip, path, stem))
        clips.append(path)
    return parts, clips


def run_exporter(parts, clips, out_gltf, flags):
    command = [sys.executable, EXPORTER, parts[0], ",".join(clips), out_gltf] + parts[1:] + \
        flags + ["--clip-names", ",".join(CLIPS)]
    result = subprocess.run(command, capture_output=True, text=True)
    return result


def load_pair(gltf_path):
    with open(gltf_path, encoding="utf-8") as handle:
        gltf = json.load(handle)
    with open(os.path.splitext(gltf_path)[0] + ".bin", "rb") as handle:
        blob = handle.read()
    return gltf, blob


def uv_identical(raw_gltf, raw_blob, gltf, blob):
    """TEXCOORD_0 values must be untouched by the mirror: the export keeps the authored UVs."""
    seen = set()
    for mesh_raw, mesh in zip(raw_gltf.get("meshes", []), gltf.get("meshes", [])):
        for prim_raw, prim in zip(mesh_raw["primitives"], mesh["primitives"]):
            index_raw = prim_raw["attributes"].get("TEXCOORD_0")
            index = prim["attributes"].get("TEXCOORD_0")
            if index_raw is None or index is None or index_raw in seen:
                continue
            seen.add(index_raw)
            values_raw, _n_raw = replica.accessor_values(raw_gltf, raw_blob, index_raw)
            values, _n = replica.accessor_values(gltf, blob, index)
            if values_raw != values:
                return False
    return True


def check():
    if not os.path.isfile(OUT) or not os.path.isfile(os.path.splitext(OUT)[0] + ".bin"):
        print("missing %s (run py Tools/export_player_character.py first)" % OUT)
        print("PLAYER_CHARACTER_CHECK: FAIL")
        return 1
    parts, clips = resolve_inputs()
    gltf, blob = load_pair(OUT)
    names = [animation.get("name") for animation in gltf.get("animations", [])]
    problems = []
    if names != list(CLIPS):
        problems.append("animations %s != %s" % (names, list(CLIPS)))
    temp = tempfile.mkdtemp(prefix="lxj519_raw_")
    try:
        raw_out = os.path.join(temp, "m_character_stand.gltf")
        result = run_exporter(parts, clips, raw_out, RAW_FLAGS)
        if result.returncode != 0 or "wrote " not in result.stdout:
            print((result.stdout + result.stderr).strip()[-800:])
            print("PLAYER_CHARACTER_CHECK: FAIL (raw build)")
            return 1
        raw_gltf, raw_blob = load_pair(raw_out)
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    mirror_issues, max_pos, max_nrm = weapon_export.mirror_problems(
        "m_character_stand", raw_gltf, raw_blob, gltf, blob)
    problems.extend(mirror_issues)
    uvs_same = uv_identical(raw_gltf, raw_blob, gltf, blob)
    if not uvs_same:
        problems.append("TEXCOORD_0 changed by the export (should stay the authored UVs)")
    for item in problems[:12]:
        print("  PROBLEM: %s" % item)
    if len(problems) > 12:
        print("  ... %d more problem(s)" % (len(problems) - 12))
    print("  mirror: err_pos=%.2e err_nrm=%.2e uvs_identical=%s" % (max_pos, max_nrm, uvs_same))
    print("PLAYER_CHARACTER_CHECK: %s (%s)" % ("PASS" if not problems else "FAIL",
                                               "mirror == S*raw, authored UVs" if not problems
                                               else "; ".join(problems)))
    return 1 if problems else 0


def main(argv):
    if "--check" in argv:
        return check()
    parts, clips = resolve_inputs()

    os.makedirs(OUT_DIR, exist_ok=True)
    result = run_exporter(parts, clips, OUT, EXPORT_FLAGS)
    print(result.stdout.strip())
    if result.stderr.strip():
        print(result.stderr.strip())
    if result.returncode != 0 or "wrote " not in result.stdout:
        print("PLAYER_CHARACTER_EXPORT: FAIL")
        return 1
    if "mirror-x:" not in result.stdout:
        print("PLAYER_CHARACTER_EXPORT: FAIL (mirror-x line missing)")
        return 1
    gltf = json.load(open(OUT, encoding="utf-8"))
    names = [animation.get("name") for animation in gltf.get("animations", [])]
    if names != list(CLIPS):
        print("PLAYER_CHARACTER_EXPORT: FAIL glTF animations %s != %s" % (names, list(CLIPS)))
        return 1
    binary = os.path.splitext(OUT)[0] + ".bin"
    for clip, path in zip(CLIPS, clips):
        print("clip %-14s %-10s %s" % (clip, CLIP_MOTIONS[clip], path))
    for part, path in zip(PARTS, parts):
        print("part %-14s %s" % (part, path))
    print("gltf_sha256: %s" % sha256(OUT))
    print("bin_sha256 : %s" % sha256(binary))
    print("PLAYER_CHARACTER_EXPORT: PASS (%s)" % OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
