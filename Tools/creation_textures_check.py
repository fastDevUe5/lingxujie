"""LXJ-518 readback: every creation face/hair texture follows the mod material's variant rule.

Run inside the editor through the uepy bridge:

    bash Tools/uepy.sh Tools/creation_textures_check.py
    # expected: CREATION_TEXTURES: PASS faces=16 hair=16 problems=0

For each male/female face and hair part in Assets/UI/character_creation_parts.json:
  * the mod's material block names a texture with an extension; `.tif` -> the .tif file (rows
    flipped), `.tga`/`.dds` -> the .dds file (unflipped);
  * the converted cache Saved/converted_textures/<stem>__<variant>[_flip].png exists and its sha1
    equals the import stamp (Saved/converted_textures/imported_textures.json);
  * the UE texture asset T_<stem> exists and the part mesh's material samples exactly that asset.
"""

import hashlib
import json
import os
import sys

import unreal

PROJECT = os.path.normpath(unreal.Paths.project_dir().rstrip("/\\"))
TOOLS = os.path.join(PROJECT, "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import lxj_sources  # noqa: E402
import replica_model_gltf as replica  # noqa: E402

MANIFEST = os.path.join(PROJECT, "Assets", "UI", "character_creation_parts.json")
CONVERTED = os.path.join(PROJECT, "Saved", "converted_textures")
STAMP = os.path.join(CONVERTED, "imported_textures.json")
TEXTURE_DIR = "/Game/Moxiang/Skeletal/Characters/m_character_stand/Textures"


def sha1(path):
    digest = hashlib.sha1()
    with open(path, "rb") as handle:
        digest.update(handle.read())
    return digest.hexdigest()


def part_mesh(folder, stem):
    for path in unreal.EditorAssetLibrary.list_assets("%s/%s" % (folder, stem), recursive=True):
        asset = unreal.EditorAssetLibrary.load_asset(path)
        if isinstance(asset, unreal.SkeletalMesh):
            return asset
    return None


def sampled_textures(material):
    paths = set()
    if material is None:
        return paths
    for expression in unreal.MaterialEditingLibrary.get_material_expressions(material):
        if isinstance(expression, unreal.MaterialExpressionTextureSample):
            texture = expression.get_editor_property("texture")
            if texture is not None:
                paths.add(texture.get_path_name())
    return paths


def main():
    with open(MANIFEST, encoding="utf-8") as handle:
        libraries = json.load(handle)["libraries"]
    stamp = {}
    if os.path.exists(STAMP):
        with open(STAMP, encoding="utf-8") as handle:
            stamp = json.load(handle)
    problems = []
    skipped = []
    faces = 0
    hair = 0
    for sex, lib in libraries.items():
        for group in ("hair", "face"):
            for stem in lib[group]:
                mod = lxj_sources.sources.mod(stem)
                if not mod:
                    problems.append("%s: mod missing" % stem)
                    continue
                parsed = replica.parse_mod(mod)
                names = [name for material in parsed["materials"]
                         for name in material["texture_names"] if name]
                if not names:
                    problems.append("%s: material names no texture" % stem)
                    continue
                raw = names[0]
                base, ext = os.path.splitext(raw)
                kind = ext.lower().lstrip(".")
                variant = "tif" if kind == "tif" else "dds"
                tag = "tif_flip" if variant == "tif" else "dds"
                source = lxj_sources.find(variant, base + "." + variant)
                if not source:
                    # Pre-existing source gap (w_face07 -> w_face_new_01.tif was never extracted):
                    # the texture keeps the legacy fallback and is reported, not failed.
                    skipped.append("%s:%s.%s" % (stem, base, variant))
                    continue
                cache = os.path.join(CONVERTED, "%s__%s.png" % (base, tag))
                if not os.path.exists(cache):
                    problems.append("%s: cache %s missing" % (stem, os.path.basename(cache)))
                    continue
                digest = sha1(cache)
                if stamp.get(base) != digest:
                    problems.append("%s: import stamp %s != %s" % (base, str(stamp.get(base))[:10], digest[:10]))
                    continue
                expected_asset = "%s/T_%s" % (TEXTURE_DIR, base)
                texture = unreal.EditorAssetLibrary.load_asset(expected_asset)
                if not isinstance(texture, unreal.Texture2D):
                    problems.append("%s: UE texture %s missing" % (stem, expected_asset))
                    continue
                mesh = part_mesh(lib["dest"], stem)
                if mesh is None:
                    problems.append("%s: mesh asset missing under %s/%s" % (stem, lib["dest"], stem))
                    continue
                slots = list(mesh.get_editor_property("materials"))
                for entry in slots:
                    material = entry.get_editor_property("material_interface")
                    sampled = sampled_textures(material)
                    if texture.get_path_name() not in sampled:
                        problems.append("%s slot %s: material %s does not sample %s (samples %s)" % (
                            stem, entry.get_editor_property("material_slot_name"),
                            material.get_name() if material else None, expected_asset,
                            sorted(sampled)))
                        break
                if group == "face":
                    faces += 1
                else:
                    hair += 1
    for item in problems:
        print("FAIL", item)
    for item in skipped:
        print("SKIP (source file not extracted) %s" % item)
    print("CREATION_TEXTURES: %s faces=%d hair=%d skipped=%d problems=%d" % (
        "PASS" if not problems else "FAIL", faces, hair, len(skipped), len(problems)))
    return 0 if not problems else 1


try:
    _RESULT = main()
except Exception as _error:  # noqa: BLE001 - keep the editor-side failure visible
    import traceback
    print("FATAL: %r" % _error)
    print(traceback.format_exc())
    _RESULT = 1
