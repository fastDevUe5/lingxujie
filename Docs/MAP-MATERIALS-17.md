# 17 号图材质/贴图绑定（LXJ-467）

> 工具：`Tools/replica_map_materials.py`（纯 Python `--verify-inputs/--plan/--bake/--verify` + UE `command.json` 选模式 `pilot/build/verify/status/rollback`）。
> 卡：`Docs/tasks/LXJ-467-map-materials-17.md`。数据侧：`Docs/MAP-REBUILD-17.md`；几何导入：`Docs/MAP-IMPORT-17.md`。
> 研究区基线：`607c9f4`；UE 5.8.4；日期：2026-12-16。本地台账目录：`Saved/ReplicaMapMaterials/17/`（不入 git）。
> **LXJ-483 更新（2026-12-16，取代 LXJ-481 的“只翻 35/43”结论）**：固定 CN2025 `SS3DRendererForMuk.dll` 的
> `CTextureManager::AddTexture` TIF 分支（`0x6400ba70`）对**所有 `.tif/.TIF`** 翻行；STM 材质名 `.tif` 必须绑 TIF
> （无 DDS 回退），`.tga` 仍 `dds > tga`。全部 **14 个 TIF 槽**（13 resolved + `test4` unresolved）UV 写 `1-v`；
> 35/69 的 BaseTex 从 DDS 改回 TIF。旧 `NO_V_FLIP` 两槽列表不完整；旧主图另外 10 个 TIF 槽当时是
> 未翻转 TIF + raw，按固定客户端是反的。见 [`MAP-TEXTURE-V-TRUTH-17.md`](MAP-TEXTURE-V-TRUTH-17.md)。
> 当前 plan SHA `35a57c83…55d9af`（LXJ-486 后）；converter ledger `1b03013c…`；import verify `d50548bd…`；最终 287 actor。
> **LXJ-484 追查（2026-12-16）**：固定 renderer 的 TIF alpha flag `0x10000000` 在 `FUN_6400ac40`（BeginAlphaMeshObject）
> 分支启用 **alpha test + alpha blend**（`ALPHATESTENABLE=1`，0x6400ad2d 一带）；新 `M_Map17_Masked` 的 alpha test
> 方向对，客户端额外 blend 未复刻；固定代码的 alpha ref 200 设置路径未定位（200 来自参考头）。91 个 `.tga` 槽
> 固定 TGA 分支的 DDS loader `FUN_64010fc0` 直读 DDS 行（无 V 翻转），当前 plan 91 槽全 DDS，raw UV 一致。
> 旧参考源码 `PLMeshObject` 的“该 flag 时关 alpha test”与固定 DLL 不一致，以固定 DLL 为准。详见
> [`MAP-TEXTURE-V-TRUTH-17.md`](MAP-TEXTURE-V-TRUTH-17.md) §6。
> **LXJ-486 更新（2026-12-16）**：masked 判据改为固定客户端 TIF flag——STM 源名 `.tif/.TIF` 的 13 个 resolved 槽
> 全部用 `M_Map17_Masked`（46/103/104 从 base 改 masked，MIC parent 在运行中编辑器读写回验证），`.tga` 保持 base；
> `MASKED: 13`；旧 alpha 直方图规则退役。alpha blend 仍未复刻。详见 `MAP-TEXTURE-V-TRUTH-17.md` §8。
> **LXJ-481 历史更新（已被 LXJ-483 取代）**：旧 `NO_V_FLIP` 两个材质槽（35 `n_grass_002`、43 `jp_light00`）的旧已验收最终 UE
> UV 为源 V 的 `1-v`；当时新 glTF 管线只显式翻这两槽，贴图/MIC/alpha
> 绑定不变，`MATERIAL_BIND: PASS`。converter ledger 现 `4ebf4a63…`；材质 ledger 仍 `cb98a80a…`。

## 1. 结论（measured）

- **冻结输入（SHA-256，工具内固定）**：`Saved/ReplicaMap/17/materials.json` `571fefc7…f40cd`、
  `hfl.json` `7f2ff851…cd71e`、`vch.bin` `5c07a8b3…9172c`、`Saved/ReplicaTexture/assets.jsonl` `d5db9fa1…aaabd`、
  研究区 `Reports/image-census-records.jsonl` `97dbb9a7…fbf0e`；另逐张校验用到的 tile 载荷 SHA-256（census 记录内哈希）
  与解码后的 RGBA SHA-256（= LXJ-454 账本 `rgba_sha256`）。`INPUT_HASH_MISMATCH: 0`。
