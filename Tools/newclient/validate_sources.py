#!/usr/bin/env python3
"""Static source/manifest validator for the new client (LXJ-692, M1).

Reads Assets/NewClient/manifest.json and checks every declared asset against the
source rules documented in Docs/NEW-ASSET-PIPELINE.md (sections 4-5):

  * every required field present, license/origin/proof complete and lawful;
  * source path inside the project tree, extension on the format whitelist;
  * sha256 matches the actual file;
  * PNG <= 2048x2048, WAV 16-bit PCM at 44.1/48 kHz, glTF 2.0 with relative
    buffer URIs, JSON UTF-8 without BOM;
  * ue_path confined to /Game/NewClient/ and named after the asset ID;
  * IDs are ASCII, unique, without the legacy LXJ prefix.

Exit code 0 = PASS, 1 = FAIL. No editor, no engine, no network.

Usage:
  py Tools/newclient/validate_sources.py               # validate the real manifest
  py Tools/newclient/validate_sources.py --self-test   # built-in positive + 7 negatives
"""
from __future__ import annotations

import argparse
import binascii
import hashlib
import json
import re
import struct
import sys
import tempfile
import wave
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST = "Assets/NewClient/manifest.json"

KINDS = {
    "static_mesh", "skeletal_mesh", "skeleton", "anim_sequence", "texture",
    "material", "sound", "data_asset", "data_table", "input_action",
    "input_mapping", "umg_widget", "map", "other",
}
IMPORTERS = {
    "interchange_gltf", "texture_factory", "sound_factory",
    "data_asset", "data_table", "manual_ue_editor", "python_build_script",
}
ORIGINS = {"original", "purchased", "cc0", "original_placeholder"}
REPLACE_STATUSES = {"placeholder", "replaced", "final"}
REQUIRED_FIELDS = {
    "id", "kind", "source", "source_sha256", "ue_path", "importer",
    "license", "origin", "replace_status",
}
# kind -> allowed source extensions
SOURCE_EXTS = {
    "static_mesh": {".gltf", ".glb"},
    "skeletal_mesh": {".gltf", ".glb"},
    "skeleton": {".gltf", ".glb"},
    "anim_sequence": {".gltf", ".glb"},
    "texture": {".png"},
    "sound": {".wav"},
    "data_asset": {".json"},
    "data_table": {".json", ".csv"},
    "material": {".json"},
    "input_action": {".json"},
    "input_mapping": {".json"},
    "umg_widget": {".json"},
    "map": {".json"},
    "other": None,  # any extension accepted; still hashed
}
ID_RE = re.compile(r"^[A-Za-z0-9_]+$")
HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")


def _nonempty_str(value) -> bool:
    return isinstance(value, str) and value.strip() != ""


def _inside(root: Path, rel: str) -> Path | None:
    """Resolve a project-relative path; None if absolute, escaping or empty."""
    if not _nonempty_str(rel):
        return None
    pure = Path(rel)
    if pure.is_absolute() or pure.drive or pure.anchor:
        return None
    try:
        resolved = (root / pure).resolve()
        resolved.relative_to(root.resolve())
    except (ValueError, OSError):
        return None
    return resolved


def _check_png(path: Path) -> list[str]:
    data = path.read_bytes()
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        return ["PNG signature/IHDR missing"]
    width, height = struct.unpack(">II", data[16:24])
    errors = []
    if width == 0 or height == 0:
        errors.append("PNG has zero dimension")
    if width > 2048 or height > 2048:
        errors.append(f"PNG {width}x{height} exceeds 2048x2048 budget")
    return errors


def _check_wav(path: Path) -> list[str]:
    errors = []
    try:
        with wave.open(str(path), "rb") as wav:
            channels = wav.getnchannels()
            sampwidth = wav.getsampwidth()
            framerate = wav.getframerate()
            frames = wav.getnframes()
    except (wave.Error, EOFError, OSError) as exc:
        return [f"WAV unreadable: {exc}"]
    if channels < 1:
        errors.append("WAV has no channels")
    if sampwidth != 2:
        errors.append(f"WAV sample width {sampwidth * 8}-bit, expected 16-bit PCM")
    if framerate not in (44100, 48000):
        errors.append(f"WAV sample rate {framerate}, expected 44100 or 48000")
    if frames <= 0:
        errors.append("WAV has no frames")
    return errors


