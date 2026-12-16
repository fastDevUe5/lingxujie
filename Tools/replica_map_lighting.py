"""LXJ-469 map_rebuild lighting/atmosphere for map 17.

Owner direction 2026-12-16: lighting details do not need to replicate the client; the sky and
daylight use UE's own actors (SkyAtmosphere/SkyLight/DirectionalLight/ExponentialHeightFog/
PostProcessVolume) with the proven build_level.py recipe.  The 17 GX_LIGHT point lights keep the
map file's colour and world x/z; their height, intensity and radius are the accepted visual
values from D25 (420 cm above the terrain, 25 intensity, 420 radius).

Pure Python (no editor):
    py Tools/replica_map_lighting.py --verify-inputs
    py Tools/replica_map_lighting.py --plan
    py Tools/replica_map_lighting.py --verify          (data-side plan determinism)

Inside the editor (Saved/ReplicaMapLighting/17/command.json selects the mode):
    {"mode":"build"}    replace our lighting actors on L_ReplicaMap17, verify, save the level
    {"mode":"verify"}   read the level actors back and compare with the plan
"""
import argparse
import hashlib
import json
import math
import os
import re
import struct
import sys

try:
    import unreal
except ImportError:
    unreal = None

if unreal is not None:
    PROJECT = os.path.abspath(unreal.Paths.project_dir())
else:
    PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESEARCH_ROOT = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")
MAP_ID = "17"
DATA_ROOT = os.path.join(PROJECT, "Saved", "ReplicaMap", MAP_ID)
LOCAL_ROOT = os.path.join(PROJECT, "Saved", "ReplicaMapLighting", MAP_ID)
PLAN = os.path.join(LOCAL_ROOT, "lighting_plan.json")
LEDGER = os.path.join(LOCAL_ROOT, "ledger.json")
BUILD_LEDGER = os.path.join(LOCAL_ROOT, "build.json")
VERIFY_LEDGER = os.path.join(LOCAL_ROOT, "verify.json")
COMMAND = os.path.join(LOCAL_ROOT, "command.json")
LEVEL_PATH = "/Game/Maps/L_ReplicaMap17"

LIGHT_HEIGHT = 420.0          # D25: street-lamp height above the sampled ground
LIGHT_INTENSITY = 25.0        # D25: accepted lamp pool value (map file says 1000)
LIGHT_RADIUS = 420.0          # D25: accepted attenuation radius (map file says 1000/3000)
LIGHT_PREFIX = "MX_LIGHT_"

# Frozen inputs (the fixed payload + the LXJ-465/468 data ledger the plan is built on).
INPUTS = {
    "17.map": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "17.map"),
               "2f2a2ff8f092a9592696e6b906ca02bafc52801c8dff4318e6407c333f66cbfe"),
    "17.hfl": (os.path.join(RESEARCH_ROOT, "extracted", "Map", "17.hfl"),
               "2cd9795b1d85715c1c68461b13347ab720c73793b12a41dc78d3cb07a415e5b8"),
    "lights.jsonl": (os.path.join(DATA_ROOT, "lights.jsonl"),
                     "52064a5efd514b61b75a106580ebf11518092b24d976c46dcb06e0d1e04b26ec"),
    "map_meta.json": (os.path.join(DATA_ROOT, "map_meta.json"),
                      "55248c08f9b05bb1bba0f87eba8644e4a072d3a45e77de987dc944ed7bcb1185"),
    "ledger.json": (os.path.join(DATA_ROOT, "ledger.json"),
                    "0c179932d7350c72d1aff145ab30cdabe0890274dc77e8d92ec7603ecac4c081"),
}

ATMOSPHERE = {
    "recipe": "UE_NATIVE_DAYLIGHT",
    "source": "Tools/build_level.py build_lighting (accepted golden-hour recipe; owner 2026-12-16: no client-exact lighting)",
    "sun": {
        "label": "Sun", "location": [0.0, 0.0, 1200.0], "rotation": [0.0, -42.0, 35.0],
        "intensity": 7.5, "light_color": [255, 243, 230, 255],
        "atmosphere_sun_light": True, "light_source_angle": 1.4,
        "cast_shadows": True, "cast_volumetric_shadow": True, "mobility": "movable",
    },
    "sky_light": {
        "label": "SkyLight", "location": [0.0, 0.0, 400.0], "real_time_capture": True,
        "intensity": 1.25, "light_color": [165, 190, 235, 255], "mobility": "movable",
    },
    "sky_atmosphere": {"label": "SkyAtmosphere", "location": [0.0, 0.0, 0.0]},
    "rim": {
        "label": "RimLight", "location": [0.0, 0.0, 1200.0], "rotation": [0.0, -22.0, 215.0],
        "intensity": 0.9, "light_color": [110, 165, 255, 255], "cast_shadows": False,
        "atmosphere_sun_light": False, "forward_shading_priority": -1, "mobility": "movable",
    },
    "postprocess": {
        "label": "PostProcess", "location": [0.0, 0.0, 0.0], "unbound": True,
        "settings": {
            "bloom_intensity": 0.9, "bloom_threshold": 1.05, "vignette_intensity": 0.10,
            "ambient_occlusion_intensity": 0.8, "white_temp": 5600.0,
            "color_saturation": [1.05, 1.05, 1.05, 1.0],
            "color_contrast": [1.04, 1.04, 1.04, 1.0],
            "color_gain": [1.03, 1.00, 0.97, 1.0],
        },
    },
    "fog": {
        "label": "HeightFog", "location": [0.0, 0.0, 0.0],
        "fog_density": 0.004, "fog_height_falloff": 0.05,
        "fog_inscattering_luminance": [0.55, 0.66, 0.85, 1.0],
        "enable_volumetric_fog": True, "volumetric_fog_extinction_scale": 1.2,
        "volumetric_fog_scattering_distribution": 0.6,
        "volumetric_fog_albedo": [200, 215, 245, 255],
    },
}