- **STM 材质槽解析**：105 槽 / 96 个唯一 stem；**104 槽（95 个唯一 stem）解析到** `/Game/Replica/Textures/Map/`
  （82 个唯一 stem 取 `.dds`、13 个取 `.tif`；STM `.tif` 强制 TIF，STM `.tga` 走 `dds > tga`，基名 stem 大小写不敏感；
  Map 桶内无重复 `(stem, ext)`）；**1 槽未解析**：槽 96 `test4.TIF`（固定载荷中无该贴图，记为回退，不给它顶别的图）。
- **masked 判定（LXJ-486 改为客户端 TIF flag）**：解析成功的 STM 源名 `.tif/.TIF` → Masked；
  当前 13 个 resolved TIF 槽全部 masked（25/28/35/40/43/44/46/69/89/92/101/103/104），`.tga` 保持 base。
  旧的 `alpha_min<128 且半透明≤30%` 直方图近似命中 10 个，曾把 46/103/104 留在 Opaque；LXJ-485 固定客户端证据
  证明所有 TIF diffuse 材质都带 `0x10000000` flag，LXJ-486 已按客户端改正（见 `MAP-TEXTURE-V-TRUTH-17.md` §8）。
- **HFL 地面表**：70 条纹理表 / 55 个被 cell 表用到的槽；**33 个用到槽解析到贴图**（`tile_54-01__dds` 等，全部 64×64 DXT1），
  **22 个用到槽缺失**（13 个名为 `1` 的槽 1..11、13、14 + `tile_17_mou_a_01..09` 槽 54..62），共 **2,069 / 65,536 格（3.16%）**
  按旧 `bake_ground.py` 回退到最常用 tile（槽 0 `tile_54-01.tga` → `/Game/Replica/Textures/Map/tile_54-01__dds`）；逐槽记录在
  `ground_plan.json`。cell 低 14 位=槽、高 2 位=方向（0:48,709 / 1:5,207 / 2:5,815 / 3:5,805）。
- **地面 4 张图（`Saved/ReplicaMapMaterials/17/ground/`，由固定载荷 + 研究区 tile 载荷重烘）**：
  `ground_17_index.png` 256×256（R=atlas slot 0..54，G=direction）sha `51f03375…d18c1`；
  `ground_17_atlas.png` 512×512（8×8 槽，55 个 tile 原尺寸 64×64）sha `f2bcbaed…df110`；
  `ground_17_macro.png` 256×256 sha `50dc61e0…0a889`；`ground_17_shade.png` 513×513（`vch.bin` 按 16×16 对象块 33×33 展开）sha `9c765f5c…18a20`。
  **对旧已验收管线对照**（`Assets/Moxiang/tiles17/ground_17_*.png`）：index 与 shade **逐字节相同**；
  atlas / macro 仅 565 展开公式不同造成每通道 ±1（旧 `dds_to_png` 5/6-bit 展开 vs 新 LXJ-454 精确 RGBA），槽位/朝向一致。
- **UE 资产（都建在 `/Game/Replica/Map/17_Materials/`，共 104 个，`Content` 不入 git）**：
  4 个 `UMaterial`（`M_Map17_Base`、`M_Map17_Masked`、`M_Map17_Flat`、`M_Map17_Ground`）、4 张 `UTexture2D`
  （`Ground/T_Map17_Ground{Index,Atlas,Macro,Shade}`）、95 个贴图 `UMaterialInstanceConstant`（`Instances/MI_<stem>`）+
  `Instances/MI_unresolved`（父 `M_Map17_Flat`，给槽 96）。**未**在 `/Game/Replica/Map/17` 下建任何资产（LXJ-466 的
  `MATERIAL_ASSETS_CREATED: 0` 门禁保持）。
- **绑定**：pilot 在编辑器内完成并保存 12 条（2 母材质 + 4 地面贴图 + 1 地面材质 + 2 MIC + 槽 0/35 两个桶 + terrain；槽 0 =
  `jp_roof02.TGA`→`MI_jp_roof02`，槽 35 = `n_grass_002.tif`→`MI_n_grass_002`）；owner 批准关闭 GUI 编辑器后，官方
  `UnrealEditor-Cmd.exe -run=pythonscript` 全量 build：`MATERIALS_CREATED: 94 / MATERIALS_EXPECTED: 104 /
  MATERIALS_REGISTRY: 104 / MESHES_SLOT_SET: 103 / MESHES_OK: 105/105 / TERRAIN_OK: 1 / BUILD_FAILURES: 0 /
  MATERIAL_BIND_BUILD: PASS`；再跑一次 `MATERIALS_CREATED: 0 / MESHES_SLOT_SET: 0 / PASS`（幂等）。
