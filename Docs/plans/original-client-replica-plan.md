# 原作客户端复刻分阶段计划

> **2026-12-31（LXJ-747）提示：全局路线与进度真源已迁到 `Docs/plans/replica-global-plan.md`（2026 已装版验收基准，D41）+ `Docs/REPLICA-COVERAGE.md`（覆盖矩阵）。本文件保留为历史路线与 P0–P4 台账/契约依据，不再作为全局进度真源。**

> 状态：可连续执行的分阶段计划；基线为 LXJ-695（静态语义收口）与 LXJ-696（boss01 样张）。  
> 日期：2026-12-30。  
> 唯一资产真源：固定研究区中的原版 `.mod` / `.anm` / `.tga` / `.chx` / `.bin`（以及已登记的原版配套格式）。  
> 架构：**确定性导入 → UE 原生资产 → 运行时消费**。不自产资产替换原版资产；当前方块场景只保留为工程验证/测试夹具，不作为复刻交付，不删除、不迁移现有方块验证资产。

## 0. 结论与执行总则

1. 本计划把所有工作压到五个连续阶段：**P0 消费端语义补全 → P1 确定性导入管线 → P2 最小场景/角色/动画/UI 复刻 → P3 玩法流程 → P4 存档/交互闭环**。后续阶段不得跳过前一阶段的验收门；阶段内也不得用“已写报告”代替“已通过验收”。
2. LXJ-695 已完成 C01–C04 与 A01–A12 的静态执行（10 条 A 为 `verified`，A09/A11 为 `hypothesis_only`；C 顶层均为 `partial`）。本计划**不重做这些静态分析**：P0 把已有结论落成机器可读台账和导入/运行时契约，并关闭仍标 `hypothesis_only`/`blocked` 的消费端缺口。
3. B01–B10 全部登记为 **`needs_owner`**，只写申请/观察表，不作为 P0–P4 非 B 子集的前置条件；未获 owner 明确批准，不运行原客户端、不联网、不运行官方服、不绕过反作弊、不逆向受保护主程序。B 依赖的保真度声明不得进入阶段验收结论。
4. 每张卡按顺序完成：实现 → 验证 → 报告 → 任务卡 → `Docs/workflow/current.json` → `Docs/NEXT-SESSION.md` → `git commit`。**完成单卡后不停下等待放行，自动继续同一阶段下一张可执行卡；只有阶段验收门通过或真正 blocked 才停。**
5. “真正 blocked”只指：缺必需外部输入/权限/批准且无替代路径，或同一问题连续两轮没有新证据，并已在报告写出证据、怀疑原因与 A/B 建议。B 类 `needs_owner` 本身不是 blocked，只要对应的非 B 子集仍可推进。
6. 所有验收命令在工程根目录运行；已存在命令标“已存在”，由后续卡交付的命令标“计划命令（卡交付后生效）”。未交付前不得把计划命令写成已验证。

### 0.1 当前工作流入口

- 唯一机器可读状态：`Docs/workflow/current.json`。
- 当前任务卡：`Docs/tasks/<ID>-*.md`。
- 已完成基线报告：`Docs/reports/LXJ-694-original-client-replica-route.md`、`Docs/reports/LXJ-695-original-asset-consumer-semantics.md`、`Docs/reports/LXJ-696-original-client-boss01-sample.md`。
- 来源与固定清单：研究区 `C:\Users\tk\Desktop\moxiang-study`（只读输入，不在其中写入工程改动）；工程只读取其固定源与证据。
- 本轮计划文档：`Docs/plans/original-client-replica-plan.md`。

## 1. 8 维差距到阶段的总映射

8 维取自 LXJ-694 §3；“主阶段”是该维度的验收归属，“协同阶段”是提供前置证据或后续消费的阶段。

| # | 维度 | 当前差距（基线事实） | 主阶段 | 协同阶段 | 阶段验收落点 |
| --- | --- | --- | --- | --- | --- |
| 1 | 资产加载 | 无原版导入入口；MOD/ANM/MTL/STM/CHX/MAP/HFL/BIN 引用与材质/贴图身份仍有缺口；占位来源门不能作为复刻验收 | P1 | P0 契约；P2 运行消费；P3/P4 数据消费 | P0：来源/身份/契约台账；P1：确定性导入与 provenance 门禁；P2：全部样章资产可追溯到固定源 |
| 2 | 角色 | 仅静态方块角色，无原版骨架/蒙皮/部件；创建/名册绑定未证 | P2 | P0/P1 导入；P3 创建流程；P4 名册 | P2：一个 clean 角色完整站立/动作样张；P3：创建/选角的静态可证部分；P4：离线名册 |
| 3 | 场景 | 方块场地；无地图/HFL/物件/灯光/碰撞；3.map、17.map 引用不闭环 | P2 | P0 A09 闭合；P1 导入；P3 探索 | P2：一个引用与语义闭合的原版局部场景样张；未闭合整图保持 holdout |
| 4 | 动画 | 静态角色；无骨骼动画；ANM 采样、时间域和动作语义仍有未证项 | P0/P1/P2 | P3 玩法时序；P4 交互动画 | P0：求值契约；P1：可复核导入；P2：至少 3 个有证据动作在 UE 播放或读回验证 |
| 5 | UI | 英文调试 HUD；无原版 UMG/字体/布局；A11 顶层仍 `hypothesis_only` | P0/P1/P2 | P3 流程；P4 存档/交互界面 | P0：UI 树/布局/事件边界闭合或明确 holdout；P2：一个原版面板样张；P3/P4：原版界面流程 |
| 6 | 操作 | WASD/左键/空格/G-L-R 自测键；无原版键位、镜头和鼠标证据 | P3 | P0 B 登记；P2 诊断相机；P4 UI 输入 | P0：B01 申请；P2 只做诊断；P3：证据化输入/相机或明确标注的离线适配；P4：UI 输入闭环 |
| 7 | 玩法 | 木桩冷却扣血；无原版战斗/AI/物品/成长；B02–B05/B08/B09 未观察 | P3 | P0 B 登记；P1 C03 数据；P2 动作/场景；P4 交互 | P3 静态门：可证的前端/目录/交互；B 依赖的战斗/AI/数值/宠物保持 `needs_owner`，不冒充完成 |
| 8 | 存档 | 单个 `NXJ_Prototype_Save`；无原版设置/账号记忆/名册；B10 未观察 | P4 | P0 B 登记；P2/P3 UI 与流程 | P4：版本化离线适配存档与交互闭环，明确标“离线适配”；B10 原版持久化/时机不声称已证 |