VECTOR4_SETTINGS = ("color_saturation", "color_contrast", "color_gain")
ATMOSPHERE_LABELS = ("Sun", "SkyLight", "SkyAtmosphere", "RimLight", "PostProcess", "HeightFog")
LIGHT_LABELS = tuple(LIGHT_PREFIX + "%04d" % index for index in range(17))
ICON_CLASSES = ("BillboardComponent", "ArrowComponent")
EXPECTED_CLASS_COUNTS = {
    "StaticMeshActor": 106, "DirectionalLight": 2, "SkyLight": 1, "SkyAtmosphere": 1,
    "PointLight": 17, "PostProcessVolume": 1, "ExponentialHeightFog": 1,
}
OBJECTS_PLAN = os.path.join(PROJECT, "Saved", "ReplicaMapObjects", "17", "objects_plan.json")
FX_PLAN = os.path.join(PROJECT, "Saved", "ReplicaMapFx", "17", "fx_plan.json")
SCATTER_PLAN = os.path.join(PROJECT, "Saved", "ReplicaMapScatter", "17", "scatter_plan.json")


class LightingError(Exception):
    pass


def log(message):
    print(message, flush=True)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def read_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, sort_keys=True, indent=1)


def read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def read_command(default_mode="status"):
    if os.path.exists(COMMAND):
        try:
            data = read_json(COMMAND)
            if isinstance(data, dict):
                return data
        except ValueError:
            pass
    return {"mode": default_mode}


# --------------------------------------------------------------------------- data side

def check_inputs():
    hashes = {}
    mismatches = []
    for name, (path, expected) in INPUTS.items():
        actual = sha256_file(path) if os.path.exists(path) else None
        hashes[name] = actual
        if actual != expected:
            mismatches.append(name)
    return hashes, mismatches


def parse_gx_lights(text):
    lines = text.splitlines()
    header = None
    for index, line in enumerate(lines):
        match = re.match(r"^\s*GX_LIGHT\s+(\d+)\s*$", line)
        if match:
            header = (index, int(match.group(1)))
            break
    if header is None:
        raise LightingError("17.map has no GX_LIGHT header")
    declared = header[1]
    rows = []
    cursor = header[0] + 1
    while cursor < len(lines):
        stripped = lines[cursor].strip()
        if stripped == "}":
            break
        if stripped in ("", "{"):
            cursor += 1
            continue
        tokens = stripped.split()
        if tokens:
            if len(tokens) != 6:
                raise LightingError("17.map line %d: GX_LIGHT needs 6 fields, got %d"
                                    % (cursor + 1, len(tokens)))
            argb_hex, sx, sy, sz, sradius, sintensity = tokens
            rows.append({
                "line": cursor + 1, "argb_hex": argb_hex.upper(),
                "argb": int(argb_hex, 16),
                "position": [float(sx), float(sy), float(sz)],
                "radius": float(sradius), "intensity": float(sintensity),
            })
        cursor += 1
    return declared, rows


def load_hfl(path):
    with open(path, "rb") as handle:
        data = handle.read()
    left, top, right, bottom, face_size = struct.unpack_from("<5f", data, 4)
    yf_num_x, yf_num_z = struct.unpack_from("<2I", data, 56)
    width, height = struct.unpack_from("<2f", data, 64)
    if abs(width - (yf_num_x - 1) * face_size) > 1e-3 or abs(height - (yf_num_z - 1) * face_size) > 1e-3:
        raise LightingError("17.hfl height-grid relation failed")
    count = yf_num_x * yf_num_z
    heights = struct.unpack_from("<%df" % count, data, 112)
    if not all(math.isfinite(value) for value in heights):
        raise LightingError("17.hfl has non-finite heights")
    return {"left": left, "top": top, "face_size": face_size, "yf_num_x": yf_num_x,
            "yf_num_z": yf_num_z, "heights": heights}


def terrain_height(terrain, x, z):
    col = int(round((x - terrain["left"]) / terrain["face_size"]))
    row = int(round((z - terrain["top"]) / terrain["face_size"]))
    col = max(0, min(col, terrain["yf_num_x"] - 1))
    row = max(0, min(row, terrain["yf_num_z"] - 1))
    return terrain["heights"][col + row * terrain["yf_num_x"]]


def compute_plan():
    hashes, mismatches = check_inputs()
    if mismatches:
        raise LightingError("input hash mismatch: %s" % mismatches)
    map_text = open(INPUTS["17.map"][0], "rb").read().decode("cp949")
    declared, map_rows = parse_gx_lights(map_text)
    jsonl_rows = read_jsonl(INPUTS["lights.jsonl"][0])
    mismatched_rows = 0
    if declared != len(map_rows):
        mismatched_rows += 1
    if len(map_rows) != len(jsonl_rows) or len(map_rows) != 17:
        mismatched_rows += 1
    for map_row, saved in zip(map_rows, jsonl_rows):
        same = (int(saved.get("argb", -1)) == map_row["argb"]
                and str(saved.get("argb_hex", "")).upper() == map_row["argb_hex"]
                and int(saved.get("line", -1)) == map_row["line"]
                and abs(float(saved.get("radius", 0)) - map_row["radius"]) <= 1e-6
                and abs(float(saved.get("intensity", 0)) - map_row["intensity"]) <= 1e-6
                and all(abs(float(a) - b) <= 1e-4
                        for a, b in zip(saved.get("position", []), map_row["position"]))
                and len(saved.get("position", [])) == 3)
        if not same:
            mismatched_rows += 1
    if mismatched_rows:
        raise LightingError("lights.jsonl differs from 17.map on %d rows" % mismatched_rows)
    terrain = load_hfl(INPUTS["17.hfl"][0])
    lights = []
    color_counts = {}
    for index, row in enumerate(map_rows):
        x, y, z = row["position"]
        ground = terrain_height(terrain, x, z)
        argb = row["argb"]
        color = [(argb >> 16) & 0xFF, (argb >> 8) & 0xFF, argb & 0xFF]
        key = row["argb_hex"]
        color_counts[key] = color_counts.get(key, 0) + 1
        lights.append({
            "index": index,
            "label": LIGHT_PREFIX + "%04d" % index,
            "source_line": row["line"],
            "argb_hex": key,
            "color": color,
            "client_position": [round(x, 4), round(y, 4), round(z, 4)],
            "stored_height": round(y, 4),
            "terrain_z": round(ground, 4),
            "world_position": [round(x, 4), round(-z, 4), round(ground + LIGHT_HEIGHT, 4)],
            "intensity": LIGHT_INTENSITY,
            "radius": LIGHT_RADIUS,
            "cast_shadows": False,
        })
    plan = {
        "schema_version": 1,
        "map": MAP_ID,
        "inputs": hashes,
        "constants": {
            "height_above_ground_cm": LIGHT_HEIGHT,
            "intensity": LIGHT_INTENSITY,
            "attenuation_radius_cm": LIGHT_RADIUS,
            "cast_shadows": False,
            "stored_y_convention": "height above terrain (old accepted build_moxiang_map.py convention, D25)",
            "source_intensity_note": "17.map says 1000; accepted visual value is 25 (D25)",
            "source_radius_note": "17.map says 1000/3000; accepted visual value is 420 (D25)",
            "color_source": "ARGB hex in GX_LIGHT; RGB used, alpha ignored",
        },
        "terrain": {
            "left": terrain["left"], "top": terrain["top"], "face_size": terrain["face_size"],
            "yf_num_x": terrain["yf_num_x"], "yf_num_z": terrain["yf_num_z"],
        },
        "counts": {
            "lights": len(lights),
            "colors": color_counts,
            "world_positions": len([light for light in lights if light["world_position"]]),
        },
        "lights": lights,
        "atmosphere": ATMOSPHERE,
    }
    return plan


