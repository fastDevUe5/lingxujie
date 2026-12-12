"""LXJ-457 load smoke: can the editor actually deserialize every imported replica asset?

Run inside the editor:

    bash Tools/uepy.sh Tools/replica_load_smoke.py

Why this exists: LXJ-454/455 verified the *payloads* through the official exporters, but never asked
the engine to load the assets. The asset-registry audit (replica_assets_audit.py) only reads package
headers, so "registry says it is there" does not prove a package opens.

What it does per ledger row, read-only:
  * Texture2D -> load_asset, class check, blueprint_get_size_x/y > 0;
  * SoundWave -> load_asset, class check, duration > 0, num_channels > 0, sample_rate > 0.

`Tools/uepy.sh` forwards only a code file (run_python has no argv), so the mode and chunk size live in
Saved/ReplicaSmoke/command.json, e.g. {"mode": "load", "limit": 250}. State is resumable:

  Saved/ReplicaSmoke/load_state.json    cursor + counters (reset when the ledgers change)
  Saved/ReplicaSmoke/load_failures.jsonl one line per failed asset

Expected final output (after the cursor reaches 7,602 rows):

  LOAD_TEXTURES: 7135/7135   LOAD_SOUNDS: 467/467
  LOAD_FAILED: 0   LOAD_SIZES_INVALID: 0   LOAD_DURATIONS_INVALID: 0
  LOAD: PASS
"""

import hashlib
import json
import os
import sys
import time

import unreal

_TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
# The editor keeps sys.modules across run_python calls; force fresh helper imports (gotcha #155).
sys.modules.pop("replica_texture_png", None)
sys.modules.pop("replica_wav_import", None)
import replica_texture_png as T  # noqa: E402
import replica_wav_import as W  # noqa: E402

PROJECT = unreal.Paths.project_dir()
LOCAL = os.path.join(PROJECT, "Saved", "ReplicaSmoke")
COMMAND = os.path.join(LOCAL, "command.json")
STATE = os.path.join(LOCAL, "load_state.json")
FAILURES = os.path.join(LOCAL, "load_failures.jsonl")

TEXTURE_COUNT = 7135
SOUND_COUNT = 467


def log(message):
    print(message, flush=True)


def read_command():
    payload = {}
    if os.path.exists(COMMAND):
        try:
            with open(COMMAND, encoding="utf-8-sig") as handle:
                payload = json.load(handle)
        except (OSError, json.JSONDecodeError):
            payload = {}
    mode = os.environ.get("LXJ_SMOKE_MODE") or payload.get("mode") or "load"
    limit = payload.get("limit")
    return str(mode), (int(limit) if limit else 0)


def items():
    textures = [("texture", row["object_path"]) for row in T.read_jsonl(T.ASSETS)]
    sounds = [("sound", row["object_path"]) for row in W.read_jsonl(W.ASSETS)]
    return textures, sounds


def fingerprint(textures, sounds):
    digest = hashlib.sha256()
    for kind, path in textures + sounds:
        digest.update(("%s %s\n" % (kind, path)).encode("utf-8"))
    return digest.hexdigest()


def load_state(stamp):
    state = {"fingerprint": stamp, "next": 0, "textures_ok": 0, "sounds_ok": 0,
             "failed": 0, "sizes_invalid": 0, "durations_invalid": 0}
    if os.path.exists(STATE):
        try:
            with open(STATE, encoding="utf-8-sig") as handle:
                saved = json.load(handle)
        except (OSError, json.JSONDecodeError):
            saved = None
        if saved and saved.get("fingerprint") == stamp:
            state.update(saved)
        elif saved:
            log("STATE_RESET: ledgers changed since the last run")
    return state


