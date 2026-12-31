# 复刻覆盖矩阵 v0（2026 已装版基准）

> **本文件由 `Tools/replica_coverage.py --write` 从 `Docs/plans/replica-coverage.json` 生成，不要手改。**
> 要更新：改 JSON（单元/状态/证据），再跑 `py Tools/replica_coverage.py --write`，`--check` 验证。
> 全局计划：`Docs/plans/replica-global-plan.md`；运行时观察清单：`Docs/plans/runtime-observation-checklist.md`。

## 基准

- 验收基准：`installed-2026`（C:\MoyoI\新墨香，`CNMX26122301 15090101`），决策 `D41`
- 等价解码证据源：CN2025 固定源（C:\Users\tk\Desktop\mx\MXCN_241028.exe，SHA-256 e4435753c20b1254298311b520b776c4a0448b19b808615a74240772e1ad335b）：与 2026 已装包逐字节相同的条目沿用其解码/提取证据（D41）
- 基准差异台账（pak）：`Assets/OriginalClient/manifests/baseline-diff-2026.json`（`py Tools/baseline_diff_2026.py --check`）
- 基准差异台账（散文件）：`Assets/OriginalClient/manifests/baseline-diff-2026-loose.json`（`py Tools/baseline_diff_2026_loose.py --check`）
- 差异用途鉴定：`Assets/OriginalClient/manifests/diff-triage-2026.json`（`py Tools/triage_diff_2026.py --check`）
- 逐单元基线核对：`Assets/OriginalClient/manifests/unit-baseline-2026.json`（`py Tools/unit_baseline_reconcile.py --check`）
- C03 表 2026 对照：`Assets/OriginalClient/manifests/c03-tables-2026-diff.json`（`py Tools/c03_tables_2026_diff.py --check`）
- 前端 UI 数据 2026 差异：`Assets/OriginalClient/manifests/ui-data-2026-diff.json`（`py Tools/ui_data_2026_diff.py --check`）
- 更新：2026-12-31
- `baseline_2026` 含义：`identical` = 该单元所用原版条目已证与 2026 已装包逐字节相同；`pending_diff` = 该单元所用具体文件的 2026 差异尚未核对（不得写成 2026 一致）；`differs` = 该单元所用原版文件已证 2026 与 2025 不同（需按 2026 重取/核对）；`2026_only` = 2026 独有差异条目；`n/a` = 不适用（工程/流程单元）。

## 状态定义

| 状态 | 含义 |
| --- | --- |
| `not_started` | 未开始 |
| `extracted` | 数据已提取（有原版数据/规格证据，未实现） |
| `implemented` | 已实现（有代码/资产；未通过当前静态验收或验收未重跑） |
| `readback_verified` | 已回读验证（有可复现命令 PASS） |
| `original_verified` | 与原版一致（需 owner 批准的运行时观察佐证） |
| `blocked` | 阻塞（有据，等待外部输入/决策） |

## 汇总

| 里程碑 | 单元数 | not_started | extracted | implemented | readback_verified | original_verified | blocked |
| --- | --- | --- | --- | --- | --- | --- | --- |
| M0 启动链路与前端 | 8 | 0 | 0 | 0 | 8 | 0 | 0 |
| M1 17/19 图可玩闭环 | 10 | 0 | 0 | 8 | 2 | 0 | 0 |
| M2 主流程界面 UI | 2 | 1 | 0 | 0 | 1 | 0 | 0 |
| M3 全量内容 | 7 | 3 | 2 | 0 | 0 | 0 | 2 |
| X 横向底座 | 11 | 0 | 1 | 0 | 10 | 0 | 0 |
| **合计** | **38** | **4** | **3** | **8** | **21** | **0** | **2** |

## M0 启动链路与前端

- 目标：启动 → 登录（服务器列表 / 连接 / 登录 / 二级密码）→ 选角 → 建角 → 进入 17 图 全链路可用
- 退出条件：该层单元全部 readback_verified 及以上，或明确登记缺口/待观察；无未解释的 blocked

