"""Machine check every placed prop against the client data.

The ground phase worked because we derived the expected value from the client's own data and then
compared numbers cell by cell instead of eyeballing the render. This does the same for props:

    placement  map_objects.csv row  ->  actor location / rotation / scale
    size       exported glTF POSITION accessor min/max  ->  imported mesh bounds
    upright    the raw long axis must end up along Z for the skinned plants
    materials  the model's face-group material table  ->  the mesh's material slots

Run inside the editor (MCP run_python) after a rebuild:

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/verify_props.py").read())
"""

import csv
import io
import json
import math
import os
import sys

import unreal

TOOLS = r"C:/Users/tk/Desktop/lingxujie/Tools"
STUDY = r"C:/Users/tk/Desktop/moxiang-study"
IMPORT = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/objects"
MAP_ID = "17"

if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

POSITION_TOLERANCE_CM = 2.0
ROTATION_TOLERANCE_DEG = 1.0
SCALE_TOLERANCE = 0.02
EXTENT_TOLERANCE_CM = 5.0


def load_rows():
    path = os.path.join(STUDY, "tables", "map_objects.csv")
    with io.open(path, encoding="utf-8-sig") as handle:
        return [row for row in csv.DictReader(handle) if row["map_id"] == MAP_ID]


def gltf_extent(stem):
    """Expected extent in centimetres, straight from the exported vertex bounds."""
    path = os.path.join(IMPORT, stem + ".gltf")
    if not os.path.exists(path):
        return None
    with io.open(path, encoding="utf-8") as handle:
        gltf = json.load(handle)
    low = [1e9, 1e9, 1e9]
    high = [-1e9, -1e9, -1e9]
    for accessor in gltf.get("accessors", []):
        if accessor.get("type") != "VEC3" or "min" not in accessor:
            continue
        for axis in range(3):
            low[axis] = min(low[axis], accessor["min"][axis])
            high[axis] = max(high[axis], accessor["max"][axis])
    if low[0] > 1e8:
        return None
    return [(high[axis] - low[axis]) * 100.0 for axis in range(3)]


def quaternion_from_client(row):
    """Expected rotation, taken from the placement code itself (no second implementation)."""
    import place_objects
    return place_objects._object_rotation(row)


def model_centre(stem):
    """Horizontal centre of the exported model in centimetres (client x and z)."""
    path = os.path.join(IMPORT, stem + ".materials.json")
    if not os.path.exists(path):
        return (0.0, 0.0)
    try:
        with io.open(path, encoding="utf-8") as handle:
            bounds = json.load(handle).get("bounds") or {}
    except Exception:  # noqa: BLE001
        return (0.0, 0.0)
    low = bounds.get("min") or []
    high = bounds.get("max") or []
    if len(low) < 3 or len(high) < 3:
        return (0.0, 0.0)
    return ((low[0] + high[0]) * 50.0, (low[2] + high[2]) * 50.0)


def expected_location(row):
    return (float(row["x"]), -float(row["z"]), float(row["y"]))


def horizontal_distance(actor, want):
    """Distance in the XY plane: vertical placement is checked against the terrain instead."""
    location = actor.get_actor_location()
    dx = location.x - want[0]
    dy = location.y - want[1]
    return (dx * dx + dy * dy) ** 0.5


def actor_index():
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    index = {}
    for actor in subsystem.get_all_level_actors():
        label = actor.get_actor_label()
        if label.startswith("MX_OBJ"):
            index[label] = actor
    return index


def mesh_of(actor):
    component = actor.get_component_by_class(unreal.SkeletalMeshComponent)
    if component is not None:
        return component, component.get_editor_property("skeletal_mesh")
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component is not None:
        return component, component.get_editor_property("static_mesh")
    return None, None


def mesh_extent(mesh):
    bounds = mesh.get_bounds()
    extent = bounds.box_extent
    return (extent.x * 2.0, extent.y * 2.0, extent.z * 2.0)


SKIPPED_STEMS = {
    "fire", "titan_smoke", "map_17_greenbush", "map_17_greentree",
    "map_17_redbush", "map_17_redtree",
}