- **重开编辑器后读回（`uepy`）**：`MESHES: 105 / SLOTS_OK: 105/105 / WORLDGRID: 0 / MIC_PARENT_MISMATCH: 0 /
  MIC_TEX_MISMATCH: 0 / MASTER_PROBLEMS: 0 / GROUND_PROBLEMS: 0 / TERRAIN_MATERIAL: PASS /
  ASSETS: expected=104 registry=104 missing=0 extra=0`；第一次 `RERUN_CHANGED: N/A (first verify)`，第二次 `RERUN_CHANGED: 0`；
  `LEDGER_SHA256: cb98a80a83ab4b721d92bc2d69a106ac29132e2757c4274ec4864a74b4264f18`；`MATERIAL_BIND: PASS`。
- **截图**：默认机位（8950,-6200,3900 yaw 0 pitch -2）`Saved/Screenshots/ReplicaMap17_materials_plaza.png`；
  同视角复拍 `ReplicaMap17_materials_plaza_2.png`；俯视 `ReplicaMap17_materials_overview.png`（能看清屋面朱红/墙窗/墙裙贴图）。
  默认机位正面偏暗（见盲区，灯光只是 LXJ-466 的 3 个脚手架）；把默认机位截图局部 ×8 提亮可见红色屋檐、白色窗格、
  墙裙与匾额，证明贴图已绑定。**已恢复 `L_Character` 与原相机**（-29,-265,116 yaw 90 pitch -6），`Status.ps1` windows none。

## 2. 数据侧规则（可复核）

| 项 | 规则 | 依据 |
| --- | --- | --- |
| 贴图解析 | 材质名取 basename → 去扩展名 → 小写；只在 `/Game/Replica/Textures/Map/`（`Saved/ReplicaTexture/assets.jsonl`）中找；STM `.tif` **只取 TIF**（固定客户端 AddTexture TIF 分支不试 DDS；TIF loader 翻行），STM `.tga` 取 `dds > tga`；HFL/其它回退仍 `dds > tif > tga`；多个同扩展候选/缺候选都记账 | 固定客户端 `SS3DRendererForMuk.dll` AddTexture（`FUN_64013670`）/ TIF loader（`FUN_6400ba70`）证据，见 `MAP-TEXTURE-V-TRUTH-17.md`；旧 `build_map_obj` 优先级只作历史参照 |
| masked | 固定客户端 TIF flag：解析成功的 STM 源名 `.tif/.TIF` → Masked；`.tga` → Base | 固定客户端 AddTexture TIF 分支 0x10000000 + MaterialBuilder 传播 + render test；见 `MAP-TEXTURE-V-TRUTH-17.md` §7B/§8（旧 alpha_min<128/半透明≤30% 直方图规则已退役） |
| HFL cell | 值低 14 位=纹理槽（0..69），高 2 位=方向 0..3（0/90/180/270） | 研究区 `Reports/scene-semantics.json`；`Tools/bake_ground.py` |
| 地面图 | index 256×256 / atlas 8×8×64 / macro 256×256 / shade 513×513；缺失 tile 用最常用槽（槽 0）像素 | 旧 `bake_ground.py`；index/shade 与旧已验收图逐字节相同、atlas/macro ±1 |
| 地面 UV | material 内 `uv = WorldPosition.xy * (1/51200, -1/51200)`（地形 mesh 是 identity 世界 cm；UE 位置=(clientX,-clientZ,height)），cell = frac(uv*256)，方向变换照旧 `make_client_ground_material`（swap/flip、atlas 内缩 1/128、导数平滑、25–200 m macro 过渡、VCH shade 相乘） | 旧 `Tools/build_moxiang_map.py:619-850`（只读参照）；本卡不改网格/数据账（LXJ-466 terrain UV0 为 0） |

## 3. 材质/贴图资产

