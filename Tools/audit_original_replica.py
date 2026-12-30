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

# ---------------------------------------------------------------------------
# LXJ-720 (P3-03) static stage gate (plan §7.4)
# ---------------------------------------------------------------------------

P3_EVIDENCE_REL = "Saved/OriginalClient/p3-03/audit-output.json"
P3_LEDGER_RELS = {
    "frontend": "Assets/OriginalClient/manifests/p3-frontend-ledger.json",
    "catalog": "Assets/OriginalClient/manifests/p3-catalog-ledger.json",
    "b_needs_owner": "Docs/recon/b-needs-owner.json",
}
P3_UI_SOURCE_REL = "Assets/OriginalClient/manifests/p2-ui-ledger.json"
P3_PASS_LINE = (
    "ORIGINAL_REPLICA_P3_STATIC: PASS offline_frontend=1 ui_from_original=1 "
    "catalog_refs=110 b_needs_owner=10 unapproved_b_claims=0"
)
P3_EXPECTED = {
    "frontend": {
        "args": ["Tools/original_import/p3_frontend.py", "--check"],
        "line": (
            "ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24 "
            "guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 "
            "b_needs_owner=10 unapproved_b_claims=0"
        ),
        "prefix": "ORIGINAL_REPLICA_P3_FRONTEND: PASS ",
    },
    "catalog": {
        "args": ["Tools/original_import/p3_catalog.py", "--check"],
        "line": (
            "ORIGINAL_REPLICA_P3_CATALOG: PASS tables=110 catalog_refs=110 shown_fields=7 "
            "column_semantics=0 datatable_imports=0 b_needs_owner=10 unapproved_b_claims=0"
        ),
        "prefix": "ORIGINAL_REPLICA_P3_CATALOG: PASS ",
    },
    "p2": {
        "args": ["Tools/audit_original_replica.py", "--phase", "P2", "--strict"],
        "line": PASS_LINE,
        "prefix": "ORIGINAL_REPLICA_P2: PASS ",
    },
}
P3_B_IDS = ["B01", "B02", "B03", "B04", "B05", "B06", "B07", "B08", "B09", "B10"]
P3_CATALOG_HOLDOUTS = ("C03-H1", "C03-H2", "C03-H3", "C03-H4")
P3_CATALOG_DISPLAY_FIELDS = (
    "logical_path",
    "type",
    "version_base",
    "rows",
    "uniform_columns",
    "status",
    "encoding_heuristic",
)
P3_FRONTEND_PANELS = ("creation", "flow", "gamemode", "login", "select")
P3_FRONTEND_KINDS = ("button", "flow_gate", "scene_ready")
P3_FRONTEND_COUNTS = (
    ("states", 7),
    ("events", 17),
    ("transitions", 24),
    ("guards", 5),
    ("ui_bindings", 24),
    ("offline_adaptations", 24),
    ("network_refs", 0),
    ("b_needs_owner", 10),
    ("unapproved_b_claims", 0),
)
P3_CATALOG_COUNTS = (
    ("tables", 110),
    ("catalog_refs", 110),
    ("shown_fields", 7),
    ("column_semantics", 0),
    ("datatable_imports", 0),
    ("datatable_assets", 0),
    ("b_needs_owner", 10),
    ("unapproved_b_claims", 0),
    ("uniform_width_tables", 86),
    ("varying_width_tables", 24),
    ("groups", 4),
)

# ---------------------------------------------------------------------------
# LXJ-721 (P4-01) static stage gate (plan §8.4)
# ---------------------------------------------------------------------------

P4_EVIDENCE_REL = "Saved/OriginalClient/p4-01/audit-output.json"
P4_LEDGER_RELS = {
    "save": "Assets/OriginalClient/manifests/p4-save-ledger.json",
    "b_needs_owner": "Docs/recon/b-needs-owner.json",
}
P4_PASS_PREFIX = "ORIGINAL_REPLICA_P4_STATIC: PASS "
P4_SAVE_PREFIX = "ORIGINAL_REPLICA_P4_SAVE: PASS "
P4_P3_PREFIX = "ORIGINAL_REPLICA_P3_STATIC: PASS "
P4_EXPECTED = {
    "save": {
        "args": ["Tools/original_import/p4_save.py", "--check"],
        "prefix": P4_SAVE_PREFIX,
    },
    "p3": {
        "args": ["Tools/audit_original_replica.py", "--phase", "P3", "--gate", "static", "--strict"],
        "line": P3_PASS_LINE,
        "prefix": P4_P3_PREFIX,
    },
}
P4_MIN_UI_FLOW_REFS = 8
P4_MIN_TESTS_TOTAL = 185
P4_MIN_OFFLINE_SAVE_TESTS = 4
P4_SAVE_SOURCE_RELS = (
    "Source/LingXuJie/LXJSaveGame.h",
    "Source/LingXuJie/LXJOfflineSave.h",
    "Source/LingXuJie/LXJOfflineSave.cpp",
    "Source/LingXuJie/LXJFlowSubsystem.cpp",
    "Source/LingXuJie/LXJLoginWidget.cpp",
    "Source/LingXuJie/Private/Tests/LXJOfflineSaveTests.cpp",
)


def p4_static_line(ui_refs) -> str:
    return (
        "ORIGINAL_REPLICA_P4_STATIC: PASS offline_save=1 roster=1 settings=1 ui_flow_refs=%d "
        "version_migration=1 b_needs_owner=10 unapproved_original_persistence_claims=0"
        % ui_refs
    )


def p4_save_line(save: dict) -> str:
    sv = as_dict(save)
    return (
        "ORIGINAL_REPLICA_P4_SAVE: PASS offline_save=1 roster=1 settings=1 ui_flow_refs=%s "
        "version_migration=1 corrupt_fallback=1 b_needs_owner=10 "
        "unapproved_original_persistence_claims=0 offline_save_tests=%s tests_total=%s "
        "tests_failed=0 network_refs=0"
        % (
            sv.get("ui_flow_refs"),
            sv.get("offline_save_tests"),
            sv.get("tests_total"),
        )
    )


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


def write_evidence(payload: dict, rel: str = EVIDENCE_REL) -> None:
    path = ROOT / rel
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
# P3 static stage gate (LXJ-720): independent cross-checks
# ---------------------------------------------------------------------------

def _check_p3_holdouts(errors: list, tag: str, items) -> int:
    """Fail-closed over P3 holdout items. Returns the number of well-formed items."""
    if not isinstance(items, list) or not items:
        errors.append("%s: missing or empty" % tag)
        return 0
    count = 0
    seen = set()
    for i, item in enumerate(items):
        d = as_dict(item)
        hid = d.get("id")
        if not d or not isinstance(hid, str) or not hid:
            errors.append("%s[%d]: missing id" % (tag, i))
            continue
        if hid in seen:
            errors.append("%s[%d]: duplicate id %r" % (tag, i, hid))
        seen.add(hid)
        for key in FORMAL_KEYS:
            if d.get(key) is True:
                errors.append(
                    "%s[%d] (%s): unproven holdout must not be marked %s=true"
                    % (tag, i, hid, key)
                )
        if d.get("runtime_admitted") is True:
            errors.append(
                "%s[%d] (%s): unproven holdout must not be runtime_admitted" % (tag, i, hid)
            )
        status = d.get("status")
        if status is not None:
            if status in HOLDOUT_STATUS_FORMAL:
                errors.append(
                    "%s[%d] (%s): unproven holdout must not have formal status %r"
                    % (tag, i, hid, status)
                )
            elif status not in HOLDOUT_STATUS_ALLOWED:
                errors.append(
                    "%s[%d] (%s): unexpected status %r" % (tag, i, hid, status)
                )
        count += 1
    return count


