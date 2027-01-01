# LXJ-778 · 登录底部前景层（石台沿带 + 花瓣地面）按参考静态中值重建 + 前景带 glTF 轴映射修正

> 原资产修改：`否`（只读消费参考 01/02/04（owner 2026-12-26 截的 2026 基准客户端画面，sha256 冻结）、固定源 `103.stm/hfl` 只读核对、2026 已装 `Map.pak` 只读探测（`PermissionError` → 标 `blocked`，不绕过）；新建派生资产 `/Game/Moxiang/T_LoginForegroundRef`（`Assets/UI/login_foreground/T_LoginForegroundRef.png`，sha256 `5969b1ab…`）、`/Game/Moxiang/M_LZ_LOGIN_FOREGROUND_REF`（既有 masked Unlit 母材质 `M_LZ_103_PROP_UNLIT_MASKED` 的 MIC）、`/Game/Moxiang/SM_LZ_LOGIN_FOREGROUND_REF`（相机局部四边 glTF `Saved/LoginForeground/gltf/login_foreground_quad.gltf`，sha256 `f6f63a9f…`）；重建 `L_Login.umap`；重烤 Shipping）
> 日期：2027-01-01　触发：owner：「上下登录条这个复刻对了。但是石台沿带好像还是不对，估计是在摆放相关的逻辑上，是不是忽略了UV或其它地方的处理逻辑，还有地面感觉还是没对，估计是材质/贴图/纹理上的方面。」
> 决策：`Docs/DECISIONS.md` D48（修订 D47 ②：前景层改为参考静态中值导出的完整条带层）

## 1. 结论

### 1.1 问题定位（先说结论）

1. **LXJ-777 的“石台沿带”只是 58_event_wall01 条的顶面裁条**：卷放后朝向相机的是条的顶面（raw UV `v 0.047..0.055`，只有贴图 2 行、纵向拉伸），所以渲染成一条均匀、无明暗层次的细带；它只盖到 rows 786..801，下面 rows 802..823 露出 103.hfl 地面（`M_LZ_103_GroundTile`：floor01 每 200cm 平铺 → 屏幕水平周期 ~100px 的粉灰马赛克），所以“地面也不对”。
2. **参考底部（rows 786..823）是一个整体前景层，不是 103 世界**（本轮新测量）：
   - 参考 01/02/04（1440×900 客户区）rows 786..823 与底条 rows 824..899 在三张里逐像素静态（差异均值 0.54 / 0.78），空中花瓣在动 → 条带/地面是静态层。
   - 该层**遮住整个世界**：rows 786..800 盖住木车腿、草、103_pillar01 低台（`Object2361/2225` 棕木）、`Object01` 等（按 tryD 相机射线求交 103.stm 逐列核对）；仅门洞 px 566..845 断开（地面从门底 row ~791 起）。
   - 沿台竖剖面（x 60..300 行均值）：787 (177,168,138) → 788..792 亮台面 (~201,195,170) → 793..798 递减 → 799..803 阴面 (~168,148,131) → 804+ 地面 (170,146,141)。有台面/台沿/地面三层明暗与渐变，不是单面细带。
   - 沿台顶边逐列实测：多数 786..788；凸起块 px 440..460（顶 782）、540..566（785..786）、940..948（782）、右侧大石板 1392..1439（769..774 起，带斜边）；底缘（与地面的交界）791..806 起伏。
