"""Read-only probe for the installed 2026 client PAK files (owner directive m00148, DECISIONS D38).

Purpose: when the fixed source CN2025 lacks an asset, read the installed 2026 PAK read-only,
compare entries, and record provenance (PAK path, entry name, sizes, SHA-256, version).

Rules enforced here:
  * The source PAK is opened ONLY with mode "rb"; nothing is ever written next to it.
  * A PermissionError / OSError is reported as BLOCKED (exit 3) and never worked around.
  * The container layout is the same one documented for CN2025 (92-byte header, 32-byte record
    headers, exact EOF).  The 2026 files are validated against it; a layout mismatch is reported
    as a format error rather than guessed around.

Usage:
  py Tools/read_2026_pak.py --pak "C:/MoyoI/<dir>/Map.pak" --match "103.*" --out report.json
  py Tools/read_2026_pak.py --pak <Map.pak> --match "103.stm" --extract Saved/AgentScratch/pak2026
"""

from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import os
import struct
import sys
from pathlib import Path

PACK_HEADER_SIZE = 92
RECORD_HEADER_SIZE = 32
MAX_NAME_BYTES = 4096
VERSION_FILE = "MHVerInfo.ver"


class PakFormatError(ValueError):
    pass


def decode_name(raw: bytes) -> tuple[str, str]:
    if all(byte < 0x80 for byte in raw):
        return raw.decode("ascii"), "ascii"
    try:
        return raw.decode("cp949"), "cp949"
    except UnicodeDecodeError as exc:
        raise PakFormatError("PAK name is neither ASCII nor CP949: " + raw.hex()) from exc


def hash_stream(handle, size: int) -> str:
    digest = hashlib.sha256()
    remaining = size
    while remaining:
        chunk = handle.read(min(1024 * 1024, remaining))
        if not chunk:
            raise PakFormatError("unexpected EOF inside payload")
        digest.update(chunk)
        remaining -= len(chunk)
    return digest.hexdigest()


