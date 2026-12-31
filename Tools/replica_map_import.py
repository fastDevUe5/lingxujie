"""LXJ-466/LXJ-758: import the map glTF buckets + terrain with the official Interchange path.

Map 17 (Lanzhou) is the default; map 19 (Yumen, LXJ-758) is selected with `--map 19` (plain
Python) or env LXJ_REPLICA_MAP=19 (editor/commandlet).  The selected map's data side lives in
Saved/ReplicaMap/<map>/ and its import ledgers in Saved/ReplicaMapImport/<map>/.  The docs
below name map 17; the same modes apply to the selected map.

Plain Python:
    py Tools/replica_map_import.py --verify-inputs [--map 19]
        freeze the data side (ledger hash, inputs, outputs, counts) and write
        Saved/ReplicaMapImport/<map>/import_plan.json (106 assets for 17, 29 for 19).

Inside the editor (pilot) or the official pythonscript commandlet (full import / level):
    command.json in Saved/ReplicaMapImport/17/ selects the mode:
        {"mode":"pilot"}                    import + verify the 12 pilot glTFs (<=12, editor)
        {"mode":"import","limit":60}        import the next <=60 missing assets (commandlet)
        {"mode":"reimport","limit":12}      LXJ-468: re-import assets whose glTF hash changed
        {"mode":"level"}                    build + save /Game/Maps/L_ReplicaMap17
        {"mode":"rollback","yes":true}      delete the new asset root + level + local ledgers

The editor is closed for the full import: saving assets in the GUI editor generates package
thumbnails and crashed the GPU at 164 assets in LXJ-464.  The commandlet skips thumbnails.
"""
import json
import os
import sys
import time

try:
    import unreal
except ImportError:
    unreal = None

_TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools") if unreal is not None else (
    os.path.dirname(os.path.abspath(__file__)))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
sys.modules.pop("replica_map_verify", None)
import replica_map_verify as V  # noqa: E402

IMPORTS = os.path.join(V.LOCAL_ROOT, "imports.jsonl")
IMPORT_FAILURES = os.path.join(V.LOCAL_ROOT, "import_failures.jsonl")
PILOT = os.path.join(V.LOCAL_ROOT, "pilot.json")
OVERRIDE = os.path.join(V.LOCAL_ROOT, "override.json")
IMPORT_LIMIT_DEFAULT = 60


def _local(name):
    """Ledger path under the selected map's Saved/ReplicaMapImport/<map>/ (V.LOCAL_ROOT)."""
    return os.path.join(V.LOCAL_ROOT, name)


def _requested_map():
    args = sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else []
    for index, token in enumerate(args):
        if token == "--map" and index + 1 < len(args):
            return args[index + 1]
        if token.startswith("--map="):
            return token.split("=", 1)[1]
    return os.environ.get("LXJ_REPLICA_MAP") or V.MAP_ID


def log(message):
    print(message, flush=True)


def load_imports():
    rows = {}
    for row in V.read_jsonl(_local("imports.jsonl")):
        rows[row["asset"]] = row
    return rows


def load_failures():
    return {row["asset"]: row for row in V.read_jsonl(_local("import_failures.jsonl"))}


def save_imports(rows):
    V.write_jsonl(_local("imports.jsonl"), [rows[key] for key in sorted(rows)])


def save_failures(rows):
    V.write_jsonl(_local("import_failures.jsonl"), [rows[key] for key in sorted(rows)])


