# 17 号图（兰州）数据侧重建 — 固定载荷 → 数据账 + glTF（LXJ-465）

> 工具：`Tools/replica_map_convert.py`。卡：`Docs/tasks/LXJ-465-map-rebuild-17.md`。
> 研究区基线：`607c9f4`；工程基线：`892da5d`（卡写入前）。
> 本文只记录**数据侧**（固定载荷解码 → `Saved/ReplicaMap/17/`）；UE 导入/读回/几何验证关卡见
> [`MAP-IMPORT-17.md`](MAP-IMPORT-17.md)（LXJ-466）；材质/贴图绑定不在本管线。
> **LXJ-483 更新（2026-12-16，取代 LXJ-481 的 2 槽结论）**：固定 CN2025 客户端 TIF loader 对所有 `.tif/.TIF`
> 翻行（`SS3DRendererForMuk.dll 0x6400ba70`，见 [`MAP-TEXTURE-V-TRUTH-17.md`](MAP-TEXTURE-V-TRUTH-17.md)）。
> STM 的 14 个 `.tif` 槽（13 resolved + `test4` unresolved）glTF UV 全部写 `1-v`；其它 91 个 `.tga` 槽仍 raw。
> converter ledger 现为 `1b03013cd66770fcdb8ee59b224b53333be8d52c7bb2312ab760c87769a6297b`。
> **LXJ-481 历史更新（已被取代）**：当时只翻了 35/43 两槽，ledger 为 `4ebf4a63…`；其余 TIF 槽漏修。

## 1. 输入（只读；逐项 SHA-256 冻结在工具里）

| 文件（相对研究区 `C:\Users\tk\Desktop\moxiang-study`） | SHA-256 | 用途 |
| --- | --- | --- |
| `extracted/Map/17.stm` | `86b9a29a423b4bbce2a013e20660941014fcafb3fd2ee12d67c853105a383701` | 世界坐标静态网格 |
| `extracted/Map/17.hfl` | `2cd9795b1d85715c1c68461b13347ab720c73793b12a41dc78d3cb07a415e5b8` | 高度场 + 纹理表 + tile/cell 表 |
| `extracted/Map/17.vch` | `5c07a8b386b75aa44891183157dbb55e467a9b583ccfdbf94fcb02e52eb9172c` | HFL 顶点色 278,784 条 |
| `extracted/Map/17.vcl` | `fe2909b151cb8e9d20f26bd63eca73bb8fb15198fd29a22c88e08cb4769ef282` | STM 顶点色 89,013 条 |
| `extracted/Map/17.map` | `2f2a2ff8f092a9592696e6b906ca02bafc52801c8dff4318e6407c333f66cbfe` | MAP 文本：GX_METADATA/GX_MAP/GX_OBJECT/GX_LIGHT/GX_TRIGGER/GX_ZONE |
| `Reports/scene-semantics.json` | `df570fa716638c024296bc08268d33407adbbd1edc92523f925ed7eb7e12e3d4` | STM/HFL/VCH/VCL 语义 |
| `Reports/scene-semantics-records.jsonl` | `d4aecf6840beb71d33fae23f997b6a9139e85e4b79f457e2bbd58760c10d980c` | 逐文件账（17.stm / 17.hfl 两行对账） |
| `Reports/map-transform.json` | `3adbf962bf29f3a56a656f19880cd28c71e251606b85ddf8b9491fded9f93581` | MAP transform 判定 |
| `Reports/map-transform-objects.jsonl` | `3e33f0cb26648291e5dc34fbb37f7328e678bf6dee5a48e3e7a1b1af4ef3097f` | GX_OBJECT 账（17 图 137 行逐字段对账） |
| `Reports/ghidra-scene-semantics.json` | `dc20bda2082d5fd487fc2250d11e022c6c7bb63e1bbb6db36062c5fbfe7723d8` | Executive 变换代码证据（row-vector S*R*T、axis+radian） |
| `Docs/replica-manifest.json` | `96bfea439d824d8282a3c02e31589dc0c439aa708f0b9696b29b5131a39c6a4a` | 派工门禁 `map_rebuild` |

**不读取**已不存在的旧研究中间文件：`stm_exact/`、`maps/`、`terrain/`、`tables/`、`resources/`。

## 2. 解码计数（与研究 ledger 逐项相等，工具内自动对账）

