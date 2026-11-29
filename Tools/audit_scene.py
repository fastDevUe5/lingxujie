"""One-shot scene audit for the Lanzhou map: run this before and after a change.

Runs inside the editor (MCP `run_python`), prints a compact PASS/FAIL report and returns the number
of failed checks. It covers the traps that cost time this session:

    - props missing or duplicated against map_objects.csv
    - material slots that are empty / WorldGridMaterial (buckets and props)
    - buckets whose manifest says `masked` but whose material is not MASKED
    - actors hidden in the editor or in game
    - props that ended up completely below the ground

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/audit_scene.py", encoding="utf-8").read())
"""

import csv
import json
import os
import sys

import unreal

TOOLS = r"C:/Users/tk/Desktop/lingxujie/Tools"
ARCH = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/17_arch.json"
TABLE = r"C:/Users/tk/Desktop/moxiang-study/tables/map_objects.csv"
EXCLUDED = {"map_17_greenbush", "map_17_greentree", "map_17_redbush", "map_17_redtree"}

if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)


def _props_expected():
    labels = set()
    with open(TABLE, encoding="utf-8-sig") as handle:
        rows = [r for r in csv.DictReader(handle) if r.get("map_id") == "17"]
    for index, row in enumerate(rows):
        model = row["model"]
        stem = os.path.splitext(model)[0].lower()
        if stem in EXCLUDED or model.lower().endswith(".chr"):
            continue
        labels.add("MX_OBJ_%s_%03d" % (stem, index))
    return labels


def _ground_at(x, y, z):
    """Terrain-only ground height under the point (ignores props and buildings).

    Placement uses a short window that can legitimately land on a rock or a floor; for the burial
    check we want the land under the prop, so everything else is ignored and the trace starts high.
    """
    world = unreal.EditorLevelLibrary.get_editor_world()
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    ignores = [a for a in subsystem.get_all_level_actors()
               if a.get_actor_label().startswith(("MX_OBJ_", "MX_LZ_"))]
    hit = unreal.SystemLibrary.line_trace_single(
        world, unreal.Vector(x, y, z + 2500.0), unreal.Vector(x, y, z - 2000.0),
        unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, True, ignores,
        unreal.DrawDebugTrace.NONE, True)
    if hit is None or not hit.to_tuple()[0]:
        return None
    return float(hit.to_tuple()[4].z)


def main():
    import place_objects  # noqa: F401 - makes sure the module loads inside the editor
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = list(subsystem.get_all_level_actors())
    labels = [a.get_actor_label() for a in actors]
    failures = []

    print("actors: %d" % len(actors))
    print("  MX_LZ_ %d | MX_OBJ_ %d" % (
        sum(1 for l in labels if l.startswith("MX_LZ_")),
        sum(1 for l in labels if l.startswith("MX_OBJ_"))))

    expected = _props_expected()
    actual = {l for l in labels if l.startswith("MX_OBJ_")}
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    print("props vs table: expected %d actual %d missing %d extra %d"
          % (len(expected), len(actual), len(missing), len(extra)))
    if missing or extra:
        failures.append("props table")
        print("  missing:", missing[:10])
        print("  extra:", extra[:10])

    bad = []
    hidden = []
    for actor in actors:
        label = actor.get_actor_label()
        try:
            if actor.is_temporarily_hidden_in_editor() or actor.get_actor_hidden_in_game():
                hidden.append(label)
        except Exception:  # noqa: BLE001 - lights do not expose the flag
            pass
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if component is None:
            continue
        for index in range(component.get_num_materials()):
            material = component.get_material(index)
            if material is None or material.get_name().startswith("WorldGrid"):
                bad.append((label, index))
    print("WorldGrid/empty material slots: %d %s" % (len(bad), bad[:5]))
    if bad:
        failures.append("empty slots")
    print("hidden actors: %d %s" % (len(hidden), hidden[:5]))
    if hidden:
        failures.append("hidden actors")

    masked_needed = []
    if os.path.exists(ARCH):
        with open(ARCH, encoding="utf-8") as handle:
            manifest = json.load(handle)
        flags = {g["label"]: bool(g.get("masked")) for g in manifest.get("groups", [])}
        for actor in actors:
            label = actor.get_actor_label()
            if label not in flags or not flags[label]:
                continue
            component = actor.get_component_by_class(unreal.StaticMeshComponent)
            if component is None or component.get_num_materials() == 0:
                continue
            material = component.get_material(0)
            is_masked = material.get_editor_property("blend_mode") == unreal.BlendMode.BLEND_MASKED
            if not is_masked:
                masked_needed.append(label)
    print("masked-needed-but-opaque buckets: %d %s" % (len(masked_needed), masked_needed[:5]))
    if masked_needed:
        failures.append("masked buckets")

    invisible = []
    for actor in actors:
        label = actor.get_actor_label()
        if not label.startswith("MX_OBJ_"):
            continue
        location = actor.get_actor_location()
        origin, extent = actor.get_actor_bounds(False)
        ground = _ground_at(location.x, location.y, location.z)
        if ground is None:
            continue
        if (origin.z + extent.z) - ground <= 0.0:
            invisible.append(label)
    print("props below ground: %d %s" % (len(invisible), invisible[:5]))
    if invisible:
        failures.append("buried props")

    print("RESULT: %s" % ("PASS" if not failures else "FAIL " + ", ".join(failures)))
    return len(failures)


if __name__ == "__main__":
    raise SystemExit(0 if not main() else 1)
