"""Triage every 2026-vs-2025 difference entry from the two baseline diff ledgers (LXJ-753).

Name / path / structure evidence only: no client run, no file-content semantics parsed (the C03 table
membership comes from the existing staging catalog).  Purpose wording is an inference from file names,
directories and extensions, not a verified runtime behaviour.

Inputs (read-only):
  Assets/OriginalClient/manifests/baseline-diff-2026.json        (pak diff, LXJ-748)
  Assets/OriginalClient/manifests/baseline-diff-2026-loose.json  (loose diff, LXJ-752)
  Assets/OriginalClient/staging/c03-shape-catalog.json           (110 C03 tables, LXJ-719)
Output:
  Assets/OriginalClient/manifests/diff-triage-2026.json

Usage:
    py Tools/triage_diff_2026.py --write    # classify and write the ledger
    py Tools/triage_diff_2026.py --check    # rebuild in memory and compare with the ledger (default)

Expected PASS line:
    DIFF_TRIAGE_2026: PASS entries=861 pak_only=543 loose_only=235 loose_diff=83 uncategorized=0
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "Assets" / "OriginalClient" / "manifests" / "diff-triage-2026.json"
PAK_LEDGER = ROOT / "Assets" / "OriginalClient" / "manifests" / "baseline-diff-2026.json"
LOOSE_LEDGER = ROOT / "Assets" / "OriginalClient" / "manifests" / "baseline-diff-2026-loose.json"
C03_STAGING = ROOT / "Assets" / "OriginalClient" / "staging" / "c03-shape-catalog.json"
SCHEMA_VERSION = 1

# Ordered category declarations: id, group, label, purpose, evidence.
CATEGORIES = [
    # ---- pak only_in_2026 (543) ------------------------------------------------------------
    ("pak.map.xmas_event", "pak", "Map.pak xmas 活动场景资源",
     "圣诞/新年活动场景与摆件：1_xmas_roof_warm.map、17_xmas_roof_warm.map、xmas01_/xmas17_ 摆件 MOD、雪顶/旗/灯串/树贴图",
     "entry name contains 'xmas' (Map.pak 独有 117 条全部命中)"),
    ("pak.character.costume_parts", "pak", "Character.pak 装扮部件（m_/w_costume_*）",
     "新装扮外观：mask/head/body/red_horse/horse_head 部件 MOD 与贴图",
     "name starts with m_costume_ or w_costume_"),
    ("pak.character.costume_wings", "pak", "Character.pak 翅膀装扮（costume_wing_*）",
     "新翅膀装扮条目（costume_wing_48/50/51 等 anm/chx/mod/tif，含 _fx_ 变体）",
     "name starts with costume_wing_"),
    ("pak.character.set_equip", "pak", "Character.pak 套装装备模型（set_equip_item_*）",
     "套装装备 body/head/shoes 模型（m_/w_set_equip_item_*）",
     "name contains set_equip_item_"),
    ("pak.character.slime_heads", "pak", "Character.pak 史莱姆头饰（slime_*）",
     "slime_*_head 头饰与同前缀贴图",
     "name contains 'slime'"),
    ("pak.character.bluesnake", "pak", "Character.pak 蓝蛇装扮（bluesnake_*）",
     "m_/w_bluesnake_body/cap 部件与贴图",
     "name contains 'bluesnake'"),
    ("pak.monster.new_monsters", "pak", "monster.pak 新怪物条目（m000–m003、z001–z003.tga）",
     "新增怪物模型/贴图/动画（m000..m003 的 chx/mod/tga/anm，z001..z003.tga）；是新怪还是活动怪未验证",
     "monster.pak only_in_2026 全部 23 条"),
    ("pak.pet.new_pets", "pak", "Pet.pak 新宠物条目（p034–p037）",
     "新增宠物 chx/mod/tga/anm（p034..p037）",
     "Pet.pak only_in_2026 全部 17 条"),
    # ---- loose only_in_2026 (235) ----------------------------------------------------------
    ("loose.image2d.particle_atlas_new", "loose_only", "Image/2D 新柔边粒子 atlas（*_soft_atlas.tga）",
     "firefly/flower/leaf/snow 柔边粒子图 4 张（仅 2026）；疑与粒子/登录飘落相关（用途未验证）",
     "path Image/2D/*_soft_atlas.tga"),
    ("loose.image2d.new_art", "loose_only", "Image/2D 新美术图（标题/物品/天气等）",
     "Title10-12、title_my_14-19、Item_31、11-14.tif、4_2、9、npc_job_mark、Weather_buff 等 18 张",
     "path Image/2D/ 其余新文件"),
    ("loose.ui.new_script", "loose_only", "InterfaceScript 新窗口脚本",
     "新 UI 窗口脚本：AttendanceEvent(SevenDay)、AutoHunting*、MainEvent*、Ranking*、LookDlg*、SaveMoveOrder*、PotionBar/PotionBox、QuestQuickView、IDDlg_N2/N3 等（IDDlg_N2/N3 为 2026 独有）",
     "path Image/InterfaceScript/ 仅 2026"),
    ("loose.image.munpa_mark", "loose_only", "Image/MunpaMark 门派/帮派标记贴图",
     "01_*.tga 帮派标记图 31 张（仅 2026）",
     "path Image/MunpaMark/"),
    ("loose.image.union_mark", "loose_only", "Image/UnionMark 联盟标记贴图",
     "01_*.tga 联盟标记图 12 张（仅 2026）",
     "path Image/UnionMark/"),
    ("loose.ini.client_opts", "loose_only", "Ini 客户端本地选项",
     "account.opt / g53653.opt / h53653.opt（运行期/本地设置类文件，仅 2026）",
     "path Ini/ 仅 2026"),
    ("loose.data.new_tables", "loose_only", "Resource 新数据表/脚本",
     "Npc_Script.bin、Npc_Script_N.bin、Npc_Script_N2.bin、PotionBoxItemList.bin、SelectBoxItem.bin、Client/BigMapCategoryList.bin",
     "path Resource/（非 EffectScript/MonsterScript）仅 2026"),
    ("loose.effect.new_beff", "loose_only", "EffectScript 新特效脚本",
     "List_M_N.befl、M750_Attack_01 / M750_die / M750_Hit / M751_die .beff",
     "path Resource/EffectScript/ 仅 2026"),
    ("loose.monster_script", "loose_only", "MonsterScript 怪物脚本",
     "Resource/MonsterScript/Monster_*.bin 新增 65 个",
     "path Resource/MonsterScript/ 仅 2026"),
    ("loose.serverset.event", "loose_only", "ServerSet 活动/奖励配置",
     "ServerSet/{0,1,4,5,6}/EventReward|MainEvent|DealCashItem_N.bin",
     "path ServerSet/ 仅 2026"),
    ("loose.sound.bgm_christmas", "loose_only", "Sound/bgm 圣诞 BGM",
     "Christmas_Town.mp3",
     "path Sound/ 仅 2026"),
    ("loose.data.client_ui", "loose_only", "Data/89024 客户端 UI 数据",
     "89024.GNV / 89024.UII / 89024.UIQ / 89024.UIS",
     "path Data/ 仅 2026"),
    ("loose.gameguard", "loose_only", "GameGuard 反作弊运行文件",
     "GameGuard/*.erl / *.des / GameGuard.ver / Splash.jpg（反作弊更新；不复刻、不消费）",
     "path GameGuard/ 仅 2026"),
    # ---- loose shared_diff (83) ------------------------------------------------------------
    ("loose.root.binaries", "loose_diff", "根目录 exe/dll/ini/ver 更新",
     "MHClient-Connect.exe、MHAutoPatch.exe、SS3DExecutiveForMuk/Geometry/Renderer.dll、MHCN.ini、MHVerInfo.ver、AutopatchOption.opt、GameGuard.des（2026 版本不同）",
     "shared file path has no directory separator"),
    ("loose.gameguard.ini", "loose_diff", "GameGuard/MHCN.ini 更新",
     "GameGuard 目录下 MHCN.ini（1,533→1,431 B）",
     "path GameGuard/"),
    ("loose.ini.server_list", "loose_diff", "Ini/ServerList.bin 更新",
     "服务器列表（174→222 B）",
     "path Ini/ServerList.bin"),
    ("loose.image2d.updated_art", "loose_diff", "Image/2D 更新美术图",
     "Title07/09、title_my_02、item_mall_*、Item_* 等 18 张 tif 内容不同",
     "path Image/2D/ 且 sha 不同"),
    ("loose.ui.updated_script", "loose_diff", "InterfaceScript 更新脚本",
     "11_N、19、24、56、BigMap、GuildNickName、GuildRank、Npc_Script、PetDetail、PetInven、PetMerge、QuestTotal、RunePage、SaveMove（14 个）",
     "path Image/InterfaceScript/ 且 sha 不同"),
    ("loose.image.data_bins", "loose_diff", "Image/*.bin 文本/路径数据",
     "chat_msg、image_*_path、image_msg、Npc_Msg、Npc_HyperText、ui_tooltip、Help_Msg 等 13 个",
     "path Image/ 且 sha 不同（非 2D/InterfaceScript）"),
    ("loose.tables.c03_changed", "loose_diff", "C03 数据表 2026 版本不同（22/110）",
     "ItemList/SkillList/MonsterList/AvatarEquip/Dealitem/ModList_M/W/AutoHuntingInfo/TCImgList/Tooltipinfo/PetList/PetMergeList/QuestString/FilterWord/SpecialFeatureItem/StaticNpc 等 22 张",
     "path Resource/** 且 casefold 路径在 c03-shape-catalog.json 的 110 表内"),
    ("loose.resource.other", "loose_diff", "Resource 其他更新",
     "Resource/EffectScript/List_M.befl、Resource/Map/Map1|Map17|Map202.bmhm",
     "path Resource/ 且 sha 不同、不在 C03 清单"),
    ("loose.sound.soundlist", "loose_diff", "Sound/SoundList.bin 更新",
     "音效事件表（63,870→67,518 B）",
     "path Sound/SoundList.bin"),
]

CATEGORY_IDS = [c[0] for c in CATEGORIES]
GROUP_OF = {c[0]: c[1] for c in CATEGORIES}


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def cat_pak(pak: str, name: str):
    low = name.lower()
    if pak == "Map.pak":
        return "pak.map.xmas_event" if "xmas" in low else None
    if pak == "Character.pak":
        if low.startswith("costume_wing_"):
            return "pak.character.costume_wings"
        if low.startswith(("m_costume_", "w_costume_")):
            return "pak.character.costume_parts"
        if "set_equip_item_" in low:
            return "pak.character.set_equip"
        if "slime" in low:
            return "pak.character.slime_heads"
        if "bluesnake" in low:
            return "pak.character.bluesnake"
        return None
    if pak == "monster.pak":
        return "pak.monster.new_monsters"
    if pak == "Pet.pak":
        return "pak.pet.new_pets"
    return None


def cat_loose_only(path: str):
    low = path.lower()
    if low.startswith("image/2d/"):
        if low.endswith("_soft_atlas.tga"):
            return "loose.image2d.particle_atlas_new"
        return "loose.image2d.new_art"
    if low.startswith("image/interfacescript/"):
        return "loose.ui.new_script"
    if low.startswith("image/munpamark/"):
        return "loose.image.munpa_mark"
    if low.startswith("image/unionmark/"):
        return "loose.image.union_mark"
    if low.startswith("ini/"):
        return "loose.ini.client_opts"
    if low.startswith("resource/effectscript/"):
        return "loose.effect.new_beff"
    if low.startswith("resource/monsterscript/"):
        return "loose.monster_script"
    if low.startswith("resource/"):
        return "loose.data.new_tables"
    if low.startswith("serverset/"):
        return "loose.serverset.event"
    if low.startswith("sound/"):
        return "loose.sound.bgm_christmas"
    if low.startswith("data/"):
        return "loose.data.client_ui"
    if low.startswith("gameguard/"):
        return "loose.gameguard"
    return None


def cat_loose_diff(path: str, c03_paths: set):
    low = path.lower()
    if "/" not in path:
        return "loose.root.binaries"
    if low.startswith("gameguard/"):
        return "loose.gameguard.ini"
    if low.startswith("ini/"):
        return "loose.ini.server_list"
    if low.startswith("image/2d/"):
        return "loose.image2d.updated_art"
    if low.startswith("image/interfacescript/"):
        return "loose.ui.updated_script"
    if low.startswith("image/"):
        return "loose.image.data_bins"
    if low.startswith("resource/"):
        return "loose.tables.c03_changed" if low in c03_paths else "loose.resource.other"
    if low.startswith("sound/"):
        return "loose.sound.soundlist"
    return None


def build_ledger() -> dict:
    pak = load_json(PAK_LEDGER)
    loose = load_json(LOOSE_LEDGER)
    c03 = load_json(C03_STAGING)
    c03_paths = {t["logical_path"].casefold() for t in c03["tables"]}

    buckets = {cid: [] for cid in CATEGORY_IDS}
    totals = {"pak_only_2026": 0, "loose_only_2026": 0, "loose_shared_diff": 0}
    unclassified = []

    for p in pak["paks"]:
        for row in p.get("only_in_2026", []):
            totals["pak_only_2026"] += 1
            cid = cat_pak(p["pak"], row["name"])
            if cid is None:
                unclassified.append("pak:%s:%s" % (p["pak"], row["name"]))
            else:
                buckets[cid].append(row["name"])

    for row in loose.get("only_in_2026", []):
        totals["loose_only_2026"] += 1
        cid = cat_loose_only(row["path"])
        if cid is None:
            unclassified.append("loose_only:" + row["path"])
        else:
            buckets[cid].append(row["path"])

    for row in loose.get("shared_diff", []):
        totals["loose_shared_diff"] += 1
        cid = cat_loose_diff(row["path"], c03_paths)
        if cid is None:
            unclassified.append("loose_diff:" + row["path"])
        else:
            buckets[cid].append(row["path"])

    categories = []
    for cid, group, label, purpose, evidence in CATEGORIES:
        entries = sorted(buckets[cid])
        categories.append({
            "id": cid,
            "group": group,
            "label": label,
            "purpose": purpose,
            "evidence": evidence,
            "count": len(entries),
            "examples": entries[:6],
            "entries": entries,
        })

    total = sum(totals.values())
    return {
        "schema_version": SCHEMA_VERSION,
        "tool": "Tools/triage_diff_2026.py",
        "scope": "purpose triage of every 2026-vs-2025 difference entry in the two baseline diff ledgers (name/path/structure evidence only; no runtime, no content semantics)",
        "evidence_level": "name_path_structure_only",
        "sources": {
            "pak_ledger": "Assets/OriginalClient/manifests/baseline-diff-2026.json",
            "loose_ledger": "Assets/OriginalClient/manifests/baseline-diff-2026-loose.json",
            "c03_staging": "Assets/OriginalClient/staging/c03-shape-catalog.json",
        },
        "totals": {
            "pak_only_2026": totals["pak_only_2026"],
            "loose_only_2026": totals["loose_only_2026"],
            "loose_shared_diff": totals["loose_shared_diff"],
            "total": total,
            "categorized": total - len(unclassified),
            "uncategorized": len(unclassified),
        },
        "unclassified": sorted(unclassified),
        "categories": categories,
    }


def pass_line(ledger: dict) -> str:
    t = ledger.get("totals") or {}
    return ("DIFF_TRIAGE_2026: PASS entries=%s pak_only=%s loose_only=%s loose_diff=%s uncategorized=%s"
            % (t.get("total"), t.get("pak_only_2026"), t.get("loose_only_2026"),
               t.get("loose_shared_diff"), t.get("uncategorized")))


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true", help="classify and write the ledger")
    parser.add_argument("--check", action="store_true", help="compare a fresh classification with the ledger (default)")
    args = parser.parse_args(argv)

    fresh = build_ledger()
    if args.write:
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with open(LEDGER, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(fresh, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        print("DIFF_TRIAGE_2026: WROTE %s" % LEDGER.relative_to(ROOT).as_posix())
    elif LEDGER.exists():
        recorded = load_json(LEDGER)
        if recorded != fresh:
            print("PROBLEM: ledger differs from a fresh classification (run --write)")
            for key in sorted(set(recorded) | set(fresh)):
                if recorded.get(key) != fresh.get(key):
                    print("  differs: %s" % key)
            print("DIFF_TRIAGE_2026: FAIL (ledger drift)")
            return 1
    else:
        print("PROBLEM: missing %s (run --write)" % LEDGER.relative_to(ROOT))
        print("DIFF_TRIAGE_2026: FAIL (missing ledger)")
        return 1
    if fresh["totals"]["uncategorized"]:
        for item in fresh["unclassified"][:40]:
            print("UNCATEGORIZED: %s" % item)
        print("DIFF_TRIAGE_2026: FAIL (%d uncategorized)" % fresh["totals"]["uncategorized"])
        return 1
    print(pass_line(fresh))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
