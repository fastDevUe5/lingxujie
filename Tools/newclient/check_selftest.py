"""Gate the headless LXJNewClient gameplay self-test log and write a small JSON report."""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


REQUIRED = [
    "SELFTEST begin",
    "SELFTEST move dist=",
    "SELFTEST combat defeats=",
    "SELFTEST save-load",
    "SELFTEST reset",
    "SELFTEST PASS",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--ue-exit", required=True, type=int)
    args = parser.parse_args()

    text = args.log.read_text(encoding="utf-8", errors="replace") if args.log.exists() else ""
    lines = [line.rstrip("\r") for line in text.splitlines()]
    new_client = [line for line in lines if "[NewClient]" in line]
    joined = "\n".join(new_client)
    problems: list[str] = []

    if args.ue_exit != 0:
        problems.append(f"UnrealEditor-Cmd exit code {args.ue_exit} (expected 0)")
    for marker in REQUIRED:
        if marker not in joined:
            problems.append(f"missing log marker: {marker}")
    if "SELFTEST FAIL" in joined:
        failed = [line for line in new_client if "SELFTEST FAIL" in line]
        problems.append("self-test reported failure: " + " | ".join(failed))
    for fatal in ("Fatal error", "Assertion failed"):
        if fatal.lower() in text.lower():
            problems.append(f"engine fatal marker present: {fatal}")

    pass_lines = [line for line in new_client if "SELFTEST PASS" in line]
    if pass_lines and "counts-and-save-loop" not in pass_lines[-1]:
        problems.append("pass marker is not the counts-and-save-loop result")
    reset_lines = [line for line in new_client if "SELFTEST reset" in line]
    if reset_lines and "saveGone=1" not in reset_lines[-1]:
        problems.append("reset did not delete the local save")

    report = {
        "captured_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "gate": "new-client gameplay self-test",
        "ue_exit_code": args.ue_exit,
        "log": str(args.log),
        "required_markers": REQUIRED,
        "new_client_log": new_client,
        "problems": problems,
        "passed": not problems,
        "command": "bash Tools/newclient/run_selftest.sh",
    }
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for line in new_client:
        print(line)
    if problems:
        print("SELFTEST RESULT: FAIL")
        for problem in problems:
            print("  - " + problem)
        return 1
    print("SELFTEST RESULT: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