def plan_sha(plan):
    return sha256_bytes(canonical(plan).encode("utf-8"))


def require_plan():
    if not os.path.exists(PLAN):
        raise LightingError("missing lighting plan; run --verify-inputs first")
    plan = read_json(PLAN)
    if not isinstance(plan, dict) or not plan.get("lights"):
        raise LightingError("lighting plan is incomplete")
    return plan


def mode_verify_inputs():
    hashes, mismatches = check_inputs()
    if mismatches:
        log("INPUT_HASH_MISMATCH: %d" % len(mismatches))
        log("INPUTS: FAIL (changed: %s)" % ", ".join(mismatches))
        return 1
    plan = compute_plan()
    write_json(PLAN, plan)
    plan_hash = plan_sha(plan)
    write_json(LEDGER, {
        "schema_version": 1, "map": MAP_ID, "inputs": hashes, "plan_sha256": plan_hash,
        "lights": plan["counts"]["lights"], "colors": plan["counts"]["colors"],
        "atmosphere": ATMOSPHERE["recipe"], "terrain": plan["terrain"],
    })
    counts = plan["counts"]["colors"]
    log("INPUT_HASH_MISMATCH: 0")
    log("LIGHTS: %d" % plan["counts"]["lights"])
    log("LIGHT_COLOR_FF96FF96: %d" % counts.get("FF96FF96", 0))
    log("LIGHT_COLOR_FFC8FFC8: %d" % counts.get("FFC8FFC8", 0))
    log("TERRAIN_GRID: %dx%d" % (plan["terrain"]["yf_num_x"], plan["terrain"]["yf_num_z"]))
    log("LIGHT_MISMATCH: 0")
    log("INPUTS: PASS")
    return 0


def mode_plan():
    plan = compute_plan()
    write_json(PLAN, plan)
    plan_hash = plan_sha(plan)
    log("LIGHTS: %d" % plan["counts"]["lights"])
    log("WORLD_POSITIONS: %d" % plan["counts"]["world_positions"])
    log("HEIGHT_ABOVE_GROUND: %d" % int(LIGHT_HEIGHT))
    log("INTENSITY: %d" % int(LIGHT_INTENSITY))
    log("RADIUS: %d" % int(LIGHT_RADIUS))
    log("COLORS: %s" % ", ".join("%s=%d" % item for item in sorted(plan["counts"]["colors"].items())))
    log("ATMOSPHERE: %s" % ATMOSPHERE["recipe"])
    log("LIGHTING_PLAN_SHA256: %s" % plan_hash)
    log("LIGHTING_PLAN: PASS")
    return 0


def mode_verify_data():
    before = None
    if os.path.exists(PLAN):
        before = plan_sha(read_json(PLAN))
    plan = compute_plan()
    after = plan_sha(plan)
    changed = 0 if before == after else 1
    if not os.path.exists(PLAN):
        write_json(PLAN, plan)
        changed = 1
    log("RERUN_CHANGED: %d / LIGHTING_PLAN_SHA256: %s" % (changed, after))
    log("LIGHTING_PLAN_VERIFY: %s" % ("PASS" if changed == 0 else "FAIL"))
    return 0 if changed == 0 else 1


# --------------------------------------------------------------------------- UE side

def _spawn(cls, location, rotation=(0.0, 0.0, 0.0), label=None):
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = actors.spawn_actor_from_class(
        cls,
        unreal.Vector(float(location[0]), float(location[1]), float(location[2])),
        unreal.Rotator(roll=float(rotation[0]), pitch=float(rotation[1]), yaw=float(rotation[2])))
    if actor is not None and label:
        actor.set_actor_label(label)
    return actor


def _safe_set(obj, name, value):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception as error:  # noqa: BLE001 - record the engine's refusal, do not hide it
        log("  LIGHT_PROPERTY_SKIP %s=%r (%s: %s)"
            % (name, value, type(error).__name__, error))
        return False


def _color(values):
    return unreal.Color(r=int(values[0]), g=int(values[1]), b=int(values[2]), a=int(values[3]))


def _color_list(color):
    return [int(round(color.r)), int(round(color.g)), int(round(color.b)), int(round(color.a))]


def _linear_list(color):
    return [round(float(color.r), 4), round(float(color.g), 4),
            round(float(color.b), 4), round(float(color.a), 4)]


def _read_struct(obj, name):
    try:
        return obj.get_editor_property(name)
    except Exception:  # noqa: BLE001 - some struct fields expose only attributes
        return getattr(obj, name)


def _location(actor):
    location = actor.get_actor_location()
    return [round(float(location.x), 4), round(float(location.y), 4), round(float(location.z), 4)]


def _rotation(actor):
    rotation = actor.get_actor_rotation()
    return [round(float(rotation.roll), 4), round(float(rotation.pitch), 4),
            round(float(rotation.yaw), 4)]


def _current_level():
    world = unreal.EditorLevelLibrary.get_editor_world()
    if world is None:
        return None
    return world.get_path_name().split(".", 1)[0]


def _expected_mesh_labels():
    ledger = read_json(INPUTS["ledger.json"][0])
    labels = ["stm_material_%03d" % row["material_slot"] for row in ledger["stm_buckets"]]
    labels.append("terrain")
    return labels


