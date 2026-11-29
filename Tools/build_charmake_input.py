"""Build the character-creation Enhanced Input assets (official UInputAction + UInputMappingContext).

    bash Tools/uepy.sh Tools/build_charmake_input.py            # create/update and print the validation table

The build prints every mapping and flags null instanced modifiers/triggers, which is the failure mode when an
instanced subobject is not outered to the context (measured 2026-11-30: a transient-outered chord trigger
reloaded as null and Enhanced Input logged "Null input trigger detected").

Assets:
    /Game/Input/IA_Move            Axis2D   Up/Down/Left/Right
    /Game/Input/IA_Confirm         Boolean  Enter
    /Game/Input/IA_Cancel          Boolean  Escape
    /Game/Input/IA_Rotate          Axis2D   Mouse2D, chorded on IA_RotateModifier (RMB)
    /Game/Input/IA_RotateModifier  Boolean  RightMouseButton
    /Game/Input/IA_Zoom            Axis1D   MouseWheelAxis
    /Game/Input/IMC_CharMake       the context that maps the six actions

Official API: UInputAction / UInputMappingContext / FEnhancedActionKeyMapping
(EnhancedInput/Public/InputAction.h, InputMappingContext.h, EnhancedActionKeyMapping.h); the factories are
UInputAction_Factory and UInputMappingContext_Factory (EnhancedInput/Source/InputEditor).
"""

import os
import sys

import unreal

INPUT_DIR = "/Game/Input"
CONTEXT_PATH = "%s/IMC_CharMake" % INPUT_DIR


def log(text):
    unreal.log("[LingXuJie] INPUT-ASSETS: %s" % text)
    print(text)


def make_key(name):
    key = unreal.Key()
    key.set_editor_property("key_name", name)
    return key


def ensure_action(name, value_type):
    path = "%s/%s" % (INPUT_DIR, name)
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        action = unreal.EditorAssetLibrary.load_asset(path)
    else:
        action = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name, INPUT_DIR, unreal.InputAction, unreal.InputAction_Factory())
    action.set_editor_property("value_type", value_type)
    unreal.EditorAssetLibrary.save_loaded_asset(action)
    return action


def swizzle_y(context, name):
    # Instanced subobjects must be outered to the mapping context; a transient-outered object is dropped
    # on save and reloads as a null entry ("Null input trigger detected", measured 2026-11-30).
    modifier = unreal.new_object(unreal.InputModifierSwizzleAxis, context, name)
    modifier.set_editor_property("order", unreal.InputAxisSwizzle.YXZ)
    return modifier


def negate(context, name, x=False, y=False, z=False):
    modifier = unreal.new_object(unreal.InputModifierNegate, context, name)
    modifier.set_editor_property("x", x)
    modifier.set_editor_property("y", y)
    modifier.set_editor_property("z", z)
    return modifier


def chord(context, name, action):
    trigger = unreal.new_object(unreal.InputTriggerChordAction, context, name)
    trigger.set_editor_property("chord_action", action)
    return trigger


def build():
    actions = {
        "IA_Move": ensure_action("IA_Move", unreal.InputActionValueType.AXIS2D),
        "IA_Confirm": ensure_action("IA_Confirm", unreal.InputActionValueType.BOOLEAN),
        "IA_Cancel": ensure_action("IA_Cancel", unreal.InputActionValueType.BOOLEAN),
        "IA_Rotate": ensure_action("IA_Rotate", unreal.InputActionValueType.AXIS2D),
        "IA_RotateModifier": ensure_action("IA_RotateModifier", unreal.InputActionValueType.BOOLEAN),
        "IA_Zoom": ensure_action("IA_Zoom", unreal.InputActionValueType.AXIS1D),
    }

    if unreal.EditorAssetLibrary.does_asset_exist(CONTEXT_PATH):
        # Recreate rather than edit: the old asset may carry null instanced entries from an earlier build.
        unreal.EditorAssetLibrary.delete_asset(CONTEXT_PATH)

    context = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "IMC_CharMake", INPUT_DIR, unreal.InputMappingContext,
        unreal.InputMappingContext_Factory())

    mappings = []

    def add(action_name, key_name, modifiers=(), triggers=()):
        mapping = unreal.EnhancedActionKeyMapping()
        mapping.set_editor_property("action", actions[action_name])
        mapping.set_editor_property("key", make_key(key_name))
        mapping.set_editor_property("modifiers", list(modifiers))
        mapping.set_editor_property("triggers", list(triggers))
        mappings.append(mapping)

    # Move 2D: Up = +Y, Down = -Y, Right = +X, Left = -X.
    add("IA_Move", "Up", [swizzle_y(context, "MoveUpSwizzleY")])
    add("IA_Move", "Down", [swizzle_y(context, "MoveDownSwizzleY"),
                            negate(context, "MoveDownNegateY", y=True)])
    add("IA_Move", "Right")
    add("IA_Move", "Left", [negate(context, "MoveLeftNegateX", x=True)])
    add("IA_Confirm", "Enter")
    add("IA_Cancel", "Escape")
    # Rotate only while RMB is held: the official chord trigger, not a per-frame key poll.
    add("IA_Rotate", "Mouse2D",
        triggers=[chord(context, "RotateChord", actions["IA_RotateModifier"])])
    add("IA_RotateModifier", "RightMouseButton")
    add("IA_Zoom", "MouseWheelAxis")

    data = unreal.InputMappingContextMappingData()
    data.set_editor_property("mappings", mappings)
    context.set_editor_property("default_key_mappings", data)
    unreal.EditorAssetLibrary.save_loaded_asset(context)

    log("built %s with %d mapping(s)" % (CONTEXT_PATH, len(mappings)))
    report(context)


def report(context):
    data = context.get_editor_property("default_key_mappings")
    mappings = data.get_editor_property("mappings")
    log("%s has %d mapping(s)" % (context.get_name(), len(mappings)))
    problems = 0
    for mapping in mappings:
        action = mapping.get_editor_property("action")
        key = mapping.get_editor_property("key")
        modifiers = mapping.get_editor_property("modifiers")
        triggers = mapping.get_editor_property("triggers")
        log("  %-18s key=%-16s modifiers=%d triggers=%d"
            % (action.get_name() if action else "?",
               key.get_editor_property("key_name") if key else "?",
               len(modifiers), len(triggers)))
        for modifier in modifiers:
            if modifier is None:
                log("    ERROR: null modifier (transient outer? use unreal.new_object(..., context))")
                problems += 1
        for trigger in triggers:
            if trigger is None:
                log("    ERROR: null trigger (transient outer? use unreal.new_object(..., context))")
                problems += 1
            elif not trigger.get_editor_property("chord_action"):
                log("    ERROR: chord trigger has no chord_action")
                problems += 1
    return problems


def main(argv):
    if "--check" in argv:
        context = unreal.EditorAssetLibrary.load_asset(CONTEXT_PATH)
        if context is None:
            log("MISSING %s - run without --check" % CONTEXT_PATH)
            return 1
        return 1 if report(context) else 0
    build()
    return 0


# MCP run_python execs this file without __name__ == "__main__" (see build_charmake_table.py).
_EXIT_CODE = main(sys.argv[1:])
if __name__ == "__main__":
    sys.exit(_EXIT_CODE)
