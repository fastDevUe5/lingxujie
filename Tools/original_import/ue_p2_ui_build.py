"""P2-03 original UI panel sample (LXJ-716): headless UE build step.

Creates the two official UMG assets in /Game/OriginalClient/P2/ui/:
  - DT_P2UIPanel   (UDataTable, row struct FLXJOriginalPanelRow) filled by the official
                   DataTableFunctionLibrary.FillDataTableFromJSONString (UCSVImportFactory path)
  - WBP_P2UIPanel  (UWidgetBlueprint, parent class ULXJOriginalPanelWidget) via WidgetBlueprintFactory

Run with: UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=<this file> ...
The spec is Saved/OriginalClient/p2-03/build/run-spec.json; output import-output.json.
Never overwrites an existing asset (fails closed when the target root already has assets).
"""
import json
import time
import traceback
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "Saved" / "OriginalClient" / "p2-03" / "build" / "run-spec.json"
OUT = ROOT / "Saved" / "OriginalClient" / "p2-03" / "build" / "import-output.json"
ALLOWED_ROOT = "/Game/OriginalClient/P2/ui"
MARKER = "P2_UI_BUILD_RUN"


def log_line(text):
    unreal.log("[LingXuJie] {}: {}".format(MARKER, text))


def engine_version():
    try:
        return unreal.SystemLibrary.get_engine_version()
    except Exception:
        return ""


def registry_assets(path):
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path(path, recursive=True, include_only_on_disk_assets=False)
    out = []
    for a in assets:
        try:
            out.append({"package_name": str(a.package_name), "asset_name": str(a.asset_name), "asset_class": str(a.asset_class_path.asset_name)})
        except Exception:
            out.append({"package_name": "", "asset_name": str(a), "asset_class": ""})
    return out


