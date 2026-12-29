"""Validate the LXJ-695 static evidence pack under Docs/recon.

This gate only checks file presence, JSON validity, status envelope consistency,
and the expected evidence counts. It does not re-run Ghidra or prove the claims.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECON = ROOT / "Docs" / "recon"

A_TASKS = [f"a{i:02d}" for i in range(1, 13)]
C_TASKS = [f"c-c{i:02d}" for i in range(1, 5)]
VALID_STATUS = {"verified", "hypothesis_only", "blocked", "partial"}


def main() -> int:
    problems: list[str] = []
    rows: list[tuple[str, str, int]] = []
    for name in A_TASKS + C_TASKS:
        path = RECON / f"{name}.json"
        if not path.exists():
            problems.append(f"{name}: missing {path.relative_to(ROOT)}")
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except Exception as exc:  # noqa: BLE001 - report parse failure as audit output
            problems.append(f"{name}: invalid JSON: {exc}")
            continue
        status = data.get("status")
        if status not in VALID_STATUS:
            problems.append(f"{name}: unexpected or missing status {status!r}")
        evidence = data.get("evidence") or []
        if name in A_TASKS:
            if data.get("task_id") != name.upper():
                problems.append(f"{name}: task_id {data.get('task_id')!r} != {name.upper()!r}")
            if not isinstance(evidence, list) or not evidence:
                problems.append(f"{name}: A task requires non-empty evidence list")
            if not data.get("dlls"):
                problems.append(f"{name}: A task requires dlls")
            if name in {"a01", "a02", "a03", "a04", "a05", "a06", "a07", "a08", "a10", "a12"}:
                if status != "verified":
                    problems.append(f"{name}: expected verified, got {status!r}")
            else:
                if status != "hypothesis_only":
                    problems.append(f"{name}: expected hypothesis_only, got {status!r}")
        else:
            if status != "partial":
                problems.append(f"{name}: expected partial, got {status!r}")
        rows.append((name, str(status), len(evidence)))

    for name, status, count in rows:
        print(f"{name}: {status} (evidence={count})")
    if problems:
        for problem in problems:
            print(f"PROBLEM: {problem}")
        print(f"RESULT: FAIL ({len(problems)} problem(s))")
        return 1
    print(
        "RESULT: OK "
        f"({len(rows)} files; A verified=10 hypothesis_only=2; C partial=4)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
