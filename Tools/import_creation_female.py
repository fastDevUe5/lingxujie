"""Import the female creation parts library (17 glTFs) into CreationPartsW.

Run through the official pythonscript commandlet with the GUI editor closed (batch import rule):

    Tools/import_creation_libraries.sh
    # or: UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=Tools/import_creation_female.py ...

Prerequisite: py Tools/export_creation_parts.py --library female
"""

import os
import sys

import unreal

PROJECT = os.path.normpath(unreal.Paths.project_dir().rstrip("/\\"))
PATH = os.path.join(PROJECT, "Tools", "build_creation_parts.py")
sys.argv = [PATH, "--library", "female"]

with open(PATH, encoding="utf-8") as handle:
    source = handle.read()
namespace = {"__name__": "build_creation_parts_run", "__file__": PATH}
exec(compile(source, PATH, "exec"), namespace)  # noqa: S102 - project tool run in the editor
