# LXJ-780 · 创建预览默认外观改回创建表 dwData 的 KINRIN 红金甲（23250_lod2 + 27250）

> 原资产修改：`否`（只读固定源 `ModList_M/W.bin`、`ItemList.bin`、`man.chx`/`woman.chx`、`23250_lod2.mod`/`w23250_lod2.mod`/`27250.mod`/`w27250.mod`、`m_kinrin*.tif`/`w_kirin*.tif`；只改工程工具/导出的 glTF/UE 资产，原包不动）
> 日期：2027-01-01　触发：owner：「非常好。那创建角色，多个角色相磁的功能再认真复刻下看，希望能精准」；LXJ-779 审计发现创建预览默认外观与 2026 基准参考 07/08 不符（`Docs/reports/LXJ-779-charmake-select-precision-audit.md` §1.4）
> 任务卡：`Docs/tasks/LXJ-780.md`；基线提交：`4ca4b19c`。

## 1. 结论

**创建预览（男/女）默认装已从蓝袍 23000 轻罗衣 + 27000 土布鞋 改为创建表 dwData 指向的红金 KINRIN 甲 + 靴**，与 2026 基准参考 07/08 的默认外观一致：

| 性别 | 衣 | 鞋 | 槽位/贴图 |
| --- | --- | --- | --- |
| 男 | `23250_lod2.mod` 主网格 `M_Kinrin`（1100v/1012t，2 材质组）+ 68t 代理 `m_kirin2` | `27250.mod` `M_kirin_s`（328v/252t） | `23250_lod2_mat0/1` → `M_Char_m_kinrin_push`（`T_m_kinrin`）；`27250_mat1/0` → `M_Char_M_kinrin_s_push`（`T_M_kinrin_s`）；`m_hand01_mat1` → `M_Char_m_hands` |
| 女 | `w23250_lod2.mod` 主网格 `w_kirin`（1015v/1024t）+ 72t 代理 `w_kirin2` | `w27250.mod` `w_kirin_s`（414v/296t） | `w23250_lod2_mat0/1` → `M_Char_w_kirin_push`（`T_w_kirin`）；`w27250_mat1/0` → `M_Char_w_kirin_s_push`（`T_w_kirin_s`）；`w_hand01_mat1` → `M_Char_W_handfoot` |

面板文本（真 UMG 点「性别」右箭头后）：侠女 / 双办甜甜1 / 可爱1 / 剑 —— 与参考 08 面板逐项一致；男面板 侠士 / 啡色短发1 / 鹰眼1 / 剑 与参考 07 一致。

## 2. 根因链（为什么之前是蓝袍）

1. **创建表 dwData 才是所穿物品**：固定源 `CharMake_SelectOption` 隐藏衣/鞋行 `CMID_ClothType value=24250`、`CMID_BootType value=28250`（标签「轻罗衣/土布鞋」只是显示文本）。`ItemList` col32：24250 → 152、28250 → 210；`ModList_M[152]='23250_lod2.mod'`、`[210]='27250.mod'`（女 `w23250_lod2.mod` / `w27250.mod`）。LXJ-511 改为按标签精确同名解析（23000 / 27000），依据是 `Docs/reference/charmake_front.png` —— 那是**游戏内角色截图**，不是创建界面。
2. **`_lodN` 文件里有多个网格对象，而 `Tools/mod_inspect.py::report()` 只看 `meshes[0]`**：
   - `23250_lod2.mod` 文件序：`m_kirin2`（70v/68t，1 材质组，只绑 L/R Thigh 的代理）→ `M_Kinrin`（1100v/1012t，2 材质组，27 骨含 12 根裙甲链骨 Bone11..24）；材质块 `M_kinrin.tif` ×2。`w23250_lod2.mod`：`w_kirin2`（72v/68t）+ `w_kirin`（1015v/1024t，32 骨含 15 根链骨）。
   - 裸 `23250.mod`（325v/482t，材质 `sm_dress01.tga`）是另一件旧袍（`M_bd02`），**不是** ModList 条目所指。历史文档把它当「23250 本体」→ 误判「23250 是裤子/短上衣」。
