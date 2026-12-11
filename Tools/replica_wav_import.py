"""LXJ-455 WAV PCM import: 467 decoded replica WAVs -> USoundWave, resumable and idempotent.

Run inside the editor (import/export need it):
    bash Tools/uepy.sh Tools/replica_wav_import.py      # mode/limit from Saved/ReplicaAudio/command.json

Direct runs work for the pure-stdlib halves (no editor):
    py Tools/replica_wav_import.py --verify-inputs
    py Tools/replica_wav_import.py --normalize
    py Tools/replica_wav_import.py --names

`Tools/uepy.sh` forwards only the code file (`run_python(code)` has no argv), so the mode and the
per-call chunk size live in `Saved/ReplicaAudio/command.json`, e.g. {"mode": "import", "limit": 100}.
The command-line flags still work when Python itself launches the file.

Modes:
  status          print ledger counters
  verify-inputs   hash the frozen inputs and all 469 source WAVs, parse fmt/data -> inputs.json
  normalize       the 13 decoded 8-bit sources -> 16-bit PCM WAV under Saved/ReplicaAudio/normalized
  names           dry-run the asset naming rule, prove zero collisions -> plan.jsonl
  pilot           6 covering records: import + official export compare
  import          batch-import the planned assets
  rollback        delete /Game/Replica/Audio and the local ledgers (needs yes=true)

Acceptance lines (printed only when the whole step is complete):
  WAV_RECORDS: 469 / DECODED: 467 / EXCLUDED: 2 / INPUT_HASH_MISMATCH: 0 / INPUTS: PASS
  NORMALIZED_8BIT: 13 / NORMALIZE_MISMATCH: 0 / NORMALIZE: PASS
  NAMED_ASSETS: 467 / DUPLICATE_PATHS: 0 / NAMING: PASS
  IMPORTED: 467/467 / IMPORT_FAILED: 0 / SOUNDCUE_ASSETS_CREATED: 0 / IMPORT: PASS

Deviation recorded in the task card: the official USoundExporterWAV does not return the stored PCM
verbatim. It serializes RawData with ReturnCopyWithTransformationData (EditorExporters.cpp:193),
which rewrites even a cue-less wave through libsndfile's float path (SoundWave.cpp:5045 ->
SoundFileIO.cpp:530), i.e. every sample is projected by

    R(x) = clamp(lrintf(float(int16) / 32768.0f * 32767.0f))

measured to reproduce the export byte-for-byte (probe 2026-12-11). `export_sha256` in the ledger is
R(expected PCM); the verifier compares against that exact projection, not a tolerance. R collides
only at |x| in {16384, 16385}, which is recorded as the blind spot in the card.
"""

import hashlib
import json
import os
import re
import struct
import sys
import time
from array import array

try:
    import unreal
except ImportError:  # direct py run: the pure helpers do not need the editor
    unreal = None

if unreal is not None:
    PROJECT_ROOT = unreal.Paths.project_dir()
else:
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESEARCH_ROOT = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")
RECORDS = os.path.join(RESEARCH_ROOT, "Reports", "audio-records.jsonl")

ASSET_ROOT = "/Game/Replica/Audio"
LOCAL_ROOT = os.path.join(PROJECT_ROOT, "Saved", "ReplicaAudio")
NORMALIZED_ROOT = os.path.join(LOCAL_ROOT, "normalized")
EXPORT_ROOT = os.path.join(LOCAL_ROOT, "exported")

INPUTS = os.path.join(LOCAL_ROOT, "inputs.json")
NORMALIZED = os.path.join(LOCAL_ROOT, "normalized.jsonl")
NORMALIZE_FAILURES = os.path.join(LOCAL_ROOT, "normalize_failures.jsonl")
PLAN = os.path.join(LOCAL_ROOT, "plan.jsonl")
ASSETS = os.path.join(LOCAL_ROOT, "assets.jsonl")
IMPORT_FAILURES = os.path.join(LOCAL_ROOT, "import_failures.jsonl")
VERIFY = os.path.join(LOCAL_ROOT, "verify.jsonl")
VERIFY_STATE = os.path.join(LOCAL_ROOT, "verify_state.json")
COMMAND = os.path.join(LOCAL_ROOT, "command.json")

