"""P3-02 offline shape-only catalog (LXJ-719; 2026 rebase LXJ-767).

Source of truth: Assets/OriginalClient/manifests/c03-shape-source-2026.json (110 tables,
shape statistics only; derived by LXJ-765 from Docs/recon/c-c03.json for the 88 byte-identical
tables and from the installed 2026 client decode for the 22 changed tables).
Outputs (all staging_only):
  Assets/OriginalClient/staging/c03-shape-catalog-2026.json  (read by WBP_P3Catalog)
  Assets/OriginalClient/manifests/p3-catalog-plan.json (+ .schema.json)
  Assets/OriginalClient/manifests/p3-catalog-ledger.json (+ .schema.json)
  Saved/OriginalClient/p3-02/build/build-evidence.json
  Saved/OriginalClient/p3-02/readback/readback-evidence.json
The frozen LXJ-719 2025 staging (Assets/OriginalClient/staging/c03-shape-catalog.json,
sha256 d08edfed...) is kept unchanged as the 2026 downstream tool's pinned input (LXJ-765).

Shown fields are the 7 proven shape fields only:
  logical_path, type, version_base, rows, uniform_columns, status, encoding_heuristic
uniform_columns stays null when the source says null. No column names, column
semantics, gameplay values or DataTable rows are admitted (column_semantics=0,
datatable_imports=0, datatable_assets=0). B01-B10 stay needs_owner.
"""
import argparse
import copy
import hashlib
import json
import re
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))
import p2_character as core  # noqa: E402

ROOT = core.ROOT
CARD = "LXJ-719"
SCOPE = "p3_offline_catalog"

MANIFEST_DIR = "Assets/OriginalClient/manifests"
PLAN_REL = MANIFEST_DIR + "/p3-catalog-plan.json"
PLAN_SCHEMA_REL = MANIFEST_DIR + "/p3-catalog-plan.schema.json"
LEDGER_REL = MANIFEST_DIR + "/p3-catalog-ledger.json"
LEDGER_SCHEMA_REL = MANIFEST_DIR + "/p3-catalog-ledger.schema.json"
STAGING_REL = "Assets/OriginalClient/staging/c03-shape-catalog-2026.json"

SOURCE_REL = "Assets/OriginalClient/manifests/c03-shape-source-2026.json"
CATALOG_ID = "p3-c03-shape-catalog-2026-v1"
B_REL = "Docs/recon/b-needs-owner.json"
CONTRACTS_REL = "Docs/recon/consumer-contracts.json"
FRONTEND_LEDGER_REL = MANIFEST_DIR + "/p3-frontend-ledger.json"

EVIDENCE_DIR_REL = "Saved/OriginalClient/p3-02"
BUILD_DIR_REL = EVIDENCE_DIR_REL + "/build"
BUILD_SPEC_REL = BUILD_DIR_REL + "/run-spec.json"
BUILD_OUT_REL = BUILD_DIR_REL + "/import-output.json"
BUILD_LOG_REL = BUILD_DIR_REL + "/ue-build.log"
BUILD_STDOUT_REL = BUILD_DIR_REL + "/ue-build.stdout.txt"
BUILD_STDERR_REL = BUILD_DIR_REL + "/ue-build.stderr.txt"
BUILD_EVIDENCE_REL = BUILD_DIR_REL + "/build-evidence.json"
READBACK_DIR_REL = EVIDENCE_DIR_REL + "/readback"
READBACK_INPUT_REL = READBACK_DIR_REL + "/readback-input.json"
READBACK_OUT_REL = READBACK_DIR_REL + "/readback-output.json"
READBACK_LOG_REL = READBACK_DIR_REL + "/ue-readback.log"
READBACK_STDOUT_REL = READBACK_DIR_REL + "/ue-readback.stdout.txt"
READBACK_STDERR_REL = READBACK_DIR_REL + "/ue-readback.stderr.txt"
READBACK_EVIDENCE_REL = READBACK_DIR_REL + "/readback-evidence.json"

UE_BUILD_SCRIPT_REL = "Tools/original_import/ue_p3_catalog_build.py"
UE_READBACK_SCRIPT_REL = "Tools/original_import/ue_p3_catalog_readback.py"
UE_TARGET_PATH = "/Game/OriginalClient/P3/ui"
WBP_ASSET_NAME = "WBP_P3Catalog"
WBP_PARENT_CLASS = "LXJOriginalPanelWidget"
WBP_GENERATED_CLASS = WBP_ASSET_NAME + "_C"

BUILD_MARKER = "P3_CATALOG_BUILD_RUN"
READBACK_MARKER = "P3_CATALOG_READBACK_RUN"

DISPLAY_FIELDS = ["logical_path", "type", "version_base", "rows", "uniform_columns", "status", "encoding_heuristic"]
SOURCE_FIELDS = ["logical_path", "type", "version_base", "rows", "uniform_columns", "profiled", "status", "encoding_heuristic"]
HOLDOUT_IDS = ["C03-H1", "C03-H2", "C03-H3", "C03-H4"]
B_IDS = ["B%02d" % i for i in range(1, 11)]

EXPECTED_TABLES = 110
EXPECTED_CATALOG_REFS = 110
EXPECTED_SHOWN_FIELDS = 7
EXPECTED_UNIFORM = 87
EXPECTED_VARYING = 23
EXPECTED_GROUPS = {"Resource": 66, "Resource/Client": 32, "Resource/InsDungeonScript": 6, "Resource/QuestScript": 6}
EXPECTED_GROUP_COUNT = 4
EXPECTED_B_NEEDS_OWNER = 10
EXPECTED_UNAPPROVED_B = 0
EXPECTED_COLUMN_SEMANTICS = 0
EXPECTED_DATATABLE_IMPORTS = 0
EXPECTED_DATATABLE_ASSETS = 0
EXPECTED_WIDGET_COUNT = 889
EXPECTED_CLASS_COUNTS = {"CanvasPanel": 1, "ScrollBox": 1, "VerticalBox": 1, "HorizontalBox": 110, "TextBlock": 776}

EXPECTED_SOURCE_CHECKS = {
    "blocked": 0,
    "decoded": 110,
    "decoded_bytes": 12558476,
    "decoded_encoding_heuristic": {"binary": 20, "cp949": 31, "utf-8": 59},
    "profiled_columns": 1080,
    "profiled_rows": 142228,
    "tables": 110,
    "uniform_width_tables": 87,
    "varying_width_tables": 23,
    "version_bases": {"15042016": 29, "20040308": 42, "20150413": 12, "20230131": 27},
}

TITLE_TEXT = "P3 原版表形状目录（110 表，仅 7 个已证字段）"
HINT_TEXT = "仅目录形状；列语义未证；未接入玩法数据；离线只读（无网络）"

BASELINE_GROUPS = [
    "frozen_sources",
    "p2_ui_assets",
    "p1p2_assets",
    "content_data_dt",
    "p2_manifests",
    "p3_frontend_manifests",
    "recon_frozen",
]

# Tokens that would mean column semantics / gameplay values leaked into the UI.
FORBIDDEN_COLUMN_TOKENS = ["named_columns", "gameplay_values", "column_name"]


class GateError(Exception):
    pass


def must(condition, message):
    if not condition:
        raise GateError(message)


def log_line(text):
    core.log_line(text)


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def canonical_json(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def canonical_sha256(obj):
    return sha256_text(canonical_json(obj))


def flip_hash(value):
    first = "0" if value[0] != "0" else "1"
    return first + value[1:]


# ------------------------------------------------------------------ schemas ----

STAGING_SCHEMA = {
    "title": "LXJ-719 p3-catalog shape-only staging",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "schema_version", "catalog_id", "staging_only", "column_identity_proven",
        "source_path", "source_sha256", "source_checks", "holdout_ids",
        "display_fields", "groups", "tables",
    ],
    "properties": {
        "schema_version": {"const": 1},
        "catalog_id": {"const": CATALOG_ID},
        "staging_only": {"const": True},
        "column_identity_proven": {"const": False},
        "source_path": {"const": SOURCE_REL},
        "source_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
        "source_checks": {"type": "object"},
        "holdout_ids": {"type": "array", "minItems": 4, "maxItems": 4, "uniqueItems": True, "items": {"enum": HOLDOUT_IDS}},
        "display_fields": {"type": "array", "minItems": 7, "maxItems": 7, "uniqueItems": True, "items": {"enum": DISPLAY_FIELDS}},
        "groups": {
            "type": "array", "minItems": EXPECTED_GROUP_COUNT, "maxItems": EXPECTED_GROUP_COUNT,
            "items": {
                "type": "object", "additionalProperties": False, "required": ["group", "count"],
                "properties": {"group": {"type": "string"}, "count": {"type": "integer", "minimum": 1}},
            },
        },
        "tables": {
            "type": "array", "minItems": EXPECTED_TABLES, "maxItems": EXPECTED_TABLES,
            "items": {
                "type": "object", "additionalProperties": False, "required": DISPLAY_FIELDS,
                "properties": {
                    "logical_path": {"type": "string", "minLength": 1},
                    "type": {"type": "integer"},
                    "version_base": {"type": "integer"},
                    "rows": {"type": "integer", "minimum": 0},
                    "uniform_columns": {"type": ["integer", "null"], "minimum": 0},
                    "status": {"enum": ["decoded"]},
                    "encoding_heuristic": {"enum": ["binary", "cp949", "utf-8"]},
                },
            },
        },
    },
}

