"""P2-02 (LXJ-715) deterministic glTF exporter for the 8 fixed-source 103 MOD props.

Pinned helper: it does not parse anything new; it calls the already verified pure-Python
103 data-side pipeline (Tools/prepare_103_props.py: material_metadata / needs_tif_v_flip /
parse_mod_objects + unique_materials, and Tools/export_mod_gltf.py build_gltf) and writes
exactly one self-contained glTF (embedded base64 buffer, multi-primitive, materials deduped
by texture stem, bake_base=False, per-model TIF->flip_v / DDS-TGA->raw).

    py Tools/original_import/export_p2_scene_gltf.py <stem> <out_dir>

Source: <research>/extracted/Map/<stem>.mod (read only). Output: <out_dir>/<stem>.gltf.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import prepare_103_props as P  # noqa: E402


def main(argv) -> int:
    if len(argv) != 3:
        print("usage: python export_p2_scene_gltf.py <stem> <out_dir>")
        return 2
    stem, out_dir = argv[1], argv[2]
    if stem not in ("login_flower00", "login_flower01", "login_flower02", "login_flower03",
                    "login_tree00", "login_light00", "20_horse_01", "20_horse_02"):
        print("P2_SCENE_EXPORT: FAILED unknown stem %s" % stem)
        return 3
    mod_path = os.path.join(P.MAP_DIR, stem + ".mod")
    records, entries = P.material_metadata(mod_path)
    stats, encoded = P.convert_model(stem, records, entries)
    # convert_model embeds the buffer and dedupes materials by texture stem; we keep bytes as is.
    out_path = Path(out_dir) / (stem + ".gltf")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("wb") as handle:
        handle.write(encoded)
    summary = {
        "stem": stem,
        "path": str(out_path),
        "sha256": hashlib.sha256(encoded).hexdigest(),
        "bytes": len(encoded),
        "vertices": stats["vertices"],
        "triangles": stats["triangles"],
        "primitive_count": stats["primitive_count"],
        "material_names": stats["material_names"],
        "material_count": len(stats["materials"]),
        "bounds_min_m": stats["bounds_min_m"],
        "bounds_max_m": stats["bounds_max_m"],
        "flip_v": P.needs_tif_v_flip(records),
    }
    print("P2_SCENE_EXPORT: OK %s %s" % (stem, json.dumps(summary, sort_keys=True)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
