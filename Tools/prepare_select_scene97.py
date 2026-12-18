"""LXJ-526: land the fixed CN2025 client's map 97 (character-select scene) data into the project.

Sources (read-only, fixed client payloads under the research area):

    extracted/Map/97.map      GX_MAP text (CP949): STATIC_MODEL 97.stm, HEIGHT_FIELD NA,
                              BOX_MIN/BOX_MAX, 19 GX_OBJECT rows, 0 GX_LIGHT, 0 GX_TRIGGER, 0 GX_ZONE
    extracted/Map/97.stm      version 1, 18 material slots (texture file names)
    extracted/Map/97_bg.mod   32 meshes / 10611 positions (4 are -431602080 sentinel vertices) /
                              11059 triangles / 18 materials
    extracted/Map/97.lm       empty (0 bytes)
    extracted/Map/97.vcl      42444 bytes raw vertex-colour records (hash only; semantics unknown)
    extracted/Map/{97_titan_mang,fire,star_001,wood_lamp01}.{chr,mod,anm}
                              models referenced by the 19 GX_OBJECT rows

Existing project export checked (read-only):

    Assets/Moxiang/ue_import/97_arch.json    18 texture groups / 10607 vertices / 11059 triangles
    Assets/Moxiang/textures_png/<texture>.png  18 texture names

Outputs (text, tracked):

    Assets/Map/scene97/97.map.decoded.txt    decoded CP949 text (UTF-8, LF)
    Assets/Map/scene97/97_scene_layout.json  hashes + map/stm/bg_mod/arch_export/placement facts

No C++/level/content/editor changes: this is the data side for a later scene-build card. rotation_4,
the 97.vcl colour semantics, the STM node stream layout and the runtime meaning of the 19 objects are
recorded as raw values only and are not claimed as verified.

    py Tools/prepare_select_scene97.py
    py Tools/prepare_select_scene97.py --check
    # -> SELECT_SCENE97_PREPARE: PASS (97.map 19 objects, 97.stm 18 materials, 97_bg.mod 32 meshes 10611v 11059tri, 18 arch groups 10607v 11059tri, no height_field)
"""

import collections
import hashlib
import json
import os
import sys

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDY = os.environ.get("MOXIANG_STUDY") or r"C:\Users\tk\Desktop\moxiang-study"
MAP_DIR = os.path.join(STUDY, "extracted", "Map")
TOOLS = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(PROJECT, "Assets", "Map", "scene97")
TXT_OUT = os.path.join(OUT_DIR, "97.map.decoded.txt")
JSON_OUT = os.path.join(OUT_DIR, "97_scene_layout.json")

