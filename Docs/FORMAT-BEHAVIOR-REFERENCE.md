# 格式与行为参考规范（2026-12-30）

> 性质：**设计/参考规范文档**，不是运行时报告。**未运行任何游戏、编辑器或原客户端；未修改研究区与源数据。**
> owner 2026-12-30 决定：只走复刻客户端路线（A），不做原客户端离线路径探索；D3–D5 未批准（不做沙箱副本、不运行原客户端、不做副本内标记替换）；当前先整理本规范并设计新客户端最小原型与全新资产管线，不启动任何运行时测试。
> 适用对象：**新客户端（复刻客户端，UE 5.8.4）** 的开发者与资产/数据管线维护者。
> 配套：[`NEW-CLIENT-MINIMAL-PROTOTYPE.md`](NEW-CLIENT-MINIMAL-PROTOTYPE.md)、[`NEW-ASSET-PIPELINE.md`](NEW-ASSET-PIPELINE.md)；运行时方案保留在 [`recon/runtime-validation-plan-2026-12-30.md`](recon/runtime-validation-plan-2026-12-30.md)（已暂停）。

---

## 0. 一页结论

1. **只有两层参考**，不能混用：
   - **结构事实层**（静态可复核）：文件布局、计数、字段位置、样本哈希。**可用于**写转换器、校验器、数据契约；引用时必须带证据档位与出处。
   - **行为语义层**（运行时）：加载/播放/蒙皮/材质绑定/事件/音视频同步等**均无运行时证据**。**不得**写成「原客户端就是这样」；新客户端按自己的产品决定实现，并记录为产品决定。
2. **新客户端不消费旧格式作为发行格式**：`.pak` / `.mod` / `.anm` / `.chx` / `.beff` / `.bin` 等旧格式只允许出现在**只读导入/转换工具**中，产物 ∈ `{glTF 2.0, PNG/TGA, WAV, JSON/CSV}`，运行时与发行包只装 UE 原生资产与新管线产出的原创资产。
3. **版权边界**：格式事实属于互操作参考；原作的模型、贴图、音频、文本、UI、代码**不得进入发行包**（D20/D29）。原型期原素材隔离在原型区，逐项登记来源/授权/替换状态。
4. **未决问题不阻塞新客户端**：`hypothesis_only` / `blocked` / `not_started` 项保持原档位，不修源数据、不放宽容差、不关闭 `BLK-001`/`BLK-002`；新客户端对同类输入采用「明确失败（fail-closed）+ 记录」的转换规则，不猜测原作语义。
5. **本轮不启动任何运行时测试**；恢复运行时验证须 owner 另行放行。

---

## 1. 证据口径与基准

| 项 | 规定 |
| --- | --- |
| 唯一基准 | 固定源 `MXCN_241028.exe` CN2024-10-28，SHA-256 `e4435753c20b1254298311b520b776c4a0448b19b808615a74240772e1ad335b` |
| 研究区（只读） | `C:\Users\tk\Desktop\moxiang-study`，`client/` 5,031 文件；`extracted/` 17,752 载荷；HEAD `17779c2` |
| 已装 `C:\MoyoI\新墨香` | 仅版本事实，**不用于验证**；与固定源 6 个关键文件哈希不同（版本号相同不能代表同一版本） |
| 档位 | 只用 `verified` / `hypothesis_only` / `blocked` / `not_started`；`verified` 只在其声明范围内成立 |
| 运行时证据 | 本轮**无**。既有「静音播放/加载冒烟」等记录见 `Docs/REPLICA-ASSETS.md`，属复刻侧历史记录，不倒推原作语义 |
| 计数口径 | 有效覆盖 22,783 条中 decoded 22,519 / partial 264；基础 census 另有 7,135 条图像 unclassified，按图像 census 叠加为 decoded（见 `status-audit-2026-12-30.md` §3） |

**引用规则**：每条事实 = 值 + 出处 + 档位。只有值没有出处的，视为未核，不得进规范正文。

---

## 2. 源数据总账（结构事实，`verified` 层）

### 2.1 容器与载荷

