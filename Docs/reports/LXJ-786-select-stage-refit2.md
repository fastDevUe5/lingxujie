# LXJ-786 · 选角五席位置/朝向复核：直接残差重拟 seat0/seat2/seat1 + 凳锚定改坐垫斑块 + seat3 背对柱面

> 原资产修改：`否`（只读固定源 CN2025 103 几何 glTF `Assets/Moxiang/ue_import/creation_scene103_arch/*.gltf`、只读 `Saved/scratch/seat_anim/seated_{male,female}.gltf`（`Tools/prepare_seated_anims.py` 产物，源为只读 CN2025 `Character.pak`）；只改工程 Source/Tools/Docs）。
> 日期：2027-01-02　触发：owner「感觉位置朝向都还有一些点点的偏差，你仔细核对看，比如坐凳背靠的那个有一只手没有贴合在桌子边缘很不自然。还有一个背靠柱子的感觉不是背正靠的是侧靠，是不是方向稍微调整就正确」。
> 任务卡：`Docs/tasks/LXJ-786.md`；相关：LXJ-784/785、`Docs/reports/LXJ-785-stage-contact-audit.md`。

## 0. 结论

1. **确实还有偏差，而且量得出来**：用「直接 orig5 关键点残差」（只放体型 scale 0.85–1.15 与循环帧，不做 2D 平移/缩放）核对当前五席：
   **seat0 27.68 px、seat1 15.11、seat2 21.73、seat3 30.41、seat4 9.66**。
   LXJ-784 的五席 yaw 是用「二维相似残差」（自由 2D 平移+缩放）拟合的——它把位置偏移整个抵消掉，所以 seat0/seat2 的位置偏了 10–20 px 一直没暴露。
2. **seat0（坐凳、伸臂搭桌的云娘位）**：原凳心站位 (1956,-1859) 把人物画在参考的左下 ~20 px（所有关键点同向偏），右手悬在桌角外没贴桌面。直接残差约束拟合（坐垫斑块锚）得 **(1969.4,-1877.2)**，yaw 男 186.74 (off 97.5) / 女 185.03 (off 95.8)，**RMS 27.68→12.22 px**；手落回桌面。
3. **seat2（背对镜头坐右桌的位）**：同样偏右 ~10 px，重拟 **(2270,-1700.4)**，yaw 男 196.3 (off 171.1) / 女 194.0 (off 168.8)，RMS 21.73→20.17 px。
4. **seat3（大柱前站姿）**：LXJ-785 的 yaw 141.3 正面几乎朝镜头（facing 140.7°），相对柱面外法线 160.1° 偏了 ~20°，看起来像「侧靠」。改为 **yaw 162.0（facing 161.4°，男女同向，off 305.8/305.8）**——背正对大柱西面；orig5 脚趾投影方向也支持（yaw 141→162 脚趾向量误差 1664→1402 单调降）。位置不变 (2306.5,-1548.6)，全帧零深穿透；直接 RMS 30.41→31.70 px（噪声内）。
5. **门禁同步**：R4 凳锚定从「actor 根位在凳坐面凸包内」改为**坐垫接触斑块**（Before 循环里坐垫层 凳布顶 −14/+8 cm 至少 20 个网格顶点落在凳凸包上、质心在内 ≥1 cm）——坐姿把骨盆偏出根 7–14 cm，seat0 重拟后根位在凳心外 22 cm 但接触斑块仍压在凳面上。

## 1. 证据（直接残差复核五席）

脚本 `Saved/scratch/lxj785/all_resid.py`（同一度量 LXJ-785 fit 的 `landmark_rms`：orig5 关键点 content 坐标 × 真相机 × 参考 sex/clip × 最优循环帧 × 体型 scale 0.85–1.15 自由，直接残差）：

| 席 | 旧站位 / yaw | 旧直接 RMS | 新站位 / yaw（男/女） | 新直接 RMS |
| --- | --- | --- | --- | --- |
| seat0 w290 | (1956,-1859) / 186.74 | 27.68（全 landmark −10..−35 x、+17..+25 y 同向偏） | **(1969.4,-1877.2)** / 186.74 / 185.03（off 97.5 / 95.8） | **12.22** |
| seat1 m294 | (2079.5,-1696.3) / −174.24 / −173.74 | 15.11 | 不变（fit 复核 15.10） | 15.11 |
| seat2 m298 | (2274,-1699) / 193.96 | 21.73（+7..+11 x、+14..+20 y 同向偏） | **(2270,-1700.4)** / 196.3 / 194.0（off 171.1 / 168.8） | **20.17** |
| seat3 m302 | (2306.5,-1548.6) / 141.31 / 147.88 | 30.41 | 同位置 / **162.0 / 162.0**（off 305.8 / 305.8） | 31.70 |
| seat4 m257 | (2240,-1960) / −162.93 | 9.66 | 不变 | 9.66 |

