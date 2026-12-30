#!/usr/bin/env python3
"""Read-only validator for the P0-06 A06/A10 static lookup/CHX contracts.

PASS checks the closed schema, frozen evidence and source DLL digests, source
claim statuses, holdout retention, frozen semantic fields, and independently
recomputed rule vectors. It never executes the original client, observes a
runtime binding, or modifies any asset.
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
DEFAULT_CONTRACT = ROOT / "Docs/recon/file-lookup-chx-contracts.json"
DEFAULT_SCHEMA = ROOT / "Docs/recon/file-lookup-chx-contracts.schema.json"
GAPS = ("A06", "A10")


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


def resolve_ref(root, ref: str):
    check(isinstance(ref, str) and ref.startswith("#/"), f"unsupported schema $ref {ref!r}")
    node = root
    for token in ref[2:].split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        check(isinstance(node, dict) and token in node, f"unresolved schema $ref {ref!r}")
        node = node[token]
    return node


def validate_schema(node, schema, root, path: str = "$") -> None:
    """Validate the JSON-Schema subset used by file-lookup-chx-contracts.schema.json."""
    if not isinstance(schema, dict):
        schema_error(path, "schema node is not an object")
    if "$ref" in schema:
        validate_schema(node, resolve_ref(root, schema["$ref"]), root, path)
        return
    for meta in ("$schema", "$id", "title", "description"):
        if meta in schema:
            check(isinstance(schema[meta], str), "schema metadata is malformed")
    if "type" in schema:
        expected = schema["type"]
        if isinstance(expected, list):
            check(
                any(type_matches(node, item) for item in expected),
                f"schema {path}: wrong type",
            )
        else:
            check(type_matches(node, expected), f"schema {path}: expected {expected}")
    if "const" in schema:
        check(
            same_json(node, schema["const"]),
            f"schema {path}: expected constant {schema['const']!r}",
        )
    if "enum" in schema:
        check(
            any(same_json(node, item) for item in schema["enum"]),
            f"schema {path}: value not in enum",
        )
    if isinstance(node, dict):
        required = schema.get("required", [])
        check(isinstance(required, list), f"schema {path}: required must be an array")
        for key in required:
            check(key in node, f"schema {path}: missing required property {key!r}")
        properties = schema.get("properties", {})
        check(isinstance(properties, dict), f"schema {path}: properties must be an object")
        extra = schema.get("additionalProperties", True)
        check(isinstance(extra, (bool, dict)), f"schema {path}: invalid additionalProperties")
        if "minProperties" in schema:
            check(
                len(node) >= schema["minProperties"],
                f"schema {path}: fewer than {schema['minProperties']} properties",
            )
        if "maxProperties" in schema:
            check(
                len(node) <= schema["maxProperties"],
                f"schema {path}: more than {schema['maxProperties']} properties",
            )
        for key, value in node.items():
            if key in properties:
                validate_schema(value, properties[key], root, f"{path}.{key}")
            elif extra is False:
                schema_error(f"{path}.{key}", "unexpected property")
            elif isinstance(extra, dict):
                validate_schema(value, extra, root, f"{path}.{key}")
    if isinstance(node, list):
        items = schema.get("items")
        if items is not None:
            for index, value in enumerate(node):
                validate_schema(value, items, root, f"{path}[{index}]")
        if "minItems" in schema:
            check(
                len(node) >= schema["minItems"],
                f"schema {path}: fewer than {schema['minItems']} items",
            )
        if "maxItems" in schema:
            check(
                len(node) <= schema["maxItems"],
                f"schema {path}: more than {schema['maxItems']} items",
            )
    if isinstance(node, str):
        if "minLength" in schema:
            check(
                len(node) >= schema["minLength"],
                f"schema {path}: shorter than {schema['minLength']}",
            )
        if "pattern" in schema:
            check(
                re.search(schema["pattern"], node) is not None,
                f"schema {path}: pattern mismatch",
            )
    if (
        isinstance(node, (int, float))
        and not isinstance(node, bool)
        and "minimum" in schema
    ):
        check(node >= schema["minimum"], f"schema {path}: below minimum {schema['minimum']}")


def verify_evidence(record, root: Path, gap: str):
    label = gap
    check(isinstance(record, dict), f"{label}: evidence record must be an object")
    check(record.get("path") == f"Docs/recon/{gap.lower()}.json", f"{label}: evidence path drift")
    path = (root / record["path"]).resolve()
    check(path.is_relative_to(root.resolve()), f"{label}: evidence escapes project root")
    check(path.is_file(), f"{label}: evidence file missing: {record['path']}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    check(digest == record["sha256"], f"{label}: evidence sha256 drift")
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"{label}: cannot parse evidence {record['path']}: {exc}")


A06_CLAIM_STATUSES = {
    "A06-C1": "verified",
    "A06-C2": "verified",
    "A06-C3": "verified",
    "A06-C4": "verified",
    "A06-C5": "verified",
    "A06-C6": "verified",
    "A06-C7": "verified",
    "A06-C8": "hypothesis_only",
    "A06-C9": "hypothesis_only",
}

A06_SOURCE_TOKENS = {
    "A06-C1": ["FUN_6500aa00", "vtable+0x44", "+0x48", "*MOTION_NUM"],
    "A06-C2": ["+0x34", "0x63015b70"],
    "A06-C3": ["FUN_63009080", "0xb8", "FUN_63013750", "FUN_63013770", "FUN_630144e0", "0xffffffff"],
    "A06-C4": ["FUN_67002a10", "chartosmallascii", "lstrlenA"],
    "A06-C5": ["vtable+4", "basename"],
    "A06-C6": ["FUN_65007e80", "0xffffffff", "+0x34"],
    "A06-C7": ["File Not Found : %s", "this+0x2c", "0x134"],
    "A06-C8": ["this+0xc", "FUN_670014a0", "VBHDelete", "VBHInsert"],
    "A06-C9": ["this+0x2c", "FUN_67003580"],
}

A10_SOURCE_TOKENS = [
    "FUN_6500aa00",
    "FUN_65007e80",
    "FUN_6500f390",
    "FUN_6500ec30",
    "FUN_6500ee60",
    "0x6501a54c",
    "0x6501a57c",
    "this+0x3c",
    "this+0x7c",
    "+0x34",
    "+0x38",
    "ascending",
    "last bind per index wins",
]


def source_claim_statuses(source, gap: str) -> None:
    if gap != "A06":
        return
    claims = source.get("claims")
    check(isinstance(claims, list), "A06: source claims must be an array")
    actual = {}
    for claim in claims:
        check(isinstance(claim, dict), "A06: malformed source claim")
        cid = claim.get("id")
        status = claim.get("status")
        check(isinstance(cid, str) and cid not in actual, "A06: duplicate or missing claim id")
        actual[cid] = status
    check(actual == A06_CLAIM_STATUSES, "A06: source claim statuses drift")
    by_id = {claim["id"]: json.dumps(claim, ensure_ascii=False).lower() for claim in claims}
    for cid, tokens in A06_SOURCE_TOKENS.items():
        for token in tokens:
            check(
                token.lower() in by_id[cid],
                f"A06: source claim {cid} lacks expected evidence token {token!r}",
            )


def verify_source_dlls(item, source, gap: str) -> None:
    expected_names = {
        "A06": ["SS3DExecutiveForMuk.dll", "SS3DGeometryForMuk.dll", "SS3DFileStorage.dll"],
        "A10": ["SS3DExecutiveForMuk.dll", "SS3DGeometryForMuk.dll", "SS3DRendererForMuk.dll"],
    }[gap]
    evidence = {}
    for rec in source.get("dlls", []):
        path = Path(rec["path"])
        check(path.is_file(), f"{gap}: source DLL missing: {path}")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        check(actual == rec["sha256"].lower(), f"{gap}: source evidence DLL hash drift: {path.name}")
        evidence[path.name] = {"sha256": rec["sha256"].lower(), "actual": actual}
    contract_dlls = item["source_dlls"]
    check(
        [entry["name"] for entry in contract_dlls] == expected_names,
        f"{gap}: source DLL list/order drift",
    )
    for entry in contract_dlls:
        rec = evidence.get(entry["name"])
        check(rec is not None, f"{gap}: DLL not in evidence record: {entry['name']}")
        check(entry["sha256"] == rec["sha256"], f"{gap}: contract DLL sha drift: {entry['name']}")
        check(entry["sha256"] == rec["actual"], f"{gap}: contract DLL sha mismatch: {entry['name']}")


def verify_sources(contract, root: Path):
    sources = {}
    for gap in GAPS:
        item = contract["contracts"][gap]
        source = verify_evidence(item["evidence"], root, gap)
        check(source.get("status") == "verified", f"{gap}: source evidence status must be verified")
        if gap == "A06":
            check(source.get("task_id") == gap, "A06: evidence is not A06")
        source_claim_statuses(source, gap)
        verify_source_dlls(item, source, gap)
        if gap == "A10":
            text = json.dumps(source, ensure_ascii=False).lower()
            for token in A10_SOURCE_TOKENS:
                check(token.lower() in text, f"A10: source evidence lacks expected token {token!r}")
        sources[gap] = source
    return sources


EXPECTED_A06 = {
    "normalization": {
        "function": "FUN_67002a10",
        "dll": "SS3DFileStorage.dll",
        "rva": "0x2a10",
        "steps": ["remove_path", "ascii_lower", "preserve_extension"],
        "key": "normalized_basename",
        "extension_transformation": "preserve_original",
        "candidate_extension_fallback": False,
    },
    "openfile": {
        "function": "FUN_670017b0",
        "dll": "SS3DFileStorage.dll",
        "rva": "0x17b0",
        "vtable_slot": "0x44",
        "single_table_offset": "0x0c",
        "mode_offset": "0x2c",
        "modes": {"2": "direct_disk", "1": "table_then_disk_fallback", "other": "table_only"},
        "mode_actual_value_proven": False,
        "missing_returns": 0,
        "missing_log": "File Not Found : %s",
        "candidate_retry": False,
        "extension_retry": False,
    },
    "anm_cache": {
        "function": "FUN_63009080",
        "dll": "SS3DGeometryForMuk.dll",
        "rva": "0x9080",
        "key": "normalized_basename",
        "hit": "reuse_existing_and_call_vtable_plus_4",
        "miss_object_size_bytes": 184,
        "ctor": "FUN_63013750",
        "loader": "FUN_63013770",
        "insert": "FUN_630144e0",
        "extension_fallback": False,
    },
    "motion_registration": {
        "function": "FUN_63015b70",
        "vtable_slot": "0x34",
        "chain": ["FUN_63015b70", "FUN_63009ab0", "FUN_63009080", "FUN_630144e0"],
        "failure_return": "0xffffffff",
        "cache_miss_return": 0,
    },
    "missing_anm": {
        "cache_returns": 0,
        "register_returns": "0xffffffff",
        "executive_function": "FUN_65007e80",
        "executive_checks_return": False,
        "parse_continues": True,
        "candidate_name_fallback": False,
        "extension_fallback": False,
    },
    "file_not_found": {
        "openfile_returns": 0,
        "message": "File Not Found : %s",
        "callback_offset": "0x134",
        "candidate_retry": False,
        "extension_retry": False,
    },
    "cross_pak": {
        "claim_level": "hypothesis_only",
        "registration_function": "FUN_670014a0",
        "single_table_offset": "0x0c",
        "model": "latest_registration_overwrites_single_key",
        "registration_order_proven": False,
        "runtime_actual_winners_proven": False,
        "pak_load_order": [],
    },
    "first_slice_conditions": {
        "cross_pak_duplicate_groups": 621,
        "missing_anm_references": 57,
        "anm_resolved": "22160/22217",
        "null_anm_literal_references": 12194,
        "normalized_basename_dedup": True,
        "missing_references_excluded_or_completed": True,
        "extension_substitution": False,
        "mod_substitution_for_anm": False,
        "null_sentinel_semantics_proven": False,
        "static_conditions_only": True,
    },
}

EXPECTED_A10 = {
    "format_dispatch": {
        "function": "FUN_6500aa00",
        "cases": [
            {"extensions": ["MOD", "mod"], "route": "single_model_record"},
            {"extensions": ["CHR", "chr"], "route": "token_scan_mod_file_name_blocks"},
            {"extensions": ["CHX", "chx"], "route": "header_count_then_mod_file_name_blocks"},
        ],
        "chx_gate": {"function": "FUN_6500f390", "accept_extensions": ["CHX", "chx"], "reject_others": True},
    },
    "chx": {
        "function": "FUN_6500aa00",
        "open": "FileStorage_vtable+0x44(name,1)",
        "token_reader": "vtable+0x48",
        "header_token": "0x6501a54c",
        "count_token": "0x6501a57c",
        "iterates_count_mod_file_name_blocks": True,
        "block_parser": "FUN_65007e80",
    },
    "per_model_order": {
        "function": "FUN_65007e80",
        "model_load_vtable": "+0x10",
        "object_id_vtable": "+0x18",
        "motion_count_vtable": "+0x28",
        "material_count_vtable": "+0x2c",
        "motion_name_vtable": "+0x34",
        "material_name_vtable": "+0x38",
        "append_in_token_order": True,
        "regroup_by_category": False,
        "next_mod_file_name_terminates_block": True,
        "order": "file_token_order",
    },
    "slot_layout": {
        "array_offset": "0x3c",
        "stride_bytes": 8,
        "count_offset": "0x7c",
        "object_offset": 0,
        "model_id_offset": 4,
        "loader_argument_offset": "0x20",
        "container_function": "FUN_6500bd50",
    },
    "slot_replacement": {
        "function": "FUN_6500f390",
        "bounds_check": "index < this+0x7c",
        "chx_only": True,
        "old_teardown_order": ["+0xa4", "+0xa8", "+0x1c", "+8"],
        "overwrite": ["+0x3c", "+0x40"],
        "new_init": "+0x14",
        "recompute": "FUN_6500ec30",
        "detach": "FUN_6500ee60",
        "conflict_rule": "last_write_wins_per_slot_index",
    },
    "assembly": {
        "function": "FUN_6500ec30",
        "slot_order": "ascending_index_0_to_count_minus_1",
        "bounding_query": "+0x10 (0x18 dwords)",
        "slot_consume": "+0x14",
        "runtime_binding_executed": False,
        "runtime_output_observed": False,
    },
    "runtime_claims": False,
}

EXPECTED_HOLDOUTS = {
    "A06": {
        "A06-H1": "hypothesis_only",
        "A06-H2": "unproven",
        "A06-H3": "hypothesis_only",
        "A06-H4": "unproven",
    },
    "A10": {
        "A10-H1": "unproven",
        "A10-H2": "unproven",
        "A10-H3": "unproven",
        "A10-H4": "unproven",
    },
}


def common(item, source, gap: str) -> None:
    check(item["gap"] == gap, f"{gap}: gap field mismatch")
    check(item["claim_level"] == "static_only", f"{gap}: claim_level drift")
    check(item["source_status"] == "verified", f"{gap}: source_status drift")
    check(source.get("status") == "verified", f"{gap}: source evidence no longer verified")
    for field in ("runtime_binding_executed", "runtime_output_observed", "ue_import_behavior_proven"):
        check(item[field] is False, f"{gap}: {field} must stay false")
    holdouts = item["holdout"]
    expected = EXPECTED_HOLDOUTS[gap]
    check(isinstance(holdouts, list), f"{gap}: holdout must be an array")
    check([entry["id"] for entry in holdouts] == list(expected), f"{gap}: holdout ids/order drift")
    for entry in holdouts:
        check(entry["runtime_admitted"] is False, f"{gap}: holdout admitted a runtime claim")
        check(entry["status"] == expected[entry["id"]], f"{gap}: holdout status drift")
        check(entry["status"] != "verified", f"{gap}: holdout promoted to verified")


def normalize_name(value: str) -> str:
    base = value.replace("\\", "/").rsplit("/", 1)[-1]
    return base.translate(str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz"))


EXPECTED_VECTOR_INPUTS = {
    "A06": [
        ("A06-V1", "normalize_lookup", {"requested_path": "NPC\\Boss/Attack.ANM"}),
        ("A06-V2", "cache_hit", {"key": "attack.anm", "existing_keys": ["attack.anm", "idle.anm"], "miss_object_size_bytes": 184}),
        ("A06-V3", "missing_anm_continues", {"motion_names": ["attack.anm", "missing.anm", "idle.anm"], "missing": ["missing.anm"]}),
        ("A06-V4", "openfile_missing_table_only", {"requested_path": "NPC\\missing.anm", "table_keys": ["attack.anm"], "mode": "table_only"}),
        ("A06-V5", "cross_pak_single_key", {"table": {"a.anm": "pak1"}, "registrations": [{"key": "a.anm", "source": "pak2"}, {"key": "b.anm", "source": "pak3"}], "registration_order_model": "given_registrations"}),
        ("A06-V6", "null_literal_lookup", {"requested_path": "NULL.ANM"}),
    ],
    "A10": [
        ("A10-V1", "slot_last_write_wins", {"slot_count": 3, "binds": [{"index": 1, "object": "A"}, {"index": 1, "object": "B"}, {"index": 2, "object": "C"}]}),
        ("A10-V2", "assembly_ascending", {"slot_count": 4, "present_indices": [3, 1, 0]}),
        ("A10-V3", "chx_gate", {"extensions": ["MOD", "mod", "CHR", "chr", "CHX", "chx"]}),
        ("A10-V4", "slot_teardown_order", {"slot_index": 1, "slot_count": 3, "old_object_hooks": ["+8", "+0x1c", "+0xa4", "+0xa8"]}),
    ],
}


def compute_vector(kind: str, inputs: dict, item: dict, gap: str):
    if gap == "A06":
        if kind == "normalize_lookup":
            key = normalize_name(inputs["requested_path"])
            extension = key.rsplit(".", 1)[1] if "." in key else ""
            return {
                "key": key,
                "extension": extension,
                "candidate_names": [key],
                "candidate_extension_fallback": item["normalization"]["candidate_extension_fallback"],
            }
        if kind == "cache_hit":
            key = normalize_name(inputs["key"])
            existing = {normalize_name(value) for value in inputs["existing_keys"]}
            check(
                inputs["miss_object_size_bytes"] == item["anm_cache"]["miss_object_size_bytes"],
                "A06-V2: miss object size drifted from contract",
            )
            check(key in existing, "A06-V2: cache-hit input is actually a miss")
            return {
                "lookup": "hit",
                "reuse_object": True,
                "new_allocations": 0,
                "refcount_call": "+4",
            }
        if kind == "missing_anm_continues":
            names = [normalize_name(value) for value in inputs["motion_names"]]
            missing = {normalize_name(value) for value in inputs["missing"]}
            positions = [index for index, value in enumerate(names) if value in missing]
            check(positions, "A06-V3: no missing name in input")
            cache_returns = {}
            for value in inputs["missing"]:
                normalized = normalize_name(value)
                if normalized in names:
                    cache_returns[normalized] = item["missing_anm"]["cache_returns"]
            return {
                "cache_returns": cache_returns,
                "register_return": item["missing_anm"]["register_returns"],
                "executive_checks_return": item["missing_anm"]["executive_checks_return"],
                "parsed_names_after_missing": names[positions[0] + 1 :],
                "parse_continues": item["missing_anm"]["parse_continues"],
                "candidate_fallbacks": [] if not item["missing_anm"]["candidate_name_fallback"] else ["forbidden"],
            }
        if kind == "openfile_missing_table_only":
            check(inputs["mode"] == "table_only", "A06-V4: vector is only the table_only model")
            key = normalize_name(inputs["requested_path"])
            table = {normalize_name(value) for value in inputs["table_keys"]}
            check(key not in table, "A06-V4: requested key is present in the table")
            return {
                "lookup_key": key,
                "file_handle": 0,
                "log": f"File Not Found : {key}",
                "candidate_retries": 0,
                "extension_retries": 0,
            }
        if kind == "cross_pak_single_key":
            check(
                inputs["registration_order_model"] == "given_registrations",
                "A06-V5: registration order model must be given_registrations",
            )
            table = {normalize_name(key): value for key, value in inputs["table"].items()}
            overwritten_key = None
            for registration in inputs["registrations"]:
                current = normalize_name(registration["key"])
                if current in table and overwritten_key is None:
                    overwritten_key = current
                table[current] = registration["source"]
            check(overwritten_key is not None, "A06-V5: no duplicate registration key")
            return {
                "single_table": True,
                "key": overwritten_key,
                "winner": table[overwritten_key],
                "registration_order_proven": False,
                "actual_winners_proven": False,
            }
        if kind == "null_literal_lookup":
            key = normalize_name(inputs["requested_path"])
            return {
                "key": key,
                "literal_lookup": key == "null.anm",
                "sentinel_semantics_proven": False,
                "disk_alias": False,
            }
    if gap == "A10":
        if kind == "slot_last_write_wins":
            slots = [None] * inputs["slot_count"]
            seen = {}
            for bind in inputs["binds"]:
                index = bind["index"]
                check(0 <= index < inputs["slot_count"], "A10-V1: index out of bounds")
                slots[index] = bind["object"]
                seen[index] = seen.get(index, 0) + 1
            winner_by_index = {
                str(index): slots[index] for index, count in seen.items() if count > 1
            }
            return {
                "slots": slots,
                "winner_by_index": winner_by_index,
                "rule": item["slot_replacement"]["conflict_rule"],
            }
        if kind == "assembly_ascending":
            indices = sorted(inputs["present_indices"])
            check(all(0 <= index < inputs["slot_count"] for index in indices), "A10-V2: index out of bounds")
            return {"assembly_order": indices, "rule": "ascending_index"}
        if kind == "chx_gate":
            accepted = [
                value
                for value in inputs["extensions"]
                if value in item["format_dispatch"]["chx_gate"]["accept_extensions"]
            ]
            rejected = [value for value in inputs["extensions"] if value not in accepted]
            return {
                "accepted": accepted,
                "rejected": rejected,
                "rule": "chx_only_slot_replacement_gate",
            }
        if kind == "slot_teardown_order":
            order = list(item["slot_replacement"]["old_teardown_order"])
            check(
                set(inputs["old_object_hooks"]) == set(order),
                "A10-V4: input hooks are not the frozen teardown set",
            )
            bounds_ok = inputs["slot_index"] < inputs["slot_count"]
            return {
                "bounds_ok": bounds_ok,
                "accepted": bounds_ok,
                "teardown_order": order,
                "overwrite_after_teardown": True,
                "recompute_after_overwrite": True,
            }
    fail(f"unsupported vector kind {kind!r}")


def check_vectors(item, gap: str) -> None:
    vectors = item["rule_vectors"]
    expected_spec = EXPECTED_VECTOR_INPUTS[gap]
    check(len(vectors) == len(expected_spec), f"{gap}: vector count drift")
    for vector, (vid, kind, inputs) in zip(vectors, expected_spec):
        check(vector["id"] == vid, f"{gap}: vector id/order drift")
        check(vector["kind"] == kind, f"{vid}: vector kind drift")
        check(same_json(vector["inputs"], inputs), f"{vid}: vector inputs drift")
        computed = compute_vector(kind, inputs, item, gap)
        check(same_json(vector["expected"], computed), f"{vid}: vector expected values drift")


def validate_a06(item, source) -> None:
    common(item, source, "A06")
    for field, expected in EXPECTED_A06.items():
        check(same_json(item[field], expected), f"A06: {field} drift")
    check_vectors(item, "A06")


def validate_a10(item, source) -> None:
    common(item, source, "A10")
    for field, expected in EXPECTED_A10.items():
        check(same_json(item[field], expected), f"A10: {field} drift")
    check_vectors(item, "A10")


VALIDATORS = {"A06": validate_a06, "A10": validate_a10}


def validate_semantics(contract: dict, sources: dict, only=None) -> None:
    gaps = (only,) if only else GAPS
    for gap in gaps:
        VALIDATORS[gap](contract["contracts"][gap], sources[gap])


def negative_checks(contract: dict, schema: dict, sources: dict) -> int:
    cases = [
        ("phase drift", lambda c: c.__setitem__("phase", "P0-05")),
        ("A06 runtime binding promoted", lambda c: c["contracts"]["A06"].__setitem__("runtime_binding_executed", True)),
        ("A06 UE import promoted", lambda c: c["contracts"]["A06"].__setitem__("ue_import_behavior_proven", True)),
        ("A06 normalization drops remove_path", lambda c: c["contracts"]["A06"]["normalization"].__setitem__("steps", ["ascii_lower", "preserve_extension"])),
        ("A06 normalization adds extension fallback", lambda c: c["contracts"]["A06"]["normalization"].__setitem__("candidate_extension_fallback", True)),
        ("A06 missing ANM adds candidate fallback", lambda c: c["contracts"]["A06"]["missing_anm"].__setitem__("candidate_name_fallback", True)),
        ("A06 missing ANM aborts parse", lambda c: c["contracts"]["A06"]["missing_anm"].__setitem__("parse_continues", False)),
        ("A06 cross-PAK actual winner promoted", lambda c: c["contracts"]["A06"]["cross_pak"].__setitem__("runtime_actual_winners_proven", True)),
        ("A06 first-slice duplicate count tampered", lambda c: c["contracts"]["A06"]["first_slice_conditions"].__setitem__("cross_pak_duplicate_groups", 622)),
        ("A06 holdout promoted to verified", lambda c: c["contracts"]["A06"]["holdout"][0].__setitem__("status", "verified")),
        ("A10 MOD routed as CHX", lambda c: c["contracts"]["A10"]["format_dispatch"]["cases"][0].__setitem__("route", "header_count_then_mod_file_name_blocks")),
        ("A10 per-model order regrouped by category", lambda c: c["contracts"]["A10"]["per_model_order"].__setitem__("regroup_by_category", True)),
        ("A10 slot conflict changed to first-wins", lambda c: c["contracts"]["A10"]["slot_replacement"].__setitem__("conflict_rule", "first_write_wins_per_slot_index")),
        ("A10 assembly order descending", lambda c: c["contracts"]["A10"]["assembly"].__setitem__("slot_order", "descending_index_count_minus_1_to_0")),
        ("A10 teardown order tampered", lambda c: c["contracts"]["A10"]["slot_replacement"].__setitem__("old_teardown_order", ["+0xa4", "+0x1c", "+0xa8", "+8"])),
        ("A10 CHX gate removed", lambda c: c["contracts"]["A10"]["format_dispatch"]["chx_gate"].__setitem__("reject_others", False)),
        ("A10 runtime claims promoted", lambda c: c["contracts"]["A10"].__setitem__("runtime_claims", True)),
        ("A10 holdout promoted to verified", lambda c: c["contracts"]["A10"]["holdout"][0].__setitem__("status", "verified")),
    ]
    check(len(cases) == 18, "negative case count must be 18")
    for label, mutate in cases:
        candidate = copy.deepcopy(contract)
        mutate(candidate)
        try:
            validate_schema(candidate, schema, schema)
            validate_semantics(candidate, sources)
        except ContractError:
            continue
        fail(f"negative case accepted: {label}")
    return len(cases)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--gap", choices=GAPS)
    group.add_argument("--all", action="store_true")
    parser.add_argument("--contract", type=Path, default=DEFAULT_CONTRACT)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        contract = load_json(args.contract)
        schema = load_json(args.schema)
        validate_schema(contract, schema, schema)
        check(contract["schema_version"] == 1, "schema_version drift")
        check(contract["scope"] == "original_client_consumer_contracts", "scope drift")
        check(contract["phase"] == "P0-06", "phase drift")
        check(set(contract["contracts"]) == set(GAPS), "contract gap set drift")
        sources = verify_sources(contract, ROOT)
        if args.gap:
            validate_semantics(contract, sources, args.gap)
            if args.gap == "A06":
                print("FILE_LOOKUP_CHX_CONTRACT: PASS A06 (static_only; normalized_basename_lookup_no_extension_fallback; missing_anm_nonfatal)")
            else:
                print("FILE_LOOKUP_CHX_CONTRACT: PASS A10 (static_only; slot_last_write_wins_ascending_assembly; holdouts_kept)")
        else:
            validate_semantics(contract, sources)
            rejected = negative_checks(contract, schema, sources)
            print(f"FILE_LOOKUP_CHX_CONTRACT: SELF-TEST {rejected} false promotions rejected")
            print("FILE_LOOKUP_CHX_CONTRACT: PASS (2 contracts; false-promotion negatives rejected)")
        return 0
    except ContractError as exc:
        print(f"FILE_LOOKUP_CHX_CONTRACT: FAIL {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