def make_override():
    """Official UInterchangePipelineStackOverride for glTF static meshes.

    The glTF importer multiplies metres by 100 (InterchangeGltfPrivate.h:24); the LXJ-465
    data side now writes metres.  Materials stay off, normals are not recomputed, Nanite and
    automatic collision are off (this card adds neither; STM collision has not been exported).
    """
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    pipeline.set_editor_property("pipeline_display_name", "LXJ466 map no materials")
    pipeline.set_editor_property("use_source_name_for_asset", True)
    pipeline.set_editor_property("asset_name", "")
    pipeline.set_editor_property("scene_name_sub_folder", False)
    pipeline.set_editor_property("asset_type_sub_folders", False)
    material_pipeline = pipeline.get_editor_property("material_pipeline")
    material_pipeline.set_editor_property("import_materials", False)
    common = pipeline.get_editor_property("common_meshes_properties")
    common.set_editor_property("recompute_normals", False)
    mesh_pipeline = pipeline.get_editor_property("mesh_pipeline")
    mesh_pipeline.set_editor_property("build_nanite", False)
    mesh_pipeline.set_editor_property("collision", False)
    override = unreal.InterchangePipelineStackOverride()
    override.add_pipeline(pipeline)
    V.write_json(_local("override.json"), {
        "use_source_name_for_asset": True,
        "scene_name_sub_folder": False,
        "asset_type_sub_folders": False,
        "material_pipeline.import_materials": False,
        "common_meshes_properties.recompute_normals": False,
        "mesh_pipeline.build_nanite": False,
        "mesh_pipeline.collision": False,
        "source": "Tools/replica_map_import.py make_override",
    })
    return override, pipeline


def import_batch(entries, override, replace_existing=False):
    """entries: expected asset rows. Returns (imported_rows, failure_rows)."""
    tasks = []
    for entry in entries:
        task = unreal.AssetImportTask()
        task.filename = V.data_path(entry["gltf"])
        task.destination_path = V.ASSET_ROOT
        task.destination_name = entry["name"]
        task.automated = True
        task.save = True
        task.replace_existing = bool(replace_existing)
        task.replace_existing_settings = False
        task.set_editor_property("options", override)
        tasks.append(task)
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    except Exception as error:  # noqa: BLE001 - record the whole batch failure
        message = "import_asset_tasks: %s: %s" % (type(error).__name__, error)
        return [], [{"asset": entry["asset"], "problem": message} for entry in entries]
    imported = []
    failures = []
    for entry, task in zip(entries, tasks):
        expected = entry["asset"]
        paths = [V.normalize_object_path(path) for path in task.imported_object_paths]
        mesh = unreal.load_asset(expected)
        problem = None
        if mesh is None:
            problem = "load_asset None"
        elif not isinstance(mesh, unreal.StaticMesh):
            problem = "class %s" % mesh.get_class().get_name()
        elif expected not in paths:
            problem = "expected path not in imported_object_paths"
        if problem:
            failures.append({"asset": expected, "kind": entry["kind"], "gltf": entry["gltf"],
                             "problem": problem, "imported_object_paths": paths})
            continue
        imported.append({
            "asset": expected, "kind": entry["kind"], "name": entry["name"],
            "gltf": entry["gltf"], "gltf_sha256": entry["gltf_sha256"],
            "imported_class": mesh.get_class().get_name(),
            "imported_object_paths": paths,
        })
    return imported, failures


def record_run(imported, failures):
    imports = load_imports()
    failure_rows = load_failures()
    for row in imported:
        imports[row["asset"]] = row
        failure_rows.pop(row["asset"], None)
    for row in failures:
        failure_rows[row["asset"]] = row
        log("  IMPORT_FAIL %s (%s)" % (row["asset"], row.get("problem")))
    save_imports(imports)
    save_failures(failure_rows)
    return imports, failure_rows


