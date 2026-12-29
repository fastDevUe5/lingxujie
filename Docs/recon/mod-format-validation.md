# LXJ-671 `.mod` 格式 P0 只读假设验证

- 日期：2026-12-29
- 任务：LXJ-671（只读；不批量提取、不写盘解包、不运行游戏、不改研究区）
- 结论：**H1 / H2 / H3 全部 `verified`（3/3 样本；共 96 个 mesh 对象）**
- 证据文件：本报告；`Saved/scratch/mod_format_hypotheses_run.txt`；逐对象检查在
  `Saved/scratch/mod_format_hypotheses_result.json`
- 验证脚本：`Saved/scratch/mod_format_hypotheses.py`，SHA-256 `f23e8608d25555605f9e849f0bef844776744dcd97788ef02c94fb59c34bdb7a`
- 关联：`Docs/recon/payload-format-sampling.md` §4.1（LXJ-670 的 128 字节头采样）；
  `Docs/blockers.md` BLK-001（manifest 哈希来源，本卡只记录不修）

> 范围提醒：本卡把“P0”限定为**容器/对象/mesh 的长度与边界是否可判定**。它不验证顶点坐标、
> 法线方向、索引合法性、骨骼权重、材质参数含义或渲染结果。“verified”只对下文的 3 个样本和
> 已走到的分支成立，不是对全库 5,107 个 `.mod` 的独立全量复核。

## 1. 判定总表

| 假设 | 可检验预测 | 观察 | 判定 |
| --- | --- | --- | --- |
| H1 头 + 材质块定位 | 28B 头后是 `material_num` 个固定 1452B 材质块（8B 头 + 1444B），首个对象帧位于 `28 + material_num*1452` 且 marker 是已知对象 marker | 3/3 偏移精确命中；8/8 材质块 marker=`0x00F00000`、size=`1444`；首个 marker 均为 `0xF4000000` | **verified（3/3 样本）** |
| H2 对象帧按计数走到 EOF | 从首个对象帧起走 `object_num` 个 `(marker,size)+size` 帧后恰好到文件末尾（trailing=0） | 对象数 1/1、3/3、92/92；结束偏移 7220/7220、19184/19184、2746312/2746312；trailing 均为 0；样本内全部是 mesh | **verified（3/3 样本，仅 mesh）** |
| H3 mesh 计数推出载荷长度 | 每个 mesh：`对象基座 + mesh 公式` = 声明 payload size，且游标结束于对象边界 | 96/96 mesh 全部通过（base/formula/end/counts/declared 五项全 True）；声明总字节 = 预测总字节 = 2,760,248 | **verified（3/3 样本，96/96 mesh）** |

- **`hypothesis_only`：0 项；`blocked`：0 项。**
- **`needs_external_input`：不触发。** 3 个实验（H1/H2/H3）都产生了新的可验证信息，没有出现
  “连续 3 次实验无新可验证信息”。

## 2. 样本与只读方式

3 个样本沿用 LXJ-670 的 3 个代表性 `.mod`（经 `pak-entries.jsonl` 名称与偏移复核）：

| 样本 | PAK / 序号 | 字节数 | SHA-256 |
| --- | --- | ---: | --- |
| `w_face01.mod` | Character.pak #6628 | 7,220 | `a8d7d180790500180b20833917ffe91ebbe30008a6899e30edf79ad184c2eead` |
| `m_548.mod` | Character.pak #3403 | 19,184 | `5d32dbb89c2204b9f4e53645d9ef5f84ec5219fe80cd89ddf1dfe76ab2f105d9` |
| `map_17_redtree.mod` | Map.pak #24 | 2,746,312 | `cadf0296317382e0eb4be05d9cabf9ac06c0842b6e5912506b584d1056419583` |

只读方式：

1. 从研究区 `Reports/pak-entries.jsonl` 取记录偏移/载荷偏移/载荷长度/名称/SHA-256。
2. 从研究区固定源 PAK 中按偏移只读载荷到**内存**，核对 PAK record 的名称/长度与本条 ledger，
   并验证整段 payload 的 SHA-256 与 ledger 相同；不做任何解压/转换。
