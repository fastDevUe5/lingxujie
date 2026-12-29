"""Import the LXJNewClient placeholder manifest inside UnrealEditor-Cmd (pythonscript commandlet).

Environment variables set by Tools/newclient/import_assets.sh:
  NXJ_IMPORT_MODE    pilot | full
  NXJ_IMPORT_REPORT  absolute output report path
  NXJ_IMPORT_LIMIT   optional integer cap (pilot = 12)

Every asset listed in Assets/NewClient/manifest.json is handled in manifest order:
textures via AssetImportTask, materials via MaterialEditingLibrary, glTF meshes via
Interchange AssetImportTask + material slot binding, WAV via AssetImportTask, DataAssets,
Enhanced Input UInputAction / UInputMappingContext, and the arena map.  Each item is
verified by loading the saved asset back and checking its class and core properties.
No original game content is read or referenced.
"""
from __future__ import annotations

import datetime
import json
import os
import traceback

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")).replace("\\", "/")
if not os.path.isfile(ROOT + "/LingXuJie.uproject"):
    ROOT = os.path.abspath(os.getcwd()).replace("\\", "/")
MANIFEST_PATH = ROOT + "/Assets/NewClient/manifest.json"
GAME_ROOT = "/Game/NewClient"

EXPECTED_CLASS = {
    "texture": "Texture2D",
    "material": "Material",
    "static_mesh": "StaticMesh",
    "sound": "SoundWave",
    "input_action": "InputAction",
    "input_mapping": "InputMappingContext",
    "map": "World",
}

DATA_PROPERTY_MAP = {
    "NXJPlayerData": {
        "max_health": "MaxHealth", "move_speed": "MoveSpeed",
        "attack_damage": "AttackDamage", "attack_interval": "AttackInterval",
        "attack_range": "AttackRange", "mesh": "Mesh", "attack_sound": "AttackSound",
    },
    "NXJTargetData": {
        "max_health": "MaxHealth", "respawn_delay": "RespawnDelay",
        "counterattack_damage": "CounterattackDamage",
        "counterattack_interval": "CounterattackInterval",
        "counterattack_range": "CounterattackRange", "mesh": "Mesh",
    },
}


def log(message):
    text = "[NewClient-IMPORT] " + str(message)
    unreal.log(text)
    print(text, flush=True)


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def as_bool(value):
    try:
        return bool(value)
    except Exception:
        return str(value).lower() in ("1", "true", "yes")


def load_path(ue_path):
    asset = unreal.EditorAssetLibrary.load_asset(ue_path)
    return asset


def asset_exists(ue_path):
    try:
        return bool(unreal.EditorAssetLibrary.does_asset_exist(ue_path))
    except Exception:
        return False


def delete_if_exists(ue_path):
    if asset_exists(ue_path):
        ok = unreal.EditorAssetLibrary.delete_asset(ue_path)
        log("delete %s -> %s" % (ue_path, ok))
        return bool(ok)
    return True


def save_asset(asset):
    return bool(unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False))


def importer_for(kind):
    if kind in ("texture", "sound", "static_mesh"):
        return "asset_import_task"
    if kind in ("material", "data_asset", "input_action", "input_mapping", "map"):
        return "python_commandlet"
    return "unknown"


def gltf_import_override():
    """Official Interchange override: flat destination path, no generated materials."""
    pipeline = unreal.InterchangeGenericAssetsPipeline()
    pipeline.set_editor_property("pipeline_display_name", "NXJ flat glTF")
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


def run_import_task(entry, kind_hint=None):
    source = ROOT + "/" + entry["source"]
    ue_path = entry["ue_path"]
    destination_path, asset_name = ue_path.rsplit("/", 1)
    if not os.path.isfile(source):
        raise RuntimeError("source missing: " + source)

    task = unreal.AssetImportTask()
    task.filename = source
    task.destination_path = destination_path
    task.destination_name = asset_name
    task.automated = True
    task.save = True
    task.replace_existing = True
    keep_alive = None
    if str(source).lower().endswith((".gltf", ".glb")):
        override, keep_alive = gltf_import_override()
        task.set_editor_property("options", override)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    # keep_alive stays in scope until the task has resolved the transient pipeline
    if keep_alive is not None and keep_alive.get_class() is None:
        raise RuntimeError("Interchange pipeline was collected before import")
    imported = [str(p) for p in (task.imported_object_paths or [])]
    log("import %s -> %d object(s): %s" % (asset_name, len(imported), ", ".join(imported)))
    return imported


