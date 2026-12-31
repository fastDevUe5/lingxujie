# LXJ-764 报告：前端 UI 数据 2026 重取（1.tif → T_CharMakeAtlas；6.tif / image_msg / image_path 核对不变）

日期：2027-01-01；任务卡：`Docs/tasks/LXJ-764.md`；原资产修改：`否`（只读 2026 已装客户端 `C:\MoyoI\新墨香\Image\2D\{1,6}.tif`、`Image\{image_msg,image_path}.bin` 与 2025 `moxiang-study\client\...`；写工程 `Tools/`、`Assets/UI/char_make/T_CharMakeAtlas.png`、`Assets/OriginalClient/manifests/ui-atlas-2026-apply.json`、`Content/UI/CharMake/T_CharMakeAtlas.uasset`（重导）、`Docs/`）。
起点：`current.json.next_candidates[0]` = `ui_atlas_2026_reextract_apply`；前置 LXJ-756（只记差异）。

## 1. 决定（实测，进台账 `ui-atlas-2026-apply.json`）

| 文件 | 2026 vs 2025 | 决定 |
| --- | --- | --- |
| `Image/2D/1.tif`（`T_CharMakeAtlas` 源） | 整图 154,778 px 不同；**实现用到的 40 个 rect 内只差 alpha**（RGB 0 差）：创建/服务器列表对话框底 (253,0)-(504,389) 89,431/97,639 px（其中 86,625 px α+16：179→195；另 α+15 988 px、α+1 503 px…）；选角/二级密码底 (505,0)-(701,345) 60,486/67,620 px（α+16 58,036 px）；按钮/关闭/数字键/顶钮/退出角 6–9 px（α→0）；四角/边 α→0。用到 rect 外另有 4,043 px 含 RGB 差（未用 art） | **按 2026 重取** → `Assets/UI/char_make/T_CharMakeAtlas.png` 2025 `d6d21c8f…`（288,100 B）→ 2026 `d3ee52fa2d8f623cc2026b248653f90c7d576191f0595499937db4f112e4a3f3`（294,913 B；RGBA sha `6b1c7e29…`）；整图随 2026 更新 |
| `Image/2D/6.tif`（page 201 / `T_LoginCheckbox` 源） | 6.tif 整图 45,562 px 不同（rows 64–191 / 832–1023），但用到的裁剪格 (751,0)-(769,36) 2025/2026 **字节相同**（RGBA sha `5918043e…`） | **不变**：`T_LoginCheckbox.png` 仍 `3cf6b69d…`（18×36），不改资产 |
| `Image/image_msg.bin` | 1,422→1,939 ids（仅 2026 517、改 18：102–107、292、867、1204、1354–1362）；**实现用到的 35 个 id**：34 same、`1698` 仅 2026（LXJ-739 已按 2026 用）、0 changed/missing；18 改动 id 与其余 516 新 id 未被实现引用 | **无需改文本** |
| `Image/image_path.bin` | 243→288 ids（改 6 行：138/141/239–242）；index 201 两侧同 `./image/2D/6.tif 1024 1024 202`；改动行未被实现引用 | **无需改** |

用到 35 个文本 id = LXJ-756 frontend 19（22/23/24/25/97/170/221/224/267/471/472/473/475/1020/1198/1199/1266/1267/1698）+ 26/27/28/29/30（选角文本）+ 33/38/41/42/44/50/51/52/53（创建文本）+ 171（选角标题）+ 173（创建标题）。
用到 40 个 `T_CharMakeAtlas` rect = `LXJCreationWidget.cpp` / `LXJLoginWidget.cpp` / `LXJSelectWidget.cpp` 的 `FBox2D` 字面量 + 计算出的 6 个 22×19 叶形箭头（`HelperFrameRects` 属 `T_HelperSprite`、`(0,0,18,18)/(0,18,18,36)` 属 `T_LoginCheckbox`，不计入）。

## 2. 做了什么

