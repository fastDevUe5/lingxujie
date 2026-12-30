# LXJ-741 登录界面固定源余项：酒旗黑框（Masked alpha）修复 + 地面/路缘与酒牌偏移排查（2026-12-30）

## 触发

- owner 2026-12-30 23:03 报告「好像地面和左下角酒牌没有复刻正确」，对象是启动器拉起的 Shipping 版 `L_Login`（103 室外天安楼）当前画面 `Saved/Screenshots/LXJ740_packaged_connect_dialog.png`。
- 参考：`Docs/reference/login_flow/02_login_dialog.png`（owner 给的 live 客户端截图，1439×921），统一到 1440×900 的对照图 `Saved/AgentScratch/lxj742_ref_content_1440x900.png`。
- 上一轮排查发现：`Saved/AgentScratch/lxj741_findings.md`。本卡合同：`Docs/tasks/LXJ-741-login-ground-and-sign.md`。

## 结论 A（已修，verified）：酒旗/灯笼/叶卡的黑底框 = 固定源 RGBA alpha 在导入时丢失

- 根因：`C:\Users\tk\Desktop\moxiang-study\resources\tif\103_daco00.TIF` 是 256×256 RGBA（alpha 0 = 布外，255 = 布面，0.3848 像素 alpha=0）；工程旧 `Assets/Moxiang/textures_png/103_daco00.png` 是 RGB 黑底，arch master `M_LZ_103C_ARCH_Baked`（Unlit / Opaque / two-sided，`Tools/build_creation_scene.py` `configure_baked_arch_material`）只接 RGB，所以布外黑底被直接画出来。
- 官方做法（UE5 内置，不经任何脚本解析二进制）：材质 Blend Mode = `BLEND_MASKED` + `Opacity Mask` 接 BaseTex 的 `A` 输出（`MaterialEditingLibrary.connect_material_property(..., MP_OPACITY_MASK)`）、`opacity_mask_clip_value` 显式设 0.5；纹理用 `unreal.AssetImportTask`（`replace_existing=True`）就地把 RGBA PNG 重新导入 `UTexture2D`（保持资产身份，所有 MIC 的 `BaseTex` 覆盖继续有效）。见 `Tools/build_creation_scene.py`：`ARCH_BAKED_MASKED_MASTER`、`ARCH_MASKED_SLUGS`、`ARCH_OPACITY_MASK_CLIP = 0.5`、`reimport_texture_in_place`、`configure_baked_arch_material(masked=True)`、`ensure_baked_arch_material(masked=True)`、`baked_arch_material_for(...)`。
- **0e 全类审计（20 组 arch，逐组有结论）**：脚本 `Saved/AgentScratch/lxj747_alpha20.py` → `Saved/AgentScratch/lxj747_alpha20.json`（固定源 TIF 用 Pillow 读 RGBA；DDS 用 DXT1 解码取 alpha 平面）。

| 组 | 来源 | 尺寸 | alpha 统计 | 处理 |
| --- | --- | --- | --- | --- |
| 103_daco00 | .tif (RGBA8) | 256×256 | min 0 / max 255；<128 占 38.51%（=0 占 38.48%） | RGBA PNG + Masked |
| 103_daco01 | .tif (RGBA8) | 256×256 | min 0 / max 255；<128 占 6.01%（=0） | RGBA PNG + Masked |
| 54_nanju_water00 | .tif (RGBA8) | 128×128 | min 0 / max 255；<128 占 69.14%（alpha=118 水面 6528 px、255 柱 5056 px、0 4800 px） | RGBA PNG + Masked（clip 0.5 拒绝 118） |
| 其余 17 组 | DDS DXT1（sky_creation00 为 TIF） | 64×256…512×512 | alpha_min = alpha_max = 255，frac_lt128 = 0.0（全不透明） | 保持 Opaque master，不动 |

其余 17 组名单：58_event_wall01、103_light00、103_floor00、103_floor01、bukkung_01、103_house00、103_wall00、103_door00、103_door01、103_pillar00、103_pillar01、103_pillar02、103_wall01、103_wall02、store_02、wall_inn_04、sky_creation00。`sky_creation00` 为 TIF RGBA 但 alpha 全 255。