def import_texture(entry):
    imported = run_import_task(entry)
    asset = load_path(entry["ue_path"])
    if asset is None:
        raise RuntimeError("texture load failed: %s (imported=%s)" % (entry["ue_path"], imported))
    detail = {"imported_paths": imported}
    for getter_name, label in (("blueprint_get_size_x", "width"), ("blueprint_get_size_y", "height")):
        try:
            detail[label] = int(getattr(asset, getter_name)())
        except Exception as error:  # noqa: BLE001
            detail[label + "_error"] = str(error)
    return asset, detail


def import_sound(entry):
    imported = run_import_task(entry)
    asset = load_path(entry["ue_path"])
    if asset is None:
        raise RuntimeError("sound load failed: %s (imported=%s)" % (entry["ue_path"], imported))
    detail = {"imported_paths": imported}
    for prop in ("duration", "num_channels", "sample_rate"):
        try:
            detail[prop] = asset.get_editor_property(prop)
        except Exception:
            pass
    return asset, detail


def import_static_mesh(entry):
    asset_name = entry["ue_path"].rsplit("/", 1)[1]
    # Remove a previous Interchange-nested import (if any) so the flat result is the only copy.
    legacy_folder = entry["ue_path"].rsplit("/", 1)[0] + "/" + asset_name
    if unreal.EditorAssetLibrary.does_directory_exist(legacy_folder):
        deleted = unreal.EditorAssetLibrary.delete_directory(legacy_folder)
        log("delete legacy nested folder %s -> %s" % (legacy_folder, deleted))
    if not delete_if_exists(entry["ue_path"]):
        raise RuntimeError("could not remove existing mesh before reimport")
    imported = run_import_task(entry)
    asset = load_path(entry["ue_path"])
    if asset is None:
        raise RuntimeError("mesh load failed: %s (imported=%s)" % (entry["ue_path"], imported))

    material = load_path(entry["material"])
    if material is None:
        raise RuntimeError("mesh material missing: " + entry["material"])
    slots = list(asset.get_editor_property("static_materials"))
    if not slots:
        raise RuntimeError("imported mesh has no material slot")
    wanted = []
    for slot in slots:
        slot_name = str(slot.get_editor_property("material_slot_name"))
        item = unreal.StaticMaterial()
        item.set_editor_property("material_slot_name", slot_name)
        item.set_editor_property("material_interface", material)
        wanted.append(item)
    asset.set_editor_property("static_materials", wanted)
    if not save_asset(asset):
        raise RuntimeError("could not save mesh after material binding")
    detail = {
        "imported_paths": imported,
        "slots": [str(s.get_editor_property("material_slot_name")) for s in wanted],
        "bound_material": entry["material"],
    }
    return asset, detail