3. **“地面”不是固定源地面**：把参考地面（rows 794..822, x 578..842 门洞内）按 tryD 相机反投影回 z=0 地面，对固定源 `tile_103_floor01` / `tile_58_00` 在 100..6400cm 世界尺度 × 8 二面体 × 64 相位做相关：最大粉色相关 0.36（1600cm 以上，属大尺度平滑偶然）→ 200cm/400cm 尺度 ≤0.13；参考地面水平自相关在 200cm 对应周期（~100..110px）无峰（我们地面材料在 816..822 行粉色自相关 lag 110 为 0.886），而粉色占比/均值与 floor01 接近（0.32/0.215，均值 (216,158,155)）——参考地面是“平滑灰紫 + 大朵清晰花瓣”的**前景画层**（花瓣宽 8..40px，纵横比 ~2:1，不是 200cm 平铺纹理在掠射角能产生的形状）。
   - 2026 已装 `Map.pak` 仍 `PermissionError`（bulk 只读探测 2026-12-30/31 的 4498 条清单已在 `Saved/AgentScratch/lxj743_fulled_2026_map.json`；与 103 相关的 `103.*`、`tile_103_*`、`58_event_wall01` 与固定源同哈希，2026 仅多 117 条 `xmas*`）；可读的 2026 `Image/2D`（151 个）独有 24 项（花瓣/叶/萤火/雪 soft atlas、Weather_buff、称号/活动图）无此前景层；固定源 `Image/2D`(126) 也无（联系表逐一核过）；`103.stm` 全 361 物体/`103.hfl` 全 0 高程、tile 表可见区全 slot1 均无对应几何。→ 原版前景层资产不可得（2026 `Map.pak` blocked）。
4. **处理方式（owner“按原作复刻、不要问”指令下的取舍，见 D48）**：按参考 01/02/04 的**静态中值**重建整条前景层（石台沿带 + 台阶/右角石板 + 门洞断口 + 花瓣地面），作为**新客户端自定义**前景层（相机挂载、masked Unlit），替换 LXJ-777 的 58 条卷放带。与 gotcha #172“不要凭参考图硬造几何”的冲突已记入 D48：本轮不改原资产、不冒充固定源几何，属性明确写“参考像素复刻 / 原型期按参考 / 发行前必须替换”。

### 1.2 实现

1. `Tools/prepare_login_foreground.py`（重写，纯 Python 无 PIL/numpy）：
   - 读参考 01（1441×921，客户区 cols 5..1438 rows 27..920）、02（1439×921，cols 3..1436 rows 28..920）、04（1434×917，cols 2..1433 rows 23..916）（sha256 冻结），双线性缩到 1440×900，逐像素取三张中值 → `Saved/…` 不落盘，直接合成条带。
   - 亮石分类器（lum>128、G−B≥12、R−B≥22、R−G<30、G>100）+ 1 行闭运算，从 row 756 向下逐列找“延伸到 ≥790 的最上石带段”作沿台顶边；门洞列 566..845 固定 786；窄缺口用 9 列邻域中值回填；≤790 夹紧；5 列中值平滑。
   - 输出 `Assets/UI/login_foreground/T_LoginForegroundRef.png`：1440×140 RGBA（rows 760..899），RGB=中值像素，A=从顶边−1 行起到 row 823 为 255、以上 0；rows 824..899（底条后面）填地面平均色 (168,150,138)，不复制花瓣行（避免竖条）。
   - 输出 `Saved/LoginForeground/gltf/login_foreground_quad.gltf`：相机局部四边，深度 800cm、覆盖 rows 760..900 × px 0..1440：`Y=±(720/f)·X`、`Z=−(row−450)/f·X`（f=1778.8，HFOV 44.09），UV u=px/1440、v=(row−760)/140。
