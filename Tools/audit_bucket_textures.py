"""Export every bucket's bound texture and its P1-era counterpart, so they can be compared offline.

Step 1 of the bucket texture audit. The engine python has no image library, so this only exports:
for each MX_LZ_* bucket, the texture its material instance actually binds, and the
/Game/Moxiang/Props/Textures/<slug> asset that the P1 materials used. Step 2
(Saved/scratch/compare_bucket_textures.py, harness python with Pillow) compares the pixels.

Writes Saved/scratch/bucket_textures/index.json with one row per bucket.
"""

import json
import os

import unreal

OUT_DIR = os.path.join(unreal.Paths.project_saved_dir(), "scratch", "bucket_textures")
os.makedirs(OUT_DIR, exist_ok=True)

ARCH = os.path.join(unreal.Paths.project_dir(), "Assets", "Moxiang", "ue_import", "17_arch.json")
with open(ARCH, encoding="utf-8") as handle:
    manifest = json.load(handle)

EXPORTER = unreal.TextureExporterPNG()


def export(texture, name):
    path = os.path.join(OUT_DIR, name + ".png")
    if os.path.exists(path):
        os.remove(path)
    task = unreal.AssetExportTask()
    task.object = texture
    task.filename = path
    task.automated = True
    task.replace_identical = True
    task.prompt = False
    task.exporter = EXPORTER
    try:
        unreal.Exporter.run_asset_export_task(task)
    except Exception as error:  # noqa: BLE001
        return None, "export failed: %s" % error
    if not os.path.exists(path):
        return None, "no file written"
    return path, None


def bound_texture(actor):
    """The BaseTex the bucket's material resolves to, or None."""
    component = actor.get_component_by_class(unreal.StaticMeshComponent)
    if component is None:
        return None
    material = component.get_editor_property("override_materials")[0] if \
        component.get_editor_property("override_materials") else None
    guard = 0
    while isinstance(material, unreal.MaterialInstance) and guard < 8:
        try:
            for value in material.get_editor_property("texture_parameter_values"):
                if str(value.parameter_info.name) == "BaseTex" and value.parameter_value:
                    return value.parameter_value
        except Exception:  # noqa: BLE001
            pass
        material = material.get_editor_property("parent")
        guard += 1
    return None


actors = {}
for actor in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    label = str(actor.get_actor_label())
    if label.startswith("MX_LZ_"):
        actors[label] = actor

rows = []
for entry in manifest.get("groups", []):
    label = entry.get("label")
    slug = entry.get("slug")
    actor = actors.get(label)
    if actor is None or not slug:
        rows.append({"label": label, "slug": slug, "error": "actor missing"})
        continue

    current = bound_texture(actor)
    if current is None:
        rows.append({"label": label, "slug": slug, "error": "no BaseTex bound"})
        continue
    current_file, current_error = export(current, label + "_now")

    p1 = unreal.EditorAssetLibrary.load_asset("/Game/Moxiang/Props/Textures/" + slug)
    p1_file = None
    p1_error = None
    if p1 is None:
        p1_error = "no Props/Textures asset"
    else:
        p1_file, p1_error = export(p1, label + "_p1")

    rows.append({
        "label": label,
        "slug": slug,
        "now": current.get_path_name(),
        "now_file": current_file,
        "now_error": current_error,
        "p1": p1.get_path_name() if p1 else None,
        "p1_file": p1_file,
        "p1_error": p1_error,
    })

index = os.path.join(OUT_DIR, "index.json")
with open(index, "w", encoding="utf-8") as handle:
    json.dump(rows, handle, indent=1)

exported = sum(1 for row in rows if row.get("now_file") and row.get("p1_file"))
print("buckets: %d | both sides exported: %d | index: %s" % (len(rows), exported, index))
for row in rows:
    if row.get("error") or row.get("now_error") or row.get("p1_error"):
        print("  %-22s %s" % (row["label"], row.get("error") or row.get("now_error") or row.get("p1_error")))