PLAN_SCHEMA = {
    "title": "LXJ-719 p3-catalog plan",
    "type": "object",
    "required": [
        "schema_version", "plan_id", "phase", "card", "scope", "source", "staging",
        "scope_contract", "groups", "umg", "baseline_groups", "ledger_path",
    ],
    "properties": {
        "schema_version": {"const": 1},
        "plan_id": {"const": "LXJ-719-p3-offline-catalog-plan"},
        "phase": {"const": "P3"},
        "card": {"const": CARD},
        "scope": {"const": SCOPE},
        "source": {"type": "object"},
        "staging": {"type": "object"},
        "scope_contract": {"type": "object"},
        "groups": {"type": "array", "minItems": EXPECTED_GROUP_COUNT, "maxItems": EXPECTED_GROUP_COUNT, "items": {"type": "object"}},
        "umg": {"type": "object"},
        "baseline_groups": {"type": "array", "minItems": len(BASELINE_GROUPS), "maxItems": len(BASELINE_GROUPS), "items": {"type": "string"}},
        "ledger_path": {"const": LEDGER_REL},
    },
}

_FILE_REF_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["path", "sha256", "byte_size"],
    "properties": {
        "path": {"type": "string", "minLength": 1},
        "sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
        "byte_size": {"type": "integer", "minimum": 0},
    },
}

LEDGER_SCHEMA = {
    "title": "LXJ-719 p3-catalog ledger",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "schema_version", "ledger_id", "phase", "card", "scope", "verdict",
        "staging_only", "column_identity_proven", "formal_import_admitted", "runtime_claims",
        "original_client_executed", "network_enabled", "evidence_grade",
        "source", "staging", "plan", "plan_schema", "ledger_schema",
        "display_fields", "holdout_ids", "source_checks", "groups", "counts",
        "b_claims", "b_needs_owner", "unapproved_b_claims", "catalog_refs",
        "baseline", "build", "readback", "visibility",
    ],
    "properties": {
        "schema_version": {"const": 1},
        "ledger_id": {"const": "LXJ-719-p3-offline-catalog-ledger"},
        "phase": {"const": "P3"},
        "card": {"const": CARD},
        "scope": {"const": SCOPE},
        "verdict": {"enum": ["assembled", "pass", "fail"]},
        "staging_only": {"const": True},
        "column_identity_proven": {"const": False},
        "formal_import_admitted": {"const": False},
        "runtime_claims": {"const": 0},
        "original_client_executed": {"const": False},
        "network_enabled": {"const": False},
        "evidence_grade": {"const": "offline_shape_only"},
        "source": _FILE_REF_SCHEMA,
        "staging": _FILE_REF_SCHEMA,
        "plan": _FILE_REF_SCHEMA,
        "plan_schema": _FILE_REF_SCHEMA,
        "ledger_schema": _FILE_REF_SCHEMA,
        "display_fields": {"type": "array", "minItems": 7, "maxItems": 7, "uniqueItems": True, "items": {"enum": DISPLAY_FIELDS}},
        "holdout_ids": {"type": "array", "minItems": 4, "maxItems": 4, "uniqueItems": True, "items": {"enum": HOLDOUT_IDS}},
        "source_checks": {"type": "object"},
        "groups": {
            "type": "array", "minItems": EXPECTED_GROUP_COUNT, "maxItems": EXPECTED_GROUP_COUNT,
            "items": {
                "type": "object", "additionalProperties": False, "required": ["group", "count"],
                "properties": {"group": {"type": "string"}, "count": {"type": "integer", "minimum": 1}},
            },
        },
        "counts": {
            "type": "object", "additionalProperties": False,
            "required": [
                "tables", "catalog_refs", "shown_fields", "column_semantics",
                "datatable_imports", "datatable_assets", "b_needs_owner",
                "unapproved_b_claims", "uniform_width_tables", "varying_width_tables", "groups",
            ],
            "properties": {
                "tables": {"const": EXPECTED_TABLES},
                "catalog_refs": {"const": EXPECTED_CATALOG_REFS},
                "shown_fields": {"const": EXPECTED_SHOWN_FIELDS},
                "column_semantics": {"const": EXPECTED_COLUMN_SEMANTICS},
                "datatable_imports": {"const": EXPECTED_DATATABLE_IMPORTS},
                "datatable_assets": {"const": EXPECTED_DATATABLE_ASSETS},
                "b_needs_owner": {"const": EXPECTED_B_NEEDS_OWNER},
                "unapproved_b_claims": {"const": EXPECTED_UNAPPROVED_B},
                "uniform_width_tables": {"const": EXPECTED_UNIFORM},
                "varying_width_tables": {"const": EXPECTED_VARYING},
                "groups": {"const": EXPECTED_GROUP_COUNT},
            },
        },
        "b_claims": {
            "type": "array", "minItems": 10, "maxItems": 10,
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["id", "status", "runtime_admitted"],
                "properties": {
                    "id": {"enum": B_IDS},
                    "status": {"const": "needs_owner"},
                    "runtime_admitted": {"const": False},
                },
            },
        },
        "b_needs_owner": {"const": EXPECTED_B_NEEDS_OWNER},
        "unapproved_b_claims": {"const": EXPECTED_UNAPPROVED_B},
        "catalog_refs": {
            "type": "array", "minItems": EXPECTED_CATALOG_REFS, "maxItems": EXPECTED_CATALOG_REFS,
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["logical_path", "shape_sha256"],
                "properties": {
                    "logical_path": {"type": "string", "minLength": 1},
                    "shape_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                },
            },
        },
        "baseline": {
            "type": "object", "additionalProperties": False, "required": ["groups"],
            "properties": {
                "groups": {
                    "type": "object", "additionalProperties": False, "required": BASELINE_GROUPS,
                    "properties": {
                        name: {"type": "array", "items": _FILE_REF_SCHEMA} for name in BASELINE_GROUPS
                    },
                },
            },
        },
        "build": {
            "anyOf": [
                {"type": "null"},
                {
                    "type": "object",
                    "required": ["evidence", "marker", "ok", "verdict", "engine_version", "entry_rows", "static_tree"],
                    "properties": {
                        "evidence": _FILE_REF_SCHEMA,
                        "marker": {"const": BUILD_MARKER},
                        "ok": {"const": True},
                        "verdict": {"const": "pass"},
                        "engine_version": {"const": core.EXPECTED_ENGINE_VERSION},
                        "entry_rows": {"const": EXPECTED_TABLES},
                        "static_tree": {"type": "object"},
                    },
                },
            ],
        },
        "readback": {
            "anyOf": [
                {"type": "null"},
                {
                    "type": "object",
                    "required": [
                        "evidence", "marker", "ok", "verdict", "engine_version", "read_only",
                        "save_api_called", "build_api_called", "registry_assets", "datatable_assets",
                        "widget_blueprint", "static_tree_sha256", "entries", "source_match",
                        "shown_fields", "column_semantics", "widget_count", "root_widget", "root_class",
                    ],
                    "properties": {
                        "evidence": _FILE_REF_SCHEMA,
                        "marker": {"const": READBACK_MARKER},
                        "ok": {"const": True},
                        "verdict": {"const": "pass"},
                        "engine_version": {"const": core.EXPECTED_ENGINE_VERSION},
                        "read_only": {"const": True},
                        "save_api_called": {"const": False},
                        "build_api_called": {"const": False},
                        "registry_assets": {"type": "array"},
                        "datatable_assets": {"type": "array", "minItems": 0, "maxItems": 0},
                        "widget_blueprint": {"type": "object"},
                        "static_tree_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                        "entries": {"const": EXPECTED_TABLES},
                        "source_match": {"const": EXPECTED_TABLES},
                        "shown_fields": {"const": EXPECTED_SHOWN_FIELDS},
                        "column_semantics": {"const": EXPECTED_COLUMN_SEMANTICS},
                        "widget_count": {"const": EXPECTED_WIDGET_COUNT},
                        "root_widget": {"const": "P3Root"},
                        "root_class": {"const": "CanvasPanel"},
                    },
                },
            ],
        },
        "visibility": {
            "type": "object", "additionalProperties": False,
            "required": ["widget_blueprint_asset", "visible_in_pie", "note"],
            "properties": {
                "widget_blueprint_asset": {"const": UE_TARGET_PATH + "/" + WBP_ASSET_NAME},
                "visible_in_pie": {"const": False},
                "note": {"type": "string"},
            },
        },
    },
}