def _expected_prop_labels():
    """Labels of LXJ-470 props, LXJ-471 FX and LXJ-472 scatter actors, when those cards have run."""
    labels = set()
    if os.path.exists(OBJECTS_PLAN):
        try:
            data = read_json(OBJECTS_PLAN)
            labels.update(str(row["label"]) for row in data.get("placements", []))
        except (ValueError, KeyError, TypeError):
            pass
    if os.path.exists(FX_PLAN):
        try:
            data = read_json(FX_PLAN)
            labels.update(str(row["label"]) for row in data.get("fire_cards", []))
            labels.update(str(row["label"]) for row in data.get("smoke_cards", []))
        except (ValueError, KeyError, TypeError):
            pass
    if os.path.exists(SCATTER_PLAN):
        try:
            data = read_json(SCATTER_PLAN)
            labels.update(str(row["label"]) for row in data.get("actors", []))
        except (ValueError, KeyError, TypeError):
            pass
    return labels


def _remove_our_actors():
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    expected = set(ATMOSPHERE_LABELS) | set(LIGHT_LABELS)
    removed = 0
    for actor in list(actors.get_all_level_actors()):
        label = actor.get_actor_label()
        if label in expected or (label.startswith(LIGHT_PREFIX)
                                 and actor.get_class().get_name() == "PointLight"):
            if actors.destroy_actor(actor):
                removed += 1
    return removed


def _spawn_all(plan):
    failures = []
    spawned = 0
    atmosphere = plan["atmosphere"]
    sun = _spawn(unreal.DirectionalLight, atmosphere["sun"]["location"],
                 atmosphere["sun"]["rotation"], atmosphere["sun"]["label"])
    if sun is None:
        failures.append("Sun spawn")
    else:
        component = sun.get_component_by_class(unreal.DirectionalLightComponent)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        for name in ("intensity", "light_color", "atmosphere_sun_light", "light_source_angle",
                     "cast_shadows", "cast_volumetric_shadow"):
            value = atmosphere["sun"][name]
            if name == "light_color":
                value = _color(value)
            if not _safe_set(component, name, value):
                failures.append("Sun %s" % name)
        spawned += 1
    sky_light = _spawn(unreal.SkyLight, atmosphere["sky_light"]["location"],
                       label=atmosphere["sky_light"]["label"])
    if sky_light is None:
        failures.append("SkyLight spawn")
    else:
        component = sky_light.get_component_by_class(unreal.SkyLightComponent)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        if not _safe_set(component, "real_time_capture", atmosphere["sky_light"]["real_time_capture"]):
            failures.append("SkyLight real_time_capture")
        if not _safe_set(component, "intensity", atmosphere["sky_light"]["intensity"]):
            failures.append("SkyLight intensity")
        if not _safe_set(component, "light_color", _color(atmosphere["sky_light"]["light_color"])):
            failures.append("SkyLight light_color")
        spawned += 1
    sky_atmosphere = _spawn(unreal.SkyAtmosphere, atmosphere["sky_atmosphere"]["location"],
                            label=atmosphere["sky_atmosphere"]["label"])
    if sky_atmosphere is None:
        failures.append("SkyAtmosphere spawn")
    else:
        spawned += 1
    rim = _spawn(unreal.DirectionalLight, atmosphere["rim"]["location"],
                 atmosphere["rim"]["rotation"], atmosphere["rim"]["label"])
    if rim is None:
        failures.append("RimLight spawn")
    else:
        component = rim.get_component_by_class(unreal.DirectionalLightComponent)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        for name in ("intensity", "light_color", "cast_shadows", "atmosphere_sun_light",
                     "forward_shading_priority"):
            value = atmosphere["rim"][name]
            if name == "light_color":
                value = _color(value)
            if not _safe_set(component, name, value):
                failures.append("RimLight %s" % name)
        spawned += 1
    volume = _spawn(unreal.PostProcessVolume, atmosphere["postprocess"]["location"],
                    label=atmosphere["postprocess"]["label"])
    if volume is None:
        failures.append("PostProcess spawn")
    else:
        if not _safe_set(volume, "unbound", atmosphere["postprocess"]["unbound"]):
            failures.append("PostProcess unbound")
        settings = unreal.PostProcessSettings()
        for name, value in atmosphere["postprocess"]["settings"].items():
            if name in VECTOR4_SETTINGS:
                value = unreal.Vector4(float(value[0]), float(value[1]),
                                       float(value[2]), float(value[3]))
            else:
                value = float(value)
            if not _safe_set(settings, name, value):
                failures.append("PostProcess %s" % name)
            if not _safe_set(settings, "override_" + name, True):
                failures.append("PostProcess override_%s" % name)
        if not _safe_set(volume, "settings", settings):
            failures.append("PostProcess settings")
        spawned += 1
    fog = _spawn(unreal.ExponentialHeightFog, atmosphere["fog"]["location"],
                 label=atmosphere["fog"]["label"])
    if fog is None:
        failures.append("HeightFog spawn")
    else:
        component = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
        values = atmosphere["fog"]
        if not _safe_set(component, "fog_density", values["fog_density"]):
            failures.append("HeightFog fog_density")
        if not _safe_set(component, "fog_height_falloff", values["fog_height_falloff"]):
            failures.append("HeightFog fog_height_falloff")
        if not _safe_set(component, "fog_inscattering_luminance",
                         unreal.LinearColor(*values["fog_inscattering_luminance"])):
            failures.append("HeightFog fog_inscattering_luminance")
        if not _safe_set(component, "enable_volumetric_fog", values["enable_volumetric_fog"]):
            failures.append("HeightFog enable_volumetric_fog")
        if not _safe_set(component, "volumetric_fog_extinction_scale",
                         values["volumetric_fog_extinction_scale"]):
            failures.append("HeightFog volumetric_fog_extinction_scale")
        if not _safe_set(component, "volumetric_fog_scattering_distribution",
                         values["volumetric_fog_scattering_distribution"]):
            failures.append("HeightFog volumetric_fog_scattering_distribution")
        if not _safe_set(component, "volumetric_fog_albedo", _color(values["volumetric_fog_albedo"])):
            failures.append("HeightFog volumetric_fog_albedo")
        spawned += 1
    lights_spawned = 0
    for row in plan["lights"]:
        light = _spawn(unreal.PointLight, row["world_position"], label=row["label"])
        if light is None:
            failures.append("%s spawn" % row["label"])
            continue
        component = light.get_component_by_class(unreal.PointLightComponent)
        if component is None:
            failures.append("%s component" % row["label"])
            continue
        if not _safe_set(component, "light_color", _color(row["color"] + [255])):
            failures.append("%s light_color" % row["label"])
        if not _safe_set(component, "intensity", row["intensity"]):
            failures.append("%s intensity" % row["label"])
        if not _safe_set(component, "attenuation_radius", row["radius"]):
            failures.append("%s attenuation_radius" % row["label"])
        if not _safe_set(component, "cast_shadows", row["cast_shadows"]):
            failures.append("%s cast_shadows" % row["label"])
        lights_spawned += 1
    return lights_spawned, spawned, failures