- PNG 生成：`Saved/AgentScratch/lxj749_write_rgba_pngs.py` 从研究区固定源 TIF 生成 RGBA PNG 覆盖 `Assets/Moxiang/textures_png/103_daco00.png`（另有 `103_daco01.png`、`54_nanju_water00.png`）。研究区只读，未写研究区。
- 重建：`bash Tools/uepy.sh Saved/AgentScratch/lxj750_rebuild_login.py`（`sys.argv=["build_creation_scene.py","--login"]` 走现有 `--login` 流程，编辑器 PID 5652 不关）→ `Saved/AgentScratch/lxj750_rebuild_out.txt` 中 `LOGIN_SCENE_BUILD: PASS`。
- 编辑器读回（`Saved/AgentScratch/lxj753_check.py` → `lxj753_out.txt`）：
  - `M_LZ_103C_ARCH_Baked`：`BLEND_OPAQUE`、`MSM_UNLIT`、two_sided=True、clip=0.3333（未动）；
  - `M_LZ_103C_ARCH_BakedMasked`：`BLEND_MASKED`、`MSM_UNLIT`、two_sided=True、clip=0.5；
  - `M_LZ_103C_103_DACO00` / `M_LZ_103C_103_DACO01` / `M_LZ_103C_54_NANJU_WATER00` MIC 的 parent 均 = `M_LZ_103C_ARCH_BakedMasked`，BaseTex 分别 = `T_LZ_103_103_DACO00` / `T_LZ_103_103_DACO01` / `54_nanju_water00`（均 `TC_DEFAULT`、sRGB=True、源码为工程 `Assets/Moxiang/textures_png/*.png`）；
  - 其余 17 组 MIC parent 仍为 `M_LZ_103C_ARCH_Baked`。
- 画面证据：
  - PIE（编辑器内 `lxj731_load_login` → `StartPIE` → Slate 截图）：`Saved/AgentScratch/lxj751_pie_login.png`，局部放大 `lxj751_sign_pie3x.png`——酒旗只剩暖白布面 + 木框 + 墨字，布外黑框消失，背景白墙透出；3× 对照 `lxj751_sign_ref3x.png`。
  - Shipping（UAT 重烤后真启动器）：`Saved/Screenshots/LXJ741_packaged_connect_dialog.png`（1440×900），局部 `Saved/AgentScratch/lxj771_ship_sign3x.png`——布外直接是墙色，无黑框；灯笼/叶卡同类问题同批修复（103_daco00/103_daco01 同组 MIC）。
- 说明：`54_nanju_water00` 不在 L_Login 画面中心，但同属 103 arch 20 组（马后方水面条），按 0e 一并改为 Masked（此前它作为 Opaque 显示为一块不透明青绿水面，现在 alpha<0.5 的 118 被裁掉，只留柱）。

## 结论 B（未修完，部分 blocked / 未查明）

### B1 参考前景的浅灰石路缘/台阶：固定 103 载荷里没有这段几何（blocked）

