"""LXJ-563 readback check (inside the editor, after build_audio_event_tables.py imported the tables).

    bash Tools/uepy.sh Tools/audio_event_table_check.py
    # expected: AUDIO_EVENT_TABLES: PASS soundlist=1675 events=5763 refs=5763 unique_sndidx=399
    #                      assets=488 excluded=2 missing=267 null=918

Checks, against the frozen research ledgers (via build_audio_event_tables.build()):
  * both assets exist and are UDataTable with the right row struct;
  * DT_SoundList row names = 0..1674 and all 11 columns equal the ledger-derived CSV row for row;
  * DT_SoundEvents row names = EV0000..EV5762 and Seq / Beff / SndIdx equal the ledger row for row
    (duplicates kept, order = ledger order); every SndIdx exists in DT_SoundList;
  * 488 AssetPath values load as USoundWave and report exactly that object path; 2 source_excluded
    + 267 missing_source + 918 null_placeholder have an empty AssetPath.
Read-only: never saves, creates or deletes assets.
"""

import os
import sys

import unreal

_TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

# The editor keeps sys.modules across run_python calls; force a fresh helper import (gotcha #155).
sys.modules.pop("build_audio_event_tables", None)
import build_audio_event_tables as B  # noqa: E402


def log(message):
    print(message, flush=True)


def read_table(path, struct_name, columns, problems):
    table = unreal.load_asset(path)
    if table is None:
        problems.append("table missing: %s" % path)
        return None
    if not isinstance(table, unreal.DataTable):
        problems.append("%s is not a UDataTable (%s)" % (path, table.get_class().get_name()))
        return None
    row_struct = unreal.DataTableFunctionLibrary.get_data_table_row_struct(table)
    got_struct = row_struct.get_name() if row_struct else "?"
    if got_struct != struct_name:
        problems.append("%s row struct %s != %s" % (path, got_struct, struct_name))
    names = [str(name) for name in unreal.DataTableFunctionLibrary.get_data_table_row_names(table)]
    arrays = {}
    for column in columns:
        if column == "Name":
            continue
        arrays[column] = [str(value) for value in
                          unreal.DataTableFunctionLibrary.get_data_table_column_as_string(table, column)]
        if len(arrays[column]) != len(names):
            problems.append("%s column %s has %d values for %d rows"
                            % (path, column, len(arrays[column]), len(names)))
    rows = {}
    for index, name in enumerate(names):
        row = {"Name": name}
        for column in columns:
            if column != "Name":
                row[column] = arrays[column][index] if index < len(arrays[column]) else "<missing>"
        rows[name] = row
    log("TABLE: %s rows=%d struct=%s" % (path, len(names), got_struct))
    return rows


def compare_rows(label, expected, actual, columns, problems):
    if actual is None:
        return 0
    if len(actual) != len(expected):
        problems.append("%s rows %d != expected %d" % (label, len(actual), len(expected)))
    missing = [name for name in expected if name not in actual]
    extra = [name for name in actual if name not in expected]
    if missing:
        problems.append("%s missing row names e.g. %s" % (label, missing[:5]))
    if extra:
        problems.append("%s extra row names e.g. %s" % (label, extra[:5]))
    diffs = []
    for name, want in expected.items():
        got = actual.get(name)
        if got is None:
            continue
        for column in columns:
            if got.get(column) != want.get(column):
                diffs.append("%s %s: %r != %r" % (name, column, got.get(column), want.get(column)))
                if len(diffs) >= 12:
                    break
        if len(diffs) >= 12:
            break
    if diffs:
        problems.append("%s column mismatches: %s" % (label, " | ".join(diffs)))
    return len(expected) - len(missing)


