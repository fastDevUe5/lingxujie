"""P2-02 (LXJ-715) official READ-ONLY readback of the 8 imported 103 StaticMesh props.

Runs headless in UnrealEditor-Cmd.exe -run=pythonscript. Reads
Saved/OriginalClient/p2-02/readback/readback-input.json (expectations derived from the
fixed-source glTF: UE positions (x,z,y)*100 cm, per-vertex UV == glTF UV, triangle
vertex-id order == glTF index order with cumulative per-primitive vertex offsets,
expected slot names + bounds) and writes readback-output.json with counts, per-item
bad counters and max errors. Uses only official read APIs: load_asset,
mesh.get_static_mesh_description(0) (StaticMeshDescription.h: get_vertex_count,
get_vertex_position, get_vertex_instance_count, get_triangle_vertex_instances,
get_vertex_instance_vertex, get_vertex_instance_uv), mesh.get_bounds(),
mesh.static_materials, and StaticMeshEditorSubsystem.get_num_uv_channels when the
subsystem is available in this process. Never imports, never saves, never creates
or edits any asset.
"""
from __future__ import annotations

import json
import traceback
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[2]
IN_PATH = ROOT / "Saved" / "OriginalClient" / "p2-02" / "readback" / "readback-input.json"
OUT_PATH = ROOT / "Saved" / "OriginalClient" / "p2-02" / "readback" / "readback-output.json"


def log(text: str) -> None:
    unreal.log("[LingXuJie] P2_SCENE_READBACK: " + str(text))


def norm_token(text: str) -> str:
    return "".join(ch for ch in str(text).lower() if ch.isalnum())