def audit_p3_frontend(errors: list, fe: dict, facts: dict) -> bool:
    """Validate the P3-01 frontend ledger independently of sub-gate stdout."""
    tag = "frontend"
    if not fe:
        errors.append("frontend: ledger missing or empty")
        return False
    n0 = len(errors)
    eq(errors, tag + ".phase", fe.get("phase"), "P3")
    eq(errors, tag + ".card", fe.get("card"), "LXJ-718")
    eq(errors, tag + ".scope", fe.get("scope"), "p3_offline_frontend")
    eq(errors, tag + ".verdict", fe.get("verdict"), "pass")
    eq(errors, tag + ".evidence_grade", fe.get("evidence_grade"), "offline_adaptation")
    eq(errors, tag + ".runtime_claims", fe.get("runtime_claims"), 0)
    eq(errors, tag + ".formal_import_admitted", fe.get("formal_import_admitted"), False)
    eq(errors, tag + ".original_client_executed", fe.get("original_client_executed"), False)
    eq(errors, tag + ".legacy_polling_refs", fe.get("legacy_polling_refs"), 0)
    policy = as_dict(fe.get("policy"))
    for key, expected in (
        ("staging_only", True),
        ("formal_import_admitted", False),
        ("runtime_claims", 0),
        ("original_client_executed", False),
        ("network_enabled", False),
        ("network_refs_expected", 0),
        ("legacy_polling_removed", True),
        ("b_runtime_permitted", False),
        ("holdouts_runtime_admitted", False),
        ("evidence_grade", "offline_adaptation"),
    ):
        eq(errors, tag + ".policy." + key, policy.get(key), expected)
    counts = as_dict(fe.get("counts"))
    for key, expected in P3_FRONTEND_COUNTS:
        eq(errors, tag + ".counts." + key, counts.get(key), expected)

    sm = as_dict(fe.get("state_machine"))
    for key, expected in (
        ("states", 7),
        ("events", 17),
        ("guards_all", 6),
        ("guards_non_none", 5),
        ("reachable_states", 7),
        ("transitions", 24),
    ):
        value = sm.get(key)
        if isinstance(value, list):
            value = len(value)
        eq(errors, tag + ".state_machine." + key, value, expected)

    bindings = fe.get("ui_bindings")
    if not isinstance(bindings, list):
        errors.append(tag + ".ui_bindings: missing or not a list")
        bindings = []
    eq(errors, tag + ".ui_bindings length", len(bindings), 24)
    panels = set()
    kinds = set()
    verified_offline = 0
    for i, item in enumerate(bindings):
        d = as_dict(item)
        if not d:
            errors.append("%s.ui_bindings[%d]: not an object" % (tag, i))
            continue
        for field in ("file", "symbol", "marker", "event"):
            if not isinstance(d.get(field), str) or not d.get(field):
                errors.append("%s.ui_bindings[%d]: missing %s" % (tag, i, field))
        panel = d.get("panel")
        if isinstance(panel, str) and panel:
            panels.add(panel)
        else:
            errors.append("%s.ui_bindings[%d]: missing panel" % (tag, i))
        kind = d.get("kind")
        if isinstance(kind, str) and kind:
            kinds.add(kind)
        else:
            errors.append("%s.ui_bindings[%d]: missing kind" % (tag, i))
        if d.get("verified") is not True:
            errors.append("%s.ui_bindings[%d]: verified is not true" % (tag, i))
        grade = d.get("evidence_grade")
        if grade != "offline_adaptation":
            errors.append(
                "%s.ui_bindings[%d]: evidence_grade must be offline_adaptation, got %r"
                % (tag, i, grade)
            )
        elif d.get("verified") is True:
            verified_offline += 1
    eq(errors, tag + ".ui_bindings panels", sorted(panels), sorted(P3_FRONTEND_PANELS))
    eq(errors, tag + ".ui_bindings kinds", sorted(kinds), sorted(P3_FRONTEND_KINDS))
    eq(errors, tag + ".ui_bindings verified offline_adaptation", verified_offline, 24)

    flow_runtime = as_dict(fe.get("flow_runtime"))
    eq(errors, tag + ".flow_runtime.accept_log_present", flow_runtime.get("accept_log_present"), True)
    eq(errors, tag + ".flow_runtime.reject_log_present", flow_runtime.get("reject_log_present"), True)

    tests = as_dict(as_dict(fe.get("evidence")).get("tests"))
    total_failed = tests.get("total_failed")
    if not is_int(total_failed):
        errors.append(tag + ".evidence.tests.total_failed: missing integer")
    else:
        eq(errors, tag + ".evidence.tests.total_failed", total_failed, 0)
    total_completed = tests.get("total_completed")
    if not is_int(total_completed) or total_completed < 176:
        errors.append(
            "%s.evidence.tests.total_completed: expected integer >= 176, got %r"
            % (tag, total_completed)
        )
    eq(errors, tag + ".evidence.tests.expected", tests.get("expected"), 5)
    eq(
        errors,
        tag + ".evidence.tests.offline_frontend_completed",
        tests.get("offline_frontend_completed"),
        5,
    )
    eq(
        errors,
        tag + ".evidence.tests.offline_frontend_failed",
        tests.get("offline_frontend_failed"),
        0,
    )

    holdout_count = _check_p3_holdouts(errors, tag + ".holdouts", fe.get("holdouts"))
    facts["holdouts"]["frontend"] = holdout_count
    if holdout_count < 12:
        errors.append("%s.holdouts: expected >= 12, got %d" % (tag, holdout_count))

    eq(errors, tag + ".b_needs_owner", fe.get("b_needs_owner"), 10)
    eq(errors, tag + ".unapproved_b_claims", fe.get("unapproved_b_claims"), 0)
    return len(errors) == n0


