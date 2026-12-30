# LXJ-707（P0-11）P0 阶段集成验收报告

> 日期：2026-12-30；范围：P0 消费端语义补全；执行级别：L2 核心
> 结论：**P0 阶段门通过（带显式 holdout/限制）**。P1 入口清单已备好但 `status=ready_not_started`，本报告不表示 P1 已开始，也不表示原版复刻、UMG、场景、运行时保真或任何 B 项已完成。

## 1. 范围与输入

本卡只做静态集成验收与只读门禁：

- 计划/26 项台账：`Docs/plans/original-client-replica-plan.md`、`Docs/plans/original-client-replica-gaps.json`。
- P0-01..P0-10 任务卡与报告：LXJ-697..706（见 §2），以及 8 个 consumer contract JSON/schema、`Docs/recon/a11.json`、`Docs/recon/b-needs-owner.json`。
- 产物：`Docs/recon/p0-stage-acceptance.json`、`Docs/recon/p1-entry-list.json`、`Tools/audit_p0_stage.py`、本报告。
- 工作提交：`e07fdc81`（P0-10 LXJ-706 工作提交）；P0-11 工作提交由本卡收口提交，卡提交在阶段台账中以 `pending_handoff` 标出，不编造自身哈希。

**硬边界**：未联网、未运行原客户端/官方服、未绕过反作弊、未逆向受保护主程序、未采集运行时样本；未改 16 项 A/C 证据、既有契约/schema/结论；未导入正式资产、未改 UE Content/C++/Python、未删除或迁移方块工程验证资产；B 全部保持 `needs_owner`。P0 阶段通过不等于原版行为保真或资产已导入。

## 2. 11 张卡证据矩阵

| 卡 | P0 项 | 报告（均已存在） | 工作提交 |
| --- | --- | --- | --- |
| LXJ-697 | P0-01 | `Docs/reports/LXJ-697-p0-semantics-ledger.md` | `37317a49` |
| LXJ-698 | P0-02 | `Docs/reports/LXJ-698-p0-source-contracts.md` | `a4797a59` |
| LXJ-699 | P0-03 | `Docs/reports/LXJ-699-p0-material-texture-contracts.md` | `8de9e837` |
| LXJ-700 | P0-04 | `Docs/reports/LXJ-700-p0-geometry-skinning-contracts.md` | `fe0e44cc` |
| LXJ-701 | P0-05 | `Docs/reports/LXJ-701-p0-animation-time-contracts.md` | `013e0b49` |
| LXJ-702 | P0-06 | `Docs/reports/LXJ-702-p0-file-lookup-chx.md` | `3a0d22b1` |
| LXJ-703 | P0-07 | `Docs/reports/LXJ-703-p0-bin-staging-audio.md` | `2b49de7b` |
| LXJ-704 | P0-08 | `Docs/reports/LXJ-704-p0-hfl-material-consumer.md` | `0d1486eb` |
| LXJ-705 | P0-09 | `Docs/reports/LXJ-705-p0-ui-tree-boundaries.md` | `321310e2` |
| LXJ-706 | P0-10 | `Docs/reports/LXJ-706-p0-b-needs-owner.md` | `e07fdc81` |
| LXJ-707 | P0-11 | 本报告 | 收口工作提交（台账 `pending_handoff`） |

11 张卡均为 `done`，卡文件与报告文件存在；各卡均已提交工作与独立审计证据。P0-08/P0-09 未把残余升格，均以显式 holdout 交接到本报告与 P1 入口限制。

## 3. 26 项逐项结论（静态状态 / P0 处理 / 落点 / 显式 holdout）

计数：C/A 16 项；B 10 项；`contract_closed=0`、`contract_closed_with_holdout=12`、`blocked_with_explicit_holdout=4`、`needs_owner=10`。**没有任何 A/C 项被写成无 holdout 的全闭合。**

