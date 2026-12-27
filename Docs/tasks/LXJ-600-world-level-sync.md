# 任务卡：LXJ-600（character）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`character`；基线提交：`3bba0d0`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 与报告路径。

## 唯一目标

从选角进入世界时按当前名册角色的 `Level` 初始化玩家进度等级与已累积属性；世界内玩家升级时把新等级写回当前选中角色并保存到 `ULXJSaveGame`，使选角槽位 `[LvNN]` 在重载后反映新等级；同时把名册中异常/缺失等级夹到 `1..60`（旧档缺失字段走默认 1）。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 最新节（LXJ-599）
- `Source/LingXuJie/LXJCharacterDef.h`、`LXJProgressComponent.h/.cpp`、`LXJFlowSubsystem.h/.cpp`、`LXJGameMode.h/.cpp`、`LXJSaveGame.h`
- `Source/LingXuJie/Private/Tests/LXJProgressTests.cpp`、`LXJCreationStateTests.cpp`
- `Tools/select_panel_check.py`、`Saved/AgentScratch/lxj599_seed.py`（PIE 名册验收方式）

## 允许修改

- `Source/LingXuJie/LXJCharacterDef.h`（等级归一化 helper；不新增 UPROPERTY/UFUNCTION）
- `Source/LingXuJie/LXJProgressComponent.h/.cpp`（`InitializeLevel` 与奖励逻辑复用）
- `Source/LingXuJie/LXJFlowSubsystem.h/.cpp`（`SetSelectedCharacterLevel`、名册等级夹取）
- `Source/LingXuJie/LXJGameMode.h/.cpp`（进入世界初始化进度、绑定升级写回）
- `Source/LingXuJie/Private/Tests/LXJProgressTests.cpp`、`LXJCreationStateTests.cpp`
- 任务卡、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、`Docs/WORKFLOW-CORE.md`/`Docs/workflow/lessons.json`（retro 自动写入）、`Saved/scratch/` 与 `Saved/AgentScratch/` 临时脚本及验收证据（不入库）

## 禁止

- 不改经验曲线、每级属性数值、`LevelCap=60`、怪物奖励或世界玩法平衡；不改场景/关卡/资产/相机/窗口布局。
- 不新增 Blueprint/UMG/DataTable/存档槽；不把等级写回其他槽位（只写当前选中的 `SelectedCharacterIndex`）。
- 不重打包 Shipping；不擅自关闭编辑器（跑自动化测试/commandlet 属合法关闭理由，用 `editor_restart.py` 记录）。
- 不得放宽或改写 `select_panel_check.py`、`select_char_check.py` 判据来绕过错误；收尾不得留下测试名册改动（备份后还原）。

## 执行步骤

1. `FLXJCharacterDef` 增加 `int32 ClampedLevel() const`（`FMath::Clamp(Level, 1, MaxLevel)`），`SelectSlotLabel` 复用它；`LoadRoster` 对每条 `Characters[i].Level = Characters[i].ClampedLevel()`（异常值记日志）并在 `CommitCharacter` 中把副本等级归一化后入册。
2. `ULXJProgressComponent` 增加 `void InitializeLevel(int32 InLevel)`：夹到 `1..LevelCap`，把 `Experience` 归零，补发以达到等级所需的每级属性奖励（把它从 `ApplyLevelUp` 里抽成只加属性的私有 helper；初始化不广播 `OnLevelUp`、不启动升级闪烁，重复同等级初始化不叠加）。保留 `AddExperience` 行为不变。
3. `ULXJFlowSubsystem` 增加 `bool SetSelectedCharacterLevel(int32 NewLevel)`：无选中返回 false；夹到 `1..FLXJCharacterDef::MaxLevel`；等级不变直接 true；否则写回当前选中 def、`++RosterRevision`、日志 `character level synced: slot=%d name=%s level=%d` 并 `SaveRoster()`。
4. `ALXJGameMode::ApplyCreationDefToPlayer` 成功应用到玩家后：`Progress->InitializeLevel(Def.Level)`；绑定 `Progress->OnLevelUp.AddUObject(this, &ALXJGameMode::HandlePlayerLevelUp)`；处理器调用 `Flow->SetSelectedCharacterLevel(NewLevel)` 并记录 `[LingXuJie] SYNC: level up -> roster ...` 日志；无 committed def 的直进世界路径保持原样。
5. 在 `LXJProgressTests.cpp` 增加 `LingXuJie.Progress.InitializeLevel`：等级 4 初始化得到 `Level=4, Experience=0`，基础 300 血增至 `300+18*3`，攻击百分比 `0.04*3`，`OnLevelUp` 计数 0；0→1、999→60；重复 InitializeLevel(4) 不重复加属性；随后 `AddExperience(250)` 仍正常到 5 且广播 1 次。在 `LXJCreationStateTests.cpp` 断言 `ClampedLevel`（0→1、99→60）与 `SelectSlotLabel` 同源。
6. 编译与测试：因需跑自动化测试 commandlet，用 `py Tools/editor_restart.py --action close --reason "commandlet: run automation tests for LXJ-600 world level sync"` → `bash Tools/build_all.sh --skip-level` → `bash Tools/run_tests.sh` → 重启编辑器（`EditorGuard.ps1 -Action restart -ApplyLayout` 或 `editor_restart.py`）→ `EditorGuard -Action check`。若用 Live Coding 能通过也须在跑测试前按 commandlet 规则关闭编辑器。
7. PIE 端到端：先备份 `Saved/SaveGames/LXJCharacters.sav`；在 `L_CharSelect` 用现有名册选中角色 陈掌柜（level 45）→ PIE 内 Python 探针读取进入世界后的玩家 `ULXJProgressComponent`（`level=45`, `experience=0`, `max_health` 与 `attack_percent` 已累积，`GetLevelUpFlashPercent()==0`）→ 对玩家调用 `AddExperience(2300)` 触发升级到 46 → 断言 `FLXJFlowSubsystem` 当前选中 def 的 `level` 等于 46、存档变化、选角面板标签为 `[Lv46] 陈掌柜`（其他槽位不变）；StopPIE→StartPIE 重载选角验证标签，再进世界复核从存档初始化回 46 与属性 `1110 / 1.80`。最后停 PIE、还原备份存档与默认 `L_ReplicaMap17` 视角。
8. 跑 `bash Tools/log_scan.sh`、`py Tools/preflight.py`、`bash Tools/audit_tooling.sh`、`py Tools/audit_data.py`、`py Tools/harvest_skill.py --check`；写 `Docs/NEXT-SESSION.md` 新节，提交工作；最后 `py Tools/handoff.py --spec Saved/AgentScratch/handoff_lxj600.json` 做指针提交。

