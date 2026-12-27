"""LXJ-528: land the four fixed-client map-97 placement models as static glTF + placement plan.

Sources (read-only fixed CN2025 payloads under the research area, hashes frozen below):
    extracted/Map/97.map                 map placement table (19 GX_OBJECT rows)
    extracted/Map/{fire,star_001,wood_lamp01,97_titan_mang}.chr/.mod/.anm
                                         the four models referenced by 97.map
Project textures checked (present on disk; binary assets are not committed):
    Assets/Moxiang/textures_png/{dg_lamp04,lamp_wood,lamp_wood2,skull_flame01,star_001,titanA_v3_c}.png

Outputs (text, tracked):
    Assets/Moxiang/ue_import/select_scene97/<stem>.gltf   static bind-pose glTF (embedded buffer,
                                                           duplicate material slots collapsed)
    Assets/Map/scene97/97_objects_layout.json             hashes, per-model stats/materials/ANM track
                                                           metadata, and the 19 placement rows (raw +
                                                           proposed UE transform)

The glTF export reuses the project's verified static MOD exporter (export_mod_gltf.build_gltf with
bake_base=False) and the fallback-safe parser (prepare_103_props.parse_mod_objects). Animations are
NOT exported in this card: .anm files are only summarised (track count/names/key counts). Proposed
placement transforms follow the measured map17/103 convention for location/scale (UE location
(x,-z,y), scale (sx,sz,sy)); LXJ-534 corrects the non-zero rotation yaw to 180 - degrees(angle):
the fixed Executive rotation setter 0x6500fb80 writes the standard Rodrigues matrix and
0x6500f630 composes row-vector S*R*T; with the X-negated MOD glTF and UE's (x,z,y) glTF import
this gives cos(yaw) = -cos(angle), sin(yaw) = sin(angle), so actor yaw = (180 - degrees(angle)) % 360
(identical to the old +180 for angle 0; line 13 titan_mang 0.97 rad -> 124.4161 puts the animated
mantle behind the static arch Titan, line 30 star_001 -1.92 rad -> 290.0078). rotation_4 / negative
scale / flags are recorded raw.

    py Tools/prepare_select_scene97_objects.py
    py Tools/prepare_select_scene97_objects.py --check
    # -> SELECT_SCENE97_OBJECTS_PREPARE: PASS (4 models: fire 4v/2tri, star_001 20v/10tri, wood_lamp01 697v/62tri, 97_titan_mang 316v/208tri; 19 placements; 6 textures present)
"""

import base64
import collections
import hashlib
import json
import math
import os
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDY = os.environ.get("MOXIANG_STUDY") or r"C:\Users\tk\Desktop\moxiang-study"
MAP_DIR = os.path.join(STUDY, "extracted", "Map")
TOOLS = os.path.dirname(os.path.abspath(__file__))
GLTF_DIR = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "select_scene97")
LAYOUT_OUT = os.path.join(PROJECT, "Assets", "Map", "scene97", "97_objects_layout.json")
TEXTURE_DIR = os.path.join(PROJECT, "Assets", "Moxiang", "textures_png")

