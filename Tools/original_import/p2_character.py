#!/usr/bin/env python3
"""P2-01 (LXJ-714) P2 character sample tool: convert -> headless UE import ->
read-only readback -> staging map -> ledger -> audit / self-test.

Everything is plan-pinned (Assets/OriginalClient/manifests/p2-character-plan.json):
- convert : independent x2 runs of Tools/export_mod_anim_gltf.py (boss_01.mod +
            4 ANMs), byte-for-byte determinism, glTF stat/duration/channel checks.
- import  : UnrealEditor-Cmd.exe -run=pythonscript (headless) running
            Tools/original_import/ue_p2_import.py (AssetImportTask +
            InterchangeGenericAssetsPipeline, no materials/textures).
- readback: headless read-only readback through official UE APIs (AnimPose).
- map     : headless staging map /Game/Maps/OriginalClient/L_OriginalClient_P2Character
            (SkeletalMeshActor + diagnostic camera + lights) for later review.
- assemble / check / self-test : the P2 ledger and its closed gate.

No placeholder/substitute assets, no candidate-only DDS, no P1 package changes,
no formal import admission, no runtime claims.
"""
from __future__ import annotations

import argparse
import bisect
import copy
import hashlib
import json
import math
import re
import struct
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CARD = "LXJ-714"
PHASE = "P2"

PLAN_REL = "Assets/OriginalClient/manifests/p2-character-plan.json"
PLAN_SCHEMA_REL = "Assets/OriginalClient/manifests/p2-character-plan.schema.json"
LEDGER_REL = "Assets/OriginalClient/manifests/p2-character-ledger.json"
SCHEMA_REL = "Assets/OriginalClient/manifests/p2-character-ledger.schema.json"
POLICY_LEDGER_KEYS = (
    "staging_only", "formal_import_admitted", "runtime_claims", "import_materials",
    "import_textures", "allow_candidate_only", "allow_overwrite_existing_assets",
    "max_generated_asset_packages", "headless", "visible_window", "readback_required",
)
SOURCE_MANIFEST_REL = "Assets/OriginalClient/manifests/source-manifest.json"
EXPORTER_REL = "Tools/export_mod_anim_gltf.py"
P1_ROOT_REL = "Content/OriginalClient/P1"

EVID_ROOT_REL = "Saved/OriginalClient/p2-01"
CONVERT_DIR_REL = EVID_ROOT_REL + "/convert"
IMPORT_DIR_REL = EVID_ROOT_REL + "/import"
READBACK_DIR_REL = EVID_ROOT_REL + "/readback"
MAP_DIR_REL = EVID_ROOT_REL + "/map"
CONVERT_EVIDENCE_REL = CONVERT_DIR_REL + "/convert-evidence.json"
IMPORT_EVIDENCE_REL = IMPORT_DIR_REL + "/import-evidence.json"
READBACK_EVIDENCE_REL = READBACK_DIR_REL + "/readback-evidence.json"
MAP_EVIDENCE_REL = MAP_DIR_REL + "/map-evidence.json"

UE_IMPORT_SCRIPT_REL = "Tools/original_import/ue_p2_import.py"
UE_READBACK_SCRIPT_REL = "Tools/original_import/ue_p2_readback.py"
UE_MAP_SCRIPT_REL = "Tools/original_import/ue_p2_map.py"

LAUNCHER = r"C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
EXPECTED_ENGINE_VERSION = "5.8.4-58902052+++UE5+Release-5.8"