| ID | 静态状态 | P0 处理（摘要） | 落点 | 处置 / 关键显式 holdout |
| --- | --- | --- | --- | --- |
| C01 | partial | 来源身份/哈希/引用闭包与 fail-closed manifest 契约 | P1（P2 provenance） | `contract_closed_with_holdout`；缺失/未解引用计数排除；跨 PAK 胜出未证、首切片只用无冲突闭包 |
| C02 | partial | 部件/动作名、地图变换、UI 控件/文本/锚点仅 staging；UI/pet 盲区登记 | P1/P2/P3 | `contract_closed_with_holdout`；H-C02-UI-WIDGET / H-C02-PET / H-C02-MAP-UI；不生成正式 DataAsset |
| C03 | partial | BIN 形状/行/列 staging；当前无一列命名 | P1/P3/P4 | `contract_closed_with_holdout`；110 表列语义未准入；禁止直接生成 `UDataTable` 玩法字段 |
| C04 | partial | raw mesh-local bbox 与候选相机只作诊断 | P2 | `blocked_with_explicit_holdout`；C04-H1 相机/FOV/投影/偏移、H2 身高/比例单位/AABB、H3 选中模型相机绑定 blocked |
| A01 | verified | MOD 10 槽/材质状态绑定契约 | P1/P2 | `contract_closed_with_holdout`；A01-H1 slot1/9/8 描述符-阶段角色、H2 D3D8 成员名、H3 SetMaterial/override 未闭合 |
| A02 | verified | BLK-002 两零点权重不归一化/不 clamp/不跳过；导入报告真实影响 | P1/P2 | `contract_closed_with_holdout`；A02-H1..H4 UE 导入/影响报告/边界行为待读回 |
| A03 | verified | plane 分支语料 0 样本；保持排除，不伪造样本 | P1（排除当前切片） | `contract_closed_with_holdout`；A03-H1..H4 未观察；不进入切片 |
| A04 | verified | ANM 三类 key 数组、插值、无符号端点钳制契约 | P1/P2 | `contract_closed_with_holdout`；A04-H1 FPS/ticks→frame producer、H2 first reader、H3 ticks/speed、H4 虚调用目标、H5 key_step 语义、H6 重复键动态结果未证 |
| A05 | verified | `first=0xFFFFFFFF` 为惰性字段；按真实 key/header last 上界，无哨兵/循环分支 | P1/P2 | `contract_closed_with_holdout`；A05-H1..H5 非定位函数 first reader、时间来源/虚调用、重复键、全线程 0xFFFFFFFF 扫描、外部循环调度未证 |
| A06 | verified | 归一化 basename 精确查找、缺失引用行为与两阶段查找契约 | P1/P2 | `contract_closed_with_holdout`；A06-H1 跨 PAK 实际胜出/注册顺序、H2 FileStorage 模式/磁盘回退、H3 PAK loader 顺序、H4 null.anm 哨兵语义未证 |
| A07 | verified | TGA/TIF/DDS alpha/颜色键/遮罩/sRGB/UV/过滤/寻址状态契约 | P1/P2 | `contract_closed_with_holdout`；A07-H1..H9 上传终局、DDS mip/cube、未分析格式/运行时采样行为未证 |
| A08 | verified | Renderer 同 stem→FileStorage 精确两阶段查找/名字链契约；P0-08 追 HFL/MTL/STM 残点 | P1/P2 | `contract_closed_with_holdout`；A08-H1..H4 解析器边界未证；H08-MTL-STM/H08-DRAW 调用点显式 holdout |
| A09 | hypothesis_only | P0-08 追 HFL tile 纵向计数与 HFL→Renderer/MOD 材质链 | P1/P2 | `blocked_with_explicit_holdout`；H09-UV/H09-BLEND/H09-ORIENT/H08-MTL-STM/H08-DRAW；HFL 正式地形禁入 P1 必过项，不用自产材质顶替 |
| A10 | verified | CHX 多模型/材质/动作槽合并与 last-write-wins 选槽契约 | P1/P2 | `contract_closed_with_holdout`；A10-H1 loader/model/slot vtable、H2 每帧合并结果、H3 count token/异常、H4 运行时槽/首切片执行未证 |
| A11 | hypothesis_only | P0-09 闭合 UI 解码/语法/字体设备静态子项 | P1/P2/P3 | `blocked_with_explicit_holdout`；H-UI-RECT/ANCHOR/NINESLICE/TEXT-MAP/FONT-MAP/PIXFMT/LAYER/CLIP/EVENTS 与 H-C02-*；UI 正式资产禁入，不宣称 UMG 完成 |
| A12 | verified | 音频 loop/distance/volume/channel 静态契约 | P1/P3 | `blocked_with_explicit_holdout`；C03 表列/ID 未命名、SoundList→事件 ID→播放调用映射 blocked、运行时循环/距离/音量/声道时序未观察；事件映射不接玩法 |
| B01 | needs_owner | 仅登记最小 owner 观察申请；不运行 | P0（仅登记） | `needs_owner`；`owner_decision=pending`；P3 未批不得宣称原版键位/镜头 |
| B02 | needs_owner | 仅登记攻击前摇/命中/后摇/连段/取消申请 | P0（仅登记） | `needs_owner`；P3 非 B 门不含战斗节奏；未批不写原版时序 |
| B03 | needs_owner | 仅登记 AI/巡逻/仇恨/死亡/刷新申请 | P0（仅登记） | `needs_owner`；不以木桩反击冒充 AI；未批不进入玩法 |
| B04 | needs_owner | 仅登记战斗数值/技能/读条/冷却/判定申请 | P0（仅登记） | `needs_owner`；P1 仅 C03 staging；未批不写原版数值/判定 |
| B05 | needs_owner | 仅登记掉落/经验/升级/强化/经济申请 | P0（仅登记） | `needs_owner`；P4 不生成原版概率/公式；deferred |
| B06 | needs_owner | 仅登记角色创建真实顺序/绑定/默认值申请 | P0（仅登记） | `needs_owner`；P2 仅 C 类静态可证 UI；P3 真实绑定 deferred |
| B07 | needs_owner | 仅登记服务器→登录→创建/选角→世界及取消/注销/删除/返回申请 | P0（仅登记） | `needs_owner`；P3 仅本地离线状态机；真实联网转移 deferred |
| B08 | needs_owner | 仅登记宠物/泰坦召唤/跟随/战斗/合成/等级/技能申请 | P0（仅登记） | `needs_owner`；P1 仅资源目录；P3/P4 行为 deferred，不阻塞其他阶段 |
| B09 | needs_owner | 仅登记 NPC 对话/商店/任务/脚本申请 | P0（仅登记） | `needs_owner`；P3 仅文本/脚本目录；需服务端部分 blocked，不编造奖励 |
| B10 | needs_owner | 仅登记本地设置/账号记忆/退出保存时机及服务端持久化申请 | P0（仅登记） | `needs_owner`；P4 仅明标离线适配的本地存档；原版协议/时机 deferred |