def audit_p3_catalog(errors: list, cat: dict, facts: dict) -> bool:
    """Validate the P3-02 shape-only catalog ledger independently of sub-gate stdout."""
    tag = "catalog"
    if not cat:
        errors.append("catalog: ledger missing or empty")
        return False
    n0 = len(errors)
    eq(errors, tag + ".phase", cat.get("phase"), "P3")
    eq(errors, tag + ".card", cat.get("card"), "LXJ-719")
    eq(errors, tag + ".scope", cat.get("scope"), "p3_offline_catalog")
    eq(errors, tag + ".verdict", cat.get("verdict"), "pass")
    eq(errors, tag + ".staging_only", cat.get("staging_only"), True)
    eq(errors, tag + ".column_identity_proven", cat.get("column_identity_proven"), False)
    eq(errors, tag + ".formal_import_admitted", cat.get("formal_import_admitted"), False)
    eq(errors, tag + ".runtime_claims", cat.get("runtime_claims"), 0)
    eq(errors, tag + ".original_client_executed", cat.get("original_client_executed"), False)
    eq(errors, tag + ".network_enabled", cat.get("network_enabled"), False)
    eq(errors, tag + ".evidence_grade", cat.get("evidence_grade"), "offline_shape_only")
    eq(errors, tag + ".b_needs_owner", cat.get("b_needs_owner"), 10)
    eq(errors, tag + ".unapproved_b_claims", cat.get("unapproved_b_claims"), 0)

    display = cat.get("display_fields")
    eq(
        errors,
        tag + ".display_fields",
        sorted(display) if isinstance(display, list) else display,
        sorted(P3_CATALOG_DISPLAY_FIELDS),
    )
    holdout_ids = cat.get("holdout_ids")
    if isinstance(holdout_ids, list):
        eq(errors, tag + ".holdout_ids", sorted(holdout_ids), sorted(P3_CATALOG_HOLDOUTS))
        facts["holdouts"]["catalog"] = len(holdout_ids)
    else:
        errors.append(tag + ".holdout_ids: missing or not a list")

    counts = as_dict(cat.get("counts"))
    for key, expected in P3_CATALOG_COUNTS:
        eq(errors, tag + ".counts." + key, counts.get(key), expected)
    source_checks = as_dict(cat.get("source_checks"))
    for key, expected in (
        ("tables", 110),
        ("decoded", 110),
        ("blocked", 0),
        ("uniform_width_tables", 86),
        ("varying_width_tables", 24),
    ):
        eq(errors, tag + ".source_checks." + key, source_checks.get(key), expected)

    refs = cat.get("catalog_refs")
    if not isinstance(refs, list):
        errors.append(tag + ".catalog_refs: missing or not a list")
        refs = []
    eq(errors, tag + ".catalog_refs length", len(refs), 110)
    valid_refs = 0
    seen_paths = set()
    for i, item in enumerate(refs):
        d = as_dict(item)
        lp = d.get("logical_path")
        if not isinstance(lp, str) or not lp:
            errors.append("%s.catalog_refs[%d]: missing logical_path" % (tag, i))
            continue
        if lp in seen_paths:
            errors.append("%s.catalog_refs[%d]: duplicate logical_path %r" % (tag, i, lp))
        seen_paths.add(lp)
        shape = d.get("shape_sha256")
        if (
            not isinstance(shape, str)
            or len(shape) != 64
            or any(c not in "0123456789abcdef" for c in shape)
        ):
            errors.append("%s.catalog_refs[%d] (%s): invalid shape_sha256" % (tag, i, lp))
            continue
        valid_refs += 1
    facts["catalog_refs"] = valid_refs

    visibility = as_dict(cat.get("visibility"))
    eq(
        errors,
        tag + ".visibility.widget_blueprint_asset",
        visibility.get("widget_blueprint_asset"),
        "/Game/OriginalClient/P3/ui/WBP_P3Catalog",
    )
    eq(errors, tag + ".visibility.visible_in_pie", visibility.get("visible_in_pie"), False)

    build = as_dict(cat.get("build"))
    eq(errors, tag + ".build.ok", build.get("ok"), True)
    eq(errors, tag + ".build.verdict", build.get("verdict"), "pass")
    eq(errors, tag + ".build.entry_rows", build.get("entry_rows"), 110)
    eq(errors, tag + ".build.marker", build.get("marker"), "P3_CATALOG_BUILD_RUN")

    readback = as_dict(cat.get("readback"))
    eq(errors, tag + ".readback.ok", readback.get("ok"), True)
    eq(errors, tag + ".readback.verdict", readback.get("verdict"), "pass")
    eq(errors, tag + ".readback.read_only", readback.get("read_only"), True)
    eq(errors, tag + ".readback.save_api_called", readback.get("save_api_called"), False)
    eq(errors, tag + ".readback.build_api_called", readback.get("build_api_called"), False)
    eq(errors, tag + ".readback.datatable_assets", readback.get("datatable_assets"), [])
    eq(errors, tag + ".readback.shown_fields", readback.get("shown_fields"), 7)
    eq(errors, tag + ".readback.column_semantics", readback.get("column_semantics"), 0)
    eq(errors, tag + ".readback.entries", readback.get("entries"), 110)
    eq(errors, tag + ".readback.source_match", readback.get("source_match"), 110)
    return len(errors) == n0


def audit_p3_b(errors: list, bno: dict, facts: dict) -> bool:
    """Validate Docs/recon/b-needs-owner.json: B01-B10 all stay needs_owner."""
    tag = "b_needs_owner"
    if not bno:
        errors.append("b_needs_owner: ledger missing or empty")
        return False
    n0 = len(errors)
    eq(errors, tag + ".status", bno.get("status"), "needs_owner")
    eq(errors, tag + ".runtime_permitted", bno.get("runtime_permitted"), False)
    eq(errors, tag + ".owner_approval_required", bno.get("owner_approval_required"), True)
    eq(errors, tag + ".observed_runtime_evidence", bno.get("observed_runtime_evidence"), [])
    entries = bno.get("entries")
    if not isinstance(entries, list):
        errors.append(tag + ".entries: missing or not a list")
        entries = []
    ids = []
    needs_owner = 0
    for i, item in enumerate(entries):
        d = as_dict(item)
        bid = d.get("id")
        if not isinstance(bid, str) or not bid:
            errors.append("%s.entries[%d]: missing id" % (tag, i))
            continue
        ids.append(bid)
        status = d.get("status")
        if status != "needs_owner":
            errors.append("%s.entries[%s]: status must remain needs_owner, got %r" % (tag, bid, status))
        admitted = d.get("runtime_admitted")
        if admitted is not False:
            errors.append("%s.entries[%s]: runtime_admitted must be false, got %r" % (tag, bid, admitted))
            if admitted is True:
                facts["unapproved_b_claims"] += 1
        recorded = d.get("runtime_observation_recorded")
        if recorded is not False:
            errors.append(
                "%s.entries[%s]: runtime_observation_recorded must be false, got %r"
                % (tag, bid, recorded)
            )
        decision = d.get("owner_decision")
        if decision not in (None, "pending"):
            errors.append("%s.entries[%s]: owner_decision must stay pending, got %r" % (tag, bid, decision))
        if status == "needs_owner" and admitted is False:
            needs_owner += 1
    eq(errors, tag + ".entries ids", sorted(ids), sorted(P3_B_IDS))
    eq(errors, tag + ".entries count", len(entries), 10)
    facts["b_needs_owner"] = needs_owner
    return len(errors) == n0


def _count_ledger_b_claims(errors: list, tag: str, ledger: dict, facts: dict) -> None:
    claims = ledger.get("b_claims")
    if claims is None:
        return
    if not isinstance(claims, list):
        errors.append(tag + ".b_claims: not a list")
        return
    for i, item in enumerate(claims):
        d = as_dict(item)
        status = d.get("status")
        if d.get("runtime_admitted") is True or status not in ("needs_owner", None):
            errors.append(
                "%s.b_claims[%d]: runtime claim without owner approval (status=%r runtime_admitted=%r)"
                % (tag, i, status, d.get("runtime_admitted"))
            )
            facts["unapproved_b_claims"] += 1


def audit_p3_ui_source(errors: list, fe: dict, disk: dict) -> bool:
    """Validate that P3-01 UI bindings trace to the original UI ledger file on disk."""
    tag = "ui_from_original"
    src = as_dict(disk).get("ui_source")
    if not isinstance(src, dict) or src.get("exists") is not True:
        errors.append("%s: UI source file missing: %s" % (tag, P3_UI_SOURCE_REL))
        return False
    disk_sha = src.get("sha256")
    disk_size = src.get("byte_size")
    if not isinstance(disk_sha, str) or len(disk_sha) != 64:
        errors.append(tag + ": UI source sha256 unavailable")
        return False
    sources = fe.get("sources")
    if not isinstance(sources, list):
        errors.append(tag + ": frontend ledger sources missing or not a list")
        return False
    matches = [
        s for s in sources if isinstance(s, dict) and s.get("path") == P3_UI_SOURCE_REL
    ]
    if len(matches) != 1:
        errors.append(
            "%s: frontend ledger must reference %s exactly once (got %d)"
            % (tag, P3_UI_SOURCE_REL, len(matches))
        )
        return False
    entry = matches[0]
    n0 = len(errors)
    if entry.get("sha256") != disk_sha:
        errors.append(
            "%s: source sha256 mismatch: ledger=%r disk=%r" % (tag, entry.get("sha256"), disk_sha)
        )
    if entry.get("byte_size") != disk_size:
        errors.append(
            "%s: source byte_size mismatch: ledger=%r disk=%r"
            % (tag, entry.get("byte_size"), disk_size)
        )
    return len(errors) == n0