- 新增 `Tools/ui_atlas_2026_apply.py`（`--write/--check`）：读两侧 1.tif/6.tif/image_msg.bin/image_path.bin → 校验冻结 sha、派生 PNG 确定性（`PCA.png_rgba`）、逐 rect 差异（diff_px / rgb_diff_px / alpha_only_px / alpha_delta_top / range / mean_abs_channel_diff）、35 个用到文本 id、index 201；`--write` 写 2026 PNG + 台账 `Assets/OriginalClient/manifests/ui-atlas-2026-apply.json`；`--check` 重算 == 台账 + 磁盘 PNG == 2026 派生 + 6.tif 裁剪 == 磁盘 `T_LoginCheckbox.png` RGBA + 文本/路径事实 + 失败条件（RGB 差出现、裁剪变化、用到 id 变化、index 201 变化）。
- `Tools/prepare_charmake_atlas.py`：默认源改 2026 已装客户端（`LXJ_LIVE_INSTALL`/`C:\MoyoI\新墨香\Image\2D\1.tif`，argv[1] 仍可覆盖 2025 路径复现旧 PNG）；docstring 更新。
- 新增 `Tools/build_charmake_atlas.py`（uepy，运行中编辑器 pid 6272）：`AssetImportTask` + `TextureFactory` `replace_existing=True` 重导 `Assets/UI/char_make/T_CharMakeAtlas.png` → `/Game/UI/CharMake/T_CharMakeAtlas`，设 `TEXTUREGROUP_UI`/`TMGS_NO_MIPMAPS`/`TC_EDITOR_ICON`/`sRGB=True`，写戳记 `Saved/ui_atlas_import_stamp.json`（PNG sha）；幂等：档案+导入源+戳记+尺寸全对 → `up to date`（imported=0）。
- 临时验证脚本（`Saved/scratch/`，不入库）：`lxj764_verify_export.py`（官方 `AssetExportTask`+`TextureExporterPNG` 导出回读）、`lxj764_pie.py` + `lxj764_load_login.py`/`lxj764_restore.py`/`lxj764_state.py`（L_Login PIE：`Tools/login_panel_check.py` + SlateInspector Snapshot/Screenshot + StopPIE + 恢复 L_Character + reset_view）。
- 文档/覆盖：新覆盖单元 `X.APPLY.UI_2026`（readback_verified / static_extract / n/a）；`M0.FRONT.PANELS` evidence/notes 追加（`baseline_2026` 保持 `differs`）；`X.DIFF.UI_DATA` notes 追加；`Docs/CREATION-UI-ATLAS.md` §2 更新（2026 源、alpha 数值、sha）；计划 §1/§7 同步。

## 3. 结果

### 3.1 数据侧

```
py Tools/ui_atlas_2026_apply.py --write
# UI_ATLAS_2026_APPLY: WROTE Assets/OriginalClient/manifests/ui-atlas-2026-apply.json
# UI_ATLAS_2026_APPLY: WROTE Assets/UI/char_make/T_CharMakeAtlas.png (294913 bytes sha256=d3ee52fa2d8f623cc2026b248653f90c7d576191f0595499937db4f112e4a3f3)
py Tools/ui_atlas_2026_apply.py --check
# UI_ATLAS_2026_APPLY: PASS tif1=applied png_sha=d3ee52fa2d8f tif6=unchanged checkbox=3cf6b69d6afd msg_used=35 used_changed=0 path201=same
py Tools/prepare_charmake_atlas.py
# TIFF 1024x1024 samples=4 extra=0
# wrote Assets\UI\char_make\T_CharMakeAtlas.png (294913 bytes) sha256=d3ee52fa…
# RGBA sha256=6b1c7e29f6ebb525cd0d8c389669ba99487aa5db67d074f4914110925731d3fb
# alpha sample: dialog body=195 titlebar=255
```

### 3.2 UE 重导 + 导出回读

```
bash Tools/uepy.sh Tools/build_charmake_atlas.py
# 首跑：re-importing /Game/UI/CharMake/T_CharMakeAtlas (state=ok source=…/t_charmakeatlas.png stamped=False size=(1024, 1024))
#       CHARMAKE_ATLAS_TEXTURE: PASS name=T_CharMakeAtlas path=/Game/UI/CharMake/T_CharMakeAtlas size=1024x1024 imported=1 lod_group=<TEXTUREGROUP_UI: 16> mip=<TMGS_NO_MIPMAPS: 13> comp=<TC_EDITOR_ICON: 7> srgb=True png_sha256=d3ee52fa2d8f
# 次跑：exists: ok (up to date, png_sha256=d3ee52fa2d8f) / CHARMAKE_ATLAS_TEXTURE: PASS … imported=0 …
```

- 官方 `AssetExportTask`+`TextureExporterPNG` 导出回读：`T_CharMakeAtlas` 导出的 RGBA 与磁盘 2026 PNG **1,048,576/1,048,576 像素逐字节相同**；与 2025 1.tif RGBA 比差 154,778 px（其中 RGB 差 4,043 px，均在用到 rect 外）；像素 (378,200) 2025 `(76,76,76,179)` → 回读 `(76,76,76,195)`。`T_LoginCheckbox` 导出 == 磁盘 `T_LoginCheckbox.png`（18×36，未改）。改前 2025 资产同法导出 == 2025 PNG 1,048,576/1,048,576（基线）。
- 首跑 `import_source` 检查发现 TextureFactory 重导后 `asset_import_data.get_first_filename()` 为相对路径（`../../../../../../users/tk/desktop/lingxujie/assets/ui/char_make/t_charmakeatlas.png`，相对 `Content/UI/CharMake`），改用后缀匹配 `source_ok()` 后 PASS。

### 3.3 PIE

