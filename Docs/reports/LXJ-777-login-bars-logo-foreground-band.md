# LXJ-777 · 登录界面收口：上下登录条按原作 1:1 居中回绕 + 厂牌底条；登录前景石台沿带

> 原资产修改：`否`（只读消费固定源 `103.stm`（Object4440，58_event_wall01 条）、`Image/2D/login_bar_{tm,bm,bm_logo}_1024.tif`、参考 01/05/07/08；新建派生资产 `/Game/Moxiang/SM_LZ_LOGIN_FOREGROUND_STRIP`（Object4440 复制并裁出门洞的 glTF `Saved/LoginForeground/gltf/login_foreground_strip.gltf`，sha256 `1fec6e6d…`）与 `/Game/UI/CharMake/T_LoginBarBottomLogo`（`login_bar_bm_logo_1024.tif` 原样转 PNG，sha256 `4ae30953…`）；重建 `L_Login.umap`；重烤 Shipping）
> 日期：2027-01-01　触发：owner：「你之前说登录场景无石台沿带。有没可能你没有把石台沿带放对位置，以前我好像在UE编辑器看到是有两条石台沿带的。还有整个界面的最上下两块区域的纹理好像也跟原作不太一样。」→「你就不应该这么问，一直都说按原作复刻」。
> 决策：`Docs/DECISIONS.md` D47（登录界面按参考 1:1 复刻：上下条 1:1 居中回绕 + 厂牌底条；石台沿带为相机挂载前景层）

## 1. 结论

### 1.1 上下登录条（「纹理跟原作不一样」的原因与修正）

1. **素材对，画法错**：固定源 `Image/2D/login_bar_tm_1024.tif` / `login_bar_bm_logo_1024.tif` 与 2026 已装版逐字节一致（sha256 `00c25ddf…` / `8ad5490e…`）。
2. **参考 01 的实测**（1440×900 客户区，参考窗口 = 客户区 + 2px 边框 + 21px 标题）：
   - 顶条花纹周期（自相关）**90 px**；素材 `T_LoginBarTop.png` 本身周期 90 px → 原版按**原尺寸 1:1** 画。
   - 底条厂牌列：参考窗口 424..525（墨游，宽 101）、794..1036（eyasoft，宽 242）；素材 214..315（101）、584..826（242）→ 宽度一致、偏移 **+210 ≈ (1440−1024)/2 = 208** → 原版把 1024×128 底条**居中 1:1** 画、两侧回绕平铺；且底条是**厂牌版** `login_bar_bm_logo_1024.tif`（LXJ-777 前我用的是无厂牌 `login_bar_bm_1024.tif`）。
   - 我们的旧实现（`UImage` 1024×128 被拉伸到 1440 宽）→ 实测周期 127 px（=128 横向放大 1.41 倍），底条无厂牌。
3. **修正（UE 官方 UMG/Slate 开关）**：`FSlateBrush::Tiling = ESlateBrushTileType::Horizontal`（`SlateBrush.h:44-60`）；Slate 在 `ElementBatcher.cpp:763-789` 以贴图实际像素宽为周期（`HorizontalTiling = LocalSize.X / TextureWidth`，`TextureWidth = ResourceProxy->ActualSize.X`），tile 原点 = widget 左缘 → 槽位 anchors (0.5,0)-(1,0) / (0.5,1)-(1,1)、Offsets Left=−1536（= 居中条左缘 W/2−512 再向左一整个贴图宽 1024）、Right=−2560、Bottom=128 → 1440 宽时 tile 原点在 −816，屏上 x=0..208 显示贴图 816..1024、208..1232 显示 0..1024、1232..1440 显示 0..208，即**居中 + 回绕**。
4. **三个界面**：`LXJLoginWidget.cpp`（登录）、`LXJCreationWidget.cpp`（创建）改 1:1 居中回绕 + 厂牌底条；`LXJSelectWidget.cpp`（选角）**原本没有登录条**（参考 05 有）→ 补上同样两条。面板断言同步（`LOGIN_PANEL`/`SELECT_PANEL` PASS）。

### 1.2 石台沿带（「是不是放错位置」的答案）

