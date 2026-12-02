"""Authoritative CN2025 character source schema and read-only regression audit.

The Taiwan client source explains the runtime mechanism (ITEM_INFO.Part3DModelNum ->
ModList_[gender][index]), but its field order must not be used to number columns in the
newer CN2025 decoded ItemList. For the CN2025 table, col32 is the effective model-list
index. This is measured over every non-zero visual row, not inferred from one item.

    py Tools/character_source_schema.py --check

Expected final line: CHARACTER_SOURCE_SCHEMA: PASS
No UE assets, research files, or project data are modified.
"""

import argparse
import csv
import io
import os
from collections import Counter

STUDY = r"C:\Users\tk\Desktop\moxiang-study"
ITEM_TABLE = os.path.join(STUDY, "tables", "Resource_ItemList.bin.csv")
MODLIST_DIR = os.path.join(STUDY, "final_decoded", "ui_and_config", "Resource_Client")

PART_TYPE_COLUMN = 30
LEGACY_COLUMN = 3
MODEL_INDEX_COLUMN = 32
VISUAL_PART_TYPES = frozenset({"0", "1", "2", "3", "6", "8", "9"})
EXPECTED_ITEM_ROWS = 18915
EXPECTED_MODLIST_ROWS = 954
EXPECTED_VISUAL_ROWS = 11819
EXPECTED_LEGACY_MISMATCHES = 4223
EXPECTED_LOWER_MOD_ONLY = {"M": 478, "W": 465}

EXPECTED_SAMPLES = {
    "11000": "11000.mod",  # index zero is valid for this item; zero elsewhere may also be a default empty value
    "12050": "11210.mod",
    "24250": "23250_lod2.mod",
    "28250": "27250.mod",
    "36300": "Champion_M_Head.MOD",
}


class SourceSchemaError(ValueError):
    """The source layout is missing, inconsistent, or outside the audited CN2025 schema."""


