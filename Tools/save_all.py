"""Save every dirty package before the editor is closed for a build.

A build needs the editor process gone, and closing with unsaved work raises a modal that blocks the
close. This saves the level, assets and any open packages first, and reports what it saved so a
failed save is visible instead of being discovered as a lost edit.
"""

import unreal


def log(text):
    unreal.log("[LingXuJie] SAVE: %s" % text)


def main():
    utilities = unreal.EditorLoadingAndSavingUtils
    level = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)

    if level.get_current_level() is not None:
        saved = level.save_current_level()
        log("current level save -> %s" % saved)

    success = utilities.save_dirty_packages(True, True)
    log("save_dirty_packages(map, content) -> %s" % success)

    dirty = [package.get_name() for package in unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()
             + unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()]
    log("still dirty after save: %d %s" % (len(dirty), dirty[:5]))


try:
    main()
except Exception as error:  # noqa: BLE001
    import traceback
    log("FATAL: %r" % error)
    log(traceback.format_exc())
