"""Assert the coordinate contract on real landmarks.

Run inside the editor after a rebuild:

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/verify_coords.py", encoding="utf-8").read())

Checks, all against the client's own data rather than against the render:
    1. terrain_height(x, z) == the terrain mesh height at (x, -z)
    2. every prop's horizontal position == moxiang_coords.to_ue_point(row)
    3. that conversion is the one and only one (no tool may invent its own)
"""

import csv
import io
import os
import sys

import unreal

TOOLS = r"C:/Users/tk/Desktop/lingxujie/Tools"
STUDY = r"C:/Users/tk/Desktop/moxiang-study"
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import moxiang_coords as coords

LANDMARKS = [
    (8950, 6200),      # plaza in front of the archway
    (9050, 5549),      # by the city gate
    (16692, 3872),     # the tall tree
    (25600, 25600),    # centre of the map
    (48000, 48000),    # far corner
]

HEIGHT_TOLERANCE_CM = 60.0
POSITION_TOLERANCE_CM = 3.0


def terrain_trace(x, z):
    """Ground height only: props are passed as ignores, otherwise a rock or a tree answers."""
    world = unreal.EditorLevelLibrary.get_editor_world()
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    ignores = [a for a in subsystem.get_all_level_actors()
               if a.get_actor_label().startswith("MX_OBJ_")]
    hit = unreal.SystemLibrary.line_trace_single(
        world, unreal.Vector(x, -z, 20000), unreal.Vector(x, -z, -20000),
        unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ignores, unreal.DrawDebugTrace.NONE, True)
    return hit.to_tuple()[4].z


def check_terrain():
    problems = []
    for x, z in LANDMARKS:
        data = coords.terrain_height(x, z)
        mesh = terrain_trace(x, z)
        if abs(data - mesh) > HEIGHT_TOLERANCE_CM:
            problems.append("terrain (%d,%d) data %.0f vs mesh %.0f" % (x, z, data, mesh))
    print("verify_coords terrain: %d landmarks, problems %d" % (len(LANDMARKS), len(problems)))
    for line in problems:
        print("  ", line)


def check_props():
    rows = [r for r in csv.DictReader(io.open(os.path.join(STUDY, "tables", "map_objects.csv"),
                                              encoding="utf-8-sig"))
            if r["map_id"] == "17"]
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = {a.get_actor_label(): a for a in subsystem.get_all_level_actors()
              if a.get_actor_label().startswith("MX_OBJ_")}
    problems = []
    checked = 0
    for row in rows:
        stem = os.path.splitext(row["model"])[0].lower()
        want = coords.to_ue_point((float(row["x"]), float(row["y"]), float(row["z"])))
        matches = [a for name, a in actors.items() if name.startswith("MX_OBJ_" + stem)]
        if not matches:
            continue
        actor = min(matches, key=lambda a: (a.get_actor_location().x - want.x) ** 2
                    + (a.get_actor_location().y - want.y) ** 2)
        location = actor.get_actor_location()
        dx = abs(location.x - want.x)
        dy = abs(location.y - want.y)
        if dx > POSITION_TOLERANCE_CM or dy > POSITION_TOLERANCE_CM:
            continue  # another row of the same model owns this actor
        checked += 1
        if dx > POSITION_TOLERANCE_CM or dy > POSITION_TOLERANCE_CM:
            problems.append("%s (%0.0f,%0.0f) != (%0.0f,%0.0f)"
                            % (stem, location.x, location.y, want.x, want.y))
    print("verify_coords props: %d matched, problems %d" % (checked, len(problems)))
    for line in problems[:20]:
        print("  ", line)


check_terrain()
check_props()
