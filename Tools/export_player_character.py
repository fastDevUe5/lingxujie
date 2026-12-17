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

    py Tools/export_player_character.py

Output: Assets/Moxiang/ue_import/character_current/m_character_stand.gltf (+ .bin)
Expected tail: PLAYER_CHARACTER_EXPORT: PASS ...
"""

import hashlib
import json
import os
import subprocess
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(PROJECT, "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import lxj_sources  # noqa: E402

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


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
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

    os.makedirs(OUT_DIR, exist_ok=True)
    command = [sys.executable, EXPORTER, parts[0], ",".join(clips), OUT] + parts[1:] + \
        ["--u-islands", "--clip-names", ",".join(CLIPS)]
    result = subprocess.run(command, capture_output=True, text=True)
    print(result.stdout.strip())
    if result.stderr.strip():
        print(result.stderr.strip())
    if result.returncode != 0 or "wrote " not in result.stdout:
        print("PLAYER_CHARACTER_EXPORT: FAIL")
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
    raise SystemExit(main())
