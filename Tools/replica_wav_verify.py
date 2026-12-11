"""LXJ-455 sound verification: export every imported USoundWave with the official exporter
(`UExporter::RunAssetExportTask` + `USoundExporterWAV`) and compare the PCM with the expected
16-bit PCM under the exporter projection (see the deviation note in replica_wav_import.py).
Resumable: each call handles `limit` assets from `command.json`.

    bash Tools/uepy.sh Tools/replica_wav_verify.py

Outputs only when a whole pass is complete:
  ASSETS: 467   MISSING: 0   EXTRA: 0   DUPLICATE_NAMES: 0
  NON_SOUNDWAVE_ASSETS: 0
  PCM_MISMATCH: 0
  FRAMES_MISMATCH: 0
  RATE_CHANNELS_MISMATCH: 0
  BLOCKED_RECORDS: 0
  LEDGER_DRIFT: 0
  LEDGER_SHA256: <first-pass value>
  RERUN_CHANGED: 0
  WAV_IMPORT: PASS

`RERUN_CHANGED` compares each asset's exported data hash with the previous complete pass, so a
second pass (after a second --import that imports nothing) reports 0 when both are idempotent.
"""

import json
import os
import sys

import unreal

_TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

# The editor keeps sys.modules across run_python calls; force a fresh helper import (gotcha #155).
sys.modules.pop("replica_wav_import", None)
import replica_wav_import as W  # noqa: E402

SOUND_COUNT = 467
CHUNK_DEFAULT = 60


def log(message):
    print(message, flush=True)


def load_state():
    if os.path.exists(W.VERIFY_STATE):
        with open(W.VERIFY_STATE, encoding="utf-8-sig") as handle:
            return json.load(handle)
    return {"pass": 1, "next_index": 0, "complete": False, "pcm": 0, "frames": 0,
            "rate_channels": 0, "blocked": 0, "drift": 0, "missing": 0}


def save_state(state):
    with open(W.VERIFY_STATE, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(state, handle, ensure_ascii=False, sort_keys=True, indent=1)


def registry_assets():
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    found = {}
    for entry in registry.get_assets_by_path(W.ASSET_ROOT, recursive=True):
        found[str(entry.package_name)] = str(entry.asset_class_path.asset_name)
    return found


def report(ledger, state):
    classes = registry_assets()
    rows = W.read_jsonl(W.VERIFY)
    previous_path = W.VERIFY.replace(".jsonl", "_previous.jsonl")
    previous = {row["object_path"]: row for row in W.read_jsonl(previous_path)}

    ledger_paths = {row["object_path"].lower(): row for row in ledger}
    registry_paths = {path.lower(): klass for path, klass in classes.items()}
    missing = [row for row in ledger if row["object_path"] not in classes]
    extra = [path for path in classes if path.lower() not in ledger_paths]
    duplicates = len(ledger) - len(ledger_paths)
    non_wave = sorted("%s [%s]" % (path, klass) for path, klass in classes.items()
                      if klass != "SoundWave")
    changed = 0
    for row in rows:
        prior = previous.get(row["object_path"])
        if prior is not None and prior.get("data_sha256") != row.get("data_sha256"):
            changed += 1

    log("ASSETS: %d   MISSING: %d   EXTRA: %d   DUPLICATE_NAMES: %d"
        % (len(ledger), len(missing), len(extra), duplicates))
    log("NON_SOUNDWAVE_ASSETS: %d" % len(non_wave))
    for item in non_wave[:5]:
        log("  NON_SOUNDWAVE: %s" % item)
    log("PCM_MISMATCH: %d" % state.get("pcm", 0))
    log("FRAMES_MISMATCH: %d" % state.get("frames", 0))
    log("RATE_CHANNELS_MISMATCH: %d" % state.get("rate_channels", 0))
    log("BLOCKED_RECORDS: %d" % state.get("blocked", 0))
    log("EXPORT_MISSING: %d" % state.get("missing", 0))
    log("LEDGER_DRIFT: %d" % state.get("drift", 0))
    log("PCM_MODEL: exported data == R(expected), R(x)=round(x*32767/32768)")
    log("LEDGER_SHA256: %s" % W.canonical_sha(ledger, "identity"))
    log("RERUN_CHANGED: %d" % changed)
    ok = (len(ledger) == SOUND_COUNT and not missing and not extra and duplicates == 0
          and not non_wave and not state.get("pcm") and not state.get("frames")
          and not state.get("rate_channels") and not state.get("blocked")
          and not state.get("missing") and not state.get("drift") and changed == 0)
    log("WAV_IMPORT: %s" % ("PASS" if ok else "FAIL"))
    for row in missing[:5]:
        log("  MISSING: %s" % row["object_path"])
    for path in extra[:5]:
        log("  EXTRA: %s" % path)
    return 0 if ok else 1


def mode_verify(limit):
    W.ensure_dirs()
    ledger = W.read_jsonl(W.ASSETS)
    if len(ledger) != SOUND_COUNT:
        log("VERIFY: BLOCKED (imported %d/%d)" % (len(ledger), SOUND_COUNT))
        return 1
    state = load_state()
    if state.get("complete"):
        if os.path.exists(W.VERIFY):
            os.replace(W.VERIFY, W.VERIFY.replace(".jsonl", "_previous.jsonl"))
        log("VERIFY: starting pass %d (baseline frozen)" % (state.get("pass", 1) + 1))
        state = {"pass": state.get("pass", 1) + 1, "next_index": 0, "complete": False,
                 "pcm": 0, "frames": 0, "rate_channels": 0, "blocked": 0, "drift": 0,
                 "missing": 0}
        save_state(state)

    ordered = sorted(ledger, key=lambda row: row["object_path"].lower())
    chunk = ordered[state["next_index"]:state["next_index"] + (limit or CHUNK_DEFAULT)]
    for row in chunk:
        ok, detail, record = W.verify_one(row)
        if record is None:
            state["missing"] += 1
            continue
        if record.get("expected_export_sha256") != row.get("export_sha256"):
            state["drift"] += 1
            log("  LEDGER_DRIFT: %s" % row["identity"])
        state["pcm"] += detail["pcm"]
        state["frames"] += detail["frames"]
        state["rate_channels"] += detail["rate_channels"]
        state["blocked"] += detail["blocked"]
        W.append_jsonl(W.VERIFY, record)
        if not ok:
            log("  VERIFY_FAIL: %s (pcm=%d frames=%d rate=%d blocked=%d)"
                % (row["identity"], detail["pcm"], detail["frames"],
                   detail["rate_channels"], detail["blocked"]))
    state["next_index"] += len(chunk)
    save_state(state)
    log("VERIFIED: %d/%d (pass %d)" % (state["next_index"], len(ledger), state["pass"]))
    if state["next_index"] >= len(ledger):
        state["complete"] = True
        save_state(state)
        return report(ledger, state)
    return 0


def cli():
    args = sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else []
    limit = None
    index = 0
    while index < len(args):
        if args[index] == "--limit" and index + 1 < len(args):
            limit = int(args[index + 1])
            index += 2
            continue
        index += 1
    _mode, command_limit = W.read_command("verify", limit)
    if limit is None:
        limit = command_limit
    return limit


_exit_code = mode_verify(cli())
if __name__ != "__mcp__":
    raise SystemExit(_exit_code)
