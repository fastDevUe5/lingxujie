# LXJ-672：`.mod` 未覆盖路径只读验证

- 任务：LXJ-672（`.mod` 未覆盖路径只读验证 / `mod-format-coverage`）
- 日期：2026-12-29
- 范围：固定来源客户端 PAK 索引中的全部 5,107 个 `.mod`（索引共 17,752 条）；本机只读，未运行游戏、未写盘解包、未改研究区。
- 输入索引台账：`C:\Users\tk\Desktop\moxiang-study\Reports\pak-entries.jsonl`；客户端只读目录：`C:\Users\tk\Desktop\moxiang-study\client`。
- 本报告的两个只读脚本：`Saved/scratch/lxj672_scan.py`（全量扫描 + 选样）与 `Saved/scratch/lxj672_verify.py`（独立解析器验证冻结样本）；两者都只写 `Saved/scratch/` 下的元数据 JSON，不写任何载荷文件。

## 1. 结论（先看）

1. **`version=1`：verified（按预注册边界）**。全量 2,680 个；3 个样本覆盖空对象文件（`jansang.mod` 28B）、version=1 带 physique（`58event_flag00.mod`）与 mesh-only（`null.mod`）。H1/H2/H3/H4/H5/H6 在这 3 个样本上均通过；其中 version=1 的骨记录 stride=32 仅在 `58event_flag00.mod` 上实际被检验（1 个 physique mesh、18 个骨记录）。
2. **`physique>0`：verified（样本层）**。全量 1,876 个；3 个样本（v1 `58event_flag00.mod`、v2 `jp03_dht00.mod`、v2 `jp03_cld.mod`）共 5 个 physique mesh、90 个 physique 顶点记录、144 个骨记录。`vertex_bind`、权重范围、非空 strip 权重和、pBone→bone 对象 index 的失败全部为 0。
3. **非 mesh 帧：verified（样本层）**。全量含非 mesh 对象的 `.mod` 为 2,015 个（其中 bone 2,008、light 5、camera 8、camera_target 8 个文件）；3 个样本覆盖 bone、light、camera、camera_target 四种固定尾长（264 / 24 / 4 / 4 字节），所有帧边界都精确落到声明的帧尾。
4. **plane：样本不存在**。全量 5,107 个 `.mod`、27,630 个 mesh 实例中，`(mesh_flag & 0xF) == 3` 的分支为 **0 个**；`plane_mods=0`、`plane_meshes=0`、`plane_count_positive_meshes=0`、`max_plane_count=0`。因此 H7 不写 verified/hypothesis_only/blocked，按任务要求写 **“样本不存在”**，不猜测 plane 布局。
5. 全量扫描结果与研究区 4AD 报告的 MOD 总量逐项一致：对象 175,492、材质 24,817、顶点 2,253,434、面 2,409,344、physique 顶点 1,137,164、physique 骨记录 1,052,323；扫描 5,107/5,107 可读、0 错误。研究区只作为对照，本卡没有修改它。

## 2. 全量索引覆盖（本次只读扫描）

| 项 | 值 |
| --- | ---: |
| PAK 索引总条目 | 17,752 |
| `.mod` 条目 | 5,107 |
| `.mod` 载荷字节合计 | 274,669,124 |
| 实际深扫 | 5,107 / 5,107 |
| 记录头/名/偏移/大小/载荷 SHA-256 与台账核对可读 | 5,107 |
| 扫描错误 | 0 |
| version=1 / version=2 | 2,680 / 2,427 |
| `physique>0` 的 `.mod`（pv>0 或 pb>0） | 1,876 |
| 含任意非 mesh 对象的 `.mod` | 2,015 |
| 含 bone / light / camera / camera_target 的 `.mod` | 2,008 / 5 / 8 / 8 |
| 对象实例：mesh / bone / light / camera / camera_target | 27,630 / 147,825 / 21 / 8 / 8 |
| 材质数 / 对象总数 | 24,817 / 175,492 |
| mesh 顶点数 / 面数 | 2,253,434 / 2,409,344 |
| physique 顶点记录 / 骨记录 | 1,137,164 / 1,052,323 |
| **plane 分支 mesh 数 / 含 plane 的 `.mod` 数** | **0 / 0** |

