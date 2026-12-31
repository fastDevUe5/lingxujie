# LXJ-752 报告：2026 已装版 vs CN2025 散文件差异台账（`*.pak` 之外）

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-752.md`；原资产修改：`否`（只读 `rb` 遍历/哈希两侧目录，未写原目录）。

## 1. 做了什么

- 新增 `Tools/baseline_diff_2026_loose.py`（`--write / --check / --verify`）：
  - 遍历 2026 已装版 `C:\MoyoI\新墨香` 与 CN2025 固定源 `C:\Users\tk\Desktop\moxiang-study\client` 的**全部散文件**（排除 `*.pak`；pak 由 LXJ-748 的 `baseline_diff_2026.py` 覆盖）；
  - 相对路径 casefold 作键；共享文件双侧 SHA-256 比较；输出确定性台账 `Assets/OriginalClient/manifests/baseline-diff-2026-loose.json`（66 KB）：`totals`、`by_top`、`only_in_2026_by_ext`、`shared_diff`、`only_in_2025`、`only_in_2026`、两侧版本；
  - `PermissionError` → `BASELINE_DIFF_2026_LOOSE: BLOCKED`（exit 3）不绕过；`--verify` 重读两侧复算比对台账。
- 版本：2026 `CNMX26122301 15090101`；2025 `CNMX24102402 15090101`。

## 2. 结果（`--write` 重算）

**总计**：文件 2025 = **5,024**，2026 = **5,255**；共享 **5,020**（一致 **4,937** / 不同 **83**）；仅 2025 = **4**；仅 2026 = **235**。

| 顶层目录 | 2025 | 2026 | 共享 | 一致 | 不同 | 仅 2025 | 仅 2026 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `(root)` exe/dll/ini/ver… | 29 | 29 | 29 | 20 | **9** | 0 | 0 |
| `Microsoft.VC90.CRT` | 4 | 4 | 4 | 4 | 0 | 0 | 0 |
| `Microsoft.VC90.MFC` | 5 | 5 | 5 | 5 | 0 | 0 | 0 |
| `Image` | 875 | 982 | 875 | 830 | **45** | 0 | **107** |
| `Resource` | 3,612 | 3,688 | 3,612 | 3,586 | **26** | 0 | **76** |
| `Sound` | 492 | 493 | 492 | 491 | **1** | 0 | **1** |
| `Ini` | 2 | 5 | 2 | 1 | **1** | 0 | **3** |
| `Data` | 0 | 4 | 0 | 0 | 0 | 0 | **4** |
| `ServerSet` | 0 | 12 | 0 | 0 | 0 | 0 | **12** |
| `GameGuard` | 1 | 33 | 1 | 0 | **1** | 0 | **32** |
| `$PLUGINSDIR`（安装器残留） | 4 | 0 | 0 | 0 | 0 | **4** | 0 |
| **合计** | **5,024** | **5,255** | **5,020** | **4,937** | **83** | **4** | **235** |

**83 个「共享但内容不同」文件**（完整名/大小/双侧 SHA-256 在台账 `shared_diff`）：
- **数据表 22 张（属 C03 110 表）**：`ItemList.bin`（2,972,878→3,282,638 B）、`ItemMixList.bin`、`ItemRandomboxCeiling.bin`、`SkillList.bin`、`MonsterList.bin`、`AvatarEquip.bin`、`AutoHuntingInfo.bin`、`Dealitem.bin`、`DealCashItem_N.bin`、`FilterWord.bin`、`SpecialFeatureItem.bin`、`StaticNpc.bin`、`PetList.bin`、`PetMergeList.bin`、`QuestScript/QuestString.bin`、`Client/ModList_M.bin`、`Client/ModList_W.bin`、`Client/MonsterSpeechList.bin`、`Client/PhysiqueHairList.bin`、`Client/TCImgList.bin`、`Client/Tooltipinfo.bin`、`Client/WearedHatListIncludeHair.bin`。
- 其他：`Sound/SoundList.bin`（63,870→67,518 B）、`Ini/ServerList.bin`（174→222 B）、`Image/*.bin`（chat_msg、image_*_path、image_msg、Npc_Msg、Npc_HyperText、ui_tooltip 等）、`Image/InterfaceScript/` 14 个（`11_N`、`19`、`24`、`56`、`BigMap`、`GuildNickName`、`GuildRank`、`Npc_Script`、`PetDetail`、`PetInven`、`PetMerge`、`QuestTotal`、`RunePage`、`SaveMove`）、`Image/2D/` 18 个 tif（标题/商城/物品图）、`Resource/EffectScript/List_M.befl`、`Resource/Map/Map1|Map17|Map202.bmhm`、3 个 `SS3D*.dll`（Executive/Geometry/Renderer）、`MHClient-Connect.exe`、`MHAutoPatch.exe`、`MHCN.ini`、`GameGuard/MHCN.ini`、`GameGuard.des`、`MHVerInfo.ver`、`AutopatchOption.opt`。

**235 个「仅 2026」文件**：`Image` 107（含 `Image/2D/*.tga` atlas 如 `firefly_soft_atlas`/`flower_soft_atlas`/`leaf_soft_atlas`/`snow_soft_atlas`、`Title10..12`/`title_my_14..19` 等）、`Resource` 76（`MonsterScript/Monster_*.bin` 多数、`EffectScript` 4 个 `.beff` + `List_M_N.befl`、`Client/BigMapCategoryList.bin` 等）、`GameGuard` 32、`ServerSet` 12（`ServerSet/<n>/EventReward|MainEvent|DealCashItem_N.bin`）、`Data` 4（`Data/89024/89024.GNV|UII|UIQ|UIS`）、`Ini` 3（`account.opt`、`g53653.opt`、`h53653.opt`）、`Sound` 1（`Sound/bgm/Christmas_Town.mp3`）。按扩展名：bin 125、tga 47、tif 17、erl 15、des 13、beff 4、opt 3，其余 11 项各 1。
**仅 2025 = 4**：`$PLUGINSDIR/` 的 4 个 NSIS 安装器残留（`InstallOptions.dll` 等）——非游戏内容。

**对已有工作的含义（重要）**：
- **前端面板布局 bin（LXJ-753 更正）**：`ServerListDlg.bin`、`IDDlg.bin`、`IDDlg_N.bin`、`NumberPad.bin`、`CharMakeNewDlg.bin`、`CharSelectDlg.bin` 为**共享一致**；**`IDDlg_N2.bin`、`IDDlg_N3.bin` 是 2026 独有文件（only_in_2026），不在共享一致段**（LXJ-739 登录框已按 2026 基线使用 `IDDlg_N3`）。原句「前端 5 面板布局 bin 不在 diff 清单（共享一致段）」对 IDDlg_N2/N3 有误，已更正。
- 但 **22/110 张 C03 数据表、`SoundList.bin`、`Ini/ServerList.bin`、14 个 InterfaceScript、若干图片 atlas** 在 2026 与 2025 不同 → 凡是**以 CN2025 散文件为依据**的单元，必须按 2026 重取/核对，**不得当 2026 一致**。

## 3. 覆盖矩阵更新

- `Tools/replica_coverage.py`：`baseline_2026` 增加取值 **`differs`**（「该单元所用原版文件已证 2026 与 2025 不同，需按 2026 重取/核对」），渲染加两个差异台账行。
- 新增单元 **`X.BASELINE.LOOSE`**（`readback_verified`，verify `py Tools/baseline_diff_2026_loose.py --check`，expect `BASELINE_DIFF_2026_LOOSE: PASS files_2025=5024 files_2026=5255 shared=5020 shared_equal=4937 shared_diff=83 only_2025=4 only_2026=235`）→ 单元 33→34，X 6→7。
- `M2.CATALOG.TABLES` `pending_diff → differs`（110 表中 22 张不同，88 张一致）；`M3.AUDIO.EVENTS` `pending_diff → differs`（`Sound/SoundList.bin` 不同）；`X.BASELINE.DIFF` notes 改为「散文件见 X.BASELINE.LOOSE」。
- `Docs/REPLICA-COVERAGE.md` 重生成：`STATUS: not_started=5 extracted=3 implemented=8 readback_verified=16 original_verified=0 blocked=2`（34 单元）；`Docs/plans/replica-global-plan.md` §1 / §7 同步。

## 4. 怎么验证的

```bash
py Tools/baseline_diff_2026_loose.py --write
# -> BASELINE_DIFF_2026_LOOSE: WROTE Assets/OriginalClient/manifests/baseline-diff-2026-loose.json
#    BASELINE_DIFF_2026_LOOSE: PASS files_2025=5024 files_2026=5255 shared=5020 shared_equal=4937 shared_diff=83 only_2025=4 only_2026=235
py Tools/baseline_diff_2026_loose.py --check
# -> BASELINE_DIFF_2026_LOOSE: PASS files_2025=5024 files_2026=5255 shared=5020 shared_equal=4937 shared_diff=83 only_2025=4 only_2026=235
py Tools/baseline_diff_2026_loose.py --verify
# -> BASELINE_DIFF_2026_LOOSE: VERIFY PASS files_2025=5024 files_2026=5255 shared=5020 shared_equal=4937 shared_diff=83 only_2025=4 only_2026=235 (re-read trees match the ledger)
py Tools/replica_coverage.py --write && py Tools/replica_coverage.py --check
# -> REPLICA_COVERAGE: PASS units=34 m0=8 m1=10 m2=2 m3=7 x=7 unverified_claims=0
#    STATUS: not_started=5 extracted=3 implemented=8 readback_verified=16 original_verified=0 blocked=2
py Tools/baseline_diff_2026.py --check
# -> BASELINE_DIFF_2026: PASS paks=7 shared=17752 shared_equal=17752 shared_diff=0 only_2025=0 only_2026=543 entries_2026=18295
py Tools/audit_original_client_plan.py   # ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/preflight.py                    # PREFLIGHT: ready
bash Tools/audit_tooling.sh              # RESULT: clean
bash Tools/log_scan.sh                   # RESULT: 0 problem(s) worth reading
py Tools/audit_data.py                   # skill doc : matches FIXED_PAYLOAD_17（既有 BLK-001 仍在，非本卡引入）
py Tools/retro.py check                  # RESULT: OK
py Tools/harvest_skill.py --check        # class register is up to date
```

## 5. 覆盖范围与盲区

- 覆盖：两侧全部散文件（除 `*.pak`）逐文件 SHA-256 比较（`--write`/`--verify` 两次独立重算一致）；差异清单（83 不同 / 235 仅 2026 / 4 仅 2025）与按顶层目录/扩展名统计；C03 110 表与 diff 清单交叉核对（22 张不同）；矩阵更新 + `differs` 语义。
- 盲区：
  - 只比字节，**不解释差异语义**（差异是新内容/活动/修复/版本更新？**未逐条鉴定**）；
  - 不覆盖 `*.pak`（LXJ-748）；不覆盖运行期生成文件（账号/缓存）；不运行客户端、不联网；
  - `baseline_2026` 的 `differs` 只标了有直接文件证据的两个单元；其余 `pending_diff` 单元（如前端面板/状态机/UI 窗口/原型玩法单元等）**未逐项核对**各自用到的散文件，仍按 `pending_diff` 记账（不得写成 2026 一致）。
  - 一致性只到「字节是否相同」层；不同文件对现有实现的具体影响（如 22 张表哪些字段变了、`ServerList.bin` 差异是否影响服务器列表显示）**未展开分析**。

## 6. 下一步（候选）

1. **diff_entries_2026_triage**：543 条 2026 pak 差异条目 + 235 条仅 2026 散文件 + 83 个不同散文件的用途鉴定（可一卡一起做「2026 差异条目用途鉴定」）。
2. **per_unit_baseline_reconcile**：逐单元核对 `pending_diff` 单元所用散文件（如前端面板的 atlas、UI 窗口表、战斗/怪物/掉落用到的 `SkillList`/`MonsterList`/`ItemList` 等 2026 版本）→ 更新 `baseline_2026` / 按 2026 重取。
3. **runtime_observation_owner_review**：owner 按 `Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图。
4. **map19_rebuild**：M1.MAP19.SCENE not_started；LXJ-748 探针 19.* 共享一致 → 用 17 图流程开始 19 图（玉门关）。
5. **research_unblock_supply**：研究区 dispatch blocked 的 effect_content / ui_layout_events / data_tables / network_protocol 排解阻计划。