3. 独立解析器实现 H1/H2/H3 的判定；**没有 import 研究区的 MOD 解析器**。脚本只写到
   `Saved/scratch/` 的元数据 JSON/终端输出，不写任何载荷文件。运行末尾自报
   `READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`；运行后研究区 `git status --short` 为空。

说明：研究区 `Tools/model_animation_semantics.py` 已记载同一套 MOD 布局（研究区 4AD 报告 5,107 个
MOD 全部解析通过）。本卡不把该结论当本卡验证结果，也不重复其全量解析；下面是对 3 个样本的独立
实现与复现，结果与其一致。

## 3. H1：28B 头 + 固定材质块 → 首个对象偏移

**假设**：文件头是 7 个小端 `u32`：
`(version, object_num, material_num, max_mesh, max_light, max_camera, max_bone)`。
紧跟 `material_num` 个材质块，每块 `u32 marker(0x00F00000) + u32 size(1444) + 1444B payload`
= 1452 B；随后是对象帧区。LXJ-670 的 128B 头里 offset 28 = `0x00F00000`、32 = `0x5A4` 与此吻合。

**预测**：首个对象帧偏移 = `28 + material_num * 1452`；该处读到的 `u32` 必须属于对象 marker 集合
`{0xF1000000(light), 0xF2000000(camera), 0xF3000000(camera_target), 0xF4000000(mesh), 0xF5000000(bone)}`。

| 样本 | 头 (version, objects, materials, max_mesh, max_light, max_camera, max_bone) | 材质块数 / marker+size | 预测首对象偏移 | 该处实测 marker |
| --- | --- | --- | ---: | --- |
| `w_face01.mod` | (2, 1, 1, 1, 0, 0, 0) | 1 / `0x00F00000` + 1444 | 1480 | `0xF4000000` |
| `m_548.mod` | (2, 3, 2, 3, 0, 0, 0) | 2 / `0x00F00000` + 1444 | 2932 | `0xF4000000` |
| `map_17_redtree.mod` | (2, 92, 5, 92, 0, 0, 0) | 5 / `0x00F00000` + 1444 | 7288 | `0xF4000000` |

**观察/判定**：3/3 命中，8/8 材质块 marker 与 size 全匹配 → **H1 verified**。

**边界**：H1 只证明材质块的数量/固定长度/首对象起点与分界；材质块内部 1444 B 的字段含义并未验证
（脚本读取了前 4 个 `u32` 与 3 个 `float` 作观察，但不作为判定）。注意 `material_num=0` 时 H1 的
首对象预测公式本身仍成立，但本实现将 `material_num>0` 作为通过条件之一，因此**零材质文件未被本
脚本的 H1 覆盖**。

## 4. H2：对象帧按 `object_num` 排接到 EOF

**假设**：对象区由连续的 `u32 marker + u32 size + size 字节` 帧组成，帧数等于头里的 `object_num`；
对象帧内是“索引 + 变换/父子/名字 + 类型专属载荷”。

**预测**：从 H1 给出的首个对象偏移开始，逐帧跳 `8 + size`；`object_num` 帧后的游标必须等于文件长度
（重算得的文件长度 `28 + 1452*material_num + Σ(8+size_i)` 与实际 `stat().st_size` 相等），且每一步
marker 都在已知集合。

| 样本 | 声明对象数 | 实走帧数 | 帧游标结束 / 文件长度 | trailing | type_counts |
| --- | ---: | ---: | --- | ---: | --- |
| `w_face01.mod` | 1 | 1 | 7220 / 7220 | 0 | mesh: 1 |
| `m_548.mod` | 3 | 3 | 19184 / 19184 | 0 | mesh: 3 |
| `map_17_redtree.mod` | 92 | 92 | 2746312 / 2746312 | 0 | mesh: 92 |

三样本合计对账：3 个 28B 文件头 = 84 B；8 个材质块 = 11,616 B；96 个对象帧头 = 768 B；
96 个对象 payload 声明总长 = 2,760,248 B；合计 **2,772,716 B**，恰等于三个文件大小之和
（7,220 + 19,184 + 2,746,312）。 → **H2 verified（3/3 样本）**。

