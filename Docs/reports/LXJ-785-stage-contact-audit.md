# LXJ-785 · 选角角色-场景接触审计门禁 + ActorZ 统一 + 约束拟合（根除穿进家具类问题）

> 原资产修改：`否`（只读固定源 CN2025 103 几何 glTF `Assets/Moxiang/ue_import/creation_scene103_arch/*.gltf`、只读已提取的 `Saved/scratch/seat_anim/seated_{male,female}.gltf`（`Tools/prepare_seated_anims.py` 产物，源为只读 CN2025 `Character.pak`）；只改工程 Source/Tools/Docs）。
> 日期：2027-01-01/02　触发：owner「可以，但能否有更好的方案根除这类问题，感觉很多地方都会有穿透类似的问题」（承接 LXJ-784 后的「坐凳背靠的手陷入桌子」诊断）。
> 任务卡：`Docs/tasks/LXJ-785.md`；相关：LXJ-604/606/781/784（选角五席/朝向/相机/clip）。

## 0. 结论（先写结果，细节在后）

1. **这类穿透的根因**：选角五席的站位/朝向只按 orig5 的 2D 关键点拟合，从没拿角色网格对固定源 103 家具几何做相交检查；
   凳席 ActorZ 公式 `50.85+8+34.2×H`（93.05）是倒推站凳 AfterStop 落点得来的，把坐姿脚压进地面 1.0–3.7 cm。两处都是「摆位数据」的问题，不是某个 clip 或材质的问题。
2. **根除方案（三道）**：
   - **门禁**：`Tools/stage_contacts.py` + `Tools/audit_stage_contacts.py`——默认体型蒙皮网格 vs 固定源 103 场景三角形的严格相交审计
     （R1 刚性深穿透 / R2 地面 / R3 支撑 / R4 凳锚定，软坐垫只计数），**已接 `Tools/preflight.py` 第 6 道门 `contacts`**：
     任何摆位或 clip 改动只要让角色再穿进桌/柱/墙，preflight 与 pre-commit 直接 blocked。
   - **根高**：`SelectSeatActorZ` 凳席并入鞋底根 `(女 95.9 / 男 94.1)×HeightScale`（坐姿鞋底 0.939–0.967 m 落地面，站凳 AfterStop 0.425–0.459 m 落凳布顶 50.85±0.9 cm）。
   - **约束拟合**：`Tools/fit_select_seats.py`——orig5 关键点**直接**残差（体型 scale 自由）+ 刚性零深穿透 + 凳坐面凸包联合求解，
     Powell + 坐标精修 + **全帧切割平面**收口。
3. **修了什么**：seat1 (2079,-1707)→**(2079.5,-1696.3)**，yaw 男 −174.19 (off −10.5) / 女 −173.79 (off −10.0)——原先手在桌裙里 8.5 cm 的手现在搭在桌沿前，
   直接残差 RMS 16.49→**15.11**（更贴 orig5）；seat3 (2322,-1554)→**(2306.5,-1548.6)**，yaw 男 141.28 (off 285.1) / 女 147.88 (off 291.7)——
   原先膝入柱 6.1 cm、女 w302（旧 offset 35.6）入柱 14.2 cm 现在全清；seat0/seat2/seat4 不动（搭桌手掌沉 1.1–2.5 cm 属休息接触）。
4. **验收**：`STAGE_CONTACTS: PASS seats=5 clips=40 frames=120 rigid=0 floor_sunk=0 floating=0`；`--all` 全帧 2910 帧 PASS；
   `PREFLIGHT: ready (… contacts 0)`；PIE 五席男女 PASS；`run_tests 185/0`；Shipping 重烤 + 真启动截图对 orig5 SIFT 742 内点 0.34 px、底条不变、手/柱视觉复核通过。

## 1. 根因：2D 关键点拟合没有 3D 接触约束

- LXJ-606/784 的五席站位/朝向是**只按 orig5 2D 关键点**拟合出来的（`fit_pose.SEATS`，加权二维相似残差），
  站位 XY 对 seat0–2 锚定 103 蓝布凳中心，**从未拿角色网格去对固定源 103 家具几何做相交检查**。
  深度方向本来就有「深度-缩放」歧义（自由 3D 拟合 scale 0.87–1.05、位置沿相机射线漂移），所以 2D 残差小
  （9–15 px）完全可能对应一个手臂插进桌裙的 3D 位置。
