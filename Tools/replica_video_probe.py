"""LXJ-463 spike: can Windows Media Foundation open the fixed MPEG-1 program stream?

Modes (Saved/ReplicaVideo/command.json): open, query, play, close.
This script only decides.  It does not build a custom frame player and does not transcode.
"""

import hashlib
import json
import os
import sys

import unreal

_TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

COMMAND = os.path.join(unreal.Paths.project_dir(), "Saved", "ReplicaVideo", "command.json")
_mode_for_import = "query"
if os.path.exists(COMMAND):
    try:
        with open(COMMAND, encoding="utf-8-sig") as _handle:
            _mode_for_import = json.load(_handle).get("mode", "query")
    except (OSError, json.JSONDecodeError):
        pass
if _mode_for_import in ("open", "control", "mpeg", "mp4"):
    # A fresh open needs the current module code; query/play/close must keep the cached player.
    sys.modules.pop("replica_video_media", None)

# Do NOT pop the module on query/play/close: it holds the MediaPlayer between run_python calls.
import replica_video_media as M  # noqa: E402

RESEARCH_ROOT = r"C:\Users\tk\Desktop\moxiang-study"
VIDEO = os.path.join(RESEARCH_ROOT, "client", "Image", "Movie", "Intro.avi")
VIDEO_SHA256 = "52b7c098a65b736f0209466bacd1ecce56cf6da25cbbe790fa8a8bef6ec3ffa9"
LOCAL_ROOT = os.path.join(unreal.Paths.project_dir(), "Saved", "ReplicaVideo")
COMMAND = os.path.join(LOCAL_ROOT, "command.json")


def log(message):
    print(message, flush=True)


def read_mode():
    if os.path.exists(COMMAND):
        try:
            with open(COMMAND, encoding="utf-8-sig") as handle:
                return json.load(handle).get("mode", "query")
        except (OSError, json.JSONDecodeError):
            pass
    return "query"


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def mode_open():
    os.makedirs(LOCAL_ROOT, exist_ok=True)
    if not os.path.isfile(VIDEO):
        log("VIDEO_SOURCE: missing")
        log("VIDEO_MEDIA: UNSUPPORTED")
        return 1
    digest = sha256_file(VIDEO)
    log("VIDEO_SOURCE: %d bytes sha256=%s" % (os.path.getsize(VIDEO), digest))
    if digest != VIDEO_SHA256:
        log("VIDEO_MEDIA: BLOCKED (source hash differs)")
        return 1
    player, opened = M.open_source(VIDEO.replace("\\", "/"))
    log("MEDIA_OPEN: %s" % ("true" if opened else "false"))
    log("MEDIA_PLAYER: %s" % player.get_name())
    return 0


def mode_control():
    """Control: open a plain PCM WAV through the same FileMediaSource path."""
    control = os.path.join(LOCAL_ROOT, "control.wav")
    if not os.path.isfile(control):
        log("CONTROL_SOURCE: missing")
        return 1
    player, opened = M.open_source(control.replace("\\", "/"))
    log("CONTROL_OPEN: %s" % ("true" if opened else "false"))
    return 0


def mode_mpeg():
    """Control 2: same bytes with an .mpg extension, in case WMF selects by suffix."""
    candidate = os.path.join(LOCAL_ROOT, "Intro.mpg")
    if not os.path.isfile(candidate):
        log("MPEG_SOURCE: missing")
        return 1
    if sha256_file(candidate) != VIDEO_SHA256:
        log("MPEG_SOURCE: hash differs")
        return 1
    player, opened = M.open_source(candidate.replace("\\", "/"))
    log("MPEG_OPEN: %s" % ("true" if opened else "false"))
    return 0


def mode_mp4():
    """Follow-up spike: a derived H.264/AAC MP4 (local, not an asset) through the same path."""
    candidate = os.path.join(LOCAL_ROOT, "transcode", "Intro.h264.mp4")
    if not os.path.isfile(candidate):
        log("MP4_SOURCE: missing")
        return 1
    log("MP4_SOURCE: %d bytes sha256=%s" % (os.path.getsize(candidate), sha256_file(candidate)))
    player, opened = M.open_source(candidate.replace("\\", "/"))
    log("MP4_OPEN: %s" % ("true" if opened else "false"))
    return 0


def mode_query():
    player = M.PLAYER
    if player is None:
        log("MEDIA_STATE: no player (run mode=open first)")
        log("VIDEO_MEDIA: UNSUPPORTED")
        return 1
    ready = bool(player.is_ready())
    playing = bool(player.is_playing())
    log("MEDIA_READY: %s" % ("true" if ready else "false"))
    log("MEDIA_PLAYING: %s" % ("true" if playing else "false"))
    log("MEDIA_ERROR: %s" % ("true" if player.has_error() else "false"))
    log("MEDIA_URL: %s" % player.get_url())
    log("MEDIA_DURATION: %s" % M.duration_seconds())
    log("MEDIA_TIME: %s" % M.time_seconds())
    video_tracks = int(player.get_num_tracks(unreal.MediaPlayerTrack.VIDEO))
    audio_tracks = int(player.get_num_tracks(unreal.MediaPlayerTrack.AUDIO))
    log("MEDIA_TRACKS: video=%d audio=%d" % (video_tracks, audio_tracks))
    log("MEDIA_VIDEO: %s" % (M.video_dimensions(),))
    log("VIDEO_MEDIA: %s" % ("SUPPORTED" if ready and video_tracks > 0 else "UNSUPPORTED"))
    return 0


def mode_play():
    player = M.PLAYER
    if player is None or not player.is_ready():
        log("MEDIA_PLAY: BLOCKED (player not ready)")
        return 1
    player.set_looping(False)
    log("MEDIA_PLAY: %s" % ("true" if player.play() else "false"))
    log("MEDIA_PLAYING: %s" % ("true" if player.is_playing() else "false"))
    return 0


def mode_close():
    if M.PLAYER is not None:
        M.PLAYER.close()
    log("MEDIA_CLOSE: done")
    return 0


def main():
    mode = read_mode()
    if mode == "open":
        return mode_open()
    if mode == "control":
        return mode_control()
    if mode == "mpeg":
        return mode_mpeg()
    if mode == "mp4":
        return mode_mp4()
    if mode == "query":
        return mode_query()
    if mode == "play":
        return mode_play()
    if mode == "close":
        return mode_close()
    log("UNKNOWN MODE: %r" % mode)
    return 1


if __name__ in ("__mcp__", "__main__"):
    _exit_code = main()
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
