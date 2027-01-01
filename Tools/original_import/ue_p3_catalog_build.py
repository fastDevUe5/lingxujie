"""P3-02 offline shape-only catalog (LXJ-719): headless UE build step.

Creates the official UMG asset /Game/OriginalClient/P3/ui/WBP_P3Catalog
(UWidgetBlueprint whose parent class is the existing native ULXJOriginalPanelWidget).
The catalog tree itself is built by native C++ with official UMG APIs from
LXJCatalog::StagingRelPath (Assets/OriginalClient/staging/c03-shape-catalog-2026.json; LXJ-767);
no DataTable or DataAsset is created.

Run with: UnrealEditor-Cmd.exe <uproject> -run=pythonscript -script=<this file> ...
Spec: Saved/OriginalClient/p3-02/build/run-spec.json -> Output: import-output.json
"""
import json
import time
import traceback
from pathlib import Path

import unreal

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "Saved" / "OriginalClient" / "p3-02" / "build" / "run-spec.json"
OUT = ROOT / "Saved" / "OriginalClient" / "p3-02" / "build" / "import-output.json"
ALLOWED_ROOT = "/Game/OriginalClient/P3"
MARKER = "P3_CATALOG_BUILD_RUN"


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


def count_entry_rows(tree):
    count = 0
    for w in tree.get("widgets", []) or []:
        name = str(w.get("name", ""))
        if len(name) == 6 and name.startswith("P3R") and name[3:].isdigit():
            count += 1
    return count


def main():
    started = time.time()
    result = {
        "ok": False,
        "marker": MARKER,
        "engine_version": engine_version(),
        "ue_target_path": "",
        "assets": [],
        "widget_blueprint": {"asset_name": "", "generated_class": "", "generated_class_path": "", "parent_class": ""},
        "static_tree": {},
        "entry_rows": 0,
        "reused": False,
        "errors": [],
    }
    try:
        spec = json.loads(SPEC.read_text(encoding="utf-8"))
        target = spec["ue_target_path"]
        result["ue_target_path"] = target
        if not (target == ALLOWED_ROOT or target.startswith(ALLOWED_ROOT + "/")):
            raise RuntimeError("target path outside allowed root: " + str(target))
        wbp_spec = spec["widget_blueprint"]
        asset_name = wbp_spec["asset_name"]
        if spec.get("allow_overwrite_existing_assets"):
            raise RuntimeError("overwrite is not allowed by this script")

        before = registry_assets(target)
        result["registry_assets_before"] = before
        expected = [{"asset_name": asset_name, "asset_class": "WidgetBlueprint"}]
        before_pairs = sorted((a["asset_name"], a["asset_class"]) for a in before)
        if before_pairs and before_pairs != sorted((e["asset_name"], e["asset_class"]) for e in expected):
            raise RuntimeError("target already contains unexpected assets: {!r}".format(before))

        asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
        wbp_path = "{}/{}.{}".format(target, asset_name, asset_name)
        wbp = None
        if before_pairs:
            wbp = unreal.load_asset(wbp_path)
            if wbp is None:
                raise RuntimeError("existing WidgetBlueprint cannot be loaded: " + wbp_path)
            result["reused"] = True
        else:
            parent_class = getattr(unreal, wbp_spec["parent_class"])
            wbp_factory = unreal.WidgetBlueprintFactory()
            wbp_factory.set_editor_property("parent_class", parent_class)
            wbp = asset_tools.create_asset(asset_name, target, unreal.WidgetBlueprint, wbp_factory)
            if wbp is None:
                raise RuntimeError("create_asset(WidgetBlueprint) returned None")

        if not isinstance(wbp, unreal.WidgetBlueprint):
            raise RuntimeError("asset is not a WidgetBlueprint: " + str(type(wbp)))
        try:
            unreal.BlueprintEditorLibrary.compile_blueprint(wbp)
        except Exception as exc:  # recorded, not swallowed
            result["errors"].append("compile_blueprint failed: " + repr(exc))
        gen = None
        try:
            gen = unreal.BlueprintEditorLibrary.generated_class(wbp)
        except Exception as exc:
            result["errors"].append("generated_class failed: " + repr(exc))
        wbp_reloaded = unreal.load_asset(wbp_path)
        if wbp_reloaded is None:
            raise RuntimeError("WidgetBlueprint asset not found after create: " + wbp_path)
        result["widget_blueprint"]["asset_name"] = asset_name
        result["widget_blueprint"]["object_path"] = str(wbp_reloaded.get_path_name())
        parent = None
        try:
            parent = wbp_reloaded.get_blueprint_parent_class()
        except Exception as exc:
            result["errors"].append("get_blueprint_parent_class failed: " + repr(exc))
        if parent is None or str(parent.get_name()) != wbp_spec["parent_class"]:
            raise RuntimeError("unexpected parent class: {!r}".format(parent))
        result["widget_blueprint"]["parent_class"] = str(parent.get_name())
        if gen is not None:
            result["widget_blueprint"]["generated_class"] = str(gen.get_name())
            result["widget_blueprint"]["generated_class_path"] = str(gen.get_path_name())
        else:
            raise RuntimeError("generated class unavailable")
        result["assets"].append({
            "asset_name": asset_name,
            "asset_class": "WidgetBlueprint",
            "object_path": str(wbp_reloaded.get_path_name()),
            "package_name": target + "/" + asset_name,
            "generated_class": result["widget_blueprint"]["generated_class"],
        })
        if not result["reused"]:
            saved = unreal.EditorAssetLibrary.save_loaded_asset(wbp_reloaded, False)
            result["saved"] = bool(saved)

        # Read the official UMG tree through the existing project library (no mutation).
        tree_text = unreal.LXJOriginalPanelLibrary.read_panel_static_tree(gen)
        tree = json.loads(tree_text) if isinstance(tree_text, str) else {}
        if "error" in tree:
            raise RuntimeError("ReadPanelStaticTree error: " + str(tree["error"]))
        result["static_tree"] = {
            "root_widget": str(tree.get("root_widget", "")),
            "root_class": str(tree.get("root_class", "")),
            "widget_count": int(tree.get("widget_count", 0)),
            "class_counts": tree.get("class_counts", {}),
        }
        result["entry_rows"] = count_entry_rows(tree)
        after = registry_assets(target)
        result["registry_assets_after"] = after
        if result["entry_rows"] != 110:
            raise RuntimeError("entry rows {} != 110".format(result["entry_rows"]))
        if result["errors"]:
            raise RuntimeError("build recorded errors: " + "; ".join(result["errors"]))
        result["ok"] = True
        result["seconds"] = round(time.time() - started, 3)
        write_out(result)
        log_line("OK entries={} widgets={} reused={} seconds={}".format(
            result["entry_rows"], result["static_tree"]["widget_count"], result["reused"], result["seconds"]))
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