SOURCE_HASHES = {
    "97.map": "028f38f3db83232fe9116dc7881f83e71441f86fc7e158287d50926c850d4c3d",
    "fire.chr": "fb371102d009a6d585b34f6705e61b9669ef915977c82a1b6b50e6664635f3fd",
    "fire.mod": "1f49b1726f2c6f7e48fa651f502814698c240993b3f32b006ca4a80bbc973063",
    "fire.anm": "ba02223b39f099cb771afd93489c776a6c514fe30f823dad5965e715b7665b8c",
    "star_001.chr": "55550a009caca5534840955358159ba3bb37e828208435bfb33eb3290ec9193e",
    "star_001.mod": "9a0220b0c64885126a0cc24613945e1d72c32a8773b85170b19e6242fb1f162c",
    "star_001.anm": "a1ef5d15810b8d5ad31614d639cc8545a4c6dcb1c64d1e695ea41485c04d69d3",
    "wood_lamp01.chr": "b9d6a4ff128810ad8e0b826771cd4bd5c0329dcc46d53b54cd2223438283b88c",
    "wood_lamp01.mod": "326af045c47ceb251824015d3bb076b5321bf1578750b7755807eec65a83cf3b",
    "wood_lamp01.anm": "0529a3f6d6e4f70814b7150a30e79c05357705fa9a0d416a9acd8d09f25c3eea",
    "97_titan_mang.chr": "c488b1401eb438d590482c8abc6dd7adb2f79c8a74f9e8cc2f8fd05de5e0cd02",
    "97_titan_mang.mod": "6d02f8b03d64cbf2cde5d7f2ad78ea1b3c80e57f02fbfcf739bf8b99341061bd",
    "97_titan_mang.anm": "399e3a7b56862066a8e554f4095d82a32874c1c12f6114323e1a97fb1064b1c5",
}
MODELS = ("fire", "star_001", "wood_lamp01", "97_titan_mang")
EXPECTED_TEXTURES = ("dg_lamp04", "lamp_wood", "lamp_wood2", "skull_flame01", "star_001", "titana_v3_c")