3. **女贴图未进项目 store，走了未翻行的 legacy 导入**：`w_kirin.tif` / `w_kirin_s.tif` 只在研究区 `extracted/Character`；`extract_character_sources.py` 的 `PACK_PATTERNS` 缺 `w23250*`/`w27250*` → `lxj_sources.find("tif", …)` 返回 None → `ensure_texture` 直接导原始 `.tif`（LXJ-518 规则：`.tif` 必须翻行）。男 `m_kinrin*.tif` 在 store 内所以首轮就是翻行的。
4. 旧的 `TEXTURE_OVERRIDES = {"23250": "sm_dress02", "27250": "m_foots"}`（2026-11-30 按游戏内截图对照）与数据矛盾。

**参考对照（目视 + 量化）**：`Saved/scratch/lxj780/zoom_male_torso.png`、`zoom_female_torso.png`、`sbs_male_char.png`、`sbs_female_char.png`（左=我方 PIE，右=参考 07/08）：护肩红金、胸甲金色龙纹、腰带扣、红格纹护臂、白色金边前后摆、裙甲侧片、红金护胫靴的图案与方位（上下不翻、不回文）逐项对应。女版与参考 08 同样逐项对应。

| 指标（角色区，参照坐标盒；ours 按最佳平移 dy=14/12,dx=20 对齐） | 旧（蓝袍，LXJ-779） | 新（KINRIN 甲） | 参考 07/08 |
| --- | --- | --- | --- |
| 男：灰度相关 / meanabs | 0.146 / 46.8 | **0.192 / 43.8** | — |
| 男：R>G 像素占比（红系） | 0.432 | **0.482** | 0.640 |
| 男：区域均值 RGB | (59.5,45.2,35.8) | (64.4,42.6,28.5) | (96.8,65.5,41.2) |
| 女：灰度相关 / meanabs | — | 0.294 / 41.0 | — |
| 女：R>G 像素占比 | — | 0.528 | 0.666 |
| 整幅灰度相关（去面板/助手区）男 | 0.2475 | **0.2660** | — |
| 整幅灰度相关女 | — | 0.2957 | — |

剩余差值（区域均值约为参考 0.66 倍、整体偏暗偏冷；最佳平移仍在 (dy≈12–14, dx≈20)）属于**场景光照/后处理/取景**，与 LXJ-779 审计的「场景亮度 p90 68/69 vs 83/88」同一候选（`charmake_select_scene_light`），本卡未改。

## 3. 改动

