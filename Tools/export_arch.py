"""Export every architecture model through the same pipeline as the props.

The buildings are lowercase `.mod` files like the props, so they go through `export_mod_gltf`
unchanged (mirror + winding + material table + sidecar). That keeps one exporter, one set of rules,
and preserves the model -> material-slot relationship that the OBJ merge used to flatten.

    python Tools/export_arch.py [--dry-run]
"""

import os
import subprocess
import sys

STUDY = r"C:/Users/tk/Desktop/moxiang-study"
MODELS = os.path.join(STUDY, "resources", "mod")
OUT = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/objects"
EXPORTER = r"C:/Users/tk/Desktop/lingxujie/Tools/export_mod_gltf.py"

PREFIXES = ("jp_", "store_", "nanju_", "buk_", "bukk", "stoneb", "floor_", "office",
            "roof", "pillar", "sign", "tent", "table", "wood", "cart", "case",
            "deco", "flag", "furnace", "light00", "arms", "lion", "nakyang",
            "soongsan", "sorim", "quest_", "rock", "born", "grass_002", "type3",
            "test4", "bamboo_02")


def main():
    dry = "--dry-run" in sys.argv
    stems = sorted({os.path.splitext(name)[0].lower()
                    for name in os.listdir(MODELS) if name.lower().endswith(".mod")})
    chosen = [stem for stem in stems if any(stem.startswith(p) for p in PREFIXES)]
    print("architecture candidates: %d of %d models" % (len(chosen), len(stems)))
    ok = 0
    failed = []
    for stem in chosen:
        source = os.path.join(MODELS, stem + ".mod")
        target = os.path.join(OUT, stem + ".gltf")
        if dry:
            print("  would export", stem)
            continue
        result = subprocess.run([sys.executable, EXPORTER, source, target],
                                capture_output=True, text=True)
        if result.returncode == 0:
            ok += 1
        else:
            failed.append((stem, result.stderr.strip().splitlines()[-1:]))
    print("exported %d, failed %d" % (ok, len(failed)))
    for stem, error in failed[:10]:
        print("  ", stem, error)


if __name__ == "__main__":
    main()