def import_material(entry):
    mat_name = entry["material_name"]
    dest_dir = entry["ue_path"].rsplit("/", 1)[0]
    if not delete_if_exists(entry["ue_path"]):
        raise RuntimeError("could not remove existing material: " + entry["ue_path"])
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = tools.create_asset(mat_name, dest_dir, unreal.Material, unreal.MaterialFactoryNew())
    if mat is None:
        raise RuntimeError("create_asset returned None for " + entry["ue_path"])

    tex = load_path(str(entry["base_color_texture"]).split(".", 1)[0])
    if tex is None:
        raise RuntimeError("base color texture missing: " + str(entry["base_color_texture"]))
    lib = unreal.MaterialEditingLibrary
    base = lib.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, -80)
    base.set_editor_property("texture", tex)
    lib.connect_material_property(base, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)

    rough = lib.create_material_expression(mat, unreal.MaterialExpressionConstant, -420, 120)
    rough.set_editor_property("r", float(entry["roughness"]))
    lib.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)

    mat.set_editor_property("two_sided", bool(entry.get("two_sided", True)))
    lib.recompile_material(mat)
    if not save_asset(mat):
        raise RuntimeError("could not save material: " + entry["ue_path"])

    material = load_path(entry["ue_path"])
    if material is None:
        raise RuntimeError("material reload failed: " + entry["ue_path"])
    detail = {
        "base_color_texture": str(entry["base_color_texture"]),
        "roughness": float(entry["roughness"]),
        "two_sided": bool(material.get_editor_property("two_sided")),
    }
    try:
        node = lib.get_material_property_input_node(material, unreal.MaterialProperty.MP_BASE_COLOR)
        detail["base_color_node"] = node.get_class().get_name() if node else None
        detail["base_color_node_ok"] = bool(node is not None and detail["base_color_node"] == "MaterialExpressionTextureSample")
    except Exception as error:  # noqa: BLE001
        detail["base_color_node_error"] = str(error)
    return material, detail


def import_data_asset(entry):
    cls_name = entry["data_asset_class"]
    cls = unreal.load_class(None, "/Script/LXJNewClient." + cls_name)
    if cls is None:
        raise RuntimeError("class not found: /Script/LXJNewClient." + cls_name)
    if not delete_if_exists(entry["ue_path"]):
        raise RuntimeError("could not remove existing data asset: " + entry["ue_path"])
    source = ROOT + "/" + entry["source"]
    with open(source, "r", encoding="utf-8") as handle:
        config = json.load(handle)

    dest_dir = entry["ue_path"].rsplit("/", 1)[0]
    asset_name = entry["ue_path"].rsplit("/", 1)[1]
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", cls)
    asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        asset_name, dest_dir, cls, factory)
    if asset is None:
        raise RuntimeError("create_asset returned None for " + entry["ue_path"])

    prop_map = DATA_PROPERTY_MAP.get(cls_name)
    if prop_map is None:
        raise RuntimeError("no property map for " + cls_name)
    written = {}
    for key, value in config.items():
        if key == "schema":
            continue
        if key not in prop_map:
            raise RuntimeError("data config key has no property mapping: " + key)
        prop = prop_map[key]
        if isinstance(value, str) and value.startswith("/Game/"):
            target = load_path(value.split(".", 1)[0])
            if target is None:
                raise RuntimeError("referenced asset missing for %s.%s: %s" % (cls_name, prop, value))
            asset.set_editor_property(prop, target)
            written[prop] = value
        else:
            asset.set_editor_property(prop, float(value))
            written[prop] = float(value)
    if not save_asset(asset):
        raise RuntimeError("could not save data asset: " + entry["ue_path"])

    saved = load_path(entry["ue_path"])
    if saved is None:
        raise RuntimeError("data asset reload failed: " + entry["ue_path"])
    detail = {"class": cls_name, "written": written}
    for prop in prop_map.values():
        value = saved.get_editor_property(prop)
        if isinstance(value, unreal.Object):
            detail[prop] = value.get_path_name()
        else:
            detail[prop] = value
    return saved, detail


def import_input_action(entry):
    cls = unreal.InputAction
    if not delete_if_exists(entry["ue_path"]):
        raise RuntimeError("could not remove existing input action: " + entry["ue_path"])
    action = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        entry["id"], entry["ue_path"].rsplit("/", 1)[0], cls, unreal.InputAction_Factory())
    if action is None:
        raise RuntimeError("create_asset returned None for " + entry["ue_path"])
    value_type = getattr(unreal.InputActionValueType, str(entry["value_type"]).upper())
    action.set_editor_property("value_type", value_type)
    if not save_asset(action):
        raise RuntimeError("could not save input action: " + entry["ue_path"])
    saved = load_path(entry["ue_path"])
    if saved is None:
        raise RuntimeError("input action reload failed: " + entry["ue_path"])
    detail = {"value_type": str(saved.get_editor_property("value_type"))}
    return saved, detail