说明：`physique>0` 的 1,876 个 `.mod` 与 `nonmesh_any=2,015` 是本次深扫重新计数得到的；所有类型实例数均与 `C:\Users\tk\Desktop\moxiang-study\Reports\model-animation-semantics.json` 的 4AD 声明一致。

## 3. 冻结样本（全量扫描后、验证前选定）

选样规则在任务卡中预注册：**最小载荷优先，同时覆盖版本、空白对象文件、mesh-only、physique、不同非 mesh 类型**；每类 1–3 个，去重（同一文件可出现在多个类）。所有样本的 PAK 记录头、名称字节、偏移、长度和载荷 SHA-256 在扫描与验证两个脚本中都重新核对过。

| 类别 | 样本 | 字节 | 版本 | 对象 / 材质 | 对象类型计数 | pv / pb | 在类内角色 |
| --- | --- | ---: | ---: | ---: | --- | ---: | --- |
| version=1 | `Character.pak#2776:jansang.mod` | 28 | 1 | 0 / 0 | 无 | 0 / 0 | 空对象文件（H1 边界） |
| version=1 | `Map.pak#1147:58event_flag00.mod` | 9,510 | 1 | 6 / 3 | bone 4, mesh 2 | 12 / 18 | v1 + physique + 非 mesh |
| version=1 | `Character.pak#4076:null.mod` | 526 | 1 | 1 / 0 | mesh 1 | 0 / 0 | v1 mesh-only、0 材质 |
| physique | `Map.pak#1147:58event_flag00.mod` | 9,510 | 1 | 6 / 3 | bone 4, mesh 2 | 12 / 18 | 最小 v1 含 physique |
| physique | `Map.pak#1834:jp03_dht00.mod` | 5,156 | 2 | 5 / 1 | bone 4, mesh 1 | 8 / 12 | 最小 v2 含 physique |
| physique | `Map.pak#1828:jp03_cld.mod` | 8,036 | 2 | 6 / 2 | bone 4, mesh 2 | 20 / 24 | v2、双 physique mesh |
| 非 mesh | `Map.pak#741:198_flag02.mod` | 16,322 | 2 | 16 / 1 | bone 7, light 7, mesh 2 | 50 / 90 | bone + light 尾 |
| 非 mesh | `Map.pak#1935:login_bgall.mod` | 4,724 | 2 | 4 / 2 | camera 1, camera_target 1, mesh 2 | 0 / 0 | camera + camera_target 尾 |
| 非 mesh | `Map.pak#1834:jp03_dht00.mod` | 5,156 | 2 | 5 / 1 | bone 4, mesh 1 | 8 / 12 | 仅 bone 型非 mesh 对象 |
| plane | — | — | — | — | — | — | **样本不存在（全量 0）** |

## 4. 假设、预测与验证结果

> 判定只使用三档：`verified` / `hypothesis_only` / `blocked`；无样本的 H7 只写“样本不存在”。“n/a”只用于某样本没有该类结构可测，不替代假设判定。

### H1 — 头部与材质块（7/7 样本通过）→ verified

**预测**：文件至少 28 字节；28 字节后恰好有 `material_num` 个材质块，每个为 `marker=0x00F00000`、`size=1444`（含 8 字节头共 1,452 字节）；当 `object_num>0` 时，第一个对象帧从 `28 + 1452 × material_num` 开始，且 marker 属于已知集合；`material_num=0` 时偏移为 28。

**观察**：

| 样本 | material_num | 实际材质块数 | 首对象偏移（预测=实际） | 首对象 marker |
| --- | ---: | ---: | ---: | --- |
| `jansang.mod` | 0 | 0 | 28 = 28（文件末尾，无对象） | — |
| `null.mod` | 0 | 0 | 28 = 28 | `0xF4000000`（mesh） |
| `58event_flag00.mod` | 3 | 3 | 4384 = 4384 | `0xF5000000`（bone） |
| `jp03_dht00.mod` | 1 | 1 | 1480 = 1480 | `0xF5000000` |
| `jp03_cld.mod` | 2 | 2 | 2932 = 2932 | `0xF5000000` |
| `198_flag02.mod` | 1 | 1 | 1480 = 1480 | `0xF5000000` |
| `login_bgall.mod` | 2 | 2 | 2932 = 2932 | `0xF3000000`（camera_target） |