def read_mesh(entry: dict, tol: dict, editor_subsystem) -> dict:
    out = {
        "stem": entry["stem"],
        "package_name": entry["package_name"],
        "object_path": entry["object_path"],
        "errors": [],
    }
    try:
        mesh = unreal.load_asset(entry["object_path"])
        if mesh is None:
            raise RuntimeError("load_asset returned None: %s" % entry["object_path"])
        out["class_name"] = str(mesh.get_class().get_name())
        if not isinstance(mesh, unreal.StaticMesh):
            raise RuntimeError("asset is not StaticMesh: %s" % out["class_name"])
        desc = mesh.get_static_mesh_description(0)
        vertex_count = int(desc.get_vertex_count())
        triangle_count = int(desc.get_triangle_count())
        instance_count = int(desc.get_vertex_instance_count())
        out["vertex_count"] = vertex_count
        out["triangle_count"] = triangle_count
        out["vertex_instance_count"] = instance_count
        expects = entry["expects"]
        exp_positions = expects["positions"]
        exp_uvs = expects["uvs"]
        exp_triangles = expects["triangles"]
        if vertex_count != len(exp_positions):
            out["errors"].append("vertex_count %d != expected %d" % (vertex_count, len(exp_positions)))
        if triangle_count != len(exp_triangles):
            out["errors"].append("triangle_count %d != expected %d" % (triangle_count, len(exp_triangles)))
        if instance_count != triangle_count * 3:
            out["errors"].append("vertex_instance_count %d != triangle_count*3" % instance_count)

        # positions in vertex-id order (importer appends one vertex per glTF POSITION in order)
        pos_tol = float(tol["position_cm"])
        position_bad = 0
        position_max_err = 0.0
        position_samples = []
        for vertex_id in range(min(vertex_count, len(exp_positions))):
            actual = desc.get_vertex_position(unreal.VertexID(vertex_id))
            expected = exp_positions[vertex_id]
            err = max(abs(actual.x - expected[0]), abs(actual.y - expected[1]), abs(actual.z - expected[2]))
            if err > position_max_err:
                position_max_err = err
            if err > pos_tol:
                position_bad += 1
                if len(position_samples) < 3:
                    position_samples.append({"vertex": vertex_id, "ue": [actual.x, actual.y, actual.z], "expected": list(expected)})
        out["position_bad"] = position_bad
        out["position_max_err_cm"] = position_max_err
        out["position_samples"] = position_samples

        # triangles: vertex-id triples must equal glTF index triples with per-primitive offsets
        forward = {}
        reversed_map = {}
        for tri in exp_triangles:
            key = (int(tri[0]), int(tri[1]), int(tri[2]))
            forward[key] = forward.get(key, 0) + 1
            rkey = (key[2], key[1], key[0])
            reversed_map[rkey] = reversed_map.get(rkey, 0) + 1
        triangle_bad = 0
        winding_bad = 0
        tri_samples = []
        for triangle_id in range(triangle_count):
            instances = desc.get_triangle_vertex_instances(unreal.TriangleID(triangle_id))
            if len(instances) != 3:
                triangle_bad += 1
                continue
            vertex_ids = tuple(desc.get_vertex_instance_vertex(inst).id_value for inst in instances)
            if forward.get(vertex_ids, 0) > 0:
                forward[vertex_ids] -= 1
            elif reversed_map.get(vertex_ids, 0) > 0:
                winding_bad += 1
            else:
                triangle_bad += 1
                if len(tri_samples) < 3:
                    tri_samples.append({"triangle": triangle_id, "ue_vertex_ids": list(vertex_ids)})
        out["triangle_bad"] = triangle_bad
        out["winding_bad"] = winding_bad
        out["triangle_samples"] = tri_samples

        # UVs: per corner; UE UV == source glTF UV (no V flip; verified by P1 pipeline)
        uv_tol = float(tol["uv"])
        uv_bad = 0
        uv_max_err = 0.0
        uv_corner_count = 0
        uv_samples = []
        for triangle_id in range(triangle_count):
            instances = desc.get_triangle_vertex_instances(unreal.TriangleID(triangle_id))
            for inst in instances:
                vertex_id = desc.get_vertex_instance_vertex(inst).id_value
                uv = desc.get_vertex_instance_uv(inst, 0)
                uv_corner_count += 1
                if vertex_id >= len(exp_uvs):
                    uv_bad += 1
                    continue
                expected = exp_uvs[vertex_id]
                err = max(abs(uv.x - expected[0]), abs(uv.y - expected[1]))
                if err > uv_max_err:
                    uv_max_err = err
                if err > uv_tol:
                    uv_bad += 1
                    if len(uv_samples) < 3:
                        uv_samples.append({"triangle": triangle_id, "vertex": vertex_id, "ue": [uv.x, uv.y], "expected": list(expected)})
        out["uv_corner_count"] = uv_corner_count
        out["uv_bad"] = uv_bad
        out["uv_max_err"] = uv_max_err
        out["uv_samples"] = uv_samples

        # UV channel count: editor subsystem only (commandlet has no editor subsystem -> null)
        uv_channels = None
        uv_channel_error = None
        try:
            if editor_subsystem is not None:
                uv_channels = int(editor_subsystem.get_num_uv_channels(mesh, 0))
            else:
                uv_channel_error = "StaticMeshEditorSubsystem unavailable in this process (commandlet); per-corner UV0 values are still verified via the mesh description"
        except Exception as exc:  # noqa: BLE001
            uv_channel_error = "%s: %s" % (type(exc).__name__, exc)
        out["uv_channels"] = uv_channels
        out["uv_channels_note"] = uv_channel_error

        # Material slots + placeholder bindings
        slots = list(mesh.get_editor_property("static_materials"))
        slot_names = [str(item.get_editor_property("material_slot_name")) for item in slots]
        bindings = []
        for item in slots:
            material = item.get_editor_property("material_interface")
            bindings.append(material.get_path_name() if material is not None else None)
        out["material_slot_count"] = len(slots)
        out["material_slot_names"] = slot_names
        out["material_slot_bindings"] = bindings
        out["slot_names_match"] = [norm_token(n) for n in slot_names] == [norm_token(n) for n in expects["slot_names"]]
        out["placeholder_bindings"] = [
            (b is None or norm_token(Path(b.split(".")[0]).name) in ("worldgridmaterial", "defaultmaterial"))
            for b in bindings
        ]
        out["all_placeholder_bindings"] = all(out["placeholder_bindings"])

        # Bounds from mesh.get_bounds() vs expected positions bbox
        positions = exp_positions
        mins = [min(p[i] for p in positions) for i in range(3)]
        maxs = [max(p[i] for p in positions) for i in range(3)]
        exp_origin = [(mins[i] + maxs[i]) / 2.0 for i in range(3)]
        exp_extent = [(maxs[i] - mins[i]) / 2.0 for i in range(3)]
        bounds = mesh.get_bounds()
        origin = [float(bounds.origin.x), float(bounds.origin.y), float(bounds.origin.z)]
        extent = [float(bounds.box_extent.x), float(bounds.box_extent.y), float(bounds.box_extent.z)]
        scale = max(abs(v) for v in exp_origin + exp_extent + origin + extent)
        btol = max(float(tol["bounds_cm"]), float(tol["bounds_relative"]) * scale)
        b_err = max(max(abs(origin[i] - exp_origin[i]), abs(extent[i] - exp_extent[i])) for i in range(3))
        out["bounds_origin"] = origin
        out["bounds_extent"] = extent
        out["expected_bounds_origin"] = exp_origin
        out["expected_bounds_extent"] = exp_extent
        out["bounds_max_err_cm"] = b_err
        out["bounds_tolerance_cm"] = btol
        out["bounds_bad"] = int(b_err > btol)
        out["mesh_bounds_ok"] = bool(
            position_bad == 0 and triangle_bad == 0 and winding_bad == 0 and uv_bad == 0
            and out["bounds_bad"] == 0 and out["slot_names_match"]
            and out["all_placeholder_bindings"]
            and (uv_channels is None or uv_channels >= 1)
            and len(out["errors"]) == 0
        )
    except Exception as exc:  # noqa: BLE001
        out["errors"].append("%s: %s" % (type(exc).__name__, exc))
        out["traceback"] = traceback.format_exc()
        out["mesh_bounds_ok"] = False
    return out


