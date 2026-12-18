"""LXJ-544: verify the non-zero-angle prop yaw formula on maps 17 and 103 (data side).

The fixed CN2025 client applies an object's axis+angle rotation as the row-vector S*R*T
(standard Rodrigues matrix: Reports/ghidra-scene-semantics.json 0x6500fb80/0x6500f630).
Map 17 and 103 MOD props are exported with X negated (glTF = (-clientX, clientHeight, clientZ)),
imported by Interchange as UE local (-clientX, clientZ, clientY) (x,y,z -> x,z,y).  Solving
cos(yaw) = -cos(angle), sin(yaw) = sin(angle) gives actor yaw = (180 - deg(angle)) % 360
(L114 / LXJ-534); the old deg(angle) + 180 only coincided for zero-angle rows.

This tool reads only the fixed MOD files (read-only) and the landed plans:
  * Saved/ReplicaMapObjects/17/objects_plan.json (Tools/replica_map_objects.py --convert)
  * Saved/CharMakeProps/plan.json              (Tools/prepare_103_props.py)
and checks:
  1. every placement yaw equals (180 - deg(angle)) % 360 (angle = rotation_4[3]);
  2. the changed-row counts vs the old +180 formula (map 17: 2/121, 103: 27/36) and that the
     zero-angle rows stay 180 (119 + 9);
  3. for sampled MOD vertices of a changed row on each map, the client row-vector transform
     mapped to UE equals the plan's actor transform with the new yaw within 0.05 cm (plan
     values are rounded to 4 decimals), while the old +180 yaw is off by more than 1 cm.

    py Tools/verify_prop_yaw_maps.py
    # expected:
    # PROP_YAW_MAPS: PASS map17_changed=2/121 map103_changed=27/36 new_max_error_cm=0.0060
    #   old_max_error_cm=575.911 zero_angle_rows_180=119+9 samples=...
"""

import json
import math
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESEARCH = os.environ.get("LXJ_RESEARCH_ROOT") or r"C:\Users\tk\Desktop\moxiang-study"
MAP_DIR = os.path.join(RESEARCH, "extracted", "Map")
PLAN17 = os.path.join(PROJECT, "Saved", "ReplicaMapObjects", "17", "objects_plan.json")
PLAN103 = os.path.join(PROJECT, "Saved", "CharMakeProps", "plan.json")

sys.path.insert(0, os.path.join(PROJECT, "Tools"))
import export_mod_gltf as eg  # noqa: E402
import prepare_103_props as p103  # noqa: E402

failures = []


def check(condition, message):
    if not condition:
        failures.append(message)
        print("FAIL", message)


def rodrigues(axis, angle):
    x, y, z = axis
    c, s = math.cos(angle), math.sin(angle)
    t = 1.0 - c
    return [
        [x * x * t + c, y * x * t - s * z, s * y + x * z * t],
        [s * z + y * x * t, y * y * t + c, y * z * t - s * x],
        [x * z * t - s * y, s * x + y * z * t, z * z * t + c],
    ]


def client_to_ue_point(p):
    return (p[0], -p[2], p[1])


def client_transform(p, rotation4, scale, translation):
    sx, sy, sz = scale
    ax, ay, az, angle = rotation4
    r = rodrigues((ax, ay, az), angle)
    px, py, pz = p[0] * sx, p[1] * sy, p[2] * sz
    wx = px * r[0][0] + py * r[1][0] + pz * r[2][0]
    wy = px * r[0][1] + py * r[1][1] + pz * r[2][1]
    wz = px * r[0][2] + py * r[1][2] + pz * r[2][2]
    return (wx + translation[0], wy + translation[1], wz + translation[2])


def ue_actor_point(p_client, location, ue_scale, yaw_deg):
    # MOD X-negated glTF after UE import: local axes (-clientX, clientZ, clientY); ue_scale is
    # given in UE axes (sx, sz, sy).
    sx, sy, sz = ue_scale
    lx, ly, lz = -p_client[0] * sx, p_client[2] * sy, p_client[1] * sz
    yaw = math.radians(yaw_deg)
    c, s = math.cos(yaw), math.sin(yaw)
    rx = lx * c - ly * s
    ry = lx * s + ly * c
    return (rx + location[0], ry + location[1], lz + location[2])


def sample_points(mod_path, use_p103_parser=False, limit=200):
    if use_p103_parser:
        objs = p103.parse_mod_objects(mod_path)
    else:
        objs = eg.parse(mod_path)
    points = []
    for obj in objs:
        if obj.get("marker") not in (eg.MESH_MARKER, getattr(eg, "MOD_MESH_MARKER", None)):
            continue
        clean = [p for p in obj.get("positions", []) if max(abs(v) for v in p) < 1e6]
        points.extend(clean[:limit])
    return points


def max_transform_error(points, rotation4, scale, translation, location, ue_scale, yaw_deg):
    worst = 0.0
    for p in points:
        a = client_to_ue_point(client_transform(p, rotation4, scale, translation))
        b = ue_actor_point(p, location, ue_scale, yaw_deg)
        worst = max(worst, max(abs(a[i] - b[i]) for i in range(3)))
    return worst