def main():
    sound_rows, event_rows, stats, problems = B.build()
    if problems:
        for problem in problems:
            log("PROBLEM: %s" % problem)
        log("AUDIO_EVENT_TABLES: FAIL ledger-derived expectations had %d problem(s)" % len(problems))
        return 1

    expected_sound = {row["Name"]: row for row in sound_rows}
    expected_events = {row["Name"]: row for row in event_rows}
    actual_sound = read_table(B.SOUNDLIST_TABLE, "LXJSoundListRow", B.SOUNDLIST_COLUMNS, problems)
    actual_events = read_table(B.SOUNDEVENTS_TABLE, "LXJSoundEventRow", B.SOUNDEVENT_COLUMNS, problems)
    sound_compared = compare_rows("DT_SoundList", expected_sound, actual_sound, B.SOUNDLIST_COLUMNS, problems)
    events_compared = compare_rows("DT_SoundEvents", expected_events, actual_events,
                                   B.SOUNDEVENT_COLUMNS, problems)

    if actual_sound is not None:
        names = set(actual_sound)
        if names != {str(index) for index in range(B.SOUNDLIST_COUNT)}:
            problems.append("DT_SoundList row names are not 0..%d" % (B.SOUNDLIST_COUNT - 1))
        for name, row in actual_sound.items():
            if row["SndIdx"] != name:
                problems.append("DT_SoundList %s SndIdx %s != row name" % (name, row["SndIdx"]))
                break
        for name, row in actual_sound.items():
            if row["AssetState"] == "asset" and not row["AssetPath"]:
                problems.append("asset row %s has empty AssetPath" % name)
                break
            if row["AssetState"] != "asset" and row["AssetPath"]:
                problems.append("non-asset row %s has AssetPath %s" % (name, row["AssetPath"]))
                break
        loaded = 0
        load_failures = []
        for name in sorted(actual_sound, key=int):
            row = actual_sound[name]
            if row["AssetState"] != "asset":
                continue
            asset = unreal.load_asset(row["AssetPath"])
            if asset is None:
                load_failures.append("%s -> %s is None" % (name, row["AssetPath"]))
            elif not isinstance(asset, unreal.SoundWave):
                load_failures.append("%s -> %s is %s" % (name, row["AssetPath"], asset.get_class().get_name()))
            else:
                loaded += 1
                path = asset.get_path_name().split(".")[0]
                if path != row["AssetPath"]:
                    load_failures.append("%s -> %s != %s" % (name, row["AssetPath"], path))
        if load_failures:
            problems.append("SoundWave load failures: %s" % " | ".join(load_failures[:8]))
        log("ASSETS: loaded_SoundWave=%d asset_rows=%d state_counts=%s"
            % (loaded, sum(1 for r in actual_sound.values() if r["AssetState"] == "asset"),
               ",".join("%s=%d" % (key, sum(1 for r in actual_sound.values() if r["AssetState"] == key))
                        for key in ("asset", "source_excluded", "missing_source", "null_placeholder"))))
    else:
        loaded = 0

    if actual_events is not None and actual_sound is not None:
        known = set(actual_sound)
        outside = sorted({row["SndIdx"] for row in actual_events.values() if row["SndIdx"] not in known},
                         key=lambda text: int(text) if text.isdigit() else 0)
        if outside:
            problems.append("DT_SoundEvents SndIdx outside DT_SoundList: %s" % outside[:10])
        referenced = {row["SndIdx"] for row in actual_events.values()}
        if len(referenced) != B.UNIQUE_SNDIDX:
            problems.append("DT_SoundEvents unique SndIdx %d != %d" % (len(referenced), B.UNIQUE_SNDIDX))
        log("REFERENCES: rows=%d unique_sndidx=%d outside_soundlist=%d"
            % (len(actual_events), len(referenced), len(outside)))

    if problems:
        for problem in problems:
            log("PROBLEM: %s" % problem)
        log("AUDIO_EVENT_TABLES: FAIL problems=%d" % len(problems))
        return 1

    state_counts = {
        "assets": sum(1 for row in actual_sound.values() if row["AssetState"] == "asset"),
        "excluded": sum(1 for row in actual_sound.values() if row["AssetState"] == "source_excluded"),
        "missing": sum(1 for row in actual_sound.values() if row["AssetState"] == "missing_source"),
        "null": sum(1 for row in actual_sound.values() if row["AssetState"] == "null_placeholder"),
    }
    log("AUDIO_EVENT_TABLES: PASS soundlist=%d events=%d refs=%d unique_sndidx=%d assets=%d excluded=%d missing=%d null=%d"
        % (sound_compared, events_compared, len(actual_events), B.UNIQUE_SNDIDX, state_counts["assets"],
           state_counts["excluded"], state_counts["missing"], state_counts["null"]))
    return 0


if __name__ in ("__mcp__", "__main__"):
    _exit_code = main()
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
