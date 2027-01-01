"""LXJ-777: import the fixed client's login bar textures into /Game/UI/CharMake.

Sources are written by Tools/prepare_login_bars.py from the fixed client Image/2D TIFFs:
  * T_LoginBarTop.png        1024x128 RGBA, login_bar_tm_1024.tif          (opaque rows 0..75)
  * T_LoginBarBottom.png     1024x128 RGBA, login_bar_bm_1024.tif          (no-logo variant)
  * T_LoginBarBottomLogo.png 1024x128 RGBA, login_bar_bm_logo_1024.tif     (bottom bar WITH the
                             publisher logos; reference 01/05/07/08 show this bar on the login,
                             select and char-make screens, drawn 1:1)

Official AssetImportTask + TextureFactory path (same as build_helper_ui.py / build_login_ui.py) and
the UI texture profile: TEXTUREGROUP_UI, TMGS_NO_MIPMAPS, TC_EDITOR_ICON, sRGB.

    py Tools/prepare_login_bars.py
    bash Tools/uepy.sh Tools/build_login_bars_ui.py
    # expected: LOGIN_BARS_UI: PASS (3/3 textures ...)
"""

import hashlib
import os

import unreal

PROJECT = os.path.normpath(unreal.Paths.project_dir().rstrip("/\\"))
FOLDER = "/Game/UI/CharMake"
TEXTURES = (
    ("T_LoginBarTop", "T_LoginBarTop.png",
     "ba618cb97f80a96a0d9984021e035a24efc48e8d81cf6eca424337fee0c2fd3b", (1024, 128)),
    ("T_LoginBarBottom", "T_LoginBarBottom.png",
     "4e6157968f6c57459064fae2f206f55e883db40f474d755692dd327f134d827e", (1024, 128)),
    ("T_LoginBarBottomLogo", "T_LoginBarBottomLogo.png",
     "4ae30953aac5af9b0ee559eefa645948fc6b80f843f2457e9c399659fb4f13c6", (1024, 128)),
)


def log(text):
    unreal.log("[LingXuJie] LOGIN_BARS_UI: %s" % text)
    print(text, flush=True)


def source_path(file_name):
    return os.path.join(PROJECT, "Assets", "UI", "char_make", file_name)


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
        source = source_path(file_name)
        if not os.path.exists(source):
            problems.append("missing %s (run py Tools/prepare_login_bars.py)" % source)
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
        log("  PROBLEM: %s" % item)
    log("LOGIN_BARS_UI: %s (%d/%d textures, problems=%d)" % (
        "PASS" if not problems else "FAIL", len(TEXTURES) - len({p.split(":")[0] for p in problems}),
        len(TEXTURES), len(problems)))
    return 0 if not problems else 1


try:
    _RESULT = main()
except Exception as _error:  # noqa: BLE001 - keep the editor-side failure visible
    import traceback
    log("FATAL: %r" % _error)
