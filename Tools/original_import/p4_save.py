#!/usr/bin/env python3
"""LXJ-721 (P4-01): offline save/flow ledger + independent check.

Usage:
  py Tools/original_import/p4_save.py --assemble   # rebuild Assets/OriginalClient/manifests/p4-save-ledger.json
  py Tools/original_import/p4_save.py --check      # audit ledger against live sources/tests/B ledger
  py Tools/original_import/p4_save.py --self-test  # base must pass; every mutant must fail

Everything here is an OFFLINE ADAPTATION (offline_adaptation): local UE USaveGame slots under the
project's own Saved/SaveGames plus the legacy account-name text file. It is NOT the original client's
persistence protocol or timing (that stays B10 needs_owner).
"""

import copy
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER_REL = "Assets/OriginalClient/manifests/p4-save-ledger.json"
B_LEDGER_REL = "Docs/recon/b-needs-owner.json"
TESTS_LOG_REL = "Saved/Logs/tests.log"

SAVE_GAME_REL = "Source/LingXuJie/LXJSaveGame.h"
SAVE_H_REL = "Source/LingXuJie/LXJOfflineSave.h"
SAVE_CPP_REL = "Source/LingXuJie/LXJOfflineSave.cpp"
FLOW_REL = "Source/LingXuJie/LXJFlowSubsystem.cpp"
LOGIN_REL = "Source/LingXuJie/LXJLoginWidget.cpp"
TESTS_REL = "Source/LingXuJie/Private/Tests/LXJOfflineSaveTests.cpp"

SOURCE_FILES = [SAVE_GAME_REL, SAVE_H_REL, SAVE_CPP_REL, FLOW_REL, LOGIN_REL, TESTS_REL]

REQUIRED_TESTS = {
    "roster": [
        "LingXuJie.OfflineSave.RosterMigration",
        "LingXuJie.OfflineSave.RosterRoundTripAndBackup",
    ],
    "settings": [
        "LingXuJie.OfflineSave.SettingsMigration",
        "LingXuJie.OfflineSave.SettingsRoundTripAndLegacyMigrate",
    ],
    "migration": [
        "LingXuJie.OfflineSave.RosterMigration",
        "LingXuJie.OfflineSave.SettingsMigration",
    ],
    "corrupt_fallback": ["LingXuJie.OfflineSave.RosterRoundTripAndBackup"],
}
OFFLINE_SAVE_TESTS = REQUIRED_TESTS["roster"] + REQUIRED_TESTS["settings"]

B_IDS = ["B0%d" % i for i in range(1, 10)] + ["B10"]

SOURCE_SPECS = {
    "save_game": (
        SAVE_GAME_REL,
        [
            "class LINGXUJIE_API ULXJSaveGame : public USaveGame",
            "class LINGXUJIE_API ULXJSettingsSaveGame : public USaveGame",
            "static constexpr int32 CurrentVersion = 1;",
            "int32 Version = 0;",
            "int32 SelectedIndex = INDEX_NONE;",
            "FString AccountName;",
            "bool bRememberAccount = false;",
        ],
    ),
    "offline_save_h": (
        SAVE_H_REL,
        [
            "namespace LXJOfflineSave",
            "enum class EStatus : uint8",
            "NotFound,",
            "Migrated,",
            "RecoveredFromBackup,",
            "FutureVersion,",
            "Corrupt,",
            "SaveFailed",
            "EStatus MigrateRoster(ULXJSaveGame& Save);",
            "EStatus MigrateSettings(ULXJSettingsSaveGame& Save);",
            "EStatus LoadRosterFromSlots(",
            "EStatus SaveRosterToSlots(",
            "EStatus LoadSettingsFromSlot(",
            "EStatus SaveSettingsToSlot(",
            "bool ClearSettingsSlot(",
        ],
    ),
    "offline_save_cpp": (
        SAVE_CPP_REL,
        [
            "bool IsReadableSaveBuffer(const TArray<uint8>& Bytes, const UClass* ExpectedClass, const FString& Slot)",
            "EngineSaveGameFileTypeTag = 0x53415647",
            "FMemory::Memcmp(",
            "void BackupMainSlotIfReadable(const FString& Slot, const FString& BackupSlot)",
            "UGameplayStatics::LoadDataFromSlot(Bytes, Slot, LocalSlotUserIndex)",
            "UGameplayStatics::LoadGameFromMemory(Bytes)",
            "UGameplayStatics::SaveGameToSlot(",
            "EStatus MigrateRoster(ULXJSaveGame& Save)",
            "EStatus MigrateSettings(ULXJSettingsSaveGame& Save)",
            "return EStatus::FutureVersion;",
            "EStatus::RecoveredFromBackup",
            "EStatus::Corrupt",
            "RosterSlotName()",
            'TEXT("LXJCharacters")',
            'TEXT("LXJCharactersBackup")',
            'TEXT("LXJOfflineSettings")',
            'TEXT("LXJLoginAccount.txt")',
        ],
    ),
    "flow": (
        FLOW_REL,
        [
            "LXJOfflineSave::LoadRoster(Characters, SelectedCharacterIndex)",
            "LXJOfflineSave::SaveRoster(Characters, SelectedCharacterIndex)",
            "OFFLINE_SAVE: roster load status=",
            "OFFLINE_SAVE: roster save status=ok",
            "OFFLINE_SAVE: roster recovered from backup slot",
            "OFFLINE_SAVE: roster refused: stored version is newer",
        ],
    ),
    "login": (
        LOGIN_REL,
        [
            "LXJOfflineSave::LoadSettings(SavedAccount, bRemember)",
            "LXJOfflineSave::SaveSettings(Account, true)",
            "LXJOfflineSave::ClearSettings()",
            "OFFLINE_SAVE: settings load status=",
            "OFFLINE_SAVE: settings save account status=",
            "OFFLINE_SAVE: settings cleared",
        ],
    ),
    "tests": (
        TESTS_REL,
        ["LingXuJie.OfflineSave." + t for t in ("RosterMigration", "RosterRoundTripAndBackup",
                                                 "SettingsMigration", "SettingsRoundTripAndLegacyMigrate")],
    ),
}

