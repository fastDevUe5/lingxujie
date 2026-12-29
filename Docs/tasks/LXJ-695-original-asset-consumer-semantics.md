# 任务卡：LXJ-695（original-asset-consumer-semantics）

> owner：lead；执行级别：L2 核心。
> 状态：`done`（与 `current.json.status` 一致）。
> scope：`original_asset_consumer_semantics_pack`；基线提交：`083bd92f`。
> 本卡只交付**静态**证据、可复现校验与导入约束；不导入/删除资产、不跑原客户端、不改 UE 源码/Content。

## 唯一目标

按 owner 2026-12-30 路由命令，连续完成 C 类 4 条静态数据推断（C01–C04）与 A 类 12 条 P0 静态反汇编（A01–A12），逐条给出 `verified` / `hypothesis_only` / `blocked`；把能直接约束 UE 导入管线的结论写入报告、证据 JSON、任务卡与交接；B 类十项只标 `needs_owner`，不因未批而停掉 C/A。

## 先读

- `Docs/workflow/current.json`
- `Docs/reports/LXJ-694-original-client-replica-route.md`（路线、8 维差距、26 项 A/B/C 原表）
- `Docs/reports/LXJ-695-original-asset-consumer-semantics.md`（本卡报告）
- `Docs/recon/` 下 `c-c01..04.json` 与 `a01..a12.json`（主证据）
- 研究区 `C:\Users\tk\Desktop\moxiang-study\AGENTS.md`；仅只读参照，不修改研究区

## 允许修改

- 新增/更新 `Docs/recon/c-c01.json`..`c-c04.json`
- 新增/更新 `Docs/recon/a01.json`..`a12.json` 与 6 份 `Docs/recon/a-*.md`
- 新增 `Docs/reports/LXJ-695-original-asset-consumer-semantics.md`
- 新增 `Docs/tasks/LXJ-695-original-asset-consumer-semantics.md`
- 更新 `Docs/reports/LXJ-694-original-client-replica-route.md` 的状态指针
- 新增 `Tools/recon_c_pack.py`、`Tools/audit_recon_evidence.py`
- 交接规范文件：`Saved/scratch/handoff.json`、`Saved/scratch/section.md`
- 经 `Tools/handoff.py` 更新 `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`

## 禁止

- 不联网、不运行官方服、不运行原客户端、不绕反作弊；不启动可见 GUI 编辑器/IDA。
- 不修改研究区文件或固定清单；不修改 `Source/`、`Content/`、`Config/`、现有 UE 资产/关卡/材质。
- 不反汇编或解包受 Themida/WinLicense 保护的主程序；不声称主程序/服务端逻辑已验证。
- 不把 `hypothesis_only`/`blocked` 写成 `verified`；不把候选 DDS 或未解字段写成已解析/已绑定。
- 不执行 B 类运行时观察；不继续堆方块占位几何。

## 执行步骤

1. 跑 C01：选中根（3.map、17.map、boss01.chx、m_donew.chx）递归身份闭包、哈希、缺失引用；C02：CHX/模型/动作、地图对象变换、UI/宠物边界；C03：110 张 BIN 表形状；C04：模型 raw bbox 与相机候选。
2. 对未加壳 `SS3D*ForMuk.dll` 族做 A01–A12 静态反汇编（无窗口 Ghidra headless / Python），每条给 DLL、VA/RVA、证据片段与盲区；A02/A03 保持 BLK-002 零权重与 0 样本 plane 分支的真实边界。
3. 将 A/C 结果、纠正的旧假设（ANM 0xFFFFFFFF 非哨兵、Renderer/FileStorage 两阶段贴图查找等）与 UE 导入约束写进 LXJ-695 报告并同步 LXJ-694 指针。
4. 跑验收与门禁，提交全部工作文件；再用 `py Tools/handoff.py --spec Saved/scratch/handoff.json` 写指针提交并复核；B 类十项标 `needs_owner`。

## 验收命令与期望

```bash
py Tools/audit_recon_evidence.py
# RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)
```

```bash
bash Tools/audit_tooling.sh
# RESULT: clean
bash Tools/log_scan.sh
# RESULT: 0 problem(s)
py Tools/preflight.py
# PREFLIGHT: ready
```

```bash
git status --short
# 交接后应为空（工作提交与指针提交均完成）
```

## 覆盖范围与盲区

- 覆盖：C01–C04（结构/身份/计数/候选）、A01–A12（材质槽与贴图状态、零权重蒙皮、plane 分支、ANM 采样/时间上界、FileStorage/同名/缺失、HFL tile 桶、CHX 合并、UI 数据与渲染入口、音频循环/空间）；每个 A 任务给出状态与证据；C 未闭合项如实标 partial/blocked。
- 盲区：所有 A 证据只覆盖未加壳 SS3D 模块级静态代码，不是运行时验证；A09（HFL→Renderer 地面混合/UV/材质）与 A11（UI 布局/事件/九宫格）只有子项 resolved，顶层 `hypothesis_only`；A06 跨 PAK 顺序、A08 的 HFL/MTL/STM 调用点、A12 事件 ID 映射仍 blocked/hypothesis；C01 的 3/17 地图闭包不完整，C03 字段未命名，C04 不是世界 AABB；B 类未执行。
- 证据级别：`verified`=静态代码/DLL 证据（非运行时）；`hypothesis_only`=仅有候选字段/结构或间接证据；`blocked`=需运行时/主程序/未定位调用点；`partial`=结构数据完成但闭环不完整。版权仍按 D32/D33 披露，不承诺零法律风险。

## 止损

同一语义两轮无新静态证据即标 `hypothesis_only`/`blocked` 并停止反复试；不通过改源数据/放宽校验/自产替换“修好”。需要运行原客户端、主程序脱壳或反作弊路径时停止并申请。

## 交接

- 完成后写报告与任务卡，经 `py Tools/handoff.py --spec Saved/scratch/handoff.json` 写 `Docs/NEXT-SESSION.md` 与 `Docs/workflow/current.json` 指针提交；`status=done`，`next_task=null`，后续候选见 `next_candidates`。
- 收尾复核：`py Tools/audit_recon_evidence.py` → `RESULT: OK`；`py Tools/preflight.py` → `PREFLIGHT: ready`；`git status` 干净；B 类 10 条保留 `needs_owner`。

## 结果（≤5 行）

- 工作提交见 `Docs/NEXT-SESSION.md` 下一节；验收：`audit_recon_evidence` 16 文件 OK，A 10 verified / 2 hypothesis_only，C 4 partial，A01–A12 与 C01–C04 全落盘。
- 重要纠正：ANM 0xFFFFFFFF 不是哨兵；贴图 Renderer 同 stem DDS→FileStorage 精确 basename 两阶段；零权重不归一化而静默塌缩到原点。
- 盲区与风险：3/17 整图闭包未完成、HFL/MTL/STM/UI 事件/音频事件映射仍缺证，B 类未运行；不得将 staging 当发行资产。
- 完整证据：`Docs/reports/LXJ-695-original-asset-consumer-semantics.md` 及 `Docs/recon/*.json`；下一候选 LXJ-696 clean 样张导入。
