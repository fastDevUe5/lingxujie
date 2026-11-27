"""Give the imported building meshes their textures.

The architecture OBJs import without materials, so every building renders grey. Each OBJ names its
material library (`mtllib`) and each library maps `newmtl` to a `map_Kd` texture; this reads that
chain, creates the same kind of masked material the props use, and assigns it to the actor's slots.

Run inside the editor:

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/paint_buildings.py", encoding="utf-8").read())
"""

import os
import sys

import unreal

TOOLS = r"C:/Users/tk/Desktop/lingxujie/Tools"
STUDY = r"C:/Users/tk/Desktop/moxiang-study"
ARCH = r"C:/Users/tk/Desktop/lingxujie/Assets/Moxiang/ue_import"
MESH_SOURCE = os.path.join(STUDY, "stm_exact")

if TOOLS not in sys.path:
    sys.path.insert(0, TOOLS)

import place_objects as po


def texture_map():
    """{slug: texture} from the architecture manifest the builder wrote."""
    import json

    path = os.path.join(ARCH, "17_arch.json")
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    groups = data.get("groups", data if isinstance(data, list) else [])
    return {str(item.get("slug", "")).lower(): item.get("texture") for item in groups}


MANIFEST = texture_map()


def textures_for(stem):
    """Textures a building's OBJ references, in material order."""
    if stem in MANIFEST and MANIFEST[stem]:
        return [MANIFEST[stem]]
    obj_path = os.path.join(ARCH, "17_arch_%s.obj" % stem)
    if not os.path.exists(obj_path):
        return []
    libraries = []
    with open(obj_path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if line.startswith("mtllib "):
                libraries.append(line.split(None, 1)[1].strip())
    found = []
    for library in libraries:
        path = os.path.join(MESH_SOURCE, library)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if line.strip().lower().startswith("map_kd "):
                    name = line.split(None, 1)[1].strip()
                    if name not in found:
                        found.append(name)
    return found


def main():
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    painted = 0
    skipped = 0
    for actor in subsystem.get_all_level_actors():
        label = actor.get_actor_label()
        if not label.startswith("MX_LZ_"):
            continue
        stem = label[len("MX_LZ_"):].lower()
        component = actor.get_component_by_class(unreal.StaticMeshComponent)
        if component is None:
            skipped += 1
            continue
        names = textures_for(stem)
        if not names:
            skipped += 1
            continue
        for slot in range(component.get_num_materials()):
            texture = names[slot] if slot < len(names) else names[0]
            material = po._ensure_texture_material(texture, "building")
            if material is not None:
                component.set_material(slot, material)
        painted += 1
    print("buildings painted: %d, skipped: %d" % (painted, skipped))


main()
