# LXJ-746 登录场景「逆向提取依据 vs 新客户端自定义」审计（2026-12-31）

依据：owner 2026-12-31 m00580「请严格按逆向提取依据来复刻，不要依赖参考图」。
审计对象：`/Game/Maps/L_Login` 的构建器 `Tools/build_creation_scene.py`（`--login` 分支）、
回读脚本 `Tools/login_scene_check.py`，以及固定源 CN2025 的研究区结论（只读引用，不重新逆向）。

## 1. 固定源可查到的数据（原版事实 / 研究区已验证）

| 项 | 事实 | 出处 |
| --- | --- | --- |
| 103 外景几何 | `103.map` 20 组静态模型 + 103 个 `.stm` 网格；`103.vcl` 47,355 条顶点色；`103.map` 的 `GX_LIGHT` 记录数 = **0** | `Assets/Map/scene103/103_arch_colors.json`；`Tools/build_creation_scene.py:95-98` 注释；研究区 `Docs/capability-report.md` |
| 天空背景 | `sky_creation00` 是**单个世界空间竖直 quad**：glTF 包围盒 x 15549.3..22394.6 cm、z -199.5..4418.8 cm、y = -7846.9 cm（宽 6846 cm、高 4618 cm） | `Assets/Map/scene103/103_arch_colors.json` → `groups[slug=sky_creation00].bounds_gltf_m` `[[155.4927,-1.9954,-78.4695],[223.9461,44.1875,-78.4695]]` |
| 外景建筑包围盒 | `103_house00` x 16425.0..21538.6、y -6818.0..-3675.7、z -5.2..1699.8 cm；主门 `103_door00` x 18625.0..19317.8、y -4976.2、z 1.0..736.6；`103_daco00`（酒旗/灯笼卡）x 1829.5..20678.4、y -4993.4..-1486.2 | 同上 `bounds_gltf_m` × 100（x, z, y→UE x, y, z） |
| 36 个道具放置 | 花 33 个（x 18628..19352、y -1250.8..-388.5、z -11..2）；马 2 个（20117.7,-4413.2 / 20363.8,-4426.4）；`login_tree00`（18893.5,-6031.0,620）；`login_light00`（18970.3,-4332.3,750） | `Assets/Map/103.map` → `Tools/prepare_103_props.py` → `Saved/CharMakeProps/plan.json` |
| 103 相机 | **无**：`103.map` 不解析出相机对象，8 个 `.mod` 的对象类型只有 mesh/bone，无 camera/light；研究区 `Docs/capability-report.md`、`Reports/` 无 103 相机/光照条目；客户端 `camera.cfg`（研究区 exe 关键字）在 CN2025 与 2026 安装目录都不存在，2026 `Ini/*.opt`/`MHCN.ini`/`GameDesc.bin` 为加密或二进制，无相机字段 | 研究区 `exe/dll/strings`、`Docs/capability-report.md`；本区 `C:\MoyoI\新墨香` 清单（LXJ-742/LXJ-744） |
| 103 光照 | **无**：`GX_LIGHT = 0`，无灯光对象/光照贴图条目；道具 `.mod` 的 glTF 只有 NORMAL/POSITION/TEXCOORD_0（无 COLOR_0、无 emissive 字段，`extended_vertex` 4 字节/顶点未解码） | 同上；`Saved/CharMakeProps/gltf/*.gltf`、`Tools/export_mod_gltf.py:148`（只跳过扩展数据） |
| 花瓣 | `flower00.dds` DXT1 无 alpha；2025 renderer FILTER fTransparency=0 退化为不透明（LXJ-797 记录） | `Docs/reports/LXJ-797-login-petals-unlit-2026-12-31.md` |

## 2. 新客户端自定义清单（审计对象）

