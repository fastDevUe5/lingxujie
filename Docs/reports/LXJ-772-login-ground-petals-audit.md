# LXJ-772 · 登录场景「地面 + 花瓣动画」按逆向事实复核（审计，未改资产）

> 原资产修改：`否`（只读研究区 `extracted/`、`client/Resource/Client/WeatherEffect.bin`、参考截图；未改资产/C++/Content）
> 日期：2027-01-01　触发：owner 2027-01-01「感觉不够精准，地面和花瓣动画相关的地方好像不对。」
> 状态：调查完成，两条改动建议未执行（见 §5），留作下一块，需重建 + 重烤 Shipping 才可见。

## 1. 结论（先说结论）

1. **花瓣动画缺失有固定源依据**：固定源 `Resource/Client/WeatherEffect.bin` 解码出 `Snow.chx` / `flower.chx` 两条天气特效；
   `Effect.pak` 的 `flower.chx` → `flower.mod`（34 个花瓣网格 f01..f36，每片 ~5cm，散布体积 x −264.8..188.1、y −159.7..440.4、
   z −229.2..189.5 cm）+ `flower.anm`（150 键 / 4.97s 循环）。参考截图 01/02/04 对齐后：**地面带逐像素差 0.59（静止）**，
   **空中花瓣在三张截图中位置不同（动画层）** → 原版登录画面有「漂浮花瓣」动画层，我方 `L_Login` 完全没有这一层。
2. **`103.map` 的 32 个 `login_flower*` 道具不是画面里花瓣的来源**：它们全部摆在 y −388..−1251、z≈0（相机脚下/身后），
   在当前/参考机位（视线略仰、地面可见从 ~3m 外起）都落在视口下方，画面里看不见。真正缺的是 `flower.chx` 天气层。
3. **地面贴图槽正确、颜色均值对得上，但（a）图案对不上、（b）整体偏亮、（c）前景台沿带对不上**：
   - `103.hfl`（256×256 格、格 200cm）可见区（x 88..104、z 19..24）全部 slot1 = `Tile_103_floor01`（灰砖 + 粉色花瓣块），
     参考地面带均值 (184,157,147) ≈ floor01 贴图均值 (179,155,147)；粉色占比 19.4% vs 21.4%、粉色均值 (243,176,185) vs (227,161,168)、
     非粉均值 (168,151,137) vs (166,153,141) —— **数据/槽位正确**。
   - 但用拟合相机把参考地面带反投影后与 floor01 平铺（200cm/格，8 种镜像/转置 × 4×4 相位，共 128 组）求相关：**最大 0.023** ——
     参考地面是「平滑灰紫 + 水平细纹」+ 清晰的粉色花瓣形（掠射角 mip 模糊把砖缝压成横纹），我方渲染则是清晰的粉色小砖格纹。
   - 我方地面渲染偏亮：PIE 地面带 (210,197,192)、Shipping (195,179,167)，对应贴图原值 (181,155,146) 等；实测渲染值 ≈ 贴图字节^(1/2.2)
     （例：PIE (700,880) 世界 (18941,−3306) 贴图 (181,155,146) → 实际 (213,201,197)）。整幅画面（门木、天空、屋瓦）同样偏亮
     （门木参考 (144,58,19) vs 打包 (213,105,30)），不是地面独有 → 疑全局色调映射/曝光/色彩管线，**未查明，本轮未改**。
   - 参考底部有一条**贯穿全宽的浅灰石台沿带**（rows≈800–813，三张截图静止）。按新测相机该带对应地面 y≈−3880..−4160；
     固定源 103 在该范围没有全宽低几何（`103_house00` 低几何只在 x 18123..18465、y −4102..−3676 的左侧台阶；`103_pillar01`
     两块 18.4cm 低平台在 y −4993..−4563，投到 rows≈779..787）→ 该带来源 **未查明**（可能为原版 UI/前景层或 2026 运行时差异；不造替身）。
4. **相机重新测量（建议，未采纳）**：参考 01 实测「天安楼」匾 162×55px、中心 (710,404.5)；门木 x 576..847（宽 271）、门底沿 row 812；
   马腿底 row ≈807。用匾+门两处标定拟合得相机族，其中 **tryD**：eye (18983.19,−457.69,215.29) yaw −89.79 pitch 8.01 水平 FOV 44.09；
   PIE 实拍读回：匾 x 627..790（目标 627..788）、门 x 572..845（目标 574..845）、门底 row≈786.5（目标 788.5）—— 残差 ≤2px；
   全图灰度相关 **0.558**（当前采用 D42 tryC1 0.514，LXJ-589 拟合 tryB 0.350）。当前 `L_Login` 相机（D42, tryC1）在匾/门上偏 9–22px。

## 2. 证据与复现

