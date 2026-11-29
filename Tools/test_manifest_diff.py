"""Exercise level_manifest.diff on synthetic snapshots, including the case that broke it.

A bug in `diff` disabled the whole loss-detection path for every rebuild that removed an actor: the report
raised KeyError, build_level's except clause logged and continued, and the shell gate found no lost file to
fail on. A test that only ever compares snapshots where nothing was removed would never have caught it, so
this builds four cases explicitly - nothing changed, an actor removed, an actor added, an actor moved - and
checks each result.

Runs inside the editor (level_manifest imports unreal):

    bash Tools/uepy.sh Tools/test_manifest_diff.py
"""

import importlib
import os
import sys

import unreal

TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import level_manifest  # noqa: E402

importlib.reload(level_manifest)


def actor(label, x=0.0, y=0.0, z=0.0, material=None, light=None):
    entry = {"label": label, "class": "StaticMeshActor", "x": x, "y": y, "z": z}
    if material:
        entry["materials"] = [{"material": material}]
    if light:
        entry["light"] = light
    return entry


def snapshot(entries):
    return {"actor_count": len(entries), "actors": entries}


A = actor("A", material="/Game/M/M_A")
B = actor("B", x=100.0, material="/Game/M/M_B")
L = actor("L", light={"intensity": 25.0, "attenuation_radius": 420.0})

CASES = (
    # name, before, after, expected counts
    ("unchanged", snapshot([A, B]), snapshot([A, B]), (0, 0, 0, 0)),
    ("removed one", snapshot([A, B]), snapshot([A]), (1, 0, 0, 0)),
    ("added one", snapshot([A]), snapshot([A, B]), (0, 1, 0, 0)),
    ("moved 200cm", snapshot([A, B]), snapshot([A, actor("B", x=300.0, material="/Game/M/M_B")]),
     (0, 0, 1, 0)),
    ("material changed", snapshot([A]), snapshot([actor("A", material="/Game/M/M_C")]), (0, 0, 0, 1)),
    ("light changed", snapshot([L]), snapshot([actor("L", light={"intensity": 60.0,
                                                               "attenuation_radius": 900.0})]),
     (0, 0, 0, 1)),
    # The exact shape that crashed: only removals, nothing added. `added` must stay empty and the labels
    # must come from the after map, so a removed-only comparison cannot raise.
    ("removed only, many", snapshot([A] + [actor("X%d" % i) for i in range(5)]), snapshot([A]),
     (5, 0, 0, 0)),
)

failures = 0
for name, before, after, expected in CASES:
    try:
        result = level_manifest.diff(before, after)
    except Exception as error:  # noqa: BLE001
        print("  FAIL %-20s raised %r" % (name, error))
        failures += 1
        continue
    counts = (len(result["removed"]), len(result["added"]), len(result["moved"]),
              len(result["changed"]))
    status = "ok  " if counts == expected else "FAIL"
    if counts != expected:
        failures += 1
    print("  %s %-20s removed %d added %d moved %d changed %d (expected %s)"
          % (status, name, counts[0], counts[1], counts[2], counts[3], expected))

    if name == "added one" and result["added"]:
        print("       added label: %s" % result["added"][0]["label"])
    if name == "removed only, many":
        labels = sorted(entry["label"] for entry in result["removed"])
        print("       removed labels: %s" % labels)
        if result["added"]:
            print("       FAIL added should be empty on a removal-only diff")
            failures += 1

print()
print("RESULT: %s (%d failure(s))" % ("PASS" if failures == 0 else "FAIL", failures))