- LXJ-597/602 的凳席 ActorZ 公式 `SeatTopZ + 8 + 34.2×HeightScale`（= 50.85+8+34.2 = 93.05）是为了让
  **选中后站到凳面上的 AfterStop**（m292/m300，鞋底在根下 0.425–0.459 m）刚好落在凳面而倒推的；
  代价是**坐姿**（m290/m294/m298，鞋底在根下 0.939–0.967 m）的脚陷进地面 1.0–3.7 cm（地面平面实测 z=0.0464）。
- 用新审计在改动前（LXJ-784 配置，最终规则、采样帧 3）实测（`Saved/scratch/lxj785/old_audit.py`）：
  旧 ActorZ：**刚性深穿透 250 对、floor_sunk 5 态、floating(cushion_sunk) 2 态**；只把 Z 换成鞋底根后：刚性深穿透 214 对、floor 0、float 0：
  - 旧 ActorZ 下才有的（换鞋底根后消失）：seat0 w290 搭桌手掌 4.6 cm、w292 站凳 30 对 4.9 cm；seat1 Before 脚陷地 1.75 cm；seat2 w298 脚陷地 3.66 cm + 指尖 3.8 cm；seat0/seat2 站凳脚沉凳布 3.1 cm（cushion_sunk）；
  - 换鞋底根后仍在的刚性穿插（→ 约束拟合修）：seat1 m294 右手在桌裙带（z 79.2–87）里深 **8.5 cm**（LXJ-784 用户看到的「手陷进桌子」）、w294 6.3 cm；
    seat3 m302 腿/膝穿大柱西面 **6.1 cm**；w302（旧女 offset 35.6 = 绝对 yaw −107.5）整个人转进柱子里 **14.2 cm**。

## 2. 审计规则（Tools/stage_contacts.py + Tools/audit_stage_contacts.py）

工具自包含（只依赖 `Saved/scratch/pylibs312` 的 numpy/scipy 与固定源 103 glTF、`seated_*.gltf`），
**所有分类与阈值都来自几何实测**，源码里的 `SELECT_SEAT_SPECS` / `SelectSeatActorZ` 用严格正则解析（漂移即报错）：

- **接触判定**：角色蒙皮网格每条三角形边 vs 场景三角形严格相交（Möller–Trumbore，XY 40 cm 网格加速；
  共面/贴合不算）。`seated_*.gltf` 是游戏实际加载的同一套骨架 + KINRIN 基础件（默认体型 HeightScale 1.0 / BuildScale 1.0）。
- **场景分类**（从几何本身推导）：地面 = `103_floor00` 大水平四边形 z=0.0464；软坐垫 = 103_daco01/103_light00 的
  蓝布凳布面/凳板（坐面三角 z 50.48 木板 / 50.85 布，含垂布，坐面顶 30 cm 内 z<62，共 10 张凳）；
  其余全是**刚性面**（桌面/桌裙/桌腿/大柱/墙/拱…）。103 网格是**双面壳**（每面正反两份），法线朝向不可靠。
- **R1 刚性接触**：穿透深度 = 水平面（|nz|>0.95，桌面/搁板）取跨边在面下方一侧端点离面的竖直距离；
  其它面取两端点 `min(|到面距离|, 三角顶 z − 端点 z)`（桌裙顶就是桌面：只陷 2 cm 的手是「搭」，埋进去 8 cm 的手是「穿」）。
  停留态（Before/AfterStop）：`depth > REST_TOL (3.5 cm)` → VIOLATION；一次性过渡（After/Back）：
  `depth > REST_TOL_TRANS (10.0 cm)` → VIOLATION；未超限的记 `rest_edges`（搭桌/衣摆扫过，报告不判错）。
  阈值依据实测分布：固定源坐姿搭桌手掌沉 1.1–2.5 cm、起身下蹲时衣摆（女裙 Bone15/Bone19）扫过桌下横档最多
  8.9 cm（seat1 w297 f21–24，固定源过渡动画自带）；旧配置真正的穿插：停留态 4.2–14.2 cm（seat1 手 4.2–8.5、
  seat3 柱 5.3–14.2）、过渡态旧 seat1 After 手穿桌裙 11.1–12.5 cm。
- **R2 地面**（停留态 Before/AfterStop）：最低顶点不得低于地面平面 1.0 cm 以上。After/Back 是一次性过渡动画，
  膝盖/小腿中途扫过地面（最大 seat4 m256 f19 = 5.23 cm）是**固定源动画数据本身**，只打 NOTE 不判违规。