| 域 | 记录 | 状态（有效覆盖） | 备注 |
| --- | ---: | --- | --- |
| `character` 角色/武器/动作 | 7,102 | 7,101 decoded / 1 partial | |
| `monster` 怪物 | 3,235 | 3,150 / 85 | |
| `npc` NPC | 422 | 422 / 0 | |
| `pet` 宠物 | 619 | 619 / 0 | |
| `titan` 泰坦 | 264 | 262 / 2 | |
| `effect` 特效 | 4,996 | 4,995 / 1 | |
| `map` 地图/场景 | 4,604 | 4,477 / 127 | |
| `ui` 界面/启动器 | 878 | 877 / 1 | |
| `audio` 音频 | 493 | 491 / 2 | |
| `video` 视频 | 1 | 1 / 0 | |
| `data` 数据表 | 113 | 113 / 0 | |
| `modules` 程序模块/协议 | 44 | 2 / 42 | 主客户端加壳，协议 blocked |
| `installer` 安装器残留 | 5 | 2 / 3 | |
| `packages` PAK 容器 | 7 | 7 / 0 | |
| **合计** | **22,783** | **22,519 / 264** | 4,399,769,938 B |

- PAK 分母：Character 7,102 / Effect 1,729 / Map 4,381 / monster 3,235 / NPC 422 / Pet 619 / Titan 264（capability-report.md）。
- 容器边界：7 个 PAK / 17,752 records 全量 parsed/hashed/extracted；包内重名 0、歧义冲突 0、尾残 0；**跨 PAK 同名 621 组按「包 + 名」限定身份**（`Reports/cross-pak-collisions.json`）。
- 一条源报告口径差异（登记不掩盖）：`capability-report.md:53` 把 AVI 记 decoded=1，而 `coverage.json` 基础层为 decoded 0 / partial 1；有效覆盖按像素/PCM 验收叠加后为 decoded。

### 2.2 引用闭包

| 指标 | 值 | 状态 |
| --- | --- | --- |
| SOURCE_RECORDS / PARSE_ERRORS | 1,759 / 0 | — |
| REFERENCES | 36,053：resolved 27,715 / missing 8,337 / ambiguous 0 / unsupported 1 | PARTIAL |
| UNIQUE_EDGES / DUPLICATE_GROUPS / CYCLIC_COMPONENTS | 8,636 / 1,058 / 0 | — |
| MTL_TEXTURES | discovered 111 / missing 65 / resolved 46 | 候选 DDS 65 observation |
| STM_REFERENCES | discovered 2,082 / missing 1,519 / resolved 562 / unsupported 1 | 候选 DDS 部分 resolved |
| HFL_REFERENCES | discovered 6,657 / missing 6,657 | 候选 DDS resolved 5,754 / missing 903 |
| MAP_CLOSURE | resolved 3,204/3,226 / missing 22 / NA 9 | PARTIAL |

> 含义：源数据本身**引用不闭合**。新客户端不得依赖「缺引用自动回退」；转换器必须把缺引用列为显式错误/跳过记录。

---

## 3. 格式参考（结构事实层）

> 详细布局以各格式专文为准；本节给新客户端/转换器所需的要点与档位。

### 3.1 PAK 容器（`verified`，容器层）

- 7 个 PAK 全部 parsed/Hashed；17,752 净载荷落盘验证；按包限定身份，**同名不合并**。
- 跨 PAK 同名 621 组：研究区按包保留身份；**运行时搜索顺序未证**，新客户端不复制该机制（见 §4 R3）。
- 出处：`Docs/recon/status-audit-2026-12-30.md` §1、`pak-index-validation.md`。

### 3.2 `.mod` 网格 + 蒙皮（`verified`，结构层；样本级逐字节）

