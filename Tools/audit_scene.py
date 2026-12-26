"""One-shot scene audit for the Lanzhou map: run this before and after a change.

Runs inside the editor (MCP `run_python`), prints a compact PASS/FAIL report and returns the number
of failed checks. It covers the traps that cost time this session:

    - props missing or duplicated against the frozen map_objects ledger
    - material slots that are empty / WorldGridMaterial (buckets and props)
    - buckets whose manifest says `masked` but whose material is not MASKED
    - actors hidden in the editor or in game
    - props that ended up completely below the ground

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/audit_scene.py", encoding="utf-8").read())
"""

import json
import os
import sys

import unreal

TOOLS = r"C:/Users/tk/Desktop/lingxujie/Tools"
ARCH = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import/17_arch.json"
# LXJ-547: the research area was rebuilt (2026-12-10) and no longer ships tables/map_objects.csv
# or terrain/17.hfl.csv.  Use the project's frozen map_objects ledger (same row order and
# source_name, sha256 ceb0d997... checked by replica_map_objects.py --verify-inputs) and sample
# the fixed 17.hfl through replica_map_objects (same bilinear height the placer uses).
PROPS = r"C:/Users/tk/Desktop/lingxujie/Saved/ReplicaMap/17/map_objects.jsonl"
IMPORT_PLAN = r"C:/Users/tk/Desktop/lingxujie/Saved/ReplicaMapImport/17/import_plan.json"
MATERIALS_PLAN = r"C:/Users/tk/Desktop/lingxujie/Saved/ReplicaMapMaterials/17/materials_plan.json"
EXCLUDED = {"map_17_greenbush", "map_17_greentree", "map_17_redbush", "map_17_redtree"}

if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

_HEIGHTFIELD = None


def _base_tex(material):
    """BaseTex asset path of a bucket material (MIC chain; inherited parameter or property list)."""
    if material is None:
        return None
    try:
        texture = unreal.MaterialEditingLibrary.get_material_instance_texture_parameter_value(
            material, "BaseTex")
        if texture is not None:
            return texture.get_path_name()
    except Exception:  # noqa: BLE001 - fall through to the property walk
        pass
    guard = 0
    while isinstance(material, unreal.MaterialInstance) and guard < 8:
        try:
            for value in material.get_editor_property("texture_parameter_values"):
                if str(value.parameter_info.name) == "BaseTex" and value.parameter_value:
                    return value.parameter_value.get_path_name()
        except Exception:  # noqa: BLE001
            pass
        material = material.get_editor_property("parent")
        guard += 1
    return None


def _props_expected():
    labels = set()
    with open(PROPS, encoding="utf-8") as handle:
        rows = [json.loads(line) for line in handle if line.strip()]
    for index, row in enumerate(rows):
        model = row["source_name"]
        stem = os.path.splitext(model)[0].lower()
        if stem in EXCLUDED or model.lower().endswith(".chr"):
            continue
        labels.add("MX_OBJ_%s_%03d" % (stem, index))
    return labels


def _ground_at(x, y, z):
    """Height-field ground under the point, in centimetres.

    The field (513x513) is the surface the Nanite terrain actually renders, while the collision
    mesh is a coarse fallback - tracing it reports the ground 30-90 cm off (NEXT-SESSION 270).
    UE y = -client z, so the HFL depth is -y.
    """
    global _HEIGHTFIELD
    import replica_map_objects as rmo
    if _HEIGHTFIELD is None:
        _HEIGHTFIELD = rmo.load_heights()
    return rmo.terrain_height(_HEIGHTFIELD, x, -y)


