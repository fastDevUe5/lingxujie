# LXJ-753 报告：2026 差异条目用途鉴定（861 条 → 30 类）

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-753.md`；原资产修改：`否`（只读两份基准差异台账 + C03 staging，写文本台账）。

## 1. 做了什么

- 新增 `Tools/triage_diff_2026.py`（`--write` / `--check`）：读 `baseline-diff-2026.json`（LXJ-748 pak）+ `baseline-diff-2026-loose.json`（LXJ-752 散文件）+ `c03-shape-catalog.json`（110 表），按**声明规则**（文件名/目录/扩展名）把全部差异条目归入 30 个类别，写 `Assets/OriginalClient/manifests/diff-triage-2026.json`（48 KB：`totals` + 每类 `id/group/label/purpose/evidence/count/examples/entries`）。
- `--check` 以内存重建的归类与台账逐字比对，并要求 `uncategorized=0` 才 PASS。
- **证据等级**：`name_path_structure_only` —— 用途措辞是名称/目录/扩展名推断，**未运行客户端、未解析文件内容语义**（C03 表判定来自既有 staging 清单）。

## 2. 结果（861 条 = pak 543 + 散文件仅 2026 235 + 散文件不同 83，全部归类）

### pak 独有条目（543）

| 类别 | 条数 | 用途（推断） |
| --- | ---: | --- |
| `pak.map.xmas_event` | 117 | Map.pak：`1_xmas_roof_warm.map`/`17_xmas_roof_warm.map`、`xmas01_`/`xmas17_` 摆件、雪顶/树/旗/灯串贴图 → 圣诞/新年活动资源 |
| `pak.character.costume_parts` | 317 | Character.pak：`m_/w_costume_*`（mask/head/body/red_horse/horse_head）新装扮部件 |
| `pak.character.costume_wings` | 35 | `costume_wing_*` 翅膀装扮（anm/chx/mod/tif + `_fx_`） |
| `pak.character.set_equip` | 12 | `m_/w_set_equip_item_*`（body/head/shoes）套装装备模型 |
| `pak.character.slime_heads` | 15 | `slime_*` 史莱姆头饰与贴图 |
| `pak.character.bluesnake` | 7 | `m_/w_bluesnake_body/cap` 蓝蛇装扮 |
| `pak.monster.new_monsters` | 23 | monster.pak：`m000`–`m003`（chx/mod/tga/anm）+ `z001`–`z003.tga` 新怪物条目（新怪/活动怪未验证） |
| `pak.pet.new_pets` | 17 | Pet.pak：`p034`–`p037` 新宠物条目 |

### 仅 2026 散文件（235）

| 类别 | 条数 | 用途（推断） |
| --- | ---: | --- |
| `loose.ui.new_script` | 42 | 新 InterfaceScript 窗口：AttendanceEvent(SevenDay)、AutoHunting*、MainEvent*、Ranking*、LookDlg*、SaveMoveOrder*、PotionBar/Box、QuestQuickView、**IDDlg_N2/N3** 等 |
| `loose.monster_script` | 65 | `Resource/MonsterScript/Monster_*.bin` 新增 65 个 |
| `loose.gameguard` | 32 | `GameGuard/*.erl|.des|.ver` — 反作弊更新（不消费） |
| `loose.image.munpa_mark` | 31 | `Image/MunpaMark/01_*.tga` 帮派标记 |
| `loose.image2d.new_art` | 18 | `Title10-12`、`title_my_14-19`、`Item_31`、`11-14.tif`、`4_2`、`9`、`npc_job_mark`、`Weather_buff` 等 |
| `loose.image.union_mark` | 12 | `Image/UnionMark/01_*.tga` 联盟标记 |
| `loose.serverset.event` | 12 | `ServerSet/{0,1,4,5,6}/EventReward|MainEvent|DealCashItem_N.bin` |
| `loose.data.new_tables` | 6 | `Npc_Script.bin` / `Npc_Script_N*` / `PotionBoxItemList` / `SelectBoxItem` / `Client/BigMapCategoryList` |
| `loose.effect.new_beff` | 5 | `List_M_N.befl`、`M750_Attack_01/die/Hit`、`M751_die` .beff |
| `loose.image2d.particle_atlas_new` | 4 | `firefly_soft_atlas.tga`、`flower_soft_atlas.tga`、`leaf_soft_atlas.tga`、`snow_soft_atlas.tga`（柔边粒子 atlas，仅 2026；与登录飘落花瓣的关系**未验证**） |
| `loose.data.client_ui` | 4 | `Data/89024/89024.GNV|UII|UIQ|UIS` |
| `loose.ini.client_opts` | 3 | `account.opt`、`g53653.opt`、`h53653.opt` |
| `loose.sound.bgm_christmas` | 1 | `Sound/bgm/Christmas_Town.mp3` |

### 不同共享散文件（83）

| 类别 | 条数 | 内容 |
| --- | ---: | --- |
| `loose.tables.c03_changed` | 22 | 22/110 张 C03 表 2026 版本不同（`ItemList`/`SkillList`/`MonsterList`/`AvatarEquip`/`Dealitem`/`ModList_M/W`/`AutoHuntingInfo`/`TCImgList`/`Tooltipinfo`/`PetList`/`PetMergeList`/`QuestString`/`FilterWord`/`SpecialFeatureItem`/`StaticNpc` 等） |
| `loose.image2d.updated_art` | 18 | `Title07/09`、`title_my_02`、`item_mall_*`、`Item_*` 等 tif 更新 |
| `loose.ui.updated_script` | 14 | `11_N`、`19`、`24`、`56`、`BigMap`、`GuildNickName`、`GuildRank`、`Npc_Script`、`PetDetail`、`PetInven`、`PetMerge`、`QuestTotal`、`RunePage`、`SaveMove` |
| `loose.image.data_bins` | 13 | `chat_msg`、`image_*_path`、`image_msg`、`Npc_Msg`、`Npc_HyperText`、`ui_tooltip`、`Help_Msg` 等 |
| `loose.root.binaries` | 9 | `MHClient-Connect.exe`、`MHAutoPatch.exe`、3 个 `SS3D*.dll`、`MHCN.ini`、`MHVerInfo.ver`、`AutopatchOption.opt`、`GameGuard.des` |
| `loose.resource.other` | 4 | `EffectScript/List_M.befl`、`Map/Map1|Map17|Map202.bmhm` |
| `loose.sound.soundlist` | 1 | `Sound/SoundList.bin`（63,870→67,518） |
| `loose.ini.server_list` | 1 | `Ini/ServerList.bin`（174→222） |
| `loose.gameguard.ini` | 1 | `GameGuard/MHCN.ini` |

## 3. 关键发现与更正

1. **更正 LXJ-752 的错句**：`IDDlg_N2.bin` / `IDDlg_N3.bin` 是 **2026 独有**（only_in_2026），**不是**「共享一致段」；共享一致的是 `ServerListDlg.bin`、`IDDlg.bin`、`IDDlg_N.bin`、`NumberPad.bin`、`CharMakeNewDlg.bin`、`CharSelectDlg.bin`。LXJ-739 已按 owner 2026-12-30 裁决用 2026 的 `IDDlg_N3` 做登录框基线——与本更正一致。已改：计划 §1、`replica-coverage.json` 的 `X.BASELINE.LOOSE` / `M0.FRONT.PANELS` / `LXJ-752` 报告与任务卡、NEXT-SESSION §808 原句（加「LXJ-753 更正」标注）。同时更正 808 的「Image/2D 21 个 tif」→ 18 个（量测：Image 45 不同 = 2D tif 18 + Image/*.bin 13 + InterfaceScript 14）。
2. **2026 差异主要是活动/装扮/新内容**：pak 新增 543 = xmas 活动 117 + 装扮 386（costume 317 + wings 35 + set_equip 12 + slime 15 + bluesnake 7）+ 怪物 23 + 宠物 17；散文件新增 235 多为新 UI 脚本（含签到/自动挂机/排行/装扮界面）、怪物脚本、帮派/联盟标记、活动配置（ServerSet）、圣诞 BGM、**4 张柔边粒子 atlas**（firefly/flower/leaf/snow——与登录花瓣参考的可能关联**未验证**）。
3. **22/110 张 C03 表在 2026 有变动**（88 张一致）→ 依赖这些表的单元（目录、掉落、技能等）必须按 2026 重取/核对（`baseline_2026: differs`）；`Sound/SoundList.bin`、`Ini/ServerList.bin` 同样不同。
4. **反作弊与可执行文件更新**（GameGuard 32 + root exe/dll 9 + GameGuard/MHCN.ini 1）属 2026 客户端自身更新，复刻不消费、不运行。

## 4. 覆盖矩阵更新

- 新增 `baseline.triage` 路径 + `Tools/replica_coverage.py` 渲染行。
- 新增单元 **`X.DIFF.TRIAGE`**（`readback_verified`，verify `py Tools/triage_diff_2026.py --check`，expect `DIFF_TRIAGE_2026: PASS entries=861 pak_only=543 loose_only=235 loose_diff=83 uncategorized=0`）。
- `X.BASELINE.DIFF` / `X.BASELINE.LOOSE` notes 指向 triage；`X.BASELINE.LOOSE` notes 更正 IDDlg_N2/N3；`M0.FRONT.PANELS` notes 补布局 bin 事实（其余 atlas/文字表未核对，保持 `pending_diff`）。
- `Docs/REPLICA-COVERAGE.md` 重生成：`REPLICA_COVERAGE: PASS units=35 m0=8 m1=10 m2=2 m3=7 x=8 unverified_claims=0`；`STATUS: not_started=5 extracted=3 implemented=8 readback_verified=17 original_verified=0 blocked=2`。
- `Docs/plans/replica-global-plan.md` §1 / §7 同步。

## 5. 怎么验证的

```bash
py Tools/triage_diff_2026.py --write
# -> DIFF_TRIAGE_2026: WROTE Assets/OriginalClient/manifests/diff-triage-2026.json
#    DIFF_TRIAGE_2026: PASS entries=861 pak_only=543 loose_only=235 loose_diff=83 uncategorized=0
py Tools/triage_diff_2026.py --check
# -> DIFF_TRIAGE_2026: PASS entries=861 pak_only=543 loose_only=235 loose_diff=83 uncategorized=0
py Tools/replica_coverage.py --write && py Tools/replica_coverage.py --check
# -> REPLICA_COVERAGE: PASS units=35 m0=8 m1=10 m2=2 m3=7 x=8 unverified_claims=0
#    STATUS: not_started=5 extracted=3 implemented=8 readback_verified=17 original_verified=0 blocked=2
py Tools/baseline_diff_2026.py --check       # BASELINE_DIFF_2026: PASS paks=7 ... only_2026=543 ...
py Tools/baseline_diff_2026_loose.py --check # BASELINE_DIFF_2026_LOOSE: PASS files_2025=5024 ... shared_diff=83 ... only_2026=235
py Tools/audit_original_client_plan.py       # ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/preflight.py                        # PREFLIGHT: ready
bash Tools/audit_tooling.sh                  # RESULT: clean
bash Tools/log_scan.sh                       # RESULT: 0 problem(s) worth reading
py Tools/audit_data.py                       # skill doc : matches FIXED_PAYLOAD_17（既有 BLK-001 仍在，非本卡引入）
py Tools/retro.py check                      # RESULT: OK
py Tools/harvest_skill.py --check            # class register is up to date
```

## 6. 覆盖范围与盲区

- 覆盖：861 条差异 100% 归类（规则可复算、`--check` 重建比对）；30 类计数/清单/示例/推断依据入台账；IDDlg_N2/N3 与 18 tif 两处事实更正落到计划/矩阵/报告/NEXT-SESSION 808 原句。
- 盲区：
  - 分类依据仅**名称/目录/扩展名**（`evidence_level: name_path_structure_only`），未解析内容、未运行客户端；`purpose` 是推断不是 verified；
  - 未鉴定「2026 独有 = 玩家现在可见的新内容」还是服务器端活动开关；未核对 22 张不同表的字段级差异；
  - 差异对具体单元实现的影响未逐项分析（留给 `per_unit_baseline_reconcile`）；
  - 4 张 `*_soft_atlas.tga` 与登录花瓣参考的关联未验证。
- 本轮未动编辑器（仍 running pid 6088，`L_Character` 默认视角）。

## 7. 下一步（候选）

1. **per_unit_baseline_reconcile**：逐单元核对 `pending_diff` 单元用到的散文件（前端面板 atlas、UI 窗口表、战斗/怪物/掉落用到的 `SkillList`/`MonsterList`/`ItemList` 2026 版等）→ 标 `differs`/`identical`；对 22 张不同表按 2026 重取。
2. **runtime_observation_owner_review**：owner 按 `Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图。
3. **map19_rebuild**：M1.MAP19.SCENE not_started；LXJ-748 探针 19.* 共享一致 → 用 17 图流程开始 19 图（玉门关）。
4. **research_unblock_supply**：研究区 dispatch blocked 的 effect_content / ui_layout_events / data_tables / network_protocol 排解阻计划。
5. 2026 差异内容的进一步核对（如 22 张表字段级差异、软边 atlas 用途、xmas/装扮是否在范围外）。