## 2. 26 条消费端语义缺口到阶段的总映射

分类沿用 LXJ-694 §4：A = 静态反汇编 SS3D 模块族；B = 原客户端运行时观察（`needs_owner`）；C = 静态数据推断。表中“主阶段”是闭合/验收归属，不代表其他阶段可忽略其约束。

| ID | 分类 | 缺口 | 主阶段 | 协同阶段与阶段落点 |
| --- | --- | --- | --- | --- |
| C01 | C | 文件/容器/数量/引用身份与格式边界 | P0 | P1 来源与引用闭包门禁；P2 每个样章资产 provenance；缺失/歧义 fail-closed |
| C02 | C | 部件/动作名、地图坐标、UI 控件/文本 ID/锚点 | P0 | P1 staging；P2 部件/场景装配；P3 UI 流程；UI 与宠物盲区不生成正式 DataAsset |
| C03 | C | BIN 表值/名称/ID/候选列 | P0 | P1 只导入有证据列到 `UDataTable`；P3/P4 消费方；当前无命名列时只能 staging |
| C04 | C | 场景相机节点/原版包围盒/相对比例 | P0 | P2 诊断性比例/相机工作；不把 raw bbox 或候选相机当运行时真值 |
| A01 | A | MOD 10 贴图槽/材质状态绑定 | P0 | P1 材质/贴图导入契约；P2 多槽材质；残余 slot1/stage0 与 MTL/STM 调用点闭合前 holdout |
| A02 | A | BLK-002 两顶点零权重如何蒙皮 | P0 | P1 导入试验与零权重报告；P2 蒙皮读回；禁止自动归一化或静默丢弃 |
| A03 | A | MOD plane 分支 `(flag&0xF)==3` | P0 | 语料 0 样本，保持排除/不伪造样本；不进入当前切片，不阻塞其他项 |
| A04 | A | ANM FPS/ticks、`first_frame`、`key_step=2/3/5` 采样 | P0/P1 | P2 动画读回/播放；时间换算未证部分保持 holdout |
| A05 | A | ANM `first=0xFFFFFFFF` 时间上界/哨兵 | P0 | P1 去掉哨兵特判、按真实 key 与上界导入；P2 不把 `first` 当循环/错误分支 |
| A06 | A | 同名 ANM、缺失引用、跨 PAK 查找顺序 | P0 | P1 精确 basename 查找与缺失 fail-closed；P2 只用无冲突闭包；跨 PAK 实际胜出仍待证 |
| A07 | A | TGA/TIF/DDS alpha、颜色键、遮罩、sRGB、UV/过滤/寻址 | P0 | P1 贴图状态契约与导入；P2 角色/UI 贴图；运行时终局与未证格式 holdout |
| A08 | A | 同 stem DDS、大小写、缺失贴图解析与名字链 | P0 | P1 两阶段查找/provenance；P2 仅用身份闭环贴图；P0-08 关闭 HFL/MTL/STM 调用点残余 |
| A09 | A | HFL tile→材质槽/方向→地面 UV/混合 | P0 | P1 地形 pilot（仅闭合后）；P2 原版场景；未闭合则 holdout，不用程序材质顶替 |
| A10 | A | CHX 多模型/多材质/多动作槽合并与选槽 | P0 | P1 装配与读回；P2 多部件角色；动态槽最终选择需运行时证据的项目单列 |
| A11 | A | UI atlas/字体/九宫格/拉伸/窗口层级/事件 | P0 | P1 staging；P2 一个原版面板；P3 交互流程；未闭合层级/锚点/点击事件不得宣称 UMG 完成 |
| A12 | A | SoundList/BEFF 事件、循环、音量、声道、空间化时序 | P0 | P1 音频资产/循环距离契约；P3 事件播放；事件 ID→播放调用映射仍 blocked 时不接玩法 |
| B01 | B `needs_owner` | 原版键位、鼠标捕获、镜头旋转/缩放/回正 | P0 登记 | P2 仅诊断相机；P3 证据化输入/相机；未批不宣称原版键位/镜头 |
| B02 | B `needs_owner` | 攻击前摇/命中帧/后摇/连段/取消 | P0 登记 | P3 非 B 门不包含战斗节奏；获批后另开扩展卡，未批不写原版时序 |
| B03 | B `needs_owner` | 怪物 AI/巡逻/仇恨/死亡/刷新 | P0 登记 | P3 非 B 门不包含 AI；获批后另开扩展卡，不用木桩反击冒充 AI |
| B04 | B `needs_owner` | 战斗数值/技能效果/读条/冷却/判定 | P0 登记 | P1 只做 C03 staging；P3 仅用交叉证实列；未批不写原版数值判定 |
| B05 | B `needs_owner` | 掉落/经验/升级/装备强化/经济规则 | P0 登记 | P1/P3 只做原版目录/staging；P4 交互层不生成原版概率/公式；未批保持 deferred |
| B06 | B `needs_owner` | 角色创建选项真实顺序/绑定/预览默认值 | P0 登记 | P2 做 C 类可证的创建 UI/选项静态样张；P3 真实绑定/默认值 deferred；不编造服务端规则 |
| B07 | B `needs_owner` | 服务器列表→连接→登录→二级密码→创建/选角→世界，取消/注销/删除/返回 | P0 登记 | P3 用原版 UI 与本地离线状态机实现静态可证链路；真实转移/需联网部分 deferred |
| B08 | B `needs_owner` | 宠物/泰坦召唤、跟随、战斗、合成/等级/技能 | P0 登记 | P1 可做资源目录；P3/P4 行为 deferred；未批不进玩法，不阻塞其他阶段 |
| B09 | B `needs_owner` | NPC 对话/商店/任务/脚本流程 | P0 登记 | P3 可做原版文本/脚本目录；运行时状态机 deferred；需服务端部分 blocked 记录，不编造奖励 |
| B10 | B `needs_owner` | 本地设置/账号名记忆/退出与保存时机；服务端角色持久化 | P0 登记 | P4 用 UI 脚本可证面 + 明标离线适配实现本地设置/名册/存档；原版持久化协议/时机 deferred，不改写原版字节 |