def _check_gltf(path: Path) -> list[str]:
    errors = []
    if path.suffix.lower() == ".glb":
        data = path.read_bytes()
        if len(data) < 12 or data[:4] != b"glTF":
            return ["GLB magic missing"]
        return errors
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [f"glTF JSON unreadable: {exc}"]
    version = str(doc.get("asset", {}).get("version", ""))
    if not version.startswith("2."):
        errors.append(f"glTF version '{version}', expected 2.x")
    for buf in doc.get("buffers", []) or []:
        uri = buf.get("uri", "")
        if not isinstance(uri, str) or uri == "":
            continue
        if uri.startswith("data:"):
            continue
        if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://", uri) or uri.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", uri):
            errors.append(f"glTF buffer URI is not relative: {uri}")
            continue
        target = (path.parent / uri).resolve()
        try:
            target.relative_to(path.parent.resolve())
        except ValueError:
            errors.append(f"glTF buffer URI escapes its folder: {uri}")
            continue
        if not target.is_file():
            errors.append(f"glTF buffer missing: {uri}")
    return errors


def _check_text_source(path: Path, suffix: str) -> list[str]:
    raw = path.read_bytes()
    if raw[:3] == b"\xef\xbb\xbf":
        return ["UTF-8 BOM is not allowed"]
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return [f"not valid UTF-8: {exc}"]
    if suffix == ".json":
        try:
            json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError as exc:
            return [f"invalid JSON: {exc}"]
    elif suffix == ".csv":
        if not raw.strip():
            return ["empty CSV"]
    return []


def validate_asset(asset, root: Path, seen_ids: set, seen_paths: set) -> list[str]:
    errors: list[str] = []
    if not isinstance(asset, dict):
        return ["asset entry is not an object"]
    aid = asset.get("id")
    label = aid if _nonempty_str(aid) else "<no id>"

    missing = sorted(f for f in REQUIRED_FIELDS if f not in asset)
    if missing:
        errors.append(f"missing required field(s): {', '.join(missing)}")

    if not _nonempty_str(aid) or not ID_RE.match(aid):
        errors.append("id must be ASCII alphanumeric/underscore")
    else:
        if aid.upper().startswith("LXJ") or "LXJ" in aid.upper() or "REPLICA" in aid.upper():
            errors.append(f"id '{aid}' uses a legacy/banned prefix")
        if aid in seen_ids:
            errors.append(f"duplicate id '{aid}'")
        seen_ids.add(aid)

    kind = asset.get("kind")
    if kind not in KINDS:
        errors.append(f"unknown kind '{kind}'")

    importer = asset.get("importer")
    if importer not in IMPORTERS:
        errors.append(f"unknown importer '{importer}'")

    origin = asset.get("origin")
    if origin not in ORIGINS:
        errors.append(f"origin '{origin}' not allowed (ripped/extracted are rejected)")
    status = asset.get("replace_status")
    if status not in REPLACE_STATUSES:
        errors.append(f"replace_status '{status}' not allowed")
    if origin == "original_placeholder" and status != "placeholder":
        errors.append("original_placeholder must carry replace_status 'placeholder'")

    ue_path = asset.get("ue_path")
    if not _nonempty_str(ue_path):
        errors.append("ue_path empty")
    else:
        if not ue_path.startswith("/Game/NewClient/") or "/../" in ue_path or ue_path.startswith("/Game/Replica"):
            errors.append(f"ue_path '{ue_path}' outside /Game/NewClient/")
        if _nonempty_str(aid) and ue_path.rsplit("/", 1)[-1] != aid:
            errors.append("ue_path leaf must equal asset id")
        if ue_path in seen_paths:
            errors.append(f"duplicate ue_path '{ue_path}'")
        seen_paths.add(ue_path)

    lic = asset.get("license")
    if not isinstance(lic, dict):
        errors.append("license must be an object")
    else:
        for key in ("code", "holder", "proof"):
            if not _nonempty_str(lic.get(key)):
                errors.append(f"license.{key} missing/empty")
        proof_path = _inside(root, lic.get("proof", "")) if _nonempty_str(lic.get("proof")) else None
        if proof_path is None:
            errors.append("license.proof path invalid/outside project")
        elif not proof_path.is_file():
            errors.append(f"license.proof file not found: {lic.get('proof')}")
        if origin in ("purchased", "cc0"):
            url = lic.get("source_url", "")
            if not _nonempty_str(url) or not url.startswith(("http://", "https://")):
                errors.append(f"origin '{origin}' requires an http(s) license.source_url")

    notes = asset.get("notes")
    if notes is not None and not isinstance(notes, str):
        errors.append("notes must be a string")

    source = asset.get("source")
    src_path = _inside(root, source) if _nonempty_str(source) else None
    if src_path is None:
        errors.append("source path missing/absolute/outside project")
        return errors
    if not src_path.is_file():
        errors.append(f"source file not found: {source}")
        return errors

    suffix = src_path.suffix.lower()
    allowed_exts = SOURCE_EXTS.get(kind) if kind in SOURCE_EXTS else None
    if allowed_exts is not None and suffix not in allowed_exts:
        errors.append(f"source extension '{suffix}' not allowed for kind '{kind}'")

    sha = asset.get("source_sha256")
    if not _nonempty_str(sha) or not HEX64_RE.match(sha):
        errors.append("source_sha256 must be 64 hex chars")
    else:
        actual = hashlib.sha256(src_path.read_bytes()).hexdigest()
        if sha.lower() != actual:
            errors.append(f"sha256 mismatch: manifest {sha[:12]}… actual {actual[:12]}…")

    if suffix == ".png":
        errors.extend(_check_png(src_path))
    elif suffix == ".wav":
        errors.extend(_check_wav(src_path))
    elif suffix in (".gltf", ".glb"):
        errors.extend(_check_gltf(src_path))
    elif suffix in (".json", ".csv"):
        errors.extend(_check_text_source(src_path, suffix))

    return [f"[{label}] {e}" for e in errors]