def mode_pilot():
    if unreal is None:
        log("PILOT: FAIL (needs the editor)")
        return 1
    code, ledger, entries, _info = V.prepare_data_side(write_plan=True)
    if code != 0:
        log("PILOT: FAIL (data side)")
        return 1
    by_gltf = {entry["gltf"]: entry for entry in entries}
    pilot = [by_gltf[gltf] for gltf in V.PILOT_GLTFS]
    expected_assets = {entry["asset"] for entry in entries}
    registry = V.registry_assets()
    unexpected = sorted(set(registry) - expected_assets)
    if unexpected:
        log("PILOT: FAIL (assets under %s that are not part of this map: %s)"
            % (V.ASSET_ROOT, unexpected[:5]))
        return 1
    imports = load_imports()
    pending = [entry for entry in pilot if entry["asset"] not in registry]
    stale = sorted(row["asset"] for row in imports.values()
                   if row["asset"] not in registry)
    if stale:
        log("PILOT: FAIL (import ledger rows without an asset: %s)" % stale[:5])
        return 1
    imported = []
    failures = []
    if pending:
        override, _keep = make_override()
        imported, failures = import_batch(pending, override)
        record_run(imported, failures)
    registry = V.registry_assets()
    passed = 0
    failed = 0
    stm_passed = 0
    stm_total = 0
    terrain_passed = 0
    rows = []
    for entry in pilot:
        if entry["kind"] == "stm":
            stm_total += 1
        if entry["asset"] not in registry and unreal.load_asset(entry["asset"]) is None:
            failed += 1
            rows.append({"asset": entry["asset"], "problems": ["missing"]})
            log("PILOT FAIL %s: missing after import" % entry["asset"])
            continue
        gltf = V.read_gltf(entry["gltf"])
        expectations = V.gltf_expectations(gltf, entry)
        problems, detail = V.verify_asset(entry, gltf, expectations)
        if problems:
            failed += 1
            log("PILOT FAIL %s: %s" % (entry["asset"], sorted(problems)))
            log("PILOT_DETAIL %s: %s" % (entry["asset"],
                                         json.dumps(detail, default=str)[:1500]))
            rows.append({"asset": entry["asset"], "problems": sorted(problems),
                         "detail": detail})
        else:
            passed += 1
            if entry["kind"] == "stm":
                stm_passed += 1
            else:
                terrain_passed += 1
            rows.append({"asset": entry["asset"], "problems": []})
            log("PILOT OK %s" % entry["asset"])
    contract = {
        "position_ue": "(gltf.x, gltf.z, gltf.y) * 100 (cm)",
        "vertex_id_order": "same as glTF POSITION index",
        "triangle_corner_order": "same as glTF index order (measured; no reversal)",
        "uv": "glTF UV unchanged (no V flip)",
        "material_slots": "UE::Interchange::SanitizeName(glTF material name)",
        "terrain_slots": "empty or ['-1']",
        "terrain_uv0": "zero-filled",
    }
    V.write_json(_local("pilot.json"), {
        "assets": [entry["asset"] for entry in pilot],
        "imported_this_run": len(imported),
        "passed": passed, "failed": failed, "rows": rows, "contract": contract,
    })
    log("PILOT_ASSETS: 12 (STM=%d TERRAIN=1)" % stm_total)
    log("PILOT_IMPORTED: %d" % len(imported))
    log("PILOT_STM: %d/%d passed (position/vertex/triangle/uv/winding/bounds/slots/color)"
        % (stm_passed, stm_total))
    log("PILOT_TERRAIN: %s" % ("PASS" if terrain_passed == 1 else "FAIL"))
    log("PILOT_CONTRACT: position=(x,z,y)*100; vertex_order=source; "
        "triangle_order=source; uv=source; slots=SanitizeName(material_name)")
    log("PILOT: %d/12 passed, %d failed" % (passed, failed))
    log("PILOT: %s" % ("PASS" if failed == 0 and passed == 12 else "FAIL"))
    return 0 if failed == 0 and passed == 12 else 1