**映射完整性要求**：上表必须有 8 个维度（§1）与 26 个 ID（C01–C04、A01–A12、B01–B10）；8 维全部有主阶段；26 项全部有主阶段；B 恰好 10 项且全部 `needs_owner`。P0-01 用机器审计守住这组计数。

## 3. P0 静态项执行顺序（C 类 4 条 + A 类 12 条）

LXJ-695 已执行完 16 项静态工作。以下顺序是**依赖顺序，而不是编号顺序**，用来决定后续补证与契约卡的读取次序；P0 不重做已完成分析，只消费结论并关闭残余缺口。

| 顺序 | ID | LXJ-695 静态状态 | P0 处理/残余闭合 | 产出落点 |
| ---: | --- | --- | --- | --- |
| 1 | C01 | partial | 身份/哈希/引用闭包 → 导入 manifest 与 fail-closed 契约；缺失节点仅 holdout | P0-02；P1 来源门禁 |
| 2 | C02 | partial | CHX/部件/动作名/地图变换/UI 数据只进 staging；UI/pet 盲区显式登记 | P0-02/P0-09 |
| 3 | C03 | partial | 110 表形状/列数/行数可 staging；**当前无一列命名，禁止直接生成 DataTable 玩法字段** | P0-07；P1 |
| 4 | C04 | partial | raw mesh-local bbox 与候选相机只作诊断；不写运行时相机/身高真值 | P0-04；P2 诊断 |
| 5 | A01 | verified（静态） | 材质 flag/槽/阶段契约；slot1→stage0 与 S SetMaterial 未追部分由 P0-08 闭合或 holdout | P0-03 |
| 6 | A07 | verified（静态） | 贴图状态/alpha/过滤寻址契约；上传终局、DDS mip/cube、未分析格式 holdout | P0-03 |
| 7 | A08 | verified（细分 hypothesis） | Renderer 同 stem→FileStorage 精确查找两阶段契约；HFL/MTL/STM 调用点残余交 P0-08 | P0-03/P0-08 |
| 8 | A02 | verified（静态） | 零权重不归一化、不 clamp、不跳过；导入时报告真实顶点/影响，UE 端行为另作读回 | P0-04 |
| 9 | A03 | verified（无样本） | 语料 0 样本；保持排除，不伪造样本，不纳入切片 | P0-04 |
| 10 | A04 | verified（采样） | 三类 key 数组/插值/无符号首末钳制契约；FPS/ticks→frame 与 header 消费者仍未证，交 P0-05 闭合或 holdout | P0-05 |
| 11 | A05 | verified（时间域） | `first` 是惰性字段；不写哨兵/循环/错误分支；按 `last` 上界与真实 key 处理 | P0-05 |
| 12 | A06 | verified（细分 hypothesis） | 精确小写 basename、无扩展名回退；跨 PAK 实际胜出/查找模式未证，首切片只用无冲突闭包 | P0-06 |
| 13 | A10 | verified（细节盲区） | CHX 槽 last-write-wins 装配契约；动态槽选择/虚函数 add/merge 细节未证部分 holdout | P0-06 |
| 14 | A12 | verified（事件映射 blocked） | 循环标志/距离/音量契约；SoundList→事件 ID→播放调用阻塞，不声称事件表可导入 | P0-07 |
| 15 | A09 | hypothesis_only | 已证 tile 桶/方向计数；HFL 地面 UV/混合/层数/材质阶段仍闭合中：补证或 holdout | P0-08 |
| 16 | A11 | hypothesis_only | UI 数据/入口已证子项；层级/Z 序/裁剪/锚点/9-slice/字体/事件仍未闭合：补证或 holdout | P0-09 |

**执行顺序的硬规则**：任何后续卡只能把 `verified` 且适用范围明确的项目写成“已证”；`hypothesis_only`、`blocked`、`partial` 只能写“未证/候选/holdout”。A03 不在当前切片，A09/A11 未闭合时不得以自产材质、自造字体/控件或占位关卡替代。

## 4. P0：消费端语义补全