# -------------------------------------------------------------- source data ----

def validate_source(source):
    must(isinstance(source, dict), "c-c03.json is not an object")
    must(source.get("checks") == EXPECTED_SOURCE_CHECKS, "c-c03 checks differ from the contract constants")
    tables = source.get("tables")
    must(isinstance(tables, list) and len(tables) == EXPECTED_TABLES, "c-c03 tables must be exactly 110")
    for index, table in enumerate(tables):
        must(isinstance(table, dict), "source table %d is not an object" % index)
        must(set(table.keys()) == set(SOURCE_FIELDS), "source table %d keys changed: %r" % (index, sorted(table.keys())))
        must(isinstance(table["logical_path"], str) and table["logical_path"], "source table %d logical_path" % index)
        for name in ("type", "version_base", "rows"):
            must(isinstance(table[name], int) and not isinstance(table[name], bool), "source table %d field %s is not int" % (index, name))
        must(table["uniform_columns"] is None or (isinstance(table["uniform_columns"], int) and not isinstance(table["uniform_columns"], bool)),
             "source table %d uniform_columns type" % index)
        must(isinstance(table["status"], str) and table["status"], "source table %d status" % index)
        must(isinstance(table["encoding_heuristic"], str) and table["encoding_heuristic"], "source table %d encoding_heuristic" % index)
        must(isinstance(table["profiled"], (dict, list, bool, type(None))), "source table %d profiled type" % index)


def shape_of(table):
    return {name: table[name] for name in DISPLAY_FIELDS}


def shape_hash(shape):
    return canonical_sha256(shape)


def group_of(logical_path):
    return logical_path.rsplit("/", 1)[0] if "/" in logical_path else ""


def compute_groups(shapes):
    counts = {}
    for shape in shapes:
        g = group_of(shape["logical_path"])
        counts[g] = counts.get(g, 0) + 1
    ordered = sorted(counts.keys(), key=lambda name: (0 if name == "" else 1, name))
    return [{"group": name, "count": counts[name]} for name in ordered]


def build_staging(source, source_sha):
    validate_source(source)
    shapes = sorted((shape_of(t) for t in source["tables"]), key=lambda s: s["logical_path"])
    must(len(shapes) == EXPECTED_TABLES, "shape count != 110")
    must(len({s["logical_path"] for s in shapes}) == EXPECTED_TABLES, "duplicate logical_path in source")
    groups = compute_groups(shapes)
    must({g["group"]: g["count"] for g in groups} == EXPECTED_GROUPS, "group counts differ from contract")
    uniform = sum(1 for s in shapes if s["uniform_columns"] is not None)
    varying = sum(1 for s in shapes if s["uniform_columns"] is None)
    must(uniform == EXPECTED_UNIFORM and varying == EXPECTED_VARYING, "uniform/varying counts differ from contract")
    staging = {
        "schema_version": 1,
        "catalog_id": CATALOG_ID,
        "staging_only": True,
        "column_identity_proven": False,
        "source_path": SOURCE_REL,
        "source_sha256": source_sha,
        "source_checks": source["checks"],
        "holdout_ids": list(HOLDOUT_IDS),
        "display_fields": list(DISPLAY_FIELDS),
        "groups": groups,
        "tables": shapes,
    }
    errors = core.validate_schema(staging, STAGING_SCHEMA, root=STAGING_SCHEMA)
    must(not errors, "staging schema errors: " + "; ".join(errors[:5]))
    return staging


def build_plan(source, staging):
    staging_path = ROOT / STAGING_REL
    return {
        "schema_version": 1,
        "plan_id": "LXJ-719-p3-offline-catalog-plan",
        "phase": "P3",
        "card": CARD,
        "scope": SCOPE,
        "source": core.file_ref(SOURCE_REL),
        "staging": {
            "path": STAGING_REL,
            "sha256": core.sha256_file(staging_path),
            "byte_size": staging_path.stat().st_size,
            "tables": len(staging["tables"]),
        },
        "scope_contract": {
            "staging_only": True,
            "column_identity_proven": False,
            "shape_fields_only": True,
            "shown_fields": list(DISPLAY_FIELDS),
            "column_semantics": 0,
            "datatable_imports": 0,
            "datatable_assets": 0,
            "new_reflected_types": 0,
            "new_datatable": False,
            "network_enabled": False,
            "original_client_executed": False,
            "b_runtime_permitted": False,
            "holdouts": list(HOLDOUT_IDS),
            "owner_needed": list(B_IDS),
            "excluded_from_scope": [
                "column names", "column semantics", "gameplay values",
                "DataTable row import", "item content catalog", "skill content catalog",
                "NPC content catalog", "quest content catalog", "runtime behavior",
            ],
        },
        "groups": staging["groups"],
        "umg": {
            "asset_path": UE_TARGET_PATH + "/" + WBP_ASSET_NAME,
            "asset_class": "WidgetBlueprint",
            "parent_class": WBP_PARENT_CLASS,
            "builder": "ULXJOriginalPanelWidget::BuildStaticTree -> LXJCatalog::BuildWidgetTree (official UMG UCanvasPanel/UScrollBox/UVerticalBox/UHorizontalBox/UTextBlock)",
            "readback_api": "ULXJOriginalPanelLibrary::ReadPanelStaticTree(UClass*)",
            "root_widget": "P3Root",
            "widget_count": EXPECTED_WIDGET_COUNT,
            "class_counts": dict(EXPECTED_CLASS_COUNTS),
            "entries": EXPECTED_TABLES,
            "groups": EXPECTED_GROUP_COUNT,
            "shown_fields": EXPECTED_SHOWN_FIELDS,
            "visible_in_pie": False,
            "visibility_note": "WBP asset exists and its UMG tree is built by native C++; it is not mounted in PIE or L_CharSelect.",
        },
        "baseline_groups": list(BASELINE_GROUPS),
        "ledger_path": LEDGER_REL,
        "build_output": BUILD_OUT_REL,
        "readback_output": READBACK_OUT_REL,
        "offline_note": "catalog browsing only; no network; original client not executed",
    }


def validate_b(entries_data):
    entries = entries_data.get("entries")
    must(isinstance(entries, list) and len(entries) == EXPECTED_B_NEEDS_OWNER, "b-needs-owner entries must be 10")
    must([e.get("id") for e in entries] == B_IDS, "b-needs-owner ids must be B01..B10")
    for entry in entries:
        must(entry.get("status") == "needs_owner", "b entry %s status != needs_owner" % entry.get("id"))
        must(entry.get("runtime_admitted") is False, "b entry %s runtime_admitted != false" % entry.get("id"))
    unapproved = sum(1 for e in entries if e.get("status") != "needs_owner" or e.get("runtime_admitted") is not False)
    must(unapproved == 0, "unapproved B claims > 0")
    claims = [{"id": e["id"], "status": e["status"], "runtime_admitted": e["runtime_admitted"]} for e in entries]
    return claims, len(entries), unapproved


def validate_contracts(contracts_data):
    must(isinstance(contracts_data, dict), "consumer-contracts.json is not an object")
    contract_map = contracts_data.get("contracts", {})
    evidence_map = contracts_data.get("evidence", {})
    must(isinstance(contract_map, dict) and isinstance(evidence_map, dict), "consumer contracts shape")
    must("C03" not in contract_map and "C03" not in evidence_map, "C03 consumer contract/evidence unexpectedly present")
    return 0


def verify_staging_against_source(source, staging, source_sha):
    validate_source(source)
    must(isinstance(staging, dict), "staging is not an object")
    errors = core.validate_schema(staging, STAGING_SCHEMA, root=STAGING_SCHEMA)
    must(not errors, "staging schema errors: " + "; ".join(errors[:5]))
    must(staging["staging_only"] is True, "staging_only must be true")
    must(staging["column_identity_proven"] is False, "column_identity_proven must be false")
    must(staging["source_path"] == SOURCE_REL, "staging source_path mismatch")
    must(staging["source_sha256"] == source_sha, "staging source_sha256 != current source sha256")
    must(staging["holdout_ids"] == HOLDOUT_IDS, "staging holdout_ids mismatch")
    must(staging["display_fields"] == DISPLAY_FIELDS, "staging display_fields mismatch")
    must(staging["source_checks"] == EXPECTED_SOURCE_CHECKS, "staging source_checks mismatch")
    shapes = sorted((shape_of(t) for t in source["tables"]), key=lambda s: s["logical_path"])
    must(staging["tables"] == shapes, "staging tables differ from source shape projection")
    must(len(staging["tables"]) == EXPECTED_TABLES, "staging tables != 110")
    must(len({s["logical_path"] for s in staging["tables"]}) == EXPECTED_TABLES, "staging logical_path not unique")
    groups = compute_groups(staging["tables"])
    must({g["group"]: g["count"] for g in groups} == EXPECTED_GROUPS, "computed groups differ from contract")
    must(staging["groups"] == groups, "staging groups differ from computed groups")
    uniform = sum(1 for s in staging["tables"] if s["uniform_columns"] is not None)
    varying = sum(1 for s in staging["tables"] if s["uniform_columns"] is None)
    must(uniform == EXPECTED_UNIFORM and varying == EXPECTED_VARYING,
         "uniform/varying != %d/%d" % (EXPECTED_UNIFORM, EXPECTED_VARYING))
    return staging