def parse_client_modlist(text, source="<memory>"):
    """Read BaseObjectFile + declared count + exactly that many resource names."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if len(lines) < 3:
        raise SourceSchemaError("%s: expected base object, count, and entries" % source)
    try:
        declared = int(lines[1])
    except ValueError as error:
        raise SourceSchemaError("%s: invalid declared count %r" % (source, lines[1])) from error
    entries = lines[2:]
    if declared != len(entries):
        raise SourceSchemaError("%s: declares %d entries, found %d" % (source, declared, len(entries)))
    return {"base_object": lines[0], "declared_count": declared, "entries": entries}


def read_client_modlist(path):
    with io.open(path, encoding="utf-8-sig") as handle:
        return parse_client_modlist(handle.read(), path)


def modlist_path(sex):
    return os.path.join(MODLIST_DIR, "ModList_%s.bin.txt" % sex)


def read_item_rows(path=ITEM_TABLE):
    with io.open(path, encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def model_index(row):
    """Return the CN2025 model-list index; never fall back to legacy col3/col31."""
    try:
        return int(row["col%d" % MODEL_INDEX_COLUMN])
    except (KeyError, TypeError, ValueError) as error:
        raise SourceSchemaError("item %r has no integer col32 model index" % row.get("id")) from error


def resolve_item_model(row, entries):
    """Resolve one item through the client array, preserving the source fields for audit."""
    index = model_index(row)
    if not 0 <= index < len(entries):
        raise SourceSchemaError("item %r col32 index %d outside ModList[0..%d)" % (
            row.get("id"), index, len(entries)))
    return {
        "item_id": row.get("id"),
        "part_type": row.get("col%d" % PART_TYPE_COLUMN),
        "model_index": index,
        "model_name": entries[index],
        "legacy_col3": row.get("col3"),
        "col31": row.get("col31"),
    }


def _suffix_counts(entries):
    return Counter(os.path.splitext(entry)[1].lower() or "<none>" for entry in entries)


def audit():
    failures = []

    def require(condition, message):
        if not condition:
            failures.append(message)

    lists = {sex: read_client_modlist(modlist_path(sex)) for sex in ("M", "W")}
    for sex, model_list in lists.items():
        entries = model_list["entries"]
        suffixes = _suffix_counts(entries)
        lower_only = sum(entry.endswith(".mod") for entry in entries)
        print("ModList_%s: base=%s declared=%d entries=%d mod=%d chx=%d chr=%d none=%d lower_mod_only=%d" % (
            sex, model_list["base_object"], model_list["declared_count"], len(entries),
            suffixes[".mod"], suffixes[".chx"], suffixes[".chr"], suffixes["<none>"], lower_only))
        require(model_list["declared_count"] == EXPECTED_MODLIST_ROWS,
                "ModList_%s count is not the audited CN2025 count" % sex)
        require(len(entries) == EXPECTED_MODLIST_ROWS, "ModList_%s entry count mismatch" % sex)
        require(entries[0].lower() == ("11000.mod" if sex == "M" else "w11000.mod"),
                "ModList_%s index zero changed" % sex)
        require(suffixes[".mod"] == 883, "ModList_%s case-insensitive .mod count changed" % sex)
        require(lower_only == EXPECTED_LOWER_MOD_ONLY[sex],
                "ModList_%s lowercase-only regression probe changed" % sex)

    rows = read_item_rows()
    require(len(rows) == EXPECTED_ITEM_ROWS, "ItemList row count changed")
    by_id = {row["id"]: row for row in rows}
    male_entries = lists["M"]["entries"]
    # Keep the non-zero visual statistic separate: index zero is valid for item 11000,
    # but is also used as an empty/default value by unrelated rows. The sample below
    # proves that resolve_item_model still handles the legitimate zero index.
    visual = []
    invalid = []
    for row in rows:
        if row.get("col30") not in VISUAL_PART_TYPES:
            continue
        index = model_index(row)
        if index <= 0:
            continue
        visual.append(row)
        try:
            resolve_item_model(row, male_entries)
        except SourceSchemaError as error:
            invalid.append(str(error))
    require(not invalid, "visual rows with invalid col32: %s" % invalid[:5])
    require(len(visual) == EXPECTED_VISUAL_ROWS, "non-zero visual row count changed")

    mismatches = sum(row["col3"] != row["col32"] for row in visual)
    require(mismatches == EXPECTED_LEGACY_MISMATCHES, "legacy col3/col32 mismatch count changed")
    print("ItemList: rows=%d visual_nonzero=%d resolved=%d invalid=%d legacy_col3_mismatch=%d" % (
        len(rows), len(visual), len(visual) - len(invalid), len(invalid), mismatches))

    for item_id, expected_model in EXPECTED_SAMPLES.items():
        resolved = resolve_item_model(by_id[item_id], male_entries)
        print("sample %s: col3=%s col31=%s col32=%d -> %s" % (
            item_id, resolved["legacy_col3"], resolved["col31"], resolved["model_index"],
            resolved["model_name"]))
        require(resolved["model_name"].lower() == expected_model.lower(),
                "sample %s resolved to the wrong model" % item_id)

    # Failure injection: even a valid legacy col3 must never rescue an invalid col32.
    swapped = dict(by_id["36300"])
    swapped["col3"], swapped["col32"] = swapped["col32"], swapped["col3"]
    try:
        resolve_item_model(swapped, male_entries)
    except SourceSchemaError:
        print("failure_injection: invalid col32 rejected without legacy fallback")
    else:
        failures.append("resolver illegally fell back to legacy col3")

    try:
        parse_client_modlist("man.chx\n2\nonly_one.mod\n")
    except SourceSchemaError:
        print("failure_injection: ModList declared-count mismatch rejected")
    else:
        failures.append("ModList parser accepted a declared-count mismatch")

    if failures:
        for failure in failures:
            print("FAIL: " + failure)
        print("CHARACTER_SOURCE_SCHEMA: FAIL")
        return 1
    print("CHARACTER_SOURCE_SCHEMA: PASS")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="run the read-only CN2025 regression audit")
    parser.parse_args(argv)
    try:
        return audit()
    except (OSError, KeyError, SourceSchemaError) as error:
        print("ERROR: %s" % error)
        print("CHARACTER_SOURCE_SCHEMA: FAIL")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
