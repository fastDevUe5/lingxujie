"""Authoritative gameplay tables from the fixed client (LXJ-607).

Every gameplay table of the fixed CN2025 client lives in `client/Resource/**/*.bin` in the
research checkout as CMHFile records.  This tool decodes them with the same container rules as
the research codec (`Tools/mhfile_codec.py`, block 4AD), freezes the table the game consumes
into a CSV under `Assets/Data/`, writes the manifest/inventory it was derived from, and imports
the CSV into the official UDataTable asset (`UDataTable` + `FTableRowBase`, DataTable.h).

    py Tools/authoritative_tables.py            # decode + write CSV/inventory/manifest
    py Tools/authoritative_tables.py --check    # re-decode and compare with the frozen files
    bash Tools/uepy.sh Tools/authoritative_tables.py
                                                # write, then import /Game/Data/DT_LevelExp + DT_Item

Expected last line (plain py):   AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075
Expected last lines (in editor): AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100
                                 AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Item rows=18075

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

# --- LXJ-608: ItemList (fixed CN2025 client, GBK, 18075 rows x 61 tab columns) -----------------
ITEM_SOURCE = "Resource/ItemList.bin"
ITEM_ROWS = 18075
ITEM_SOURCE_COLUMNS = 61
ITEM_TABLE_NAME = "DT_Item"
ITEM_TABLE_PATH = "%s/%s" % (TABLE_DIR, ITEM_TABLE_NAME)
ITEM_CSV = os.path.join(DATA_DIR, "Item.csv")
ITEM_SCHEMA_PATH = os.path.join(DATA_DIR, "item_schema.json")
# Must match FLXJItemRow in Source/LingXuJie/LXJItemTable.h.  "Name" is the row-name column
# UDataTable::GetColumnTitles() exports (Runtime/Engine/Private/DataTable.cpp:959).
ITEM_CSV_COLUMNS = ("Name", "ItemId", "DisplayName", "Part3DType", "ModelIndex",
                    "LegacyModelIndex", "TypeCode", "BuyPrice", "SellPrice")
ITEM_MODEL_INDEX_MAX = 854   # Client/ModList_M.bin / ModList_W.bin have 855 entries (0..854)
ITEM_ID_MIN = 8000
ITEM_ID_MAX = 65334
ITEM_PRICE_RULE_HOLDS = 15369  # SellPrice == (BuyPrice + 10) // 20, measured over 18075 rows
# Measured histogram of column 30 (Part3DType) in the fixed client ItemList.
ITEM_PART_TYPE_HISTOGRAM = {
    0: 5600, 1: 6773, 2: 1014, 3: 1014, 4: 580, 6: 580, 7: 580, 8: 498, 9: 580, 10: 841,
    50: 1, 70: 1, 150: 3, 5170: 2, 5199: 2, 7099: 3, 7199: 2, 9999: 1,
}
# (CSV field, source column, evidence grade, note).  Only columns with measured meaning are
# exposed; every other column stays untouched in the source and is listed as uninterpreted.
ITEM_FIELDS = (
    ("ItemId", 0, "measured", "unique primary key, 8000..65334"),
    ("DisplayName", 1, "measured", "GBK item name as stored; no comma/quote characters"),
    ("LegacyModelIndex", 3, "measured", "legacy model index column; kept for audit, not used at runtime"),
    ("TypeCode", 4, "measured", "item type code column; kept for audit only, meaning not proven"),
    ("BuyPrice", 5, "measured", "buy price; SellPrice == (BuyPrice + 10) // 20 holds for 15369/18075 rows"),
    ("Part3DType", 30, "measured", "part type: 1 weapon, 2 cloth, 3 shoes, 10 consumable (sampled); full histogram recorded"),
    ("ModelIndex", 32, "measured", "0..854 index into Client/ModList_M.bin / ModList_W.bin"),
    ("SellPrice", 6, "measured", "sell price paired with BuyPrice"),
)
ITEM_UNINTERPRETED_COLUMNS = [c for c in range(ITEM_SOURCE_COLUMNS)
                              if c not in (0, 1, 3, 4, 5, 6, 30, 32)]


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


def load_items():
    """Decode ItemList.bin -> [(item_id, name, part3d, model_index, legacy, type_code, buy, sell)]."""
    path = os.path.join(STUDY, "client", ITEM_SOURCE)
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (ITEM_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode("gbk")
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict GBK: %s" % (ITEM_SOURCE, exc))
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) != ITEM_ROWS:
        raise TableError("%s: %d rows != %d" % (ITEM_SOURCE, len(lines), ITEM_ROWS))
    items = []
    seen = set()
    part_hist = {}
    price_rule_holds = 0
    buy_zero = 0
    sell_zero = 0
    for index, line in enumerate(lines):
        parts = line.split("\t")
        if len(parts) != ITEM_SOURCE_COLUMNS:
            raise TableError("%s: row %d has %d columns != %d"
                             % (ITEM_SOURCE, index + 1, len(parts), ITEM_SOURCE_COLUMNS))
        item_id = int(parts[0])
        if item_id in seen:
            raise TableError("%s: duplicate item id %d" % (ITEM_SOURCE, item_id))
        seen.add(item_id)
        name = parts[1]
        if not name.strip():
            raise TableError("%s: item %d has an empty name" % (ITEM_SOURCE, item_id))
        legacy = int(parts[3])
        type_code = int(parts[4])
        buy = int(parts[5])
        sell = int(parts[6])
        part3d = int(parts[30])
        model_index = int(parts[32])
        if not (0 <= model_index <= ITEM_MODEL_INDEX_MAX):
            raise TableError("%s: item %d model index %d outside 0..%d"
                             % (ITEM_SOURCE, item_id, model_index, ITEM_MODEL_INDEX_MAX))
        part_hist[part3d] = part_hist.get(part3d, 0) + 1
        if sell == (buy + 10) // 20:
            price_rule_holds += 1
        if buy == 0:
            buy_zero += 1
        if sell == 0:
            sell_zero += 1
        items.append((item_id, name, part3d, model_index, legacy, type_code, buy, sell))
    if min(item[0] for item in items) != ITEM_ID_MIN or max(item[0] for item in items) != ITEM_ID_MAX:
        raise TableError("%s: item id range %d..%d != %d..%d"
                         % (ITEM_SOURCE, min(i[0] for i in items), max(i[0] for i in items),
                            ITEM_ID_MIN, ITEM_ID_MAX))
    if part_hist != ITEM_PART_TYPE_HISTOGRAM:
        raise TableError("%s: Part3DType histogram changed: %r" % (ITEM_SOURCE, part_hist))
    if price_rule_holds != ITEM_PRICE_RULE_HOLDS:
        raise TableError("%s: price rule holds for %d rows != %d"
                         % (ITEM_SOURCE, price_rule_holds, ITEM_PRICE_RULE_HOLDS))
    provenance = {
        "source": ITEM_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": "gbk",
    }
    stats = {
        "part_type_histogram": {str(key): part_hist[key] for key in sorted(part_hist)},
        "price_rule_note": "SellPrice == (BuyPrice + 10) // 20",
        "price_rule_holds": price_rule_holds,
        "price_rule_rows": len(items),
        "buy_zero_rows": buy_zero,
        "sell_zero_rows": sell_zero,
    }
    return items, provenance, stats


def render_item_csv(items):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(ITEM_CSV_COLUMNS)
    for item_id, name, part3d, model_index, legacy, type_code, buy, sell in items:
        # The row name is the decimal item id: the runtime looks rows up by FName("11000")...
        writer.writerow([str(item_id), str(item_id), name, str(part3d), str(model_index),
                         str(legacy), str(type_code), str(buy), str(sell)])
    return stream.getvalue()


def render_item_schema(items, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in ITEM_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "item catalog from the fixed CN2025 client (LXJ-608)",
        "asset_path": ITEM_TABLE_PATH,
        "csv": "Assets/Data/Item.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "source_columns": ITEM_SOURCE_COLUMNS,
        "columns": list(ITEM_CSV_COLUMNS),
        "rows": len(items),
        "item_id_min": min(item[0] for item in items),
        "item_id_max": max(item[0] for item in items),
        "fields": fields,
        "part_type_histogram": stats["part_type_histogram"],
        "price_rule": {
            "relation": stats["price_rule_note"],
            "holds": stats["price_rule_holds"],
            "rows": stats["price_rule_rows"],
            "buy_zero_rows": stats["buy_zero_rows"],
            "sell_zero_rows": stats["sell_zero_rows"],
        },
        "uninterpreted_columns": ITEM_UNINTERPRETED_COLUMNS,
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_level_exp_csv(rows):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(LEVEL_EXP_COLUMNS)
    for level, exp in rows:
        # The row name is the level number: the runtime looks the row up by FName("1")..FName("60").
        writer.writerow([str(level), str(level), str(exp)])
    return stream.getvalue()


def render_manifest(rows, provenance, csv_text, inventory, items, item_provenance,
                    item_csv_text, item_schema_text):
    return {
        "schema_version": 1,
        "scope": ("level experience curve (LXJ-607) and item catalog (LXJ-608) from the fixed "
                  "CN2025 client"),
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
        "items": {
            "asset_path": ITEM_TABLE_PATH,
            "csv": "Assets/Data/Item.csv",
            "csv_sha256": sha256_bytes(item_csv_text.encode("utf-8")),
            "schema": "Assets/Data/item_schema.json",
            "schema_sha256": sha256_bytes(item_schema_text.encode("utf-8")),
            "columns": list(ITEM_CSV_COLUMNS),
            "rows": len(items),
            "item_id_min": min(item[0] for item in items),
            "item_id_max": max(item[0] for item in items),
            "note": ("DisplayName/Part3DType/ModelIndex/LegacyModelIndex/TypeCode/BuyPrice/SellPrice "
                     "are the client's literal ItemList columns 1/30/32/3/4/5/6; other columns and "
                     "the suspected stat columns (13/14/15/33/34/46) are NOT interpreted."),
            "provenance": item_provenance,
        },
        "inventory_counts": inventory["counts"],
    }


def build_outputs():
    inventory = scan_resource()
    rows, provenance = load_level_exp()
    items, item_provenance, item_stats = load_items()
    csv_text = render_level_exp_csv(rows)
    item_csv_text = render_item_csv(items)
    item_schema_text = render_item_schema(items, item_provenance, item_csv_text, item_stats)
    manifest = render_manifest(rows, provenance, csv_text, inventory, items, item_provenance,
                               item_csv_text, item_schema_text)
    outputs = {
        INVENTORY_PATH: json.dumps(inventory, ensure_ascii=True, indent=1, sort_keys=True) + "\n",
        LEVEL_EXP_CSV: csv_text,
        ITEM_CSV: item_csv_text,
        ITEM_SCHEMA_PATH: item_schema_text,
        MANIFEST_PATH: json.dumps(manifest, ensure_ascii=True, indent=1, sort_keys=True) + "\n",
    }
    return outputs, inventory, rows, items, manifest


def status_line(inventory, rows, items):
    counts = inventory["counts"]
    return ("AUTHORITATIVE_TABLES: PASS files=%d decoded=%d blocked=%d level_exp_rows=%d item_rows=%d"
            % (counts["files"], counts["decoded"], counts["blocked"], len(rows), len(items)))


def write_outputs(outputs):
    os.makedirs(DATA_DIR, exist_ok=True)
    for path, text in outputs.items():
        with io.open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        log("wrote %s" % os.path.relpath(path, PROJECT).replace("\\", "/"))


def check_outputs(outputs, inventory, rows, items):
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
    log("ItemList : %d rows, ItemId %d..%d, Part3DType %d..%d" % (
        len(items), min(i[0] for i in items), max(i[0] for i in items),
        min(i[2] for i in items), max(i[2] for i in items)))
    log(status_line(inventory, rows, items))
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


def import_item_table():
    struct = unreal.LXJItemRow.static_struct()
    row_names, error = _fill_table(ITEM_TABLE_NAME, ITEM_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != ITEM_ROWS:
        log("PROBLEM: %s rows %d != %d" % (ITEM_TABLE_PATH, len(row_names), ITEM_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("8000", "11000", "11800", "23000", "24000", "12050", "36300"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s" % (ITEM_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d" % (ITEM_TABLE_PATH, len(row_names)))
    return 0


def main(argv):
    args = list(argv)
    outputs, inventory, rows, items, _manifest = build_outputs()
    if "--check" in args:
        return check_outputs(outputs, inventory, rows, items)
    write_outputs(outputs)
    log(status_line(inventory, rows, items))
    if unreal is None:
        log("CSV only: run `bash Tools/uepy.sh Tools/authoritative_tables.py` inside the editor "
            "to import %s and %s" % (TABLE_PATH, ITEM_TABLE_PATH))
        return 0
    code = import_level_exp_table()
    if code:
        return code
    return import_item_table()


if __name__ in ("__mcp__", "__main__"):
    _exit_code = main(sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else [])
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