### 4.1 卡片顺序（P0-01 是第一项）

| 顺序 | 任务 ID（预分配） | 目标 | 依赖 | 通过证据 |
| ---: | --- | --- | --- | --- |
| 1 | LXJ-697（P0-01） | 建 8 维/26 缺口机器台账、阶段映射和审计门 | 本计划；LXJ-694/695 | 审计命令 PASS；8/26/5/16/10 计数正确 |
| 2 | LXJ-698（P0-02） | 来源身份/引用闭包/来源门禁契约（C01/C02） | P0-01 | 契约 JSON/schema + 审计；缺失引用不进入正式映射 |
| 3 | LXJ-699（P0-03） | 材质/贴图状态与两阶段查找契约（A01/A07/A08） | P0-02 | 契约 + 正反样例/来源；未证项列 holdout |
| 4 | LXJ-700（P0-04） | 几何/蒙皮/零权重/plane 排除契约（A02/A03/C04） | P0-02 | 含 BLK-002 报告字段；无归一化；A03 排除 |
| 5 | LXJ-701（P0-05） | 动画采样/`first`/上界契约（A04/A05） | P0-02 | 采样公式/测试向量；哨兵特判删除清单；未证 timing 标 holdout |
| 6 | LXJ-702（P0-06） | 文件查找/缺失/CHX 槽装配契约（A06/A10） | P0-02 | 查找/装配规则 + 冲突样例判定 |
| 7 | LXJ-703（P0-07） | BIN staging 与音频循环/距离契约（C03/A12） | P0-02 | 仅 staging 的字段约束；音频事件映射 blocked 记录 |
| 8 | LXJ-704（P0-08） | HFL/MTL/STM 残余调用点静态闭合（A09 + A08 残余） | P0-03/P0-07 | 反汇编证据/正反样本；闭合写入契约，未闭合写 holdout + 卡点 |
| 9 | LXJ-705（P0-09） | UI 树/锚点/层级/事件边界闭合（A11 + C02 残余） | P0-02 | UI staging 字段/未证项；不得称 UMG 已完成 |
| 10 | LXJ-706（P0-10） | B01–B10 申请/观察表，全部 `needs_owner` | P0-01 | 10 项申请存在；无运行记录；不阻塞其它卡 |
| 11 | LXJ-707（P0-11） | P0 集成验收、缺口清单、阶段报告与门禁 | P0-01..P0-10 | P0 阶段审计 PASS；P1 入口清单完整 |

### 4.2 范围

- 把已有 C/A 结论固化到工程内可机器检查的台账、schema/契约和审计工具；不重复执行已完成的研究区静态分析。
- 补证 P0-08/P0-09 的残余消费端语义（A09/A11 及 A08 调用点）；只允许只读研究区与无窗口 Ghidra 静态分析，不修改固定源。
- 形成 P1 可直接消费的“导入/运行时契约”，列出每个未证字段的 holdout 规则；不修改运行时 C++、不导入正式资产、不删改方块验证资产。

### 4.3 输入

- 本计划；`Docs/reports/LXJ-694-original-client-replica-route.md`；`Docs/reports/LXJ-695-original-asset-consumer-semantics.md`；`Docs/reports/LXJ-696-original-client-boss01-sample.md`。
- `Docs/recon/` 下 16 个 A/C 证据 JSON、`Docs/recon/a-*.md` 证据说明、`Tools/audit_recon_evidence.py`。
- 研究区固定文件（只读）和既有静态分析工具/证据；无 B 运行输入。

### 4.4 产出

- `Docs/plans/original-client-replica-gaps.json`（P0-01）：8 维、26 缺口、阶段映射、静态顺序、B `needs_owner` 的统一台账。
- `Tools/audit_original_client_plan.py`（P0-01）：计数/阶段/分类/状态/重复 ID 的机器审计。
- `Docs/recon/consumer-contracts.json`（P0-02–P0-07 汇总）及对应 schema/报告；P0-08/P0-09 残余闭包证据 JSON/报告（无论闭合还是 holdout 都写实）。
- B 类申请/观察表（P0-10，落点由该卡定稿，建议 `Docs/recon/b-runtime-observations.md`）。
- 每卡报告、任务卡、P0 阶段报告（`Docs/reports/`）。

### 4.5 验收命令/证据

已存在基线命令（计划冻结后仍必须全绿）：

```bash
py Tools/audit_recon_evidence.py
# 期望：16 个 A/C JSON 可解析；顶点状态与 LXJ-695 一致；RESULT: OK
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)
bash Tools/audit_tooling.sh
# 期望：末行 RESULT: clean（exit 0）
```

计划命令（⚠️ P0-01 交付审计工具后才可执行；交付前不得计为已验）：

```bash
py Tools/audit_original_client_plan.py
# 期望：ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10
py Tools/audit_original_client_plan.py --strict
# 期望：exit 0；所有 P0 卡有 mapping/状态/证据链接，无未映射 gap
```

P0 阶段门的证据要求：每个 C/A 项都有“静态状态、P0 后续处理、落点阶段、holdout/闭合结论”；P0-08/P0-09 若未闭合，报告必须明确写未闭合部分和 holdout 决策，且持续两轮无新证据才按卡点停止；其余不依赖残余项的卡必须全部完成。B 类 10 项均存在且 `needs_owner`；不得出现原客户端运行证据。

### 4.6 依赖