| 项 | 实测 | 对账来源 |
| --- | --- | --- |
| STM 对象 / 顶点 / 面 | 1,563 / 89,013 / 64,743 | `scene-semantics-records.jsonl` 17.stm 行 |
| STM 材质槽 / collision | 105 / 212,708 B | 同上 |
| STM 版本 / trailer | 1 / 4 字节零 | 同上（`trailer_zero_u32`） |
| HFL 高度采样 / 面 / tile 格 | 513×513 / 512×512 / 65,536（256×256） | 17.hfl 行 |
| HFL 纹理槽 / VCH 色 | 70 / 278,784 | 17.hfl 行 |
| VCL 色 | 89,013（alpha 全 0xFF） | 17.stm 行 |
| GX_OBJECT / GX_LIGHT / GX_TRIGGER / GX_ZONE | 137 / 17 / 0 / 32 | `map-transform-objects.jsonl`（137 行）+ 17.map 声明 |
| GX_OBJECT 唯一名称 | 16：121 植被/物件 + 10 `fire.chr` + 2 `titan_smoke.chr` + 4 `Map_17_*`（坐标全 0） | 17.map 实测 |
| HFL 方向分布（high 2 位） | 0:48,709 / 1:5,207 / 2:5,815 / 3:5,805 | 工具对账 |

实测结构观察（17 号图）：STM 1,563 个对象的 `flag` 全为 0（有逐顶点法线）；`tex == vertex_count`（全部）；
face group 的 `group[3] == group[2]`、`group[5]=group[6]=0`（全部）；材质表 `index` 0..104 连续。
`group[1]` 语义研究区未给出（只记录，不解释）；STM 对象 base 324 字节头里的未知字段不消费。

## 3. 产物（`Saved/ReplicaMap/17/`，不入 git；116 个文件，约 21.7 MB）

| 文件 | 内容 |
| --- | --- |
| `ledger.json` | 输入/输出哈希、计数、bucket 映射、坐标契约、已知盲区 |
| `objects.jsonl` | 1,563 个对象：index/name/parent/children/顶点/面/flag/bbox/材质组/全局顶点偏移 |
| `materials.json` | 105 条 STM 材质记录 + bucket 文件映射 |
| `stm/stm_material_000.gltf` … `104.gltf` | 按 STM 材质槽合桶的 glTF 2.0（105 个桶，全部有面）；内嵌 base64 buffer；POSITION/NORMAL/TEXCOORD_0/COLOR_0 + indices |
| `terrain.gltf` | HFL 高度场：513×513 共享顶点（263,169），512×512 格 → 524,288 三角；无 UV/法线/顶点色 |
| `hfl.json` | HFL 头、70 条纹理表、256×256 cell 表（65,536 值）与方向分布 |
| `map_meta.json` / `map_objects.jsonl` / `lights.jsonl` / `zones.jsonl` | 17.map 的箱子、引用、137 摆放、17 灯、32 区 |
| `vcl.bin` / `vch.bin` | 原始 4 字节顶点色（0xAARRGGBB） |

**坐标契约**（glTF，LXJ-466 修正）：glTF 位置单位是**米**（glTF 2.0），
`glTF=(clientX, clientHeight, -clientZ) × 0.01`；Interchange 把 glTF 乘 100（`GltfUnitConversionMultiplier`，
`InterchangeGltfPrivate.h:24`）并映射 `(x,z,y)`，UE 落成 `(clientX, -clientZ, clientHeight)` cm（与旧 OBJ 管线一致）。
STM 的法线随 Z 取反；UV 保持源数据不翻转；绕序按 glTF 右手系 CCW 写入——**LXJ-468（2026-12-16）修正**：源三角是
D3D 左手法则 CW 前面，导出时每三角反序 `a,b,c→c,b,a`（与旧 OBJ 管线同规则），否则顶点法线与绕序法线相反。
**LXJ-465 的两处坐标系错误（LXJ-466 修复）**：① 写的是厘米而不是米，Import 会再 ×100 → 地图 100 倍大；
② STM 分支漏了 Z 取反（terrain 有），与旧管线/terrain 差一个镜像轴。修后与旧 OBJ 桶包围盒逐轴一致
（槽 0 旧 OBJ `x 3552.173..12706.81, y 3589.435..14461.455, z 3676.046..4530.689` → UE `(x,-y,z)` 与新数据侧一致）。
UE 实测见 `MAP-IMPORT-17.md`。

