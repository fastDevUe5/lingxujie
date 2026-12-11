"""One read-only status call for both replica asset trees imported by LXJ-454 / LXJ-455.

Run inside the editor (needs the asset registry):

    bash Tools/uepy.sh Tools/replica_assets_audit.py

It answers one question: do /Game/Replica/Textures (7,135 UTexture2D) and /Game/Replica/Audio
(467 USoundWave) still match their import ledgers, with no missing, extra, renamed or wrong-class
assets? It does not re-export payloads - that is what replica_texture_verify.py and
replica_wav_verify.py are for; this is the cheap check after an editor crash or restart.

Expected output:
  TEXTURES: 7135   REGISTRY: 7135   MISSING: 0   EXTRA: 0   WRONG_CLASS: 0   DUPLICATE_NAMES: 0
  TEXTURE_LEDGER_SHA256: fb3d4466...
  AUDIO: 467   REGISTRY: 467   MISSING: 0   EXTRA: 0   WRONG_CLASS: 0   DUPLICATE_NAMES: 0
  AUDIO_LEDGER_SHA256: b343e2d5...
  REPLICA_ASSETS: PASS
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

EXPECTED = (
    ("TEXTURES", "TEXTURE", T.ASSET_ROOT, T.ASSETS, 7135, "Texture2D",
     lambda rows: T.canonical_sha(rows)),
    ("AUDIO", "AUDIO", W.ASSET_ROOT, W.ASSETS, 467, "SoundWave",
     lambda rows: W.canonical_sha(rows, "identity")),
)


def log(message):
    print(message, flush=True)


def registry_classes(root):
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    found = {}
    for entry in registry.get_assets_by_path(root, recursive=True):
        found[str(entry.package_name)] = str(entry.asset_class_path.asset_name)
    return found


def audit(label, sha_label, root, ledger_path, expected, wanted_class, sha_func):
    ledger = T.read_jsonl(ledger_path)
    classes = registry_classes(root)
    ledger_paths = {row["object_path"].lower(): row["object_path"] for row in ledger}
    registry_paths = {path.lower(): path for path in classes}
    missing = [row["object_path"] for row in ledger
               if row["object_path"].lower() not in registry_paths]
    extra = [path for path in classes if path.lower() not in ledger_paths]
    duplicates = len(ledger) - len(ledger_paths)
    wrong = sorted("%s [%s]" % (path, klass) for path, klass in classes.items()
                   if klass != wanted_class)
    log("%s: %d   REGISTRY: %d   MISSING: %d   EXTRA: %d   WRONG_CLASS: %d   DUPLICATE_NAMES: %d"
        % (label, len(ledger), len(classes), len(missing), len(extra), len(wrong), duplicates))
    log("%s_LEDGER_SHA256: %s" % (sha_label, sha_func(ledger)))
    for item in missing[:5]:
        log("  MISSING: %s" % item)
    for item in extra[:5]:
        log("  EXTRA: %s" % item)
    for item in wrong[:5]:
        log("  WRONG_CLASS: %s" % item)
    return (len(ledger) == expected and len(classes) == expected and not missing and not extra
            and duplicates == 0 and not wrong)


def main():
    ok = True
    for label, sha_label, root, ledger_path, expected, wanted_class, sha_func in EXPECTED:
        ok = audit(label, sha_label, root, ledger_path, expected, wanted_class, sha_func) and ok
    log("REPLICA_ASSETS: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


_exit_code = main()
if __name__ != "__mcp__":
    raise SystemExit(_exit_code)
