# 任务卡：LXJ-449

> owner：`下一会话`；状态：`ready`；基线提交：`见 git log -1`（LXJ-448 之后）。
> 交接预算：≤15 行；证据写 `Saved/Screenshots/` 与 `Saved/scratch/`。

## 唯一目标

查清 **`index 2`（`SK_CreationPreview03`）在创建界面换发后头/颈与身体分离**的原因，并给出可执行的
修复方案：是合并网格的骨骼/权重问题，还是动画把头部骨位移。**本卡只做定位，不改资产导出参数。**

## 先读

- `Docs/workflow/current.json`；`Docs/NEXT-SESSION.md` 第 448/449 节
- `Source/LingXuJie/LXJFrontEndModes.cpp`：`SpawnPreviewCharacter`（8 个合并网格 + 各自 `_Anim`）
- `Docs/CHARACTER-RENDERING-PIPELINE.md` 第 307 行 A03：创建界面部件库与骨架的历史结论
- 截图 `Saved/Screenshots/charmake_hair2_pie.png`（头/颈分离）、`charmake_hair0_pie.png`（正常）

## 允许修改

- `Saved/scratch/*.py`
- `Docs/*`（只写诊断报告与结论，不改流程判据）

## 禁止

- 不重导出/不修改 `SK_CreationPreview*`、`_Anim`、材质与任何资产参数（owner 明确禁止）。
- 不改创建界面的取景/相机代码（LXJ-448 已验收）。
- 不擅自关编辑器；不重建关卡（本卡只需要 PIE + Python 读取）。

## 执行步骤

1. **排除取景因素**：用 LXJ-448 的 `Saved/scratch/charmake_framing.py` 驱动到 index 2，确认
   分离在画面里稳定存在（不是单帧或投影误差）。
2. **分离归属**：在 PIE 里对 index 2 的 `SkeletalMeshActor` 记录头骨与颈骨的 **world 位置差**，
   分别在 `AnimationSingleNode` 播放状态、`Stop()` 后（参考姿势）各测一次。
   - 播放时分离、停止后贴合 → 动画轨（头部骨位移）问题；
   - 两者都分离 → 合并网格/骨骼绑定或权重问题。
3. **对照**：用同一脚本测 index 0（正常）与 index 2，输出两组数值与结论。
4. 把结论写进 `Docs/NEXT-SESSION.md` 新节（含证据、可执行的修复方案 A/B，不施工）。

## 验收命令与期望

```powershell
py Tools/mcp.py --toolset EditorToolset.EditorAppToolset --tool StartPIE --args-file Saved/scratch/pie_args.json --out-file Saved/scratch/pie_start.json
bash Tools/uepy.sh Saved/scratch/charmake_head_diag.py
# 期望：逐项数值（index 0 / index 2，playing / stopped 的头颈距离）
#      最后一行 HEAD_DIAG: ANIMATION 或 HEAD_DIAG: MESH（二选一，附最小证据）
```

## 覆盖范围与盲区

- 覆盖：index 0 与 2、播放与参考姿两种状态的骨骼间距；能区分“动画轨”与“合并网格”两类原因。
- 盲区：其余 6 个发型未测；头/颈分离的**修复**不在本卡（需要 owner 同意后才能动资产或重建合并网格）；
  没有原客户端同姿态截帧作像素对照。

## 止损

两轮没有新证据就停，写卡点报告（骨名、两次测得的 world 位置/距离、截图路径、怀疑原因 A/B/C），
不得用改材质、换发型或重导资产掩盖。

## 交接

- 完成后：更新 `Docs/NEXT-SESSION.md` 最新节 + `Docs/workflow/current.json`，再 `git commit`。
- 只返回：提交、修改文件、诊断结论、偏差与风险（≤15 行）。
