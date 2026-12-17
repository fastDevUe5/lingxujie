"""LXJ-518: refresh the creation parts' textures and material slots for both libraries (no mesh import).

Run through the official pythonscript commandlet with the GUI editor closed (batch rule: more than
12 texture assets are re-imported when their variant rule changes):

    Tools/import_creation_textures.sh
    # or: UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=Tools/import_creation_textures.py ...

It execs Tools/build_creation_parts.py with "--library all --materials-only": existing meshes are
loaded, assign_materials() re-imports only the T_ textures whose source variant changed (stamp in
Saved/converted_textures/imported_textures.json) and re-assigns the material slots.
"""

import os
import sys

import unreal

PROJECT = os.path.normpath(unreal.Paths.project_dir().rstrip("/\\"))
PATH = os.path.join(PROJECT, "Tools", "build_creation_parts.py")
sys.argv = [PATH, "--library", "all", "--materials-only"]

with open(PATH, encoding="utf-8") as handle:
    source = handle.read()
namespace = {"__name__": "build_creation_parts_run", "__file__": PATH}
exec(compile(source, PATH, "exec"), namespace)  # noqa: S102 - project tool run in the editor
