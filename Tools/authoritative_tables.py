"""Authoritative gameplay tables from the fixed client (LXJ-607).

Every gameplay table of the fixed CN2025 client lives in `client/Resource/**/*.bin` in the
research checkout as CMHFile records.  This tool decodes them with the same container rules as
the research codec (`Tools/mhfile_codec.py`, block 4AD), freezes the table the game consumes
into a CSV under `Assets/Data/`, writes the manifest/inventory it was derived from, and imports
the CSV into the official UDataTable asset (`UDataTable` + `FTableRowBase`, DataTable.h).

    py Tools/authoritative_tables.py            # decode + write CSV/inventory/manifest
    py Tools/authoritative_tables.py --check    # re-decode and compare with the frozen files
    bash Tools/uepy.sh Tools/authoritative_tables.py
                                                # write, then import /Game/Data/DT_LevelExp

Expected last line (plain py):   AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100
Expected last line (in editor):  AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100

CMHFile container (u32 version, type, payload_size | crc1 | payload | crc2; base = version -
type - payload_size):
    20040308  simple byte transform
    20090506  AES-256-ECB, standard key
    20150413  AES-256-ECB, zero key
    20230131  AES-256-ECB, zero key
    15042016  unknown key -> blocked, never guessed
"""

import csv
import hashlib
import io
import json
import os
import struct
import subprocess
import sys
import tempfile

try:
    import unreal
except ImportError:  # plain py run: CSV/inventory half only
    unreal = None


