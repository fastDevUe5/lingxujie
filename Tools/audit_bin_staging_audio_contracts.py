#!/usr/bin/env python3
"""Read-only validator for the P0-07 C03/A12 static contracts.

PASS checks the closed schema, frozen evidence and DLL digests, claim statuses,
holdout retention, frozen C03/A12 semantics and independently recomputed rule
vectors. It never executes the original client, contacts the network, observes
runtime audio or modifies any asset.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from audit_file_lookup_chx_contracts import (
    ContractError,
    check,
    fail,
    load_json,
    same_json,
    validate_schema,
)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTRACT = ROOT / "Docs/recon/bin-staging-audio-contracts.json"
DEFAULT_SCHEMA = ROOT / "Docs/recon/bin-staging-audio-contracts.schema.json"
GAPS = ("C03", "A12")
EVIDENCE_PATHS = {"C03": "Docs/recon/c-c03.json", "A12": "Docs/recon/a12.json"}


def canonical(value) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_sources(contract: dict, root: Path) -> dict:
    out = {}
    for gap in GAPS:
        item = contract["contracts"][gap]
        record = item["evidence"]
        check(record["path"] == EVIDENCE_PATHS[gap], f"{gap}: evidence path drift")
        path = (root / record["path"]).resolve()
        check(path.is_relative_to(root.resolve()), f"{gap}: evidence escapes project root")
        check(path.is_file(), f"{gap}: evidence missing: {record['path']}")
        check(file_sha(path) == record["sha256"], f"{gap}: evidence sha256 drift")
        try:
            source = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            fail(f"{gap}: cannot parse evidence: {exc}")
        out[gap] = source
    return out


def common(item, source, gap: str) -> None:
    check(item["gap"] == gap, f"{gap}: gap name drift")
    check(item["source_status"] == source["status"], f"{gap}: source status drift")
    for field in ("runtime_binding_executed", "runtime_output_observed", "ue_import_behavior_proven"):
        check(item[field] is False, f"{gap}: {field} must remain false")


def recompute_c03_census(source: dict) -> dict:
    tables = source["tables"]
    decoded = [t for t in tables if t["status"] == "decoded"]
    profiled = [t for t in tables if t["profiled"]]
    encodings = Counter(t["encoding_heuristic"] for t in decoded)
    return {
        "blocked": len(tables) - len(decoded),
        "decoded": len(decoded),
        "decoded_bytes": source["checks"]["decoded_bytes"],
        "decoded_encoding_heuristic": {k: encodings.get(k, 0) for k in ("binary", "cp949", "utf-8")},
        "profiled_columns": sum(t["uniform_columns"] for t in profiled),
        "profiled_rows": sum(t["rows"] for t in profiled),
        "tables": len(tables),
        "uniform_width_tables": len(profiled),
        "varying_width_tables": len(tables) - len(profiled),
        "version_bases": {str(k): v for k, v in sorted(Counter(t["version_base"] for t in tables).items())},
    }


def recompute_vector(kind: str, inputs: dict, item: dict, source: dict, gap: str) -> dict:
    if gap == "C03":
        if kind == "shape_census":
            return recompute_c03_census(source)
        if kind == "version_census":
            return {str(k): v for k, v in sorted(Counter(t["version_base"] for t in source["tables"]).items())}
        if kind == "shape_digest":
            digest = hashlib.sha256(canonical(source["tables"]).encode("utf-8")).hexdigest()
            return {"sha256": digest}
        if kind == "staging_role":
            spec = source["ue_import_spec"]
            route = spec["route"]
            route_policy = "staging_json_only" if "must enter as staging JSON" in route else "unknown"
            return {
                "route_policy": route_policy,
                "blocked_until": copy.deepcopy(spec["blocked_until"]),
                "forbidden_outputs": ["UDataTable", "UPrimaryDataAsset", "named_columns", "gameplay_values"],
                "datatable_generation_allowed": False,
                "primary_data_asset_generation_allowed": False,
                "column_identity_proven": False,
                "column_names_proven": False,
                "row_key_semantics_proven": False,
                "gameplay_semantics_proven": False,
            }
        fail(f"unsupported C03 vector kind {kind!r}")

    if gap == "A12":
        if kind == "loop_3d_flag":
            flag = inputs["loop_flag"]
            return {
                "ail_loop_count": 0 if flag != 0 else 1,
                "repeats": "infinite" if flag != 0 else "once",
                "ail_start_after_loop_count": True,
            }
        if kind == "bgm_stream":
            return {
                "stream_loop_count": 0,
                "infinite": True,
                "returns": 0,
                "open_failure_return": 7,
                "once_mode_available": False,
            }
        if kind == "bgm_volume_gate":
            values = inputs["values"]
            return {
                "accepted": [0.0 <= v <= 1.0 for v in values],
                "rejected": [v for v in values if not (0.0 <= v <= 1.0)],
                "out_of_range_debug_emitted": True,
            }
        if kind == "volume_3d_gate":
            values = inputs["values"]
            return {
                "accepted": [0.0 <= v <= 1.0 for v in values],
                "out_of_range_assert": True,
                "assert_predicate": "v < 0.0 or v > 1.0",
            }
        if kind == "distance_gate":
            pairs = inputs["pairs"]
            return {
                "accepted": [0.0 <= mn <= mx for mx, mn in pairs],
                "stores": {"max": "+0x24", "min": "+0x28"},
                "ail_args": ["handle", "max", "min"],
            }
        if kind == "event_binding_status":
            return {
                "static_call_chain_found": False,
                "routing": "hypothesis_only",
                "event_mapping_status": "blocked",
                "timing_status": "hypothesis_only",
                "soundlist_event_import_allowed": False,
            }
        fail(f"unsupported A12 vector kind {kind!r}")
    fail(f"unsupported gap {gap!r}")


C03_VECTOR_SPECS = [
    ("C03-V1", "shape_census", {"source": "c-c03.checks", "scope": "all"}),
    ("C03-V2", "version_census", {"source": "c-c03.tables", "field": "version_base"}),
    ("C03-V3", "shape_digest", {"source": "c-c03.tables", "fields": "all", "canonical": "json_sort_keys_utf8"}),
    ("C03-V4", "staging_role", {"source": "c-c03.ue_import_spec"}),
]
A12_VECTOR_SPECS = [
    ("A12-V1", "loop_3d_flag", {"loop_flag": True}),
    ("A12-V2", "loop_3d_flag", {"loop_flag": False}),
    ("A12-V3", "bgm_stream", {"play_bgm": True}),
    ("A12-V4", "bgm_volume_gate", {"values": [-0.1, 0.0, 0.5, 1.0, 1.1]}),
    ("A12-V5", "volume_3d_gate", {"values": [-0.1, 0.0, 1.0, 1.1]}),
    ("A12-V6", "distance_gate", {"pairs": [[10, 0], [10, 10], [10, 2], [10, -1], [10, 11], [0, 0]]}),
    ("A12-V7", "event_binding_status", {"source": "a12.event_id_and_soundlist"}),
]
VECTOR_SPECS = {"C03": C03_VECTOR_SPECS, "A12": A12_VECTOR_SPECS}


def check_vectors(item, source, gap: str) -> None:
    vectors = item["rule_vectors"]
    specs = VECTOR_SPECS[gap]
    check(len(vectors) == len(specs), f"{gap}: vector count drift")
    for vector, (vid, kind, inputs) in zip(vectors, specs):
        check(vector["id"] == vid, f"{gap}: vector id/order drift")
        check(vector["kind"] == kind, f"{vid}: vector kind drift")
        check(same_json(vector["inputs"], inputs), f"{vid}: vector inputs drift")
        computed = recompute_vector(kind, inputs, item, source, gap)
        check(same_json(vector["expected"], computed), f"{vid}: vector expected values drift")


C03_POLICY_EXPECTED = {
    "route": "decoded_rows_to_staging_json_only",
    "forbidden_outputs": ["UDataTable", "UPrimaryDataAsset", "named_columns", "gameplay_values"],
    "column_identity_proven": False,
    "column_names_proven": False,
    "row_key_semantics_proven": False,
    "gameplay_semantics_proven": False,
    "datatable_generation_allowed": False,
    "primary_data_asset_generation_allowed": False,
}
C03_BLOCKED_UNTIL = [
    "column identity/type proof from disassembly or runtime consumer",
    "row key semantic proof",
    "C03 is not evidence for any current gameplay balance value",
]
C03_HOLDOUT_EXPECTED = [
    ("C03-H1", "column identity and types", "unproven"),
    ("C03-H2", "row key semantics", "unproven"),
    ("C03-H3", "gameplay interpretation of decoded values", "unproven"),
    ("C03-H4", "UDataTable and UPrimaryDataAsset import behavior", "unproven"),
]


def validate_c03(item, source) -> None:
    common(item, source, "C03")
    check(item["claim_level"] == "staging_only", "C03: claim_level must remain staging_only")
    check(source["status"] == "partial", "C03: evidence status drift")
    check(len(source["tables"]) == 110, "C03: evidence table count drift")
    censes = recompute_c03_census(source)
    check(same_json(item["census"], censes), "C03: census drift")
    check(same_json(item["census"], source["checks"]), "C03: evidence checks drift")
    for field, expected in C03_POLICY_EXPECTED.items():
        check(item["ue_import_policy"][field] == expected, f"C03: ue_import_policy.{field} drift")
    check(same_json(item["ue_import_policy"]["blocked_until"], C03_BLOCKED_UNTIL), "C03: blocked_until drift")
    check(same_json(source["ue_import_spec"]["blocked_until"], C03_BLOCKED_UNTIL), "C03: evidence blocked_until drift")
    check(item["tables"] == source["tables"], "C03: table records drift from evidence")
    check(len(item["tables"]) == 110, "C03: contract must carry all 110 decoded tables")
    check(len(item["holdout"]) == len(C03_HOLDOUT_EXPECTED), "C03: holdout count drift")
    for hold, (hid, subject, status) in zip(item["holdout"], C03_HOLDOUT_EXPECTED):
        check(hold["id"] == hid and hold["subject"] == subject and hold["status"] == status, f"C03: holdout {hid} drift")
        check(hold["runtime_admitted"] is False, f"C03: holdout {hid} admitted to runtime")
    check_vectors(item, source, "C03")


A12_LAYOUT_EXPECTED = {
    "size_bytes": 180,
    "vtable": "+0x00",
    "position_3d": ["+0x04", "+0x08", "+0x0c"],
    "volume_3d": "+0x10",
    "sample_handle": "+0x18",
    "max_distance": "+0x24",
    "min_distance": "+0x28",
    "loop_flag": "+0x2c",
    "digital_driver": "+0x60",
    "stream_handle": "+0x64",
    "bgm_volume": "+0x68",
    "bgm_volume_default": 0.5,
    "singleton": "_DAT_10025fc0",
}
A12_LOOP_EXPECTED = {
    "3d_function": "FUN_100039e0",
    "3d_nonzero_flag": {"ail_loop_count": 0, "repeats": "infinite"},
    "3d_zero_flag": {"ail_loop_count": 1, "repeats": "once"},
    "start_call": "AIL_start_3D_sample",
    "bgm_function": "FUN_10002270",
    "bgm_stream_loop_count": 0,
    "bgm_always_infinite": True,
    "bgm_success_return": 0,
    "bgm_open_failure_return": 7,
}
A12_VOLUME_EXPECTED = {
    "bgm_function": "FUN_10002400",
    "bgm_min": 0.0,
    "bgm_max": 1.0,
    "bgm_out_of_range_stored": False,
    "bgm_out_of_range_debug_emitted": True,
    "bgm_pan": 0.5,
    "d3_function": "FUN_10003d60",
    "d3_min": 0.0,
    "d3_max": 1.0,
    "d3_out_of_range_assert": True,
}
A12_DISTANCE_EXPECTED = {
    "function": "FUN_10003b70",
    "min_floor": 0.0,
    "requires_min_le_max": True,
    "stores_max": "+0x24",
    "stores_min": "+0x28",
    "ail_args": ["handle", "max", "min"],
}
A12_EVENT_EXPECTED = {
    "status": "blocked",
    "soundlist_sndidx_rows": 1675,
    "beff_soundnum_refs": 5844,
    "unique_ids": 399,
    "named": 757,
    "null_placeholder": 918,
    "missing_source_files": 267,
    "resolved": 490,
    "resolved_by_path": 488,
    "resolved_by_basename": 2,
    "resolved_wav": 476,
    "resolved_mp3": 14,
    "routing": "hypothesis_only",
    "static_call_chain_found": False,
    "soundlist_event_import_allowed": False,
}
A12_TIMING_EXPECTED = {
    "status": "hypothesis_only",
    "runtime_observed": False,
    "av_sync_proven": False,
    "event_coalescing_proven": False,
    "fade_behavior_proven": False,
}
A12_RUNTIME_EXPECTED = {
    "observed": False,
    "per_event_timing_proven": False,
    "soundlist_event_import_allowed": False,
}
A12_HOLDOUT_EXPECTED = [
    ("A12-H1", "event-ID dispatch into SoundLib calls", "blocked"),
    ("A12-H2", "CoAudio to SoundLib routing", "hypothesis_only"),
    ("A12-H3", "event timing, coalescing, fades and A/V sync", "hypothesis_only"),
]
A12_SOURCE_TOKENS = [
    "FUN_100039e0",
    "FUN_10002270",
    "FUN_10002400",
    "FUN_10003b70",
    "FUN_10003d60",
    "loopFlag!=0 ? 0 : 1",
    "AIL_set_stream_loop_count(stream, 0)",
    "returns 0 on success, 7",
    "accepts 0..1",
    "out-of-range value is not stored but the debug string is still emitted",
    "v < 0.0 or v > 1.0",
    "0 <= min <= max",
    "AIL_set_3D_sample_distances(handle, max, min)",
    "1675 SNDIDX rows",
    "5844 #SOUNDNUM references",
    "399 unique IDs",
    "named 757",
    "null placeholder 918",
    "missing 267",
    "488 by path",
    "2 by basename",
    "490 resolved",
    "476 wav/14 mp3",
]


def verify_a12_dlls(item, source, root: Path) -> None:
    by_name = {Path(d["path"]).name: d for d in source["dlls"]}
    check(len(item["source_dlls"]) == len(by_name) == 3, "A12: source DLL count drift")
    seen = set()
    for record in item["source_dlls"]:
        name = record["name"]
        check(name in by_name, f"A12: unknown source DLL {name}")
        check(name not in seen, f"A12: duplicate source DLL {name}")
        seen.add(name)
        dll = by_name[name]
        check(record["sha256"] == dll["sha256"], f"A12: DLL digest drift for {name}")
        path = Path(dll["path"])
        check(path.is_file(), f"A12: source DLL missing on disk: {path}")
        check(file_sha(path) == record["sha256"], f"A12: actual DLL sha256 drift for {name}")


def validate_a12(item, source) -> None:
    common(item, source, "A12")
    check(item["claim_level"] == "static_only", "A12: claim_level must remain static_only")
    check(source["status"] == "verified", "A12: evidence status drift")
    check(item["runtime_audio_observed"] is False, "A12: runtime_audio_observed must remain false")
    check(item["soundlist_event_import_allowed"] is False, "A12: soundlist_event_import_allowed must remain false")
    subtasks = {s["id"]: s["status"] for s in source["subtasks"]}
    check(subtasks.get("A12-loop-volume-distance") == "verified", "A12: verified loop/volume/distance subtask drift")
    check(subtasks.get("A12-event-id-binding") == "blocked", "A12: blocked event-ID subtask drift")
    check(subtasks.get("A12-event-timing") == "hypothesis_only", "A12: timing subtask drift")
    for field, expected in (
        ("object_layout", A12_LAYOUT_EXPECTED),
        ("loop", A12_LOOP_EXPECTED),
        ("volume", A12_VOLUME_EXPECTED),
        ("distance", A12_DISTANCE_EXPECTED),
        ("event_mapping", A12_EVENT_EXPECTED),
        ("timing", A12_TIMING_EXPECTED),
        ("runtime_audio", A12_RUNTIME_EXPECTED),
    ):
        check(same_json(item[field], expected), f"A12: {field} drift")
    evidence_text = canonical(
        {
            "conclusion": source.get("conclusion", ""),
            "consumer_semantics": source.get("consumer_semantics", {}),
        }
    )
    for token in A12_SOURCE_TOKENS:
        check(token in evidence_text, f"A12: evidence token missing: {token!r}")
    check(len(item["holdout"]) == len(A12_HOLDOUT_EXPECTED), "A12: holdout count drift")
    for hold, (hid, subject, status) in zip(item["holdout"], A12_HOLDOUT_EXPECTED):
        check(hold["id"] == hid and hold["subject"] == subject and hold["status"] == status, f"A12: holdout {hid} drift")
        check(hold["runtime_admitted"] is False, f"A12: holdout {hid} admitted to runtime")
    check_vectors(item, source, "A12")


VALIDATORS = {"C03": validate_c03, "A12": validate_a12}


def validate_semantics(contract: dict, sources: dict, only=None, root: Path = ROOT) -> None:
    gaps = (only,) if only else GAPS
    for gap in gaps:
        VALIDATORS[gap](contract["contracts"][gap], sources[gap])
    if "A12" in gaps:
        verify_a12_dlls(contract["contracts"]["A12"], sources["A12"], root)


def negative_checks(contract: dict, schema: dict, sources: dict) -> int:
    cases = [
        ("phase drift", lambda c: c.__setitem__("phase", "P0-06")),
        ("C03 field names promoted", lambda c: c["contracts"]["C03"]["ue_import_policy"].__setitem__("column_identity_proven", True)),
        ("C03 DataTable/UPDA allowed", lambda c: c["contracts"]["C03"]["ue_import_policy"].__setitem__("datatable_generation_allowed", True)),
        ("C03 column_names_proven promoted", lambda c: c["contracts"]["C03"]["ue_import_policy"].__setitem__("column_names_proven", True)),
        ("C03 named gameplay table claimed", lambda c: c["contracts"]["C03"].__setitem__("claim_level", "named_gameplay_columns")),
        ("C03 consumer binding claimed", lambda c: c["contracts"]["C03"]["ue_import_policy"].__setitem__("gameplay_semantics_proven", True)),
        ("C03 holdout promoted to verified", lambda c: c["contracts"]["C03"]["holdout"][0].__setitem__("status", "verified")),
        ("C03 evidence sha tampered", lambda c: c["contracts"]["C03"]["evidence"].__setitem__("sha256", "0" * 64)),
        ("A12 loop true mapped once", lambda c: c["contracts"]["A12"]["loop"]["3d_nonzero_flag"].__setitem__("ail_loop_count", 1)),
        ("A12 BGM changed to once", lambda c: c["contracts"]["A12"]["loop"].__setitem__("bgm_stream_loop_count", 1)),
        ("A12 out-of-range volume stored", lambda c: c["contracts"]["A12"]["volume"].__setitem__("bgm_out_of_range_stored", True)),
        ("A12 distance min>max accepted", lambda c: c["contracts"]["A12"]["distance"].__setitem__("requires_min_le_max", False)),
        ("A12 event mapping promoted", lambda c: c["contracts"]["A12"]["event_mapping"].__setitem__("status", "verified")),
        ("A12 timing promoted", lambda c: c["contracts"]["A12"]["timing"].__setitem__("status", "verified")),
        ("A12 runtime/UE import promoted", lambda c: c["contracts"]["A12"]["runtime_audio"].__setitem__("observed", True)),
        ("A12 SoundList event import allowed", lambda c: c["contracts"]["A12"].__setitem__("soundlist_event_import_allowed", True)),
        ("A12 holdout promoted to verified", lambda c: c["contracts"]["A12"]["holdout"][0].__setitem__("status", "verified")),
        ("A12 evidence sha tampered", lambda c: c["contracts"]["A12"]["evidence"].__setitem__("sha256", "1" * 64)),
    ]
    check(len(cases) == 18, "negative case count must be 18")
    for label, mutate in cases:
        candidate = copy.deepcopy(contract)
        mutate(candidate)
        try:
            validate_schema(candidate, schema, schema)
            verify_sources(candidate, ROOT)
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
        check(contract["phase"] == "P0-07", "phase drift")
        check(set(contract["contracts"]) == set(GAPS), "contract gap set drift")
        sources = verify_sources(contract, ROOT)
        if args.gap:
            validate_semantics(contract, sources, args.gap)
            if args.gap == "C03":
                print("BIN_STAGING_AUDIO_CONTRACT: PASS C03 (staging_only; 110_table_shapes; no_column_identity_or_gameplay_import)")
            else:
                print("BIN_STAGING_AUDIO_CONTRACT: PASS A12 (static_only; soundlib_loop_volume_distance; event_mapping_blocked_and_timing_hypothesis_only)")
        else:
            validate_semantics(contract, sources)
            rejected = negative_checks(contract, schema, sources)
            print(f"BIN_STAGING_AUDIO_CONTRACT: SELF-TEST {rejected} false promotions rejected")
            print("BIN_STAGING_AUDIO_CONTRACT: PASS (2 contracts; false-promotion negatives rejected)")
        return 0
    except ContractError as exc:
        print(f"BIN_STAGING_AUDIO_CONTRACT: FAIL {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
