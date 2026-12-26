"""LXJ-555: import the two new login UI textures into /Game/UI/Login (editor Python, idempotent).

Sources written by Tools/prepare_login_ui_n3.py (Assets/UI/login_ui/):
  * T_LoginCheckbox.png  18x36 RGBA: fixed CN2025 Image/2D/6.tif (page 201) cells (751,0)-(769,36):
                         top 18 rows = unchecked cell, bottom 18 rows = checked cell.
  * T_AgeBadge.png       94x119 RGBA: owner screenshot 01 16+ CADPA badge crop (rounded alpha mask).

Uses the official AssetImportTask + TextureFactory path (same as build_helper_ui.py) and sets the
UI texture profile: TEXTUREGROUP_UI, no mipmaps, TC_EDITOR_ICON (UserInterface2D RGBA), sRGB.

    bash Tools/uepy.sh Tools/build_login_ui.py
    # expected: LOGIN_UI_TEXTURES: PASS (2/2 ...)
"""

import hashlib
import os

import unreal

PROJECT = os.path.normpath(unreal.Paths.project_dir().rstrip("/\\"))
FOLDER = "/Game/UI/Login"
SOURCE_DIR = os.path.join(PROJECT, "Assets", "UI", "login_ui")
TEXTURES = (
    ("T_LoginCheckbox", "T_LoginCheckbox.png",
     "3cf6b69d6afd14156e0a6a1ae8d0cdcd4fb5123b2b9d7991bab0f3458d74a0fa", (18, 36)),
    ("T_AgeBadge", "T_AgeBadge.png",
     "8ef330d1e35428bdecebd22c490c23c5e5fbf4c9f8f7d6e0a2ea7b61db0fa5b7", (94, 119)),
)


def log(text):
    unreal.log("[LingXuJie] LOGIN-UI: %s" % text)
    print(text, flush=True)


def texture_state(texture, expected_size):
    problems = []
    if not isinstance(texture, unreal.Texture2D):
        return ["not a Texture2D (%s)" % texture]
    size = (texture.blueprint_get_size_x(), texture.blueprint_get_size_y())
    if size != expected_size:
        problems.append("size %sx%s != %dx%d" % (size[0], size[1], expected_size[0], expected_size[1]))
    if texture.get_editor_property("lod_group") != unreal.TextureGroup.TEXTUREGROUP_UI:
        problems.append("lod_group %s != TEXTUREGROUP_UI" % texture.get_editor_property("lod_group"))
    if texture.get_editor_property("mip_gen_settings") != unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS:
        problems.append("mip_gen_settings %s != TMGS_NO_MIPMAPS" % texture.get_editor_property("mip_gen_settings"))
    if texture.get_editor_property("compression_settings") != unreal.TextureCompressionSettings.TC_EDITOR_ICON:
        problems.append("compression_settings %s != TC_EDITOR_ICON" % texture.get_editor_property("compression_settings"))
    if not bool(texture.get_editor_property("srgb")):
        problems.append("srgb is False")
    return problems


def import_texture(source, name, expected_size):
    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = FOLDER
    task.destination_name = name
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
    texture = unreal.EditorAssetLibrary.load_asset(FOLDER + "/" + name)
    if texture is None:
        return None
    try:
        texture.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
        texture.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        texture.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        texture.set_editor_property("srgb", True)
    except Exception as error:  # noqa: BLE001
        log("%s: setting texture properties failed: %s" % (name, error))
    unreal.EditorAssetLibrary.save_loaded_asset(texture)
    return texture


def main():
    problems = []
    for name, file_name, expected_sha, expected_size in TEXTURES:
        source = os.path.join(SOURCE_DIR, file_name)
        if not os.path.exists(source):
            problems.append("missing %s (run py Tools/prepare_login_ui_n3.py)" % source)
            continue
        digest = hashlib.sha256(open(source, "rb").read()).hexdigest()
        if digest != expected_sha:
            problems.append("%s sha256 %s != %s" % (file_name, digest, expected_sha))
            continue
        path = FOLDER + "/" + name
        texture = (unreal.EditorAssetLibrary.load_asset(path)
                   if unreal.EditorAssetLibrary.does_asset_exist(path) else None)
        state = texture_state(texture, expected_size) if texture is not None else ["asset missing"]
        if texture is not None and not state:
            log("%s exists: ok" % name)
        else:
            log("importing %s -> %s (%s)" % (file_name, path, "missing" if texture is None else "; ".join(state)))
            texture = import_texture(source, name, expected_size)
            if texture is None:
                problems.append("%s: import produced no asset" % name)
                continue
            state = texture_state(texture, expected_size)
        for item in state:
            problems.append("%s: %s" % (name, item))
        size = (texture.blueprint_get_size_x(), texture.blueprint_get_size_y()) if texture else (0, 0)
        log("%s: %dx%d lod_group=%s mip=%s comp=%s srgb=%s" % (
            path, size[0], size[1],
            texture.get_editor_property("lod_group") if texture else None,
            texture.get_editor_property("mip_gen_settings") if texture else None,
            texture.get_editor_property("compression_settings") if texture else None,
            bool(texture.get_editor_property("srgb")) if texture else None))
    for item in problems:
        log("PROBLEM: %s" % item)
    ok = not problems
    log("LOGIN_UI_TEXTURES: %s (%d/%d textures, problems=%d)" % (
        "PASS" if ok else "FAIL", len(TEXTURES) - len({p.split(":")[0] for p in problems}),
        len(TEXTURES), len(problems)))
    return ok


main()