- **R3 支撑**（停留态）：最低顶点必须落在地面（≤ 地面+1.5 cm）或凳面布顶（50.85±2.0 cm），否则 VIOLATION。
  `KNOWN_FLOAT`：seat4 女 AfterStop/Back 的 w001/w256 鞋底在根下 1.022/1.023 m，地席根 111.5 → 站起浮 9.3 cm，
  是固定源 w 家族根部差（LXJ-784 已记），不是摆位选择。
- **R4 凳锚定**：凳席（SeatTopZ>1）的站位 XY 必须在某张 103 蓝布凳坐面凸包内（角色锚定固定源凳子）。
- 输出：`STAGE_CONTACTS: PASS seats=5 clips=40 frames=120 rigid=0 floor_sunk=0 floating=0 rest_edges=… cushion_edges=…`；
  已接 `Tools/preflight.py` 第 6 道门（`contacts`），任何摆位/clip 改动导致刚性穿插会让 preflight 与 pre-commit 直接 blocked。
  `--all` 跑每段每一帧（慢，证据用）；`--info` 逐席逐态打印。

## 3. 根因修复 1：SelectSeatActorZ 凳席统一鞋底根（94.1 / 95.9）

`seated_*.gltf` 蒙皮网格相对角色根的 z 界（全部 clip 实测，`Saved/scratch/lxj785/diag13.py`）：

| clip | 男底界(m) | 女底界(m) | ActorZ=鞋底根后的落脚 |
| --- | --- | --- | --- |
| m290/294/298（凳席 Before/After 坐姿） | 0.939 / 0.941 / 0.939 | w290/294/298: 0.962 / 0.953 / 0.967 | 94.1 / 95.9 → 脚底 0.0–0.6 cm（地面 0.046）✓ |
| m302/w302（站姿） | 0.941 | 0.963 | 94.1 / 95.9 → 站地 ✓ |
| m292/m300（站凳 AfterStop） | 0.425 / 0.434 | w292/w300: 0.453 / 0.459 | 94.1/95.9 → 51.57/50.70（男）、50.58/49.97（女）对凳布顶 50.85 / 板 50.48 → 落在坐垫上 ✓ |
| m257/w257（地席） | 1.013 | 1.115 | 101.3 / 111.5 → 0.0 ✓（LXJ-784 不变） |
| m001/w001（站立待机） | 1.001 | 1.022 | 1.24 / 9.25（女 9.3 cm 固定源根部差 KNOWN_FLOAT） |

→ `SelectSeatActorZ` 只剩两支：地席 `101.3/111.5×H`；其余（站姿 + 凳席）共用 `(女 95.9 / 男 94.1)×H`。
改后审计 `floor_sunk 10→0`、`floating 4→0`。旧公式的问题本质：**同一个站位根高必须由鞋底（脚踩地/踩凳）定义，
不能由某一个过渡 clip 的落脚高度倒推**。

## 4. 根因修复 2：约束拟合 SELECT_SEAT_SPECS（Tools/fit_select_seats.py）

- **思路**：摆位不再「只对 orig5 关键点'], 而是「orig5 关键点最接近 + 几何上零刚性深穿透 + 仍在固定源凳面上」的约束优化。
  每席变量 = 席 XY、男 yaw、女 yaw：
  `objective = RMS_ref(x,y,yaw_ref) + 8×深穿透边数 + 0.8×超出深度和(cm) + 6×凳凸包外 cm + 0.004×(位移 cm + 转角 °)`
  - `RMS_ref`：与 LXJ-784 同度量——orig5 关键点（LXJ-606 标注，content 坐标 px−3/−30）× 真相机投影（`build_creation_scene.py` 的
    `CAMERA_EYE/CAMERA_TARGET` + LXJ-784 PnP 的 HFOV 44.95@1434×894）× 参考 sex/参考 clip × 最优循环帧 × 加权二维相似残差最小。
  - 约束帧（两性都算）：Before 7 个循环相位、After 5、AfterStop 2、Back 7；状态容差同审计（停留 3.5 / 过渡 10.0 cm）。
  - 求解：有界 Powell + 坐标模式搜索精修 + **切割平面**：解出后 `scan_all` 全帧扫描（每 clip 每一帧 × 男女），
    仍超限的帧加入约束集再精修，直到全帧无违规——实测 seat1 m294 的循环窄峰（f66–74，4.0 cm，在采样帧之间）就是被这一步抓到并推掉的。
  - 凳席（seat0–2）：XY 受固定源凳坐面凸包约束（`point_in_poly ≥ 3 cm`），搜索半径 ±14 cm；自由站席 seat3：搜索半径 ±30 cm。
  - seat3 女 w302 无 orig5 关键点：女 yaw 初值取男拟合 yaw、上下界 ±30°（seat0/1/2/4 都是男女同 yaw；旧 female offset 35.6
    是 LXJ-605/606 遗留的未拟合值，绝对 yaw −107.5 把 w302 转进大柱 14.2 cm）。