## 验收命令与期望

```bash
# 编辑器关闭时（自动化测试 commandlet）
bash Tools/build_all.sh --skip-level
# Result: Succeeded

bash Tools/run_tests.sh
# ALL TESTS PASSED（含 LingXuJie.Progress.InitializeLevel）

# PIE on L_CharSelect/L_ReplicaMap17 后，PIE 探针（Saved/scratch/lxj600_probe.py）
bash Tools/uepy.sh Saved/scratch/lxj600_probe.py
# LXJ600_PROGRESS: PASS roster_name=陈掌柜 roster_level=45 progress_level=45 exp=0.0 max_health=1092.0 attack=1.760 flash=0.0000 failures=0
# 调 AddExperience(2300) 后：level=46 roster_level=46 label=[Lv46] 陈掌柜 max_health=1110.0 attack=1.800

bash Tools/log_scan.sh
# RESULT: 0
py Tools/preflight.py
# PREFLIGHT: ready
```

（`preflight` 要求本节有至少一个 fenced code block；命令必须可原样复制。）

## 覆盖范围与盲区

- 覆盖：纯逻辑测试证明 `InitializeLevel` 的等级夹取、经验清零、属性补发、无升级广播、幂等与后续 AddExperience；PIE 真实玩家组件证明选角等级进入世界后生效、升级经 `OnLevelUp→GameMode→Flow→SaveRoster` 写回选中角色并持久化、选角标签随 `[LvNN]` 更新、其他槽位不变；`LoadRoster` 夹取逻辑由代码审阅 + 单元测试 `ClampedLevel` 覆盖。
- 盲区：不验证真实旧版二进制 `.sav` 缺少 `Level` tag 的反序列化（无旧样本；UE 缺失 tag 走默认值 1，且 `LoadRoster` 会夹取，但 ⚠️ 未实测旧档二进制）；不验证多玩家网络同步（单机原型）；不重打包/目视 Shipping；不验证 HUD 显示数值（仅组件属性）；测试存档在收尾会还原，不留下改动。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得改判据、删测试或非官方绕路掩盖。若 Live Coding 与磁盘构建结果不一致，以磁盘构建 + `run_tests.sh` 为准。

## 交接

- 完成后：结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再
  `py Tools/handoff.py --spec Saved/AgentScratch/handoff_lxj600.json`；未提交不算完成。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、`bash Tools/audit_tooling.sh`（`RESULT: clean`）、`py Tools/audit_data.py`（`skill doc : matches`）、`py Tools/harvest_skill.py --check`（up to date）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交 `<工作提交短号>`；验收：`build_all --skip-level Succeeded`、`run_tests.sh completed=24 failed=0 ALL TESTS PASSED`、PIE 45→46 写回/存档/重载/标签/再入世界全部 `LXJ600_PROGRESS: PASS`；`log_scan RESULT: 0`、`preflight PREFLIGHT: ready`、`audit_tooling clean`、`audit_data matches FIXED_PAYLOAD_17`、`harvest_skill up to date`、`retro check OK`。
- 偏差与风险：PIE 用现有选中角色 陈掌柜（45→46）而非新种 5 级角色；未实测旧版缺 `Level` tag 二进制 `.sav` 迁移；未重打包/未目视 Shipping；测试存档已还原，编辑器留在 `L_ReplicaMap17` 默认相机。
- 完整证据：`Docs/NEXT-SESSION.md` 第 642 节 / `Saved/AgentScratch/lxj600_*`、`Saved/scratch/lxj600_*`