def check_plan(plan, name, count_expected, changed_expected, zero_expected, sample_specs):
    placements = plan.get("placements", [])
    changed = []
    zero_rows = 0
    for row in placements:
        r4 = row.get("client_rotation") if "client_rotation" in row else row.get("rotation_4")
        check(r4 is not None and len(r4) == 4, "%s %s missing rotation_4" % (name, row.get("label")))
        if not r4:
            continue
        axis = r4[:3]
        check(all(abs(a - b) < 1e-6 for a, b in zip(axis, (0.0, 1.0, 0.0))),
              "%s %s rotation axis %r != (0,1,0)" % (name, row.get("label"), axis))
        angle = float(r4[3])
        client_yaw = math.degrees(angle)
        new_yaw = (180.0 - client_yaw) % 360.0
        old_yaw = (client_yaw + 180.0) % 360.0
        got = float(row["rotation"][2])
        check(abs(got - round(new_yaw, 4)) <= 1e-4,
              "%s %s yaw %.4f != new formula %.4f (old +180 would be %.4f)" % (
                  name, row.get("label"), got, new_yaw, old_yaw))
        check(abs(row["rotation"][0]) < 1e-6 and abs(row["rotation"][1]) < 1e-6,
              "%s %s roll/pitch not zero" % (name, row.get("label")))
        rule = str(row.get("rotation_rule", ""))
        check("180 - deg(angle)" in rule, "%s %s rotation_rule %r missing new formula" % (
            name, row.get("label"), rule))
        if abs(angle) < 1e-9:
            zero_rows += 1
            check(abs(got - 180.0) <= 1e-4, "%s %s zero angle yaw %.4f != 180" % (
                name, row.get("label"), got))
        if abs((new_yaw - old_yaw + 180.0) % 360.0 - 180.0) > 1e-4:
            changed.append(row)
    check(len(placements) == count_expected, "%s placements %d != %d" % (
        name, len(placements), count_expected))
    check(len(changed) == changed_expected, "%s changed rows %d != %d" % (
        name, len(changed), changed_expected))
    check(zero_rows == zero_expected, "%s zero-angle rows %d != %d" % (
        name, zero_rows, zero_expected))

    new_max = 0.0
    old_max = 0.0
    samples = 0
    for spec in sample_specs:
        row = None
        for item in placements:
            label = item.get("label", "")
            if spec["match"] in label and (
                    spec.get("angle_sign") is None or
                    (float(item.get("client_rotation", item.get("rotation_4"))[3]) > 0) ==
                    (spec["angle_sign"] > 0)):
                row = item
                break
        check(row is not None, "%s sample row %s not found" % (name, spec["match"]))
        if row is None:
            continue
        r4 = row.get("client_rotation") if "client_rotation" in row else row.get("rotation_4")
        if "client_scale" in row and "client_translation" in row:
            client_scale = row["client_scale"]
            client_translation = row["client_translation"]
            ue_scale = row["scale"]
            location = row["location"]
        else:
            # Map 17 plan rows: client scale_3 -> UE scale (sx, sz, sy); this map only has uniform
            # scales, so the axis order does not change the sample error.
            sx, sy, sz = row["scale"]
            client_scale = (sx, sy, sz)
            ue_scale = (sx, sz, sy)
            location = row["location"]
            # The plan stores UE location (x, -clientZ, placedZ); map17 has no separate client
            # translation field, so rebuild a matching base in client axes (rotation/scale deltas
            # around it are what the check compares).
            client_translation = (location[0], location[2], -location[1])
        points = sample_points(os.path.join(MAP_DIR, spec["mod"]),
                               use_p103_parser=spec.get("use_p103", False))
        check(len(points) > 0, "%s sample mod %s has no vertices" % (name, spec["mod"]))
        samples += len(points)
        client_yaw = math.degrees(float(r4[3]))
        new_yaw = (180.0 - client_yaw) % 360.0
        old_yaw = (client_yaw + 180.0) % 360.0
        new_max = max(new_max, max_transform_error(
            points, r4, client_scale, client_translation, location, ue_scale, new_yaw))
        old_max = max(old_max, max_transform_error(
            points, r4, client_scale, client_translation, location, ue_scale, old_yaw))
    check(new_max <= 0.05, "%s new yaw max error %.4f cm > 0.05" % (name, new_max))
    check(old_max > 1.0, "%s old +180 yaw max error %.4f cm <= 1.0" % (name, old_max))
    return changed, new_max, old_max, samples


plan17 = json.load(open(PLAN17, encoding="utf-8"))
plan103 = json.load(open(PLAN103, encoding="utf-8"))

changed17, new17, old17, samples17 = check_plan(
    plan17, "map17", 121, 2, 119,
    [{"match": "basic_grass_02", "mod": "basic_grass_02.mod", "angle_sign": 1}])
changed103, new103, old103, samples103 = check_plan(
    plan103, "map103", 36, 27, 9,
    [{"match": "20_HORSE_01", "mod": "20_horse_01.mod", "use_p103": True},
     {"match": "LOGIN_FLOWER03", "mod": "login_flower03.mod", "use_p103": True, "angle_sign": -1}])

new_max = max(new17, new103)
old_max = max(old17, old103)
status = "PASS" if not failures else "FAIL"
print("PROP_YAW_MAPS: %s map17_changed=%d/121 map103_changed=%d/36 new_max_error_cm=%.4f "
      "old_max_error_cm=%.3f zero_angle_rows_180=119+9 samples=%d" % (
          status, len(changed17), len(changed103), new_max, old_max, samples17 + samples103))
print("INFO map17 changed lines: %s" % ", ".join(
    "%s %.4f->%.4f" % (row.get("source_line"), (row["research_yaw_deg"] + 180.0) % 360.0,
                       row["rotation"][2]) for row in changed17))
print("INFO map103 changed examples: %s" % ", ".join(
    "%s %s %.4f->%.4f" % (row.get("model"), row.get("source_line"), row["research_yaw_deg"],
                          row["rotation"][2]) for row in changed103[:3]))
sys.exit(1 if failures else 0)
