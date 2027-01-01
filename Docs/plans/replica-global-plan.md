# 灵虚界复刻全局规划（2026 已装版基准）

> 状态：现行（2026-12-31，LXJ-747）；取代 `Docs/plans/original-client-replica-plan.md`（P0–P4 样张阶段）成为**全局路线与进度口径**；旧计划及其台账保留为历史证据与契约引用，不再作为全局进度真源。  
> owner 决策：2026-12-31 会话指令「要，基准选2026已装版」→ `Docs/DECISIONS.md` **D41**（修订 D38）。  
> 机器真源：`Docs/plans/replica-coverage.json`；人看：`Docs/REPLICA-COVERAGE.md`（由 `Tools/replica_coverage.py --write` 生成）。  
> 运行时观察申请：`Docs/plans/runtime-observation-checklist.md`；研究区 blocked 域解阻计划：`Docs/plans/research-unblock-plan.md`（LXJ-763；门禁 `py Tools/audit_research_unblock_plan.py --self-test`）。

## 0. 一句话

**以本机已装 2026 版客户端为唯一验收基准，用一张覆盖矩阵（单元 = 客户端功能单元）记录"复刻到哪了"，按玩家真实流程分 M0–M3 里程碑推进；证据优先用原版静态提取数据（m00580），静态查不到的进 owner 批准的运行时观察批次，批量资产走确定性导入管线。**

---

## 1. 基准：2026 已装版（D41）

- **验收基准**：本机已装 2026 版客户端 `C:\MoyoI\新墨香`，`MHVerInfo.ver` = `CNMX26122301 15090101`。以后说「跟原作一样」= 跟这个客户端一样。
- **等价解码证据源**：研究区固定源 CN2025（`C:\Users\tk\Desktop\mx\MXCN_241028.exe`，SHA-256 `e4435753…335b`）。已证与 2026 逐字节相同的条目，直接沿用研究区已落盘的解码/提取证据；逐字节不同的条目不得沿用 2025 载荷冒充 2026。
- **已证差异（LXJ-748 台账 `Assets/OriginalClient/manifests/baseline-diff-2026.json`，`py Tools/baseline_diff_2026.py --check`）**：两侧 7 包逐条重算——共享 17,752 条载荷 SHA-256 **全部一致**（`shared_diff=0`）、仅 2025 = 0、仅 2026 = 543 条（Map 117 `xmas*`、Character 386 `costume_wing_*` 等、monster 23 `m000..` 等、Pet 17 `p034..` 等；按扩展名 anm 25 / chx 16 / map 2 / mod 311 / tga 176 / tif 13）。版本：2026 `CNMX26122301 15090101`、2025 `CNMX24102402 15090101`。
  - 包级文件哈希：`NPC.pak`、`Titan.pak` 两侧完全相同；`Map/Character/monster/Pet` 因新增条目而不同；`Effect.pak` 文件哈希不同但 1,729 条载荷逐条一致（原因未查明）。
  - 543 条 2026 差异条目**用途未逐条鉴定**（见 `only_in_2026` 清单）。
- **已证散文件差异（LXJ-752 台账 `Assets/OriginalClient/manifests/baseline-diff-2026-loose.json`，`py Tools/baseline_diff_2026_loose.py --check`；排除 `*.pak`）**：2025 5,024 文件 / 2026 5,255 文件；共享 5,020（**一致 4,937 / 不同 83**）；仅 2025 = 4（`$PLUGINSDIR` 安装器残留）；仅 2026 = 235（`Data` 4、`GameGuard` 32、`Image` 107、`Ini` 3、`Resource` 76、`ServerSet` 12、`Sound` 1）。
  - 83 个不同共享文件含：**22/110 张 C03 数据表**（`ItemList`/`SkillList`/`MonsterList`/`ModList_M/W`/`AvatarEquip`/`Dealitem`/…）、`Sound/SoundList.bin`、`Ini/ServerList.bin`、`Image/*.bin` 与 `InterfaceScript` 若干、3 个 `SS3D*.dll`、exe、`MHCN.ini` 等。
  - 前端面板布局 bin：`ServerListDlg.bin`、`IDDlg.bin`、`IDDlg_N.bin`、`NumberPad.bin`、`CharMakeNewDlg.bin`、`CharSelectDlg.bin` 为**共享一致**；**`IDDlg_N2.bin` / `IDDlg_N3.bin` 为 2026 独有**（only_in_2026；LXJ-753 更正，LXJ-739 登录框已按 2026 基线用 `IDDlg_N3`）。
  - 后果：凡以 CN2025 散文件（数据表/UI 脚本/贴图）为依据的单元，`baseline_2026` 记 `differs`（已证不同）或 `pending_diff`（未逐项核对），**不得当 2026 一致**；需按 2026 重取/核对后再升级。