- `/Game/Replica/Map/17_Materials/M_Map17_Base`：`TextureSampleParameter2D(BaseTex)` RGB→BaseColor；Constant 0.8→Roughness；two-sided。
- `M_Map17_Masked`：同上 + A→OpacityMask，`BLEND_MASKED`，`opacity_mask_clip_value = 200/255`（客户端 `DEFAULT_ALPHA_REF_VALUE=200`，见旧 `place_objects.py`）。
- `M_Map17_Flat`：Constant3Vector(0.18,0.17,0.15)→BaseColor；Roughness 0.9；two-sided。只给 `MI_unresolved`（槽 96）用。
- `M_Map17_Ground`：旧 `M_Moxiang_Ground` 节点图复刻（70 个表达式，4 张 TextureSample），唯一改动是 UV 来源：`WorldPosition` 的 `XY`
  输出 × Constant2Vector(1/51200, -1/51200)；Roughness 0.9。
- 地面贴图导入设置（同旧地面注释理由）：index = `srgb=False, filter=Nearest, TC_HDR, TMGS_NO_MIPMAPS`；shade = `srgb=False, TC_HDR,
  TMGS_NO_MIPMAPS`；atlas/macro = `srgb=True, TC_DEFAULT, TMGS_SIMPLE_AVERAGE`（旧坑 `TC_VECTOR_DISPLACEMENTMAP` 采样恒 0，见 gotcha #134）。
- 104 个资产 = 4 材质 + 4 地面贴图 + 95 贴图 MIC + 1 未解析 MIC；`Materials_REGISTRY: 104`、`missing=0/extra=0`。

## 4. 复现命令与期望输出

```powershell
py Tools\replica_map_materials.py --verify-inputs
# INPUT_HASH_MISMATCH: 0
# MATERIALS: 105 / RESOLVED: 104 / MISSING: 1
#   MISSING_SLOT: 96 test4.TIF (stem test4)
# INPUTS: PASS

py Tools\replica_map_materials.py --plan
# STM_SLOTS: 105 / UNIQUE_STEMS: 96 / RESOLVED_UNIQUE: 95 / MISSING_UNIQUE: 1 / MASKED: 13
# HFL_SLOTS: 70 / HFL_USED: 55 / HFL_MISSING: 22 / HFL_MISSING_CELLS: 2069
# MIC_COUNT: 95 / PLAN: PASS

py Tools\replica_map_materials.py --bake
# GROUND_INDEX: 256x256 sha256 51f033751d37ec6a04c2cf1b85802ff97377357bb1aa0c39957beaec9aed18c1
# GROUND_ATLAS: 512x512 sha256 f2bcbaed13bd27b2089ffaaa9472b7f92de19404477d15a33c0d2cb3d07df110
# GROUND_MACRO: 256x256 sha256 50dc61e0982b1249bf722576c75dc772ad5f03cefbd4ff7898879e3b5690a889
# GROUND_SHADE: 513x513 sha256 9c765f5c3f5596b4a217a3622cf1de78141368b83402c288fc92065c23618a20
# GROUND_ATLAS_TILES: 55/64 / GROUND_FALLBACK_CELLS: 2069 / GROUND_MISSING_SLOTS: 22 / BAKE: PASS

py Tools\replica_map_materials.py --verify
# RERUN_CHANGED: 0
# PLAN_SHA256: 35a57c835edffb1d9a7b048213dcbd6d8c31fd608828c877e6c0cd13dd55d9af
# MATERIAL_PLAN_VERIFY: PASS

'{"mode":"pilot"}' | Set-Content Saved\ReplicaMapMaterials\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/replica_map_materials.py
# PILOT_CREATED: … / PILOT_SLOT_CHANGED: … / PILOT: 12/12 saved, 0 failed / PILOT: PASS

# 全量（owner 批准后关闭 GUI 编辑器）：
& 'C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe' 'C:\Users\tk\Desktop\lingxujie\LingXuJie.uproject' -run=pythonscript -script='C:\Users\tk\Desktop\lingxujie\Tools\replica_map_materials.py' -unattended -nosplash -nop4 -stdout -FullStdOutLogOutput
# MATERIALS_CREATED: 94 / MATERIALS_EXPECTED: 104 / MATERIALS_REGISTRY: 104
# MESHES_SLOT_SET: 103 / MESHES_OK: 105/105 / TERRAIN_OK: 1 / BUILD_FAILURES: 0 / MATERIAL_BIND_BUILD: PASS
# 再跑一次：MATERIALS_CREATED: 0 / MESHES_SLOT_SET: 0 / PASS

'{"mode":"verify"}' | Set-Content Saved\ReplicaMapMaterials\17\command.json -Encoding ASCII
& 'C:\Program Files\Git\bin\bash.exe' Tools\uepy.sh Tools/replica_map_materials.py
# MESHES: 105 / SLOTS_OK: 105/105 / WORLDGRID: 0
# MIC_PARENT_MISMATCH: 0 / MIC_TEX_MISMATCH: 0 / MASTER_PROBLEMS: 0 / GROUND_PROBLEMS: 0
# TERRAIN_MATERIAL: PASS / ASSETS: expected=104 registry=104 missing=0 extra=0
# RERUN_CHANGED: 0   LEDGER_SHA256: cb98a80a83ab4b721d92bc2d69a106ac29132e2757c4274ec4864a74b4264f18
# MATERIAL_BIND: PASS

py Tools\audit_data.py      # skill doc : matches FIXED_PAYLOAD_17
py Tools\preflight.py       # PREFLIGHT: ready
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh   # RESULT: 0
& 'C:\Program Files\Git\bin\bash.exe' Tools/audit_tooling.sh   # RESULT: clean
py Tools\harvest_skill.py --check   # class register is up to date
```

