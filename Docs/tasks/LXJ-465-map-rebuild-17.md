# 任务卡：LXJ-465（map_rebuild · 17 号图数据侧）

> owner：`DeepSeek（实现）；研究侧（资料与验收口径）`；执行级别：`L2 核心`（新格式转换管线，涉引擎语义）。
> 状态：`done`（2026-12-15 数据侧完成：11 输入哈希 PASS、转换 PASS、读回/确定性 PASS；UE 导入/关卡重建不在本卡）。
> scope：`map_rebuild`；研究区基线：`607c9f4`；工程基线：`892da5d`。研究资料包只读：`C:\Users\tk\Desktop\moxiang-study`。
> 本卡是 `map_rebuild` 的 **17 号图（兰州）数据侧**：固定载荷解码 → 可复核数据账 + UE 可导入中间几何。
> **不导入 UE、不重建关卡**（下一卡）；不含其余 71 张图、Map 域 MOD/CHR 摆件导入、旧地图工具重构。
> 结果最多 5 行 + 指向 NEXT-SESSION 节号；完整证据写 NEXT-SESSION / `Docs/MAP-REBUILD-17.md`。

## 唯一目标

用研究区固定载荷 `extracted/Map/17.{stm,hfl,vch,vcl,map}`（只读、开工前哈希复核）在工程内重建
17 号图（兰州）的**数据账与 UE 可导入中间资产**（`Saved/ReplicaMap/17/`）：STM 1,563 个对象 /
89,013 顶点 / 64,743 面 / 105 材质槽，HFL 513×513 高度采样 / 65,536 格 / 70 纹理槽，
VCL 89,013 色、VCH 278,784 色，MAP 137 个 GX_OBJECT / 17 灯 / 32 区，全部与
`Reports/scene-semantics-records.jsonl`、`Reports/map-transform-objects.jsonl` 精确对账，两次运行字节相同。
**不得读取已不存在的旧研究中间文件**（`stm_exact/`、`maps/`、`terrain/`、`tables/`、`resources/`）；
**不声称材质/贴图身份绑定、不声称运行时行为**。

## 先读

- `Docs/workflow/current.json`、本卡。
- `Docs/MAP-RECONSTRUCTION-SOP.md`、`Docs/DATA-MAP.md`、`Docs/RECON-STATUS.md`、`Docs/SKILL-MAP-RECON.md`。
- 研究区 `Docs/REPLICATION-PACKAGE.md`「map_rebuild 前置条件」、`Docs/replica-manifest.json` 的
  `dispatch.ready` 中 `map_rebuild`；`Reports/scene-semantics.json`（STM/HFL/VCH/VCL 语义与计数）、
  `Reports/ghidra-scene-semantics.json`（MAP transform 的 row-vector S*R*T、axis+radian 指令证据）、
  `Reports/map-transform.json`。工程 `Docs/NEXT-SESSION.md` 486（研究区路径漂移：`audit_data.py` 已跑不动）、
  500（4AD 结论）。
- 现行地图工具**只读参照、本卡不修改**：`Tools/build_map_obj.py`、`Tools/build_moxiang_map.py`、
  `Tools/place_objects.py`、`Tools/bake_ground.py`、`Tools/audit_data.py`。

## 输入（只读；开工前逐项复核 SHA-256）

