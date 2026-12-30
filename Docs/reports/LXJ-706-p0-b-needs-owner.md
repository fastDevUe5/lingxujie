# LXJ-706（P0-10）B01–B10 needs_owner 申请/观察表报告

日期：2026-12-30
状态：`done`（台账建立并验收；**没有 B 项获批，没有任何运行时观察，不是 P0 阶段门通过**）
机器台账：`Docs/recon/b-needs-owner.json`
可读表：`Docs/recon/b-runtime-observations.md`
只读审计：`Tools/audit_b_needs_owner.py`

## 1. 范围、输入与硬边界

- 本卡只基于静态计划与既有证据建立 B01–B10 的 `needs_owner` 申请/观察表；输入为 `Docs/plans/original-client-replica-plan.md` §4（B 映射、P0-10 行、B 矩阵与硬边界）、`Docs/recon/a11.json`、`Docs/recon/ui-tree-contracts.json`（仅用于说明已有静态边界，不改原件）。
- 未联网、未运行原客户端/官方服、未绕过反作弊、未逆向受保护主程序、未采集运行时样本/截图/日志；未修改研究区固定源/原始字节，未改 UE Content/C++/Python，未删/迁移方块验证资产。
- 本卡不涉及任何 UE 资产/关卡改动；不创建 UMG/字体/控件。

## 2. 10 项 needs_owner 台账

全部项共同字段：`status=needs_owner`、`owner_decision=pending`、`runtime_observation_recorded=false`、`runtime_admitted=false`；顶层 `runtime_permitted=false`、`owner_approval_required=true`、`observed_runtime_evidence=[]`。

| ID | 主题 | 最小观察申请（均未执行） | 只阻塞（不阻塞其他阶段） |
| --- | --- | --- | --- |
| B01 | 原版键位、鼠标捕获、镜头旋转/缩放/回正 | owner 批准 + 固定版本/分辨率/输入设备的离线可达键鼠时间戳与重复样本 | 原版输入/镜头保真声明与扩展卡 |
| B02 | 攻击前摇/命中帧/后摇/连段/取消 | 同一角色/武器 60fps 攻击段落 + 输入时间戳与重复观察 | 原版攻击节奏/战斗手感扩展 |
| B03 | 怪物 AI/巡逻/仇恨/死亡/刷新 | 单怪待机→接近→攻击→脱离/死亡→刷新观察表 | AI 保真扩展 |
| B04 | 战斗数值/技能效果/读条/冷却/判定 | C 表候选列 + 受控命中 HP/冷却/距离记录 | 原版数值/技能玩法扩展 |
| B05 | 掉落/经验/升级/装备强化/经济规则 | 重复战斗/任务样本前后状态与表列交叉记录 | 原版经济数值玩法扩展 |
| B06 | 角色创建选项真实顺序/绑定/预览默认值 | 静态面板清单先行 + 预览变化/默认值/取消记录 | 真实绑定/默认值保真 |
| B07 | 服务器列表→连接→登录→二级密码→创建/选角→世界，取消/注销/删除/返回 | 仅离线可达链路的窗口/按钮/转移记录 | 真实/联网流程 |
| B08 | 宠物/泰坦召唤、跟随、战斗、合成/等级/技能 | 资源目录先行；运行时召唤/跟随/战斗/合成观察 | 宠物玩法 |
| B09 | NPC 对话/商店/任务/脚本流程 | 文本/脚本目录先行；离线可见触发记录 | 运行时状态机与 NPC 保真扩展 |
| B10 | 本地设置/账号名记忆/退出与保存时机；服务端角色持久化 | 离线设置/账号名保存点观察；服务端持久化范围外 | 原版持久化/时机声明 |

### 2.1 非阻塞声明

- B 项只影响对应“原版保真扩展卡”，不阻塞 P0–P4 的**非 B 子集**；不阻塞 P0-11、不阻塞静态目录/staging、不阻塞 P2 诊断相机/C 类静态 UI 样张、不阻塞 P3 离线状态机、不阻塞 P4 离线适配存档。
- 未获 owner 明确批准前，不运行原客户端/不联网/不启动官方服/不绕过反作弊，不进行任何运行时观察或实现。

## 3. 覆盖、盲区与证据等级

- 覆盖：10 个 B ID 的闭集、每项 `status/owner_decision/runtime flags`、`not_admitted` 集合、最小观察申请、静态已知、阻塞与非阻塞范围、扩展卡规则；可读表逐行对齐；计划 B 行仍全部带 `needs_owner`。
- 盲区：无运行时观察、无客户端执行、无 GUI/输入注入/联网/账号/服务器交互、无 owner 决策；不证明 B01–B10 的任何原版行为或保真参数；本表不是 P0 阶段门通过或任何阶段完成证据。
- 证据等级：设计/台账记录（`documented`），不是 `measured`，更不是运行时事实；所有 B 项保持 `needs_owner` 并排除在非 B 验收声明的保真结论之外。

## 4. 审计与假通过负例

`Tools/audit_b_needs_owner.py --all` 校验闭集台账、10 项 ID、每项字段常量、非阻塞字段、MD 表和计划表；实现并拒绝 12 个负例：

1. B01 status 改 approved；
2. B02 `runtime_observation_recorded=true`；
3. 删除 B10；
4. 复制 B05 ID 造成重复；
5. 加入额外运行时证据顶层字段；
6. B03 `runtime_admitted=true`；
7. B04 `owner_decision=approved`；
8. 清空 B07 非阻塞范围；
9. 顶层 `runtime_permitted=true`；
10. 注入 `observed_runtime_evidence`；
11. 从 MD 表删 B08 行；
12. 把计划中 B10 行改成 approved。

## 5. 验收命令与证据（2026-12-30 实跑）

```text
py Tools/audit_b_needs_owner.py --all
B_NEEDS_OWNER: SELF-TEST 12 false claims rejected
B_NEEDS_OWNER: PASS (B01-B10 needs_owner; no runtime observation; non_blocking)

py Tools/audit_original_client_plan.py
ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11

py Tools/audit_recon_evidence.py
RESULT: OK (16 files; A verified=10 hypothesis_only=2; C partial=4)

py Tools/preflight.py
PREFLIGHT: ready (log 0, workflow 0, retro 0, handoff 0, kb status 0)
```

## 6. 偏差、风险与下一步

- 偏差：卡要求至少 8 个负例，实际实现并拒绝 12 个；未新增 schema 文件，采用审计内闭集字段校验（卡允许创建文件仅列出 JSON/MD/审计/报告/任务卡，未列 schema；不增加额外文件）。
- 风险：任何把本表当作“原版行为已观察/已批准”、或把 B 项用于阻塞非 B 阶段门、或在未获批时运行原客户端/联网的用法，均违反本卡与计划硬边界；审计会拒绝 false approval/runtime claim。
- 下一步：P0-11（LXJ-707）做 P0 集成验收、缺口清单、阶段报告与门禁；B 表只作为 needs_owner 台账输入，不进入阶段验收的保真声明。P0 阶段门仍须按计划检查 A/C/F 等非 B 证据状态，不能把 A09/A11 的 holdout 说成已闭合。