- 依赖 LXJ-694/695 的静态证据与 LXJ-696 的已跑通样张；依赖研究区固定文件只读访问；不依赖 B 类运行。
- P0-08 依赖 A08/A09 与 MTL/STM/HFL 调用点；P0-09 依赖 C02/A11 与 UI 数据闭包。两者若彻底受阻，只有对应残余卡 blocked，不阻塞其余卡；但 P0 阶段门在残余项未判定前不宣称通过。

### 4.7 可自行补的细节

- 台账/契约 JSON 的字段命名、版本号、排序、审计输出格式、退出码约定。
- 每卡报告/任务卡命名与拆分；静态研究临时脚本放 `Saved/scratch/`（不入库）。
- 测试向量组织、证据链接写法、P0 报告章节格式；不改变既有语义结论。

### 4.8 硬边界

- 不联网、不运行原客户端/官方服、不绕过反作弊、不逆向受保护主程序。
- 不修改研究区固定源/原始字节；不向研究区写入工程改动。
- 不删除、不迁移、不重命名当前方块工程验证资产（`/Game/NewClient`、`L_NewClient_*`、`Source/LXJNewClient` 等）；P0 不修改 Content。
- 不以自产资产/占位材质/自造 UI 字体替代原版；不把 `hypothesis_only`/`blocked` 升级写成 `verified`。
- 不提前实现玩法或使用未证数值；B 未批不得出现运行时观察记录。

## 5. P1：确定性导入管线

### 5.1 范围

- 把 LXJ-696 已验证的“固定源 → 确定性 glTF/中间件 → UE 官方 Interchange/AssetImportTask → 原生资产 → 读回”通用化，覆盖本阶段纳入样张的 MOD/ANM/CHX/贴图；TIF/TGA/DDS、MTL/STM、BIN、音频、UI 数据按其已证语义分别进入 staging 或正式导入。
- 建立来源清单、哈希、导入器版本、语义证据等级、目标 UE 资产路径的 provenance 门禁；无证据/缺失/歧义 fail-closed。
- 仍不在运行时逐帧解析旧容器；运行时只消费 UE 原生资产。P1 不要求完整 UI/场景/玩法，只交付可重复导入与读回底座。

### 5.2 输入

- P0 阶段门通过后的台账与 consumer contracts；LXJ-696 工具/转换/读回证据。
- 固定源原始文件（只读，逐字节哈希）；已批准的首批 clean 样本（如 `boss01.chx` 闭包；其他样本由研究区证据与 P0 结果选择）。
- 现有 `Tools/lxj696_convert.py`、`Tools/lxj696_import.py`、`Tools/lxj696_verify.py`、`Tools/export_mod_anim_gltf.py` 及其证据风格。

### 5.3 产出

- 统一导入器/清单工具目录（建议 `Tools/original_import/`，具体由 P1 首卡定稿）：源清单冻结、确定性转换、headless 官方导入、读回验证四个可复制入口。
- `Assets/OriginalClient/manifests/`（文本 manifest、schema、转换映射）；UE 原生资产位于隔离的 `/Game/OriginalClient/<domain>/<sample>/`（不进入默认启动/交付地图）。
- 每样本导入报告：源哈希、工具版本、转换输出哈希、UE 资产读回、未证/排除项、holdout 清单。
- P1 审计工具（计划命令）与阶段报告。

### 5.4 验收命令/证据

已存在基线命令（继续作为回归基线）：

```bash
py Tools/lxj696_convert.py
# 期望：LXJ696_CONVERT: PASS ... deterministic=True ...
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

计划命令（⚠️ 由 P1 卡交付后生效；命令名/子命令以实现卡契约为准）：

```bash
py Tools/audit_original_import.py --phase P1 --strict
# 期望：ORIGINAL_IMPORT_P1: PASS sources=<N> imported=<N> deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0
```

证据要求：同一源连续两次转换的中间件 SHA-256 一致；UE headless 官方导入与只读读回均 PASS；每个正式 UE 资产都有 source path+hash、原文件版本、导入器版本、语义证据等级、UE 映射；`boss01` 回归不退化；任何未证项不是被隐藏而是列在 holdout/staging。按 AGENTS 批量规则，>12 条资产的整个域导入先 ≤12 条 pilot，随后关闭 GUI 用官方 `UnrealEditor-Cmd.exe -run=pythonscript -unattended ...` 执行并复跑确认。

### 5.5 依赖

- 依赖 P0 验收通过；依赖 P1 范围内每项的 A/C 语义闭合或明确 holdout。A09/A11 未闭合时 HFL 正式地形/UI 正式资产不进入 P1 必过项，保留 staging；不阻塞其余导入。
- 不依赖 B；所有 B 相关字段不得进入正式资产或验收声明。

### 5.6 可自行补的细节

- manifest schema 字段、工具目录/子命令、pilot 分组与样本选择（必须来自 clean 闭包或明确 holdout）。
- 导入器内部缓存/临时目录、日志布局、读回报告格式；测试用正反样本组织。
- UE 资产在 `/Game/OriginalClient/` 下的隔离子目录命名；不改变资产来源/语义证据要求。

### 5.7 硬边界

- 不自产外观近似网格/贴图/动画/材质替换原版；不生成替代资产来掩盖缺槽/缺引用。
- 不归一化零权重、不删除 BLK-002 顶点、不以“看起来像 −1”处理 `first=0xFFFFFFFF`、不添加未证扩展名回退。
- 不修改固定源、不修改引擎、不删除/迁移方块验证资产；不把导入样本设为默认启动/交付地图。
- 不联网、不运行原客户端、不绕过反作弊；不在 GUI 编辑器批量保存；不将 staging 数据写成已验证 `UDataTable` 玩法字段。

## 6. P2：最小场景/角色/动画/UI 复刻

### 6.1 范围

- 用 P1 的 UE 原生资产建立**最小原作资产垂直样张**：一个 clean 角色（骨骼/蒙皮/材质槽/动作）、至少 3 个有证据的动作在 UE 读回/播放、一个引用与语义闭合的原版局部场景（HFL/STM/MAP 或 103/97 可闭合局部），以及一个原版 UI 面板的 UMG 样张（来自已证 UI 数据）。
- 角色/场景/UI 必须是原版资产或原版数据驱动，不使用方块占位、程序贴图、自造字体/控件作为样张结果。
- P2 不实现完整玩法/存档；不声称与原客户端像素级/手感一致。

### 6.2 输入

- P1 验收通过的正式资产与 manifest、P0 的 A/C 契约与 holdout 清单。
- 选定的 clean 角色/怪物样本、至少 3 个动作证据、一个可闭合场景样本、一个 UI 面板样本（由 P0/P1 证据选定，不凭名字猜用途）。
- 现有关卡/相机/MCP 工具、`Tools/RunTests.ps1`、`Tools/build_*.py` 等仅作为承载与验证手段；不得覆盖/删除现有方块工程验证资产。

### 6.3 产出

- 隔离的原版样张地图/资产（建议 `/Game/OriginalClient/...` 与独立 `L_OriginalClient_*` 地图）：角色、至少 3 条 AnimSequence 绑定与可复核播放、局部场景、UI 面板 UMG 资产。
- 运行时消费层（仅必要的 C++/官方资产绑定/加载）与读回/播放验证工具；P2 审计报告与阶段报告。
- 截图/读回证据（本机 `Saved/` 留存；不作为对外发行素材）。

### 6.4 验收命令/证据

已存在回归命令：

```bash
powershell -ExecutionPolicy Bypass -File Tools\RunTests.ps1
# 期望：全部自动化测试通过；若本次未新增测试，记录基线通过数，不伪称新增覆盖
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

