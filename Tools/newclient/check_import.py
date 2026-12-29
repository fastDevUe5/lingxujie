"""Gate the headless asset import report.

Exit 0 only when every selected manifest asset was processed, passed verification,
and no report-level problems were recorded.  Prints RESULT: PASS or RESULT: FAIL.
"""
from __future__ import annotations

import argparse
import json
import os
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("pilot", "full"), default="full")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--report", default=None)
    parser.add_argument("--manifest", default="Assets/NewClient/manifest.json")
    args = parser.parse_args()

    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    report_path = args.report or os.path.join(root, "Saved", "newclient", "import_%s_report.json" % args.mode)
    manifest_path = args.manifest if os.path.isabs(args.manifest) else os.path.join(root, args.manifest)

    problems = []
    if not os.path.isfile(manifest_path):
        print("RESULT: FAIL (manifest missing: %s)" % manifest_path)
        return 1
    if not os.path.isfile(report_path):
        print("RESULT: FAIL (report missing: %s)" % report_path)
        return 1

    with open(manifest_path, "r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    with open(report_path, "r", encoding="utf-8") as handle:
        report = json.load(handle)

    expected_entries = manifest.get("assets", [])
    limit = args.limit
    if args.mode == "pilot":
        limit = limit or 12
    if limit and limit > 0:
        expected_entries = expected_entries[:limit]
    expected = len(expected_entries)
    expected_ids = [entry.get("id") for entry in expected_entries]

    if report.get("mode") != args.mode:
        problems.append("report mode %r != %r" % (report.get("mode"), args.mode))
    summary = report.get("summary", {})
    if summary.get("expected") != expected:
        problems.append("summary.expected %r != %d" % (summary.get("expected"), expected))
    if summary.get("processed") != expected:
        problems.append("summary.processed %r != %d" % (summary.get("processed"), expected))
    if summary.get("failed") != 0:
        problems.append("summary.failed %r != 0" % summary.get("failed"))
    if summary.get("passed") != expected:
        problems.append("summary.passed %r != %d" % (summary.get("passed"), expected))
    if report.get("problems"):
        problems.append("report problems: %s" % "; ".join(str(p) for p in report["problems"]))

    assets = report.get("assets", [])
    actual_ids = [item.get("id") for item in assets]
    if actual_ids != expected_ids:
        problems.append("asset order/ids differ from manifest prefix")
    for item in assets:
        if not item.get("ok"):
            problems.append("asset %s not ok: %s" % (item.get("id"), "; ".join(item.get("problems", []))))
        if not item.get("asset_class"):
            problems.append("asset %s has no verified asset class" % item.get("id"))

    print("IMPORT GATE mode=%s expected=%d processed=%s passed=%s failed=%s report=%s" % (
        args.mode, expected, summary.get("processed"), summary.get("passed"),
        summary.get("failed"), report_path))
    if problems:
        for problem in problems:
            print("PROBLEM: " + problem)
        print("RESULT: FAIL")
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