`Saved/ReplicaMapMaterials/17/commandlet_build_{1,2,3}.log`、`commandlet_smoke.log` 是 commandlet 原始 stdout 日志（本地）。

## 5. 执行记录

1. 写卡、`py Tools/preflight.py` → ready（`current.json` `in_progress`、`next_task` = 本卡）。
2. 数据侧：`--verify-inputs`/`--plan`/`--bake`/`--verify` 全 PASS；新地面图与旧已验收图对照（index/shade 相同、atlas/macro ±1）。
   纯 Python 实测 1.6–1.9 s/次（95 张贴图解码）。
3. pilot（真实编辑器内）：第一次 `TextureFactory.set_editor_property("srgb")` 抛错（UTextureFactory 无 srgb 属性，SRGB 在
   `FImportImage`，不在 factory；源码 `TextureFactory.h:23`）→ 删除该调用；第二次 `PILOT: 12/12 saved, 0 failed / PASS`
   （`PILOT_CREATED: 7` 因 2 个母材质已在第一次建好；`PILOT_SLOT_CHANGED: 3`）。
4. owner 2026-12-16 在会话里批准关闭 GUI 编辑器（`editor_restart.py --action close --owner-approved --reason ...` 已记录）。
5. commandlet 冒烟（`Saved/scratch/material_cmdlet_smoke.py`）：Material/Expression/connect/recompile/save、MIC parent/save、
   property-input 读回全部可用；**`delete_directory` 在同进程里因对象仍加载失败**（ObjectTools.cpp:4045 handled ensure；
   文件残留到进程退出后手工删除）。结论：commandlet 里不删已加载资产。
6. commandlet 全量 build 第 1 次：`make_ground_material` 读回用 `get_material_used_textures` 在 commandlet 里返回 **0**
   （探针：同一材质 `get_material_expressions` 70 个表达式、4 个 TextureSample 贴图，used=0）→ 改用官方
   `get_material_expressions` 读 TextureSample 的 `texture` 属性（编辑器/commandlet 都可用）；第 2 次
   `MATERIALS_CREATED: 94 … MATERIAL_BIND_BUILD: PASS`；第 3 次 `CREATED: 0 / SLOT_SET: 0 / PASS`。
7. 重开编辑器（`EditorGuard -Action restart` + `SetupLayout`），`uepy` verify 两次：第一次 `RERUN_CHANGED: N/A`、第二次 `0`，
   台账 sha 见 §1；截图默认机位 + 俯视；A/B 诊断（旧 M_LZ 材质、旧 mesh、翻法线探针材质）后全部还原（槽 0/3 复原、
   探针材质 GC 后删除、探针 actor 销毁、回 `L_Character` 与原相机）。
8. 日志白名单新增两条本次诊断产生的已查清记录（ObjectTools.cpp:4045 两行、`DeleteDirectory: Not all assets were deleted.`
   一行，原因同上，均注明是 scratch 探针；主资产根 104/104 复核通过）。

## 6. 覆盖范围与盲区

