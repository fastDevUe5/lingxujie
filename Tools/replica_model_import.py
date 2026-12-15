"""LXJ-464: verify frozen inputs, name/convert the five-domain MOD models, and import them.

Run inside the editor for pilot/import (official Interchange import):

    bash Tools/uepy.sh Tools/replica_model_import.py

`run_python(code)` has no argv, so the mode/chunk size come from Saved/ReplicaModels/command.json
(e.g. {"mode":"convert","limit":300}).  Direct `py Tools/replica_model_import.py --convert` also
works for the pure conversion half.

Modes:
  status          counters from the local ledgers
  verify-inputs   six frozen hashes + all 4,329 MOD payloads -> inputs.json
  names           pack-qualified asset paths, collision check, assets.jsonl
  convert         MOD -> glTF + deterministic roundtrip gate (resumable, limit)
  analyze         reproducible source-structure counts for the card blockers (no asset writes)
  pilot           12 covering records: convert -> Interchange import -> readback gate
  import          batch Interchange import of already-converted records (resumable, limit)
  rollback        stop-loss: delete /Game/Replica/Characters and Saved/ReplicaModels (yes=true)

Acceptance lines (printed only when the step is complete):
  MODEL_RECORDS: 4329 / SKINNED_RECORDS: 1938 STATIC_RECORDS: 2390 EMPTY_RECORDS: 1
  GLTF_CONVERTED: 4328/4328 / GLTF_ROUNDTRIP_MISMATCH: 0 / CONVERSION: PASS
  IMPORTED: 4322/4322 (6 duplicate-bone records blocked, 1 empty skipped) /
  IMPORT_FAILED: 0 / MATERIAL_ASSETS_CREATED: 0 / IMPORT: PASS
"""

import json
import os
import sys
import time

try:
    import unreal
except ImportError:  # pure conversion/input checks do not need the editor
    unreal = None

if unreal is not None:
    _TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
else:
    _TOOLS = os.path.dirname(os.path.abspath(__file__))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
# The editor keeps sys.modules across run_python calls; force fresh helper imports (gotcha #155).
sys.modules.pop("replica_model_gltf", None)
import replica_model_gltf as R  # noqa: E402 - needs the sys.path line above

EXPECTED_CONVERTED = 4328
EXPECTED_IMPORTED = 4322
EXPECTED_BLOCKED = 6
PILOT_IDENTITIES = [
    # 5 PakStem, multi-mesh, static, 96-bone multi-root (synthetic root), material slot 1/2/10,
    # '+', version 1/2, material_num=0, and the >4-influence edge case (measured).
    # w_body01 (192 bones) is deliberately blocked after owner decision A (duplicate bone names).
    "pak:Character.pak#1006:ev_w_santa_yellow.mod",
    "pak:Character.pak#100:w_kwon+10.mod",
    "pak:Character.pak#1446:13190.mod",
    "pak:Character.pak#3629:m_face01.mod",
    "pak:Character.pak#1017:ef_sword001.mod",
    "pak:Character.pak#4076:null.mod",
    "pak:Character.pak#1228:556a1.mod",
    "pak:Character.pak#1021:ef_kwongold_r.mod",
    "pak:monster.pak#1005:l182.mod",
    "pak:NPC.pak#105:n078.mod",
    "pak:Pet.pak#105:p027_a.mod",
    "pak:Titan.pak#100:t_v1_f_lod1.mod",
]


def log(message):
    print(message, flush=True)


def normalize_object_path(path):
    return str(path).split(".")[0]