def validate_manifest(manifest: object, root: Path) -> tuple[int, list[str]]:
    errors: list[str] = []
    if not isinstance(manifest, dict):
        return 0, ["manifest root must be a JSON object"]
    if manifest.get("schema_version") != 1:
        errors.append(f"schema_version must be 1 (got {manifest.get('schema_version')!r})")
    assets = manifest.get("assets")
    if not isinstance(assets, list):
        return 0, ["'assets' must be a list"]
    seen_ids: set = set()
    seen_paths: set = set()
    for asset in assets:
        errors.extend(validate_asset(asset, root, seen_ids, seen_paths))
    return len(assets), errors


# --------------------------------------------------------------------------- self-test

def _make_png(path: Path, width: int, height: int) -> None:
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    chunk = struct.pack(">I", len(ihdr)) + b"IHDR" + ihdr + struct.pack(">I", binascii.crc32(b"IHDR" + ihdr) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk)


def _make_wav(path: Path, framerate: int = 48000) -> None:
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(framerate)
        wav.writeframes(struct.pack("<h", 0) * 480)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _base_asset(root: Path, source: Path, **overrides) -> dict:
    asset = {
        "id": "SK_NXJ_Player",
        "kind": "skeletal_mesh",
        "source": str(source.relative_to(root)).replace("\\", "/"),
        "source_sha256": _sha(source),
        "ue_path": "/Game/NewClient/Characters/SK_NXJ_Player",
        "importer": "interchange_gltf",
        "license": {
            "code": "ORIGINAL-OWNED",
            "holder": "LingXuJie project owner",
            "source_url": "",
            "proof": "SourceArt/NewClient/Licenses/player.txt",
        },
        "origin": "original",
        "replace_status": "placeholder",
        "notes": "self-test fixture",
    }
    asset.update(overrides)
    return asset


