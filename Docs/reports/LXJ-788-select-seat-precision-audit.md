# LXJ-788 · 选角五席位置/朝向/拟合精度复核（纠正体型缩放语义后的直接残差 + 约束最优性 + 贴合审计）

> 原资产修改：`否`（只读 orig5 `Saved/scratch/lxj781/orig5_1440x900.png`、固定源 103 几何/glTF、`Saved/scratch/seat_anim/seated_{male,female}.gltf`、`Saved/scratch/lxj606_fit/fit_pose.py` 关键点；只改 `Tools/fit_select_seats.py` 与文档）。
> 日期：2027-01-02　触发：owner「亮度这些都是小事，主要是现在5席所处的位置/朝向/拟合是否都有精准复刻」。
> 相关：`Docs/reports/LXJ-786-select-stage-refit2.md`、`Docs/reports/LXJ-787-charmake-select-scene-light.md`、`Tools/fit_select_seats.py`、`Tools/stage_contacts.py`、`Tools/audit_stage_contacts.py`、`Saved/scratch/lxj787/seat_precision_audit.py`。

## 0. 结论

1. **房间/相机已像素级对齐，五席残差是席位本身的**：当前真 Shipping 选角截图（`LXJ787_ship_select.png`）对 orig5 SIFT：1793 匹配 **1581 内点**、scale 0.9932、rot −0.01°、中位 **0.33 px**、最佳平移 (0,0)。所以下面每个席位的残差都是位置/朝向/体型/姿态的真实差值，不是相机误差。
2. **发现并修正拟合口径的物理错误（`Tools/fit_select_seats.py`）**：LXJ-786 的「直接残差」把骨骼关节绕角色原点**统一缩放** s（x/y/z 全乘）而 ActorZ 固定——这等于让角色**悬浮/入地**去凑关键点（旧拟合选中的 s：seat0 0.88 → 脚离地 +11.5 cm、seat3 0.93 → +6.6 cm、seat4 0.91 → +9.1 cm；审计门禁一直只查默认身高 1.0 所以场地本身没穿透，但上报的残差数字被这个非物理自由度压低了）。游戏实际语义（`FLXJCharacterDef::HeightScale() = 0.9 + Height×0.2`，组件缩放 (Build, Height, Build)，`SelectSeatActorZ × HeightScale`）是**只纵向拉伸 z、ActorZ 同乘 s**（脚底保持在地面）。已把 `landmark_rms` 改为该语义（HeightScale 网格 0.90–1.10），接触罚仍按默认身高 1.0（与审计门禁一致）。
3. **纠正口径后的直接残差（当前 C++ 值，最佳 HeightScale / 最佳循环帧）**：

   | 席 | 站位 / yaw(男/女) | 旧口径残差（非物理） | **纠正后残差** | 最佳 HeightScale |
   | --- | --- | --- | --- | --- |
   | seat0 w290 | (1969.4,−1877.2) / 186.74 / 185.03 | 12.22 | **10.17 px** | 1.05 |
   | seat1 m294 | (2079.5,−1696.3) / −174.24 / −173.74 | 15.11 | **15.07 px** | 1.01 |
   | seat2 m298 | (2270,−1700.4) / 196.31 / 194.01 | 20.17 | **13.51 px** | 1.10 |
   | seat3 m302 | (2306.5,−1548.6) / 162.01 / 162.01 | 31.70 | **29.40 px** | 1.07 |
   | seat4 m257 | (2240,−1960) / −162.93 | 9.66 | **11.84 px** | 1.10 |

4. **位置最优性（纠正口径，±12 cm 网格、固定 yaw；seat2 另跑约束拟合）**：
   - seat0：最优平移 (−9 cm y) → 9.99 px（仅 −0.18 px）→ 现站位即最优。
   - seat1：最优 (−3 cm y) → 15.04 px（−0.03 px）→ 现站位即最优。
   - seat2：自由 (+3,−12) → 12.29；**带接触约束+切割平面的重拟（`--seats 2`）**给 (2268.2,−1701.4)、yaw m 196.08/f 194.01（off 169.95/167.87）、rms **12.87**（−0.64 px，移 2 cm / 转 ~1°）、rigid 0、坐垫凸包余量 7.80 cm → 收益低于关键点标注噪声，保持现值。
   - seat3：自由方向 (+12,−9) → 23.65，但方向朝大柱（不可行；现站位 (2306.5,−1548.6) yaw 162 是避开 103 柱面的约束最优，LXJ-785/786 全帧扫描已验证）；自由 yaw 142° 在同位置 27.76 px vs 162° 29.40 px（−1.6 px，噪声内）——yaw 162 仍由**背正对柱面**几何证据决定（柱西面外法线 160.1°，facing 161.4°；LXJ-786 脚趾方向 141→162 单调降）。
   - seat4：自由 (+6,−9) → 10.37 px（−1.47 px）、yaw −2° → 10.33；收益小且未过接触约束复核，保持现值。