# ---------------------------------------------------------------- baselines ----

def _refs_for_paths(rel_paths):
    refs = []
    for rel in sorted(set(rel_paths)):
        path = ROOT / rel
        must(path.is_file(), "baseline file missing: " + rel)
        refs.append(core.file_ref(rel))
    return refs


def _glob_refs(patterns):
    found = []
    for pattern in patterns:
        for path in ROOT.glob(pattern):
            if path.is_file():
                found.append(path.relative_to(ROOT).as_posix())
    must(found, "baseline glob matched nothing: %r" % (patterns,))
    return _refs_for_paths(found)


def compute_baseline():
    frontend = core.read_json(ROOT / FRONTEND_LEDGER_REL)
    frozen = [s["path"] for s in frontend["sources"]]
    groups = {
        "frozen_sources": _refs_for_paths(frozen),
        "p2_ui_assets": _glob_refs(["Content/OriginalClient/P2/ui/*"]),
        "p1p2_assets": _glob_refs(["Content/OriginalClient/P1/**/*", "Content/OriginalClient/P2/**/*"]),
        "content_data_dt": _glob_refs(["Content/Data/DT_*.uasset"]),
        "p2_manifests": _glob_refs([MANIFEST_DIR + "/p2-ui-*.json"]),
        "p3_frontend_manifests": _glob_refs([MANIFEST_DIR + "/p3-frontend-*.json"]),
        "recon_frozen": _refs_for_paths([
            SOURCE_REL, "Docs/recon/c-c03.json", B_REL, CONTRACTS_REL,
            "Docs/recon/consumer-contracts.schema.json",
            "Docs/recon/ui-tree-contracts.json",
            "Docs/recon/ui-tree-contracts.schema.json",
        ]),
    }
    must(len(groups["p2_ui_assets"]) == 2, "P2 UI assets baseline must be 2 files")
    must(len(groups["p1p2_assets"]) == 24, "P1/P2 agent baseline must be 24 files")
    must(len(groups["content_data_dt"]) == 78, "Content/Data DT_* baseline must be 78 files")
    return {"groups": groups}


# --------------------------------------------------------------- UE checker ----

def compare_static_tree(tree, staging):
    mismatches = []
    widgets = tree.get("widgets") if isinstance(tree, dict) else None
    if not isinstance(widgets, list):
        return {
            "entries": 0, "source_match": 0, "shown_fields": 0, "column_semantics": 0,
            "widget_count": 0, "root_widget": "", "root_class": "",
            "class_counts": {}, "mismatches": ["static_tree.widgets missing"], "mismatch_count": 1,
        }
    by_name = {}
    for widget in widgets:
        if not isinstance(widget, dict):
            mismatches.append("widget is not an object")
            continue
        name = widget.get("name")
        if name in by_name:
            mismatches.append("duplicate widget name %r" % name)
        else:
            by_name[name] = widget
    if tree.get("root_widget") != "P3Root" or tree.get("root_class") != "CanvasPanel":
        mismatches.append("root widget/class mismatch: %r/%r" % (tree.get("root_widget"), tree.get("root_class")))
    if tree.get("widget_count") != EXPECTED_WIDGET_COUNT or len(widgets) != EXPECTED_WIDGET_COUNT:
        mismatches.append("widget_count mismatch: %r/%d" % (tree.get("widget_count"), len(widgets)))

    def expect(name, cls, parent, text=None):
        widget = by_name.get(name)
        if widget is None:
            mismatches.append("missing widget %s" % name)
            return None
        if widget.get("class") != cls:
            mismatches.append("%s class %r != %r" % (name, widget.get("class"), cls))
        if parent is not None and widget.get("parent") != parent:
            mismatches.append("%s parent %r != %r" % (name, widget.get("parent"), parent))
        if text is not None and widget.get("text") != text:
            mismatches.append("%s text %r != %r" % (name, widget.get("text"), text))
        return widget

    expect("P3Root", "CanvasPanel", "")
    expect("P3Scroll", "ScrollBox", "P3Root")
    expect("P3List", "VerticalBox", "P3Scroll")
    expect("P3Title", "TextBlock", "P3List", TITLE_TEXT)
    expect("P3Hint", "TextBlock", "P3List", HINT_TEXT)

    for index, group in enumerate(staging["groups"]):
        expect("P3G%02d" % index, "TextBlock", "P3List",
               "group=%s; tables=%d" % (group["group"], group["count"]))

    matched = 0
    shown_names = set()
    tables = staging["tables"]
    for index, table in enumerate(tables):
        row_name = "P3R%03d" % index
        expect(row_name, "HorizontalBox", "P3List")
        entry_ok = True
        for field_index, field in enumerate(DISPLAY_FIELDS):
            cell_name = "P3E%03d_F%d" % (index, field_index)
            widget = by_name.get(cell_name)
            if widget is None:
                mismatches.append("missing widget %s" % cell_name)
                entry_ok = False
                continue
            if widget.get("class") != "TextBlock":
                mismatches.append("%s class %r != TextBlock" % (cell_name, widget.get("class")))
                entry_ok = False
            if widget.get("parent") != row_name:
                mismatches.append("%s parent %r != %r" % (cell_name, widget.get("parent"), row_name))
                entry_ok = False
            value = table[field]
            shown = "%s=%s" % (field, "null" if value is None else value)
            got = widget.get("text")
            if got != shown:
                mismatches.append("%s text %r != %r" % (cell_name, got, shown))
                entry_ok = False
            if isinstance(got, str) and "=" in got:
                shown_names.add(got.split("=", 1)[0])
        if entry_ok:
            matched += 1

    rows_in_tree = [w for w in widgets if isinstance(w, dict)
                    and re.fullmatch(r"P3R\d{3}", str(w.get("name", "")))
                    and w.get("class") == "HorizontalBox"]
    shown_fields = len(shown_names)
    if shown_names != set(DISPLAY_FIELDS):
        mismatches.append("shown field set mismatch: %r" % sorted(shown_names))
    column_semantics = 0
    for widget in widgets:
        if not isinstance(widget, dict):
            continue
        text = widget.get("text")
        if isinstance(text, str):
            for token in FORBIDDEN_COLUMN_TOKENS:
                if token in text:
                    column_semantics += 1
    if column_semantics:
        mismatches.append("forbidden column token hits: %d" % column_semantics)

    class_counts = {}
    for widget in widgets:
        if isinstance(widget, dict):
            cls = str(widget.get("class", ""))
            class_counts[cls] = class_counts.get(cls, 0) + 1

    return {
        "entries": len(rows_in_tree),
        "source_match": matched,
        "shown_fields": shown_fields,
        "column_semantics": column_semantics,
        "widget_count": int(tree.get("widget_count", 0) or 0),
        "root_widget": str(tree.get("root_widget", "")),
        "root_class": str(tree.get("root_class", "")),
        "class_counts": class_counts,
        "mismatches": mismatches[:50],
        "mismatch_count": len(mismatches),
    }


def check_registry(assets, label, errors):
    if not isinstance(assets, list):
        errors.append("%s registry_assets is not a list" % label)
        return
    expected = {
        "package_name": UE_TARGET_PATH + "/" + WBP_ASSET_NAME,
        "asset_name": WBP_ASSET_NAME,
        "asset_class": "WidgetBlueprint",
    }
    normalized = []
    for asset in assets:
        if isinstance(asset, dict):
            normalized.append({
                "package_name": asset.get("package_name"),
                "asset_name": asset.get("asset_name"),
                "asset_class": asset.get("asset_class"),
            })
    if normalized != [expected]:
        errors.append("%s registry must contain only %s:WidgetBlueprint, got %r" % (label, WBP_ASSET_NAME, normalized))


def summarize_build(build_ev):
    if build_ev is None:
        return None
    return {
        "evidence": core.file_ref(BUILD_EVIDENCE_REL),
        "marker": build_ev.get("marker"),
        "ok": build_ev.get("ok"),
        "verdict": build_ev.get("verdict"),
        "engine_version": build_ev.get("engine_version"),
        "entry_rows": build_ev.get("entry_rows"),
        "static_tree": build_ev.get("static_tree"),
    }


