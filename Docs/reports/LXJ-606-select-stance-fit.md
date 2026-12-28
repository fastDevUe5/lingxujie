# LXJ-606 选角朝向/相位数值拟合报告

日期：2026-12-28；任务卡：`Docs/tasks/LXJ-606-select-stance-fit.md`；基线提交：`7272dfd`。

## 结论

1. 研究区与原版客户端资料中**没有**权威的“选角五席→动作 clip / 站位 offset / yaw”表或站位配置；`CharSelect.cpp` 只做角色列表 UI 与网络流程，`Motion.h` 只有 `Sel1..Sel5` 的通用动作族（290/294/298/302/37 等），不存在按座位号绑定的官方配置。没有可抄的权威表，本轮按参考截图做数值拟合。
2. 用参考截图 `Saved/Screenshots/LXJ604_orig5_full.png` 的五席 2D 手工关节标注 + 客户端导出 glTF 逐帧骨骼 + 参考相机投影做 2D 相似拟合（只求 yaw/帧/统一缩放/平移），得到最优 yaw：seat0 183.5°、seat1 185.0°（≡ -175.0°）、seat2 192.0°、seat3 132.0°、seat4 187.5°（≡ -172.5°，修正掌心误标为腕后）。
3. 有统计支持而修改的只有 seat0/1/2：
   - seat0 offset +90 → **+98.9**（base 84.644 + 98.9 = 183.5°，原 174.6°，RMS 10.70 → 8.73 px）；
   - seat1 offset +10 → **-7.9**（base -167.096 + (-7.9) = -175.0°，原 -157.1°，RMS 25.71 → 15.53 px）；
   - seat2 offset 180 → **+168.7**（base 23.259 + 168.7 = 192.0°，原 203.3°，RMS 13.31 → 11.93 px）。
   - seat3（拟合 132.0°，现 127.6°，RMS 20.23 → 20.15 px）和 seat4（拟合 187.5/≡-172.5°，现 197.0/≡-163.0°，RMS 10.99 → 10.71 px）改善 <0.3 px 且在标注/子集噪声内，**不改**。
4. 单张参考截图**不能**辨识循环动画的相位：各席留一法（LOO）最优帧跨度和 bootstrap 区间覆盖循环大部分帧；每席 149–151 帧里距最优 RMS <0.5 px 的帧有 28–56 帧。故**不硬编码任何相位**，只记录拟合值与不可辨识依据（原计划的 `SetPosition` 相位接口未使用）。

## 1. 研究区/权威表检索

检索范围与命令（只读）：

```powershell
# luna-plus 参考源码（工程 Saved/AgentScratch 下的原客户端反编译参考副本）
Select-String -Path 'Saved\AgentScratch\lunaref_full\luna-plus-master\[Client]LUNA\CharSelect.cpp','Saved\AgentScratch\lunaref_full\luna-plus-master\[Client]LUNA\Motion.h' -Pattern 'Select|Sel[1-5]|Before|Afterstop|Seat|Position'
# 研究区客户端目录里找相机/站位配置
Get-ChildItem 'C:\Users\tk\Desktop\moxiang-study\client' -Recurse -Include 'camera.cfg','*seat*.ini','*select*.ini' -File
```

观察：
- `CharSelect.cpp` 命中角色列表、按钮、连接/创建/删除角色等 UI 与网络逻辑，没有五席/动作/偏移表。
- `Motion.h` 命中 `Sel1`–`Sel5` 的 `Before/After/Afterstop/Back` 枚举（对应 290/294/298/302/37 等经典动作族），是通用动作族，不含“第 n 席用哪个动作/yaw/位置”的映射。
- 研究区客户端配置文件未找到选角站位/相机配置；已有研究结论（`Docs/CREATION-SCENE-RESEARCH.md`、`Docs/capability-report.md` 及上轮记录）也记录 L_CharSelect 取景与家具来自 `103` 场景，没有官方选角相机/站位表。
- 此结论的证据覆盖：上述参考源码文本与研究区客户端配置目录；盲区：未再逐字节解包全部加密资源，但研究区已有 pak 清单检索记录为零命中。

## 2. 拟合方法（仅在 `Saved/AgentScratch/lxj606_fit/`）