| 项 | 证据 | 复现 |
| --- | --- | --- |
| 天气特效表 | `WeatherEffect.bin` 34 B sha256 `2c3fd28a…`；解码 20 B = `Snow.chx\r\nflower.chx` | 研究区 `Tools/mhfile_codec.decode_record(open(client/Resource/Client/WeatherEffect.bin,'rb').read())` → `(…, b'Snow.chx\r\nflower.chx')` |
| flower 特效资产 | `Effect/flower.chx` → `flower.mod`（34 网格 f01..f36，46 顶点/片）+ `flower.anm`（外层头 frames 0..149 @30fps = 4.97s，150 键/轨） | `py Saved/scratch/lxj772/probe_eff_flower.py`（本次新增探针；`py` 运行） |
| 参考静态/动画分层 | 01/02/04 对齐（静态区 mean abs diff 0.25）后：地面带 rows 806..845 逐像素差 0.59；空中花瓣位置不同 | `Saved/scratch/lxj772/` 下本次分析脚本（内联 numpy/PIL；DSH python） |
| HFL 槽位 | 103.hfl 256×256、格 200cm；slot1=floor01 占 1369 格（x 77..111, z 0..45）；可见区 x 84..106 × z 16..26 全 `01`；direction 全 0 | `py Saved/scratch/lxj772/dump_hfl.py` |
| floor01 颜色统计 vs 参考带 | 见 §1.3 数字 | 同上分析（阈值 R>185 & R−G>40 & B≥G−8） |
| floor01 平铺 vs 参考带相关 | 8 变换 ×16 相位 max 0.023；相位/相机高度扫描同样 ≤0.03 | 本次分析（相机 `eye 19621.267,−896.823,419.001 yaw −98.946 pitch 5.916 HFOV 50.648`） |
| 我方地面偏亮 | PIE 地面带均值 (210,197,192)、打包 (195,179,167) vs 参考 (184,157,147)；渲染≈贴图^(1/2.2) | `Saved/Screenshots/LXJ771_pie_login_1440.png` / `LXJ771_packaged_login.png` 采样 |
| 低几何归属 | `103_house00` 低几何（z<80cm）只在 x 18123..18465 y −4102..−3676（720 顶点）；`103_pillar01` 两低平台 x 18125..18540 / 19396..19811, y −4993..−4563, z 1..18.4；角石墩 x 18489..18601 / 19342..19454, y −4557..−4545, z 1..61.4；`58_event_wall01` 仅两条纵向石条 x 18737..18771 / 19190..19250, y −3198..+63 | 读 `Assets/Moxiang/ue_import/creation_scene103_arch/*.gltf` 连通分量（本次脚本） |
| tryD 相机 | PIE 实拍 `Saved/Screenshots/LXJ772_tryD_landmark.png`（2,552,316 B）；读回匾/门坐标见 §1.4；相关 0.558 vs tryC1 0.514 | `Saved/scratch/lxj771_testcam.json` 写入 tryD 参数 → `py Saved/scratch/lxj771_try_cam.py LXJ772_tryD_landmark.png`；渲染后已还原 `lxj771_testcam.json` 与编辑器（L_Character 默认视角） |

## 3. 归属

- **原版事实**：`WeatherEffect.bin` 内容（Snow.chx/flower.chx）；`Effect.pak` flower.chx→flower.mod/flower.anm/flower00.dds；flower.mod/anm 的对象数/顶点数/时长/散布范围；`103.hfl` 槽位分布；`103.stm` 各组包围盒/低几何；`103.map` 32 个 flower 道具位置；参考三张截图的分层事实（地面带静止、空中花瓣动）。
- **导入器推断 / 测量**：参考地面带均值≈floor01 均值→贴图槽一致；参考地面带图案≠floor01 平铺（掠射 mip 模糊假设，未证明）；tryD 相机为「匾+门」两处标定 + 实测残差 + 相关度（新客户端消费端选择，非原版运行时读数）。
- **新客户端自定义（现状）**：D42 tryC1 相机、地面 UNLIT 材质、无天气层。
- **未查明**：参考底部贯全宽石台沿带的几何/来源；我方整幅偏亮的根因（全局后处理/曝光/色彩管线）；`flower.chx` 在原版里挂相机还是挂世界（受保护 exe 逻辑）。

## 4. 断言/盲区

- 覆盖：三张参考截图分层对比、HFL 槽位、20 组 arch 低几何、地面材质/贴图属性（`srgb`、`sampler_type`、`SAMPLERTYPE_COLOR`、shade 线性、Emissive=Multiply）、tryD 实拍。
- 盲区：未读 `Map103.bmhm`/`103.ttb`（语义未解码）；未运行原客户端；未验证参考「地面带图案」是否由原版 D3D9 mip 选择造成；未验证 tryD 的树/灯笼/酒旗等未标定元素；`flower.chx` 的播放位置/是否随相机未知。

## 5. 建议的下一步（下一块，需重建 L_Login + 重烤 Shipping 才对 owner 可见）

1. **LXJ-773 登录相机采纳 tryD**：`Tools/build_creation_scene.py` 的 `LOGIN_CAMERA_EYE/YAW/PITCH/FOV` 改为 tryD，`Tools/login_scene_check.py` 期望同步，重建 `L_Login`、PIE + Shipping 复验、更新 D42 记录。
2. **LXJ-774 登录天气花瓣层 `flower.chx`**：用 `export_mod_anim_gltf.parse_mod/parse_anm` 从研究区 `extracted/Effect/flower.mod/flower.anm` 做动画 glTF（同 `prepare_103_prop_anim.py` 的 object-joint 路径）；
   导入 SkeletalMesh+AnimSequence（≤12 资产，编辑器内可做），在 `L_Login` 把 SkeletalMeshActor 挂到 `LoginSceneCamera` 下循环播放（新客户端自定义：挂载点/偏移/缩放），`login_scene_check.py` 加读回；PIE 两帧验证花瓣在动。
3. **地面**：mip/过滤（让掠射角地面像参考那样压成平滑灰紫 + 横纹）、整体偏亮（先只读查 L_Login 的后处理/自动曝光/色调映射，确认是否全局）及「全宽石台沿带」来源（可先查 2026 已装 `Resource` 里 UI/前景图与 `InterfaceScript` 图像引用是否含花瓣前景条带）。
