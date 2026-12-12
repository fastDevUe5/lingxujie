"""LXJ-457 play smoke: can every imported replica USoundWave start an ActiveSound in a PIE world?

Run while PIE is active (MCP StartPIE), inside the editor:

    bash Tools/uepy.sh Tools/replica_play_smoke.py

Per ledger row: load_asset -> UGameplayStatics::SpawnSoundAtLocation(volume=0.0) -> the returned
UAudioComponent must report is_playing() == True -> stop() -> destroy its actor. Volume is 0 so the
owner's editor stays silent: this proves an ActiveSound is created, not that the sound is audible.

It deliberately does not claim anything about event mapping, looping, attenuation, SoundClass or the
cooked build - see Docs/REPLICA-ASSETS.md section 5.

Expected output:

  PIE_WORLD: /Game/Maps/UEDPIE_0_LingXuJie.LingXuJie   IS_GAME_WORLD: True
  PLAY_SOUNDS: 467/467   PLAY_FAILED: 0   PLAY_NOT_STARTED: 0   STOP_FAILED: 0
  PLAY_STATE_PLAYING: 467   AFTER_STOP_STOPPED: 467
  PLAY_VOLUME: 0.0 (silent, ActiveSound only)   PLAY_SECONDS: 0.02
  PLAY: PASS

Note: the spawned component's owner is the PIE WorldSettings actor in 5.8, so the loop destroys the
component (destroy_component) and never the owner.
"""

import os
import sys
import time

import unreal

_TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
# The editor keeps sys.modules across run_python calls; force fresh helper imports (gotcha #155).
sys.modules.pop("replica_wav_import", None)
import replica_wav_import as W  # noqa: E402

LOCAL = os.path.join(unreal.Paths.project_dir(), "Saved", "ReplicaSmoke")
FAILURES = os.path.join(LOCAL, "play_failures.jsonl")
VOLUME = 0.0
LOCATION = unreal.Vector(8950.0, -6200.0, 3900.0)
ROTATION = unreal.Rotator(0.0, 0.0, 0.0)


def log(message):
    print(message, flush=True)


def game_world():
    subsystem = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    return subsystem.get_game_world() if hasattr(subsystem, "get_game_world") else None


def record_failure(path, reason):
    os.makedirs(LOCAL, exist_ok=True)
    with open(FAILURES, "a", encoding="utf-8", newline="\n") as handle:
        handle.write('{"object_path": "%s", "reason": "%s"}\n' % (path, reason))


def main():
    world = game_world()
    if world is None:
        log("PIE_WORLD: NONE")
        log("PLAY: BLOCKED (start PIE first: Tools/mcp.py --toolset EditorToolset.EditorAppToolset "
            "--tool StartPIE --args-file Saved/scratch/pie_args.json)")
        return 2

    try:
        is_game = bool(world.is_game_world())
    except Exception:  # noqa: BLE001
        is_game = None
    world_name = world.get_path_name()
    log("PIE_WORLD: %s   IS_GAME_WORLD: %s   PIE_NAME_CHECK: %s"
        % (world_name, is_game, "UEDPIE_" in world_name))

    rows = W.read_jsonl(W.ASSETS)
    expected = len(rows)
    started = 0
    failed = 0
    not_started = 0
    stop_failed = 0
    state_playing = 0
    after_stop_stopped = 0
    began = time.time()

    for row in rows:
        path = row["object_path"]
        sound = unreal.load_asset(path)
        if sound is None:
            failed += 1
            record_failure(path, "LOAD_FAILED")
            continue
        component = unreal.GameplayStatics.spawn_sound_at_location(
            world, sound, LOCATION, ROTATION, VOLUME, 1.0, 0.0, None, None, True)
        if component is None:
            not_started += 1
            failed += 1
            record_failure(path, "COMPONENT_NULL")
            continue
        if not bool(component.is_playing()):
            not_started += 1
            failed += 1
            record_failure(path, "NOT_PLAYING")
        else:
            started += 1
            if component.get_play_state() == unreal.AudioComponentPlayState.PLAYING:
                state_playing += 1
        component.stop()
        if bool(component.is_playing()):
            stop_failed += 1
        elif component.get_play_state() == unreal.AudioComponentPlayState.STOPPED:
            after_stop_stopped += 1
        # The component is created on the PIE WorldSettings actor in 5.8, so destroy the component,
        # never its owner (destroying WorldSettings is not something a smoke test may do). Python
        # exposes the K2 wrapper, which takes the "caller" object as its single argument.
        component.destroy_component(component)

    elapsed = time.time() - began
    log("PLAY_SOUNDS: %d/%d   PLAY_FAILED: %d   PLAY_NOT_STARTED: %d   STOP_FAILED: %d"
        % (started, expected, failed, not_started, stop_failed))
    log("PLAY_STATE_PLAYING: %d   AFTER_STOP_STOPPED: %d" % (state_playing, after_stop_stopped))
    log("PLAY_VOLUME: %.1f (silent, ActiveSound only)   PLAY_SECONDS: %.2f" % (VOLUME, elapsed))
    ok = (started == expected and failed == 0 and stop_failed == 0
          and state_playing == expected and after_stop_stopped == expected)
    log("PLAY: %s" % ("PASS" if ok else "FAIL"))
    if failed and failed <= 5:
        log("  (first failures are listed above and in %s)" % FAILURES)
    return 0 if ok else 1


_exit_code = main()
if __name__ != "__mcp__":
    raise SystemExit(_exit_code)