**判定**：verified（7/7 个样本实际检验通过；9 个材质块全部满足 marker/size）。

### H2 — 对象帧数与 EOF（7/7 样本通过）→ verified

**预测**：从首对象偏移起，按每帧 `marker,size` 定界逐个走完 `object_num` 帧；每帧声明 size 与内部解析长度相等，总走完位置精确等于文件长度，无尾随字节。

**观察**：7 个样本的 `frames_walked = object_num` 分别为 0、1、6、5、6、4、16；`parsed_end_offset = file_size` 分别为 28、526、9,510、5,156、8,036、4,724、16,322；逐帧 `size_ok` 全为真；0 个错误。

**判定**：verified（7/7）。

### H3 — mesh 尺寸公式与尾块（6/6 个含 mesh 样本、10/10 mesh 通过）→ verified

**预测**：每个 mesh 帧从对象 base 后开始，尺寸由 48 字节 mesh 头 + `12×vertex_count + 8×tex_count + 4×ext_count` + 每个 face group 的 `28 + 6×faces + 8×(uv1+uv2)` + physique 头 12 字节 + （若 pv>0）`5×pv + stride×pb` + 尾块构成；尾块由 `(flag & 0xF)==3`（plane）或 `(flag & 0xF0)!=0x30`（`12×vertex_count` 顶点法线）或 0 决定。

**观察**（10 个 mesh 全部精确落回声明帧尾）：

| 样本 | 对象（index / 名称） | 声明帧大小 | base | verts/ext/tex | groups/faces | flag | pv/pb；stride | 尾块 |
| --- | --- | ---: | ---: | --- | --- | ---: | --- | --- |
| `null.mod` | idx 0 `Plane01` | 490 | 324 | 3 / 0 / 0 | 1 / 1 | 0 | 0 / 0；32 | vertex_normals 36B |
| `58event_flag00.mod` | idx 1 `flag_03` | 1504 | 324 | 12 / 0 / 12 | 1 / 12 | 16 | 12 / 18；32 | vertex_normals 144B |
| `58event_flag00.mod` | idx 0 `bong_03` | 1210 | 324 | 20 / 10 / 20 | 2 / 15 | 0 | 0 / 0；32 | vertex_normals 240B |
| `jp03_dht00.mod` | idx 0 `옷상점`（CP949） | 1272 | 324 | 8 / 0 / 8 | 1 / 6 | 16 | 8 / 12；44 | vertex_normals 96B |
| `jp03_cld.mod` | idx 1 `Object7259` | 1420 | 324 | 12 / 0 / 12 | 1 / 6 | 16 | 12 / 12；44 | vertex_normals 144B |
| `jp03_cld.mod` | idx 0 `Object5622` | 1272 | 324 | 8 / 0 / 8 | 1 / 6 | 16 | 8 / 12；44 | vertex_normals 96B |
| `198_flag02.mod` | idx 8 `Object6125` | 6654 | 324 | 50 / 0 / 50 | 1 / 72 | 16 | 50 / 90；44 | vertex_normals 600B |
| `198_flag02.mod` | idx 7 `Box33sdfs07` | 1484 | 324 | 26 / 9 / 26 | 4 / 20 | 0 | 0 / 0；44（空 physique） | vertex_normals 312B |
| `login_bgall.mod` | idx 1 `Plane02` | 552 | 324 | 4 / 0 / 4 | 1 / 2 | 0 | 0 / 0；44 | vertex_normals 48B |
| `login_bgall.mod` | idx 0 `Plane01` | 552 | 324 | 4 / 0 / 4 | 1 / 2 | 0 | 0 / 0；44 | vertex_normals 48B |

