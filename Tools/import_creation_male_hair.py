"""Import the corrected male hair options 6-8 (m_hair_11/12/13) into CreationParts.

The fixed client's HairList_M says options 6-8 are M_Hair_11/12/13, not m_hair06..08. Run through
the official pythonscript commandlet with the GUI editor closed:

    Tools/import_creation_libraries.sh
"""

import os
import sys

import unreal

PROJECT = os.path.normpath(unreal.Paths.project_dir().rstrip("/\\"))
PATH = os.path.join(PROJECT, "Tools", "build_creation_parts.py")
sys.argv = [PATH, "--library", "male", "--only", "m_hair_11,m_hair_12,m_hair_13"]

with open(PATH, encoding="utf-8") as handle:
    source = handle.read()
namespace = {"__name__": "build_creation_parts_run", "__file__": PATH}
exec(compile(source, PATH, "exec"), namespace)  # noqa: S102 - project tool run in the editor