def audit_p3(ledgers: dict, gates: dict, disk: dict, strict: bool = True) -> tuple:
    """Pure P3 static stage-gate audit. Returns (facts, errors). Fail-closed on any error."""
    errors = []
    fe = as_dict(ledgers.get("frontend"))
    cat = as_dict(ledgers.get("catalog"))
    bno = as_dict(ledgers.get("b_needs_owner"))
    facts = {
        "offline_frontend": 0,
        "ui_from_original": 0,
        "catalog_refs": 0,
        "b_needs_owner": 0,
        "unapproved_b_claims": 0,
        "holdouts": {"frontend": 0, "catalog": 0},
    }

    # ---- 1. executed sub-gate results ----
    for key in ("frontend", "catalog", "p2"):
        spec = P3_EXPECTED[key]
        gate = as_dict(gates.get(key))
        rc = gate.get("rc")
        if rc != 0:
            errors.append("gate[%s]: exit code %r (expected 0)" % (key, rc))
        lines = [ln.strip() for ln in str(gate.get("stdout") or "").splitlines()]
        if strict:
            if spec["line"] not in lines:
                errors.append("gate[%s]: expected PASS line missing: %s" % (key, spec["line"]))
        else:
            if not any(ln.startswith(spec["prefix"]) for ln in lines):
                errors.append("gate[%s]: PASS line missing (prefix %r)" % (key, spec["prefix"]))

    # ---- 2. independent cross-ledger invariants ----
    fe_ok = audit_p3_frontend(errors, fe, facts)
    audit_p3_catalog(errors, cat, facts)
    audit_p3_b(errors, bno, facts)
    ui_ok = audit_p3_ui_source(errors, fe, disk)

    for tag, ledger in (("frontend", fe), ("catalog", cat)):
        unapproved = ledger.get("unapproved_b_claims")
        if unapproved != 0:
            errors.append("%s.unapproved_b_claims: expected 0, got %r" % (tag, unapproved))
            if is_int(unapproved) and unapproved > 0:
                facts["unapproved_b_claims"] += unapproved
        _count_ledger_b_claims(errors, tag, ledger, facts)
        eq(
            errors,
            "%s.b_needs_owner vs b ledger" % tag,
            ledger.get("b_needs_owner"),
            facts["b_needs_owner"],
        )

    if fe_ok:
        facts["offline_frontend"] = 1
    if fe_ok and ui_ok:
        facts["ui_from_original"] = 1

    if facts["unapproved_b_claims"] != 0:
        errors.append(
            "unapproved_b_claims must be 0, got %d" % facts["unapproved_b_claims"]
        )

    if strict:
        if facts["offline_frontend"] != 1:
            errors.append(
                "strict: offline_frontend must be 1, got %d" % facts["offline_frontend"]
            )
        if facts["ui_from_original"] != 1:
            errors.append(
                "strict: ui_from_original must be 1, got %d" % facts["ui_from_original"]
            )
        if facts["catalog_refs"] != 110:
            errors.append("strict: catalog_refs must be 110, got %d" % facts["catalog_refs"])
        if facts["b_needs_owner"] != 10:
            errors.append("strict: b_needs_owner must be 10, got %d" % facts["b_needs_owner"])
        if facts["unapproved_b_claims"] != 0:
            errors.append(
                "strict: unapproved_b_claims must be 0, got %d" % facts["unapproved_b_claims"]
            )
        if facts["holdouts"]["frontend"] < 12:
            errors.append(
                "strict: frontend holdouts must be >= 12, got %d" % facts["holdouts"]["frontend"]
            )
    return facts, errors


def load_ledgers_p3() -> tuple:
    ledgers = {}
    errors = []
    for key, rel in P3_LEDGER_RELS.items():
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
    disk = {"ui_source": file_sha(P3_UI_SOURCE_REL)}
    return ledgers, disk, errors


def run_gates_p3() -> dict:
    gates = {}
    for key in ("frontend", "catalog", "p2"):
        spec = P3_EXPECTED[key]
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
                timeout=3600,
            )
            entry["rc"] = proc.returncode
            entry["stdout"] = proc.stdout or ""
            entry["stderr"] = proc.stderr or ""
        except subprocess.TimeoutExpired:
            entry["stderr"] = "timeout after 3600s"
        except OSError as exc:
            entry["stderr"] = "%s: %s" % (type(exc).__name__, exc)
        gates[key] = entry
    return gates


def build_payload_p3(args, facts: dict, errors: list, gates: dict, ledgers: dict, disk: dict) -> dict:
    subgates = {}
    for key, gate in gates.items():
        lines = [ln.strip() for ln in str(gate.get("stdout") or "").splitlines() if ln.strip()]
        subgates[key] = {
            "command": gate.get("command"),
            "rc": gate.get("rc"),
            "expected_line": P3_EXPECTED[key]["line"],
            "line_found": P3_EXPECTED[key]["line"] in lines,
            "stdout_tail": lines[-4:],
            "stderr_tail": [
                ln for ln in str(gate.get("stderr") or "").splitlines() if ln.strip()
            ][-4:],
        }
    fe = as_dict(ledgers.get("frontend"))
    cat = as_dict(ledgers.get("catalog"))
    holdout_ids = {
        "frontend": [
            as_dict(h).get("id")
            for h in (fe.get("holdouts") or [])
            if isinstance(h, dict) and h.get("id")
        ],
        "catalog": list(cat.get("holdout_ids") or [])
        if isinstance(cat.get("holdout_ids"), list)
        else [],
    }
    return {
        "schema_version": 1,
        "tool": "Tools/audit_original_replica.py",
        "card": "LXJ-720",
        "phase": "P3",
        "gate": "static",
        "strict": bool(args.strict),
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "verdict": "pass" if not errors else "fail",
        "line": P3_PASS_LINE if not errors else None,
        "facts": facts,
        "holdout_ids": holdout_ids,
        "subgates": subgates,
        "errors": list(errors),
        "policy_note": (
            "PASS covers only the closed static/offline P3 subset of plan section 7.4 "
            "(LXJ-718 offline frontend + LXJ-719 shape-only catalog). Evidence grades are "
            "offline_adaptation/offline_shape_only only; this is NOT original-client runtime "
            "proof. B01-B10 remain needs_owner and holdouts stay holdouts."
        ),
        "inputs": {
            "ledgers": {key: file_sha(rel) for key, rel in P3_LEDGER_RELS.items()},
            "ui_source": disk.get("ui_source"),
            "tools": {
                key: file_sha(spec["args"][0]) for key, spec in P3_EXPECTED.items()
            },
        },
    }


def run_p3(args) -> int:
    ledgers, disk, load_errors = load_ledgers_p3()
    gates = run_gates_p3()
    if args.self_test:
        return run_self_test_p3(ledgers, gates, disk, load_errors)

    facts, errors = audit_p3(ledgers, gates, disk, strict=args.strict)
    errors = list(load_errors) + errors
    payload = build_payload_p3(args, facts, errors, gates, ledgers, disk)
    try:
        write_evidence(payload, P3_EVIDENCE_REL)
    except Exception as exc:  # noqa: BLE001 - evidence write failure is a gate failure
        errors = list(errors) + [
            "evidence: could not write %s: %s" % (P3_EVIDENCE_REL, exc)
        ]

    if errors:
        print("ORIGINAL_REPLICA_P3_STATIC: FAIL (%d issues)" % len(errors))
        for item in errors[:60]:
            print("  - " + item)
        return 1
    print(P3_PASS_LINE)
    return 0