WAV_RECORDS = 469
DECODED = 467
EXCLUDED_COUNT = 2
EXCLUDED = (
    "loose:Sound/effect/eff_max2.wav",
    "loose:Sound/monster/M170_Hit.wav",
)
EXPECTED_INPUTS = {
    "Docs/source-manifest.json":
        "bb6e30b2427625bd92f82793d1ce77fc64e6c7662b7602583e1eb0a307e26348",
    "Docs/extraction-verification.json":
        "78d68a9fa5d4a5675f86df4c274f4874432fd3bd66846f993b990b0b6dfce406",
    "Reports/audio-validation.json":
        "78e5f661009904fbc27c51845ab2b07d3b1da45ffae0f23ffbac3b6723cf27f1",
    "Docs/replica-manifest.json":
        "0f10a3b09ac5fa8358d7cc7592248843764f5c4ae488e64a90dd802b6e17a21b",
}
RECORDS_LF_SHA = "a949b32a450bffb31cd2c160d7a930f91464352b1857e3fa61794ef8e1833056"
RECORDS_DISK_SHA = "bf5dbe2116a4707b05cb7aa60a444750f66b5f2a9c7c07fcc4f8acb87396e37c"

_KEEP = re.compile(r"[A-Za-z0-9_-]")


class WavError(Exception):
    pass


def log(message):
    print(message, flush=True)


def ensure_dirs():
    for folder in (LOCAL_ROOT, NORMALIZED_ROOT, EXPORT_ROOT):
        os.makedirs(folder, exist_ok=True)


# --------------------------------------------------------------------------------------------- wav