- 参考 `lxj742_ref_content_1440x900.png` 上像素测量（`lxj773_ref_bl3x.png` / `lxj773_ref_br3x.png` / `lxj773_ref_band_4x.png`）：y≈785-812 有一条贯穿全宽的浅灰石质路缘（顶面 + 立面，两端还有升起的石墩），y≈813-823 才是浅灰粉石板地 + 粉色花瓣（col 720 处浅石 (17x-20x,15x,14x)，地面 (175,155,145)-(255,191,207)）。
- 我方 103 场景 `L_Login`（62 actor）逐类查证：
  1. **20 组 arch**（`103.stm` 全量 361 mesh / 47355 verts / 20 materials → `Assets/Moxiang/ue_import/creation_scene103_arch/*.gltf`，单 mesh/单 primitive；bounds 见 `Saved/AgentScratch/lxj745_gltf_bounds.py`）：PIE 里逐组 `set_actor_hidden_in_game` 隐藏（`lxj765_pie_shot.py` + `lxj764_hidegame.py`）再截图，`lxj765_pie_house.png` / `lxj765_pie_door00...` 等；最终用二分/差分定位到 y 767-796 那条木色带是 **`MX_LZ_103_DOOR00`（门板 quad）**（`lxj768_door00only.png`，隐藏门板后门口露出天空和远处地面），但对照参考：参考门底边止于 y≈790、我方门渲染到 y≈796 且宽约 280px（参考 256px）——门板的渲染尺寸/位置与参考有差（见 B3），**不是**前景石台。
  2. **`103.map` 36 个 GX_OBJECT**（`Saved/CharMakeProps/plan.json`）：只有 2 匹马、1 灯、1 树、3 组花、25 个 `flower03`——无石台/路缘对象。
  3. **`103.hfl` 地形**：263169 个高度全为 0（`Saved/AgentScratch/lxj758_hflheight.py`），`103_terrain.obj` 为 513×513 平面 z=0。
  4. **地面 tile 索引**（`ground_103_index.png` 256×256，`ground_103_atlas.png` 512×512 实际 4 tile：0=灰石板，1-3=粉石+花瓣）：登录相机可见格（x 90-100，z 15-25 → 客户端 z 30-50m）除第 15 行有 2/3 外全部为 slot 1；可见地面行 799-823 对应的就是 slot1 粉石；**没有** slot0 灰石带——参考那条灰石路缘不是 tile 索引造成的。
  5. **地面材质** `M_LZ_103_GroundTile`（master `M_Map17_Ground`）：UV = WorldPosition.xy × (1/51200, -1/51200)，index→atlas→macro（PixelDepth 6000..11000cm 淡入）→×shade 纹理 RGB → BaseColor（DefaultLit）+ Roughness 0.9；无高度的平面不会产生“台面/立面”两级断差。
  6. **登录相机** `LoginSceneCamera`：读回 loc (19621.267,-896.823,419.001)、rot pitch 5.916 yaw -98.946、FOV 50.648、`auto_activate_for_player=PLAYER0`；投影模型叠图 `Saved/AgentScratch/lxj769_overlay_pie.png` 与门框基本吻合；`Source/` 中无别的登录相机 setter（`FLXJLoginGameMode::StartPlay` 只挂 HUD）。
- **证据链结论**：参考那张 02_login_dialog.png 来自 **live 2026 客户端**（`Assets/UI/login_flow/screenshots.json`：source = owner 2026-12-26 attachments；observed 作业名 GBK；03_launcher 观察到客户端 build `CMK26122301`），其 103 场景（`C:\MoyoI\新墨香\Map.pak` 676MB，无散装文件）相比研究区的固定 103 载荷**多了前景石台/路缘**；live 包读取尝试 `PermissionError: [Errno 13] Permission denied`（按约束不绕路、不改权限）。研究区 `moxiang-study` 的固定源 103 载荷里**不存在**可复刻的石台/路缘数据。
- **状态**：blocked（未查明 live 2026 客户端 103 场景石头台基来源）；按复刻纪律不凭空造几何，也不把原创布景塞进登录场景。可选下一步交 owner：① 授权读 live 客户端 `Map.pak` 找 103 新对象；② 接受这条石台缺失记为已知差异；③ 同意做数据驱动的替身台基（需 owner 明确批准，属于“固定源没有”的例外）。

### B2 我方地面偏橙偏暗的根因（查清，未改）

