"""LXJ-764: re-import the 2026-derived CharMake UI atlas into /Game/UI/CharMake/T_CharMakeAtlas.

Source: Assets/UI/char_make/T_CharMakeAtlas.png written by `Tools/ui_atlas_2026_apply.py --write`
(2026 installed client Image/2D/1.tif, sha256 d3ee52fa..., 1024x1024 RGBA; the 2026 atlas differs
from the 2025 one only in alpha inside the used rects - dialog plates 179 -> 195).

Official AssetImportTask + TextureFactory path (same as build_helper_ui.py / build_login_ui.py)
and the UI texture profile: TEXTUREGROUP_UI, TMGS_NO_MIPMAPS, TC_EDITOR_ICON, sRGB=True.
Idempotent: when the asset already has that profile, its import source is this PNG and the stamp
Saved/ui_atlas_import_stamp.json records the PNG sha, nothing is imported ("up to date").

    bash Tools/uepy.sh Tools/build_charmake_atlas.py
    # expected: CHARMAKE_ATLAS_TEXTURE: PASS name=T_CharMakeAtlas size=1024x1024 imported=0|1 ...
"""

import hashlib
import json
import os

import unreal

PROJECT = os.path.normpath(unreal.Paths.project_dir().rstrip("/\\"))
FOLDER = "/Game/UI/CharMake"
NAME = "T_CharMakeAtlas"
ASSET = FOLDER + "/" + NAME
SOURCE = os.path.join(PROJECT, "Assets", "UI", "char_make", "T_CharMakeAtlas.png")
EXPECTED_SHA = "d3ee52fa2d8f623cc2026b248653f90c7d576191f0595499937db4f112e4a3f3"
EXPECTED_SIZE = (1024, 1024)
STAMP = os.path.join(PROJECT, "Saved", "ui_atlas_import_stamp.json")


def log(text):
    unreal.log("[LingXuJie] CHARMAKE-ATLAS: %s" % text)
    print(text, flush=True)


def norm(path):
    return os.path.normpath(str(path)).replace("\\", "/").lower()


def read_stamp():
    if os.path.exists(STAMP):
        try:
            with open(STAMP, encoding="utf-8") as handle:
                data = json.load(handle)
            if isinstance(data, dict):
                return data
        except ValueError:
            pass
    return {}


def write_stamp(data):
    os.makedirs(os.path.dirname(STAMP), exist_ok=True)
    with open(STAMP, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=1, sort_keys=True)
        handle.write("\n")


def asset_size(texture):
    return (int(texture.blueprint_get_size_x()), int(texture.blueprint_get_size_y()))


def texture_state(texture):
    problems = []
    if not isinstance(texture, unreal.Texture2D):
        return ["not a Texture2D"]
    if texture.get_editor_property("lod_group") != unreal.TextureGroup.TEXTUREGROUP_UI:
        problems.append("lod_group %s != TEXTUREGROUP_UI" % texture.get_editor_property("lod_group"))
    if texture.get_editor_property("mip_gen_settings") != unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS:
        problems.append("mip_gen_settings %s != TMGS_NO_MIPMAPS"
                        % texture.get_editor_property("mip_gen_settings"))
    if texture.get_editor_property("compression_settings") != unreal.TextureCompressionSettings.TC_EDITOR_ICON:
        problems.append("compression_settings %s != TC_EDITOR_ICON"
                        % texture.get_editor_property("compression_settings"))
    if not bool(texture.get_editor_property("srgb")):
        problems.append("srgb is False")
    return problems


def import_source(texture):
    try:
        data = texture.get_editor_property("asset_import_data")
        name = data.get_first_filename() if data is not None else None
        return norm(name) if name else None
    except Exception:  # noqa: BLE001 - report the real API error
        return None


def source_ok(name):
    """Import source is our PNG (absolute after Interchange, relative after TextureFactory)."""
    if not name:
        return False
    text = norm(name)
    return text == norm(SOURCE) or text.endswith("/assets/ui/char_make/t_charmakeatlas.png")