- 结构（源码出处 `client_src\tw\4DyuchiGXGeometry\geom_obj.cpp` 等）：
  - `FILE_BASE_OBJECT_HEADER` 324 B：`NODE_TM` 184 B（含 `mat4`/`mat4Inverse` 各 64 B）、`dwParentObjectIndex`（+192，`0xFFFFFFFF` = 根）、`szObjName[128]`。
  - `FILE_MESH_HEADER` 48 B：顶点数、UV 数、扩展索引数、面组数、meshFlag 等。
  - `FILE_FACE_GROUP_HEADER` 28 B（7 个 DWORD）+ 面索引 u16×3×F（有面时）+ 可选 light UV。
  - `CPhysique`：每顶点影响数 `bBonesNum`（1–3 可变）；`BONE` 44 B（骨骼索引、f32 权重、offset×3）。
  - 法线在末尾（非 LIGHT_MAP 且 transformType≠ALIGN_VIEW 时）；权重放 `JOINTS_0/WEIGHTS_0` 时补齐到 4。
- 全量：5,107 `.mod`、27,630 mesh、147,825 bone、2,409,344 faces、2,253,434 vertices；parse_errors=0；Physique 1,052,323 次 bone 引用零失败。
- 未决：
  - `costume_wing_15.mod` 顶点 1313、2582 为 `bone_count=2`、`weights=[0.0,0.0]` 的零权重 strip（`blocked`，BLK-002）；其余指标 0 问题。
  - `(mesh_flag & 0xF) == 3` plane 分支全量 0 样本（`blocked`），布局 `12+100×plane_count` 未实测。
- 样本链：`w_face01.mod` 7,220 B（`a8d7d180…`）→ OBJ，trimesh 验证 PASS（127 v / 202 f / 127 uv / 127 n / 2 groups）；`.mod → glTF → SkeletalMesh` 链路在历史块 108_bird 上跑通（Interchange 路径）。
- 出处：`Docs/MOD-FORMAT-SOLVED.md`、`Docs/MOD-TO-UE-PIPELINE.md`、`Docs/recon/status-audit-2026-12-30.md` §7、`replica-ready-683-mod-export.md`。

### 3.3 `.anm` 动画（`verified`，结构层；帧率有源码/统计依据）

- 外层头：8 个小端 u32（version、ticks、first_frame、last_frame、speed、object_num、key_step、pointer）；**头长度不固定**（样本 206 B，含指针残留），实现须扫描首块 marker `0x0000F000`，不能假定 160 B。
- 块：8 B 头（marker + size）+ `FILE_MOTION_OBJECT_HEADER` 152 B + 关键帧 POS（20 B）→ ROT（24 B）→ SCALE（40 B）；`dwAnimatedMeshKeyNum` 存在。
- 全量：4,053 文件 / 236,993 块 / 10,640,560 条记录；结构 marker/size/trailing/truncated 全 0；8 个零关键帧文件（27 空块、0 记录）。
- 帧率：4800 ticks/s、160 ticks/frame → **30 fps**；`time_seconds = ticks / 4800.0`（由源码常量与跨 60 文件统计推导；作为转换约定可接受）。
- 未决：
  - `p_tigerbaby_07.anm`（87,008 B，`03e751c1…`）：`first=0xFFFFFFFF`（u32 4294967295）、`last=74`、45 块、3,496 条（position 1,064 / rotation 2,432）；u32 越界 3,496 / s32 越界 0；全语料唯一。**哨兵/裁剪语义 = `hypothesis_only`**；外层 reader 135 条指令内未见 `first_frame` 特判（窄结论 verified）。
  - 同名 basename 21 组 / 43 成员（20×2 + 1×3；SHA 全同 5 组、全异 15 组、混合 1 组 `titan_portal.anm`；18 组被引用）——运行时选中顺序未证。
- 样本链：`l807_07.anm` 25,120 B → glTF，Khronos Validator PASS（51 节点 / 1 动画 / 35 通道 / 735 关键帧 / 21 帧）。
- 出处：`Docs/ANM-FORMAT-SOLVED.md`、`Docs/recon/anm-full-structure-scan.md`、`anm-duplicate-basenames.md`、`replica-ready-685-anm-export.md`、`replica-ready-686-final-verdicts.md`。

### 3.4 `.chx` / `.chr` / `.mtl` / `.map`（文本/列表语法层）