1. **编辑器里看到的两条 = 固定源 `103.stm` 的 `58_event_wall01`**（Object4440/4441：两根纵向路缘石条，各 3335 cm 长、间距 453 cm、三层段 + 四个 93 cm 段端石墩，z −9.5..10.9 cm）。在 `L_Login` 按固定源坐标摆放（x 18732..19229，y −3198..+137），**没有放错**；按 tryD 登录相机它们落在参考视口底（pie row 821.5）以下（远端 pie row ~837），被底部登录条挡住 —— PIE 底行可见（`LXJ775_pie_login_1440.png` rows 838+，`Saved/scratch/owner0101/ours_pie_bottom58_3x.png`），参考里同样看不到。
2. **参考底部那条浅灰石台沿带不是世界几何，是盖在 3D 场景上的相机挂载前景层**（测量）：
   - 参考带（pie 坐标）：顶边平直 **row 785**，底边 ~801.5，全宽，门洞断口 **px 567..844**（= 门板 576..847 宽），凸起石墩块 **936..983** 与 **1396..1436**（顶高 4–5 px）。
   - **遮挡关系**：参考带把木车（수레01/02，世界 y −4178..−3676，地面接触行 ~829..841）整段遮掉；若它是世界几何，其底边贴地线（row 801.5）对应地面 y≈−4460（比车远），车应该画在它前面 → 只能是画在场景前面的前景层（相机挂载）。
   - **颜色**：参考带均值 (185.8,174.8,149.4) ≈ 固定源 `58_event_wall01` 贴图浅色石区均值 (185,174,151)；我们 PIE 里 58 条渲染色 (172,162,143)。
   - **比例**：58 条长 3335 cm；参考带在深度 3882 cm 时 3335 cm 会超出 1440 宽（1525 px），在 4118 cm 正好铺满；段端石墩 t=0.662/0.986 落在参考凸起块位置（933..973/1399..1439 ↔ 936..983/1396..1436）。
   - **验证 103.stm 无对应世界几何**：全部 361 物体 / 28,803 三角扫描（`stm_band_tris2.py`、`low_vert_scan.py`）——墙脚两翼（x<18039、x>19905）没有任何低几何；门两侧只有 `103_pillar01` 的低平台（Object2225/2361）、石墩（Object1803）与楔石（Object01）。
3. **实现（新客户端自定义层，固定源网格 + 材质）**：
   - `Tools/prepare_login_foreground.py`：从固定源 `103.stm` 读 Object4440（128 顶点/64 三角，VCL 顶点色、raw UV），按门洞裁切（网格 y −1885..−1242 ↔ 1440 帧 px 567..844，裁后 152 顶点/80 三角）→ `Saved/LoginForeground/gltf/login_foreground_strip.gltf`。
   - `Tools/build_creation_scene.py`：`import_login_foreground_mesh()`（官方 Interchange，`SM_LZ_LOGIN_FOREGROUND_STRIP`）；`build_login_foreground(camera)`：`StaticMeshActor` `LoginForegroundBand`，`M_LZ_103C_58_EVENT_WALL01`、`cast_shadow=False`、挂 `LoginSceneCamera`；相对旋转 `make_rotation_from_axes(X=(0,0,1),Y=(0,1,0),Z=(-1,0,0))`（mesh x→相机上、y→右、z→−前），相对位置 **(2800, 1040.7, −11718.2)**、相对缩放 **(0.596, 0.680, 1.0)**：条横放（rolled）把 43 cm 宽立成带高，排在木车前面（深度 2800 < 车 3218），顶边 row 785、底边 row 801.5、门洞 567..844、石墩块落在 933..973 / 1399..1439。
   - 参考与拟合（`Saved/scratch/owner0101/`：`cmp_band_ref_vs_new3.png` 上下对照、`band_fit.py`、`flatness.py`、`blocks_scan.py`、`flashes` 等脚本）。
4. **验证（真 Shipping 复测，`Saved/Screenshots/LXJ777_packaged_login.png` 2,396,245 B）**：
   - 顶条周期 90 px（均值差 2.886 vs 参考 2.892）✓；底条厂牌列 422..523 / 792..1034（参考窗口 424..525/794..1036，2 px 为参考窗口边框）✓。
   - 前景带：顶行 786–787（参考 pie 784.5..786.5），门洞 row795 断口 567..843（参考客户区 569..846），凸起块 472..499 / 940..967 / 1408..1436（参考 934..981 / 1394..1434）✓；遮挡木车 ✓。

## 2. 改动清单

- `Tools/prepare_login_bars.py`：+`bottom_logo`（`login_bar_bm_logo_1024.tif` → `T_LoginBarBottomLogo.png`，sha256 `4ae30953…`）；`LOGIN_BARS: PASS bars=3`。
- 新增 `Tools/build_login_bars_ui.py`：导入 `/Game/UI/CharMake/T_LoginBarBottomLogo`（1024×128、TEXTUREGROUP_UI、NO_MIPMAPS、TC_EDITOR_ICON、sRGB），并核对 Top/Bottom；`LOGIN_BARS_UI: PASS (3/3 textures, problems=0)`。
- 新增 `Tools/prepare_login_foreground.py`：58_event_wall01 条（Object4440）裁门洞导出 glTF。
- `Tools/build_creation_scene.py`：`LOGIN_FOREGROUND_*` 常量、`import_login_foreground_mesh`、`build_login_foreground`，login 模式调用并计入 `LOGIN_SCENE_BUILD`（`foreground=1`）。
- `Tools/login_scene_check.py`：`LoginForegroundBand` 读回（挂相机/相机局部位置/缩放/mesh/MIC/cast_shadow）、actors=60。
- `Source/LingXuJie/LXJLoginWidget.cpp`：`LoginWidgetMakeTiledBarImage`（Tiling=Horizontal）、两条 anchors/offsets、底条 `T_LoginBarBottomLogo`；`LingXuJie.LoginPanelCheck` 断言同步（tiling/offsets/底条贴图）。
- `Source/LingXuJie/LXJCreationWidget.cpp`：`MakeFullTextureImage` 加 Tiling=Horizontal；两条 anchors/offsets、底条 `T_LoginBarBottomLogo`。
- `Source/LingXuJie/LXJSelectWidget.cpp`：`SelectMakeTiledBarImage` + 两条（参考 05 有登录条，此前缺）。
- `Assets/Map/log_allowlist.json`：+1 条引擎启动自检 `FDataflowToolNodeSnapshot::Date…`（count 2，引擎 DataflowNodes 插件自身，与本次改动无关）。
- 资产（不入库）：`Content/Moxiang/SM_LZ_LOGIN_FOREGROUND_STRIP.uasset`、`Content/UI/CharMake/T_LoginBarBottomLogo.uasset`、重建 `Content/Maps/L_Login.umap`、重烤 Shipping。
- 文档：本报告、D47、任务卡、覆盖矩阵（`M0.LOGIN.SCENE`、`M0.FRONT.PANELS`）、NEXT-SESSION、`current.json`。