- **解法空间实测（`Saved/scratch/lxj785/seat3_probe2.py`）**：seat3 在所有帧约束下可行域从 x ≤ 2304（西移 ≥18 cm）开始
  （dx=−12/−15 全不可行，dx=−18 部分可行，dx=−21 任意 dy/yaw 可行）；该处 RMS 仅 20.8–20.9（旧 20.16）。
- **结果**（`Saved/scratch/lxj785/fit1i.log` / `fit3g.log`，`audit_stage_contacts --all` 全帧复核）：
  - seat1：旧 (2079,-1707) yaw −173.79/−173.79 → **新 (2079.5,-1696.3)**，base −163.74，yaw 男 **−174.19**（off **−10.5**）/ 女 **−173.79**（off **−10.0**）；
    直接残差 RMS **16.49→15.11 px**（自由 3D 拟合最优点 (2078.5,-1696.3) 正是这里）；凳坐面凸包余量 20.2→**11.3 cm**（仍在凳上）；
    全帧 151+53+51+35（男）/151+46+51+41（女）帧零深穿透（切割平面补了 m294 f17–20/f69–72 的 4.0 cm 窄峰）。
  - seat3：旧 (2322,-1554) yaw 138.5 / −107.5 → **新 (2306.5,-1548.6)**，base −143.79，yaw 男 **141.28**（off **285.1**）/ 女 **147.88**（off **291.7**）；
    直接残差 RMS 29.98→**30.41 px**（+0.43 px，噪声内）；全帧 151+54+51+47 / 121+65+51+55 帧零深穿透（切割平面补了 w302 f73–77 的 5.5 cm）。
  - seat0 / seat2 / seat4：无需移动（审计已 PASS；seat0 w290 手掌沉 1.1–2.5 cm、seat2 ≤2.0 cm 均 < REST_TOL 3.5）。
  - **走过的弯路（已写入工具注释/retro）**：第一版目标用 LXJ-784 的「加权二维相似残差」，它会自由拟合 2D 平移+缩放，把位置移动完全抵消 →
    seat3 拟合解滑到沿相机射线 +30 cm 的 (2315.6,-1524)（直接残差 61.8 px，比旧 30.0 差一倍）；换成直接残差（只放体型 scale 0.85–1.15 + 帧）后 seat1/seat3 都落在真最优点附近。

## 5. 验证（命令 + 实测输出）

```bash
py Tools/audit_stage_contacts.py --frames 3
# STAGE_CONTACTS: PASS seats=5 clips=40 frames=120 rigid=0 floor_sunk=0 floating=0 rest_edges=912 rest_max=4.3cm cushion_edges=2271 floor_z=0.0464 stools=10
py Tools/audit_stage_contacts.py --all            # 全帧证据（Saved/scratch/lxj785/audit_all_after.log；改动前 → audit_all_before.log FAIL rigid=8334 / 2910 帧）
# STAGE_CONTACTS: PASS seats=5 clips=40 frames=2910 rigid=0 floor_sunk=0 floating=0 rest_edges=24503 rest_max=9.1cm cushion_edges=62380 floor_z=0.0464 stools=10
py Tools/preflight.py --quiet
# PREFLIGHT: ready (log 0, workflow 0, retro 0, handoff 0, kb 0, contacts 0)
py Tools/editor_restart.py --action close --reason "LXJ-785 static const SELECT_SEAT_SPECS + SelectSeatActorZ ..." ; bash Tools/build_all.sh --skip-level
# Result: Succeeded (module 00:49:39)
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj785_pie_center.py 1   # 女戊 第五人
# SELECT_CHAR: PASS seats=5 roster=5 actors=15 names=云娘,甲士,青衫客,陈掌柜,女戊 materials=35/35 ; seat4 clip SeatedFemalew257→w258→w001→w256→w257
# INFO seat 1 name=甲士 at (2079.50,-1696.30,95.04) yaw=-174.2 ; seat 3 name=陈掌柜 at (2306.50,-1548.60,94.48) yaw=141.3
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj785_pie_center.py 0   # 男戊（先还原备份存档）
# SELECT_CHAR: PASS ... 男戊材料 35/35 ; seat4 SeatedMalem257→m258→m001→m256→m257
bash Tools/run_tests.sh
# completed=185 failed=0 / ALL TESTS PASSED
powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping   # exit 0, LingXuJie-Win64-Shipping.exe 165.3 MB
py Tools/check_package_freshness.py
# PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 6.3 min) ; INTEGRITY: ... (ok)
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj785_ship_center.py
# LXJ785_ship_arrival / _row2_mid / _row2_done / _row4_mid / _row4_done / _row1_mid / _row1_done.png (1440x900)
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj785/sift_cmp.py Saved/Screenshots/LXJ785_ship_arrival.png
# matches=969 inliers=742 scale=0.9932 rot=-0.01 deg median_res=0.34 px p90=1.06 px   （LXJ-784: 696 / 0.35 px）
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj785/checks785.py
# arrival/row2_done/row4_done: bottom-left white=0 ; white col groups [(423,523),(793,1034)]（与 orig5 一致，LXJ-784 底条未回退）
bash Tools/log_scan.sh                  # RESULT: 0 problem(s) worth reading
bash Tools/audit_tooling.sh             # RESULT: clean
py Tools/audit_data.py                  # skill doc : matches FIXED_PAYLOAD_17
py Tools/replica_coverage.py --check    # REPLICA_COVERAGE: PASS units=40 ... unverified_claims=0
py Tools/retro.py check                 # RESULT: OK (198)
```

