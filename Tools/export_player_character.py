"""Export the current player character (LXJ-487) from the fixed client extraction.

The old player glTF (2026-11-29) was exported before the exporter fixes that make extra
parts (garments, hands, shoes, hair, face) skin correctly; its imported SK_Man renders as an
exploded heap in PIE.  This re-exports the same seven parts with the current exporter and the
current fixed-client clips into a new namespace that Tools/build_player_character.py imports.

    py Tools/export_player_character.py

Output: Assets/Moxiang/ue_import/character_current/m_character_stand.gltf (+ .bin)
Expected tail: PLAYER_CHARACTER_EXPORT: PASS ...
"""

import glob
import hashlib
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


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def clip_path(name):
    """Project store/extraction first, then the fixed research extraction (read-only)."""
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


def main():
    parts = []
    for part in PARTS:
        path = lxj_sources.sources.mod(part)
        if not path:
            raise SystemExit("missing part %s.mod (%s)" % (part, lxj_sources.sources.describe()))
        parts.append(path)
    clips = []
    for clip in CLIPS:
        path = clip_path(clip)
        if not path:
            raise SystemExit("missing clip %s.anm" % clip)
        clips.append(path)

    os.makedirs(OUT_DIR, exist_ok=True)
    command = [sys.executable, EXPORTER, parts[0], ",".join(clips), OUT] + parts[1:] + ["--u-islands"]
    result = subprocess.run(command, capture_output=True, text=True)
    print(result.stdout.strip())
    if result.stderr.strip():
        print(result.stderr.strip())
    if result.returncode != 0 or "wrote " not in result.stdout:
        print("PLAYER_CHARACTER_EXPORT: FAIL")
        return 1
    binary = os.path.splitext(OUT)[0] + ".bin"
    for clip, path in zip(CLIPS, clips):
        print("clip %-14s %s" % (clip, path))
    for part, path in zip(PARTS, parts):
        print("part %-14s %s" % (part, path))
    print("gltf_sha256: %s" % sha256(OUT))
    print("bin_sha256 : %s" % sha256(binary))
    print("PLAYER_CHARACTER_EXPORT: PASS (%s)" % OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
