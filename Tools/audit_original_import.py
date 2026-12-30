#!/usr/bin/env python3
"""Read-only P1 original-client import audit.

At LXJ-708 (P1-01) this checks the frozen source manifest only: schema closure,
C01 evidence hash, selected clean roots, fixed-source byte sizes and SHA-256
digests, CHX declarations, and fail-closed candidate exclusions. It never
imports assets, writes files, runs the original client, or uses the network.
--phase P1 is reserved for the full P1-06 acceptance gate.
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
DEFAULT_MANIFEST = ROOT / "Assets" / "OriginalClient" / "manifests" / "source-manifest.json"
DEFAULT_SCHEMA = ROOT / "Assets" / "OriginalClient" / "manifests" / "source-manifest.schema.json"
CONTRACT_REL = "Docs/recon/consumer-contracts.json"
STUDY_ROOT = Path("C:/Users/tk/Desktop/moxiang-study")
EXPECTED_CANDIDATES = {"extracted/monster/boss_mob01.dds"}
NEGATIVE_CASE_COUNT = 15


class AuditError(ValueError):
    pass


def fail(message: str) -> None:
    raise AuditError(message)


def check(condition: bool, message: str) -> None:
    if not condition:
        fail(message)


def load_json(path: Path):
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"{path}: {exc}")


def sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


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


def resolve_ref(root, ref: str):
    check(isinstance(ref, str) and ref.startswith("#/"), f"unsupported schema $ref {ref!r}")
    node = root
    for token in ref[2:].split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        check(isinstance(node, dict) and token in node, f"unresolved schema $ref {ref!r}")
        node = node[token]
    return node


def validate_schema(node, schema, root, path: str = "$") -> None:
    """Validate the closed JSON-Schema subset used by the source manifest schema."""
    if not isinstance(schema, dict):
        fail(f"schema {path}: schema node is not an object")
    if "$ref" in schema:
        validate_schema(node, resolve_ref(root, schema["$ref"]), root, path)
        return
    for meta in ("$schema", "$id", "title", "description"):
        if meta in schema:
            check(isinstance(schema[meta], str), "schema metadata is malformed")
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
                validate_schema(value, properties[key], root, f"{path}.{key}")
            elif extra is False:
                fail(f"schema {path}.{key}: unexpected property")
            elif isinstance(extra, dict):
                validate_schema(value, extra, root, f"{path}.{key}")
    if isinstance(node, list):
        items = schema.get("items")
        if items is not None:
            for index, value in enumerate(node):
                validate_schema(value, items, root, f"{path}[{index}]")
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


def parse_chx(path: Path) -> dict:
    raw = path.read_bytes()
    try:
        text = raw.decode("gbk")
    except UnicodeDecodeError as exc:
        fail(f"{path}: CHX is not GBK-decodable: {exc}")
    mod_count = None
    mod_names: list[str] = []
    motion_counts: list[int] = []
    motion_refs: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        upper = line.upper()
        if upper.startswith("*MOD_FILE_NUM"):
            match = re.search(r"(\d+)\s*$", line)
            check(match is not None, f"{path}: malformed *MOD_FILE_NUM")
            check(mod_count is None, f"{path}: duplicate *MOD_FILE_NUM")
            mod_count = int(match.group(1))
        elif upper.startswith("*MOD_FILE_NAME"):
            parts = line.split(None, 1)
            check(len(parts) == 2, f"{path}: malformed *MOD_FILE_NAME")
            mod_names.append(parts[1].strip())
        elif upper.startswith("*MOTION_NUM"):
            match = re.search(r"(\d+)\s*$", line)
            check(match is not None, f"{path}: malformed *MOTION_NUM")
            motion_counts.append(int(match.group(1)))
        elif upper.startswith("*"):
            fail(f"{path}: unsupported CHX tag {line!r}")
        elif upper.endswith(".ANM") and "/" not in line and "\\" not in line:
            motion_refs.append(line)
        else:
            fail(f"{path}: unsupported CHX declaration {line!r}")
    check(mod_count is not None, f"{path}: missing *MOD_FILE_NUM")
    check(mod_count == len(mod_names), f"{path}: *MOD_FILE_NUM does not match *MOD_FILE_NAME count")
    check(sum(motion_counts) == len(motion_refs), f"{path}: *MOTION_NUM does not match ANM declarations")
    return {
        "mod_file_count": mod_count,
        "motion_ref_count": sum(motion_counts),
        "unique_anm_count": len({Path(name).name.lower() for name in motion_refs}),
        "declared_mod_names": mod_names,
        "declared_motion_refs": motion_refs,
        "text": text,
    }


def safe_source_path(logical: str, study_root: Path) -> Path:
    check(isinstance(logical, str) and logical.startswith("extracted/"), f"source path outside extracted/: {logical!r}")
    path = (study_root / logical).resolve()
    check(path.is_relative_to(study_root.resolve()), f"source path escapes fixed source root: {logical}")
    check(path.is_file(), f"fixed source file missing: {logical}")
    return path


def validate_manifest(manifest: dict, schema: dict, contract_path: Path, study_root: Path = STUDY_ROOT) -> dict:
    validate_schema(manifest, schema, schema)
    check(manifest["schema_version"] == 1, "schema_version drift")
    check(manifest["manifest_id"] == "p1-source-manifest-v1", "manifest_id drift")
    check(manifest["phase"] == "P1", "phase drift")
    check(manifest["card"] == "LXJ-708", "card drift")
    check(manifest["fixed_source_only"] is True, "fixed_source_only must be true")
    check(manifest["source_root"] == str(study_root).replace("\\", "/"), "source_root drift")
    policy = manifest["batch_policy"]
    check(policy["pilot_max_ue_assets"] == 12, "pilot limit must be 12")
    check(policy["headless_full_import_required"] is True, "headless full import must be required")
    check(policy["fail_closed"] is True, "batch policy must be fail-closed")
    check(policy["placeholder_or_self_made_allowed"] is False, "self-made replacement must be forbidden")
    check(policy["original_client_execution_allowed"] is False, "original client execution must be forbidden")
    check(policy["network_allowed"] is False, "network must be forbidden")

    contract_source = manifest["contract_source"]
    check(contract_source["path"] == CONTRACT_REL, "contract source path drift")
    check(contract_path.is_file(), f"contract source missing: {CONTRACT_REL}")
    check(contract_source["sha256"] == sha256_path(contract_path), "contract source sha256 drift")
    contract = load_json(contract_path)
    check(contract.get("contract_set") == "P0-consumer-contracts", "contract_set drift")
    c01 = contract.get("contracts", {}).get("C01")
    check(isinstance(c01, dict), "contract C01 missing")
    roots_by_id = {row.get("root"): row for row in c01.get("roots", [])}
    sets_by_root = {row.get("root"): row for row in c01.get("verified_identity_sets", [])}
    clean_roots = {
        root_id
        for root_id, row in roots_by_id.items()
        if row.get("status") == "verified"
        and row.get("identity_resolution_complete") is True
        and row.get("admitted_for_import") is True
        and row.get("unresolved_or_ambiguous_occurrences") == 0
        and row.get("root_hash_verified_against_manifest") is True
        and row.get("extracted_file_hash_failures") == []
        and root_id in sets_by_root
    }
    check(len(clean_roots) == 2, "C01 clean-root set drift")

    samples = manifest["samples"]
    sample_ids = [sample["sample_id"] for sample in samples]
    check(len(sample_ids) == len(set(sample_ids)), "duplicate sample_id")
    check(set(sample_ids) == {"boss01", "m_donew"}, "selected samples must be boss01 and m_donew")
    all_paths: list[str] = []
    formal_roots: set[str] = set()
    chx_texts: dict[str, str] = {}

    for sample in samples:
        sid = sample["sample_id"]
        check(sample["root_identity"] in clean_roots, f"{sid}: root is not a C01 verified clean root")
        formal_roots.add(sample["root_identity"])
        check(sample["root_path"].lower().endswith(".chx"), f"{sid}: root_path is not CHX")
        check(Path(sample["root_path"]).stem.lower() == sid.lower(), f"{sid}: sample_id/root_path mismatch")
        check(sample["proposed_ue_root"] == f"/Game/OriginalClient/{sample['domain']}/{sid}/",
              f"{sid}: proposed_ue_root is not isolated under the sample namespace")
        check(sample["evidence_grade"] == "static_identity_verified", f"{sid}: evidence grade drift")
        check(sample["evidence_refs"] == ["C01"], f"{sid}: evidence refs drift")
        check(sample["formal_identity_admitted"] is True, f"{sid}: sample is not admitted")
        files = sample["files"]
        root_files = [item for item in files if item["role"] == "root_chx"]
        check(len(root_files) == 1, f"{sid}: exactly one root_chx required")
        root_file = root_files[0]
        check(root_file["path"] == sample["root_path"], f"{sid}: root_path does not match root_chx file")
        check(root_file["identity"] == sample["root_identity"], f"{sid}: root_identity does not match root_chx file")
        chx = parse_chx(safe_source_path(sample["root_path"], study_root))
        chx_texts[sid] = chx["text"]

        contract_set = sets_by_root[sample["root_identity"]]
        contract_by_path = {item["logical_path"]: item for item in contract_set["files"]}
        manifest_by_path = {item["path"]: item for item in files}
        check(len(manifest_by_path) == len(files), f"{sid}: duplicate formal source path")
        check(set(manifest_by_path) == set(contract_by_path), f"{sid}: source file set differs from C01 verified closure")
        root_state = roots_by_id[sample["root_identity"]]
        check(root_state.get("reachable_identity_count") == len(files), f"{sid}: C01 reachable count differs from manifest")

        for logical, item in manifest_by_path.items():
            contract_item = contract_by_path[logical]
            check(item["identity"] == contract_item["identity"], f"{sid}: identity drift for {logical}")
            check(item["byte_size"] == contract_item["size"], f"{sid}: byte_size differs from contract for {logical}")
            check(item["sha256"] == contract_item["sha256"], f"{sid}: sha256 differs from contract for {logical}")
            check(item["format"] == Path(logical).suffix.lower().lstrip("."), f"{sid}: format differs from suffix for {logical}")
            expected_role = {"chx": "root_chx", "mod": "mod", "anm": "anm"}[item["format"]]
            check(item["role"] == expected_role, f"{sid}: role differs from format for {logical}")
            check(item["evidence_grade"] == "static_identity_verified", f"{sid}: evidence grade drift for {logical}")
            check(item["evidence_refs"] == ["C01"], f"{sid}: evidence refs drift for {logical}")
            check(item["formal_identity_admitted"] is True, f"{sid}: formal identity admission drift for {logical}")
            source = safe_source_path(logical, study_root)
            check(source.stat().st_size == item["byte_size"], f"{sid}: fixed-source byte size mismatch for {logical}")
            check(sha256_path(source) == item["sha256"], f"{sid}: fixed-source sha256 mismatch for {logical}")
            all_paths.append(logical)

        actual_mods = sorted(Path(path).name.lower() for path in manifest_by_path if path.lower().endswith(".mod"))
        actual_anms = sorted(Path(path).name.lower() for path in manifest_by_path if path.lower().endswith(".anm"))
        declared_mods = sorted({name.lower() for name in chx["declared_mod_names"]})
        declared_anms = sorted({Path(name).name.lower() for name in chx["declared_motion_refs"]})
        check(declared_mods == actual_mods, f"{sid}: CHX MOD declarations do not equal the closure")
        check(declared_anms == actual_anms, f"{sid}: CHX ANM declarations do not equal the closure")
        closure = sample["chx_closure"]
        for key in ("mod_file_count", "motion_ref_count", "unique_anm_count",
                    "declared_mod_names", "declared_motion_refs"):
            check(same_json(closure[key], chx[key]), f"{sid}: chx_closure.{key} drift")
        check(closure["status"] == "verified", f"{sid}: chx_closure status drift")

    check(formal_roots == clean_roots, "manifest does not cover exactly the C01 verified clean roots")

    candidates = manifest["candidates_excluded"]
    candidate_paths = [item["path"] for item in candidates]
    check(len(candidate_paths) == len(set(candidate_paths)), "duplicate candidate path")
    check(EXPECTED_CANDIDATES.issubset(set(candidate_paths)), "known candidate-only DDS was silently omitted")
    for candidate in candidates:
        path = candidate["path"]
        check(path not in all_paths, f"candidate path is also formally admitted: {path}")
        check(candidate["format"] == "dds", f"non-DDS candidate not permitted: {path}")
        check(candidate["evidence_grade"] == "candidate_only", f"candidate evidence grade drift: {path}")
        check(candidate["formal_identity_admitted"] is False, f"candidate formally admitted: {path}")
        check(candidate["declared_in_chx"] is False, f"candidate claims CHX declaration: {path}")
        check(candidate["near_sample"] in set(sample_ids), f"candidate near_sample unknown: {path}")
        check(Path(path).name.lower() not in chx_texts[candidate["near_sample"]].lower(),
              f"candidate appears in CHX text: {path}")
        source = safe_source_path(path, study_root)
        check(source.stat().st_size == candidate["byte_size"], f"candidate byte_size mismatch: {path}")
        check(sha256_path(source) == candidate["sha256"], f"candidate sha256 mismatch: {path}")

    check(len(set(all_paths + candidate_paths)) == len(all_paths) + len(candidate_paths), "source path reused globally")
    for sample in samples:
        declared_candidates = [item["path"] for item in candidates if item["near_sample"] == sample["sample_id"]]
        check(set(sample["candidate_only_paths"]) == set(declared_candidates), f"{sample['sample_id']}: candidate_only_paths drift")
        check(len(sample["candidate_only_paths"]) == len(set(sample["candidate_only_paths"])),
              f"{sample['sample_id']}: duplicate candidate_only_paths")

    counts = manifest["counts"]
    check(counts["samples"] == len(samples), "counts.samples drift")
    check(counts["verified_source_files"] == len(all_paths), "counts.verified_source_files drift")
    check(counts["candidate_only_files"] == len(candidates), "counts.candidate_only_files drift")
    check(counts["unresolved_references"] == 0, "counts.unresolved_references must be 0")
    check(manifest["unresolved_references"] == [], "unresolved_references must be empty for a frozen manifest")
    return {"sources": len(all_paths), "roots": len(samples), "candidate_only": len(candidates), "unresolved": 0}


def find_sample(manifest: dict, sample_id: str) -> dict:
    return next(sample for sample in manifest["samples"] if sample["sample_id"] == sample_id)


def find_file(manifest: dict, sample_id: str, suffix: str) -> dict:
    return next(item for item in find_sample(manifest, sample_id)["files"] if item["path"].endswith(suffix))


def negative_checks(manifest: dict, schema: dict, contract_path: Path) -> int:
    cases = [
        ("phase drift", lambda m: m.__setitem__("phase", "P0")),
        ("fixed-source-only removed", lambda m: m.__setitem__("fixed_source_only", False)),
        ("candidate formally admitted", lambda m: m["candidates_excluded"][0].__setitem__("formal_identity_admitted", True)),
        ("candidate evidence promoted", lambda m: m["candidates_excluded"][0].__setitem__("evidence_grade", "static_identity_verified")),
        ("candidate un-excluded", lambda m: m["candidates_excluded"][0].__setitem__("declared_in_chx", True)),
        ("formal evidence downgraded", lambda m: find_file(m, "boss01", "boss_01.mod").__setitem__("evidence_grade", "candidate_only")),
        ("unknown file field added", lambda m: find_file(m, "boss01", "boss01.chx").__setitem__("note", "unadmitted")),
        ("root sha tampered", lambda m: find_file(m, "boss01", "boss01.chx").__setitem__("sha256", "0" * 64)),
        ("byte size tampered", lambda m: find_file(m, "m_donew", "m_donew.mod").__setitem__("byte_size", 21265)),
        ("role mismatched", lambda m: find_file(m, "boss01", "boss_01.mod").__setitem__("role", "anm")),
        ("duplicate formal file", lambda m: find_sample(m, "boss01")["files"].append(copy.deepcopy(find_file(m, "boss01", "boss01.chx"))) ),
        ("missing ANM file", lambda m: find_sample(m, "boss01").__setitem__("files", [item for item in find_sample(m, "boss01")["files"] if not item["path"].endswith("boss01_turn.anm")]) ),
        ("CHX motion count tampered", lambda m: find_sample(m, "boss01")["chx_closure"].__setitem__("motion_ref_count", 21)),
        ("known candidate silently omitted", lambda m: (m.__setitem__("candidates_excluded", []), m["counts"].__setitem__("candidate_only_files", 0), [sample.__setitem__("candidate_only_paths", []) for sample in m["samples"]])),
        ("sample namespace wrong domain", lambda m: find_sample(m, "boss01").__setitem__("proposed_ue_root", "/Game/OriginalClient/character/boss01/")),
    ]
    check(len(cases) == NEGATIVE_CASE_COUNT, f"negative case count must be {NEGATIVE_CASE_COUNT}")
    for label, mutate in cases:
        candidate = copy.deepcopy(manifest)
        mutate(candidate)
        try:
            validate_manifest(candidate, schema, contract_path)
        except AuditError:
            continue
        fail(f"negative case accepted: {label}")
    return len(cases)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--manifest-only", action="store_true", help="validate the frozen source manifest (LXJ-708)")
    group.add_argument("--phase", choices=["P1"], help="reserved for the full P1-06 acceptance gate")
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.phase:
        try:
            manifest = load_json(args.manifest)
            schema = load_json(args.schema)
            validate_manifest(manifest, schema, ROOT / CONTRACT_REL)
            import_dir = Path(__file__).resolve().parent / "original_import"
            if str(import_dir) not in sys.path:
                sys.path.insert(0, str(import_dir))
            import stage_gate_p1
            facts, errors, rejected, selftest_failures = stage_gate_p1.run(
                ROOT, manifest=manifest, manifest_schema=schema
            )
        except AuditError as exc:
            print(f"ORIGINAL_IMPORT_P1: FAIL {exc}")
            return 1
        except Exception as exc:
            print(f"ORIGINAL_IMPORT_P1: FAIL stage gate error: {exc}")
            return 1
        if selftest_failures:
            for item in selftest_failures:
                print(f"ORIGINAL_IMPORT_P1: SELFTEST FAIL {item}")
            return 1
        print(f"ORIGINAL_IMPORT_P1: SELF-TEST {rejected} false promotions rejected")
        if errors:
            for item in errors:
                print(f"ORIGINAL_IMPORT_P1: FAIL {item}")
            return 1
        if args.strict:
            strict_ok = (
                facts["sources"] == 21
                and facts["roots"] == 2
                and facts["candidate_only"] == 1
                and facts["unresolved"] == 0
                and facts["imported"] == 7
                and facts["deterministic"] == "2/2"
                and facts["unproven_formal_assets"] == 0
                and facts["placeholder_refs"] == 0
                and facts["boss01_regression"] == "pass"
            )
            if not strict_ok:
                print("ORIGINAL_IMPORT_P1: FAIL strict acceptance conditions not met: "
                      + json.dumps(facts, sort_keys=True))
                return 1
        print(stage_gate_p1.summary_line(facts))
        return 0
    try:
        manifest = load_json(args.manifest)
        schema = load_json(args.schema)
        contract_path = ROOT / CONTRACT_REL
        facts = validate_manifest(manifest, schema, contract_path)
        rejected = negative_checks(manifest, schema, contract_path)
        print(f"ORIGINAL_IMPORT_P1: MANIFEST PASS sources={facts['sources']} roots={facts['roots']} candidate_only={facts['candidate_only']} unresolved={facts['unresolved']}")
        print(f"ORIGINAL_IMPORT_P1: SELF-TEST {rejected} false promotions rejected")
        return 0
    except AuditError as exc:
        print(f"ORIGINAL_IMPORT_P1: FAIL {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
