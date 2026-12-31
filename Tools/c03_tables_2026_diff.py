"""C03 tables that differ between 2025 and 2026: re-decode both versions and compare shape (LXJ-755).

The 22 C03 tables listed in the LXJ-752 loose diff (`shared_diff`) are decoded on both sides with the
research area's read-only CMHFile decoder (moxiang-study/Tools/mhfile_codec.py) and compared:
file size/hash, decoded bytes hash, version_base, type, row count, column histogram, row multiset overlap
(rows_common / rows_only_2025 / rows_only_2026).   No field names or game meanings are assigned.

Read-only: opens the two client trees with "rb" only.  Ledger:
    Assets/OriginalClient/manifests/c03-tables-2026-diff.json

    py Tools/c03_tables_2026_diff.py --write    # decode both sides and write the ledger
    py Tools/c03_tables_2026_diff.py --check    # rebuild in memory and compare with the ledger (default)

Expected PASS line:
    C03_TABLES_2026: PASS tables=22 decoded=22 blocked=0 rows_2025=<A> rows_2026=<B> rows_common=<C>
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
LEDGER = ROOT / "Assets" / "OriginalClient" / "manifests" / "c03-tables-2026-diff.json"
C03 = ROOT / "Docs" / "recon" / "c-c03.json"
LOOSE_LEDGER = ROOT / "Assets" / "OriginalClient" / "manifests" / "baseline-diff-2026-loose.json"
RESEARCH = Path(os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study"))
RESEARCH_TOOLS = RESEARCH / "Tools"
DIR_2025 = Path(r"C:\Users\tk\Desktop\moxiang-study\client")
DIR_2026 = Path(r"C:\MoyoI\新墨香")
SCHEMA_VERSION = 1

if str(RESEARCH_TOOLS) not in sys.path:
    sys.path.insert(0, str(RESEARCH_TOOLS))
import mhfile_codec as mc  # noqa: E402 - read-only decoder from the research area


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def shape_of(decoded: bytes) -> dict:
    lines = decoded.splitlines()
    hist = Counter(len(line.split(b"\t")) for line in lines)
    uniform = len(hist) == 1
    return {
        "rows": len(lines),
        "column_histogram": {str(k): hist[k] for k in sorted(hist)},
        "uniform_columns": next(iter(hist)) if uniform and hist else None,
        "profiled": bool(uniform and hist),
        "line_multiset": Counter(lines),
    }


def decode_side(path: Path) -> dict:
    raw = path.read_bytes()
    status, reason, info, decoded = mc.decode_record(raw)
    out = {
        "size": len(raw),
        "sha256": sha256_bytes(raw),
        "status": status,
        "reason": reason,
        "version_base": info.get("version_base"),
        "type": info.get("type"),
    }
    if decoded is None:
        out.update({"decoded": False})
        return out
    shape = shape_of(decoded)
    out.update({
        "decoded": True,
        "decoded_bytes": len(decoded),
        "decoded_sha256": sha256_bytes(decoded),
        "encoding_heuristic": mc.text_kind(decoded),
        "rows": shape["rows"],
        "column_histogram": shape["column_histogram"],
        "uniform_columns": shape["uniform_columns"],
        "profiled": shape["profiled"],
        "_lines": shape["line_multiset"],
    })
    return out


def build_ledger() -> dict:
    c03 = load_json(C03)
    loose = load_json(LOOSE_LEDGER)
    diff = {r["path"].lower() for r in loose.get("shared_diff", [])}
    tables = []
    for t in c03["tables"]:
        p = t["logical_path"]
        if p.lower() in diff:
            tables.append((p, t))
    tables.sort(key=lambda item: item[0].lower())

    rows_out = []
    totals = {"tables": len(tables), "decoded_both": 0, "blocked": 0,
              "rows_2025": 0, "rows_2026": 0, "rows_common": 0}
    for path, t25 in tables:
        a = decode_side(DIR_2025 / path)
        b = decode_side(DIR_2026 / path)
        row = {
            "logical_path": path,
            "c03_rows_2025": t25.get("rows"),
            "c03_uniform_columns_2025": t25.get("uniform_columns"),
            "size_2025": a["size"], "size_2026": b["size"],
            "sha256_2025": a["sha256"], "sha256_2026": b["sha256"],
            "status_2025": a["status"], "status_2026": b["status"],
            "version_base_2025": a["version_base"], "version_base_2026": b["version_base"],
            "type_2025": a["type"], "type_2026": b["type"],
        }
        if a.get("decoded") and b.get("decoded"):
            totals["decoded_both"] += 1
            common = a["_lines"] & b["_lines"]
            common_n = sum(common.values())
            rows_a = sum(a["_lines"].values())
            rows_b = sum(b["_lines"].values())
            row.update({
                "decoded_bytes_2025": a["decoded_bytes"], "decoded_bytes_2026": b["decoded_bytes"],
                "decoded_sha256_2025": a["decoded_sha256"], "decoded_sha256_2026": b["decoded_sha256"],
                "encoding_heuristic_2025": a["encoding_heuristic"],
                "encoding_heuristic_2026": b["encoding_heuristic"],
                "rows_2025": rows_a, "rows_2026": rows_b,
                "uniform_columns_2025": a["uniform_columns"], "uniform_columns_2026": b["uniform_columns"],
                "column_histogram_2025": a["column_histogram"], "column_histogram_2026": b["column_histogram"],
                "rows_common": common_n,
                "rows_only_2025": rows_a - common_n,
                "rows_only_2026": rows_b - common_n,
                "rows_2026_minus_2025": rows_b - rows_a,
                "c03_rows_match_2025": (t25.get("rows") == rows_a),
            })
            totals["rows_2025"] += rows_a
            totals["rows_2026"] += rows_b
            totals["rows_common"] += common_n
        else:
            totals["blocked"] += 1
            row["decoded"] = False
        rows_out.append(row)

    return {
        "schema_version": SCHEMA_VERSION,
        "tool": "Tools/c03_tables_2026_diff.py",
        "scope": "the 22 C03 Resource/**/*.bin tables whose 2026 bytes differ from 2025 (LXJ-752 shared_diff): decoded shape comparison via research mhfile_codec (read-only); no field names or game meanings",
        "evidence_level": "static_extract",
        "sources": {
            "c03": "Docs/recon/c-c03.json",
            "loose_ledger": "Assets/OriginalClient/manifests/baseline-diff-2026-loose.json",
            "decoder": "moxiang-study/Tools/mhfile_codec.py (read-only import)",
        },
        "totals": totals,
        "tables": rows_out,
    }


def pass_line(ledger: dict) -> str:
    t = ledger.get("totals") or {}
    return ("C03_TABLES_2026: PASS tables=%s decoded=%s blocked=%s rows_2025=%s rows_2026=%s rows_common=%s"
            % (t.get("tables"), t.get("decoded_both"), t.get("blocked"),
               t.get("rows_2025"), t.get("rows_2026"), t.get("rows_common")))


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true", help="decode both sides and write the ledger")
    parser.add_argument("--check", action="store_true", help="compare a fresh decode with the ledger (default)")
    args = parser.parse_args(argv)

    fresh = build_ledger()
    if args.write:
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with open(LEDGER, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(fresh, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        print("C03_TABLES_2026: WROTE %s" % LEDGER.relative_to(ROOT).as_posix())
    elif LEDGER.exists():
        recorded = load_json(LEDGER)
        if recorded != fresh:
            print("PROBLEM: ledger differs from a fresh decode (run --write)")
            for key in sorted(set(recorded) | set(fresh)):
                if recorded.get(key) != fresh.get(key):
                    print("  differs: %s" % key)
            print("C03_TABLES_2026: FAIL (ledger drift)")
            return 1
    else:
        print("PROBLEM: missing %s (run --write)" % LEDGER.relative_to(ROOT))
        print("C03_TABLES_2026: FAIL (missing ledger)")
        return 1
    if fresh["totals"]["blocked"]:
        print("C03_TABLES_2026: FAIL (%d blocked)" % fresh["totals"]["blocked"])
        return 1
    print(pass_line(fresh))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
