"""Import the creation-preview weapon models (12 glTFs + 5 materials) into CharMakeWeapons.

Run through the official pythonscript commandlet with the GUI editor closed (batch import rule):

    Tools/import_creation_weapons.sh
    # or: UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=Tools/import_creation_weapons.py ...

Prerequisites: py Tools/export_creation_weapons.py (writes the mirrored glTFs).
"""

import os
import sys

import unreal

PROJECT = os.path.normpath(unreal.Paths.project_dir().rstrip("/\\"))
PATH = os.path.join(PROJECT, "Tools", "build_creation_weapons.py")
sys.argv = [PATH]

with open(PATH, encoding="utf-8") as handle:
    source = handle.read()
namespace = {"__name__": "build_creation_weapons_run", "__file__": PATH}
exec(compile(source, PATH, "exec"), namespace)  # noqa: S102 - project tool run in the editor