def summarize_readback(readback_ev):
    if readback_ev is None:
        return None
    tree = readback_ev.get("static_tree") or {}
    return {
        "evidence": core.file_ref(READBACK_EVIDENCE_REL),
        "marker": readback_ev.get("marker"),
        "ok": readback_ev.get("ok"),
        "verdict": readback_ev.get("verdict"),
        "engine_version": readback_ev.get("engine_version"),
        "read_only": readback_ev.get("read_only"),
        "save_api_called": readback_ev.get("save_api_called"),
        "build_api_called": readback_ev.get("build_api_called"),
        "registry_assets": readback_ev.get("registry_assets"),
        "datatable_assets": readback_ev.get("datatable_assets"),
        "widget_blueprint": readback_ev.get("widget_blueprint"),
        "static_tree_sha256": canonical_sha256(tree),
        "entries": readback_ev.get("entries"),
        "source_match": readback_ev.get("source_match"),
        "shown_fields": readback_ev.get("shown_fields"),
        "column_semantics": readback_ev.get("column_semantics"),
        "widget_count": readback_ev.get("widget_count"),
        "root_widget": readback_ev.get("root_widget"),
        "root_class": readback_ev.get("root_class"),
    }


# ----------------------------------------------------------- ledger compose ----

def compose_ledger(build_ev=None, readback_ev=None):
    source = core.read_json(ROOT / SOURCE_REL)
    source_sha = core.sha256_file(ROOT / SOURCE_REL)
    staging = core.read_json(ROOT / STAGING_REL)
    verify_staging_against_source(source, staging, source_sha)
    plan = core.read_json(ROOT / PLAN_REL)
    plan_schema = core.read_json(ROOT / PLAN_SCHEMA_REL)
    ledger_schema = core.read_json(ROOT / LEDGER_SCHEMA_REL)
    must(plan_schema == PLAN_SCHEMA, "plan schema file differs from code schema")
    must(ledger_schema == LEDGER_SCHEMA, "ledger schema file differs from code schema")
    plan_errors = core.validate_schema(plan, PLAN_SCHEMA, root=PLAN_SCHEMA)
    must(not plan_errors, "plan schema errors: " + "; ".join(plan_errors[:5]))
    expected_plan = build_plan(source, staging)
    must(plan == expected_plan, "plan differs from recomputed expected plan")
    must(plan["staging"]["sha256"] == core.sha256_file(ROOT / STAGING_REL), "plan staging sha mismatch")

    b_data = core.read_json(ROOT / B_REL)
    b_claims, b_count, unapproved = validate_b(b_data)
    validate_contracts(core.read_json(ROOT / CONTRACTS_REL))

    refs = [{"logical_path": s["logical_path"], "shape_sha256": shape_hash(s)} for s in staging["tables"]]
    uniform = sum(1 for s in staging["tables"] if s["uniform_columns"] is not None)
    varying = sum(1 for s in staging["tables"] if s["uniform_columns"] is None)
    datatable_assets = len(readback_ev.get("datatable_assets", [])) if isinstance(readback_ev, dict) else 0
    counts = {
        "tables": len(staging["tables"]),
        "catalog_refs": len(refs),
        "shown_fields": len(DISPLAY_FIELDS),
        "column_semantics": EXPECTED_COLUMN_SEMANTICS,
        "datatable_imports": EXPECTED_DATATABLE_IMPORTS,
        "datatable_assets": datatable_assets,
        "b_needs_owner": b_count,
        "unapproved_b_claims": unapproved,
        "uniform_width_tables": uniform,
        "varying_width_tables": varying,
        "groups": len(staging["groups"]),
    }
    verdict = "pass" if (build_ev is not None and readback_ev is not None) else "assembled"
    ledger = {
        "schema_version": 1,
        "ledger_id": "LXJ-719-p3-offline-catalog-ledger",
        "phase": "P3",
        "card": CARD,
        "scope": SCOPE,
        "verdict": verdict,
        "staging_only": True,
        "column_identity_proven": False,
        "formal_import_admitted": False,
        "runtime_claims": 0,
        "original_client_executed": False,
        "network_enabled": False,
        "evidence_grade": "offline_shape_only",
        "source": core.file_ref(SOURCE_REL),
        "staging": core.file_ref(STAGING_REL),
        "plan": core.file_ref(PLAN_REL),
        "plan_schema": core.file_ref(PLAN_SCHEMA_REL),
        "ledger_schema": core.file_ref(LEDGER_SCHEMA_REL),
        "display_fields": list(DISPLAY_FIELDS),
        "holdout_ids": list(HOLDOUT_IDS),
        "source_checks": source["checks"],
        "groups": staging["groups"],
        "counts": counts,
        "b_claims": b_claims,
        "b_needs_owner": b_count,
        "unapproved_b_claims": unapproved,
        "catalog_refs": refs,
        "baseline": compute_baseline(),
        "build": summarize_build(build_ev),
        "readback": summarize_readback(readback_ev),
        "visibility": {
            "widget_blueprint_asset": UE_TARGET_PATH + "/" + WBP_ASSET_NAME,
            "visible_in_pie": False,
            "note": "WBP asset exists and its UMG tree is built by native C++; not mounted in PIE or L_CharSelect.",
        },
    }
    return ledger


# -------------------------------------------------------------- ledger audit ----

def _first_diff(left, right, path="$", limit=12):
    out = []

    def walk(a, b, p):
        if len(out) >= limit:
            return
        if type(a) is not type(b):
            out.append("%s type %s != %s" % (p, type(a).__name__, type(b).__name__))
            return
        if isinstance(a, dict):
            for key in sorted(set(a.keys()) | set(b.keys())):
                if key not in a:
                    out.append("%s.%s missing" % (p, key))
                elif key not in b:
                    out.append("%s.%s unexpected" % (p, key))
                else:
                    walk(a[key], b[key], "%s.%s" % (p, key))
                if len(out) >= limit:
                    return
        elif isinstance(a, list):
            if len(a) != len(b):
                out.append("%s len %d != %d" % (p, len(a), len(b)))
            for i in range(min(len(a), len(b))):
                walk(a[i], b[i], "%s[%d]" % (p, i))
                if len(out) >= limit:
                    return
        elif a != b:
            out.append("%s %r != %r" % (p, a, b))

    walk(left, right, path)
    return out


def _load_evidence_if_exists(rel):
    path = ROOT / rel
    if not path.exists():
        return None
    try:
        return core.read_json(path)
    except Exception as exc:  # noqa: BLE001
        return {"_unreadable": repr(exc)}


def _verify_file_ref(ref, expected_rel, label, errors):
    if not isinstance(ref, dict):
        errors.append("%s: missing file ref" % label)
        return None
    path = ROOT / expected_rel
    if ref.get("path") != expected_rel:
        errors.append("%s: ref path %r != %r" % (label, ref.get("path"), expected_rel))
    if not path.is_file():
        errors.append("%s: file missing %s" % (label, expected_rel))
        return None
    if ref.get("sha256") != core.sha256_file(path):
        errors.append("%s: sha256 mismatch for %s" % (label, expected_rel))
    if ref.get("byte_size") != path.stat().st_size:
        errors.append("%s: byte_size mismatch for %s" % (label, expected_rel))
    return core.read_json(path)