- **seat0 手贴桌面的证据**：旧站位 w290 的右手网格投影 (269.7..316.9, 514.8..534.1) 而 orig5 粉色手 blob 在 (283..365, 476..533)（质心 content (321,503)）——旧位置手在桌角外左侧 ~30 px；重拟后手落在桌面上（`Saved/scratch/lxj785/z_s0_hand.png` 对照）。
- **seat3 朝向**：a) 大柱（103_light00 八角柱，中心 (2361.5,-1565)）西面外法线 160.1°；b) 骨架肩线算 facing：m302/w302 均 facing≈yaw−0.6°，yaw 162 → 161.4° ≈ 背正对柱面；c) orig5 关键点脚→趾向量 (−10,24)/(−23,12) 与实拍投影比较，yaw 141.3→162→174 误差 1664→1402→1290 单调降（标注噪声内，方向支持向左转）；d) 全帧 151+54+51+47 / 121+65+51+55 帧零深穿透（yaw_f 168 起 w305 Back f42 会碰柱）。
- **seat2 余量**：拟合解 (2270.04,-1701.35) 在 m301 Back f35 扫掠峰 ~10.8 cm（过渡容差 10.0）擦边；y 上移 1 cm 到 −1700.4 后全帧深穿透 0（`seat2_tune.py` 网格：−1700.4 行全 deep=0，RMS 20.17–20.39）。
- **R4 坐垫斑块锚定**（`stage_contacts.py` `CUSHION_SLAB_DOWN=14 / CUSHION_SLAB_UP=8 / BUTT_OVERLAP_MIN=20 / BUTT_MARGIN_MIN=1.0`，`cushion_patch`/`nearest_stool`；`audit_stage_contacts.py` R4 与 R3 的凳归属改用 nearest_stool；`fit_select_seats.py` 目标里凳凸包罚改为斑块质心）。实测坐垫斑块相对根位偏移：w290 +(7.7,−1.1)、m294 +(−1.2,−6.8)、m298 +(9.6,−10.5) cm。

## 2. 修改

- `Source/LingXuJie/LXJFrontEndModes.cpp`：`SELECT_SEAT_SPECS` seat0 `(1956,-1859) 102.1/102.1` → `(1969.4,-1877.2) 97.5/95.8`；seat2 `(2274,-1699) 170.7/170.7` → `(2270,-1700.4) 171.1/168.8`；seat3 offset `285.1/291.7` → `305.8/305.8`（yaw 162）；注释块更新（含直接残差口径、R4 斑块锚、seat0/2/3 数值与理由）。
- `Tools/stage_contacts.py`：常量 `CUSHION_SLAB_DOWN/UP`、`BUTT_OVERLAP_MIN`、`BUTT_MARGIN_MIN`；`Scene.nearest_stool`、`Scene.cushion_patch`。
- `Tools/audit_stage_contacts.py`：R4 改坐垫斑块判定（每席每 sex 在 Before 第一帧检查）；R3 支撑的凳归属用 `nearest_stool`。
- `Tools/fit_select_seats.py`：butt 斑块锚进目标与报告；凳席搜索半径 14→22 cm；修 `report` 里 `self.yaw_f` 笔误（用局部 yaw_f）。
- 文档：`Docs/SKILL-MAP-RECON.md` 选角段、覆盖矩阵 evidence、本报告、卡 LXJ-786、retro L199、NEXT-SESSION 842。

## 3. 验证