5. **朝向（yaw）**：纠正口径 yaw 扫描 ±12° @ 现站位：seat0/1/2/4 的最优就是当前值（+0/+0/+0/−2°）；seat3 关键点对 yaw 不敏感（142 vs 162 差 1.6 px），取柱面法线证据 162。五席朝向无实质性偏移。
6. **贴合/接触（拟合贴桌/贴凳）**：`audit_stage_contacts --frames 3` → `STAGE_CONTACTS: PASS seats=5 clips=40 frames=120 rigid=0 floor_sunk=0 floating=0 rest_edges=694 rest_max=4.3cm cushion_edges=1702`（LXJ-786 `--all` 2910 帧同样 PASS）；真实 Shipping 截图裁剪对照（`Saved/scratch/lxj787/seat_audit_s0..s4.png`，左=我方/中=orig5/右=50% 叠加）：seat0 右手搭桌沿、seat1 双肘外张手在桌边、seat2 背对镜头坐蓝布凳一手搭桌、seat3 背靠大柱抱胸低头、seat4 中央盘腿双手搭膝——叠加图身份（头/躯干/手/脚）位置重合。
7. **剩余 10–29 px 的来源（不是站位误差）**：orig5 名册角色自带身高/体型（拟合 HeightScale 1.01–1.10，即 Height slider 偏上；我方 dev 名册默认 0.5→1.0）与重甲/长袍人物上手工 2D 关键点的标注噪声（典型：seat3 的 L Hand 标注 (1162,518) 与抱胸投影 (1097,510) 差 65 px、Toe0 两项差 37–50 px；肩线斜率在任意 yaw 下与模型反号），以及循环帧相位。结论：**五席位置/朝向已到约束最优（移动 ≤2 cm 只换 ≤1.5 px），无实质偏差；C++ 现值不改，无需重建/重烤**。

## 1. 证据与脚本

- `Saved/scratch/lxj787/all_resid.py`（旧口径逐关键点明细：head 投影普遍比标注低 +13…+25 px，一度提示「参考角色更高」）。
- `Saved/scratch/lxj787/seat_precision_audit.py`（xy / 垂直拉伸 / yaw / 组合分解）。
- `Saved/scratch/lxj787/` 纠正口径快速扫描 + `Tools/fit_select_seats.py --seats 2`（约束拟合：old (2270,−1700.4) rms 13.51 → new (2268.2,−1701.4) rms 12.87, HeightScale 1.10 frame 87/88, rigid 0）。
- `Saved/scratch/lxj787/seat_audit_s{0,1,2,3,4}.png`（原始/参考/叠加三联）。
- `PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj787/seat_precision_audit.py`（旧口径分解，留档）；`PYTHONPATH=Saved/scratch/pylibs312 py Tools/fit_select_seats.py --seats 2 --maxiter 2`（纠正口径约束拟合）。

## 2. 归属 / 盲区

- **原版事实**：orig5 像素与 LXJ-604/606 手工 2D 关键点；固定源 103 几何（桌/凳/柱）；固定源坐姿/站姿 clip 骨架。
- **测量/推断**：HeightScale 语义下残差与最优性扫描；约束拟合（seat2）；yaw 扫描；接触审计；叠加目视。
- **盲区**：orig5 角色身高/体型未知（HeightScale 1.01–1.10 为拟合值）；关键点为手工 2D 标注（重甲/抱胸姿态误差可达数十 px）；只验默认 BuildScale 1.0；只验 orig5 一个参考（ref05 为 4 人不同时刻）；未运行原客户端。