| 文件（相对研究区） | SHA-256 | 用途 |
| --- | --- | --- |
| `extracted/Map/17.stm` | `86b9a29a423b4bbce2a013e20660941014fcafb3fd2ee12d67c853105a383701` | 世界坐标静态网格：1,563 对象 / 89,013 顶点 / 64,743 面 / 105 材质 / collision 212,708 B |
| `extracted/Map/17.hfl` | `2cd9795b1d85715c1c68461b13347ab720c73793b12a41dc78d3cb07a415e5b8` | 513×513 高度场、512×512 面、256×256 tile 格（65,536）、70 纹理槽、tile 200 |
| `extracted/Map/17.vch` | `5c07a8b386b75aa44891183157dbb55e467a9b583ccfdbf94fcb02e52eb9172c` | HFL 顶点色 278,784 条（1,115,136 B，alpha=0xFF） |
| `extracted/Map/17.vcl` | `fe2909b151cb8e9d20f26bd63eca73bb8fb15198fd29a22c88e08cb4769ef282` | STM 顶点色 89,013 条（356,052 B，alpha=0xFF） |
| `extracted/Map/17.map` | `2f2a2ff8f092a9592696e6b906ca02bafc52801c8dff4318e6407c333f66cbfe` | GX_METADATA / GX_MAP / GX_OBJECT 137 / GX_LIGHT 17 / GX_TRIGGER 0 / GX_ZONE 32 |
| `Reports/scene-semantics.json` | `df570fa716638c024296bc08268d33407adbbd1edc92523f925ed7eb7e12e3d4` | STM/HFL/VCH/VCL 语义与全量计数 |
| `Reports/scene-semantics-records.jsonl` | `d4aecf6840beb71d33fae23f997b6a9139e85e4b79f457e2bbd58760c10d980c` | 136 条逐文件账（含 `17.stm` / `17.hfl` 两行） |
| `Reports/map-transform.json` | `3adbf962bf29f3a56a656f19880cd28c71e251606b85ddf8b9491fded9f93581` | MAP transform 判定与全量计数（72 图 / 3,091 对象） |
| `Reports/map-transform-objects.jsonl` | `3e33f0cb26648291e5dc34fbb37f7328e678bf6dee5a48e3e7a1b1af4ef3097f` | 3,091 条 GX_OBJECT 账（17 号图 137 条） |
| `Reports/ghidra-scene-semantics.json` | `dc20bda2082d5fd487fc2250d11e022c6c7bb63e1bbb6db36062c5fbfe7723d8` | 固定 Executive 变换代码证据（S*R*T、axis+radian） |
| `Docs/replica-manifest.json` | `96bfea439d824d8282a3c02e31589dc0c439aa708f0b9696b29b5131a39c6a4a` | 派工门禁 `map_rebuild`（ready，338 records） |

- **起草时的实测事实**（研究区内容，实现时必须复算）：17.stm 对象索引/顶点/面/材质数、hfl 的 513×513 高度采样、
  65,536 cell（high 2 位方向 0:48,709 / 1:5,207 / 2:5,815 / 3:5,805）、70 纹理槽、VCL 89,013 色、VCH 278,784 色；
  17.map 的 GX_OBJECT 137 行里 16 个唯一名称：121 条植被/物件 + 10 `fire.chr` + 2 `titan_smoke.chr` + 4 个
  `Map_17_*`（位置在数据里全为 0）；`17.lm` 为空（0 B）、`17.am2` 为 28 B（aux 语义未解码，只记账不消费）。
- **STM 顶点是文件里的世界坐标**（起草时按研究 `scene_semantics.py` 同口径走查 17.stm 实测：对象 0
  bbox x[11835.2,12489.7] y[3953.7,4504.6] z[8296.0,9461.4]；对象 1562 bbox x[34605.0,49129.8]
  y[3186.9,9894.2] z[145.0,20921.6]）。**不要再给 STM 对象套 GX_OBJECT 变换**；映射只用于 `.map` 的
  GX_OBJECT 摆放。⚠️ 实现时用同一 walk 复算并在数据表登记。
- 旧研究区已没有 `stm_exact/`、`maps/`、`terrain/`、`tables/`、`resources/`（`Docs/NEXT-SESSION.md` 486），
  旧 `Tools/audit_data.py` 因此失败；**本卡不读它们，也不修旧 audit（另卡）**。

## 官方 UE 机制三问（实现前必须按官方做）

1. **官方机制是什么**：本卡不新增 UE 运行时功能，产物是数据账 + glTF 2.0 中间资产；下一卡用官方
   **Interchange** 导入（LXJ-464 已实测的官方路线）。本卡不调用引擎、不开编辑器。
2. **官方叫什么 / 源码位置**：`UInterchangeManager`（Interchange 运行时入口，LXJ-464 记录在
   `Docs/tasks/LXJ-464-character-model-import.md`）；MAP transform 是原客户端固定 Executive 的语义，
   证据在 `Reports/ghidra-scene-semantics.json`（row-vector S*R*T、axis+radian），不是 UE 文档概念。
