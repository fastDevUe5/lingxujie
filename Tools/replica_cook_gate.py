"""LXJ-458 cook-coverage gate: would a default cook/package include the replica asset trees?

Run inside the editor:

    bash Tools/uepy.sh Tools/replica_cook_gate.py

Why this exists: after LXJ-454/455/457 we can load and play the replica assets, but nobody has
answered whether a Windows package would *contain* them. The engine answers that question with two
inputs:

  1. the cook entry set - maps/content being cooked plus UProjectPackagingSettings::DirectoriesToAlwaysCook
     (Engine/Source/Developer/DeveloperToolSettings/Classes/Settings/ProjectPackagingSettings.h:568,
     bCookAll at :465), extended by UAssetManager::ModifyCook with the primary-asset scan paths
     (engine default BaseGame.ini:254-255 marks both scan types editor-only, so they pull nothing);
  2. the reference closure - IAssetRegistry::GetDependencies walking hard/soft references.

So: if no non-replica package references a replica package and no always-cook/bCookAll rule covers
/Game/Replica, a default cook cannot include them. This tool measures exactly that. It is read-only:
it does not cook, package, or change settings.

Expected output (current project):

  REPLICA_ASSETS: 7602   GAME_ASSETS: 12967   NON_REPLICA: 5365
  REPLICA_REFERENCERS: 0   REPLICA_EDGES: 0   DEPENDENCY_READ_FAILURES: 0
  COOK_ALL: False
  ALWAYS_COOK: /Game/Materials
  NEVER_COOK: (none)
  SCAN_RULE: Map | /Game/Maps | editor_only=True
  SCAN_RULE: PrimaryAssetLabel | /Game | editor_only=True
  COOK_INCLUSION: EXCLUDED
  COOK_GATE: PASS

COOK_GATE: PASS means the evidence is complete, not that exclusion is desirable.
"""

import os
import sys

import unreal

_TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
# The editor keeps sys.modules across run_python calls; force fresh helper imports (gotcha #155).
sys.modules.pop("replica_texture_png", None)
sys.modules.pop("replica_wav_import", None)
import replica_texture_png as T  # noqa: E402
import replica_wav_import as W  # noqa: E402

REPLICA_ROOT = "/Game/Replica"
MAX_LISTED = 5


def log(message):
    print(message, flush=True)


def ledger_paths():
    rows = T.read_jsonl(T.ASSETS) + W.read_jsonl(W.ASSETS)
    return [row["object_path"] for row in rows]


def settings_cdo(class_path):
    cls = unreal.load_class(None, class_path)
    return unreal.get_default_object(cls) if cls else None


def directory_list(cdo, name):
    try:
        value = cdo.get_editor_property(name)
    except Exception:  # noqa: BLE001
        return []
    paths = []
    for item in value:
        paths.append(str(getattr(item, "path", item)))
    return paths


def scan_rules(cdo):
    rules = []
    try:
        value = cdo.get_editor_property("PrimaryAssetTypesToScan")
    except Exception:  # noqa: BLE001
        return rules
    for rule in value:
        rules.append((str(rule.get_editor_property("PrimaryAssetType")),
                      [str(getattr(d, "path", d)) for d in rule.get_editor_property("Directories")],
                      bool(rule.get_editor_property("bIsEditorOnly"))))
    return rules


def covers(directory, asset_path):
    if not directory:
        return False
    if directory == "/Game":
        return asset_path.startswith("/Game/")
    return asset_path == directory or asset_path.startswith(directory.rstrip("/") + "/")


def is_replica(package):
    return package.startswith(REPLICA_ROOT + "/")