def audit_evidence(build_ev, readback_ev, base_ledger):
    errors = []
    source = core.read_json(ROOT / SOURCE_REL)
    staging = core.read_json(ROOT / STAGING_REL)
    source_sha = core.sha256_file(ROOT / SOURCE_REL)
    staging_sha = core.sha256_file(ROOT / STAGING_REL)

    # ---- build evidence -------------------------------------------------
    if not isinstance(build_ev, dict):
        errors.append("build evidence missing or unreadable")
    else:
        if build_ev.get("ok") is not True or build_ev.get("verdict") != "pass":
            errors.append("build evidence not ok/pass")
        if build_ev.get("marker") != BUILD_MARKER:
            errors.append("build evidence marker mismatch")
        if build_ev.get("engine_version") != core.EXPECTED_ENGINE_VERSION:
            errors.append("build evidence engine_version %r != %r" % (build_ev.get("engine_version"), core.EXPECTED_ENGINE_VERSION))
        if build_ev.get("exit_code") != 0:
            errors.append("build evidence exit_code %r != 0" % build_ev.get("exit_code"))
        if build_ev.get("ue_script") != UE_BUILD_SCRIPT_REL:
            errors.append("build evidence ue_script mismatch")
        if build_ev.get("entry_rows") != EXPECTED_TABLES:
            errors.append("build evidence entry_rows %r != 110" % build_ev.get("entry_rows"))
        if build_ev.get("staging_sha256") != staging_sha or build_ev.get("source_sha256") != source_sha:
            errors.append("build evidence staging/source sha mismatch")
        out = _verify_file_ref(build_ev.get("ue_output"), BUILD_OUT_REL, "build output", errors)
        if isinstance(out, dict):
            if out.get("ok") is not True or out.get("marker") != BUILD_MARKER:
                errors.append("build output not ok/marker")
            if out.get("entry_rows") != EXPECTED_TABLES:
                errors.append("build output entry_rows != 110")
            if out.get("static_tree") != build_ev.get("static_tree"):
                errors.append("build evidence static_tree differs from build output")
            tree_b = out.get("static_tree") or {}
            if (tree_b.get("root_widget") != "P3Root" or tree_b.get("root_class") != "CanvasPanel"
                    or tree_b.get("widget_count") != EXPECTED_WIDGET_COUNT
                    or tree_b.get("class_counts") != EXPECTED_CLASS_COUNTS):
                errors.append("build output static_tree summary mismatch: %r" % (tree_b,))
            check_registry(out.get("registry_assets_after"), "build", errors)
            wbp = out.get("widget_blueprint") or {}
            if wbp.get("parent_class") != WBP_PARENT_CLASS:
                errors.append("build widget_blueprint parent_class %r != %r" % (wbp.get("parent_class"), WBP_PARENT_CLASS))
            if wbp.get("generated_class") != WBP_GENERATED_CLASS:
                errors.append("build widget_blueprint generated_class %r != %r" % (wbp.get("generated_class"), WBP_GENERATED_CLASS))
        if build_ev.get("engine_log") and build_ev.get("engine_log") != BUILD_LOG_REL:
            errors.append("build evidence engine_log path mismatch")

    # ---- readback evidence ---------------------------------------------
    if not isinstance(readback_ev, dict):
        errors.append("readback evidence missing or unreadable")
    else:
        if readback_ev.get("ok") is not True or readback_ev.get("verdict") != "pass":
            errors.append("readback evidence not ok/pass")
        if readback_ev.get("marker") != READBACK_MARKER:
            errors.append("readback evidence marker mismatch")
        if readback_ev.get("engine_version") != core.EXPECTED_ENGINE_VERSION:
            errors.append("readback evidence engine_version %r != %r" % (readback_ev.get("engine_version"), core.EXPECTED_ENGINE_VERSION))
        if readback_ev.get("exit_code") != 0:
            errors.append("readback evidence exit_code %r != 0" % readback_ev.get("exit_code"))
        if readback_ev.get("ue_script") != UE_READBACK_SCRIPT_REL:
            errors.append("readback evidence ue_script mismatch")
        if readback_ev.get("read_only") is not True or readback_ev.get("save_api_called") is not False \
                or readback_ev.get("build_api_called") is not False:
            errors.append("readback evidence mutated state flags")
        if readback_ev.get("staging_sha256") != staging_sha or readback_ev.get("source_sha256") != source_sha:
            errors.append("readback evidence staging/source sha mismatch")
        out = _verify_file_ref(readback_ev.get("ue_output"), READBACK_OUT_REL, "readback output", errors)
        if isinstance(out, dict):
            if out.get("ok") is not True or out.get("marker") != READBACK_MARKER:
                errors.append("readback output not ok/marker")
            if out.get("read_only") is not True or out.get("save_api_called") is not False \
                    or out.get("build_api_called") is not False:
                errors.append("readback output mutated state flags")
            if out.get("engine_version") != core.EXPECTED_ENGINE_VERSION:
                errors.append("readback output engine_version mismatch")
            if out.get("static_tree") != readback_ev.get("static_tree"):
                errors.append("readback evidence static_tree differs from readback output")
            check_registry(out.get("registry_assets"), "readback", errors)
            if out.get("datatable_assets") != []:
                errors.append("readback output datatable_assets not empty: %r" % (out.get("datatable_assets"),))
        if readback_ev.get("registry_assets") != (out.get("registry_assets") if isinstance(out, dict) else None):
            errors.append("readback evidence registry_assets differ from output")
        if readback_ev.get("datatable_assets") != [] or readback_ev.get("datatable_asset_count") != 0:
            errors.append("readback evidence datatable assets not 0")
        wbp = readback_ev.get("widget_blueprint") or {}
        if wbp.get("is_widget_blueprint") is not True or wbp.get("parent_class") != WBP_PARENT_CLASS \
                or wbp.get("generated_class") != WBP_GENERATED_CLASS:
            errors.append("readback widget_blueprint identity mismatch: %r" % (wbp,))
        tree = readback_ev.get("static_tree")
        if not isinstance(tree, dict):
            errors.append("readback static_tree missing")
        else:
            cmp = compare_static_tree(tree, staging)
            if cmp["mismatches"]:
                errors.append("readback static_tree mismatches: %r" % cmp["mismatches"][:5])
            if cmp["entries"] != EXPECTED_TABLES or cmp["source_match"] != EXPECTED_TABLES:
                errors.append("readback entries/source_match %r/%r != 110/110" % (cmp["entries"], cmp["source_match"]))
            if cmp["shown_fields"] != EXPECTED_SHOWN_FIELDS:
                errors.append("readback shown_fields %r != 7" % cmp["shown_fields"])
            if cmp["column_semantics"] != 0:
                errors.append("readback column_semantics %r != 0" % cmp["column_semantics"])
            if cmp["widget_count"] != EXPECTED_WIDGET_COUNT or cmp["root_widget"] != "P3Root" or cmp["root_class"] != "CanvasPanel":
                errors.append("readback tree summary mismatch")
            if cmp["class_counts"] != EXPECTED_CLASS_COUNTS:
                errors.append("readback class_counts mismatch: %r" % (cmp["class_counts"],))
            for key in ("entries", "source_match", "shown_fields", "column_semantics", "widget_count", "root_widget", "root_class"):
                if readback_ev.get(key) != cmp[key]:
                    errors.append("readback evidence %s %r != recomputed %r" % (key, readback_ev.get(key), cmp[key]))
            if canonical_sha256(tree) != (base_ledger.get("readback") or {}).get("static_tree_sha256"):
                errors.append("ledger readback static_tree_sha256 mismatch")
        # build/readback summary consistency
        build_tree = (base_ledger.get("build") or {}).get("static_tree") or {}
        rb_tree = tree if isinstance(tree, dict) else {}
        for key in ("root_widget", "root_class", "widget_count", "class_counts"):
            if build_tree.get(key) != rb_tree.get(key):
                errors.append("build/readback static_tree %s mismatch" % key)
        if (base_ledger.get("build") or {}).get("entry_rows") != EXPECTED_TABLES:
            errors.append("ledger build entry_rows != 110")
        if (base_ledger.get("readback") or {}).get("datatable_assets") != []:
            errors.append("ledger readback datatable_assets not empty")
    return errors


def audit_ledger(ledger, require_evidence):
    errors = []
    if not isinstance(ledger, dict):
        return ["ledger is not an object"]
    schema_errors = core.validate_schema(ledger, LEDGER_SCHEMA, root=LEDGER_SCHEMA)
    errors += ["schema " + e for e in schema_errors]
    build_ev = _load_evidence_if_exists(BUILD_EVIDENCE_REL)
    readback_ev = _load_evidence_if_exists(READBACK_EVIDENCE_REL)
    base = None
    try:
        base = compose_ledger(build_ev, readback_ev)
    except GateError as exc:
        errors.append("recompose failed: %s" % exc)
    except Exception as exc:  # noqa: BLE001
        errors.append("recompose crashed: %r" % exc)
    if base is not None:
        if require_evidence:
            if ledger.get("build") is None:
                errors.append("build evidence missing from ledger")
            if ledger.get("readback") is None:
                errors.append("readback evidence missing from ledger")
            if base.get("verdict") != "pass":
                errors.append("recomposed verdict is %r, expected pass" % base.get("verdict"))
        if ledger != base:
            errors.append("ledger differs from recomposed expected ledger: " + "; ".join(_first_diff(ledger, base)))
        if require_evidence and base.get("verdict") == "pass":
            errors += audit_evidence(build_ev, readback_ev, base)
        # explicit semantic guards (kept independent of the recompose equality check)
        counts = ledger.get("counts") if isinstance(ledger.get("counts"), dict) else {}
        expected_counts = base.get("counts", {})
        for key, value in expected_counts.items():
            if counts.get(key) != value:
                errors.append("counts.%s %r != %r" % (key, counts.get(key), value))
        for flag, value in (("staging_only", True), ("column_identity_proven", False),
                            ("formal_import_admitted", False), ("runtime_claims", 0),
                            ("original_client_executed", False), ("network_enabled", False)):
            if ledger.get(flag) != value:
                errors.append("%s must be %r" % (flag, value))
        if ledger.get("holdout_ids") != HOLDOUT_IDS:
            errors.append("holdout_ids mismatch")
        if ledger.get("display_fields") != DISPLAY_FIELDS:
            errors.append("display_fields mismatch")
    elif require_evidence:
        errors.append("evidence cannot be recomposed")
    # dedupe while preserving order
    seen = set()
    unique = []
    for error in errors:
        if error not in seen:
            seen.add(error)
            unique.append(error)
    return unique