def empty_row(record):
    return {
        "identity": record["identity"],
        "source_sha256": record["sha256"],
        "model_class": "SKIP_EMPTY",
        "status": "empty_skipped",
        "object_path": None,
        "vertex_count": 0,
        "triangle_count": 0,
        "joint_count": 0,
        "material_count": 0,
        "unweighted_vertices": 0,
        "influences_truncated_vertices": 0,
        "influences_dropped": 0,
        "weights_normalized_vertices": 0,
        "normals_rebuilt_mesh_blocks": 0,
        "nonfinite_positions": 0,
        "nonfinite_normals": 0,
        "nonfinite_uvs": 0,
        "joint_names": [],
        "joint_names_gltf_sanitized": [],
        "joint_names_ue": [],
        "blocked_reason": None,
        "root_count": 0,
        "source_bone_count": 0,
        "synthetic_root_added": False,
        "synthetic_root_name": None,
        "gltf_material_names": [],
        "source_material_names": [],
        "source_material_indices": [],
        "material_indices_used": [],
        "centre_cm": None,
        "bounds_gltf": None,
        "bounds_gltf_used": None,
        "used_vertices": 0,
        "unused_vertices": 0,
        "mesh_blocks": 0,
        "exported_mesh_blocks": 0,
        "zero_vertex_mesh_blocks": 0,
    }


def write_conversion(rows):
    R.write_jsonl(R.CONVERSION, sorted(rows.values(), key=lambda row: row["identity"]))


def conversion_totals(rows):
    return {
        "ok": sum(1 for row in rows.values() if row.get("status") == "ok"),
        "empty": sum(1 for row in rows.values() if row.get("status") == "empty_skipped"),
        "unweighted": sum(int(row.get("unweighted_vertices", 0)) for row in rows.values()),
        "truncated": sum(int(row.get("influences_truncated_vertices", 0)) for row in rows.values()),
        "dropped": sum(int(row.get("influences_dropped", 0)) for row in rows.values()),
        "normalized": sum(int(row.get("weights_normalized_vertices", 0)) for row in rows.values()),
        "nonfinite_positions": sum(int(row.get("nonfinite_positions", 0)) for row in rows.values()),
        "nonfinite_normals": sum(int(row.get("nonfinite_normals", 0)) for row in rows.values()),
        "nonfinite_uvs": sum(int(row.get("nonfinite_uvs", 0)) for row in rows.values()),
        "blocked": sum(1 for row in rows.values() if row.get("blocked_reason")),
        "synthetic_roots": sum(1 for row in rows.values() if row.get("synthetic_root_added")),
    }


def mode_status():
    records = R.load_records()
    rows = R.load_conversion()
    imports = R.load_imports()
    conv_failures = len(R.read_jsonl(R.CONVERSION_FAILURES))
    import_failures = len(R.read_jsonl(R.IMPORT_FAILURES))
    log("MODEL_RECORDS: %d" % len(records))
    log("GLTF_CONVERTED: %d/%d" % (conversion_totals(rows)["ok"], EXPECTED_CONVERTED))
    log("EMPTY_RECORDS: %d" % conversion_totals(rows)["empty"])
    log("BLOCKED_RECORDS: %d" % conversion_totals(rows)["blocked"])
    log("SYNTHETIC_ROOTS_ADDED: %d" % conversion_totals(rows)["synthetic_roots"])
    log("IMPORTED: %d/%d" % (len(imports), EXPECTED_IMPORTED))
    log("CONVERSION_FAILURES_LOGGED: %d" % conv_failures)
    log("IMPORT_FAILURES_LOGGED: %d" % import_failures)
    return 0