NETWORK_TOKENS = ("http://", "https://", "HttpModule.h", "FHttpModule", "FSocket")
# Network hygiene is scoped to the offline persistence sources themselves. LXJLoginWidget.cpp
# already contained two pre-existing external URL launches for the register/homepage buttons
# (LXJ-561-era UI), which are unrelated to persistence and tracked in the P4 report blind spots.
NETWORK_SCAN_FILES = (SAVE_GAME_REL, SAVE_H_REL, SAVE_CPP_REL, TESTS_REL)

# Every entry is a concrete UI/flow hook into the offline persistence layer: (file, literal marker).
UI_FLOW_REFS = [
    {
        "id": "login.settings_load",
        "flow": "settings",
        "file": LOGIN_REL,
        "must": "LXJOfflineSave::LoadSettings(SavedAccount, bRemember)",
        "min_refs": 2,
        "note": "login dialog restores the remembered account name from ULXJSettingsSaveGame",
    },
    {
        "id": "login.settings_save",
        "flow": "settings",
        "file": LOGIN_REL,
        "must": "LXJOfflineSave::SaveSettings(Account, true)",
        "min_refs": 2,
        "note": "login dialog persists the account name when the remember checkbox is kept",
    },
    {
        "id": "login.settings_clear",
        "flow": "settings",
        "file": LOGIN_REL,
        "must": "LXJOfflineSave::ClearSettings()",
        "min_refs": 2,
        "note": "login dialog clears the remembered account when the checkbox is unchecked",
    },
    {
        "id": "login.settings_load_log",
        "flow": "settings",
        "file": LOGIN_REL,
        "must": "OFFLINE_SAVE: settings load status=",
        "min_refs": 1,
        "note": "settings load status is surfaced in the editor log",
    },
    {
        "id": "login.settings_save_log",
        "flow": "settings",
        "file": LOGIN_REL,
        "must": "OFFLINE_SAVE: settings save account status=",
        "min_refs": 1,
        "note": "settings save failure status is surfaced in the editor log",
    },
    {
        "id": "login.settings_clear_log",
        "flow": "settings",
        "file": LOGIN_REL,
        "must": "OFFLINE_SAVE: settings cleared",
        "min_refs": 1,
        "note": "settings clear is surfaced in the editor log",
    },
    {
        "id": "flow.roster_load",
        "flow": "roster",
        "file": FLOW_REL,
        "must": "LXJOfflineSave::LoadRoster(Characters, SelectedCharacterIndex)",
        "min_refs": 1,
        "note": "flow subsystem loads the roster at startup",
    },
    {
        "id": "flow.roster_save",
        "flow": "roster",
        "file": FLOW_REL,
        "must": "LXJOfflineSave::SaveRoster(Characters, SelectedCharacterIndex)",
        "min_refs": 1,
        "note": "flow subsystem persists the roster on create/select/delete",
    },
    {
        "id": "flow.roster_load_log",
        "flow": "roster",
        "file": FLOW_REL,
        "must": "OFFLINE_SAVE: roster load status=",
        "min_refs": 1,
        "note": "roster load status (incl. migrated/recovered/corrupt) is surfaced",
    },
    {
        "id": "flow.roster_save_log",
        "flow": "roster",
        "file": FLOW_REL,
        "must": "OFFLINE_SAVE: roster save status=ok",
        "min_refs": 1,
        "note": "roster save success is surfaced",
    },
]

CLAIMS = [
    {
        "id": "offline_roster_slots",
        "statement": "离线适配：角色名册与设置保存为项目本地 Saved/SaveGames 下的 USaveGame 槽位（版本 1），主槽损坏时回退备份槽，旧版本迁移。",
        "evidence_grade": "offline_adaptation",
        "original_persistence_claimed": False,
    },
    {
        "id": "offline_login_account_name",
        "statement": "离线适配：登录界面“保存账号”只记忆本地账号名（不存密码/二级密码），由 LXJOfflineSave 的 ULXJSettingsSaveGame 槽位持久化。",
        "evidence_grade": "offline_adaptation",
        "original_persistence_claimed": False,
    },
    {
        "id": "original_save_timing",
        "statement": "原版保存时机、账号协议与世界持久化未观测、未获批（B10 needs_owner），本卡未实现、未声称等同原版。",
        "evidence_grade": "needs_owner",
        "original_persistence_claimed": False,
    },
]

ALLOWED_EVIDENCE_GRADES = ("offline_adaptation", "needs_owner")


