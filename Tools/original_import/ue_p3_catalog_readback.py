"""P3-02 offline shape-only catalog (LXJ-719): headless UE readback step (read-only).

Reads back /Game/OriginalClient/P3/ui/WBP_P3Catalog without saving or modifying assets:
  - Asset Registry inventory under the P3 root (must contain no DataTable asset)
  - WidgetBlueprint generated class via BlueprintEditorLibrary
  - the WidgetTree of that generated class via ULXJOriginalPanelLibrary.ReadPanelStaticTree
    (C++ UUserWidget::Initialize + official UMG WidgetTree construction)

Input : Saved/OriginalClient/p3-02/readback/readback-input.json
Output: Saved/OriginalClient/p3-02/readback/readback-output.json
"""
import json
import time
import traceback
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[2]
IN = ROOT / "Saved" / "OriginalClient" / "p3-02" / "readback" / "readback-input.json"
OUT = ROOT / "Saved" / "OriginalClient" / "p3-02" / "readback" / "readback-output.json"
ALLOWED_ROOT = "/Game/OriginalClient/P3"
MARKER = "P3_CATALOG_READBACK_RUN"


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
    out.sort(key=lambda r: (r["package_name"], r["asset_name"]))
    return out


def write_out(payload):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")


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
        "datatable_assets": [],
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
        result["datatable_assets"] = [a for a in result["registry_assets"] if a.get("asset_class") == "DataTable"]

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
            try:
                parent = wbp.get_blueprint_parent_class()
                if parent is not None:
                    wbp_info["parent_class"] = str(parent.get_name())
            except Exception as exc:
                result["errors"].append("get_blueprint_parent_class failed: " + repr(exc))
        result["widget_blueprint"] = wbp_info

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
        log_line("OK widgets={} root={} tables={}".format(
            tree.get("widget_count", 0), tree.get("root_widget", ""), len(result["datatable_assets"])))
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
