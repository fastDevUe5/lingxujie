# LXJ-683：`.mod` 冻结样本只读导出与独立工具验证

- 任务：LXJ-683（可验证的复刻就绪 · `.mod`）
- 日期：2026-12-30
- 样本：`Character.pak#6628:w_face01.mod`（已冻结样本，见 `Docs/recon/mod-format-validation.md:34`；载荷 7,220 B；SHA-256 `a8d7d180790500180b20833917ffe91ebbe30008a6899e30edf79ad184c2eead`）。
- 范围：只读解析 1 个已冻结 `.mod` 样本，把派生文本（OBJ / MTL / manifest JSON）导出到临时目录并做独立工具验证。**不批量提取、不写原载荷到盘、不运行游戏/编辑器、不改研究区、不改 `Docs/blockers.md`**；`BLK-001`/`BLK-002` 保持 open、未修。
- 判定：**verified（限本卡覆盖范围）**。

## 1. 只读解析与导出物

- 只读入口：`Saved/AgentScratch/lxj683_export_mod.py`。它只复用既有 PAK/台账读取 helper `Saved/scratch/payload_format_sampling.py`（`load_ledger()` / `read_payload()`，会重新核对记录头、名称、偏移、大小与载荷 SHA-256），MOD 结构解析为本卡独立实现，不 import 研究区的 MOD/ANM 解析器。
- 读取方式：载荷整段读入内存后解析；**没有把原载荷字节写到磁盘**（脚本输出 `ORIGINAL_PAYLOAD_FILES_WRITTEN: 0`）。
- 导出目录（临时目录）：`C:\Users\tk\AppData\Local\Temp\lxg-replica-ready\lxg683\`

| 导出文件 | 字节 | SHA-256 |
| --- | ---: | --- |
| `w_face01.mod.obj` | 19,678 | `0f117e98411e65139033d8f3ff2c75b97207d01e650ad0f0d24fbddbbd5b48c5` |
| `w_face01.mod.mtl` | 119 | `2d3004b96517a67d24c1bdc9f408386956524c46a8186a61734a07d5e9847aea` |
| `w_face01.mod.manifest.json` | 3,417 | `c728a7144897663cefdf2f07681c5597f30701220db539a5b00b8024d6d9036e` |

导出内容与语义边界：

- `.obj`：`v`（127 条）、`vt`（127 条）、`vn`（127 条）按载荷原值以 9 位有效数字写出，**不做坐标轴变换、不做 V 翻转、不做归一化**；按两个面组分别输出 `g` + `usemtl material_0`，面的 `v/vt/vn` 共用同一顶点索引。
- `.mtl`：`newmtl material_0` + `map_Kd w_face01.tif`（材质名 `w_face01`，纹理槽 1 为 `w_face01.tif`）。**没有导出贴图**。
- `.manifest.json`：样本来源、MOD 头、mesh 头部字段、两个面组头部、计数、包围盒、canonical 哈希、三个导出物字节数与 SHA-256。

冻结样本核对（导出前重新校验）：

| 项 | 值 |
| --- | --- |
| PAK / 索引 | `Character.pak` / 索引 6628 |
| 名称 | `w_face01.mod` |
| 载荷大小 / SHA-256 | 7,220 B / 与冻结报告一致（上列） |
| MOD 头 `(version, object_num, material_num, max_mesh, max_light, max_camera, max_bone)` | `(2, 1, 1, 1, 0, 0, 0)` |
| 对象 | 1 个 mesh：索引 0，名称 `w_face01`，声明 5,732 B = 实走 5,732 B；`parent_index=0xFFFFFFFF`，子节点数 0 |
| mesh 头 | `max_vertex=127`, `vertex_count=127`, `original_vertex=123`, `ext_vertex=4`, `tex_vertex=127`, `mtl_index=0xFFFFFFFF`, `face_group_count=2`, `mesh_flag=0`, `grid_index=0xFFFFFFFF` |
| 顶点 / UV / 法线 / 面 | 127 / 127 / 127 / 202（2 个面组：16 + 186） |
| 物理（physique） | 0 / 0 / 0（无 physique 记录、无骨记录） |
| 尾部类型 | mesh_flag=0 → `shade=0`, `transform=0`（≠0x30）→ 127 条顶点法线尾部；对象边界走到字节 7,220 = 载荷长度 |

说明：`ext_values=[20,24,78,82]`、`original_vertex=123` 与 `vertex_count=127` 的差异、`NODE_TM`（184 B）与 `v3Dir` 均**不在本次 OBJ 导出语义内**，只原样留在 manifest 里，不为其含义背书；`physique` 为空所以未触碰绑定数据。

## 2. 报告期望值（机器可读）

独立验证脚本只从本报告的下面这个块读取期望值，再与实际文件和导出 manifest 比对。

```
<!-- LXJ683-EXPECTED
MOD_SOURCE_SHA256=a8d7d180790500180b20833917ffe91ebbe30008a6899e30edf79ad184c2eead
MOD_EXPORT_OBJ_SHA256=0f117e98411e65139033d8f3ff2c75b97207d01e650ad0f0d24fbddbbd5b48c5
MOD_EXPORT_MTL_SHA256=2d3004b96517a67d24c1bdc9f408386956524c46a8186a61734a07d5e9847aea
MOD_EXPORT_MANIFEST_SHA256=c728a7144897663cefdf2f07681c5597f30701220db539a5b00b8024d6d9036e
MOD_COUNT_VERTICES=127
MOD_COUNT_FACES=202
MOD_COUNT_UVS=127
MOD_COUNT_NORMALS=127
MOD_COUNT_GROUPS=2
MOD_HASH_VERTICES=c674a681ea7f01a20831031e48b18a7f4b5af8431c60c74f2ec3daefc8e651c0
MOD_HASH_UVS=85f27bbcb3029d8298c78f2ce1e023080149647d75a7fbec920d4b237478bb29
MOD_HASH_NORMALS=0639864cfc2bbd49b189242b0cb183635d8b229c6ba99aab2ab6ab8deb62b7bc
MOD_HASH_FACES=55a30ffe457bef7b66d84389ba313ea9f1a03c185c9d2f65ab83eda04f088c4b
MOD_BOUNDS_MIN=-8.58482647,145.799438,-13.3161144
MOD_BOUNDS_MAX=8.10141087,161.763184,-0.815336227
LXJ683-EXPECTED -->
```

canonical 哈希定义：顶点 `sha256(127 × <3f>` 小端浮点拼接`)`；UV `sha256(127 × <2f>)`；法线 `sha256(127 × <3f>)`；面 `sha256(Σ 面组 u32 面索引小端拼接)`（共 606 个 u32）。

## 3. 独立工具验证（trimesh 5.2.6）

- 独立工具：`trimesh 5.2.6`（独立 wheel，装入临时目录 `%TEMP%\lxg-verify\site`，未写进仓库/系统 Python 环境）；不 import 本卡导出器，也不 import 任何项目解析器。
- 安装命令（可复制；需能访问 PyPI，本机已成功）：

```powershell
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py -m pip install --disable-pip-version-check --no-input --only-binary=:all: --no-deps --timeout 20 --retries 1 --target "$env:TEMP\lxg-verify\site" trimesh==5.2.6
# 期望末尾：Successfully installed trimesh-5.2.6
```

- 运行命令：

```powershell
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Saved\AgentScratch\lxj683_verify_mod.py
# 期望（exit 0）：
# MOD_VERIFY: tool=trimesh/5.2.6 numpy/2.3.5 report=replica-ready-683-mod-export.md
# MOD_VERIFY: opened=...\w_face01.mod.obj type=Trimesh geometry=w_face01 material=TextureVisuals
# MOD_VERIFY: counts vertices=127 faces=202 uvs=127 normals=127 groups=2 (obj_lines)
# MOD_VERIFY: sha256 obj_match=True mtl_match=True manifest_match=True
# MOD_VERIFY: hashes_match vertices=True uvs=True normals=True faces=True bounds_match=True
# MOD_VERIFY: PASS
```

验证脚本实际做的事：

1. 读取本报告 `LXJ683-EXPECTED` 块，作为期望值的唯一来源；
2. 对临时目录里的 `.obj` / `.mtl` / `.manifest.json` 重算 SHA-256，与报告和 manifest 的 `exports` 交叉核对；
3. 用 `trimesh.load(..., force="mesh", process=False)` 打开 OBJ，检查对象类型、127 顶点 / 202 面 / 127 UV、包围盒；
4. 用 trimesh 的 OBJ loader 返回的 `vertex_normals` 检查 127 条法线；同样用 trimesh 读出的数组按定义重算顶点 / UV / 法线 / 面的 canonical 哈希；
5. 独立统计 OBJ 文本里的 `v`/`vt`/`vn`/`f`/`g` 行数（127/127/127/202/2），与报告期望值比对（`(obj_lines)` 即此来源）；
6. 检查 OBJ 引用的 `mtllib` 与 MTL 内容（`newmtl material_0`、`map_Kd w_face01.tif`）、面索引不越界。

实际运行输出：

```
MOD_VERIFY: tool=trimesh/5.2.6 numpy/2.3.5 report=replica-ready-683-mod-export.md
MOD_VERIFY: opened=C:\Users\tk\AppData\Local\Temp\lxg-replica-ready\lxg683\w_face01.mod.obj type=Trimesh geometry=w_face01 material=TextureVisuals
MOD_VERIFY: counts vertices=127 faces=202 uvs=127 normals=127 groups=2 (obj_lines)
MOD_VERIFY: sha256 obj_match=True mtl_match=True manifest_match=True
MOD_VERIFY: hashes_match vertices=True uvs=True normals=True faces=True bounds_match=True
MOD_VERIFY: PASS
```

（2026-12-30 实测：exit 0。）

覆盖范围：OBJ 能被独立工具打开；顶点/UV/法线数量与内容哈希、面索引哈希、包围盒、三个导出文件哈希与报告一致；MTL 引用关系正确。

盲区：trimesh 只验证导出文本本身——不验证 MOD 载荷中未导出字段（`NODE_TM` 变换、`v3Dir`、`ext_values`、`original_vertex=123` 语义、`mtl_index=0xFFFFFFFF` 的含义），不验证材质/贴图实际渲染，不验证游戏内坐标轴约定或法线归一化；贴图 `w_face01.tif` 未导出；临时目录内容不入库，重建需重跑导出命令。

## 4. 复现命令与期望

```powershell
$py = "C:\Users\tk\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe"
& $py Saved\AgentScratch\lxj683_export_mod.py
# 期望关键行：
# MOD_SOURCE: Character.pak#6628 name=w_face01.mod payload_bytes=7220 payload_sha256=a8d7d180790500180b20833917ffe91ebbe30008a6899e30edf79ad184c2eead
# MOD_COUNTS: vertices=127 uvs=127 normals=127 faces=202 triangles=202 face_groups=2 materials=1 objects=1
# MOD_EXPORT_OBJ: path=...\w_face01.mod.obj bytes=19678 sha256=0f117e98...
# MOD_EXPORT_MTL: path=...\w_face01.mod.mtl bytes=119 sha256=2d3004b9...
# MOD_EXPORT_MANIFEST: path=...\w_face01.mod.manifest.json bytes=3417 sha256=c728a714...
# ORIGINAL_PAYLOAD_FILES_WRITTEN: 0
& $py Saved\AgentScratch\lxj683_verify_mod.py
# 期望：MOD_VERIFY: PASS（exit 0）
```

## 5. 收口说明

- 本卡只覆盖 `.mod` 这一个格式/样本；`.anm`、`.tga` 与最终定性分属后续卡。
- 只读边界：未写盘解包原载荷，未运行游戏，未启动编辑器，未改研究区；`BLK-001`/`BLK-002` 保持 open，未修复。
- 可验证的复刻就绪贡献：`.mod` 冻结样本的导出物可重现、可哈希对账、可被仓库外的独立工具打开并核对几何数据。