- **覆盖**：5 个冻结输入 + tile 载荷/解码 RGBA 哈希；105 个 STM 槽 / 70 个 HFL 槽的解析与缺失清单；4 张地面图的像素/计数/哈希/重跑确定性
  与旧已验收图的逐字节/±1 对照；104 个 UE 资产存在/类/数量/额外资产；105 个桶每桶 1 槽且槽材质 = 计划 MIC；MIC 父材质与 BaseTex 参数；
  terrain 槽 0 = 地面材质且其图引用 4 张地面贴图；重复 build/verify 幂等；截图与现场恢复。
- **盲区**：
  - **贴图身份**：STM 材质名在客户端引用 `.TGA/.TIF`，本卡按同 stem 的 `.dds/.tif` 候选解析（研究区同规则），不是已证明的运行时加载身份；
    `test4.TIF`（槽 96）固定载荷无文件，绑定到 `MI_unresolved`（Flat 兜底），不是原貌。
  - **masked 语义**：STM 材质 `flag`/`transparency` 字段语义未解码；alpha 统计阈值是视觉近似（见 §1），没有客户端运行对照。
  - **HFL 缺失 tile**：22 个用到槽（2,069 格，3.16%）用槽 0 tile 回退，不是原图。
  - **地面 UV**：由 WorldPosition 推出（地形是 identity 世界 cm），不是网格 UV；方向/接缝/亚米级错位只由截图与旧图对照证明。
  - **视觉/光照**：材质只有 base color + roughness 近似，不声称客户端光照/透明混合/法线/高光/双面语义。
    本卡当时的「默认机位正面偏暗」已由 **LXJ-468（2026-12-16）查明并修复**：根因是 STM 绕序与源顶点法线相反
    （105 桶 99.91% 采样；旧 OBJ 管线反写面、新 glTF 管线没反写），已反写绕序重导 105 桶（`WINDING_MISMATCH: 0`）并
    验证材质绑定仍在（`SLOTS_OK: 105/105 / MATERIAL_BIND: PASS`）。L_ReplicaMap17 在 LXJ-469（2026-12-16）加了
    17 盏 `GX_LIGHT` 点光 + UE 原生 Sun/SkyLight/SkyAtmosphere/RimLight/PostProcess/HeightFog
    （见 `MAP-LIGHTING-17.md`；关卡共 129 actor），灯光/天空按 owner 指示用 UE 原生配方，不逐值复刻客户端。
  - **地面图对照**只到旧已验收 PNG（index/shade 相同、atlas/macro ±1），不是客户端运行画面；GUI 编辑器内 pilot 的资产保存会产生缩略图
    （实测 12 条正常），全量 104 条走 commandlet（CPU，无缩略图）；`Content` 新资产不入 git，按 §4 重建。

## 7. 下一步

- 17 盏 `GX_LIGHT` / UE 原生氛围已由 LXJ-469（2026-12-16）完成；默认机位正面偏暗的绕序根因已由 LXJ-468 修复（见 §6）；
- Map 域 MOD 摆件已由 LXJ-470（2026-12-16）完成（121 摆件，见 `MAP-OBJECTS-17.md`）；CHR 特效已由 LXJ-471 完成（32 actor，见 `MAP-FX-17.md`）；
  剩余 4 个 `Map_17_*`（调研记录，本卡不摆）、
  STM collision blob、PlayerStart/可走性/PIE 另卡；
- 其余 71 张图 / 19 号图按固定载荷管线铺开。

## 8. 改动文件

- 新增：`Tools/replica_map_materials.py`、`Docs/MAP-MATERIALS-17.md`、`Docs/tasks/LXJ-467-map-materials-17.md`。
- 修改：`Docs/SKILL-MAP-RECON.md`、`Docs/DATA-MAP.md`、`Docs/MAP-IMPORT-17.md`、`Docs/MAP-REBUILD-17.md`、`Tools/audit_data.py`
  （SKILL 漂移 token）、`Assets/Map/log_allowlist.json`（2 条，本次诊断）、`Docs/workflow/lessons.json` + `Docs/WORKFLOW-CORE.md`
  （retro 2 条）、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`。
- 本地（不入 git）：`Saved/ReplicaMapMaterials/17/**`、`Saved/Screenshots/ReplicaMap17_materials*.png`（+ 诊断图
  `ReplicaMap17_ab_oldmaterial.png`/`ReplicaMap17_ab_oldmesh.png`/`ReplicaMap17_probe_normalflip.png`）、
  `/Game/Replica/Map/17_Materials/**`（104 资产）。