def save_state(state):
    os.makedirs(LOCAL, exist_ok=True)
    with open(STATE, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(state, handle, indent=1)


def record_failure(kind, path, reason):
    os.makedirs(LOCAL, exist_ok=True)
    with open(FAILURES, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps({"kind": kind, "object_path": path, "reason": reason}) + "\n")


def check_texture(asset):
    if not isinstance(asset, unreal.Texture2D):
        return "WRONG_CLASS:%s" % asset.get_class().get_name()
    try:
        width = int(asset.blueprint_get_size_x())
        height = int(asset.blueprint_get_size_y())
    except Exception as error:  # noqa: BLE001
        return "SIZE_READ_FAILED:%s" % type(error).__name__
    if width <= 0 or height <= 0:
        return "SIZE_INVALID:%dx%d" % (width, height)
    return None


def check_sound(asset):
    if not isinstance(asset, unreal.SoundWave):
        return "WRONG_CLASS:%s" % asset.get_class().get_name()
    try:
        duration = float(asset.get_editor_property("duration"))
        channels = int(asset.get_editor_property("num_channels"))
        rate = int(asset.get_editor_property("sample_rate"))
    except Exception as error:  # noqa: BLE001
        return "PROPERTY_READ_FAILED:%s" % type(error).__name__
    if duration <= 0.0:
        return "DURATION_INVALID:%r" % duration
    if channels <= 0 or rate <= 0:
        return "FORMAT_INVALID:%dch/%dHz" % (channels, rate)
    return None


def mode_status(state, total):
    log("STATE: next %d/%d   textures_ok %d   sounds_ok %d   failed %d"
        % (state["next"], total, state["textures_ok"], state["sounds_ok"], state["failed"]))
    log("LOAD: %s" % ("PASS" if state["next"] >= total and not state["failed"] else "INCOMPLETE"))


def main():
    mode, limit = read_command()
    textures, sounds = items()
    combined = textures + sounds
    total = len(combined)
    if total != TEXTURE_COUNT + SOUND_COUNT:
        log("LEDGER_COUNT_MISMATCH: %d (expected %d)" % (total, TEXTURE_COUNT + SOUND_COUNT))
        log("LOAD: FAIL")
        return 1
    stamp = fingerprint(textures, sounds)
    state = load_state(stamp)

    if mode == "reset":
        state = {"fingerprint": stamp, "next": 0, "textures_ok": 0, "sounds_ok": 0,
                 "failed": 0, "sizes_invalid": 0, "durations_invalid": 0}
        save_state(state)
        if os.path.exists(FAILURES):
            os.remove(FAILURES)
        log("STATE_RESET: cursor 0")
        return 0
    if mode == "status":
        mode_status(state, total)
        return 0

    start = state["next"]
    stop = total if not limit else min(total, start + limit)
    began = time.time()
    for index in range(start, stop):
        kind, path = combined[index]
        asset = unreal.load_asset(path)
        if asset is None:
            reason = "LOAD_FAILED"
        elif kind == "texture":
            reason = check_texture(asset)
        else:
            reason = check_sound(asset)
        if reason:
            state["failed"] += 1
            if reason.startswith("SIZE_INVALID") or reason.startswith("SIZE_READ"):
                state["sizes_invalid"] += 1
            if reason.startswith("DURATION_INVALID") or reason.startswith("PROPERTY_READ"):
                state["durations_invalid"] += 1
            record_failure(kind, path, reason)
            if state["failed"] <= 5:
                log("  FAIL %s %s -> %s" % (kind, path, reason))
        else:
            if kind == "texture":
                state["textures_ok"] += 1
            else:
                state["sounds_ok"] += 1
        state["next"] = index + 1

    save_state(state)
    elapsed = time.time() - began
    if stop > start:
        log("CHUNK: %d rows (%d..%d) in %.2fs   next %d/%d"
            % (stop - start, start, stop - 1, elapsed, state["next"], total))
    else:
        log("CHUNK: 0 rows (already complete)   next %d/%d" % (state["next"], total))

    if state["next"] >= total:
        log("LOAD_TEXTURES: %d/%d   LOAD_SOUNDS: %d/%d"
            % (state["textures_ok"], TEXTURE_COUNT, state["sounds_ok"], SOUND_COUNT))
        log("LOAD_FAILED: %d   LOAD_SIZES_INVALID: %d   LOAD_DURATIONS_INVALID: %d"
            % (state["failed"], state["sizes_invalid"], state["durations_invalid"]))
        ok = (state["textures_ok"] == TEXTURE_COUNT and state["sounds_ok"] == SOUND_COUNT
              and state["failed"] == 0)
        log("LOAD: %s" % ("PASS" if ok else "FAIL"))
        return 0 if ok else 1
    log("LOAD: INCOMPLETE (next %d/%d)" % (state["next"], total))
    return 0


_exit_code = main()
if __name__ != "__mcp__":
    raise SystemExit(_exit_code)