def mode_import(limit):
    if unreal is None:
        log("IMPORT: FAIL (needs the editor/commandlet)")
        return 1
    code, ledger, entries, _info = V.prepare_data_side(write_plan=True)
    if code != 0:
        log("IMPORT: FAIL (data side)")
        return 1
    limit = IMPORT_LIMIT_DEFAULT if limit is None else int(limit)
    if limit <= 0:
        log("IMPORT: FAIL (limit must be > 0)")
        return 1
    expected = {entry["asset"]: entry for entry in entries}
    registry = V.registry_assets()
    unexpected = sorted(set(registry) - set(expected))
    if unexpected:
        log("IMPORT: FAIL (assets under %s that are not part of this map: %s)"
            % (V.ASSET_ROOT, unexpected[:5]))
        return 1
    imports = load_imports()
    failure_rows = load_failures()
    untracked = sorted(asset for asset in registry
                       if asset in expected and asset not in imports)
    if untracked:
        for asset in untracked[:10]:
            failure_rows[asset] = {"asset": asset, "problem": "existing asset without import ledger"}
        save_failures(failure_rows)
        log("IMPORT: FAIL (existing assets without import ledger: %s)" % untracked[:5])
        return 1
    stale = sorted(asset for asset in imports if asset not in registry)
    if stale:
        for asset in stale[:10]:
            failure_rows[asset] = {"asset": asset, "problem": "import ledger row without asset"}
        save_failures(failure_rows)
        log("IMPORT: FAIL (import ledger rows without an asset: %s)" % stale[:5])
        return 1
    pending = [entry for entry in entries if entry["asset"] not in registry]
    skipped_existing = len([asset for asset in expected if asset in registry])
    chunk = pending[:limit]
    override, _keep = make_override()
    started = time.time()
    imported, failures = import_batch(chunk, override) if chunk else ([], [])
    imports, failure_rows = record_run(imported, failures)
    registry = V.registry_assets()
    materials = V.material_assets_under_root(registry)
    imported_total = len([asset for asset in expected if asset in imports])
    failure_count = len(failure_rows)
    clean = failure_count == 0 and not materials
    log("RUN_IMPORTED: %d" % len(imported))
    log("SKIPPED_EXISTING: %d" % skipped_existing)
    log("IMPORTED: %d/%d" % (imported_total, len(expected)))
    log("IMPORT_FAILED: %d" % failure_count)
    log("MATERIAL_ASSETS_CREATED: %d" % len(materials))
    for item in materials[:5]:
        log("  MATERIAL_ASSET: %s" % item)
    if imported_total == len(expected) and clean:
        log("IMPORT: PASS")
    elif clean:
        remaining = len(expected) - imported_total
        log("IMPORT: PENDING (%d remaining)" % remaining)
    else:
        log("IMPORT: FAIL")
    if imported and (time.time() - started) > 0:
        log("IMPORT_SECONDS: %.1f" % (time.time() - started))
    return 0 if clean else 1