def run_self_test_p3(ledgers: dict, gates: dict, disk: dict, load_errors: list) -> int:
    if load_errors:
        print(
            "ORIGINAL_REPLICA_P3_STATIC: SELF-TEST FAIL base ledgers could not be loaded: %s"
            % "; ".join(load_errors[:3])
        )
        return 1
    _, base_errors = audit_p3(
        copy.deepcopy(ledgers), copy.deepcopy(gates), copy.deepcopy(disk), strict=True
    )
    if base_errors:
        print(
            "ORIGINAL_REPLICA_P3_STATIC: SELF-TEST FAIL base state is not clean (%d issues): %s"
            % (len(base_errors), "; ".join(base_errors[:4]))
        )
        return 1

    mutations = []

    def mutate(name, fn):
        mutations.append((name, fn))

    # --- sub-gate execution results ---
    mutate("frontend gate rc=1", lambda d, g, k: g["frontend"].__setitem__("rc", 1))
    mutate("catalog gate rc=1", lambda d, g, k: g["catalog"].__setitem__("rc", 1))
    mutate("p2 gate rc=1", lambda d, g, k: g["p2"].__setitem__("rc", 1))
    mutate(
        "frontend PASS line missing",
        lambda d, g, k: g["frontend"].__setitem__(
            "stdout",
            _replace_gate_line(
                g["frontend"].get("stdout", ""), P3_EXPECTED["frontend"]["line"]
            ),
        ),
    )
    mutate(
        "catalog PASS line missing",
        lambda d, g, k: g["catalog"].__setitem__(
            "stdout",
            _replace_gate_line(
                g["catalog"].get("stdout", ""), P3_EXPECTED["catalog"]["line"]
            ),
        ),
    )
    mutate(
        "p2 PASS line missing",
        lambda d, g, k: g["p2"].__setitem__(
            "stdout", _replace_gate_line(g["p2"].get("stdout", ""), P3_EXPECTED["p2"]["line"])
        ),
    )

    # --- frontend ledger ---
    mutate("frontend verdict blocked", lambda d, g, k: d["frontend"].__setitem__("verdict", "blocked"))
    mutate(
        "frontend network_refs=1",
        lambda d, g, k: d["frontend"]["counts"].__setitem__("network_refs", 1),
    )
    mutate(
        "frontend offline_adaptations=23",
        lambda d, g, k: d["frontend"]["counts"].__setitem__("offline_adaptations", 23),
    )
    mutate(
        "frontend policy network_enabled=true",
        lambda d, g, k: d["frontend"]["policy"].__setitem__("network_enabled", True),
    )
    mutate(
        "frontend policy holdouts_runtime_admitted=true",
        lambda d, g, k: d["frontend"]["policy"].__setitem__("holdouts_runtime_admitted", True),
    )
    mutate(
        "frontend runtime_claims=1",
        lambda d, g, k: d["frontend"].__setitem__("runtime_claims", 1),
    )
    mutate(
        "frontend ui binding promoted evidence_grade",
        lambda d, g, k: d["frontend"]["ui_bindings"][0].__setitem__(
            "evidence_grade", "original_runtime"
        ),
    )
    mutate(
        "frontend ui binding verified=false",
        lambda d, g, k: d["frontend"]["ui_bindings"][0].__setitem__("verified", False),
    )
    mutate(
        "frontend holdout runtime_admitted=true",
        lambda d, g, k: d["frontend"]["holdouts"][0].__setitem__("runtime_admitted", True),
    )
    mutate(
        "frontend holdout formal status",
        lambda d, g, k: d["frontend"]["holdouts"][0].__setitem__("status", "verified"),
    )
    mutate(
        "frontend b_needs_owner disagrees with b ledger",
        lambda d, g, k: d["frontend"].__setitem__("b_needs_owner", 9),
    )
    mutate(
        "frontend unapproved_b_claims=1",
        lambda d, g, k: d["frontend"].__setitem__("unapproved_b_claims", 1),
    )
    mutate(
        "frontend tests total_failed=1",
        lambda d, g, k: d["frontend"]["evidence"]["tests"].__setitem__("total_failed", 1),
    )
    mutate(
        "frontend flow_runtime accept log absent",
        lambda d, g, k: d["frontend"]["flow_runtime"].__setitem__("accept_log_present", False),
    )

    # --- catalog ledger ---
    mutate("catalog verdict fail", lambda d, g, k: d["catalog"].__setitem__("verdict", "fail"))
    mutate(
        "catalog column_identity_proven=true",
        lambda d, g, k: d["catalog"].__setitem__("column_identity_proven", True),
    )
    mutate(
        "catalog runtime_claims=1",
        lambda d, g, k: d["catalog"].__setitem__("runtime_claims", 1),
    )
    mutate(
        "catalog datatable_imports=1",
        lambda d, g, k: d["catalog"]["counts"].__setitem__("datatable_imports", 1),
    )
    mutate(
        "catalog shown column_semantics=1",
        lambda d, g, k: d["catalog"]["counts"].__setitem__("column_semantics", 1),
    )
    mutate(
        "catalog visibility visible_in_pie=true",
        lambda d, g, k: d["catalog"]["visibility"].__setitem__("visible_in_pie", True),
    )
    mutate(
        "catalog readback save_api_called=true",
        lambda d, g, k: d["catalog"]["readback"].__setitem__("save_api_called", True),
    )
    mutate(
        "catalog ref shape_sha256 malformed",
        lambda d, g, k: d["catalog"]["catalog_refs"][0].__setitem__("shape_sha256", "bad"),
    )
    mutate(
        "catalog display_fields widened",
        lambda d, g, k: d["catalog"]["display_fields"].append("columns"),
    )
    mutate(
        "catalog b claim runtime_admitted=true",
        lambda d, g, k: d["catalog"]["b_claims"][0].__setitem__("runtime_admitted", True),
    )
    mutate(
        "catalog holdout id dropped",
        lambda d, g, k: d["catalog"]["holdout_ids"].pop(),
    )
    mutate(
        "catalog counts catalog_refs=109",
        lambda d, g, k: d["catalog"]["counts"].__setitem__("catalog_refs", 109),
    )
    mutate(
        "catalog readback datatable_assets non-empty",
        lambda d, g, k: d["catalog"]["readback"].__setitem__(
            "datatable_assets", ["/Game/OriginalClient/DT_X"]
        ),
    )

    # --- B ledger ---
    mutate(
        "b ledger status not needs_owner",
        lambda d, g, k: d["b_needs_owner"].__setitem__("status", "owner_approved"),
    )
    mutate(
        "b entry status approved",
        lambda d, g, k: d["b_needs_owner"]["entries"][0].__setitem__("status", "approved"),
    )
    mutate(
        "b entry runtime_admitted=true",
        lambda d, g, k: d["b_needs_owner"]["entries"][0].__setitem__("runtime_admitted", True),
    )
    mutate(
        "b entry runtime_observation_recorded=true",
        lambda d, g, k: d["b_needs_owner"]["entries"][0].__setitem__(
            "runtime_observation_recorded", True
        ),
    )
    mutate(
        "b entry owner_decision approved",
        lambda d, g, k: d["b_needs_owner"]["entries"][0].__setitem__("owner_decision", "approved"),
    )
    mutate(
        "b observed_runtime_evidence non-empty",
        lambda d, g, k: d["b_needs_owner"].__setitem__(
            "observed_runtime_evidence", [{"id": "B01", "evidence": "runtime"}]
        ),
    )
    mutate(
        "b entry removed",
        lambda d, g, k: d["b_needs_owner"]["entries"].pop(),
    )

    # --- UI provenance (p2-ui-ledger hash on disk vs frontend ledger) ---
    mutate(
        "ui source disk sha mismatch",
        lambda d, g, k: k["ui_source"].__setitem__("sha256", "0" * 64),
    )
    mutate(
        "frontend ui source sha tampered",
        lambda d, g, k: next(
            s for s in d["frontend"]["sources"] if s.get("path") == P3_UI_SOURCE_REL
        ).__setitem__("sha256", "0" * 64),
    )
    mutate(
        "frontend ui source entry removed",
        lambda d, g, k: d["frontend"]["sources"].pop(
            next(
                i
                for i, s in enumerate(d["frontend"]["sources"])
                if s.get("path") == P3_UI_SOURCE_REL
            )
        ),
    )
    mutate(
        "ui source file missing",
        lambda d, g, k: k["ui_source"].__setitem__("exists", False),
    )

    rejected = 0
    accepted = []
    for name, fn in mutations:
        d = copy.deepcopy(ledgers)
        g = copy.deepcopy(gates)
        k = copy.deepcopy(disk)
        try:
            fn(d, g, k)
        except Exception as exc:  # mutation itself could not apply
            accepted.append("%s (mutation error: %s)" % (name, exc))
            continue
        _, errs = audit_p3(d, g, k, strict=True)
        if errs:
            rejected += 1
        else:
            accepted.append(name)

    if accepted:
        print(
            "ORIGINAL_REPLICA_P3_STATIC: SELF-TEST FAIL %d false promotion(s) accepted: %s"
            % (len(accepted), "; ".join(accepted))
        )
        return 1
    if rejected < 12:
        print(
            "ORIGINAL_REPLICA_P3_STATIC: SELF-TEST FAIL only %d negative cases (need >= 12)" % rejected
        )
        return 1
    print("ORIGINAL_REPLICA_P3_STATIC: SELF-TEST %d false promotions rejected" % rejected)
    return 0