- `Tools/creation_part_lists.py`：`resolve_option_item()` 信任 option `value`（dwData；标签不符时只打印说明；仅 dwData 非该类物品时回退标签）；`model_for()` 返回 ModList 条目原名（不剥 `_lod\d+`）并校验在 extracted Character 中存在；头注释更新。
- `Assets/UI/character_creation_parts.json`：`py Tools/creation_part_lists.py --write` 重新生成（male base=`23250_lod2,m_hand01,27250`；female base=`w23250_lod2,w_hand01,w27250`）。
- `Tools/build_character.py`：`TEXTURE_OVERRIDES = {}`（清掉 sm_dress02/m_foots）；`WEARABLE_PARTS` 加 `23250_lod2`、`w23250_lod2`、`27250`、`w27250`。
- `Tools/extract_character_sources.py`：`PACK_PATTERNS` 加 `w23250*.mod`、`w27250*.mod`；重跑提取（写 5 mod + 3 贴图进 `Assets/Moxiang/client_sources/`：`w23250*.mod`、`w27250.mod`、`w_kirin.tif`、`w_kirin_s.tif` 等；unchanged 250）。
- `Tools/creation_motions_check.py`：`BASE_MODS` = `23250_lod2` / `w23250_lod2`；`cloth_bones_used()` 取**全部** mesh 块的权重并集。
- `Tools/charmake_scene_check.py`：`BASE_SLOT_PLAN` = {`23250_lod2_mat`: `M_Char_m_kinrin_push`, `m_hand01_mat`: `M_Char_m_hands`, `27250_mat`: `M_Char_M_kinrin_s_push`}；`STALE_BASE_SLOT_PREFIXES` = (`23000_`, `27000_`)；新增女 base 检查（`FEMALE_CREATION_BASE`、`FEMALE_BASE_SLOT_PLAN` = {`w23250_lod2_mat`: `M_Char_w_kirin_push`, `w_hand01_mat`: `M_Char_W_handfoot`, `w27250_mat`: `M_Char_w_kirin_s_push`}、`STALE_FEMALE_SLOT_PREFIXES`）与报告字段 `female_base_slots=`。
- 导出：`Assets/Moxiang/ue_import/batch/creation/creation_base.gltf|.bin`、`creation_base_w.gltf|.bin`（`py Tools/export_creation_parts.py --library male --only creation_base`、`--library female --only creation_base_w`）：materials = `23250_lod2_mat0/1, m_hand01_mat1, 27250_mat1/0`（女 `w23250_lod2_mat0/1, w_hand01_mat1, w27250_mat1/0`），6 primitives。
- 编辑器内重导入（2 条资产，非批量）：`bash Tools/uepy.sh Tools/import_creation_base.py`、`bash Tools/uepy.sh Saved/scratch/lxj780_import_female_base.py`（`--library female --only creation_base_w`）；贴图 `T_m_kinrin`（`m_kinrin__tif_flip.png`）、`T_M_kinrin_s`（`M_kinrin_s__tif_flip.png`）、`T_w_kirin`（`w_kirin__tif_flip.png`）、`T_w_kirin_s`（`w_kirin_s__tif_flip.png`，第二次重导后翻行）；材质 `M_Char_m_kinrin_push` / `M_Char_M_kinrin_s_push`（复用，读回采样正确）/ `M_Char_w_kirin_push` / `M_Char_w_kirin_s_push`（新建，push 0.4 cm、used_with_skeletal_mesh=True）。
- 文档：`Docs/CHARACTER-ASSETS.md`（§2 表 23000/27000/24250/28250 行、base_parts 表、LXJ-511 段加 LXJ-780 修订）、`Docs/CREATION-PLAN.md`（LXJ-511 段后注 LXJ-780 修订）、`Docs/UE5-Gotchas.md` #174、覆盖矩阵（M0.CHARMAKE.PREVIEW expect 改 `cloth_bones=12/15 … 54.6`、三单元 evidence）、本报告、卡、retro。

## 4. 实测