| 格式 | 数量 | 状态 | 关键事实/未决 |
| --- | ---: | --- | --- |
| CHX | 1,207 | 1,119 decoded / 88 partial | 1,416 models；88 文件各 1 条声明不一致（87 model_count_mismatch：85×declared 1/parsed 3 + 2×declared 5/parsed 6，1 motions_count_mismatch）；48 个缺失 `.anm` 引用（57 occ/34 CHX/42 model/4 PAK）；成因与运行时影响未证 |
| CHR | 236 | 232 / 4 | |
| MTL | 108 | 108 / 0 | 固定布局 + 贴图引用语法；111 条引用中 65 缺失、46 resolved |
| MAP | 72 | 70 / 2（源语法异常） | 固定文本语法 |
| STM | 72 | 72 partial（结构解码 72） | 引用多数缺直接文件；`rotation_4` = axis + radian；固定 Executive 代码 row-vector `S*R*T` |
| HFL | 64 | 64 partial（`structure_decoded=64`） | `fFaceSize=100`、`facesPerTile=4`、`tile=400`；tile 低 14 位槽/高 2 位方向 |
| VCH / VCL | 64 / 73 | 仅 raw record 层 | VCL 4 B `0xAARRGGBB`（alpha=0xFF）；VCL 72/72 与 STM 顶点色字节匹配，1 orphan VCL |
| HFL 纹理表 | — | — | 0x82 条目（2 B 前缀 + 128 B 路径）；14,663 slots；直接引用 6,657 全缺，同 stem DDS 候选 5,754 resolved / 903 missing |

- 出处：`Docs/recon/status-audit-2026-12-30.md` §2–§5、`chx-missing-anm-refs.md`、`Docs/DATA-MAP.md` 等。

### 3.5 图像（DDS / TGA / TIF）

- 7,135 张图像全部严格容器 + 全部 RGBA8 像素面 decoded；35,773 面 Pillow 字节一致；RGBA 字节 2,620,834,216；errors=0。
- 引用：MTL 46/111、STM 562/2,082、HFL 0/6,657 直接贴图已解析；其余缺失或仅同 stem DDS 候选（候选不升级为身份）。
- 未证：透明度/颜色空间、平台压缩（BC1/BC3/BC7）、mip 链、运行时绑定；原型导入管线已落 UE 7,135 `UTexture2D`（`REPLICA-ASSETS.md`，仅原型隔离区）。
- 样本：`fx02.tga` 6,188 B → PNG，Pillow PASS（RGBA 32×64 单帧）。

### 3.6 音频与事件表

| 项 | 值 | 状态 |
| --- | --- | --- |
| WAV | 469（467 decoded + 2 源异常） | 全部 PCM 解码；2 条源异常（奇数 data 无 pad）排除 |
| MP3 | 12 | PCM canonical 69,162,525 samples，mpg123 波形最大差 2.358e-06 |
| SoundList.bin | 1,675 SNDIDX | 490 解析到 WAV/MP3，918 null，267 缺失 |
| BEFF `#SOUNDNUM` | 5,763 条引用 / 2,471 BEFF / 399 unique SNDIDX / 76 重复 | 全部命中 SoundList ID；`DT_SoundEvents` 5,763 行（`EV0000`..`EV5762`） |
| 口径差异 | 状态盘点表另有「5,844 个 `#SOUNDNUM`」 | **未查明差异**；以 LXJ-563 台账（5,763）为本规范引用值，5,844 仅作登记，待核 |

- **未证**：循环/音量/空间化/SoundClass、事件触发时机、实际可听播放；既有静音 `volume=0` 冒烟不构成语义证据。
- 出处：`Docs/AUDIO-EVENT-MAP.md`、`Docs/REPLICA-ASSETS.md`、`Docs/recon/status-audit-2026-12-30.md` §3。

### 3.7 特效与数据表

- BEFF 3,264 / BEFL 3 / BSAD 11 / BIN 424 固定容器层 decoded；CMHFile 编解码 3,702/3,702（BEFF 3,264 + BEFL 3 + UI bin 220 + BIN 424 + 含 35+65+110 类 15042016 载荷）。
- 数据表：424 BIN（含 110 个 Resource 表），列画像 1,073 列 / 137,413 行；table_schema 与 runtime_binding 仍 blocked。
- 未证：effect 时间轴/粒子/网格/材质语义、UI 窗口层级/事件/布局/字体渲染、表逐字段跨表语义与运行时加载规则。
- **结论**：这些是「数据存在与容器结构」事实；新客户端不复刻其运行时解释器，新管线使用自有的 DataAsset/DataTable 与原创数据。