- 改前（L_Login，StartPIE `PlayMode_InEditorFloating`）：`LOGIN_PANEL: PASS failures=0`（live-state buttons=6 state=server-list）；SlateInspector Snapshot → window ref `w19` → Screenshot → `Saved/Screenshots/LXJ764_login_before.png`（1442×932，2,143,431 B）。StopPIE → 恢复 `L_Character`（camera 8950,-6200,3900 yaw 0 pitch −2）→ `game_world=None`。
- 改后：`LOGIN_PANEL: PASS failures=0`；window ref `w20`；`Saved/Screenshots/LXJ764_login_after.png`（2,136,774 B）；同样恢复。
- 截图比较（1442×932 同尺寸）：服务器列表窗口区域内 **66,219 px 符合 alpha 179→195 合成模型**（把 before 像素按 `before=76·179/255+bg·(1−179/255)` 反解 bg，再预测 `after'=76·195/255+bg·(1−195/255)`，残差 ≤3/255；模型预测 |Δ|≥6 的像素 108,954 中 60.8% 为该类，其余为标题/表头/文字/按钮等非底板 UI 元素，不随板 alpha 变）；面板外 >12 的像素 2.35%（TSR 噪声基线）；changed 像素 >12 共 82,323（6.13%）。

### 3.4 门禁

- `py Tools/ui_data_2026_diff.py --check` → `UI_DATA_2026: PASS msg_ids=1422->1939 msg_changed=18 path_ids=243->288 path_changed=6 tif_diff_px=1.tif:154778,6.tif:45562`（LXJ-756 差异台账不变）。
- `py Tools/replica_coverage.py --write && --check` → `REPLICA_COVERAGE: PASS units=39 m0=8 m1=10 m2=2 m3=7 x=12 unverified_claims=0`（STATUS: not_started=4 extracted=3 implemented=8 readback_verified=22 original_verified=0 blocked=2）。
- `py Tools/audit_data.py` → 末行 `skill doc : matches FIXED_PAYLOAD_17`（inputs 10/11 = 既有 BLK-001）；`py Tools/audit_original_client_plan.py` → `ORIGINAL_CLIENT_PLAN: PASS dims=8 gaps=26 phases=5 p0_static=16 needs_owner=10 p0_tasks=11`；`bash Tools/audit_tooling.sh` → `RESULT: clean`；`bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading`；`py Tools/retro.py check` → `RESULT: OK`；`py Tools/harvest_skill.py --check` → `class register is up to date`；`py Tools/preflight.py` → `PREFLIGHT: ready`；`py Tools/check_package_freshness.py` → `PACKAGE STALE`（预期：内容已改、未重烤 Shipping）。

## 4. 覆盖与盲区

- 覆盖：4 个 UI 数据文件的 2026 决定（重取/不变）与证据（40 个用到 rect 的 alpha/RGB 逐区统计、6.tif 裁剪格字节相等、35 个用到文本 id、index 201）；2026 派生 PNG 字节确定性（`--check` 复算）；UE 资产导出回读逐像素 == 2026 PNG；导入后尺寸/档案/导入源/戳记读回；PIE `LOGIN_PANEL: PASS`（改前/改后）与截图差符合 alpha 合成模型。
- 盲区：不改 C++（UV 矩形同前；alpha 变化由贴图自然生效）；**未重烤 Shipping**（`PACKAGE STALE`，启动器副本仍是旧 atlas）；未做 CHARMAKE/SELECT 面板 PIE 复查（同一资产、同一 UV 断言逻辑；LOGIN_PANEL 已覆盖 atlas brush 资源/UV 断言，像素硬证据是导出回读）；改前/改后截图差受 TSR 噪声影响（只作方向性证据）；未运行客户端对比；`prepare_login_ui_n3.py` / `prepare_ui_text.py` / `prepare_char_select_ui.py` / `prepare_login_ui.py` 仍以 2025 散文件为源（用到部分已证与 2026 字节/值相同 → 依 D41 等价证据源沿用，不改脚本）；2026 atlas 用到 rect 之外的 4,043 px RGB 差与其它未用 art 差异随整图更新（不影响实现使用的 rect）。

## 5. 产物

- `Tools/ui_atlas_2026_apply.py`、`Tools/build_charmake_atlas.py`、`Tools/prepare_charmake_atlas.py`（改）、`Assets/OriginalClient/manifests/ui-atlas-2026-apply.json`、`Assets/UI/char_make/T_CharMakeAtlas.png`（2026 派生，不入库）、`Content/UI/CharMake/T_CharMakeAtlas.uasset`（重导，不入库）、`Saved/ui_atlas_import_stamp.json`。
- `Saved/Screenshots/LXJ764_login_before.png` / `LXJ764_login_after.png`、`Saved/scratch/lxj764_atlas_export_after.png`（导出回读）。
- 文档：`Docs/tasks/LXJ-764.md`、本报告、`Docs/CREATION-UI-ATLAS.md`、`Docs/plans/replica-coverage.json`（+`Docs/REPLICA-COVERAGE.md`）、`Docs/plans/replica-global-plan.md`、`Docs/NEXT-SESSION.md`（第 820 节）。
