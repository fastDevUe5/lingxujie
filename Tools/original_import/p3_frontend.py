#!/usr/bin/env python3
"""LXJ-718 (P3-01) P3 offline frontend state machine: plan/ledger generator,
closed gate audit and negative self-test.

Everything is plan-pinned (Assets/OriginalClient/manifests/p3-frontend-plan.json):
- the state/event/guard/rule table and the UI binding list are declared in this
  tool, written to the plan and audited against the actual C++ sources on disk;
- the ledger (Assets/OriginalClient/manifests/p3-frontend-ledger.json) pins
  SHA-256 of the plan, schemas, every source, the UI layout ledger (read-only),
  the test evidence extract and the B / holdout ledgers;
- evidence grade is only `offline_adaptation` (this is a prototype offline
  replica, not a runtime observation of the original client);
- B01-B10 stay needs_owner, unproven semantics (A11 / H-UI-EVENTS ...) stay
  holdout, no network, no runtime claims, no formal import admission.

Usage:
  python Tools/original_import/p3_frontend.py --assemble
  python Tools/original_import/p3_frontend.py --check
  python Tools/original_import/p3_frontend.py --self-test
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CARD = "LXJ-718"
PHASE = "P3"
SCOPE = "p3_offline_frontend"

MANIFEST_DIR = "Assets/OriginalClient/manifests"
PLAN_REL = MANIFEST_DIR + "/p3-frontend-plan.json"
PLAN_SCHEMA_REL = MANIFEST_DIR + "/p3-frontend-plan.schema.json"
LEDGER_REL = MANIFEST_DIR + "/p3-frontend-ledger.json"
LEDGER_SCHEMA_REL = MANIFEST_DIR + "/p3-frontend-ledger.schema.json"
EVIDENCE_DIR = "Saved/OriginalClient/p3-01"
TESTS_LOG_REL = "Saved/Logs/tests.log"
TESTS_EXTRACT_REL = EVIDENCE_DIR + "/tests-extract.txt"
B_REL = "Docs/recon/b-needs-owner.json"
UI_CONTRACT_REL = "Docs/recon/ui-tree-contracts.json"

SRC_H = "Source/LingXuJie/LXJOfflineFrontend.h"
SRC_CPP = "Source/LingXuJie/LXJOfflineFrontend.cpp"
SRC_FLOW_H = "Source/LingXuJie/LXJFlowSubsystem.h"
SRC_FLOW_CPP = "Source/LingXuJie/LXJFlowSubsystem.cpp"
SRC_LOGIN = "Source/LingXuJie/LXJLoginWidget.cpp"
SRC_SELECT = "Source/LingXuJie/LXJSelectWidget.cpp"
SRC_CREATE = "Source/LingXuJie/LXJCreationWidget.cpp"
SRC_GAMEMODE = "Source/LingXuJie/LXJGameMode.cpp"
SRC_MODES = "Source/LingXuJie/LXJFrontEndModes.cpp"
SRC_TESTS = "Source/LingXuJie/Private/Tests/LXJOfflineFrontendTests.cpp"
SRC_BUILD = "Source/LingXuJie/LingXuJie.Build.cs"
SRC_UI_LAYOUT = MANIFEST_DIR + "/p2-ui-ledger.json"

SOURCE_FILES = [
    SRC_H, SRC_CPP, SRC_FLOW_H, SRC_FLOW_CPP, SRC_LOGIN, SRC_SELECT, SRC_CREATE,
    SRC_GAMEMODE, SRC_MODES, SRC_TESTS, SRC_BUILD, SRC_UI_LAYOUT,
]
CODE_SOURCES = [
    SRC_H, SRC_CPP, SRC_FLOW_H, SRC_FLOW_CPP, SRC_LOGIN, SRC_SELECT, SRC_CREATE,
    SRC_GAMEMODE, SRC_MODES, SRC_TESTS, SRC_BUILD,
]

STATES = [
    "Boot", "ServerList", "LoginDialog", "SecondPassword", "CharacterCreation",
    "CharacterSelect", "World",
]
EVENTS = [
    "LoginSceneReady", "CharMakeSceneReady", "SelectSceneReady", "WorldSceneReady",
    "ServerSelected", "ServerConnectRequested", "LoginSubmitted", "SecondPasswordClosed",
    "SecondPasswordConfirmed", "CreateRequested", "CharacterCommitted", "CreationCancelled",
    "CharacterSelected", "DeleteRequested", "DeleteConfirmed", "WorldEnterRequested",
    "LogoutRequested",
]
GUARDS_ALL = ["None", "NoCharacter", "HasCharacter", "RosterHasSpace", "SlotOccupied", "HasSelectedCharacter"]
GUARD_NAMES = [g for g in GUARDS_ALL if g != "None"]
RULES = ["Entry", "Stay", "Travel"]

TRANSITIONS = [
    ("Boot", "LoginSceneReady", "None", "ServerList", "Entry"),
    ("Boot", "CharMakeSceneReady", "None", "CharacterCreation", "Entry"),
    ("Boot", "SelectSceneReady", "None", "CharacterSelect", "Entry"),
    ("Boot", "WorldSceneReady", "None", "World", "Entry"),
    ("ServerList", "ServerSelected", "None", "ServerList", "Stay"),
    ("ServerList", "ServerConnectRequested", "None", "LoginDialog", "Travel"),
    ("ServerList", "LoginSceneReady", "None", "ServerList", "Stay"),
    ("LoginDialog", "LoginSubmitted", "None", "SecondPassword", "Travel"),
    ("LoginDialog", "LoginSceneReady", "None", "LoginDialog", "Stay"),
    ("SecondPassword", "SecondPasswordClosed", "None", "LoginDialog", "Travel"),
    ("SecondPassword", "SecondPasswordConfirmed", "NoCharacter", "CharacterCreation", "Travel"),
    ("SecondPassword", "SecondPasswordConfirmed", "HasCharacter", "CharacterSelect", "Travel"),
    ("SecondPassword", "LoginSceneReady", "None", "SecondPassword", "Stay"),
    ("CharacterCreation", "CharMakeSceneReady", "None", "CharacterCreation", "Stay"),
    ("CharacterCreation", "CharacterCommitted", "RosterHasSpace", "CharacterSelect", "Travel"),
    ("CharacterCreation", "CreationCancelled", "None", "CharacterCreation", "Stay"),
    ("CharacterSelect", "SelectSceneReady", "None", "CharacterSelect", "Stay"),
    ("CharacterSelect", "CharacterSelected", "SlotOccupied", "CharacterSelect", "Stay"),
    ("CharacterSelect", "CreateRequested", "RosterHasSpace", "CharacterCreation", "Travel"),
    ("CharacterSelect", "DeleteRequested", "HasSelectedCharacter", "CharacterSelect", "Stay"),
    ("CharacterSelect", "DeleteConfirmed", "HasSelectedCharacter", "CharacterSelect", "Stay"),
    ("CharacterSelect", "WorldEnterRequested", "HasSelectedCharacter", "World", "Travel"),
    ("CharacterSelect", "LogoutRequested", "None", "ServerList", "Travel"),
    ("World", "WorldSceneReady", "None", "World", "Stay"),
]

RULE_COUNTS = {"Entry": 4, "Stay": 11, "Travel": 9}

# 24 bindings = 17 UI/GameMode trigger sites + 7 FlowSubsystem gate calls.
# `marker` is an exact single-space-normalized snippet inside `symbol`'s body.
BINDINGS = [
    # --- login panel (6)
    dict(id="login.scene_ready", panel="login", file=SRC_LOGIN, symbol="NativeConstruct",
         event="LoginSceneReady", kind="scene_ready",
         marker='Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::LoginSceneReady, TEXT("ULXJLoginWidget::NativeConstruct"))'),
    dict(id="login.server_selected", panel="login", file=SRC_LOGIN, symbol="SelectServer",
         event="ServerSelected", kind="button",
         marker='Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::ServerSelected, TEXT("ULXJLoginWidget::SelectServer"))'),
    dict(id="login.server_connect", panel="login", file=SRC_LOGIN, symbol="OnServerConnectClicked",
         event="ServerConnectRequested", kind="button",
         marker='Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::ServerConnectRequested, TEXT("ULXJLoginWidget::OnServerConnectClicked"))'),
    dict(id="login.login_submit", panel="login", file=SRC_LOGIN, symbol="OnLoginClicked",
         event="LoginSubmitted", kind="button",
         marker='Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::LoginSubmitted, TEXT("ULXJLoginWidget::OnLoginClicked"))'),
    dict(id="login.second_password_confirm", panel="login", file=SRC_LOGIN,
         symbol="OnSecondPasswordConfirmClicked", event="SecondPasswordConfirmed", kind="button",
         marker='Flow->ContinueAfterLogin();'),
    dict(id="login.second_password_close", panel="login", file=SRC_LOGIN,
         symbol="OnSecondPasswordCloseClicked", event="SecondPasswordClosed", kind="button",
         marker='Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::SecondPasswordClosed, TEXT("ULXJLoginWidget::OnSecondPasswordCloseClicked"))'),
    # --- select panel (7)
    dict(id="select.scene_ready", panel="select", file=SRC_SELECT, symbol="NativeConstruct",
         event="SelectSceneReady", kind="scene_ready",
         marker='Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::SelectSceneReady, TEXT("ULXJSelectWidget::NativeConstruct"))'),
    dict(id="select.create", panel="select", file=SRC_SELECT, symbol="OnCreateClicked",
         event="CreateRequested", kind="button", marker='Flow->StartCharMake();'),
    dict(id="select.enter_world", panel="select", file=SRC_SELECT, symbol="OnConnectClicked",
         event="WorldEnterRequested", kind="button", marker='Flow->EnterWorld();'),
    dict(id="select.logout", panel="select", file=SRC_SELECT, symbol="OnLogoutClicked",
         event="LogoutRequested", kind="button", marker='Flow->BeginLogin();'),
    dict(id="select.select_slot", panel="select", file=SRC_SELECT, symbol="SelectSlot",
         event="CharacterSelected", kind="button", marker='Flow->SelectCharacter(Index);'),
    dict(id="select.delete_request", panel="select", file=SRC_SELECT, symbol="OnDeleteClicked",
         event="DeleteRequested", kind="button",
         marker='Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::DeleteRequested, TEXT("ULXJSelectWidget::OnDeleteClicked"))'),
    dict(id="select.delete_confirm", panel="select", file=SRC_SELECT, symbol="OnDeleteClicked",
         event="DeleteConfirmed", kind="button", marker='Flow->DeleteSelectedCharacter();'),
    # --- creation panel (3)
    dict(id="creation.scene_ready", panel="creation", file=SRC_CREATE, symbol="NativeConstruct",
         event="CharMakeSceneReady", kind="scene_ready",
         marker='Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::CharMakeSceneReady, TEXT("ULXJCreationWidget::NativeConstruct"))'),
    dict(id="creation.cancel", panel="creation", file=SRC_CREATE, symbol="OnCancelClicked",
         event="CreationCancelled", kind="button",
         marker='Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::CreationCancelled, TEXT("ULXJCreationWidget::OnCancelClicked"))'),
    dict(id="creation.commit", panel="creation", file=SRC_CREATE, symbol="TryCommit",
         event="CharacterCommitted", kind="button", marker='if (!Flow->CommitCharacter(Definition))'),
    # --- game mode (1)
    dict(id="gamemode.world_scene_ready", panel="gamemode", file=SRC_GAMEMODE, symbol="StartPlay",
         event="WorldSceneReady", kind="scene_ready",
         marker='Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::WorldSceneReady, TEXT("ALXJGameMode::StartPlay"))'),
    # --- flow gates (7)
    dict(id="flow.select_character", panel="flow", file=SRC_FLOW_CPP, symbol="SelectCharacter",
         event="CharacterSelected", kind="flow_gate",
         marker='AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::CharacterSelected, MakeOfflineFrontendFacts(Characters.IsValidIndex(Index)), TEXT("SelectCharacter"))'),
    dict(id="flow.delete_confirmed", panel="flow", file=SRC_FLOW_CPP, symbol="DeleteSelectedCharacter",
         event="DeleteConfirmed", kind="flow_gate",
         marker='AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::DeleteConfirmed, MakeOfflineFrontendFacts(false), TEXT("DeleteSelectedCharacter"))'),
    dict(id="flow.logout", panel="flow", file=SRC_FLOW_CPP, symbol="BeginLogin",
         event="LogoutRequested", kind="flow_gate",
         marker='AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::LogoutRequested, MakeOfflineFrontendFacts(false), TEXT("BeginLogin"))'),
    dict(id="flow.create", panel="flow", file=SRC_FLOW_CPP, symbol="StartCharMake",
         event="CreateRequested", kind="flow_gate",
         marker='AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::CreateRequested, MakeOfflineFrontendFacts(false), TEXT("StartCharMake"))'),
    dict(id="flow.second_password_confirm", panel="flow", file=SRC_FLOW_CPP, symbol="ContinueAfterLogin",
         event="SecondPasswordConfirmed", kind="flow_gate",
         marker='AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::SecondPasswordConfirmed, MakeOfflineFrontendFacts(false), TEXT("ContinueAfterLogin"))'),
    dict(id="flow.commit_character", panel="flow", file=SRC_FLOW_CPP, symbol="CommitCharacter",
         event="CharacterCommitted", kind="flow_gate",
         marker='AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::CharacterCommitted, MakeOfflineFrontendFacts(false), TEXT("CommitCharacter"))'),
    dict(id="flow.enter_world", panel="flow", file=SRC_FLOW_CPP, symbol="EnterWorld",
         event="WorldEnterRequested", kind="flow_gate",
         marker='AcceptOfflineFrontendEvent(ELXJOfflineFrontendEvent::WorldEnterRequested, MakeOfflineFrontendFacts(false), TEXT("EnterWorld"))'),
]
BINDING_KINDS = ("scene_ready", "button", "flow_gate")

ACCEPT_FMT = "FRONTEND: state=%s event=%s -> %s accepted rule=%s guard=%s evidence=offline_adaptation caller=%s revision=%d"
REJECT_FMT = "FRONTEND: state=%s event=%s -> %s rejected reason=%s caller=%s revision=%d"

EXPECTED_TESTS = [
    "LingXuJie.OfflineFrontend.FirstRunPath",
    "LingXuJie.OfflineFrontend.GuardsAndRejections",
    "LingXuJie.OfflineFrontend.NamesAndGuards",
    "LingXuJie.OfflineFrontend.ReturnWithCharacterPath",
    "LingXuJie.OfflineFrontend.TransitionTable",
]
MIN_TOTAL_TESTS = 176

POLICY = {
    "staging_only": True,
    "formal_import_admitted": False,
    "runtime_claims": 0,
    "original_client_executed": False,
    "network_enabled": False,
    "network_refs_expected": 0,
    "legacy_polling_removed": True,
    "b_runtime_permitted": False,
    "holdouts_runtime_admitted": False,
    "evidence_grade": "offline_adaptation",
}

EXPECTED_COUNTS = {
    "states": 7, "events": 17, "transitions": 24, "guards": 5, "ui_bindings": 24,
    "offline_adaptations": 24, "network_refs": 0, "b_needs_owner": 10,
    "unapproved_b_claims": 0,
}

NETWORK_RE = re.compile(
    r'"(?:Http|Sockets|Networking|WebSockets|OnlineSubsystem[A-Za-z]*)"'
    r"|FHttpModule|IHttpRequest|FHttpRequestRef|FHttpRequest|FSocket\b|ISocketSubsystem"
    r"|FInternetAddr\b|FTcpSocketBuilder|FUdpSocketBuilder|FOnlineSubsystem\b"
    r"|Socket\.h|Http\.h|SocketsModule|HttpModule"
)
LEGACY_RE = re.compile(r"LXJLoginHUD|LLXJLoginHUD|GSelectEnterHeld|GSelectEscapeHeld|GLoginEnterHeld")
LEGACY_FILES = ["Source/LingXuJie/LXJLoginHUD.h", "Source/LingXuJie/LXJLoginHUD.cpp"]


# --------------------------------------------------------------------------- IO

def read_json(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def write_json(rel: str, doc) -> None:
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def write_text(rel: str, text: str) -> None:
    path = ROOT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


# ------------------------------------------------------------------ schema util

def _same(a, b) -> bool:
    return type(a) is type(b) and a == b


def validate_schema(instance, schema, root=None, path="$"):
    root = schema if root is None else root
    errs = []
    if not isinstance(schema, dict):
        return errs
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/"):
            return [f"{path}: unsupported $ref {ref}"]
        node = root
        try:
            for part in ref[2:].split("/"):
                node = node[part]
        except Exception:
            return [f"{path}: unresolved $ref {ref}"]
        return validate_schema(instance, node, root, path)
    if "type" in schema:
        t = schema["type"]
        ok = {
            "object": isinstance(instance, dict),
            "array": isinstance(instance, list),
            "string": isinstance(instance, str),
            "integer": isinstance(instance, int) and not isinstance(instance, bool),
            "number": isinstance(instance, (int, float)) and not isinstance(instance, bool),
            "boolean": isinstance(instance, bool),
            "null": instance is None,
        }.get(t, True)
        if not ok:
            errs.append(f"{path}: expected {t}")
            return errs
    if "const" in schema and not _same(instance, schema["const"]):
        errs.append(f"{path}: expected const {schema['const']!r}")
    if "enum" in schema and not any(_same(instance, e) for e in schema["enum"]):
        errs.append(f"{path}: not in enum {schema['enum']!r}")
    if "minLength" in schema and isinstance(instance, str) and len(instance) < schema["minLength"]:
        errs.append(f"{path}: shorter than {schema['minLength']}")
    if "maxLength" in schema and isinstance(instance, str) and len(instance) > schema["maxLength"]:
        errs.append(f"{path}: longer than {schema['maxLength']}")
    if "minimum" in schema and isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if instance < schema["minimum"]:
            errs.append(f"{path}: below minimum {schema['minimum']}")
    if "maximum" in schema and isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if instance > schema["maximum"]:
            errs.append(f"{path}: above maximum {schema['maximum']}")
    if isinstance(instance, dict):
        for req in schema.get("required", []):
            if req not in instance:
                errs.append(f"{path}: missing required {req}")
        props = schema.get("properties", {})
        for k, v in instance.items():
            if k in props:
                errs.extend(validate_schema(v, props[k], root, f"{path}.{k}"))
            elif schema.get("additionalProperties") is False:
                errs.append(f"{path}: unexpected property {k}")
    if isinstance(instance, list):
        if "minItems" in schema and len(instance) < schema["minItems"]:
            errs.append(f"{path}: fewer than {schema['minItems']} items")
        if "maxItems" in schema and len(instance) > schema["maxItems"]:
            errs.append(f"{path}: more than {schema['maxItems']} items")
        if "items" in schema:
            for i, item in enumerate(instance):
                errs.extend(validate_schema(item, schema["items"], root, f"{path}[{i}]"))
    return errs


# ---------------------------------------------------------------- source parsing

class SourceContext:
    def __init__(self, sha_overrides=None):
        self.sha_overrides = dict(sha_overrides or {})

    def path(self, rel: str) -> Path:
        return ROOT / rel

    def read(self, rel: str) -> str:
        return self.path(rel).read_text(encoding="utf-8").replace("\r\n", "\n")

    def sha(self, rel: str) -> str:
        if rel in self.sha_overrides:
            return self.sha_overrides[rel]
        return hashlib.sha256(self.path(rel).read_bytes()).hexdigest()

    def size(self, rel: str) -> int:
        return len(self.path(rel).read_bytes())


def parse_enum(text: str, enum_name: str):
    m = re.search(r"enum class\s+" + re.escape(enum_name) + r"\s*:\s*uint8\s*\{([^}]*)\}", text)
    if not m:
        return None
    body = re.sub(r"//[^\n]*", "", m.group(1))
    for b in re.findall(r"/\*.*?\*/", body, flags=re.S):
        body = body.replace(b, "")
    values = []
    has_count = False
    for token in body.split(","):
        token = token.strip()
        if not token:
            continue
        name = re.split(r"\s*=", token)[0].strip()
        if name == "Count":
            has_count = True
            continue
        values.append(name)
    return {"values": values, "has_count": has_count}


TRANSITION_RE = re.compile(
    r"\{\s*ELXJOfflineFrontendEvent::(\w+)\s*,\s*ELXJOfflineFrontendState::(\w+)\s*,"
    r"\s*ELXJOfflineFrontendGuard::(\w+)\s*,\s*ELXJOfflineFrontendState::(\w+)\s*,"
    r"\s*ELXJOfflineFrontendRule::(\w+)\s*\}"
)


def parse_transitions(text: str):
    return [
        {"from": m.group(2), "event": m.group(1), "guard": m.group(3), "to": m.group(4), "rule": m.group(5)}
        for m in TRANSITION_RE.finditer(text)
    ]


def function_span(text: str, symbol: str):
    lines = text.splitlines()
    pattern = re.compile(r"^[A-Za-z_][^\n]*\b" + re.escape(symbol) + r"\s*\(")
    for i, line in enumerate(lines):
        if pattern.match(line):
            for j in range(i + 1, len(lines)):
                if lines[j].rstrip() == "}":
                    return i + 1, j + 1, "\n".join(lines[i:j + 1])
            return i + 1, None, "\n".join(lines[i:])
    return None, None, None


def reachable_states():
    seen = {"Boot"}
    changed = True
    while changed:
        changed = False
        for (frm, _ev, _guard, to, _rule) in TRANSITIONS:
            if frm in seen and to not in seen:
                seen.add(to)
                changed = True
    return [s for s in STATES if s in seen]


# --------------------------------------------------------------- plan/schema gen

def transitions_doc():
    return [
        {"from": f, "event": e, "guard": g, "to": t, "rule": r, "evidence_grade": "offline_adaptation"}
        for (f, e, g, t, r) in TRANSITIONS
    ]


def bindings_doc():
    out = []
    for b in BINDINGS:
        out.append({
            "id": b["id"], "panel": b["panel"], "file": b["file"], "symbol": b["symbol"],
            "event": b["event"], "kind": b["kind"], "marker": b["marker"],
            "evidence_grade": "offline_adaptation", "verified": True,
        })
    return out


def build_plan():
    return {
        "schema_version": 1,
        "plan_id": "LXJ-718-p3-offline-frontend",
        "phase": PHASE,
        "card": CARD,
        "scope": SCOPE,
        "policy": dict(POLICY),
        "expected_counts": dict(EXPECTED_COUNTS),
        "state_machine": {
            "states": list(STATES),
            "events": list(EVENTS),
            "guards_all": list(GUARDS_ALL),
            "guards_non_none": list(GUARD_NAMES),
            "rules": list(RULES),
            "rule_counts": dict(RULE_COUNTS),
            "transitions": transitions_doc(),
        },
        "ui_bindings": bindings_doc(),
        "source_files": list(SOURCE_FILES),
        "code_sources": list(CODE_SOURCES),
        "b_source": B_REL,
        "ui_contract_source": UI_CONTRACT_REL,
        "ui_layout_source": SRC_UI_LAYOUT,
        "tests": {
            "source_log": TESTS_LOG_REL,
            "extract": TESTS_EXTRACT_REL,
            "expected_tests": list(EXPECTED_TESTS),
            "min_total": MIN_TOTAL_TESTS,
            "max_failed": 0,
        },
        "holdout_ids": [
            "H-UI-RECT", "H-UI-ANCHOR", "H-UI-NINESLICE", "H-UI-TEXT-MAP", "H-UI-FONT-MAP",
            "H-UI-PIXFMT", "H-UI-LAYER", "H-UI-CLIP", "H-UI-EVENTS", "H-C02-UI-WIDGET",
            "H-C02-PET", "H-C02-MAP-UI",
        ],
        "evidence_grade": "offline_adaptation",
        "runtime_claims": 0,
        "formal_import_admitted": False,
        "original_client_executed": False,
    }


def make_plan_schema():
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "LXJ-718 P3 offline frontend plan",
        "type": "object",
        "additionalProperties": False,
        "required": [
            "schema_version", "plan_id", "phase", "card", "scope", "policy", "expected_counts",
            "state_machine", "ui_bindings", "source_files", "code_sources", "b_source",
            "ui_contract_source", "ui_layout_source", "tests", "holdout_ids", "evidence_grade",
            "runtime_claims", "formal_import_admitted", "original_client_executed",
        ],
        "properties": {
            "schema_version": {"const": 1},
            "plan_id": {"const": "LXJ-718-p3-offline-frontend"},
            "phase": {"const": PHASE},
            "card": {"const": CARD},
            "scope": {"const": SCOPE},
            "policy": {
                "type": "object", "additionalProperties": False, "required": list(POLICY),
                "properties": {k: {"const": v} for k, v in POLICY.items()},
            },
            "expected_counts": {
                "type": "object", "additionalProperties": False, "required": list(EXPECTED_COUNTS),
                "properties": {k: {"const": v} for k, v in EXPECTED_COUNTS.items()},
            },
            "state_machine": {
                "type": "object", "additionalProperties": False,
                "required": ["states", "events", "guards_all", "guards_non_none", "rules", "rule_counts", "transitions"],
                "properties": {
                    "states": {"type": "array", "minItems": 7, "maxItems": 7, "items": {"type": "string"}},
                    "events": {"type": "array", "minItems": 17, "maxItems": 17, "items": {"type": "string"}},
                    "guards_all": {"type": "array", "minItems": 6, "maxItems": 6, "items": {"type": "string"}},
                    "guards_non_none": {"type": "array", "minItems": 5, "maxItems": 5, "items": {"type": "string"}},
                    "rules": {"type": "array", "minItems": 3, "maxItems": 3, "items": {"type": "string"}},
                    "rule_counts": {
                        "type": "object", "additionalProperties": False, "required": ["Entry", "Stay", "Travel"],
                        "properties": {k: {"type": "integer", "minimum": 0} for k in RULE_COUNTS},
                    },
                    "transitions": {
                        "type": "array", "minItems": 24, "maxItems": 24,
                        "items": {
                            "type": "object", "additionalProperties": False,
                            "required": ["from", "event", "guard", "to", "rule", "evidence_grade"],
                            "properties": {
                                "from": {"enum": list(STATES)},
                                "event": {"enum": list(EVENTS)},
                                "guard": {"enum": list(GUARDS_ALL)},
                                "to": {"enum": list(STATES)},
                                "rule": {"enum": list(RULES)},
                                "evidence_grade": {"const": "offline_adaptation"},
                            },
                        },
                    },
                },
            },
            "ui_bindings": {
                "type": "array", "minItems": 24, "maxItems": 24,
                "items": {
                    "type": "object", "additionalProperties": False,
                    "required": ["id", "panel", "file", "symbol", "event", "kind", "marker", "evidence_grade", "verified"],
                    "properties": {
                        "id": {"type": "string", "minLength": 1},
                        "panel": {"enum": ["login", "select", "creation", "gamemode", "flow"]},
                        "file": {"type": "string", "minLength": 1},
                        "symbol": {"type": "string", "minLength": 1},
                        "event": {"enum": list(EVENTS)},
                        "kind": {"enum": list(BINDING_KINDS)},
                        "marker": {"type": "string", "minLength": 1},
                        "evidence_grade": {"const": "offline_adaptation"},
                        "verified": {"const": True},
                    },
                },
            },
            "source_files": {"type": "array", "minItems": len(SOURCE_FILES), "items": {"type": "string"}},
            "code_sources": {"type": "array", "minItems": len(CODE_SOURCES), "items": {"type": "string"}},
            "b_source": {"const": B_REL},
            "ui_contract_source": {"const": UI_CONTRACT_REL},
            "ui_layout_source": {"const": SRC_UI_LAYOUT},
            "tests": {
                "type": "object", "additionalProperties": False,
                "required": ["source_log", "extract", "expected_tests", "min_total", "max_failed"],
                "properties": {
                    "source_log": {"const": TESTS_LOG_REL},
                    "extract": {"const": TESTS_EXTRACT_REL},
                    "expected_tests": {"type": "array", "minItems": 5, "maxItems": 5, "items": {"type": "string"}},
                    "min_total": {"const": MIN_TOTAL_TESTS},
                    "max_failed": {"const": 0},
                },
            },
            "holdout_ids": {"type": "array", "minItems": 12, "maxItems": 12, "items": {"type": "string"}},
            "evidence_grade": {"const": "offline_adaptation"},
            "runtime_claims": {"const": 0},
            "formal_import_admitted": {"const": False},
            "original_client_executed": {"const": False},
        },
    }


def make_ledger_schema():
    sha = {"type": "string", "minLength": 64, "maxLength": 64}
    return {
        "$schema": "http://json-schema.org/draft-07/schema#",
        "title": "LXJ-718 P3 offline frontend ledger",
        "type": "object",
        "additionalProperties": False,
        "required": [
            "schema_version", "ledger_id", "phase", "card", "scope", "verdict", "evidence_grade",
            "runtime_claims", "formal_import_admitted", "original_client_executed",
            "plan", "plan_schema", "ledger_schema", "policy", "sources", "state_machine",
            "ui_bindings", "flow_runtime", "legacy_polling_refs", "evidence",
            "b_needs_owner", "unapproved_b_claims", "holdouts", "counts",
        ],
        "properties": {
            "schema_version": {"const": 1},
            "ledger_id": {"const": "LXJ-718-p3-offline-frontend-ledger"},
            "phase": {"const": PHASE},
            "card": {"const": CARD},
            "scope": {"const": SCOPE},
            "verdict": {"enum": ["pass", "fail"]},
            "evidence_grade": {"const": "offline_adaptation"},
            "runtime_claims": {"const": 0},
            "formal_import_admitted": {"const": False},
            "original_client_executed": {"const": False},
            "plan": {"type": "object", "required": ["path", "sha256"], "properties": {"path": {"const": PLAN_REL}, "sha256": sha}},
            "plan_schema": {"type": "object", "required": ["path", "sha256"], "properties": {"path": {"const": PLAN_SCHEMA_REL}, "sha256": sha}},
            "ledger_schema": {"type": "object", "required": ["path", "sha256"], "properties": {"path": {"const": LEDGER_SCHEMA_REL}, "sha256": sha}},
            "policy": {
                "type": "object", "additionalProperties": False, "required": list(POLICY),
                "properties": {k: {"const": v} for k, v in POLICY.items()},
            },
            "sources": {
                "type": "array", "minItems": len(SOURCE_FILES), "maxItems": len(SOURCE_FILES),
                "items": {
                    "type": "object", "required": ["path", "sha256", "byte_size"],
                    "properties": {"path": {"type": "string"}, "sha256": sha, "byte_size": {"type": "integer", "minimum": 0}},
                },
            },
            "state_machine": {
                "type": "object", "required": ["states", "events", "guards_all", "guards_non_none", "rule_counts", "reachable_states", "transitions"],
                "properties": {
                    "states": {"type": "array", "minItems": 7, "maxItems": 7},
                    "events": {"type": "array", "minItems": 17, "maxItems": 17},
                    "guards_all": {"type": "array", "minItems": 6, "maxItems": 6},
                    "guards_non_none": {"type": "array", "minItems": 5, "maxItems": 5},
                    "rule_counts": {"type": "object", "required": ["Entry", "Stay", "Travel"]},
                    "reachable_states": {"type": "array", "minItems": 7, "maxItems": 7},
                    "transitions": {
                        "type": "array", "minItems": 24, "maxItems": 24,
                        "items": {
                            "type": "object", "required": ["from", "event", "guard", "to", "rule", "evidence_grade"],
                            "properties": {
                                "from": {"enum": list(STATES)}, "event": {"enum": list(EVENTS)},
                                "guard": {"enum": list(GUARDS_ALL)}, "to": {"enum": list(STATES)},
                                "rule": {"enum": list(RULES)}, "evidence_grade": {"const": "offline_adaptation"},
                            },
                        },
                    },
                },
            },
            "ui_bindings": {
                "type": "array", "minItems": 24, "maxItems": 24,
                "items": {
                    "type": "object", "required": ["id", "panel", "file", "symbol", "event", "kind", "marker", "evidence_grade", "verified"],
                    "properties": {
                        "verified": {"const": True},
                        "evidence_grade": {"const": "offline_adaptation"},
                    },
                },
            },
            "flow_runtime": {
                "type": "object", "additionalProperties": False,
                "required": ["accept_log_format", "reject_log_format", "accept_log_present", "reject_log_present"],
                "properties": {
                    "accept_log_format": {"const": ACCEPT_FMT},
                    "reject_log_format": {"const": REJECT_FMT},
                    "accept_log_present": {"const": True},
                    "reject_log_present": {"const": True},
                },
            },
            "legacy_polling_refs": {"const": 0},
            "evidence": {
                "type": "object", "required": ["tests"],
                "properties": {
                    "tests": {
                        "type": "object",
                        "required": ["log", "extract", "extract_sha256", "extract_byte_size", "expected",
                                     "total_completed", "total_failed", "offline_frontend_completed",
                                     "offline_frontend_failed", "tests"],
                        "properties": {
                            "log": {"const": TESTS_LOG_REL},
                            "extract": {"const": TESTS_EXTRACT_REL},
                            "extract_sha256": sha,
                            "extract_byte_size": {"type": "integer", "minimum": 1},
                            "total_completed": {"type": "integer", "minimum": MIN_TOTAL_TESTS},
                            "total_failed": {"type": "integer", "minimum": 0},
                            "offline_frontend_completed": {"const": 5},
                            "offline_frontend_failed": {"const": 0},
                            "expected": {"const": len(EXPECTED_TESTS)},
                        },
                    },
                },
            },
            "b_needs_owner": {"const": 10},
            "unapproved_b_claims": {"const": 0},
            "holdouts": {
                "type": "array", "minItems": 12, "maxItems": 12,
                "items": {
                    "type": "object", "required": ["id", "source_claim_id", "status", "topic", "runtime_admitted"],
                    "properties": {
                        "runtime_admitted": {"const": False},
                        "status": {"enum": ["hypothesis_only", "blocked"]},
                    },
                },
            },
            "counts": {
                "type": "object", "additionalProperties": False, "required": list(EXPECTED_COUNTS),
                "properties": {k: {"type": "integer", "minimum": 0} for k in EXPECTED_COUNTS},
            },
        },
    }


# ------------------------------------------------------------------- test extract

def build_extract(log_text: str) -> str:
    completed = [ln for ln in log_text.splitlines() if "Test Completed" in ln]
    failed = [ln for ln in completed if re.search(r"Result=\{(?:Fail|Error)\}", ln)]
    offline = []
    for ln in completed:
        m = re.search(r"Result=\{(\w+)\}.*Path=\{(LingXuJie\.OfflineFrontend\.[^}]+)\}", ln)
        if m:
            offline.append((m.group(2), m.group(1)))
    offline.sort()
    offline_failed = [x for x in offline if x[1] != "Success"]
    out = [
        f"total_completed={len(completed)}",
        f"total_failed={len(failed)}",
        f"offline_frontend_completed={len(offline)}",
        f"offline_frontend_failed={len(offline_failed)}",
    ]
    for name, result in offline:
        out.append(f"{name} Result={{{result}}}")
    return "\n".join(out) + "\n"


def parse_extract(text: str):
    d = {}
    tests = {}
    for ln in text.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        if ln.startswith("LingXuJie."):
            name, _, res = ln.partition(" ")
            tests[name] = res
        elif "=" in ln:
            k, v = ln.split("=", 1)
            d[k.strip()] = int(v.strip())
    return d, tests


def log_has_success(log_text: str, full_name: str, short_name: str) -> bool:
    pat = re.compile(r"Test Completed\. Result=\{Success\} Name=\{" + re.escape(short_name) + r"\} Path=\{" + re.escape(full_name) + r"\}")
    return bool(pat.search(log_text))


# --------------------------------------------------------------------- ledger

def source_entries(ctx: SourceContext):
    return [{"path": rel, "sha256": ctx.sha(rel), "byte_size": ctx.size(rel)} for rel in SOURCE_FILES]


def compute_network_hits(texts):
    hits = []
    for rel, text in texts.items():
        for m in NETWORK_RE.finditer(text):
            hits.append(f"{rel}:{m.group(0)}")
    return hits


def compute_legacy_hits(texts):
    hits = []
    for rel, text in texts.items():
        for m in LEGACY_RE.finditer(text):
            hits.append(f"{rel}:{m.group(0)}")
    return hits


def compute_b(doc):
    entries = doc.get("entries", []) if isinstance(doc, dict) else []
    unapproved = 0
    if isinstance(doc, dict) and doc.get("runtime_permitted") is True:
        unapproved += 1
    for e in entries:
        if isinstance(e, dict) and e.get("runtime_admitted") is True:
            unapproved += 1
    return entries, unapproved


def compute_holdouts(doc):
    out = []
    for h in (doc.get("holdouts", []) if isinstance(doc, dict) else []):
        if isinstance(h, dict):
            out.append({
                "id": h.get("id"),
                "source_claim_id": h.get("source_claim_id"),
                "status": h.get("status"),
                "topic": h.get("topic"),
                "runtime_admitted": h.get("runtime_admitted"),
            })
    return out


def build_ledger(plan, ctx: SourceContext):
    extract_text = ctx.read(TESTS_EXTRACT_REL)
    d, tests = parse_extract(extract_text)
    flow_text = ctx.read(SRC_FLOW_CPP)
    code_texts = {rel: ctx.read(rel) for rel in CODE_SOURCES}
    b_doc = read_json(B_REL)
    entries, unapproved = compute_b(doc=b_doc)
    ui_doc = read_json(UI_CONTRACT_REL)
    holdouts = compute_holdouts(ui_doc)
    network_hits = compute_network_hits(code_texts)
    legacy_hits = compute_legacy_hits(code_texts)
    tx = transitions_doc()
    counts = {
        "states": len(STATES),
        "events": len(EVENTS),
        "transitions": len(tx),
        "guards": len(GUARD_NAMES),
        "ui_bindings": len(BINDINGS),
        "offline_adaptations": sum(1 for t in tx if t["evidence_grade"] == "offline_adaptation"),
        "network_refs": len(network_hits),
        "b_needs_owner": len(entries),
        "unapproved_b_claims": unapproved,
    }
    return {
        "schema_version": 1,
        "ledger_id": "LXJ-718-p3-offline-frontend-ledger",
        "phase": PHASE,
        "card": CARD,
        "scope": SCOPE,
        "verdict": "pass",
        "evidence_grade": "offline_adaptation",
        "runtime_claims": 0,
        "formal_import_admitted": False,
        "original_client_executed": False,
        "plan": {"path": PLAN_REL, "sha256": ctx.sha(PLAN_REL)},
        "plan_schema": {"path": PLAN_SCHEMA_REL, "sha256": ctx.sha(PLAN_SCHEMA_REL)},
        "ledger_schema": {"path": LEDGER_SCHEMA_REL, "sha256": ctx.sha(LEDGER_SCHEMA_REL)},
        "policy": dict(POLICY),
        "sources": source_entries(ctx),
        "state_machine": {
            "states": list(STATES),
            "events": list(EVENTS),
            "guards_all": list(GUARDS_ALL),
            "guards_non_none": list(GUARD_NAMES),
            "rule_counts": dict(RULE_COUNTS),
            "reachable_states": reachable_states(),
            "transitions": tx,
        },
        "ui_bindings": bindings_doc(),
        "flow_runtime": {
            "accept_log_format": ACCEPT_FMT,
            "reject_log_format": REJECT_FMT,
            "accept_log_present": ACCEPT_FMT in flow_text,
            "reject_log_present": REJECT_FMT in flow_text,
        },
        "legacy_polling_refs": len(legacy_hits),
        "evidence": {
            "tests": {
                "log": TESTS_LOG_REL,
                "extract": TESTS_EXTRACT_REL,
                "extract_sha256": ctx.sha(TESTS_EXTRACT_REL),
                "extract_byte_size": ctx.size(TESTS_EXTRACT_REL),
                "expected": len(EXPECTED_TESTS),
                "total_completed": d.get("total_completed", -1),
                "total_failed": d.get("total_failed", -1),
                "offline_frontend_completed": d.get("offline_frontend_completed", -1),
                "offline_frontend_failed": d.get("offline_frontend_failed", -1),
                "tests": tests,
            },
        },
        "b_needs_owner": len(entries),
        "unapproved_b_claims": unapproved,
        "holdouts": holdouts,
        "counts": counts,
    }


# ----------------------------------------------------------------------- audit

def audit_ledger(ledger, ctx: SourceContext | None = None):
    ctx = ctx or SourceContext()
    issues = []
    if not isinstance(ledger, dict):
        return ["ledger is not an object"]
    for rel in (PLAN_REL, PLAN_SCHEMA_REL, LEDGER_SCHEMA_REL, TESTS_EXTRACT_REL):
        if not (ROOT / rel).exists():
            issues.append(f"missing file {rel}")
    if issues:
        return issues
    try:
        plan = read_json(PLAN_REL)
        plan_schema = read_json(PLAN_SCHEMA_REL)
        ledger_schema = read_json(LEDGER_SCHEMA_REL)
    except Exception as exc:  # noqa: BLE001
        return [f"read error: {exc}"]
    for err in validate_schema(plan, plan_schema):
        issues.append("plan schema: " + err)
    for err in validate_schema(ledger, ledger_schema):
        issues.append("ledger schema: " + err)

    def expect(cond, msg):
        if not cond:
            issues.append(msg)

    expect(plan.get("phase") == PHASE and plan.get("card") == CARD and plan.get("scope") == SCOPE,
           "plan identity mismatch")
    expect(ledger.get("phase") == PHASE and ledger.get("card") == CARD and ledger.get("scope") == SCOPE,
           "ledger identity mismatch")
    expect(ledger.get("verdict") == "pass", f"verdict is {ledger.get('verdict')!r}")

    # pinned hashes
    expect(isinstance(ledger.get("plan"), dict) and ledger["plan"].get("sha256") == ctx.sha(PLAN_REL),
           "plan sha256 mismatch with disk")
    expect(isinstance(ledger.get("plan_schema"), dict) and ledger["plan_schema"].get("sha256") == ctx.sha(PLAN_SCHEMA_REL),
           "plan_schema sha256 mismatch with disk")
    expect(isinstance(ledger.get("ledger_schema"), dict) and ledger["ledger_schema"].get("sha256") == ctx.sha(LEDGER_SCHEMA_REL),
           "ledger_schema sha256 mismatch with disk")
    expect(ledger.get("policy") == POLICY, "ledger policy differs from pinned policy")
    expect(plan.get("policy") == POLICY, "plan policy differs from pinned policy")

    # sources on disk
    computed_sources = source_entries(ctx)
    expect(ledger.get("sources") == computed_sources, "ledger sources differ from disk (path/sha256/byte_size)")
    ledger_src_paths = [s.get("path") for s in ledger.get("sources", []) if isinstance(s, dict)]
    expect(ledger_src_paths == SOURCE_FILES, "ledger sources order/paths differ from pinned source_files")

    # C++ header enums and cpp transition table on disk
    try:
        header_text = ctx.read(SRC_H)
        cpp_text = ctx.read(SRC_CPP)
    except Exception as exc:  # noqa: BLE001
        return issues + [f"source read error: {exc}"]
    parsed_states = parse_enum(header_text, "ELXJOfflineFrontendState")
    parsed_events = parse_enum(header_text, "ELXJOfflineFrontendEvent")
    parsed_guards = parse_enum(header_text, "ELXJOfflineFrontendGuard")
    parsed_rules = parse_enum(header_text, "ELXJOfflineFrontendRule")
    expect(parsed_states is not None and parsed_states["has_count"], "cannot parse ELXJOfflineFrontendState enum (with Count)")
    expect(parsed_events is not None and parsed_events["has_count"], "cannot parse ELXJOfflineFrontendEvent enum (with Count)")
    expect(parsed_guards is not None and parsed_guards["has_count"], "cannot parse ELXJOfflineFrontendGuard enum (with Count)")
    expect(parsed_rules is not None, "cannot parse ELXJOfflineFrontendRule enum")
    sm = ledger.get("state_machine", {}) if isinstance(ledger.get("state_machine"), dict) else {}
    psm = plan.get("state_machine", {}) if isinstance(plan.get("state_machine"), dict) else {}
    s_states = parsed_states["values"] if parsed_states else None
    s_events = parsed_events["values"] if parsed_events else None
    s_guards = parsed_guards["values"] if parsed_guards else None
    s_rules = parsed_rules["values"] if parsed_rules else None
    expect(s_states == STATES == sm.get("states") == psm.get("states"), "state enum mismatch vs plan/ledger")
    expect(s_events == EVENTS == sm.get("events") == psm.get("events"), "event enum mismatch vs plan/ledger")
    expect(s_guards == GUARDS_ALL == sm.get("guards_all") == psm.get("guards_all"), "guard enum mismatch vs plan/ledger")
    expect(s_rules == RULES == psm.get("rules"), "rule enum mismatch vs plan")
    expect(sm.get("guards_non_none") == GUARD_NAMES == psm.get("guards_non_none"), "guard list mismatch")
    expect(sm.get("states") == STATES and sm.get("events") == EVENTS, "ledger state/event lists differ from pinned declarations")

    parsed_tx = parse_transitions(cpp_text)
    plan_tx = psm.get("transitions", [])
    plan_tx_core = [{k: v for k, v in t.items() if k != "evidence_grade"} for t in plan_tx if isinstance(t, dict)]
    expect(parsed_tx == plan_tx_core, f"parsed cpp transition table ({len(parsed_tx)} rows) differs from plan ({len(plan_tx_core)} rows)")
    expected_tx = transitions_doc()
    expect(plan_tx == expected_tx, "plan transitions differ from pinned transition table")
    expect(sm.get("transitions") == plan_tx, "ledger transitions differ from plan transitions")
    expect(len(parsed_tx) == 24, f"transition count is {len(parsed_tx)}, expected 24")
    for t in sm.get("transitions", []) if isinstance(sm.get("transitions"), list) else []:
        if isinstance(t, dict):
            expect(t.get("evidence_grade") == "offline_adaptation", f"transition {t.get('from')}/{t.get('event')} grade is {t.get('evidence_grade')!r}")
    rule_counts = {r: sum(1 for t in parsed_tx if t["rule"] == r) for r in RULES}
    expect(rule_counts == RULE_COUNTS, f"rule counts from source are {rule_counts}, expected {RULE_COUNTS}")
    expect(sm.get("rule_counts") == RULE_COUNTS, "ledger rule_counts mismatch")
    expect(sm.get("reachable_states") == reachable_states(), "ledger reachable_states mismatch")
    expect(reachable_states() == STATES, "not all states reachable from Boot")

    # UI bindings: ledger must equal plan and marker must live inside the function span on disk
    plan_bindings = plan.get("ui_bindings", [])
    ledger_bindings = ledger.get("ui_bindings", []) if isinstance(ledger.get("ui_bindings"), list) else []
    expect(len(plan_bindings) == 24, f"plan ui_bindings count is {len(plan_bindings)}")
    expect(ledger_bindings == plan_bindings, "ledger ui_bindings differ from plan ui_bindings")
    expect(ledger_bindings == bindings_doc(), "ledger ui_bindings differ from pinned bindings")
    expect([b.get("id") for b in ledger_bindings] == [b["id"] for b in BINDINGS], "ui_bindings ids/order mismatch")
    file_cache = {}
    for b in ledger_bindings:
        if not isinstance(b, dict):
            issues.append("ui_bindings entry is not an object")
            continue
        bid = b.get("id")
        expect(b.get("file") in SOURCE_FILES, f"binding {bid}: file {b.get('file')!r} not in pinned source_files")
        expect(b.get("event") in EVENTS, f"binding {bid}: event {b.get('event')!r} not in events")
        expect(b.get("kind") in BINDING_KINDS, f"binding {bid}: kind {b.get('kind')!r} invalid")
        expect(b.get("evidence_grade") == "offline_adaptation", f"binding {bid}: grade {b.get('evidence_grade')!r} not offline_adaptation")
        expect(b.get("verified") is True, f"binding {bid}: verified is not true")
        rel = b.get("file")
        if rel not in file_cache and isinstance(rel, str) and (ROOT / rel).exists():
            file_cache[rel] = ctx.read(rel)
        text = file_cache.get(rel)
        if text is None:
            issues.append(f"binding {bid}: cannot read file {rel}")
            continue
        ln0, ln1, span = function_span(text, str(b.get("symbol")))
        if span is None:
            issues.append(f"binding {bid}: symbol {b.get('symbol')!r} not found in {rel}")
            continue
        expect(norm(str(b.get("marker"))) in norm(span),
               f"binding {bid}: marker not found inside {b.get('symbol')} in {rel} (lines {ln0}-{ln1})")

    # flow runtime log format present in source
    try:
        flow_text = ctx.read(SRC_FLOW_CPP)
    except Exception as exc:  # noqa: BLE001
        flow_text = ""
        issues.append(f"flow source read error: {exc}")
    expected_flow_runtime = {
        "accept_log_format": ACCEPT_FMT, "reject_log_format": REJECT_FMT,
        "accept_log_present": ACCEPT_FMT in flow_text, "reject_log_present": REJECT_FMT in flow_text,
    }
    expect(ledger.get("flow_runtime") == expected_flow_runtime, "flow_runtime log format mismatch with source")
    expect(expected_flow_runtime["accept_log_present"] is True, "accept log format missing from LXJFlowSubsystem.cpp")
    expect(expected_flow_runtime["reject_log_present"] is True, "reject log format missing from LXJFlowSubsystem.cpp")

    # legacy polling removed
    try:
        code_texts = {rel: ctx.read(rel) for rel in CODE_SOURCES}
    except Exception as exc:  # noqa: BLE001
        return issues + [f"code source read error: {exc}"]
    legacy_hits = compute_legacy_hits(code_texts)
    expect(legacy_hits == [], f"legacy polling/HUD references found: {legacy_hits[:5]}")
    expect(ledger.get("legacy_polling_refs") == len(legacy_hits), f"legacy_polling_refs is {ledger.get('legacy_polling_refs')}, disk has {len(legacy_hits)}")
    for rel in LEGACY_FILES:
        expect(not (ROOT / rel).exists(), f"legacy HUD file still exists: {rel}")
    network_hits = compute_network_hits(code_texts)
    expect(network_hits == [], f"network references found: {network_hits[:5]}")

    # tests evidence
    try:
        extract_text = ctx.read(TESTS_EXTRACT_REL)
    except Exception as exc:  # noqa: BLE001
        return issues + [f"tests extract read error: {exc}"]
    d, parsed_tests = parse_extract(extract_text)
    ev = ledger.get("evidence", {}) if isinstance(ledger.get("evidence"), dict) else {}
    tev = ev.get("tests", {}) if isinstance(ev.get("tests"), dict) else {}
    expect(tev.get("log") == TESTS_LOG_REL, "tests log path mismatch")
    expect(tev.get("extract") == TESTS_EXTRACT_REL, "tests extract path mismatch")
    expect(tev.get("extract_sha256") == ctx.sha(TESTS_EXTRACT_REL), "tests extract sha256 mismatch with disk")
    expect(tev.get("extract_byte_size") == ctx.size(TESTS_EXTRACT_REL), "tests extract byte_size mismatch with disk")
    expect(tev.get("total_completed") == d.get("total_completed"), "tests total_completed mismatch with extract")
    expect(tev.get("total_failed") == d.get("total_failed"), "tests total_failed mismatch with extract")
    expect(tev.get("offline_frontend_completed") == d.get("offline_frontend_completed"), "tests offline_frontend_completed mismatch with extract")
    expect(tev.get("offline_frontend_failed") == d.get("offline_frontend_failed"), "tests offline_frontend_failed mismatch with extract")
    expect(d.get("total_completed", -1) >= MIN_TOTAL_TESTS, f"extract total_completed {d.get('total_completed')} < baseline {MIN_TOTAL_TESTS}")
    expect(d.get("total_failed", -1) <= 0, f"extract total_failed is {d.get('total_failed')}")
    expect(d.get("offline_frontend_completed", -1) == 5, f"extract offline_frontend_completed is {d.get('offline_frontend_completed')}")
    expect(d.get("offline_frontend_failed", -1) == 0, f"extract offline_frontend_failed is {d.get('offline_frontend_failed')}")
    expect(sorted(parsed_tests) == sorted(EXPECTED_TESTS), "extract offline frontend test set differs from expected 5 tests")
    expect(all(v == "Result={Success}" for v in parsed_tests.values()), "extract has a non-Success offline frontend test")
    expect(tev.get("expected") == len(EXPECTED_TESTS), "tests expected count mismatch")
    expect(tev.get("tests") == parsed_tests, "ledger evidence tests map mismatch with extract")
    # live log gate: the current Saved/Logs/tests.log must show all 5 tests Success, no Fail/Error
    if (ROOT / TESTS_LOG_REL).exists():
        log_text = (ROOT / TESTS_LOG_REL).read_text(encoding="utf-8", errors="replace")
        for full_name in EXPECTED_TESTS:
            short = full_name.rsplit(".", 1)[-1]
            expect(log_has_success(log_text, full_name, short), f"live tests.log missing Success line for {full_name}")
        live_completed = [ln for ln in log_text.splitlines() if "Test Completed" in ln]
        live_failed = [ln for ln in live_completed if re.search(r"Result=\{(?:Fail|Error)\}", ln)]
        expect(not live_failed, f"live tests.log has {len(live_failed)} failed tests")
        expect(len(live_completed) >= MIN_TOTAL_TESTS, f"live tests.log completed {len(live_completed)} < {MIN_TOTAL_TESTS}")
    else:
        issues.append(f"live tests log missing: {TESTS_LOG_REL}")

    # B needs owner / unapproved claims
    try:
        b_doc = read_json(B_REL)
    except Exception as exc:  # noqa: BLE001
        return issues + [f"B json read error: {exc}"]
    entries, unapproved = compute_b(b_doc)
    expect(isinstance(b_doc, dict) and b_doc.get("status") == "needs_owner", "B ledger status is not needs_owner")
    expect(isinstance(b_doc, dict) and b_doc.get("runtime_permitted") is False, "B ledger runtime_permitted is not false")
    expect(len(entries) == 10, f"B ledger entries is {len(entries)}, expected 10")
    expect(all(isinstance(e, dict) and e.get("status") == "needs_owner" for e in entries), "B ledger has an entry whose status is not needs_owner")
    expect(all(isinstance(e, dict) and e.get("runtime_admitted") is False for e in entries), "B ledger has runtime_admitted=true entry")
    expect(ledger.get("b_needs_owner") == len(entries), f"ledger b_needs_owner is {ledger.get('b_needs_owner')}, disk has {len(entries)}")
    expect(ledger.get("unapproved_b_claims") == unapproved, f"ledger unapproved_b_claims is {ledger.get('unapproved_b_claims')}, disk has {unapproved}")
    expect(unapproved == 0, f"unapproved B claims found: {unapproved}")

    # holdouts from the P0 UI tree contract ledger
    try:
        ui_doc = read_json(UI_CONTRACT_REL)
    except Exception as exc:  # noqa: BLE001
        return issues + [f"UI contract json read error: {exc}"]
    holdouts = compute_holdouts(ui_doc)
    expect(isinstance(ui_doc, dict) and ui_doc.get("runtime_admitted") is False, "UI contract runtime_admitted is not false")
    expect(isinstance(ui_doc, dict) and ui_doc.get("claim_level") == "static_only", "UI contract claim_level is not static_only")
    expect(ledger.get("holdouts") == holdouts, "ledger holdouts differ from UI contract json")
    holdout_ids = [h.get("id") for h in holdouts]
    expect(holdout_ids == plan.get("holdout_ids"), "holdout ids/order differ from plan holdout_ids")
    expect(len(holdouts) == 12, f"holdout count is {len(holdouts)}, expected 12")
    for h in holdouts:
        expect(h.get("runtime_admitted") is False, f"holdout {h.get('id')} runtime_admitted is not false")
        expect(h.get("status") in ("hypothesis_only", "blocked"), f"holdout {h.get('id')} status {h.get('status')!r} is not unproven")

    # counts recomputed and compared
    computed_counts = {
        "states": len(s_states) if s_states else 0,
        "events": len(s_events) if s_events else 0,
        "transitions": len(parsed_tx),
        "guards": len([g for g in (s_guards or []) if g != "None"]),
        "ui_bindings": len(ledger_bindings),
        "offline_adaptations": sum(
            1 for t in (sm.get("transitions", []) if isinstance(sm.get("transitions"), list) else [])
            if isinstance(t, dict) and t.get("evidence_grade") == "offline_adaptation"
        ),
        "network_refs": len(network_hits),
        "b_needs_owner": len(entries),
        "unapproved_b_claims": unapproved,
    }
    expect(ledger.get("counts") == computed_counts, f"ledger counts differ from recomputed counts: {computed_counts}")
    expect(computed_counts == EXPECTED_COUNTS, f"recomputed counts differ from expected counts: {computed_counts}")
    expect(plan.get("expected_counts") == EXPECTED_COUNTS, "plan expected_counts differ from pinned counts")

    # grade + isolation claims
    expect(ledger.get("evidence_grade") == "offline_adaptation", "ledger evidence_grade is not offline_adaptation")
    expect(ledger.get("runtime_claims") == 0, "ledger runtime_claims is not 0")
    expect(ledger.get("formal_import_admitted") is False, "ledger formal_import_admitted is not false")
    expect(ledger.get("original_client_executed") is False, "ledger original_client_executed is not false")
    return issues


# ----------------------------------------------------------------- commands

def _gate_line(c):
    return (
        f"ORIGINAL_REPLICA_P3_FRONTEND: PASS states={c['states']} events={c['events']} "
        f"transitions={c['transitions']} guards={c['guards']} ui_bindings={c['ui_bindings']} "
        f"offline_adaptations={c['offline_adaptations']} network_refs={c['network_refs']} "
        f"b_needs_owner={c['b_needs_owner']} unapproved_b_claims={c['unapproved_b_claims']}"
    )


def cmd_assemble():
    write_json(PLAN_SCHEMA_REL, make_plan_schema())
    write_json(LEDGER_SCHEMA_REL, make_ledger_schema())
    write_json(PLAN_REL, build_plan())
    ctx = SourceContext()
    if not (ROOT / TESTS_LOG_REL).exists():
        print(f"P3 FRONTEND ASSEMBLE: FAIL tests log missing ({TESTS_LOG_REL}); run Tools/RunTests.ps1 first")
        return 1
    log_text = (ROOT / TESTS_LOG_REL).read_text(encoding="utf-8", errors="replace")
    write_text(TESTS_EXTRACT_REL, build_extract(log_text))
    plan = read_json(PLAN_REL)
    ledger = build_ledger(plan, ctx)
    issues = audit_ledger(ledger, ctx)
    ledger["verdict"] = "pass" if not issues else "fail"
    write_json(LEDGER_REL, ledger)
    if issues:
        print(f"P3 FRONTEND ASSEMBLE: FAIL issues={len(issues)}")
        for i in issues[:30]:
            print("  - " + i)
        return 1
    c = ledger["counts"]
    line = (
        f"P3 FRONTEND ASSEMBLE: OK ledger={LEDGER_REL} states={c['states']} events={c['events']} "
        f"transitions={c['transitions']} ui_bindings={c['ui_bindings']}"
    )
    write_text(EVIDENCE_DIR + "/assemble.txt", line + "\n")
    print(line)
    return 0


def cmd_check():
    if not (ROOT / LEDGER_REL).exists():
        print(f"ORIGINAL_REPLICA_P3_FRONTEND: FAIL ledger missing ({LEDGER_REL})")
        return 1
    try:
        ledger = read_json(LEDGER_REL)
    except Exception as exc:  # noqa: BLE001
        print(f"ORIGINAL_REPLICA_P3_FRONTEND: FAIL ledger unreadable: {exc}")
        return 1
    if not isinstance(ledger, dict) or ledger.get("verdict") != "pass":
        print(f"ORIGINAL_REPLICA_P3_FRONTEND: FAIL verdict={ledger.get('verdict') if isinstance(ledger, dict) else 'invalid'!r}")
        return 1
    issues = audit_ledger(ledger)
    if issues:
        print(f"ORIGINAL_REPLICA_P3_FRONTEND: FAIL issues={len(issues)}")
        for i in issues[:30]:
            print("  - " + i)
        return 1
    line = _gate_line(ledger["counts"])
    write_text(EVIDENCE_DIR + "/check.txt", line + "\n")
    print(line)
    return 0


def _mutants():
    zero = "0" * 64
    return [
        ("verdict_fail", lambda l: l.__setitem__("verdict", "fail")),
        ("phase_p2", lambda l: l.__setitem__("phase", "P2")),
        ("policy_staging_false", lambda l: l["policy"].__setitem__("staging_only", False)),
        ("policy_network_true", lambda l: l["policy"].__setitem__("network_enabled", True)),
        ("count_states", lambda l: l["counts"].__setitem__("states", l["counts"]["states"] + 1)),
        ("count_transitions", lambda l: l["counts"].__setitem__("transitions", l["counts"]["transitions"] - 1)),
        ("count_ui_bindings", lambda l: l["counts"].__setitem__("ui_bindings", l["counts"]["ui_bindings"] - 1)),
        ("count_network_refs", lambda l: l["counts"].__setitem__("network_refs", l["counts"]["network_refs"] + 1)),
        ("count_b_needs_owner", lambda l: l["counts"].__setitem__("b_needs_owner", l["counts"]["b_needs_owner"] - 1)),
        ("count_unapproved_b", lambda l: l["counts"].__setitem__("unapproved_b_claims", l["counts"]["unapproved_b_claims"] + 1)),
        ("drop_transition", lambda l: l["state_machine"]["transitions"].pop()),
        ("alter_guard", lambda l: l["state_machine"]["transitions"][0].__setitem__("guard", "HasCharacter")),
        ("transition_grade_verified", lambda l: l["state_machine"]["transitions"][0].__setitem__("evidence_grade", "verified")),
        ("drop_binding", lambda l: l["ui_bindings"].pop()),
        ("alter_binding_marker", lambda l: l["ui_bindings"][0].__setitem__(
            "marker", 'Flow->NotifyOfflineFrontend(ELXJOfflineFrontendEvent::Fake, TEXT("fake"))')),
        ("binding_grade_verified", lambda l: l["ui_bindings"][0].__setitem__("evidence_grade", "verified")),
        ("source_sha_changed", lambda l: l["sources"][0].__setitem__("sha256", zero)),
        ("plan_sha_changed", lambda l: l["plan"].__setitem__("sha256", zero)),
        ("tests_failed_one", lambda l: l["evidence"]["tests"].__setitem__("total_failed", 1)),
        ("holdout_admitted", lambda l: l["holdouts"][0].__setitem__("runtime_admitted", True)),
    ]


def cmd_self_test():
    if not (ROOT / LEDGER_REL).exists():
        print("ORIGINAL_REPLICA_P3_FRONTEND: FAIL self-test needs ledger (run --assemble first)")
        return 1
    try:
        base = read_json(LEDGER_REL)
    except Exception as exc:  # noqa: BLE001
        print(f"ORIGINAL_REPLICA_P3_FRONTEND: FAIL ledger unreadable: {exc}")
        return 1
    base_issues = audit_ledger(base)
    if base_issues:
        print(f"ORIGINAL_REPLICA_P3_FRONTEND: FAIL self-test base ledger not clean issues={len(base_issues)}")
        for i in base_issues[:30]:
            print("  - " + i)
        return 1
    mutants = _mutants()
    accepted = []
    for name, mutate in mutants:
        led = copy.deepcopy(base)
        try:
            mutate(led)
        except Exception as exc:  # noqa: BLE001
            accepted.append(f"{name}: mutation error {exc}")
            continue
        issues = audit_ledger(led)
        if not issues:
            accepted.append(name)
    total = len(mutants)
    if accepted or total != 20:
        print(f"ORIGINAL_REPLICA_P3_FRONTEND: FAIL self-test accepted={len(accepted)} total={total}")
        for a in accepted:
            print("  - " + a)
        return 1
    line = f"ORIGINAL_REPLICA_P3_FRONTEND: SELF-TEST {total} false promotions rejected"
    write_text(EVIDENCE_DIR + "/self-test.txt", line + "\n")
    print(line)
    return 0


def main(argv):
    if len(argv) != 2 or argv[1] not in ("--assemble", "--check", "--self-test"):
        print("usage: p3_frontend.py --assemble|--check|--self-test")
        return 2
    try:
        if argv[1] == "--assemble":
            return cmd_assemble()
        if argv[1] == "--check":
            return cmd_check()
        return cmd_self_test()
    except Exception as exc:  # noqa: BLE001
        print(f"P3 FRONTEND: FAIL exception {type(exc).__name__}: {exc}")
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