def as_dict(value):
    return value if isinstance(value, dict) else {}


def is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def eq(errors, label, got, want):
    if got != want:
        errors.append("%s: expected %r, got %r" % (label, want, got))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def file_record(text):
    raw = text.encode("utf-8")
    return {
        "path": None,
        "text": text,
        "sha256": hashlib.sha256(raw).hexdigest(),
        "byte_size": len(raw),
    }


def compute_live():
    live = {"sources": {}, "tests": None, "tests_error": None, "b": None}
    for rel in SOURCE_FILES:
        path = ROOT / rel
        if not path.is_file():
            live["sources"][rel] = None
            continue
        raw = path.read_bytes()
        live["sources"][rel] = {
            "path": rel,
            "text": raw.decode("utf-8", "replace"),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "byte_size": len(raw),
            "mtime": path.stat().st_mtime,
        }
    log_path = ROOT / TESTS_LOG_REL
    if log_path.is_file():
        raw = log_path.read_bytes()
        text = raw.decode("utf-8", "replace")
        parsed = parse_tests_log(text)
        parsed.update({
            "log": TESTS_LOG_REL,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "byte_size": len(raw),
            "mtime": log_path.stat().st_mtime,
        })
        live["tests"] = parsed
    else:
        live["tests_error"] = "missing %s" % TESTS_LOG_REL
    b_path = ROOT / B_LEDGER_REL
    if b_path.is_file():
        try:
            live["b"] = read_json(b_path)
        except Exception as exc:  # noqa: BLE001
            live["b"] = None
            live["b_error"] = "parse error: %s" % exc
    return live


def parse_tests_log(text):
    results = {}
    completed = 0
    failed = 0
    for line in text.splitlines():
        m = re.search(
            r"Test Completed\. Result=\{([A-Za-z]+)\} Name=\{[^}]*\} Path=\{([^}]+)\}",
            line,
        )
        if m:
            completed += 1
            results[m.group(2)] = m.group(1)
            if m.group(1) in ("Fail", "Error"):
                failed += 1
    return {
        "completed": completed,
        "failed": failed,
        "results": results,
        "queue_empty": "Automation Test Queue Empty" in text,
        "performed": _performed_count(text),
    }


def _performed_count(text):
    m = re.search(r"Automation Test Queue Empty (\d+) tests performed", text)
    return int(m.group(1)) if m else None


def _test_successes(results, names):
    return [n for n in names if results.get(n) == "Success"]


def _count_claims(errors, claims, facts):
    if not isinstance(claims, list):
        errors.append("claims: missing or not a list")
        return
    ids = []
    has_original_needs_owner = False
    for i, item in enumerate(claims):
        d = as_dict(item)
        cid = d.get("id")
        if not isinstance(cid, str) or not cid:
            errors.append("claims[%d]: missing id" % i)
            continue
        ids.append(cid)
        if cid == "original_save_timing" and d.get("evidence_grade") == "needs_owner":
            has_original_needs_owner = True
        if not isinstance(d.get("statement"), str) or not d.get("statement").strip():
            errors.append("claims[%s]: statement missing" % cid)
        if d.get("evidence_grade") not in ALLOWED_EVIDENCE_GRADES:
            errors.append(
                "claims[%s]: evidence_grade must be offline_adaptation|needs_owner, got %r"
                % (cid, d.get("evidence_grade"))
            )
        if d.get("original_persistence_claimed") is not False:
            errors.append(
                "claims[%s]: original_persistence_claimed must be false, got %r"
                % (cid, d.get("original_persistence_claimed"))
            )
            facts["unapproved_original_persistence_claims"] += 1
    if not has_original_needs_owner:
        errors.append("claims: original_save_timing with evidence_grade=needs_owner missing")


