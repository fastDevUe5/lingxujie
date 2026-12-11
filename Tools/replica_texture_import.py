"""LXJ-454 texture import: census base surface -> lossless PNG -> UTexture2D, resumable.

Run inside the editor (the official import/export APIs need it):

    bash Tools/uepy.sh Tools/replica_texture_import.py

`Tools/uepy.sh` forwards only the code file (`run_python(code)` has no argv), so the mode and the
per-call chunk size are read from `Saved/ReplicaTexture/command.json`, for example
`{"mode": "convert", "limit": 400}`. A direct `py Tools/replica_texture_import.py --convert` also
works and is the way to run the pure-conversion half outside the editor.

Modes (state is resumable and idempotent):
  status          print ledger counters
  verify-inputs   hash the nine frozen inputs and all 7,135 payload files -> inputs.json
  convert         decode base surface, write PNG, decode it back, compare rgba_sha256
  names           dry-run the pack-qualified naming rule, prove zero collisions
  pilot           convert + import + official-export-verify 12 covering records
  import          batch-import the converted PNGs as UTexture2D
  rollback        delete /Game/Replica/Textures and local ledgers (stop-loss, needs yes=true)

Acceptance lines (only printed when the whole step is complete):
  TEXTURE_RECORDS: 7135 / INPUT_HASH_MISMATCH: 0 / INPUTS: PASS
  CONVERTED_PNG: 7135/7135 / CONVERSION_RGBA_MISMATCH: 0 / CONVERSION: PASS
  IMPORTED: 7135/7135 / IMPORT_FAILED: 0 / MATERIAL_ASSETS_CREATED: 0 / IMPORT: PASS
"""

import json
import os
import struct
import sys
import time

try:
    import unreal
except ImportError:  # direct py run: conversion and input checks do not need the editor
    unreal = None

if unreal is not None:
    _TOOLS = os.path.join(unreal.Paths.project_dir(), "Tools")
else:
    _TOOLS = os.path.dirname(os.path.abspath(__file__))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)

# The editor keeps sys.modules across run_python calls, so an edited helper would otherwise run as
# the previous version (gotcha #155). Force a fresh import on every call.
sys.modules.pop("replica_texture_png", None)
import replica_texture_png as R  # noqa: E402 - needs the sys.path line above

TEXTURE_COUNT = 7135
EXPECTED_INPUTS = {
    "Docs/source-manifest.json":
        "bb6e30b2427625bd92f82793d1ce77fc64e6c7662b7602583e1eb0a307e26348",
    "Docs/extraction-manifest.json":
        "be0f0b8b3bae2f4379686f8f9cb509a5f43edf9b22da5790124f26aa082a3191",
    "Docs/extraction-verification.json":
        "78d68a9fa5d4a5675f86df4c274f4874432fd3bd66846f993b990b0b6dfce406",
    "Reports/image-census.json":
        "0d1ac51b7c13ebae4684ab71f9937c4e45822132e21faa4b5c14c1d8368a9039",
    "Reports/image-census-records.jsonl":
        "97dbb9a76479bfbf258d4ca8fe6cb6dcd8424d0b8cd8ef99b819a7f9e82fbf0e",
    "Docs/replica-manifest.json":
        "0f10a3b09ac5fa8358d7cc7592248843764f5c4ae488e64a90dd802b6e17a21b",
    "Reports/replica-package-validation.json":
        "617c60e9cf795da178ee54fcf9475c5d6127d5fe5c4b0b4293fad669abb286e8",
}
EXE_PATH = os.path.join(os.path.expanduser("~"), "Desktop", "mx", "MXCN_241028.exe")
EXE_SHA = "e4435753c20b1254298311b520b776c4a0448b19b808615a74240772e1ad335b"


def log(message):
    print(message, flush=True)


