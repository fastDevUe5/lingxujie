#!/usr/bin/env python
"""LXJ-764: apply the 2026 UI data (D41) for the front-end panels and record the facts.

Decides and applies the 2026 re-extraction for the four UI data files LXJ-756 compared:

  * Image/2D/1.tif   -> T_CharMakeAtlas source: APPLIED.  The 2026 atlas differs from 2025 only in
                        the ALPHA channel inside the rects the implementation uses (dialog plates
                        alpha 179 -> 195, a few corner pixels -> 0); RGB is identical.  --write
                        writes Assets/UI/char_make/T_CharMakeAtlas.png from the 2026 TIFF.
  * Image/2D/6.tif   -> T_LoginCheckbox source: UNCHANGED.  The used crop (751,0)-(769,36) is
                        byte-identical in 2026 (the 6.tif diffs are in other rows).
  * Image/image_msg.bin  -> texts: NO CHANGE NEEDED.  The 35 ids the implemented panels use are
                        identical in 2025/2026 except 1698 (only_2026, already taken from the 2026
                        file by prepare_login_ui_n3.py); the 18 changed ids and the other new ids
                        are not referenced by the implementation.
  * Image/image_path.bin -> NO CHANGE NEEDED.  Index 201 (page 201 -> ./image/2D/6.tif) is the same
                        line on both sides; the 6 changed rows (mall/title images) are unused.

Read-only on both clients (2025: moxiang-study/client, 2026: C:\\MoyoI\\新墨香 via LXJ_LIVE_INSTALL).
Outputs: Assets/UI/char_make/T_CharMakeAtlas.png (binary, not committed) and the ledger
Assets/OriginalClient/manifests/ui-atlas-2026-apply.json.

    py Tools/ui_atlas_2026_apply.py --write   # write the 2026 PNG + ledger
    py Tools/ui_atlas_2026_apply.py --check   # recompute; on-disk PNG and ledger must match

Expected PASS line:
    UI_ATLAS_2026_APPLY: PASS tif1=applied png_sha=d3ee52fa2d8f tif6=unchanged checkbox=3cf6b69d6afd msg_used=35 used_changed=0 path201=same
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "Tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import prepare_charmake_atlas as PCA  # noqa: E402 - read_ifd / png_rgba (the PNG writer of LXJ-500)
import replica_texture_png as RTP  # noqa: E402 - png_decode for the on-disk checkbox PNG
import ui_data_2026_diff as U  # noqa: E402 - client paths, TIFF loader, table decoders

LEDGER = ROOT / "Assets" / "OriginalClient" / "manifests" / "ui-atlas-2026-apply.json"
ATLAS_PNG = ROOT / "Assets" / "UI" / "char_make" / "T_CharMakeAtlas.png"
CHECKBOX_PNG = ROOT / "Assets" / "UI" / "login_ui" / "T_LoginCheckbox.png"
DIR_2025 = U.DIR_2025
DIR_2026 = U.DIR_2026
SCHEMA_VERSION = 1
ATLAS_SIZE = (1024, 1024)
CHECKBOX_RECT = (751, 0, 769, 36)

# Frozen facts (LXJ-756 ledger + LXJ-764 measurement; a mismatch is a real input change -> fail).
TIF1_SHA_2025 = "5b560d791dc7b76d40bbfd9f10c75d95e6801b67242c15b3f765c64d6b7bf04d"
TIF1_SHA_2026 = "ab650b69b58819e7e03ae12d4faa488800705f8b55c92d04fb79d5ef0f8610c8"
PNG_2025 = "d6d21c8f2a923460748ef7406c3f3097e537ea9a18e43460d47c8319350930fa"
PNG_2026 = "d3ee52fa2d8f623cc2026b248653f90c7d576191f0595499937db4f112e4a3f3"
TIF6_SHA_2025 = "47d0bd0f81214e5b1cd9a7557e89bb968a9dc02f917495b066225a509901ae6a"
TIF6_SHA_2026 = "83565e963c738965e9bffc7fb41126c1dc68d03e966a35ec1156cddd15ddd44c"
CHECKBOX_PNG_SHA = "3cf6b69d6afd14156e0a6a1ae8d0cdcd4fb5123b2b9d7991bab0f3458d74a0fa"
MSG_SHA_2025 = "bf81d0d098c7255231dd1969cbc91e6934059752c1a32cc24c62ca7b424a9af8"
MSG_SHA_2026 = "4ff1aab0ff2b848913526fc7515c96270c67971658a5ece907bc7b12af24fe3c"
MSG_CHANGED_IDS = [102, 103, 104, 105, 106, 107, 292, 867, 1204, 1354, 1355, 1356, 1357, 1358,
                   1359, 1360, 1361, 1362]
MSG_ONLY_2026 = 517
PATH_INDEX_201 = "./image/2D/6.tif\t1024\t1024\t202"

# Every T_CharMakeAtlas rect the implementation draws (FBox2D literals in LXJCreationWidget.cpp /
# LXJLoginWidget.cpp / LXJSelectWidget.cpp + the computed 22x19 leaf arrows; HelperFrameRects belong
# to T_HelperSprite and (0,0,18,18)/(0,18,18,36) to T_LoginCheckbox, so both are excluded).
USED_RECTS = [
    ("dialog_plate_creation_serverlist", 253, 0, 504, 389),
    ("creation_value_box", 882, 174, 983, 195),
    ("creation_name_box", 852, 195, 972, 216),
    ("button_n", 791, 152, 847, 171),
    ("button_h", 791, 171, 847, 190),
    ("button_p", 791, 191, 847, 209),
    ("arrow_left_n", 604, 612, 626, 631),
    ("arrow_left_h", 604, 631, 626, 650),
    ("arrow_left_p", 604, 650, 626, 669),
    ("arrow_right_n", 627, 612, 649, 631),
    ("arrow_right_h", 627, 631, 649, 650),
    ("arrow_right_p", 627, 650, 649, 669),
    ("gauge_bar", 706, 327, 813, 342),
    ("gauge_knob", 816, 330, 828, 342),
    ("helper_balloon_tail", 579, 393, 594, 409),
    ("helper_exit_n", 925, 11, 938, 24),
    ("helper_exit_h", 925, 24, 938, 37),
    ("helper_exit_p", 925, 37, 938, 50),
    ("server_header", 484, 580, 684, 600),
    ("server_row_hover", 1016, 257, 1017, 267),
    ("login_dialog_plate", 702, 0, 898, 150),
    ("top_button_n", 700, 692, 770, 713),
    ("top_button_p", 700, 734, 770, 755),
    ("numpad_digit_n", 702, 152, 739, 171),
    ("numpad_digit_h", 702, 171, 739, 190),
    ("numpad_digit_p", 702, 190, 739, 209),
    ("wide_button_n", 702, 209, 777, 227),
    ("wide_button_h", 702, 228, 777, 246),
    ("wide_button_p", 702, 249, 777, 267),
    ("close_h", 899, 113, 920, 132),
    ("close_n", 899, 133, 920, 152),
    ("close_p", 920, 113, 941, 132),
    ("pwd_plate_top", 505, 0, 701, 110),
    ("pwd_plate_bottom", 505, 244, 701, 344),
    ("select_plate", 505, 0, 701, 345),
    ("select_button_n", 702, 267, 848, 286),
    ("select_button_h", 702, 286, 848, 305),
    ("select_button_p", 702, 305, 848, 324),
    ("select_header_left", 928, 88, 974, 107),
    ("select_header_right", 943, 128, 989, 147),
]

# Every image_msg id the implemented panels resolve (LXJ-756 frontend list + the ids read by
# prepare_login_ui.py / prepare_login_ui_n3.py / prepare_char_select_ui.py / prepare_ui_text.py /
# the server-list + number-pad scripts).
USED_TEXT_IDS = sorted(set(U.FRONTEND_TEXT_IDS) | {
    26, 27, 28, 29, 30, 33, 38, 41, 42, 44, 50, 51, 52, 53, 171, 173})


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def rect_diff(t25: dict, t26: dict, rect) -> dict:
    """Alpha/RGB split of the 2025 vs 2026 difference inside one used rect."""
    name, x1, y1, x2, y2 = rect
    w = t25["width"]
    a, b = t25["rgba"], t26["rgba"]
    hist = {}
    diff = rgb_diff = alpha_only = 0
    total = 0
    for y in range(y1, y2):
        row = y * w * 4
        for x in range(x1, x2):
            i = row + x * 4
            pa, pb = a[i:i + 4], b[i:i + 4]
            if pa == pb:
                continue
            diff += 1
            da = pb[3] - pa[3]
            hist[da] = hist.get(da, 0) + 1
            if pa[:3] != pb[:3]:
                rgb_diff += 1
            else:
                alpha_only += 1
            total += abs(pb[0] - pa[0]) + abs(pb[1] - pa[1]) + abs(pb[2] - pa[2]) + abs(da)
    top = sorted(hist.items(), key=lambda kv: (-kv[1], kv[0]))[:4]
    return {
        "name": name, "rect": [x1, y1, x2, y2], "pixels": (x2 - x1) * (y2 - y1),
        "diff_px": diff, "rgb_diff_px": rgb_diff, "alpha_only_px": alpha_only,
        "alpha_delta_top": [[d, n] for d, n in top],
        "alpha_delta_min": min(hist) if hist else 0, "alpha_delta_max": max(hist) if hist else 0,
        "mean_abs_channel_diff": round(total / (4.0 * diff), 2) if diff else 0.0,
    }


def crop_rgba(rgba: bytes, width: int, rect) -> bytes:
    x1, y1, x2, y2 = rect
    out = bytearray()
    for y in range(y1, y2):
        start = (y * width + x1) * 4
        out += rgba[start:start + (x2 - x1) * 4]
    return bytes(out)


def build_ledger() -> dict:
    # ---- 1.tif -> T_CharMakeAtlas ------------------------------------------------
    t25 = U.load_tif(DIR_2025 / "Image" / "2D" / "1.tif")
    t26 = U.load_tif(DIR_2026 / "Image" / "2D" / "1.tif")
    if (t25["width"], t25["height"]) != ATLAS_SIZE or (t26["width"], t26["height"]) != ATLAS_SIZE:
        raise ValueError("1.tif dims differ from 1024x1024")
    if t25["sha256"] != TIF1_SHA_2025 or t26["sha256"] != TIF1_SHA_2026:
        raise ValueError("1.tif sha changed (2025 %s / 2026 %s)" % (t25["sha256"], t26["sha256"]))
    png25 = PCA.png_rgba(ATLAS_SIZE[0], ATLAS_SIZE[1], t25["rgba"])
    png26 = PCA.png_rgba(ATLAS_SIZE[0], ATLAS_SIZE[1], t26["rgba"])
    if sha256_bytes(png25) != PNG_2025 or sha256_bytes(png26) != PNG_2026:
        raise ValueError("derived PNG sha differs from the frozen values")
    rows = [rect_diff(t25, t26, r) for r in USED_RECTS]
    total = U.compare_tifs(t25, t26)
    whole_rgb = 0
    a, b = t25["rgba"], t26["rgba"]
    for i in range(0, len(a), 4):
        if a[i:i + 3] != b[i:i + 3]:
            whole_rgb += 1
    rect_facts = {
        "file": "Image/2D/1.tif",
        "sha256_2025": t25["sha256"], "sha256_2026": t26["sha256"],
        "size_2025": t25["size"], "size_2026": t26["size"],
        "pixels_differing_total": total["pixels_differing"],
        "rgb_diff_px_total": whole_rgb,
        "output": "Assets/UI/char_make/T_CharMakeAtlas.png",
        "png_sha256_2025": sha256_bytes(png25), "png_sha256_2026": sha256_bytes(png26),
        "png_bytes_2026": len(png26),
        "rgba_sha256_2025": sha256_bytes(t25["rgba"]), "rgba_sha256_2026": sha256_bytes(t26["rgba"]),
        "rgb_diff_px_used_rects": sum(r["rgb_diff_px"] for r in rows),
        "diff_px_used_rects": sum(r["diff_px"] for r in rows),
        "used_rects_sum_note": "diff_px_used_rects / rgb_diff_px_used_rects are sums over the "
                               "listed rects; the rects overlap (e.g. pwd_plate_top/bottom sit "
                               "inside select_plate), so the sums can exceed "
                               "pixels_differing_total",
        "used_rects": rows,
        "decision": "applied",
        "decision_note": "2026 1.tif re-taken for T_CharMakeAtlas: used-rect differences are "
                         "alpha-only (dialog plates alpha 179->195, a few corner pixels ->0); RGB "
                         "identical. The whole atlas is updated as one texture.",
    }

    # ---- 6.tif -> T_LoginCheckbox ------------------------------------------------
    s25 = U.load_tif(DIR_2025 / "Image" / "2D" / "6.tif")
    s26 = U.load_tif(DIR_2026 / "Image" / "2D" / "6.tif")
    if s25["sha256"] != TIF6_SHA_2025 or s26["sha256"] != TIF6_SHA_2026:
        raise ValueError("6.tif sha changed")
    crop25 = crop_rgba(s25["rgba"], s25["width"], CHECKBOX_RECT)
    crop26 = crop_rgba(s26["rgba"], s26["width"], CHECKBOX_RECT)
    disk_rgba = None
    if CHECKBOX_PNG.exists():
        w, h, disk_rgba = RTP.png_decode(CHECKBOX_PNG.read_bytes())
        if (w, h) != (18, 36):
            raise ValueError("T_LoginCheckbox.png is not 18x36")
    checkbox_facts = {
        "file": "Image/2D/6.tif",
        "sha256_2025": s25["sha256"], "sha256_2026": s26["sha256"],
        "crop_rect": list(CHECKBOX_RECT),
        "crop_rgba_sha256_2025": sha256_bytes(crop25),
        "crop_rgba_sha256_2026": sha256_bytes(crop26),
        "crop_identical_2025_2026": crop25 == crop26,
        "png": "Assets/UI/login_ui/T_LoginCheckbox.png",
        "png_sha256": CHECKBOX_PNG_SHA,
        "disk_png_matches_2026_crop": disk_rgba == crop26,
        "decision": "unchanged",
        "decision_note": "the used cell (751,0)-(769,36) is byte-identical in 2025 and 2026; the "
                         "6.tif diffs are in other rows (64-191, 832-1023), not used by the "
                         "implementation -> T_LoginCheckbox is not changed",
    }

    # ---- image_msg.bin -----------------------------------------------------------
    m25 = U.parse_id_table(U.decode_bin(DIR_2025 / "Image" / "image_msg.bin")["text"])
    m26 = U.parse_id_table(U.decode_bin(DIR_2026 / "Image" / "image_msg.bin")["text"])
    used_rows = []
    for tid in USED_TEXT_IDS:
        a, b = m25.get(tid), m26.get(tid)
        if a is None and b is None:
            status = "missing"
        elif a == b:
            status = "same"
        elif a is None:
            status = "only_2026"
        elif b is None:
            status = "only_2025"
        else:
            status = "changed"
        used_rows.append({"id": tid, "text_2026": b, "status": status})
    used_changed = [r["id"] for r in used_rows if r["status"] in ("changed", "only_2025", "missing")]
    used_only_2026 = [r["id"] for r in used_rows if r["status"] == "only_2026"]
    changed_ids = sorted(k for k in m25 if k in m26 and m25[k] != m26[k])
    msg_facts = {
        "file": "Image/image_msg.bin",
        "sha256_2025": U.decode_bin(DIR_2025 / "Image" / "image_msg.bin")["sha256"],
        "sha256_2026": U.decode_bin(DIR_2026 / "Image" / "image_msg.bin")["sha256"],
        "ids_2025": len(m25), "ids_2026": len(m26),
        "changed_ids": changed_ids, "only_in_2026_count": len(set(m26) - set(m25)),
        "used_ids": USED_TEXT_IDS, "used_count": len(USED_TEXT_IDS),
        "used_same": sum(1 for r in used_rows if r["status"] == "same"),
        "used_only_2026": used_only_2026,
        "used_changed_or_missing": used_changed,
        "used_rows": used_rows,
        "decision": "no_change_needed",
        "decision_note": "every text id the implemented panels use is identical in 2025 and 2026 "
                         "(1698 is only_2026 and already taken from the 2026 file by "
                         "prepare_login_ui_n3.py); the 18 changed ids and the other 2026-only ids "
                         "are not referenced by the implementation",
    }

    # ---- image_path.bin ----------------------------------------------------------
    p25 = U.parse_path_table(U.decode_bin(DIR_2025 / "Image" / "image_path.bin")["text"])
    p26 = U.parse_path_table(U.decode_bin(DIR_2026 / "Image" / "image_path.bin")["text"])
    p_changed = sorted(k for k in p25 if k in p26 and p25[k] != p26[k])
    path_facts = {
        "file": "Image/image_path.bin",
        "sha256_2025": U.decode_bin(DIR_2025 / "Image" / "image_path.bin")["sha256"],
        "sha256_2026": U.decode_bin(DIR_2026 / "Image" / "image_path.bin")["sha256"],
        "index_201_line_2025": p25.get(201), "index_201_line_2026": p26.get(201),
        "index_201_same": p25.get(201) == p26.get(201),
        "changed_ids": p_changed,
        "decision": "no_change_needed",
        "decision_note": "index 201 (page 201 -> ./image/2D/6.tif) is the same line on both "
                         "sides; the 6 changed rows (138/141/239-242, mall/title images) are not "
                         "referenced by the implementation",
    }

    return {
        "schema_version": SCHEMA_VERSION,
        "tool": "Tools/ui_atlas_2026_apply.py",
        "scope": "D41 2026 UI data applied to the front-end: T_CharMakeAtlas re-taken from 2026 "
                 "1.tif; 6.tif crop / image_msg used ids / image_path index 201 verified unchanged",
        "evidence_level": "static_extract",
        "sources": {
            "dir_2025": str(DIR_2025), "dir_2026": str(DIR_2026),
            "diff_ledger": "Assets/OriginalClient/manifests/ui-data-2026-diff.json (LXJ-756)",
            "decoder": "moxiang-study/Tools/mhfile_codec.py (read-only import via ui_data_2026_diff)",
        },
        "atlas_1tif": rect_facts,
        "atlas_6tif": checkbox_facts,
        "image_msg": msg_facts,
        "image_path": path_facts,
    }


def apply_2026(ledger: dict) -> int:
    t26 = U.load_tif(DIR_2026 / "Image" / "2D" / "1.tif")
    png = PCA.png_rgba(ATLAS_SIZE[0], ATLAS_SIZE[1], t26["rgba"])
    if sha256_bytes(png) != ledger["atlas_1tif"]["png_sha256_2026"]:
        print("UI_ATLAS_2026_APPLY: FAIL (2026 PNG sha mismatch)")
        return 1
    ATLAS_PNG.parent.mkdir(parents=True, exist_ok=True)
    ATLAS_PNG.write_bytes(png)
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with open(LEDGER, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(ledger, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print("UI_ATLAS_2026_APPLY: WROTE %s" % LEDGER.relative_to(ROOT).as_posix())
    print("UI_ATLAS_2026_APPLY: WROTE %s (%d bytes sha256=%s)" % (
        ATLAS_PNG.relative_to(ROOT).as_posix(), len(png), sha256_bytes(png)))
    return 0


def pass_line(ledger: dict) -> str:
    a1 = ledger["atlas_1tif"]
    a6 = ledger["atlas_6tif"]
    msg = ledger["image_msg"]
    path = ledger["image_path"]
    return ("UI_ATLAS_2026_APPLY: PASS tif1=%s png_sha=%s tif6=%s checkbox=%s msg_used=%d "
            "used_changed=%d path201=%s" % (
                a1["decision"], a1["png_sha256_2026"][:12], a6["decision"], a6["png_sha256"][:12],
                msg["used_count"], len(msg["used_changed_or_missing"]),
                "same" if path["index_201_same"] else "DIFF"))


def validate_fresh(fresh: dict) -> list:
    problems = []
    a1 = fresh["atlas_1tif"]
    a6 = fresh["atlas_6tif"]
    msg = fresh["image_msg"]
    path = fresh["image_path"]
    if a1["rgb_diff_px_used_rects"] != 0:
        problems.append("1.tif used-rect differences are no longer alpha-only (rgb %d px)"
                        % a1["rgb_diff_px_used_rects"])
    if a1["png_sha256_2026"] != PNG_2026 or a1["png_sha256_2025"] != PNG_2025:
        problems.append("1.tif derived PNG sha differs from the frozen values")
    if not a6["crop_identical_2025_2026"]:
        problems.append("6.tif checkbox crop is no longer identical between 2025 and 2026")
    if not a6["disk_png_matches_2026_crop"]:
        problems.append("T_LoginCheckbox.png on disk differs from the 2026 crop "
                        "(run prepare_login_ui_n3.py)")
    if sha256_bytes(CHECKBOX_PNG.read_bytes()) != CHECKBOX_PNG_SHA:
        problems.append("T_LoginCheckbox.png sha256 changed")
    if msg["used_changed_or_missing"]:
        problems.append("used image_msg ids changed/missing: %s" % msg["used_changed_or_missing"])
    if msg["changed_ids"] != MSG_CHANGED_IDS or msg["only_in_2026_count"] != MSG_ONLY_2026:
        problems.append("image_msg diff facts differ from LXJ-756")
    if not path["index_201_same"] or path["index_201_line_2026"] != PATH_INDEX_201:
        problems.append("image_path index 201 changed")
    return problems


def main(argv: list) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true", help="write the 2026 atlas PNG and ledger")
    parser.add_argument("--check", action="store_true", help="recompute and verify (default)")
    args = parser.parse_args(argv)

    try:
        fresh = build_ledger()
    except Exception as exc:  # noqa: BLE001 - report the real input problem
        print("UI_ATLAS_2026_APPLY: FAIL (%s)" % exc)
        return 1
    problems = validate_fresh(fresh)
    if args.write:
        code = apply_2026(fresh)
        if code:
            return code
    disk = ATLAS_PNG.read_bytes() if ATLAS_PNG.exists() else None
    if disk is None:
        problems.append("missing %s (run --write)" % ATLAS_PNG.relative_to(ROOT).as_posix())
    elif sha256_bytes(disk) != fresh["atlas_1tif"]["png_sha256_2026"]:
        problems.append("on-disk T_CharMakeAtlas.png sha %s != 2026-derived %s"
                        % (sha256_bytes(disk)[:16], fresh["atlas_1tif"]["png_sha256_2026"][:16]))
    if LEDGER.exists():
        recorded = json.loads(LEDGER.read_text(encoding="utf-8-sig"))
        if recorded != fresh:
            problems.append("ledger differs from a fresh run (run --write)")
    elif not args.write:
        problems.append("missing %s (run --write)" % LEDGER.relative_to(ROOT).as_posix())
    if problems:
        for item in problems:
            print("PROBLEM: %s" % item)
        print("UI_ATLAS_2026_APPLY: FAIL (%d problems)" % len(problems))
        return 1
    print(pass_line(fresh))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
