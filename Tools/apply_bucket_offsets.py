"""Apply the small vertical nudges the owner signed off on for merged building buckets.

These buckets mix grounded and floating members, so a material-level conform cannot separate them
(see Docs/NEXT-SESSION.md 228). The owner's decision is to nudge the whole bucket instead; this keeps
that decision in one place so a rebuild cannot silently lose it.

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
        location = actor.get_actor_location()
        actor.set_actor_location(unreal.Vector(location.x, location.y, offset), False, False)
        applied += 1
    print("bucket offsets applied: %d" % applied)


main()
