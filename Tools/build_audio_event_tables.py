"""LXJ-563: SoundList SNDIDX + BEFF #SOUNDNUM -> two official UE UDataTables.

Pure Python (CSV generation / --check):

    py Tools/build_audio_event_tables.py --check
        compare Assets/Audio/SoundList.csv and SoundEvents.csv with the frozen research ledgers
        (SHA-256 pinned), print counts.  Expected last line:
        AUDIO_EVENT_TABLE_SOURCE: PASS soundlist=1675 refs=5763 unique_sndidx=399

    py Tools/build_audio_event_tables.py
        write the two CSV files (no editor needed).

Inside the editor (bash Tools/uepy.sh Tools/build_audio_event_tables.py):
    write the CSV files, then create/load the UDataTable assets with UDataTableFactory and fill
    them through UDataTableFunctionLibrary::FillDataTableFromCSVFile
    (Runtime/Engine/Classes/Kismet/DataTableFunctionLibrary.h:183), saving each asset.
    Expected last line: AUDIO_EVENT_TABLE_IMPORT: PASS soundlist=1675 events=5763 tables=2

Data source (read-only research checkout, block 4AD):
    Reports/audio-soundlist-records.jsonl     1675 SoundList rows (sndidx 0..1674)
    Reports/audio-soundnum-references.jsonl  5763 BEFF #SOUNDNUM references (ledger order)
    Reports/audio-event-map.json / audio-event-map-validation.json (report + validation hashes)
The importer ledger object paths come from the LXJ-455 (Loose) and LXJ-462 (Mp3) naming rules;
when Saved/ReplicaAudio*/assets.jsonl are present they are compared against the derived path.
"""

import csv
import hashlib
import io
import json
import os
import re
import sys
from collections import Counter

try:
    import unreal
except ImportError:  # plain py run: CSV-only half
    unreal = None