def mode_analyze():
    """Recompute the source-structure facts behind the LXJ-464 blockers.

    No Content or conversion row is written; this is the reproducible command for the
    multi-root / duplicate-bone / zero-material / non-finite numbers in the task-card result.
    """
    if not require_inputs("ANALYSIS"):
        return 1
    records = R.load_records()
    conversion = R.load_conversion()
    root_counts = {}
    multi_root = []
    duplicate_names = []
    duplicate_sanitized = []
    bone_names_with_space = 0
    bone_names_with_plus = 0
    total_bones = 0
    renamed_bones_for_unique_names = 0
    repair_name_collisions = 0
    material_zero = []
    empty = []
    for record in records:
        identity = record["identity"]
        cls = R.model_class(record)
        if cls == "SKIP_EMPTY":
            empty.append(identity)
            continue
        if record.get("material_num") == 0:
            material_zero.append(identity)
        if cls != "SkeletalMesh":
            continue
        parsed = R.parse_mod(R.payload_path(record))
        bones = [obj for obj in parsed["objects"] if obj["marker"] == R.MOD_BONE_MARKER]
        indices = {bone["index"] for bone in bones}
        roots = [bone for bone in bones
                 if bone["parent"] == R.MOD_ROOT_PARENT or bone["parent"] not in indices]
        root_counts[len(roots)] = root_counts.get(len(roots), 0) + 1
        if len(roots) > 1:
            multi_root.append(identity)
        names = [bone["name"] for bone in bones]
        total_bones += len(names)
        if len(set(names)) != len(names):
            duplicate_names.append({
                "identity": identity,
                "bone_count": len(names),
                "duplicate_names": len(names) - len(set(names)),
            })
        sanitized = [R.sanitize_interchange_name(name, True) for name in names]
        if len(set(sanitized)) != len(sanitized):
            duplicate_sanitized.append(identity)
        if len(set(sanitized)) != len(sanitized):
            used = set(sanitized)
            seen = {}
            planned = []
            for name in names:
                base = R.sanitize_interchange_name(name, True)
                count = seen.get(base, 0) + 1
                seen[base] = count
                if count == 1:
                    planned.append(base)
                else:
                    candidate = "%s__dup%d" % (base, count)
                    while candidate in used:
                        count += 1
                        candidate = "%s__dup%d" % (base, count)
                    planned.append(candidate)
                    used.add(candidate)
                    renamed_bones_for_unique_names += 1
            if len(set(planned)) != len(planned):
                repair_name_collisions += 1
        bone_names_with_space += sum(1 for name in names if " " in name)
        bone_names_with_plus += sum(1 for name in names if "+" in name)
    totals = conversion_totals(conversion)
    analysis = {
        "source_records": len(records),
        "skinned_records": sum(root_counts.values()),
        "root_counts": {str(key): root_counts[key] for key in sorted(root_counts)},
        "multi_root_identities": sorted(multi_root),
        "duplicate_bone_name_records": sorted(duplicate_names, key=lambda row: row["identity"]),
        "duplicate_sanitized_bone_name_records": sorted(duplicate_sanitized),
        "bone_names_with_space": bone_names_with_space,
        "bone_names_with_plus": bone_names_with_plus,
        "total_bones": total_bones,
        "renamed_bones_for_unique_names": renamed_bones_for_unique_names,
        "repair_name_collisions": repair_name_collisions,
        "bones_total_with_synthetic_roots": total_bones + len(multi_root),
        "material_num_zero_identities": sorted(material_zero),
        "empty_identities": sorted(empty),
        "conversion": totals,
    }
    with open(os.path.join(R.LOCAL_ROOT, "analysis.json"), "w", encoding="utf-8",
              newline="\n") as handle:
        json.dump(analysis, handle, ensure_ascii=False, sort_keys=True, indent=1)
    log("SOURCE_RECORDS: %d" % len(records))
    log("SKINNED_RECORDS: %d" % analysis["skinned_records"])
    log("ROOT_COUNTS: %s" % " ".join("%d=%d" % (key, root_counts[key])
                                      for key in sorted(root_counts)))
    log("MULTI_ROOT_SKINNED_RECORDS: %d" % len(multi_root))
    log("DUPLICATE_BONE_NAME_RECORDS: %d" % len(duplicate_names))
    log("DUPLICATE_SANITIZED_BONE_NAME_RECORDS: %d" % len(duplicate_sanitized))
    log("BONE_NAMES_WITH_SPACE: %d" % bone_names_with_space)
    log("BONE_NAMES_WITH_PLUS: %d" % bone_names_with_plus)
    log("BONES_TOTAL: %d" % total_bones)
    log("BONES_RENAMED_FOR_UNIQUE_NAMES: %d" % renamed_bones_for_unique_names)
    log("REPAIR_NAME_COLLISIONS: %d" % repair_name_collisions)
    log("BONES_TOTAL_WITH_SYNTHETIC_ROOTS: %d" % (total_bones + len(multi_root)))
    log("MATERIAL_NUM_ZERO_RECORDS: %d" % len(material_zero))
    log("EMPTY_RECORDS: %d" % len(empty))
    log("INFLUENCES_TRUNCATED_VERTICES: %d" % totals["truncated"])
    log("NONFINITE_POSITIONS: %d" % totals["nonfinite_positions"])
    log("NONFINITE_NORMALS: %d" % totals["nonfinite_normals"])
    log("ANALYSIS: ok (Saved/ReplicaModels/analysis.json)")
    return 0