**未闭合项交接结论**：A09、A11、C04、A12 均为 `blocked_with_explicit_holdout`，C02/C03/A03 staging，B01–B10 `needs_owner`；P1 入口据此禁止把 A09 正式 HFL、A11 正式 UI、C04 运行时相机/比例、C02/C03 正式字段、A12 事件映射或任何 B 行为写进正式资产/玩法/验收声明。P0 阶段通过仅表示这些残余已被明确登记、不阻塞其他非 B 工作，不表示残余已闭合。

## 4. 8 维阶段映射与 P0 证据

| 维度 | 主阶段 | 协同阶段 | P0 主要证据 | P1 入口任务 | owner 依赖 |
| --- | --- | --- | --- | --- | --- |
| D1 资产加载 | P1 | P0/P2/P3/P4 | C01/C02/A01/A07/A08/A09 | P1-01..P1-06 | 无（A09 为 holdout） |
| D2 角色 | P2 | P0/P1/P3/P4 | A02/A03/A10/C02/B06 | P1-03/P1-04/P1-06 | B06 |
| D3 场景 | P2 | P0/P1/P3 | C04/A09/C01 | P1-05（仅 holdout 门） | 无（A09/C04 已 blocked） |
| D4 动画 | P2 | P0/P1/P3/P4 | A04/A05/A06/A10 | P1-02/P1-03/P1-04 | B02（仅语义未定，不阻塞导入契约） |
| D5 UI | P2 | P0/P1/P3/P4 | A11/C02 | P1-05（仅 staging 门） | 无 |
| D6 操作 | P3 | P0/P2/P4 | B01 | 无 P1 必过项 | B01 |
| D7 玩法 | P3 | P0/P1/P2/P4 | C03/A12/B02–B05/B08/B09 | P1-05（C03 staging 门） | B02/B03/B04/B05/B08/B09 |
| D8 存档 | P4 | P0/P1/P2/P3 | B10/C02 | 无 P1 必过项 | B10 |

## 5. B 类 10 项

`Docs/recon/b-needs-owner.json` 与 `Docs/recon/b-runtime-observations.md` 记录 B01–B10：全部 `status=needs_owner`、`owner_decision=pending`、`runtime_observation_recorded=false`、`runtime_admitted=false`、`runtime_permitted=false`；`observed_runtime_evidence=[]`。本阶段未运行原客户端、未联网、未观察、未申请绕过反作弊；不声称任何 B 获批或已观察。B 不进入 P0–P4 非 B 子集门禁，不阻塞 P1–P4 的非 B 工作。最小观察申请、非阻塞范围与批准后扩展卡规则见该 JSON 与 LXJ-706 报告。

## 6. P1 入口清单（`Docs/recon/p1-entry-list.json`）