3. **与现在差在哪**：旧地图管线读旧研究中间文件（已消失）；本卡直接读固定载荷、输出可被官方 Interchange
   识别的 glTF 与逐项数据账。**不按旧管线“能跑就行”的输入路径继续；也不把研究区 partial 的绑定升级成身份。**

## 允许修改

- 新增 `Tools/replica_map_convert.py`（需要辅助模块也放 `Tools/`，名字自定并在结果登记）。
- 新增 `Docs/MAP-REBUILD-17.md`（数据表：输入/哈希/计数/中间产物/复现命令/盲区）。
- `Docs/SKILL-MAP-RECON.md`（按 AGENTS §14 把固定载荷新管线与旧路径失效写明）。
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`（交接）。
- 生成物写入 `Saved/ReplicaMap/17/**`（不入 git）。

## 禁止

- 不修改 `Tools/build_map_obj.py`、`Tools/build_moxiang_map.py`、`Tools/place_objects.py`、
  `Tools/bake_ground.py`、`Tools/audit_data.py`、`Source/`、`Content/`、`Config/`、`Assets/`、
  `Content/Maps/LingXuJie.umap`。
- 不读/不依赖旧研究中间文件；不猜缺失数据；不把手改研究区；不把同 stem DDS 候选或贴图名升级为绑定。
- 不导入 UE、不开关编辑器、不跑 PIE/MCP、不声称渲染/运行时/碰撞实际效果。
- 不顺手做其余 71 张图、19 号图、Map 域 MOD/CHR 摆件、材质/贴图绑定、旧 audit_data 迁移。
- 同一问题两轮没有新证据就停，写卡点报告；不用改阈值/删检查/非官方绕路掩盖。

## 执行步骤

1. `--verify-inputs`：逐项复核上表 11 个 SHA-256；任一不符就停，不继续转换。
2. 写解码器：STM 对象 walk（base 324 + child indices + 48 字节 mesh 头 + 顶点/UV/ext/面组/physique/法线、
   collision blob + 4 字节零 trailer），HFL 头/高度/纹表/cell 表，VCH/VCL 4 字节色，MAP 文本 137 GX_OBJECT
   与灯/区段；**任一计数与 `scene-semantics-records.jsonl` 的 17 行不符就停**。
3. 输出中间资产（glTF 2.0，官方 Interchange 可读）：STM 几何按材质槽合桶（槽号 0..104，不解析贴图身份），
   HFL 高度场 513×513（512×512 格 × 2 三角 = 524,288 三角）与 tile/cell/纹理槽表，VCL/VCH 顶点色，
   MAP 137 个摆放的 S*R*T 变换账（只用 `.map`，不给 STM 套）。产物映射写进 `Saved/ReplicaMap/17/` 的账。
4. `--verify`：重新读回中间产物，对账计数/包围盒/索引范围/顶点色 alpha=FF/变换字段/确定性
   （同一输入两次生成全部文件 SHA-256 相同）。
5. 写 `Docs/MAP-REBUILD-17.md`、同步 `Docs/SKILL-MAP-RECON.md`；按 `Docs/tasks/TEMPLATE.md` 收尾交接
   （`py Tools/handoff.py --spec ...`）。

## 验收命令与期望（已执行，2026-12-15）

```powershell
py Tools\replica_map_convert.py --verify-inputs
# INPUT_HASH_MISMATCH: 0 / INPUTS: PASS

py Tools\replica_map_convert.py --convert
# STM_OBJECTS: 1563 / STM_VERTICES: 89013 / STM_FACES: 64743 / STM_MATERIALS: 105 / STM_COLLISION_BYTES: 212708
# HFL_SAMPLES: 513x513 / HFL_FACES: 512x512 / HFL_CELLS: 65536 / HFL_TEXTURES: 70
# VCL_COLORS: 89013 / VCH_COLORS: 278784
# GX_OBJECTS: 137 / GX_LIGHTS: 17 / GX_TRIGGERS: 0 / GX_ZONES: 32
# TERRAIN_TRIANGLES: 524288
# CONVERT: PASS

py Tools\replica_map_convert.py --verify
# STM_FACES_INDEX_OOB: 0 / VCL_ALPHA_NOT_FF: 0 / STM_VERTEX_COLOR_MISMATCH: 0
# OBJECT_BBOX_OUT_OF_WORLD: 0 / RERUN_CHANGED: 0 / LEDGER_SHA256: 509c5f3fbcb2e9af64eb005e9fb790047523797cd1f6ba890747562786953f21
# MAP_CONVERT_VERIFY: PASS
```

`RERUN_CHANGED: 0` 的判据：同一命令连续两次生成的 `Saved/ReplicaMap/17/**` 逐文件 SHA-256 不变。

## 覆盖范围与盲区

- 覆盖：17 号图 11 个输入的哈希；STM/HFL/VCH/VCL/MAP 的逐项计数与研究对象账一致；中间资产读回后
  几何/索引/顶点色/变换的计数与范围；两次运行字节确定性；不读旧研究中间文件。
- 盲区：不覆盖 UE 导入结果、关卡搭建、画面与运行；不覆盖材质/贴图身份（STM 材质名、HFL 纹理槽只记录，
  同 stem DDS 候选不升级）；不覆盖 4 个 `Map_17_*` 运行时散布（数据坐标全 0）；VCH 可选 +0x9c 处理器未知；
  LM/AM2/TTB/BMHM/LFG/OFG/PAL/TST 等 aux 语义不消费；不覆盖 Map 域 MOD/CHR 摆件、其余 71 张图、19 号图；
  `py Tools/audit_data.py` 仍因旧研究路径缺失失败（已知基线，不是本卡引入）。

## 本卡不做什么（以及为什么）

- **UE 导入 / 关卡重建**：先证明数据侧可直接复现并对上研究账，再开导入卡；避免把旧中间文件问题和
  UE 导入问题混在一起定位。
- **其余 71 张图 / 19 号图**：本卡只服务 PLAN 的兰州垂直切片第一步；通用性验证用 17 的数据形状，
  其他地图另卡或在导入卡扩展。
- **Map 域 MOD/CHR 摆件**：它们的模型转换/导入不在 `map_rebuild` 的 338 条记录里；本卡只记录 137 个
  摆放变换，不导入任何模型。
- **旧 `build_map_obj.py` / `audit_data.py` 迁移**：依赖已不存在的旧研究中间文件，留到导入卡或迁移卡统一处理。

## 止损

同一问题两轮没有新证据就停止，写卡点报告（做了什么／证据／怀疑原因 A/B/C）；不得用改阈值、删检查、
把候选绑定当身份、或在工程里重新逆向研究区未解码字段来掩盖。研究侧缺口（如 STM 字段未解码、aux 语义）只能
写回研究区证据，不得在工程里猜。

## 交接

- 完成后：把结果写进 `Docs/NEXT-SESSION.md` 新节（正文先写文件），再一条命令交接：
  `py Tools/handoff.py --spec Saved/scratch/handoff.json`。
- 收尾还要：`bash Tools/log_scan.sh`（期望 `RESULT: 0`）、`py Tools/preflight.py`（期望 `PREFLIGHT: ready`）、
  `bash Tools/audit_tooling.sh`（期望 `RESULT: clean`）；`py Tools/audit_data.py` 旧路径失败要如实记录。
- 只返回：提交、修改文件、验收 PASS/FAIL、偏差与风险（≤15 行）。

## 结果（≤5 行）

- 提交：本块工作提交（`Tools/replica_map_convert.py` + `Docs/MAP-REBUILD-17.md`；SHA 见 NEXT-SESSION 507）；验收：`INPUTS: PASS / CONVERT: PASS / MAP_CONVERT_VERIFY: PASS`；偏差与风险：未做 UE 导入/关卡重建；STM group[1]/324 字节头未知字段不消费；VCL/VCH 顺序按对象/顶点约定；`audit_data.py` 旧路径仍失败。
- 完整证据：`Docs/NEXT-SESSION.md` 第 507 节 / `Docs/MAP-REBUILD-17.md`（`RERUN_CHANGED: 0`、`LEDGER_SHA256: 509c5f3f...`）
