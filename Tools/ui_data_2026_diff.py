"""2026 vs 2025 UI text / path / atlas files used by the front-end panels (LXJ-756).

Files (read-only, both client trees):
    Image/image_msg.bin   UI message table  id -> text        (GBK decoded; research mhfile_codec)
    Image/image_path.bin  image index -> path                 (UTF-8 decoded; research mhfile_codec)
    Image/2D/1.tif        T_CharMakeAtlas source (1024x1024 RGBA8 uncompressed TIFF)
    Image/2D/6.tif        page 201 atlas / T_LoginCheckbox source (1024x1024 RGBA8 uncompressed TIFF)

Comparison only: id sets / changed values / pixel diff statistics (differing pixel count, fraction,
sum of absolute channel diffs, mean abs channel diff, max channel-sum diff, bbox).  No semantics are
assigned and no asset is re-extracted (re-taking from 2026 is a later card).

Output ledger: Assets/OriginalClient/manifests/ui-data-2026-diff.json

    py Tools/ui_data_2026_diff.py --write    # decode/compare and write the ledger
    py Tools/ui_data_2026_diff.py --check    # rebuild in memory and compare with the ledger (default)

Expected PASS line:
    UI_DATA_2026: PASS msg_ids=1422->1939 msg_changed=18 path_ids=243->288 path_changed=4 tif_diff_px=1.tif:154778,6.tif:45562
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "Assets" / "OriginalClient" / "manifests" / "ui-data-2026-diff.json"
RESEARCH = Path(os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study"))
RESEARCH_TOOLS = RESEARCH / "Tools"
DIR_2025 = Path(os.environ.get("MOXIANG_STUDY") or str(RESEARCH)) / "client"
DIR_2026 = Path(os.environ.get("LXJ_LIVE_INSTALL") or r"C:\MoyoI\新墨香")
SCHEMA_VERSION = 1

if str(RESEARCH_TOOLS) not in sys.path:
    sys.path.insert(0, str(RESEARCH_TOOLS))
import mhfile_codec as mc  # noqa: E402 - read-only decoder from the research area

# Text ids used by the three front-end layout JSONs (Assets/UI/login_ui/*.json).
FRONTEND_TEXT_IDS = [22, 23, 24, 25, 97, 170, 221, 224, 267, 471, 472, 473, 475,
                     1020, 1198, 1199, 1266, 1267, 1698]


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def decode_bin(path: Path) -> dict:
    raw = path.read_bytes()
    status, reason, info, decoded = mc.decode_record(raw)
    out = {
        "size": len(raw),
        "sha256": sha256_bytes(raw),
        "status": status,
        "version_base": info.get("version_base"),
        "type": info.get("type"),
    }
    if decoded is None:
        out["text"] = None
        out["encoding"] = None
        return out
    text = None
    encoding = None
    for enc in ("utf-8", "gbk", "cp949"):
        try:
            text = decoded.decode(enc)
            encoding = enc
            break
        except UnicodeDecodeError:
            continue
    if text is None:
        text = decoded.decode("utf-8", "replace")
        encoding = "utf-8-replace"
    out["decoded_sha256"] = sha256_bytes(decoded)
    out["decoded_bytes"] = len(decoded)
    out["encoding"] = encoding
    out["text"] = text
    return out


def parse_id_table(text: str) -> dict:
    table = {}
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) >= 2 and parts[0].strip().isdigit():
            table[int(parts[0].strip())] = parts[1].strip()
    return table


def parse_path_table(text: str) -> dict:
    table = {}
    for line in text.splitlines():
        if "\t" not in line:
            continue
        head, rest = line.split("\t", 1)
        if head.strip().isdigit():
            table[int(head.strip())] = rest.rstrip("\r\n")
    return table


def compare_tables(a: dict, b: dict) -> dict:
    only25 = sorted(set(a) - set(b))
    only26 = sorted(set(b) - set(a))
    changed = sorted(k for k in (set(a) & set(b)) if a[k] != b[k])
    return {"only_in_2025": only25, "only_in_2026": only26, "changed_ids": changed}


def read_ifd(data: bytes) -> dict:
    if data[:4] != b"II*\x00":
        raise ValueError("not a little-endian TIFF")
    offset = struct.unpack_from("<I", data, 4)[0]
    count = struct.unpack_from("<H", data, offset)[0]
    tags = {}
    for index in range(count):
        entry = offset + 2 + index * 12
        tag, kind, n = struct.unpack_from("<HHI", data, entry)
        if kind == 3:
            start = entry + 8 if n * 2 <= 4 else struct.unpack_from("<I", data, entry + 8)[0]
            values = struct.unpack_from("<%dH" % n, data, start)
        elif kind == 4:
            start = entry + 8 if n * 4 <= 4 else struct.unpack_from("<I", data, entry + 8)[0]
            values = struct.unpack_from("<%dI" % n, data, start)
        else:
            continue
        tags[tag] = values[0] if n == 1 else values
    return tags


def load_tif(path: Path) -> dict:
    data = path.read_bytes()
    tags = read_ifd(data)
    width, height = tags.get(256), tags.get(257)
    bits, compression, samples, planar = (tags.get(258), tags.get(259), tags.get(277), tags.get(284))
    offsets, counts = tags.get(273), tags.get(279)
    if not isinstance(offsets, int):
        offsets, counts = offsets[0], counts[0]
    if bits != (8, 8, 8, 8) or samples != 4 or compression != 1 or planar != 1:
        raise ValueError("unexpected TIFF layout bits=%s samples=%s comp=%s planar=%s"
                         % (bits, samples, compression, planar))
    if counts != width * height * 4:
        raise ValueError("TIFF strip size %s != %dx%dx4" % (counts, width, height))
    rgba = data[offsets:offsets + counts]
    if len(rgba) != counts:
        raise ValueError("TIFF strip truncated")
    return {"size": len(data), "sha256": sha256_bytes(data), "width": width, "height": height,
            "rgba": rgba}


def compare_tifs(a: dict, b: dict) -> dict:
    if (a["width"], a["height"]) != (b["width"], b["height"]):
        raise ValueError("TIFF dims differ")
    w = a["width"]
    n = min(len(a["rgba"]), len(b["rgba"]))
    diff = 0
    total = 0
    mx = 0
    x0 = y0 = 10 ** 9
    x1 = y1 = -1
    ra, rb = a["rgba"], b["rgba"]
    for i in range(0, n, 4):
        pa = ra[i:i + 4]
        pb = rb[i:i + 4]
        if pa != pb:
            diff += 1
            d = abs(pa[0] - pb[0]) + abs(pa[1] - pb[1]) + abs(pa[2] - pb[2]) + abs(pa[3] - pb[3])
            total += d
            if d > mx:
                mx = d
            p = i // 4
            x = p % w
            y = p // w
            if x < x0:
                x0 = x
            if x > x1:
                x1 = x
            if y < y0:
                y0 = y
            if y > y1:
                y1 = y
    pixels_total = n // 4
    return {
        "width": w, "height": a["height"],
        "pixels_total": pixels_total,
        "pixels_differing": diff,
        "fraction_differing": round(diff / float(pixels_total), 4) if pixels_total else 0.0,
        "sum_abs_channel_diff": total,
        "mean_abs_channel_diff": round(total / (4.0 * diff), 2) if diff else 0.0,
        "max_channel_sum_diff": mx,
        "diff_bbox": [x0, y0, x1, y1] if diff else None,
    }


def build_ledger() -> dict:
    out_files = {}
    # --- image_msg.bin -------------------------------------------------------------
    msg = {}
    sides = {}
    for tag, d in (("2025", DIR_2025), ("2026", DIR_2026)):
        sides[tag] = decode_bin(d / "Image" / "image_msg.bin")
    a = parse_id_table(sides["2025"]["text"])
    b = parse_id_table(sides["2026"]["text"])
    cmp = compare_tables(a, b)
    fe = []
    for tid in FRONTEND_TEXT_IDS:
        va, vb = a.get(tid), b.get(tid)
        if va is None and vb is None:
            status = "missing"
        elif va == vb:
            status = "same"
        elif va is None:
            status = "only_2026"
        elif vb is None:
            status = "only_2025"
        else:
            status = "changed"
        fe.append({"id": tid, "text_2025": va, "text_2026": vb, "status": status})
    msg.update({
        "path": "Image/image_msg.bin",
        "size_2025": sides["2025"]["size"], "size_2026": sides["2026"]["size"],
        "sha256_2025": sides["2025"]["sha256"], "sha256_2026": sides["2026"]["sha256"],
        "decoded_sha256_2025": sides["2025"].get("decoded_sha256"),
        "decoded_sha256_2026": sides["2026"].get("decoded_sha256"),
        "version_base_2025": sides["2025"]["version_base"], "version_base_2026": sides["2026"]["version_base"],
        "encoding_2025": sides["2025"]["encoding"], "encoding_2026": sides["2026"]["encoding"],
        "ids_2025": len(a), "ids_2026": len(b),
        "only_in_2025": len(cmp["only_in_2025"]), "only_in_2026": len(cmp["only_in_2026"]),
        "changed": len(cmp["changed_ids"]),
        "only_in_2026_ids": cmp["only_in_2026"],
        "changed_entries": [{"id": k, "text_2025": a[k], "text_2026": b[k]} for k in cmp["changed_ids"]],
        "frontend_text_ids": fe,
        "frontend_same": sum(1 for r in fe if r["status"] == "same"),
        "frontend_only_2026": sum(1 for r in fe if r["status"] == "only_2026"),
        "frontend_changed": sum(1 for r in fe if r["status"] == "changed"),
    })
    out_files["image_msg.bin"] = msg

    # --- image_path.bin ------------------------------------------------------------
    psides = {}
    for tag, d in (("2025", DIR_2025), ("2026", DIR_2026)):
        psides[tag] = decode_bin(d / "Image" / "image_path.bin")
    pa = parse_path_table(psides["2025"]["text"])
    pb = parse_path_table(psides["2026"]["text"])
    pcmp = compare_tables(pa, pb)
    path_row = {
        "path": "Image/image_path.bin",
        "size_2025": psides["2025"]["size"], "size_2026": psides["2026"]["size"],
        "sha256_2025": psides["2025"]["sha256"], "sha256_2026": psides["2026"]["sha256"],
        "decoded_sha256_2025": psides["2025"].get("decoded_sha256"),
        "decoded_sha256_2026": psides["2026"].get("decoded_sha256"),
        "version_base_2025": psides["2025"]["version_base"], "version_base_2026": psides["2026"]["version_base"],
        "encoding_2025": psides["2025"]["encoding"], "encoding_2026": psides["2026"]["encoding"],
        "ids_2025": len(pa), "ids_2026": len(pb),
        "only_in_2025": len(pcmp["only_in_2025"]), "only_in_2026": len(pcmp["only_in_2026"]),
        "changed": len(pcmp["changed_ids"]),
        "only_in_2026_ids": pcmp["only_in_2026"],
        "changed_entries": [{"id": k, "value_2025": pa[k], "value_2026": pb[k]}
                            for k in pcmp["changed_ids"]],
        "index_201": {"line_2025": pa.get(201), "line_2026": pb.get(201)},
    }
    out_files["image_path.bin"] = path_row

    # --- TIFF atlases -------------------------------------------------------------
    tif_stats = {}
    for name in ("1.tif", "6.tif"):
        ta = load_tif(DIR_2025 / "Image" / "2D" / name)
        tb = load_tif(DIR_2026 / "Image" / "2D" / name)
        stats = compare_tifs(ta, tb)
        stats.update({
            "size_2025": ta["size"], "size_2026": tb["size"],
            "sha256_2025": ta["sha256"], "sha256_2026": tb["sha256"],
        })
        tif_stats[name] = stats
        out_files[name] = stats

    totals = {
        "msg_ids_2025": msg["ids_2025"], "msg_ids_2026": msg["ids_2026"],
        "msg_changed": msg["changed"], "msg_only_2026": msg["only_in_2026"],
        "path_ids_2025": path_row["ids_2025"], "path_ids_2026": path_row["ids_2026"],
        "path_changed": path_row["changed"], "path_only_2026": path_row["only_in_2026"],
        "tif_diff_px": {"1.tif": tif_stats["1.tif"]["pixels_differing"],
                        "6.tif": tif_stats["6.tif"]["pixels_differing"]},
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "tool": "Tools/ui_data_2026_diff.py",
        "scope": "2026 vs 2025 front-end UI text/path/atlas files (Image/image_msg.bin, Image/image_path.bin, Image/2D/1.tif, Image/2D/6.tif): id sets, changed values, pixel diff statistics; read-only",
        "evidence_level": "static_extract",
        "sources": {
            "dir_2025": str(DIR_2025), "dir_2026": str(DIR_2026),
            "decoder": "moxiang-study/Tools/mhfile_codec.py (read-only import)",
        },
        "frontend_text_ids": FRONTEND_TEXT_IDS,
        "totals": totals,
        "files": out_files,
    }


def pass_line(ledger: dict) -> str:
    t = ledger.get("totals") or {}
    tp = t.get("tif_diff_px") or {}
    return ("UI_DATA_2026: PASS msg_ids=%s->%s msg_changed=%s path_ids=%s->%s path_changed=%s tif_diff_px=1.tif:%s,6.tif:%s"
            % (t.get("msg_ids_2025"), t.get("msg_ids_2026"), t.get("msg_changed"),
               t.get("path_ids_2025"), t.get("path_ids_2026"), t.get("path_changed"),
               tp.get("1.tif"), tp.get("6.tif")))


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true", help="decode/compare and write the ledger")
    parser.add_argument("--check", action="store_true", help="compare a fresh run with the ledger (default)")
    args = parser.parse_args(argv)

    fresh = build_ledger()
    if args.write:
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with open(LEDGER, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(fresh, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        print("UI_DATA_2026: WROTE %s" % LEDGER.relative_to(ROOT).as_posix())
    elif LEDGER.exists():
        recorded = json.loads(LEDGER.read_text(encoding="utf-8-sig"))
        if recorded != fresh:
            print("PROBLEM: ledger differs from a fresh run (run --write)")
            for key in sorted(set(recorded) | set(fresh)):
                if recorded.get(key) != fresh.get(key):
                    print("  differs: %s" % key)
            print("UI_DATA_2026: FAIL (ledger drift)")
            return 1
    else:
        print("PROBLEM: missing %s (run --write)" % LEDGER.relative_to(ROOT))
        print("UI_DATA_2026: FAIL (missing ledger)")
        return 1
    print(pass_line(fresh))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
