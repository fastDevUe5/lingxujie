"""Export one merged creation-preview character per male hairstyle.

The creation panel must show the chosen hairstyle immediately. The part library cannot do that as
pose followers on this engine build: every imported part gets its own USkeleton, and Python has no
way to import a mesh into an existing skeleton (NEXT-SESSION 445). So each hairstyle becomes a whole
character mesh that can simply be shown or hidden - official visibility, no cross-skeleton pose copy.

Each file is the same five source parts the creation screen dresses the character with
(body01 + hand01 + shoes01 + default garment 23250 + default shoes 27250), one hairstyle, and face01.
The face is fixed for this block; the panel's face row still only changes labels (documented).

    py Tools/export_creation_previews.py            # write 8 glTFs
    py Tools/export_creation_previews.py --check    # verify what is on disk
    py Tools/export_creation_previews.py --hair 2   # one hairstyle only
"""

import argparse
import os
import subprocess
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT, "Tools"))
import lxj_sources  # noqa: E402

OUT = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "batch", "creation_preview")
EXPORTER = os.path.join(PROJECT, "Tools", "export_mod_anim_gltf.py")

BASE_PARTS = ("m_body01", "m_hand01", "m_shoes01", "23250", "27250")
FACE = "m_face01"
HAIRS = tuple("m_hair%02d" % index for index in range(1, 9))


def output_path(hair):
    return os.path.join(OUT, hair + ".gltf")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--hair", type=int, default=None, help="1-based hairstyle index")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    hairs = [HAIRS[args.hair - 1]] if args.hair else list(HAIRS)
    if args.check:
        missing = [hair for hair in hairs if not os.path.isfile(output_path(hair))]
        print("preview glTFs present: %d/%d" % (len(hairs) - len(missing), len(hairs)))
        for hair in missing:
            print("  MISSING " + hair)
        print("RESULT: %s" % ("all present" if not missing else "incomplete"))
        return 0 if not missing else 1

    anim = lxj_sources.sources.anm("stand_default")
    if not anim:
        print("missing stand_default.anm (%s)" % lxj_sources.sources.describe())
        return 1
    os.makedirs(OUT, exist_ok=True)

    exported = 0
    for hair in hairs:
        parts = list(BASE_PARTS) + [hair, FACE]
        paths = [lxj_sources.sources.mod(part) for part in parts]
        missing = [part for part, path in zip(parts, paths) if not path]
        if missing:
            print("  %-8s MISSING %s" % (hair, ", ".join(part + ".mod" for part in missing)))
            continue
        # option A of LXJ-450: in the creation preview a hair03 character is mirrored as a whole
        # (body/garment/hands/shoes + hair/face); the flag is inert for the other hairstyles.
        command = [sys.executable, EXPORTER, paths[0], anim, output_path(hair)] + paths[1:] + [
            "--u-islands", "--mirror-whole"]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0 or "wrote " not in result.stdout:
            print("  %-8s FAILED" % hair)
            for line in (result.stdout + result.stderr).strip().splitlines()[-5:]:
                print("      %s" % line)
            continue
        exported += 1
        print("  %-8s ok  %s" % (hair, output_path(hair)))

    print("%d of %d preview(s) exported" % (exported, len(hairs)))
    return 0 if exported == len(hairs) else 1


if __name__ == "__main__":
    raise SystemExit(main())
