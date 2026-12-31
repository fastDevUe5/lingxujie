"""Read-only entry-level diff between the installed 2026 client paks and the CN2025 fixed-source paks (DECISIONS D41).

Both sides are opened with mode "rb" only; nothing is written next to any pak.  A PermissionError /
OSError is reported as BLOCKED (exit 3) and never worked around.

Output ledger: Assets/OriginalClient/manifests/baseline-diff-2026.json

    py Tools/baseline_diff_2026.py --write    # read both pak sets (all payload hashes) and write the ledger
    py Tools/baseline_diff_2026.py --check    # validate the ledger (no pak access; default)
    py Tools/baseline_diff_2026.py --verify   # re-read both pak sets and compare with the ledger

Expected PASS line:
    BASELINE_DIFF_2026: PASS paks=7 shared=17752 shared_equal=17752 shared_diff=0 only_2025=0 only_2026=543
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "Tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import read_2026_pak as pak_reader  # noqa: E402 - reuse the read-only 2026 pak reader

LEDGER = ROOT / "Assets" / "OriginalClient" / "manifests" / "baseline-diff-2026.json"
DIR_2026 = Path(r"C:\MoyoI\新墨香")
DIR_2025 = Path(r"C:\Users\tk\Desktop\moxiang-study\client")
FIXED_INSTALLER = r"C:\Users\tk\Desktop\mx\MXCN_241028.exe"
FIXED_INSTALLER_SHA256 = "e4435753c20b1254298311b520b776c4a0448b19b808615a74240772e1ad335b"
PAKS = ("Map.pak", "Effect.pak", "NPC.pak", "Titan.pak", "monster.pak", "Character.pak", "Pet.pak")
SCHEMA_VERSION = 1


def read_version(client_dir: Path) -> str:
    version_file = client_dir / "MHVerInfo.ver"
    if not version_file.exists():
        return ""
    return version_file.read_text(encoding="ascii", errors="replace").strip("\r\n\x00 ")


def read_pak(path: Path) -> dict:
    """Read-only full scan: every entry with payload size and SHA-256, plus the whole-file hash."""
    meta, entries = pak_reader.scan(path, lambda name: True)
    names = [entry["name"] for entry in entries]
    if len(set(names)) != len(names):
        duplicates = sorted(name for name, count in Counter(names).items() if count > 1)
        raise pak_reader.PakFormatError("%s: duplicate entry names: %s" % (path.name, duplicates[:5]))
    return {
        "size": path.stat().st_size,
        "sha256": pak_reader.hash_whole_file(path),
        "entries": {entry["name"]: (entry["payload_size"], entry["payload_sha256"]) for entry in entries},
        "scan": meta,
    }


def build_ledger() -> dict:
    paks_out = []
    totals = Counter()
    for pak_name in PAKS:
        side_2025 = DIR_2025 / pak_name
        side_2026 = DIR_2026 / pak_name
        for side in (side_2025, side_2026):
            if not side.exists():
                raise FileNotFoundError("missing pak: %s" % side)
        info_2025 = read_pak(side_2025)
        info_2026 = read_pak(side_2026)
        names_2025 = info_2025["entries"]
        names_2026 = info_2026["entries"]
        shared = sorted(set(names_2025) & set(names_2026))
        only_2025 = sorted(set(names_2025) - set(names_2026))
        only_2026 = sorted(set(names_2026) - set(names_2025))
        shared_diff = []
        for name in shared:
            size_2025, sha_2025 = names_2025[name]
            size_2026, sha_2026 = names_2026[name]
            if sha_2025 != sha_2026:
                shared_diff.append({
                    "name": name,
                    "size_2025": size_2025, "sha256_2025": sha_2025,
                    "size_2026": size_2026, "sha256_2026": sha_2026,
                })
        only_2026_rows = []
        for name in only_2026:
            size_2026, sha_2026 = names_2026[name]
            only_2026_rows.append({"name": name, "payload_size": size_2026, "payload_sha256": sha_2026})
        only_2025_rows = [{"name": name, "payload_size": names_2025[name][0],
                           "payload_sha256": names_2025[name][1]} for name in only_2025]
        entry = {
            "pak": pak_name,
            "pak_2025": {"size": info_2025["size"], "sha256": info_2025["sha256"]},
            "pak_2026": {"size": info_2026["size"], "sha256": info_2026["sha256"]},
            "entries_2025": len(names_2025),
            "entries_2026": len(names_2026),
            "shared": len(shared),
            "shared_equal": len(shared) - len(shared_diff),
            "shared_diff": shared_diff,
            "only_in_2025": only_2025_rows,
            "only_in_2026": only_2026_rows,
        }
        paks_out.append(entry)
        totals["entries_2025"] += entry["entries_2025"]
        totals["entries_2026"] += entry["entries_2026"]
        totals["shared"] += entry["shared"]
        totals["shared_equal"] += entry["shared_equal"]
        totals["shared_diff"] += len(shared_diff)
        totals["only_in_2025"] += len(only_2025_rows)
        totals["only_in_2026"] += len(only_2026_rows)

    by_ext = Counter()
    for entry in paks_out:
        for row in entry["only_in_2026"]:
            suffix = Path(row["name"]).suffix.lower().lstrip(".") or "(no ext)"
            by_ext[suffix] += 1

    return {
        "schema_version": SCHEMA_VERSION,
        "tool": "Tools/baseline_diff_2026.py",
        "scope": "read-only entry-level diff of the 7 PAK files; original files are never modified",
        "baseline_2026": {
            "client_dir": str(DIR_2026),
            "version": read_version(DIR_2026),
            "version_file": "MHVerInfo.ver",
        },
        "equivalent_source_2025": {
            "client_dir": str(DIR_2025),
            "version": read_version(DIR_2025),
            "fixed_source_installer": FIXED_INSTALLER,
            "installer_sha256": FIXED_INSTALLER_SHA256,
        },
        "paks": paks_out,
        "totals": {
            "paks": len(paks_out),
            "entries_2025": totals["entries_2025"],
            "entries_2026": totals["entries_2026"],
            "shared": totals["shared"],
            "shared_equal": totals["shared_equal"],
            "shared_diff": totals["shared_diff"],
            "only_in_2025": totals["only_in_2025"],
            "only_in_2026": totals["only_in_2026"],
        },
        "only_in_2026_by_ext": dict(sorted(by_ext.items())),
    }


def validate(ledger: dict) -> list[str]:
    problems: list[str] = []
    if ledger.get("schema_version") != SCHEMA_VERSION:
        problems.append("schema_version must be %d" % SCHEMA_VERSION)
    if ledger.get("tool") != "Tools/baseline_diff_2026.py":
        problems.append("tool must be Tools/baseline_diff_2026.py")
    for section, key in (("baseline_2026", "version"), ("equivalent_source_2025", "version")):
        if not (ledger.get(section) or {}).get(key):
            problems.append("%s.%s is required" % (section, key))
    paks = ledger.get("paks") or []
    if [p.get("pak") for p in paks] != list(PAKS):
        problems.append("paks must be %s in order" % (PAKS,))
    sums = Counter()
    for entry in paks:
        label = entry.get("pak") or "?"
        for key in ("pak_2025", "pak_2026"):
            side = entry.get(key) or {}
            if not side.get("sha256") or not side.get("size"):
                problems.append("%s: %s needs size and sha256" % (label, key))
        shared = entry.get("shared")
        equal = entry.get("shared_equal")
        diff = entry.get("shared_diff") or []
        only_2025 = entry.get("only_in_2025") or []
        only_2026 = entry.get("only_in_2026") or []
        if not isinstance(shared, int) or not isinstance(equal, int):
            problems.append("%s: shared/shared_equal must be integers" % label)
            continue
        if equal + len(diff) != shared:
            problems.append("%s: shared_equal + len(shared_diff) != shared" % label)
        if entry.get("entries_2025") != shared + len(only_2025):
            problems.append("%s: entries_2025 != shared + only_in_2025" % label)
        if entry.get("entries_2026") != shared + len(only_2026):
            problems.append("%s: entries_2026 != shared + only_in_2026" % label)
        for row in diff:
            for key in ("name", "sha256_2025", "sha256_2026"):
                if not row.get(key):
                    problems.append("%s: shared_diff row missing %s" % (label, key))
        for row in only_2026 + only_2025:
            for key in ("name", "payload_size", "payload_sha256"):
                if not row.get(key) and row.get(key) != 0:
                    problems.append("%s: only-in row missing %s" % (label, key))
        sums["entries_2025"] += entry.get("entries_2025") or 0
        sums["entries_2026"] += entry.get("entries_2026") or 0
        sums["shared"] += shared
        sums["shared_equal"] += equal
        sums["shared_diff"] += len(diff)
        sums["only_in_2025"] += len(only_2025)
        sums["only_in_2026"] += len(only_2026)
    totals = ledger.get("totals") or {}
    for key in ("paks", "entries_2025", "entries_2026", "shared", "shared_equal",
                "shared_diff", "only_in_2025", "only_in_2026"):
        expected = len(paks) if key == "paks" else sums.get(key, 0)
        if totals.get(key) != expected:
            problems.append("totals.%s=%r does not match sum %r" % (key, totals.get(key), expected))
    return problems


def pass_line(ledger: dict) -> str:
    totals = ledger.get("totals") or {}
    return ("BASELINE_DIFF_2026: PASS paks=%s shared=%s shared_equal=%s shared_diff=%s "
            "only_2025=%s only_2026=%s entries_2026=%s"
            % (totals.get("paks"), totals.get("shared"), totals.get("shared_equal"),
               totals.get("shared_diff"), totals.get("only_in_2025"),
               totals.get("only_in_2026"), totals.get("entries_2026")))


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true", help="read both pak sets and write the ledger")
    parser.add_argument("--verify", action="store_true", help="re-read both pak sets and compare with the ledger")
    parser.add_argument("--check", action="store_true", help="validate the ledger only (default)")
    args = parser.parse_args(argv)

    if args.write or args.verify:
        try:
            fresh = build_ledger()
        except PermissionError as exc:
            print("BASELINE_DIFF_2026: BLOCKED PermissionError: %s" % exc)
            print("  rule: a locked pak is reported blocked and never worked around")
            return 3
        except (FileNotFoundError, OSError, pak_reader.PakFormatError) as exc:
            print("BASELINE_DIFF_2026: FAIL (%s: %s)" % (type(exc).__name__, exc))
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
                print("BASELINE_DIFF_2026: FAIL (%d issue(s) after write)" % len(problems))
                return 1
            print("BASELINE_DIFF_2026: WROTE %s" % LEDGER.relative_to(ROOT).as_posix())
            print(pass_line(fresh))
            return 0
        if not LEDGER.exists():
            print("PROBLEM: missing %s (run --write)" % LEDGER.relative_to(ROOT))
            print("BASELINE_DIFF_2026: FAIL (missing ledger)")
            return 1
        recorded = json.loads(LEDGER.read_text(encoding="utf-8-sig"))
        if recorded == fresh:
            print(pass_line(fresh).replace(": PASS ", ": VERIFY PASS ", 1) + " (re-read paks match the ledger)")
            return 0
        print("PROBLEM: re-read paks differ from the recorded ledger (write a new ledger with --write)")
        for key in sorted(set(recorded) | set(fresh)):
            if recorded.get(key) != fresh.get(key):
                print("  differs: %s" % key)
        print("BASELINE_DIFF_2026: FAIL (verify mismatch)")
        return 1

    if not LEDGER.exists():
        print("PROBLEM: missing %s (run --write)" % LEDGER.relative_to(ROOT))
        print("BASELINE_DIFF_2026: FAIL (missing ledger)")
        return 1
    try:
        ledger = json.loads(LEDGER.read_text(encoding="utf-8-sig"))
    except ValueError as exc:
        print("PROBLEM: invalid ledger JSON: %s" % exc)
        print("BASELINE_DIFF_2026: FAIL (invalid JSON)")
        return 1
    problems = validate(ledger)
    if problems:
        for problem in problems:
            print("PROBLEM: %s" % problem)
        print("BASELINE_DIFF_2026: FAIL (%d issue(s))" % len(problems))
        return 1
    print(pass_line(ledger))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