```bash
py Tools/creation_part_lists.py --check
# CREATION_PART_LISTS: PASS (42 .mod source(s), both libraries)
#   male   base=23250_lod2,m_hand01,27250 centre=m_body01 rig=m_body01 base_rig=None
#   female base=w23250_lod2,w_hand01,w27250 centre=w_body01 rig=w_hair01 base_rig=w_hair01
py Tools/creation_motions_check.py
# CREATION_MOTIONS: PASS sources=20 slots=20 cloth_bones=12/15 male_cloth_max=54.6 female_cloth_max=48.4 gltf_clips=20 gltf_cloth_max=54.6
bash Tools/uepy.sh Tools/charmake_scene_check.py
# level=/Game/Maps/L_CharMake actors=65 arch=20/20 props=36/36 prop_ok=36 anim=11/11 static=25/25 mesh_ok=1/1 skel_mesh_ok=7/7 base_slots=5 female_base_slots=5 preview=True mode=LXJCharMakeGameMode
# CHARMAKE_SCENE: PASS failures=0
bash Tools/uepy.sh Tools/creation_textures_check.py
# CREATION_TEXTURES: PASS faces=15 hair=16 skipped=1 problems=0
bash Tools/uepy.sh Saved/scratch/check_creation_parts_libraries.py
# CREATION_PARTS_LIBRARIES: PASS female_parts=17 female_base_anims=10 hair=8 face=8 male_hair=3 slots_ok=24 failures=0
py Tools/export_creation_parts.py --library all --check
# 34 part glTF(s) present in ...Assets/Moxiang/ue_import/batch/creation
py Saved/scratch/lxj780_ui_shot.py
# SELECT_PANEL: PASS failures=0 | ... slots 5 count=4 selected=3 ... ; CHARMAKE_PANEL: PASS failures=0 ... INFO cancel button: flow state 4 -> 5
# → Saved/Screenshots/LXJ780_pie_select_ui.png、LXJ780_pie_charmake_ui.png
py Saved/scratch/lxj780_pie_shots.py      # → LXJ780_pie_charmake_male.png（真 UMG 男）
py Saved/scratch/lxj780_pie_open_snap.py + lxj780_female_click.py   # SlateInspector Click 性别右箭头 → LXJ780_pie_charmake_female_ui.png（侠女/双办甜甜1/可爱1/剑）
bash Tools/run_tests.sh                   # completed=185 failed=0 / ALL TESTS PASSED
bash Tools/log_scan.sh                    # RESULT: 0 problem(s) worth reading
py Tools/preflight.py                     # PREFLIGHT: ready
py Tools/replica_coverage.py --check      # REPLICA_COVERAGE: PASS units=40
bash Tools/audit_tooling.sh               # RESULT: clean
py Tools/audit_data.py                    # skill doc: matches FIXED_PAYLOAD_17（1 ledger input 差异为研究区旧改动，既有）
```

材质读回（`Saved/scratch/lxj780_mat_readback.py`）：4 个材质各采样 `T_m_kinrin` / `T_M_kinrin_s` / `T_w_kirin` / `T_w_kirin_s`，表达式含 `VertexNormalWS × Constant → WorldPositionOffset`（push）、`used_with_skeletal_mesh=True`。

**选角场景连带影响**：L_CharSelect 与 L_CharMake 共用 `SK_CreationBase/W`（`Source/LingXuJie/LXJCharacter.cpp:54-55`），重导后选角 4 席也换成红金甲（`LXJ780_pie_select_ui.png`；`SELECT_PANEL: PASS failures=0`）。参考 05 的 4 席是**各自装备**：左后红金甲、中后蓝袍、中前黄绿甲、右棕皮甲 —— 逐人装备数据留给 `select_roster_outfit_preview`（候选）。

## 5. 归属与盲区

- **原版事实**：`CharMake_SelectOption` 衣/鞋 dwData=24250/28250；`ItemList.col32` 152/210；`ModList_M/W[152]`=`23250_lod2.mod`/`w23250_lod2.mod`、`[210]`=`27250.mod`/`w27250.mod`；`23250_lod2.mod` 两网格（`m_kirin2` 70v/68t + `M_Kinrin` 1100v/1012t）与材质 `M_kinrin.tif`；`w23250_lod2.mod`（`w_kirin2` 72v/68t + `w_kirin` 1015v/1024t，`w_kirin.tif`）；`27250.mod` `M_kinrin_s.TIF`；2026 baseline `Character.pak shared=7102 shared_equal=7102`（这些条目 2026 与 CN2025 逐字节一致，等价解码证据源成立）；参考 07/08 图像与面板文本。
- **导入器推断**：`M_Kinrin` 采用 LXJ-518 `.tif` 翻行规则；`push 0.4 cm` 与既有穿戴层一致；两网格全导出（与客户端 mod 数据一致，68t 代理为裙甲片样式，PIE 未见穿帮）。
- **新客户端自定义**：工具改法（dwData 优先、不剥 `_lodN`、`WEARABLE_PARTS`、store 提取模式、检查更新、女 base 检查）；女角 PIE 截图用 SlateInspector Click 真 UMG。
- **盲区**：未重烤 Shipping 并在打包客户端目视创建预览（Content 已改，`check_package_freshness.py` 会报 STALE；真启动器验证前须先按硬规则 0d 重烤）；场景光照/取景残差未修（候选 `charmake_select_scene_light`）；女性默认发型/脸型只验了点击后的默认（双办甜甜1/可爱1）与参考 08 一致，其余 7 发型/脸型/6 武器组合未重拍；旧资产 `M_Char_W_MooMyung_push` 等保留未删（仍被选角/世界玩家以外的旧引用？无引用但无害）。