**边界**：本组 96 个对象全部是 `0xF4000000` mesh；`light/camera/camera_target/bone` 等非 mesh 帧在
H2 中只“认识 marker 并跳过”，本组样本没有实际命中。所以 H2 在当前证据下只能宣布为“mesh 对象帧
排接 verified”，不能外推为“所有对象类型内部布局已验证”。文件大小不是与 `object_num` 或任一单字段
线性相关，而是由材质块数与逐对象 `size` 求和决定（该求和关系 3/3 精确命中）。

## 5. H3：mesh 载荷长度可由字段闭合计算

**假设（对象基座 + mesh 体）**：

```text
object_base = 4 (index) + 184 (NODE_TM) + 8 (child_count, parent) + 128 (name)
            + 4 * child_count
mesh        = 36 (9 个小端 u32 网格头)
            + 12*vertex_count + 8*tex_vertex + 4*ext_vertex
            + Σ_face_groups(28 + 6*group.faces + 8*group.light_uv1 + 8*group.light_uv2)
            + 12 (3 个 u32 physique 头)
            + (5*physique_vertex + bone_size*physique_bones  若 physique_vertex > 0)
            + tail
tail        = 若 (flag & 0xF) == 3：12 + 100*plane_count
              否则若 (flag & 0xF0) != 0x30：12*vertex_count
              否则：0
bone_size   = 44（version >= 2）或 32（version == 1）
object_payload_size = object_base + mesh
```

网格头 9 个 `u32`：`max_vertex, vertex_count, original_vertex, ext_vertex, tex_vertex,
mtl_index, face_group_count, mesh_flag, grid_index`；face group 头 7 个 `u32`，其中第 3 个是该组
face 数。`tail` 的名称只是本卡对“跳过的字节”的结构性标记（`vertex_normals` / `none`），不是对
内容语义的证明。

**预测**：对每个 mesh 对象，`object_base == 324 + 4*child_count`；逐字段走到的结束位置恰为该对象
`payload_start + size`；`walked_bytes == predicted_bytes`；`size == object_base + predicted_bytes`；
`vertex_count / face_group_count / faces` 均大于 0。

**观察（三样本聚合）**：

| 样本 | mesh 通过/总数 | 顶点数求和 | 面数求和 | physique_vertex / bones | base bytes | mesh 实走/公式 | 声明/预测 payload |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| `w_face01.mod` | 1/1 | 127 | 202 | 0 / 0 | 324 | 5,408 / 5,408 | 5,732 / 5,732 |
| `m_548.mod` | 3/3 | 381 | 362 | 0 / 0 | 976 | 15,252 / 15,252 | 16,228 / 16,228 |
| `map_17_redtree.mod` | 92/92 | 76,590 | 40,480 | 0 / 0 | 29,808 | 2,708,480 / 2,708,480 | 2,738,288 / 2,738,288 |
| **合计** | **96/96** | **77,098** | **41,044** | **0 / 0** | **31,108** | **2,729,140 / 2,729,140** | **2,760,248 / 2,760,248** |

全部 96 个 mesh 的 `base_ok / formula_ok / end_ok / counts_ok / declared_vs_formula` 均为 True。
示例：

- `w_face01.mod` 唯一 mesh `w_face01`：`declared=predicted=5732`，base=324，mesh=5408，vertices=127，
  ext=4，tex=127，groups=2，faces=202，flag=0，tail=`vertex_normals`。
- `m_548.mod` 的 3 个 mesh：`Object02`（70 顶点/70 面）、`Plane01`（4 顶点/2 面，flag=`0x80000030`，
  tail=`none`）、`ra`（307 顶点/290 面，child_count=1，base=328）。
- `map_17_redtree.mod`：首对象 `Leaf44`（416 顶点/208 面，flag=`0x80000000`）、末对象 `Leaf39`
  （2676 顶点/1338 面，mesh=93,832，declared=94,156）；92 个全通过。

观察到的 `mesh_flag` 取值只有 `0x00000000`、`0x80000000`、`0x80000030`：前两者走
`transform!=0x30` → 跳过 `12*vertex_count` 的尾块；`0x80000030` 走 `transform==0x30` → tail=0。
**H3 verified（3/3 样本，96/96 mesh）**，但适用的分支见下节盲区。

## 6. 可复现命令与输出摘要