样本合计：147 个顶点、142 个面（10 个 mesh；3+12+20+8+12+8+50+26+4+4），整体 10/10 mesh、6/6 样本通过。**本次 10 个样本 mesh 的尾块均为 `vertex_normals`，没有 `none` 或 `plane` 尾块被实际检验。**

**判定**：verified（6/6 个含 mesh 样本；10/10 mesh 精确尺寸匹配）。

### H4 — version=1 的 32 字节骨 stride（1/1 实际检验样本通过）→ verified

**预测**：`version=1` 的 physique mesh 中，每条骨记录为 32 字节；若误按 44 字节读取，每条骨记录会多出 12 字节，导致尾块/帧尾错位。

**观察**：只有 `58event_flag00.mod` 是 version=1 且含 physique 的样本（1 个 physique mesh、pb=18）；按 stride=32 解析后，physique 结束位置精确接上 144B 顶点法线尾块并回到声明帧尾；若按 44 则多出 12×18=216B。`jansang.mod`、`null.mod` 无 physique，不检验此条。version=2 样本使用 stride=44 且同样精确。

**判定**：verified（1/1 exercised）。

### H5 — physique 顶点/骨记录与绑定（4/4 样本、5 个 physique mesh 通过）→ verified

**预测**：若 pv>0：紧接 `pv,pb,alloc` 后的 `pv` 条记录为 `<BI>`（count, first_bone），满足 `first_bone+count ≤ pb`；后接 `pb` 条骨记录，每条前 8 字节为 `<If>`（pBone, weight）；weight 有限且在 [0,1]（容差 1e-6）；count>0 的 strip 权重和在 1±0.001；每个 pBone 解析到对象 index 表中的 bone 对象。

**观察**：4 个样本（`58event_flag00.mod`、`jp03_dht00.mod`、`jp03_cld.mod`、`198_flag02.mod`）共 5 个 physique mesh：
- physique 顶点记录合计 12+8+20+50 = 90；
- 骨记录合计 18+12+24+90 = 144；
- nonempty strips：12+8+20+50 = 90，empty strips=0；
- `vertex_bind_issues=0`、`weight_range_issues=0`、`weight_sum_issues=0`、`binding_failures=0`（binding refs=144，全部解析到 bone 对象 index）。

**判定**：verified（4/4 exercised samples；仅覆盖这 5 个 mesh 的 90 条顶点记录/144 条骨记录，不外推到全量 5,107 个）。

### H6 — 非 mesh 对象的固定尾长（5/5 exercised 样本通过）→ verified

**预测**：非 mesh 对象在 base（324 + 4×child_count 字节）后按固定尾长结束：light 24、camera 4、camera_target 4、bone 264；尾后必须精确到达声明帧尾。

**观察**：
- `58event_flag00.mod`：bone 4（4×264）；
- `jp03_dht00.mod`：bone 4（4×264）；
- `jp03_cld.mod`：bone 4（4×264）；
- `198_flag02.mod`：bone 7（7×264）+ light 7（7×24），共 14 个非 mesh 帧；
- `login_bgall.mod`：camera 1 + camera_target 1（各 4 字节），共 2 个非 mesh 帧；
- `jansang.mod`/`null.mod`：无非 mesh 帧，不检验。
全部帧尾精确，0 错误。**判定**：verified（5/5 exercised；四种尾长都在样本中被实际检验）。

### H7 — plane 分支（无样本）→ 样本不存在

**预测（若存在 `(mesh_flag & 0xF) == 3` 的 mesh）**：该分支读取 `u32 plane_count`，随后跳过 `12 + 100×plane_count` 字节，并落在声明帧尾。

**观察**：全量扫描 5,107 个 `.mod`、27,630 个 mesh 实例，`(mesh_flag & 0xF) == 3` 的分支 **0 个**；`plane_mods=0`、`plane_meshes=0`、`plane_count_positive_meshes=0`、`max_plane_count=0`。因此 **样本不存在**，H7 没有可验证对象；不写 verified/hypothesis_only/blocked，也不猜测 plane 内部语义。

## 5. 复现命令与期望输出

从工程根目录执行：