def make_key(key_name):
    key = unreal.Key()
    key.set_editor_property("key_name", key_name)
    return key


def make_modifier(context, name, modifier_type, index, negate_x=False, negate_y=False):
    mod = unreal.new_object(modifier_type, context, name)
    if modifier_type == unreal.InputModifierSwizzleAxis:
        mod.set_editor_property("order", unreal.InputAxisSwizzle.YXZ)
    elif modifier_type == unreal.InputModifierNegate:
        mod.set_editor_property("x", bool(negate_x))
        mod.set_editor_property("y", bool(negate_y))
        mod.set_editor_property("z", False)
    return mod


def import_input_mapping(entry):
    if not delete_if_exists(entry["ue_path"]):
        raise RuntimeError("could not remove existing input mapping context: " + entry["ue_path"])
    source = ROOT + "/" + entry["source"]
    with open(source, "r", encoding="utf-8") as handle:
        config = json.load(handle)
    if not delete_if_exists(entry["ue_path"]):
        raise RuntimeError("could not remove existing IMC: " + entry["ue_path"])
    context = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        entry["id"], entry["ue_path"].rsplit("/", 1)[0],
        unreal.InputMappingContext, unreal.InputMappingContext_Factory())
    if context is None:
        raise RuntimeError("create_asset returned None for " + entry["ue_path"])

    mappings = []
    mapping_details = []
    for index, spec in enumerate(config.get("mappings", [])):
        action = load_path(GAME_ROOT + "/Input/" + spec["action"])
        if action is None:
            raise RuntimeError("input action missing: " + spec["action"])
        mapping = unreal.EnhancedActionKeyMapping()
        mapping.set_editor_property("action", action)
        mapping.set_editor_property("key", make_key(spec["key"]))
        modifiers = []
        for mod_name in spec.get("modifiers", []):
            if mod_name == "swizzle_y":
                mod = make_modifier(context, "SwizzleY_%d" % index,
                                    unreal.InputModifierSwizzleAxis, index)
            elif mod_name == "negate_y":
                mod = make_modifier(context, "NegateY_%d" % index,
                                    unreal.InputModifierNegate, index, negate_y=True)
            elif mod_name == "negate_x":
                mod = make_modifier(context, "NegateX_%d" % index,
                                    unreal.InputModifierNegate, index, negate_x=True)
            else:
                raise RuntimeError("unknown modifier: " + mod_name)
            modifiers.append(mod)
        mapping.set_editor_property("modifiers", modifiers)
        mapping.set_editor_property("triggers", [])
        mappings.append(mapping)
        mapping_details.append({"action": spec["action"], "key": spec["key"],
                                "modifiers": list(spec.get("modifiers", []))})

    data = unreal.InputMappingContextMappingData()
    data.set_editor_property("mappings", mappings)
    context.set_editor_property("default_key_mappings", data)
    if not save_asset(context):
        raise RuntimeError("could not save IMC: " + entry["ue_path"])

    saved = load_path(entry["ue_path"])
    if saved is None:
        raise RuntimeError("IMC reload failed: " + entry["ue_path"])
    saved_mappings = list(saved.get_editor_property("default_key_mappings").get_editor_property("mappings"))
    nulls = 0
    for mapping in saved_mappings:
        if (mapping.get_editor_property("action") is None or
                any(m is None for m in mapping.get_editor_property("modifiers"))):
            nulls += 1
    detail = {"mapping_count": len(saved_mappings), "null_mappings": nulls,
              "expected_mappings": mapping_details}
    return saved, detail