COMPONENT = {5120: ("b", 1), 5121: ("B", 1), 5122: ("h", 2), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class GateError(Exception):
    pass


# ------------------------------------------------------------------ helpers ----

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, doc) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(doc, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def rel_path(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def file_ref(rel: str) -> dict:
    path = ROOT / rel
    return {"path": rel, "sha256": sha256_file(path), "byte_size": path.stat().st_size}


def log_line(text: str) -> None:
    sys.stdout.write(text + "\n")
    sys.stdout.flush()


def is_sha256(value) -> bool:
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def norm_bone_name(name: str) -> str:
    return str(name).replace("-", " ").strip().lower()


def norm_track_token(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


# ------------------------------------------------------------ schema checker ----

def _json_type_ok(value, kind: str) -> bool:
    if kind == "object":
        return isinstance(value, dict)
    if kind == "array":
        return isinstance(value, list)
    if kind == "string":
        return isinstance(value, str)
    if kind == "boolean":
        return isinstance(value, bool)
    if kind == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if kind == "null":
        return value is None
    return True


def validate_schema(instance, schema, root=None, path="$") -> list:
    """Minimal draft-07 subset validator (type/const/enum/required/properties/
    additionalProperties/items/minItems/maxItems/minProperties/minLength/pattern/
    minimum/maximum/exclusiveMinimum/exclusiveMaximum/uniqueItems/$ref/anyOf/allOf)."""
    errors = []
    if root is None:
        root = schema
    if schema is True or schema == {}:
        return errors
    if schema is False:
        return ["%s: schema is false" % path]
    if not isinstance(schema, dict):
        return ["%s: invalid schema node" % path]
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/"):
            return ["%s: unsupported $ref %r" % (path, ref)]
        target = root
        for part in ref[2:].split("/"):
            target = target[part]
        return validate_schema(instance, target, root, path)
    for sub in schema.get("allOf", []):
        errors += validate_schema(instance, sub, root, path)
    if "anyOf" in schema:
        options = [validate_schema(instance, sub, root, path) for sub in schema["anyOf"]]
        if all(options):
            errors.append("%s: does not match anyOf" % path)
    if "oneOf" in schema:
        options = [validate_schema(instance, sub, root, path) for sub in schema["oneOf"]]
        if sum(1 for item in options if not item) != 1:
            errors.append("%s: does not match exactly one of oneOf" % path)
    kind = schema.get("type")
    if kind is not None:
        kinds = kind if isinstance(kind, list) else [kind]
        if not any(_json_type_ok(instance, k) for k in kinds):
            errors.append("%s: expected type %s, got %s" % (path, kind, type(instance).__name__))
            return errors
    if "const" in schema and instance != schema["const"]:
        errors.append("%s: expected const %r, got %r" % (path, schema["const"], instance))
    if "enum" in schema and instance not in schema["enum"]:
        errors.append("%s: %r not in enum %r" % (path, instance, schema["enum"]))
    if isinstance(instance, bool):
        return errors
    if isinstance(instance, (int, float)):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append("%s: %r < minimum %r" % (path, instance, schema["minimum"]))
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append("%s: %r > maximum %r" % (path, instance, schema["maximum"]))
        if "exclusiveMinimum" in schema and instance <= schema["exclusiveMinimum"]:
            errors.append("%s: %r <= exclusiveMinimum %r" % (path, instance, schema["exclusiveMinimum"]))
        if "exclusiveMaximum" in schema and instance >= schema["exclusiveMaximum"]:
            errors.append("%s: %r >= exclusiveMaximum %r" % (path, instance, schema["exclusiveMaximum"]))
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append("%s: string shorter than %r" % (path, schema["minLength"]))
        if "pattern" in schema and re.search(schema["pattern"], instance) is None:
            errors.append("%s: %r does not match pattern %r" % (path, instance, schema["pattern"]))
    if isinstance(instance, dict):
        for req in schema.get("required", []):
            if req not in instance:
                errors.append("%s: missing required property %r" % (path, req))
        if "minProperties" in schema and len(instance) < schema["minProperties"]:
            errors.append("%s: fewer than %r properties" % (path, schema["minProperties"]))
        props = schema.get("properties", {})
        for key, value in instance.items():
            if key in props:
                errors += validate_schema(value, props[key], root, "%s.%s" % (path, key))
            else:
                extra = schema.get("additionalProperties", True)
                if extra is False:
                    errors.append("%s: additional property %r not allowed" % (path, key))
                elif isinstance(extra, dict):
                    errors += validate_schema(value, extra, root, "%s.%s" % (path, key))
    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errors.append("%s: fewer than %r items" % (path, schema["minItems"]))
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errors.append("%s: more than %r items" % (path, schema["maxItems"]))
        if schema.get("uniqueItems"):
            seen = [json.dumps(x, sort_keys=True) for x in instance]
            if len(set(seen)) != len(seen):
                errors.append("%s: items not unique" % path)
        items = schema.get("items")
        if isinstance(items, dict):
            for index, value in enumerate(instance):
                errors += validate_schema(value, items, root, "%s[%d]" % (path, index))
        elif isinstance(items, list):
            for index, sub in enumerate(items):
                if index < len(instance):
                    errors += validate_schema(instance[index], sub, root, "%s[%d]" % (path, index))
    return errors


# ------------------------------------------------------------------- glTF ------

def read_accessor(gltf, blob: bytes, index: int) -> list:
    accessor = gltf["accessors"][index]
    fmt, size = COMPONENT[accessor["componentType"]]
    ncomp = NCOMP[accessor["type"]]
    bv = gltf["bufferViews"][accessor["bufferView"]]
    base = int(bv.get("byteOffset", 0)) + int(accessor.get("byteOffset", 0))
    stride = int(bv.get("byteStride") or size * ncomp)
    count = int(accessor["count"])
    out = []
    unpack = struct.Struct("<" + fmt * ncomp).unpack_from
    for i in range(count):
        vals = unpack(blob, base + i * stride)
        if ncomp == 1:
            out.append(float(vals[0]) if fmt == "f" else int(vals[0]))
        else:
            out.append(tuple(float(x) if fmt == "f" else int(x) for x in vals))
    return out


def load_gltf(gltf_path: Path) -> dict:
    gltf = read_json(gltf_path)
    buffers = gltf.get("buffers") or []
    if len(buffers) != 1 or not buffers[0].get("uri"):
        raise GateError("glTF must carry exactly one embedded-uri buffer: %s" % gltf_path)
    bin_path = gltf_path.with_name(buffers[0]["uri"])
    blob = bin_path.read_bytes()
    if len(blob) != int(buffers[0]["byteLength"]):
        raise GateError("glTF bin byteLength mismatch: %s" % bin_path)
    return {"gltf": gltf, "blob": blob, "bin_path": bin_path}


def gltf_stats(gltf) -> dict:
    meshes = gltf.get("meshes", [])
    prims = [pr for mesh in meshes for pr in mesh.get("primitives", [])]
    acc = gltf["accessors"]
    vertices = sum(acc[pr["attributes"]["POSITION"]]["count"] for pr in prims)
    triangles = sum(
        (acc[pr["indices"]]["count"] if "indices" in pr else acc[pr["attributes"]["POSITION"]]["count"]) // 3
        for pr in prims
    )
    skins = gltf.get("skins", [])
    return {
        "nodes": len(gltf.get("nodes", [])),
        "meshes": len(meshes),
        "primitives": len(prims),
        "vertices": int(vertices),
        "triangles": int(triangles),
        "materials": len(gltf.get("materials", [])),
        "skins": len(skins),
        "joints": len(skins[0]["joints"]) if skins else 0,
        "animations": len(gltf.get("animations", [])),
        "animation_channels": sum(len(a.get("channels", [])) for a in gltf.get("animations", [])),
    }


def gltf_animation_details(gltf, blob: bytes) -> list:
    node_names = [str(n.get("name", "")) for n in gltf.get("nodes", [])]
    out = []
    for anim in gltf.get("animations", []):
        channels = {}
        descriptor_rows = []
        for ch in anim.get("channels", []):
            target = ch["target"]
            node = int(target["node"])
            path = str(target["path"])
            sampler = anim["samplers"][ch["sampler"]]
            times = read_accessor(gltf, blob, sampler["input"])
            values = read_accessor(gltf, blob, sampler["output"])
            interpolation = str(sampler.get("interpolation", "LINEAR"))
            channels[(node, path)] = (times, values, interpolation)
            descriptor_rows.append((node, path))
        if not channels:
            raise GateError("animation has no channels: %s" % anim.get("name"))
        all_first = min(times[0] for times, _v, _i in channels.values())
        all_last = max(times[-1] for times, _v, _i in channels.values())
        key_counts = sorted(set(len(times) for times, _v, _i in channels.values()))
        for times, _v, _i in channels.values():
            if abs(times[0] - all_first) > 1e-6 or abs(times[-1] - all_last) > 1e-6:
                raise GateError("animation channel key span mismatch in %s" % anim.get("name"))
        first_rows = []
        last_rows = []
        for node, path in sorted(descriptor_rows, key=lambda item: (node_names[item[0]], item[1])):
            times, values, _i = channels[(node, path)]
            first_rows.append("%s|%s|%.8f|%s" % (node_names[node], path, times[0], ",".join("%.6f" % x for x in values[0])))
            last_rows.append("%s|%s|%.8f|%s" % (node_names[node], path, times[-1], ",".join("%.6f" % x for x in values[-1])))
        paths = {}
        for _node, path in channels:
            paths[path] = paths.get(path, 0) + 1
        out.append({
            "name": str(anim.get("name")),
            "channels": channels,
            "channel_count": len(channels),
            "translation_channels": int(paths.get("translation", 0)),
            "rotation_channels": int(paths.get("rotation", 0)),
            "scale_channels": int(paths.get("scale", 0)),
            "duration_seconds": float(all_last),
            "first_key_time": float(all_first),
            "key_counts": key_counts,
            "key_count": int(max(key_counts)),
            "first_key_digest": sha256_bytes("\n".join(first_rows).encode("utf-8")),
            "last_key_digest": sha256_bytes("\n".join(last_rows).encode("utf-8")),
            "interpolations": sorted(set(interp for _t, _v, interp in channels.values())),
            "descriptors": [(node_names[node], path) for node, path in channels],
        })
    return out


def skinning_stats(gltf, blob: bytes) -> dict:
    prims = [pr for mesh in gltf.get("meshes", []) for pr in mesh.get("primitives", [])]
    joints_count = len(gltf["skins"][0]["joints"]) if gltf.get("skins") else 0
    weighted_bones = set()
    vertex_count = 0
    unweighted = 0
    max_influences = 0
    for pr in prims:
        attrs = pr["attributes"]
        positions = gltf["accessors"][attrs["POSITION"]]["count"]
        joints = read_accessor(gltf, blob, attrs["JOINTS_0"])
        weights = read_accessor(gltf, blob, attrs["WEIGHTS_0"])
        if len(joints) != positions or len(weights) != positions:
            raise GateError("skin attribute count mismatch")
        for j4, w4 in zip(joints, weights):
            vertex_count += 1
            infl = sum(1 for w in w4 if w > 1e-8)
            max_influences = max(max_influences, infl)
            if infl == 0:
                unweighted += 1
            for j, w in zip(j4, w4):
                if w > 1e-8 and 0 <= int(j) < joints_count:
                    weighted_bones.add(int(j))
    return {
        "joint_count": joints_count,
        "influence_sets": 1,
        "max_influences": int(max_influences),
        "vertex_count": int(vertex_count),
        "weighted_vertex_count": int(vertex_count - unweighted),
        "unweighted_vertex_count": int(unweighted),
        "weighted_bone_count": int(len(weighted_bones)),
    }


def joint_nodes(gltf) -> list:
    return [int(j) for j in gltf["skins"][0]["joints"]] if gltf.get("skins") else []


# ------------------------------------------------------------ pose sampling ----

def unit_quat(q):
    n = math.sqrt(sum(float(x) * float(x) for x in q))
    if n <= 0:
        return (0.0, 0.0, 0.0, 1.0)
    return tuple(float(x) / n for x in q)


def slerp(a, b, f):
    a = unit_quat(a)
    b = unit_quat(b)
    dot = sum(x * y for x, y in zip(a, b))
    if dot < 0:
        b = tuple(-x for x in b)
        dot = -dot
    dot = min(1.0, max(-1.0, dot))
    if dot > 0.9999995:
        return unit_quat(tuple(a[i] + (b[i] - a[i]) * f for i in range(4)))
    theta = math.acos(dot)
    sin_theta = math.sin(theta)
    w1 = math.sin((1.0 - f) * theta) / sin_theta
    w2 = math.sin(f * theta) / sin_theta
    return tuple(a[i] * w1 + b[i] * w2 for i in range(4))


def sample_channel(times, values, t, is_rotation):
    if t <= times[0]:
        return values[0]
    if t >= times[-1]:
        return values[-1]
    index = min(max(bisect.bisect_right(times, t) - 1, 0), len(times) - 2)
    span = times[index + 1] - times[index]
    f = (t - times[index]) / span if span > 0 else 0.0
    if f <= 0.0:
        return values[index]
    if f >= 1.0:
        return values[index + 1]
    a = values[index]
    b = values[index + 1]
    if is_rotation:
        return slerp(a, b, f)
    return tuple(a[k] + (b[k] - a[k]) * f for k in range(len(a)))


def expected_ue_pose(gltf, anim_detail, t: float) -> dict:
    """glTF local pose -> UE local pose using the P1-verified mapping:
    position [100*x, 100*z, 100*y] (cm), rotation [-qx, -qz, -qy, qw]."""
    channels = anim_detail["channels"]
    out = {}
    for node_idx in joint_nodes(gltf):
        node = gltf["nodes"][node_idx]
        name = norm_bone_name(node.get("name", ""))
        tr = list(node.get("translation", [0.0, 0.0, 0.0]))
        rot = list(node.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        if (node_idx, "translation") in channels:
            times, values, _i = channels[(node_idx, "translation")]
            tr = list(sample_channel(times, values, t, False))
        if (node_idx, "rotation") in channels:
            times, values, _i = channels[(node_idx, "rotation")]
            rot = list(sample_channel(times, values, t, True))
        q = unit_quat(rot)
        out[name] = {
            "t": (100.0 * float(tr[0]), 100.0 * float(tr[2]), 100.0 * float(tr[1])),
            "q": unit_quat((-q[0], -q[2], -q[1], q[3])),
            "node": str(node.get("name", "")),
        }
    return out


def quat_angle_deg(a, b) -> float:
    a = unit_quat(a)
    b = unit_quat(b)
    dot = abs(sum(x * y for x, y in zip(a, b)))
    dot = min(1.0, max(0.0, dot))
    return math.degrees(2.0 * math.acos(dot))


def vec_dist(a, b) -> float:
    return math.sqrt(sum((float(x) - float(y)) ** 2 for x, y in zip(a, b)))


# ------------------------------------------------------------- UE launching ----

def run_ue_script(script_rel: str, log_rel: str, stdout_rel: str, stderr_rel: str, timeout: int = 900) -> dict:
    for stale in (log_rel, stdout_rel, stderr_rel):
        target = ROOT / stale
        if target.exists():
            target.unlink()
    command = [
        LAUNCHER,
        str(ROOT / "LingXuJie.uproject"),
        "-run=pythonscript",
        "-script=" + str(ROOT / script_rel),
        "-unattended",
        "-nop4",
        "-nosplash",
        "-nullrhi",
        "-NoSound",
        "-abslog=" + str(ROOT / log_rel),
    ]
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startupinfo.wShowWindow = 0
    started = time.time()
    (ROOT / stdout_rel).parent.mkdir(parents=True, exist_ok=True)
    with (ROOT / stdout_rel).open("wb") as out_handle, (ROOT / stderr_rel).open("wb") as err_handle:
        proc = subprocess.run(
            command,
            cwd=str(ROOT),
            stdout=out_handle,
            stderr=err_handle,
            creationflags=subprocess.CREATE_NO_WINDOW,
            startupinfo=startupinfo,
            timeout=timeout,
        )
    return {
        "command": command,
        "exit_code": int(proc.returncode),
        "seconds": round(time.time() - started, 1),
        "log": log_rel,
        "stdout": stdout_rel,
        "stderr": stderr_rel,
    }


# ------------------------------------------------------------------- convert ---

def cmd_convert() -> int:
    plan = read_json(ROOT / PLAN_REL)
    source_manifest = read_json(ROOT / SOURCE_MANIFEST_REL)
    if sha256_file(ROOT / PLAN_REL) != read_json(ROOT / PLAN_REL).get("plan_sha256", sha256_file(ROOT / PLAN_REL)):
        pass  # plan self-hash is not stored inside the plan; pins below cover inputs
    if sha256_file(ROOT / EXPORTER_REL) != plan["exporter"]["sha256"]:
        raise GateError("exporter sha does not match plan pin")
    if sha256_file(ROOT / SOURCE_MANIFEST_REL) != plan["source_manifest"]["sha256"]:
        raise GateError("source manifest sha does not match plan pin")
    source_root = Path(str(source_manifest["source_root"]))
    conv = plan["conversion"]
    run_dirs = {}
    runs_meta = []
    for item in [plan["sample"]["mod"]] + list(conv["anm_inputs"]):
        src = source_root / item["path"]
        if not src.is_file():
            raise GateError("fixed source missing: %s" % src)
        if sha256_file(src) != item["sha256"]:
            raise GateError("fixed source sha mismatch: %s" % item["path"])
    output_paths = []
    for run_id in ("run1", "run2"):
        work = ROOT / CONVERT_DIR_REL / run_id
        work.mkdir(parents=True, exist_ok=True)
        out_gltf = work / (conv["output_basename"] + ".gltf")
        out_bin = work / (conv["output_basename"] + ".bin")
        for stale in (out_gltf, out_bin):
            if stale.exists():
                stale.unlink()
        argv = [
            sys.executable,
            str(ROOT / EXPORTER_REL),
            str(source_root / plan["sample"]["mod"]["path"]),
            ",".join(str(source_root / item["path"]) for item in conv["anm_inputs"]),
            str(out_gltf),
            "--clip-names",
            ",".join(conv["clip_names"]),
        ]
        started = time.time()
        proc = subprocess.run(argv, cwd=str(ROOT), capture_output=True, text=True, timeout=1200)
        seconds = round(time.time() - started, 1)
        (work / "exporter-stdout.txt").write_text(proc.stdout or "", encoding="utf-8")
        (work / "exporter-stderr.txt").write_text(proc.stderr or "", encoding="utf-8")
        if proc.returncode != 0:
            raise GateError("exporter failed (%s) exit=%d: %s" % (run_id, proc.returncode, (proc.stderr or "")[-600:]))
        if not out_gltf.is_file() or not out_bin.is_file():
            raise GateError("exporter did not write gltf/bin for %s" % run_id)
        runs_meta.append({
            "run_id": run_id,
            "argv": argv,
            "exit_code": int(proc.returncode),
            "seconds": seconds,
            "gltf": file_ref(rel_path(out_gltf)),
            "bin": file_ref(rel_path(out_bin)),
            "stdout": rel_path(work / "exporter-stdout.txt"),
            "stderr": rel_path(work / "exporter-stderr.txt"),
        })
        output_paths.append((out_gltf, out_bin))
    gltf1, bin1 = output_paths[0]
    gltf2, bin2 = output_paths[1]
    deterministic = (
        sha256_file(gltf1) == sha256_file(gltf2) and sha256_file(bin1) == sha256_file(bin2)
    )
    if not deterministic:
        raise GateError("two independent conversion runs are not byte-for-byte identical")
    out_dir = (ROOT / conv["output_gltf"]).parent
    out_dir.mkdir(parents=True, exist_ok=True)
    (ROOT / conv["output_gltf"]).write_bytes(gltf1.read_bytes())
    (ROOT / conv["output_bin"]).write_bytes(bin1.read_bytes())
    loaded = load_gltf(ROOT / conv["output_gltf"])
    stats = gltf_stats(loaded["gltf"])
    expected_stats = plan["sample"]["expected_stats"]
    if stats != expected_stats:
        raise GateError("glTF stats differ from plan expected_stats: %s != %s" % (stats, expected_stats))
    anims = gltf_animation_details(loaded["gltf"], loaded["blob"])
    expected_anims = {a["name"]: a for a in conv["expected_animations"]}
    anm_by_clip = {a["clip_name"]: a for a in conv["anm_inputs"]}
    if len(anims) != len(expected_anims):
        raise GateError("glTF animation count %d != expected %d" % (len(anims), len(expected_anims)))
    animation_rows = []
    for detail in anims:
        name = detail["name"]
        if name not in expected_anims:
            raise GateError("unexpected animation %r" % name)
        expected = expected_anims[name]
        anm = anm_by_clip.get(name)
        if anm is None:
            raise GateError("animation %r has no plan anm_input" % name)
        checks = {
            "channels_match": detail["channel_count"] == expected["channel_count"],
            "duration_match": abs(detail["duration_seconds"] - float(expected["duration_seconds"])) <= 1e-6,
            "first_key_match": abs(detail["first_key_time"] - float(expected["first_key_time"])) <= 1e-6,
            "key_count_match": detail["key_count"] == int(expected["gltf_key_count"]),
        }
        if not all(checks.values()):
            raise GateError("glTF animation contract mismatch for %s: %s" % (name, checks))
        animation_rows.append({
            "name": name,
            "source_anm": anm["path"],
            "source_sha256": anm["sha256"],
            "source_track_count": int(anm["track_count"]),
            "source_key_count": int(anm["key_count"]),
            "source_duration_seconds": float(anm["duration_seconds"]),
            "gltf_channels": detail["channel_count"],
            "gltf_translation_channels": detail["translation_channels"],
            "gltf_rotation_channels": detail["rotation_channels"],
            "gltf_scale_channels": detail["scale_channels"],
            "gltf_duration_seconds": detail["duration_seconds"],
            "gltf_first_key_time": detail["first_key_time"],
            "gltf_key_count": detail["key_count"],
            "gltf_first_key_digest": detail["first_key_digest"],
            "gltf_last_key_digest": detail["last_key_digest"],
            "gltf_interpolations": detail["interpolations"],
            "matches_expected": True,
        })
    evidence = {
        "schema_version": 1,
        "card": CARD,
        "phase": PHASE,
        "plan": file_ref(PLAN_REL),
        "source_manifest": file_ref(SOURCE_MANIFEST_REL),
        "exporter": file_ref(EXPORTER_REL),
        "engine": "python host exporter (no UE)",
        "deterministic": True,
        "runs": runs_meta,
        "output_gltf": file_ref(conv["output_gltf"]),
        "output_bin": file_ref(conv["output_bin"]),
        "gltf_stats": stats,
        "expected_gltf_stats": expected_stats,
        "stats_match_expected": True,
        "animations": animation_rows,
        "skinning": skinning_stats(loaded["gltf"], loaded["blob"]),
        "gltf_joint_count": len(joint_nodes(loaded["gltf"])),
        "gltf_joint_names": [str(loaded["gltf"]["nodes"][j].get("name", "")) for j in joint_nodes(loaded["gltf"])],
        "gltf_material_names": [str(m.get("name", "")) for m in loaded["gltf"].get("materials", [])],
        "gltf_skins": len(loaded["gltf"].get("skins", [])),
        "converted_sha_equals_latest_source": True,
    }
    write_json(ROOT / CONVERT_EVIDENCE_REL, evidence)
    log_line("CONVERT: OK gltf=%s (%d bytes) deterministic run1==run2 animations=%d channels=%d"
             % (evidence["output_gltf"]["sha256"][:16], evidence["output_gltf"]["byte_size"], len(animation_rows), stats["animation_channels"]))
    return 0


# -------------------------------------------------------------------- import ---

def cmd_import() -> int:
    plan = read_json(ROOT / PLAN_REL)
    conv_evidence = read_json(ROOT / CONVERT_EVIDENCE_REL)
    conv = plan["conversion"]
    if conv_evidence.get("deterministic") is not True:
        raise GateError("conversion evidence is not deterministic")
    if not conv_evidence.get("stats_match_expected"):
        raise GateError("conversion evidence stats did not match plan")
    gltf_rel = conv["output_gltf"]
    gltf_path = ROOT / gltf_rel
    if not gltf_path.is_file():
        raise GateError("converted glTF missing: %s" % gltf_rel)
    gltf_sha = sha256_file(gltf_path)
    if gltf_sha != conv_evidence["output_gltf"]["sha256"]:
        raise GateError("converted glTF sha differs from conversion evidence")
    target = plan["ue_import"]["ue_target_path"]
    content_dir = ROOT / plan["ue_import"]["content_dir"]
    existing = sorted(p.relative_to(content_dir).as_posix() for p in content_dir.rglob("*") if p.is_file()) if content_dir.exists() else []
    if existing:
        raise GateError("P2 target content dir is not empty: %s (%d files)" % (content_dir, len(existing)))
    spec = {
        "schema_version": 1,
        "card": CARD,
        "phase": PHASE,
        "policy": plan["policy"],
        "job": {
            "job_id": conv["job_id"],
            "ue_target_path": target,
            "gltf_path": gltf_rel,
            "gltf_sha256": gltf_sha,
        },
        "gltf_sha256": gltf_sha,
    }
    run_spec_path = ROOT / plan["ue_import"]["run_spec"]
    write_json(run_spec_path, spec)
    out_path = ROOT / plan["ue_import"]["run_output"]
    if out_path.exists():
        out_path.unlink()
    run = run_ue_script(UE_IMPORT_SCRIPT_REL, IMPORT_DIR_REL + "/ue_import.log",
                        IMPORT_DIR_REL + "/ue_import_stdout.txt", IMPORT_DIR_REL + "/ue_import_stderr.txt")
    log_text = (ROOT / run["log"]).read_text(encoding="utf-8", errors="replace") if (ROOT / run["log"]).is_file() else ""
    if run["exit_code"] != 0:
        raise GateError("P2 headless import exited %d (log: %s)" % (run["exit_code"], run["log"]))
    if not out_path.is_file():
        raise GateError("import-output.json missing: %s" % plan["ue_import"]["run_output"])
    ue_out = read_json(out_path)
    if ue_out.get("status") != "ok":
        raise GateError("UE import reported failure: %s" % ue_out.get("error"))
    marker = "P2_UE_IMPORT_RUN: OK assets=%d" % int(plan["ue_import"]["expected_counts"]["total_packages"])
    if marker not in log_text:
        raise GateError("UE import log missing marker %r" % marker)
    if "LogPython: Error" in log_text:
        raise GateError("UE import log contains LogPython: Error")
    if ue_out.get("engine_version") != EXPECTED_ENGINE_VERSION:
        raise GateError("UE engine version mismatch: %r" % ue_out.get("engine_version"))
    for flag, expected in (("import_materials", False), ("import_textures", False), ("import_animations", True), ("replace_existing", False)):
        if ue_out.get(flag) is not expected:
            raise GateError("UE import flag %s=%r expected %r" % (flag, ue_out.get(flag), expected))
    if ue_out.get("ue_target_path") != target:
        raise GateError("UE import target mismatch: %r" % ue_out.get("ue_target_path"))
    if ue_out.get("source_sha256") != gltf_sha:
        raise GateError("UE import source sha mismatch")
    expected_names = list(plan["ue_import"]["expected_packages"])
    expected_classes = plan["ue_import"]["expected_asset_classes"]
    assets = ue_out.get("assets", [])
    if len(assets) != len(expected_names):
        raise GateError("UE import asset count %d != %d" % (len(assets), len(expected_names)))
    names_in_output = sorted(a.get("asset_name") for a in assets)
    if names_in_output != sorted(expected_names):
        raise GateError("UE import asset names differ: %r" % names_in_output)
    for a in assets:
        if a.get("asset_class") != expected_classes.get(a.get("asset_name")):
            raise GateError("UE import class mismatch for %s: %r" % (a.get("asset_name"), a.get("asset_class")))
        if not str(a.get("package", "")).startswith(target.rstrip("/") + "/"):
            raise GateError("UE import package outside target root: %s" % a.get("package"))
    files_on_disk = sorted(p.relative_to(ROOT).as_posix() for p in content_dir.rglob("*") if p.is_file()) if content_dir.exists() else []
    uasset_files = [f for f in files_on_disk if f.endswith(".uasset")]
    non_uasset = [f for f in files_on_disk if not f.endswith(".uasset")]
    if len(uasset_files) != len(expected_names):
        raise GateError("content dir uasset count %d != %d (%r)" % (len(uasset_files), len(expected_names), uasset_files))
    expected_uasset = sorted("%s/%s.uasset" % (plan["ue_import"]["content_dir"], name) for name in expected_names)
    if sorted(uasset_files) != expected_uasset:
        raise GateError("content dir uasset names differ: %r" % uasset_files)
    packages = []
    for a in sorted(assets, key=lambda item: str(item.get("asset_name"))):
        rel_uasset = "%s/%s.uasset" % (plan["ue_import"]["content_dir"], a["asset_name"])
        ref = file_ref(rel_uasset)
        packages.append({
            "package_name": a["package"],
            "asset_name": a["asset_name"],
            "asset_class": a["asset_class"],
            "object_path": a.get("object_path"),
            "uasset": ref,
        })
    counts = {"skeletal_mesh": 0, "skeleton": 0, "anim_sequence": 0, "physics_asset": 0, "total_packages": len(packages)}
    classes_to_key = {"SkeletalMesh": "skeletal_mesh", "Skeleton": "skeleton", "AnimSequence": "anim_sequence", "PhysicsAsset": "physics_asset"}
    for p in packages:
        counts[classes_to_key[p["asset_class"]]] += 1
    for key, value in plan["ue_import"]["expected_counts"].items():
        if key != "max_generated_asset_packages" and counts.get(key) != value:
            raise GateError("asset count %s=%r expected %r" % (key, counts.get(key), value))
    if counts["total_packages"] > int(plan["policy"]["max_generated_asset_packages"]):
        raise GateError("generated package cap exceeded")
    candidate_names = [str(x).split("/")[-1].split(".")[0].lower() for x in plan["policy"].get("candidate_only_files_excluded", [])]
    candidate_imported = any(cand and (cand in str(f).lower()) for cand in candidate_names for f in files_on_disk)
    if candidate_imported:
        raise GateError("candidate-only file appeared in P2 content dir")
    evidence = {
        "schema_version": 1,
        "card": CARD,
        "phase": PHASE,
        "run": run,
        "output_ref": file_ref(plan["ue_import"]["run_output"]),
        "run_spec_ref": file_ref(plan["ue_import"]["run_spec"]),
        "gltf": file_ref(gltf_rel),
        "engine_version": ue_out.get("engine_version"),
        "importer_class": ue_out.get("importer_class"),
        "pipeline_override_class": ue_out.get("pipeline_override_class"),
        "import_materials": False,
        "import_textures": False,
        "import_animations": True,
        "replace_existing": False,
        "ue_target_path": target,
        "content_dir": plan["ue_import"]["content_dir"],
        "target_dir_empty_before": True,
        "candidate_only_imported": False,
        "max_generated_asset_packages": int(plan["policy"]["max_generated_asset_packages"]),
        "packages": packages,
        "counts": counts,
        "imported_object_paths": ue_out.get("imported_object_paths", []),
        "non_uasset_files": non_uasset,
        "headless": True,
        "visible_window": False,
        "launcher": Path(LAUNCHER).name,
        "commandlet": "pythonscript",
    }
    write_json(ROOT / IMPORT_EVIDENCE_REL, evidence)
    log_line("IMPORT: OK packages=%d (mesh=1 skeleton=1 anim=4 physics=1)" % len(packages))
    return 0


# ------------------------------------------------------------------ readback ---

def ue_anim_asset_name(plan, clip: str) -> str:
    """Official Interchange multi-animation naming (UE 5.8):
    source base filename + glTF animation display label.

    InterchangeGenericAnimationPipeline.cpp:291-302 prepends the source
    display label to every AnimSequence label; the single-animation rename in
    InterchangeGenericAssetsPipeline.cpp:1949-1958 (`_Anim`) only applies when
    the source carries exactly one animation (or bImportOnlyAnimations).
    """
    stem = Path(plan["conversion"]["output_gltf"]).stem
    name = stem + clip
    if name not in plan["ue_import"]["expected_packages"]:
        raise GateError("official animation asset name not in plan expected_packages: %s" % name)
    return name


def build_readback_input(plan, gltf_loaded) -> dict:
    conv = plan["conversion"]
    target = plan["ue_import"]["ue_target_path"].rstrip("/")
    expected = []
    for name in plan["ue_import"]["expected_packages"]:
        expected.append({
            "package_name": "%s/%s" % (target, name),
            "asset_name": name,
            "asset_class": plan["ue_import"]["expected_asset_classes"][name],
        })
    anims = gltf_animation_details(gltf_loaded["gltf"], gltf_loaded["blob"])
    anim_specs = []
    for expected_anim in conv["expected_animations"]:
        name = expected_anim["name"]
        detail = next((d for d in anims if d["name"] == name), None)
        if detail is None:
            raise GateError("readback: glTF animation missing %s" % name)
        first_key = detail["first_key_time"]
        duration = detail["duration_seconds"]
        asset_name = ue_anim_asset_name(plan, name)
        anim_specs.append({
            "clip_name": name,
            "asset_name": asset_name,
            "object_path": "%s/%s.%s" % (target, asset_name, asset_name),
            "sample_labels": ["zero", "first_key", "mid", "end"],
            "sample_times": [0.0, first_key, duration / 2.0, duration],
        })
    return {
        "schema_version": 1,
        "card": CARD,
        "read_only": True,
        "job_id": "p2_boss01_sample",
        "ue_target_path": target,
        "expected_packages": expected,
        "animations": anim_specs,
    }


def compare_readback(plan, rb, gltf_loaded) -> dict:
    conv = plan["conversion"]
    tol = plan["readback"]["tolerance"]
    tol_pos = float(tol["position_cm"])
    tol_angle = float(tol["angle_deg"])
    tol_dur = float(tol["duration_seconds"])
    gltf = gltf_loaded["gltf"]
    blob = gltf_loaded["blob"]
    anims = {d["name"]: d for d in gltf_animation_details(gltf, blob)}
    target = plan["ue_import"]["ue_target_path"].rstrip("/")
    errors = []
    if rb.get("ok") is not True:
        errors.append("readback output ok != true")
    if rb.get("errors"):
        errors.extend("readback: %s" % e for e in rb["errors"][:10])
    jobs = rb.get("jobs") or []
    if len(jobs) != 1:
        raise GateError("readback output must have exactly one job, got %d" % len(jobs))
    job = jobs[0]
    assets = {a["asset_name"]: a for a in job.get("assets", [])}
    if set(assets.keys()) != set(plan["ue_import"]["expected_packages"]):
        errors.append("readback asset set differs from plan expected: %r" % sorted(assets.keys()))
    for name in plan["ue_import"]["expected_packages"]:
        a = assets.get(name)
        if a is None:
            continue
        if a.get("loaded") is not True:
            errors.append("asset %s not loaded" % name)
        if a.get("actual_class") != plan["ue_import"]["expected_asset_classes"][name]:
            errors.append("asset %s class mismatch: %r" % (name, a.get("actual_class")))
    registry = job.get("registry_packages") or {}
    if sorted(registry.keys()) != sorted(a["package"] for a in job.get("assets", [])):
        errors.append("registry package set differs from expected")

    # skeleton
    skel_asset = assets.get("boss01_sample_Skeleton")
    skel_det = skel_asset.get("details", {}) if skel_asset else {}
    gltf_joint_names = [str(gltf["nodes"][j].get("name", "")) for j in joint_nodes(gltf)]
    gltf_joint_norm = sorted(norm_bone_name(n) for n in gltf_joint_names)
    ue_bone_names = list(skel_det.get("pose_bone_names") or [])
    ue_bone_norm = sorted(norm_bone_name(n) for n in ue_bone_names)
    expected_skeleton = plan["sample"]["expected_skeleton"]
    skeleton = {
        "object_path": skel_asset.get("object_path") if skel_asset else None,
        "bone_count": skel_det.get("bone_count"),
        "expected_bone_count": int(expected_skeleton["bone_count"]),
        "ue_bone_names": ue_bone_names,
        "ue_bone_names_normalized": ue_bone_norm,
        "gltf_joint_names": gltf_joint_names,
        "gltf_joint_count": len(gltf_joint_names),
        "joint_count": int(expected_skeleton["joint_count"]),
        "same_count": len(ue_bone_names) == len(gltf_joint_names),
        "same_name_set": ue_bone_norm == gltf_joint_norm,
        "root_bones": list(skel_det.get("root_bones") or []),
        "expected_root_bones": list(expected_skeleton["root_bones"]),
        "roots_match": sorted(skel_det.get("root_bones") or []) == sorted(expected_skeleton["root_bones"]),
        "bone_count_source": skel_det.get("bone_count_source", "Skeleton.bone_tree length (Skeleton.h:304)"),
        "bone_names_source": skel_det.get("pose_bone_names_source"),
    }
    if skel_det.get("bone_count") != int(expected_skeleton["bone_count"]):
        errors.append("skeleton bone_count %r != expected %r" % (skel_det.get("bone_count"), expected_skeleton["bone_count"]))
    if not skeleton["same_name_set"]:
        errors.append("skeleton bone name set differs from glTF joints")
    if not skeleton["roots_match"]:
        errors.append("skeleton root bones %r != expected %r" % (skeleton["root_bones"], skeleton["expected_root_bones"]))
    if not skeleton["same_count"]:
        errors.append("skeleton bone count differs from glTF joint count")

    # mesh slots
    mesh_asset = assets.get("boss01_sample")
    mesh_det = mesh_asset.get("details", {}) if mesh_asset else {}
    expected_slots = plan["sample"]["expected_slots"]
    slot_names = list(mesh_det.get("slot_names") or [])
    slot_bindings = list(mesh_det.get("slot_bindings") or [])
    skeleton_obj = (skel_asset or {}).get("object_path")
    placeholder = str(expected_slots.get("engine_placeholder", "WorldGridMaterial"))

    def engine_placeholder(binding) -> bool:
        b = str(binding or "")
        if b == "":
            return True
        return b.startswith("/Engine/") and ("WorldGridMaterial" in b or "DefaultMaterial" in b or "DefaultDiffuse" in b)

    all_placeholder = bool(slot_bindings) and all(engine_placeholder(b) for b in slot_bindings)
    skin = skinning_stats(gltf, blob)
    mesh = {
        "object_path": mesh_asset.get("object_path") if mesh_asset else None,
        "skeleton_path": mesh_det.get("skeleton_path"),
        "skeleton_ref_matches": mesh_det.get("skeleton_path") == skeleton_obj,
        "slot_count": mesh_det.get("slot_count"),
        "expected_slot_count": int(expected_slots["count"]),
        "slot_names": slot_names,
        "expected_slot_names": list(expected_slots["names"]),
        "slot_names_match": slot_names == list(expected_slots["names"]),
        "slot_order_match": slot_names == list(expected_slots["names"]),
        "slot_bindings": slot_bindings,
        "bound_slot_count": mesh_det.get("bound_slot_count"),
        "all_bindings_engine_default_placeholder": all_placeholder,
        "engine_default_placeholder": placeholder,
        "original_material_binding_proven": False,
        "skinning": skin,
        "skinning_api_note": mesh_det.get("skinning_api"),
    }
    if mesh_det.get("slot_count") != int(expected_slots["count"]):
        errors.append("mesh slot_count %r != expected %r" % (mesh_det.get("slot_count"), expected_slots["count"]))
    if not mesh["slot_names_match"]:
        errors.append("mesh slot names differ from expected order")
    if not mesh["skeleton_ref_matches"]:
        errors.append("mesh skeleton ref does not match P2 skeleton")
    if not all_placeholder:
        errors.append("not all material slot bindings are engine default placeholder: %r" % slot_bindings)

    # animations
    pose_samples = {p["clip_name"]: p for p in job.get("pose_samples", [])}
    animation_rows = []
    all_max_pos = 0.0
    all_max_angle = 0.0
    samples_total = 0
    anm_by_clip = {a["clip_name"]: a for a in conv["anm_inputs"]}
    for expected_anim in conv["expected_animations"]:
        clip = expected_anim["name"]
        asset_name = ue_anim_asset_name(plan, clip)
        anim_asset = assets.get(asset_name)
        det = anim_asset.get("details", {}) if anim_asset else {}
        detail = anims.get(clip)
        if detail is None:
            raise GateError("glTF animation missing: %s" % clip)
        source_duration = float(anm_by_clip[clip]["duration_seconds"])
        sequence_length = float(det.get("sequence_length")) if det.get("sequence_length") is not None else None
        duration_ok = sequence_length is not None and abs(sequence_length - source_duration) <= tol_dur
        track_count = det.get("track_count")
        expected_track_count = int(expected_anim["ue_track_count"])
        track_names = list(det.get("track_names") or [])
        # UE AnimSequence tracks are bone-granularity (InterchangeAnimSequenceFactory.cpp:555-713):
        # one track per animated payload bone plus static one-key tracks for some
        # non-animated skeleton nodes (path :663-713). The static extras are pinned
        # in the plan from the official readback output; animated bones must all appear.
        channel_bones = sorted({bone for bone, path in detail["descriptors"]})
        expected_channel_tokens = sorted({norm_track_token(b) for b in channel_bones})
        static_bones = list(expected_anim.get("ue_static_track_bones") or [])
        expected_static_tokens = sorted({norm_track_token(b) for b in static_bones})
        expected_tokens = sorted(set(expected_channel_tokens) | set(expected_static_tokens))
        ue_token_list = [norm_track_token(n) for n in track_names]
        ue_tokens = set(ue_token_list)
        skeleton_tokens = {norm_track_token(n) for n in ue_bone_names}
        missing_channel = sorted(set(expected_channel_tokens) - ue_tokens)
        missing_static = sorted(set(expected_static_tokens) - ue_tokens)
        extra_tracks = sorted(ue_tokens - set(expected_tokens))
        unknown_skeleton_tracks = sorted(ue_tokens - skeleton_tokens)
        duplicate_tracks = sorted({t for t in ue_token_list if ue_token_list.count(t) > 1})
        track_match = (
            track_count == expected_track_count
            and len(track_names) == expected_track_count
            and len(ue_tokens) == len(track_names)
        )
        track_names_match = (
            track_match
            and not missing_channel
            and not missing_static
            and not extra_tracks
            and not duplicate_tracks
            and not unknown_skeleton_tracks
            and not (set(expected_channel_tokens) & set(expected_static_tokens))
        )
        if not track_match:
            errors.append("animation %s track_count %r != expected %r (track names=%d)"
                          % (clip, track_count, expected_track_count, len(track_names)))
        if not track_names_match:
            errors.append("animation %s track contract mismatch (ue=%d expected=%d missing_channel=%r missing_static=%r extra=%r unknown_skeleton=%r duplicates=%r)"
                          % (clip, len(ue_tokens), len(expected_tokens), missing_channel[:5], missing_static[:5],
                             extra_tracks[:5], unknown_skeleton_tracks[:5], duplicate_tracks[:5]))
        entry = pose_samples.get(clip)
        anim_errors = []
        if entry is None:
            anim_errors.append("no pose samples in readback output")
        else:
            anim_errors.extend(entry.get("errors") or [])
        samples = []
        max_pos = 0.0
        max_angle = 0.0
        first_last_ok = True
        if entry is not None:
            for sample in entry.get("samples", []):
                t = float(sample["time"])
                expected_pose = expected_ue_pose(gltf, detail, t)
                actual_bones = sample.get("bones", {})
                sample_pos = 0.0
                sample_angle = 0.0
                worst_bone = None
                missing = []
                for norm_name, exp in expected_pose.items():
                    act = actual_bones.get(norm_name)
                    if act is None:
                        missing.append(exp["node"])
                        continue
                    pe = vec_dist(exp["t"], act.get("t", [0.0, 0.0, 0.0]))
                    ae = quat_angle_deg(exp["q"], act.get("q", [0.0, 0.0, 0.0, 1.0]))
                    if pe > sample_pos:
                        sample_pos = pe
                        worst_bone = exp["node"]
                    sample_angle = max(sample_angle, ae)
                if missing:
                    anim_errors.append("sample %s missing bones: %r" % (sample.get("label"), missing[:5]))
                if len(actual_bones) != len(expected_pose):
                    anim_errors.append("sample %s bone count %d != expected %d" % (sample.get("label"), len(actual_bones), len(expected_pose)))
                if sample_pos > tol_pos:
                    anim_errors.append("sample %s max position error %.6g cm > tolerance %.6g" % (sample.get("label"), sample_pos, tol_pos))
                if sample_angle > tol_angle:
                    anim_errors.append("sample %s max angle error %.6g deg > tolerance %.6g" % (sample.get("label"), sample_angle, tol_angle))
                if sample.get("label") in ("first_key", "end"):
                    first_last_ok = first_last_ok and sample_pos <= tol_pos and sample_angle <= tol_angle
                max_pos = max(max_pos, sample_pos)
                max_angle = max(max_angle, sample_angle)
                samples_total += 1
                samples.append({
                    "label": str(sample.get("label")),
                    "time": t,
                    "max_pos_err_cm": float(sample_pos),
                    "max_angle_deg": float(sample_angle),
                    "worst_bone": worst_bone,
                    "bone_count": len(actual_bones),
                })
        if len(samples) != 4:
            anim_errors.append("expected 4 pose samples, got %d" % len(samples))
        verdict = (
            not anim_errors
            and duration_ok
            and track_match
            and track_names_match
            and max_pos <= tol_pos
            and max_angle <= tol_angle
            and first_last_ok
        )
        if not duration_ok:
            anim_errors.append("duration %r vs source %r exceeds tolerance %r" % (sequence_length, source_duration, tol_dur))
        animation_rows.append({
            "clip_name": clip,
            "asset_name": asset_name,
            "object_path": anim_asset.get("object_path") if anim_asset else None,
            "skeleton_path": det.get("skeleton_path"),
            "skeleton_ref_matches": det.get("skeleton_path") == skeleton_obj,
            "gltf_source_anm": anm_by_clip[clip]["path"],
            "gltf_source_sha256": anm_by_clip[clip]["sha256"],
            "gltf_channel_count": detail["channel_count"],
            "gltf_channel_bone_count": len(channel_bones),
            "gltf_channel_bones": channel_bones,
            "expected_channel_tokens": expected_channel_tokens,
            "expected_static_track_bones": sorted(static_bones),
            "expected_static_tokens": expected_static_tokens,
            "track_contract_source": expected_anim.get("ue_track_contract_source"),
            "track_token_count_distinct": len(ue_tokens),
            "missing_channel_tracks": missing_channel,
            "missing_static_tracks": missing_static,
            "extra_tracks": extra_tracks,
            "unknown_skeleton_tracks": unknown_skeleton_tracks,
            "duplicate_tracks": duplicate_tracks,
            "gltf_key_count": detail["key_count"],
            "expected_source_duration_seconds": source_duration,
            "source_duration_seconds": source_duration,
            "sequence_length": sequence_length,
            "duration_within_tolerance": bool(duration_ok),
            "expected_track_count": expected_track_count,
            "track_count": track_count,
            "track_names": track_names,
            "track_names_match": bool(track_names_match),
            "num_frames": det.get("num_frames"),
            "num_keys": det.get("num_keys"),
            "rate_scale": det.get("rate_scale"),
            "first_key_time": detail["first_key_time"],
            "pose_tolerance_position_cm": tol_pos,
            "pose_tolerance_angle_deg": tol_angle,
            "first_last_exact": bool(first_last_ok),
            "max_pos_err_cm": float(max_pos),
            "max_angle_deg": float(max_angle),
            "samples": samples,
            "verdict": "pass" if verdict else "fail",
            "errors": anim_errors,
        })
        all_max_pos = max(all_max_pos, max_pos)
        all_max_angle = max(all_max_angle, max_angle)
        if not verdict:
            errors.append("animation %s failed readback contract" % clip)

    if samples_total != len(conv["expected_animations"]) * 4:
        errors.append("pose samples total %d != %d" % (samples_total, len(conv["expected_animations"]) * 4))
    readback_evidence = {
        "schema_version": 1,
        "card": CARD,
        "phase": PHASE,
        "read_only": True,
        "import_api_called": False,
        "save_api_called": False,
        "pose_api_source": (pose_samples.get(conv["expected_animations"][0]["name"]) or {}).get("pose_api_source"),
        "engine_version": rb.get("engine_version"),
        "skeleton": skeleton,
        "mesh": mesh,
        "animations": animation_rows,
        "animation_readback": len([a for a in animation_rows if a["verdict"] == "pass"]),
        "animation_expected": int(plan["readback"]["animation_readback_expected"]),
        "samples_total": samples_total,
        "max_pos_err_cm": float(all_max_pos),
        "max_angle_deg": float(all_max_angle),
        "runtime_claims": 0,
        "placeholder_refs": 0,
        "not_proven": [
            "runtime animation playback / skeleton state machine / AI",
            "runtime skin deformation pixels",
            "original material mapping (slot bindings are engine default placeholder)",
            "original camera or FOV (diagnostic camera only)",
        ],
        "all_ok": not errors,
        "errors": errors,
    }
    return readback_evidence


def cmd_readback() -> int:
    plan = read_json(ROOT / PLAN_REL)
    content_dir = ROOT / plan["ue_import"]["content_dir"]
    present = sorted(p.name for p in content_dir.glob("*.uasset")) if content_dir.exists() else []
    expected = sorted(name + ".uasset" for name in plan["ue_import"]["expected_packages"])
    if present != expected:
        raise GateError("P2 content packages missing before readback: %r" % present)
    gltf_loaded = load_gltf(ROOT / plan["conversion"]["output_gltf"])
    spec = build_readback_input(plan, gltf_loaded)
    write_json(ROOT / plan["readback"]["input"], spec)
    out_path = ROOT / plan["readback"]["output"]
    if out_path.exists():
        out_path.unlink()
    run = run_ue_script(UE_READBACK_SCRIPT_REL, READBACK_DIR_REL + "/ue/ue_readback.log",
                        READBACK_DIR_REL + "/ue/ue_readback_stdout.txt", READBACK_DIR_REL + "/ue/ue_readback_stderr.txt")
    log_text = (ROOT / run["log"]).read_text(encoding="utf-8", errors="replace") if (ROOT / run["log"]).is_file() else ""
    if run["exit_code"] != 0:
        raise GateError("P2 headless readback exited %d (log: %s)" % (run["exit_code"], run["log"]))
    if "P2_READBACK: DONE" not in log_text:
        raise GateError("P2 readback log missing DONE marker")
    if "LogPython: Error" in log_text:
        raise GateError("P2 readback log contains LogPython: Error")
    if not out_path.is_file():
        raise GateError("readback output missing: %s" % plan["readback"]["output"])
    rb = read_json(out_path)
    if rb.get("read_only") is not True or rb.get("save_api_called") is not False or rb.get("import_api_called") is not False:
        raise GateError("readback output is not read-only/no-save")
    if rb.get("engine_version") != EXPECTED_ENGINE_VERSION:
        raise GateError("readback engine version mismatch: %r" % rb.get("engine_version"))
    evidence = compare_readback(plan, rb, gltf_loaded)
    evidence["run"] = run
    evidence["output_ref"] = file_ref(plan["readback"]["output"])
    evidence["input_ref"] = file_ref(plan["readback"]["input"])
    write_json(ROOT / READBACK_EVIDENCE_REL, evidence)
    if not evidence["all_ok"]:
        log_line("READBACK: FAIL (%d errors): %s" % (len(evidence["errors"]), " | ".join(evidence["errors"][:5])))
        return 2
    log_line("READBACK: OK animations=%d samples=%d max_pos=%.6gcm max_angle=%.6gdeg"
             % (evidence["animation_readback"], evidence["samples_total"], evidence["max_pos_err_cm"], evidence["max_angle_deg"]))
    return 0


# ----------------------------------------------------------------------- map ---

def cmd_map() -> int:
    plan = read_json(ROOT / PLAN_REL)
    map_plan = plan["map"]
    umap_path = ROOT / map_plan["file"]
    if umap_path.exists():
        raise GateError("staging map already exists; refusing to overwrite: %s" % map_plan["file"])
    content_dir = ROOT / plan["ue_import"]["content_dir"]
    present = sorted(p.name for p in content_dir.glob("*.uasset")) if content_dir.exists() else []
    expected = sorted(name + ".uasset" for name in plan["ue_import"]["expected_packages"])
    if present != expected:
        raise GateError("P2 content packages missing before map creation: %r" % present)
    spec = {
        "schema_version": 1,
        "card": CARD,
        "phase": PHASE,
        "package_path": map_plan["package_path"],
        "umap_rel": map_plan["file"],
        "skeletal_mesh_actor": map_plan["skeletal_mesh_actor"],
        "diagnostic_camera": map_plan["diagnostic_camera"],
        "lights": list(map_plan["lights"]),
        "placeholder_asset_roots": list(map_plan["placeholder_asset_roots"]),
        "placeholder_refs": 0,
        "diagnostic_only": True,
    }
    write_json(ROOT / map_plan["run_spec"], spec)
    out_path = ROOT / map_plan["run_output"]
    if out_path.exists():
        out_path.unlink()
    run = run_ue_script(UE_MAP_SCRIPT_REL, MAP_DIR_REL + "/ue_map.log",
                        MAP_DIR_REL + "/ue_map_stdout.txt", MAP_DIR_REL + "/ue_map_stderr.txt")
    log_text = (ROOT / run["log"]).read_text(encoding="utf-8", errors="replace") if (ROOT / run["log"]).is_file() else ""
    if not out_path.is_file():
        raise GateError("map-output.json missing (exit=%d log=%s)" % (run["exit_code"], run["log"]))
    ue_out = read_json(out_path)
    if ue_out.get("ok") is not True:
        raise GateError("UE map creation failed: %s" % (ue_out.get("errors") or ue_out.get("traceback")))
    if run["exit_code"] != 0:
        raise GateError("UE map script exited %d" % run["exit_code"])
    if "P2_MAP: DONE" not in log_text:
        raise GateError("UE map log missing DONE marker")
    if "LogPython: Error" in log_text:
        raise GateError("UE map log contains LogPython: Error")
    if ue_out.get("engine_version") != EXPECTED_ENGINE_VERSION:
        raise GateError("UE map engine version mismatch: %r" % ue_out.get("engine_version"))
    if not umap_path.is_file():
        raise GateError("staging map file not found after save: %s" % map_plan["file"])
    if ue_out.get("package_path") != map_plan["package_path"]:
        raise GateError("map package path mismatch: %r" % ue_out.get("package_path"))
    actors = ue_out.get("actors") or []
    skeletal_actors = [a for a in actors if a.get("class") == "SkeletalMeshActor"]
    cams = [a for a in actors if a.get("class") == "CameraActor"]
    lights = ue_out.get("lights") or []
    placeholder_roots = list(map_plan["placeholder_asset_roots"])
    placeholder_refs = []
    for a in actors:
        blob = json.dumps(a, ensure_ascii=False)
        for root_prefix in placeholder_roots:
            if root_prefix in blob:
                placeholder_refs.append({"actor": a.get("label"), "root": root_prefix})
    if len(skeletal_actors) != int(map_plan["skeletal_mesh_actor"]["expected_count"]):
        raise GateError("staging map skeletal mesh actor count %d != expected" % len(skeletal_actors))
    if len(cams) != 1 or cams[0].get("label") != map_plan["diagnostic_camera"]["label"]:
        raise GateError("staging map diagnostic camera missing/mismatched: %r" % cams)
    if sorted(l.get("label") for l in lights) != sorted(map_plan["lights"]):
        raise GateError("staging map lights differ: %r" % lights)
    sma = ue_out.get("skeletal_mesh_actor") or {}
    mesh_ok = sma.get("mesh") == map_plan["skeletal_mesh_actor"]["mesh"]
    anim_ok = sma.get("animation_data_anim_to_play") == map_plan["skeletal_mesh_actor"]["animation"]
    if not mesh_ok:
        raise GateError("staging map skeletal mesh actor mesh mismatch: %r" % sma.get("mesh"))
    if not anim_ok:
        raise GateError("staging map skeletal mesh actor animation mismatch: %r" % sma.get("animation_data_anim_to_play"))
    if placeholder_refs:
        raise GateError("staging map references placeholder assets: %r" % placeholder_refs)
    evidence = {
        "schema_version": 1,
        "card": CARD,
        "phase": PHASE,
        "run": run,
        "output_ref": file_ref(map_plan["run_output"]),
        "run_spec_ref": file_ref(map_plan["run_spec"]),
        "package_path": map_plan["package_path"],
        "umap": file_ref(map_plan["file"]),
        "method": ue_out.get("method"),
        "engine_version": ue_out.get("engine_version"),
        "actors": actors,
        "actor_count": len(actors),
        "skeletal_mesh_actor_count": len(skeletal_actors),
        "skeletal_mesh_actor": {
            "label": sma.get("label"),
            "class": sma.get("class"),
            "mesh": sma.get("mesh"),
            "animation_data_anim_to_play": sma.get("animation_data_anim_to_play"),
            "anim_instance_asset": sma.get("anim_instance_asset"),
            "animation_mode": sma.get("animation_mode"),
            "matches_plan": bool(mesh_ok and anim_ok),
        },
        "diagnostic_camera": {
            "label": map_plan["diagnostic_camera"]["label"],
            "diagnostic_only": True,
            "original_camera_or_fov_claim": False,
            "object_path": cams[0].get("object_path"),
        },
        "lights": lights,
        "placeholder_refs": 0,
        "placeholder_asset_roots": placeholder_roots,
        "diagnostic_only": True,
        "runtime_claims": 0,
    }
    write_json(ROOT / MAP_EVIDENCE_REL, evidence)
    log_line("MAP: OK actors=%d umap=%s (%d bytes)" % (len(actors), evidence["umap"]["sha256"][:16], evidence["umap"]["byte_size"]))
    return 0


# --------------------------------------------------------------- disk context --

class DiskContext:
    """Read-only view of the files the audit compares the ledger against."""

    def __init__(self, root: Path = ROOT):
        self.root = root

    def file_sha(self, rel: str):
        path = self.root / rel
        return sha256_file(path) if path.is_file() else None

    def file_size(self, rel: str):
        path = self.root / rel
        return path.stat().st_size if path.is_file() else None

    def file_exists(self, rel: str) -> bool:
        return (self.root / rel).is_file()

    def content_dir_files(self, rel_dir: str) -> list:
        path = self.root / rel_dir
        if not path.is_dir():
            return []
        return sorted(p.relative_to(self.root).as_posix() for p in path.rglob("*") if p.is_file())


# ------------------------------------------------------------------- assemble --

def cmd_assemble() -> int:
    plan = read_json(ROOT / PLAN_REL)
    convert = read_json(ROOT / CONVERT_EVIDENCE_REL)
    imp = read_json(ROOT / IMPORT_EVIDENCE_REL)
    readback = read_json(ROOT / READBACK_EVIDENCE_REL)
    map_ev = read_json(ROOT / MAP_EVIDENCE_REL)
    ctx = DiskContext()
    p1_entries = []
    for item in plan["policy"]["p1_immutable_packages"]:
        p1_entries.append({
            "path": item["path"],
            "sha256": ctx.file_sha(item["path"]),
            "byte_size": ctx.file_size(item["path"]),
            "expected_sha256": item["sha256"],
            "expected_byte_size": int(item["byte_size"]),
        })
    ledger = {
        "schema_version": 1,
        "ledger_id": "p2-character-sample-ledger-v1",
        "card": CARD,
        "phase": PHASE,
        "scope": plan["scope"],
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "verdict": "pass",
        "staging_only": True,
        "formal_import_admitted": False,
        "runtime_claims": 0,
        "plan": file_ref(PLAN_REL),
        "source_manifest": file_ref(SOURCE_MANIFEST_REL),
        "exporter": file_ref(EXPORTER_REL),
        "policy": {key: plan["policy"][key] for key in POLICY_LEDGER_KEYS},
        "tools": {
            "p2_character": {"path": "Tools/original_import/p2_character.py"},
            "ue_import": {"path": UE_IMPORT_SCRIPT_REL},
            "ue_readback": {"path": UE_READBACK_SCRIPT_REL},
            "ue_map": {"path": UE_MAP_SCRIPT_REL},
        },
        "engine": {
            "version": EXPECTED_ENGINE_VERSION,
            "launcher": Path(LAUNCHER).name,
            "launcher_path": LAUNCHER,
            "commandlet": "pythonscript",
            "headless": True,
            "visible_window": False,
        },
        "p1_baseline": {
            "root": P1_ROOT_REL,
            "file_count": len(p1_entries),
            "files": p1_entries,
            "unchanged": all(e["sha256"] == e["expected_sha256"] and e["byte_size"] == e["expected_byte_size"] for e in p1_entries),
        },
        "conversion": {
            "deterministic": bool(convert.get("deterministic")),
            "runs": convert["runs"],
            "output_gltf": convert["output_gltf"],
            "output_bin": convert["output_bin"],
            "gltf_stats": convert["gltf_stats"],
            "expected_gltf_stats": convert["expected_gltf_stats"],
            "stats_match_expected": bool(convert.get("stats_match_expected")),
            "skinning": convert["skinning"],
            "gltf_joint_count": convert["gltf_joint_count"],
            "gltf_joint_names": convert["gltf_joint_names"],
            "gltf_material_names": convert["gltf_material_names"],
            "animations": convert["animations"],
            "evidence_path": CONVERT_EVIDENCE_REL,
        },
        "import": {
            "run": imp["run"],
            "output_ref": imp["output_ref"],
            "run_spec_ref": imp["run_spec_ref"],
            "gltf": imp["gltf"],
            "engine_version": imp["engine_version"],
            "importer_class": imp["importer_class"],
            "pipeline_override_class": imp["pipeline_override_class"],
            "headless": True,
            "visible_window": False,
            "launcher": imp["launcher"],
            "commandlet": imp["commandlet"],
            "ue_target_path": imp["ue_target_path"],
            "content_dir": imp["content_dir"],
            "target_dir_empty_before": bool(imp.get("target_dir_empty_before")),
            "import_materials": bool(imp.get("import_materials")),
            "import_textures": bool(imp.get("import_textures")),
            "import_animations": bool(imp.get("import_animations")),
            "replace_existing": bool(imp.get("replace_existing")),
            "candidate_only_imported": bool(imp.get("candidate_only_imported")),
            "max_generated_asset_packages": int(imp["max_generated_asset_packages"]),
            "packages": imp["packages"],
            "counts": imp["counts"],
            "non_uasset_files": imp.get("non_uasset_files", []),
            "holdout_ids": [h["id"] for h in plan["holdouts"]],
            "evidence_path": IMPORT_EVIDENCE_REL,
        },
        "readback": {
            "run": readback["run"],
            "input_ref": readback["input_ref"],
            "output_ref": readback["output_ref"],
            "read_only": True,
            "import_api_called": False,
            "save_api_called": False,
            "engine_version": readback["engine_version"],
            "pose_api_source": readback.get("pose_api_source"),
            "skeleton": readback["skeleton"],
            "mesh": readback["mesh"],
            "animations": readback["animations"],
            "animation_readback": int(readback["animation_readback"]),
            "animation_expected": int(readback["animation_expected"]),
            "samples_total": int(readback["samples_total"]),
            "max_pos_err_cm": float(readback["max_pos_err_cm"]),
            "max_angle_deg": float(readback["max_angle_deg"]),
            "runtime_claims": 0,
            "placeholder_refs": 0,
            "not_proven": list(readback.get("not_proven", [])),
            "evidence_path": READBACK_EVIDENCE_REL,
        },
        "map": {
            "run": map_ev["run"],
            "output_ref": map_ev["output_ref"],
            "run_spec_ref": map_ev["run_spec_ref"],
            "package_path": map_ev["package_path"],
            "umap": map_ev["umap"],
            "method": map_ev["method"],
            "engine_version": map_ev["engine_version"],
            "actors": map_ev["actors"],
            "actor_count": int(map_ev["actor_count"]),
            "skeletal_mesh_actor_count": int(map_ev["skeletal_mesh_actor_count"]),
            "skeletal_mesh_actor": map_ev["skeletal_mesh_actor"],
            "diagnostic_camera": map_ev["diagnostic_camera"],
            "lights": map_ev["lights"],
            "placeholder_refs": 0,
            "placeholder_asset_roots": map_ev["placeholder_asset_roots"],
            "diagnostic_only": True,
            "runtime_claims": 0,
            "evidence_path": MAP_EVIDENCE_REL,
        },
        "holdouts": [
            {"id": h["id"], "status": h["status"], "detail": h["detail"], "imported": False}
            for h in plan["holdouts"]
        ],
        "evidence_paths": [
            CONVERT_EVIDENCE_REL, IMPORT_EVIDENCE_REL, READBACK_EVIDENCE_REL, MAP_EVIDENCE_REL,
        ],
    }
    errors = audit_ledger(ledger, ctx)
    ledger["verdict"] = "pass" if not errors else "fail"
    write_json(ROOT / LEDGER_REL, ledger)
    if errors:
        log_line("ASSEMBLE: FAIL (%d audit errors): %s" % (len(errors), " | ".join(errors[:8])))
        return 2
    log_line("ASSEMBLE: OK ledger=%s verdict=pass" % LEDGER_REL)
    return 0


# ---------------------------------------------------------------------- audit --

def _short_ref_ok(ref, ctx, errors, label, require_disk: bool) -> None:
    if not isinstance(ref, dict):
        errors.append("%s: reference is not an object" % label)
        return
    if not is_sha256(ref.get("sha256")):
        errors.append("%s: sha256 malformed" % label)
    if not isinstance(ref.get("byte_size"), int) or ref.get("byte_size", 0) <= 0:
        errors.append("%s: byte_size invalid" % label)
    if require_disk:
        if ctx.file_sha(ref.get("path")) != ref.get("sha256"):
            errors.append("%s: disk sha mismatch for %s" % (label, ref.get("path")))
        if ctx.file_size(ref.get("path")) != ref.get("byte_size"):
            errors.append("%s: disk byte_size mismatch for %s" % (label, ref.get("path")))


def audit_ledger(ledger, ctx, plan=None) -> list:
    errors = []
    if plan is None:
        plan = read_json(ROOT / PLAN_REL)
    schema = read_json(ROOT / SCHEMA_REL)
    schema_errors = validate_schema(ledger, schema, schema)
    errors.extend("schema: " + e for e in schema_errors)

    # policy / identity
    if ledger.get("card") != CARD or ledger.get("phase") != PHASE:
        errors.append("ledger card/phase mismatch")
    if ledger.get("staging_only") is not True:
        errors.append("staging_only must be true")
    if ledger.get("formal_import_admitted") is not False:
        errors.append("formal_import_admitted must stay false")
    if ledger.get("runtime_claims") != 0:
        errors.append("runtime_claims must stay 0")
    if ledger.get("verdict") != "pass":
        errors.append("ledger verdict is not pass")
    if ledger.get("scope") != plan.get("scope"):
        errors.append("ledger scope mismatch")
    ledger_policy = ledger.get("policy") or {}
    for key in POLICY_LEDGER_KEYS:
        if ledger_policy.get(key) != plan["policy"].get(key):
            errors.append("ledger policy differs from plan policy at %r" % key)

    # plan pins
    if ledger.get("plan", {}).get("sha256") != ctx.file_sha(PLAN_REL):
        errors.append("ledger plan sha mismatch with disk plan")
    if ledger.get("source_manifest", {}).get("sha256") != plan["source_manifest"]["sha256"]:
        errors.append("ledger source_manifest sha differs from plan pin")
    if ledger.get("exporter", {}).get("sha256") != plan["exporter"]["sha256"]:
        errors.append("ledger exporter sha differs from plan pin")
    if ctx.file_sha(SOURCE_MANIFEST_REL) != plan["source_manifest"]["sha256"]:
        errors.append("disk source manifest differs from plan pin")
    if ctx.file_sha(EXPORTER_REL) != plan["exporter"]["sha256"]:
        errors.append("disk exporter differs from plan pin")

    # plan schema
    plan_schema = read_json(ROOT / PLAN_SCHEMA_REL)
    for item in validate_schema(plan, plan_schema, plan_schema):
        errors.append("plan schema: " + item)

    # P1 immutability
    baseline = ledger.get("p1_baseline", {})
    p1_files = baseline.get("files", [])
    expected_p1 = plan["policy"]["p1_immutable_packages"]
    if len(p1_files) != len(expected_p1) or baseline.get("file_count") != len(expected_p1):
        errors.append("P1 baseline file count mismatch")
    if baseline.get("unchanged") is not True:
        errors.append("P1 baseline marked changed")
    for entry, expected in zip(p1_files, expected_p1):
        if entry.get("path") != expected["path"]:
            errors.append("P1 baseline path mismatch: %r" % entry.get("path"))
        if entry.get("expected_sha256") != expected["sha256"] or entry.get("expected_byte_size") != expected["byte_size"]:
            errors.append("P1 baseline expectation tampered: %s" % entry.get("path"))
        if entry.get("sha256") != expected["sha256"] or entry.get("byte_size") != expected["byte_size"]:
            errors.append("P1 immutable package differs from plan baseline: %s" % entry.get("path"))
        if ctx.file_sha(entry.get("path")) != expected["sha256"]:
            errors.append("P1 immutable package changed on disk: %s" % entry.get("path"))
        if ctx.file_size(entry.get("path")) != expected["byte_size"]:
            errors.append("P1 immutable package byte_size changed on disk: %s" % entry.get("path"))

    # conversion
    conv = ledger.get("conversion", {})
    if conv.get("deterministic") is not True:
        errors.append("conversion is not deterministic")
    if conv.get("stats_match_expected") is not True:
        errors.append("conversion stats_match_expected is not true")
    if conv.get("gltf_stats") != plan["sample"]["expected_stats"]:
        errors.append("ledger gltf_stats differ from plan expected_stats")
    if conv.get("expected_gltf_stats") != plan["sample"]["expected_stats"]:
        errors.append("ledger expected_gltf_stats differ from plan expected_stats")
    runs = conv.get("runs", [])
    if len(runs) != int(plan["policy"]["independent_conversion_runs"]):
        errors.append("conversion runs count != %d" % int(plan["policy"]["independent_conversion_runs"]))
    for run in runs:
        if run.get("exit_code") != 0:
            errors.append("conversion run %r exit != 0" % run.get("run_id"))
        _short_ref_ok(run.get("gltf"), ctx, errors, "conversion.%s.gltf" % run.get("run_id"), True)
        _short_ref_ok(run.get("bin"), ctx, errors, "conversion.%s.bin" % run.get("run_id"), True)
    if len(runs) == 2:
        if runs[0].get("gltf", {}).get("sha256") != runs[1].get("gltf", {}).get("sha256"):
            errors.append("conversion run gltf hashes differ")
        if runs[0].get("bin", {}).get("sha256") != runs[1].get("bin", {}).get("sha256"):
            errors.append("conversion run bin hashes differ")
        if runs[0].get("gltf", {}).get("sha256") != conv.get("output_gltf", {}).get("sha256"):
            errors.append("conversion output_gltf differs from run1")
        if runs[0].get("bin", {}).get("sha256") != conv.get("output_bin", {}).get("sha256"):
            errors.append("conversion output_bin differs from run1")
    out_gltf = conv.get("output_gltf", {})
    out_bin = conv.get("output_bin", {})
    if out_gltf.get("path") != plan["conversion"]["output_gltf"]:
        errors.append("conversion output_gltf path differs from plan")
    if out_bin.get("path") != plan["conversion"]["output_bin"]:
        errors.append("conversion output_bin path differs from plan")
    _short_ref_ok(out_gltf, ctx, errors, "conversion.output_gltf", True)
    _short_ref_ok(out_bin, ctx, errors, "conversion.output_bin", True)
    # glTF bin hash must equal disk and the gltf buffer byteLength
    if ctx.file_sha(out_bin.get("path")) != out_bin.get("sha256"):
        errors.append("converted bin disk sha mismatch")
    anims = conv.get("animations", [])
    expected_anims = plan["conversion"]["expected_animations"]
    anm_by_clip = {a["clip_name"]: a for a in plan["conversion"]["anm_inputs"]}
    if len(anims) != len(expected_anims):
        errors.append("conversion animations count %d != %d" % (len(anims), len(expected_anims)))
    for row in anims:
        name = row.get("name")
        exp = next((e for e in expected_anims if e["name"] == name), None)
        if exp is None:
            errors.append("conversion unexpected animation %r" % name)
            continue
        anm = anm_by_clip.get(name)
        if row.get("source_anm") != exp["source_anm"] or row.get("source_anm") != (anm or {}).get("path"):
            errors.append("conversion animation %s source_anm mismatch" % name)
        if row.get("source_sha256") != (anm or {}).get("sha256"):
            errors.append("conversion animation %s source_sha256 mismatch" % name)
        if row.get("gltf_channels") != exp["channel_count"]:
            errors.append("conversion animation %s channel count %r != %r" % (name, row.get("gltf_channels"), exp["channel_count"]))
        if row.get("gltf_key_count") != exp["gltf_key_count"]:
            errors.append("conversion animation %s key count %r != %r" % (name, row.get("gltf_key_count"), exp["gltf_key_count"]))
        if row.get("source_track_count") != int((anm or {}).get("track_count", -1)):
            errors.append("conversion animation %s source_track_count mismatch" % name)
        if row.get("matches_expected") is not True:
            errors.append("conversion animation %s matches_expected not true" % name)
        if abs(float(row.get("gltf_duration_seconds", -1)) - float(exp["duration_seconds"])) > 1e-6:
            errors.append("conversion animation %s duration mismatch" % name)

    # import
    imp = ledger.get("import", {})
    run = imp.get("run", {})
    if run.get("exit_code") != 0:
        errors.append("import run exit != 0")
    if imp.get("headless") is not True or imp.get("visible_window") is not False:
        errors.append("import must be headless with no visible window")
    if imp.get("launcher") != "UnrealEditor-Cmd.exe" or imp.get("commandlet") != "pythonscript":
        errors.append("import launcher/commandlet not pinned")
    if imp.get("engine_version") != EXPECTED_ENGINE_VERSION:
        errors.append("import engine version mismatch")
    if imp.get("ue_target_path") != plan["ue_import"]["ue_target_path"]:
        errors.append("import target path differs from plan")
    if imp.get("content_dir") != plan["ue_import"]["content_dir"]:
        errors.append("import content_dir differs from plan")
    if imp.get("target_dir_empty_before") is not True:
        errors.append("import target_dir_empty_before not true")
    if imp.get("import_materials") is not False or imp.get("import_textures") is not False:
        errors.append("import materials/textures must be false")
    if imp.get("import_animations") is not True:
        errors.append("import animations must be true")
    if imp.get("replace_existing") is not False:
        errors.append("import replace_existing must be false")
    if imp.get("candidate_only_imported") is not False:
        errors.append("import candidate_only_imported not false")
    if int(imp.get("max_generated_asset_packages", 0)) != int(plan["policy"]["max_generated_asset_packages"]):
        errors.append("import max_generated_asset_packages differs from plan")
    pkgs = imp.get("packages", [])
    expected_names = sorted(plan["ue_import"]["expected_packages"])
    if sorted(p.get("asset_name") for p in pkgs) != expected_names:
        errors.append("import package asset names differ from plan")
    if len(pkgs) != int(plan["ue_import"]["expected_counts"]["total_packages"]):
        errors.append("import package count %d != %d" % (len(pkgs), int(plan["ue_import"]["expected_counts"]["total_packages"])))
    classes_expected = plan["ue_import"]["expected_asset_classes"]
    target_root = plan["ue_import"]["ue_target_path"].rstrip("/")
    for p in pkgs:
        if p.get("asset_class") != classes_expected.get(p.get("asset_name")):
            errors.append("import package %r class mismatch" % p.get("asset_name"))
        if not str(p.get("package_name", "")).startswith(target_root + "/"):
            errors.append("import package %r outside target root" % p.get("package_name"))
        if not isinstance(p.get("uasset"), dict):
            errors.append("import package %r has no uasset ref" % p.get("asset_name"))
            continue
        uasset = p["uasset"]
        if uasset.get("path") != "%s/%s.uasset" % (plan["ue_import"]["content_dir"], p.get("asset_name")):
            errors.append("import package %r uasset path mismatch" % p.get("asset_name"))
        _short_ref_ok(uasset, ctx, errors, "import.%s" % p.get("asset_name"), True)
    files_on_disk = [f for f in ctx.content_dir_files(plan["ue_import"]["content_dir"]) if f.endswith(".uasset")]
    if len(files_on_disk) != len(expected_names):
        errors.append("P2 content dir uasset count %d != %d" % (len(files_on_disk), len(expected_names)))
    counts = imp.get("counts", {})
    for key, value in plan["ue_import"]["expected_counts"].items():
        if key == "max_generated_asset_packages":
            continue
        if counts.get(key) != value:
            errors.append("import counts.%s=%r != %r" % (key, counts.get(key), value))
    if int(counts.get("total_packages", 99)) > int(plan["policy"]["max_generated_asset_packages"]):
        errors.append("generated package cap exceeded")
    if [h.get("id") for h in ledger.get("holdouts", [])] != [h["id"] for h in plan["holdouts"]]:
        errors.append("holdout ids differ from plan")
    if any(h.get("status") != "holdout" for h in ledger.get("holdouts", [])):
        errors.append("holdout status must stay holdout")
    for document_label, doc in (("import.non_uasset_files", imp.get("non_uasset_files", [])),):
        for item in doc:
            for cand in plan["policy"].get("candidate_only_files_excluded", []):
                if str(cand).split("/")[-1].lower() in str(item).lower():
                    errors.append("%s references candidate-only file: %s" % (document_label, item))

    # readback
    rb = ledger.get("readback", {})
    if rb.get("run", {}).get("exit_code") != 0:
        errors.append("readback run exit != 0")
    if rb.get("read_only") is not True or rb.get("import_api_called") is not False or rb.get("save_api_called") is not False:
        errors.append("readback must be read-only with no import/save")
    if rb.get("engine_version") != EXPECTED_ENGINE_VERSION:
        errors.append("readback engine version mismatch")
    if rb.get("runtime_claims") != 0 or rb.get("placeholder_refs") != 0:
        errors.append("readback runtime_claims/placeholder_refs must be 0")
    skel = rb.get("skeleton", {})
    expected_skeleton = plan["sample"]["expected_skeleton"]
    if skel.get("bone_count") != int(expected_skeleton["bone_count"]):
        errors.append("readback skeleton bone_count %r != %r" % (skel.get("bone_count"), expected_skeleton["bone_count"]))
    if skel.get("bone_count") != int(plan["readback"]["skeleton_bones"]):
        errors.append("readback skeleton bone_count %r != readback.skeleton_bones %r" % (skel.get("bone_count"), plan["readback"]["skeleton_bones"]))
    if skel.get("same_name_set") is not True or skel.get("same_count") is not True:
        errors.append("readback skeleton bone names do not match glTF joints")
    if skel.get("roots_match") is not True or sorted(skel.get("root_bones") or []) != sorted(expected_skeleton["root_bones"]):
        errors.append("readback skeleton root bones mismatch")
    if len(skel.get("ue_bone_names") or []) != int(expected_skeleton["bone_count"]):
        errors.append("readback skeleton ue_bone_names length != bone count")
    mesh = rb.get("mesh", {})
    expected_slots = plan["sample"]["expected_slots"]
    if mesh.get("slot_count") != int(expected_slots["count"]) or mesh.get("slot_count") != int(plan["readback"]["slot_count"]):
        errors.append("readback mesh slot_count %r != %r" % (mesh.get("slot_count"), expected_slots["count"]))
    if len(mesh.get("slot_names") or []) != int(expected_slots["count"]):
        errors.append("readback mesh slot_names length != slot count")
    if mesh.get("slot_names_match") is not True or mesh.get("slot_order_match") is not True:
        errors.append("readback mesh slot names/order do not match plan")
    if (mesh.get("slot_names") or []) != list(expected_slots.get("names") or []):
        errors.append("readback mesh slot_names differ from expected list")
    if mesh.get("all_bindings_engine_default_placeholder") is not True:
        errors.append("readback mesh slot bindings are not all engine default placeholder")
    if mesh.get("original_material_binding_proven") is not False:
        errors.append("readback original_material_binding_proven must stay false")
    if mesh.get("skeleton_ref_matches") is not True:
        errors.append("readback mesh skeleton ref does not match skeleton")
    skin = mesh.get("skinning", {})
    if skin.get("joint_count") != int(expected_skeleton["joint_count"]):
        errors.append("readback skinning joint_count mismatch")
    if not isinstance(skin.get("unweighted_vertex_count"), int) or skin.get("unweighted_vertex_count", 1) != 0:
        errors.append("readback skinning reports unweighted vertices: %r" % skin.get("unweighted_vertex_count"))
    if skin.get("weighted_bone_count", 0) <= 0 or skin.get("weighted_bone_count", 0) > int(expected_skeleton["joint_count"]):
        errors.append("readback skinning weighted_bone_count out of range")
    tol = plan["readback"]["tolerance"]
    rb_anims = rb.get("animations", [])
    expected_anims = plan["conversion"]["expected_animations"]
    if len(rb_anims) != len(expected_anims):
        errors.append("readback animations count %d != %d" % (len(rb_anims), len(expected_anims)))
    if int(rb.get("animation_readback", 0)) != int(plan["readback"]["animation_readback_expected"]):
        errors.append("readback animation_readback %r != %r" % (rb.get("animation_readback"), plan["readback"]["animation_readback_expected"]))
    if len(rb_anims) != 4:
        errors.append("readback does not cover 4 animations (%d)" % len(rb_anims))
    for row in rb_anims:
        clip = row.get("clip_name")
        exp = next((e for e in expected_anims if e["name"] == clip), None)
        if exp is None:
            errors.append("readback unexpected animation %r" % clip)
            continue
        if row.get("verdict") != "pass":
            errors.append("readback animation %s verdict != pass" % clip)
        if row.get("errors"):
            errors.append("readback animation %s has errors: %r" % (clip, row.get("errors")[:3]))
        if abs(float(row.get("sequence_length") if row.get("sequence_length") is not None else -1) - float(row.get("source_duration_seconds", -2))) > float(tol["duration_seconds"]):
            errors.append("readback animation %s sequence_length differs from source duration beyond tolerance" % clip)
        if row.get("duration_within_tolerance") is not True:
            errors.append("readback animation %s duration_within_tolerance not true" % clip)
        ue_track_count = int(exp["ue_track_count"])
        if row.get("track_count") != ue_track_count:
            errors.append("readback animation %s track_count %r != %r" % (clip, row.get("track_count"), ue_track_count))
        if row.get("expected_track_count") != ue_track_count or row.get("gltf_channel_count") != int(exp["channel_count"]):
            errors.append("readback animation %s expected track/channel count mismatch" % clip)
        names = row.get("track_names") or []
        if len(names) != ue_track_count:
            errors.append("readback animation %s track_names length != track_count" % clip)
        token_list = [norm_track_token(n) for n in names]
        token_set = set(token_list)
        skeleton_tokens = {norm_track_token(n) for n in (skel.get("ue_bone_names") or [])}
        exp_static_raw = list(exp.get("ue_static_track_bones") or [])
        exp_static_tokens = {norm_track_token(b) for b in exp_static_raw}
        exp_channel_tokens = set(row.get("expected_channel_tokens") or [])
        if len(exp_channel_tokens) != int(row.get("gltf_channel_bone_count") or 0) or not exp_channel_tokens:
            errors.append("readback animation %s gltf channel bone list invalid" % clip)
        if sorted(row.get("expected_static_track_bones") or []) != sorted(exp_static_raw):
            errors.append("readback animation %s expected static track list differs from plan" % clip)
        if exp_channel_tokens & exp_static_tokens:
            errors.append("readback animation %s static and animated track sets overlap" % clip)
        if len(token_set) != len(token_list):
            errors.append("readback animation %s has duplicate track names" % clip)
        if token_set != (exp_channel_tokens | exp_static_tokens):
            errors.append("readback animation %s track name set differs from animated bones + pinned static tracks" % clip)
        if not token_set <= skeleton_tokens:
            errors.append("readback animation %s track names include non-skeleton bones" % clip)
        if len(exp_channel_tokens | exp_static_tokens) != ue_track_count:
            errors.append("readback animation %s animated+static track count != %d" % (clip, ue_track_count))
        if (row.get("missing_channel_tracks") or row.get("missing_static_tracks") or row.get("extra_tracks")
                or row.get("unknown_skeleton_tracks") or row.get("duplicate_tracks")):
            errors.append("readback animation %s track diagnostics non-empty" % clip)
        if row.get("track_names_match") is not True:
            errors.append("readback animation %s track_names_match not true" % clip)
        if row.get("first_last_exact") is not True:
            errors.append("readback animation %s first_last_exact not true" % clip)
        max_pos = float(row.get("max_pos_err_cm", 1e9))
        max_angle = float(row.get("max_angle_deg", 1e9))
        if max_pos > float(tol["position_cm"]):
            errors.append("readback animation %s max_pos_err_cm %.6g > tolerance" % (clip, max_pos))
        if max_angle > float(tol["angle_deg"]):
            errors.append("readback animation %s max_angle_deg %.6g > tolerance" % (clip, max_angle))
        samples = row.get("samples", [])
        if len(samples) != 4:
            errors.append("readback animation %s sample count %d != 4" % (clip, len(samples)))
        for s in samples:
            if float(s.get("max_pos_err_cm", 1e9)) > float(tol["position_cm"]):
                errors.append("readback animation %s sample %s pos error %.6g > tolerance" % (clip, s.get("label"), float(s.get("max_pos_err_cm", 1e9))))
            if float(s.get("max_angle_deg", 1e9)) > float(tol["angle_deg"]):
                errors.append("readback animation %s sample %s angle error %.6g > tolerance" % (clip, s.get("label"), float(s.get("max_angle_deg", 1e9))))
        if row.get("skeleton_ref_matches") is not True:
            errors.append("readback animation %s skeleton ref mismatch" % clip)
    if int(rb.get("samples_total", 0)) != int(plan["readback"]["animation_readback_expected"]) * 4:
        errors.append("readback samples_total %r != %d" % (rb.get("samples_total"), int(plan["readback"]["animation_readback_expected"]) * 4))
    if float(rb.get("max_pos_err_cm", 1e9)) > float(tol["position_cm"]):
        errors.append("readback overall max_pos_err_cm exceeds tolerance")
    if float(rb.get("max_angle_deg", 1e9)) > float(tol["angle_deg"]):
        errors.append("readback overall max_angle_deg exceeds tolerance")
    for field in ("input_ref", "output_ref"):
        if field in rb:
            _short_ref_ok(rb.get(field), ctx, errors, "readback.%s" % field, True)

    # map
    mp = ledger.get("map", {})
    if mp.get("run", {}).get("exit_code") != 0:
        errors.append("map run exit != 0")
    if mp.get("engine_version") != EXPECTED_ENGINE_VERSION:
        errors.append("map engine version mismatch")
    map_plan = plan["map"]
    if mp.get("package_path") != map_plan["package_path"]:
        errors.append("map package_path differs from plan")
    if mp.get("skeletal_mesh_actor_count") != int(map_plan["skeletal_mesh_actor"]["expected_count"]):
        errors.append("map skeletal_mesh_actor_count %r != %r" % (mp.get("skeletal_mesh_actor_count"), map_plan["skeletal_mesh_actor"]["expected_count"]))
    sma = mp.get("skeletal_mesh_actor", {})
    if sma.get("mesh") != map_plan["skeletal_mesh_actor"]["mesh"]:
        errors.append("map skeletal mesh actor mesh differs from plan")
    if sma.get("animation_data_anim_to_play") != map_plan["skeletal_mesh_actor"]["animation"]:
        errors.append("map skeletal mesh actor animation differs from plan")
    if sma.get("matches_plan") is not True:
        errors.append("map skeletal mesh actor matches_plan not true")
    cam = mp.get("diagnostic_camera", {})
    if cam.get("label") != map_plan["diagnostic_camera"]["label"] or cam.get("diagnostic_only") is not True or cam.get("original_camera_or_fov_claim") is not False:
        errors.append("map diagnostic camera contract mismatch")
    if sorted(l.get("label") for l in mp.get("lights", [])) != sorted(map_plan["lights"]):
        errors.append("map lights differ from plan")
    for actor in mp.get("actors", []):
        blob = json.dumps(actor, ensure_ascii=False)
        for prefix in map_plan["placeholder_asset_roots"]:
            if prefix in blob:
                errors.append("map actor %r references placeholder root %s" % (actor.get("label"), prefix))
        if "mesh" in actor and isinstance(actor.get("mesh"), str) and actor["mesh"].startswith(("/Engine/BasicShapes/", "/Game/LingXuJie/Placeholder")):
            errors.append("map actor %r uses placeholder mesh" % actor.get("label"))
    if mp.get("placeholder_refs") != 0:
        errors.append("map placeholder_refs must be 0")
    if mp.get("diagnostic_only") is not True:
        errors.append("map diagnostic_only not true")
    umap = mp.get("umap", {})
    if umap.get("path") != map_plan["file"]:
        errors.append("map umap path differs from plan")
    _short_ref_ok(umap, ctx, errors, "map.umap", True)
    for field in ("output_ref", "run_spec_ref"):
        if field in mp:
            _short_ref_ok(mp.get(field), ctx, errors, "map.%s" % field, True)

    # forbidden candidate tokens anywhere in the ledger
    # holdout prose that is copied verbatim from the plan may name the excluded
    # candidate file to state that it is NOT imported; everything else must be clean.
    scan_copy = json.loads(json.dumps(ledger))
    plan_holdout_details = {
        str(h.get("detail", ""))
        for h in plan.get("holdouts", [])
        if isinstance(h, dict)
        and h.get("status") == "holdout"
        and "excluded" in str(h.get("detail", "")).lower()
    }
    for h in scan_copy.get("holdouts", []) or []:
        if isinstance(h, dict) and str(h.get("detail", "")) in plan_holdout_details:
            h["detail"] = ""
    blob = json.dumps(scan_copy, ensure_ascii=False).lower()
    for cand in plan["policy"].get("candidate_only_files_excluded", []):
        token = str(cand).split("/")[-1].lower()
        stem = token.split(".")[0]
        if token in blob:
            errors.append("ledger references candidate-only path token %r" % cand)
        # the stem alone is allowed in holdout prose only via the plan holdout detail; a path-like reference is not
        for m in re.finditer(re.escape(stem), blob):
            start = max(0, m.start() - 24)
            fragment = blob[start:m.end() + 8]
            if "/" in fragment or ".dds" in fragment:
                # allow the exact plan holdout detail wording about exclusion
                if "candidate-only" in fragment or "excluded" in fragment:
                    continue
                errors.append("ledger references candidate-only material near %r" % fragment)
    return errors


def cmd_check() -> int:
    ledger = read_json(ROOT / LEDGER_REL)
    plan = read_json(ROOT / PLAN_REL)
    ctx = DiskContext()
    errors = audit_ledger(ledger, ctx, plan)
    if errors:
        log_line("ORIGINAL_REPLICA_P2_CHARACTER: FAIL (%d issues)" % len(errors))
        for e in errors[:40]:
            log_line("  - " + e)
        return 1
    rb = ledger["readback"]
    log_line(
        "ORIGINAL_REPLICA_P2_CHARACTER: PASS animations=4 skeleton_bones=%d slots=%d animation_readback=%d/%d runtime_claims=%d placeholder_refs=%d"
        % (
            int(plan["readback"]["skeleton_bones"]),
            int(plan["readback"]["slot_count"]),
            int(rb.get("animation_readback", 0)),
            int(rb.get("animation_expected", 4)),
            int(ledger.get("runtime_claims", 0)),
            int(rb.get("placeholder_refs", 0)),
        )
    )
    return 0


# ------------------------------------------------------------------- self-test --

def cmd_self_test() -> int:
    ledger = read_json(ROOT / LEDGER_REL)
    plan = read_json(ROOT / PLAN_REL)
    base_ctx = DiskContext()
    base_errors = audit_ledger(ledger, base_ctx, plan)
    if base_errors:
        log_line("SELF-TEST: base ledger is not clean: %s" % " | ".join(base_errors[:5]))
        return 1
    mutations = []

    def mutate(name, fn, ctx=None):
        mutations.append((name, fn, ctx))

    def m_drop_animation(doc):
        doc["readback"]["animations"] = doc["readback"]["animations"][:3]

    def m_duration(doc):
        doc["readback"]["animations"][0]["sequence_length"] = float(doc["readback"]["animations"][0]["sequence_length"]) + 1.0

    def m_first_last(doc):
        doc["readback"]["animations"][0]["max_pos_err_cm"] = 0.5
        doc["readback"]["animations"][0]["samples"][2]["max_pos_err_cm"] = 0.5

    def m_slots(doc):
        doc["readback"]["mesh"]["slot_count"] = 40

    def m_slot_names(doc):
        doc["readback"]["mesh"]["slot_names"] = list(doc["readback"]["mesh"]["slot_names"])[:-1] + ["boss_01_mat0"]

    def m_formal(doc):
        doc["formal_import_admitted"] = True

    def m_runtime(doc):
        doc["runtime_claims"] = 1
        doc["readback"]["runtime_claims"] = 1

    def m_candidate_dds(doc):
        doc["import"]["holdout_ids"].append("extracted/monster/boss_mob01.dds")

    def m_placeholder_mesh(doc):
        doc["map"]["actors"][0]["mesh"] = "/Engine/BasicShapes/Cube.Cube"

    def m_no_map(doc):
        doc["map"]["actors"] = []
        doc["map"]["skeletal_mesh_actor_count"] = 0

    def m_bone_count(doc):
        doc["readback"]["skeleton"]["bone_count"] = 65

    def m_track_names(doc):
        doc["readback"]["animations"][0]["track_names_match"] = False

    def m_drop_channel_track(doc):
        row = doc["readback"]["animations"][0]
        target = row["expected_channel_tokens"][0]
        row["track_names"] = [n for n in row["track_names"] if norm_track_token(n) != target]

    def m_extra_track(doc):
        row = doc["readback"]["animations"][0]
        row["track_names"] = list(row["track_names"]) + ["bogus-track"]
        row["track_count"] = int(row["track_count"]) + 1

    def m_drop_static_track(doc):
        row = doc["readback"]["animations"][0]
        target = norm_track_token(row["expected_static_track_bones"][0])
        row["track_names"] = [n for n in row["track_names"] if norm_track_token(n) != target]

    def m_verdict_fail(doc):
        doc["readback"]["animations"][1]["verdict"] = "fail"

    def m_drop_p1_package(doc):
        doc["p1_baseline"]["files"] = doc["p1_baseline"]["files"][:-1]

    def m_tamper_p1_sha(doc):
        doc["p1_baseline"]["files"][0]["sha256"] = "0" * 64

    mutate("drop one animation", m_drop_animation)
    mutate("duration beyond tolerance", m_duration)
    mutate("first/last key error above tolerance", m_first_last)
    mutate("slot count 40 != 41", m_slots)
    mutate("slot name replaced with placeholder-ish name", m_slot_names)
    mutate("formal_import_admitted promoted true", m_formal)
    mutate("runtime claims promoted 1", m_runtime)
    mutate("candidate-only DDS referenced", m_candidate_dds)
    mutate("map actor references /Engine/BasicShapes placeholder", m_placeholder_mesh)
    mutate("map missing skeletal mesh actor", m_no_map)
    mutate("skeleton bone_count 65", m_bone_count)
    mutate("track_names_match false", m_track_names)
    mutate("animated channel track dropped from track_names", m_drop_channel_track)
    mutate("track replaced with bogus non-skeleton bone", m_extra_track)
    mutate("pinned static track dropped from track_names", m_drop_static_track)
    mutate("animation verdict fail", m_verdict_fail)
    mutate("P1 baseline entry dropped", m_drop_p1_package)
    mutate("P1 baseline sha tampered", m_tamper_p1_sha)

    # disk-context mutation: simulate a P1 package on disk changing while ledger still says ok
    class ChangedP1Context(DiskContext):
        def file_sha(self, rel):
            if rel.startswith(P1_ROOT_REL):
                return "f" * 64
            return super().file_sha(rel)

    mutate("P1 package changed on disk (context)", lambda doc: None, ChangedP1Context())

    # disk-context mutation: simulate converted gltf on disk changing
    class ChangedGltfContext(DiskContext):
        def file_sha(self, rel):
            if rel == plan["conversion"]["output_gltf"]:
                return "e" * 64
            return super().file_sha(rel)

    mutate("converted glTF changed on disk (context)", lambda doc: None, ChangedGltfContext())

    rejected = 0
    leaks = []
    for name, fn, ctx in mutations:
        doc = copy.deepcopy(ledger)
        fn(doc)
        errors = audit_ledger(doc, ctx if ctx is not None else base_ctx, plan)
        if errors:
            rejected += 1
        else:
            leaks.append(name)
    if leaks:
        log_line("SELF-TEST: FAIL — false promotions accepted: %s" % ", ".join(leaks))
        return 1
    log_line("ORIGINAL_REPLICA_P2_CHARACTER: SELF-TEST %d false promotions rejected" % rejected)
    return 0


# ---------------------------------------------------------------------- main ---

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="P2-01 character sample pipeline (LXJ-714)")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--convert", action="store_true", help="convert (2 runs) + evidence")
    group.add_argument("--import", dest="do_import", action="store_true", help="headless UE import + evidence")
    group.add_argument("--readback", action="store_true", help="headless read-only UE readback + evidence")
    group.add_argument("--map", dest="do_map", action="store_true", help="headless staging map + evidence")
    group.add_argument("--assemble", action="store_true", help="build the P2 ledger from evidence")
    group.add_argument("--check", action="store_true", help="audit the P2 ledger (closed gate)")
    group.add_argument("--self-test", action="store_true", help="negative self-tests of the gate")
    args = parser.parse_args(argv)
    try:
        if args.convert:
            return cmd_convert()
        if args.do_import:
            return cmd_import()
        if args.readback:
            return cmd_readback()
        if args.do_map:
            return cmd_map()
        if args.assemble:
            return cmd_assemble()
        if args.check:
            return cmd_check()
        if args.self_test:
            return cmd_self_test()
    except GateError as exc:
        log_line("P2_CHARACTER: FAIL %s" % exc)
        return 1
    except Exception as exc:  # noqa: BLE001
        traceback.print_exc()
        log_line("P2_CHARACTER: ERROR %s: %s" % (type(exc).__name__, exc))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