def self_test():
    """Prove the inclusion predicate is not hardcoded to False before trusting EXCLUDED."""
    cover_cases = [
        ("/Game", "/Game/Replica/x", True),
        ("/Game/Replica", "/Game/Replica/x", True),
        ("/Game/Replica/Textures", "/Game/Replica/Textures/x", True),
        ("/Game/Materials", "/Game/Replica/x", False),
        ("/Game/Replica/Textures", "/Game/Replica/Audio/x", False),
        ("/Game/Material", "/Game/Materials/x", False),
    ]
    failures = [case for case in cover_cases
                if covers(case[0], case[1]) != case[2]]
    replica_cases = [("/Game/Replica/Textures/x", True), ("/Game/ReplicaX/y", False),
                     ("/Game/Materials/x", False)]
    failures += [case for case in replica_cases if is_replica(case[0]) != case[1]]
    log("SELFTEST: %s (%d predicate cases, %d failures)"
        % ("PASS" if not failures else "FAIL", len(cover_cases) + len(replica_cases), len(failures)))
    for case in failures:
        log("  SELFTEST_FAIL: %r" % (case,))
    return not failures


def main():
    tested = self_test()
    ledgers = ledger_paths()
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    assets = registry.get_assets_by_path("/Game", recursive=True)
    game_packages = []
    seen = set()
    for entry in assets:
        package = str(entry.package_name)
        if package.lower() in seen:
            continue
        seen.add(package.lower())
        game_packages.append(package)
    replica = [package for package in game_packages if is_replica(package)]
    non_replica = [package for package in game_packages if not is_replica(package)]
    log("REPLICA_ASSETS: %d   REPLICA_IN_REGISTRY: %d   GAME_ASSETS: %d   NON_REPLICA: %d"
        % (len(ledgers), len(replica), len(game_packages), len(non_replica)))

    options = unreal.AssetRegistryDependencyOptions()
    referencers = {}
    edges = 0
    read_failures = 0
    for package in non_replica:
        try:
            dependencies = registry.get_dependencies(package, options)
        except Exception:  # noqa: BLE001
            read_failures += 1
            continue
        for dependency in dependencies:
            text = str(dependency)
            if is_replica(text):
                edges += 1
                referencers.setdefault(package, []).append(text)
    log("REPLICA_REFERENCERS: %d   REPLICA_EDGES: %d   DEPENDENCY_READ_FAILURES: %d"
        % (len(referencers), edges, read_failures))
    for package, deps in list(referencers.items())[:MAX_LISTED]:
        log("  REFERENCER: %s -> %s" % (package, deps[0]))

    packaging = settings_cdo("/Script/DeveloperToolSettings.ProjectPackagingSettings")
    cook_all = False
    always = []
    never = []
    if packaging:
        try:
            cook_all = bool(packaging.get_editor_property("bCookAll"))
        except Exception:  # noqa: BLE001
            cook_all = False
        always = directory_list(packaging, "DirectoriesToAlwaysCook")
        never = directory_list(packaging, "DirectoriesToNeverCook")
    log("COOK_ALL: %s" % cook_all)
    log("ALWAYS_COOK: %s" % (", ".join(always) if always else "(none)"))
    log("NEVER_COOK: %s" % (", ".join(never) if never else "(none)"))

    manager = settings_cdo("/Script/Engine.AssetManagerSettings")
    rules = scan_rules(manager) if manager else []
    scan_covers = False
    for name, directories, editor_only in rules:
        log("SCAN_RULE: %s | %s | editor_only=%s"
            % (name, ", ".join(directories), editor_only))
        if not editor_only and any(covers(directory, REPLICA_ROOT + "/x") for directory in directories):
            scan_covers = True

    included_by = []
    if cook_all:
        included_by.append("bCookAll")
    for directory in always:
        if covers(directory, REPLICA_ROOT + "/x"):
            included_by.append("always-cook %s" % directory)
    if referencers:
        included_by.append("%d referencer(s)" % len(referencers))
    if scan_covers:
        included_by.append("primary asset scan path")

    if included_by:
        log("COOK_INCLUDED_BY: %s" % "; ".join(included_by))
        log("COOK_INCLUSION: INCLUDED")
    else:
        log("COOK_INCLUSION: EXCLUDED")

    evidence_complete = (tested and len(ledgers) == 7602 and read_failures == 0
                         and packaging is not None and manager is not None)
    log("COOK_GATE: %s" % ("PASS" if evidence_complete else "FAIL"))
    return 0 if evidence_complete else 1


_exit_code = main()
if __name__ != "__mcp__":
    raise SystemExit(_exit_code)
