#!/usr/bin/env python3
"""Read-only validator for the P0 A04/A05 animation-time static contracts.

PASS verifies the closed schema, frozen evidence digests, the located
animation offsets/flags, holdout retention, and independent recomputation of
the 15 test vectors. It never executes the original client, writes UE assets,
observes runtime output, or promotes FPS/time/header-first/key_step hypotheses.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTRACT = ROOT / "Docs/recon/animation-time-contracts.json"
DEFAULT_SCHEMA = ROOT / "Docs/recon/animation-time-contracts.schema.json"
GAPS = ("A04", "A05")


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
    """Validate the JSON-Schema subset used by animation-time-contracts.schema.json."""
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
    data = load_json(path)
    check(isinstance(data, dict) and data.get("status") == "verified", f"{label}: evidence status not verified")
    return data


def verify_artifact(record, label: str):
    path = Path(record["path"])
    check(path.is_absolute(), f"{label}: source artifact path must be absolute")
    check(path.is_file(), f"{label}: source artifact missing: {record['path']}")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    check(digest == record["sha256"], f"{label}: source artifact sha256 drift")


EXPECTED_EVIDENCE = {
    "A04": (
        "Docs/recon/a04.json",
        "76f6a163181aeb3bec447191b4eafb9f02418ff190672896adb5fcd04363edee",
    ),
    "A05": (
        "Docs/recon/a05.json",
        "ea46c542cf1f255152d94232524f698192e8f8277148270ebd6b862e1e18f97e",
    ),
}

EXPECTED_DLL_SHA = {
    "SS3DGeometryForMuk.dll": "8d97819b1a5380ee40c534e9ea4c859576dbee65f82943a249b5e6a78a10579f",
    "SS3DRendererForMuk.dll": "75d65e76f5a21b0c06e3bcb485927e5c88c8cd75d5c64fbf1ef78b43ec91ff70",
    "SS3DExecutiveForMuk.dll": "520b3752e744199e2c206c144a364b49547f6aa52d2d7960104ea0c5aae22439",
}

EXPECTED_A05_ARTIFACT = (
    r"C:\Users\tk\Desktop\moxiang-study\extracted\Pet\p_tigerbaby_07.anm",
    "03e751c1c7a37253a21dc8772dc08b642e0b6d3ae1d70c266576c596d7f8fe2a",
)

EXPECTED_HOLDOUTS = {
    "A04": {
        "A04-H1": "hypothesis_only",
        "A04-H2": "unproven",
        "A04-H3": "unproven",
        "A04-H4": "unresolved",
        "A04-H5": "hypothesis_only",
        "A04-H6": "unproven",
    },
    "A05": {
        "A05-H1": "unproven",
        "A05-H2": "unresolved",
        "A05-H3": "unproven",
        "A05-H4": "unproven",
        "A05-H5": "unproven",
    },
}

EXPECTED_TEST_IDS = {
    "A04": [
        "A04-V1-pos-below-first",
        "A04-V2-pos-bracket",
        "A04-V3-pos-above-last",
        "A04-V4-pos-uint-max",
        "A04-V5-scale-linear",
        "A04-V6-rot-exact",
        "A04-V7-rot-slerp-midpoint",
        "A04-V8-bst-tie-left",
    ],
    "A05": [
        "A05-V1-t0",
        "A05-V2-t37",
        "A05-V3-t74",
        "A05-V4-t75-hold-last",
        "A05-V5-t100-hold-last",
        "A05-V6-t-uint-max-hold-last",
        "A05-V7-header-first-lazy",
    ],
}

EXPECTED_A04_SAMPLERS = {
    "pos": {
        "function": "FUN_63013a80",
        "count_offset": "block+0x08",
        "array_offset": "block+0x9c",
        "array_stride": "0x14",
        "key_frame_offset": "record+0x04",
        "value_offset": "record+0x08",
        "interpolation": "linear",
    },
    "rot": {
        "function": "FUN_630140d0",
        "count_offset": "block+0x04",
        "array_offset": "block+0x98",
        "array_stride": "0x18",
        "key_frame_offset": "record+0x04",
        "value_offset": "record+0x08",
        "interpolation": "slerp",
    },
    "scale": {
        "function": "FUN_63013ba0",
        "count_offset": "block+0x0c",
        "array_offset": "block+0xa0",
        "array_stride": "0x24",
        "key_frame_offset": "record+0x04",
        "value_offset": "record+0x08",
        "interpolation": "linear",
    },
}

EXPECTED_A04_FORMULAS = {
    "pos": "P = P_lo + (P_hi - P_lo) * r",
    "scale": "S = S_lo + (S_hi - S_lo) * r",
    "rot": "Q = slerp(Q_lo, Q_hi, r), then MatrixFromQuaternion(Q)",
}

EXPECTED_A05_HEADER = {
    "version": 1,
    "ticks": 160,
    "first": "0xFFFFFFFF",
    "last": 74,
    "speed": 30,
    "object_num": 45,
    "key_step": 1,
}

EXPECTED_A05_CONSUMERS = {
    "executive": "FUN_63016480",
    "pos_sampler": "FUN_63013a80",
    "rot_sampler": "FUN_630140d0",
    "scale_sampler": "FUN_63013ba0",
    "bst_search": "FUN_630060d0",
    "bst_insert": "FUN_63006060",
    "loader": "FUN_63013770",
}

EXPECTED_A05_COUNTS = {
    "pos_records": 1064,
    "pos_distinct_frames": 75,
    "rot_records": 2432,
    "rot_distinct_frames": 75,
    "scale_records": 0,
}


def check_common(item, source, gap: str) -> None:
    check(item["gap"] == gap, f"{gap}: gap field mismatch")
    expected_path, expected_sha = EXPECTED_EVIDENCE[gap]
    record = item["evidence"]
    check(record["path"] == expected_path, f"{gap}: evidence path drift")
    check(record["sha256"] == expected_sha, f"{gap}: evidence sha256 pin drift")
    check(item["claim_level"] == "static_only", f"{gap}: claim_level promoted")
    check(item["source_status"] == "verified", f"{gap}: source_status drift")
    check(item["runtime_binding_executed"] is False, f"{gap}: runtime binding promoted")
    check(item["runtime_output_observed"] is False, f"{gap}: runtime output promoted")
    check(item["ue_import_behavior_proven"] is False, f"{gap}: UE import behavior promoted")
    expected_holdouts = EXPECTED_HOLDOUTS[gap]
    actual = item["holdout"]
    check(
        [entry["id"] for entry in actual] == list(expected_holdouts),
        f"{gap}: holdout ids/order changed",
    )
    for entry in actual:
        hid = entry["id"]
        check(entry["runtime_admitted"] is False, f"{gap}: {hid} admitted runtime claim")
        check(entry["status"] == expected_holdouts[hid], f"{gap}: {hid} status drift")
        check(entry["status"] != "verified", f"{gap}: {hid} promoted holdout")


def check_functions_evidence(source, gap: str, snippets: dict) -> None:
    by_va = {}
    for entry in source.get("evidence", []):
        by_va[entry.get("function_va")] = entry
    for function_va, needles in snippets.items():
        entry = by_va.get(function_va)
        check(entry is not None, f"{gap}: evidence function {function_va} missing")
        excerpt = entry.get("decompiled_excerpt", "")
        role = entry.get("role", "")
        for needle in needles:
            check(
                needle in excerpt or needle in role,
                f"{gap}: source evidence for {function_va} lacks {needle!r}",
            )


def check_test_ids(item, gap: str) -> None:
    expected = EXPECTED_TEST_IDS[gap]
    vector_ids = [vector["id"] for vector in item["test_vectors"]]
    check(vector_ids == expected, f"{gap}: test vector ids/order drift")


def validate_a04(item, source) -> None:
    check_common(item, source, "A04")
    check(item["source_dll_sha256"] == EXPECTED_DLL_SHA, "A04: source DLL sha pin drift")
    check(item["frame_domain"] == "uint32", "A04: frame domain must stay uint32")
    check(item["unsigned_clamp_to_key_endpoints"] is True, "A04: key endpoint clamp lost")
    check(item["unsigned_clamp_to_zero"] is False, "A04: fabricated clamp-to-zero")
    check(item["loop_or_wrap"] is False, "A04: fabricated loop/wrap")
    check(item["binary_search_duplicate_policy"] == "left", "A04: duplicate BST policy drift")
    check(item["key_step_numeric_role"] == "none", "A04: key_step promoted to numeric role")
    check(
        item["fps_ticks_time_to_frame_consumer_proven"] is False,
        "A04: FPS/time->frame consumer promoted",
    )
    check(item["samplers"] == EXPECTED_A04_SAMPLERS, "A04: sampler field offsets/functions drift")
    check(
        item["binary_search"]
        == {
            "key_field": "record+0x04",
            "comparator": "unsigned",
            "insert_equal_direction": "left",
            "exact_hit": "returns_record_at_first_equal_node",
            "duplicate_dynamic_resolution_proven": False,
        },
        "A04: BST contract drift",
    )
    ratio = item["ratio"]
    check(ratio["mod_2_32_fixup"] is True, "A04: ratio mod 2^32 fixup removed")
    check(ratio["float32_addend"] == 4294967296.0, "A04: ratio addend drift")
    check("4294967296.0" in ratio["formula"], "A04: ratio formula lacks 2^32 float addend")
    check("mod 2^32" in ratio["formula"], "A04: ratio formula lacks mod 2^32")
    check("no FPS" in ratio["context"], "A04: ratio context promoted FPS arithmetic")
    check(item["formulas"] == EXPECTED_A04_FORMULAS, "A04: interpolation formulas drift")
    check(
        item["key_step"]
        == {
            "located_reader": "FUN_63013730",
            "consumer": "FUN_63007150",
            "table_index_scale": "key_step*0x10",
            "numeric_role": "none",
            "interpretation_as_release_proven": False,
            "values_2_3_5_behavior_in_located_path": "identical",
        },
        "A04: key_step contract drift",
    )
    check(
        item["executive_clamp"]
        == {
            "function": "FUN_63016480",
            "slot_cap": "unsigned_min_time_slotDesc_1",
            "last_frame": "unsigned_min_time_animObj_0x0c_header_last",
            "reads_header_first": False,
            "reads_ticks_or_speed": False,
            "lower_clamp": False,
            "loop": False,
            "error_return": False,
            "virtual_call_target_traced": False,
        },
        "A04: Executive clamp contract drift",
    )
    removal_text = "\n".join(item["remove_sentinel_branches"])
    for needle in ("header.first_frame", "ticks", "key_step", "有符号下界"):
        check(needle in removal_text, f"A04: remove_sentinel_branches lacks {needle!r}")
    check_test_ids(item, "A04")
    # Verify the frozen evidence really contains the code lines the contract binds.
    check_functions_evidence(
        source,
        "A04",
        {
            "0x63013a80": [
                "*(int *)((int)this + 8) != 0",
                "(int)this + 0x9c",
                "(int)this + 8) * 0x14",
            ],
            "0x630140d0": [
                "*(int *)((int)this + 4) != 0",
                "(int)this + 0x98",
                "(int)this + 4) * 0x18",
            ],
            "0x63013ba0": [
                "*(int *)((int)this + 0xc) != 0",
                "(int)this + 0xa0",
                "(int)this + 0xc) * 0x24",
            ],
            "0x63006060": ["if (*puVar2 < param_1)", "puVar2[1]"],
            "0x63016480": ["CMP ESI,EAX", "MOV EDX,dword ptr [ECX + 0xc]", "JBE"],
        },
    )
    fps_note = source.get("consumer_semantics", {}).get("fps_ticks", "")
    check("hypothesis_only" in fps_note, "A04: evidence no longer marks FPS=30 as hypothesis_only")
    check("no located consumer" in fps_note, "A04: evidence FPS consumer claim drift")
    loop_note = source.get("consumer_semantics", {}).get("loop", "")
    check("no wrap/loop" in loop_note, "A04: evidence loop claim drift")
    for vector in item["test_vectors"]:
        if vector["kind"] == "bst_tie_left":
            evaluate_bst(vector)
        else:
            evaluate_sampler(vector)


def validate_a05(item, source) -> None:
    check_common(item, source, "A05")
    check(item["header"] == EXPECTED_A05_HEADER, "A05: sample header facts drift")
    check(item["header_first_value"] == 0xFFFFFFFF, "A05: header first sentinel value drift")
    check(
        item["header_first_ignored_by_located_consumers"] is True,
        "A05: header first ignored-by-located-consumers claim lost",
    )
    check(
        item["header_first_runtime_role_proven"] is False,
        "A05: header first runtime role promoted",
    )
    check(item["key_endpoint_bounds"] == [0, 74], "A05: key endpoint bounds drift")
    check(item["header_last_upper_bound"] == 74, "A05: header last bound drift")
    check(item["below_key_range_clamp_to_zero"] is True, "A05: effective lower boundary drift")
    check("No explicit Executive lower clamp" in item["below_key_range_note"], "A05: below-range note drift")
    check(item["above_header_last_hold_last"] is True, "A05: hold-last above header last lost")
    check(item["sentinel_special_case"] is False, "A05: fabricated sentinel special case")
    check(item["loop"] is False, "A05: fabricated loop")
    check(item["located_consumers"] == EXPECTED_A05_CONSUMERS, "A05: located consumers drift")
    check(
        item["effective_sampling_domain"] == {"pos": [0, 74], "rot": [0, 74], "scale": "absent"},
        "A05: effective sampling domain drift",
    )
    check(item["record_counts"] == EXPECTED_A05_COUNTS, "A05: record counts drift")
    scan = item["sentinel_scan"]
    check(
        scan["compares_against_0xffffffff_in_animation_path"] is False,
        "A05: fabricated 0xFFFFFFFF animation-path compare",
    )
    check("not an exhaustive" in scan["scope"], "A05: sentinel scan scope overclaimed")
    artifacts = item["source_artifacts"]
    check(len(artifacts) == 1, "A05: source artifact count drift")
    check(
        (artifacts[0]["path"], artifacts[0]["sha256"]) == EXPECTED_A05_ARTIFACT,
        "A05: source artifact path/sha pin drift",
    )
    removal_text = "\n".join(item["remove_sentinel_branches"])
    for needle in ("header.first_frame", "header.last_frame", "0xFFFFFFFF", "underflow"):
        check(needle in removal_text, f"A05: remove_sentinel_branches lacks {needle!r}")
    check_test_ids(item, "A05")
    check_functions_evidence(
        source,
        "A05",
        {
            "0x63016480": ["no read of animObj+8", "no comparison against 0xFFFFFFFF", "no loop"],
            "0x63013a80": ["[0,74]", "unsigned compares"],
            "0x630140d0": ["[0,74]", "slerp"],
            "0x63013ba0": ["count=animObj+0xc=0", "returns 0"],
        },
    )
    semantics = source.get("consumer_semantics", {})
    check("no located reader" in semantics.get("header_first", ""), "A05: evidence header-first reader drift")
    check("no lower clamp" in semantics.get("time_before_first", ""), "A05: evidence lower-clamp drift")
    check("No wrap" in semantics.get("time_beyond_last", ""), "A05: evidence no-wrap drift")
    check("none in located code" in semantics.get("loop", ""), "A05: evidence loop drift")
    domain = semantics.get("effective_sampling_domain", "")
    check("[0,74]" in domain and "scale: channel absent" in domain, "A05: evidence sampling domain drift")
    for vector in item["test_vectors"]:
        if vector["kind"] == "header_first_lazy":
            evaluate_header_lazy(vector)
        else:
            evaluate_sampler(vector)


def validate_semantics(contract, sources) -> None:
    validate_a04(contract["contracts"]["A04"], sources["A04"])
    validate_a05(contract["contracts"]["A05"], sources["A05"])


def close_enough(actual, expected, label: str, tol: float = 1e-6) -> None:
    if isinstance(expected, list):
        check(isinstance(actual, list) and len(actual) == len(expected), f"{label}: vector length mismatch")
        for index, (left, right) in enumerate(zip(actual, expected)):
            check(
                isinstance(left, (int, float))
                and not isinstance(left, bool)
                and abs(float(left) - float(right)) <= tol,
                f"{label}[{index}]: value mismatch {left!r} != {right!r}",
            )
    else:
        check(abs(float(actual) - float(expected)) <= tol, f"{label}: value mismatch")


def u32(value) -> int:
    check(isinstance(value, int) and not isinstance(value, bool), "frame must be an integer")
    check(0 <= value <= 0xFFFFFFFF, "frame outside uint32")
    return value


def slerp(q_lo, q_hi, r: float):
    dot = sum(a * b for a, b in zip(q_lo, q_hi))
    check(dot > 0.0 and dot < 1.0, "slerp test vector must use unit quats with 0<dot<1")
    theta0 = math.acos(dot)
    sin0 = math.sin(theta0)
    scale_lo = math.sin((1.0 - r) * theta0) / sin0
    scale_hi = math.sin(r * theta0) / sin0
    return [scale_lo * a + scale_hi * b for a, b in zip(q_lo, q_hi)]


def evaluate_sampler(vector) -> None:
    vec_id = vector["id"]
    kind = vector["kind"]
    check(
        kind in ("pos_clamp_interp", "scale_clamp_interp", "rot_clamp_interp", "pos_bound_clamp"),
        f"{vec_id}: unexpected sampler kind {kind!r}",
    )
    inputs = vector["inputs"]
    expected = vector["expected"]
    keys = inputs["keys"]
    check(isinstance(keys, list) and len(keys) >= 2, f"{vec_id}: need at least two keys")
    frames = [key["frame"] for key in keys]
    check(frames == sorted(frames) and len(set(frames)) == len(frames), f"{vec_id}: key frames not strictly increasing")
    for frame in frames:
        u32(frame)
    t = u32(inputs["t"])
    first = frames[0]
    last = frames[-1]
    field = "quat" if kind == "rot_clamp_interp" else "value"
    if t <= first:
        sampled_t, branch = first, "exact"
    elif t >= last:
        sampled_t, branch = last, "exact"
    else:
        exact_key = next((key for key in keys if key["frame"] == t), None)
        if exact_key is not None:
            sampled_t, branch = t, "exact"
        else:
            lo = next(key for key in reversed(keys) if key["frame"] < t)
            hi = next(key for key in keys if key["frame"] > t)
            sampled_t, branch = t, "bracket"
            num = (sampled_t - lo["frame"]) & 0xFFFFFFFF
            den = (hi["frame"] - lo["frame"]) & 0xFFFFFFFF
            check(den != 0, f"{vec_id}: zero bracket denominator")
            r = float(num) / float(den)
            if kind == "rot_clamp_interp":
                output = slerp(lo[field], hi[field], r)
            else:
                output = [a + (b - a) * r for a, b in zip(lo[field], hi[field])]
            compare_sampler_expected(vector, sampled_t, branch, output)
            return
    key = next(key for key in keys if key["frame"] == sampled_t)
    compare_sampler_expected(vector, sampled_t, branch, key[field])


def compare_sampler_expected(vector, sampled_t: int, branch: str, output) -> None:
    vec_id = vector["id"]
    expected = vector["expected"]
    check(expected.get("sampled_t") == sampled_t, f"{vec_id}: sampled_t expected {expected.get('sampled_t')!r}, got {sampled_t}")
    check(expected.get("branch") == branch, f"{vec_id}: branch expected {expected.get('branch')!r}, got {branch!r}")
    check("output" in expected, f"{vec_id}: expected output missing")
    close_enough(expected["output"], output, f"{vec_id}: output")


def evaluate_bst(vector) -> None:
    vec_id = vector["id"]
    inputs = vector["inputs"]
    expected = vector["expected"]
    records = inputs["records"]
    order = inputs["insert_order"]
    check(sorted(order) == list(range(len(records))), f"{vec_id}: insert_order must cover records once")
    root = None
    for record_index in order:
        frame = u32(records[record_index]["frame"])
        node = {"index": record_index, "frame": frame, "left": None, "right": None}
        if root is None:
            root = node
            continue
        current = root
        while True:
            if current["frame"] < frame:
                if current["right"] is None:
                    current["right"] = node
                    break
                current = current["right"]
            else:
                if current["left"] is None:
                    current["left"] = node
                    break
                current = current["left"]
    query = u32(inputs["query"])
    current = root
    exact_index = None
    while current is not None:
        if query == current["frame"]:
            exact_index = current["index"]
            break
        current = current["right"] if current["frame"] < query else current["left"]
    check(exact_index is not None, f"{vec_id}: model BST lookup missed")
    check(expected.get("root_record_index") == root["index"], f"{vec_id}: root record drift")
    check(expected.get("root_frame") == root["frame"], f"{vec_id}: root frame drift")
    check(root["left"] is not None, f"{vec_id}: modeled tree lacks expected left duplicate")
    check(
        expected.get("root_left_record_index") == root["left"]["index"],
        f"{vec_id}: left duplicate record drift",
    )
    check(
        expected.get("exact_lookup_record_index") == exact_index,
        f"{vec_id}: exact lookup record drift",
    )
    close_enough(expected.get("output"), records[exact_index]["value"], f"{vec_id}: output")


def evaluate_header_lazy(vector) -> None:
    vec_id = vector["id"]
    inputs = vector["inputs"]
    expected = vector["expected"]
    check(inputs["header_first"] == 0xFFFFFFFF, f"{vec_id}: header first sentinel drift")
    check(inputs["header_last"] == 74, f"{vec_id}: header last drift")
    bounds = inputs["key_bounds"]
    check(bounds == [0, 74], f"{vec_id}: key bounds drift")
    lower = u32(bounds[0])
    upper = min(int(inputs["header_last"]), u32(bounds[1]))
    sampled_t = min(max(u32(inputs["t"]), lower), upper)
    check(expected.get("effective_lower_bound") == lower, f"{vec_id}: effective lower bound drift")
    check(expected.get("effective_upper_bound") == upper, f"{vec_id}: effective upper bound drift")
    check(expected.get("sampled_t") == sampled_t, f"{vec_id}: sampled_t drift")
    check(expected.get("sentinel_branch") is False, f"{vec_id}: sentinel branch promoted")
    check(expected.get("header_first_used") is False, f"{vec_id}: header first marked used")


def load_sources(contract) -> dict:
    sources = {}
    for gap in GAPS:
        item = contract["contracts"][gap]
        check(
            item["evidence"]["path"] == EXPECTED_EVIDENCE[gap][0]
            and item["evidence"]["sha256"] == EXPECTED_EVIDENCE[gap][1],
            f"{gap}: evidence pin drift before hashing",
        )
        sources[gap] = verify_evidence(item["evidence"], ROOT, gap)
    artifacts = contract["contracts"]["A05"]["source_artifacts"]
    check(len(artifacts) == 1, "A05: source artifact count drift")
    verify_artifact(artifacts[0], "A05")
    return sources


def negative_checks(contract, schema, sources) -> int:
    def set_a04(key, value):
        return lambda c: c["contracts"]["A04"].__setitem__(key, value)

    def set_a05(key, value):
        return lambda c: c["contracts"]["A05"].__setitem__(key, value)

    cases = [
        ("phase promoted away from P0-05", lambda c: c.__setitem__("phase", "P0-04")),
        ("A04 runtime output promoted", set_a04("runtime_output_observed", True)),
        ("A04 UE import behavior promoted", set_a04("ue_import_behavior_proven", True)),
        ("A04 frame domain changed to signed", set_a04("frame_domain", "int32")),
        ("A04 clamp to zero fabricated", set_a04("unsigned_clamp_to_zero", True)),
        (
            "A04 pos sampler count offset wrong",
            lambda c: c["contracts"]["A04"]["samplers"]["pos"].__setitem__("count_offset", "block+0x04"),
        ),
        (
            "A04 BST tie-right promoted",
            lambda c: c["contracts"]["A04"]["binary_search"].__setitem__("insert_equal_direction", "right"),
        ),
        ("A04 key_step promoted to seconds", set_a04("key_step_numeric_role", "seconds")),
        ("A04 FPS/time->frame consumer promoted", set_a04("fps_ticks_time_to_frame_consumer_proven", True)),
        (
            "A04 Executive invented error return",
            lambda c: c["contracts"]["A04"]["executive_clamp"].__setitem__("error_return", True),
        ),
        (
            "A04 holdout promoted to verified",
            lambda c: c["contracts"]["A04"]["holdout"][0].__setitem__("status", "verified"),
        ),
        (
            "A04 BST test vector output tampered",
            lambda c: c["contracts"]["A04"]["test_vectors"][7]["expected"].__setitem__("output", [30.0, 0.0, 0.0]),
        ),
        (
            "A04 source DLL sha pin tampered",
            lambda c: c["contracts"]["A04"]["source_dll_sha256"].__setitem__("SS3DGeometryForMuk.dll", "0" * 64),
        ),
        ("A05 header first sentinel value promoted to zero", set_a05("header_first_value", 0)),
        ("A05 sentinel special case fabricated", set_a05("sentinel_special_case", True)),
        ("A05 below-range clamp semantics removed", set_a05("below_key_range_clamp_to_zero", False)),
        ("A05 header first ignored claim removed", set_a05("header_first_ignored_by_located_consumers", False)),
        (
            "A05 header first field deleted",
            lambda c: c["contracts"]["A05"]["header"].pop("first"),
        ),
        ("A05 hold-last above header removed", set_a05("above_header_last_hold_last", False)),
        ("A05 loop fabricated", set_a05("loop", True)),
        (
            "A05 hold-last above-header test tampered",
            lambda c: c["contracts"]["A05"]["test_vectors"][3]["expected"].__setitem__("output", [0.0, 0.0, 0.0]),
        ),
        (
            "A05 header-first-lazy sentinel branch promoted",
            lambda c: c["contracts"]["A05"]["test_vectors"][6]["expected"].__setitem__("sentinel_branch", True),
        ),
        (
            "A05 evidence sha pin tampered",
            lambda c: c["contracts"]["A05"]["evidence"].__setitem__("sha256", "0" * 64),
        ),
        (
            "A05 source artifact sha tampered",
            lambda c: c["contracts"]["A05"]["source_artifacts"][0].__setitem__("sha256", "0" * 64),
        ),
        (
            "A05 test vector deleted",
            lambda c: c["contracts"]["A05"]["test_vectors"].pop(),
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
            and contract["phase"] == "P0-05",
            "top-level contract identity drift",
        )
        check(set(contract["contracts"]) == set(GAPS), "contract gap set drift")
        sources = load_sources(contract)
        validate_semantics(contract, sources)
        if args.all:
            rejected = negative_checks(contract, schema, sources)
            print(f"ANIMATION_TIME_CONTRACT: SELF-TEST {rejected} false promotions rejected")
            print("ANIMATION_TIME_CONTRACT: PASS (2 contracts; false-promotion negatives rejected)")
        elif args.gap == "A04":
            print(
                "ANIMATION_TIME_CONTRACT: PASS A04 (static_only; "
                "unsigned_frames_no_fps_numeric_conversion; test vectors verified)"
            )
        else:
            print(
                "ANIMATION_TIME_CONTRACT: PASS A05 (static_only; "
                "first_lazy_no_sentinel_branch; upper_bound_and_test_vectors_verified)"
            )
        return 0
    except ContractError as exc:
        print(f"ANIMATION_TIME_CONTRACT: FAIL {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
