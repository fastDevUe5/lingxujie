# LXJ-660 报告：核实并更正「整关卡重建 LOST=138」结论

## 1. 结论

LXJ-659 的报告、`Docs/AUTHORITATIVE-TABLES.md` 与任务卡结果曾写「回退修复后整关卡重建仍 `MANIFEST LOST=138`（MX_LIGHT 17、MX_OBJ 121，307→169 actor），查清前不要重建关卡」。经对照 `Saved/Logs/LingXuJie.log` 的每次 `MANIFEST:` 行与 `Saved/level_manifest_before/after.json` 时间戳，该说法把两次重建混为一次：

- `LOST=138` 是**回退修复前**第一次重建（09:45:00 UTC / 17:45 本地）的结果（307→169）；
- 回退修复后第二次重建（09:50:14 UTC / 17:50 本地）已恢复 307 actor（`nothing lost` + `NEW 138`，169→307）；
- LXJ-660 在 10:13:48 UTC / 18:13 本地重跑 `rebuild_in_editor.py` 复验：`before 307 actors, after 307 actors`、`nothing lost`、`nothing added`、`nothing changed`、`REBUILD OK`。

**整关卡重建当前可用（LOST=0）**，此前文档里的「不要重建关卡」限制作废。

## 2. 实测证据

| 时间（UTC / 本地） | 触发 | 日志结果（`Saved/Logs/LingXuJie.log`） |
| --- | --- | --- |
| 09:45:00 / 17:45 | 第一次重建（回退修复前） | `Done. 169 actors`；`MANIFEST: before 307 actors, after 169 actors`；`LOST 138 actor(s): MX_LIGHT x17, MX_OBJ x121`；`MOVED 2 actor(s): MX_SMOKE_00 dz=-3746, MX_SMOKE_01 dz=-3746`；`nothing changed`；`wrote level_manifest_lost.json (138 actor(s) did not come back)` |
| 09:50:14 / 17:50 | 第二次重建（回退修复后） | `Done. 307 actors`；`MANIFEST: before 169 actors, after 307 actors`；`nothing lost`；`NEW 138 actor(s): MX_LIGHT x17, MX_OBJ x121`；`MOVED 2 actor(s): MX_SMOKE_00 dz=+3746, MX_SMOKE_01 dz=+3746`；`nothing changed` |
| 10:13:48 / 18:13 | LXJ-660 复验（`bash Tools/uepy.sh Tools/rebuild_in_editor.py`） | `REBUILD OK`（`smoke 0: ground 3746 -> card base 3645 (top 4416)`、`smoke 1: ...`）；`Done. 307 actors`；`MANIFEST: before 307 actors, after 307 actors`；`nothing lost`；`nothing added`；`nothing changed` |

文件时间戳互证：

- 17:45 那次重建的快照被 17:50 那次覆盖：`Saved/level_manifest_before.json` = 169 actor / 72802 B（17:49:48）、`Saved/level_manifest_after.json` = 307 actor / 182036 B（17:50:14）。
- 18:13 复验后两份都是 307 actor / 182036 B（`before 307 actors, after 307 actors`）。
- 复验后 `git checkout -- Content/Maps/LingXuJie.umap` 保持 HEAD 的 307 actor 版本：498799 B、sha256 `ada46523189440a9463f5b33944f795308d5d2d22083992e91e9cd11c215e8c0`，`git status` 干净。
- `bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`；`py Tools/preflight.py` → `PREFLIGHT: ready`。

## 3. 已更正的文档

- `Docs/AUTHORITATIVE-TABLES.md` 尾部「覆盖（LXJ-659 增量）」「盲区（LXJ-659/LXJ-660 增量）」两行。
- `Docs/reports/LXJ-659-monster-authoritative-stats.md`：§2「遗留风险」改为「更正（LXJ-660…）」；PIE 段的 umap 说明改为 17:50 重建产出的 307-actor 文件；§4 回退偏差行改为已恢复。
- `Docs/tasks/LXJ-659-monster-authoritative-stats.md` 结果「偏差与风险」行改为：LOST=138 是回退修复前第一次重建的中间态，修复后重建已恢复 307 actor（LXJ-660 复验）。

## 4. 盲区与后续

- `level_manifest` 只比对清单字段（label/class/位置/旋转/材质/灯参数等），不含每个 actor 的全部属性；本轮未跑 PIE 截图（无视觉改动）、未重烤 Shipping。
- 今后重建仍必须看 `MANIFEST` 的 `LOST / MOVED / CHANGED` 行（本轮复验三者都是 nothing）。
- 教训：`Saved/level_manifest_before/after.json` 会被下一次重建覆盖，判断某次重建的结果要以日志里该次 `MANIFEST:` / `Done. N actors` 行的 UTC 时间戳为准（已记 `py Tools/retro.py`）。
- 后续候选不变：`gameplay_integration`（先立证据再接防御/经验/速度/技能）、`data_tables`（35 张 `15042016` blocked 保持不猜）。