def write_out(payload):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    started = time.time()
    result = {
        "ok": False,
        "marker": MARKER,
        "engine_version": engine_version(),
        "ue_target_path": "",
        "assets": [],
        "data_table": {"asset_name": "", "row_names": [], "row_count": 0, "filled": False},
        "widget_blueprint": {"asset_name": "", "generated_class": "", "generated_class_path": "", "parent_class": ""},
        "errors": [],
    }
    try:
        spec = json.loads(SPEC.read_text(encoding="utf-8"))
        target = spec["ue_target_path"]
        result["ue_target_path"] = target
        if not (target == ALLOWED_ROOT or target.startswith(ALLOWED_ROOT + "/")):
            raise RuntimeError("target path outside allowed root: " + str(target))
        before = registry_assets(target)
        result["registry_assets_before"] = before
        if before:
            raise RuntimeError("target already contains assets: {!r}".format(before))
        if spec.get("allow_overwrite_existing_assets"):
            raise RuntimeError("overwrite is not allowed by this script")

        asset_tools = unreal.AssetToolsHelpers.get_asset_tools()

        # 1) DataTable asset + official JSON fill
        dt_spec = spec["data_table"]
        row_struct_cls = getattr(unreal, dt_spec["row_struct"])
        row_struct = row_struct_cls.static_struct()
        if row_struct is None:
            raise RuntimeError("struct object not found for: " + dt_spec["row_struct"])
        dt_factory = unreal.DataTableFactory()
        dt_factory.set_editor_property("struct", row_struct)
        dt = asset_tools.create_asset(dt_spec["asset_name"], target, unreal.DataTable, dt_factory)
        if dt is None:
            raise RuntimeError("create_asset(DataTable) returned None")
        filled = unreal.DataTableFunctionLibrary.fill_data_table_from_json_string(dt, dt_spec["json"], row_struct)
        result["data_table"]["filled"] = bool(filled)
        if not filled:
            raise RuntimeError("FillDataTableFromJSONString returned False")
        # the official fill may replace the asset object in place; reload by path
        dt_path = "{}/{}.{}".format(target, dt_spec["asset_name"], dt_spec["asset_name"])
        dt_reloaded = unreal.load_asset(dt_path)
        if dt_reloaded is None:
            raise RuntimeError("DataTable asset not found after fill: " + dt_path)
        row_names = unreal.DataTableFunctionLibrary.get_data_table_row_names(dt_reloaded)
        row_names = [str(n) for n in row_names]
        result["data_table"]["asset_name"] = dt_spec["asset_name"]
        result["data_table"]["object_path"] = str(dt_reloaded.get_path_name())
        result["data_table"]["row_names"] = row_names
        result["data_table"]["row_count"] = len(row_names)
        if dt_reloaded.get_class().get_name() != "DataTable":
            raise RuntimeError("unexpected class for DataTable asset: " + dt_reloaded.get_class().get_name())
        result["assets"].append({
            "asset_name": dt_spec["asset_name"],
            "asset_class": "DataTable",
            "object_path": str(dt_reloaded.get_path_name()),
            "package_name": target + "/" + dt_spec["asset_name"],
        })
        unreal.EditorAssetLibrary.save_loaded_asset(dt_reloaded, False)

        # 2) WidgetBlueprint asset with native UUserWidget parent
        wbp_spec = spec["widget_blueprint"]
        parent_class = getattr(unreal, wbp_spec["parent_class"])
        wbp_factory = unreal.WidgetBlueprintFactory()
        wbp_factory.set_editor_property("parent_class", parent_class)
        wbp = asset_tools.create_asset(wbp_spec["asset_name"], target, unreal.WidgetBlueprint, wbp_factory)
        if wbp is None:
            raise RuntimeError("create_asset(WidgetBlueprint) returned None")
        if hasattr(unreal, "BlueprintEditorLibrary"):
            try:
                unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
            except Exception as exc:  # recorded, not swallowed
                result["errors"].append("compile_blueprint failed: " + repr(exc))
        gen = None
        try:
            gen = unreal.BlueprintEditorLibrary.generated_class(wbp)
        except Exception as exc:
            result["errors"].append("generated_class failed: " + repr(exc))
        wbp_path = "{}/{}.{}".format(target, wbp_spec["asset_name"], wbp_spec["asset_name"])
        wbp_reloaded = unreal.load_asset(wbp_path)
        if wbp_reloaded is None:
            raise RuntimeError("WidgetBlueprint asset not found after create: " + wbp_path)
        result["widget_blueprint"]["asset_name"] = wbp_spec["asset_name"]
        result["widget_blueprint"]["object_path"] = str(wbp_reloaded.get_path_name())
        if gen is not None:
            result["widget_blueprint"]["generated_class"] = str(gen.get_name())
            result["widget_blueprint"]["generated_class_path"] = str(gen.get_path_name())
        result["assets"].append({
            "asset_name": wbp_spec["asset_name"],
            "asset_class": "WidgetBlueprint",
            "object_path": str(wbp_reloaded.get_path_name()),
            "package_name": target + "/" + wbp_spec["asset_name"],
            "generated_class": result["widget_blueprint"]["generated_class"],
        })
        unreal.EditorAssetLibrary.save_loaded_asset(wbp_reloaded, False)

        after = registry_assets(target)
        result["registry_assets_after"] = after
        result["ok"] = True
        result["seconds"] = round(time.time() - started, 3)
        write_out(result)
        log_line("OK assets={} rows={} seconds={}".format(len(result["assets"]), result["data_table"]["row_count"], result["seconds"]))
    except Exception as exc:
        result["error"] = repr(exc)
        result["traceback"] = traceback.format_exc()
        result["seconds"] = round(time.time() - started, 3)
        write_out(result)
        log_line("FAILED error=" + repr(exc))
        unreal.log_error("[LingXuJie] {}: FAILED {}".format(MARKER, exc))
        raise


if __name__ == "__main__":
    main()