# ----------------------------------------------------------------- commands ----

def _write_json(rel, doc):
    core.write_json(ROOT / rel, doc)


def cmd_assemble():
    source = core.read_json(ROOT / SOURCE_REL)
    source_sha = core.sha256_file(ROOT / SOURCE_REL)
    staging = build_staging(source, source_sha)
    _write_json(STAGING_REL, staging)
    plan = build_plan(source, staging)
    plan_errors = core.validate_schema(plan, PLAN_SCHEMA, root=PLAN_SCHEMA)
    must(not plan_errors, "plan schema errors: " + "; ".join(plan_errors[:5]))
    _write_json(PLAN_REL, plan)
    _write_json(PLAN_SCHEMA_REL, PLAN_SCHEMA)
    _write_json(LEDGER_SCHEMA_REL, LEDGER_SCHEMA)
    for rel in (BUILD_EVIDENCE_REL, READBACK_EVIDENCE_REL, BUILD_OUT_REL, READBACK_OUT_REL):
        path = ROOT / rel
        if path.exists():
            path.unlink()
    ledger = compose_ledger(None, None)
    errors = audit_ledger(ledger, False)
    must(not errors, "assembled ledger audit failed: " + "; ".join(errors[:8]))
    _write_json(LEDGER_REL, ledger)
    log_line("P3 CATALOG ASSEMBLE: OK ledger=%s tables=%d catalog_refs=%d" % (
        LEDGER_REL, ledger["counts"]["tables"], ledger["counts"]["catalog_refs"]))
    return 0


def _run_ue(script_rel, log_rel, stdout_rel, stderr_rel, timeout=1500):
    run = core.run_ue_script(script_rel, log_rel, stdout_rel, stderr_rel, timeout=timeout)
    must(run["exit_code"] == 0, "UE script %s exit_code=%s log=%s" % (script_rel, run["exit_code"], log_rel))
    log_path = ROOT / log_rel
    must(log_path.is_file(), "UE log missing: " + log_rel)
    return run


def _log_has(marker, ok_token, log_rel):
    text = (ROOT / log_rel).read_text(encoding="utf-8", errors="replace")
    must("[LingXuJie] %s: %s" % (marker, ok_token) in text, "log %s missing marker %s: %s" % (
        log_rel, marker, ok_token))


def cmd_build():
    ledger_path = ROOT / LEDGER_REL
    must(ledger_path.is_file(), "ledger missing; run --assemble first")
    ledger = core.read_json(ledger_path)
    for rel in (BUILD_EVIDENCE_REL, READBACK_EVIDENCE_REL):
        path = ROOT / rel
        if path.exists():
            path.unlink()
    must(not audit_ledger(ledger, False), "ledger is not in the assembled state; run --assemble first")
    must(ledger.get("verdict") == "assembled" and ledger.get("build") is None and ledger.get("readback") is None,
         "ledger must be assembled (build/readback empty) before --build")
    staging_sha = core.sha256_file(ROOT / STAGING_REL)
    source_sha = core.sha256_file(ROOT / SOURCE_REL)
    spec = {
        "card": CARD,
        "ue_target_path": UE_TARGET_PATH,
        "widget_blueprint": {"asset_name": WBP_ASSET_NAME, "parent_class": WBP_PARENT_CLASS},
        "allow_overwrite_existing_assets": False,
        "expected_entries": EXPECTED_TABLES,
        "expected_widget_count": EXPECTED_WIDGET_COUNT,
        "staging_rel": STAGING_REL,
        "staging_sha256": staging_sha,
        "source_sha256": source_sha,
    }
    _write_json(BUILD_SPEC_REL, spec)
    run = _run_ue(UE_BUILD_SCRIPT_REL, BUILD_LOG_REL, BUILD_STDOUT_REL, BUILD_STDERR_REL)
    out_path = ROOT / BUILD_OUT_REL
    must(out_path.is_file(), "build output missing: " + BUILD_OUT_REL)
    out = core.read_json(out_path)
    must(out.get("ok") is True, "build output not ok: %r" % (out.get("error") or out.get("errors"),))
    must(out.get("marker") == BUILD_MARKER, "build output marker mismatch")
    must(out.get("engine_version") == core.EXPECTED_ENGINE_VERSION,
         "build engine_version %r != %r" % (out.get("engine_version"), core.EXPECTED_ENGINE_VERSION))
    must(out.get("entry_rows") == EXPECTED_TABLES, "build entry_rows %r != 110" % out.get("entry_rows"))
    tree_b = out.get("static_tree") or {}
    must(tree_b.get("root_widget") == "P3Root" and tree_b.get("root_class") == "CanvasPanel"
         and tree_b.get("widget_count") == EXPECTED_WIDGET_COUNT
         and tree_b.get("class_counts") == EXPECTED_CLASS_COUNTS,
         "build static_tree summary mismatch: %r" % (tree_b,))
    _log_has(BUILD_MARKER, "OK entries=%d widgets=%d" % (EXPECTED_TABLES, EXPECTED_WIDGET_COUNT), BUILD_LOG_REL)
    errors = []
    check_registry(out.get("registry_assets_after"), "build", errors)
    must(not errors, "; ".join(errors))
    build_ev = {
        "schema_version": 1,
        "card": CARD,
        "marker": BUILD_MARKER,
        "ok": True,
        "verdict": "pass",
        "engine_version": out["engine_version"],
        "exit_code": run["exit_code"],
        "seconds": run.get("seconds"),
        "ue_script": UE_BUILD_SCRIPT_REL,
        "engine_log": BUILD_LOG_REL,
        "ue_output": core.file_ref(BUILD_OUT_REL),
        "spec": core.file_ref(BUILD_SPEC_REL),
        "staging_sha256": staging_sha,
        "source_sha256": source_sha,
        "ue_target_path": UE_TARGET_PATH,
        "widget_blueprint": out.get("widget_blueprint"),
        "static_tree": tree_b,
        "entry_rows": out["entry_rows"],
        "reused": bool(out.get("reused", False)),
        "registry_assets_after": out.get("registry_assets_after"),
        "assets": out.get("assets"),
    }
    _write_json(BUILD_EVIDENCE_REL, build_ev)
    ledger2 = compose_ledger(build_ev, None)
    errors = audit_ledger(ledger2, False)
    must(not errors, "post-build ledger audit failed: " + "; ".join(errors[:8]))
    _write_json(LEDGER_REL, ledger2)
    log_line("P3 CATALOG BUILD: OK entries=%d" % build_ev["entry_rows"])
    return 0