def import_map(entry):
    path = entry["ue_path"]
    game_mode_path = entry["game_mode"]
    mode = unreal.load_class(None, game_mode_path)
    if mode is None:
        raise RuntimeError("game mode class not found: " + game_mode_path)

    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    if levels is None or editor is None:
        raise RuntimeError("editor subsystems unavailable in this commandlet run")

    if asset_exists(path):
        loaded = bool(levels.load_level(path))
        log("load_level %s -> %s" % (path, loaded))
        if not loaded:
            raise RuntimeError("load_level failed: " + path)
    else:
        try:
            created = bool(levels.new_level(path))
        except Exception as error:  # noqa: BLE001
            raise RuntimeError("new_level raised: %s" % error)
        log("new_level %s -> %s" % (path, created))
        if not created:
            raise RuntimeError("new_level failed: " + path)

    world = editor.get_editor_world()
    if world is None:
        raise RuntimeError("editor world unavailable after loading " + path)
    world.get_world_settings().set_editor_property("default_game_mode", mode)
    saved = bool(levels.save_current_level())
    log("save_current_level -> %s" % saved)
    if not saved:
        raise RuntimeError("save_current_level failed for " + path)

    loaded_asset = load_path(path)
    detail = {"game_mode": game_mode_path, "save_current_level": saved}
    if loaded_asset is not None:
        try:
            world_settings = loaded_asset.get_world_settings()
            actual = world_settings.get_editor_property("default_game_mode")
            detail["loaded_world_default_game_mode"] = (
                actual.get_path_name() if actual is not None else None)
        except Exception as error:  # noqa: BLE001
            detail["loaded_world_default_game_mode_error"] = str(error)
    return loaded_asset if loaded_asset is not None else world, detail


def verify_asset(entry, asset, detail):
    kind = entry["kind"]
    problems = []
    if asset is None:
        return ["asset did not load after creation"]
    actual_class = asset.get_class().get_name() if hasattr(asset, "get_class") else "?"
    expected_class = EXPECTED_CLASS.get(kind) or entry.get("data_asset_class")
    if kind == "data_asset":
        expected_class = entry.get("data_asset_class")
    if expected_class and actual_class != expected_class:
        problems.append("class %s != expected %s" % (actual_class, expected_class))

    if kind == "texture":
        if "width" in detail and int(detail["width"]) != 256:
            problems.append("width %s != 256" % detail.get("width"))
        if "height" in detail and int(detail["height"]) != 256:
            problems.append("height %s != 256" % detail.get("height"))
    elif kind == "material":
        if detail.get("base_color_node_ok") is not True:
            problems.append("base color texture node missing: %s" % detail.get("base_color_node"))
        if not bool(detail.get("two_sided", False)):
            problems.append("two_sided is not enabled")
    elif kind == "static_mesh":
        if not detail.get("slots"):
            problems.append("mesh has no material slots")
    elif kind == "sound":
        if "imported_paths" in detail and not detail["imported_paths"]:
            problems.append("sound import produced no objects")
    elif kind == "data_asset":
        for prop in DATA_PROPERTY_MAP[entry["data_asset_class"]].values():
            if prop not in detail:
                problems.append("data property unreadable: " + prop)
    elif kind == "input_action":
        if entry["value_type"].upper() not in str(detail.get("value_type", "")).upper().replace("_", ""):
            problems.append("value type %s does not match %s" % (detail.get("value_type"), entry["value_type"]))
    elif kind == "input_mapping":
        if detail.get("mapping_count") != len(detail.get("expected_mappings", [])):
            problems.append("mapping count %s != %s" % (detail.get("mapping_count"),
                                                         len(detail.get("expected_mappings", []))))
        if detail.get("null_mappings"):
            problems.append("%s null mappings after reload" % detail.get("null_mappings"))
    elif kind == "map":
        actual_mode = detail.get("loaded_world_default_game_mode")
        expected_mode = str(entry["game_mode"])
        if actual_mode is not None and not (str(actual_mode) == expected_mode or
                                            str(actual_mode).startswith(expected_mode + ".")):
            problems.append("map game mode %s != %s" % (actual_mode, expected_mode))
    return problems


