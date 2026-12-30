#!/usr/bin/env python3
"""LXJ-717 (P2-04) P2 stage gate: read-only cross-gate audit of the P2 chain.

Implements the plan command `Tools/audit_original_replica.py --phase P2 --strict`
(Docs/plans/original-client-replica-plan.md section 6.4).

The gate:
  1. executes the four existing gates as subprocesses with the current Python:
       - Tools/original_import/p2_character.py --check   (P2-01, LXJ-714)
       - Tools/original_import/p2_scene.py --check       (P2-02, LXJ-715)
       - Tools/original_import/p2_ui.py --check          (P2-03, LXJ-716)
       - Tools/audit_original_import.py --phase P1 --strict (P1 stage gate)
     and requires exit code 0 plus the exact expected PASS line (--strict);
  2. independently loads the three P2 ledgers and cross-checks the policy and
     count invariants (staging-only, no formal admission of unproven items,
     zero placeholder refs, closed sample counts: character=1 with >=3
     readback animations, scene=1 with 8 meshes / 36 placements, ui=1 with
     220/220 decoded and a readable static UMG tree);
  3. writes evidence to Saved/OriginalClient/p2-04/audit-output.json;
  4. fails closed: any error prints FAIL and exits 1, and the PASS line is
     never printed unless every check succeeds.

`--self-test` mutates in-memory copies of the ledgers and gate outputs
(>=12 negative cases) and asserts that each mutation is rejected.

The gate is read-only: it does not run UE, does not write assets and does not
modify any gate ledger. Holdouts (unproven material/texture/semantics, A09,
A11, runtime, etc.) stay holdouts; a PASS only covers the closed P2 subset
of section 6.4 and is NOT a claim of complete P2 parity (plan section 6.5).
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE_REL = "Saved/OriginalClient/p2-04/audit-output.json"

LEDGER_RELS = {
    "character": "Assets/OriginalClient/manifests/p2-character-ledger.json",
    "scene": "Assets/OriginalClient/manifests/p2-scene-ledger.json",
    "ui": "Assets/OriginalClient/manifests/p2-ui-ledger.json",
}

PASS_LINE = (
    "ORIGINAL_REPLICA_P2: PASS character=1 animations>=3 scene=1 ui=1 "
    "placeholder_delivery_refs=0 unproven_formal=0"
)

EXPECTED = {
    "character": {
        "args": ["Tools/original_import/p2_character.py", "--check"],
        "line": (
            "ORIGINAL_REPLICA_P2_CHARACTER: PASS animations=4 skeleton_bones=66 "
            "slots=41 animation_readback=4/4 runtime_claims=0 placeholder_refs=0"
        ),
        "prefix": "ORIGINAL_REPLICA_P2_CHARACTER: PASS ",
    },
    "scene": {
        "args": ["Tools/original_import/p2_scene.py", "--check"],
        "line": (
            "ORIGINAL_REPLICA_P2_SCENE: PASS meshes=8 placements=36 "
            "scene_readback=8/8 runtime_claims=0 placeholder_refs=0"
        ),
        "prefix": "ORIGINAL_REPLICA_P2_SCENE: PASS ",
    },
    "ui": {
        "args": ["Tools/original_import/p2_ui.py", "--check"],
        "line": (
            "ORIGINAL_REPLICA_P2_UI: PASS panels=1 source_decode=220/220 "
            "semantic_claims=0 placeholder_refs=0"
        ),
        "prefix": "ORIGINAL_REPLICA_P2_UI: PASS ",
    },
    "p1": {
        "args": ["Tools/audit_original_import.py", "--phase", "P1", "--strict"],
        "line": (
            "ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 "
            "unproven_formal_assets=0 placeholder_refs=0"
        ),
        "prefix": "ORIGINAL_IMPORT_P1: PASS ",
    },
}

PLACEHOLDER_ROOTS = ("/Engine/BasicShapes/", "/Game/LingXuJie/Placeholder")
PATH_KEYS = (
    "mesh",
    "mesh_path",
    "animation",
    "animation_path",
    "skeletal_mesh",
    "mesh_asset",
    "object_path",
    "package",
    "package_name",
)
HOLDOUT_STATUS_ALLOWED = {
    "holdout",
    "blocked",
    "unproven",
    "not_proven",
    "hypothesis_only",
}
HOLDOUT_STATUS_FORMAL = {"formal", "verified", "admitted", "imported", "pass"}
FORMAL_KEYS = ("formal", "imported", "admitted", "verified")


def as_dict(value):
    return value if isinstance(value, dict) else {}


def is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def eq(errors: list, tag: str, actual, expected) -> None:
    if actual != expected:
        errors.append("%s: expected %r, got %r" % (tag, expected, actual))


def ref_value(errors: list, tag: str, container, key: str) -> int:
    if not isinstance(container, dict):
        errors.append("%s: container is not an object" % tag)
        return 0
    if key not in container:
        errors.append("%s: missing" % tag)
        return 0
    value = container.get(key)
    if not is_int(value) or value < 0:
        errors.append("%s: must be a non-negative integer, got %r" % (tag, value))
        return 0
    return value


def collect_path_values(obj, keys=PATH_KEYS) -> list:
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in keys and isinstance(v, str):
                out.append(v)
            elif isinstance(v, (dict, list)):
                out.extend(collect_path_values(v, keys))
    elif isinstance(obj, list):
        for v in obj:
            out.extend(collect_path_values(v, keys))
    return out


def placeholder_hits(errors: list, tag: str, paths) -> int:
    hits = 0
    for p in paths:
        if isinstance(p, str) and p.startswith(PLACEHOLDER_ROOTS):
            hits += 1
            errors.append("%s: placeholder asset path referenced: %s" % (tag, p))
    return hits


def check_holdouts(errors: list, tag: str, ledger: dict) -> tuple:
    """Return (holdout_count, formal_claim_count) and fail closed on malformed items."""
    holdouts = ledger.get("holdouts")
    if not isinstance(holdouts, list) or not holdouts:
        errors.append("%s: holdouts missing or empty" % tag)
        return 0, 0
    formal = 0
    for i, item in enumerate(holdouts):
        d = as_dict(item)
        if not d or not isinstance(d.get("id"), str) or not d.get("id"):
            errors.append("%s.holdouts[%d]: missing id" % (tag, i))
            continue
        if not isinstance(d.get("detail"), str) or not d.get("detail"):
            errors.append("%s.holdouts[%d]: missing detail" % (tag, i))
        for key in FORMAL_KEYS:
            if d.get(key) is True:
                formal += 1
                errors.append(
                    "%s.holdouts[%d]: unproven holdout must not be marked %s=true" % (tag, i, key)
                )
        status = d.get("status")
        if status is not None:
            if status in HOLDOUT_STATUS_FORMAL:
                formal += 1
                errors.append(
                    "%s.holdouts[%d]: unproven holdout must not have formal status %r"
                    % (tag, i, status)
                )
            elif status not in HOLDOUT_STATUS_ALLOWED:
                errors.append("%s.holdouts[%d]: unexpected status %r" % (tag, i, status))
    return len(holdouts), formal


def audit_character(errors: list, char: dict, facts: dict) -> tuple:
    """Cross-ledger checks for P2-01 (LXJ-714). Return (placeholder_refs, formal_claims)."""
    placeholder = 0
    formal = 0
    if not char:
        errors.append("character: ledger missing or not an object")
        return placeholder, formal
    eq(errors, "character.card", char.get("card"), "LXJ-714")
    eq(errors, "character.phase", char.get("phase"), "P2")
    eq(errors, "character.scope", char.get("scope"), "p2_character_sample")
    eq(errors, "character.verdict", char.get("verdict"), "pass")
    if char.get("staging_only") is not True:
        errors.append("character: staging_only must be true")
    if char.get("formal_import_admitted") is not False:
        errors.append("character: formal_import_admitted must be false")
        if char.get("formal_import_admitted") is True:
            formal += 1
    if char.get("runtime_claims") != 0:
        errors.append("character: runtime_claims must be 0, got %r" % (char.get("runtime_claims"),))

    rb = as_dict(char.get("readback"))
    anim = rb.get("animation_readback")
    anim_expected = rb.get("animation_expected")
    if is_int(anim):
        facts["animations"] = anim
    if not is_int(anim) or anim < 3:
        errors.append("character.readback.animation_readback must be >= 3, got %r" % (anim,))
    if anim_expected != anim or not is_int(anim):
        errors.append(
            "character.readback.animation_expected must equal animation_readback (%r != %r)"
            % (anim_expected, anim)
        )
    skel = as_dict(rb.get("skeleton"))
    if skel.get("bone_count") != 66:
        errors.append("character.readback.skeleton.bone_count must be 66, got %r" % (skel.get("bone_count"),))
    mesh = as_dict(rb.get("mesh"))
    if mesh.get("slot_count") != 41:
        errors.append("character.readback.mesh.slot_count must be 41, got %r" % (mesh.get("slot_count"),))

    imp = as_dict(char.get("import"))
    eq(errors, "character.import.ue_target_path", imp.get("ue_target_path"), "/Game/OriginalClient/P2/boss01_sample")
    for field, want in (
        ("headless", True),
        ("visible_window", False),
        ("import_materials", False),
        ("import_textures", False),
        ("replace_existing", False),
    ):
        if imp.get(field) is not want:
            errors.append("character.import.%s must be %r, got %r" % (field, want, imp.get(field)))
    pkgs = imp.get("packages")
    if not isinstance(pkgs, list) or len(pkgs) != 7:
        errors.append(
            "character.import.packages must have 7 entries, got %r"
            % (len(pkgs) if isinstance(pkgs, list) else pkgs,)
        )
    else:
        for i, item in enumerate(pkgs):
            d = as_dict(item)
            op = d.get("object_path")
            if not isinstance(op, str) or not op.startswith("/Game/OriginalClient/P2/boss01_sample/"):
                errors.append("character.import.packages[%d].object_path outside target root: %r" % (i, op))
            if d.get("asset_class") not in ("SkeletalMesh", "Skeleton", "PhysicsAsset", "AnimSequence"):
                errors.append("character.import.packages[%d]: unexpected asset_class %r" % (i, d.get("asset_class")))

    mp = as_dict(char.get("map"))
    if mp.get("skeletal_mesh_actor_count") != 1:
        errors.append(
            "character.map.skeletal_mesh_actor_count must be 1, got %r"
            % (mp.get("skeletal_mesh_actor_count"),)
        )
    if mp.get("diagnostic_only") is not True:
        errors.append("character.map.diagnostic_only must be true")
    pkg_path = mp.get("package_path")
    if not isinstance(pkg_path, str) or not pkg_path.startswith("/Game/Maps/OriginalClient/"):
        errors.append("character.map.package_path must be under /Game/Maps/OriginalClient/, got %r" % (pkg_path,))

    placeholder += ref_value(errors, "character.readback.placeholder_refs", rb, "placeholder_refs")
    placeholder += ref_value(errors, "character.map.placeholder_refs", mp, "placeholder_refs")
    placeholder += placeholder_hits(
        errors, "character", collect_path_values({"import": char.get("import"), "map": char.get("map")})
    )
    hold_count, formal_claims = check_holdouts(errors, "character", char)
    facts["holdouts"]["character"] = hold_count
    formal += formal_claims
    return placeholder, formal


def audit_scene(errors: list, scene: dict, facts: dict) -> tuple:
    placeholder = 0
    formal = 0
    if not scene:
        errors.append("scene: ledger missing or not an object")
        return placeholder, formal
    eq(errors, "scene.card", scene.get("card"), "LXJ-715")
    eq(errors, "scene.phase", scene.get("phase"), "P2")
    eq(errors, "scene.scope", scene.get("scope"), "p2_scene_sample")
    eq(errors, "scene.verdict", scene.get("verdict"), "pass")
    if scene.get("staging_only") is not True:
        errors.append("scene: staging_only must be true")
    if scene.get("formal_import_admitted") is not False:
        errors.append("scene: formal_import_admitted must be false")
        if scene.get("formal_import_admitted") is True:
            formal += 1
    if scene.get("runtime_claims") != 0:
        errors.append("scene: runtime_claims must be 0, got %r" % (scene.get("runtime_claims"),))

    imp = as_dict(scene.get("import"))
    eq(errors, "scene.import.ue_target_path", imp.get("ue_target_path"), "/Game/OriginalClient/P2/scene103")
    for field, want in (
        ("headless", True),
        ("visible_window", False),
        ("import_materials", False),
        ("import_textures", False),
        ("replace_existing", False),
    ):
        if imp.get(field) is not want:
            errors.append("scene.import.%s must be %r, got %r" % (field, want, imp.get(field)))
    if imp.get("asset_count") != 8:
        errors.append("scene.import.asset_count must be 8, got %r" % (imp.get("asset_count"),))
    cap = imp.get("max_generated_asset_packages")
    if not is_int(cap) or cap > 12:
        errors.append("scene.import.max_generated_asset_packages must be <= 12, got %r" % (cap,))
    pkgs = imp.get("packages")
    if not isinstance(pkgs, list) or len(pkgs) != 8:
        errors.append(
            "scene.import.packages must have 8 entries, got %r"
            % (len(pkgs) if isinstance(pkgs, list) else pkgs,)
        )
    else:
        for i, item in enumerate(pkgs):
            d = as_dict(item)
            op = d.get("object_path")
            if not isinstance(op, str) or not op.startswith("/Game/OriginalClient/P2/scene103/"):
                errors.append("scene.import.packages[%d].object_path outside target root: %r" % (i, op))
            if d.get("asset_class") != "StaticMesh":
                errors.append("scene.import.packages[%d]: asset_class must be StaticMesh, got %r" % (i, d.get("asset_class")))

    rb = as_dict(scene.get("readback"))
    if rb.get("readback_ok_count") != 8:
        errors.append("scene.readback.readback_ok_count must be 8, got %r" % (rb.get("readback_ok_count"),))
    if rb.get("expected_mesh_readback") != 8:
        errors.append(
            "scene.readback.expected_mesh_readback must be 8, got %r" % (rb.get("expected_mesh_readback"),)
        )
    if rb.get("read_only") is not True:
        errors.append("scene.readback.read_only must be true")

    mp = as_dict(scene.get("map"))
    if mp.get("static_mesh_actor_count") != 36:
        errors.append("scene.map.static_mesh_actor_count must be 36, got %r" % (mp.get("static_mesh_actor_count"),))
    if mp.get("placements_ok") != 36:
        errors.append("scene.map.placements_ok must be 36, got %r" % (mp.get("placements_ok"),))
    for field in ("created_level", "saved"):
        if mp.get(field) is not True:
            errors.append("scene.map.%s must be true, got %r" % (field, mp.get(field)))
    pkg_path = mp.get("package_path")
    if not isinstance(pkg_path, str) or not pkg_path.startswith("/Game/Maps/OriginalClient/"):
        errors.append("scene.map.package_path must be under /Game/Maps/OriginalClient/, got %r" % (pkg_path,))
    actors = mp.get("actors")
    if not isinstance(actors, list) or len(actors) != 36:
        errors.append(
            "scene.map.actors must have 36 entries, got %r" % (len(actors) if isinstance(actors, list) else actors,)
        )

    placeholder += ref_value(errors, "scene.placeholder_refs", scene, "placeholder_refs")
    map_refs = mp.get("placeholder_refs")
    if isinstance(map_refs, list):
        placeholder += len(map_refs)
        for i, item in enumerate(map_refs):
            errors.append("scene.map.placeholder_refs[%d]: placeholder ref present: %r" % (i, item))
    else:
        placeholder += ref_value(errors, "scene.map.placeholder_refs", mp, "placeholder_refs")
    placeholder += placeholder_hits(
        errors, "scene", collect_path_values({"import": scene.get("import"), "map": scene.get("map")})
    )
    hold_count, formal_claims = check_holdouts(errors, "scene", scene)
    facts["holdouts"]["scene"] = hold_count
    formal += formal_claims
    return placeholder, formal


def audit_ui(errors: list, ui: dict, facts: dict) -> tuple:
    placeholder = 0
    formal = 0
    if not ui:
        errors.append("ui: ledger missing or not an object")
        return placeholder, formal
    eq(errors, "ui.card", ui.get("card"), "LXJ-716")
    eq(errors, "ui.phase", ui.get("phase"), "P2")
    eq(errors, "ui.scope", ui.get("scope"), "p2_ui_panel_sample")
    eq(errors, "ui.verdict", ui.get("verdict"), "pass")
    panel_id = ui.get("panel_id")
    if not isinstance(panel_id, str) or not panel_id:
        errors.append("ui.panel_id must be a non-empty string, got %r" % (panel_id,))

    pol = as_dict(ui.get("policy"))
    for field, want in (
        ("staging_only", True),
        ("formal_import_admitted", False),
        ("runtime_claims", 0),
        ("semantic_claims", 0),
        ("import_materials", False),
        ("import_textures", False),
        ("allow_candidate_only", False),
        ("allow_overwrite_existing_assets", False),
        ("headless", True),
        ("visible_window", False),
        ("require_real_umg", True),
        ("build_with_official_umg", True),
        ("no_self_made_widgets", True),
    ):
        if pol.get(field) != want:
            errors.append("ui.policy.%s must be %r, got %r" % (field, want, pol.get(field)))
    if pol.get("formal_import_admitted") is True:
        formal += 1
    cap = pol.get("max_generated_asset_packages")
    if not is_int(cap) or cap > 12:
        errors.append("ui.policy.max_generated_asset_packages must be <= 12, got %r" % (cap,))

    src = as_dict(ui.get("source"))
    corpus = as_dict(src.get("corpus"))
    if corpus.get("files") != 220:
        errors.append("ui.source.corpus.files must be 220, got %r" % (corpus.get("files"),))
    if corpus.get("decoded") != 220:
        errors.append("ui.source.corpus.decoded must be 220, got %r" % (corpus.get("decoded"),))
    if corpus.get("candidates_passing") != 1:
        errors.append(
            "ui.source.corpus.candidates_passing must be 1, got %r" % (corpus.get("candidates_passing"),)
        )
    if not isinstance(corpus.get("selected_file"), str) or not corpus.get("selected_file"):
        errors.append("ui.source.corpus.selected_file missing")

    imp = as_dict(ui.get("import"))
    eq(errors, "ui.import.ue_target_path", imp.get("ue_target_path"), "/Game/OriginalClient/P2/ui")
    eq(errors, "ui.import.marker", imp.get("marker"), "P2_UI_BUILD_RUN")
    counts = as_dict(imp.get("counts"))
    if counts.get("data_table") != 1 or counts.get("widget_blueprint") != 1:
        errors.append("ui.import.counts must have data_table=1 and widget_blueprint=1, got %r" % (counts,))
    total_pkgs = counts.get("total_packages")
    if not is_int(total_pkgs) or total_pkgs < 2 or total_pkgs > 12:
        errors.append("ui.import.counts.total_packages must be 2..12, got %r" % (total_pkgs,))
    assets = imp.get("assets")
    if not isinstance(assets, list) or len(assets) != 2:
        errors.append(
            "ui.import.assets must have 2 entries, got %r" % (len(assets) if isinstance(assets, list) else assets,)
        )
    else:
        for i, item in enumerate(assets):
            d = as_dict(item)
            op = d.get("object_path")
            if not isinstance(op, str) or not op.startswith("/Game/OriginalClient/P2/ui/"):
                errors.append("ui.import.assets[%d].object_path outside target root: %r" % (i, op))

    rb = as_dict(ui.get("readback"))
    eq(errors, "ui.readback.marker", rb.get("marker"), "P2_UI_READBACK_RUN")
    checks = as_dict(rb.get("checks"))
    for ck in (
        "rows_match",
        "row_names_match",
        "row_struct_match",
        "widget_blueprint_match",
        "static_tree_match",
        "registry_match",
    ):
        if checks.get(ck) is not True:
            errors.append("ui.readback.checks.%s must be true, got %r" % (ck, checks.get(ck)))
    tree = as_dict(rb.get("static_tree"))
    if tree.get("has_widget_tree") is not True:
        errors.append("ui.readback.static_tree.has_widget_tree must be true")
    wc = tree.get("widget_count")
    if not is_int(wc) or wc < 1:
        errors.append("ui.readback.static_tree.widget_count must be >= 1, got %r" % (wc,))
    rows = rb.get("exported_rows")
    if not isinstance(rows, list) or not rows:
        errors.append("ui.readback.exported_rows must be a non-empty list")

    grade = as_dict(ui.get("evidence_grade"))
    if grade.get("layout_font_events_runtime") != "hypothesis_only":
        errors.append(
            "ui.evidence_grade.layout_font_events_runtime must stay hypothesis_only, got %r"
            % (grade.get("layout_font_events_runtime"),)
        )

    placeholder += ref_value(errors, "ui.policy.placeholder_refs", pol, "placeholder_refs")
    placeholder += placeholder_hits(errors, "ui", collect_path_values({"import": ui.get("import")}))
    hold_count, formal_claims = check_holdouts(errors, "ui", ui)
    facts["holdouts"]["ui"] = hold_count
    formal += formal_claims
    return placeholder, formal


def audit_p2(ledgers: dict, gates: dict, strict: bool = True) -> tuple:
    """Pure cross-gate audit. Returns (facts, errors). Fail-closed on any error."""
    errors = []
    char = as_dict(ledgers.get("character"))
    scene = as_dict(ledgers.get("scene"))
    ui = as_dict(ledgers.get("ui"))
    facts = {
        "character": 0,
        "animations": 0,
        "scene": 0,
        "ui": 0,
        "placeholder_delivery_refs": 0,
        "unproven_formal": 0,
        "holdouts": {"character": 0, "scene": 0, "ui": 0},
    }

    # ---- 1. executed sub-gate results ----
    for key in ("character", "scene", "ui", "p1"):
        spec = EXPECTED[key]
        gate = as_dict(gates.get(key))
        rc = gate.get("rc")
        if rc != 0:
            errors.append("gate[%s]: exit code %r (expected 0)" % (key, rc))
        stdout = str(gate.get("stdout") or "")
        lines = [ln.strip() for ln in stdout.splitlines()]
        if strict:
            if spec["line"] not in lines:
                errors.append("gate[%s]: expected PASS line missing: %s" % (key, spec["line"]))
        else:
            if not any(ln.startswith(spec["prefix"]) for ln in lines):
                errors.append("gate[%s]: PASS line missing (prefix %r)" % (key, spec["prefix"]))

    # ---- 2. independent cross-ledger invariants ----
    n0 = len(errors)
    ph, fm = audit_character(errors, char, facts)
    facts["placeholder_delivery_refs"] += ph
    facts["unproven_formal"] += fm
    if char and len(errors) == n0 and facts["animations"] >= 3:
        facts["character"] = 1

    n0 = len(errors)
    ph, fm = audit_scene(errors, scene, facts)
    facts["placeholder_delivery_refs"] += ph
    facts["unproven_formal"] += fm
    if scene and len(errors) == n0:
        facts["scene"] = 1

    n0 = len(errors)
    ph, fm = audit_ui(errors, ui, facts)
    facts["placeholder_delivery_refs"] += ph
    facts["unproven_formal"] += fm
    if ui and len(errors) == n0:
        facts["ui"] = 1

    if facts["placeholder_delivery_refs"] != 0:
        errors.append(
            "placeholder_delivery_refs must be 0, got %d" % facts["placeholder_delivery_refs"]
        )
    if facts["unproven_formal"] != 0:
        errors.append("unproven_formal must be 0, got %d" % facts["unproven_formal"])

    if strict:
        if facts["character"] != 1:
            errors.append("strict: character closed sample count must be 1, got %d" % facts["character"])
        if facts["animations"] < 3:
            errors.append("strict: animations must be >= 3, got %r" % (facts["animations"],))
        if facts["scene"] != 1:
            errors.append("strict: scene closed sample count must be 1, got %d" % facts["scene"])
        if facts["ui"] != 1:
            errors.append("strict: ui closed panel count must be 1, got %d" % facts["ui"])
    return facts, errors


# ---------------------------------------------------------------------------
# IO helpers
# ---------------------------------------------------------------------------

def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig")), None
    except Exception as exc:  # noqa: BLE001 - report parse errors as gate errors
        return None, "%s: %s" % (type(exc).__name__, exc)


def load_ledgers() -> tuple:
    ledgers = {}
    errors = []
    for key, rel in LEDGER_RELS.items():
        path = ROOT / rel
        if not path.is_file():
            ledgers[key] = None
            errors.append("ledger[%s]: file missing: %s" % (key, rel))
            continue
        data, err = load_json(path)
        if err is not None:
            ledgers[key] = None
            errors.append("ledger[%s]: parse error: %s" % (key, err))
        else:
            ledgers[key] = data
    return ledgers, errors


def run_gates() -> dict:
    gates = {}
    for key in ("character", "scene", "ui", "p1"):
        spec = EXPECTED[key]
        entry = {
            "command": list(spec["args"]),
            "rc": None,
            "stdout": "",
            "stderr": "",
        }
        try:
            proc = subprocess.run(
                [sys.executable] + spec["args"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=1800,
            )
            entry["rc"] = proc.returncode
            entry["stdout"] = proc.stdout or ""
            entry["stderr"] = proc.stderr or ""
        except subprocess.TimeoutExpired:
            entry["stderr"] = "timeout after 1800s"
        except OSError as exc:
            entry["stderr"] = "%s: %s" % (type(exc).__name__, exc)
        gates[key] = entry
    return gates


def file_sha(rel: str) -> dict:
    path = ROOT / rel
    if not path.is_file():
        return {"path": rel, "exists": False}
    data = path.read_bytes()
    return {
        "path": rel,
        "exists": True,
        "sha256": hashlib.sha256(data).hexdigest(),
        "byte_size": len(data),
    }


def build_payload(args, facts: dict, errors: list, gates: dict, ledgers: dict) -> dict:
    subgates = {}
    for key, gate in gates.items():
        lines = [ln.strip() for ln in str(gate.get("stdout") or "").splitlines() if ln.strip()]
        subgates[key] = {
            "command": gate.get("command"),
            "rc": gate.get("rc"),
            "expected_line": EXPECTED[key]["line"],
            "line_found": EXPECTED[key]["line"] in lines,
            "stdout_tail": lines[-4:],
            "stderr_tail": [ln for ln in str(gate.get("stderr") or "").splitlines() if ln.strip()][-4:],
        }
    holdout_ids = {}
    for tag in ("character", "scene", "ui"):
        ledger = as_dict(ledgers.get(tag))
        holdout_ids[tag] = [
            as_dict(h).get("id")
            for h in (ledger.get("holdouts") or [])
            if isinstance(h, dict) and h.get("id")
        ]
    return {
        "schema_version": 1,
        "tool": "Tools/audit_original_replica.py",
        "card": "LXJ-717",
        "phase": "P2",
        "strict": bool(args.strict),
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "verdict": "pass" if not errors else "fail",
        "line": PASS_LINE if not errors else None,
        "facts": facts,
        "holdout_ids": holdout_ids,
        "subgates": subgates,
        "errors": list(errors),
        "policy_note": (
            "PASS covers only the closed P2 subset of section 6.4; holdouts stay "
            "holdouts and staging-only remains true (plan section 6.5)."
        ),
        "inputs": {
            "ledgers": {key: file_sha(rel) for key, rel in LEDGER_RELS.items()},
            "tools": {
                key: file_sha(spec["args"][0]) for key, spec in EXPECTED.items()
            },
        },
    }


def write_evidence(payload: dict) -> None:
    path = ROOT / EVIDENCE_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# self-test
# ---------------------------------------------------------------------------

def _replace_gate_line(stdout: str, expected: str) -> str:
    return "\n".join(ln for ln in stdout.splitlines() if ln.strip() != expected)


def run_self_test(ledgers: dict, gates: dict, load_errors: list) -> int:
    if load_errors:
        print(
            "ORIGINAL_REPLICA_P2: SELF-TEST FAIL base ledgers could not be loaded: %s"
            % "; ".join(load_errors[:3])
        )
        return 1
    _, base_errors = audit_p2(copy.deepcopy(ledgers), copy.deepcopy(gates), strict=True)
    if base_errors:
        print(
            "ORIGINAL_REPLICA_P2: SELF-TEST FAIL base state is not clean (%d issues): %s"
            % (len(base_errors), "; ".join(base_errors[:4]))
        )
        return 1

    mutations = []

    def mutate(name, fn):
        mutations.append((name, fn))

    # --- sub-gate execution results ---
    mutate("character gate rc=1", lambda d, g: g["character"].__setitem__("rc", 1))
    mutate("scene gate rc=1", lambda d, g: g["scene"].__setitem__("rc", 1))
    mutate("ui gate rc=1", lambda d, g: g["ui"].__setitem__("rc", 1))
    mutate("p1 gate rc=1", lambda d, g: g["p1"].__setitem__("rc", 1))
    mutate(
        "character PASS line missing",
        lambda d, g: g["character"].__setitem__(
            "stdout", _replace_gate_line(g["character"].get("stdout", ""), EXPECTED["character"]["line"])
        ),
    )
    mutate(
        "p1 PASS line missing",
        lambda d, g: g["p1"].__setitem__(
            "stdout", _replace_gate_line(g["p1"].get("stdout", ""), EXPECTED["p1"]["line"])
        ),
    )
    mutate(
        "ui PASS line tampered",
        lambda d, g: g["ui"].__setitem__(
            "stdout",
            g["ui"].get("stdout", "").replace(
                EXPECTED["ui"]["line"],
                "ORIGINAL_REPLICA_P2_UI: PASS panels=1 source_decode=219/220 semantic_claims=0 placeholder_refs=0",
            ),
        ),
    )

    # --- character ledger (P2-01) ---
    def m_char_animations(d, g):
        rb = d["character"]["readback"]
        rb["animation_readback"] = 2
        rb["animation_expected"] = 2

    mutate("character animations < 3", m_char_animations)
    mutate(
        "character skeleton bones 65",
        lambda d, g: d["character"]["readback"]["skeleton"].__setitem__("bone_count", 65),
    )
    mutate(
        "character slots 40",
        lambda d, g: d["character"]["readback"]["mesh"].__setitem__("slot_count", 40),
    )
    mutate(
        "character formal_import_admitted=true",
        lambda d, g: d["character"].__setitem__("formal_import_admitted", True),
    )
    mutate(
        "character staging_only=false",
        lambda d, g: d["character"].__setitem__("staging_only", False),
    )
    mutate(
        "character runtime_claims=1",
        lambda d, g: d["character"].__setitem__("runtime_claims", 1),
    )
    mutate(
        "character holdout imported=true",
        lambda d, g: d["character"]["holdouts"][0].__setitem__("imported", True),
    )
    mutate(
        "character placeholder_refs=1",
        lambda d, g: d["character"]["readback"].__setitem__("placeholder_refs", 1),
    )
    mutate(
        "character card tampered",
        lambda d, g: d["character"].__setitem__("card", "LXJ-999"),
    )
    mutate(
        "character package outside root",
        lambda d, g: d["character"]["import"]["packages"][0].__setitem__(
            "object_path", "/Game/Other/boss01_sample.boss01_sample"
        ),
    )

    # --- scene ledger (P2-02) ---
    mutate(
        "scene readback 7/8",
        lambda d, g: d["scene"]["readback"].__setitem__("readback_ok_count", 7),
    )
    mutate(
        "scene placements 35",
        lambda d, g: d["scene"]["map"].__setitem__("placements_ok", 35),
    )
    mutate(
        "scene staging_only=false",
        lambda d, g: d["scene"].__setitem__("staging_only", False),
    )
    mutate(
        "scene runtime_claims=1",
        lambda d, g: d["scene"].__setitem__("runtime_claims", 1),
    )
    mutate(
        "scene verdict fail",
        lambda d, g: d["scene"].__setitem__("verdict", "fail"),
    )
    mutate(
        "scene placeholder_refs=1",
        lambda d, g: d["scene"].__setitem__("placeholder_refs", 1),
    )
    mutate(
        "scene map placeholder list non-empty",
        lambda d, g: d["scene"]["map"]["placeholder_refs"].append(
            "/Engine/BasicShapes/Cube.Cube"
        ),
    )
    mutate(
        "scene holdout status verified",
        lambda d, g: d["scene"]["holdouts"][0].__setitem__("status", "verified"),
    )
    mutate(
        "scene actor uses placeholder mesh",
        lambda d, g: d["scene"]["map"]["actors"][0].__setitem__(
            "mesh", "/Engine/BasicShapes/Cube.Cube"
        ),
    )

    # --- ui ledger (P2-03) ---
    mutate(
        "ui semantic_claims=1",
        lambda d, g: d["ui"]["policy"].__setitem__("semantic_claims", 1),
    )
    mutate(
        "ui formal_import_admitted=true",
        lambda d, g: d["ui"]["policy"].__setitem__("formal_import_admitted", True),
    )
    mutate(
        "ui staging_only=false",
        lambda d, g: d["ui"]["policy"].__setitem__("staging_only", False),
    )
    mutate(
        "ui decoded 219/220",
        lambda d, g: d["ui"]["source"]["corpus"].__setitem__("decoded", 219),
    )
    mutate(
        "ui static_tree_match=false",
        lambda d, g: d["ui"]["readback"]["checks"].__setitem__("static_tree_match", False),
    )
    mutate(
        "ui panel_id empty",
        lambda d, g: d["ui"].__setitem__("panel_id", ""),
    )
    mutate(
        "ui layout semantics promoted",
        lambda d, g: d["ui"]["evidence_grade"].__setitem__(
            "layout_font_events_runtime", "verified"
        ),
    )
    mutate(
        "ui holdout formal=true",
        lambda d, g: d["ui"]["holdouts"][0].__setitem__("formal", True),
    )
    mutate(
        "ui asset uses placeholder path",
        lambda d, g: d["ui"]["import"]["assets"][0].__setitem__(
            "object_path", "/Engine/BasicShapes/Cube.Cube"
        ),
    )
    mutate(
        "ui card tampered",
        lambda d, g: d["ui"].__setitem__("card", "LXJ-999"),
    )

    rejected = 0
    accepted = []
    for name, fn in mutations:
        d = copy.deepcopy(ledgers)
        g = copy.deepcopy(gates)
        try:
            fn(d, g)
        except Exception as exc:  # mutation itself could not apply
            accepted.append("%s (mutation error: %s)" % (name, exc))
            continue
        _, errs = audit_p2(d, g, strict=True)
        if errs:
            rejected += 1
        else:
            accepted.append(name)

    if accepted:
        print(
            "ORIGINAL_REPLICA_P2: SELF-TEST FAIL %d false promotion(s) accepted: %s"
            % (len(accepted), "; ".join(accepted))
        )
        return 1
    if rejected < 12:
        print(
            "ORIGINAL_REPLICA_P2: SELF-TEST FAIL only %d negative cases (need >= 12)" % rejected
        )
        return 1
    print("ORIGINAL_REPLICA_P2: SELF-TEST %d false promotions rejected" % rejected)
    return 0


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--phase", choices=["P2"], required=True, help="stage phase to audit")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="require exact sub-gate PASS lines and the plan thresholds (plan acceptance uses this)",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="run negative self-tests against in-memory copies (>= 12 mutations must be rejected)",
    )
    args = parser.parse_args(argv)

    ledgers, load_errors = load_ledgers()
    gates = run_gates()

    if args.self_test:
        return run_self_test(ledgers, gates, load_errors)

    facts, errors = audit_p2(ledgers, gates, strict=args.strict)
    errors = list(load_errors) + errors
    payload = build_payload(args, facts, errors, gates, ledgers)
    try:
        write_evidence(payload)
    except Exception as exc:  # noqa: BLE001 - evidence write failure is a gate failure
        errors = list(errors) + ["evidence: could not write %s: %s" % (EVIDENCE_REL, exc)]

    if errors:
        print("ORIGINAL_REPLICA_P2: FAIL (%d issues)" % len(errors))
        for item in errors[:60]:
            print("  - " + item)
        return 1
    print(PASS_LINE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