def audit_ledger(ledger, live):
    errors = []
    facts = {
        "offline_save": 0,
        "roster": 0,
        "settings": 0,
        "ui_flow_refs": 0,
        "version_migration": 0,
        "corrupt_fallback": 0,
        "b_needs_owner": 0,
        "unapproved_original_persistence_claims": 0,
        "offline_save_tests": 0,
        "tests_total": 0,
        "tests_failed": 0,
        "network_refs": 0,
    }
    if not isinstance(ledger, dict) or not ledger:
        return facts, ["ledger: missing or not an object"]

    # ---- 1. header / policy flags ----
    eq(errors, "schema_version", ledger.get("schema_version"), 1)
    eq(errors, "phase", ledger.get("phase"), "P4")
    eq(errors, "card", ledger.get("card"), "LXJ-721")
    eq(errors, "scope", ledger.get("scope"), "p4_offline_save_flow")
    eq(errors, "verdict", ledger.get("verdict"), "pass")
    eq(errors, "evidence_grade", ledger.get("evidence_grade"), "offline_adaptation")
    eq(errors, "original_client_executed", ledger.get("original_client_executed"), False)
    eq(errors, "original_persistence_claimed", ledger.get("original_persistence_claimed"), False)
    eq(errors, "network_enabled", ledger.get("network_enabled"), False)
    note = ledger.get("adaptation_note")
    if not isinstance(note, str) or "离线适配" not in note:
        errors.append("adaptation_note: must be a string containing 离线适配")

    # ---- 2. source hash binding ----
    recs = ledger.get("sources")
    if not isinstance(recs, list):
        errors.append("sources: missing or not a list")
        recs = []
    by_path = {}
    for i, item in enumerate(recs):
        d = as_dict(item)
        path = d.get("path")
        if not isinstance(path, str) or not path:
            errors.append("sources[%d]: missing path" % i)
            continue
        if path in by_path:
            errors.append("sources[%d]: duplicate path %s" % (i, path))
        by_path[path] = d
    eq(errors, "sources count", len(by_path), len(SOURCE_FILES))
    texts = {}
    for rel in SOURCE_FILES:
        rec = live["sources"].get(rel)
        if rec is None:
            errors.append("source[%s]: file missing on disk" % rel)
            continue
        texts[rel] = rec["text"]
        entry = by_path.get(rel)
        if entry is None:
            errors.append("sources: missing entry for %s" % rel)
            continue
        eq(errors, "sources[%s].sha256" % rel, entry.get("sha256"), rec["sha256"])
        eq(errors, "sources[%s].byte_size" % rel, entry.get("byte_size"), rec["byte_size"])

    # ---- 3. source proofs ----
    proof = {}
    for key, (rel, musts) in SOURCE_SPECS.items():
        text = texts.get(rel)
        ok = text is not None
        if text is None:
            errors.append("proof[%s]: source missing: %s" % (key, rel))
        else:
            for must in musts:
                if must not in text:
                    errors.append("proof[%s]: %s is missing required marker: %s" % (key, rel, must))
                    ok = False
        proof[key] = ok

    # network / original path hygiene in the scanned sources
    net = 0
    for rel in NETWORK_SCAN_FILES:
        text = texts.get(rel, "")
        for token in NETWORK_TOKENS:
            net += text.count(token)
    facts["network_refs"] = net
    if net != 0:
        errors.append("network_refs: scanned sources contain %d network token(s), expected 0" % net)
    for rel, text in texts.items():
        for bad in ("moxiang-study", "Program Files", "127.0.0.1"):
            if bad in text:
                errors.append("source[%s]: unexpected external path/endpoint token: %s" % (rel, bad))

    # ---- 4. tests evidence (live Saved/Logs/tests.log) ----
    tests = live.get("tests")
    results = {}
    if tests is None:
        errors.append("tests: %s" % (live.get("tests_error") or "missing parsed tests log"))
    else:
        results = as_dict(tests.get("results"))
        total = tests.get("completed")
        failed = tests.get("failed")
        if not is_int(total) or total <= 0:
            errors.append("tests: completed count invalid: %r" % (total,))
            total = 0
        if not is_int(failed):
            errors.append("tests: failed count invalid: %r" % (failed,))
            failed = 0
        if not tests.get("queue_empty"):
            errors.append("tests: log does not contain the Automation Test Queue Empty exit marker")
        if failed != 0:
            errors.append("tests: failed=%d (expected 0)" % failed)
        if total < 185:
            errors.append("tests: completed=%d (expected >= 185)" % total)
        if tests.get("performed") is not None and tests.get("performed") != total:
            errors.append(
                "tests: performed=%r vs completed=%d" % (tests.get("performed"), total)
            )
        latest_src = max(
            (r.get("mtime", 0) for r in live["sources"].values() if r is not None),
            default=0,
        )
        if tests.get("mtime", 0) < latest_src:
            errors.append(
                "tests: tests.log is older than the scanned source files (rerun bash Tools/run_tests.sh)"
            )
        facts["tests_total"] = total
        facts["tests_failed"] = failed
        missing_req = [n for n in OFFLINE_SAVE_TESTS if n not in results]
        for name in missing_req:
            errors.append("tests: required offline save test missing from log: %s" % name)
        for group, names in REQUIRED_TESTS.items():
            ok_list = _test_successes(results, names)
            if len(ok_list) != len(names):
                errors.append(
                    "tests[%s]: expected all Success for %s, got %s"
                    % (group, names, {n: results.get(n) for n in names})
                )
        success_offline = _test_successes(results, OFFLINE_SAVE_TESTS)
        facts["offline_save_tests"] = len(success_offline)
        ledger_tests = as_dict(ledger.get("tests"))
        eq(errors, "tests.log", ledger_tests.get("log"), TESTS_LOG_REL)
        eq(errors, "tests.total", ledger_tests.get("total"), total)
        eq(errors, "tests.failed", ledger_tests.get("failed"), failed)
        eq(errors, "tests.offline_save_tests", ledger_tests.get("offline_save_tests"), len(success_offline))
        eq(errors, "tests.results", ledger_tests.get("results"), results)
        eq(errors, "tests_total", ledger.get("tests_total"), total)
        eq(errors, "tests_failed", ledger.get("tests_failed"), failed)
        eq(errors, "offline_save_tests", ledger.get("offline_save_tests"), len(success_offline))

    # ---- 5. B ledger (needs_owner must not be weakened) ----
    bno = as_dict(live.get("b"))
    if not bno:
        errors.append("b_needs_owner: ledger missing or unparseable")
    else:
        eq(errors, "b_needs_owner.status", bno.get("status"), "needs_owner")
        eq(errors, "b_needs_owner.runtime_permitted", bno.get("runtime_permitted"), False)
        eq(errors, "b_needs_owner.owner_approval_required", bno.get("owner_approval_required"), True)
        eq(errors, "b_needs_owner.observed_runtime_evidence", bno.get("observed_runtime_evidence"), [])
        entries = bno.get("entries")
        if not isinstance(entries, list):
            errors.append("b_needs_owner.entries: missing or not a list")
            entries = []
        ids = []
        needs_owner = 0
        for i, item in enumerate(entries):
            d = as_dict(item)
            bid = d.get("id")
            if not isinstance(bid, str) or not bid:
                errors.append("b_needs_owner.entries[%d]: missing id" % i)
                continue
            ids.append(bid)
            if d.get("status") != "needs_owner":
                errors.append("b_needs_owner[%s]: status must stay needs_owner, got %r" % (bid, d.get("status")))
            if d.get("runtime_admitted") is not False:
                errors.append("b_needs_owner[%s]: runtime_admitted must stay false" % bid)
                if d.get("runtime_admitted") is True:
                    facts["unapproved_original_persistence_claims"] += 1
            if d.get("runtime_observation_recorded") is not False:
                errors.append("b_needs_owner[%s]: runtime_observation_recorded must stay false" % bid)
            if d.get("owner_decision") not in (None, "pending"):
                errors.append("b_needs_owner[%s]: owner_decision must stay pending" % bid)
            if d.get("status") == "needs_owner" and d.get("runtime_admitted") is False:
                needs_owner += 1
        eq(errors, "b_needs_owner.entries ids", sorted(ids), sorted(B_IDS))
        eq(errors, "b_needs_owner.entries count", len(entries), 10)
        facts["b_needs_owner"] = needs_owner
        eq(errors, "b_needs_owner", ledger.get("b_needs_owner"), needs_owner)

    # ---- 6. derived capabilities ----
    if proof.get("save_game") and proof.get("offline_save_h") and proof.get("offline_save_cpp") and net == 0:
        facts["offline_save"] = 1
    roster_test_ok = len(_test_successes(results, REQUIRED_TESTS["roster"])) == len(REQUIRED_TESTS["roster"])
    settings_test_ok = len(_test_successes(results, REQUIRED_TESTS["settings"])) == len(REQUIRED_TESTS["settings"])
    migration_test_ok = len(_test_successes(results, REQUIRED_TESTS["migration"])) == len(REQUIRED_TESTS["migration"])
    corrupt_test_ok = len(_test_successes(results, REQUIRED_TESTS["corrupt_fallback"])) == len(
        REQUIRED_TESTS["corrupt_fallback"]
    )
    if facts["offline_save"] and proof.get("flow") and roster_test_ok:
        facts["roster"] = 1
    if facts["offline_save"] and proof.get("login") and settings_test_ok:
        facts["settings"] = 1
    if (
        facts["offline_save"]
        and proof.get("offline_save_h")
        and proof.get("offline_save_cpp")
        and migration_test_ok
    ):
        facts["version_migration"] = 1
    if facts["offline_save"] and proof.get("offline_save_cpp") and corrupt_test_ok:
        facts["corrupt_fallback"] = 1

    for key in ("offline_save", "roster", "settings", "version_migration", "corrupt_fallback"):
        eq(errors, key, ledger.get(key), facts[key])
    eq(errors, "network_refs", ledger.get("network_refs"), net)

    # ---- 7. UI flow references ----
    refs = ledger.get("ui_flow_refs_list")
    if not isinstance(refs, list):
        errors.append("ui_flow_refs_list: missing or not a list")
        refs = []
    verified = 0
    ref_ids = []
    for i, item in enumerate(refs):
        d = as_dict(item)
        rid = d.get("id")
        if not isinstance(rid, str) or not rid:
            errors.append("ui_flow_refs_list[%d]: missing id" % i)
            continue
        ref_ids.append(rid)
        ok = True
        if d.get("evidence_grade") != "offline_adaptation":
            errors.append("ui_flow_refs_list[%s]: evidence_grade must be offline_adaptation" % rid)
            ok = False
        if d.get("original_persistence_claimed") is not False:
            errors.append("ui_flow_refs_list[%s]: original_persistence_claimed must be false" % rid)
            facts["unapproved_original_persistence_claims"] += 1
            ok = False
        if d.get("flow") not in ("roster", "settings"):
            errors.append("ui_flow_refs_list[%s]: flow must be roster|settings" % rid)
            ok = False
        if not isinstance(d.get("note"), str) or not d.get("note").strip():
            errors.append("ui_flow_refs_list[%s]: note missing" % rid)
            ok = False
        rel = d.get("file")
        must = d.get("must")
        min_refs = d.get("min_refs")
        if not isinstance(rel, str) or rel not in live["sources"]:
            errors.append("ui_flow_refs_list[%s]: file not in scanned sources: %r" % (rid, rel))
            ok = False
        if not isinstance(must, str) or not must:
            errors.append("ui_flow_refs_list[%s]: must marker missing" % rid)
            ok = False
        if not is_int(min_refs) or min_refs < 1:
            errors.append("ui_flow_refs_list[%s]: min_refs must be a positive int" % rid)
            ok = False
        if ok:
            rec = live["sources"].get(rel)
            text = rec["text"] if rec else ""
            count = text.count(must)
            if count < min_refs:
                errors.append(
                    "ui_flow_refs_list[%s]: %s contains %d occurrence(s) of %r (min %d)"
                    % (rid, rel, count, must, min_refs)
                )
                ok = False
        if ok:
            verified += 1
    if len(set(ref_ids)) != len(ref_ids):
        errors.append("ui_flow_refs_list: duplicate ids")
    facts["ui_flow_refs"] = verified
    eq(errors, "ui_flow_refs", ledger.get("ui_flow_refs"), verified)
    if verified < 8:
        errors.append("ui_flow_refs: expected at least 8 verified flow refs, got %d" % verified)

    # ---- 8. persistence claims ----
    _count_claims(errors, ledger.get("claims"), facts)
    eq(errors, "unapproved_original_persistence_claims",
       ledger.get("unapproved_original_persistence_claims"),
       facts["unapproved_original_persistence_claims"])
    if facts["unapproved_original_persistence_claims"] != 0:
        errors.append(
            "unapproved_original_persistence_claims must be 0, got %d"
            % facts["unapproved_original_persistence_claims"]
        )

    # ---- 9. strict completeness ----
    for key in ("offline_save", "roster", "settings", "version_migration", "corrupt_fallback"):
        if facts[key] != 1:
            errors.append("strict: %s must be 1, got %d" % (key, facts[key]))
    if facts["ui_flow_refs"] < 8:
        errors.append("strict: ui_flow_refs must be >= 8, got %d" % facts["ui_flow_refs"])
    if facts["b_needs_owner"] != 10:
        errors.append("strict: b_needs_owner must be 10, got %d" % facts["b_needs_owner"])
    if facts["tests_failed"] != 0:
        errors.append("strict: tests_failed must be 0, got %d" % facts["tests_failed"])
    if facts["offline_save_tests"] < 4:
        errors.append("strict: offline_save_tests must be >= 4, got %d" % facts["offline_save_tests"])
    if facts["network_refs"] != 0:
        errors.append("strict: network_refs must be 0, got %d" % facts["network_refs"])
    return facts, errors