def require_inputs(label):
    if not R.inputs_pass():
        log("%s: BLOCKED (inputs not PASS; run verify-inputs first)" % label)
        return False
    return True


def mode_convert(limit):
    if not require_inputs("CONVERSION"):
        return 1
    R.ensure_dirs()
    records = R.load_records()
    rows = R.load_conversion()
    failures = {row["identity"]: row for row in R.read_jsonl(R.CONVERSION_FAILURES)}
    for record in records:
        if R.model_class(record) == "SKIP_EMPTY" and record["identity"] not in rows:
            rows[record["identity"]] = empty_row(record)
    pending = []
    for record in records:
        if R.model_class(record) == "SKIP_EMPTY":
            continue
        row = rows.get(record["identity"])
        gltf_path, bin_path = R.gltf_paths(record)
        if (row is None or row.get("status") != "ok"
                or not os.path.isfile(gltf_path) or not os.path.isfile(bin_path)):
            pending.append(record)
    chunk = pending if limit is None else pending[:limit]
    started = time.time()
    for index, record in enumerate(chunk, 1):
        try:
            row, _, _ = R.convert_record(record)
        except Exception as error:  # noqa: BLE001 - report the real failure, stop the batch
            failures[record["identity"]] = {
                "identity": record["identity"],
                "problem": "%s: %s" % (type(error).__name__, error),
            }
            R.write_jsonl(R.CONVERSION_FAILURES,
                          sorted(failures.values(), key=lambda item: item["identity"]))
            write_conversion(rows)
            log("  CONVERT_FAIL: %s (%s)" % (record["identity"], failures[record["identity"]]["problem"]))
            totals = conversion_totals(rows)
            log("RUN_CONVERTED: %d" % index)
            log("GLTF_CONVERTED: %d/%d" % (totals["ok"], EXPECTED_CONVERTED))
            log("GLTF_ROUNDTRIP_MISMATCH: %d" % len(failures))
            log("CONVERSION: FAIL (stopped at first mismatch)")
            return 1
        rows[record["identity"]] = row
        failures.pop(record["identity"], None)
        if index % 25 == 0 or index == len(chunk):
            log("  convert %d/%d (%.1fs)" % (index, len(chunk), time.time() - started))
    write_conversion(rows)
    R.write_jsonl(R.CONVERSION_FAILURES, sorted(failures.values(), key=lambda item: item["identity"]))
    totals = conversion_totals(rows)
    log("RUN_CONVERTED: %d" % len(chunk))
    log("GLTF_CONVERTED: %d/%d" % (totals["ok"], EXPECTED_CONVERTED))
    log("GLTF_ROUNDTRIP_MISMATCH: %d" % len(failures))
    if (totals["ok"] == EXPECTED_CONVERTED and totals["empty"] == 1
            and totals["blocked"] == EXPECTED_BLOCKED and not failures):
        log("CONVERSION: PASS")
        log("BLOCKED_RECORDS: %d" % totals["blocked"])
        log("SYNTHETIC_ROOTS_ADDED: %d" % totals["synthetic_roots"])
        log("UNWEIGHTED_VERTICES: %d" % totals["unweighted"])
        log("INFLUENCES_TRUNCATED_VERTICES: %d" % totals["truncated"])
        log("INFLUENCES_DROPPED: %d" % totals["dropped"])
        log("WEIGHTS_NORMALIZED_VERTICES: %d" % totals["normalized"])
        log("NONFINITE_POSITIONS: %d" % totals["nonfinite_positions"])
        log("NONFINITE_NORMALS: %d" % totals["nonfinite_normals"])
        log("NONFINITE_UVS: %d" % totals["nonfinite_uvs"])
    elif not failures:
        log("CONVERSION: PENDING (%d remaining)" % (EXPECTED_CONVERTED - totals["ok"]))
    else:
        log("CONVERSION: FAIL")
    return 0


