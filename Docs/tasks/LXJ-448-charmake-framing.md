# 任务卡：LXJ-448

> owner：`当前会话`；状态：`done`；基线提交：`见 git log -1`（LXJ-447 之后）。
> 交接预算：≤15 行；证据写 `Saved/Screenshots/` 与 `Saved/scratch/`。

## 完成记录（2026-12-08，19:30）

- 相机目标改为「当前可见的 `CreationPreviewHair*`」：每 tick 查一次，切换发型后自动换人
  （原先 `Found[0]` 会取到地图里隐藏的预置 actor）。
- 取景按包围盒脚底/头顶：`Target = 脚底 + 身高*0.55`；距离不再写死，而是从**引擎真实投影矩阵**
  `M[1][1] = 1/tan(HalfFOVY)` 反推（PIE 把视口约束成 16:9，用窗口比例算会偏 20%），目标占高 60%。
- 验收 `FRAMING: PASS`：0/2/7 三次均为 top 0.231、feet 0.818、coverage 0.586、centre_x 0.44。
- 截图：`Saved/Screenshots/charmake_hair{0,2,7}_pie.png`（PIE HighResShot，1013×688）。
- 新发现（不在本卡范围）：`index 2` 换发后头/颈与身体分离，疑似合并资产问题，未改资产。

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
# 期望：FRAMING: scheduled (0/2/7) -> .../charmake_framing.json
powershell -ExecutionPolicy Bypass -File Saved\scratch\Read-Framing.ps1
# 期望三行 OK + FRAMING: PASS（top 0.231 / feet 0.818 / coverage 0.586 / centre 0.44）
```

> 脚本在 `Saved/scratch/`（不入库）：`charmake_framing.py` 用 Slate tick 回调驱动 0/2/7 并写数值，
> `Read-Framing.ps1` 轮询结果并给出门禁。`charmake_framing.py` 不能在一次阻塞调用里等相机更新：
> `ApplyCamera` 在下一个游戏 tick 才跑。

## 覆盖范围与盲区

- 覆盖：相机目标选择（可见性而不是 `Found[0]`）、取景比例（真实投影矩阵）、0/2/7 切换后画面跟随；
  三次投影数值与 PIE HighResShot 截图互相印证。
- 盲区：真实键盘输入路径（Enhanced Input → 控制器）仍用 `LingXuJie.CharMakeHair` 调试命令代替；
  **`index 2` 头/颈与身体分离**（截图可见，疑似合并资产/骨骼问题；本卡禁止改资产，未排查）；
  动画使包围盒高度在 169–214 cm 间变化，相机每帧按当前身高重算距离（角色占屏恒定，当前场景
  只有天空、无地面参照，看不出缩放）；HighResShot 不包含 UMG 面板；没有覆盖女性/其他分组。

## 止损

两轮没有改善就停止，保留整屏截图与投影数值，写卡点报告。