| # | 内容 | 位置 | 来源 | 判定 |
| --- | --- | --- | --- | --- |
| C1 | 登录相机 eye (19621.267,-896.823,419.001) / yaw -98.946 / pitch 5.916 / FOV 50.648 | `build_creation_scene.py:66-74`、`login_scene_check.py:40-46` | **参考截图 01 的 6 点投影拟合**（`Saved/scratch/lxj589_fit_login2.py`，residual ≤4px）；源码注释自认 "not from fixed client data: 103.map has no camera field" | ❌ 依赖参考图 → 待改：改为按提取几何推导的固定相机 |
| C2 | 登录相机后处理：`-0.65 EV / 7600 K / 饱和 1.15` | `build_creation_scene.py:1478-1490`、`login_scene_check.py:236-248` | 按参考截图色调拟合（注释：brings the render back to the owner screenshot's warm, saturated look） | ❌ 参考图拟合 → 待改：不使用这些 override，保留 UE CameraActor 默认后处理 |
| C3 | 登录太阳：`LOGIN_SUN_YAW = -55.0`（pitch -42、强度 7.5、色温 255/243/230） | `:75-77`、`:1547`、`:1231-1258` | 按参考截图「前方暖光」改 yaw（注释：owner login screenshots show a warm lit front） | ❌ 参考图拟合；固定源 103 无光源 → 待改：登录场景不生成自造日光（Sun/SkyLight/SkyAtmosphere/HeightFog），全部已提取几何走 Unlit |
| C4 | 太阳/天光/大气/雾参数（yaw 35 的 daylight 组） | `:1231-1258` | 新客户端自定义（为室内创造/选择镜头做的光照） | ⚠️ 保留给 L_CharMake/L_CharSelect；对登录场景文件中的出现一并移除 |
| C5 | `sky_creation00` 沿 X ×1.25（offset -4743） | `:780-787` | 为补登录相机 FOV 70 露出的灰边（LXJ-574）；改的是提取几何的 transform | ❌ 放大提取几何 → 待改：还原源 transform（x 15549.3..22394.61，y -7846.9，z -199.5..4418.8） |
| C6 | `103_daco00/103_daco01/54_nanju_water00` Masked Unlit + VCL 烘焙图（`M_LZ_103C_ARCH_Baked[Unlit]`） | `:103-115`、`:565-666` | VCL 顶点色是固定源烘焙；gamma 空间 unlit 图属导入器推断（LXJ-537/97 已验） | ✅ 依据提取数据（保留） |
| C7 | 地面 `M_LZ_103_GroundTile`（index/atlas/macro/shade，MSM_UNLIT） | `Tools/build_charmake_ground.py` | 103 地面 tile 数据 + 客户端地面 UV 局部坐标（LXJ-431..134 研究结论） | ✅ 依据提取数据（保留） |
| C8 | 花瓣 `M_LZ_103_PROP_UNLIT`（Unlit 不透明，BaseTex RGB→Emissive） | `:179-180`、`:869-905` | 依据 `flower00.dds` DXT1 无 alpha + 2025 FILTER fTransparency=0 退化规则；母材质新客户端新建、未改共享层 | ✅ 有提取依据（保留） |
| C9 | 其余 103 道具仍用 Lit 共享材质（`M_Moxiang_Building` / `_Masked`）并被 C3 的自造太阳照亮 | `:837-866`、`:1116-1120` | 无任何提取的光照数据；角色/道具受光照明暗完全由 C3 决定 | ❌ 依据不足 → 待改：与拱券/地面/花同一 Unlit 管线（贴图直出），遮罩项用 Masked Unlit |

## 3. 本次执行（apply）

1. **道具改 Unlit**：`M_LZ_103_PROP_UNLIT`（不透明，已存在）复用；新增 `M_LZ_103_PROP_UNLIT_MASKED`
   （Blend Masked、BaseTex.A→OpacityMask，clip 0.5 与拱券 MASKED 一致）。`prop_material_for` 对所有
   103 道具 MIC 重挂 parent（7 个 MIC）；静态/骨骼网格槽位沿用既有绑定（不改共享母材质）。
2. **天空还原源 transform**：删除 `build_arch` 中 `sky_creation00` 的 ×1.25 缩放/位移。
3. **登录相机改数据推导**（不再是截图拟合）：
   - yaw −90（沿 −Y 看向天空 quad；建筑 y -3676..-6818、道具 y -1251..-388 在前方）；
   - x = 18972（天空 quad 中心 x，与主门中心 x≈18971.4 一致）；
   - y = 712（最靠前提取放置点——花 y=-388.46——前方 1100 cm）；
   - z = 170（地面 z=0 之上 1.7 m 人眼高）；
   - 竖直 FOV 40（1.6 宽高比时在 `103_house00` 近平面 y=-3676 处：半宽 tan20°×1.6×4388=2555 cm ≥ 2557，
     上沿 170+1597=1767 ≥ 1700，下沿可见地面 y≤245）。
   这些常量仍属**新客户端自定义**，但只从提取包围盒/放置点/地面推导，不再使用截图测点；源码注释
   写清公式与理由。