- 姿态数据：原客户端导出 glTF（`Saved/AgentScratch/lxj606_fit/pose_lib.py` 读取客户端的逐帧骨骼/皮肤网格；glTF z 轴为 Z-up，UE local = `(x, y, -z) * 100` cm）。
- 参考相机（与 `LXJ606_pie_overlay.png` 校验）：C=(1920,-1013,420)，水平 FOV 50°，1440×900 图像，PIE 浮窗客户区 1442×908 时 y+24；该模型对桌子/凳子角点与 PIE 截图基本吻合（误差约 10–15 px，部分被人物遮挡的角点不可用）。
- 标注：在参考图上按网格放大逐席标定可见关节（头、肩、肘、腕、骨盆、膝、踝/脚尖；被遮挡或不可见的关节不标）。seat4 之前把掌心标成腕，已修正为腕部。
- 目标：2D 相似对齐（2D 平移 + 统一缩放）后的关节投影 RMS；yaw 1° 网格再 0.5° 细化，帧全扫（m290/w290 149 帧、m294/w294 151 帧、m298/w298 151 帧、m302/w302 151 帧、m037/w037 60 帧）。
- 不确定性：LOO（逐关节留一）与 bootstrap（逐关节重采样）；同时检查不同关节子集下最优 yaw/帧的变化。

脚本：`fit_pose2.py`（修正标注后的主拟合）、`robust_fit.py`（LOO/bootstrap）、`pose_lib.py`、`make_grid.py`、`fit_result2.json`、`fit_robust.json`、`fit_analysis.json`。

## 3. 拟合结果与不确定性

主拟合（`fit_pose2.py`，`fit_result2.json`）：

| 席 | 最优 yaw(°) | 最优帧 | phase | RMS(px) | 拟合 Build/Height/ActorZ |
| --- | --- | --- | --- | --- | --- |
| seat0 | 183.5 | 107 | 0.723 | 6.64 | 0.79 / 1.04 / 94.42 |
| seat1 | 185.0 (≡-175.0) | 117 | 0.780 | 15.44 | 1.05 / 1.02 / 93.73 |
| seat2 | 192.0 | 88 | 0.587 | 11.99 | 1.12 / 1.12 / 97.15 |
| seat3 | 132.0 | 3 | 0.020 | 19.63 | 0.81 / 1.03 / 96.92 |
| seat4（修正腕后） | 187.5 (≡-172.5) | 0 | 0.000 | 10.69 | 1.08 / 1.10 / 115.50 |

稳健分析（`robust_fit.json`，seat4 为修正前的记录，但仍用于相位不可辨识判断）：

| 席 | LOO yaw 范围(°) | LOO frame 范围 | bootstrap yaw(°) | bootstrap frame | RMS<最优+0.5px 帧数/总帧 |
| --- | --- | --- | --- | --- | --- |
| seat0 | 173–188 | 79–106 | 180/184/189 | 79/108/126 | 51/149 |
| seat1 | 183–186 | 116–149 | 183/185/187 | 114/117/143 | 56/151 |
| seat2 | 174–195 | 86–122 | 189/192.5/198 | 86/87/90 | 29/151 |
| seat3 | 122–161 | 0–150 | 123/132/137 | 0/35/150 | 49/151 |
| seat4 | 177–205 | 0–59 | 181/191/203 | 0/0/59 | 28/60 |

子集敏感性（自由相似，摘要）：

- seat3：all yaw132/frame150/rms20.15；去手 yaw159/frame135/rms14.18；躯干+肩 yaw109/rms11.68；仅头+骨盆+脚 yaw173/rms11.13。说明 seat3 的 yaw/相位受手臂模型失配影响很大，不能稳健辨识。
- seat4：all yaw188/frame0/rms10.71；去手 yaw193/frame29/rms7.28；去前臂+手 yaw199/frame29/rms8.07；头+骨盆+脚 yaw176/frame16/rms0（过拟合）。yaw 方向较一致但相位不稳定。
- 相位：各席最优帧相位接近 0 或在整周期内游走，且 LOO 帧区间覆盖大部分循环；单张静态截图无法约束动画时间相位 → **不硬编码相位**。

当前代码 yaw 与拟合 yaw 的 RMS 对照（改前）：