def sha256_file(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def read_source(name):
    path = os.path.join(MAP_DIR, name)
    if not os.path.isfile(path):
        raise SystemExit("missing fixed-client source %s" % path)
    actual = sha256_file(path)
    if actual != SOURCE_HASHES[name]:
        raise SystemExit("%s sha256 %s != %s" % (name, actual, SOURCE_HASHES[name]))
    return open(path, "rb").read()


def build():
    for name in SOURCE_HASHES:
        read_source(name)
    if os.path.join(STUDY, "Tools") not in sys.path:
        sys.path.insert(0, os.path.join(STUDY, "Tools"))
    if TOOLS not in sys.path:
        sys.path.insert(0, TOOLS)
    from legacy_maps import parse_map  # noqa: E402
    import prepare_103_props as props_mod  # noqa: E402
    import export_mod_gltf as export_mod  # noqa: E402
    import export_mod_anim_gltf as anim_mod  # noqa: E402

    png_by_lower = {}
    if os.path.isdir(TEXTURE_DIR):
        for filename in sorted(os.listdir(TEXTURE_DIR)):
            if filename.lower().endswith(".png"):
                png_by_lower[filename[:-4].lower()] = filename

    gltf_files = {}
    models = {}
    all_textures = {}
    for stem in MODELS:
        for extension in (".mod", ".anm", ".chr"):
            read_source(stem + extension)
        mod_path = os.path.join(MAP_DIR, stem + ".mod")
        objects = props_mod.parse_mod_objects(mod_path)
        records, entries = props_mod.material_metadata(mod_path)
        # LXJ-584: select V per face group/material (TIF 1-v, TGA/DDS raw). The legacy 97
        # objects are not in the current levels, but their tracked glTFs must agree with the
        # fixed client loader and with the animated 97 exporter.
        gltf, blob = export_mod.build_gltf(objects, stem, records, bake_base=False, flip_v=None)
        old_materials = gltf.get("materials", [])
        if len(old_materials) != len(entries):
            raise SystemExit("%s: gltf materials %d != metadata entries %d"
                             % (stem, len(old_materials), len(entries)))
        # Collapse duplicate material slots by texture stem, preserving first-seen order.
        unique_entries = []
        key_to_new = {}
        old_to_new = {}
        for old_index, entry in enumerate(entries):
            key = entry["texture_stem"]
            if key not in key_to_new:
                key_to_new[key] = len(unique_entries)
                png_name = png_by_lower.get(key.lower())
                png_rel = "Assets/Moxiang/textures_png/%s" % png_name if png_name else None
                unique_entries.append({
                    "texture_stem": key,
                    "source_texture": entry["source_texture"],
                    "texture_png": png_rel,
                    "present": png_name is not None,
                    "masked": bool(entry.get("masked")),
                    "asset_hint": "/Game/Moxiang/T_LZ_97_OBJ_%s" % key.upper(),
                })
            old_to_new[old_index] = key_to_new[key]
        new_materials = []
        for new_index, entry in enumerate(unique_entries):
            # find first old material index mapping to this new index
            old_index = next(i for i, v in old_to_new.items() if v == new_index)
            material = dict(old_materials[old_index])
            material["name"] = entry["texture_stem"]
            new_materials.append(material)
        primitive_materials = []
        for mesh in gltf.get("meshes", []):
            for primitive in mesh.get("primitives", []):
                if "material" in primitive:
                    primitive["material"] = old_to_new[primitive["material"]]
                    primitive_materials.append(unique_entries[primitive["material"]]["texture_stem"])
        gltf["materials"] = new_materials
        gltf["buffers"][0]["uri"] = "data:application/octet-stream;base64," \
            + base64.b64encode(blob).decode("ascii")
        encoded = json.dumps(gltf, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode("utf-8")
        gltf_files[stem] = encoded
        primitives = gltf["meshes"][0]["primitives"] if gltf.get("meshes") else []
        position_accessors = sorted({item["attributes"]["POSITION"] for item in primitives})
        vertices = sum(gltf["accessors"][item["attributes"]["POSITION"]]["count"]
                       for item in primitives)
        triangles = sum(gltf["accessors"][item["indices"]]["count"] // 3 for item in primitives)
        lows = [min(gltf["accessors"][index]["min"][axis] for index in position_accessors)
                for axis in range(3)] if position_accessors else [0.0, 0.0, 0.0]
        highs = [max(gltf["accessors"][index]["max"][axis] for index in position_accessors)
                 for axis in range(3)] if position_accessors else [0.0, 0.0, 0.0]
        tracks = anim_mod.parse_anm(os.path.join(MAP_DIR, stem + ".anm"))
        anm_tracks = []
        for name in sorted(tracks):
            track = tracks[name]
            anm_tracks.append({
                "name": name,
                "positions": len(track.get("positions", [])),
                "rotations": len(track.get("rotations", [])),
                "scales": len(track.get("scales", [])),
            })
        for entry in unique_entries:
            all_textures[entry["texture_stem"]] = {
                "name": entry["texture_stem"],
                "texture_png": entry["texture_png"],
                "present": entry["present"],
            }
        meshes = sum(1 for item in objects if "vertex_num" in item)
        models[stem] = {
            "source": {
                "chr_sha256": SOURCE_HASHES[stem + ".chr"],
                "mod_sha256": SOURCE_HASHES[stem + ".mod"],
                "anm_sha256": SOURCE_HASHES[stem + ".anm"],
            },
            "gltf": "Assets/Moxiang/ue_import/select_scene97/%s.gltf" % stem,
            "gltf_sha256": hashlib.sha256(encoded).hexdigest(),
            "gltf_bytes": len(encoded),
            "objects": len(objects),
            "meshes": meshes,
            "bones": len(objects) - meshes,
            "vertices": vertices,
            "triangles": triangles,
            "primitives": len(primitives),
            "unique_materials": len(unique_entries),
            "materials": unique_entries,
            "primitive_materials": primitive_materials,
            "bounds_min_m": [round(value, 6) for value in lows],
            "bounds_max_m": [round(value, 6) for value in highs],
            "anm_track_count": len(anm_tracks),
            "anm_tracks": anm_tracks,
            "animation_exported": False,
            "note": "static bind-pose glTF; .anm tracks are summarised only in this card",
        }

    map_parsed = parse_map(read_source("97.map"))
    placements = []
    counts = collections.Counter()
    for item in map_parsed["objects"]:
        source_name = item["source_name"]
        stem = os.path.splitext(source_name)[0].lower()
        if stem not in models:
            raise SystemExit("97.map references unknown model %s" % source_name)
        rx, ry, rz, angle = item["rotation_4"]
        if (abs(rx) > 1e-9 or abs(ry - 1.0) > 1e-9 or abs(rz) > 1e-9):
            raise SystemExit("unexpected rotation axis for %s line %d: %s"
                             % (source_name, item["line"], item["rotation_4"]))
        tx, ty, tz = item["translation_3"]
        sx, sy, sz = item["scale_3"]
        flags = item["flags"]
        # LXJ-534: fixed Executive 0x6500fb80 writes the standard Rodrigues matrix (axis Y:
        # [[c,0,s],[0,1,0],[-s,0,c]]) and 0x6500f630 composes row-vector S*R*T.  Client world
        # (X, Y up, Z) -> UE (X, -Z, Y); with the X-negated MOD glTF and UE's glTF (x,z,y) import
        # the local UE offset is (-x, z, y), so actor yaw must satisfy cos = -cos(angle),
        # sin = sin(angle) -> yaw = 180 - degrees(angle) (old "+180" was wrong for non-zero rows).
        yaw = (180.0 - math.degrees(angle)) % 360.0
        placements.append({
            "line": item["line"],
            "source_name": source_name,
            "model": stem,
            "raw": {
                "id": item["id"],
                "scale_3": item["scale_3"],
                "translation_3": item["translation_3"],
                "rotation_4": item["rotation_4"],
                "flags": flags,
            },
            "proposed": {
                "ue_location": [tx, -tz, ty],
                "ue_scale": [sx, sz, sy],
                "ue_yaw_deg": round(yaw, 4),
                "cast_shadow": not bool(flags & 0x2),
                "note": "LXJ-534 row-vector S*R*T yaw = (180 - deg(angle)) % 360 (fixed Executive "
                        "0x6500fb80/0x6500f630) with UE location (x,-z,y), scale (sx,sz,sy); "
                        "angle 0 rows unchanged at 180",
            },
        })
        counts[source_name] += 1
    if len(placements) != 19:
        raise SystemExit("97.map placements=%d != 19" % len(placements))

    layout = {
        "schema": "lingxujie.scene97.objects.v1",
        "source": {"map_sha256": SOURCE_HASHES["97.map"], "sha256": SOURCE_HASHES},
        "models": models,
        "textures": [all_textures[name] for name in sorted(all_textures)],
        "missing_textures": [name for name in EXPECTED_TEXTURES if name not in all_textures
                             or not all_textures[name]["present"]],
        "placements": placements,
        "placement_counts": dict(sorted(counts.items())),
        "placement_total": len(placements),
    }
    json_content = json.dumps(layout, ensure_ascii=False, indent=2) + "\n"
    return gltf_files, json_content, layout


def main(argv):
    check_only = "--check" in argv
    gltf_files, json_content, layout = build()
    problems = []
    expected = [(os.path.join(GLTF_DIR, stem + ".gltf"), data)
                for stem, data in gltf_files.items()]
    expected.append((LAYOUT_OUT, json_content.encode("utf-8")))
    if check_only:
        for path, data in expected:
            if not os.path.isfile(path):
                problems.append("missing %s" % path)
                continue
            if open(path, "rb").read() != data:
                problems.append("%s differs from the recomputed data" % path)
    else:
        os.makedirs(GLTF_DIR, exist_ok=True)
        for path, data in expected:
            with open(path, "wb") as handle:
                handle.write(data)

    models = layout["models"]
    model_text = ", ".join("%s %dv/%dtri" % (stem, models[stem]["vertices"], models[stem]["triangles"])
                           for stem in MODELS)
    textures_present = sum(1 for item in layout["textures"] if item["present"])
    summary = ("4 models: %s; %d placements; %d textures present"
               % (model_text, layout["placement_total"], textures_present))
    if problems:
        for item in problems:
            print("  PROBLEM: %s" % item)
        print("SELECT_SCENE97_OBJECTS_PREPARE: FAIL (%s)" % summary)
        return 1
    print("  models: %s" % model_text)
    print("  placements=%s; textures=%s"
          % (layout["placement_counts"], [t["name"] for t in layout["textures"]]))
    print("SELECT_SCENE97_OBJECTS_PREPARE: PASS (%s)" % summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