def process_asset(entry):
    kind = entry["kind"]
    log("---- %s [%s] -> %s" % (entry["id"], kind, entry["ue_path"]))
    if kind == "texture":
        asset, detail = import_texture(entry)
    elif kind == "material":
        asset, detail = import_material(entry)
    elif kind == "static_mesh":
        asset, detail = import_static_mesh(entry)
    elif kind == "sound":
        asset, detail = import_sound(entry)
    elif kind == "data_asset":
        asset, detail = import_data_asset(entry)
    elif kind == "input_action":
        asset, detail = import_input_action(entry)
    elif kind == "input_mapping":
        asset, detail = import_input_mapping(entry)
    elif kind == "map":
        asset, detail = import_map(entry)
    else:
        raise RuntimeError("unsupported kind: " + kind)

    problems = verify_asset(entry, asset, detail)
    actual_class = asset.get_class().get_name() if hasattr(asset, "get_class") else "?"
    result = {
        "id": entry["id"], "kind": kind, "ue_path": entry["ue_path"],
        "asset_class": actual_class, "asset_path": asset.get_path_name(),
        "detail": detail, "problems": problems, "ok": len(problems) == 0,
    }
    if problems:
        log("FAIL %s: %s" % (entry["id"], "; ".join(problems)))
    else:
        log("OK %s class=%s" % (entry["id"], actual_class))
    return result


def write_report(path, report):
    directory = os.path.dirname(path)
    if directory and not os.path.isdir(directory):
        os.makedirs(directory, exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2, ensure_ascii=False, default=str)
        handle.write("\n")


def main():
    mode = os.environ.get("NXJ_IMPORT_MODE", "pilot")
    report_path = os.environ.get(
        "NXJ_IMPORT_REPORT",
        ROOT + "/Saved/newclient/import_%s_report.json" % mode)
    limit_text = os.environ.get("NXJ_IMPORT_LIMIT", "12" if mode == "pilot" else "0")
    try:
        limit = int(limit_text)
    except Exception:
        limit = 0

    with open(MANIFEST_PATH, "r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    entries = list(manifest.get("assets", []))
    selected = entries[:limit] if limit > 0 else entries

    report = {
        "schema_version": 1,
        "tool": "Tools/newclient/ue_import_assets.py",
        "mode": mode,
        "manifest": "Assets/NewClient/manifest.json",
        "started_utc": utc_now(),
        "finished_utc": None,
        "engine": {
            "version": str(unreal.SystemLibrary.get_engine_version()),
            "project_dir": ROOT,
        },
        "summary": {
            "expected": len(selected), "manifest_total": len(entries),
            "processed": 0, "passed": 0, "failed": 0, "not_run": len(selected),
        },
        "assets": [],
        "problems": [],
    }
    write_report(report_path, report)

    for index, entry in enumerate(selected):
        try:
            result = process_asset(entry)
        except Exception as error:  # noqa: BLE001
            stack = traceback.format_exc()
            log("EXCEPTION %s: %s\n%s" % (entry.get("id"), error, stack))
            result = {
                "id": entry.get("id"), "kind": entry.get("kind"),
                "ue_path": entry.get("ue_path"), "ok": False,
                "problems": ["exception: %s" % error], "traceback": stack,
            }
        report["assets"].append(result)
        report["summary"]["processed"] = index + 1
        report["summary"]["passed"] = sum(1 for item in report["assets"] if item.get("ok"))
        report["summary"]["failed"] = sum(1 for item in report["assets"] if not item.get("ok"))
        report["summary"]["not_run"] = len(selected) - (index + 1)
        if not result.get("ok"):
            report["problems"].append("%s: %s" % (result.get("id"), "; ".join(result.get("problems", []))))
        write_report(report_path, report)

    report["finished_utc"] = utc_now()
    write_report(report_path, report)
    log("REPORT %s mode=%s processed=%d/%d passed=%d failed=%d" % (
        report_path, mode, report["summary"]["processed"], report["summary"]["expected"],
        report["summary"]["passed"], report["summary"]["failed"]))

    if report["summary"]["failed"] == 0 and report["summary"]["processed"] == report["summary"]["expected"]:
        log("RESULT: PASS")
    else:
        log("RESULT: FAIL")
        raise RuntimeError("import failed; see report " + report_path)


if __name__ == "__main__":
    try:
        main()
    except Exception as fatal_error:  # noqa: BLE001
        log("FATAL: %s\n%s" % (fatal_error, traceback.format_exc()))
        raise
