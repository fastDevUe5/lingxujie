"""Read-only byte-level diff of loose files (everything except the 7 PAK files) between the installed 2026 client
and the CN2025 fixed-source client dir (DECISIONS D41; complements Tools/baseline_diff_2026.py for the paks).

Both trees are only read. A PermissionError / OSError is reported as BLOCKED (exit 3) and never worked around.

Output ledger: Assets/OriginalClient/manifests/baseline-diff-2026-loose.json

    py Tools/baseline_diff_2026_loose.py --write    # hash both trees and write the ledger
    py Tools/baseline_diff_2026_loose.py --check    # validate the ledger (no file access; default)
    py Tools/baseline_diff_2026_loose.py --verify   # re-read both trees and compare with the ledger

Expected PASS line:
    BASELINE_DIFF_2026_LOOSE: PASS files_2025=5024 files_2026=5255 shared=5020 shared_equal=? shared_diff=? only_2025=4 only_2026=235
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "Tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
from read_2026_pak import hash_whole_file  # noqa: E402 - reuse the read-only sha256 helper

LEDGER = ROOT / "Assets" / "OriginalClient" / "manifests" / "baseline-diff-2026-loose.json"
DIR_2026 = Path(r"C:\MoyoI\新墨香")
DIR_2025 = Path(r"C:\Users\tk\Desktop\moxiang-study\client")
SCHEMA_VERSION = 1
PAK_SUFFIX = ".pak"


def read_version(client_dir: Path) -> str:
    version_file = client_dir / "MHVerInfo.ver"
    if not version_file.exists():
        return ""
    return version_file.read_text(encoding="ascii", errors="replace").strip("\r\n\x00 ")


def walk_loose(root: Path) -> dict:
    """Map casefolded relative path -> (display relative path with '/', size).  .pak files are excluded."""
    out = {}
    for base, _dirs, files in os.walk(root):
        for name in files:
            full = Path(base) / name
            rel = os.path.relpath(full, root).replace("\\", "/")
            if rel.lower().endswith(PAK_SUFFIX):
                continue
            out[rel.lower()] = (rel, full.stat().st_size)
    return out


def build_ledger() -> dict:
    tree_2025 = walk_loose(DIR_2025)
    tree_2026 = walk_loose(DIR_2026)
    keys_2025 = set(tree_2025)
    keys_2026 = set(tree_2026)
    shared = sorted(keys_2025 & keys_2026)
    only_2025 = sorted(keys_2025 - keys_2026)
    only_2026 = sorted(keys_2026 - keys_2025)

    shared_diff = []
    shared_equal = 0
    for key in shared:
        rel_2025, size_2025 = tree_2025[key]
        rel_2026, size_2026 = tree_2026[key]
        sha_2025 = hash_whole_file(DIR_2025 / rel_2025)
        sha_2026 = hash_whole_file(DIR_2026 / rel_2026)
        if sha_2025 == sha_2026 and size_2025 == size_2026:
            shared_equal += 1
        else:
            shared_diff.append({
                "path": rel_2026 if rel_2026 == rel_2025 else "%s | %s" % (rel_2025, rel_2026),
                "size_2025": size_2025, "sha256_2025": sha_2025,
                "size_2026": size_2026, "sha256_2026": sha_2026,
            })

    only_2025_rows = [{"path": tree_2025[k][0], "size": tree_2025[k][1],
                       "sha256": hash_whole_file(DIR_2025 / tree_2025[k][0])} for k in only_2025]
    only_2026_rows = [{"path": tree_2026[k][0], "size": tree_2026[k][1],
                       "sha256": hash_whole_file(DIR_2026 / tree_2026[k][0])} for k in only_2026]

    by_top = {}
    for label, mapping in (("2025", tree_2025), ("2026", tree_2026)):
        for key, (rel, _size) in mapping.items():
            top = rel.split("/")[0] if "/" in rel else "(root)"
            by_top.setdefault(top, Counter())
            if label == "2025":
                by_top[top]["files_2025"] += 1
            else:
                by_top[top]["files_2026"] += 1
    top_of = {}
    for key, (rel, _size) in tree_2026.items():
        top_of[key] = rel.split("/")[0] if "/" in rel else "(root)"
    for key in shared:
        top = top_of[key]
        by_top[top]["shared"] += 1
    for row in shared_diff:
        top = row["path"].split("/")[0] if "/" in row["path"] else "(root)"
        by_top.setdefault(top, Counter())["shared_diff"] += 1
    for row in only_2025_rows:
        top = row["path"].split("/")[0] if "/" in row["path"] else "(root)"
        by_top.setdefault(top, Counter())["only_in_2025"] += 1
    for row in only_2026_rows:
        top = row["path"].split("/")[0] if "/" in row["path"] else "(root)"
        by_top.setdefault(top, Counter())["only_in_2026"] += 1
    by_top_out = {}
    for top in sorted(by_top):
        c = by_top[top]
        by_top_out[top] = {
            "files_2025": c.get("files_2025", 0), "files_2026": c.get("files_2026", 0),
            "shared": c.get("shared", 0), "shared_equal": c.get("shared", 0) - c.get("shared_diff", 0),
            "shared_diff": c.get("shared_diff", 0),
            "only_in_2025": c.get("only_in_2025", 0), "only_in_2026": c.get("only_in_2026", 0),
        }

    by_ext = Counter()
    for row in only_2026_rows:
        suffix = Path(row["path"]).suffix.lower().lstrip(".") or "(no ext)"
        by_ext[suffix] += 1

    return {
        "schema_version": SCHEMA_VERSION,
        "tool": "Tools/baseline_diff_2026_loose.py",
        "scope": "read-only byte-level diff of loose files (everything except *.pak) of the installed 2026 client vs the CN2025 fixed-source client dir; pak files are covered by baseline-diff-2026.json (LXJ-748)",
        "excluded": {"suffix": PAK_SUFFIX, "reason": "covered by Tools/baseline_diff_2026.py (LXJ-748)"},
        "baseline_2026": {"client_dir": str(DIR_2026), "version": read_version(DIR_2026)},
        "equivalent_source_2025": {"client_dir": str(DIR_2025), "version": read_version(DIR_2025)},
        "totals": {
            "files_2025": len(tree_2025), "files_2026": len(tree_2026),
            "shared": len(shared), "shared_equal": shared_equal,
            "shared_diff": len(shared_diff),
            "only_in_2025": len(only_2025_rows), "only_in_2026": len(only_2026_rows),
        },
        "by_top": by_top_out,
        "only_in_2026_by_ext": dict(sorted(by_ext.items())),
        "shared_diff": shared_diff,
        "only_in_2025": only_2025_rows,
        "only_in_2026": only_2026_rows,
    }


def validate(ledger: dict) -> list[str]:
    problems: list[str] = []
    if ledger.get("schema_version") != SCHEMA_VERSION:
        problems.append("schema_version must be %d" % SCHEMA_VERSION)
    if ledger.get("tool") != "Tools/baseline_diff_2026_loose.py":
        problems.append("tool must be Tools/baseline_diff_2026_loose.py")
    for section in ("baseline_2026", "equivalent_source_2025"):
        if not (ledger.get(section) or {}).get("version"):
            problems.append("%s.version is required" % section)
    totals = ledger.get("totals") or {}
    diff = ledger.get("shared_diff") or []
    only_2025 = ledger.get("only_in_2025") or []
    only_2026 = ledger.get("only_in_2026") or []
    expected = {
        "shared_diff": len(diff),
        "only_in_2025": len(only_2025),
        "only_in_2026": len(only_2026),
    }
    for key, value in expected.items():
        if totals.get(key) != value:
            problems.append("totals.%s=%r != list length %d" % (key, totals.get(key), value))
    shared = totals.get("shared")
    equal = totals.get("shared_equal")
    if not isinstance(shared, int) or not isinstance(equal, int):
        problems.append("totals.shared/shared_equal must be integers")
    else:
        if equal + len(diff) != shared:
            problems.append("totals.shared_equal + shared_diff != shared")
        if totals.get("files_2026") != shared + len(only_2026):
            problems.append("totals.files_2026 != shared + only_in_2026")
        if totals.get("files_2025") != shared + len(only_2025):
            problems.append("totals.files_2025 != shared + only_in_2025")
    for row in diff:
        for key in ("path", "sha256_2025", "sha256_2026"):
            if not row.get(key):
                problems.append("shared_diff row missing %s: %r" % (key, row.get("path")))
    for row in only_2025 + only_2026:
        for key in ("path", "sha256"):
            if not row.get(key):
                problems.append("only-in row missing %s" % key)
    return problems


def pass_line(ledger: dict) -> str:
    t = ledger.get("totals") or {}
    return ("BASELINE_DIFF_2026_LOOSE: PASS files_2025=%s files_2026=%s shared=%s shared_equal=%s "
            "shared_diff=%s only_2025=%s only_2026=%s"
            % (t.get("files_2025"), t.get("files_2026"), t.get("shared"), t.get("shared_equal"),
               t.get("shared_diff"), t.get("only_in_2025"), t.get("only_in_2026")))


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true", help="hash both trees and write the ledger")
    parser.add_argument("--verify", action="store_true", help="re-read both trees and compare with the ledger")
    parser.add_argument("--check", action="store_true", help="validate the ledger only (default)")
    args = parser.parse_args(argv)

    if args.write or args.verify:
        try:
            fresh = build_ledger()
        except PermissionError as exc:
            print("BASELINE_DIFF_2026_LOOSE: BLOCKED PermissionError: %s" % exc)
            print("  rule: a locked file is reported blocked and never worked around")
            return 3
        except OSError as exc:
            print("BASELINE_DIFF_2026_LOOSE: FAIL (%s: %s)" % (type(exc).__name__, exc))
            return 1
        if args.write:
            LEDGER.parent.mkdir(parents=True, exist_ok=True)
            with open(LEDGER, "w", encoding="utf-8", newline="\n") as handle:
                json.dump(fresh, handle, ensure_ascii=False, indent=2)
                handle.write("\n")
            problems = validate(fresh)
            if problems:
                for problem in problems:
                    print("PROBLEM: %s" % problem)
                print("BASELINE_DIFF_2026_LOOSE: FAIL (%d issue(s) after write)" % len(problems))
                return 1
            print("BASELINE_DIFF_2026_LOOSE: WROTE %s" % LEDGER.relative_to(ROOT).as_posix())
            print(pass_line(fresh))
            return 0
        if not LEDGER.exists():
            print("PROBLEM: missing %s (run --write)" % LEDGER.relative_to(ROOT))
            print("BASELINE_DIFF_2026_LOOSE: FAIL (missing ledger)")
            return 1
        recorded = json.loads(LEDGER.read_text(encoding="utf-8-sig"))
        if recorded == fresh:
            print(pass_line(fresh).replace(": PASS ", ": VERIFY PASS ", 1) + " (re-read trees match the ledger)")
            return 0
        print("PROBLEM: re-read trees differ from the recorded ledger (write a new ledger with --write)")
        for key in sorted(set(recorded) | set(fresh)):
            if recorded.get(key) != fresh.get(key):
                print("  differs: %s" % key)
        print("BASELINE_DIFF_2026_LOOSE: FAIL (verify mismatch)")
        return 1

    if not LEDGER.exists():
        print("PROBLEM: missing %s (run --write)" % LEDGER.relative_to(ROOT))
        print("BASELINE_DIFF_2026_LOOSE: FAIL (missing ledger)")
        return 1
    try:
        ledger = json.loads(LEDGER.read_text(encoding="utf-8-sig"))
    except ValueError as exc:
        print("PROBLEM: invalid ledger JSON: %s" % exc)
        print("BASELINE_DIFF_2026_LOOSE: FAIL (invalid JSON)")
        return 1
    problems = validate(ledger)
    if problems:
        for problem in problems:
            print("PROBLEM: %s" % problem)
        print("BASELINE_DIFF_2026_LOOSE: FAIL (%d issue(s))" % len(problems))
        return 1
    print(pass_line(ledger))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