### 3.8 视频与可执行模块

- `Intro.avi` 实为 MPEG-1 PS，20,238,336 B（720×540、1,747 帧、Layer II PCM）；decoded。播放/A-V 同步/循环未证。
- 客户端 37 个 PE（4 EXE + 30 DLL + 2 ASI + 1 DES）+ 7 Miles 驱动：仅 PE 结构层；主客户端 `MHClient-Connect.exe` 受 Themida/WinLicense 保护，`GameGuard.des` 为修改版 UPX；**无明文主客户端**，协议/网络 blocked（且不在本轮范围）。
- Flash：`FakeMessage`、`p_tigerbaby_07.anm` 属于研究区只读对象，本规范不得修改。

---

## 4. 行为参考规范（功能层的产品约定）

### 4.1 原则

1. **行为不是已证事实**：本规范没有任何原客户端运行时观察。凡涉及「原客户端会怎么做」，一律不写。
2. **新客户端定义自己的行为**：按产品目标（低成本、可替换、可发行）与 `Docs/PLAN.md` 的功能范围实现；行为差异不是缺陷，除非影响功能、性能、可用性或原型完整性（D28）。
3. **功能参考来自既有玩家可见流程/数值表与项目计划，不是逆向行为断言**；需要标注「参考（reference）」而非「一致（parity）」。
4. **转换器规则是「确定的工程选择」**：遇到歧义/缺失/异常数据，转换器 fail-closed，产出错误记录；不在运行时静默回退。

### 4.2 旧格式未决项在新客户端中的处置

| 编号 | 旧格式未决项 | 原档位 | 新客户端处置（本次设计决定） |
| --- | --- | --- | --- |
| O1 | ANM `first=0xFFFFFFFF` 哨兵/播放区间 | `hypothesis_only` | 转换器遇到 `first > last`（按有符号/无符号任一读法）即报错并跳过该文件，不重写源数据；新动画管线用自有时间轴（秒） |
| O2 | 零权重顶点 strip（BLK-002） | `blocked` | 转换器校验每顶点权重和与影响数；零权重 → 硬错误（可配置 owner 许可的显式修复规则，默认不修） |
| O3 | 同名 basename 的 PAK 搜索顺序 | 未证 | 新管线以**资源 ID/路径**为唯一身份，导入清单必须显式声明 chosen 条目；未声明同名 → 报错 |
| O4 | CHX 声明不一致 / 缺失 `.anm` 引用 | 存在性 `verified` | 转换器按「声明 vs 解析」差异逐条报告；缺引用 → 报错/跳过并计入清单；不做隐式回退 |
| O5 | `.mod` plane 分支 `(mesh_flag&0xF)==3` | `blocked`（全量 0 样本） | 转换器遇到即「不支持」错误；不猜测布局；新格式不携带该分支 |
| O6 | 通用消费端（加载/播放/渲染/蒙皮/材质/事件） | `not_started` | 新客户端不从旧格式加载；素材全部经新管线导入为 UE 原生资产；运行时语义由新客户端自身的原型验收确定（本轮不启动运行时测试） |

### 4.3 运行时验证状态（本轮冻结）

- 运行时验证方案（`Docs/recon/runtime-validation-plan-2026-12-30.md`）**已暂停**：D2 = A；D3–D5 未批准；T1–T6 冻结。
- 恢复条件：owner 另行放行复刻客户端离线运行时验证；如确需原客户端行为观察，须**单独提申请**并重新答复 D3–D5。
- 在此之前，任何文档/提交不得出现「运行时已验证」的新表述（已有的原型导入/加载记录按 `REPLICA-ASSETS.md` 原文保留其口径）。

### 4.4 保留的已有原型事实（复刻侧历史记录，不是原客户端语义）

