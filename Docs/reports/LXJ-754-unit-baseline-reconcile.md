# LXJ-754 报告：逐单元 baseline_2026 核对（pending_diff 单元的散文件探针）

日期：2026-12-31；任务卡：`Docs/tasks/LXJ-754.md`；原资产修改：`否`（只读台账 + 两侧散文件 `stat`；写文本台账）。

## 1. 做了什么

- 新增 `Tools/unit_baseline_reconcile.py`（`--write / --check`）：声明 `PROBES`（9 个 `pending_diff` 单元 → 其工具实际读取的散文件相对路径），对每条探针在 `baseline-diff-2026-loose.json`（LXJ-752）中查 `shared_diff` / `only_in_2026` / `only_in_2025`；不在任何 diff 清单则读两侧 `stat` 确认都存在 → `equal`。
  - 单元 verdict：全 `equal` → `identical`；任一 `differs/only_2026/only_2025` → `differs`；有 `not_found`/无探针 → `unverified`。
  - 输出 `Assets/OriginalClient/manifests/unit-baseline-2026.json`（每单元：verdict、counts、逐探针 verdict）。`--check` 内存重建比对，`unverified=0` 才 PASS。

## 2. 探针结果（`UNIT_BASELINE_2026: PASS units=9 identical=2 differs=7 unverified=0`）

| 单元 | verdict | 探针计数 | 关键证据（非 equal 的探针） |
| --- | --- | --- | --- |
| `M0.FRONT.PANELS` | **differs** | 8 eq / 3 diff / 1 only26 | `Image/image_msg.bin`、`Image/image_path.bin`、`Image/2D/6.tif` 不同；`Image/InterfaceScript/IDDlg_N3.bin` 仅 2026；其余 6 布局 bin + `login_bar_*.tif` 一致 |
| `M0.FLOW.STATE_MACHINE` | **differs** | 6 eq / 1 only26 | 7 个布局 bin 中 6 一致，`IDDlg_N3.bin` 仅 2026 |
| `M2.UI.WINDOWS` | **differs** | 6 diff / 2 only26 | `11_N/19/24/56/BigMap/QuestTotal.bin` 不同；`MainEvent.bin`、`AutoHunting_N.bin` 仅 2026 |
| `M3.NPC.SHOPS` | **differs** | 4 diff / 1 only26 | `InterfaceScript/Npc_Script.bin`、`Image/Npc_Msg.bin`、`Npc_HyperText.bin`、`Resource/StaticNpc.bin` 不同；`Resource/Npc_Script.bin` 仅 2026（NPC.pak 422/422 仍一致） |
| `M3.PET.TITAN` | **differs** | 5 diff | `PetList.bin`、`PetMergeList.bin`、`PetDetail.bin`、`PetInven.bin`、`PetMerge.bin` 不同（Pet.pak 共享 619 一致 + 17 仅 2026） |
| `M3.VIDEO.INTRO` | **identical** | 1 eq | `Image/Movie/Intro.avi` 两侧逐字节一致（不在 loose diff 清单；sha256 两侧相同 `52b7c098…`） |
| `M3.CHARACTERS.ALL` | **differs** | 6 diff | `ModList_M.bin`、`ModList_W.bin`、`AvatarEquip.bin`、`WearedHatListIncludeHair.bin`、`PhysiqueHairList.bin`、`Tooltipinfo.bin` 不同（+ Character.pak 386 条仅 2026） |
| `X.IMPORT.TEXTURES` | **differs** | 18 diff | image census 含散图：`Image/2D` 18 张 tif（`Title07`/`Item_15`/`6.tif`/`item_mall_*` 等）2026 与 2025 不同 |
| `X.IMPORT.AUDIO` | **identical** | 16 eq | 12 MP3 + 4 WAV 探针均一致（Sound 491/492 一致，唯一不同 `SoundList.bin` 非音频）；2026 另有 1 首新增 `Sound/bgm/Christmas_Town.mp3`（仅 2026，未导入） |

另：`M0.FLOW.ENTER_WORLD` 的 source 为「新客户端离线适配」→ `baseline_2026` 由 `pending_diff` 改 **`n/a`**（无原版散文件探针）。5 个 M1 原型单元（`COMBAT` / `MONSTERS` / `LOOT_INVENTORY` / `PROGRESSION` / `HUD`）仍 `pending_diff`，notes 补注 2026 对应差异（`SkillList.bin`/`ItemList.bin`/`MonsterList.bin`/`ItemMixList`/`ItemRandomboxCeiling`/`Dealitem`/InterfaceScript 14 不同 + 42 仅 2026 等）。

