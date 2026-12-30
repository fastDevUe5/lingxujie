#!/usr/bin/env python
"""Read-only audit for P0-10 B01-B10 needs_owner applications and observation table.

It verifies the closed 10-entry ledger, checks every B item is still
needs_owner/pending/no-runtime-observation, checks the readable table and the
plan still carry all 10 B rows, and rejects false approvals or runtime claims.
It never launches the original client, Unreal Editor, or the network.
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "Docs/recon/b-needs-owner.json"
TABLE = ROOT / "Docs/recon/b-runtime-observations.md"
PLAN = ROOT / "Docs/plans/original-client-replica-plan.md"
PREFIX = "B_NEEDS_OWNER:"

TOP_KEYS = {
    "schema_version",
    "classification",
    "status",
    "runtime_permitted",
    "owner_approval_required",
    "observed_runtime_evidence",
    "source_document",
    "entries",
}
ENTRY_KEYS = {
    "id",
    "title",
    "status",
    "owner_decision",
    "runtime_observation_recorded",
    "runtime_admitted",
    "minimum_observation_request",
    "currently_known_static",
    "not_admitted",
    "blocks",
    "does_not_block",
    "extension_card_rule",
}
IDS = ["B01", "B02", "B03", "B04", "B05", "B06", "B07", "B08", "B09", "B10"]
EXPECTED_NOT_ADMITTED = {
    "B01": {"original_key_binding", "mouse_capture", "camera_rotation_zoom_recenter_runtime"},
    "B02": {"attack_startup_frames", "hit_frames", "recovery_frames", "combo_and_cancel_rules"},
    "B03": {"aggro", "patrol", "monster_ai_runtime", "death_respawn_rules"},
    "B04": {"damage_formula", "skill_read_cast", "cooldown_runtime", "hit_detection", "original_numeric_values"},
    "B05": {"drop_probability", "experience_formula", "leveling_curve", "enhancement_rules", "economy_rules"},
    "B06": {"creation_option_binding", "preview_defaults", "server_validated_creation_rules"},
    "B07": {"server_list_connection", "login_and_secondary_password", "character_create_select_world_runtime", "cancel_logout_delete_back_runtime"},
    "B08": {"pet_summon", "follow_behavior", "pet_combat", "pet_merge_level_skill"},
    "B09": {"npc_runtime_dialogue", "shop_transactions", "quest_script_state_machine", "rewards"},
    "B10": {"original_save_timing", "original_account_name_memory", "server_character_persistence_protocol"},
}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def nonempty(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def validate(contract, table_text: str, plan_text: str, root=ROOT):
    errors = []
    if not isinstance(contract, dict):
        return ["ledger must be an object"]
    if set(contract) != TOP_KEYS:
        errors.append("top-level keys differ from closed ledger shape")
    if contract.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    if contract.get("classification") != "B":
        errors.append("classification must be B")
    if contract.get("status") != "needs_owner":
        errors.append("top-level status must be needs_owner")
    if contract.get("runtime_permitted") is not False:
        errors.append("runtime_permitted must be false")
    if contract.get("owner_approval_required") is not True:
        errors.append("owner_approval_required must be true")
    if contract.get("observed_runtime_evidence") != []:
        errors.append("observed_runtime_evidence must be empty")
    source = contract.get("source_document")
    if source != "Docs/plans/original-client-replica-plan.md":
        errors.append("source_document must point at the replica plan")
    elif not (root / source).is_file():
        errors.append("source_document is missing")

    entries = contract.get("entries")
    if not isinstance(entries, list):
        errors.append("entries must be an array")
        return errors
    if len(entries) != 10:
        errors.append("entries must contain exactly 10 B items")
    ids = [e.get("id") for e in entries if isinstance(e, dict)]
    if len(ids) != len(set(ids)):
        errors.append("duplicate B ids")
    if set(ids) != set(IDS):
        errors.append("B id set differs from B01-B10")
    for entry in entries:
        if not isinstance(entry, dict):
            errors.append("entry is not an object")
            continue
        bid = entry.get("id")
        if not bid:
            continue
        if set(entry) != ENTRY_KEYS:
            errors.append(f"{bid}: entry keys differ from closed shape")
        if entry.get("status") != "needs_owner":
            errors.append(f"{bid}: status must stay needs_owner")
        if entry.get("owner_decision") != "pending":
            errors.append(f"{bid}: owner_decision must stay pending")
        if entry.get("runtime_observation_recorded") is not False:
            errors.append(f"{bid}: runtime_observation_recorded must be false")
        if entry.get("runtime_admitted") is not False:
            errors.append(f"{bid}: runtime_admitted must be false")
        for key in ("title", "minimum_observation_request", "currently_known_static", "blocks", "does_not_block", "extension_card_rule"):
            if not nonempty(entry.get(key)):
                errors.append(f"{bid}: {key} is empty")
        not_admitted = entry.get("not_admitted")
        if not isinstance(not_admitted, list) or not not_admitted or not all(nonempty(x) for x in not_admitted):
            errors.append(f"{bid}: not_admitted must be a non-empty string array")
        elif len(not_admitted) != len(set(not_admitted)):
            errors.append(f"{bid}: duplicate not_admitted item")
        elif set(not_admitted) != EXPECTED_NOT_ADMITTED.get(bid, set()):
            errors.append(f"{bid}: not_admitted differs from approved B residual set")
        if not nonempty(entry.get("does_not_block")):
            errors.append(f"{bid}: missing non-blocking scope")

    # Readable table: each B id has a needs_owner/pending/no-sample row.
    if not isinstance(table_text, str):
        errors.append("table file could not be read")
    else:
        if "没有运行原客户端" not in table_text:
            errors.append("table must explicitly state the client was not run")
        if "runtime_observation_recorded=false" not in table_text:
            errors.append("table must record runtime_observation_recorded=false")
        if "runtime_observation_recorded=true" in table_text or "owner_decision=approved" in table_text:
            errors.append("table contains forbidden runtime/approval claim")
        rows = {}
        for line in table_text.splitlines():
            match = re.match(r"^\|\s*(B\d{2})\s*\|\s*([^|]+)\|", line)
            if match:
                rows.setdefault(match.group(1), []).append(line)
        if set(rows) != set(IDS):
            errors.append("table B rows differ from B01-B10")
        for bid in IDS:
            lines = rows.get(bid, [])
            if len(lines) != 1:
                errors.append(f"{bid}: table must have exactly one summary row")
                continue
            line = lines[0]
            if "needs_owner" not in line or "pending" not in line:
                errors.append(f"{bid}: table row is not needs_owner/pending")
            if not re.search(r"\|\s*无\s*\|", line):
                errors.append(f"{bid}: table row lacks no-sample marker")

    # Plan still carries every B id as needs_owner in all B rows.
    if not isinstance(plan_text, str):
        errors.append("plan file could not be read")
    else:
        seen = set()
        for line in plan_text.splitlines():
            match = re.match(r"^\|\s*(B\d{2})\s*\|", line)
            if not match:
                continue
            seen.add(match.group(1))
            if "needs_owner" not in line:
                errors.append(f"{match.group(1)}: plan row is not needs_owner")
        if seen != set(IDS):
            errors.append("plan B rows differ from B01-B10")
    return errors


def negative_cases(contract, table_text: str, plan_text: str):
    cases = []
    c = copy.deepcopy(contract)
    c["entries"][0]["status"] = "approved"
    cases.append(("set B01 status approved", c, table_text, plan_text))
    c = copy.deepcopy(contract)
    c["entries"][1]["runtime_observation_recorded"] = True
    cases.append(("set B02 runtime observation recorded", c, table_text, plan_text))
    c = copy.deepcopy(contract)
    c["entries"] = [e for e in c["entries"] if e["id"] != "B10"]
    cases.append(("remove B10 entry", c, table_text, plan_text))
    c = copy.deepcopy(contract)
    next(e for e in c["entries"] if e["id"] == "B06")["id"] = "B05"
    cases.append(("duplicate B05 id", c, table_text, plan_text))
    c = copy.deepcopy(contract)
    c["runtime_evidence"] = []
    cases.append(("add extra top-level runtime evidence field", c, table_text, plan_text))
    c = copy.deepcopy(contract)
    c["entries"][2]["runtime_admitted"] = True
    cases.append(("admit B03 runtime", c, table_text, plan_text))
    c = copy.deepcopy(contract)
    c["entries"][3]["owner_decision"] = "approved"
    cases.append(("mark B04 owner approved", c, table_text, plan_text))
    c = copy.deepcopy(contract)
    c["entries"][6]["does_not_block"] = ""
    cases.append(("drop B07 non-blocking scope", c, table_text, plan_text))
    c = copy.deepcopy(contract)
    c["runtime_permitted"] = True
    cases.append(("permit runtime at top level", c, table_text, plan_text))
    c = copy.deepcopy(contract)
    c["observed_runtime_evidence"] = ["fake"]
    cases.append(("inject observed runtime evidence", c, table_text, plan_text))
    c = copy.deepcopy(contract)
    md = "\n".join(line for line in table_text.splitlines() if not line.startswith("| B08 |"))
    cases.append(("remove B08 row from readable table", c, md, plan_text))
    c = copy.deepcopy(contract)
    plan = re.sub(r"^(\| B10 \|[^\n]*?)needs_owner", r"\1approved", plan_text, count=1, flags=re.M)
    cases.append(("mark B10 plan row approved", c, table_text, plan))
    return cases


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="run ledger audit and false-claim self-tests")
    parser.parse_args()
    try:
        contract = load_json(LEDGER)
        table_text = TABLE.read_text(encoding="utf-8")
        plan_text = PLAN.read_text(encoding="utf-8")
    except Exception as exc:
        print(f"{PREFIX} FAIL (load error: {exc})")
        return 1

    errors = validate(contract, table_text, plan_text)
    cases = negative_cases(contract, table_text, plan_text) if isinstance(contract, dict) else []
    for label, mutated, md, plan in cases:
        if not validate(mutated, md, plan):
            errors.append(f"false claim was accepted: {label}")

    if errors:
        for error in errors:
            print(f"{PREFIX} ERROR {error}")
        print(f"{PREFIX} FAIL ({len(errors)} errors)")
        return 1
    print(f"{PREFIX} SELF-TEST {len(cases)} false claims rejected")
    print(f"{PREFIX} PASS (B01-B10 needs_owner; no runtime observation; non_blocking)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
