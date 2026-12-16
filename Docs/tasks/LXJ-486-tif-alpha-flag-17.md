# 任务卡：LXJ-486（17 号图 STM masked 判据改为固定客户端 TIF flag）

> owner：`owner 2026-12-16 “ok, 按你建议继续”`（接 LXJ-485 的 46/103/104 发现）。
> 状态：`done`（2026-12-16；只做 TIF masked 分类修正，不改 alpha blend/贴图/UV）
> scope：`map_rebuild`；基线：`9fe0448`（LXJ-485 工作）/ `07abb69`（交接指针）。
> 证据：`Docs/MAP-TEXTURE-V-TRUTH-17.md` §7B：固定 CN2025 对所有 TIF diffuse 材质加 `0x10000000`，
> 当前 plan 的 13 个 resolved TIF 槽只有 10 个 masked，46/103/104 仍是 base。

## 唯一目标

把 STM 材质 masked 判据从 alpha 直方图近似改成**固定客户端 TIF flag**：所有 resolved 的 `.tif/.TIF`
STM 槽使用 `M_Map17_Masked`（13 个 resolved TIF，含 46/103/104），`.tga` 槽保持 base；更新这三个
材质实例的父级、读回验证并给出改前/改后截图。**不实现 alpha blend。**

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 526 节、`Docs/tasks/LXJ-485-render-leftovers-17.md`
- `Docs/MAP-TEXTURE-V-TRUTH-17.md` §7B、`Docs/SKILL-MAP-RECON.md` 的 TIF alpha 段
- `Tools/replica_map_materials.py`（`build_plan`/`ensure_mic`/`mode_build`/`mode_verify_ue`）

## 允许修改

- `Tools/replica_map_materials.py`（masked 判据、rule 文本、注释；不改贴图解析/UV/地面/摆件规则）
- 本地 plan/台账：`Saved/ReplicaMapMaterials/17/`（plan/build/verify，不入 git）
- UE 资产：仅 `/Game/Replica/Map/17_Materials/Instances/MI_54_nanju_water00`、`MI_17_floor_02`、
  `MI_17_floor_01` 的 Parent（Base→Masked）；不重建 105 个资产，不改材质 master 图/贴图。
- 截图：`Saved/Screenshots/` 下本次 before/after（不入库）
- 文档：`Docs/MAP-TEXTURE-V-TRUTH-17.md`、`Docs/MAP-MATERIALS-17.md`、`Docs/SKILL-MAP-RECON.md`、
  `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`、本卡、`lessons.json`/`WORKFLOW-CORE`（如需）

## 禁止

- 不改 alpha blend / 不把 master 改 Translucent；不改贴图、UV、TGA 槽、地面材质、摆件/植被材质。
- 不改关卡 actor、灯光、碰撞、相机默认；不关/重启编辑器（本卡只改 3 个资产，走运行中编辑器）。
- 不跑 `Tools/RunGame.ps1`；不运行固定客户端/安装/联网；不把未验证写成已验证。
- 不在 GUI 编辑器里全量保存 105 个材质；只允许这 3 个 MIC 的保存和现有 pipeline 的只读校验。

## 执行步骤

1. 改 `build_plan()`：`masked = 物料的 `.tif/.TIF` 源名`（chosen 解析成功时）；同步 `rule.masked`；
   删除/停用 alpha 直方图决定 masked 的逻辑但保留 alpha 统计，更新 docstring。
2. `py Tools\replica_map_materials.py --verify-inputs` + `--plan`：期望 `MASKED: 13`，`PLAN: PASS`，
   `INPUTS: PASS`；`--verify` 期望 `RERUN_CHANGED: 0 / MATERIAL_PLAN_VERIFY: PASS`。
3. 先用 MCP 截 46/103/104 相关位置的 before（默认视角+目标视角，记录相机）；跑
   `command.json` = `{"mode":"build"}`（编辑器内）→ 期望 `MATERIAL_BIND_BUILD: PASS`、
   `MATERIALS_CREATED: 0`、`MESHES_OK: 105/105`；再 `{"mode":"verify"}` → 期望 `SLOTS_OK: 105/105 /
   MIC_PARENT_MISMATCH: 0 / MIC_TEX_MISMATCH: 0 / MATERIAL_BIND: PASS`，且 3 个 MIC parent 是 Masked。