SOURCE_HASHES = {
    "97.lm": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "97.map": "028f38f3db83232fe9116dc7881f83e71441f86fc7e158287d50926c850d4c3d",
    "97.stm": "f77b6ce8331f210620123f6d6b06608cb12021126a4fdff8defcd3815b7d24ad",
    "97.vcl": "cbec0890e87b4391fa33bbcaff88d8e0af2c95c9d9be4a4ad408d31dbdf7309d",
    "97_bg.mod": "063292a744cd2b2610307dd49d5bafbcf2d3cb16ec556d2a5d20aed9e8bf7435",
    "97_titan_mang.chr": "c488b1401eb438d590482c8abc6dd7adb2f79c8a74f9e8cc2f8fd05de5e0cd02",
    "97_titan_mang.mod": "6d02f8b03d64cbf2cde5d7f2ad78ea1b3c80e57f02fbfcf739bf8b99341061bd",
    "97_titan_mang.anm": "399e3a7b56862066a8e554f4095d82a32874c1c12f6114323e1a97fb1064b1c5",
    "fire.chr": "fb371102d009a6d585b34f6705e61b9669ef915977c82a1b6b50e6664635f3fd",
    "fire.mod": "1f49b1726f2c6f7e48fa651f502814698c240993b3f32b006ca4a80bbc973063",
    "fire.anm": "ba02223b39f099cb771afd93489c776a6c514fe30f823dad5965e715b7665b8c",
    "star_001.chr": "55550a009caca5534840955358159ba3bb37e828208435bfb33eb3290ec9193e",
    "star_001.mod": "9a0220b0c64885126a0cc24613945e1d72c32a8773b85170b19e6242fb1f162c",
    "star_001.anm": "a1ef5d15810b8d5ad31614d639cc8545a4c6dcb1c64d1e695ea41485c04d69d3",
    "wood_lamp01.chr": "b9d6a4ff128810ad8e0b826771cd4bd5c0329dcc46d53b54cd2223438283b88c",
    "wood_lamp01.mod": "326af045c47ceb251824015d3bb076b5321bf1578750b7755807eec65a83cf3b",
    "wood_lamp01.anm": "0529a3f6d6e4f70814b7150a30e79c05357705fa9a0d416a9acd8d09f25c3eea",
}
PLACEMENT_MODELS = ("97_titan_mang", "fire", "star_001", "wood_lamp01")
SENTINEL_THRESHOLD = -1.0e7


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
    # Verify every frozen source first so a changed file cannot be silently half-read.
    for name in SOURCE_HASHES:
        read_source(name)

    if os.path.join(STUDY, "Tools") not in sys.path:
        sys.path.insert(0, os.path.join(STUDY, "Tools"))
    if TOOLS not in sys.path:
        sys.path.insert(0, TOOLS)
    from legacy_maps import parse_map  # noqa: E402 - research read-only parser
    from legacy_scene import parse_stm  # noqa: E402 - research read-only parser
    import prepare_103_props as props_mod  # noqa: E402 - project MOD parser (pure Python)

    map_data = read_source("97.map")
    decoded_text = map_data.decode("cp949")
    decoded_text = decoded_text.replace("\r\n", "\n").replace("\r", "\n")
    if not decoded_text.endswith("\n"):
        decoded_text += "\n"
    map_parsed = parse_map(map_data)
    if map_parsed["static_model"] != "97.stm" or map_parsed["height_field_source"] != "NA":
        raise SystemExit("unexpected 97.map STATIC_MODEL/HEIGHT_FIELD: %s / %s"
                         % (map_parsed["static_model"], map_parsed["height_field_source"]))
    if len(map_parsed["objects"]) != 19 or map_parsed["lights"] or map_parsed["triggers"] or map_parsed["zones"]:
        raise SystemExit("unexpected 97.map counts: objects=%d lights=%d triggers=%d zones=%d"
                         % (len(map_parsed["objects"]), len(map_parsed["lights"]),
                            len(map_parsed["triggers"]), len(map_parsed["zones"])))
    object_counts = collections.Counter(entry["source_name"] for entry in map_parsed["objects"])
    if sorted(object_counts) != ["97_titan_mang.chr", "fire.chr", "star_001.chr", "wood_lamp01.chr"]:
        raise SystemExit("unexpected 97.map object models: %s" % dict(object_counts))

    stm = parse_stm(read_source("97.stm"))
    stm_materials = [{"slot": entry["slot"], "name": entry["name"]} for entry in stm["materials"]]
    if len(stm_materials) != 18 or stm["version"] != 1:
        raise SystemExit("unexpected 97.stm: version=%s materials=%d"
                         % (stm["version"], len(stm_materials)))

    bg_path = os.path.join(MAP_DIR, "97_bg.mod")
    bg_objects = props_mod.parse_mod_objects(bg_path)
    bg_meshes = [entry for entry in bg_objects if "vertex_num" in entry]
    bg_vertices = sum(entry["vertex_num"] for entry in bg_meshes)
    bg_triangles = sum(len(entry["triangles"]) for entry in bg_meshes)
    outlier_vertices = 0
    outlier_min = None
    valid_positions = []
    for entry in bg_meshes:
        for position in entry["positions"]:
            if min(position) < SENTINEL_THRESHOLD:
                outlier_vertices += 1
                outlier_min = min(position) if outlier_min is None else min(outlier_min, min(position))
            else:
                valid_positions.append(position)
    if not valid_positions:
        raise SystemExit("97_bg.mod has no valid positions")
    valid_min = [min(position[axis] for position in valid_positions) for axis in range(3)]
    valid_max = [max(position[axis] for position in valid_positions) for axis in range(3)]
    raw_positions = [position for entry in bg_meshes for position in entry["positions"]]
    raw_min = [min(position[axis] for position in raw_positions) for axis in range(3)]
    raw_max = [max(position[axis] for position in raw_positions) for axis in range(3)]
    _bg_records, bg_entries = props_mod.material_metadata(bg_path)
    bg_material_names = [entry["source_texture"] for entry in bg_entries]
    if len(bg_objects) != 32 or len(bg_meshes) != 32 or bg_vertices != 10611 or bg_triangles != 11059:
        raise SystemExit("unexpected 97_bg.mod counts: objects=%d meshes=%d verts=%d tris=%d"
                         % (len(bg_objects), len(bg_meshes), bg_vertices, bg_triangles))
    if outlier_vertices != 4 or len(valid_positions) != 10607:
        raise SystemExit("unexpected 97_bg.mod sentinel split: outliers=%d valid=%d"
                         % (outlier_vertices, len(valid_positions)))
    if {name.lower() for name in bg_material_names} != {entry["name"].lower() for entry in stm_materials}:
        raise SystemExit("97_bg.mod materials do not match 97.stm material names")

    arch_path = os.path.join(PROJECT, "Assets", "Moxiang", "ue_import", "97_arch.json")
    if not os.path.isfile(arch_path):
        raise SystemExit("missing existing arch export %s" % arch_path)
    arch = json.load(open(arch_path, encoding="utf-8"))
    arch_groups = []
    arch_missing_textures = []
    for group in arch["groups"]:
        texture = group.get("texture")
        texture_path = os.path.join(PROJECT, "Assets", "Moxiang", "textures_png",
                                    "%s.png" % texture) if texture else None
        present = bool(texture_path and os.path.isfile(texture_path))
        if not present:
            arch_missing_textures.append(texture or group.get("slug"))
        arch_groups.append({
            "slug": group.get("slug"),
            "texture": texture,
            "vertices": group.get("vertices"),
            "triangles": group.get("triangles"),
            "texture_png_present": present,
        })
    arch_vertices = sum(group["vertices"] for group in arch["groups"])
    arch_triangles = sum(group["triangles"] for group in arch["groups"])
    if (len(arch_groups), arch_vertices, arch_triangles) != (18, 10607, 11059):
        raise SystemExit("unexpected 97_arch totals: groups=%d verts=%d tris=%d"
                         % (len(arch_groups), arch_vertices, arch_triangles))

    placement_models = {}
    for stem in PLACEMENT_MODELS:
        files = {}
        for extension in (".chr", ".mod", ".anm"):
            name = stem + extension
            files[extension[1:]] = {
                "sha256": SOURCE_HASHES[name],
                "bytes": os.path.getsize(os.path.join(MAP_DIR, name)),
            }
        placement_models[stem] = files

    layout = {
        "schema": "lingxujie.scene97.v1",
        "source": {
            "map_dir": "moxiang-study/extracted/Map",
            "sha256": SOURCE_HASHES,
        },
        "map": {
            "sha256": SOURCE_HASHES["97.map"],
            "box_min": map_parsed["box_min"],
            "box_max": map_parsed["box_max"],
            "static_model": map_parsed["static_model"],
            "height_field": map_parsed["height_field"],
            "height_field_source": map_parsed["height_field_source"],
            "declared": {
                "objects": map_parsed["declared_object_count"],
                "lights": map_parsed["declared_light_count"],
                "triggers": map_parsed["declared_trigger_count"],
                "zones": map_parsed["declared_zone_count"],
            },
            "object_counts": dict(sorted(object_counts.items())),
            "objects": map_parsed["objects"],
            "lights": map_parsed["lights"],
            "triggers": map_parsed["triggers"],
            "zones": map_parsed["zones"],
            "issues": map_parsed["issues"],
            "transform_note": "rotation_4 recorded raw (axis-angle classification in research; runtime semantics unproven)",
        },
        "stm": {
            "sha256": SOURCE_HASHES["97.stm"],
            "version": stm["version"],
            "material_count": stm["material_count"],
            "materials": stm_materials,
            "structure_state": stm["structure_state"],
            "semantic_state": stm["semantic_state"],
            "note": "research parser: fixed header/material table decoded; node stream partial",
        },
        "bg_mod": {
            "sha256": SOURCE_HASHES["97_bg.mod"],
            "objects": len(bg_objects),
            "meshes": len(bg_meshes),
            "vertices": bg_vertices,
            "triangles": bg_triangles,
            "sentinel_vertices": outlier_vertices,
            "valid_vertices": len(valid_positions),
            "sentinel_min_coordinate": outlier_min,
            "bounds_raw": {"min": raw_min, "max": raw_max},
            "bounds_valid": {"min": valid_min, "max": valid_max},
            "material_count": len(bg_material_names),
            "materials": bg_material_names,
            "mesh_names": [entry["name"] for entry in bg_objects],
            "note": "4 sentinel vertices at -431602080.0 make bounds_raw invalid; valid bounds exclude them",
        },
        "arch_export": {
            "json": "Assets/Moxiang/ue_import/97_arch.json",
            "groups": len(arch_groups),
            "vertices": arch_vertices,
            "triangles": arch_triangles,
            "textures_present": len(arch_groups) - len(arch_missing_textures),
            "missing_textures": arch_missing_textures,
            "texture_dir": "Assets/Moxiang/textures_png",
            "groups_detail": arch_groups,
        },
        "placement_models": placement_models,
        "placement_notes": [
            "fire.chr/star_001.chr/wood_lamp01.chr/97_titan_mang.chr are .chr wrappers referencing .mod + .anm",
            "no lights, triggers or zones in 97.map; lighting/camera remain for the scene-build card",
        ],
    }
    json_content = json.dumps(layout, ensure_ascii=False, indent=2) + "\n"
    return decoded_text, json_content, layout