计划命令（⚠️ 由 P2 卡交付后生效）：

```bash
py Tools/audit_original_replica.py --phase P2 --strict
# 期望：ORIGINAL_REPLICA_P2: PASS character=1 animations>=3 scene=1 ui=1 placeholder_delivery_refs=0 unproven_formal=0
```

证据要求：一名 clean 角色的骨架/槽/蒙皮读回与源数据一致；至少 3 个动作在 UE 中可读回且按已证采样的时长/首末关键帧正确（无哨兵特判）；场景样张的每个物件/地形来自已闭合原版源，缺失/未证项不在画面里冒充；UI 面板来自原版 UI 数据并且 UMG 可打开/读回；样张地图/PIE 或关卡视图可看到原版角色/场景/UI；没有方块占位出现在样张或默认启动/交付路径。检查项、命令、期望值均写入 P2 报告与任务卡。

### 6.5 依赖

- 强依赖 P0-03/P0-04/P0-05/P0-06/P0-08/P0-09 与 P1；A09/A11 若在 P0 判定 holdout，则对应场景/UI 子卡保持 holdout，P2 只在其已闭合子集验收，并不得宣称完整 P2 通过；如果 3 个动作/角色/场景/UI 任一必需样张无法闭合，按真正 blocked 记录，不自造替代。
- 不依赖 B01–B10；B06/B07 的运行时绑定不进入 P2 静态门；相机/比例仅做诊断，不声称原版运行时参数。

### 6.6 可自行补的细节

- 具体 clean 样本、3 个动作的选择（必须有证据，不按文件名猜）、局部场景样本、UI 面板样本。
- 样张地图命名、诊断相机参数与截图机位、验证脚本/测试组织、P2 报告结构。
- 运行时加载方式按官方 UE 机制（资产引用/子类/组件）实现，不把旧格式解析塞回游戏循环。

### 6.7 硬边界

- 不用占位资产/自产美术/自造字体或控件替代原版；不把旧方块场景移到新地图冒充；不删/不改方块验证资产。
- 不运行原客户端、不联网、不绕过反作弊；不把诊断相机/raw bbox 写成原版相机/FOV/身高真值。
- 不改已引用根材质（遵守 `!IsRooted()` 规则，如需材质变体新建资产）；批量导入/保存走官方 headless 管线与 pilot 规则。
- 不提前做玩法数值/AI/存档；不删除、迁移任何验证资产或研究区原件。

## 7. P3：玩法流程

### 7.1 范围

- 在 P2 原版资产样张上建立**离线前端到世界流程**：启动/服务器列表/登录（本地离线）/二级密码（若原版 UI 有可证面）/创建/选角/进入世界的状态机；UI 布局/按钮/文本来自原版 UI 数据与 P1/P2 资产，不能自造美术替代。
- 建立角色输入/UI 输入分层、镜头与角色动作消费（按已证 A/C 或明确标注的离线适配）；按已证表列/目录实现可见的原版目录浏览（物品/技能/装备/NPC 文本/任务入口等）。
- 仅把 C03 中有消费方证据的列接入 `UDataTable`/玩法；B 依赖项（原版键位/镜头、攻击节奏、AI、数值/技能公式、掉落/经验、宠物、NPC 状态机等）全部保持 `needs_owner` 或 deferred，不被算作非 B 阶段门的失败项，也不被冒充完成。

### 7.2 输入

- P2 验收通过的原版资产/场景/UI 样张与 P1 导入底座。
- P0 的 UI 数据/交互边界证据、C03 staging、A12 音频契约、B 申请台账。
- 若有 owner 明确批准，追加对应 B 观察证据与批准记录；未批准不读取原客户端、不联网。

