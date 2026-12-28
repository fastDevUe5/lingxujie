# 任务卡：LXJ-606（character）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`character`；基线提交：`7272dfd`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 与新报告 `Docs/reports/LXJ-606-select-stance-fit.md`。

## 唯一目标

接续 LXJ-605：先确认研究区没有墨香官方客户端的选角/站位动作表或站位配置（有则按权威表，不再拟合）；确认无权威表后，把 `Saved/Screenshots/LXJ604_orig5_full.png` 的五个选角角色与客户端导出的姿势骨架做数值拟合（逐席 yaw + 动画相位 frame），量化置信区间，并按有统计支持的拟合结果修正 `SELECT_SEAT_SPECS` 朝向偏移；相位若不能从单帧稳健辨识，只记录拟合值与置信区间，不把弱证据硬编码成结论。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 647 节、本卡
- `Source/LingXuJie/LXJFrontEndModes.cpp`（`SELECT_SEAT_SPECS`、`SelectSeatActorZ`、`SpawnSelectCharacter`）
- `Docs/SKILL-MAP-RECON.md` 选角站位段
- 研究区 `C:\Users\tk\Desktop\moxiang-study`（只读；结论引用到报告）

## 允许修改

- `Source/LingXuJie/LXJFrontEndModes.cpp`：仅 `SELECT_SEAT_SPECS` 的朝向偏移与相关注释（不改 clip、站位、Z、名册逻辑）
- `Docs/SKILL-MAP-RECON.md`、`Docs/tasks/LXJ-606-select-stance-fit.md`、`Docs/reports/LXJ-606-select-stance-fit.md`
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`
- 临时拟合/验证脚本放 `Saved/AgentScratch/lxj606_fit/`（不入库）
- 必要时重烤 `Saved/Package/Shipping`（仅在需要 Shipping 验证时）

## 禁止

- 不改动作 clip、站位 XY、`SelectSeatActorZ`、相机/FOV、名册/存档逻辑
- 不目测硬猜相位；不把 bootstrap/留一法无法区分的相位当定论硬编码
- 不动 owner 存档与 `%LOCALAPPDATA%`；不用 `Tools/RunGame.ps1` 做日常验证
- 不改编辑器/内容浏览器窗口布局；不在未取得证据前宣称 Shipping 已验证

## 执行步骤

1. 研究区检索：luna-plus`lunaref` 的 `CharSelect.cpp` / `Motion.h` / 全量 LUA 与 pak 清单，确认是否存在选角五席的官方动作表或站位配置；把检索范围、命中与反证写入报告。
2. 在 `Saved/AgentScratch/lxj606_fit/` 建离线拟合管线：客户端 glTF 逐帧骨架 → 参考相机投影 → 与参考截图上手工标注的 2D 关节做 2D 相似/引擎缩放模型拟合；用 `LXJ601_608_pie_orient.png` 的已登录 yaw 自校验投影约定。
3. 对 seat0..4 分别拟合 yaw 与 frame（Yaw 网格 1°、帧全扫），跑 bootstrap 与留一法，记录每组最优值、RMS、置信区间；判定哪些席位的 yaw/相位有统计支持。
4. 按证据更新 `SELECT_SEAT_SPECS` 的朝向偏移（仅证据支持者），同步注释与技能文档；不硬编码无支持的相位。
5. 编译（优先 Live Coding；类布局不变）→ PIE/`select_char_check.py` 验证 → 截图对照 → 跑 `run_tests.sh`。
6. 写报告与 `Docs/NEXT-SESSION.md` 新节，更新 `current.json`，用 `handoff.py` 收尾并提交。

## 验收命令与期望

```bash
# 1) 研究区权威表检索：报告内有可复现的检索命令与结论（零命中/不完整）
Select-String -Path 'Saved\AgentScratch\lxj606_fit\fit_result.json' -Pattern 'yaw'

# 2) 离线拟合复现
py Saved\AgentScratch\lxj606_fit\fit_pose2.py
# 期望：逐席打印 yaw/frame/phase/rms；数值与报告一致

py Saved\AgentScratch\lxj606_fit\robust_fit.py
# 期望：逐席 LOO 与 bootstrap 置信区间

# 3) 工程验证
bash Tools/uepy.sh Tools/select_char_check.py
# SELECT_CHAR: PASS seats=4 roster=4 actors=12 ...
# seat 0 yaw≈183.5，seat 1 yaw≈-175.0，seat 2 yaw≈192.0，seat 3 yaw=127.6，seat 4 yaw=-163.0

bash Tools/run_tests.sh
# completed=24 failed=0 / ALL TESTS PASSED

py Tools/preflight.py
# PREFLIGHT: ready
```

## 覆盖范围与盲区

- 覆盖：研究区检索范围（luna-plus + pak 清单/脚本文本）；参考截图 1440×924 上五席手工关节标注的数值拟合；bootstrap/留一法不确定性；PIE 4 人名册抽检。
- 盲区：单张参考截图只能约束静态构型，不能约束连续动作的时间相位；参考角色装备/体型与我们名册不同，2D 关节中心存在人工标注误差；真实 Shipping 画面未在本次必验范围（若重烤则另记新鲜度）。
- 结论必须写清：哪些席位改了多少、哪些不改（因为拟合差在噪声内）、相位不可硬编码的量化依据。

## 止损

同一席位两次拟合不稳定（LOO 或 bootstrap 结论翻转）就只报告区间、不改代码；不继续堆参数/目测调参。拟合脚本不进入 `Tools/`，临时文件只在 `Saved/AgentScratch/lxj606_fit/`。

## 交接

- 写 `Docs/NEXT-SESSION.md` 新节、报告文件与 `Docs/workflow/current.json`，用 `py Tools/handoff.py --spec Saved/AgentScratch/lxj606_handoff.json` 提交指针；工作提交先完成。

## 结果（≤5 行）

- 研究区确认无官方选角/站位动作表或配置（CharSelect.cpp 仅 UI/网络，Motion.h 只有通用 Sel 动作族）；报告列出检索命令与盲区。
- 数值拟合 seat0 183.5°/seat1 -175.0°/seat2 192.0° 有支持，offset 改为 98.9/-7.9/168.7；seat3/4 改善 <0.3 px 保留不动。
- 相位不可从单帧稳健辨识（LOO/bootstrap 覆盖大部分循环），只报告拟合值，不硬编码。
- 验证：build_all --skip-level 成功；PIE select_char_check 新 yaw 生效（4 人名册）；PIE 截图 LXJ601_lxj606_after.png；run_tests 24/24；完整证据见 NEXT-SESSION 第 648 节与报告。