def pass_line(facts):
    return (
        "ORIGINAL_REPLICA_P4_SAVE: PASS offline_save=%d roster=%d settings=%d ui_flow_refs=%d "
        "version_migration=%d corrupt_fallback=%d b_needs_owner=%d "
        "unapproved_original_persistence_claims=%d offline_save_tests=%d tests_total=%d "
        "tests_failed=%d network_refs=%d"
        % (
            facts["offline_save"], facts["roster"], facts["settings"], facts["ui_flow_refs"],
            facts["version_migration"], facts["corrupt_fallback"], facts["b_needs_owner"],
            facts["unapproved_original_persistence_claims"], facts["offline_save_tests"],
            facts["tests_total"], facts["tests_failed"], facts["network_refs"],
        )
    )


def _refs_for_ledger():
    return [
        {
            "id": r["id"],
            "flow": r["flow"],
            "file": r["file"],
            "must": r["must"],
            "min_refs": r["min_refs"],
            "note": r["note"],
            "evidence_grade": "offline_adaptation",
            "original_persistence_claimed": False,
        }
        for r in UI_FLOW_REFS
    ]


def build_ledger(live):
    tests = as_dict(live.get("tests"))
    results = as_dict(tests.get("results"))
    success_offline = _test_successes(results, OFFLINE_SAVE_TESTS)
    ledger = {
        "schema_version": 1,
        "ledger_id": "LXJ-721-p4-offline-save-ledger",
        "phase": "P4",
        "card": "LXJ-721",
        "scope": "p4_offline_save_flow",
        "verdict": "pass",
        "evidence_grade": "offline_adaptation",
        "original_client_executed": False,
        "original_persistence_claimed": False,
        "network_enabled": False,
        "adaptation_note": (
            "离线适配（offline_adaptation）：使用工程本地 Saved/SaveGames 的官方 USaveGame 槽位与 "
            "LXJLoginAccount.txt 一次性迁移；不联网、不运行原客户端、不回写原版源。"
            "原版保存时机/账号协议/世界持久化未观测未获批（B10 needs_owner）。"
        ),
        "sources": [
            {
                "path": rel,
                "sha256": live["sources"][rel]["sha256"],
                "byte_size": live["sources"][rel]["byte_size"],
            }
            for rel in SOURCE_FILES
            if live["sources"].get(rel) is not None
        ],
        "schema": {
            "roster": {
                "save_class": "ULXJSaveGame",
                "base_class": "USaveGame",
                "current_version": 1,
                "legacy_default_version": 0,
                "fields": ["Version", "Characters", "SelectedIndex"],
            },
            "settings": {
                "save_class": "ULXJSettingsSaveGame",
                "base_class": "USaveGame",
                "current_version": 1,
                "legacy_default_version": 0,
                "fields": ["Version", "AccountName", "bRememberAccount"],
            },
        },
        "slots": {
            "roster": "LXJCharacters",
            "roster_backup": "LXJCharactersBackup",
            "settings": "LXJOfflineSettings",
            "legacy_account_file": "LXJLoginAccount.txt",
        },
        "statuses": ["NotFound", "Ok", "Migrated", "RecoveredFromBackup",
                     "FutureVersion", "Corrupt", "SaveFailed"],
        "offline_save": 0,
        "roster": 0,
        "settings": 0,
        "ui_flow_refs": 0,
        "ui_flow_refs_list": _refs_for_ledger(),
        "version_migration": 0,
        "corrupt_fallback": 0,
        "offline_save_tests": len(success_offline),
        "tests_total": tests.get("completed", 0),
        "tests_failed": tests.get("failed", 0),
        "network_refs": 0,
        "b_needs_owner": 0,
        "unapproved_original_persistence_claims": 0,
        "tests": {
            "log": TESTS_LOG_REL,
            "total": tests.get("completed", 0),
            "failed": tests.get("failed", 0),
            "offline_save_tests": len(success_offline),
            "results": results,
        },
        "claims": copy.deepcopy(CLAIMS),
    }
    facts, errs = audit_ledger(ledger, live)
    for key in ("offline_save", "roster", "settings", "version_migration", "corrupt_fallback",
                "network_refs", "b_needs_owner", "unapproved_original_persistence_claims",
                "offline_save_tests", "tests_total", "tests_failed"):
        ledger[key] = facts[key]
    ledger["ui_flow_refs"] = facts["ui_flow_refs"]
    ledger["tests"]["offline_save_tests"] = facts["offline_save_tests"]
    facts2, errs2 = audit_ledger(ledger, live)
    if errs2:
        raise SystemExit("assemble: ledger is not clean after fill:\n  - " + "\n  - ".join(errs2))
    return ledger