- 视觉复核（Shipping 真启动 `LXJ785_ship_arrival.png` vs `orig5_1440x900.png`，`Saved/scratch/lxj785/cmp_s1_orig_vs_ship785.png`、
  `cmp_s3_orig_vs_ship785.png`）：seat1 甲士右手搭在桌沿前（不再被桌沿遮挡/陷入）✓，坐姿在凳面前部；seat3 陈掌柜站到大柱西侧不再与柱相交 ✓
  （比原作略偏左约 0.4 px RMS，原因是他的装甲体型比原作参考角色宽）。行点击：row2 → seat1 站起（AfterStop m296）✓，row4 → seat3 AfterStop m304 且 seat1 回坐 ✓
  （`montage_row2_row4_done.png`）。
- 存档：PIE 前备份 `Saved/scratch/lxj785/saves_backup/`（sha256 bd71c988…/ff9f6547…），PIE 后已还原并复核 sha256 一致。

## 6. 归属 / 盲区 / 下一步

- **归属**：原版事实 = 固定源 103 几何（桌面 87.0、桌裙 79.2–87、大柱西面 x≈2334–2346/y −1602..−1528、凳板 50.48/凳布 50.85、地面 0.0464、10 张凳）、
  seated_*.gltf 网格界/裙骨 Bone15/Bone19、orig5 像素；导入器推断 = seat1/seat3 新站位与 yaw、REST_TOL 3.5 / REST_TOL_TRANS 10.0 阈值、直接残差口径；
  新客户端自定义 = 审计门禁规则与容差常量、ActorZ 统一公式、约束拟合目标函数、切割平面流程。
- **盲区**：① 只查默认体型（HeightScale/BuildScale 1.0）——实际名册 Height 1.000–1.010，更高体型手离桌更高、更矮更低，未逐体型扫；
  ② 只覆盖 L_CharSelect 五席；L_CharMake 建角预览（CHAR_SPOT (3625,-1895)、creation stance clip，场景数据虽同源 103 但镜头/站位不同）与其它关卡未接入；
  ③ 三角形表面相交不含自碰撞、布料物理、动画根位移；④ 固定源过渡动画自带的穿地（≤5.2 cm）与衣摆扫桌下横档（8.9 cm）只记录不修；
  ⑤ seat3 女 w302 无 orig5 关键点，靠与男席同点位的接触约束 + 同向 yaw 惯例定；⑥ 相机 PnP 与参考角色体型的既有不确定度沿用 LXJ-784 盲区；未运行原客户端。
- **下一步候选**：在 `Docs/workflow/current.json` 的 next_candidates（charmake_select_scene_light、select_roster_outfit_preview、
  runtime_observation_owner_review、login_foreground_aspect_ratio、research_unblock_static、map17_prototype_upgrade、gameplay_dt_2026_retake）；
  若要把接触审计扩大到建角预览，需要把 creation stance clip 也导出成 gltf 并给 L_CharMake 的站位加同样的 stage 定义（新卡）。