2. `Tools/build_creation_scene.py`：常量改为 `SM_LZ_LOGIN_FOREGROUND_REF` / `M_LZ_LOGIN_FOREGROUND_REF` / `T_LoginForegroundRef`（1440×140，sha256 `5969b1ab…`）/ 相对 (0,0,0) 恒等旋转 scale 1；新增 `ensure_login_foreground_texture`（官方 `AssetImportTask`+`TextureFactory`，TEXTUREGROUP_UI / TMGS_NO_MIPMAPS / TC_EDITOR_ICON / sRGB；`Saved/LoginForeground/imported_texture_sha256.txt` 戳记：PNG 变了才重导）、`ensure_login_foreground_mic`（`bm.make_texture_instance` ← masked Unlit 母材质 `M_LZ_103_PROP_UNLIT_MASKED`，BaseTex=新贴图）；`build_login_foreground` 改为把新四边挂 `LoginSceneCamera`（相对 (0,0,0)、恒等旋转、scale 1、`cast_shadow=False`）。深度 800cm 落在天气花瓣层（挂在相机 (500,0,−120)，体积深度 235..688cm）之后 → 动态花瓣仍画在前景之前。
3. `Tools/login_scene_check.py`：前景读回更新（mesh/MIC/相机挂载/相机局部 (0,0,0) 与 scale 1/无阴影），新增 MIC 母材质 `M_LZ_103_PROP_UNLIT_MASKED`、贴图 `T_LoginForegroundRef` 尺寸 1440×140、MIC BaseTex=贴图 的断言；actors 仍 60。
4. **glTF 轴映射修正（首版镜像）**：首版按 `glTF=(UE_x, UE_z, −UE_y)/100` 写，渲染出来整条左右镜像（粉色相关 0.277；参考右角大石板 1392..1439 出现在屏幕左边 x=20）。UE glTF 导入把 glTF `(x,y,z)` 映到 UE `(x,z,y)`（见 `Assets/Map/scene103/103_arch_colors.json` axes），逆变换为 `glTF=(UE_x, UE_z, UE_Y)/100`；改后粉色相关 0.98，大石板回到右边。三角形绕序同时改为与法线一致（`[0,2,1, 1,2,3]`，CCW 朝相机）。记入 `Docs/UE5-Gotchas.md` #173。

## 2. 实测

| 指标 | LXJ-777（旧 58 条带） | LXJ-778（参考条带） |
| --- | --- | --- |
| 真 Shipping rows 786..823 对参考**中值** meanabs | 25.40 | **3.12** |
| 真 Shipping rows 786..823 对参考 01 meanabs | 26.80 | **5.16** |
| 真 Shipping rows 786..823 粉色图相关（vs 参考 01） | 0.057 | **0.928** |
| 整幅灰度相关（vs 参考 01） | 0.8178 | **0.8251** |
| 整幅平均 abs RGB 差（vs 参考 01） | 24.2 | **23.2** |
| 顶条 rows 0..75 / 底条 rows 824..899 对参考 01（未改） | 4.83 / 6.87 | 4.83 / 6.87 |

- PIE（`Saved/Screenshots/LXJ778_pie_login_1440.png`，2,514,216 B，无 UMG）：rows 786..823 对贴图 PNG 2.50、对参考中值 3.37、对参考 01 5.39；粉色相关 vs PNG 0.98；rows 824..899 为填色（无 UMG 时可见，真 Shipping 被底条盖住）。
- PIE 与 Shipping 的差值（3.4 / 5.4 vs 3.1 / 5.2）来自真 Shipping 里 UI 底条/顶条与前景、以及 PIE/Shipping 各自 TAA 边缘采样。

## 3. 改动清单

- `Tools/prepare_login_foreground.py`（重写）。
- `Tools/build_creation_scene.py`（常量、贴图/MIC 保障函数、四边导入与挂载）。
- `Tools/login_scene_check.py`（前景读回 + MIC/贴图断言）。
- 资产（不入库）：`Content/Moxiang/T_LoginForegroundRef.uasset`、`Content/Moxiang/M_LZ_LOGIN_FOREGROUND_REF.uasset`、`Content/Moxiang/SM_LZ_LOGIN_FOREGROUND_REF.uasset`、`Content/Maps/L_Login.umap`、重烤 Shipping；旧 `SM_LZ_LOGIN_FOREGROUND_STRIP` 不再被引用。
- 文档：本报告、`Docs/DECISIONS.md` D48、`Docs/tasks/LXJ-778.md`、`Docs/UE5-Gotchas.md` #173、覆盖矩阵 `M0.LOGIN.SCENE`、retro、NEXT-SESSION、`current.json`。