def cmd_assemble():
    live = compute_live()
    ledger = build_ledger(live)
    out = ROOT / LEDGER_REL
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    facts, errs = audit_ledger(ledger, live)
    print(pass_line(facts))
    print("wrote %s (%d bytes)" % (LEDGER_REL, out.stat().st_size))
    return 0 if not errs else 1


def load_ledger():
    path = ROOT / LEDGER_REL
    if not path.is_file():
        return None, "ledger missing: %s" % LEDGER_REL
    try:
        return read_json(path), None
    except Exception as exc:  # noqa: BLE001
        return None, "ledger parse error: %s" % exc


def cmd_check():
    live = compute_live()
    ledger, err = load_ledger()
    if err is not None:
        print("ORIGINAL_REPLICA_P4_SAVE: FAIL (1 issues)")
        print("  - " + err)
        return 1
    facts, errors = audit_ledger(ledger, live)
    if errors:
        print("ORIGINAL_REPLICA_P4_SAVE: FAIL (%d issues)" % len(errors))
        for item in errors[:60]:
            print("  - " + item)
        return 1
    print(pass_line(facts))
    return 0


def _resync(live, ledger, rel):
    """Simulate an attacker who edits a source AND rewrites its ledger hash, so proof checks must catch it."""
    rec = live["sources"][rel]
    raw = rec["text"].encode("utf-8")
    rec["sha256"] = hashlib.sha256(raw).hexdigest()
    rec["byte_size"] = len(raw)
    for entry in ledger["sources"]:
        if entry.get("path") == rel:
            entry["sha256"] = rec["sha256"]
            entry["byte_size"] = rec["byte_size"]


