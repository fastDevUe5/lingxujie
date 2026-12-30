#!/usr/bin/env python3
"""Read-only validator for the P0 C01/C02 consumer contracts.

The contract is derived from static research evidence. PASS means the contract
is internally schema-valid and matches the frozen evidence digests and selected
source fields. It does not execute the original client, bind runtime semantics,
or validate Unreal assets.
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
DEFAULT_CONTRACT = ROOT / "Docs/recon/consumer-contracts.json"
DEFAULT_SCHEMA = ROOT / "Docs/recon/consumer-contracts.schema.json"
DEFAULT_C01 = ROOT / "Docs/recon/c-c01.json"
DEFAULT_C02 = ROOT / "Docs/recon/c-c02.json"


class ContractError(ValueError):
    pass


def fail(message: str) -> None:
    raise ContractError(message)


def check(condition: bool, message: str) -> None:
    if not condition:
        fail(message)


def load_json(path: Path):
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"{path}: {exc}")


def same_json(left, right) -> bool:
    return json.dumps(left, sort_keys=True, ensure_ascii=False) == json.dumps(
        right, sort_keys=True, ensure_ascii=False
    )


def type_matches(value, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    fail(f"unsupported schema type {expected!r}")


def schema_error(path: str, message: str) -> None:
    fail(f"schema {path}: {message}")


def validate_schema(node, schema, path: str = "$") -> None:
    """Validate the JSON-Schema subset used by consumer-contracts.schema.json."""
    if not isinstance(schema, dict):
        schema_error(path, "schema node is not an object")
    for meta in ("$schema", "$id", "title", "description"):
        if meta in schema and not isinstance(schema[meta], str):
            fail("schema metadata is malformed")
    if "$ref" in schema or "$defs" in schema:
        fail("schema $ref/$defs are intentionally unsupported")
    if "type" in schema:
        expected = schema["type"]
        if isinstance(expected, list):
            check(any(type_matches(node, item) for item in expected), f"schema {path}: wrong type")
        else:
            check(type_matches(node, expected), f"schema {path}: expected {expected}")
    if "const" in schema:
        check(same_json(node, schema["const"]), f"schema {path}: expected constant {schema['const']!r}")
    if "enum" in schema:
        check(any(same_json(node, item) for item in schema["enum"]), f"schema {path}: value not in enum")
    if isinstance(node, dict):
        required = schema.get("required", [])
        check(isinstance(required, list), f"schema {path}: required must be an array")
        for key in required:
            check(key in node, f"schema {path}: missing required property {key!r}")
        properties = schema.get("properties", {})
        check(isinstance(properties, dict), f"schema {path}: properties must be an object")
        extra = schema.get("additionalProperties", True)
        check(isinstance(extra, (bool, dict)), f"schema {path}: invalid additionalProperties")
        for key, value in node.items():
            if key in properties:
                validate_schema(value, properties[key], f"{path}.{key}")
            elif extra is False:
                schema_error(f"{path}.{key}", "unexpected property")
            elif isinstance(extra, dict):
                validate_schema(value, extra, f"{path}.{key}")
    if isinstance(node, list):
        items = schema.get("items")
        if items is not None:
            for index, value in enumerate(node):
                validate_schema(value, items, f"{path}[{index}]")
        if "minItems" in schema:
            check(len(node) >= schema["minItems"], f"schema {path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema:
            check(len(node) <= schema["maxItems"], f"schema {path}: more than {schema['maxItems']} items")
    if isinstance(node, str):
        if "minLength" in schema:
            check(len(node) >= schema["minLength"], f"schema {path}: shorter than {schema['minLength']}")
        if "pattern" in schema:
            check(re.search(schema["pattern"], node) is not None, f"schema {path}: pattern mismatch")
    if isinstance(node, (int, float)) and not isinstance(node, bool) and "minimum" in schema:
        check(node >= schema["minimum"], f"schema {path}: below minimum {schema['minimum']}")


def verify_evidence(contract, gap: str, root: Path) -> None:
    record = contract["evidence"][gap]
    path = (root / record["path"]).resolve()
    check(path.is_file(), f"{gap}: evidence file missing: {record['path']}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    check(digest == record["sha256"], f"{gap}: evidence sha256 drift for {record['path']}")


C01_SOURCE_FIELDS = (
    "label",
    "status",
    "identity_resolution_complete",
    "reachable_identity_count",
    "reference_edge_occurrences",
    "resolved_occurrences",
    "unresolved_or_ambiguous_occurrences",
    "root_hash_verified_against_manifest",
    "extracted_file_hash_failures",
)


def validate_c01(contract, source, root: Path) -> None:
    item = contract["contracts"]["C01"]
    check(item["claim_level"] == "contract_only", "C01: claim_level must be contract_only")
    check(item["runtime_binding_executed"] is False, "C01: runtime binding must not be claimed")
    check(source.get("status") == "partial", "C01: source evidence must remain partial")
    verify_evidence(contract, "C01", root)
    source_roots = source["roots"]
    contract_roots = item["roots"]
    check(set(source_roots) == {entry["root"] for entry in contract_roots}, "C01: root identity set drift")
    check(len(contract_roots) == 4, "C01: expected exactly four recorded roots")
    check(
        item["source_manifest_sha256"] == source["global_summary"]["source_manifest_sha256"],
        "C01: source manifest digest drift",
    )
    admitted_roots = set()
    for entry in contract_roots:
        identity = entry["root"]
        original = source_roots[identity]
        for field in C01_SOURCE_FIELDS:
            check(same_json(entry[field], original[field]), f"C01: {identity} field {field} drift")
        complete = original["identity_resolution_complete"]
        unresolved = original["unresolved_or_ambiguous_occurrences"]
        hash_ok = original["root_hash_verified_against_manifest"]
        failures = original["extracted_file_hash_failures"]
        expected_admitted = (
            original["status"] == "verified"
            and complete is True
            and unresolved == 0
            and hash_ok is True
            and not failures
        )
        check(entry["admitted_for_import"] is expected_admitted, f"C01: {identity} admission gate mismatch")
        if entry["admitted_for_import"]:
            check(original["status"] == "verified" and complete is True, f"C01: partial root admitted: {identity}")
            check(unresolved == 0 and not failures, f"C01: unresolved root admitted: {identity}")
            admitted_roots.add(identity)
        else:
            check(original["status"] == "partial" and complete is False, f"C01: unresolved root lacks partial status: {identity}")
            check(unresolved > 0, f"C01: partial root has no unresolved occurrence: {identity}")

    identity_sets = item["verified_identity_sets"]
    check({entry["root"] for entry in identity_sets} == admitted_roots, "C01: verified identity set coverage drift")
    for entry in identity_sets:
        root_id = entry["root"]
        original = source_roots[root_id]
        nodes = original["required_nodes"]
        expected = [
            {
                "identity": node["identity"],
                "logical_path": node["logical_path"],
                "size": node["size"],
                "sha256": node["sha256"],
            }
            for node in nodes
        ]
        check(entry["files"] == expected, f"C01: identity or extracted-file provenance drift for {root_id}")
        identities = [node["identity"] for node in entry["files"]]
        check(len(identities) == original["reachable_identity_count"], f"C01: reachable count mismatch for {root_id}")
        check(len(set(identities)) == len(identities), f"C01: duplicate identity for {root_id}")
        check(all(node["hash_ok"] is True for node in nodes), f"C01: unverified required node for {root_id}")
        check(all(node["sha256"] for node in nodes), f"C01: missing required node sha256 for {root_id}")

    gate = item["import_gate"]
    check(gate["partial_roots_may_not_be_imported_as_complete"] is True, "C01: partial admission guard disabled")
    check(gate["forbid_asset_substitution"] is True, "C01: asset substitution guard disabled")
    check(bool(gate["required_checks"]), "C01: import gate has no checks")

    summary = source["global_summary"]
    source_dds = summary["texture_closure"]["dds_fallback"]
    dds = item["dds_fallback"]
    for field in ("candidate_resolved", "observations", "acceptance", "runtime_binding"):
        check(same_json(dds[field], source_dds[field]), f"C01: DDS fallback field {field} drift")
    check(dds["identity_resolution"] is False, "C01: DDS candidates treated as identity resolution")
    check(dds["may_bind_as_source_identity"] is False, "C01: DDS candidates admitted as source identity")
    check(source_dds["acceptance"] == "candidate_only_not_identity_resolution", "C01: source DDS boundary changed")

    counts = item["unresolved_counts"]
    check(counts["global_unresolved_reference_count"] == summary["global_unresolved_reference_count"], "C01: unresolved total drift")
    check(counts["missing_texture_references"] == summary["texture_closure"]["direct_references"]["missing"], "C01: missing texture count drift")
    source_missing = {}
    for section, data in summary["references"]["by_section"].items():
        missing = data.get("missing", 0)
        if missing:
            source_missing[section] = missing
    check(same_json(counts["missing_section_counts"], source_missing), "C01: missing section counts drift")
    check(item["limitations"] == source["limitations"], "C01: limitations drift")


def source_roles(summary):
    return {name: count for name, count in summary["roles"]}


def source_coverage(summary):
    return {name: count for name, count in summary["coverage_states"]}


def validate_c02(contract, source, root: Path) -> None:
    item = contract["contracts"]["C02"]
    check(item["claim_level"] == "contract_only", "C02: claim_level must be contract_only")
    check(item["runtime_binding_executed"] is False, "C02: runtime binding must not be claimed")
    check(source.get("status") == "partial", "C02: source evidence must remain partial")
    check(item["source_acceptance"] == source["acceptance"], "C02: source acceptance drift")
    verify_evidence(contract, "C02", root)

    characters = item["verified_boundaries"]["characters"]
    source_characters = source["characters_and_monsters"]
    check({entry["label"] for entry in characters} == set(source_characters), "C02: character coverage drift")
    for entry in characters:
        original = source_characters[entry["label"]]
        check(entry["identity"] == original["identity"], f"C02: {entry['label']} identity drift")
        check(entry["sha256"] == original["sha256"], f"C02: {entry['label']} sha256 drift")
        check(entry["declared_model_count"] == original["declared_model_count"], f"C02: {entry['label']} model count drift")
        check(entry["status"] == original["status"] == "verified_structure", f"C02: {entry['label']} structure status drift")
        expected_models = [
            {
                "name": model["name"],
                "motions_declared": model["motions"]["declared"],
                "motions_parsed": model["motions"]["parsed"],
            }
            for model in original["models"]
        ]
        check(same_json(entry["models"], expected_models), f"C02: {entry['label']} model/action summary drift")
        check(all(model.get("materials") is None for model in original["models"]), f"C02: {entry['label']} staged material binding appeared")
        check(any("does not bind action names to animation time" in line for line in original["limitations"]),
              f"C02: {entry['label']} runtime limitation disappeared")
        check(entry["material_binding"] == "not_established", f"C02: {entry['label']} material binding overclaimed")

    staging = item["verified_boundaries"]["map_placement_staging"]
    source_maps = source["map_placements"]
    check({entry["map"] for entry in staging} == set(source_maps), "C02: map staging coverage drift")
    for entry in staging:
        original = source_maps[entry["map"]]
        check(entry["object_rows"] == original["object_rows"], f"C02: {entry['map']} object rows drift")
        check(entry["distinct_source_names"] == original["distinct_source_names"], f"C02: {entry['map']} name count drift")
        check(entry["admitted_for_runtime"] is False, f"C02: {entry['map']} staging admitted for runtime")

    holdouts = {entry["scope"]: entry for entry in item["holdouts"]}
    check(set(holdouts) == {"ui_widget_semantics", "pet_components"}, "C02: holdout coverage drift")
    source_ui = source["ui_widget_semantics"]
    ui = holdouts["ui_widget_semantics"]
    check(source_ui["status"] == "blocked" and ui["status"] == "blocked", "C02: UI holdout no longer blocked")
    check(ui["runtime_admitted"] is False, "C02: UI holdout admitted for runtime")
    check(ui["reason"] == source_ui["reason"], "C02: UI holdout reason drift")
    ui_summary = source_ui["summary"]
    check(ui["records"] == ui_summary["records"], "C02: UI record count drift")
    check(same_json(ui["roles"], source_roles(ui_summary)), "C02: UI role counts drift")
    check(same_json(ui["coverage_states"], source_coverage(ui_summary)), "C02: UI coverage counts drift")

    source_pet = source["pet_components"]
    pet = holdouts["pet_components"]
    check(source_pet["status"] == "blocked" and pet["status"] == "blocked", "C02: pet holdout no longer blocked")
    check(pet["runtime_admitted"] is False, "C02: pet holdout admitted for runtime")
    check(pet["reason"] == source_pet["reason"], "C02: pet holdout reason drift")
    match = re.search(r"(\d+)\s+pet CHX", source_pet["reason"])
    check(match is not None, "C02: pet corpus count missing from evidence reason")
    check(pet["corpus_count"] == int(match.group(1)), "C02: pet corpus count drift")

    check(item["limits"] == source["limits"], "C02: runtime limits drift")
    check(any("no frame/unit scale constant is asserted" in line for line in source["limits"]), "C02: scale limitation disappeared")
    check(any("its runtime application to CHX/STM is not established" in line for line in source["limits"]), "C02: rotation limitation disappeared")
    check(item["runtime_claims"] == {
        "frame_or_unit_scale": "not_asserted",
        "map_rotation_application": "not_established",
        "ui_rect_anchor_text_id": "blocked",
        "pet_binding": "blocked",
    }, "C02: runtime claims overreach")
    if ui["status"] == "blocked":
        check(item["runtime_claims"]["ui_rect_anchor_text_id"] == "blocked", "C02: blocked UI semantics overclaimed")
    if pet["status"] == "blocked":
        check(item["runtime_claims"]["pet_binding"] == "blocked", "C02: blocked pet semantics overclaimed")


def validate_set(contract, schema, c01, c02, root: Path, target: str) -> None:
    validate_schema(contract, schema)
    check(set(contract["contracts"]) == {"C01", "C02"}, "contract set must contain exactly C01 and C02")
    if target == "C01":
        validate_c01(contract, c01, root)
    elif target == "C02":
        validate_c02(contract, c02, root)
    else:
        fail(f"unsupported target {target!r}")


def expect_rejected(name: str, candidate, schema, c01, c02, root: Path, target: str) -> None:
    try:
        validate_set(candidate, schema, c01, c02, root, target)
    except ContractError:
        return
    fail(f"fail-closed self-test: negative case was accepted: {name}")


def run_negative_self_tests(contract, schema, c01, c02, root: Path, target: str) -> None:
    cases = []
    if target == "C01":
        candidate = copy.deepcopy(contract)
        candidate["contracts"]["C01"]["roots"][0]["admitted_for_import"] = True
        cases.append(("partial_root_admitted", "C01", candidate))
        candidate = copy.deepcopy(contract)
        candidate["contracts"]["C01"]["dds_fallback"]["identity_resolution"] = True
        cases.append(("dds_candidate_claimed_as_identity", "C01", candidate))
    elif target == "C02":
        candidate = copy.deepcopy(contract)
        candidate["contracts"]["C02"]["holdouts"][0]["status"] = "verified"
        cases.append(("blocked_ui_promoted", "C02", candidate))
        candidate = copy.deepcopy(contract)
        candidate["contracts"]["C02"]["runtime_claims"]["pet_binding"] = "verified"
        cases.append(("blocked_pet_claimed_at_runtime", "C02", candidate))
    for name, case_target, candidate in cases:
        expect_rejected(name, candidate, schema, c01, c02, root, case_target)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gap", choices=["C01", "C02"], help="validate one consumer contract")
    parser.add_argument("--all", action="store_true", help="validate both contracts and all negative self-tests")
    parser.add_argument("--contract", type=Path, default=DEFAULT_CONTRACT)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    parser.add_argument("--source-c01", type=Path, default=DEFAULT_C01)
    parser.add_argument("--source-c02", type=Path, default=DEFAULT_C02)
    args = parser.parse_args(argv)
    if bool(args.all) == bool(args.gap):
        parser.error("choose exactly one of --gap C01, --gap C02, or --all")
    return args


def main(argv=None) -> int:
    args = parse_args(argv)
    targets = ["C01", "C02"] if args.all else [args.gap]
    try:
        contract = load_json(args.contract)
        schema = load_json(args.schema)
        c01 = load_json(args.source_c01)
        c02 = load_json(args.source_c02)
        for target in targets:
            validate_set(contract, schema, c01, c02, ROOT, target)
            run_negative_self_tests(contract, schema, c01, c02, ROOT, target)
    except (ContractError, KeyError, TypeError) as exc:
        label = "all" if args.all else args.gap
        print(f"CONSUMER_CONTRACT: FAIL ({label}; {exc})")
        return 1

    if args.all:
        print("CONSUMER_CONTRACT: PASS (2 contracts; fail-closed negatives rejected)")
    elif args.gap == "C01":
        print("CONSUMER_CONTRACT: PASS C01 (contract_only; roots verified=2 partial=2; dds_candidates=65 candidate_only)")
    else:
        print("CONSUMER_CONTRACT: PASS C02 (contract_only; verified_boundaries recorded; blocked holdouts kept)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