## 3. 归属

- **原版事实**：固定源 `58_event_wall01` 条几何（Object4440：3335 cm、3 段 + 4 个 93 cm 石墩、z −9.5..10.9）、`58_event_wall01` 贴图浅色区均值 (185,174,151)、`login_bar_*_1024.tif` 与 2026 一致、参考 01 实测（顶条周期 90 px、厂牌列位置/宽度、前景带行/断口/块位置与颜色均值）。
- **测量/推断**：参考带遮挡木车（世界 y −4178..−3676）而自身底边贴地线对应 y≈−4460 → 相机挂载前景层；前景带用 58_event_wall01 条 + 拟合的相机局部变换（depth 2800、scale (0.596,0.680,1.0)、门洞裁切），由参考像素拟合（非原版运行时读数）。
- **新客户端自定义**：`LoginForegroundBand` 相机挂载层及相对变换；`SM_LZ_LOGIN_FOREGROUND_STRIP` 的门洞裁切；登录条 1:1 居中回绕的 Slate 实现与厂牌底条贴图选用；`LXJSelectWidget` 新增登录条。
- **未查明/盲区**：原版挂载逻辑在受保护 exe 内不可读（前景层机制为参考像素推断）；原版前景层是否恰为 58_event_wall01 网格本身（颜色/石墩位/比例均吻合，但参考里石墩 1/2 被 3D 石墩/墙挡住、断口两端是圆角而本实现为平切）；只验证 1440×900；`L_CharMake`/`L_CharSelect` 的条只经 PIE 面板断言（未拍照）；`audit_data.py` 的 ledger 输入 1 项不符（研究区 `Docs/replica-manifest.json` mtime 2026-12-29，早于本卡）；厂牌底条为原厂商标（原型期按参考，发行前必须换）。

## 4. 验证（命令 + 实测）

```bash
py Tools/prepare_login_bars.py
# LOGIN_BARS: PASS bars=3
bash Tools/uepy.sh Tools/build_login_bars_ui.py
# LOGIN_BARS_UI: PASS (3/3 textures, problems=0)
py Tools/prepare_login_foreground.py
# LOGIN_FOREGROUND_PREP: PASS verts=152 tris=80 gap y -1885..-1242 -> px 567..845
bash Tools/uepy.sh Tools/build_login_scene.py
# LOGIN_SCENE_BUILD: PASS (... camera=1 weather=1 foreground=1 saved=True problems=0)
bash Tools/uepy.sh Tools/login_scene_check.py
# LOGIN_SCENE: PASS failures=0 | ... actors=60
# INFO ... weather=LoginWeatherFlower(attached,loop) foreground=LoginForegroundBand(attached) pp=6/6 ground_emissive=MaterialExpressionMultiply
powershell -ExecutionPolicy Bypass -File Tools/live_compile.ps1
# Live coding succeeded
py Saved/scratch/lxj777_panel_checks.py
# LOGIN_PANEL: PASS failures=0 ；SELECT_PANEL: PASS failures=0
bash Tools/run_tests.sh
# completed=185 failed=0 / ALL TESTS PASSED
powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping   # exit 0
py Tools/check_package_freshness.py
# PACKAGE FRESH: ... (by 3.2 min) + INTEGRITY ok
powershell -ExecutionPolicy Bypass -File Saved/AgentScratch/lxj797_ship_autoshot.ps1 -Shot .../LXJ777_packaged_login.png
# SHOT ok bytes=2396245 ; exit=0
bash Tools/log_scan.sh      # RESULT: 0 problem(s) worth reading
py Tools/preflight.py       # PREFLIGHT: ready
bash Tools/audit_tooling.sh # RESULT: clean
py Tools/replica_coverage.py --check
# REPLICA_COVERAGE: PASS units=40 ... unverified_claims=0
```

## 5. 下一步候选

- 石台沿带细节：参考断口两端圆角 vs 我们平切、参考里石墩 1/2 是否真不存在（可用原客户端实拍核对，需 owner 批准运行原客户端 → `runtime_observation_owner_review`）。
- `L_CharMake`/`L_CharSelect` 真 Shipping 截图复核（登录条厂牌底条在新地图的实际画面）。
- 其余 next_candidates 沿用 `current.json`。
