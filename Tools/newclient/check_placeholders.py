#!/usr/bin/env python3
"""Gate for the LXJNewClient procedural placeholder set (no editor, no network).

Pass conditions:
- the manifest declares the complete minimal prototype set (>=22 assets);
- every asset is explicitly original_placeholder / placeholder with the project
  placeholder license and an existing proof file;
- the full headless import report covers every manifest asset and passed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLACEHOLDER_LICENSE = "ORIGINAL-PROJECT-PLACEHOLDER"
REQUIRED_KINDS = {
    "texture": 4,
    "material": 4,
    "static_mesh": 4,
    "sound": 1,
    "data_asset": 2,
    "input_action": 5,
    "input_mapping": 1,
    "map": 1,
}


def fail(errors: list[str]) -> int:
    for error in errors:
        print(f"PLACEHOLDER GATE: ERROR: {error}", file=sys.stderr)
    print(f"PLACEHOLDER GATE: FAIL ({len(errors)} problems)")
    return 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", default=str(ROOT / "Assets/NewClient/manifest.json"))
    parser.add_argument("--import-report", default=str(ROOT / "Saved/newclient/import_full_report.json"))
    args = parser.parse_args()

    errors: list[str] = []
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    assets = manifest.get("assets") or []
    if len(assets) < sum(REQUIRED_KINDS.values()):
        errors.append(f"expected at least {sum(REQUIRED_KINDS.values())} assets, found {len(assets)}")
    if "not release" not in str(manifest.get("note", "")).lower():
        errors.append("manifest note must state this is not release art")

    counts: dict[str, int] = {}
    seen_ids: set[str] = set()
    for asset in assets:
        aid = str(asset.get("id", "<missing>"))
        if aid in seen_ids:
            errors.append(f"duplicate asset id: {aid}")
        seen_ids.add(aid)
        kind = str(asset.get("kind", ""))
        counts[kind] = counts.get(kind, 0) + 1
        if asset.get("origin") != "original_placeholder":
            errors.append(f"{aid}: origin must be original_placeholder")
        if asset.get("replace_status") != "placeholder":
            errors.append(f"{aid}: replace_status must be placeholder")
        license_data = asset.get("license") or {}
        if license_data.get("code") != PLACEHOLDER_LICENSE:
            errors.append(f"{aid}: license.code must be {PLACEHOLDER_LICENSE}")
        if not str(license_data.get("holder", "")).strip():
            errors.append(f"{aid}: license.holder is empty")
        proof = str(license_data.get("proof", ""))
        if not proof or not (ROOT / proof).is_file():
            errors.append(f"{aid}: license proof file missing: {proof or '<empty>'}")
        source = str(asset.get("source", ""))
        if not source.startswith("SourceArt/NewClient/") or not (ROOT / source).is_file():
            errors.append(f"{aid}: placeholder source missing: {source or '<empty>'}")

    for kind, minimum in REQUIRED_KINDS.items():
        if counts.get(kind, 0) < minimum:
            errors.append(f"kind {kind}: expected >= {minimum}, found {counts.get(kind, 0)}")

    report_path = Path(args.import_report)
    report_assets: dict[str, dict] = {}
    if not report_path.is_file():
        errors.append(f"import report missing: {report_path} (run bash Tools/newclient/import_assets.sh full)")
    else:
        report = json.loads(report_path.read_text(encoding="utf-8"))
        summary = report.get("summary") or {}
        if report.get("mode") != "full":
            errors.append("import report is not a full-mode run")
        for key in ("expected", "processed", "passed"):
            if summary.get(key) != len(assets):
                errors.append(f"import summary {key}={summary.get(key)} != manifest {len(assets)}")
        if summary.get("failed") != 0 or summary.get("not_run") != 0:
            errors.append(f"import summary has failures: failed={summary.get('failed')} not_run={summary.get('not_run')}")
        for row in report.get("assets") or []:
            report_assets[str(row.get("id", ""))] = row
        for asset in assets:
            aid = str(asset.get("id", ""))
            row = report_assets.get(aid)
            if row is None:
                errors.append(f"import report has no row for {aid}")
            elif not row.get("ok"):
                errors.append(f"import report row failed for {aid}: {row.get('problems')}")
            elif row.get("asset_class") in (None, ""):
                errors.append(f"import report row has no asset_class for {aid}")

    if errors:
        return fail(errors)
    print(f"PLACEHOLDER GATE: PASS ({len(assets)} placeholder assets, {len(counts)} kinds; NOT release art)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
