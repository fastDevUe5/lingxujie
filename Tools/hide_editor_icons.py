"""Hide the editor-only icons actor classes draw on top of the scene.

A NiagaraActor carries a BillboardComponent ("Sprite") plus an ArrowComponent; a light actor
carries a BillboardComponent as well. None of them is rendering - the effect comes from the Niagara
component, the light from the light component - but CaptureViewport draws them, so the acceptance
screenshots showed a grey sphere with a green arrow over every brazier and a light bulb over every
data light. Hiding them changes nothing in PIE.

    # inside the editor
    import sys; sys.path.insert(0, r"C:/Users/tk/Desktop/lingxujie/Tools")
    import hide_editor_icons
    hide_editor_icons.hide()                      # MX_NFIRE_* + MX_LIGHT_*
    hide_editor_icons.hide(('MX_NFIRE',))         # only the NiagaraActors
"""

import unreal

DEFAULT_PREFIXES = ("MX_NFIRE", "MX_LIGHT")
ICON_CLASSES = ("BillboardComponent", "ArrowComponent")


def hide(prefixes=DEFAULT_PREFIXES):
    """Turn off the icon components on every actor whose label starts with one of the prefixes.

    Returns the number of components switched off, so a caller can log something verifiable.
    """
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    hidden = 0
    for actor in subsystem.get_all_level_actors():
        label = actor.get_actor_label()
        if not any(label.startswith(prefix) for prefix in prefixes):
            continue
        for component in actor.get_components_by_class(unreal.ActorComponent):
            if component.get_class().get_name() in ICON_CLASSES:
                component.set_visibility(False)
                hidden += 1
    unreal.log("[LingXuJie] icons: hid %d editor icon components for %s"
               % (hidden, ", ".join(prefixes)))
    return hidden


def main():
    print("hid %d icon components" % hide())


if __name__ == "__main__":
    main()