### 7.3 产出

- 离线前端状态机与 UI 流程（Unity/UMG 之外的官方机制按项目既有 UE 约定：C++ 状态机 + UMG 资产；输入用 Enhanced Input）；可见的原版目录/面板与离线交互。
- P3 静态门审计、非 B 范围说明、B deferred 清单、阶段报告；若 B 获批，额外产出带批准记录的扩展结果（不计入未批准基线）。

### 7.4 验收命令/证据

已存在回归命令：

```bash
powershell -ExecutionPolicy Bypass -File Tools\RunTests.ps1
# 期望：全部自动化测试通过；记录通过数与新增测试
py Tools/preflight.py
# 期望：PREFLIGHT: ready
```

计划命令（⚠️ 由 P3 卡交付后生效）：

```bash
py Tools/audit_original_replica.py --phase P3 --gate static --strict
# 期望：ORIGINAL_REPLICA_P3_STATIC: PASS offline_frontend=1 ui_from_original=1 catalog_refs=<N> b_needs_owner=10 unapproved_b_claims=0
```

证据要求：离线状态机转换有可复现测试/日志，每个按钮/文本/布局追溯到原版 UI 数据/资产；无网络调用；未批准的 B 项在输出中明确 `needs_owner`/deferred；所有非 B 可证部分完成。若试图把战斗/AI/数值等作为 P3 完成条件而没有 B 证据，必须失败而不是用旧原型数值顶替。

### 7.5 依赖

- 依赖 P2 验收与 P1 导入；依赖 P0 UI/HFL 闭合结论。
- B01–B08、B10 仅影响对应的原版保真扩展卡；B 未批不阻塞 P3 静态门与 P4 离线适配。B06/B07 的静态 UI 数据来自 C 类证据，真实绑定/转移仍 deferred。

### 7.6 可自行补的细节

- 离线状态机的状态/转换表实现、UI 绑定结构、离线适配器命名（必须含“离线适配”标识）、测试夹具设计、目录加载组织。
- 证据等级标签与测试日志格式；在各卡报告中写清“证据来自哪个 A/C/B 项”。

### 7.7 硬边界

- 不联网、不运行官方服/原客户端（除非有单独批准并只做获批的最小离线运行时观察）、不绕过反作弊。
- 不使用未证数值/公式/掉率/攻击时序/AI 规则冒充原版；旧工程自造原型数值不迁入作为原版证据。
- 不修改原版 UI/资产来适配代码；不自造 UI 字体/控件替代；不删/迁移方块验证资产。
- 所有原版素材样张仅限隔离原型区，不进入发行包；不承诺法律零风险。

## 8. P4：存档/交互闭环

### 8.1 范围

- 建立**明确标注为“离线适配”**的本地存档与交互闭环：版本化 `USaveGame`/等价官方机制、设置/账号名记忆（仅本地可证面）、本地角色名册、创建/选角/进入世界后的存读档与退出/返回/删除确认 UI 流程。
- 使用 P2/P3 的原版 UI 资产与本地状态机实现交互；存档字段、版本迁移、损坏恢复、失败提示由离线适配层负责，**不声称等同原版协议或服务器持久化**。
- 原版保存时机/账号/世界持久化（B10）保持 `needs_owner`；未批时不写“原版保存时机已还原”，只用静态可证的 UI 流程 + 离线适配。

### 8.2 输入

- P3 静态门通过的前端/UI/状态机；P2 的原版 UI/面板资产；P0 的 B10 申请台账与 C 类可证设置/账号名线索。
- `Docs/reports/LXJ-693-new-client-playable.md` 等旧原型的自测事实仅作对照，不作为原版持久化证据。

### 8.3 产出

- 版本化离线存档 schema、迁移/损坏/版本不兼容处理、设置/账号名记忆/角色名册；原版 UI 驱动的保存/读取/退出/删除确认流程（以已证界面为准）。
- 自动化测试（读回/迁移/损坏/重复操作/取消）、P4 审计与阶段报告；所有适配字段在文档中标“离线适配”。

### 8.4 验收命令/证据

已存在回归命令：

```bash
powershell -ExecutionPolicy Bypass -File Tools\RunTests.ps1
# 期望：全部自动化测试通过；新增存档/交互测试真实运行并通过
py Tools/preflight.py
# 期望：PREFLIGHT: ready
bash Tools/log_scan.sh
# 期望：RESULT: 0 problem(s) worth reading
```

计划命令（⚠️ 由 P4 卡交付后生效）：

```bash
py Tools/audit_original_replica.py --phase P4 --gate static --strict
# 期望：ORIGINAL_REPLICA_P4_STATIC: PASS offline_save=1 roster=1 settings=1 ui_flow_refs=<N> version_migration=1 b_needs_owner=10 unapproved_original_persistence_claims=0
```

证据要求：离线存读档往返读回一致；旧版本迁移/损坏输入有明确错误与恢复；保存/读取/退出/删除 UI 使用原版资产并可通过自动化或 headless 读回；没有回写/破坏原版源或研究区；报告明确列“已实现离线适配”与“未证原版时机/协议”；B10 保持 needs_owner；不得出现联网或原客户端运行。

### 8.5 依赖

- 依赖 P3 静态门、P2 UI 与 P1 导入基础。
- B10 只在获批后追加原版时机/行为扩展卡；B 未批不阻塞 P4 离线适配阶段门，但原版持久化保真声明不得写入验收。

### 8.6 可自行补的细节

