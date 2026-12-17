# 角色原作字段提取清单（执行端）

> **用途**：把角色复刻需要的原作数据按固定字段、固定证据、固定冲突口径提取出来，供后续“可计算目标”和自动验收使用。
> **边界**：这是只读数据清单，不是角色资产修改任务，也不是视觉验收通过证明。
> **状态**：模板已建立，尚未执行全量提取（2026-12-02）。
> **配套文件**：[偏差账模板](templates/CHARACTER-DEVIATION-LEDGER.template.json)；角色规律矩阵见 [CHARACTER-RENDERING-PIPELINE.md](CHARACTER-RENDERING-PIPELINE.md#L252-L370)。

---

## 0. 开工硬约束

1. 研究区 `C:\Users\tk\Desktop\moxiang-study` **只读**；不得修改、移动、重命名其中任何文件。
2. 本任务**不修改** UE 资产、glTF、材质、关卡、导出器或验收阈值。
3. 不得用截图、当前 UE 结果或当前 glTF 反推原作字段；原作字段只从国服数据和客户端源码取。
4. 不得用“看起来合理”补值。缺失写 `MISSING`，无法解析写 `UNPARSED`，冲突写 `CONFLICT`，未知写 `UNKNOWN`。
5. 不得把冲突值静默合并成一个数。**冲突必须原样进入 `conflicts.md`，由 Kimi 决定口径。**
6. 每一条记录必须带来源路径、定位（行号/偏移）、文件 SHA-256 和原始值。
7. 输出只写到 `Saved/CharacterExtraction/<run_id>/`；模板与说明写在 `Docs/`。
8. 动手前跑 `py Tools/preflight.py`，期望 `PREFLIGHT: ready`。不是 `ready` 就不开新提取。

---

## 1. 已核实来源与必须保留的冲突

### 1.1 权威顺序

```text
国服客户端文件 / 客户端 DLL
  > 研究区已解码表（保留原始定位）
  > 研究区说明文档（只解释字段与机制）
  > 工程当前实现（只用于对账，不作为原作）
```

### 1.2 本轮已核对的样例

| 来源 | 本轮核对结果 | 结论 |
| --- | --- | --- |
| `tables/Resource_ItemList.bin.csv` | 61 列，表头是 `id,name,col2..col60`，没有语义列名 | 必须按位置提取，并保留原始表头 |
| 物品 `24250` | `col3=152`、`col30=2`、`col32=152` | 衣装；`col3` 与 `col32` 相同 |
| 物品 `28250` | `col3=210`、`col30=3`、`col32=210` | 鞋；`col3` 与 `col32` 相同 |
| 物品 `36300` | `col3=2160`、`col30=0`、`col32=679` | **套装冲突样例**：`col3` 越界，`col32=679` 才可解析；不得全局硬编码 `col3` |
| `final_decoded/.../ModList_M.bin.txt` | 第 1 行 `man.chx`、第 2 行 `954`、随后 954 个模型名；索引 0 = `11000.mod` | 这是当前可读的 954 条口径 |
| `tables/Resource_Client_ModList_M.bin.csv` | 声明 954，但仅前 953 项与解码文本逐值一致；第 954 个模型名也带垃圾字节，之后还有一行脏数据 | 只能作交叉证据；严格回退必须拒绝损坏项，不能当完整权威源 |
| `character_inventory.py` 当前输出 | 修复后实测 `ModList entries: 954` | 旧 478 是大小写敏感 `.mod$` 的小写条目数；现改为按客户端声明数严格读取 |
| `character_options.py --check` | 本轮实测 `32/32 parts resolved; PASS` | 只证明 32 个头发/脸型选项解析到存在的文件，不证明其他规律 |
| `man.chx` | 5 个基础 MOD，无衣服 | 衣服来自装备，不得从基础部件表推 |

### 1.3 不得再犯的字段误判

| 误判 | 正确做法 |
| --- | --- |
| 把物品表 `col3` 固定当 `Part3DModelNum` | 国服 2025 固定使用 `col32`；`col3` 仅作对账，禁止回退 |
| 把 `ModList` 第 0 行当第 0 个模型 | 先识别 `man.chx` 前导，再读声明计数；模型索引 0 = 第一条资源名 |
| 用行号减 3 算模型下标 | 以客户端数组下标为准，禁止心算位移 |
| 把 478 当权威条目数 | 客户端声明为 954；478 只是旧工具的小写 `.mod` 匹配数，问题已修复并有门禁 |
| 把 `.chx` 的 `M_` 正则命中数当部件数 | 只使用专项解析的 `MOD_FILE_NUM` 与 `MOD_FILE_NAME` |
| 把 `.anm` 文件名当动作语义 | 记录文件名、内部对象名和声明计数，三者分别落表 |

---

## 2. 输出契约

### 2.1 目录

```text
Saved/CharacterExtraction/<run_id>/
  manifest.json          # 运行元数据、源文件哈希、数量、状态
  records.jsonl          # 每个字段/对象一条记录，UTF-8，一行一个 JSON
  conflicts.md           # 所有 MISSING/CONFLICT/UNKNOWN 的定位与两种以上候选
  report.md              # 人读摘要：数量、通过项、冲突、盲区、下一步
```

`run_id` 使用 `YYYYMMDD-HHMMSS`。输出不写入 `Assets/`，不提交二进制提取物。

### 2.2 `manifest.json` 最小字段

```json
{
  "schema_version": "1.0",
  "run_id": "20261202-000000",
  "generated_at": "2026-12-02T00:00:00+08:00",
  "source_root": "C:/Users/tk/Desktop/moxiang-study",
  "project_root": "C:/Users/tk/Desktop/lingxujie",
  "preflight": "ready",
  "git_commit": "<project HEAD>",
  "files": [
    {
      "path": "tables/Resource_ItemList.bin.csv",
      "sha256": "<64 hex>",
      "bytes": 0,
      "record_count": 0
    }
  ],
  "counts": {},
  "conflicts": [],
  "status": "OK"
}
```

`status` 只能是 `OK`、`CONFLICT`、`FAILED`。有未解决冲突时不得写 `OK`。

### 2.3 `records.jsonl` 公共信封

每条记录至少包含：

| 字段 | 类型 | 规则 |
| --- | --- | --- |
| `record_id` | string | 稳定 ID，如 `ITEM:24250`、`MOD:m_hair03:OBJ:12` |
| `record_type` | string | 见各数据集 |
| `source_path` | string | 相对 `source_root`，正斜杠 |
| `source_sha256` | string | 文件哈希，不是记录哈希 |
| `locator` | string | `line:7843`、`offset:0x...`、`json:path` 三者之一 |
| `raw` | object/string | 原文或原始数值，不加工 |
| `normalized` | object/string | 解析后的类型值；解析失败填 `null` |
| `status` | string | `OK` / `MISSING` / `CONFLICT` / `UNKNOWN` / `UNPARSED` |
| `notes` | string | 说明为什么这样判定；不得为空字符串 |

---

## 3. 数据集与字段

### E01 `man.chx`：基础角色声明

**来源**：`resources/chx/man.chx`。使用专项解析，不用通用正则代替。

**必须提取**

| 字段 | 说明 |
| --- | --- |
| `declared_mod_count` | `MOD_FILE_NUM`，期望 5 |
| `part_ordinal` | 0..4 |
| `raw_mod_name` | 原始大小写和扩展名 |
| `normalized_mod` | 去路径、去扩展名后的模型名 |
| `part_kind` | hair / face / body / hand / shoes |
| `file_exists` | 在 `resources/mod` 是否存在 |
| `declared_motion_count` | `MOTION_NUM` |
| `readable_motion_count` | 能独立解析的动作条数；不能读就 `null` |
| `parser` | 解析器名称与版本 |
| `source_offset` | 关键字段的字节偏移 |

**门禁**

- 声明 5、读出 5、五个文件存在；
- 名称顺序与 `man.chx` 原文一致；
- 不出现衣服；
- `declared_motion_count` 与 `readable_motion_count` 不一致时，写 `CONFLICT`，不得取小值冒充。

### E02 创建界面选项（固定客户端 `Resource/Client/CharMake_SelectOption.bin` → `Assets/UI/char_make/char_make_options.tsv`）

**来源**：固定客户端 `Resource/Client/CharMake_SelectOption.bin`（CMHFile `version=20151167 type=42 payload=712
base=20150413 aes-256-ecb`，sha256 `9e81996a1ae4623cfb1e776c34d3a79d80636c663b55e1bdb643254a423268bf`，GBK）。
旧 `tables/char_make_options.csv` 已随研究区重建（2026-12-10）消失；新快照由 `Tools/prepare_char_make_options.py` 生成。

**必须提取**（TSV 列：`static_id, index, label, value, helper`）

| 字段 | 说明 |
| --- | --- |
| `static_id` | `CMID_ManHairType` 等（客户端控件 id） |
| `index` | 界面 1 基序号 |
| `label` | 原始标签（**按固定客户端原样**；发型/脸型自带 1 基尾号，如 `啡色短发1`、`鹰眼1`） |
| `value` | 客户端 `dwData` |
| `helper` | 客户端 `dwHelperData`（武器 2/4/3/5/6/7，助手提示 id；其余 0） |

**门禁**

- 8 组 42 项：性别 2、男女发型各 8、男女脸型各 8、衣服 1、鞋 1、武器 6；`py Tools/prepare_char_make_options.py` 自检。
- 头发/脸型：`value == index - 1`；任何一条不成立标 `CONFLICT`。
- 衣服/鞋的值是物品 id，不得当成 `ModList` 下标。
- 武器只记录物品 id，不自行推断文件名。
- `character_options.py` 仍依赖研究区的 HairList/FaceList/ANM 解码文本，不在当前包内（`SOURCE_UNAVAILABLE`，NEXT-SESSION 444），其 `--check` 本块未改也未跑。

### E03 客户端选择列表

**来源**

- `final_decoded/ui_and_config/Resource_Client/HairList_M.bin.txt`
- `HairList_W.bin.txt`
- `FaceList_M.bin.txt`
- `FaceList_W.bin.txt`

如发现原始 `.bin` 与解码文本不一致，原样记录两个来源，不覆盖。

**必须提取**

| 字段 | 说明 |
| --- | --- |
| `list_role` | `HairList_M` 等 |
| `declared_count` | 第一行声明数 |
| `ordinal_zero` | 0 基序号 |
| `raw_name` | 原始大小写 |
| `normalized_mod` | 去扩展名后的名字 |
| `file_exists` | 源文件存在性 |
| `used_by_category` | 是否被创建选项引用 |
| `used_by_ui_index` | 对应的 1 基界面序号 |

**门禁**

- 声明数 = 实际条目数；
- 8 项发型、8 项脸型逐项存在；
- 6～8 发型必须是 `M_Hair_11/12/13` 这一组客户端条目，不能按 `value+1` 推；
- 女性脸型必须来自 `FaceList_W`；
- 任何重复、空行、大小写冲突都单列。

### E04 物品表与模型映射

**来源**：`tables/Resource_ItemList.bin.csv`。这是 61 列宽表，当前表头无语义。

**必须提取**

| 字段 | 说明 |
| --- | --- |
| `item_id` | 第 0 列 |
| `display_name_raw` | 第 1 列原文 |
| `part3d_type_col30` | 第 30 列原始值 |
| `legacy_col3` | 第 3 列原始值，仅作历史对账 |
| `model_num_col32` | 第 32 列原始值；**国服 2025 的权威模型下标** |
| `candidate_model_num` | 等于 `model_num_col32`；解析失败填 `null` |
| `candidate_rule` | 固定 `cn2025-col32`；失败填 `unresolved` |
| `modlist_source` | 使用的 `ModList_M/W` 路径 |
| `modlist_index` | 实际数组下标，必须等于 `col32` |
| `model_name` | 列表取出的模型名 |
| `model_exists` | `resources/mod` 或 pak 清单中是否存在 |
| `texture_refs` | 行内声明的贴图或模型材质块声明的贴图 |
| `mapping_status` | `OK` / `MISSING` / `CONFLICT` / `UNKNOWN` |

**已定判定规则（2026-12-02，DECISIONS D27）**

1. `col32` 是唯一模型下标来源；`col3`、`col31` 都不得作为回退；
2. `col32` 必须是整数并落在客户端 `ModList` 范围内，否则记 `CONFLICT` 并停止该物品；
3. `col3` 仍须提取用于回归对账，但二者不同不构成“二选一”；
4. 当前样例 `36300` 必须输出 `legacy_col3=2160`、`model_num_col32=679`、`candidate_rule=cn2025-col32`；
5. 全量门禁：`py Tools/character_source_schema.py --check`，期望 `CHARACTER_SOURCE_SCHEMA: PASS`。

**门禁**

- `Part3DType=0/1/2/3/6/8/9` 且 `col32>0` 的外观行全量扫描，不只取前 40 行；当前应为 11,819 行；
- 每个 `OK` 必须有模型名和存在性证据；
- 当前 11,819 行必须全部在 ModList 范围内；任何越界都失败；
- `col3` 与 `col32` 当前有 4,223 条不同，只作旧口径回归证据，不允许改成 `col3`；
- ModList 分母来自客户端声明数，当前男女各 954；不得使用正则匹配数。

### E05 `ModList_M/W`：模型清单

**来源候选**

1. `final_decoded/ui_and_config/Resource_Client/ModList_M.bin.txt`
2. 同目录 `ModList_W.bin.txt`
3. `installer_cn2025_full/Resource/Client/ModList_M/W.bin`
4. `tables/Resource_Client_ModList_M/W.bin.csv`（交叉核对，不作为唯一真源）

**必须提取**

| 字段 | 说明 |
| --- | --- |
| `source_kind` | decoded / raw-bin / csv |
| `preamble_tokens` | `man.chx` / `woman.chx` 等前导 |
| `declared_count` | 客户端声明数 |
| `entry_count` | 实际模型条目数 |
| `zero_index` | 0 基模型下标 |
| `model_name` | 原始模型名 |
| `normalized_mod` | 去扩展名后的名字 |
| `file_exists` | 是否在资源目录或 pak 清单中 |
| `duplicate_of` | 重复项指向的序号；无则 `null` |

**门禁**

- 先跳 `man.chx`/`woman.chx` 前导，再读声明计数；
- 声明 954 时，逐项核对 954 个模型名；不按总行数代替；
- CSV 的第 954 项及后续行含污染：只允许用前 953 项做交叉核对；严格读取遇到控制字符必须报错，不能删掉一项后冒充 954；
- `tables/modlist_M.csv` 的 921 条旧口径只作历史对照，不覆盖权威源；
- 旧工具输出 `478` 的根因是大小写敏感 `.mod$` 正则；现以 954 为回归基线，同时核对 `.mod`=883、`.chx`=39、`.chr`=16、无扩展名=16。

### E06 `.mod`：网格、骨骼、权重、挂载

**来源**：`resources/mod/*.mod`。优先复用 `Tools/mod_inspect.py`；缺字段必须补抽取器，不手抄。

**对象级字段**

| 字段 | 说明 |
| --- | --- |
| `object_index` | 基类头索引 |
| `object_name` | 对象/骨骼名 |
| `parent_index` | 父对象索引 |
| `node_matrix_raw` | 原始 `NODE_TM.mat4` |
| `node_inverse_raw` | 原始 `mat4Inverse` |
| `node_pos/rot/scale` | 从 `NODE_TM` 解出的值 |
| `mesh_flag` | `SOLID` / `NOT_SOLID` / `ALIGN_VIEW` / `ILLUSION` |
| `vertex_count` | `dwVertexNum` |
| `uv_count` | `dwTexVertexNum` |
| `face_group_count` | `dwFaceGroupNum` |
| `face_index_count` | 面组索引总数 |
| `material_index` | 面组材质下标 |
| `material_name` | 材质/贴图名 |
| `material_flags` | 双面、Alpha 等源标志 |
| `texture_names` | 材质块声明的贴图 |
| `physique_header` | 顶点数、总骨数、分配骨数 |
| `vertex_influence_count` | 每个顶点的影响数分布 |
| `bone_index` | 每根影响骨的索引 |
| `weight` | 每根影响骨的权重 |
| `offset_position` | `v3Offset` |
| `offset_normal` | `v3NormalOffset` |
| `offset_tangent` | `v3TangentOffset` |
| `tail_bytes` | 容器走完后的剩余字节 |

**门禁**

- 容器块走完 `tail_bytes == 0`；非 0 即 `FAILED`；
- 顶点、UV、面组、影响记录数量与声明一致；
- 权重在 `[0,1]`，权重和与 1 的偏差逐项记录；
- 骨骼索引在合法范围；
- 法线长度、法线朝内比例单列；
- 普通 `position` 不得替代 `BONE.v3Offset` 的运行时位置结论；
- 骨骼集合不同的装备按**名称**对齐，不按局部下标硬套。

### E07 `.anm`：动作、帧率、骨骼轨道

**来源**：`resources/anm/*.anm`。优先复用 `Tools/parse_anm_motion.py`。

**必须提取**

| 字段 | 说明 |
| --- | --- |
| `first_block_offset` | 扫描得到的首块偏移，不假设固定 160 |
| `block_count` | 动作对象块数 |
| `object_index` | 块头中的索引 |
| `object_name` | 块内骨骼/对象名 |
| `pos_key_count` | 位移键数 |
| `rot_key_count` | 旋转键数 |
| `scale_key_count` | 缩放键数 |
| `motion_flag` | 原始动作标志 |
| `ticks` | 每个关键帧的原始 ticks |
| `frame` | 原始帧号 |
| `time_seconds` | `ticks / 4800.0` |
| `residual_bytes` | 动作块之后剩余的尾部字节 |

**门禁**

- 块头大小与 `152 + 20*pos + 24*rot + 40*scale` 完全相等；
- 三个数组顺序必须是 POS → ROT → SCALE；
- `ticks/frame` 关系与 30 fps 一致；异常样本单列；
- 4,056 条动作不要求本轮全量导入，但抽样要覆盖不同命名族；
- 文件名不是语义名，必须同时记录内部对象名；
- `.anm` 的尾部资源引用允许存在，不能把 `tail != 0` 直接判坏。

### E08 材质与渲染状态

**来源**：`.mod` 材质块、`.mtl`、客户端源码常量。

**必须提取**

| 字段 | 说明 |
| --- | --- |
| `material_name` | 原名 |
| `mat_flags` | 原始 flags，如 `0x101` |
| `two_sided` | 是否 `MATERIAL_TYPE_2SIDE` |
| `alpha_mode` | opaque / masked / blend / unknown |
| `alpha_ref` | 源 alpha 阈值；没有则 `null` |
| `shine_strength` | 源高光强度 |
| `diffuse_texture` | 漫反射贴图名 |
| `opacity_texture` | 透明度贴图名；没有则 `null` |
| `color_raw` | 源颜色 |
| `bright_raw` | 源亮度 |
| `source_line` | 源码/材质块定位 |

**门禁**

- 不得从“看起来像”反推双面或透明；
- 原客户端没有 PBR 法线/粗糙度/金属度，不得虚构这些通道；
- 双面、Masked、阈值必须和源 flags 逐项对上；
- 脸与头发是不同提交对象，必须分别记录，不能合并后假定排序相同；
- 环境光、排序、面组提交顺序属于运行时字段，若本轮不提取，必须在 `report.md` 明确标 `NOT_EXTRACTED`。

### E09 贴图

**必须提取**

| 字段 | 说明 |
| --- | --- |
| `texture_name` | 源名 |
| `source_path` | 实际文件路径 |
| `extension` | dds / tga / tif 等 |
| `width/height` | 像素尺寸 |
| `channels` | 通道数 |
| `alpha_min/max` | Alpha 范围 |
| `alpha_cut_fraction` | 透明像素比例 |
| `has_hard_cutout` | 是否存在需要 Masked 的硬边 |
| `color_space_candidate` | sRGB / linear / unknown |
| `used_by_materials` | 引用它的材质槽 |
| `uv_locator` | 源 UV 与贴图裁切区域 |

**门禁**

- 尺寸、通道、Alpha 统计必须来自源文件，不用 UE 导入后的近似值；
- 透明/不透明分类与实际像素统计一致；
- 找不到贴图写 `MISSING`，不拿同名近似文件替代；
- UV 验证必须走“最终顶点 UV → 最终贴图 texel”，不能只看图正不正。

### R01 运行时字段（本轮可不全量，但必须列明）

这些不是 CSV 字段，而是后续渲染对账需要的源证据：

- 脸挂载骨：`Bip01 Head`；
- 头发选择链和 `ChangePart` 调用；
- 网格类型：动态 VL / VLS / PL；
- 面组排序键与 Alpha 排序；
- 光源/环境光常量；
- 脸和头发各自入队、各自绘制。

本轮如果未提取，`report.md` 写 `NOT_EXTRACTED`，不得写成“已验证”。

---

## 4. 执行顺序

### P0：源文件清单与哈希

1. 列出所有输入文件；
2. 记录大小、SHA-256、编码；
3. 建立 `manifest.json`；
4. 先不解析业务字段。

### P1：选择与列表（低风险，先闭环）

1. `man.chx`；
2. `Resource/Client/CharMake_SelectOption.bin`（→ `Assets/UI/char_make/char_make_options.tsv`）；
3. `HairList_M/W`、`FaceList_M/W`；
4. 跑 `character_options.py --check`，期望 32/32 PASS。

### P2：物品表与 ModList 冲突审计

1. 全量读取物品表；
2. 同时落 `col3` 与 `col32`；
3. 逐项解析候选下标；
4. 生成 `conflicts.md`；
5. 在冲突解决前，不进入装备批量复刻。

### P3：MOD / ANM 样本

1. 先用已知四样本验证 `.mod` 布局；
2. 再抽 3 类角色部件（身体、头发、脸）和 2 个装备样本；
3. 每个样本至少覆盖对象、网格、面组、材质、骨骼、权重、tail；
4. ANM 抽 `stand_default` 和其他命名族各一条；
5. 所有解析器输出都进 `records.jsonl`。

### P4：报告与交接

1. 汇总每个数据集的 `OK/MISSING/CONFLICT/UNKNOWN` 数量；
2. 每个冲突写两种以上候选和判定所需证据；
3. 写覆盖范围与盲区；
4. 交 Kimi 审核，不自行改角色资产。

---

## 5. 停止条件

出现任一条，停止当前数据集，写报告，不继续猜：

1. 权威源路径不存在或哈希不稳定；
2. 声明数与实际数不一致；
3. 同一字段有两种都合法但不同的值；
4. `.mod` 容器 `tail != 0`；
5. `.anm` 块大小与声明键数不闭合；
6. 物品候选下标无法解析；
7. 需要修改研究区文件才能继续；
8. 需要改 UE 资产或阈值才能让结果通过；
9. 同一问题连续两次没有新证据。

停下来的报告格式：

```text
卡在哪：<数据集/字段>
已经确定：<事实 + 来源/行号/哈希>
冲突或缺口：<候选 A / 候选 B>
为什么不能选：<证据不足的原因>
下一步 A：<最可能，需什么证据>
下一步 B：<备选，需什么证据>
```

---

## 6. 验收命令与期望

以下命令只验证“清单/模板/现有门禁”，不证明全量提取已完成。

```powershell
py Tools/preflight.py
# 期望：PREFLIGHT: ready

py Tools/character_source_schema.py --check
# 期望最后一行：CHARACTER_SOURCE_SCHEMA: PASS
# 同时验证：ModList M/W=954、11,819 条外观记录、col32 无回退及两个故障注入

py Tools/character_options.py --check
# 期望最后一行：CHECK: 32/32 parts resolved; PASS

py -m json.tool Docs/templates/CHARACTER-DEVIATION-LEDGER.template.json > $null
# 期望：exit code 0，无输出

git diff --check
# 期望：无空白错误，exit code 0
```

以下为交付时新增的机器判据，**工具尚未实现，标 ⚠️ 未验证**：

```text
manifest.json 可被 json.tool 解析
records.jsonl 每行可独立解析，公共信封字段齐全
report.md 最后一行：EXTRACTION: PASS / CONFLICT / FAILED
有 CONFLICT 时 exit code != 0
研究区 git status 与开工前相同
```

`character_inventory.py` 仍只是资产定位器，不是运行时验收器；修复后应输出 `ModList entries: 954`。原作字段口径的常驻门禁是 `py Tools/character_source_schema.py --check`。

---

## 7. 结构化偏差账：填写规则

模板文件：[CHARACTER-DEVIATION-LEDGER.template.json](templates/CHARACTER-DEVIATION-LEDGER.template.json)

### 7.1 五类，不允许混写

| `change_class` | 含义 | 例子 | 批量复刻前 |
| --- | --- | --- | --- |
| `ORIGINAL` | 原作本身的行为，原样保留 | 脸刚性挂 `Bip01 Head`；头发走换件 | 必须 |
| `LOSSLESS_CONVERSION` | 坐标/单位/行列向量/IBM 表达转换，理论上可逆 | 厘米→米、行向量→列向量 | 必须证明等价 |
| `ENGINE_ADAPTATION` | 用 UE 官方机制表达原作行为，实现不同但目标行为一致 | 动态 VB → `USkeletalMeshComponent` 蒙皮 | 必须有对账 |
| `APPROVED_CHANGE` | 为 UE 或可读性主动改变原作 | 眼部间距、补光、WPO 穿插修正 | 必须有 owner 批准 |
| `UNEXPLAINED` | 尚未查明来源的差异 | 当前无法解释的暗部/细线 | **阻断批量** |

### 7.2 强制规则

1. `ORIGINAL`、`LOSSLESS_CONVERSION`、`ENGINE_ADAPTATION` 必须写原作证据和工程实现位置；
2. `APPROVED_CHANGE` 必须有 owner、日期、批准证据和可测的影响范围；
3. `UNEXPLAINED` 不得设置 `batch_eligible=true`；
4. `status=accepted` 必须有可复制验收命令和期望输出；
5. 任何条目只要影响顶点、三角、材质槽或绘制顺序，`affected` 不得为空；
6. `expected_difference` 必须写指标、单位、阈值，不能只写“看起来可以”；
7. 同一变换如果同时改了位置、法线、绕序、骨骼矩阵，必须在一个条目里列全，或拆成互相引用的多条；
8. 偏差账不是“已批准清单”：没有 owner 批准的条目只能 `proposed`。

---

## 8. 执行端禁止事项

- 不使用 `col3`/`col31` 替代已定的 `col32`；源布局若变化，停止并交 Kimi 重审；
- 不把 478 或扩展名匹配数当成 ModList 声明数；当前男女各 954；
- 不自行设定误差阈值；
- 不自行镜像、翻转 UV、删面、改材质或加补光；
- 不把 `CONFLICT` 写成 `OK`；
- 不把“文件存在”写成“运行时正确”；
- 不把本轮提取结果直接写进正式角色资产。
