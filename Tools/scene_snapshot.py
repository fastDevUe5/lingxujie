"""Write the level down as text so git can carry its history.

Content/ is deliberately not in git (binary assets, LFS cost), which left the scene with no history at
all: a rebuild could change it and the only record was a manifest in Saved/, outside version control.
This writes every actor - label, class, position, material, the texture its instance resolves to, and a
light's numbers - to Assets/Map/level_snapshot.json, which *is* text and *is* committed.

That gives what git is good at, without putting a 460 KB binary in the repository:

    git log -p Assets/Map/level_snapshot.json        # what the scene looked like, per commit
    git diff HEAD~1 -- Assets/Map/level_snapshot.json  # exactly what changed since then

Run it through Tools/snapshot_scene.sh, which also commits.
"""

import datetime
import importlib
import json
import os
import sys

import unreal

# run_python starts with an empty-ish sys.path: the project's Tools folder is not on it, so importing the
# sibling module failed with ModuleNotFoundError once the editor had been restarted (2026-11-29).
TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import level_manifest

# The editor keeps the module it loaded first, so a freshly edited level_manifest would be ignored
# (gotcha #155). Reload before use.
importlib.reload(level_manifest)

TARGET = os.path.join(unreal.Paths.project_dir(), "Assets", "Map", "level_snapshot.json")


def main():
    data = level_manifest.snapshot()
    # No timestamp in the file: it would change on every run, so "is the scene the same as the last
    # snapshot" could never be answered and every run would commit. The time lives in the commit message.
    document = {
        "level": "/Game/Maps/LingXuJie",
        "actor_count": data["actor_count"],
        "actors": data["actors"],
    }
    os.makedirs(os.path.dirname(TARGET), exist_ok=True)
    with open(TARGET, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(document, handle, indent=1, ensure_ascii=False)
        handle.write("\n")

    size = os.path.getsize(TARGET)
    print("scene snapshot: %d actors, %d bytes -> %s"
          % (document["actor_count"], size, TARGET))

    textured = sum(1 for actor in document["actors"]
                   if any(slot and slot.get("texture") for slot in actor.get("materials") or []))
    lights = sum(1 for actor in document["actors"] if actor.get("light"))
    print("  actors with a resolved texture: %d | lights with numbers: %d" % (textured, lights))


# No `if __name__ == "__main__"` guard: run_python executes this with __name__ == "__mcp__", so the
# guard silently did nothing (2026-11-29, "no output"). Nothing imports this module.
main()
