"""Import only the creation base glTF (mesh + skeleton + physics + 7 stance clips) into CreationParts.

`Tools/build_creation_parts.py --only creation_base` is the real work; this thin wrapper exists because
`Tools/uepy.sh` sends the file's code to the editor without an argv channel. It sets sys.argv and runs
the tool, so the base can be re-imported without touching the other 16 parts (the hair/face library).

    bash Tools/uepy.sh Tools/import_creation_base.py
    # expected: creation_base ... 8 animation(s) including the old SK_CreationBase_Anim + 7 stance clips
    #           creation_base ... 13 slot(s) / 1 of 1 part(s) imported

The base glTF is written by `py Tools/export_creation_parts.py --only creation_base` first.
"""

import os
import sys

import unreal

PROJECT = os.path.normpath(unreal.Paths.project_dir().rstrip("/\\"))
PATH = os.path.join(PROJECT, "Tools", "build_creation_parts.py")
sys.argv = [PATH, "--library", "male", "--only", "creation_base"]

with open(PATH, encoding="utf-8") as handle:
    source = handle.read()
namespace = {"__name__": "build_creation_parts_run", "__file__": PATH}
exec(compile(source, PATH, "exec"), namespace)  # noqa: S102 - project tool run in the editor