# ---------------------------------------------------------------------------- Interchange import

def make_override():
    """Official UInterchangePipelineStackOverride with material import off and no sub-folders.

    A new UInterchangeGenericAssetsPipeline has scene_name_sub_folder=False and
    asset_type_sub_folders=False by default; the engine's DefaultGLTFAssetsPipeline asset sets both
    True, which would nest the asset under /<Name>/SkeletalMeshes.  recompute_normals is turned off
    so the converted and repaired normals are preserved (DefaultGLTFAssetsPipeline also has it off).
    The transient pipeline is returned so the caller keeps it alive while Interchange resolves the
    soft object path in the override.
    """
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    pipeline.set_editor_property("pipeline_display_name", "LXJ464 no materials")
    pipeline.set_editor_property("use_source_name_for_asset", True)
    pipeline.set_editor_property("asset_name", "")
    pipeline.set_editor_property("scene_name_sub_folder", False)
    pipeline.set_editor_property("asset_type_sub_folders", False)
    material_pipeline = pipeline.get_editor_property("material_pipeline")
    material_pipeline.set_editor_property("import_materials", False)
    common = pipeline.get_editor_property("common_meshes_properties")
    common.set_editor_property("recompute_normals", False)
    override = unreal.InterchangePipelineStackOverride()
    override.add_pipeline(pipeline)
    return override, pipeline


def registry_assets():
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    found = {}
    for entry in registry.get_assets_by_path(R.ASSET_ROOT, recursive=True):
        found[str(entry.package_name)] = str(entry.asset_class_path.asset_name)
    return found


def material_assets_under_root():
    result = []
    for package, klass in registry_assets().items():
        if klass in ("Material", "MaterialInstanceConstant", "MaterialInstanceDynamic"):
            result.append("%s [%s]" % (package, klass))
    result.sort()
    return result


def import_batch(entries, override):
    """entries: [(mapping_row, conversion_row)]. Returns (imported_rows, failures)."""
    tasks = []
    for mapping, conversion in entries:
        folder, name = mapping["object_path"].rsplit("/", 1)
        gltf_path = os.path.join(R.LOCAL_ROOT, conversion["gltf"].replace("/", os.sep))
        task = unreal.AssetImportTask()
        task.filename = gltf_path
        task.destination_path = folder
        task.destination_name = name
        task.automated = True
        task.save = True
        task.replace_existing = False
        task.replace_existing_settings = False
        task.set_editor_property("options", override)
        tasks.append(task)
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    except Exception as error:  # noqa: BLE001 - record the whole batch failure
        return [], [{"identity": entry[0]["identity"],
                     "problem": "import_asset_tasks: %s: %s" % (type(error).__name__, error)}
                    for entry in entries]
    imported = []
    failures = []
    for (mapping, conversion), task in zip(entries, tasks):
        identity = mapping["identity"]
        expected = mapping["object_path"]
        paths = [normalize_object_path(path) for path in task.imported_object_paths]
        mesh = unreal.load_asset(expected)
        if mesh is None:
            failures.append({"identity": identity, "problem": "load_asset None",
                             "expected": expected, "imported_object_paths": paths})
            continue
        want = unreal.SkeletalMesh if mapping["model_class"] == "SkeletalMesh" else unreal.StaticMesh
        if not isinstance(mesh, want):
            failures.append({"identity": identity, "problem": "class %s" % mesh.get_class().get_name(),
                             "expected": expected, "imported_object_paths": paths})
            continue
        if expected not in paths:
            failures.append({"identity": identity, "problem": "expected path not in imported_object_paths",
                             "expected": expected, "imported_object_paths": paths})
            continue
        row = {
            "identity": identity,
            "object_path": expected,
            "model_class": mapping["model_class"],
            "imported_class": mesh.get_class().get_name(),
            "imported_object_paths": paths,
            "gltf": conversion["gltf"],
            "gltf_sha256": conversion["gltf_sha256"],
            "source_sha256": mapping["source_sha256"],
        }
        if mapping["model_class"] == "SkeletalMesh":
            skeleton = mesh.get_editor_property("skeleton")
            physics = mesh.get_editor_property("physics_asset")
            row["skeleton_path"] = normalize_object_path(skeleton.get_path_name()) if skeleton else None
            row["physics_path"] = normalize_object_path(physics.get_path_name()) if physics else None
        imported.append(row)
    return imported, failures