```powershell
cd C:\Users\tk\Desktop\lingxujie
py Saved\scratch\mod_format_hypotheses.py
```

期望（本次实际输出末尾，exit code 0）：

```text
--- verdicts ---
H1_HEADER_MATERIAL: verified (3/3 samples)
H2_OBJECT_BLOCKS_EOF: verified (3/3 samples)
H3_MESH_COUNTS_SIZE: verified (3/3 samples)
READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
```

脚本还会打印每个样本的 size/SHA-256、头、H1/H2/H3 结果与聚合行；`H3 sample rows` 对
`w_face01` / `m_548` 显示全部 mesh，对 92 个 mesh 的地图样本只显示前 2 行与最后 1 行，其余
逐对象检查保存在 JSON 中。脚本 SHA-256 为
`f23e8608d25555605f9e849f0bef844776744dcd97788ef02c94fb59c34bdb7a`（改动脚本后需同步更新本行）。

说明：按工程约定 `Saved/scratch/` 不入库；该命令在本次工作区内可重复运行，证据摘要已固化在本报告。
不要为了复现把任何载荷字节写到 `Saved/scratch/`：脚本只写元数据 JSON/终端输出。

## 7. 覆盖范围与盲区

**覆盖**：

- 3 个样本（均 `version=2`）的 28B 头、8 个材质块的 framing、96 个 mesh 对象帧的边界与 EOF。
- 96 个 mesh 的对象基座、9-u32 网格头、顶点/扩展/UV 数量字段、face group 计数、physique 头的
  “零值”分支、两种 tail 长度（`12*vertex_count` 与 0）与声明长度闭合。
- 读取后 payload SHA-256 与 PAK ledger 一致；无提取、无解包、无写盘载荷、研究区无改动。

**盲区（未验证）**：

- **样本量**：仅 3 个、指定挑选的样本；不能替代全库 5,107 个 MOD 的全量独立复核。研究区 4AD 的
  5,107/5,107 是研究区实现的结果，本卡没有重跑该全量测试。
- **非 mesh 对象**：本组 `max_light=max_camera=max_bone=0`，所有对象都是 mesh；bone/light/camera/
  camera_target 的对象内部载荷长度与语义未在 H2/H3 中走到。
- **physique 分支**：全部样本 `physique_vertex=0`、`physique_bones=0`；5B/physique 顶点、44B/32B
  骨条目、权重含义及绑定关系均未由本卡验证。
- **plane/其他 flag 分支**：`(flag & 0xF) == 3`（plane tail）未出现，`version=1`、`bone_size=32`
  未出现，`(flag & 0xF)==0..2` 的其他组合未覆盖；只覆盖 `flag & 0xF0` 的 0x00/0x30 两种取值。
- **语义与数值**：没有验证顶点坐标、法线/切线数值、索引不越界、面有效性、UV 数值、材质 1444B 字段、
  贴图槽引用或动画绑定；也没有进入 `.anm`、渲染或游戏运行。
- **名称/索引关联**：只解析了 128B 名字字段（CP949、NUL 截断）用于展示；未验证子对象引用、
  parent 关系或外部 `.chx` 引用是否一致。
- **离线证据边界**：H1 对 `material_num=0` 的文件会因 `material_num>0` 条件判失败；若后续样本含
  零材质，应把它视为假设实现的条件限制而非格式反例。

## 8. 下一步建议（本卡不执行）

- 若要把 P0 结论从“3 样本独立复现”提升到可对外使用的全库结论：写一个**只读、全量 5,107 个** `.mod`
  的同款长度校验（不抽取、不写载荷），或者逐项核对研究区
  `Reports/model-animation-semantics-validation.json` 的 5,107 条记录并保留独立哈希/计数证据。
- 若要进入 P1 语义层（physique/权重/材质/变换/动画）：先找含 physique 与非 mesh 对象的样本，做
  同样的可证伪假设；涉及加载器行为时再考虑反汇编 `SS3D+ForMuk.dll`。本卡无需外部手段，故**没有**
  标 `needs_external_input`。
- 不在本卡进入 `.anm`；manifest 哈希问题按 `Docs/blockers.md` BLK-001 留给 owner 决策，本卡不修。