def _mutants():
    muts = []

    def add(name, fn):
        muts.append((name, fn))

    add("verdict=fail", lambda l, v: l.__setitem__("verdict", "fail"))
    add("original_client_executed=true", lambda l, v: l.__setitem__("original_client_executed", True))
    add("original_persistence_claimed=true", lambda l, v: l.__setitem__("original_persistence_claimed", True))
    add("network_enabled=true", lambda l, v: l.__setitem__("network_enabled", True))
    add("adaptation_note cleared", lambda l, v: l.__setitem__("adaptation_note", "original parity"))
    add("source sha tampered", lambda l, v: l["sources"][2].__setitem__("sha256", "0" * 64))
    add("source byte_size tampered", lambda l, v: l["sources"][1].__setitem__("byte_size", 1))
    add("evidence_grade=original_runtime", lambda l, v: l.__setitem__("evidence_grade", "original_runtime"))
    add("offline_save flag 0", lambda l, v: l.__setitem__("offline_save", 0))
    add("roster flag 0", lambda l, v: l.__setitem__("roster", 0))
    add("settings flag 0", lambda l, v: l.__setitem__("settings", 0))
    add("version_migration flag 0", lambda l, v: l.__setitem__("version_migration", 0))
    add("corrupt_fallback flag 0", lambda l, v: l.__setitem__("corrupt_fallback", 0))
    add("ui_flow_refs count inflated", lambda l, v: l.__setitem__("ui_flow_refs", 99))
    add("ui_flow_refs count deflated", lambda l, v: l.__setitem__("ui_flow_refs", 7))
    add("ui_flow_ref evidence_grade", lambda l, v: l["ui_flow_refs_list"][0].__setitem__(
        "evidence_grade", "original_runtime"))
    add("ui_flow_ref original_persistence_claimed", lambda l, v: l["ui_flow_refs_list"][0].__setitem__(
        "original_persistence_claimed", True))
    add("ui_flow_ref marker removed from ledger", lambda l, v: l["ui_flow_refs_list"][3].__setitem__(
        "must", "NONEXISTENT_MARKER"))
    add("ui_flow_ref entry dropped", lambda l, v: l["ui_flow_refs_list"].pop())
    add("tests_failed=1", lambda l, v: l.__setitem__("tests_failed", 1))
    add("tests_total lowered", lambda l, v: l.__setitem__("tests_total", 184))
    add("offline_save_tests lowered", lambda l, v: l.__setitem__("offline_save_tests", 3))
    add("tests.results altered", lambda l, v: l["tests"]["results"].__setitem__(
        "LingXuJie.OfflineSave.RosterMigration", "Fail"))
    add("network_refs=1", lambda l, v: l.__setitem__("network_refs", 1))
    add("b_needs_owner=9", lambda l, v: l.__setitem__("b_needs_owner", 9))
    add("unapproved=1", lambda l, v: l.__setitem__("unapproved_original_persistence_claims", 1))
    add("claim original_persistence_claimed", lambda l, v: l["claims"][0].__setitem__(
        "original_persistence_claimed", True))
    add("claim evidence_grade upgraded", lambda l, v: l["claims"][2].__setitem__(
        "evidence_grade", "offline_adaptation"))
    add("claim removed", lambda l, v: l["claims"].pop(2))
    add("b entry runtime_admitted", lambda l, v: v["b"]["entries"][9].__setitem__("runtime_admitted", True))
    add("b entry status approved", lambda l, v: v["b"]["entries"][0].__setitem__("status", "approved"))

    def edit_source(rel, old, new):
        def fn(l, v):
            rec = v["sources"][rel]
            rec["text"] = rec["text"].replace(old, new)
            _resync(v, l, rel)
        return fn

    add("LXJSaveGame.h base class changed", edit_source(
        SAVE_GAME_REL, "public USaveGame", "public UObject"))
    add("LXJOfflineSave.cpp guard removed", edit_source(
        SAVE_CPP_REL, "IsReadableSaveBuffer", "NotTheGuard"))
    add("LXJOfflineSave.cpp LoadGameFromMemory removed", edit_source(
        SAVE_CPP_REL, "UGameplayStatics::LoadGameFromMemory(Bytes)", "NotTheLoader(Bytes)"))
    add("LXJOfflineSave.cpp SaveGameToSlot removed", edit_source(
        SAVE_CPP_REL, "UGameplayStatics::SaveGameToSlot(", "NotTheSaver("))
    add("LXJFlowSubsystem.cpp roster load hook removed", edit_source(
        FLOW_REL, "LXJOfflineSave::LoadRoster(Characters, SelectedCharacterIndex)", "LoadRosterRemoved()"))
    add("LXJFlowSubsystem.cpp roster save hook removed", edit_source(
        FLOW_REL, "LXJOfflineSave::SaveRoster(Characters, SelectedCharacterIndex)", "SaveRosterRemoved()"))
    add("LXJLoginWidget.cpp settings save hook removed", edit_source(
        LOGIN_REL, "LXJOfflineSave::SaveSettings(Account, true)", "SaveSettingsRemoved()"))
    add("LXJLoginWidget.cpp settings clear hook removed", edit_source(
        LOGIN_REL, "LXJOfflineSave::ClearSettings()", "ClearSettingsRemoved()"))
    add("LXJOfflineSave.cpp network token injected", edit_source(
        SAVE_CPP_REL, "namespace LXJOfflineSave", "// https://example.invalid\nnamespace LXJOfflineSave"))

    def mutate_tests(fn):
        def wrap(l, v):
            fn(v["tests"])
        return wrap

    add("tests live result Fail", mutate_tests(lambda t: t["results"].__setitem__(
        "LingXuJie.OfflineSave.RosterRoundTripAndBackup", "Fail")))
    add("tests live failed>0", mutate_tests(lambda t: t.__setitem__("failed", 1)))
    add("tests live total<185", mutate_tests(lambda t: t.__setitem__("completed", 184)))
    add("tests live queue marker gone", mutate_tests(lambda t: t.__setitem__("queue_empty", False)))
    add("tests live log stale", mutate_tests(lambda t: t.__setitem__("mtime", 1)))
    return muts


