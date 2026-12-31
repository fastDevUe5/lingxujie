"""C03 tables 2026 downstream apply (LXJ-765): rebase the shape-only catalog to the installed 2026 client and record the downstream impact ledger.

The 22 C03 tables whose 2026 bytes differ from 2025 were shape-compared in LXJ-755
(Assets/OriginalClient/manifests/c03-tables-2026-diff.json).  This tool takes the next step under
D41 (installed 2026 client is the acceptance baseline) without touching any original asset:

  * decodes ALL 110 C03 tables from the installed 2026 client (read-only; research mhfile_codec)
    and checks the 88 byte-identical tables (2025 sha256 == 2026 sha256) against the CN2025 recon
    shape (Docs/recon/c-c03.json) and the 22 changed tables against the LXJ-755 ledger on both
    sides;
  * writes the derived 2026 shape source (110 tables x 8 shape fields + checks);
  * writes the 2026-rebased shape-only catalog staging (same contract as the LXJ-719 staging):
    88 unchanged tables keep the recon shape, 22 tables use the 2026 decode (7 display fields);
  * writes the decision/delta/downstream ledger: the gameplay DataTable side
    (Assets/Data/authoritative_manifest.json, built from CN2025) is NOT re-taken here -- 16 of
    the 22 tables feed /Game/Data/DT_* (not_retaken_needs_owner), 6 were blocked in the 2025
    inventory (unknown key 15042016) and are decodable in 2026 (version_base 20230131).

Shape fields only: no column names, column semantics or gameplay values are written.
File hashes written to the ledgers (source_sha256 / catalog_2026_sha256) are content hashes over
the LF-normalized UTF-8 JSON; --check normalizes CRLF -> LF on disk so a git checkout with
core.autocrlf=true does not break the comparison.

    py Tools/c03_tables_2026_downstream.py --write
    py Tools/c03_tables_2026_downstream.py --check    (default)

Expected PASS line:
    C03_DOWNSTREAM_2026: PASS tables=110 unchanged=88 changed=22 rows_2025=160374 rows_2026=165493 uniform=87 varying=23 decoded_bytes_2026=12558476 catalog_sha=<12hex> dt_affected=16 dt_retaken=0
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C03_REL = "Docs/recon/c-c03.json"
LOOSE_REL = "Assets/OriginalClient/manifests/baseline-diff-2026-loose.json"
DIFF_REL = "Assets/OriginalClient/manifests/c03-tables-2026-diff.json"
CATALOG_2025_REL = "Assets/OriginalClient/staging/c03-shape-catalog.json"
AUTH_MANIFEST_REL = "Assets/Data/authoritative_manifest.json"
AUTH_INVENTORY_REL = "Assets/Data/authoritative_inventory.json"
B_REL = "Docs/recon/b-needs-owner.json"
SOURCE_2026_REL = "Assets/OriginalClient/manifests/c03-shape-source-2026.json"
STAGING_2026_REL = "Assets/OriginalClient/staging/c03-shape-catalog-2026.json"
LEDGER_REL = "Assets/OriginalClient/manifests/c03-catalog-2026-apply.json"

RESEARCH = Path(os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study"))
DIR_2025 = Path(r"C:\Users\tk\Desktop\moxiang-study\client")
DIR_2026 = Path(os.environ.get("LXJ_LIVE_INSTALL") or r"C:\MoyoI\新墨香")

SCHEMA_VERSION = 1
DISPLAY_FIELDS = ["logical_path", "type", "version_base", "rows", "uniform_columns", "status", "encoding_heuristic"]
SOURCE_FIELDS = ["logical_path", "type", "version_base", "rows", "uniform_columns", "profiled", "status", "encoding_heuristic"]
HOLDOUT_IDS = ["C03-H1", "C03-H2", "C03-H3", "C03-H4"]
CHECK_FIELDS = ["type", "version_base", "rows", "uniform_columns", "status", "encoding_heuristic"]

# Frozen inputs (sha256).  Any change here means the downstream ledger must be re-derived and
# reviewed (--write): the pins make drift loud instead of silent.
PIN = {
    C03_REL: "67870c20a961dead2f0e60a6960e3e64645b5b3dc439de784ae3bdfa2483a4da",
    LOOSE_REL: "bf07b0c41cad30201cc0ccb5ba5239c8dd80c8b079f068d64b9d4c99dc1cc58c",
    DIFF_REL: "2068fb6182e5ef9af3f4eaa7bcd3524dd8e11ccb63e32267d8c536683340fe1b",
    CATALOG_2025_REL: "d08edfed8e7e8b1b7ac73de5a9640b1971aecf3485ac1455f36b6d42fe365699",
    AUTH_MANIFEST_REL: "0260bcfb17007fe57d6fba0f3ed0b8dede98864b35492d04329d3d21a31e4c72",
    AUTH_INVENTORY_REL: "4a3df6dd6020dbade7c3d554c7035a87d6aa2a977fa1dfe796ff2f7282c889fd",
}

EXPECTED = {
    "tables": 110,
    "unchanged": 88,
    "changed": 22,
    "shape_changed": 21,
    "rows_2025": 160374,
    "rows_2026": 165493,
    "profiled_rows_2025": 137413,
    "profiled_rows_2026": 142228,
    "profiled_columns_2025": 1073,
    "profiled_columns_2026": 1080,
    "uniform_2025": 86,
    "uniform_2026": 87,
    "varying_2025": 24,
    "varying_2026": 23,
    "decoded_bytes_2025": 12112047,
    "decoded_bytes_2026": 12558476,
    "changed_field_counts": {"rows": 20, "type": 11, "version_base": 6, "uniform_columns": 2},
    "dt_affected": 16,
    "blocked_2025_no_dt": 6,
    "dt_retaken": 0,
}
EXPECTED_GROUPS = [
    {"group": "Resource", "count": 66},
    {"group": "Resource/Client", "count": 32},
    {"group": "Resource/InsDungeonScript", "count": 6},
    {"group": "Resource/QuestScript", "count": 6},
]
EXPECTED_VERSION_BASES_2026 = {"15042016": 29, "20040308": 42, "20150413": 12, "20230131": 27}
EXPECTED_ENCODING_2026 = {"binary": 20, "cp949": 31, "utf-8": 59}
GAME_GATES = ["B02", "B03", "B04", "B05"]
PENDING_UNITS = ["M1.MAP17.COMBAT", "M1.MAP17.MONSTERS", "M1.MAP17.LOOT_INVENTORY", "M1.MAP17.PROGRESSION"]
INVENTORY_BLOCKED_REASON = "unknown_aes_key_version_15042016"
CATALOG_2025_ID = "p3-c03-shape-catalog-v1"
CATALOG_2026_ID = "p3-c03-shape-catalog-2026-v1"

if str(RESEARCH / "Tools") not in sys.path:
    sys.path.insert(0, str(RESEARCH / "Tools"))
import mhfile_codec as mc  # noqa: E402 - read-only decoder from the research area


class GateError(Exception):
    pass


def must(condition, message):
    if not condition:
        raise GateError(message)


def load_json(rel_or_path):
    path = rel_or_path if isinstance(rel_or_path, Path) else ROOT / rel_or_path
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical_json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def shape_hash(shape) -> str:
    return sha256_bytes(canonical_json(shape).encode("utf-8"))


def json_bytes(doc) -> bytes:
    return (json.dumps(doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def display_shape(table):
    return {name: table[name] for name in DISPLAY_FIELDS}


def source_shape(table):
    return {name: table[name] for name in SOURCE_FIELDS}


def group_of(logical_path):
    return logical_path.rsplit("/", 1)[0] if "/" in logical_path else ""


def compute_groups(shapes):
    counts = {}
    for shape in shapes:
        g = group_of(shape["logical_path"])
        counts[g] = counts.get(g, 0) + 1
    ordered = sorted(counts.keys(), key=lambda name: (0 if name == "" else 1, name))
    return [{"group": name, "count": counts[name]} for name in ordered]


def decode_live(path: Path) -> dict:
    """Decode one C03 file read-only and return container + shape facts."""
    must(path.is_file(), "client file missing: %s" % path)
    raw = path.read_bytes()
    status, reason, info, decoded = mc.decode_record(raw)
    out = {
        "size": len(raw),
        "sha256": sha256_bytes(raw),
        "raw_status": status,
        "reason": reason,
        "decoded": decoded is not None,
        "version_base": info.get("version_base"),
        "type": info.get("type"),
    }
    if decoded is None:
        return out
    lines = decoded.splitlines()
    hist = Counter(len(line.split(b"\t")) for line in lines)
    uniform = len(hist) == 1
    out.update({
        "decoded_bytes": len(decoded),
        "decoded_sha256": sha256_bytes(decoded),
        "rows": len(lines),
        "column_histogram": {str(k): hist[k] for k in sorted(hist)},
        "uniform_columns": next(iter(hist)) if uniform and hist else None,
        "profiled": bool(uniform and hist),
        "encoding_heuristic": mc.text_kind(decoded),
    })
    return out


def shape_from_decode(logical_path: str, dec: dict) -> dict:
    must(dec.get("decoded"), "%s: decode failed (%s)" % (logical_path, dec.get("reason")))
    must(dec.get("raw_status") == "decoded", "%s: unexpected decode status %r" % (logical_path, dec.get("raw_status")))
    shape = {
        "logical_path": logical_path,
        "type": dec["type"],
        "version_base": dec["version_base"],
        "rows": dec["rows"],
        "uniform_columns": dec["uniform_columns"],
        "profiled": dec["uniform_columns"] is not None,
        "status": "decoded",
        "encoding_heuristic": dec["encoding_heuristic"],
    }
    must(shape["profiled"] == dec["profiled"], "%s: profiled rule mismatch" % logical_path)
    return shape


def staging_contract_errors(staging) -> list:
    """Static mirror of LXJCatalog::LoadStagingFile (Source/LingXuJie/LXJCatalog.cpp) contract checks."""
    errs = []
    if not isinstance(staging, dict):
        return ["staging is not an object"]
    if staging.get("staging_only") is not True:
        errs.append("staging_only must be true")
    if staging.get("column_identity_proven") is not False:
        errs.append("column_identity_proven must be false")
    src = staging.get("source_sha256")
    if not isinstance(src, str) or len(src) != 64:
        errs.append("source_sha256 missing or malformed")
    if staging.get("holdout_ids") != HOLDOUT_IDS:
        errs.append("holdout_ids must be exactly C03-H1..C03-H4 in order")
    if staging.get("display_fields") != DISPLAY_FIELDS:
        errs.append("display_fields must be the 7 proven fields in order")
    tables = staging.get("tables")
    if not isinstance(tables, list) or len(tables) != EXPECTED["tables"]:
        errs.append("tables must contain exactly 110 entries")
        return errs
    seen = set()
    for i, t in enumerate(tables):
        if not isinstance(t, dict) or len(t) != 7 or set(t.keys()) != set(DISPLAY_FIELDS):
            errs.append("table[%d] must carry exactly the 7 proven fields" % i)
            continue
        lp = t.get("logical_path")
        if not isinstance(lp, str) or not lp:
            errs.append("table[%d] logical_path missing or empty" % i)
        elif lp in seen:
            errs.append("table[%d] duplicate logical_path %r" % (i, lp))
        else:
            seen.add(lp)
        for name in ("type", "version_base"):
            if not isinstance(t[name], int) or isinstance(t[name], bool):
                errs.append("table[%d] %s is not a number" % (i, name))
        if not isinstance(t["rows"], int) or isinstance(t["rows"], bool) or t["rows"] < 0:
            errs.append("table[%d] rows is not a non-negative number" % i)
        uc = t["uniform_columns"]
        if uc is not None and (not isinstance(uc, int) or isinstance(uc, bool) or uc < 0):
            errs.append("table[%d] uniform_columns must be a number or null" % i)
        if not isinstance(t["status"], str) or not t["status"]:
            errs.append("table[%d] status missing or empty" % i)
        if not isinstance(t["encoding_heuristic"], str) or not t["encoding_heuristic"]:
            errs.append("table[%d] encoding_heuristic missing or empty" % i)
    return errs


def manifest_index(manifest):
    """Map provenance.source logical path -> (manifest_key, entry) for manifest entries with provenance."""
    out = {}
    for key, value in manifest.items():
        if not isinstance(value, dict):
            continue
        if isinstance(value.get("provenance"), dict) and value["provenance"].get("source"):
            out.setdefault(value["provenance"]["source"], []).append((key, value))
            continue
        for sub_key, sub in value.items():
            if isinstance(sub, dict) and isinstance(sub.get("provenance"), dict) and sub["provenance"].get("source"):
                out.setdefault(sub["provenance"]["source"], []).append((key + "." + sub_key, sub))
    return out


def inventory_index(inventory):
    """Map Resource-relative path (e.g. Client/ModList_M.bin) -> inventory row."""
    out = {}
    for row in inventory.get("tables", []):
        out[row.get("path", "")] = row
    return out


def build():
    pins = {rel: sha256_file(ROOT / rel) for rel in PIN}
    for rel, expected in PIN.items():
        must(pins[rel] == expected,
             "frozen input sha mismatch: %s (got %s, expected %s); re-derive and review the downstream ledger"
             % (rel, pins[rel][:12], expected[:12]))

    c03 = load_json(C03_REL)
    loose = load_json(LOOSE_REL)
    diff_ledger = load_json(DIFF_REL)
    catalog_2025 = load_json(CATALOG_2025_REL)
    auth_manifest = load_json(AUTH_MANIFEST_REL)
    auth_inventory = load_json(AUTH_INVENTORY_REL)
    b_owner = load_json(B_REL)

    c03_tables = {t["logical_path"]: t for t in c03["tables"]}
    must(len(c03_tables) == EXPECTED["tables"], "c-c03 has %d tables" % len(c03_tables))
    c03_sorted = sorted(c03_tables)

    # LXJ-719 staging (2025) must be the shape projection of c-c03.
    must(catalog_2025.get("catalog_id") == CATALOG_2025_ID, "LXJ-719 staging catalog_id changed")
    must(catalog_2025.get("source_path") == C03_REL and catalog_2025.get("source_sha256") == pins[C03_REL],
         "LXJ-719 staging source_path/source_sha256 do not bind to c-c03.json")
    proj_2025 = [display_shape(c03_tables[p]) for p in c03_sorted]
    must(catalog_2025.get("tables") == proj_2025, "LXJ-719 staging tables differ from the c-c03 shape projection")
    must(catalog_2025.get("groups") == EXPECTED_GROUPS, "LXJ-719 staging groups differ from the frozen contract")

    # Changed set: loose shared_diff (LXJ-752) intersected with the 110 C03 tables; must equal LXJ-755's 22.
    loose_diff = {r["path"].lower(): r for r in loose.get("shared_diff", [])}
    changed = [p for p in c03_sorted if p.lower() in loose_diff]
    must(len(changed) == EXPECTED["changed"], "changed tables %d != 22" % len(changed))
    diff_by_path = {t["logical_path"]: t for t in diff_ledger["tables"]}
    must(set(diff_by_path) == set(changed), "LXJ-755 ledger table set differs from loose shared_diff ∩ c-c03")
    changed_set = set(changed)

    # Decode the live 2026 client for all 110 tables; the 22 changed ones also on the 2025 side.
    shape_2026 = {}
    shape_2025 = {}
    decoded_bytes_2026 = {}
    for path in c03_sorted:
        t25 = c03_tables[path]
        d26 = decode_live(DIR_2026 / path)
        s26 = shape_from_decode(path, d26)
        shape_2026[path] = s26
        decoded_bytes_2026[path] = d26["decoded_bytes"]
        recon = source_shape(t25)
        must(recon["profiled"] == (recon["uniform_columns"] is not None),
             "%s: c-c03 profiled does not follow uniform_columns" % path)
        s25 = None
        if path in changed_set:
            d25 = decode_live(DIR_2025 / path)
            s25 = shape_from_decode(path, d25)
            must(source_shape(s25) == recon,
                 "%s: live 2025 decode differs from c-c03 recon (%r vs %r)" % (path, source_shape(s25), recon))
            dl = diff_by_path[path]
            for fld in CHECK_FIELDS:
                must(dl.get(fld + "_2026") == s26[fld],
                     "%s: 2026 %s %r != LXJ-755 ledger %r" % (path, fld, s26[fld], dl.get(fld + "_2026")))
                must(dl.get(fld + "_2025") == s25[fld],
                     "%s: 2025 %s %r != LXJ-755 ledger %r" % (path, fld, s25[fld], dl.get(fld + "_2025")))
            must(dl.get("sha256_2026") == d26["sha256"] and dl.get("size_2026") == d26["size"],
                 "%s: 2026 bytes differ from LXJ-755 ledger" % path)
            must(dl.get("sha256_2025") == d25["sha256"] and dl.get("size_2025") == d25["size"],
                 "%s: 2025 bytes differ from LXJ-755 ledger" % path)
            must(dl.get("decoded_bytes_2026") == d26["decoded_bytes"] and dl.get("decoded_bytes_2025") == d25["decoded_bytes"],
                 "%s: decoded_bytes differ from LXJ-755 ledger" % path)
            ld = loose_diff[path.lower()]
            must(ld.get("sha256_2026") == d26["sha256"] and ld.get("sha256_2025") == d25["sha256"]
                 and ld.get("size_2026") == d26["size"] and ld.get("size_2025") == d25["size"],
                 "%s: live bytes differ from the LXJ-752 loose ledger" % path)
        else:
            # 88 unchanged tables: live bytes identical between 2025 and 2026; 2026 shape == recon.
            must(source_shape(s26) == recon,
                 "%s: 2026 shape differs from c-c03 recon but the table is not in shared_diff" % path)
            must(sha256_file(DIR_2025 / path) == d26["sha256"],
                 "%s: 2025/2026 bytes differ but the table is not in loose shared_diff" % path)
        shape_2025[path] = source_shape(s25 if s25 is not None else t25)

    # Derived 2026 source (110 tables x 8 shape fields).
    source_tables = [source_shape(shape_2026[p]) for p in c03_sorted]
    uniform_tables = [t for t in source_tables if t["uniform_columns"] is not None]
    version_bases_2026 = {str(k): v for k, v in sorted(Counter(t["version_base"] for t in source_tables).items())}
    encoding_2026 = dict(sorted(Counter(t["encoding_heuristic"] for t in source_tables).items()))
    checks_2026 = {
        "blocked": 0,
        "decoded": 110,
        "decoded_bytes": sum(decoded_bytes_2026.values()),
        "decoded_encoding_heuristic": encoding_2026,
        "profiled_columns": sum(t["uniform_columns"] for t in source_tables if t["profiled"]),
        "profiled_rows": sum(t["rows"] for t in source_tables if t["profiled"]),
        "tables": 110,
        "uniform_width_tables": len(uniform_tables),
        "varying_width_tables": 110 - len(uniform_tables),
        "version_bases": version_bases_2026,
    }
    checks_2025 = c03["checks"]
    rows_2025 = sum(t["rows"] for t in c03["tables"])
    rows_2026 = sum(t["rows"] for t in source_tables)
    must(checks_2026["version_bases"] == EXPECTED_VERSION_BASES_2026, "2026 version_bases unexpected: %r" % version_bases_2026)
    must(checks_2026["decoded_encoding_heuristic"] == EXPECTED_ENCODING_2026, "2026 encoding histogram unexpected")
    must(checks_2026["decoded_bytes"] == EXPECTED["decoded_bytes_2026"], "2026 decoded_bytes unexpected")
    must(checks_2026["profiled_rows"] == EXPECTED["profiled_rows_2026"], "2026 profiled_rows unexpected")
    must(checks_2026["profiled_columns"] == EXPECTED["profiled_columns_2026"], "2026 profiled_columns unexpected")
    must(checks_2026["uniform_width_tables"] == EXPECTED["uniform_2026"]
         and checks_2026["varying_width_tables"] == EXPECTED["varying_2026"], "2026 uniform/varying unexpected")
    must(rows_2025 == EXPECTED["rows_2025"] and rows_2026 == EXPECTED["rows_2026"], "rows totals unexpected")
    must(checks_2025["decoded_bytes"] == EXPECTED["decoded_bytes_2025"]
         and checks_2025["profiled_rows"] == EXPECTED["profiled_rows_2025"]
         and checks_2025["profiled_columns"] == EXPECTED["profiled_columns_2025"]
         and checks_2025["uniform_width_tables"] == EXPECTED["uniform_2025"]
         and checks_2025["varying_width_tables"] == EXPECTED["varying_2025"], "2025 checks unexpected")

    source_doc = {
        "schema_version": SCHEMA_VERSION,
        "source_id": "c03-shape-source-2026-v1",
        "status": "derived",
        "scope": "110 C03 tables rebased to the installed 2026 client (D41): 88 byte-identical tables keep the CN2025 recon shape, 22 changed tables use the 2026 decode; shape fields only",
        "acceptance": c03.get("acceptance", ""),
        "derived_from": {
            "c03_2025": {"path": C03_REL, "sha256": pins[C03_REL]},
            "loose_2026": {"path": LOOSE_REL, "sha256": pins[LOOSE_REL]},
            "diff_2026": {"path": DIFF_REL, "sha256": pins[DIFF_REL]},
            "catalog_2025": {"path": CATALOG_2025_REL, "sha256": pins[CATALOG_2025_REL]},
            "baseline_2026": loose.get("baseline_2026", {}),
            "equivalent_source_2025": loose.get("equivalent_source_2025", {}),
        },
        "origin": {"unchanged_bytes_identical": EXPECTED["unchanged"], "rebased_2026": EXPECTED["changed"]},
        "checks": checks_2026,
        "table_count": len(source_tables),
        "version_bases": version_bases_2026,
        "tables": source_tables,
        "limits": [
            "Shape only: no column is named or interpreted; no gameplay semantics follow.",
            "88 tables are byte-identical between the CN2025 fixed source and the installed 2026 client (sha256 recomputed); their shape is the CN2025 recon shape (Docs/recon/c-c03.json).",
            "22 changed tables use the 2026 decode (rows/uniform_columns/version_base/type/encoding); the 2025 shape is kept only in the LXJ-755 ledger.",
            "type is container metadata; its value changed on 11 tables and is not explained.",
            "No original asset was modified; no client was executed; no network access.",
        ],
    }
    source_bytes = json_bytes(source_doc)
    source_sha = sha256_bytes(source_bytes)

    # 2026-rebased shape-only catalog staging (same contract as the LXJ-719 staging).
    staging_tables = [display_shape(t) for t in source_tables]
    groups = compute_groups(staging_tables)
    must(groups == EXPECTED_GROUPS, "computed groups differ from the frozen contract")
    staging_doc = {
        "schema_version": 1,
        "catalog_id": CATALOG_2026_ID,
        "staging_only": True,
        "column_identity_proven": False,
        "source_path": SOURCE_2026_REL,
        "source_sha256": source_sha,
        "source_checks": checks_2026,
        "holdout_ids": list(HOLDOUT_IDS),
        "display_fields": list(DISPLAY_FIELDS),
        "groups": groups,
        "tables": staging_tables,
    }
    contract_errors = staging_contract_errors(staging_doc)
    must(not contract_errors, "2026 staging fails the LXJCatalog::LoadStagingFile contract: " + "; ".join(contract_errors[:5]))
    staging_bytes = json_bytes(staging_doc)
    catalog_sha = sha256_bytes(staging_bytes)

    # Changed-table deltas.
    changed_tables = []
    field_counts = Counter()
    shape_changed = 0
    for path in changed:
        s25 = display_shape(shape_2025[path])
        s26 = display_shape(shape_2026[path])
        fields = [f for f in DISPLAY_FIELDS if s25[f] != s26[f]]
        for f in fields:
            field_counts[f] += 1
        if fields:
            shape_changed += 1
        dl = diff_by_path[path]
        changed_tables.append({
            "logical_path": path,
            "changed_fields": fields,
            "shape_2025": s25,
            "shape_2026": s26,
            "sha256_2025": dl["sha256_2025"],
            "sha256_2026": dl["sha256_2026"],
            "size_2025": dl["size_2025"],
            "size_2026": dl["size_2026"],
            "decoded_bytes_2025": dl["decoded_bytes_2025"],
            "decoded_bytes_2026": dl["decoded_bytes_2026"],
            "rows_common": dl["rows_common"],
            "rows_only_2025": dl["rows_only_2025"],
            "rows_only_2026": dl["rows_only_2026"],
        })
    must(shape_changed == EXPECTED["shape_changed"], "shape_changed %d != 21" % shape_changed)
    must(dict(sorted(field_counts.items())) == EXPECTED["changed_field_counts"],
         "changed_field_counts unexpected: %r" % dict(field_counts))
    unchanged_tables = [p for p in c03_sorted if p not in changed_set]
    must(len(unchanged_tables) == EXPECTED["unchanged"], "unchanged count != 88")

    # Downstream: gameplay DataTables (CN2025-built manifest) mapping for the 22 changed tables.
    m_index = manifest_index(auth_manifest)
    inv_index = inventory_index(auth_inventory)
    dt_affected = []
    blocked_no_dt = []
    for path in changed:
        hits = m_index.get(path, [])
        if hits:
            must(len(hits) == 1, "%s maps to %d manifest entries" % (path, len(hits)))
            key, entry = hits[0]
            pv = entry.get("provenance") or {}
            must(pv.get("source_sha256") == diff_by_path[path]["sha256_2025"],
                 "%s: manifest provenance source_sha256 != 2025 file sha" % path)
            dt_affected.append({
                "logical_path": path,
                "manifest_key": key,
                "asset_path": entry.get("asset_path"),
                "manifest_rows": entry.get("rows"),
                "manifest_columns": len(entry.get("columns") or []),
                "manifest_version_base": pv.get("version_base"),
                "rows_2025": shape_2025[path]["rows"],
                "rows_2026": shape_2026[path]["rows"],
                "status": "not_retaken_needs_owner",
            })
        else:
            rel = path[len("Resource/"):] if path.startswith("Resource/") else path
            inv = inv_index.get(rel)
            must(inv is not None, "%s: neither in authoritative_manifest nor in authoritative_inventory" % path)
            must(inv.get("status") == "blocked" and inv.get("reason") == INVENTORY_BLOCKED_REASON,
                 "%s: inventory not blocked/unknown-key (%r/%r)" % (path, inv.get("status"), inv.get("reason")))
            must(inv.get("sha256") == diff_by_path[path]["sha256_2025"],
                 "%s: inventory sha256 != 2025 file sha" % path)
            blocked_no_dt.append({
                "logical_path": path,
                "inventory_path": inv.get("path"),
                "inventory_status": inv.get("status"),
                "inventory_reason": inv.get("reason"),
                "version_base_2025": shape_2025[path]["version_base"],
                "version_base_2026": shape_2026[path]["version_base"],
                "rows_2025": shape_2025[path]["rows"],
                "rows_2026": shape_2026[path]["rows"],
                "status": "no_dt_in_2025_decodable_in_2026",
            })
    must(len(dt_affected) == EXPECTED["dt_affected"], "dt_affected %d != 16" % len(dt_affected))
    must(len(blocked_no_dt) == EXPECTED["blocked_2025_no_dt"], "blocked_no_dt %d != 6" % len(blocked_no_dt))

    b_entries = {e.get("id"): e for e in b_owner.get("entries", [])}
    gates = []
    for bid in GAME_GATES:
        e = b_entries.get(bid)
        must(isinstance(e, dict) and e.get("status") == "needs_owner" and e.get("runtime_admitted") is False,
             "%s: unexpected needs-owner entry" % bid)
        gates.append({"id": bid, "status": e["status"], "runtime_admitted": e["runtime_admitted"]})

    downstream = {
        "catalog": {
            "widget_asset": "/Game/OriginalClient/P3/ui/WBP_P3Catalog",
            "widget_reads": CATALOG_2025_REL,
            "p3_02_staging_2025": {"path": CATALOG_2025_REL, "sha256": pins[CATALOG_2025_REL], "tables": 110},
            "staging_2026": {"path": STAGING_2026_REL, "sha256": catalog_sha, "tables": 110},
            "source_2026": {"path": SOURCE_2026_REL, "sha256": source_sha},
            "wired": False,
            "note": "2026-rebased shape-only catalog staged (same contract as the LXJ-719 staging, catalog_id p3-c03-shape-catalog-2026-v1). WBP_P3Catalog still loads the frozen LXJ-719 staging (LXJCatalog::StagingRelPath) so the LXJ-719 evidence chain stays valid; switching the widget to the 2026 staging needs a headless UE rebuild/readback of p3_catalog.py (GUI editor closed -> owner approval) and the C++ test constants 86/24 -> 87/23.",
        },
        "authoritative_tables": {
            "manifest": AUTH_MANIFEST_REL,
            "manifest_sha256": pins[AUTH_MANIFEST_REL],
            "inventory": AUTH_INVENTORY_REL,
            "inventory_sha256": pins[AUTH_INVENTORY_REL],
            "state": "not_retaken",
            "dt_affected": len(dt_affected),
            "dt_retaken": 0,
            "affected": dt_affected,
            "blocked_in_2025_inventory": blocked_no_dt,
            "note": "Assets/Data/authoritative_manifest.json + CSVs + /Game/Data/DT_* are still built from the CN2025 fixed source by Tools/authoritative_tables.py (its internal decoder still marks version_base 15042016 blocked). 16 changed tables feed affected DT_* assets (not re-taken); 6 changed tables have no DT because they were blocked in the 2025 inventory (unknown key 15042016) and their 2026 version_base is 20230131. Re-taking gameplay DataTables needs owner decisions (B02/B03/B04/B05) and a separate card.",
        },
        "gameplay_units": {
            "pending_diff_units": list(PENDING_UNITS),
            "gates": gates,
            "note": "M1.MAP17.COMBAT/MONSTERS/LOOT_INVENTORY/PROGRESSION stay pending_diff (needs_owner gates above); M1.MAP17.HUD pending_diff is InterfaceScript/Image UI data, not a C03 table. No gameplay number was derived or changed here.",
        },
    }

    totals = {
        "tables": 110,
        "unchanged_bytes_identical": EXPECTED["unchanged"],
        "changed_bytes": EXPECTED["changed"],
        "shape_changed": shape_changed,
        "rows_2025": rows_2025,
        "rows_2026": rows_2026,
        "profiled_rows_2025": checks_2025["profiled_rows"],
        "profiled_rows_2026": checks_2026["profiled_rows"],
        "profiled_columns_2025": checks_2025["profiled_columns"],
        "profiled_columns_2026": checks_2026["profiled_columns"],
        "uniform_width_2025": checks_2025["uniform_width_tables"],
        "uniform_width_2026": checks_2026["uniform_width_tables"],
        "varying_width_2025": checks_2025["varying_width_tables"],
        "varying_width_2026": checks_2026["varying_width_tables"],
        "decoded_bytes_2025": checks_2025["decoded_bytes"],
        "decoded_bytes_2026": checks_2026["decoded_bytes"],
        "version_bases_2025": checks_2025["version_bases"],
        "version_bases_2026": checks_2026["version_bases"],
        "encoding_heuristic_2025": checks_2025["decoded_encoding_heuristic"],
        "encoding_heuristic_2026": checks_2026["decoded_encoding_heuristic"],
    }
    ledger_doc = {
        "schema_version": SCHEMA_VERSION,
        "ledger_id": "c03-catalog-2026-apply-v1",
        "tool": "Tools/c03_tables_2026_downstream.py",
        "card": "LXJ-765",
        "scope": "c03_tables_2026_downstream",
        "evidence_level": "static_extract",
        "sources": {rel: {"path": rel, "sha256": pins[rel]} for rel in PIN},
        "decision": {
            "rule": "D41: installed 2026 client is the baseline. 88 C03 tables are byte-identical between CN2025 and 2026 (sha256 recomputed) -> keep the recon shape. 22 changed tables -> 2026 decode shape (rows/uniform_columns/version_base/type/encoding). Shape-only; gameplay DataTables not re-taken.",
            "tables": 110,
            "unchanged_bytes_identical": EXPECTED["unchanged"],
            "changed_bytes": EXPECTED["changed"],
            "shape_changed": shape_changed,
            "shape_identical_bytes_changed": [t["logical_path"] for t in changed_tables if not t["changed_fields"]],
            "catalog_2026_catalog_id": CATALOG_2026_ID,
            "catalog_2026_sha256": catalog_sha,
            "source_2026_source_id": source_doc["source_id"],
            "source_2026_sha256": source_sha,
        },
        "totals": totals,
        "changed_field_counts": dict(sorted(field_counts.items())),
        "changed_tables": changed_tables,
        "unchanged_tables": unchanged_tables,
        "catalog_refs_2026": [{"logical_path": t["logical_path"], "shape_sha256": shape_hash(t)} for t in staging_tables],
        "downstream": downstream,
    }
    ledger_bytes = json_bytes(ledger_doc)
    return {
        "pins": pins,
        "source_bytes": source_bytes,
        "staging_bytes": staging_bytes,
        "ledger_bytes": ledger_bytes,
        "source_sha": source_sha,
        "catalog_sha": catalog_sha,
        "ledger": ledger_doc,
        "staging": staging_doc,
    }


def pass_line(ledger) -> str:
    t = ledger["totals"]
    return ("C03_DOWNSTREAM_2026: PASS tables=%d unchanged=%d changed=%d rows_2025=%d rows_2026=%d "
            "uniform=%d varying=%d decoded_bytes_2026=%d catalog_sha=%s dt_affected=%d dt_retaken=%d"
            % (t["tables"], t["unchanged_bytes_identical"], t["changed_bytes"], t["rows_2025"], t["rows_2026"],
               t["uniform_width_2026"], t["varying_width_2026"], t["decoded_bytes_2026"],
               ledger["decision"]["catalog_2026_sha256"][:12],
               ledger["downstream"]["authoritative_tables"]["dt_affected"],
               ledger["downstream"]["authoritative_tables"]["dt_retaken"]))


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true", help="write the 2026 source, staging and ledger")
    parser.add_argument("--check", action="store_true", help="re-derive in memory and compare with disk (default)")
    args = parser.parse_args(argv)

    try:
        fresh = build()
    except GateError as exc:
        print("C03_DOWNSTREAM_2026: FAIL (%s)" % exc)
        return 1

    targets = [
        (SOURCE_2026_REL, fresh["source_bytes"]),
        (STAGING_2026_REL, fresh["staging_bytes"]),
        (LEDGER_REL, fresh["ledger_bytes"]),
    ]
    if args.write:
        for rel, data in targets:
            path = ROOT / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            print("C03_DOWNSTREAM_2026: WROTE %s" % rel)
    else:
        problems = []
        for rel, data in targets:
            path = ROOT / rel
            if not path.is_file():
                problems.append("missing %s (run --write)" % rel)
                continue
            if path.read_bytes().replace(b"\r\n", b"\n") != data:
                problems.append("%s differs from a fresh derivation (run --write)" % rel)
        if problems:
            for p in problems:
                print("PROBLEM: %s" % p)
            print("C03_DOWNSTREAM_2026: FAIL (drift)")
            return 1
    print(pass_line(fresh["ledger"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