def parse_wav(data):
    """Parse RIFF/WAVE chunks. Trailing bytes beyond the RIFF size are reported, not parsed.

    The official sound exporter can append transformation data after the RIFF payload; the task
    card allows that, so callers compare chunks only.
    """
    if len(data) < 12 or data[0:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise WavError("not a RIFF/WAVE file")
    riff_size = struct.unpack_from("<I", data, 4)[0]
    limit = min(len(data), 8 + riff_size) if riff_size else len(data)
    pos = 12
    info = {
        "format": None, "channels": None, "rate": None, "byte_rate": None, "align": None,
        "bits": None, "data_offset": None, "data_size": None,
        "riff_size": riff_size, "trailing": max(0, len(data) - limit),
    }
    while pos + 8 <= limit:
        tag = data[pos:pos + 4]
        size = struct.unpack_from("<I", data, pos + 4)[0]
        start = pos + 8
        if start + size > len(data):
            raise WavError("chunk %r truncated" % tag)
        if tag == b"fmt ":
            if size < 16:
                raise WavError("fmt chunk too small")
            (fmt, channels, rate, byte_rate,
             align, bits) = struct.unpack_from("<HHIIHH", data, start)
            info.update(format=fmt, channels=channels, rate=rate, byte_rate=byte_rate,
                        align=align, bits=bits)
        elif tag == b"data" and info["data_offset"] is None:
            info["data_offset"] = start
            info["data_size"] = size
        pos = start + size + (size & 1)
    if info["format"] is None:
        raise WavError("no fmt chunk")
    if info["data_offset"] is None:
        raise WavError("no data chunk")
    return info


def read_chunk(path, offset, size):
    with open(path, "rb") as handle:
        handle.seek(offset)
        return handle.read(size)


def build_wav(channels, rate, pcm):
    """Canonical PCM16 WAV (fmt 16 bytes, data last, pad byte when data size is odd)."""
    block = channels * 2
    fmt = struct.pack("<HHIIHH", 1, channels, rate, rate * block, block, 16)
    body = b"fmt " + struct.pack("<I", 16) + fmt
    body += b"data" + struct.pack("<I", len(pcm)) + pcm
    if len(pcm) & 1:
        body += b"\x00"
    return b"RIFF" + struct.pack("<I", len(body) + 4) + b"WAVE" + body


def normalize8(payload):
    """8-bit unsigned -> declared 16-bit PCM: sample16 = (sample_u8 - 128) << 8."""
    return array("h", [(value - 128) << 8 for value in payload]).tobytes()


# ---------------------------------------------------------------------------- exporter projection

_EXPORT_TABLE = None


def _project(value):
    """libsndfile's PCM16 -> float -> PCM16 path used by the official export rewrite.

    Read: float = int16 / 32768.0f (exact). Write: lrintf(float * 32767.0f) with the default
    round-to-nearest-even mode, clamped to the int16 range.
    """
    as_float = struct.unpack("<f", struct.pack("<f", value / 32768.0))[0]
    scaled = struct.unpack("<f", struct.pack("<f", as_float * 32767.0))[0]
    return max(-32768, min(32767, int(round(scaled))))


def export_table():
    """int16 bit pattern -> projected bit pattern, built once for all 65,536 values."""
    global _EXPORT_TABLE
    if _EXPORT_TABLE is None:
        table = array("H", bytes(2 * 65536))
        for code in range(65536):
            value = code - 65536 if code >= 32768 else code
            table[code] = _project(value) & 0xFFFF
        _EXPORT_TABLE = table
    return _EXPORT_TABLE


def project_pcm(pcm):
    if len(pcm) % 2:
        raise WavError("odd PCM length")
    table = export_table()
    values = array("h")
    values.frombytes(pcm)
    return array("H", (table[value & 0xFFFF] for value in values)).tobytes()


# ----------------------------------------------------------------------------------------- records

def wav_records():
    rows = []
    with open(RECORDS, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                record = json.loads(line)
                if record.get("extension") == ".wav":
                    rows.append(record)
    return rows


def source_of(identity):
    return os.path.join(RESEARCH_ROOT, "client", identity[len("loose:"):].replace("/", os.sep))


def sanitize(text):
    out = []
    for char in text:
        if _KEEP.match(char):
            out.append(char)
        elif ord(char) > 127:
            out.append("u%04X" % ord(char))
        else:
            out.append("_")
    return "".join(out)


def object_path(identity):
    logical = identity[len("loose:"):] if identity.startswith("loose:") else identity
    parts = [part for part in logical.replace("\\", "/").split("/") if part]
    if parts and parts[0].lower() == "sound":
        parts = parts[1:]
    stem = os.path.splitext(parts[-1])[0]
    dirs = [sanitize(part) for part in parts[:-1]]
    return "/".join([ASSET_ROOT, "Loose"] + dirs + [sanitize(stem)])


def asset_folder_and_name(identity):
    path = object_path(identity)
    folder, name = path.rsplit("/", 1)
    return folder, name


def normalized_path(identity):
    logical = identity[len("loose:"):] if identity.startswith("loose:") else identity
    parts = [sanitize(part) for part in logical.replace("\\", "/").split("/") if part]
    return os.path.join(NORMALIZED_ROOT, *parts) + ".wav"


# ------------------------------------------------------------------------------------------ helpers

def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path, chunk_size=1 << 20):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def read_inputs():
    if not os.path.exists(INPUTS):
        return []
    with open(INPUTS, encoding="utf-8-sig") as handle:
        return json.load(handle).get("records", [])


def read_jsonl(path):
    if not os.path.exists(path):
        return []
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def append_jsonl(path, row):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def write_jsonl(path, rows):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
    os.replace(tmp, path)


def canonical_sha(rows, key):
    lines = [json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows]
    lines.sort()
    return hashlib.sha256(("\n".join(lines) + "\n").encode("utf-8")).hexdigest()


def load_plan():
    return {row["identity"]: row for row in read_jsonl(PLAN)}


def load_assets():
    return {row["identity"]: row for row in read_jsonl(ASSETS)}


def read_command(cli_mode=None, cli_limit=None):
    """Resolve the run mode (uepy forwards no argv; see the module docstring)."""
    mode, limit = cli_mode, cli_limit
    if os.path.exists(COMMAND):
        try:
            with open(COMMAND, encoding="utf-8-sig") as handle:
                payload = json.load(handle)
        except (OSError, json.JSONDecodeError):
            payload = {}
        mode = mode or payload.get("mode")
        if limit is None:
            limit = payload.get("limit")
    if not mode:
        mode = "status"
    if limit is not None:
        limit = int(limit)
    return mode, limit


def command_yes():
    if not os.path.exists(COMMAND):
        return False
    try:
        with open(COMMAND, encoding="utf-8-sig") as handle:
            return bool(json.load(handle).get("yes"))
    except (OSError, json.JSONDecodeError):
        return False


# ------------------------------------------------------------------------------------------- editor

def registry_assets():
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    found = {}
    for entry in registry.get_assets_by_path(ASSET_ROOT, recursive=True):
        found[str(entry.package_name)] = str(entry.asset_class_path.asset_name)
    return found


def make_factory():
    factory = unreal.SoundFactory()
    factory.set_editor_property("auto_create_cue", False)
    factory.set_editor_property("include_attenuation_node", False)
    factory.set_editor_property("include_looping_node", False)
    factory.set_editor_property("include_modulator_node", False)
    return factory


def import_batch(rows):
    """Import one batch. rows are plan rows; returns (imported ledger rows, failures)."""
    tasks = []
    for row in rows:
        folder, name = row["object_path"].rsplit("/", 1)
        task = unreal.AssetImportTask()
        task.filename = row["import_file"]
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
    except Exception as error:  # noqa: BLE001 - report, do not abort silently
        return [], [{"batch_error": "%s: %s" % (type(error).__name__, error)}]

    imported = []
    failures = []
    for row, task in zip(rows, tasks):
        paths = [str(path).split(".")[0] for path in task.imported_object_paths]
        expected = row["object_path"]
        if not paths:
            failures.append({"identity": row["identity"], "problem": "no imported_object_paths",
                             "object_path": expected})
            continue
        if expected not in paths:
            failures.append({"identity": row["identity"], "problem": "unexpected path",
                             "expected": expected, "got": paths})
            continue
        asset = unreal.load_asset(expected)
        if asset is None:
            failures.append({"identity": row["identity"], "problem": "load_asset None",
                             "object_path": expected})
            continue
        if not isinstance(asset, unreal.SoundWave):
            failures.append({"identity": row["identity"], "problem": "class",
                             "object_path": expected,
                             "got": asset.get_class().get_name()})
            continue
        imported.append({
            "identity": row["identity"],
            "object_path": expected,
            "import_file": row["import_file"],
            "import_file_sha256": row["import_file_sha256"],
            "source_bits": row["source_bits"],
            "normalized": row["normalized"],
            "channels": row["channels"],
            "sample_rate": row["sample_rate"],
            "frames": row["frames"],
            "pcm_sha256": row["pcm_sha256"],
            "export_sha256": row["export_sha256"],
        })
    return imported, failures


def asset_properties(asset):
    def value(name):
        try:
            return asset.get_editor_property(name)
        except Exception:  # noqa: BLE001 - absent on some classes
            return None

    return {
        "num_channels": value("num_channels"),
        "sample_rate": value("sample_rate"),
        "total_samples": value("total_samples"),
        "duration": value("duration"),
    }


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
    # Skip the exporter's "read destination and skip if identical" probe: on a first export that
    # read fails and logs a warning per asset (measured on the texture pass).
    task.replace_identical = True
    if not unreal.Exporter.run_asset_export_task(task):
        return None
    if not os.path.exists(target):
        return None
    with open(target, "rb") as handle:
        return handle.read()


def compare_export(row, blob, expected_pcm):
    """Compare one exported WAV with the expected PCM under the exporter projection.

    Returns (ok, detail dict). `detail` carries every counter so the verifier can aggregate.
    """
    detail = {"pcm": 0, "frames": 0, "rate_channels": 0, "blocked": 0}
    try:
        info = parse_wav(blob)
    except WavError as error:
        detail["blocked"] = 1
        detail["error"] = str(error)
        return False, detail
    channels = row["channels"]
    rate = row["sample_rate"]
    frames = row["frames"]
    expected = project_pcm(expected_pcm)
    data = blob[info["data_offset"]:info["data_offset"] + info["data_size"]]
    if info["channels"] != channels or info["rate"] != rate or info["bits"] != 16 \
            or info["align"] != channels * 2:
        detail["rate_channels"] = 1
    if info["data_size"] != len(expected) or len(data) != len(expected):
        detail["frames"] = 1
    elif data != expected:
        detail["pcm"] = 1
    if info["data_size"] // (channels * 2) != frames:
        detail["frames"] = 1
    return not (detail["pcm"] or detail["frames"] or detail["rate_channels"] or detail["blocked"]), detail


def verify_one(row):
    """Export one ledger row and compare; also read back the asset metadata."""
    object_path_value = row["object_path"]
    target = os.path.join(EXPORT_ROOT, "verify_%s.wav"
                          % sha256_bytes(object_path_value.encode("utf-8"))[:16])
    blob = export_wav(object_path_value, target)
    if blob is None:
        return False, {"pcm": 0, "frames": 0, "rate_channels": 0, "blocked": 1,
                       "error": "export failed"}, None
    record = {"identity": row["identity"], "object_path": object_path_value}
    source = source_of(row["identity"])
    info = parse_wav(open(source, "rb").read())
    payload = read_chunk(source, info["data_offset"], info["data_size"])
    if info["bits"] == 8:
        expected_pcm = normalize8(payload)
    elif info["bits"] == 16:
        expected_pcm = payload
    else:
        raise WavError("unexpected source bit depth %d for %s" % (info["bits"], row["identity"]))
    ok, detail = compare_export(row, blob, expected_pcm)

    asset = unreal.load_asset(object_path_value)
    if asset is None:
        detail["blocked"] = 1
        ok = False
    else:
        props = asset_properties(asset)
        if props["num_channels"] is not None and int(props["num_channels"]) != row["channels"]:
            detail["rate_channels"] += 1
            ok = False
        if props["sample_rate"] is not None and int(props["sample_rate"]) != row["sample_rate"]:
            detail["rate_channels"] += 1
            ok = False
        if props["total_samples"] is not None \
                and abs(float(props["total_samples"]) - row["frames"]) > 0.5:
            detail["frames"] += 1
            ok = False
        record["asset"] = props
    exported = parse_wav(blob)
    data = blob[exported["data_offset"]:exported["data_offset"] + exported["data_size"]]
    record["export_sha256"] = sha256_bytes(blob)
    record["data_sha256"] = sha256_bytes(data)
    record["expected_pcm_sha256"] = sha256_bytes(expected_pcm)
    record["expected_export_sha256"] = sha256_bytes(project_pcm(expected_pcm))
    record["ok"] = bool(ok)
    record.update({key: detail[key] for key in ("pcm", "frames", "rate_channels", "blocked")})
    return ok, detail, record


# ------------------------------------------------------------------------------------------- modes

def mode_status():
    log("WAV_RECORDS: %d" % len(wav_records()))
    log("INPUTS: %s" % ("PASS" if os.path.exists(INPUTS) else "pending"))
    log("NORMALIZED: %d" % len(read_jsonl(NORMALIZED)))
    log("PLANNED: %d" % len(read_jsonl(PLAN)))
    log("IMPORTED: %d/%d" % (len(read_jsonl(ASSETS)), DECODED))
    log("IMPORT_FAILURES_LOGGED: %d" % len(read_jsonl(IMPORT_FAILURES)))
    log("VERIFIED_ROWS: %d" % len(read_jsonl(VERIFY)))
    return 0


def mode_verify_inputs():
    ensure_dirs()
    file_missing = 0
    file_mismatch = 0
    files = {}
    for relative, expected in EXPECTED_INPUTS.items():
        path = os.path.join(RESEARCH_ROOT, relative.replace("/", os.sep))
        if not os.path.isfile(path):
            files[relative] = {"expected": expected, "actual": None, "ok": False}
            file_missing += 1
            continue
        actual = sha256_file(path)
        files[relative] = {"expected": expected, "actual": actual, "ok": actual == expected}
        if actual != expected:
            file_mismatch += 1
    with open(RECORDS, "rb") as handle:
        raw = handle.read()
    records_lf = sha256_bytes(raw.replace(b"\r\n", b"\n"))
    files["Reports/audio-records.jsonl"] = {
        "expected": RECORDS_LF_SHA, "actual": records_lf, "ok": records_lf == RECORDS_LF_SHA,
        "disk_sha256": sha256_bytes(raw), "disk_sha256_expected": RECORDS_DISK_SHA,
    }
    if records_lf != RECORDS_LF_SHA:
        file_mismatch += 1

    records = wav_records()
    payload_missing = 0
    payload_mismatch = 0
    parse_failures = 0
    field_mismatch = 0
    rows = []
    examples = []
    for record in records:
        identity = record["identity"]
        path = source_of(identity)
        entry = {"identity": identity, "source": path, "sha256": record["sha256"],
                 "bytes": record["bytes"], "coverage_state": record["coverage_state"],
                 "issues": record.get("issues", [])}
        if not os.path.isfile(path):
            payload_missing += 1
            entry["problem"] = "missing"
            rows.append(entry)
            continue
        if os.path.getsize(path) != record["bytes"]:
            payload_mismatch += 1
            entry["problem"] = "size"
        if sha256_file(path) != record["sha256"]:
            payload_mismatch += 1
            entry["problem"] = "sha256"
        try:
            info = parse_wav(open(path, "rb").read())
        except WavError as error:
            parse_failures += 1
            entry["problem"] = "parse: %s" % error
            rows.append(entry)
            continue
        payload = read_chunk(path, info["data_offset"], info["data_size"])
        frames = info["data_size"] // info["align"] if info["align"] else 0
        entry.update({
            "format": info["format"], "channels": info["channels"], "sample_rate": info["rate"],
            "bits": info["bits"], "align": info["align"], "frames": frames,
            "data_offset": info["data_offset"], "data_size": info["data_size"],
            "data_sha256": sha256_bytes(payload),
            "data_padded": info["data_size"] + (info["data_size"] & 1),
        })
        if info["format"] != 1 or frames != record["frames"] or info["rate"] != record["sample_rate"]:
            field_mismatch += 1
            entry["problem"] = "fields"
        rows.append(entry)

    excluded = [row["identity"] for row in rows if row["identity"] in EXCLUDED]
    decoded = sum(1 for row in rows if row["coverage_state"] == "decoded")
    result = {
        "research_root": RESEARCH_ROOT,
        "wav_records": len(rows),
        "decoded": decoded,
        "excluded": EXCLUDED_COUNT,
        "excluded_identities": list(EXCLUDED),
        "files": files,
        "file_missing": file_missing,
        "file_mismatch": file_mismatch,
        "payload_missing": payload_missing,
        "payload_mismatch": payload_mismatch,
        "parse_failures": parse_failures,
        "field_mismatch": field_mismatch,
        "records": rows,
        "verified_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    with open(INPUTS, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(result, handle, ensure_ascii=False, sort_keys=True, indent=1)

    log("WAV_RECORDS: %d" % len(rows))
    log("DECODED: %d" % decoded)
    log("EXCLUDED: %d" % EXCLUDED_COUNT)
    log("EXCLUDED_IDENTITIES: %s" % ", ".join(excluded))
    log("INPUT_FILE_MISSING: %d" % file_missing)
    log("INPUT_HASH_MISMATCH: %d" % (file_mismatch + payload_mismatch + payload_missing))
    log("INPUT_PARSE_FAILURES: %d" % parse_failures)
    log("INPUT_FIELD_MISMATCH: %d" % field_mismatch)
    ok = (len(rows) == WAV_RECORDS and decoded == DECODED and file_missing == 0
          and file_mismatch == 0 and payload_missing == 0 and payload_mismatch == 0
          and parse_failures == 0 and field_mismatch == 0 and sorted(excluded) == sorted(EXCLUDED))
    log("INPUTS: %s" % ("PASS" if ok else "FAIL"))
    for row in rows[:0]:
        log("  %s" % row)
    return 0 if ok else 1


def mode_normalize():
    ensure_dirs()
    rows = read_inputs()
    if len(rows) != WAV_RECORDS:
        log("NORMALIZE: BLOCKED (inputs.json has %d/%d rows; run --verify-inputs)"
            % (len(rows), WAV_RECORDS))
        return 1
    done = {row["identity"]: row for row in read_jsonl(NORMALIZED)}
    failures = 0
    run = 0
    eight_bit = 0
    for record in rows:
        if record["coverage_state"] != "decoded" or record.get("bits") != 8:
            continue
        eight_bit += 1
        identity = record["identity"]
        if identity in done:
            continue
        source = record["source"]
        payload = read_chunk(source, record["data_offset"], record["data_size"])
        pcm = normalize8(payload)
        if len(pcm) != record["frames"] * record["channels"] * 2:
            failures += 1
            append_jsonl(NORMALIZE_FAILURES, {"identity": identity, "problem": "length"})
            continue
        blob = build_wav(record["channels"], record["sample_rate"], pcm)
        target = normalized_path(identity)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as handle:
            handle.write(blob)
        # Decode the file that will be imported, not the bytes still in memory.
        info = parse_wav(blob)
        back = read_chunk(target, info["data_offset"], info["data_size"])
        expected = array("h", ((value - 128) << 8 for value in payload)).tobytes()
        if back != expected or info["bits"] != 16 or info["channels"] != record["channels"] \
                or info["rate"] != record["sample_rate"]:
            failures += 1
            append_jsonl(NORMALIZE_FAILURES, {"identity": identity, "problem": "roundtrip"})
            continue
        row = {
            "identity": identity,
            "source_sha256": record["sha256"],
            "normalized": os.path.relpath(target, LOCAL_ROOT).replace("\\", "/"),
            "normalized_sha256": sha256_bytes(blob),
            "formula": "(sample_u8 - 128) << 8",
            "channels": info["channels"],
            "sample_rate": info["rate"],
            "frames": record["frames"],
            "pcm_sha256": sha256_bytes(expected),
        }
        append_jsonl(NORMALIZED, row)
        done[identity] = row
        run += 1
    total = len(read_jsonl(NORMALIZED))
    logged = len(read_jsonl(NORMALIZE_FAILURES))
    log("RUN_NORMALIZED: %d" % run)
    log("NORMALIZED_8BIT: %d" % total)
    log("EIGHT_BIT_DECODED: %d" % eight_bit)
    log("NORMALIZE_MISMATCH: %d" % logged)
    ok = total == eight_bit and logged == 0
    log("NORMALIZE: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def plan_row(record):
    identity = record["identity"]
    bits = record["bits"]
    if bits == 8:
        normalized = normalized_path(identity)
        if not os.path.isfile(normalized):
            raise WavError("normalized file missing for %s (run --normalize)" % identity)
        import_file = normalized
        expected_pcm = normalize8(read_chunk(record["source"], record["data_offset"],
                                             record["data_size"]))
    elif bits == 16:
        import_file = record["source"]
        expected_pcm = read_chunk(record["source"], record["data_offset"], record["data_size"])
    else:
        raise WavError("unexpected bits %d" % bits)
    return {
        "identity": identity,
        "object_path": object_path(identity),
        "import_file": import_file,
        "import_file_sha256": sha256_file(import_file),
        "source_bits": bits,
        "normalized": bits == 8,
        "channels": record["channels"],
        "sample_rate": record["sample_rate"],
        "frames": record["frames"],
        "pcm_sha256": sha256_bytes(expected_pcm),
        "export_sha256": sha256_bytes(project_pcm(expected_pcm)),
    }


def mode_names():
    ensure_dirs()
    rows = read_inputs()
    if len(rows) != WAV_RECORDS:
        log("NAMING: BLOCKED (inputs.json has %d/%d rows)" % (len(rows), WAV_RECORDS))
        return 1
    plan = []
    failures = 0
    owners = {}
    duplicates = []
    longest = ("", 0)
    for record in rows:
        if record["coverage_state"] != "decoded":
            continue
        try:
            row = plan_row(record)
        except WavError as error:
            failures += 1
            log("  NAMING_FAIL: %s (%s)" % (record["identity"], error))
            continue
        key = row["object_path"].lower()
        if key in owners:
            duplicates.append((row["object_path"], owners[key], row["identity"]))
        owners[key] = row["identity"]
        if len(row["object_path"]) > longest[1]:
            longest = (row["object_path"], len(row["object_path"]))
        plan.append(row)
    write_jsonl(PLAN, plan)
    log("NAMED_ASSETS: %d" % len(plan))
    log("DUPLICATE_PATHS: %d" % len(duplicates))
    log("LONGEST_ASSET_PATH: %d" % longest[1])
    for item in duplicates[:5]:
        log("  DUPLICATE: %s" % " | ".join(item))
    ok = len(plan) == DECODED and not duplicates and failures == 0
    log("NAMING: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def select_pilot(plan):
    """6 covering records: stereo, 44.1k, 22.05k, 8k, 8-bit normalized, longest path."""
    picks = []
    seen = set()

    def take(predicate, label):
        for row in plan:
            if row["identity"] in seen:
                continue
            if predicate(row):
                seen.add(row["identity"])
                picks.append(row)
                log("  PILOT_PICK %-34s <- %s" % (row["identity"], label))
                return
        log("  PILOT_MISSING: %s" % label)

    take(lambda row: row["channels"] == 2, "stereo")
    take(lambda row: row["sample_rate"] == 44100 and row["channels"] == 1, "44100 mono")
    take(lambda row: row["sample_rate"] == 22050 and not row["normalized"], "22050 16-bit")
    take(lambda row: row["sample_rate"] == 8000, "8000")
    take(lambda row: row["normalized"], "8-bit normalized")
    longest = max(plan, key=lambda row: len(row["identity"]))
    if longest["identity"] not in seen:
        seen.add(longest["identity"])
        picks.append(longest)
        log("  PILOT_PICK %-34s <- longest identity" % longest["identity"])
    return picks


def mode_pilot():
    ensure_dirs()
    if unreal is None:
        log("PILOT: FAIL (needs the editor; run through Tools/uepy.sh)")
        return 1
    plan = list(load_plan().values())
    if len(plan) != DECODED:
        log("PILOT: BLOCKED (plan %d/%d; run --names)" % (len(plan), DECODED))
        return 1
    picks = select_pilot(plan)
    if len(picks) != 6:
        log("PILOT: FAIL (only %d covering records)" % len(picks))
        return 1
    ledger = load_assets()
    registry = registry_assets()
    failures = 0
    for row in picks:
        identity = row["identity"]
        if identity in ledger and row["object_path"] in registry:
            imported = ledger[identity]
        else:
            if row["object_path"] in registry:
                log("PILOT FAIL %s (asset exists outside the ledger)" % identity)
                failures += 1
                continue
            imported_rows, errors = import_batch([row])
            if errors or not imported_rows:
                failures += 1
                log("PILOT FAIL %s import=%s %s" % (identity, bool(imported_rows), errors))
                continue
            imported = imported_rows[0]
            append_jsonl(ASSETS, imported)
            ledger[identity] = imported
        ok, detail, record = verify_one(imported)
        log("PILOT %s %s %s" % ("OK" if ok else "FAIL", identity,
                                "pcm=%d frames=%d rate=%d" % (detail["pcm"], detail["frames"],
                                                              detail["rate_channels"])))
        if not ok:
            failures += 1
    log("PILOT: %d/6" % (6 - failures))
    log("PILOT: %s" % ("PASS" if failures == 0 else "FAIL"))
    return 0 if failures == 0 else 1


def mode_import(limit):
    ensure_dirs()
    if unreal is None:
        log("IMPORT: FAIL (needs the editor; run through Tools/uepy.sh)")
        return 1
    plan = load_plan()
    if len(plan) != DECODED:
        log("IMPORT: BLOCKED (plan %d/%d; run --names)" % (len(plan), DECODED))
        return 1
    ledger = load_assets()
    registry = registry_assets()
    pending = []
    collisions = 0
    for row in plan.values():
        path = row["object_path"]
        if row["identity"] in ledger and path in registry:
            continue
        if path in registry:
            collisions += 1
            append_jsonl(IMPORT_FAILURES, {"identity": row["identity"],
                                           "problem": "collision_existing_asset",
                                           "object_path": path})
            continue
        pending.append(row)
    pending.sort(key=lambda row: row["object_path"].lower())
    chunk = pending if limit is None else pending[:limit]
    imported, failures = import_batch(chunk) if chunk else ([], [])
    for row in imported:
        append_jsonl(ASSETS, row)
    for row in failures:
        append_jsonl(IMPORT_FAILURES, row)
        log("  IMPORT_FAIL: %s (%s)" % (row.get("identity"), row.get("problem")))

    total = len(read_jsonl(ASSETS))
    failed = len({row.get("identity") for row in read_jsonl(IMPORT_FAILURES)
                  if row.get("identity")})
    classes = registry_assets()
    soundcues = [path for path, klass in classes.items() if klass == "SoundCue"]
    log("RUN_IMPORTED: %d" % len(imported))
    log("SKIPPED_EXISTING: %d" % (len(plan) - len(pending)))
    log("IMPORTED: %d/%d" % (total, DECODED))
    log("IMPORT_FAILED: %d" % failed)
    log("SOUNDCUE_ASSETS_CREATED: %d" % len(soundcues))
    for path in soundcues[:5]:
        log("  SOUNDCUE: %s" % path)
    ok = total == DECODED and failed == 0 and not soundcues and collisions == 0
    if ok:
        log("IMPORT: PASS")
    else:
        log("IMPORT: PENDING (%d remaining)" % (len(pending) - len(chunk)))
    return 0 if ok else 1


def mode_rollback(yes):
    if not yes:
        log("ROLLBACK: refused (set yes=true in command.json)")
        return 1
    deleted = False
    if unreal is not None and unreal.EditorAssetLibrary.does_directory_exist(ASSET_ROOT):
        deleted = unreal.EditorAssetLibrary.delete_directory(ASSET_ROOT)
    root = LOCAL_ROOT
    if os.path.isdir(root):
        for folder, _dirs, names in os.walk(root, topdown=False):
            for name in names:
                os.remove(os.path.join(folder, name))
            for name in _dirs:
                os.rmdir(os.path.join(folder, name))
        os.rmdir(root)
    log("ROLLBACK: assets_deleted=%s local_removed=%s" % (deleted, not os.path.isdir(root)))
    return 0


def cli():
    args = sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else []
    mode = None
    limit = None
    yes = False
    index = 0
    while index < len(args):
        token = args[index]
        if token == "--limit" and index + 1 < len(args):
            limit = int(args[index + 1])
            index += 2
            continue
        if token == "--yes":
            yes = True
        elif token.startswith("--"):
            mode = token[2:]
        index += 1
    command_mode, command_limit = read_command(mode, limit)
    if limit is None:
        limit = command_limit
    return command_mode, limit, yes or command_yes()


def main():
    mode, limit, yes = cli()
    if mode == "status":
        return mode_status()
    if mode == "verify-inputs":
        return mode_verify_inputs()
    if mode == "normalize":
        return mode_normalize()
    if mode == "names":
        return mode_names()
    if mode == "pilot":
        return mode_pilot()
    if mode == "import":
        return mode_import(limit if limit is not None else 100)
    if mode == "rollback":
        return mode_rollback(yes)
    log("UNKNOWN MODE: %r (see the module docstring)" % mode)
    return 1


if __name__ in ("__mcp__", "__main__"):
    _exit_code = main()
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