| 单元 | 名称 | 状态 | 级别 | 2026基线 | 验收命令 → 期望 | 证据与备注 |
| --- | --- | --- | --- | --- | --- | --- |
| M0.LOGIN.SCENE | 登录场景 L_Login（103 场景 20 组 arch + 36 道具 + 相机/天空） | `readback_verified` | derived | identical | `bash Tools/uepy.sh Tools/login_scene_check.py` → `LOGIN_SCENE: PASS failures=0` | LXJ-746（2026-12-31）：arch=20/20 props=36/36 lights=0 camera=LoginSceneCamera(PLAYER0) actors=58；LXJ-750（2026-12-31）编辑器复跑 PASS（failures=0 actors=58）；相机 yaw -90 / pitch 0 / 竖直 FOV 40 为提取几何推导（新客户端推导，非原版运行时值）；原版相机/曝光/后处理未查明 → 观察清单 A1；LXJ-748 探针：103.* + 58_event_wall01.dds 6/6 共享条目逐字节一致 |
| M0.FRONT.PANELS | 前端 5 块 UMG 面板（登录对话框 / 服务器列表 / 二级密码 / 选角 / 建角） | `readback_verified` | static_extract | differs | `py Tools/original_import/p4_ui_alignment.py --check` → `ORIGINAL_REPLICA_P4_UI_ALIGNMENT: PASS panels=5 elements=100 matched=97 reference_conflict=0 screenshot_derived=0 blocked_source=0 omitted_by_original=0 deviation_registered=3 strict=not-requested` | LXJ-725..738（2026-12-30）；本卡 2026-12-31 复跑 PASS（matched=97，char_make=deviation_registered 3 项）；2002_EYA.ttf 缺，替代字体 hypothesis_only（LXJ-736，owner 豁免）；LXJ-752/753：面板布局 bin 中 ServerListDlg/IDDlg/IDDlg_N/NumberPad/CharMakeNewDlg/CharSelectDlg 共享一致，IDDlg_N2/IDDlg_N3 仅 2026（登录框按 LXJ-739 用 2026 IDDlg_N3）；atlas/文字表等其余散文件未逐项核对 → 保持 pending_diff；LXJ-754 探针（12 条：8 一致；3 不同 image_msg.bin / image_path.bin / 2D/6.tif；IDDlg_N3 仅 2026）→ differs（需按 2026 重取/核对）；LXJ-756：image_msg 1422→1939 ids（+517，18 条文本改；前端 19 个文本 id 中 18 个 2025/2026 相同、1698 仅 2026 已按 LXJ-739 用）；image_path 243→288（6 行改：138/141 尺寸、239–242 路径顺移）；1.tif 像素差 154,778/1,048,576（14.76%）、6.tif 45,562（4.35%） |
| M0.SELECT.SCENE | 选角场景 L_CharSelect（103 客栈室内场景；97 场景已退役） | `readback_verified` | static_extract | identical | `bash Tools/uepy.sh Tools/select_scene_check.py` → `SELECT_SCENE: PASS failures=0` | LXJ-746 回归（2026-12-31）：SELECT_SCENE: PASS failures=0 ... actors=62；LXJ-750（2026-12-31）编辑器复跑 PASS（failures=0 actors=62）；LXJ-540 起 L_CharSelect 改用 103 客栈室内（97 场景退役）；LXJ-748 探针 103.* 共享一致 |
| M0.CHARMAKE.SCENE | 建角场景 L_CharMake（103 场景 + 预览台） | `readback_verified` | static_extract | identical | `bash Tools/uepy.sh Tools/charmake_scene_check.py` → `CHARMAKE_SCENE: PASS failures=0` | LXJ-595（2026-12-27）：CHARMAKE_SCENE: PASS failures=0 actors=65；LXJ-750（2026-12-31）编辑器复跑 PASS（failures=0 actors=65 preview=True）；相机为 LXJ-595 重解的固定机位 |
| M0.CHARMAKE.PREVIEW | 建角预览（男女外观 / 发型 / 脸型 / 6 武器 / 动作 / 身高体格） | `readback_verified` | static_extract | identical | `py Tools/creation_motions_check.py` → `CREATION_MOTIONS: PASS sources=20 slots=20 cloth_bones=22/21 male_cloth_max=59.4 female_cloth_max=48.4 gltf_clips=20 gltf_cloth_max=59.4` | LXJ-750（2026-12-31）：CREATION_MOTIONS PASS（纯 python）；编辑器 CREATION_WEAPONS: PASS meshes=14 materials=7 problems=0；CREATION_TEXTURES: PASS faces=15 hair=16 skipped=1 problems=0（1 源未提取）；CHARMAKE_SCENE preview=True；LXJ-488..494 / LXJ-587；真实选项绑定 / 默认值 / 取消行为待运行时观察（B06 needs_owner）；LXJ-748 探针：man.chx/woman.chx + 部件 MOD 9/9 共享条目逐字节一致；creation_weapons_check 的 PIE 分支需 PIE 运行（本卡只跑编辑态） |
| M0.FLOW.STATE_MACHINE | 离线前端状态机（服务器列表→连接→登录→二级密码→选角/建角） | `readback_verified` | static_extract | differs | `py Tools/original_import/p3_frontend.py --check` → `ORIGINAL_REPLICA_P3_FRONTEND: PASS states=7 events=17 transitions=24 guards=5 ui_bindings=24 offline_adaptations=24 network_refs=0 b_needs_owner=10 unapproved_b_claims=0` | LXJ-718（2026-12-30）原 PASS；LXJ-749（2026-12-31）重钉后 PASS + self-test 20 false promotions rejected；LXJ-749：--assemble 从当前源码重钉（LXJ-725..739 改 LXJLoginWidget/LXJFlowSubsystem 后源钉过期）；24 个绑定源码标记仍在；真实转移流程 B07 needs_owner；LXJ-754 探针：7 布局 bin 中 6 一致 + IDDlg_N3 仅 2026 → differs |
| M0.FLOW.ENTER_WORLD | 进入世界 / 世界→登录切换（离线入口） | `readback_verified` | derived | n/a | `bash Tools/run_tests.sh` → `ALL TESTS PASSED` | LXJ-749（2026-12-31）run_tests.sh completed=185 failed=0：LingXuJie.OfflineFrontend.FirstRunPath（WorldEnterRequested→World、WorldSceneReady stays）与 ReturnWithCharacterPath（LogoutRequested→ServerList）Success；LXJ-586/587（2026-12-27）Shipping 真启动进 17 图；状态机路径有测试；实际地图切换的实机验证未做（B07 needs_owner）；世界→登录 / 返回路径的实机切换未验证；LXJ-754：离线适配（新客户端自定义）无原版散文件探针 → baseline_2026 n/a |
| M0.SAVE.OFFLINE | 离线存档 / 名册 / 设置（离线适配） | `readback_verified` | derived | n/a | `py Tools/original_import/p4_save.py --check` → `ORIGINAL_REPLICA_P4_SAVE: PASS offline_save=1 roster=1 settings=1 ui_flow_refs=10 version_migration=1 corrupt_fallback=1 b_needs_owner=10 unapproved_original_persistence_claims=0 offline_save_tests=4 tests_total=185 tests_failed=0 network_refs=0` | LXJ-721（2026-12-30）原 PASS；LXJ-749（2026-12-31）：run_tests.sh 重跑（completed=185 failed=0）刷新 tests.log + --assemble 重钉 → PASS；self-test 45/45 mutants rejected；离线适配，不声称原版保存协议/时机（B10 needs_owner）；ledger 钉 tests 结果，tests.log 变后需重新 --assemble 才能 --check |