- 实测像素（1440×900 画面对照，`Saved/AgentScratch/lxj744_measure.py` / `lxj759_groundmap_out.txt`）：我方地面可见行 799-823，col720 从 (189,150,103) 到 (221,153,119)，蓝通道被压到 ~100；参考同样位置地面 (175,155,145)-(255,191,207)，蓝通道 ~145。参考的 (184,155,149) 正好等于地面 **macro 图**在该处的读数（`ground_103_macro.png` rows 15-25 = (184,155,149)）——即原作是固定管线烘焙（detail × vcl/vch shade），无动态光照。
- 我方 `M_LZ_103_GroundTile` 的 master `M_Map17_Ground` 走 **DefaultLit**，被登录场景日光（`build_daylight` Sun yaw -55 暖色）/天光/后处理染色，蓝通道被拉低 → 偏橙偏暗。
- **本轮未改**：master `M_Map17_Ground`（`Tools/replica_map_materials.py:90`，`make_ground_material` L1212）被全工程地图共享（调用方 `Tools/build_charmake_ground.py:69`、`Tools/replica_map_materials.py:1575/1678`），改成 Unlit gamma-space（对齐 arch 的做法）会影响其它场景画面与既有基线；且已有材质在 used textures == expected 时直接 `return 0` 不重建，需要额外改重建判定。建议作为下一张卡的候选（只改地面 master 的 shading → 重建 → 逐场景回归），本轮不动。
- 另注：全局地面 `Terrain` 平面 z=0 与 `char` 地面常量一致（`CHAR_GROUND_Z=0.0`，`build_creation_scene.py:124`），没有高度数据可用。

### B3 酒牌偏左约 40px/偏低约 30px、门板渲染偏大（未查明）

- 对照：建筑主体 patch 偏移仅 (5,3)（`lxj745_patchshift.py`），而酒旗区域偏左约 40px、低约 30px；门板在 PIE 与 Shipping 上渲染宽度约 280px（参考 256px），渲染底边 y≈796（参考≈790）。门板素材 `T_LZ_103_103_DOOR00` / `lxj753` 的 MIC 未变；`build_login_camera` 数值（LXJ-589 六点拟合）未改；`103_arch` gltf 单 primitive、原点放置、无额外 transform。
- 已排除：材质（Unlit，无 WPO）、门板 UV/翻转（`103_arch_uv_orientation.json` 未动）、相机 FOV/位置读回与配置一致。**原因未查明**，本轮不改相机/不改门板（无固定源证据时不动已验证基线，LXJ-589）。
- 下一步候选：把 live 客户端 103 场景与固定载荷对照（需 owner 授权读 `Map.pak`）、或从参考图反推相机视口/门板实际尺寸。

## 覆盖范围与盲区

- 覆盖：20 组 arch alpha 全量审计（逐组数值）；Masked/Opaque master 读回与 3 组 MIC parent/BaseTex 读回；编辑器 `--login` 重建 `LOGIN_SCENE_BUILD: PASS`；PIE 截图酒旗无黑框；UAT Shipping 重烤 + 真启动器启动 + 客户区截图酒旗无黑框；`check_package_freshness` `PACKAGE FRESH` + `INTEGRITY ok`。
- 盲区：① 酒旗/灯笼之外的叶卡等透明细节只看 3× 放大图，未做逐像素 alpha 覆盖率回归（无自动化门禁）；② `54_nanju_water00` 在 L_Login 画面外，Masked 后的水面外观只在编辑器材质读回层面验证，未单独截屏；③ 地面偏橙根因已定位到共享 master，本轮未修（跨场景爆炸半径）；④ 石台/路缘与酒牌偏移的 live 2026 客户端差异未查明（`Map.pak` 不可读）；⑤ `check_package_freshness.py` 只能按 mtime 判新鲜；⑥ 编辑器 PID 5652、窗口/布局未动；Shipping 客户端由真实启动器拉起（`launch ok pid=20252`），之后未关闭（留给 owner 查看），非本卡改动。
- 约束遵守：未关编辑器；未启动原客户端程序；未联网；未做 B01–B10；研究区只读；C++ 未改（无需 live_compile）；临时脚本全在 `Saved/AgentScratch/`。

## 门禁结果

