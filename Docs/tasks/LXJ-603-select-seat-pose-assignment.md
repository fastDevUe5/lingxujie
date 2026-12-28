# 任务卡：LXJ-603（character）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`character`；基线提交：`f5d8bfd`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 与报告路径。

## 唯一目标

按 owner 第二轮反馈（「中间，坐着这个和右下角正确，其它都不对」）逐席分配选角场景的坐姿：seat0 用 m290/w290（offset +90，LookAt 指向沿桌长轴东侧）、seat1 用 m294/w294（+30）、seat2 中央地席 m037/w037（0，Z=男 105 / 女 107×H）、seat3 用 m298/w298（+180）、seat4 背右凳用 m290/w290（+90）；重烤 Shipping 并在真实启动器验证用户 5 个角色的画面。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 644 节（LXJ-602）
- `Source/LingXuJie/LXJFrontEndModes.cpp`（`FSelectSeatSpec` / `SELECT_SEAT_SPECS` / `SelectSeatActorZ` / `SpawnSelectCharacter`）
- `Tools/prepare_seated_anims.py`、`Tools/build_seated_anims.py`、`Tools/check_package_freshness.py`
- `Docs/reference/login_flow/05_char_select.png`、`06_char_select_selected.png`
- `Docs/SKILL-MAP-RECON.md` 名册驱动就座段、`Docs/UE5-Gotchas.md` #169/#170

## 允许修改

- `Source/LingXuJie/LXJFrontEndModes.cpp`（座位表与 `SelectSeatActorZ`）
- `Tools/prepare_seated_anims.py`、`Tools/build_seated_anims.py`（clip 列表/EXPECTED，含 m288/w288/m302/w302 供核对）
- `Content/Moxiang/Skeletal/Seated/AnimCN/`（导入的 Seated 动画资产，不入库）
- 文档 / retro / 本卡 / NEXT-SESSION / current.json；重建 `Saved/Package/Shipping`（不入库）

## 禁止

- 不动角色创建/存档/登录流程与名册槽逻辑；不改关卡、相机、窗口布局；不动用户 `%LOCALAPPDATA%\LingXuJie\Saved\SaveGames\LXJCharacters.sav`。
- `Saved/SaveGames/LXJCharacters.sav` 测试前备份（`Saved/AgentScratch/lxj603_LXJCharacters.sav.bak` 3454 B），收尾还原。
- 不擅自关闭编辑器；重烤 Shipping/commandlet 属合法关闭理由，必须走 `py Tools/editor_restart.py` 记录。
- 不用 `Tools\RunGame.ps1` 做日常验证；不得只用骨架指标判断坐姿，必须离线渲染/PIE/真机实拍。

## 执行步骤

1. 研究区与参考核对：GitHub `Snowbases/luna-plus` 的 `CharSelect.cpp` 默认全体播 `Motion_SelBefore`（121），无逐席动作逻辑；CN2025 数字库里坐凳稳态循环只有 m290/m294/m298（5.03 s），m037/w037 盘腿，m302/w302 是站姿，m288/w288 pelvis 在 root 上方 1.2 m、m292/w292 约 0.5 m，均不能套坐凳 Z。
2. `prepare_seated_anims.py` 增 m288/w288/m302/w302（7 男 6 女 = 13 条），`build_seated_anims.py` EXPECTED 13 → `SEATED_ANIMS: PASS`、`SEATED_IMPORT: PASS expected=13`。
3. 改 `SELECT_SEAT_SPECS` 与 seat0 LookAt，关闭编辑器磁盘重建（`build_all.sh --skip-level`），重启 + `SetupLayout`，PIE 混合名册截图 + `select_char_check.py`。
4. 关闭编辑器 → `Tools\Package.ps1 -Config Shipping` → `check_package_freshness.py` → `run_tests.sh` → 重启编辑器 + `SetupLayout` + 载 L_CharSelect。
5. 启动真实 Shipping 启动器（经 launcher）登录到选角：用户 5 个默认蓝袍男角色五席姿态截图；关闭测试进程、还原仓库测试存档；更新文档/retro/卡并 handoff。

## 验收命令与期望

```bash
py Tools/prepare_seated_anims.py
# SEATED_ANIMS: PASS

bash Tools/uepy.sh Tools/build_seated_anims.py
# SEATED_IMPORT: PASS expected=13 missing=[] wrong_skeleton=[]

bash Tools/uepy.sh Tools/select_char_check.py
# SELECT_CHAR: PASS seats=5 roster=5 actors=15 names=女甲,男乙,男丙,男丁,女戊 materials=40/40

py Tools/check_package_freshness.py
# PACKAGE FRESH ...；INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok)

bash Tools/run_tests.sh
# completed=24 failed=0 / ALL TESTS PASSED

bash Tools/log_scan.sh
# RESULT: 0 problem(s) worth reading
```

真实 Shipping（经启动器、用户已有 5 个角色名册）：截图 `Saved/Screenshots/LXJ603_ship_select5.png`，五席分配与参考 05/06 对应。

## 覆盖范围与盲区

- 覆盖：PIE 混合 5 人（女甲/男乙/男丙/男丁/女戊）与真实 Shipping 用户 5 个默认男角色；`SELECT_CHAR` 检查；`PACKAGE FRESH` + 完整性；`RunTests` 24/24。
- 盲区：seat4（参考第 4 行为空位）无直接参考画面，取 m290/w290 直立搭桌坐姿，未经 owner 目视确认；尚未在真实 Shipping 里逐席测 5 种性别组合；动画循环相位未逐帧核对。

## 止损

同一问题两轮没有新证据就停止，写卡点报告；不放宽判据、不用骨架指标或单帧代替画面确认。

## 交接

- 完成后写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/AgentScratch/lxj603_handoff.json`；未提交不算完成。

## 结果（≤5 行）

- 提交：见 `git log`（本卡所在提交）。
- 改动：`LXJFrontEndModes.cpp` 逐席姿态（seat0 m290/w290@90 + LookAt(2180,-1880)、seat1 m294/w294@30、seat2 m037/w037@0 Z=105/107×H、seat3 m298/w298@180、seat4 m290/w290@90）；脚本增 m288/w288/m302/w302（13 条）。
- 验收：`SEATED_IMPORT PASS expected=13`；`SELECT_CHAR PASS seats=5 roster=5 actors=15 materials=40/40`；`RunTests` 24/24；`PACKAGE FRESH` + `INTEGRITY ok`；真实 Shipping 5 角色五席截图 `LXJ603_ship_select5.png`。
- 门禁与教训：`SKILL-MAP-RECON.md` 同步 LXJ-603 规则；`UE5-Gotchas.md` #170；retro L163 documented（m288/m302 根偏移与逐席姿态）。
- 证据：`Docs/NEXT-SESSION.md` 新节 / `Saved/Screenshots/LXJ601_603_seats5_final.png`、`LXJ603_ship_select5.png`。
