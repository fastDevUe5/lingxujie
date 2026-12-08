# 任务卡：LXJ-448

> owner：`当前会话`；状态：`ready`；基线提交：`见 git log -1`（LXJ-447 之后）。
> 交接预算：≤15 行；证据写 `Saved/Screenshots/` 与 `Saved/scratch/`。

## 唯一目标

创建界面 PIE 里，当前选中的发型角色**完整、居中、站直**地出现在画面里（头顶到脚底都在视口内），
并且切换发型时画面跟着换人。

## 先读

- `Docs/workflow/current.json`；`Docs/NEXT-SESSION.md` 第 448 节
- `Source/LingXuJie/LXJCharMakePawn.cpp`：`BeginPlay` 的 `Found[0]`、`Tick` 的重新获取、`ApplyCamera`
- `Source/LingXuJie/LXJFrontEndModes.cpp`：`SpawnPreviewCharacter`（缩放 1.0、0.3 s 落地定时器）

## 允许修改

- `Source/LingXuJie/LXJCharMakePawn.cpp`（必要时 `.h`）
- `Source/LingXuJie/LXJFrontEndModes.cpp`（只动预览生成/落地）
- `Saved/scratch/*.py`、`Docs/*`

## 禁止

- 不改 8 个预览资产的导出参数与材质；不动 `L_Character` 的角色资产。
- 不擅自关编辑器（`editor_restart.py --owner-approved` 仅在人明确同意时用）。

## 执行步骤

1. **相机目标改为「当前可见的预览」**：`BeginPlay`/`Tick` 取 tag `CreationPreviewHair*` 中
   `!IsHidden()` 的那一个；切换发型后重新取一次（`ApplyAppearance` 之后）。
2. **取景按脚底/头顶而不是包围盒中心**：`Target = 脚底 + 身高*0.55`，`Distance` 让身高占约 60% 画面高度。
3. PIE 验证：`LingXuJie.CharMakeHair 0/2/7`，每次截整屏 `ui.ps1 -Action shot`，并写脚本量
   「投影后的头顶/脚底 y 是否都在 [0,1] 视口内」。

## 验收命令与期望

```powershell
py Tools/mcp.py --toolset EditorToolset.EditorAppToolset --tool StartPIE --args-file Saved/scratch/pie_args.json --out-file Saved/scratch/pie_start.json
bash Tools/uepy.sh Saved/scratch/charmake_framing.py
# 期望：FRAMING: PASS（0/2/7 三次，头顶与脚底都在视口内且高度占比 50–75%）
```

## 覆盖范围与盲区

- 覆盖：相机目标选择、取景比例、切换后画面跟随。
- 盲区：真实键盘输入路径（Enhanced Input → 控制器）仍用调试命令代替。

## 止损

两轮没有改善就停止，保留整屏截图与投影数值，写卡点报告。