## 3. 覆盖矩阵更新

- `baseline.unit_baseline` 路径 + `Tools/replica_coverage.py` 渲染行；新增单元 **`X.BASELINE.RECONCILE`**（`readback_verified`，verify `py Tools/unit_baseline_reconcile.py --check`）。
- 10 单元改 `baseline_2026`：7 → `differs`（FRONT.PANELS、STATE_MACHINE、UI.WINDOWS、NPC.SHOPS、PET.TITAN、CHARACTERS.ALL、IMPORT.TEXTURES）、2 → `identical`（VIDEO.INTRO、IMPORT.AUDIO）、1 → `n/a`（ENTER_WORLD）。
- `Docs/REPLICA-COVERAGE.md` 重生成：`REPLICA_COVERAGE: PASS units=36 m0=8 m1=10 m2=2 m3=7 x=9 unverified_claims=0` / `STATUS: not_started=5 extracted=3 implemented=8 readback_verified=18 original_verified=0 blocked=2`。
- `baseline_2026` 分布：`identical` 13、`differs` 9、`n/a` 9、`pending_diff` 5（全是 M1 原型单元）。
- 计划 §1 / §7 同步。

## 4. 怎么验证的

```bash
py Tools/unit_baseline_reconcile.py --write
# -> UNIT_BASELINE_2026: WROTE .../unit-baseline-2026.json
#    UNIT_BASELINE_2026: PASS units=9 identical=2 differs=7 unverified=0
py Tools/unit_baseline_reconcile.py --check
# -> UNIT_BASELINE_2026: PASS units=9 identical=2 differs=7 unverified=0
py Tools/replica_coverage.py --write && py Tools/replica_coverage.py --check
# -> REPLICA_COVERAGE: PASS units=36 m0=8 m1=10 m2=2 m3=7 x=9 unverified_claims=0
#    STATUS: not_started=5 extracted=3 implemented=8 readback_verified=18 original_verified=0 blocked=2
py Tools/triage_diff_2026.py --check         # DIFF_TRIAGE_2026: PASS entries=861 ... uncategorized=0
py Tools/baseline_diff_2026_loose.py --check # BASELINE_DIFF_2026_LOOSE: PASS ... shared_diff=83 ...
py Tools/audit_original_client_plan.py       # ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/preflight.py                        # PREFLIGHT: ready
bash Tools/audit_tooling.sh                  # RESULT: clean
bash Tools/log_scan.sh                       # RESULT: 0 problem(s) worth reading
py Tools/audit_data.py                       # skill doc : matches FIXED_PAYLOAD_17（既有 BLK-001 仍在，非本卡引入）
py Tools/retro.py check                      # RESULT: OK
py Tools/harvest_skill.py --check            # class register is up to date
```

## 5. 覆盖范围与盲区

- 覆盖：9 个可探针单元的探针 verdict 与文件证据（来自工具实据引用的 source 常量）；`ENTER_WORLD` n/a 判定；5 个原型单元补注；矩阵 10 单元更新 + 新增 X.BASELINE.RECONCILE 门禁。
- 盲区：
  - 探针是**代表集**（`prepare_login_ui*.py` / `prepare_char_select_ui.py` / `prepare_login_bars.py` 等引用的 source 常量、以及 census/audio 记录中各取代表/全部条目），**不是穷尽全部依赖**（例如 UI 面板的 atlas 贴图与全部文字表未逐条列出）；
  - `differs` 只说明「所用原版文件 2026 与 2025 不同」，**不表示已按 2026 重取**；
  - 5 个原型单元仍未取原版数据 → 保持 `pending_diff`；
  - 未运行客户端、未解析文件内容语义（`differs` 的具体内容差异未展开）。

## 6. 下一步（候选）

1. **c03_tables_2026_reextract**：22 张 2026 不同的 C03 表按 2026 重取/字段级差异（大小/行数），决定下游单元按 2026 重接。
2. **runtime_observation_owner_review**：owner 按 `Docs/plans/runtime-observation-checklist.md` 批次 A 录屏/截图。
3. **map19_rebuild**：M1.MAP19.SCENE not_started；LXJ-748 探针 19.* 共享一致 → 用 17 图流程开始 19 图（玉门关）。
4. **research_unblock_supply**：研究区 dispatch blocked 的 effect_content / ui_layout_events / data_tables / network_protocol 排解阻计划。
5. **ui_text_atlas_2026_reextract**：前端面板/UI 用到的 `image_msg.bin`/`image_path.bin`/`6.tif` 等 2026 版本重取或核对。