# ---------------------------------------------------------------------------
# LXJ-721 (P4-01) static stage gate implementation (plan §8.4)
# ---------------------------------------------------------------------------


def audit_p4(ledgers: dict, gates: dict, disk: dict, strict: bool = True) -> tuple:
    errors = []
    sv = as_dict(ledgers.get("save"))
    bno = as_dict(ledgers.get("b_needs_owner"))
    facts = {
        "offline_save": 0,
        "roster": 0,
        "settings": 0,
        "ui_flow_refs": 0,
        "version_migration": 0,
        "b_needs_owner": 0,
        "unapproved_original_persistence_claims": 0,
    }

    # --- 1. executed sub-gates ---
    save_gate = as_dict(gates.get("save"))
    expected_save = p4_save_line(sv)
    if save_gate.get("rc") != 0:
        errors.append("gate[save]: exit code %r (expected 0)" % save_gate.get("rc"))
    save_lines = [ln.strip() for ln in str(save_gate.get("stdout") or "").splitlines() if ln.strip()]
    if strict:
        if expected_save not in save_lines:
            errors.append("gate[save]: expected PASS line missing: %s" % expected_save)
    else:
        if not any(ln.startswith(P4_SAVE_PREFIX) for ln in save_lines):
            errors.append("gate[save]: PASS line missing (prefix %r)" % P4_SAVE_PREFIX)
    p3_gate = as_dict(gates.get("p3"))
    if p3_gate.get("rc") != 0:
        errors.append("gate[p3]: exit code %r (expected 0)" % p3_gate.get("rc"))
    p3_lines = [ln.strip() for ln in str(p3_gate.get("stdout") or "").splitlines() if ln.strip()]
    if strict:
        if P3_PASS_LINE not in p3_lines:
            errors.append("gate[p3]: expected PASS line missing: %s" % P3_PASS_LINE)
    else:
        if not any(ln.startswith(P4_P3_PREFIX) for ln in p3_lines):
            errors.append("gate[p3]: PASS line missing (prefix %r)" % P4_P3_PREFIX)
    # NOTE: the p4_save.py --check sub-gate itself verifies every ledger field / source hash
    # / live tests.log / B ledger against disk. This function re-verifies independently
    # from the ledger + live B ledger so a lying --check stdout cannot promote the phase.

    # --- 2. save ledger invariants ---
    eq(errors, "save.schema_version", sv.get("schema_version"), 1)
    eq(errors, "save.phase", sv.get("phase"), "P4")
    eq(errors, "save.card", sv.get("card"), "LXJ-721")
    eq(errors, "save.scope", sv.get("scope"), "p4_offline_save_flow")
    eq(errors, "save.verdict", sv.get("verdict"), "pass")
    eq(errors, "save.evidence_grade", sv.get("evidence_grade"), "offline_adaptation")
    eq(errors, "save.original_client_executed", sv.get("original_client_executed"), False)
    eq(errors, "save.original_persistence_claimed", sv.get("original_persistence_claimed"), False)
    eq(errors, "save.network_enabled", sv.get("network_enabled"), False)
    note = sv.get("adaptation_note")
    if not isinstance(note, str) or "离线适配" not in note:
        errors.append("save.adaptation_note: must contain 离线适配")
    for key in ("offline_save", "roster", "settings", "version_migration", "corrupt_fallback"):
        val = sv.get(key)
        if is_int(val) and val == 1:
            facts[key] = 1
        elif strict:
            errors.append("strict: save.%s must be 1, got %r" % (key, val))
    ui = sv.get("ui_flow_refs")
    refs = sv.get("ui_flow_refs_list")
    if not is_int(ui):
        errors.append("save.ui_flow_refs: must be an integer, got %r" % (ui,))
        ui = 0
    if not isinstance(refs, list):
        errors.append("save.ui_flow_refs_list: missing or not a list")
        refs = []
    if ui != len(refs):
        errors.append(
            "save.ui_flow_refs: %d != ui_flow_refs_list length %d" % (ui, len(refs))
        )
    facts["ui_flow_refs"] = ui
    if strict and ui < P4_MIN_UI_FLOW_REFS:
        errors.append(
            "strict: ui_flow_refs must be >= %d, got %d" % (P4_MIN_UI_FLOW_REFS, ui)
        )
    for i, item in enumerate(refs):
        d = as_dict(item)
        rid = d.get("id")
        if not isinstance(rid, str) or not rid:
            errors.append("save.ui_flow_refs_list[%d]: missing id" % i)
            continue
        if d.get("flow") not in ("roster", "settings"):
            errors.append("save.ui_flow_refs_list[%s]: flow must be roster|settings" % rid)
        if d.get("evidence_grade") != "offline_adaptation":
            errors.append(
                "save.ui_flow_refs_list[%s]: evidence_grade must be offline_adaptation" % rid
            )
        if d.get("original_persistence_claimed") is not False:
            errors.append(
                "save.ui_flow_refs_list[%s]: original_persistence_claimed must be false" % rid
            )
            facts["unapproved_original_persistence_claims"] += 1
        for field in ("file", "must", "note"):
            val = d.get(field)
            if not isinstance(val, str) or not val.strip():
                errors.append("save.ui_flow_refs_list[%s]: %s missing" % (rid, field))
        if not is_int(d.get("min_refs")) or d.get("min_refs") < 1:
            errors.append("save.ui_flow_refs_list[%s]: min_refs must be positive int" % rid)
    eq(errors, "save.tests_failed", sv.get("tests_failed"), 0)
    eq(errors, "save.network_refs", sv.get("network_refs"), 0)
    if strict:
        tt = sv.get("tests_total")
        if not is_int(tt) or tt < P4_MIN_TESTS_TOTAL:
            errors.append(
                "strict: tests_total must be >= %d, got %r" % (P4_MIN_TESTS_TOTAL, tt)
            )
        ot = sv.get("offline_save_tests")
        if not is_int(ot) or ot < P4_MIN_OFFLINE_SAVE_TESTS:
            errors.append(
                "strict: offline_save_tests must be >= %d, got %r"
                % (P4_MIN_OFFLINE_SAVE_TESTS, ot)
            )
    tests = as_dict(sv.get("tests"))
    eq(errors, "save.tests.total vs tests_total", tests.get("total"), sv.get("tests_total"))
    eq(errors, "save.tests.failed vs tests_failed", tests.get("failed"), sv.get("tests_failed"))
    eq(
        errors,
        "save.tests.offline_save_tests",
        tests.get("offline_save_tests"),
        sv.get("offline_save_tests"),
    )

    # --- 3. B ledger (shared with P3: B01-B10 all stay needs_owner) ---
    b_facts = {"unapproved_b_claims": 0}
    audit_p3_b(errors, bno, b_facts)
    facts["b_needs_owner"] = b_facts.get("b_needs_owner", 0)
    facts["unapproved_original_persistence_claims"] += b_facts.get("unapproved_b_claims", 0)
    eq(errors, "b_needs_owner vs save ledger", facts["b_needs_owner"], sv.get("b_needs_owner"))
    if strict and facts["b_needs_owner"] != 10:
        errors.append("strict: b_needs_owner must be 10, got %d" % facts["b_needs_owner"])

    # --- 4. claims (evidence grades + no unapproved original-persistence claim) ---
    claims = sv.get("claims")
    if not isinstance(claims, list):
        errors.append("save.claims: missing or not a list")
        claims = []
    has_orig_timing = False
    for i, item in enumerate(claims):
        d = as_dict(item)
        cid = d.get("id")
        if not isinstance(cid, str) or not cid:
            errors.append("save.claims[%d]: missing id" % i)
            continue
        grade = d.get("evidence_grade")
        if grade not in ("offline_adaptation", "needs_owner"):
            errors.append(
                "save.claims[%s]: evidence_grade must be offline_adaptation|needs_owner, got %r"
                % (cid, grade)
            )
        if cid == "original_save_timing" and grade == "needs_owner":
            has_orig_timing = True
        if d.get("original_persistence_claimed") is not False:
            errors.append(
                "save.claims[%s]: original_persistence_claimed must be false" % cid
            )
            facts["unapproved_original_persistence_claims"] += 1
    if not has_orig_timing:
        errors.append(
            "save.claims: original_save_timing with evidence_grade=needs_owner missing"
        )
    eq(
        errors,
        "save.unapproved_original_persistence_claims",
        sv.get("unapproved_original_persistence_claims"),
        facts["unapproved_original_persistence_claims"],
    )
    if facts["unapproved_original_persistence_claims"] != 0:
        errors.append(
            "unapproved_original_persistence_claims must be 0, got %d"
            % facts["unapproved_original_persistence_claims"]
        )
    if strict and facts["unapproved_original_persistence_claims"] != 0:
        errors.append(
            "strict: unapproved_original_persistence_claims must be 0, got %d"
            % facts["unapproved_original_persistence_claims"]
        )
    return facts, errors


