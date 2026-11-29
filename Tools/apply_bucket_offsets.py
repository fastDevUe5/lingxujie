"""Apply the small vertical nudges the owner signed off on for merged building buckets.

These buckets mix grounded and floating members, so a material-level conform cannot separate them
(see Docs/NEXT-SESSION.md 228). The owner's decision is to nudge the whole bucket instead; this keeps
that decision in one place so a rebuild cannot silently lose it.

That intent was not enough: this file only ran when someone remembered to exec it, so the first
rebuild that nobody watched dropped the nudge (2026-11-29, found by the manifest diff). It is now
called from build_level.py, so a rebuild reproduces it.

    exec(open(r"C:/Users/tk/Desktop/lingxujie/Tools/apply_bucket_offsets.py").read())
"""

import unreal

BUCKET_Z_CM = {
    # post-and-panel fences: the posts sat ~2 m above the terrain in the source data
    "MX_LZ_JP_PILLAR02": -18.0,
    "MX_LZ_JP_TABLE01": -18.0,
}


def main():
    subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    applied = 0
    for actor in subsystem.get_all_level_actors():
        offset = BUCKET_Z_CM.get(actor.get_actor_label())
        if offset is None:
            continue
        # Absolute, not relative: running this twice must not double the nudge.
        location = actor.get_actor_location()
        actor.set_actor_location(unreal.Vector(location.x, location.y, offset), False, False)
        applied += 1
    unreal.log("[LingXuJie] BUCKETS: applied %d signed-off vertical nudge(s)" % applied)
    return applied


if __name__ == "__main__":
    main()