```bash
py Tools/audit_stage_contacts.py --frames 3
# STAGE_CONTACTS: PASS seats=5 clips=40 frames=120 rigid=0 floor_sunk=0 floating=0 rest_edges=694 rest_max=4.3cm cushion_edges=1702 floor_z=0.0464 stools=10
py Tools/audit_stage_contacts.py --all
# STAGE_CONTACTS: PASS seats=5 clips=40 frames=2910 rigid=0 floor_sunk=0 floating=0 rest_edges=19989 rest_max=6.8cm cushion_edges=45985 floor_z=0.0464 stools=10
py Tools/preflight.py --quiet
# PREFLIGHT: ready (log 0, workflow 0, retro 0, handoff 0, kb 0, contacts 0)
py Tools/editor_restart.py --action close --reason "LXJ-786 static const SELECT_SEAT_SPECS ..." ; bash Tools/build_all.sh --skip-level
# Result: Succeeded (module 01:23:26)
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj786_pie_center.py 1   # 女戊
# SELECT_CHAR: PASS seats=5 roster=5 actors=15 materials=35/35 ; INFO seat 0 云娘 (1969.40,-1877.20,95.90) yaw=-175.0 ; seat 1 甲士 (2079.50,-1696.30,95.04) yaw=-174.2 ; seat 2 青衫客 (2270.00,-1700.40,94.10) yaw=-163.7 ; seat 3 陈掌柜 (2306.50,-1548.60,94.48) yaw=162.0 ; seat4 w257→w258→w001→w256→w257
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj786_pie_center.py 0   # 男戊（还原备份存档后）
# SELECT_CHAR: PASS ... seat4 SeatedMalem257→m258→m001→m256→m257
bash Tools/run_tests.sh
# completed=185 failed=0 / ALL TESTS PASSED
powershell -ExecutionPolicy Bypass -File Tools/Package.ps1 -Config Shipping   # exit 0，LingXuJie-Win64-Shipping.exe 165.3 MB
py Tools/check_package_freshness.py
# PACKAGE FRESH: the Shipping paks are newer than all scanned inputs (by 10.2 min) ; INTEGRITY: ... (ok)
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj786_ship_center.py
# LXJ786_ship_arrival / _row2_mid / _row2_done / _row4_mid / _row4_done / _row1_mid / _row1_done.png (1440x900)
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj785/sift_cmp.py Saved/Screenshots/LXJ786_ship_arrival.png
# matches=978 inliers=759 scale=0.9932 rot=-0.01 deg median_res=0.34 px p90=1.08 px
PYTHONPATH=Saved/scratch/pylibs312 py Saved/scratch/lxj785/checks786.py
# 7 张截图全部 bl_white=0，白列 (423,523)/(793,1034)（底条未回退）
bash Tools/log_scan.sh                  # RESULT: 0 problem(s) worth reading
bash Tools/audit_tooling.sh             # RESULT: clean
py Tools/audit_data.py                  # skill doc : matches FIXED_PAYLOAD_17
py Tools/replica_coverage.py --check    # REPLICA_COVERAGE: PASS units=40 ...
py Tools/retro.py check                 # RESULT: OK (200)
```

## 4. Shipping 重烤与真启动复核

- 2027-01-02 01:2x：`editor_restart.py --action close` → `build_all.sh --skip-level` → Result: Succeeded（module 01:23:26）→ 重启编辑器（pid 11032→15176 两次，owner 已取消重启次数上限）→ PIE 男女戊 → `run_tests 185/0` → `Package.ps1 -Config Shipping` exit 0（165.3 MB）→ `PACKAGE FRESH (by 10.2 min)` + `INTEGRITY (ok)` → 真启动 `lxj786_ship_center.py` 得 7 张 1440×900 截图。
- **orig5 对照**（`Saved/scratch/lxj785/cmp786_s0.png`、`cmp786_s01.png`、`cmp786_s1.png`、`cmp786_s2.png`、`cmp786_s3.png`、`s3_orig_785_786.png`）：
  - seat0：右手已落在桌面上（手网格投影质心 (312,512)，原 (288,525)；orig5 皮肤 blob 质心 content (321,503)），身体位置与 orig5 重合（`cmp786_s0.png`）✓
  - seat1：与 LXJ-785 相同（右手搭桌沿，`cmp786_s1.png`）✓
  - seat2：背对镜头坐在右桌凳上，右臂搭桌，位置较 LXJ-785 更贴 orig5（`cmp786_s2.png`）✓
  - seat3：yaw 162（facing 161.4°）背对大柱西面——三联图 `s3_orig_785_786.png`（orig | LXJ-785 yaw141 | LXJ-786 yaw162）：LXJ-785 的胸口朝镜头、只有左肩贴柱（侧靠），LXJ-786 身体左转 ~20°、背/后甲对柱（背靠）；与 orig5 的转身方向一致 ✓
  - seat4：不变 ✓
- SIFT ship→orig5：759 内点、scale 0.9932、rot −0.01°、残差中位 0.34 px（相机/房间未动）；底条 7 张全部无回退。
- 附带（owner 2027-01-02「编辑器重启限制取消吧，只要合理需要就可以」）：`Tools/editor_restart.py` 去掉 3 次/60 分钟拒绝（理由仍必填、仍记 `Saved/editor_restarts.json`；理由含 compile 只提示）、`Tools/audit_workflow.py` 撤 3 次/小时报警、`AGENTS.md` §2b 与 `Tools/preflight.py` 文档同步；retro L200。

## 5. 归属 / 盲区

- **归属**：原版事实 = 固定源 103 几何（大柱西面外法线 160.1°、桌面 87.0 等）、seated_*.gltf 网格/骨架、orig5 像素与关键点；导入器推断 = 五席新站位/朝向、直接残差口径、坐垫斑块锚定；新客户端自定义 = 门禁规则与阈值、拟合流程。
- **盲区**：只查默认体型（名册 Height 1.000–1.010）；只覆盖 L_CharSelect；参考角色体型未知（拟合 scale seat0 0.88 / seat3 0.93 仍在 0.85–1.15 内）；landmark 标注噪声（seat3 ±数度，朝向的最终取舍靠柱面法线 + 脚趾方向证据）；固定源过渡自带的穿地/衣摆扫档在容差内只记录；未运行原客户端。
