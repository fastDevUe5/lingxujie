# 任务卡：LXJ-604（character）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`character`；基线提交：`62cf01a`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 与报告路径。

## 唯一目标

按 owner 给出的原作 5 角色截图（m03082：「左1左2的明显不对，最右边的更不对，都没凳子他是怎么能坐的」）修正选角 5 个站位的顺序/动作/朝向：seat0 左桌远凳 m290/w290(+90, LookAt 2120,-1750)、seat1 左桌近凳 m294/w294(+30, 面向相机)、seat2 右桌近凳 m298/w298(+180)、seat3 大柱前站姿 m302/w302（男+246/女0, bFaceCamera, bStanding, (2322,-1554), Z 男94.1/女95.9×H）、seat4 中央地席 m037/w037(0, 面向相机)；重烤 Shipping 并在真实启动器里用 owner 5 个男角色实拍五席。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 645 节（LXJ-603）
- `Source/LingXuJie/LXJFrontEndModes.cpp`（`FSelectSeatSpec` / `SELECT_SEAT_SPECS` / `SelectSeatActorZ` / `SpawnSelectCharacter`）
- `Docs/reference/login_flow/05_char_select.png`、`06_char_select_selected.png`；owner 原图已存 `Saved/Screenshots/LXJ604_orig5_full.png`
- `Docs/SKILL-MAP-RECON.md` 选角站位段、`Docs/UE5-Gotchas.md` #169/#170

## 允许修改

- `Source/LingXuJie/LXJFrontEndModes.cpp`（`SELECT_SEAT_SPECS` 顺序/条目、`SelectSeatActorZ` 的 bStanding 高度）
- 文档 / 本卡 / NEXT-SESSION / current.json / `Docs/SKILL-MAP-RECON.md`；重建 `Saved/Package/Shipping`（不入库）

## 禁止

- 不动角色创建/存档/登录流程与名册槽逻辑；不改关卡、相机、窗口布局；不动 owner `%LOCALAPPDATA%\LingXuJie\Saved\SaveGames\LXJCharacters.sav`。
- 仓库 `Saved/SaveGames/LXJCharacters.sav` 测试前备份并收尾还原（本次备份 `Saved/AgentScratch/lxj604_save_backup.sav`，已还原为 3454 B / 2026-12-27 21:39:19）。
- 不擅自关闭编辑器；重烤 Shipping 属合法关闭理由，仍走 `py Tools/editor_restart.py`（本次因 12:07–13:11 连续重建超过 1 小时 3 次限额，用 `--force` 并写明理由）。
- 不只用骨架指标判断姿态，必须离线渲染/PIE/真机实拍。

## 执行步骤

1. 研究区核对：`Snowbases/luna-plus` `Motion.h` 的 Sel1..Sel5 Before/After/Afterstop/Back 家族（290/294/298/302 + 37/42/2/40）证明 5 个 standpoint 各有独立动作；离线渲染全套 `all_male/all_female` 确认 m302/w302 是抱胸站姿（脚底 root 下 94.1/95.9 cm），m290/m294/m298 三凳位坐姿，m037/w037 盘腿地席。
2. 改 `SELECT_SEAT_SPECS` 顺序为 compact 名册 → 五站位 [左远凳 m290、左近凳 m294(bFaceCamera)、右近凳 m298、柱前站 m302(bFaceCamera,bStanding)]、[中央地席 m037]；`SelectSeatActorZ` bStanding 返回男 94.1 / 女 95.9 × HeightScale。
3. 关闭编辑器 → `build_all.sh --skip-level` → 重启 + `SetupLayout` + 载 L_CharSelect → PIE 5 个默认男角色实拍 + `select_char_check.py`。
4. 关闭编辑器 → `Tools\Package.ps1 -Config Shipping` → `check_package_freshness.py` → 重启编辑器 + `SetupLayout` + 载 L_CharSelect。
5. 启动真实 Shipping（经 launcher）用 owner 5 个默认男角色实拍选角五席；关闭测试进程、还原仓库测试存档；更新文档/卡并 handoff。

## 验收命令与期望

```bash
bash Tools/uepy.sh Tools/select_char_check.py
# SELECT_CHAR: PASS seats=5 roster=5 actors=15 ... materials=50/50
# INFO seat 0 clip=SeatedMalem290 ... seat 1 m294 ... seat 2 m298 ... seat 3 m302 at z=94.10 yaw=102.6 ... seat 4 m037 at z=105.00

py Tools/check_package_freshness.py
# PACKAGE FRESH ...；INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok)

bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading
```

真实 Shipping 截图 `Saved/Screenshots/LXJ604_ship_select5.png`：左远男坐左桌伸臂搭桌、左近男面朝镜头双臂外张、中间男盘腿、右近男背对镜头搭桌、右侧柱前男站立抱胸低头。

## 覆盖范围与盲区

- 覆盖：PIE 5 个默认男角色（试一..试五）实拍 `LXJ601_607_pie_males5.png` + `SELECT_CHAR PASS`；真实 Shipping 里 owner 5 个默认男角色实拍 `LXJ604_ship_select5.png`；`PACKAGE FRESH` + `INTEGRITY ok`；`log_scan RESULT 0`；`audit_data matches`；`harvest_skill up to date`。
- 盲区：尚未逐席实拍 5 种性别组合（本次只验默认男）；动作循环相位未逐帧核对；seat0 的 m290 仍比原作黄衣女略前倾，靠朝向调整贴近（若 owner 仍不接受需再提供参考）。audit_tooling 因 1 小时内 5 次编辑器重启（重建所迫）报 workflow 1 problem。

## 止损

同一问题两轮没有新证据就停止并写卡点报告；不放宽判据。

## 交接

- 完成后写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/AgentScratch/lxj604_handoff.json`；未提交不算完成。

## 结果（≤5 行）

- 提交：见 `git log`（本卡所在提交）。
- 改动：`LXJFrontEndModes.cpp` 重排 `SELECT_SEAT_SPECS` 为 [m290 左远凳、m294 左近凳 bFaceCamera、m298 右近凳、m302 柱前站 bStanding bFaceCamera、m037 中央地席]；`SelectSeatActorZ` 增 bStanding 高度男 94.1/女 95.9；`Docs/SKILL-MAP-RECON.md` 同步。
- 验收：PIE `LXJ601_607_pie_males5.png` + `SELECT_CHAR: PASS seats=5 roster=5 actors=15 materials=50/50`；真机 Shipping `LXJ604_ship_select5.png`；`PACKAGE FRESH` + `INTEGRITY ok`；`log_scan RESULT 0`。
- 盲区：未逐席测 5 种性别组合；`audit_tooling` 因 1 小时 5 次重启（为重建所迫）报 workflow 1 problem。
- 证据：`Docs/NEXT-SESSION.md` 第 646 节 / `Saved/Screenshots/LXJ604_orig5_full.png`、`LXJ601_607_pie_males5.png`、`LXJ604_ship_select5.png`。