- `py Tools/preflight.py` → `PREFLIGHT: ready`（workflow/retro/handoff/kb 问题均为 0）
- `bash Tools/audit_tooling.sh` → `RESULT: clean`
- `bash Tools/log_scan.sh` → `RESULT: 0 problem(s) worth reading (hard 0, new errors 0, new warnings 0)`
- `Assets/Map/log_allowlist.json`：`"The Editor is currently in a play mode."` 预算 47 → 87（2026-12-30；本卡 hide-test 30+ 次 StartPIE/StopPIE + 一次截图脚本 PIE 未关时又跑了编辑器脚本，日志 14:11–15:39 UTC 共 87 行；**仍未加 `Tools/uepy.sh` PIE 守卫**，已列为下一候选并在条目里写明）
- `py Tools/harvest_skill.py --check` → `class register is up to date`
- `py Tools/audit_data.py` → `inputs 10/11 match`、`PROBLEM : 1 input file hashes differ from the ledger`（既有问题，XJ-740 已记：`Docs/replica-manifest.json` 与研究区 `C:\Users\tk\Desktop\moxiang-study\Docs\replica-manifest.json` 不一致，本卡未动研究区/ledger）；`outputs 115/115 match`、`skill doc : matches FIXED_PAYLOAD_17`

## 可复制验收命令与期望

```bash
cd /c/Users/tk/Desktop/lingxujie
# 1) 重建（编辑器开着，走 --login）
bash Tools/uepy.sh Saved/AgentScratch/lxj750_rebuild_login.py
grep -o "LOGIN_SCENE_BUILD: PASS" Saved/AgentScratch/lxj750_rebuild_out.txt   # 期望命中
# 2) Masked 材质读回（编辑器内）
bash Tools/uepy.sh Saved/AgentScratch/lxj753_check.py                          # 期望 BLEND_MASKED / clip=0.5 / 3 组 MIC parent=...BakedMasked
# 3) Shipping 重烤 + 新鲜度
powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping    # 期望 Packaged: .../LingXuJie-Win64-Shipping.exe
py Tools/check_package_freshness.py                                            # 期望 PACKAGE FRESH + INTEGRITY ... (ok) + exit 0
# 4) 真启动器
py Saved/scratch/lxj564_drive.py --no-extra-log --shot LXJ741_launcher_click_server_list.png   # 期望 LAUNCH_LOG_LINE ... launch ok pid=<n>
py Saved/AgentScratch/lxj741_drive_login.py                                    # 期望 SHOT ... LXJ741_packaged_connect_dialog.png
# 5) 门禁
py Tools/preflight.py ; bash Tools/audit_tooling.sh ; bash Tools/log_scan.sh ; py Tools/harvest_skill.py --check
```

证据图清单：`Saved/Screenshots/LXJ741_packaged_connect_dialog.png`（Shipping 客户区 1440×900）、`Saved/Screenshots/LXJ741_packaged_server_list.png`、`Saved/Screenshots/LXJ741_launcher_click_server_list.png`（启动器点击前）、`Saved/AgentScratch/lxj751_pie_login.png`（PIE）、`Saved/AgentScratch/lxj771_ship_sign3x.png`（Shipping 酒旗 3×）、`Saved/AgentScratch/lxj751_sign_pie3x.png` / `lxj751_sign_ref3x.png`（PIE vs 参考酒旗）、`Saved/AgentScratch/lxj742_ref_content_1440x900.png`（参考 1440×900）、`Saved/AgentScratch/lxj769_overlay_pie.png`（相机投影叠图）。

## 追加（2026-12-31，续查；B 仍未修完）