def import_entries(entries, override):
    imported, failures = import_batch(entries, override)
    imports = R.load_imports()
    failure_rows = {row["identity"]: row for row in R.read_jsonl(R.IMPORT_FAILURES)}
    for row in imported:
        R.append_jsonl(R.IMPORTS, row)
        imports[row["identity"]] = row
        failure_rows.pop(row["identity"], None)
    for row in failures:
        failure_rows[row["identity"]] = row
        log("  IMPORT_FAIL: %s (%s)" % (row["identity"], row["problem"]))
    R.write_jsonl(R.IMPORT_FAILURES, sorted(failure_rows.values(), key=lambda item: item["identity"]))
    return imported, failures


def ensure_mapping():
    if not os.path.exists(R.ASSETS):
        return R.mode_names()
    return 0


def verify_imported(mapping_row, conversion_row):
    try:
        sys.modules.pop("replica_model_verify", None)
        import replica_model_verify as V  # noqa: E402 - editor-only readback helper
        return V.verify_identity(mapping_row, conversion_row)
    except Exception as error:  # noqa: BLE001
        return ["verify exception: %s: %s" % (type(error).__name__, error)], {}


def mode_pilot():
    if not require_inputs("PILOT"):
        return 1
    if unreal is None:
        log("PILOT: FAIL (needs the editor)")
        return 1
    R.ensure_dirs()
    if ensure_mapping() != 0:
        return 1
    records = {record["identity"]: record for record in R.load_records()}
    rows = R.load_conversion()
    failures = {row["identity"]: row for row in R.read_jsonl(R.CONVERSION_FAILURES)}
    missing = [identity for identity in PILOT_IDENTITIES if identity not in records]
    if missing:
        log("PILOT: FAIL (missing identities: %s)" % missing)
        return 1
    for identity in PILOT_IDENTITIES:
        record = records[identity]
        row = rows.get(identity)
        gltf_path, bin_path = R.gltf_paths(record)
        if (row is None or row.get("status") != "ok"
                or not os.path.isfile(gltf_path) or not os.path.isfile(bin_path)):
            try:
                row, _, _ = R.convert_record(record)
            except Exception as error:  # noqa: BLE001
                failures[identity] = {"identity": identity,
                                      "problem": "%s: %s" % (type(error).__name__, error)}
                R.write_jsonl(R.CONVERSION_FAILURES,
                              sorted(failures.values(), key=lambda item: item["identity"]))
                write_conversion(rows)
                log("PILOT FAIL convert %s (%s)" % (identity, failures[identity]["problem"]))
                log("PILOT: FAIL")
                return 1
            rows[identity] = row
            failures.pop(identity, None)
            write_conversion(rows)
            R.write_jsonl(R.CONVERSION_FAILURES,
                          sorted(failures.values(), key=lambda item: item["identity"]))
    mapping = R.load_assets_mapping()
    imports = R.load_imports()
    registry = registry_assets()
    override, pipeline = make_override()
    failures_count = 0
    passed = 0
    pilot_rows = []
    blocked_identities = [identity for identity, mapping_row in mapping.items()
                          if mapping_row.get("model_class") == "BLOCKED"]
    blocked_imported = [identity for identity in blocked_identities if identity in imports]
    if blocked_imported:
        failures_count += 1
        log("PILOT FAIL blocked records present in import ledger: %s" % blocked_imported[:5])
    for identity in PILOT_IDENTITIES:
        mapping_row = mapping.get(identity)
        conversion_row = rows.get(identity)
        if not mapping_row or not conversion_row:
            log("PILOT FAIL missing ledger for %s" % identity)
            failures_count += 1
            pilot_rows.append({"identity": identity, "problems": ["missing_ledger"]})
            continue
        if mapping_row.get("model_class") not in ("SkeletalMesh", "StaticMesh"):
            failures_count += 1
            log("PILOT FAIL %s is not importable (%s)" % (identity, mapping_row.get("model_class")))
            pilot_rows.append({"identity": identity, "problems": ["not_importable"]})
            continue
        expected = mapping_row["object_path"]
        if identity not in imports or expected not in registry:
            imported, errors = import_entries([(mapping_row, conversion_row)], override)
            if errors or not imported:
                failures_count += 1
                log("PILOT FAIL import %s (%s)" % (identity, errors or "no import row"))
                pilot_rows.append({"identity": identity, "problems": ["import"],
                                   "errors": errors})
                continue
            registry = registry_assets()
        problems, detail = verify_imported(mapping_row, conversion_row)
        if problems:
            failures_count += 1
            log("PILOT FAIL %s: %s" % (identity, "; ".join(problems)))
            log("PILOT_DETAIL %s: %s" % (identity, json.dumps(detail, ensure_ascii=True, default=str)))
            pilot_rows.append({"identity": identity, "problems": problems, "detail": detail})
        else:
            passed += 1
            log("PILOT OK %s -> %s" % (identity, expected))
            pilot_rows.append({"identity": identity, "problems": []})
    with open(os.path.join(R.LOCAL_ROOT, "pilot.json"), "w", encoding="utf-8", newline="\n") as handle:
        json.dump({"identities": PILOT_IDENTITIES, "passed": passed,
                   "failed": failures_count, "rows": pilot_rows},
                  handle, ensure_ascii=False, sort_keys=True, indent=1, default=str)
    log("PILOT_BLOCKED_RECORDS: %d   PILOT_BLOCKED_IMPORTED: %d"
        % (len(blocked_identities), len(blocked_imported)))
    log("PILOT: %d/12 passed, %d failed" % (passed, failures_count))
    log("PILOT: %s" % ("PASS" if failures_count == 0 else "FAIL"))
    return 0 if failures_count == 0 else 1


