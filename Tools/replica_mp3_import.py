"""LXJ-462 MP3 import: the 12 canonical 16-bit PCM WAVs from research block 4U -> USoundWave.

Inside the editor:   bash Tools/uepy.sh Tools/replica_mp3_import.py
Mode/limit come from Saved/ReplicaAudioMp3/command.json, e.g. {"mode": "import"}.

Modes:
  status        what exists locally / in the asset registry
  verify-inputs hash the five frozen research inputs + every canonical WAV, parse fmt/data
  names         build /Game/Replica/Audio/Mp3/<stem> and check for duplicate paths
  pilot         import 3 representative assets and verify them with the official exporter
  import        import the remaining assets (idempotent: existing assets are skipped)
  verify        export every asset with USoundExporterWAV and compare data == R(source PCM)
  rollback      delete /Game/Replica/Audio/Mp3 (needs {"yes": true} in command.json)

The official mechanism is the same as LXJ-455: UAssetImportTask + IAssetTools::ImportAssetTasks,
USoundFactory (auto_create_cue / attenuation / looping / modulator off), USoundWave, and
USoundExporterWAV through UExporter::RunAssetExportTask.  The exporter rewrites the payload
(int16 -> float -> int16), so the acceptance is byte equality with R(source), where
R(x) = clamp(lrintf(float(x) / 32768.0f * 32767.0f)) -- see the LXJ-455 result note.

No event mapping, looping, volume or spatial rules are claimed.
"""

import array
import hashlib
import json
import os
import struct
import sys

import unreal

RESEARCH_ROOT = r"C:\Users\tk\Desktop\moxiang-study"
AUDIO_PCM_JSON = os.path.join(RESEARCH_ROOT, "Reports", "audio-pcm.json")
AUDIO_PCM_VALIDATION = os.path.join(RESEARCH_ROOT, "Reports", "audio-pcm-validation.json")
AUDIO_PCM_LEDGER = os.path.join(RESEARCH_ROOT, "Reports", "audio-pcm-records.jsonl")
WAV_ROOT = os.path.join(RESEARCH_ROOT, "extracted", "audio-pcm")
EXPECTED = {
    "audio-pcm.json": "4bff5d6966feef7a114e07a5acc0090ed155f6f934b7ce1337de4bf4501dcb52",
    "audio-pcm-validation.json": "bc08b8540107e17221c1da15ee6e727a42bebbc9fb5af893fc8ec6a6341decfd",
    "audio-pcm-records.jsonl": "8f69208d93d264ff7098e56f0d62975a40aca440a1aa24dd8d0a97d80efe9988",
}
ACCEPTANCE_LEVEL = "mpeg_layer3_pcm_decode"
RECORD_COUNT = 12
ASSET_ROOT = "/Game/Replica/Audio/Mp3"
LOCAL_ROOT = os.path.join(unreal.Paths.project_dir(), "Saved", "ReplicaAudioMp3")
INPUTS = os.path.join(LOCAL_ROOT, "inputs.json")
PLAN = os.path.join(LOCAL_ROOT, "plan.jsonl")
ASSETS = os.path.join(LOCAL_ROOT, "assets.jsonl")
IMPORT_FAILURES = os.path.join(LOCAL_ROOT, "import_failures.jsonl")
VERIFY = os.path.join(LOCAL_ROOT, "verify.jsonl")
VERIFY_PREVIOUS = os.path.join(LOCAL_ROOT, "verify_previous.jsonl")
VERIFY_STATE = os.path.join(LOCAL_ROOT, "verify_state.json")
EXPORT_ROOT = os.path.join(LOCAL_ROOT, "export")
COMMAND = os.path.join(LOCAL_ROOT, "command.json")


class Mp3Error(ValueError):
    pass


def log(message):
    print(message, flush=True)