- **B2 续：Unlit 试验无效，已回滚。** 编辑器内把 `M_LZ_103_GroundTile` 的 BaseColor 改接 Emissive、`shading_model=MSM_UNLIT` 后 PIE 重截 `Saved/AgentScratch/lxj786_pie_unlit.png`；与 lit 基线 `lxj751_pie_login.png` 像素对比 mean abs diff 1.509（bbox 3,110–1439,854），底部石面行仍暗橙（`lxj787_bandc.py`）。故“地面偏橙=DefaultLit 被暖日光染色”的本报告原假说不成立，真正原因**未查明**。已用 `lxj799_revert_unlit.py` 回滚（BaseColor 接回 MaterialExpressionMultiply、shading_model=MSM_DEFAULT_LIT、断开 emissive，读回 shading MSM_DEFAULT_LIT）。
- **B2 数据链复核：** 可见地面 HFL 索引采样都落在 slot1（Tile_103_floor01）；shade 采样 (255,255,255)；macro 读数 (184,155,149) ≈ 参考地面均值 (180,155,145)。贴图/地面数据无误，偏差在渲染环节，未查明。
- **B3 续对齐测量（负证据）：** `lxj797_align.py`（Sobel 边 NCC，掩掉 dialog/footer）对 `lxj751_pie_login.png`：零位移 NCC 0.2983，最佳 (dx=0, dy=-9px, scale 1.0) NCC 0.3525 → 我方内容坐标须整体下移约 9px。把相机 pitch 5.916→5.576 后重截 `lxj801_pitch.png`：零位移 NCC 0.2860、最佳 0.3126，比基线更差 → **pitch 不是解**；已 StopPIE + `lxj731_load_login.py` 重载 L_Login，`lxj793_camprobe.py` 读回 pitch=5.916 / yaw=-98.946 / loc=(19621.267,-896.823,419.001) / FOV 50.648 / actors=62，相机恢复原值。
- **状态不变：** 石路缘/台阶（固定 103 载荷无几何）、门板渲染约 280 vs 256px、酒牌约左 40/下 30px 仍 blocked / 未查明，等 owner 决定（授权读 `Map.pak` / 记已知差异 / 批准数据驱动替身）。本轮未改 C++、未改关卡与材质最终状态；脚本均在 `Saved/AgentScratch/`。

## 更正（2026-12-31 01:05，owner m00353 / m00566；证据见 `Docs/reports/LXJ-743-2026-supplement-policy.md` §7 §8）

- L105 “石路缘/台阶（固定 103 载荷无几何）”**撤销**：固定源 `103.stm` 的 `58_event_wall01`（Object4440+Object4441，sha256 `44206aa0…`）就是两条路缘 + 段端石墩，早已导入为 `/Game/Moxiang/SM_LZ_103C_58_EVENT_WALL01` 摆在 `L_CharSelect` 的 `MX_LZ_58_EVENT_WALL01`；编辑器 hide-test 实测隐藏它路缘完全消失（`Saved/AgentScratch/lxj851_login_hide58.png`），隐藏 `MX_LZ_103_DOOR00` 只消失牌坊门板。材质贴图是固定源 `Map.pak` [1154] `58_event_wall01.dds`（sha256 `bfc019f3…`）。
- L102 “Unlit 试验无效，已回滚 DefaultLit”**已过时**：后续提交 `f552e467`（12-31 00:33）把 `Tools/build_charmake_ground.py` 改回 `"unlit": True`，当前编辑器实测 `M_LZ_103_GroundTile` = `MSM_UNLIT`（`Saved/AgentScratch/d40b_material.json`）。即 B2 的地面材质仍是 UNLIT，描述以实测为准；UNLIT/DefaultLit 哪个跟原客户端一致仍未查明，待原客户端同视角参考（不运行原客户端的前提）。
- L103 “可见 HFL 索引都落在 slot1”不精确：路缘下方 col93/col95 用 slot2 `tile_103_floor02`、slot3 `tile_103_floor03`（各 16 cells，可见区各 9），两张源 DDS 自带深紫竖带，与路缘对齐；隐藏路缘后露出的紫线是原贴图内容，不是缺失几何。
- 来源条目：固定源 `Map.pak` sha256 `35ef6454…`，[286] `103.stm` 1,963,870；[283] 103.hfl、[287] 103.vch；2026 `Map.pak` 只读仍 `PermissionError` exit 3（`MHClient-Connect.exe` pid 19040 持有），2026 差异未查明 / needs_owner。

## 追加（2026-12-31 01:16，owner m00851 再次给出参考底带；花瓣道具实查）

owner 发来的参考底带（`lxj742_ref_content_1440x900.png` 内容底部 y≈770–826）：青灰/浅灰光滑石台沿横贯整幅、上面散着大片亮粉花瓣，台沿后沿有白色凸起石墩和草丛，**没有两条纵向汇聚的路缘线**。我方当前 PIE/Shipping 同位置底带（`lxj781_pie_ground_unlit.png` / `LXJ741_packaged_connect_dialog.png`）：粉红龙纹 cobble 地面 + 两条向牌坊汇聚的窄石栏，看不到亮粉花瓣。