def import_texture():
    task = unreal.AssetImportTask()
    task.filename = SOURCE
    task.destination_path = FOLDER
    task.destination_name = NAME
    task.automated = True
    task.replace_existing = True
    task.save = True
    factory = unreal.TextureFactory()
    try:
        factory.set_editor_property("srgb", True)
    except Exception as error:  # noqa: BLE001 - TextureFactory has no srgb property in 5.8.4
        log("factory srgb not set (%s)" % error)
    task.factory = factory
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = unreal.EditorAssetLibrary.load_asset(ASSET)
    if texture is None:
        return None
    texture.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    texture.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    texture.set_editor_property("srgb", True)
    unreal.EditorAssetLibrary.save_loaded_asset(texture)
    return texture


def main():
    problems = []
    digest = hashlib.sha256(open(SOURCE, "rb").read()).hexdigest() if os.path.exists(SOURCE) else None
    if digest is None:
        problems.append("missing %s (run py Tools/ui_atlas_2026_apply.py --write)" % SOURCE)
    elif digest != EXPECTED_SHA:
        problems.append("source PNG sha %s != 2026-derived %s" % (digest[:16], EXPECTED_SHA[:16]))
    if problems:
        for item in problems:
            log("PROBLEM: %s" % item)
        log("CHARMAKE_ATLAS_TEXTURE: FAIL (problems=%d)" % len(problems))
        return 1

    stamp = read_stamp()
    texture = (unreal.EditorAssetLibrary.load_asset(ASSET)
               if unreal.EditorAssetLibrary.does_asset_exist(ASSET) else None)
    imported = 0
    if texture is not None:
        state = texture_state(texture)
        src = import_source(texture)
        size = asset_size(texture)
        fresh = (not state and stamp.get(NAME) == digest and source_ok(src)
                 and size == EXPECTED_SIZE)
        if fresh:
            log("%s exists: ok (up to date, png_sha256=%s)" % (ASSET, digest[:12]))
        else:
            log("re-importing %s (state=%s source=%s stamped=%s size=%s)"
                % (ASSET, state or "ok", src, stamp.get(NAME) == digest, size))
    else:
        log("importing %s -> %s (missing)" % (SOURCE, ASSET))
        fresh = False

    if not fresh:
        texture = import_texture()
        imported = 1
        if texture is None:
            log("PROBLEM: import produced no asset")
            log("CHARMAKE_ATLAS_TEXTURE: FAIL (problems=1)")
            return 1
        stamp[NAME] = digest
        write_stamp(stamp)

    state = texture_state(texture)
    size = asset_size(texture)
    if state:
        problems.extend(state)
    if size != EXPECTED_SIZE:
        problems.append("size %sx%s != %dx%d (blueprint_get_size)" % (size[0], size[1], *EXPECTED_SIZE))
    src = import_source(texture)
    if not source_ok(src):
        problems.append("import source %r is not %s" % (src, os.path.basename(SOURCE)))
    for item in problems:
        log("PROBLEM: %s" % item)
    ok = not problems
    log("CHARMAKE_ATLAS_TEXTURE: %s name=%s path=%s size=%dx%d imported=%d lod_group=%s mip=%s comp=%s srgb=%s png_sha256=%s" % (
        "PASS" if ok else "FAIL", NAME, ASSET, size[0], size[1], imported,
        texture.get_editor_property("lod_group"), texture.get_editor_property("mip_gen_settings"),
        texture.get_editor_property("compression_settings"),
        bool(texture.get_editor_property("srgb")), digest[:12]))
    return 0 if ok else 1


try:
    _RESULT = main()
except Exception as _error:  # noqa: BLE001 - keep the editor-side failure visible
    import traceback
    print("FATAL: %r" % _error)
    print(traceback.format_exc())
    _RESULT = 1