4. **相机后处理**：删除 `-0.65 EV / 7600 K / 1.15 饱和` 三个 override；保留 UE `ACameraActor` 默认 PP。
5. **登录不生成自造日光**：`main` 里 `--login` 分支不调用 `build_daylight`（固定源 103 无光源记录）；
   角色创建/选择（L_CharMake/L_CharSelect）不动，仍调用 `build_daylight(35.0)`。
6. **回读脚本同步**：`Tools/login_scene_check.py` 的相机常量/PP 检查/Light 期望(0)/actor 计数(58)同步。

## 4. 覆盖范围与盲区

- 覆盖：L_Login 的 20 组拱券 + 36 个道具（7 个 MIC）+ 地形 + 相机 + 光照/后处理/天空 transform 的
  builder 参数与回读检查；103 外景与固定源数据的逐项对照。
- 盲区：
  - 原版登录界面是否真的用 103 外景的某个相机（即原客户端的相机数值/视场/曝光）**固定源查不到**，
    本卡输出的是「基于提取几何推导的新客户端相机」，不是原版相机数值；
  - 天空 quad 只有 6846×4618 cm，宽视场下左右两侧会看到 quad 之外的引擎背景（固定源无别的天空几何）；
  - 2026 安装版只读清单已核对过 Ini 为二进制/加密，未做解密（不绕过保护）；
  - 道具 Unlit 是消费端选择（固定源无合成/光照记录），与 2025 renderer 的真实着色路径是否一致 **未查明**；
- 不改 `M_Moxiang_Building`/`M_Moxiang_Building_Masked` 共享母材质，其他引用它们的资产不受影响。

## 5. 执行结果（2026-12-31，已回读）

| 检查 | 命令 | 结果 |
| --- | --- | --- |
| 重建 `L_Login` | `bash Tools/uepy.sh Tools/build_login_scene.py` | `LOGIN_SCENE_BUILD: PASS (arch=20/20 props=36/36 anim=11/11 static=25/25 terrain=True camera=1 saved=True problems=0)`；日志：`cleared 62 actor(s)`、`M_LZ_103_PROP_UNLIT_MASKED created`、6 个 MIC reparented（第 7 个 `103_FLOWER00` 已是 `M_LZ_103_PROP_UNLIT`）、`login camera LoginSceneCamera at (18972, 712, 170) yaw -90.0 pitch 0.0 fov 40 auto_activate=True`、`saved /Game/Maps/L_Login (saved=True)` |
| 回读 `L_Login` | `bash Tools/uepy.sh Tools/login_scene_check.py` | `LOGIN_SCENE: PASS failures=0 \| level=L_Login mode=LXJLoginGameMode arch=20/20 props=36/36 lights=0 camera=LoginSceneCamera(PLAYER0) actors=58` |
| 未改 `L_CharSelect` | `bash Tools/uepy.sh Tools/select_scene_check.py` | `SELECT_SCENE: PASS failures=0 \| ... lights=4 camera=SelectSceneCamera(PLAYER0) actors=62` |
| PIE 截图 | `Saved/AgentScratch/lxj746_pie_run.py` | `SHOT OK 2499557 bytes` → `Saved/Screenshots/LXJ746_pie_login_1440.png`（1440×900，sha256 `7345c0be…`）；随后 `LXJ745 RESTORE_L_CHARACTER True`、相机 `(8950,-6200,3900) yaw 0.00 pitch -2.00`、`game_world=None`（PIE 已停） |
| 门禁 | `bash Tools/log_scan.sh` / `py Tools/preflight.py` / `bash Tools/audit_tooling.sh` / `py Tools/audit_data.py` / `py Tools/harvest_skill.py --check` | `RESULT: 0` / `PREFLIGHT: ready` / `RESULT: clean` / `skill doc : matches FIXED_PAYLOAD_17` / `class register is up to date` |
| 打包新鲜度 | `py Tools/check_package_freshness.py` | `PACKAGE STALE: an input is 41.3 min newer than the cooked paks`（`Content/Maps/L_Login.umap` 11:47:36 vs Shipping 11:06:17）——**本卡不重烤 Shipping，启动器里的旧副本不含本次改动**，需另开打包验证 |

画面观察（仅结构，不声称与原版像素一致）：新相机正对天安楼中轴、门洞/匾额居中、前景双轨对称收拢；36 个道具
全部贴图直出（树/花为提取贴图原色，明亮偏白）、无人造暖光与调色、天空 quad 还原原始范围后顶部两侧露出引擎背景。
上述均属「提取几何 + 消费端 Unlit 选择」的预期结果，不再使用参考图像素拟合任何参数。
