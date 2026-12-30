#!/usr/bin/env python3
"""Read-only validator for the P0 A02/A03/C04 geometry-skinning contracts.

PASS verifies the closed schema, frozen evidence digests, BLK-002 fields,
zero-weight semantics, A03 zero-sample exclusion, C04 raw-local bbox numbers,
camera isolation, holdout retention, and (for --all) fail-closed negatives.
It does not execute the original client, write UE assets, observe runtime
output, or promote unproven camera/binding semantics.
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
DEFAULT_CONTRACT = ROOT / "Docs/recon/geometry-skinning-contracts.json"
DEFAULT_SCHEMA = ROOT / "Docs/recon/geometry-skinning-contracts.schema.json"
GAPS = ("A02", "A03", "C04")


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
    """Validate the JSON-Schema subset used by geometry-skinning-contracts.schema.json."""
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
    check(path.is_relative_to(root.resolve()), f"{label}: evidence path escapes project root")
    check(path.is_file(), f"{label}: evidence file missing: {record['path']}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    check(digest == record["sha256"], f"{label}: evidence sha256 drift for {record['path']}")
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"{label}: cannot parse evidence {record['path']}: {exc}")


EXPECTED_EVIDENCE = {
    "A02": (
        "Docs/recon/a02.json",
        "d7375c4d647ef704ea966e78364bad04a182aced4b0336f70bed5f1db62d7376",
    ),
    "A03": (
        "Docs/recon/a03.json",
        "ddd1449af87a3f521512751894c162d39c7fa2f32858e99aed38880f389740f8",
    ),
    "C04": (
        "Docs/recon/c-c04.json",
        "7695b08242e000366105ce80503d4230e2606dbaeccb17484fc60bc0e95e1f13",
    ),
}

EXPECTED_HOLDOUTS = {
    "A02": {
        "A02-H1": "unproven",
        "A02-H2": "hypothesis_only",
        "A02-H3": "unresolved",
        "A02-H4": "out_of_scope",
    },
    "A03": {
        "A03-H1": "no_sample_excluded",
        "A03-H2": "hypothesis_only",
        "A03-H3": "unknown",
        "A03-H4": "unproven",
    },
    "C04": {
        "C04-H1": "blocked",
        "C04-H2": "blocked",
        "C04-H3": "blocked",
    },
}

EXPECTED_BLK_002 = {
    "source_asset": "costume_wing_15.mod",
    "identity": "Character.pak#1074",
    "mesh": "Costume_Wing_15",
    "vertices": [1313, 2582],
    "strip_count": 2,
    "bone_count": 2,
    "bones": [22, 15],
    "weights": [0.0, 0.0],
    "raw_weight_sum": 0.0,
    "mesh_flag": 16,
    "mesh_flag_hex": "0x10",
    "plane_branch_selected": False,
    "skinned_output_model_space": [0.0, 0.0, 0.0],
    "outcome": "silent collapse to the model-space origin ('other'); no skip/clamp/divzero/error",
    "normalization_applied": False,
    "clamp_applied": False,
    "zero_weight_vertices_skipped": False,
    "sum_tolerance_applied": False,
    "renderer_final_placement": "expected at the object's pivot only as hypothesis; Renderer model/world matrix multiply was not traced",
    "runtime_observation": "not_observed",
}


def check_common(item, source, gap: str) -> None:
    label = gap
    check(item["gap"] == gap, f"{label}: gap field mismatch")
    expected_path, expected_sha = EXPECTED_EVIDENCE[gap]
    record = item["source_evidence"]
    check(record["path"] == expected_path, f"{label}: evidence path drift")
    check(record["sha256"] == expected_sha, f"{label}: evidence sha256 pin drift")
    check(isinstance(source, dict), f"{label}: evidence is not a JSON object")
    expected_holdouts = EXPECTED_HOLDOUTS[gap]
    actual = item["holdouts"]
    check(
        [entry["id"] for entry in actual] == list(expected_holdouts),
        f"{label}: holdout ids/order changed",
    )
    for entry in actual:
        hid = entry["id"]
        check(entry["runtime_admitted"] is False, f"{label}: {hid} admitted runtime claim")
        check(entry["status"] == expected_holdouts[hid], f"{label}: {hid} status drift")
        check(entry["status"] != "verified", f"{label}: {hid} promoted holdout")


def validate_a02(item, source) -> None:
    label = "A02"
    check_common(item, source, label)
    check(item["claim_level"] == "static_only", "A02: claim_level must be static_only")
    check(item["source_status"] == "verified", "A02: source_status drift")
    check(item["runtime_output_observed"] is False, "A02: runtime output promoted")
    check(item["ue_import_behavior_proven"] is False, "A02: UE import behavior promoted")
    rules = item["rules"]
    for key in (
        "normalisation_applied",
        "clamp_applied",
        "division_applied",
        "sibling_sum_check_applied",
        "zero_weight_vertices_skipped",
        "sum_tolerance_applied",
    ):
        check(rules[key] is False, f"A02: rule {key} must remain false")
    check(rules["record_stride"] == "0x2c", "A02: record stride drift")
    check("raw" in rules["weight_field"].lower(), "A02: raw weight field wording drift")
    check("raw" in rules["weight_load"].lower(), "A02: raw weight load wording drift")
    check(
        "weight_k" in rules["transform_formula"] and "M[bone_k]" in rules["transform_formula"],
        "A02: transform formula drift",
    )
    check(
        "unconditionally" in rules["zero_sum_outcome"] and "(0.0,0.0,0.0)" in rules["zero_sum_outcome"],
        "A02: zero-sum outcome drift",
    )
    check(
        same_json(
            rules["tolerance"],
            {"value": 0.001, "relation_to_client": "unrelated_to_client", "changed": False},
        ),
        "A02: tolerance semantics drift",
    )
    expected_topology = {
        "vertices": [1313, 2582],
        "mesh": "Costume_Wing_15",
        "strip_count": 2,
        "bone_count": 2,
        "weights": [0.0, 0.0],
        "sum": 0.0,
        "bones": [22, 15],
        "mesh_flag": 16,
        "mesh_flag_hex": "0x10",
        "plane_branch": False,
    }
    check(same_json(item["topology"], expected_topology), "A02: topology drift")
    check(same_json(item["blk_002"], EXPECTED_BLK_002), "A02: BLK-002 fields drift")
    check(len(item["limits"]) >= 5, "A02: expected at least five explicit limits")
    check(len(item["forbidden_claims"]) >= 5, "A02: forbidden claims missing")


def validate_a03(item, source) -> None:
    label = "A03"
    check_common(item, source, label)
    check(item["claim_level"] == "static_only", "A03: claim_level must be static_only")
    check(item["source_status"] == "verified", "A03: source_status drift")
    check(item["runtime_binding_executed"] is False, "A03: runtime binding asserted")
    check(item["corpus_plane_samples"] == 0, "A03: fabricated plane sample admitted")
    check(
        item["sample_policy"] == "excluded_no_fabrication",
        "A03: sample policy drift",
    )
    check(item["excluded_from_slice"] is True, "A03: plane branch must stay excluded")
    check(item["flags_semantics_proven"] is False, "A03: flag semantics promoted")
    check("(bVar2 & 0xF) == 3" in item["trigger"], "A03: plane trigger drift")
    check("mesh+0x18c" in item["trigger"], "A03: flag offset missing from trigger")
    other = item["other_branches"]
    check(
        set(other) == {"high_nibble_0x30_low_nibble_not_3", "other_low_nibbles"},
        "A03: other-branch keys drift",
    )
    control = item["control_struct"]
    check(control["size_bytes"] == 24, "A03: control size drift")
    check(control["size_hex"] == "0x18", "A03: control size hex drift")
    check(control["constructor"] == "FUN_63005cb0", "A03: control constructor drift")
    check(control["zeroed_dwords"] == 6, "A03: control zeroed dwords drift")
    check(control["stored_at"] == "mesh+0x1bc", "A03: control storage drift")
    fields = control["fields_structural"]
    check(
        list(fields) == ["+0x00", "+0x04", "+0x08", "+0x0c", "+0x10", "+0x14"],
        "A03: control field offsets drift",
    )
    check("recordCount" in fields["+0x00"], "A03: control count field drift")
    check("record array pointer" in fields["+0x0c"], "A03: control array field drift")
    check("stays 0" in fields["+0x14"], "A03: control unused field drift")
    payload = item["payload_layout"]
    check(payload["header_bytes"] == 12, "A03: payload header drift")
    check(len(payload["header_fields"]) == 3, "A03: payload header field count drift")
    check(payload["record_bytes"] == 100, "A03: payload record size drift")
    check(payload["record_size_hex"] == "0x64", "A03: payload record hex drift")
    check(payload["payload_formula"] == "0xc + count*0x64", "A03: payload formula drift")
    check("FUN_630040d0" in payload["serializer"], "A03: serializer drift")
    check(payload["magic_or_version_guard"] is False, "A03: magic/version guard promoted")
    check(
        payload["count_bound_or_overflow_check"] is False,
        "A03: overflow check promoted",
    )
    check(
        same_json(
            item["load_side_effects"],
            {
                "post_load_zero_offset": "rec+0x5c",
                "post_load_zero_value": 0,
                "meaning": "deferred pointer, not a file field; populated later by an unlocated helper",
            },
        ),
        "A03: post-load side effects drift",
    )
    offsets = item["structural_record_offsets"]
    expected_offsets = {
        "note": "observed offsets only; physical meaning hypothesis_only",
        "vector_offsets": ["+0x0c", "+0x18", "+0x30"],
        "plane_equation_candidate": "+0x44 (4 floats passed to _ComparePlane_8)",
        "sub_record_count_offset": "+0x58",
        "sub_record_pointer_offset": "+0x5c",
        "divisor_like_offset": "+0x60",
        "sub_record_stride": "0x24",
        "sub_record_observed_offsets": ["+0x14", "+0x18", "+0x1c", "+0x20"],
    }
    check(same_json(offsets, expected_offsets), "A03: structural record offsets drift")
    check(len(item["consumers"]) > 0, "A03: consumers missing")
    expected_corpus = {
        "total_mod_files": 5107,
        "plane_branch_matches": 0,
        "coverage": "0 of 5,107 MOD files hit (mesh_flag & 0xF)==3",
        "proven_by": "loader + serializer code only",
        "roundtrip_parse_of_real_file": False,
        "sample_required": True,
    }
    check(same_json(item["corpus"], expected_corpus), "A03: corpus/sample evidence drift")
    check(len(item["forbidden_claims"]) >= 4, "A03: forbidden claims missing")


EXPECTED_C04_MODELS = {
    "m_donew.mod": {
        "identity": "pak:Character.pak#675:m_donew.mod",
        "sha256": "324400b6128b93e5b8b9785e982269ff31feba19ab6e8afa0ca3d816f088598c",
        "status": "verified_local_vertex_bbox",
        "bbox_min": [-18.829391479492188, -10.786542892456055, -28.845897674560547],
        "bbox_max": [42.4109992980957, 117.59681701660156, 32.41679382324219],
        "extents": [61.24039077758789, 128.38335990905762, 61.262691497802734],
        "meshes_with_positions": 7,
    },
    "boss_01.mod": {
        "identity": "pak:monster.pak#3143:boss_01.mod",
        "sha256": "6de13b1571e9b8760ff7a99de40ba57f958c5ee41d0b4d6f87f01c42d5268ef2",
        "status": "verified_local_vertex_bbox",
        "bbox_min": [-597.2667846679688, -116.36724090576172, -306.3645324707031],
        "bbox_max": [320.6325988769531, 1092.0377197265625, 133.71958923339844],
        "extents": [917.8993835449219, 1208.4049606323242, 440.08412170410156],
        "meshes_with_positions": 16,
    },
}


def validate_c04(item, source) -> None:
    label = "C04"
    check_common(item, source, label)
    check(item["claim_level"] == "diagnostic_only", "C04: claim_level must be diagnostic_only")
    check(item["source_status"] == "partial", "C04: source_status must remain partial")
    check(item["runtime_binding_executed"] is False, "C04: runtime binding asserted")
    check(item["purpose"] == "diagnostic_only", "C04: purpose promoted")
    check(item["raw_mesh_local_only"] is True, "C04: raw mesh-local basis lost")
    check(item["runtime_camera_proven"] is False, "C04: runtime camera promoted")
    check(item["runtime_height_proven"] is False, "C04: runtime height promoted")
    check(item["runtime_scale_unit_proven"] is False, "C04: runtime scale promoted")
    check(
        item["runtime_camera_height_scale_blocked"] is True,
        "C04: runtime camera/height/scale block lost",
    )
    check("model-local" in item["acceptance"], "C04: diagnostic acceptance drift")
    check(same_json(item["models"], EXPECTED_C04_MODELS), "C04: model bbox/identity drift")
    camera = item["camera_candidates"]
    check(camera["status"] == "reference_structure_only", "C04: camera candidate status drift")
    check(camera["source"] == "Docs/recon/mod-camera-full-coverage.md", "C04: camera source drift")
    check(camera["client_wide_camera_objects"] == 8, "C04: client-wide camera count drift")
    check(camera["client_wide_camera_target_objects"] == 8, "C04: target camera count drift")
    check(
        same_json(
            camera["selected_models_camera_objects"],
            {"m_donew.mod": 0, "boss_01.mod": 0},
        ),
        "C04: selected-model camera isolation drift",
    )
    check("runtime" in camera["reason"], "C04: camera reason must require runtime evidence")
    check(len(item["limits"]) >= 2, "C04: explicit limits missing")
    check(len(item["forbidden_claims"]) >= 5, "C04: forbidden claims missing")


VALIDATORS = {"A02": validate_a02, "A03": validate_a03, "C04": validate_c04}


def load_sources(contract: dict, root: Path):
    sources = {}
    for gap in GAPS:
        item = contract["contracts"][gap]
        sources[gap] = verify_evidence(item["source_evidence"], root, gap)
    return sources


def validate_semantics(contract: dict, sources: dict) -> None:
    for gap in GAPS:
        item = contract["contracts"][gap]
        VALIDATORS[gap](item, sources[gap])


def negative_checks(contract: dict, schema: dict, sources: dict) -> int:
    cases = [
        (
            "A02 runtime output promoted",
            lambda c: c["contracts"]["A02"].__setitem__("runtime_output_observed", True),
        ),
        (
            "A02 UE import behavior promoted",
            lambda c: c["contracts"]["A02"].__setitem__("ue_import_behavior_proven", True),
        ),
        (
            "A02 normalization applied",
            lambda c: c["contracts"]["A02"]["rules"].__setitem__("normalisation_applied", True),
        ),
        (
            "A02 zero-weight vertices skipped",
            lambda c: c["contracts"]["A02"]["rules"].__setitem__(
                "zero_weight_vertices_skipped", True
            ),
        ),
        (
            "A02 BLK-002 weights rewritten",
            lambda c: c["contracts"]["A02"]["blk_002"].__setitem__("weights", [0.5, 0.5]),
        ),
        (
            "A03 fabricated plane sample",
            lambda c: c["contracts"]["A03"].__setitem__("corpus_plane_samples", 1),
        ),
        (
            "A03 flag semantics promoted",
            lambda c: c["contracts"]["A03"].__setitem__("flags_semantics_proven", True),
        ),
        (
            "A03 corpus match fabricated",
            lambda c: c["contracts"]["A03"]["corpus"].__setitem__("plane_branch_matches", 1),
        ),
        (
            "C04 runtime camera promoted",
            lambda c: c["contracts"]["C04"].__setitem__("runtime_camera_proven", True),
        ),
        (
            "C04 runtime height promoted",
            lambda c: c["contracts"]["C04"].__setitem__("runtime_height_proven", True),
        ),
        (
            "C04 camera candidate attributed to a selected model",
            lambda c: c["contracts"]["C04"]["camera_candidates"][
                "selected_models_camera_objects"
            ].__setitem__("m_donew.mod", 1),
        ),
        (
            "C04 raw local bbox tampered",
            lambda c: c["contracts"]["C04"]["models"]["m_donew.mod"].__setitem__(
                "bbox_min", [0.0, 0.0, 0.0]
            ),
        ),
        (
            "BLK-002 field deleted",
            lambda c: c["contracts"]["A02"]["blk_002"].pop("weights"),
        ),
        (
            "holdout rewritten to verified",
            lambda c: c["contracts"]["A02"]["holdouts"][0].__setitem__("status", "verified"),
        ),
    ]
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
        check(
            contract["schema_version"] == 1
            and contract["scope"] == "original_client_consumer_contracts"
            and contract["phase"] == "P0-04",
            "top-level contract identity drift",
        )
        check(set(contract["contracts"]) == set(GAPS), "contract gap set drift")
        sources = load_sources(contract, ROOT)
        validate_semantics(contract, sources)
        if args.all:
            rejected = negative_checks(contract, schema, sources)
            print(f"GEOMETRY_SKINNING_CONTRACT: SELF-TEST {rejected} false promotions rejected")
            print("GEOMETRY_SKINNING_CONTRACT: PASS (3 contracts; false-promotion negatives rejected)")
        elif args.gap == "A02":
            print(
                "GEOMETRY_SKINNING_CONTRACT: PASS A02 (static_only; "
                "zero_weights_not_normalized_clamped_or_skipped recorded; BLK-002 fields kept)"
            )
        elif args.gap == "A03":
            print(
                "GEOMETRY_SKINNING_CONTRACT: PASS A03 (static_only; "
                "zero_plane_samples_excluded; plane_structure_recorded_no_sample)"
            )
        else:
            print(
                "GEOMETRY_SKINNING_CONTRACT: PASS C04 (diagnostic_only; "
                "raw_local_bbox_recorded; runtime_camera_height_scale_blocked)"
            )
        return 0
    except ContractError as exc:
        print(f"GEOMETRY_SKINNING_CONTRACT: FAIL {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