def mode_reimport(limit):
    """LXJ-468: re-import only the assets whose glTF source changed since the import ledger.

    The winding fix changes the triangle index order of the 105 STM buckets (terrain is
    unchanged), so only those rows have a different gltf_sha256.  Each re-imported asset is
    read back with the same verify_asset contract as the original import; the plain commandlet
    path is used because saving >12 assets in the GUI editor generates thumbnails and crashed
    at 164 assets in LXJ-464.
    """
    if unreal is None:
        log("REIMPORT: FAIL (needs the editor/commandlet)")
        return 1
    code, _ledger, entries, _info = V.prepare_data_side(write_plan=True)
    if code != 0:
        log("REIMPORT: FAIL (data side)")
        return 1
    limit = IMPORT_LIMIT_DEFAULT if limit is None else int(limit)
    if limit <= 0:
        log("REIMPORT: FAIL (limit must be > 0)")
        return 1
    expected = {entry["asset"]: entry for entry in entries}
    registry = V.registry_assets()
    unexpected = sorted(set(registry) - set(expected))
    if unexpected:
        log("REIMPORT: FAIL (assets under %s that are not part of this map: %s)"
            % (V.ASSET_ROOT, unexpected[:5]))
        return 1
    imports = load_imports()
    failure_rows = load_failures()
    pending = []
    for entry in entries:
        row = imports.get(entry["asset"])
        if entry["asset"] not in registry:
            pending.append(entry)
        elif row is None or row.get("gltf_sha256") != entry["gltf_sha256"]:
            pending.append(entry)
    pending_before = len(pending)
    chunk = pending[:limit]
    override, _keep = make_override()
    started = time.time()
    imported, failures = import_batch(chunk, override, replace_existing=True) if chunk else ([], [])
    imports, failure_rows = record_run(imported, failures)
    passed = 0
    failed = 0
    for row in imported:
        entry = expected[row["asset"]]
        gltf = V.read_gltf(entry["gltf"])
        expectations = V.gltf_expectations(gltf, entry)
        problems, detail = V.verify_asset(entry, gltf, expectations, editor_api=False)
        if problems:
            failed += 1
            failure_rows[row["asset"]] = {
                "asset": row["asset"], "problem": "reimport verify: %s" % sorted(problems),
                "detail": detail,
            }
            imports.pop(row["asset"], None)
            log("REIMPORT FAIL %s: %s" % (row["asset"], sorted(problems)))
        else:
            passed += 1
    save_imports(imports)
    save_failures(failure_rows)
    done = sum(1 for entry in entries
               if imports.get(entry["asset"], {}).get("gltf_sha256") == entry["gltf_sha256"])
    remaining = len(entries) - done
    log("REIMPORT_PENDING_BEFORE: %d" % pending_before)
    log("REIMPORT_RUN: %d" % len(imported))
    log("REIMPORT_OK: %d   REIMPORT_FAIL: %d" % (passed, failed))
    log("REIMPORT_DONE: %d/%d" % (done, len(entries)))
    log("REIMPORT_PENDING: %d" % remaining)
    log("REIMPORT_SECONDS: %.1f" % (time.time() - started))
    verify_ok = failed == 0 and len(failures) == 0 and len(failure_rows) == 0
    log("REIMPORT_VERIFY: %s" % ("PASS" if verify_ok else "FAIL"))
    if verify_ok and remaining == 0:
        log("REIMPORT: PASS")
        return 0
    if verify_ok:
        log("REIMPORT: PENDING (%d remaining)" % remaining)
        return 0
    log("REIMPORT: FAIL")
    return 1


def _safe_set(obj, name, value):
    try:
        obj.set_editor_property(name, value)
        return True
    except Exception as error:  # noqa: BLE001 - record the engine's refusal, do not hide it
        log("  LEVEL_PROPERTY_SKIP %s=%r (%s: %s)"
            % (name, value, type(error).__name__, error))
        return False


def _spawn(cls, location, rotation=(0.0, 0.0, 0.0), label=None):
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actor = actors.spawn_actor_from_class(
        cls, unreal.Vector(location[0], location[1], location[2]),
        unreal.Rotator(roll=rotation[0], pitch=rotation[1], yaw=rotation[2]))
    if actor is not None and label:
        actor.set_actor_label(label)
    return actor


def _build_scaffold():
    """Three placeholder day-light actors from the proven build_level.py recipe."""
    sun = _spawn(unreal.DirectionalLight, (0.0, 0.0, 1200.0),
                 rotation=(0.0, -42.0, 35.0), label="Sun")
    if sun is not None:
        component = sun.get_component_by_class(unreal.DirectionalLightComponent)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        _safe_set(component, "intensity", 7.5)
        _safe_set(component, "light_color", unreal.Color(r=255, g=243, b=230, a=255))
        _safe_set(component, "atmosphere_sun_light", True)
        _safe_set(component, "light_source_angle", 1.4)
        _safe_set(component, "cast_shadows", True)
        _safe_set(component, "cast_volumetric_shadow", True)
    sky = _spawn(unreal.SkyLight, (0.0, 0.0, 400.0), label="SkyLight")
    if sky is not None:
        component = sky.get_component_by_class(unreal.SkyLightComponent)
        component.set_mobility(unreal.ComponentMobility.MOVABLE)
        _safe_set(component, "real_time_capture", True)
        _safe_set(component, "intensity", 1.25)
        _safe_set(component, "light_color", unreal.Color(r=165, g=190, b=235, a=255))
    _spawn(unreal.SkyAtmosphere, (0.0, 0.0, 0.0), label="SkyAtmosphere")