def cmd_readback():
    ledger_path = ROOT / LEDGER_REL
    must(ledger_path.is_file(), "ledger missing; run --assemble then --build first")
    ledger = core.read_json(ledger_path)
    must(ledger.get("build") is not None, "ledger has no build evidence; run --build first")
    path = ROOT / READBACK_EVIDENCE_REL
    if path.exists():
        path.unlink()
    must(not audit_ledger(ledger, False), "ledger inconsistent before --readback; re-run --assemble/--build")
    staging_sha = core.sha256_file(ROOT / STAGING_REL)
    source_sha = core.sha256_file(ROOT / SOURCE_REL)
    spec = {
        "card": CARD,
        "ue_target_path": UE_TARGET_PATH,
        "widget_blueprint": {"asset_name": WBP_ASSET_NAME, "parent_class": WBP_PARENT_CLASS},
        "staging_rel": STAGING_REL,
        "staging_sha256": staging_sha,
        "source_sha256": source_sha,
    }
    _write_json(READBACK_INPUT_REL, spec)
    run = _run_ue(UE_READBACK_SCRIPT_REL, READBACK_LOG_REL, READBACK_STDOUT_REL, READBACK_STDERR_REL)
    out_path = ROOT / READBACK_OUT_REL
    must(out_path.is_file(), "readback output missing: " + READBACK_OUT_REL)
    out = core.read_json(out_path)
    must(out.get("ok") is True, "readback output not ok: %r" % (out.get("error") or out.get("errors"),))
    must(out.get("marker") == READBACK_MARKER, "readback output marker mismatch")
    must(out.get("engine_version") == core.EXPECTED_ENGINE_VERSION,
         "readback engine_version %r != %r" % (out.get("engine_version"), core.EXPECTED_ENGINE_VERSION))
    must(out.get("read_only") is True and out.get("save_api_called") is False
         and out.get("build_api_called") is False, "readback output mutation flags")
    errors = []
    check_registry(out.get("registry_assets"), "readback", errors)
    must(not errors, "; ".join(errors))
    must(out.get("datatable_assets") == [], "readback data tables present: %r" % (out.get("datatable_assets"),))
    _log_has(READBACK_MARKER, "OK widgets=%d" % EXPECTED_WIDGET_COUNT, READBACK_LOG_REL)
    staging = core.read_json(ROOT / STAGING_REL)
    tree = out.get("static_tree")
    must(isinstance(tree, dict), "readback static_tree missing")
    cmp = compare_static_tree(tree, staging)
    must(not cmp["mismatches"], "readback tree mismatches: " + "; ".join(cmp["mismatches"][:8]))
    must(cmp["entries"] == EXPECTED_TABLES and cmp["source_match"] == EXPECTED_TABLES,
         "readback entries/source_match %r/%r != 110/110" % (cmp["entries"], cmp["source_match"]))
    must(cmp["shown_fields"] == EXPECTED_SHOWN_FIELDS, "readback shown_fields %r != 7" % cmp["shown_fields"])
    must(cmp["column_semantics"] == 0, "readback column_semantics %r != 0" % cmp["column_semantics"])
    must(cmp["widget_count"] == EXPECTED_WIDGET_COUNT and cmp["root_widget"] == "P3Root"
         and cmp["root_class"] == "CanvasPanel" and cmp["class_counts"] == EXPECTED_CLASS_COUNTS,
         "readback tree summary mismatch")
    wbp = out.get("widget_blueprint") or {}
    must(wbp.get("is_widget_blueprint") is True and wbp.get("parent_class") == WBP_PARENT_CLASS
         and wbp.get("generated_class") == WBP_GENERATED_CLASS, "readback widget identity mismatch: %r" % (wbp,))
    readback_ev = {
        "schema_version": 1,
        "card": CARD,
        "marker": READBACK_MARKER,
        "ok": True,
        "verdict": "pass",
        "engine_version": out["engine_version"],
        "exit_code": run["exit_code"],
        "seconds": run.get("seconds"),
        "ue_script": UE_READBACK_SCRIPT_REL,
        "engine_log": READBACK_LOG_REL,
        "ue_output": core.file_ref(READBACK_OUT_REL),
        "spec": core.file_ref(READBACK_INPUT_REL),
        "read_only": out["read_only"],
        "save_api_called": out["save_api_called"],
        "build_api_called": out["build_api_called"],
        "registry_assets": out["registry_assets"],
        "datatable_assets": out["datatable_assets"],
        "datatable_asset_count": len(out["datatable_assets"]),
        "widget_blueprint": wbp,
        "static_tree": tree,
        "entries": cmp["entries"],
        "source_match": cmp["source_match"],
        "shown_fields": cmp["shown_fields"],
        "column_semantics": cmp["column_semantics"],
        "mismatches": cmp["mismatches"],
        "widget_count": cmp["widget_count"],
        "root_widget": cmp["root_widget"],
        "root_class": cmp["root_class"],
        "staging_sha256": staging_sha,
        "source_sha256": source_sha,
    }
    _write_json(READBACK_EVIDENCE_REL, readback_ev)
    build_ev = core.read_json(ROOT / BUILD_EVIDENCE_REL)
    ledger2 = compose_ledger(build_ev, readback_ev)
    errors = audit_ledger(ledger2, True)
    must(not errors, "final catalog audit failed: " + "; ".join(errors[:8]))
    _write_json(LEDGER_REL, ledger2)
    c = ledger2["counts"]
    log_line("ORIGINAL_REPLICA_P3_CATALOG_UE: PASS entries=%d source_match=%d shown_fields=%d column_semantics=%d datatable_assets=%d" % (
        c["tables"], ledger2["readback"]["source_match"], c["shown_fields"], c["column_semantics"], c["datatable_assets"]))
    return 0


def cmd_check():
    path = ROOT / LEDGER_REL
    must(path.is_file(), "ledger missing: " + LEDGER_REL)
    ledger = core.read_json(path)
    errors = audit_ledger(ledger, True)
    must(not errors, "ledger audit failed: " + "; ".join(errors[:10]))
    c = ledger["counts"]
    must(ledger.get("verdict") == "pass", "ledger verdict != pass")
    must(c["catalog_refs"] == EXPECTED_CATALOG_REFS and c["b_needs_owner"] == EXPECTED_B_NEEDS_OWNER
         and c["unapproved_b_claims"] == EXPECTED_UNAPPROVED_B and c["datatable_imports"] == EXPECTED_DATATABLE_IMPORTS
         and c["column_semantics"] == EXPECTED_COLUMN_SEMANTICS and c["shown_fields"] == EXPECTED_SHOWN_FIELDS,
         "final counts mismatch")
    log_line("ORIGINAL_REPLICA_P3_CATALOG: PASS tables=%d catalog_refs=%d shown_fields=%d column_semantics=%d datatable_imports=%d b_needs_owner=%d unapproved_b_claims=%d" % (
        c["tables"], c["catalog_refs"], c["shown_fields"], c["column_semantics"],
        c["datatable_imports"], c["b_needs_owner"], c["unapproved_b_claims"]))
    return 0


def _self_test_mutations():
    def set_path(mem, path, value):
        target = mem
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value

    return [
        ("table_count_109", lambda m: m["counts"].__setitem__("tables", 109)),
        ("catalog_refs_109", lambda m: m["catalog_refs"].pop()),
        ("duplicate_logical_path", lambda m: m["catalog_refs"][1].__setitem__("logical_path", m["catalog_refs"][0]["logical_path"])),
        ("row_shape_hash_tamper", lambda m: m["catalog_refs"][0].__setitem__("shape_sha256", flip_hash(m["catalog_refs"][0]["shape_sha256"]))),
        ("named_columns_injected", lambda m: m["catalog_refs"][0].__setitem__("named_columns", ["id"])),
        ("gameplay_values_injected", lambda m: m["catalog_refs"][0].__setitem__("gameplay_values", {"damage": 1})),
        ("source_sha_tamper", lambda m: m["source"].__setitem__("sha256", flip_hash(m["source"]["sha256"]))),
        ("staging_only_false", lambda m: m.__setitem__("staging_only", False)),
        ("column_identity_true", lambda m: m.__setitem__("column_identity_proven", True)),
        ("holdout_dropped", lambda m: m["holdout_ids"].pop()),
        ("b_runtime_admitted", lambda m: m["b_claims"][0].__setitem__("runtime_admitted", True)),
        ("column_semantics_one", lambda m: m["counts"].__setitem__("column_semantics", 1)),
        ("datatable_imports_one", lambda m: m["counts"].__setitem__("datatable_imports", 1)),
        ("readback_datatables_one", lambda m: m["readback"].__setitem__("datatable_assets", [{"asset": "DT_C03"}])),
        ("shown_fields_eight", lambda m: m["counts"].__setitem__("shown_fields", 8)),
        ("source_match_109", lambda m: m["readback"].__setitem__("source_match", 109)),
        ("verdict_failed", lambda m: m.__setitem__("verdict", "fail")),
        ("registry_datatable_added", lambda m: m["readback"]["registry_assets"].append({
            "package_name": UE_TARGET_PATH + "/DT_C03", "asset_name": "DT_C03", "asset_class": "DataTable"})),
        ("tree_hash_tamper", lambda m: m["readback"].__setitem__("static_tree_sha256", flip_hash(m["readback"]["static_tree_sha256"]))),
        ("group_count_65", lambda m: m["groups"][0].__setitem__("count", 65)),
    ]


def cmd_self_test():
    path = ROOT / LEDGER_REL
    must(path.is_file(), "ledger missing: " + LEDGER_REL)
    base = core.read_json(path)
    base_errors = audit_ledger(base, True)
    must(not base_errors, "base ledger must pass before self-test: " + "; ".join(base_errors[:8]))
    must(base.get("readback") is not None, "self-test needs the full build+readback ledger")
    mutations = _self_test_mutations()
    must(len(mutations) == 20, "self-test mutation count must be 20")
    accepted = []
    for name, mutate in mutations:
        mutant = copy.deepcopy(base)
        try:
            mutate(mutant)
        except Exception as exc:  # noqa: BLE001
            accepted.append("%s(mutation failed: %r)" % (name, exc))
            continue
        errors = audit_ledger(mutant, True)
        if not errors:
            accepted.append(name)
    must(not accepted, "false promotions accepted: " + ", ".join(accepted))
    log_line("ORIGINAL_REPLICA_P3_CATALOG: SELF-TEST %d false promotions rejected" % len(mutations))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="LXJ-719 P3-02 offline shape-only catalog")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--assemble", action="store_true")
    group.add_argument("--build", action="store_true")
    group.add_argument("--readback", action="store_true")
    group.add_argument("--check", action="store_true")
    group.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.assemble:
            return cmd_assemble()
        if args.build:
            return cmd_build()
        if args.readback:
            return cmd_readback()
        if args.check:
            return cmd_check()
        if args.self_test:
            return cmd_self_test()
    except GateError as exc:
        sys.stderr.write("P3 CATALOG: FAIL %s\n" % exc)
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())
