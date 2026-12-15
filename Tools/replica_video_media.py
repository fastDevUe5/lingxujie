"""State holder for the LXJ-463 media probe (kept in sys.modules across run_python calls).

UE's media player opens asynchronously and only becomes ready when the game thread ticks, so a
single run_python call cannot both open and observe the result. This module keeps the player and
source objects alive between calls (the editor keeps sys.modules); no asset is created.
"""

import unreal

PLAYER = None
SOURCE = None
PATH = None


def ensure_objects(path):
    global PLAYER, SOURCE, PATH
    if PLAYER is None:
        PLAYER = unreal.new_object(unreal.MediaPlayer)
    if SOURCE is None or PATH != path:
        SOURCE = unreal.new_object(unreal.FileMediaSource)
        SOURCE.set_editor_property("file_path", path)
        SOURCE.set_editor_property("precache_file", False)
        PATH = path
    return PLAYER, SOURCE


def open_source(path):
    player, source = ensure_objects(path)
    opened = bool(player.open_source(source))
    return player, opened


def duration_seconds():
    if PLAYER is None:
        return None
    try:
        parts = PLAYER.get_duration().to_dict()
        return (parts["days"] * 86400 + parts["hours"] * 3600 + parts["minutes"] * 60
                + parts["seconds"] + parts["milliseconds"] / 1000.0)
    except Exception:  # noqa: BLE001 - empty/invalid duration
        return None


def time_seconds():
    if PLAYER is None:
        return None
    try:
        parts = PLAYER.get_time().to_dict()
        return (parts["days"] * 86400 + parts["hours"] * 3600 + parts["minutes"] * 60
                + parts["seconds"] + parts["milliseconds"] / 1000.0)
    except Exception:  # noqa: BLE001
        return None


def video_dimensions():
    if PLAYER is None:
        return None
    try:
        point = PLAYER.get_video_track_dimensions(0, 0)
        return (int(point.x), int(point.y))
    except Exception:  # noqa: BLE001
        return None
