"""Editor side of LXJ-505: build the 103 ground tile textures + material and assign it to the terrain.

    bash Tools/uepy.sh Tools/build_charmake_ground.py
Expected: GROUND_BUILD: PASS

Creates 5 assets in /Game/Moxiang (<=12, so the running GUI editor is fine):
  T_LZ_103_GroundIndex / T_LZ_103_GroundAtlas / T_LZ_103_GroundMacro / T_LZ_103_GroundShade
  M_LZ_103_GroundTile

The ground material graph is the proven world-position recipe from Tools/replica_map_materials.py
(uv = (WorldPosition.x, -WorldPosition.y) / 51200, 256 cells, 8x8 atlas, direction 0..3, macro
fade, vch shade); only the module constants are redirected to /Game/Moxiang here.  Existing
/Game/Replica/... assets of map 17 are never touched.
"""
import json
import os
import sys

import unreal

ROOT = os.path.normpath(str(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())))
TOOLS = os.path.join(ROOT, "Tools")
if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)
# Editor Python keeps imported modules across run_python calls (LXJ-545): reload the builders so
# edits in this editor session are picked up (same guard as build_login_scene.py; LXJ-775 needed
# it when ground_shading_ok changed and the stale module silently skipped the rebuild).
import importlib  # noqa: E402
for _module_name in ("replica_map_materials", "prepare_103_ground"):
    if _module_name in sys.modules:
        importlib.reload(sys.modules[_module_name])
import replica_map_materials as R  # noqa: E402 - pure imports; graph builder uses unreal
import prepare_103_ground as P  # noqa: E402

LEVEL = "/Game/Maps/L_CharMake"
TERRAIN_LABEL = "MX_LZ_103_TERRAIN"
MATERIAL_PATH = "/Game/Moxiang/M_LZ_103_GroundTile"
TEXTURE_NAMES = {
    "index": "T_LZ_103_GroundIndex",
    "atlas": "T_LZ_103_GroundAtlas",
    "macro": "T_LZ_103_GroundMacro",
    "shade": "T_LZ_103_GroundShade",
}


def log(text):
    unreal.log("[LingXuJie] CHARMAKE-GROUND: %s" % text)
    print(text)


def build_plan():
    ledger, encoded = P.bake()
    P.write(ledger, encoded)
    textures = {key: "/Game/Moxiang/" + TEXTURE_NAMES[key] for key in P.OUTPUT_KEYS}
    return ledger, {
        "materials": {"ground_textures": textures},
        "ground": {
            "files": {key: "Assets/Moxiang/tiles103/ground_103_%s.png" % key for key in P.OUTPUT_KEYS},
            "options": R.GROUND_TEXTURE_OPTIONS,
            "textures": textures,
            "cell_width": 256,
            "extent": 51200.0,
            "atlas": {"columns": P.ATLAS_COLUMNS},
            # UNLIT_GROUND (LXJ-741): the 103 tile/macro/shade textures already carry the
            # original client's baked ground lighting.  A DefaultLit material re-lights
            # them with our warm sun and renders dark orange at the login camera, so the
            # map-local material is built UNLIT (colour -> Emissive).  New-client local
            # mapping only; the fixed source assets and map 17's /Game/Replica master are
            # untouched.
            "unlit": True,
        },
    }


def main():
    ledger, plan = build_plan()
    R.MATERIAL_ROOT = "/Game/Moxiang"
    R.GROUND_TEX_DIR = "/Game/Moxiang"
    R.MASTER_GROUND = MATERIAL_PATH
    created_textures = 0
    for key in P.OUTPUT_KEYS:
        created_textures += R.ensure_ground_texture(plan, key)
    created_material = R.make_ground_material(plan)
    material = unreal.EditorAssetLibrary.load_asset(MATERIAL_PATH) if \
        unreal.EditorAssetLibrary.does_asset_exist(MATERIAL_PATH) else None
    if material is not None:
        try:
            if not material.get_editor_property("used_with_nanite"):
                material.set_editor_property("used_with_nanite", True)
                unreal.EditorAssetLibrary.save_loaded_asset(material)
        except Exception as error:  # noqa: BLE001
            log("could not set Nanite usage on %s: %s" % (MATERIAL_PATH, error))

    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    levels.load_level(LEVEL)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    terrain = None
    for actor in actors.get_all_level_actors():
        if actor.get_actor_label() == TERRAIN_LABEL:
            terrain = actor
            break
    failures = []
    if terrain is None:
        failures.append("terrain actor %s missing" % TERRAIN_LABEL)
    elif material is None:
        failures.append("material missing %s" % MATERIAL_PATH)
    else:
        component = terrain.get_component_by_class(unreal.StaticMeshComponent)
        component.set_material(0, material)
        saved = levels.save_current_level()
        log("terrain material set, level saved=%s" % saved)
        current = component.get_material(0)
        current_path = R.normalize_object_path(current.get_path_name()) if current else "none"
        if current_path != R.normalize_object_path(MATERIAL_PATH):
            failures.append("terrain material %s != %s" % (current_path, MATERIAL_PATH))
        used = R.material_texture_references(material)
        expected = {R.normalize_object_path(plan["materials"]["ground_textures"][key])
                    for key in P.OUTPUT_KEYS}
        if used != expected:
            failures.append("material textures %s != %s" % (sorted(str(x) for x in used), sorted(expected)))
    for key in P.OUTPUT_KEYS:
        path = plan["materials"]["ground_textures"][key]
        texture = unreal.EditorAssetLibrary.load_asset(path) if \
            unreal.EditorAssetLibrary.does_asset_exist(path) else None
        ok, why = R.texture_ok(texture, R.GROUND_TEXTURE_OPTIONS[key])
        if not ok:
            failures.append("%s texture bad: %s" % (key, why))
    log("ground: textures created=%d material created=%d tiles=%d cells=%d" % (
        created_textures, created_material, len(ledger["tiles"]),
        ledger["cell_width"] * ledger["cell_height"]))
    for failure in failures:
        log("GROUND_PROBLEM: %s" % failure)
    log("GROUND_BUILD: %s" % ("PASS" if not failures else "FAIL"))
    if not failures:
        os.makedirs(P.LEDGER_DIR, exist_ok=True)
        with open(os.path.join(P.LEDGER_DIR, "build.json"), "w", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps({
                "material": MATERIAL_PATH,
                "textures": plan["materials"]["ground_textures"],
                "terrain": TERRAIN_LABEL,
                "ground_ledger_sha256": ledger["files"]["index"]["sha256"],
            }, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    return 0 if not failures else 1


_EXIT_CODE = main()
if __name__ == "__main__":
    sys.exit(_EXIT_CODE)
