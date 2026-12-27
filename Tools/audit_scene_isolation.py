"""Audit the agreed architecture: scenes isolated, nothing from the front end has touched the world map.

Checks, all machine-verifiable:
  1. each front-end map carries its own GameMode override, and the world map keeps using the project's
     default (`GlobalDefaultGameMode` in Config/DefaultEngine.ini), which is what it used before this work;
  2. the world level holds no actor created by this feature;
  3. the project default map is the server-list login map (LXJ-564: the packaged client enters at
     L_Login; the flow then OpenLevel()s L_CharMake -> L_CharSelect -> L_ReplicaMap17, LXJ-586).

    bash Tools/uepy.sh Tools/audit_scene_isolation.py

Notes on the two things this script cannot ask the engine for:
  * the GameMode override lives on the WorldSettings actor, not on the UWorld asset (asking the asset raises
    "Failed to find property 'default_game_mode' on 'World'"), so each map is loaded to read it;
  * AssetRegistry.get_referencers needs an options argument Python does not expose in this build; the
    cross-scene reference rule is instead checked by construction in Docs/SCENE-ARCHITECTURE.md (the
    front-end maps only reference their own GameMode classes and the daylight actors).
"""

import io
import os

import unreal

FRONT = (
    ("L_Login", "LXJLoginGameMode"),
    ("L_CharMake", "LXJCharMakeGameMode"),
    ("L_CharSelect", "LXJSelectGameMode"),
)
WORLD = "L_ReplicaMap17"
WORLD_MODE = "LXJGameMode"
MAP_DIR = "/Game/Maps"
INI = r"C:/Users/tk/Desktop/lingxujie/Config/DefaultEngine.ini"

levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
problems = 0


def report(ok, text):
    global problems
    if not ok:
        problems += 1
    print("%s %s" % ("OK  " if ok else "FAIL", text))


def game_mode_of(map_name):
    if not levels.load_level("%s/%s" % (MAP_DIR, map_name)):
        return "<not loadable>"
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    mode = world.get_world_settings().get_editor_property("default_game_mode")
    return mode.get_name() if mode else None


print("== 1. scene -> GameMode ==")
for name, expected in FRONT:
    actual = game_mode_of(name)
    report(actual == expected, "%-12s override %-22s (expected %s)" % (name, actual or "<none>", expected))

world_override = game_mode_of(WORLD)
report(world_override is None,
       "%-12s override %-22s (expected none: it uses the project default)" % (WORLD, world_override or "<none>"))

ini = io.open(INI, encoding="utf-8", errors="replace").read() if os.path.exists(INI) else ""
default_mode = [line.split("=", 1)[1].strip() for line in ini.splitlines()
                if line.startswith("GlobalDefaultGameMode=")]
report(bool(default_mode) and default_mode[0].endswith("." + WORLD_MODE),
       "project default GameMode: %s" % (default_mode[0] if default_mode else "<missing>"))

default_map = [line.split("=", 1)[1].strip() for line in ini.splitlines()
               if line.startswith("GameDefaultMap=")]
# LXJ-564 (owner: clicking 进入游戏 must enter the client): the client entry is the server-list
# screen. The old expectation (default map = the world) was the pre-front-end contract.
report(bool(default_map) and default_map[0] == "/Game/Maps/L_Login.L_Login",
       "GameDefaultMap: %s (expected /Game/Maps/L_Login.L_Login, LXJ-564 client entry)"
       % (default_map[0] if default_map else "<missing>"))

print("")
print("== 2. the world level has no actor from this feature ==")
levels.load_level("%s/%s" % (MAP_DIR, WORLD))
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
suspect = [actor.get_actor_label() for actor in actors
           if actor.get_actor_label().startswith(("MX_CREATION", "CreationPreview"))]
report(not suspect, "world actors: %d, feature leftovers: %s" % (len(actors), suspect or "none"))

print("")
print("RESULT: %d problem(s)" % problems)

# Leave the editor on the flow's entry point rather than on the world map: being parked on Lanzhou while the
# work is in the front end reads as "still editing the old scene" (owner feedback, 2026-11-29).
levels.load_level("%s/%s" % (MAP_DIR, "L_Login"))
print("editor left on /Game/Maps/L_Login")