def load_ledgers_p4() -> tuple:
    ledgers = {}
    errors = []
    for key, rel in P4_LEDGER_RELS.items():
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
    return ledgers, {}, errors


def run_gates_p4() -> dict:
    gates = {}
    for key in ("save", "p3"):
        spec = P4_EXPECTED[key]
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
                timeout=3600,
            )
            entry["rc"] = proc.returncode
            entry["stdout"] = proc.stdout or ""
            entry["stderr"] = proc.stderr or ""
        except subprocess.TimeoutExpired:
            entry["stderr"] = "timeout after 3600s"
        except OSError as exc:
            entry["stderr"] = "%s: %s" % (type(exc).__name__, exc)
        gates[key] = entry
    return gates


def build_payload_p4(args, facts: dict, errors: list, gates: dict, ledgers: dict, disk: dict) -> dict:
    sv = as_dict(ledgers.get("save"))
    subgates = {}
    for key, gate in gates.items():
        spec = P4_EXPECTED[key]
        expected_line = p4_save_line(sv) if key == "save" else spec["line"]
        lines = [ln.strip() for ln in str(gate.get("stdout") or "").splitlines() if ln.strip()]
        subgates[key] = {
            "command": gate.get("command"),
            "rc": gate.get("rc"),
            "expected_line": expected_line,
            "line_found": expected_line in lines,
            "stdout_tail": lines[-4:],
            "stderr_tail": [
                ln for ln in str(gate.get("stderr") or "").splitlines() if ln.strip()
            ][-4:],
        }
    return {
        "schema_version": 1,
        "tool": "Tools/audit_original_replica.py",
        "card": "LXJ-721",
        "phase": "P4",
        "gate": "static",
        "strict": bool(args.strict),
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "verdict": "pass" if not errors else "fail",
        "line": p4_static_line(facts.get("ui_flow_refs", 0)) if not errors else None,
        "facts": facts,
        "subgates": subgates,
        "errors": list(errors),
        "policy_note": (
            "PASS covers only the closed static/offline P4 subset of plan section 8.4 "
            "(LXJ-721 offline save/flow). Evidence grade is offline_adaptation only: local "
            "USaveGame slots under the project's own Saved/SaveGames, not the original "
            "client's protocol, save timing or world persistence. B01-B10 remain needs_owner "
            "(B10 = original save timing/account/world persistence is not claimed)."
        ),
        "inputs": {
            "ledgers": {key: file_sha(rel) for key, rel in P4_LEDGER_RELS.items()},
            "tools": {
                key: file_sha(spec["args"][0]) for key, spec in P4_EXPECTED.items()
            },
            "save_sources": {rel: file_sha(rel) for rel in P4_SAVE_SOURCE_RELS},
        },
    }


def run_p4(args) -> int:
    ledgers, disk, load_errors = load_ledgers_p4()
    gates = run_gates_p4()
    if args.self_test:
        return run_self_test_p4(ledgers, gates, disk, load_errors)

    facts, errors = audit_p4(ledgers, gates, disk, strict=args.strict)
    errors = list(load_errors) + errors
    payload = build_payload_p4(args, facts, errors, gates, ledgers, disk)
    try:
        write_evidence(payload, P4_EVIDENCE_REL)
    except Exception as exc:  # noqa: BLE001 - evidence write failure is a gate failure
        errors = list(errors) + [
            "evidence: could not write %s: %s" % (P4_EVIDENCE_REL, exc)
        ]

    if errors:
        print("ORIGINAL_REPLICA_P4_STATIC: FAIL (%d issues)" % len(errors))
        for item in errors[:60]:
            print("  - " + item)
        return 1
    print(p4_static_line(facts["ui_flow_refs"]))
    return 0