## 4. 复现命令与期望输出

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
# STM_WINDING_NORMAL_AGREE: 194062/194229 (99.91%)
# OBJECT_BBOX_OUT_OF_WORLD: 0 / RERUN_CHANGED: 0 / LEDGER_SHA256: 0c179932d7350c72d1aff145ab30cdabe0890274dc77e8d92ec7603ecac4c081
# MAP_CONVERT_VERIFY: PASS
```

`RERUN_CHANGED` 的判据：`--verify` 先记录目录逐文件哈希，再内部重跑一次转换并重算，0 = 两次字节相同。
`LEDGER_SHA256` 是 `ledger.json` 的 SHA-256（重跑不变）。

## 5. 覆盖范围与盲区

- 覆盖（measured）：11 个输入哈希；STM/HFL/VCL/VCH/MAP 计数与研究 ledger 相等；GX_OBJECT 137 行逐字段对账；
  读回全部 105 个 STM glTF 与 terrain glTF（索引越界 0、三角总数相等、COLOR_0 计数相等）；
  VCL alpha 全 0xFF；每个 STM 对象 bbox 落在 GX_METADATA 箱子内；两次重跑字节相同。
- 盲区：本文当时**未在 UE 导入/渲染**（LXJ-466 起已导入/读回，材质由 LXJ-467 绑定，绕序由 LXJ-468 反写重导；见
  `MAP-IMPORT-17.md`/`MAP-MATERIALS-17.md`），坐标契约与 UV 翻转只是按 LXJ-464 先例的约定；**材质/贴图身份未绑定**
  （STM 材质名与 HFL 纹理槽只是字符串，同 stem DDS 候选不升级）；`group[1]` 与 324 字节头未知字段未解释；
  `Map_17_*` 4 个运行时散布的坐标全 0 不放置；VCL/VCH 与顶点的顺序按对象/顶点顺序约定（数量已对齐，
  运行时顺序未证明）；LM/AM2/TTB/BMHM/LFG/OFG/PAL/TST 等 aux 格式不消费（`17.lm` 空、`17.am2` 28 B 只记账）；
  Map 域 MOD/CHR 摆件模型未转换；其余 71 张图与 19 号图不在本卡。
- `Tools/audit_data.py` 已在 LXJ-466 迁移为固定载荷数据门禁（旧 OBJ/V-flip/ground/props 检查退役，见
  `NEXT-SESSION` 486/LXJ-466）；旧 `build_map_obj.py` 等未改。

## 6. 下一步

UE 导入/读回/几何验证关卡已由 LXJ-466 完成（见 [`MAP-IMPORT-17.md`](MAP-IMPORT-17.md)）：
105 桶 + terrain → `/Game/Replica/Map/17/` 106 个 `UStaticMesh`，`/Game/Maps/L_ReplicaMap17`。
材质/贴图绑定已由 LXJ-467（2026-12-16）完成：见 [`MAP-MATERIALS-17.md`](MAP-MATERIALS-17.md)（105 STM 材质槽 + terrain 地面材质，
资产在 `/Game/Replica/Map/17_Materials/`）。LXJ-468 已反写 STM 绕序并重导（默认机位偏暗根因），见 `MAP-IMPORT-17.md` §10。
灯光/氛围已由 LXJ-469（2026-12-16）完成（17 盏 `GX_LIGHT` 点光 + UE 原生 Sun/SkyLight/SkyAtmosphere/RimLight/PostProcess/HeightFog，
见 `MAP-LIGHTING-17.md`；关卡 129 actor）。MOD 摆件已由 LXJ-470（2026-12-16）完成（121 摆件、10 mesh + 12 MIC，关卡 250 actor，见
`MAP-OBJECTS-17.md`）。CHR 特效已由 LXJ-471（2026-12-16）完成（10 火 × 3 卡 + 2 烟 = 32 actor，7 资产，见 `MAP-FX-17.md`；
关卡 282 actor）。`Map_17_*` 4 个散布植被已由 LXJ-472（2026-12-16）完成：证明顶点已是世界坐标（不是运行时散布），
4 个 `StaticMesh` + 4 个原点 identity actor，复用已有 5 MIC，关卡 **286 actor**（见 `MAP-SCATTER-17.md`）。
下一卡：STM collision blob / PlayerStart / 可走性 / PIE，另行处理。