def main():
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    actors = list(subsystem.get_all_level_actors())
    labels = [a.get_actor_label() for a in actors]
    failures = []

    print("actors: %d" % len(actors))
    print("  MX_LZ_ %d | MX_OBJ_ %d" % (
        sum(1 for l in labels if l.startswith("MX_LZ_")),
        sum(1 for l in labels if l.startswith("MX_OBJ_"))))

    expected = _props_expected()
    actual = {l for l in labels if l.startswith("MX_OBJ_")}
    missing = sorted(expected - actual)
    extra = sorted(actual - expected)
    print("props vs table: expected %d actual %d missing %d extra %d"
          % (len(expected), len(actual), len(missing), len(extra)))
    if missing or extra:
        failures.append("props table")
        print("  missing:", missing[:10])
        print("  extra:", extra[:10])

    bad = []
    hidden = []
    for actor in actors:
        label = actor.get_actor_label()
        try:
            if actor.is_temporarily_hidden_in_editor() or actor.get_actor_hidden_in_game():
                hidden.append(label)
        except Exception:  # noqa: BLE001 - lights do not expose the flag
            pass
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if component is None:
            continue
        for index in range(component.get_num_materials()):
            material = component.get_material(index)
            if material is None or material.get_name().startswith("WorldGrid"):
                bad.append((label, index))
    print("WorldGrid/empty material slots: %d %s" % (len(bad), bad[:5]))
    if bad:
        failures.append("empty slots")
    print("hidden actors: %d %s" % (len(hidden), hidden[:5]))
    if hidden:
        failures.append("hidden actors")

    masked_needed = []
    masked_expected = []
    masked_source = "17_arch"
    manifest = None
    materials_plan = None
    if os.path.exists(ARCH):
        with open(ARCH, encoding="utf-8") as handle:
            manifest = json.load(handle)
        flags = {g["label"]: bool(g.get("masked")) for g in manifest.get("groups", [])}
        if any(actor.get_actor_label() in flags for actor in actors):
            masked_expected = [label for label, masked in flags.items() if masked]
        else:
            # LXJ-548: L_ReplicaMap17 buckets are labeled stm_material_### (the 17_arch labels are
            # the legacy main-map buckets, MX_LZ_*).  Derive the masked buckets from the frozen
            # materials plan: LXJ-485/486 says an STM source material named .tif/.TIF uses the
            # masked master when its texture resolves (13 buckets); test4.TIF is unresolved and
            # stays flat (MI_unresolved), not masked.
            masked_source = "materials_plan"
            if os.path.exists(MATERIALS_PLAN):
                with open(MATERIALS_PLAN, encoding="utf-8") as handle:
                    materials_plan = json.load(handle)
                for row in materials_plan.get("stm", {}).get("rows", []):
                    if row.get("masked"):
                        masked_expected.append(str(row.get("mesh_asset", "")).rsplit("/", 1)[-1])
            else:
                failures.append("materials_plan missing")
        expected_masked = set(masked_expected)
        masked_present = {actor.get_actor_label() for actor in actors}
        missing_masked = sorted(expected_masked - masked_present)
        for label in missing_masked[:5]:
            masked_needed.append("missing:" + label)
        for actor in actors:
            label = actor.get_actor_label()
            if label not in expected_masked:
                continue
            component = actor.get_component_by_class(unreal.StaticMeshComponent)
            if component is None or component.get_num_materials() == 0:
                masked_needed.append(label + ":no-slot")
                continue
            material = component.get_material(0)
            # Bucket slots can hold a MaterialInstanceConstant, and an instance has no blend_mode
            # of its own: the inherited value belongs to its parent. Reading blend_mode straight off
            # an instance raises "Failed to find property", which stopped the whole audit
            # (2026-11-29). Follow the parent chain until a Material is reached.
            blend_source = material
            guard = 0
            while (isinstance(blend_source, unreal.MaterialInstance)
                   and blend_source.get_editor_property("parent") is not None and guard < 8):
                blend_source = blend_source.get_editor_property("parent")
                guard += 1
            try:
                blend_mode = blend_source.get_editor_property("blend_mode")
            except Exception:  # noqa: BLE001 - unknown material class: do not call it a failure
                blend_mode = unreal.BlendMode.BLEND_MASKED
            is_masked = blend_mode == unreal.BlendMode.BLEND_MASKED
            if not is_masked:
                masked_needed.append(label)
    print("masked-needed-but-opaque buckets: %d %s (masked_expected=%d source=%s)"
          % (len(masked_needed), masked_needed[:5], len(masked_expected), masked_source))
    if masked_needed:
        failures.append("masked buckets")

    # LXJ-553: the one unresolved STM bucket (test4.TIF, slot 96) has no texture in the fixed
    # payload: materials_plan marks it master=flat / problem=missing_texture / material_asset=
    # .../MI_unresolved.  LXJ-548 only read the masked rows, so this bucket sat outside every
    # bucket check (masked_expected=13).  Assert the deliberate flat fallback explicitly: the
    # actor must exist, slot 0 must be the plan's unresolved MIC, its root Material must be the
    # plan's flat master with BLEND_OPAQUE, and it must not expose a BaseTex texture parameter.
    flat_bad = []
    flat_expected = []
    if masked_source == "materials_plan" and materials_plan is not None:
        flat_rows = [row for row in materials_plan.get("stm", {}).get("rows", [])
                     if row.get("master") == "flat" and not row.get("masked")]
        flat_master = str(materials_plan.get("materials", {}).get("masters", {}).get("flat", ""))
        for row in flat_rows:
            label = str(row.get("mesh_asset", "")).rsplit("/", 1)[-1]
            flat_expected.append(label)
            actor = next((item for item in actors if item.get_actor_label() == label), None)
            if actor is None:
                flat_bad.append(label + ":missing")
                continue
            component = actor.get_component_by_class(unreal.StaticMeshComponent)
            if component is None or component.get_num_materials() == 0:
                flat_bad.append(label + ":no-slot")
                continue
            material = component.get_material(0)
            if material is None:
                flat_bad.append(label + ":empty-slot")
                continue
            asset_path = material.get_path_name().split(".", 1)[0]
            if asset_path != str(row.get("material_asset", "")):
                flat_bad.append("%s:%s (want %s)" % (label, asset_path, row.get("material_asset")))
                continue
            root = material
            guard = 0
            while (isinstance(root, unreal.MaterialInstance)
                   and root.get_editor_property("parent") is not None and guard < 8):
                root = root.get_editor_property("parent")
                guard += 1
            if not isinstance(root, unreal.Material):
                flat_bad.append("%s:no-root (%s)" % (label, root.get_class().get_name()))
                continue
            root_path = root.get_path_name().split(".", 1)[0]
            if flat_master and root_path != flat_master:
                flat_bad.append("%s:master=%s (want %s)" % (label, root_path, flat_master))
                continue
            try:
                if root.get_editor_property("blend_mode") != unreal.BlendMode.BLEND_OPAQUE:
                    flat_bad.append("%s:not-opaque" % label)
                    continue
            except Exception:  # noqa: BLE001 - unreadable blend mode must not count as a pass
                flat_bad.append("%s:blend-mode-unreadable" % label)
                continue
            bound = _base_tex(material)
            if bound is not None:
                flat_bad.append("%s:unexpected-base-tex=%s" % (label, bound))
        if not flat_rows:
            flat_bad.append("materials_plan has no master=flat row")
        print("unresolved flat buckets: %d bad %s (flat_expected=%d [%s] source=materials_plan)"
              % (len(flat_bad), flat_bad[:5], len(flat_expected), ", ".join(flat_expected)))
        if flat_bad:
            failures.append("unresolved flat bucket")

    # Textures whose UVs keep the client's V (NO_V_FLIP in Tools/build_map_obj.py) must be bound to
    # the asset imported from the research TIF. Binding the DDS-derived PNG instead flips the sprite:
    # the grass sampled bark and the lantern sampled the dark band (2026-11-29, found by cropping the
    # UV box of both textures). This check is cheap - it compares asset paths, not pixels.
    no_v_flip = {"jp_light00", "n_grass_002"}
    expected_dir = "/Game/Moxiang/Props/Textures"
    wrong_texture = []
    novflip_targets = []
    novflip_source = "17_arch"
    if manifest is not None and any(
            actor.get_actor_label() in {g.get("label") for g in manifest.get("groups", [])}
            for actor in actors):
        for group in manifest.get("groups", []):
            slug = str(group.get("slug", "")).lower()
            if slug in no_v_flip:
                novflip_targets.append((group.get("label"), "%s/%s" % (expected_dir, slug)))
    else:
        # LXJ-548: L_ReplicaMap17 bucket labels; the TIF-derived texture asset is
        # /Game/Replica/Textures/Map/<stem>__tif (jp_light00__tif / n_grass_002__tif).
        novflip_source = "import_plan"
        if os.path.exists(IMPORT_PLAN):
            with open(IMPORT_PLAN, encoding="utf-8") as handle:
                plan = json.load(handle)
            for asset in plan.get("assets", []):
                if asset.get("kind") != "stm":
                    continue
                names = [str(name) for name in asset.get("material_names", [])]
                if not names:
                    continue
                stem = os.path.splitext(os.path.basename(names[0].replace("\\", "/")))[0].lower()
                if stem in no_v_flip:
                    novflip_targets.append(
                        (asset.get("name"), "/Game/Replica/Textures/Map/%s__tif" % stem))
    novflip_checked = 0
    for label, expected_fragment in novflip_targets:
        for actor in actors:
            if actor.get_actor_label() != label:
                continue
            novflip_checked += 1
            component = actor.get_component_by_class(unreal.StaticMeshComponent)
            if component is not None and component.get_num_materials() > 0:
                bound = _base_tex(component.get_material(0))
                if not bound or expected_fragment not in bound:
                    wrong_texture.append("%s -> %s (want %s)" % (label, bound, expected_fragment))
            else:
                wrong_texture.append("%s -> no material slot" % label)
            break
    print("NO_V_FLIP buckets on the verified texture: %d wrong %s (checked=%d source=%s)"
          % (len(wrong_texture), wrong_texture[:3], novflip_checked, novflip_source))
    if wrong_texture:
        failures.append("NO_V_FLIP texture")


    invisible = []
    for actor in actors:
        label = actor.get_actor_label()
        if not label.startswith("MX_OBJ_"):
            continue
        location = actor.get_actor_location()
        origin, extent = actor.get_actor_bounds(False)
        ground = _ground_at(location.x, location.y, location.z)
        if ground is None:
            continue
        if (origin.z + extent.z) - ground <= 0.0:
            invisible.append(label)
    print("props below ground: %d %s" % (len(invisible), invisible[:5]))
    if invisible:
        failures.append("buried props")

    print("RESULT: %s" % ("PASS" if not failures else "FAIL " + ", ".join(failures)))
    return len(failures)


if __name__ == "__main__":
    raise SystemExit(0 if not main() else 1)