def main(argv):
    check_only = "--check" in argv
    decoded_text, json_content, layout = build()
    problems = []
    if check_only:
        for path, expected in ((TXT_OUT, decoded_text), (JSON_OUT, json_content)):
            if not os.path.isfile(path):
                problems.append("missing %s" % path)
                continue
            actual = open(path, encoding="utf-8", newline="").read()
            if actual.replace("\r\n", "\n") != expected:
                problems.append("%s differs from the recomputed data" % path)
    else:
        os.makedirs(OUT_DIR, exist_ok=True)
        with open(TXT_OUT, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(decoded_text)
        with open(JSON_OUT, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(json_content)
    map_part = layout["map"]
    bg = layout["bg_mod"]
    arch = layout["arch_export"]
    counts = map_part["object_counts"]
    summary = ("97.map %d objects, 97.stm %d materials, 97_bg.mod %d meshes %dv %dtri, "
               "%d arch groups %dv %dtri, %s"
               % (len(map_part["objects"]), layout["stm"]["material_count"], bg["meshes"],
                  bg["vertices"], bg["triangles"], arch["groups"], arch["vertices"],
                  arch["triangles"],
                  "no height_field" if map_part["height_field"] is None else "height_field"))
    if problems:
        for item in problems:
            print("  PROBLEM: %s" % item)
        print("SELECT_SCENE97_PREPARE: FAIL (%s)" % summary)
        return 1
    print("  objects=%s; lights=%d triggers=%d zones=%d; height_field=%s"
          % (dict(sorted(counts.items())), len(map_part["lights"]), len(map_part["triggers"]),
             len(map_part["zones"]), "NA" if map_part["height_field"] is None else map_part["height_field"]))
    print("  bg_mod: meshes=%d valid=%d sentinel=%d (min %s) tris=%d materials=%d; arch: groups=%d verts=%d tris=%d textures=%d/%d"
          % (bg["meshes"], bg["valid_vertices"], bg["sentinel_vertices"], bg["sentinel_min_coordinate"],
             bg["triangles"], bg["material_count"], arch["groups"], arch["vertices"], arch["triangles"],
             arch["textures_present"], arch["groups"]))
    print("SELECT_SCENE97_PREPARE: PASS (%s)" % summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