- 原型期已落 `/Game/Replica/Textures` 7,135 张、`/Game/Replica/Audio` 467 条，另有 `DT_SoundList` 1,675 行 / `DT_SoundEvents` 5,763 行（`REPLICA-ASSETS.md`、`AUDIO-EVENT-MAP.md`）。
- 这些资产在**原型隔离区**（`/Game/Replica/**` 与 `/Characters/Replica/**`），Shipping 打包核对显示 `/LingXuJie/Content/Replica/` 0 条（LXJ-459 历史记录）。新管线**不得**把它们当作出厂素材；替换/移除另行立项。

---

## 5. 强制规则（Normative，可检查）

| 编号 | 规则 | 检查方式 |
| --- | --- | --- |
| R1 | 本规范任何结构事实必须带出处文档与档位；无出处不得写入正文 | 人工评审 |
| R2 | 行为语义项一律不写「已验证/与原客户端一致」；运行时行为未知保持原档位 | 人工评审 + `grep` 关键词审计 |
| R3 | 新客户端运行时不直接加载旧格式（`.pak/.mod/.anm/.chx/.chr/.mtl/.beff/.bin`） | 接入后以代码评审 + 静态 `grep`/导入清单检查 |
| R4 | 转换器 fail-closed：缺失引用、声明不一致、越界哨兵、零权重、未知分支 → 显式错误 + 清单，不静默回退 | 转换器自带校验报告（后续实装时） |
| R5 | 资产身份 = 显式 ID/路径 + 来源 SHA-256；同名不合并 | 资产清单/导入台账（后续实装时） |
| R6 | 原型原素材只进隔离原型区，发行清单不得含 `/Game/Replica/**` 与任何原作标识 | 打包内容核对（沿用 `check_package_freshness` / 包内容核对） |
| R7 | 不运行原客户端、不复制沙箱、不做副本内修改；不启动运行时测试（除非 owner 放行） | 流程审计；`Tools/audit_workflow.py` |
| R8 | 不改源数据/研究区；不关闭 `BLK-001`/`BLK-002`；不提升既有档位 | `git -C moxiang-study status`；`Docs/blockers.md` |
| R9 | 已装版 `C:\MoyoI\新墨香` 不得作为验证对象；固定源哈希为准 | 文档/流程审计 |
| R10 | 新增格式事实或修改本规范须走任务卡 + 工作提交 + handoff，并在 `NEXT-SESSION` 留节 | `Tools/preflight.py` |

---

## 6. 来源索引

| 主题 | 文档 |
| --- | --- |
| 盘点/档位/覆盖 | `Docs/recon/status-audit-2026-12-30.md`、`status-audit-table-2026-12-30.md` |
| 质检/只读卡 | `replica-ready-683-mod-export.md`、`replica-ready-684-tga-export.md`、`replica-ready-685-anm-export.md`、`replica-ready-686-final-verdicts.md` |
| 格式专文 | `Docs/MOD-FORMAT-SOLVED.md`、`Docs/ANM-FORMAT-SOLVED.md`、`Docs/MOD-TO-UE-PIPELINE.md`、`Docs/ANM-TO-ENGINE-PLAN.md` |
| 资产/音频 | `Docs/REPLICA-ASSETS.md`、`Docs/AUDIO-EVENT-MAP.md` |
| 地图/数据 | `Docs/DATA-MAP.md`、`Docs/MAP-*.md`、`Docs/AUTHORITATIVE-TABLES.md` |
| 决策/计划 | `Docs/DECISIONS.md`（D20/D28/D29）、`Docs/PLAN.md`、`Docs/AGENT...`（看仓库） |
| 运行时方案 | `Docs/recon/runtime-validation-plan-2026-12-30.md`（暂停） |

---

## 7. 维护

- 本规范是「参考」，不是待办清单。新客户端/新管线设计见配套两文。
- 每次新增格式/行为事实：先更新出处文档，再改本规范，并在任务卡写清改了什么；不得直接把 `hypothesis_only` 写成 `verified`。
- 本轮未运行任何运行时测试；未改研究区；`BLK-001`/`BLK-002` 保持 open。