def self_test() -> int:
    negatives_passed = 0
    negatives_total = 0
    with tempfile.TemporaryDirectory(prefix="newclient_selftest_") as tmp:
        root = Path(tmp)
        src_dir = root / "SourceArt" / "NewClient" / "Characters"
        src_dir.mkdir(parents=True)
        (root / "SourceArt" / "NewClient" / "Licenses").mkdir(parents=True)
        (root / "SourceArt" / "NewClient" / "Licenses" / "player.txt").write_text("original work\n", encoding="utf-8")

        gltf = src_dir / "player.gltf"
        (src_dir / "player.bin").write_bytes(b"\x00" * 12)
        gltf.write_text(json.dumps({
            "asset": {"version": "2.0"},
            "buffers": [{"uri": "player.bin", "byteLength": 12}],
            "nodes": [],
        }), encoding="utf-8")

        png_ok = src_dir / "player.png"
        _make_png(png_ok, 1024, 1024)
        png_big = src_dir / "player_big.png"
        _make_png(png_big, 4096, 2048)
        wav = src_dir / "hit.wav"
        _make_wav(wav)

        # Positive: one valid asset passes cleanly.
        manifest_pos = {"schema_version": 1, "assets": [_base_asset(root, gltf)]}
        n, errs = validate_manifest(manifest_pos, root)
        positive_ok = (n == 1 and not errs)
        if not positive_ok:
            print("SELF-TEST positive FAILED:")
            for e in errs:
                print("   ", e)

        cases: list[tuple[str, dict]] = []
        # N1 missing license.code
        a = _base_asset(root, gltf)
        a["license"].pop("code")
        cases.append(("missing license.code", a))
        # N2 origin ripped rejected
        cases.append(("origin ripped", _base_asset(root, gltf, origin="ripped")))
        # N3 texture over 2K
        cases.append(("png 4096x2048", _base_asset(root, png_big, id="T_NXJ_Player_BaseColor", kind="texture",
                                                   ue_path="/Game/NewClient/Characters/T_NXJ_Player_BaseColor",
                                                   importer="texture_factory")))
        # N4 old format source extension
        old = src_dir / "player.chx"
        old.write_bytes(b"CHX\x00legacy")
        cases.append(("legacy .chx source", _base_asset(root, old)))
        # N5 sha256 mismatch
        cases.append(("sha256 mismatch", _base_asset(root, gltf, source_sha256="0" * 64)))
        # N6 ue_path outside /Game/NewClient/
        cases.append(("ue_path outside namespace", _base_asset(root, gltf, ue_path="/Game/Replica/Characters/SK_NXJ_Player")))
        # N7 legacy LXJ prefix in id
        cases.append(("legacy LXJ id", _base_asset(root, gltf, id="LXJ_Player")))

        for name, asset in cases:
            negatives_total += 1
            _, errs = validate_manifest({"schema_version": 1, "assets": [asset]}, root)
            if errs:
                negatives_passed += 1
            else:
                print(f"SELF-TEST negative NOT rejected: {name}")

        # Extra sanity: valid wav passes (keeps fixture honest, not counted as negative).
        wav_asset = _base_asset(root, wav, id="SFX_NXJ_Hit", kind="sound",
                                ue_path="/Game/NewClient/Audio/SFX_NXJ_Hit", importer="sound_factory")
        _, werrs = validate_manifest({"schema_version": 1, "assets": [wav_asset]}, root)
        if werrs:
            print("SELF-TEST wav positive FAILED:")
            for e in werrs:
                print("   ", e)
            positive_ok = False

    ok = positive_ok and negatives_passed == negatives_total
    print(f"NEWCLIENT SELF-TEST: {'PASS' if ok else 'FAIL'} (positive {1 if positive_ok else 0} + negative {negatives_passed}/{negatives_total})")
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="New-client manifest/source validator")
    parser.add_argument("--self-test", action="store_true", help="run built-in positive + negative fixtures")
    parser.add_argument("--manifest", default=DEFAULT_MANIFEST, help="manifest path relative to project root")
    parser.add_argument("--root", default=str(PROJECT_ROOT), help="project root (default: repo root)")
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    root = Path(args.root).resolve()
    manifest_path = root / args.manifest
    if not manifest_path.is_file():
        print(f"NEWCLIENT SOURCES: FAIL (manifest not found: {args.manifest})")
        return 1
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"NEWCLIENT SOURCES: FAIL (manifest unreadable: {exc})")
        return 1
    count, errors = validate_manifest(manifest, root)
    if errors:
        print(f"NEWCLIENT SOURCES: FAIL ({len(errors)} error(s) in {count} assets)")
        for e in errors:
            print("  -", e)
        return 1
    print(f"NEWCLIENT SOURCES: PASS ({count} assets)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