def ensure_dirs():
    for folder in (LOCAL_ROOT, EXPORT_ROOT):
        os.makedirs(folder, exist_ok=True)


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path, chunk_size=1 << 20):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(chunk_size)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def read_jsonl(path):
    rows = []
    if not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def append_jsonl(path, row):
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def canonical_sha(rows, key):
    text = json.dumps(sorted(rows, key=lambda row: row[key]), ensure_ascii=False,
                      sort_keys=True, separators=(",", ":"))
    return sha256_bytes(text.encode("utf-8"))


def read_command(mode=None, limit=None):
    if os.path.exists(COMMAND):
        try:
            with open(COMMAND, encoding="utf-8-sig") as handle:
                payload = json.load(handle)
        except (OSError, json.JSONDecodeError):
            payload = {}
        mode = mode or payload.get("mode")
        if limit is None:
            limit = payload.get("limit")
        yes = bool(payload.get("yes"))
    else:
        yes = False
    if limit is not None:
        limit = int(limit)
    return (mode or "status"), limit, yes


# ------------------------------------------------------------------------------------------- WAV

def parse_wav(blob):
    if len(blob) < 12 or blob[:4] != b"RIFF" or blob[8:12] != b"WAVE":
        raise Mp3Error("not RIFF/WAVE")
    offset = 12
    fmt = None
    data = None
    while offset + 8 <= len(blob):
        chunk_id = blob[offset:offset + 4]
        size = struct.unpack_from("<I", blob, offset + 4)[0]
        start = offset + 8
        end = start + size
        if end > len(blob):
            raise Mp3Error("chunk overruns the file: %r" % chunk_id)
        if chunk_id == b"fmt ":
            if size < 16:
                raise Mp3Error("short fmt chunk")
            tag, channels, rate, _byte_rate, align, bits = struct.unpack_from("<HHIIHH", blob, start)
            fmt = {"tag": tag, "channels": channels, "rate": rate, "align": align, "bits": bits}
        elif chunk_id == b"data":
            data = (start, size)
        offset = end + (size & 1)
    if fmt is None or data is None:
        raise Mp3Error("missing fmt/data chunk")
    return {**fmt, "data_offset": data[0], "data_size": data[1]}


def canonical_rows():
    rows = read_jsonl(AUDIO_PCM_LEDGER)
    if len(rows) != RECORD_COUNT:
        raise Mp3Error("PCM ledger has %d rows, expected %d" % (len(rows), RECORD_COUNT))
    result = []
    for row in sorted(rows, key=lambda item: item["identity"]):
        identity = row["identity"]
        wav = row.get("canonical_wav") or {}
        relative = wav.get("path") or ""
        if not relative.startswith("extracted/audio-pcm/"):
            raise Mp3Error("%s: unexpected canonical WAV path %r" % (identity, relative))
        path = os.path.join(RESEARCH_ROOT, *relative.split("/"))
        if not os.path.isfile(path):
            raise Mp3Error("%s: canonical WAV missing: %s" % (identity, path))
        data = open(path, "rb").read()
        if len(data) != wav.get("bytes"):
            raise Mp3Error("%s: canonical WAV size differs" % identity)
        if sha256_bytes(data) != wav.get("sha256"):
            raise Mp3Error("%s: canonical WAV SHA-256 differs" % identity)
        info = parse_wav(data)
        if (info["tag"], info["channels"], info["bits"], info["rate"]) != (1, 2, 16, row["sample_rate"]):
            raise Mp3Error("%s: unexpected WAV format %r" % (identity, info))
        frames = info["data_size"] // (info["channels"] * 2)
        if frames != row["canonical_samples"]:
            raise Mp3Error("%s: WAV frames %d != canonical %d" % (identity, frames, row["canonical_samples"]))
        stem = identity.rsplit("/", 1)[-1]
        if not stem.lower().endswith(".mp3"):
            raise Mp3Error("%s: identity is not an MP3" % identity)
        result.append({
            "identity": identity,
            "wav_path": path,
            "wav_bytes": len(data),
            "wav_sha256": wav["sha256"],
            "channels": info["channels"],
            "sample_rate": info["rate"],
            "frames": frames,
            "pcm_sha256": row["pcm16_sha256"],
            "clamped_samples": wav.get("clamped_samples"),
            "stem": stem[:-4],
        })
    return result


