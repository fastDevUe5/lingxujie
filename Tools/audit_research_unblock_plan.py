#!/usr/bin/env python
"""Read-only audit for the research dispatch unblock plan (LXJ-763).

Verifies Docs/plans/research-unblock-plan.json against the research manifest
(read-only) and the engineering coverage matrix:

  * the plan covers exactly the dispatch.blocked scopes and lists the same blockers;
  * every blocker is a blocking gap of the scope's research domain and is addressed
    by at least one candidate;
  * static_research candidates name existing inputs and no owner_decision; owner_*
    candidates say which owner decision is needed; verdicts follow from the kinds;
  * decoded_evidence paths and gated_units exist (research / engineering prefixes,
    Docs/plans/replica-coverage.json);
  * coverage unit X.RESEARCH.SUPPLY wires this audit as its verify command.

Never writes the research checkout, never runs the original client, never touches the
network.

    py Tools/audit_research_unblock_plan.py              # audit
    py Tools/audit_research_unblock_plan.py --self-test  # + negative cases

Expected last line:
    RESEARCH_UNBLOCK_PLAN: PASS scopes=4 blockers=6 candidates=7 static=3 owner=4 gated_units=5
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN_JSON = ROOT / "Docs" / "plans" / "research-unblock-plan.json"
PLAN_MD = ROOT / "Docs" / "plans" / "research-unblock-plan.md"
COVERAGE = ROOT / "Docs" / "plans" / "replica-coverage.json"
RESEARCH_ROOT = Path(os.environ.get("LXJ_RESEARCH_ROOT") or os.environ.get("MOXIANG_STUDY")
                     or os.path.join(os.path.expanduser("~"), "Desktop", "moxiang-study"))
MANIFEST = RESEARCH_ROOT / "Docs" / "replica-manifest.json"
PREFIX = "RESEARCH_UNBLOCK_PLAN:"

TOP_KEYS = {"schema_version", "project", "date", "source",
            "research_manifest_sha256_at_write", "gate_rule", "scopes"}
SCOPE_KEYS = {"scope", "domain", "blockers", "gated_units", "decoded_evidence",
              "candidates", "verdict", "verdict_note"}
EVID_KEYS = {"path", "fact"}
CAND_KEYS = {"id", "kind", "blockers", "title", "detail", "inputs", "acceptance",
             "owner_decision"}
KINDS = {"static_research", "owner_runtime_observation", "owner_dynamic_capture"}
VERDICTS = {"static_partial_possible", "owner_required"}
REF_PREFIXES = ("research:", "engineering:")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def nonempty(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ref_exists(ref, research_root: Path, project_root: Path) -> bool:
    if not nonempty(ref) or ":" not in ref:
        return False
    prefix, rel = ref.split(":", 1)
    if not rel or rel.startswith("/") or ".." in rel.replace("\\", "/").split("/"):
        return False
    base = research_root if prefix == "research" else project_root if prefix == "engineering" else None
    if base is None:
        return False
    return (base / rel).exists()


def blocked_facts(manifest: dict):
    """scope -> {"domain", "blockers", "gaps": {gap_id: gap}} from the research manifest."""
    domains = {d.get("id"): d for d in manifest.get("domains", []) if isinstance(d, dict)}
    out = {}
    for entry in (manifest.get("dispatch") or {}).get("blocked", []):
        if not isinstance(entry, dict) or not entry.get("scope"):
            continue
        scope_domains = entry.get("domains") or []
        domain = scope_domains[0] if scope_domains else None
        gaps = {g.get("id"): g for g in (domains.get(domain, {}).get("gaps") or [])
                if isinstance(g, dict)}
        out[entry["scope"]] = {"domain": domain, "blockers": list(entry.get("blockers") or []),
                               "gaps": gaps, "domain_status": domains.get(domain, {}).get("status")}
    return out


def validate(plan, manifest: dict, coverage: dict, research_root: Path, project_root: Path):
    errors = []
    if not isinstance(plan, dict):
        return ["plan must be an object"]
    if set(plan) != TOP_KEYS:
        errors.append("top-level keys differ from closed shape: %s"
                      % sorted(set(plan).symmetric_difference(TOP_KEYS)))
    if plan.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    if plan.get("project") != "LingXuJie":
        errors.append("project must be LingXuJie")
    if not HEX64.match(str(plan.get("research_manifest_sha256_at_write") or "")):
        errors.append("research_manifest_sha256_at_write must be a sha256 hex")
    for key in ("date", "source", "gate_rule"):
        if not nonempty(plan.get(key)):
            errors.append("%s must be non-empty" % key)

    blocked = blocked_facts(manifest)
    scopes = plan.get("scopes")
    if not isinstance(scopes, list) or not scopes:
        errors.append("scopes must be a non-empty array")
        return errors
    ids = [s.get("scope") for s in scopes if isinstance(s, dict)]
    if len(ids) != len(set(ids)):
        errors.append("duplicate scope entries")
    if set(ids) != set(blocked):
        errors.append("scope set differs from research dispatch.blocked: missing=%s extra=%s"
                      % (sorted(set(blocked) - set(ids)), sorted(set(ids) - set(blocked))))

    units = {u.get("id"): u for u in (coverage.get("units") or []) if isinstance(u, dict)}
    seen_candidates = set()
    for entry in scopes:
        if not isinstance(entry, dict):
            errors.append("scope entry is not an object")
            continue
        sid = entry.get("scope")
        label = sid or "(no scope)"
        if set(entry) != SCOPE_KEYS:
            errors.append("%s: scope keys differ from closed shape: %s"
                          % (label, sorted(set(entry).symmetric_difference(SCOPE_KEYS))))
        fact = blocked.get(sid)
        if fact is None:
            errors.append("%s: not a dispatch.blocked scope of the research manifest" % label)
            continue
        if entry.get("domain") != fact["domain"]:
            errors.append("%s: domain %r != research manifest %r"
                          % (label, entry.get("domain"), fact["domain"]))
        blockers = entry.get("blockers")
        if not isinstance(blockers, list) or sorted(blockers) != sorted(fact["blockers"]):
            errors.append("%s: blockers %r != research manifest %r"
                          % (label, blockers, fact["blockers"]))
            blockers = blockers if isinstance(blockers, list) else []
        for blocker in blockers:
            gap = fact["gaps"].get(blocker)
            if gap is None:
                errors.append("%s: blocker %r is not a gap of domain %s"
                              % (label, blocker, fact["domain"]))
            elif gap.get("severity") != "blocking":
                errors.append("%s: blocker %r severity %r != blocking"
                              % (label, blocker, gap.get("severity")))
        gated = entry.get("gated_units")
        if not isinstance(gated, list):
            errors.append("%s: gated_units must be an array" % label)
            gated = []
        for unit in gated:
            if unit not in units:
                errors.append("%s: gated unit %r is not in replica-coverage.json"
                              % (label, unit))
        evidence = entry.get("decoded_evidence")
        if not isinstance(evidence, list) or len(evidence) < 2:
            errors.append("%s: decoded_evidence needs at least 2 entries" % label)
            evidence = evidence if isinstance(evidence, list) else []
        for item in evidence:
            if not isinstance(item, dict) or set(item) != EVID_KEYS:
                errors.append("%s: decoded_evidence item keys differ from closed shape" % label)
                continue
            if not nonempty(item.get("fact")):
                errors.append("%s: decoded_evidence fact is empty" % label)
            if not ref_exists(item.get("path"), research_root, project_root):
                errors.append("%s: decoded_evidence path missing: %r"
                              % (label, item.get("path")))
        candidates = entry.get("candidates")
        if not isinstance(candidates, list) or not candidates:
            errors.append("%s: candidates must be a non-empty array" % label)
            candidates = candidates if isinstance(candidates, list) else []
        covered = set()
        kinds = set()
        for cand in candidates:
            if not isinstance(cand, dict) or set(cand) != CAND_KEYS:
                errors.append("%s: candidate keys differ from closed shape" % label)
                continue
            cid = cand.get("id")
            clabel = "%s/%s" % (label, cid)
            kind = cand.get("kind")
            kinds.add(kind)
            if not nonempty(cid):
                errors.append("%s: candidate without id" % label)
            elif cid in seen_candidates:
                errors.append("%s: duplicate candidate id" % clabel)
            else:
                seen_candidates.add(cid)
            if kind not in KINDS:
                errors.append("%s: invalid kind %r" % (clabel, kind))
            cblockers = cand.get("blockers")
            if not isinstance(cblockers, list) or not cblockers:
                errors.append("%s: blockers must be a non-empty array" % clabel)
                cblockers = []
            for blocker in cblockers:
                if blocker not in blockers:
                    errors.append("%s: blocker %r is not a blocker of the scope"
                                  % (clabel, blocker))
                covered.add(blocker)
            for key in ("title", "detail", "acceptance"):
                if not nonempty(cand.get(key)):
                    errors.append("%s: %s is empty" % (clabel, key))
            inputs = cand.get("inputs")
            if not isinstance(inputs, list) or not inputs:
                errors.append("%s: inputs must be a non-empty array" % clabel)
                inputs = []
            for ref in inputs:
                if not ref_exists(ref, research_root, project_root):
                    errors.append("%s: input missing: %r" % (clabel, ref))
            owner_decision = cand.get("owner_decision")
            if kind in ("owner_runtime_observation", "owner_dynamic_capture"):
                if not nonempty(owner_decision):
                    errors.append("%s: owner_* candidate needs owner_decision" % clabel)
            elif kind == "static_research":
                if owner_decision not in ("", None):
                    errors.append("%s: static_research must not carry owner_decision" % clabel)
                if not any(str(ref).startswith("research:") for ref in inputs):
                    errors.append("%s: static_research must cite at least one research: input"
                                  % clabel)
        missing = set(blockers) - covered
        if missing:
            errors.append("%s: blockers not addressed by any candidate: %s"
                          % (label, sorted(missing)))
        verdict = entry.get("verdict")
        if verdict not in VERDICTS:
            errors.append("%s: invalid verdict %r" % (label, verdict))
        has_static = "static_research" in kinds
        if has_static and verdict != "static_partial_possible":
            errors.append("%s: has static_research but verdict is %r" % (label, verdict))
        if not has_static and verdict != "owner_required":
            errors.append("%s: no static_research but verdict is %r" % (label, verdict))
        if not nonempty(entry.get("verdict_note")):
            errors.append("%s: verdict_note is empty" % label)

    unit = units.get("X.RESEARCH.SUPPLY")
    if unit is None:
        errors.append("coverage unit X.RESEARCH.SUPPLY missing")
    else:
        if "audit_research_unblock_plan.py" not in str(unit.get("verify") or ""):
            errors.append("X.RESEARCH.SUPPLY verify does not reference audit_research_unblock_plan.py")
        if "RESEARCH_UNBLOCK_PLAN: PASS" not in str(unit.get("expect") or ""):
            errors.append("X.RESEARCH.SUPPLY expect does not quote RESEARCH_UNBLOCK_PLAN: PASS")
    return errors


def plan_stats(plan: dict):
    scopes = plan.get("scopes") or []
    candidates = [c for s in scopes if isinstance(s, dict)
                  for c in (s.get("candidates") or []) if isinstance(c, dict)]
    kinds = [c.get("kind") for c in candidates]
    gated = set()
    for s in scopes:
        if isinstance(s, dict):
            gated.update(s.get("gated_units") or [])
    blockers = set()
    for s in scopes:
        if isinstance(s, dict):
            blockers.update(s.get("blockers") or [])
    return {
        "scopes": len(scopes), "blockers": len(blockers), "candidates": len(candidates),
        "static": kinds.count("static_research"),
        "owner": kinds.count("owner_runtime_observation") + kinds.count("owner_dynamic_capture"),
        "gated_units": len(gated),
    }


def negative_cases(plan: dict):
    cases = []

    def first(scope):
        return next(s for s in plan["scopes"] if s["scope"] == scope)

    c = copy.deepcopy(plan)
    c["scopes"] = [s for s in c["scopes"] if s["scope"] != "network_protocol"]
    cases.append(("drop the network_protocol scope", c))

    c = copy.deepcopy(plan)
    first_c = next(s for s in c["scopes"] if s["scope"] == "effect_content")
    first_c["blockers"] = ["effect_semantics"]
    cases.append(("drop a blocker from effect_content", c))

    c = copy.deepcopy(plan)
    first_c = next(s for s in c["scopes"] if s["scope"] == "effect_content")
    first_c["blockers"][0] = first_c["blockers"][0] + "_renamed"
    cases.append(("rename a blocker id", c))

    c = copy.deepcopy(plan)
    first_c = next(s for s in c["scopes"] if s["scope"] == "effect_content")
    first_c["candidates"] = [x for x in first_c["candidates"]
                             if x["kind"] != "owner_runtime_observation"]
    cases.append(("remove the candidate that covers runtime_binding", c))

    c = copy.deepcopy(plan)
    next(s for s in c["scopes"] if s["scope"] == "ui_layout_events")["candidates"][0]["kind"] = \
        "static_magic"
    cases.append(("invalid candidate kind", c))

    c = copy.deepcopy(plan)
    owner_cand = next(x for s in c["scopes"] if s["scope"] == "data_tables"
                      for x in s["candidates"] if x["kind"].startswith("owner_"))
    owner_cand["owner_decision"] = ""
    cases.append(("owner candidate without owner_decision", c))

    c = copy.deepcopy(plan)
    next(s for s in c["scopes"] if s["scope"] == "effect_content")["candidates"][0]["inputs"] = \
        ["research:Reports/does-not-exist.json"]
    cases.append(("static candidate with a missing input file", c))

    c = copy.deepcopy(plan)
    first_c = next(s for s in c["scopes"] if s["scope"] == "data_tables")
    first_c["gated_units"] = ["M9.NOT.A.UNIT"]
    cases.append(("gated unit not in replica-coverage.json", c))

    c = copy.deepcopy(plan)
    next(s for s in c["scopes"] if s["scope"] == "effect_content")["verdict"] = "owner_required"
    cases.append(("verdict contradicts the static candidate", c))

    c = copy.deepcopy(plan)
    next(s for s in c["scopes"] if s["scope"] == "effect_content")["candidates"][0][
        "owner_decision"] = "owner approved"
    cases.append(("static candidate carries an owner_decision", c))

    return cases


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true",
                        help="also run the negative cases and require every one to be rejected")
    args = parser.parse_args()

    if not MANIFEST.is_file():
        print("%s FAIL (research manifest missing: %s)" % (PREFIX, MANIFEST))
        return 1
    try:
        manifest = load_json(MANIFEST)
        plan = load_json(PLAN_JSON)
        coverage = load_json(COVERAGE)
    except Exception as exc:  # noqa: BLE001 - report the real load error
        print("%s FAIL (load error: %s)" % (PREFIX, exc))
        return 1
    if not PLAN_MD.is_file():
        print("%s FAIL (plan document missing: %s)" % (PREFIX, PLAN_MD))
        return 1

    errors = validate(plan, manifest, coverage, RESEARCH_ROOT, ROOT)
    if args.self_test and isinstance(plan, dict):
        cases = negative_cases(plan)
        rejected = 0
        for label, mutated in cases:
            if validate(mutated, manifest, coverage, RESEARCH_ROOT, ROOT):
                rejected += 1
            else:
                errors.append("false claim was accepted: %s" % label)
        if rejected != len(cases):
            errors.append("self-test rejected %d/%d" % (rejected, len(cases)))

    for entry in plan.get("scopes") or [] if isinstance(plan, dict) else []:
        if not isinstance(entry, dict):
            continue
        print("  %-20s domain=%-8s blockers=%d verdict=%s candidates=%d gated_units=%d"
              % (entry.get("scope"), entry.get("domain"), len(entry.get("blockers") or []),
                 entry.get("verdict"), len(entry.get("candidates") or []),
                 len(entry.get("gated_units") or [])))
    live_sha = sha256_file(MANIFEST)
    print("  research manifest: %s sha256=%s at_write=%s"
          % (MANIFEST, live_sha, str(plan.get("research_manifest_sha256_at_write"))
             if isinstance(plan, dict) else None))
    if errors:
        for error in errors:
            print("  ERROR %s" % error)
        print("%s FAIL (%d errors)" % (PREFIX, len(errors)))
        return 1
    stats = plan_stats(plan)
    if args.self_test:
        print("RESEARCH_UNBLOCK_PLAN_SELF_TEST: PASS %d/%d" % (len(cases), len(cases)))
    print("%s PASS scopes=%d blockers=%d candidates=%d static=%d owner=%d gated_units=%d"
          % (PREFIX, stats["scopes"], stats["blockers"], stats["candidates"], stats["static"],
             stats["owner"], stats["gated_units"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