def _project_dir():
    if unreal is not None:
        return os.path.normpath(str(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


PROJECT = _project_dir()
RESEARCH = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")

SOUNDLIST_LEDGER = os.path.join(RESEARCH, "Reports", "audio-soundlist-records.jsonl")
SOUNDNUM_LEDGER = os.path.join(RESEARCH, "Reports", "audio-soundnum-references.jsonl")
EVENT_REPORT = os.path.join(RESEARCH, "Reports", "audio-event-map.json")
EVENT_VALIDATION = os.path.join(RESEARCH, "Reports", "audio-event-map-validation.json")

CSV_DIR = os.path.join(PROJECT, "Assets", "Audio")
SOUNDLIST_CSV = os.path.join(CSV_DIR, "SoundList.csv")
SOUNDEVENTS_CSV = os.path.join(CSV_DIR, "SoundEvents.csv")

TABLE_DIR = "/Game/Replica/AudioEvent"
SOUNDLIST_TABLE_NAME = "DT_SoundList"
SOUNDEVENTS_TABLE_NAME = "DT_SoundEvents"
SOUNDLIST_TABLE = TABLE_DIR + "/" + SOUNDLIST_TABLE_NAME
SOUNDEVENTS_TABLE = TABLE_DIR + "/" + SOUNDEVENTS_TABLE_NAME

SOUNDLIST_COLUMNS = ("Name", "SndIdx", "File", "Loop", "Streaming", "MinDistance",
                     "MaxDistance", "Volume", "Resolution", "SourceIdentity", "AssetPath",
                     "AssetState")
SOUNDEVENT_COLUMNS = ("Name", "Seq", "Beff", "SndIdx")

INPUT_SHA256 = {
    SOUNDLIST_LEDGER: "b9c74b433e276e7e832631c336df39b94a5e317b76eb8bfcec8b015f0722d893",
    SOUNDNUM_LEDGER: "d070ef064f40d40693a5903444f2923312f7483384295afe9bad232471c7fd1a",
    EVENT_REPORT: "07438a59e23f02526a6ff1b52687d066c9aab38d0595db2c75e0a653f5592655",
    EVENT_VALIDATION: "a9254c17e866697bbe305d402bf9eb42b5ee5c296cfba0926f143e3eee9d77f6",
}

SOUNDLIST_COUNT = 1675
REF_COUNT = 5763
UNIQUE_SNDIDX = 399
UNIQUE_BEFF = 2471
DISTINCT_PAIRS = 5687

EXPECTED_RESOLUTION = {"resolved_path": 488, "resolved_basename": 2, "missing": 267,
                       "null_placeholder": 918}
EXPECTED_ASSET_STATE = {"asset": 488, "source_excluded": 2, "missing_source": 267,
                        "null_placeholder": 918}
EXCLUDED_SNDIDX = {
    191: "loose:Sound/monster/M170_Hit.wav",
    403: "loose:Sound/effect/eff_max2.wav",
}

_KEEP = re.compile(r"[A-Za-z0-9_-]")


def log(message):
    print(message, flush=True)


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(1 << 20)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def read_jsonl(path):
    rows = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def sanitize(text):
    """Same rule as Tools/replica_wav_import.py:sanitize (asset name characters)."""
    out = []
    for char in text:
        if _KEEP.match(char):
            out.append(char)
        elif ord(char) > 127:
            out.append("u%04X" % ord(char))
        else:
            out.append("_")
    return "".join(out)


def asset_object_path(identity):
    """LXJ-455/462 object path for a `loose:Sound/...` identity (derived, not read from disk)."""
    logical = identity[len("loose:"):] if identity.startswith("loose:") else identity
    parts = [part for part in logical.replace("\\", "/").split("/") if part]
    if parts and parts[0].lower() == "sound":
        parts = parts[1:]
    stem = os.path.splitext(parts[-1])[0]
    if logical.lower().endswith(".mp3"):
        return "/Game/Replica/Audio/Mp3/" + sanitize(stem)
    dirs = [sanitize(part) for part in parts[:-1]]
    return "/".join(["/Game/Replica/Audio/Loose"] + dirs + [sanitize(stem)])


def saved_asset_ledger():
    """Optional cross-check: the identity -> object_path ledgers written by LXJ-455 and LXJ-462."""
    found = {}
    for relative in (os.path.join("Saved", "ReplicaAudio", "assets.jsonl"),
                     os.path.join("Saved", "ReplicaAudioMp3", "assets.jsonl")):
        path = os.path.join(PROJECT, relative)
        if os.path.exists(path):
            for row in read_jsonl(path):
                found[row["identity"]] = row["object_path"]
    return found


def input_problems():
    problems = []
    for path, expected in INPUT_SHA256.items():
        if not os.path.exists(path):
            problems.append("missing input: %s" % path)
        elif sha256_file(path) != expected:
            problems.append("SHA-256 mismatch: %s" % path)
    return problems


def build():
    """Read the two ledgers, return (soundlist_rows, event_rows, stats, problems)."""
    problems = list(input_problems())
    if problems:
        return [], [], {}, problems

    soundlist = read_jsonl(SOUNDLIST_LEDGER)
    references = read_jsonl(SOUNDNUM_LEDGER)
    report = json.load(open(EVENT_REPORT, encoding="utf-8"))
    validation = json.load(open(EVENT_VALIDATION, encoding="utf-8"))

    if len(soundlist) != SOUNDLIST_COUNT:
        problems.append("SoundList rows %d != %d" % (len(soundlist), SOUNDLIST_COUNT))
    if [row["sndidx"] for row in soundlist] != list(range(SOUNDLIST_COUNT)):
        problems.append("sndidx is not 0..%d in file order" % (SOUNDLIST_COUNT - 1))
    resolution = Counter(row["resolution"] for row in soundlist)
    if dict(resolution) != EXPECTED_RESOLUTION:
        problems.append("resolution counts %r != %r" % (dict(resolution), EXPECTED_RESOLUTION))
    if report.get("checks", {}).get("records") != len(soundlist):
        problems.append("report records != ledger rows")
    if validation.get("status") != "pass":
        problems.append("research validation status is not pass")

    ledgers = saved_asset_ledger()
    sound_rows = []
    states = Counter()
    for row in soundlist:
        index = row["sndidx"]
        res = row["resolution"]
        identity = row.get("resolved_identity") or ""
        if res == "null_placeholder":
            state, path = "null_placeholder", ""
        elif res == "missing":
            state, path = "missing_source", ""
        elif res in ("resolved_path", "resolved_basename"):
            if index in EXCLUDED_SNDIDX:
                if identity != EXCLUDED_SNDIDX[index]:
                    problems.append("sndidx %d excluded identity is %r" % (index, identity))
                state, path = "source_excluded", ""
            else:
                state, path = "asset", asset_object_path(identity)
                if ledgers:
                    actual = ledgers.get(identity)
                    if actual is None:
                        problems.append("sndidx %d identity not in import ledger: %s" % (index, identity))
                    elif actual != path:
                        problems.append("sndidx %d path %r != ledger %r" % (index, path, actual))
        else:
            problems.append("sndidx %d unknown resolution %r" % (index, res))
            state, path = res, ""
        states[state] += 1
        sound_rows.append({
            "Name": str(index),
            "SndIdx": str(index),
            "File": row.get("file", ""),
            "Loop": str(row["loop"]),
            "Streaming": str(row["streaming"]),
            "MinDistance": str(row["min_distance"]),
            "MaxDistance": str(row["max_distance"]),
            "Volume": str(row["volume"]),
            "Resolution": res,
            "SourceIdentity": identity,
            "AssetPath": path,
            "AssetState": state,
        })
    if dict(states) != EXPECTED_ASSET_STATE:
        problems.append("asset state counts %r != %r" % (dict(states), EXPECTED_ASSET_STATE))

    event_rows = []
    referenced = set()
    for seq, ref in enumerate(references):
        if not ref.get("exists_in_soundlist"):
            problems.append("reference %d sndidx %d missing from SoundList" % (seq, ref["sndidx"]))
        referenced.add(ref["sndidx"])
        event_rows.append({
            "Name": "EV%04d" % seq,
            "Seq": str(seq),
            "Beff": ref["beff_logical_path"],
            "SndIdx": str(ref["sndidx"]),
        })
    if len(references) != REF_COUNT:
        problems.append("reference rows %d != %d" % (len(references), REF_COUNT))
    if len(referenced) != UNIQUE_SNDIDX:
        problems.append("unique referenced sndidx %d != %d" % (len(referenced), UNIQUE_SNDIDX))
    if referenced - {row["sndidx"] for row in soundlist}:
        problems.append("references point outside SoundList")
    beff_count = len({ref["beff_logical_path"] for ref in references})
    if beff_count != UNIQUE_BEFF:
        problems.append("unique beff %d != %d" % (beff_count, UNIQUE_BEFF))
    pairs = len({(ref["beff_logical_path"], ref["sndidx"]) for ref in references})
    if pairs != DISTINCT_PAIRS:
        problems.append("distinct (beff,sndidx) %d != %d" % (pairs, DISTINCT_PAIRS))
    if validation.get("checks", {}).get("beff_soundnum", {}).get("references") != len(references):
        problems.append("validation references != ledger rows")

    stats = {
        "resolution": dict(resolution),
        "asset_state": dict(states),
        "refs": len(references),
        "unique_sndidx": len(referenced),
        "unique_beff": beff_count,
        "distinct_pairs": pairs,
        "asset_ledger_rows": len(ledgers),
    }
    return sound_rows, event_rows, stats, problems


def render_csv(columns, rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(columns), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return stream.getvalue()


def write_csv():
    sound_rows, event_rows, stats, problems = build()
    if problems:
        return None, None, stats, problems
    os.makedirs(CSV_DIR, exist_ok=True)
    with open(SOUNDLIST_CSV, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(render_csv(SOUNDLIST_COLUMNS, sound_rows))
    with open(SOUNDEVENTS_CSV, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(render_csv(SOUNDEVENT_COLUMNS, event_rows))
    return sound_rows, event_rows, stats, problems


def check_csv():
    sound_rows, event_rows, stats, problems = build()
    if not problems:
        for path, columns, rows in ((SOUNDLIST_CSV, SOUNDLIST_COLUMNS, sound_rows),
                                    (SOUNDEVENTS_CSV, SOUNDEVENT_COLUMNS, event_rows)):
            if not os.path.exists(path):
                problems.append("missing CSV: %s" % path)
                continue
            with open(path, encoding="utf-8", newline="") as handle:
                actual = handle.read().replace("\r\n", "\n")
            expected = render_csv(columns, rows)
            if actual != expected:
                problems.append("CSV differs from the ledger-derived rows: %s" % path)
    if problems:
        for problem in problems:
            log("PROBLEM: %s" % problem)
        log("AUDIO_EVENT_TABLE_SOURCE: FAIL problems=%d" % len(problems))
        return 1
    res = stats["resolution"]
    st = stats["asset_state"]
    log("SOUNDLIST: rows=%d sndidx=0..%d resolved_path=%d resolved_basename=%d missing=%d null_placeholder=%d"
        % (SOUNDLIST_COUNT, SOUNDLIST_COUNT - 1, res["resolved_path"], res["resolved_basename"],
           res["missing"], res["null_placeholder"]))
    log("ASSETS: asset=%d source_excluded=%d missing_source=%d null_placeholder=%d ledger_rows=%d"
        % (st["asset"], st["source_excluded"], st["missing_source"], st["null_placeholder"],
           stats["asset_ledger_rows"]))
    log("SOUND_EVENTS: refs=%d beff=%d unique_sndidx=%d distinct_pairs=%d"
        % (stats["refs"], stats["unique_beff"], stats["unique_sndidx"], stats["distinct_pairs"]))
    log("CSV: PASS %s (%d rows) %s (%d rows)"
        % (os.path.relpath(SOUNDLIST_CSV, PROJECT).replace("\\", "/"), len(sound_rows),
           os.path.relpath(SOUNDEVENTS_CSV, PROJECT).replace("\\", "/"), len(event_rows)))
    log("AUDIO_EVENT_TABLE_SOURCE: PASS soundlist=%d refs=%d unique_sndidx=%d"
        % (len(sound_rows), len(event_rows), stats["unique_sndidx"]))
    return 0


def _fill_table(name, csv_path, struct, columns):
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    asset_path = TABLE_DIR + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        table = unreal.EditorAssetLibrary.load_asset(asset_path)
    else:
        factory = unreal.DataTableFactory()
        factory.set_editor_property("struct", struct)
        table = tools.create_asset(name, TABLE_DIR, unreal.DataTable, factory)
    if table is None:
        return None, "could not create/load %s" % asset_path
    filled = unreal.DataTableFunctionLibrary.fill_data_table_from_csv_file(table, csv_path, struct)
    if not filled:
        return None, "FillDataTableFromCSVFile failed: %s" % csv_path
    if not unreal.EditorAssetLibrary.save_loaded_asset(table):
        return None, "save_loaded_asset failed: %s" % asset_path
    row_names = list(unreal.DataTableFunctionLibrary.get_data_table_row_names(table))
    return row_names, ""


def import_tables():
    if unreal is None:
        log("AUDIO_EVENT_TABLE_IMPORT: SKIP (no unreal; CSV written only)")
        return 0
    sound_struct = unreal.LXJSoundListRow.static_struct()
    event_struct = unreal.LXJSoundEventRow.static_struct()
    problems = []
    sound_names, error = _fill_table(SOUNDLIST_TABLE_NAME, SOUNDLIST_CSV, sound_struct, SOUNDLIST_COLUMNS)
    if error:
        problems.append(error)
    event_names, error = _fill_table(SOUNDEVENTS_TABLE_NAME, SOUNDEVENTS_CSV, event_struct, SOUNDEVENT_COLUMNS)
    if error:
        problems.append(error)
    if not problems:
        if len(sound_names) != SOUNDLIST_COUNT:
            problems.append("DT_SoundList rows %d != %d" % (len(sound_names), SOUNDLIST_COUNT))
        if len(event_names) != REF_COUNT:
            problems.append("DT_SoundEvents rows %d != %d" % (len(event_names), REF_COUNT))
    if problems:
        for problem in problems:
            log("PROBLEM: %s" % problem)
        log("AUDIO_EVENT_TABLE_IMPORT: FAIL problems=%d" % len(problems))
        return 1
    log("AUDIO_EVENT_TABLE_IMPORT: PASS soundlist=%d events=%d tables=2"
        % (len(sound_names), len(event_names)))
    return 0


def main(argv):
    args = list(argv)
    if "--check" in args:
        return check_csv()
    sound_rows, event_rows, stats, problems = write_csv()
    if problems:
        for problem in problems:
            log("PROBLEM: %s" % problem)
        log("AUDIO_EVENT_TABLE_SOURCE: FAIL problems=%d" % len(problems))
        return 1
    log("CSV: wrote %s (%d rows), %s (%d rows)"
        % (os.path.relpath(SOUNDLIST_CSV, PROJECT).replace("\\", "/"), len(sound_rows),
           os.path.relpath(SOUNDEVENTS_CSV, PROJECT).replace("\\", "/"), len(event_rows)))
    if unreal is None:
        log("AUDIO_EVENT_TABLE_SOURCE: PASS soundlist=%d refs=%d unique_sndidx=%d"
            % (len(sound_rows), len(event_rows), stats["unique_sndidx"]))
        log("CSV only: run `bash Tools/uepy.sh Tools/build_audio_event_tables.py` inside the editor to import the tables")
        return 0
    return import_tables()


if __name__ in ("__mcp__", "__main__"):
    _exit_code = main(sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else [])
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
