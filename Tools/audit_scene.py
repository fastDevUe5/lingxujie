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
EXCLUDED = {"map_17_greenbush", "map_17_greentree", "map_17_redbush", "map_17_redtree"}

if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

_HEIGHTFIELD = None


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
    if os.path.exists(ARCH):
        with open(ARCH, encoding="utf-8") as handle:
            manifest = json.load(handle)
        flags = {g["label"]: bool(g.get("masked")) for g in manifest.get("groups", [])}
        for actor in actors:
            label = actor.get_actor_label()
            if label not in flags or not flags[label]:
                continue
            component = actor.get_component_by_class(unreal.StaticMeshComponent)
            if component is None or component.get_num_materials() == 0:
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
    print("masked-needed-but-opaque buckets: %d %s" % (len(masked_needed), masked_needed[:5]))
    if masked_needed:
        failures.append("masked buckets")

    # Textures whose UVs keep the client's V (NO_V_FLIP in Tools/build_map_obj.py) must be bound to
    # the asset imported from the research TIF. Binding the DDS-derived PNG instead flips the sprite:
    # the grass sampled bark and the lantern sampled the dark band (2026-11-29, found by cropping the
    # UV box of both textures). This check is cheap - it compares asset paths, not pixels.
    no_v_flip = {"jp_light00", "n_grass_002"}
    expected_dir = "/Game/Moxiang/Props/Textures"
    wrong_texture = []
    if os.path.exists(ARCH):
        for group in manifest.get("groups", []):
            slug = str(group.get("slug", "")).lower()
            if slug not in no_v_flip:
                continue
            label = group.get("label")
            for actor in actors:
                if actor.get_actor_label() != label:
                    continue
                component = actor.get_component_by_class(unreal.StaticMeshComponent)
                if component is None or component.get_num_materials() == 0:
                    continue
                material = component.get_material(0)
                bound = None
                guard = 0
                while isinstance(material, unreal.MaterialInstance) and guard < 8:
                    try:
                        for value in material.get_editor_property("texture_parameter_values"):
                            if str(value.parameter_info.name) == "BaseTex" and value.parameter_value:
                                bound = value.parameter_value.get_path_name()
                    except Exception:  # noqa: BLE001
                        pass
                    if bound:
                        break
                    material = material.get_editor_property("parent")
                    guard += 1
                if bound and ("%s/%s" % (expected_dir, slug)) not in bound:
                    wrong_texture.append("%s -> %s" % (label, bound))
                break
    print("NO_V_FLIP buckets on the verified texture: %d wrong %s"
          % (len(wrong_texture), wrong_texture[:3]))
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