def mode_level():
    if unreal is None:
        log("LEVEL: FAIL (needs the editor/commandlet)")
        return 1
    code, ledger, entries, _info = V.prepare_data_side(write_plan=False)
    if code != 0:
        log("LEVEL: FAIL (data side)")
        return 1
    expected = {entry["asset"]: entry for entry in entries}
    registry = V.registry_assets()
    missing = sorted(asset for asset in expected if registry.get(asset) != "StaticMesh")
    if missing:
        log("LEVEL: FAIL (missing static meshes: %s)" % missing[:5])
        return 1
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    assets_lib = unreal.EditorAssetLibrary
    if assets_lib.does_asset_exist(V.LEVEL_PATH):
        loaded = levels.load_level(V.LEVEL_PATH)
        if not loaded:
            log("LEVEL: FAIL (load_level %s -> False)" % V.LEVEL_PATH)
            return 1
        cleared = 0
        for actor in list(actors.get_all_level_actors()):
            if actors.destroy_actor(actor):
                cleared += 1
        log("LEVEL_CLEARED_ACTORS: %d" % cleared)
    else:
        created = levels.new_level(V.LEVEL_PATH)
        log("LEVEL_NEW: %s" % created)
        if not created:
            log("LEVEL: FAIL (new_level %s -> False)" % V.LEVEL_PATH)
            return 1
    spawned = 0
    for entry in sorted(entries, key=lambda item: item["name"]):
        mesh = unreal.load_asset(entry["asset"])
        actor = actors.spawn_actor_from_class(
            unreal.StaticMeshActor, unreal.Vector(0.0, 0.0, 0.0),
            unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0))
        if actor is None:
            log("LEVEL: FAIL (could not spawn %s)" % entry["asset"])
            return 1
        actor.set_actor_label(entry["name"])
        actor.static_mesh_component.set_static_mesh(mesh)
        spawned += 1
    _build_scaffold()
    saved = levels.save_current_level()
    manifest, mesh_actors, scaffold, mesh_mismatch = V._actor_manifest(
        actors.get_all_level_actors(), set(expected))
    total_rows = len(manifest["rows"])
    ok = (saved and spawned == len(entries) and mesh_actors == len(entries)
          and mesh_mismatch == 0
          and all(scaffold.get(klass, 0) == 1
                  for klass in ("DirectionalLight", "SkyLight", "SkyAtmosphere"))
          and total_rows == len(entries) + 3)
    previous_sha = None
    if os.path.exists(V.LEVEL_LEDGER):
        try:
            previous_sha = V.read_json(V.LEVEL_LEDGER).get("manifest_sha256")
        except ValueError:
            previous_sha = None
    if previous_sha is None:
        rerun_changed = "N/A (first build)"
    else:
        rerun_changed = 0 if previous_sha == manifest["sha256"] else 1
    V.write_json(V.LEVEL_LEDGER, {
        "level": V.LEVEL_PATH, "mesh_actors": mesh_actors, "scaffold": scaffold,
        "mesh_mismatch": mesh_mismatch, "manifest_sha256": manifest["sha256"],
        "rows": manifest["rows"], "saved": bool(saved),
    })
    log("LEVEL_PATH: %s" % V.LEVEL_PATH)
    log("LEVEL_MESH_ACTORS: %d" % mesh_actors)
    log("LEVEL_SCAFFOLD_ACTORS: %d" % sum(scaffold.values()))
    log("LEVEL_MESH_MISMATCH: %d" % mesh_mismatch)
    log("LEVEL_EXTRA_MESH_ACTORS: %d" % (len([row for row in manifest["rows"]
                                               if row["class"] == "StaticMeshActor"]) - mesh_actors))
    log("LEVEL_RERUN_CHANGED: %s   LEVEL_MANIFEST_SHA256: %s"
        % (rerun_changed, manifest["sha256"]))
    ok = ok and rerun_changed in (0, "N/A (first build)")
    log("LEVEL: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_rollback(yes):
    if not yes:
        log("ROLLBACK: refused (set yes=true in command.json or pass --yes)")
        return 1
    if unreal is None:
        log("ROLLBACK: FAIL (needs the editor/commandlet)")
        return 1
    deleted_dir = False
    deleted_level = False
    if unreal.EditorAssetLibrary.does_directory_exist(V.ASSET_ROOT):
        deleted_dir = unreal.EditorAssetLibrary.delete_directory(V.ASSET_ROOT)
    if unreal.EditorAssetLibrary.does_asset_exist(V.LEVEL_PATH):
        deleted_level = unreal.EditorAssetLibrary.delete_asset(V.LEVEL_PATH)
    removed = 0
    if os.path.isdir(V.LOCAL_ROOT):
        for folder, _dirs, names in os.walk(V.LOCAL_ROOT, topdown=False):
            for name in names:
                os.remove(os.path.join(folder, name))
                removed += 1
            os.rmdir(folder)
    log("ROLLBACK: asset_root_deleted=%s level_deleted=%s local_files_removed=%d"
        % (deleted_dir, deleted_level, removed))
    return 0


def mode_status():
    ledger = None
    if os.path.exists(V.LEDGER):
        try:
            ledger = V.read_json(V.LEDGER)
        except ValueError:
            ledger = None
    log("STATUS: ledger=%s plan=%s imports=%s verify=%s level=%s" % (
        bool(ledger), os.path.exists(V.PLAN), os.path.exists(_local("imports.jsonl")),
        os.path.exists(V.VERIFY_LEDGER), os.path.exists(V.LEVEL_LEDGER)))
    log("STATUS: local_root=%s" % V.LOCAL_ROOT)
    if unreal is not None:
        registry = V.registry_assets()
        log("STATUS: assets_under_root=%d materials=%d"
            % (len(registry), len(V.material_assets_under_root(registry))))
        log("STATUS: level_exists=%s" % unreal.EditorAssetLibrary.does_asset_exist(V.LEVEL_PATH))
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
        if token == "--map" and index + 1 < len(args):
            index += 2
            continue
        if token.startswith("--map="):
            index += 1
            continue
        if token == "--yes":
            yes = True
        elif token.startswith("--"):
            mode = token[2:]
        index += 1
    command = V.read_command(default_mode="status")
    if mode is None:
        mode = command.get("mode", "status")
    if limit is None and isinstance(command.get("limit"), int):
        limit = command["limit"]
    if not yes:
        yes = bool(command.get("yes"))
    return mode, limit, yes


def main():
    try:
        V.select_map(_requested_map())
    except ValueError as error:
        log("MAP: %s" % error)
        return 1
    mode, limit, yes = cli()
    if mode == "verify-inputs":
        code, _ledger, _entries, _info = V.prepare_data_side(write_plan=True)
        return code
    if mode == "status":
        return mode_status()
    if mode == "pilot":
        return mode_pilot()
    if mode == "import":
        return mode_import(limit if limit is not None else IMPORT_LIMIT_DEFAULT)
    if mode == "reimport":
        return mode_reimport(limit if limit is not None else IMPORT_LIMIT_DEFAULT)
    if mode == "level":
        return mode_level()
    if mode == "rollback":
        return mode_rollback(yes)
    log("UNKNOWN MODE: %r (see the module docstring)" % mode)
    return 1


if __name__ in ("__main__", "__mcp__"):
    _exit_code = main()
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