## 6. 下一步候选（按优先级）

1. `charmake_select_scene_light`：选角/建角场景偏暗偏冷（角色区均值≈参考 0.66 倍，整幅 0.85）+ 取景残差（最佳平移 dy≈12–14, dx≈20）归因到光照/后处理/相机并修。
2. `select_roster_outfit_preview`：选角名册逐人装备（参考 05 四席四套：KINRIN/蓝袍/黄绿甲/棕皮甲）数据驱动换装。
3. `shipping_charmake_verify`：重烤 Shipping + 真启动器进建角/选角画面目视（硬规则 0d）。
4. `runtime_observation_owner_review`（需 owner）。


## 7. Shipping 复烤与真启动验证（2027-01-01 追加，owner 反馈「启动后不是调试时的外观」）

- 原因：启动器拉起的是 `Saved/Package/Shipping` 旧烤包（`PACKAGE STALE: an input is 41.4 min newer than the cooked paks`），Content 改动不会自动进包（硬规则 0d）。
- 步骤：`py Tools/editor_restart.py --action close --reason "package Shipping after LXJ-780 creation outfit rebuild"` → `powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping`（exit 0，Executable 165.3 MB）→ `py Tools/check_package_freshness.py` → `PACKAGE FRESH ... (by 13.5 min)` + `INTEGRITY ... ok` → `powershell -File Tools/EditorGuard.ps1 -Action restart` → `Tools/SetupLayout.ps1` → `Saved/AgentScratch/lxj745_restore.py` + `Tools/reset_view.py`（编辑器 pid 14136，L_Character 默认视角 8950,-6200,3900 yaw 0 pitch -2）。
- 真启动打包客户端（`Saved/Package/Shipping/Windows/LingXuJie.exe -windowed -ResX=1440 -ResY=900 -NoSplash`，`Saved/scratch/lxj770_ship_step.py` 分步点击；坐标以 1440×900 客户区为准）：
  - 登录自动截图 `Saved/Screenshots/LXJ780_packaged_login.png`（2,378,070 B，`lxj797_ship_autoshot.ps1`）；
  - 服务器列表「连接」中心 ≈ (673,566)（不是 588）→ 连接对话框「登录」≈ (688,470) → 二级密码数字键盘 1234（778,423 / 717,392 / 772,392 / 676,392）→「确认」(755,501) → 选角：`LXJ780_packaged_select.png`（4 席均穿 KINRIN 红金甲/靴 = 新包已生效）；
  - 选角面板「创建角色」≈ (1322,134) → 建角：`LXJ780_packaged_charmake.png`（真 UMG 侠士/啡色短发1/鹰眼1/剑 + 红金甲+靴）；
  - 建角「性别」右箭头 ≈ (1385,207) → `LXJ780_packaged_charmake_female.png`（真 UMG 侠女/双办甜甜1/可爱1/剑 + 女性红金甲+靴）。
- 结论：启动器现在显示的就是调试时的红金甲外观；PIE 与打包客户端一致。`lxj780_ship_drive.py` 里旧坐标 (673,588) 系沿用 LXJ-770 脚本的近似值，实际点不中「连接」，已按上面实测坐标更正。