def main() -> None:
    with IN_PATH.open("r", encoding="utf-8") as handle:
        spec = json.load(handle)
    tol = spec.get("tolerance", {})
    targets = spec.get("expected_packages", [])
    models = spec.get("models", [])
    out = {
        "schema_version": 1,
        "card": "LXJ-715",
        "ok": False,
        "read_only": True,
        "import_api_called": False,
        "save_api_called": False,
        "engine_version": str(unreal.SystemLibrary.get_engine_version()),
        "ue_target_path": spec.get("ue_target_path"),
        "packages_scanned": [],
        "meshes": [],
        "readback_ok_count": 0,
        "errors": [],
    }
    try:
        registry = unreal.AssetRegistryHelpers.get_asset_registry()
        target = str(spec.get("ue_target_path", "")).rstrip("/")
        try:
            registry.scan_paths_synchronous([target], True)
        except Exception as exc:  # noqa: BLE001
            out["errors"].append("registry scan warning: %s: %s" % (type(exc).__name__, exc))
        found = list(registry.get_assets_by_path(target, recursive=True))
        out["packages_scanned"] = sorted(str(item.package_name) for item in found)
        if len(found) != len(targets):
            out["errors"].append("registry package count %d != expected %d" % (len(found), len(targets)))
        editor_subsystem = None
        try:
            editor_subsystem = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
        except Exception:
            editor_subsystem = None
        for entry in models:
            result = read_mesh(entry, tol, editor_subsystem)
            out["meshes"].append(result)
            if result.get("mesh_bounds_ok"):
                out["readback_ok_count"] += 1
        out["ok"] = bool(out["readback_ok_count"] == len(models) and len(models) > 0 and not out["errors"])
        log("P2_SCENE_READBACK: DONE meshes=%d readback_ok=%d" % (len(models), out["readback_ok_count"]))
    except Exception as exc:  # noqa: BLE001
        out["errors"].append("%s: %s" % (type(exc).__name__, exc))
        out["traceback"] = traceback.format_exc()
        log("P2_SCENE_READBACK: FAILED %s: %s" % (type(exc).__name__, exc))
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=2)


try:
    main()
except Exception as exc:  # bottom guard: never let the commandlet exit silently without a file
    failure = {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc), "traceback": traceback.format_exc()}
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as handle:
        json.dump(failure, handle, ensure_ascii=False, indent=2)
    unreal.log_error("[LingXuJie] P2_SCENE_READBACK: FAILED %s" % failure["traceback"])
    raise
