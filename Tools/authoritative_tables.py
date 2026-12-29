"""Authoritative gameplay tables from the fixed client (LXJ-607).

Every gameplay table of the fixed CN2025 client lives in `client/Resource/**/*.bin` in the
research checkout as CMHFile records.  This tool decodes them with the same container rules as
the research codec (`Tools/mhfile_codec.py`, block 4AD), freezes the table the game consumes
into a CSV under `Assets/Data/`, writes the manifest/inventory it was derived from, and imports
the CSV into the official UDataTable asset (`UDataTable` + `FTableRowBase`, DataTable.h).

    py Tools/authoritative_tables.py            # decode + write CSV/inventory/manifest
    py Tools/authoritative_tables.py --check    # re-decode and compare with the frozen files
    bash Tools/uepy.sh Tools/authoritative_tables.py
                                                # write, then import DT_LevelExp + DT_Item + DT_Monster + DT_MonsterInMap + DT_Skill + DT_PreLoad

Expected last line (plain py):   AUTHORITATIVE_TABLES: PASS files=110 decoded=75 blocked=35 level_exp_rows=100 item_rows=18075 monster_rows=659 monster_in_map_rows=14 skill_rows=1907 preload_rows=15
Expected last lines (in editor): AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_LevelExp rows=100
                                 AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Item rows=18075
                                 AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Monster rows=659
                                 AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_MonsterInMap rows=14
                                 AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_Skill rows=1907
                                 AUTHORITATIVE_TABLE_IMPORT: PASS table=/Game/Data/DT_PreLoad rows=15

CMHFile container (u32 version, type, payload_size | crc1 | payload | crc2; base = version -
type - payload_size):
    20040308  simple byte transform
    20090506  AES-256-ECB, standard key
    20150413  AES-256-ECB, zero key
    20230131  AES-256-ECB, zero key
    15042016  unknown key -> blocked, never guessed
"""

import csv
import hashlib
import io
import json
import os
import re
import struct
import subprocess
import sys
import tempfile

try:
    import unreal
except ImportError:  # plain py run: CSV/inventory half only
    unreal = None


def _project_dir():
    if unreal is not None:
        return os.path.normpath(str(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


PROJECT = _project_dir()
STUDY = os.environ.get("LXJ_RESEARCH_ROOT") or os.path.join(
    os.path.expanduser("~"), "Desktop", "moxiang-study")
RESOURCE = os.path.join(STUDY, "client", "Resource")
DATA_DIR = os.path.join(PROJECT, "Assets", "Data")
INVENTORY_PATH = os.path.join(DATA_DIR, "authoritative_inventory.json")
LEVEL_EXP_CSV = os.path.join(DATA_DIR, "LevelExp.csv")
MANIFEST_PATH = os.path.join(DATA_DIR, "authoritative_manifest.json")
OPENSSL = r"C:\Program Files\Git\usr\bin\openssl.exe"

BASE_SIMPLE = 20040308
BASE_AES_STANDARD = 20090506
BASE_AES_ZERO = (20150413, 20230131)
BASE_UNKNOWN_KEY = 15042016
KEY_STANDARD_HEX = "E76B2413958B00E193A1"
UNKNOWN_KEY_REASON = "unknown_aes_key_version_15042016"

LEVEL_EXP_SOURCE = "Resource/characterExpPoint.bin"
LEVEL_EXP_ROWS = 100

TABLE_DIR = "/Game/Data"
TABLE_NAME = "DT_LevelExp"
TABLE_PATH = "%s/%s" % (TABLE_DIR, TABLE_NAME)
# Must match FLXJLevelExpRow in Source/LingXuJie/LXJLevelExpTable.h.  "Name" is the row-name
# column UDataTable::GetColumnTitles() exports (Runtime/Engine/Private/DataTable.cpp:959).
LEVEL_EXP_COLUMNS = ("Name", "Level", "ExpRequired")

# --- LXJ-608: ItemList (fixed CN2025 client, GBK, 18075 rows x 61 tab columns) -----------------
ITEM_SOURCE = "Resource/ItemList.bin"
ITEM_ROWS = 18075
ITEM_SOURCE_COLUMNS = 61
ITEM_TABLE_NAME = "DT_Item"
ITEM_TABLE_PATH = "%s/%s" % (TABLE_DIR, ITEM_TABLE_NAME)
ITEM_CSV = os.path.join(DATA_DIR, "Item.csv")
ITEM_SCHEMA_PATH = os.path.join(DATA_DIR, "item_schema.json")
# Must match FLXJItemRow in Source/LingXuJie/LXJItemTable.h.  "Name" is the row-name column
# UDataTable::GetColumnTitles() exports (Runtime/Engine/Private/DataTable.cpp:959).
ITEM_CSV_COLUMNS = ("Name", "ItemId", "DisplayName", "Part3DType", "ModelIndex",
                    "LegacyModelIndex", "TypeCode", "BuyPrice", "SellPrice")
ITEM_MODEL_INDEX_MAX = 854   # Client/ModList_M.bin / ModList_W.bin have 855 entries (0..854)
ITEM_ID_MIN = 8000
ITEM_ID_MAX = 65334
ITEM_PRICE_RULE_HOLDS = 15369  # SellPrice == (BuyPrice + 10) // 20, measured over 18075 rows
# Measured histogram of column 30 (Part3DType) in the fixed client ItemList.
ITEM_PART_TYPE_HISTOGRAM = {
    0: 5600, 1: 6773, 2: 1014, 3: 1014, 4: 580, 6: 580, 7: 580, 8: 498, 9: 580, 10: 841,
    50: 1, 70: 1, 150: 3, 5170: 2, 5199: 2, 7099: 3, 7199: 2, 9999: 1,
}
# (CSV field, source column, evidence grade, note).  Only columns with measured meaning are
# exposed; every other column stays untouched in the source and is listed as uninterpreted.
ITEM_FIELDS = (
    ("ItemId", 0, "measured", "unique primary key, 8000..65334"),
    ("DisplayName", 1, "measured", "GBK item name as stored; no comma/quote characters"),
    ("LegacyModelIndex", 3, "measured", "legacy model index column; kept for audit, not used at runtime"),
    ("TypeCode", 4, "measured", "item type code column; kept for audit only, meaning not proven"),
    ("BuyPrice", 5, "measured", "buy price; SellPrice == (BuyPrice + 10) // 20 holds for 15369/18075 rows"),
    ("Part3DType", 30, "measured", "part type: 1 weapon, 2 cloth, 3 shoes, 10 consumable (sampled); full histogram recorded"),
    ("ModelIndex", 32, "measured", "0..854 index into Client/ModList_M.bin / ModList_W.bin"),
    ("SellPrice", 6, "measured", "sell price paired with BuyPrice"),
)
ITEM_UNINTERPRETED_COLUMNS = [c for c in range(ITEM_SOURCE_COLUMNS)
                              if c not in (0, 1, 3, 4, 5, 6, 30, 32)]

# --- LXJ-609: MonsterList (fixed CN2025 client, GBK, 659 rows x 79 tab columns) ----------------
MONSTER_SOURCE = "Resource/MonsterList.bin"
MONSTER_ROWS = 659
MONSTER_SOURCE_COLUMNS = 79
MONSTER_TABLE_NAME = "DT_Monster"
MONSTER_TABLE_PATH = "%s/%s" % (TABLE_DIR, MONSTER_TABLE_NAME)
MONSTER_CSV = os.path.join(DATA_DIR, "Monster.csv")
MONSTER_SCHEMA_PATH = os.path.join(DATA_DIR, "monster_schema.json")
# Must match FLXJMonsterRow in Source/LingXuJie/LXJMonsterTable.h.  "Name" is the row-name column
# UDataTable::GetColumnTitles() exports (Runtime/Engine/Private/DataTable.cpp:959).
MONSTER_CSV_COLUMNS = ("Name", "MonsterId", "DisplayName", "ChxName", "Skill1", "Skill2",
                       "HitEffect", "Die2Effect", "DieEffect")
MONSTER_ID_MIN = 1
MONSTER_ID_MAX = 836
MONSTER_CHX_DISTINCT = 321        # .chx file names, all 659 rows end with .chx
MONSTER_NAME_DISTINCT = 448       # duplicate names belong to distinct ids (e.g. id 659 火狐)
MONSTER_SKILL_NONZERO = 572       # col44 / col45: same 572 rows, all resolve in SkillList.bin
MONSTER_SKILL_NONE = 87           # both skill columns are 0 on the same 87 rows
MONSTER_HIT_NONE = 9              # col27 == -1 on 9 rows, .beff on the other 650
MONSTER_SKILL_LIST_IDS = 1907     # SkillList.bin: 1907 rows, ids 1..16005
# (CSV field, source column, evidence grade, note).  Only columns with evidence are exposed;
# the remaining columns stay untouched in the source and are listed as uninterpreted.
MONSTER_FIELDS = (
    ("MonsterId", 0, "measured", "unique primary key, 1..836, 659 rows; group key of GetMonsterListInfo(kind) in _Client_LUNA_MHMap.cpp:141"),
    ("DisplayName", 1, "measured", "GBK monster name as stored; 448 distinct (different ids may share a name)"),
    ("ChxName", 6, "proven", "decompiled _Client_LUNA_MHMap.cpp:163 reads pBMonInfo->ChxName for preload; all 659 values end with .chx, 321 distinct"),
    ("Skill1", 44, "referential", "every one of the 572 non-zero values resolves in SkillList.bin (1907 ids); same zero rows as Skill2"),
    ("Skill2", 45, "referential", "every one of the 572 non-zero values resolves in SkillList.bin; both columns are 0 on the same 87 rows"),
    ("HitEffect", 27, "named", "self-describing effect filename M###_hit.beff; 650 rows end with .beff, 9 rows are -1 (none)"),
    ("Die2Effect", 28, "named", "self-describing effect filename M###_die2.beff; all 659 rows"),
    ("DieEffect", 29, "named", "self-describing effect filename M###_die.beff; all 659 rows"),
)
MONSTER_INTERPRETED_COLUMNS = (0, 1, 6, 27, 28, 29, 44, 45)
MONSTER_UNINTERPRETED_COLUMNS = [c for c in range(MONSTER_SOURCE_COLUMNS)
                                 if c not in MONSTER_INTERPRETED_COLUMNS]
MONSTER_CANDIDATE_NOTES = (
    ("3", "candidate 'level': 107 distinct values 1..110; cols 11/12/15/16/18-23 are constant "
          "inside a col3 group on 51/107 levels (all of levels 1..14) - statistical only, no "
          "source proof; deliberately NOT in the CSV"),
    ("11", "candidate per-level base stat (constant inside a col3 group on 51/107 levels)"),
    ("12", "candidate per-level base stat (equals col11 // 2 on every sampled row)"),
    ("15", "candidate per-level base stat (constant inside a col3 group on 51/107 levels)"),
    ("16", "candidate per-level base stat (constant inside a col3 group on 51/107 levels)"),
    ("18", "candidate per-level base stat (grows with col3 on every sampled level)"),
    ("19", "candidate per-level base stat (same group pattern as col18)"),
    ("20", "candidate per-level base stat (same group pattern as col18)"),
    ("21", "candidate per-level base stat (same group pattern as col18)"),
    ("22", "candidate per-level base stat (same group pattern as col18)"),
    ("23", "candidate per-level base stat (same group pattern as col18)"),
)

# --- LXJ-610: MonsterInfoInMap (fixed CN2025 client, CP949, 14 rows x 3 tab fields) ------------
# Each line is "<MapId>\t<Korean map name>\t<lo> <hi>" (the third tab field holds two
# space-separated integers).  MapId/MapName are decoded values; RangeMin/RangeMax are INFERRED
# to be a candidate monster level range (ascending pair, table name) and are NOT consumed by
# gameplay until the semantics are proven.
IN_MAP_SOURCE = "Client/MonsterInfoInMap.bin"
IN_MAP_ROWS = 14
IN_MAP_SOURCE_FIELDS = 3
IN_MAP_TABLE_NAME = "DT_MonsterInMap"
IN_MAP_TABLE_PATH = "%s/%s" % (TABLE_DIR, IN_MAP_TABLE_NAME)
IN_MAP_CSV = os.path.join(DATA_DIR, "MonsterInMap.csv")
IN_MAP_SCHEMA_PATH = os.path.join(DATA_DIR, "monster_in_map_schema.json")
# Must match FLXJMonsterInMapRow in Source/LingXuJie/LXJMonsterInMapTable.h.
IN_MAP_CSV_COLUMNS = ("Name", "MapId", "MapName", "RangeMin", "RangeMax")
IN_MAP_ID_MIN = 2
IN_MAP_ID_MAX = 70
IN_MAP_RESOURCES = 14       # MapId -> Map/<id>.ttb AND Map/Map<id>.bmhm exist in the client
IN_MAP_RANGE_LOW = 29       # min of RangeMin over the 14 rows
IN_MAP_RANGE_HIGH = 84      # max of RangeMax over the 14 rows
IN_MAP_FIELDS = (
    ("MapId", 0, "measured",
     "unique primary key, 14 rows, 2..70; all 14 ids resolve to client Map/<id>.ttb and "
     "Map/Map<id>.bmhm"),
    ("MapName", 1, "decoded",
     "Korean client map name, strict CP949; GBK also decodes the bytes but yields mojibake"),
    ("RangeMin", 2, "inferred",
     "first of two space-separated ascending ints in the third tab field; candidate map monster "
     "level range, no client source proof, NOT consumed by gameplay"),
    ("RangeMax", 2, "inferred",
     "second of the two space-separated ascending ints in the third tab field; candidate map "
     "monster level range, no client source proof, NOT consumed by gameplay"),
)

# --- LXJ-611: SkillList (fixed CN2025 client, GBK, 1907 rows x 151 tab columns) -----------------
# No header row and no surviving client reader: only columns with direct evidence are exposed.
# 0 = none as stored (the client writes 0, not -1, for an empty .beff slot).
SKILL_SOURCE = "Resource/SkillList.bin"
SKILL_ROWS = 1907
SKILL_SOURCE_COLUMNS = 151
SKILL_TABLE_NAME = "DT_Skill"
SKILL_TABLE_PATH = "%s/%s" % (TABLE_DIR, SKILL_TABLE_NAME)
SKILL_CSV = os.path.join(DATA_DIR, "Skill.csv")
SKILL_SCHEMA_PATH = os.path.join(DATA_DIR, "skill_schema.json")
# Must match FLXJSkillRow in Source/LingXuJie/LXJSkillTable.h.  "Name" is the row-name column
# UDataTable::GetColumnTitles() exports (Runtime/Engine/Private/DataTable.cpp:959).
SKILL_CSV_COLUMNS = ("Name", "SkillId", "DisplayName", "EffectScript1", "EffectScript2",
                     "EffectScript3")
SKILL_ID_MIN = 1
SKILL_ID_MAX = 16005
SKILL_NAME_DISTINCT = 1433
SKILL_QUESTION_NAME_ROWS = 304   # names starting with literal '?' in the source (rows 10800, 16005 ...)
SKILL_MOD_NAME_ROWS = 886        # names ending .MOD (motion names like L001_1.MOD)
SKILL_EFFECT_COLUMNS = (24, 25, 28)
SKILL_EFFECT_ROWS = {24: 305, 25: 1655, 28: 280}
SKILL_EFFECT_DISTINCT = {24: 63, 25: 1001, 28: 18}
SKILL_BEFF_ON_DISK = 970         # distinct .beff names found in client/Resource/EffectScript (of 1081)
SKILL_FIELDS = (
    ("SkillId", 0, "measured",
     "unique primary key, 1907 rows, 1..16005; every non-zero MonsterList col44/45 (572) resolves "
     "here, every JobSkillList id (84) resolves here"),
    ("DisplayName", 1, "measured",
     "GBK skill name as stored; 1433 distinct; 304 names start with a literal '?' in the source "
     "(kept as-is), 886 are .MOD motion names"),
    ("EffectScript1", 24, "named",
     "every non-zero value ends with .beff (305 rows, 63 distinct); self-describing effect script "
     "filename, field role NOT proven"),
    ("EffectScript2", 25, "named",
     "every non-zero value ends with .beff (1655 rows, 1001 distinct); self-describing effect "
     "script filename, field role NOT proven"),
    ("EffectScript3", 28, "named",
     "every non-zero value ends with .beff (280 rows, 18 distinct); self-describing effect script "
     "filename, field role NOT proven"),
)
SKILL_INTERPRETED_COLUMNS = (0, 1, 24, 25, 28)
# Columns that are candidate statistics only: never written to the CSV, never read by gameplay.
SKILL_CANDIDATE_TAGS = {
    3: "candidate_level",
    8: "candidate_range", 17: "candidate_range", 23: "candidate_range", 29: "candidate_range",
    55: "candidate_flag",
    69: "candidate_growth_block",
    82: "candidate_growth_block",
    95: "candidate_growth_block",
    108: "candidate_growth_block",
    121: "candidate_growth_block",
    134: "candidate_growth_block",
    148: "candidate_group", 149: "candidate_group",
}
for _growth_column in (69, 82, 95, 108, 121, 134):
    for _offset in range(1, 13):
        SKILL_CANDIDATE_TAGS[_growth_column + _offset] = "candidate_growth_value"
SKILL_CANDIDATE_NOTES = (
    ("3", "1..100, 100 distinct values, non-zero on all 1907 rows: looks like a skill level/tier "
          "index; statistical only, no source proof"),
    ("8", "82 distinct integers (250, 180, 400, 950 ...): candidate range/power value; statistical only"),
    ("17", "37 distinct integers (1000, 1500, 2000, 4500, 120000 ...): candidate cooldown/cost; "
           "statistical only"),
    ("23", "5 distinct integers (100, 200, 300, 2500 ...): candidate cast/radius value; statistical only"),
    ("29", "103 distinct integers (633, 799, 966, 1466, 300000 ...): candidate cost/price; "
           "statistical only"),
    ("55", "6 distinct small integers (1, 2, 4, 6): candidate flag; statistical only"),
    ("69", "type/code column followed by 12 numeric columns 70-81 (1, 1.1, 1.21, 1.33 ...): "
           "candidate growth block; statistical only"),
    ("70-81", "12 growth-like columns after code column 69; candidate only"),
    ("82", "type/code column followed by 12 numeric columns 83-94: candidate growth block; "
           "statistical only"),
    ("83-94", "12 growth-like columns after code column 82; candidate only"),
    ("95", "type/code column followed by 12 numeric columns 96-107: candidate growth block; "
           "statistical only"),
    ("96-107", "12 growth-like columns after code column 95; candidate only"),
    ("108", "type/code column followed by 12 numeric columns 109-120: candidate growth block; "
            "statistical only"),
    ("109-120", "12 growth-like columns after code column 108; candidate only"),
    ("121", "type/code column followed by 12 numeric columns 122-133: candidate growth block; "
            "statistical only"),
    ("122-133", "12 growth-like columns after code column 121; candidate only"),
    ("134", "type/code column followed by 12 numeric columns 135-146: candidate growth block; "
            "statistical only"),
    ("135-146", "12 growth-like columns after code column 134; candidate only"),
    ("148", "2 distinct values (1, 2): candidate group/flag; statistical only"),
    ("149", "385 distinct 5+ digit integers (10001, 11001, 11204, 15000 ...): candidate skill "
            "family/group reference; statistical only"),
)

# --- LXJ-612: PreLoadData (fixed CN2025 client, CP949 comments, 26 lines) ---------------------
# 15 #MAPNUM lines (map id + monster kinds the client preloads for the map) become table rows;
# the #MAPEFFECT line and the 10 #EFFECT lines are recorded in the schema ledger only.
PRELOAD_SOURCE = "Client/PreLoadData.bin"
PRELOAD_ROWS = 15
PRELOAD_SOURCE_LINES = 26       # 15 #MAPNUM + 1 #MAPEFFECT + 10 #EFFECT
PRELOAD_TABLE_NAME = "DT_PreLoad"
PRELOAD_TABLE_PATH = "%s/%s" % (TABLE_DIR, PRELOAD_TABLE_NAME)
PRELOAD_CSV = os.path.join(DATA_DIR, "PreLoad.csv")
PRELOAD_SCHEMA_PATH = os.path.join(DATA_DIR, "preload_schema.json")
# Must match FLXJPreLoadRow in Source/LingXuJie/LXJPreLoadTable.h.  "Name" is the row-name column
# UDataTable::GetColumnTitles() exports (Runtime/Engine/Private/DataTable.cpp:959).
PRELOAD_CSV_COLUMNS = ("Name", "MapId", "MonsterCount", "MonsterIds")
PRELOAD_MAP_ID_MIN = 6
PRELOAD_MAP_ID_MAX = 65
PRELOAD_VALUE_TOTAL = 179       # monster ids listed across the 15 #MAPNUM lines
PRELOAD_VALUE_DISTINCT = 33
PRELOAD_VALUE_MIN = 1
PRELOAD_VALUE_MAX = 40
PRELOAD_MAP_EFFECT_MAP = 72
PRELOAD_MAP_EFFECT_COUNT = 9
PRELOAD_GLOBAL_EFFECTS = 10
PRELOAD_FIELDS = (
    ("MapId", "#MAPNUM field 1", "measured",
     "15 unique map ids 6..65 (6,7,8,12,13,15,17,18,19,20,35,40,59,60,65); each has "
     "client/Resource/Map/<id>.ttb and Map<id>.bmhm"),
    ("MonsterCount", "#MAPNUM field 2", "measured",
     "equals the number of listed monster ids on all 15 rows (6..20)"),
    ("MonsterIds", "#MAPNUM fields 3..n", "measured",
     "monster ids the client preloads for the map; 179 values, 33 distinct, 1..40, all resolve in "
     "MonsterList.bin (Assets/Data/Monster.csv). Client reader: CMHMap::LoadPreData "
     "(_Client_LUNA_MHMap.cpp:159-163) reads GetPreDataInfo(MapNum)->Count/Kind[ePreLoad_Monster] "
     "-> GetMonsterListInfo(id) -> ChxName"),
)


# --- LXJ-613: JobSkillList (fixed CN2025 client, UTF-8, 2 lines) ------------------------------
# Two keyword groups (#HWAKUNG / #GEUKMA), each with 42 skill ids; every id resolves in SkillList.
JOB_SKILL_SOURCE = "Resource/JobSkillList.bin"
JOB_SKILL_ROWS = 2
JOB_SKILL_SOURCE_LINES = 2
JOB_SKILL_TABLE_NAME = "DT_JobSkillList"
JOB_SKILL_TABLE_PATH = "%s/%s" % (TABLE_DIR, JOB_SKILL_TABLE_NAME)
JOB_SKILL_CSV = os.path.join(DATA_DIR, "JobSkillList.csv")
JOB_SKILL_SCHEMA_PATH = os.path.join(DATA_DIR, "job_skill_list_schema.json")
# Must match FLXJJobSkillListRow in Source/LingXuJie/LXJJobSkillListTable.h.  "Name" is the
# row-name column: the keyword without its leading '#' (HWAKUNG / GEUKMA).
JOB_SKILL_CSV_COLUMNS = ("Name", "Keyword", "SkillCount", "SkillIds")
JOB_SKILL_KEYWORDS = ("#HWAKUNG", "#GEUKMA")
JOB_SKILL_COUNT_PER_ROW = 42
JOB_SKILL_VALUE_TOTAL = 84
JOB_SKILL_VALUE_DISTINCT = 84
JOB_SKILL_VALUE_MIN = 1204
JOB_SKILL_VALUE_MAX = 5059
JOB_SKILL_FIELDS = (
    ("Keyword", "line field 0 (leading '#')", "measured",
     "literal client keyword; exactly 2 lines #HWAKUNG and #GEUKMA; meaning not proven by any "
     "decompiled consumer (lunaref_utf8 has no reader for this file)"),
    ("SkillCount", "line field 1", "measured",
     "equals the number of listed ids on both rows (42 each; 84 total, 84 distinct, 1204..5059)"),
    ("SkillIds", "line fields 2..n", "measured",
     "84 skill ids; all 84 resolve in SkillList.bin (Assets/Data/Skill.csv); two rows are disjoint"),
)

# --- LXJ-614: TitanRule (fixed CN2025 client, UTF-8, 14 lines) -------------------------------
# 14 self-describing #NAME<TAB>integer engine rules (values 5..600000, 11 distinct).  The key names
# are literal self-descriptions; no consumer source was found (lunaref_utf8 + binary scan 0 hits),
# so units and meaning are NOT interpreted and the values are not consumed by gameplay.
TITAN_RULE_SOURCE = "Resource/TitanRule.bin"
TITAN_RULE_ROWS = 14
TITAN_RULE_SOURCE_LINES = 14
TITAN_RULE_TABLE_NAME = "DT_TitanRule"
TITAN_RULE_TABLE_PATH = "%s/%s" % (TABLE_DIR, TITAN_RULE_TABLE_NAME)
TITAN_RULE_CSV = os.path.join(DATA_DIR, "TitanRule.csv")
TITAN_RULE_SCHEMA_PATH = os.path.join(DATA_DIR, "titan_rule_schema.json")
# Must match FLXJTitanRuleRow in Source/LingXuJie/LXJTitanRuleTable.h.  "Name" is the row-name
# column: the rule name without its leading '#' (TITAN_MAINTAIN_TIME ...).
TITAN_RULE_CSV_COLUMNS = ("Name", "RuleName", "Value")
TITAN_RULE_NAMES = (
    "#TITAN_RECALL_VALID_TIME_ZEROFUEL",
    "#TITAN_RECALL_VALID_TIME_SEAL",
    "#TITAN_RECALL_VALID_TIME_GENERAL",
    "#TITAN_VAMP_VALID_TIME",
    "#TITAN_FUELRATE_FOR_VAMP",
    "#MASTER_LIFERATE_FROM_TITANVAMP",
    "#FUEL_CONVERTRATE_FROM_TITANVAMP",
    "#MASTER_LIFERATE_ALLOWFOR_TITANVAMP",
    "#MASTER_LIFERATE_FOR_TITANCALL",
    "#TITAN_DAMAGE_SHARERATE",
    "#PROB_DECREASE_ENDURANCE",
    "#PROB_DECREASE_ARMOR_ENDURANCE_ATK",
    "#PROB_DECREASE_ARMOR_ENDURANCE_DEF",
    "#TITAN_MAINTAIN_TIME",
)
TITAN_RULE_VALUE_DISTINCT = 11
TITAN_RULE_VALUE_MIN = 5
TITAN_RULE_VALUE_MAX = 600000
TITAN_RULE_FIELDS = (
    ("RuleName", "line field 0 (leading '#')", "measured",
     "literal client rule key; 14 unique #UPPER_SNAKE names in source line order (first "
     "#TITAN_RECALL_VALID_TIME_ZEROFUEL, last #TITAN_MAINTAIN_TIME); no decompiled consumer "
     "found (0 hits in lunaref_utf8 and in the client binaries), so the meaning is only the "
     "name's self-description and is NOT interpreted"),
    ("Value", "line field 1", "measured",
     "plain integer; 14 values, 11 distinct, 5..600000 (TITAN_FUELRATE_FOR_VAMP=5 is the "
     "minimum, TITAN_RECALL_VALID_TIME_GENERAL=600000 the maximum); units (ms? percent?) are "
     "NOT proven and the value is not consumed by gameplay"),
)

ITEM_RARE_SOURCE = "Resource/Item_RareOptionInfo.bin"
ITEM_RARE_ROWS = 14
ITEM_RARE_SOURCE_LINES = 18      # 1 header + 3 @group rows + 14 #KIND rows
ITEM_RARE_GROUP_ROWS = 3
ITEM_RARE_COLUMNS = 39           # @KIND + 19 (Min, STAT) pairs
ITEM_RARE_STATS = 19
ITEM_RARE_TABLE_NAME = "DT_ItemRareOptionInfo"
ITEM_RARE_TABLE_PATH = "%s/%s" % (TABLE_DIR, ITEM_RARE_TABLE_NAME)
ITEM_RARE_CSV = os.path.join(DATA_DIR, "ItemRareOptionInfo.csv")
ITEM_RARE_SCHEMA_PATH = os.path.join(DATA_DIR, "item_rare_option_info_schema.json")
# Must match FLXJItemRareOptionInfoRow in Source/LingXuJie/LXJItemRareOptionInfoTable.h.
# "Name" is the row-name column: the literal kind without its leading '#'.  The 19 stat tokens
# are the literal header tokens (the first Max token is spelled "GENGOL(Max)", the rest are bare
# names, and "EATRH_DF" keeps the client's spelling).
ITEM_RARE_STAT_TOKENS = (
    "GENGOL", "MINCHUB", "CHERYUK", "SIMMEK", "LIFE", "NAERYUK", "SHIELD", "PHYATT", "PHYDEF",
    "FIRE_AT", "EARTH_AT", "IRON_AT", "WATER_AT", "TREE_AT", "FIRE_DF", "EATRH_DF", "IRON_DF",
    "WATER_DF", "TREE_DF",
)
ITEM_RARE_HEADER_TOKENS = (
    ("@KIND",)
    + tuple(
        token
        for index, stat in enumerate(ITEM_RARE_STAT_TOKENS)
        for token in ("Min", stat + "(Max)" if index == 0 else stat)
    )
)
ITEM_RARE_CSV_COLUMNS = (
    ("Name", "Kind", "Section")
    + tuple(
        column
        for stat in ITEM_RARE_STAT_TOKENS
        for column in (stat + "_Min", stat + "_Max")
    )
)
ITEM_RARE_SECTIONS = ("@WEAPONS", "@PROTECTOR", "@ACCESSARY")
ITEM_RARE_KINDS = (
    "#GUM", "#GWUN", "#DOW", "#CHANG", "#GOONG", "#AMGI", "#DRESS", "#HAT", "#SHOES", "#RING",
    "#CAPE", "#NECKLACE", "#ARMLET", "#BELT",
)
ITEM_RARE_VALUE_TOTAL = 532
ITEM_RARE_VALUE_DISTINCT = 26
ITEM_RARE_VALUE_MIN = 0
ITEM_RARE_VALUE_MAX = 7500
ITEM_RARE_FIELDS = (
    ("Kind", "row field 0 (leading '#')", "measured",
     "literal client kind key; 14 unique #UPPER tokens in source row order (first #GUM, last "
     "#BELT); the meaning of each kind code is only the literal name and is NOT interpreted"),
    ("Section", "the nearest preceding single-field '@' row", "measured",
     "literal group row: @WEAPONS groups 6 kinds (GUM..AMGI), @PROTECTOR groups 3 (DRESS, HAT, "
     "SHOES), @ACCESSARY groups 5 (RING, CAPE, NECKLACE, ARMLET, BELT); whether the group means "
     "weapon/armour/accessory is the literal name only and is NOT proven"),
)
for _stat_index, _stat in enumerate(ITEM_RARE_STAT_TOKENS):
    _min_token = ITEM_RARE_HEADER_TOKENS[1 + 2 * _stat_index]
    _max_token = ITEM_RARE_HEADER_TOKENS[2 + 2 * _stat_index]
    ITEM_RARE_FIELDS += (
        (_stat + "_Min", "value column %d (header token %r)" % (2 * _stat_index, _min_token),
         "measured",
         "literal integer from the column whose header token is %r; the client header spells the "
         "pair as (Min, %s), so the 'Min' reading is only the header's own label" % (
             _min_token, _stat)),
        (_stat + "_Max", "value column %d (header token %r)" % (2 * _stat_index + 1, _max_token),
         "measured",
         "literal integer from the column whose header token is %r; the %s reading is only the "
         "header's own label and no consumer of this matrix was found in the decompiled sources" % (
             _max_token, _stat)),
    )

# --- LXJ-616: skillTree (fixed CN2025 client, CP949, 30 lines x 6 fields) --------------------
# 30 lines, 6 tab fields each: <korean tree name><TAB><skill id><TAB><true skill id><TAB>0<TAB>0<TAB>0.
# Every line pairs a base skill with its "true" variant: in SkillList.bin the DisplayName of the
# third-column skill is exactly U+771F + the DisplayName of the second-column skill (30/30), and
# all 60 ids resolve in SkillList.bin.  The korean tree name is kept literally; its meaning is NOT
# interpreted and no decompiled consumer reads this file.
SKILL_TREE_SOURCE = "Resource/skillTree.bin"
SKILL_TREE_ROWS = 30
SKILL_TREE_SOURCE_LINES = 30
SKILL_TREE_SOURCE_FIELDS = 6
SKILL_TREE_TABLE_NAME = "DT_SkillTree"
SKILL_TREE_TABLE_PATH = "%s/%s" % (TABLE_DIR, SKILL_TREE_TABLE_NAME)
SKILL_TREE_CSV = os.path.join(DATA_DIR, "SkillTree.csv")
SKILL_TREE_SCHEMA_PATH = os.path.join(DATA_DIR, "skill_tree_schema.json")
# Must match FLXJSkillTreeRow in Source/LingXuJie/LXJSkillTreeTable.h.  "Name" is the row-name
# column: the decimal base skill id (100, 101 ... 604).  TreeName is the literal CP949 korean name.
SKILL_TREE_CSV_COLUMNS = ("Name", "TreeName", "SkillId", "TrueSkillId")
SKILL_TREE_ENCODING = "cp949"
SKILL_TREE_TRUE_PREFIX = u"\u771f"
SKILL_TREE_TRAILING_ZEROS = 3
SKILL_TREE_SKILL_IDS = (100, 101, 102, 103, 104, 200, 201, 202, 203, 204, 300, 301, 302, 304, 310,
                        400, 401, 402, 403, 404, 500, 501, 502, 503, 510, 600, 601, 602, 603, 604)
SKILL_TREE_TRUE_IDS = (105, 106, 107, 108, 109, 205, 206, 207, 208, 209, 303, 305, 306, 307, 308,
                       405, 406, 407, 408, 409, 504, 505, 506, 507, 508, 605, 606, 607, 608, 609)
SKILL_TREE_SKILL_ID_MIN = 100
SKILL_TREE_SKILL_ID_MAX = 604
SKILL_TREE_TRUE_ID_MIN = 105
SKILL_TREE_TRUE_ID_MAX = 609
SKILL_TREE_FIELDS = (
    ("TreeName", "line field 0 (CP949 korean text)", "measured",
     "literal korean name of the pair, 30 distinct non-empty Hangul syllables (e.g. the first "
     "row names the 100->105 pair); the name is only the client's label and its meaning is NOT "
     "interpreted"),
    ("SkillId", "line field 1", "measured",
     "base skill id; 30 distinct, 100..604, all 30 resolve in SkillList.bin (Assets/Data/Skill.csv)"),
    ("TrueSkillId", "line field 2", "measured",
     "pair target skill id; 30 distinct, 105..609, all 30 resolve in SkillList.bin and the two id "
     "columns are disjoint; for 30/30 rows SkillList DisplayName(TrueSkillId) == U+771F + "
     "DisplayName(SkillId), so the literal reading is 'base skill -> its true variant'"),
)

# --- LXJ-617: DealCashItem_N (fixed CN2025 client, GBK, 402 lines = 1 comment header + 11 -------
# #TAB/#CASHITEM/#TAB_END blocks separated by blank tab-only lines).  The file's own header line
# names the 13 tab fields: //TAB(0~11)  CashID  pos(0~149)  ItemIdx  Count  Name(Line1)
# Name(Line2)  CashPrice  CouponPrice  OriginalPrice  BuyRight  LimitKind  LimitCount.
# No decompiled consumer reads this file (lunaref / client binary scans have no hit); the columns
# are kept literally and their runtime semantics are NOT interpreted.
DEAL_CASH_SOURCE = "Resource/DealCashItem_N.bin"
DEAL_CASH_ROWS = 368
DEAL_CASH_SOURCE_LINES = 402
DEAL_CASH_TABS = 11
DEAL_CASH_SOURCE_FIELDS = 13
DEAL_CASH_TABLE_NAME = "DT_DealCashItem"
DEAL_CASH_TABLE_PATH = "%s/%s" % (TABLE_DIR, DEAL_CASH_TABLE_NAME)
DEAL_CASH_CSV = os.path.join(DATA_DIR, "DealCashItem.csv")
DEAL_CASH_SCHEMA_PATH = os.path.join(DATA_DIR, "deal_cash_item_schema.json")
# Must match FLXJDealCashItemRow in Source/LingXuJie/LXJDealCashItemTable.h.  "Name" is the
# row-name column: the decimal CashID (e.g. 160966001).
DEAL_CASH_CSV_COLUMNS = ("Name", "CashId", "TabIndex", "TabName", "Pos", "ItemIdx", "Count",
                         "NameLine1", "NameLine2", "CashPrice", "CouponPrice", "OriginalPrice",
                         "BuyRight", "LimitKind", "LimitCount")
DEAL_CASH_ENCODING = "gbk"
DEAL_CASH_HEADER_TOKENS = (
    "//TAB(0~11)", "CashID", "pos(0~149)", "ItemIdx", "Count", "Name(Line1)", "Name(Line2)",
    "CashPrice", "CouponPrice", "OriginalPrice", "BuyRight", "LimitKind", "LimitCount")
DEAL_CASH_TAB_NAMES = ("*\u6700\u9ad8\u4f18\u60e0*", "*\u9650\u65f6\u7279\u5356*",
                       "\u798f\u7f18\u9601", "\u7ec4\u5408|\u5f3a\u5316",
                       "\u6210\u957f|\u6d88\u8017", "\u7b26\u6587", "\u5377\u8f74",
                       "\u5934\u9970", "\u670d\u9970", "\u9762\u5177", "\u5ba0\u7269")
DEAL_CASH_TAB_ROWS = (13, 3, 8, 29, 21, 63, 40, 74, 62, 33, 22)
DEAL_CASH_TAB_POS_MAX = (13, 6, 10, 44, 34, 67, 53, 84, 69, 44, 35)
DEAL_CASH_POS_DECLARED_MAX = 149
DEAL_CASH_CASH_ID_MIN = 150461010
DEAL_CASH_CASH_ID_MAX = 261139001
DEAL_CASH_COUNT_HISTOGRAM = {1: 346, 5: 1, 10: 19, 50: 1, 100: 1}
DEAL_CASH_LIMIT_KINDS = (0, 1, 3, 9)
DEAL_CASH_FIELDS = (
    ("CashId", "line field 1 of #CASHITEM (also the row name)", "measured",
     "unique per row (368 distinct, 150461010..261139001); the leading digit matches the price "
     "column: '1' when CashPrice>0 (290 rows), '2' when CouponPrice>0 (78 rows)"),
    ("TabIndex", "#TAB line field 1 (0..10)", "measured",
     "11 blocks in source order; each block ends with #TAB_END; row counts "
     "13/3/8/29/21/63/40/74/62/33/22"),
    ("TabName", "#TAB line field 2", "measured",
     "literal tab label (11 distinct strings; the *...* wrappers and '|' separators are kept as "
     "stored and NOT interpreted as formatting)"),
    ("Pos", "#CASHITEM line field 2", "measured",
     "position inside the tab; unique within each tab, 0..84 overall, per-tab max "
     "13/6/10/44/34/67/53/84/69/44/35 (gaps are allowed; the source header declares pos(0~149))"),
    ("ItemIdx", "#CASHITEM line field 3", "measured",
     "368/368 resolve in ItemList.bin (DT_Item ItemId; 315 distinct)"),
    ("Count", "#CASHITEM line field 4", "measured",
     "stack size; histogram {1:346, 5:1, 10:19, 50:1, 100:1}"),
    ("NameLine1", "#CASHITEM line field 5", "measured",
     "display line 1 (GBK as stored); is a prefix of the ItemList DisplayName on 368/368 rows "
     "and equals it on 65 rows"),
    ("NameLine2", "#CASHITEM line field 6", "measured",
     "display line 2 (GBK as stored, 'NONE' on 39 rows); NameLine1 + NameLine2 (dropping NONE) "
     "equals the ItemList DisplayName on 331 rows and starts with it on 368 rows; the suffix "
     "layout is NOT interpreted"),
    ("CashPrice", "#CASHITEM line field 7", "measured",
     "cash price; >0 on 290 rows; exactly one of CashPrice/CouponPrice is positive on every row"),
    ("CouponPrice", "#CASHITEM line field 8", "measured",
     "coupon price; >0 on 78 rows; exactly one of CashPrice/CouponPrice is positive on every row"),
    ("OriginalPrice", "#CASHITEM line field 9", "measured",
     "0 on all 368 rows (kept for completeness; meaning NOT proven)"),
    ("BuyRight", "#CASHITEM line field 10", "measured",
     "0 on all 368 rows (kept for completeness; meaning NOT proven)"),
    ("LimitKind", "#CASHITEM line field 11", "measured",
     "purchase-limit kind; values 0/1/3/9; ==0 exactly when LimitCount==0 (350 rows); the "
     "NameLine2 texts agree in samples (1 reads per-day, 3 per-month, 9 per-account) but the "
     "runtime meaning is NOT proven"),
    ("LimitCount", "#CASHITEM line field 12", "measured",
     "purchase-limit count for LimitKind; values 0/1/3/5/10/20; nonzero on 18 rows"),
)

# --- LXJ-618: TitanUpgradeInfo (fixed CN2025 client, strict UTF-8, 55 rows x 12 tab fields) -----
# Each line has 12 tab fields and no header: UpgradeId, NextItemId, UpgradeCost, MaterialCount,
# Material1Id, Material1Qty, Material2Id, Material2Qty, Material3Id, Material3Qty, Material4Id,
# Material4Qty.  NextItemId is 0 on the 20 terminal rows and one of the 55 UpgradeId values on
# the 35 non-terminal rows; terminal rows leave fields 4..11 empty (normalized to 0 in the CSV /
# DataTable).  The 55 rows form 20 upgrade chains (15 of length 3, 5 of length 2) whose roots
# equal the 20 distinct third-column ids of TitanPartsKind.bin.  No decompiled consumer or client
# binary reference was found (lunaref / binary scans: 0 hits), so the column meanings are literal
# and the runtime semantics are NOT interpreted.
TITAN_UPGRADE_SOURCE = "Resource/TitanUpgradeInfo.bin"
TITAN_UPGRADE_ROWS = 55
TITAN_UPGRADE_SOURCE_FIELDS = 12
TITAN_UPGRADE_TABLE_NAME = "DT_TitanUpgradeInfo"
TITAN_UPGRADE_TABLE_PATH = "%s/%s" % (TABLE_DIR, TITAN_UPGRADE_TABLE_NAME)
TITAN_UPGRADE_CSV = os.path.join(DATA_DIR, "TitanUpgradeInfo.csv")
TITAN_UPGRADE_SCHEMA_PATH = os.path.join(DATA_DIR, "titan_upgrade_info_schema.json")
# Must match FLXJTitanUpgradeRow in Source/LingXuJie/LXJTitanUpgradeTable.h.  "Name" is the
# row-name column: the decimal UpgradeId (e.g. 55916).
TITAN_UPGRADE_CSV_COLUMNS = ("Name", "UpgradeId", "NextItemId", "UpgradeCost", "MaterialCount",
                             "Material1Id", "Material1Qty", "Material2Id", "Material2Qty",
                             "Material3Id", "Material3Qty", "Material4Id", "Material4Qty")
TITAN_UPGRADE_ENCODING = "utf-8"
TITAN_UPGRADE_ID_MIN = 55916
TITAN_UPGRADE_ID_MAX = 64413
TITAN_UPGRADE_NONTERMINAL_ROWS = 35
TITAN_UPGRADE_TERMINAL_ROWS = 20
TITAN_UPGRADE_COST_HISTOGRAM = {0: 20, 50000: 5, 100000: 5, 150000: 5, 200000: 5, 250000: 5,
                                300000: 5, 350000: 5}
TITAN_UPGRADE_QTY_HISTOGRAM = {1: 5, 2: 5, 3: 5, 4: 5, 5: 5, 6: 5, 7: 5}
TITAN_UPGRADE_MATERIAL_COUNT_HISTOGRAM = {0: 20, 4: 35}
TITAN_UPGRADE_MATERIAL_SETS = (
    ((64220, 64221, 64222, 64223), 7),
    ((64224, 64225, 64226, 64227), 28),
)
TITAN_UPGRADE_MATERIAL_IDS = (64220, 64221, 64222, 64223, 64224, 64225, 64226, 64227)
TITAN_UPGRADE_MATERIAL_PAIRS = 140
TITAN_UPGRADE_ROOTS = (55916, 64362, 64365, 64368, 64370, 64373, 64376, 64379, 64381, 64384,
                       64387, 64390, 64392, 64395, 64398, 64401, 64403, 64406, 64409, 64412)
TITAN_UPGRADE_CHAIN_LENGTH_HISTOGRAM = {2: 5, 3: 15}
TITAN_UPGRADE_CHAINS = 20
TITAN_UPGRADE_PARTS_KIND_SOURCE = "Resource/TitanPartsKind.bin"
TITAN_UPGRADE_FIELDS = (
    ("UpgradeId", "line field 0", "measured",
     "unique per row (55 distinct, 55916..64413; source order is not sorted: 64362 follows "
     "55918); all 20 chain roots appear here; 9/55 values resolve in ItemList.bin"),
    ("NextItemId", "line field 1", "measured",
     "0 on the 20 terminal rows; otherwise one of the 55 UpgradeId values (35 rows, no missing "
     "target, no node has two predecessors); following it from the 20 roots visits all 55 rows "
     "exactly once in 20 chains (15 of length 3, 5 of length 2)"),
    ("UpgradeCost", "line field 2", "measured",
     "0 on terminal rows; nonzero on all 35 non-terminal rows: 50000..350000 in steps of 50000, "
     "each value on exactly 5 rows"),
    ("MaterialCount", "line field 3", "measured",
     "4 on all 35 non-terminal rows, 0 on the 20 terminal rows"),
    ("Material1Id", "line field 4", "measured",
     "first material item id; 8 distinct ids 64220..64227, all 8 resolve in ItemList.bin; "
     "terminal rows leave the field empty (normalized to 0)"),
    ("Material1Qty", "line field 5", "measured",
     "quantity for Material1Id; 1..7, each value on exactly 5 rows; equal to the other three "
     "quantities on every non-terminal row; empty (0) on terminal rows"),
    ("Material2Id", "line field 6", "measured",
     "second material item id; the row material set is one of two groups: 64220..64223 on 7 "
     "rows, 64224..64227 on 28 rows"),
    ("Material2Qty", "line field 7", "measured",
     "quantity for Material2Id; equals Material1Qty on every non-terminal row"),
    ("Material3Id", "line field 8", "measured",
     "third material item id; see Material1Id"),
    ("Material3Qty", "line field 9", "measured",
     "quantity for Material3Id; equals Material1Qty on every non-terminal row"),
    ("Material4Id", "line field 10", "measured",
     "fourth material item id; see Material1Id"),
    ("Material4Qty", "line field 11", "measured",
     "quantity for Material4Id; equals Material1Qty on every non-terminal row"),
)
TITAN_UPGRADE_NOT_INTERPRETED = (
    "why UpgradeCost/MaterialQty have no per-step progression rule (the base cost is chosen per "
    "chain root, k*50000 with k=1..7) is not stated in the source",
    "the runtime meaning of an upgrade, the currency unit of UpgradeCost and which of the 8 "
    "materials unlock which feature are not stated in the source",
    "no decompiled source or client binary reference to TitanUpgradeInfo was found (lunaref "
    "scan: 0 hits), so no consumer is wired to this table",
    "46/55 UpgradeId values and 30/35 NextItemId values do not resolve in ItemList.bin; they "
    "are kept as literal integers",
)

# --- LXJ-619: TitanPartsKind (fixed CN2025 client, strict UTF-8, 92 rows x 3 tab fields) ---------
# Each line has 3 tab fields, no header: ItemId, Kind, UpgradeRootId.  ItemId is the source part
# item id (92 distinct, 60001..64079, ascending in source; all 92 resolve in ItemList.bin).  Kind
# is 0..3 (each value on exactly 23 rows; inside every UpgradeRootId group it reads 0,1,2,3,
# repeated twice in the 3 eight-row groups).  UpgradeRootId is one of the 20 distinct chain-root
# ids of TitanUpgradeInfo.bin (92/92 are UpgradeId values; groups: 17 of 4 rows and 3 of 8 rows:
# 55916 / 64362 / 64365).  No decompiled consumer or client executable reference was found
# (lunaref / client binary scan: 0 hits), so the columns are literal and NOT interpreted.
TITAN_PARTS_KIND_SOURCE = "Resource/TitanPartsKind.bin"
TITAN_PARTS_KIND_ROWS = 92
TITAN_PARTS_KIND_SOURCE_FIELDS = 3
TITAN_PARTS_KIND_TABLE_NAME = "DT_TitanPartsKind"
TITAN_PARTS_KIND_TABLE_PATH = "%s/%s" % (TABLE_DIR, TITAN_PARTS_KIND_TABLE_NAME)
TITAN_PARTS_KIND_CSV = os.path.join(DATA_DIR, "TitanPartsKind.csv")
TITAN_PARTS_KIND_SCHEMA_PATH = os.path.join(DATA_DIR, "titan_parts_kind_schema.json")
# Must match FLXJTitanPartsKindRow in Source/LingXuJie/LXJTitanPartsKindTable.h.  "Name" is the
# row-name column: the decimal ItemId (e.g. 60001).
TITAN_PARTS_KIND_CSV_COLUMNS = ("Name", "ItemId", "Kind", "UpgradeRootId")
TITAN_PARTS_KIND_ENCODING = "utf-8"
TITAN_PARTS_KIND_ITEM_ID_MIN = 60001
TITAN_PARTS_KIND_ITEM_ID_MAX = 64079
TITAN_PARTS_KIND_KIND_HISTOGRAM = {0: 23, 1: 23, 2: 23, 3: 23}
TITAN_PARTS_KIND_KINDS = (0, 1, 2, 3)
TITAN_PARTS_KIND_GROUP_SIZE_HISTOGRAM = {4: 17, 8: 3}
TITAN_PARTS_KIND_EIGHT_ROW_ROOTS = (55916, 64362, 64365)
TITAN_PARTS_KIND_ITEM_HITS = 92
TITAN_PARTS_KIND_ROOT_ITEM_IDS = (64362, 64365, 64368, 64370)
TITAN_PARTS_KIND_ROOT_ITEM_ROWS = 24
TITAN_PARTS_KIND_FIELDS = (
    ("ItemId", "line field 0", "measured",
     "unique per row (92 distinct, 60001..64079); source order is ascending; 60001..60012 and "
     "then 64000..64079 are both consecutive; all 92 resolve in ItemList.bin"),
    ("Kind", "line field 1", "measured",
     "0..3, each value on exactly 23 rows; inside every UpgradeRootId group it reads 0,1,2,3 "
     "repeated (twice in the 3 eight-row groups)"),
    ("UpgradeRootId", "line field 2", "measured",
     "20 distinct ids 55916..64412, identical to the 20 chain-root UpgradeId values of "
     "TitanUpgradeInfo.bin; 92/92 values are TitanUpgradeInfo UpgradeId values; groups: 17 "
     "roots with 4 rows and 3 roots with 8 rows (55916, 64362, 64365); 24/92 rows (4 roots: "
     "64362, 64365, 64368, 64370) resolve in ItemList.bin; no ItemId equals any UpgradeRootId"),
)
TITAN_PARTS_KIND_NOT_INTERPRETED = (
    "the runtime meaning of Kind (0..3) is not stated in the source; whether it denotes part "
    "types, weapon classes or something else is unknown",
    "no decompiled source or client binary reference to TitanPartsKind was found (lunaref scan "
    "and client executable scan: 0 hits), so no consumer is wired to this table",
    "the relationship between the 6xxxx part item id and the 55xxx..64xxx upgrade chain root is "
    "not stated in the source (the two id sets are disjoint); they are kept as literal integers",
    "16 of 20 UpgradeRootId values do not resolve in ItemList.bin while all 92 ItemId values do; "
    "the 24/92 rows whose UpgradeRootId does resolve are kept as literal references",
)

# --- LXJ-620: SkillOptionList (fixed CN2025 client, strict UTF-8, 27 rows x 21 tab fields) -----
# Each line has 21 tab fields, no header: OptionId, Tier, GroupId, Level, OptionSkillId followed by
# 4 (Attr, Value) pairs with unused pairs zero-padded at the tail.  OptionId is 1..27 consecutive;
# OptionSkillId is 10800..10826 consecutive (10800..10812 are also SkillList SkillId rows and
# SkillList column 149 references them from SkillId 800..812).  (Tier, GroupId, Level) has 27
# distinct triples: 9 groups of 3 rows with Level 1,2,3.  Attr codes are 1..10; values are decimal
# literals.  No decompiled consumer or client executable reference was found (lunaref / client
# binary scan: 0 hits), so the columns are literal and NOT interpreted.
SKILL_OPTION_SOURCE = "Resource/SkillOptionList.bin"
SKILL_OPTION_ROWS = 27
SKILL_OPTION_SOURCE_FIELDS = 21
SKILL_OPTION_TABLE_NAME = "DT_SkillOptionList"
SKILL_OPTION_TABLE_PATH = "%s/%s" % (TABLE_DIR, SKILL_OPTION_TABLE_NAME)
SKILL_OPTION_CSV = os.path.join(DATA_DIR, "SkillOptionList.csv")
SKILL_OPTION_SCHEMA_PATH = os.path.join(DATA_DIR, "skill_option_list_schema.json")
# Must match FLXJSkillOptionRow in Source/LingXuJie/LXJSkillOptionTable.h.  "Name" is the
# row-name column: the decimal OptionId (e.g. 1).
SKILL_OPTION_CSV_COLUMNS = ("Name", "OptionId", "Tier", "GroupId", "Level", "OptionSkillId",
                            "Attr1", "Value1", "Attr2", "Value2", "Attr3", "Value3",
                            "Attr4", "Value4")
SKILL_OPTION_ENCODING = "utf-8"
SKILL_OPTION_OPTION_ID_MIN = 1
SKILL_OPTION_OPTION_ID_MAX = 27
SKILL_OPTION_OPTION_SKILL_ID_MIN = 10800
SKILL_OPTION_OPTION_SKILL_ID_MAX = 10826
SKILL_OPTION_TIER_HISTOGRAM = {1: 9, 2: 18}
SKILL_OPTION_GROUP_HISTOGRAM = {1: 3, 3: 6, 4: 3, 11: 3, 12: 3, 13: 3, 14: 3, 15: 3}
SKILL_OPTION_LEVEL_HISTOGRAM = {1: 9, 2: 9, 3: 9}
SKILL_OPTION_TIER_GROUPS = {1: (1, 3, 4), 2: (3, 11, 12, 13, 14, 15)}
SKILL_OPTION_GROUP_SIZE = 3
SKILL_OPTION_FULL_PAIR_OPTION_IDS = (1, 2, 3, 13, 14, 15, 16, 17, 18)
SKILL_OPTION_PAIR_COUNT_HISTOGRAM = {3: 18, 4: 9}
SKILL_OPTION_ATTR_HISTOGRAM = {1: 12, 2: 12, 3: 6, 4: 3, 5: 6, 6: 12, 7: 12, 8: 3,
                               9: 12, 10: 12}
SKILL_OPTION_ATTR_CODES = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10)
SKILL_OPTION_SKILL_LIST_COLUMN = 149
SKILL_OPTION_SKILL_LIST_REF_ROWS = tuple(range(800, 813))
SKILL_OPTION_SKILL_ID_HITS = tuple(range(10800, 10813))
SKILL_OPTION_FIELDS = (
    ("OptionId", "line field 0", "measured",
     "unique primary key, 27 rows, 1..27 consecutive and ascending in source; row name"),
    ("Tier", "line field 1", "measured",
     "1 on 9 rows, 2 on 18 rows; Tier 1 groups {1,3,4}, Tier 2 groups {3,11,12,13,14,15}"),
    ("GroupId", "line field 2", "measured",
     "8 distinct ids 1,3,4,11..15; histogram {1:3, 3:6, 4:3, 11:3, 12:3, 13:3, 14:3, 15:3}; "
     "(Tier, GroupId) has 9 groups of 3 rows each"),
    ("Level", "line field 3", "measured",
     "1,2,3 on 9 rows each; inside every (Tier, GroupId) group the 3 rows read Level 1,2,3; "
     "(Tier, GroupId, Level) has 27 distinct triples"),
    ("OptionSkillId", "line field 4", "measured",
     "10800..10826 consecutive and ascending in source; 13/27 (10800..10812) are also SkillList "
     "SkillId rows; SkillList column 149 references 10800..10812 from SkillId 800..812 "
     "(13 rows); 10813..10826 are not referenced by SkillList"),
    ("Attr1..4", "line fields 5,7,9,11", "measured",
     "4 non-zero pairs on 9 rows (OptionId 1,2,3,13..18) and 3 pairs on 18 rows; zero pairs "
     "(0/0) are strictly at the tail; Attr codes are 1..10 with histogram "
     "{1:12, 2:12, 3:6, 4:3, 5:6, 6:12, 7:12, 8:3, 9:12, 10:12}"),
    ("Value1..4", "line fields 6,8,10,12", "measured",
     "decimal literals carried as source text; both integers (100, -50, 1000) and decimals "
     "(0.03, -0.02, 0.1, -150) occur; 0 marks an unused pair; the unit is unknown"),
)
SKILL_OPTION_NOT_INTERPRETED = (
    "the runtime meaning of Tier, GroupId and Level is not stated in the source",
    "the meaning of Attr codes 1..10 and the unit of Value (percent, points, seconds?) are not "
    "stated in the source",
    "the relationship between OptionSkillId (10800..10826) and the SkillList rows they name is "
    "not stated; only 13 of 27 OptionSkillId values exist as SkillList SkillId rows and "
    "SkillList column 149 references exactly those 13 from SkillId 800..812",
    "no decompiled source or client binary reference to SkillOptionList was found (lunaref scan "
    "and client executable scan: 0 hits), so no consumer is wired to this table",
)

# --- LXJ-621: itembreak (fixed CN2025 client, strict UTF-8, 204 rows x 5 tab fields) -------------
# Each line has 5 tab fields, no header: ItemId, Kind, Amount, TargetItemId, TargetAmount.  ItemId
# is the unique primary key (204 distinct, 40003..61865, not sorted) and both ItemId and
# TargetItemId resolve in ItemList.bin (408/408 references).  Kind is 1 on all 204 rows;
# TargetAmount equals Amount on all 204 rows; 38 distinct TargetItemId values (40001..51510) and
# 30 of them are also ItemId rows (8 are not: 40001, 40002, 50100, 50200, 50224, 50464, 50500,
# 51510).  ItemId != TargetItemId on all rows.  No decompiled consumer or client executable
# reference was found (lunaref / client binary scan: 0 hits), so the column semantics (a higher
# item breaking into a lower item x N is a HYPOTHESIS) are NOT interpreted.
ITEM_BREAK_SOURCE = "Resource/itembreak.bin"
ITEM_BREAK_ROWS = 204
ITEM_BREAK_SOURCE_FIELDS = 5
ITEM_BREAK_TABLE_NAME = "DT_ItemBreak"
ITEM_BREAK_TABLE_PATH = "%s/%s" % (TABLE_DIR, ITEM_BREAK_TABLE_NAME)
ITEM_BREAK_CSV = os.path.join(DATA_DIR, "ItemBreak.csv")
ITEM_BREAK_SCHEMA_PATH = os.path.join(DATA_DIR, "item_break_schema.json")
# Must match FLXJItemBreakRow in Source/LingXuJie/LXJItemBreakTable.h.  "Name" is the row-name
# column: the decimal ItemId (e.g. 50101).
ITEM_BREAK_CSV_COLUMNS = ("Name", "ItemId", "Kind", "Amount", "TargetItemId", "TargetAmount")
ITEM_BREAK_ENCODING = "utf-8"
ITEM_BREAK_ITEM_ID_MIN = 40003
ITEM_BREAK_ITEM_ID_MAX = 61865
ITEM_BREAK_KIND_VALUES = (1,)
ITEM_BREAK_AMOUNT_MIN = 2
ITEM_BREAK_AMOUNT_MAX = 500
ITEM_BREAK_AMOUNT_HISTOGRAM = {2: 17, 3: 22, 4: 121, 6: 22, 8: 2, 10: 8, 15: 1, 16: 1, 25: 1,
                               32: 1, 50: 1, 64: 1, 80: 1, 128: 1, 150: 1, 256: 1, 280: 1, 500: 1}
ITEM_BREAK_TARGET_ID_MIN = 40001
ITEM_BREAK_TARGET_ID_MAX = 51510
ITEM_BREAK_TARGET_DISTINCT = 38
ITEM_BREAK_TARGET_ALSO_ROW_IDS = 30
ITEM_BREAK_TARGET_NOT_ROW_IDS = (40001, 40002, 50100, 50200, 50224, 50464, 50500, 51510)
ITEM_BREAK_FIELDS = (
    ("ItemId", "line field 0", "measured",
     "unique primary key, 204 rows, 40003..61865 (source order is not sorted), 204/204 resolve "
     "in ItemList; row name"),
    ("Kind", "line field 1", "measured", "1 on all 204 rows; meaning NOT interpreted"),
    ("Amount", "line field 2", "measured",
     "18 values 2..500, histogram {2:17, 3:22, 4:121, 6:22, 8:2, 10:8, 15:1, 16:1, 25:1, 32:1, "
     "50:1, 64:1, 80:1, 128:1, 150:1, 256:1, 280:1, 500:1}; equals TargetAmount on all 204 "
     "rows; unit and role NOT interpreted"),
    ("TargetItemId", "line field 3", "measured",
     "38 distinct values 40001..51510, all resolve in ItemList; 30 of the 38 are also ItemId "
     "rows of this table and 8 are not (40001, 40002, 50100, 50200, 50224, 50464, 50500, "
     "51510); never equal to ItemId"),
    ("TargetAmount", "line field 4", "measured",
     "equals Amount on all 204 rows; unit and role NOT interpreted"),
)
ITEM_BREAK_NOT_INTERPRETED = (
    "the runtime meaning of Kind (always 1) is not stated in the source",
    "the direction and business meaning of the (ItemId, TargetItemId, Amount/TargetAmount) "
    "relation are not stated in the source; the shape is consistent with a higher item breaking "
    "into a lower item x N, but that is an unproven hypothesis",
    "no decompiled source or client binary reference to itembreak was found (lunaref scan and "
    "client executable scan: 0 hits), so no consumer is wired to this table",
)

# LXJ-622: Resource/itemReinforceList.bin (CMHFile base 20150413 AES-256-ECB zero key, strict
# UTF-8, 40 lines x 4 tab fields, no header, CRLF line ends, no trailing newline).  ItemId is
# unique in two ascending runs 50000..50019 and 50050..50069 (50020..50049 absent; 40/40 resolve
# in ItemList).  Code is 1..20 twice each; both runs carry the same permutation (20, 15, 16, 17,
# 18, 19, 1, 2, 13, 14, 7, 5, 6, 3, 4, 8, 9, 10, 11, 12).  Value1 (15 distinct decimals, one
# trailing space on all 40 fields) and Value2 (15 distinct decimals, one trailing space on 39 of
# 40 fields) are carried as text.  Measured relations only: the same-Code row 50 ids higher is 2x
# on 19/20 pairs (exception 50010 1666.7/16.67 -> 50060 3333.3/33.33), and Value2 equals
# Value1/100 on 38/40 rows (exceptions 50010 16.67 vs 16.667 and 50060 33.33 vs 33.333).  No
# decompiled consumer or client executable reference was found (lunaref / client binary scan:
# 0 hits for itemReinforceList/itemReinforce; the 3 Reinforce hits are UI window names), so the
# runtime meaning of Code/Value1/Value2 is NOT interpreted.
ITEM_REINFORCE_LIST_SOURCE = "Resource/itemReinforceList.bin"
ITEM_REINFORCE_LIST_ROWS = 40
ITEM_REINFORCE_LIST_SOURCE_FIELDS = 4
ITEM_REINFORCE_LIST_TABLE_NAME = "DT_ItemReinforceList"
ITEM_REINFORCE_LIST_TABLE_PATH = "%s/%s" % (TABLE_DIR, ITEM_REINFORCE_LIST_TABLE_NAME)
ITEM_REINFORCE_LIST_CSV = os.path.join(DATA_DIR, "ItemReinforceList.csv")
ITEM_REINFORCE_LIST_SCHEMA_PATH = os.path.join(DATA_DIR, "item_reinforce_list_schema.json")
# Must match FLXJItemReinforceListRow in Source/LingXuJie/LXJItemReinforceListTable.h.  "Name" is
# the row-name column: the decimal ItemId (e.g. 50000).
ITEM_REINFORCE_LIST_CSV_COLUMNS = ("Name", "ItemId", "Code", "Value1", "Value2")
ITEM_REINFORCE_LIST_ENCODING = "utf-8"
ITEM_REINFORCE_LIST_ITEM_ID_MIN = 50000
ITEM_REINFORCE_LIST_ITEM_ID_MAX = 50069
ITEM_REINFORCE_LIST_BLOCK_ONE_IDS = tuple(range(50000, 50020))
ITEM_REINFORCE_LIST_BLOCK_TWO_IDS = tuple(range(50050, 50070))
ITEM_REINFORCE_LIST_CODE_SEQUENCE = (20, 15, 16, 17, 18, 19, 1, 2, 13, 14, 7, 5, 6, 3, 4, 8, 9,
                                     10, 11, 12)
ITEM_REINFORCE_LIST_CODE_MIN = 1
ITEM_REINFORCE_LIST_CODE_MAX = 20
ITEM_REINFORCE_LIST_VALUE1_LITERALS = ("0.30", "0.60", "1.50", "3.00", "12.0", "24.0", "30.0",
                                       "60.0", "120.0", "240.0", "500.0", "1000.0", "1666.7",
                                       "2000.0", "3333.3")
ITEM_REINFORCE_LIST_VALUE2_LITERALS = ("0.0030", "0.0060", "0.015", "0.030", "0.120", "0.240",
                                       "0.30", "0.60", "1.20", "2.40", "5.0", "10.0", "16.67",
                                       "20.0", "33.33")
ITEM_REINFORCE_LIST_TRAILING_SPACE_FIELD2 = 40
ITEM_REINFORCE_LIST_TRAILING_SPACE_FIELD3 = 39
ITEM_REINFORCE_LIST_ROWS_WITHOUT_TRAILING_SPACE_FIELD3 = (40,)
ITEM_REINFORCE_LIST_DOUBLED_PAIRS = 19
ITEM_REINFORCE_LIST_DOUBLED_EXCEPTIONS = ((50010, 50060),)
ITEM_REINFORCE_LIST_DIV100_EXACT_ROWS = 38
ITEM_REINFORCE_LIST_DIV100_EXCEPTIONS = (
    (50010, "1666.7", "16.67", "16.667"),
    (50060, "3333.3", "33.33", "33.333"),
)
ITEM_REINFORCE_LIST_FIELDS = (
    ("ItemId", "line field 0", "measured",
     "unique primary key, 40 rows, 50000..50069 in two ascending runs (50000..50019 and "
     "50050..50069; 50020..50049 absent), 40/40 resolve in ItemList; row name"),
    ("Code", "line field 1", "measured",
     "integer 1..20, each on exactly 2 rows; both 20-row runs carry the same permutation "
     "sequence (20, 15, 16, 17, 18, 19, 1, 2, 13, 14, 7, 5, 6, 3, 4, 8, 9, 10, 11, 12); "
     "meaning NOT interpreted"),
    ("Value1", "line field 2", "measured",
     "decimal literal carried as text; 15 distinct values 0.30..3333.3 (1 decimal on 28 rows, "
     "2 on 12); every source field carries one trailing space (stripped in CSV); the same-Code "
     "row 50 ids higher equals 2x Value1 on 19/20 pairs, exception 50010 (1666.7) -> 50060 "
     "(3333.3); unit and meaning NOT interpreted"),
    ("Value2", "line field 3", "measured",
     "decimal literal carried as text; 15 distinct values 0.0030..33.33 (1/2/3/4 decimals on "
     "4/14/12/10 rows); 39/40 source fields carry one trailing space (row 50069 has none); "
     "equals Value1/100 on 38/40 rows, exceptions 50010 (16.67 vs 16.667) and 50060 (33.33 vs "
     "33.333), both Value1/100 rounded to 2 decimals; doubles across the same 19/20 pairs as "
     "Value1; unit and meaning NOT interpreted"),
)
ITEM_REINFORCE_LIST_NOT_INTERPRETED = (
    "the runtime meaning of Code (1..20, twice each), Value1 and Value2 is not stated in the "
    "source; the 2x relation between the two 20-row runs and the ~Value2 = Value1/100 relation "
    "are measurements only, not a proven formula",
    "no decompiled source or client binary reference to itemReinforceList was found (lunaref "
    "scan and client executable scan: 0 hits for itemReinforceList/itemReinforce; 3 hits for "
    "Reinforce are UI window names in cScriptManager.cpp / cWindowManager.cpp / "
    "cWindowManager.h), so no consumer is wired to this table",
)

# LXJ-623: Resource/PetBuffList.bin (CMHFile base 20230131, AES-256-ECB zero key, strict UTF-8).
# 565 lines: line 1 is a count header ("564" + 5 empty tab fields) and lines 2..565 are 564 data
# rows x 6 integer tab fields, CRLF, no trailing newline.  Field 0 = 1..564 consecutive unique
# ascending (row name); field 1 equals field 0 on all 564 rows; field 2 has 31 distinct values
# 1..29,32,33; field 3 has 25 distinct values 3..100 (100 on 493 rows); field 4 has 100 distinct
# values 2..140; field 5 is 0 on all 564 rows.  No decompiled consumer or client binary
# reference was found (lunaref / client binary scan: 0 hits for PetBuffList/PetBuff/PetList/
# PetMergeList), so none of the six fields' runtime meaning is interpreted.
PET_BUFF_LIST_SOURCE = "Resource/PetBuffList.bin"
PET_BUFF_LIST_ROWS = 564
PET_BUFF_LIST_SOURCE_LINES = 565
PET_BUFF_LIST_SOURCE_FIELDS = 6
PET_BUFF_LIST_TABLE_NAME = "DT_PetBuffList"
PET_BUFF_LIST_TABLE_PATH = "%s/%s" % (TABLE_DIR, PET_BUFF_LIST_TABLE_NAME)
PET_BUFF_LIST_CSV = os.path.join(DATA_DIR, "PetBuffList.csv")
PET_BUFF_LIST_SCHEMA_PATH = os.path.join(DATA_DIR, "pet_buff_list_schema.json")
# Must match FLXJPetBuffListRow in Source/LingXuJie/LXJPetBuffListTable.h.  "Name" is the
# row-name column: the decimal EntryId (e.g. 1).
PET_BUFF_LIST_CSV_COLUMNS = ("Name", "EntryId", "EntryIdCopy", "GroupId", "Value1", "Value2",
                             "Flag")
PET_BUFF_LIST_ENCODING = "utf-8"
PET_BUFF_LIST_ENTRY_ID_MIN = 1
PET_BUFF_LIST_ENTRY_ID_MAX = 564
PET_BUFF_LIST_GROUP_ID_HISTOGRAM = {
    1: 30, 2: 23, 3: 27, 4: 9, 5: 3, 6: 29, 7: 3, 8: 3, 9: 3, 10: 28, 11: 28, 12: 25, 13: 25,
    14: 24, 15: 21, 16: 15, 17: 17, 18: 17, 19: 17, 20: 21, 21: 21, 22: 16, 23: 24, 24: 18,
    25: 21, 26: 21, 27: 21, 28: 18, 29: 18, 32: 9, 33: 9,
}
PET_BUFF_LIST_VALUE1_HISTOGRAM = {
    3: 2, 5: 1, 6: 2, 7: 1, 8: 1, 9: 1, 10: 32, 11: 1, 12: 2, 14: 2, 15: 1, 16: 2, 17: 1,
    18: 2, 19: 1, 20: 3, 21: 2, 22: 3, 23: 2, 24: 2, 25: 2, 26: 2, 27: 2, 28: 1, 100: 493,
}
PET_BUFF_LIST_VALUE2_HISTOGRAM = {
    2: 1, 3: 4, 4: 1, 5: 12, 6: 5, 7: 6, 8: 6, 9: 6, 10: 18, 11: 3, 12: 4, 13: 5, 14: 7,
    15: 17, 16: 5, 17: 7, 18: 7, 19: 6, 20: 25, 21: 8, 22: 9, 23: 5, 24: 6, 25: 18, 26: 10,
    27: 11, 28: 3, 29: 2, 30: 19, 31: 5, 32: 7, 33: 5, 34: 3, 35: 12, 36: 2, 37: 9, 38: 4,
    39: 2, 40: 17, 41: 1, 42: 7, 43: 6, 44: 4, 45: 13, 46: 1, 47: 7, 48: 7, 49: 3, 50: 18,
    51: 1, 52: 4, 53: 5, 54: 2, 55: 10, 56: 3, 57: 6, 58: 4, 59: 1, 60: 13, 61: 2, 62: 2,
    63: 1, 64: 1, 65: 7, 66: 2, 67: 3, 68: 1, 69: 1, 70: 8, 71: 1, 72: 1, 73: 3, 75: 4,
    76: 2, 77: 1, 80: 9, 83: 2, 85: 5, 86: 2, 87: 1, 90: 9, 93: 3, 95: 3, 96: 3, 100: 12,
    103: 5, 105: 3, 106: 5, 110: 7, 113: 5, 115: 2, 116: 5, 120: 7, 123: 3, 125: 2, 126: 3,
    130: 4, 133: 2, 136: 2, 140: 2,
}
PET_BUFF_LIST_FIELDS = (
    ("EntryId", "line field 0", "measured",
     "unique primary key, 564 rows, 1..564 consecutive ascending; row name"),
    ("EntryIdCopy", "line field 1", "measured",
     "equals EntryId on all 564 rows; meaning NOT interpreted"),
    ("GroupId", "line field 2", "measured",
     "integer, 31 distinct values 1..29,32,33 (30 and 31 absent); histogram recorded in the "
     "schema; rows of the same value are NOT contiguous in file order (94 runs); meaning NOT "
     "interpreted"),
    ("Value1", "line field 3", "measured",
     "integer, 25 distinct values 3..100, value 100 on 493 rows; histogram recorded in the "
     "schema; unit and meaning NOT interpreted"),
    ("Value2", "line field 4", "measured",
     "integer, 100 distinct values 2..140; histogram recorded in the schema; unit and meaning "
     "NOT interpreted"),
    ("Flag", "line field 5", "measured",
     "integer 0 on all 564 rows; meaning NOT interpreted"),
)
PET_BUFF_LIST_NOT_INTERPRETED = (
    "the runtime meaning of GroupId (1..29,32,33), Value1 (3..100), Value2 (2..140), Flag "
    "(always 0) and the EntryIdCopy == EntryId identity is not stated in the source; the "
    "histograms and identities are measurements only, not a proven game rule",
    "no decompiled source or client binary reference to PetBuffList was found (lunaref scan and "
    "client executable scan: 0 hits for PetBuffList/PetBuff/PetList/PetMergeList), so no "
    "consumer is wired to this table",
    "the cross reference scan of small integers against SkillList/ItemList/MonsterList ids was "
    "inconclusive (every GroupId/Value1 value falls inside the SkillList/MonsterList id domain) "
    "and is recorded as a coincidence only",
)

# LXJ-624: Resource/GuildPointPlustimeList.bin (CMHFile base 20150413, AES-256-ECB zero key,
# strict GBK).  174 B -> 151 B, 6 lines x 6 tab fields, CRLF, no trailing newline: line 1 is the
# count header ("4" + 5 empty fields), line 2 is six empty fields, lines 3..6 are 4 data rows of
# 6 tab fields: EntryId, Kind, DisplayName, Value1, Value2, Value3:
#   1 0 [门派]技能点20%        60 7000 20
#   2 1 [门派]武功经验20%      60 7000 20
#   3 2 [门派]角色经验20%      60 8500 20
#   4 3 [门派]攻击伤害上升10%  60 9500 10
# EntryId = 1..4 unique ascending; Kind = 0..3; Value1 = 60 on all 4 rows; Value2 has 3 distinct
# values 7000/8500/9500; Value3 has 2 distinct values 20/10 and equals the decimal digits written
# inside DisplayName on 4/4 rows (measured, not proven to be a game rule).  No decompiled consumer
# or client binary reference was found (client scan 5031 files / lunaref 116 files: 0 hits for
# GuildPointPlustimeList/GuildPointPlus/PlustimeList/GuildPoint), so none of the six columns'
# runtime meaning is interpreted.
GUILD_POINT_PLUS_TIME_SOURCE = "Resource/GuildPointPlustimeList.bin"
GUILD_POINT_PLUS_TIME_ROWS = 4
GUILD_POINT_PLUS_TIME_SOURCE_LINES = 6
GUILD_POINT_PLUS_TIME_SOURCE_FIELDS = 6
GUILD_POINT_PLUS_TIME_TABLE_NAME = "DT_GuildPointPlusTimeList"
GUILD_POINT_PLUS_TIME_TABLE_PATH = "%s/%s" % (TABLE_DIR, GUILD_POINT_PLUS_TIME_TABLE_NAME)
GUILD_POINT_PLUS_TIME_CSV = os.path.join(DATA_DIR, "GuildPointPlusTimeList.csv")
GUILD_POINT_PLUS_TIME_SCHEMA_PATH = os.path.join(DATA_DIR,
                                                  "guild_point_plus_time_list_schema.json")
# Must match FLXJGuildPointPlusTimeListRow in Source/LingXuJie/LXJGuildPointPlusTimeListTable.h.
# "Name" is the row-name column: the decimal EntryId (e.g. 1).
GUILD_POINT_PLUS_TIME_CSV_COLUMNS = ("Name", "EntryId", "Kind", "DisplayName", "Value1", "Value2",
                                     "Value3")
GUILD_POINT_PLUS_TIME_ENCODING = "gbk"
GUILD_POINT_PLUS_TIME_ENTRY_ID_MIN = 1
GUILD_POINT_PLUS_TIME_ENTRY_ID_MAX = 4
GUILD_POINT_PLUS_TIME_KIND_MIN = 0
GUILD_POINT_PLUS_TIME_KIND_MAX = 3
GUILD_POINT_PLUS_TIME_VALUE1 = 60
GUILD_POINT_PLUS_TIME_VALUE2_VALUES = (7000, 8500, 9500)
GUILD_POINT_PLUS_TIME_VALUE3_VALUES = (20, 20, 20, 10)
GUILD_POINT_PLUS_TIME_FIELDS = (
    ("EntryId", "line field 0", "measured",
     "unique primary key, 4 rows, 1..4 consecutive ascending; row name"),
    ("Kind", "line field 1", "measured",
     "integer, 0..3 (0,1,2,3 once each); meaning NOT interpreted"),
    ("DisplayName", "line field 2", "measured",
     "GBK display name kept verbatim ('[门派]技能点20%', '[门派]武功经验20%', "
     "'[门派]角色经验20%', '[门派]攻击伤害上升10%'; GBK byte lengths 15/17/17/21); the bracket "
     "prefix and the trailing percent text are literal source text and NOT interpreted"),
    ("Value1", "line field 3", "measured",
     "integer 60 on all 4 rows; unit and meaning NOT interpreted"),
    ("Value2", "line field 4", "measured",
     "integer, 3 distinct values 7000/8500/9500 (7000 on two rows); unit and meaning NOT "
     "interpreted"),
    ("Value3", "line field 5", "measured",
     "integer, 20/20/20/10; equals the decimal digits written in DisplayName on 4/4 rows; "
     "unit and meaning NOT interpreted"),
)
GUILD_POINT_PLUS_TIME_NOT_INTERPRETED = (
    "the runtime meaning of Kind (0..3), Value1 (always 60), Value2 (7000/8500/9500) and Value3 "
    "(20/20/20/10) is not stated anywhere in the source; the equality of Value3 with the digits "
    "written in DisplayName (4/4 rows) is a measurement only, not a proven game rule",
    "the bracket prefix '[门派]' and the trailing percent text are literal GBK text kept as "
    "stored; they are not parsed into faction or percentage fields",
    "no decompiled source or client binary reference to GuildPointPlustimeList was found (client "
    "5031-file scan / 2523792160 B and lunaref scan 116 files: 0 hits for "
    "GuildPointPlustimeList/GuildPointPlus/PlustimeList/GuildPoint), so no consumer is wired to "
    "this table",
)

# LXJ-625: Resource/Jobskill.bin (CMHFile base 20040308, simple decode, strict UTF-8).
# 466 B -> 452 B, 13 lines x 14 tab fields, CRLF, trailing CRLF, every field decimal, no header or
# blank line.  Line field 0 is EntryId 1..13 (unique, ascending); line fields 1..13 are
# Value1..Value13.  All 13 value columns are nondecreasing; line fields 2,4,6,7,9,10,12 are 0 on
# every row; Value1 = 60..100, Value3 = 0..100, Value5 = 0..100, Value8 = 0..100, Value11 = 0..90
# and Value13 = 0..60.  No decompiled consumer or client binary reference to Jobskill was found
# (client + lunaref scan: 0 hits for Jobskill/JobSkillList/jobskill; JobSkill only hits the UI
# dialog names cJobSkillDlg / $JOBSKILLDLG / WT_JOBSKILL_DLG), so none of the columns' runtime
# meaning is interpreted.
JOBSKILL_SOURCE = "Resource/Jobskill.bin"
JOBSKILL_ROWS = 13
JOBSKILL_SOURCE_LINES = 13
JOBSKILL_SOURCE_FIELDS = 14
JOBSKILL_TABLE_NAME = "DT_JobSkill"
JOBSKILL_TABLE_PATH = "%s/%s" % (TABLE_DIR, JOBSKILL_TABLE_NAME)
JOBSKILL_CSV = os.path.join(DATA_DIR, "JobSkill.csv")
JOBSKILL_SCHEMA_PATH = os.path.join(DATA_DIR, "job_skill_schema.json")
# Must match FLXJJobSkillRow in Source/LingXuJie/LXJJobSkillTable.h.
# "Name" is the row-name column: the decimal EntryId (e.g. 1).
JOBSKILL_CSV_COLUMNS = ("Name", "EntryId", "Value1", "Value2", "Value3", "Value4", "Value5",
                        "Value6", "Value7", "Value8", "Value9", "Value10", "Value11", "Value12",
                        "Value13")
JOBSKILL_ENCODING = "utf-8"
JOBSKILL_ENTRY_ID_MIN = 1
JOBSKILL_ENTRY_ID_MAX = 13
JOBSKILL_VALUE_MIN = 0
JOBSKILL_VALUE_MAX = 100
JOBSKILL_ALL_ZERO_FIELDS = (2, 4, 6, 7, 9, 10, 12)
JOBSKILL_FIELDS = (
    ("EntryId", "line field 0", "measured",
     "unique primary key, 13 rows, 1..13 consecutive ascending; row name"),
    ("Value1", "line field 1", "measured",
     "integer 60..100 (60,70,80,90 once each, 100 on 9 rows), nondecreasing; unit and meaning "
     "NOT interpreted"),
    ("Value2", "line field 2", "measured",
     "integer 0 on all 13 rows; unit and meaning NOT interpreted"),
    ("Value3", "line field 3", "measured",
     "integer 0..100 (100 on 7 rows), nondecreasing; unit and meaning NOT interpreted"),
    ("Value4", "line field 4", "measured",
     "integer 0 on all 13 rows; unit and meaning NOT interpreted"),
    ("Value5", "line field 5", "measured",
     "integer 0..100 (100 on 5 rows), nondecreasing; unit and meaning NOT interpreted"),
    ("Value6", "line field 6", "measured",
     "integer 0 on all 13 rows; unit and meaning NOT interpreted"),
    ("Value7", "line field 7", "measured",
     "integer 0 on all 13 rows; unit and meaning NOT interpreted"),
    ("Value8", "line field 8", "measured",
     "integer 0..100 (100 on 2 rows), nondecreasing; unit and meaning NOT interpreted"),
    ("Value9", "line field 9", "measured",
     "integer 0 on all 13 rows; unit and meaning NOT interpreted"),
    ("Value10", "line field 10", "measured",
     "integer 0 on all 13 rows; unit and meaning NOT interpreted"),
    ("Value11", "line field 11", "measured",
     "integer 0..90 (0 on 9 rows), nondecreasing; unit and meaning NOT interpreted"),
    ("Value12", "line field 12", "measured",
     "integer 0 on all 13 rows; unit and meaning NOT interpreted"),
    ("Value13", "line field 13", "measured",
     "integer 0..60 (0 on 11 rows), nondecreasing; unit and meaning NOT interpreted"),
)
JOBSKILL_NOT_INTERPRETED = (
    "the runtime meaning of Value1..Value13 is not stated anywhere in the source; the only "
    "measured facts are their ranges and that every column is nondecreasing over the 13 rows",
    "line fields 2,4,6,7,9,10,12 are 0 on all 13 rows; the zeros are kept verbatim rather than "
    "dropped",
    "no decompiled source or client binary reference to Jobskill was found (client and lunaref "
    "scan: 0 hits for Jobskill/JobSkillList/jobskill; JobSkill only hits the UI dialog names "
     "cJobSkillDlg/$JOBSKILLDLG/WT_JOBSKILL_DLG), so no consumer is wired to this table",
)

# LXJ-626: Resource/UniqueItemMixList.bin (CMHFile base 20040308, simple decode, strict UTF-8).
# 7698 B -> 7684 B, 126 lines x 14 tab fields, CRLF, no trailing newline, every field decimal, no
# header or blank line.  Line field 0 is ResultItemId 37500..65095 (126 distinct, ascending);
# line field 1 is ResultCount = 1 on all rows; line field 2 is BaseItemId (18 values, each on 7
# rows); line field 3 is BaseCount = 1 on all rows; line fields 4,6,8,10,12 are Item1Id..Item5Id;
# line fields 5,7,9,11,13 are Item1Count..Item5Count.  Item1Id == ResultItemId + 1 on all 126
# rows, the seven odd fields sum to 102 on every row, and every even item id resolves in
# UniqueItemOptionList.bin (411 ids 37500..65168).  No decompiled consumer or client binary
# reference to UniqueItemMixList was found (client + lunaref scan: 0 hits for
# UniqueItemMixList/UniqueItemMix/UniqueItemOptionList/UniqueItemOption/uniqueitemmix), so none
# of the columns' runtime meaning is interpreted.
UNIQUE_ITEM_MIX_SOURCE = "Resource/UniqueItemMixList.bin"
UNIQUE_ITEM_MIX_ROWS = 126
UNIQUE_ITEM_MIX_SOURCE_LINES = 126
UNIQUE_ITEM_MIX_SOURCE_FIELDS = 14
UNIQUE_ITEM_MIX_TABLE_NAME = "DT_UniqueItemMixList"
UNIQUE_ITEM_MIX_TABLE_PATH = "%s/%s" % (TABLE_DIR, UNIQUE_ITEM_MIX_TABLE_NAME)
UNIQUE_ITEM_MIX_CSV = os.path.join(DATA_DIR, "UniqueItemMixList.csv")
UNIQUE_ITEM_MIX_SCHEMA_PATH = os.path.join(DATA_DIR, "unique_item_mix_list_schema.json")
# Must match FLXJUniqueItemMixRow in Source/LingXuJie/LXJUniqueItemMixTable.h.
# "Name" is the row-name column: the decimal ResultItemId (e.g. 37500).
UNIQUE_ITEM_MIX_CSV_COLUMNS = ("Name", "ResultItemId", "ResultCount", "BaseItemId", "BaseCount",
                               "Item1Id", "Item1Count", "Item2Id", "Item2Count", "Item3Id",
                               "Item3Count", "Item4Id", "Item4Count", "Item5Id", "Item5Count")
UNIQUE_ITEM_MIX_ENCODING = "utf-8"
UNIQUE_ITEM_MIX_RESULT_ID_MIN = 37500
UNIQUE_ITEM_MIX_RESULT_ID_MAX = 65095
UNIQUE_ITEM_MIX_BASE_IDS = (37500, 37521, 37900, 37921, 38300, 38321, 38700, 38721, 39000,
                            39021, 39400, 39421, 64971, 64992, 65013, 65034, 65055, 65076)
UNIQUE_ITEM_MIX_ROWS_PER_BASE = 7
UNIQUE_ITEM_MIX_COUNT_SUM = 102
UNIQUE_ITEM_MIX_ITEM1_COUNT_HISTOGRAM = {10: 36, 15: 36, 20: 36, 25: 18}
UNIQUE_ITEM_MIX_ITEM2_COUNT_HISTOGRAM = {24: 18, 30: 36, 32: 36, 38: 36}
UNIQUE_ITEM_MIX_ITEM3_COUNT_HISTOGRAM = {24: 54, 26: 36, 30: 36}
UNIQUE_ITEM_MIX_ITEM4_COUNT_HISTOGRAM = {21: 36, 23: 54, 25: 36}
UNIQUE_ITEM_MIX_ITEM5_COUNT_HISTOGRAM = {1: 36, 2: 36, 3: 36, 4: 18}
UNIQUE_ITEM_MIX_ITEM2_ID_DISTINCT = 72
UNIQUE_ITEM_MIX_ITEM3_ID_DISTINCT = 72
UNIQUE_ITEM_MIX_ITEM4_ID_DISTINCT = 72
UNIQUE_ITEM_MIX_ITEM5_ID_DISTINCT = 72
UNIQUE_ITEM_MIX_OPTION_IDS = 411
UNIQUE_ITEM_MIX_OPTION_ID_MIN = 37500
UNIQUE_ITEM_MIX_OPTION_ID_MAX = 65168
UNIQUE_ITEM_MIX_FIELDS = (
    ("ResultItemId", "line field 0", "measured",
     "unique primary key, 126 rows, 37500..65095 ascending; row name; 126/126 in "
     "UniqueItemOptionList ids; 31/126 in ItemList; semantic label NOT interpreted"),
    ("ResultCount", "line field 1", "measured",
     "integer 1 on all 126 rows; unit and meaning NOT interpreted"),
    ("BaseItemId", "line field 2", "measured",
     "18 distinct values (37500..65076, listed in the schema) each on 7 rows; 126/126 in "
     "UniqueItemOptionList ids; 28/126 in ItemList; semantic label NOT interpreted"),
    ("BaseCount", "line field 3", "measured",
     "integer 1 on all 126 rows; unit and meaning NOT interpreted"),
    ("Item1Id", "line field 4", "measured",
     "126 distinct values 37501..65096 ascending, equals ResultItemId + 1 on all 126 rows; "
     "126/126 in UniqueItemOptionList ids; 31/126 in ItemList; semantic label NOT interpreted"),
    ("Item1Count", "line field 5", "measured",
     "histogram {10:36, 15:36, 20:36, 25:18}; unit and meaning NOT interpreted"),
    ("Item2Id", "line field 6", "measured",
     "72 distinct values 37505..65084, each on 1 or 2 rows; 126/126 in UniqueItemOptionList ids; "
     "30/126 in ItemList; semantic label NOT interpreted"),
    ("Item2Count", "line field 7", "measured",
     "histogram {24:18, 30:36, 32:36, 38:36}; unit and meaning NOT interpreted"),
    ("Item3Id", "line field 8", "measured",
     "72 distinct values, each on 1 or 2 rows; 126/126 in UniqueItemOptionList ids; 35/126 in "
     "ItemList; semantic label NOT interpreted"),
    ("Item3Count", "line field 9", "measured",
     "histogram {24:54, 26:36, 30:36}; unit and meaning NOT interpreted"),
    ("Item4Id", "line field 10", "measured",
     "72 distinct values, each on 1 or 2 rows; 126/126 in UniqueItemOptionList ids; 35/126 in "
     "ItemList; semantic label NOT interpreted"),
    ("Item4Count", "line field 11", "measured",
     "histogram {21:36, 23:54, 25:36}; unit and meaning NOT interpreted"),
    ("Item5Id", "line field 12", "measured",
     "72 distinct values, each on 1 or 2 rows; 126/126 in UniqueItemOptionList ids; 35/126 in "
     "ItemList; semantic label NOT interpreted"),
    ("Item5Count", "line field 13", "measured",
     "histogram {1:36, 2:36, 3:36, 4:18}; unit and meaning NOT interpreted"),
)
UNIQUE_ITEM_MIX_NOT_INTERPRETED = (
    "the runtime meaning of the 14 columns (ResultItemId/ResultCount/BaseItemId/BaseCount/"
    "Item1Id..Item5Count) is not stated anywhere in the source; the column names are descriptive "
    "labels only, the measured facts are their ranges, histograms, ordering and relations",
    "the seven odd fields (ResultCount, BaseCount, Item1Count..Item5Count) sum to 102 on every "
    "row; whether 102 is a probability base, a weight total or a quota is NOT proven",
    "every even item id (ResultItemId, BaseItemId, Item1Id..Item5Id) resolves in "
    "UniqueItemOptionList.bin (411 ids 37500..65168), and 19..35 of each per-column distinct "
    "ids also resolve in ItemList.bin; the relationship between the two tables is NOT proven",
    "no decompiled source or client binary reference to UniqueItemMixList was found (client "
    "and lunaref scan: 0 hits for UniqueItemMixList/UniqueItemMix/UniqueItemOptionList/"
    "UniqueItemOption/uniqueitemmix), so no consumer is wired to this table",
)

# --- LXJ-627: UniqueItemOptionList.bin ---------------------------------------
UNIQUE_ITEM_OPTION_SOURCE = "Resource/UniqueItemOptionList.bin"
UNIQUE_ITEM_OPTION_ROWS = 411
UNIQUE_ITEM_OPTION_SOURCE_LINES = 411
UNIQUE_ITEM_OPTION_SOURCE_FIELDS = 20
UNIQUE_ITEM_OPTION_TABLE_NAME = "DT_UniqueItemOptionList"
UNIQUE_ITEM_OPTION_TABLE_PATH = "%s/%s" % (TABLE_DIR, UNIQUE_ITEM_OPTION_TABLE_NAME)
UNIQUE_ITEM_OPTION_CSV = os.path.join(DATA_DIR, "UniqueItemOptionList.csv")
UNIQUE_ITEM_OPTION_SCHEMA_PATH = os.path.join(DATA_DIR, "unique_item_option_list_schema.json")
# Must match FLXJUniqueItemOptionRow in Source/LingXuJie/LXJUniqueItemOptionTable.h.
# "Name" is the row-name column: the decimal OptionId (e.g. 37500).
UNIQUE_ITEM_OPTION_CSV_COLUMNS = (
    "Name", "OptionId", "ModelFile", "WorldModelFile", "Flag1", "Flag2", "MixBaseId",
    "Value1", "Value2", "Value3", "Value4", "Value5", "Value6", "Value7",
    "Value8", "Value9", "Value10", "Value11", "Value12", "Value13", "Value14")
UNIQUE_ITEM_OPTION_ENCODING = "utf-8"
UNIQUE_ITEM_OPTION_ID_MIN = 37500
UNIQUE_ITEM_OPTION_ID_MAX = 65168
UNIQUE_ITEM_OPTION_MODEL_DISTINCT = 47
UNIQUE_ITEM_OPTION_MODEL_NOFILE = 41
UNIQUE_ITEM_OPTION_MODEL_SUFFIX_HISTOGRAM = {".MOD": 205, ".chx": 165}
UNIQUE_ITEM_OPTION_FLAG1_ZERO_ROWS = 147
UNIQUE_ITEM_OPTION_FLAG2_ZERO_ROWS = 255
UNIQUE_ITEM_OPTION_FLAG_COMBINATIONS = {(1, 1): 156, (1, 0): 108, (0, 0): 147}
UNIQUE_ITEM_OPTION_MIX_BASE_NONZERO_ROWS = 72
UNIQUE_ITEM_OPTION_MIX_BASE_ROWS_EACH = 4
UNIQUE_ITEM_OPTION_VALUE_RANGES = (
    (-50, 300), (-50, 150), (0, 25), (-35, 50), (-9, 10), (-6, 7), (-8, 10),
    (-8, 10), (0, 0), (-35, 50), (-12, 15), (0, 0), (0, 5), (0, 200))
UNIQUE_ITEM_OPTION_VALUE_ZERO_ROWS = (
    342, 368, 328, 342, 224, 324, 256, 316, 411, 343, 364, 411, 369, 385)
UNIQUE_ITEM_OPTION_VALUE_DISTINCT = (17, 14, 6, 14, 14, 12, 14, 19, 1, 14, 13, 1, 6, 12)
UNIQUE_ITEM_OPTION_ZERO_COLUMNS = (14, 17)
UNIQUE_ITEM_OPTION_ROW_NONZERO_HISTOGRAM = {1: 104, 2: 132, 3: 109, 4: 54, 5: 12}
UNIQUE_ITEM_OPTION_FIELDS = (
    ("OptionId", "line field 0", "measured",
     "unique primary key, 411 distinct ascending values 37500..65168; row name; 130/411 in "
     "ItemList; all 378 distinct even item ids of UniqueItemMixList resolve here; semantic "
     "label NOT interpreted"),
    ("ModelFile", "line field 1", "measured",
     "text; 47 distinct values, 'nofile' on 41 rows; suffix histogram .MOD 205 / .chx 165 / "
     "nofile 41; none of the 46 file names exists anywhere in the client tree; semantic label "
     "NOT interpreted"),
    ("WorldModelFile", "line field 2", "measured",
     "text; 47 distinct values, 'nofile' on 41 rows; equals ModelFile on the 41 nofile rows and "
     "equals 'w_' + ModelFile[2:] on 369 of the remaining 370 rows (single exception "
     "'m65166.chx' -> 'w65166.chx'); semantic label NOT interpreted"),
    ("Flag1", "line field 3", "measured",
     "integer 0/1 only; 0 on 147 rows, 1 on 264 rows; pairs with Flag2 and MixBaseId; meaning "
     "NOT interpreted"),
    ("Flag2", "line field 4", "measured",
     "integer 0/1 only; 0 on 255 rows, 1 on 156 rows; (Flag1,Flag2) = (1,1) 156, (1,0) 108, "
     "(0,0) 147, (0,1) never; meaning NOT interpreted"),
    ("MixBaseId", "line field 5", "measured",
     "integer; 0 on 339 rows; the 72 non-zero rows carry the 18 UniqueItemMixList BaseItemId "
     "values, 4 rows each; every non-zero row has Flag1=0 and Flag2=0; meaning NOT interpreted"),
    ("Value1", "line field 6", "measured",
     "integer -50..300, 342 zero rows, 17 distinct values; meaning and unit NOT interpreted"),
    ("Value2", "line field 7", "measured",
     "integer -50..150, 368 zero rows, 14 distinct values; meaning and unit NOT interpreted"),
    ("Value3", "line field 8", "measured",
     "integer 0..25, 328 zero rows, 6 distinct values; meaning and unit NOT interpreted"),
    ("Value4", "line field 9", "measured",
     "integer -35..50, 342 zero rows, 14 distinct values; meaning and unit NOT interpreted"),
    ("Value5", "line field 10", "measured",
     "integer -9..10, 224 zero rows, 14 distinct values; meaning and unit NOT interpreted"),
    ("Value6", "line field 11", "measured",
     "integer -6..7, 324 zero rows, 12 distinct values; meaning and unit NOT interpreted"),
    ("Value7", "line field 12", "measured",
     "integer -8..10, 256 zero rows, 14 distinct values; meaning and unit NOT interpreted"),
    ("Value8", "line field 13", "measured",
     "integer -8..10, 316 zero rows, 19 distinct values; meaning and unit NOT interpreted"),
    ("Value9", "line field 14", "measured",
     "0 on all 411 rows (all-zero column); placeholder or reserved meaning NOT proven"),
    ("Value10", "line field 15", "measured",
     "integer -35..50, 343 zero rows, 14 distinct values; meaning and unit NOT interpreted"),
    ("Value11", "line field 16", "measured",
     "integer -12..15, 364 zero rows, 13 distinct values; meaning and unit NOT interpreted"),
    ("Value12", "line field 17", "measured",
     "0 on all 411 rows (all-zero column); placeholder or reserved meaning NOT proven"),
    ("Value13", "line field 18", "measured",
     "integer 0..5, 369 zero rows, 6 distinct values; meaning and unit NOT interpreted"),
    ("Value14", "line field 19", "measured",
     "integer 0..200, 385 zero rows, 12 distinct values; meaning and unit NOT interpreted"),
)
UNIQUE_ITEM_OPTION_NOT_INTERPRETED = (
    "the runtime meaning of Flag1, Flag2, MixBaseId and Value1..Value14 is not stated anywhere "
    "in the source; the column names are descriptive labels only, the measured facts are their "
    "ranges, zero counts and relations",
    "columns 14 and 17 are 0 on all 411 rows; whether they are placeholders or reserved fields "
    "is NOT proven",
    "the 72 non-zero MixBaseId rows carry the same 18 values as UniqueItemMixList.BaseItemId "
    "and have Flag1=0 and Flag2=0; the business relation between option rows and mix rows is "
    "NOT proven",
    "the ModelFile/WorldModelFile names (.chx/.MOD) are not present anywhere in the client "
    "tree (0/92 rows); whether they are legacy asset names is NOT proven",
    "no decompiled source or client binary reference to UniqueItemOptionList was found (client "
    "and lunaref scan: 0 hits for UniqueItemOptionList/UniqueItemOption/uniqueitemoption), so "
    "no consumer is wired to this table",
)

SKILL_AREA_LIST_SOURCE = "Resource/SkillAreaList.bin"
SKILL_AREA_LIST_ROWS = 3
SKILL_AREA_LIST_SOURCE_LINES = 3
SKILL_AREA_LIST_SOURCE_FIELDS = 2
SKILL_AREA_LIST_TABLE_NAME = "DT_SkillAreaList"
SKILL_AREA_LIST_TABLE_PATH = "%s/%s" % (TABLE_DIR, SKILL_AREA_LIST_TABLE_NAME)
SKILL_AREA_LIST_CSV = os.path.join(DATA_DIR, "SkillAreaList.csv")
SKILL_AREA_LIST_SCHEMA_PATH = os.path.join(DATA_DIR, "skill_area_list_schema.json")
SKILL_AREA_LIST_CSV_COLUMNS = ("Name", "SkillAreaId", "FilePath")
SKILL_AREA_LIST_ENCODING = "utf-8"
SKILL_AREA_LIST_ID_MIN = 1
SKILL_AREA_LIST_ID_MAX = 3
SKILL_AREA_LIST_PATH_DISTINCT = 3
SKILL_AREA_LIST_FILES_PRESENT = 3
SKILL_AREA_LIST_FILES_EXACT_CASE = 1
SKILL_AREA_LIST_FILE_SIZES = (279, 373, 610)
SKILL_AREA_LIST_ON_DISK_NAMES = ("11x11_wall.bsad", "13x13_Spikewall.bsad",
                                 "17X17_lineAttack.bsad")
SKILL_AREA_LIST_FIELDS = (
    ("SkillAreaId", "line field 0", "measured",
     "integer 1..3, 3 distinct ascending values; meaning and unit NOT interpreted"),
    ("FilePath", "line field 1", "measured",
     "literal path string Resource/SkillArea/<name>.bsad; 3 distinct values; the referenced "
     "files exist under client/Resource/SkillArea case-insensitively 3/3 but exact-case only "
     "1/3; runtime loading semantics NOT interpreted"),
)
SKILL_AREA_LIST_NOT_INTERPRETED = (
    "the runtime meaning of SkillAreaId and FilePath is not stated anywhere in the source; "
    "whether this is a skill area resource table is a hypothesis",
    "the three referenced .bsad files exist under client/Resource/SkillArea (279/373/610 "
    "bytes) but their content is not parsed and how the client loads them is NOT proven",
    "two source paths differ in letter case from the on-disk file names "
    "(13x13_spikewall.bsad vs 13x13_Spikewall.bsad, 17x17_lineAttack.bsad vs "
    "17X17_lineAttack.bsad); the literal source text is frozen unchanged",
    "no decompiled source or client binary reference to SkillAreaList was found (client and "
    "lunaref scan: 0 hits for SkillAreaList/SkillAreaList.bin/.bsad), so no consumer is wired "
    "to this table",
)

GUILD_LEVEL_SOURCE = "Resource/GuildLevel.bin"
GUILD_LEVEL_ROWS = 4
GUILD_LEVEL_SOURCE_LINES = 4
GUILD_LEVEL_TABLE_NAME = "DT_GuildLevel"
GUILD_LEVEL_TABLE_PATH = "%s/%s" % (TABLE_DIR, GUILD_LEVEL_TABLE_NAME)
GUILD_LEVEL_CSV = os.path.join(DATA_DIR, "GuildLevel.csv")
GUILD_LEVEL_SCHEMA_PATH = os.path.join(DATA_DIR, "guild_level_schema.json")
GUILD_LEVEL_CSV_COLUMNS = ("Name", "EntryId", "Value")
GUILD_LEVEL_ENCODING = "utf-8"
GUILD_LEVEL_VALUES = (100000, 300000, 500000, 1000000)
GUILD_LEVEL_FIELDS = (
    ("EntryId", "line number (1-based, implicit; source has no id column)", "measured",
     "derived 1-based line number 1..4 used as the row key; meaning and unit NOT interpreted"),
    ("Value", "line field 0 (whole line)", "measured",
     "one bare canonical decimal integer per line (no separator); measured values "
     "100000 / 300000 / 500000 / 1000000, 4 distinct strictly ascending; meaning and unit "
     "NOT interpreted"),
)
GUILD_LEVEL_NOT_INTERPRETED = (
    "each line is a single bare integer with no column separator; the 1-based line number is "
    "exposed as EntryId only as a row key, not as a source field",
    "the runtime meaning of the 4 integers (100000..1000000) and any unit is not stated "
    "anywhere in the source; whether they are guild level thresholds is a hypothesis",
    "no decompiled source or client binary reference to GuildLevel.bin was found (client and "
    "lunaref scan: GuildLevel.bin 0 hits; the 3 GuildLevel hits are only the GuildLevelUp UI "
    "dialog: cScriptManager.cpp / cWindowManager.cpp / cWindowManager.h CGuildLevelUpDialog "
    "and Data/Interface/Windows/GuildLevelUp.bin), so no consumer is wired to this table",
)

QUEST_REGEN_SOURCE = "Resource/QuestScript/QuestRegen.bin"
QUEST_REGEN_ROWS = 16
QUEST_REGEN_SOURCE_LINES = 128
QUEST_REGEN_SOURCE_BLOCKS = 16
QUEST_REGEN_TABLE_NAME = "DT_QuestRegen"
QUEST_REGEN_TABLE_PATH = "%s/%s" % (TABLE_DIR, QUEST_REGEN_TABLE_NAME)
QUEST_REGEN_CSV = os.path.join(DATA_DIR, "QuestRegen.csv")
QUEST_REGEN_SCHEMA_PATH = os.path.join(DATA_DIR, "quest_regen_schema.json")
QUEST_REGEN_CSV_COLUMNS = ("Name", "Regentype", "Condition", "MonsterArg", "MonsterId",
                           "Radius", "OnePosX", "OnePosY", "PosType", "PosX", "PosY", "PosTail")
QUEST_REGEN_ENCODING = "utf-8"
QUEST_REGEN_TAG_ORDER = ("#CONDITION", "#MONSTER", "#RADIUS", "#ONEPOS", "#POSITION")
QUEST_REGEN_MONSTER_IDS = (163, 162, 164, 165, 179, 180, 179, 180, 399, 399, 399, 400, 400, 400,
                           400, 400)
QUEST_REGEN_RADIUS = (10, 10, 10, 10, 10, 10, 10, 10, 5, 5, 5, 5, 5, 5, 5, 5)
QUEST_REGEN_ONE_POS = (
    ("2628.10", "2729.10"), ("10419.97", "2791.87"),
    ("2628.10", "2729.10"), ("10419.97", "2791.87"),
    ("2628.10", "2729.10"), ("2628.10", "2729.10"),
    ("10419.97", "2791.87"), ("10419.97", "2791.87"),
    ("4600.10", "5300.10"), ("5100.10", "5000.10"),
    ("5000.10", "3800.10"), ("4300.10", "3500.10"),
    ("3600.10", "3600.10"), ("3300.10", "4400.10"),
    ("3500.10", "5200.10"), ("4200.10", "5900.10"),
)
QUEST_REGEN_POSITION = (0, "12499.63", "5933.75", 10)
QUEST_REGEN_FIELDS = (
    ("Regentype", "block header `$REGENTYPE\\t<n>` (value token)", "measured",
     "integer 1..16; also the row name; meaning and unit NOT interpreted"),
    ("Condition", "#CONDITION directive token 1", "measured",
     "1 on all 16 blocks (all-one column); meaning NOT interpreted"),
    ("MonsterArg", "#MONSTER directive token 1", "measured",
     "1 on all 16 blocks (all-one column); meaning NOT interpreted"),
    ("MonsterId", "#MONSTER directive token 2", "measured",
     "16 values 163,162,164,165,179,180,179,180,399,399,399,400,400,400,400,400; 8 distinct "
     "ids (162,163,164,165,179,180,399,400), 16/16 present in MonsterList (Monster.csv 659 rows)"),
    ("Radius", "#RADIUS directive token 1", "measured",
     "10 on Regentype 1-8 and 5 on Regentype 9-16; 2 distinct values; meaning and unit NOT "
     "interpreted"),
    ("OnePosX", "#ONEPOS directive token 1", "measured",
     "2-decimal literal string, 10 distinct values (e.g. 2628.10, 10419.97); meaning and "
     "unit NOT interpreted"),
    ("OnePosY", "#ONEPOS directive token 2", "measured",
     "2-decimal literal string, 10 distinct values (e.g. 2729.10, 2791.87); meaning and "
     "unit NOT interpreted"),
    ("PosType", "#POSITION directive token 1", "measured",
     "0 on all 16 blocks (all-zero column); placeholder or reserved meaning NOT proven"),
    ("PosX", "#POSITION directive token 2", "measured",
     "12499.63 on all 16 blocks (constant); meaning and unit NOT interpreted"),
    ("PosY", "#POSITION directive token 3", "measured",
     "5933.75 on all 16 blocks (constant); meaning and unit NOT interpreted"),
    ("PosTail", "#POSITION directive token 4", "measured",
     "10 on all 16 blocks (all-ten column); meaning NOT interpreted"),
)
QUEST_REGEN_NOT_INTERPRETED = (
    "the runtime meaning of the five directives (#CONDITION, #MONSTER, #RADIUS, #ONEPOS, "
    "#POSITION) and of their tokens is not stated anywhere in the source; the column names "
    "are descriptive labels only, the measured facts are their literal values and ranges",
    "whether this table is a monster respawn/spawn-area script named QuestRegen is a "
    "hypothesis; the 16 blocks are only known to carry one MonsterId each with literal "
    "coordinate/radius tokens",
    "OnePosX/OnePosY and PosX/PosY are frozen as the source's literal decimal strings (two "
    "fraction digits, e.g. 2628.10); no unit, coordinate system or float conversion is proven",
    "no decompiled source or client binary reference to QuestRegen was found (client and "
    "lunaref scan: 0 hits for QuestRegen/QuestRegen.bin/REGENTYPE/ONEPOS), so no consumer is "
    "wired to this table",
)

INS_DG_RANK_SOURCE = "Resource/InsDungeonScript/InsDGRankStandard.bin"
INS_DG_RANK_ROWS = 9
INS_DG_RANK_SOURCE_LINES = 9
INS_DG_RANK_SOURCE_FIELDS = 9
INS_DG_RANK_TABLE_NAME = "DT_InsDGRankStandard"
INS_DG_RANK_TABLE_PATH = "%s/%s" % (TABLE_DIR, INS_DG_RANK_TABLE_NAME)
INS_DG_RANK_CSV = os.path.join(DATA_DIR, "InsDGRankStandard.csv")
INS_DG_RANK_SCHEMA_PATH = os.path.join(DATA_DIR, "ins_dg_rank_standard_schema.json")
INS_DG_RANK_CSV_COLUMNS = ("Name", "EntryId", "Value1", "Value2", "Value3", "Value4", "Value5",
                           "Value6", "Value7", "Value8")
INS_DG_RANK_ENCODING = "utf-8"
INS_DG_RANK_VALUES = (
    (1, 720000, 780000, 900000, 1000000, 100, 90, 80, 60),
    (2, 780000, 900000, 1140000, 1300000, 120, 105, 90, 65),
    (3, 1860000, 1890000, 1980000, 2100000, 270, 245, 220, 190),
    (4, 2100000, 2220000, 2520000, 2700000, 230, 210, 185, 150),
    (5, 2400000, 2800000, 3200000, 3500000, 900, 650, 600, 500),
    (6, 720000, 780000, 900000, 1000000, 100, 90, 80, 60),
    (7, 720000, 780000, 900000, 1000000, 100, 90, 80, 60),
    (8, 720000, 780000, 900000, 1000000, 100, 90, 80, 60),
    (9, 720000, 780000, 900000, 1000000, 100, 90, 80, 60),
)
INS_DG_RANK_FIELDS = (
    ("EntryId", "tab field 0", "measured",
     "1..9 consecutive (also the row name); meaning and unit NOT interpreted"),
    ("Value1", "tab field 1", "measured",
     "720000..2400000, 5 distinct values; in every row Value1 < Value2 < Value3 < Value4; "
     "rows 6-9 repeat row 1; meaning and unit NOT interpreted"),
    ("Value2", "tab field 2", "measured",
     "780000..2800000, 5 distinct values; in every row Value2 < Value3 < Value4; rows 6-9 "
     "repeat row 1; meaning and unit NOT interpreted"),
    ("Value3", "tab field 3", "measured",
     "900000..3200000, 5 distinct values; in every row Value3 < Value4; rows 6-9 repeat row 1; "
     "meaning and unit NOT interpreted"),
    ("Value4", "tab field 4", "measured",
     "1000000..3500000, 5 distinct values; largest of Value1..Value4 in every row; rows 6-9 "
     "repeat row 1; meaning and unit NOT interpreted"),
    ("Value5", "tab field 5", "measured",
     "100..900, 5 distinct values; in every row Value5 > Value6 > Value7 > Value8; rows 6-9 "
     "repeat row 1; meaning and unit NOT interpreted"),
    ("Value6", "tab field 6", "measured",
     "90..650, 5 distinct values; in every row Value6 > Value7 > Value8; rows 6-9 repeat row "
     "1; meaning and unit NOT interpreted"),
    ("Value7", "tab field 7", "measured",
     "80..600, 5 distinct values; in every row Value7 > Value8; rows 6-9 repeat row 1; meaning "
     "and unit NOT interpreted"),
    ("Value8", "tab field 8", "measured",
     "60..500, 5 distinct values; smallest of Value5..Value8 in every row; rows 6-9 repeat row "
     "1; meaning and unit NOT interpreted"),
)
INS_DG_RANK_NOT_INTERPRETED = (
    "the runtime meaning of Value1..Value8 is not stated anywhere in the source; the column "
    "names are positional labels only (whether they are score thresholds, rank limits, rewards, "
    "percentages or time limits is a hypothesis)",
    "rows 6-9 are value-identical to row 1 (only the EntryId column differs); whether the "
    "client treats them as defaults, unused slots or duplicates is NOT proven",
    "no decompiled source or client binary reference to InsDGRankStandard was found (client and "
    "lunaref scan: 0 hits for InsDGRankStandard/InsDGRank/RankStandard/RankStd/RankInfo; the 2 "
    "RankDlg hits are the GuildRankDialog entries in cWindowManager.cpp/.h), so no consumer is "
    "wired to this table",
    "the five companion InsDungeonScript tables (InsDGClearRequital, InsDGMission, "
    "InsDGMissionString, InsDG_EntranceCondition, InsDungeonInfo) are blocked under version "
    "base 15042016 and were not parsed or used",
    "the literal 1000000 also appears in GuildLevel.bin row 4, but that numeric coincidence is "
    "not evidence of any relation between the two tables",
)


FULL_MOON_RATE_SOURCE = "Resource/FullMoonRate.bin"
FULL_MOON_RATE_ROWS = 3
FULL_MOON_RATE_SOURCE_LINES = 3
FULL_MOON_RATE_TABLE_NAME = "DT_FullMoonRate"
FULL_MOON_RATE_TABLE_PATH = "%s/%s" % (TABLE_DIR, FULL_MOON_RATE_TABLE_NAME)
FULL_MOON_RATE_CSV = os.path.join(DATA_DIR, "FullMoonRate.csv")
FULL_MOON_RATE_SCHEMA_PATH = os.path.join(DATA_DIR, "full_moon_rate_schema.json")
FULL_MOON_RATE_CSV_COLUMNS = ("Name", "Key", "Value")
FULL_MOON_RATE_ENCODING = "utf-8"
FULL_MOON_RATE_VERSION_BASE = 20150413
FULL_MOON_RATE_MODE = "aes-256-ecb-zero-key"
FULL_MOON_RATE_VALUES = (
    ("DUN", 0),
    ("CHINESECAKE", 60),
    ("NOTHING", 40),
)
FULL_MOON_RATE_FIELDS = (
    ("Key", "first tab token, leading # stripped", "measured",
     "DUN / CHINESECAKE / NOTHING, 3 distinct; also the row name; meaning NOT interpreted"),
    ("Value", "last tab token", "measured",
     "0 / 60 / 40 as bare canonical decimal integers; unit and meaning NOT interpreted"),
)
FULL_MOON_RATE_NOT_INTERPRETED = (
    "the runtime meaning of Key (DUN / CHINESECAKE / NOTHING) is not stated anywhere in the "
    "source; whether DUN means a dungeon, CHINESECAKE a mooncake event and NOTHING the no-event "
    "state is a hypothesis",
    "the runtime meaning and unit of Value (0 / 60 / 40) is not stated anywhere in the source; "
    "whether it is a percentage, rate, weight or duration is a hypothesis",
    "row 1 carries an empty tab token between the key and the value (#DUN<TAB><TAB>0) while rows "
    "2-3 have a single tab; whether the empty token is a reserved field is NOT proven",
    "no decompiled source or client binary reference to FullMoonRate was found (client + "
    "lunaref scan of 5147 files / 2525423033 B: 0 hits for FullMoonRate/FullMoon/FULLMOON/"
    "CHINESECAKE/NOTHING), so no consumer is wired to this table",
)


# --- LXJ-645: FlagNpcInfo (fixed CN2025 client, strict UTF-8, 17 lines) ---------------------
# `Resource/FlagNpcInfo.bin` is a CMHFile 20040308 simple record (80 B -> 66 B, strict UTF-8):
# two `#` blocks (GTDAY_FLG / SGDAY_FLG), each followed by 7 single-integer lines, separated by
# one empty line, CRLF x 16, no trailing newline.  Block key = row name; each block becomes one
# CSV row with Value1..Value7.  No consumer was found (client + lunaref text scan: 0 hits), so
# the meaning of the two keys and the 7 values is NOT interpreted.
FLAG_NPC_INFO_SOURCE = "Resource/FlagNpcInfo.bin"
FLAG_NPC_INFO_ROWS = 2
FLAG_NPC_INFO_SOURCE_LINES = 17
FLAG_NPC_INFO_VALUE_LINES = 14
FLAG_NPC_INFO_BLANK_LINES = 1
FLAG_NPC_INFO_VALUES_PER_BLOCK = 7
FLAG_NPC_INFO_TABLE_NAME = "DT_FlagNpcInfo"
FLAG_NPC_INFO_TABLE_PATH = "%s/%s" % (TABLE_DIR, FLAG_NPC_INFO_TABLE_NAME)
FLAG_NPC_INFO_CSV = os.path.join(DATA_DIR, "FlagNpcInfo.csv")
FLAG_NPC_INFO_SCHEMA_PATH = os.path.join(DATA_DIR, "flag_npc_info_schema.json")
FLAG_NPC_INFO_CSV_COLUMNS = ("Name", "Key", "Value1", "Value2", "Value3", "Value4",
                             "Value5", "Value6", "Value7")
FLAG_NPC_INFO_ENCODING = "utf-8"
FLAG_NPC_INFO_VERSION_BASE = 20040308
FLAG_NPC_INFO_MODE = "simple"
FLAG_NPC_INFO_VALUES = (
    ("GTDAY_FLG", (3, 1, 1, 1, 2, 0, 0)),
    ("SGDAY_FLG", (3, 1, 1, 2, 2, 2, 3)),
)
FLAG_NPC_INFO_ANCHORS = ("GTDAY_FLG", "SGDAY_FLG")
FLAG_NPC_INFO_FIELDS = (
    ("Key", "block header line, leading '#' stripped", "measured",
     "GTDAY_FLG / SGDAY_FLG, 2 distinct; also the row name; meaning NOT interpreted"),
    ("Value1", "value line 1 of each block", "measured",
     "3 / 3 on the two blocks; 1 distinct value; NOT interpreted"),
    ("Value2", "value line 2 of each block", "measured",
     "1 / 1; 1 distinct value; NOT interpreted"),
    ("Value3", "value line 3 of each block", "measured",
     "1 / 1; 1 distinct value; NOT interpreted"),
    ("Value4", "value line 4 of each block", "measured",
     "1 / 2; 2 distinct values; NOT interpreted"),
    ("Value5", "value line 5 of each block", "measured",
     "2 / 2; 1 distinct value; NOT interpreted"),
    ("Value6", "value line 6 of each block", "measured",
     "0 / 2; 2 distinct values; NOT interpreted"),
    ("Value7", "value line 7 of each block", "measured",
     "0 / 3; 2 distinct values; NOT interpreted"),
)
FLAG_NPC_INFO_NOT_INTERPRETED = (
    "the runtime meaning of the block keys GTDAY_FLG / SGDAY_FLG is not stated anywhere in the "
    "source; whether they name days, events or NPC flags is a hypothesis",
    "the runtime meaning of the 7 single-integer values in each block is not stated anywhere "
    "in the source; whether they are flags, weights, counts or day masks is a hypothesis",
    "the first value is 3 on both blocks (1 distinct value); whether that is significant is "
    "NOT proven",
    "no decompiled source or client binary reference to FlagNpcInfo was found (client + "
    "lunaref scan of 5139 files / 628370016 B: 0 hits for FlagNpcInfo/FlagNpc/flagnpc/"
    "GTDAY_FLG/SGDAY_FLG/GTDAY/SGDAY/DAY_FLG), so no consumer is wired to this table",
)
FLAG_NPC_INFO_XREF_FILES = 5139
FLAG_NPC_INFO_XREF_BYTES = 628370016
FLAG_NPC_INFO_XREF_HITS = 0


# --- LXJ-646: PetSpeechList (fixed CN2025 client, strict GBK, 689 lines) ---------------------
# `Resource/Client/PetSpeechList.bin` is a CMHFile 20150413 aes-256-ecb-zero-key record
# (14846 B -> 14826 B, strict GBK): 689 lines x 2 tab tokens (decimal SpeechId + a
# double-quoted speech text), CRLF x 688, no trailing newline, no header/blank/comment line.
# The outer double quotes are source string delimiters (0 inner quotes, 15 texts contain a
# comma, no leading/trailing space, no empty text); SpeechText stores the inner text verbatim.
# No consumer was found (client + lunaref text scan: 0 hits), so the runtime meaning is NOT
# interpreted.
PET_SPEECH_LIST_SOURCE = "Resource/Client/PetSpeechList.bin"
PET_SPEECH_LIST_ROWS = 689
PET_SPEECH_LIST_SOURCE_LINES = 689
PET_SPEECH_LIST_SOURCE_COLUMNS = 2
PET_SPEECH_LIST_ID_MIN = 1
PET_SPEECH_LIST_ID_MAX = 762
PET_SPEECH_LIST_ID_DISTINCT = 689
PET_SPEECH_LIST_GAP_RANGES = ((506, 520), (526, 540), (546, 550), (556, 560), (571, 585),
                              (588, 590), (596, 610))
PET_SPEECH_LIST_TEXT_DISTINCT = 660
PET_SPEECH_LIST_TEXT_MIN_LEN = 2
PET_SPEECH_LIST_TEXT_MAX_LEN = 20
PET_SPEECH_LIST_TEXT_COMMA_ROWS = 15
PET_SPEECH_LIST_TEXT_DUP_VALUES = 17
PET_SPEECH_LIST_TEXT_DUP_MAX = 5
PET_SPEECH_LIST_TABLE_NAME = "DT_PetSpeechList"
PET_SPEECH_LIST_TABLE_PATH = "%s/%s" % (TABLE_DIR, PET_SPEECH_LIST_TABLE_NAME)
PET_SPEECH_LIST_CSV = os.path.join(DATA_DIR, "PetSpeechList.csv")
PET_SPEECH_LIST_SCHEMA_PATH = os.path.join(DATA_DIR, "pet_speech_list_schema.json")
PET_SPEECH_LIST_CSV_COLUMNS = ("Name", "SpeechId", "SpeechText")
PET_SPEECH_LIST_ENCODING = "gbk"
PET_SPEECH_LIST_VERSION_BASE = 20150413
PET_SPEECH_LIST_MODE = "aes-256-ecb-zero-key"
PET_SPEECH_LIST_ANCHORS = (1, 2, 3, 43, 301, 501, 761, 762)
PET_SPEECH_LIST_ANCHOR_TEXT = (
    (1, "吱吱~"),
    (2, "咻~"),
    (3, "好困喔 =_= ~"),
    (43, "呀, 好饿喔..／＿＼!"),
    (301, "一起去~>3<"),
    (501, "噜~ 噜~~"),
    (761, "没有你~我会很孤独的!"),
    (762, "竟如此的弱，快些起来啦!"),
)
PET_SPEECH_LIST_FIELDS = (
    ("SpeechId", "token 0 of each line (also the row name)", "measured",
     "canonical decimal 1..762, 689 distinct, strictly ascending; 73 missing ids in 7 ranges "
     "(506..520, 526..540, 546..550, 556..560, 571..585, 588..590, 596..610); meaning NOT "
     "interpreted"),
    ("SpeechText", "token 1 of each line, outer double quotes stripped", "measured",
     "inner text verbatim; 660 distinct texts over 689 rows, length 2..20, 15 texts contain a "
     "comma, 0 inner quotes, no leading/trailing space, no empty text; meaning NOT interpreted"),
)
PET_SPEECH_LIST_NOT_INTERPRETED = (
    "the runtime meaning of SpeechId and SpeechText is not stated anywhere in the source; "
    "whether the id is a pet species id, a speech slot or a pool index is a hypothesis",
    "the mapping from SpeechId to a pet or speech situation is NOT proven; 660 distinct texts "
    "over 689 ids (17 texts repeat, max 5) and 73 missing ids in 7 ranges (506..520, 526..540, "
    "546..550, 556..560, 571..585, 588..590, 596..610) are measured but unexplained",
    "the outer double quotes of token 1 are treated as source string delimiters (0 inner "
    "quotes, 15 texts contain a comma); the CSV SpeechText column stores the inner text",
    "no decompiled source or client binary reference to PetSpeechList was found (client + "
    "lunaref scan of 5139 files / 628370016 B: 0 hits for PetSpeechList/PetSpeech/petspeech/"
    "PetSpeeches/PetSpeechList.bin), so no consumer is wired to this table",
)
PET_SPEECH_LIST_XREF_FILES = 5139
PET_SPEECH_LIST_XREF_BYTES = 628370016
PET_SPEECH_LIST_XREF_HITS = 0


# --- LXJ-647: ModList family (ModList_M.bin / ModList_W.bin / ModList_T.bin) ----------------
# Three CMHFile records from the fixed CN2025 client, each: a chx header line, a declared
# count line, then one file-name token per entry line (CRLF, no trailing newline). M/W are
# version_base 20230131 aes-256-ecb-zero-key (855 + 855 entries, 826 distinct each, 9 duplicate
# groups / 38 rows / max 16); T is version_base 20040308 simple (42 entries, all .MOD).
# No MOD_LIST definition or loader was found (client + lunaref scan 5147 files / 2525423033 B):
# literal ModList_M/_W/_T = 0 hits; the bare term ModList hits one decompiled file that
# indexes m_ModFileList[RaceType_Elf][GENDER_MALE] by PartModelNum. Meaning NOT interpreted.
MOD_LIST_CSV_COLUMNS = ("Name", "EntryIndex", "ModFile")
MOD_LIST_SOURCE_COLUMNS = 1
MOD_LIST_HEADER_LINES = 2
MOD_LIST_ENCODING = "cp949"
MOD_LIST_EXT_ORDER = (".mod", ".MOD", ".chr", ".chx", "")
MOD_LIST_XREF_FILES = 5147
MOD_LIST_XREF_BYTES = 2525423033
MOD_LIST_XREF_HITS = 0
MOD_LIST_XREF_NOTE = (
    "text scan of client + .scratch/lunaref_utf8 (5147 files, 2525423033 B): literal "
    "ModList_M / ModList_W / ModList_T / TitanBreakList returned 0 hits; the bare term "
    "ModList hit 1 file (.scratch/lunaref_utf8/_Client_LUNA_MHMap.cpp.txt: "
    "m_ModFileList[RaceType_Elf][GENDER_MALE], ModFile[PartModelNum], PartModelNum = "
    "ITEMMGR->GetItemInfo(...)->Part3DModelNum) without a MOD_LIST definition or loader; "
    "ItemList.col32 (DT_Item.ModelIndex, measured 0..854) falls inside M/W EntryIndex "
    "0..854 per D27 - candidate only, not wired")
MOD_LIST_FIELDS = (
    ("EntryIndex", "EntryIndex of the entry line (0-based; source lines 3..; also the row name)",
     "measured",
     "0-based consecutive entry index in source order; M/W 0..854 (855 rows), T 0..41 (42 "
     "rows); the row name is its decimal spelling; the lookup index is a candidate "
     "(lunaref uses ModFile[PartModelNum]), not proven"),
    ("ModFile", "ModFile (the single token of each entry line, verbatim, case preserved)",
     "measured",
     "file name verbatim incl. case: M/W 855 entries, 826 distinct (case-insensitive also "
     "826), 9 duplicate groups covering 38 rows (local x16 at 384..399, 260.mod/w260.mod "
     "x7 at 260..266, chrong_M.MOD/chrong_W.MOD x3 at 367/546/547, 6 pairs), extension "
     "counts measured per table; T 42 entries, 42 distinct, all .MOD; meaning and "
     "consumers NOT proven"),
)
MOD_LIST_NOT_INTERPRETED = (
    "the runtime meaning of EntryIndex and ModFile is not stated in the source; the only "
    "decompiled usage found (lunaref _Client_LUNA_MHMap.cpp: m_ModFileList[RaceType_Elf]"
    "[GENDER_MALE], ModFile[PartModelNum], PartModelNum = ITEMMGR->GetItemInfo(...)->"
    "Part3DModelNum) is a usage point without a MOD_LIST definition or loader",
    "the header line 1 chx (man.chx / woman.chx / titan_a1.chx) is kept in the schema "
    "source_format only, not as a DataTable row; whether it names a default body model is "
    "a hypothesis",
    "the header line 2 count equals the entry count (855/855/42); how the client handles a "
    "mismatch is unknown",
    "the exact entry files are NOT checked for existence on disk; .MOD/.mod case is "
    "preserved verbatim and case-insensitive lookup is not proven",
    "duplicate entries are preserved in source order (M/W: 9 groups, 38 rows, max 16); "
    "which occurrence a consumer would pick is NOT interpreted",
    "no literal hit for ModList_M / ModList_W / ModList_T / TitanBreakList was found in "
    "client + lunaref (5147 files / 2525423033 B); ItemList.col32 (DT_Item.ModelIndex, "
    "measured 0..854) falling inside M/W EntryIndex 0..854 is a candidate, not wired",
)
MOD_LIST_M_SPEC = {
    "key": "M",
    "label": "ModListM",
    "source": "Resource/Client/ModList_M.bin",
    "table_name": "DT_ModListM",
    "table_path": "%s/%s" % (TABLE_DIR, "DT_ModListM"),
    "csv_name": "Assets/Data/ModListM.csv",
    "csv": os.path.join(DATA_DIR, "ModListM.csv"),
    "schema_name": "Assets/Data/mod_list_m_schema.json",
    "schema_path": os.path.join(DATA_DIR, "mod_list_m_schema.json"),
    "scope": "male mod list rows from the fixed CN2025 client (LXJ-647)",
    "rows": 855,
    "source_lines": 857,
    "declared_count": 855,
    "head_chx": "man.chx",
    "version_base": 20230131,
    "mode": "aes-256-ecb-zero-key",
    "source_bytes": 13310,
    "decoded_bytes": 13290,
    "source_sha256": "9fb6e67701007ae52407c580bcf4950da9549f07b7230b971060a9aee9a81434",
    "decoded_sha256": "9958d4e773fd5ebf1734a5890dd913f7e68dba748708553b101a4f84c28222c8",
    "lengths": (5, 32),
    "distinct": 826,
    "duplicate_counts": (("local", 16), ("260.mod", 7), ("chrong_M.MOD", 3),
                         ("Champion_M_Body.MOD", 2), ("Champion_M_Head.MOD", 2),
                         ("m_509.mod", 2), ("m_548.mod", 2), ("m_549.mod", 2),
                         ("m_551.mod", 2)),
    "duplicate_rows": 38,
    "duplicate_max": 16,
    "extension_counts": ((".mod", 457), (".MOD", 333), (".chr", 16), (".chx", 33),
                         ("", 16)),
    "anchors": ((0, "11000.mod"), (1, "11010.mod"), (7, "11070.mod"), (260, "260.mod"),
                (367, "chrong_M.MOD"), (384, "local"), (399, "local"),
                (622, "Champion_M_Head.MOD"), (679, "Champion_M_Head.MOD"),
                (847, "m_weapon_01_gung.mod"), (854, "m_weapon_02_amgi.mod")),
    "note": ("ModList_M.bin is a CMHFile version_base 20230131 record decoded with "
             "aes-256-ecb-zero-key (13310 B -> 13290 B, strict CP949): 857 CRLF lines with "
             "no trailing newline: header 'man.chx', declared count '855', then 855 "
             "one-token entry lines (length 5..32, 826 distinct, 9 duplicate groups / 38 "
             "rows / max 16 incl. 'local' at 384..399). Entry 0 is 11000.mod and entry 854 "
             "is m_weapon_02_amgi.mod. Row name = decimal 0-based EntryIndex. The runtime "
             "meaning and any consumer are NOT proven and the table is not consumed by "
             "gameplay."),
}
MOD_LIST_W_SPEC = {
    "key": "W",
    "label": "ModListW",
    "source": "Resource/Client/ModList_W.bin",
    "table_name": "DT_ModListW",
    "table_path": "%s/%s" % (TABLE_DIR, "DT_ModListW"),
    "csv_name": "Assets/Data/ModListW.csv",
    "csv": os.path.join(DATA_DIR, "ModListW.csv"),
    "schema_name": "Assets/Data/mod_list_w_schema.json",
    "schema_path": os.path.join(DATA_DIR, "mod_list_w_schema.json"),
    "scope": "female mod list rows from the fixed CN2025 client (LXJ-647)",
    "rows": 855,
    "source_lines": 857,
    "declared_count": 855,
    "head_chx": "woman.chx",
    "version_base": 20230131,
    "mode": "aes-256-ecb-zero-key",
    "source_bytes": 13710,
    "decoded_bytes": 13681,
    "source_sha256": "1426a36f283ae87ade367d3e52aa8fa41ff252192c366edd8d92b9b3d3cff05a",
    "decoded_sha256": "37aa045e82c1ec348d9a0afe47f96a8cc8c2393c1cb9724fb487754c2d294bdc",
    "lengths": (5, 32),
    "distinct": 826,
    "duplicate_counts": (("local", 16), ("w260.mod", 7), ("chrong_W.MOD", 3),
                         ("Champion_W_Body.MOD", 2), ("Champion_W_Head.MOD", 2),
                         ("w_509.mod", 2), ("w_548.MOD", 2), ("w_549.MOD", 2),
                         ("w_551.MOD", 2)),
    "duplicate_rows": 38,
    "duplicate_max": 16,
    "extension_counts": ((".mod", 444), (".MOD", 346), (".chr", 16), (".chx", 33),
                         ("", 16)),
    "anchors": ((0, "w11000.mod"), (1, "w11010.mod"), (7, "w11070.mod"), (260, "w260.mod"),
                (367, "chrong_W.MOD"), (384, "local"), (399, "local"),
                (622, "Champion_W_Head.MOD"), (679, "Champion_W_Head.MOD"),
                (847, "m_weapon_01_gung.mod"), (854, "w_weapon_02_amgi.mod")),
    "note": ("ModList_W.bin is a CMHFile version_base 20230131 record decoded with "
             "aes-256-ecb-zero-key (13710 B -> 13681 B, strict CP949): 857 CRLF lines with "
             "no trailing newline: header 'woman.chx', declared count '855', then 855 "
             "one-token entry lines (length 5..32, 826 distinct, 9 duplicate groups / 38 "
             "rows / max 16 incl. 'local' at 384..399). Entry 0 is w11000.mod and entry "
             "854 is w_weapon_02_amgi.mod. Row name = decimal 0-based EntryIndex. The "
             "runtime meaning and any consumer are NOT proven and the table is not "
             "consumed by gameplay."),
}
MOD_LIST_T_SPEC = {
    "key": "T",
    "label": "ModListT",
    "source": "Resource/Client/ModList_T.bin",
    "table_name": "DT_ModListT",
    "table_path": "%s/%s" % (TABLE_DIR, "DT_ModListT"),
    "csv_name": "Assets/Data/ModListT.csv",
    "csv": os.path.join(DATA_DIR, "ModListT.csv"),
    "schema_name": "Assets/Data/mod_list_t_schema.json",
    "schema_path": os.path.join(DATA_DIR, "mod_list_t_schema.json"),
    "scope": "titan mod list rows from the fixed CN2025 client (LXJ-647)",
    "rows": 42,
    "source_lines": 44,
    "declared_count": 42,
    "head_chx": "titan_a1.chx",
    "version_base": 20040308,
    "mode": "simple",
    "source_bytes": 660,
    "decoded_bytes": 646,
    "source_sha256": "525e189a93402d875bc650a38c52c42af8d4f3c6e3a2c59df8f2eaeb4f981634",
    "decoded_sha256": "78b934564d9bd4785684ea5058c515c537e3b868297a539115952cb4c58e0989",
    "lengths": (11, 18),
    "distinct": 42,
    "duplicate_counts": (),
    "duplicate_rows": 0,
    "duplicate_max": 1,
    "extension_counts": ((".mod", 0), (".MOD", 42), (".chr", 0), (".chx", 0), ("", 0)),
    "anchors": ((0, "T_Wa_v1.MOD"), (1, "T_Wa_v2.MOD"), (4, "T_wb_v1.MOD"),
                (7, "T_Wd_v2.MOD"), (34, "T_Wa_v3.MOD"), (41, "T_Wm_v3.MOD")),
    "note": ("ModList_T.bin is a CMHFile version_base 20040308 record decoded with the "
             "simple mode (660 B -> 646 B, strict CP949): 44 CRLF lines with no trailing "
             "newline: header 'titan_a1.chx', declared count '42', then 42 one-token entry "
             "lines (all .MOD, 42 distinct, length 11..18). Entry 0 is T_Wa_v1.MOD and "
             "entry 41 is T_Wm_v3.MOD. Row name = decimal 0-based EntryIndex. The runtime "
             "meaning and any consumer are NOT proven and the table is not consumed by "
             "gameplay."),
}
MOD_LIST_SPECS = (MOD_LIST_M_SPEC, MOD_LIST_W_SPEC, MOD_LIST_T_SPEC)
MOD_LIST_M_CSV = MOD_LIST_M_SPEC["csv"]
MOD_LIST_M_SCHEMA_PATH = MOD_LIST_M_SPEC["schema_path"]
MOD_LIST_W_CSV = MOD_LIST_W_SPEC["csv"]
MOD_LIST_W_SCHEMA_PATH = MOD_LIST_W_SPEC["schema_path"]
MOD_LIST_T_CSV = MOD_LIST_T_SPEC["csv"]
MOD_LIST_T_SCHEMA_PATH = MOD_LIST_T_SPEC["schema_path"]


# --- LXJ-648: char-make face/hair model lists (FaceList_M/W, HairList_M/W) + PhysiqueHairList --
# Four CMHFile version_base 20040308 simple records from the fixed CN2025 client, strict CP949,
# CRLF: line 1 is a declared count '8', then one entry token per line (8 entries). FaceList_M/W
# end with a trailing blank line (CRLF x 10); HairList_M/W end with a single CRLF (CRLF x 9).
# PhysiqueHairList.bin is a CMHFile version_base 20230131 aes-256-ecb-zero-key record (193 CRLF
# lines x 2 tab tokens, no trailing newline; token 0 in {0,1} contiguous 98/95, token 1 a
# 5-digit id, 104 distinct, all present in ItemList). No table definition or loader was found
# (client + lunaref scan 5147 files / 2525423033 B). Meaning NOT interpreted.
CHAR_MAKE_LIST_CSV_COLUMNS = ("Name", "EntryIndex", "ModFile")
CHAR_MAKE_LIST_SOURCE_COLUMNS = 1
CHAR_MAKE_LIST_HEADER_LINES = 1
CHAR_MAKE_LIST_ENCODING = "cp949"
CHAR_MAKE_LIST_EXT_ORDER = (".mod", ".MOD", ".chr", ".chx", "")
CHAR_MAKE_LIST_XREF_FILES = 5147
CHAR_MAKE_LIST_XREF_BYTES = 2525423033
CHAR_MAKE_LIST_XREF_HITS = 0
CHAR_MAKE_LIST_XREF_NOTE = (
    "text scan of client + .scratch/lunaref_utf8 (5147 files, 2525423033 B): literal "
    "PhysiqueHairList / FaceList_M / FaceList_W / HairList_M / HairList_W returned 0 hits; a "
    "bare 'FaceList' hit 4 client DLLs (SS3DGFunc.dll, SS3DGFuncN.dll, SS3DGFuncSSE.dll, "
    "SS3DRendererForMuk.dll) and 7 decompiled renderer texts (face_group / facegroup). "
    "Consumer evidence IS present in the project's own decompiled copies (not in the scanned "
    "dirs): Saved/scratch/original_render_audit/GameResourceManager.cpp:2987 LoadFaceModFileList "
    "and :3112 LoadHairModFileList open Resource/Client/FaceList_M/W.bin and HairList_M/W.bin "
    "and read a dword count then that many strings into ModFile[]; AppearanceManager.cpp:73-74 "
    "loads both, :235-236 selects by gender, :285/:320 passes ModFile[hair] to "
    "ChangePart(eAppearPart_Hair, ...), :539/:801 initialises the face object with "
    "ModFile[face]. The matching loader/literal was not found in the scanned corpus; "
    "PhysiqueHairList has no consumer anywhere searched"
)
CHAR_MAKE_LIST_FIELDS = (
    ("EntryIndex", "EntryIndex of the entry line (0-based; line after the declared count; "
     "also the row name)", "measured",
     "0-based consecutive entry index in source order; 0..7 (8 rows) for all four lists; the "
     "row name is its decimal spelling; not a source column; runtime semantics NOT interpreted"),
    ("ModFile", "ModFile (the single token of each entry line, verbatim, case preserved)",
     "measured",
     "file name verbatim incl. case; 8 entries, 8 distinct exact and case-insensitive, no "
     "duplicates, all .MOD; consumed as ModFile[index] by the decompiled client "
     "(LoadFaceModFileList / LoadHairModFileList; see not_interpreted)"),
)
CHAR_MAKE_LIST_NOT_INTERPRETED = (
    "EntryIndex / ModFile are consumed by the decompiled client: LoadFaceModFileList "
    "(Saved/scratch/original_render_audit/GameResourceManager.cpp:2987) and LoadHairModFileList "
    "(:3112) read a dword count then that many strings into ModFile[], matching the decoded "
    "8-entry lists; AppearanceManager.cpp:285/:320 pass ModFile[hair] to "
    "ChangePart(eAppearPart_Hair, ...) and :539/:801 initialise the face object with "
    "ModFile[face] (bounds fall back / assert at :240-241, :537-538, :798-799). The tables are "
    "NOT wired into any prototype behaviour",
    "line 1 declared count '8' equals the entry count (8) in all four files; kept in the schema "
    "source_format only, not as a DataTable row; how the client handles a mismatch is unknown",
    "FaceList_M/W end with a trailing blank line (CRLF x 10); HairList_M/W end with a single "
    "CRLF (CRLF x 9); the trailing blank line is kept in the schema source_format and produces "
    "no row",
    "the entry files are NOT checked for existence on disk; .MOD case is preserved verbatim "
    "(M_hair01.MOD vs M_Hair02.MOD, w_hair01.MOD vs W_hair02.MOD); case-insensitive lookup is "
    "not proven",
    "literal table-name hits in client + .scratch/lunaref_utf8 (5147 files / 2525423033 B) are "
    "0; the bare FaceList hits there are renderer face-group symbols; the loader/consumer "
    "evidence lives in the project's decompiled copies under Saved/scratch and "
    "Saved/AgentScratch/lunaref_full",
)
FACE_LIST_M_SPEC = {
    "key": "face_list_m",
    "label": "FaceListM",
    "source": "Resource/Client/FaceList_M.bin",
    "table_name": "DT_FaceListM",
    "table_path": "%s/%s" % (TABLE_DIR, "DT_FaceListM"),
    "csv_name": "Assets/Data/FaceListM.csv",
    "csv": os.path.join(DATA_DIR, "FaceListM.csv"),
    "schema_name": "Assets/Data/face_list_m_schema.json",
    "schema_path": os.path.join(DATA_DIR, "face_list_m_schema.json"),
    "scope": "male face model list rows from the fixed CN2025 client (LXJ-648)",
    "rows": 8,
    "source_lines": 10,
    "declared_count": 8,
    "trailing_blank_line": True,
    "version_base": 20040308,
    "mode": "simple",
    "source_bytes": 131,
    "decoded_bytes": 117,
    "source_sha256": "df3ca1adfc7b77990b00d76e461239fddfd9ce3f57af20094356a03b1e4e1cd3",
    "decoded_sha256": "615779bbf50da51fbe0974fcc79c14132015be4932d9ef93f913c5e90ec5e0ad",
    "lengths": (12, 12),
    "distinct": 8,
    "duplicate_counts": (),
    "duplicate_rows": 0,
    "duplicate_max": 1,
    "extension_counts": ((".mod", 0), (".MOD", 8), (".chr", 0), (".chx", 0), ("", 0)),
    "anchors": ((0, "M_face01.MOD"), (1, "M_face02.MOD"), (7, "M_face08.MOD")),
    "note": ("FaceList_M.bin is a CMHFile version_base 20040308 record decoded with the "
             "simple mode (131 B -> 117 B, strict CP949): 10 CRLF lines with a trailing blank "
             "line after the last entry: declared count '8', then 8 one-token entry lines "
             "(M_face01.MOD..M_face08.MOD, 8 distinct, length 12, all .MOD). Entry 0 is "
             "M_face01.MOD and entry 7 is M_face08.MOD. Row name = decimal 0-based "
             "EntryIndex. Loaded by the decompiled client's LoadFaceModFileList "
             "(GameResourceManager.cpp:2987) and used as ModFile[face] by AppearanceManager.cpp "
             "(:539 / :801); not wired into any prototype gameplay."),
}
FACE_LIST_W_SPEC = {
    "key": "face_list_w",
    "label": "FaceListW",
    "source": "Resource/Client/FaceList_W.bin",
    "table_name": "DT_FaceListW",
    "table_path": "%s/%s" % (TABLE_DIR, "DT_FaceListW"),
    "csv_name": "Assets/Data/FaceListW.csv",
    "csv": os.path.join(DATA_DIR, "FaceListW.csv"),
    "schema_name": "Assets/Data/face_list_w_schema.json",
    "schema_path": os.path.join(DATA_DIR, "face_list_w_schema.json"),
    "scope": "female face model list rows from the fixed CN2025 client (LXJ-648)",
    "rows": 8,
    "source_lines": 10,
    "declared_count": 8,
    "trailing_blank_line": True,
    "version_base": 20040308,
    "mode": "simple",
    "source_bytes": 131,
    "decoded_bytes": 117,
    "source_sha256": "436c29a7703a71bdd0c49ff0439eb1ec0a914bfe983be6c5588860a9308d8659",
    "decoded_sha256": "2e14b6f3fc484b0a5d880fa162c24ab7fc4390b299a72777ffdbb75aa8eb7006",
    "lengths": (12, 12),
    "distinct": 8,
    "duplicate_counts": (),
    "duplicate_rows": 0,
    "duplicate_max": 1,
    "extension_counts": ((".mod", 0), (".MOD", 8), (".chr", 0), (".chx", 0), ("", 0)),
    "anchors": ((0, "W_face01.MOD"), (1, "W_face02.MOD"), (7, "W_face08.MOD")),
    "note": ("FaceList_W.bin is a CMHFile version_base 20040308 record decoded with the "
             "simple mode (131 B -> 117 B, strict CP949): 10 CRLF lines with a trailing blank "
             "line after the last entry: declared count '8', then 8 one-token entry lines "
             "(W_face01.MOD..W_face08.MOD, 8 distinct, length 12, all .MOD). Entry 0 is "
             "W_face01.MOD and entry 7 is W_face08.MOD. Row name = decimal 0-based "
             "EntryIndex. Loaded by the decompiled client's LoadFaceModFileList "
             "(GameResourceManager.cpp:2987) and used as ModFile[face] by AppearanceManager.cpp "
             "(:539 / :801); not wired into any prototype gameplay."),
}
HAIR_LIST_M_SPEC = {
    "key": "hair_list_m",
    "label": "HairListM",
    "source": "Resource/Client/HairList_M.bin",
    "table_name": "DT_HairListM",
    "table_path": "%s/%s" % (TABLE_DIR, "DT_HairListM"),
    "csv_name": "Assets/Data/HairListM.csv",
    "csv": os.path.join(DATA_DIR, "HairListM.csv"),
    "schema_name": "Assets/Data/hair_list_m_schema.json",
    "schema_path": os.path.join(DATA_DIR, "hair_list_m_schema.json"),
    "scope": "male hair model list rows from the fixed CN2025 client (LXJ-648)",
    "rows": 8,
    "source_lines": 9,
    "declared_count": 8,
    "trailing_blank_line": False,
    "version_base": 20040308,
    "mode": "simple",
    "source_bytes": 132,
    "decoded_bytes": 118,
    "source_sha256": "1bca2c521ca469870009c203b4a6ff9c5c305deaa46a945947251a5222c4dad1",
    "decoded_sha256": "4b3b323c7ee98c7c4cf50154140e9316a52e4b81f1eab3c403cb930c96003174",
    "lengths": (12, 13),
    "distinct": 8,
    "duplicate_counts": (),
    "duplicate_rows": 0,
    "duplicate_max": 1,
    "extension_counts": ((".mod", 0), (".MOD", 8), (".chr", 0), (".chx", 0), ("", 0)),
    "anchors": ((0, "M_hair01.MOD"), (1, "M_Hair02.MOD"), (2, "M_Hair03.MOD"),
                (3, "M_Hair04.MOD"), (4, "M_Hair05.MOD"), (5, "M_Hair_11.MOD"),
                (6, "M_Hair_12.MOD"), (7, "M_Hair_13.MOD")),
    "note": ("HairList_M.bin is a CMHFile version_base 20040308 record decoded with the "
             "simple mode (132 B -> 118 B, strict CP949): 9 CRLF lines with a single CRLF "
             "after the last entry: declared count '8', then 8 one-token entry lines "
             "(M_hair01.MOD, M_Hair02.MOD, M_Hair03.MOD, M_Hair04.MOD, M_Hair05.MOD, "
             "M_Hair_11.MOD, M_Hair_12.MOD, M_Hair_13.MOD; 8 distinct, length 12..13, all "
             ".MOD). Row name = decimal 0-based EntryIndex. Loaded by the decompiled client's "
             "LoadHairModFileList (GameResourceManager.cpp:3112) and used as ModFile[hair] by "
             "AppearanceManager.cpp (:285 / :320); not wired into any prototype gameplay."),
}
HAIR_LIST_W_SPEC = {
    "key": "hair_list_w",
    "label": "HairListW",
    "source": "Resource/Client/HairList_W.bin",
    "table_name": "DT_HairListW",
    "table_path": "%s/%s" % (TABLE_DIR, "DT_HairListW"),
    "csv_name": "Assets/Data/HairListW.csv",
    "csv": os.path.join(DATA_DIR, "HairListW.csv"),
    "schema_name": "Assets/Data/hair_list_w_schema.json",
    "schema_path": os.path.join(DATA_DIR, "hair_list_w_schema.json"),
    "scope": "female hair model list rows from the fixed CN2025 client (LXJ-648)",
    "rows": 8,
    "source_lines": 9,
    "declared_count": 8,
    "trailing_blank_line": False,
    "version_base": 20040308,
    "mode": "simple",
    "source_bytes": 132,
    "decoded_bytes": 118,
    "source_sha256": "a510a588cc4e1a365c98d19ce92c5813d54bf159883045294c20715c72d3d865",
    "decoded_sha256": "c790b7705f881b7c2d3e5b3d55493038bb90a4173879d4fdcb1191cad59afa1a",
    "lengths": (12, 13),
    "distinct": 8,
    "duplicate_counts": (),
    "duplicate_rows": 0,
    "duplicate_max": 1,
    "extension_counts": ((".mod", 0), (".MOD", 8), (".chr", 0), (".chx", 0), ("", 0)),
    "anchors": ((0, "w_hair01.MOD"), (1, "W_hair02.MOD"), (2, "W_hair03.MOD"),
                (3, "w_hair04.MOD"), (4, "W_hair05.MOD"), (5, "W_hair_11.MOD"),
                (6, "W_hair_12.MOD"), (7, "W_hair_13.MOD")),
    "note": ("HairList_W.bin is a CMHFile version_base 20040308 record decoded with the "
             "simple mode (132 B -> 118 B, strict CP949): 9 CRLF lines with a single CRLF "
             "after the last entry: declared count '8', then 8 one-token entry lines "
             "(w_hair01.MOD, W_hair02.MOD, W_hair03.MOD, w_hair04.MOD, W_hair05.MOD, "
             "W_hair_11.MOD, W_hair_12.MOD, W_hair_13.MOD; 8 distinct, length 12..13, all "
             ".MOD). Row name = decimal 0-based EntryIndex. Loaded by the decompiled client's "
             "LoadHairModFileList (GameResourceManager.cpp:3112) and used as ModFile[hair] by "
             "AppearanceManager.cpp (:285 / :320); not wired into any prototype gameplay."),
}
CHAR_MAKE_LIST_SPECS = (FACE_LIST_M_SPEC, FACE_LIST_W_SPEC, HAIR_LIST_M_SPEC, HAIR_LIST_W_SPEC)
CHAR_MAKE_LIST_M_CSV = FACE_LIST_M_SPEC["csv"]
CHAR_MAKE_LIST_M_SCHEMA_PATH = FACE_LIST_M_SPEC["schema_path"]
CHAR_MAKE_LIST_W_CSV = FACE_LIST_W_SPEC["csv"]
CHAR_MAKE_LIST_W_SCHEMA_PATH = FACE_LIST_W_SPEC["schema_path"]
HAIR_LIST_M_CSV = HAIR_LIST_M_SPEC["csv"]
HAIR_LIST_M_SCHEMA_PATH = HAIR_LIST_M_SPEC["schema_path"]
HAIR_LIST_W_CSV = HAIR_LIST_W_SPEC["csv"]
HAIR_LIST_W_SCHEMA_PATH = HAIR_LIST_W_SPEC["schema_path"]

PHYSIQUE_HAIR_LIST_CSV_COLUMNS = ("Name", "EntryIndex", "Gender", "ItemId")
PHYSIQUE_HAIR_LIST_SOURCE_COLUMNS = 2
PHYSIQUE_HAIR_LIST_ROWS = 193
PHYSIQUE_HAIR_LIST_SOURCE_LINES = 193
PHYSIQUE_HAIR_LIST_TABLE_NAME = "DT_PhysiqueHairList"
PHYSIQUE_HAIR_LIST_TABLE_PATH = "%s/%s" % (TABLE_DIR, PHYSIQUE_HAIR_LIST_TABLE_NAME)
PHYSIQUE_HAIR_LIST_CSV = os.path.join(DATA_DIR, "PhysiqueHairList.csv")
PHYSIQUE_HAIR_LIST_SCHEMA_PATH = os.path.join(DATA_DIR, "physique_hair_list_schema.json")
PHYSIQUE_HAIR_LIST_SOURCE = "Resource/Client/PhysiqueHairList.bin"
PHYSIQUE_HAIR_LIST_ENCODING = "cp949"
PHYSIQUE_HAIR_LIST_MODE = "aes-256-ecb-zero-key"
PHYSIQUE_HAIR_LIST_VERSION_BASE = 20230131
PHYSIQUE_HAIR_LIST_SOURCE_BYTES = 1758
PHYSIQUE_HAIR_LIST_DECODED_BYTES = 1735
PHYSIQUE_HAIR_LIST_SOURCE_SHA256 = (
    "aadd7ad4d75b31e33d255a6d29beb6be5f4d92f13550fa95e9205240d539b6c5")
PHYSIQUE_HAIR_LIST_DECODED_SHA256 = (
    "91b3947729cd33d5fc508f4e546c765b528dad70a917d79f1372f4c46dc2e8c8")
PHYSIQUE_HAIR_LIST_GENDER_COUNTS = ((0, 98), (1, 95))
PHYSIQUE_HAIR_LIST_GENDER_BLOCKS = ((0, 0, 97), (1, 98, 192))
PHYSIQUE_HAIR_LIST_DISTINCT_ITEM_IDS = 104
PHYSIQUE_HAIR_LIST_ITEM_ID_MIN = 51178
PHYSIQUE_HAIR_LIST_ITEM_ID_MAX = 65334
PHYSIQUE_HAIR_LIST_ITEM_ID_DIGITS = 5
PHYSIQUE_HAIR_LIST_ANCHORS = ((0, 0, 51178), (1, 0, 51180), (97, 0, 65334), (98, 1, 51180),
                              (99, 1, 59510), (192, 1, 65334))
PHYSIQUE_HAIR_LIST_FIELDS = (
    ("EntryIndex", "EntryIndex of the source line (0-based; also the row name)", "measured",
     "0-based consecutive line index in source order; 0..192 (193 rows); the row name is its "
     "decimal spelling; not a source column; runtime semantics NOT interpreted"),
    ("Gender", "Gender (source token 0, candidate label for the 0/1 value)", "measured",
     "values 0/1 only: 0 = 98 rows (EntryIndex 0..97), 1 = 95 rows (EntryIndex 98..192), the "
     "two value blocks are contiguous; meaning NOT interpreted"),
    ("ItemId", "ItemId (source token 1, 5-digit decimal id, candidate item id)", "measured",
     "193 rows, 104 distinct, 51178..65334, all 5-digit; all 193 rows (104/104 distinct) hit "
     "ItemList.ItemId (DT_Item.ItemId); role NOT interpreted"),
)
PHYSIQUE_HAIR_LIST_NOT_INTERPRETED = (
    "the runtime meaning of the two source columns (candidate names Gender and ItemId) is not "
    "stated in the source; no table loader or consumer was found",
    "no header, comment or blank line exists in the source; the 0/1 token is labelled Gender "
    "and token 1 ItemId only as candidate labels; how the client uses the pair is unknown",
    "no duplicate (Gender, ItemId) pair exists; whether the client allows duplicates or "
    "enforces the order of the two value blocks (0 then 1) is unknown",
    "the ItemList hit (all 193 rows / 104 distinct) is measured but the client's linkage "
    "between them is NOT proven; the table is not consumed by gameplay",
    "no literal hit for PhysiqueHairList was found in client + lunaref (5147 files / "
    "2525423033 B)",
)
PHYSIQUE_HAIR_LIST_XREF_FILES = 5147
PHYSIQUE_HAIR_LIST_XREF_BYTES = 2525423033
PHYSIQUE_HAIR_LIST_XREF_HITS = 0
PHYSIQUE_HAIR_LIST_XREF_NOTE = (
    "text scan of client + .scratch/lunaref_utf8 (5147 files, 2525423033 B): literal "
    "PhysiqueHairList returned 0 hits; no table definition or loader was found"
)
PHYSIQUE_HAIR_LIST_NOTE = (
    "PhysiqueHairList.bin is a CMHFile version_base 20230131 record decoded with "
    "aes-256-ecb-zero-key (1758 B -> 1735 B, strict CP949): 193 CRLF lines with no trailing "
    "newline, 2 tab tokens per line, no header/comment/blank line. Token 0 is 0/1 (98/95 "
    "rows in two contiguous blocks), token 1 is a 5-digit id (104 distinct, 51178..65334; all "
    "193 rows hit ItemList.ItemId). Row name = decimal 0-based EntryIndex. The runtime meaning "
    "and any consumer are NOT proven and the table is not consumed by gameplay."
)


# --- LXJ-649: client .chx filename lists (ItemChxList / NpcChxList) and TitanBreakList -------
CHX_LIST_ENCODING = "utf-8"
CHX_LIST_MODE = "simple"
CHX_LIST_VERSION_BASE = 20040308
CHX_LIST_SOURCE_COLUMNS = 1
CHX_LIST_HEADER_LINES = 1
CHX_LIST_CSV_COLUMNS = ("Name", "EntryIndex", "FileName")
CHX_LIST_EXTENSION_ORDER = (".chx",)
CHX_LIST_XREF_FILES = 5147
CHX_LIST_XREF_BYTES = 2525423033
CHX_LIST_XREF_HITS = 0
CHX_LIST_XREF_NOTE = (
    "text scan of client + .scratch/lunaref_utf8 (5147 files, 2525423033 B): literal "
    "ItemChxList / NpcChxList returned 0 hits; consumer evidence comes from the decompiled "
    "copies kept in the project (see consumer_evidence)")

ITEM_CHX_LIST_FIELDS = (
    ("EntryIndex", "0-based index of the source entry line (also the row name)", "measured",
     "0-based consecutive entry index in source order; 0..1 (2 rows); the row name is its "
     "decimal spelling; not a source column; runtime semantics NOT interpreted"),
    ("FileName", "one .chx filename token per entry line", "measured",
     "2 rows, 2 distinct (case-sensitive and lower-case): item_saleA.chx, item_saleB.chx; "
     "length 14; all .chx; no empty/duplicate entries; the runtime use of the filename is NOT "
     "interpreted"),
)
ITEM_CHX_LIST_NOT_INTERPRETED = (
    "the runtime meaning of the filename tokens is not stated in the source; the declared "
    "count line (2) matches the 2 entry lines",
    "the decompiled client (GameResourceManager.cpp:3367-3397) reads Resource/Client/"
    "ItemChxList.bin as a dword count followed by GetString() filenames into "
    "CHXLIST.FileName and exposes GetItemChxName(index); no caller was found in the scanned "
    "corpus and the table is not consumed by gameplay",
    "whether the .chx files referenced by the names exist is not checked; the .chx format is "
    "not interpreted",
    "no literal hit for ItemChxList was found in client + lunaref (5147 files / 2525423033 B)",
)
ITEM_CHX_LIST_SPEC = {
    "key": "item_chx_list",
    "label": "ItemChxList",
    "scope": "item chx list rows from the fixed CN2025 client (LXJ-649)",
    "source": "Resource/Client/ItemChxList.bin",
    "table_name": "DT_ItemChxList",
    "table_path": "%s/%s" % (TABLE_DIR, "DT_ItemChxList"),
    "csv": os.path.join(DATA_DIR, "ItemChxList.csv"),
    "csv_name": "Assets/Data/ItemChxList.csv",
    "schema_path": os.path.join(DATA_DIR, "item_chx_list_schema.json"),
    "schema_name": "Assets/Data/item_chx_list_schema.json",
    "rows": 2,
    "declared_count": 2,
    "source_lines": 3,
    "crlf_count": 2,
    "trailing_newline": False,
    "source_bytes": 47,
    "decoded_bytes": 33,
    "source_sha256": "60e87f61d9a2d59da3ef03383ce26163e2c0c62145b27f93d5e4eda7421a057a",
    "decoded_sha256": "441687dad8083d6d48174a2394412f9097c7b1b24e64ce1858228c7f82bd2fc7",
    "distinct": 2,
    "lengths": (14, 14),
    "extension_counts": ((".chx", 2),),
    "duplicate_counts": (),
    "duplicate_rows": 0,
    "duplicate_max": 1,
    "anchors": ((0, "item_saleA.chx"), (1, "item_saleB.chx")),
    "fields": ITEM_CHX_LIST_FIELDS,
    "not_interpreted": ITEM_CHX_LIST_NOT_INTERPRETED,
    "consumer_evidence": (
        "Saved/scratch/original_render_audit/GameResourceManager.cpp:3367-3397 "
        "LoadItemChxList opens Resource/Client/ItemChxList.bin, reads m_MaxItemChxCount = "
        "file.GetDword(), then GetString() into m_ItemChxList[idx].FileName (CHXLIST)",
        "Saved/scratch/original_render_audit/GameResourceManager.cpp:3399-3403 "
        "GetItemChxName(index) asserts index < m_MaxItemChxCount and returns FileName",
        "Saved/AgentScratch/lunaref_full/luna-plus-master/[CC]Header/GameResourceStruct.h:"
        "147-150 CHXLIST { StaticString FileName; }",
        "Saved/AgentScratch/lunaref_full/luna-plus-master/[CC]Header/GameResourceManager.cpp:"
        "7193-7208 same load/get pair",
        "no caller found in the scanned corpus; not consumed by gameplay",
    ),
    "note": (
        "ItemChxList.bin is a CMHFile version_base 20040308 simple record (47 B -> 33 B, "
        "strict UTF-8): 3 CRLF lines with no trailing newline: declared count '2' then 2 "
        "one-token .chx file names (item_saleA.chx, item_saleB.chx; 2 distinct, length 14, all "
        ".chx). Row name = decimal 0-based EntryIndex. The decompiled client loads this file "
        "into CHXLIST.FileName (GameResourceManager.cpp:3367-3397); the runtime meaning of the "
        "file names is NOT proven and the table is not consumed by gameplay."),
}

NPC_CHX_LIST_FIELDS = (
    ("EntryIndex", "0-based index of the source entry line (also the row name)", "measured",
     "0-based consecutive entry index in source order; 0..86 (87 rows); the row name is its "
     "decimal spelling; not a source column; runtime semantics NOT interpreted"),
    ("FileName", "one .chx filename token per entry line", "measured",
     "87 rows, 87 distinct (case-sensitive and lower-case); length 8..13; all .chx; contains "
     "the irregular names null.chx (0), n_dark.chx (75) and titan_npc.chx (80); no "
     "empty/duplicate entries; the runtime use of the filename is NOT interpreted"),
)
NPC_CHX_LIST_NOT_INTERPRETED = (
    "the runtime meaning of the filename tokens is not stated in the source; the declared "
    "count line (87) matches the 87 entry lines",
    "the decompiled client (GameResourceManager.cpp:3328-3359) reads Resource/Client/"
    "NpcChxList.bin as a dword count followed by GetString() filenames into "
    "CHXLIST.FileName and exposes GetNpcChxName(index); AppearanceManager.cpp:310-319 passes "
    "pList->ModelNum to GetNpcChxName in SetNpcAppearance (see consumer_evidence), but the "
    "relationship between ModelNum and this list is NOT proven and the table is not consumed "
    "by gameplay",
    "whether the .chx files referenced by the names exist is not checked; the .chx format is "
    "not interpreted",
    "no literal hit for NpcChxList was found in client + lunaref (5147 files / 2525423033 B)",
)
NPC_CHX_LIST_SPEC = {
    "key": "npc_chx_list",
    "label": "NpcChxList",
    "scope": "npc chx list rows from the fixed CN2025 client (LXJ-649)",
    "source": "Resource/Client/NpcChxList.bin",
    "table_name": "DT_NpcChxList",
    "table_path": "%s/%s" % (TABLE_DIR, "DT_NpcChxList"),
    "csv": os.path.join(DATA_DIR, "NpcChxList.csv"),
    "csv_name": "Assets/Data/NpcChxList.csv",
    "schema_path": os.path.join(DATA_DIR, "npc_chx_list_schema.json"),
    "schema_name": "Assets/Data/npc_chx_list_schema.json",
    "rows": 87,
    "declared_count": 87,
    "source_lines": 88,
    "crlf_count": 87,
    "trailing_newline": False,
    "source_bytes": 893,
    "decoded_bytes": 879,
    "source_sha256": "b387eba6313fb660c6a8aab52e9348191d13ce633921190fa826d0b2737c2b57",
    "decoded_sha256": "ebe618e26a3e50bf01ed178939d395d93921bad34a9dea2cf60d9b4207535c45",
    "distinct": 87,
    "lengths": (8, 13),
    "extension_counts": ((".chx", 87),),
    "duplicate_counts": (),
    "duplicate_rows": 0,
    "duplicate_max": 1,
    "anchors": ((0, "null.chx"), (1, "N001.chx"), (74, "N074.chx"), (75, "n_dark.chx"),
                (76, "N076.chx"), (79, "N079.chx"), (80, "titan_npc.chx"), (81, "N081.chx"),
                (86, "N086.chx")),
    "fields": NPC_CHX_LIST_FIELDS,
    "not_interpreted": NPC_CHX_LIST_NOT_INTERPRETED,
    "consumer_evidence": (
        "Saved/scratch/original_render_audit/GameResourceManager.cpp:3328-3359 "
        "LoadNpcChxList opens Resource/Client/NpcChxList.bin, reads m_MaxNpcChxList = "
        "file.GetDword(), then GetString() into m_NpcChxList[idx].FileName (CHXLIST)",
        "Saved/scratch/original_render_audit/GameResourceManager.cpp:3361-3365 "
        "GetNpcChxName(index) asserts index > 0 && index < m_MaxNpcChxList and returns FileName",
        "Saved/AgentScratch/lunaref_full/luna-plus-master/[CC]Header/GameResourceStruct.h:"
        "147-150 CHXLIST { StaticString FileName; }",
        "Saved/AgentScratch/lunaref_full/luna-plus-master/[CC]Header/GameResourceManager.cpp:"
        "7193-7208 same load/get pair",
        "Saved/AgentScratch/lunaref_full/luna-plus-master/[Client]LUNA/AppearanceManager.cpp:"
        "310-319 SetNpcAppearance passes pList->ModelNum to GetNpcChxName then "
        "Init(pNpcChxName, ...)",
        "Saved/AgentScratch/lunaref_full/luna-plus-master/[Client]LUNA/CharSelect.cpp:142 "
        "calls LoadNpcChxList()",
    ),
    "note": (
        "NpcChxList.bin is a CMHFile version_base 20040308 simple record (893 B -> 879 B, "
        "strict UTF-8): 88 CRLF lines with no trailing newline: declared count '87' then 87 "
        "one-token .chx file names (87 distinct, length 8..13, all .chx; includes null.chx, "
        "n_dark.chx and titan_npc.chx). Row name = decimal 0-based EntryIndex. The decompiled "
        "client loads this file into CHXLIST.FileName (GameResourceManager.cpp:3328-3359) and "
        "GetNpcChxName is used by AppearanceManager.cpp:310-319; the runtime meaning is NOT "
        "proven and the table is not consumed by gameplay."),
}
CHX_LIST_SPECS = (ITEM_CHX_LIST_SPEC, NPC_CHX_LIST_SPEC)
ITEM_CHX_LIST_CSV = ITEM_CHX_LIST_SPEC["csv"]
ITEM_CHX_LIST_SCHEMA_PATH = ITEM_CHX_LIST_SPEC["schema_path"]
NPC_CHX_LIST_CSV = NPC_CHX_LIST_SPEC["csv"]
NPC_CHX_LIST_SCHEMA_PATH = NPC_CHX_LIST_SPEC["schema_path"]

TITAN_BREAK_LIST_SOURCE = "Resource/TitanBreakList.bin"
TITAN_BREAK_LIST_TABLE_NAME = "DT_TitanBreakList"
TITAN_BREAK_LIST_TABLE_PATH = "%s/%s" % (TABLE_DIR, TITAN_BREAK_LIST_TABLE_NAME)
TITAN_BREAK_LIST_CSV = os.path.join(DATA_DIR, "TitanBreakList.csv")
TITAN_BREAK_LIST_SCHEMA_PATH = os.path.join(DATA_DIR, "titan_break_list_schema.json")
TITAN_BREAK_LIST_CSV_COLUMNS = ("Name", "EntryIndex", "Value")
TITAN_BREAK_LIST_ENCODING = "utf-8"
TITAN_BREAK_LIST_MODE = "simple"
TITAN_BREAK_LIST_VERSION_BASE = 20040308
TITAN_BREAK_LIST_ROWS = 1
TITAN_BREAK_LIST_SOURCE_LINES = 1
TITAN_BREAK_LIST_SOURCE_BYTES = 19
TITAN_BREAK_LIST_DECODED_BYTES = 5
TITAN_BREAK_LIST_SOURCE_SHA256 = (
    "0755260674b32dfbbdc43b0a5c1d12c0f8c25e35a6cd33a32e402992bbf1a949")
TITAN_BREAK_LIST_DECODED_SHA256 = (
    "90b53df56816c127246136d4403aba3b26cec599b2b950fb2ba78d6c1fb4e6bf")
TITAN_BREAK_LIST_VALUE = 100
TITAN_BREAK_LIST_ANCHORS = ((0, 100),)
TITAN_BREAK_LIST_FIELDS = (
    ("EntryIndex", "0-based index of the source data line (also the row name)", "measured",
     "0-based consecutive data index in source order; 0..0 (1 row); the row name is its "
     "decimal spelling; not a source column; runtime semantics NOT interpreted"),
    ("Value", "the single source line (one canonical decimal integer token)", "measured",
     "one row, value 100 (only value in the file); unit and meaning NOT interpreted"),
)
TITAN_BREAK_LIST_NOT_INTERPRETED = (
    "the runtime meaning of the single Value token (100) is not stated in the source; the "
    "file has no header, comment or count line, so whether it is a count, a rate or an id "
    "cannot be determined",
    "no literal hit for TitanBreakList was found in client + lunaref (5147 files / "
    "2525423033 B); no decompiled consumer or getter mentions it",
    "no table loader or consumer was found; the table is not consumed by gameplay",
)
TITAN_BREAK_LIST_XREF_NOTE = (
    "text scan of client + .scratch/lunaref_utf8 (5147 files, 2525423033 B): literal "
    "TitanBreakList returned 0 hits; no table definition, loader or consumer was found")
TITAN_BREAK_LIST_NOTE = (
    "TitanBreakList.bin is a CMHFile version_base 20040308 simple record (19 B -> 5 B, "
    "strict UTF-8): one CRLF line with a trailing CRLF holding the single canonical decimal "
    "integer token 100; no header, comment, blank line or count line. Row name = decimal "
    "0-based EntryIndex (0). The runtime meaning of Value is NOT proven and the table is not "
    "consumed by gameplay.")

PLUS_ITEM_EFFECT_SOURCE = "Resource/Client/PlusItemEffect.bin"
PLUS_ITEM_EFFECT_TABLE_NAME = "DT_PlusItemEffect"
PLUS_ITEM_EFFECT_TABLE_PATH = "%s/%s" % (TABLE_DIR, PLUS_ITEM_EFFECT_TABLE_NAME)
PLUS_ITEM_EFFECT_CSV = os.path.join(DATA_DIR, "PlusItemEffect.csv")
PLUS_ITEM_EFFECT_SCHEMA_PATH = os.path.join(DATA_DIR, "plus_item_effect_schema.json")
PLUS_ITEM_EFFECT_ENCODING = "utf-8"
PLUS_ITEM_EFFECT_MODE = "aes-256-ecb-zero-key"
PLUS_ITEM_EFFECT_VERSION_BASE = 20150413
PLUS_ITEM_EFFECT_ROWS = 6
PLUS_ITEM_EFFECT_NAMES_PER_RECORD = 20
PLUS_ITEM_EFFECT_SOURCE_LINES = 72
PLUS_ITEM_EFFECT_BLANK_LINES = 6
PLUS_ITEM_EFFECT_CRLF_COUNT = 71
PLUS_ITEM_EFFECT_SOURCE_BYTES = 1742
PLUS_ITEM_EFFECT_DECODED_BYTES = 1728
PLUS_ITEM_EFFECT_SOURCE_SHA256 = (
    "26438a8fb2025ff1a833b737984ea3b0cb259a0261b52112f4bd4559d827ec12")
PLUS_ITEM_EFFECT_DECODED_SHA256 = (
    "a91c588d5290b7bdf826c932cb779bd2efcbf4589320c8535e6c92b60daf2b9a")
PLUS_ITEM_EFFECT_WEAPON_TOKENS = ((1, "gum"), (2, "kwon"), (3, "do"), (4, "chang"),
                                  (5, "gung"), (6, "amki"))
PLUS_ITEM_EFFECT_ANCHOR_TYPES = (1, 4, 6)
PLUS_ITEM_EFFECT_CSV_COLUMNS = ("Name", "ItemType") + tuple(
    "ChxName%d" % index for index in range(1, PLUS_ITEM_EFFECT_NAMES_PER_RECORD + 1))
PLUS_ITEM_EFFECT_FIELDS = (
    ("ItemType", "record header token (file.GetWord())", "measured",
     "6 rows: 1..6 (one each); the loader adds rows keyed by wItemType "
     "(GameResourceManager.cpp:3970,3977); runtime semantics NOT interpreted"),
) + tuple(
    ("ChxName%d" % index, "record name token %d (file.GetString())" % index, "measured",
     "one of 20 .chx name tokens per record (120 total: 60 m_*, 60 w_*; pairs +10 x3, "
     "+13 x3, +16 x4); stored verbatim; runtime meaning NOT interpreted")
    for index in range(1, PLUS_ITEM_EFFECT_NAMES_PER_RECORD + 1))
PLUS_ITEM_EFFECT_NOT_INTERPRETED = (
    "the runtime meaning of the .chx name tokens is not stated in the source; "
    "MAX_PLUSITEM_EFFECT_NUM is referenced at GameResourceManager.cpp:3972 but its "
    "definition was not found in the decompiled corpus; 20 names per record is inferred "
    "from the token layout 126 = 6 x (1 + 20) and the 6 distinct integer headers 1..6",
    "AppearanceManager.cpp:2381-2418 SetPlusItemEffect (decompiled copy) calls "
    "GetPlusItemEffectInfo(GetWeaponEquipType()), computes wIndex = ItemGrade - "
    "ePLUSITEM_EFFECT_10, picks szCHXName[wIndex] and sprintf 'm_%s'/'w_%s' by gender; the "
    "runtime effect is NOT proven and the table is not consumed by gameplay",
    "the .chx files referenced by the name tokens are not checked for existence; the .chx "
    "format is not interpreted",
    "no literal hit for PlusItemEffect was found in client + lunaref_utf8 (5147 files / "
    "2525423033 B)",
)
PLUS_ITEM_EFFECT_CONSUMER_EVIDENCE = (
    "Saved/scratch/original_render_audit/GameResourceManager.cpp:3947-3983 "
    "LoadPlusItemEffect opens Resource/Client/PlusItemEffect.bin, reads wItemType = "
    "file.GetWord(), loops i < MAX_PLUSITEM_EFFECT_NUM copying file.GetString() into "
    "szCHXName[i], then Add(pPlusItemEffectInfo, pPlusItemEffectInfo->wItemType)",
    "Saved/scratch/original_render_audit/GameResourceManager.cpp:3996-4006 "
    "GetPlusItemEffectInfo(WORD wItemType) scans the table for a matching wItemType",
    "Saved/scratch/original_render_audit/AppearanceManager.cpp:2381-2418 SetPlusItemEffect: "
    "when ItemGrade >= ePLUSITEM_EFFECT_10, wIndex = ItemGrade - ePLUSITEM_EFFECT_10, picks "
    "szCHXName[wIndex], sprintf 'm_%s'/'w_%s' by gender, Init(...) and AttachWeapon",
    "no literal hit for PlusItemEffect was found in client + lunaref_utf8 (5147 files / "
    "2525423033 B); the decompiled copies in Saved/scratch/original_render_audit carry "
    "the loader and consumer evidence",
)
PLUS_ITEM_EFFECT_NOTE = (
    "PlusItemEffect.bin is a CMHFile version_base 20150413 aes-256-ecb-zero-key record "
    "(1742 B -> 1728 B, strict UTF-8): 72 CRLF lines (71 CRLF, no trailing newline, 6 blank "
    "lines), 126 whitespace-separated tokens = 6 records x 21 tokens (integer wItemType "
    "then 20 .chx names read with file.GetString()). Row name = decimal ItemType; the "
    "column meaning is NOT interpreted and the table is not consumed by gameplay.")

AVATAR_ITEM_EXCEPTION_SOURCE = "Resource/Client/AvatarItemException.bin"
AVATAR_ITEM_EXCEPTION_TABLE_NAME = "DT_AvatarItemException"
AVATAR_ITEM_EXCEPTION_TABLE_PATH = "%s/%s" % (TABLE_DIR, AVATAR_ITEM_EXCEPTION_TABLE_NAME)
AVATAR_ITEM_EXCEPTION_CSV = os.path.join(DATA_DIR, "AvatarItemException.csv")
AVATAR_ITEM_EXCEPTION_SCHEMA_PATH = os.path.join(DATA_DIR,
                                                 "avatar_item_exception_schema.json")
AVATAR_ITEM_EXCEPTION_CSV_COLUMNS = ("Name", "ItemIndex", "Kind")
AVATAR_ITEM_EXCEPTION_ENCODING = "utf-8"
AVATAR_ITEM_EXCEPTION_MODE = "simple"
AVATAR_ITEM_EXCEPTION_VERSION_BASE = 20040308
AVATAR_ITEM_EXCEPTION_SOURCE_ROWS = 20
AVATAR_ITEM_EXCEPTION_ROWS = 19
AVATAR_ITEM_EXCEPTION_SOURCE_LINES = 20
AVATAR_ITEM_EXCEPTION_CRLF_COUNT = 19
AVATAR_ITEM_EXCEPTION_SOURCE_BYTES = 192
AVATAR_ITEM_EXCEPTION_DECODED_BYTES = 178
AVATAR_ITEM_EXCEPTION_SOURCE_SHA256 = (
    "e0ac9d886e0d7c6553df8fc713be868f4511904745b65add3e3510e892009158")
AVATAR_ITEM_EXCEPTION_DECODED_SHA256 = (
    "21c73b4c2b93ab848666b24584a45d26399f70fd5e565ca8c0420c39abffbc4f")
AVATAR_ITEM_EXCEPTION_DROPPED = ((20, 53226, 1, 0),)
AVATAR_ITEM_EXCEPTION_ANCHORS = ((53001, 0), (53003, 1), (53226, 0), (57697, 1))
AVATAR_ITEM_EXCEPTION_KIND_COUNTS = ((0, 6), (1, 13))
AVATAR_ITEM_EXCEPTION_FIELDS = (
    ("ItemIndex", "source column 0 (file.GetDword(); table key)", "measured",
     "19 effective rows, 53001..57697; the source has 20 rows but id 53226 appears twice "
     "and the first row wins (dropped row recorded in dropped_rows); runtime meaning NOT "
     "interpreted"),
    ("Kind", "source column 1 (file.GetDword())", "measured",
     "effective rows: 0 x6, 1 x13; meaning NOT interpreted"),
)
AVATAR_ITEM_EXCEPTION_NOT_INTERPRETED = (
    "the meaning of Kind (0 or 1) is not stated in the source; decompiled call sites "
    "(AppearanceManager.cpp:652,690,763,1323) call GetAvatarItemExcetion(wItemIndex) and "
    "read the returned AVATARITEM_EXCEPTION, but the runtime effect is NOT proven",
    "source line 20 (53226, 1) is discarded by the client loader "
    "(AppearanceManager.cpp:164-168: an existing dwItemIndex is SAFE_DELETE'd and skipped), "
    "so the effective table keeps source line 9 (53226 -> 0); recorded in dropped_rows",
    "no literal hit for AvatarItemException was found in client + lunaref_utf8 (5147 files "
    "/ 2525423033 B)",
)
AVATAR_ITEM_EXCEPTION_CONSUMER_EVIDENCE = (
    "Saved/scratch/original_render_audit/AppearanceManager.cpp:136-175 "
    "LoadAvatarItemExcetionList opens Resource/Client/AvatarItemException.bin, reads "
    "dwItemIndex = file.GetDword() and Kind = file.GetDword(), skips an already-present "
    "dwItemIndex (SAFE_DELETE + continue) and Add(pAvatarItemExcetion, dwItemIndex)",
    "Saved/scratch/original_render_audit/AppearanceManager.cpp:177-180 "
    "GetAvatarItemExcetion(WORD wItemIndex) returns the table row for wItemIndex",
    "Saved/scratch/original_render_audit/AppearanceManager.cpp:652,690,763,1323 call "
    "GetAvatarItemExcetion(...) and read the returned AVATARITEM_EXCEPTION",
)
AVATAR_ITEM_EXCEPTION_NOTE = (
    "AvatarItemException.bin is a CMHFile version_base 20040308 simple record (192 B -> "
    "178 B, strict UTF-8): 20 CRLF lines (19 CRLF, no trailing newline) with 2 tab-separated "
    "decimal tokens per line (ItemIndex, Kind). The client loader keeps the first row per "
    "ItemIndex, so source line 20 (53226, 1) is dropped and the effective table has 19 rows "
    "(53226 -> 0 from source line 9). Row name = decimal ItemIndex; the column meaning is "
    "NOT interpreted and the table is not consumed by gameplay.")

SMONSTER_LIST_SOURCE = "Resource/SMonsterList.bin"
SMONSTER_LIST_TABLE_NAME = "DT_SMonsterList"
SMONSTER_LIST_TABLE_PATH = "%s/%s" % (TABLE_DIR, SMONSTER_LIST_TABLE_NAME)
SMONSTER_LIST_CSV = os.path.join(DATA_DIR, "SMonsterList.csv")
SMONSTER_LIST_SCHEMA_PATH = os.path.join(DATA_DIR, "smonster_list_schema.json")
SMONSTER_LIST_CSV_COLUMNS = ("Name", "EntryIndex", "LeadingValue", "FileName")
SMONSTER_LIST_ENCODING = "utf-8"
SMONSTER_LIST_MODE = "simple"
SMONSTER_LIST_VERSION_BASE = 20040308
SMONSTER_LIST_ROWS = 2
SMONSTER_LIST_DECLARED_COUNT = 2
SMONSTER_LIST_SOURCE_LINES = 3
SMONSTER_LIST_CRLF_COUNT = 2
SMONSTER_LIST_SOURCE_BYTES = 47
SMONSTER_LIST_DECODED_BYTES = 33
SMONSTER_LIST_SOURCE_SHA256 = (
    "3a5ba0dffd1d3a954f7bc1a794710bc5de85570ef844df8af57fd45b4789eb11")
SMONSTER_LIST_DECODED_SHA256 = (
    "48324c50a0e6a5c456068e4fe95d710fa39aec07fd6e0996a86404e736f04d3d")
SMONSTER_LIST_ANCHORS = ((0, 0, "sBoss001.bin"), (1, 1, "sBoss002.bin"))
SMONSTER_LIST_FIELDS = (
    ("EntryIndex", "0-based loop index i passed to LoadSMonsterInfo (also the row name)",
     "measured", "0..1 (2 rows); not a source column; runtime semantics NOT interpreted"),
    ("LeadingValue", "source column 0 literal (read then discarded by the loader)",
     "measured", "0, 1; GameResourceManager.cpp:1152 file.GetInt() result is not stored; "
     "meaning NOT interpreted"),
    ("FileName", "source column 1 literal file name", "measured",
     "sBoss001.bin, sBoss002.bin; neither exists under Resource/ in the fixed client "
     "corpus; meaning NOT interpreted"),
)
SMONSTER_LIST_NOT_INTERPRETED = (
    "the declared count 2 equals the 2 data lines; the decompiled client loader "
    "(GameResourceManager.cpp:1137-1158) reads the count with file.GetInt(), then per line "
    "reads and discards an integer (file.GetInt()) and calls LoadSMonsterInfo(i, "
    "file.GetString()) with the 0-based loop index i",
    "LoadSMonsterInfo (GameResourceManager.cpp:1177-1370) opens ./Resource/<FileName>, parses "
    "a directive file and adds the row keyed by its internal MonsterKind at :1369; the idx "
    "argument is not used in the decompiled body",
    "the referenced files Resource/sBoss001.bin and Resource/sBoss002.bin are absent from "
    "the fixed client corpus (probed), so the runtime population of this table is NOT proven",
    "the meaning of LeadingValue and FileName is NOT interpreted; consumer getters exist "
    "(GameResourceManager.cpp:1159-1162,1164-1175; AppearanceManager.cpp:1689,1714,1804) "
    "but the table is not consumed by gameplay",
    "no literal hit for SMonsterList was found in client + lunaref_utf8 (5147 files / "
    "2525423033 B)",
)
SMONSTER_LIST_CONSUMER_EVIDENCE = (
    "Saved/scratch/original_render_audit/GameResourceManager.cpp:1137-1158 LoadSMonsterList "
    "reads int num = file.GetInt(), then per line file.GetInt() (discarded) and "
    "LoadSMonsterInfo(i, file.GetString())",
    "Saved/scratch/original_render_audit/GameResourceManager.cpp:1177-1370 LoadSMonsterInfo "
    "opens ./Resource/<fileName>, parses #-directives and adds the row keyed by "
    "MonsterKind at :1369 (idx unused in the body)",
    "Saved/scratch/original_render_audit/GameResourceManager.cpp:1159-1162 "
    "GetMonsterListInfo(idx) returns m_SMonsterListTable.GetData(idx); :1164-1175 "
    "GetMonsterIndexForName compares Name and returns MonsterKind",
    "Saved/scratch/original_render_audit/AppearanceManager.cpp:1689,1714,1804 call "
    "GAMERESRCMNGR->GetMonsterListInfo(mkind)",
    "referenced Resource/sBoss001.bin and Resource/sBoss002.bin are absent from the fixed "
    "client corpus (probed); the literal SMonsterList label has no hit in client + "
    "lunaref_utf8 (5147 files / 2525423033 B), only the decompiled copies mention "
    "LoadSMonsterList",
)
SMONSTER_LIST_NOTE = (
    "SMonsterList.bin is a CMHFile version_base 20040308 simple record (47 B -> 33 B, strict "
    "UTF-8): 3 CRLF lines (2 CRLF, no trailing newline): declared count '2' then 2 data "
    "lines of 2 tab-separated tokens (an integer read and discarded by the loader, then a "
    "file name). Row name = decimal 0-based EntryIndex; the column meaning is NOT "
    "interpreted and the table is not consumed by gameplay.")


SIEGE_WAR_MAP_INFO_SOURCE = "Resource/SiegeWarMapInfo.bin"
SIEGE_WAR_MAP_INFO_ROWS = 5
SIEGE_WAR_MAP_INFO_SOURCE_LINES = 7
SIEGE_WAR_MAP_INFO_SOURCE_TOKENS = 4
SIEGE_WAR_MAP_INFO_TABLE_NAME = "DT_SiegeWarMapInfo"
SIEGE_WAR_MAP_INFO_TABLE_PATH = "%s/%s" % (TABLE_DIR, SIEGE_WAR_MAP_INFO_TABLE_NAME)
SIEGE_WAR_MAP_INFO_CSV = os.path.join(DATA_DIR, "SiegeWarMapInfo.csv")
SIEGE_WAR_MAP_INFO_SCHEMA_PATH = os.path.join(DATA_DIR, "siege_war_map_info_schema.json")
SIEGE_WAR_MAP_INFO_CSV_COLUMNS = ("Name", "Directive", "Kind", "MapId", "Value")
SIEGE_WAR_MAP_INFO_ENCODING = "utf-8"
SIEGE_WAR_MAP_INFO_VERSION_BASE = 20040308
SIEGE_WAR_MAP_INFO_MODE = "simple"
SIEGE_WAR_MAP_INFO_DIRECTIVE = "VILLAGEMAP"
SIEGE_WAR_MAP_INFO_TERMINATOR = "END"
SIEGE_WAR_MAP_INFO_VALUES = (
    ("VILLAGEMAP", 2, 1, 5),
    ("VILLAGEMAP", 2, 6, 5),
    ("VILLAGEMAP", 2, 7, 5),
    ("VILLAGEMAP", 2, 12, 5),
    ("VILLAGEMAP", 2, 17, 5),
)
SIEGE_WAR_MAP_INFO_FIELDS = (
    ("Directive", "token 0 of each data line, leading # stripped", "measured",
     "VILLAGEMAP on all 5 lines; meaning NOT interpreted"),
    ("Kind", "token 1 of each data line", "measured",
     "2 on all 5 lines (1 distinct value); meaning NOT interpreted"),
    ("MapId", "token 2 of each data line (also the row name)", "observed",
     "1 / 6 / 7 / 12 / 17, ascending and 5 distinct; 4 of 5 (6/7/12/17) also appear as map ids "
     "in PreLoadData.bin, 1 does not; whether it names a map is a hypothesis"),
    ("Value", "token 3 of each data line", "measured",
     "5 on all 5 lines (1 distinct value); unit and meaning NOT interpreted"),
)
SIEGE_WAR_MAP_INFO_NOT_INTERPRETED = (
    "the runtime meaning of Directive (VILLAGEMAP), Kind (2) and Value (5) is not stated "
    "anywhere in the source; what the constant 2 and 5 mean is a hypothesis",
    "the third token (1/6/7/12/17) looks like a map id (4 of 5 values also appear in "
    "PreLoadData.bin's #MAPNUM map ids) but that is NOT proven, and map id 1 is absent from "
    "PreLoadData.bin",
    "no decompiled source or client binary reference to SiegeWarMapInfo was found (client + "
    "lunaref text scan of 5141 files / 674031328 B: 0 hits for SiegeWarMapInfo/VILLAGEMAP/"
    "VillageMap/vewarMap/siegemap/Siegemap/siegewar), so no consumer is wired to this table",
)


SURYUN_MONSTER_SOURCE = "Resource/SuryunMonster.bin"
SURYUN_MONSTER_ROWS = 100
SURYUN_MONSTER_SOURCE_LINES = 100
SURYUN_MONSTER_SOURCE_COLUMNS = 16
SURYUN_MONSTER_SLOTS = 5
SURYUN_MONSTER_TABLE_NAME = "DT_SuryunMonster"
SURYUN_MONSTER_TABLE_PATH = "%s/%s" % (TABLE_DIR, SURYUN_MONSTER_TABLE_NAME)
SURYUN_MONSTER_CSV = os.path.join(DATA_DIR, "SuryunMonster.csv")
SURYUN_MONSTER_SCHEMA_PATH = os.path.join(DATA_DIR, "suryun_monster_schema.json")
SURYUN_MONSTER_CSV_COLUMNS = ("Name", "EntryId") + tuple(
    "Slot%d%s" % (slot, suffix)
    for slot in range(1, SURYUN_MONSTER_SLOTS + 1)
    for suffix in ("MonsterId", "AuxA", "AuxB"))
SURYUN_MONSTER_ENCODING = "utf-8"
SURYUN_MONSTER_VERSION_BASE = 20040308
SURYUN_MONSTER_MODE = "simple"
SURYUN_MONSTER_SLOT_LAYOUT = ("MonsterId", "AuxA", "AuxB")
SURYUN_MONSTER_ANCHORS = {
    1: (1, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0),
    5: (5, 1, 0, 0, 2, 0, 0, 3, 0, 0, 4, 0, 0, 5, 0, 0),
    10: (10, 6, 11, 0, 7, 15, 0, 9, 16, 0, 8, 12, 0, 13, 14, 31),
    32: (32, 36, 46, 0, 47, 100, 0, 27, 92, 0, 48, 67, 0, 37, 49, 101),
    80: (80, 121, 0, 0, 122, 0, 0, 119, 0, 0, 118, 128, 0, 129, 0, 0),
    100: (100, 132, 0, 0, 132, 0, 0, 132, 0, 0, 132, 0, 0, 132, 0, 0),
}
# (from_entry, to_entry, source_slot, source_triple, target_slot, target_triple)
SURYUN_MONSTER_WINDOW_BREAKS = (
    (26, 27, 5, (24, 30, 0), 4, (24, 0, 0)),
    (30, 31, 2, (30, 0, 0), 1, (24, 0, 0)),
    (38, 39, 2, (54, 0, 0), 1, (93, 0, 0)),
)
SURYUN_MONSTER_UNIFORM_ROWS = (1,) + tuple(range(87, 101))
SURYUN_MONSTER_FIELDS = (
    ("EntryId", "column 0 (also the row name)", "measured",
     "1..100 consecutive ascending, 100 distinct values"),
) + tuple(
    entry
    for slot in range(1, SURYUN_MONSTER_SLOTS + 1)
    for entry in (
        ("Slot%dMonsterId" % slot, "column %d of each row" % (1 + 3 * (slot - 1)), "observed",
         "integer 1..154; every value (100/100) hits a Monster.csv MonsterId (659 ids, 1..836); "
         "the meaning and any spawn/level/weight rule are NOT interpreted"),
        ("Slot%dAuxA" % slot, "column %d of each row" % (2 + 3 * (slot - 1)), "measured",
         "literal integer 0..128; every nonzero value hits a Monster.csv MonsterId; the "
         "meaning is NOT interpreted"),
        ("Slot%dAuxB" % slot, "column %d of each row" % (3 + 3 * (slot - 1)), "measured",
         "literal integer; observed values {0, 31, 101}; nonzero values are 31 and 101, both "
         "hitting a Monster.csv MonsterId; the meaning is NOT interpreted"),
    ))
SURYUN_MONSTER_NOT_INTERPRETED = (
    "the runtime meaning of AuxA and AuxB (the second and third integer of each of the 5 slot "
    "triples) is not stated anywhere in the source; whether they are AI, skill, drop, event "
    "or weight values is a hypothesis",
    "the MonsterId columns (500/500 values hit Monster.csv, 77 distinct ids in 1..154) look "
    "like monster ids, but no spawn, level, weight or progression rule is proven",
    "the sliding-window pattern (row L slots 1..4 repeat row L-1 slots 2..5) holds in 393 of "
    "396 comparisons; the 3 breaks (26->27: slot5 (24,30,0) vs slot4 (24,0,0); 30->31: slot2 "
    "(30,0,0) vs slot1 (24,0,0); 38->39: slot2 (54,0,0) vs slot1 (93,0,0)) are recorded "
    "literally and NOT explained",
    "no decompiled source or client binary reference to SuryunMonster was found (client + "
    "lunaref text scan of 5141 files / 674031328 B: 0 hits for SuryunMonster/SuryunLevelChange/"
    "Suryun/suryun/SURYUN), so no consumer is wired to this table",
)


SURYUN_LEVEL_CHANGE_SOURCE = "Resource/SuryunLevelChange.bin"
SURYUN_LEVEL_CHANGE_ROWS = 96
SURYUN_LEVEL_CHANGE_SOURCE_LINES = 96
SURYUN_LEVEL_CHANGE_SOURCE_COLUMNS = 4
SURYUN_LEVEL_CHANGE_ENTRY_MIN = 5
SURYUN_LEVEL_CHANGE_ENTRY_MAX = 100
SURYUN_LEVEL_CHANGE_TABLE_NAME = "DT_SuryunLevelChange"
SURYUN_LEVEL_CHANGE_TABLE_PATH = "%s/%s" % (TABLE_DIR, SURYUN_LEVEL_CHANGE_TABLE_NAME)
SURYUN_LEVEL_CHANGE_CSV = os.path.join(DATA_DIR, "SuryunLevelChange.csv")
SURYUN_LEVEL_CHANGE_SCHEMA_PATH = os.path.join(DATA_DIR, "suryun_level_change_schema.json")
SURYUN_LEVEL_CHANGE_CSV_COLUMNS = ("Name", "EntryId", "Value1", "Value2", "Value3")
SURYUN_LEVEL_CHANGE_ENCODING = "utf-8"
SURYUN_LEVEL_CHANGE_VERSION_BASE = 20040308
SURYUN_LEVEL_CHANGE_MODE = "simple"
SURYUN_LEVEL_CHANGE_ANCHORS = {
    5: (5, -3, 7, 8),
    6: (6, -2, 8, 9),
    8: (8, 0, 10, 11),
    32: (32, -14, -6, -1),
    53: (53, -26, -18, -18),
    69: (69, -34, -28, -34),
    100: (100, -51, -46, -65),
}
SURYUN_LEVEL_CHANGE_COLUMN_RANGES = ((-51, 0), (-46, 10), (-65, 11))
SURYUN_LEVEL_CHANGE_COLUMN_DISTINCT = (52, 57, 77)
SURYUN_LEVEL_CHANGE_COLUMN_SIGNS = ((0, 94, 2), (14, 79, 3), (23, 69, 4))
SURYUN_LEVEL_CHANGE_VALUE1_EQ_VALUE3_ROWS = (69, 70, 71, 72)
SURYUN_LEVEL_CHANGE_VALUE2_EQ_VALUE3_ROWS = (53, 54)
SURYUN_LEVEL_CHANGE_FIELDS = (
    ("EntryId", "column 0 (also the row name)", "measured",
     "bare unsigned decimal integer 5..100, consecutive ascending, 96 distinct values, no '+' "
     "prefix and no leading zeros; whether it indexes a level is a hypothesis and NOT verified"),
    ("Value1", "column 1 of each row (signed literal: positive has '+', zero is '0', negative)",
     "measured",
     "integer -51..0, 52 distinct values; token signs: 0 positive, 94 negative, 2 zero; NOT "
     "monotonically non-increasing overall (starts -3/-2/-1/0/0 then decreases); meaning is NOT "
     "interpreted"),
    ("Value2", "column 2 of each row (signed literal: positive has '+', zero is '0', negative)",
     "measured",
     "integer -46..10, 57 distinct values; token signs: 14 positive, 79 negative, 3 zero; NOT "
     "monotonically non-increasing (starts +7/+8/+9/+10 then decreases); Value1 <= Value2 holds "
     "on 96/96 rows; meaning is NOT interpreted"),
    ("Value3", "column 3 of each row (signed literal: positive has '+', zero is '0', negative)",
     "measured",
     "integer -65..11, 77 distinct values; token signs: 23 positive, 69 negative, 4 zero; NOT "
     "monotonically non-increasing; equals Value1 on rows 69/70/71/72 and equals Value2 on rows "
     "53/54; meaning is NOT interpreted"),
)
SURYUN_LEVEL_CHANGE_NOT_INTERPRETED = (
    "the runtime meaning of EntryId (a bare 5..100 integer) and of Value1/Value2/Value3 (signed "
    "integers) is not stated anywhere in the source; whether they are a level threshold, a "
    "change/ratio/bonus/penalty, a range or a delta is a hypothesis",
    "the three signed columns are NOT monotonically non-increasing and the differences "
    "(Value3-Value2 and Value2-Value1) vary from row to row; the pattern is recorded literally "
    "and NOT explained",
    "no decompiled source or client binary reference to SuryunLevelChange was found (client + "
    "lunaref text scan of 5141 files / 674031328 B: 0 hits for SuryunLevelChange/SuryunMonster/"
    "LevelChange), so no consumer is wired to this table",
)


PET_MERGE_LIST_SOURCE = "Resource/PetMergeList.bin"
PET_MERGE_LIST_ROWS = 114
PET_MERGE_LIST_SOURCE_LINES = 114
PET_MERGE_LIST_SOURCE_COLUMNS = 5
PET_MERGE_LIST_ENTRY_MIN = 3
PET_MERGE_LIST_ENTRY_MAX = 137
PET_MERGE_LIST_ENTRY_DISTINCT = 114
PET_MERGE_LIST_ENTRY_GAPS = (9, 11, 12) + tuple(range(102, 118)) + (124, 131)
PET_MERGE_LIST_BASE_COUNT = 19
PET_MERGE_LIST_ROWS_PER_BASE = 6
PET_MERGE_LIST_TARGET_ITEM_MIN = 60713
PET_MERGE_LIST_TARGET_ITEM_MAX = 62084
PET_MERGE_LIST_TARGET_ITEM_DISTINCT = 114
PET_MERGE_LIST_TABLE_NAME = "DT_PetMergeList"
PET_MERGE_LIST_TABLE_PATH = "%s/%s" % (TABLE_DIR, PET_MERGE_LIST_TABLE_NAME)
PET_MERGE_LIST_CSV = os.path.join(DATA_DIR, "PetMergeList.csv")
PET_MERGE_LIST_SCHEMA_PATH = os.path.join(DATA_DIR, "pet_merge_list_schema.json")
PET_MERGE_LIST_CSV_COLUMNS = ("Name", "EntryId", "SourceName", "TargetItemId", "TargetName",
                              "Value")
PET_MERGE_LIST_ENCODING = "cp949"
PET_MERGE_LIST_VERSION_BASE = 20230131
PET_MERGE_LIST_MODE = "aes-256-ecb-zero-key"
PET_MERGE_LIST_VALUE_BY_GRADE = {1: 9000, 2: 8000, 3: 7000, 4: 6000, 5: 5000, 6: 5000}
PET_MERGE_LIST_VALUE_COUNTS = ((5000, 38), (6000, 19), (7000, 19), (8000, 19), (9000, 19))
PET_MERGE_LIST_GRADE_COUNTS = ((1, 19), (2, 19), (3, 19), (4, 19), (5, 19), (6, 19))
PET_MERGE_LIST_BASES = ("홍령", "와룡", "루루", "마마꾸", "귀령", "어롱이", "푼푼", "신조", "미유",
                        "닐슨", "맹호", "데몬", "눈사람", "초코", "용용", "캐플", "자룡", "펠리",
                        "아르")
PET_MERGE_LIST_ANCHORS = {
    3: (3, "홍령^s(1성)", 60713, "홍령^s(2성)", 9000),
    4: (4, "와룡^s(1성)", 60714, "와룡^s(2성)", 9000),
    5: (5, "루루^s(1성)", 60715, "루루^s(2성)", 9000),
    137: (137, "아르^s(6성)", 62084, "아르^s(7성)", 5000),
}
PET_MERGE_LIST_FIELDS = (
    ("EntryId", "column 0 (also the row name)", "measured",
     "bare unsigned decimal integer 3..137 with gaps, 114 distinct values in ascending order "
     "(gaps: 9, 11, 12, 102..117, 124, 131); every value is a PetList.bin column 0 id "
     "(114/114 rows)"),
    ("SourceName", "column 1", "measured",
     "strict CP949 Korean name in the form '<base>^s(<grade>성)' on 114/114 rows (19 distinct "
     "bases x 6 source grades 1..6); the base equals the TargetName base and the source grade "
     "equals the PetList.bin star count on 114/114 rows; the '^s(...)' markup meaning is NOT "
     "interpreted"),
    ("TargetItemId", "column 2", "measured",
     "bare unsigned decimal integer 60713..62084, 114 distinct values; every value exists in "
     "ItemList.bin (114/114 rows) and the ItemList.bin name star count equals the TargetName "
     "grade on 114/114 rows"),
    ("TargetName", "column 3", "measured",
     "strict CP949 Korean name in the form '<base>^s(<grade>성)' with grade == source grade + 1 "
     "on 114/114 rows (grades 2..7)"),
    ("Value", "column 4", "measured",
     "bare unsigned decimal integer in {5000, 6000, 7000, 8000, 9000}; determined by the source "
     "grade: 1->9000, 2->8000, 3->7000, 4->6000, 5->5000, 6->5000 (counts 38x5000 and 19x each "
     "other value); the runtime meaning (cost, rate or price) is NOT interpreted"),
)
PET_MERGE_LIST_NOT_INTERPRETED = (
    "the runtime meaning of Value (cost / rate / price) is not stated in the source; the mapping "
    "'source grade -> Value' is measured literally and NOT explained",
    "the meaning of the Korean '<base>^s(<grade>성)' markup and the reason the table stores "
    "Korean base names while ItemList.bin / PetList.bin show GBK Chinese names is not explained",
    "no decompiled source or client binary reference to PetMergeList was found (client + "
    ".scratch/lunaref_utf8 text scan of 5147 files / 2525423033 B: 0 hits for "
    "PetMergeList/PetMerge/petmergelist), so no consumer is wired to this table",
)


# --- LXJ-637: PetList (fixed CN2025 client, strict GBK, 138 rows x 51 tab tokens) -------------
# CMHFile version_base 20230131, aes-256-ecb-zero-key: 31550 B -> 31530 B decoded (text
# 30649 chars, CRLF x 137, no trailing newline, no header).  Wide table: only the 9
# evidence-backed columns are exposed in the CSV/UDataTable/C++ row struct; the 12 constant
# columns and 30 candidate columns stay in the column ledger and candidate notes.
PET_LIST_SOURCE = "Resource/PetList.bin"
PET_LIST_ROWS = 138
PET_LIST_SOURCE_LINES = 138
PET_LIST_SOURCE_COLUMNS = 51
PET_LIST_ENTRY_MIN = 1
PET_LIST_ENTRY_MAX = 138
PET_LIST_ENTRY_DISTINCT = 138
PET_LIST_NAME_DISTINCT = 138
PET_LIST_NAME_MIN_LEN = 3
PET_LIST_NAME_MAX_LEN = 14
PET_LIST_GRADE_COUNTS = ((0, 6), (1, 18), (2, 19), (3, 19), (4, 19), (5, 19), (6, 19), (7, 19))
PET_LIST_STAR_MISMATCH = ((8, "妮娜猫(★)", 0, 1),)
PET_LIST_GRADE0_ENTRY_IDS = (1, 2, 8, 9, 11, 12)
PET_LIST_CHX_COLUMN_DISTINCT = 23
PET_LIST_CHX_DISTINCT = 55
PET_LIST_CHX_STUDY_HITS = 55
PET_LIST_CHX_EXACT_CASE_HITS = 1
PET_LIST_DIE_COLUMN_DISTINCT = 11
PET_LIST_DIE_DISTINCT = 29
PET_LIST_DIE_STUDY_HITS = 27
PET_LIST_DIE_EXACT_CASE_HITS = 27
PET_LIST_DIE_MISSING = ("P011_die.beff", "P012_die.beff")
PET_LIST_GROUP_SIZES = ((1, 4), (7, 18), (8, 1))
PET_LIST_TABLE_NAME = "DT_PetList"
PET_LIST_TABLE_PATH = "%s/%s" % (TABLE_DIR, PET_LIST_TABLE_NAME)
PET_LIST_CSV = os.path.join(DATA_DIR, "PetList.csv")
PET_LIST_SCHEMA_PATH = os.path.join(DATA_DIR, "pet_list_schema.json")
# Must match FLXJPetListRow in Source/LingXuJie/LXJPetListTable.h.
PET_LIST_CSV_COLUMNS = ("Name", "EntryId", "DisplayName", "Grade", "ChxName1", "ChxName2",
                        "ChxName3", "DieEffect1", "DieEffect2", "DieEffect3")
PET_LIST_ENCODING = "gbk"
PET_LIST_VERSION_BASE = 20230131
PET_LIST_MODE = "aes-256-ecb-zero-key"
PET_LIST_CHX_STUDY_DIR = ("extracted", "Pet")
PET_LIST_DIE_STUDY_DIR = ("client", "Resource", "EffectScript")
PET_LIST_INTERPRETED_COLUMNS = (0, 1, 2, 5, 6, 7, 27, 28, 29)
PET_LIST_CONSTANT_COLUMNS = (3, 13, 14, 15, 16, 17, 18, 19, 20, 36, 43, 50)
PET_LIST_CANDIDATE_COLUMNS = (4, 8, 9, 10, 11, 12, 21, 22, 23, 24, 25, 26,
                              30, 31, 32, 33, 34, 35, 37, 38, 39, 40, 41, 42,
                              44, 45, 46, 47, 48, 49)
PET_LIST_UNINTERPRETED_COLUMNS = [c for c in range(PET_LIST_SOURCE_COLUMNS)
                                  if c not in PET_LIST_INTERPRETED_COLUMNS]
PET_LIST_ANCHORS = {
    1: (1, "小呆呆", 0, "P001_A.chx", "P001_B.chx", "P001_C.chx",
        "P001_A_die.beff", "P001_B_die.beff", "P001_C_die.beff"),
    2: (2, "雷族后裔", 0, "P002_A.chx", "P002_B.chx", "P002_C.chx",
        "P002_A_die.beff", "P002_B_die.beff", "P002_C_die.beff"),
    3: (3, "红姬(★)", 1, "P003_A.chx", "P003_B.chx", "P003_C.chx",
        "P003_A_die.beff", "P003_B_die.beff", "P003_C_die.beff"),
    8: (8, "妮娜猫(★)", 0, "P008_A.chx", "P008_A.chx", "P008_A.chx",
        "P008_A_die.beff", "P008_B_die.beff", "P008_C_die.beff"),
    11: (11, "墨香纸娃娃", 0, "P011.chx", "P011.chx", "P011.chx",
         "P011_die.beff", "P011_die.beff", "P011_die.beff"),
    13: (13, "神雕(★)", 1, "P013_C.chx", "P013_B.chx", "P013_A.chx",
         "P003_A_die.beff", "P003_B_die.beff", "P003_C_die.beff"),
    16: (16, "吊睛白额虎(★)", 1, "P_TigerBaby.chx", "P_Tiger.chx", "P_WhiteTiger.chx",
         "P003_A_die.beff", "P003_B_die.beff", "P003_C_die.beff"),
    96: (96, "青苹果(★)", 1, "p_capple.chx", "p_capple.chx", "p_capple.chx",
         "P007_A_die.beff", "P007_B_die.beff", "P007_C_die.beff"),
    138: (138, "大角羊(★★★★★★★)", 7, "P027_A.chx", "P027_A.chx", "P027_A.chx",
          "P007_A_die.beff", "P007_B_die.beff", "P007_C_die.beff"),
}
PET_LIST_FIELDS = (
    ("EntryId", "column 0 (also the row name)", "measured",
     "bare unsigned decimal integer 1..138 contiguous ascending, 138 distinct values; the row "
     "name is the decimal EntryId"),
    ("DisplayName", "column 1", "measured",
     "strict GBK Chinese display name (3..14 characters, 138 distinct values); rows with at "
     "least one star carry a '(★...)' suffix whose star count equals Grade on 137/138 rows "
     "(the only exception is EntryId 8 '妮娜猫(★)' with 1 star and Grade 0)"),
    ("Grade", "column 2", "measured",
     "bare unsigned decimal integer 0..7; histogram 0:6, 1:18, 2..7:19 each; equals the "
     "DisplayName star count on 137/138 rows (exception EntryId 8) and the PetMergeList.bin "
     "source star count on 114/114 rows; the runtime meaning of Grade is NOT interpreted"),
    ("ChxName1", "column 5", "measured",
     "literal '*.chx' file name (23 distinct values in this column; 55 distinct across "
     "columns 5/6/7); all 55 names exist case-insensitively under extracted/Pet (exact case "
     "1/55 because the extracted files are lowercase); the semantics of the three slots are "
     "NOT interpreted"),
    ("ChxName2", "column 6", "measured",
     "literal '*.chx' file name (23 distinct values in this column); same 55-name union as "
     "ChxName1/ChxName3"),
    ("ChxName3", "column 7", "measured",
     "literal '*.chx' file name (23 distinct values in this column); same 55-name union as "
     "ChxName1/ChxName2"),
    ("DieEffect1", "column 27", "measured",
     "literal '*_die.beff' file name (11 distinct values in this column; 29 distinct across "
     "columns 27/28/29); 27 of the 29 exist under client/Resource/EffectScript (P011_die.beff "
     "and P012_die.beff are missing there); the semantics are NOT interpreted"),
    ("DieEffect2", "column 28", "measured",
     "literal '*_die.beff' file name (11 distinct values in this column); same 29-name union "
     "as DieEffect1/DieEffect3"),
    ("DieEffect3", "column 29", "measured",
     "literal '*_die.beff' file name (11 distinct values in this column); same 29-name union "
     "as DieEffect1/DieEffect2"),
)
PET_LIST_CANDIDATE_NOTES = (
    ("4", "23 distinct bare integers 752..2973, constant inside each column-5 group (one value "
          "per group) - candidate model/resource id; NOT interpreted"),
    ("8", "7 distinct decimal literals 0.4/0.7/0.75/0.9/1/1.2/2.5, constant inside each "
          "column-5 group - candidate scale; NOT interpreted"),
    ("9", "bare integer in {1, 40}; 40 appears only on EntryId 2 (雷族后裔) - NOT interpreted"),
    ("10..12", "7/7/9 distinct bare integers 80..210, constant per column-5 group - candidates; "
               "NOT interpreted"),
    ("21..23", "3/3/3 distinct bare integers 1000..3000 - candidates; NOT interpreted"),
    ("24..26", "3/4/4 distinct bare integers 0..3 (zero on 12/10/9 rows) - candidates; NOT "
               "interpreted"),
    ("30..35,37..42,44..49", "three parallel 6-integer bands (37==30+1 on 62/138 rows, "
                             "44==37+1 on 66/138 rows) - candidates; NOT interpreted"),
)
PET_LIST_NOT_INTERPRETED = (
    "the runtime meaning of Grade, the three .chx slots (columns 5/6/7) and the three "
    "*_die.beff slots (columns 27/28/29) is not stated in the source; only the literal values "
    "and their measured relations are recorded",
    "42 of the 51 columns are not exposed: 12 constant columns (3, 13, 14..20, 36, 43, 50 where "
    "column 13 is constant 1 and the rest constant 0) and 30 candidate columns listed in "
    "candidate_columns; their meaning is NOT interpreted",
    "P011_die.beff and P012_die.beff (EntryId 11 and 12) are referenced by PetList.bin but do "
    "not exist under client/Resource/EffectScript in the study tree (measured 27/29); the "
    "reason is not explained",
    "no decompiled source or client binary reference to PetList was found (client + "
    ".scratch/lunaref_utf8 text scan of 5141 files / 674031328 B: 0 hits for PetList.bin/"
    "PetList), so no consumer is wired to this table",
)

AVATAR_EQUIP_SOURCE = "Resource/AvatarEquip.bin"
AVATAR_EQUIP_ROWS = 1745
AVATAR_EQUIP_SOURCE_LINES = 1745
AVATAR_EQUIP_SOURCE_COLUMNS = 26
AVATAR_EQUIP_ITEM_MIN = 51107
AVATAR_EQUIP_ITEM_MAX = 65334
AVATAR_EQUIP_ITEM_DISTINCT = 1745
AVATAR_EQUIP_ENCODING = "utf-8"
AVATAR_EQUIP_VERSION_BASE = 20230131
AVATAR_EQUIP_MODE = "aes-256-ecb-zero-key"
AVATAR_EQUIP_TABLE_NAME = "DT_AvatarEquip"
AVATAR_EQUIP_TABLE_PATH = "%s/%s" % (TABLE_DIR, AVATAR_EQUIP_TABLE_NAME)
AVATAR_EQUIP_CSV = os.path.join(DATA_DIR, "AvatarEquip.csv")
AVATAR_EQUIP_SCHEMA_PATH = os.path.join(DATA_DIR, "avatar_equip_schema.json")
# Must match FLXJAvatarEquipRow in Source/LingXuJie/LXJAvatarEquipTable.h (Value1..Value25 are
# source columns 1..25, exposed as literal integers).
AVATAR_EQUIP_CSV_COLUMNS = ("Name", "ItemId") + tuple(
    "Value%d" % index for index in range(1, AVATAR_EQUIP_SOURCE_COLUMNS))
AVATAR_EQUIP_COLUMN_HISTOGRAMS = (
    (1, ((0, 47), (1, 47), (2, 1651))),
    (2, ((0, 360), (1, 155), (2, 1), (3, 109), (4, 33), (6, 473), (7, 19), (8, 118), (9, 25),
         (10, 259), (17, 32), (18, 32), (19, 32), (20, 32), (21, 32), (22, 33))),
    (3, ((0, 163), (1, 1582))),
    (4, ((0, 363), (1, 1382))),
    (5, ((0, 1), (1, 1744))),
    (6, ((0, 33), (1, 1712))),
    (7, ((0, 110), (1, 1635))),
    (8, ((0, 109), (1, 1636))),
    (9, ((0, 19), (1, 1726))),
    (10, ((0, 473), (1, 1272))),
    (11, ((1, 1745),)),
    (12, ((1, 1745),)),
    (13, ((1, 1745),)),
    (14, ((0, 100), (1, 1645))),
    (15, ((0, 356), (1, 1383), (3, 6))),
    (16, ((0, 34), (1, 1711))),
    (17, ((0, 544), (1, 1201))),
    (18, ((0, 492), (1, 1253))),
    (19, ((0, 498), (1, 1247))),
    (20, ((0, 32), (1, 1713))),
    (21, ((0, 94), (1, 1651))),
    (22, ((0, 32), (1, 1713))),
    (23, ((0, 32), (1, 1713))),
    (24, ((0, 32), (1, 1713))),
    (25, ((0, 95), (1, 1650))),
)
AVATAR_EQUIP_C15_TRIPLE_ITEM_IDS = (51178, 59617, 61326, 61366, 61370, 61444)
AVATAR_EQUIP_C05_ZERO_ITEM_ID = 65173
AVATAR_EQUIP_VALUE1_GENDER_TOKENS = {
    "0": {"male": 45, "female": 0, "both": 0, "neither": 2},
    "1": {"male": 0, "female": 45, "both": 0, "neither": 2},
    "2": {"male": 8, "female": 6, "both": 0, "neither": 1637},
}
AVATAR_EQUIP_ANCHORS = {
    51107: (51107, 2, 17, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1),
    51178: (51178, 2, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 3, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1),
    51184: (51184, 0, 6, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1),
    51185: (51185, 1, 6, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1),
    52258: (52258, 2, 8, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1),
    61246: (61246, 2, 6, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1),
    63344: (63344, 2, 3, 1, 1, 1, 1, 0, 0, 1, 1, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1),
    65334: (65334, 2, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 0, 1, 0, 1, 1, 1, 1, 1, 1, 1, 1),
}
AVATAR_EQUIP_HIST_TEXT = dict(
    (column, "/".join("%d:%d" % (value, count) for value, count in histogram))
    for column, histogram in AVATAR_EQUIP_COLUMN_HISTOGRAMS)
AVATAR_EQUIP_COLUMN_NOTES = {
    1: "a candidate 0/1/2 selector (see candidate_columns); the semantics are NOT interpreted",
    2: "a candidate slot/category code with 16 distinct values (see candidate_columns); NOT "
       "interpreted",
    11: "constant 1 on all 1745 rows",
    12: "constant 1 on all 1745 rows",
    13: "constant 1 on all 1745 rows",
    15: "also the value 3 on exactly six rows (ItemId 51178, 59617, 61326, 61366, 61370, 61444)",
}
AVATAR_EQUIP_FIELDS = (
    ("ItemId", "column 0 (also the row name)", "measured",
     "bare unsigned decimal integer 51107..65334, 1745 distinct strictly ascending values; "
     "1745/1745 present in ItemList.bin; the row name is the decimal ItemId"),
) + tuple(
    ("Value%d" % column, "column %d" % column, "measured",
     "literal bare unsigned decimal integer, histogram %s; meaning NOT interpreted%s"
     % (AVATAR_EQUIP_HIST_TEXT[column],
        ("; " + AVATAR_EQUIP_COLUMN_NOTES[column]) if column in AVATAR_EQUIP_COLUMN_NOTES
        else ""))
    for column in range(1, AVATAR_EQUIP_SOURCE_COLUMNS))
AVATAR_EQUIP_CANDIDATE_NOTES = (
    ("Value1", "column 1 histogram 0:47/1:47/2:1651; rows with Value1=0 carry 男 in the "
               "ItemList DisplayName on 45/47 rows (the other 2 are NOT_TRANSLATED) and rows "
               "with Value1=1 carry 女 on 45/47 rows (2 NOT_TRANSLATED); 1637/1651 Value1=2 "
               "rows have no gender token - a candidate gender selector; NOT interpreted"),
    ("Value2", "column 2 has 16 distinct values 0..22 (0:360/1:155/2:1/3:109/4:33/6:473/7:19/"
               "8:118/9:25/10:259/17..21:32 each/22:33) - a candidate equipment slot/category "
               "code; NOT interpreted"),
    ("Value11,Value12,Value13", "columns 11/12/13 are constant 1 on all 1745 rows"),
    ("Value15", "column 15 is 0:356/1:1383/3:6; the value 3 appears only on ItemId 51178, "
                "59617, 61326, 61366, 61370, 61444"),
    ("ItemList columns", "no column of AvatarEquip.bin reproduces an ItemList.bin field over "
                         "all 1745 rows (best measured match: column 2 vs ItemList column 30 on "
                         "359/1745) - no relation claimed"),
)
AVATAR_EQUIP_NOT_INTERPRETED = (
    "the runtime meaning of Value1..Value25 (columns 1..25) is not stated in the source; only "
    "the literal values and their measured histograms are recorded",
    "all 26 columns are exposed in the CSV as literal integers; the meaning of the 0/1/3 "
    "values of Value15 and the constant 1 of Value11..Value13 remains uninterpreted",
    "no decompiled source or client binary reference to AvatarEquip was found (text scan of "
    "client + .scratch/lunaref_utf8: 5139 files / 628370016 B, 0 hits for AvatarEquip / "
    "AvatarEquip.bin / DT_AvatarEquip), so no consumer is wired to this table",
)


# tacticstartinfo.bin from the fixed CN2025 client (LXJ-639). The file is CMHFile version base
# 20040308 decoded with the simple transform, strict CP949, 17 lines x 20 tab tokens, CRLF x 16
# with no trailing newline. Must match FLXJTacticStartInfoRow in
# Source/LingXuJie/LXJTacticStartInfoTable.h (PosX1..PosY6 are source columns 8..19 in order).
TACTIC_START_INFO_SOURCE = "Resource/tacticstartinfo.bin"
TACTIC_START_INFO_ROWS = 17
TACTIC_START_INFO_SOURCE_LINES = 17
TACTIC_START_INFO_SOURCE_COLUMNS = 20
TACTIC_START_INFO_ENCODING = "cp949"
TACTIC_START_INFO_VERSION_BASE = 20040308
TACTIC_START_INFO_MODE = "simple"
TACTIC_START_INFO_TABLE_NAME = "DT_TacticStartInfo"
TACTIC_START_INFO_TABLE_PATH = "%s/%s" % (TABLE_DIR, TACTIC_START_INFO_TABLE_NAME)
TACTIC_START_INFO_CSV = os.path.join(DATA_DIR, "TacticStartInfo.csv")
TACTIC_START_INFO_SCHEMA_PATH = os.path.join(DATA_DIR, "tactic_start_info_schema.json")
TACTIC_START_INFO_CSV_COLUMNS = ("Name", "TacticId", "DisplayName", "MemberCount", "Value3",
                                 "Value4", "Value5", "StartEffect", "TacticIdCopy") + tuple(
    "Pos%s%d" % (axis, index) for index in range(1, 7) for axis in ("X", "Y"))
TACTIC_START_INFO_ID_MIN = 2000
TACTIC_START_INFO_ID_MAX = 2016
TACTIC_START_INFO_MEMBER_COUNT_COUNTS = ((3, 7), (4, 2), (5, 2), (6, 3), (7, 3))
TACTIC_START_INFO_VALUE3_CONSTANT = 8000
TACTIC_START_INFO_VALUE4_COUNTS = ((0, 4), (22, 1), (30, 1), (40, 1), (51, 1), (64, 1),
                                   (93, 1), (111, 1), (129, 1), (149, 1), (171, 1), (245, 1),
                                   (272, 1), (295, 1))
TACTIC_START_INFO_VALUE4_SPACE_IDS = (2000, 2001, 2002, 2003, 2004, 2005, 2006, 2007, 2008,
                                      2009, 2010, 2011, 2012, 2014, 2015, 2016)
TACTIC_START_INFO_VALUE4_NOSPACE_IDS = (2013,)
TACTIC_START_INFO_VALUE5_COUNTS = ((10, 13), (100, 1), (200, 3))
TACTIC_START_INFO_START_EFFECTS = tuple("jin%02d_start.beff" % index for index in range(1, 18))
TACTIC_START_INFO_BEFF_DIR = "Resource/EffectScript"
TACTIC_START_INFO_BEFF_DISK_NAMES = (
    "Jin01_Start.beff", "Jin02_Start.beff", "Jin03_Start.beff", "Jin04_Start.beff",
    "Jin05_Start.beff", "Jin06_Start.beff", "Jin07_Start.beff", "Jin08_Start.beff",
    "Jin09_Start.beff", "Jin10_Start.beff", "Jin11_Start.beff", "Jin12_Start.beff",
    "Jin13_Start.beff", "Jin14_Start.beff", "Jin15_Start.beff", "Jin16_Start.beff",
    "Jin17_Start.beff")
TACTIC_START_INFO_BEFF_SIZES = (1182, 1166, 1166, 1198, 1518, 1502, 1166, 1854, 1838,
                                2190, 2206, 2206, 1166, 1166, 2542, 2542, 2542)
TACTIC_START_INFO_ANCHORS = {
    2000: (2000, "삼진법", 3, 8000, 0, 100, "jin01_start.beff", 2000,
           200, 200, -200, 200, 0, 0, 0, 0, 0, 0, 0, 0),
    2004: (2004, "태극진", 4, 8000, 51, 10, "jin05_start.beff", 2004,
           -150, -450, -300, 0, -150, 450, 0, 0, 0, 0, 0, 0),
    2009: (2009, "어망진", 6, 8000, 129, 10, "jin10_start.beff", 2009,
           400, 0, 600, 300, 400, 600, 0, 600, -200, 300, 0, 0),
    2013: (2013, "한매검진", 3, 8000, 0, 200, "jin14_start.beff", 2013,
           200, 0, -200, 0, 0, 0, 0, 0, 0, 0, 0, 0),
    2014: (2014, "천강북두진", 7, 8000, 245, 10, "jin15_start.beff", 2014,
           200, 0, 400, -200, 400, -400, -300, 0, -600, 200, -500, 400),
    2016: (2016, "진무칠절진", 7, 8000, 295, 10, "jin17_start.beff", 2016,
           200, 0, -200, 0, 100, 200, 300, 200, -100, 200, -300, 200),
}
TACTIC_START_INFO_FIELDS = (
    ("TacticId", "column 0 (also the row name)", "measured",
     "bare unsigned decimal integer 2000..2016, 17 distinct contiguous ascending values; the row "
     "name is the decimal TacticId"),
    ("DisplayName", "column 1", "measured",
     "Korean name in CP949, 17 distinct values (one per row); no consumer found"),
    ("MemberCount", "column 2", "measured",
     "integer 3..7, histogram 3:7/4:2/5:2/6:3/7:3; equals the number of non-zero pairs among "
     "columns 8..19 plus one on all 17 rows; the meaning is NOT interpreted"),
    ("Value3", "column 3", "measured", "constant 8000 on all 17 rows"),
    ("Value4", "column 4", "measured",
     "non-negative integer, histogram 0:4/22:1/30:1/40:1/51:1/64:1/93:1/111:1/129:1/149:1/"
     "171:1/245:1/272:1/295:1; the raw source token carries a trailing space on 16 rows and no "
     "space on row 2013; the token is parsed as the integer and the raw shape is recorded in "
     "the source format"),
    ("Value5", "column 5", "measured",
     "integer, histogram 10:13/100:1/200:3 (100 on 2000; 200 on 2006, 2012, 2013); meaning NOT "
     "interpreted"),
    ("StartEffect", "column 6", "measured",
     "lowercase jinNN_start.beff (NN = 01..17 in row order); all 17 names exist in "
     "client/Resource/EffectScript as JinNN_Start.beff case-insensitively (exact case 0/17)"),
    ("TacticIdCopy", "column 7", "measured", "equals column 0 on all 17 rows"),
) + tuple(
    ("Pos%s%d" % (axis, index), "column %d" % (8 + (index - 1) * 2 + (0 if axis == "X" else 1)),
     "measured",
     "signed integer of the %s of pair %d (columns 8..19 are six signed integer pairs); on all "
     "17 rows the number of non-zero pairs equals MemberCount - 1 (trailing unused pairs are "
     "(0,0)); the pair semantics are NOT interpreted"
     % ("x" if axis == "X" else "y", index))
    for index in range(1, 7) for axis in ("X", "Y"))
TACTIC_START_INFO_CANDIDATE_NOTES = (
    ("MemberCount", "column 2 histogram 3:7/4:2/5:2/6:3/7:3; equals the number of non-zero pairs "
                    "in columns 8..19 plus one on 17/17 rows - a candidate member/slot count; "
                    "NOT interpreted"),
    ("StartEffect", "column 6 is jinNN_start.beff in row order (01..17); all 17 files exist "
                    "under client/Resource/EffectScript as JinNN_Start.beff (case-insensitive "
                    "17/17, exact case 0/17) - a candidate start effect file name; NOT "
                    "interpreted"),
    ("Pos pairs", "columns 8..19 are six signed integer pairs; the number of non-zero pairs "
                  "equals MemberCount - 1 on 17/17 rows; coordinate-like values -600..600 but "
                  "the pair meaning is NOT interpreted"),
    ("Value4/Value5", "columns 4 and 5 have 14 / 3 distinct values; no measured relation to "
                      "other tables; NOT interpreted"),
)
TACTIC_START_INFO_NOT_INTERPRETED = (
    "the runtime meaning of Value3/Value4/Value5, MemberCount and the six integer pairs "
    "(PosX1..PosY6) is not stated in the source; only the literal values and the measured "
    "relations are recorded",
    "the raw column 4 token has a trailing space on 16 of 17 rows (all but 2013); Value4 "
    "exposes the parsed integer and the raw token shape is recorded in the source format",
    "all 17 start effect names (jinNN_start.beff) resolve case-insensitively to "
    "client/Resource/EffectScript/JinNN_Start.beff (17/17; exact case 0/17) but no client "
    "source reference to tacticstartinfo or these files was found (text scan of client + "
    ".scratch/lunaref_utf8: 5139 files / 628370016 B, 0 hits), so no consumer is wired",
)

TITAN_LIST_SOURCE = "Resource/TitanList.bin"
TITAN_LIST_ROWS = 20
TITAN_LIST_SOURCE_LINES = 21
TITAN_LIST_SOURCE_COLUMNS = 97
TITAN_LIST_ENCODING = "cp949"
TITAN_LIST_VERSION_BASE = 20040308
TITAN_LIST_MODE = "simple"
TITAN_LIST_TABLE_NAME = "DT_TitanList"
TITAN_LIST_TABLE_PATH = "%s/%s" % (TABLE_DIR, TITAN_LIST_TABLE_NAME)
TITAN_LIST_CSV = os.path.join(DATA_DIR, "TitanList.csv")
TITAN_LIST_SCHEMA_PATH = os.path.join(DATA_DIR, "titan_list_schema.json")
# Must match FLXJTitanListRow in Source/LingXuJie/LXJTitanListTable.h.
TITAN_LIST_CSV_COLUMNS = ("Name", "EntryId", "DisplayName", "ChxName", "ModName") + tuple(
    "Value%d" % index for index in range(1, 91))
TITAN_LIST_HEADER = "20"
TITAN_LIST_ENTRY_ID_MIN = 1
TITAN_LIST_ENTRY_ID_MAX = 20
TITAN_LIST_CHX_NAME = "titan_b.chx"
TITAN_LIST_MOD_NAME = "t_bone_h01_lod2.mod"
TITAN_LIST_CHX_SIZE = 30370
TITAN_LIST_MOD_SIZE = 3148
TITAN_LIST_STUDY_DIR = ("extracted", "Titan")
TITAN_LIST_BLOCK_WIDTH = 30
TITAN_LIST_BLOCK_COUNT = 3
TITAN_LIST_BLOCK1_ALL_ZERO_IDS = (4, 8, 12, 16, 20)
TITAN_LIST_XREF_FILES = 5139
TITAN_LIST_XREF_BYTES = 628370016
TITAN_LIST_ANCHORS = {
    1: (1, '브론즈', 'titan_b.chx', 't_bone_h01_lod2.mod', 150, 100, 100, 100, 1, 300, 0, 0, 0, 0, 100, 50, 0,
         0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 180000, 2820000, 10000, 150, 100, 100, 100, 1, 300, 0, 0,
         0, 0, 200, 60, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 200000, 2790000, 10000, 150, 100, 100,
         100, 1, 300, 0, 0, 0, 0, 300, 80, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 220000, 2760000,
         10000),
    2: (2, '실버', 'titan_b.chx', 't_bone_h01_lod2.mod', 160, 100, 100, 100, 1, 300, 5, 5, 5, 5, 250, 120, 0,
         0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 210000, 3000000, 9000, 160, 100, 100, 100, 1, 300, 6, 6,
         6, 6, 360, 150, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 235000, 2970000, 9000, 160, 100, 100,
         100, 1, 300, 7, 7, 7, 7, 470, 180, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 260000, 2880000,
         9000),
    4: (4, '크리스탈', 'titan_b.chx', 't_bone_h01_lod2.mod', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
         0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 180, 100, 100, 100, 1, 300, 16, 16, 16, 16, 750, 400, 0, 0,
         0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 320000, 3280000, 7000, 180, 100, 100, 100, 1, 300, 18, 18,
         18, 18, 950, 500, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 350000, 3240000, 7000),
    13: (13, '레드', 'titan_b.chx', 't_bone_h01_lod2.mod', 220, 140, 140, 140, 1, 310, 0, 7, 0, 0, 250, 150,
         0, 0, 0, 70, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 195000, 3000000, 9000, 220, 140, 140, 140, 1, 310, 0,
         8, 0, 0, 350, 200, 0, 0, 0, 80, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 230000, 2980000, 8000, 220, 140,
         140, 140, 1, 310, 0, 9, 0, 0, 700, 320, 0, 0, 0, 90, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 265000,
         2960000, 7000),
    20: (20, '가이아', 'titan_b.chx', 't_bone_h01_lod2.mod', 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
         0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 190, 100, 100, 100, 1, 300, 0, 0, 32, 0, 2000, 400, 800, 0,
         0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 360000, 3360000, 8000, 190, 100, 100, 100, 1, 300, 0, 0, 35,
         0, 2500, 470, 1000, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 400000, 3300000, 7000),
}
TITAN_LIST_FIELDS = (
    ("EntryId", "column 0 (also the row name)", "measured",
     "bare unsigned decimal integer 1..20, 20 distinct contiguous ascending values; the row name "
     "is the decimal EntryId"),
    ("DisplayName", "column 1", "measured",
     "Korean name in CP949, 20 distinct values of 2..6 characters; no consumer found"),
    ("ChxName", "column 2", "measured",
     "constant titan_b.chx on all 20 rows; the file exists under study extracted/Titan as "
     "titan_b.chx (30370 bytes, exact case)"),
    ("ModName", "column 3", "measured",
     "constant t_bone_h01_lod2.mod on all 20 rows; the file exists under study extracted/Titan as "
     "t_bone_h01_lod2.mod (3148 bytes, exact case)"),
) + tuple(
    ("Value%d" % index,
     "column %d" % (5 + ((index - 1) // TITAN_LIST_BLOCK_WIDTH) * 31
                    + (index - 1) % TITAN_LIST_BLOCK_WIDTH), "measured",
     "literal integer in block %d of 3 consecutive 30-column integer blocks (source columns "
     "5..34, 36..65, 67..96, separated by '#' at columns 4, 35, 66); block 1 is all zero on "
     "EntryId 4, 8, 12, 16, 20; semantics NOT interpreted"
     % ((index - 1) // TITAN_LIST_BLOCK_WIDTH + 1))
    for index in range(1, 91))
TITAN_LIST_CANDIDATE_NOTES = (
    ("DisplayName", "column 1 is a Korean hangul-only name (2..6 characters, 20 distinct) - a "
                    "candidate display name; NOT interpreted"),
    ("ChxName / ModName", "columns 2 and 3 are a single .chx and a single .mod name on all 20 "
                          "rows, both present in study extracted/Titan (exact case) - candidate "
                          "model files; no client reference found, NOT interpreted"),
    ("Value1..Value30", "block 1: 30 literal integers (10..14 distinct values in the leading "
                        "columns); all zero on EntryId 4, 8, 12, 16, 20; the same 30-column "
                        "shape repeats in Value31..Value60 and Value61..Value90 - candidate "
                        "per-rank tables; NOT interpreted"),
    ("Value31..Value60 / Value61..Value90", "blocks 2 and 3 repeat the 30-column shape; block 3 "
                                            "equals block 2 on positions 0..5 for all 20 rows "
                                            "(471/600 equal cells); block 1 <= block 2 on 20/20 "
                                            "rows for positions 0..27 (5/20 at 28, 17/20 at 29) "
                                            "and block 2 <= block 3 on 20/20 for positions 0..27 "
                                            "(0/20 at 28, 5/20 at 29); NOT interpreted"),
)
TITAN_LIST_NOT_INTERPRETED = (
    "the runtime meaning of Value1..Value90 (3 blocks of 30 literal integers) is not stated in "
    "the source; only the literal values and the measured relations are recorded",
    "columns 2 and 3 name titan_b.chx and t_bone_h01_lod2.mod (present in study "
    "extracted/Titan, exact case 2/2) but no client source reference to TitanList or these file "
    "names was found (text scan of client + .scratch/lunaref_utf8: 5139 files / 628370016 B, 0 "
    "hits), so no consumer is wired",
    "the header line '20' equals the data row count and is recorded in the source format, not "
    "exposed as a row",
)
AUTO_HUNTING_SOURCE = "Resource/AutoHuntingInfo.bin"
AUTO_HUNTING_ROWS = 18
AUTO_HUNTING_SOURCE_LINES = 23
AUTO_HUNTING_SOURCE_COLUMNS = 5
AUTO_HUNTING_ENCODING = "cp949"
AUTO_HUNTING_VERSION_BASE = 20230131
AUTO_HUNTING_MODE = "aes-256-ecb-zero-key"
AUTO_HUNTING_TABLE_NAME = "DT_AutoHuntingInfo"
AUTO_HUNTING_TABLE_PATH = "%s/%s" % (TABLE_DIR, AUTO_HUNTING_TABLE_NAME)
AUTO_HUNTING_CSV = os.path.join(DATA_DIR, "AutoHuntingInfo.csv")
AUTO_HUNTING_SCHEMA_PATH = os.path.join(DATA_DIR, "auto_hunting_info_schema.json")
AUTO_HUNTING_CSV_COLUMNS = ("Name", "Kind", "SkillIdx", "JinSkillIdx", "SelfTarget",
                             "DisplayName")
AUTO_HUNTING_KINDS = ("HEALING_SKILL", "BUFF_SKILL")
AUTO_HUNTING_KIND_COUNTS = (("HEALING_SKILL", 1), ("BUFF_SKILL", 17))
AUTO_HUNTING_PLAIN_HEADER_LINES = (1, 3)
AUTO_HUNTING_COMMENTED_OUT_LINES = (5, 20, 21)
AUTO_HUNTING_PLAIN_HEADERS = (
    ("//", "스킬 IDX", "진 무공 스킬 IDX", "이름(참고용)", ""),
    ("//", "스킬 IDX", "진 무공 스킬 IDX", "자기 자신", "이름(참고용)"),
)
AUTO_HUNTING_COMMENTED_OUT_ROWS = (
    (5, 1113, 1114, 1, "오행호체 "),
    (20, 1200, 0, 0, "방환역공"),
    (21, 1201, 0, 0, "오행환수격"),
)
AUTO_HUNTING_COMMENTED_OUT_NOTE = "--혈풍에 없는 스킬"
AUTO_HUNTING_SKILL_IDX_IN_SKILL_LIST = 18
AUTO_HUNTING_SKILL_IDX_DISTINCT = 17
AUTO_HUNTING_SKILL_IDX_DUPLICATES = (900,)
AUTO_HUNTING_JIN_NONZERO = 10
AUTO_HUNTING_JIN_NONZERO_IN_SKILL_LIST = 10
AUTO_HUNTING_JIN_ZERO_BUFF_SKILL_IDS = (118, 218, 318, 418, 518, 618, 1202, 1203)
AUTO_HUNTING_SELFTARGET_COUNTS = ((0, 5), (1, 12))
AUTO_HUNTING_SELFTARGET_ABSENT = -1
AUTO_HUNTING_DISPLAY_NAME_DISTINCT = 17
AUTO_HUNTING_DISPLAY_NAME_LENGTHS = ((3, 4), (4, 7), (5, 4), (6, 3))
AUTO_HUNTING_DISPLAY_NAME_EQUALS_SKILL_NAME = 0
AUTO_HUNTING_XREF_TERMS = ("AutoHuntingInfo", "HEALING_SKILL", "BUFF_SKILL", "autoHunting")
AUTO_HUNTING_XREF_FILES = 5147
AUTO_HUNTING_XREF_BYTES = 2525423033
AUTO_HUNTING_XREF_HITS = 0
AUTO_HUNTING_ANCHORS = {
    "HEALING_SKILL_900": ("HEALING_SKILL", 900, 910, -1, "태청진기"),
    "BUFF_SKILL_900": ("BUFF_SKILL", 900, 910, 0, "태청진기"),
    "BUFF_SKILL_1100": ("BUFF_SKILL", 1100, 1110, 1, "철포삼"),
    "BUFF_SKILL_1203": ("BUFF_SKILL", 1203, 0, 0, "취심파"),
}
AUTO_HUNTING_FIELDS = (
    ("Kind", "column 0 directive without its leading '#' (source tokens #HEALING_SKILL / "
             "#BUFF_SKILL)", "measured",
     "1 HEALING_SKILL line and 17 BUFF_SKILL lines; the directive is written to the CSV without "
     "the leading '#'"),
    ("SkillIdx", "column 1", "measured",
     "18 bare unsigned decimal integers, 17 distinct (900 appears on both HEALING_SKILL and "
     "BUFF_SKILL); 18/18 are present in SkillList.bin"),
    ("JinSkillIdx", "column 2", "measured",
     "18 bare unsigned decimal integers; 10 rows carry a non-zero value and 10/10 non-zero values "
     "are present in SkillList.bin; 0 on the other 8 BUFF_SKILL rows"),
    ("SelfTarget", "column 3 on #BUFF_SKILL rows", "measured",
     "0 or 1 (0 on 5 BUFF_SKILL rows, 1 on 12 BUFF_SKILL rows); the single #HEALING_SKILL line "
     "has only 4 non-empty tokens and no SelfTarget cell, stored as -1 (absent)"),
    ("DisplayName", "column 4 on #BUFF_SKILL rows, column 3 on the #HEALING_SKILL row",
     "measured",
     "Korean label in CP949, 3..6 hangul characters, 17 distinct among 18 rows (태청진기 appears "
     "on HEALING_SKILL_900 and BUFF_SKILL_900); differs from the SkillList name on all 18 rows"),
)
AUTO_HUNTING_CANDIDATE_NOTES = (
    ("SkillIdx", "column 1 of every active row is a skill id present in SkillList.bin (18/18) - "
                 "candidate skill reference; the commented-out rows reference 1113 (absent from "
                 "SkillList) and 1200/1201 (present); the consumer is NOT interpreted"),
    ("JinSkillIdx", "column 2 is either 0 or a skill id present in SkillList.bin (10/10 non-zero "
                    "hits) - candidate second skill reference; NOT interpreted"),
    ("SelfTarget", "column 3 of #BUFF_SKILL rows is 0 or 1 only - candidate self-target flag; "
                   "NOT interpreted"),
    ("DisplayName", "the Korean label is marked 이름(참고용) ('name, for reference') in the plain "
                    "header comment and differs from the SkillList name on all 18 rows - NOT "
                    "interpreted"),
)
AUTO_HUNTING_NOT_INTERPRETED = (
    "the runtime meaning of Kind, SkillIdx, JinSkillIdx and SelfTarget is not stated in the "
    "source; only the literal tokens and the measured cross-references to SkillList.bin are "
    "recorded",
    "the plain header lines read 이름(참고용) (name, for reference) and 자기 자신 (self); the "
    "mapping of the SelfTarget flag to any runtime behaviour is not proven",
    "3 commented-out rows (lines 5, 20, 21; a '//#BUFF_SKILL' prefix, 7 tab tokens each) are "
    "recorded in cross_reference only and are NOT emitted as table rows",
    "text scan of client + .scratch/lunaref_utf8 (5147 files, 2525423033 B, contents <= 8 MiB) "
    "for AutoHuntingInfo / HEALING_SKILL / BUFF_SKILL / autoHunting returned 0 hits; no consumer "
    "is wired",
)

TOWER_OF_HONOR_SOURCE = "Resource/TowerOfHonorInfo.bin"
TOWER_OF_HONOR_ROWS = 120
TOWER_OF_HONOR_SOURCE_LINES = 135
TOWER_OF_HONOR_SOURCE_COLUMNS = 42
TOWER_OF_HONOR_ENCODING = "cp949"
TOWER_OF_HONOR_VERSION_BASE = 20230131
TOWER_OF_HONOR_MODE = "aes-256-ecb-zero-key"
TOWER_OF_HONOR_TABLE_NAME = "DT_TowerOfHonorInfo"
TOWER_OF_HONOR_TABLE_PATH = "%s/%s" % (TABLE_DIR, TOWER_OF_HONOR_TABLE_NAME)
TOWER_OF_HONOR_CSV = os.path.join(DATA_DIR, "TowerOfHonorInfo.csv")
TOWER_OF_HONOR_SCHEMA_PATH = os.path.join(DATA_DIR, "tower_of_honor_info_schema.json")
TOWER_OF_HONOR_ABSENT = -1
TOWER_OF_HONOR_FLOOR_SLOTS = 20
TOWER_OF_HONOR_RANK_SLOTS = 20
TOWER_OF_HONOR_SECTIONS = ("FLOOR_MAX", "PLAYER_MAX_PER_FLOOR", "TIMES", "START_TIME",
                           "GROUP", "REVIVAL_POINT", "RESULT_REWARD", "RANKING_REWARD")
TOWER_OF_HONOR_SECTION_COUNTS = (("FLOOR_MAX", 1), ("PLAYER_MAX_PER_FLOOR", 1), ("TIMES", 1),
                                 ("START_TIME", 6), ("GROUP", 3), ("REVIVAL_POINT", 8),
                                 ("RESULT_REWARD", 50), ("RANKING_REWARD", 50))
TOWER_OF_HONOR_SINGLE_SECTIONS = ("FLOOR_MAX", "PLAYER_MAX_PER_FLOOR", "TIMES")
TOWER_OF_HONOR_CSV_COLUMNS = (
    ("Name", "Section", "FloorMax", "PlayerMaxPerFloor",
     "PrepMinutes", "BattleMinutes", "ResultMinutes", "EarlyEndMinutes",
     "StartDay", "StartHour", "StartMinute",
     "GroupNo", "MapNo", "EntryMapMoveNo")
    + tuple("Floor%d" % index for index in range(1, TOWER_OF_HONOR_FLOOR_SLOTS + 1))
    + ("RevivalX", "RevivalZ", "Floor",
       "KeyRewardItemId", "KeyRewardItemCount",
       "KillRewardItemId", "KillRewardItemCount",
       "JoinRewardItemId", "JoinRewardItemCount")
    + tuple(part for index in range(1, TOWER_OF_HONOR_RANK_SLOTS + 1)
            for part in ("Rank%dItemId" % index, "Rank%dCount" % index)))
TOWER_OF_HONOR_COLUMN_INDEX = dict(
    (name, index) for index, name in enumerate(TOWER_OF_HONOR_CSV_COLUMNS))
TOWER_OF_HONOR_FLOOR_MAX = 50
TOWER_OF_HONOR_PLAYER_MAX_PER_FLOOR = 50
TOWER_OF_HONOR_TIMES = (5, 20, 5, 2)
TOWER_OF_HONOR_START_TIMES = ((1, 21, 35), (2, 21, 35), (3, 21, 35),
                              (4, 21, 35), (5, 21, 35), (6, 21, 35))
TOWER_OF_HONOR_GROUP_FLOORS = (
    (1, 240, 1310, tuple(range(1, 50, 3)) + (0, 0, 0)),
    (2, 241, 1311, tuple(range(2, 51, 3)) + (0, 0, 0)),
    (3, 242, 1312, tuple(range(3, 49, 3)) + (0, 0, 0, 0)),
)
TOWER_OF_HONOR_REVIVAL_POINTS = ((12300, 18300), (12300, 8900), (16100, 13350),
                                 (8650, 13350), (15300, 15550), (15550, 11450),
                                 (10150, 11200), (9150, 15500))
TOWER_OF_HONOR_RESULT_REWARD = (61868, 1, 61868, 1, 61868, 1)
TOWER_OF_HONOR_RANKING_COMMON = ((59241, 10), (59241, 8), (59241, 5), (59241, 4),
                                 (59241, 3), (59241, 2), (59241, 1))
TOWER_OF_HONOR_RANKING_ZERO = ((0, 0),) * 10
TOWER_OF_HONOR_RANKING_GROUPS = (
    (1, 9, ((59235, 3), (59235, 2), (59235, 1)) + TOWER_OF_HONOR_RANKING_COMMON
     + TOWER_OF_HONOR_RANKING_ZERO),
    (10, 19, ((59235, 5), (59235, 3), (59235, 1)) + TOWER_OF_HONOR_RANKING_COMMON
     + TOWER_OF_HONOR_RANKING_ZERO),
    (20, 39, ((59233, 5), (59233, 3), (59233, 1)) + TOWER_OF_HONOR_RANKING_COMMON
     + TOWER_OF_HONOR_RANKING_ZERO),
    (40, 50, ((59234, 5), (59234, 3), (59234, 1)) + TOWER_OF_HONOR_RANKING_COMMON
     + TOWER_OF_HONOR_RANKING_ZERO),
)
TOWER_OF_HONOR_REWARD_ITEM_IDS = (59233, 59234, 59235, 59241, 61868)
TOWER_OF_HONOR_XREF_FILES = 5139
TOWER_OF_HONOR_XREF_BYTES = 628370016
TOWER_OF_HONOR_XREF_HITS = 0
TOWER_OF_HONOR_PRELOAD_ABSENT_MAPS = (240, 241, 242)
TOWER_OF_HONOR_COMMENT_LINES = (0, 3, 6, 9, 17, 22, 32, 84)
TOWER_OF_HONOR_COMMENT_ROWS = (
    (0, ("//", "층(최대)")),
    (3, ("//", "한층에 최대 인원")),
    (6, ("//", "준비 시간(분)", "전투 시간(분)", "결과 시간(분)",
         "조기 종료 시간(분, 0일 경우 작동 안함)")),
    (9, ("//시작 시간", "요일", "시", "분")),
    (17, ("//", "그룹번호(무조건 1부터 순서대로)", "맵번호", "입장 맵 이동 번호")
         + ("층",) * TOWER_OF_HONOR_FLOOR_SLOTS),
    (22, ("//부활지점", "X", "Z")),
    (32, ("//결과 보상(인덱스 0이거나 수가 0이면 지급 안함)", "층", "열쇠 보유 시", "아이템 수",
          "킬 수 있을 시", "아이템 수", "참가", "아이템 수")),
    (84, ("//순위 보상(인덱스 0이거나 수가 0이면 지급 안함)", "층")
         + tuple(part for rank in range(1, TOWER_OF_HONOR_RANK_SLOTS + 1)
                 for part in ("%d등%s인덱스" % (rank, "  " if rank == 15 else " "),
                              "%d등 수" % rank))),
)
TOWER_OF_HONOR_BLANK_LINES = (2, 5, 8, 16, 21, 31, 83)


def _tower_of_honor_row(name, section, values):
    row = [TOWER_OF_HONOR_ABSENT] * len(TOWER_OF_HONOR_CSV_COLUMNS)
    row[0] = name
    row[1] = section
    for column, value in values.items():
        row[TOWER_OF_HONOR_COLUMN_INDEX[column]] = value
    return tuple(row)


TOWER_OF_HONOR_ANCHORS = {
    "FLOOR_MAX": _tower_of_honor_row("FLOOR_MAX", "FLOOR_MAX", {"FloorMax": 50}),
    "TIMES": _tower_of_honor_row("TIMES", "TIMES", {"PrepMinutes": 5, "BattleMinutes": 20,
                                                     "ResultMinutes": 5, "EarlyEndMinutes": 2}),
    "GROUP_2": _tower_of_honor_row(
        "GROUP_2", "GROUP",
        dict([("GroupNo", 2), ("MapNo", 241), ("EntryMapMoveNo", 1311)]
             + [("Floor%d" % (index + 1), value)
                for index, value in enumerate(TOWER_OF_HONOR_GROUP_FLOORS[1][3])])),
    "RANKING_REWARD_50": _tower_of_honor_row(
        "RANKING_REWARD_50", "RANKING_REWARD",
        dict([("Floor", 50)]
             + [(part, value)
                for index, pair in enumerate(TOWER_OF_HONOR_RANKING_GROUPS[3][2], 1)
                for part, value in (("Rank%dItemId" % index, pair[0]),
                                    ("Rank%dCount" % index, pair[1]))])),
}
TOWER_OF_HONOR_FIELDS = (
    ("Name", "CSV key (not a source column)", "derived",
     "single-line sections use the section name (FLOOR_MAX, PLAYER_MAX_PER_FLOOR, TIMES); "
     "multi-line sections use SECTION + '_' + 1-based ordinal (START_TIME_1..6, GROUP_1..3, "
     "REVIVAL_POINT_1..8, RESULT_REWARD_1..50, RANKING_REWARD_1..50); 120 distinct names"),
    ("Section", "source directive token without the leading '*'", "measured",
     "8 sections with 1/1/1/6/3/8/50/50 rows = 120 rows in source order"),
    ("FloorMax", "*FLOOR_MAX token 1", "measured",
     "50 on the single FLOOR_MAX line; source comment 층(최대)"),
    ("PlayerMaxPerFloor", "*PLAYER_MAX_PER_FLOOR token 1", "measured",
     "50 on the single PLAYER_MAX_PER_FLOOR line; source comment 한층에 최대 인원"),
    ("PrepMinutes", "*TIMES token 1", "measured",
     "5; source comment 준비 시간(분) (minutes)"),
    ("BattleMinutes", "*TIMES token 2", "measured",
     "20; source comment 전투 시간(분) (minutes)"),
    ("ResultMinutes", "*TIMES token 3", "measured",
     "5; source comment 결과 시간(분) (minutes)"),
    ("EarlyEndMinutes", "*TIMES token 4", "measured",
     "2; source comment 조기 종료 시간(분, 0일 경우 작동 안함) (minutes; 0 = disabled)"),
    ("StartDay", "*START_TIME token 1", "measured",
     "1..6 on the six lines; source comment 요일"),
    ("StartHour", "*START_TIME token 2", "measured",
     "21 on all six lines; source comment 시"),
    ("StartMinute", "*START_TIME token 3", "measured",
     "35 on all six lines; source comment 분"),
    ("GroupNo", "*GROUP token 1", "measured",
     "1..3; source comment 그룹번호(무조건 1부터 순서대로)"),
    ("MapNo", "*GROUP token 2", "measured",
     "240..242; source comment 맵번호"),
    ("EntryMapMoveNo", "*GROUP token 3", "measured",
     "1310..1312; source comment 입장 맵 이동 번호"),
) + tuple(
    ("Floor%d" % index, "*GROUP token %d (slot %d of 20)" % (3 + index, index), "measured",
     "floor slot %d of 20; source columns 4..23 all commented 층; literal 0 = unused tail slot; "
     "slots are 1..49 step 3 (group 1), 2..50 step 3 (group 2), 3..48 step 3 (group 3)"
     % index)
    for index in range(1, TOWER_OF_HONOR_FLOOR_SLOTS + 1)) + (
    ("RevivalX", "*REVIVAL_POINT token 1", "measured",
     "X coordinate on the 8 lines; source comment 부활지점 X Z"),
    ("RevivalZ", "*REVIVAL_POINT token 2", "measured",
     "Z coordinate on the 8 lines; source comment 부활지점 X Z"),
    ("Floor", "*RESULT_REWARD / *RANKING_REWARD token 1", "measured",
     "1..50 in both sections; source comment 층"),
    ("KeyRewardItemId", "*RESULT_REWARD token 2", "measured",
     "61868 on all 50 lines; source comment 열쇠 보유 시 (when holding a key)"),
    ("KeyRewardItemCount", "*RESULT_REWARD token 3", "measured",
     "1 on all 50 lines; source comment 아이템 수"),
    ("KillRewardItemId", "*RESULT_REWARD token 4", "measured",
     "61868 on all 50 lines; source comment 킬 수 있을 시 (when a kill is possible)"),
    ("KillRewardItemCount", "*RESULT_REWARD token 5", "measured",
     "1 on all 50 lines; source comment 아이템 수"),
    ("JoinRewardItemId", "*RESULT_REWARD token 6", "measured",
     "61868 on all 50 lines; source comment 참가 (participation)"),
    ("JoinRewardItemCount", "*RESULT_REWARD token 7", "measured",
     "1 on all 50 lines; source comment 아이템 수"),
) + tuple(
    ("Rank%dItemId" % rank, "*RANKING_REWARD token %d" % (2 + 2 * (rank - 1)), "measured",
     "item id of rank %d; source comment %d등 인덱스" % (rank, rank))
    for rank in range(1, TOWER_OF_HONOR_RANK_SLOTS + 1)) + tuple(
    ("Rank%dCount" % rank, "*RANKING_REWARD token %d" % (3 + 2 * (rank - 1)), "measured",
     "count of rank %d; source comment %d등 수" % (rank, rank))
    for rank in range(1, TOWER_OF_HONOR_RANK_SLOTS + 1))
TOWER_OF_HONOR_CANDIDATE_NOTES = (
    ("MapNo / EntryMapMoveNo", "columns 2/3 of *GROUP are 240..242 and 1310..1312 - candidate "
     "map numbers and map-move numbers; maps 240/241/242 are NOT in PreLoadData rows; NOT "
     "interpreted"),
    ("KeyRewardItemId / KillRewardItemId / JoinRewardItemId", "the three reward pairs are "
     "61868,1 on all 50 floors - candidate item grants; 61868 exists in ItemList "
     "(龙灵珠进化石碎片袋子); the source comment names the conditions (열쇠 보유 시 / 킬 수 있을 시 / "
     "참가) and says an index 0 or count 0 grants nothing; NOT interpreted"),
    ("Rank1ItemId..Rank20ItemId", "20 (id, count) pairs per floor: ranks 1..3 are 59235 with "
     "3/2/1 on floors 1..9 and 59235 with 5/3/1 on floors 10..19, 59233 with 5/3/1 on floors "
     "20..39 and 59234 with 5/3/1 on floors 40..50; ranks 4..10 are 59241 with "
     "10/8/5/4/3/2/1; ranks 11..20 are 0,0 on all 50 floors; all five ids exist in "
     "ItemList; the source comment names them 순위 보상 (rank reward); NOT interpreted"),
)
TOWER_OF_HONOR_NOT_INTERPRETED = (
    "the runtime meaning of the eight sections (*FLOOR_MAX, *PLAYER_MAX_PER_FLOOR, *TIMES, "
    "*START_TIME, *GROUP, *REVIVAL_POINT, *RESULT_REWARD, *RANKING_REWARD) and how any consumer "
    "reads them is not stated in the source; only the literal tokens and the source comments are "
    "recorded",
    "the reward grant conditions (index 0 or count 0 = no payment per the source comment), map / "
    "map-move numbers and floor slots are NOT proven; the table is not consumed by gameplay",
    "text scan of client + .scratch/lunaref_utf8 (5139 files, 628370016 B, contents <= 8 MiB) for "
    "TowerOfHonor / TowerOfHonorInfo / TOWER_OF_HONOR / towerofhonor / FLOOR_MAX / "
    "PLAYER_MAX_PER_FLOOR / REVIVAL_POINT / RESULT_REWARD / RANKING_REWARD / START_TIME returned "
    "0 hits; PreLoadData does not list map 240/241/242; no consumer is wired",
)

TITAN_MIX_SOURCE = "Resource/TitanMixList.bin"
TITAN_MIX_ROWS = 1404
TITAN_MIX_SOURCE_LINES = 1404
TITAN_MIX_SOURCE_COLUMNS = 27
TITAN_MIX_EMITTED_SOURCE_COLUMNS = 21
TITAN_MIX_TRAILING_EMPTY_COLUMNS = (21, 22, 23, 24, 25, 26)
TITAN_MIX_ENCODING = "cp949"
TITAN_MIX_VERSION_BASE = 20040308
TITAN_MIX_MODE = "simple"
TITAN_MIX_TABLE_NAME = "DT_TitanMixList"
TITAN_MIX_TABLE_PATH = "%s/%s" % (TABLE_DIR, TITAN_MIX_TABLE_NAME)
TITAN_MIX_CSV = os.path.join(DATA_DIR, "TitanMixList.csv")
TITAN_MIX_SCHEMA_PATH = os.path.join(DATA_DIR, "titan_mix_list_schema.json")
TITAN_MIX_CSV_COLUMNS = (
    "Name", "EntryId",
    "BaseItemId", "BaseItemName", "BaseCount",
    "ResultItemId", "ResultItemName", "ResultCount",
    "Value6", "Value7", "MaterialCount",
    "Material1Id", "Material1Name", "Material1Qty",
    "Material2Id", "Material2Name", "Material2Qty",
    "Material3Id", "Material3Name", "Material3Qty",
    "Material4Id", "Material4Name", "Material4Qty",
)
TITAN_MIX_SLOT_SOURCE_COLUMNS = ((9, 10, 11), (12, 13, 14), (15, 16, 17), (18, 19, 20))
TITAN_MIX_DISTINCT_BASE_IDS = 774
TITAN_MIX_DISTINCT_BASE_NAMES = 762
TITAN_MIX_DISTINCT_RESULT_IDS = 881
TITAN_MIX_DISTINCT_RESULT_NAMES = 881
TITAN_MIX_BASE_ID_MIN = 41000
TITAN_MIX_BASE_ID_MAX = 64361
TITAN_MIX_RESULT_ID_MIN = 41000
TITAN_MIX_RESULT_ID_MAX = 64414
TITAN_MIX_BASE_COUNT_HISTOGRAM = ((1, 596), (2, 62), (4, 128), (5, 480), (6, 90), (12, 48))
TITAN_MIX_RESULT_COUNT = 5
TITAN_MIX_VALUE6_HISTOGRAM = ((0, 128), (5000, 200), (10000, 676), (10500, 200), (22050, 200))
TITAN_MIX_VALUE7_DISTINCT = 42
TITAN_MIX_VALUE7_MIN = 0
TITAN_MIX_VALUE7_MAX = 10000
TITAN_MIX_MATERIAL_COUNT_HISTOGRAM = ((1, 128), (3, 1204), (4, 72))
TITAN_MIX_SLOT_NONEMPTY = (1404, 1276, 1276, 72)
TITAN_MIX_SLOT_DISTINCT_IDS = (21, 19, 10, 2)
TITAN_MIX_MATERIAL_IDS_DISTINCT = 50
TITAN_MIX_DUPLICATE_GROUPS = 40
TITAN_MIX_DUPLICATE_ROWS = 128
TITAN_MIX_DUPLICATE_MAX = 6
TITAN_MIX_ITEM_HITS = {
    "base_item_ids": (135, 774),
    "result_item_ids": (80, 881),
    "material_1_ids": (20, 21),
    "material_2_ids": (19, 19),
    "material_3_ids": (8, 10),
    "material_4_ids": (0, 2),
}
TITAN_MIX_XREF_TERMS = ("TitanMixList", "TitanMix", "titanmix", "TITANMIX")
TITAN_MIX_XREF_FILES = 5139
TITAN_MIX_XREF_BYTES = 628370016
TITAN_MIX_XREF_HITS = 0
TITAN_MIX_ANCHORS = {
    1: (1, 41000, "[타이탄]쯔바이^s핸더", 5, 41001, "[타이탄]쯔바이^s핸더+1", 5, 5000, 2089, 3,
        64160, "[타이탄]백금의^s정수", 2, 50200, "강철", 1, 64415, "[타이탄]영혼의가루", 1,
        0, "", 0),
    1113: (1113, 64312, "[타이탄]C3급^s무기^s설계도", 6, 41000, "[타이탄]쯔바이^s핸더", 5,
           10000, 10000, 4, 64160, "[타이탄]백금의^s정수", 2, 50200, "강철", 2, 50000, "현옥", 3,
           64414, "[타이탄]영혼결정", 1),
    1131: (1131, 64322, "[타이탄]B3급^s무기^s설계도", 6, 64414, "[타이탄]영혼결정", 5, 0, 0, 1,
           64414, "[타이탄]영혼결정", 1, 0, "", 0, 0, "", 0, 0, "", 0),
    1404: (1404, 64159, "[타이탄]가이아^s레그^s설계도", 1, 64079, "[타이탄]가이아^s레그", 5,
           10000, 10000, 3, 64179, "[타이탄]최상급강화^s뇌정석의^s정수", 2, 50107, "흑단목", 6,
           64416, "[타이탄]용매제", 5, 0, "", 0),
}
TITAN_MIX_CANDIDATE_NOTES = (
    ("BaseItemId / BaseItemName / BaseCount", "candidate base item id, Korean name and quantity; "
     "774 distinct ids (135/774 exist in ItemList) and 762 distinct names; the exact meaning of "
     "the base/result columns is NOT proven; NOT interpreted"),
    ("ResultItemId / ResultItemName / ResultCount", "candidate result item id, Korean name and "
     "quantity; 881 distinct ids (80/881 exist in ItemList), ResultCount is literal 5 on all 1404 "
     "rows; NOT interpreted"),
    ("Value6 / Value7", "candidate numeric columns; Value6 has 5 values 0..22050 and Value7 has "
     "42 values 0..10000; nothing in the source names them; NOT interpreted"),
    ("MaterialCount / Material1Id..Material4Qty", "candidate material slots: MaterialCount "
     "equals the number of non-empty (id, name, qty) triples on all 1404 rows; slot 1 is filled "
     "on 1404 rows, slot 2/3 on 1276 rows, slot 4 on 72 rows; an empty triple is normalized to "
     "0/''/0; NOT interpreted"),
)
TITAN_MIX_NOT_INTERPRETED = (
    "the runtime meaning of BaseItemId / BaseItemName / BaseCount / ResultItemId / "
    "ResultItemName / ResultCount / Value6 / Value7 / MaterialCount / Material1Id..Material4Qty "
    "is not stated in the source; only the literal tokens and the measured relations are "
    "recorded",
    "no decompiled consumer reads TitanMixList.bin (text scan of client + .scratch/lunaref_utf8: "
    "5139 files, 628370016 B, contents <= 8 MiB, terms TitanMixList / TitanMix / titanmix / "
    "TITANMIX = 0 hits); the UI text TITANMIX_DLG names a titan-mix window but gives no field "
    "semantics; the table is not consumed by gameplay",
    "the file has 40 exact duplicate row groups (128 rows, max 6) and no unique key; EntryId is "
    "the source row ordinal, not a business key",
    "columns 21..26 are empty on all 1404 rows and are only recorded in source_columns",
)
TITAN_MIX_FIELDS = (
    ("Name", "CSV key (decimal EntryId; not a source column)", "derived",
     "string form of EntryId, 1..1404, unique; every row name equals its EntryId"),
    ("EntryId", "1-based source line ordinal (row name)", "measured",
     "decimal 1..1404 contiguous; the source has no key column and there are 40 exact duplicate "
     "groups (128 rows, max 6), so EntryId is the row ordinal and not a business key"),
    ("BaseItemId", "column 0", "measured",
     "774 distinct ids 41000..64361, non-monotonic (774 runs); 135/774 distinct ids exist in "
     "ItemList.bin; candidate reference, NOT interpreted"),
    ("BaseItemName", "column 1", "measured",
     "Korean name in CP949, 762 distinct values; all 774 distinct BaseItemId values map to one "
     "name each; candidate name, NOT interpreted"),
    ("BaseCount", "column 2", "measured",
     "6 values {1:596, 2:62, 4:128, 5:480, 6:90, 12:48}; candidate quantity, NOT interpreted"),
    ("ResultItemId", "column 3", "measured",
     "881 distinct ids 41000..64414; 80/881 distinct ids exist in ItemList.bin; candidate result, "
     "NOT interpreted"),
    ("ResultItemName", "column 4", "measured",
     "Korean name in CP949, 881 distinct values; all 881 distinct ResultItemId values map to one "
     "name each; candidate name, NOT interpreted"),
    ("ResultCount", "column 5", "measured",
     "literal 5 on all 1404 rows; candidate quantity, NOT interpreted"),
    ("Value6", "column 6", "measured",
     "5 values {0:128, 5000:200, 10000:676, 10500:200, 22050:200}; candidate integer, NOT "
     "interpreted"),
    ("Value7", "column 7", "measured",
     "42 distinct values 0..10000; candidate integer, NOT interpreted"),
    ("MaterialCount", "column 8", "measured",
     "3 values {1:128, 3:1204, 4:72}; equals the number of non-empty material triples on all "
     "1404 rows; candidate count, NOT interpreted"),
    ("Material1Id", "column 9", "measured",
     "non-empty on all 1404 rows (21 distinct ids); 20/21 distinct ids exist in ItemList.bin; "
     "candidate material id, NOT interpreted"),
    ("Material1Name", "column 10", "measured",
     "Korean name in CP949, 21 distinct values; all 21 ids map to one name each; empty on 0 rows; "
     "candidate name, NOT interpreted"),
    ("Material1Qty", "column 11", "measured",
     "non-empty on all 1404 rows; values {1:156, 2:416, 3:40, 4:336, 6:328, 8:128}; candidate "
     "material quantity, NOT interpreted"),
    ("Material2Id", "column 12", "measured",
     "non-empty on 1276 rows (19 distinct ids); 19/19 distinct ids exist in ItemList.bin; empty on "
     "the 128 one-material rows; candidate, NOT interpreted"),
    ("Material2Name", "column 13", "measured",
     "Korean name in CP949, 19 distinct values; all 19 ids map to one name each; empty on 128 "
     "rows; normalized to ''; candidate name, NOT interpreted"),
    ("Material2Qty", "column 14", "measured",
     "non-empty on 1276 rows; values {1:72, 2:88, 3:128, 4:56, 5:276, 6:16, 10:256, 15:256, "
     "20:128}; empty on 128 rows, normalized to 0; candidate material quantity, NOT interpreted"),
    ("Material3Id", "column 15", "measured",
     "non-empty on 1276 rows (10 distinct ids); 8/10 distinct ids exist in ItemList.bin (64415 and "
     "64416 are absent); empty on the 128 one-material rows; candidate, NOT interpreted"),
    ("Material3Name", "column 16", "measured",
     "Korean name in CP949, 10 distinct values; all 10 ids map to one name each; empty on 128 "
     "rows; normalized to ''; candidate name, NOT interpreted"),
    ("Material3Qty", "column 17", "measured",
     "non-empty on 1276 rows; values {1:336, 2:352, 3:424, 4:148, 5:16}; empty on 128 rows, "
     "normalized to 0; candidate material quantity, NOT interpreted"),
    ("Material4Id", "column 18", "measured",
     "non-empty on 72 rows (2 distinct ids 64414/64416); 0/2 distinct ids exist in ItemList.bin; "
     "empty on 1332 rows; candidate, NOT interpreted"),
    ("Material4Name", "column 19", "measured",
     "Korean name in CP949, 2 distinct values; all 2 ids map to one name each; empty on 1332 "
     "rows; normalized to ''; candidate name, NOT interpreted"),
    ("Material4Qty", "column 20", "measured",
     "non-empty on 72 rows; values {1:32, 2:32, 3:8}; empty on 1332 rows, normalized to 0; "
     "candidate material quantity, NOT interpreted"),
)

ITEM_MIX_SOURCE = "Resource/ItemMixList.bin"
ITEM_MIX_ROWS = 65312
ITEM_MIX_SOURCE_LINES = 65312
ITEM_MIX_SOURCE_COLUMNS = 28
ITEM_MIX_EMITTED_SOURCE_COLUMNS = 28
ITEM_MIX_ENCODING = "cp949"
ITEM_MIX_VERSION_BASE = 20230131
ITEM_MIX_TABLE_NAME = "DT_ItemMixList"
ITEM_MIX_TABLE_PATH = "%s/%s" % (TABLE_DIR, ITEM_MIX_TABLE_NAME)
ITEM_MIX_CSV = os.path.join(DATA_DIR, "ItemMixList.csv")
ITEM_MIX_SCHEMA_PATH = os.path.join(DATA_DIR, "item_mix_list_schema.json")
ITEM_MIX_CSV_COLUMNS = (
    "Name", "EntryId",
    "BaseItemId", "Flag1", "BaseItemName", "BaseCount",
    "ResultItemId", "ResultItemName", "ResultCount",
    "Value7", "Value8", "MaterialCount",
    "Material1Id", "Material1Name", "Material1Qty",
    "Material2Id", "Material2Name", "Material2Qty",
    "Material3Id", "Material3Name", "Material3Qty",
    "Material4Id", "Material4Name", "Material4Qty",
    "Material5Id", "Material5Name", "Material5Qty",
    "Material6Id", "Material6Name", "Material6Qty",
)
ITEM_MIX_SLOT_SOURCE_COLUMNS = ((10, 11, 12), (13, 14, 15), (16, 17, 18),
                                (19, 20, 21), (22, 23, 24), (25, 26, 27))
ITEM_MIX_DISTINCT_BASE_IDS = 13752
ITEM_MIX_DISTINCT_BASE_NAMES = 13744
ITEM_MIX_DISTINCT_RESULT_IDS = 13455
ITEM_MIX_DISTINCT_RESULT_NAMES = 13451
ITEM_MIX_BASE_ID_MIN = 8000
ITEM_MIX_BASE_ID_MAX = 64358
ITEM_MIX_RESULT_ID_MIN = 8001
ITEM_MIX_RESULT_ID_MAX = 64359
ITEM_MIX_FLAG1_HISTOGRAM = ((0, 1127), (1, 64185))
ITEM_MIX_BASE_COUNT_HISTOGRAM = (
    (1, 1080), (2, 954), (3, 2640), (4, 12544), (5, 14440), (6, 24120), (7, 7504),
    (8, 224), (9, 45), (10, 1310), (11, 11), (12, 84), (13, 338), (18, 18),
)
ITEM_MIX_RESULT_COUNT_HISTOGRAM = ((1, 53406), (2, 11906))
ITEM_MIX_VALUE7_DISTINCT = 624
ITEM_MIX_VALUE7_MIN = 0
ITEM_MIX_VALUE7_MAX = 450000000
ITEM_MIX_VALUE8_HISTOGRAM = ((5000, 23856), (6000, 50), (7000, 340), (8000, 260),
                             (9000, 20), (10000, 40786))
ITEM_MIX_MATERIAL_COUNT_HISTOGRAM = ((0, 904), (1, 51860), (2, 12227), (3, 268),
                                     (4, 36), (6, 17))
ITEM_MIX_SLOT_NONEMPTY = (64408, 12548, 321, 53, 17, 17)
ITEM_MIX_SLOT_DISTINCT_IDS = (11693, 80, 31, 17, 8, 5)
ITEM_MIX_SLOT_DISTINCT_NAMES = (11692, 80, 31, 17, 8, 5)
ITEM_MIX_SLOT_DISTINCT_QTYS = (38, 31, 29, 15, 9, 9)
ITEM_MIX_MATERIAL_IDS_DISTINCT = 11760
ITEM_MIX_ITEM_HITS = {
    "base_item_ids": (13752, 13752),
    "result_item_ids": (13455, 13455),
    "material_1_ids": (11693, 11693),
    "material_2_ids": (80, 80),
    "material_3_ids": (31, 31),
    "material_4_ids": (17, 17),
    "material_5_ids": (8, 8),
    "material_6_ids": (5, 5),
}
ITEM_MIX_XREF_TERMS = ("ItemMixList", "ItemMix", "itemmix", "ITEMMIX")
ITEM_MIX_XREF_FILES = 5139
ITEM_MIX_XREF_BYTES = 628370016
ITEM_MIX_XREF_HITS = 0
ITEM_MIX_ANCHORS = {
    1: (1, 11000, 1, "목검", 4, 11001, "목검+1", 1, 227, 10000, 2,
        11000, "목검", 1, 50200, "강철", 1, 0, "", 0, 0, "", 0, 0, "", 0, 0, "", 0),
    11884: (11884, 51500, 0, "원석", 2, 51501, "원석+1", 1, 200000, 10000, 1,
            51500, "원석", 1, 0, "", 0, 0, "", 0, 0, "", 0, 0, "", 0, 0, "", 0),
    63430: (63430, 8211, 0, "붉은호박", 2, 51120, "검은호박(1시간)", 1, 500000, 10000, 4,
            8212, "파란호박", 1, 8213, "노란호박", 1, 50404, "소금", 8, 50402, "차", 1,
            0, "", 0, 0, "", 0),
    63466: (63466, 51165, 0, "길(吉)", 4, 51174, "은^s원숭이", 1, 88888, 10000, 6,
            51166, "상(祥)", 1, 51167, "여(如)", 1, 51168, "의(意)", 1, 51169, "하(賀)", 1,
            51170, "신(新)", 1, 51171, "년(年)", 1),
    65312: (65312, 54031, 1, "백호환^s주문서", 1, 33400, "백호환", 1, 1, 10000, 6,
            50105, "백호피", 10, 54006, "주술사의기록^s태", 25, 54002, "주술사의기록^s곤", 20,
            54016, "기록의조각^s진", 17, 54013, "기록의조각^s손", 14, 54014, "기록의조각^s태", 16),
}
ITEM_MIX_CANDIDATE_NOTES = (
    ("BaseItemId / BaseItemName / BaseCount", "candidate base item id, Korean name and quantity; "
     "13752 distinct ids (13752/13752 exist in ItemList) and 13744 distinct names; the meaning "
     "of the base/result columns is NOT proven; NOT interpreted"),
    ("Flag1", "candidate 0/1 flag {0:1127, 1:64185}; its meaning is not stated in the source; "
     "NOT interpreted"),
    ("ResultItemId / ResultItemName / ResultCount", "candidate result item id, Korean name and "
     "quantity; 13455 distinct ids (13455/13455 exist in ItemList), ResultCount has 2 values "
     "{1:53406, 2:11906}; NOT interpreted"),
    ("Value7 / Value8", "candidate numeric columns: Value7 has 624 values 0..450000000 and "
     "Value8 has 6 values 5000..10000; nothing in the source names them; NOT interpreted"),
    ("MaterialCount / Material1Id..Material6Qty", "candidate material slots: MaterialCount "
     "equals the number of non-empty (id, name, qty) triples on all 65312 rows; slots 1..6 are "
     "filled on 64408/12548/321/53/17/17 rows; an empty triple is normalized to 0/''/0; NOT "
     "interpreted"),
)
ITEM_MIX_NOT_INTERPRETED = (
    "the runtime meaning of BaseItemId / Flag1 / BaseItemName / BaseCount / ResultItemId / "
    "ResultItemName / ResultCount / Value7 / Value8 / MaterialCount / Material1Id..Material6Qty "
    "is not stated in the source; only the literal tokens and the measured relations are "
    "recorded",
    "no decompiled consumer reads ItemMixList.bin (text scan of client + .scratch/lunaref_utf8: "
    "5139 files, 628370016 B, contents <= 8 MiB, terms ItemMixList / ItemMix / itemmix / "
    "ITEMMIX = 0 hits); no UI text for this table was found; the table is not consumed by "
    "gameplay",
    "the file has no unique key; EntryId is the source row ordinal (1..65312), not a business "
    "key (BaseItemId is non-monotonic with 679 decreases)",
    "an empty material triple (id, name, qty all empty) is normalized to 0, '', 0; an empty "
    "integer cell is normalized to 0 and an empty name to ''",
)
ITEM_MIX_FIELDS = (
    ("Name", "CSV key (decimal EntryId; not a source column)", "derived",
     "string form of EntryId, 1..65312, unique; every row name equals its EntryId"),
    ("EntryId", "1-based source line ordinal (row name)", "measured",
     "decimal 1..65312 contiguous; the source has no key column and EntryId is the row ordinal "
     "and not a business key"),
    ("BaseItemId", "column 0", "measured",
     "13752 distinct ids 8000..64358, non-monotonic (679 decreases); 13752/13752 distinct ids "
     "exist in ItemList.bin; candidate reference, NOT interpreted"),
    ("Flag1", "column 1", "measured",
     "2 values {0:1127, 1:64185}; candidate flag, NOT interpreted"),
    ("BaseItemName", "column 2", "measured",
     "Korean name in CP949, 13744 distinct values; every BaseItemId maps to one name; "
     "candidate name, NOT interpreted"),
    ("BaseCount", "column 3", "measured",
     "14 values 1..18 {1:1080, 2:954, 3:2640, 4:12544, 5:14440, 6:24120, 7:7504, 8:224, "
     "9:45, 10:1310, 11:11, 12:84, 13:338, 18:18}; candidate quantity, NOT interpreted"),
    ("ResultItemId", "column 4", "measured",
     "13455 distinct ids 8001..64359; 13455/13455 distinct ids exist in ItemList.bin; candidate "
     "result, NOT interpreted"),
    ("ResultItemName", "column 5", "measured",
     "Korean name in CP949, 13451 distinct values; every ResultItemId maps to one name; "
     "candidate name, NOT interpreted"),
    ("ResultCount", "column 6", "measured",
     "2 values {1:53406, 2:11906}; candidate quantity, NOT interpreted"),
    ("Value7", "column 7", "measured",
     "624 distinct values 0..450000000 (0 on 991 rows); candidate integer, NOT interpreted"),
    ("Value8", "column 8", "measured",
     "6 values {5000:23856, 6000:50, 7000:340, 8000:260, 9000:20, 10000:40786}; candidate "
     "integer, NOT interpreted"),
    ("MaterialCount", "column 9", "measured",
     "6 values {0:904, 1:51860, 2:12227, 3:268, 4:36, 6:17}; equals the number of non-empty "
     "material triples on all 65312 rows; candidate count, NOT interpreted"),
    ("Material1Id", "column 10", "measured",
     "non-empty on 64408 rows (11693 distinct ids); 11693/11693 distinct ids exist in "
     "ItemList.bin; candidate material id, NOT interpreted"),
    ("Material1Name", "column 11", "measured",
     "Korean name in CP949, 11692 distinct values; every id maps to one name; empty on 904 "
     "rows, normalized to ''; candidate name, NOT interpreted"),
    ("Material1Qty", "column 12", "measured",
     "non-empty on 64408 rows; 38 distinct values 1..500; empty on 904 rows, normalized to 0; "
     "candidate material quantity, NOT interpreted"),
    ("Material2Id", "column 13", "measured",
     "non-empty on 12548 rows (80 distinct ids); 80/80 distinct ids exist in ItemList.bin; "
     "candidate, NOT interpreted"),
    ("Material2Name", "column 14", "measured",
     "Korean name in CP949, 80 distinct values; every id maps to one name; empty on 52764 "
     "rows, normalized to ''; candidate name, NOT interpreted"),
    ("Material2Qty", "column 15", "measured",
     "non-empty on 12548 rows; 31 distinct values 1..600; empty on 52764 rows, normalized to 0; "
     "candidate material quantity, NOT interpreted"),
    ("Material3Id", "column 16", "measured",
     "non-empty on 321 rows (31 distinct ids); 31/31 distinct ids exist in ItemList.bin; "
     "candidate, NOT interpreted"),
    ("Material3Name", "column 17", "measured",
     "Korean name in CP949, 31 distinct values; every id maps to one name; empty on 64991 "
     "rows, normalized to ''; candidate name, NOT interpreted"),
    ("Material3Qty", "column 18", "measured",
     "non-empty on 321 rows; 29 distinct values 1..480; empty on 64991 rows, normalized to 0; "
     "candidate material quantity, NOT interpreted"),
    ("Material4Id", "column 19", "measured",
     "non-empty on 53 rows (17 distinct ids); 17/17 distinct ids exist in ItemList.bin; "
     "candidate, NOT interpreted"),
    ("Material4Name", "column 20", "measured",
     "Korean name in CP949, 17 distinct values; every id maps to one name; empty on 65259 "
     "rows, normalized to ''; candidate name, NOT interpreted"),
    ("Material4Qty", "column 21", "measured",
     "non-empty on 53 rows; 15 distinct values 1..64; empty on 65259 rows, normalized to 0; "
     "candidate material quantity, NOT interpreted"),
    ("Material5Id", "column 22", "measured",
     "non-empty on 17 rows (8 distinct ids); 8/8 distinct ids exist in ItemList.bin; candidate, "
     "NOT interpreted"),
    ("Material5Name", "column 23", "measured",
     "Korean name in CP949, 8 distinct values; every id maps to one name; empty on 65295 rows, "
     "normalized to ''; candidate name, NOT interpreted"),
    ("Material5Qty", "column 24", "measured",
     "non-empty on 17 rows; 9 distinct values 1..16; empty on 65295 rows, normalized to 0; "
     "candidate material quantity, NOT interpreted"),
    ("Material6Id", "column 25", "measured",
     "non-empty on 17 rows (5 distinct ids); 5/5 distinct ids exist in ItemList.bin; candidate, "
     "NOT interpreted"),
    ("Material6Name", "column 26", "measured",
     "Korean name in CP949, 5 distinct values; every id maps to one name; empty on 65295 rows, "
     "normalized to ''; candidate name, NOT interpreted"),
    ("Material6Qty", "column 27", "measured",
     "non-empty on 17 rows; 9 distinct values 1..20; empty on 65295 rows, normalized to 0; "
     "candidate material quantity, NOT interpreted"),
)

class TableError(ValueError):
    pass


def log(message):
    print(message)
    if unreal is not None:
        unreal.log("[LingXuJie] %s" % message)


def sha256_bytes(payload):
    return hashlib.sha256(payload).hexdigest()


def _aes256_ecb_decrypt_block(encrypted, key_bytes):
    if not os.path.exists(OPENSSL):
        raise TableError("openssl not found: %s" % OPENSSL)
    with tempfile.TemporaryDirectory() as td:
        inp = os.path.join(td, "in")
        out = os.path.join(td, "out")
        with open(inp, "wb") as handle:
            handle.write(encrypted)
        subprocess.run([OPENSSL, "enc", "-d", "-aes-256-ecb", "-nopad", "-K", key_bytes.hex(),
                        "-in", inp, "-out", out], check=True, capture_output=True)
        with open(out, "rb") as handle:
            return handle.read()


def _key_bytes(key_hex):
    if not key_hex:
        return bytes(32)
    raw = bytes.fromhex(key_hex)
    if len(raw) > 32:
        raise TableError("AES key longer than 32 bytes")
    return raw.ljust(32, b"\0")


def decode_record(data, path):
    """Decode one CMHFile record -> dict(status, reason, version_base, mode, decoded)."""
    if len(data) < 14:
        raise TableError("%s: record shorter than 14 bytes" % path)
    version, file_type, payload_size = struct.unpack_from("<3I", data, 0)
    if file_type == 0:
        raise TableError("%s: CMHFile type is zero" % path)
    base = version - file_type - payload_size
    info = {"version_base": base}
    if base == BASE_UNKNOWN_KEY:
        if len(data) < 14 + payload_size:
            raise TableError("%s: unknown-key record is truncated" % path)
        return dict(info, status="blocked", reason=UNKNOWN_KEY_REASON, mode="unknown-key", decoded=None)
    if base == BASE_SIMPLE:
        if len(data) != 14 + payload_size:
            raise TableError("%s: simple record size %d != 14 + %d" % (path, len(data), payload_size))
        crc1 = data[12]
        crc2 = data[-1]
        if crc1 != crc2:
            raise TableError("%s: crc bytes differ (%02x != %02x)" % (path, crc1, crc2))
        crc = file_type & 0xFF
        decoded = bytearray(payload_size)
        for index, value in enumerate(data[13:13 + payload_size]):
            crc = (crc + value) & 0xFF
            out = (value - (index & 0xFF)) & 0xFF
            if index % file_type == 0:
                out = (out - (file_type & 0xFF)) & 0xFF
            decoded[index] = out
        if crc != crc1:
            raise TableError("%s: simple checksum %02x != crc1 %02x" % (path, crc, crc1))
        return dict(info, status="decoded", reason=None, mode="simple", decoded=bytes(decoded))
    if base in (BASE_AES_STANDARD,) + BASE_AES_ZERO:
        padded = len(data) - 14
        expected = ((payload_size + 15) // 16) * 16
        if padded != expected:
            raise TableError("%s: AES record size %d implies %d bytes, expected %d"
                             % (path, len(data), padded, expected))
        crc1 = data[12]
        crc2 = data[-1]
        if crc1 != crc2:
            raise TableError("%s: crc bytes differ (%02x != %02x)" % (path, crc1, crc2))
        if base == BASE_AES_STANDARD:
            key = _key_bytes(KEY_STANDARD_HEX)
            mode = "aes-256-ecb-standard-key"
        else:
            key = bytes(32)
            mode = "aes-256-ecb-zero-key"
        plain = _aes256_ecb_decrypt_block(data[13:13 + padded], key) if padded else b""
        crc = file_type & 0xFF
        for value in plain:
            crc = (crc + value) & 0xFF
        if crc != crc1:
            raise TableError("%s: AES checksum %02x != crc1 %02x" % (path, crc, crc1))
        return dict(info, status="decoded", reason=None, mode=mode, decoded=plain[:payload_size])
    raise TableError("%s: unknown CMHFile version base %d" % (path, base))


def classify_text(payload):
    """Return (kind, text or None).  gbk and cp949 can both decode the same bytes -> ambiguous."""
    if not payload:
        return "empty", ""
    try:
        return "utf-8", payload.decode("utf-8")
    except UnicodeDecodeError:
        pass
    texts = {}
    for encoding in ("gbk", "cp949"):
        try:
            texts[encoding] = payload.decode(encoding)
        except UnicodeDecodeError:
            pass
    if list(texts.keys()) == ["gbk"]:
        return "gbk", texts["gbk"]
    if list(texts.keys()) == ["cp949"]:
        return "cp949", texts["cp949"]
    if len(texts) == 2:
        return "ambiguous-gbk-cp949", None
    return "binary", None


def scan_resource():
    """Decode every .bin under client/Resource and describe it in the inventory."""
    entries = []
    for dirpath, dirnames, filenames in os.walk(RESOURCE):
        dirnames.sort()
        for filename in sorted(filenames):
            if not filename.lower().endswith(".bin"):
                continue
            path = os.path.join(dirpath, filename)
            rel = os.path.relpath(path, RESOURCE).replace("\\", "/")
            with open(path, "rb") as handle:
                data = handle.read()
            record = decode_record(data, path)
            entry = {
                "path": rel,
                "bytes": len(data),
                "sha256": sha256_bytes(data),
                "version_base": record["version_base"],
                "mode": record["mode"],
                "status": record["status"],
            }
            if record["status"] == "decoded":
                payload = record["decoded"]
                kind, text = classify_text(payload)
                entry["decoded_bytes"] = len(payload)
                entry["decoded_sha256"] = sha256_bytes(payload)
                entry["text_kind"] = kind
                if text is not None:
                    lines = [line for line in text.splitlines() if line.strip()]
                    entry["rows"] = len(lines)
                    entry["cols"] = max((len(line.split("\t")) for line in lines), default=0)
            else:
                entry["reason"] = record["reason"]
            entries.append(entry)
    entries.sort(key=lambda item: item["path"])
    bases = {}
    for entry in entries:
        bases[str(entry["version_base"])] = bases.get(str(entry["version_base"]), 0) + 1
    kinds = {}
    for entry in entries:
        if entry.get("text_kind") is not None:
            kinds[entry["text_kind"]] = kinds.get(entry["text_kind"], 0) + 1
    inventory = {
        "schema_version": 1,
        "scope": "fixed CN2025 research client/Resource/**/*.bin (CMHFile container decode)",
        "codec": {
            "20040308": "simple",
            "20090506": "aes-256-ecb-standard-key",
            "20150413": "aes-256-ecb-zero-key",
            "20230131": "aes-256-ecb-zero-key",
            "15042016": "blocked: unknown key, never guessed",
        },
        "counts": {
            "files": len(entries),
            "decoded": sum(1 for e in entries if e["status"] == "decoded"),
            "blocked": sum(1 for e in entries if e["status"] == "blocked"),
            "by_version_base": bases,
            "by_text_kind": kinds,
        },
        "tables": entries,
    }
    return inventory


def load_level_exp():
    """Decode characterExpPoint.bin -> [(level, exp_required)], provenance dict."""
    path = os.path.join(STUDY, "client", LEVEL_EXP_SOURCE)
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (LEVEL_EXP_SOURCE, record["reason"]))
    text = record["decoded"].decode("utf-8")
    rows = []
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = [part.strip() for part in line.split("\t") if part.strip()]
        if len(parts) < 2:
            raise TableError("%s: malformed line %r" % (LEVEL_EXP_SOURCE, line))
        rows.append((int(parts[0]), int(parts[1])))
    if len(rows) != LEVEL_EXP_ROWS:
        raise TableError("%s: %d rows != %d" % (LEVEL_EXP_SOURCE, len(rows), LEVEL_EXP_ROWS))
    for index, (level, exp) in enumerate(rows):
        if level != index + 1:
            raise TableError("%s: row %d has level %d (levels must be 1..%d)"
                             % (LEVEL_EXP_SOURCE, index + 1, level, LEVEL_EXP_ROWS))
        if exp <= 0:
            raise TableError("%s: level %d has non-positive exp %d" % (LEVEL_EXP_SOURCE, level, exp))
        if index > 0 and exp <= rows[index - 1][1]:
            raise TableError("%s: exp not strictly increasing at level %d" % (LEVEL_EXP_SOURCE, level))
    provenance = {
        "source": LEVEL_EXP_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(record["decoded"]),
        "decoded_sha256": sha256_bytes(record["decoded"]),
    }
    return rows, provenance


def load_items():
    """Decode ItemList.bin -> [(item_id, name, part3d, model_index, legacy, type_code, buy, sell)]."""
    path = os.path.join(STUDY, "client", ITEM_SOURCE)
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (ITEM_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode("gbk")
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict GBK: %s" % (ITEM_SOURCE, exc))
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) != ITEM_ROWS:
        raise TableError("%s: %d rows != %d" % (ITEM_SOURCE, len(lines), ITEM_ROWS))
    items = []
    seen = set()
    part_hist = {}
    price_rule_holds = 0
    buy_zero = 0
    sell_zero = 0
    for index, line in enumerate(lines):
        parts = line.split("\t")
        if len(parts) != ITEM_SOURCE_COLUMNS:
            raise TableError("%s: row %d has %d columns != %d"
                             % (ITEM_SOURCE, index + 1, len(parts), ITEM_SOURCE_COLUMNS))
        item_id = int(parts[0])
        if item_id in seen:
            raise TableError("%s: duplicate item id %d" % (ITEM_SOURCE, item_id))
        seen.add(item_id)
        name = parts[1]
        if not name.strip():
            raise TableError("%s: item %d has an empty name" % (ITEM_SOURCE, item_id))
        legacy = int(parts[3])
        type_code = int(parts[4])
        buy = int(parts[5])
        sell = int(parts[6])
        part3d = int(parts[30])
        model_index = int(parts[32])
        if not (0 <= model_index <= ITEM_MODEL_INDEX_MAX):
            raise TableError("%s: item %d model index %d outside 0..%d"
                             % (ITEM_SOURCE, item_id, model_index, ITEM_MODEL_INDEX_MAX))
        part_hist[part3d] = part_hist.get(part3d, 0) + 1
        if sell == (buy + 10) // 20:
            price_rule_holds += 1
        if buy == 0:
            buy_zero += 1
        if sell == 0:
            sell_zero += 1
        items.append((item_id, name, part3d, model_index, legacy, type_code, buy, sell))
    if min(item[0] for item in items) != ITEM_ID_MIN or max(item[0] for item in items) != ITEM_ID_MAX:
        raise TableError("%s: item id range %d..%d != %d..%d"
                         % (ITEM_SOURCE, min(i[0] for i in items), max(i[0] for i in items),
                            ITEM_ID_MIN, ITEM_ID_MAX))
    if part_hist != ITEM_PART_TYPE_HISTOGRAM:
        raise TableError("%s: Part3DType histogram changed: %r" % (ITEM_SOURCE, part_hist))
    if price_rule_holds != ITEM_PRICE_RULE_HOLDS:
        raise TableError("%s: price rule holds for %d rows != %d"
                         % (ITEM_SOURCE, price_rule_holds, ITEM_PRICE_RULE_HOLDS))
    provenance = {
        "source": ITEM_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": "gbk",
    }
    stats = {
        "part_type_histogram": {str(key): part_hist[key] for key in sorted(part_hist)},
        "price_rule_note": "SellPrice == (BuyPrice + 10) // 20",
        "price_rule_holds": price_rule_holds,
        "price_rule_rows": len(items),
        "buy_zero_rows": buy_zero,
        "sell_zero_rows": sell_zero,
    }
    return items, provenance, stats


def _skill_list_ids():
    """Decode SkillList.bin (GBK) -> set of its 1907 skill ids (reference check only)."""
    path = os.path.join(STUDY, "client", "Resource", "SkillList.bin")
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("Resource/SkillList.bin is blocked: %s" % record["reason"])
    text = record["decoded"].decode("gbk")
    ids = set()
    for line in text.splitlines():
        if not line.strip():
            continue
        ids.add(int(line.split("\t")[0]))
    if len(ids) != MONSTER_SKILL_LIST_IDS:
        raise TableError("Resource/SkillList.bin: %d ids != %d"
                         % (len(ids), MONSTER_SKILL_LIST_IDS))
    return ids


def load_monsters():
    """Decode MonsterList.bin -> [(monster_id, name, chx, skill1, skill2, hit, die2, die)]."""
    path = os.path.join(STUDY, "client", MONSTER_SOURCE)
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (MONSTER_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode("gbk")
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict GBK: %s" % (MONSTER_SOURCE, exc))
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) != MONSTER_ROWS:
        raise TableError("%s: %d rows != %d" % (MONSTER_SOURCE, len(lines), MONSTER_ROWS))
    raw_rows = []
    seen = set()
    for index, line in enumerate(lines):
        parts = line.split("\t")
        if len(parts) != MONSTER_SOURCE_COLUMNS:
            raise TableError("%s: row %d has %d columns != %d"
                             % (MONSTER_SOURCE, index + 1, len(parts), MONSTER_SOURCE_COLUMNS))
        raw_rows.append(parts)
        monster_id = int(parts[0])
        if monster_id in seen:
            raise TableError("%s: duplicate monster id %d" % (MONSTER_SOURCE, monster_id))
        seen.add(monster_id)
        if not parts[1].strip():
            raise TableError("%s: monster %d has an empty name" % (MONSTER_SOURCE, monster_id))
    skill_ids = _skill_list_ids()
    monsters = []
    chx_names = set()
    name_values = set()
    skill_nonzero = {44: 0, 45: 0}
    hit_none = 0
    beff_rows = {27: 0, 28: 0, 29: 0}
    for parts in raw_rows:
        monster_id = int(parts[0])
        name = parts[1]
        chx = parts[6]
        if not chx.endswith(".chx"):
            raise TableError("%s: monster %d ChxName %r does not end with .chx"
                             % (MONSTER_SOURCE, monster_id, chx))
        hit = parts[27]
        die2 = parts[28]
        die = parts[29]
        if hit == "-1":
            hit_none += 1
        elif hit.endswith(".beff"):
            beff_rows[27] += 1
        else:
            raise TableError("%s: monster %d HitEffect %r is neither -1 nor .beff"
                             % (MONSTER_SOURCE, monster_id, hit))
        for column, value in ((28, die2), (29, die)):
            if not value.endswith(".beff"):
                raise TableError("%s: monster %d column %d %r does not end with .beff"
                                 % (MONSTER_SOURCE, monster_id, column, value))
            beff_rows[column] += 1
        skill1 = int(parts[44])
        skill2 = int(parts[45])
        for column, value in ((44, skill1), (45, skill2)):
            if value == 0:
                continue
            skill_nonzero[column] += 1
            if value not in skill_ids:
                raise TableError("%s: monster %d column %d skill %d is not a SkillList id"
                                 % (MONSTER_SOURCE, monster_id, column, value))
        if (skill1 == 0) != (skill2 == 0):
            raise TableError("%s: monster %d has only one of Skill1/Skill2"
                             % (MONSTER_SOURCE, monster_id))
        chx_names.add(chx)
        name_values.add(name)
        monsters.append((monster_id, name, chx, skill1, skill2, hit, die2, die))
    ids = [item[0] for item in monsters]
    if min(ids) != MONSTER_ID_MIN or max(ids) != MONSTER_ID_MAX:
        raise TableError("%s: monster id range %d..%d != %d..%d"
                         % (MONSTER_SOURCE, min(ids), max(ids), MONSTER_ID_MIN, MONSTER_ID_MAX))
    if len(chx_names) != MONSTER_CHX_DISTINCT:
        raise TableError("%s: %d distinct ChxName != %d"
                         % (MONSTER_SOURCE, len(chx_names), MONSTER_CHX_DISTINCT))
    if len(name_values) != MONSTER_NAME_DISTINCT:
        raise TableError("%s: %d distinct names != %d"
                         % (MONSTER_SOURCE, len(name_values), MONSTER_NAME_DISTINCT))
    if skill_nonzero[44] != MONSTER_SKILL_NONZERO or skill_nonzero[45] != MONSTER_SKILL_NONZERO:
        raise TableError("%s: non-zero skill refs %r != %d per column"
                         % (MONSTER_SOURCE, skill_nonzero, MONSTER_SKILL_NONZERO))
    none_rows = sum(1 for item in monsters if item[3] == 0)
    if none_rows != MONSTER_SKILL_NONE:
        raise TableError("%s: %d rows without skills != %d"
                         % (MONSTER_SOURCE, none_rows, MONSTER_SKILL_NONE))
    if hit_none != MONSTER_HIT_NONE or beff_rows[27] + hit_none != MONSTER_ROWS:
        raise TableError("%s: HitEffect -1 rows %d != %d" % (MONSTER_SOURCE, hit_none, MONSTER_HIT_NONE))
    # Per-column evidence ledger: distinct count and whether the column is a pure function of
    # col3 inside the col3 groups (statistics only; used to list candidates, never to fill CSV).
    groups = {}
    for parts in raw_rows:
        groups.setdefault(parts[3], []).append(parts)
    ledger = []
    for column in range(MONSTER_SOURCE_COLUMNS):
        values = set(parts[column] for parts in raw_rows)
        single = sum(1 for rows in groups.values()
                     if len(set(parts[column] for parts in rows)) == 1)
        if column in MONSTER_INTERPRETED_COLUMNS:
            status = "interpreted"
        elif column == 3:
            status = "candidate_level_key"
        elif single == len(groups):
            status = "constant_in_col3_groups"
        else:
            status = "uninterpreted"
        ledger.append({"column": column, "distinct": len(values),
                       "col3_group_single": single, "status": status})
    provenance = {
        "source": MONSTER_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": "gbk",
    }
    stats = {
        "chx_distinct": len(chx_names),
        "name_distinct": len(name_values),
        "skill_nonzero": skill_nonzero[44],
        "skill_none_rows": none_rows,
        "hit_none_rows": hit_none,
        "beff_rows": {str(key): beff_rows[key] for key in sorted(beff_rows)},
        "column_ledger": ledger,
    }
    return monsters, provenance, stats


def load_monster_in_map():
    """Decode Client/MonsterInfoInMap.bin -> [(MapId, MapName, RangeMin, RangeMax)] sorted by id."""
    path = os.path.join(RESOURCE, IN_MAP_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (IN_MAP_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode("cp949")
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict CP949: %s" % (IN_MAP_SOURCE, exc))
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) != IN_MAP_ROWS:
        raise TableError("%s: %d rows != %d" % (IN_MAP_SOURCE, len(lines), IN_MAP_ROWS))
    maps = []
    seen = set()
    resources_found = 0
    for index, line in enumerate(lines):
        fields = line.split("\t")
        if len(fields) != IN_MAP_SOURCE_FIELDS:
            raise TableError("%s: row %d has %d tab fields != %d"
                             % (IN_MAP_SOURCE, index + 1, len(fields), IN_MAP_SOURCE_FIELDS))
        map_id = int(fields[0])
        map_name = fields[1]
        if not map_name.strip():
            raise TableError("%s: map %d has an empty name" % (IN_MAP_SOURCE, map_id))
        if map_id in seen:
            raise TableError("%s: duplicate map id %d" % (IN_MAP_SOURCE, map_id))
        seen.add(map_id)
        bounds = fields[2].split()
        if len(bounds) != 2:
            raise TableError("%s: map %d range field %r is not two integers"
                             % (IN_MAP_SOURCE, map_id, fields[2]))
        range_min, range_max = int(bounds[0]), int(bounds[1])
        if range_min > range_max:
            raise TableError("%s: map %d has RangeMin %d > RangeMax %d"
                             % (IN_MAP_SOURCE, map_id, range_min, range_max))
        ttb = os.path.join(RESOURCE, "Map", "%d.ttb" % map_id)
        bmhm = os.path.join(RESOURCE, "Map", "Map%d.bmhm" % map_id)
        if os.path.exists(ttb) and os.path.exists(bmhm):
            resources_found += 1
        maps.append((map_id, map_name, range_min, range_max))
    maps.sort(key=lambda row: row[0])
    ids = [row[0] for row in maps]
    if min(ids) != IN_MAP_ID_MIN or max(ids) != IN_MAP_ID_MAX:
        raise TableError("%s: map id range %d..%d != %d..%d"
                         % (IN_MAP_SOURCE, min(ids), max(ids), IN_MAP_ID_MIN, IN_MAP_ID_MAX))
    if resources_found != IN_MAP_RESOURCES:
        raise TableError("%s: %d of %d MapIds have Map/<id>.ttb and Map/Map<id>.bmhm"
                         % (IN_MAP_SOURCE, resources_found, IN_MAP_RESOURCES))
    low = min(row[2] for row in maps)
    high = max(row[3] for row in maps)
    if low != IN_MAP_RANGE_LOW or high != IN_MAP_RANGE_HIGH:
        raise TableError("%s: range %d..%d != %d..%d"
                         % (IN_MAP_SOURCE, low, high, IN_MAP_RANGE_LOW, IN_MAP_RANGE_HIGH))
    provenance = {
        "source": IN_MAP_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": "cp949",
    }
    stats = {
        "resources_found": resources_found,
        "range_min": low,
        "range_max": high,
    }
    return maps, provenance, stats


def load_skills():
    """Decode SkillList.bin (GBK, 1907 rows x 151 tab columns) -> [(id, name, eff24, eff25, eff28)].

    Rows are returned sorted by SkillId (the source order is not strictly ascending).  Only the
    evidence-backed columns are carried here; all 151 columns go into the statistics ledger.
    """
    path = os.path.join(STUDY, "client", SKILL_SOURCE)
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (SKILL_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode("gbk")
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict GBK: %s" % (SKILL_SOURCE, exc))
    lines = [line for line in text.splitlines() if line.strip()]
    if len(lines) != SKILL_ROWS:
        raise TableError("%s: %d rows != %d" % (SKILL_SOURCE, len(lines), SKILL_ROWS))
    raw_rows = []
    seen = set()
    for index, line in enumerate(lines):
        parts = line.split("\t")
        if len(parts) != SKILL_SOURCE_COLUMNS:
            raise TableError("%s: row %d has %d columns != %d"
                             % (SKILL_SOURCE, index + 1, len(parts), SKILL_SOURCE_COLUMNS))
        raw_rows.append(parts)
        skill_id = int(parts[0])
        if skill_id in seen:
            raise TableError("%s: duplicate skill id %d" % (SKILL_SOURCE, skill_id))
        seen.add(skill_id)
        if not parts[1].strip():
            raise TableError("%s: skill %d has an empty name" % (SKILL_SOURCE, skill_id))
    skills = []
    effect_rows = {24: 0, 25: 0, 28: 0}
    effect_names = {24: set(), 25: set(), 28: set()}
    for parts in raw_rows:
        skill_id = int(parts[0])
        for column in SKILL_EFFECT_COLUMNS:
            value = parts[column]
            if value == "0":
                continue
            if not value.endswith(".beff"):
                raise TableError("%s: skill %d column %d %r is neither 0 nor .beff"
                                 % (SKILL_SOURCE, skill_id, column, value))
            effect_rows[column] += 1
            effect_names[column].add(value)
        skills.append((skill_id, parts[1], parts[24], parts[25], parts[28]))
    skills.sort(key=lambda item: item[0])
    ids = [item[0] for item in skills]
    if min(ids) != SKILL_ID_MIN or max(ids) != SKILL_ID_MAX:
        raise TableError("%s: skill id range %d..%d != %d..%d"
                         % (SKILL_SOURCE, min(ids), max(ids), SKILL_ID_MIN, SKILL_ID_MAX))
    name_distinct = len(set(item[1] for item in skills))
    if name_distinct != SKILL_NAME_DISTINCT:
        raise TableError("%s: %d distinct names != %d"
                         % (SKILL_SOURCE, name_distinct, SKILL_NAME_DISTINCT))
    question_rows = sum(1 for item in skills if item[1].startswith("?"))
    if question_rows != SKILL_QUESTION_NAME_ROWS:
        raise TableError("%s: %d '?' names != %d"
                         % (SKILL_SOURCE, question_rows, SKILL_QUESTION_NAME_ROWS))
    for column in SKILL_EFFECT_COLUMNS:
        if effect_rows[column] != SKILL_EFFECT_ROWS[column]:
            raise TableError("%s: column %d .beff rows %d != %d"
                             % (SKILL_SOURCE, column, effect_rows[column],
                                SKILL_EFFECT_ROWS[column]))
        if len(effect_names[column]) != SKILL_EFFECT_DISTINCT[column]:
            raise TableError("%s: column %d distinct .beff %d != %d"
                             % (SKILL_SOURCE, column, len(effect_names[column]),
                                SKILL_EFFECT_DISTINCT[column]))
    ledger = []
    for column in range(SKILL_SOURCE_COLUMNS):
        values = set(parts[column] for parts in raw_rows)
        non_zero = sum(1 for parts in raw_rows
                       if parts[column] not in ("", "0", "-1"))
        if column in SKILL_INTERPRETED_COLUMNS:
            status = "interpreted"
        else:
            status = SKILL_CANDIDATE_TAGS.get(column, "uninterpreted")
        ledger.append({"column": column, "distinct": len(values), "non_zero": non_zero,
                       "status": status})
    provenance = {
        "source": SKILL_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": "gbk",
    }
    stats = {
        "effect_rows": {str(key): effect_rows[key] for key in sorted(effect_rows)},
        "effect_distinct": {str(key): len(effect_names[key]) for key in sorted(effect_names)},
        "question_name_rows": question_rows,
        "column_ledger": ledger,
    }
    return skills, provenance, stats


def load_preload(monster_ids):
    """Decode Client/PreLoadData.bin (CP949, 26 lines) -> per-map preload monster lists.

    Only the 15 #MAPNUM lines become table rows: (map_id, monster_count, [monster_id, ...]).
    The #MAPEFFECT line and the 10 #EFFECT lines are returned in stats and recorded in the
    schema ledger only (named evidence; they are not table columns).
    """
    path = os.path.join(RESOURCE, PRELOAD_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (PRELOAD_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode("cp949")
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict CP949: %s" % (PRELOAD_SOURCE, exc))
    lines = text.splitlines()
    if len(lines) != PRELOAD_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (PRELOAD_SOURCE, len(lines), PRELOAD_SOURCE_LINES))
    maps = []
    seen = set()
    map_effects = []
    global_effects = []
    for index, line in enumerate(lines):
        if line.startswith("#MAPNUM\t"):
            parts = line.split("\t")
            while parts and parts[-1] == "":
                parts.pop()
            if len(parts) < 5:
                raise TableError("%s: line %d #MAPNUM has too few fields"
                                 % (PRELOAD_SOURCE, index + 1))
            map_id = int(parts[1])
            count = int(parts[2])
            values = [int(value) for value in parts[3:]]
            if len(values) != count:
                raise TableError("%s: map %d lists %d ids but count says %d"
                                 % (PRELOAD_SOURCE, map_id, len(values), count))
            if map_id in seen:
                raise TableError("%s: duplicate #MAPNUM map %d" % (PRELOAD_SOURCE, map_id))
            seen.add(map_id)
            for value in values:
                if value not in monster_ids:
                    raise TableError("%s: map %d references monster %d not in MonsterList"
                                     % (PRELOAD_SOURCE, map_id, value))
            maps.append((map_id, count, values))
        elif line.startswith("#MAPEFFECT\t"):
            parts = line.split("\t")
            while parts and parts[-1] == "":
                parts.pop()
            if len(parts) < 4:
                raise TableError("%s: line %d #MAPEFFECT has too few fields"
                                 % (PRELOAD_SOURCE, index + 1))
            map_effects.append({"map_id": int(parts[1]), "count": int(parts[2]),
                                "effects": parts[3:]})
        elif line.startswith("#EFFECT"):
            body = line[len("#EFFECT"):]
            if ";" not in body:
                raise TableError("%s: line %d #EFFECT has no comment"
                                 % (PRELOAD_SOURCE, index + 1))
            left, comment = body.split(";", 1)
            effect_file = left.strip()
            if not effect_file.endswith(".chx"):
                raise TableError("%s: line %d #EFFECT file %r is not .chx"
                                 % (PRELOAD_SOURCE, index + 1, effect_file))
            global_effects.append({"file": effect_file, "comment": comment.strip()})
        else:
            raise TableError("%s: line %d has an unknown tag: %r"
                             % (PRELOAD_SOURCE, index + 1, line[:20]))
    if len(maps) != PRELOAD_ROWS:
        raise TableError("%s: %d #MAPNUM rows != %d"
                         % (PRELOAD_SOURCE, len(maps), PRELOAD_ROWS))
    if (len(map_effects) != 1 or map_effects[0]["map_id"] != PRELOAD_MAP_EFFECT_MAP
            or map_effects[0]["count"] != PRELOAD_MAP_EFFECT_COUNT
            or len(map_effects[0]["effects"]) != PRELOAD_MAP_EFFECT_COUNT):
        raise TableError("%s: unexpected #MAPEFFECT rows: %r" % (PRELOAD_SOURCE, map_effects))
    if len(global_effects) != PRELOAD_GLOBAL_EFFECTS:
        raise TableError("%s: %d #EFFECT rows != %d"
                         % (PRELOAD_SOURCE, len(global_effects), PRELOAD_GLOBAL_EFFECTS))
    maps.sort(key=lambda item: item[0])
    map_ids = [item[0] for item in maps]
    if min(map_ids) != PRELOAD_MAP_ID_MIN or max(map_ids) != PRELOAD_MAP_ID_MAX:
        raise TableError("%s: map id range %d..%d != %d..%d"
                         % (PRELOAD_SOURCE, min(map_ids), max(map_ids),
                            PRELOAD_MAP_ID_MIN, PRELOAD_MAP_ID_MAX))
    values = [value for item in maps for value in item[2]]
    if len(values) != PRELOAD_VALUE_TOTAL or len(set(values)) != PRELOAD_VALUE_DISTINCT:
        raise TableError("%s: %d monster values / %d distinct != %d / %d"
                         % (PRELOAD_SOURCE, len(values), len(set(values)),
                            PRELOAD_VALUE_TOTAL, PRELOAD_VALUE_DISTINCT))
    if min(values) != PRELOAD_VALUE_MIN or max(values) != PRELOAD_VALUE_MAX:
        raise TableError("%s: monster value range %d..%d != %d..%d"
                         % (PRELOAD_SOURCE, min(values), max(values),
                            PRELOAD_VALUE_MIN, PRELOAD_VALUE_MAX))
    provenance = {
        "source": PRELOAD_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": "cp949",
    }
    stats = {
        "map_effects": map_effects,
        "global_effects": global_effects,
        "source_lines": {"mapnum": len(maps), "mapeffect": len(map_effects),
                         "effect": len(global_effects), "total": len(lines)},
        "value_total": len(values),
        "value_distinct": len(set(values)),
        "value_min": min(values),
        "value_max": max(values),
    }
    return maps, provenance, stats


def load_job_skill_list(skill_ids):
    """Decode Resource/JobSkillList.bin (AES-256-ECB zero key, UTF-8, 2 lines) -> keyword groups.

    Each line is "#KEYWORD<TAB>count<TAB>id<TAB>id...".  Returns
    [(keyword_with_hash, count, [skill_id, ...]), ...] in source order plus provenance and stats.
    The keyword meaning is NOT interpreted; only the literal keyword and its skill ids are kept.
    """
    path = os.path.join(STUDY, "client", JOB_SKILL_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (JOB_SKILL_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict UTF-8: %s" % (JOB_SKILL_SOURCE, exc))
    lines = text.splitlines()
    if len(lines) != JOB_SKILL_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (JOB_SKILL_SOURCE, len(lines), JOB_SKILL_SOURCE_LINES))
    groups = []
    seen_keywords = set()
    for index, line in enumerate(lines):
        parts = line.split("\t")
        while parts and parts[-1] == "":
            parts.pop()
        if len(parts) < 3:
            raise TableError("%s: line %d has too few fields" % (JOB_SKILL_SOURCE, index + 1))
        keyword = parts[0]
        if not keyword.startswith("#") or len(keyword) < 2:
            raise TableError("%s: line %d keyword %r is not #NAME"
                             % (JOB_SKILL_SOURCE, index + 1, keyword))
        if keyword in seen_keywords:
            raise TableError("%s: duplicate keyword %s" % (JOB_SKILL_SOURCE, keyword))
        seen_keywords.add(keyword)
        count = int(parts[1])
        values = [int(value) for value in parts[2:]]
        if len(values) != count:
            raise TableError("%s: %s lists %d ids but count says %d"
                             % (JOB_SKILL_SOURCE, keyword, len(values), count))
        if len(set(values)) != len(values):
            raise TableError("%s: %s has duplicate skill ids" % (JOB_SKILL_SOURCE, keyword))
        for value in values:
            if value not in skill_ids:
                raise TableError("%s: %s references skill %d not in SkillList"
                                 % (JOB_SKILL_SOURCE, keyword, value))
        groups.append((keyword, count, values))
    if len(groups) != JOB_SKILL_ROWS:
        raise TableError("%s: %d rows != %d"
                         % (JOB_SKILL_SOURCE, len(groups), JOB_SKILL_ROWS))
    if tuple(item[0] for item in groups) != JOB_SKILL_KEYWORDS:
        raise TableError("%s: keywords %r != %r"
                         % (JOB_SKILL_SOURCE, tuple(item[0] for item in groups), JOB_SKILL_KEYWORDS))
    if any(count != JOB_SKILL_COUNT_PER_ROW for _, count, _ in groups):
        raise TableError("%s: a row count is not %d"
                         % (JOB_SKILL_SOURCE, JOB_SKILL_COUNT_PER_ROW))
    values = [value for _, _, row_values in groups for value in row_values]
    if len(values) != JOB_SKILL_VALUE_TOTAL or len(set(values)) != JOB_SKILL_VALUE_DISTINCT:
        raise TableError("%s: %d skill values / %d distinct != %d / %d"
                         % (JOB_SKILL_SOURCE, len(values), len(set(values)),
                            JOB_SKILL_VALUE_TOTAL, JOB_SKILL_VALUE_DISTINCT))
    if min(values) != JOB_SKILL_VALUE_MIN or max(values) != JOB_SKILL_VALUE_MAX:
        raise TableError("%s: skill id range %d..%d != %d..%d"
                         % (JOB_SKILL_SOURCE, min(values), max(values),
                            JOB_SKILL_VALUE_MIN, JOB_SKILL_VALUE_MAX))
    provenance = {
        "source": JOB_SKILL_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": "utf-8",
    }
    stats = {
        "value_total": len(values),
        "value_distinct": len(set(values)),
        "value_min": min(values),
        "value_max": max(values),
    }
    return groups, provenance, stats


def load_titan_rule():
    """Decode Resource/TitanRule.bin (simple CMHFile 20040308, UTF-8, 14 lines) -> rules.

    Each line is "#NAME<TAB>integer".  Returns [(rule_name_with_hash, value), ...] in source
    order plus provenance and stats.  The rule meaning is NOT interpreted.
    """
    path = os.path.join(STUDY, "client", TITAN_RULE_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (TITAN_RULE_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict UTF-8: %s" % (TITAN_RULE_SOURCE, exc))
    lines = text.splitlines()
    if len(lines) != TITAN_RULE_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (TITAN_RULE_SOURCE, len(lines), TITAN_RULE_SOURCE_LINES))
    rules = []
    seen = set()
    for index, line in enumerate(lines):
        parts = line.split("\t")
        while parts and parts[-1] == "":
            parts.pop()
        if len(parts) != 2:
            raise TableError("%s: line %d has %d fields, expected 2"
                             % (TITAN_RULE_SOURCE, index + 1, len(parts)))
        name = parts[0]
        if (not name.startswith("#") or len(name) < 2
                or not all(ch == "_" or ch.isupper() or ch.isdigit() for ch in name[1:])):
            raise TableError("%s: line %d rule name %r is not #UPPER_SNAKE"
                             % (TITAN_RULE_SOURCE, index + 1, name))
        if name in seen:
            raise TableError("%s: duplicate rule %s" % (TITAN_RULE_SOURCE, name))
        seen.add(name)
        try:
            value = int(parts[1])
        except ValueError:
            raise TableError("%s: line %d value %r is not an integer"
                             % (TITAN_RULE_SOURCE, index + 1, parts[1]))
        rules.append((name, value))
    if len(rules) != TITAN_RULE_ROWS:
        raise TableError("%s: %d rows != %d" % (TITAN_RULE_SOURCE, len(rules), TITAN_RULE_ROWS))
    if tuple(item[0] for item in rules) != TITAN_RULE_NAMES:
        raise TableError("%s: rule names %r != expected tuple"
                         % (TITAN_RULE_SOURCE, tuple(item[0] for item in rules)))
    values = [value for _, value in rules]
    if len(set(values)) != TITAN_RULE_VALUE_DISTINCT:
        raise TableError("%s: %d distinct values != %d"
                         % (TITAN_RULE_SOURCE, len(set(values)), TITAN_RULE_VALUE_DISTINCT))
    if min(values) != TITAN_RULE_VALUE_MIN or max(values) != TITAN_RULE_VALUE_MAX:
        raise TableError("%s: value range %d..%d != %d..%d"
                         % (TITAN_RULE_SOURCE, min(values), max(values),
                            TITAN_RULE_VALUE_MIN, TITAN_RULE_VALUE_MAX))
    provenance = {
        "source": TITAN_RULE_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": "utf-8",
    }
    stats = {
        "value_total": len(values),
        "value_distinct": len(set(values)),
        "value_min": min(values),
        "value_max": max(values),
    }
    return rules, provenance, stats


def load_item_rare_option_info():
    """Decode Resource/Item_RareOptionInfo.bin -> rare option min/max matrix.

    The payload is strict UTF-8: 1 header line (39 tokens: "@KIND" + 19 (Min, STAT) pairs),
    3 '@' group rows and 14 '#KIND' rows of 38 integers (pairs of Min, Max per stat).  Returns
    [(kind_with_hash, section, (38 ints...)), ...] in source order plus provenance and stats.
    The stat meanings are NOT interpreted.
    """
    path = os.path.join(STUDY, "client", ITEM_RARE_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (ITEM_RARE_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict UTF-8: %s" % (ITEM_RARE_SOURCE, exc))
    lines = text.splitlines()
    if len(lines) != ITEM_RARE_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (ITEM_RARE_SOURCE, len(lines), ITEM_RARE_SOURCE_LINES))
    header = tuple(token.strip() for token in lines[0].split("\t"))
    if header != ITEM_RARE_HEADER_TOKENS:
        raise TableError("%s: header tokens %r != expected 39-column header"
                         % (ITEM_RARE_SOURCE, header))
    rows = []
    seen_kinds = set()
    seen_sections = []
    for line_index, line in enumerate(lines[1:], start=2):
        parts = [part.strip() for part in line.split("\t")]
        while parts and parts[-1] == "":
            parts.pop()
        if len(parts) == 1 and parts[0] in ITEM_RARE_SECTIONS:
            if not seen_sections or seen_sections[-1] != parts[0]:
                seen_sections.append(parts[0])
            continue
        if not parts or not parts[0].startswith("#"):
            raise TableError("%s: line %d is neither an @group nor a #KIND row: %r"
                             % (ITEM_RARE_SOURCE, line_index, line[:80]))
        if not seen_sections:
            raise TableError("%s: line %d %s appears before any @group row"
                             % (ITEM_RARE_SOURCE, line_index, parts[0]))
        kind = parts[0]
        if kind in seen_kinds:
            raise TableError("%s: duplicate kind %s" % (ITEM_RARE_SOURCE, kind))
        seen_kinds.add(kind)
        if len(parts) != ITEM_RARE_COLUMNS:
            raise TableError("%s: line %d kind %s has %d fields, expected %d"
                             % (ITEM_RARE_SOURCE, line_index, kind, len(parts),
                                ITEM_RARE_COLUMNS))
        values = []
        for field_index, raw in enumerate(parts[1:], start=1):
            try:
                values.append(int(raw))
            except ValueError:
                raise TableError("%s: line %d kind %s value column %d %r is not an integer"
                                 % (ITEM_RARE_SOURCE, line_index, kind, field_index, raw))
        rows.append((kind, seen_sections[-1], tuple(values)))
    if tuple(kind for kind, _, _ in rows) != ITEM_RARE_KINDS:
        raise TableError("%s: kinds %r != expected tuple"
                         % (ITEM_RARE_SOURCE, tuple(kind for kind, _, _ in rows)))
    if tuple(seen_sections) != ITEM_RARE_SECTIONS:
        raise TableError("%s: sections %r != expected tuple"
                         % (ITEM_RARE_SOURCE, tuple(seen_sections)))
    flat = [value for _, _, values in rows for value in values]
    if len(flat) != ITEM_RARE_VALUE_TOTAL:
        raise TableError("%s: %d values != %d"
                         % (ITEM_RARE_SOURCE, len(flat), ITEM_RARE_VALUE_TOTAL))
    if len(set(flat)) != ITEM_RARE_VALUE_DISTINCT:
        raise TableError("%s: %d distinct values != %d"
                         % (ITEM_RARE_SOURCE, len(set(flat)), ITEM_RARE_VALUE_DISTINCT))
    if min(flat) != ITEM_RARE_VALUE_MIN or max(flat) != ITEM_RARE_VALUE_MAX:
        raise TableError("%s: value range %d..%d != %d..%d"
                         % (ITEM_RARE_SOURCE, min(flat), max(flat),
                            ITEM_RARE_VALUE_MIN, ITEM_RARE_VALUE_MAX))
    provenance = {
        "source": ITEM_RARE_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": "utf-8",
    }
    stats = {
        "value_total": len(flat),
        "value_distinct": len(set(flat)),
        "value_min": min(flat),
        "value_max": max(flat),
    }
    return rows, provenance, stats


def load_skill_tree(skill_names):
    """Decode Resource/skillTree.bin (simple CMHFile 20040308, CP949, 30 lines x 6 fields).

    Each line is "<korean tree name><TAB><skill id><TAB><true skill id><TAB>0<TAB>0<TAB>0".
    Returns [(tree_name, skill_id, true_skill_id), ...] in source order plus provenance and
    stats.  skill_names maps SkillId -> DisplayName from SkillList.bin; every row must satisfy
    DisplayName(true id) == U+771F + DisplayName(skill id).  The korean tree name is kept
    literally and its meaning is NOT interpreted.
    """
    path = os.path.join(STUDY, "client", SKILL_TREE_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (SKILL_TREE_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(SKILL_TREE_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (SKILL_TREE_SOURCE, SKILL_TREE_ENCODING, exc))
    lines = text.splitlines()
    if len(lines) != SKILL_TREE_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (SKILL_TREE_SOURCE, len(lines), SKILL_TREE_SOURCE_LINES))
    rows = []
    seen_names = set()
    for index, line in enumerate(lines):
        parts = line.split("\t")
        if len(parts) != SKILL_TREE_SOURCE_FIELDS:
            raise TableError("%s: line %d has %d fields, expected %d"
                             % (SKILL_TREE_SOURCE, index + 1, len(parts),
                                SKILL_TREE_SOURCE_FIELDS))
        name = parts[0]
        if not name or name != name.strip():
            raise TableError("%s: line %d tree name is empty or has outer blanks"
                             % (SKILL_TREE_SOURCE, index + 1))
        if any(not (0xAC00 <= ord(ch) <= 0xD7A3) for ch in name):
            raise TableError("%s: line %d tree name has a non-hangul character"
                             % (SKILL_TREE_SOURCE, index + 1))
        if name in seen_names:
            raise TableError("%s: line %d duplicates an earlier tree name"
                             % (SKILL_TREE_SOURCE, index + 1))
        seen_names.add(name)
        trailing = tuple(parts[3:])
        if trailing != ("0",) * SKILL_TREE_TRAILING_ZEROS:
            raise TableError("%s: line %d trailing fields %r are not all '0'"
                             % (SKILL_TREE_SOURCE, index + 1, trailing))
        try:
            skill_id = int(parts[1])
            true_skill_id = int(parts[2])
        except ValueError:
            raise TableError("%s: line %d skill ids are not integers"
                             % (SKILL_TREE_SOURCE, index + 1))
        rows.append((name, skill_id, true_skill_id))
    if len(rows) != SKILL_TREE_ROWS:
        raise TableError("%s: %d rows != %d" % (SKILL_TREE_SOURCE, len(rows), SKILL_TREE_ROWS))
    if tuple(row[1] for row in rows) != SKILL_TREE_SKILL_IDS:
        raise TableError("%s: skill id column %r != expected tuple"
                         % (SKILL_TREE_SOURCE, tuple(row[1] for row in rows)))
    if tuple(row[2] for row in rows) != SKILL_TREE_TRUE_IDS:
        raise TableError("%s: true skill id column %r != expected tuple"
                         % (SKILL_TREE_SOURCE, tuple(row[2] for row in rows)))
    pair_rows = 0
    for _, skill_id, true_skill_id in rows:
        for value in (skill_id, true_skill_id):
            if value not in skill_names:
                raise TableError("%s: skill %d does not resolve in SkillList"
                                 % (SKILL_TREE_SOURCE, value))
        if skill_names[true_skill_id] != SKILL_TREE_TRUE_PREFIX + skill_names[skill_id]:
            raise TableError("%s: skill %d -> %d does not match the SkillList U+771F prefix rule"
                             % (SKILL_TREE_SOURCE, skill_id, true_skill_id))
        pair_rows += 1
    skill_ids = [row[1] for row in rows]
    true_ids = [row[2] for row in rows]
    if (min(skill_ids) != SKILL_TREE_SKILL_ID_MIN or max(skill_ids) != SKILL_TREE_SKILL_ID_MAX
            or min(true_ids) != SKILL_TREE_TRUE_ID_MIN
            or max(true_ids) != SKILL_TREE_TRUE_ID_MAX):
        raise TableError("%s: id ranges %d..%d / %d..%d != %d..%d / %d..%d"
                         % (SKILL_TREE_SOURCE, min(skill_ids), max(skill_ids),
                            min(true_ids), max(true_ids), SKILL_TREE_SKILL_ID_MIN,
                            SKILL_TREE_SKILL_ID_MAX, SKILL_TREE_TRUE_ID_MIN,
                            SKILL_TREE_TRUE_ID_MAX))
    if set(skill_ids) & set(true_ids):
        raise TableError("%s: a skill id appears in both id columns" % SKILL_TREE_SOURCE)
    provenance = {
        "source": SKILL_TREE_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": SKILL_TREE_ENCODING,
    }
    stats = {
        "pair_rule_rows": pair_rows,
        "resolved_total": 2 * len(rows),
    }
    return rows, provenance, stats


def load_deal_cash_item(item_names):
    """Decode Resource/DealCashItem_N.bin (CMHFile 20230131 AES zero key, GBK, 402 lines).

    Line 1 is a comment header, line 2 is a blank tab-only separator, then 11 blocks of
    "#TAB<TAB>index<TAB>name" / zero or more "#CASHITEM" rows / "#TAB_END" separated by a blank
    tab-only line.  Each #CASHITEM row has 13 tab fields:
    #CASHITEM, CashID, pos, ItemIdx, Count, Name(Line1), Name(Line2), CashPrice, CouponPrice,
    OriginalPrice, BuyRight, LimitKind, LimitCount.
    Returns [(cash_id, tab_index, tab_name, pos, item_idx, count, name1, name2, cash_price,
    coupon_price, original_price, buy_right, limit_kind, limit_count), ...] in source order plus
    provenance and stats.  item_names maps ItemId -> DisplayName from ItemList.bin; every ItemIdx
    must resolve, and the name/price/limit relations are measured, not assumed.
    """
    path = os.path.join(STUDY, "client", DEAL_CASH_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (DEAL_CASH_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(DEAL_CASH_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (DEAL_CASH_SOURCE, DEAL_CASH_ENCODING, exc))
    lines = text.splitlines()
    if len(lines) != DEAL_CASH_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (DEAL_CASH_SOURCE, len(lines), DEAL_CASH_SOURCE_LINES))
    header = tuple(lines[0].split("\t"))
    if header != DEAL_CASH_HEADER_TOKENS:
        raise TableError("%s: header tokens %r != %r"
                         % (DEAL_CASH_SOURCE, header, DEAL_CASH_HEADER_TOKENS))
    if lines[1].strip() != "":
        raise TableError("%s: line 2 is not the expected blank separator" % DEAL_CASH_SOURCE)
    rows = []
    tabs = []
    current_tab = None
    expected_tab = 0
    state = "expect_tab"
    for index in range(2, len(lines)):
        number = index + 1
        line = lines[index]
        parts = line.split("\t")
        tag = parts[0]
        if tag == "#TAB":
            if state != "expect_tab":
                raise TableError("%s: line %d #TAB is out of place" % (DEAL_CASH_SOURCE, number))
            if len(parts) != DEAL_CASH_SOURCE_FIELDS:
                raise TableError("%s: line %d #TAB has %d fields, expected %d"
                                 % (DEAL_CASH_SOURCE, number, len(parts), DEAL_CASH_SOURCE_FIELDS))
            if parts[1] != str(expected_tab):
                raise TableError("%s: line %d tab index %r != %d"
                                 % (DEAL_CASH_SOURCE, number, parts[1], expected_tab))
            if parts[2] != DEAL_CASH_TAB_NAMES[expected_tab]:
                raise TableError("%s: line %d tab name %r != %r"
                                 % (DEAL_CASH_SOURCE, number, parts[2],
                                    DEAL_CASH_TAB_NAMES[expected_tab]))
            if tuple(parts[3:]) != ("",) * (DEAL_CASH_SOURCE_FIELDS - 3):
                raise TableError("%s: line %d #TAB trailing fields are not all empty"
                                 % (DEAL_CASH_SOURCE, number))
            current_tab = {"index": expected_tab, "name": parts[2], "rows": []}
            expected_tab += 1
            state = "in_tab"
        elif tag == "#CASHITEM":
            if state != "in_tab" or current_tab is None:
                raise TableError("%s: line %d #CASHITEM is out of place"
                                 % (DEAL_CASH_SOURCE, number))
            if len(parts) != DEAL_CASH_SOURCE_FIELDS:
                raise TableError("%s: line %d #CASHITEM has %d fields, expected %d"
                                 % (DEAL_CASH_SOURCE, number, len(parts),
                                    DEAL_CASH_SOURCE_FIELDS))
            try:
                cash_id = int(parts[1])
                pos = int(parts[2])
                item_idx = int(parts[3])
                count = int(parts[4])
                cash_price = int(parts[7])
                coupon_price = int(parts[8])
                original_price = int(parts[9])
                buy_right = int(parts[10])
                limit_kind = int(parts[11])
                limit_count = int(parts[12])
            except ValueError:
                raise TableError("%s: line %d has a non-integer numeric field"
                                 % (DEAL_CASH_SOURCE, number))
            if not parts[5] or not parts[6]:
                raise TableError("%s: line %d has an empty name field"
                                 % (DEAL_CASH_SOURCE, number))
            row = (cash_id, current_tab["index"], current_tab["name"], pos, item_idx, count,
                   parts[5], parts[6], cash_price, coupon_price, original_price, buy_right,
                   limit_kind, limit_count)
            rows.append(row)
            current_tab["rows"].append(row)
        elif tag == "#TAB_END":
            if state != "in_tab" or current_tab is None:
                raise TableError("%s: line %d #TAB_END is out of place"
                                 % (DEAL_CASH_SOURCE, number))
            padded_end = (len(parts) == DEAL_CASH_SOURCE_FIELDS
                          and tuple(parts[1:]) == ("",) * (DEAL_CASH_SOURCE_FIELDS - 1))
            bare_end = len(parts) == 1
            if not (padded_end or bare_end):
                raise TableError("%s: line %d #TAB_END is malformed (expected a bare tag or "
                                 "13 fields with empty trailing fields)"
                                 % (DEAL_CASH_SOURCE, number))
            if not current_tab["rows"]:
                raise TableError("%s: line %d #TAB_END closes an empty tab"
                                 % (DEAL_CASH_SOURCE, number))
            tabs.append(current_tab)
            current_tab = None
            state = "expect_blank"
        elif line.strip() == "":
            if state != "expect_blank":
                raise TableError("%s: line %d blank separator is out of place"
                                 % (DEAL_CASH_SOURCE, number))
            state = "expect_tab"
        else:
            raise TableError("%s: line %d has an unknown tag %r"
                             % (DEAL_CASH_SOURCE, number, tag[:24]))
    if state != "expect_blank" or expected_tab != DEAL_CASH_TABS:
        raise TableError("%s: saw %d tab blocks, expected %d (final state %s)"
                         % (DEAL_CASH_SOURCE, expected_tab, DEAL_CASH_TABS, state))
    if len(tabs) != DEAL_CASH_TABS:
        raise TableError("%s: %d closed tabs != %d"
                         % (DEAL_CASH_SOURCE, len(tabs), DEAL_CASH_TABS))
    if len(rows) != DEAL_CASH_ROWS:
        raise TableError("%s: %d #CASHITEM rows != %d"
                         % (DEAL_CASH_SOURCE, len(rows), DEAL_CASH_ROWS))
    for tab_index, tab in enumerate(tabs):
        tab_positions = [row[3] for row in tab["rows"]]
        if len(tab_positions) != DEAL_CASH_TAB_ROWS[tab_index]:
            raise TableError("%s: tab %d (%s) has %d rows != %d"
                             % (DEAL_CASH_SOURCE, tab_index, tab["name"], len(tab_positions),
                                DEAL_CASH_TAB_ROWS[tab_index]))
        if len(set(tab_positions)) != len(tab_positions):
            raise TableError("%s: tab %d (%s) has duplicate pos values"
                             % (DEAL_CASH_SOURCE, tab_index, tab["name"]))
        if min(tab_positions) != 0 or max(tab_positions) != DEAL_CASH_TAB_POS_MAX[tab_index]:
            raise TableError("%s: tab %d (%s) pos range %d..%d != 0..%d"
                             % (DEAL_CASH_SOURCE, tab_index, tab["name"], min(tab_positions),
                                max(tab_positions), DEAL_CASH_TAB_POS_MAX[tab_index]))
        if max(tab_positions) > DEAL_CASH_POS_DECLARED_MAX:
            raise TableError("%s: tab %d (%s) pos %d exceeds the declared maximum %d"
                             % (DEAL_CASH_SOURCE, tab_index, tab["name"], max(tab_positions),
                                DEAL_CASH_POS_DECLARED_MAX))
    cash_ids = [row[0] for row in rows]
    if len(set(cash_ids)) != DEAL_CASH_ROWS:
        raise TableError("%s: CashID column does not hold %d distinct values"
                         % (DEAL_CASH_SOURCE, DEAL_CASH_ROWS))
    if min(cash_ids) != DEAL_CASH_CASH_ID_MIN or max(cash_ids) != DEAL_CASH_CASH_ID_MAX:
        raise TableError("%s: CashID range %d..%d != %d..%d"
                         % (DEAL_CASH_SOURCE, min(cash_ids), max(cash_ids),
                            DEAL_CASH_CASH_ID_MIN, DEAL_CASH_CASH_ID_MAX))
    missing_items = sorted(set(row[4] for row in rows) - set(item_names.keys()))
    if missing_items:
        raise TableError("%s: ItemIdx values do not resolve in ItemList: %s"
                         % (DEAL_CASH_SOURCE, missing_items[:10]))
    histogram = {}
    for row in rows:
        histogram[row[5]] = histogram.get(row[5], 0) + 1
    if histogram != DEAL_CASH_COUNT_HISTOGRAM:
        raise TableError("%s: Count histogram %r != %r"
                         % (DEAL_CASH_SOURCE, sorted(histogram.items()),
                            sorted(DEAL_CASH_COUNT_HISTOGRAM.items())))
    cash_price_rows = 0
    coupon_price_rows = 0
    limit_zero_pairs = 0
    limit_nonzero_pairs = 0
    for row in rows:
        cash_price = row[8]
        coupon_price = row[9]
        if (cash_price > 0) == (coupon_price > 0):
            raise TableError("%s: CashID %d does not have exactly one positive price"
                             % (DEAL_CASH_SOURCE, row[0]))
        if cash_price > 0:
            cash_price_rows += 1
            if str(row[0])[0] != "1":
                raise TableError("%s: CashID %d has CashPrice>0 but does not start with 1"
                                 % (DEAL_CASH_SOURCE, row[0]))
        if coupon_price > 0:
            coupon_price_rows += 1
            if str(row[0])[0] != "2":
                raise TableError("%s: CashID %d has CouponPrice>0 but does not start with 2"
                                 % (DEAL_CASH_SOURCE, row[0]))
        if row[10] != 0 or row[11] != 0:
            raise TableError("%s: CashID %d has a nonzero OriginalPrice/BuyRight"
                             % (DEAL_CASH_SOURCE, row[0]))
        if (row[12] == 0) != (row[13] == 0):
            raise TableError("%s: CashID %d has LimitKind/LimitCount zero disagreeing"
                             % (DEAL_CASH_SOURCE, row[0]))
        if row[12] == 0:
            limit_zero_pairs += 1
        else:
            limit_nonzero_pairs += 1
        if row[12] not in DEAL_CASH_LIMIT_KINDS:
            raise TableError("%s: CashID %d has LimitKind %d outside %r"
                             % (DEAL_CASH_SOURCE, row[0], row[12], DEAL_CASH_LIMIT_KINDS))
    name1_equal = 0
    name1_name2_equal = 0
    name1_optional_equal = 0
    name1_prefix_rows = 0
    name1_optional_startswith_rows = 0
    name2_none_rows = 0
    for row in rows:
        item_name = item_names[row[4]]
        name1 = row[6]
        name2 = row[7]
        if name2 == "NONE":
            name2_none_rows += 1
        if name1 == item_name:
            name1_equal += 1
        if name1 + name2 == item_name:
            name1_name2_equal += 1
        optional = "" if name2 == "NONE" else name2
        if name1 + optional == item_name:
            name1_optional_equal += 1
        if item_name.startswith(name1):
            name1_prefix_rows += 1
        if (name1 + optional).startswith(item_name):
            name1_optional_startswith_rows += 1
    if name1_prefix_rows != DEAL_CASH_ROWS or name1_optional_startswith_rows != DEAL_CASH_ROWS:
        raise TableError("%s: name prefix rule holds on %d/%d rows (expected %d/%d)"
                         % (DEAL_CASH_SOURCE, name1_prefix_rows,
                            name1_optional_startswith_rows, DEAL_CASH_ROWS, DEAL_CASH_ROWS))
    if (name1_equal, name1_name2_equal, name1_optional_equal, name2_none_rows) != (65, 292, 331, 39):
        raise TableError("%s: name equality counts %d/%d/%d/%d != 65/292/331/39"
                         % (DEAL_CASH_SOURCE, name1_equal, name1_name2_equal,
                            name1_optional_equal, name2_none_rows))
    provenance = {
        "source": DEAL_CASH_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": DEAL_CASH_ENCODING,
    }
    stats = {
        "item_refs_total": len(rows),
        "item_refs_resolved": len(rows),
        "item_distinct": len(set(row[4] for row in rows)),
        "cash_price_rows": cash_price_rows,
        "coupon_price_rows": coupon_price_rows,
        "limit_zero_pairs": limit_zero_pairs,
        "limit_nonzero_pairs": limit_nonzero_pairs,
        "name1_equal_item_rows": name1_equal,
        "name1_name2_equal_item_rows": name1_name2_equal,
        "name1_optional_name2_equal_item_rows": name1_optional_equal,
        "name1_prefix_rows": name1_prefix_rows,
        "name1_optional_name2_startswith_rows": name1_optional_startswith_rows,
        "name2_none_rows": name2_none_rows,
    }
    return rows, provenance, stats


def _load_titan_parts_kind_columns():
    path = os.path.join(STUDY, "client", TITAN_UPGRADE_PARTS_KIND_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s"
                         % (TITAN_UPGRADE_PARTS_KIND_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict utf-8: %s" % (TITAN_UPGRADE_PARTS_KIND_SOURCE, exc))
    return text.splitlines(), {
        "source": TITAN_UPGRADE_PARTS_KIND_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": "utf-8",
        "column_index_0_based": 2,
    }


def load_titan_upgrade_info(item_names):
    """Decode Resource/TitanUpgradeInfo.bin (CMHFile 20040308 simple, strict UTF-8, 55 lines).

    Each line has 12 tab fields: UpgradeId, NextItemId, UpgradeCost, MaterialCount,
    Material1Id, Material1Qty, Material2Id, Material2Qty, Material3Id, Material3Qty,
    Material4Id, Material4Qty.  Terminal rows (NextItemId == 0) leave fields 4..11 empty.
    Returns [(upgrade_id, next_item_id, upgrade_cost, material_count, material1_id,
    material1_qty, material2_id, material2_qty, material3_id, material3_qty, material4_id,
    material4_qty), ...] in source order plus provenance and stats.  item_names maps
    ItemId -> DisplayName from ItemList.bin; refs are measured, not assumed.
    """
    path = os.path.join(STUDY, "client", TITAN_UPGRADE_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (TITAN_UPGRADE_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(TITAN_UPGRADE_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (TITAN_UPGRADE_SOURCE, TITAN_UPGRADE_ENCODING, exc))
    lines = text.splitlines()
    if len(lines) != TITAN_UPGRADE_ROWS:
        raise TableError("%s: %d lines != %d"
                         % (TITAN_UPGRADE_SOURCE, len(lines), TITAN_UPGRADE_ROWS))
    rows = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != TITAN_UPGRADE_SOURCE_FIELDS:
            raise TableError("%s: line %d has %d fields, expected %d"
                             % (TITAN_UPGRADE_SOURCE, number, len(parts),
                                TITAN_UPGRADE_SOURCE_FIELDS))
        try:
            values = [int(part) if part != "" else 0 for part in parts]
        except ValueError:
            raise TableError("%s: line %d has a non-integer field"
                             % (TITAN_UPGRADE_SOURCE, number))
        if values[0] <= 0:
            raise TableError("%s: line %d has a non-positive UpgradeId"
                             % (TITAN_UPGRADE_SOURCE, number))
        if values[1] == 0:
            if parts[4:] != [""] * 8:
                raise TableError("%s: line %d ends the chain but its last 8 fields are not empty"
                                 % (TITAN_UPGRADE_SOURCE, number))
            if values[2] != 0 or values[3] != 0:
                raise TableError("%s: line %d ends the chain with a nonzero cost/count"
                                 % (TITAN_UPGRADE_SOURCE, number))
        else:
            if "" in parts:
                raise TableError("%s: line %d is not terminal but has an empty field"
                                 % (TITAN_UPGRADE_SOURCE, number))
            if values[3] != 4:
                raise TableError("%s: line %d non-terminal MaterialCount %d != 4"
                                 % (TITAN_UPGRADE_SOURCE, number, values[3]))
            if any(values[k] <= 0 for k in (4, 6, 8, 10)):
                raise TableError("%s: line %d has a non-positive material id"
                                 % (TITAN_UPGRADE_SOURCE, number))
            if len(set(values[k] for k in (5, 7, 9, 11))) != 1:
                raise TableError("%s: line %d material quantities differ"
                                 % (TITAN_UPGRADE_SOURCE, number))
        rows.append((values[0], values[1], values[2], values[3], values[4], values[5],
                     values[6], values[7], values[8], values[9], values[10], values[11]))
    ids = set(row[0] for row in rows)
    if len(rows) != TITAN_UPGRADE_ROWS or len(ids) != TITAN_UPGRADE_ROWS:
        raise TableError("%s: %d rows but %d distinct UpgradeId (expected %d)"
                         % (TITAN_UPGRADE_SOURCE, len(rows), len(ids), TITAN_UPGRADE_ROWS))
    if min(ids) != TITAN_UPGRADE_ID_MIN or max(ids) != TITAN_UPGRADE_ID_MAX:
        raise TableError("%s: UpgradeId range %d..%d != %d..%d"
                         % (TITAN_UPGRADE_SOURCE, min(ids), max(ids),
                            TITAN_UPGRADE_ID_MIN, TITAN_UPGRADE_ID_MAX))
    next_ids = [row[1] for row in rows if row[1] != 0]
    terminal_rows = len(rows) - len(next_ids)
    if (len(next_ids) != TITAN_UPGRADE_NONTERMINAL_ROWS
            or terminal_rows != TITAN_UPGRADE_TERMINAL_ROWS):
        raise TableError("%s: %d non-terminal / %d terminal rows, expected %d / %d"
                         % (TITAN_UPGRADE_SOURCE, len(next_ids), terminal_rows,
                            TITAN_UPGRADE_NONTERMINAL_ROWS, TITAN_UPGRADE_TERMINAL_ROWS))
    if len(set(next_ids)) != len(next_ids):
        raise TableError("%s: two rows share the same NextItemId" % TITAN_UPGRADE_SOURCE)
    missing = [value for value in next_ids if value not in ids]
    if missing:
        raise TableError("%s: NextItemId not in UpgradeId: %r" % (TITAN_UPGRADE_SOURCE, missing))
    cost_histogram = {}
    qty_histogram = {}
    count_histogram = {}
    material_set_histogram = {}
    for row in rows:
        cost_histogram[row[2]] = cost_histogram.get(row[2], 0) + 1
        count_histogram[row[3]] = count_histogram.get(row[3], 0) + 1
        if row[1] != 0:
            qty_histogram[row[5]] = qty_histogram.get(row[5], 0) + 1
            material_set = (row[4], row[6], row[8], row[10])
        else:
            material_set = ()
        material_set_histogram[material_set] = material_set_histogram.get(material_set, 0) + 1
    if cost_histogram != TITAN_UPGRADE_COST_HISTOGRAM:
        raise TableError("%s: cost histogram %r != %r"
                         % (TITAN_UPGRADE_SOURCE, sorted(cost_histogram.items()),
                            sorted(TITAN_UPGRADE_COST_HISTOGRAM.items())))
    if qty_histogram != TITAN_UPGRADE_QTY_HISTOGRAM:
        raise TableError("%s: quantity histogram %r != %r"
                         % (TITAN_UPGRADE_SOURCE, sorted(qty_histogram.items()),
                            sorted(TITAN_UPGRADE_QTY_HISTOGRAM.items())))
    if count_histogram != TITAN_UPGRADE_MATERIAL_COUNT_HISTOGRAM:
        raise TableError("%s: material count histogram %r != %r"
                         % (TITAN_UPGRADE_SOURCE, sorted(count_histogram.items()),
                            sorted(TITAN_UPGRADE_MATERIAL_COUNT_HISTOGRAM.items())))
    expected_sets = dict((materials, count) for materials, count in TITAN_UPGRADE_MATERIAL_SETS)
    expected_sets[()] = TITAN_UPGRADE_TERMINAL_ROWS
    if material_set_histogram != expected_sets:
        raise TableError("%s: material sets do not match the measured groups"
                         % TITAN_UPGRADE_SOURCE)
    material_ids = set(row[k] for row in rows for k in (4, 6, 8, 10) if row[k] != 0)
    if tuple(sorted(material_ids)) != TITAN_UPGRADE_MATERIAL_IDS:
        raise TableError("%s: material ids %r != %r"
                         % (TITAN_UPGRADE_SOURCE, tuple(sorted(material_ids)),
                            TITAN_UPGRADE_MATERIAL_IDS))
    material_pairs = sum(1 for row in rows for k in (4, 6, 8, 10) if row[k] != 0)
    if material_pairs != TITAN_UPGRADE_MATERIAL_PAIRS:
        raise TableError("%s: material pairs %d != %d"
                         % (TITAN_UPGRADE_SOURCE, material_pairs, TITAN_UPGRADE_MATERIAL_PAIRS))
    item_ids = set(item_names)
    material_hits = sum(1 for value in material_ids if value in item_ids)
    if material_hits != len(TITAN_UPGRADE_MATERIAL_IDS):
        raise TableError("%s: material ids in ItemList %d/%d (expected %d/%d)"
                         % (TITAN_UPGRADE_SOURCE, material_hits, len(material_ids),
                            len(TITAN_UPGRADE_MATERIAL_IDS), len(TITAN_UPGRADE_MATERIAL_IDS)))
    next_map = dict((row[0], row[1]) for row in rows)
    next_set = set(next_ids)
    roots = sorted(value for value in ids if value not in next_set)
    if tuple(roots) != TITAN_UPGRADE_ROOTS:
        raise TableError("%s: roots %r != %r"
                         % (TITAN_UPGRADE_SOURCE, tuple(roots), TITAN_UPGRADE_ROOTS))
    chains = []
    visit_order = []
    for root in roots:
        chain = [root]
        node = root
        while next_map[node] != 0:
            node = next_map[node]
            chain.append(node)
        chains.append(chain)
        visit_order.extend(chain)
    if len(chains) != TITAN_UPGRADE_CHAINS:
        raise TableError("%s: %d chains != %d"
                         % (TITAN_UPGRADE_SOURCE, len(chains), TITAN_UPGRADE_CHAINS))
    if len(visit_order) != len(rows) or set(visit_order) != ids:
        raise TableError("%s: the chains do not cover all %d rows exactly once"
                         % (TITAN_UPGRADE_SOURCE, len(rows)))
    length_histogram = {}
    for chain in chains:
        length_histogram[len(chain)] = length_histogram.get(len(chain), 0) + 1
    if length_histogram != TITAN_UPGRADE_CHAIN_LENGTH_HISTOGRAM:
        raise TableError("%s: chain length histogram %r != %r"
                         % (TITAN_UPGRADE_SOURCE, sorted(length_histogram.items()),
                            sorted(TITAN_UPGRADE_CHAIN_LENGTH_HISTOGRAM.items())))
    parts_lines, parts_provenance = _load_titan_parts_kind_columns()
    parts_column = []
    for index, line in enumerate(parts_lines):
        parts = line.split("\t")
        if len(parts) != 3:
            raise TableError("%s: line %d has %d fields, expected 3"
                             % (TITAN_UPGRADE_PARTS_KIND_SOURCE, index + 1, len(parts)))
        parts_column.append(int(parts[2]))
    parts_distinct = tuple(sorted(set(parts_column)))
    if parts_distinct != TITAN_UPGRADE_ROOTS:
        raise TableError("%s: column 3 distinct ids %r != the 20 upgrade roots"
                         % (TITAN_UPGRADE_PARTS_KIND_SOURCE, parts_distinct))
    parts_provenance["rows"] = len(parts_lines)
    parts_provenance["distinct"] = len(parts_distinct)
    parts_provenance["equals_upgrade_roots"] = True
    provenance = {
        "source": TITAN_UPGRADE_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": TITAN_UPGRADE_ENCODING,
        "cross_reference": parts_provenance,
    }
    stats = {
        "chains": chains,
        "chain_length_histogram": dict((str(key), value)
                                       for key, value in length_histogram.items()),
        "upgrade_id_item_rows": sum(1 for value in ids if value in item_ids),
        "next_item_id_item_rows": sum(1 for value in next_ids if value in item_ids),
        "material_refs_total": material_pairs,
        "material_refs_resolved": sum(1 for row in rows for k in (4, 6, 8, 10)
                                      if row[k] in item_ids),
        "material_distinct": len(material_ids),
        "material_sets": [{"materials": list(materials), "rows": count}
                          for materials, count in TITAN_UPGRADE_MATERIAL_SETS],
        "cost_histogram": dict((str(key), value)
                               for key, value in sorted(cost_histogram.items())),
        "qty_histogram": dict((str(key), value)
                              for key, value in sorted(qty_histogram.items())),
    }
    return rows, provenance, stats


def load_titan_parts_kind(item_names):
    """Decode Resource/TitanPartsKind.bin (CMHFile 20040308 simple, strict UTF-8, 92 lines).

    Each line has 3 tab fields: ItemId (part item id), Kind (0..3), UpgradeRootId (one of the 20
    chain-root UpgradeId values of TitanUpgradeInfo.bin).  Returns [(item_id, kind,
    upgrade_root_id), ...] in source order plus provenance and stats.  item_names maps
    ItemId -> DisplayName from ItemList.bin; refs are measured, not assumed.
    """
    path = os.path.join(STUDY, "client", TITAN_PARTS_KIND_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s"
                         % (TITAN_PARTS_KIND_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(TITAN_PARTS_KIND_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (TITAN_PARTS_KIND_SOURCE, TITAN_PARTS_KIND_ENCODING, exc))
    if payload.endswith(b"\n") or payload.endswith(b"\r"):
        raise TableError("%s: unexpected trailing newline" % TITAN_PARTS_KIND_SOURCE)
    lines = text.splitlines()
    if len(lines) != TITAN_PARTS_KIND_ROWS:
        raise TableError("%s: %d lines != %d"
                         % (TITAN_PARTS_KIND_SOURCE, len(lines), TITAN_PARTS_KIND_ROWS))
    rows = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != TITAN_PARTS_KIND_SOURCE_FIELDS:
            raise TableError("%s: line %d has %d fields, expected %d"
                             % (TITAN_PARTS_KIND_SOURCE, number, len(parts),
                                TITAN_PARTS_KIND_SOURCE_FIELDS))
        try:
            values = [int(part) for part in parts]
        except ValueError:
            raise TableError("%s: line %d has a non-integer field"
                             % (TITAN_PARTS_KIND_SOURCE, number))
        if values[0] <= 0:
            raise TableError("%s: line %d has a non-positive ItemId"
                             % (TITAN_PARTS_KIND_SOURCE, number))
        rows.append((values[0], values[1], values[2]))
    ids = [row[0] for row in rows]
    if len(set(ids)) != TITAN_PARTS_KIND_ROWS:
        raise TableError("%s: %d rows but %d distinct ItemId (expected %d)"
                         % (TITAN_PARTS_KIND_SOURCE, len(rows), len(set(ids)),
                            TITAN_PARTS_KIND_ROWS))
    if ids != sorted(ids):
        raise TableError("%s: source order is not ascending by ItemId" % TITAN_PARTS_KIND_SOURCE)
    if min(ids) != TITAN_PARTS_KIND_ITEM_ID_MIN or max(ids) != TITAN_PARTS_KIND_ITEM_ID_MAX:
        raise TableError("%s: ItemId range %d..%d != %d..%d"
                         % (TITAN_PARTS_KIND_SOURCE, min(ids), max(ids),
                            TITAN_PARTS_KIND_ITEM_ID_MIN, TITAN_PARTS_KIND_ITEM_ID_MAX))
    kind_histogram = {}
    for row in rows:
        kind_histogram[row[1]] = kind_histogram.get(row[1], 0) + 1
    if kind_histogram != TITAN_PARTS_KIND_KIND_HISTOGRAM:
        raise TableError("%s: Kind histogram %r != %r"
                         % (TITAN_PARTS_KIND_SOURCE, sorted(kind_histogram.items()),
                            sorted(TITAN_PARTS_KIND_KIND_HISTOGRAM.items())))
    groups = {}
    for row in rows:
        groups.setdefault(row[2], []).append(row)
    roots = sorted(groups)
    if tuple(roots) != TITAN_UPGRADE_ROOTS:
        raise TableError("%s: UpgradeRootId distinct ids %r != the 20 upgrade roots"
                         % (TITAN_PARTS_KIND_SOURCE, tuple(roots)))
    if set(ids) & set(roots):
        raise TableError("%s: ItemId and UpgradeRootId sets overlap" % TITAN_PARTS_KIND_SOURCE)
    group_size_histogram = {}
    for root in roots:
        group = groups[root]
        size = len(group)
        group_size_histogram[size] = group_size_histogram.get(size, 0) + 1
        pattern = [index % 4 for index in range(size)]
        if [row[1] for row in group] != pattern:
            raise TableError("%s: group %d Kind sequence %r != %r"
                             % (TITAN_PARTS_KIND_SOURCE, root,
                                [row[1] for row in group], pattern))
    if group_size_histogram != TITAN_PARTS_KIND_GROUP_SIZE_HISTOGRAM:
        raise TableError("%s: group size histogram %r != %r"
                         % (TITAN_PARTS_KIND_SOURCE, sorted(group_size_histogram.items()),
                            sorted(TITAN_PARTS_KIND_GROUP_SIZE_HISTOGRAM.items())))
    eight_roots = tuple(root for root in roots if len(groups[root]) == 8)
    if eight_roots != TITAN_PARTS_KIND_EIGHT_ROW_ROOTS:
        raise TableError("%s: eight-row roots %r != %r"
                         % (TITAN_PARTS_KIND_SOURCE, eight_roots,
                            TITAN_PARTS_KIND_EIGHT_ROW_ROOTS))
    item_ids = set(item_names)
    item_hits = sum(1 for value in ids if value in item_ids)
    if item_hits != TITAN_PARTS_KIND_ITEM_HITS:
        raise TableError("%s: ItemId in ItemList %d/%d (expected %d/%d)"
                         % (TITAN_PARTS_KIND_SOURCE, item_hits, len(ids),
                            TITAN_PARTS_KIND_ITEM_HITS, len(ids)))
    root_item_ids = tuple(sorted(set(root for root in roots if root in item_ids)))
    if root_item_ids != TITAN_PARTS_KIND_ROOT_ITEM_IDS:
        raise TableError("%s: UpgradeRootId in ItemList %r != %r"
                         % (TITAN_PARTS_KIND_SOURCE, root_item_ids,
                            TITAN_PARTS_KIND_ROOT_ITEM_IDS))
    root_item_rows = sum(1 for row in rows if row[2] in item_ids)
    if root_item_rows != TITAN_PARTS_KIND_ROOT_ITEM_ROWS:
        raise TableError("%s: rows whose UpgradeRootId is in ItemList %d != %d"
                         % (TITAN_PARTS_KIND_SOURCE, root_item_rows,
                            TITAN_PARTS_KIND_ROOT_ITEM_ROWS))
    provenance = {
        "source": TITAN_PARTS_KIND_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": TITAN_PARTS_KIND_ENCODING,
        "cross_reference": {
            "upgrade_roots_source": TITAN_UPGRADE_SOURCE,
            "equals_titan_upgrade_roots": True,
            "roots": len(roots),
        },
    }
    stats = {
        "kind_histogram": dict((str(key), value)
                               for key, value in sorted(kind_histogram.items())),
        "group_size_histogram": dict((str(key), value)
                                     for key, value in sorted(group_size_histogram.items())),
        "eight_row_roots": list(eight_roots),
        "item_hits": item_hits,
        "root_item_ids": list(root_item_ids),
        "root_item_rows": root_item_rows,
        "groups": [{"root": root, "rows": len(groups[root]),
                    "kinds": [row[1] for row in groups[root]]} for root in roots],
    }
    return rows, provenance, stats


def load_skill_option_list(skill_ids):
    """Decode Resource/SkillOptionList.bin (CMHFile 20040308 simple, strict UTF-8, 27 lines).

    Each line has 21 tab fields: OptionId, Tier, GroupId, Level, OptionSkillId and 4 (Attr,
    Value) pairs with unused pairs zero-padded at the tail.  Returns [(option_id, tier,
    group_id, level, option_skill_id, attr1, value1, attr2, value2, attr3, value3, attr4,
    value4), ...] in source order plus provenance and stats.  Value literals are carried as
    source text ("0.03", "-50", ...) so CSV/DataTable keep the exact literal.  skill_ids is the
    SkillList SkillId set; SkillList is also re-read to measure its column-149 references.
    """
    path = os.path.join(STUDY, "client", SKILL_OPTION_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s"
                         % (SKILL_OPTION_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(SKILL_OPTION_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (SKILL_OPTION_SOURCE, SKILL_OPTION_ENCODING, exc))
    if payload.endswith(b"\n") or payload.endswith(b"\r"):
        raise TableError("%s: unexpected trailing newline" % SKILL_OPTION_SOURCE)
    lines = text.splitlines()
    if len(lines) != SKILL_OPTION_ROWS:
        raise TableError("%s: %d lines != %d"
                         % (SKILL_OPTION_SOURCE, len(lines), SKILL_OPTION_ROWS))
    rows = []
    attr_histogram = {}
    pair_count_histogram = {}
    tier_histogram = {}
    group_histogram = {}
    level_histogram = {}
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != SKILL_OPTION_SOURCE_FIELDS:
            raise TableError("%s: line %d has %d fields, expected %d"
                             % (SKILL_OPTION_SOURCE, number, len(parts),
                                SKILL_OPTION_SOURCE_FIELDS))
        try:
            option_id = int(parts[0])
            tier = int(parts[1])
            group_id = int(parts[2])
            level = int(parts[3])
            option_skill_id = int(parts[4])
        except ValueError:
            raise TableError("%s: line %d has a non-integer id field"
                             % (SKILL_OPTION_SOURCE, number))
        pairs = []
        for slot in range(4):
            attr_text = parts[5 + slot * 2]
            value_text = parts[6 + slot * 2]
            try:
                attr = int(attr_text)
                float(value_text)
            except ValueError:
                raise TableError("%s: line %d pair %d (%r, %r) is not numeric"
                                 % (SKILL_OPTION_SOURCE, number, slot + 1,
                                    attr_text, value_text))
            if not value_text or any(ch not in "-.0123456789" for ch in value_text):
                raise TableError("%s: line %d pair %d value %r is not a plain decimal literal"
                                 % (SKILL_OPTION_SOURCE, number, slot + 1, value_text))
            if attr == 0:
                if value_text != "0":
                    raise TableError("%s: line %d pair %d has Attr 0 but Value %r"
                                     % (SKILL_OPTION_SOURCE, number, slot + 1, value_text))
            else:
                if attr not in SKILL_OPTION_ATTR_CODES:
                    raise TableError("%s: line %d pair %d Attr %d is outside the measured codes"
                                     % (SKILL_OPTION_SOURCE, number, slot + 1, attr))
                if value_text == "0":
                    raise TableError("%s: line %d pair %d has non-zero Attr %d but Value 0"
                                     % (SKILL_OPTION_SOURCE, number, slot + 1, attr))
            pairs.append((attr, value_text))
        non_zero = [pair for pair in pairs if pair[0] != 0]
        if pairs[:len(non_zero)] != non_zero:
            raise TableError("%s: line %d has a non-zero pair after a zero pair"
                             % (SKILL_OPTION_SOURCE, number))
        pair_count_histogram[len(non_zero)] = pair_count_histogram.get(len(non_zero), 0) + 1
        for attr, _value in non_zero:
            attr_histogram[attr] = attr_histogram.get(attr, 0) + 1
        tier_histogram[tier] = tier_histogram.get(tier, 0) + 1
        group_histogram[group_id] = group_histogram.get(group_id, 0) + 1
        level_histogram[level] = level_histogram.get(level, 0) + 1
        rows.append((option_id, tier, group_id, level, option_skill_id,
                     pairs[0][0], pairs[0][1], pairs[1][0], pairs[1][1],
                     pairs[2][0], pairs[2][1], pairs[3][0], pairs[3][1]))
    option_ids = [row[0] for row in rows]
    if option_ids != list(range(SKILL_OPTION_OPTION_ID_MIN,
                                SKILL_OPTION_OPTION_ID_MAX + 1)):
        raise TableError("%s: OptionId sequence is not %d..%d consecutive"
                         % (SKILL_OPTION_SOURCE, SKILL_OPTION_OPTION_ID_MIN,
                            SKILL_OPTION_OPTION_ID_MAX))
    option_skill_ids = [row[4] for row in rows]
    if option_skill_ids != list(range(SKILL_OPTION_OPTION_SKILL_ID_MIN,
                                      SKILL_OPTION_OPTION_SKILL_ID_MAX + 1)):
        raise TableError("%s: OptionSkillId sequence is not %d..%d consecutive"
                         % (SKILL_OPTION_SOURCE, SKILL_OPTION_OPTION_SKILL_ID_MIN,
                            SKILL_OPTION_OPTION_SKILL_ID_MAX))
    if tier_histogram != SKILL_OPTION_TIER_HISTOGRAM:
        raise TableError("%s: Tier histogram %r != %r"
                         % (SKILL_OPTION_SOURCE, sorted(tier_histogram.items()),
                            sorted(SKILL_OPTION_TIER_HISTOGRAM.items())))
    if group_histogram != SKILL_OPTION_GROUP_HISTOGRAM:
        raise TableError("%s: GroupId histogram %r != %r"
                         % (SKILL_OPTION_SOURCE, sorted(group_histogram.items()),
                            sorted(SKILL_OPTION_GROUP_HISTOGRAM.items())))
    if level_histogram != SKILL_OPTION_LEVEL_HISTOGRAM:
        raise TableError("%s: Level histogram %r != %r"
                         % (SKILL_OPTION_SOURCE, sorted(level_histogram.items()),
                            sorted(SKILL_OPTION_LEVEL_HISTOGRAM.items())))
    if attr_histogram != SKILL_OPTION_ATTR_HISTOGRAM:
        raise TableError("%s: Attr histogram %r != %r"
                         % (SKILL_OPTION_SOURCE, sorted(attr_histogram.items()),
                            sorted(SKILL_OPTION_ATTR_HISTOGRAM.items())))
    if pair_count_histogram != SKILL_OPTION_PAIR_COUNT_HISTOGRAM:
        raise TableError("%s: pair count histogram %r != %r"
                         % (SKILL_OPTION_SOURCE, sorted(pair_count_histogram.items()),
                            sorted(SKILL_OPTION_PAIR_COUNT_HISTOGRAM.items())))
    full_pair_ids = tuple(row[0] for row in rows
                          if sum(1 for k in range(4) if row[5 + k * 2] != 0) == 4)
    if full_pair_ids != SKILL_OPTION_FULL_PAIR_OPTION_IDS:
        raise TableError("%s: option ids with 4 pairs %r != %r"
                         % (SKILL_OPTION_SOURCE, full_pair_ids,
                            SKILL_OPTION_FULL_PAIR_OPTION_IDS))
    triples = set((row[1], row[2], row[3]) for row in rows)
    if len(triples) != SKILL_OPTION_ROWS:
        raise TableError("%s: %d distinct (Tier, GroupId, Level) triples != %d"
                         % (SKILL_OPTION_SOURCE, len(triples), SKILL_OPTION_ROWS))
    groups = []
    tier_groups = {}
    for start in range(0, SKILL_OPTION_ROWS, SKILL_OPTION_GROUP_SIZE):
        block = rows[start:start + SKILL_OPTION_GROUP_SIZE]
        if len(block) != SKILL_OPTION_GROUP_SIZE:
            raise TableError("%s: trailing block has %d rows" % (SKILL_OPTION_SOURCE, len(block)))
        tier = block[0][1]
        group_id = block[0][2]
        if any(row[1] != tier or row[2] != group_id for row in block):
            raise TableError("%s: rows %d..%d are not one (Tier, GroupId) block"
                             % (SKILL_OPTION_SOURCE, start + 1, start + len(block)))
        if [row[3] for row in block] != [1, 2, 3]:
            raise TableError("%s: rows %d..%d Level sequence %r != [1, 2, 3]"
                             % (SKILL_OPTION_SOURCE, start + 1, start + len(block),
                                [row[3] for row in block]))
        tier_groups.setdefault(tier, set()).add(group_id)
        groups.append({"tier": tier, "group_id": group_id,
                       "option_ids": [row[0] for row in block],
                       "levels": [row[3] for row in block],
                       "option_skill_ids": [row[4] for row in block]})
    tier_groups = dict((tier, tuple(sorted(ids))) for tier, ids in tier_groups.items())
    if tier_groups != SKILL_OPTION_TIER_GROUPS:
        raise TableError("%s: Tier -> GroupIds %r != %r"
                         % (SKILL_OPTION_SOURCE, sorted(tier_groups.items()),
                            sorted(SKILL_OPTION_TIER_GROUPS.items())))
    in_skill_list = tuple(sorted(value for value in option_skill_ids
                                 if value in skill_ids))
    if in_skill_list != SKILL_OPTION_SKILL_ID_HITS:
        raise TableError("%s: OptionSkillId values that are SkillList SkillId rows %r != %r"
                         % (SKILL_OPTION_SOURCE, in_skill_list,
                            SKILL_OPTION_SKILL_ID_HITS))
    skill_path = os.path.join(STUDY, "client", SKILL_SOURCE.replace("/", os.sep))
    with open(skill_path, "rb") as handle:
        skill_data = handle.read()
    skill_record = decode_record(skill_data, skill_path)
    if skill_record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (SKILL_SOURCE, skill_record["reason"]))
    try:
        skill_text = skill_record["decoded"].decode("gbk")
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict GBK: %s" % (SKILL_SOURCE, exc))
    option_skill_texts = set(str(value) for value in option_skill_ids)
    reference_rows = []
    for line in skill_text.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) != SKILL_SOURCE_COLUMNS:
            raise TableError("%s: %d columns != %d"
                             % (SKILL_SOURCE, len(parts), SKILL_SOURCE_COLUMNS))
        value_text = parts[SKILL_OPTION_SKILL_LIST_COLUMN]
        if value_text in option_skill_texts:
            reference_rows.append((int(parts[0]), int(value_text)))
    reference_rows.sort()
    expected_refs = tuple((800 + offset, 10800 + offset) for offset in range(13))
    if not reference_rows or tuple(reference_rows) != expected_refs:
        raise TableError("%s: column %d references %r != the 13 measured (SkillId, OptionSkillId) "
                         "pairs 800..812 -> 10800..10812"
                         % (SKILL_SOURCE, SKILL_OPTION_SKILL_LIST_COLUMN, reference_rows))
    provenance = {
        "source": SKILL_OPTION_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": SKILL_OPTION_ENCODING,
        "cross_reference": {
            "skill_source": SKILL_SOURCE,
            "skill_source_sha256": sha256_bytes(skill_data),
            "option_skill_ids_that_are_skill_list_rows": list(in_skill_list),
            "skill_list_reference_column": SKILL_OPTION_SKILL_LIST_COLUMN,
            "skill_list_reference_rows": [[sid, oid] for sid, oid in reference_rows],
        },
    }
    stats = {
        "tier_histogram": dict((str(key), value)
                               for key, value in sorted(tier_histogram.items())),
        "group_histogram": dict((str(key), value)
                                for key, value in sorted(group_histogram.items())),
        "level_histogram": dict((str(key), value)
                                for key, value in sorted(level_histogram.items())),
        "attr_histogram": dict((str(key), value)
                               for key, value in sorted(attr_histogram.items())),
        "pair_count_histogram": dict((str(key), value)
                                     for key, value in sorted(pair_count_histogram.items())),
        "full_pair_option_ids": list(full_pair_ids),
        "groups": groups,
        "option_skill_id_hits": list(in_skill_list),
        "skill_list_reference_rows": [[sid, oid] for sid, oid in reference_rows],
    }
    return rows, provenance, stats


def load_item_break(item_ids):
    """Decode Resource/itembreak.bin (CMHFile 20230131 AES-256-ECB zero key, strict UTF-8).

    Each of the 204 lines has 5 tab fields, no header: ItemId, Kind, Amount, TargetItemId,
    TargetAmount.  Returns [(item_id, kind, amount, target_item_id, target_amount), ...] in
    source order plus provenance and stats.  item_ids is the ItemList ItemId set used for the
    cross references (408/408 references resolve).
    """
    path = os.path.join(STUDY, "client", ITEM_BREAK_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s"
                         % (ITEM_BREAK_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(ITEM_BREAK_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (ITEM_BREAK_SOURCE, ITEM_BREAK_ENCODING, exc))
    if payload.endswith(b"\n") or payload.endswith(b"\r"):
        raise TableError("%s: unexpected trailing newline" % ITEM_BREAK_SOURCE)
    lines = text.splitlines()
    if len(lines) != ITEM_BREAK_ROWS:
        raise TableError("%s: %d lines != %d"
                         % (ITEM_BREAK_SOURCE, len(lines), ITEM_BREAK_ROWS))
    rows = []
    amount_histogram = {}
    kind_histogram = {}
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != ITEM_BREAK_SOURCE_FIELDS:
            raise TableError("%s: line %d has %d fields, expected %d"
                             % (ITEM_BREAK_SOURCE, number, len(parts),
                                ITEM_BREAK_SOURCE_FIELDS))
        values = []
        for value_text in parts:
            if not value_text or not value_text.isdigit():
                raise TableError("%s: line %d has a non-integer field %r"
                                 % (ITEM_BREAK_SOURCE, number, value_text))
            values.append(int(value_text))
        item_id, kind, amount, target_item_id, target_amount = values
        rows.append((item_id, kind, amount, target_item_id, target_amount))
        kind_histogram[kind] = kind_histogram.get(kind, 0) + 1
        amount_histogram[amount] = amount_histogram.get(amount, 0) + 1
    item_ids_out = [row[0] for row in rows]
    target_ids = [row[3] for row in rows]
    if len(set(item_ids_out)) != ITEM_BREAK_ROWS:
        raise TableError("%s: %d distinct ItemId != %d"
                         % (ITEM_BREAK_SOURCE, len(set(item_ids_out)), ITEM_BREAK_ROWS))
    if (min(item_ids_out) != ITEM_BREAK_ITEM_ID_MIN
            or max(item_ids_out) != ITEM_BREAK_ITEM_ID_MAX):
        raise TableError("%s: ItemId range %d..%d != %d..%d"
                         % (ITEM_BREAK_SOURCE, min(item_ids_out), max(item_ids_out),
                            ITEM_BREAK_ITEM_ID_MIN, ITEM_BREAK_ITEM_ID_MAX))
    if tuple(sorted(kind_histogram)) != ITEM_BREAK_KIND_VALUES:
        raise TableError("%s: Kind values %r != %r"
                         % (ITEM_BREAK_SOURCE, sorted(kind_histogram),
                            ITEM_BREAK_KIND_VALUES))
    if amount_histogram != ITEM_BREAK_AMOUNT_HISTOGRAM:
        raise TableError("%s: Amount histogram %r != %r"
                         % (ITEM_BREAK_SOURCE, sorted(amount_histogram.items()),
                            sorted(ITEM_BREAK_AMOUNT_HISTOGRAM.items())))
    if min(amount_histogram) != ITEM_BREAK_AMOUNT_MIN or max(amount_histogram) != ITEM_BREAK_AMOUNT_MAX:
        raise TableError("%s: Amount range %d..%d != %d..%d"
                         % (ITEM_BREAK_SOURCE, min(amount_histogram), max(amount_histogram),
                            ITEM_BREAK_AMOUNT_MIN, ITEM_BREAK_AMOUNT_MAX))
    mismatched = [index + 1 for index, row in enumerate(rows) if row[2] != row[4]]
    if mismatched:
        raise TableError("%s: TargetAmount != Amount on %d line(s) %r"
                         % (ITEM_BREAK_SOURCE, len(mismatched), mismatched))
    equal_pairs = [index + 1 for index, row in enumerate(rows) if row[0] == row[3]]
    if equal_pairs:
        raise TableError("%s: ItemId == TargetItemId on %d line(s) %r"
                         % (ITEM_BREAK_SOURCE, len(equal_pairs), equal_pairs))
    if len(set(target_ids)) != ITEM_BREAK_TARGET_DISTINCT:
        raise TableError("%s: %d distinct TargetItemId != %d"
                         % (ITEM_BREAK_SOURCE, len(set(target_ids)),
                            ITEM_BREAK_TARGET_DISTINCT))
    if (min(target_ids) != ITEM_BREAK_TARGET_ID_MIN
            or max(target_ids) != ITEM_BREAK_TARGET_ID_MAX):
        raise TableError("%s: TargetItemId range %d..%d != %d..%d"
                         % (ITEM_BREAK_SOURCE, min(target_ids), max(target_ids),
                            ITEM_BREAK_TARGET_ID_MIN, ITEM_BREAK_TARGET_ID_MAX))
    unresolved_items = sorted(set(item_ids_out) - item_ids)
    unresolved_targets = sorted(set(target_ids) - item_ids)
    if unresolved_items or unresolved_targets:
        raise TableError("%s: item ids that do not resolve in ItemList: ItemId %r, "
                         "TargetItemId %r"
                         % (ITEM_BREAK_SOURCE, unresolved_items, unresolved_targets))
    row_id_set = set(item_ids_out)
    target_id_set = set(target_ids)
    also_rows = sorted(row_id_set & target_id_set)
    if len(also_rows) != ITEM_BREAK_TARGET_ALSO_ROW_IDS:
        raise TableError("%s: %d TargetItemId values are also ItemId rows (%r) != %d"
                         % (ITEM_BREAK_SOURCE, len(also_rows), also_rows,
                            ITEM_BREAK_TARGET_ALSO_ROW_IDS))
    not_rows = tuple(sorted(target_id_set - row_id_set))
    if not_rows != ITEM_BREAK_TARGET_NOT_ROW_IDS:
        raise TableError("%s: TargetItemId values that are not ItemId rows %r != %r"
                         % (ITEM_BREAK_SOURCE, list(not_rows),
                            list(ITEM_BREAK_TARGET_NOT_ROW_IDS)))
    item_path = os.path.join(STUDY, "client", ITEM_SOURCE.replace("/", os.sep))
    with open(item_path, "rb") as handle:
        item_data = handle.read()
    target_histogram = {}
    for value in target_ids:
        target_histogram[value] = target_histogram.get(value, 0) + 1
    provenance = {
        "source": ITEM_BREAK_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": ITEM_BREAK_ENCODING,
        "cross_reference": {
            "item_source": ITEM_SOURCE,
            "item_source_sha256": sha256_bytes(item_data),
            "item_ids_that_resolve_in_item_list": len(item_ids_out),
            "target_ids_that_resolve_in_item_list": sum(1 for value in target_ids
                                                        if value in item_ids),
            "item_references_total": len(item_ids_out) + len(target_ids),
            "target_ids_that_are_item_break_rows": len(also_rows),
        },
    }
    stats = {
        "kind_histogram": dict((str(key), value)
                               for key, value in sorted(kind_histogram.items())),
        "amount_histogram": dict((str(key), value)
                                 for key, value in sorted(amount_histogram.items())),
        "target_item_id_histogram": dict((str(key), value)
                                         for key, value in sorted(target_histogram.items())),
        "target_ids_that_are_row_ids": also_rows,
        "target_ids_not_row_ids": list(not_rows),
        "cross_reference": provenance["cross_reference"],
    }
    return rows, provenance, stats


def _is_plain_decimal_literal(text):
    if not text or text.count(".") > 1:
        return False
    pieces = text.split(".")
    return all(piece and piece.isdigit() for piece in pieces)


def load_item_reinforce_list(item_ids):
    """Decode Resource/itemReinforceList.bin (CMHFile 20150413 AES-256-ECB zero key, UTF-8).

    Each of the 40 lines has 4 tab fields, no header: ItemId, Code, Value1, Value2.  Value1 and
    Value2 are decimal literals carried as source text, with the source's single trailing space
    stripped (Value1 on 40/40 fields, Value2 on 39/40 fields; row 50069 has none).  Returns
    [(item_id, code, value1, value2), ...] in source order plus provenance and stats.  item_ids
    is the ItemList ItemId set used for the cross reference (40/40 resolve).
    """
    from decimal import Decimal
    path = os.path.join(STUDY, "client", ITEM_REINFORCE_LIST_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s"
                         % (ITEM_REINFORCE_LIST_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(ITEM_REINFORCE_LIST_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (ITEM_REINFORCE_LIST_SOURCE, ITEM_REINFORCE_LIST_ENCODING, exc))
    if payload.endswith(b"\n") or payload.endswith(b"\r"):
        raise TableError("%s: unexpected trailing newline" % ITEM_REINFORCE_LIST_SOURCE)
    lines = text.splitlines()
    if len(lines) != ITEM_REINFORCE_LIST_ROWS:
        raise TableError("%s: %d lines != %d"
                         % (ITEM_REINFORCE_LIST_SOURCE, len(lines),
                            ITEM_REINFORCE_LIST_ROWS))
    rows = []
    code_histogram = {}
    trailing_field2 = 0
    trailing_field3 = 0
    no_trailing3_lines = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != ITEM_REINFORCE_LIST_SOURCE_FIELDS:
            raise TableError("%s: line %d has %d fields, expected %d"
                             % (ITEM_REINFORCE_LIST_SOURCE, number, len(parts),
                                ITEM_REINFORCE_LIST_SOURCE_FIELDS))
        try:
            item_id = int(parts[0])
            code = int(parts[1])
        except ValueError:
            raise TableError("%s: line %d has a non-integer id field"
                             % (ITEM_REINFORCE_LIST_SOURCE, number))
        raw1 = parts[2]
        raw2 = parts[3]
        if raw1.endswith(" "):
            trailing_field2 += 1
            value1 = raw1[:-1]
        else:
            value1 = raw1
        if raw2.endswith(" "):
            trailing_field3 += 1
            value2 = raw2[:-1]
        else:
            value2 = raw2
            no_trailing3_lines.append(number)
        if not _is_plain_decimal_literal(value1) or not _is_plain_decimal_literal(value2):
            raise TableError("%s: line %d has a non-decimal value field %r / %r"
                             % (ITEM_REINFORCE_LIST_SOURCE, number, raw1, raw2))
        rows.append((item_id, code, value1, value2))
        code_histogram[code] = code_histogram.get(code, 0) + 1
    item_ids_out = [row[0] for row in rows]
    codes_one = [row[1] for row in rows[:20]]
    codes_two = [row[1] for row in rows[20:]]
    if len(set(item_ids_out)) != ITEM_REINFORCE_LIST_ROWS:
        raise TableError("%s: %d distinct ItemId != %d"
                         % (ITEM_REINFORCE_LIST_SOURCE, len(set(item_ids_out)),
                            ITEM_REINFORCE_LIST_ROWS))
    if (min(item_ids_out) != ITEM_REINFORCE_LIST_ITEM_ID_MIN
            or max(item_ids_out) != ITEM_REINFORCE_LIST_ITEM_ID_MAX):
        raise TableError("%s: ItemId range %d..%d != %d..%d"
                         % (ITEM_REINFORCE_LIST_SOURCE, min(item_ids_out),
                            max(item_ids_out), ITEM_REINFORCE_LIST_ITEM_ID_MIN,
                            ITEM_REINFORCE_LIST_ITEM_ID_MAX))
    expected_ids = list(ITEM_REINFORCE_LIST_BLOCK_ONE_IDS) + list(ITEM_REINFORCE_LIST_BLOCK_TWO_IDS)
    if item_ids_out != expected_ids:
        raise TableError("%s: ItemId sequence is not the measured two runs 50000..50019 + "
                         "50050..50069" % ITEM_REINFORCE_LIST_SOURCE)
    expected_codes = list(ITEM_REINFORCE_LIST_CODE_SEQUENCE)
    if codes_one != expected_codes or codes_two != expected_codes:
        raise TableError("%s: Code sequence is not the measured permutation in both runs"
                         % ITEM_REINFORCE_LIST_SOURCE)
    expected_histogram = dict((code, 2)
                              for code in range(ITEM_REINFORCE_LIST_CODE_MIN,
                                                ITEM_REINFORCE_LIST_CODE_MAX + 1))
    if code_histogram != expected_histogram:
        raise TableError("%s: Code histogram %r != %r"
                         % (ITEM_REINFORCE_LIST_SOURCE, sorted(code_histogram.items()),
                            sorted(expected_histogram.items())))
    if trailing_field2 != ITEM_REINFORCE_LIST_TRAILING_SPACE_FIELD2:
        raise TableError("%s: %d trailing-space Value1 fields != %d"
                         % (ITEM_REINFORCE_LIST_SOURCE, trailing_field2,
                            ITEM_REINFORCE_LIST_TRAILING_SPACE_FIELD2))
    if trailing_field3 != ITEM_REINFORCE_LIST_TRAILING_SPACE_FIELD3:
        raise TableError("%s: %d trailing-space Value2 fields != %d"
                         % (ITEM_REINFORCE_LIST_SOURCE, trailing_field3,
                            ITEM_REINFORCE_LIST_TRAILING_SPACE_FIELD3))
    if tuple(no_trailing3_lines) != ITEM_REINFORCE_LIST_ROWS_WITHOUT_TRAILING_SPACE_FIELD3:
        raise TableError("%s: Value2 rows without trailing space %r != %r"
                         % (ITEM_REINFORCE_LIST_SOURCE, no_trailing3_lines,
                            list(ITEM_REINFORCE_LIST_ROWS_WITHOUT_TRAILING_SPACE_FIELD3)))
    value1_set = set(row[2] for row in rows)
    value2_set = set(row[3] for row in rows)
    if value1_set != set(ITEM_REINFORCE_LIST_VALUE1_LITERALS):
        raise TableError("%s: Value1 literal set %r != %r"
                         % (ITEM_REINFORCE_LIST_SOURCE, sorted(value1_set),
                            list(ITEM_REINFORCE_LIST_VALUE1_LITERALS)))
    if value2_set != set(ITEM_REINFORCE_LIST_VALUE2_LITERALS):
        raise TableError("%s: Value2 literal set %r != %r"
                         % (ITEM_REINFORCE_LIST_SOURCE, sorted(value2_set),
                            list(ITEM_REINFORCE_LIST_VALUE2_LITERALS)))
    doubled_v1 = []
    not_doubled_v1 = []
    doubled_v2 = []
    not_doubled_v2 = []
    div100_exact = 0
    div100_exceptions = []
    for offset in range(20):
        low = rows[offset]
        high = rows[20 + offset]
        if low[1] != high[1]:
            raise TableError("%s: runs differ in Code at rows %d/%d"
                             % (ITEM_REINFORCE_LIST_SOURCE, offset + 1, offset + 21))
        low_v1 = Decimal(low[2])
        high_v1 = Decimal(high[2])
        low_v2 = Decimal(low[3])
        high_v2 = Decimal(high[3])
        pair = (low[0], high[0])
        (doubled_v1 if high_v1 == low_v1 * 2 else not_doubled_v1).append(pair)
        (doubled_v2 if high_v2 == low_v2 * 2 else not_doubled_v2).append(pair)
        for row in (low, high):
            target = Decimal(row[2]) / Decimal(100)
            if Decimal(row[3]) == target:
                div100_exact += 1
            else:
                div100_exceptions.append((row[0], row[2], row[3], str(target)))
    if len(doubled_v1) != ITEM_REINFORCE_LIST_DOUBLED_PAIRS:
        raise TableError("%s: %d doubled Value1 pairs != %d"
                         % (ITEM_REINFORCE_LIST_SOURCE, len(doubled_v1),
                            ITEM_REINFORCE_LIST_DOUBLED_PAIRS))
    if tuple(not_doubled_v1) != ITEM_REINFORCE_LIST_DOUBLED_EXCEPTIONS:
        raise TableError("%s: non-doubled Value1 pairs %r != %r"
                         % (ITEM_REINFORCE_LIST_SOURCE, not_doubled_v1,
                            list(ITEM_REINFORCE_LIST_DOUBLED_EXCEPTIONS)))
    if doubled_v2 != doubled_v1:
        raise TableError("%s: Value2 doubles on different pairs than Value1" 
                         % ITEM_REINFORCE_LIST_SOURCE)
    if div100_exact != ITEM_REINFORCE_LIST_DIV100_EXACT_ROWS:
        raise TableError("%s: %d rows Value2 == Value1/100 != %d"
                         % (ITEM_REINFORCE_LIST_SOURCE, div100_exact,
                            ITEM_REINFORCE_LIST_DIV100_EXACT_ROWS))
    if tuple(tuple(item) for item in div100_exceptions) != ITEM_REINFORCE_LIST_DIV100_EXCEPTIONS:
        raise TableError("%s: Value1/100 exception rows %r != %r"
                         % (ITEM_REINFORCE_LIST_SOURCE, div100_exceptions,
                            list(ITEM_REINFORCE_LIST_DIV100_EXCEPTIONS)))
    unresolved = sorted(set(item_ids_out) - item_ids)
    if unresolved:
        raise TableError("%s: ItemId values that do not resolve in ItemList: %r"
                         % (ITEM_REINFORCE_LIST_SOURCE, unresolved))
    item_path = os.path.join(STUDY, "client", ITEM_SOURCE.replace("/", os.sep))
    with open(item_path, "rb") as handle:
        item_data = handle.read()
    provenance = {
        "source": ITEM_REINFORCE_LIST_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": ITEM_REINFORCE_LIST_ENCODING,
        "cross_reference": {
            "item_source": ITEM_SOURCE,
            "item_source_sha256": sha256_bytes(item_data),
            "item_ids_that_resolve_in_item_list": sum(1 for value in item_ids_out
                                                      if value in item_ids),
            "item_references_total": len(item_ids_out),
        },
    }
    stats = {
        "code_histogram": dict((str(key), value)
                               for key, value in sorted(code_histogram.items())),
        "code_sequence": expected_codes,
        "block_one_item_ids": list(ITEM_REINFORCE_LIST_BLOCK_ONE_IDS),
        "block_two_item_ids": list(ITEM_REINFORCE_LIST_BLOCK_TWO_IDS),
        "value1_literals": sorted(value1_set, key=Decimal),
        "value2_literals": sorted(value2_set, key=Decimal),
        "trailing_space_field2": trailing_field2,
        "trailing_space_field3": trailing_field3,
        "rows_without_trailing_space_field3": list(no_trailing3_lines),
        "pairs_doubled": [list(pair) for pair in doubled_v1],
        "pairs_not_doubled": [list(pair) for pair in not_doubled_v1],
        "value2_equals_value1_div_100_rows": div100_exact,
        "value2_div_100_exception_rows": [list(item) for item in div100_exceptions],
        "cross_reference": provenance["cross_reference"],
    }
    return rows, provenance, stats


def load_pet_buff_list():
    """Decode Resource/PetBuffList.bin (CMHFile 20230131 AES-256-ECB zero key, strict UTF-8).

    Line 1 is a count header ("564" + 5 empty tab fields); lines 2..565 are 564 data rows of 6
    integer tab fields: EntryId, EntryIdCopy, GroupId, Value1, Value2, Flag.  Returns
    [(entry_id, entry_id_copy, group_id, value1, value2, flag), ...] in source order plus
    provenance and stats.
    """
    path = os.path.join(STUDY, "client", PET_BUFF_LIST_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (PET_BUFF_LIST_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(PET_BUFF_LIST_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (PET_BUFF_LIST_SOURCE, PET_BUFF_LIST_ENCODING, exc))
    if payload.endswith(b"\n") or payload.endswith(b"\r"):
        raise TableError("%s: unexpected trailing newline" % PET_BUFF_LIST_SOURCE)
    lines = text.splitlines()
    if len(lines) != PET_BUFF_LIST_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (PET_BUFF_LIST_SOURCE, len(lines), PET_BUFF_LIST_SOURCE_LINES))
    header = lines[0].split("\t")
    if len(header) != PET_BUFF_LIST_SOURCE_FIELDS:
        raise TableError("%s: count header has %d fields != %d"
                         % (PET_BUFF_LIST_SOURCE, len(header), PET_BUFF_LIST_SOURCE_FIELDS))
    if header[0] != str(PET_BUFF_LIST_ROWS) or any(part != "" for part in header[1:]):
        raise TableError("%s: count header is not the measured '%d' + 5 empty fields"
                         % (PET_BUFF_LIST_SOURCE, PET_BUFF_LIST_ROWS))
    rows = []
    group_histogram = {}
    value1_histogram = {}
    value2_histogram = {}
    flag_zero = 0
    for index, line in enumerate(lines[1:]):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != PET_BUFF_LIST_SOURCE_FIELDS:
            raise TableError("%s: data line %d has %d fields, expected %d"
                             % (PET_BUFF_LIST_SOURCE, number, len(parts),
                                PET_BUFF_LIST_SOURCE_FIELDS))
        try:
            values = tuple(int(part) for part in parts)
        except ValueError:
            raise TableError("%s: data line %d has a non-integer field: %r"
                             % (PET_BUFF_LIST_SOURCE, number, parts))
        rows.append(values)
        group_histogram[values[2]] = group_histogram.get(values[2], 0) + 1
        value1_histogram[values[3]] = value1_histogram.get(values[3], 0) + 1
        value2_histogram[values[4]] = value2_histogram.get(values[4], 0) + 1
        if values[5] == 0:
            flag_zero += 1
    entry_ids = [row[0] for row in rows]
    if entry_ids != list(range(PET_BUFF_LIST_ENTRY_ID_MIN, PET_BUFF_LIST_ENTRY_ID_MAX + 1)):
        raise TableError("%s: EntryId sequence is not the measured 1..564 consecutive ascending"
                         % PET_BUFF_LIST_SOURCE)
    if any(row[1] != row[0] for row in rows):
        raise TableError("%s: EntryIdCopy is not equal to EntryId on every row"
                         % PET_BUFF_LIST_SOURCE)
    if group_histogram != PET_BUFF_LIST_GROUP_ID_HISTOGRAM:
        raise TableError("%s: GroupId histogram %r != %r"
                         % (PET_BUFF_LIST_SOURCE, sorted(group_histogram.items()),
                            sorted(PET_BUFF_LIST_GROUP_ID_HISTOGRAM.items())))
    if value1_histogram != PET_BUFF_LIST_VALUE1_HISTOGRAM:
        raise TableError("%s: Value1 histogram %r != %r"
                         % (PET_BUFF_LIST_SOURCE, sorted(value1_histogram.items()),
                            sorted(PET_BUFF_LIST_VALUE1_HISTOGRAM.items())))
    if value2_histogram != PET_BUFF_LIST_VALUE2_HISTOGRAM:
        raise TableError("%s: Value2 histogram %r != %r"
                         % (PET_BUFF_LIST_SOURCE, sorted(value2_histogram.items()),
                            sorted(PET_BUFF_LIST_VALUE2_HISTOGRAM.items())))
    if flag_zero != PET_BUFF_LIST_ROWS:
        raise TableError("%s: %d zero Flag rows != %d"
                         % (PET_BUFF_LIST_SOURCE, flag_zero, PET_BUFF_LIST_ROWS))
    provenance = {
        "source": PET_BUFF_LIST_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": PET_BUFF_LIST_ENCODING,
        "source_lines": PET_BUFF_LIST_SOURCE_LINES,
        "count_header_line": 1,
        "count_header_value": PET_BUFF_LIST_ROWS,
        "line_ending": "CRLF",
        "trailing_newline": False,
    }
    stats = {
        "group_id_histogram": dict((str(key), value)
                                   for key, value in sorted(group_histogram.items())),
        "value1_histogram": dict((str(key), value)
                                 for key, value in sorted(value1_histogram.items())),
        "value2_histogram": dict((str(key), value)
                                 for key, value in sorted(value2_histogram.items())),
        "flag_zero_rows": flag_zero,
        "group_id_distinct": len(group_histogram),
        "value1_distinct": len(value1_histogram),
        "value2_distinct": len(value2_histogram),
    }
    return rows, provenance, stats


def load_guild_point_plus_time_list():
    """Decode Resource/GuildPointPlustimeList.bin (CMHFile 20150413 AES-256-ECB zero key, GBK).

    Line 1 is the count header ("4" + 5 empty fields), line 2 is six empty fields, lines 3..6 are
    4 data rows of 6 tab fields: EntryId, Kind, DisplayName, Value1, Value2, Value3.  Returns
    [(entry_id, kind, display_name, value1, value2, value3), ...] in source order plus provenance
    and stats.
    """
    path = os.path.join(STUDY, "client", GUILD_POINT_PLUS_TIME_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s"
                         % (GUILD_POINT_PLUS_TIME_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(GUILD_POINT_PLUS_TIME_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (GUILD_POINT_PLUS_TIME_SOURCE, GUILD_POINT_PLUS_TIME_ENCODING, exc))
    if text.encode(GUILD_POINT_PLUS_TIME_ENCODING) != payload:
        raise TableError("%s: GBK re-encode is not byte-identical"
                         % GUILD_POINT_PLUS_TIME_SOURCE)
    if payload.endswith(b"\n") or payload.endswith(b"\r"):
        raise TableError("%s: unexpected trailing newline" % GUILD_POINT_PLUS_TIME_SOURCE)
    if text.count("\r\n") != GUILD_POINT_PLUS_TIME_SOURCE_LINES - 1:
        raise TableError("%s: CRLF count %d != %d"
                         % (GUILD_POINT_PLUS_TIME_SOURCE, text.count("\r\n"),
                            GUILD_POINT_PLUS_TIME_SOURCE_LINES - 1))
    lines = text.split("\r\n")
    if len(lines) != GUILD_POINT_PLUS_TIME_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (GUILD_POINT_PLUS_TIME_SOURCE, len(lines),
                            GUILD_POINT_PLUS_TIME_SOURCE_LINES))
    header = lines[0].split("\t")
    if len(header) != GUILD_POINT_PLUS_TIME_SOURCE_FIELDS:
        raise TableError("%s: count header has %d fields != %d"
                         % (GUILD_POINT_PLUS_TIME_SOURCE, len(header),
                            GUILD_POINT_PLUS_TIME_SOURCE_FIELDS))
    if header[0] != str(GUILD_POINT_PLUS_TIME_ROWS) or any(part != "" for part in header[1:]):
        raise TableError("%s: count header is not the measured '%d' + 5 empty fields"
                         % (GUILD_POINT_PLUS_TIME_SOURCE, GUILD_POINT_PLUS_TIME_ROWS))
    blank = lines[1].split("\t")
    if len(blank) != GUILD_POINT_PLUS_TIME_SOURCE_FIELDS or any(part != "" for part in blank):
        raise TableError("%s: line 2 is not the measured six empty fields"
                         % GUILD_POINT_PLUS_TIME_SOURCE)
    rows = []
    digit_mismatch = 0
    for index, line in enumerate(lines[2:]):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != GUILD_POINT_PLUS_TIME_SOURCE_FIELDS:
            raise TableError("%s: data line %d has %d fields, expected %d"
                             % (GUILD_POINT_PLUS_TIME_SOURCE, number, len(parts),
                                GUILD_POINT_PLUS_TIME_SOURCE_FIELDS))
        name = parts[2]
        if name == "":
            raise TableError("%s: data line %d has an empty DisplayName"
                             % (GUILD_POINT_PLUS_TIME_SOURCE, number))
        try:
            entry_id = int(parts[0])
            kind = int(parts[1])
            value1 = int(parts[3])
            value2 = int(parts[4])
            value3 = int(parts[5])
        except ValueError:
            raise TableError("%s: data line %d has a non-integer column: %r"
                             % (GUILD_POINT_PLUS_TIME_SOURCE, number, parts))
        digits = "".join(ch for ch in name if ch.isdigit())
        if digits != str(value3):
            digit_mismatch += 1
        rows.append((entry_id, kind, name, value1, value2, value3))
    entry_ids = [row[0] for row in rows]
    if entry_ids != list(range(GUILD_POINT_PLUS_TIME_ENTRY_ID_MIN,
                               GUILD_POINT_PLUS_TIME_ENTRY_ID_MAX + 1)):
        raise TableError("%s: EntryId sequence is not the measured 1..4 consecutive ascending"
                         % GUILD_POINT_PLUS_TIME_SOURCE)
    kinds = [row[1] for row in rows]
    if kinds != list(range(GUILD_POINT_PLUS_TIME_KIND_MIN, GUILD_POINT_PLUS_TIME_KIND_MAX + 1)):
        raise TableError("%s: Kind sequence is not the measured 0..3 ascending"
                         % GUILD_POINT_PLUS_TIME_SOURCE)
    if any(row[3] != GUILD_POINT_PLUS_TIME_VALUE1 for row in rows):
        raise TableError("%s: Value1 is not %.0f on every row"
                         % (GUILD_POINT_PLUS_TIME_SOURCE, GUILD_POINT_PLUS_TIME_VALUE1))
    if [row[5] for row in rows] != list(GUILD_POINT_PLUS_TIME_VALUE3_VALUES):
        raise TableError("%s: Value3 sequence is not the measured 20,20,20,10"
                         % GUILD_POINT_PLUS_TIME_SOURCE)
    if digit_mismatch != 0:
        raise TableError("%s: DisplayName digits do not equal Value3 on %d row(s)"
                         % (GUILD_POINT_PLUS_TIME_SOURCE, digit_mismatch))
    provenance = {
        "source": GUILD_POINT_PLUS_TIME_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": GUILD_POINT_PLUS_TIME_ENCODING,
        "source_lines": GUILD_POINT_PLUS_TIME_SOURCE_LINES,
        "count_header_line": 1,
        "count_header_value": GUILD_POINT_PLUS_TIME_ROWS,
        "blank_line": 2,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "gbk_reencode_identical": True,
    }
    stats = {
        "value2_values": sorted(set(row[4] for row in rows)),
        "value3_values": sorted(set(row[5] for row in rows)),
        "value1_value": GUILD_POINT_PLUS_TIME_VALUE1,
        "name_digit_matches_value3_rows": len(rows) - digit_mismatch,
        "display_name_gbk_bytes": [len(row[2].encode("gbk")) for row in rows],
    }
    return rows, provenance, stats


def load_job_skill():
    """Decode Resource/Jobskill.bin (CMHFile 20040308 simple decode, strict UTF-8).

    13 lines x 14 tab fields, CRLF, trailing CRLF, every field decimal, no header or blank line.
    Line field 0 is EntryId 1..13; line fields 1..13 are Value1..Value13.  Returns
    [(entry_id, value1, ..., value13), ...] in source order plus provenance and stats.
    """
    path = os.path.join(STUDY, "client", JOBSKILL_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (JOBSKILL_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(JOBSKILL_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s" % (JOBSKILL_SOURCE, JOBSKILL_ENCODING, exc))
    if text.encode(JOBSKILL_ENCODING) != payload:
        raise TableError("%s: UTF-8 re-encode is not byte-identical" % JOBSKILL_SOURCE)
    if not text.endswith("\r\n"):
        raise TableError("%s: missing trailing CRLF" % JOBSKILL_SOURCE)
    if text.count("\r\n") != JOBSKILL_SOURCE_LINES:
        raise TableError("%s: CRLF count %d != %d"
                         % (JOBSKILL_SOURCE, text.count("\r\n"), JOBSKILL_SOURCE_LINES))
    lines = text.split("\r\n")
    if lines[-1] == "":
        lines = lines[:-1]
    if len(lines) != JOBSKILL_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (JOBSKILL_SOURCE, len(lines), JOBSKILL_SOURCE_LINES))
    rows = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != JOBSKILL_SOURCE_FIELDS:
            raise TableError("%s: line %d has %d fields, expected %d"
                             % (JOBSKILL_SOURCE, number, len(parts), JOBSKILL_SOURCE_FIELDS))
        if any(part == "" or not part.isdigit() or not part.isascii() for part in parts):
            raise TableError("%s: line %d has a non-decimal field: %r"
                             % (JOBSKILL_SOURCE, number, parts))
        values = [int(part) for part in parts]
        if any(value < JOBSKILL_VALUE_MIN or value > JOBSKILL_VALUE_MAX for value in values):
            raise TableError("%s: line %d has a value outside %d..%d"
                             % (JOBSKILL_SOURCE, number, JOBSKILL_VALUE_MIN,
                                JOBSKILL_VALUE_MAX))
        rows.append(tuple(values))
    entry_ids = [row[0] for row in rows]
    if entry_ids != list(range(JOBSKILL_ENTRY_ID_MIN, JOBSKILL_ENTRY_ID_MAX + 1)):
        raise TableError("%s: EntryId sequence is not the measured 1..13 consecutive ascending"
                         % JOBSKILL_SOURCE)
    for field in range(1, JOBSKILL_SOURCE_FIELDS):
        column = [row[field] for row in rows]
        if any(a > b for a, b in zip(column, column[1:])):
            raise TableError("%s: line field %d is not nondecreasing over the rows"
                             % (JOBSKILL_SOURCE, field))
    zero_fields = tuple(field for field in range(1, JOBSKILL_SOURCE_FIELDS)
                        if all(row[field] == 0 for row in rows))
    if zero_fields != JOBSKILL_ALL_ZERO_FIELDS:
        raise TableError("%s: all-zero line fields %r != measured %r"
                         % (JOBSKILL_SOURCE, zero_fields, JOBSKILL_ALL_ZERO_FIELDS))
    provenance = {
        "source": JOBSKILL_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": JOBSKILL_ENCODING,
        "source_lines": JOBSKILL_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": True,
        "utf8_reencode_identical": True,
    }
    stats = {
        "all_zero_fields": list(zero_fields),
        "value_min": min(value for row in rows for value in row[1:]),
        "value_max": max(value for row in rows for value in row[1:]),
    }
    return rows, provenance, stats


def load_unique_item_mix_list():
    """Decode Resource/UniqueItemMixList.bin (CMHFile 20040308 simple decode, strict UTF-8).

    126 lines x 14 tab fields, CRLF, no trailing newline, every field decimal, no header or blank
    line.  Returns [(result_id, result_count, base_id, base_count, item1_id, item1_count, ...,
    item5_id, item5_count), ...] in source order plus provenance and stats.
    """
    path = os.path.join(STUDY, "client", UNIQUE_ITEM_MIX_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (UNIQUE_ITEM_MIX_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(UNIQUE_ITEM_MIX_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (UNIQUE_ITEM_MIX_SOURCE, UNIQUE_ITEM_MIX_ENCODING, exc))
    if text.encode(UNIQUE_ITEM_MIX_ENCODING) != payload:
        raise TableError("%s: UTF-8 re-encode is not byte-identical" % UNIQUE_ITEM_MIX_SOURCE)
    if text.endswith("\n"):
        raise TableError("%s: unexpected trailing newline" % UNIQUE_ITEM_MIX_SOURCE)
    if text.count("\r\n") != UNIQUE_ITEM_MIX_SOURCE_LINES - 1 or \
            text.count("\n") != UNIQUE_ITEM_MIX_SOURCE_LINES - 1 or \
            text.count("\r") != UNIQUE_ITEM_MIX_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % UNIQUE_ITEM_MIX_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != UNIQUE_ITEM_MIX_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (UNIQUE_ITEM_MIX_SOURCE, len(lines), UNIQUE_ITEM_MIX_SOURCE_LINES))
    rows = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != UNIQUE_ITEM_MIX_SOURCE_FIELDS:
            raise TableError("%s: line %d has %d fields, expected %d"
                             % (UNIQUE_ITEM_MIX_SOURCE, number, len(parts),
                                UNIQUE_ITEM_MIX_SOURCE_FIELDS))
        if any(part == "" or not part.isdigit() or not part.isascii() for part in parts):
            raise TableError("%s: line %d has a non-decimal field: %r"
                             % (UNIQUE_ITEM_MIX_SOURCE, number, parts))
        rows.append(tuple(int(part) for part in parts))
    result_ids = [row[0] for row in rows]
    if len(set(result_ids)) != UNIQUE_ITEM_MIX_ROWS:
        raise TableError("%s: ResultItemId is not 126 distinct values" % UNIQUE_ITEM_MIX_SOURCE)
    if result_ids != sorted(result_ids):
        raise TableError("%s: ResultItemId is not ascending" % UNIQUE_ITEM_MIX_SOURCE)
    if result_ids[0] != UNIQUE_ITEM_MIX_RESULT_ID_MIN or \
            result_ids[-1] != UNIQUE_ITEM_MIX_RESULT_ID_MAX:
        raise TableError("%s: ResultItemId range %d..%d != measured %d..%d"
                         % (UNIQUE_ITEM_MIX_SOURCE, result_ids[0], result_ids[-1],
                            UNIQUE_ITEM_MIX_RESULT_ID_MIN, UNIQUE_ITEM_MIX_RESULT_ID_MAX))
    if any(row[1] != 1 for row in rows):
        raise TableError("%s: ResultCount is not 1 on every row" % UNIQUE_ITEM_MIX_SOURCE)
    if any(row[3] != 1 for row in rows):
        raise TableError("%s: BaseCount is not 1 on every row" % UNIQUE_ITEM_MIX_SOURCE)
    bases = {}
    for row in rows:
        bases[row[2]] = bases.get(row[2], 0) + 1
    if sorted(bases) != list(UNIQUE_ITEM_MIX_BASE_IDS):
        raise TableError("%s: BaseItemId set is not the measured 18 values"
                         % UNIQUE_ITEM_MIX_SOURCE)
    if any(count != UNIQUE_ITEM_MIX_ROWS_PER_BASE for count in bases.values()):
        raise TableError("%s: BaseItemId is not on 7 rows each" % UNIQUE_ITEM_MIX_SOURCE)
    if any(row[4] != row[0] + 1 for row in rows):
        raise TableError("%s: Item1Id is not ResultItemId + 1 on every row"
                         % UNIQUE_ITEM_MIX_SOURCE)
    count_sums = [sum(row[field] for field in range(1, UNIQUE_ITEM_MIX_SOURCE_FIELDS, 2))
                  for row in rows]
    if any(total != UNIQUE_ITEM_MIX_COUNT_SUM for total in count_sums):
        raise TableError("%s: the odd line fields do not sum to %d on every row"
                         % (UNIQUE_ITEM_MIX_SOURCE, UNIQUE_ITEM_MIX_COUNT_SUM))
    histogram_specs = (
        (5, UNIQUE_ITEM_MIX_ITEM1_COUNT_HISTOGRAM),
        (7, UNIQUE_ITEM_MIX_ITEM2_COUNT_HISTOGRAM),
        (9, UNIQUE_ITEM_MIX_ITEM3_COUNT_HISTOGRAM),
        (11, UNIQUE_ITEM_MIX_ITEM4_COUNT_HISTOGRAM),
        (13, UNIQUE_ITEM_MIX_ITEM5_COUNT_HISTOGRAM),
    )
    for field, expected in histogram_specs:
        counts = {}
        for row in rows:
            counts[row[field]] = counts.get(row[field], 0) + 1
        if counts != expected:
            raise TableError("%s: line field %d histogram %r != measured %r"
                             % (UNIQUE_ITEM_MIX_SOURCE, field, counts, expected))
    distinct_specs = ((0, UNIQUE_ITEM_MIX_ROWS), (2, len(UNIQUE_ITEM_MIX_BASE_IDS)),
                      (4, UNIQUE_ITEM_MIX_ROWS), (6, UNIQUE_ITEM_MIX_ITEM2_ID_DISTINCT),
                      (8, UNIQUE_ITEM_MIX_ITEM3_ID_DISTINCT),
                      (10, UNIQUE_ITEM_MIX_ITEM4_ID_DISTINCT),
                      (12, UNIQUE_ITEM_MIX_ITEM5_ID_DISTINCT))
    for field, expected in distinct_specs:
        distinct = len(set(row[field] for row in rows))
        if distinct != expected:
            raise TableError("%s: line field %d has %d distinct values, expected %d"
                             % (UNIQUE_ITEM_MIX_SOURCE, field, distinct, expected))
    provenance = {
        "source": UNIQUE_ITEM_MIX_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": UNIQUE_ITEM_MIX_ENCODING,
        "source_lines": UNIQUE_ITEM_MIX_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "utf8_reencode_identical": True,
    }
    stats = {
        "count_sum": UNIQUE_ITEM_MIX_COUNT_SUM,
        "base_ids": sorted(bases),
        "item_list_hits": {
            "ResultItemId": 31, "BaseItemId": 28, "Item1Id": 31, "Item2Id": 30,
            "Item3Id": 35, "Item4Id": 35, "Item5Id": 35,
        },
        "option_list_hits": {
            "ResultItemId": 126, "BaseItemId": 126, "Item1Id": 126, "Item2Id": 126,
            "Item3Id": 126, "Item4Id": 126, "Item5Id": 126,
        },
    }
    return rows, provenance, stats


def _is_plain_integer_literal(text):
    body = text[1:] if text.startswith("-") else text
    return bool(body) and body.isascii() and body.isdigit()


def load_unique_item_option_list(item_ids):
    """Decode Resource/UniqueItemOptionList.bin (CMHFile 20040308 simple decode, strict UTF-8).

    411 lines x 20 tab fields, CRLF, no trailing newline, no header or blank line.  Columns 1
    and 2 are text (ModelFile, WorldModelFile); columns 0 and 3..19 are canonical decimal
    integers.  Returns [(option_id, model_file, world_model_file, flag1, flag2, mix_base_id,
    value1, ..., value14), ...] in source order plus provenance and stats.  item_ids is the
    ItemList ItemId set used for the cross reference (130/411 resolve).
    """
    path = os.path.join(STUDY, "client", UNIQUE_ITEM_OPTION_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s"
                         % (UNIQUE_ITEM_OPTION_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(UNIQUE_ITEM_OPTION_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (UNIQUE_ITEM_OPTION_SOURCE, UNIQUE_ITEM_OPTION_ENCODING, exc))
    if text.encode(UNIQUE_ITEM_OPTION_ENCODING) != payload:
        raise TableError("%s: UTF-8 re-encode is not byte-identical"
                         % UNIQUE_ITEM_OPTION_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % UNIQUE_ITEM_OPTION_SOURCE)
    if text.count("\r\n") != UNIQUE_ITEM_OPTION_SOURCE_LINES - 1 or \
            text.count("\n") != UNIQUE_ITEM_OPTION_SOURCE_LINES - 1 or \
            text.count("\r") != UNIQUE_ITEM_OPTION_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % UNIQUE_ITEM_OPTION_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != UNIQUE_ITEM_OPTION_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (UNIQUE_ITEM_OPTION_SOURCE, len(lines),
                            UNIQUE_ITEM_OPTION_SOURCE_LINES))
    rows = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != UNIQUE_ITEM_OPTION_SOURCE_FIELDS:
            raise TableError("%s: line %d has %d fields, expected %d"
                             % (UNIQUE_ITEM_OPTION_SOURCE, number, len(parts),
                                UNIQUE_ITEM_OPTION_SOURCE_FIELDS))
        if any(part == "" for part in parts):
            raise TableError("%s: line %d has an empty field: %r"
                             % (UNIQUE_ITEM_OPTION_SOURCE, number, parts))
        values = []
        for column in range(UNIQUE_ITEM_OPTION_SOURCE_FIELDS):
            if column in (1, 2):
                values.append(parts[column])
                continue
            literal = parts[column]
            if not _is_plain_integer_literal(literal) or str(int(literal)) != literal:
                raise TableError("%s: line %d field %d is not a canonical integer literal: %r"
                                 % (UNIQUE_ITEM_OPTION_SOURCE, number, column, literal))
            values.append(int(literal))
        rows.append(tuple(values))
    option_ids = [row[0] for row in rows]
    if len(set(option_ids)) != UNIQUE_ITEM_OPTION_ROWS:
        raise TableError("%s: OptionId is not %d distinct values"
                         % (UNIQUE_ITEM_OPTION_SOURCE, UNIQUE_ITEM_OPTION_ROWS))
    if option_ids != sorted(option_ids):
        raise TableError("%s: OptionId is not ascending" % UNIQUE_ITEM_OPTION_SOURCE)
    if option_ids[0] != UNIQUE_ITEM_OPTION_ID_MIN or \
            option_ids[-1] != UNIQUE_ITEM_OPTION_ID_MAX:
        raise TableError("%s: OptionId range %d..%d != measured %d..%d"
                         % (UNIQUE_ITEM_OPTION_SOURCE, option_ids[0], option_ids[-1],
                            UNIQUE_ITEM_OPTION_ID_MIN, UNIQUE_ITEM_OPTION_ID_MAX))
    model_files = [row[1] for row in rows]
    world_model_files = [row[2] for row in rows]
    if len(set(model_files)) != UNIQUE_ITEM_OPTION_MODEL_DISTINCT or \
            len(set(world_model_files)) != UNIQUE_ITEM_OPTION_MODEL_DISTINCT:
        raise TableError("%s: ModelFile/WorldModelFile are not %d distinct values each"
                         % (UNIQUE_ITEM_OPTION_SOURCE, UNIQUE_ITEM_OPTION_MODEL_DISTINCT))
    if model_files.count("nofile") != UNIQUE_ITEM_OPTION_MODEL_NOFILE or \
            world_model_files.count("nofile") != UNIQUE_ITEM_OPTION_MODEL_NOFILE:
        raise TableError("%s: ModelFile/WorldModelFile 'nofile' count != %d"
                         % (UNIQUE_ITEM_OPTION_SOURCE, UNIQUE_ITEM_OPTION_MODEL_NOFILE))
    suffix_counts = {}
    for model in model_files:
        if model == "nofile":
            continue
        extension = os.path.splitext(model)[1]
        suffix_counts[extension] = suffix_counts.get(extension, 0) + 1
    if suffix_counts != UNIQUE_ITEM_OPTION_MODEL_SUFFIX_HISTOGRAM:
        raise TableError("%s: ModelFile suffix histogram %r != measured %r"
                         % (UNIQUE_ITEM_OPTION_SOURCE, suffix_counts,
                            UNIQUE_ITEM_OPTION_MODEL_SUFFIX_HISTOGRAM))
    same_nofile = 0
    rewrite = 0
    exceptions = []
    for model, world in zip(model_files, world_model_files):
        if model == "nofile":
            if world != "nofile":
                raise TableError("%s: a 'nofile' ModelFile does not have a 'nofile' "
                                 "WorldModelFile" % UNIQUE_ITEM_OPTION_SOURCE)
            same_nofile += 1
        elif world == "w_" + model[2:]:
            rewrite += 1
        else:
            exceptions.append((model, world))
    if same_nofile != UNIQUE_ITEM_OPTION_MODEL_NOFILE or rewrite != 369 or \
            exceptions != [("m65166.chx", "w65166.chx")]:
        raise TableError("%s: WorldModelFile rewrite pattern changed (nofile %d, rewrite %d, "
                         "exceptions %r)" % (UNIQUE_ITEM_OPTION_SOURCE, same_nofile, rewrite,
                                             exceptions))
    flag1 = [row[3] for row in rows]
    flag2 = [row[4] for row in rows]
    if any(value not in (0, 1) for value in flag1) or \
            any(value not in (0, 1) for value in flag2):
        raise TableError("%s: Flag1/Flag2 is not 0/1 only" % UNIQUE_ITEM_OPTION_SOURCE)
    if flag1.count(0) != UNIQUE_ITEM_OPTION_FLAG1_ZERO_ROWS or \
            flag2.count(0) != UNIQUE_ITEM_OPTION_FLAG2_ZERO_ROWS:
        raise TableError("%s: Flag1/Flag2 zero counts changed" % UNIQUE_ITEM_OPTION_SOURCE)
    combinations = {}
    for first, second in zip(flag1, flag2):
        combinations[(first, second)] = combinations.get((first, second), 0) + 1
    if combinations != UNIQUE_ITEM_OPTION_FLAG_COMBINATIONS:
        raise TableError("%s: (Flag1,Flag2) combinations %r != measured %r"
                         % (UNIQUE_ITEM_OPTION_SOURCE, combinations,
                            UNIQUE_ITEM_OPTION_FLAG_COMBINATIONS))
    mix_bases = {}
    for row in rows:
        value = row[5]
        if value != 0:
            mix_bases[value] = mix_bases.get(value, 0) + 1
    if sorted(mix_bases) != list(UNIQUE_ITEM_MIX_BASE_IDS):
        raise TableError("%s: non-zero MixBaseId set is not the 18 UniqueItemMixList "
                         "BaseItemId values" % UNIQUE_ITEM_OPTION_SOURCE)
    if any(count != UNIQUE_ITEM_OPTION_MIX_BASE_ROWS_EACH
           for count in mix_bases.values()):
        raise TableError("%s: a MixBaseId value is not on %d rows"
                         % (UNIQUE_ITEM_OPTION_SOURCE,
                            UNIQUE_ITEM_OPTION_MIX_BASE_ROWS_EACH))
    if sum(mix_bases.values()) != UNIQUE_ITEM_OPTION_MIX_BASE_NONZERO_ROWS:
        raise TableError("%s: MixBaseId non-zero rows != %d"
                         % (UNIQUE_ITEM_OPTION_SOURCE,
                            UNIQUE_ITEM_OPTION_MIX_BASE_NONZERO_ROWS))
    if any(row[3] != 0 or row[4] != 0 for row in rows if row[5] != 0):
        raise TableError("%s: a non-zero MixBaseId row does not have Flag1=0 Flag2=0"
                         % UNIQUE_ITEM_OPTION_SOURCE)
    for offset, (low, high) in enumerate(UNIQUE_ITEM_OPTION_VALUE_RANGES):
        column = 6 + offset
        values = [row[column] for row in rows]
        if (min(values), max(values)) != (low, high):
            raise TableError("%s: line field %d range %d..%d != measured %d..%d"
                             % (UNIQUE_ITEM_OPTION_SOURCE, column, min(values), max(values),
                                low, high))
        if values.count(0) != UNIQUE_ITEM_OPTION_VALUE_ZERO_ROWS[offset]:
            raise TableError("%s: line field %d zero count %d != measured %d"
                             % (UNIQUE_ITEM_OPTION_SOURCE, column, values.count(0),
                                UNIQUE_ITEM_OPTION_VALUE_ZERO_ROWS[offset]))
        if len(set(values)) != UNIQUE_ITEM_OPTION_VALUE_DISTINCT[offset]:
            raise TableError("%s: line field %d distinct count %d != measured %d"
                             % (UNIQUE_ITEM_OPTION_SOURCE, column, len(set(values)),
                                UNIQUE_ITEM_OPTION_VALUE_DISTINCT[offset]))
    for column in UNIQUE_ITEM_OPTION_ZERO_COLUMNS:
        if any(row[column] != 0 for row in rows):
            raise TableError("%s: line field %d is not all zero"
                             % (UNIQUE_ITEM_OPTION_SOURCE, column))
    row_nonzero = {}
    for row in rows:
        count = sum(1 for column in range(6, 20) if row[column] != 0)
        row_nonzero[count] = row_nonzero.get(count, 0) + 1
    if row_nonzero != UNIQUE_ITEM_OPTION_ROW_NONZERO_HISTOGRAM:
        raise TableError("%s: per-row non-zero count histogram %r != measured %r"
                         % (UNIQUE_ITEM_OPTION_SOURCE, row_nonzero,
                            UNIQUE_ITEM_OPTION_ROW_NONZERO_HISTOGRAM))
    mix_rows, _mix_provenance, _mix_stats = load_unique_item_mix_list()
    mix_ids = sorted(set(value for row in mix_rows
                         for column, value in enumerate(row) if column % 2 == 0))
    option_id_set = set(option_ids)
    item_hits = sum(1 for value in option_ids if value in item_ids)
    mix_hits = sum(1 for value in mix_ids if value in option_id_set)
    provenance = {
        "source": UNIQUE_ITEM_OPTION_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": UNIQUE_ITEM_OPTION_ENCODING,
        "source_lines": UNIQUE_ITEM_OPTION_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "utf8_reencode_identical": True,
    }
    stats = {
        "item_list_hits": item_hits,
        "item_list_hits_total": len(option_ids),
        "mix_even_id_hits": mix_hits,
        "mix_even_ids": len(mix_ids),
        "option_ids_in_mix": len([value for value in option_ids if value in set(mix_ids)]),
    }
    return rows, provenance, stats


def _skill_area_disk_check(file_paths):
    """Return (present_count, exact_case_count, on_disk_names) for literal source paths.

    Paths are client-relative; existence is checked under STUDY/client.  Windows lookups are
    case-insensitive, so the on-disk directory is listed and names are compared literally to
    measure both existence and exact-case agreement.
    """
    present = 0
    exact = 0
    on_disk = []
    for rel in file_paths:
        full = os.path.join(STUDY, "client", rel.replace("/", os.sep))
        folder = os.path.dirname(full)
        base = os.path.basename(full)
        names = os.listdir(folder) if os.path.isdir(folder) else []
        matches = [name for name in names if name.lower() == base.lower()]
        if len(matches) == 1 and os.path.isfile(os.path.join(folder, matches[0])):
            present += 1
            on_disk.append(matches[0])
            if matches[0] == base:
                exact += 1
        else:
            on_disk.append(None)
    return present, exact, on_disk


def load_skill_area_list():
    """Decode Resource/SkillAreaList.bin (CMHFile 20040308 simple decode, strict UTF-8).

    3 lines x 2 space-separated fields, CRLF x 2, no trailing newline, no header or blank
    line.  Field 0 is a canonical decimal integer (SkillAreaId), field 1 is a literal
    Resource/SkillArea/*.bsad path.  Returns [(skill_area_id, file_path), ...] in source order
    plus provenance and stats.
    """
    path = os.path.join(STUDY, "client", SKILL_AREA_LIST_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (SKILL_AREA_LIST_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(SKILL_AREA_LIST_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (SKILL_AREA_LIST_SOURCE, SKILL_AREA_LIST_ENCODING, exc))
    if text.encode(SKILL_AREA_LIST_ENCODING) != payload:
        raise TableError("%s: UTF-8 re-encode is not byte-identical" % SKILL_AREA_LIST_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % SKILL_AREA_LIST_SOURCE)
    if text.count("\r\n") != SKILL_AREA_LIST_SOURCE_LINES - 1 or \
            text.count("\n") != SKILL_AREA_LIST_SOURCE_LINES - 1 or \
            text.count("\r") != SKILL_AREA_LIST_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % SKILL_AREA_LIST_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != SKILL_AREA_LIST_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (SKILL_AREA_LIST_SOURCE, len(lines), SKILL_AREA_LIST_SOURCE_LINES))
    rows = []
    for index, line in enumerate(lines):
        number = index + 1
        if "\t" in line:
            raise TableError("%s: line %d contains a tab" % (SKILL_AREA_LIST_SOURCE, number))
        parts = line.split(" ")
        if len(parts) != SKILL_AREA_LIST_SOURCE_FIELDS:
            raise TableError("%s: line %d has %d space-separated fields, expected %d: %r"
                             % (SKILL_AREA_LIST_SOURCE, number, len(parts),
                                SKILL_AREA_LIST_SOURCE_FIELDS, line))
        if any(part == "" for part in parts):
            raise TableError("%s: line %d has an empty field: %r"
                             % (SKILL_AREA_LIST_SOURCE, number, parts))
        literal = parts[0]
        if not _is_plain_integer_literal(literal) or str(int(literal)) != literal:
            raise TableError("%s: line %d field 0 is not a canonical integer literal: %r"
                             % (SKILL_AREA_LIST_SOURCE, number, literal))
        file_path = parts[1]
        if not file_path.startswith("Resource/SkillArea/") or \
                not file_path.endswith(".bsad"):
            raise TableError("%s: line %d field 1 is not a Resource/SkillArea/*.bsad path: %r"
                             % (SKILL_AREA_LIST_SOURCE, number, file_path))
        rows.append((int(literal), file_path))
    ids = [row[0] for row in rows]
    if len(set(ids)) != SKILL_AREA_LIST_ROWS:
        raise TableError("%s: SkillAreaId is not %d distinct values"
                         % (SKILL_AREA_LIST_SOURCE, SKILL_AREA_LIST_ROWS))
    if ids != sorted(ids):
        raise TableError("%s: SkillAreaId is not ascending" % SKILL_AREA_LIST_SOURCE)
    if ids[0] != SKILL_AREA_LIST_ID_MIN or ids[-1] != SKILL_AREA_LIST_ID_MAX:
        raise TableError("%s: SkillAreaId range %d..%d != measured %d..%d"
                         % (SKILL_AREA_LIST_SOURCE, ids[0], ids[-1],
                            SKILL_AREA_LIST_ID_MIN, SKILL_AREA_LIST_ID_MAX))
    paths = [row[1] for row in rows]
    if len(set(paths)) != SKILL_AREA_LIST_PATH_DISTINCT:
        raise TableError("%s: FilePath is not %d distinct values"
                         % (SKILL_AREA_LIST_SOURCE, SKILL_AREA_LIST_PATH_DISTINCT))
    present, exact, on_disk = _skill_area_disk_check(paths)
    if present != SKILL_AREA_LIST_FILES_PRESENT or exact != SKILL_AREA_LIST_FILES_EXACT_CASE:
        raise TableError("%s: disk check changed (present %d/%d, exact-case %d/%d)"
                         % (SKILL_AREA_LIST_SOURCE, present, len(paths), exact, len(paths)))
    if tuple(on_disk) != SKILL_AREA_LIST_ON_DISK_NAMES:
        raise TableError("%s: on-disk names %r != measured %r"
                         % (SKILL_AREA_LIST_SOURCE, tuple(on_disk),
                            SKILL_AREA_LIST_ON_DISK_NAMES))
    file_checks = []
    sizes = []
    for row, disk_name in zip(rows, on_disk):
        full = os.path.join(STUDY, "client", row[1].replace("/", os.sep))
        actual = os.path.join(os.path.dirname(full), disk_name)
        size = os.path.getsize(actual)
        sizes.append(size)
        with open(actual, "rb") as handle:
            head = handle.read(16)
        file_checks.append({
            "skill_area_id": row[0],
            "source_path": row[1],
            "on_disk_name": disk_name,
            "exact_case": disk_name == os.path.basename(row[1]),
            "size_bytes": size,
            "head_hex": head.hex(),
        })
    if tuple(sizes) != SKILL_AREA_LIST_FILE_SIZES:
        raise TableError("%s: referenced file sizes %r != measured %r"
                         % (SKILL_AREA_LIST_SOURCE, tuple(sizes),
                            SKILL_AREA_LIST_FILE_SIZES))
    provenance = {
        "source": SKILL_AREA_LIST_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": SKILL_AREA_LIST_ENCODING,
        "source_lines": SKILL_AREA_LIST_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "utf8_reencode_identical": True,
        "field_separator": "single space",
    }
    stats = {
        "files_present": present,
        "files_exact_case": exact,
        "file_checks": file_checks,
    }
    return rows, provenance, stats


def load_guild_level():
    """Decode Resource/GuildLevel.bin (CMHFile 20040308 simple decode, strict UTF-8).

    4 lines, each one bare canonical decimal integer (no separator), CRLF x 3, no trailing
    newline, no header or blank line.  EntryId is the 1-based line number (the source has no id
    column); Value is the literal integer.  Returns [(entry_id, value), ...] in source order
    plus provenance and stats.
    """
    path = os.path.join(STUDY, "client", GUILD_LEVEL_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (GUILD_LEVEL_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(GUILD_LEVEL_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (GUILD_LEVEL_SOURCE, GUILD_LEVEL_ENCODING, exc))
    if text.encode(GUILD_LEVEL_ENCODING) != payload:
        raise TableError("%s: UTF-8 re-encode is not byte-identical" % GUILD_LEVEL_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % GUILD_LEVEL_SOURCE)
    if text.count("\r\n") != GUILD_LEVEL_SOURCE_LINES - 1 or \
            text.count("\n") != GUILD_LEVEL_SOURCE_LINES - 1 or \
            text.count("\r") != GUILD_LEVEL_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % GUILD_LEVEL_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != GUILD_LEVEL_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (GUILD_LEVEL_SOURCE, len(lines), GUILD_LEVEL_SOURCE_LINES))
    values = []
    for index, line in enumerate(lines):
        number = index + 1
        if line != line.strip() or " " in line or "\t" in line:
            raise TableError("%s: line %d has whitespace or a separator: %r"
                             % (GUILD_LEVEL_SOURCE, number, line))
        if not _is_plain_integer_literal(line) or str(int(line)) != line:
            raise TableError("%s: line %d is not a canonical integer literal: %r"
                             % (GUILD_LEVEL_SOURCE, number, line))
        values.append(int(line))
    if tuple(values) != GUILD_LEVEL_VALUES:
        raise TableError("%s: values %r != measured %r"
                         % (GUILD_LEVEL_SOURCE, tuple(values), GUILD_LEVEL_VALUES))
    if values != sorted(values) or len(set(values)) != GUILD_LEVEL_ROWS:
        raise TableError("%s: values are not %d distinct ascending integers"
                         % (GUILD_LEVEL_SOURCE, GUILD_LEVEL_ROWS))
    rows = [(index + 1, value) for index, value in enumerate(values)]
    provenance = {
        "source": GUILD_LEVEL_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": GUILD_LEVEL_ENCODING,
        "source_lines": GUILD_LEVEL_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "utf8_reencode_identical": True,
        "field_separator": "none (one bare decimal integer per line)",
    }
    stats = {
        "entry_id_min": rows[0][0],
        "entry_id_max": rows[-1][0],
        "value_min": min(values),
        "value_max": max(values),
        "value_distinct": len(set(values)),
        "strictly_ascending": all(values[i] < values[i + 1] for i in range(len(values) - 1)),
    }
    return rows, provenance, stats


def _is_two_decimal_literal(token):
    whole, dot, fraction = token.partition(".")
    return (dot == "." and len(fraction) == 2 and whole.isdigit() and fraction.isdigit()
            and str(int(whole)) == whole)


def load_quest_regen(monster_ids):
    """Decode Resource/QuestScript/QuestRegen.bin (CMHFile 20040308 simple decode, strict UTF-8).

    128 lines = 16 blocks of 8 lines: `$REGENTYPE\\t<n>`, `{`, five tab-led directive lines
    (#CONDITION, #MONSTER, #RADIUS, #ONEPOS, #POSITION) and `}`; CRLF x 127, no trailing
    newline.  Directive lines are split on tabs with empty tokens dropped (the measured source
    places empty tab tokens after #RADIUS, inside #ONEPOS and before the last #POSITION value).
    Returns [(regentype, condition, monster_arg, monster_id, radius, onepos_x, onepos_y,
    pos_type, pos_x, pos_y, pos_tail), ...] in source order plus provenance and stats.
    monster_ids is the MonsterList MonsterId set used for the cross reference (16/16 of the
    16 references resolve).
    """
    path = os.path.join(STUDY, "client", QUEST_REGEN_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (QUEST_REGEN_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(QUEST_REGEN_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (QUEST_REGEN_SOURCE, QUEST_REGEN_ENCODING, exc))
    if text.encode(QUEST_REGEN_ENCODING) != payload:
        raise TableError("%s: UTF-8 re-encode is not byte-identical" % QUEST_REGEN_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % QUEST_REGEN_SOURCE)
    if text.count("\r\n") != QUEST_REGEN_SOURCE_LINES - 1 or \
            text.count("\n") != QUEST_REGEN_SOURCE_LINES - 1 or \
            text.count("\r") != QUEST_REGEN_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % QUEST_REGEN_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != QUEST_REGEN_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (QUEST_REGEN_SOURCE, len(lines), QUEST_REGEN_SOURCE_LINES))
    rows = []
    for block_index in range(QUEST_REGEN_SOURCE_BLOCKS):
        number = block_index + 1
        base = block_index * 8
        head = lines[base]
        if head != "$REGENTYPE\t%d" % number:
            raise TableError("%s: block %d header is not $REGENTYPE\\t%d: %r"
                             % (QUEST_REGEN_SOURCE, number, number, head))
        if lines[base + 1] != "{" or lines[base + 7] != "}":
            raise TableError("%s: block %d is not wrapped in { } on lines %d and %d"
                             % (QUEST_REGEN_SOURCE, number, base + 2, base + 8))
        directives = {}
        for offset in range(5):
            line = lines[base + 2 + offset]
            if not line.startswith("\t") or " " in line:
                raise TableError("%s: block %d line %d is not a tab-indented directive: %r"
                                 % (QUEST_REGEN_SOURCE, number, base + 3 + offset, line))
            tokens = [token for token in line.split("\t") if token != ""]
            tag = QUEST_REGEN_TAG_ORDER[offset]
            if not tokens or tokens[0] != tag:
                raise TableError("%s: block %d line %d expected %s: %r"
                                 % (QUEST_REGEN_SOURCE, number, base + 3 + offset, tag, line))
            directives[tag] = tokens[1:]
        if directives["#CONDITION"] != ["1"]:
            raise TableError("%s: block %d #CONDITION is not 1: %r"
                             % (QUEST_REGEN_SOURCE, number, directives["#CONDITION"]))
        monster = directives["#MONSTER"]
        if monster != ["1", str(QUEST_REGEN_MONSTER_IDS[block_index])]:
            raise TableError("%s: block %d #MONSTER %r != measured ['1', '%d']"
                             % (QUEST_REGEN_SOURCE, number, monster,
                                QUEST_REGEN_MONSTER_IDS[block_index]))
        radius = directives["#RADIUS"]
        if radius != [str(QUEST_REGEN_RADIUS[block_index])]:
            raise TableError("%s: block %d #RADIUS %r != measured [%d]"
                             % (QUEST_REGEN_SOURCE, number, radius,
                                QUEST_REGEN_RADIUS[block_index]))
        one_pos = directives["#ONEPOS"]
        expected_one_pos = list(QUEST_REGEN_ONE_POS[block_index])
        if one_pos != expected_one_pos:
            raise TableError("%s: block %d #ONEPOS %r != measured %r"
                             % (QUEST_REGEN_SOURCE, number, one_pos, expected_one_pos))
        position = directives["#POSITION"]
        if position != [str(value) for value in QUEST_REGEN_POSITION]:
            raise TableError("%s: block %d #POSITION %r != measured %r"
                             % (QUEST_REGEN_SOURCE, number, position,
                                list(QUEST_REGEN_POSITION)))
        if not _is_two_decimal_literal(one_pos[0]) or not _is_two_decimal_literal(one_pos[1]):
            raise TableError("%s: block %d #ONEPOS is not two 2-decimal literals: %r"
                             % (QUEST_REGEN_SOURCE, number, one_pos))
        for token in position:
            if not (_is_plain_integer_literal(token) or _is_two_decimal_literal(token)):
                raise TableError(
                    "%s: block %d #POSITION token is not an integer/2-decimal literal: %r"
                    % (QUEST_REGEN_SOURCE, number, token))
        rows.append((
            number,
            int(directives["#CONDITION"][0]),
            int(monster[0]),
            int(monster[1]),
            int(radius[0]),
            one_pos[0],
            one_pos[1],
            int(position[0]),
            position[1],
            position[2],
            int(position[3]),
        ))
    if len(rows) != QUEST_REGEN_ROWS:
        raise TableError("%s: %d rows != %d"
                         % (QUEST_REGEN_SOURCE, len(rows), QUEST_REGEN_ROWS))
    ref_values = [row[3] for row in rows]
    ref_hits = sum(1 for value in ref_values if value in monster_ids)
    if ref_hits != QUEST_REGEN_ROWS:
        raise TableError("%s: %d/%d MonsterId references are not in MonsterList"
                         % (QUEST_REGEN_SOURCE, ref_hits, len(ref_values)))
    provenance = {
        "source": QUEST_REGEN_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": QUEST_REGEN_ENCODING,
        "source_lines": QUEST_REGEN_SOURCE_LINES,
        "source_blocks": QUEST_REGEN_SOURCE_BLOCKS,
        "block_prefix": "$REGENTYPE",
        "tags": list(QUEST_REGEN_TAG_ORDER),
        "line_ending": "CRLF",
        "trailing_newline": False,
        "utf8_reencode_identical": True,
        "field_separator": "tab (empty tab tokens stripped; directive lines are tab-led)",
    }
    stats = {
        "regentype_min": rows[0][0],
        "regentype_max": rows[-1][0],
        "monster_distinct": len(set(ref_values)),
        "monster_ref_hits": ref_hits,
        "monster_ref_total": len(ref_values),
        "radius_distinct": sorted(set(row[4] for row in rows)),
        "onepos_distinct": len(set((row[5], row[6]) for row in rows)),
        "constant_position": all(
            (row[7], row[8], row[9], row[10]) == (0, "12499.63", "5933.75", 10)
            for row in rows),
    }
    return rows, provenance, stats


def load_ins_dg_rank():
    """Decode Resource/InsDungeonScript/InsDGRankStandard.bin (CMHFile 20040308 simple decode,
    strict UTF-8).

    9 lines x 9 tab-separated bare integers: EntryId then Value1..Value8; CRLF x 8, no trailing
    newline, no header or blank line.  EntryId is 1..9; rows 6-9 repeat row 1's Value1..Value8.
    Returns [(entry_id, value1, ..., value8), ...] in source order plus provenance and stats.
    """
    path = os.path.join(STUDY, "client", INS_DG_RANK_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (INS_DG_RANK_SOURCE, record["reason"]))
    payload = record["decoded"]
    try:
        text = payload.decode(INS_DG_RANK_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (INS_DG_RANK_SOURCE, INS_DG_RANK_ENCODING, exc))
    if text.encode(INS_DG_RANK_ENCODING) != payload:
        raise TableError("%s: UTF-8 re-encode is not byte-identical" % INS_DG_RANK_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % INS_DG_RANK_SOURCE)
    if text.count("\r\n") != INS_DG_RANK_SOURCE_LINES - 1 or \
            text.count("\n") != INS_DG_RANK_SOURCE_LINES - 1 or \
            text.count("\r") != INS_DG_RANK_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % INS_DG_RANK_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != INS_DG_RANK_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (INS_DG_RANK_SOURCE, len(lines), INS_DG_RANK_SOURCE_LINES))
    rows = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != INS_DG_RANK_SOURCE_FIELDS:
            raise TableError("%s: line %d has %d tab fields != %d: %r"
                             % (INS_DG_RANK_SOURCE, number, len(parts),
                                INS_DG_RANK_SOURCE_FIELDS, line))
        values = []
        for part in parts:
            if not _is_plain_integer_literal(part) or str(int(part)) != part:
                raise TableError("%s: line %d field is not a canonical integer literal: %r"
                                 % (INS_DG_RANK_SOURCE, number, part))
            values.append(int(part))
        rows.append(tuple(values))
    if tuple(rows) != INS_DG_RANK_VALUES:
        raise TableError("%s: rows %r != measured %r"
                         % (INS_DG_RANK_SOURCE, tuple(rows), INS_DG_RANK_VALUES))
    if [row[0] for row in rows] != list(range(1, INS_DG_RANK_ROWS + 1)):
        raise TableError("%s: EntryId is not 1..%d"
                         % (INS_DG_RANK_SOURCE, INS_DG_RANK_ROWS))
    for number, row in enumerate(rows, 1):
        values = row[1:]
        if not (values[0] < values[1] < values[2] < values[3]):
            raise TableError("%s: row %d Value1..Value4 are not strictly ascending: %r"
                             % (INS_DG_RANK_SOURCE, number, values))
        if not (values[4] > values[5] > values[6] > values[7]):
            raise TableError("%s: row %d Value5..Value8 are not strictly descending: %r"
                             % (INS_DG_RANK_SOURCE, number, values))
    columns = [list(column) for column in zip(*[row[1:] for row in rows])]
    provenance = {
        "source": INS_DG_RANK_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": INS_DG_RANK_ENCODING,
        "source_lines": INS_DG_RANK_SOURCE_LINES,
        "fields_per_line": INS_DG_RANK_SOURCE_FIELDS,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "utf8_reencode_identical": True,
        "field_separator": "tab",
    }
    stats = {
        "entry_id_min": rows[0][0],
        "entry_id_max": rows[-1][0],
        "value_min": [min(column) for column in columns],
        "value_max": [max(column) for column in columns],
        "value_distinct": [len(set(column)) for column in columns],
        "distinct_rows": len(set(rows)),
        "rows_equal_to_row1": [row[0] for row in rows if row[1:] == rows[0][1:]],
    }
    return rows, provenance, stats


def load_full_moon_rate():
    """Decode Resource/FullMoonRate.bin (CMHFile 20150413 aes-256-ecb-zero-key, strict UTF-8).

    3 lines: '#DUN<TAB><TAB>0', '#CHINESECAKE<TAB>60', '#NOTHING<TAB>40'; CRLF x 2, no trailing
    newline, no header or blank line.  Key is the first tab token with its leading '#' removed;
    Value is the last tab token as a bare canonical integer.  Row 1 has one empty middle token
    between two tabs; rows 2-3 have a single tab.  Returns [(key, value), ...] in source order
    plus provenance and stats.
    """
    path = os.path.join(STUDY, "client", FULL_MOON_RATE_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (FULL_MOON_RATE_SOURCE, record["reason"]))
    if record.get("mode") != FULL_MOON_RATE_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (FULL_MOON_RATE_SOURCE, record.get("mode"), FULL_MOON_RATE_MODE))
    if record.get("version_base") != FULL_MOON_RATE_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (FULL_MOON_RATE_SOURCE, record.get("version_base"),
                            FULL_MOON_RATE_VERSION_BASE))
    payload = record["decoded"]
    try:
        text = payload.decode(FULL_MOON_RATE_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (FULL_MOON_RATE_SOURCE, FULL_MOON_RATE_ENCODING, exc))
    if text.encode(FULL_MOON_RATE_ENCODING) != payload:
        raise TableError("%s: UTF-8 re-encode is not byte-identical" % FULL_MOON_RATE_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % FULL_MOON_RATE_SOURCE)
    if text.count("\r\n") != FULL_MOON_RATE_SOURCE_LINES - 1 or \
            text.count("\n") != FULL_MOON_RATE_SOURCE_LINES - 1 or \
            text.count("\r") != FULL_MOON_RATE_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % FULL_MOON_RATE_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != FULL_MOON_RATE_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (FULL_MOON_RATE_SOURCE, len(lines), FULL_MOON_RATE_SOURCE_LINES))
    rows = []
    empty_token_rows = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) not in (2, 3):
            raise TableError("%s: line %d has %d tab tokens (expected 2 or 3): %r"
                             % (FULL_MOON_RATE_SOURCE, number, len(parts), line))
        if len(parts) == 3:
            if parts[1] != "":
                raise TableError("%s: line %d has a non-empty middle token: %r"
                                 % (FULL_MOON_RATE_SOURCE, number, line))
            empty_token_rows.append(number)
        head = parts[0]
        if not head.startswith("#") or len(head) < 2 or head != "#" + head[1:].strip():
            raise TableError("%s: line %d key token is not a bare #directive: %r"
                             % (FULL_MOON_RATE_SOURCE, number, head))
        key = head[1:]
        value = parts[-1]
        if " " in key or " " in value or not _is_plain_integer_literal(value) or \
                str(int(value)) != value:
            raise TableError("%s: line %d is not #key<TAB>[<TAB>]canonical-int: %r"
                             % (FULL_MOON_RATE_SOURCE, number, line))
        rows.append((key, int(value)))
    if tuple(rows) != FULL_MOON_RATE_VALUES:
        raise TableError("%s: rows %r != measured %r"
                         % (FULL_MOON_RATE_SOURCE, tuple(rows), FULL_MOON_RATE_VALUES))
    if empty_token_rows != [1]:
        raise TableError("%s: empty middle token rows %r != [1]"
                         % (FULL_MOON_RATE_SOURCE, empty_token_rows))
    keys = [row[0] for row in rows]
    if len(set(keys)) != len(keys):
        raise TableError("%s: keys are not distinct: %r" % (FULL_MOON_RATE_SOURCE, keys))
    values = [row[1] for row in rows]
    provenance = {
        "source": FULL_MOON_RATE_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": FULL_MOON_RATE_ENCODING,
        "source_lines": FULL_MOON_RATE_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "utf8_reencode_identical": True,
        "field_separator": "tab",
        "empty_token_rows": list(empty_token_rows),
    }
    stats = {
        "key_distinct": len(set(keys)),
        "value_min": min(values),
        "value_max": max(values),
        "value_distinct": len(set(values)),
        "empty_token_rows": list(empty_token_rows),
    }
    return rows, provenance, stats


def load_flag_npc_info():
    """Decode Resource/FlagNpcInfo.bin (CMHFile 20040308 simple, strict UTF-8). (LXJ-645)

    17 lines (CRLF x 16, no trailing newline): block 1 `#GTDAY_FLG` + 7 single-integer lines,
    one empty line, block 2 `#SGDAY_FLG` + 7 single-integer lines.  Returns
    [(key, (Value1..Value7)), ...] in source order plus provenance and stats.
    """
    path = os.path.join(STUDY, "client", FLAG_NPC_INFO_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (FLAG_NPC_INFO_SOURCE, record["reason"]))
    if record.get("mode") != FLAG_NPC_INFO_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (FLAG_NPC_INFO_SOURCE, record.get("mode"), FLAG_NPC_INFO_MODE))
    if record.get("version_base") != FLAG_NPC_INFO_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (FLAG_NPC_INFO_SOURCE, record.get("version_base"),
                            FLAG_NPC_INFO_VERSION_BASE))
    payload = record["decoded"]
    try:
        text = payload.decode(FLAG_NPC_INFO_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (FLAG_NPC_INFO_SOURCE, FLAG_NPC_INFO_ENCODING, exc))
    if text.encode(FLAG_NPC_INFO_ENCODING) != payload:
        raise TableError("%s: UTF-8 re-encode is not byte-identical" % FLAG_NPC_INFO_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % FLAG_NPC_INFO_SOURCE)
    if text.count("\r\n") != FLAG_NPC_INFO_SOURCE_LINES - 1 or \
            text.count("\n") != FLAG_NPC_INFO_SOURCE_LINES - 1 or \
            text.count("\r") != FLAG_NPC_INFO_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % FLAG_NPC_INFO_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != FLAG_NPC_INFO_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (FLAG_NPC_INFO_SOURCE, len(lines), FLAG_NPC_INFO_SOURCE_LINES))
    rows = []
    blank_lines = []
    index = 0
    for block in range(FLAG_NPC_INFO_ROWS):
        head = lines[index]
        if not head.startswith("#") or len(head) < 2 or head != "#" + head[1:].strip() or \
                " " in head or "\t" in head:
            raise TableError("%s: line %d is not a bare #block key: %r"
                             % (FLAG_NPC_INFO_SOURCE, index + 1, head))
        key = head[1:]
        index += 1
        values = []
        for _ in range(FLAG_NPC_INFO_VALUES_PER_BLOCK):
            raw = lines[index]
            if not _is_plain_integer_literal(raw) or str(int(raw)) != raw:
                raise TableError("%s: line %d is not a canonical decimal integer: %r"
                                 % (FLAG_NPC_INFO_SOURCE, index + 1, raw))
            values.append(int(raw))
            index += 1
        rows.append((key, tuple(values)))
        if block != FLAG_NPC_INFO_ROWS - 1:
            if lines[index] != "":
                raise TableError("%s: line %d is not the expected blank separator: %r"
                                 % (FLAG_NPC_INFO_SOURCE, index + 1, lines[index]))
            blank_lines.append(index + 1)
            index += 1
    if index != len(lines):
        raise TableError("%s: %d trailing line(s) after the last block"
                         % (FLAG_NPC_INFO_SOURCE, len(lines) - index))
    if len(blank_lines) != FLAG_NPC_INFO_BLANK_LINES:
        raise TableError("%s: blank lines %r != %d"
                         % (FLAG_NPC_INFO_SOURCE, blank_lines, FLAG_NPC_INFO_BLANK_LINES))
    if tuple(rows) != FLAG_NPC_INFO_VALUES:
        raise TableError("%s: rows %r != measured %r"
                         % (FLAG_NPC_INFO_SOURCE, tuple(rows), FLAG_NPC_INFO_VALUES))
    keys = [row[0] for row in rows]
    if len(set(keys)) != len(keys):
        raise TableError("%s: keys are not distinct: %r" % (FLAG_NPC_INFO_SOURCE, keys))
    flat_values = [value for _, values in rows for value in values]
    provenance = {
        "source": FLAG_NPC_INFO_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": FLAG_NPC_INFO_ENCODING,
        "source_lines": FLAG_NPC_INFO_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "utf8_reencode_identical": True,
        "block_header_prefix": "#",
        "blocks": len(rows),
        "value_lines": FLAG_NPC_INFO_VALUE_LINES,
        "blank_lines": blank_lines,
    }
    stats = {
        "key_distinct": len(set(keys)),
        "value_lines": len(flat_values),
        "value_min": min(flat_values),
        "value_max": max(flat_values),
        "value_distinct": len(set(flat_values)),
        "blank_lines": blank_lines,
    }
    return rows, provenance, stats


def load_pet_speech_list():
    """Decode Resource/Client/PetSpeechList.bin (CMHFile 20150413, aes, strict GBK). (LXJ-646)

    689 lines (CRLF x 688, no trailing newline), each 2 tab tokens: canonical decimal
    SpeechId (1..762, 689 distinct, ascending) and a double-quoted speech text.
    Returns [(speech_id, speech_text), ...] in source order plus provenance and stats.
    """
    path = os.path.join(STUDY, "client", PET_SPEECH_LIST_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (PET_SPEECH_LIST_SOURCE, record["reason"]))
    if record.get("mode") != PET_SPEECH_LIST_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (PET_SPEECH_LIST_SOURCE, record.get("mode"), PET_SPEECH_LIST_MODE))
    if record.get("version_base") != PET_SPEECH_LIST_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (PET_SPEECH_LIST_SOURCE, record.get("version_base"),
                            PET_SPEECH_LIST_VERSION_BASE))
    payload = record["decoded"]
    try:
        text = payload.decode(PET_SPEECH_LIST_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (PET_SPEECH_LIST_SOURCE, PET_SPEECH_LIST_ENCODING, exc))
    if text.encode(PET_SPEECH_LIST_ENCODING) != payload:
        raise TableError("%s: GBK re-encode is not byte-identical" % PET_SPEECH_LIST_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % PET_SPEECH_LIST_SOURCE)
    if text.count("\r\n") != PET_SPEECH_LIST_SOURCE_LINES - 1 or \
            text.count("\n") != PET_SPEECH_LIST_SOURCE_LINES - 1 or \
            text.count("\r") != PET_SPEECH_LIST_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % PET_SPEECH_LIST_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != PET_SPEECH_LIST_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (PET_SPEECH_LIST_SOURCE, len(lines), PET_SPEECH_LIST_SOURCE_LINES))
    rows = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != PET_SPEECH_LIST_SOURCE_COLUMNS:
            raise TableError("%s: line %d has %d tab tokens (expected %d): %r"
                             % (PET_SPEECH_LIST_SOURCE, number, len(parts),
                                PET_SPEECH_LIST_SOURCE_COLUMNS, line))
        raw_id, raw_text = parts
        if not _is_plain_integer_literal(raw_id) or str(int(raw_id)) != raw_id:
            raise TableError("%s: line %d is not a canonical decimal SpeechId: %r"
                             % (PET_SPEECH_LIST_SOURCE, number, raw_id))
        speech_id = int(raw_id)
        if len(raw_text) < 2 or not raw_text.startswith('"') or not raw_text.endswith('"'):
            raise TableError("%s: line %d speech text is not double-quoted: %r"
                             % (PET_SPEECH_LIST_SOURCE, number, raw_text))
        inner = raw_text[1:-1]
        if '"' in inner:
            raise TableError("%s: line %d speech text contains an inner quote: %r"
                             % (PET_SPEECH_LIST_SOURCE, number, raw_text))
        if inner == "" or inner != inner.strip():
            raise TableError("%s: line %d speech text is empty or padded: %r"
                             % (PET_SPEECH_LIST_SOURCE, number, raw_text))
        rows.append((speech_id, inner))
    if len(rows) != PET_SPEECH_LIST_ROWS:
        raise TableError("%s: %d rows != %d"
                         % (PET_SPEECH_LIST_SOURCE, len(rows), PET_SPEECH_LIST_ROWS))
    ids = [row[0] for row in rows]
    if ids != sorted(ids) or len(set(ids)) != len(ids):
        raise TableError("%s: SpeechId is not strictly ascending / distinct" % PET_SPEECH_LIST_SOURCE)
    if ids[0] != PET_SPEECH_LIST_ID_MIN or ids[-1] != PET_SPEECH_LIST_ID_MAX:
        raise TableError("%s: SpeechId range %d..%d != %d..%d"
                         % (PET_SPEECH_LIST_SOURCE, ids[0], ids[-1], PET_SPEECH_LIST_ID_MIN,
                            PET_SPEECH_LIST_ID_MAX))
    if len(set(ids)) != PET_SPEECH_LIST_ID_DISTINCT:
        raise TableError("%s: %d distinct SpeechId values != %d"
                         % (PET_SPEECH_LIST_SOURCE, len(set(ids)), PET_SPEECH_LIST_ID_DISTINCT))
    missing = sorted(set(range(PET_SPEECH_LIST_ID_MIN, PET_SPEECH_LIST_ID_MAX + 1)) - set(ids))
    gaps = []
    for value in missing:
        if gaps and value == gaps[-1][1] + 1:
            gaps[-1] = (gaps[-1][0], value)
        else:
            gaps.append((value, value))
    if tuple(gaps) != PET_SPEECH_LIST_GAP_RANGES:
        raise TableError("%s: missing SpeechId ranges %r != %r"
                         % (PET_SPEECH_LIST_SOURCE, tuple(gaps), PET_SPEECH_LIST_GAP_RANGES))
    texts = [row[1] for row in rows]
    text_counts = {}
    for value in texts:
        text_counts[value] = text_counts.get(value, 0) + 1
    text_distinct = len(text_counts)
    if text_distinct != PET_SPEECH_LIST_TEXT_DISTINCT:
        raise TableError("%s: %d distinct texts != %d"
                         % (PET_SPEECH_LIST_SOURCE, text_distinct, PET_SPEECH_LIST_TEXT_DISTINCT))
    lengths = [len(value) for value in texts]
    if min(lengths) != PET_SPEECH_LIST_TEXT_MIN_LEN or \
            max(lengths) != PET_SPEECH_LIST_TEXT_MAX_LEN:
        raise TableError("%s: text length %d..%d != %d..%d"
                         % (PET_SPEECH_LIST_SOURCE, min(lengths), max(lengths),
                            PET_SPEECH_LIST_TEXT_MIN_LEN, PET_SPEECH_LIST_TEXT_MAX_LEN))
    comma_rows = sum(1 for value in texts if "," in value)
    if comma_rows != PET_SPEECH_LIST_TEXT_COMMA_ROWS:
        raise TableError("%s: %d texts with a comma != %d"
                         % (PET_SPEECH_LIST_SOURCE, comma_rows, PET_SPEECH_LIST_TEXT_COMMA_ROWS))
    duplicated = [count for count in text_counts.values() if count > 1]
    if len(duplicated) != PET_SPEECH_LIST_TEXT_DUP_VALUES or \
            max(duplicated) != PET_SPEECH_LIST_TEXT_DUP_MAX:
        raise TableError("%s: duplicated text summary (%d values, max %d) != (%d, %d)"
                         % (PET_SPEECH_LIST_SOURCE, len(duplicated), max(duplicated),
                            PET_SPEECH_LIST_TEXT_DUP_VALUES, PET_SPEECH_LIST_TEXT_DUP_MAX))
    anchor_map = dict(rows)
    for speech_id, expected_text in PET_SPEECH_LIST_ANCHOR_TEXT:
        if anchor_map.get(speech_id) != expected_text:
            raise TableError("%s: anchor SpeechId %d text %r != measured %r"
                             % (PET_SPEECH_LIST_SOURCE, speech_id, anchor_map.get(speech_id),
                                expected_text))
    provenance = {
        "source": PET_SPEECH_LIST_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": PET_SPEECH_LIST_ENCODING,
        "source_lines": PET_SPEECH_LIST_SOURCE_LINES,
        "source_columns": PET_SPEECH_LIST_SOURCE_COLUMNS,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "gbk_reencode_identical": True,
        "field_separator": "tab",
        "quoted_text_rows": len(rows),
        "inner_quote_rows": 0,
    }
    stats = {
        "id_min": ids[0],
        "id_max": ids[-1],
        "id_distinct": len(set(ids)),
        "gap_ranges": [span for span in gaps],
        "missing_id_total": len(missing),
        "text_distinct": text_distinct,
        "text_min_len": min(lengths),
        "text_max_len": max(lengths),
        "text_comma_rows": comma_rows,
        "text_dup_values": len(duplicated),
        "text_dup_max": max(duplicated),
    }
    return rows, provenance, stats


def load_mod_list(spec):
    """Decode one Resource/Client/ModList_<K>.bin (CMHFile, strict CP949). (LXJ-647)

    Layout: header chx line, declared count line, then one file-name token per entry line
    (CRLF, no trailing newline). Validates mode/version_base/sha256/encoding/line count,
    header chx, declared count == entries, entry token shape, exact/lower distinct counts,
    duplicate summary, extension histogram, length range and anchor entries. Returns
    [(entry_index, mod_file), ...] in source order (entry_index 0-based) plus provenance
    and stats.
    """
    source = spec["source"]
    path = os.path.join(STUDY, "client", source.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (source, record["reason"]))
    if record.get("mode") != spec["mode"]:
        raise TableError("%s: decode mode %r != %r"
                         % (source, record.get("mode"), spec["mode"]))
    if record.get("version_base") != spec["version_base"]:
        raise TableError("%s: version base %r != %r"
                         % (source, record.get("version_base"), spec["version_base"]))
    payload = record["decoded"]
    if len(data) != spec["source_bytes"] or len(payload) != spec["decoded_bytes"]:
        raise TableError("%s: sizes %d -> %d != %d -> %d"
                         % (source, len(data), len(payload), spec["source_bytes"],
                            spec["decoded_bytes"]))
    if sha256_bytes(data) != spec["source_sha256"]:
        raise TableError("%s: source sha256 %s != %s"
                         % (source, sha256_bytes(data), spec["source_sha256"]))
    if sha256_bytes(payload) != spec["decoded_sha256"]:
        raise TableError("%s: decoded sha256 %s != %s"
                         % (source, sha256_bytes(payload), spec["decoded_sha256"]))
    try:
        text = payload.decode(MOD_LIST_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s" % (source, MOD_LIST_ENCODING, exc))
    if text.encode(MOD_LIST_ENCODING) != payload:
        raise TableError("%s: CP949 re-encode is not byte-identical" % source)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % source)
    if text.count("\r\n") != spec["source_lines"] - 1 or \
            text.count("\n") != spec["source_lines"] - 1 or \
            text.count("\r") != spec["source_lines"] - 1:
        raise TableError("%s: expected CRLF line endings only" % source)
    lines = text.split("\r\n")
    if len(lines) != spec["source_lines"]:
        raise TableError("%s: %d lines != %d"
                         % (source, len(lines), spec["source_lines"]))
    head = lines[0]
    if head != spec["head_chx"]:
        raise TableError("%s: header chx %r != %r" % (source, head, spec["head_chx"]))
    declared = lines[1]
    if not _is_plain_integer_literal(declared) or str(int(declared)) != declared:
        raise TableError("%s: count line is not a canonical decimal integer: %r"
                         % (source, declared))
    if int(declared) != spec["declared_count"]:
        raise TableError("%s: declared count %s != %d"
                         % (source, declared, spec["declared_count"]))
    entries = lines[MOD_LIST_HEADER_LINES:]
    if len(entries) != spec["rows"]:
        raise TableError("%s: %d entry lines != %d"
                         % (source, len(entries), spec["rows"]))
    rows = []
    for index, entry in enumerate(entries):
        if entry == "" or entry != entry.strip():
            raise TableError("%s: entry %d is empty or padded: %r" % (source, index, entry))
        if "\t" in entry or "/" in entry or "\\" in entry:
            raise TableError("%s: entry %d has a tab or path separator: %r"
                             % (source, index, entry))
        rows.append((index, entry))
    values = [name for _, name in rows]
    groups = {}
    for index, name in rows:
        groups.setdefault(name, []).append(index)
    duplicated = {}
    for name, indices in groups.items():
        if len(indices) > 1:
            duplicated[name] = indices
    ordered_duplicates = sorted(duplicated.items(), key=lambda item: (-len(item[1]),
                                                                      item[0].lower()))
    measured_duplicates = tuple((name, len(indices)) for name, indices in ordered_duplicates)
    if measured_duplicates != spec["duplicate_counts"]:
        raise TableError("%s: duplicate summary %r != %r"
                         % (source, measured_duplicates, spec["duplicate_counts"]))
    if sum(count for _, count in measured_duplicates) != spec["duplicate_rows"]:
        raise TableError("%s: duplicate row total differs from %d"
                         % (source, spec["duplicate_rows"]))
    if (max([count for _, count in measured_duplicates] or [1])) != spec["duplicate_max"]:
        raise TableError("%s: duplicate maximum differs from %d"
                         % (source, spec["duplicate_max"]))
    distinct_exact = len(groups)
    distinct_lower = len(set(name.lower() for name in values))
    if distinct_exact != spec["distinct"] or distinct_lower != spec["distinct"]:
        raise TableError("%s: distinct exact/lower %d/%d != %d/%d"
                         % (source, distinct_exact, distinct_lower, spec["distinct"],
                            spec["distinct"]))
    lengths = [len(name) for name in values]
    if (min(lengths), max(lengths)) != spec["lengths"]:
        raise TableError("%s: entry length %d..%d != %d..%d"
                         % (source, min(lengths), max(lengths), spec["lengths"][0],
                            spec["lengths"][1]))
    ext_counts = {}
    for name in values:
        ext = os.path.splitext(name)[1]
        ext_counts[ext] = ext_counts.get(ext, 0) + 1
    measured_ext = dict((ext, ext_counts.get(ext, 0)) for ext in MOD_LIST_EXT_ORDER)
    if measured_ext != dict(spec["extension_counts"]) or \
            set(ext_counts) != set(ext for ext, count in spec["extension_counts"] if count):
        raise TableError("%s: extension histogram %r != %r"
                         % (source, measured_ext, dict(spec["extension_counts"])))
    by_index = dict(rows)
    for entry_index, expected in spec["anchors"]:
        if by_index.get(entry_index) != expected:
            raise TableError("%s: anchor entry %d %r != measured %r"
                             % (source, entry_index, by_index.get(entry_index), expected))
    provenance = {
        "source": source,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "source_bytes": len(data),
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": MOD_LIST_ENCODING,
        "source_lines": spec["source_lines"],
        "source_columns": MOD_LIST_SOURCE_COLUMNS,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "cp949_reencode_identical": True,
        "field_separator": "one token per line",
        "header_lines": MOD_LIST_HEADER_LINES,
        "header_chx": head,
        "declared_count": int(declared),
        "declared_count_matches_entries": True,
    }
    stats = {
        "entry_min": rows[0][0],
        "entry_max": rows[-1][0],
        "head_chx": head,
        "declared_count": int(declared),
        "distinct_exact": distinct_exact,
        "distinct_lower": distinct_lower,
        "duplicate_groups": len(measured_duplicates),
        "duplicate_rows": sum(count for _, count in measured_duplicates),
        "duplicate_max": max([count for _, count in measured_duplicates] or [1]),
        "duplicate_detail": ordered_duplicates,
        "extension_counts": measured_ext,
        "length_min": min(lengths),
        "length_max": max(lengths),
    }
    return rows, provenance, stats


def load_char_make_list(spec):
    """Decode one Resource/Client/FaceList_<K>.bin or HairList_<K>.bin (CMHFile simple). (LXJ-648)

    Layout: declared count line '8', then one file-name token per entry line (8 entries), CRLF.
    FaceList_M/W end with a trailing blank line (CRLF x 10); HairList_M/W end with a single CRLF
    (CRLF x 9). Validates mode/version_base/sha256/encoding/line count/declared count, entry
    token shape, distinct counts, extension histogram, length range and anchor entries. Returns
    [(entry_index, mod_file), ...] (0-based) plus provenance and stats.
    """
    source = spec["source"]
    path = os.path.join(STUDY, "client", source.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (source, record["reason"]))
    if record.get("mode") != spec["mode"]:
        raise TableError("%s: decode mode %r != %r"
                         % (source, record.get("mode"), spec["mode"]))
    if record.get("version_base") != spec["version_base"]:
        raise TableError("%s: version base %r != %r"
                         % (source, record.get("version_base"), spec["version_base"]))
    payload = record["decoded"]
    if len(data) != spec["source_bytes"] or len(payload) != spec["decoded_bytes"]:
        raise TableError("%s: sizes %d -> %d != %d -> %d"
                         % (source, len(data), len(payload), spec["source_bytes"],
                            spec["decoded_bytes"]))
    if sha256_bytes(data) != spec["source_sha256"]:
        raise TableError("%s: source sha256 %s != %s"
                         % (source, sha256_bytes(data), spec["source_sha256"]))
    if sha256_bytes(payload) != spec["decoded_sha256"]:
        raise TableError("%s: decoded sha256 %s != %s"
                         % (source, sha256_bytes(payload), spec["decoded_sha256"]))
    try:
        text = payload.decode(CHAR_MAKE_LIST_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s" % (source, CHAR_MAKE_LIST_ENCODING, exc))
    if text.encode(CHAR_MAKE_LIST_ENCODING) != payload:
        raise TableError("%s: CP949 re-encode is not byte-identical" % source)
    if not text.endswith("\r\n"):
        raise TableError("%s: expected a trailing CRLF" % source)
    if text.count("\r\n") != spec["source_lines"] or \
            text.count("\n") != spec["source_lines"] or \
            text.count("\r") != spec["source_lines"]:
        raise TableError("%s: expected %d CRLF line endings only"
                         % (source, spec["source_lines"]))
    lines = text[:-2].split("\r\n")
    if len(lines) != spec["source_lines"]:
        raise TableError("%s: %d lines != %d"
                         % (source, len(lines), spec["source_lines"]))
    if lines[-1] == "" and not spec["trailing_blank_line"]:
        raise TableError("%s: unexpected trailing blank line" % source)
    if lines[-1] != "" and spec["trailing_blank_line"]:
        raise TableError("%s: expected a trailing blank line" % source)
    declared = lines[0]
    if not _is_plain_integer_literal(declared) or str(int(declared)) != declared:
        raise TableError("%s: count line is not a canonical decimal integer: %r"
                         % (source, declared))
    if int(declared) != spec["declared_count"]:
        raise TableError("%s: declared count %s != %d"
                         % (source, declared, spec["declared_count"]))
    entries = lines[1:-1] if spec["trailing_blank_line"] else lines[1:]
    if len(entries) != spec["rows"]:
        raise TableError("%s: %d entry lines != %d"
                         % (source, len(entries), spec["rows"]))
    rows = []
    for index, entry in enumerate(entries):
        if entry == "" or entry != entry.strip():
            raise TableError("%s: entry %d is empty or padded: %r" % (source, index, entry))
        if "\t" in entry or "/" in entry or "\\" in entry:
            raise TableError("%s: entry %d has a tab or path separator: %r"
                             % (source, index, entry))
        rows.append((index, entry))
    values = [name for _, name in rows]
    groups = {}
    for index, name in rows:
        groups.setdefault(name, []).append(index)
    duplicated = {}
    for name, indices in groups.items():
        if len(indices) > 1:
            duplicated[name] = indices
    ordered_duplicates = sorted(duplicated.items(), key=lambda item: (-len(item[1]),
                                                                      item[0].lower()))
    measured_duplicates = tuple((name, len(indices)) for name, indices in ordered_duplicates)
    if measured_duplicates != spec["duplicate_counts"]:
        raise TableError("%s: duplicate summary %r != %r"
                         % (source, measured_duplicates, spec["duplicate_counts"]))
    if sum(count for _, count in measured_duplicates) != spec["duplicate_rows"]:
        raise TableError("%s: duplicate row total differs from %d"
                         % (source, spec["duplicate_rows"]))
    if (max([count for _, count in measured_duplicates] or [1])) != spec["duplicate_max"]:
        raise TableError("%s: duplicate maximum differs from %d"
                         % (source, spec["duplicate_max"]))
    distinct_exact = len(groups)
    distinct_lower = len(set(name.lower() for name in values))
    if distinct_exact != spec["distinct"] or distinct_lower != spec["distinct"]:
        raise TableError("%s: distinct exact/lower %d/%d != %d/%d"
                         % (source, distinct_exact, distinct_lower, spec["distinct"],
                            spec["distinct"]))
    lengths = [len(name) for name in values]
    if (min(lengths), max(lengths)) != spec["lengths"]:
        raise TableError("%s: entry length %d..%d != %d..%d"
                         % (source, min(lengths), max(lengths), spec["lengths"][0],
                            spec["lengths"][1]))
    ext_counts = {}
    for name in values:
        ext = os.path.splitext(name)[1]
        ext_counts[ext] = ext_counts.get(ext, 0) + 1
    measured_ext = dict((ext, ext_counts.get(ext, 0)) for ext in CHAR_MAKE_LIST_EXT_ORDER)
    if measured_ext != dict(spec["extension_counts"]) or \
            set(ext_counts) != set(ext for ext, count in spec["extension_counts"] if count):
        raise TableError("%s: extension histogram %r != %r"
                         % (source, measured_ext, dict(spec["extension_counts"])))
    by_index = dict(rows)
    for entry_index, expected in spec["anchors"]:
        if by_index.get(entry_index) != expected:
            raise TableError("%s: anchor entry %d %r != measured %r"
                             % (source, entry_index, by_index.get(entry_index), expected))
    provenance = {
        "source": source,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "source_bytes": len(data),
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": CHAR_MAKE_LIST_ENCODING,
        "source_lines": spec["source_lines"],
        "source_columns": CHAR_MAKE_LIST_SOURCE_COLUMNS,
        "line_ending": "CRLF",
        "crlf_count": spec["source_lines"],
        "trailing_newline": True,
        "trailing_blank_line": spec["trailing_blank_line"],
        "cp949_reencode_identical": True,
        "field_separator": "one token per line",
        "header_lines": CHAR_MAKE_LIST_HEADER_LINES,
        "declared_count": int(declared),
        "declared_count_matches_entries": True,
    }
    stats = {
        "entry_min": rows[0][0],
        "entry_max": rows[-1][0],
        "declared_count": int(declared),
        "distinct_exact": distinct_exact,
        "distinct_lower": distinct_lower,
        "duplicate_groups": len(measured_duplicates),
        "duplicate_rows": sum(count for _, count in measured_duplicates),
        "duplicate_max": max([count for _, count in measured_duplicates] or [1]),
        "duplicate_detail": ordered_duplicates,
        "extension_counts": measured_ext,
        "length_min": min(lengths),
        "length_max": max(lengths),
        "trailing_blank_line": spec["trailing_blank_line"],
    }
    return rows, provenance, stats


def load_physique_hair_list():
    """Decode Resource/Client/PhysiqueHairList.bin (CMHFile 20230131 aes-256-ecb-zero-key).

    (LXJ-648) 193 CRLF lines x 2 tab tokens, no header/comment/blank line, no trailing newline.
    Token 0 in {0,1} (contiguous blocks 98/95), token 1 a 5-digit id (104 distinct, 51178..65334).
    Validates mode/version_base/sha256/encoding/line count/token shapes/gender blocks/distinct
    ids/id range/anchors. Returns [(entry_index, gender, item_id), ...] plus provenance and stats.
    """
    source = PHYSIQUE_HAIR_LIST_SOURCE
    path = os.path.join(STUDY, "client", source.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (source, record["reason"]))
    if record.get("mode") != PHYSIQUE_HAIR_LIST_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (source, record.get("mode"), PHYSIQUE_HAIR_LIST_MODE))
    if record.get("version_base") != PHYSIQUE_HAIR_LIST_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (source, record.get("version_base"),
                            PHYSIQUE_HAIR_LIST_VERSION_BASE))
    payload = record["decoded"]
    if len(data) != PHYSIQUE_HAIR_LIST_SOURCE_BYTES or \
            len(payload) != PHYSIQUE_HAIR_LIST_DECODED_BYTES:
        raise TableError("%s: sizes %d -> %d != %d -> %d"
                         % (source, len(data), len(payload),
                            PHYSIQUE_HAIR_LIST_SOURCE_BYTES,
                            PHYSIQUE_HAIR_LIST_DECODED_BYTES))
    if sha256_bytes(data) != PHYSIQUE_HAIR_LIST_SOURCE_SHA256:
        raise TableError("%s: source sha256 %s != %s"
                         % (source, sha256_bytes(data), PHYSIQUE_HAIR_LIST_SOURCE_SHA256))
    if sha256_bytes(payload) != PHYSIQUE_HAIR_LIST_DECODED_SHA256:
        raise TableError("%s: decoded sha256 %s != %s"
                         % (source, sha256_bytes(payload),
                            PHYSIQUE_HAIR_LIST_DECODED_SHA256))
    try:
        text = payload.decode(PHYSIQUE_HAIR_LIST_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (source, PHYSIQUE_HAIR_LIST_ENCODING, exc))
    if text.encode(PHYSIQUE_HAIR_LIST_ENCODING) != payload:
        raise TableError("%s: CP949 re-encode is not byte-identical" % source)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % source)
    if text.count("\r\n") != PHYSIQUE_HAIR_LIST_SOURCE_LINES - 1 or \
            text.count("\n") != PHYSIQUE_HAIR_LIST_SOURCE_LINES - 1 or \
            text.count("\r") != PHYSIQUE_HAIR_LIST_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % source)
    lines = text.split("\r\n")
    if len(lines) != PHYSIQUE_HAIR_LIST_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (source, len(lines), PHYSIQUE_HAIR_LIST_SOURCE_LINES))
    rows = []
    gender_counts = {}
    for index, line in enumerate(lines):
        tokens = line.split("\t")
        if len(tokens) != PHYSIQUE_HAIR_LIST_SOURCE_COLUMNS:
            raise TableError("%s: line %d has %d tokens != %d"
                             % (source, index, len(tokens),
                                PHYSIQUE_HAIR_LIST_SOURCE_COLUMNS))
        gender_text, item_text = tokens
        if gender_text not in ("0", "1"):
            raise TableError("%s: line %d token 0 %r not in {0,1}"
                             % (source, index, gender_text))
        if not _is_plain_integer_literal(item_text) or len(item_text) != \
                PHYSIQUE_HAIR_LIST_ITEM_ID_DIGITS:
            raise TableError("%s: line %d token 1 is not a %d-digit decimal id: %r"
                             % (source, index, PHYSIQUE_HAIR_LIST_ITEM_ID_DIGITS, item_text))
        gender = int(gender_text)
        item_id = int(item_text)
        gender_counts[gender] = gender_counts.get(gender, 0) + 1
        rows.append((index, gender, item_id))
    if len(rows) != PHYSIQUE_HAIR_LIST_ROWS:
        raise TableError("%s: %d rows != %d" % (source, len(rows), PHYSIQUE_HAIR_LIST_ROWS))
    measured_counts = tuple((gender, gender_counts.get(gender, 0))
                            for gender, _ in PHYSIQUE_HAIR_LIST_GENDER_COUNTS)
    if measured_counts != PHYSIQUE_HAIR_LIST_GENDER_COUNTS or \
            set(gender_counts) != set(gender for gender, _ in PHYSIQUE_HAIR_LIST_GENDER_COUNTS):
        raise TableError("%s: gender counts %r != %r"
                         % (source, measured_counts, PHYSIQUE_HAIR_LIST_GENDER_COUNTS))
    blocks = []
    for gender, _ in PHYSIQUE_HAIR_LIST_GENDER_COUNTS:
        indices = [index for index, value, _ in rows if value == gender]
        blocks.append((gender, indices[0], indices[-1]))
        if indices != list(range(indices[0], indices[-1] + 1)):
            raise TableError("%s: gender %d block is not contiguous" % (source, gender))
    if tuple(blocks) != PHYSIQUE_HAIR_LIST_GENDER_BLOCKS:
        raise TableError("%s: gender blocks %r != %r"
                         % (source, tuple(blocks), PHYSIQUE_HAIR_LIST_GENDER_BLOCKS))
    pairs = [(gender, item_id) for _, gender, item_id in rows]
    if len(set(pairs)) != len(pairs):
        raise TableError("%s: duplicate (Gender, ItemId) pair" % source)
    item_ids = [item_id for _, _, item_id in rows]
    if len(set(item_ids)) != PHYSIQUE_HAIR_LIST_DISTINCT_ITEM_IDS:
        raise TableError("%s: %d distinct ItemId != %d"
                         % (source, len(set(item_ids)),
                            PHYSIQUE_HAIR_LIST_DISTINCT_ITEM_IDS))
    if (min(item_ids), max(item_ids)) != (PHYSIQUE_HAIR_LIST_ITEM_ID_MIN,
                                          PHYSIQUE_HAIR_LIST_ITEM_ID_MAX):
        raise TableError("%s: ItemId range %d..%d != %d..%d"
                         % (source, min(item_ids), max(item_ids),
                            PHYSIQUE_HAIR_LIST_ITEM_ID_MIN, PHYSIQUE_HAIR_LIST_ITEM_ID_MAX))
    by_index = dict((index, (gender, item_id)) for index, gender, item_id in rows)
    for entry_index, gender, item_id in PHYSIQUE_HAIR_LIST_ANCHORS:
        if by_index.get(entry_index) != (gender, item_id):
            raise TableError("%s: anchor row %d %r != measured %r"
                             % (source, entry_index, by_index.get(entry_index),
                                (gender, item_id)))
    provenance = {
        "source": source,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "source_bytes": len(data),
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": PHYSIQUE_HAIR_LIST_ENCODING,
        "source_lines": PHYSIQUE_HAIR_LIST_SOURCE_LINES,
        "source_columns": PHYSIQUE_HAIR_LIST_SOURCE_COLUMNS,
        "line_ending": "CRLF",
        "crlf_count": PHYSIQUE_HAIR_LIST_SOURCE_LINES - 1,
        "trailing_newline": False,
        "cp949_reencode_identical": True,
        "field_separator": "TAB",
        "header_lines": 0,
    }
    stats = {
        "entry_min": rows[0][0],
        "entry_max": rows[-1][0],
        "gender_counts": measured_counts,
        "gender_blocks": tuple(blocks),
        "distinct_item_ids": len(set(item_ids)),
        "item_id_min": min(item_ids),
        "item_id_max": max(item_ids),
    }
    return rows, provenance, stats


def load_chx_list(spec):
    """Decode Resource/Client/ItemChxList.bin or NpcChxList.bin (CMHFile simple). (LXJ-649)

    Layout: declared count line, then one .chx file-name token per entry line, CRLF, no trailing
    newline. Validates mode/version_base/sha256/encoding/line count/declared count, token shape,
    distinct counts, duplicate summary, extension histogram, length range and anchor entries.
    Returns [(entry_index, file_name), ...] (0-based) plus provenance and stats.
    """
    source = spec["source"]
    path = os.path.join(STUDY, "client", source.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (source, record["reason"]))
    if record.get("mode") != CHX_LIST_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (source, record.get("mode"), CHX_LIST_MODE))
    if record.get("version_base") != CHX_LIST_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (source, record.get("version_base"), CHX_LIST_VERSION_BASE))
    payload = record["decoded"]
    if len(data) != spec["source_bytes"] or len(payload) != spec["decoded_bytes"]:
        raise TableError("%s: sizes %d -> %d != %d -> %d"
                         % (source, len(data), len(payload), spec["source_bytes"],
                            spec["decoded_bytes"]))
    if sha256_bytes(data) != spec["source_sha256"]:
        raise TableError("%s: source sha256 %s != %s"
                         % (source, sha256_bytes(data), spec["source_sha256"]))
    if sha256_bytes(payload) != spec["decoded_sha256"]:
        raise TableError("%s: decoded sha256 %s != %s"
                         % (source, sha256_bytes(payload), spec["decoded_sha256"]))
    try:
        text = payload.decode(CHX_LIST_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s" % (source, CHX_LIST_ENCODING, exc))
    if text.encode(CHX_LIST_ENCODING) != payload:
        raise TableError("%s: %s re-encode is not byte-identical" % (source, CHX_LIST_ENCODING))
    if text.endswith("\r\n") != spec["trailing_newline"]:
        raise TableError("%s: trailing newline %r != expected %r"
                         % (source, text.endswith("\r\n"), spec["trailing_newline"]))
    if text.count("\r\n") != spec["crlf_count"] or \
            text.count("\n") != spec["crlf_count"] or \
            text.count("\r") != spec["crlf_count"]:
        raise TableError("%s: expected %d CRLF line endings only"
                         % (source, spec["crlf_count"]))
    lines = (text[:-2] if spec["trailing_newline"] else text).split("\r\n")
    if len(lines) != spec["source_lines"]:
        raise TableError("%s: %d lines != %d"
                         % (source, len(lines), spec["source_lines"]))
    declared = lines[0]
    if not _is_plain_integer_literal(declared) or str(int(declared)) != declared:
        raise TableError("%s: count line is not a canonical decimal integer: %r"
                         % (source, declared))
    if int(declared) != spec["declared_count"]:
        raise TableError("%s: declared count %s != %d"
                         % (source, declared, spec["declared_count"]))
    entries = lines[1:]
    if len(entries) != spec["rows"]:
        raise TableError("%s: %d entry lines != %d"
                         % (source, len(entries), spec["rows"]))
    rows = []
    for index, entry in enumerate(entries):
        if entry == "" or entry != entry.strip():
            raise TableError("%s: entry %d is empty or padded: %r" % (source, index, entry))
        if "\t" in entry or "/" in entry or "\\" in entry:
            raise TableError("%s: entry %d has a tab or path separator: %r"
                             % (source, index, entry))
        rows.append((index, entry))
    values = [name for _, name in rows]
    groups = {}
    for index, name in rows:
        groups.setdefault(name, []).append(index)
    duplicated = {}
    for name, indices in groups.items():
        if len(indices) > 1:
            duplicated[name] = indices
    ordered_duplicates = sorted(duplicated.items(), key=lambda item: (-len(item[1]),
                                                                      item[0].lower()))
    measured_duplicates = tuple((name, len(indices)) for name, indices in ordered_duplicates)
    if measured_duplicates != spec["duplicate_counts"]:
        raise TableError("%s: duplicate summary %r != %r"
                         % (source, measured_duplicates, spec["duplicate_counts"]))
    if sum(count for _, count in measured_duplicates) != spec["duplicate_rows"]:
        raise TableError("%s: duplicate row total differs from %d"
                         % (source, spec["duplicate_rows"]))
    if (max([count for _, count in measured_duplicates] or [1])) != spec["duplicate_max"]:
        raise TableError("%s: duplicate maximum differs from %d"
                         % (source, spec["duplicate_max"]))
    distinct_exact = len(groups)
    distinct_lower = len(set(name.lower() for name in values))
    if distinct_exact != spec["distinct"] or distinct_lower != spec["distinct"]:
        raise TableError("%s: distinct exact/lower %d/%d != %d/%d"
                         % (source, distinct_exact, distinct_lower, spec["distinct"],
                            spec["distinct"]))
    lengths = [len(name) for name in values]
    if (min(lengths), max(lengths)) != spec["lengths"]:
        raise TableError("%s: entry length %d..%d != %d..%d"
                         % (source, min(lengths), max(lengths), spec["lengths"][0],
                            spec["lengths"][1]))
    ext_counts = {}
    for name in values:
        ext = os.path.splitext(name)[1]
        ext_counts[ext] = ext_counts.get(ext, 0) + 1
    measured_ext = dict((ext, ext_counts.get(ext, 0)) for ext in CHX_LIST_EXTENSION_ORDER)
    if measured_ext != dict(spec["extension_counts"]) or \
            set(ext_counts) != set(ext for ext, count in spec["extension_counts"] if count):
        raise TableError("%s: extension histogram %r != %r"
                         % (source, measured_ext, dict(spec["extension_counts"])))
    by_index = dict(rows)
    for entry_index, expected in spec["anchors"]:
        if by_index.get(entry_index) != expected:
            raise TableError("%s: anchor entry %d %r != measured %r"
                             % (source, entry_index, by_index.get(entry_index), expected))
    provenance = {
        "source": source,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "source_bytes": len(data),
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": CHX_LIST_ENCODING,
        "source_lines": spec["source_lines"],
        "source_columns": CHX_LIST_SOURCE_COLUMNS,
        "line_ending": "CRLF",
        "crlf_count": spec["crlf_count"],
        "trailing_newline": spec["trailing_newline"],
        "trailing_blank_line": False,
        "utf8_reencode_identical": True,
        "field_separator": "one token per line",
        "header_lines": CHX_LIST_HEADER_LINES,
        "declared_count": int(declared),
        "declared_count_matches_entries": True,
    }
    stats = {
        "entry_min": rows[0][0],
        "entry_max": rows[-1][0],
        "declared_count": int(declared),
        "crlf_count": spec["crlf_count"],
        "distinct_exact": distinct_exact,
        "distinct_lower": distinct_lower,
        "duplicate_groups": len(measured_duplicates),
        "duplicate_rows": sum(count for _, count in measured_duplicates),
        "duplicate_max": max([count for _, count in measured_duplicates] or [1]),
        "duplicate_detail": ordered_duplicates,
        "extension_counts": measured_ext,
        "length_min": min(lengths),
        "length_max": max(lengths),
    }
    return rows, provenance, stats


def load_titan_break_list():
    """Decode Resource/TitanBreakList.bin (CMHFile 20040308 simple, strict UTF-8). (LXJ-649)

    One CRLF line holding the single canonical decimal integer token 100, with a trailing CRLF.
    Validates mode/version_base/sha256/encoding/line count/token shape/value. Returns
    [(entry_index, value), ...] (0-based) plus provenance and stats.
    """
    source = TITAN_BREAK_LIST_SOURCE
    path = os.path.join(STUDY, "client", source.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (source, record["reason"]))
    if record.get("mode") != TITAN_BREAK_LIST_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (source, record.get("mode"), TITAN_BREAK_LIST_MODE))
    if record.get("version_base") != TITAN_BREAK_LIST_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (source, record.get("version_base"), TITAN_BREAK_LIST_VERSION_BASE))
    payload = record["decoded"]
    if len(data) != TITAN_BREAK_LIST_SOURCE_BYTES or \
            len(payload) != TITAN_BREAK_LIST_DECODED_BYTES:
        raise TableError("%s: sizes %d -> %d != %d -> %d"
                         % (source, len(data), len(payload), TITAN_BREAK_LIST_SOURCE_BYTES,
                            TITAN_BREAK_LIST_DECODED_BYTES))
    if sha256_bytes(data) != TITAN_BREAK_LIST_SOURCE_SHA256:
        raise TableError("%s: source sha256 %s != %s"
                         % (source, sha256_bytes(data), TITAN_BREAK_LIST_SOURCE_SHA256))
    if sha256_bytes(payload) != TITAN_BREAK_LIST_DECODED_SHA256:
        raise TableError("%s: decoded sha256 %s != %s"
                         % (source, sha256_bytes(payload), TITAN_BREAK_LIST_DECODED_SHA256))
    try:
        text = payload.decode(TITAN_BREAK_LIST_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s" % (source, TITAN_BREAK_LIST_ENCODING, exc))
    if text.encode(TITAN_BREAK_LIST_ENCODING) != payload:
        raise TableError("%s: %s re-encode is not byte-identical"
                         % (source, TITAN_BREAK_LIST_ENCODING))
    if not text.endswith("\r\n"):
        raise TableError("%s: expected a trailing CRLF" % source)
    if text.count("\r\n") != 1 or text.count("\n") != 1 or text.count("\r") != 1:
        raise TableError("%s: expected a single CRLF line ending" % source)
    lines = text[:-2].split("\r\n")
    if len(lines) != TITAN_BREAK_LIST_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (source, len(lines), TITAN_BREAK_LIST_SOURCE_LINES))
    raw_value = lines[0]
    if not _is_plain_integer_literal(raw_value) or str(int(raw_value)) != raw_value:
        raise TableError("%s: value line is not a canonical decimal integer: %r"
                         % (source, raw_value))
    value = int(raw_value)
    if value != TITAN_BREAK_LIST_VALUE:
        raise TableError("%s: value %d != %d" % (source, value, TITAN_BREAK_LIST_VALUE))
    rows = [(0, value)]
    provenance = {
        "source": source,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "source_bytes": len(data),
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": TITAN_BREAK_LIST_ENCODING,
        "source_lines": TITAN_BREAK_LIST_SOURCE_LINES,
        "source_columns": 1,
        "line_ending": "CRLF",
        "crlf_count": 1,
        "trailing_newline": True,
        "trailing_blank_line": False,
        "utf8_reencode_identical": True,
        "field_separator": "one token per line",
        "header_lines": 0,
    }
    stats = {
        "entry_min": 0,
        "entry_max": 0,
        "value_min": value,
        "value_max": value,
    }
    return rows, provenance, stats

def load_plus_item_effect():
    """Decode Resource/Client/PlusItemEffect.bin (aes-256-ecb-zero-key, strict UTF-8). (LXJ-650)

    72 CRLF lines (6 blank), 126 whitespace tokens = 6 records x 21 tokens: integer
    wItemType (1..6) then 20 .chx name strings; each record validates against the
    3x(+10) / 3x(+13) / 4x(+16) (m_,w_) pair layout. Returns [(item_type, names_tuple), ...]
    plus provenance and stats.
    """
    source = PLUS_ITEM_EFFECT_SOURCE
    path = os.path.join(STUDY, "client", source.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (source, record["reason"]))
    if record.get("mode") != PLUS_ITEM_EFFECT_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (source, record.get("mode"), PLUS_ITEM_EFFECT_MODE))
    if record.get("version_base") != PLUS_ITEM_EFFECT_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (source, record.get("version_base"),
                            PLUS_ITEM_EFFECT_VERSION_BASE))
    payload = record["decoded"]
    if len(data) != PLUS_ITEM_EFFECT_SOURCE_BYTES or \
            len(payload) != PLUS_ITEM_EFFECT_DECODED_BYTES:
        raise TableError("%s: sizes %d -> %d != %d -> %d"
                         % (source, len(data), len(payload), PLUS_ITEM_EFFECT_SOURCE_BYTES,
                            PLUS_ITEM_EFFECT_DECODED_BYTES))
    if sha256_bytes(data) != PLUS_ITEM_EFFECT_SOURCE_SHA256:
        raise TableError("%s: source sha256 %s != %s"
                         % (source, sha256_bytes(data), PLUS_ITEM_EFFECT_SOURCE_SHA256))
    if sha256_bytes(payload) != PLUS_ITEM_EFFECT_DECODED_SHA256:
        raise TableError("%s: decoded sha256 %s != %s"
                         % (source, sha256_bytes(payload),
                            PLUS_ITEM_EFFECT_DECODED_SHA256))
    try:
        text = payload.decode(PLUS_ITEM_EFFECT_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (source, PLUS_ITEM_EFFECT_ENCODING, exc))
    if text.encode(PLUS_ITEM_EFFECT_ENCODING) != payload:
        raise TableError("%s: %s re-encode is not byte-identical"
                         % (source, PLUS_ITEM_EFFECT_ENCODING))
    if text.endswith("\r\n"):
        raise TableError("%s: expected no trailing CRLF" % source)
    if text.count("\r\n") != PLUS_ITEM_EFFECT_CRLF_COUNT or \
            text.count("\n") != PLUS_ITEM_EFFECT_CRLF_COUNT or \
            text.count("\r") != PLUS_ITEM_EFFECT_CRLF_COUNT:
        raise TableError("%s: expected %d CRLF line endings only"
                         % (source, PLUS_ITEM_EFFECT_CRLF_COUNT))
    lines = text.split("\r\n")
    if len(lines) != PLUS_ITEM_EFFECT_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (source, len(lines), PLUS_ITEM_EFFECT_SOURCE_LINES))
    blank_lines = sum(1 for line in lines if line == "")
    if blank_lines != PLUS_ITEM_EFFECT_BLANK_LINES:
        raise TableError("%s: %d blank lines != %d"
                         % (source, blank_lines, PLUS_ITEM_EFFECT_BLANK_LINES))
    tokens = []
    for line in lines:
        if line != "":
            tokens.extend(line.split())
    stride = 1 + PLUS_ITEM_EFFECT_NAMES_PER_RECORD
    if len(tokens) != PLUS_ITEM_EFFECT_ROWS * stride:
        raise TableError("%s: %d tokens != %d records x %d"
                         % (source, len(tokens), PLUS_ITEM_EFFECT_ROWS, stride))
    weapon_by_type = dict(PLUS_ITEM_EFFECT_WEAPON_TOKENS)
    rows = []
    for record_index in range(PLUS_ITEM_EFFECT_ROWS):
        chunk = tokens[record_index * stride:(record_index + 1) * stride]
        header = chunk[0]
        if not _is_plain_integer_literal(header) or str(int(header)) != header:
            raise TableError("%s: record %d header is not a canonical decimal integer: %r"
                             % (source, record_index, header))
        item_type = int(header)
        if item_type != record_index + 1:
            raise TableError("%s: record %d header %d != %d"
                             % (source, record_index, item_type, record_index + 1))
        weapon = weapon_by_type.get(item_type)
        expected = []
        for grade, repeats in (("+10", 3), ("+13", 3), ("+16", 4)):
            for _ in range(repeats):
                expected.append("m_%s%s.chx" % (weapon, grade))
                expected.append("w_%s%s.chx" % (weapon, grade))
        names = tuple(chunk[1:])
        if names != tuple(expected):
            raise TableError("%s: record %d names differ from the 3/3/4 (m_,w_) pair layout"
                             % (source, item_type))
        rows.append((item_type, names))
    all_names = [name for _, names in rows for name in names]
    m_count = sum(1 for name in all_names if name.startswith("m_"))
    w_count = sum(1 for name in all_names if name.startswith("w_"))
    if (m_count, w_count) != (60, 60) or m_count + w_count != len(all_names):
        raise TableError("%s: name prefix counts m_=%d w_=%d differ from 60/60"
                         % (source, m_count, w_count))
    lengths = [len(name) for name in all_names]
    provenance = {
        "source": source,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "source_bytes": len(data),
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": PLUS_ITEM_EFFECT_ENCODING,
        "source_lines": PLUS_ITEM_EFFECT_SOURCE_LINES,
        "blank_lines": blank_lines,
        "source_columns": stride,
        "line_ending": "CRLF",
        "crlf_count": PLUS_ITEM_EFFECT_CRLF_COUNT,
        "trailing_newline": False,
        "trailing_blank_line": False,
        "utf8_reencode_identical": True,
        "field_separator": "whitespace within CRLF lines",
        "header_lines": 0,
        "whitespace_tokens": len(tokens),
        "records": PLUS_ITEM_EFFECT_ROWS,
        "names_per_record": PLUS_ITEM_EFFECT_NAMES_PER_RECORD,
    }
    stats = {
        "item_type_min": rows[0][0],
        "item_type_max": rows[-1][0],
        "distinct_types": len(set(item_type for item_type, _ in rows)),
        "name_count": len(all_names),
        "distinct_names": len(set(all_names)),
        "m_count": m_count,
        "w_count": w_count,
        "name_length_min": min(lengths),
        "name_length_max": max(lengths),
    }
    return rows, provenance, stats


def load_avatar_item_exception():
    """Decode Resource/Client/AvatarItemException.bin (simple, strict UTF-8). (LXJ-650)

    20 CRLF lines of 2 tab-separated decimal tokens (ItemIndex, Kind); the client loader
    keeps the first row per dwItemIndex, so source line 20 (53226, 1) is dropped and the
    effective table has 19 rows (53226 -> 0 from source line 9). Returns the effective
    rows [(item_index, kind), ...] in first-seen order plus provenance and stats.
    """
    source = AVATAR_ITEM_EXCEPTION_SOURCE
    path = os.path.join(STUDY, "client", source.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (source, record["reason"]))
    if record.get("mode") != AVATAR_ITEM_EXCEPTION_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (source, record.get("mode"), AVATAR_ITEM_EXCEPTION_MODE))
    if record.get("version_base") != AVATAR_ITEM_EXCEPTION_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (source, record.get("version_base"),
                            AVATAR_ITEM_EXCEPTION_VERSION_BASE))
    payload = record["decoded"]
    if len(data) != AVATAR_ITEM_EXCEPTION_SOURCE_BYTES or \
            len(payload) != AVATAR_ITEM_EXCEPTION_DECODED_BYTES:
        raise TableError("%s: sizes %d -> %d != %d -> %d"
                         % (source, len(data), len(payload),
                            AVATAR_ITEM_EXCEPTION_SOURCE_BYTES,
                            AVATAR_ITEM_EXCEPTION_DECODED_BYTES))
    if sha256_bytes(data) != AVATAR_ITEM_EXCEPTION_SOURCE_SHA256:
        raise TableError("%s: source sha256 %s != %s"
                         % (source, sha256_bytes(data),
                            AVATAR_ITEM_EXCEPTION_SOURCE_SHA256))
    if sha256_bytes(payload) != AVATAR_ITEM_EXCEPTION_DECODED_SHA256:
        raise TableError("%s: decoded sha256 %s != %s"
                         % (source, sha256_bytes(payload),
                            AVATAR_ITEM_EXCEPTION_DECODED_SHA256))
    try:
        text = payload.decode(AVATAR_ITEM_EXCEPTION_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (source, AVATAR_ITEM_EXCEPTION_ENCODING, exc))
    if text.encode(AVATAR_ITEM_EXCEPTION_ENCODING) != payload:
        raise TableError("%s: %s re-encode is not byte-identical"
                         % (source, AVATAR_ITEM_EXCEPTION_ENCODING))
    if text.endswith("\r\n"):
        raise TableError("%s: expected no trailing CRLF" % source)
    if text.count("\r\n") != AVATAR_ITEM_EXCEPTION_CRLF_COUNT or \
            text.count("\n") != AVATAR_ITEM_EXCEPTION_CRLF_COUNT or \
            text.count("\r") != AVATAR_ITEM_EXCEPTION_CRLF_COUNT:
        raise TableError("%s: expected %d CRLF line endings only"
                         % (source, AVATAR_ITEM_EXCEPTION_CRLF_COUNT))
    lines = text.split("\r\n")
    if len(lines) != AVATAR_ITEM_EXCEPTION_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (source, len(lines), AVATAR_ITEM_EXCEPTION_SOURCE_LINES))
    parsed = []
    for line_index, line in enumerate(lines):
        parts = line.split("\t")
        if len(parts) != 2:
            raise TableError("%s: line %d has %d tab tokens, want 2"
                             % (source, line_index + 1, len(parts)))
        item_token, kind_token = parts
        for token in (item_token, kind_token):
            if not _is_plain_integer_literal(token) or str(int(token)) != token:
                raise TableError("%s: line %d token %r is not a canonical decimal integer"
                                 % (source, line_index + 1, token))
        parsed.append((int(item_token), int(kind_token)))
    if len(parsed) != AVATAR_ITEM_EXCEPTION_SOURCE_ROWS:
        raise TableError("%s: %d source rows != %d"
                         % (source, len(parsed), AVATAR_ITEM_EXCEPTION_SOURCE_ROWS))
    effective_rows = []
    kept = {}
    dropped = []
    for line_index, (item_index, kind) in enumerate(parsed):
        if item_index in kept:
            dropped.append((line_index + 1, item_index, kind, kept[item_index]))
            continue
        kept[item_index] = kind
        effective_rows.append((item_index, kind))
    if len(effective_rows) != AVATAR_ITEM_EXCEPTION_ROWS:
        raise TableError("%s: %d effective rows != %d"
                         % (source, len(effective_rows), AVATAR_ITEM_EXCEPTION_ROWS))
    if tuple(dropped) != AVATAR_ITEM_EXCEPTION_DROPPED:
        raise TableError("%s: dropped rows %r != %r"
                         % (source, tuple(dropped), AVATAR_ITEM_EXCEPTION_DROPPED))
    kind_counts = {}
    for _, kind in effective_rows:
        kind_counts[kind] = kind_counts.get(kind, 0) + 1
    if kind_counts != dict(AVATAR_ITEM_EXCEPTION_KIND_COUNTS):
        raise TableError("%s: Kind histogram %r != %r"
                         % (source, kind_counts, dict(AVATAR_ITEM_EXCEPTION_KIND_COUNTS)))
    by_item = dict(effective_rows)
    for item_index, kind in AVATAR_ITEM_EXCEPTION_ANCHORS:
        if by_item.get(item_index) != kind:
            raise TableError("%s: anchor item %d kind %r != %d"
                             % (source, item_index, by_item.get(item_index), kind))
    provenance = {
        "source": source,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "source_bytes": len(data),
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": AVATAR_ITEM_EXCEPTION_ENCODING,
        "source_lines": AVATAR_ITEM_EXCEPTION_SOURCE_LINES,
        "source_columns": 2,
        "line_ending": "CRLF",
        "crlf_count": AVATAR_ITEM_EXCEPTION_CRLF_COUNT,
        "trailing_newline": False,
        "trailing_blank_line": False,
        "utf8_reencode_identical": True,
        "field_separator": "<TAB>",
        "header_lines": 0,
        "source_rows": len(parsed),
        "effective_rows": len(effective_rows),
        "dropped_rows": len(dropped),
        "first_row_wins": True,
    }
    stats = {
        "source_rows": len(parsed),
        "effective_rows": len(effective_rows),
        "dropped": dropped,
        "distinct_items": len(kept),
        "item_index_min": effective_rows[0][0],
        "item_index_max": effective_rows[-1][0],
        "kind_counts": kind_counts,
    }
    return effective_rows, provenance, stats


def load_smonster_list():
    """Decode Resource/SMonsterList.bin (simple, strict UTF-8). (LXJ-650)

    3 CRLF lines: declared count '2', then 2 data lines '<int>\t<file name>'; the loader
    reads and discards the leading int and passes the 0-based loop index to
    LoadSMonsterInfo. Returns [(entry_index, leading_value, file_name), ...] plus
    provenance and stats.
    """
    source = SMONSTER_LIST_SOURCE
    path = os.path.join(STUDY, "client", source.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (source, record["reason"]))
    if record.get("mode") != SMONSTER_LIST_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (source, record.get("mode"), SMONSTER_LIST_MODE))
    if record.get("version_base") != SMONSTER_LIST_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (source, record.get("version_base"),
                            SMONSTER_LIST_VERSION_BASE))
    payload = record["decoded"]
    if len(data) != SMONSTER_LIST_SOURCE_BYTES or \
            len(payload) != SMONSTER_LIST_DECODED_BYTES:
        raise TableError("%s: sizes %d -> %d != %d -> %d"
                         % (source, len(data), len(payload), SMONSTER_LIST_SOURCE_BYTES,
                            SMONSTER_LIST_DECODED_BYTES))
    if sha256_bytes(data) != SMONSTER_LIST_SOURCE_SHA256:
        raise TableError("%s: source sha256 %s != %s"
                         % (source, sha256_bytes(data), SMONSTER_LIST_SOURCE_SHA256))
    if sha256_bytes(payload) != SMONSTER_LIST_DECODED_SHA256:
        raise TableError("%s: decoded sha256 %s != %s"
                         % (source, sha256_bytes(payload), SMONSTER_LIST_DECODED_SHA256))
    try:
        text = payload.decode(SMONSTER_LIST_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s" % (source, SMONSTER_LIST_ENCODING, exc))
    if text.encode(SMONSTER_LIST_ENCODING) != payload:
        raise TableError("%s: %s re-encode is not byte-identical"
                         % (source, SMONSTER_LIST_ENCODING))
    if text.endswith("\r\n"):
        raise TableError("%s: expected no trailing CRLF" % source)
    if text.count("\r\n") != SMONSTER_LIST_CRLF_COUNT or \
            text.count("\n") != SMONSTER_LIST_CRLF_COUNT or \
            text.count("\r") != SMONSTER_LIST_CRLF_COUNT:
        raise TableError("%s: expected %d CRLF line endings only"
                         % (source, SMONSTER_LIST_CRLF_COUNT))
    lines = text.split("\r\n")
    if len(lines) != SMONSTER_LIST_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (source, len(lines), SMONSTER_LIST_SOURCE_LINES))
    declared_token = lines[0]
    if not _is_plain_integer_literal(declared_token) or \
            str(int(declared_token)) != declared_token:
        raise TableError("%s: count line is not a canonical decimal integer: %r"
                         % (source, declared_token))
    declared = int(declared_token)
    if declared != SMONSTER_LIST_DECLARED_COUNT:
        raise TableError("%s: declared count %d != %d"
                         % (source, declared, SMONSTER_LIST_DECLARED_COUNT))
    data_lines = lines[1:]
    if len(data_lines) != declared:
        raise TableError("%s: %d data lines != declared count %d"
                         % (source, len(data_lines), declared))
    rows = []
    for entry_index, line in enumerate(data_lines):
        parts = line.split("\t")
        if len(parts) != 2:
            raise TableError("%s: data line %d has %d tab tokens, want 2"
                             % (source, entry_index + 1, len(parts)))
        leading_token, file_name = parts
        if not _is_plain_integer_literal(leading_token) or \
                str(int(leading_token)) != leading_token:
            raise TableError("%s: data line %d leading token %r is not a canonical "
                             "decimal integer" % (source, entry_index + 1, leading_token))
        if file_name == "" or file_name != file_name.strip() or \
                "/" in file_name or "\\" in file_name:
            raise TableError("%s: data line %d has an invalid file name: %r"
                             % (source, entry_index + 1, file_name))
        rows.append((entry_index, int(leading_token), file_name))
    if len(rows) != SMONSTER_LIST_ROWS:
        raise TableError("%s: %d rows != %d" % (source, len(rows), SMONSTER_LIST_ROWS))
    if tuple(rows) != SMONSTER_LIST_ANCHORS:
        raise TableError("%s: rows %r != %r" % (source, tuple(rows), SMONSTER_LIST_ANCHORS))
    referenced = []
    missing = []
    for _, _, file_name in rows:
        rel = "Resource/" + file_name
        referenced.append(rel)
        if not os.path.exists(os.path.join(STUDY, "client", "Resource", file_name)):
            missing.append(rel)
    provenance = {
        "source": source,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "source_bytes": len(data),
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": SMONSTER_LIST_ENCODING,
        "source_lines": SMONSTER_LIST_SOURCE_LINES,
        "source_columns": 2,
        "line_ending": "CRLF",
        "crlf_count": SMONSTER_LIST_CRLF_COUNT,
        "trailing_newline": False,
        "trailing_blank_line": False,
        "utf8_reencode_identical": True,
        "field_separator": "<TAB>",
        "header_lines": 1,
        "declared_count": declared,
        "declared_count_matches_rows": True,
    }
    stats = {
        "entry_min": rows[0][0],
        "entry_max": rows[-1][0],
        "leading_min": min(row[1] for row in rows),
        "leading_max": max(row[1] for row in rows),
        "referenced_files": referenced,
        "referenced_missing": missing,
    }
    return rows, provenance, stats


def load_siege_war_map_info(preload_map_ids):
    """Decode Resource/SiegeWarMapInfo.bin (CMHFile 20040308 simple, strict UTF-8).

    7 lines: 5 data lines '#VILLAGEMAP<TAB>2<TAB><mapid><TAB>5' (map ids 1/6/7/12/17), one
    empty line, then 'END'; CRLF x 6, no trailing newline.  Directive is the leading token with
    its '#' removed; Kind, MapId and Value are canonical decimal integers.  Returns
    [(directive, kind, map_id, value), ...] in source order plus provenance and stats.
    """
    path = os.path.join(STUDY, "client", SIEGE_WAR_MAP_INFO_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (SIEGE_WAR_MAP_INFO_SOURCE, record["reason"]))
    if record.get("mode") != SIEGE_WAR_MAP_INFO_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (SIEGE_WAR_MAP_INFO_SOURCE, record.get("mode"),
                            SIEGE_WAR_MAP_INFO_MODE))
    if record.get("version_base") != SIEGE_WAR_MAP_INFO_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (SIEGE_WAR_MAP_INFO_SOURCE, record.get("version_base"),
                            SIEGE_WAR_MAP_INFO_VERSION_BASE))
    payload = record["decoded"]
    try:
        text = payload.decode(SIEGE_WAR_MAP_INFO_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (SIEGE_WAR_MAP_INFO_SOURCE, SIEGE_WAR_MAP_INFO_ENCODING, exc))
    if text.encode(SIEGE_WAR_MAP_INFO_ENCODING) != payload:
        raise TableError("%s: UTF-8 re-encode is not byte-identical" % SIEGE_WAR_MAP_INFO_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % SIEGE_WAR_MAP_INFO_SOURCE)
    if text.count("\r\n") != SIEGE_WAR_MAP_INFO_SOURCE_LINES - 1 or \
            text.count("\n") != SIEGE_WAR_MAP_INFO_SOURCE_LINES - 1 or \
            text.count("\r") != SIEGE_WAR_MAP_INFO_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % SIEGE_WAR_MAP_INFO_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != SIEGE_WAR_MAP_INFO_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (SIEGE_WAR_MAP_INFO_SOURCE, len(lines),
                            SIEGE_WAR_MAP_INFO_SOURCE_LINES))
    if lines[-1] != SIEGE_WAR_MAP_INFO_TERMINATOR:
        raise TableError("%s: last line %r != %r"
                         % (SIEGE_WAR_MAP_INFO_SOURCE, lines[-1],
                            SIEGE_WAR_MAP_INFO_TERMINATOR))
    if lines[-2] != "":
        raise TableError("%s: line %d before the terminator is not empty: %r"
                         % (SIEGE_WAR_MAP_INFO_SOURCE, SIEGE_WAR_MAP_INFO_SOURCE_LINES - 1,
                            lines[-2]))
    rows = []
    for index, line in enumerate(lines[:-2]):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != SIEGE_WAR_MAP_INFO_SOURCE_TOKENS:
            raise TableError("%s: line %d has %d tab tokens (expected %d): %r"
                             % (SIEGE_WAR_MAP_INFO_SOURCE, number, len(parts),
                                SIEGE_WAR_MAP_INFO_SOURCE_TOKENS, line))
        head = parts[0]
        if not head.startswith("#") or len(head) < 2 or head != "#" + head[1:].strip():
            raise TableError("%s: line %d directive token is not a bare #directive: %r"
                             % (SIEGE_WAR_MAP_INFO_SOURCE, number, head))
        directive = head[1:]
        if directive != SIEGE_WAR_MAP_INFO_DIRECTIVE:
            raise TableError("%s: line %d directive %r != %r"
                             % (SIEGE_WAR_MAP_INFO_SOURCE, number, directive,
                                SIEGE_WAR_MAP_INFO_DIRECTIVE))
        numbers = []
        for token in parts[1:]:
            if " " in token or not _is_plain_integer_literal(token) or \
                    str(int(token)) != token:
                raise TableError("%s: line %d token %r is not a canonical decimal integer"
                                 % (SIEGE_WAR_MAP_INFO_SOURCE, number, token))
            numbers.append(int(token))
        rows.append((directive, numbers[0], numbers[1], numbers[2]))
    if tuple(rows) != SIEGE_WAR_MAP_INFO_VALUES:
        raise TableError("%s: rows %r != measured %r"
                         % (SIEGE_WAR_MAP_INFO_SOURCE, tuple(rows), SIEGE_WAR_MAP_INFO_VALUES))
    map_ids = [row[2] for row in rows]
    if len(set(map_ids)) != len(map_ids) or map_ids != sorted(map_ids):
        raise TableError("%s: MapId column is not distinct ascending: %r"
                         % (SIEGE_WAR_MAP_INFO_SOURCE, map_ids))
    kinds = sorted(set(row[1] for row in rows))
    values = sorted(set(row[3] for row in rows))
    preload_ids = set(preload_map_ids)
    preload_hits = sorted(map_id for map_id in map_ids if map_id in preload_ids)
    preload_missing = [map_id for map_id in map_ids if map_id not in preload_ids]
    provenance = {
        "source": SIEGE_WAR_MAP_INFO_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": SIEGE_WAR_MAP_INFO_ENCODING,
        "source_lines": SIEGE_WAR_MAP_INFO_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "utf8_reencode_identical": True,
        "field_separator": "tab",
        "tokens_per_line": SIEGE_WAR_MAP_INFO_SOURCE_TOKENS,
        "terminator": SIEGE_WAR_MAP_INFO_TERMINATOR,
        "blank_line_before_terminator": SIEGE_WAR_MAP_INFO_SOURCE_LINES - 1,
    }
    stats = {
        "directive_distinct": len(set(row[0] for row in rows)),
        "kind_distinct": len(kinds),
        "kind_values": kinds,
        "value_distinct": len(values),
        "value_values": values,
        "map_id_min": min(map_ids),
        "map_id_max": max(map_ids),
        "map_id_ascending": True,
        "preload_map_id_hits": preload_hits,
        "preload_map_id_missing": preload_missing,
        "preload_map_id_count": len(preload_ids),
    }
    return rows, provenance, stats


def load_suryun_monster(monster_ids):
    """Decode Resource/SuryunMonster.bin (CMHFile 20040308 simple decode, strict UTF-8).

    100 lines x 16 tab-separated canonical decimal integers (CRLF x 99, no trailing newline):
    EntryId 1..100 followed by 5 slots of (MonsterId, AuxA, AuxB).  Returns the 100 rows as
    16-integer tuples in source order plus provenance and stats.  monster_ids is the
    MonsterList MonsterId set (659 ids, 1..836) used for the cross reference.
    """
    path = os.path.join(STUDY, "client", SURYUN_MONSTER_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (SURYUN_MONSTER_SOURCE, record["reason"]))
    if record.get("mode") != SURYUN_MONSTER_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (SURYUN_MONSTER_SOURCE, record.get("mode"), SURYUN_MONSTER_MODE))
    if record.get("version_base") != SURYUN_MONSTER_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (SURYUN_MONSTER_SOURCE, record.get("version_base"),
                            SURYUN_MONSTER_VERSION_BASE))
    payload = record["decoded"]
    try:
        text = payload.decode(SURYUN_MONSTER_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (SURYUN_MONSTER_SOURCE, SURYUN_MONSTER_ENCODING, exc))
    if text.encode(SURYUN_MONSTER_ENCODING) != payload:
        raise TableError("%s: UTF-8 re-encode is not byte-identical" % SURYUN_MONSTER_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % SURYUN_MONSTER_SOURCE)
    if text.count("\r\n") != SURYUN_MONSTER_SOURCE_LINES - 1 or \
            text.count("\n") != SURYUN_MONSTER_SOURCE_LINES - 1 or \
            text.count("\r") != SURYUN_MONSTER_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % SURYUN_MONSTER_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != SURYUN_MONSTER_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (SURYUN_MONSTER_SOURCE, len(lines), SURYUN_MONSTER_SOURCE_LINES))
    rows = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != SURYUN_MONSTER_SOURCE_COLUMNS:
            raise TableError("%s: line %d has %d tab tokens (expected %d): %r"
                             % (SURYUN_MONSTER_SOURCE, number, len(parts),
                                SURYUN_MONSTER_SOURCE_COLUMNS, line))
        values = []
        for token in parts:
            if " " in token or not _is_plain_integer_literal(token) or \
                    str(int(token)) != token:
                raise TableError("%s: line %d token %r is not a canonical decimal integer"
                                 % (SURYUN_MONSTER_SOURCE, number, token))
            values.append(int(token))
        if values[0] != number:
            raise TableError("%s: line %d EntryId %d != %d"
                             % (SURYUN_MONSTER_SOURCE, number, values[0], number))
        rows.append(tuple(values))
    if len(rows) != SURYUN_MONSTER_ROWS:
        raise TableError("%s: %d data rows != %d"
                         % (SURYUN_MONSTER_SOURCE, len(rows), SURYUN_MONSTER_ROWS))
    for entry_id, expected in sorted(SURYUN_MONSTER_ANCHORS.items()):
        if rows[entry_id - 1] != expected:
            raise TableError("%s: anchor row %d %r != measured %r"
                             % (SURYUN_MONSTER_SOURCE, entry_id, rows[entry_id - 1], expected))
    monster_id_values = [row[1 + 3 * slot] for row in rows for slot in range(SURYUN_MONSTER_SLOTS)]
    monster_id_hits = [value for value in monster_id_values if value in monster_ids]
    if len(monster_id_hits) != len(monster_id_values):
        raise TableError("%s: %d of %d MonsterId values miss MonsterList"
                         % (SURYUN_MONSTER_SOURCE, len(monster_id_values) - len(monster_id_hits),
                            len(monster_id_values)))
    aux_a_values = [row[2 + 3 * slot] for row in rows for slot in range(SURYUN_MONSTER_SLOTS)]
    aux_a_nonzero = [value for value in aux_a_values if value != 0]
    aux_a_misses = [value for value in aux_a_nonzero if value not in monster_ids]
    if aux_a_misses:
        raise TableError("%s: AuxA nonzero values %r miss MonsterList"
                         % (SURYUN_MONSTER_SOURCE, sorted(set(aux_a_misses))))
    aux_b_values = [row[3 + 3 * slot] for row in rows for slot in range(SURYUN_MONSTER_SLOTS)]
    aux_b_nonzero = [value for value in aux_b_values if value != 0]
    if set(aux_b_values) != {0, 31, 101}:
        raise TableError("%s: AuxB values %r != measured {0, 31, 101}"
                         % (SURYUN_MONSTER_SOURCE, sorted(set(aux_b_values))))
    aux_b_misses = [value for value in aux_b_nonzero if value not in monster_ids]
    if aux_b_misses:
        raise TableError("%s: AuxB nonzero values %r miss MonsterList"
                         % (SURYUN_MONSTER_SOURCE, sorted(set(aux_b_misses))))
    slot_stats = []
    for slot in range(SURYUN_MONSTER_SLOTS):
        slot_ids = [row[1 + 3 * slot] for row in rows]
        slot_a = [row[2 + 3 * slot] for row in rows]
        slot_b = [row[3 + 3 * slot] for row in rows]
        slot_stats.append({
            "slot": slot + 1,
            "monster_id_min": min(slot_ids),
            "monster_id_max": max(slot_ids),
            "monster_id_distinct": len(set(slot_ids)),
            "monster_id_hits": sum(1 for value in slot_ids if value in monster_ids),
            "aux_a_nonzero": sum(1 for value in slot_a if value != 0),
            "aux_a_distinct": len(set(slot_a)),
            "aux_a_max": max(slot_a),
            "aux_b_nonzero": sum(1 for value in slot_b if value != 0),
            "aux_b_values": sorted(set(slot_b)),
        })
    window_total = (SURYUN_MONSTER_ROWS - 1) * (SURYUN_MONSTER_SLOTS - 1)
    window_breaks = []
    for index in range(SURYUN_MONSTER_ROWS - 1):
        for target_slot in range(1, SURYUN_MONSTER_SLOTS):
            source_index = 1 + 3 * target_slot
            target_index = 1 + 3 * (target_slot - 1)
            source_triple = tuple(rows[index][source_index: source_index + 3])
            target_triple = tuple(rows[index + 1][target_index: target_index + 3])
            if source_triple != target_triple:
                window_breaks.append({
                    "from_entry": rows[index][0],
                    "to_entry": rows[index + 1][0],
                    "source_slot": target_slot + 1,
                    "source_triple": list(source_triple),
                    "target_slot": target_slot,
                    "target_triple": list(target_triple),
                })
    expected_breaks = [
        {"from_entry": from_entry, "to_entry": to_entry, "source_slot": source_slot,
         "source_triple": list(source_triple), "target_slot": target_slot,
         "target_triple": list(target_triple)}
        for from_entry, to_entry, source_slot, source_triple, target_slot, target_triple
        in SURYUN_MONSTER_WINDOW_BREAKS]
    if window_breaks != expected_breaks:
        raise TableError("%s: window shift breaks %r != measured %r"
                         % (SURYUN_MONSTER_SOURCE, window_breaks, expected_breaks))
    uniform_rows = []
    for row in rows:
        if len(set(tuple(row[1 + 3 * slot: 4 + 3 * slot])
                   for slot in range(SURYUN_MONSTER_SLOTS))) == 1:
            uniform_rows.append(row[0])
    if tuple(uniform_rows) != SURYUN_MONSTER_UNIFORM_ROWS:
        raise TableError("%s: uniform rows %r != measured %r"
                         % (SURYUN_MONSTER_SOURCE, uniform_rows, SURYUN_MONSTER_UNIFORM_ROWS))
    provenance = {
        "source": SURYUN_MONSTER_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": SURYUN_MONSTER_ENCODING,
        "source_lines": SURYUN_MONSTER_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "utf8_reencode_identical": True,
        "field_separator": "tab",
        "columns_per_line": SURYUN_MONSTER_SOURCE_COLUMNS,
        "slots_per_row": SURYUN_MONSTER_SLOTS,
        "slot_layout": list(SURYUN_MONSTER_SLOT_LAYOUT),
        "entry_id_range": [1, SURYUN_MONSTER_ROWS],
    }
    stats = {
        "entry_id_min": rows[0][0],
        "entry_id_max": rows[-1][0],
        "monster_id_hits": len(monster_id_hits),
        "monster_id_total": len(monster_id_values),
        "monster_id_distinct": len(set(monster_id_values)),
        "monster_id_union": sorted(set(monster_id_values)),
        "aux_a_nonzero": len(aux_a_nonzero),
        "aux_a_total": len(aux_a_values),
        "aux_a_hits": len(aux_a_nonzero) - len(aux_a_misses),
        "aux_a_max": max(aux_a_values),
        "aux_b_nonzero": len(aux_b_nonzero),
        "aux_b_values": sorted(set(aux_b_values)),
        "aux_b_hits": len(aux_b_nonzero) - len(aux_b_misses),
        "slot_stats": slot_stats,
        "window_total": window_total,
        "window_ok": window_total - len(window_breaks),
        "window_breaks": window_breaks,
        "uniform_rows": uniform_rows,
        "monster_catalog_size": len(monster_ids),
    }
    return rows, provenance, stats


def load_suryun_level_change():
    """Decode Resource/SuryunLevelChange.bin (CMHFile 20040308 simple decode, strict UTF-8).

    96 lines x 4 tab-separated integers (CRLF x 95, no trailing newline): column 0 is a bare
    canonical unsigned decimal EntryId (5..100 consecutive ascending); columns 1..3 are signed
    canonical decimal literals (positive has an explicit '+', zero is '0', negative '-').  Returns
    the 96 rows as 4-integer tuples in source order plus provenance and stats.
    """
    path = os.path.join(STUDY, "client", SURYUN_LEVEL_CHANGE_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (SURYUN_LEVEL_CHANGE_SOURCE, record["reason"]))
    if record.get("mode") != SURYUN_LEVEL_CHANGE_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (SURYUN_LEVEL_CHANGE_SOURCE, record.get("mode"),
                            SURYUN_LEVEL_CHANGE_MODE))
    if record.get("version_base") != SURYUN_LEVEL_CHANGE_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (SURYUN_LEVEL_CHANGE_SOURCE, record.get("version_base"),
                            SURYUN_LEVEL_CHANGE_VERSION_BASE))
    payload = record["decoded"]
    try:
        text = payload.decode(SURYUN_LEVEL_CHANGE_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (SURYUN_LEVEL_CHANGE_SOURCE, SURYUN_LEVEL_CHANGE_ENCODING, exc))
    if text.encode(SURYUN_LEVEL_CHANGE_ENCODING) != payload:
        raise TableError("%s: UTF-8 re-encode is not byte-identical"
                         % SURYUN_LEVEL_CHANGE_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % SURYUN_LEVEL_CHANGE_SOURCE)
    if text.count("\r\n") != SURYUN_LEVEL_CHANGE_SOURCE_LINES - 1 or \
            text.count("\n") != SURYUN_LEVEL_CHANGE_SOURCE_LINES - 1 or \
            text.count("\r") != SURYUN_LEVEL_CHANGE_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % SURYUN_LEVEL_CHANGE_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != SURYUN_LEVEL_CHANGE_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (SURYUN_LEVEL_CHANGE_SOURCE, len(lines),
                            SURYUN_LEVEL_CHANGE_SOURCE_LINES))
    rows = []
    for index, line in enumerate(lines):
        number = index + 1
        expected_entry = index + SURYUN_LEVEL_CHANGE_ENTRY_MIN
        parts = line.split("\t")
        if len(parts) != SURYUN_LEVEL_CHANGE_SOURCE_COLUMNS:
            raise TableError("%s: line %d has %d tab tokens (expected %d): %r"
                             % (SURYUN_LEVEL_CHANGE_SOURCE, number, len(parts),
                                SURYUN_LEVEL_CHANGE_SOURCE_COLUMNS, line))
        entry_token = parts[0]
        if not _is_plain_integer_literal(entry_token) or entry_token.startswith("-") or \
                str(int(entry_token)) != entry_token:
            raise TableError("%s: line %d EntryId token %r is not a canonical unsigned decimal"
                             % (SURYUN_LEVEL_CHANGE_SOURCE, number, entry_token))
        entry = int(entry_token)
        if entry != expected_entry:
            raise TableError("%s: line %d EntryId %d != %d"
                             % (SURYUN_LEVEL_CHANGE_SOURCE, number, entry, expected_entry))
        values = [entry]
        for token in parts[1:]:
            try:
                value = int(token)
            except ValueError:
                raise TableError("%s: line %d token %r is not a signed decimal literal"
                                 % (SURYUN_LEVEL_CHANGE_SOURCE, number, token))
            canonical = "0" if value == 0 else ("+%d" % value if value > 0 else "%d" % value)
            if token != canonical:
                raise TableError("%s: line %d token %r is not the canonical signed literal %r"
                                 % (SURYUN_LEVEL_CHANGE_SOURCE, number, token, canonical))
            values.append(value)
        rows.append(tuple(values))
    if len(rows) != SURYUN_LEVEL_CHANGE_ROWS:
        raise TableError("%s: %d data rows != %d"
                         % (SURYUN_LEVEL_CHANGE_SOURCE, len(rows), SURYUN_LEVEL_CHANGE_ROWS))
    for entry_id, expected in sorted(SURYUN_LEVEL_CHANGE_ANCHORS.items()):
        actual = rows[entry_id - SURYUN_LEVEL_CHANGE_ENTRY_MIN]
        if actual != expected:
            raise TableError("%s: anchor row %d %r != measured %r"
                             % (SURYUN_LEVEL_CHANGE_SOURCE, entry_id, actual, expected))
    column_stats = []
    for column in range(1, SURYUN_LEVEL_CHANGE_SOURCE_COLUMNS):
        values = [row[column] for row in rows]
        signs = (
            sum(1 for value in values if value > 0),
            sum(1 for value in values if value < 0),
            sum(1 for value in values if value == 0),
        )
        expected_range = SURYUN_LEVEL_CHANGE_COLUMN_RANGES[column - 1]
        expected_distinct = SURYUN_LEVEL_CHANGE_COLUMN_DISTINCT[column - 1]
        expected_signs = SURYUN_LEVEL_CHANGE_COLUMN_SIGNS[column - 1]
        if (min(values), max(values)) != expected_range:
            raise TableError("%s: column %d range %r != measured %r"
                             % (SURYUN_LEVEL_CHANGE_SOURCE, column,
                                (min(values), max(values)), expected_range))
        if len(set(values)) != expected_distinct:
            raise TableError("%s: column %d %d distinct values != measured %d"
                             % (SURYUN_LEVEL_CHANGE_SOURCE, column, len(set(values)),
                                expected_distinct))
        if signs != expected_signs:
            raise TableError("%s: column %d sign counts (positive, negative, zero) %r != measured %r"
                             % (SURYUN_LEVEL_CHANGE_SOURCE, column, signs, expected_signs))
        non_increasing = all(values[i] >= values[i + 1] for i in range(len(values) - 1))
        if non_increasing:
            raise TableError("%s: column %d is unexpectedly monotonically non-increasing"
                             % (SURYUN_LEVEL_CHANGE_SOURCE, column))
        column_stats.append({
            "column": column,
            "name": "Value%d" % column,
            "min": min(values),
            "max": max(values),
            "distinct": len(set(values)),
            "positive": signs[0],
            "negative": signs[1],
            "zero": signs[2],
            "non_increasing": non_increasing,
        })
    if not all(row[1] <= row[2] for row in rows):
        raise TableError("%s: Value1 <= Value2 does not hold on all 96 rows"
                         % SURYUN_LEVEL_CHANGE_SOURCE)
    value1_eq_value3 = tuple(row[0] for row in rows if row[1] == row[3])
    if value1_eq_value3 != SURYUN_LEVEL_CHANGE_VALUE1_EQ_VALUE3_ROWS:
        raise TableError("%s: Value1 == Value3 rows %r != measured %r"
                         % (SURYUN_LEVEL_CHANGE_SOURCE, value1_eq_value3,
                            SURYUN_LEVEL_CHANGE_VALUE1_EQ_VALUE3_ROWS))
    value2_eq_value3 = tuple(row[0] for row in rows if row[2] == row[3])
    if value2_eq_value3 != SURYUN_LEVEL_CHANGE_VALUE2_EQ_VALUE3_ROWS:
        raise TableError("%s: Value2 == Value3 rows %r != measured %r"
                         % (SURYUN_LEVEL_CHANGE_SOURCE, value2_eq_value3,
                            SURYUN_LEVEL_CHANGE_VALUE2_EQ_VALUE3_ROWS))
    provenance = {
        "source": SURYUN_LEVEL_CHANGE_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": SURYUN_LEVEL_CHANGE_ENCODING,
        "source_lines": SURYUN_LEVEL_CHANGE_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "utf8_reencode_identical": True,
        "field_separator": "tab",
        "columns_per_line": SURYUN_LEVEL_CHANGE_SOURCE_COLUMNS,
        "entry_id_range": [SURYUN_LEVEL_CHANGE_ENTRY_MIN, SURYUN_LEVEL_CHANGE_ENTRY_MAX],
    }
    stats = {
        "entry_id_min": rows[0][0],
        "entry_id_max": rows[-1][0],
        "entry_id_distinct": len(set(row[0] for row in rows)),
        "column_stats": column_stats,
        "value1_le_value2_rows": sum(1 for row in rows if row[1] <= row[2]),
        "value1_eq_value3_rows": list(value1_eq_value3),
        "value2_eq_value3_rows": list(value2_eq_value3),
    }
    return rows, provenance, stats


def load_pet_merge_list(item_names):
    """Decode Resource/PetMergeList.bin (CMHFile 20230131 aes-256-ecb-zero-key, strict CP949).

    114 lines x 5 tab-separated tokens (CRLF x 113, no trailing newline): EntryId (bare unsigned
    decimal 3..137 with gaps), SourceName (Korean '<base>^s(<grade>성)'), TargetItemId (bare
    unsigned decimal), TargetName ('<base>^s(<grade+1>성)') and Value (bare unsigned decimal).
    Returns [(entry_id, source_name, target_item_id, target_name, value), ...] in source order
    plus provenance and stats.  Raises TableError on any deviation from the measured shape or
    from the cross-table relations to ItemList.bin (item_names: id -> display name).
    """
    path = os.path.join(STUDY, "client", PET_MERGE_LIST_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (PET_MERGE_LIST_SOURCE, record["reason"]))
    if record.get("mode") != PET_MERGE_LIST_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (PET_MERGE_LIST_SOURCE, record.get("mode"), PET_MERGE_LIST_MODE))
    if record.get("version_base") != PET_MERGE_LIST_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (PET_MERGE_LIST_SOURCE, record.get("version_base"),
                            PET_MERGE_LIST_VERSION_BASE))
    payload = record["decoded"]
    try:
        text = payload.decode(PET_MERGE_LIST_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (PET_MERGE_LIST_SOURCE, PET_MERGE_LIST_ENCODING, exc))
    if text.encode(PET_MERGE_LIST_ENCODING) != payload:
        raise TableError("%s: CP949 re-encode is not byte-identical" % PET_MERGE_LIST_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % PET_MERGE_LIST_SOURCE)
    if text.count("\r\n") != PET_MERGE_LIST_SOURCE_LINES - 1 or \
            text.count("\n") != PET_MERGE_LIST_SOURCE_LINES - 1 or \
            text.count("\r") != PET_MERGE_LIST_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % PET_MERGE_LIST_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != PET_MERGE_LIST_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (PET_MERGE_LIST_SOURCE, len(lines), PET_MERGE_LIST_SOURCE_LINES))
    name_pattern = re.compile(r"^(?P<base>.+)\^s\((?P<grade>[1-9])성\)$")
    item_star = re.compile(r"^(?P<base>.*?)\((?P<stars>[★]+)\)$")
    rows = []
    source_grades = []
    source_bases = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != PET_MERGE_LIST_SOURCE_COLUMNS:
            raise TableError("%s: line %d has %d tab tokens (expected %d): %r"
                             % (PET_MERGE_LIST_SOURCE, number, len(parts),
                                PET_MERGE_LIST_SOURCE_COLUMNS, line))
        entry_token, source_name, target_token, target_name, value_token = parts
        for label, token in (("EntryId", entry_token), ("TargetItemId", target_token),
                             ("Value", value_token)):
            if not _is_plain_integer_literal(token) or token.startswith("-") or \
                    str(int(token)) != token:
                raise TableError("%s: line %d %s token %r is not a canonical unsigned decimal"
                                 % (PET_MERGE_LIST_SOURCE, number, label, token))
        source_match = name_pattern.match(source_name)
        target_match = name_pattern.match(target_name)
        if source_match is None or target_match is None:
            raise TableError("%s: line %d name outside '<base>^s(<grade>성)': %r / %r"
                             % (PET_MERGE_LIST_SOURCE, number, source_name, target_name))
        if source_match.group("base") != target_match.group("base"):
            raise TableError("%s: line %d base mismatch %r != %r"
                             % (PET_MERGE_LIST_SOURCE, number, source_match.group("base"),
                                target_match.group("base")))
        source_grade = int(source_match.group("grade"))
        target_grade = int(target_match.group("grade"))
        if target_grade != source_grade + 1:
            raise TableError("%s: line %d target grade %d != source grade %d + 1"
                             % (PET_MERGE_LIST_SOURCE, number, target_grade, source_grade))
        value = int(value_token)
        expected_value = PET_MERGE_LIST_VALUE_BY_GRADE.get(source_grade)
        if expected_value is None or value != expected_value:
            raise TableError("%s: line %d Value %d != measured %r for source grade %d"
                             % (PET_MERGE_LIST_SOURCE, number, value, expected_value,
                                source_grade))
        rows.append((int(entry_token), source_name, int(target_token), target_name, value))
        source_grades.append(source_grade)
        source_bases.append(source_match.group("base"))
    if len(rows) != PET_MERGE_LIST_ROWS:
        raise TableError("%s: %d data rows != %d"
                         % (PET_MERGE_LIST_SOURCE, len(rows), PET_MERGE_LIST_ROWS))
    entry_ids = [row[0] for row in rows]
    if any(a >= b for a, b in zip(entry_ids, entry_ids[1:])):
        raise TableError("%s: EntryId is not strictly ascending" % PET_MERGE_LIST_SOURCE)
    if len(set(entry_ids)) != PET_MERGE_LIST_ENTRY_DISTINCT:
        raise TableError("%s: %d distinct EntryId values != %d"
                         % (PET_MERGE_LIST_SOURCE, len(set(entry_ids)),
                            PET_MERGE_LIST_ENTRY_DISTINCT))
    if (min(entry_ids), max(entry_ids)) != (PET_MERGE_LIST_ENTRY_MIN,
                                            PET_MERGE_LIST_ENTRY_MAX):
        raise TableError("%s: EntryId range %r != measured %r"
                         % (PET_MERGE_LIST_SOURCE, (min(entry_ids), max(entry_ids)),
                            (PET_MERGE_LIST_ENTRY_MIN, PET_MERGE_LIST_ENTRY_MAX)))
    gaps = [value for value in range(PET_MERGE_LIST_ENTRY_MIN, PET_MERGE_LIST_ENTRY_MAX + 1)
            if value not in set(entry_ids)]
    if tuple(gaps) != PET_MERGE_LIST_ENTRY_GAPS:
        raise TableError("%s: EntryId gaps %r != measured %r"
                         % (PET_MERGE_LIST_SOURCE, gaps, PET_MERGE_LIST_ENTRY_GAPS))
    grade_counts = dict((str(grade), 0) for grade in range(1, 7))
    for grade in source_grades:
        grade_counts[str(grade)] = grade_counts.get(str(grade), 0) + 1
    measured_grade_counts = dict((str(grade), count) for grade, count in
                                 PET_MERGE_LIST_GRADE_COUNTS)
    if grade_counts != measured_grade_counts:
        raise TableError("%s: source grade histogram %r != measured %r"
                         % (PET_MERGE_LIST_SOURCE, grade_counts, measured_grade_counts))
    base_counts = dict((base, 0) for base in PET_MERGE_LIST_BASES)
    for base in source_bases:
        base_counts[base] = base_counts.get(base, 0) + 1
    if any(count != PET_MERGE_LIST_ROWS_PER_BASE for count in base_counts.values()):
        raise TableError("%s: base histogram %r is not %d bases x %d rows"
                         % (PET_MERGE_LIST_SOURCE, base_counts, PET_MERGE_LIST_BASE_COUNT,
                            PET_MERGE_LIST_ROWS_PER_BASE))
    target_ids = [row[2] for row in rows]
    if len(set(target_ids)) != PET_MERGE_LIST_TARGET_ITEM_DISTINCT:
        raise TableError("%s: %d distinct TargetItemId values != %d"
                         % (PET_MERGE_LIST_SOURCE, len(set(target_ids)),
                            PET_MERGE_LIST_TARGET_ITEM_DISTINCT))
    if (min(target_ids), max(target_ids)) != (PET_MERGE_LIST_TARGET_ITEM_MIN,
                                              PET_MERGE_LIST_TARGET_ITEM_MAX):
        raise TableError("%s: TargetItemId range %r != measured %r"
                         % (PET_MERGE_LIST_SOURCE, (min(target_ids), max(target_ids)),
                            (PET_MERGE_LIST_TARGET_ITEM_MIN, PET_MERGE_LIST_TARGET_ITEM_MAX)))
    missing_items = [target_id for target_id in target_ids if target_id not in item_names]
    if missing_items:
        raise TableError("%s: TargetItemId not in ItemList.bin: %r"
                         % (PET_MERGE_LIST_SOURCE, missing_items[:10]))
    item_star_matches = 0
    for entry_id, source_name, target_item_id, target_name, value in rows:
        target_grade = int(name_pattern.match(target_name).group("grade"))
        item_match = item_star.match(item_names[target_item_id])
        if item_match is not None and len(item_match.group("stars")) == target_grade:
            item_star_matches += 1
    if item_star_matches != PET_MERGE_LIST_ROWS:
        raise TableError("%s: ItemList star count matches TargetName grade on %d/%d rows"
                         % (PET_MERGE_LIST_SOURCE, item_star_matches, PET_MERGE_LIST_ROWS))
    value_counts = dict((value, 0) for value, _count in PET_MERGE_LIST_VALUE_COUNTS)
    for row in rows:
        value_counts[row[4]] = value_counts.get(row[4], 0) + 1
    measured_value_counts = dict(PET_MERGE_LIST_VALUE_COUNTS)
    if value_counts != measured_value_counts:
        raise TableError("%s: Value histogram %r != measured %r"
                         % (PET_MERGE_LIST_SOURCE, value_counts, measured_value_counts))
    by_entry = dict((row[0], row) for row in rows)
    for entry_id, expected in sorted(PET_MERGE_LIST_ANCHORS.items()):
        actual = by_entry.get(entry_id)
        if actual != expected:
            raise TableError("%s: anchor row %d %r != measured %r"
                             % (PET_MERGE_LIST_SOURCE, entry_id, actual, expected))
    provenance = {
        "source": PET_MERGE_LIST_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": PET_MERGE_LIST_ENCODING,
        "source_lines": PET_MERGE_LIST_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "cp949_reencode_identical": True,
        "field_separator": "tab",
        "columns_per_line": PET_MERGE_LIST_SOURCE_COLUMNS,
        "entry_id_range": [PET_MERGE_LIST_ENTRY_MIN, PET_MERGE_LIST_ENTRY_MAX],
        "row_name": "decimal EntryId",
    }
    stats = {
        "entry_id_min": min(entry_ids),
        "entry_id_max": max(entry_ids),
        "entry_id_distinct": len(set(entry_ids)),
        "entry_id_gaps": gaps,
        "base_count": len(base_counts),
        "rows_per_base": PET_MERGE_LIST_ROWS_PER_BASE,
        "grade_counts": grade_counts,
        "value_histogram": dict((str(value), count)
                                for value, count in sorted(value_counts.items())),
        "target_item_id_min": min(target_ids),
        "target_item_id_max": max(target_ids),
        "target_item_id_distinct": len(set(target_ids)),
        "item_list_hits": len(target_ids) - len(missing_items),
        "item_list_star_matches": item_star_matches,
    }
    return rows, provenance, stats


def _pet_list_disk_names(names, folder):
    """Return (present_count, exact_case_count, missing) for literal file names in one folder."""
    listing = os.listdir(folder) if os.path.isdir(folder) else []
    lowered = {}
    for on_disk in listing:
        lowered.setdefault(on_disk.lower(), []).append(on_disk)
    present = 0
    exact = 0
    missing = []
    for name in names:
        matches = lowered.get(name.lower(), [])
        if len(matches) == 1 and os.path.isfile(os.path.join(folder, matches[0])):
            present += 1
            if matches[0] == name:
                exact += 1
        else:
            missing.append(name)
    return present, exact, missing


def load_pet_list(pet_merge_lists):
    """Decode Resource/PetList.bin (CMHFile 20230131 aes-256-ecb-zero-key, strict GBK).

    138 lines x 51 tab-separated tokens (CRLF x 137, no trailing newline): EntryId, DisplayName,
    Grade, ChxName1..3 (columns 5..7) and DieEffect1..3 (columns 27..29) are exposed; the other
    42 columns stay in the column ledger / candidate notes and are never exposed in the CSV.
    Returns [(entry_id, name, grade, chx1, chx2, chx3, die1, die2, die3), ...] plus provenance
    and stats.  Raises TableError on any deviation from the measured shape or from the
    cross-table relation to PetMergeList.bin (pet_merge_lists: [(entry_id, source_name, ...)]).
    """
    path = os.path.join(STUDY, "client", PET_LIST_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (PET_LIST_SOURCE, record["reason"]))
    if record.get("mode") != PET_LIST_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (PET_LIST_SOURCE, record.get("mode"), PET_LIST_MODE))
    if record.get("version_base") != PET_LIST_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (PET_LIST_SOURCE, record.get("version_base"),
                            PET_LIST_VERSION_BASE))
    payload = record["decoded"]
    try:
        text = payload.decode(PET_LIST_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s" % (PET_LIST_SOURCE, PET_LIST_ENCODING, exc))
    if text.encode(PET_LIST_ENCODING) != payload:
        raise TableError("%s: GBK re-encode is not byte-identical" % PET_LIST_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % PET_LIST_SOURCE)
    if text.count("\r\n") != PET_LIST_SOURCE_LINES - 1 or \
            text.count("\n") != PET_LIST_SOURCE_LINES - 1 or \
            text.count("\r") != PET_LIST_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % PET_LIST_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != PET_LIST_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (PET_LIST_SOURCE, len(lines), PET_LIST_SOURCE_LINES))
    star_pattern = re.compile(r"^(?P<base>.*?)\((?P<stars>[★]+)\)$")
    raw_rows = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != PET_LIST_SOURCE_COLUMNS:
            raise TableError("%s: line %d has %d tab tokens (expected %d): %r"
                             % (PET_LIST_SOURCE, number, len(parts),
                                PET_LIST_SOURCE_COLUMNS, line))
        for cell in parts:
            if cell != cell.strip():
                raise TableError("%s: line %d has a token with leading/trailing whitespace: %r"
                                 % (PET_LIST_SOURCE, number, cell))
        for label, token in (("EntryId", parts[0]), ("Grade", parts[2])):
            if not _is_plain_integer_literal(token) or token.startswith("-") or \
                    str(int(token)) != token:
                raise TableError("%s: line %d %s token %r is not a canonical unsigned decimal"
                                 % (PET_LIST_SOURCE, number, label, token))
        for column, suffix in ((5, ".chx"), (6, ".chx"), (7, ".chx"),
                               (27, "_die.beff"), (28, "_die.beff"), (29, "_die.beff")):
            if not parts[column].endswith(suffix):
                raise TableError("%s: line %d column %d %r does not end with %s"
                                 % (PET_LIST_SOURCE, number, column, parts[column], suffix))
        raw_rows.append(parts)
    entry_ids = [int(parts[0]) for parts in raw_rows]
    if entry_ids != list(range(PET_LIST_ENTRY_MIN, PET_LIST_ENTRY_MAX + 1)):
        raise TableError("%s: EntryId is not the contiguous ascending range %d..%d"
                         % (PET_LIST_SOURCE, PET_LIST_ENTRY_MIN, PET_LIST_ENTRY_MAX))
    names = [parts[1] for parts in raw_rows]
    if len(set(names)) != PET_LIST_NAME_DISTINCT:
        raise TableError("%s: %d distinct DisplayName values != %d"
                         % (PET_LIST_SOURCE, len(set(names)), PET_LIST_NAME_DISTINCT))
    name_lengths = [len(name) for name in names]
    if (min(name_lengths), max(name_lengths)) != (PET_LIST_NAME_MIN_LEN, PET_LIST_NAME_MAX_LEN):
        raise TableError("%s: DisplayName length range %r != measured %r"
                         % (PET_LIST_SOURCE, (min(name_lengths), max(name_lengths)),
                            (PET_LIST_NAME_MIN_LEN, PET_LIST_NAME_MAX_LEN)))
    star_counts = []
    for name in names:
        match = star_pattern.match(name)
        star_counts.append(len(match.group("stars")) if match is not None else 0)
    grades = [int(parts[2]) for parts in raw_rows]
    grade_counts = dict((str(grade), 0) for grade in range(8))
    for grade in grades:
        grade_counts[str(grade)] = grade_counts.get(str(grade), 0) + 1
    measured_grade_counts = dict((str(grade), count)
                                 for grade, count in PET_LIST_GRADE_COUNTS)
    if grade_counts != measured_grade_counts:
        raise TableError("%s: Grade histogram %r != measured %r"
                         % (PET_LIST_SOURCE, grade_counts, measured_grade_counts))
    mismatches = tuple((entry_id, name, grade, stars)
                       for entry_id, name, grade, stars in zip(entry_ids, names, grades,
                                                               star_counts)
                       if grade != stars)
    if mismatches != PET_LIST_STAR_MISMATCH:
        raise TableError("%s: star count mismatches %r != measured %r"
                         % (PET_LIST_SOURCE, mismatches, PET_LIST_STAR_MISMATCH))
    grade0_rows = tuple(entry_id for entry_id, grade in zip(entry_ids, grades) if grade == 0)
    if grade0_rows != PET_LIST_GRADE0_ENTRY_IDS:
        raise TableError("%s: Grade 0 EntryIds %r != measured %r"
                         % (PET_LIST_SOURCE, grade0_rows, PET_LIST_GRADE0_ENTRY_IDS))
    chx_sets = [set(parts[column] for parts in raw_rows) for column in (5, 6, 7)]
    chx_column_distinct = [len(values) for values in chx_sets]
    if chx_column_distinct != [PET_LIST_CHX_COLUMN_DISTINCT] * 3:
        raise TableError("%s: .chx distinct per column %r != %d each"
                         % (PET_LIST_SOURCE, chx_column_distinct, PET_LIST_CHX_COLUMN_DISTINCT))
    chx_union = sorted(set().union(*chx_sets))
    if len(chx_union) != PET_LIST_CHX_DISTINCT:
        raise TableError("%s: %d distinct .chx names != %d"
                         % (PET_LIST_SOURCE, len(chx_union), PET_LIST_CHX_DISTINCT))
    die_sets = [set(parts[column] for parts in raw_rows) for column in (27, 28, 29)]
    die_column_distinct = [len(values) for values in die_sets]
    if die_column_distinct != [PET_LIST_DIE_COLUMN_DISTINCT] * 3:
        raise TableError("%s: *_die.beff distinct per column %r != %d each"
                         % (PET_LIST_SOURCE, die_column_distinct, PET_LIST_DIE_COLUMN_DISTINCT))
    die_union = sorted(set().union(*die_sets))
    if len(die_union) != PET_LIST_DIE_DISTINCT:
        raise TableError("%s: %d distinct *_die.beff names != %d"
                         % (PET_LIST_SOURCE, len(die_union), PET_LIST_DIE_DISTINCT))
    groups = {}
    for parts in raw_rows:
        groups.setdefault(parts[5], []).append(parts)
    group_sizes = {}
    for rows_in_group in groups.values():
        key = str(len(rows_in_group))
        group_sizes[key] = group_sizes.get(key, 0) + 1
    measured_group_sizes = dict((str(size), count) for size, count in PET_LIST_GROUP_SIZES)
    if group_sizes != measured_group_sizes:
        raise TableError("%s: column-5 group sizes %r != measured %r"
                         % (PET_LIST_SOURCE, group_sizes, measured_group_sizes))
    chx_folder = os.path.join(STUDY, *PET_LIST_CHX_STUDY_DIR)
    chx_present, chx_exact, chx_missing = _pet_list_disk_names(chx_union, chx_folder)
    if chx_present != PET_LIST_CHX_STUDY_HITS or chx_exact != PET_LIST_CHX_EXACT_CASE_HITS:
        raise TableError("%s: .chx names on disk present/exact %d/%d != measured %d/%d "
                         "(missing %r)"
                         % (PET_LIST_SOURCE, chx_present, chx_exact,
                            PET_LIST_CHX_STUDY_HITS, PET_LIST_CHX_EXACT_CASE_HITS,
                            chx_missing[:5]))
    die_folder = os.path.join(STUDY, *PET_LIST_DIE_STUDY_DIR)
    die_present, die_exact, die_missing = _pet_list_disk_names(die_union, die_folder)
    if die_present != PET_LIST_DIE_STUDY_HITS or die_exact != PET_LIST_DIE_EXACT_CASE_HITS or \
            tuple(die_missing) != PET_LIST_DIE_MISSING:
        raise TableError("%s: *_die.beff on disk present/exact %d/%d missing %r != measured "
                         "%d/%d missing %r"
                         % (PET_LIST_SOURCE, die_present, die_exact, die_missing,
                            PET_LIST_DIE_STUDY_HITS, PET_LIST_DIE_EXACT_CASE_HITS,
                            PET_LIST_DIE_MISSING))
    rows = [(int(parts[0]), parts[1], int(parts[2]), parts[5], parts[6], parts[7],
             parts[27], parts[28], parts[29]) for parts in raw_rows]
    by_entry = dict((row[0], row) for row in rows)
    star_by_entry = dict(zip(entry_ids, star_counts))
    merge_ids = [row[0] for row in pet_merge_lists]
    merge_missing = [entry_id for entry_id in merge_ids if entry_id not in by_entry]
    if merge_missing:
        raise TableError("%s: PetMergeList EntryId not in PetList.bin: %r"
                         % (PET_LIST_SOURCE, merge_missing[:10]))
    merge_pattern = re.compile(r"^(?P<base>.+)\^s\((?P<grade>[1-9])성\)$")
    merge_star_matches = 0
    for merge_row in pet_merge_lists:
        match = merge_pattern.match(merge_row[1])
        if match is None:
            raise TableError("%s: PetMergeList source name %r is outside '<base>^s(<grade>성)'"
                             % (PET_LIST_SOURCE, merge_row[1]))
        if star_by_entry[merge_row[0]] == int(match.group("grade")):
            merge_star_matches += 1
    if merge_star_matches != len(pet_merge_lists):
        raise TableError("%s: PetMergeList source grade == PetList star count on %d/%d rows"
                         % (PET_LIST_SOURCE, merge_star_matches, len(pet_merge_lists)))
    for entry_id, expected in sorted(PET_LIST_ANCHORS.items()):
        actual = by_entry.get(entry_id)
        if actual != expected:
            raise TableError("%s: anchor row %d %r != measured %r"
                             % (PET_LIST_SOURCE, entry_id, actual, expected))
    ledger = []
    for column in range(PET_LIST_SOURCE_COLUMNS):
        values = set(parts[column] for parts in raw_rows)
        single = sum(1 for rows_in_group in groups.values()
                     if len(set(parts[column] for parts in rows_in_group)) == 1)
        if column in PET_LIST_INTERPRETED_COLUMNS:
            status = "interpreted"
        elif len(values) == 1:
            status = "constant"
        elif column in PET_LIST_CANDIDATE_COLUMNS:
            status = "candidate"
        else:
            status = "uninterpreted"
        ledger.append({"column": column, "distinct": len(values),
                       "col5_group_single": single, "status": status})
    provenance = {
        "source": PET_LIST_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": PET_LIST_ENCODING,
        "source_lines": PET_LIST_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "gbk_reencode_identical": True,
        "field_separator": "tab",
        "columns_per_line": PET_LIST_SOURCE_COLUMNS,
        "entry_id_range": [PET_LIST_ENTRY_MIN, PET_LIST_ENTRY_MAX],
        "row_name": "decimal EntryId",
    }
    stats = {
        "entry_id_min": min(entry_ids),
        "entry_id_max": max(entry_ids),
        "entry_id_distinct": len(set(entry_ids)),
        "name_distinct": len(set(names)),
        "name_min_len": min(name_lengths),
        "name_max_len": max(name_lengths),
        "grade_counts": grade_counts,
        "star_mismatch": [list(item) for item in mismatches],
        "grade0_rows": list(grade0_rows),
        "chx_distinct": len(chx_union),
        "chx_column_distinct": chx_column_distinct,
        "chx_study_present": chx_present,
        "chx_exact_case": chx_exact,
        "die_distinct": len(die_union),
        "die_column_distinct": die_column_distinct,
        "die_study_present": die_present,
        "die_exact_case": die_exact,
        "die_missing": die_missing,
        "base_group_count": len(groups),
        "group_size_histogram": group_sizes,
        "column_ledger": ledger,
        "merge_entry_id_hits": len(pet_merge_lists) - len(merge_missing),
        "merge_rows": len(pet_merge_lists),
        "merge_star_matches": merge_star_matches,
    }
    return rows, provenance, stats


def load_avatar_equip(items):
    """Decode Resource/AvatarEquip.bin (CMHFile 20230131 aes-256-ecb-zero-key, strict UTF-8).

    1745 lines x 26 tab-separated bare unsigned decimal integers (CRLF x 1744, no trailing
    newline): column 0 is ItemId (= the row name) and columns 1..25 are exposed literally as
    Value1..Value25; their semantics are NOT interpreted.  Returns
    [(item_id, value1, ..., value25), ...] plus provenance and stats.  Raises TableError on
    any deviation from the measured shape or from the relation to ItemList.bin (items:
    [(item_id, display_name, ...)]).
    """
    path = os.path.join(STUDY, "client", AVATAR_EQUIP_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (AVATAR_EQUIP_SOURCE, record["reason"]))
    if record.get("mode") != AVATAR_EQUIP_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (AVATAR_EQUIP_SOURCE, record.get("mode"), AVATAR_EQUIP_MODE))
    if record.get("version_base") != AVATAR_EQUIP_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (AVATAR_EQUIP_SOURCE, record.get("version_base"),
                            AVATAR_EQUIP_VERSION_BASE))
    payload = record["decoded"]
    try:
        text = payload.decode(AVATAR_EQUIP_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s" % (AVATAR_EQUIP_SOURCE, AVATAR_EQUIP_ENCODING,
                                                     exc))
    if text.encode(AVATAR_EQUIP_ENCODING) != payload:
        raise TableError("%s: UTF-8 re-encode is not byte-identical" % AVATAR_EQUIP_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % AVATAR_EQUIP_SOURCE)
    if text.count("\r\n") != AVATAR_EQUIP_SOURCE_LINES - 1 or \
            text.count("\n") != AVATAR_EQUIP_SOURCE_LINES - 1 or \
            text.count("\r") != AVATAR_EQUIP_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % AVATAR_EQUIP_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != AVATAR_EQUIP_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (AVATAR_EQUIP_SOURCE, len(lines), AVATAR_EQUIP_SOURCE_LINES))
    raw_rows = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != AVATAR_EQUIP_SOURCE_COLUMNS:
            raise TableError("%s: line %d has %d tab tokens (expected %d): %r"
                             % (AVATAR_EQUIP_SOURCE, number, len(parts),
                                AVATAR_EQUIP_SOURCE_COLUMNS, line))
        for cell in parts:
            if cell != cell.strip() or not _is_plain_integer_literal(cell) or \
                    cell.startswith("-") or str(int(cell)) != cell:
                raise TableError("%s: line %d token %r is not a canonical unsigned decimal"
                                 % (AVATAR_EQUIP_SOURCE, number, cell))
        raw_rows.append(parts)
    rows = [tuple(int(cell) for cell in parts) for parts in raw_rows]
    item_ids = [row[0] for row in rows]
    if len(set(item_ids)) != AVATAR_EQUIP_ITEM_DISTINCT:
        raise TableError("%s: %d distinct ItemId values != %d"
                         % (AVATAR_EQUIP_SOURCE, len(set(item_ids)),
                            AVATAR_EQUIP_ITEM_DISTINCT))
    if item_ids != sorted(item_ids):
        raise TableError("%s: ItemId is not strictly ascending" % AVATAR_EQUIP_SOURCE)
    if (min(item_ids), max(item_ids)) != (AVATAR_EQUIP_ITEM_MIN, AVATAR_EQUIP_ITEM_MAX):
        raise TableError("%s: ItemId range %d..%d != measured %d..%d"
                         % (AVATAR_EQUIP_SOURCE, min(item_ids), max(item_ids),
                            AVATAR_EQUIP_ITEM_MIN, AVATAR_EQUIP_ITEM_MAX))
    item_ids_set = set(item[0] for item in items)
    item_names = dict((item[0], item[1]) for item in items)
    missing_items = [item_id for item_id in item_ids if item_id not in item_ids_set]
    if missing_items:
        raise TableError("%s: ItemId not in ItemList.bin: %r"
                         % (AVATAR_EQUIP_SOURCE, missing_items[:10]))
    histograms = {}
    constant_columns = []
    for column, expected in AVATAR_EQUIP_COLUMN_HISTOGRAMS:
        counts = {}
        for row in rows:
            counts[row[column]] = counts.get(row[column], 0) + 1
        actual = tuple(sorted(counts.items()))
        if actual != expected:
            raise TableError("%s: column %d histogram %r != measured %r"
                             % (AVATAR_EQUIP_SOURCE, column, actual, expected))
        histograms["Value%d" % column] = dict((str(value), count)
                                              for value, count in expected)
        if len(expected) == 1:
            constant_columns.append("Value%d" % column)
    if tuple(constant_columns) != ("Value11", "Value12", "Value13"):
        raise TableError("%s: constant columns %r != measured Value11..Value13"
                         % (AVATAR_EQUIP_SOURCE, constant_columns))
    c15_ids = tuple(row[0] for row in rows if row[15] == 3)
    if c15_ids != AVATAR_EQUIP_C15_TRIPLE_ITEM_IDS:
        raise TableError("%s: Value15 == 3 on ItemIds %r != measured %r"
                         % (AVATAR_EQUIP_SOURCE, c15_ids, AVATAR_EQUIP_C15_TRIPLE_ITEM_IDS))
    c05_zero = tuple(row[0] for row in rows if row[5] == 0)
    if c05_zero != (AVATAR_EQUIP_C05_ZERO_ITEM_ID,):
        raise TableError("%s: Value5 == 0 on ItemIds %r != measured %r"
                         % (AVATAR_EQUIP_SOURCE, c05_zero, (AVATAR_EQUIP_C05_ZERO_ITEM_ID,)))
    token_counts = {
        "0": {"male": 0, "female": 0, "both": 0, "neither": 0},
        "1": {"male": 0, "female": 0, "both": 0, "neither": 0},
        "2": {"male": 0, "female": 0, "both": 0, "neither": 0},
    }
    for row in rows:
        display_name = item_names.get(row[0], "")
        male = "男" in display_name
        female = "女" in display_name
        bucket = token_counts[str(row[1])]
        if male and female:
            bucket["both"] += 1
        elif male:
            bucket["male"] += 1
        elif female:
            bucket["female"] += 1
        else:
            bucket["neither"] += 1
    if token_counts != AVATAR_EQUIP_VALUE1_GENDER_TOKENS:
        raise TableError("%s: Value1 display-name gender tokens %r != measured %r"
                         % (AVATAR_EQUIP_SOURCE, token_counts,
                            AVATAR_EQUIP_VALUE1_GENDER_TOKENS))
    by_item_id = dict((row[0], row) for row in rows)
    for item_id, expected in sorted(AVATAR_EQUIP_ANCHORS.items()):
        actual = by_item_id.get(item_id)
        if actual != expected:
            raise TableError("%s: anchor row %d %r != measured %r"
                             % (AVATAR_EQUIP_SOURCE, item_id, actual, expected))
    provenance = {
        "source": AVATAR_EQUIP_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": AVATAR_EQUIP_ENCODING,
        "source_lines": AVATAR_EQUIP_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "utf8_reencode_identical": True,
        "field_separator": "tab",
        "columns_per_line": AVATAR_EQUIP_SOURCE_COLUMNS,
        "item_id_range": [AVATAR_EQUIP_ITEM_MIN, AVATAR_EQUIP_ITEM_MAX],
        "row_name": "decimal ItemId",
    }
    stats = {
        "item_id_min": min(item_ids),
        "item_id_max": max(item_ids),
        "item_id_distinct": len(set(item_ids)),
        "item_list_rows": len(items),
        "item_list_hits": len(item_ids) - len(missing_items),
        "value_histograms": histograms,
        "value1_gender_tokens": token_counts,
        "constant_columns": constant_columns,
        "c15_triple_item_ids": list(c15_ids),
        "c05_zero_item_ids": list(c05_zero),
    }
    return rows, provenance, stats


def load_tactic_start_info():
    """Decode Resource/tacticstartinfo.bin (CMHFile 20040308 simple, strict CP949).

    17 lines x 20 tab-separated tokens (CRLF x 16, no trailing newline, no header): column 0
    is TacticId (= the row name, 2000..2016), column 1 is the Korean DisplayName, column 6 is
    a jinNN_start.beff file name; the remaining columns are literal integers (the raw column
    4 token carries a trailing space on 16 rows and no space on row 2013 - it is parsed as the
    integer Value4 and the raw shape is recorded).  Returns [(tactic_id, display_name,
    member_count, value3, value4, value5, start_effect, tactic_id_copy, pos_x1, pos_y1, ...,
    pos_x6, pos_y6), ...] plus provenance and stats.  Raises TableError on any deviation from
    the measured shape, from the on-disk start effect check or from the measured relations.
    """
    path = os.path.join(STUDY, "client", TACTIC_START_INFO_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (TACTIC_START_INFO_SOURCE, record["reason"]))
    if record.get("mode") != TACTIC_START_INFO_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (TACTIC_START_INFO_SOURCE, record.get("mode"),
                            TACTIC_START_INFO_MODE))
    if record.get("version_base") != TACTIC_START_INFO_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (TACTIC_START_INFO_SOURCE, record.get("version_base"),
                            TACTIC_START_INFO_VERSION_BASE))
    payload = record["decoded"]
    try:
        text = payload.decode(TACTIC_START_INFO_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (TACTIC_START_INFO_SOURCE, TACTIC_START_INFO_ENCODING, exc))
    if text.encode(TACTIC_START_INFO_ENCODING) != payload:
        raise TableError("%s: CP949 re-encode is not byte-identical"
                         % TACTIC_START_INFO_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % TACTIC_START_INFO_SOURCE)
    if text.count("\r\n") != TACTIC_START_INFO_SOURCE_LINES - 1 or \
            text.count("\n") != TACTIC_START_INFO_SOURCE_LINES - 1 or \
            text.count("\r") != TACTIC_START_INFO_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % TACTIC_START_INFO_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != TACTIC_START_INFO_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (TACTIC_START_INFO_SOURCE, len(lines),
                            TACTIC_START_INFO_SOURCE_LINES))
    raw_rows = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != TACTIC_START_INFO_SOURCE_COLUMNS:
            raise TableError("%s: line %d has %d tab tokens (expected %d): %r"
                             % (TACTIC_START_INFO_SOURCE, number, len(parts),
                                TACTIC_START_INFO_SOURCE_COLUMNS, line))
        for column, cell in enumerate(parts):
            if column in (1, 6):
                if not cell or cell != cell.strip():
                    raise TableError("%s: line %d string token column %d is empty or padded: %r"
                                     % (TACTIC_START_INFO_SOURCE, number, column, cell))
                continue
            core = cell.strip() if column == 4 else cell
            if (column != 4 and cell != core) or not _is_plain_integer_literal(core) or \
                    str(int(core)) != core:
                raise TableError("%s: line %d token column %d %r is not a canonical integer "
                                 "literal" % (TACTIC_START_INFO_SOURCE, number, column, cell))
        raw_rows.append(parts)
    rows = []
    for parts in raw_rows:
        rows.append((
            int(parts[0]), parts[1], int(parts[2]), int(parts[3]), int(parts[4].strip()),
            int(parts[5]), parts[6], int(parts[7]),
        ) + tuple(int(cell) for cell in parts[8:20]))
    tactic_ids = [row[0] for row in rows]
    if tactic_ids != list(range(TACTIC_START_INFO_ID_MIN, TACTIC_START_INFO_ID_MAX + 1)):
        raise TableError("%s: TacticId is not the contiguous range %d..%d: %r"
                         % (TACTIC_START_INFO_SOURCE, TACTIC_START_INFO_ID_MIN,
                            TACTIC_START_INFO_ID_MAX, tactic_ids))
    names = [row[1] for row in rows]
    if len(set(names)) != TACTIC_START_INFO_ROWS:
        raise TableError("%s: %d distinct DisplayName values != %d"
                         % (TACTIC_START_INFO_SOURCE, len(set(names)), TACTIC_START_INFO_ROWS))
    member_counts = {}
    for row in rows:
        member_counts[row[2]] = member_counts.get(row[2], 0) + 1
    if tuple(sorted(member_counts.items())) != TACTIC_START_INFO_MEMBER_COUNT_COUNTS:
        raise TableError("%s: column 2 histogram %r != measured %r"
                         % (TACTIC_START_INFO_SOURCE, tuple(sorted(member_counts.items())),
                            TACTIC_START_INFO_MEMBER_COUNT_COUNTS))
    if any(row[3] != TACTIC_START_INFO_VALUE3_CONSTANT for row in rows):
        raise TableError("%s: column 3 is not constant %d"
                         % (TACTIC_START_INFO_SOURCE, TACTIC_START_INFO_VALUE3_CONSTANT))
    value4_counts = {}
    value5_counts = {}
    for row in rows:
        value4_counts[row[4]] = value4_counts.get(row[4], 0) + 1
        value5_counts[row[5]] = value5_counts.get(row[5], 0) + 1
    if tuple(sorted(value4_counts.items())) != TACTIC_START_INFO_VALUE4_COUNTS:
        raise TableError("%s: column 4 histogram %r != measured %r"
                         % (TACTIC_START_INFO_SOURCE, tuple(sorted(value4_counts.items())),
                            TACTIC_START_INFO_VALUE4_COUNTS))
    if tuple(sorted(value5_counts.items())) != TACTIC_START_INFO_VALUE5_COUNTS:
        raise TableError("%s: column 5 histogram %r != measured %r"
                         % (TACTIC_START_INFO_SOURCE, tuple(sorted(value5_counts.items())),
                            TACTIC_START_INFO_VALUE5_COUNTS))
    effects = tuple(row[6] for row in rows)
    if effects != TACTIC_START_INFO_START_EFFECTS:
        raise TableError("%s: column 6 effects %r != measured sequence"
                         % (TACTIC_START_INFO_SOURCE, effects))
    copies_bad = [row[0] for row in rows if row[7] != row[0]]
    if copies_bad:
        raise TableError("%s: column 7 != column 0 on TacticIds %r"
                         % (TACTIC_START_INFO_SOURCE, copies_bad))
    space_ids = tuple(row[0] for row, parts in zip(rows, raw_rows)
                      if parts[4] != parts[4].strip())
    if space_ids != TACTIC_START_INFO_VALUE4_SPACE_IDS:
        raise TableError("%s: column 4 trailing-space rows %r != measured %r"
                         % (TACTIC_START_INFO_SOURCE, space_ids,
                            TACTIC_START_INFO_VALUE4_SPACE_IDS))
    nospace_ids = tuple(row[0] for row, parts in zip(rows, raw_rows)
                        if parts[4] == parts[4].strip())
    if nospace_ids != TACTIC_START_INFO_VALUE4_NOSPACE_IDS:
        raise TableError("%s: column 4 no-space rows %r != measured %r"
                         % (TACTIC_START_INFO_SOURCE, nospace_ids,
                            TACTIC_START_INFO_VALUE4_NOSPACE_IDS))
    pair_relation_bad = []
    for row in rows:
        pairs = [(row[8 + 2 * index], row[9 + 2 * index]) for index in range(6)]
        nonzero = sum(1 for pair in pairs if pair != (0, 0))
        if nonzero != row[2] - 1:
            pair_relation_bad.append(row[0])
    if pair_relation_bad:
        raise TableError("%s: non-zero pair count != MemberCount - 1 on TacticIds %r"
                         % (TACTIC_START_INFO_SOURCE, pair_relation_bad))
    beff_dir = os.path.join(STUDY, "client", TACTIC_START_INFO_BEFF_DIR.replace("/", os.sep))
    try:
        entries = os.listdir(beff_dir)
    except OSError as exc:
        raise TableError("%s: cannot list %s: %s" % (TACTIC_START_INFO_SOURCE, beff_dir, exc))
    beff_files = []
    for index, source_name in enumerate(TACTIC_START_INFO_START_EFFECTS):
        matches = [name for name in entries if name.lower() == source_name.lower()]
        disk_name = TACTIC_START_INFO_BEFF_DISK_NAMES[index]
        if matches != [disk_name]:
            raise TableError("%s: %s case-insensitive matches %r != measured [%r]"
                             % (TACTIC_START_INFO_SOURCE, source_name, matches, disk_name))
        size = os.path.getsize(os.path.join(beff_dir, disk_name))
        if size != TACTIC_START_INFO_BEFF_SIZES[index]:
            raise TableError("%s: %s size %d != measured %d"
                             % (TACTIC_START_INFO_SOURCE, disk_name, size,
                                TACTIC_START_INFO_BEFF_SIZES[index]))
        beff_files.append({"source_name": source_name, "disk_name": disk_name, "size": size,
                           "exact_case": disk_name == source_name})
    beff_exact_case = sum(1 for item in beff_files if item["exact_case"])
    if beff_exact_case != 0:
        raise TableError("%s: expected exact case on 0/17 start effect names, got %d/17"
                         % (TACTIC_START_INFO_SOURCE, beff_exact_case))
    by_tactic_id = dict((row[0], row) for row in rows)
    for tactic_id, expected in sorted(TACTIC_START_INFO_ANCHORS.items()):
        actual = by_tactic_id.get(tactic_id)
        if actual != expected:
            raise TableError("%s: anchor row %d %r != measured %r"
                             % (TACTIC_START_INFO_SOURCE, tactic_id, actual, expected))
    provenance = {
        "source": TACTIC_START_INFO_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": TACTIC_START_INFO_ENCODING,
        "cp949_reencode_identical": True,
        "source_lines": TACTIC_START_INFO_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "field_separator": "tab",
        "columns_per_line": TACTIC_START_INFO_SOURCE_COLUMNS,
        "tactic_id_range": [TACTIC_START_INFO_ID_MIN, TACTIC_START_INFO_ID_MAX],
        "row_name": "decimal TacticId",
        "value4_trailing_space_rows": list(space_ids),
        "value4_no_trailing_space_rows": list(nospace_ids),
    }
    stats = {
        "tactic_id_min": tactic_ids[0],
        "tactic_id_max": tactic_ids[-1],
        "tactic_id_distinct": len(set(tactic_ids)),
        "name_distinct": len(set(names)),
        "member_count_counts": list(TACTIC_START_INFO_MEMBER_COUNT_COUNTS),
        "value3_constant": TACTIC_START_INFO_VALUE3_CONSTANT,
        "value4_counts": list(TACTIC_START_INFO_VALUE4_COUNTS),
        "value5_counts": list(TACTIC_START_INFO_VALUE5_COUNTS),
        "value4_trailing_space_ids": list(space_ids),
        "value4_no_trailing_space_ids": list(nospace_ids),
        "pair_relation_holds": len(rows),
        "pair_relation_total": len(rows),
        "beff_files": beff_files,
        "beff_found_insensitive": len(beff_files),
        "beff_exact_case": beff_exact_case,
    }
    return rows, provenance, stats


def load_titan_list():
    """Decode Resource/TitanList.bin (CMHFile 20040308 simple, strict CP949).

    21 lines: header line '20' plus 20 rows x 97 tab-separated tokens (CRLF x 20, no trailing
    newline): column 0 is EntryId (= the row name, 1..20), column 1 is the Korean DisplayName,
    column 2 is titan_b.chx, column 3 is t_bone_h01_lod2.mod, columns 4/35/66 are literal '#'
    separators and the remaining 90 tokens are literal integers laid out as 3 consecutive
    30-column blocks.  Returns [(entry_id, display_name, chx_name, mod_name, value1, ...,
    value90), ...] plus provenance and stats.  Raises TableError on any deviation from the
    measured shape, from the on-disk model file check or from the measured anchors.
    """
    path = os.path.join(STUDY, "client", TITAN_LIST_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (TITAN_LIST_SOURCE, record["reason"]))
    if record.get("mode") != TITAN_LIST_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (TITAN_LIST_SOURCE, record.get("mode"), TITAN_LIST_MODE))
    if record.get("version_base") != TITAN_LIST_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (TITAN_LIST_SOURCE, record.get("version_base"),
                            TITAN_LIST_VERSION_BASE))
    payload = record["decoded"]
    try:
        text = payload.decode(TITAN_LIST_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (TITAN_LIST_SOURCE, TITAN_LIST_ENCODING, exc))
    if text.encode(TITAN_LIST_ENCODING) != payload:
        raise TableError("%s: CP949 re-encode is not byte-identical" % TITAN_LIST_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % TITAN_LIST_SOURCE)
    if text.count("\r\n") != TITAN_LIST_SOURCE_LINES - 1 or \
            text.count("\n") != TITAN_LIST_SOURCE_LINES - 1 or \
            text.count("\r") != TITAN_LIST_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % TITAN_LIST_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != TITAN_LIST_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (TITAN_LIST_SOURCE, len(lines), TITAN_LIST_SOURCE_LINES))
    if lines[0] != TITAN_LIST_HEADER:
        raise TableError("%s: header line %r != %r"
                         % (TITAN_LIST_SOURCE, lines[0], TITAN_LIST_HEADER))
    data_lines = lines[1:]
    if len(data_lines) != TITAN_LIST_ROWS:
        raise TableError("%s: %d data lines != %d"
                         % (TITAN_LIST_SOURCE, len(data_lines), TITAN_LIST_ROWS))
    rows = []
    for index, line in enumerate(data_lines):
        number = index + 2
        parts = line.split("\t")
        if len(parts) != TITAN_LIST_SOURCE_COLUMNS:
            raise TableError("%s: line %d has %d tab tokens (expected %d): %r"
                             % (TITAN_LIST_SOURCE, number, len(parts),
                                TITAN_LIST_SOURCE_COLUMNS, line))
        for marker in (4, 35, 66):
            if parts[marker] != "#":
                raise TableError("%s: line %d token column %d is %r, expected '#'"
                                 % (TITAN_LIST_SOURCE, number, marker, parts[marker]))
        for column in (1, 2, 3):
            cell = parts[column]
            if not cell or cell != cell.strip():
                raise TableError("%s: line %d string token column %d is empty or padded: %r"
                                 % (TITAN_LIST_SOURCE, number, column, cell))
        for column in (0,) + tuple(range(5, 95)):
            if column in (35, 66):
                continue
            cell = parts[column]
            if not _is_plain_integer_literal(cell) or str(int(cell)) != cell:
                raise TableError("%s: line %d token column %d %r is not a canonical integer "
                                 "literal" % (TITAN_LIST_SOURCE, number, column, cell))
        values = tuple(int(cell) for part in (parts[5:35], parts[36:66], parts[67:97])
                       for cell in part)
        rows.append((int(parts[0]), parts[1], parts[2], parts[3]) + values)
    entry_ids = [row[0] for row in rows]
    if entry_ids != list(range(TITAN_LIST_ENTRY_ID_MIN, TITAN_LIST_ENTRY_ID_MAX + 1)):
        raise TableError("%s: EntryId is not the contiguous range %d..%d: %r"
                         % (TITAN_LIST_SOURCE, TITAN_LIST_ENTRY_ID_MIN,
                            TITAN_LIST_ENTRY_ID_MAX, entry_ids))
    names = [row[1] for row in rows]
    if len(set(names)) != TITAN_LIST_ROWS:
        raise TableError("%s: %d distinct DisplayName values != %d"
                         % (TITAN_LIST_SOURCE, len(set(names)), TITAN_LIST_ROWS))
    if any(not all("\uac00" <= ch <= "\ud7a3" for ch in name) for name in names):
        raise TableError("%s: DisplayName contains a non-hangul character" % TITAN_LIST_SOURCE)
    if any(not 2 <= len(name) <= 6 for name in names):
        raise TableError("%s: DisplayName length outside 2..6" % TITAN_LIST_SOURCE)
    if set(row[2] for row in rows) != set((TITAN_LIST_CHX_NAME,)):
        raise TableError("%s: column 2 is not constant %r"
                         % (TITAN_LIST_SOURCE, TITAN_LIST_CHX_NAME))
    if set(row[3] for row in rows) != set((TITAN_LIST_MOD_NAME,)):
        raise TableError("%s: column 3 is not constant %r"
                         % (TITAN_LIST_SOURCE, TITAN_LIST_MOD_NAME))
    titan_dir = os.path.join(STUDY, *TITAN_LIST_STUDY_DIR)
    if not os.path.isdir(titan_dir):
        raise TableError("%s: study directory not found: %s"
                         % (TITAN_LIST_SOURCE, os.path.join(*TITAN_LIST_STUDY_DIR)))
    disk_names = set(os.listdir(titan_dir))
    disk_files = []
    for name, expected_size in ((TITAN_LIST_CHX_NAME, TITAN_LIST_CHX_SIZE),
                                (TITAN_LIST_MOD_NAME, TITAN_LIST_MOD_SIZE)):
        if name not in disk_names:
            raise TableError("%s: %s not found (exact case) in study %s"
                             % (TITAN_LIST_SOURCE, name,
                                os.path.join(*TITAN_LIST_STUDY_DIR)))
        size = os.path.getsize(os.path.join(titan_dir, name))
        if size != expected_size:
            raise TableError("%s: %s size %d != measured %d"
                             % (TITAN_LIST_SOURCE, name, size, expected_size))
        disk_files.append({"name": name, "size": size, "exact_case": True})
    by_entry_id = dict((row[0], row) for row in rows)
    for entry_id, expected in sorted(TITAN_LIST_ANCHORS.items()):
        actual = by_entry_id.get(entry_id)
        if actual != expected:
            raise TableError("%s: anchor row %d %r != measured %r"
                             % (TITAN_LIST_SOURCE, entry_id, actual, expected))
    block_distinct = []
    for block in range(TITAN_LIST_BLOCK_COUNT):
        start = 4 + block * TITAN_LIST_BLOCK_WIDTH
        block_distinct.append(
            [len(set(row[start + column] for row in rows))
             for column in range(TITAN_LIST_BLOCK_WIDTH)])
    block1_all_zero = [row[0] for row in rows
                       if all(value == 0
                              for value in row[4:4 + TITAN_LIST_BLOCK_WIDTH])]
    if tuple(block1_all_zero) != TITAN_LIST_BLOCK1_ALL_ZERO_IDS:
        raise TableError("%s: block 1 all-zero rows %r != measured %r"
                         % (TITAN_LIST_SOURCE, block1_all_zero,
                            TITAN_LIST_BLOCK1_ALL_ZERO_IDS))
    block_le_counts = []
    for block in range(TITAN_LIST_BLOCK_COUNT - 1):
        left = 4 + block * TITAN_LIST_BLOCK_WIDTH
        right = left + TITAN_LIST_BLOCK_WIDTH
        block_le_counts.append(
            [sum(1 for row in rows if row[left + column] <= row[right + column])
             for column in range(TITAN_LIST_BLOCK_WIDTH)])
    lead_equal = [all(row[34 + column] == row[64 + column] for row in rows)
                  for column in range(6)]
    if lead_equal != [True] * 6:
        raise TableError("%s: block 3 does not equal block 2 on positions 0..5 on all rows"
                         % TITAN_LIST_SOURCE)
    equal_cells = sum(1 for row in rows for column in range(TITAN_LIST_BLOCK_WIDTH)
                      if row[34 + column] == row[64 + column])
    provenance = {
        "source": TITAN_LIST_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": TITAN_LIST_ENCODING,
        "cp949_reencode_identical": True,
        "source_lines": TITAN_LIST_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "field_separator": "tab",
        "columns_per_line": TITAN_LIST_SOURCE_COLUMNS,
        "header_line": TITAN_LIST_HEADER,
        "hash_column_positions": [4, 35, 66],
        "entry_id_range": [TITAN_LIST_ENTRY_ID_MIN, TITAN_LIST_ENTRY_ID_MAX],
        "row_name": "decimal EntryId",
    }
    stats = {
        "entry_id_min": entry_ids[0],
        "entry_id_max": entry_ids[-1],
        "entry_id_distinct": len(set(entry_ids)),
        "name_distinct": len(set(names)),
        "name_length_min": min(len(name) for name in names),
        "name_length_max": max(len(name) for name in names),
        "chx_name": TITAN_LIST_CHX_NAME,
        "mod_name": TITAN_LIST_MOD_NAME,
        "block_distinct": block_distinct,
        "block1_all_zero_ids": block1_all_zero,
        "block_le_counts": block_le_counts,
        "block2_block3_lead_equal": lead_equal,
        "block2_block3_equal_cells": equal_cells,
        "disk_files": disk_files,
        "disk_files_found": len(disk_files),
        "disk_files_exact_case": len(disk_files),
        "max_value": max(value for row in rows for value in row[4:]),
    }
    return rows, provenance, stats


def load_auto_hunting_info(skills):
    """Decode Resource/AutoHuntingInfo.bin (AES-256-ECB zero key, strict CP949, 23 lines).

    23 CRLF-separated lines, each 5 tab tokens except the 3 commented-out '//#BUFF_SKILL' lines
    (7 tokens): 2 plain '//' header lines, 1 '#HEALING_SKILL' line (4 non-empty tokens, the
    trailing token is empty) and 17 '#BUFF_SKILL' lines (5 tokens).  Returns
    [(kind, skill_idx, jin_skill_idx, self_target, display_name), ...] in source order (the
    HEALING_SKILL row first), where self_target is -1 on the HEALING_SKILL row because the
    source line has no SelfTarget cell.  Raises TableError on any deviation from the measured
    shape, from the SkillList cross-reference or from the measured anchors.
    """
    path = os.path.join(STUDY, "client", AUTO_HUNTING_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (AUTO_HUNTING_SOURCE, record["reason"]))
    if record.get("mode") != AUTO_HUNTING_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (AUTO_HUNTING_SOURCE, record.get("mode"), AUTO_HUNTING_MODE))
    if record.get("version_base") != AUTO_HUNTING_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (AUTO_HUNTING_SOURCE, record.get("version_base"),
                            AUTO_HUNTING_VERSION_BASE))
    payload = record["decoded"]
    try:
        text = payload.decode(AUTO_HUNTING_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (AUTO_HUNTING_SOURCE, AUTO_HUNTING_ENCODING, exc))
    if text.encode(AUTO_HUNTING_ENCODING) != payload:
        raise TableError("%s: CP949 re-encode is not byte-identical" % AUTO_HUNTING_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % AUTO_HUNTING_SOURCE)
    if text.count("\r\n") != AUTO_HUNTING_SOURCE_LINES - 1 or \
            text.count("\n") != AUTO_HUNTING_SOURCE_LINES - 1 or \
            text.count("\r") != AUTO_HUNTING_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % AUTO_HUNTING_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != AUTO_HUNTING_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (AUTO_HUNTING_SOURCE, len(lines), AUTO_HUNTING_SOURCE_LINES))
    token_histogram = {}
    plain_headers = []
    commented_out = []
    rows = []
    for index, line in enumerate(lines):
        number = index + 1
        if not line:
            raise TableError("%s: line %d is blank" % (AUTO_HUNTING_SOURCE, number))
        parts = line.split("\t")
        token_histogram[len(parts)] = token_histogram.get(len(parts), 0) + 1
        if line.startswith("//"):
            if line.startswith("//#"):
                if len(parts) != 7 or parts[0] != "//#BUFF_SKILL":
                    raise TableError("%s: commented line %d shape %r is not the measured "
                                     "'//#BUFF_SKILL' 7-token row"
                                     % (AUTO_HUNTING_SOURCE, number, parts))
                if parts[5] != "" or parts[6] != AUTO_HUNTING_COMMENTED_OUT_NOTE:
                    raise TableError("%s: commented line %d trailing tokens %r != ['', %r]"
                                     % (AUTO_HUNTING_SOURCE, number, parts[5:],
                                        AUTO_HUNTING_COMMENTED_OUT_NOTE))
                for column in (1, 2):
                    cell = parts[column]
                    if not _is_plain_integer_literal(cell) or str(int(cell)) != cell:
                        raise TableError("%s: commented line %d token column %d %r is not a "
                                         "canonical integer literal"
                                         % (AUTO_HUNTING_SOURCE, number, column, cell))
                if parts[3] not in ("0", "1"):
                    raise TableError("%s: commented line %d token column 3 %r is not 0/1"
                                     % (AUTO_HUNTING_SOURCE, number, parts[3]))
                commented_out.append((number, int(parts[1]), int(parts[2]), int(parts[3]),
                                      parts[4]))
            else:
                plain_headers.append((number, parts))
            continue
        kind = parts[0]
        if kind not in tuple("#" + name for name in AUTO_HUNTING_KINDS):
            raise TableError("%s: line %d directive %r is not #HEALING_SKILL/#BUFF_SKILL"
                             % (AUTO_HUNTING_SOURCE, number, kind))
        if len(parts) != AUTO_HUNTING_SOURCE_COLUMNS:
            raise TableError("%s: line %d has %d tab tokens (expected %d): %r"
                             % (AUTO_HUNTING_SOURCE, number, len(parts),
                                AUTO_HUNTING_SOURCE_COLUMNS, line))
        for column in (1, 2):
            cell = parts[column]
            if not _is_plain_integer_literal(cell) or str(int(cell)) != cell:
                raise TableError("%s: line %d token column %d %r is not a canonical integer "
                                 "literal" % (AUTO_HUNTING_SOURCE, number, column, cell))
        if kind == "#HEALING_SKILL":
            if parts[4] != "":
                raise TableError("%s: line %d #HEALING_SKILL trailing token %r is not empty"
                                 % (AUTO_HUNTING_SOURCE, number, parts[4]))
            self_target = AUTO_HUNTING_SELFTARGET_ABSENT
            display_name = parts[3]
        else:
            if parts[3] not in ("0", "1"):
                raise TableError("%s: line %d SelfTarget %r is not 0/1"
                                 % (AUTO_HUNTING_SOURCE, number, parts[3]))
            self_target = int(parts[3])
            display_name = parts[4]
        if not display_name or display_name != display_name.strip():
            raise TableError("%s: line %d DisplayName is empty or padded: %r"
                             % (AUTO_HUNTING_SOURCE, number, display_name))
        rows.append((kind[1:], int(parts[1]), int(parts[2]), self_target, display_name))
    if len(rows) != AUTO_HUNTING_ROWS:
        raise TableError("%s: %d active rows != %d"
                         % (AUTO_HUNTING_SOURCE, len(rows), AUTO_HUNTING_ROWS))
    if tuple(number for number, _parts in plain_headers) != AUTO_HUNTING_PLAIN_HEADER_LINES:
        raise TableError("%s: plain header lines %r != %r"
                         % (AUTO_HUNTING_SOURCE,
                            tuple(number for number, _parts in plain_headers),
                            AUTO_HUNTING_PLAIN_HEADER_LINES))
    if tuple(tuple(parts) for _number, parts in plain_headers) != AUTO_HUNTING_PLAIN_HEADERS:
        raise TableError("%s: plain header content does not match the measured headers: %r"
                         % (AUTO_HUNTING_SOURCE,
                            tuple(tuple(parts) for _number, parts in plain_headers)))
    if tuple(item[0] for item in commented_out) != AUTO_HUNTING_COMMENTED_OUT_LINES:
        raise TableError("%s: commented-out line numbers %r != %r"
                         % (AUTO_HUNTING_SOURCE,
                            tuple(item[0] for item in commented_out),
                            AUTO_HUNTING_COMMENTED_OUT_LINES))
    if tuple(commented_out) != AUTO_HUNTING_COMMENTED_OUT_ROWS:
        raise TableError("%s: commented-out rows %r != measured %r"
                         % (AUTO_HUNTING_SOURCE, tuple(commented_out),
                            AUTO_HUNTING_COMMENTED_OUT_ROWS))
    rows_kind_counts = {}
    for row in rows:
        rows_kind_counts[row[0]] = rows_kind_counts.get(row[0], 0) + 1
    if rows_kind_counts != dict(AUTO_HUNTING_KIND_COUNTS):
        raise TableError("%s: kind counts %r != measured %r"
                         % (AUTO_HUNTING_SOURCE, rows_kind_counts,
                            dict(AUTO_HUNTING_KIND_COUNTS)))
    if tuple(row[0] for row in rows) != ("HEALING_SKILL",) + ("BUFF_SKILL",) * (
            AUTO_HUNTING_ROWS - 1):
        raise TableError("%s: active row order is not 1 HEALING_SKILL + 17 BUFF_SKILL"
                         % AUTO_HUNTING_SOURCE)
    row_names = [row[0] + "_" + str(row[1]) for row in rows]
    if len(set(row_names)) != AUTO_HUNTING_ROWS:
        raise TableError("%s: %d distinct row names != %d"
                         % (AUTO_HUNTING_SOURCE, len(set(row_names)), AUTO_HUNTING_ROWS))
    if len(plain_headers) != 2 or token_histogram != {5: 20, 7: 3}:
        raise TableError("%s: token histogram %r != measured {5: 20, 7: 3}"
                         % (AUTO_HUNTING_SOURCE, token_histogram))
    skill_idx = [row[1] for row in rows]
    jin_skill_idx = [row[2] for row in rows]
    if len(set(skill_idx)) != AUTO_HUNTING_SKILL_IDX_DISTINCT:
        raise TableError("%s: %d distinct SkillIdx != %d"
                         % (AUTO_HUNTING_SOURCE, len(set(skill_idx)),
                            AUTO_HUNTING_SKILL_IDX_DISTINCT))
    duplicates = tuple(sorted(value for value in set(skill_idx)
                              if skill_idx.count(value) > 1))
    if duplicates != AUTO_HUNTING_SKILL_IDX_DUPLICATES:
        raise TableError("%s: SkillIdx duplicates %r != measured %r"
                         % (AUTO_HUNTING_SOURCE, duplicates,
                            AUTO_HUNTING_SKILL_IDX_DUPLICATES))
    skill_ids = set(int(skill[0]) for skill in skills)
    skill_names = dict((int(skill[0]), skill[1]) for skill in skills)
    skill_idx_hits = sum(1 for value in skill_idx if value in skill_ids)
    if skill_idx_hits != AUTO_HUNTING_SKILL_IDX_IN_SKILL_LIST:
        raise TableError("%s: SkillIdx hits in SkillList %d != %d"
                         % (AUTO_HUNTING_SOURCE, skill_idx_hits,
                            AUTO_HUNTING_SKILL_IDX_IN_SKILL_LIST))
    jin_nonzero = [value for value in jin_skill_idx if value != 0]
    if len(jin_nonzero) != AUTO_HUNTING_JIN_NONZERO:
        raise TableError("%s: %d non-zero JinSkillIdx != %d"
                         % (AUTO_HUNTING_SOURCE, len(jin_nonzero), AUTO_HUNTING_JIN_NONZERO))
    jin_hits = sum(1 for value in jin_nonzero if value in skill_ids)
    if jin_hits != AUTO_HUNTING_JIN_NONZERO_IN_SKILL_LIST:
        raise TableError("%s: non-zero JinSkillIdx hits in SkillList %d != %d"
                         % (AUTO_HUNTING_SOURCE, jin_hits,
                            AUTO_HUNTING_JIN_NONZERO_IN_SKILL_LIST))
    jin_zero_buff = tuple(row[1] for row in rows
                          if row[0] == "BUFF_SKILL" and row[2] == 0)
    if jin_zero_buff != AUTO_HUNTING_JIN_ZERO_BUFF_SKILL_IDS:
        raise TableError("%s: buff rows with JinSkillIdx 0 %r != measured %r"
                         % (AUTO_HUNTING_SOURCE, jin_zero_buff,
                            AUTO_HUNTING_JIN_ZERO_BUFF_SKILL_IDS))
    selftarget_counts = {}
    for row in rows:
        if row[0] == "BUFF_SKILL":
            selftarget_counts[row[3]] = selftarget_counts.get(row[3], 0) + 1
    if tuple(sorted(selftarget_counts.items())) != AUTO_HUNTING_SELFTARGET_COUNTS:
        raise TableError("%s: SelfTarget histogram %r != measured %r"
                         % (AUTO_HUNTING_SOURCE, tuple(sorted(selftarget_counts.items())),
                            AUTO_HUNTING_SELFTARGET_COUNTS))
    display_names = [row[4] for row in rows]
    if len(set(display_names)) != AUTO_HUNTING_DISPLAY_NAME_DISTINCT:
        raise TableError("%s: %d distinct DisplayName != %d"
                         % (AUTO_HUNTING_SOURCE, len(set(display_names)),
                            AUTO_HUNTING_DISPLAY_NAME_DISTINCT))
    length_histogram = {}
    for name in display_names:
        length_histogram[len(name)] = length_histogram.get(len(name), 0) + 1
    if tuple(sorted(length_histogram.items())) != AUTO_HUNTING_DISPLAY_NAME_LENGTHS:
        raise TableError("%s: DisplayName length histogram %r != measured %r"
                         % (AUTO_HUNTING_SOURCE, tuple(sorted(length_histogram.items())),
                            AUTO_HUNTING_DISPLAY_NAME_LENGTHS))
    if any(not all("\uac00" <= ch <= "\ud7a3" for ch in name) for name in display_names):
        raise TableError("%s: DisplayName contains a non-hangul character" % AUTO_HUNTING_SOURCE)
    same_name_rows = [row[0] + "_" + str(row[1]) for row in rows
                      if skill_names.get(row[1]) == row[4]]
    if len(same_name_rows) != AUTO_HUNTING_DISPLAY_NAME_EQUALS_SKILL_NAME:
        raise TableError("%s: %d DisplayName values equal the SkillList name != %d (%r)"
                         % (AUTO_HUNTING_SOURCE, len(same_name_rows),
                            AUTO_HUNTING_DISPLAY_NAME_EQUALS_SKILL_NAME, same_name_rows))
    by_name = dict(zip(row_names, rows))
    for name, expected in sorted(AUTO_HUNTING_ANCHORS.items()):
        actual = by_name.get(name)
        if actual != expected:
            raise TableError("%s: anchor row %s %r != measured %r"
                             % (AUTO_HUNTING_SOURCE, name, actual, expected))
    provenance = {
        "source": AUTO_HUNTING_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": AUTO_HUNTING_ENCODING,
        "cp949_reencode_identical": True,
        "source_lines": AUTO_HUNTING_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "field_separator": "tab",
        "columns_per_line": AUTO_HUNTING_SOURCE_COLUMNS,
        "row_name": "Kind + '_' + decimal SkillIdx",
        "plain_header_lines": list(AUTO_HUNTING_PLAIN_HEADER_LINES),
        "commented_out_lines": list(AUTO_HUNTING_COMMENTED_OUT_LINES),
    }
    stats = {
        "kind_counts": list(AUTO_HUNTING_KIND_COUNTS),
        "skill_idx_distinct": len(set(skill_idx)),
        "skill_idx_duplicates": list(duplicates),
        "skill_idx_in_skill_list": skill_idx_hits,
        "jin_skill_idx_nonzero": len(jin_nonzero),
        "jin_skill_idx_in_skill_list": jin_hits,
        "jin_zero_buff_skill_ids": list(jin_zero_buff),
        "selftarget_counts": list(AUTO_HUNTING_SELFTARGET_COUNTS),
        "display_name_distinct": len(set(display_names)),
        "display_name_lengths": list(AUTO_HUNTING_DISPLAY_NAME_LENGTHS),
        "display_name_equals_skill_name": len(same_name_rows),
        "plain_headers": [list(item) for item in AUTO_HUNTING_PLAIN_HEADERS],
        "commented_out_rows": [list(item) for item in AUTO_HUNTING_COMMENTED_OUT_ROWS],
        "commented_out_skill_idx_in_skill_list": [
            item[1] for item in AUTO_HUNTING_COMMENTED_OUT_ROWS if item[1] in skill_ids],
        "commented_out_skill_idx_absent_from_skill_list": [
            item[1] for item in AUTO_HUNTING_COMMENTED_OUT_ROWS if item[1] not in skill_ids],
    }
    return rows, provenance, stats


def load_tower_of_honor_info(items):
    """Decode Resource/TowerOfHonorInfo.bin into 120 rows x 83 CSV columns (LXJ-642)."""
    path = os.path.join(STUDY, "client", TOWER_OF_HONOR_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (TOWER_OF_HONOR_SOURCE, record["reason"]))
    if record.get("mode") != TOWER_OF_HONOR_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (TOWER_OF_HONOR_SOURCE, record.get("mode"), TOWER_OF_HONOR_MODE))
    if record.get("version_base") != TOWER_OF_HONOR_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (TOWER_OF_HONOR_SOURCE, record.get("version_base"),
                            TOWER_OF_HONOR_VERSION_BASE))
    payload = record["decoded"]
    try:
        text = payload.decode(TOWER_OF_HONOR_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (TOWER_OF_HONOR_SOURCE, TOWER_OF_HONOR_ENCODING, exc))
    if text.encode(TOWER_OF_HONOR_ENCODING) != payload:
        raise TableError("%s: CP949 re-encode is not byte-identical" % TOWER_OF_HONOR_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % TOWER_OF_HONOR_SOURCE)
    if text.count("\r\n") != TOWER_OF_HONOR_SOURCE_LINES - 1 or \
            text.count("\n") != TOWER_OF_HONOR_SOURCE_LINES - 1 or \
            text.count("\r") != TOWER_OF_HONOR_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % TOWER_OF_HONOR_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != TOWER_OF_HONOR_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (TOWER_OF_HONOR_SOURCE, len(lines), TOWER_OF_HONOR_SOURCE_LINES))
    comment_rows = []
    blank_lines = []
    directives = []
    for index, line in enumerate(lines):
        parts = line.split("\t")
        if len(parts) != TOWER_OF_HONOR_SOURCE_COLUMNS:
            raise TableError("%s: line %d has %d tab tokens != %d"
                             % (TOWER_OF_HONOR_SOURCE, index, len(parts),
                                TOWER_OF_HONOR_SOURCE_COLUMNS))
        last = len(parts)
        while last > 0 and parts[last - 1] == "":
            last -= 1
        if last == 0:
            blank_lines.append(index)
            continue
        if any(part == "" for part in parts[:last]):
            raise TableError("%s: line %d has an empty token before a non-empty token"
                             % (TOWER_OF_HONOR_SOURCE, index))
        non_empty = tuple(parts[:last])
        first = non_empty[0]
        if first.startswith("//"):
            comment_rows.append((index, non_empty))
            continue
        if not first.startswith("*"):
            raise TableError("%s: line %d first token %r is not a '//' comment or '*SECTION'"
                             % (TOWER_OF_HONOR_SOURCE, index, first))
        section = first[1:]
        if section not in TOWER_OF_HONOR_SECTIONS:
            raise TableError("%s: line %d directive %r is not one of %r"
                             % (TOWER_OF_HONOR_SOURCE, index, first,
                                TOWER_OF_HONOR_SECTIONS))
        directives.append((index, section, non_empty[1:]))
    if tuple(index for index, _ in comment_rows) != TOWER_OF_HONOR_COMMENT_LINES:
        raise TableError("%s: comment line indices %r != %r"
                         % (TOWER_OF_HONOR_SOURCE,
                            tuple(index for index, _ in comment_rows),
                            TOWER_OF_HONOR_COMMENT_LINES))
    if tuple(comment_rows) != TOWER_OF_HONOR_COMMENT_ROWS:
        raise TableError("%s: comment lines do not match the measured comment headers: %r"
                         % (TOWER_OF_HONOR_SOURCE, tuple(comment_rows)))
    if tuple(blank_lines) != TOWER_OF_HONOR_BLANK_LINES:
        raise TableError("%s: blank line indices %r != %r"
                         % (TOWER_OF_HONOR_SOURCE, tuple(blank_lines),
                            TOWER_OF_HONOR_BLANK_LINES))
    expected_order = tuple(section for section, count in TOWER_OF_HONOR_SECTION_COUNTS
                           for _ in range(count))
    if tuple(section for _, section, _ in directives) != expected_order:
        raise TableError("%s: directive order/counts differ from the measured %r"
                         % (TOWER_OF_HONOR_SOURCE, TOWER_OF_HONOR_SECTION_COUNTS))
    widths = {"FLOOR_MAX": 1, "PLAYER_MAX_PER_FLOOR": 1, "TIMES": 4, "START_TIME": 3,
              "GROUP": 23, "REVIVAL_POINT": 2, "RESULT_REWARD": 7, "RANKING_REWARD": 41}
    parsed_directives = []
    for index, section, values in directives:
        if len(values) != widths[section]:
            raise TableError("%s: line %d *%s has %d non-empty value tokens != %d"
                             % (TOWER_OF_HONOR_SOURCE, index, section, len(values),
                                widths[section]))
        ints = []
        for position, cell in enumerate(values):
            if not _is_plain_integer_literal(cell) or str(int(cell)) != cell:
                raise TableError("%s: line %d value token %d %r is not a canonical integer "
                                 "literal" % (TOWER_OF_HONOR_SOURCE, index, position, cell))
            ints.append(int(cell))
        parsed_directives.append((index, section, ints))
    parsed = {}
    for index, section, ints in parsed_directives:
        parsed.setdefault(section, []).append((index, ints))
    if [values for _, values in parsed["FLOOR_MAX"]] != [[TOWER_OF_HONOR_FLOOR_MAX]]:
        raise TableError("%s: *FLOOR_MAX does not match the measured value"
                         % TOWER_OF_HONOR_SOURCE)
    if [values for _, values in parsed["PLAYER_MAX_PER_FLOOR"]] != \
            [[TOWER_OF_HONOR_PLAYER_MAX_PER_FLOOR]]:
        raise TableError("%s: *PLAYER_MAX_PER_FLOOR does not match the measured value"
                         % TOWER_OF_HONOR_SOURCE)
    if [tuple(values) for _, values in parsed["TIMES"]] != [TOWER_OF_HONOR_TIMES]:
        raise TableError("%s: *TIMES does not match the measured values"
                         % TOWER_OF_HONOR_SOURCE)
    if tuple(tuple(values) for _, values in parsed["START_TIME"]) != TOWER_OF_HONOR_START_TIMES:
        raise TableError("%s: *START_TIME does not match the measured rows"
                         % TOWER_OF_HONOR_SOURCE)
    group_actual = tuple((values[0], values[1], values[2], tuple(values[3:]))
                         for _, values in parsed["GROUP"])
    if group_actual != TOWER_OF_HONOR_GROUP_FLOORS:
        raise TableError("%s: *GROUP does not match the measured rows"
                         % TOWER_OF_HONOR_SOURCE)
    if tuple(tuple(values) for _, values in parsed["REVIVAL_POINT"]) != \
            TOWER_OF_HONOR_REVIVAL_POINTS:
        raise TableError("%s: *REVIVAL_POINT does not match the measured rows"
                         % TOWER_OF_HONOR_SOURCE)
    for expected_floor, (index, values) in enumerate(parsed["RESULT_REWARD"], 1):
        if values[0] != expected_floor or tuple(values[1:]) != TOWER_OF_HONOR_RESULT_REWARD:
            raise TableError("%s: line %d *RESULT_REWARD floor %d does not match the measured "
                             "values %r" % (TOWER_OF_HONOR_SOURCE, index, expected_floor,
                                            tuple(values[1:])))
    for expected_floor, (index, values) in enumerate(parsed["RANKING_REWARD"], 1):
        if values[0] != expected_floor:
            raise TableError("%s: line %d *RANKING_REWARD floor %d is not the expected floor %d"
                             % (TOWER_OF_HONOR_SOURCE, index, values[0], expected_floor))
        pairs = tuple((values[1 + 2 * slot], values[2 + 2 * slot])
                      for slot in range(TOWER_OF_HONOR_RANK_SLOTS))
        matched = [group for group in TOWER_OF_HONOR_RANKING_GROUPS
                   if group[0] <= expected_floor <= group[1] and group[2] == pairs]
        if len(matched) != 1:
            raise TableError("%s: line %d *RANKING_REWARD floor %d pairs differ from the "
                             "measured groups: %r"
                             % (TOWER_OF_HONOR_SOURCE, index, expected_floor, pairs))
    rows = []
    ordinal_by_section = {}
    for index, section, ints in parsed_directives:
        ordinal = ordinal_by_section.get(section, 0) + 1
        ordinal_by_section[section] = ordinal
        if section in TOWER_OF_HONOR_SINGLE_SECTIONS:
            name = section
        else:
            name = "%s_%d" % (section, ordinal)
        if section == "FLOOR_MAX":
            fields = {"FloorMax": ints[0]}
        elif section == "PLAYER_MAX_PER_FLOOR":
            fields = {"PlayerMaxPerFloor": ints[0]}
        elif section == "TIMES":
            fields = {"PrepMinutes": ints[0], "BattleMinutes": ints[1],
                      "ResultMinutes": ints[2], "EarlyEndMinutes": ints[3]}
        elif section == "START_TIME":
            fields = {"StartDay": ints[0], "StartHour": ints[1], "StartMinute": ints[2]}
        elif section == "GROUP":
            fields = {"GroupNo": ints[0], "MapNo": ints[1], "EntryMapMoveNo": ints[2]}
            for slot in range(TOWER_OF_HONOR_FLOOR_SLOTS):
                fields["Floor%d" % (slot + 1)] = ints[3 + slot]
        elif section == "REVIVAL_POINT":
            fields = {"RevivalX": ints[0], "RevivalZ": ints[1]}
        elif section == "RESULT_REWARD":
            fields = {"Floor": ints[0],
                      "KeyRewardItemId": ints[1], "KeyRewardItemCount": ints[2],
                      "KillRewardItemId": ints[3], "KillRewardItemCount": ints[4],
                      "JoinRewardItemId": ints[5], "JoinRewardItemCount": ints[6]}
        else:
            fields = {"Floor": ints[0]}
            for slot in range(TOWER_OF_HONOR_RANK_SLOTS):
                fields["Rank%dItemId" % (slot + 1)] = ints[1 + slot * 2]
                fields["Rank%dCount" % (slot + 1)] = ints[2 + slot * 2]
        rows.append(_tower_of_honor_row(name, section, fields))
    if len(rows) != TOWER_OF_HONOR_ROWS:
        raise TableError("%s: %d rows != %d" % (TOWER_OF_HONOR_SOURCE, len(rows),
                                                TOWER_OF_HONOR_ROWS))
    names = [row[0] for row in rows]
    if len(set(names)) != TOWER_OF_HONOR_ROWS:
        raise TableError("%s: row names are not unique" % TOWER_OF_HONOR_SOURCE)
    column_count = len(TOWER_OF_HONOR_CSV_COLUMNS)
    if any(len(row) != column_count for row in rows):
        raise TableError("%s: row width does not match %d columns"
                         % (TOWER_OF_HONOR_SOURCE, column_count))
    by_name = dict(zip(names, rows))
    for name in sorted(TOWER_OF_HONOR_ANCHORS):
        if by_name.get(name) != TOWER_OF_HONOR_ANCHORS[name]:
            raise TableError("%s: anchor row %s does not match the measured row"
                             % (TOWER_OF_HONOR_SOURCE, name))
    item_names = dict((item[0], item[1]) for item in items)
    reward_ids = set()
    for row in rows:
        if row[1] == "RANKING_REWARD":
            for slot in range(TOWER_OF_HONOR_RANK_SLOTS):
                reward_ids.add(row[TOWER_OF_HONOR_COLUMN_INDEX["Rank%dItemId" % (slot + 1)]])
        if row[1] == "RESULT_REWARD":
            for column in ("KeyRewardItemId", "KillRewardItemId", "JoinRewardItemId"):
                reward_ids.add(row[TOWER_OF_HONOR_COLUMN_INDEX[column]])
    reward_ids.discard(0)
    if tuple(sorted(reward_ids)) != TOWER_OF_HONOR_REWARD_ITEM_IDS:
        raise TableError("%s: reward item ids %r != measured %r"
                         % (TOWER_OF_HONOR_SOURCE, sorted(reward_ids),
                            TOWER_OF_HONOR_REWARD_ITEM_IDS))
    missing_ids = sorted(value for value in reward_ids if value not in item_names)
    if missing_ids:
        raise TableError("%s: reward item ids absent from ItemList: %r"
                         % (TOWER_OF_HONOR_SOURCE, missing_ids))
    provenance = {
        "source": TOWER_OF_HONOR_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": TOWER_OF_HONOR_ENCODING,
        "cp949_reencode_identical": True,
        "source_lines": TOWER_OF_HONOR_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "field_separator": "tab",
        "columns_per_line": TOWER_OF_HONOR_SOURCE_COLUMNS,
        "row_name": ("single-line sections use the section name; other sections use "
                     "SECTION + '_' + 1-based ordinal"),
        "comment_lines": list(TOWER_OF_HONOR_COMMENT_LINES),
        "blank_lines": list(TOWER_OF_HONOR_BLANK_LINES),
    }
    section_counts = tuple((section, len(parsed[section]))
                           for section in TOWER_OF_HONOR_SECTIONS)
    stats = {
        "section_counts": [list(item) for item in section_counts],
        "comment_lines": list(TOWER_OF_HONOR_COMMENT_LINES),
        "blank_lines": list(TOWER_OF_HONOR_BLANK_LINES),
        "floor_slots": TOWER_OF_HONOR_FLOOR_SLOTS,
        "rank_slots": TOWER_OF_HONOR_RANK_SLOTS,
        "reward_item_ids": sorted(reward_ids),
        "reward_item_names": dict((value, item_names[value])
                                  for value in sorted(reward_ids)),
        "reward_item_in_item_list": len(reward_ids),
    }
    return rows, provenance, stats


def load_titan_mix_list(items):
    """Decode Resource/TitanMixList.bin into 1404 rows x 23 CSV columns (LXJ-643)."""
    path = os.path.join(STUDY, "client", TITAN_MIX_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (TITAN_MIX_SOURCE, record["reason"]))
    if record.get("mode") != TITAN_MIX_MODE:
        raise TableError("%s: decode mode %r != %r"
                         % (TITAN_MIX_SOURCE, record.get("mode"), TITAN_MIX_MODE))
    if record.get("version_base") != TITAN_MIX_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (TITAN_MIX_SOURCE, record.get("version_base"),
                            TITAN_MIX_VERSION_BASE))
    payload = record["decoded"]
    try:
        text = payload.decode(TITAN_MIX_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (TITAN_MIX_SOURCE, TITAN_MIX_ENCODING, exc))
    if text.encode(TITAN_MIX_ENCODING) != payload:
        raise TableError("%s: CP949 re-encode is not byte-identical" % TITAN_MIX_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % TITAN_MIX_SOURCE)
    if text.count("\r\n") != TITAN_MIX_SOURCE_LINES - 1 or \
            text.count("\n") != TITAN_MIX_SOURCE_LINES - 1 or \
            text.count("\r") != TITAN_MIX_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % TITAN_MIX_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != TITAN_MIX_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (TITAN_MIX_SOURCE, len(lines), TITAN_MIX_SOURCE_LINES))

    def require_int(cell, column, number):
        if cell.startswith("-") or not _is_plain_integer_literal(cell) or \
                str(int(cell)) != cell:
            raise TableError("%s: line %d column %d %r is not a canonical non-negative integer"
                             % (TITAN_MIX_SOURCE, number, column, cell))
        return int(cell)

    rows = []
    source_rows = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != TITAN_MIX_SOURCE_COLUMNS:
            raise TableError("%s: line %d has %d tab tokens != %d"
                             % (TITAN_MIX_SOURCE, number, len(parts),
                                TITAN_MIX_SOURCE_COLUMNS))
        for column in TITAN_MIX_TRAILING_EMPTY_COLUMNS:
            if parts[column] != "":
                raise TableError("%s: line %d column %d is not empty (%r)"
                                 % (TITAN_MIX_SOURCE, number, column, parts[column]))
        base_id = require_int(parts[0], 0, number)
        base_name = parts[1]
        if base_name == "":
            raise TableError("%s: line %d column 1 BaseItemName is empty"
                             % (TITAN_MIX_SOURCE, number))
        base_count = require_int(parts[2], 2, number)
        result_id = require_int(parts[3], 3, number)
        result_name = parts[4]
        if result_name == "":
            raise TableError("%s: line %d column 4 ResultItemName is empty"
                             % (TITAN_MIX_SOURCE, number))
        result_count = require_int(parts[5], 5, number)
        value6 = require_int(parts[6], 6, number)
        value7 = require_int(parts[7], 7, number)
        material_count = require_int(parts[8], 8, number)
        slots = []
        non_empty_slots = 0
        for slot_index, (id_col, name_col, qty_col) in enumerate(
                TITAN_MIX_SLOT_SOURCE_COLUMNS):
            cells = (parts[id_col], parts[name_col], parts[qty_col])
            if all(cell == "" for cell in cells):
                slots.extend((0, "", 0))
                continue
            if any(cell == "" for cell in cells):
                raise TableError("%s: line %d material slot %d is partially empty: %r"
                                 % (TITAN_MIX_SOURCE, number, slot_index + 1, cells))
            slots.extend((require_int(parts[id_col], id_col, number), parts[name_col],
                          require_int(parts[qty_col], qty_col, number)))
            non_empty_slots += 1
        if non_empty_slots != material_count:
            raise TableError("%s: line %d MaterialCount %d != non-empty slots %d"
                             % (TITAN_MIX_SOURCE, number, material_count,
                                non_empty_slots))
        rows.append((number, base_id, base_name, base_count, result_id, result_name,
                     result_count, value6, value7, material_count) + tuple(slots))
        source_rows.append(tuple(parts))

    def histogram(values):
        counts = {}
        for value in values:
            counts[value] = counts.get(value, 0) + 1
        return tuple(sorted(counts.items()))

    base_ids = [row[1] for row in rows]
    base_names = [row[2] for row in rows]
    base_counts = [row[3] for row in rows]
    result_ids = [row[4] for row in rows]
    result_names = [row[5] for row in rows]
    result_counts = [row[6] for row in rows]
    value6s = [row[7] for row in rows]
    value7s = [row[8] for row in rows]
    material_counts = [row[9] for row in rows]

    if len(set(base_ids)) != TITAN_MIX_DISTINCT_BASE_IDS:
        raise TableError("%s: %d distinct BaseItemId != %d"
                         % (TITAN_MIX_SOURCE, len(set(base_ids)),
                            TITAN_MIX_DISTINCT_BASE_IDS))
    if len(set(base_names)) != TITAN_MIX_DISTINCT_BASE_NAMES:
        raise TableError("%s: %d distinct BaseItemName != %d"
                         % (TITAN_MIX_SOURCE, len(set(base_names)),
                            TITAN_MIX_DISTINCT_BASE_NAMES))
    if len(set(result_ids)) != TITAN_MIX_DISTINCT_RESULT_IDS:
        raise TableError("%s: %d distinct ResultItemId != %d"
                         % (TITAN_MIX_SOURCE, len(set(result_ids)),
                            TITAN_MIX_DISTINCT_RESULT_IDS))
    if len(set(result_names)) != TITAN_MIX_DISTINCT_RESULT_NAMES:
        raise TableError("%s: %d distinct ResultItemName != %d"
                         % (TITAN_MIX_SOURCE, len(set(result_names)),
                            TITAN_MIX_DISTINCT_RESULT_NAMES))
    if min(base_ids) != TITAN_MIX_BASE_ID_MIN or max(base_ids) != TITAN_MIX_BASE_ID_MAX:
        raise TableError("%s: BaseItemId range %d..%d != %d..%d"
                         % (TITAN_MIX_SOURCE, min(base_ids), max(base_ids),
                            TITAN_MIX_BASE_ID_MIN, TITAN_MIX_BASE_ID_MAX))
    if min(result_ids) != TITAN_MIX_RESULT_ID_MIN or \
            max(result_ids) != TITAN_MIX_RESULT_ID_MAX:
        raise TableError("%s: ResultItemId range %d..%d != %d..%d"
                         % (TITAN_MIX_SOURCE, min(result_ids), max(result_ids),
                            TITAN_MIX_RESULT_ID_MIN, TITAN_MIX_RESULT_ID_MAX))
    if histogram(base_counts) != TITAN_MIX_BASE_COUNT_HISTOGRAM:
        raise TableError("%s: BaseCount histogram %r != %r"
                         % (TITAN_MIX_SOURCE, histogram(base_counts),
                            TITAN_MIX_BASE_COUNT_HISTOGRAM))
    if any(value != TITAN_MIX_RESULT_COUNT for value in result_counts):
        raise TableError("%s: ResultCount is not literal %d on all rows"
                         % (TITAN_MIX_SOURCE, TITAN_MIX_RESULT_COUNT))
    if histogram(value6s) != TITAN_MIX_VALUE6_HISTOGRAM:
        raise TableError("%s: Value6 histogram %r != %r"
                         % (TITAN_MIX_SOURCE, histogram(value6s),
                            TITAN_MIX_VALUE6_HISTOGRAM))
    if len(set(value7s)) != TITAN_MIX_VALUE7_DISTINCT or \
            min(value7s) != TITAN_MIX_VALUE7_MIN or \
            max(value7s) != TITAN_MIX_VALUE7_MAX:
        raise TableError("%s: Value7 distinct/range %d/%d..%d != %d/%d..%d"
                         % (TITAN_MIX_SOURCE, len(set(value7s)), min(value7s),
                            max(value7s), TITAN_MIX_VALUE7_DISTINCT,
                            TITAN_MIX_VALUE7_MIN, TITAN_MIX_VALUE7_MAX))
    if histogram(material_counts) != TITAN_MIX_MATERIAL_COUNT_HISTOGRAM:
        raise TableError("%s: MaterialCount histogram %r != %r"
                         % (TITAN_MIX_SOURCE, histogram(material_counts),
                            TITAN_MIX_MATERIAL_COUNT_HISTOGRAM))

    slot_nonempty = []
    slot_distinct_ids = []
    material_ids = set()
    for slot_index in range(4):
        id_index = 10 + slot_index * 3
        ids = [row[id_index] for row in rows if row[id_index] != 0]
        if len(ids) != TITAN_MIX_SLOT_NONEMPTY[slot_index]:
            raise TableError("%s: material slot %d non-empty %d != %d"
                             % (TITAN_MIX_SOURCE, slot_index + 1, len(ids),
                                TITAN_MIX_SLOT_NONEMPTY[slot_index]))
        if len(set(ids)) != TITAN_MIX_SLOT_DISTINCT_IDS[slot_index]:
            raise TableError("%s: material slot %d distinct ids %d != %d"
                             % (TITAN_MIX_SOURCE, slot_index + 1, len(set(ids)),
                                TITAN_MIX_SLOT_DISTINCT_IDS[slot_index]))
        slot_nonempty.append(len(ids))
        slot_distinct_ids.append(len(set(ids)))
        material_ids.update(ids)
    if len(material_ids) != TITAN_MIX_MATERIAL_IDS_DISTINCT:
        raise TableError("%s: %d distinct material ids != %d"
                         % (TITAN_MIX_SOURCE, len(material_ids),
                            TITAN_MIX_MATERIAL_IDS_DISTINCT))

    for id_index, name_index in ((1, 2), (4, 5), (10, 11), (13, 14), (16, 17), (19, 20)):
        seen = {}
        for row in rows:
            item_id, item_name = row[id_index], row[name_index]
            if item_id == 0:
                if item_name != "":
                    raise TableError("%s: EntryId %d has an empty id with name %r"
                                     % (TITAN_MIX_SOURCE, row[0], item_name))
                continue
            if item_name == "":
                raise TableError("%s: EntryId %d has id %d without a name"
                                 % (TITAN_MIX_SOURCE, row[0], item_id))
            if seen.setdefault(item_id, item_name) != item_name:
                raise TableError("%s: id %d maps to both %r and %r"
                                 % (TITAN_MIX_SOURCE, item_id, seen[item_id],
                                    item_name))

    group_counts = {}
    for source_row in source_rows:
        group_counts[source_row] = group_counts.get(source_row, 0) + 1
    duplicate_counts = [count for count in group_counts.values() if count > 1]
    if len(duplicate_counts) != TITAN_MIX_DUPLICATE_GROUPS:
        raise TableError("%s: %d exact duplicate row groups != %d"
                         % (TITAN_MIX_SOURCE, len(duplicate_counts),
                            TITAN_MIX_DUPLICATE_GROUPS))
    if sum(duplicate_counts) != TITAN_MIX_DUPLICATE_ROWS:
        raise TableError("%s: %d rows in duplicate groups != %d"
                         % (TITAN_MIX_SOURCE, sum(duplicate_counts),
                            TITAN_MIX_DUPLICATE_ROWS))
    if max(duplicate_counts) != TITAN_MIX_DUPLICATE_MAX:
        raise TableError("%s: max duplicate group %d != %d"
                         % (TITAN_MIX_SOURCE, max(duplicate_counts),
                            TITAN_MIX_DUPLICATE_MAX))

    by_entry = dict((row[0], row) for row in rows)
    if len(by_entry) != TITAN_MIX_ROWS:
        raise TableError("%s: %d distinct EntryId != %d"
                         % (TITAN_MIX_SOURCE, len(by_entry), TITAN_MIX_ROWS))
    for entry_id in sorted(TITAN_MIX_ANCHORS):
        if by_entry.get(entry_id) != TITAN_MIX_ANCHORS[entry_id]:
            raise TableError("%s: anchor EntryId %d differs: %r != %r"
                             % (TITAN_MIX_SOURCE, entry_id, by_entry.get(entry_id),
                                TITAN_MIX_ANCHORS[entry_id]))

    item_ids = set(item[0] for item in items)

    def distinct_hits(values):
        distinct = sorted(set(values))
        return (len([value for value in distinct if value in item_ids]), len(distinct))

    base_hits = distinct_hits(base_ids)
    result_hits = distinct_hits(result_ids)
    slot_hits = []
    for slot_index in range(4):
        id_index = 10 + slot_index * 3
        slot_hits.append(distinct_hits([row[id_index] for row in rows
                                        if row[id_index] != 0]))
    if base_hits != TITAN_MIX_ITEM_HITS["base_item_ids"] or \
            result_hits != TITAN_MIX_ITEM_HITS["result_item_ids"] or \
            slot_hits[0] != TITAN_MIX_ITEM_HITS["material_1_ids"] or \
            slot_hits[1] != TITAN_MIX_ITEM_HITS["material_2_ids"] or \
            slot_hits[2] != TITAN_MIX_ITEM_HITS["material_3_ids"] or \
            slot_hits[3] != TITAN_MIX_ITEM_HITS["material_4_ids"]:
        raise TableError("%s: ItemList hits differ: base %r result %r slots %r"
                         % (TITAN_MIX_SOURCE, base_hits, result_hits, tuple(slot_hits)))

    provenance = {
        "source": TITAN_MIX_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record["mode"],
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": TITAN_MIX_ENCODING,
        "cp949_reencode_identical": True,
        "source_lines": TITAN_MIX_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "field_separator": "tab",
        "columns_per_line": TITAN_MIX_SOURCE_COLUMNS,
        "row_name": "decimal EntryId (1-based source line ordinal)",
    }
    stats = {
        "base_ids_distinct": len(set(base_ids)),
        "base_names_distinct": len(set(base_names)),
        "result_ids_distinct": len(set(result_ids)),
        "result_names_distinct": len(set(result_names)),
        "base_count_histogram": [list(item) for item in histogram(base_counts)],
        "value6_histogram": [list(item) for item in histogram(value6s)],
        "value7_distinct": len(set(value7s)),
        "material_count_histogram": [list(item) for item in histogram(material_counts)],
        "slot_nonempty": slot_nonempty,
        "slot_distinct_ids": slot_distinct_ids,
        "material_ids_distinct": len(material_ids),
        "duplicate_groups": len(duplicate_counts),
        "duplicate_rows": sum(duplicate_counts),
        "duplicate_max": max(duplicate_counts),
        "base_item_hits": list(base_hits),
        "result_item_hits": list(result_hits),
        "material_slot_hits": [list(hit) for hit in slot_hits],
        "anchor_rows": sorted(TITAN_MIX_ANCHORS),
    }
    return rows, provenance, stats


def load_item_mix_list(items):
    """Decode Resource/ItemMixList.bin into 65312 rows x 30 CSV columns (LXJ-644)."""
    path = os.path.join(STUDY, "client", ITEM_MIX_SOURCE.replace("/", os.sep))
    with open(path, "rb") as handle:
        data = handle.read()
    record = decode_record(data, path)
    if record["status"] != "decoded":
        raise TableError("%s is blocked: %s" % (ITEM_MIX_SOURCE, record["reason"]))
    if record.get("version_base") != ITEM_MIX_VERSION_BASE:
        raise TableError("%s: version base %r != %r"
                         % (ITEM_MIX_SOURCE, record.get("version_base"),
                            ITEM_MIX_VERSION_BASE))
    payload = record["decoded"]
    try:
        text = payload.decode(ITEM_MIX_ENCODING)
    except UnicodeDecodeError as exc:
        raise TableError("%s: not strict %s: %s"
                         % (ITEM_MIX_SOURCE, ITEM_MIX_ENCODING, exc))
    if text.encode(ITEM_MIX_ENCODING) != payload:
        raise TableError("%s: CP949 re-encode is not byte-identical" % ITEM_MIX_SOURCE)
    if text.endswith("\n") or text.endswith("\r"):
        raise TableError("%s: unexpected trailing newline" % ITEM_MIX_SOURCE)
    if text.count("\r\n") != ITEM_MIX_SOURCE_LINES - 1 or \
            text.count("\n") != ITEM_MIX_SOURCE_LINES - 1 or \
            text.count("\r") != ITEM_MIX_SOURCE_LINES - 1:
        raise TableError("%s: expected CRLF line endings only" % ITEM_MIX_SOURCE)
    lines = text.split("\r\n")
    if len(lines) != ITEM_MIX_SOURCE_LINES:
        raise TableError("%s: %d lines != %d"
                         % (ITEM_MIX_SOURCE, len(lines), ITEM_MIX_SOURCE_LINES))

    def require_int(cell, column, number):
        if cell.startswith("-") or not _is_plain_integer_literal(cell) or \
                str(int(cell)) != cell:
            raise TableError("%s: line %d column %d %r is not a canonical non-negative integer"
                             % (ITEM_MIX_SOURCE, number, column, cell))
        return int(cell)

    rows = []
    source_rows = []
    for index, line in enumerate(lines):
        number = index + 1
        parts = line.split("\t")
        if len(parts) != ITEM_MIX_SOURCE_COLUMNS:
            raise TableError("%s: line %d has %d tab tokens != %d"
                             % (ITEM_MIX_SOURCE, number, len(parts),
                                ITEM_MIX_SOURCE_COLUMNS))
        base_id = require_int(parts[0], 0, number)
        flag1 = require_int(parts[1], 1, number)
        base_name = parts[2]
        if base_name == "":
            raise TableError("%s: line %d column 2 BaseItemName is empty"
                             % (ITEM_MIX_SOURCE, number))
        base_count = require_int(parts[3], 3, number)
        result_id = require_int(parts[4], 4, number)
        result_name = parts[5]
        if result_name == "":
            raise TableError("%s: line %d column 5 ResultItemName is empty"
                             % (ITEM_MIX_SOURCE, number))
        result_count = require_int(parts[6], 6, number)
        value7 = require_int(parts[7], 7, number)
        value8 = require_int(parts[8], 8, number)
        material_count = require_int(parts[9], 9, number)
        slots = []
        non_empty_slots = 0
        for slot_index, (id_col, name_col, qty_col) in enumerate(
                ITEM_MIX_SLOT_SOURCE_COLUMNS):
            cells = (parts[id_col], parts[name_col], parts[qty_col])
            if all(cell == "" for cell in cells):
                slots.extend((0, "", 0))
                continue
            if any(cell == "" for cell in cells):
                raise TableError("%s: line %d material slot %d is partially empty: %r"
                                 % (ITEM_MIX_SOURCE, number, slot_index + 1, cells))
            slots.extend((require_int(parts[id_col], id_col, number), parts[name_col],
                          require_int(parts[qty_col], qty_col, number)))
            non_empty_slots += 1
        if non_empty_slots != material_count:
            raise TableError("%s: line %d MaterialCount %d != non-empty slots %d"
                             % (ITEM_MIX_SOURCE, number, material_count,
                                non_empty_slots))
        rows.append((number, base_id, flag1, base_name, base_count, result_id,
                     result_name, result_count, value7, value8, material_count) +
                    tuple(slots))
        source_rows.append(tuple(parts))

    def histogram(values):
        counts = {}
        for value in values:
            counts[value] = counts.get(value, 0) + 1
        return tuple(sorted(counts.items()))

    base_ids = [row[1] for row in rows]
    flag1s = [row[2] for row in rows]
    base_names = [row[3] for row in rows]
    base_counts = [row[4] for row in rows]
    result_ids = [row[5] for row in rows]
    result_names = [row[6] for row in rows]
    result_counts = [row[7] for row in rows]
    value7s = [row[8] for row in rows]
    value8s = [row[9] for row in rows]
    material_counts = [row[10] for row in rows]

    if len(set(base_ids)) != ITEM_MIX_DISTINCT_BASE_IDS:
        raise TableError("%s: %d distinct BaseItemId != %d"
                         % (ITEM_MIX_SOURCE, len(set(base_ids)),
                            ITEM_MIX_DISTINCT_BASE_IDS))
    if len(set(base_names)) != ITEM_MIX_DISTINCT_BASE_NAMES:
        raise TableError("%s: %d distinct BaseItemName != %d"
                         % (ITEM_MIX_SOURCE, len(set(base_names)),
                            ITEM_MIX_DISTINCT_BASE_NAMES))
    if len(set(result_ids)) != ITEM_MIX_DISTINCT_RESULT_IDS:
        raise TableError("%s: %d distinct ResultItemId != %d"
                         % (ITEM_MIX_SOURCE, len(set(result_ids)),
                            ITEM_MIX_DISTINCT_RESULT_IDS))
    if len(set(result_names)) != ITEM_MIX_DISTINCT_RESULT_NAMES:
        raise TableError("%s: %d distinct ResultItemName != %d"
                         % (ITEM_MIX_SOURCE, len(set(result_names)),
                            ITEM_MIX_DISTINCT_RESULT_NAMES))
    if min(base_ids) != ITEM_MIX_BASE_ID_MIN or max(base_ids) != ITEM_MIX_BASE_ID_MAX:
        raise TableError("%s: BaseItemId range %d..%d != %d..%d"
                         % (ITEM_MIX_SOURCE, min(base_ids), max(base_ids),
                            ITEM_MIX_BASE_ID_MIN, ITEM_MIX_BASE_ID_MAX))
    if min(result_ids) != ITEM_MIX_RESULT_ID_MIN or \
            max(result_ids) != ITEM_MIX_RESULT_ID_MAX:
        raise TableError("%s: ResultItemId range %d..%d != %d..%d"
                         % (ITEM_MIX_SOURCE, min(result_ids), max(result_ids),
                            ITEM_MIX_RESULT_ID_MIN, ITEM_MIX_RESULT_ID_MAX))
    if histogram(flag1s) != ITEM_MIX_FLAG1_HISTOGRAM:
        raise TableError("%s: Flag1 histogram %r != %r"
                         % (ITEM_MIX_SOURCE, histogram(flag1s),
                            ITEM_MIX_FLAG1_HISTOGRAM))
    if histogram(base_counts) != ITEM_MIX_BASE_COUNT_HISTOGRAM:
        raise TableError("%s: BaseCount histogram %r != %r"
                         % (ITEM_MIX_SOURCE, histogram(base_counts),
                            ITEM_MIX_BASE_COUNT_HISTOGRAM))
    if histogram(result_counts) != ITEM_MIX_RESULT_COUNT_HISTOGRAM:
        raise TableError("%s: ResultCount histogram %r != %r"
                         % (ITEM_MIX_SOURCE, histogram(result_counts),
                            ITEM_MIX_RESULT_COUNT_HISTOGRAM))
    if len(set(value7s)) != ITEM_MIX_VALUE7_DISTINCT or \
            min(value7s) != ITEM_MIX_VALUE7_MIN or \
            max(value7s) != ITEM_MIX_VALUE7_MAX:
        raise TableError("%s: Value7 distinct/range %d/%d..%d != %d/%d..%d"
                         % (ITEM_MIX_SOURCE, len(set(value7s)), min(value7s),
                            max(value7s), ITEM_MIX_VALUE7_DISTINCT,
                            ITEM_MIX_VALUE7_MIN, ITEM_MIX_VALUE7_MAX))
    if histogram(value8s) != ITEM_MIX_VALUE8_HISTOGRAM:
        raise TableError("%s: Value8 histogram %r != %r"
                         % (ITEM_MIX_SOURCE, histogram(value8s),
                            ITEM_MIX_VALUE8_HISTOGRAM))
    if histogram(material_counts) != ITEM_MIX_MATERIAL_COUNT_HISTOGRAM:
        raise TableError("%s: MaterialCount histogram %r != %r"
                         % (ITEM_MIX_SOURCE, histogram(material_counts),
                            ITEM_MIX_MATERIAL_COUNT_HISTOGRAM))

    slot_nonempty = []
    slot_distinct_ids = []
    slot_distinct_names = []
    slot_distinct_qtys = []
    material_ids = set()
    for slot_index in range(6):
        id_index = 11 + slot_index * 3
        ids = [row[id_index] for row in rows if row[id_index] != 0]
        names = [row[id_index + 1] for row in rows if row[id_index] != 0]
        qtys = [row[id_index + 2] for row in rows if row[id_index] != 0]
        if len(ids) != ITEM_MIX_SLOT_NONEMPTY[slot_index]:
            raise TableError("%s: material slot %d non-empty %d != %d"
                             % (ITEM_MIX_SOURCE, slot_index + 1, len(ids),
                                ITEM_MIX_SLOT_NONEMPTY[slot_index]))
        if len(set(ids)) != ITEM_MIX_SLOT_DISTINCT_IDS[slot_index]:
            raise TableError("%s: material slot %d distinct ids %d != %d"
                             % (ITEM_MIX_SOURCE, slot_index + 1, len(set(ids)),
                                ITEM_MIX_SLOT_DISTINCT_IDS[slot_index]))
        if len(set(names)) != ITEM_MIX_SLOT_DISTINCT_NAMES[slot_index]:
            raise TableError("%s: material slot %d distinct names %d != %d"
                             % (ITEM_MIX_SOURCE, slot_index + 1, len(set(names)),
                                ITEM_MIX_SLOT_DISTINCT_NAMES[slot_index]))
        if len(set(qtys)) != ITEM_MIX_SLOT_DISTINCT_QTYS[slot_index]:
            raise TableError("%s: material slot %d distinct qtys %d != %d"
                             % (ITEM_MIX_SOURCE, slot_index + 1, len(set(qtys)),
                                ITEM_MIX_SLOT_DISTINCT_QTYS[slot_index]))
        slot_nonempty.append(len(ids))
        slot_distinct_ids.append(len(set(ids)))
        slot_distinct_names.append(len(set(names)))
        slot_distinct_qtys.append(len(set(qtys)))
        material_ids.update(ids)
    if len(material_ids) != ITEM_MIX_MATERIAL_IDS_DISTINCT:
        raise TableError("%s: %d distinct material ids != %d"
                         % (ITEM_MIX_SOURCE, len(material_ids),
                            ITEM_MIX_MATERIAL_IDS_DISTINCT))

    for id_index, name_index in ((1, 3), (5, 6), (11, 12), (14, 15), (17, 18),
                                 (20, 21), (23, 24), (26, 27)):
        seen = {}
        for row in rows:
            item_id, item_name = row[id_index], row[name_index]
            if item_id == 0:
                if item_name != "":
                    raise TableError("%s: EntryId %d has an empty id with name %r"
                                     % (ITEM_MIX_SOURCE, row[0], item_name))
                continue
            if item_name == "":
                raise TableError("%s: EntryId %d has id %d without a name"
                                 % (ITEM_MIX_SOURCE, row[0], item_id))
            if seen.setdefault(item_id, item_name) != item_name:
                raise TableError("%s: id %d maps to both %r and %r"
                                 % (ITEM_MIX_SOURCE, item_id, seen[item_id],
                                    item_name))

    group_counts = {}
    for source_row in source_rows:
        group_counts[source_row] = group_counts.get(source_row, 0) + 1
    duplicate_counts = [count for count in group_counts.values() if count > 1]
    if duplicate_counts:
        raise TableError("%s: %d exact duplicate row groups found, expected 0"
                         % (ITEM_MIX_SOURCE, len(duplicate_counts)))

    by_entry = dict((row[0], row) for row in rows)
    if len(by_entry) != ITEM_MIX_ROWS:
        raise TableError("%s: %d distinct EntryId != %d"
                         % (ITEM_MIX_SOURCE, len(by_entry), ITEM_MIX_ROWS))
    for entry_id in sorted(ITEM_MIX_ANCHORS):
        if by_entry.get(entry_id) != ITEM_MIX_ANCHORS[entry_id]:
            raise TableError("%s: anchor EntryId %d differs: %r != %r"
                             % (ITEM_MIX_SOURCE, entry_id, by_entry.get(entry_id),
                                ITEM_MIX_ANCHORS[entry_id]))

    item_ids = set(item[0] for item in items)

    def distinct_hits(values):
        distinct = sorted(set(values))
        return (len([value for value in distinct if value in item_ids]), len(distinct))

    base_hits = distinct_hits(base_ids)
    result_hits = distinct_hits(result_ids)
    slot_hits = []
    for slot_index in range(6):
        id_index = 11 + slot_index * 3
        slot_hits.append(distinct_hits([row[id_index] for row in rows
                                        if row[id_index] != 0]))
    expected_hits = [ITEM_MIX_ITEM_HITS["base_item_ids"],
                     ITEM_MIX_ITEM_HITS["result_item_ids"]] + \
        [ITEM_MIX_ITEM_HITS["material_%d_ids" % (slot + 1)] for slot in range(6)]
    if [base_hits, result_hits] + slot_hits != expected_hits:
        raise TableError("%s: ItemList hits differ: base %r result %r slots %r"
                         % (ITEM_MIX_SOURCE, base_hits, result_hits, tuple(slot_hits)))

    provenance = {
        "source": ITEM_MIX_SOURCE,
        "source_sha256": sha256_bytes(data),
        "version_base": record["version_base"],
        "mode": record.get("mode"),
        "decoded_bytes": len(payload),
        "decoded_sha256": sha256_bytes(payload),
        "encoding": ITEM_MIX_ENCODING,
        "cp949_reencode_identical": True,
        "source_lines": ITEM_MIX_SOURCE_LINES,
        "line_ending": "CRLF",
        "trailing_newline": False,
        "field_separator": "tab",
        "columns_per_line": ITEM_MIX_SOURCE_COLUMNS,
        "row_name": "decimal EntryId (1-based source line ordinal)",
    }
    stats = {
        "base_ids_distinct": len(set(base_ids)),
        "base_names_distinct": len(set(base_names)),
        "result_ids_distinct": len(set(result_ids)),
        "result_names_distinct": len(set(result_names)),
        "flag1_histogram": [list(item) for item in histogram(flag1s)],
        "base_count_histogram": [list(item) for item in histogram(base_counts)],
        "result_count_histogram": [list(item) for item in histogram(result_counts)],
        "value7_distinct": len(set(value7s)),
        "value8_histogram": [list(item) for item in histogram(value8s)],
        "material_count_histogram": [list(item) for item in histogram(material_counts)],
        "slot_nonempty": slot_nonempty,
        "slot_distinct_ids": slot_distinct_ids,
        "slot_distinct_names": slot_distinct_names,
        "slot_distinct_qtys": slot_distinct_qtys,
        "material_ids_distinct": len(material_ids),
        "base_item_hits": list(base_hits),
        "result_item_hits": list(result_hits),
        "material_slot_hits": [list(hit) for hit in slot_hits],
        "anchor_rows": sorted(ITEM_MIX_ANCHORS),
    }
    return rows, provenance, stats


def render_item_csv(items):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(ITEM_CSV_COLUMNS)
    for item_id, name, part3d, model_index, legacy, type_code, buy, sell in items:
        # The row name is the decimal item id: the runtime looks rows up by FName("11000")...
        writer.writerow([str(item_id), str(item_id), name, str(part3d), str(model_index),
                         str(legacy), str(type_code), str(buy), str(sell)])
    return stream.getvalue()


def render_item_schema(items, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in ITEM_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "item catalog from the fixed CN2025 client (LXJ-608)",
        "asset_path": ITEM_TABLE_PATH,
        "csv": "Assets/Data/Item.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "source_columns": ITEM_SOURCE_COLUMNS,
        "columns": list(ITEM_CSV_COLUMNS),
        "rows": len(items),
        "item_id_min": min(item[0] for item in items),
        "item_id_max": max(item[0] for item in items),
        "fields": fields,
        "part_type_histogram": stats["part_type_histogram"],
        "price_rule": {
            "relation": stats["price_rule_note"],
            "holds": stats["price_rule_holds"],
            "rows": stats["price_rule_rows"],
            "buy_zero_rows": stats["buy_zero_rows"],
            "sell_zero_rows": stats["sell_zero_rows"],
        },
        "uninterpreted_columns": ITEM_UNINTERPRETED_COLUMNS,
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_monster_csv(monsters):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(MONSTER_CSV_COLUMNS)
    for monster_id, name, chx, skill1, skill2, hit, die2, die in monsters:
        # The row name is the decimal monster id: the runtime looks rows up by FName("1")...
        writer.writerow([str(monster_id), str(monster_id), name, chx, str(skill1), str(skill2),
                         hit, die2, die])
    return stream.getvalue()


def render_monster_schema(monsters, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in MONSTER_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "monster catalog from the fixed CN2025 client (LXJ-609)",
        "asset_path": MONSTER_TABLE_PATH,
        "csv": "Assets/Data/Monster.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "source_columns": MONSTER_SOURCE_COLUMNS,
        "columns": list(MONSTER_CSV_COLUMNS),
        "rows": len(monsters),
        "monster_id_min": min(item[0] for item in monsters),
        "monster_id_max": max(item[0] for item in monsters),
        "chx_distinct": stats["chx_distinct"],
        "name_distinct": stats["name_distinct"],
        "fields": fields,
        "skill_reference": {
            "skill_list_ids": MONSTER_SKILL_LIST_IDS,
            "nonzero_rows": stats["skill_nonzero"],
            "none_rows": stats["skill_none_rows"],
            "note": "col44 Skill1 / col45 Skill2: every non-zero value is a SkillList.bin id; both 0 on the same rows",
        },
        "hit_none_rows": stats["hit_none_rows"],
        "beff_rows": stats["beff_rows"],
        "candidate_columns": {key: note for key, note in MONSTER_CANDIDATE_NOTES},
        "column_ledger": stats["column_ledger"],
        "uninterpreted_columns": MONSTER_UNINTERPRETED_COLUMNS,
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_monster_in_map_csv(maps):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(IN_MAP_CSV_COLUMNS)
    for map_id, map_name, range_min, range_max in maps:
        # The row name is the decimal map id: the runtime looks rows up by FName("18")...
        writer.writerow([str(map_id), str(map_id), map_name, str(range_min), str(range_max)])
    return stream.getvalue()


def render_monster_in_map_schema(maps, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in IN_MAP_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "per-map monster info from the fixed CN2025 client (LXJ-610)",
        "asset_path": IN_MAP_TABLE_PATH,
        "csv": "Assets/Data/MonsterInMap.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "source_fields": IN_MAP_SOURCE_FIELDS,
        "columns": list(IN_MAP_CSV_COLUMNS),
        "rows": len(maps),
        "map_id_min": min(row[0] for row in maps),
        "map_id_max": max(row[0] for row in maps),
        "map_resources_found": stats["resources_found"],
        "range_min": stats["range_min"],
        "range_max": stats["range_max"],
        "fields": fields,
        "row_values": [
            {"MapId": row[0], "MapName": row[1], "RangeMin": row[2], "RangeMax": row[3]}
            for row in maps
        ],
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_skill_csv(skills):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(SKILL_CSV_COLUMNS)
    for skill_id, name, effect1, effect2, effect3 in skills:
        # The row name is the decimal skill id: the runtime looks rows up by FName("1")...
        writer.writerow([str(skill_id), str(skill_id), name, effect1, effect2, effect3])
    return stream.getvalue()


def render_skill_schema(skills, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in SKILL_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "skill catalog from the fixed CN2025 client (LXJ-611)",
        "asset_path": SKILL_TABLE_PATH,
        "csv": "Assets/Data/Skill.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "source_columns": SKILL_SOURCE_COLUMNS,
        "columns": list(SKILL_CSV_COLUMNS),
        "rows": len(skills),
        "skill_id_min": min(item[0] for item in skills),
        "skill_id_max": max(item[0] for item in skills),
        "name_distinct": len(set(item[1] for item in skills)),
        "question_name_rows": stats["question_name_rows"],
        "mod_name_rows": SKILL_MOD_NAME_ROWS,
        "fields": fields,
        "effect_rows": stats["effect_rows"],
        "effect_distinct": stats["effect_distinct"],
        "beff_on_disk": SKILL_BEFF_ON_DISK,
        "candidate_columns": {key: note for key, note in SKILL_CANDIDATE_NOTES},
        "column_ledger": stats["column_ledger"],
        "uninterpreted_columns": [c for c in range(SKILL_SOURCE_COLUMNS)
                                   if c not in SKILL_INTERPRETED_COLUMNS
                                   and c not in SKILL_CANDIDATE_TAGS],
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_preload_csv(preloads):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(PRELOAD_CSV_COLUMNS)
    for map_id, count, values in preloads:
        # The row name is the decimal map id: the runtime looks rows up by FName("17")...
        writer.writerow([str(map_id), str(map_id), str(count),
                         " ".join(str(value) for value in values)])
    return stream.getvalue()


def render_preload_schema(preloads, provenance, csv_text, stats):
    fields = {}
    for field, source, evidence, note in PRELOAD_FIELDS:
        fields[field] = {"source": source, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "per-map preload monster lists from the fixed CN2025 client (LXJ-612)",
        "asset_path": PRELOAD_TABLE_PATH,
        "csv": "Assets/Data/PreLoad.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "columns": list(PRELOAD_CSV_COLUMNS),
        "rows": len(preloads),
        "map_id_min": min(item[0] for item in preloads),
        "map_id_max": max(item[0] for item in preloads),
        "monster_value_total": stats["value_total"],
        "monster_value_distinct": stats["value_distinct"],
        "monster_id_min": stats["value_min"],
        "monster_id_max": stats["value_max"],
        "source_lines": stats["source_lines"],
        "fields": fields,
        "map_monster_rows": [{"map_id": map_id, "monster_count": count,
                              "monster_ids": values}
                             for map_id, count, values in preloads],
        "effects": {
            "evidence": "named",
            "in_table": False,
            "note": ("recorded only, no table column: the client reads #MAPEFFECT through "
                     "GetPreEffectInfo(MapNum) and #EFFECT through GetPreLoadEfflist "
                     "(CMHMap::LoadPreData, _Client_LUNA_MHMap.cpp:200-277); the .chx files were "
                     "not found in client/Resource/EffectScript (that directory holds .beff)"),
            "map_effects": stats["map_effects"],
            "global_effects": stats["global_effects"],
        },
        "not_consumed": ("Kind[ePreLoad_Item] / GetPreLoadItemlist have no matching line in this "
                         "file; the table is the preload monster kind list only, NOT a spawn table"),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_job_skill_list_csv(groups):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(JOB_SKILL_CSV_COLUMNS)
    for keyword, count, values in groups:
        # Row name = keyword without the leading '#': HWAKUNG / GEUKMA.
        writer.writerow([keyword[1:], keyword, str(count),
                         " ".join(str(value) for value in values)])
    return stream.getvalue()


def render_job_skill_list_schema(groups, provenance, csv_text, stats):
    fields = {}
    for field, source, evidence, note in JOB_SKILL_FIELDS:
        fields[field] = {"source": source, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "job skill keyword groups from the fixed CN2025 client (LXJ-613)",
        "asset_path": JOB_SKILL_TABLE_PATH,
        "csv": "Assets/Data/JobSkillList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "columns": list(JOB_SKILL_CSV_COLUMNS),
        "rows": len(groups),
        "keywords": [keyword for keyword, _, _ in groups],
        "skill_id_total": stats["value_total"],
        "skill_id_distinct": stats["value_distinct"],
        "skill_id_min": stats["value_min"],
        "skill_id_max": stats["value_max"],
        "fields": fields,
        "keyword_rows": [{"name": keyword[1:], "keyword": keyword, "skill_count": count,
                          "skill_ids": values}
                         for keyword, count, values in groups],
        "not_interpreted": ("the keyword meaning (school / branch / skill group?) is NOT proven; "
                            "the catalog is read-only reference data and is not consumed by "
                            "gameplay in this slice"),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_titan_rule_csv(rules):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(TITAN_RULE_CSV_COLUMNS)
    for rule_name, value in rules:
        # Row name = rule name without the leading '#': TITAN_MAINTAIN_TIME ...
        writer.writerow([rule_name[1:], rule_name, str(value)])
    return stream.getvalue()


def render_titan_rule_schema(rules, provenance, csv_text, stats):
    fields = {}
    for field, source, evidence, note in TITAN_RULE_FIELDS:
        fields[field] = {"source": source, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "titan rule key/value pairs from the fixed CN2025 client (LXJ-614)",
        "asset_path": TITAN_RULE_TABLE_PATH,
        "csv": "Assets/Data/TitanRule.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "columns": list(TITAN_RULE_CSV_COLUMNS),
        "rows": len(rules),
        "rule_names": [name for name, _ in rules],
        "value_total": stats["value_total"],
        "value_distinct": stats["value_distinct"],
        "value_min": stats["value_min"],
        "value_max": stats["value_max"],
        "fields": fields,
        "rule_rows": [{"name": name[1:], "rule_name": name, "value": value}
                      for name, value in rules],
        "not_interpreted": ("the meaning and unit of each rule (milliseconds? percent? "
                            "chance?) are NOT proven; the key names are only literal "
                            "self-descriptions, no decompiled consumer reads this file, and "
                            "the values are not consumed by gameplay in this slice"),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_item_rare_option_info_csv(rows):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(ITEM_RARE_CSV_COLUMNS)
    for kind, section, values in rows:
        # Row name = kind without the leading '#': GUM, GWUN ... BELT (14 rows).
        writer.writerow([kind[1:], kind, section] + [str(value) for value in values])
    return stream.getvalue()


def render_item_rare_option_info_schema(rows, provenance, csv_text, stats):
    fields = {}
    for field, source, evidence, note in ITEM_RARE_FIELDS:
        fields[field] = {"source": source, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "item rare option min/max matrix from the fixed CN2025 client (LXJ-615)",
        "asset_path": ITEM_RARE_TABLE_PATH,
        "csv": "Assets/Data/ItemRareOptionInfo.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "columns": list(ITEM_RARE_CSV_COLUMNS),
        "rows": len(rows),
        "header_tokens": list(ITEM_RARE_HEADER_TOKENS),
        "stat_names": list(ITEM_RARE_STAT_TOKENS),
        "sections": list(ITEM_RARE_SECTIONS),
        "kind_names": [kind for kind, _, _ in rows],
        "value_total": stats["value_total"],
        "value_distinct": stats["value_distinct"],
        "value_min": stats["value_min"],
        "value_max": stats["value_max"],
        "fields": fields,
        "kind_rows": [{"name": kind[1:], "kind": kind, "section": section,
                       "values": list(values)}
                      for kind, section, values in rows],
        "not_interpreted": ("the meaning of each stat code (GENGOL/MINCHUB/CHERYUK/SIMMEK/LIFE/"
                            "NAERYUK/SHIELD/PHYATT/PHYDEF/FIRE_AT..TREE_AT/FIRE_DF..TREE_DF) and its "
                            "unit (flat? percent?) are NOT proven; the '@' group names are literal "
                            "group tokens; no decompiled consumer reads this file and the value "
                            "matrix is not consumed by gameplay in this slice"),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_skill_tree_csv(pairs):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(SKILL_TREE_CSV_COLUMNS)
    for name, skill_id, true_skill_id in pairs:
        # Row name = the decimal base skill id: the reader looks rows up by FName("100")...
        writer.writerow([str(skill_id), name, str(skill_id), str(true_skill_id)])
    return stream.getvalue()


def render_skill_tree_schema(pairs, provenance, csv_text, stats):
    fields = {}
    for field, source, evidence, note in SKILL_TREE_FIELDS:
        fields[field] = {"source": source, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "skill tree base/true skill pairs from the fixed CN2025 client (LXJ-616)",
        "asset_path": SKILL_TREE_TABLE_PATH,
        "csv": "Assets/Data/SkillTree.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "columns": list(SKILL_TREE_CSV_COLUMNS),
        "rows": len(pairs),
        "tree_name_encoding": SKILL_TREE_ENCODING,
        "tree_names": [name for name, _, _ in pairs],
        "skill_id_min": min(row[1] for row in pairs),
        "skill_id_max": max(row[1] for row in pairs),
        "true_skill_id_min": min(row[2] for row in pairs),
        "true_skill_id_max": max(row[2] for row in pairs),
        "pair_rule": ("SkillList DisplayName(TrueSkillId) == U+771F + DisplayName(SkillId) "
                      "for every row"),
        "pair_rule_rows": stats["pair_rule_rows"],
        "resolved_total": stats["resolved_total"],
        "trailing_zero_fields": "line fields 3..5 are '0' on all 30 lines (not carried in the CSV)",
        "fields": fields,
        "pair_rows": [{"name": str(skill_id), "tree_name": name, "skill_id": skill_id,
                       "true_skill_id": true_skill_id}
                      for name, skill_id, true_skill_id in pairs],
        "not_interpreted": ("the meaning of the korean tree name is NOT proven; the file has no "
                            "header and no decompiled consumer reads skillTree.bin (lunaref only "
                            "carries the SkillTree window/menu classes); the pairs are read-only "
                            "reference data and are not consumed by gameplay in this slice"),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_deal_cash_item_csv(rows):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(DEAL_CASH_CSV_COLUMNS)
    for row in rows:
        (cash_id, tab_index, tab_name, pos, item_idx, count, name1, name2, cash_price,
         coupon_price, original_price, buy_right, limit_kind, limit_count) = row
        # Row name = the decimal CashID: the reader looks rows up by FName("160966001")...
        writer.writerow([str(cash_id), str(cash_id), str(tab_index), tab_name, str(pos),
                         str(item_idx), str(count), name1, name2, str(cash_price),
                         str(coupon_price), str(original_price), str(buy_right),
                         str(limit_kind), str(limit_count)])
    return stream.getvalue()


def render_deal_cash_item_schema(rows, provenance, csv_text, stats):
    fields = {}
    for field, source, evidence, note in DEAL_CASH_FIELDS:
        fields[field] = {"source": source, "evidence": evidence, "note": note}
    tabs = []
    for index in range(DEAL_CASH_TABS):
        tab_rows = [row for row in rows if row[1] == index]
        positions = [row[3] for row in tab_rows]
        tab_counts = [row[4] for row in tab_rows]
        tabs.append({"tab_index": index, "tab_name": DEAL_CASH_TAB_NAMES[index],
                     "rows": len(tab_rows), "pos_min": min(positions),
                     "pos_max": max(positions),
                     "pos_unique": len(set(positions)) == len(positions),
                     "cash_id_min": min(row[0] for row in tab_rows),
                     "cash_id_max": max(row[0] for row in tab_rows)})
    schema = {
        "schema_version": 1,
        "scope": "cash shop item list from the fixed CN2025 client (LXJ-617)",
        "asset_path": DEAL_CASH_TABLE_PATH,
        "csv": "Assets/Data/DealCashItem.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "columns": list(DEAL_CASH_CSV_COLUMNS),
        "rows": len(rows),
        "encoding": DEAL_CASH_ENCODING,
        "source_header": list(DEAL_CASH_HEADER_TOKENS),
        "tabs": tabs,
        "cash_id_min": min(row[0] for row in rows),
        "cash_id_max": max(row[0] for row in rows),
        "pos_declared_max": DEAL_CASH_POS_DECLARED_MAX,
        "pos_max": max(row[3] for row in rows),
        "count_histogram": {str(key): value
                            for key, value in sorted(DEAL_CASH_COUNT_HISTOGRAM.items())},
        "price_relation": {
            "cash_price_positive_rows": stats["cash_price_rows"],
            "coupon_price_positive_rows": stats["coupon_price_rows"],
            "one_positive_per_row": True,
            "leading_digit_rule": ("CashID starts with 1 when CashPrice>0 and with 2 when "
                                   "CouponPrice>0 (368/368)"),
            "original_price_all_zero": True,
            "buy_right_all_zero": True,
        },
        "limit_relation": {
            "limit_kind_values": list(DEAL_CASH_LIMIT_KINDS),
            "zero_pairs": stats["limit_zero_pairs"],
            "nonzero_pairs": stats["limit_nonzero_pairs"],
            "limit_kind_zero_iff_limit_count_zero": True,
        },
        "name_relation": {
            "name1_equal_item_rows": stats["name1_equal_item_rows"],
            "name1_name2_equal_item_rows": stats["name1_name2_equal_item_rows"],
            "name1_optional_name2_equal_item_rows":
                stats["name1_optional_name2_equal_item_rows"],
            "name1_prefix_rows": stats["name1_prefix_rows"],
            "name1_optional_name2_startswith_rows":
                stats["name1_optional_name2_startswith_rows"],
            "name2_none_rows": stats["name2_none_rows"],
        },
        "item_refs_total": stats["item_refs_total"],
        "item_refs_resolved": stats["item_refs_resolved"],
        "item_distinct": stats["item_distinct"],
        "fields": fields,
        "not_interpreted": ("no decompiled consumer reads DealCashItem_N.bin (lunaref and the "
                            "client binary scan have no hit); the runtime meaning of Pos, "
                            "BuyRight, LimitKind/LimitCount, the *...* tab wrappers, the "
                            "'|' tab separator and the NameLine1/NameLine2 layout is NOT "
                            "proven; the rows are read-only reference data and are not consumed "
                            "by gameplay in this slice"),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_level_exp_csv(rows):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(LEVEL_EXP_COLUMNS)
    for level, exp in rows:
        # The row name is the level number: the runtime looks the row up by FName("1")..FName("60").
        writer.writerow([str(level), str(level), str(exp)])
    return stream.getvalue()


def render_titan_upgrade_info_csv(titan_upgrades):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(TITAN_UPGRADE_CSV_COLUMNS)
    for row in titan_upgrades:
        # Row name is the decimal UpgradeId: LXJTitanUpgrades::FindByUpgradeId uses FName("55916").
        writer.writerow([str(row[0])] + [str(value) for value in row])
    return stream.getvalue()


def render_titan_upgrade_info_schema(titan_upgrades, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in TITAN_UPGRADE_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "titan upgrade chains from the fixed CN2025 client (LXJ-618)",
        "asset_path": TITAN_UPGRADE_TABLE_PATH,
        "csv": "Assets/Data/TitanUpgradeInfo.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(TITAN_UPGRADE_CSV_COLUMNS),
        "row_name": "decimal UpgradeId",
        "source_fields": TITAN_UPGRADE_SOURCE_FIELDS,
        "source_lines": TITAN_UPGRADE_ROWS,
        "rows": len(titan_upgrades),
        "upgrade_id_min": min(row[0] for row in titan_upgrades),
        "upgrade_id_max": max(row[0] for row in titan_upgrades),
        "nonterminal_rows": sum(1 for row in titan_upgrades if row[1] != 0),
        "terminal_rows": sum(1 for row in titan_upgrades if row[1] == 0),
        "chains": stats["chains"],
        "chain_length_histogram": stats["chain_length_histogram"],
        "cost_histogram": stats["cost_histogram"],
        "qty_histogram": stats["qty_histogram"],
        "material_refs_total": stats["material_refs_total"],
        "material_refs_resolved": stats["material_refs_resolved"],
        "material_sets": stats["material_sets"],
        "upgrade_id_item_rows": stats["upgrade_id_item_rows"],
        "next_item_id_item_rows": stats["next_item_id_item_rows"],
        "upgrade_roots_equal_titan_parts_kind_column_2": True,
        "fields": fields,
        "not_interpreted": list(TITAN_UPGRADE_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_titan_parts_kind_csv(titan_parts_kinds):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(TITAN_PARTS_KIND_CSV_COLUMNS)
    for row in titan_parts_kinds:
        # Row name is the decimal ItemId: LXJTitanPartsKind::FindByItemId uses FName("60001").
        writer.writerow([str(row[0])] + [str(value) for value in row])
    return stream.getvalue()


def render_titan_parts_kind_schema(titan_parts_kinds, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in TITAN_PARTS_KIND_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "titan part kind rows from the fixed CN2025 client (LXJ-619)",
        "asset_path": TITAN_PARTS_KIND_TABLE_PATH,
        "csv": "Assets/Data/TitanPartsKind.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(TITAN_PARTS_KIND_CSV_COLUMNS),
        "row_name": "decimal ItemId",
        "source_fields": TITAN_PARTS_KIND_SOURCE_FIELDS,
        "source_lines": TITAN_PARTS_KIND_ROWS,
        "rows": len(titan_parts_kinds),
        "item_id_min": min(row[0] for row in titan_parts_kinds),
        "item_id_max": max(row[0] for row in titan_parts_kinds),
        "kind_values": list(TITAN_PARTS_KIND_KINDS),
        "kind_histogram": stats["kind_histogram"],
        "groups": len(stats["groups"]),
        "group_size_histogram": stats["group_size_histogram"],
        "eight_row_roots": stats["eight_row_roots"],
        "upgrade_root_ids": sorted(set(row[2] for row in titan_parts_kinds)),
        "upgrade_roots_equal_titan_upgrade_info_roots": True,
        "item_hits": stats["item_hits"],
        "root_item_ids": stats["root_item_ids"],
        "root_item_rows": stats["root_item_rows"],
        "group_details": stats["groups"],
        "fields": fields,
        "not_interpreted": list(TITAN_PARTS_KIND_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_skill_option_list_csv(skill_option_lists):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(SKILL_OPTION_CSV_COLUMNS)
    for row in skill_option_lists:
        # Row name is the decimal OptionId: LXJSkillOptions::FindByOptionId uses FName("1").
        writer.writerow([str(row[0])] + [str(value) for value in row])
    return stream.getvalue()


def render_skill_option_list_schema(skill_option_lists, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in SKILL_OPTION_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    option_ids = [row[0] for row in skill_option_lists]
    schema = {
        "schema_version": 1,
        "scope": "skill option list rows from the fixed CN2025 client (LXJ-620)",
        "asset_path": SKILL_OPTION_TABLE_PATH,
        "csv": "Assets/Data/SkillOptionList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(SKILL_OPTION_CSV_COLUMNS),
        "row_name": "decimal OptionId",
        "source_fields": SKILL_OPTION_SOURCE_FIELDS,
        "source_lines": SKILL_OPTION_ROWS,
        "rows": len(skill_option_lists),
        "option_id_min": min(option_ids),
        "option_id_max": max(option_ids),
        "option_skill_id_min": min(row[4] for row in skill_option_lists),
        "option_skill_id_max": max(row[4] for row in skill_option_lists),
        "tier_histogram": stats["tier_histogram"],
        "group_histogram": stats["group_histogram"],
        "level_histogram": stats["level_histogram"],
        "tier_groups": dict((str(tier), list(ids))
                            for tier, ids in sorted(SKILL_OPTION_TIER_GROUPS.items())),
        "groups": len(stats["groups"]),
        "pair_count_histogram": stats["pair_count_histogram"],
        "full_pair_option_ids": stats["full_pair_option_ids"],
        "attr_codes": list(SKILL_OPTION_ATTR_CODES),
        "attr_histogram": stats["attr_histogram"],
        "group_details": stats["groups"],
        "option_skill_id_hits": stats["option_skill_id_hits"],
        "skill_list_reference_column": SKILL_OPTION_SKILL_LIST_COLUMN,
        "skill_list_reference_rows": stats["skill_list_reference_rows"],
        "fields": fields,
        "not_interpreted": list(SKILL_OPTION_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_item_break_csv(item_breaks):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(ITEM_BREAK_CSV_COLUMNS)
    for row in item_breaks:
        # Row name is the decimal ItemId: LXJItemBreaks::FindByItemId uses FName("50101").
        writer.writerow([str(row[0])] + [str(value) for value in row])
    return stream.getvalue()


def render_item_break_schema(item_breaks, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in ITEM_BREAK_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    item_ids = [row[0] for row in item_breaks]
    target_ids = [row[3] for row in item_breaks]
    schema = {
        "schema_version": 1,
        "scope": "item break rows from the fixed CN2025 client (LXJ-621)",
        "asset_path": ITEM_BREAK_TABLE_PATH,
        "csv": "Assets/Data/ItemBreak.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(ITEM_BREAK_CSV_COLUMNS),
        "row_name": "decimal ItemId",
        "source_fields": ITEM_BREAK_SOURCE_FIELDS,
        "source_lines": ITEM_BREAK_ROWS,
        "rows": len(item_breaks),
        "item_id_min": min(item_ids),
        "item_id_max": max(item_ids),
        "kind_histogram": stats["kind_histogram"],
        "amount_min": min(row[2] for row in item_breaks),
        "amount_max": max(row[2] for row in item_breaks),
        "amount_histogram": stats["amount_histogram"],
        "target_item_id_min": min(target_ids),
        "target_item_id_max": max(target_ids),
        "target_item_id_histogram": stats["target_item_id_histogram"],
        "target_item_ids_that_are_row_ids": stats["target_ids_that_are_row_ids"],
        "target_item_ids_not_row_ids": stats["target_ids_not_row_ids"],
        "rows_with_target_amount_equal_amount": len(item_breaks),
        "cross_reference": stats["cross_reference"],
        "fields": fields,
        "not_interpreted": list(ITEM_BREAK_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_item_reinforce_list_csv(item_reinforce_lists):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(ITEM_REINFORCE_LIST_CSV_COLUMNS)
    for item_id, code, value1, value2 in item_reinforce_lists:
        # Row name is the decimal ItemId: LXJItemReinforces::FindByItemId uses FName("50000").
        writer.writerow([str(item_id), str(item_id), str(code), value1, value2])
    return stream.getvalue()


def render_item_reinforce_list_schema(item_reinforce_lists, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in ITEM_REINFORCE_LIST_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    item_ids = [row[0] for row in item_reinforce_lists]
    schema = {
        "schema_version": 1,
        "scope": "item reinforce list rows from the fixed CN2025 client (LXJ-622)",
        "asset_path": ITEM_REINFORCE_LIST_TABLE_PATH,
        "csv": "Assets/Data/ItemReinforceList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(ITEM_REINFORCE_LIST_CSV_COLUMNS),
        "row_name": "decimal ItemId",
        "source_fields": ITEM_REINFORCE_LIST_SOURCE_FIELDS,
        "source_lines": ITEM_REINFORCE_LIST_ROWS,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False},
        "rows": len(item_reinforce_lists),
        "item_id_min": min(item_ids),
        "item_id_max": max(item_ids),
        "code_min": min(row[1] for row in item_reinforce_lists),
        "code_max": max(row[1] for row in item_reinforce_lists),
        "code_histogram": stats["code_histogram"],
        "code_sequence": stats["code_sequence"],
        "block_one_item_ids": stats["block_one_item_ids"],
        "block_two_item_ids": stats["block_two_item_ids"],
        "value1_distinct_literals": stats["value1_literals"],
        "value2_distinct_literals": stats["value2_literals"],
        "value1_trailing_space_rows": stats["trailing_space_field2"],
        "value2_trailing_space_rows": stats["trailing_space_field3"],
        "value2_rows_without_trailing_space": stats["rows_without_trailing_space_field3"],
        "pairs_where_same_code_row_plus_50_doubles_value1": stats["pairs_doubled"],
        "pairs_where_same_code_row_plus_50_does_not_double_value1": stats["pairs_not_doubled"],
        "rows_where_value2_equals_value1_div_100": stats["value2_equals_value1_div_100_rows"],
        "value2_div_100_exception_rows": stats["value2_div_100_exception_rows"],
        "note": ("ItemId/Code/Value1/Value2 are the client's literal itemReinforceList.bin 4 tab "
                 "fields (strict UTF-8, 40 rows, no header; row name = decimal ItemId); the "
                 "single trailing space of Value1 (all 40 rows) and Value2 (39 of 40 rows, not "
                 "row 50069) is source formatting and is stripped in CSV; Code is 1..20 twice "
                 "each; the runtime meaning of the fields and any formula are NOT interpreted."),
        "cross_reference": stats["cross_reference"],
        "fields": fields,
        "not_interpreted": list(ITEM_REINFORCE_LIST_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_pet_buff_list_csv(pet_buff_lists):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(PET_BUFF_LIST_CSV_COLUMNS)
    for entry_id, entry_id_copy, group_id, value1, value2, flag in pet_buff_lists:
        # Row name is the decimal EntryId: LXJPetBuffList::FindByEntryId uses FName("1").
        writer.writerow([str(entry_id), str(entry_id), str(entry_id_copy), str(group_id),
                         str(value1), str(value2), str(flag)])
    return stream.getvalue()


def render_pet_buff_list_schema(pet_buff_lists, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in PET_BUFF_LIST_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    entry_ids = [row[0] for row in pet_buff_lists]
    schema = {
        "schema_version": 1,
        "scope": "pet buff list rows from the fixed CN2025 client (LXJ-623)",
        "asset_path": PET_BUFF_LIST_TABLE_PATH,
        "csv": "Assets/Data/PetBuffList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(PET_BUFF_LIST_CSV_COLUMNS),
        "row_name": "decimal EntryId",
        "source_fields": PET_BUFF_LIST_SOURCE_FIELDS,
        "source_lines": PET_BUFF_LIST_SOURCE_LINES,
        "count_header": {"line": 1, "value": str(PET_BUFF_LIST_ROWS), "empty_fields": 5},
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": PET_BUFF_LIST_ROWS},
        "rows": len(pet_buff_lists),
        "entry_id_min": min(entry_ids),
        "entry_id_max": max(entry_ids),
        "entry_id_copy_equals_entry_id_rows": len(pet_buff_lists),
        "group_id_histogram": stats["group_id_histogram"],
        "group_id_distinct": stats["group_id_distinct"],
        "value1_histogram": stats["value1_histogram"],
        "value1_distinct": stats["value1_distinct"],
        "value2_histogram": stats["value2_histogram"],
        "value2_distinct": stats["value2_distinct"],
        "flag_zero_rows": stats["flag_zero_rows"],
        "note": ("EntryId/EntryIdCopy/GroupId/Value1/Value2/Flag are the client's literal "
                 "PetBuffList.bin 6 tab fields (strict UTF-8, line 1 is the count header 564 + "
                 "5 empty fields, 564 data rows, row name = decimal EntryId); EntryId is "
                 "1..564 unique ascending, EntryIdCopy equals EntryId on 564/564 rows, "
                 "GroupId is 1..29,32,33 (31 distinct), Value1 is 3..100 (25 distinct, 100 on "
                 "493 rows), Value2 is 2..140 (100 distinct) and Flag is 0 on 564/564 rows; "
                 "the runtime meaning of the fields is NOT interpreted."),
        "cross_reference": {
            "note": ("small-integer scan only: every GroupId and Value1 value falls inside the "
                     "SkillList SkillId domain and the MonsterList MonsterId domain (564/564 "
                     "hits each), Value2 hits 364/564 SkillId and 512/564 MonsterId and 0/564 "
                     "ItemList ItemId; coincidence only, no reference is proven"),
            "skill_source": SKILL_SOURCE,
            "monster_source": MONSTER_SOURCE,
            "item_source": ITEM_SOURCE,
            "group_id_in_skill_ids": len(pet_buff_lists),
            "value1_in_skill_ids": len(pet_buff_lists),
            "value1_in_monster_ids": len(pet_buff_lists),
            "value2_in_skill_ids": 364,
            "value2_in_monster_ids": 512,
            "value2_in_item_ids": 0,
        },
        "fields": fields,
        "not_interpreted": list(PET_BUFF_LIST_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_guild_point_plus_time_list_csv(guild_point_plus_time_lists):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(GUILD_POINT_PLUS_TIME_CSV_COLUMNS)
    for entry_id, kind, name, value1, value2, value3 in guild_point_plus_time_lists:
        # Row name is the decimal EntryId: LXJGuildPointPlusTimeList::FindByEntryId uses FName("1").
        writer.writerow([str(entry_id), str(entry_id), str(kind), name, str(value1), str(value2),
                         str(value3)])
    return stream.getvalue()


def render_guild_point_plus_time_list_schema(guild_point_plus_time_lists, provenance, csv_text,
                                             stats):
    fields = {}
    for field, column, evidence, note in GUILD_POINT_PLUS_TIME_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    entry_ids = [row[0] for row in guild_point_plus_time_lists]
    kinds = [row[1] for row in guild_point_plus_time_lists]
    schema = {
        "schema_version": 1,
        "scope": "guild point plus time list rows from the fixed CN2025 client (LXJ-624)",
        "asset_path": GUILD_POINT_PLUS_TIME_TABLE_PATH,
        "csv": "Assets/Data/GuildPointPlusTimeList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(GUILD_POINT_PLUS_TIME_CSV_COLUMNS),
        "row_name": "decimal EntryId",
        "source_fields": GUILD_POINT_PLUS_TIME_SOURCE_FIELDS,
        "source_lines": GUILD_POINT_PLUS_TIME_SOURCE_LINES,
        "count_header": {"line": 1, "value": str(GUILD_POINT_PLUS_TIME_ROWS), "empty_fields": 5,
                         "blank_line": 2},
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": GUILD_POINT_PLUS_TIME_ROWS,
                          "encoding": GUILD_POINT_PLUS_TIME_ENCODING,
                          "gbk_reencode_identical": True},
        "rows": len(guild_point_plus_time_lists),
        "entry_id_min": min(entry_ids),
        "entry_id_max": max(entry_ids),
        "kind_min": min(kinds),
        "kind_max": max(kinds),
        "value1_value": stats["value1_value"],
        "value2_values": stats["value2_values"],
        "value3_values": stats["value3_values"],
        "name_digit_matches_value3_rows": stats["name_digit_matches_value3_rows"],
        "display_name_gbk_bytes": stats["display_name_gbk_bytes"],
        "rows_detail": [
            {"row": str(entry_id), "entry_id": entry_id, "kind": kind, "display_name": name,
             "value1": value1, "value2": value2, "value3": value3}
            for entry_id, kind, name, value1, value2, value3 in guild_point_plus_time_lists
        ],
        "note": ("EntryId/Kind/DisplayName/Value1/Value2/Value3 are the client's literal "
                 "GuildPointPlustimeList.bin 6 tab fields (strict GBK, 174 B -> 151 B, 6 lines: "
                 "line 1 is the count header 4 + 5 empty fields, line 2 is six empty fields, "
                 "lines 3..6 are 4 data rows, CRLF, no trailing newline; row name = decimal "
                 "EntryId); EntryId is 1..4, Kind is 0..3, Value1 is 60 on all rows, Value2 is "
                 "7000/8500/9500, Value3 is 20/20/20/10 and equals the decimal digits inside "
                 "DisplayName on 4/4 rows; the runtime meaning of the columns is NOT interpreted."),
        "cross_reference": {
            "note": ("text scan of the client tree (5031 files, 2523792160 B) and lunaref_utf8 "
                     "(116 files) for GuildPointPlustimeList/GuildPointPlus/PlustimeList/"
                     "GuildPoint returned 0 hits; no consumer reference is known"),
            "client_files_scanned": 5031,
            "client_bytes_scanned": 2523792160,
            "lunaref_files_scanned": 116,
            "hits": 0,
        },
        "fields": fields,
        "not_interpreted": list(GUILD_POINT_PLUS_TIME_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_job_skill_csv(job_skills):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(JOBSKILL_CSV_COLUMNS)
    for row in job_skills:
        # Row name is the decimal EntryId: LXJJobSkill::FindByEntryId uses FName("1").
        writer.writerow([str(row[0])] + [str(value) for value in row])
    return stream.getvalue()


def render_job_skill_schema(job_skills, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in JOBSKILL_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    entry_ids = [row[0] for row in job_skills]
    value_cols = [[row[field] for row in job_skills] for field in range(1, JOBSKILL_SOURCE_FIELDS)]
    schema = {
        "schema_version": 1,
        "scope": "job skill rows from the fixed CN2025 client (LXJ-625)",
        "asset_path": JOBSKILL_TABLE_PATH,
        "csv": "Assets/Data/JobSkill.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(JOBSKILL_CSV_COLUMNS),
        "row_name": "decimal EntryId",
        "source_fields": JOBSKILL_SOURCE_FIELDS,
        "source_lines": JOBSKILL_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": True,
                          "data_lines": JOBSKILL_ROWS, "encoding": JOBSKILL_ENCODING,
                          "utf8_reencode_identical": True},
        "rows": len(job_skills),
        "entry_id_min": min(entry_ids),
        "entry_id_max": max(entry_ids),
        "value_min": stats["value_min"],
        "value_max": stats["value_max"],
        "all_zero_fields": stats["all_zero_fields"],
        "field_ranges": {"Value%d" % field: [min(col), max(col)]
                         for field, col in zip(range(1, JOBSKILL_SOURCE_FIELDS), value_cols)},
        "rows_detail": [
            dict([("row", str(row[0])), ("entry_id", row[0])]
                 + [("value%d" % field, row[field])
                    for field in range(1, JOBSKILL_SOURCE_FIELDS)])
            for row in job_skills
        ],
        "note": ("EntryId/Value1..Value13 are the client's literal Jobskill.bin 14 tab fields "
                 "(strict UTF-8, 466 B -> 452 B, 13 lines, no header or blank line, CRLF with "
                 "trailing CRLF; row name = decimal EntryId); EntryId is 1..13 consecutive "
                 "ascending, all 13 value columns are nondecreasing integers 0..100 and line "
                 "fields 2,4,6,7,9,10,12 are 0 on every row; the runtime meaning of the columns "
                 "is NOT interpreted."),
        "cross_reference": {
            "note": ("text scan of the client tree and lunaref_utf8 for Jobskill/JobSkillList/"
                     "jobskill returned 0 hits; JobSkill returned 1 hit, only the UI dialog "
                     "names cJobSkillDlg/$JOBSKILLDLG/WT_JOBSKILL_DLG in "
                     "_Client_LUNA_interface_cScriptManager.cpp.txt; no consumer reference is "
                     "known"),
            "hits": 0,
            "dialog_ui_hits": 1,
        },
        "fields": fields,
        "not_interpreted": list(JOBSKILL_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_unique_item_mix_list_csv(unique_item_mixes):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(UNIQUE_ITEM_MIX_CSV_COLUMNS)
    for row in unique_item_mixes:
        # Row name is the decimal ResultItemId:
        # LXJUniqueItemMixes::FindByResultItemId uses FName("37500").
        writer.writerow([str(row[0])] + [str(value) for value in row])
    return stream.getvalue()


def render_unique_item_mix_list_schema(unique_item_mixes, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in UNIQUE_ITEM_MIX_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    result_ids = [row[0] for row in unique_item_mixes]
    base_ids = sorted(set(row[2] for row in unique_item_mixes))
    id_fields = (("ResultItemId", 0), ("BaseItemId", 2), ("Item1Id", 4), ("Item2Id", 6),
                 ("Item3Id", 8), ("Item4Id", 10), ("Item5Id", 12))
    count_fields = (("Item1Count", 5), ("Item2Count", 7), ("Item3Count", 9),
                    ("Item4Count", 11), ("Item5Count", 13))
    histograms = {}
    for name, field in count_fields:
        counts = {}
        for row in unique_item_mixes:
            counts[row[field]] = counts.get(row[field], 0) + 1
        histograms[name] = dict((str(key), counts[key]) for key in sorted(counts))
    schema = {
        "schema_version": 1,
        "scope": "unique item mix list rows from the fixed CN2025 client (LXJ-626)",
        "asset_path": UNIQUE_ITEM_MIX_TABLE_PATH,
        "csv": "Assets/Data/UniqueItemMixList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(UNIQUE_ITEM_MIX_CSV_COLUMNS),
        "row_name": "decimal ResultItemId",
        "source_fields": UNIQUE_ITEM_MIX_SOURCE_FIELDS,
        "source_lines": UNIQUE_ITEM_MIX_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": UNIQUE_ITEM_MIX_ROWS,
                          "encoding": UNIQUE_ITEM_MIX_ENCODING,
                          "utf8_reencode_identical": True},
        "rows": len(unique_item_mixes),
        "result_item_id_min": min(result_ids),
        "result_item_id_max": max(result_ids),
        "base_item_ids": base_ids,
        "base_rows_each": UNIQUE_ITEM_MIX_ROWS_PER_BASE,
        "count_sum": UNIQUE_ITEM_MIX_COUNT_SUM,
        "item_id_distinct": dict((name, len(set(row[field] for row in unique_item_mixes)))
                                 for name, field in id_fields),
        "item1_equals_result_plus_one": True,
        "count_histograms": histograms,
        "item_list_hits": stats["item_list_hits"],
        "option_list_hits": stats["option_list_hits"],
        "rows_detail": [
            dict([("row", str(row[0])), ("result_item_id", row[0]), ("result_count", row[1]),
                  ("base_item_id", row[2]), ("base_count", row[3])]
                 + [("item%d_id" % slot, row[4 + slot * 2]) for slot in range(5)]
                 + [("item%d_count" % slot, row[5 + slot * 2]) for slot in range(5)])
            for row in unique_item_mixes
        ],
        "note": ("ResultItemId/ResultCount/BaseItemId/BaseCount/Item1Id..Item5Count are the "
                 "client's literal UniqueItemMixList.bin 14 tab fields (strict UTF-8, 7698 B -> "
                 "7684 B, 126 lines x 14 fields, LF with no trailing newline, no header or blank "
                 "line; row name = decimal ResultItemId); ResultItemId is 37500..65095 with 126 "
                 "distinct ascending values, ResultCount and BaseCount are 1 on every row, "
                 "BaseItemId has 18 values on 7 rows each, Item1Id equals ResultItemId + 1 on "
                 "all 126 rows, and the seven odd fields sum to 102 on every row; the column "
                 "names are descriptive labels only and the runtime meaning is NOT interpreted."),
        "cross_reference": {
            "note": ("every even item id (126/126 of ResultItemId, BaseItemId and Item1Id.."
                     "Item5Id) resolves in UniqueItemOptionList.bin (411 ids 37500..65168, base "
                     "20040308, decoded); in ItemList.bin 31/28/31/30/35/35/35 per column of 126 "
                     "rows resolve; text scan of the client tree and lunaref_utf8 for "
                     "UniqueItemMixList/UniqueItemMix/UniqueItemOptionList/UniqueItemOption/"
                     "uniqueitemmix returned 0 hits"),
            "option_ids": UNIQUE_ITEM_MIX_OPTION_IDS,
            "option_id_min": UNIQUE_ITEM_MIX_OPTION_ID_MIN,
            "option_id_max": UNIQUE_ITEM_MIX_OPTION_ID_MAX,
            "option_hits": 126,
            "hits": 0,
            "client_files_scanned": 5110,
            "client_bytes_scanned": 637058755,
            "lunaref_files_scanned": 116,
        },
        "fields": fields,
        "not_interpreted": list(UNIQUE_ITEM_MIX_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_unique_item_option_list_csv(unique_item_options):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(UNIQUE_ITEM_OPTION_CSV_COLUMNS)
    for row in unique_item_options:
        # Row name is the decimal OptionId:
        # LXJUniqueItemOptions::FindByOptionId uses FName("37500").
        writer.writerow([str(row[0])] + [str(value) for value in row])
    return stream.getvalue()


def render_unique_item_option_list_schema(unique_item_options, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in UNIQUE_ITEM_OPTION_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    option_ids = [row[0] for row in unique_item_options]
    model_files = [row[1] for row in unique_item_options]
    world_files = [row[2] for row in unique_item_options]
    suffix_histogram = {"nofile": model_files.count("nofile")}
    for name in model_files:
        if name == "nofile":
            continue
        extension = os.path.splitext(name)[1]
        suffix_histogram[extension] = suffix_histogram.get(extension, 0) + 1
    flag_combinations = {}
    for row in unique_item_options:
        key = "%d,%d" % (row[3], row[4])
        flag_combinations[key] = flag_combinations.get(key, 0) + 1
    mix_bases = sorted(set(row[5] for row in unique_item_options if row[5] != 0))
    value_names = ["Value%d" % number for number in range(1, 15)]
    value_ranges = {}
    value_zero_rows = {}
    value_distinct = {}
    for offset, name in enumerate(value_names):
        column = 6 + offset
        values = [row[column] for row in unique_item_options]
        value_ranges[name] = [min(values), max(values)]
        value_zero_rows[name] = values.count(0)
        value_distinct[name] = len(set(values))
    row_nonzero = {}
    for row in unique_item_options:
        count = sum(1 for column in range(6, 20) if row[column] != 0)
        row_nonzero[str(count)] = row_nonzero.get(str(count), 0) + 1
    schema = {
        "schema_version": 1,
        "scope": "unique item option list rows from the fixed CN2025 client (LXJ-627)",
        "asset_path": UNIQUE_ITEM_OPTION_TABLE_PATH,
        "csv": "Assets/Data/UniqueItemOptionList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(UNIQUE_ITEM_OPTION_CSV_COLUMNS),
        "row_name": "decimal OptionId",
        "source_fields": UNIQUE_ITEM_OPTION_SOURCE_FIELDS,
        "source_lines": UNIQUE_ITEM_OPTION_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": UNIQUE_ITEM_OPTION_ROWS,
                          "encoding": UNIQUE_ITEM_OPTION_ENCODING,
                          "utf8_reencode_identical": True},
        "rows": len(unique_item_options),
        "option_id_min": min(option_ids),
        "option_id_max": max(option_ids),
        "model_file_distinct": len(set(model_files)),
        "world_model_file_distinct": len(set(world_files)),
        "model_file_suffix_histogram": suffix_histogram,
        "world_model_rewrite_rows": 369,
        "world_model_rewrite_exception": "m65166.chx -> w65166.chx",
        "flag_combinations": flag_combinations,
        "flag1_zero_rows": sum(1 for row in unique_item_options if row[3] == 0),
        "flag2_zero_rows": sum(1 for row in unique_item_options if row[4] == 0),
        "mix_base_ids": mix_bases,
        "mix_base_nonzero_rows": UNIQUE_ITEM_OPTION_MIX_BASE_NONZERO_ROWS,
        "mix_base_rows_each": UNIQUE_ITEM_OPTION_MIX_BASE_ROWS_EACH,
        "zero_columns": list(UNIQUE_ITEM_OPTION_ZERO_COLUMNS),
        "value_ranges": value_ranges,
        "value_zero_rows": value_zero_rows,
        "value_distinct": value_distinct,
        "row_nonzero_histogram": row_nonzero,
        "item_list_hits": stats["item_list_hits"],
        "item_list_hits_total": stats["item_list_hits_total"],
        "mix_cross_reference": {
            "note": ("all 378 distinct even item ids of UniqueItemMixList.bin (ResultItemId, "
                     "BaseItemId, Item1Id..Item5Id) resolve in this table's 411 OptionId "
                     "values; 378/411 OptionId values appear in the mix table"),
            "mix_even_id_hits": stats["mix_even_id_hits"],
            "mix_even_ids": stats["mix_even_ids"],
            "option_ids_in_mix": stats["option_ids_in_mix"],
        },
        "rows_detail": [
            dict([("row", str(row[0])), ("option_id", row[0]),
                  ("model_file", row[1]), ("world_model_file", row[2]),
                  ("flag1", row[3]), ("flag2", row[4]), ("mix_base_id", row[5])]
                 + [("value%d" % (column - 5), row[column]) for column in range(6, 20)])
            for row in unique_item_options
        ],
        "note": ("OptionId/ModelFile/WorldModelFile/Flag1/Flag2/MixBaseId/Value1..Value14 "
                 "are the client's literal UniqueItemOptionList.bin 20 tab fields (strict "
                 "UTF-8, 32605 B -> 32591 B, 411 lines x 20 fields, CRLF with no trailing "
                 "newline, no header or blank line; row name = decimal OptionId); OptionId is "
                 "37500..65168 with 411 distinct ascending values, ModelFile has 47 distinct "
                 "values (nofile 41 rows, .MOD 205 rows, .chx 165 rows), WorldModelFile "
                 "equals 'w_' + ModelFile[2:] on 369 of the 370 non-nofile rows (exception "
                 "m65166.chx -> w65166.chx), Flag1 is 1 on 264 rows, Flag2 is 1 on 156 rows, "
                 "MixBaseId is non-zero on 72 rows (18 values x 4 rows, the UniqueItemMixList "
                 "BaseItemId set), columns 14 and 17 are all zero, and every row has 1..5 "
                 "non-zero values among Value1..Value14; the column names are descriptive "
                 "labels only and the runtime meaning is NOT interpreted."),
        "cross_reference": {
            "note": ("130/411 OptionId values resolve in ItemList.bin (18075 ids); all 378 "
                     "distinct even item ids of UniqueItemMixList.bin resolve in this table "
                     "(411 OptionId values); the 92 ModelFile/WorldModelFile name references "
                     "resolve in the client tree 0 times (46 distinct .chx/.MOD names); text "
                     "scan of the client tree and lunaref_utf8 for UniqueItemOptionList/"
                     "UniqueItemOption/uniqueitemoption returned 0 hits"),
            "item_list_hits": stats["item_list_hits"],
            "item_list_hits_total": stats["item_list_hits_total"],
            "hits": 0,
            "client_files_scanned": 5110,
            "client_bytes_scanned": 637058755,
            "lunaref_files_scanned": 116,
        },
        "fields": fields,
        "not_interpreted": list(UNIQUE_ITEM_OPTION_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_skill_area_list_csv(skill_area_lists):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(SKILL_AREA_LIST_CSV_COLUMNS)
    for row in skill_area_lists:
        # Row name is the decimal SkillAreaId:
        # LXJSkillAreas::FindBySkillAreaId uses FName("1").
        writer.writerow([str(row[0]), str(row[0]), row[1]])
    return stream.getvalue()


def render_skill_area_list_schema(skill_area_lists, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in SKILL_AREA_LIST_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    ids = [row[0] for row in skill_area_lists]
    paths = [row[1] for row in skill_area_lists]
    schema = {
        "schema_version": 1,
        "scope": "skill area list rows from the fixed CN2025 client (LXJ-628)",
        "asset_path": SKILL_AREA_LIST_TABLE_PATH,
        "csv": "Assets/Data/SkillAreaList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(SKILL_AREA_LIST_CSV_COLUMNS),
        "row_name": "decimal SkillAreaId",
        "source_fields": SKILL_AREA_LIST_SOURCE_FIELDS,
        "source_lines": SKILL_AREA_LIST_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": SKILL_AREA_LIST_ROWS,
                          "encoding": SKILL_AREA_LIST_ENCODING,
                          "utf8_reencode_identical": True,
                          "field_separator": "single space"},
        "rows": len(skill_area_lists),
        "skill_area_id_min": min(ids),
        "skill_area_id_max": max(ids),
        "file_path_distinct": len(set(paths)),
        "file_path_prefix": "Resource/SkillArea/",
        "file_path_suffix": ".bsad",
        "files_present": stats["files_present"],
        "files_exact_case": stats["files_exact_case"],
        "file_checks": stats["file_checks"],
        "rows_detail": [
            {"row": str(row[0]), "skill_area_id": row[0], "file_path": row[1]}
            for row in skill_area_lists
        ],
        "note": ("SkillAreaId and FilePath are the client's literal SkillAreaList.bin 2 "
                 "space-separated fields (strict UTF-8, 137 B -> 123 B, 3 lines x 2 fields, "
                 "CRLF with no trailing newline, no header or blank line; row name = decimal "
                 "SkillAreaId); SkillAreaId is 1..3 with 3 distinct ascending values, FilePath "
                 "has 3 distinct literal Resource/SkillArea/*.bsad strings; the referenced "
                 "files exist under client/Resource/SkillArea in 3/3 rows under "
                 "case-insensitive lookup but only 1/3 match the source spelling byte for "
                 "byte; the column semantics and any consumer are NOT proven and the table is "
                 "not consumed by gameplay."),
        "cross_reference": {
            "note": ("text scan of the client tree and lunaref_utf8 (5141 files, 674031328 B) "
                     "for SkillAreaList/SkillAreaList.bin/.bsad returned 0 hits; the client's "
                     "client/Resource/SkillArea directory holds 11 .bsad files, of which the "
                     "3 source paths resolve to existing files under case-insensitive lookup "
                     "(sizes 279/373/610 bytes); .bsad contents are not parsed"),
            "hits": 0,
            "files_scanned": 5141,
            "bytes_scanned": 674031328,
            "skill_area_dir_bsad_files": 11,
        },
        "fields": fields,
        "not_interpreted": list(SKILL_AREA_LIST_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_guild_level_csv(guild_levels):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(GUILD_LEVEL_CSV_COLUMNS)
    for row in guild_levels:
        # Row name is the decimal EntryId (the source has no id column; 1-based line number):
        # LXJGuildLevels::FindByEntryId uses FName("1").
        writer.writerow([str(row[0]), str(row[0]), str(row[1])])
    return stream.getvalue()


def render_guild_level_schema(guild_levels, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in GUILD_LEVEL_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "guild level rows from the fixed CN2025 client (LXJ-629)",
        "asset_path": GUILD_LEVEL_TABLE_PATH,
        "csv": "Assets/Data/GuildLevel.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(GUILD_LEVEL_CSV_COLUMNS),
        "row_name": "decimal EntryId",
        "source_lines": GUILD_LEVEL_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": GUILD_LEVEL_ROWS,
                          "encoding": GUILD_LEVEL_ENCODING,
                          "utf8_reencode_identical": True,
                          "field_separator": "none (one bare decimal integer per line)"},
        "rows": len(guild_levels),
        "entry_id_min": stats["entry_id_min"],
        "entry_id_max": stats["entry_id_max"],
        "value_min": stats["value_min"],
        "value_max": stats["value_max"],
        "value_distinct": stats["value_distinct"],
        "strictly_ascending": stats["strictly_ascending"],
        "rows_detail": [
            {"row": str(row[0]), "entry_id": row[0], "value": row[1]}
            for row in guild_levels
        ],
        "note": ("EntryId and Value are the client's literal GuildLevel.bin lines (strict UTF-8, "
                 "45 B -> 31 B, 4 lines, one bare decimal integer per line, CRLF with no trailing "
                 "newline, no header or blank line; EntryId = 1-based line number because the "
                 "source has no id column, Value = the literal integer; values are 100000 / "
                 "300000 / 500000 / 1000000, 4 distinct strictly ascending; the column semantics "
                 "and any consumer are NOT proven and the table is not consumed by gameplay."),
        "cross_reference": {
            "note": ("text scan of the client tree and lunaref_utf8 (5141 files, 674031328 B) "
                     "for GuildLevel.bin returned 0 hits; the 3 hits for the bare string "
                     "GuildLevel are only the GuildLevelUp UI dialog (cScriptManager.cpp, "
                     "cWindowManager.cpp/.h: CGuildLevelUpDialog and "
                     "Data/Interface/Windows/GuildLevelUp.bin), not a consumer of "
                     "Resource/GuildLevel.bin"),
            "hits": 0,
            "files_scanned": 5141,
            "bytes_scanned": 674031328,
        },
        "fields": fields,
        "not_interpreted": list(GUILD_LEVEL_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_quest_regen_csv(quest_regens):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(QUEST_REGEN_CSV_COLUMNS)
    for row in quest_regens:
        # Row name is the decimal Regentype: LXJQuestRegens::FindByRegentype uses FName("1").
        writer.writerow([str(row[0]), str(row[0])] + [str(value) for value in row[1:]])
    return stream.getvalue()


def render_quest_regen_schema(quest_regens, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in QUEST_REGEN_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "quest regen rows from the fixed CN2025 client (LXJ-630)",
        "asset_path": QUEST_REGEN_TABLE_PATH,
        "csv": "Assets/Data/QuestRegen.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(QUEST_REGEN_CSV_COLUMNS),
        "row_name": "decimal Regentype",
        "source_lines": QUEST_REGEN_SOURCE_LINES,
        "source_blocks": QUEST_REGEN_SOURCE_BLOCKS,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": QUEST_REGEN_SOURCE_LINES,
                          "blocks": QUEST_REGEN_SOURCE_BLOCKS,
                          "lines_per_block": 8,
                          "block_header": "$REGENTYPE\\t<n>",
                          "tags": list(QUEST_REGEN_TAG_ORDER),
                          "encoding": QUEST_REGEN_ENCODING,
                          "utf8_reencode_identical": True,
                          "field_separator": ("tab (empty tab tokens stripped; directive "
                                              "lines are tab-led)")},
        "rows": len(quest_regens),
        "regentype_min": stats["regentype_min"],
        "regentype_max": stats["regentype_max"],
        "monster_id_distinct": stats["monster_distinct"],
        "monster_ref_hits": stats["monster_ref_hits"],
        "monster_ref_total": stats["monster_ref_total"],
        "radius_distinct": stats["radius_distinct"],
        "onepos_distinct": stats["onepos_distinct"],
        "constant_position": stats["constant_position"],
        "rows_detail": [
            {"row": str(row[0]), "regentype": row[0], "condition": row[1],
             "monster_arg": row[2], "monster_id": row[3], "radius": row[4],
             "onepos_x": row[5], "onepos_y": row[6], "pos_type": row[7],
             "pos_x": row[8], "pos_y": row[9], "pos_tail": row[10]}
            for row in quest_regens
        ],
        "note": ("QuestRegen.bin is 16 $REGENTYPE blocks (128 lines = 16 x 8; strict UTF-8, "
                 "2075 B -> 2061 B, CRLF x 127 with no trailing newline); each block is "
                 "$REGENTYPE\\t<n>, {, five tab-led directive lines (#CONDITION, #MONSTER, "
                 "#RADIUS, #ONEPOS, #POSITION) and }; empty tab tokens are measured inside "
                 "the source lines and stripped before reading the values. Regentype is 1..16 "
                 "and is the row name; Condition/MonsterArg/PosType/PosTail are constant "
                 "(1/1/0/10), Radius is 10 on blocks 1-8 and 5 on blocks 9-16, PosX/PosY are "
                 "constant 12499.63/5933.75, and MonsterId has 8 distinct ids that all exist "
                 "in MonsterList; the directive semantics and any consumer are NOT proven and "
                 "the table is not consumed by gameplay."),
        "cross_reference": {
            "note": ("MonsterId values 163,162,164,165,179,180,179,180,399,399,399,400,400,"
                     "400,400,400: 16/16 exist in MonsterList (Assets/Data/Monster.csv, 659 "
                     "rows), 8 distinct ids; text scan of the client tree and lunaref_utf8 "
                     "(5141 files, 674031328 B) for QuestRegen/QuestRegen.bin/REGENTYPE/"
                     "ONEPOS returned 0 hits"),
            "monster_ref_total": stats["monster_ref_total"],
            "monster_ref_hits": stats["monster_ref_hits"],
            "monster_id_distinct": stats["monster_distinct"],
            "hits": 0,
            "files_scanned": 5141,
            "bytes_scanned": 674031328,
        },
        "fields": fields,
        "not_interpreted": list(QUEST_REGEN_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_ins_dg_rank_csv(ins_dg_ranks):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(INS_DG_RANK_CSV_COLUMNS)
    for row in ins_dg_ranks:
        # Column 0 is the row name (decimal EntryId): LXJInsDGRankStandards::FindByEntryId
        # uses FName("1").  Column 1 is the EntryId field itself, then Value1..Value8.
        writer.writerow([str(row[0]), str(row[0])] + [str(value) for value in row[1:]])
    return stream.getvalue()


def render_ins_dg_rank_schema(ins_dg_ranks, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in INS_DG_RANK_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": ("instant dungeon rank standard rows from the fixed CN2025 client "
                  "(LXJ-631)"),
        "asset_path": INS_DG_RANK_TABLE_PATH,
        "csv": "Assets/Data/InsDGRankStandard.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(INS_DG_RANK_CSV_COLUMNS),
        "row_name": "decimal EntryId",
        "source_lines": INS_DG_RANK_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": INS_DG_RANK_ROWS,
                          "fields_per_line": INS_DG_RANK_SOURCE_FIELDS,
                          "encoding": INS_DG_RANK_ENCODING,
                          "utf8_reencode_identical": True,
                          "field_separator": "tab"},
        "rows": len(ins_dg_ranks),
        "entry_id_min": stats["entry_id_min"],
        "entry_id_max": stats["entry_id_max"],
        "value_min": stats["value_min"],
        "value_max": stats["value_max"],
        "value_distinct": stats["value_distinct"],
        "distinct_rows": stats["distinct_rows"],
        "rows_equal_to_row1": stats["rows_equal_to_row1"],
        "rows_detail": [
            {"row": str(row[0]), "entry_id": row[0],
             "value1": row[1], "value2": row[2], "value3": row[3], "value4": row[4],
             "value5": row[5], "value6": row[6], "value7": row[7], "value8": row[8]}
            for row in ins_dg_ranks
        ],
        "note": ("InsDGRankStandard.bin is 9 lines x 9 tab-separated bare integers (strict "
                 "UTF-8, 437 B -> 423 B, CRLF x 8 with no trailing newline, no header or blank "
                 "line): EntryId then Value1..Value8. EntryId is 1..9 (also the row name). In "
                 "every row Value1 < Value2 < Value3 < Value4 and Value5 > Value6 > Value7 > "
                 "Value8; rows 6-9 carry the same Value1..Value8 as row 1 (only EntryId "
                 "differs), leaving 5 distinct value rows; each column has 5 distinct values "
                 "(Value1 720000..2400000, Value2 780000..2800000, Value3 900000..3200000, "
                 "Value4 1000000..3500000, Value5 100..900, Value6 90..650, Value7 80..600, "
                 "Value8 60..500). The column semantics and any consumer are NOT proven and "
                 "the table is not consumed by gameplay."),
        "cross_reference": {
            "note": ("text scan of the client tree and lunaref_utf8 (5141 files, 674031328 B) "
                     "for InsDGRankStandard/InsDGRank/RankStandard/RankStd/RankInfo returned 0 "
                     "hits; the 2 RankDlg hits are the GuildRankDialog entries in "
                     "cWindowManager.cpp/.h and are not a consumer of this table; the five "
                     "companion InsDungeonScript tables are blocked under version base "
                     "15042016 and were not parsed"),
            "hits": 0,
            "files_scanned": 5141,
            "bytes_scanned": 674031328,
        },
        "fields": fields,
        "not_interpreted": list(INS_DG_RANK_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_full_moon_rate_csv(full_moon_rates):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(FULL_MOON_RATE_CSV_COLUMNS)
    for key, value in full_moon_rates:
        # Column 0 is the row name (Key): LXJFullMoonRates::FindByKey uses FName("DUN")...
        writer.writerow([key, key, str(value)])
    return stream.getvalue()


def render_full_moon_rate_schema(full_moon_rates, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in FULL_MOON_RATE_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "full moon rate rows from the fixed CN2025 client (LXJ-632)",
        "asset_path": FULL_MOON_RATE_TABLE_PATH,
        "csv": "Assets/Data/FullMoonRate.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(FULL_MOON_RATE_CSV_COLUMNS),
        "row_name": "Key (leading # stripped)",
        "source_lines": FULL_MOON_RATE_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": FULL_MOON_RATE_ROWS,
                          "field_separator": "tab",
                          "encoding": FULL_MOON_RATE_ENCODING,
                          "utf8_reencode_identical": True,
                          "decode_mode": FULL_MOON_RATE_MODE,
                          "empty_token_rows": list(stats["empty_token_rows"])},
        "rows": len(full_moon_rates),
        "key_distinct": stats["key_distinct"],
        "value_min": stats["value_min"],
        "value_max": stats["value_max"],
        "value_distinct": stats["value_distinct"],
        "rows_detail": [{"row": key, "key": key, "value": value}
                        for key, value in full_moon_rates],
        "note": ("FullMoonRate.bin is a CMHFile version_base 20150413 record decoded with the "
                 "aes-256-ecb-zero-key mode (62 B -> 37 B, strict UTF-8): 3 lines, CRLF x 2 "
                 "with no trailing newline, no header or blank line. Each line is a #directive "
                 "key, an optional empty tab token, then a bare canonical decimal integer: "
                 "#DUN<TAB><TAB>0, #CHINESECAKE<TAB>60, #NOTHING<TAB>40. Key is the directive "
                 "without the leading # (also the row name) and Value is the integer. The "
                 "meaning and unit of both are NOT proven and the table is not consumed by "
                 "gameplay."),
        "cross_reference": {
            "note": ("text scan of client + .scratch/lunaref_utf8 (5147 files, 2525423033 B) "
                     "for FullMoonRate/FullMoon/FULLMOON/CHINESECAKE/NOTHING returned 0 hits; "
                     "no consumer was found"),
            "hits": 0,
            "files_scanned": 5147,
            "bytes_scanned": 2525423033,
        },
        "fields": fields,
        "not_interpreted": list(FULL_MOON_RATE_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_flag_npc_info_csv(flag_npc_infos):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(FLAG_NPC_INFO_CSV_COLUMNS)
    for key, values in flag_npc_infos:
        # Column 0 is the row name (Key): LXJFlagNpcInfos::FindByKey uses FName("GTDAY_FLG")...
        writer.writerow([key, key] + [str(value) for value in values])
    return stream.getvalue()


def render_flag_npc_info_schema(flag_npc_infos, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in FLAG_NPC_INFO_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "flag npc info rows from the fixed CN2025 client (LXJ-645)",
        "asset_path": FLAG_NPC_INFO_TABLE_PATH,
        "csv": "Assets/Data/FlagNpcInfo.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(FLAG_NPC_INFO_CSV_COLUMNS),
        "row_name": "Key (block header without the leading #)",
        "source_lines": FLAG_NPC_INFO_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": FLAG_NPC_INFO_SOURCE_LINES,
                          "blocks": FLAG_NPC_INFO_ROWS,
                          "value_lines_per_block": FLAG_NPC_INFO_VALUES_PER_BLOCK,
                          "blank_lines": list(stats["blank_lines"]),
                          "block_header_prefix": "#",
                          "encoding": FLAG_NPC_INFO_ENCODING,
                          "utf8_reencode_identical": True,
                          "decode_mode": FLAG_NPC_INFO_MODE},
        "rows": len(flag_npc_infos),
        "key_distinct": stats["key_distinct"],
        "value_lines": stats["value_lines"],
        "value_min": stats["value_min"],
        "value_max": stats["value_max"],
        "value_distinct": stats["value_distinct"],
        "rows_detail": [{"row": key, "key": key,
                         "values": [value for value in values]}
                        for key, values in flag_npc_infos],
        "anchor_rows": [{"row": key, "key": key,
                         "values": [value for value in values]}
                        for key, values in flag_npc_infos],
        "note": ("FlagNpcInfo.bin is a CMHFile version_base 20040308 record decoded with the "
                 "simple mode (80 B -> 66 B, strict UTF-8): 17 lines, CRLF x 16 with no "
                 "trailing newline. Two # blocks (GTDAY_FLG, SGDAY_FLG), each followed by 7 "
                 "single-integer lines, separated by one empty line: GTDAY_FLG = 3,1,1,1,2,0,0 "
                 "and SGDAY_FLG = 3,1,1,2,2,2,3. Key is the block header without the leading # "
                 "(also the row name) and Value1..Value7 are the 7 integers in source order. "
                 "The meaning of the keys and values is NOT proven and the table is not "
                 "consumed by gameplay."),
        "cross_reference": {
            "note": ("text scan of client + .scratch/lunaref_utf8 (5139 files, 628370016 B) "
                     "for FlagNpcInfo/FlagNpc/flagnpc/GTDAY_FLG/SGDAY_FLG/GTDAY/SGDAY/"
                     "DAY_FLG returned 0 hits; no consumer was found"),
            "hits": FLAG_NPC_INFO_XREF_HITS,
            "files_scanned": FLAG_NPC_INFO_XREF_FILES,
            "bytes_scanned": FLAG_NPC_INFO_XREF_BYTES,
        },
        "fields": fields,
        "not_interpreted": list(FLAG_NPC_INFO_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_pet_speech_list_csv(pet_speech_lists):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(PET_SPEECH_LIST_CSV_COLUMNS)
    for speech_id, speech_text in pet_speech_lists:
        # Column 0 is the row name (decimal SpeechId): LXJPetSpeechLists::FindBySpeechId looks
        # rows up as FName(str(SpeechId))...
        writer.writerow([str(speech_id), str(speech_id), speech_text])
    return stream.getvalue()


def render_pet_speech_list_schema(pet_speech_lists, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in PET_SPEECH_LIST_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    text_by_id = dict(pet_speech_lists)
    anchor_rows = {}
    for speech_id in sorted(PET_SPEECH_LIST_ANCHORS):
        anchor_rows[str(speech_id)] = {"row": str(speech_id), "SpeechId": speech_id,
                                       "SpeechText": text_by_id[speech_id]}
    schema = {
        "schema_version": 1,
        "scope": "pet speech list rows from the fixed CN2025 client (LXJ-646)",
        "asset_path": PET_SPEECH_LIST_TABLE_PATH,
        "csv": "Assets/Data/PetSpeechList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(PET_SPEECH_LIST_CSV_COLUMNS),
        "row_name": "decimal SpeechId",
        "source_columns": PET_SPEECH_LIST_SOURCE_COLUMNS,
        "emitted_source_columns": PET_SPEECH_LIST_SOURCE_COLUMNS,
        "source_lines": PET_SPEECH_LIST_SOURCE_LINES,
        "source_format": {
            "line_ending": "CRLF",
            "trailing_newline": False,
            "field_separator": "tab",
            "columns_per_line": PET_SPEECH_LIST_SOURCE_COLUMNS,
            "encoding": PET_SPEECH_LIST_ENCODING,
            "text_quoting": "outer double quotes",
        },
        "rows": len(pet_speech_lists),
        "columns": len(PET_SPEECH_LIST_CSV_COLUMNS),
        "speech_id_min": stats["id_min"],
        "speech_id_max": stats["id_max"],
        "speech_id_distinct": stats["id_distinct"],
        "gap_ranges": [list(span) for span in stats["gap_ranges"]],
        "missing_id_total": stats["missing_id_total"],
        "speech_text_distinct": stats["text_distinct"],
        "speech_text_min_len": stats["text_min_len"],
        "speech_text_max_len": stats["text_max_len"],
        "speech_text_comma_rows": stats["text_comma_rows"],
        "speech_text_dup_values": stats["text_dup_values"],
        "speech_text_dup_max": stats["text_dup_max"],
        "anchor_row_names": [str(speech_id) for speech_id in sorted(PET_SPEECH_LIST_ANCHORS)],
        "anchor_rows": anchor_rows,
        "note": ("PetSpeechList.bin is a CMHFile version_base 20150413 record decoded with "
                 "aes-256-ecb-zero-key (14846 B -> 14826 B, strict GBK): 689 CRLF lines x 2 "
                 "tab tokens with no trailing newline, no header, comment or blank line. "
                 "Token 0 is the canonical decimal SpeechId (1..762, 689 distinct, strictly "
                 "ascending, 73 missing ids in 7 ranges); token 1 is a double-quoted speech "
                 "text whose inner text is stored verbatim in SpeechText (0 inner quotes, 15 "
                 "texts contain a comma, 660 distinct texts, length 2..20). Row name = "
                 "decimal SpeechId. The runtime meaning and any consumer are NOT proven and "
                 "the table is not consumed by gameplay."),
        "cross_reference": {
            "note": ("text scan of client + .scratch/lunaref_utf8 (5139 files, 628370016 B) "
                     "for PetSpeechList/PetSpeech/petspeech/PetSpeeches/PetSpeechList.bin "
                     "returned 0 hits; no consumer was found"),
            "hits": PET_SPEECH_LIST_XREF_HITS,
            "files_scanned": PET_SPEECH_LIST_XREF_FILES,
            "bytes_scanned": PET_SPEECH_LIST_XREF_BYTES,
        },
        "fields": fields,
        "not_interpreted": list(PET_SPEECH_LIST_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_mod_list_csv(spec, entries):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(MOD_LIST_CSV_COLUMNS)
    for entry_index, mod_file in entries:
        # Column 0 is the row name (decimal 0-based EntryIndex): LXJModLists::FindByIndex
        # looks rows up as FName(str(EntryIndex))...
        writer.writerow([str(entry_index), str(entry_index), mod_file])
    return stream.getvalue()


def render_mod_list_schema(spec, entries, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in MOD_LIST_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    by_index = dict(entries)
    anchor_rows = {}
    for entry_index, _ in spec["anchors"]:
        anchor_rows[str(entry_index)] = {"row": str(entry_index), "EntryIndex": entry_index,
                                         "ModFile": by_index[entry_index]}
    schema = {
        "schema_version": 1,
        "scope": spec["scope"],
        "asset_path": spec["table_path"],
        "csv": spec["csv_name"],
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(MOD_LIST_CSV_COLUMNS),
        "row_name": "decimal 0-based EntryIndex",
        "source_columns": MOD_LIST_SOURCE_COLUMNS,
        "emitted_source_columns": MOD_LIST_SOURCE_COLUMNS,
        "source_lines": spec["source_lines"],
        "source_format": {
            "line_ending": "CRLF",
            "trailing_newline": False,
            "field_separator": "one token per line",
            "encoding": MOD_LIST_ENCODING,
            "header_lines": MOD_LIST_HEADER_LINES,
            "header_chx": stats["head_chx"],
            "declared_count": stats["declared_count"],
        },
        "rows": len(entries),
        "columns": len(MOD_LIST_CSV_COLUMNS),
        "entry_index_min": stats["entry_min"],
        "entry_index_max": stats["entry_max"],
        "distinct_exact": stats["distinct_exact"],
        "distinct_lower": stats["distinct_lower"],
        "duplicate_groups": stats["duplicate_groups"],
        "duplicate_rows": stats["duplicate_rows"],
        "duplicate_max": stats["duplicate_max"],
        "duplicate_detail": [{"value": name, "indices": list(indices)}
                             for name, indices in stats["duplicate_detail"]],
        "extension_counts": dict(stats["extension_counts"]),
        "length_min": stats["length_min"],
        "length_max": stats["length_max"],
        "anchor_row_names": [str(entry_index) for entry_index, _ in spec["anchors"]],
        "anchor_rows": anchor_rows,
        "note": spec["note"],
        "cross_reference": {
            "note": MOD_LIST_XREF_NOTE,
            "hits": MOD_LIST_XREF_HITS,
            "files_scanned": MOD_LIST_XREF_FILES,
            "bytes_scanned": MOD_LIST_XREF_BYTES,
        },
        "fields": fields,
        "not_interpreted": list(MOD_LIST_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_char_make_list_csv(spec, entries):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(CHAR_MAKE_LIST_CSV_COLUMNS)
    for entry_index, mod_file in entries:
        # Column 0 is the row name (decimal 0-based EntryIndex): LXJCharMakeLists::FindByIndex
        # looks rows up as FName(str(EntryIndex))...
        writer.writerow([str(entry_index), str(entry_index), mod_file])
    return stream.getvalue()


def render_char_make_list_schema(spec, entries, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in CHAR_MAKE_LIST_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    by_index = dict(entries)
    anchor_rows = {}
    for entry_index, _ in spec["anchors"]:
        anchor_rows[str(entry_index)] = {"row": str(entry_index), "EntryIndex": entry_index,
                                         "ModFile": by_index[entry_index]}
    schema = {
        "schema_version": 1,
        "scope": spec["scope"],
        "asset_path": spec["table_path"],
        "csv": spec["csv_name"],
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(CHAR_MAKE_LIST_CSV_COLUMNS),
        "row_name": "decimal 0-based EntryIndex",
        "source_columns": CHAR_MAKE_LIST_SOURCE_COLUMNS,
        "emitted_source_columns": CHAR_MAKE_LIST_SOURCE_COLUMNS,
        "source_lines": spec["source_lines"],
        "source_format": {
            "line_ending": "CRLF",
            "crlf_count": spec["source_lines"],
            "trailing_newline": True,
            "trailing_blank_line": spec["trailing_blank_line"],
            "field_separator": "one token per line",
            "encoding": CHAR_MAKE_LIST_ENCODING,
            "header_lines": CHAR_MAKE_LIST_HEADER_LINES,
            "declared_count": stats["declared_count"],
            "declared_count_matches_entries": True,
        },
        "rows": len(entries),
        "columns": len(CHAR_MAKE_LIST_CSV_COLUMNS),
        "entry_index_min": stats["entry_min"],
        "entry_index_max": stats["entry_max"],
        "distinct_exact": stats["distinct_exact"],
        "distinct_lower": stats["distinct_lower"],
        "duplicate_groups": stats["duplicate_groups"],
        "duplicate_rows": stats["duplicate_rows"],
        "duplicate_max": stats["duplicate_max"],
        "duplicate_detail": [{"value": name, "indices": list(indices)}
                             for name, indices in stats["duplicate_detail"]],
        "extension_counts": dict(stats["extension_counts"]),
        "length_min": stats["length_min"],
        "length_max": stats["length_max"],
        "anchor_row_names": [str(entry_index) for entry_index, _ in spec["anchors"]],
        "anchor_rows": anchor_rows,
        "note": spec["note"],
        "cross_reference": {
            "note": CHAR_MAKE_LIST_XREF_NOTE,
            "hits": CHAR_MAKE_LIST_XREF_HITS,
            "files_scanned": CHAR_MAKE_LIST_XREF_FILES,
            "bytes_scanned": CHAR_MAKE_LIST_XREF_BYTES,
        },
        "fields": fields,
        "not_interpreted": list(CHAR_MAKE_LIST_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_physique_hair_list_csv(entries):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(PHYSIQUE_HAIR_LIST_CSV_COLUMNS)
    for entry_index, gender, item_id in entries:
        # Column 0 is the row name (decimal 0-based EntryIndex): LXJPhysiqueHairLists::
        # FindByEntryIndex looks rows up as FName(str(EntryIndex))...
        writer.writerow([str(entry_index), str(entry_index), str(gender), str(item_id)])
    return stream.getvalue()


def render_physique_hair_list_schema(entries, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in PHYSIQUE_HAIR_LIST_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    by_index = dict((entry_index, (gender, item_id))
                    for entry_index, gender, item_id in entries)
    anchor_rows = {}
    for entry_index, _, _ in PHYSIQUE_HAIR_LIST_ANCHORS:
        gender, item_id = by_index[entry_index]
        anchor_rows[str(entry_index)] = {"row": str(entry_index), "EntryIndex": entry_index,
                                         "Gender": gender, "ItemId": item_id}
    schema = {
        "schema_version": 1,
        "scope": "physique hair list rows from the fixed CN2025 client (LXJ-648)",
        "asset_path": PHYSIQUE_HAIR_LIST_TABLE_PATH,
        "csv": "Assets/Data/PhysiqueHairList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(PHYSIQUE_HAIR_LIST_CSV_COLUMNS),
        "row_name": "decimal 0-based EntryIndex",
        "source_columns": PHYSIQUE_HAIR_LIST_SOURCE_COLUMNS,
        "emitted_source_columns": PHYSIQUE_HAIR_LIST_SOURCE_COLUMNS,
        "source_lines": PHYSIQUE_HAIR_LIST_SOURCE_LINES,
        "source_format": {
            "line_ending": "CRLF",
            "crlf_count": PHYSIQUE_HAIR_LIST_SOURCE_LINES - 1,
            "trailing_newline": False,
            "field_separator": "TAB",
            "encoding": PHYSIQUE_HAIR_LIST_ENCODING,
            "header_lines": 0,
            "comment_lines": 0,
            "blank_lines": 0,
        },
        "rows": len(entries),
        "columns": len(PHYSIQUE_HAIR_LIST_CSV_COLUMNS),
        "entry_index_min": stats["entry_min"],
        "entry_index_max": stats["entry_max"],
        "gender_counts": dict((str(gender), count)
                              for gender, count in stats["gender_counts"]),
        "gender_blocks": [{"value": gender, "first_index": first, "last_index": last}
                          for gender, first, last in stats["gender_blocks"]],
        "distinct_item_ids": stats["distinct_item_ids"],
        "item_id_min": stats["item_id_min"],
        "item_id_max": stats["item_id_max"],
        "anchor_row_names": [str(entry_index)
                             for entry_index, _, _ in PHYSIQUE_HAIR_LIST_ANCHORS],
        "anchor_rows": anchor_rows,
        "note": PHYSIQUE_HAIR_LIST_NOTE,
        "cross_reference": {
            "note": PHYSIQUE_HAIR_LIST_XREF_NOTE,
            "hits": PHYSIQUE_HAIR_LIST_XREF_HITS,
            "files_scanned": PHYSIQUE_HAIR_LIST_XREF_FILES,
            "bytes_scanned": PHYSIQUE_HAIR_LIST_XREF_BYTES,
        },
        "fields": fields,
        "not_interpreted": list(PHYSIQUE_HAIR_LIST_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_chx_list_csv(spec, entries):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(CHX_LIST_CSV_COLUMNS)
    for entry_index, file_name in entries:
        # Column 0 is the row name (decimal 0-based EntryIndex): LXJChxLists::FindByIndex looks
        # rows up as FName(str(EntryIndex))...
        writer.writerow([str(entry_index), str(entry_index), file_name])
    return stream.getvalue()


def render_chx_list_schema(spec, entries, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in spec["fields"]:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    by_index = dict(entries)
    anchor_rows = {}
    for entry_index, _ in spec["anchors"]:
        anchor_rows[str(entry_index)] = {"row": str(entry_index), "EntryIndex": entry_index,
                                         "FileName": by_index[entry_index]}
    schema = {
        "schema_version": 1,
        "scope": spec["scope"],
        "asset_path": spec["table_path"],
        "csv": spec["csv_name"],
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(CHX_LIST_CSV_COLUMNS),
        "row_name": "decimal 0-based EntryIndex",
        "source_columns": CHX_LIST_SOURCE_COLUMNS,
        "emitted_source_columns": CHX_LIST_SOURCE_COLUMNS,
        "source_lines": spec["source_lines"],
        "source_format": {
            "line_ending": "CRLF",
            "crlf_count": stats["crlf_count"],
            "trailing_newline": spec["trailing_newline"],
            "trailing_blank_line": False,
            "field_separator": "one token per line",
            "encoding": CHX_LIST_ENCODING,
            "header_lines": CHX_LIST_HEADER_LINES,
            "declared_count": stats["declared_count"],
            "declared_count_matches_entries": True,
        },
        "rows": len(entries),
        "columns": len(CHX_LIST_CSV_COLUMNS),
        "entry_index_min": stats["entry_min"],
        "entry_index_max": stats["entry_max"],
        "distinct_exact": stats["distinct_exact"],
        "distinct_lower": stats["distinct_lower"],
        "duplicate_groups": stats["duplicate_groups"],
        "duplicate_rows": stats["duplicate_rows"],
        "duplicate_max": stats["duplicate_max"],
        "duplicate_detail": [{"value": name, "indices": list(indices)}
                             for name, indices in stats["duplicate_detail"]],
        "extension_counts": dict(stats["extension_counts"]),
        "length_min": stats["length_min"],
        "length_max": stats["length_max"],
        "anchor_row_names": [str(entry_index) for entry_index, _ in spec["anchors"]],
        "anchor_rows": anchor_rows,
        "consumer_evidence": list(spec["consumer_evidence"]),
        "note": spec["note"],
        "cross_reference": {
            "note": CHX_LIST_XREF_NOTE,
            "hits": CHX_LIST_XREF_HITS,
            "files_scanned": CHX_LIST_XREF_FILES,
            "bytes_scanned": CHX_LIST_XREF_BYTES,
        },
        "fields": fields,
        "not_interpreted": list(spec["not_interpreted"]),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_titan_break_list_csv(entries):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(TITAN_BREAK_LIST_CSV_COLUMNS)
    for entry_index, value in entries:
        # Column 0 is the row name (decimal 0-based EntryIndex): LXJTitanBreakLists::
        # FindByEntryIndex looks rows up as FName(str(EntryIndex))...
        writer.writerow([str(entry_index), str(entry_index), str(value)])
    return stream.getvalue()


def render_titan_break_list_schema(entries, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in TITAN_BREAK_LIST_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    by_index = dict(entries)
    anchor_rows = {}
    for entry_index, _ in TITAN_BREAK_LIST_ANCHORS:
        anchor_rows[str(entry_index)] = {"row": str(entry_index), "EntryIndex": entry_index,
                                         "Value": by_index[entry_index]}
    schema = {
        "schema_version": 1,
        "scope": "titan break list rows from the fixed CN2025 client (LXJ-649)",
        "asset_path": TITAN_BREAK_LIST_TABLE_PATH,
        "csv": "Assets/Data/TitanBreakList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(TITAN_BREAK_LIST_CSV_COLUMNS),
        "row_name": "decimal 0-based EntryIndex",
        "source_columns": 1,
        "emitted_source_columns": 1,
        "source_lines": TITAN_BREAK_LIST_SOURCE_LINES,
        "source_format": {
            "line_ending": "CRLF",
            "crlf_count": 1,
            "trailing_newline": True,
            "trailing_blank_line": False,
            "field_separator": "one token per line",
            "encoding": TITAN_BREAK_LIST_ENCODING,
            "header_lines": 0,
        },
        "rows": len(entries),
        "columns": len(TITAN_BREAK_LIST_CSV_COLUMNS),
        "entry_index_min": stats["entry_min"],
        "entry_index_max": stats["entry_max"],
        "value_min": stats["value_min"],
        "value_max": stats["value_max"],
        "anchor_row_names": [str(entry_index) for entry_index, _ in TITAN_BREAK_LIST_ANCHORS],
        "anchor_rows": anchor_rows,
        "note": TITAN_BREAK_LIST_NOTE,
        "cross_reference": {
            "note": TITAN_BREAK_LIST_XREF_NOTE,
            "hits": 0,
            "files_scanned": CHX_LIST_XREF_FILES,
            "bytes_scanned": CHX_LIST_XREF_BYTES,
        },
        "fields": fields,
        "not_interpreted": list(TITAN_BREAK_LIST_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"

def render_plus_item_effect_csv(entries):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(PLUS_ITEM_EFFECT_CSV_COLUMNS)
    for item_type, names in entries:
        # Column 0 is the row name (decimal ItemType): LXJPlusItemEffects::FindByItemType
        # looks rows up as FName(str(ItemType))...
        writer.writerow([str(item_type), str(item_type)] + list(names))
    return stream.getvalue()


def render_plus_item_effect_schema(entries, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in PLUS_ITEM_EFFECT_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    by_type = dict(entries)
    anchor_rows = {}
    for item_type in PLUS_ITEM_EFFECT_ANCHOR_TYPES:
        row = {"row": str(item_type), "ItemType": item_type}
        for index, name in enumerate(by_type[item_type], 1):
            row["ChxName%d" % index] = name
        anchor_rows[str(item_type)] = row
    schema = {
        "schema_version": 1,
        "scope": "plus item effect rows from the fixed CN2025 client (LXJ-650)",
        "asset_path": PLUS_ITEM_EFFECT_TABLE_PATH,
        "csv": "Assets/Data/PlusItemEffect.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(PLUS_ITEM_EFFECT_CSV_COLUMNS),
        "row_name": "decimal ItemType",
        "source_columns": 1 + PLUS_ITEM_EFFECT_NAMES_PER_RECORD,
        "source_lines": PLUS_ITEM_EFFECT_SOURCE_LINES,
        "source_format": {
            "line_ending": "CRLF",
            "crlf_count": PLUS_ITEM_EFFECT_CRLF_COUNT,
            "trailing_newline": False,
            "trailing_blank_line": False,
            "blank_lines": provenance["blank_lines"],
            "field_separator": "whitespace within CRLF lines",
            "encoding": PLUS_ITEM_EFFECT_ENCODING,
            "header_lines": 0,
            "whitespace_tokens": provenance["whitespace_tokens"],
        },
        "rows": len(entries),
        "columns": len(PLUS_ITEM_EFFECT_CSV_COLUMNS),
        "item_type_min": stats["item_type_min"],
        "item_type_max": stats["item_type_max"],
        "distinct_types": stats["distinct_types"],
        "name_count": stats["name_count"],
        "distinct_names": stats["distinct_names"],
        "m_count": stats["m_count"],
        "w_count": stats["w_count"],
        "name_length_min": stats["name_length_min"],
        "name_length_max": stats["name_length_max"],
        "anchor_row_names": [str(item_type) for item_type in PLUS_ITEM_EFFECT_ANCHOR_TYPES],
        "anchor_rows": anchor_rows,
        "consumer_evidence": list(PLUS_ITEM_EFFECT_CONSUMER_EVIDENCE),
        "note": PLUS_ITEM_EFFECT_NOTE,
        "cross_reference": {
            "note": "text scan of client + .scratch/lunaref_utf8 (5147 files, 2525423033 B): "
                    "literal PlusItemEffect returned 0 hits; loader/consumer evidence is in "
                    "the decompiled copies kept in Saved/scratch/original_render_audit",
            "hits": 0,
            "files_scanned": CHX_LIST_XREF_FILES,
            "bytes_scanned": CHX_LIST_XREF_BYTES,
        },
        "fields": fields,
        "not_interpreted": list(PLUS_ITEM_EFFECT_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_avatar_item_exception_csv(entries):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(AVATAR_ITEM_EXCEPTION_CSV_COLUMNS)
    for item_index, kind in entries:
        # Column 0 is the row name (decimal ItemIndex): LXJAvatarItemExceptions::
        # FindByItemIndex looks rows up as FName(str(ItemIndex))...
        writer.writerow([str(item_index), str(item_index), str(kind)])
    return stream.getvalue()


def render_avatar_item_exception_schema(entries, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in AVATAR_ITEM_EXCEPTION_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    by_item = dict(entries)
    anchor_rows = {}
    for item_index, kind in AVATAR_ITEM_EXCEPTION_ANCHORS:
        anchor_rows[str(item_index)] = {"row": str(item_index), "ItemIndex": item_index,
                                        "Kind": by_item[item_index]}
    dropped_rows = []
    for source_line, item_index, kind, kept_kind in AVATAR_ITEM_EXCEPTION_DROPPED:
        dropped_rows.append({"source_line": source_line, "ItemIndex": item_index,
                             "Kind": kind, "kept_kind": kept_kind,
                             "reason": "client loader skips an existing dwItemIndex "
                                       "(AppearanceManager.cpp:164-168); first row wins"})
    schema = {
        "schema_version": 1,
        "scope": "avatar item exception rows from the fixed CN2025 client (LXJ-650)",
        "asset_path": AVATAR_ITEM_EXCEPTION_TABLE_PATH,
        "csv": "Assets/Data/AvatarItemException.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(AVATAR_ITEM_EXCEPTION_CSV_COLUMNS),
        "row_name": "decimal ItemIndex",
        "source_columns": 2,
        "source_lines": AVATAR_ITEM_EXCEPTION_SOURCE_LINES,
        "source_rows": stats["source_rows"],
        "source_format": {
            "line_ending": "CRLF",
            "crlf_count": AVATAR_ITEM_EXCEPTION_CRLF_COUNT,
            "trailing_newline": False,
            "trailing_blank_line": False,
            "field_separator": "<TAB>",
            "encoding": AVATAR_ITEM_EXCEPTION_ENCODING,
            "header_lines": 0,
        },
        "rows": len(entries),
        "columns": len(AVATAR_ITEM_EXCEPTION_CSV_COLUMNS),
        "effective_rows": stats["effective_rows"],
        "dropped_rows": dropped_rows,
        "distinct_items": stats["distinct_items"],
        "item_index_min": stats["item_index_min"],
        "item_index_max": stats["item_index_max"],
        "kind_counts": {"%d" % key: stats["kind_counts"][key]
                        for key in sorted(stats["kind_counts"])},
        "anchor_row_names": [str(item_index)
                             for item_index, _ in AVATAR_ITEM_EXCEPTION_ANCHORS],
        "anchor_rows": anchor_rows,
        "consumer_evidence": list(AVATAR_ITEM_EXCEPTION_CONSUMER_EVIDENCE),
        "note": AVATAR_ITEM_EXCEPTION_NOTE,
        "cross_reference": {
            "note": "text scan of client + .scratch/lunaref_utf8 (5147 files, 2525423033 B): "
                    "literal AvatarItemException returned 0 hits; loader/consumer evidence is "
                    "in the decompiled copies kept in Saved/scratch/original_render_audit",
            "hits": 0,
            "files_scanned": CHX_LIST_XREF_FILES,
            "bytes_scanned": CHX_LIST_XREF_BYTES,
        },
        "fields": fields,
        "not_interpreted": list(AVATAR_ITEM_EXCEPTION_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_smonster_list_csv(entries):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(SMONSTER_LIST_CSV_COLUMNS)
    for entry_index, leading_value, file_name in entries:
        # Column 0 is the row name (decimal 0-based EntryIndex): LXJSMonsterLists::
        # FindByEntryIndex looks rows up as FName(str(EntryIndex))...
        writer.writerow([str(entry_index), str(entry_index), str(leading_value), file_name])
    return stream.getvalue()


def render_smonster_list_schema(entries, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in SMONSTER_LIST_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    by_index = dict((entry_index, (leading_value, file_name))
                    for entry_index, leading_value, file_name in entries)
    anchor_rows = {}
    for entry_index, leading_value, file_name in SMONSTER_LIST_ANCHORS:
        anchor_rows[str(entry_index)] = {"row": str(entry_index),
                                         "EntryIndex": entry_index,
                                         "LeadingValue": leading_value,
                                         "FileName": file_name}
    schema = {
        "schema_version": 1,
        "scope": "smonster list rows from the fixed CN2025 client (LXJ-650)",
        "asset_path": SMONSTER_LIST_TABLE_PATH,
        "csv": "Assets/Data/SMonsterList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(SMONSTER_LIST_CSV_COLUMNS),
        "row_name": "decimal 0-based EntryIndex",
        "source_columns": 2,
        "source_lines": SMONSTER_LIST_SOURCE_LINES,
        "source_format": {
            "line_ending": "CRLF",
            "crlf_count": SMONSTER_LIST_CRLF_COUNT,
            "trailing_newline": False,
            "trailing_blank_line": False,
            "field_separator": "<TAB>",
            "encoding": SMONSTER_LIST_ENCODING,
            "header_lines": 1,
            "declared_count": SMONSTER_LIST_DECLARED_COUNT,
            "declared_count_matches_rows": True,
        },
        "rows": len(entries),
        "columns": len(SMONSTER_LIST_CSV_COLUMNS),
        "entry_index_min": stats["entry_min"],
        "entry_index_max": stats["entry_max"],
        "leading_min": stats["leading_min"],
        "leading_max": stats["leading_max"],
        "referenced_files": list(stats["referenced_files"]),
        "referenced_missing": list(stats["referenced_missing"]),
        "anchor_row_names": [str(entry_index)
                             for entry_index, _, _ in SMONSTER_LIST_ANCHORS],
        "anchor_rows": anchor_rows,
        "consumer_evidence": list(SMONSTER_LIST_CONSUMER_EVIDENCE),
        "note": SMONSTER_LIST_NOTE,
        "cross_reference": {
            "note": "text scan of client + .scratch/lunaref_utf8 (5147 files, 2525423033 B): "
                    "literal SMonsterList returned 0 hits; loader/consumer evidence is in the "
                    "decompiled copies kept in Saved/scratch/original_render_audit",
            "hits": 0,
            "files_scanned": CHX_LIST_XREF_FILES,
            "bytes_scanned": CHX_LIST_XREF_BYTES,
        },
        "fields": fields,
        "not_interpreted": list(SMONSTER_LIST_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_siege_war_map_info_csv(siege_war_map_infos):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(SIEGE_WAR_MAP_INFO_CSV_COLUMNS)
    for directive, kind, map_id, value in siege_war_map_infos:
        # Column 0 is the row name (decimal MapId): LXJSiegeWarMapInfos::FindByMapId looks
        # rows up as FName(str(MapId))...
        writer.writerow([str(map_id), directive, str(kind), str(map_id), str(value)])
    return stream.getvalue()


def render_siege_war_map_info_schema(siege_war_map_infos, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in SIEGE_WAR_MAP_INFO_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "siege war map info rows from the fixed CN2025 client (LXJ-633)",
        "asset_path": SIEGE_WAR_MAP_INFO_TABLE_PATH,
        "csv": "Assets/Data/SiegeWarMapInfo.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(SIEGE_WAR_MAP_INFO_CSV_COLUMNS),
        "row_name": "MapId (decimal string)",
        "source_lines": SIEGE_WAR_MAP_INFO_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": SIEGE_WAR_MAP_INFO_ROWS,
                          "blank_line_before_terminator":
                              SIEGE_WAR_MAP_INFO_SOURCE_LINES - 1,
                          "terminator": SIEGE_WAR_MAP_INFO_TERMINATOR,
                          "field_separator": "tab",
                          "tokens_per_line": SIEGE_WAR_MAP_INFO_SOURCE_TOKENS,
                          "encoding": SIEGE_WAR_MAP_INFO_ENCODING,
                          "utf8_reencode_identical": True,
                          "decode_mode": SIEGE_WAR_MAP_INFO_MODE},
        "rows": len(siege_war_map_infos),
        "directive_distinct": stats["directive_distinct"],
        "kind_distinct": stats["kind_distinct"],
        "kind_values": list(stats["kind_values"]),
        "value_distinct": stats["value_distinct"],
        "value_values": list(stats["value_values"]),
        "map_id_min": stats["map_id_min"],
        "map_id_max": stats["map_id_max"],
        "map_id_ascending": stats["map_id_ascending"],
        "rows_detail": [{"row": str(map_id), "directive": directive, "kind": kind,
                         "map_id": map_id, "value": value}
                        for directive, kind, map_id, value in siege_war_map_infos],
        "note": ("SiegeWarMapInfo.bin is a CMHFile version_base 20040308 record decoded with "
                 "the simple mode (116 B -> 102 B, strict UTF-8): 7 lines, CRLF x 6 with no "
                 "trailing newline: 5 data lines '#VILLAGEMAP<TAB>2<TAB><mapid><TAB>5' "
                 "(map ids 1/6/7/12/17), one empty line, then END. Directive is the #directive "
                 "without the leading '#'; Kind=2 and Value=5 on every row. The row name is "
                 "the decimal MapId. The meaning of every field and any consumer are NOT "
                 "proven and the table is not consumed by gameplay."),
        "cross_reference": {
            "note": ("PreLoadData.bin map ids (15) contain 4 of the 5 SiegeWarMapInfo MapIds "
                     "(6/7/12/17); MapId 1 does not appear in PreLoadData.bin. "
                     "MonsterInfoInMap.bin map ids contain 0 of the 5. Text scan of client + "
                     ".scratch/lunaref_utf8 (5141 files, 674031328 B) for SiegeWarMapInfo/"
                     "VILLAGEMAP/VillageMap/vewarMap/siegemap/Siegemap/siegewar returned "
                     "0 hits; no consumer was found."),
            "hits": 0,
            "files_scanned": 5141,
            "bytes_scanned": 674031328,
            "preload_map_id_hits": list(stats["preload_map_id_hits"]),
            "preload_map_id_missing": list(stats["preload_map_id_missing"]),
        },
        "fields": fields,
        "not_interpreted": list(SIEGE_WAR_MAP_INFO_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_suryun_monster_csv(suryun_monsters):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(SURYUN_MONSTER_CSV_COLUMNS)
    for row in suryun_monsters:
        # Column 0 is the row name (decimal EntryId): LXJSuryunMonsters::FindByEntryId looks the
        # row up as FName(str(EntryId)); columns 1..16 are the 16 literal source integers.
        writer.writerow([str(row[0])] + [str(value) for value in row])
    return stream.getvalue()


def render_suryun_monster_schema(suryun_monsters, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in SURYUN_MONSTER_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    rows_detail = []
    for row in suryun_monsters:
        slots = []
        for slot in range(SURYUN_MONSTER_SLOTS):
            slots.append([row[1 + 3 * slot], row[2 + 3 * slot], row[3 + 3 * slot]])
        rows_detail.append({"row": str(row[0]), "slots": slots})
    schema = {
        "schema_version": 1,
        "scope": "suryun monster rows from the fixed CN2025 client (LXJ-634)",
        "asset_path": SURYUN_MONSTER_TABLE_PATH,
        "csv": "Assets/Data/SuryunMonster.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(SURYUN_MONSTER_CSV_COLUMNS),
        "row_name": "EntryId (decimal string)",
        "source_lines": SURYUN_MONSTER_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": SURYUN_MONSTER_ROWS,
                          "field_separator": "tab",
                          "columns_per_line": SURYUN_MONSTER_SOURCE_COLUMNS,
                          "slots_per_row": SURYUN_MONSTER_SLOTS,
                          "slot_layout": list(SURYUN_MONSTER_SLOT_LAYOUT),
                          "encoding": SURYUN_MONSTER_ENCODING,
                          "utf8_reencode_identical": True,
                          "decode_mode": SURYUN_MONSTER_MODE},
        "rows": len(suryun_monsters),
        "entry_id_min": stats["entry_id_min"],
        "entry_id_max": stats["entry_id_max"],
        "monster_id_hits": stats["monster_id_hits"],
        "monster_id_total": stats["monster_id_total"],
        "monster_id_distinct": stats["monster_id_distinct"],
        "monster_id_union": list(stats["monster_id_union"]),
        "aux_a_nonzero": stats["aux_a_nonzero"],
        "aux_a_hits": stats["aux_a_hits"],
        "aux_a_max": stats["aux_a_max"],
        "aux_b_nonzero": stats["aux_b_nonzero"],
        "aux_b_values": list(stats["aux_b_values"]),
        "aux_b_hits": stats["aux_b_hits"],
        "slot_stats": stats["slot_stats"],
        "window_total": stats["window_total"],
        "window_ok": stats["window_ok"],
        "window_breaks": stats["window_breaks"],
        "uniform_rows": list(stats["uniform_rows"]),
        "rows_detail": rows_detail,
        "note": ("SuryunMonster.bin is a CMHFile version_base 20040308 record decoded with "
                 "the simple mode (4235 B -> 4221 B, strict UTF-8): 100 lines x 16 "
                 "tab-separated canonical decimal integers, CRLF x 99, no trailing newline, "
                 "no header or count line. Column 0 is EntryId 1..100; columns 1..15 are 5 "
                 "slots of (MonsterId, AuxA, AuxB). The row name is the decimal EntryId. "
                 "SlotNMonsterId values all hit Monster.csv MonsterId (500/500); the meaning "
                 "of AuxA/AuxB, the 3 window-shift breaks and any consumer are NOT proven and "
                 "the table is not consumed by gameplay."),
        "cross_reference": {
            "note": ("Monster.csv has 659 MonsterIds (1..836). SuryunMonster SlotNMonsterId "
                     "columns: 500/500 values hit, 77 distinct ids (1..154, 75/76/76/76/76 per "
                     "slot). AuxA nonzero values: 141/141 hit. AuxB nonzero values: 10/10 hit "
                     "(31 and 101). Text scan of client + .scratch/lunaref_utf8 (5141 files, "
                     "674031328 B) for SuryunMonster/SuryunLevelChange/Suryun/suryun/SURYUN "
                     "returned 0 hits; no consumer was found."),
            "hits": 0,
            "files_scanned": 5141,
            "bytes_scanned": 674031328,
            "monster_catalog_size": stats["monster_catalog_size"],
            "monster_id_hits": stats["monster_id_hits"],
            "monster_id_total": stats["monster_id_total"],
            "aux_a_hits": stats["aux_a_hits"],
            "aux_a_nonzero": stats["aux_a_nonzero"],
            "aux_b_hits": stats["aux_b_hits"],
            "aux_b_nonzero": stats["aux_b_nonzero"],
        },
        "fields": fields,
        "not_interpreted": list(SURYUN_MONSTER_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_suryun_level_change_csv(suryun_level_changes):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(SURYUN_LEVEL_CHANGE_CSV_COLUMNS)
    for entry_id, value1, value2, value3 in suryun_level_changes:
        # Column 0 is the row name (decimal EntryId): LXJSuryunLevelChanges::FindByEntryId looks
        # the row up as FName(str(EntryId)); columns 1..4 are the 4 literal source integers.
        writer.writerow([str(entry_id), str(entry_id), str(value1), str(value2), str(value3)])
    return stream.getvalue()


def render_suryun_level_change_schema(suryun_level_changes, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in SURYUN_LEVEL_CHANGE_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "suryun level change rows from the fixed CN2025 client (LXJ-635)",
        "asset_path": SURYUN_LEVEL_CHANGE_TABLE_PATH,
        "csv": "Assets/Data/SuryunLevelChange.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(SURYUN_LEVEL_CHANGE_CSV_COLUMNS),
        "row_name": "EntryId (decimal string)",
        "source_lines": SURYUN_LEVEL_CHANGE_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": SURYUN_LEVEL_CHANGE_ROWS,
                          "field_separator": "tab",
                          "columns_per_line": SURYUN_LEVEL_CHANGE_SOURCE_COLUMNS,
                          "entry_id_token_format": "bare unsigned decimal (no leading '+', no "
                                                   "leading zeros)",
                          "value_token_format": "canonical signed decimal: positive has an "
                                                "explicit '+', zero is '0', negative '-'",
                          "encoding": SURYUN_LEVEL_CHANGE_ENCODING,
                          "utf8_reencode_identical": True,
                          "decode_mode": SURYUN_LEVEL_CHANGE_MODE},
        "rows": len(suryun_level_changes),
        "entry_id_min": stats["entry_id_min"],
        "entry_id_max": stats["entry_id_max"],
        "entry_id_distinct": stats["entry_id_distinct"],
        "column_stats": stats["column_stats"],
        "value1_le_value2_rows": stats["value1_le_value2_rows"],
        "value1_eq_value3_rows": list(stats["value1_eq_value3_rows"]),
        "value2_eq_value3_rows": list(stats["value2_eq_value3_rows"]),
        "rows_detail": [{"row": str(row[0]), "value1": row[1], "value2": row[2],
                         "value3": row[3]} for row in suryun_level_changes],
        "note": ("SuryunLevelChange.bin is a CMHFile version_base 20040308 record decoded with "
                 "the simple mode (1446 B -> 1432 B, strict UTF-8): 96 lines x 4 tab-separated "
                 "integers, CRLF x 95, no trailing newline, no header or count line. Column 0 "
                 "is a bare unsigned EntryId 5..100 consecutive ascending; columns 1..3 are "
                 "signed literals (positive has an explicit '+', zero is '0', negative '-'). "
                 "The row name is the decimal EntryId. The meaning of every field, the "
                 "differences between the signed columns and any consumer are NOT proven and "
                 "the table is not consumed by gameplay."),
        "cross_reference": {
            "note": ("Text scan of client + .scratch/lunaref_utf8 (5141 files, 674031328 B) "
                     "for SuryunLevelChange/SuryunMonster/LevelChange returned 0 hits; no "
                     "consumer was found. Sibling files in client/Resource: SuryunMonster.bin "
                     "(4235 B, integrated in LXJ-634), Suryundata.bin (10094 B, not integrated)."),
            "hits": 0,
            "files_scanned": 5141,
            "bytes_scanned": 674031328,
        },
        "fields": fields,
        "not_interpreted": list(SURYUN_LEVEL_CHANGE_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_pet_merge_list_csv(pet_merge_lists):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(PET_MERGE_LIST_CSV_COLUMNS)
    for entry_id, source_name, target_item_id, target_name, value in pet_merge_lists:
        # Row name is the decimal EntryId: LXJPetMergeList::FindByEntryId uses FName(str(EntryId)).
        writer.writerow([str(entry_id), str(entry_id), source_name, str(target_item_id),
                         target_name, str(value)])
    return stream.getvalue()


def render_pet_merge_list_schema(pet_merge_lists, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in PET_MERGE_LIST_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "pet merge list rows from the fixed CN2025 client (LXJ-636)",
        "asset_path": PET_MERGE_LIST_TABLE_PATH,
        "csv": "Assets/Data/PetMergeList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(PET_MERGE_LIST_CSV_COLUMNS),
        "row_name": "decimal EntryId",
        "source_lines": PET_MERGE_LIST_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": PET_MERGE_LIST_ROWS,
                          "field_separator": "tab",
                          "columns_per_line": PET_MERGE_LIST_SOURCE_COLUMNS,
                          "encoding": PET_MERGE_LIST_ENCODING,
                          "cp949_reencode_identical": True,
                          "decode_mode": PET_MERGE_LIST_MODE},
        "rows": len(pet_merge_lists),
        "entry_id_min": stats["entry_id_min"],
        "entry_id_max": stats["entry_id_max"],
        "entry_id_distinct": stats["entry_id_distinct"],
        "entry_id_gaps": list(stats["entry_id_gaps"]),
        "base_count": stats["base_count"],
        "rows_per_base": stats["rows_per_base"],
        "grade_counts": stats["grade_counts"],
        "value_histogram": stats["value_histogram"],
        "value_by_source_grade": dict((str(grade), value)
                                      for grade, value in sorted(
                                          PET_MERGE_LIST_VALUE_BY_GRADE.items())),
        "target_item_id_min": stats["target_item_id_min"],
        "target_item_id_max": stats["target_item_id_max"],
        "target_item_id_distinct": stats["target_item_id_distinct"],
        "item_list_hits": stats["item_list_hits"],
        "item_list_star_matches": stats["item_list_star_matches"],
        "rows_detail": [
            {"row": str(entry_id), "source_name": source_name,
             "target_item_id": target_item_id, "target_name": target_name, "value": value}
            for entry_id, source_name, target_item_id, target_name, value in pet_merge_lists
        ],
        "note": ("PetMergeList.bin is a CMHFile version_base 20230131 record decoded with "
                 "aes-256-ecb-zero-key (4558 B -> 4530 B, strict CP949; re-encode identical): "
                 "114 lines x 5 tab-separated tokens, CRLF x 113, no trailing newline, no "
                 "header. Columns: EntryId (bare unsigned 3..137, 114 distinct, ascending), "
                 "SourceName (Korean '<base>^s(<grade>성)'), TargetItemId (bare unsigned "
                 "60713..62084, 114 distinct), TargetName ('<base>^s(<grade+1>성)') and Value "
                 "(9000/8000/7000/6000/5000 by source grade 1..6). The row name is the decimal "
                 "EntryId. 19 bases x 6 grade transitions. The meaning of the columns and any "
                 "consumer are NOT proven and the table is not consumed by gameplay."),
        "cross_reference": {
            "note": ("Text scan of client + .scratch/lunaref_utf8 (5147 files, 2525423033 B) "
                     "for PetMergeList/PetMerge/petmergelist returned 0 hits; no consumer was "
                     "found. Cross-checked against other decoded tables: ItemList.bin (18075 "
                     "rows; all 114 TargetItemId values present; name star count equals the "
                     "target grade 114/114), PetList.bin (138 rows; all 114 EntryId values "
                     "present; GBK name base equals the ItemList name base 114/114; star "
                     "count equals the source grade 114/114) and PetBuffList.bin (564 rows; "
                     "all 114 EntryId values present)."),
            "hits": 0,
            "files_scanned": 5147,
            "bytes_scanned": 2525423033,
            "item_list_hits": "114/114",
            "item_list_star_matches": "114/114",
            "pet_list_entry_id_hits": "114/114",
            "pet_list_name_base_matches": "114/114",
            "pet_list_star_count_matches": "114/114",
            "pet_buff_list_entry_id_hits": "114/114",
        },
        "fields": fields,
        "not_interpreted": list(PET_MERGE_LIST_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_pet_list_csv(pet_lists):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(PET_LIST_CSV_COLUMNS)
    for entry_id, name, grade, chx1, chx2, chx3, die1, die2, die3 in pet_lists:
        # Row name is the decimal EntryId: LXJPetList::FindByEntryId uses FName(str(EntryId)).
        writer.writerow([str(entry_id), str(entry_id), name, str(grade), chx1, chx2, chx3,
                         die1, die2, die3])
    return stream.getvalue()


def render_pet_list_schema(pet_lists, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in PET_LIST_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "pet list rows from the fixed CN2025 client (LXJ-637)",
        "asset_path": PET_LIST_TABLE_PATH,
        "csv": "Assets/Data/PetList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(PET_LIST_CSV_COLUMNS),
        "row_name": "decimal EntryId",
        "source_columns": PET_LIST_SOURCE_COLUMNS,
        "source_lines": PET_LIST_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": PET_LIST_ROWS,
                          "field_separator": "tab",
                          "columns_per_line": PET_LIST_SOURCE_COLUMNS,
                          "encoding": PET_LIST_ENCODING,
                          "gbk_reencode_identical": True,
                          "decode_mode": PET_LIST_MODE},
        "rows": len(pet_lists),
        "entry_id_min": stats["entry_id_min"],
        "entry_id_max": stats["entry_id_max"],
        "entry_id_distinct": stats["entry_id_distinct"],
        "name_distinct": stats["name_distinct"],
        "name_min_len": stats["name_min_len"],
        "name_max_len": stats["name_max_len"],
        "grade_counts": stats["grade_counts"],
        "star_mismatch": stats["star_mismatch"],
        "grade0_rows": stats["grade0_rows"],
        "chx_distinct": stats["chx_distinct"],
        "chx_column_distinct": stats["chx_column_distinct"],
        "chx_study_present": stats["chx_study_present"],
        "chx_exact_case": stats["chx_exact_case"],
        "die_distinct": stats["die_distinct"],
        "die_column_distinct": stats["die_column_distinct"],
        "die_study_present": stats["die_study_present"],
        "die_exact_case": stats["die_exact_case"],
        "die_missing": stats["die_missing"],
        "base_group_count": stats["base_group_count"],
        "group_size_histogram": stats["group_size_histogram"],
        "merge_entry_id_hits": stats["merge_entry_id_hits"],
        "merge_rows": stats["merge_rows"],
        "merge_star_matches": stats["merge_star_matches"],
        "rows_detail": [
            {"row": str(entry_id), "display_name": name, "grade": grade,
             "chx_name1": chx1, "chx_name2": chx2, "chx_name3": chx3,
             "die_effect1": die1, "die_effect2": die2, "die_effect3": die3}
            for entry_id, name, grade, chx1, chx2, chx3, die1, die2, die3 in pet_lists
        ],
        "note": ("PetList.bin is a CMHFile version_base 20230131 record decoded with "
                 "aes-256-ecb-zero-key (31550 B -> 31530 B, strict GBK; re-encode identical): "
                 "138 lines x 51 tab-separated tokens, CRLF x 137, no trailing newline, no "
                 "header. Only the 9 evidence-backed columns are exposed (EntryId, "
                 "DisplayName, Grade, ChxName1..3, DieEffect1..3); the 12 constant columns and "
                 "30 candidate columns stay uninterpreted in the column ledger. The row name "
                 "is the decimal EntryId. The meaning of the columns and any consumer are NOT "
                 "proven and the table is not consumed by gameplay."),
        "cross_reference": {
            "note": ("Text scan of client + .scratch/lunaref_utf8 (5141 files, 674031328 B) "
                     "for PetList.bin/PetList returned 0 hits; no consumer was found. "
                     "Cross-checked against PetMergeList.bin: all 114 EntryId values present "
                     "in PetList.bin (114/114) and the PetMergeList source star count equals "
                     "the PetList.bin DisplayName star count on 114/114 rows. PetBuffList.bin "
                     "(564 rows) contains all 138 EntryId values (trivially, its ids span "
                     "1..564) so no relation is claimed from that. File names were checked on "
                     "the study disk: .chx 55/55 case-insensitively under extracted/Pet "
                     "(exact case 1/55, the extracted files are lowercase) and *_die.beff "
                     "27/29 under client/Resource/EffectScript (missing P011_die.beff and "
                     "P012_die.beff, exact case 27/29)."),
            "hits": 0,
            "files_scanned": 5141,
            "bytes_scanned": 674031328,
            "pet_merge_list_entry_id_hits": "114/114",
            "pet_merge_list_star_matches": "114/114",
            "pet_buff_list_entry_id_hits": "138/138",
            "pet_buff_list_note": "trivially true (PetBuffList ids span 1..564); no relation claimed",
        },
        "fields": fields,
        "interpreted_columns": list(PET_LIST_INTERPRETED_COLUMNS),
        "constant_columns": list(PET_LIST_CONSTANT_COLUMNS),
        "candidate_columns": {key: note for key, note in PET_LIST_CANDIDATE_NOTES},
        "column_ledger": stats["column_ledger"],
        "uninterpreted_columns": PET_LIST_UNINTERPRETED_COLUMNS,
        "not_interpreted": list(PET_LIST_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_avatar_equip_csv(avatar_equips):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(AVATAR_EQUIP_CSV_COLUMNS)
    for row in avatar_equips:
        writer.writerow([str(row[0]), str(row[0])] + [str(value) for value in row[1:]])
    return stream.getvalue()


def render_avatar_equip_schema(avatar_equips, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in AVATAR_EQUIP_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "avatar equipment rows from the fixed CN2025 client (LXJ-638)",
        "asset_path": AVATAR_EQUIP_TABLE_PATH,
        "csv": "Assets/Data/AvatarEquip.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(AVATAR_EQUIP_CSV_COLUMNS),
        "row_name": "decimal ItemId",
        "source_columns": AVATAR_EQUIP_SOURCE_COLUMNS,
        "source_lines": AVATAR_EQUIP_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": AVATAR_EQUIP_ROWS,
                          "field_separator": "tab",
                          "columns_per_line": AVATAR_EQUIP_SOURCE_COLUMNS,
                          "encoding": AVATAR_EQUIP_ENCODING,
                          "decode_mode": AVATAR_EQUIP_MODE},
        "rows": len(avatar_equips),
        "item_id_min": stats["item_id_min"],
        "item_id_max": stats["item_id_max"],
        "item_id_distinct": stats["item_id_distinct"],
        "item_list_rows": stats["item_list_rows"],
        "item_list_hits": stats["item_list_hits"],
        "value_histograms": stats["value_histograms"],
        "value1_gender_tokens": stats["value1_gender_tokens"],
        "constant_columns": stats["constant_columns"],
        "c15_triple_item_ids": stats["c15_triple_item_ids"],
        "c05_zero_item_ids": stats["c05_zero_item_ids"],
        "anchor_rows": [
            {"row": str(item_id), "values": list(row)}
            for item_id, row in sorted(AVATAR_EQUIP_ANCHORS.items())
        ],
        "note": ("AvatarEquip.bin is a CMHFile version_base 20230131 record decoded with "
                 "aes-256-ecb-zero-key (99934 B -> 99915 B, strict UTF-8/ASCII): 1745 lines x 26 "
                 "tab-separated bare unsigned decimal integers, CRLF x 1744, no trailing newline, "
                 "no header. All 26 columns are exposed as literal integers: column 0 is ItemId "
                 "(row name = decimal ItemId, 51107..65334) and columns 1..25 are "
                 "Value1..Value25. The meaning of Value1..Value25 and any consumer are NOT "
                 "proven and the table is not consumed by gameplay."),
        "cross_reference": {
            "note": ("Text scan of client + .scratch/lunaref_utf8 (5139 files, 628370016 B, "
                     "files <= 8 MiB) for AvatarEquip / AvatarEquip.bin / DT_AvatarEquip "
                     "returned 0 hits; no consumer was found. Cross-checked against ItemList.bin: "
                     "all 1745 ItemId values are present (1745/1745). No AvatarEquip column "
                     "reproduces an ItemList.bin column over all rows (best measured match: "
                     "column 2 vs ItemList column 30 on 359/1745)."),
            "hits": 0,
            "files_scanned": 5139,
            "bytes_scanned": 628370016,
            "item_list_hits": "1745/1745",
        },
        "fields": fields,
        "candidate_columns": {key: note for key, note in AVATAR_EQUIP_CANDIDATE_NOTES},
        "uninterpreted_columns": list(range(1, AVATAR_EQUIP_SOURCE_COLUMNS)),
        "not_interpreted": list(AVATAR_EQUIP_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_tactic_start_info_csv(tactic_start_infos):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(TACTIC_START_INFO_CSV_COLUMNS)
    for row in tactic_start_infos:
        writer.writerow([str(row[0]), str(row[0])] + [str(value) for value in row[1:]])
    return stream.getvalue()


def render_tactic_start_info_schema(tactic_start_infos, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in TACTIC_START_INFO_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "tactic start info rows from the fixed CN2025 client (LXJ-639)",
        "asset_path": TACTIC_START_INFO_TABLE_PATH,
        "csv": "Assets/Data/TacticStartInfo.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(TACTIC_START_INFO_CSV_COLUMNS),
        "row_name": "decimal TacticId",
        "source_columns": TACTIC_START_INFO_SOURCE_COLUMNS,
        "source_lines": TACTIC_START_INFO_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "data_lines": TACTIC_START_INFO_ROWS,
                          "field_separator": "tab",
                          "columns_per_line": TACTIC_START_INFO_SOURCE_COLUMNS,
                          "encoding": TACTIC_START_INFO_ENCODING,
                          "decode_mode": TACTIC_START_INFO_MODE,
                          "value4_trailing_space_rows": stats["value4_trailing_space_ids"],
                          "value4_no_trailing_space_rows":
                              stats["value4_no_trailing_space_ids"]},
        "rows": len(tactic_start_infos),
        "tactic_id_min": stats["tactic_id_min"],
        "tactic_id_max": stats["tactic_id_max"],
        "tactic_id_distinct": stats["tactic_id_distinct"],
        "display_name_distinct": stats["name_distinct"],
        "member_count_histogram": dict(stats["member_count_counts"]),
        "value3_constant": stats["value3_constant"],
        "value4_histogram": dict(stats["value4_counts"]),
        "value5_histogram": dict(stats["value5_counts"]),
        "pair_relation": {
            "nonzero_pairs_equal_member_count_minus_one":
                "%d/%d" % (stats["pair_relation_holds"], stats["pair_relation_total"]),
        },
        "start_effects": stats["beff_files"],
        "start_effect_disk_check": {
            "directory": "client/Resource/EffectScript",
            "found_case_insensitive": stats["beff_found_insensitive"],
            "found_exact_case": stats["beff_exact_case"],
        },
        "anchor_rows": [
            {"row": str(tactic_id), "values": list(row)}
            for tactic_id, row in sorted(TACTIC_START_INFO_ANCHORS.items())
        ],
        "note": ("tacticstartinfo.bin is a CMHFile version_base 20040308 record decoded with "
                 "the simple transform (1514 B -> 1500 B, strict CP949): 17 lines x 20 "
                 "tab-separated tokens, CRLF x 16, no trailing newline, no header. Column 0 is "
                 "TacticId (= the row name, 2000..2016), column 1 is the Korean DisplayName, "
                 "column 6 is a jinNN_start.beff file name; all other columns are literal "
                 "integers. The column 4 raw token carries a trailing space on 16 rows (all "
                 "but 2013) and is exposed as the parsed integer Value4. The meaning of the "
                 "columns and any consumer are NOT proven and the table is not consumed by "
                 "gameplay."),
        "cross_reference": {
            "note": ("Text scan of client + .scratch/lunaref_utf8 (5139 files, 628370016 B, "
                     "files <= 8 MiB) for tacticstartinfo / tacticstart / TacticStart / "
                     "jin01_start / TACTICSTART returned 0 hits; no consumer was found. All 17 "
                     "jinNN_start.beff names resolve case-insensitively to "
                     "client/Resource/EffectScript/JinNN_Start.beff (17/17; exact case 0/17)."),
            "hits": 0,
            "files_scanned": 5139,
            "bytes_scanned": 628370016,
            "beff_found_insensitive": "17/17",
            "beff_exact_case": "0/17",
        },
        "fields": fields,
        "candidate_columns": {key: note for key, note in TACTIC_START_INFO_CANDIDATE_NOTES},
        "uninterpreted_columns": [2, 3, 4, 5] + list(range(8, 20)),
        "not_interpreted": list(TACTIC_START_INFO_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_titan_list_csv(titan_lists):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(TITAN_LIST_CSV_COLUMNS)
    for row in titan_lists:
        writer.writerow([str(row[0]), str(row[0])] + [str(value) for value in row[1:]])
    return stream.getvalue()


def render_titan_list_schema(titan_lists, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in TITAN_LIST_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "titan list rows from the fixed CN2025 client (LXJ-640)",
        "asset_path": TITAN_LIST_TABLE_PATH,
        "csv": "Assets/Data/TitanList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(TITAN_LIST_CSV_COLUMNS),
        "row_name": "decimal EntryId",
        "source_columns": TITAN_LIST_SOURCE_COLUMNS,
        "source_lines": TITAN_LIST_SOURCE_LINES,
        "source_format": {"line_ending": "CRLF", "trailing_newline": False,
                          "header_line": TITAN_LIST_HEADER,
                          "data_lines": TITAN_LIST_ROWS,
                          "field_separator": "tab",
                          "columns_per_line": TITAN_LIST_SOURCE_COLUMNS,
                          "hash_columns": [4, 35, 66],
                          "integer_blocks": [[5, 34], [36, 65], [67, 96]],
                          "encoding": TITAN_LIST_ENCODING,
                          "decode_mode": TITAN_LIST_MODE},
        "rows": len(titan_lists),
        "entry_id_min": stats["entry_id_min"],
        "entry_id_max": stats["entry_id_max"],
        "entry_id_distinct": stats["entry_id_distinct"],
        "display_name_distinct": stats["name_distinct"],
        "display_name_length_range": [stats["name_length_min"], stats["name_length_max"]],
        "chx_name": stats["chx_name"],
        "mod_name": stats["mod_name"],
        "block_width": TITAN_LIST_BLOCK_WIDTH,
        "block_count": TITAN_LIST_BLOCK_COUNT,
        "block_distinct_counts": stats["block_distinct"],
        "block1_all_zero_entry_ids": stats["block1_all_zero_ids"],
        "block_le_counts": stats["block_le_counts"],
        "block2_block3_equal_on_lead_positions": stats["block2_block3_lead_equal"],
        "block2_block3_equal_cells": stats["block2_block3_equal_cells"],
        "model_files_disk_check": {
            "directory": "study extracted/Titan",
            "files": stats["disk_files"],
            "found": stats["disk_files_found"],
            "exact_case": stats["disk_files_exact_case"],
        },
        "anchor_entry_ids": sorted(TITAN_LIST_ANCHORS),
        "note": ("TitanList.bin is a CMHFile version_base 20040308 record decoded with the "
                 "simple transform (6223 B -> 6209 B, strict CP949): 21 lines (a header line "
                 "'20' plus 20 data lines) x 97 tab-separated tokens, CRLF x 20, no trailing "
                 "newline. Column 0 is EntryId (= the row name, 1..20), column 1 is the Korean "
                 "DisplayName, column 2 is the constant model file titan_b.chx, column 3 is "
                 "the constant mod file t_bone_h01_lod2.mod, columns 4/35/66 are literal '#' "
                 "separators and columns 5..34, 36..65 and 67..96 are 90 literal integers in 3 "
                 "consecutive 30-column blocks (block 1 = Value1..Value30, block 2 = "
                 "Value31..Value60, block 3 = Value61..Value90). The meaning of Value1..Value90 "
                 "and any consumer are NOT proven and the table is not consumed by gameplay."),
        "cross_reference": {
            "note": ("Text scan of client + .scratch/lunaref_utf8 (5139 files, 628370016 B, "
                     "files <= 8 MiB) for TitanList / titan_b.chx / t_bone_h01_lod2.mod "
                     "returned 0 hits; no consumer was found. Both model files exist under "
                     "study extracted/Titan with exact case (titan_b.chx 30370 B, "
                     "t_bone_h01_lod2.mod 3148 B)."),
            "hits": 0,
            "files_scanned": TITAN_LIST_XREF_FILES,
            "bytes_scanned": TITAN_LIST_XREF_BYTES,
            "model_files_found": "2/2",
            "model_files_exact_case": "2/2",
        },
        "fields": fields,
        "candidate_columns": {key: note for key, note in TITAN_LIST_CANDIDATE_NOTES},
        "uninterpreted_columns": list(range(5, 35)) + list(range(36, 66)) +
                                 list(range(67, 97)),
        "not_interpreted": list(TITAN_LIST_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_auto_hunting_info_csv(auto_hunting_infos):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(AUTO_HUNTING_CSV_COLUMNS)
    for kind, skill_idx, jin_skill_idx, self_target, display_name in auto_hunting_infos:
        writer.writerow([kind + "_" + str(skill_idx), kind, str(skill_idx),
                         str(jin_skill_idx), str(self_target), display_name])
    return stream.getvalue()


def render_auto_hunting_info_schema(auto_hunting_infos, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in AUTO_HUNTING_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    schema = {
        "schema_version": 1,
        "scope": "auto hunting info rows from the fixed CN2025 client (LXJ-641)",
        "asset_path": AUTO_HUNTING_TABLE_PATH,
        "csv": "Assets/Data/AutoHuntingInfo.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(AUTO_HUNTING_CSV_COLUMNS),
        "row_name": "Kind + '_' + decimal SkillIdx",
        "source_columns": AUTO_HUNTING_SOURCE_COLUMNS,
        "source_lines": AUTO_HUNTING_SOURCE_LINES,
        "source_format": {
            "line_ending": "CRLF",
            "trailing_newline": False,
            "plain_header_lines": list(AUTO_HUNTING_PLAIN_HEADER_LINES),
            "commented_out_lines": list(AUTO_HUNTING_COMMENTED_OUT_LINES),
            "field_separator": "tab",
            "columns_per_line": AUTO_HUNTING_SOURCE_COLUMNS,
            "encoding": AUTO_HUNTING_ENCODING,
            "decode_mode": AUTO_HUNTING_MODE,
            "kind_tokens": ["#" + kind for kind in AUTO_HUNTING_KINDS],
            "token_histogram": {"5": 20, "7": 3},
        },
        "rows": len(auto_hunting_infos),
        "kind_counts": dict(stats["kind_counts"]),
        "skill_idx_distinct": stats["skill_idx_distinct"],
        "skill_idx_duplicates": stats["skill_idx_duplicates"],
        "self_target_histogram": dict(stats["selftarget_counts"]),
        "self_target_absent_value": AUTO_HUNTING_SELFTARGET_ABSENT,
        "display_name_distinct": stats["display_name_distinct"],
        "display_name_length_histogram": dict(stats["display_name_lengths"]),
        "anchor_row_names": sorted(AUTO_HUNTING_ANCHORS),
        "plain_headers": stats["plain_headers"],
        "commented_out_rows": stats["commented_out_rows"],
        "note": ("AutoHuntingInfo.bin is a CMHFile version_base 20230131 record decoded with "
                 "aes-256-ecb-zero-key (862 B -> 844 B, strict CP949): 23 CRLF lines with no "
                 "trailing newline, no single header line: 2 plain '//' header comments (lines "
                 "1 and 3, 5 tab tokens), 1 '#HEALING_SKILL' line (line 2, 4 non-empty tokens "
                 "with an empty trailing token) and 17 '#BUFF_SKILL' lines (5 tab tokens), plus "
                 "3 commented-out '//#BUFF_SKILL' lines (lines 5, 20, 21, 7 tab tokens) which "
                 "are NOT emitted as rows. Row name = Kind + '_' + decimal SkillIdx "
                 "(HEALING_SKILL_900, BUFF_SKILL_1100, ...), 18 distinct names. The single "
                 "HEALING_SKILL line has no SelfTarget cell, stored as -1 (absent). The meaning "
                 "of the columns and any consumer are NOT proven and the table is not consumed "
                 "by gameplay."),
        "cross_reference": {
            "note": ("SkillList.bin (1907 ids): SkillIdx hits 18/18, non-zero JinSkillIdx hits "
                     "10/10, SkillIdx duplicate 900 (HEALING_SKILL_900 and BUFF_SKILL_900); the "
                     "Korean DisplayName differs from the SkillList name on 18/18 rows. "
                     "Commented-out rows: SkillIdx 1200 and 1201 exist in SkillList.bin, 1113 "
                     "does not. Text scan of client + .scratch/lunaref_utf8 (5147 files, "
                     "2525423033 B, contents <= 8 MiB) for AutoHuntingInfo / HEALING_SKILL / "
                     "BUFF_SKILL / autoHunting returned 0 hits; no consumer was found."),
            "skill_list_skill_idx_hits": "%d/%d" % (stats["skill_idx_in_skill_list"],
                                                    AUTO_HUNTING_ROWS),
            "skill_list_jin_skill_idx_nonzero_hits": "%d/%d" % (
                stats["jin_skill_idx_in_skill_list"], stats["jin_skill_idx_nonzero"]),
            "skill_idx_duplicates": stats["skill_idx_duplicates"],
            "display_name_equals_skill_list_name": stats["display_name_equals_skill_name"],
            "commented_out_skill_idx_in_skill_list": stats[
                "commented_out_skill_idx_in_skill_list"],
            "commented_out_skill_idx_absent_from_skill_list": stats[
                "commented_out_skill_idx_absent_from_skill_list"],
            "xref_terms": list(AUTO_HUNTING_XREF_TERMS),
            "xref_hits": AUTO_HUNTING_XREF_HITS,
            "files_scanned": AUTO_HUNTING_XREF_FILES,
            "bytes_scanned": AUTO_HUNTING_XREF_BYTES,
        },
        "fields": fields,
        "candidate_columns": {key: note for key, note in AUTO_HUNTING_CANDIDATE_NOTES},
        "uninterpreted_columns": [],
        "not_interpreted": list(AUTO_HUNTING_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_tower_of_honor_info_csv(tower_of_honor_infos):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(TOWER_OF_HONOR_CSV_COLUMNS)
    for row in tower_of_honor_infos:
        writer.writerow([str(value) for value in row])
    return stream.getvalue()


def render_tower_of_honor_info_schema(tower_of_honor_infos, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in TOWER_OF_HONOR_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    anchor_rows = {}
    for name in sorted(TOWER_OF_HONOR_ANCHORS):
        anchor_rows[name] = dict((column, value) for column, value
                                 in zip(TOWER_OF_HONOR_CSV_COLUMNS,
                                        TOWER_OF_HONOR_ANCHORS[name]))
    schema = {
        "schema_version": 1,
        "scope": "tower of honor info rows from the fixed CN2025 client (LXJ-642)",
        "asset_path": TOWER_OF_HONOR_TABLE_PATH,
        "csv": "Assets/Data/TowerOfHonorInfo.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(TOWER_OF_HONOR_CSV_COLUMNS),
        "row_name": ("single-line sections use the section name (FLOOR_MAX, "
                     "PLAYER_MAX_PER_FLOOR, TIMES); multi-line sections use SECTION + '_' + "
                     "1-based ordinal"),
        "source_columns": TOWER_OF_HONOR_SOURCE_COLUMNS,
        "source_lines": TOWER_OF_HONOR_SOURCE_LINES,
        "source_format": {
            "line_ending": "CRLF",
            "trailing_newline": False,
            "field_separator": "tab",
            "columns_per_line": TOWER_OF_HONOR_SOURCE_COLUMNS,
            "encoding": TOWER_OF_HONOR_ENCODING,
            "decode_mode": TOWER_OF_HONOR_MODE,
            "directive_prefix": "*",
            "comment_prefix": "//",
            "comment_lines": list(TOWER_OF_HONOR_COMMENT_LINES),
            "blank_lines": list(TOWER_OF_HONOR_BLANK_LINES),
        },
        "rows": len(tower_of_honor_infos),
        "columns": len(TOWER_OF_HONOR_CSV_COLUMNS),
        "section_counts": dict((section, count) for section, count in stats["section_counts"]),
        "floor_slots": stats["floor_slots"],
        "rank_slots": stats["rank_slots"],
        "absent_sentinel": TOWER_OF_HONOR_ABSENT,
        "anchor_row_names": sorted(TOWER_OF_HONOR_ANCHORS),
        "anchor_rows": anchor_rows,
        "note": ("TowerOfHonorInfo.bin is a CMHFile version_base 20230131 record decoded with "
                 "aes-256-ecb-zero-key (13614 B -> 13592 B, strict CP949): 135 CRLF lines with "
                 "no trailing newline, 42 tab tokens per line; 8 '//' comment lines, 7 blank "
                 "lines and 120 '*' directive lines in 8 sections: FLOOR_MAX (1), "
                 "PLAYER_MAX_PER_FLOOR (1), TIMES (1), START_TIME (6), GROUP (3), REVIVAL_POINT "
                 "(8), RESULT_REWARD (50) and RANKING_REWARD (50). The CSV has 83 columns: "
                 "Name, Section, one column per directive token (Floor1..Floor20 = the 20 "
                 "GROUP floor slots, Rank1ItemId..Rank20Count = the 20 RANKING_REWARD pairs) "
                 "and -1 wherever a column does not apply to the row. Literal source zeros are "
                 "kept (unused GROUP tail slots, unranked reward pairs 0,0). Column names "
                 "follow the source comments literally; the runtime meaning and any consumer "
                 "are NOT proven and the table is not consumed by gameplay."),
        "cross_reference": {
            "note": ("ItemList.bin: the 5 distinct reward item ids 59233/59234/59235/59241/61868 "
                     "all exist (原石+4袋 / 原石+5袋 / 圣石+4袋 / 金蛋蛋袋 / 龙灵珠进化石碎片袋子). "
                     "Text scan of client + .scratch/lunaref_utf8 (5139 files, 628370016 B, "
                     "contents <= 8 MiB) for TowerOfHonor / TowerOfHonorInfo / TOWER_OF_HONOR / "
                     "towerofhonor / FLOOR_MAX / PLAYER_MAX_PER_FLOOR / REVIVAL_POINT / "
                     "RESULT_REWARD / RANKING_REWARD / START_TIME returned 0 hits; PreLoadData "
                     "does not list map 240/241/242; no consumer was found."),
            "reward_item_ids": stats["reward_item_ids"],
            "reward_item_names": stats["reward_item_names"],
            "reward_item_hits": "%d/%d" % (stats["reward_item_in_item_list"],
                                           len(stats["reward_item_ids"])),
            "xref_hits": TOWER_OF_HONOR_XREF_HITS,
            "files_scanned": TOWER_OF_HONOR_XREF_FILES,
            "bytes_scanned": TOWER_OF_HONOR_XREF_BYTES,
            "preload_absent_maps": list(TOWER_OF_HONOR_PRELOAD_ABSENT_MAPS),
        },
        "fields": fields,
        "candidate_columns": {key: note for key, note in TOWER_OF_HONOR_CANDIDATE_NOTES},
        "uninterpreted_columns": [],
        "not_interpreted": list(TOWER_OF_HONOR_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_titan_mix_list_csv(titan_mix_lists):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(TITAN_MIX_CSV_COLUMNS)
    for row in titan_mix_lists:
        writer.writerow([str(row[0])] + [str(value) for value in row])
    return stream.getvalue()


def render_titan_mix_list_schema(titan_mix_lists, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in TITAN_MIX_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    anchor_rows = {}
    for entry_id in sorted(TITAN_MIX_ANCHORS):
        values = (str(entry_id),) + TITAN_MIX_ANCHORS[entry_id]
        anchor_rows[str(entry_id)] = dict(zip(TITAN_MIX_CSV_COLUMNS, values))
    schema = {
        "schema_version": 1,
        "scope": "titan mix list rows from the fixed CN2025 client (LXJ-643)",
        "asset_path": TITAN_MIX_TABLE_PATH,
        "csv": "Assets/Data/TitanMixList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(TITAN_MIX_CSV_COLUMNS),
        "row_name": "decimal EntryId (1-based source line ordinal)",
        "source_columns": TITAN_MIX_SOURCE_COLUMNS,
        "emitted_source_columns": TITAN_MIX_EMITTED_SOURCE_COLUMNS,
        "trailing_empty_source_columns": list(TITAN_MIX_TRAILING_EMPTY_COLUMNS),
        "source_lines": TITAN_MIX_SOURCE_LINES,
        "source_format": {
            "line_ending": "CRLF",
            "trailing_newline": False,
            "field_separator": "tab",
            "columns_per_line": TITAN_MIX_SOURCE_COLUMNS,
            "encoding": TITAN_MIX_ENCODING,
            "decode_mode": TITAN_MIX_MODE,
        },
        "rows": len(titan_mix_lists),
        "columns": len(TITAN_MIX_CSV_COLUMNS),
        "base_ids_distinct": stats["base_ids_distinct"],
        "base_names_distinct": stats["base_names_distinct"],
        "result_ids_distinct": stats["result_ids_distinct"],
        "result_names_distinct": stats["result_names_distinct"],
        "base_count_histogram": dict((str(key), value) for key, value
                                     in stats["base_count_histogram"]),
        "value6_histogram": dict((str(key), value) for key, value
                                 in stats["value6_histogram"]),
        "value7_distinct": stats["value7_distinct"],
        "material_count_histogram": dict((str(key), value) for key, value
                                        in stats["material_count_histogram"]),
        "material_slot_nonempty": stats["slot_nonempty"],
        "material_slot_distinct_ids": stats["slot_distinct_ids"],
        "material_ids_distinct": stats["material_ids_distinct"],
        "duplicate_groups": stats["duplicate_groups"],
        "duplicate_rows": stats["duplicate_rows"],
        "duplicate_max": stats["duplicate_max"],
        "empty_integer_normalized_to": 0,
        "empty_name_normalized_to": "",
        "anchor_row_names": [str(entry_id) for entry_id in sorted(TITAN_MIX_ANCHORS)],
        "anchor_rows": anchor_rows,
        "note": ("TitanMixList.bin is a CMHFile version_base 20040308 record decoded with mode "
                 "simple (235981 B -> 235967 B, strict CP949): 1404 CRLF lines x 27 tab tokens "
                 "with no trailing newline, no header, comment or blank line. Columns 0..20 are "
                 "emitted: the CSV has 23 columns (Name and EntryId plus the 21 source tokens); "
                 "columns 21..26 are empty on all 1404 rows and are not emitted. An empty "
                 "material triple (id, name, qty all empty) is normalized to 0, '', 0; an empty "
                 "integer cell is normalized to 0 and an empty name to ''. EntryId = 1-based "
                 "source line ordinal 1..1404; the file has 40 exact duplicate row groups (128 "
                 "rows, max 6) and no unique key. Column names are candidate labels; the runtime "
                 "meaning and any consumer are NOT proven and the table is not consumed by "
                 "gameplay."),
        "cross_reference": {
            "note": ("ItemList.bin distinct-id hits: BaseItemId 135/774, ResultItemId 80/881, "
                     "Material1Id 20/21 (64414 absent), Material2Id 19/19, Material3Id 8/10 "
                     "(64415 and 64416 absent), Material4Id 0/2. Text scan of client + "
                     ".scratch/lunaref_utf8 (5139 files, 628370016 B, contents <= 8 MiB) for "
                     "TitanMixList / TitanMix / titanmix / TITANMIX returned 0 hits; the UI "
                     "text TITANMIX_DLG names a titan-mix window but gives no field semantics; "
                     "no consumer was found."),
            "base_item_ids_hits": "%d/%d" % tuple(stats["base_item_hits"]),
            "result_item_ids_hits": "%d/%d" % tuple(stats["result_item_hits"]),
            "material_1_ids_hits": "%d/%d" % tuple(stats["material_slot_hits"][0]),
            "material_2_ids_hits": "%d/%d" % tuple(stats["material_slot_hits"][1]),
            "material_3_ids_hits": "%d/%d" % tuple(stats["material_slot_hits"][2]),
            "material_4_ids_hits": "%d/%d" % tuple(stats["material_slot_hits"][3]),
            "xref_hits": TITAN_MIX_XREF_HITS,
            "files_scanned": TITAN_MIX_XREF_FILES,
            "bytes_scanned": TITAN_MIX_XREF_BYTES,
        },
        "fields": fields,
        "candidate_columns": {key: note for key, note in TITAN_MIX_CANDIDATE_NOTES},
        "uninterpreted_columns": list(range(0, 21)),
        "not_interpreted": list(TITAN_MIX_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_item_mix_list_csv(item_mix_lists):
    stream = io.StringIO()
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(ITEM_MIX_CSV_COLUMNS)
    for row in item_mix_lists:
        writer.writerow([str(row[0])] + [str(value) for value in row])
    return stream.getvalue()


def render_item_mix_list_schema(item_mix_lists, provenance, csv_text, stats):
    fields = {}
    for field, column, evidence, note in ITEM_MIX_FIELDS:
        fields[field] = {"column": column, "evidence": evidence, "note": note}
    anchor_rows = {}
    for entry_id in sorted(ITEM_MIX_ANCHORS):
        values = (str(entry_id),) + ITEM_MIX_ANCHORS[entry_id]
        anchor_rows[str(entry_id)] = dict(zip(ITEM_MIX_CSV_COLUMNS, values))
    schema = {
        "schema_version": 1,
        "scope": "item mix list rows from the fixed CN2025 client (LXJ-644)",
        "asset_path": ITEM_MIX_TABLE_PATH,
        "csv": "Assets/Data/ItemMixList.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "csv_columns": list(ITEM_MIX_CSV_COLUMNS),
        "row_name": "decimal EntryId (1-based source line ordinal)",
        "source_columns": ITEM_MIX_SOURCE_COLUMNS,
        "emitted_source_columns": ITEM_MIX_EMITTED_SOURCE_COLUMNS,
        "source_lines": ITEM_MIX_SOURCE_LINES,
        "source_format": {
            "line_ending": "CRLF",
            "trailing_newline": False,
            "field_separator": "tab",
            "columns_per_line": ITEM_MIX_SOURCE_COLUMNS,
            "encoding": ITEM_MIX_ENCODING,
        },
        "rows": len(item_mix_lists),
        "columns": len(ITEM_MIX_CSV_COLUMNS),
        "base_ids_distinct": stats["base_ids_distinct"],
        "base_names_distinct": stats["base_names_distinct"],
        "result_ids_distinct": stats["result_ids_distinct"],
        "result_names_distinct": stats["result_names_distinct"],
        "flag1_histogram": dict((str(key), value) for key, value
                                in stats["flag1_histogram"]),
        "base_count_histogram": dict((str(key), value) for key, value
                                     in stats["base_count_histogram"]),
        "result_count_histogram": dict((str(key), value) for key, value
                                       in stats["result_count_histogram"]),
        "value7_distinct": stats["value7_distinct"],
        "value8_histogram": dict((str(key), value) for key, value
                                 in stats["value8_histogram"]),
        "material_count_histogram": dict((str(key), value) for key, value
                                         in stats["material_count_histogram"]),
        "material_slot_nonempty": stats["slot_nonempty"],
        "material_slot_distinct_ids": stats["slot_distinct_ids"],
        "material_slot_distinct_names": stats["slot_distinct_names"],
        "material_slot_distinct_qtys": stats["slot_distinct_qtys"],
        "material_ids_distinct": stats["material_ids_distinct"],
        "empty_integer_normalized_to": 0,
        "empty_name_normalized_to": "",
        "anchor_row_names": [str(entry_id) for entry_id in sorted(ITEM_MIX_ANCHORS)],
        "anchor_rows": anchor_rows,
        "note": ("ItemMixList.bin is a CMHFile version_base 20230131 record decoded with "
                 "aes-256-ecb-zero-key (6143086 B -> 6143069 B, strict CP949): 65312 CRLF "
                 "lines x 28 tab tokens with no trailing newline, no header, comment or blank "
                 "line. All 28 source tokens are emitted: the CSV has 30 columns (Name and "
                 "EntryId plus the 28 source tokens). An empty material triple (id, name, qty "
                 "all empty) is normalized to 0, '', 0; an empty integer cell is normalized "
                 "to 0 and an empty name to ''. EntryId = 1-based source line ordinal "
                 "1..65312; BaseItemId is non-monotonic and there is no unique key. Column "
                 "names are candidate labels; the runtime meaning and any consumer are NOT "
                 "proven and the table is not consumed by gameplay."),
        "cross_reference": {
            "note": ("ItemList.bin distinct-id hits: BaseItemId 13752/13752, ResultItemId "
                     "13455/13455, Material1Id 11693/11693, Material2Id 80/80, Material3Id "
                     "31/31, Material4Id 17/17, Material5Id 8/8, Material6Id 5/5. Text scan "
                     "of client + .scratch/lunaref_utf8 (5139 files, 628370016 B, contents "
                     "<= 8 MiB) for ItemMixList / ItemMix / itemmix / ITEMMIX returned 0 "
                     "hits; no consumer was found."),
            "base_item_ids_hits": "%d/%d" % tuple(stats["base_item_hits"]),
            "result_item_ids_hits": "%d/%d" % tuple(stats["result_item_hits"]),
            "material_1_ids_hits": "%d/%d" % tuple(stats["material_slot_hits"][0]),
            "material_2_ids_hits": "%d/%d" % tuple(stats["material_slot_hits"][1]),
            "material_3_ids_hits": "%d/%d" % tuple(stats["material_slot_hits"][2]),
            "material_4_ids_hits": "%d/%d" % tuple(stats["material_slot_hits"][3]),
            "material_5_ids_hits": "%d/%d" % tuple(stats["material_slot_hits"][4]),
            "material_6_ids_hits": "%d/%d" % tuple(stats["material_slot_hits"][5]),
            "xref_hits": ITEM_MIX_XREF_HITS,
            "files_scanned": ITEM_MIX_XREF_FILES,
            "bytes_scanned": ITEM_MIX_XREF_BYTES,
        },
        "fields": fields,
        "candidate_columns": dict((key, note) for key, note in ITEM_MIX_CANDIDATE_NOTES),
        "uninterpreted_columns": list(range(0, ITEM_MIX_EMITTED_SOURCE_COLUMNS)),
        "not_interpreted": list(ITEM_MIX_NOT_INTERPRETED),
        "provenance": provenance,
    }
    return json.dumps(schema, ensure_ascii=True, indent=1, sort_keys=True) + "\n"


def render_manifest(rows, provenance, csv_text, inventory, items, item_provenance,
                    item_csv_text, item_schema_text, monsters, monster_provenance,
                    monster_csv_text, monster_schema_text, maps, map_provenance,
                    map_csv_text, map_schema_text, skills, skill_provenance,
                    skill_csv_text, skill_schema_text, preloads, preload_provenance,
                    preload_csv_text, preload_schema_text, job_skill_lists,
                    job_skill_provenance, job_skill_csv_text, job_skill_schema_text,
                    titan_rules, titan_rule_provenance, titan_rule_csv_text,
                    titan_rule_schema_text, item_rare_options, item_rare_provenance,
                    item_rare_csv_text, item_rare_schema_text, skill_tree_pairs,
                    skill_tree_provenance, skill_tree_csv_text, skill_tree_schema_text,
                    deal_cash_items, deal_cash_provenance, deal_cash_csv_text,
                    deal_cash_schema_text, titan_upgrades, titan_upgrade_provenance,
                    titan_upgrade_csv_text, titan_upgrade_schema_text, titan_parts_kinds,
                    titan_parts_kind_provenance, titan_parts_kind_csv_text,
                    titan_parts_kind_schema_text, skill_option_lists,
                    skill_option_list_provenance, skill_option_list_csv_text,
                    skill_option_list_schema_text, item_breaks, item_break_provenance,
                    item_break_csv_text, item_break_schema_text, item_reinforce_lists,
                    item_reinforce_list_provenance, item_reinforce_list_csv_text,
                    item_reinforce_list_schema_text, pet_buff_lists,
                    pet_buff_list_provenance, pet_buff_list_csv_text,
                    pet_buff_list_schema_text, guild_point_plus_time_lists,
                    guild_point_plus_time_provenance, guild_point_plus_time_csv_text,
                    guild_point_plus_time_schema_text, jobskills, jobskill_provenance,
                    jobskill_csv_text, jobskill_schema_text, unique_item_mixes,
                    unique_item_mix_provenance, unique_item_mix_csv_text,
                    unique_item_mix_schema_text, unique_item_options,
                    unique_item_option_provenance, unique_item_option_csv_text,
                    unique_item_option_schema_text, skill_area_lists,
                    skill_area_list_provenance, skill_area_list_csv_text,
                    skill_area_list_schema_text, guild_levels, guild_level_provenance,
                    guild_level_csv_text, guild_level_schema_text, quest_regens,
                    quest_regen_provenance, quest_regen_csv_text, quest_regen_schema_text,
                    ins_dg_ranks, ins_dg_rank_provenance, ins_dg_rank_csv_text,
                    ins_dg_rank_schema_text, full_moon_rates, full_moon_rate_provenance,
                    full_moon_rate_csv_text, full_moon_rate_schema_text,
                    siege_war_map_infos, siege_war_map_info_provenance,
                    siege_war_map_info_csv_text, siege_war_map_info_schema_text,
                    suryun_monsters, suryun_monster_provenance, suryun_monster_csv_text,
                    suryun_monster_schema_text, suryun_level_changes,
                    suryun_level_change_provenance, suryun_level_change_csv_text,
                    suryun_level_change_schema_text, pet_merge_lists,
                    pet_merge_list_provenance, pet_merge_list_csv_text,
                    pet_merge_list_schema_text, pet_lists, pet_list_provenance,
                    pet_list_csv_text, pet_list_schema_text, avatar_equips,
                    avatar_equip_provenance, avatar_equip_csv_text,
                    avatar_equip_schema_text, tactic_start_infos,
                    tactic_start_info_provenance, tactic_start_info_csv_text,
                    tactic_start_info_schema_text, titan_lists, titan_list_provenance,
                    titan_list_csv_text, titan_list_schema_text, auto_hunting_infos,
                    auto_hunting_info_provenance, auto_hunting_info_csv_text,
                    auto_hunting_info_schema_text, tower_of_honor_infos,
                    tower_of_honor_info_provenance, tower_of_honor_info_csv_text,
                    tower_of_honor_info_schema_text, titan_mix_lists,
                    titan_mix_list_provenance, titan_mix_list_csv_text,
                    titan_mix_list_schema_text, item_mix_lists,
                    item_mix_list_provenance, item_mix_list_csv_text,
                    item_mix_list_schema_text, flag_npc_infos,
                    flag_npc_info_provenance, flag_npc_info_csv_text,
                    flag_npc_info_schema_text, pet_speech_lists,
                    pet_speech_list_provenance, pet_speech_list_csv_text,
                    pet_speech_list_schema_text, mod_list_m, mod_list_m_provenance,
                    mod_list_m_csv_text, mod_list_m_schema_text, mod_list_w,
                    mod_list_w_provenance, mod_list_w_csv_text, mod_list_w_schema_text,
                    mod_list_t, mod_list_t_provenance, mod_list_t_csv_text,
                    mod_list_t_schema_text, char_make_lists, physique_hair_list,
                    physique_hair_list_provenance, physique_hair_list_csv_text,
                    physique_hair_list_schema_text, chx_lists, titan_break_list,
                    titan_break_list_provenance, titan_break_list_csv_text,
                    titan_break_list_schema_text, plus_item_effects,
                    plus_item_effect_provenance, plus_item_effect_csv_text,
                    plus_item_effect_schema_text, avatar_item_exceptions,
                    avatar_item_exception_provenance, avatar_item_exception_csv_text,
                    avatar_item_exception_schema_text, smonster_lists,
                    smonster_list_provenance, smonster_list_csv_text,
                    smonster_list_schema_text):
    return {
        "schema_version": 1,
        "scope": ("level experience curve (LXJ-607), item catalog (LXJ-608), monster catalog "
                  "(LXJ-609), per-map monster info (LXJ-610), skill catalog (LXJ-611), "
                  "per-map preload monster lists (LXJ-612) and job skill keyword groups "
                  "(LXJ-613), titan rules (LXJ-614) and item rare option min/max matrices "
                  "(LXJ-615), skill tree base/true pairs (LXJ-616), cash shop items "
                  "(LXJ-617), titan upgrade chains (LXJ-618), titan part kinds (LXJ-619) and "
                  "skill option list rows (LXJ-620), item break rows (LXJ-621) and item "
                  "reinforce list rows (LXJ-622), pet buff list rows (LXJ-623) and guild point "
                  "plus time list rows (LXJ-624), job skill rows (LXJ-625) and unique item mix "
                  "rows (LXJ-626) and unique item option list rows (LXJ-627) from the fixed "
                  "CN2025 client, skill area list rows (LXJ-628), guild level rows (LXJ-629) "
                  "and quest regen rows (LXJ-630), instant dungeon rank standard rows (LXJ-631) "
                  "and full moon rate rows (LXJ-632) and siege war map info rows (LXJ-633) "
                  "and suryun monster rows (LXJ-634) and suryun level change rows (LXJ-635) "
                  "and pet merge list rows (LXJ-636), pet list rows (LXJ-637), avatar equip rows "
                  "(LXJ-638), tactic start info rows (LXJ-639), titan list rows (LXJ-640) and "
                  "auto hunting info rows (LXJ-641), tower of honor info rows (LXJ-642), "
                  "titan mix list rows (LXJ-643), item mix list rows (LXJ-644), flag npc "
                  "info rows (LXJ-645), pet speech list rows (LXJ-646), mod list "
                  "M/W/T rows (LXJ-647), char-make face/hair model lists (LXJ-648) and "
                  "physique hair list rows (LXJ-648), item/npc chx lists (LXJ-649), "
                  "titan break list rows (LXJ-649), plus item effect rows (LXJ-650), "
                  "avatar item exception rows (LXJ-650) and smonster list rows "
                  "(LXJ-650)"),
        "asset_path": TABLE_PATH,
        "csv": "Assets/Data/LevelExp.csv",
        "csv_sha256": sha256_bytes(csv_text.encode("utf-8")),
        "columns": list(LEVEL_EXP_COLUMNS),
        "rows": len(rows),
        "level_min": rows[0][0],
        "level_max": rows[-1][0],
        "exp_min": rows[0][1],
        "exp_max": rows[-1][1],
        "note": ("ExpRequired is the client's literal characterExpPoint value for that level; "
                 "the game reads levels 1..LevelCap(60). int64 because rows 91..100 exceed int32."),
        "provenance": provenance,
        "items": {
            "asset_path": ITEM_TABLE_PATH,
            "csv": "Assets/Data/Item.csv",
            "csv_sha256": sha256_bytes(item_csv_text.encode("utf-8")),
            "schema": "Assets/Data/item_schema.json",
            "schema_sha256": sha256_bytes(item_schema_text.encode("utf-8")),
            "columns": list(ITEM_CSV_COLUMNS),
            "rows": len(items),
            "item_id_min": min(item[0] for item in items),
            "item_id_max": max(item[0] for item in items),
            "note": ("DisplayName/Part3DType/ModelIndex/LegacyModelIndex/TypeCode/BuyPrice/SellPrice "
                     "are the client's literal ItemList columns 1/30/32/3/4/5/6; other columns and "
                     "the suspected stat columns (13/14/15/33/34/46) are NOT interpreted."),
            "provenance": item_provenance,
        },
        "monsters": {
            "asset_path": MONSTER_TABLE_PATH,
            "csv": "Assets/Data/Monster.csv",
            "csv_sha256": sha256_bytes(monster_csv_text.encode("utf-8")),
            "schema": "Assets/Data/monster_schema.json",
            "schema_sha256": sha256_bytes(monster_schema_text.encode("utf-8")),
            "columns": list(MONSTER_CSV_COLUMNS),
            "rows": len(monsters),
            "monster_id_min": min(item[0] for item in monsters),
            "monster_id_max": max(item[0] for item in monsters),
            "note": ("DisplayName/ChxName/Skill1/Skill2/HitEffect/Die2Effect/DieEffect are the "
                     "client's literal MonsterList columns 1/6/44/45/27/28/29; the other 71 "
                     "columns (including the candidate level column 3 and stat-like columns "
                     "11/12/15/16/18-23) are NOT interpreted."),
            "provenance": monster_provenance,
        },
        "monster_in_map": {
            "asset_path": IN_MAP_TABLE_PATH,
            "csv": "Assets/Data/MonsterInMap.csv",
            "csv_sha256": sha256_bytes(map_csv_text.encode("utf-8")),
            "schema": "Assets/Data/monster_in_map_schema.json",
            "schema_sha256": sha256_bytes(map_schema_text.encode("utf-8")),
            "columns": list(IN_MAP_CSV_COLUMNS),
            "rows": len(maps),
            "map_id_min": min(item[0] for item in maps),
            "map_id_max": max(item[0] for item in maps),
            "note": ("MapId/MapName are the client's literal MonsterInfoInMap tab fields 0/1 "
                     "(CP949); RangeMin/RangeMax are the two space-separated integers of tab "
                     "field 2, INFERRED candidate monster level range, NOT consumed by gameplay."),
            "provenance": map_provenance,
        },
        "skills": {
            "asset_path": SKILL_TABLE_PATH,
            "csv": "Assets/Data/Skill.csv",
            "csv_sha256": sha256_bytes(skill_csv_text.encode("utf-8")),
            "schema": "Assets/Data/skill_schema.json",
            "schema_sha256": sha256_bytes(skill_schema_text.encode("utf-8")),
            "columns": list(SKILL_CSV_COLUMNS),
            "rows": len(skills),
            "skill_id_min": min(item[0] for item in skills),
            "skill_id_max": max(item[0] for item in skills),
            "note": ("SkillId/DisplayName/EffectScript1-3 are the client's literal SkillList "
                     "columns 0/1/24/25/28; the other 146 columns (including the candidate level "
                     "column 3 and the growth blocks after 69/82/95/108/121/134) are NOT "
                     "interpreted."),
            "provenance": skill_provenance,
        },
        "preload": {
            "asset_path": PRELOAD_TABLE_PATH,
            "csv": "Assets/Data/PreLoad.csv",
            "csv_sha256": sha256_bytes(preload_csv_text.encode("utf-8")),
            "schema": "Assets/Data/preload_schema.json",
            "schema_sha256": sha256_bytes(preload_schema_text.encode("utf-8")),
            "columns": list(PRELOAD_CSV_COLUMNS),
            "rows": len(preloads),
            "map_id_min": min(item[0] for item in preloads),
            "map_id_max": max(item[0] for item in preloads),
            "note": ("MapId/MonsterCount/MonsterIds are the client's #MAPNUM lines of "
                     "Client/PreLoadData.bin (monster ids preloaded for that map, not a spawn "
                     "table); #MAPEFFECT and #EFFECT are recorded in the schema ledger only."),
            "provenance": preload_provenance,
        },
        "job_skill_list": {
            "asset_path": JOB_SKILL_TABLE_PATH,
            "csv": "Assets/Data/JobSkillList.csv",
            "csv_sha256": sha256_bytes(job_skill_csv_text.encode("utf-8")),
            "schema": "Assets/Data/job_skill_list_schema.json",
            "schema_sha256": sha256_bytes(job_skill_schema_text.encode("utf-8")),
            "columns": list(JOB_SKILL_CSV_COLUMNS),
            "rows": len(job_skill_lists),
            "keywords": [keyword for keyword, _, _ in job_skill_lists],
            "skill_id_total": sum(count for _, count, _ in job_skill_lists),
            "note": ("Keyword/SkillCount/SkillIds are the client's literal JobSkillList.bin lines "
                     "(#HWAKUNG / #GEUKMA, 42 skill ids each, 84/84 resolve in SkillList); "
                     "the keyword meaning is NOT interpreted and the table is not consumed by "
                     "gameplay."),
            "provenance": job_skill_provenance,
        },
        "titan_rule": {
            "asset_path": TITAN_RULE_TABLE_PATH,
            "csv": "Assets/Data/TitanRule.csv",
            "csv_sha256": sha256_bytes(titan_rule_csv_text.encode("utf-8")),
            "schema": "Assets/Data/titan_rule_schema.json",
            "schema_sha256": sha256_bytes(titan_rule_schema_text.encode("utf-8")),
            "columns": list(TITAN_RULE_CSV_COLUMNS),
            "rows": len(titan_rules),
            "rule_names": [name for name, _ in titan_rules],
            "value_min": min(value for _, value in titan_rules),
            "value_max": max(value for _, value in titan_rules),
            "note": ("RuleName/Value are the client's literal TitanRule.bin lines "
                     "(#NAME<TAB>integer, 14 rows, values 5..600000); the rule meaning and "
                     "unit are NOT interpreted and the table is not consumed by gameplay."),
            "provenance": titan_rule_provenance,
        },
        "item_rare_option_info": {
            "asset_path": ITEM_RARE_TABLE_PATH,
            "csv": "Assets/Data/ItemRareOptionInfo.csv",
            "csv_sha256": sha256_bytes(item_rare_csv_text.encode("utf-8")),
            "schema": "Assets/Data/item_rare_option_info_schema.json",
            "schema_sha256": sha256_bytes(item_rare_schema_text.encode("utf-8")),
            "columns": list(ITEM_RARE_CSV_COLUMNS),
            "rows": len(item_rare_options),
            "kind_names": [kind for kind, _, _ in item_rare_options],
            "sections": list(ITEM_RARE_SECTIONS),
            "stat_names": list(ITEM_RARE_STAT_TOKENS),
            "value_total": sum(len(values) for _, _, values in item_rare_options),
            "value_min": min(value for _, _, values in item_rare_options for value in values),
            "value_max": max(value for _, _, values in item_rare_options for value in values),
            "note": ("Kind/Section + 19 Min/Max pairs are the client's literal "
                     "Item_RareOptionInfo.bin matrix (14 #KIND rows x 39 tab columns, strict "
                     "UTF-8); the stat meanings, units and any consumer are NOT proven and the "
                     "table is not consumed by gameplay."),
            "provenance": item_rare_provenance,
        },
        "skill_tree": {
            "asset_path": SKILL_TREE_TABLE_PATH,
            "csv": "Assets/Data/SkillTree.csv",
            "csv_sha256": sha256_bytes(skill_tree_csv_text.encode("utf-8")),
            "schema": "Assets/Data/skill_tree_schema.json",
            "schema_sha256": sha256_bytes(skill_tree_schema_text.encode("utf-8")),
            "columns": list(SKILL_TREE_CSV_COLUMNS),
            "rows": len(skill_tree_pairs),
            "tree_names": [name for name, _, _ in skill_tree_pairs],
            "skill_id_min": min(row[1] for row in skill_tree_pairs),
            "skill_id_max": max(row[1] for row in skill_tree_pairs),
            "true_skill_id_min": min(row[2] for row in skill_tree_pairs),
            "true_skill_id_max": max(row[2] for row in skill_tree_pairs),
            "note": ("TreeName/SkillId/TrueSkillId are the client's literal skillTree.bin columns "
                     "0/1/2 (CP949 korean tree name, 30 rows x 6 tab fields, trailing 3 fields are "
                     "always 0); every row pairs a skill with its true variant: SkillList "
                     "DisplayName(TrueSkillId) == U+771F + DisplayName(SkillId) for 30/30; the "
                     "tree name meaning is NOT interpreted and the table is not consumed by "
                     "gameplay."),
            "provenance": skill_tree_provenance,
        },
        "deal_cash_item": {
            "asset_path": DEAL_CASH_TABLE_PATH,
            "csv": "Assets/Data/DealCashItem.csv",
            "csv_sha256": sha256_bytes(deal_cash_csv_text.encode("utf-8")),
            "schema": "Assets/Data/deal_cash_item_schema.json",
            "schema_sha256": sha256_bytes(deal_cash_schema_text.encode("utf-8")),
            "columns": list(DEAL_CASH_CSV_COLUMNS),
            "rows": len(deal_cash_items),
            "tab_names": list(DEAL_CASH_TAB_NAMES),
            "tab_rows": list(DEAL_CASH_TAB_ROWS),
            "cash_id_min": min(row[0] for row in deal_cash_items),
            "cash_id_max": max(row[0] for row in deal_cash_items),
            "item_refs_resolved": sum(1 for row in deal_cash_items
                                      if row[4] in set(item[0] for item in items)),
            "note": ("CashId/TabIndex/TabName/Pos/ItemIdx/Count/NameLine1/NameLine2/CashPrice/"
                     "CouponPrice/OriginalPrice/BuyRight/LimitKind/LimitCount are the client's "
                     "literal DealCashItem_N.bin fields (GBK, 402 lines, 11 #TAB blocks, 368 "
                     "#CASHITEM rows; row name = CashID); every ItemIdx resolves in DT_Item; "
                     "the runtime semantics of Pos/BuyRight/LimitKind are NOT interpreted and "
                     "the table is not consumed by gameplay."),
            "provenance": deal_cash_provenance,
        },
        "titan_upgrade_info": {
            "asset_path": TITAN_UPGRADE_TABLE_PATH,
            "csv": "Assets/Data/TitanUpgradeInfo.csv",
            "csv_sha256": sha256_bytes(titan_upgrade_csv_text.encode("utf-8")),
            "schema": "Assets/Data/titan_upgrade_info_schema.json",
            "schema_sha256": sha256_bytes(titan_upgrade_schema_text.encode("utf-8")),
            "columns": list(TITAN_UPGRADE_CSV_COLUMNS),
            "rows": len(titan_upgrades),
            "upgrade_id_min": min(row[0] for row in titan_upgrades),
            "upgrade_id_max": max(row[0] for row in titan_upgrades),
            "chains": len(TITAN_UPGRADE_ROOTS),
            "note": ("UpgradeId/NextItemId/UpgradeCost/MaterialCount/Material1..4Id/Qty are the "
                     "client's literal TitanUpgradeInfo.bin 12 tab fields (strict UTF-8, 55 rows, "
                     "no header); NextItemId==0 marks the 20 terminal rows; the 55 rows form 20 "
                     "chains (15 of length 3, 5 of length 2) whose roots equal the 20 distinct "
                     "third-column ids of TitanPartsKind.bin; all 8 material ids (64220..64227) "
                     "resolve in DT_Item; the column semantics and any consumer are NOT proven "
                     "and the table is not consumed by gameplay."),
            "provenance": titan_upgrade_provenance,
        },
        "titan_parts_kind": {
            "asset_path": TITAN_PARTS_KIND_TABLE_PATH,
            "csv": "Assets/Data/TitanPartsKind.csv",
            "csv_sha256": sha256_bytes(titan_parts_kind_csv_text.encode("utf-8")),
            "schema": "Assets/Data/titan_parts_kind_schema.json",
            "schema_sha256": sha256_bytes(titan_parts_kind_schema_text.encode("utf-8")),
            "columns": list(TITAN_PARTS_KIND_CSV_COLUMNS),
            "rows": len(titan_parts_kinds),
            "item_id_min": min(row[0] for row in titan_parts_kinds),
            "item_id_max": max(row[0] for row in titan_parts_kinds),
            "roots": len(TITAN_UPGRADE_ROOTS),
            "groups": "17x4 + 3x8",
            "note": ("ItemId/Kind/UpgradeRootId are the client's literal TitanPartsKind.bin 3 "
                     "tab fields (strict UTF-8, 92 rows, no header; row name = decimal ItemId); "
                     "ItemId 60001..64079 distinct ascending and 92/92 resolve in DT_Item; Kind "
                     "0..3 on 23 rows each; UpgradeRootId is one of the 20 chain roots of "
                     "TitanUpgradeInfo.bin (17 groups of 4 rows, 3 groups of 8: 55916, 64362, "
                     "64365) and 92/92 values are DT_TitanUpgradeInfo UpgradeId values; the "
                     "column semantics and any consumer are NOT proven and the table is not "
                     "consumed by gameplay."),
            "provenance": titan_parts_kind_provenance,
        },
        "skill_option_list": {
            "asset_path": SKILL_OPTION_TABLE_PATH,
            "csv": "Assets/Data/SkillOptionList.csv",
            "csv_sha256": sha256_bytes(skill_option_list_csv_text.encode("utf-8")),
            "schema": "Assets/Data/skill_option_list_schema.json",
            "schema_sha256": sha256_bytes(skill_option_list_schema_text.encode("utf-8")),
            "columns": list(SKILL_OPTION_CSV_COLUMNS),
            "rows": len(skill_option_lists),
            "option_id_min": min(row[0] for row in skill_option_lists),
            "option_id_max": max(row[0] for row in skill_option_lists),
            "option_skill_id_min": min(row[4] for row in skill_option_lists),
            "option_skill_id_max": max(row[4] for row in skill_option_lists),
            "groups": 9,
            "note": ("OptionId/Tier/GroupId/Level/OptionSkillId and the 4 (Attr, Value) pairs "
                     "are the client's literal SkillOptionList.bin 21 tab fields (strict UTF-8, "
                     "27 rows, no header; row name = decimal OptionId); OptionId 1..27 and "
                     "OptionSkillId 10800..10826 are consecutive; (Tier, GroupId) has 9 groups "
                     "of 3 rows with Level 1,2,3; zero pairs are strictly at the tail; Attr "
                     "codes 1..10 on 90 non-zero pairs; OptionSkillId 10800..10812 are also "
                     "SkillList SkillId rows and SkillList column 149 references them from "
                     "SkillId 800..812; the column semantics and any consumer are NOT proven "
                     "and the table is not consumed by gameplay."),
            "provenance": skill_option_list_provenance,
        },
        "item_break": {
            "asset_path": ITEM_BREAK_TABLE_PATH,
            "csv": "Assets/Data/ItemBreak.csv",
            "csv_sha256": sha256_bytes(item_break_csv_text.encode("utf-8")),
            "schema": "Assets/Data/item_break_schema.json",
            "schema_sha256": sha256_bytes(item_break_schema_text.encode("utf-8")),
            "columns": list(ITEM_BREAK_CSV_COLUMNS),
            "rows": len(item_breaks),
            "item_id_min": min(row[0] for row in item_breaks),
            "item_id_max": max(row[0] for row in item_breaks),
            "amount_min": min(row[2] for row in item_breaks),
            "amount_max": max(row[2] for row in item_breaks),
            "target_item_id_min": min(row[3] for row in item_breaks),
            "target_item_id_max": max(row[3] for row in item_breaks),
            "note": ("ItemId/Kind/Amount/TargetItemId/TargetAmount are the client's literal "
                     "itembreak.bin 5 tab fields (strict UTF-8, 204 rows, no header; row name = "
                     "decimal ItemId); ItemId 40003..61865 distinct (not sorted), Kind is 1 on "
                     "all rows, TargetAmount equals Amount on all rows, 38 distinct "
                     "TargetItemId values 40001..51510 all resolve in DT_Item, 30 of them are "
                     "also ItemId rows and 8 are not; the column semantics and any consumer are "
                     "NOT proven and the table is not consumed by gameplay."),
            "provenance": item_break_provenance,
        },
        "item_reinforce_list": {
            "asset_path": ITEM_REINFORCE_LIST_TABLE_PATH,
            "csv": "Assets/Data/ItemReinforceList.csv",
            "csv_sha256": sha256_bytes(item_reinforce_list_csv_text.encode("utf-8")),
            "schema": "Assets/Data/item_reinforce_list_schema.json",
            "schema_sha256": sha256_bytes(item_reinforce_list_schema_text.encode("utf-8")),
            "columns": list(ITEM_REINFORCE_LIST_CSV_COLUMNS),
            "rows": len(item_reinforce_lists),
            "item_id_min": min(row[0] for row in item_reinforce_lists),
            "item_id_max": max(row[0] for row in item_reinforce_lists),
            "code_min": min(row[1] for row in item_reinforce_lists),
            "code_max": max(row[1] for row in item_reinforce_lists),
            "note": ("ItemId/Code/Value1/Value2 are the client's literal itemReinforceList.bin 4 "
                     "tab fields (strict UTF-8, 40 rows, no header; row name = decimal ItemId); "
                     "ItemId 50000..50069 in two runs (50000..50019 and 50050..50069) and 40/40 "
                     "resolve in DT_Item; Code is 1..20 twice each; Value1 and Value2 are "
                     "decimal literals (trailing source space stripped); the column semantics and "
                     "any consumer are NOT proven and the table is not consumed by gameplay."),
            "provenance": item_reinforce_list_provenance,
        },
        "pet_buff_list": {
            "asset_path": PET_BUFF_LIST_TABLE_PATH,
            "csv": "Assets/Data/PetBuffList.csv",
            "csv_sha256": sha256_bytes(pet_buff_list_csv_text.encode("utf-8")),
            "schema": "Assets/Data/pet_buff_list_schema.json",
            "schema_sha256": sha256_bytes(pet_buff_list_schema_text.encode("utf-8")),
            "columns": list(PET_BUFF_LIST_CSV_COLUMNS),
            "rows": len(pet_buff_lists),
            "entry_id_min": min(row[0] for row in pet_buff_lists),
            "entry_id_max": max(row[0] for row in pet_buff_lists),
            "group_id_min": min(row[2] for row in pet_buff_lists),
            "group_id_max": max(row[2] for row in pet_buff_lists),
            "value1_min": min(row[3] for row in pet_buff_lists),
            "value1_max": max(row[3] for row in pet_buff_lists),
            "value2_min": min(row[4] for row in pet_buff_lists),
            "value2_max": max(row[4] for row in pet_buff_lists),
            "note": ("EntryId/EntryIdCopy/GroupId/Value1/Value2/Flag are the client's literal "
                     "PetBuffList.bin 6 tab fields (strict UTF-8, 565 lines = count header 564 "
                     "+ 5 empty fields then 564 data rows; row name = decimal EntryId); EntryId "
                     "is 1..564 unique ascending, EntryIdCopy equals EntryId on all rows, "
                     "GroupId has 31 distinct values 1..29,32,33, Value1 has 25 distinct values "
                     "3..100, Value2 has 100 distinct values 2..140 and Flag is 0 on all rows; "
                     "the column semantics and any consumer are NOT proven and the table is "
                     "not consumed by gameplay."),
            "provenance": pet_buff_list_provenance,
        },
        "guild_point_plus_time_list": {
            "asset_path": GUILD_POINT_PLUS_TIME_TABLE_PATH,
            "csv": "Assets/Data/GuildPointPlusTimeList.csv",
            "csv_sha256": sha256_bytes(guild_point_plus_time_csv_text.encode("utf-8")),
            "schema": "Assets/Data/guild_point_plus_time_list_schema.json",
            "schema_sha256": sha256_bytes(guild_point_plus_time_schema_text.encode("utf-8")),
            "columns": list(GUILD_POINT_PLUS_TIME_CSV_COLUMNS),
            "rows": len(guild_point_plus_time_lists),
            "entry_id_min": min(row[0] for row in guild_point_plus_time_lists),
            "entry_id_max": max(row[0] for row in guild_point_plus_time_lists),
            "kind_min": min(row[1] for row in guild_point_plus_time_lists),
            "kind_max": max(row[1] for row in guild_point_plus_time_lists),
            "value1_value": GUILD_POINT_PLUS_TIME_VALUE1,
            "value2_values": sorted(set(row[4] for row in guild_point_plus_time_lists)),
            "value3_values": sorted(set(row[5] for row in guild_point_plus_time_lists)),
            "note": ("EntryId/Kind/DisplayName/Value1/Value2/Value3 are the client's literal "
                     "GuildPointPlustimeList.bin 6 tab fields (strict GBK, 6 lines = count header "
                     "4 + 5 empty fields, six empty fields, then 4 data rows; row name = decimal "
                     "EntryId); EntryId is 1..4, Kind is 0..3, Value1 is 60 on all rows, Value2 "
                     "is 7000/8500/9500, Value3 is 20/20/20/10 and equals the decimal digits in "
                     "DisplayName on 4/4 rows; the column semantics and any consumer are NOT "
                     "proven and the table is not consumed by gameplay."),
            "provenance": guild_point_plus_time_provenance,
        },
        "job_skill": {
            "asset_path": JOBSKILL_TABLE_PATH,
            "csv": "Assets/Data/JobSkill.csv",
            "csv_sha256": sha256_bytes(jobskill_csv_text.encode("utf-8")),
            "schema": "Assets/Data/job_skill_schema.json",
            "schema_sha256": sha256_bytes(jobskill_schema_text.encode("utf-8")),
            "columns": list(JOBSKILL_CSV_COLUMNS),
            "rows": len(jobskills),
            "entry_id_min": min(row[0] for row in jobskills),
            "entry_id_max": max(row[0] for row in jobskills),
            "value_min": min(value for row in jobskills for value in row[1:]),
            "value_max": max(value for row in jobskills for value in row[1:]),
            "all_zero_fields": list(JOBSKILL_ALL_ZERO_FIELDS),
            "note": ("EntryId/Value1..Value13 are the client's literal Jobskill.bin 14 tab "
                     "fields (strict UTF-8, 13 rows, no header or blank line, CRLF with trailing "
                     "CRLF; row name = decimal EntryId); EntryId is 1..13 unique ascending, all "
                     "13 value columns are nondecreasing integers 0..100, line fields "
                     "2,4,6,7,9,10,12 are 0 on every row; the column semantics and any consumer "
                     "are NOT proven and the table is not consumed by gameplay."),
            "provenance": jobskill_provenance,
        },
        "unique_item_mix_list": {
            "asset_path": UNIQUE_ITEM_MIX_TABLE_PATH,
            "csv": "Assets/Data/UniqueItemMixList.csv",
            "csv_sha256": sha256_bytes(unique_item_mix_csv_text.encode("utf-8")),
            "schema": "Assets/Data/unique_item_mix_list_schema.json",
            "schema_sha256": sha256_bytes(unique_item_mix_schema_text.encode("utf-8")),
            "columns": list(UNIQUE_ITEM_MIX_CSV_COLUMNS),
            "rows": len(unique_item_mixes),
            "result_item_id_min": min(row[0] for row in unique_item_mixes),
            "result_item_id_max": max(row[0] for row in unique_item_mixes),
            "base_item_id_count": len(set(row[2] for row in unique_item_mixes)),
            "count_sum": UNIQUE_ITEM_MIX_COUNT_SUM,
            "note": ("ResultItemId/ResultCount/BaseItemId/BaseCount/Item1Id..Item5Count are the "
                     "client's literal UniqueItemMixList.bin 14 tab fields (strict UTF-8, 126 "
                     "rows, no header or blank line, CRLF with no trailing newline; row name = "
                     "decimal ResultItemId); ResultItemId is 37500..65095 with 126 distinct "
                     "ascending values, ResultCount and BaseCount are 1 on every row, BaseItemId "
                     "has 18 values on 7 rows each, Item1Id equals ResultItemId + 1 on all 126 "
                     "rows, the seven odd fields sum to 102 on every row and every even item id "
                     "resolves in the decoded UniqueItemOptionList.bin; the column semantics and "
                     "any consumer are NOT proven and the table is not consumed by gameplay."),
            "provenance": unique_item_mix_provenance,
        },
        "unique_item_option_list": {
            "asset_path": UNIQUE_ITEM_OPTION_TABLE_PATH,
            "csv": "Assets/Data/UniqueItemOptionList.csv",
            "csv_sha256": sha256_bytes(unique_item_option_csv_text.encode("utf-8")),
            "schema": "Assets/Data/unique_item_option_list_schema.json",
            "schema_sha256": sha256_bytes(unique_item_option_schema_text.encode("utf-8")),
            "columns": list(UNIQUE_ITEM_OPTION_CSV_COLUMNS),
            "rows": len(unique_item_options),
            "option_id_min": min(row[0] for row in unique_item_options),
            "option_id_max": max(row[0] for row in unique_item_options),
            "mix_base_id_nonzero_rows": UNIQUE_ITEM_OPTION_MIX_BASE_NONZERO_ROWS,
            "note": ("OptionId/ModelFile/WorldModelFile/Flag1/Flag2/MixBaseId/Value1..Value14 "
                     "are the client's literal UniqueItemOptionList.bin 20 tab fields (strict "
                     "UTF-8, 411 rows, no header or blank line, CRLF with no trailing newline; "
                     "row name = decimal OptionId); OptionId is 37500..65168 with 411 distinct "
                     "ascending values, ModelFile has 47 distinct values (nofile 41 rows), "
                     "WorldModelFile equals 'w_' + ModelFile[2:] on 369 of 370 non-nofile rows "
                     "(exception m65166.chx -> w65166.chx), Flag1 is 1 on 264 rows, Flag2 is 1 "
                     "on 156 rows, MixBaseId is non-zero on 72 rows = 18 UniqueItemMixList "
                     "BaseItemId values x 4 rows, columns 14 and 17 are all zero, every row "
                     "has 1..5 non-zero Value1..Value14 fields and all 378 UniqueItemMixList "
                     "even item ids resolve in this table; the column semantics and any "
                     "consumer are NOT proven and the table is not consumed by gameplay."),
            "provenance": unique_item_option_provenance,
        },
        "skill_area_list": {
            "asset_path": SKILL_AREA_LIST_TABLE_PATH,
            "csv": "Assets/Data/SkillAreaList.csv",
            "csv_sha256": sha256_bytes(skill_area_list_csv_text.encode("utf-8")),
            "schema": "Assets/Data/skill_area_list_schema.json",
            "schema_sha256": sha256_bytes(skill_area_list_schema_text.encode("utf-8")),
            "columns": list(SKILL_AREA_LIST_CSV_COLUMNS),
            "rows": len(skill_area_lists),
            "skill_area_id_min": min(row[0] for row in skill_area_lists),
            "skill_area_id_max": max(row[0] for row in skill_area_lists),
            "files_present": SKILL_AREA_LIST_FILES_PRESENT,
            "files_exact_case": SKILL_AREA_LIST_FILES_EXACT_CASE,
            "note": ("SkillAreaId/FilePath are the client's literal SkillAreaList.bin 2 "
                     "space-separated fields (strict UTF-8, 137 B -> 123 B, 3 rows, no header "
                     "or blank line, CRLF with no trailing newline; row name = decimal "
                     "SkillAreaId); SkillAreaId is 1..3 with 3 distinct ascending values, "
                     "FilePath has 3 distinct Resource/SkillArea/*.bsad strings whose files "
                     "exist case-insensitively 3/3 (sizes 279/373/610 bytes) but exact-case "
                     "only 1/3; the column semantics and any consumer are NOT proven and the "
                     "table is not consumed by gameplay."),
            "provenance": skill_area_list_provenance,
        },
        "guild_level": {
            "asset_path": GUILD_LEVEL_TABLE_PATH,
            "csv": "Assets/Data/GuildLevel.csv",
            "csv_sha256": sha256_bytes(guild_level_csv_text.encode("utf-8")),
            "schema": "Assets/Data/guild_level_schema.json",
            "schema_sha256": sha256_bytes(guild_level_schema_text.encode("utf-8")),
            "columns": list(GUILD_LEVEL_CSV_COLUMNS),
            "rows": len(guild_levels),
            "entry_id_min": min(row[0] for row in guild_levels),
            "entry_id_max": max(row[0] for row in guild_levels),
            "value_min": min(row[1] for row in guild_levels),
            "value_max": max(row[1] for row in guild_levels),
            "note": ("EntryId/Value are the client's literal GuildLevel.bin lines (strict UTF-8, "
                     "45 B -> 31 B, 4 rows, one bare decimal integer per line, no header or blank "
                     "line, CRLF with no trailing newline; row name = decimal EntryId = 1-based "
                     "line number since the source has no id column); values are 100000 / "
                     "300000 / 500000 / 1000000, 4 distinct strictly ascending; the column "
                     "semantics and any consumer are NOT proven and the table is not consumed by "
                     "gameplay."),
            "provenance": guild_level_provenance,
        },
        "quest_regen": {
            "asset_path": QUEST_REGEN_TABLE_PATH,
            "csv": "Assets/Data/QuestRegen.csv",
            "csv_sha256": sha256_bytes(quest_regen_csv_text.encode("utf-8")),
            "schema": "Assets/Data/quest_regen_schema.json",
            "schema_sha256": sha256_bytes(quest_regen_schema_text.encode("utf-8")),
            "columns": list(QUEST_REGEN_CSV_COLUMNS),
            "rows": len(quest_regens),
            "regentype_min": min(row[0] for row in quest_regens),
            "regentype_max": max(row[0] for row in quest_regens),
            "monster_id_distinct": len(set(row[3] for row in quest_regens)),
            "onepos_distinct": len(set((row[5], row[6]) for row in quest_regens)),
            "note": ("Regentype/Condition/MonsterArg/MonsterId/Radius/OnePosX/OnePosY/PosType/"
                     "PosX/PosY/PosTail are the client's literal QuestRegen.bin directive "
                     "values (strict UTF-8, 2075 B -> 2061 B, 16 $REGENTYPE blocks x 8 lines = "
                     "128 lines, CRLF x 127 with no trailing newline; row name = decimal "
                     "Regentype 1..16); MonsterId 16/16 exist in MonsterList (8 distinct); "
                     "OnePosX/OnePosY and PosX/PosY are frozen as literal decimal strings; the "
                     "directive semantics and any consumer are NOT proven and the table is not "
                     "consumed by gameplay."),
            "provenance": quest_regen_provenance,
        },
        "ins_dg_rank": {
            "asset_path": INS_DG_RANK_TABLE_PATH,
            "csv": "Assets/Data/InsDGRankStandard.csv",
            "csv_sha256": sha256_bytes(ins_dg_rank_csv_text.encode("utf-8")),
            "schema": "Assets/Data/ins_dg_rank_standard_schema.json",
            "schema_sha256": sha256_bytes(ins_dg_rank_schema_text.encode("utf-8")),
            "columns": list(INS_DG_RANK_CSV_COLUMNS),
            "rows": len(ins_dg_ranks),
            "entry_id_min": min(row[0] for row in ins_dg_ranks),
            "entry_id_max": max(row[0] for row in ins_dg_ranks),
            "distinct_rows": len(set(row[1:] for row in ins_dg_ranks)),
            "rows_equal_to_row1": [row[0] for row in ins_dg_ranks
                                   if row[1:] == ins_dg_ranks[0][1:]],
            "note": ("EntryId/Value1..Value8 are the client's literal InsDGRankStandard.bin "
                     "tab-separated integers (strict UTF-8, 437 B -> 423 B, 9 rows x 9 "
                     "fields, CRLF x 8 with no trailing newline; row name = decimal EntryId "
                     "1..9); every row has Value1 < Value2 < Value3 < Value4 and Value5 > "
                     "Value6 > Value7 > Value8; rows 6-9 repeat row 1's values (5 distinct "
                     "value rows); each column has 5 distinct values; the column semantics "
                     "and any consumer are NOT proven and the table is not consumed by "
                     "gameplay."),
            "provenance": ins_dg_rank_provenance,
        },
        "full_moon_rate": {
            "asset_path": FULL_MOON_RATE_TABLE_PATH,
            "csv": "Assets/Data/FullMoonRate.csv",
            "csv_sha256": sha256_bytes(full_moon_rate_csv_text.encode("utf-8")),
            "schema": "Assets/Data/full_moon_rate_schema.json",
            "schema_sha256": sha256_bytes(full_moon_rate_schema_text.encode("utf-8")),
            "columns": list(FULL_MOON_RATE_CSV_COLUMNS),
            "rows": len(full_moon_rates),
            "keys": [key for key, _ in full_moon_rates],
            "values": [value for _, value in full_moon_rates],
            "value_min": min(value for _, value in full_moon_rates),
            "value_max": max(value for _, value in full_moon_rates),
            "note": ("Key/Value are the client's literal FullMoonRate.bin tab tokens (strict "
                     "UTF-8, 62 B -> 37 B, aes-256-ecb-zero-key, 3 lines, CRLF x 2 with no "
                     "trailing newline; row name = Key without the leading #): #DUN 0, "
                     "#CHINESECAKE 60, #NOTHING 40; row 1 has an empty middle tab token; the "
                     "meaning, unit and any consumer are NOT proven and the table is not "
                     "consumed by gameplay."),
            "provenance": full_moon_rate_provenance,
        },
        "siege_war_map_info": {
            "asset_path": SIEGE_WAR_MAP_INFO_TABLE_PATH,
            "csv": "Assets/Data/SiegeWarMapInfo.csv",
            "csv_sha256": sha256_bytes(siege_war_map_info_csv_text.encode("utf-8")),
            "schema": "Assets/Data/siege_war_map_info_schema.json",
            "schema_sha256": sha256_bytes(siege_war_map_info_schema_text.encode("utf-8")),
            "columns": list(SIEGE_WAR_MAP_INFO_CSV_COLUMNS),
            "rows": len(siege_war_map_infos),
            "directives": sorted(set(row[0] for row in siege_war_map_infos)),
            "map_ids": [row[2] for row in siege_war_map_infos],
            "kind_values": sorted(set(row[1] for row in siege_war_map_infos)),
            "value_values": sorted(set(row[3] for row in siege_war_map_infos)),
            "note": ("Directive/Kind/MapId/Value are the client's literal SiegeWarMapInfo.bin "
                     "tab tokens (strict UTF-8, 116 B -> 102 B, simple decode, 7 lines: 5 data "
                     "lines, an empty line and END; CRLF x 6 with no trailing newline; row "
                     "name = decimal MapId): MapIds 1/6/7/12/17, Kind 2, Value 5. The meaning, "
                     "unit and any consumer are NOT proven and the table is not consumed by "
                     "gameplay."),
            "provenance": siege_war_map_info_provenance,
        },
        "suryun_monster": {
            "asset_path": SURYUN_MONSTER_TABLE_PATH,
            "csv": "Assets/Data/SuryunMonster.csv",
            "csv_sha256": sha256_bytes(suryun_monster_csv_text.encode("utf-8")),
            "schema": "Assets/Data/suryun_monster_schema.json",
            "schema_sha256": sha256_bytes(suryun_monster_schema_text.encode("utf-8")),
            "columns": list(SURYUN_MONSTER_CSV_COLUMNS),
            "rows": len(suryun_monsters),
            "entry_ids": [row[0] for row in suryun_monsters],
            "monster_id_values": sorted(set(
                row[1 + 3 * slot] for row in suryun_monsters
                for slot in range(SURYUN_MONSTER_SLOTS))),
            "aux_b_values": sorted(set(
                row[3 + 3 * slot] for row in suryun_monsters
                for slot in range(SURYUN_MONSTER_SLOTS))),
            "note": ("EntryId + 5 slots of (MonsterId, AuxA, AuxB) are the client's literal "
                     "SuryunMonster.bin tab integers (strict UTF-8, 4235 B -> 4221 B, simple "
                     "decode, 100 lines x 16 ints, CRLF x 99 with no trailing newline; row "
                     "name = decimal EntryId). MonsterId 500/500 hit Monster.csv; the meaning "
                     "of AuxA/AuxB, the 3 window-shift breaks and any consumer are NOT proven "
                     "and the table is not consumed by gameplay."),
            "provenance": suryun_monster_provenance,
        },
        "suryun_level_change": {
            "asset_path": SURYUN_LEVEL_CHANGE_TABLE_PATH,
            "csv": "Assets/Data/SuryunLevelChange.csv",
            "csv_sha256": sha256_bytes(suryun_level_change_csv_text.encode("utf-8")),
            "schema": "Assets/Data/suryun_level_change_schema.json",
            "schema_sha256": sha256_bytes(suryun_level_change_schema_text.encode("utf-8")),
            "columns": list(SURYUN_LEVEL_CHANGE_CSV_COLUMNS),
            "rows": len(suryun_level_changes),
            "entry_ids": [row[0] for row in suryun_level_changes],
            "value_ranges": [[min(row[column] for row in suryun_level_changes),
                              max(row[column] for row in suryun_level_changes)]
                             for column in (1, 2, 3)],
            "note": ("EntryId (bare unsigned 5..100) + Value1/Value2/Value3 (signed literals) "
                     "are the client's literal SuryunLevelChange.bin tab integers (strict UTF-8, "
                     "1446 B -> 1432 B, simple decode, 96 lines x 4 ints, CRLF x 95 with no "
                     "trailing newline; row name = decimal EntryId). The meaning of the columns "
                     "and any consumer are NOT proven and the table is not consumed by gameplay."),
            "provenance": suryun_level_change_provenance,
        },
        "pet_merge_list": {
            "asset_path": PET_MERGE_LIST_TABLE_PATH,
            "csv": "Assets/Data/PetMergeList.csv",
            "csv_sha256": sha256_bytes(pet_merge_list_csv_text.encode("utf-8")),
            "schema": "Assets/Data/pet_merge_list_schema.json",
            "schema_sha256": sha256_bytes(pet_merge_list_schema_text.encode("utf-8")),
            "columns": list(PET_MERGE_LIST_CSV_COLUMNS),
            "rows": len(pet_merge_lists),
            "entry_ids": [row[0] for row in pet_merge_lists],
            "distinct_bases": PET_MERGE_LIST_BASE_COUNT,
            "rows_per_base": PET_MERGE_LIST_ROWS_PER_BASE,
            "grade_counts": dict((str(grade), count)
                                 for grade, count in PET_MERGE_LIST_GRADE_COUNTS),
            "value_histogram": dict((str(value), count)
                                    for value, count in PET_MERGE_LIST_VALUE_COUNTS),
            "note": ("EntryId + SourceName + TargetItemId + TargetName + Value are the "
                     "client's literal PetMergeList.bin tab tokens (strict CP949, 4558 B -> "
                     "4530 B, 114 lines x 5 tokens, CRLF x 113 with no trailing newline; row "
                     "name = decimal EntryId). 19 bases x 6 grade transitions; Value is "
                     "determined by the source grade. The meaning of the columns and any "
                     "consumer are NOT proven and the table is not consumed by gameplay."),
            "provenance": pet_merge_list_provenance,
        },
        "pet_list": {
            "asset_path": PET_LIST_TABLE_PATH,
            "csv": "Assets/Data/PetList.csv",
            "csv_sha256": sha256_bytes(pet_list_csv_text.encode("utf-8")),
            "schema": "Assets/Data/pet_list_schema.json",
            "schema_sha256": sha256_bytes(pet_list_schema_text.encode("utf-8")),
            "columns": list(PET_LIST_CSV_COLUMNS),
            "rows": len(pet_lists),
            "source_columns": PET_LIST_SOURCE_COLUMNS,
            "interpreted_columns": list(PET_LIST_INTERPRETED_COLUMNS),
            "constant_columns": list(PET_LIST_CONSTANT_COLUMNS),
            "candidate_columns": list(PET_LIST_CANDIDATE_COLUMNS),
            "uninterpreted_columns": list(PET_LIST_UNINTERPRETED_COLUMNS),
            "grade_counts": dict((str(grade), count)
                                 for grade, count in PET_LIST_GRADE_COUNTS),
            "note": ("EntryId + DisplayName + Grade + ChxName1..3 + DieEffect1..3 are the "
                     "exposed columns of PetList.bin (strict GBK, 31550 B -> 31530 B, 138 "
                     "lines x 51 tab tokens, CRLF x 137 with no trailing newline; row name = "
                     "decimal EntryId 1..138). 55 distinct .chx names and 29 distinct "
                     "*_die.beff names across the three slots; Grade 0:6/1:18/2:19/3:19/"
                     "4:19/5:19/6:19/7:19. The remaining 42 columns are listed as uninterpreted "
                     "in the schema. The meaning of the columns and any consumer are NOT proven "
                     "and the table is not consumed by gameplay."),
            "provenance": pet_list_provenance,
        },
        "avatar_equip": {
            "asset_path": AVATAR_EQUIP_TABLE_PATH,
            "csv": "Assets/Data/AvatarEquip.csv",
            "csv_sha256": sha256_bytes(avatar_equip_csv_text.encode("utf-8")),
            "schema": "Assets/Data/avatar_equip_schema.json",
            "schema_sha256": sha256_bytes(avatar_equip_schema_text.encode("utf-8")),
            "columns": list(AVATAR_EQUIP_CSV_COLUMNS),
            "rows": len(avatar_equips),
            "source_columns": AVATAR_EQUIP_SOURCE_COLUMNS,
            "constant_columns": ["Value11", "Value12", "Value13"],
            "candidate_columns": [key for key, _note in AVATAR_EQUIP_CANDIDATE_NOTES],
            "c15_triple_item_ids": list(AVATAR_EQUIP_C15_TRIPLE_ITEM_IDS),
            "c05_zero_item_id": AVATAR_EQUIP_C05_ZERO_ITEM_ID,
            "note": ("ItemId + Value1..Value25 expose all 26 literal integer columns of "
                     "AvatarEquip.bin (aes-256-ecb-zero-key, 99934 B -> 99915 B, strict UTF-8, "
                     "1745 lines x 26 tab tokens, CRLF x 1744 with no trailing newline; row name "
                     "= decimal ItemId 51107..65334, 1745/1745 present in ItemList.bin). The "
                     "meaning of Value1..Value25 and any consumer are NOT proven and the table "
                     "is not consumed by gameplay."),
            "provenance": avatar_equip_provenance,
        },
        "tactic_start_info": {
            "asset_path": TACTIC_START_INFO_TABLE_PATH,
            "csv": "Assets/Data/TacticStartInfo.csv",
            "csv_sha256": sha256_bytes(tactic_start_info_csv_text.encode("utf-8")),
            "schema": "Assets/Data/tactic_start_info_schema.json",
            "schema_sha256": sha256_bytes(tactic_start_info_schema_text.encode("utf-8")),
            "columns": list(TACTIC_START_INFO_CSV_COLUMNS),
            "rows": len(tactic_start_infos),
            "source_columns": TACTIC_START_INFO_SOURCE_COLUMNS,
            "constant_columns": ["Value3"],
            "candidate_columns": [key for key, _note in TACTIC_START_INFO_CANDIDATE_NOTES],
            "value4_trailing_space_rows": list(TACTIC_START_INFO_VALUE4_SPACE_IDS),
            "value4_no_trailing_space_rows": list(TACTIC_START_INFO_VALUE4_NOSPACE_IDS),
            "note": ("TacticId + DisplayName + MemberCount + Value3 + Value4 + Value5 + "
                     "StartEffect + TacticIdCopy + PosX1..PosY6 expose all 20 source columns of "
                     "tacticstartinfo.bin (simple decode, 1514 B -> 1500 B, strict CP949, 17 "
                     "lines x 20 tab tokens, CRLF x 16 with no trailing newline; row name = "
                     "decimal TacticId 2000..2016). The meaning of the columns and any consumer "
                     "are NOT proven and the table is not consumed by gameplay."),
            "provenance": tactic_start_info_provenance,
        },
        "titan_list": {
            "asset_path": TITAN_LIST_TABLE_PATH,
            "csv": "Assets/Data/TitanList.csv",
            "csv_sha256": sha256_bytes(titan_list_csv_text.encode("utf-8")),
            "schema": "Assets/Data/titan_list_schema.json",
            "schema_sha256": sha256_bytes(titan_list_schema_text.encode("utf-8")),
            "columns": list(TITAN_LIST_CSV_COLUMNS),
            "rows": len(titan_lists),
            "source_columns": TITAN_LIST_SOURCE_COLUMNS,
            "candidate_columns": [key for key, _note in TITAN_LIST_CANDIDATE_NOTES],
            "note": ("EntryId + DisplayName + ChxName + ModName + Value1..Value90 expose all 97 "
                     "source columns of TitanList.bin (simple decode, 6223 B -> 6209 B, strict "
                     "CP949, 21 lines = header plus 20 rows x 97 tab tokens, CRLF x 20 with no "
                     "trailing newline; row name = decimal EntryId 1..20, columns 4/35/66 are "
                     "literal '#' separators). The meaning of Value1..Value90 and any consumer "
                     "are NOT proven and the table is not consumed by gameplay."),
            "provenance": titan_list_provenance,
        },
        "auto_hunting_info": {
            "asset_path": AUTO_HUNTING_TABLE_PATH,
            "csv": "Assets/Data/AutoHuntingInfo.csv",
            "csv_sha256": sha256_bytes(auto_hunting_info_csv_text.encode("utf-8")),
            "schema": "Assets/Data/auto_hunting_info_schema.json",
            "schema_sha256": sha256_bytes(auto_hunting_info_schema_text.encode("utf-8")),
            "columns": list(AUTO_HUNTING_CSV_COLUMNS),
            "rows": len(auto_hunting_infos),
            "source_columns": AUTO_HUNTING_SOURCE_COLUMNS,
            "kind_counts": {
                "HEALING_SKILL": sum(1 for row in auto_hunting_infos
                                     if row[0] == "HEALING_SKILL"),
                "BUFF_SKILL": sum(1 for row in auto_hunting_infos
                                  if row[0] == "BUFF_SKILL"),
            },
            "candidate_columns": [key for key, _note in AUTO_HUNTING_CANDIDATE_NOTES],
            "commented_out_rows": [list(item) for item in AUTO_HUNTING_COMMENTED_OUT_ROWS],
            "note": ("Kind + SkillIdx + JinSkillIdx + SelfTarget + DisplayName expose all tokens "
                     "of the 18 active rows of AutoHuntingInfo.bin (aes-256-ecb-zero-key, 862 B "
                     "-> 844 B, strict CP949, 23 CRLF lines with 2 plain header comments and 3 "
                     "commented-out '//#BUFF_SKILL' lines that are not emitted). Row name = "
                     "Kind + '_' + decimal SkillIdx. The meaning of the columns and any "
                     "consumer are NOT proven and the table is not consumed by gameplay."),
            "provenance": auto_hunting_info_provenance,
        },
        "tower_of_honor_info": {
            "asset_path": TOWER_OF_HONOR_TABLE_PATH,
            "csv": "Assets/Data/TowerOfHonorInfo.csv",
            "csv_sha256": sha256_bytes(tower_of_honor_info_csv_text.encode("utf-8")),
            "schema": "Assets/Data/tower_of_honor_info_schema.json",
            "schema_sha256": sha256_bytes(tower_of_honor_info_schema_text.encode("utf-8")),
            "columns": list(TOWER_OF_HONOR_CSV_COLUMNS),
            "rows": len(tower_of_honor_infos),
            "source_columns": TOWER_OF_HONOR_SOURCE_COLUMNS,
            "section_counts": dict(
                (section, sum(1 for row in tower_of_honor_infos if row[1] == section))
                for section in TOWER_OF_HONOR_SECTIONS),
            "candidate_columns": [key for key, _note in TOWER_OF_HONOR_CANDIDATE_NOTES],
            "note": ("Name + Section + one column per directive token expose all tokens of the "
                     "120 data rows of TowerOfHonorInfo.bin (aes-256-ecb-zero-key, 13614 B -> "
                     "13592 B, strict CP949, 135 CRLF lines with 8 '//' comment lines and 7 "
                     "blank lines, 42 tab tokens per line); -1 marks cells that do not apply to "
                     "the row. Row name = section name for the single-line sections and "
                     "SECTION + '_' + 1-based ordinal otherwise. The meaning of the columns and "
                     "any consumer are NOT proven and the table is not consumed by gameplay."),
            "provenance": tower_of_honor_info_provenance,
        },
        "titan_mix_list": {
            "asset_path": TITAN_MIX_TABLE_PATH,
            "csv": "Assets/Data/TitanMixList.csv",
            "csv_sha256": sha256_bytes(titan_mix_list_csv_text.encode("utf-8")),
            "schema": "Assets/Data/titan_mix_list_schema.json",
            "schema_sha256": sha256_bytes(titan_mix_list_schema_text.encode("utf-8")),
            "columns": list(TITAN_MIX_CSV_COLUMNS),
            "rows": len(titan_mix_lists),
            "source_columns": TITAN_MIX_SOURCE_COLUMNS,
            "emitted_source_columns": TITAN_MIX_EMITTED_SOURCE_COLUMNS,
            "candidate_columns": [key for key, _note in TITAN_MIX_CANDIDATE_NOTES],
            "note": ("Name + EntryId + the 21 source tokens of TitanMixList.bin (simple decode, "
                     "235981 B -> 235967 B, strict CP949, 1404 CRLF lines x 27 tab tokens with "
                     "no trailing newline, no header/comment/blank line, columns 21..26 empty "
                     "on all rows). Row name = decimal EntryId 1..1404 (the 1-based source line "
                     "ordinal); the file has 40 exact duplicate row groups (128 rows, max 6) "
                     "and no unique key. Empty material triples are normalized to 0, '', 0. The "
                     "meaning of the columns and any consumer are NOT proven and the table is "
                     "not consumed by gameplay."),
            "provenance": titan_mix_list_provenance,
        },
        "item_mix_list": {
            "asset_path": ITEM_MIX_TABLE_PATH,
            "csv": "Assets/Data/ItemMixList.csv",
            "csv_sha256": sha256_bytes(item_mix_list_csv_text.encode("utf-8")),
            "schema": "Assets/Data/item_mix_list_schema.json",
            "schema_sha256": sha256_bytes(item_mix_list_schema_text.encode("utf-8")),
            "columns": list(ITEM_MIX_CSV_COLUMNS),
            "rows": len(item_mix_lists),
            "source_columns": ITEM_MIX_SOURCE_COLUMNS,
            "emitted_source_columns": ITEM_MIX_EMITTED_SOURCE_COLUMNS,
            "candidate_columns": [key for key, _note in ITEM_MIX_CANDIDATE_NOTES],
            "note": ("Name + EntryId + the 28 source tokens of ItemMixList.bin "
                     "(aes-256-ecb-zero-key, 6143086 B -> 6143069 B, strict CP949, 65312 CRLF "
                     "lines x 28 tab tokens with no trailing newline, no header/comment/blank "
                     "line). Row name = decimal EntryId 1..65312 (the 1-based source line "
                     "ordinal); the file has no exact duplicate rows and no unique key. Empty "
                     "material triples are normalized to 0, '', 0. The meaning of the columns "
                     "and any consumer are NOT proven and the table is not consumed by "
                     "gameplay."),
            "provenance": item_mix_list_provenance,
        },
        "flag_npc_info": {
            "asset_path": FLAG_NPC_INFO_TABLE_PATH,
            "csv": "Assets/Data/FlagNpcInfo.csv",
            "csv_sha256": sha256_bytes(flag_npc_info_csv_text.encode("utf-8")),
            "schema": "Assets/Data/flag_npc_info_schema.json",
            "schema_sha256": sha256_bytes(flag_npc_info_schema_text.encode("utf-8")),
            "columns": list(FLAG_NPC_INFO_CSV_COLUMNS),
            "rows": len(flag_npc_infos),
            "keys": [key for key, _ in flag_npc_infos],
            "values": [[value for value in values] for _, values in flag_npc_infos],
            "value_min": min(value for _, values in flag_npc_infos for value in values),
            "value_max": max(value for _, values in flag_npc_infos for value in values),
            "note": ("Key + Value1..Value7 are the client's literal FlagNpcInfo.bin tokens "
                     "(strict UTF-8, 80 B -> 66 B, simple decode, 17 lines: 2 # blocks with 7 "
                     "single-integer lines each and one empty separator line, CRLF x 16 with "
                     "no trailing newline; row name = Key without the leading #): GTDAY_FLG "
                     "3,1,1,1,2,0,0 and SGDAY_FLG 3,1,1,2,2,2,3. The meaning of the keys and "
                     "values and any consumer are NOT proven and the table is not consumed by "
                     "gameplay."),
            "provenance": flag_npc_info_provenance,
        },
        "pet_speech_list": {
            "asset_path": PET_SPEECH_LIST_TABLE_PATH,
            "csv": "Assets/Data/PetSpeechList.csv",
            "csv_sha256": sha256_bytes(pet_speech_list_csv_text.encode("utf-8")),
            "schema": "Assets/Data/pet_speech_list_schema.json",
            "schema_sha256": sha256_bytes(pet_speech_list_schema_text.encode("utf-8")),
            "columns": list(PET_SPEECH_LIST_CSV_COLUMNS),
            "rows": len(pet_speech_lists),
            "speech_id_min": pet_speech_lists[0][0],
            "speech_id_max": pet_speech_lists[-1][0],
            "text_distinct": len(set(row[1] for row in pet_speech_lists)),
            "note": ("SpeechId + SpeechText are the client's literal Resource/Client/"
                     "PetSpeechList.bin tokens (aes-256-ecb-zero-key, 14846 B -> 14826 B, "
                     "strict GBK, 689 CRLF lines x 2 tab tokens with no trailing newline, no "
                     "header/comment/blank line; row name = decimal SpeechId 1..762, 689 "
                     "distinct ascending with 73 missing ids in 7 ranges; SpeechText = inner "
                     "text of the quoted token 1, 660 distinct, length 2..20). The meaning "
                     "of the columns and any consumer are NOT proven and the table is not "
                     "consumed by gameplay."),
            "provenance": pet_speech_list_provenance,
        },
        "mod_list_m": {
            "asset_path": MOD_LIST_M_SPEC["table_path"],
            "csv": MOD_LIST_M_SPEC["csv_name"],
            "csv_sha256": sha256_bytes(mod_list_m_csv_text.encode("utf-8")),
            "schema": MOD_LIST_M_SPEC["schema_name"],
            "schema_sha256": sha256_bytes(mod_list_m_schema_text.encode("utf-8")),
            "columns": list(MOD_LIST_CSV_COLUMNS),
            "rows": len(mod_list_m),
            "head_chx": MOD_LIST_M_SPEC["head_chx"],
            "declared_count": MOD_LIST_M_SPEC["declared_count"],
            "duplicate_groups": len(MOD_LIST_M_SPEC["duplicate_counts"]),
            "note": MOD_LIST_M_SPEC["note"],
            "provenance": mod_list_m_provenance,
        },
        "mod_list_w": {
            "asset_path": MOD_LIST_W_SPEC["table_path"],
            "csv": MOD_LIST_W_SPEC["csv_name"],
            "csv_sha256": sha256_bytes(mod_list_w_csv_text.encode("utf-8")),
            "schema": MOD_LIST_W_SPEC["schema_name"],
            "schema_sha256": sha256_bytes(mod_list_w_schema_text.encode("utf-8")),
            "columns": list(MOD_LIST_CSV_COLUMNS),
            "rows": len(mod_list_w),
            "head_chx": MOD_LIST_W_SPEC["head_chx"],
            "declared_count": MOD_LIST_W_SPEC["declared_count"],
            "duplicate_groups": len(MOD_LIST_W_SPEC["duplicate_counts"]),
            "note": MOD_LIST_W_SPEC["note"],
            "provenance": mod_list_w_provenance,
        },
        "mod_list_t": {
            "asset_path": MOD_LIST_T_SPEC["table_path"],
            "csv": MOD_LIST_T_SPEC["csv_name"],
            "csv_sha256": sha256_bytes(mod_list_t_csv_text.encode("utf-8")),
            "schema": MOD_LIST_T_SPEC["schema_name"],
            "schema_sha256": sha256_bytes(mod_list_t_schema_text.encode("utf-8")),
            "columns": list(MOD_LIST_CSV_COLUMNS),
            "rows": len(mod_list_t),
            "head_chx": MOD_LIST_T_SPEC["head_chx"],
            "declared_count": MOD_LIST_T_SPEC["declared_count"],
            "duplicate_groups": len(MOD_LIST_T_SPEC["duplicate_counts"]),
            "note": MOD_LIST_T_SPEC["note"],
            "provenance": mod_list_t_provenance,
        },
        "char_make_lists": dict(
            (spec["key"], {
                "asset_path": spec["table_path"],
                "csv": spec["csv_name"],
                "csv_sha256": sha256_bytes(char_make_lists[spec["key"]]["csv_text"].encode("utf-8")),
                "schema": spec["schema_name"],
                "schema_sha256": sha256_bytes(
                    char_make_lists[spec["key"]]["schema_text"].encode("utf-8")),
                "columns": list(CHAR_MAKE_LIST_CSV_COLUMNS),
                "rows": len(char_make_lists[spec["key"]]["rows"]),
                "declared_count": spec["declared_count"],
                "note": spec["note"],
                "provenance": char_make_lists[spec["key"]]["provenance"],
            })
            for spec in CHAR_MAKE_LIST_SPECS),
        "physique_hair_list": {
            "asset_path": PHYSIQUE_HAIR_LIST_TABLE_PATH,
            "csv": "Assets/Data/PhysiqueHairList.csv",
            "csv_sha256": sha256_bytes(physique_hair_list_csv_text.encode("utf-8")),
            "schema": "Assets/Data/physique_hair_list_schema.json",
            "schema_sha256": sha256_bytes(physique_hair_list_schema_text.encode("utf-8")),
            "columns": list(PHYSIQUE_HAIR_LIST_CSV_COLUMNS),
            "rows": len(physique_hair_list),
            "distinct_item_ids": len(set(row[2] for row in physique_hair_list)),
            "note": PHYSIQUE_HAIR_LIST_NOTE,
            "provenance": physique_hair_list_provenance,
        },
        "chx_lists": dict(
            (spec["key"], {
                "asset_path": spec["table_path"],
                "csv": spec["csv_name"],
                "csv_sha256": sha256_bytes(chx_lists[spec["key"]]["csv_text"].encode("utf-8")),
                "schema": spec["schema_name"],
                "schema_sha256": sha256_bytes(
                    chx_lists[spec["key"]]["schema_text"].encode("utf-8")),
                "columns": list(CHX_LIST_CSV_COLUMNS),
                "rows": len(chx_lists[spec["key"]]["rows"]),
                "declared_count": spec["declared_count"],
                "note": spec["note"],
                "provenance": chx_lists[spec["key"]]["provenance"],
            })
            for spec in CHX_LIST_SPECS),
        "titan_break_list": {
            "asset_path": TITAN_BREAK_LIST_TABLE_PATH,
            "csv": "Assets/Data/TitanBreakList.csv",
            "csv_sha256": sha256_bytes(titan_break_list_csv_text.encode("utf-8")),
            "schema": "Assets/Data/titan_break_list_schema.json",
            "schema_sha256": sha256_bytes(titan_break_list_schema_text.encode("utf-8")),
            "columns": list(TITAN_BREAK_LIST_CSV_COLUMNS),
            "rows": len(titan_break_list),
            "value": TITAN_BREAK_LIST_VALUE,
            "note": TITAN_BREAK_LIST_NOTE,
            "provenance": titan_break_list_provenance,
        },
        "plus_item_effect": {
            "asset_path": PLUS_ITEM_EFFECT_TABLE_PATH,
            "csv": "Assets/Data/PlusItemEffect.csv",
            "csv_sha256": sha256_bytes(plus_item_effect_csv_text.encode("utf-8")),
            "schema": "Assets/Data/plus_item_effect_schema.json",
            "schema_sha256": sha256_bytes(plus_item_effect_schema_text.encode("utf-8")),
            "columns": list(PLUS_ITEM_EFFECT_CSV_COLUMNS),
            "rows": len(plus_item_effects),
            "item_types": [row[0] for row in plus_item_effects],
            "note": PLUS_ITEM_EFFECT_NOTE,
            "provenance": plus_item_effect_provenance,
        },
        "avatar_item_exception": {
            "asset_path": AVATAR_ITEM_EXCEPTION_TABLE_PATH,
            "csv": "Assets/Data/AvatarItemException.csv",
            "csv_sha256": sha256_bytes(avatar_item_exception_csv_text.encode("utf-8")),
            "schema": "Assets/Data/avatar_item_exception_schema.json",
            "schema_sha256": sha256_bytes(
                avatar_item_exception_schema_text.encode("utf-8")),
            "columns": list(AVATAR_ITEM_EXCEPTION_CSV_COLUMNS),
            "rows": len(avatar_item_exceptions),
            "source_rows": AVATAR_ITEM_EXCEPTION_SOURCE_ROWS,
            "dropped_rows": len(AVATAR_ITEM_EXCEPTION_DROPPED),
            "note": AVATAR_ITEM_EXCEPTION_NOTE,
            "provenance": avatar_item_exception_provenance,
        },
        "smonster_list": {
            "asset_path": SMONSTER_LIST_TABLE_PATH,
            "csv": "Assets/Data/SMonsterList.csv",
            "csv_sha256": sha256_bytes(smonster_list_csv_text.encode("utf-8")),
            "schema": "Assets/Data/smonster_list_schema.json",
            "schema_sha256": sha256_bytes(smonster_list_schema_text.encode("utf-8")),
            "columns": list(SMONSTER_LIST_CSV_COLUMNS),
            "rows": len(smonster_lists),
            "declared_count": SMONSTER_LIST_DECLARED_COUNT,
            "note": SMONSTER_LIST_NOTE,
            "provenance": smonster_list_provenance,
        },
        "inventory_counts": inventory["counts"],
    }


def build_outputs():
    inventory = scan_resource()
    rows, provenance = load_level_exp()
    items, item_provenance, item_stats = load_items()
    monsters, monster_provenance, monster_stats = load_monsters()
    maps, map_provenance, map_stats = load_monster_in_map()
    skills, skill_provenance, skill_stats = load_skills()
    monster_ids = set(monster[0] for monster in monsters)
    preloads, preload_provenance, preload_stats = load_preload(monster_ids)
    skill_ids = set(skill[0] for skill in skills)
    job_skill_lists, job_skill_provenance, job_skill_stats = load_job_skill_list(skill_ids)
    titan_rules, titan_rule_provenance, titan_rule_stats = load_titan_rule()
    item_rare_options, item_rare_provenance, item_rare_stats = load_item_rare_option_info()
    skill_names = {skill[0]: skill[1] for skill in skills}
    skill_tree_pairs, skill_tree_provenance, skill_tree_stats = load_skill_tree(skill_names)
    csv_text = render_level_exp_csv(rows)
    item_csv_text = render_item_csv(items)
    item_schema_text = render_item_schema(items, item_provenance, item_csv_text, item_stats)
    monster_csv_text = render_monster_csv(monsters)
    monster_schema_text = render_monster_schema(monsters, monster_provenance, monster_csv_text,
                                                monster_stats)
    map_csv_text = render_monster_in_map_csv(maps)
    map_schema_text = render_monster_in_map_schema(maps, map_provenance, map_csv_text, map_stats)
    skill_csv_text = render_skill_csv(skills)
    skill_schema_text = render_skill_schema(skills, skill_provenance, skill_csv_text, skill_stats)
    preload_csv_text = render_preload_csv(preloads)
    preload_schema_text = render_preload_schema(preloads, preload_provenance, preload_csv_text,
                                                preload_stats)
    job_skill_csv_text = render_job_skill_list_csv(job_skill_lists)
    job_skill_schema_text = render_job_skill_list_schema(job_skill_lists, job_skill_provenance,
                                                         job_skill_csv_text, job_skill_stats)
    titan_rule_csv_text = render_titan_rule_csv(titan_rules)
    titan_rule_schema_text = render_titan_rule_schema(titan_rules, titan_rule_provenance,
                                                      titan_rule_csv_text, titan_rule_stats)
    item_rare_csv_text = render_item_rare_option_info_csv(item_rare_options)
    item_rare_schema_text = render_item_rare_option_info_schema(
        item_rare_options, item_rare_provenance, item_rare_csv_text, item_rare_stats)
    skill_tree_csv_text = render_skill_tree_csv(skill_tree_pairs)
    skill_tree_schema_text = render_skill_tree_schema(
        skill_tree_pairs, skill_tree_provenance, skill_tree_csv_text, skill_tree_stats)
    item_names = {item[0]: item[1] for item in items}
    deal_cash_items, deal_cash_provenance, deal_cash_stats = load_deal_cash_item(item_names)
    deal_cash_csv_text = render_deal_cash_item_csv(deal_cash_items)
    deal_cash_schema_text = render_deal_cash_item_schema(
        deal_cash_items, deal_cash_provenance, deal_cash_csv_text, deal_cash_stats)
    titan_upgrades, titan_upgrade_provenance, titan_upgrade_stats = load_titan_upgrade_info(
        item_names)
    titan_upgrade_csv_text = render_titan_upgrade_info_csv(titan_upgrades)
    titan_upgrade_schema_text = render_titan_upgrade_info_schema(
        titan_upgrades, titan_upgrade_provenance, titan_upgrade_csv_text, titan_upgrade_stats)
    titan_parts_kinds, titan_parts_kind_provenance, titan_parts_kind_stats = load_titan_parts_kind(
        item_names)
    titan_parts_kind_csv_text = render_titan_parts_kind_csv(titan_parts_kinds)
    titan_parts_kind_schema_text = render_titan_parts_kind_schema(
        titan_parts_kinds, titan_parts_kind_provenance, titan_parts_kind_csv_text,
        titan_parts_kind_stats)
    skill_option_lists, skill_option_list_provenance, skill_option_list_stats = (
        load_skill_option_list(skill_ids))
    skill_option_list_csv_text = render_skill_option_list_csv(skill_option_lists)
    skill_option_list_schema_text = render_skill_option_list_schema(
        skill_option_lists, skill_option_list_provenance, skill_option_list_csv_text,
        skill_option_list_stats)
    item_breaks, item_break_provenance, item_break_stats = load_item_break(set(item_names))
    item_break_csv_text = render_item_break_csv(item_breaks)
    item_break_schema_text = render_item_break_schema(
        item_breaks, item_break_provenance, item_break_csv_text, item_break_stats)
    item_reinforce_lists, item_reinforce_list_provenance, item_reinforce_list_stats = (
        load_item_reinforce_list(set(item_names)))
    item_reinforce_list_csv_text = render_item_reinforce_list_csv(item_reinforce_lists)
    item_reinforce_list_schema_text = render_item_reinforce_list_schema(
        item_reinforce_lists, item_reinforce_list_provenance, item_reinforce_list_csv_text,
        item_reinforce_list_stats)
    pet_buff_lists, pet_buff_list_provenance, pet_buff_list_stats = load_pet_buff_list()
    pet_buff_list_csv_text = render_pet_buff_list_csv(pet_buff_lists)
    pet_buff_list_schema_text = render_pet_buff_list_schema(
        pet_buff_lists, pet_buff_list_provenance, pet_buff_list_csv_text, pet_buff_list_stats)
    guild_point_plus_time_lists, guild_point_plus_time_provenance, guild_point_plus_time_stats = (
        load_guild_point_plus_time_list())
    guild_point_plus_time_csv_text = render_guild_point_plus_time_list_csv(
        guild_point_plus_time_lists)
    guild_point_plus_time_schema_text = render_guild_point_plus_time_list_schema(
        guild_point_plus_time_lists, guild_point_plus_time_provenance,
        guild_point_plus_time_csv_text, guild_point_plus_time_stats)
    jobskills, jobskill_provenance, jobskill_stats = load_job_skill()
    jobskill_csv_text = render_job_skill_csv(jobskills)
    jobskill_schema_text = render_job_skill_schema(
        jobskills, jobskill_provenance, jobskill_csv_text, jobskill_stats)
    unique_item_mixes, unique_item_mix_provenance, unique_item_mix_stats = (
        load_unique_item_mix_list())
    unique_item_mix_csv_text = render_unique_item_mix_list_csv(unique_item_mixes)
    unique_item_mix_schema_text = render_unique_item_mix_list_schema(
        unique_item_mixes, unique_item_mix_provenance, unique_item_mix_csv_text,
        unique_item_mix_stats)
    unique_item_options, unique_item_option_provenance, unique_item_option_stats = (
        load_unique_item_option_list(set(item_names)))
    unique_item_option_csv_text = render_unique_item_option_list_csv(unique_item_options)
    unique_item_option_schema_text = render_unique_item_option_list_schema(
        unique_item_options, unique_item_option_provenance, unique_item_option_csv_text,
        unique_item_option_stats)
    skill_area_lists, skill_area_list_provenance, skill_area_list_stats = load_skill_area_list()
    skill_area_list_csv_text = render_skill_area_list_csv(skill_area_lists)
    skill_area_list_schema_text = render_skill_area_list_schema(
        skill_area_lists, skill_area_list_provenance, skill_area_list_csv_text,
        skill_area_list_stats)
    guild_levels, guild_level_provenance, guild_level_stats = load_guild_level()
    guild_level_csv_text = render_guild_level_csv(guild_levels)
    guild_level_schema_text = render_guild_level_schema(
        guild_levels, guild_level_provenance, guild_level_csv_text, guild_level_stats)
    quest_regens, quest_regen_provenance, quest_regen_stats = load_quest_regen(monster_ids)
    quest_regen_csv_text = render_quest_regen_csv(quest_regens)
    quest_regen_schema_text = render_quest_regen_schema(
        quest_regens, quest_regen_provenance, quest_regen_csv_text, quest_regen_stats)
    ins_dg_ranks, ins_dg_rank_provenance, ins_dg_rank_stats = load_ins_dg_rank()
    ins_dg_rank_csv_text = render_ins_dg_rank_csv(ins_dg_ranks)
    ins_dg_rank_schema_text = render_ins_dg_rank_schema(
        ins_dg_ranks, ins_dg_rank_provenance, ins_dg_rank_csv_text, ins_dg_rank_stats)
    full_moon_rates, full_moon_rate_provenance, full_moon_rate_stats = load_full_moon_rate()
    full_moon_rate_csv_text = render_full_moon_rate_csv(full_moon_rates)
    full_moon_rate_schema_text = render_full_moon_rate_schema(
        full_moon_rates, full_moon_rate_provenance, full_moon_rate_csv_text,
        full_moon_rate_stats)
    siege_war_map_infos, siege_war_map_info_provenance, siege_war_map_info_stats = \
        load_siege_war_map_info([preload[0] for preload in preloads])
    siege_war_map_info_csv_text = render_siege_war_map_info_csv(siege_war_map_infos)
    siege_war_map_info_schema_text = render_siege_war_map_info_schema(
        siege_war_map_infos, siege_war_map_info_provenance, siege_war_map_info_csv_text,
        siege_war_map_info_stats)
    suryun_monsters, suryun_monster_provenance, suryun_monster_stats = \
        load_suryun_monster(monster_ids)
    suryun_monster_csv_text = render_suryun_monster_csv(suryun_monsters)
    suryun_monster_schema_text = render_suryun_monster_schema(
        suryun_monsters, suryun_monster_provenance, suryun_monster_csv_text,
        suryun_monster_stats)
    suryun_level_changes, suryun_level_change_provenance, suryun_level_change_stats = \
        load_suryun_level_change()
    suryun_level_change_csv_text = render_suryun_level_change_csv(suryun_level_changes)
    suryun_level_change_schema_text = render_suryun_level_change_schema(
        suryun_level_changes, suryun_level_change_provenance, suryun_level_change_csv_text,
        suryun_level_change_stats)
    pet_merge_lists, pet_merge_list_provenance, pet_merge_list_stats = \
        load_pet_merge_list(item_names)
    pet_merge_list_csv_text = render_pet_merge_list_csv(pet_merge_lists)
    pet_merge_list_schema_text = render_pet_merge_list_schema(
        pet_merge_lists, pet_merge_list_provenance, pet_merge_list_csv_text,
        pet_merge_list_stats)
    pet_lists, pet_list_provenance, pet_list_stats = load_pet_list(pet_merge_lists)
    pet_list_csv_text = render_pet_list_csv(pet_lists)
    pet_list_schema_text = render_pet_list_schema(
        pet_lists, pet_list_provenance, pet_list_csv_text, pet_list_stats)
    avatar_equips, avatar_equip_provenance, avatar_equip_stats = load_avatar_equip(items)
    avatar_equip_csv_text = render_avatar_equip_csv(avatar_equips)
    avatar_equip_schema_text = render_avatar_equip_schema(
        avatar_equips, avatar_equip_provenance, avatar_equip_csv_text, avatar_equip_stats)
    tactic_start_infos, tactic_start_info_provenance, tactic_start_info_stats = \
        load_tactic_start_info()
    tactic_start_info_csv_text = render_tactic_start_info_csv(tactic_start_infos)
    tactic_start_info_schema_text = render_tactic_start_info_schema(
        tactic_start_infos, tactic_start_info_provenance, tactic_start_info_csv_text,
        tactic_start_info_stats)
    titan_lists, titan_list_provenance, titan_list_stats = load_titan_list()
    titan_list_csv_text = render_titan_list_csv(titan_lists)
    titan_list_schema_text = render_titan_list_schema(
        titan_lists, titan_list_provenance, titan_list_csv_text, titan_list_stats)
    auto_hunting_infos, auto_hunting_info_provenance, auto_hunting_info_stats = \
        load_auto_hunting_info(skills)
    auto_hunting_info_csv_text = render_auto_hunting_info_csv(auto_hunting_infos)
    auto_hunting_info_schema_text = render_auto_hunting_info_schema(
        auto_hunting_infos, auto_hunting_info_provenance, auto_hunting_info_csv_text,
        auto_hunting_info_stats)
    tower_of_honor_infos, tower_of_honor_info_provenance, tower_of_honor_info_stats = \
        load_tower_of_honor_info(items)
    tower_of_honor_info_csv_text = render_tower_of_honor_info_csv(tower_of_honor_infos)
    tower_of_honor_info_schema_text = render_tower_of_honor_info_schema(
        tower_of_honor_infos, tower_of_honor_info_provenance, tower_of_honor_info_csv_text,
        tower_of_honor_info_stats)
    titan_mix_lists, titan_mix_list_provenance, titan_mix_list_stats = \
        load_titan_mix_list(items)
    titan_mix_list_csv_text = render_titan_mix_list_csv(titan_mix_lists)
    titan_mix_list_schema_text = render_titan_mix_list_schema(
        titan_mix_lists, titan_mix_list_provenance, titan_mix_list_csv_text,
        titan_mix_list_stats)
    item_mix_lists, item_mix_list_provenance, item_mix_list_stats = \
        load_item_mix_list(items)
    item_mix_list_csv_text = render_item_mix_list_csv(item_mix_lists)
    item_mix_list_schema_text = render_item_mix_list_schema(
        item_mix_lists, item_mix_list_provenance, item_mix_list_csv_text,
        item_mix_list_stats)
    flag_npc_infos, flag_npc_info_provenance, flag_npc_info_stats = load_flag_npc_info()
    flag_npc_info_csv_text = render_flag_npc_info_csv(flag_npc_infos)
    flag_npc_info_schema_text = render_flag_npc_info_schema(
        flag_npc_infos, flag_npc_info_provenance, flag_npc_info_csv_text,
        flag_npc_info_stats)
    pet_speech_lists, pet_speech_list_provenance, pet_speech_list_stats = load_pet_speech_list()
    pet_speech_list_csv_text = render_pet_speech_list_csv(pet_speech_lists)
    pet_speech_list_schema_text = render_pet_speech_list_schema(
        pet_speech_lists, pet_speech_list_provenance, pet_speech_list_csv_text,
        pet_speech_list_stats)
    mod_list_m, mod_list_m_provenance, mod_list_m_stats = \
        load_mod_list(MOD_LIST_M_SPEC)
    mod_list_m_csv_text = render_mod_list_csv(MOD_LIST_M_SPEC, mod_list_m)
    mod_list_m_schema_text = render_mod_list_schema(
        MOD_LIST_M_SPEC, mod_list_m, mod_list_m_provenance, mod_list_m_csv_text,
        mod_list_m_stats)
    mod_list_w, mod_list_w_provenance, mod_list_w_stats = \
        load_mod_list(MOD_LIST_W_SPEC)
    mod_list_w_csv_text = render_mod_list_csv(MOD_LIST_W_SPEC, mod_list_w)
    mod_list_w_schema_text = render_mod_list_schema(
        MOD_LIST_W_SPEC, mod_list_w, mod_list_w_provenance, mod_list_w_csv_text,
        mod_list_w_stats)
    mod_list_t, mod_list_t_provenance, mod_list_t_stats = \
        load_mod_list(MOD_LIST_T_SPEC)
    mod_list_t_csv_text = render_mod_list_csv(MOD_LIST_T_SPEC, mod_list_t)
    mod_list_t_schema_text = render_mod_list_schema(
        MOD_LIST_T_SPEC, mod_list_t, mod_list_t_provenance, mod_list_t_csv_text,
        mod_list_t_stats)
    char_make_lists = {}
    for char_spec in CHAR_MAKE_LIST_SPECS:
        char_rows, char_provenance, char_stats = load_char_make_list(char_spec)
        char_csv_text = render_char_make_list_csv(char_spec, char_rows)
        char_schema_text = render_char_make_list_schema(
            char_spec, char_rows, char_provenance, char_csv_text, char_stats)
        char_make_lists[char_spec["key"]] = {
            "rows": char_rows,
            "provenance": char_provenance,
            "csv_text": char_csv_text,
            "schema_text": char_schema_text,
            "stats": char_stats,
        }
    physique_hair_list, physique_hair_list_provenance, physique_hair_list_stats = \
        load_physique_hair_list()
    physique_hair_list_csv_text = render_physique_hair_list_csv(physique_hair_list)
    physique_hair_list_schema_text = render_physique_hair_list_schema(
        physique_hair_list, physique_hair_list_provenance, physique_hair_list_csv_text,
        physique_hair_list_stats)
    chx_lists = {}
    for chx_spec in CHX_LIST_SPECS:
        chx_rows, chx_provenance, chx_stats = load_chx_list(chx_spec)
        chx_csv_text = render_chx_list_csv(chx_spec, chx_rows)
        chx_schema_text = render_chx_list_schema(
            chx_spec, chx_rows, chx_provenance, chx_csv_text, chx_stats)
        chx_lists[chx_spec["key"]] = {
            "rows": chx_rows,
            "provenance": chx_provenance,
            "csv_text": chx_csv_text,
            "schema_text": chx_schema_text,
            "stats": chx_stats,
        }
    titan_break_list, titan_break_list_provenance, titan_break_list_stats = \
        load_titan_break_list()
    titan_break_list_csv_text = render_titan_break_list_csv(titan_break_list)
    titan_break_list_schema_text = render_titan_break_list_schema(
        titan_break_list, titan_break_list_provenance, titan_break_list_csv_text,
        titan_break_list_stats)
    plus_item_effects, plus_item_effect_provenance, plus_item_effect_stats = \
        load_plus_item_effect()
    plus_item_effect_csv_text = render_plus_item_effect_csv(plus_item_effects)
    plus_item_effect_schema_text = render_plus_item_effect_schema(
        plus_item_effects, plus_item_effect_provenance, plus_item_effect_csv_text,
        plus_item_effect_stats)
    avatar_item_exceptions, avatar_item_exception_provenance, \
        avatar_item_exception_stats = load_avatar_item_exception()
    avatar_item_exception_csv_text = \
        render_avatar_item_exception_csv(avatar_item_exceptions)
    avatar_item_exception_schema_text = render_avatar_item_exception_schema(
        avatar_item_exceptions, avatar_item_exception_provenance,
        avatar_item_exception_csv_text, avatar_item_exception_stats)
    smonster_lists, smonster_list_provenance, smonster_list_stats = \
        load_smonster_list()
    smonster_list_csv_text = render_smonster_list_csv(smonster_lists)
    smonster_list_schema_text = render_smonster_list_schema(
        smonster_lists, smonster_list_provenance, smonster_list_csv_text,
        smonster_list_stats)
    manifest = render_manifest(rows, provenance, csv_text, inventory, items, item_provenance,
                               item_csv_text, item_schema_text, monsters, monster_provenance,
                               monster_csv_text, monster_schema_text, maps, map_provenance,
                               map_csv_text, map_schema_text, skills, skill_provenance,
                               skill_csv_text, skill_schema_text, preloads, preload_provenance,
                               preload_csv_text, preload_schema_text, job_skill_lists,
                               job_skill_provenance, job_skill_csv_text, job_skill_schema_text,
                               titan_rules, titan_rule_provenance, titan_rule_csv_text,
                               titan_rule_schema_text, item_rare_options,
                               item_rare_provenance, item_rare_csv_text, item_rare_schema_text,
                               skill_tree_pairs, skill_tree_provenance, skill_tree_csv_text,
                               skill_tree_schema_text, deal_cash_items, deal_cash_provenance,
                               deal_cash_csv_text, deal_cash_schema_text, titan_upgrades,
                               titan_upgrade_provenance, titan_upgrade_csv_text,
                               titan_upgrade_schema_text, titan_parts_kinds,
                               titan_parts_kind_provenance, titan_parts_kind_csv_text,
                               titan_parts_kind_schema_text, skill_option_lists,
                               skill_option_list_provenance, skill_option_list_csv_text,
                               skill_option_list_schema_text, item_breaks, item_break_provenance,
                               item_break_csv_text, item_break_schema_text,
                               item_reinforce_lists, item_reinforce_list_provenance,
                               item_reinforce_list_csv_text, item_reinforce_list_schema_text,
                               pet_buff_lists, pet_buff_list_provenance, pet_buff_list_csv_text,
                               pet_buff_list_schema_text, guild_point_plus_time_lists,
                               guild_point_plus_time_provenance, guild_point_plus_time_csv_text,
                               guild_point_plus_time_schema_text, jobskills,
                               jobskill_provenance, jobskill_csv_text, jobskill_schema_text,
                               unique_item_mixes, unique_item_mix_provenance,
                               unique_item_mix_csv_text, unique_item_mix_schema_text,
                               unique_item_options, unique_item_option_provenance,
                               unique_item_option_csv_text, unique_item_option_schema_text,
                               skill_area_lists, skill_area_list_provenance,
                               skill_area_list_csv_text, skill_area_list_schema_text,
                               guild_levels, guild_level_provenance, guild_level_csv_text,
                               guild_level_schema_text, quest_regens, quest_regen_provenance,
                               quest_regen_csv_text, quest_regen_schema_text, ins_dg_ranks,
                               ins_dg_rank_provenance, ins_dg_rank_csv_text,
                               ins_dg_rank_schema_text, full_moon_rates,
                               full_moon_rate_provenance, full_moon_rate_csv_text,
                               full_moon_rate_schema_text, siege_war_map_infos,
                               siege_war_map_info_provenance, siege_war_map_info_csv_text,
                               siege_war_map_info_schema_text, suryun_monsters,
                               suryun_monster_provenance, suryun_monster_csv_text,
                               suryun_monster_schema_text, suryun_level_changes,
                               suryun_level_change_provenance, suryun_level_change_csv_text,
                               suryun_level_change_schema_text, pet_merge_lists,
                               pet_merge_list_provenance, pet_merge_list_csv_text,
                               pet_merge_list_schema_text, pet_lists, pet_list_provenance,
                               pet_list_csv_text, pet_list_schema_text, avatar_equips,
                               avatar_equip_provenance, avatar_equip_csv_text,
                               avatar_equip_schema_text, tactic_start_infos,
                               tactic_start_info_provenance, tactic_start_info_csv_text,
                               tactic_start_info_schema_text, titan_lists,
                               titan_list_provenance, titan_list_csv_text,
                               titan_list_schema_text, auto_hunting_infos,
                               auto_hunting_info_provenance, auto_hunting_info_csv_text,
                               auto_hunting_info_schema_text, tower_of_honor_infos,
                               tower_of_honor_info_provenance, tower_of_honor_info_csv_text,
                               tower_of_honor_info_schema_text, titan_mix_lists,
                               titan_mix_list_provenance, titan_mix_list_csv_text,
                               titan_mix_list_schema_text, item_mix_lists,
                               item_mix_list_provenance, item_mix_list_csv_text,
                               item_mix_list_schema_text, flag_npc_infos,
                               flag_npc_info_provenance, flag_npc_info_csv_text,
                               flag_npc_info_schema_text, pet_speech_lists,
                               pet_speech_list_provenance, pet_speech_list_csv_text,
                               pet_speech_list_schema_text, mod_list_m,
                               mod_list_m_provenance, mod_list_m_csv_text,
                               mod_list_m_schema_text, mod_list_w,
                               mod_list_w_provenance, mod_list_w_csv_text,
                               mod_list_w_schema_text, mod_list_t,
                               mod_list_t_provenance, mod_list_t_csv_text,
                               mod_list_t_schema_text, char_make_lists,
                               physique_hair_list, physique_hair_list_provenance,
                               physique_hair_list_csv_text,
                               physique_hair_list_schema_text, chx_lists,
                               titan_break_list, titan_break_list_provenance,
                               titan_break_list_csv_text, titan_break_list_schema_text,
                               plus_item_effects, plus_item_effect_provenance,
                               plus_item_effect_csv_text, plus_item_effect_schema_text,
                               avatar_item_exceptions, avatar_item_exception_provenance,
                               avatar_item_exception_csv_text,
                               avatar_item_exception_schema_text, smonster_lists,
                               smonster_list_provenance, smonster_list_csv_text,
                               smonster_list_schema_text)
    outputs = {
        INVENTORY_PATH: json.dumps(inventory, ensure_ascii=True, indent=1, sort_keys=True) + "\n",
        LEVEL_EXP_CSV: csv_text,
        ITEM_CSV: item_csv_text,
        ITEM_SCHEMA_PATH: item_schema_text,
        MONSTER_CSV: monster_csv_text,
        MONSTER_SCHEMA_PATH: monster_schema_text,
        IN_MAP_CSV: map_csv_text,
        IN_MAP_SCHEMA_PATH: map_schema_text,
        SKILL_CSV: skill_csv_text,
        SKILL_SCHEMA_PATH: skill_schema_text,
        PRELOAD_CSV: preload_csv_text,
        PRELOAD_SCHEMA_PATH: preload_schema_text,
        JOB_SKILL_CSV: job_skill_csv_text,
        JOB_SKILL_SCHEMA_PATH: job_skill_schema_text,
        TITAN_RULE_CSV: titan_rule_csv_text,
        TITAN_RULE_SCHEMA_PATH: titan_rule_schema_text,
        ITEM_RARE_CSV: item_rare_csv_text,
        ITEM_RARE_SCHEMA_PATH: item_rare_schema_text,
        SKILL_TREE_CSV: skill_tree_csv_text,
        SKILL_TREE_SCHEMA_PATH: skill_tree_schema_text,
        DEAL_CASH_CSV: deal_cash_csv_text,
        DEAL_CASH_SCHEMA_PATH: deal_cash_schema_text,
        TITAN_UPGRADE_CSV: titan_upgrade_csv_text,
        TITAN_UPGRADE_SCHEMA_PATH: titan_upgrade_schema_text,
        TITAN_PARTS_KIND_CSV: titan_parts_kind_csv_text,
        TITAN_PARTS_KIND_SCHEMA_PATH: titan_parts_kind_schema_text,
        SKILL_OPTION_CSV: skill_option_list_csv_text,
        SKILL_OPTION_SCHEMA_PATH: skill_option_list_schema_text,
        ITEM_BREAK_CSV: item_break_csv_text,
        ITEM_BREAK_SCHEMA_PATH: item_break_schema_text,
        ITEM_REINFORCE_LIST_CSV: item_reinforce_list_csv_text,
        ITEM_REINFORCE_LIST_SCHEMA_PATH: item_reinforce_list_schema_text,
        PET_BUFF_LIST_CSV: pet_buff_list_csv_text,
        PET_BUFF_LIST_SCHEMA_PATH: pet_buff_list_schema_text,
        GUILD_POINT_PLUS_TIME_CSV: guild_point_plus_time_csv_text,
        GUILD_POINT_PLUS_TIME_SCHEMA_PATH: guild_point_plus_time_schema_text,
        JOBSKILL_CSV: jobskill_csv_text,
        JOBSKILL_SCHEMA_PATH: jobskill_schema_text,
        UNIQUE_ITEM_MIX_CSV: unique_item_mix_csv_text,
        UNIQUE_ITEM_MIX_SCHEMA_PATH: unique_item_mix_schema_text,
        UNIQUE_ITEM_OPTION_CSV: unique_item_option_csv_text,
        UNIQUE_ITEM_OPTION_SCHEMA_PATH: unique_item_option_schema_text,
        SKILL_AREA_LIST_CSV: skill_area_list_csv_text,
        SKILL_AREA_LIST_SCHEMA_PATH: skill_area_list_schema_text,
        GUILD_LEVEL_CSV: guild_level_csv_text,
        GUILD_LEVEL_SCHEMA_PATH: guild_level_schema_text,
        QUEST_REGEN_CSV: quest_regen_csv_text,
        QUEST_REGEN_SCHEMA_PATH: quest_regen_schema_text,
        INS_DG_RANK_CSV: ins_dg_rank_csv_text,
        INS_DG_RANK_SCHEMA_PATH: ins_dg_rank_schema_text,
        FULL_MOON_RATE_CSV: full_moon_rate_csv_text,
        FULL_MOON_RATE_SCHEMA_PATH: full_moon_rate_schema_text,
        SIEGE_WAR_MAP_INFO_CSV: siege_war_map_info_csv_text,
        SIEGE_WAR_MAP_INFO_SCHEMA_PATH: siege_war_map_info_schema_text,
        SURYUN_MONSTER_CSV: suryun_monster_csv_text,
        SURYUN_MONSTER_SCHEMA_PATH: suryun_monster_schema_text,
        SURYUN_LEVEL_CHANGE_CSV: suryun_level_change_csv_text,
        SURYUN_LEVEL_CHANGE_SCHEMA_PATH: suryun_level_change_schema_text,
        PET_MERGE_LIST_CSV: pet_merge_list_csv_text,
        PET_MERGE_LIST_SCHEMA_PATH: pet_merge_list_schema_text,
        PET_LIST_CSV: pet_list_csv_text,
        PET_LIST_SCHEMA_PATH: pet_list_schema_text,
        AVATAR_EQUIP_CSV: avatar_equip_csv_text,
        AVATAR_EQUIP_SCHEMA_PATH: avatar_equip_schema_text,
        TACTIC_START_INFO_CSV: tactic_start_info_csv_text,
        TACTIC_START_INFO_SCHEMA_PATH: tactic_start_info_schema_text,
        TITAN_LIST_CSV: titan_list_csv_text,
        TITAN_LIST_SCHEMA_PATH: titan_list_schema_text,
        AUTO_HUNTING_CSV: auto_hunting_info_csv_text,
        AUTO_HUNTING_SCHEMA_PATH: auto_hunting_info_schema_text,
        TOWER_OF_HONOR_CSV: tower_of_honor_info_csv_text,
        TOWER_OF_HONOR_SCHEMA_PATH: tower_of_honor_info_schema_text,
        TITAN_MIX_CSV: titan_mix_list_csv_text,
        TITAN_MIX_SCHEMA_PATH: titan_mix_list_schema_text,
        ITEM_MIX_CSV: item_mix_list_csv_text,
        ITEM_MIX_SCHEMA_PATH: item_mix_list_schema_text,
        FLAG_NPC_INFO_CSV: flag_npc_info_csv_text,
        FLAG_NPC_INFO_SCHEMA_PATH: flag_npc_info_schema_text,
        PET_SPEECH_LIST_CSV: pet_speech_list_csv_text,
        PET_SPEECH_LIST_SCHEMA_PATH: pet_speech_list_schema_text,
        MOD_LIST_M_CSV: mod_list_m_csv_text,
        MOD_LIST_M_SCHEMA_PATH: mod_list_m_schema_text,
        MOD_LIST_W_CSV: mod_list_w_csv_text,
        MOD_LIST_W_SCHEMA_PATH: mod_list_w_schema_text,
        MOD_LIST_T_CSV: mod_list_t_csv_text,
        MOD_LIST_T_SCHEMA_PATH: mod_list_t_schema_text,
        CHAR_MAKE_LIST_M_CSV: char_make_lists["face_list_m"]["csv_text"],
        CHAR_MAKE_LIST_M_SCHEMA_PATH: char_make_lists["face_list_m"]["schema_text"],
        CHAR_MAKE_LIST_W_CSV: char_make_lists["face_list_w"]["csv_text"],
        CHAR_MAKE_LIST_W_SCHEMA_PATH: char_make_lists["face_list_w"]["schema_text"],
        HAIR_LIST_M_CSV: char_make_lists["hair_list_m"]["csv_text"],
        HAIR_LIST_M_SCHEMA_PATH: char_make_lists["hair_list_m"]["schema_text"],
        HAIR_LIST_W_CSV: char_make_lists["hair_list_w"]["csv_text"],
        HAIR_LIST_W_SCHEMA_PATH: char_make_lists["hair_list_w"]["schema_text"],
        PHYSIQUE_HAIR_LIST_CSV: physique_hair_list_csv_text,
        PHYSIQUE_HAIR_LIST_SCHEMA_PATH: physique_hair_list_schema_text,
        ITEM_CHX_LIST_CSV: chx_lists["item_chx_list"]["csv_text"],
        ITEM_CHX_LIST_SCHEMA_PATH: chx_lists["item_chx_list"]["schema_text"],
        NPC_CHX_LIST_CSV: chx_lists["npc_chx_list"]["csv_text"],
        NPC_CHX_LIST_SCHEMA_PATH: chx_lists["npc_chx_list"]["schema_text"],
        TITAN_BREAK_LIST_CSV: titan_break_list_csv_text,
        TITAN_BREAK_LIST_SCHEMA_PATH: titan_break_list_schema_text,
        PLUS_ITEM_EFFECT_CSV: plus_item_effect_csv_text,
        PLUS_ITEM_EFFECT_SCHEMA_PATH: plus_item_effect_schema_text,
        AVATAR_ITEM_EXCEPTION_CSV: avatar_item_exception_csv_text,
        AVATAR_ITEM_EXCEPTION_SCHEMA_PATH: avatar_item_exception_schema_text,
        SMONSTER_LIST_CSV: smonster_list_csv_text,
        SMONSTER_LIST_SCHEMA_PATH: smonster_list_schema_text,
        MANIFEST_PATH: json.dumps(manifest, ensure_ascii=True, indent=1, sort_keys=True) + "\n",
    }
    return (outputs, inventory, rows, items, monsters, maps, skills, preloads, job_skill_lists,
            titan_rules, item_rare_options, skill_tree_pairs, deal_cash_items, titan_upgrades,
            titan_parts_kinds, skill_option_lists, item_breaks, item_reinforce_lists,
            pet_buff_lists, guild_point_plus_time_lists, jobskills, unique_item_mixes,
            unique_item_options, skill_area_lists, guild_levels, quest_regens, ins_dg_ranks,
            full_moon_rates, siege_war_map_infos, suryun_monsters, suryun_level_changes,
            pet_merge_lists, pet_lists, avatar_equips, tactic_start_infos, titan_lists,
            auto_hunting_infos, tower_of_honor_infos, titan_mix_lists, item_mix_lists,
            flag_npc_infos, pet_speech_lists, mod_list_m, mod_list_w, mod_list_t,
            char_make_lists, physique_hair_list, chx_lists, titan_break_list,
            plus_item_effects, avatar_item_exceptions, smonster_lists, manifest)


def status_line(inventory, rows, items, monsters, maps, skills, preloads, job_skill_lists,
                titan_rules, item_rare_options, skill_tree_pairs, deal_cash_items,
                titan_upgrades, titan_parts_kinds, skill_option_lists, item_breaks,
                item_reinforce_lists, pet_buff_lists, guild_point_plus_time_lists, jobskills,
                unique_item_mixes, unique_item_options, skill_area_lists, guild_levels,
                quest_regens, ins_dg_ranks, full_moon_rates, siege_war_map_infos,
                suryun_monsters, suryun_level_changes, pet_merge_lists, pet_lists,
                avatar_equips, tactic_start_infos, titan_lists, auto_hunting_infos,
                tower_of_honor_infos, titan_mix_lists, item_mix_lists, flag_npc_infos,
                pet_speech_lists, mod_list_m, mod_list_w, mod_list_t, char_make_lists,
                physique_hair_list, chx_lists, titan_break_list, plus_item_effects,
                avatar_item_exceptions, smonster_lists):
    counts = inventory["counts"]
    return ("AUTHORITATIVE_TABLES: PASS files=%d decoded=%d blocked=%d level_exp_rows=%d "
            "item_rows=%d monster_rows=%d monster_in_map_rows=%d skill_rows=%d preload_rows=%d "
            "job_skill_list_rows=%d titan_rule_rows=%d item_rare_option_info_rows=%d "
            "skill_tree_rows=%d deal_cash_item_rows=%d titan_upgrade_rows=%d "
            "titan_parts_kind_rows=%d skill_option_list_rows=%d item_break_rows=%d "
            "item_reinforce_list_rows=%d pet_buff_list_rows=%d guild_point_plus_time_list_rows=%d"
            " job_skill_rows=%d unique_item_mix_list_rows=%d unique_item_option_list_rows=%d"
            " skill_area_list_rows=%d guild_level_rows=%d quest_regen_rows=%d"
            " ins_dg_rank_rows=%d fullmoon_rate_rows=%d siege_war_map_info_rows=%d"
            " suryun_monster_rows=%d suryun_level_change_rows=%d pet_merge_list_rows=%d"
            " pet_list_rows=%d avatar_equip_rows=%d tactic_start_info_rows=%d"
            " titan_list_rows=%d auto_hunting_info_rows=%d tower_of_honor_info_rows=%d"
            " titan_mix_list_rows=%d item_mix_list_rows=%d flag_npc_info_rows=%d"
            " pet_speech_list_rows=%d mod_list_m_rows=%d mod_list_w_rows=%d"
            " mod_list_t_rows=%d char_make_list_rows=%d physique_hair_list_rows=%d"
            " item_chx_list_rows=%d npc_chx_list_rows=%d titan_break_list_rows=%d"
            " plus_item_effect_rows=%d avatar_item_exception_rows=%d "
            "smonster_list_rows=%d"
            % (counts["files"], counts["decoded"], counts["blocked"], len(rows), len(items),
               len(monsters), len(maps), len(skills), len(preloads), len(job_skill_lists),
               len(titan_rules), len(item_rare_options), len(skill_tree_pairs),
               len(deal_cash_items), len(titan_upgrades), len(titan_parts_kinds),
               len(skill_option_lists), len(item_breaks), len(item_reinforce_lists),
               len(pet_buff_lists), len(guild_point_plus_time_lists), len(jobskills),
               len(unique_item_mixes), len(unique_item_options), len(skill_area_lists),
               len(guild_levels), len(quest_regens), len(ins_dg_ranks), len(full_moon_rates),
               len(siege_war_map_infos), len(suryun_monsters), len(suryun_level_changes),
               len(pet_merge_lists), len(pet_lists), len(avatar_equips),
               len(tactic_start_infos), len(titan_lists), len(auto_hunting_infos),
               len(tower_of_honor_infos), len(titan_mix_lists), len(item_mix_lists),
               len(flag_npc_infos), len(pet_speech_lists), len(mod_list_m),
               len(mod_list_w), len(mod_list_t), len(char_make_lists),
               len(physique_hair_list), len(chx_lists["item_chx_list"]["rows"]),
               len(chx_lists["npc_chx_list"]["rows"]), len(titan_break_list),
               len(plus_item_effects), len(avatar_item_exceptions), len(smonster_lists)))


def write_outputs(outputs):
    os.makedirs(DATA_DIR, exist_ok=True)
    for path, text in outputs.items():
        with io.open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        log("wrote %s" % os.path.relpath(path, PROJECT).replace("\\", "/"))


def check_outputs(outputs, inventory, rows, items, monsters, maps, skills, preloads,
                  job_skill_lists, titan_rules, item_rare_options, skill_tree_pairs,
                  deal_cash_items, titan_upgrades, titan_parts_kinds, skill_option_lists,
                  item_breaks, item_reinforce_lists, pet_buff_lists,
                  guild_point_plus_time_lists, jobskills, unique_item_mixes,
                  unique_item_options, skill_area_lists, guild_levels, quest_regens,
                  ins_dg_ranks, full_moon_rates, siege_war_map_infos, suryun_monsters,
                  suryun_level_changes, pet_merge_lists, pet_lists, avatar_equips,
                  tactic_start_infos, titan_lists, auto_hunting_infos,
                  tower_of_honor_infos, titan_mix_lists, item_mix_lists, flag_npc_infos,
                  pet_speech_lists, mod_list_m, mod_list_w, mod_list_t, char_make_lists,
                  physique_hair_list, chx_lists, titan_break_list, plus_item_effects,
                  avatar_item_exceptions, smonster_lists):
    problems = []
    for path, expected in outputs.items():
        rel = os.path.relpath(path, PROJECT).replace("\\", "/")
        if not os.path.exists(path):
            problems.append("missing %s" % rel)
            continue
        with io.open(path, encoding="utf-8", newline="") as handle:
            current = handle.read().replace("\r\n", "\n")
        if current != expected:
            problems.append("OUT OF DATE: %s" % rel)
    if problems:
        for problem in problems:
            log("PROBLEM: %s" % problem)
        log("AUTHORITATIVE_TABLES: FAIL problems=%d" % len(problems))
        return 1
    counts = inventory["counts"]
    log("inventory: %d file(s) decoded=%d blocked=%d (by base %s)" % (
        counts["files"], counts["decoded"], counts["blocked"],
        ", ".join("%s=%d" % (key, counts["by_version_base"][key])
                  for key in sorted(counts["by_version_base"]))))
    log("LevelExp : %d rows, Level %d..%d, ExpRequired %d..%d" % (
        len(rows), rows[0][0], rows[-1][0], rows[0][1], rows[-1][1]))
    log("ItemList : %d rows, ItemId %d..%d, Part3DType %d..%d" % (
        len(items), min(i[0] for i in items), max(i[0] for i in items),
        min(i[2] for i in items), max(i[2] for i in items)))
    log("MonsterList : %d rows, MonsterId %d..%d, ChxName %d distinct, skills %d/%d" % (
        len(monsters), min(m[0] for m in monsters), max(m[0] for m in monsters),
        len(set(m[2] for m in monsters)),
        sum(1 for m in monsters if m[3] != 0), sum(1 for m in monsters if m[4] != 0)))
    log("MonsterInMap : %d rows, MapId %d..%d, RangeMin/Max %d..%d" % (
        len(maps), min(m[0] for m in maps), max(m[0] for m in maps),
        min(m[2] for m in maps), max(m[3] for m in maps)))
    log("SkillList : %d rows, SkillId %d..%d, effect refs %d/%d/%d" % (
        len(skills), min(s[0] for s in skills), max(s[0] for s in skills),
        sum(1 for s in skills if s[2] != "0"), sum(1 for s in skills if s[3] != "0"),
        sum(1 for s in skills if s[4] != "0")))
    monster_ids = set(monster[0] for monster in monsters)
    preload_values = [value for item in preloads for value in item[2]]
    preload_hits = sum(1 for value in preload_values if value in monster_ids)
    log("PreLoad : %d rows, MapId %d..%d, monster refs %d/%d (distinct %d)" % (
        len(preloads), min(p[0] for p in preloads), max(p[0] for p in preloads),
        preload_hits, len(preload_values), len(set(preload_values))))
    skill_ids = set(skill[0] for skill in skills)
    job_skill_values = [value for item in job_skill_lists for value in item[2]]
    job_skill_hits = sum(1 for value in job_skill_values if value in skill_ids)
    log("JobSkillList : %d rows, keywords %s, skill refs %d/%d (distinct %d)" % (
        len(job_skill_lists), "/".join(keyword.lstrip("#") for keyword, _, _ in job_skill_lists),
        job_skill_hits, len(job_skill_values), len(set(job_skill_values))))
    titan_names = sorted(name for name, _ in titan_rules)
    titan_values = [value for _, value in titan_rules]
    log("TitanRule : %d rows, RuleName %s..%s, Value %d..%d" % (
        len(titan_rules), titan_names[0].lstrip("#"), titan_names[-1].lstrip("#"),
        min(titan_values), max(titan_values)))
    rare_values = [value for _, _, values in item_rare_options for value in values]
    log("ItemRareOptionInfo : %d rows, kinds %s..%s, sections %d, stats %d, "
        "values %d (distinct %d, %d..%d)" % (
            len(item_rare_options), item_rare_options[0][0].lstrip("#"),
            item_rare_options[-1][0].lstrip("#"),
            len(set(section for _, section, _ in item_rare_options)), ITEM_RARE_STATS,
            len(rare_values), len(set(rare_values)), min(rare_values), max(rare_values)))
    skill_id_set = set(skill[0] for skill in skills)
    tree_ids = [row[1] for row in skill_tree_pairs]
    true_ids = [row[2] for row in skill_tree_pairs]
    tree_hits = sum(1 for value in tree_ids + true_ids if value in skill_id_set)
    log("SkillTree : %d rows, SkillId %d..%d, TrueSkillId %d..%d, skill refs %d/%d" % (
        len(skill_tree_pairs), min(tree_ids), max(tree_ids), min(true_ids), max(true_ids),
        tree_hits, len(tree_ids) + len(true_ids)))
    item_ids = set(item[0] for item in items)
    deal_cash_ids = [row[0] for row in deal_cash_items]
    deal_cash_item_refs = [row[4] for row in deal_cash_items]
    deal_cash_hits = sum(1 for value in deal_cash_item_refs if value in item_ids)
    log("DealCashItem : %d rows, CashID %d..%d, tabs %d, ItemIdx refs %d/%d (distinct %d)" % (
        len(deal_cash_items), min(deal_cash_ids), max(deal_cash_ids),
        len(set(row[1] for row in deal_cash_items)), deal_cash_hits,
        len(deal_cash_item_refs), len(set(deal_cash_item_refs))))
    tu_ids = [row[0] for row in titan_upgrades]
    tu_next_set = set(row[1] for row in titan_upgrades if row[1] != 0)
    tu_roots = [value for value in tu_ids if value not in tu_next_set]
    tu_next_map = dict((row[0], row[1]) for row in titan_upgrades)
    tu_lengths = {}
    for root in tu_roots:
        length = 1
        node = root
        while tu_next_map[node] != 0:
            node = tu_next_map[node]
            length += 1
        tu_lengths[length] = tu_lengths.get(length, 0) + 1
    tu_materials = sorted(set(row[k] for row in titan_upgrades
                              for k in (4, 6, 8, 10) if row[k] != 0))
    tu_material_hits = sum(1 for value in tu_materials if value in item_ids)
    log("TitanUpgradeInfo : %d rows, UpgradeId %d..%d, chains %d (%s), materials %d/%d" % (
        len(titan_upgrades), min(tu_ids), max(tu_ids), len(tu_roots),
        " + ".join("%dx%d" % (tu_lengths[key], key)
                   for key in sorted(tu_lengths, reverse=True)),
        tu_material_hits, len(tu_materials)))
    tpk_ids = [row[0] for row in titan_parts_kinds]
    tpk_kinds = {}
    tpk_groups = {}
    for row in titan_parts_kinds:
        tpk_kinds[row[1]] = tpk_kinds.get(row[1], 0) + 1
        tpk_groups[row[2]] = tpk_groups.get(row[2], 0) + 1
    tpk_sizes = {}
    for size in tpk_groups.values():
        tpk_sizes[size] = tpk_sizes.get(size, 0) + 1
    tpk_item_hits = sum(1 for row in titan_parts_kinds if row[0] in item_ids)
    log("TitanPartsKind : %d rows, ItemId %d..%d, kinds %d..%d (%s each), roots %d (%s), "
        "item hits %d/%d" % (
            len(titan_parts_kinds), min(tpk_ids), max(tpk_ids), min(tpk_kinds), max(tpk_kinds),
            "/".join(str(tpk_kinds[key]) for key in sorted(tpk_kinds)),
            len(tpk_groups),
            " + ".join("%dx%d" % (tpk_sizes[key], key)
                       for key in sorted(tpk_sizes, reverse=True)),
            tpk_item_hits, len(tpk_ids)))
    so_ids = [row[0] for row in skill_option_lists]
    so_tiers = {}
    so_attr = {}
    so_full = 0
    so_short = 0
    for row in skill_option_lists:
        so_tiers[row[1]] = so_tiers.get(row[1], 0) + 1
        count = 0
        for slot in range(4):
            attr = row[5 + slot * 2]
            if attr:
                count += 1
                so_attr[attr] = so_attr.get(attr, 0) + 1
        if count == 4:
            so_full += 1
        else:
            so_short += 1
    so_groups = len(set((row[1], row[2]) for row in skill_option_lists))
    so_skill_hits = sum(1 for row in skill_option_lists if row[4] in skill_id_set)
    log("SkillOptionList : %d rows, OptionId %d..%d, Tier {%s}, groups %d, pairs %d/%d, "
        "attr hits %s, OptionSkillId in SkillList %d/%d" % (
            len(skill_option_lists), min(so_ids), max(so_ids),
            ", ".join("%d:%d" % (key, so_tiers[key]) for key in sorted(so_tiers)),
            so_groups, so_full, so_short,
            "/".join(str(so_attr.get(code, 0)) for code in sorted(so_attr)),
            so_skill_hits, len(skill_option_lists)))
    ib_item_ids = set(row[0] for row in item_breaks)
    ib_target_ids = [row[3] for row in item_breaks]
    ib_target_set = set(ib_target_ids)
    ib_amounts = [row[2] for row in item_breaks]
    ib_item_hits = sum(1 for row in item_breaks if row[0] in item_ids)
    ib_target_hits = sum(1 for value in ib_target_ids if value in item_ids)
    ib_also_rows = len(ib_item_ids & ib_target_set)
    log("ItemBreak : %d rows, ItemId %d..%d, Amount %d..%d, targets %d (%d..%d), "
        "item refs %d/%d (%d ids also rows)" % (
            len(item_breaks), min(ib_item_ids), max(ib_item_ids), min(ib_amounts),
            max(ib_amounts), len(ib_target_set), min(ib_target_ids), max(ib_target_ids),
            ib_item_hits + ib_target_hits, len(item_breaks) * 2, ib_also_rows))
    ir_ids = [row[0] for row in item_reinforce_lists]
    ir_codes = [row[1] for row in item_reinforce_lists]
    ir_value1 = set(row[2] for row in item_reinforce_lists)
    ir_value2 = set(row[3] for row in item_reinforce_lists)
    ir_hits = sum(1 for row in item_reinforce_lists if row[0] in item_ids)
    log("ItemReinforceList : %d rows, ItemId %d..%d, Code %d..%d, Value1 %d distinct, "
        "Value2 %d distinct, item refs %d/%d" % (
            len(item_reinforce_lists), min(ir_ids), max(ir_ids), min(ir_codes), max(ir_codes),
            len(ir_value1), len(ir_value2), ir_hits, len(ir_ids)))
    pb_ids = [row[0] for row in pet_buff_lists]
    pb_groups = set(row[2] for row in pet_buff_lists)
    pb_value1 = set(row[3] for row in pet_buff_lists)
    pb_value2 = set(row[4] for row in pet_buff_lists)
    pb_zero = sum(1 for row in pet_buff_lists if row[5] == 0)
    log("PetBuffList : %d rows, EntryId %d..%d, GroupId %d distinct, Value1 %d distinct, "
        "Value2 %d distinct, zero flag %d/%d" % (
            len(pet_buff_lists), min(pb_ids), max(pb_ids), len(pb_groups), len(pb_value1),
            len(pb_value2), pb_zero, len(pb_ids)))
    gp_ids = [row[0] for row in guild_point_plus_time_lists]
    gp_kinds = [row[1] for row in guild_point_plus_time_lists]
    gp_v2 = sorted(set(row[4] for row in guild_point_plus_time_lists))
    gp_v3 = sorted(set(row[5] for row in guild_point_plus_time_lists),
                   reverse=True)
    gp_name_matches = sum(
        1 for row in guild_point_plus_time_lists
        if "".join(ch for ch in row[2] if ch.isdigit()) == str(row[5]))
    gp_v1 = sorted(set(row[3] for row in guild_point_plus_time_lists))
    log("GuildPointPlusTimeList : %d rows, EntryId %d..%d, Kind %d..%d, Value1 {%s}, "
        "Value2 {%s}, Value3 {%s}, name percent matches %d/%d" % (
            len(guild_point_plus_time_lists), min(gp_ids), max(gp_ids), min(gp_kinds),
            max(gp_kinds), ", ".join(str(value) for value in gp_v1),
            ", ".join(str(value) for value in gp_v2),
            ", ".join(str(value) for value in gp_v3),
            gp_name_matches, len(guild_point_plus_time_lists)))
    js_zero = [field for field in range(1, JOBSKILL_SOURCE_FIELDS)
               if all(row[field] == 0 for row in jobskills)]
    log("JobSkill : %d rows, EntryId %d..%d, Value1 %d..%d, Value3 %d..%d, Value5 %d..%d, "
        "Value8 %d..%d, Value11 %d..%d, Value13 %d..%d, zero columns %s" % (
            len(jobskills), jobskills[0][0], jobskills[-1][0],
            min(row[1] for row in jobskills), max(row[1] for row in jobskills),
            min(row[3] for row in jobskills), max(row[3] for row in jobskills),
            min(row[5] for row in jobskills), max(row[5] for row in jobskills),
            min(row[8] for row in jobskills), max(row[8] for row in jobskills),
            min(row[11] for row in jobskills), max(row[11] for row in jobskills),
            min(row[13] for row in jobskills), max(row[13] for row in jobskills),
            "/".join(str(field) for field in js_zero)))
    um_ids = [row[0] for row in unique_item_mixes]
    um_bases = set(row[2] for row in unique_item_mixes)
    um_sums = set(sum(row[field] for field in range(1, UNIQUE_ITEM_MIX_SOURCE_FIELDS, 2))
                  for row in unique_item_mixes)
    um_sum_hits = sum(
        1 for row in unique_item_mixes
        if sum(row[field] for field in range(1, UNIQUE_ITEM_MIX_SOURCE_FIELDS, 2))
        == UNIQUE_ITEM_MIX_COUNT_SUM)
    log("UniqueItemMixList : %d rows, ResultItemId %d..%d, BaseItemId %d distinct, counts sum %d "
        "on %d/%d" % (
            len(unique_item_mixes), min(um_ids), max(um_ids), len(um_bases),
            min(um_sums), um_sum_hits, len(unique_item_mixes)))
    uo_ids = [row[0] for row in unique_item_options]
    uo_models = [row[1] for row in unique_item_options]
    uo_flag1 = [row[3] for row in unique_item_options]
    uo_flag2 = [row[4] for row in unique_item_options]
    uo_mix = [row[5] for row in unique_item_options if row[5] != 0]
    uo_zero_columns = [column for column in range(1, UNIQUE_ITEM_OPTION_SOURCE_FIELDS)
                       if all(row[column] == 0 for row in unique_item_options)]
    log("UniqueItemOptionList : %d rows, OptionId %d..%d, ModelFile %d distinct (nofile %d), "
        "Flag1 0/%d 1/%d, Flag2 0/%d 1/%d, MixBaseId nonzero %d/%d (%d distinct), zero columns %s"
        % (len(unique_item_options), min(uo_ids), max(uo_ids), len(set(uo_models)),
           uo_models.count("nofile"), uo_flag1.count(0), uo_flag1.count(1),
           uo_flag2.count(0), uo_flag2.count(1), len(uo_mix), len(unique_item_options),
           len(set(uo_mix)), "/".join(str(column) for column in uo_zero_columns)))
    sa_ids = [row[0] for row in skill_area_lists]
    sa_paths = [row[1] for row in skill_area_lists]
    sa_present, sa_exact, _sa_disk = _skill_area_disk_check(sa_paths)
    log("SkillAreaList : %d rows, SkillAreaId %d..%d, FilePath %d distinct, paths exist %d/%d "
        "(exact case %d/%d)" % (
            len(skill_area_lists), min(sa_ids), max(sa_ids), len(set(sa_paths)),
            sa_present, len(sa_paths), sa_exact, len(sa_paths)))
    gl_ids = [row[0] for row in guild_levels]
    gl_values = [row[1] for row in guild_levels]
    log("GuildLevel : %d rows, EntryId %d..%d, Value %d..%d (%d distinct, ascending %s)" % (
        len(guild_levels), min(gl_ids), max(gl_ids), min(gl_values), max(gl_values),
        len(set(gl_values)),
        all(gl_values[i] < gl_values[i + 1] for i in range(len(gl_values) - 1))))
    qr_ids = [row[0] for row in quest_regens]
    qr_monsters = [row[3] for row in quest_regens]
    qr_radius = sorted(set(row[4] for row in quest_regens))
    qr_onepos = set((row[5], row[6]) for row in quest_regens)
    qr_hits = sum(1 for value in qr_monsters if value in monster_ids)
    log("QuestRegen : %d rows, Regentype %d..%d, MonsterId %d distinct, monster refs %d/%d, "
        "Radius {%s}, OnePos pairs %d distinct" % (
            len(quest_regens), min(qr_ids), max(qr_ids), len(set(qr_monsters)),
            qr_hits, len(qr_monsters), ", ".join(str(value) for value in qr_radius),
            len(qr_onepos)))
    log("InsDGRankStandard : %d rows, EntryId %d..%d, Value %d..%d, distinct rows %d, "
        "rows equal to row1 %s" % (
            len(ins_dg_ranks), min(row[0] for row in ins_dg_ranks),
            max(row[0] for row in ins_dg_ranks),
            min(value for row in ins_dg_ranks for value in row[1:]),
            max(value for row in ins_dg_ranks for value in row[1:]),
            len(set(row[1:] for row in ins_dg_ranks)),
            "/".join(str(row[0]) for row in ins_dg_ranks
                     if row[1:] == ins_dg_ranks[0][1:])))
    fmr_keys = [key for key, _ in full_moon_rates]
    fmr_values = [value for _, value in full_moon_rates]
    log("FullMoonRate : %d rows, Key %s, Value %s" % (
        len(full_moon_rates), "/".join(fmr_keys),
        "/".join(str(value) for value in fmr_values)))
    log("SiegeWarMapInfo : %d rows, Directive %s, MapId %s, Kind %s, Value %s" % (
        len(siege_war_map_infos),
        "/".join(sorted(set(row[0] for row in siege_war_map_infos))),
        "/".join(str(row[2]) for row in siege_war_map_infos),
        "/".join(str(value) for value in sorted(set(row[1] for row in siege_war_map_infos))),
        "/".join(str(value) for value in sorted(set(row[3] for row in siege_war_map_infos)))))
    sm_known_ids = set(monster[0] for monster in monsters)
    sm_all_ids = [row[1 + 3 * slot] for row in suryun_monsters
                  for slot in range(SURYUN_MONSTER_SLOTS)]
    sm_aux_a = [row[2 + 3 * slot] for row in suryun_monsters
                for slot in range(SURYUN_MONSTER_SLOTS)]
    sm_aux_b = [row[3 + 3 * slot] for row in suryun_monsters
                for slot in range(SURYUN_MONSTER_SLOTS)]
    sm_aux_a_nonzero = [value for value in sm_aux_a if value != 0]
    sm_aux_b_nonzero = [value for value in sm_aux_b if value != 0]
    sm_shift_breaks = 0
    for sm_index in range(len(suryun_monsters) - 1):
        for sm_target_slot in range(1, SURYUN_MONSTER_SLOTS):
            sm_source = 1 + 3 * sm_target_slot
            sm_target = 1 + 3 * (sm_target_slot - 1)
            if suryun_monsters[sm_index][sm_source: sm_source + 3] != \
                    suryun_monsters[sm_index + 1][sm_target: sm_target + 3]:
                sm_shift_breaks += 1
    sm_shift_total = (len(suryun_monsters) - 1) * (SURYUN_MONSTER_SLOTS - 1)
    log("SuryunMonster : %d rows, EntryId %d..%d, MonsterId %d/%d hit MonsterList (%d "
        "distinct), AuxA nonzero %d/%d hit, AuxB nonzero %d (%s), window shift %d/%d" % (
            len(suryun_monsters), suryun_monsters[0][0], suryun_monsters[-1][0],
            sum(1 for value in sm_all_ids if value in sm_known_ids), len(sm_all_ids),
            len(set(sm_all_ids)),
            sum(1 for value in sm_aux_a_nonzero if value in sm_known_ids),
            len(sm_aux_a_nonzero), len(sm_aux_b_nonzero),
            "/".join(str(value) for value in sorted(set(sm_aux_b))),
            sm_shift_total - sm_shift_breaks, sm_shift_total))
    log("SuryunLevelChange : %d rows, EntryId %d..%d, Value1 %d..%d, Value2 %d..%d, "
        "Value3 %d..%d" % (
            len(suryun_level_changes), suryun_level_changes[0][0], suryun_level_changes[-1][0],
            min(row[1] for row in suryun_level_changes),
            max(row[1] for row in suryun_level_changes),
            min(row[2] for row in suryun_level_changes),
            max(row[2] for row in suryun_level_changes),
            min(row[3] for row in suryun_level_changes),
            max(row[3] for row in suryun_level_changes)))
    log("PetMergeList : %d rows, EntryId %d..%d, %d bases x %d grades, TargetItemId %d..%d, "
        "Value %s" % (
            len(pet_merge_lists), pet_merge_lists[0][0], pet_merge_lists[-1][0],
            PET_MERGE_LIST_BASE_COUNT, PET_MERGE_LIST_ROWS_PER_BASE,
            min(row[2] for row in pet_merge_lists), max(row[2] for row in pet_merge_lists),
            "/".join("%d:%d" % (value, count) for value, count in PET_MERGE_LIST_VALUE_COUNTS)))
    pl_chx = set(row[3] for row in pet_lists) | set(row[4] for row in pet_lists) | \
        set(row[5] for row in pet_lists)
    pl_die = set(row[6] for row in pet_lists) | set(row[7] for row in pet_lists) | \
        set(row[8] for row in pet_lists)
    log("PetList : %d rows, EntryId %d..%d, %d base groups, %d chx names, %d die effects, "
        "Grade %s" % (
            len(pet_lists), pet_lists[0][0], pet_lists[-1][0],
            len(set(row[3] for row in pet_lists)), len(pl_chx), len(pl_die),
            "/".join("%d:%d" % (grade, count) for grade, count in PET_LIST_GRADE_COUNTS)))
    av_hist = dict((column, histogram) for column, histogram in
                   AVATAR_EQUIP_COLUMN_HISTOGRAMS)
    log("AvatarEquip : %d rows, ItemId %d..%d, %d distinct, ItemList %d/%d, Value1 %s, "
        "Value2 %d distinct, Value15 %s" % (
            len(avatar_equips), avatar_equips[0][0], avatar_equips[-1][0],
            len(set(row[0] for row in avatar_equips)), AVATAR_EQUIP_ROWS,
            AVATAR_EQUIP_ROWS,
            "/".join("%d:%d" % (value, count) for value, count in av_hist[1]),
            len(av_hist[2]),
            "/".join("%d:%d" % (value, count) for value, count in av_hist[15])))
    tsi_member = dict((value, count) for value, count in TACTIC_START_INFO_MEMBER_COUNT_COUNTS)
    log("TacticStartInfo : %d rows, TacticId %d..%d, %d names, MemberCount %s, Value3=%d, "
        "Value4 %d distinct (%d rows with a trailing space), Value5 %s, %d start effects, "
        "nonzero pairs == count-1 %d/%d" % (
            len(tactic_start_infos), tactic_start_infos[0][0], tactic_start_infos[-1][0],
            len(set(row[1] for row in tactic_start_infos)),
            "/".join("%d:%d" % (value, tsi_member[value]) for value in sorted(tsi_member)),
            TACTIC_START_INFO_VALUE3_CONSTANT,
            len(set(row[4] for row in tactic_start_infos)),
            len(TACTIC_START_INFO_VALUE4_SPACE_IDS),
            "/".join("%d:%d" % (value, count)
                     for value, count in TACTIC_START_INFO_VALUE5_COUNTS),
            len(set(row[6] for row in tactic_start_infos)),
            TACTIC_START_INFO_ROWS, TACTIC_START_INFO_ROWS))
    tlist_equal_cells = sum(1 for row in titan_lists for column in range(30)
                            if row[34 + column] == row[64 + column])
    log("TitanList : %d rows, EntryId %d..%d, %d names, chx %s, mod %s, Value 3x30, max %d, "
        "block1 all-zero rows %s, block2==block3 lead %s, block2==block3 equal cells %d/600, "
        "model files 2/2 (exact case 2/2)" % (
            len(titan_lists), titan_lists[0][0], titan_lists[-1][0],
            len(set(row[1] for row in titan_lists)), TITAN_LIST_CHX_NAME, TITAN_LIST_MOD_NAME,
            max(value for row in titan_lists for value in row[4:]),
            ",".join(str(row[0]) for row in titan_lists
                     if all(value == 0 for value in row[4:34])),
            "/".join(str(int(all(row[34 + column] == row[64 + column] for row in titan_lists)))
                     for column in range(6)),
            tlist_equal_cells))
    ah_skills = set(int(skill[0]) for skill in skills)
    log("AutoHuntingInfo : %d rows, %d HEALING_SKILL + %d BUFF_SKILL, SkillIdx %d distinct "
        "(dup %s), SkillIdx in SkillList %d/%d, JinSkillIdx nonzero %d/%d in SkillList, "
        "SelfTarget %s, DisplayName %d distinct, commented-out rows %d" % (
            len(auto_hunting_infos),
            sum(1 for row in auto_hunting_infos if row[0] == "HEALING_SKILL"),
            sum(1 for row in auto_hunting_infos if row[0] == "BUFF_SKILL"),
            len(set(row[1] for row in auto_hunting_infos)),
            ",".join(str(value) for value in AUTO_HUNTING_SKILL_IDX_DUPLICATES),
            sum(1 for row in auto_hunting_infos if int(row[1]) in ah_skills),
            AUTO_HUNTING_ROWS,
            sum(1 for row in auto_hunting_infos
                if row[2] != 0 and int(row[2]) in ah_skills),
            sum(1 for row in auto_hunting_infos if row[2] != 0),
            "/".join("%d:%d" % (value, count)
                     for value, count in AUTO_HUNTING_SELFTARGET_COUNTS),
            len(set(row[4] for row in auto_hunting_infos)),
            len(AUTO_HUNTING_COMMENTED_OUT_ROWS)))
    toh_reward_ids = set()
    for row in tower_of_honor_infos:
        if row[1] == "RANKING_REWARD":
            for slot in range(1, TOWER_OF_HONOR_RANK_SLOTS + 1):
                value = row[TOWER_OF_HONOR_COLUMN_INDEX["Rank%dItemId" % slot]]
                if value != 0:
                    toh_reward_ids.add(value)
        if row[1] == "RESULT_REWARD":
            for column in ("KeyRewardItemId", "KillRewardItemId", "JoinRewardItemId"):
                toh_reward_ids.add(row[TOWER_OF_HONOR_COLUMN_INDEX[column]])
    toh_reward_ids = sorted(toh_reward_ids)
    log("TowerOfHonorInfo : %d rows, %d sections (%d comments, %d blank lines), "
        "0 directive rows unparsed, %d floor slots per group (floors 1..50), %d rank slots, "
        "reward ids %s (ItemList %d/%d)"
        % (len(tower_of_honor_infos), len(set(row[1] for row in tower_of_honor_infos)),
           len(TOWER_OF_HONOR_COMMENT_LINES), len(TOWER_OF_HONOR_BLANK_LINES),
           TOWER_OF_HONOR_FLOOR_SLOTS, TOWER_OF_HONOR_RANK_SLOTS,
           ",".join(str(value) for value in toh_reward_ids),
           sum(1 for value in toh_reward_ids if value in item_ids), len(toh_reward_ids)))
    tm_base_ids = set(row[1] for row in titan_mix_lists)
    tm_result_ids = set(row[4] for row in titan_mix_lists)
    tm_slots = [set(row[10 + slot * 3] for row in titan_mix_lists
                    if row[10 + slot * 3] != 0) for slot in range(4)]
    tm_counts = {}
    for row in titan_mix_lists:
        key = row[1:]
        tm_counts[key] = tm_counts.get(key, 0) + 1
    tm_dup_groups = sum(1 for count in tm_counts.values() if count > 1)
    tm_dup_rows = sum(count for count in tm_counts.values() if count > 1)
    log("TitanMixList : %d rows, EntryId 1..%d, duplicate groups %d (%d rows, max %d), "
        "ItemList hits base %d/%d result %d/%d materials %d/%d %d/%d %d/%d %d/%d" % (
            len(titan_mix_lists), len(titan_mix_lists), tm_dup_groups, tm_dup_rows,
            max(tm_counts.values()),
            sum(1 for value in tm_base_ids if value in item_ids), len(tm_base_ids),
            sum(1 for value in tm_result_ids if value in item_ids), len(tm_result_ids),
            sum(1 for value in tm_slots[0] if value in item_ids), len(tm_slots[0]),
            sum(1 for value in tm_slots[1] if value in item_ids), len(tm_slots[1]),
            sum(1 for value in tm_slots[2] if value in item_ids), len(tm_slots[2]),
            sum(1 for value in tm_slots[3] if value in item_ids), len(tm_slots[3])))
    im_base_ids = set(row[1] for row in item_mix_lists)
    im_result_ids = set(row[5] for row in item_mix_lists)
    im_slots = [set(row[11 + slot * 3] for row in item_mix_lists
                    if row[11 + slot * 3] != 0) for slot in range(6)]
    im_slot_nonempty = [sum(1 for row in item_mix_lists if row[11 + slot * 3] != 0)
                        for slot in range(6)]
    log("ItemMixList : %d rows, EntryId 1..%d, material slots %s, ItemList hits base %d/%d "
        "result %d/%d slots %s" % (
            len(item_mix_lists), len(item_mix_lists),
            "/".join(str(value) for value in im_slot_nonempty),
            sum(1 for value in im_base_ids if value in item_ids), len(im_base_ids),
            sum(1 for value in im_result_ids if value in item_ids), len(im_result_ids),
            " ".join("%d/%d" % (sum(1 for value in slot if value in item_ids), len(slot))
                     for slot in im_slots)))
    log("FlagNpcInfo : %d rows, Key %s, Value1..7 %s" % (
        len(flag_npc_infos), "/".join(key for key, _ in flag_npc_infos),
        ";".join("%s=%s" % (key, ",".join(str(value) for value in values))
                 for key, values in flag_npc_infos)))
    ps_ids = [row[0] for row in pet_speech_lists]
    ps_texts = [row[1] for row in pet_speech_lists]
    ps_lengths = [len(value) for value in ps_texts]
    ps_text_counts = {}
    for value in ps_texts:
        ps_text_counts[value] = ps_text_counts.get(value, 0) + 1
    ps_duplicated = [count for count in ps_text_counts.values() if count > 1]
    log("PetSpeechList : %d rows, SpeechId %d..%d distinct %d missing %d, texts %d distinct, "
        "length %d..%d, %d with comma, %d duplicated texts (max %d)" % (
            len(pet_speech_lists), ps_ids[0], ps_ids[-1], len(set(ps_ids)),
            (ps_ids[-1] - ps_ids[0] + 1) - len(set(ps_ids)), len(ps_text_counts),
            min(ps_lengths), max(ps_lengths), sum(1 for value in ps_texts if "," in value),
            len(ps_duplicated), max(ps_duplicated)))
    for mod_spec, mod_entries in ((MOD_LIST_M_SPEC, mod_list_m),
                                  (MOD_LIST_W_SPEC, mod_list_w),
                                  (MOD_LIST_T_SPEC, mod_list_t)):
        mod_counts = {}
        for _, mod_name in mod_entries:
            mod_counts[mod_name] = mod_counts.get(mod_name, 0) + 1
        mod_dup_groups = sum(1 for count in mod_counts.values() if count > 1)
        mod_dup_rows = sum(count for count in mod_counts.values() if count > 1)
        mod_ext_text = " ".join("%s=%d" % (ext if ext else "none", count)
                                for ext, count in mod_spec["extension_counts"] if count)
        log("%s : %d rows, EntryIndex 0..%d, head %s, %d duplicate groups (%d rows), "
            "extensions %s" % (
                mod_spec["label"], len(mod_entries), len(mod_entries) - 1,
                mod_spec["head_chx"], mod_dup_groups, mod_dup_rows, mod_ext_text))
    for char_spec in CHAR_MAKE_LIST_SPECS:
        char_entries = char_make_lists[char_spec["key"]]["rows"]
        log("%s : %d rows, EntryIndex 0..%d, declared count %d, %d distinct, trailing blank "
            "line %s" % (
                char_spec["label"], len(char_entries), len(char_entries) - 1,
                char_spec["declared_count"],
                len(set(name for _, name in char_entries)),
                "yes" if char_spec["trailing_blank_line"] else "no"))
    ph_genders = {}
    for _, ph_gender, _ in physique_hair_list:
        ph_genders[ph_gender] = ph_genders.get(ph_gender, 0) + 1
    ph_item_ids = set(row[2] for row in physique_hair_list)
    log("PhysiqueHairList : %d rows, EntryIndex 0..%d, Gender %s, ItemId %d distinct, "
        "ItemList hits %d/%d" % (
            len(physique_hair_list), len(physique_hair_list) - 1,
            " ".join("%d=%d" % (gender, ph_genders[gender]) for gender in sorted(ph_genders)),
            len(ph_item_ids),
            sum(1 for value in ph_item_ids if value in item_ids),
            len(ph_item_ids)))
    for chx_spec in CHX_LIST_SPECS:
        chx_entries = chx_lists[chx_spec["key"]]["rows"]
        log("%s : %d rows, EntryIndex 0..%d, declared count %d, %d distinct" % (
            chx_spec["label"], len(chx_entries), len(chx_entries) - 1,
            chx_spec["declared_count"],
            len(set(name for _, name in chx_entries))))
    log("TitanBreakList : %d rows, EntryIndex 0..%d, Value %d" % (
        len(titan_break_list), len(titan_break_list) - 1, titan_break_list[0][1]))
    log("PlusItemEffect : %d rows, ItemType %d..%d, %d names (%d m_ / %d w_)" % (
        len(plus_item_effects), plus_item_effects[0][0], plus_item_effects[-1][0],
        sum(len(names) for _, names in plus_item_effects),
        sum(1 for _, names in plus_item_effects for name in names
            if name.startswith("m_")),
        sum(1 for _, names in plus_item_effects for name in names
            if name.startswith("w_"))))
    log("AvatarItemException : %d effective rows (source %d, dropped %d), "
        "ItemIndex %d..%d" % (
            len(avatar_item_exceptions), AVATAR_ITEM_EXCEPTION_SOURCE_ROWS,
            len(AVATAR_ITEM_EXCEPTION_DROPPED), avatar_item_exceptions[0][0],
            avatar_item_exceptions[-1][0]))
    log("SMonsterList : %d rows, EntryIndex 0..%d, declared count %d" % (
        len(smonster_lists), len(smonster_lists) - 1, SMONSTER_LIST_DECLARED_COUNT))
    log(status_line(inventory, rows, items, monsters, maps, skills, preloads, job_skill_lists,
                    titan_rules, item_rare_options, skill_tree_pairs, deal_cash_items,
                    titan_upgrades, titan_parts_kinds, skill_option_lists, item_breaks,
                    item_reinforce_lists, pet_buff_lists, guild_point_plus_time_lists, jobskills,
                    unique_item_mixes, unique_item_options, skill_area_lists, guild_levels,
                    quest_regens, ins_dg_ranks, full_moon_rates, siege_war_map_infos,
                    suryun_monsters, suryun_level_changes, pet_merge_lists, pet_lists,
                    avatar_equips, tactic_start_infos, titan_lists, auto_hunting_infos,
                    tower_of_honor_infos, titan_mix_lists, item_mix_lists, flag_npc_infos,
                    pet_speech_lists, mod_list_m, mod_list_w, mod_list_t, char_make_lists,
                    physique_hair_list, chx_lists, titan_break_list,
                    plus_item_effects, avatar_item_exceptions, smonster_lists))
    return 0


def _fill_table(name, csv_path, struct):
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    asset_path = TABLE_DIR + "/" + name
    if unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        table = unreal.EditorAssetLibrary.load_asset(asset_path)
    else:
        factory = unreal.DataTableFactory()
        factory.set_editor_property("struct", struct)
        table = tools.create_asset(name, TABLE_DIR, unreal.DataTable, factory)
    if table is None:
        return None, "could not create/load %s" % asset_path
    filled = unreal.DataTableFunctionLibrary.fill_data_table_from_csv_file(table, csv_path, struct)
    if not filled:
        return None, "FillDataTableFromCSVFile failed: %s" % csv_path
    if not unreal.EditorAssetLibrary.save_loaded_asset(table):
        return None, "save_loaded_asset failed: %s" % asset_path
    row_names = list(unreal.DataTableFunctionLibrary.get_data_table_row_names(table))
    return row_names, ""


def import_level_exp_table():
    struct = unreal.LXJLevelExpRow.static_struct()
    row_names, error = _fill_table(TABLE_NAME, LEVEL_EXP_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != LEVEL_EXP_ROWS:
        log("PROBLEM: %s rows %d != %d" % (TABLE_PATH, len(row_names), LEVEL_EXP_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d" % (TABLE_PATH, len(row_names)))
    return 0


def import_item_table():
    struct = unreal.LXJItemRow.static_struct()
    row_names, error = _fill_table(ITEM_TABLE_NAME, ITEM_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != ITEM_ROWS:
        log("PROBLEM: %s rows %d != %d" % (ITEM_TABLE_PATH, len(row_names), ITEM_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("8000", "11000", "11800", "23000", "24000", "12050", "36300"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s" % (ITEM_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d" % (ITEM_TABLE_PATH, len(row_names)))
    return 0


def import_monster_table():
    struct = unreal.LXJMonsterRow.static_struct()
    row_names, error = _fill_table(MONSTER_TABLE_NAME, MONSTER_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != MONSTER_ROWS:
        log("PROBLEM: %s rows %d != %d" % (MONSTER_TABLE_PATH, len(row_names), MONSTER_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("1", "6", "7", "21", "100", "500", "836"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s" % (MONSTER_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d" % (MONSTER_TABLE_PATH, len(row_names)))
    return 0


def import_monster_in_map_table():
    struct = unreal.LXJMonsterInMapRow.static_struct()
    row_names, error = _fill_table(IN_MAP_TABLE_NAME, IN_MAP_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != IN_MAP_ROWS:
        log("PROBLEM: %s rows %d != %d" % (IN_MAP_TABLE_PATH, len(row_names), IN_MAP_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("2", "9", "18", "25", "35", "66", "70"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s" % (IN_MAP_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d" % (IN_MAP_TABLE_PATH, len(row_names)))
    return 0


def import_skill_table():
    struct = unreal.LXJSkillRow.static_struct()
    row_names, error = _fill_table(SKILL_TABLE_NAME, SKILL_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != SKILL_ROWS:
        log("PROBLEM: %s rows %d != %d" % (SKILL_TABLE_PATH, len(row_names), SKILL_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("1", "1001", "1204", "1300", "5000", "10800", "16005"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s" % (SKILL_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d" % (SKILL_TABLE_PATH, len(row_names)))
    return 0


def import_preload_table():
    struct = unreal.LXJPreLoadRow.static_struct()
    row_names, error = _fill_table(PRELOAD_TABLE_NAME, PRELOAD_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != PRELOAD_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (PRELOAD_TABLE_PATH, len(row_names), PRELOAD_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("6", "17", "18", "65"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s" % (PRELOAD_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (PRELOAD_TABLE_PATH, len(row_names)))
    return 0


def import_job_skill_list_table():
    struct = unreal.LXJJobSkillListRow.static_struct()
    row_names, error = _fill_table(JOB_SKILL_TABLE_NAME, JOB_SKILL_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != JOB_SKILL_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (JOB_SKILL_TABLE_PATH, len(row_names), JOB_SKILL_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("HWAKUNG", "GEUKMA"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s" % (JOB_SKILL_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (JOB_SKILL_TABLE_PATH, len(row_names)))
    return 0


def import_titan_rule_table():
    struct = unreal.LXJTitanRuleRow.static_struct()
    row_names, error = _fill_table(TITAN_RULE_TABLE_NAME, TITAN_RULE_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != TITAN_RULE_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (TITAN_RULE_TABLE_PATH, len(row_names), TITAN_RULE_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("TITAN_MAINTAIN_TIME", "TITAN_RECALL_VALID_TIME_GENERAL",
                   "TITAN_DAMAGE_SHARERATE", "PROB_DECREASE_ARMOR_ENDURANCE_DEF",
                   "FUEL_CONVERTRATE_FROM_TITANVAMP"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s" % (TITAN_RULE_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (TITAN_RULE_TABLE_PATH, len(row_names)))
    return 0


def import_item_rare_option_info_table():
    struct = unreal.LXJItemRareOptionInfoRow.static_struct()
    row_names, error = _fill_table(ITEM_RARE_TABLE_NAME, ITEM_RARE_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != ITEM_RARE_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (ITEM_RARE_TABLE_PATH, len(row_names), ITEM_RARE_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("GUM", "AMGI", "DRESS", "RING", "BELT"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s" % (ITEM_RARE_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (ITEM_RARE_TABLE_PATH, len(row_names)))
    return 0


def import_skill_tree_table():
    struct = unreal.LXJSkillTreeRow.static_struct()
    row_names, error = _fill_table(SKILL_TREE_TABLE_NAME, SKILL_TREE_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != SKILL_TREE_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (SKILL_TREE_TABLE_PATH, len(row_names), SKILL_TREE_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("100", "101", "104", "200", "204", "300", "310", "403", "510", "603", "604"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s" % (SKILL_TREE_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (SKILL_TREE_TABLE_PATH, len(row_names)))
    return 0


def import_deal_cash_item_table():
    struct = unreal.LXJDealCashItemRow.static_struct()
    row_names, error = _fill_table(DEAL_CASH_TABLE_NAME, DEAL_CASH_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != DEAL_CASH_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (DEAL_CASH_TABLE_PATH, len(row_names), DEAL_CASH_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("160966001", "159799001", "160969001", "260969001", "153900001",
                   "160623001", "260780001", "153900010", "160620010", "160626001"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s" % (DEAL_CASH_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (DEAL_CASH_TABLE_PATH, len(row_names)))
    return 0


def import_titan_upgrade_info_table():
    struct = unreal.LXJTitanUpgradeRow.static_struct()
    row_names, error = _fill_table(TITAN_UPGRADE_TABLE_NAME, TITAN_UPGRADE_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != TITAN_UPGRADE_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (TITAN_UPGRADE_TABLE_PATH, len(row_names), TITAN_UPGRADE_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("55916", "55917", "55918", "64362", "64368", "64370", "64392", "64403",
                   "64412", "64413"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (TITAN_UPGRADE_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (TITAN_UPGRADE_TABLE_PATH, len(row_names)))
    return 0


def import_titan_parts_kind_table():
    struct = unreal.LXJTitanPartsKindRow.static_struct()
    row_names, error = _fill_table(TITAN_PARTS_KIND_TABLE_NAME, TITAN_PARTS_KIND_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != TITAN_PARTS_KIND_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (TITAN_PARTS_KIND_TABLE_PATH, len(row_names), TITAN_PARTS_KIND_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("60001", "60012", "64000", "64012", "64062", "64079"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (TITAN_PARTS_KIND_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (TITAN_PARTS_KIND_TABLE_PATH, len(row_names)))
    return 0


def import_skill_option_list_table():
    struct = unreal.LXJSkillOptionRow.static_struct()
    row_names, error = _fill_table(SKILL_OPTION_TABLE_NAME, SKILL_OPTION_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != SKILL_OPTION_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (SKILL_OPTION_TABLE_PATH, len(row_names), SKILL_OPTION_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("1", "3", "13", "18", "22", "27"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (SKILL_OPTION_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (SKILL_OPTION_TABLE_PATH, len(row_names)))
    return 0


def import_item_break_table():
    struct = unreal.LXJItemBreakRow.static_struct()
    row_names, error = _fill_table(ITEM_BREAK_TABLE_NAME, ITEM_BREAK_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != ITEM_BREAK_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (ITEM_BREAK_TABLE_PATH, len(row_names), ITEM_BREAK_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("40003", "40051", "50101", "50201", "50472", "50501", "50510", "51518",
                   "61865"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s" % (ITEM_BREAK_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (ITEM_BREAK_TABLE_PATH, len(row_names)))
    return 0


def import_item_reinforce_list_table():
    struct = unreal.LXJItemReinforceListRow.static_struct()
    row_names, error = _fill_table(ITEM_REINFORCE_LIST_TABLE_NAME,
                                   ITEM_REINFORCE_LIST_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != ITEM_REINFORCE_LIST_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (ITEM_REINFORCE_LIST_TABLE_PATH, len(row_names), ITEM_REINFORCE_LIST_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("50000", "50010", "50019", "50050", "50060", "50069"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (ITEM_REINFORCE_LIST_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (ITEM_REINFORCE_LIST_TABLE_PATH, len(row_names)))
    return 0


def import_pet_buff_list_table():
    struct = unreal.LXJPetBuffListRow.static_struct()
    row_names, error = _fill_table(PET_BUFF_LIST_TABLE_NAME, PET_BUFF_LIST_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != PET_BUFF_LIST_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (PET_BUFF_LIST_TABLE_PATH, len(row_names), PET_BUFF_LIST_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("1", "100", "390", "421", "564"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (PET_BUFF_LIST_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (PET_BUFF_LIST_TABLE_PATH, len(row_names)))
    return 0


def import_guild_point_plus_time_list_table():
    struct = unreal.LXJGuildPointPlusTimeListRow.static_struct()
    row_names, error = _fill_table(GUILD_POINT_PLUS_TIME_TABLE_NAME, GUILD_POINT_PLUS_TIME_CSV,
                                   struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != GUILD_POINT_PLUS_TIME_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (GUILD_POINT_PLUS_TIME_TABLE_PATH, len(row_names), GUILD_POINT_PLUS_TIME_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("1", "2", "3", "4"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (GUILD_POINT_PLUS_TIME_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (GUILD_POINT_PLUS_TIME_TABLE_PATH, len(row_names)))
    return 0


def import_job_skill_table():
    struct = unreal.LXJJobSkillRow.static_struct()
    row_names, error = _fill_table(JOBSKILL_TABLE_NAME, JOBSKILL_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != JOBSKILL_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (JOBSKILL_TABLE_PATH, len(row_names), JOBSKILL_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("1", "2", "7", "12", "13"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (JOBSKILL_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (JOBSKILL_TABLE_PATH, len(row_names)))
    return 0


def import_unique_item_mix_table():
    struct = unreal.LXJUniqueItemMixRow.static_struct()
    row_names, error = _fill_table(UNIQUE_ITEM_MIX_TABLE_NAME, UNIQUE_ITEM_MIX_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != UNIQUE_ITEM_MIX_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (UNIQUE_ITEM_MIX_TABLE_PATH, len(row_names), UNIQUE_ITEM_MIX_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("37500", "37503", "37521", "65093", "65095"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (UNIQUE_ITEM_MIX_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (UNIQUE_ITEM_MIX_TABLE_PATH, len(row_names)))
    return 0


def import_unique_item_option_table():
    struct = unreal.LXJUniqueItemOptionRow.static_struct()
    row_names, error = _fill_table(UNIQUE_ITEM_OPTION_TABLE_NAME, UNIQUE_ITEM_OPTION_CSV,
                                   struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != UNIQUE_ITEM_OPTION_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (UNIQUE_ITEM_OPTION_TABLE_PATH, len(row_names), UNIQUE_ITEM_OPTION_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("37500", "37505", "37513", "37517", "37521", "65166", "65168"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (UNIQUE_ITEM_OPTION_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (UNIQUE_ITEM_OPTION_TABLE_PATH, len(row_names)))
    return 0


def import_skill_area_list_table():
    struct = unreal.LXJSkillAreaListRow.static_struct()
    row_names, error = _fill_table(SKILL_AREA_LIST_TABLE_NAME, SKILL_AREA_LIST_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != SKILL_AREA_LIST_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (SKILL_AREA_LIST_TABLE_PATH, len(row_names), SKILL_AREA_LIST_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("1", "2", "3"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (SKILL_AREA_LIST_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (SKILL_AREA_LIST_TABLE_PATH, len(row_names)))
    return 0


def import_guild_level_table():
    struct = unreal.LXJGuildLevelRow.static_struct()
    row_names, error = _fill_table(GUILD_LEVEL_TABLE_NAME, GUILD_LEVEL_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != GUILD_LEVEL_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (GUILD_LEVEL_TABLE_PATH, len(row_names), GUILD_LEVEL_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("1", "2", "3", "4"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (GUILD_LEVEL_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (GUILD_LEVEL_TABLE_PATH, len(row_names)))
    return 0


def import_quest_regen_table():
    struct = unreal.LXJQuestRegenRow.static_struct()
    row_names, error = _fill_table(QUEST_REGEN_TABLE_NAME, QUEST_REGEN_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != QUEST_REGEN_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (QUEST_REGEN_TABLE_PATH, len(row_names), QUEST_REGEN_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("1", "2", "9", "16"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (QUEST_REGEN_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (QUEST_REGEN_TABLE_PATH, len(row_names)))
    return 0


def import_ins_dg_rank_table():
    struct = unreal.LXJInsDGRankStandardRow.static_struct()
    row_names, error = _fill_table(INS_DG_RANK_TABLE_NAME, INS_DG_RANK_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != INS_DG_RANK_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (INS_DG_RANK_TABLE_PATH, len(row_names), INS_DG_RANK_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("1", "5", "9"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (INS_DG_RANK_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (INS_DG_RANK_TABLE_PATH, len(row_names)))
    return 0


def import_full_moon_rate_table():
    struct = unreal.LXJFullMoonRateRow.static_struct()
    row_names, error = _fill_table(FULL_MOON_RATE_TABLE_NAME, FULL_MOON_RATE_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != FULL_MOON_RATE_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (FULL_MOON_RATE_TABLE_PATH, len(row_names), FULL_MOON_RATE_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("DUN", "CHINESECAKE", "NOTHING"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (FULL_MOON_RATE_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (FULL_MOON_RATE_TABLE_PATH, len(row_names)))
    return 0


def import_siege_war_map_info_table():
    struct = unreal.LXJSiegeWarMapInfoRow.static_struct()
    row_names, error = _fill_table(
        SIEGE_WAR_MAP_INFO_TABLE_NAME, SIEGE_WAR_MAP_INFO_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != SIEGE_WAR_MAP_INFO_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (SIEGE_WAR_MAP_INFO_TABLE_PATH, len(row_names), SIEGE_WAR_MAP_INFO_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("1", "6", "7", "12", "17"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (SIEGE_WAR_MAP_INFO_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (SIEGE_WAR_MAP_INFO_TABLE_PATH, len(row_names)))
    return 0


def import_suryun_monster_table():
    struct = unreal.LXJSuryunMonsterRow.static_struct()
    row_names, error = _fill_table(
        SURYUN_MONSTER_TABLE_NAME, SURYUN_MONSTER_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != SURYUN_MONSTER_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (SURYUN_MONSTER_TABLE_PATH, len(row_names), SURYUN_MONSTER_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("1", "32", "80", "100"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (SURYUN_MONSTER_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (SURYUN_MONSTER_TABLE_PATH, len(row_names)))
    return 0


def import_suryun_level_change_table():
    struct = unreal.LXJSuryunLevelChangeRow.static_struct()
    row_names, error = _fill_table(
        SURYUN_LEVEL_CHANGE_TABLE_NAME, SURYUN_LEVEL_CHANGE_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != SURYUN_LEVEL_CHANGE_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (SURYUN_LEVEL_CHANGE_TABLE_PATH, len(row_names), SURYUN_LEVEL_CHANGE_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("5", "32", "53", "69", "100"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (SURYUN_LEVEL_CHANGE_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (SURYUN_LEVEL_CHANGE_TABLE_PATH, len(row_names)))
    return 0


def import_pet_merge_list_table():
    struct = unreal.LXJPetMergeListRow.static_struct()
    row_names, error = _fill_table(
        PET_MERGE_LIST_TABLE_NAME, PET_MERGE_LIST_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != PET_MERGE_LIST_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (PET_MERGE_LIST_TABLE_PATH, len(row_names), PET_MERGE_LIST_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("3", "4", "5", "137"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (PET_MERGE_LIST_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (PET_MERGE_LIST_TABLE_PATH, len(row_names)))
    return 0


def import_pet_list_table():
    struct = unreal.LXJPetListRow.static_struct()
    row_names, error = _fill_table(PET_LIST_TABLE_NAME, PET_LIST_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != PET_LIST_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (PET_LIST_TABLE_PATH, len(row_names), PET_LIST_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("1", "2", "3", "8", "11", "13", "16", "96", "138"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (PET_LIST_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (PET_LIST_TABLE_PATH, len(row_names)))
    return 0


def import_avatar_equip_table():
    struct = unreal.LXJAvatarEquipRow.static_struct()
    row_names, error = _fill_table(AVATAR_EQUIP_TABLE_NAME, AVATAR_EQUIP_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != AVATAR_EQUIP_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (AVATAR_EQUIP_TABLE_PATH, len(row_names), AVATAR_EQUIP_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("51107", "51178", "51184", "51185", "52258", "61246", "63344", "65334"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (AVATAR_EQUIP_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (AVATAR_EQUIP_TABLE_PATH, len(row_names)))
    return 0


def import_tactic_start_info_table():
    struct = unreal.LXJTacticStartInfoRow.static_struct()
    row_names, error = _fill_table(TACTIC_START_INFO_TABLE_NAME, TACTIC_START_INFO_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != TACTIC_START_INFO_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (TACTIC_START_INFO_TABLE_PATH, len(row_names), TACTIC_START_INFO_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("2000", "2004", "2009", "2013", "2014", "2016"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (TACTIC_START_INFO_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (TACTIC_START_INFO_TABLE_PATH, len(row_names)))
    return 0


def import_titan_list_table():
    struct = unreal.LXJTitanListRow.static_struct()
    row_names, error = _fill_table(TITAN_LIST_TABLE_NAME, TITAN_LIST_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != TITAN_LIST_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (TITAN_LIST_TABLE_PATH, len(row_names), TITAN_LIST_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in ("1", "2", "4", "13", "20"):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (TITAN_LIST_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (TITAN_LIST_TABLE_PATH, len(row_names)))
    return 0


def import_auto_hunting_info_table():
    struct = unreal.LXJAutoHuntingInfoRow.static_struct()
    row_names, error = _fill_table(AUTO_HUNTING_TABLE_NAME, AUTO_HUNTING_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != AUTO_HUNTING_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (AUTO_HUNTING_TABLE_PATH, len(row_names), AUTO_HUNTING_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in sorted(AUTO_HUNTING_ANCHORS):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (AUTO_HUNTING_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (AUTO_HUNTING_TABLE_PATH, len(row_names)))
    return 0


def import_tower_of_honor_info_table():
    struct = unreal.LXJTowerOfHonorInfoRow.static_struct()
    row_names, error = _fill_table(TOWER_OF_HONOR_TABLE_NAME, TOWER_OF_HONOR_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != TOWER_OF_HONOR_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (TOWER_OF_HONOR_TABLE_PATH, len(row_names), TOWER_OF_HONOR_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in sorted(TOWER_OF_HONOR_ANCHORS):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (TOWER_OF_HONOR_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (TOWER_OF_HONOR_TABLE_PATH, len(row_names)))
    return 0


def import_titan_mix_list_table():
    struct = unreal.LXJTitanMixListRow.static_struct()
    row_names, error = _fill_table(TITAN_MIX_TABLE_NAME, TITAN_MIX_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != TITAN_MIX_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (TITAN_MIX_TABLE_PATH, len(row_names), TITAN_MIX_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in sorted(str(entry_id) for entry_id in TITAN_MIX_ANCHORS):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s" % (TITAN_MIX_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (TITAN_MIX_TABLE_PATH, len(row_names)))
    return 0


def import_item_mix_list_table():
    struct = unreal.LXJItemMixListRow.static_struct()
    row_names, error = _fill_table(ITEM_MIX_TABLE_NAME, ITEM_MIX_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != ITEM_MIX_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (ITEM_MIX_TABLE_PATH, len(row_names), ITEM_MIX_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in sorted(str(entry_id) for entry_id in ITEM_MIX_ANCHORS):
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s" % (ITEM_MIX_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (ITEM_MIX_TABLE_PATH, len(row_names)))
    return 0


def import_flag_npc_info_table():
    struct = unreal.LXJFlagNpcInfoRow.static_struct()
    row_names, error = _fill_table(FLAG_NPC_INFO_TABLE_NAME, FLAG_NPC_INFO_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != FLAG_NPC_INFO_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (FLAG_NPC_INFO_TABLE_PATH, len(row_names), FLAG_NPC_INFO_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in FLAG_NPC_INFO_ANCHORS:
        if anchor not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (FLAG_NPC_INFO_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (FLAG_NPC_INFO_TABLE_PATH, len(row_names)))
    return 0


def import_pet_speech_list_table():
    struct = unreal.LXJPetSpeechListRow.static_struct()
    row_names, error = _fill_table(PET_SPEECH_LIST_TABLE_NAME, PET_SPEECH_LIST_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != PET_SPEECH_LIST_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (PET_SPEECH_LIST_TABLE_PATH, len(row_names), PET_SPEECH_LIST_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for anchor in PET_SPEECH_LIST_ANCHORS:
        if str(anchor) not in names:
            log("PROBLEM: %s is missing the anchor row %s"
                % (PET_SPEECH_LIST_TABLE_PATH, anchor))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (PET_SPEECH_LIST_TABLE_PATH, len(row_names)))
    return 0


def import_mod_list_table(spec):
    struct = unreal.LXJModListRow.static_struct()
    row_names, error = _fill_table(spec["table_name"], spec["csv"], struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != spec["rows"]:
        log("PROBLEM: %s rows %d != %d"
            % (spec["table_path"], len(row_names), spec["rows"]))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for entry_index, _ in spec["anchors"]:
        if str(entry_index) not in names:
            log("PROBLEM: %s is missing the anchor row %d"
                % (spec["table_path"], entry_index))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (spec["table_path"], len(row_names)))
    return 0


def import_char_make_list_table(spec):
    struct = unreal.LXJCharMakeListRow.static_struct()
    row_names, error = _fill_table(spec["table_name"], spec["csv"], struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != spec["rows"]:
        log("PROBLEM: %s rows %d != %d"
            % (spec["table_path"], len(row_names), spec["rows"]))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for entry_index, _ in spec["anchors"]:
        if str(entry_index) not in names:
            log("PROBLEM: %s is missing the anchor row %d"
                % (spec["table_path"], entry_index))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (spec["table_path"], len(row_names)))
    return 0


def import_physique_hair_list_table():
    struct = unreal.LXJPhysiqueHairListRow.static_struct()
    row_names, error = _fill_table(PHYSIQUE_HAIR_LIST_TABLE_NAME, PHYSIQUE_HAIR_LIST_CSV,
                                   struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != PHYSIQUE_HAIR_LIST_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (PHYSIQUE_HAIR_LIST_TABLE_PATH, len(row_names), PHYSIQUE_HAIR_LIST_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for entry_index, _, _ in PHYSIQUE_HAIR_LIST_ANCHORS:
        if str(entry_index) not in names:
            log("PROBLEM: %s is missing the anchor row %d"
                % (PHYSIQUE_HAIR_LIST_TABLE_PATH, entry_index))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (PHYSIQUE_HAIR_LIST_TABLE_PATH, len(row_names)))
    return 0


def import_chx_list_table(spec):
    struct = unreal.LXJChxListRow.static_struct()
    row_names, error = _fill_table(spec["table_name"], spec["csv"], struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != spec["rows"]:
        log("PROBLEM: %s rows %d != %d"
            % (spec["table_path"], len(row_names), spec["rows"]))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for entry_index, _ in spec["anchors"]:
        if str(entry_index) not in names:
            log("PROBLEM: %s is missing the anchor row %d"
                % (spec["table_path"], entry_index))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (spec["table_path"], len(row_names)))
    return 0


def import_titan_break_list_table():
    struct = unreal.LXJTitanBreakListRow.static_struct()
    row_names, error = _fill_table(TITAN_BREAK_LIST_TABLE_NAME, TITAN_BREAK_LIST_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != TITAN_BREAK_LIST_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (TITAN_BREAK_LIST_TABLE_PATH, len(row_names), TITAN_BREAK_LIST_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for entry_index, _ in TITAN_BREAK_LIST_ANCHORS:
        if str(entry_index) not in names:
            log("PROBLEM: %s is missing the anchor row %d"
                % (TITAN_BREAK_LIST_TABLE_PATH, entry_index))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (TITAN_BREAK_LIST_TABLE_PATH, len(row_names)))
    return 0

def import_plus_item_effect_table():
    struct = unreal.LXJPlusItemEffectRow.static_struct()
    row_names, error = _fill_table(PLUS_ITEM_EFFECT_TABLE_NAME, PLUS_ITEM_EFFECT_CSV,
                                   struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != PLUS_ITEM_EFFECT_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (PLUS_ITEM_EFFECT_TABLE_PATH, len(row_names), PLUS_ITEM_EFFECT_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for item_type in PLUS_ITEM_EFFECT_ANCHOR_TYPES:
        if str(item_type) not in names:
            log("PROBLEM: %s is missing the anchor row %d"
                % (PLUS_ITEM_EFFECT_TABLE_PATH, item_type))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (PLUS_ITEM_EFFECT_TABLE_PATH, len(row_names)))
    return 0


def import_avatar_item_exception_table():
    struct = unreal.LXJAvatarItemExceptionRow.static_struct()
    row_names, error = _fill_table(AVATAR_ITEM_EXCEPTION_TABLE_NAME,
                                   AVATAR_ITEM_EXCEPTION_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != AVATAR_ITEM_EXCEPTION_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (AVATAR_ITEM_EXCEPTION_TABLE_PATH, len(row_names),
               AVATAR_ITEM_EXCEPTION_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for item_index, _ in AVATAR_ITEM_EXCEPTION_ANCHORS:
        if str(item_index) not in names:
            log("PROBLEM: %s is missing the anchor row %d"
                % (AVATAR_ITEM_EXCEPTION_TABLE_PATH, item_index))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (AVATAR_ITEM_EXCEPTION_TABLE_PATH, len(row_names)))
    return 0


def import_smonster_list_table():
    struct = unreal.LXJSMonsterListRow.static_struct()
    row_names, error = _fill_table(SMONSTER_LIST_TABLE_NAME, SMONSTER_LIST_CSV, struct)
    if error:
        log("PROBLEM: %s" % error)
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    if len(row_names) != SMONSTER_LIST_ROWS:
        log("PROBLEM: %s rows %d != %d"
            % (SMONSTER_LIST_TABLE_PATH, len(row_names), SMONSTER_LIST_ROWS))
        log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
        return 1
    names = set(str(name) for name in row_names)
    for entry_index, _, _ in SMONSTER_LIST_ANCHORS:
        if str(entry_index) not in names:
            log("PROBLEM: %s is missing the anchor row %d"
                % (SMONSTER_LIST_TABLE_PATH, entry_index))
            log("AUTHORITATIVE_TABLE_IMPORT: FAIL")
            return 1
    log("AUTHORITATIVE_TABLE_IMPORT: PASS table=%s rows=%d"
        % (SMONSTER_LIST_TABLE_PATH, len(row_names)))
    return 0


def main(argv):
    args = list(argv)
    (outputs, inventory, rows, items, monsters, maps, skills, preloads, job_skill_lists,
     titan_rules, item_rare_options, skill_tree_pairs, deal_cash_items, titan_upgrades,
     titan_parts_kinds, skill_option_lists, item_breaks, item_reinforce_lists,
     pet_buff_lists, guild_point_plus_time_lists, jobskills, unique_item_mixes,
     unique_item_options, skill_area_lists, guild_levels, quest_regens, ins_dg_ranks,
     full_moon_rates, siege_war_map_infos, suryun_monsters, suryun_level_changes,
     pet_merge_lists, pet_lists, avatar_equips, tactic_start_infos, titan_lists,
     auto_hunting_infos, tower_of_honor_infos, titan_mix_lists,
     item_mix_lists, flag_npc_infos, pet_speech_lists, mod_list_m, mod_list_w,
     mod_list_t, char_make_lists, physique_hair_list, chx_lists, titan_break_list,
     plus_item_effects, avatar_item_exceptions, smonster_lists,
     _manifest) = build_outputs()
    if "--check" in args:
        return check_outputs(outputs, inventory, rows, items, monsters, maps, skills, preloads,
                             job_skill_lists, titan_rules, item_rare_options, skill_tree_pairs,
                             deal_cash_items, titan_upgrades, titan_parts_kinds,
                             skill_option_lists, item_breaks, item_reinforce_lists,
                             pet_buff_lists, guild_point_plus_time_lists, jobskills,
                             unique_item_mixes, unique_item_options, skill_area_lists,
                             guild_levels, quest_regens, ins_dg_ranks, full_moon_rates,
                             siege_war_map_infos, suryun_monsters, suryun_level_changes,
                             pet_merge_lists, pet_lists, avatar_equips, tactic_start_infos,
                             titan_lists, auto_hunting_infos, tower_of_honor_infos,
                             titan_mix_lists, item_mix_lists, flag_npc_infos,
                             pet_speech_lists, mod_list_m, mod_list_w, mod_list_t,
                             char_make_lists, physique_hair_list, chx_lists,
                             titan_break_list, plus_item_effects,
                             avatar_item_exceptions, smonster_lists)
    write_outputs(outputs)
    log(status_line(inventory, rows, items, monsters, maps, skills, preloads, job_skill_lists,
                    titan_rules, item_rare_options, skill_tree_pairs, deal_cash_items,
                    titan_upgrades, titan_parts_kinds, skill_option_lists, item_breaks,
                    item_reinforce_lists, pet_buff_lists, guild_point_plus_time_lists,
                    jobskills, unique_item_mixes, unique_item_options, skill_area_lists,
                    guild_levels, quest_regens, ins_dg_ranks, full_moon_rates,
                    siege_war_map_infos, suryun_monsters, suryun_level_changes,
                    pet_merge_lists, pet_lists, avatar_equips, tactic_start_infos,
                    titan_lists, auto_hunting_infos, tower_of_honor_infos,
                    titan_mix_lists, item_mix_lists, flag_npc_infos, pet_speech_lists,
                    mod_list_m, mod_list_w, mod_list_t, char_make_lists,
                    physique_hair_list, chx_lists, titan_break_list,
                    plus_item_effects, avatar_item_exceptions, smonster_lists))
    if unreal is None:
        log("CSV only: run `bash Tools/uepy.sh Tools/authoritative_tables.py` inside the editor "
            "to import %s"
            % (", ".join((
                TABLE_PATH, ITEM_TABLE_PATH, MONSTER_TABLE_PATH, IN_MAP_TABLE_PATH,
                SKILL_TABLE_PATH, PRELOAD_TABLE_PATH, JOB_SKILL_TABLE_PATH,
                TITAN_RULE_TABLE_PATH, ITEM_RARE_TABLE_PATH, SKILL_TREE_TABLE_PATH,
                DEAL_CASH_TABLE_PATH, TITAN_UPGRADE_TABLE_PATH, TITAN_PARTS_KIND_TABLE_PATH,
                SKILL_OPTION_TABLE_PATH, ITEM_BREAK_TABLE_PATH, ITEM_REINFORCE_LIST_TABLE_PATH,
                PET_BUFF_LIST_TABLE_PATH, GUILD_POINT_PLUS_TIME_TABLE_PATH, JOBSKILL_TABLE_PATH,
                UNIQUE_ITEM_MIX_TABLE_PATH, UNIQUE_ITEM_OPTION_TABLE_PATH,
                SKILL_AREA_LIST_TABLE_PATH, GUILD_LEVEL_TABLE_PATH, QUEST_REGEN_TABLE_PATH,
                INS_DG_RANK_TABLE_PATH, FULL_MOON_RATE_TABLE_PATH,
                SIEGE_WAR_MAP_INFO_TABLE_PATH, SURYUN_MONSTER_TABLE_PATH,
                 SURYUN_LEVEL_CHANGE_TABLE_PATH, PET_MERGE_LIST_TABLE_PATH,
                 PET_LIST_TABLE_PATH, AVATAR_EQUIP_TABLE_PATH,
                 TACTIC_START_INFO_TABLE_PATH, TITAN_LIST_TABLE_PATH,
                 AUTO_HUNTING_TABLE_PATH, TOWER_OF_HONOR_TABLE_PATH,
                 TITAN_MIX_TABLE_PATH, ITEM_MIX_TABLE_PATH, FLAG_NPC_INFO_TABLE_PATH,
                 PET_SPEECH_LIST_TABLE_PATH, MOD_LIST_M_SPEC["table_path"],
                 MOD_LIST_W_SPEC["table_path"], MOD_LIST_T_SPEC["table_path"],
                 CHAR_MAKE_LIST_SPECS[0]["table_path"],
                 CHAR_MAKE_LIST_SPECS[1]["table_path"],
                 CHAR_MAKE_LIST_SPECS[2]["table_path"],
                 CHAR_MAKE_LIST_SPECS[3]["table_path"],
                 PHYSIQUE_HAIR_LIST_TABLE_PATH,
                 ITEM_CHX_LIST_SPEC["table_path"], NPC_CHX_LIST_SPEC["table_path"],
                 TITAN_BREAK_LIST_TABLE_PATH, PLUS_ITEM_EFFECT_TABLE_PATH,
                 AVATAR_ITEM_EXCEPTION_TABLE_PATH, SMONSTER_LIST_TABLE_PATH))))
        return 0
    code = import_level_exp_table()
    if code:
        return code
    code = import_item_table()
    if code:
        return code
    code = import_monster_table()
    if code:
        return code
    code = import_monster_in_map_table()
    if code:
        return code
    code = import_skill_table()
    if code:
        return code
    code = import_preload_table()
    if code:
        return code
    code = import_job_skill_list_table()
    if code:
        return code
    code = import_titan_rule_table()
    if code:
        return code
    code = import_item_rare_option_info_table()
    if code:
        return code
    code = import_skill_tree_table()
    if code:
        return code
    code = import_deal_cash_item_table()
    if code:
        return code
    code = import_titan_upgrade_info_table()
    if code:
        return code
    code = import_titan_parts_kind_table()
    if code:
        return code
    code = import_skill_option_list_table()
    if code:
        return code
    code = import_item_break_table()
    if code:
        return code
    code = import_item_reinforce_list_table()
    if code:
        return code
    code = import_pet_buff_list_table()
    if code:
        return code
    code = import_guild_point_plus_time_list_table()
    if code:
        return code
    code = import_job_skill_table()
    if code:
        return code
    code = import_unique_item_mix_table()
    if code:
        return code
    code = import_unique_item_option_table()
    if code:
        return code
    code = import_skill_area_list_table()
    if code:
        return code
    code = import_guild_level_table()
    if code:
        return code
    code = import_quest_regen_table()
    if code:
        return code
    code = import_ins_dg_rank_table()
    if code:
        return code
    code = import_full_moon_rate_table()
    if code:
        return code
    code = import_siege_war_map_info_table()
    if code:
        return code
    code = import_suryun_monster_table()
    if code:
        return code
    code = import_suryun_level_change_table()
    if code:
        return code
    code = import_pet_merge_list_table()
    if code:
        return code
    code = import_pet_list_table()
    if code:
        return code
    code = import_avatar_equip_table()
    if code:
        return code
    code = import_tactic_start_info_table()
    if code:
        return code
    code = import_titan_list_table()
    if code:
        return code
    code = import_auto_hunting_info_table()
    if code:
        return code
    code = import_tower_of_honor_info_table()
    if code:
        return code
    code = import_titan_mix_list_table()
    if code:
        return code
    code = import_item_mix_list_table()
    if code:
        return code
    code = import_flag_npc_info_table()
    if code:
        return code
    code = import_pet_speech_list_table()
    if code:
        return code
    code = import_mod_list_table(MOD_LIST_M_SPEC)
    if code:
        return code
    code = import_mod_list_table(MOD_LIST_W_SPEC)
    if code:
        return code
    code = import_mod_list_table(MOD_LIST_T_SPEC)
    if code:
        return code
    for char_spec in CHAR_MAKE_LIST_SPECS:
        code = import_char_make_list_table(char_spec)
        if code:
            return code
    for chx_spec in CHX_LIST_SPECS:
        code = import_chx_list_table(chx_spec)
        if code:
            return code
    code = import_titan_break_list_table()
    if code:
        return code
    code = import_plus_item_effect_table()
    if code:
        return code
    code = import_avatar_item_exception_table()
    if code:
        return code
    code = import_smonster_list_table()
    if code:
        return code
    return import_physique_hair_list_table()


if __name__ in ("__mcp__", "__main__"):
    _exit_code = main(sys.argv[1:] if sys.argv and str(sys.argv[0]).lower().endswith(".py") else [])
    if __name__ != "__mcp__":
        raise SystemExit(_exit_code)
