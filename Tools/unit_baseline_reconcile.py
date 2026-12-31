"""Per-unit reconcile of the coverage matrix baseline_2026 claim (LXJ-754).

For each pending_diff unit with concrete loose-file evidence, probe the source files the unit's tools
actually read and classify every probe against the LXJ-752 loose diff ledger:

    in shared_diff                  -> differs   (2026 vs 2025 bytes differ)
    in only_in_2026                 -> only_2026 (exists only in 2026)
    in only_in_2025                 -> only_2025 (missing in 2026)
    else, present in both trees     -> equal     (not in any diff list, both files exist)
    otherwise                       -> not_found

Unit verdict: all equal -> identical; any differs/only_* -> differs; else unverified.
Read-only: only stat() on the two client trees, never writes to them.

Usage:
    py Tools/unit_baseline_reconcile.py --write    # probe and write the ledger
    py Tools/unit_baseline_reconcile.py --check    # rebuild in memory and compare with the ledger (default)

Expected PASS line:
    UNIT_BASELINE_2026: PASS units=9 identical=2 differs=7 unverified=0
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "Assets" / "OriginalClient" / "manifests" / "unit-baseline-2026.json"
LOOSE_LEDGER = ROOT / "Assets" / "OriginalClient" / "manifests" / "baseline-diff-2026-loose.json"
DIR_2026 = Path(r"C:\MoyoI\新墨香")
DIR_2025 = Path(r"C:\Users\tk\Desktop\moxiang-study\client")
SCHEMA_VERSION = 1

TEXTS = [
    "Image/2D/1.tif", "Image/2D/2.TIF", "Image/2D/6.tif", "Image/2D/8.tif",
    "Image/2D/ch_item_mall.tif", "Image/2D/Item_15.tif", "Image/2D/Item_16.tif",
    "Image/2D/item_21.tif", "Image/2D/Item_event.tif", "Image/2D/item_mall_01m.tif",
    "Image/2D/item_mall_01s.tif", "Image/2D/item_mall_02m.tif", "Image/2D/item_mall_03m.tif",
    "Image/2D/Item_Title_01.tif", "Image/2D/item_title_my_01.tif", "Image/2D/Title07.tif",
    "Image/2D/Title09.tif", "Image/2D/title_my_02.tif",
]
AUDIO = [
    "Sound/bgm/BG_Battle.mp3", "Sound/bgm/BG_Dungeon1.mp3", "Sound/bgm/BG_Titan01.mp3",
    "Sound/bgm/BG_TitanIntro.mp3", "Sound/bgm/BG_Town1.mp3", "Sound/bgm/BG_Town2.mp3",
    "Sound/bgm/BG_Town3.mp3", "Sound/bgm/bg_field.mp3", "Sound/bgm/bg_geabong.mp3",
    "Sound/bgm/bg_jinshi.mp3", "Sound/bgm/bg_login.mp3", "Sound/bgm/jangan.mp3",
    "Sound/character/Ch_Fly.wav", "Sound/character/IN_window_close.wav",
    "Sound/weapon/wp_amgi_fire1.wav", "Sound/weapon/wp_amgi_fire2.wav",
]

# unit id -> probe paths (loose relative paths the unit's tools actually read; see the task card "先读").
PROBES = {
    "M0.FRONT.PANELS": [
        "Image/InterfaceScript/ServerListDlg.bin",
        "Image/InterfaceScript/IDDlg.bin",
        "Image/InterfaceScript/IDDlg_N.bin",
        "Image/InterfaceScript/IDDlg_N3.bin",
        "Image/InterfaceScript/NumberPad.bin",
        "Image/InterfaceScript/CharMakeNewDlg.bin",
        "Image/InterfaceScript/CharSelectDlg.bin",
        "Image/image_msg.bin",
        "Image/image_path.bin",
        "Image/2D/6.tif",
        "Image/2D/login_bar_tm_1024.tif",
        "Image/2D/login_bar_bm_1024.tif",
    ],
    "M0.FLOW.STATE_MACHINE": [
        "Image/InterfaceScript/ServerListDlg.bin",
        "Image/InterfaceScript/IDDlg.bin",
        "Image/InterfaceScript/IDDlg_N.bin",
        "Image/InterfaceScript/IDDlg_N3.bin",
        "Image/InterfaceScript/NumberPad.bin",
        "Image/InterfaceScript/CharMakeNewDlg.bin",
        "Image/InterfaceScript/CharSelectDlg.bin",
    ],
    "M2.UI.WINDOWS": [
        "Image/InterfaceScript/11_N.bin",
        "Image/InterfaceScript/19.bin",
        "Image/InterfaceScript/24.bin",
        "Image/InterfaceScript/56.bin",
        "Image/InterfaceScript/BigMap.bin",
        "Image/InterfaceScript/QuestTotal.bin",
        "Image/InterfaceScript/MainEvent.bin",
        "Image/InterfaceScript/AutoHunting_N.bin",
    ],
    "M3.NPC.SHOPS": [
        "Image/InterfaceScript/Npc_Script.bin",
        "Image/Npc_Msg.bin",
        "Image/Npc_HyperText.bin",
        "Resource/StaticNpc.bin",
        "Resource/Npc_Script.bin",
    ],
    "M3.PET.TITAN": [
        "Resource/PetList.bin",
        "Resource/PetMergeList.bin",
        "Image/InterfaceScript/PetDetail.bin",
        "Image/InterfaceScript/PetInven.bin",
        "Image/InterfaceScript/PetMerge.bin",
    ],
    "M3.VIDEO.INTRO": [
        "Image/Movie/Intro.avi",
    ],
    "M3.CHARACTERS.ALL": [
        "Resource/Client/ModList_M.bin",
        "Resource/Client/ModList_W.bin",
        "Resource/AvatarEquip.bin",
        "Resource/Client/WearedHatListIncludeHair.bin",
        "Resource/Client/PhysiqueHairList.bin",
        "Resource/Client/Tooltipinfo.bin",
    ],
    "X.IMPORT.TEXTURES": TEXTS,
    "X.IMPORT.AUDIO": AUDIO,
}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def probe_verdict(path: str, diff: set, only26: set, only25: set) -> str:
    low = path.lower()
    if low in diff:
        return "differs"
    if low in only26:
        return "only_2026"
    if low in only25:
        return "only_2025"
    if os.path.isfile(str(DIR_2025 / path)) and os.path.isfile(str(DIR_2026 / path)):
        return "equal"
    return "not_found"


def build_ledger() -> dict:
    loose = load_json(LOOSE_LEDGER)
    diff = {r["path"].lower() for r in loose.get("shared_diff", [])}
    only26 = {r["path"].lower() for r in loose.get("only_in_2026", [])}
    only25 = {r["path"].lower() for r in loose.get("only_in_2025", [])}

    units = []
    totals = {"units": 0, "identical": 0, "differs": 0, "unverified": 0}
    for unit, probes in PROBES.items():
        rows = []
        counts = {"equal": 0, "differs": 0, "only_2026": 0, "only_2025": 0, "not_found": 0}
        for p in probes:
            v = probe_verdict(p, diff, only26, only25)
            counts[v] += 1
            rows.append({"path": p, "verdict": v})
        bad = counts["differs"] + counts["only_2026"] + counts["only_2025"]
        if counts["not_found"]:
            verdict = "unverified"
        elif bad:
            verdict = "differs"
        else:
            verdict = "identical"
        totals["units"] += 1
        totals[verdict] += 1
        units.append({
            "unit": unit,
            "verdict": verdict,
            "counts": counts,
            "probes": rows,
        })

    return {
        "schema_version": SCHEMA_VERSION,
        "tool": "Tools/unit_baseline_reconcile.py",
        "scope": "per-unit probe of the loose-file source inputs of pending_diff units against baseline-diff-2026-loose.json (LXJ-752); read-only stat of both client trees, no original file modified",
        "evidence_level": "static_extract",
        "sources": {"loose_ledger": "Assets/OriginalClient/manifests/baseline-diff-2026-loose.json"},
        "totals": totals,
        "units": units,
    }


def pass_line(ledger: dict) -> str:
    t = ledger.get("totals") or {}
    return ("UNIT_BASELINE_2026: PASS units=%s identical=%s differs=%s unverified=%s"
            % (t.get("units"), t.get("identical"), t.get("differs"), t.get("unverified")))


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true", help="probe and write the ledger")
    parser.add_argument("--check", action="store_true", help="compare a fresh probe with the ledger (default)")
    args = parser.parse_args(argv)

    fresh = build_ledger()
    if args.write:
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with open(LEDGER, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(fresh, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        print("UNIT_BASELINE_2026: WROTE %s" % LEDGER.relative_to(ROOT).as_posix())
    elif LEDGER.exists():
        recorded = load_json(LEDGER)
        if recorded != fresh:
            print("PROBLEM: ledger differs from a fresh probe (run --write)")
            for key in sorted(set(recorded) | set(fresh)):
                if recorded.get(key) != fresh.get(key):
                    print("  differs: %s" % key)
            print("UNIT_BASELINE_2026: FAIL (ledger drift)")
            return 1
    else:
        print("PROBLEM: missing %s (run --write)" % LEDGER.relative_to(ROOT))
        print("UNIT_BASELINE_2026: FAIL (missing ledger)")
        return 1

    if fresh["totals"]["unverified"]:
        for unit in fresh["units"]:
            if unit["verdict"] == "unverified":
                print("UNVERIFIED: %s (%s)" % (unit["unit"], [p["path"] for p in unit["probes"] if p["verdict"] == "not_found"]))
        print("UNIT_BASELINE_2026: FAIL (%d unverified)" % fresh["totals"]["unverified"])
        return 1
    print(pass_line(fresh))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