def cmd_self_test():
    live = compute_live()
    ledger, err = load_ledger()
    if err is not None:
        print("SELF-TEST: FAIL - " + err)
        return 1
    facts, base_errors = audit_ledger(ledger, live)
    if base_errors:
        print("SELF-TEST: FAIL - base ledger is not clean:")
        for item in base_errors[:20]:
            print("  - " + item)
        return 1
    muts = _mutants()
    failed = []
    for name, fn in muts:
        l2 = copy.deepcopy(ledger)
        v2 = copy.deepcopy(live)
        try:
            fn(l2, v2)
        except Exception as exc:  # noqa: BLE001
            failed.append("%s: mutation raised %s: %s" % (name, type(exc).__name__, exc))
            continue
        _, errs = audit_ledger(l2, v2)
        if not errs:
            failed.append("%s: mutant was accepted" % name)
    total = len(muts)
    if failed:
        print("SELF-TEST: FAIL (%d/%d mutants accepted or broken)" % (len(failed), total))
        for item in failed:
            print("  - " + item)
        return 1
    print("SELF-TEST: PASS (%d/%d mutants rejected; base accepted)" % (total, total))
    return 0


def main(argv):
    if len(argv) != 2 or argv[1] not in ("--assemble", "--check", "--self-test"):
        print("usage: p4_save.py --assemble|--check|--self-test")
        return 2
    if argv[1] == "--assemble":
        return cmd_assemble()
    if argv[1] == "--check":
        return cmd_check()
    return cmd_self_test()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
