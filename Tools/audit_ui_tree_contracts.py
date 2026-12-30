#!/usr/bin/env python
"""Read-only audit for P0-09 UI tree boundaries and C02 residual contracts.

The audit validates the closed JSON schema, recomputes every frozen input and
DLL hash, aligns A11/C02 statuses with the source files, enforces explicit
holdouts and ui_staging boundaries, and rejects false promotions. It never
launches the original client, Unreal Editor, or the network.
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
CONTRACT = ROOT / "Docs/recon/ui-tree-contracts.json"
SCHEMA = ROOT / "Docs/recon/ui-tree-contracts.schema.json"
STUDY_CLIENT = Path(r"C:\Users\tk\Desktop\moxiang-study\client")
PREFIX = "UI_TREE_CONTRACT:"

DLLS = ("SS3DRendererForMuk.dll", "SS3DGeometryForMuk.dll")
EXPECTED = {
    "A11-C1": ("verified", "verified"),
    "A11-C2": ("verified", "verified"),
    "A11-C3": ("verified", "verified"),
    "A11-C4": ("hypothesis_only", "hypothesis_only"),
    "A11-C5": ("verified", "verified"),
    "A11-C6": ("hypothesis_only", "hypothesis_only"),
    "A11-C7": ("blocked", "blocked"),
    "C02-UI-WIDGETS": ("blocked", "blocked"),
    "C02-PET-BINDING": ("blocked", "blocked"),
    "C02-MAP-UI": ("partial", "blocked"),
}
EXPECTED_HOLDOUTS = {
    "H-UI-RECT": ("A11-C4", "hypothesis_only"),
    "H-UI-ANCHOR": ("A11-C4", "hypothesis_only"),
    "H-UI-NINESLICE": ("A11-C4", "hypothesis_only"),
    "H-UI-TEXT-MAP": ("A11-C3", "hypothesis_only"),
    "H-UI-FONT-MAP": ("A11-C3", "hypothesis_only"),
    "H-UI-PIXFMT": ("A11-C6", "hypothesis_only"),
    "H-UI-LAYER": ("A11-C7", "blocked"),
    "H-UI-CLIP": ("A11-C7", "blocked"),
    "H-UI-EVENTS": ("A11-C7", "blocked"),
    "H-C02-UI-WIDGET": ("C02-UI-WIDGETS", "blocked"),
    "H-C02-PET": ("C02-PET-BINDING", "blocked"),
    "H-C02-MAP-UI": ("C02-MAP-UI", "blocked"),
}
EXPECTED_HOLDOUT_LINKS = {
    "A11-C1": set(),
    "A11-C2": set(),
    "A11-C3": {"H-UI-TEXT-MAP", "H-UI-FONT-MAP"},
    "A11-C4": {"H-UI-RECT", "H-UI-ANCHOR", "H-UI-NINESLICE"},
    "A11-C5": set(),
    "A11-C6": {"H-UI-PIXFMT"},
    "A11-C7": {"H-UI-LAYER", "H-UI-CLIP", "H-UI-EVENTS"},
    "C02-UI-WIDGETS": {"H-C02-UI-WIDGET"},
    "C02-PET-BINDING": {"H-C02-PET"},
    "C02-MAP-UI": {"H-C02-MAP-UI"},
}
EXPECTED_ALLOWED = {
    "interface_script_payload_decode_status",
    "interface_script_charset_distribution",
    "interface_script_block_counts",
    "interface_script_property_counts",
    "interface_script_text_id_candidates",
    "renderer_font_cache_api_evidence",
}
EXPECTED_NOT_ADMITTED = {
    "widget_rectangle_pixels_relative_to_parent",
    "anchor_selector_semantics",
    "nine_slice_layout",
    "z_order_and_modal_layering",
    "child_clipping",
    "input_event_dispatch",
    "font_index_to_logfonta_mapping",
    "text_id_to_display_text_mapping",
    "runtime_pixel_format",
    "pet_component_action_binding",
    "map_ui_runtime_placement",
}
REQUIRED_TOKENS = {
    "A11-C1": ("220/220", "15042016"),
    "A11-C2": ("227", "9405", "cp949 191"),
    "A11-C3": ("225", "6069", "1459"),
    "A11-C4": ("not proven", "no UI layout engine"),
    "A11-C5": ("0x6400dc50", "0x640259a5", "CreateFontCache"),
    "A11-C6": ("0x15", "candidate"),
    "A11-C7": ("blocked", "not located"),
    "C02-UI-WIDGETS": ("blocked", "877"),
    "C02-PET-BINDING": ("55", "blocked"),
    "C02-MAP-UI": ("26", "9", "not established"),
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
        if schema.get("uniqueItems") and len(value) != len({json.dumps(x, sort_keys=True) for x in value}):
            errors.append(f"{path}: items are not unique")
        if "items" in schema:
            for i, item in enumerate(value):
                errors.extend(schema_errors(item, schema["items"], root, f"{path}[{i}]"))
    if isinstance(value, dict):
        for key in schema.get("required", []):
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
    if contract.get("runtime_admitted") is not False:
        errors.append("top-level runtime_admitted must be false")
    if contract.get("claim_level") != "static_only":
        errors.append("claim_level must be static_only")

    # Input evidence files are frozen and must hash byte-for-byte.
    inputs = contract.get("input_sha256", {})
    for name, entry in inputs.items():
        if not isinstance(entry, dict):
            continue
        rel = entry.get("path", "")
        if not str(rel).startswith("Docs/recon/"):
            errors.append(f"input {name}: path must stay under Docs/recon")
            continue
        target = root / rel
        if not target.is_file():
            errors.append(f"input {name}: file missing: {rel}")
        elif entry.get("sha256") != sha256(target):
            errors.append(f"input {name}: sha mismatch: {rel}")

    # Fixed original DLL hashes.
    for dll in DLLS:
        actual = STUDY_CLIENT / dll
        if not actual.is_file():
            errors.append(f"DLL missing: {actual}")
            continue
        if contract.get("dll_sha256", {}).get(dll) != sha256(actual):
            errors.append(f"DLL sha mismatch: {dll}")

    a11 = c02 = None
    a11_path = root / inputs.get("a11", {}).get("path", "Docs/recon/a11.json")
    c02_path = root / inputs.get("c02", {}).get("path", "Docs/recon/c-c02.json")
    if a11_path.is_file():
        a11 = load_json(a11_path)
    if c02_path.is_file():
        c02 = load_json(c02_path)

    subs = contract.get("subsystems", {})
    if a11 is not None:
        sub = subs.get("A11", {})
        if sub.get("source_path") != inputs.get("a11", {}).get("path"):
            errors.append("A11 subsystem source_path mismatch")
        if sub.get("source_status") != a11.get("status"):
            errors.append("A11 subsystem source_status disagrees with frozen source")
        if sub.get("residual_status") != "hypothesis_only":
            errors.append("A11 residual_status must stay hypothesis_only")
        a11_claims = {c.get("id"): c for c in a11.get("claims", []) if isinstance(c, dict)}
        for cid in ("A11-C1", "A11-C2", "A11-C3", "A11-C4", "A11-C5", "A11-C6", "A11-C7"):
            claim = next((c for c in contract.get("claims", []) if c.get("id") == cid), None)
            src = a11_claims.get(cid)
            if not src:
                errors.append(f"{cid}: missing in frozen A11")
                continue
            if not claim or claim.get("source_status") != src.get("status"):
                errors.append(f"{cid}: source_status disagrees with frozen A11 claim")
    if c02 is not None:
        sub = subs.get("C02", {})
        if sub.get("source_path") != inputs.get("c02", {}).get("path"):
            errors.append("C02 subsystem source_path mismatch")
        if sub.get("source_status") != c02.get("status"):
            errors.append("C02 subsystem source_status disagrees with frozen source")
        if sub.get("residual_status") != "blocked":
            errors.append("C02 residual_status must stay blocked")
        ui = c02.get("ui_widget_semantics", {})
        pet = c02.get("pet_components", {})
        claim = next((c for c in contract.get("claims", []) if c.get("id") == "C02-UI-WIDGETS"), None)
        if not claim or claim.get("source_status") != ui.get("status"):
            errors.append("C02-UI-WIDGETS source_status disagrees with frozen ui_widget_semantics")
        claim = next((c for c in contract.get("claims", []) if c.get("id") == "C02-PET-BINDING"), None)
        if not claim or claim.get("source_status") != pet.get("status"):
            errors.append("C02-PET-BINDING source_status disagrees with frozen pet_components")
        claim = next((c for c in contract.get("claims", []) if c.get("id") == "C02-MAP-UI"), None)
        if not claim or claim.get("source_status") != c02.get("status"):
            errors.append("C02-MAP-UI source_status disagrees with frozen C02 partial status")

    claims = contract.get("claims", [])
    ids = [c.get("id") for c in claims if isinstance(c, dict)]
    if len(ids) != len(set(ids)):
        errors.append("duplicate claim ids")
    if set(ids) != set(EXPECTED):
        errors.append("claim id set differs from approved A11+C02 residual set")
    for claim in claims:
        if not isinstance(claim, dict):
            continue
        cid = claim.get("id")
        expected = EXPECTED.get(cid)
        if expected and (claim.get("source_status"), claim.get("status")) != expected:
            errors.append(f"{cid}: unapproved status transition")
        status = claim.get("status")
        if status not in STATUSES:
            errors.append(f"{cid}: invalid status")
        evidence = claim.get("evidence", [])
        if status == "verified" and not evidence:
            errors.append(f"{cid}: verified claim has no evidence")
        joined = ""
        for ev in evidence:
            if not isinstance(ev, dict):
                errors.append(f"{cid}: evidence entry is not an object")
                continue
            artifact = str(ev.get("artifact", ""))
            if not artifact.startswith("Docs/recon/"):
                errors.append(f"{cid}: evidence artifact must stay under Docs/recon")
            elif not (root / artifact).is_file():
                errors.append(f"{cid}: evidence artifact missing: {artifact}")
            if not str(ev.get("locator", "")).strip():
                errors.append(f"{cid}: evidence locator empty")
            if len(str(ev.get("excerpt", "")).strip()) < 8:
                errors.append(f"{cid}: evidence excerpt too short")
            joined += " " + str(ev.get("locator", "")) + " " + str(ev.get("excerpt", ""))
        for token in REQUIRED_TOKENS.get(cid, ()):
            if token not in joined:
                errors.append(f"{cid}: missing required evidence token {token!r}")
        links = claim.get("holdout", [])
        if len(links) != len(set(links)):
            errors.append(f"{cid}: duplicate holdout link")
        if set(links) != EXPECTED_HOLDOUT_LINKS.get(cid, set()):
            errors.append(f"{cid}: holdout links differ from explicit residual set")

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

    staging = contract.get("ui_staging", {})
    allowed = staging.get("allowed_fields", [])
    not_admitted = staging.get("not_admitted_fields", [])
    if len(allowed) != len(set(allowed)) or set(allowed) != EXPECTED_ALLOWED:
        errors.append("ui_staging.allowed_fields differs from approved static-only fields")
    if len(not_admitted) != len(set(not_admitted)) or set(not_admitted) != EXPECTED_NOT_ADMITTED:
        errors.append("ui_staging.not_admitted_fields differs from explicit unproven set")
    if set(allowed) & set(not_admitted):
        errors.append("ui_staging allowed/not_admitted overlap")
    if not contract.get("next_probes"):
        errors.append("next_probes must name concrete open probes")
    return errors


def negative_cases(contract):
    cases = []
    c = copy.deepcopy(contract)
    next(x for x in c["claims"] if x["id"] == "A11-C4")["status"] = "verified"
    cases.append(("promote unproven widget geometry/anchor/nine-slice", c))
    c = copy.deepcopy(contract)
    next(x for x in c["claims"] if x["id"] == "A11-C7")["status"] = "verified"
    cases.append(("promote blocked layering/clipping/events", c))
    c = copy.deepcopy(contract)
    next(x for x in c["claims"] if x["id"] == "C02-UI-WIDGETS")["status"] = "verified"
    cases.append(("promote blocked C02 widget semantics", c))
    c = copy.deepcopy(contract)
    c["input_sha256"]["a11"]["sha256"] = "0" * 64
    cases.append(("tamper A11 evidence hash", c))
    c = copy.deepcopy(contract)
    c["holdouts"] = [h for h in c["holdouts"] if h["id"] != "H-UI-EVENTS"]
    cases.append(("drop UI event holdout", c))
    c = copy.deepcopy(contract)
    c["unexpected"] = "extra"
    cases.append(("add unexpected top-level field", c))
    c = copy.deepcopy(contract)
    next(x for x in c["holdouts"] if x["id"] == "H-UI-LAYER")["runtime_admitted"] = True
    cases.append(("admit runtime on a holdout", c))
    c = copy.deepcopy(contract)
    next(x for x in c["claims"] if x["id"] == "A11-C6")["source_status"] = "verified"
    cases.append(("rewrite frozen A11-C6 source status", c))
    c = copy.deepcopy(contract)
    claim = next(x for x in c["claims"] if x["id"] == "A11-C5")
    claim["evidence"] = [e for e in claim["evidence"] if "0x640259a5" not in e["excerpt"]]
    cases.append(("remove required renderer font evidence", c))
    c = copy.deepcopy(contract)
    next(x for x in c["holdouts"] if x["id"] == "H-UI-FONT-MAP")["status"] = "verified"
    cases.append(("promote font mapping holdout", c))
    c = copy.deepcopy(contract)
    c["ui_staging"]["allowed_fields"].append("widget_rectangle_pixels_relative_to_parent")
    cases.append(("admit widget rectangle field into staging", c))
    c = copy.deepcopy(contract)
    next(x for x in c["claims"] if x["id"] == "C02-PET-BINDING")["holdout"] = []
    cases.append(("drop C02 pet holdout link", c))
    return cases


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="run contract audit and false-promotion self-tests")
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
    print(f"{PREFIX} PASS (A11+C02 residual; closed_or_explicit_holdout; runtime_admitted_false)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
