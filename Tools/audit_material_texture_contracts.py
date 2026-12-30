#!/usr/bin/env python3
"""Read-only validator for the P0 A01/A07/A08 static contracts.

PASS verifies the closed schema, frozen evidence digests, source claim statuses,
holdout retention, selected source facts, and (for --all) fail-closed negatives.
It does not execute the original client, observe GPU state, bind runtime
semantics, promote unresolved call paths, or modify any asset.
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
DEFAULT_CONTRACT = ROOT / "Docs/recon/material-texture-contracts.json"
DEFAULT_SCHEMA = ROOT / "Docs/recon/material-texture-contracts.schema.json"
GAPS = ("A01", "A07", "A08")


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
    """Validate the JSON-Schema subset used by material-texture-contracts.schema.json."""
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


def verify_evidence(record, root: Path, label: str):
    check(isinstance(record, dict), f"{label}: evidence record must be an object")
    path = (root / record["path"]).resolve()
    check(
        path.is_relative_to(root.resolve()),
        f"{label}: evidence path escapes the project root",
    )
    check(path.is_file(), f"{label}: evidence file missing: {record['path']}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    check(digest == record["sha256"], f"{label}: evidence sha256 drift for {record['path']}")
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"{label}: cannot parse evidence {record['path']}: {exc}")


def claim_statuses(source, label: str) -> dict:
    claims = source.get("claims")
    check(isinstance(claims, list), f"{label}: source claims must be an array")
    statuses = {}
    for claim in claims:
        check(isinstance(claim, dict), f"{label}: malformed source claim")
        cid = claim.get("id")
        status = claim.get("status")
        check(isinstance(cid, str) and cid not in statuses, f"{label}: duplicate or missing claim id")
        check(isinstance(status, str), f"{label}: {cid} has no status")
        statuses[cid] = status
    return statuses


def source_tokens(source, label: str, tokens_by_claim: dict) -> None:
    by_id = {claim["id"]: json.dumps(claim, ensure_ascii=False).lower() for claim in source["claims"]}
    for cid, tokens in tokens_by_claim.items():
        check(cid in by_id, f"{label}: source claim {cid} missing")
        for token in tokens:
            check(
                token.lower() in by_id[cid],
                f"{label}: source claim {cid} lacks expected evidence token {token!r}",
            )


def check_holdouts(item, source, expected: dict, label: str) -> None:
    source_statuses = claim_statuses(source, label)
    actual = item["holdouts"]
    check(
        [entry["id"] for entry in actual] == list(expected),
        f"{label}: holdout ids/order changed",
    )
    for entry in actual:
        hid = entry["id"]
        check(entry["runtime_admitted"] is False, f"{label}: {hid} admitted runtime claim")
        check(entry["status"] == expected[hid], f"{label}: {hid} status drift")
        cid = entry["source_claim_id"]
        if cid is not None:
            check(cid in source_statuses, f"{label}: {hid} references unknown claim {cid}")
            check(
                entry["status"] == source_statuses[cid],
                f"{label}: {hid} status does not match source claim {cid}",
            )
            check(entry["status"] != "verified", f"{label}: {hid} promoted source holdout")


def check_runtime_claims(item, expected_keys: tuple, label: str) -> None:
    check(item["claim_level"] == "static_only", f"{label}: claim_level must be static_only")
    check(item["runtime_binding_executed"] is False, f"{label}: runtime binding asserted")
    claims = item["runtime_claims"]
    check(set(claims) == set(expected_keys), f"{label}: runtime_claim keys drift")
    for key in expected_keys:
        check(claims[key] is False, f"{label}: runtime claim {key} must remain false")


def common(item, source, expected_claim_statuses: dict, expected_holdouts: dict, label: str) -> None:
    check(item["claim_level"] == "static_only", f"{label}: claim_level is not static_only")
    check(item["runtime_binding_executed"] is False, f"{label}: runtime_binding_executed must be false")
    check(item["source_status"] == source.get("status"), f"{label}: source status drift")
    check(
        same_json(item["claim_statuses"], expected_claim_statuses),
        f"{label}: frozen claim statuses drift",
    )
    actual = claim_statuses(source, label)
    check(actual == expected_claim_statuses, f"{label}: source evidence claim statuses drift")
    check_holdouts(item, source, expected_holdouts, label)


def validate_a01(item, source, _aux) -> None:
    label = "A01"
    expected_claim_statuses = {
        "A01-C1": "verified",
        "A01-C2": "verified",
        "A01-C3": "verified",
        "A01-C4": "verified",
        "A01-C5": "verified",
        "A01-C6": "verified",
        "A01-C7": "verified",
        "A01-C8": "hypothesis_only",
        "A01-C9": "hypothesis_only",
        "A01-C10": "verified",
    }
    common(
        item,
        source,
        expected_claim_statuses,
        {"A01-H1": "hypothesis_only", "A01-H2": "hypothesis_only", "A01-H3": "unproven"},
        label,
    )
    check(item["evidence"]["path"] == "Docs/recon/a01.json", "A01: evidence path drift")
    check(source.get("task_id") == "A01", "A01: evidence is not A01")

    expected_record = {
        "marker": "0x00F00000",
        "block_size": 1444,
        "name_slot_count": 10,
        "name_slot_size": 128,
        "geometry_retained_slots": [1, 9, 8],
        "geometry_retained_slot_object_offsets": {"1": "0x24", "9": "0xa4", "8": "0x124"},
        "renderer_material_key_length": 416,
        "renderer_key_slot_offsets": {
            "1": "key+0x1c",
            "9": "key+0x9c",
            "8": "key+0x11c",
        },
        "material_name_offset": "0x51c",
        "index_offset": "0x59c",
        "flag_offset": "0x5a0",
        "face_group_material_id_source": "material index field",
    }
    check(same_json(item["material_record"], expected_record), "A01: material_record drift")
    expected_mod_flags = {
        "0x1": {"blend_word": "0x2000000", "draw_effect": "base branch only"},
        "0x2": {"blend_word": "0x4000000", "draw_effect": "ONE / ONE"},
        "0x4": {"blend_word": "0x8000000", "draw_effect": "SRCALPHA / ONE"},
        "0x100": {"draw_effect": "double-sided (CULLMODE=1, restored to 3 after draw)"},
        "0x10000000": {"effect": "emissive bit in renderer material copy"},
    }
    check(same_json(item["mod_flag_rules"], expected_mod_flags), "A01: MOD flag rules drift")
    check(
        same_json(
            item["texture_flag_rules"],
            {
                "0x10000000": {
                    "effect": "material blend word gets bit 0x10000000",
                    "draw_states": {
                        "ALPHABLEND": 1,
                        "SRCBLEND": 5,
                        "DESTBLEND": 6,
                        "ALPHATESTENABLE": 1,
                    },
                }
            },
        ),
        "A01: texture flag rules drift",
    )
    expected_stages = {
        "0": {
            "texture_coord_index": 0,
            "color_op": 4,
            "color_arg1": 2,
            "color_arg2": 0,
            "alpha_op": 2,
            "alpha_arg1": 2,
            "alpha_arg2": 1,
        },
        "1": {
            "texture_coord_index": 1,
            "color_op": 5,
            "color_arg1": 2,
            "color_arg2": 1,
            "alpha_op": 2,
            "alpha_arg1": 2,
            "alpha_arg2": 1,
        },
    }
    check(item["stage_device_init"]["stage_count"] == 2, "A01: stage count drift")
    check(same_json(item["stage_device_init"]["stages"], expected_stages), "A01: stage state drift")

    src_sample = source["reference_closed_sample"]
    contract_sample = item["reference_sample"]
    check(
        contract_sample["source_mod"] == src_sample["mod"].replace("\\", "/").rsplit("/", 1)[-1],
        "A01: reference sample mod drift",
    )
    src_mats = {material["index"]: material for material in src_sample["materials"]}
    check(len(src_mats) == 2, "A01: expected two source sample materials")
    check(
        [material["index"] for material in contract_sample["materials"]] == [1, 0],
        "A01: sample material index/order drift",
    )
    dds_present = True
    for material in contract_sample["materials"]:
        original = src_mats[material["index"]]
        check(material["name"] == original["name"], "A01: sample material name drift")
        check(material["flag"] == original["flag"], "A01: sample material flag drift")
        populated = {str(slot): name for slot, name in original["slots"].items() if name}
        check(
            same_json(material["populated_texture_slots"], populated),
            "A01: sample populated slot map drift",
        )
        textures = original.get("texture_files", {})
        has_dds = any(
            name.lower().endswith(".dds") and info.get("present") is True
            for name, info in textures.items()
        )
        dds_present = dds_present and has_dds
    check(
        contract_sample["dds_sidecars_present"] is dds_present,
        "A01: DDS sidecar presence drift",
    )

    source_tokens(
        source,
        label,
        {
            "A01-C1": ["0x5a4", "10 x 128-byte", "0x51c", "0x59c", "0x5a0"],
            "A01-C2": ["slots 1, 9, 8"],
            "A01-C3": ["0x1a0", "key+0x1c", "+0x9c", "+0x11c", "0x19c"],
            "A01-C4": ["0x100", "CULLMODE"],
            "A01-C5": ["0x2000000", "0x4000000", "0x8000000"],
            "A01-C6": ["emissive 1.0"],
            "A01-C7": ["ALPHABLEND(0x1b)=1", "ALPHATESTENABLE(0xf)=1"],
            "A01-C10": ["material 'index'"],
        },
    )
    check_runtime_claims(
        item,
        (
            "material_binding_executed",
            "runtime_pixel_output_observed",
            "vtable_member_names_cross_checked",
            "descriptor_to_stage_mapping_proven",
            "setmaterial_or_executive_override_proven",
        ),
        label,
    )


def validate_a07(item, source, _aux) -> None:
    label = "A07"
    expected_claim_statuses = {
        "A07-C1": "verified",
        "A07-C2": "verified",
        "A07-C3": "verified",
        "A07-C4": "verified",
        "A07-C5": "verified",
        "A07-C6": "verified",
        "A07-C7": "hypothesis_only",
        "A07-C8": "verified",
        "A07-C9": "verified",
        "A07-C10": "verified",
        "A07-C11": "hypothesis_only",
        "A07-C12": "hypothesis_only",
    }
    common(
        item,
        source,
        expected_claim_statuses,
        {
            "A07-H1": "hypothesis_only",
            "A07-H2": "hypothesis_only",
            "A07-H3": "hypothesis_only",
            "A07-H4": "unproven",
            "A07-H5": "unproven",
            "A07-H6": "untested",
            "A07-H7": "unproven",
            "A07-H8": "unproven",
            "A07-H9": "unproven",
        },
        label,
    )
    check(item["evidence"]["path"] == "Docs/recon/a07.json", "A07: evidence path drift")
    check(source.get("task_id") == "A07", "A07: evidence is not A07")

    source_tokens(
        source,
        label,
        {
            "A07-C1": ["DDS sidecar", ".tga/.TGA", ".tif/.TIF", "unknown extension"],
            "A07-C2": ["18-byte header", "w*h*3", "R5G6B5", "no 32-bit/RLE/palette/alpha path"],
            "A07-C3": ["0x152", "photometric 2"],
            "A07-C4": ["16-bit with 4-bit alpha nibble", "32-bit dword copy", "rows flipped"],
            "A07-C5": ["DXT1-DXT5", "no CPU alpha"],
            "A07-C6": ["0x10000000", "ALPHATESTENABLE=1", "SRCBLEND=5, DESTBLEND=6"],
            "A07-C8": ["No colour-key"],
            "A07-C9": ["No sRGB/linear conversion"],
            "A07-C10": [
                "stage0 TSS 0x10,0x11,0x12 = 2,2,2",
                "stage1 0xd,0xe = 3,3",
                "TEXCOORDINDEX",
            ],
        },
    )
    check_runtime_claims(
        item,
        (
            "runtime_state_observed",
            "final_tga_tif_upload_format_proven",
            "tga_dds_zero_flag_alpha_test_consequence_proven",
            "dds_header_beyond_fourcc_proven",
            "alpha_reference_in_3d_proven",
            "unsupported_tga_variants_runtime_tested",
            "hardware_display_gamma_proven",
        ),
        label,
    )


def validate_a08(item, source, aux) -> None:
    label = "A08"
    expected_claim_statuses = {
        "A08-C1": "verified",
        "A08-C2": "verified",
        "A08-C3": "verified",
        "A08-C4": "verified",
        "A08-C5": "verified",
        "A08-C6": "hypothesis_only",
        "A08-C7": "hypothesis_only",
        "A08-C8": "blocked",
    }
    common(
        item,
        source,
        expected_claim_statuses,
        {
            "A08-H1": "hypothesis_only",
            "A08-H2": "hypothesis_only",
            "A08-H3": "blocked",
            "A08-H4": "unproven",
        },
        label,
    )
    check(item["evidence"]["path"] == "Docs/recon/a08.json", "A08: evidence path drift")
    check(source.get("task_id") == "A08", "A08: evidence is not A08")

    support = item["supporting_evidence"]
    check(len(support) == 1 and support[0]["path"] == "Docs/recon/c-c01.json", "A08: support path drift")
    check(isinstance(aux, dict) and "global_summary" in aux, "A08: supporting C01 evidence not loaded")
    texture_closure = aux["global_summary"]["texture_closure"]
    closure = item["candidate_only"]["c01_texture_closure"]
    check(
        texture_closure["direct_references"]["missing"] == closure["direct_missing"],
        "A08: C01 direct missing count drift",
    )
    check(
        texture_closure["by_extension"][".tga"]["missing"] == closure["tga_missing"],
        "A08: C01 TGA missing count drift",
    )
    dds = texture_closure["dds_fallback"]
    check(dds["candidate_resolved"] == closure["dds_candidate_resolved"], "A08: C01 DDS candidate count drift")
    check(dds["acceptance"] == closure["dds_candidate_acceptance"], "A08: C01 DDS acceptance drift")
    check(dds["runtime_binding"] == closure["runtime_binding"], "A08: C01 runtime binding drift")
    check(dds["acceptance"] == "candidate_only_not_identity_resolution", "A08: DDS candidates promoted")
    check(dds["runtime_binding"] == "not_run", "A08: C01 runtime claim promoted")

    study_text = json.dumps(source["consumer_semantics"], ensure_ascii=False).lower()
    for token in (
        "hfl_texture_refs 6657",
        "同 stem dds 候选 5754",
        "candidate_missing 903",
        "cross_pak_unique 37",
        "same_pak_path 5717",
        "mtl 缺 65",
        "stm 缺 1519",
    ):
        check(token in study_text, f"A08: study count token missing {token!r}")

    anchors = item["lookup_stages"]["function_anchors"]
    source_addresses = {
        entry.get("function_va", "").lower()
        for entry in source.get("evidence", [])
        if isinstance(entry, dict)
    }
    for name, address in anchors.items():
        check(address.lower() in source_addresses, f"A08: function anchor {name} not in evidence")

    source_tokens(
        source,
        label,
        {
            "A08-C1": ["去路径 + ASCII 小写归一化", "原始名"],
            "A08-C2": ["同 stem DDS 候选优先", "lowercased name", "'.dds'"],
            "A08-C3": ["未知扩展名", "'.tga'"],
            "A08-C4": ["没有扩展名替换/大小写变体重试", "单张全局 VBH"],
            "A08-C5": ["vtable +0x38", "operator_new(0x9c)", "0x230"],
        },
    )
    check_runtime_claims(
        item,
        (
            "runtime_binding_executed",
            "hfl_to_renderer_call_path_proven",
            "missing_texture_terminal_behavior_proven",
            "mtl_stm_texture_to_renderer_proven",
            "dds_candidates_are_resolved_identities",
            "material_definition_object_kind_proven",
        ),
        label,
    )


VALIDATORS = {"A01": validate_a01, "A07": validate_a07, "A08": validate_a08}


def load_sources(contract: dict, root: Path):
    sources = {}
    aux = None
    for gap in GAPS:
        item = contract["contracts"][gap]
        sources[gap] = verify_evidence(item["evidence"], root, gap)
        if gap == "A08":
            check(len(item["supporting_evidence"]) == 1, "A08: expected one supporting evidence record")
            aux = verify_evidence(item["supporting_evidence"][0], root, "A08/C01")
    return sources, aux


def validate_semantics(contract: dict, sources: dict, aux) -> None:
    for gap in GAPS:
        item = contract["contracts"][gap]
        check(item["gap"] == gap, f"{gap}: gap field mismatch")
        VALIDATORS[gap](item, sources[gap], aux if gap == "A08" else None)


def negative_checks(contract: dict, schema: dict, sources: dict, aux) -> int:
    cases = [
        (
            "A01 runtime binding promoted",
            lambda c: c["contracts"]["A01"]["runtime_claims"].__setitem__(
                "material_binding_executed", True
            ),
        ),
        (
            "A07 TGA alpha promoted",
            lambda c: c["contracts"]["A07"]["format_decoders"]["tga"].__setitem__(
                "alpha_channel_used", True
            ),
        ),
        (
            "A07 TGA/TIF upload terminal promoted",
            lambda c: c["contracts"]["A07"]["runtime_claims"].__setitem__(
                "final_tga_tif_upload_format_proven", True
            ),
        ),
        (
            "A08 HFL call path promoted",
            lambda c: c["contracts"]["A08"]["runtime_claims"].__setitem__(
                "hfl_to_renderer_call_path_proven", True
            ),
        ),
        (
            "A08 MTL/STM binding promoted",
            lambda c: c["contracts"]["A08"]["runtime_claims"].__setitem__(
                "mtl_stm_texture_to_renderer_proven", True
            ),
        ),
        (
            "A08 DDS candidates promoted to identities",
            lambda c: c["contracts"]["A08"]["runtime_claims"].__setitem__(
                "dds_candidates_are_resolved_identities", True
            ),
        ),
        (
            "A01 holdout deleted",
            lambda c: c["contracts"]["A01"]["holdouts"].pop(0),
        ),
        (
            "A07 holdout rewritten to verified",
            lambda c: c["contracts"]["A07"]["holdouts"][0].__setitem__(
                "status", "verified"
            ),
        ),
    ]
    for label, mutate in cases:
        candidate = copy.deepcopy(contract)
        mutate(candidate)
        try:
            validate_schema(candidate, schema, schema)
            validate_semantics(candidate, sources, aux)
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
        check(contract["claim_level"] == "static_only", "top-level claim_level must be static_only")
        check(contract["runtime_binding_executed"] is False, "top-level runtime claim must be false")
        check(set(contract["contracts"]) == set(GAPS), "contract gap set drift")
        sources, aux = load_sources(contract, ROOT)
        validate_semantics(contract, sources, aux)
        if args.all:
            rejected = negative_checks(contract, schema, sources, aux)
            print(f"MATERIAL_TEXTURE_CONTRACT: SELF-TEST {rejected} false promotions rejected")
            print("MATERIAL_TEXTURE_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)")
        elif args.gap == "A01":
            print("MATERIAL_TEXTURE_CONTRACT: PASS A01 (static_only; slot_flags_stages recorded; runtime_not_asserted)")
        elif args.gap == "A07":
            print("MATERIAL_TEXTURE_CONTRACT: PASS A07 (static_only; formats_alpha_state recorded; unproven_terminal_holdouts kept)")
        else:
            print("MATERIAL_TEXTURE_CONTRACT: PASS A08 (static_only; two_stage_lookup recorded; caller_gaps_kept)")
        return 0
    except ContractError as exc:
        print(f"MATERIAL_TEXTURE_CONTRACT: FAIL {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