def mode_import(limit):
    if not require_inputs("IMPORT"):
        return 1
    if unreal is None:
        log("IMPORT: FAIL (needs the editor)")
        return 1
    rows = R.load_conversion()
    failures = {row["identity"]: row for row in R.read_jsonl(R.CONVERSION_FAILURES)}
    totals = conversion_totals(rows)
    if (totals["ok"] != EXPECTED_CONVERTED or totals["empty"] != 1
            or totals["blocked"] != EXPECTED_BLOCKED or failures):
        log("IMPORT: BLOCKED (converted %d/%d, empty %d, blocked %d, failures %d)"
            % (totals["ok"], EXPECTED_CONVERTED, totals["empty"], totals["blocked"], len(failures)))
        return 1
    if ensure_mapping() != 0:
        return 1
    mapping = R.load_assets_mapping()
    imports = R.load_imports()
    registry = registry_assets()
    import_failures = {row["identity"]: row for row in R.read_jsonl(R.IMPORT_FAILURES)}
    pending = []
    collisions = []
    blocked_skipped = 0
    for identity, mapping_row in mapping.items():
        conversion_row = rows.get(identity)
        if not conversion_row or conversion_row.get("status") != "ok":
            continue
        if (mapping_row.get("model_class") == "BLOCKED"
                or mapping_row.get("blocked_reason")
                or conversion_row.get("blocked_reason")):
            blocked_skipped += 1
            continue
        if mapping_row.get("object_path") is None:
            continue
        expected = mapping_row["object_path"]
        if expected in registry:
            if identity in imports:
                continue
            collisions.append((identity, expected, "existing asset without import ledger"))
            continue
        if identity not in imports:
            aux = ["%s_Skeleton" % expected, "%s_PhysicsAsset" % expected] \
                if mapping_row["model_class"] == "SkeletalMesh" else []
            for path in aux:
                if path in registry:
                    collisions.append((identity, path, "existing auxiliary asset without import ledger"))
                    break
        pending.append((mapping_row, conversion_row))
    if collisions:
        for identity, path, problem in collisions[:10]:
            import_failures[identity] = {"identity": identity, "problem": problem, "object_path": path}
            log("  IMPORT_COLLISION: %s (%s)" % (path, problem))
        R.write_jsonl(R.IMPORT_FAILURES,
                      sorted(import_failures.values(), key=lambda item: item["identity"]))
        log("IMPORT: FAIL (collision existing asset)")
        return 1
    chunk = pending if limit is None else pending[:limit]
    if not chunk and pending and limit == 0:
        chunk = []
    override, pipeline = make_override()
    started = time.time()
    imported, errors = import_entries(chunk, override) if chunk else ([], [])
    materials = material_assets_under_root()
    total_imports = len(R.load_imports())
    failure_count = len(R.read_jsonl(R.IMPORT_FAILURES))
    log("RUN_IMPORTED: %d" % len(imported))
    log("SKIPPED_EXISTING: %d" % (len(imports) if imports else 0))
    log("BLOCKED_RECORDS_SKIPPED: %d" % blocked_skipped)
    log("IMPORTED: %d/%d" % (total_imports, EXPECTED_IMPORTED))
    log("IMPORT_FAILED: %d" % failure_count)
    log("MATERIAL_ASSETS_CREATED: %d" % len(materials))
    for item in materials[:5]:
        log("  MATERIAL_ASSET: %s" % item)
    if total_imports == EXPECTED_IMPORTED and failure_count == 0 and not materials:
        log("IMPORT: PASS")
    elif errors or failure_count or materials:
        log("IMPORT: FAIL")
    else:
        log("IMPORT: PENDING (%d remaining)" % (EXPECTED_IMPORTED - total_imports))
    if imported and (time.time() - started) > 0:
        log("IMPORT_SECONDS: %.1f" % (time.time() - started))
    return 0 if (not errors and failure_count == 0 and not materials) else 1


