"""Build the character-creation option table: JSON -> CSV -> UDataTable.

The official mechanism is UDataTable + FTableRowBase (Engine/Classes/Engine/DataTable.h), not a generated
C++ array. The rows are imported through the engine's own CSV path:

    UDataTableFactory (Editor/UnrealEd/Classes/Factories/DataTableFactory.h:18)
    UDataTableFunctionLibrary::FillDataTableFromCSVFile
        (Engine/Classes/Kismet/DataTableFunctionLibrary.h:183)

    py Tools/build_charmake_table.py --check          # compare the CSV with the JSON source, print row counts
    py Tools/build_charmake_table.py                  # write the CSV only (no editor needed)
    bash Tools/uepy.sh Tools/build_charmake_table.py  # write the CSV and import /Game/UI/DT_CharMakeOptions

The JSON is produced by Tools/creation_data.py from the client's table; this tool never edits it.
"""

import csv
import io
import json
import os
import sys

def _project_dir():
    """Works both as a plain script (__file__ exists) and through MCP run_python (exec, no __file__)."""
    try:
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    except NameError:
        import unreal
        return os.path.normpath(str(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())))


PROJECT = _project_dir()
SOURCE_JSON = os.path.join(PROJECT, "Assets", "UI", "char_make_options.json")
CSV_PATH = os.path.join(PROJECT, "Assets", "UI", "CharMakeOptions.csv")

TABLE_DIR = "/Game/UI"
TABLE_NAME = "DT_CharMakeOptions"
TABLE_PATH = "%s/%s" % (TABLE_DIR, TABLE_NAME)

# Must match FCharMakeOptionRow in Source/LingXuJie/LXJCharMakeTable.h.
COLUMNS = ("Name", "Group", "Value", "Label", "AssetPath")


def load_groups():
    if not os.path.exists(SOURCE_JSON):
        raise SystemExit("missing %s - run py Tools/creation_data.py" % SOURCE_JSON)
    with io.open(SOURCE_JSON, encoding="utf-8") as handle:
        return json.load(handle)["groups"]


def build_rows(groups):
    """One row per option, named <group>_<two-digit index> (what the widget looks up)."""
    rows = []
    for group in groups:
        for index, option in enumerate(group["options"]):
            asset_path = ""
            if group["key"] in ("man_hair", "man_face"):
                # Only the male part library is imported today. Female rows deliberately keep AssetPath
                # empty until their meshes are imported; data completeness must not pretend assets exist.
                stem = "SK_CreationMHair%02d" % (index + 1) if group["key"] == "man_hair" else "SK_CreationMFace%02d" % (index + 1)
                folder = "m_hair%02d" % (index + 1) if group["key"] == "man_hair" else "m_face%02d" % (index + 1)
                asset_path = "/Game/Moxiang/Skeletal/Creation/%s/%s/SkeletalMeshes/%s.%s" % (
                    folder, folder, stem, stem)
            rows.append({
                "Name": "%s_%02d" % (group["key"], index),
                "Group": group["key"],
                "Value": option["value"],
                "Label": option["label"],
                "AssetPath": asset_path,
            })
    return rows


def render_csv(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(COLUMNS), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return stream.getvalue()


def counts(groups):
    return ", ".join("%s %d" % (group["key"], len(group["options"])) for group in groups)


def check(groups, rows, expected):
    problems = []
    if not os.path.exists(CSV_PATH):
        problems.append("missing %s" % CSV_PATH)
    else:
        with io.open(CSV_PATH, encoding="utf-8", newline="") as handle:
            current = handle.read().replace("\r\n", "\n")
        if current != expected:
            problems.append("OUT OF DATE: %s" % CSV_PATH)

    if problems:
        for problem in problems:
            print(problem)
        print("OUT OF DATE - rerun py Tools/build_charmake_table.py")
        return 1

    print("table matches the JSON source: %d row(s) in %d group(s) (%s)"
          % (len(rows), len(groups), counts(groups)))
    return 0


def import_table():
    """Run inside the editor (bash Tools/uepy.sh ...): create the asset if needed and fill it from the CSV."""
    import unreal  # noqa: F401  (only importable inside the editor)

    row_struct = unreal.CharMakeOptionRow.static_struct()
    tools = unreal.AssetToolsHelpers.get_asset_tools()

    if unreal.EditorAssetLibrary.does_asset_exist(TABLE_PATH):
        table = unreal.EditorAssetLibrary.load_asset(TABLE_PATH)
        unreal.log("[LingXuJie] CHARMAKE: reusing %s" % TABLE_PATH)
    else:
        factory = unreal.DataTableFactory()
        factory.set_editor_property("struct", row_struct)
        table = tools.create_asset(TABLE_NAME, TABLE_DIR, unreal.DataTable, factory)
        unreal.log("[LingXuJie] CHARMAKE: created %s" % TABLE_PATH)

    if table is None:
        unreal.log_error("[LingXuJie] CHARMAKE: could not create %s" % TABLE_PATH)
        return 1

    filled = unreal.DataTableFunctionLibrary.fill_data_table_from_csv_file(
        table, CSV_PATH, row_struct)
    if not filled:
        unreal.log_error("[LingXuJie] CHARMAKE: FillDataTableFromCSVFile failed for %s" % CSV_PATH)
        return 1

    unreal.EditorAssetLibrary.save_loaded_asset(table)
    row_struct_used = unreal.DataTableFunctionLibrary.get_data_table_row_struct(table)
    row_names = unreal.DataTableFunctionLibrary.get_data_table_row_names(table)
    unreal.log("[LingXuJie] CHARMAKE: imported %s from %s (%d row(s), row struct %s)"
               % (TABLE_PATH, CSV_PATH, len(row_names),
                  row_struct_used.get_name() if row_struct_used else "?"))
    return 0


def main(argv):
    groups = load_groups()
    rows = build_rows(groups)
    text = render_csv(rows)

    if "--check" in argv:
        return check(groups, rows, text)

    os.makedirs(os.path.dirname(CSV_PATH), exist_ok=True)
    with io.open(CSV_PATH, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    print("wrote %s (%d row(s))" % (CSV_PATH, len(rows)))

    try:
        import unreal  # noqa: F401
    except ImportError:
        print("CSV only: run `bash Tools/uepy.sh Tools/build_charmake_table.py` inside the editor "
              "to import %s" % TABLE_PATH)
        return 0

    result = import_table()
    print("import %s: %s" % (TABLE_PATH, "ok" if result == 0 else "FAILED"))
    return result


# Run at module level: MCP run_python execs this file without __name__ == "__main__" (2026-11-30).
_EXIT_CODE = main(sys.argv[1:])
if __name__ == "__main__":
    sys.exit(_EXIT_CODE)
