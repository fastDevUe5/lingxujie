#!/usr/bin/env python
"""Read-only audit for P0-08 HFL/MTL/STM residual consumer contracts.

It validates the closed JSON schema, recomputes every recorded evidence/DLL
hash, enforces the approved source->contract status transitions, keeps every
held-out semantic runtime_admitted=false, and runs false-promotion self-tests.
It never launches the original client, the engine, or the network.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "Docs/recon/hfl-material-consumer-contracts.json"
SCHEMA = ROOT / "Docs/recon/hfl-material-consumer-contracts.schema.json"
STUDY_CLIENT = Path(r"C:\Users\tk\Desktop\moxiang-study\client")
PREFIX = "HFL_MATERIAL_CONSUMER_CONTRACT:"

DLLS = (
    "SS3DGeometryForMuk.dll",
    "SS3DRendererForMuk.dll",
    "SS3DExecutiveForMuk.dll",
    "SS3DFileStorage.dll",
)
EXPECTED = {
    "A09-C1": ("verified", "verified"),
    "A09-C2": ("verified", "verified"),
    "A09-C3": ("verified", "verified"),
    "A09-C4": ("verified", "verified"),
    "A09-C5": ("verified", "verified"),
    "A09-C6": ("hypothesis_only", "hypothesis_only"),
    "A09-C7": ("blocked", "blocked"),
    "A08-C1": ("verified", "verified"),
    "A08-C2": ("verified", "verified"),
    "A08-C3": ("verified", "verified"),
    "A08-C4": ("verified", "verified"),
    "A08-C5": ("verified", "verified"),
    "A08-C6": ("hypothesis_only", "verified"),
    "A08-C7": ("hypothesis_only", "verified"),
    "A08-C8": ("blocked", "blocked"),
}
EXPECTED_HOLDOUTS = {
    "H09-UV": ("A09-C6", "hypothesis_only"),
    "H09-BLEND": ("A09-C7", "blocked"),
    "H09-ORIENT": ("A09-C7", "blocked"),
    "H08-MTL-STM": ("A08-C8", "blocked"),
    "H08-DRAW": ("A09-C5", "hypothesis_only"),
}
STATUSES = {"verified", "hypothesis_only", "blocked"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def type_ok(value, expected) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return True


def schema_errors(value, schema, root, path="$"):
    """Small deterministic JSON-schema subset used by this closed contract."""
    errors = []
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/$defs/"):
            return [f"{path}: unsupported $ref {ref}"]
        target = root.get("$defs", {}).get(ref.split("/")[-1])
        if target is None:
            return [f"{path}: missing $def {ref}"]
        return schema_errors(value, target, root, path)
    if "type" in schema:
        types = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(type_ok(value, t) for t in types):
            return [f"{path}: expected type {schema['type']}"]
    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: const mismatch")
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: enum mismatch")
    if isinstance(value, str):
        if len(value) < schema.get("minLength", 0):
            errors.append(f"{path}: shorter than minLength")
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            errors.append(f"{path}: pattern mismatch")
    if isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: fewer than minItems")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{path}: more than maxItems")
        if "items" in schema:
            for i, item in enumerate(value):
                errors.extend(schema_errors(item, schema["items"], root, f"{path}[{i}]"))
    if isinstance(value, dict):
        required = schema.get("required", [])
        for key in required:
            if key not in value:
                errors.append(f"{path}: missing required {key}")
        props = schema.get("properties", {})
        extra_ok = schema.get("additionalProperties", True)
        for key, item in value.items():
            if key in props:
                errors.extend(schema_errors(item, props[key], root, f"{path}.{key}"))
            elif extra_ok is False:
                errors.append(f"{path}: unexpected property {key}")
            elif isinstance(extra_ok, dict):
                errors.extend(schema_errors(item, extra_ok, root, f"{path}.{key}"))
    return errors


def all_runtime_flags_false(value, path="$"):
    errors = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "runtime_admitted" and item is not False:
                errors.append(f"{path}.runtime_admitted is not false")
            errors.extend(all_runtime_flags_false(item, f"{path}.{key}"))
    elif isinstance(value, list):
        for i, item in enumerate(value):
            errors.extend(all_runtime_flags_false(item, f"{path}[{i}]"))
    return errors


def validate(contract, schema, root=ROOT):
    errors = schema_errors(contract, schema, schema)
    if not isinstance(contract, dict):
        return errors + ["contract must be an object"]
    errors.extend(all_runtime_flags_false(contract))
    errors.extend(schema_errors(contract, schema, schema))

    if contract.get("runtime_admitted") is not False:
        errors.append("top-level runtime_admitted must be false")
    if contract.get("claim_level") != "static_only":
        errors.append("claim_level must be static_only")

    # Recorded DLL hashes must match the fixed original binaries byte-for-byte.
    for dll in DLLS:
        actual = STUDY_CLIENT / dll
        if not actual.is_file():
            errors.append(f"DLL missing: {actual}")
            continue
        recorded = contract.get("dll_sha256", {}).get(dll)
        if recorded != sha256(actual):
            errors.append(f"DLL sha mismatch: {dll}")

    # Source evidence files and their frozen hashes.
    evidence_files = contract.get("evidence_files", {})
    for key, entry in evidence_files.items():
        if not isinstance(entry, dict):
            continue
        target = ROOT / entry.get("path", "")
        if not target.is_file():
            errors.append(f"evidence file missing: {entry.get('path')}")
        elif entry.get("sha256") != sha256(target):
            errors.append(f"evidence sha mismatch: {entry.get('path')}")

    # Source claim statuses come from frozen A09/A08 JSON, not from prose.
    source_claims = {}
    for sid, key in (("A09", "a09"), ("A08", "a08")):
        entry = evidence_files.get(key, {})
        source_path = ROOT / entry.get("path", "")
        if not source_path.is_file():
            continue
        src = load_json(source_path)
        for item in src.get("claims", []):
            source_claims[f"{sid}:{item.get('id')}"] = item.get("status")
        sub = contract.get("subsystems", {}).get(sid, {})
        if sub.get("source_status") != src.get("status"):
            errors.append(f"{sid}: subsystem source_status does not match frozen source")
        if sub.get("source_path") != entry.get("path"):
            errors.append(f"{sid}: subsystem source_path mismatch")

    claims = contract.get("claims", [])
    ids = [c.get("id") for c in claims if isinstance(c, dict)]
    if len(ids) != len(set(ids)):
        errors.append("duplicate claim ids")
    if set(ids) != set(EXPECTED):
        errors.append("claim id set differs from approved A09/A08 residual claim set")
    for claim in claims:
        if not isinstance(claim, dict):
            continue
        cid = claim.get("id")
        sid = claim.get("source_claim_id")
        src_key = f"{str(cid).split('-')[0]}:{sid}"
        actual_source = source_claims.get(src_key)
        if actual_source != claim.get("source_status"):
            errors.append(f"{cid}: source_status disagrees with frozen source claim")
        expected = EXPECTED.get(cid)
        if expected and (claim.get("source_status"), claim.get("status")) != expected:
            errors.append(f"{cid}: unapproved status transition")
        src_status = claim.get("source_status")
        status = claim.get("status")
        if status not in STATUSES:
            errors.append(f"{cid}: invalid status")
        if src_status != status:
            if not (src_status in {"hypothesis_only", "blocked"} and status == "verified"):
                errors.append(f"{cid}: only evidence-backed promotion to verified is allowed")
            evidence = claim.get("evidence", [])
            if len(evidence) < 2:
                errors.append(f"{cid}: promoted claim needs at least two direct evidence entries")
        evidence = claim.get("evidence", [])
        if status == "verified" and not evidence:
            errors.append(f"{cid}: verified claim has no evidence")
        for ev in evidence:
            if not isinstance(ev, dict):
                errors.append(f"{cid}: evidence entry is not an object")
                continue
            if ev.get("dll") not in DLLS:
                errors.append(f"{cid}: evidence DLL not in fixed set")
            if not re.fullmatch(r"0x[0-9a-fA-F]+", str(ev.get("va", ""))):
                errors.append(f"{cid}: evidence VA invalid")
            if not str(ev.get("excerpt", "")).strip():
                errors.append(f"{cid}: evidence excerpt empty")
            if claim.get("status") == "verified" and len(str(ev.get("excerpt", "")).strip()) < 8:
                errors.append(f"{cid}: verified evidence excerpt too short")

    # Positive anchors: the promoted A08 claims must cite the concrete functions
    # that close the old hypothesis, not just any plausible-looking excerpt.
    for cid, required_vas, required_token in (
        ("A08-C6", {"0x6300c1f0", "0x64007b00"}, "0x82"),
        ("A08-C7", {"0x64013670", "0x64005ff0", "0x64011f80"}, "local_278"),
        ("A08-C8", {"0x63008cb0"}, "STM"),
    ):
        claim = next((c for c in claims if isinstance(c, dict) and c.get("id") == cid), None)
        if not claim:
            continue
        entries = claim.get("evidence", [])
        if not required_vas.issubset({e.get("va") for e in entries if isinstance(e, dict)}):
            errors.append(f"{cid}: missing required direct evidence VA")
        if not any(required_token in str(e.get("excerpt", "")) for e in entries if isinstance(e, dict)):
            errors.append(f"{cid}: missing required evidence token {required_token}")

    holdouts = contract.get("holdouts", [])
    hids = [h.get("id") for h in holdouts if isinstance(h, dict)]
    if len(hids) != len(set(hids)):
        errors.append("duplicate holdout ids")
    if set(hids) != set(EXPECTED_HOLDOUTS):
        errors.append("holdout id set differs from explicit residual holdouts")
    for holdout in holdouts:
        if not isinstance(holdout, dict):
            continue
        hid = holdout.get("id")
        expected = EXPECTED_HOLDOUTS.get(hid)
        if expected and (holdout.get("source_claim_id"), holdout.get("status")) != expected:
            errors.append(f"{hid}: holdout source/status mismatch")
        if holdout.get("runtime_admitted") is not False:
            errors.append(f"{hid}: runtime_admitted must be false")
        if not str(holdout.get("topic", "")).strip():
            errors.append(f"{hid}: missing topic")

    # Residual blockers may not silently disappear.
    for cid in ("A09-C6", "A09-C7", "A08-C8"):
        claim = next((c for c in claims if isinstance(c, dict) and c.get("id") == cid), None)
        if claim and claim.get("status") == "verified":
            errors.append(f"{cid}: residual holdout may not be promoted by this contract")
    if not contract.get("next_probes"):
        errors.append("next_probes must name concrete open probes")
    return errors


def negative_cases(contract):
    cases = []
    c = copy.deepcopy(contract)
    next(x for x in c["claims"] if x["id"] == "A09-C6")["status"] = "verified"
    cases.append(("promote held-out UV claim", c))
    c = copy.deepcopy(contract)
    next(x for x in c["claims"] if x["id"] == "A09-C7")["status"] = "verified"
    cases.append(("promote blocked UV/blend claim", c))
    c = copy.deepcopy(contract)
    next(x for x in c["claims"] if x["id"] == "A08-C8")["status"] = "verified"
    cases.append(("promote blocked MTL/STM claim", c))
    c = copy.deepcopy(contract)
    c["dll_sha256"]["SS3DGeometryForMuk.dll"] = "0" * 64
    cases.append(("tamper DLL hash", c))
    c = copy.deepcopy(contract)
    c["runtime_admitted"] = True
    cases.append(("admit runtime without proof", c))
    c = copy.deepcopy(contract)
    c["holdouts"] = [h for h in c["holdouts"] if h["id"] != "H09-BLEND"]
    cases.append(("drop UV/blend holdout", c))
    c = copy.deepcopy(contract)
    next(x for x in c["claims"] if x["id"] == "A08-C7")["source_status"] = "verified"
    cases.append(("rewrite source status", c))
    c = copy.deepcopy(contract)
    c["unexpected"] = "extra"
    cases.append(("add unexpected top-level field", c))
    c = copy.deepcopy(contract)
    next(x for x in c["claims"] if x["id"] == "A08-C6")["evidence"] = [
        e for e in next(x for x in c["claims"] if x["id"] == "A08-C6")["evidence"] if e["va"] != "0x6300c1f0"
    ]
    cases.append(("remove HFL call-chain evidence", c))
    return cases


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="run contract audit and all false-promotion self-tests")
    parser.parse_args()
    try:
        contract = load_json(CONTRACT)
        schema = load_json(SCHEMA)
    except Exception as exc:
        print(f"{PREFIX} FAIL (load error: {exc})")
        return 1

    errors = validate(contract, schema)
    cases = negative_cases(contract) if isinstance(contract, dict) else []
    for label, mutated in cases:
        if not validate(mutated, schema):
            errors.append(f"false promotion was accepted: {label}")

    if errors:
        for error in errors:
            print(f"{PREFIX} ERROR {error}")
        print(f"{PREFIX} FAIL ({len(errors)} errors)")
        return 1
    print(f"{PREFIX} SELF-TEST {len(cases)} false promotions rejected")
    print(f"{PREFIX} PASS (A09+A08 residual; closed_or_explicit_holdout; runtime_admitted_false)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
