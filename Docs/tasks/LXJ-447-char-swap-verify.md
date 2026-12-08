# 任务卡：LXJ-447

> owner：`当前会话`；状态：`blocked`（等模块加载方式）；基线提交：`78f3fca`。
> 交接预算：≤15 行；完整证据留在 `Saved/scratch/` 与 `Saved/Screenshots/`。

## 唯一目标

把 `78f3fca` 里已写完的创建界面换发代码**真正装进编辑器**，并在 `L_CharMake` 的 PIE 里用机器证据证明
「选不同发型 → 预览显示的 actor 变化」，而不是只看截图。

## 先读

- `Docs/workflow/current.json`
- `Docs/NEXT-SESSION.md` 第 446 节（卡点证据）
- `Source/LingXuJie/LXJFrontEndModes.cpp`：`SpawnPreviewCharacter()` / `ApplyAppearance()`
- `Source/LingXuJie/LXJCharMakeController.cpp`：`OnMove` / `OnCancel` 的通知链

## 允许修改

- `Source/LingXuJie/LXJFrontEndModes.cpp`、`LXJCharMakeController.cpp`（必要时 `.h`）
- `Saved/scratch/*.py`（一次性脚本）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡

## 禁止

- 不改 8 个预览资产的导出参数、材质、阈值；不删已有的验收。
- 不擅自关编辑器；`editor_restart.py` 的理由必须真实（不得把函数体改动写成 class layout）。
- 不用「截图看起来对」代替机器判据。

## 执行步骤

1. **让模块加载**（二选一，需 owner 明确同意其一）：
   - A. `editor_restart.py --action close` → `bash Tools/build_all.sh --skip-level` → `EditorGuard -Action restart` → `SetupLayout.ps1`；
   - B. owner 在编辑器里点状态栏 Live Coding 按钮 / 按 `Ctrl+Alt+F11`，随后我从日志确认 patch 生成。
2. **加一条可机器调用的切换入口**（避免只能靠键盘输入验证）：
   在 `LXJFrontEndModes.cpp` 加 `FAutoConsoleCommandWithWorld`（例如 `LingXuJie.CharMakeHair <0..7>`），
   内部取 `ALXJCharMakeGameMode*` 并调用 `ApplyAppearance(Definition)`；只用于调试，不接线到玩法。
3. **PIE 验证**：
   - `StartPIE`（`L_CharMake`，`PlayMode_InViewPort`，warmup ≥3 s）；
   - 日志必须是 `CHARMAKE: 8 hairstyle preview(s) spawned`；
   - PIE 里执行 `LingXuJie.CharMakeHair 2`，再用脚本遍历 PIE world 的 `ASkeletalMeshActor`，
     断言「带 `CreationPreviewHair2` 的可见、其余 7 个隐藏」；
   - 同法验证 index 0 与 index 7，最后 `StopPIE`。
4. **画面证据**：换发前后各截一张（编辑器视口或 PIE 截图通路，按现有工具），只作辅证。

## 验收命令与期望

```powershell
bash Tools/uepy.sh Saved/scratch/charmake_hair_switch.py    # 本卡新增的一次性验证脚本
# 期望：HAIR_SWITCH: PASS（index 0/2/7 各一次，每次唯一可见）
```

```powershell
bash Tools/log_scan.sh; py Tools/preflight.py
# 期望：RESULT: 0；PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：模块加载、8 个预览 actor 生成、`ApplyAppearance` 的可见性切换（0/2/7 三个索引）。
- 盲区：真实键盘输入路径（Enhanced Input → 控制器）仍未验证；面板文字 `发型=--`、旧预览 329 cm 两条既有问题不在本卡。

## 止损

Live Coding / 重启两条路都失败且两轮没有新证据 → 停止，保留 UBT 日志与 `LogLiveCoding` 行，交 owner 决定。

## 交接

- 完成后更新 NEXT-SESSION 447 + `current.json`（status=ready，next_task=LXJ-448）并提交。