```powershell
py Saved\scratch\lxj672_scan.py
# PAK_INDEX: entries=17752 mods=5107 payload_bytes=274669124
# SCAN: readable=5107/5107 errors=0
# VERSIONS: version1=2680 version2=2427
# PHYSIQUE_POSITIVE_MODS: 1876
# NONMESH_MODS: any=2015 bone=2008 light=5 camera=8 camera_target=8
# PLANE: mods=0 meshes=0 plane_count_positive_meshes=0 max_plane_count=0
# OBJECTS: bone=147825 camera=8 camera_target=8 light=21 mesh=27630
# MESH_TOTALS: vertices=2253434 faces=2409344 physique_vertices=1137164 physique_bones=1052323 objects=175492 materials=24817
# RESEARCH_CLAIMS_MATCH: True
# SAMPLES plane: NO_SAMPLE (样本不存在)
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0

py Saved\scratch\lxj672_verify.py
# HYPOTHESIS H1: verified (7/7 exercised samples pass)
# HYPOTHESIS H2: verified (7/7 exercised samples pass)
# HYPOTHESIS H3: verified (6/6 exercised samples pass)
# HYPOTHESIS H4: verified (1/1 exercised samples pass)
# HYPOTHESIS H5: verified (4/4 exercised samples pass)
# HYPOTHESIS H6: verified (5/5 exercised samples pass)
# HYPOTHESIS H7_PLANE: 样本不存在 (plane_mods=0, plane_meshes=0, scanned_mods=5107, mesh_instances=27630)
# CATEGORY plane: 样本不存在
# READ_ONLY_PAYLOAD_FILES_WRITTEN: 0
```

> `Saved/scratch/` 是本地未入库的一次性脚本目录（`.gitignore` 不提交）；脚本的完整输出与结构化观察在 `Saved/scratch/lxj672_scan_result.json`、`Saved/scratch/lxj672_verify_result.json`。原始载荷始终只在内存中读取，没有解包到磁盘。

## 6. 覆盖范围与盲区

- **覆盖（measured）**：全量 `.mod` 索引计数（5,107/5,107），记录头/名称/偏移/大小/载荷 SHA-256 与台账核对；`version 1/2`、`physique>0`、非 mesh 类型分布；空对象文件、mesh-only、v1/v2 physique、bone/light/camera/camera_target 非 mesh 帧、每类最小样本的 H1–H6 精确边界。
- **盲区**：
  1. 样本层 H5 权重/绑定仅验证 4 个样本、5 个 physique mesh（90 条顶点记录、144 条骨记录）；全量扫描没有逐条验权重和 pBone 绑定，不能据此宣布“全部 5,107 个的权重都合法”。
  2. plane 分支在全量索引中 0 个，H7 的 `12 + 100×plane_count` 完全未实测；若未来要验证它，需要找到含该分支的 `.mod`，或在获得外部输入后做静态反汇编/运行时证据。这不在本卡范围。
  3. 10 个样本 mesh 的尾块均为 `vertex_normals`；`plane` 与 `none` 尾块未被样本覆盖（`none` 在全量中是否有、多少个，本次扫描未单独计数，⚠️ 未测量）。
  4. 只读结构验证不解释 `physique_alloc` 语义、骨变换/权重绑定在引擎中的实际使用、材质纹理字段语义或渲染结果；未运行客户端。
  5. 与研究区 4AD 汇总的一致性只证明这些计数和已解析字节结构相符，不替代对研究区全部记录的独立逐条重验。
- **只读证据**：两个脚本都不写入载荷文件（输出 `READ_ONLY_PAYLOAD_FILES_WRITTEN: 0`），只写 `Saved/scratch/*.json` 元数据；研究区 `client/` 和 `Reports/` 未被本卡写入；未启动游戏。

## 7. 下一步

- 本卡完成即停止，**不进入 `.anm`**、不做提取或批量解包。
- 若要关闭剩余盲区：priority 1 是对全量 4,053 条 `.anm` 的另卡只读采样（需 owner 单独授权）；本卡的 plane 无样本项保留为 `样本不存在`，不是阻塞。`Docs/blockers.md` 的既有 BLK-001 不变。
