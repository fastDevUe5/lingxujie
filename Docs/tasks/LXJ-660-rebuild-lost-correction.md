# 任务卡：LXJ-660（verification）核实并更正 LXJ-659 后的关卡重建结论（LOST=138 是修复前中间态）

> owner：`lead`；执行级别：`L1 稳定执行`。
> 状态：`done`
> scope：`verification`；基线提交：`a57750ba`。
> **本卡是合同**：只写目标／边界／验收／盲区／止损。**结果最多 5 行**（提交、验收 PASS 行、偏差与风险）+ 指向 NEXT-SESSION 节号。

## 唯一目标

核实 LXJ-659 记录里「整关卡重建在冻结台账回退修复后仍 `MANIFEST LOST=138`（MX_LIGHT 17、MX_OBJ 121，307→169 actor）」这一结论是否属实，并用 `bash Tools/uepy.sh Tools/rebuild_in_editor.py` 复验重建；若结论错误，更正 `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-659-monster-authoritative-stats.md` 与 LXJ-659 卡结果里的对应文字，并把复验结果写进新报告与 NEXT-SESSION 第 702 节。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 701 节
- `Saved/Logs/LingXuJie.log` 的 `MANIFEST:` 行（09:45:00 UTC 与 09:50:14 UTC 两次重建）
- `Saved/level_manifest_before.json` / `Saved/level_manifest_after.json`（`actor_count` 与时间戳）
- `Tools/rebuild_in_editor.py`、`Tools/level_manifest.py` 的 `before/after/LOST/NEW/MOVED/CHANGED` 语义

## 允许修改

- `Docs/AUTHORITATIVE-TABLES.md`、`Docs/reports/LXJ-659-monster-authoritative-stats.md`（更正段）、`Docs/reports/LXJ-660-rebuild-lost-correction.md`（新建）
- `Docs/tasks/LXJ-659-monster-authoritative-stats.md`（结果行更正）、本卡
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（经 `Tools/handoff.py`）

## 禁止

- 不改 `Source/`、`Tools/`、`Assets/`、`Content/`、`Config/`；不重烤 Shipping；不直接 taskkill；不关编辑器（本轮只在编辑器内重建 + 复验日志）。
- 不提交重建产生的 `Content/Maps/LingXuJie.umap` 差异（复验后 `git checkout -- Content/Maps/LingXuJie.umap` 保持 HEAD 的 307 actor 版本）。

## 执行步骤

1. 对照 `Saved/Logs/LingXuJie.log`：09:45:00 UTC 第一次重建（`before 307 actors, after 169 actors`、`LOST 138`）与 09:50:14 UTC 第二次重建（`before 169 actors, after 307 actors`、`nothing lost`、`NEW 138`、`MX_SMOKE dz=+3746`、`nothing changed`）。
2. 跑 `bash Tools/uepy.sh Tools/rebuild_in_editor.py`（编辑器内重建，`REBUILD OK`），读日志尾部 `MANIFEST:` 行与 `Done. N actors`。
3. `git checkout -- Content/Maps/LingXuJie.umap` 保持 HEAD 版本；`bash Tools/log_scan.sh` 期望 `RESULT: 0`；`py Tools/preflight.py` 期望 `PREFLIGHT: ready`。
4. 更正三处文档文字、写报告与 NEXT-SESSION 第 702 节、卡改 done、提交工作、`py Tools/handoff.py --spec Saved/AgentScratch/lxj660_handoff.json`。

## 验收命令与期望

```bash
bash Tools/uepy.sh Tools/rebuild_in_editor.py
# REBUILD OK；LingXuJie.log: Done. 307 actors；MANIFEST: before 307 actors, after 307 actors / nothing lost / nothing added / nothing changed
bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：重建前后 manifest 对比（actor 数、LOST/NEW/MOVED/CHANGED）；日志行与文件时间戳互证；文档文字与实测一致。
- 盲区：`level_manifest` 只比对 label/class/位置/旋转/材质/灯参数等清单字段，不含每个 actor 的全部属性；未跑 PIE 截图（本轮无视觉改动）；未重烤 Shipping。

## 止损

同一问题两轮没有新证据就停止，写卡点报告；不得用改基准或删日志的方式让对比通过。

## 交接

- 工作提交后：`py Tools/handoff.py --spec Saved/AgentScratch/lxj660_handoff.json`（spec 字段见 `Tools/handoff.py` 头注释）。

## 结果（≤5 行）

- 提交：工作提交（见 `git log -1`）；验收：`bash Tools/uepy.sh Tools/rebuild_in_editor.py` → `REBUILD OK`、日志 `10:13:48 UTC` `Done. 307 actors`、`MANIFEST: before 307 actors, after 307 actors`、`nothing lost / nothing added / nothing changed`；`bash Tools/log_scan.sh` → `RESULT: 0`；`py Tools/preflight.py` → `PREFLIGHT: ready`。
- 核实：`LOST 138`（MX_LIGHT 17、MX_OBJ 121，307→169）是回退修复前第一次重建（`09:45:00 UTC`）的中间态；`09:50:14 UTC` 第二次重建已 `nothing lost` + `NEW 138`（169→307）；`Saved/level_manifest_before.json` 169 / `after.json` 307 是这两次快照，18:13 复验后两份均 307 / 182036 B。
- 更正：`Docs/AUTHORITATIVE-TABLES.md`（LXJ-659 覆盖/盲区两行）、`Docs/reports/LXJ-659-*.md`（§2 更正段、§4 回退行）、LXJ-659 卡结果偏差行；本卡与 `Docs/reports/LXJ-660-rebuild-lost-correction.md`；并记 `py Tools/retro.py` L178（按日志 UTC 时间戳判每次重建，不凭 before/after 文件名）。
- 偏差与风险：`Content/Maps/LingXuJie.umap` 已 `git checkout --` 保持 HEAD 307 actor 版（sha256 `ada4652…`）；未改 `Source/Tools/Assets/Content/Config`；未重烤 Shipping、未跑 PIE 截图。证据：`Docs/NEXT-SESSION.md` 第 702 节 / `Docs/reports/LXJ-660-rebuild-lost-correction.md`
