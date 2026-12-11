"""LXJ-454 texture verification: export every imported UTexture2D with the official exporter
(`UExporter::RunAssetExportTask` + `UTextureExporterPNG`) and compare its source mip0 RGBA8 hash
with the census hash. Resumable: each call handles `limit` assets from `command.json`.

    bash Tools/uepy.sh Tools/replica_texture_verify.py

Outputs only when a whole pass is complete:
  ASSETS: 7135   MISSING: 0   EXTRA: 0   DUPLICATE_NAMES: 0
  SOURCE_RGBA_MISMATCH: 0
  RERUN_CHANGED: 0
  LEDGER_SHA256: <first-pass value>
  TEXTURE_IMPORT: PASS

`RERUN_CHANGED` compares the current export hash with the previous pass's hash for the same asset,
so a second full pass reports 0 when import is idempotent.
"""

import json
import os
import sys
import time

import unreal

_TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

# The editor keeps sys.modules across run_python calls; force a fresh helper import (gotcha #155).
sys.modules.pop("replica_texture_png", None)
import replica_texture_png as R  # noqa: E402

TEXTURE_COUNT = 7135
CHUNK_DEFAULT = 250


def log(message):
    print(message, flush=True)


def registry_assets():
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    found = {}
    for entry in registry.get_assets_by_path(R.ASSET_ROOT, recursive=True):
        found[str(entry.package_name)] = str(entry.asset_class_path.asset_name)
    return found


def load_state():
    if os.path.exists(R.VERIFY_STATE):
        with open(R.VERIFY_STATE, encoding="utf-8-sig") as handle:
            return json.load(handle)
    return {"pass": 1, "next_index": 0, "changed": 0, "mismatch": 0, "missing": 0,
            "complete": False, "baseline_ready": False}