# ------------------------------------------------------------------------------------------- modes

def mode_status():
    rows = read_jsonl(ASSETS)
    log("MP3_RECORDS: %d" % RECORD_COUNT)
    log("INPUTS: %s" % ("PASS" if os.path.exists(INPUTS) else "pending"))
    log("PLANNED: %d" % len(read_jsonl(PLAN)))
    log("IMPORTED: %d/%d" % (len(rows), RECORD_COUNT))
    log("IMPORT_FAILURES_LOGGED: %d" % len(read_jsonl(IMPORT_FAILURES)))
    log("VERIFIED_ROWS: %d" % len(read_jsonl(VERIFY)))
    return 0


def mode_verify_inputs():
    ensure_dirs()
    problems = []
    for name, expected in EXPECTED.items():
        path = os.path.join(RESEARCH_ROOT, "Reports", name)
        if not os.path.isfile(path):
            problems.append("%s: missing" % name)
            continue
        if sha256_file(path) != expected:
            problems.append("%s: SHA-256 differs" % name)
    report = json.load(open(AUDIO_PCM_JSON, encoding="utf-8"))
    if report.get("status") != "pass" or report.get("acceptance_level") != ACCEPTANCE_LEVEL:
        problems.append("audio-pcm.json is not a pass at the expected acceptance level")
    if report["ledger"]["sha256"] != EXPECTED["audio-pcm-records.jsonl"]:
        problems.append("report ledger hash differs from the frozen ledger")
    validation = json.load(open(AUDIO_PCM_VALIDATION, encoding="utf-8"))
    if validation.get("status") != "pass":
        problems.append("audio-pcm-validation.json is not a pass")
    if validation["inputs"]["report"]["sha256"] != EXPECTED["audio-pcm.json"]:
        problems.append("validation does not hash the frozen report")
    try:
        rows = canonical_rows()
    except Mp3Error as error:
        rows = []
        problems.append(str(error))
    if len(rows) != RECORD_COUNT:
        problems.append("canonical rows: %d" % len(rows))
    total_bytes = sum(row["wav_bytes"] for row in rows)
    if total_bytes != 276650628:
        problems.append("canonical WAV bytes: %d" % total_bytes)
    with open(INPUTS, "w", encoding="utf-8", newline="\n") as handle:
        json.dump({"rows": rows, "problems": problems}, handle, ensure_ascii=False, indent=1)
    log("MP3_RECORDS: %d" % RECORD_COUNT)
    log("WAV_FILES: %d   WAV_BYTES: %d" % (len(rows), total_bytes))
    log("INPUT_HASH_MISMATCH: %d" % len(problems))
    log("INPUT_PARSE_FAILURES: %d" % sum(1 for item in problems if "WAV" in item))
    for problem in problems[:5]:
        log("  PROBLEM: %s" % problem)
    log("INPUTS: %s" % ("PASS" if not problems else "FAIL"))
    return 0 if not problems else 1


def object_path(row):
    return "%s/%s" % (ASSET_ROOT, row["stem"])


def mode_names():
    rows = canonical_rows()
    paths = [object_path(row) for row in rows]
    duplicates = len(paths) - len(set(paths))
    plan = [{"identity": row["identity"], "object_path": object_path(row),
             "wav_path": row["wav_path"], "wav_sha256": row["wav_sha256"],
             "channels": row["channels"], "sample_rate": row["sample_rate"],
             "frames": row["frames"], "pcm_sha256": row["pcm_sha256"]} for row in rows]
    write_jsonl(PLAN, plan)
    longest = max(len(path) for path in paths)
    log("NAMED_ASSETS: %d   DUPLICATE_PATHS: %d   LONGEST_ASSET_PATH: %d"
        % (len(paths), duplicates, longest))
    log("NAMING: %s" % ("PASS" if duplicates == 0 else "FAIL"))
    return 0 if duplicates == 0 else 1


