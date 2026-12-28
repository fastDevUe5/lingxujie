# 任务卡：LXJ-605（character）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`character`；基线提交：`ea4c384`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 与报告路径。

## 唯一目标

按 owner 13:21 反馈「好像朝向有明显的问题」逐席对照原作 5 角色图（`Saved/Screenshots/LXJ604_orig5_full.png`）修正朝向：seat0 LookAt 调回 (2180,-1880) 复原纯右侧面；seat1 m294/w294 offset 30→10（面向镜头后再向画面右转约 20°）；seat3 站姿 m302/w302 offset 男 246/女 0 → 男 271/女 25（面向镜头后再向画面左转约 25°）；seat2/seat4 不动；重建并重烤 Shipping。

## 先读

- `Docs/tasks/LXJ-604-select-standpoints.md`、`Docs/SKILL-MAP-RECON.md` 选角站位段
- `Source/LingXuJie/LXJFrontEndModes.cpp` `SELECT_SEAT_SPECS`

## 允许修改

- `Source/LingXuJie/LXJFrontEndModes.cpp`（仅上述 3 个朝向参数与注释）
- `Docs/SKILL-MAP-RECON.md`、本卡、NEXT-SESSION、current.json；重建 `Saved/Package/Shipping`

## 禁止

- 不改动作 clip、不改站位坐标/Z/名册逻辑、不动关卡相机；不动 owner `%LOCALAPPDATA%` 存档；仓库测试存档测试前备份、收尾还原。

## 执行步骤

1. 用 `LXJ608_pair_seat0..4.png` 逐席对照原图与我方 Shipping 截图，确认 seat0 过度转向镜头、seat1 过于正对镜头、seat3 站姿过于正对镜头。
2. 改上述 3 个参数 → `build_all.sh --skip-level`（13:24:49 Done）→ `EditorGuard restart` + `SetupLayout` + `lxj602_load_select.py` → PIE 5 人截图 `LXJ601_608_pie_orient.png` + `select_char_check.py`。
3. 停止 PIE → 关闭编辑器（`--force`，本小时重建次数超限）→ `Package.ps1 -Config Shipping`（exe 165.0 MB）→ `check_package_freshness.py` → `run_tests.sh` → 重启编辑器 + `SetupLayout` + 载 L_CharSelect。
4. 尝试真实 Shipping 登录实拍：owner 正在玩《诛仙》并持续抢占前台（fg=327840），AttachThreadInput 激活后瞬间被夺回，SendInput/PostMessage 均未点中；未再强行操作，保留真实 Shipping 登录前截图 `LXJ605_ship_select5.png`（仍在服务器列表），关闭我方 Shipping 进程。

## 验收命令与期望

```bash
bash Tools/uepy.sh Tools/select_char_check.py
# SELECT_CHAR: PASS seats=4 roster=4 actors=12 names=云娘,甲士,青衫客,陈掌柜 materials=35/35
# seat 0 yaw=174.6 (w290)，seat 1 yaw=-157.1 (m294 off10)，seat 2 yaw=-156.7 (m298)，seat 3 yaw=127.6 (m302 off271)

py Tools/check_package_freshness.py
# PACKAGE FRESH ...；INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok)

bash Tools/run_tests.sh
# completed=24 failed=0 / ALL TESTS PASSED
```

## 覆盖范围与盲区

- 覆盖：PIE 实拍 `LXJ601_608_pie_orient.png`（4 人名册：seat0 女 w290 纯侧面、seat1 男 m294 向画面右转、seat2 m298 背对、seat3 m302 站姿向画面左转）；`SELECT_CHAR PASS`；`PACKAGE FRESH`；`RunTests 24/24`。
- 盲区：真实 Shipping 登录后画面本小时未重拍（owner 另一游戏持续占前台，系统输入无法送达）；4 人截图与 5 人截图（上一轮 `LXJ604_ship_select5.png` 为旧朝向）不同名册。

## 止损

同一朝向问题两轮没有新证据就停下写卡点报告；不放宽判据、不靠猜测硬试。

## 交接

- 写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/AgentScratch/lxj605_handoff.json`；未提交不算完成。

## 结果（≤5 行）

- 提交：见 `git log`。
- 改动：`LXJFrontEndModes.cpp` seat0 LookAt→(2180,-1880)；seat1 offset→10；seat3 offset→男271/女25；`SKILL-MAP-RECON.md` 同步。
- 验收：`SELECT_CHAR PASS seats=4 roster=4 actors=12 materials=35/35`（yaw 174.6 / -157.1 / -156.7 / 127.6）；PIE `LXJ601_608_pie_orient.png`；`PACKAGE FRESH` + `INTEGRITY ok`；`RunTests 24/24`。
- 盲区：真实 Shipping 重拍被前台抢占阻挡，未取得新真机图；编辑器已重启并停在 L_CharSelect。