- 状态：`P1 / ready_not_started`，入口门 `P0_STAGE: PASS`；**本文件不启动 P1**，P1 需在 P0 交付后另建阶段 goal。
- 输入：`required_inputs` 共 50 个已存在文件（计划/26 项台账、P0 阶段台账、8 个契约及 schema、B 台账与观察表、LXJ-694..707 共 14 份报告、LXJ-696 转换/导入/验证工具、`export_mod_anim_gltf.py`、8 个契约审计、B/计划/证据/P0 阶段审计）。
- 首批任务（仅列清单，未执行）：P1-01 固定源 manifest/身份哈希；P1-02 两次转换中间件 SHA-256 可重复；P1-03 官方 UE headless 导入与 provenance（隔离 `/Game/OriginalClient/<domain>/<sample>/`，先 ≤12 pilot）；P1-04 只读读回/映射验证；P1-05 holdout/staging/owner fail-closed 门；P1-06 LXJ-696 boss01 回归与批量协议。
- 允许正式语义候选（仍须逐项保留其 holdout）：C01、A01、A02、A04、A05、A06、A07、A08、A10；staging：C02、C03、A03、A12；holdout 不正式：A09、A11、C04、B01–B10；owner_required：B01–B10。
- 约束：原始 `.mod/.anm/.tga/.chx/.bin` 是唯一资产真源；不自产替换资产；不删/迁移方块验证资产；不联网/不运行原客户端/不绕反作弊；holdout 未闭合前 fail-closed/staging；B 保持 pending 且非阻塞。

## 7. 验收命令与实跑输出

在全部文件落盘后实跑以下只读门禁（**报告先落盘，再跑本清单；若后续追加文件，重新跑同一清单**）：

```bash
py Tools/audit_p0_stage.py --all
# 期望：
# P0_STAGE: SELF-TEST 14 false gates rejected
# P0_STAGE: PASS cards=11 items=26 static=16 needs_owner=10 gate=pass p1_ready=true
py Tools/audit_b_needs_owner.py --all
# 期望：
# B_NEEDS_OWNER: SELF-TEST 12 false claims rejected
# B_NEEDS_OWNER: PASS (B01-B10 needs_owner; no runtime observation; non_blocking)
py Tools/audit_original_client_plan.py
# 期望：ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/audit_recon_evidence.py
# 期望：RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)
py Tools/preflight.py
# 期望：PREFLIGHT: ready (log 0, workflow 0, retro 0, handoff 0, kb status 0)
```

实跑结果（工作树状态，2026-12-30）：

- `audit_p0_stage.py --all`：`P0_STAGE: SELF-TEST 14 false gates rejected`；`P0_STAGE: PASS cards=11 items=26 static=16 needs_owner=10 gate=pass p1_ready=true`。
- `audit_b_needs_owner.py --all`：`B_NEEDS_OWNER: SELF-TEST 12 false claims rejected`；`B_NEEDS_OWNER: PASS (B01-B10 needs_owner; no runtime observation; non_blocking)`。
- `audit_original_client_plan.py`：`ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11`。
- `audit_recon_evidence.py`：`RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)`（输出逐项：a01/a02/a03/a04/a05/a06/a07/a08/a10/a12 verified；a09/a11 hypothesis_only；c-c01..c-c04 partial）。
- `preflight.py`：`PREFLIGHT: ready`（log problems 0、workflow problems 0、retro problems 0、handoff problems 0、kb status problems 0）。

## 8. 门禁覆盖与盲区（证据等级）

- **覆盖**：11 张卡/报告存在与 done；26 项闭集与 8 维映射；C/A 静态状态与 plan 台账一致；holdout 非空且关键项未升级；B 台账与 stage 台账零运行时/待 owner；P1 入口 50 个文件存在、6 个首任务、禁入集合；14 个假通过负例；既有计划/B/recon 审计。
- **盲区**：不重跑反汇编/不重新证明 16 项静态结论；不运行原客户端/不验证任何 B 行为；不导入/读取 UE 资产；不验证 P1 转换/导入/读回；不证明 UMG、场景、动画播放、玩法或存档；`documented` + 可复现静态门禁，不是运行时 `measured`。
- **未验证项显式保留**：A09 HFL 地面 UV/混合/方向/MTL-STM/draw；A11 UI 层级/锚点/font/9-slice/事件；C04 运行时相机/身高/比例/AABB；A12 事件映射；C02/C03 staging 字段；B01–B10 owner 决策。文件名/哈希与所有卡提交以仓库当前真源为准。

## 9. 结论、停止条件与下一阶段入口

1. **P0 阶段门通过（带显式 holdout/限制）**：11 张卡 done、26 项全部有状态/处理/落点/holdout 结论、B 10 项 needs_owner 非阻塞、P1 入口清单完整且 `ready_not_started`。本次通过不宣称任何未证项闭合。
2. **停止执行**：按计划 §10，本阶段 goal 在本报告通过后结束；未启动 P1/P2，等待 owner 交付；下一阶段 P1 须另建阶段 goal（上限 150 轮，模板见计划 §10），从 `Docs/recon/p1-entry-list.json` 的 P1-01 开始。
3. **真正的阻塞（不属于 P0 门阻断）**：A09/A11/C04/A12 的运行时语义、B 类观察均需 owner 批准/新证据/另行卡片；当前仅 holdout/staging/deferred，不伪造通过。
4. **不改动声明**：无联网/无原客户端运行/无反作弊绕过/无自产替换/无方块资产删除迁移/无正式资产导入。