def hash_whole_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(4 * 1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def scan(path: Path, want_payload_hash_for) -> tuple[dict, list[dict]]:
    file_size = path.stat().st_size
    entries: list[dict] = []
    with path.open("rb") as handle:
        header = handle.read(PACK_HEADER_SIZE)
        if len(header) != PACK_HEADER_SIZE:
            raise PakFormatError("truncated pack header")
        version, declared_count = struct.unpack_from("<II", header)
        if version != 1:
            raise PakFormatError(f"unsupported pack header version {version}")
        if any(header[8:]):
            raise PakFormatError("nonzero reserved pack-header bytes")
        for index in range(declared_count):
            offset = handle.tell()
            raw_header = handle.read(RECORD_HEADER_SIZE)
            if len(raw_header) != RECORD_HEADER_SIZE:
                raise PakFormatError(f"@{offset}: truncated record header")
            record_size, payload_size, name_length, record_offset = struct.unpack_from(
                "<IIII", raw_header
            )
            if record_offset != offset:
                raise PakFormatError(f"@{offset}: stored offset {record_offset} != actual")
            if any(raw_header[16:]):
                raise PakFormatError(f"@{offset}: nonzero reserved record bytes")
            if name_length > MAX_NAME_BYTES:
                raise PakFormatError(f"@{offset}: implausible name length {name_length}")
            expected = RECORD_HEADER_SIZE + name_length + 1 + payload_size
            if record_size != expected:
                raise PakFormatError(
                    f"@{offset}: record size {record_size} != {expected}"
                )
            if offset + record_size > file_size:
                raise PakFormatError(f"@{offset}: record exceeds EOF")
            raw_name = handle.read(name_length)
            if len(raw_name) != name_length or handle.read(1) != b"\0":
                raise PakFormatError(f"@{offset}: unterminated/truncated name")
            if b"\0" in raw_name:
                raise PakFormatError(f"@{offset}: embedded NUL in name")
            name, encoding = decode_name(raw_name)
            data_offset = handle.tell()
            entry = {
                "index": index,
                "name": name,
                "name_raw_hex": raw_name.hex(),
                "name_encoding": encoding,
                "record_offset": offset,
                "record_size": record_size,
                "payload_offset": data_offset,
                "payload_size": payload_size,
            }
            if want_payload_hash_for(name) or Path(name).name.casefold() == VERSION_FILE.casefold():
                entry["payload_sha256"] = hash_stream(handle, payload_size)
            else:
                handle.seek(offset + record_size)
            if handle.tell() != offset + record_size:
                raise PakFormatError(f"@{offset}: payload boundary mismatch")
            entries.append(entry)
        end = handle.tell()
    if end != file_size:
        raise PakFormatError(f"{file_size - end} trailing bytes after declared records")
    meta = {
        "size": file_size,
        "header_version": version,
        "declared_entries": declared_count,
        "scanned_entries": len(entries),
    }
    return meta, entries


def safe_rel(name: str) -> Path:
    parts = [p for p in name.replace("\\", "/").split("/") if p not in ("", ".", "..")]
    if not parts:
        raise PakFormatError("empty extraction name")
    return Path(*parts)


def main() -> int:
    ap = argparse.ArgumentParser(description="Read-only 2026 PAK probe")
    ap.add_argument("--pak", required=True)
    ap.add_argument("--match", action="append", default=[],
                    help="case-insensitive glob on full entry name; repeatable")
    ap.add_argument("--extract", default=None,
                    help="write matched payload copies under this directory")
    ap.add_argument("--out", default=None, help="JSON report path")
    args = ap.parse_args()

    pak = Path(args.pak)
    report: dict = {
        "tool": "Tools/read_2026_pak.py",
        "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "pak": str(pak),
        "access": "read-only",
    }
    patterns = [p.casefold() for p in args.match]

    def matches(name: str) -> bool:
        if not patterns:
            return True
        low = name.casefold()
        return any(fnmatch.fnmatchcase(low, pat) for pat in patterns)

    try:
        report["size"] = pak.stat().st_size
        report["mtime_utc"] = dt.datetime.fromtimestamp(
            pak.stat().st_mtime, dt.timezone.utc
        ).isoformat(timespec="seconds")
        report["pak_sha256"] = hash_whole_file(pak)
        meta, entries = scan(pak, matches)
        report["container"] = meta
        found = [e for e in entries if matches(e["name"])]
        report["matched_count"] = len(found)
        report["matched_bytes"] = sum(e["payload_size"] for e in found)
        ver = next((e for e in entries
                    if Path(e["name"]).name.casefold() == VERSION_FILE.casefold()), None)
        report["version_entry"] = ver
        report["entries"] = found
        if ver is not None:
            with pak.open("rb") as handle:
                handle.seek(ver["payload_offset"])
                raw = handle.read(ver["payload_size"])
            report["version_text"] = raw.decode("ascii", errors="replace").strip("\r\n\x00 ")
        if args.extract:
            out_root = Path(args.extract)
            out_root.mkdir(parents=True, exist_ok=True)
            written = []
            with pak.open("rb") as handle:
                for e in found:
                    target = out_root / safe_rel(e["name"])
                    target.parent.mkdir(parents=True, exist_ok=True)
                    handle.seek(e["payload_offset"])
                    data = handle.read(e["payload_size"])
                    digest = hashlib.sha256(data).hexdigest()
                    if digest != e.get("payload_sha256"):
                        raise PakFormatError(f"extracted bytes differ for {e['name']}")
                    target.write_bytes(data)
                    written.append(str(target))
            report["extracted"] = written
    except PermissionError as exc:
        report["result"] = "BLOCKED"
        report["error"] = f"PermissionError: {exc}"
        print(f"PAK_BLOCKED: {pak} PermissionError {exc}")
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        return 3
    except (FileNotFoundError, OSError) as exc:
        report["result"] = "ERROR"
        report["error"] = f"{type(exc).__name__}: {exc}"
        print(f"PAK_ERROR: {pak} {type(exc).__name__}: {exc}")
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        return 2
    except PakFormatError as exc:
        report["result"] = "FORMAT_ERROR"
        report["error"] = str(exc)
        print(f"PAK_FORMAT_ERROR: {pak} {exc}")
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        return 4

    report["result"] = "OK"
    print(f"PAK: {pak}")
    print(f"SHA256: {report['pak_sha256']}  size={report['size']}")
    print(f"ENTRIES: declared={meta['declared_entries']} matched={report['matched_count']} "
          f"matched_bytes={report['matched_bytes']}")
    if report.get("version_text") is not None:
        print(f"VERSION: {report['version_text']}")
    for e in found[:80]:
        print(f"  [{e['index']}] {e['name']}  payload={e['payload_size']}  "
              f"sha256={e.get('payload_sha256', '-')}")
    if len(found) > 80:
        print(f"  ... {len(found) - 80} more")
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"REPORT: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