4. 同机位截 after；最后跑 `Tools/reset_view.py` 还原默认视角，`Tools/Status.ps1` 看 windows none。
5. 写报告 §8、更新 SKILL/MAP-MATERIALS、跑门禁、写 NEXT-SESSION 第 527 节并 handoff。

## 验收命令与期望

```powershell
py Tools\preflight.py
# PREFLIGHT: ready
py Tools\replica_map_materials.py --verify-inputs
# MATERIALS: 105 / RESOLVED: 104 / MISSING: 1 (slot 96 test4.TIF) / INPUTS: PASS
py Tools\replica_map_materials.py --plan
# STM_SLOTS: 105 / ... / MASKED: 13 / ... / PLAN: PASS
py Tools\replica_map_materials.py --verify
# RERUN_CHANGED: 0 / MATERIAL_PLAN_VERIFY: PASS
# （在运行中的编辑器，command.json mode=build 后）
# MATERIALS_CREATED: 0 / MESHES_OK: 105/105 / TERRAIN_OK: 1 / MATERIAL_BIND_BUILD: PASS
# （mode=verify）
# MESHES: 105 / SLOTS_OK: 105/105 / MIC_PARENT_MISMATCH: 0 / MIC_TEX_MISMATCH: 0 / MATERIAL_BIND: PASS
py Tools\audit_data.py
# skill doc : matches FIXED_PAYLOAD_17
py Tools\harvest_skill.py --check
# class register is up to date
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh
# RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh
# RESULT: clean
```

## 覆盖范围与盲区

- 覆盖：数据侧 masked 判据/plan、3 个 MIC parent、105 槽/MIC 读回、105 mesh slot、before/after 截图、
  默认视角还原。只按固定客户端 alpha test 语义分类；不改 blend。
- 盲区：没有 CN2025 参考帧，无法像素级确认 46/103/104 改后观感；alpha blend（201–254）仍未复刻；
  不改测试载荷 test4。若 3 个 MIC 的读回/plan/verify 任一失败，立即回退这 3 个 parent 到 Base。

## 止损

同一路径两次无新证据就停：读回失败先看日志/资源状态，不连续改参数；不回退以外的绕路。
回退：把 3 个 MIC parent 设回 `/Game/Replica/Map/17_Materials/M_Map17_Base` 并保存，恢复 plan（或
用 git checkout 重跑旧规则），重跑 verify。

## 交接

- 完成后：正文写入 `Docs/NEXT-SESSION.md` 新节（先写文件），再
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 NEXT-SESSION + `current.json` 并做指针提交）。
- 收尾还要：`bash Tools/log_scan.sh`（`RESULT: 0`）、`py Tools/preflight.py`（`PREFLIGHT: ready`）、
  `bash Tools/audit_tooling.sh`（`RESULT: clean`）。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：工作提交见 NEXT-SESSION 第 527 节 / handoff `work_commit`；验收：`--verify-inputs` INPUTS PASS、`--plan` MASKED: 13 / PLAN PASS、`--verify` RERUN_CHANGED: 0；运行中编辑器 `mode=build` 只 FIX_MIC 3 个（MATERIALS_CREATED: 0 / MESHES_OK: 105/105 / MATERIAL_BIND_BUILD: PASS）、`mode=verify` SLOTS_OK: 105/105 / MIC_PARENT_MISMATCH: 0 / MIC_TEX_MISMATCH: 0 / MATERIAL_BIND: PASS；plan SHA `35a57c83…55d9af`。
- 偏差与风险：只改 MI_54_nanju_water00/MI_17_floor_02/MI_17_floor_01 的 parent；alpha blend 未复刻、无 CN2025 参考帧、test4 无载荷；46 水面盖片被地形/植被遮住，视觉差异不明显（靠读回确认）。
- 完整证据：`Docs/MAP-TEXTURE-V-TRUTH-17.md` §8 / NEXT-SESSION 第 527 节；截图 `Saved/Screenshots/LXJ486/before_final/` 与 `after_final/`。