- 离线存档字段/版本号/JSON 或二进制布局、迁移策略、损坏检测/错误 UX、测试夹具生成与恢复策略（不得覆盖真实用户/研究区数据）。
- 设置/账号名/名册的离线命名、UI 流程测试组织、审计输出格式。

### 8.7 硬边界

- 不联网、不连官方服、不运行原客户端、不绕过反作弊；不读取/修改受保护主程序。
- 不回写原版存档/配置原件；不声称离线适配器是原版服务器/存档协议；不把自造规则写成原版时机。
- 不删除/迁移方块工程验证资产；不把原型素材放入发行包；不承诺法律零风险。

## 9. B 类 `needs_owner` 的统一处置

| ID | 观察主题 | 状态 | 申请/观察产物 | 阻塞范围 |
| --- | --- | --- | --- | --- |
| B01 | 键位/鼠标捕获/镜头 | `needs_owner` | 固定版本/分辨率/输入设备/只做离线可达；键鼠时间戳+重复观察 | 只阻塞原版输入/镜头保真声明与对应扩展卡 |
| B02 | 攻击节奏 | `needs_owner` | 同一角色/武器 60fps 攻击段落+输入时间戳 | 只阻塞原版战斗节奏扩展；不阻塞 P0/P1/P2/P3 静态门 |
| B03 | 怪物 AI | `needs_owner` | 单怪待机→接近→攻击→脱离/死亡→刷新观察表 | 只阻塞 AI 保真扩展；不阻塞非 B 阶段 |
| B04 | 战斗数值/技能/判定 | `needs_owner` | C 表候选列 + 受控命中 HP/冷却/距离记录 | 只阻塞原版数值/技能玩法；目录/staging 可继续 |
| B05 | 掉落/经验/升级/经济 | `needs_owner` | 重复战斗/任务样本前后状态与表列交叉 | 只阻塞原版经济数值玩法；P1 staging 可继续 |
| B06 | 创建选项真实绑定 | `needs_owner` | 静态面板清单 + 预览变化/默认值/取消记录 | 只阻塞真实绑定/默认值；静态 UI 样张可继续 |
| B07 | UI 真实转移流程 | `needs_owner` | 仅离线可达链路的窗口/按钮/转移记录 | 只阻塞真实/联网流程；P3 离线状态机可继续 |
| B08 | 宠物/泰坦行为 | `needs_owner` | 资源目录先行；运行时召唤/跟随/战斗/合成观察 | 只阻塞宠物玩法；不影响其他阶段 |
| B09 | NPC 对话/商店/任务 | `needs_owner` | 文本/脚本目录先行；离线可见触发记录 | 只阻塞运行时状态机；不影响静态目录 |
| B10 | 设置/账号记忆/保存时机 | `needs_owner` | 离线设置/账号名保存点观察；服务端持久化范围外 | 只阻塞原版持久化/时机声明；P4 离线适配可继续 |

统一规则：
- 任何 B 类执行前，申请必须写清：原客户端固定版本/哈希、最小行为、是否纯离线、需要登录/官方服的部分如何处理、风险控制；若必须联网/官方服或触发反作弊，则本轮不执行并记录 blocked 范围。
- 未获批准时只允许写申请/观察表/证据占位，不得运行原客户端、不得把旧原型猜测写成原版事实。
- P0 只登记 10 项，不等待批准；后续阶段只做不依赖 B 的静态/离线部分。B 类不是阶段门失败条件。

## 10. 连续执行协议与 goal

1. 计划落盘并提交后，创建**阶段 goal**：完成 P0 消费端语义补全阶段验收，轮次上限 **150**；从 P0 第一项（LXJ-697，P0-01）开始连续执行。
2. 阶段 goal 期间：每完成一张卡，写报告、任务卡、`current.json`、`NEXT-SESSION.md` 并提交；提交后**不停止、不询问“下一步是否继续”**，直接选择下一张可执行卡。
3. 只有在以下情形才停止并报告：① P0 阶段验收门（见 §4.5/§4.4 证据要求）通过；② 真正 blocked（见 §0 第 5 条，含两轮无新证据/外部批准缺失证据）。停止时把阶段结果、证据、剩余项、B 类未决项与下一步写进报告和交接口。
4. P0 通过后，再按同一模板创建 P1 阶段 goal（仍上限 150 轮，按需续期）；P1/P2/P3/P4 各自只在前一阶段门通过后启动。若某阶段内只有 B 依赖项可做，则记录为 `needs_owner`，不要用其他阶段或自造实现填充。
5. 任何卡若修改了流程/白名单/管线判据，必须同步更新相关技能/台账和机器门禁；文档中的验收命令必须有“可复制命令 + 期望输出”；未验证项标 `⚠️`。
6. 现有方块工程验证资产、源码与关卡仅作为工程验证/测试夹具保留；本计划不安排删除、迁移或清理它们的卡。

## 11. 依据文件索引

- `Docs/reports/LXJ-694-original-client-replica-route.md`（8 维、26 项分类与原始路线）。
- `Docs/reports/LXJ-695-original-asset-consumer-semantics.md`（C/A 静态收口与导入约束）。
- `Docs/reports/LXJ-696-original-client-boss01-sample.md`（已跑通的确定性导入样张与盲区）。
- `Docs/recon/c-c01.json` … `Docs/recon/c-c04.json`、`Docs/recon/a01.json` … `Docs/recon/a12.json` 及 `Docs/recon/a-*.md`。
- `Docs/tasks/LXJ-696-original-client-boss01-sample.md`、`Tools/lxj696_convert.py`、`Tools/lxj696_import.py`、`Tools/lxj696_verify.py`。
- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md`（最新节）。