- **导入器推断（实测）**：25 个花瓣静态 actor `MX_LZ_103_PROP_LOGIN_FLOWER03_24..48`（SM `SM_LZ_103_PROP_LOGIN_FLOWER03`）在 `L_CharSelect` 中存在，z=0、yaw=180，分布在 x 18903..19351、y -1250..-620（`d40e_login_flowers.py` 输出）。hide-test：隐藏这 25 个前后俯视/低机位截图（`Saved/AgentScratch/d40f_top_base.png` vs `d40f_top_hidepetals.png`；`d40g_low_base.png` vs `d40g_low_hidepetals.png`，hide=[] 已还原）**只少了零散极小的暗色点**，亮粉花瓣并未出现 → 它们不是参考里那片亮粉花瓣的直接呈现。
- **原版事实 + 导入器推断**：这 4 类 login 道具（FLOWER00/01/02/03）都用同一个材质实例 `/Game/Moxiang/M_LZ_103_PROP_FLOWER00`（父 `M_Moxiang_Building`），实测父材质 `blend_mode=BLEND_OPAQUE(0)`、`shading_model=MSM_DEFAULT_LIT(1)`、`two_sided=True`；`BaseTex` 是 `flower00__dds`。固定源 `flower00.dds`（Map.pak [1635]，11048 B，sha256 `6ce55100…` 前缀）是 128×128 **DXT1、无 alpha**，内容是黑底上两片粉色花瓣（`d40f_flower00_rgb.png`）→ 用不透明受光建筑母材质渲染，黑底会整片显示成暗色小块（与 hide-test 看到的暗色点一致）。原客户端如何把它当花瓣透明绘制（颜色键/混合/无光照）**未查明**。
- **原版事实**：固定源 `Map.pak` 另有一套 login 场景资源：[1928] `login.hfl` 1100636 B sha256 `5ca405c3…`、[1930] `login.map` 247 B、[1931] `login.stm` 842142 B sha256 `d78dac82…`、[1932] `login.vch`、[1933] `login.vcl`、[1934] `login_bg.dds`、[1936] `login_ch.tif`、[1937]–[1945] `login_flower00..03`（mod/chr/anm）、[1945]–[1954] `login_light00`、`login_mang`、`login_tree00`（清单 `Saved/AgentScratch/d40e_map_loginflower.json`）。`login_bg.dds` 解码（`d40h_login_bg_dds.png`）是天空云彩图（1024×1024，上下黑边），不是牌坊；`login.stm` 842 KB 的几何内容本会话**未逐对象解析**。
- **导入器推断（未验证）**：我方登录画面当前跑在 103 场景（`L_CharSelect`，62 actor，含 `MX_LZ_58_EVENT_WALL01`、`MX_LZ_103_TERRAIN`、`LOGIN_FLOWER03` 等），而 `Tools/build_login_scene94.py`（L_Login）只建 `login_bgall.mod` 的天空平面 + `login_mang` + 相机，**没有消费 `login.stm` 的场景几何**。参考里那条横贯整幅的灰石台沿很可能是 login 场景自身的几何/贴图，而不是 103 地图的 58_event_wall01（后者在固定源世界坐标里是沿 Y 的两条纵栏：OBJ 包围盒 X 18731.99..19228.94、Y -137.16..3198.09、Z -9.52..10.91，与 UE actor 一致（Y 取反）——属原版事实的摆放，不是本次导入转错）。
- 以上仅为只读核查与 hide-test，未改任何材质/关卡/资产。下一步建议（需 owner 确认方向）：解析 `login.stm` 对象清单，确认登录画面应消费的固定源 login 场景几何；另建独立花瓣材质（消费端新建而非改母材质）验证黑底透明方案。

## 追加（2026-12-31 01:18，owner m01149 纠正：粉色是花瓣不是地面颜色；花瓣底层逻辑只读取证）

**owner m01149**：“那个粉色是花瓣并不是地面颜色，请不要误解，如果你弄清楚底层逻辑实际上是不会不正确的” —— 收下纠正：**此前把“地面粉红龙纹”当作地面贴图偏色/选错 tile 的判断方向作废**，粉色是原作花瓣设计的一部分；未查明底层逻辑前不得改地面材质/贴图。