## 4. 归属

- **原版事实**：参考 01/02/04 的 rows 786..823/824..899 静态、遮盖关系、沿台顶边/明暗剖面；固定源 `103.hfl`/`103.stm`/tile 贴图无对应前景几何或地面纹理（实测）；2026 `Map.pak` 只读 blocked。
- **测量/推断**：参考底部前景层不是 103 世界几何也不是 103.hfl 地面（射线求交 + tile 拟合 + 自相关）；原版前景层的来源不可读（2026 `Map.pak` blocked）。
- **新客户端自定义**：参考静态中值导出的前景条带贴图（原型期按参考，发行前必须替换）；相机局部四边 + 深度 800cm + masked Unlit 挂载；`T_LoginForegroundRef` / `M_LZ_LOGIN_FOREGROUND_REF` / `SM_LZ_LOGIN_FOREGROUND_REF`。
- **未查明/盲区**：原版前景层资产本体（2026 `Map.pak` blocked）；参考条带是否就是原版 2026 的前景层渲染（本层为参考像素复刻，不是从客户端资产导入）；只按 1440×900 / HFOV 44.09 对齐，其它宽高比未验证；`audit_data.py` ledger 1 项不符（研究区 `Docs/replica-manifest.json` 2026-12-29，早于本卡，无关）。

## 5. 验证（命令 + 实测）

```bash
py Tools/prepare_login_foreground.py
# LOGIN_FOREGROUND_PREP: PASS strip=1440x140 rows 760..899 quad depth=800cm corners=[[8.0, -1.395, -3.24], [8.0, -2.025, 3.24]]
# png sha256=5969b1ab948694e6bc77cc9cfa49bdee1461d417196b6091a977833c44b8a079
# gltf sha256=f6f63a9fb6364cd02d6d63486eb46eda0873892d3568562aad2d4fcd784201e4
bash Tools/uepy.sh Tools/build_login_scene.py
# LOGIN_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True camera=1 weather=1 foreground=1 saved=True problems=0)
bash Tools/uepy.sh Tools/login_scene_check.py
# LOGIN_SCENE: PASS failures=0 | level=L_Login mode=LXJLoginGameMode arch=20/20 props=36/36 lights=0 camera=LoginSceneCamera(PLAYER0) actors=60
# INFO anim=11/11 static=25/25 prop_ok=36 mesh_ok=1/1 skel_mesh_ok=7/7 weather=LoginWeatherFlower(attached,loop) foreground=LoginForegroundBand(attached) pp=6/6 ground_emissive=MaterialExpressionMultiply
py Saved/scratch/lxj777_panel_checks.py
# LOGIN_PANEL: PASS failures=0 ; SELECT_PANEL: PASS failures=0
bash Tools/run_tests.sh
# completed=185 failed=0 / ALL TESTS PASSED
powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping   # exit 0
py Tools/check_package_freshness.py
# PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 6.8 min) + INTEGRITY ok
powershell -ExecutionPolicy Bypass -File Saved/AgentScratch/lxj797_ship_autoshot.ps1 -Shot .../LXJ778_packaged_login.png
# SHOT ok bytes=2380084 ; exit=0
bash Tools/log_scan.sh        # RESULT: 0 problem(s) worth reading
py Tools/preflight.py         # PREFLIGHT: ready
bash Tools/audit_tooling.sh   # RESULT: clean
py Tools/replica_coverage.py --check
# REPLICA_COVERAGE: PASS units=40
```

## 6. 下一步候选

- 其它宽高比（16:9 等）下前景条带的 NDC 对齐（需按宽高比生成或改用非 NDC 绑定），未验证。
- 其它登录流程画面（选角/创建）的同类底部元素/背景与参考 05/07/08 复核。
- `runtime_observation_owner_review`（需 owner 运行原客户端核对前景层细节）。
