# 任务卡：LXJ-599（character）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`character`；基线提交：`b699700`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 与报告路径。

## 唯一目标

给 `FLXJCharacterDef` 增加本地名册的角色等级字段（默认 1、上限 60，随 USaveGame 名册存档往返），并让选角右面板每个槽位按原作参考格式显示 `[LvNN] 名字`（个位数右对齐补空格，如 `[Lv 5] 出其不意`）；用自动化测试与 PIE 真实名册（54/5/26/45）验证显示、存档重载与面板自检。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节（LXJ-598）
- `Docs/reference/login_flow/05_char_select.png`（槽位文本 `[Lv54] 令狐冲#1`、`[Lv 5] 出其不意`）
- `Source/LingXuJie/LXJCharacterDef.h`、`Source/LingXuJie/LXJSelectWidget.cpp`（RefreshFromFlow / RunPanelCheck）
- `Source/LingXuJie/LXJProgressComponent.h`（初始等级 1、LevelCap 60）

## 允许修改

- `Source/LingXuJie/LXJCharacterDef.h`（新增 `Level` UPROPERTY 与槽位显示 helper）
- `Source/LingXuJie/LXJSelectWidget.cpp`（槽位文本、面板自检期望与 INFO 证据）
- `Source/LingXuJie/Private/Tests/LXJCreationStateTests.cpp`（纯逻辑测试）
- 任务卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`
- `Saved/AgentScratch/` 临时脚本、种子与验收截图（不入库）

## 禁止

- 不改场景/关卡/资产/相机/窗口布局；不改 `Tools/select_char_check.py`、`Tools/select_panel_check.py` 的判据来绕过错误。
- 不新增世界经验/升级与名册的同步逻辑（本轮只做字段/存档/列表显示）；不改世界玩法数值。
- 不重打包 Shipping；不擅自关闭编辑器（新增 UPROPERTY 属类布局变化，按规则用 `editor_restart.py` 关闭一次 → 磁盘 `build_all.sh --skip-level` → 再重启）；不留下测试存档。

## 执行步骤

1. `FLXJCharacterDef` 末尾加 `UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="Character", meta=(ClampMin="1", ClampMax="60")) int32 Level = 1;`、`MaxLevel = 60` 与 `FString SelectSlotLabel() const`（`[Lv%2d] %s`，等级 Clamp 1..60）；`ToLogString` 追加 `level=%d`。
2. `RefreshFromFlow` 槽位文本改为 `Definition ? Definition->SelectSlotLabel() : FString()`；`RunPanelCheck` 期望文本同源；成功 INFO 行追加 `labels=...` 作为可 grep 证据。
3. 在 `LXJCreationDefinitionTest` 增加默认等级、格式化（54→`[Lv54]`、5→`[Lv 5]`、1→`[Lv 1]`）、0/99 clamp、ToLogString 含 level 的断言。
4. `py Tools/editor_restart.py --action close --reason "class layout change: FLXJCharacterDef adds Level UPROPERTY"` → `bash Tools/build_all.sh --skip-level` → `bash Tools/run_tests.sh`（编辑器关闭时）→ `py Tools/editor_restart.py --reason "restart after disk rebuild for Level field"` → `EditorGuard -Action check`。
5. PIE on `L_CharSelect`（浮窗，warmup 3）：用 `commit_character` 种 4 个角色 云娘/甲士/青衫客/陈掌柜，Level=54/5/26/45 → `bash Tools/uepy.sh Tools/select_panel_check.py` 与 `bash Tools/uepy.sh Tools/select_char_check.py` → Snapshot + Screenshot 存 `Saved/Screenshots/LXJ599_select_levels_pie.png`；`StopPIE` → 同图再次 `StartPIE` → 重跑 `select_panel_check.py` 验证存档重载后等级标签不变；删除测试存档并复验空名册；恢复 `L_ReplicaMap17` 默认视角。
6. 跑日志/工作流/数据门禁，写 `Docs/NEXT-SESSION.md` 新节并提交，最后用 `py Tools/handoff.py --spec Saved/AgentScratch/handoff_lxj599.json` 做指针提交。

## 验收命令与期望

```bash
# 磁盘编译（编辑器关闭时）
bash Tools/build_all.sh --skip-level
# Result: Succeeded / Done

bash Tools/run_tests.sh
# ALL TESTS PASSED（含 LingXuJie.Creation.Definition）

# PIE on L_CharSelect，名册 4 人 Level=54/5/26/45
bash Tools/uepy.sh Tools/select_panel_check.py
# SELECT_PANEL: PASS failures=0 | INFO ... labels=[Lv54] 云娘,[Lv 5] 甲士,[Lv26] 青衫客,[Lv45] 陈掌柜

bash Tools/uepy.sh Tools/select_char_check.py
# SELECT_CHAR: PASS seats=4 roster=4 actors=12 names=云娘,甲士,青衫客,陈掌柜 materials=35/35

bash Tools/log_scan.sh
# RESULT: 0

py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：默认等级与格式化的纯逻辑测试；真实 PIE 名册种入 4 个等级后槽位文本自检 PASS 与日志 `labels=` 证据；StopPIE→StartPIE 后再次 PASS 证明 `Level` 经 `XLXJSaveGame` 往返；截图人工对照 `[LvNN]` 右对齐与间距。
- 盲区：不验证旧版 `.sav` 缺 `Level` tag 的兼容（无旧存档样本，理论走默认值 1，⚠️ 未验证）；不验证世界升级写回名册（本轮范围外）；不声称 Shipping 已目视。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得改判据、删测试或非官方绕路掩盖。字段布局变更必须走磁盘编译，不在 PIE 中 Live Coding。

## 交接

- 完成后：结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再
  `py Tools/handoff.py --spec Saved/AgentScratch/handoff_lxj599.json`；未提交不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`skill doc : matches`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 已为 `FLXJCharacterDef` 增加 `Level`（默认 1、Clamp 1..60，随 `ULXJSaveGame` 名册存档）与 `SelectSlotLabel()`（`[Lv%2d] %s`）；选角右面板、`RunPanelCheck` 期望与日志同源。
- 验收：磁盘编译 Succeeded；`run_tests.sh` 23 通过 / 0 失败；PIE 名册 54/5/26/45 → `SELECT_PANEL: PASS failures=0 ... labels=[Lv54] 云娘,[Lv 5] 甲士,[Lv26] 青衫客,[Lv45] 陈掌柜`、`SELECT_CHAR: PASS seats=4 roster=4 actors=12 names=云娘,甲士,青衫客,陈掌柜 materials=35/35`；StopPIE→StartPIE 重载后 PASS；空名册 PASS `count=0 selected=-1`。
- 截图：`Saved/Screenshots/LXJ599_select_levels_pie.png`；门禁 `log_scan RESULT: 0`、`PREFLIGHT: ready`、`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、`harvest_skill up to date`。
- 偏差与风险：旧版无 `Level` 的 `.sav` 兼容与世界升级写回名册未验证（本轮范围外）；未重打包 Shipping。测试存档已删除并恢复默认 `L_ReplicaMap17` 视角 `(8950,-6200,3900) yaw0 pitch-2`。
- 完整证据：`Docs/NEXT-SESSION.md` 第 641 节（工作提交见 handoff 指针）。
