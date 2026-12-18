"""LXJ-524: give the 7 L_CharMake animated-prop MICs the SkeletalMesh usage flag.

The 7 M_LZ_103_PROP_* material instances created by Tools/build_creation_scene.py::prop_material_for
were made without used_with_skeletal_mesh, so the engine logged "missing usage flag SkeletalMesh!
Default Material will be used in game" when PIE loaded L_CharMake for the animated SkeletalMeshActors
(login_flower00/01/02, login_tree00, login_light00, 20_horse_01/02). Only the usage flag is changed,
recompiled and saved here; parents, graphs and BaseTex are untouched.

Runs both in the running editor (bash Tools/uepy.sh Tools/fix_creation_prop_material_usage.py) and
through the official commandlet (bash Tools/fix_creation_prop_material_usage.sh, GUI closed):
  CHARMAKE_PROP_MATERIAL_USAGE: PASS assets=7 missing_before=7 changed=7 problems=0   (first run)
  CHARMAKE_PROP_MATERIAL_USAGE: PASS assets=7 missing_before=0 changed=0 problems=0   (idempotent)
"""
import os
import sys

import unreal

ROOT = "C:/Users/tk/Desktop/lingxujie"
TOOLS = os.path.join(ROOT, "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
import prepare_103_props as props_data  # noqa: E402 - pure Python plan data


def main():
    # Build the plan with the pure data module and use the same 7 material_assets the scene builder
    # iterates (M_LZ_103_PROP_* MICs shared by the static and animated 103 login props).
    plan, _ = props_data.build_plan()
    entries = plan.get("material_assets", [])
    problems = 0
    if len(entries) != 7:
        problems += 1
        print("  expected 7 material_assets, got %d" % len(entries))
    missing = []
    changed = []
    for entry in entries:
        name = entry["name"]
        path = entry["asset"]
        if not unreal.EditorAssetLibrary.does_asset_exist(path):
            problems += 1
            print("  missing asset %s" % path)
            continue
        material = unreal.EditorAssetLibrary.load_asset(path)
        if not isinstance(material, unreal.MaterialInstanceConstant):
            problems += 1
            print("  not a MaterialInstanceConstant: %s" % path)
            continue
        usage = unreal.MaterialUsage.MATUSAGE_SKELETAL_MESH
        if not unreal.MaterialEditingLibrary.has_material_usage(material, usage):
            missing.append(name)
            # Usage flags on a MaterialInstanceConstant are base-property overrides (official API);
            # set_editor_property("used_with_skeletal_mesh") does not exist on a MIC.
            unreal.MaterialEditingLibrary.set_material_usage_override(material, usage, True, True)
            unreal.EditorAssetLibrary.save_loaded_asset(material)
            changed.append(name)
        readback = unreal.EditorAssetLibrary.load_asset(path)
        if not isinstance(readback, unreal.MaterialInstanceConstant) or not (
                unreal.MaterialEditingLibrary.has_material_usage(readback, usage)
                and unreal.MaterialEditingLibrary.has_material_usage_override(readback, usage)):
            problems += 1
            print("  readback still lacks SkeletalMesh usage override: %s" % path)
    if len(missing) != len(changed):
        problems += 1
    status = "PASS" if problems == 0 else "FAIL"
    line = ("CHARMAKE_PROP_MATERIAL_USAGE: %s assets=%d missing_before=%d changed=%d problems=%d"
            % (status, len(entries), len(missing), len(changed), problems))
    print(line)
    unreal.log("[LingXuJie] " + line)
    if changed:
        print("  changed: " + ", ".join(sorted(changed)))
    return 0 if problems == 0 else 1


try:
    main()
except Exception as error:  # noqa: BLE001
    import traceback
    traceback.print_exc()
    print("CHARMAKE_PROP_MATERIAL_USAGE: FAIL exception=%s: %s" % (type(error).__name__, error))
    unreal.log_error("[LingXuJie] CHARMAKE_PROP_MATERIAL_USAGE: FAIL %s" % error)