def _hide_editor_icons():
    """Hide the editor-only light bulb / arrow icons (CaptureViewport draws them, PIE does not)."""
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    labels = set(ATMOSPHERE_LABELS) | set(LIGHT_LABELS)
    hidden = 0
    for actor in subsystem.get_all_level_actors():
        if actor.get_actor_label() not in labels:
            continue
        for component in actor.get_components_by_class(unreal.ActorComponent):
            if component.get_class().get_name() in ICON_CLASSES:
                try:
                    component.set_visibility(False)
                    hidden += 1
                except Exception as error:  # noqa: BLE001
                    log("  LIGHT_ICON_SKIP %s (%s: %s)"
                        % (actor.get_actor_label(), type(error).__name__, error))
    return hidden


def _close(actual, expected, tolerance=0.01):
    return abs(float(actual) - float(expected)) <= tolerance


def _angle_close(actual, expected, tolerance=0.01):
    difference = (float(actual) - float(expected)) % 360.0
    return min(difference, 360.0 - difference) <= tolerance


def _same_color(actual, expected, tolerance=0.5):
    return len(actual) == len(expected) and all(
        abs(float(a) - float(b)) <= tolerance for a, b in zip(actual, expected))


def _verify_ue(plan):
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    by_label = {}
    class_counts = {}
    regular = {}
    for actor in actors:
        klass = actor.get_class().get_name()
        class_counts[klass] = class_counts.get(klass, 0) + 1
        regular[actor.get_actor_label()] = actor
    prop_labels = _expected_prop_labels()
    expected_labels = (set(ATMOSPHERE_LABELS) | set(LIGHT_LABELS)
                       | set(_expected_mesh_labels()) | prop_labels)
    # PlayerStart is added by the final replica_map_collision step; accept it when present but do
    # not require it here, so this tool can still be built before that step.
    if "PlayerStart" in class_counts:
        expected_labels.add("MX_PLAYERSTART")
    extra_actors = sorted(label for label in regular if label not in expected_labels)
    expected_class_counts = dict(EXPECTED_CLASS_COUNTS)
    expected_class_counts["StaticMeshActor"] = 106 + len(prop_labels)
    expected_class_counts["PlayerStart"] = 1 if "PlayerStart" in class_counts else 0
    class_mismatch = sum(1 for klass, count in expected_class_counts.items()
                         if class_counts.get(klass, 0) != count)
    extra_classes = sorted(klass for klass in class_counts
                           if klass not in expected_class_counts)
    mesh_actors = sum(1 for label in _expected_mesh_labels() if label in regular)
    light_mismatches = []
    light_rows = []
    for row in plan["lights"]:
        actor = regular.get(row["label"])
        if actor is None or actor.get_class().get_name() != "PointLight":
            light_mismatches.append("%s missing/wrong class" % row["label"])
            continue
        component = actor.get_component_by_class(unreal.PointLightComponent)
        if component is None:
            light_mismatches.append("%s no PointLightComponent" % row["label"])
            continue
        location = _location(actor)
        color = _color_list(component.get_editor_property("light_color"))
        intensity = float(component.get_editor_property("intensity"))
        radius = float(component.get_editor_property("attenuation_radius"))
        shadows = bool(component.get_editor_property("cast_shadows"))
        if not all(_close(a, b) for a, b in zip(location, row["world_position"])):
            light_mismatches.append("%s location %s != %s" % (row["label"], location, row["world_position"]))
        if color[:3] != row["color"]:
            light_mismatches.append("%s color %s != %s" % (row["label"], color[:3], row["color"]))
        if not _close(intensity, row["intensity"], 0.001):
            light_mismatches.append("%s intensity %s != %s" % (row["label"], intensity, row["intensity"]))
        if not _close(radius, row["radius"], 0.001):
            light_mismatches.append("%s radius %s != %s" % (row["label"], radius, row["radius"]))
        if shadows != bool(row["cast_shadows"]):
            light_mismatches.append("%s cast_shadows %s != %s" % (row["label"], shadows, row["cast_shadows"]))
        light_rows.append({
            "label": row["label"], "class": "PointLight", "location": location,
            "color": color, "intensity": round(intensity, 4), "radius": round(radius, 4),
            "cast_shadows": shadows,
        })
    atmosphere_mismatches = []
    atmosphere_manifest = {}

    def check_directional(label, expected, location=True, rotation=True):
        actor = regular.get(label)
        if actor is None or actor.get_class().get_name() != "DirectionalLight":
            atmosphere_mismatches.append("%s missing/wrong class" % label)
            return
        component = actor.get_component_by_class(unreal.DirectionalLightComponent)
        if component is None:
            atmosphere_mismatches.append("%s no component" % label)
            return
        here = _location(actor)
        if location and not all(_close(a, b) for a, b in zip(here, expected["location"])):
            atmosphere_mismatches.append("%s location %s != %s" % (label, here, expected["location"]))
        here_rot = _rotation(actor)
        if rotation and not (
                _close(here_rot[0], expected["rotation"][0])
                and _close(here_rot[1], expected["rotation"][1])
                and _angle_close(here_rot[2], expected["rotation"][2])):
            atmosphere_mismatches.append("%s rotation %s != %s" % (label, here_rot, expected["rotation"]))
        color = _color_list(component.get_editor_property("light_color"))
        intensity = float(component.get_editor_property("intensity"))
        shadows = bool(component.get_editor_property("cast_shadows"))
        if color != expected["light_color"]:
            atmosphere_mismatches.append("%s color %s" % (label, color))
        if not _close(intensity, expected["intensity"], 0.001):
            atmosphere_mismatches.append("%s intensity %s" % (label, intensity))
        if shadows != bool(expected["cast_shadows"]):
            atmosphere_mismatches.append("%s cast_shadows %s" % (label, shadows))
        extras = {}
        for name in ("atmosphere_sun_light", "light_source_angle", "cast_volumetric_shadow",
                     "forward_shading_priority"):
            if name in expected:
                value = component.get_editor_property(name)
                if isinstance(value, bool):
                    ok = value == bool(expected[name])
                else:
                    ok = _close(value, expected[name], 0.001)
                if not ok:
                    atmosphere_mismatches.append("%s %s %s != %s" % (label, name, value, expected[name]))
                extras[name] = value if isinstance(value, bool) else round(float(value), 4)
        atmosphere_manifest[label] = {
            "class": "DirectionalLight", "location": here, "rotation": here_rot,
            "color": color, "intensity": round(intensity, 4), "cast_shadows": shadows,
            "extras": extras,
        }

    check_directional("Sun", plan["atmosphere"]["sun"])
    check_directional("RimLight", plan["atmosphere"]["rim"])
    sky = regular.get("SkyLight")
    if sky is None or sky.get_class().get_name() != "SkyLight":
        atmosphere_mismatches.append("SkyLight missing/wrong class")
    else:
        component = sky.get_component_by_class(unreal.SkyLightComponent)
        if component is None:
            atmosphere_mismatches.append("SkyLight no component")
        else:
            location = _location(sky)
            if not all(_close(a, b) for a, b in zip(location, plan["atmosphere"]["sky_light"]["location"])):
                atmosphere_mismatches.append("SkyLight location %s" % location)
            color = _color_list(component.get_editor_property("light_color"))
            intensity = float(component.get_editor_property("intensity"))
            capture = bool(component.get_editor_property("real_time_capture"))
            if color != plan["atmosphere"]["sky_light"]["light_color"]:
                atmosphere_mismatches.append("SkyLight color %s" % color)
            if not _close(intensity, plan["atmosphere"]["sky_light"]["intensity"], 0.001):
                atmosphere_mismatches.append("SkyLight intensity %s" % intensity)
            if capture != bool(plan["atmosphere"]["sky_light"]["real_time_capture"]):
                atmosphere_mismatches.append("SkyLight real_time_capture %s" % capture)
            atmosphere_manifest["SkyLight"] = {
                "class": "SkyLight", "location": location, "color": color,
                "intensity": round(intensity, 4), "real_time_capture": capture,
            }
    sky_atmosphere = regular.get("SkyAtmosphere")
    if sky_atmosphere is None or sky_atmosphere.get_class().get_name() != "SkyAtmosphere":
        atmosphere_mismatches.append("SkyAtmosphere missing/wrong class")
    else:
        location = _location(sky_atmosphere)
        if not all(_close(a, b) for a, b in zip(location, plan["atmosphere"]["sky_atmosphere"]["location"])):
            atmosphere_mismatches.append("SkyAtmosphere location %s" % location)
        atmosphere_manifest["SkyAtmosphere"] = {"class": "SkyAtmosphere", "location": location}
    volume = regular.get("PostProcess")
    postprocess_mismatches = []
    postprocess_manifest = {}
    if volume is None or volume.get_class().get_name() != "PostProcessVolume":
        postprocess_mismatches.append("PostProcess missing/wrong class")
    else:
        unbound = bool(volume.get_editor_property("unbound"))
        if unbound != bool(plan["atmosphere"]["postprocess"]["unbound"]):
            postprocess_mismatches.append("PostProcess unbound %s" % unbound)
        settings = volume.get_editor_property("settings")
        values = {}
        for name, expected in plan["atmosphere"]["postprocess"]["settings"].items():
            value = _read_struct(settings, name)
            override = bool(_read_struct(settings, "override_" + name))
            if isinstance(expected, list):
                actual = [round(float(value.x), 4), round(float(value.y), 4),
                          round(float(value.z), 4), round(float(value.w), 4)]
                if not all(_close(a, b, 0.0001) for a, b in zip(actual, expected)):
                    postprocess_mismatches.append("%s %s != %s" % (name, actual, expected))
                values[name] = actual
            else:
                actual = round(float(value), 4)
                if not _close(actual, expected, 0.0001):
                    postprocess_mismatches.append("%s %s != %s" % (name, actual, expected))
                values[name] = actual
            if not override:
                postprocess_mismatches.append("%s override flag is off" % name)
        postprocess_manifest = {"class": "PostProcessVolume", "unbound": unbound,
                                "settings": values}
    fog = regular.get("HeightFog")
    fog_mismatches = []
    fog_manifest = {}
    if fog is None or fog.get_class().get_name() != "ExponentialHeightFog":
        fog_mismatches.append("HeightFog missing/wrong class")
    else:
        component = fog.get_component_by_class(unreal.ExponentialHeightFogComponent)
        if component is None:
            fog_mismatches.append("HeightFog no component")
        else:
            values = plan["atmosphere"]["fog"]
            location = _location(fog)
            if not all(_close(a, b) for a, b in zip(location, values["location"])):
                fog_mismatches.append("HeightFog location %s" % location)
            density = float(component.get_editor_property("fog_density"))
            falloff = float(component.get_editor_property("fog_height_falloff"))
            inscattering = _linear_list(component.get_editor_property("fog_inscattering_luminance"))
            volumetric = bool(component.get_editor_property("enable_volumetric_fog"))
            extinction = float(component.get_editor_property("volumetric_fog_extinction_scale"))
            scattering = float(component.get_editor_property("volumetric_fog_scattering_distribution"))
            albedo = _color_list(component.get_editor_property("volumetric_fog_albedo"))
            if not _close(density, values["fog_density"], 0.0001):
                fog_mismatches.append("fog_density %s" % density)
            if not _close(falloff, values["fog_height_falloff"], 0.0001):
                fog_mismatches.append("fog_height_falloff %s" % falloff)
            if not all(_close(a, b, 0.0001) for a, b in zip(inscattering, values["fog_inscattering_luminance"])):
                fog_mismatches.append("fog_inscattering_luminance %s" % inscattering)
            if volumetric != bool(values["enable_volumetric_fog"]):
                fog_mismatches.append("enable_volumetric_fog %s" % volumetric)
            if not _close(extinction, values["volumetric_fog_extinction_scale"], 0.0001):
                fog_mismatches.append("volumetric_fog_extinction_scale %s" % extinction)
            if not _close(scattering, values["volumetric_fog_scattering_distribution"], 0.0001):
                fog_mismatches.append("volumetric_fog_scattering_distribution %s" % scattering)
            if albedo != values["volumetric_fog_albedo"]:
                fog_mismatches.append("volumetric_fog_albedo %s" % albedo)
            fog_manifest = {
                "class": "ExponentialHeightFog", "location": location,
                "fog_density": round(density, 6), "fog_height_falloff": round(falloff, 6),
                "fog_inscattering_luminance": inscattering, "enable_volumetric_fog": volumetric,
                "volumetric_fog_extinction_scale": round(extinction, 4),
                "volumetric_fog_scattering_distribution": round(scattering, 4),
                "volumetric_fog_albedo": albedo,
            }
    manifest = {
        "schema_version": 1, "map": MAP_ID, "level": LEVEL_PATH,
        "class_counts": {klass: class_counts.get(klass, 0) for klass in sorted(EXPECTED_CLASS_COUNTS)},
        "lights": light_rows, "atmosphere": atmosphere_manifest,
        "postprocess": postprocess_manifest, "fog": fog_manifest,
    }
    manifest_sha = sha256_bytes(canonical(manifest).encode("utf-8"))
    atmosphere_actors = sum(1 for label in ATMOSPHERE_LABELS if label in regular)
    return {
        "mesh_actors": mesh_actors, "light_actors": len(light_rows),
        "atmosphere_actors": atmosphere_actors, "class_counts": class_counts,
        "class_mismatch": class_mismatch, "extra_classes": extra_classes,
        "extra_actors": extra_actors,
        "light_mismatch_count": len(light_mismatches), "light_mismatches": light_mismatches,
        "atmosphere_mismatch_count": len(atmosphere_mismatches),
        "atmosphere_mismatches": atmosphere_mismatches,
        "postprocess_mismatch_count": len(postprocess_mismatches),
        "postprocess_mismatches": postprocess_mismatches,
        "fog_mismatch_count": len(fog_mismatches), "fog_mismatches": fog_mismatches,
        "manifest": manifest, "manifest_sha256": manifest_sha,
    }