def load_records():
    with open(R.CENSUS_RECORDS, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                yield json.loads(line)


def normalize_object_path(path):
    return str(path).split(".")[0]


def registry_assets():
    """Package path -> class name for everything under /Game/Replica/Textures."""
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    found = {}
    for entry in registry.get_assets_by_path(R.ASSET_ROOT, recursive=True):
        found[str(entry.package_name)] = str(entry.asset_class_path.asset_name)
    return found


def mode_status():
    conversion = R.load_conversion()
    assets = R.load_assets()
    failures = len(R.read_jsonl(R.IMPORT_FAILURES))
    log("CENSUS_RECORDS: %d" % sum(1 for _ in load_records()))
    log("CONVERTED_PNG: %d/%d" % (len(conversion), TEXTURE_COUNT))
    log("IMPORTED: %d/%d" % (len(assets), TEXTURE_COUNT))
    log("IMPORT_FAILURES_LOGGED: %d" % failures)
    return 0


def mode_names():
    """Dry-run the pack-qualified naming rule and prove it has no collisions."""
    conversion = R.load_conversion()
    if len(conversion) != TEXTURE_COUNT:
        log("NAMING: BLOCKED (converted %d/%d)" % (len(conversion), TEXTURE_COUNT))
        return 1
    owners = {}
    duplicates = []
    longest = ("", 0)
    for identity in conversion:
        path = R.object_path(identity)
        if path in owners:
            duplicates.append((path, owners[path], identity))
        owners[path] = identity
        if len(path) > longest[1]:
            longest = (path, len(path))
    log("NAMED_ASSETS: %d" % len(owners))
    log("DUPLICATE_PATHS: %d" % len(duplicates))
    log("LONGEST_ASSET_PATH: %d" % longest[1])
    log("NAMING: %s" % ("PASS" if len(owners) == TEXTURE_COUNT and not duplicates else "FAIL"))
    for item in duplicates[:5]:
        log("  DUPLICATE: %s" % " | ".join(item))
    return 0


# ---------------------------------------------------------------------------------- verify inputs

def mode_verify_inputs():
    R.ensure_dirs()
    mismatches = 0
    missing = 0
    files = {}
    for relative, expected in EXPECTED_INPUTS.items():
        path = os.path.join(R.RESEARCH_ROOT, relative.replace("/", os.sep))
        if not os.path.isfile(path):
            files[relative] = {"expected": expected, "actual": None, "ok": False}
            missing += 1
            continue
        actual = R.sha256_file(path)
        files[relative] = {"expected": expected, "actual": actual, "ok": actual == expected}
        if actual != expected:
            mismatches += 1
    if os.path.isfile(EXE_PATH):
        actual = R.sha256_file(EXE_PATH)
        files["Desktop/mx/MXCN_241028.exe"] = {
            "expected": EXE_SHA, "actual": actual, "ok": actual == EXE_SHA}
        if actual != EXE_SHA:
            mismatches += 1
    else:
        files["Desktop/mx/MXCN_241028.exe"] = {"expected": EXE_SHA, "actual": None, "ok": False}
        missing += 1

    records = 0
    payload_mismatch = 0
    payload_missing = 0
    examples = []
    for record in load_records():
        records += 1
        path = R.payload_path(record)
        if not os.path.isfile(path):
            payload_missing += 1
            if len(examples) < 5:
                examples.append({"identity": record["identity"], "problem": "missing"})
            continue
        if os.path.getsize(path) != record["size"]:
            payload_mismatch += 1
            if len(examples) < 5:
                examples.append({"identity": record["identity"], "problem": "size"})
            continue
        if R.sha256_file(path) != record["sha256"]:
            payload_mismatch += 1
            if len(examples) < 5:
                examples.append({"identity": record["identity"], "problem": "sha256"})

    result = {
        "research_root": R.RESEARCH_ROOT,
        "census_records": records,
        "files": files,
        "file_missing": missing,
        "file_mismatch": mismatches,
        "payload_records": records,
        "payload_missing": payload_missing,
        "payload_mismatch": payload_mismatch,
        "payload_examples": examples,
        "verified_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    with open(R.INPUTS, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(result, handle, ensure_ascii=False, sort_keys=True, indent=1)

    log("TEXTURE_RECORDS: %d" % records)
    log("INPUT_FILE_MISSING: %d" % missing)
    log("INPUT_HASH_MISMATCH: %d" % (mismatches + payload_mismatch + payload_missing))
    log("INPUTS: %s" % ("PASS" if (records == TEXTURE_COUNT and missing == 0 and mismatches == 0
                                   and payload_mismatch == 0 and payload_missing == 0) else "FAIL"))
    for example in examples:
        log("  INPUT_PROBLEM: %s (%s)" % (example["identity"], example["problem"]))
    return 0


# ---------------------------------------------------------------------------------------- convert

def convert_one(record):
    path = R.payload_path(record)
    with open(path, "rb") as handle:
        payload = handle.read()
    width, height, rgba = R.decode_base_surface(record, payload)
    expected = record["pixels"][0]["rgba_sha256"]
    actual = R.sha256_bytes(rgba)
    if actual != expected:
        return {"identity": record["identity"], "problem": "decode_rgba_sha256",
                "expected": expected, "actual": actual}
    blob = R.png_encode(rgba, width, height)
    relative = R.png_relative_path(record["identity"])
    target = os.path.join(R.PNG_ROOT, relative.replace("/", os.sep))
    os.makedirs(os.path.dirname(target), exist_ok=True)
    with open(target, "wb") as handle:
        handle.write(blob)
    # Conversion gate: decode the PNG that will be imported, not the bytes still in memory.
    decoded_width, decoded_height, back = R.png_decode(blob)
    back_sha = R.sha256_bytes(back)
    if (decoded_width, decoded_height) != (width, height) or back_sha != expected:
        return {"identity": record["identity"], "problem": "png_roundtrip",
                "expected": expected, "actual": back_sha}
    return {
        "identity": record["identity"],
        "source_sha256": record["sha256"],
        "png": relative,
        "png_sha256": R.sha256_bytes(blob),
        "width": width,
        "height": height,
        "rgba_sha256": expected,
        "convert": "ok",
    }


def mode_convert(limit):
    R.ensure_dirs()
    conversion = R.load_conversion()
    records = list(load_records())
    pending = []
    for record in records:
        entry = conversion.get(record["identity"])
        if entry is None:
            pending.append(record)
        elif not os.path.isfile(os.path.join(R.PNG_ROOT, entry["png"].replace("/", os.sep))):
            pending.append(record)
    chunk = pending if not limit else pending[:limit]
    failures = 0
    started = time.time()
    for index, record in enumerate(chunk, 1):
        result = convert_one(record)
        if result.get("problem"):
            failures += 1
            R.append_jsonl(R.CONVERSION_FAILURES, result)
            log("  CONVERT_FAIL: %s (%s)" % (result["identity"], result["problem"]))
            if failures >= 1:
                log("CONVERSION: FAIL (stopped at first mismatch; batch must be rolled back)")
                return 1
        else:
            R.append_jsonl(R.CONVERSION, result)
        if index % 50 == 0:
            log("  convert %d/%d (%.1fs)" % (index, len(chunk), time.time() - started))
    total = len(R.load_conversion())
    mismatches = len(R.read_jsonl(R.CONVERSION_FAILURES))
    log("RUN_CONVERTED: %d" % len(chunk))
    log("CONVERTED_PNG: %d/%d" % (total, TEXTURE_COUNT))
    log("CONVERSION_RGBA_MISMATCH: %d" % mismatches)
    if total == TEXTURE_COUNT and mismatches == 0:
        log("CONVERSION: PASS")
    else:
        log("CONVERSION: PENDING (%d remaining)" % (len(pending) - len(chunk)))
    return 0


# ----------------------------------------------------------------------------------------- import

def make_factory():
    factory = unreal.TextureFactory()
    factory.set_editor_property("create_material", False)
    factory.set_editor_property("compression_settings",
                                unreal.TextureCompressionSettings.TC_DEFAULT)
    factory.set_editor_property("mip_gen_settings",
                                unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    return factory


def import_batch(entries):
    """entries: list of conversion ledger rows. Returns (imported rows, failures)."""
    tasks = []
    for entry in entries:
        folder, name = R.asset_folder_and_name(entry["identity"])
        task = unreal.AssetImportTask()
        task.filename = os.path.join(R.PNG_ROOT, entry["png"].replace("/", os.sep))
        task.destination_path = folder
        task.destination_name = name
        task.automated = True
        task.save = True
        task.replace_existing = False
        task.replace_existing_settings = False
        task.factory = make_factory()
        tasks.append(task)
    try:
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    except Exception as error:  # noqa: BLE001 - report, do not abort the whole run silently
        return [], [{"batch_error": "%s: %s" % (type(error).__name__, str(error))}]
    imported = []
    failures = []
    for entry, task in zip(entries, tasks):
        paths = [normalize_object_path(path) for path in task.imported_object_paths]
        expected = R.object_path(entry["identity"])
        if not paths:
            failures.append({"identity": entry["identity"], "problem": "no imported_object_paths"})
            continue
        if expected not in paths:
            failures.append({"identity": entry["identity"], "problem": "unexpected path",
                             "expected": expected, "got": paths})
            continue
        texture = unreal.load_asset(expected)
        if texture is None:
            failures.append({"identity": entry["identity"], "problem": "load_asset None"})
            continue
        if not isinstance(texture, unreal.Texture2D):
            failures.append({"identity": entry["identity"], "problem": "class",
                             "got": texture.get_class().get_name()})
            continue
        imported.append({
            "identity": entry["identity"],
            "object_path": expected,
            "png_sha256": entry["png_sha256"],
            "width": entry["width"],
            "height": entry["height"],
            "rgba_sha256": entry["rgba_sha256"],
        })
    return imported, failures


def materials_under_root():
    found = []
    for package, klass in registry_assets().items():
        if klass in ("Material", "MaterialInstanceConstant", "MaterialInstanceDynamic"):
            found.append("%s [%s]" % (package, klass))
    return found


def mode_import(limit):
    R.ensure_dirs()
    if unreal is None:
        log("IMPORT: FAIL (import needs the editor; run through Tools/uepy.sh)")
        return 1
    conversion = R.load_conversion()
    if len(conversion) != TEXTURE_COUNT:
        log("IMPORT: BLOCKED (converted %d/%d; run --convert first)"
            % (len(conversion), TEXTURE_COUNT))
        return 1
    assets = R.load_assets()
    existing = registry_assets()
    pending = []
    for entry in R.read_jsonl(R.CONVERSION):
        expected = R.object_path(entry["identity"])
        if entry["identity"] in assets and expected in existing:
            continue
        if expected in existing and entry["identity"] not in assets:
            log("  COLLISION: %s exists but is not in the ledger; refusing to overwrite" % expected)
            R.append_jsonl(R.IMPORT_FAILURES, {"identity": entry["identity"],
                                               "problem": "collision_existing_asset",
                                               "object_path": expected})
            continue
        pending.append(entry)
    chunk = pending if not limit else pending[:limit]
    imported, failures = import_batch(chunk) if chunk else ([], [])
    for row in imported:
        R.append_jsonl(R.ASSETS, row)
    for row in failures:
        R.append_jsonl(R.IMPORT_FAILURES, row)
        log("  IMPORT_FAIL: %s (%s)" % (row.get("identity"), row.get("problem")))

    total = len(R.load_assets())
    failure_count = len({row.get("identity") for row in R.read_jsonl(R.IMPORT_FAILURES)
                         if row.get("identity")})
    materials = materials_under_root()
    log("RUN_IMPORTED: %d" % len(imported))
    log("SKIPPED_EXISTING: %d" % (len(conversion) - len(pending)))
    log("IMPORTED: %d/%d" % (total, TEXTURE_COUNT))
    log("IMPORT_FAILED: %d" % failure_count)
    log("MATERIAL_ASSETS_CREATED: %d" % len(materials))
    for item in materials[:5]:
        log("  MATERIAL_ASSET: %s" % item)
    if total == TEXTURE_COUNT and failure_count == 0 and not materials:
        log("IMPORT: PASS")
    else:
        log("IMPORT: PENDING (%d remaining)" % (len(pending) - len(chunk)))
    return 0


# -------------------------------------------------------------------------------------- rollout

def mode_rollback(yes):
    if not yes:
        log("ROLLBACK: refused (set yes=true in command.json)")
        return 1
    deleted = False
    if unreal is not None and unreal.EditorAssetLibrary.does_directory_exist(R.ASSET_ROOT):
        deleted = unreal.EditorAssetLibrary.delete_directory(R.ASSET_ROOT)
    root = R.LOCAL_ROOT
    if os.path.isdir(root):
        for folder, _dirs, names in os.walk(root, topdown=False):
            for name in names:
                os.remove(os.path.join(folder, name))
            for name in _dirs:
                os.rmdir(os.path.join(folder, name))
        os.rmdir(root)
    log("ROLLBACK: assets_deleted=%s local_removed=%s" % (deleted, not os.path.isdir(root)))
    return 0


# ------------------------------------------------------------------------------------------- main

def cli():
    args = sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else []
    mode = None
    limit = None
    yes = False
    index = 0
    while index < len(args):
        token = args[index]
        if token == "--limit" and index + 1 < len(args):
            limit = int(args[index + 1])
            index += 2
            continue
        if token == "--yes":
            yes = True
        elif token.startswith("--"):
            mode = token[2:]
        index += 1
    command_mode, command_limit = R.read_command(mode, limit)
    if limit is None:
        limit = command_limit
    return command_mode, limit, yes or _command_yes()


def _command_yes():
    if not os.path.exists(R.COMMAND):
        return False
    try:
        with open(R.COMMAND, encoding="utf-8-sig") as handle:
            return bool(json.load(handle).get("yes"))
    except (OSError, json.JSONDecodeError):
        return False


def main():
    mode, limit, yes = cli()
    if mode == "status":
        return mode_status()
    if mode == "verify-inputs":
        return mode_verify_inputs()
    if mode == "convert":
        return mode_convert(limit if limit is not None else 400)
    if mode == "names":
        return mode_names()
    if mode == "pilot":
        return mode_pilot()
    if mode == "import":
        return mode_import(limit if limit is not None else 250)
    if mode == "rollback":
        return mode_rollback(yes)
    log("UNKNOWN MODE: %r (see the module docstring)" % mode)
    return 1


def mode_pilot():
    """Convert, import and officially export-verify 12 records that cover every profile."""
    if unreal is None:
        log("PILOT: FAIL (needs the editor)")
        return 1
    R.ensure_dirs()
    conversion = R.load_conversion()
    picks = select_pilot()
    if len(picks) != 12:
        log("PILOT: FAIL (only %d covering records found)" % len(picks))
        return 1
    failures = 0
    assets = R.load_assets()
    for record in picks:
        identity = record["identity"]
        if identity not in conversion:
            result = convert_one(record)
            if result.get("problem"):
                log("PILOT FAIL convert %s (%s)" % (identity, result["problem"]))
                failures += 1
                continue
            R.append_jsonl(R.CONVERSION, result)
            conversion[identity] = result
        entry = conversion[identity]
        if identity in assets and unreal.EditorAssetLibrary.does_asset_exist(
                R.object_path(identity)):
            imported, errors = [assets[identity]], []
        else:
            imported, errors = import_batch([entry])
            if imported:
                R.append_jsonl(R.ASSETS, imported[0])
                assets[identity] = imported[0]
        ok, detail = export_verify(entry)
        if errors or not imported or not ok:
            failures += 1
            log("PILOT FAIL %s import=%s export=%s %s"
                % (identity, bool(imported), detail, errors or ""))
        else:
            log("PILOT OK %s -> %s" % (identity, R.object_path(identity)))
    log("PILOT: %d/12" % (12 - failures))
    log("PILOT: %s" % ("PASS" if failures == 0 else "FAIL"))
    return 0 if failures == 0 else 1


def select_pilot():
    """Deterministic 12-record coverage set: profiles x containers x square/odd x alpha."""
    criteria = [
        ("loose DXT1", lambda r: r["kind"] == "loose" and r["container"].get("profile") == "DXT1"),
        ("pak DXT1 square", lambda r: r["kind"] == "pak"
         and r["container"].get("profile") == "DXT1" and _square(r)),
        ("DXT1 non-square with crop", lambda r: r["container"].get("profile") == "DXT1"
         and (_dims(r)[0] % 4 or _dims(r)[1] % 4)),
        ("DXT1 transparent block", lambda r: r["container"].get("profile") == "DXT1"
         and dxt1_has_transparent_block(r)),
        ("DDS BGRA8888", lambda r: r["container"].get("profile") == "BGRA8888"),
        ("TGA BGR24 pak", lambda r: r["kind"] == "pak"
         and r["container"].get("profile") == "BGR24"),
        ("TGA BGR24 loose odd", lambda r: r["kind"] == "loose"
         and r["container"].get("profile") == "BGR24" and not _square(r)),
        ("TGA BGRA32", lambda r: r["container"].get("profile") == "BGRA32"),
        ("TIFF RGB 3-sample", lambda r: r["container"].get("profile") == "uncompressed_RGB/RGBA8"
         and _samples(r) == 3),
        ("TIFF RGBA 4-sample", lambda r: r["container"].get("profile") == "uncompressed_RGB/RGBA8"
         and _samples(r) == 4),
        ("smallest non-square", lambda r: not _square(r) and _dims(r)[0] * _dims(r)[1] < 4096),
        ("largest square", lambda r: _square(r) and _dims(r)[0] == 1024),
    ]
    picks = []
    seen = set()
    records = list(load_records())
    for label, predicate in criteria:
        for record in records:
            if record["identity"] in seen:
                continue
            if predicate(record):
                seen.add(record["identity"])
                picks.append(record)
                log("  PILOT_PICK %-26s <- %s" % (record["identity"], label))
                break
    for record in records:
        if len(picks) >= 12:
            break
        if record["identity"] not in seen:
            seen.add(record["identity"])
            picks.append(record)
            log("  PILOT_PICK %-26s <- fill" % record["identity"])
    return picks[:12]


def _dims(record):
    pixel = record["pixels"][0]
    return pixel["width"], pixel["height"]


def _square(record):
    width, height = _dims(record)
    return width == height


def _samples(record):
    surfaces = record["container"]["surfaces"]
    return surfaces[record["pixels"][0]["surface"]]["samples"]


def dxt1_has_transparent_block(record):
    """True when any DXT1 block uses the 3-colour mode (c0 <= c1), i.e. 1-bit alpha."""
    try:
        path = R.payload_path(record)
        surface = record["container"]["surfaces"][0]
        with open(path, "rb") as handle:
            handle.seek(surface["offset"])
            data = handle.read(surface["size"])
    except OSError:
        return False
    for offset in range(0, len(data), 8):
        c0, c1 = struct.unpack_from("<HH", data, offset)
        if c0 <= c1:
            return True
    return False


def export_verify(entry):
    """Export one asset with the official UTextureExporterPNG and compare RGBA to the ledger."""
    texture = unreal.load_asset(R.object_path(entry["identity"]))
    if texture is None:
        return False, "missing"
    target = os.path.join(R.EXPORT_ROOT, "pilot_%s.png"
                          % R.sanitize(entry["identity"].replace(":", "_").replace("#", "_")))
    task = unreal.AssetExportTask()
    task.object = texture
    task.exporter = unreal.TextureExporterPNG()
    task.filename = target
    task.automated = True
    # Skip the exporter's "read destination, skip if identical" probe: on a first export it fails
    # and logs a LogStreaming warning (see replica_texture_verify.py for the measurement).
    task.replace_identical = True
    if not unreal.Exporter.run_asset_export_task(task):
        return False, "export_failed"
    with open(target, "rb") as handle:
        width, height, rgba = R.png_decode(handle.read())
    ok = (width == entry["width"] and height == entry["height"]
          and R.sha256_bytes(rgba) == entry["rgba_sha256"])
    return ok, "ok" if ok else "rgba_mismatch"


_exit_code = main()
if __name__ != "__mcp__":
    raise SystemExit(_exit_code)