- **差异用途鉴定（LXJ-753，`Assets/OriginalClient/manifests/diff-triage-2026.json`，`py Tools/triage_diff_2026.py --check`）**：861 条差异 100% 归类 30 类（名称/目录/结构证据；未运行客户端）——pak：Map 117 xmas 活动、Character 317 costume_parts + 35 wings + 12 set_equip + 15 slime + 7 bluesnake、monster 23、Pet 17；仅 2026 散文件：InterfaceScript 42、MonsterScript 65、GameGuard 32、ServerSet 12、MunpaMark 31、UnionMark 12、Image 2D 22（含 4 张 `*_soft_atlas.tga`）、Resource 数据表 6、EffectScript 5、Data 4、Ini 3、圣诞 BGM 1；不同共享散文件：C03 表 22、Image 2D 18、InterfaceScript 14、Image/*.bin 13、root 二进制 9、Resource 其他 4、SoundList、ServerList.bin、GameGuard.ini。用途是命名推断，不是已验证的运行时行为。
- **逐单元基线核对（LXJ-754，`Assets/OriginalClient/manifests/unit-baseline-2026.json`，`py Tools/unit_baseline_reconcile.py --check`）**：9 个 pending_diff 单元的散文件探针——`identical` 2（M3.VIDEO.INTRO：`Image/Movie/Intro.avi` 两侧一致；X.IMPORT.AUDIO：12 MP3 + 4 WAV 探针一致）、`differs` 7（M0.FRONT.PANELS〔`image_msg.bin`/`image_path.bin`/`2D/6.tif` 不同 + `IDDlg_N3` 仅 2026〕、M0.FLOW.STATE_MACHINE〔`IDDlg_N3` 仅 2026〕、M2.UI.WINDOWS、M3.NPC.SHOPS、M3.PET.TITAN、M3.CHARACTERS.ALL、X.IMPORT.TEXTURES〔18 张 tif〕）、M0.FLOW.ENTER_WORLD → `n/a`（离线适配）；5 个 M1 原型单元（COMBAT/MONSTERS/LOOT_INVENTORY/PROGRESSION/HUD）仍 `pending_diff` 并补注 2026 对应表差异。`differs` 只说明原版文件不同，**尚未按 2026 重取**。
- **22 张不同 C03 表的 2026 重新解码对照（LXJ-755，`Assets/OriginalClient/manifests/c03-tables-2026-diff.json`，`py Tools/c03_tables_2026_diff.py --check`）**：两侧解码 shape 对照——行数合计 140,878→145,997、共同行 107,515（only25 33,363 / only26 38,482）；行数增 18 / 减 2 / 同 2；`version_base` 15042016→20230131 6 张；列数变 2 张（`ItemList` 61→63、`AutoHuntingInfo` None→5）；行内容几乎全变 `TCImgList`、`ItemList`（common=0）。只做 shape 级对照，不命名列/不解释字段语义。
- **前端 UI 文本/路径/atlas 2026 差异（LXJ-756，`Assets/OriginalClient/manifests/ui-data-2026-diff.json`，`py Tools/ui_data_2026_diff.py --check`）**：`image_msg.bin` 1,422→1,939 ids（仅 2026 517、改 18；前端 19 个文本 id 中 18 个一致、1698 仅 2026 已按 LXJ-739 用）；`image_path.bin` 243→288 ids（改 6 行：138/141 尺寸、239–242 路径顺移）；`Image/2D/1.tif`（`T_CharMakeAtlas` 源）像素差 154,778/1,048,576（14.76%）、`6.tif`（page 201）45,562（4.35%）。只记差异，**未按 2026 重取**。
- **19 号图（玉门关）数据侧（LXJ-757，`Tools/replica_map_convert.py --map 19` → `Saved/ReplicaMap/19/`）**：沿用 LXJ-465（17 图）流程并参数化 `--map`（默认 17 行为/账不变）——`INPUT_HASH_MISMATCH: 0`（11 输入）、`CONVERT: PASS`（STM 590 对象 / 60,584 顶点 / 58,567 面 / 28 材质槽 / collision 80,380 B；HFL 513×513 采样 / 512×512 面 / 65,536 格 / 39 纹理槽；VCL 60,584、VCH 278,784；MAP 20 GX_OBJECT〔hwalo01.chr×4、19_water.chr×3、b_grass_01.chr×1、bandi.chr×12〕/ 0 灯 / 0 触发 / **无 GX_ZONE 段 = 0 区**）、`MAP_CONVERT_VERIFY: PASS`（OOB 0、alpha 非 FF 0、顶点色不匹配 0、bbox 出界 0、RERUN_CHANGED 0、LEDGER_SHA256 `3b7e04d4…`、绕向-法线一致 97.99%）；与研究账 `scene-semantics-records.jsonl`（19.stm/19.hfl）与 `map-transform-objects.jsonl`（19.map 20 行）逐项对账。**未导入 UE / 未建关卡**（`M1.MAP19.SCENE` → `extracted`）；19 台账的 `Docs/replica-manifest.json` 按当前哈希 `883c4cfb…` 冻结（与 17 旧 pin 不同 = 研究区漂移，既有 BLK-001）。
- **19 号图 UE 几何导入 / 读回 / 验证关卡（LXJ-758，`Tools/replica_map_verify.py` / `replica_map_import.py` `select_map("19")`；`Tools/replica_map19_verify.py`）**：参照 LXJ-466 参数化 `--map`（默认 17 契约不变）——pilot 12/12 PASS（运行中编辑器，11 桶 + terrain）→ owner 批准关闭 GUI 编辑器 → 官方 commandlet 全量 `IMPORTED: 29/29 / IMPORT_FAILED: 0 / MATERIAL_ASSETS_CREATED: 0 / IMPORT: PASS`（重跑 `RUN_IMPORTED: 0`）→ 建 `L_ReplicaMap19`（`LEVEL_MESH_ACTORS: 29 / LEVEL_SCAFFOLD_ACTORS: 3 / LEVEL_MESH_MISMATCH: 0 / LEVEL_RERUN_CHANGED: 0`）→ 重启编辑器读回 `MAP_IMPORT_VERIFY: PASS`（STATICMESH 29、MISSING/EXTRA 0、CLASS/TRIANGLE/VERTEX/BOUNDS/UV/WINDING/SLOT/COLOR_PRESENT/TERRAIN_UV/API 全 0、RERUN_CHANGED 0、verify LEDGER_SHA256 `7b8b066b…`；19 VCL 非全白 → `has_vertex_colors=True` 通过）→ level reopen PASS 并恢复 `L_Character` 默认视角（截图 `Saved/Screenshots/ReplicaMap19_geometry.png`）。**未做**19 灯（19.map 无灯）、GX_OBJECT `.chr`/9 只怪、碰撞/PlayerStart/PIE（材质/贴图绑定见 LXJ-759）；`M1.MAP19.SCENE` → `readback_verified`。
- **19 号图材质/贴图绑定（LXJ-759，`Tools/replica_map_materials.py --map 19` + `Tools/replica_map19_materials.py`）**：参照 LXJ-467/483 参数化 `--map`（默认 17 常量/账/输出不变）——`--map 19` `INPUT_HASH_MISMATCH: 0`、`PLAN: PASS`（STM 28 槽 / 21 唯一 stem 全解析、7 TIF 唯一 stem masked、`.tga` 14 stem dds base；HFL 39 槽 / 36 用到 / 0 缺失、0 缺失格；MIC 21）、`BAKE: PASS`（4 张 ground_19 PNG，36/64 tile）、`MATERIAL_PLAN_VERIFY: PASS`（RERUN_CHANGED 0、PLAN_SHA256 `6aea1082…`）；运行中编辑器 pilot 12/12（9 资产）→ owner 批准关编辑器 → 官方 commandlet 全量 `MATERIALS_CREATED: 21 / MATERIALS_EXPECTED: 30 / MATERIALS_REGISTRY: 30 / MESHES_SLOT_SET: 26 / MESHES_OK: 28/28 / TERRAIN_OK: 1 / MATERIAL_BIND_BUILD: PASS`（重跑 `CREATED: 0`）→ `/Game/Replica/Map/19_Materials/` 30 资产（4 母材质 + 4 地面贴图 + 21 MIC + MI_unresolved）→ 重启编辑器 verify 两次 `MATERIAL_BIND: PASS`（MESHES 28、SLOTS_OK 28/28、WORLDGRID 0、ASSETS expected=30 registry=30 missing=0 extra=0、RERUN_CHANGED 0、LEDGER `18544b52…`）→ 几何 verify 回归 `MAP_IMPORT_VERIFY: PASS`；截图 `Saved/Screenshots/ReplicaMap19_materials.png` / `ReplicaMap19_materials_close.png` 并恢复 `L_Character` 默认视角；19 用到的 28 STM + 39 HFL 贴图全部 Map.pak 共享条目（2026 逐字节一致）。未做：19 灯/雾/后处理、GX_OBJECT `.chr`/9 只怪、碰撞/PlayerStart/PIE。
- **19 号图 GX_OBJECT `.chr` 摆件（LXJ-760，`Tools/replica_map19_objects.py`）**：19.map 20 条 `GX_OBJECT` 全是 `.chr`（hwalo01×4 火盆+火焰卡 / 19_water×3 水面 / b_grass_01×1 草片 / bandi×12 荧光片）——16 输入冻结、CHR→MOD/ANM、4 模型 → 4 glTF（16 图元 / 376 顶点 / 88 三角；`EXPORTER_EQUIVALENCE: PASS (hwalo01, 19_water)`；`PLAN_SHA256 86e7586b…`）→ `/Game/Replica/Map/19_Objects/` 10 资产（4 StaticMesh + 5 MIC + `M_Map19_Fire`，运行中编辑器 ≤12 内建）→ `L_ReplicaMap19` 20 个 `MX_OBJ_*` actor（`LEVEL_ACTORS: 29 / LEVEL_PROPS: 20 / SCAFFOLD: 3` = 52；`OBJECTS_BUILD/VERIFY: PASS`、`RERUN_CHANGED: 0`、`LEVEL_REOPEN: PASS`、`LEVEL_MANIFEST a9e66840…`）→ 几何 `MAP_IMPORT_VERIFY: PASS`、材质 `MATERIAL_BIND: PASS` 回归；截图 `ReplicaMap19_objects.png`（火盆+火焰）/ `_close` / `_water`（盆地水面）并恢复 `L_Character` 默认视角。摆放按客户端规则（APPLY_HFIELD 5 行 HFL / 表 y 15 行；yaw=(180−deg)%360；cast_shadow=EFFECT 反向）；静态 bind 姿态，ANM 动画（hwalo01 UV 16 帧 / b_grass_01 UV 80 帧 / 19_water 顶点 100 帧 / bandi 位置 450 帧）只记录未复刻（下一候选 map19_object_anim）；「9 只怪」固定源无刷点未做。
- **19 号图 CHR 动画 part 1/2（LXJ-761，`Tools/replica_map19_objects.py` 扩展）**：ANM 全量键 → 3 张数据贴图（`T_Map19_WaterWave` 36×100 R=(dz+32)/64×255；`T_Map19_BandiPathA/B` 2×450 16-bit hi/lo；TC_HDR/no-mips/nearest/sRGB 关）+ `anim_plan.json`（`flame_uv_order 16/16`、water 36×100、bandi 2×450，`ANIM_MATCH: PASS`、`PLAN_SHA256 01310f0a…`）；glTF 加 `TEXCOORD_1`（19_water 顶点索引 / bandi quad / b_grass_01 `quad*64+{0,63}` 顶=1）→ 4 网格原地重导（`mesh_imports.json`）；`sheet_uv` 行序 `row=(rows−1−row_fmod)/rows` 按 ANM `pf00`（帧 0..3=v 高半）→ `FIX_FIRE_MATERIAL (row_order)`；`M_Map19_WaterWave`（WPO z=`R*64−32`）/`M_Map19_BandiPath`（16-bit 解码 → 局部 `(−dx,dz,dy)` → `MaterialExpressionTransform` Local→World → WPO）两母材质 + `MI_19_water`/`MI_ban` 改父；运行中编辑器 11 资产 ≤12（`/Game/Replica/Map/19_Objects` 共 15）→ `ASSETS_BUILD: PASS`（次跑 `RERUN_CHANGED: 0`、ledger `92a91e33…`；首跑 `anim_master_ok` 把 BaseTex 默认 `DefaultTexture` 计入引用误报，改 `_texture_refs_without_base_param` 后 PASS）→ `verify` ×2 `OBJECTS_VERIFY: PASS`（`RERUN_CHANGED: 0`、ledger `5b068c55…`；`ANIM_TEXTURES 3/3 / ANIM_MASTERS 2/2 / UV1 PASS / REGISTRY 15/15`）→ 回归 `LEVEL_REOPEN` / `MAP_IMPORT_VERIFY` / `MATERIAL_BIND` PASS；截图 `ReplicaMap19_anim_{water,flame,bandi}_{a,b}.png` + `_bandi_view.png`（两帧像素差 6.14% / 25.90% / 3.62%，bandi teal 方块移走）。草 UV 摆动（UV1 已预置）下一卡 LXJ-762。
- **19 号图 CHR 动画 part 2/2 —— 草 UV 摆动（LXJ-762，`Tools/replica_map19_objects.py` 扩展）**：`bake_grass` → `T_Map19_GrassSway` 448×80（列=quad*64+k `lerp(du_left,du_right,k/63)`、行=帧 0..79；`R=du/0.0625×255`，du=ANM.u−f0 ∈ [0, 0.05906]，底顶点/dv 不动，f79==f0；TC_HDR/no-mips/sRGB 关/双线性；`ANIM_MATCH: PASS (…, grass_keys 7x80)`、`ANIM_TEXTURES: 4`、`PLAN_SHA256 f5d7fb0d…`）；masked 母材质 `M_Map19_GrassSway`（`M_Map19_Masked` 克隆：BaseTex→BaseColor+OpacityMask、clip 200/255、Roughness 0.8、two_sided；BaseTex UVs = `TexCoord0 + (R×0.0625×TexCoord1.y, 0)`，采样 `((TexCoord1.x+0.5)/448,(frame+0.5)/80)`，`frame=fmod(floor(Time*30),80)`；`grass_master_ok` 图读回）+ `MI_n_grass_001`/`MI_n_grass_002` 改父；4 资产 ≤12 运行中编辑器（`/Game/Replica/Map/19_Objects` 共 17）→ `ASSETS_BUILD: PASS`（次跑 `RERUN_CHANGED: 0`、ledger `9af6fd99…`）→ `verify` ×2 `OBJECTS_VERIFY: PASS`（`RERUN_CHANGED: 0`、ledger `37ac968a…`；`ANIM_TEXTURES 4/4 / ANIM_MASTERS 3/3 / UV1 PASS / REGISTRY 17/17`）→ 回归 `LEVEL_REOPEN` / `MAP_IMPORT_VERIFY` / `MATERIAL_BIND` PASS；地下机位截图 `ReplicaMap19_anim_grass_a/b.png`（草埋地 + 地形阴影，弱旁证）。19 号图 4 个 CHR 的 ANM 动画至此全部复刻。
- **研究区 blocked 域排解阻计划（LXJ-763，`research_unblock_supply`）**：`Docs/plans/research-unblock-plan.md` + `research-unblock-plan.json`（closed shape）+ `Tools/audit_research_unblock_plan.py`（只读交叉校验研究区 `Docs/replica-manifest.json` dispatch 与覆盖矩阵；`--self-test` 负例 10/10）——4 个 blocked scope / 6 blockers / 7 candidates（static_research 3：U-EFF-1 BEFF 语法引用普查、U-UI-1 220 脚本窗口控件树模型、U-TAB-1 110 表候选列语义；owner 4：U-EFF-2 / U-UI-2 / U-TAB-2 运行时观察 + U-NET-1 动态抓包或解壳，均未批准未执行）/ gated_units 5（`M3.EFFECTS`、`M2.UI.WINDOWS`、`M3.NPC.SHOPS`、`M2.CATALOG.TABLES`、`M3.PET.TITAN`）；verdict：effect/ui/data = `static_partial_possible`、`network_protocol` = `owner_required`（无静态路径、不阻塞离线单元）；`X.RESEARCH.SUPPLY` verify 改指本门禁（`RESEARCH_UNBLOCK_PLAN: PASS scopes=4 blockers=6 candidates=7 static=3 owner=4 gated_units=5`）；不改研究区、不解阻、不运行原客户端/不联网/不绕过保护。
- **前端 UI 数据 2026 重取（LXJ-764，`ui_atlas_2026_reextract_apply`）**：按 D41 对 LXJ-756 的 4 个 UI 数据文件做决定并执行——`Image/2D/1.tif` → 2026 重取（`Tools/ui_atlas_2026_apply.py --write/--check`：`Assets/UI/char_make/T_CharMakeAtlas.png` `d6d21c8f…` → `d3ee52fa…`，294,913 B；台账 `Assets/OriginalClient/manifests/ui-atlas-2026-apply.json`；用到 40 个 atlas rect 内差**全在 alpha**：对话框底（创建/服务器列表）89,431/97,639 px（86,625 px α+16 179→195）、选角/二级密码底 60,486/67,620 px、按钮/关闭/数字键/顶钮角 6–9 px α→0，RGB 0 差；用到 rect 外 4,043 px 有 RGB 差，整图随 2026）；`Tools/prepare_charmake_atlas.py` 默认源改 2026 已装客户端；`Tools/build_charmake_atlas.py`（uepy，官方 AssetImportTask+TextureFactory，UI 档案 + `Saved/ui_atlas_import_stamp.json`）重导 `/Game/UI/CharMake/T_CharMakeAtlas`（首跑 imported=1、次跑 up to date）；官方 `AssetExportTask`+`TextureExporterPNG` 导出回读 == 2026 PNG 1,048,576/1,048,576 像素（vs 2025 差 154,778 px）；`Image/2D/6.tif` 裁剪格 (751,0)-(769,36) 2026 字节相同 → `T_LoginCheckbox` 不变；`image_msg.bin` 用到 35 id：34 same + 1698 only_2026（已用），18 个改动 id 未用；`image_path.bin` index 201 同 → 不改文本/路径；PIE L_Login 改前/改后 `LOGIN_PANEL: PASS failures=0` + SlateInspector 服务器列表截图 `LXJ764_login_before/after.png`（面板区 66,219 px 符合 α 179→195 合成模型）；`Docs/CREATION-UI-ATLAS.md` §2 同步；新覆盖单元 `X.APPLY.UI_2026`（readback_verified；verify `py Tools/ui_atlas_2026_apply.py --check`）；未重烤 Shipping（PACKAGE STALE 预期）；`M0.FRONT.PANELS` 保持 `differs`（注明已按 2026 取/核）。
- **C03 表 2026 下游重接（LXJ-765，`c03_tables_2026_downstream`）**：按 D41 把 22 张 2026 不同的 C03 表接入下游——`Tools/c03_tables_2026_downstream.py`（`--write/--check`；重解 110 表 2026 字节：88 张 2025/2026 sha 相同且 2026 shape == `c-c03.json`、22 张 2026 shape == LXJ-755 且 2025 shape == c-c03）→ 派生源 `Assets/OriginalClient/manifests/c03-shape-source-2026.json` + 2026 staging `Assets/OriginalClient/staging/c03-shape-catalog-2026.json`（与 LXJ-719 staging 同形，`catalog_id p3-c03-shape-catalog-2026-v1`，110×7 字段；通过 `LXJCatalog::LoadStagingFile` 同规则契约）+ 台账 `Assets/OriginalClient/manifests/c03-catalog-2026-apply.json`（88 unchanged / 22 rebased〔shape_changed 21；`DealCashItem_N` 7 字段全同但字节不同〕；rows 160,374→165,493；uniform 86→87 / varying 24→23；profiled_rows 137,413→142,228、profiled_columns 1,073→1,080；decoded_bytes 12,112,047→12,558,476；changed_field_counts rows 20 / type 11 / version_base 6 / uniform_columns 2）；WBP_P3Catalog 临时换入 2026 staging 官方 `ReadPanelStaticTree` 读回 110/110、889 widgets（与 2025 staging 树差 39 格 = 上述 39 个字段差）→ 还原 2025 staging（sha `d08edfed…`）+ `p3_catalog.py --check/-self-test` 回归 PASS；下游：目录 `wired=false`（WBP 默认路径仍读 2025 staging，切换需关编辑器重跑 headless `p3_catalog.py --assemble/--build/--readback` + C++ 测试 86/24→87/23）；玩法 `authoritative` DT_* **未重接**（16/22 表受影响 `not_retaken_needs_owner`；6/22 在 2025 inventory blocked〔`unknown_aes_key_version_15042016`〕无 DT、2026 `version_base` 20230131 可解；M1 原型 4 单元保持 `pending_diff`，B02/B03/B04/B05 `needs_owner`）；新覆盖单元 `X.APPLY.CATALOG_2026`（readback_verified；verify `py Tools/c03_tables_2026_downstream.py --check`）；`M2.CATALOG.TABLES` 保持 `differs`。
- **19 号图碰撞 / PlayerStart / 最小 PIE（LXJ-766，`map19_collision_pie`，`Tools/replica_map_collision.py --map 19` + `Tools/replica_map19_collision.py`）**：照 LXJ-480 先例——① 数据侧 `19.stm` collision blob 80,380 B = 1 model + 590 objects（136 B/项 + 4 B count；`OBJECT_INDEX_MISMATCH 0`；blob sha `32eb09ab…`；只含包围体无三角；376/590 个 box 与渲染 bbox 差 >1 cm，最大 1210.078 cm）；`19.*` 6 条 2026 `Map.pak` 与 2025 逐字节一致（`read_2026_pak` matched=6；2026 也无 `19.col`）；② pilot（运行中编辑器 ≤12：11 槽 + terrain）12/12 → owner 批准关 GUI 编辑器 → 官方 commandlet（`LXJ_REPLICA_MAP=19`，`{"mode":"build"}`）：29 资产（28 STM 桶 + terrain）`CTF_USE_COMPLEX_AS_SIMPLE` + `MX_PLAYERSTART` `(34938.2,-22914.9,947.0)` yaw 0（4 个 `hwalo01` 火盆中心、HFL 746.95+200；新客户端自定义）→ 重跑 `COLLISION_CHANGED 0 / LEVEL_ACTORS 53 / COLLISION_BUILD PASS`（首跑发现 `collision_assets()` 把 plan 已含的 terrain 再 append：19 30→29、17 原 107=105 STM+terrain×2→106，已修正）；③ 重启编辑器 verify ×2 `COLLISION_ASSETS 29 / TRACE_BAD 0 / COMPONENT_BAD 0 / PLAYERSTART_COUNT 1 / LEVEL_ACTORS 53 / COLLISION_VERIFY PASS`；回归 `MAP_IMPORT_VERIFY PASS`、`LEVEL_REOPEN PASS`（`LEVEL_PLAYERSTART 1`、`MANIFEST 2ddbc90b…`）、`OBJECTS_VERIFY PASS`（ledger `60e49e17…`、`LEVEL_TOTAL_ACTORS 53`）、`MATERIAL_BIND PASS`；④ PIE：`Player ready at V(X=34938.20, Y=-22914.90, Z=947.00)` → 站住 `z=839.263`（HFL+90=836.950、差 2.31 cm）、`IsFalling False / MOVE_WALKING / CAPSULE_HALF 90.0 / PIE_CHECK PASS`；一次前进输入位移 `0.3726 cm`；StopPIE + 恢复 `L_Character` 默认视角；截图 `Saved/Screenshots/ReplicaMap19_collision_pie.png`；文档 `Docs/MAP-COLLISION-19.md`。
- **C03 目录 2026 接线（LXJ-767，`c03_catalog_2026_wire`）**：按 D41 把 `WBP_P3Catalog` 的目录真源切到 2026——① C++：`LXJCatalog::StagingRelPath` → `Assets/OriginalClient/staging/c03-shape-catalog-2026.json`（`LoadProjectStaging` 读 2026 staging）；`LXJCatalogTests.cpp` 常量 2026：uniform 86→87 / varying 24→23 / null 24→23（首条表/分组 66/32/6/6/889 widgets/class counts 不变）；② `Tools/original_import/p3_catalog.py` 以 `Assets/OriginalClient/manifests/c03-shape-source-2026.json`（LXJ-765 派生源，sha `7ead3fc2…`）为源重接：`CATALOG_ID p3-c03-shape-catalog-2026-v1`、`EXPECTED_UNIFORM 87 / EXPECTED_VARYING 23`、`EXPECTED_SOURCE_CHECKS` 2026（profiled_rows 142,228 / profiled_columns 1,080 / decoded_bytes 12,558,476 / version_bases {15042016:29,20040308:42,20150413:12,20230131:27}）、`recon_frozen` 含 `Docs/recon/c-c03.json` + 2026 源；`--assemble/--build/--readback`（headless，owner 批准关编辑器一次）：`P3 CATALOG BUILD: OK entries=110`、`ORIGINAL_REPLICA_P3_CATALOG_UE: PASS entries=110 source_match=110 shown_fields=7 column_semantics=0 datatable_assets=0`（`static_tree_sha256 133f6240…` = LXJ-765 临时换入 2026 staging 读回的 2026 树）；`--check` PASS + `--self-test 20`；2025 staging `c03-shape-catalog.json` 原样冻结（`d08edfed…`）；③ 门禁：`audit_original_replica.py` P3 常量 86/24→87/23（`--phase P3 --gate static --strict` PASS + `--self-test 44`）；`c03_tables_2026_downstream.py` `downstream.catalog` 重写 `wired=true` / `widget_reads=c03-shape-catalog-2026.json`（`--write/--check` PASS，PIN 不变）；`run_tests.sh` completed=185 failed=0（`LingXuJie.OfflineCatalog.*` 4 条 Success）；`p3_frontend --check` / `p4_save --check` / `triage_diff_2026 --check` 回归 PASS；④ 覆盖：`M2.CATALOG.TABLES` evidence/notes 追加（`baseline_2026` 保持 `differs`；WBP 仍未挂进 PIE `visible_in_pie=false`）；`X.APPLY.CATALOG_2026` notes（wired=true）；玩法 DataTable 仍 `not_retaken`（B02/B03/B04/B05 needs_owner）。
- **证据使用规则**：
  - 覆盖矩阵的 `baseline_2026` 只有已证逐字节相同的条目才能写 `identical`；已证不同的写 `differs`（需按 2026 重取/核对）；未逐项核对的写 `pending_diff`；不得写成「2026 一致」。
  - 2026 独有条目单独登记为「**2026 差异条目**」，只读从已装 2026 包提取并记录 来源 PAK / 条目 / 大小 / SHA-256 / 版本，不得写成固定源 verified。
  - 原版资产只读；不改原版、不造替身、不绕过锁、不跨版本移植原包；**运行原客户端 / 联网 / 绕过保护 → 停下等 owner 批准**（D41 未放松这一条）。
  - 静态提取依据优先（owner 2026-12-31 m00580：「严格按逆向提取依据来复刻，不要依赖参考图」）；提取数据不足时写推导公式并标「新客户端推导」，不拟合参考图像素。

---

## 2. 覆盖矩阵：唯一进度真源

| 项 | 位置 |
| --- | --- |
| 机器台账 | `Docs/plans/replica-coverage.json`（schema_version 1） |
| 人看视图 | `Docs/REPLICA-COVERAGE.md`（由工具生成，不要手改） |
| 门禁/生成器 | `py Tools/replica_coverage.py --write`（渲染）/ `--check`（校验 + MD 一致） |

**单元 = 客户端功能单元（不是任务卡）**，每个单元一行：

```
id / milestone / name / status / evidence_level / baseline_2026
source（原版依据） / implementation（UE 实现位置） / verify（可复制命令） / expect（期望输出）
evidence（卡号 + 日期） / notes（缺口/盲区）
```

**状态机**（只能升不能跳，`original_verified` 必须 owner 批准的运行时观察）：

| 状态 | 含义 | 必备 |
| --- | --- | --- |
| `not_started` | 未开始 | — |
| `extracted` | 数据已提取（有原版数据/规格证据） | evidence |
| `implemented` | 有代码/资产，未通过当前静态验收或验收未重跑 | evidence |
| `readback_verified` | 有可复现命令 PASS | verify + expect + evidence |
| `original_verified` | 与原版一致（`evidence_level=runtime_observed`） | 上述 + 观察证据 |
| `blocked` | 有据阻塞 | evidence/notes |

**规则**：
1. 新工作必须落进某个单元，或新增单元；单元状态跟着证据走，不跟着「做过一张卡」走。
2. `current.json` 只做「当前卡指针」；「全局到哪了」只看覆盖矩阵。
3. 每个里程碑/每次收尾跑 `py Tools/replica_coverage.py --check`（期望 `REPLICA_COVERAGE: PASS units=N ... unverified_claims=0`）。
4. 证书**到期**：既有卡/报告的 PASS 是证据但带日期；对已变更的代码/资产要重跑才能维持 `readback_verified`（v0 中 `implemented` 的已漂移单元见各自 notes）。

**v0 现状（2026-12-31 回填）**：33 单元 = `not_started` 5 / `extracted` 4 / `implemented` 14 / `readback_verified` 8 / `original_verified` 0 / `blocked` 2。  
盲区：v0 状态来自既有卡/报告/检查输出（日期写明），LXJ-747 本卡**没有重跑**需要编辑器的检查；`implemented` 里有一批是**旧原型**（战斗/怪物/掉落/成长/HUD），不是原版实现。

---

## 3. 里程碑（按玩家真实流程排序；先贯通，再铺量）

| 里程碑 | 目标 | 退出条件（过门才进下一层） |
| --- | --- | --- |
| **M0 启动链路与前端** | 启动 → 登录（服务器列表/连接/登录/二级密码）→ 选角 → 建角 → 进入 17 图 | 该层单元全部 `readback_verified` 及以上，或明确登记缺口/待观察；无未解释的 blocked |
| **M1 17/19 图可玩闭环** | 17、19 图：角色/动画/操作/战斗/怪物/掉落/背包/成长闭环，数值与行为按原版数据或已批准观察 | 该层单元全部 verified 或明确登记 needs_owner 观察项；**不得用原型数值冒充原版** |
| **M2 主流程界面 UI** | 按原作窗口表复刻主流程窗口（背包/装备/技能/角色/地图/聊天/设置/退出…） | 每个窗口单元有原版 UI 数据依据 + UMG 实现 + 回读或对齐账 |
| **M3 全量内容** | 其余 73 张图、NPC/商店/任务、宠物/泰坦、特效、音频事件、全角色库 | 全部单元 verified 或 blocked 有据 |
| **X 横向底座** | 基准差异台账、批量导入管线、研究供给、打包/启动器、自动化测试 | 支撑 M0–M3，对应门禁全绿 |

**M0 当前（矩阵，2026-12-31 LXJ-750 后）**：8/8 单元 `readback_verified`（登录场景、前端 5 块 UMG 面板、选角场景、建角场景、建角预览、前端状态机、进世界、离线存档）——M0 退出条件（该层全部 readback_verified 及以上 / 明确登记缺口）满足；运行时观察（A 批次）仍待 owner 批准，B06/B07 仍 `needs_owner`。  
**M1 当前**：17 图场景 1 项 `readback_verified`；19 图场景 `readback_verified`（LXJ-757 数据侧 + LXJ-758 UE 几何导入/读回/验证关卡 `L_ReplicaMap19`：29 mesh + 3 脚手架 + LXJ-759 材质绑定 `/Game/Replica/Map/19_Materials` 30 资产、`MATERIAL_BIND: PASS` + LXJ-760 摆件 `/Game/Replica/Map/19_Objects` + 20 `MX_OBJ_*` actor（52 actor，`LEVEL_PROPS: 20`）+ LXJ-761/762 动画：`M_Map19_Fire` 行序按 ANM 校正、`19_water` / `bandi` WPO 数据贴图动画（`M_Map19_WaterWave` / `M_Map19_BandiPath`）、`b_grass_01` UV 摆动（`M_Map19_GrassSway` + `T_Map19_GrassSway`）、3 模型 UV1（4 个 CHR 的 ANM 动画全部复刻）；`/Game/Replica/Map/19_Objects` 共 17 资产）+ LXJ-766 碰撞 / PlayerStart / 最小 PIE（29 资产 `CTF_USE_COMPLEX_AS_SIMPLE`、`MX_PLAYERSTART` `(34938.2,-22914.9,947.0)` yaw 0、PIE 站立 + 前进输入 0.3726 cm；53 actor）；玩家/动画/操作/战斗/怪物/掉落/成长/HUD 8 项是旧原型 `implemented`。  
**M2**：只有 shape-only 目录浏览（110 表）；LXJ-765 产出 2026 重接目录（`c03-shape-catalog-2026.json`，88 字节相同 / 22 按 2026 shape，rows 160,374→165,493），LXJ-767 已把 `WBP_P3Catalog` 切到 2026 staging（`wired=true`；`p3_catalog.py` 以 2026 派生源重建 `--assemble/--build/--readback`，`static_tree_sha256 133f6240…`；C++ 测试 87/23）；窗口系统未开始（被研究区 `ui_layout_events` 阻塞，解阻路线见 `Docs/plans/research-unblock-plan.md`：U-UI-1 静态脚本模型候选 / U-UI-2 owner 运行时观察）。**M3**：除音频资产导入/素材证据外未开始；特效、开场视频 blocked（`effect_content` / `data_tables` 解阻路线同见该计划）。

**工作原则**：
- 先把 M0 收口（登录→选角→建角→进世界的完整流程与验收），再 M1；M1 的「原型单元」按原版数据/已批准观察逐个升级，不能靠原型数值过关。
- 不在单点上无限打磨（反例：LXJ-741 地面色差七轮——基准与证据都没定就开始对齐像素）。
- owner 截图/反馈统一进覆盖矩阵对应单元，按里程碑批次处理，不随机插队。

---

## 4. 证据三级与运行时观察批次

| 级别 | 用途 | 规则 |
| --- | --- | --- |
| **L1 静态提取**（默认，m00580） | 原版文件字段/字节/公式 → 规格 JSON → 实现 → 回读校验 | 必须能追到原版记录（文件 + 哈希 + 提取文档） |
| **L2 提取推导** | 静态数据不足时按提取几何/数据推导（如登录相机） | 写推导公式、标「新客户端推导」，不冒充原版运行时值 |
| **L3 运行时观察** | 静态查不到、只能看已装客户端实际运行 | **必须 owner 批准**；按清单批量录屏/截图/输入时间戳；观察记录只写现象，不写推测 |

- 运行时观察**集中化**：所有 B01–B10 与散落的「查不到」（登录相机/后处理/UI 行为/键位/攻击节奏/AI/掉落…）汇入 `Docs/plans/runtime-observation-checklist.md`，**一个里程碑一批**向 owner 申请，不再一卡一问。
- owner 不批时：相关单元按 L1/L2 完成并如实写「运行时未观察」；不阻塞其他单元，也不得写 `original_verified`。

---

## 5. 批量供给管线

- **研究 → 工程单向**：研究区 `Docs/replica-manifest.json` dispatch（2026-12-31 实测 `ready=7 blocked=4`）。
  - 已做完（工程侧）：`texture_import`（7,135 贴图）、`wav_pcm_import`（467 WAV）、`mp3_playback`（12）、`character_model_animation`（样张）、`map_rebuild`（17 图各卡）、`audio_event_mapping`（研究）。
  - 搁置：`video_playback`（LXJ-463 探针完成，owner 2026-12-15 搁置）。
  - blocked（需研究解阻）：`effect_content`、`ui_layout_events`、`data_tables`、`network_protocol`。
  - dispatch 未同步工程已完成项：以覆盖矩阵为准。
- **导入管线**：把 P1 pilot（`Tools/original_import/`：convert → headless 官方导入 → 只读读回 → provenance 门禁）扩为按里程碑需求的批量供给；每条导入记录来源路径 + 哈希 + 导入器版本 + 目标资产，fail-closed（缺证据不导入）。
- **按需倒推**：只导入当前里程碑需要的资产/数据；不做与当前层无关的全量导入。
- 2026 差异条目（Character +386 / monster +23 / Pet +17 / Map +117 xmas*）先鉴定用途再决定是否进入供给。

---

## 6. 执行协议

1. 每卡按 `Docs/tasks/TEMPLATE.md`：唯一目标 / 允许修改 / 禁止 / 执行步骤 / 验收命令与期望 / 覆盖与盲区 / 止损 / 交接；卡头必须有 `> 原资产修改：`否``（或 `是` + `owner 批准：…`）。
2. 开工先 `py Tools/preflight.py`（期望 `PREFLIGHT: ready`）；收尾 `log_scan.sh`（`RESULT: 0`）、`audit_tooling.sh`（`RESULT: clean`）、`replica_coverage.py --check`。
3. 里程碑内可开「阶段 goal」连续执行（P0–P4 已验证可行）；完成后不停顿，直接取下一张可执行卡；只有阶段门通过或真正 blocked 才停。
4. 每块收尾：工作提交 → `py Tools/handoff.py --spec Saved/scratch/handoff.json`（写 NEXT-SESSION 新节 + `current.json` 指针提交）。
5. 改了覆盖矩阵的单元状态 → 同步跑 `replica_coverage.py --write` 再提交。
6. **保留的纪律**：任务卡合同、证据分级、只读边界、不改原资产、不造替身、官方 UE 机制（硬规则 0）、来源哈希与回读、两轮止损、不擅自关编辑器。
7. **明确退役/降级**：旧 P0–P4 静态阶段门不再当全局进度；`p3_frontend` / `p3_catalog` / `p4_save` 已在 LXJ-749 重钉并 PASS（它们仍钉源码 sha256 / tests.log：改相关源码或重跑测试后要再 `--assemble` 重钉，否则 `--check` 会如实 FAIL）；不再新增钉死源码 sha256 的长期台账。

---

## 7. 首批任务卡（按序）

1. ~~**LXJ-748 `baseline_diff_2026`**~~ ✅ 2026-12-31 完成：`Tools/baseline_diff_2026.py` + `Assets/OriginalClient/manifests/baseline-diff-2026.json`；全 7 包逐条 diff：共享 17,752 全等、仅 2025 = 0、仅 2026 = 543；覆盖矩阵 `X.BASELINE.DIFF` → `readback_verified`，探针通过的 4 个单元 `pending_diff → identical`。
2. ~~**LXJ-749 `coverage_repin_stale_gates`**~~ ✅ 2026-12-31 完成：`p3_frontend` / `p3_catalog` / `p4_save` 先 `run_tests.sh` 刷新 `Saved/Logs/tests.log`（completed=185 failed=0），三个工具自带 `--assemble` 从当前源码重钉 ledger（`p3_catalog` 再走 headless `--build`/`--readback`）；三个 `--check` + `--self-test` 全 PASS；覆盖矩阵三单元 → `readback_verified`。源钉仍钉源码 sha256：以后改这些源码后需按同一流程重钉。
3. ~~**LXJ-750 `m0_frontend_verify`**~~ ✅ 2026-12-31 完成：编辑器复跑 `login_scene_check` / `select_scene_check` / `charmake_scene_check` 全 PASS，`creation_weapons_check`（14 武器 / 7 材质）、`creation_textures_check`（faces=15 hair=16 skipped=1）、`creation_motions_check` PASS；`M0.CHARMAKE.PREVIEW`（verify `py Tools/creation_motions_check.py`）与 `M0.FLOW.ENTER_WORLD`（verify `bash Tools/run_tests.sh` → `ALL TESTS PASSED`，OfflineFrontend 测试）升 `readback_verified`。M0 8/8 `readback_verified`。
4. ~~**LXJ-751 `login_shipping_repack_verify`**~~ ✅ 2026-12-31 完成：`Package.ps1 -Config Shipping` 重烤（编辑器保持运行，`Skipping Editor build`）→ `PACKAGE FRESH`；真启动 Shipping exe 用 `-LXJAutoShot` 截 `Saved/Screenshots/LXJ751_packaged_login.png`（1440×900，含 UMG 服务器列表）；与 LXJ746 PIE 场景区 meanAbs 3.6/255（旧包 LXJ797 对 94）→ 新 `L_Login` 已进包；`X.PACKAGING.SHIPPING` → `readback_verified`。
5. ~~**LXJ-752 `loose_files_diff_2026`**~~ ✅ 2026-12-31 完成：`Tools/baseline_diff_2026_loose.py` + `Assets/OriginalClient/manifests/baseline-diff-2026-loose.json`；两侧散文件（除 `*.pak`）逐字节：共享 5,020（一致 4,937 / 不同 83）、仅 2025 = 4、仅 2026 = 235；覆盖矩阵新增 `X.BASELINE.LOOSE`（readback_verified）与 `differs` 取值（`M2.CATALOG.TABLES` 22/110 表不同、`M3.AUDIO.EVENTS` SoundList.bin 不同）。
6. ~~**LXJ-753 `diff_entries_2026_triage`**~~ ✅ 2026-12-31 完成：`Tools/triage_diff_2026.py` + `Assets/OriginalClient/manifests/diff-triage-2026.json`；861 条差异 100% 归类 30 类（pak 543 / 散文件仅 2026 235 / 散文件不同 83）；覆盖矩阵新增 `X.DIFF.TRIAGE`（readback_verified）；更正 `IDDlg_N2/N3` 为 2026 独有。
7. ~~**LXJ-754 `per_unit_baseline_reconcile`**~~ ✅ 2026-12-31 完成：`Tools/unit_baseline_reconcile.py` + `Assets/OriginalClient/manifests/unit-baseline-2026.json`；9 单元探针 identical 2 / differs 7 / unverified 0；矩阵 10 单元更新（7 differs、2 identical、ENTER_WORLD n/a）+ 5 个 M1 原型单元补注 2026 对应表差异；新增 `X.BASELINE.RECONCILE`（readback_verified）。
8. ~~**LXJ-755 `c03_tables_2026_reextract`**~~ ✅ 2026-12-31 完成：`Tools/c03_tables_2026_diff.py` + `Assets/OriginalClient/manifests/c03-tables-2026-diff.json`；22 表两侧解码对照 rows 140,878→145,997、common 107,515、blocked 0；新增 `X.DIFF.TABLES`（readback_verified）。
9. ~~**LXJ-756 `ui_text_atlas_2026_reextract`**~~ ✅ 2026-12-31 完成：`Tools/ui_data_2026_diff.py` + `Assets/OriginalClient/manifests/ui-data-2026-diff.json`；image_msg 1422→1939（改 18；前端 19 文本 id 18 same / 1698 only 2026）、image_path 243→288（改 6）、1.tif 差 154,778 px、6.tif 差 45,562 px；新增 `X.DIFF.UI_DATA`（readback_verified）。
10. ~~**LXJ-757 `map19_rebuild`**~~ ✅ 2026-12-31 完成（19 图数据侧）：`Tools/replica_map_convert.py` 参数化 `--map`（默认 17 行为/账不变；19 配置 + `GX_ZONE` 可选缺段）；`Saved/ReplicaMap/19/` 38 输出 + ledger（STM 590/60,584/58,567/28/80,380 B；HFL 513×513/65,536/39；VCL 60,584、VCH 278,784；GX_OBJECT 20/0/0/0；TERRAIN 524,288）；`--map 19 --convert/--verify` PASS（RERUN_CHANGED 0）；`M1.MAP19.SCENE` → `extracted`（未导入 UE）。
11. ~~**LXJ-758 `map19_ue_import`**~~ ✅ 2026-12-31 完成（19 图 UE 几何导入）：`replica_map_verify.py` / `replica_map_import.py` 参数化 `--map 19`（`MAP_CONFIGS` + `select_map`；默认 17 不变）；pilot 12/12（编辑器）→ owner 批准关编辑器 → commandlet `IMPORTED: 29/29 / IMPORT: PASS`（重跑 `RUN_IMPORTED: 0`）→ `L_ReplicaMap19`（29 mesh + 3 脚手架，`LEVEL_RERUN_CHANGED: 0`）→ 编辑器 verify `MAP_IMPORT_VERIFY: PASS`（`RERUN_CHANGED: 0`、LEDGER `7b8b066b…`）→ level reopen PASS；新增 `Tools/replica_map19_verify.py`；`M1.MAP19.SCENE` → `readback_verified`。
12. ~~**LXJ-759 `map19_materials`**~~ ✅ 2026-12-31 完成（19 图材质/贴图绑定）：`replica_map_materials.py` 参数化 `--map 19`（默认 17 不变）；数据侧 `INPUTS/PLAN/BAKE/PLAN_VERIFY: PASS`；pilot 12/12 → owner 批准关编辑器 → commandlet `MATERIALS_CREATED: 21 / MATERIALS_EXPECTED: 30 / MATERIAL_BIND_BUILD: PASS`（重跑 `CREATED: 0`）→ 编辑器 verify 两次 `MATERIAL_BIND: PASS`（`RERUN_CHANGED: 0`、LEDGER `18544b52…`）→ 几何 verify 回归 `MAP_IMPORT_VERIFY: PASS`；新增 `Tools/replica_map19_materials.py`；截图 `ReplicaMap19_materials.png` / `ReplicaMap19_materials_close.png`。
13. ~~**LXJ-760 `map19_objects`**~~ ✅ 2026-12-31 完成（19 图 GX_OBJECT `.chr` 摆件）：`replica_map19_objects.py`（4 模型 20 条 `.chr` → 4 glTF → 4 StaticMesh + 5 MIC + `M_Map19_Fire` → 20 个 `MX_OBJ_*` actor 进 `L_ReplicaMap19`，52 actor）；`replica_map_verify.py` `MAP_CONFIGS["19"]["expected_level_prop_actors"] 0→20`；截图 `ReplicaMap19_objects.png` / `_close` / `_water`；ANM 动画未复刻、9 只怪固定源无刷点未做。
14. ~~**LXJ-761 `map19_object_anim`**~~ ✅ 2026-12-31 完成（19 图 CHR 动画 part 1/2）：`replica_map19_objects.py` 扩展（`bake_anim` → `anim_plan.json` + `T_Map19_WaterWave` 36×100 / `T_Map19_BandiPathA/B` 2×450；glTF `TEXCOORD_1` 3 模型；`sheet_uv` 行序按 ANM 校正；`M_Map19_WaterWave` / `M_Map19_BandiPath` WPO 母材质；`MI_19_water` / `MI_ban` 改父；4 网格重导）；运行中编辑器 11 资产 ≤12，`ASSETS_BUILD` / `OBJECTS_VERIFY`（`RERUN_CHANGED: 0`，ledger `5b068c55…`）/ `LEVEL_REOPEN` / `MAP_IMPORT_VERIFY` / `MATERIAL_BIND` 全 PASS；截图 `ReplicaMap19_anim_{water,flame,bandi}_{a,b}.png` + `_bandi_view.png`；草 UV 摆动（`map19_object_anim_uv`）下一卡；9 只怪固定源无刷点未做。
15. ~~**LXJ-762 `map19_object_anim_uv`**~~ ✅ 2026-12-31 完成（19 图 CHR 动画 part 2/2，草 UV 摆动）：`replica_map19_objects.py` 扩展（`bake_grass` → `T_Map19_GrassSway` 448×80；masked 母材质 `M_Map19_GrassSway`；`MI_n_grass_001/002` 改父；4 资产）；运行中编辑器 `ASSETS_BUILD: PASS`（次跑 `RERUN_CHANGED: 0`、ledger `9af6fd99…`）/ `OBJECTS_VERIFY: PASS`（`RERUN_CHANGED: 0`、ledger `37ac968a…`、`ANIM_TEXTURES 4/4 / ANIM_MASTERS 3/3 / REGISTRY 17/17`）/ `LEVEL_REOPEN` / `MAP_IMPORT_VERIFY` / `MATERIAL_BIND` 回归 PASS；地下机位截图 `ReplicaMap19_anim_grass_a/b.png`（弱旁证）；19 号图 4 个 CHR 的 ANM 动画全部复刻。
16. ~~**LXJ-763 `research_unblock_supply`**~~ ✅ 2026-12-31 完成（研究区 blocked 域排解阻计划）：`Docs/plans/research-unblock-plan.{md,json}` + `Tools/audit_research_unblock_plan.py`（`--self-test` 10/10，`RESEARCH_UNBLOCK_PLAN: PASS scopes=4 blockers=6 candidates=7 static=3 owner=4 gated_units=5`）；4 scope 的 verdict（effect/ui/data=static_partial_possible、network_protocol=owner_required）；7 候选（3 静态研究区候选 + 4 owner 候选，均未执行）；`X.RESEARCH.SUPPLY` verify 改指本门禁；不改研究区、不解阻。
17. ~~**LXJ-764 `ui_atlas_2026_reextract_apply`**~~ ✅ 2027-01-01 完成（前端 UI 数据 2026 重取）：`Tools/ui_atlas_2026_apply.py`（`--write/--check`：2026 1.tif → `Assets/UI/char_make/T_CharMakeAtlas.png` `d3ee52fa…` 294,913 B + 台账 `Assets/OriginalClient/manifests/ui-atlas-2026-apply.json`；用到 40 个 atlas rect 内差**全在 alpha**〔对话框底 179→195 等；RGB 0 差〕）；6.tif 裁剪格 (751,0)-(769,36) 2026 字节相同（`T_LoginCheckbox` 不变）；image_msg 用到 35 id 34 同 + 1698 仅 2026；image_path index 201 同；`Tools/prepare_charmake_atlas.py` 默认源改 2026；`Tools/build_charmake_atlas.py`（uepy 重导 `/Game/UI/CharMake/T_CharMakeAtlas`，UI 档案 + `Saved/ui_atlas_import_stamp.json`）首跑 imported=1 → 次跑 up to date；导出回读 == 2026 PNG 1,048,576/1,048,576 像素；PIE L_Login 改前/改后 `LOGIN_PANEL: PASS failures=0` + SlateInspector 截图（面板区 66,219 px 符合 α 179→195 合成模型）；新覆盖单元 `X.APPLY.UI_2026`（`UI_ATLAS_2026_APPLY: PASS …`）；`M0.FRONT.PANELS` 保持 `differs`（注明已按 2026 取/核）；未重烤 Shipping（PACKAGE STALE 预期）。
18. ~~**LXJ-765 `c03_tables_2026_downstream`**~~ ✅ 2027-01-01 完成（C03 表 2026 下游重接）：`Tools/c03_tables_2026_downstream.py`（`--write/--check`；重解 110 表 2026 字节）→ 派生源 `c03-shape-source-2026.json` + 2026 staging `c03-shape-catalog-2026.json` + 台账 `c03-catalog-2026-apply.json`（88 字节相同 / 22 按 2026 shape；rows 160,374→165,493；uniform 87 / varying 23；decoded_bytes 12,558,476；`catalog_sha 2ebbe17163d3`）；WBP_P3Catalog 临时换入 2026 staging 官方读回 110/110、889 widgets（与 2025 树差 39 格）→ 还原 2025 staging + `p3_catalog.py --check` 回归 PASS；下游：目录 `wired=false`（切换需关编辑器重跑 LXJ-719 证据链）、玩法 DT 16 受影响未重接（`not_retaken_needs_owner`）+ 6 张 2025 blocked→2026 可解、M1 原型 4 单元保持 `pending_diff`（B02/B03/B04/B05 needs_owner）；新覆盖单元 `X.APPLY.CATALOG_2026`。
19. ~~**LXJ-766 `map19_collision_pie`**~~ ✅ 2027-01-01 完成（19 图碰撞 / PlayerStart / 最小 PIE）：`Tools/replica_map_collision.py --map 19`（`MAP_CONFIGS` + `select_map`；17 数据侧输出不变；UE 侧修正 terrain 重复计入：17 107→106、19 29）+ 新 `Tools/replica_map19_collision.py`；数据侧 `19.stm` collision blob 80,380 B / 590 objects / index 全对 / 无三角（`19.*` 6 条 2026 Map.pak 逐字节一致、无 `19.col`）；pilot 12/12 → owner 批准关编辑器 → commandlet `COLLISION_CHANGED 0 / LEVEL_ACTORS 53 / PASS` → 重启 verify ×2 `COLLISION_VERIFY: PASS`；`MX_PLAYERSTART` `(34938.2,-22914.9,947.0)` yaw 0；PIE 站立 `MOVE_WALKING` z=839.263（HFL+90=836.950）+ 前进输入 0.3726 cm；回归 `MAP_IMPORT_VERIFY` / `LEVEL_REOPEN`（`LEVEL_PLAYERSTART 1`、`MANIFEST 2ddbc90b…`）/ `OBJECTS_VERIFY`（ledger `60e49e17…`、53 actors）/ `MATERIAL_BIND` 全 PASS；`replica_map_verify.py` `expected_level_player_start_actors 1`、`replica_map19_objects.py` `LEVEL_TOTAL_ACTORS 53` + class `PlayerStart: 1`。
20. ~~**LXJ-767 `c03_catalog_2026_wire`**~~ ✅ 2027-01-01 完成（C03 目录 2026 接线）：`LXJCatalog::StagingRelPath` → `c03-shape-catalog-2026.json`；`LXJCatalogTests.cpp` 86/24→87/23、null 24→23；`p3_catalog.py` 以 `c03-shape-source-2026.json` 为源重接（`CATALOG_ID 2026`、`EXPECTED_UNIFORM 87 / EXPECTED_VARYING 23`、2026 `EXPECTED_SOURCE_CHECKS`、`recon_frozen` 含 c-c03 + 2026 源）→ owner 批准关编辑器 → `build_all --skip-level` Succeeded → `run_tests.sh` completed=185 failed=0 → `--build` entries=110 / `--readback` source_match=110（`static_tree_sha256 133f6240…`）/ `--check` PASS / `--self-test 20` → 重启编辑器（pid 23328）；`audit_original_replica.py` P3 常量 87/23 → P3_STATIC PASS + SELF-TEST 44；`c03_tables_2026_downstream.py` `wired=true` 台账重写 + `--check` PASS；`p3_frontend`/`p4_save`/`triage_diff_2026` 回归 PASS；2025 staging 冻结未动；`M2.CATALOG.TABLES`（保持 `differs`）/`X.APPLY.CATALOG_2026` notes 追加。
21. **owner 批次**：审阅 `Docs/plans/runtime-observation-checklist.md` 批次 A（登录/前端运行时观察），批准后按表记录（owner 2026-12-31 已选先跳过 runtime_observation_owner_review、先做 research_unblock_supply）；另 `research-unblock-plan.md` 的 owner_* 候选（U-EFF-2/U-UI-2/U-TAB-2/B4/B5/C1/C6）也待 owner 批准。
22. 之后按矩阵推进：17 原型单元升级（`differs` 单元：UI 脚本/文字表、18 tif 等；`pending_diff` 5 个原型单元）；玩法 DataTable 2026 重接（待 B02/B03/B04/B05 owner 决策）；研究区若接 U-EFF-1 / U-UI-1 / U-TAB-1 并更新 dispatch 再开对应 M2/M3 卡。

---

## 8. 与旧计划/旧台账的关系

| 旧产物 | 现在怎么用 |
| --- | --- |
| `Docs/plans/original-client-replica-plan.md`（P0–P4） | **历史路线**；P0–P4 台账/契约/证据继续引用；不再当全局进度真源。`audit_original_client_plan.py` 仍须 PASS（台账结构门）。 |
| `Docs/plans/original-client-replica-gaps.json`（8 维 26 缺口） | 缺口分类字典保留（C/A/B、B01–B10 needs_owner）。 |
| `Docs/recon/b-needs-owner.json` + `b-runtime-observations.md` | B 类申请/观察表保留；汇总进运行时观察清单。 |
| `Tools/audit_original_import.py --phase P1` | 仍为导入管线回归门（PASS）。 |
| `Tools/audit_original_replica.py --phase P2` | PASS 保留为 P2 样张回归。 |
| `--phase P3/P4` 静态总门 | 已漂移（源钉过期），见 §6；由 LXJ-749 处理。 |

---

## 9. 验收命令（本计划的机器门）

```bash
py Tools/replica_coverage.py --check
# 期望：REPLICA_COVERAGE: PASS units=40 m0=8 m1=10 m2=2 m3=7 x=13 unverified_claims=0
py Tools/audit_original_client_plan.py
# 期望：ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11
py Tools/audit_b_needs_owner.py
# 期望：B_NEEDS_OWNER: PASS (B01-B10 needs_owner; no runtime observation; non_blocking)
py Tools/audit_original_import.py --phase P1
# 期望：ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0
```

## 10. 依据文件索引

- `Docs/DECISIONS.md` D41（基准）、D37–D40（历史）、D19/D23/D24（范围）
- `Docs/reports/LXJ-742-installed-2026-baseline.md`、`Docs/reports/LXJ-743-2026-supplement-policy.md`（§9 Map.pak 全量 diff）、`Docs/reports/LXJ-744-login-scene-source.md`（各包差异计数）
- `Docs/reports/LXJ-746-login-reverse-evidence-audit.md`（m00580 去参考图拟合）
- `Docs/plans/replica-coverage.json` / `Docs/REPLICA-COVERAGE.md`
- `Assets/OriginalClient/manifests/baseline-diff-2026.json`（LXJ-748 逐条基准差异台账：`py Tools/baseline_diff_2026.py --check`）
- `Docs/plans/runtime-observation-checklist.md`
- `Docs/plans/research-unblock-plan.md` / `.json`（LXJ-763 研究区 blocked 域排解阻计划；`py Tools/audit_research_unblock_plan.py --self-test`）
- `Assets/OriginalClient/manifests/c03-shape-source-2026.json` / `Assets/OriginalClient/staging/c03-shape-catalog-2026.json` / `Assets/OriginalClient/manifests/c03-catalog-2026-apply.json`（LXJ-765 C03 2026 重接目录与下游台账；LXJ-767 已接线 `wired=true`；`py Tools/c03_tables_2026_downstream.py --check`）；`Assets/OriginalClient/manifests/p3-catalog-{plan,ledger}.json`（LXJ-767 以 2026 源重接的目录证据链；`py Tools/original_import/p3_catalog.py --check`）
- `Docs/recon/b-runtime-observations.md`、`Docs/recon/b-needs-owner.json`
- `Docs/plans/original-client-replica-plan.md`（旧 P0–P4）