def save_state(state):
    with open(R.VERIFY_STATE, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(state, handle, ensure_ascii=False, sort_keys=True, indent=1)


def export_hash(object_path):
    """Return (rgba_sha256, width, height) for one texture, or (None, None, None)."""
    texture = unreal.load_asset(object_path)
    if texture is None:
        return None, None, None
    if not isinstance(texture, unreal.Texture2D):
        raise RuntimeError("not a Texture2D: %s is %s"
                           % (object_path, texture.get_class().get_name()))
    temp = os.path.join(R.EXPORT_ROOT, "verify_%s.png"
                        % R.sha256_bytes(object_path.encode("utf-8"))[:16])
    task = unreal.AssetExportTask()
    task.object = texture
    task.exporter = unreal.TextureExporterPNG()
    task.filename = temp
    task.automated = True
    # UExporter::RunAssetExportTask reads the destination file to skip identical output when this is
    # false; on a first export that read fails and logs a LogStreaming warning per asset (measured:
    # 7,136 preflight warnings). We compare hashes ourselves, so always write.
    task.replace_identical = True
    if not unreal.Exporter.run_asset_export_task(task):
        return None, None, None
    with open(temp, "rb") as handle:
        width, height, rgba = R.png_decode(handle.read())
    return R.sha256_bytes(rgba), width, height


def mode_verify(limit):
    R.ensure_dirs()
    ledger = R.read_jsonl(R.ASSETS)
    if len(ledger) != TEXTURE_COUNT:
        log("VERIFY: BLOCKED (imported %d/%d)" % (len(ledger), TEXTURE_COUNT))
        return 1
    state = load_state()
    rows = {row["object_path"]: row for row in R.read_jsonl(R.VERIFY)}

    if state.get("complete"):
        # Previous pass finished: freeze it as the baseline for RERUN_CHANGED and start a new one.
        with open(R.VERIFY.replace(".jsonl", "_previous.jsonl"), "w", encoding="utf-8",
                  newline="\n") as handle:
            for row in rows.values():
                handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")
        log("VERIFY: starting pass %d (baseline frozen)" % (state.get("pass", 1) + 1))
        state = {"pass": state.get("pass", 1) + 1, "next_index": 0, "changed": 0,
                 "mismatch": 0, "missing": 0, "complete": False, "baseline_ready": True}
        save_state(state)

    limit = limit or CHUNK_DEFAULT
    chunk = ledger[state["next_index"]:state["next_index"] + limit]
    started = time.time()
    for offset, asset in enumerate(chunk):
        object_path = asset["object_path"]
        try:
            exported_sha, width, height = export_hash(object_path)
        except RuntimeError as error:
            log("  VERIFY_FAIL: %s (%s)" % (object_path, error))
            exported_sha, width, height = None, None, None
        previous = rows.get(object_path)
        if exported_sha is None:
            state["missing"] += 1
            row = {"object_path": object_path, "match": False, "problem": "export_or_load_failed",
                   "expected": asset["rgba_sha256"]}
        else:
            match = (exported_sha == asset["rgba_sha256"] and width == asset["width"]
                     and height == asset["height"])
            if not match:
                state["mismatch"] += 1
            if previous and previous.get("rgba_sha256") and previous["rgba_sha256"] != exported_sha:
                state["changed"] += 1
            row = {"object_path": object_path, "rgba_sha256": exported_sha,
                   "expected": asset["rgba_sha256"], "width": width, "height": height,
                   "match": match}
        rows[object_path] = row
        state["next_index"] += 1
        if (offset + 1) % 25 == 0:
            save_state(state)
        if (offset + 1) % 100 == 0:
            log("  verify %d/%d (%.1fs)" % (state["next_index"], TEXTURE_COUNT,
                                            time.time() - started))
    save_state(state)
    with open(R.VERIFY, "w", encoding="utf-8", newline="\n") as handle:
        for row in rows.values():
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")

    log("VERIFY_PROGRESS: %d/%d" % (state["next_index"], TEXTURE_COUNT))
    if state["next_index"] < TEXTURE_COUNT:
        log("TEXTURE_IMPORT: PENDING (%d remaining)"
            % (TEXTURE_COUNT - state["next_index"]))
        return 0

    state["complete"] = True
    save_state(state)
    return report(ledger, rows, state)


def report(ledger, rows, state):
    registry = registry_assets()
    expected_paths = {row["object_path"] for row in ledger}
    extra = sorted(set(registry) - expected_paths)
    missing = sorted(path for path in expected_paths if path not in registry)
    duplicates = len(ledger) - len(expected_paths)
    materials = [path for path, klass in registry.items()
                 if klass in ("Material", "MaterialInstanceConstant", "MaterialInstanceDynamic")]
    mismatch = sum(1 for row in rows.values() if not row.get("match"))
    ledger_sha = R.canonical_sha(ledger)
    log("ASSETS: %d   MISSING: %d   EXTRA: %d   DUPLICATE_NAMES: %d"
        % (len(ledger), len(missing), len(extra), duplicates))
    log("SOURCE_RGBA_MISMATCH: %d" % mismatch)
    log("RERUN_CHANGED: %d" % state.get("changed", 0))
    log("LEDGER_SHA256: %s" % ledger_sha)
    if materials:
        log("MATERIAL_ASSETS_CREATED: %d" % len(materials))
        for item in materials[:5]:
            log("  MATERIAL_ASSET: %s" % item)
    for path in missing[:5]:
        log("  MISSING_ASSET: %s" % path)
    for path in extra[:5]:
        log("  EXTRA_ASSET: %s" % path)
    ok = (not missing and not extra and duplicates == 0 and mismatch == 0 and not materials
          and state["missing"] == 0 and state["changed"] == 0)
    log("TEXTURE_IMPORT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main():
    mode, limit = R.read_command(None, None)
    if mode in ("status", "verify"):
        return mode_verify(limit)
    log("UNKNOWN MODE: %r (verify/status)" % mode)
    return 1


_exit_code = main()
if __name__ != "__mcp__":
    raise SystemExit(_exit_code)