def _project_dir():
    if unreal is not None:
        return os.path.normpath(str(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


PROJECT = _project_dir()
STUDY = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")
RESOURCE = os.path.join(STUDY, "client", "Resource")
DATA_DIR = os.path.join(PROJECT, "Assets", "Data")
INVENTORY_PATH = os.path.join(DATA_DIR, "authoritative_inventory.json")
LEVEL_EXP_CSV = os.path.join(DATA_DIR, "LevelExp.csv")
MANIFEST_PATH = os.path.join(DATA_DIR, "authoritative_manifest.json")
OPENSSL = r"C:\Program Files\Git\usr\bin\openssl.exe"

BASE_SIMPLE = 20040308
BASE_AES_STANDARD = 20090506
BASE_AES_ZERO = (20150413, 20230131)
BASE_UNKNOWN_KEY = 15042016
KEY_STANDARD_HEX = "E76B2413958B00E193A1"
UNKNOWN_KEY_REASON = "unknown_aes_key_version_15042016"

LEVEL_EXP_SOURCE = "Resource/characterExpPoint.bin"
LEVEL_EXP_ROWS = 100

TABLE_DIR = "/Game/Data"
TABLE_NAME = "DT_LevelExp"
TABLE_PATH = "%s/%s" % (TABLE_DIR, TABLE_NAME)
# Must match FLXJLevelExpRow in Source/LingXuJie/LXJLevelExpTable.h.  "Name" is the row-name
# column UDataTable::GetColumnTitles() exports (Runtime/Engine/Private/DataTable.cpp:959).
LEVEL_EXP_COLUMNS = ("Name", "Level", "ExpRequired")


class TableError(ValueError):
    pass


def log(message):
    print(message)
    if unreal is not None:
        unreal.log("[LingXuJie] %s" % message)


def sha256_bytes(payload):
    return hashlib.sha256(payload).hexdigest()


def _aes256_ecb_decrypt_block(encrypted, key_bytes):
    if not os.path.exists(OPENSSL):
        raise TableError("openssl not found: %s" % OPENSSL)
    with tempfile.TemporaryDirectory() as td:
        inp = os.path.join(td, "in")
        out = os.path.join(td, "out")
        with open(inp, "wb") as handle:
            handle.write(encrypted)
        subprocess.run([OPENSSL, "enc", "-d", "-aes-256-ecb", "-nopad", "-K", key_bytes.hex(),
                        "-in", inp, "-out", out], check=True, capture_output=True)
        with open(out, "rb") as handle:
            return handle.read()


def _key_bytes(key_hex):
    if not key_hex:
        return bytes(32)
    raw = bytes.fromhex(key_hex)
    if len(raw) > 32:
        raise TableError("AES key longer than 32 bytes")
    return raw.ljust(32, b"\0")


def decode_record(data, path):
    """Decode one CMHFile record -> dict(status, reason, version_base, mode, decoded)."""
    if len(data) < 14:
        raise TableError("%s: record shorter than 14 bytes" % path)
    version, file_type, payload_size = struct.unpack_from("<3I", data, 0)
    if file_type == 0:
        raise TableError("%s: CMHFile type is zero" % path)
    base = version - file_type - payload_size
    info = {"version_base": base}
    if base == BASE_UNKNOWN_KEY:
        if len(data) < 14 + payload_size:
            raise TableError("%s: unknown-key record is truncated" % path)
        return dict(info, status="blocked", reason=UNKNOWN_KEY_REASON, mode="unknown-key", decoded=None)
    if base == BASE_SIMPLE:
        if len(data) != 14 + payload_size:
            raise TableError("%s: simple record size %d != 14 + %d" % (path, len(data), payload_size))
        crc1 = data[12]
        crc2 = data[-1]
        if crc1 != crc2:
            raise TableError("%s: crc bytes differ (%02x != %02x)" % (path, crc1, crc2))
        crc = file_type & 0xFF
        decoded = bytearray(payload_size)
        for index, value in enumerate(data[13:13 + payload_size]):
            crc = (crc + value) & 0xFF
            out = (value - (index & 0xFF)) & 0xFF
            if index % file_type == 0:
                out = (out - (file_type & 0xFF)) & 0xFF
            decoded[index] = out
        if crc != crc1:
            raise TableError("%s: simple checksum %02x != crc1 %02x" % (path, crc, crc1))
        return dict(info, status="decoded", reason=None, mode="simple", decoded=bytes(decoded))
    if base in (BASE_AES_STANDARD,) + BASE_AES_ZERO:
        padded = len(data) - 14
        expected = ((payload_size + 15) // 16) * 16
        if padded != expected:
            raise TableError("%s: AES record size %d implies %d bytes, expected %d"
                             % (path, len(data), padded, expected))
        crc1 = data[12]
        crc2 = data[-1]
        if crc1 != crc2:
            raise TableError("%s: crc bytes differ (%02x != %02x)" % (path, crc1, crc2))
        if base == BASE_AES_STANDARD:
            key = _key_bytes(KEY_STANDARD_HEX)
            mode = "aes-256-ecb-standard-key"
        else:
            key = bytes(32)
            mode = "aes-256-ecb-zero-key"
        plain = _aes256_ecb_decrypt_block(data[13:13 + padded], key) if padded else b""
        crc = file_type & 0xFF
        for value in plain:
            crc = (crc + value) & 0xFF
        if crc != crc1:
            raise TableError("%s: AES checksum %02x != crc1 %02x" % (path, crc, crc1))
        return dict(info, status="decoded", reason=None, mode=mode, decoded=plain[:payload_size])
    raise TableError("%s: unknown CMHFile version base %d" % (path, base))


def classify_text(payload):
    """Return (kind, text or None).  gbk and cp949 can both decode the same bytes -> ambiguous."""
    if not payload:
        return "empty", ""
    try:
        return "utf-8", payload.decode("utf-8")
    except UnicodeDecodeError:
        pass
    texts = {}
    for encoding in ("gbk", "cp949"):
        try:
            texts[encoding] = payload.decode(encoding)
        except UnicodeDecodeError:
            pass
    if list(texts.keys()) == ["gbk"]:
        return "gbk", texts["gbk"]
    if list(texts.keys()) == ["cp949"]:
        return "cp949", texts["cp949"]
    if len(texts) == 2:
        return "ambiguous-gbk-cp949", None
    return "binary", None


def scan_resource():
    """Decode every .bin under client/Resource and describe it in the inventory."""
    entries = []
    for dirpath, dirnames, filenames in os.walk(RESOURCE):
        dirnames.sort()
        for filename in sorted(filenames):
            if not filename.lower().endswith(".bin"):
                continue
            path = os.path.join(dirpath, filename)
            rel = os.path.relpath(path, RESOURCE).replace("\\", "/")
            with open(path, "rb") as handle:
                data = handle.read()
            record = decode_record(data, path)
            entry = {
                "path": rel,
                "bytes": len(data),
                "sha256": sha256_bytes(data),
                "version_base": record["version_base"],
                "mode": record["mode"],
                "status": record["status"],
            }
            if record["status"] == "decoded":
                payload = record["decoded"]
                kind, text = classify_text(payload)
                entry["decoded_bytes"] = len(payload)
                entry["decoded_sha256"] = sha256_bytes(payload)
                entry["text_kind"] = kind
                if text is not None:
                    lines = [line for line in text.splitlines() if line.strip()]
                    entry["rows"] = len(lines)
                    entry["cols"] = max((len(line.split("\t")) for line in lines), default=0)
            else:
                entry["reason"] = record["reason"]
            entries.append(entry)
    entries.sort(key=lambda item: item["path"])
    bases = {}
    for entry in entries:
        bases[str(entry["version_base"])] = bases.get(str(entry["version_base"]), 0) + 1
    kinds = {}
    for entry in entries:
        if entry.get("text_kind") is not None:
            kinds[entry["text_kind"]] = kinds.get(entry["text_kind"], 0) + 1
    inventory = {
        "schema_version": 1,
        "scope": "fixed CN2025 research client/Resource/**/*.bin (CMHFile container decode)",
        "codec": {
            "20040308": "simple",
            "20090506": "aes-256-ecb-standard-key",
            "20150413": "aes-256-ecb-zero-key",
            "20230131": "aes-256-ecb-zero-key",
            "15042016": "blocked: unknown key, never guessed",
        },
        "counts": {
            "files": len(entries),
            "decoded": sum(1 for e in entries if e["status"] == "decoded"),
            "blocked": sum(1 for e in entries if e["status"] == "blocked"),
            "by_version_base": bases,
            "by_text_kind": kinds,
        },
        "tables": entries,
    }
    return inventory


def load_level_exp():
    """Decode characterExpPoint.bin -> [(level, exp_required)], provenance dict."""
    path = os.path.join(STUDY, "client", LEVEL_EXP_SOURCE)
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (LEVEL_EXP_SOURCE, record["reason"]))
    text = record["decoded"].decode("utf-8")
    rows = []
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = [part.strip() for part in line.split("\t") if part.strip()]
        if len(parts) < 2:
            raise TableError("%s: malformed line %r" % (LEVEL_EXP_SOURCE, line))
        rows.append((int(parts[0]), int(parts[1])))
    if len(rows) != LEVEL_EXP_ROWS:
        raise TableError("%s: %d rows != %d" % (LEVEL_EXP_SOURCE, len(rows), LEVEL_EXP_ROWS))
    for index, (level, exp) in enumerate(rows):
        if level != index + 1:
            raise TableError("%s: row %d has level %d (levels must be 1..%d)"
                             % (LEVEL_EXP_SOURCE, index + 1, level, LEVEL_EXP_ROWS))
        if exp <= 0:
            raise TableError("%s: level %d has non-positive exp %d" % (LEVEL_EXP_SOURCE, level, exp))
        if index > 0 and exp <= rows[index - 1][1]:
            raise TableError("%s: exp not strictly increasing at level %d" % (LEVEL_EXP_SOURCE, level))
    provenance = {
        "source": LEVEL_EXP_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(record["decoded"]),
        "decoded_sha256": sha256_bytes(record["decoded"]),
    }
    return rows, provenance


def render_level_exp_csv(rows):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(LEVEL_EXP_COLUMNS)
    for level, exp in rows:
        # The row name is the level number: the runtime looks the row up by FName("1")..FName("60").
        writer.writerow([str(level), str(level), str(exp)])
    return stream.getvalue()


def render_manifest(rows, provenance, csv_text, inventory):
    return {
        "schema_version": 1,
        "scope": "level experience curve from the fixed CN2025 client (LXJ-607)",
        "asset_path": TABLE_PATH,
        "csv": "Assets/Data/LevelExp.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "columns": list(LEVEL_EXP_COLUMNS),
        "rows": len(rows),
        "level_min": rows[0][0],
        "level_max": rows[-1][0],
        "exp_min": rows[0][1],
        "exp_max": rows[-1][1],
        "note": ("ExpRequired is the client's literal characterExpPoint value for that level; "
                 "the game reads levels 1..LevelCap(60). int64 because rows 91..100 exceed int32."),
        "provenance": provenance,
        "inventory_counts": inventory["counts"],
    }


def build_outputs():
    inventory = scan_resource()
    rows, provenance = load_level_exp()
    csv_text = render_level_exp_csv(rows)
    manifest = render_manifest(rows, provenance, csv_text, inventory)
    outputs = {
        INVENTORY_PATH: json.dumps(inventory, ensure_ascii=True, indent=1, sort_keys=True) + "\n",
        LEVEL_EXP_CSV: csv_text,
        MANIFEST_PATH: json.dumps(manifest, ensure_ascii=True, indent=1, sort_keys=True) + "\n",
    }
    return outputs, inventory, rows, manifest


def status_line(inventory, rows):
    counts = inventory["counts"]
    return ("AUTHORITATIVE_TABLES: PASS files=%d decoded=%d blocked=%d level_exp_rows=%d"
            % (counts["files"], counts["decoded"], counts["blocked"], len(rows)))


def write_outputs(outputs):
    os.makedirs(DATA_DIR, exist_ok=True)
    for path, text in outputs.items():
        with io.open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        log("wrote %s" % os.path.relpath(path, PROJECT).replace("\\", "/"))


def check_outputs(outputs, inventory, rows):
    problems = []
    for path, expected in outputs.items():
        rel = os.path.relpath(path, PROJECT).replace("\\", "/")
        if not os.path.exists(path):
            problems.append("missing %s" % rel)
            continue
        with io.open(path, encoding="utf-8", newline="") as handle:
            current = handle.read().replace("\r\n", "\n")
        if current != expected:
            problems.append("OUT OF DATE: %s" % rel)
    if problems:
        for problem in problems:
            log("PROBLEM: %s" % problem)
        log("AUTHORITATIVE_TABLES: FAIL problems=%d" % len(problems))
        return 1
    counts = inventory["counts"]
    log("inventory: %d file(s) decoded=%d blocked=%d (by base %s)" % (
        counts["files"], counts["decoded"], counts["blocked"],
        ", ".join("%s=%d" % (key, counts["by_version_base"][key])
                  for key in sorted(counts["by_version_base"]))))
    log("LevelExp : %d rows, Level %d..%d, ExpRequired %d..%d" % (
        len(rows), rows[0][0], rows[-1][0], rows[0][1], rows[-1][1]))
    log(status_line(inventory, rows))
    return 0


def _fill_table(name, csv_path, struct):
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


def import_level_exp_table():
    struct = unreal.LXJLevelExpRow.static_struct()
    row_names, error = _fill_table(TABLE_NAME, LEVEL_EXP_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != LEVEL_EXP_ROWS:
        log("PROBLEM: %s rows %d != %d" % (TABLE_PATH, len(row_names), LEVEL_EXP_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d" % (TABLE_PATH, len(row_names)))
    return 0


def main(argv):
    args = list(argv)
    outputs, inventory, rows, _manifest = build_outputs()
    if "--check" in args:
        return check_outputs(outputs, inventory, rows)
    write_outputs(outputs)
    log(status_line(inventory, rows))
    if unreal is None:
        log("CSV only: run `bash Tools/uepy.sh Tools/authoritative_tables.py` inside the editor "
            "to import %s" % TABLE_PATH)
        return 0
    return import_level_exp_table()


if __name__ in ("__mcp__", "__main__"):
    _exit_code = main(sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else [])
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