| 席 | 代码改前 yaw(°) | 改前 RMS | 拟合 yaw(°) | 拟合 RMS | 判定 |
| --- | --- | --- | --- | --- | --- |
| seat0 | 174.6 | 10.70 | 184.0/183.5 | 8.73/6.64 | 改 +98.9 |
| seat1 | -157.1 (≡202.9) | 25.71 | 185.0 (≡-175.0) | 15.53 | 改 -7.9 |
| seat2 | 203.3 | 13.31 | 192.0 | 11.93 | 改 +168.7 |
| seat3 | 127.6 | 20.23 | 132.0 | 20.15 | 不改（差 0.08 px） |
| seat4 | 197.0 (≡-163.0) | 10.99 | 187.5 (≡-172.5) | 10.71 | 不改（差 0.28 px） |

## 4. 改动

- `Source/LingXuJie/LXJFrontEndModes.cpp`：仅改 `SELECT_SEAT_SPECS` 的 offset 与注释：seat0 98.9/98.9；seat1 -7.9/-7.9；seat2 168.7/168.7；seat3 271/25、seat4 0/0 保留；未改 clip、站位 XY、Z、相机、名册/存档逻辑。
- `Docs/SKILL-MAP-RECON.md`：同步选角站位 offset/LookAt 说明与 LXJ-606 拟合结论。
- `Docs/tasks/LXJ-606-select-stance-fit.md`、本报告、`Docs/NEXT-SESSION.md` 新节与 `Docs/workflow/current.json`。

## 5. 验证（命令 + 实际输出）

```powershell
# 编译：不能走 Live Coding（实测 patch DLL 加载了，旧 static 表值仍在运行）
& 'C:\Program Files\Git\bin\bash.exe' Tools/build_all.sh --skip-level
# 实际：Result: Succeeded；build exit code: 0；14:23:56 module 更新

# 重启编辑器后载入 L_CharSelect
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Saved/AgentScratch/lxj602_load_select.py
# 实际：load_level L_CharSelect -> True

# PIE（4 人名册备份）后检查
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_char_check.py
# 实际：SELECT_CHAR: PASS seats=4 roster=4 actors=12 names=云娘,甲士,青衫客,陈掌柜 materials=35/35
# seat 0 yaw=-176.5 (≡183.5) w290 z93.05
# seat 1 yaw=-175.0 m294 z93.39
# seat 2 yaw=-168.0 (≡192.0) m298 z93.05
# seat 3 yaw=127.6 m302 z94.48

& 'C:\Program Files\Git\bin\bash.exe' Tools/run_tests.sh
# 实际：completed=24 failed=0；ALL TESTS PASSED (14:30:15)

py Tools/preflight.py
# 实际：见收尾记录
```

- PIE 浮窗截图：`Saved/Screenshots/LXJ601_lxj606_after.png`（`PlayMode_InEditorFloating`，PIE 窗 ref w5，1442×932）。
- 对照拼图：`Saved/Screenshots/LXJ606_cmp_s0..s3.png`（左参考 / 中旧 PIE `LXJ601_608_pie_orient.png` / 新 PIE）。
- 旧 PIE 截图里出现的“4 人名册却有 5 个角色”经本轮复核：那是上一轮（LXJ-605）遗留 PIE 状态/截图差异，本轮 PIE 4 人名册仅 4 个角色（无 seat4），不影响 seat0–3 的验证；seat4 未被本轮改动。

## 6. 盲区与下一步

- 单张截图 + 人工 2D 标注只能约束静态平均姿态；不同角色体型/服装与我们导出骨架的差异导致 RMS 仍有 6–15 px（seat3 约 20 px）。
- 相位不可稳健辨识，未写相位偏移；若未来要帧级还原，需要同一角色的连续多帧参考（视频/连拍）或研究区拿到权威选角配置。
- 本轮仅完成 PIE（4 人名册）验证，未重烤/未验证 Shipping 真实启动器画面（任务卡未要求；改动仅为朝向常量）；`current.json` 的 next_candidates 保留真实 Shipping 复拍、角色装备 MOD 与 5 人截图差异排查。
- 未改 seat3/seat4 的 offset，因为拟合改善在噪声内；未把拟合的 Build/Height/ActorZ 写入代码（不在任务允许范围内）。