def run_self_test_p4(ledgers: dict, gates: dict, disk: dict, load_errors: list) -> int:
    if load_errors:
        print(
            "ORIGINAL_REPLICA_P4_STATIC: SELF-TEST FAIL base ledgers could not be loaded: %s"
            % "; ".join(load_errors[:3])
        )
        return 1
    _, base_errors = audit_p4(
        copy.deepcopy(ledgers), copy.deepcopy(gates), copy.deepcopy(disk), strict=True
    )
    if base_errors:
        print(
            "ORIGINAL_REPLICA_P4_STATIC: SELF-TEST FAIL base state is not clean (%d issues): %s"
            % (len(base_errors), "; ".join(base_errors[:4]))
        )
        return 1

    mutations = []

    def mutate(name, fn):
        mutations.append((name, fn))

    # --- executed sub-gate results ---
    mutate("save gate rc=1", lambda d, g, k: g["save"].__setitem__("rc", 1))
    mutate(
        "save gate PASS line removed",
        lambda d, g, k: g["save"].__setitem__("stdout", "ORIGINAL_REPLICA_P4_SAVE: FAIL (1 issues)\n"),
    )
    mutate(
        "save gate expected tests_total tampered",
        lambda d, g, k: g["save"].__setitem__(
            "stdout", _replace_gate_line(g["save"].get("stdout", ""), p4_save_line(d["save"])).replace("tests_total=185", "tests_total=999")
        ),
    )
    mutate("p3 gate rc=1", lambda d, g, k: g["p3"].__setitem__("rc", 1))
    mutate(
        "p3 gate PASS line removed",
        lambda d, g, k: g["p3"].__setitem__("stdout", "ORIGINAL_REPLICA_P3_STATIC: FAIL (1 issues)\n"),
    )

    # --- save ledger header / policy ---
    mutate("save.verdict=fail", lambda d, g, k: d["save"].__setitem__("verdict", "fail"))
    mutate("save.scope wrong", lambda d, g, k: d["save"].__setitem__("scope", "something_else"))
    mutate("save.phase wrong", lambda d, g, k: d["save"].__setitem__("phase", "P3"))
    mutate(
        "save.evidence_grade promoted",
        lambda d, g, k: d["save"].__setitem__("evidence_grade", "original_runtime"),
    )
    mutate(
        "save.original_client_executed true",
        lambda d, g, k: d["save"].__setitem__("original_client_executed", True),
    )
    mutate(
        "save.original_persistence_claimed true",
        lambda d, g, k: d["save"].__setitem__("original_persistence_claimed", True),
    )
    mutate(
        "save.network_enabled true",
        lambda d, g, k: d["save"].__setitem__("network_enabled", True),
    )
    mutate(
        "save.adaptation_note without 离线适配",
        lambda d, g, k: d["save"].__setitem__("adaptation_note", "local save only"),
    )

    # --- save ledger flags ---
    mutate("save.offline_save=0", lambda d, g, k: d["save"].__setitem__("offline_save", 0))
    mutate("save.roster=0", lambda d, g, k: d["save"].__setitem__("roster", 0))
    mutate("save.settings=0", lambda d, g, k: d["save"].__setitem__("settings", 0))
    mutate(
        "save.version_migration=0",
        lambda d, g, k: d["save"].__setitem__("version_migration", 0),
    )
    mutate(
        "save.corrupt_fallback='1' string",
        lambda d, g, k: d["save"].__setitem__("corrupt_fallback", "1"),
    )

    # --- ui flow refs ---
    mutate("save.ui_flow_refs=7", lambda d, g, k: d["save"].__setitem__("ui_flow_refs", 7))
    mutate(
        "ui_flow_refs_list entry evidence_grade promoted",
        lambda d, g, k: d["save"]["ui_flow_refs_list"][0].__setitem__(
            "evidence_grade", "original_runtime"
        ),
    )
    mutate(
        "ui_flow_refs_list entry original_persistence_claimed true",
        lambda d, g, k: d["save"]["ui_flow_refs_list"][0].__setitem__(
            "original_persistence_claimed", True
        ),
    )
    mutate(
        "ui_flow_refs_list entry flow=login",
        lambda d, g, k: d["save"]["ui_flow_refs_list"][0].__setitem__("flow", "login"),
    )
    mutate(
        "ui_flow_refs_list entry must removed",
        lambda d, g, k: d["save"]["ui_flow_refs_list"][0].__setitem__("must", ""),
    )
    mutate(
        "ui_flow_refs_list entry note removed",
        lambda d, g, k: d["save"]["ui_flow_refs_list"][0].__setitem__("note", ""),
    )
    mutate(
        "ui_flow_refs_list entry min_refs=0",
        lambda d, g, k: d["save"]["ui_flow_refs_list"][0].__setitem__("min_refs", 0),
    )
    mutate(
        "ui_flow_refs count mismatch",
        lambda d, g, k: d["save"].__setitem__("ui_flow_refs", 11),
    )

    # --- tests / network ---
    mutate("save.tests_failed=1", lambda d, g, k: d["save"].__setitem__("tests_failed", 1))
    mutate("save.tests_total=100", lambda d, g, k: d["save"].__setitem__("tests_total", 100))
    mutate(
        "save.offline_save_tests=2",
        lambda d, g, k: d["save"].__setitem__("offline_save_tests", 2),
    )
    mutate(
        "save.tests.total mismatch",
        lambda d, g, k: d["save"]["tests"].__setitem__("total", 999),
    )
    mutate(
        "save.tests.offline_save_tests mismatch",
        lambda d, g, k: d["save"]["tests"].__setitem__("offline_save_tests", 9),
    )
    mutate("save.network_refs=1", lambda d, g, k: d["save"].__setitem__("network_refs", 1))

    # --- B ledger ---
    mutate(
        "b ledger B10 owner_decision approved",
        lambda d, g, k: d["b_needs_owner"]["entries"][9].__setitem__(
            "owner_decision", "approved"
        ),
    )
    mutate(
        "b ledger B05 runtime_admitted true",
        lambda d, g, k: d["b_needs_owner"]["entries"][4].__setitem__("runtime_admitted", True),
    )
    mutate(
        "b ledger entry dropped",
        lambda d, g, k: d["b_needs_owner"]["entries"].pop(),
    )
    mutate(
        "save.b_needs_owner=9",
        lambda d, g, k: d["save"].__setitem__("b_needs_owner", 9),
    )

    # --- claims ---
    def _drop_orig_timing(d, g, k):
        d["save"]["claims"] = [
            c for c in d["save"]["claims"] if c.get("id") != "original_save_timing"
        ]

    def _promote_orig_timing(d, g, k):
        for c in d["save"]["claims"]:
            if c.get("id") == "original_save_timing":
                c["evidence_grade"] = "offline_adaptation"

    def _claim_persistence(d, g, k):
        d["save"]["claims"][0]["original_persistence_claimed"] = True

    mutate("claims original_save_timing removed", _drop_orig_timing)
    mutate("claims original_save_timing upgraded", _promote_orig_timing)
    mutate("claims original_persistence_claimed true", _claim_persistence)
    mutate(
        "save.unapproved_original_persistence_claims=1",
        lambda d, g, k: d["save"].__setitem__("unapproved_original_persistence_claims", 1),
    )

    rejected = 0
    accepted = []
    for name, fn in mutations:
        d = copy.deepcopy(ledgers)
        g = copy.deepcopy(gates)
        k = copy.deepcopy(disk)
        try:
            fn(d, g, k)
        except Exception as exc:  # mutation itself could not apply
            accepted.append("%s (mutation error: %s)" % (name, exc))
            continue
        _, errs = audit_p4(d, g, k, strict=True)
        if errs:
            rejected += 1
        else:
            accepted.append(name)

    if accepted:
        print(
            "ORIGINAL_REPLICA_P4_STATIC: SELF-TEST FAIL %d false promotion(s) accepted: %s"
            % (len(accepted), "; ".join(accepted))
        )
        return 1
    if rejected < 12:
        print(
            "ORIGINAL_REPLICA_P4_STATIC: SELF-TEST FAIL only %d negative cases (need >= 12)" % rejected
        )
        return 1
    print("ORIGINAL_REPLICA_P4_STATIC: SELF-TEST %d false promotions rejected" % rejected)
    return 0


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--phase", choices=["P2", "P3", "P4"], required=True, help="stage phase to audit"
    )
    parser.add_argument(
        "--gate",
        choices=["static"],
        help="P3/P4 gate kind (required with --phase P3/P4; plan sections 7.4 and 8.4)",
    )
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

    if args.phase == "P3":
        if args.gate != "static":
            print(
                "usage: --phase P3 requires --gate static "
                "(py Tools/audit_original_replica.py --phase P3 --gate static --strict)",
                file=sys.stderr,
            )
            return 2
        return run_p3(args)
    if args.phase == "P4":
        if args.gate != "static":
            print(
                "usage: --phase P4 requires --gate static "
                "(py Tools/audit_original_replica.py --phase P4 --gate static --strict)",
                file=sys.stderr,
            )
            return 2
        return run_p4(args)
    if args.gate is not None:
        print("usage: --gate is only valid with --phase P3/P4", file=sys.stderr)
        return 2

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
