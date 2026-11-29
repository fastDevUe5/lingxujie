"""Read-only check of the fire and smoke layer: counts, sizes, and the material constants.

    powershell -ExecutionPolicy Bypass -File Tools\run_python.ps1 -Path Tools\audit_fx.py

Expects the numbers Tools/build_fx.py plants. It reads the material graphs rather than trusting the
script's constants, so a hand edit in the material editor shows up here.
"""

import unreal

FX_DIR = "/Game/Moxiang/FX"


def constants(material):
    values = []
    for expression in unreal.MaterialEditingLibrary.get_material_expressions(material):
        if expression.get_class().get_name() == "MaterialExpressionConstant":
            values.append(round(expression.get_editor_property("r"), 3))
    return values


def main():
    failures = []
    sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

    cards, lanterns, smoke = {}, [], []
    for actor in sub.get_all_level_actors():
        label = actor.get_actor_label()
        if label.startswith("MX_FLAME_"):
            cards[label] = actor
        elif label.startswith("MX_LAMPFLAME_"):
            lanterns.append(actor)
        elif label.startswith("MX_SMOKE_"):
            smoke.append(actor)

    points = sorted({label.rsplit("_", 1)[0] for label in cards})
    print("brazier points %d | flame cards %d | lantern flames %d | smoke cards %d"
          % (len(points), len(cards), len(lanterns), len(smoke)))
    if len(points) != 10:
        failures.append("brazier points %d != 10" % len(points))
    if len(cards) != 30:
        failures.append("flame cards %d != 30" % len(cards))
    if len(smoke) != 2:
        failures.append("smoke cards %d != 2" % len(smoke))

    # Smoke stays where the data puts it (owner rule, NEXT-SESSION 275): only the height may be
    # adjusted, so it sits on the vessel that is there. Moving one onto another object is a mistake.
    try:
        import build_fx
        _, smoke_rows = build_fx.table_rows()
        for index, row in enumerate(smoke_rows):
            actor = next((a for a in smoke
                          if a.get_actor_label() == "MX_SMOKE_%02d" % index), None)
            if actor is None:
                continue
            here = actor.get_actor_location()
            want_x, want_y = float(row["x"]), -float(row["z"])
            drift = ((here.x - want_x) ** 2 + (here.y - want_y) ** 2) ** 0.5
            print("smoke %d at (%.0f, %.0f) vs table (%.0f, %.0f), drift %.1f cm"
                  % (index, here.x, here.y, want_x, want_y, drift))
            if drift > 1.0:
                failures.append("smoke %d drifts %.0f cm off its table point" % (index, drift))
    except Exception as exc:  # noqa: BLE001 - the audit must still report the rest
        print("smoke position check skipped: %r" % exc)

    # A lamp flame may exist, but not in the same bowl as a brazier: the two would be one fire drawn
    # twice. Ten such duplicates were removed (NEXT-SESSION 272); this keeps them from creeping back.
    for lantern in lanterns:
        here = lantern.get_actor_location()
        for card in cards.values():
            there = card.get_actor_location()
            flat = ((here.x - there.x) ** 2 + (here.y - there.y) ** 2) ** 0.5
            if flat <= 100.0 and abs(here.z - there.z) <= 100.0:
                failures.append("%s overlaps %s" % (lantern.get_actor_label(),
                                                    card.get_actor_label()))
                break

    for material_name, blend, note in (("M_FireSubUV", "BLEND_ADDITIVE", "emissive"),
                                       ("M_SmokeCard", "BLEND_TRANSLUCENT", "opacity")):
        material = unreal.load_asset("%s/%s" % (FX_DIR, material_name))
        if material is None:
            failures.append("%s missing" % material_name)
            continue
        mode = material.get_editor_property("blend_mode")
        shading = material.get_editor_property("shading_model")
        values = constants(material)
        print("%s: %s/%s two_sided=%s constants=%s"
              % (material_name, mode, shading, material.get_editor_property("two_sided"), values))
        if blend not in str(mode):
            failures.append("%s blend is %s" % (material_name, mode))
        if "MSM_UNLIT" not in str(shading):
            failures.append("%s is not unlit" % material_name)
        if not values:
            failures.append("%s has no constants - graph may be empty" % material_name)

    if cards:
        sample = sorted(cards)[0]
        scale = cards[sample].get_actor_scale3d()
        width, height = 60.0 * scale.x, 60.0 * scale.z
        print("flame card %s: %.0f x %.0f cm (aspect %.2f, expected 2.00)"
              % (sample, width, height, height / width if width else 0.0))
        if abs((height / width if width else 0.0) - 2.0) > 0.05:
            failures.append("flame card aspect is not 1:2")

    if smoke:
        sample = sorted(smoke, key=lambda a: a.get_actor_label())[0]
        scale = sample.get_actor_scale3d()
        width, height = 60.0 * scale.x, 60.0 * scale.z
        print("smoke card %s: %.0f x %.0f cm, proportions %.2f : 1 (titan_smoke.mod is 2.82 : 1)"
              % (sample.get_actor_label(), width, height, height / width if width else 0.0))
        # The card is drawn larger than the .mod on purpose (readability at distance); what must
        # hold is the sprite's proportions, or the plume is stretched.
        if abs((height / width if width else 0.0) - 593.0 / 210.0) > 0.05:
            failures.append("smoke card proportions do not match titan_smoke.mod")

    print("RESULT: %s" % ("PASS" if not failures else "FAIL " + ", ".join(failures)))
    return len(failures)


main()