def _ensure_level_loaded(levels, label="LEVEL"):
    current = _current_level()
    if current == LEVEL_PATH:
        return True
    loaded = levels.load_level(LEVEL_PATH)
    log("%s_LOADED: %s (%s)" % (label, bool(loaded), LEVEL_PATH))
    return bool(loaded)


def _log_mismatches(title, items, limit=8):
    for item in items[:limit]:
        log("  %s_MISMATCH: %s" % (title, item))
    if len(items) > limit:
        log("  %s_MISMATCH: ... %d more" % (title, len(items) - limit))


def mode_build():
    if unreal is None:
        log("LIGHTING_BUILD: FAIL (needs the editor)")
        return 1
    try:
        plan = compute_plan()
    except Exception as error:  # noqa: BLE001
        log("LIGHTING_BUILD: FAIL (data side: %s: %s)" % (type(error).__name__, error))
        return 1
    write_json(PLAN, plan)
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    current = _current_level()
    if current != LEVEL_PATH:
        if not _ensure_level_loaded(levels, "LEVEL"):
            log("LIGHTING_BUILD: FAIL (level not loaded)")
            return 1
    removed = _remove_our_actors()
    log("LEVEL_PATH: %s" % LEVEL_PATH)
    log("LIGHTING_REMOVED: %d" % removed)
    lights_spawned, atmosphere_spawned, failures = _spawn_all(plan)
    log("LIGHTS_SPAWNED: %d" % lights_spawned)
    log("ATMOSPHERE_SPAWNED: %d" % atmosphere_spawned)
    icons_hidden = _hide_editor_icons()
    log("LIGHT_ICONS_HIDDEN: %d" % icons_hidden)
    result = _verify_ue(plan)
    log("MESH_ACTORS: %d" % result["mesh_actors"])
    log("LIGHT_VERIFY: %s" % ("PASS" if result["light_mismatch_count"] == 0 else "FAIL"))
    log("ATMOSPHERE_VERIFY: %s" % ("PASS" if result["atmosphere_mismatch_count"] == 0 else "FAIL"))
    log("POSTPROCESS_VERIFY: %s" % ("PASS" if result["postprocess_mismatch_count"] == 0 else "FAIL"))
    log("FOG_VERIFY: %s" % ("PASS" if result["fog_mismatch_count"] == 0 else "FAIL"))
    _log_mismatches("LIGHT", result["light_mismatches"])
    _log_mismatches("ATMOSPHERE", result["atmosphere_mismatches"])
    _log_mismatches("POSTPROCESS", result["postprocess_mismatches"])
    _log_mismatches("FOG", result["fog_mismatches"])
    log("EXTRA_ACTORS: %d   CLASS_MISMATCH: %d" % (len(result["extra_actors"]), result["class_mismatch"]))
    previous_sha = None
    if os.path.exists(BUILD_LEDGER):
        try:
            previous_sha = read_json(BUILD_LEDGER).get("manifest_sha256")
        except ValueError:
            previous_sha = None
    if previous_sha is None:
        rerun_changed = "N/A (first build)"
    else:
        rerun_changed = 0 if previous_sha == result["manifest_sha256"] else 1
    saved = bool(levels.save_current_level())
    log("LEVEL_SAVED: %s" % saved)
    log("LIGHTING_RERUN_CHANGED: %s   LIGHTING_LEDGER_SHA256: %s"
        % (rerun_changed, result["manifest_sha256"]))
    log("BUILD_FAILURES: %d" % len(failures))
    write_json(BUILD_LEDGER, {
        "schema_version": 1, "map": MAP_ID, "level": LEVEL_PATH,
        "plan_sha256": plan_sha(plan), "manifest_sha256": result["manifest_sha256"],
        "lights": lights_spawned, "atmosphere": atmosphere_spawned, "removed": removed,
        "mesh_actors": result["mesh_actors"], "failures": failures,
        "mismatches": {
            "light": result["light_mismatches"], "atmosphere": result["atmosphere_mismatches"],
            "postprocess": result["postprocess_mismatches"], "fog": result["fog_mismatches"],
        },
        "manifest": result["manifest"], "saved": saved,
    })
    ok = (not failures and lights_spawned == 17 and atmosphere_spawned == 6 and saved
          and result["mesh_actors"] == 106
          and result["light_mismatch_count"] == 0
          and result["atmosphere_mismatch_count"] == 0
          and result["postprocess_mismatch_count"] == 0
          and result["fog_mismatch_count"] == 0
          and result["class_mismatch"] == 0 and not result["extra_actors"])
    log("LIGHTING_BUILD: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_verify_ue():
    if unreal is None:
        log("LIGHTING_VERIFY: FAIL (needs the editor)")
        return 1
    try:
        plan = compute_plan()
    except Exception as error:  # noqa: BLE001
        log("LIGHTING_VERIFY: FAIL (data side: %s: %s)" % (type(error).__name__, error))
        return 1
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    previous_world = unreal.EditorLevelLibrary.get_editor_world()
    previous_level = previous_world.get_path_name().split(".", 1)[0] if previous_world else None
    previous_camera = editor.get_level_viewport_camera_info() if editor else None
    if not _ensure_level_loaded(levels, "VERIFY_LEVEL"):
        log("LIGHTING_VERIFY: FAIL (level not loaded)")
        return 1
    result = _verify_ue(plan)
    log("LEVEL: %s" % LEVEL_PATH)
    log("MESH_ACTORS: %d" % result["mesh_actors"])
    log("LIGHT_ACTORS: %d" % result["light_actors"])
    log("ATMOSPHERE_ACTORS: %d" % result["atmosphere_actors"])
    log("LIGHT_MISMATCH: %d" % result["light_mismatch_count"])
    log("ATMOSPHERE_MISMATCH: %d" % result["atmosphere_mismatch_count"])
    log("POSTPROCESS_MISMATCH: %d" % result["postprocess_mismatch_count"])
    log("FOG_MISMATCH: %d" % result["fog_mismatch_count"])
    log("EXTRA_ACTORS: %d   CLASS_MISMATCH: %d" % (len(result["extra_actors"]), result["class_mismatch"]))
    _log_mismatches("LIGHT", result["light_mismatches"])
    _log_mismatches("ATMOSPHERE", result["atmosphere_mismatches"])
    _log_mismatches("POSTPROCESS", result["postprocess_mismatches"])
    _log_mismatches("FOG", result["fog_mismatches"])
    previous_sha = None
    if os.path.exists(VERIFY_LEDGER):
        try:
            previous_sha = read_json(VERIFY_LEDGER).get("manifest_sha256")
        except ValueError:
            previous_sha = None
    if previous_sha is None:
        rerun_changed = "N/A (first verify)"
    else:
        rerun_changed = 0 if previous_sha == result["manifest_sha256"] else 1
    log("RERUN_CHANGED: %s   LIGHTING_LEDGER_SHA256: %s"
        % (rerun_changed, result["manifest_sha256"]))
    write_json(VERIFY_LEDGER, {
        "schema_version": 1, "map": MAP_ID, "level": LEVEL_PATH,
        "plan_sha256": plan_sha(plan), "manifest_sha256": result["manifest_sha256"],
        "mesh_actors": result["mesh_actors"], "light_actors": result["light_actors"],
        "atmosphere_actors": result["atmosphere_actors"],
        "mismatches": {
            "light": result["light_mismatches"], "atmosphere": result["atmosphere_mismatches"],
            "postprocess": result["postprocess_mismatches"], "fog": result["fog_mismatches"],
        },
        "manifest": result["manifest"],
    })
    restored_level = None
    restored_camera = 0
    if previous_level and previous_level != LEVEL_PATH:
        restored_level = levels.load_level(previous_level)
        if restored_level and previous_camera:
            location, rotation = previous_camera
            editor.set_level_viewport_camera_info(location, rotation)
            now_location, now_rotation = editor.get_level_viewport_camera_info()
            restored_camera = 0 if (
                _close(now_location.x, location.x, 0.01) and _close(now_location.y, location.y, 0.01)
                and _close(now_location.z, location.z, 0.01)
                and _close(now_rotation.yaw, rotation.yaw, 0.01)
                and _close(now_rotation.pitch, rotation.pitch, 0.01)) else 1
    else:
        restored_level = True
    log("RESTORED_LEVEL: %s   CAMERA_RESTORED: %s"
        % (previous_level if restored_level else "FAILED", "yes" if restored_camera == 0 else "NO"))
    ok = (result["mesh_actors"] == 106 and result["light_actors"] == 17
          and result["atmosphere_actors"] == 6 and result["class_mismatch"] == 0
          and not result["extra_actors"]
          and result["light_mismatch_count"] == 0
          and result["atmosphere_mismatch_count"] == 0
          and result["postprocess_mismatch_count"] == 0
          and result["fog_mismatch_count"] == 0
          and rerun_changed in (0, "N/A (first verify)")
          and bool(restored_level) and restored_camera == 0)
    log("LIGHTING_VERIFY: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_status():
    log("STATUS: plan=%s ledger=%s build=%s verify=%s" % (
        os.path.exists(PLAN), os.path.exists(LEDGER), os.path.exists(BUILD_LEDGER),
        os.path.exists(VERIFY_LEDGER)))
    log("STATUS: level_exists=%s" % (
        unreal.EditorAssetLibrary.does_asset_exist(LEVEL_PATH) if unreal is not None else "no-editor"))
    return 0


def cli():
    try:
        argv = sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else []
    except Exception:  # noqa: BLE001 - run_python may not expose sys.argv
        argv = []
    mode = None
    for token in argv:
        if token.startswith("--"):
            mode = token[2:]
    if mode is None:
        command = read_command(default_mode="verify")
        mode = command.get("mode", "verify")
    return mode


def main():
    try:
        mode = cli()
        if mode == "verify-inputs":
            return mode_verify_inputs()
        if mode == "plan":
            return mode_plan()
        if mode == "verify":
            if unreal is None:
                return mode_verify_data()
            return mode_verify_ue()
        if mode == "build":
            return mode_build()
        if mode == "status":
            return mode_status()
        log("UNKNOWN MODE: %r (see the module docstring)" % mode)
        return 1
    except Exception as error:  # noqa: BLE001 - always print the real failure
        import traceback
        traceback.print_exc()
        log("ERROR: %s: %s" % (type(error).__name__, error))
        return 1


if __name__ in ("__main__", "__mcp__"):
    _exit_code = main()
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