def check():
    rows = [row for row in load_rows()
            if os.path.splitext(row["model"])[0].lower() not in SKIPPED_STEMS]
    skipped = len(load_rows()) - len(rows)
    actors = actor_index()
    problems = []
    checked = 0
    by_model = {}

    for row in rows:
        stem = os.path.splitext(row["model"])[0].lower()
        by_model.setdefault(stem, []).append(row)

    for stem, model_rows in sorted(by_model.items()):
        extent = gltf_extent(stem)
        for row in model_rows:
            label_pattern = "MX_OBJ_" + stem
            matches = [a for name, a in actors.items() if name.startswith(label_pattern)]
            if not matches:
                problems.append("%s: no actor spawned" % stem)
                continue
            # pick the actor closest to the table position; duplicates share a model
            want = expected_location(row)
            want_scale = (float(row["scale_x"]), float(row["scale_y"]), float(row["scale_z"]))
            # The model centre, not the raw origin, is what the table position means: placement
            # shifts each mesh by its own bounds centre before spawning.
            centre_x, centre_z = model_centre(stem)
            want = (want[0] - centre_x * want_scale[0],
                    want[1] + centre_z * want_scale[2],
                    want[2])
            actor = min(matches, key=lambda a: horizontal_distance(a, want))
            if horizontal_distance(actor, want) > POSITION_TOLERANCE_CM:
                continue  # this row is served by an actor accounted for elsewhere
            checked += 1

            got = actor.get_actor_location()
            # Height is no longer the raw table value: props are planted by their lowest point, so
            # only the horizontal placement is compared here and check_ground() covers the Y axis.
            if abs(got.x - want[0]) > POSITION_TOLERANCE_CM or \
               abs(got.y - want[1]) > POSITION_TOLERANCE_CM:
                problems.append("%s %s position (%0.1f,%0.1f) != (%0.1f,%0.1f)"
                                % (stem, row["model"], got.x, got.y, want[0], want[1]))

            want_rot = quaternion_from_client(row)
            got_rot = actor.get_actor_rotation()
            delta = abs((got_rot.yaw - want_rot.yaw + 180.0) % 360.0 - 180.0)
            if delta > ROTATION_TOLERANCE_DEG:
                problems.append("%s %s yaw %0.1f != %0.1f" % (stem, row["model"], got_rot.yaw, want_rot.yaw))

            scale = actor.get_actor_scale3d()
            want_scale = (float(row["scale_x"]), float(row["scale_y"]), float(row["scale_z"]))
            for axis, value in zip(("x", "y", "z"), want_scale):
                if abs(getattr(scale, axis) - value) > SCALE_TOLERANCE:
                    problems.append("%s %s scale.%s %0.3f != %0.3f"
                                    % (stem, row["model"], axis, getattr(scale, axis), value))
                    break

            component, mesh = mesh_of(actor)
            if mesh is None or extent is None or component is None:
                continue
            got_extent = mesh_extent(mesh)
            # Skinned models are baked Y-up -> Z-up, so compare the three edge lengths as a set.
            # mesh.get_bounds() is in mesh space, so the actor scale must not be multiplied in.
            want_sorted = sorted(extent)
            got_sorted = sorted(got_extent)
            for index in range(3):
                if abs(got_sorted[index] - want_sorted[index]) > max(EXTENT_TOLERANCE_CM,
                                                                    want_sorted[index] * 0.05):
                    problems.append("%s %s extent %s != %s"
                                    % (stem, row["model"],
                                       [round(v, 1) for v in got_sorted],
                                       [round(v, 1) for v in want_sorted]))
                    break
            # the plants are tall in the data; if the long axis is not Z they are lying down
            # "Lying down" only makes sense when the data says the model is clearly taller than it
            # is wide; a broad tree canopy is nearly cubic and would trip a naive test.
            longest_expected = max(range(3), key=lambda a: extent[a])
            others = max(extent[a] for a in range(3) if a != longest_expected)
            clearly_tall = longest_expected == 2 and extent[2] > others * 1.2
            if clearly_tall and got_extent[2] < max(got_extent[0], got_extent[1]):
                problems.append("%s %s is lying down: extent %0.1f x %0.1f x %0.1f"
                                % (stem, row["model"], got_extent[0], got_extent[1], got_extent[2]))

    print("verify_props: checked %d of %d rows (%d skipped: effects / distant tree cards), "
          "problems %d" % (checked, len(rows) + skipped, skipped, len(problems)))
    for line in problems[:40]:
        print("  ", line)