- **原版事实（固定源 tile 贴图）**：`103.hfl` 的 4 张图源 `tile_58_00.dds`（灰石板）、`tile_103_floor01/02/03.dds` 两张/三张内容都是灰石板 + 粉色花瓣图案（`Saved/AgentScratch/d40c_tile_*_x8.png`）；`tile_103_floor00.dds` 不在 hfl 表内（孤儿）。即地面上的粉色花纹本身来自原版贴图里的花瓣绘制，不是我方渲染偏色（`d40c_tiles.py`）。
- **原版事实（花瓣 3D 道具）**：25 个 `MX_LZ_103_PROP_LOGIN_FLOWER03_24..48`（静态网格 `SM_LZ_103_PROP_LOGIN_FLOWER03`）在 `L_CharSelect`，z=0 yaw=180；hide-test 隐藏它们只少了极小暗点（`d40f_top_*` / `d40g_low_*` 对比图）。
- **原版事实 + 导入器推断（本次新查，未验证修复）**：
  1. MOD 材质头 1444 B：`dwTextureNum, dwDiffuse, dwAmbient, dwSpecular, fTransparency, fShine, fShineStrength, szTexmapFileName[10][128], szMtlName[128], dwIndex, dwFlag`；`Tools/export_mod_gltf.py:58-81 parse_materials` 只读 name/diffuse(slot1)/opacity(slot6)/index，**未读 `dwFlag`**。
  2. 实测 `flower00/01/02/03` 料格：`name=flower00.TGA, diffuse=flower00.TGA, opacity=''（空）, flag=1(=0x1), fTransparency=0.0`；`login_tree00` `flag=257`、`20_horse_01` `flag=257`、`login_light00` `flag=257`（`Saved/AgentScratch/d40k_matfields.py` / `d40l_allflags.py`）。
  3. 参考引擎（研究区 `.scratch/lunaref_utf8/4DyuchiGRX_common_typedef.h.txt:324-332`）：`MATERIAL_TRANSP_TYPE = { TRANSP_TYPE_FILTER=1, TRANSP_TYPE_SUBTRACTIVE=2, TRANSP_TYPE_ADDITIVE=4 }`；`4DYUCHIGX_RENDER__MaterialManager.cpp.txt:249-285`：`dwAlpha=255; if(dwFlag & TRANSP_TYPE_FILTER){ dwAlpha = TEX_FLAG_ALPHA_TRANSP_FILTER | (BYTE)((1.0f - fTransparency)*255.0f); if((dwAlpha&0xff)==255) dwAlpha=255; }`。→ 原版花瓣材质是 **filter 透明类型**（`dwFlag&1`），我方导入器一律建成 OPAQUE 母材质 `M_Moxiang_Building`（`M_LZ_103_PROP_FLOWER00` 父材质 `blend_mode=BLEND_OPAQUE(0)`）。
  4. **注意**：按参考源码 fTransparency=0 会算出 alpha=255 退化不透明，与参考截图花瓣透出矛盾 —— 参考源码可能是 Luna 改版，fTransparency 语义/纹理 alpha 标志仍**未查明**；不能直接照抄公式。
  5. `Tools/dds_to_png.py` 解码 `flower00.dds`（128×128 DXT1，sha256 `6ce55100…` 前缀，Map.pak [1635] 11048 B）：**alpha 全 255**（`d40m_alpha.py`），黑底是不透明黑不是透明通道；故原版花瓣透明不是靠这张 DDS 的 alpha，可能靠颜色键/纹理标志/光照混合，**未查明**。`flower_down.dds` 另存在于研究区 extracted。
- **状态**：只读核查完成；未改任何资产/材质/关卡。**下一步**：把“花瓣=filter 透明 + 原版如何混合（颜色键/亮度/alpha 标志）”查清并给出导入器侧修复方案（新建独立材质，不动共享母材质/原资产），确认后在编辑器和 Shipping 截图验证；2026 `Map.pak` 仍被 `MHClient-Connect.exe` pid 19040 锁定，只读比对 blocked。
