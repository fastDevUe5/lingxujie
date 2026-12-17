"""LXJ-514: bring the helper "香香" UI textures into the editor under /Game/UI/CharMake.

Sources (written by Tools/prepare_helper_ui.py from the fixed client):
  * Assets/UI/char_make/T_HelperSprite.png   512x128 RGBA, six 60x80 frames of Image/2D/helper.tif
  * Assets/UI/char_make/T_HelperBalloon.png  33x33 RGBA 9-slice tile folded from the atlas balloon
                                             pieces (border 8, #BALLOONIMAGEBORDER in 34.bin)

Imported with the official AssetImportTask + TextureFactory (same path as the login bars and the
creation atlas) and set to the UI texture profile: TEXTUREGROUP_UI, no mipmaps, TC_EDITOR_ICON
(UserInterface2D RGBA), sRGB.

    py Tools/prepare_helper_ui.py
    bash Tools/uepy.sh Tools/build_helper_ui.py
    # expected: HELPER_UI_TEXTURE: PASS ... (re-running is idempotent)
"""

import hashlib
import os

import unreal

PROJECT = os.path.normpath(unreal.Paths.project_dir().rstrip("/\\"))
FOLDER = "/Game/UI/CharMake"
TEXTURES = (
    # asset name, png file, sha256 of the png, expected size
    ("T_HelperSprite", "T_HelperSprite.png",
     "55f785354a02963dc9c2c3d4d77e4d09eb4863de6e5840886ef9b0e2aa320251", (512, 128)),
    ("T_HelperBalloon", "T_HelperBalloon.png",
     "c2de88253a6fa5ecc706ce42273f191f99aa92a706c241b5d6569691451b3e11", (33, 33)),
)


def log(text):
    unreal.log("[LingXuJie] HELPER: %s" % text)
    print(text, flush=True)


def source_path(file_name):
    return os.path.join(PROJECT, "Assets", "UI", "char_make", file_name)


def asset_path(name):
    return FOLDER + "/" + name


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
    try:
        factory.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    except Exception as error:  # noqa: BLE001
        log("factory compression_settings not set (%s)" % error)
    task.factory = factory
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = unreal.EditorAssetLibrary.load_asset(asset_path(name))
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
        source = source_path(file_name)
        if not os.path.exists(source):
            problems.append("missing %s (run py Tools/prepare_helper_ui.py)" % source)
            continue
        digest = hashlib.sha256(open(source, "rb").read()).hexdigest()
        if digest != expected_sha:
            problems.append("%s sha256 %s != %s" % (file_name, digest, expected_sha))
            continue
        path = asset_path(name)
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
        log("  TEXTURE_PROBLEM: %s" % item)
    log("HELPER_UI_TEXTURE: %s (%d texture(s))" % ("PASS" if not problems else "FAIL", len(TEXTURES)))
    return 0 if not problems else 1


try:
    _RESULT = main()
except Exception as _error:  # noqa: BLE001 - keep the editor-side failure visible
    import traceback
    log("FATAL: %r" % _error)
    log(traceback.format_exc())
    _RESULT = 1