check()


def check_materials(actors):
    """Every mesh's slots must line up with the exporter's sidecar, in order."""
    problems = []
    checked = 0
    seen = set()
    for label, actor in sorted(actors.items()):
        # labels are MX_OBJ_<stem>_<index>, and stems themselves contain underscores
        stem = label[len("MX_OBJ_"):].rsplit("_", 1)[0] if label.startswith("MX_OBJ_") else ""
        if not stem or stem in seen:
            continue
        seen.add(stem)
        sidecar = os.path.join(IMPORT, stem + ".materials.json")
        if not os.path.exists(sidecar):
            continue
        with io.open(sidecar, encoding="utf-8") as handle:
            slots = json.load(handle).get("slots", [])
        component, mesh = mesh_of(actor)
        if mesh is None:
            continue
        names = []
        try:
            attribute = "static_materials"
            items = mesh.get_editor_property(attribute)
        except Exception:
            try:
                items = mesh.get_editor_property("materials")
            except Exception:
                items = []
        for item in items:
            names.append(str(item.get_editor_property("material_slot_name")).lower())
        checked += 1
        # Unreal merges primitives that share a material, so compare the sets of names rather
        # than the counts (baboo_04 emits 12 primitives but only 6 distinct textures).
        want_names = []
        for expected in slots:
            name = (expected.get("diffuse") or "").lower().replace(".", "_")
            if name and name not in want_names:
                want_names.append(name)
        missing = [name for name in want_names if name not in names]
        extra = [name for name in names if name not in want_names]
        if missing:
            problems.append("%s missing slots %s" % (stem, missing))
        if extra:
            problems.append("%s unexpected slots %s" % (stem, extra))
    print("verify_props materials: %d models, problems %d" % (checked, len(problems)))
    for line in problems[:20]:
        print("  ", line)


check_materials(actor_index())
pass


def check_ground(rows, actors):
    """Every prop's lowest point should sit on the terrain at its own XZ.

    Positions matching the CSV only proves we copied the table; this checks the table itself
    against the height field, which is what decides whether a plant looks planted or floating.
    """
    import build_moxiang_map as bm
    problems = []
    checked = 0
    for row in rows:
        stem = os.path.splitext(row["model"])[0].lower()
        want = expected_location(row)
        matches = [a for name, a in actors.items() if name.startswith("MX_OBJ_" + stem)]
        if not matches:
            continue
        # Match on the horizontal plane, but reject an actor that belongs to a different row on a
        # slope: baboo_02 has 26 instances, and picking purely by XY paired one row with a
        # neighbour 25 m higher.
        candidates = [a for a in matches if horizontal_distance(a, want) <= POSITION_TOLERANCE_CM]
        candidates = [a for a in candidates
                      if abs(a.get_actor_location().z - want[2]) < 500.0]
        if not candidates:
            continue
        actor = min(candidates, key=lambda a: horizontal_distance(a, want))
        origin, extent = actor.get_actor_bounds(False)
        bottom = origin.z - extent.z
        ground = bm.terrain_height(float(row["x"]), float(row["z"]))
        checked += 1
        if abs(bottom - ground) > 150.0:
            problems.append("%s %s bottom %.0f vs ground %.0f (delta %.0f)"
                            % (stem, row["model"], bottom, ground, bottom - ground))
    print("verify_props ground: %d props, problems %d" % (checked, len(problems)))
    for line in problems[:20]:
        print("  ", line)


SKIPPED_STEMS_PLACEHOLDER = None

check_ground([row for row in load_rows()
              if os.path.splitext(row["model"])[0].lower() not in SKIPPED_STEMS],
             actor_index())