def mode_rollback(yes):
    if not yes and not R.command_yes():
        log("ROLLBACK: refused (set yes=true in command.json)")
        return 1
    deleted = False
    if unreal is not None and unreal.EditorAssetLibrary.does_directory_exist(R.ASSET_ROOT):
        deleted = unreal.EditorAssetLibrary.delete_directory(R.ASSET_ROOT)
    root = R.LOCAL_ROOT
    if os.path.isdir(root):
        for folder, dirs, names in os.walk(root, topdown=False):
            for name in names:
                os.remove(os.path.join(folder, name))
            for name in dirs:
                os.rmdir(os.path.join(folder, name))
        os.rmdir(root)
    remaining = registry_assets() if unreal is not None else {}
    log("ROLLBACK: assets_deleted=%s local_removed=%s registry_remaining=%d"
        % (deleted, not os.path.isdir(root), len(remaining)))
    return 0


def cli():
    args = sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else []
    mode = None
    limit = None
    yes = False
    index = 0
    while index < len(args):
        token = args[index]
        if token == "--limit" and index + 1 < len(args):
            limit = int(args[index + 1])
            index += 2
            continue
        if token == "--yes":
            yes = True
        elif token.startswith("--"):
            mode = token[2:]
        index += 1
    command_mode, command_limit = R.read_command(mode)
    if mode is None:
        mode = command_mode
    if limit is None:
        limit = command_limit
    return mode, limit, yes


def main():
    mode, limit, yes = cli()
    if mode == "status":
        return mode_status()
    if mode == "verify-inputs":
        return R.verify_inputs()
    if mode == "names":
        return R.mode_names()
    if mode == "convert":
        return mode_convert(limit if limit is not None else 300)
    if mode == "analyze":
        return mode_analyze()
    if mode == "pilot":
        return mode_pilot()
    if mode == "import":
        return mode_import(limit if limit is not None else 250)
    if mode == "rollback":
        return mode_rollback(yes)
    log("UNKNOWN MODE: %r (see the module docstring)" % mode)
    return 1


if __name__ in ("__main__", "__mcp__"):
    _exit_code = main()
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