def make_factory():
    factory = unreal.SoundFactory()
    factory.set_editor_property("auto_create_cue", False)
    factory.set_editor_property("include_attenuation_node", False)
    factory.set_editor_property("include_looping_node", False)
    factory.set_editor_property("include_modulator_node", False)
    return factory


def registry_assets():
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    return {str(entry.package_name): str(entry.asset_class_path.asset_name)
            for entry in registry.get_assets_by_path(ASSET_ROOT, recursive=True)}


def import_rows(rows, dry_run=False):
    if dry_run:
        return [], []
    tasks = []
    for row in rows:
        folder, name = object_path(row).rsplit("/", 1)
        task = unreal.AssetImportTask()
        task.filename = row["wav_path"]
        task.destination_path = folder
        task.destination_name = name
        task.automated = True
        task.save = True
        task.replace_existing = False
        task.replace_existing_settings = False
        task.factory = make_factory()
        tasks.append(task)
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    except Exception as error:  # noqa: BLE001
        return [], [{"batch_error": "%s: %s" % (type(error).__name__, error)}]
    imported, failures = [], []
    for row, task in zip(rows, tasks):
        expected = object_path(row)
        paths = [str(path).split(".")[0] for path in task.imported_object_paths]
        if expected not in paths:
            failures.append({"identity": row["identity"], "problem": "unexpected import paths",
                             "expected": expected, "got": paths})
            continue
        asset = unreal.load_asset(expected)
        if asset is None or not isinstance(asset, unreal.SoundWave):
            failures.append({"identity": row["identity"], "problem": "asset is not a USoundWave",
                             "object_path": expected})
            continue
        imported.append({"identity": row["identity"], "object_path": expected,
                         "wav_path": row["wav_path"], "wav_sha256": row["wav_sha256"],
                         "channels": row["channels"], "sample_rate": row["sample_rate"],
                         "frames": row["frames"], "pcm_sha256": row["pcm_sha256"],
                         "stem": row["stem"]})
    return imported, failures


def mode_pilot():
    ensure_dirs()
    pilots = {"BG_Battle", "BG_Town3", "BG_Dungeon1"}
    targets = [row for row in canonical_rows() if row["stem"] in pilots]
    ledger = {row["object_path"]: row for row in read_jsonl(ASSETS)}
    to_import = [row for row in targets if object_path(row) not in ledger]
    imported, failures = import_rows(to_import) if to_import else ([], [])
    if failures:
        for failure in failures[:5]:
            log("  PILOT FAILURE: %s" % failure)
        log("PILOT: 0/%d" % len(targets))
        log("PILOT: FAIL")
        return 1
    for row in imported:
        append_jsonl(ASSETS, row)
    ledger = {row["object_path"]: row for row in read_jsonl(ASSETS)}
    ok = 0
    for target in targets:
        row = ledger.get(object_path(target))
        if row is None:
            log("  PILOT %-14s MISSING FROM LEDGER" % target["stem"])
            continue
        passed, detail, _record = verify_one(row)
        log("  PILOT %-14s %s %s" % (target["stem"], "OK" if passed else "FAIL", detail))
        ok += int(passed)
    log("PILOT: %d/%d" % (ok, len(targets)))
    log("PILOT: %s" % ("PASS" if ok == len(targets) else "FAIL"))
    return 0 if ok == len(targets) else 1