## M1 17/19 图可玩闭环

- 目标：17 图与 19 图：角色 / 动画 / 操作 / 战斗 / 怪物 / 掉落 / 背包 / 成长闭环，数值与行为按原版数据或已批准观察
- 退出条件：该层单元全部 readback_verified 及以上，或明确登记 needs_owner 观察项；不得用原型数值冒充原版

| 单元 | 名称 | 状态 | 级别 | 2026基线 | 验收命令 → 期望 | 证据与备注 |
| --- | --- | --- | --- | --- | --- | --- |
| M1.MAP17.SCENE | 兰州 17 图场景（地形 / 建筑 / 物件 / 灯光 / 碰撞 / 出生点） | `readback_verified` | static_extract | identical | `bash Tools/uepy.sh Tools/audit_scene.py` → `RESULT: PASS` | LXJ-465..486（2026-12-15/16）、LXJ-553（2026-12-26）、LXJ-589/590（2026-12-18）；最近一次 audit_scene 实测记录在 2026-12-26；之后未重跑；LXJ-748 探针：17.stm/map/hfl/vcl/vch 5/5 共享条目逐字节一致 |
| M1.MAP17.PLAYER | 世界玩家角色（creation base + hair/face follower + 武器 + 高矮胖瘦） | `implemented` | static_extract | identical | — | LXJ-587（2026-12-27）：PIE + Shipping 真启动抽验（男默认 / non-default hair+face / 女默认 / 武器）；未遍历 2×8×8×6 全组合；无单一验收命令；LXJ-748 探针：man.chx/woman.chx + m_hair01/m_face01 4/4 共享条目逐字节一致 |
| M1.MAP17.ANIM | 角色骨骼动画（原版 ANM → AnimSequence / 运行时播放） | `implemented` | static_extract | identical | — | LXJ-464（character_model_animation 样张）；LXJ-587（世界切片）；全量动作 / 状态机未接；无单一验收命令；LXJ-748 探针：stand_default.anm@Titan.pak、w002/w003/w_gum_01.anm@Character.pak 共享条目逐字节一致 |
| M1.MAP17.CONTROLS | 移动 / 镜头 / 输入（自测键；原版权位与镜头 B01 needs_owner） | `implemented` | derived | n/a | — | 旧原型 C++（Docs 代码地图）；B01 needs_owner；不是原版键位 / 镜头 |
| M1.MAP17.COMBAT | 战斗 / 技能（LXJCombatComponent 三技能、灵力、冷却） | `implemented` | derived | pending_diff | — | 旧原型 C++（Docs 代码地图）；原型数值，不是原版公式；LXJ-754：未取原版表；原版 SkillList.bin / ItemList.bin 2026 与 2025 不同（LXJ-752/753）→ 将来按 2026 重取 |
| M1.MAP17.MONSTERS | 怪物（LXJMonster* 状态机、灵兽 / 邪修） | `implemented` | derived | pending_diff | — | 旧原型 C++（Docs 代码地图）；17 图 0 怪（D24）；原型 AI，非原版；LXJ-754：MonsterList.bin 2026 不同 + MonsterScript 65 个仅 2026 + monster.pak 23 条仅 2026 |
| M1.MAP17.LOOT_INVENTORY | 掉落 / 拾取 / 背包 / 装备 | `implemented` | derived | pending_diff | — | 旧原型 C++（Docs 代码地图）；原版掉落 / 经济 B05 needs_owner；LXJ-754：ItemList / ItemMixList / ItemRandomboxCeiling / Dealitem 2026 不同 |
| M1.MAP17.PROGRESSION | 经验 / 等级 / 升级 | `implemented` | derived | pending_diff | — | 旧原型 C++（Docs 代码地图）；原版公式 B05 needs_owner；LXJ-754：SkillList / ItemList 等 2026 不同（未取原版表） |
| M1.MAP17.HUD | 游戏内 HUD（旧 Canvas HUD） | `implemented` | derived | pending_diff | — | 旧原型；Canvas HUD 是旧实现，不是原版界面；M2 按原版窗口重做；LXJ-754：InterfaceScript 14 个不同 + 42 个仅 2026、Image/*.bin 13 不同 |
| M1.MAP19.SCENE | 玉门关 19 图 + 9 只怪 | `readback_verified` | static_extract | identical | `bash Tools/uepy.sh Tools/replica_map19_verify.py` → `MAP_IMPORT_VERIFY: PASS` | LXJ-757（2026-12-31）数据侧：--map 19 verify-inputs PASS（11 输入）、CONVERT PASS（STM 590 对象 / 60,584 顶点 / 58,567 面 / 28 材质 / collision 80,380 B；HFL 513×513 / 65,536 格 / 39 纹理；VCL 60,584、VCH 278,784；GX_OBJECT 20 / 灯 0 / 触发 0 / 区 0——19.map 无 GX_ZONE 段）、MAP_CONVERT_VERIFY PASS（RERUN_CHANGED 0、LEDGER_SHA256 3b7e04d4…）。LXJ-758（2026-12-31）UE：pilot 12/12 PASS（运行中编辑器，11 桶 + terrain）；commandlet 全量 IMPORTED 29/29 / IMPORT_FAILED 0 / MATERIAL_ASSETS_CREATED 0 / IMPORT PASS（重跑 RUN_IMPORTED 0）；level LEVEL_MESH_ACTORS 29 / LEVEL_SCAFFOLD_ACTORS 3 / LEVEL_MESH_MISMATCH 0 / LEVEL_RERUN_CHANGED 0 / MANIFEST 017aa317…；编辑器 verify 两次 PASS（STATICMESH 29、MISSING/EXTRA 0、CLASS/TRIANGLE/VERTEX/BOUNDS/UV/WINDING/SLOT/COLOR_PRESENT/TERRAIN_UV/API 全 0、RERUN_CHANGED 0、verify LEDGER_SHA256 7b8b066b…）；level reopen PASS（LEVEL_ACTORS 29、PROPS/FX/SCATTER/PLAYERSTART 0、SCAFFOLD 3、RESTORED_LEVEL L_Character CAMERA_RESTORED yes）；截图 Saved/Screenshots/ReplicaMap19_geometry.png。LXJ-759（2026-12-31）材质：--map 19 verify-inputs PASS（5 输入冻结）、PLAN PASS（STM 28 槽 / 21 唯一 stem 全解析、7 TIF 唯一 stem masked；HFL 39 槽 / 36 用到 / 0 缺失、0 缺失格；MIC 21）、BAKE PASS（ground_19_{index,atlas,macro,shade}，36/64 tile、0 缺失格）、MATERIAL_PLAN_VERIFY PASS（RERUN_CHANGED 0、PLAN_SHA256 6aea1082…）；pilot 12/12 PASS（运行中编辑器，9 资产）；owner 批准关编辑器 → commandlet 全量 MATERIALS_CREATED 21 / MATERIALS_EXPECTED 30 / MATERIALS_REGISTRY 30 / MESHES_SLOT_SET 26 / MESHES_OK 28/28 / TERRAIN_OK 1 / MATERIAL_BIND_BUILD PASS（重跑 MATERIALS_CREATED 0）；编辑器 verify 两次 PASS（MESHES 28、SLOTS_OK 28/28、WORLDGRID 0、MIC_PARENT/TEX_MISMATCH 0、MASTER/GROUND_PROBLEMS 0、TERRAIN_MATERIAL PASS、ASSETS expected=30 registry=30 missing=0 extra=0、RERUN_CHANGED 0（第 2 次）、LEDGER_SHA256 18544b52…）；几何 verify 回归 MAP_IMPORT_VERIFY PASS（MATERIAL_ASSETS_CREATED 0）；截图 Saved/Screenshots/ReplicaMap19_materials.png、ReplicaMap19_materials_close.png；19 用到的 28 STM + 39 HFL 贴图全部 Map.pak 共享条目（2026 逐字节一致）。LXJ-760（2026-12-31）摆件：--verify-inputs PASS（20 行 / 4 模型 / 16 材质记录 / 6 贴图槽〔MIC 5 + 火焰材质 1〕/ APPLY_HFIELD 5 / 表 y 15 / EFFECT 12）、CONVERT PASS（PLAN_SHA256 86e7586b…、EXPORTER_EQUIVALENCE PASS）、运行中编辑器 build-assets（4 mesh + 5 MIC + M_Map19_Fire，10 资产；FIX_FIRE_MATERIAL 原 UV 子区重映射后 FIRE_MATERIAL PASS；SLOTS_CHANGED 6）、build（OBJECTS_SPAWNED 20 / PROP_ACTORS 20 / OBJECT_MISMATCH 0 / SHADOW_MISMATCH 0 / LEVEL_TOTAL_ACTORS 52 / RERUN_CHANGED 0 / PASS）、verify 两次 PASS（MESH_ASSETS 4/4 / MIC_ASSETS 5/5 / FIRE_MATERIAL PASS / RERUN_CHANGED 0 / LEDGER 9b0b606b…）；replica_map19_verify mode=level LEVEL_ACTORS 29 / LEVEL_PROPS 20 / LEVEL_SCAFFOLD_ACTORS 3 / LEVEL_MESH_MISMATCH 0 / LEVEL_EXTRA_ACTORS 0 / LEVEL_REOPEN PASS（MANIFEST a9e66840…）；几何 MAP_IMPORT_VERIFY PASS、材质 MATERIAL_BIND PASS 回归；截图 Saved/Screenshots/ReplicaMap19_objects.png、ReplicaMap19_objects_close.png、ReplicaMap19_objects_water.png；几何验证关卡（LXJ-758）：29 mesh（28 材质桶 + terrain）+ 3 脚手架（Sun/SkyLight/SkyAtmosphere）；19.map GX_LIGHT 0 / 无 GX_ZONE，未做灯光/雾/后处理；GX_OBJECT 20 = hwalo01.chr×4、19_water.chr×3、b_grass_01.chr×1、bandi.chr×12（.chr 摆放模型与 9 只怪未转换/未导入）；无碰撞/PlayerStart/PIE；19 VCL 非全白（139 色）→ COLOR 检查期望 has_vertex_colors=True；19 台账 Docs/replica-manifest.json 按当前哈希 883c4cfb… 冻结（与 LXJ-465 旧 pin 96bfea43… 不同 = 既有 BLK-001）；17 默认契约不变（17 回归与改前一致，17 资产/关卡未动）；LXJ-748 探针：19.stm/map/hfl/vcl/vch 5/5 共享条目逐字节一致；LXJ-759 材质：28 STM 槽全解析（0 缺失，MI_unresolved 无槽引用），.tif/.TIF 7 个唯一 stem masked、.tga/.TGA 14 个唯一 stem dds 走 base；HFL 39 槽 36 用到全解析 0 缺失；材质为 base color+roughness 近似（同 17），截图为 3 脚手架光照下两机位、未与客户端同机位参考帧对照；17 默认 --map 17 输出与台账哈希不变；LXJ-760 摆件：20 条 GX_OBJECT 全为 .chr，按客户端 GXObject.cpp:390 规则摆放（APPLY_HFIELD 5 行用 HFL、其余 15 行表 y；yaw=(180−deg(angle))%360；cast_shadow=EFFECT 反向）；4 模型为静态 bind 姿态、ANM 动画（hwalo01 UV 16 帧 / b_grass_01 UV 80 帧 / 19_water 顶点 100 帧 / bandi 位置 450 帧）只在 plan 记录未复刻（下一候选 map19_object_anim）；b_grass_01/bandi 为 billboard 面片在 UE 固定朝向；b_grass_01 表 y −498.83 vs HFL 1026.94 等表 y 行按客户端规则原样（埋地/悬空）；「9 只怪」固定源无刷点不做；截图 3 张（火盆+火焰、火盆近景、盆地水面） |

## M2 主流程界面 UI

- 目标：按原作窗口表复刻沿主流程用到的窗口（背包 / 装备 / 技能 / 角色 / 地图 / 聊天 / 设置 / 退出 …）
- 退出条件：每个窗口单元有原版 UI 数据依据 + UMG 实现 + 回读或对齐账

| 单元 | 名称 | 状态 | 级别 | 2026基线 | 验收命令 → 期望 | 证据与备注 |
| --- | --- | --- | --- | --- | --- | --- |
| M2.UI.WINDOWS | 原作主流程窗口系统（D23 记 253 窗口：背包 / 装备 / 技能 / 角色 / 地图 / 聊天 / 设置 / 退出 …） | `not_started` | none | differs | — | 未开始：除前端 5 面板外未建；P3-02 只有 shape-only 目录浏览（见 M2.CATALOG.TABLES）；LXJ-754 探针：InterfaceScript 6 个不同（11_N/19/24/56/BigMap/QuestTotal）+ 2 个仅 2026（MainEvent/AutoHunting_N）→ differs |
| M2.CATALOG.TABLES | 原版目录 / 数据表 shape-only 浏览（110 表） | `readback_verified` | static_extract | differs | `py Tools/original_import/p3_catalog.py --check` → `ORIGINAL_REPLICA_P3_CATALOG: PASS tables=110 catalog_refs=110 shown_fields=7 column_semantics=0 datatable_imports=0 b_needs_owner=10 unapproved_b_claims=0` | LXJ-719（2026-12-30）原 PASS；LXJ-749（2026-12-31）：--assemble → headless UE --build（entries=110）→ --readback（source_match=110）→ PASS + self-test 20 false promotions rejected；LXJ-749 重钉完成；shape-only 不是原版窗口 UI；LXJ-752：110 表中 22 张 2026 与 2025 不同（ItemList/SkillList/MonsterList/ModList_M/W/AvatarEquip/Dealitem/…，清单见 baseline-diff-2026-loose.json），88 张一致 → 依赖这些表的目录需按 2026 重取；LXJ-755：22 表 2026 解码对照 rows 140,878→145,997、common 107,515（详见 c03-tables-2026-diff.json） |

## M3 全量内容

- 目标：其余 73 张图、NPC / 商店 / 任务、宠物 / 泰坦、特效、音频事件、全角色库等
- 退出条件：全部单元 verified 或 blocked 有据；未验证项不写 verified

| 单元 | 名称 | 状态 | 级别 | 2026基线 | 验收命令 → 期望 | 证据与备注 |
| --- | --- | --- | --- | --- | --- | --- |
| M3.MAPS.OTHER | 其余 73 张地图（75 − 17 − 19） | `not_started` | none | identical | — | 未开始（D19）；LXJ-748 探针：1.stm、2.stm 共享条目一致（抽样；Map.pak 4,381 共享条目全量已证一致） |
| M3.NPC.SHOPS | NPC 对话 / 商店 / 任务 | `not_started` | none | differs | — | 未开始；B09 needs_owner；LXJ-748：NPC.pak 422/422 共享条目逐字节一致；LXJ-754 探针：Npc_Script.bin（InterfaceScript）/ Npc_Msg.bin / Npc_HyperText.bin / StaticNpc.bin 2026 不同，Resource/Npc_Script.bin 仅 2026 → differs |
| M3.PET.TITAN | 宠物 / 泰坦 | `not_started` | none | differs | — | 未开始；B08 needs_owner；LXJ-748 清单见 baseline-diff-2026.json（Pet +17：p034.. 等）；LXJ-754 探针：PetList.bin / PetMergeList.bin / PetDetail.bin / PetInven.bin / PetMerge.bin 2026 不同 → differs |
| M3.EFFECTS | 特效（BEFF / BEFL / BSAD） | `blocked` | none | identical | — | 研究区 dispatch effect_content blocked（effect_semantics, runtime_binding）；Effect.pak 文件级哈希两侧不同但全部条目载荷一致（原因未查明，不影响逐条等价） |
| M3.AUDIO.EVENTS | 音频事件（SoundList → 事件播放） | `extracted` | static_extract | differs | — | LXJ-563（研究区 audio_event_mapping done）；事件消费 / 循环 / 音量 / 空间规则未定，未接玩法；LXJ-752：Sound/SoundList.bin 在 2026 与 2025 不同（63,870→67,518 B）→ 需按 2026 重取/核对 |
| M3.VIDEO.INTRO | 开场视频 Intro（AVI / MPEG-1 PS） | `blocked` | none | identical | — | LXJ-463 探针完成，owner 2026-12-15 搁置；LXJ-754 探针：Image/Movie/Intro.avi 两侧逐字节一致（不在 loose diff 清单，sha256 两侧相同） |
| M3.CHARACTERS.ALL | 全角色 / 武器模型动画库（7,102 MOD / 4,053 ANM 全量） | `extracted` | static_extract | differs | — | LXJ-464（2026-12-15）；全量导入未开始；LXJ-748：2026 独有 386 条清单见 baseline-diff-2026.json（待鉴定）；LXJ-754 探针：ModList_M/W、AvatarEquip、WearedHatListIncludeHair、PhysiqueHairList、Tooltipinfo 2026 不同（+ Character.pak 386 条仅 2026）→ differs |

## X 横向底座

- 目标：基准差异台账、批量导入管线、研究供给、打包 / 启动器、自动化测试
- 退出条件：支撑 M0–M3；对应门禁全绿

| 单元 | 名称 | 状态 | 级别 | 2026基线 | 验收命令 → 期望 | 证据与备注 |
| --- | --- | --- | --- | --- | --- | --- |
| X.BASELINE.DIFF | 2026 已装版 vs CN2025 基准差异台账 | `readback_verified` | static_extract | n/a | `py Tools/baseline_diff_2026.py --check` → `BASELINE_DIFF_2026: PASS paks=7 shared=17752 shared_equal=17752 shared_diff=0 only_2025=0 only_2026=543 entries_2026=18295` | LXJ-748（2026-12-31）：两侧 7 包只读逐条重算——共享 17,752 全等 / 仅 2025 = 0 / 仅 2026 = 543（Map 117 xmas*、Character 386、monster 23、Pet 17）；--verify 复算一致；2026 版本 CNMX26122301 15090101、2025 版本 CNMX24102402 15090101；543 条 2026 差异条目用途未鉴定；散文件见 X.BASELINE.LOOSE（LXJ-752）；差异用途见 X.DIFF.TRIAGE（LXJ-753） |
| X.BASELINE.LOOSE | 2026 已装版 vs CN2025 散文件差异台账（*.pak 之外） | `readback_verified` | static_extract | n/a | `py Tools/baseline_diff_2026_loose.py --check` → `BASELINE_DIFF_2026_LOOSE: PASS files_2025=5024 files_2026=5255 shared=5020 shared_equal=4937 shared_diff=83 only_2025=4 only_2026=235` | LXJ-752（2026-12-31）：两侧散文件逐字节重算——共享 5,020（一致 4,937 / 不同 83）/ 仅 2025 = 4（$PLUGINSDIR 安装器残留）/ 仅 2026 = 235（Data 4、GameGuard 32、Image 107、Ini 3、Resource 76、ServerSet 12、Sound 1）；--verify 复算一致；83 个不同文件含 22/110 张 C03 表（ItemList/SkillList/MonsterList/ModList_M/W/AvatarEquip/Dealitem/…）、Sound/SoundList.bin、Ini/ServerList.bin、Image/*.bin 与 InterfaceScript 若干、3 个 SS3D*.dll、exe、MHCN.ini 等 → 依赖 CN2025 散文件的单元需按 2026 重取/核对；前端面板布局 bin 中 ServerListDlg/IDDlg/IDDlg_N/NumberPad/CharMakeNewDlg/CharSelectDlg.bin 共享一致，IDDlg_N2.bin / IDDlg_N3.bin 为 2026 独有（only_in_2026；LXJ-753 更正）；差异用途见 X.DIFF.TRIAGE（LXJ-753） |
| X.DIFF.TRIAGE | 2026 差异条目用途鉴定（861 条：pak 543 + 散文件仅 2026 235 + 散文件不同 83） | `readback_verified` | static_extract | n/a | `py Tools/triage_diff_2026.py --check` → `DIFF_TRIAGE_2026: PASS entries=861 pak_only=543 loose_only=235 loose_diff=83 uncategorized=0` | LXJ-753（2026-12-31）：861 条差异 100% 归类 30 类（名称/目录/结构证据；未运行客户端、未解析内容语义）——pak：Map 117 xmas 活动、Character 317 costume_parts + 35 wings + 12 set_equip + 15 slime + 7 bluesnake、monster 23、Pet 17；仅 2026 散文件：InterfaceScript 42、MonsterScript 65、GameGuard 32、ServerSet 12、Image/MunpaMark 31、UnionMark 12、Image 2D 22（含 4 张 *soft_atlas）、Resource 数据表 6、EffectScript 5、Data 4、Ini 3、圣诞 BGM 1；不同共享散文件：C03 表 22、Image 2D 18、InterfaceScript 14、Image/*.bin 13、root 二进制 9、Resource 其他 4、SoundList、ServerList.bin、GameGuard.ini；用途是名称/路径/结构推断，不代表已验证的运行时行为；IDDlg_N2/N3 为 2026 独有（更正 LXJ-752 原句）；差异对现有实现的具体影响待 per_unit_baseline_reconcile 逐单元核对 |
| X.BASELINE.RECONCILE | 逐单元 baseline_2026 核对（9 个 pending_diff 单元的散文件探针） | `readback_verified` | static_extract | n/a | `py Tools/unit_baseline_reconcile.py --check` → `UNIT_BASELINE_2026: PASS units=9 identical=2 differs=7 unverified=0` | LXJ-754（2026-12-31）：9 单元探针——identical 2（M3.VIDEO.INTRO：Image/Movie/Intro.avi 两侧一致；X.IMPORT.AUDIO：12 MP3 + 4 WAV 探针一致）；differs 7（FRONT.PANELS：image_msg.bin / image_path.bin / 2D/6.tif 不同 + IDDlg_N3 仅 2026；STATE_MACHINE：IDDlg_N3 仅 2026；UI.WINDOWS、NPC.SHOPS、PET.TITAN、CHARACTERS.ALL、IMPORT.TEXTURES 18 tif 不同）；M0.FLOW.ENTER_WORLD → n/a（离线适配）；探针是工具实据引用的代表集，非穷尽全部依赖；differs 只说明原版文件 2026 与 2025 不同，不表示已按 2026 重取；5 个 M1 原型单元（COMBAT/MONSTERS/LOOT_INVENTORY/PROGRESSION/HUD）仍 pending_diff 并补注了 2026 对应表差异 |
| X.DIFF.TABLES | 22 张不同 C03 表的 2026 重新解码与 shape 对照 | `readback_verified` | static_extract | n/a | `py Tools/c03_tables_2026_diff.py --check` → `C03_TABLES_2026: PASS tables=22 decoded=22 blocked=0 rows_2025=140878 rows_2026=145997 rows_common=107515` | LXJ-755（2026-12-31）：22 表两侧解码——行数合计 140,878→145,997、共同行 107,515（only25 33,363 / only26 38,482）；行数增 18 / 减 2 / 同 2；version_base 15042016→20230131 6 张；列数变 2 张（ItemList 61→63、AutoHuntingInfo None→5）；行内容几乎全变 TCImgList、ItemList（common=0）；2025 侧 rows 与 c-c03.json 全一致；只做 shape 级对照：不命名列、不解释字段语义/玩法；rows_common=0 的 ItemList/TCImgList 与行数同但内容不同的 MonsterSpeechList/DealCashItem_N 等语义差异未查明；下游单元按 2026 重接是后续卡 |
| X.DIFF.UI_DATA | 前端 UI 文本/路径/atlas 2026 差异（image_msg / image_path / 1.tif / 6.tif） | `readback_verified` | static_extract | n/a | `py Tools/ui_data_2026_diff.py --check` → `UI_DATA_2026: PASS msg_ids=1422->1939 msg_changed=18 path_ids=243->288 path_changed=6 tif_diff_px=1.tif:154778,6.tif:45562` | LXJ-756（2026-12-31）：image_msg 1422→1939 ids（仅 2026 517，改 18，前缀前端 19 文本 id：18 same、1698 only_2026、0 changed）；image_path 243→288 ids（only26 45，改 6 行：138/141 尺寸 512→1024、239–242 路径顺移、242 原空→title_my_13）；index 201 两侧同为 6.tif 1024x1024；1.tif 像素差 154,778/1,048,576 (14.76%, mean 8.36, bbox 全图)；6.tif 像素差 45,562 (4.35%, mean 145.45, bbox 0,67-1023,1001)；只记差异事实：不解释原因/界面影响、未按 2026 重取 atlas/文本、未逐区域核对前端用到的 atlas 矩形；当前实现 atlas 源为 2025 1.tif 与 6.tif（prepare_charmake_atlas/prepare_login_ui_n3） |
| X.IMPORT.TEXTURES | 复刻贴图导入（7,135 张 → /Game/Replica/Textures） | `readback_verified` | static_extract | differs | `bash Tools/uepy.sh Tools/replica_assets_audit.py` → `REPLICA_ASSETS: PASS（TEXTURES: 7135 REGISTRY: 7135 MISSING: 0 EXTRA: 0 WRONG_CLASS: 0 DUPLICATE_NAMES: 0）` | LXJ-454（§475）、LXJ-457 加载冒烟（§478）；LXJ-748：pak 内共享条目已证与 2026 逐字节一致；LXJ-754 探针：image census 含散图（Image/2D 18/18 探针 2026 不同：Title07/Item_15/6.tif 等）→ differs（按 2026 重取） |
| X.IMPORT.AUDIO | 复刻音频资产导入（467 WAV + 12 MP3 → /Game/Replica/Audio） | `readback_verified` | static_extract | identical | `bash Tools/uepy.sh Tools/replica_assets_audit.py` → `REPLICA_ASSETS: PASS（AUDIO: 467 REGISTRY: 467 MISSING: 0 EXTRA: 0 WRONG_CLASS: 0 DUPLICATE_NAMES: 0）` | LXJ-455（§476）、LXJ-462（2026-12-12）；LXJ-748：pak 内共享条目已证一致；LXJ-754 探针：12 MP3 + 4 WAV 探针均一致（Sound 491/492 共享一致，唯一不同 SoundList.bin 非音频）→ identical；2026 另有 1 首新增 Sound/bgm/Christmas_Town.mp3（仅 2026，未导入） |
| X.PIPELINE.P1 | 原版资产确定性导入管线 pilot（7 包 / 21 源） | `readback_verified` | static_extract | identical | `py Tools/audit_original_import.py --phase P1` → `ORIGINAL_IMPORT_P1: PASS sources=21 imported=7 deterministic=2/2 unproven_formal_assets=0 placeholder_refs=0` | LXJ-713（2026-12-30）；本卡 2026-12-31 复跑 PASS；样张级管线，未扩为批量供给；LXJ-748 探针 boss01.chx@monster.pak 共享条目逐字节一致 |
| X.PACKAGING.SHIPPING | Shipping 打包与启动器 | `readback_verified` | derived | n/a | `py Tools/check_package_freshness.py` → `PACKAGE FRESH` | LXJ-751（2026-12-31）：Package.ps1 -Config Shipping（编辑器运行中，Skipping Editor build）重烤 → PACKAGE FRESH（by 37.0 min）；真启动 Shipping exe（pid 5616）用 -LXJAutoShot 截 Saved/Screenshots/LXJ751_packaged_login.png（1440×900，含 UMG 服务器列表）；与 LXJ746 PIE 场景区 meanAbs 3.6/255，与旧包 LXJ797 meanAbs 94 → 新 L_Login 已进包；mtime 新鲜度不等于 cook 字节逐字节等价；只截登录初始一帧，未在打包版点连接/二级密码（编辑器 PIE 有 LOGIN_PANEL PASS）；Shipping bLogFiles=False 不落日志文件 |
| X.RESEARCH.SUPPLY | 研究区 dispatch 供给（ready 7 / blocked 4） | `extracted` | static_extract | n/a | `py Tools/next_task.py` → `RESEARCH_DISPATCH: ready=7 blocked=4` | 2026-12-31 实测：ready=7 blocked=4；blocked: effect_content / ui_layout_events / data_tables / network_protocol；dispatch 未反映工程已完成项（texture / wav / mp3 done）；video_playback 已搁置 |

## 更新规则

1. 单元是客户端功能单元，不是任务卡；新工作落进某个单元，或新增单元。
2. `readback_verified` / `original_verified` 必须带可复制命令与期望输出；`original_verified` 还必须有 `runtime_observed` 证据（owner 批准的观察）。
3. 只写已有证据的状态；证据日期/卡号写进 `evidence`。没把握就写 `implemented`/`extracted`，不得写 verified。
4. `baseline_2026` 只有已证逐字节相同的条目才能写 `identical`；其余 `pending_diff`。
5. 改完 JSON 跑 `py Tools/replica_coverage.py --write` 重新生成本文件，再 `--check` 确认一致。
