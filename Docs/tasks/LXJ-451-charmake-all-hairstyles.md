# 任务卡：LXJ-451

> owner：`—`；状态：`superseded`（2026-12-09 被 LXJ-452 部件化路线取代，不再按合并预览做 8 发型门禁）。
> 交接预算：≤15 行；证据写 `Saved/Screenshots/` 与 `Saved/scratch/`。

## 唯一目标

创建界面 **8 个发型全部**在固定机位里正确显示：每次恰好一个预览可见、头在脖子上、
投影数值通过取景门禁；产出 8 张固定机位图和一张 8 联对比图。

## 先读

- `Docs/workflow/current.json`；`Docs/NEXT-SESSION.md` 第 452 节（hair03 镜像修复）
- `Saved/scratch/charmake_framing.py`（现有 0/2/7 三点门禁）、`Read-Framing.ps1`
- `Saved/scratch/charmake_set_hair.py` / `charmake_shot.py`

## 允许修改

- `Saved/scratch/*.py`、`Saved/scratch/*.ps1`
- `Docs/*`（记录结果）

## 禁止

- 不改导出器/资产（本卡只验证；hair03 镜像已由 LXJ-450 收口）。
- 不改取景/相机代码；不擅自关编辑器。

## 执行步骤

1. 起 PIE（`load_charmake.py` + StartPIE），确认 8 个 `CreationPreviewHair*` 生成。
2. 把 `charmake_framing.py` 的 `INDICES` 扩到 `range(8)`（或复制成 `charmake_framing_all.py`），
   逐档切发型、等 20 tick、量 top/feet/coverage/centre，写 JSON。
3. 每档截一张 HighResShot，命名 `charmake_hair{N}_final.png`；拼 8 联图。
4. 目视检查：头/颈贴合、没有浮空零件；hair03 是整体镜像（LXJ-450 的既定代价）。

## 验收命令与期望

```powershell
bash Tools/uepy.sh Saved/scratch/charmake_framing_all.py
# 期望：FRAMING_ALL: PASS（8 档 top/feet 在 [0,1]，coverage 0.50-0.75，centre 0.30-0.60）
powershell -ExecutionPolicy Bypass -File Saved\scratch\Read-Framing.ps1
```

## 覆盖范围与盲区

- 覆盖：8 个发型的可见性、投影取景、固定机位画面、hair03 镜像后的头颈贴合。
- 盲区：面板其他行（脸/武器/身高/体型）仍只改标签，不在本卡；真实键盘输入仍未验证；
  没有原客户端同姿态像素对照。

## 止损

某档数值出界或画面有分离时，先保留该档截图与 JSON，再判断是取景（相机）还是资产（导出）问题；
不得用改阈值或跳过该档掩盖。

## 交接

- 完成后更新 `Docs/NEXT-SESSION.md` 最新节 + `Docs/workflow/current.json`，再 `git commit`。
- 只返回：提交、8 档 PASS/FAIL、截图路径（≤15 行）。