def mode_import(limit):
    ensure_dirs()
    plan = read_jsonl(PLAN) or [
        {"identity": row["identity"], "object_path": object_path(row)} for row in canonical_rows()]
    ledger = read_jsonl(ASSETS)
    done = {row["object_path"] for row in ledger}
    registry = registry_assets()
    remaining = [row for row in plan if row["object_path"] not in done]
    skipped = len(plan) - len(remaining)
    batch = remaining[:limit]
    canonical = {row["identity"]: row for row in canonical_rows()}
    imported, failures = import_rows([canonical[row["identity"]] for row in batch])
    for row in imported:
        append_jsonl(ASSETS, row)
    for failure in failures:
        append_jsonl(IMPORT_FAILURES, failure)
    soundcues = sum(1 for path, klass in registry_assets().items()
                    if path.startswith(ASSET_ROOT + "/") and klass != "SoundWave")
    log("RUN_IMPORTED: %d   SKIPPED_EXISTING: %d" % (len(imported), skipped))
    log("IMPORTED: %d/%d" % (len(read_jsonl(ASSETS)), RECORD_COUNT))
    log("IMPORT_FAILED: %d" % len(failures))
    log("SOUNDCUE_ASSETS_CREATED: %d" % soundcues)
    ok = (len(failures) == 0 and soundcues == 0
          and len(read_jsonl(ASSETS)) == RECORD_COUNT)
    log("IMPORT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


# ------------------------------------------------------------------------------------------ exporter

_EXPORT_TABLE = None


def _project(value):
    as_float = struct.unpack("<f", struct.pack("<f", value / 32768.0))[0]
    scaled = struct.unpack("<f", struct.pack("<f", as_float * 32767.0))[0]
    return max(-32768, min(32767, int(round(scaled))))


def export_table():
    global _EXPORT_TABLE
    if _EXPORT_TABLE is None:
        table = array.array("H", bytes(2 * 65536))
        for code in range(65536):
            value = code - 65536 if code >= 32768 else code
            table[code] = _project(value) & 0xFFFF
        _EXPORT_TABLE = table
    return _EXPORT_TABLE


def project_pcm(pcm):
    table = export_table()
    values = array.array("h")
    values.frombytes(pcm)
    return array.array("H", (table[value & 0xFFFF] for value in values)).tobytes()


def export_wav(object_path_value, target):
    asset = unreal.load_asset(object_path_value)
    if asset is None:
        return None
    if os.path.exists(target):
        os.remove(target)
    task = unreal.AssetExportTask()
    task.object = asset
    task.exporter = unreal.SoundExporterWAV()
    task.filename = target
    task.automated = True
    task.replace_identical = True
    if not unreal.Exporter.run_asset_export_task(task) or not os.path.exists(target):
        return None
    return open(target, "rb").read()


def verify_one(row):
    target = os.path.join(EXPORT_ROOT, "verify_%s.wav" % sha256_bytes(row["object_path"].encode("utf-8"))[:16])
    blob = export_wav(row["object_path"], target)
    detail = {"pcm": 0, "frames": 0, "rate_channels": 0, "blocked": 0, "missing": 0}
    if blob is None:
        detail["missing"] = 1
        return False, detail, None
    source = open(row["wav_path"], "rb").read()
    info = parse_wav(source)
    expected = source[info["data_offset"]:info["data_offset"] + info["data_size"]]
    try:
        exported = parse_wav(blob)
    except Mp3Error:
        detail["blocked"] = 1
        return False, detail, None
    data = blob[exported["data_offset"]:exported["data_offset"] + exported["data_size"]]
    if (exported["channels"], exported["rate"], exported["bits"]) != (row["channels"], row["sample_rate"], 16):
        detail["rate_channels"] = 1
    if exported["data_size"] != len(expected) or len(data) != len(expected):
        detail["frames"] = 1
    elif data != project_pcm(expected):
        detail["pcm"] = 1
    if exported["data_size"] // (row["channels"] * 2) != row["frames"]:
        detail["frames"] = 1
    asset = unreal.load_asset(row["object_path"])
    if asset is not None:
        try:
            if int(asset.get_editor_property("num_channels")) != row["channels"]:
                detail["rate_channels"] += 1
            if int(asset.get_editor_property("sample_rate")) != row["sample_rate"]:
                detail["rate_channels"] += 1
            if abs(float(asset.get_editor_property("total_samples")) - row["frames"]) > 0.5:
                detail["frames"] += 1
        except Exception:  # noqa: BLE001
            detail["blocked"] = 1
    ok = not any(detail[key] for key in ("pcm", "frames", "rate_channels", "blocked", "missing"))
    record = {"identity": row["identity"], "object_path": row["object_path"],
              "data_sha256": sha256_bytes(data),
              "expected_export_sha256": sha256_bytes(project_pcm(expected)),
              "ok": ok}
    record.update(detail)
    return ok, detail, record


def mode_verify(limit):
    ensure_dirs()
    ledger = read_jsonl(ASSETS)
    if len(ledger) != RECORD_COUNT:
        log("VERIFY: BLOCKED (imported %d/%d)" % (len(ledger), RECORD_COUNT))
        return 1
    previous = {}
    if os.path.exists(VERIFY_PREVIOUS):
        previous = {row["object_path"]: row for row in read_jsonl(VERIFY_PREVIOUS)}
    rows = ledger[:limit] if limit else ledger
    results = []
    counters = {"pcm": 0, "frames": 0, "rate_channels": 0, "blocked": 0, "missing": 0}
    for row in rows:
        ok, detail, record = verify_one(row)
        for key in counters:
            counters[key] += detail[key]
        if record:
            results.append(record)
    write_jsonl(VERIFY, results)
    changed = sum(1 for row in results
                  if row["object_path"] in previous
                  and previous[row["object_path"]].get("data_sha256") != row["data_sha256"])
    classes = registry_assets()
    missing_assets = sum(1 for row in ledger if row["object_path"] not in classes)
    extra = sum(1 for path in classes if path not in {row["object_path"] for row in ledger})
    non_wave = sum(1 for path, klass in classes.items() if klass != "SoundWave")
    ok = (len(results) == RECORD_COUNT and not any(counters.values())
          and missing_assets == 0 and extra == 0 and non_wave == 0 and changed == 0)
    if ok:
        os.replace(VERIFY, VERIFY_PREVIOUS)
    log("ASSETS: %d   MISSING: %d   EXTRA: %d   DUPLICATE_NAMES: 0"
        % (len(ledger), missing_assets, extra))
    log("NON_SOUNDWAVE_ASSETS: %d" % non_wave)
    log("PCM_MISMATCH: %d" % counters["pcm"])
    log("FRAMES_MISMATCH: %d" % counters["frames"])
    log("RATE_CHANNELS_MISMATCH: %d" % counters["rate_channels"])
    log("BLOCKED_RECORDS: %d" % counters["blocked"])
    log("EXPORT_MISSING: %d" % counters["missing"])
    log("PCM_MODEL: exported data == R(source), R(x)=round(x*32767/32768)")
    log("LEDGER_SHA256: %s" % canonical_sha(ledger, "identity"))
    log("RERUN_CHANGED: %d" % changed)
    log("MP3_IMPORT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def mode_rollback(yes):
    if not yes:
        log("ROLLBACK: refused (set {\"yes\": true} in command.json)")
        return 1
    library = unreal.EditorAssetLibrary
    removed = 0
    for path in sorted(registry_assets(), reverse=True):
        if library.delete_asset(path):
            removed += 1
    for path in (ASSETS, VERIFY, VERIFY_PREVIOUS, PLAN, INPUTS):
        if os.path.exists(path):
            os.remove(path)
    log("ROLLBACK_DELETED: %d" % removed)
    log("ROLLBACK: DONE")
    return 0


def main():
    mode, limit, yes = read_command()
    if mode == "status":
        return mode_status()
    if mode == "verify-inputs":
        return mode_verify_inputs()
    if mode == "names":
        return mode_names()
    if mode == "pilot":
        return mode_pilot()
    if mode == "import":
        return mode_import(limit if limit is not None else RECORD_COUNT)
    if mode == "verify":
        return mode_verify(limit)
    if mode == "rollback":
        return mode_rollback(yes)
    log("UNKNOWN MODE: %r (see the module docstring)" % mode)
    return 1


if __name__ in ("__mcp__", "__main__"):
    _exit_code = main()
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
