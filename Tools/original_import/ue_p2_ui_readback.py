"""P2-03 original UI panel sample (LXJ-716): headless UE readback step (read-only).

Reads back the official UMG sample created by ue_p2_ui_build.py without saving or modifying assets:
  - DataTable rows via the official DataTableFunctionLibrary (row names + ExportDataTableToJSONString)
  - WidgetBlueprint generated class via BlueprintEditorLibrary.GeneratedClass
  - the static WidgetTree inside the UWidgetBlueprint's generated class via the project library
    ULXJOriginalPanelLibrary.ReadPanelStaticTree (C++ UUserWidget::Initialize + WidgetTree build)

Input  : Saved/OriginalClient/p2-03/readback/readback-input.json
Output : Saved/OriginalClient/p2-03/readback/readback-output.json
"""
import json
import time
import traceback
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[2]
IN = ROOT / "Saved" / "OriginalClient" / "p2-03" / "readback" / "readback-input.json"
OUT = ROOT / "Saved" / "OriginalClient" / "p2-03" / "readback" / "readback-output.json"
ALLOWED_ROOT = "/Game/OriginalClient/P2/ui"
MARKER = "P2_UI_READBACK_RUN"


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


def export_table_json(dt):
    fn = unreal.DataTableFunctionLibrary.export_data_table_to_json_string
    res = fn(dt)
    if isinstance(res, tuple):
        ok = bool(res[0])
        text = res[1] if len(res) > 1 else ""
    elif isinstance(res, str):
        ok, text = True, res
    else:
        ok, text = False, ""
    return ok, text


def main():
    started = time.time()
    result = {
        "ok": False,
        "marker": MARKER,
        "read_only": True,
        "save_api_called": False,
        "build_api_called": False,
        "engine_version": engine_version(),
        "registry_assets": [],
        "data_table": {},
        "widget_blueprint": {},
        "static_tree": {},
        "errors": [],
    }
    try:
        spec = json.loads(IN.read_text(encoding="utf-8"))
        target = spec["ue_target_path"]
        if not (target == ALLOWED_ROOT or target.startswith(ALLOWED_ROOT + "/")):
            raise RuntimeError("target path outside allowed root: " + str(target))
        result["registry_assets"] = registry_assets(target)

        # --- DataTable readback ---
        dt_spec = spec["data_table"]
        dt_path = "{}/{}.{}".format(target, dt_spec["asset_name"], dt_spec["asset_name"])
        dt = unreal.load_asset(dt_path)
        if dt is None:
            raise RuntimeError("DataTable asset not loaded: " + dt_path)
        if not isinstance(dt, unreal.DataTable):
            raise RuntimeError("asset is not a DataTable: " + str(type(dt)))
        dt_info = {
            "asset_path": str(dt.get_path_name()),
            "asset_class": dt.get_class().get_name(),
            "row_struct": "",
            "row_names": [],
            "row_count": 0,
            "export_ok": False,
            "rows": [],
            "export_json": "",
        }
        try:
            names = unreal.DataTableFunctionLibrary.get_data_table_row_names(dt)
            dt_info["row_names"] = [str(n) for n in names]
            dt_info["row_count"] = len(names)
        except Exception as exc:
            result["errors"].append("get_data_table_row_names failed: " + repr(exc))
        try:
            rs = unreal.DataTableFunctionLibrary.get_data_table_row_struct(dt)
            dt_info["row_struct"] = rs.get_name() if rs else ""
        except Exception as exc:
            result["errors"].append("get_data_table_row_struct failed: " + repr(exc))
        try:
            ok, text = export_table_json(dt)
            dt_info["export_ok"] = ok
            dt_info["export_json"] = text
            if ok and text:
                parsed = json.loads(text)
                if isinstance(parsed, list):
                    dt_info["rows"] = parsed
                elif isinstance(parsed, dict):
                    for table_name, table_rows in parsed.items():
                        if isinstance(table_rows, dict):
                            for row_name, row in table_rows.items():
                                if isinstance(row, dict):
                                    row = dict(row)
                                    row.setdefault("Name", row_name)
                                    dt_info["rows"].append(row)
        except Exception as exc:
            result["errors"].append("export_data_table_to_json_string failed: " + repr(exc))
        result["data_table"] = dt_info

        # --- WidgetBlueprint readback ---
        wbp_spec = spec["widget_blueprint"]
        wbp_path = "{}/{}.{}".format(target, wbp_spec["asset_name"], wbp_spec["asset_name"])
        wbp = unreal.load_asset(wbp_path)
        if wbp is None:
            raise RuntimeError("WidgetBlueprint asset not loaded: " + wbp_path)
        wbp_info = {
            "asset_path": str(wbp.get_path_name()),
            "asset_class": wbp.get_class().get_name(),
            "is_widget_blueprint": isinstance(wbp, unreal.WidgetBlueprint),
            "generated_class": "",
            "generated_class_path": "",
            "parent_class": "",
        }
        gen = None
        try:
            gen = unreal.BlueprintEditorLibrary.generated_class(wbp)
        except Exception as exc:
            result["errors"].append("generated_class failed: " + repr(exc))
        if gen is not None:
            wbp_info["generated_class"] = str(gen.get_name())
            wbp_info["generated_class_path"] = str(gen.get_path_name())
            # UBlueprint::GetBlueprintParentClass() -> the authored parent class
            try:
                parent = wbp.get_blueprint_parent_class()
                if parent is not None:
                    wbp_info["parent_class"] = str(parent.get_name())
            except Exception as exc:
                wbp_info["parent_class_error"] = repr(exc)
        result["widget_blueprint"] = wbp_info

        # --- static WidgetTree readback through the project library ---
        tree = {}
        if gen is None:
            result["errors"].append("no generated class: cannot run ReadPanelStaticTree")
        else:
            try:
                text = unreal.LXJOriginalPanelLibrary.read_panel_static_tree(gen)
                tree = json.loads(text) if isinstance(text, str) else {"raw": str(text)}
                if "error" in tree:
                    result["errors"].append("ReadPanelStaticTree error: " + str(tree["error"]))
            except Exception as exc:
                result["errors"].append("read_panel_static_tree failed: " + repr(exc))
        result["static_tree"] = tree
        result["readback_api"] = "LXJOriginalPanelLibrary.ReadPanelStaticTree(UClass*)"
        result["ok"] = not result["errors"]
        result["seconds"] = round(time.time() - started, 3)
        write_out(result)
        log_line("OK meshes=0 rows={} widgets={} root={}".format(dt_info["row_count"], tree.get("widget_count", 0), tree.get("root_widget", "")))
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
