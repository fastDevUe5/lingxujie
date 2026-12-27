# 任务卡：LXJ-602（character）

> owner：`lead`；执行级别：`L2 核心`。
> 状态：`done`；scope：`character`；基线提交：`a5de339`。
> 本卡是合同：结果最多 5 行；完整证据写 `Docs/NEXT-SESSION.md` 与报告路径。

## 唯一目标

修复选角场景多名册角色的坐姿：四张凳位统一使用实测正确的 `SeatedMalem298`/`SeatedFemalew298`，中央过道地席改用盘腿坐地的 `SeatedMalem037`/`SeatedFemalew037`（offset 0、ActorZ 按性别 105/107×HeightScale），并重烤 Shipping，使真实启动器里创建了 5 个角色的选角画面全部正确就座。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` 第 643 节（LXJ-601）
- `Source/LingXuJie/LXJFrontEndModes.cpp`（`SELECT_SEAT_SPECS`、`SelectSeatActorZ`、`SpawnSelectCharacter`）
- `Tools/prepare_seated_anims.py`、`Tools/build_seated_anims.py`、`Tools/check_package_freshness.py`
- `Docs/SKILL-MAP-RECON.md` 名册驱动就座段、`Docs/UE5-Gotchas.md` #167/#168

## 允许修改

- `Source/LingXuJie/LXJFrontEndModes.cpp`（只改 `SELECT_SEAT_SPECS` 与 `SelectSeatActorZ`）
- `Tools/prepare_seated_anims.py`、`Tools/build_seated_anims.py`（clip 列表/EXPECTED）
- `Content/Moxiang/Skeletal/Seated/AnimCN/`（导入的 Seated 动画资产，不入库）
- `Docs/SKILL-MAP-RECON.md`、`Docs/UE5-Gotchas.md`、`Docs/workflow/lessons.json`/`WORKFLOW-CORE.md`（retro 自动写入）、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡
- 重建 `Saved/Package/Shipping`（不入库）；`Saved/AgentScratch/`、`Saved/scratch/` 证据（不入库）

## 禁止

- 不动角色创建/存档/登录流程与名册槽逻辑；不改关卡、相机、窗口布局；不改用户 `%LOCALAPPDATA%\LingXuJie\Saved\SaveGames\LXJCharacters.sav`。
- 不删除/覆盖用户名册存档；`Saved/SaveGames/LXJCharacters.sav` 测试前备份、收尾还原（sha256 1EE285D5…）。
- 不擅自关闭编辑器；重烤 Shipping/commandlet 属合法关闭理由，必须走 `py Tools/editor_restart.py` 记录。
- 不用 `Tools\RunGame.ps1` 做日常验证；不得用骨架指标代替画面确认坐姿。

## 执行步骤

1. 证据：离线侧/正视渲染 `m290/m294/m298/w290/w294/w298` 与 `m037/w037`（新 tracked 导出 `--rig m_body01.mod`/`w_hair01.mod`）——只有 m298/w298 是坐凳靠桌姿态、m037/w037 是盘腿坐地；PIE 实拍复现「5 席仅右下角正确」并确认中央地席需盘腿 clip。
2. `prepare_seated_anims.py` 加 `m037` 到 `MALE_CLIPS`、`w037` 到 `FEMALE_CLIPS`；`build_seated_anims.py` `EXPECTED` 增至 9；`py Tools/prepare_seated_anims.py` → `SEATED_ANIMS: PASS`；编辑器内 `bash Tools/uepy.sh Tools/build_seated_anims.py` → `SEATED_IMPORT: PASS expected=9`。
3. `LXJFrontEndModes.cpp`：4 张凳位改 `SeatedMalem298`/`SeatedFemalew298`（offset 180/180）；seat2 改 `SeatedMalem037`/`SeatedFemalew037`（offset 0/0）；`SelectSeatActorZ(Spec, HeightScale, Sex)` 对 `SeatTopZ<=1` 返回 `(SEX_FEMALE ? 107 : 105) * HeightScale`。关闭编辑器 → `bash Tools/build_all.sh --skip-level` → 重启 → PIE 用 5 人名册验证（男中央与女中央各一次）并 `select_char_check.py`。
4. 关闭编辑器（`py Tools/editor_restart.py --action close --force --reason ...`，当时 60 分钟限流 3 次已达）→ `Tools\Package.ps1 -Config Shipping` → `py Tools/check_package_freshness.py` → `Tools\RunTests.ps1` → `EditorGuard -Action restart` + `SetupLayout.ps1`。
5. 收尾：更新 `Docs/SKILL-MAP-RECON.md`、`Docs/UE5-Gotchas.md` #169、`py Tools/retro.py add`、写卡与 NEXT-SESSION 新节并 `py Tools/handoff.py --spec ...`；关闭测试用 Shipping 进程。

## 验收命令与期望

```bash
py Tools/prepare_seated_anims.py
# SEATED_ANIMS: PASS（m290/m294/m298/m136/m037 + w290/w294/w298/w037）

bash Tools/uepy.sh Tools/build_seated_anims.py
# SEATED_IMPORT: PASS expected=9 missing=[] wrong_skeleton=[]

bash Tools/uepy.sh Tools/select_char_check.py
# 5 人名册（含中央席）：SELECT_CHAR: PASS seats=5 roster=5 actors=15 names=女甲,男乙,男丙,男丁,女戊 materials=40/40

py Tools/check_package_freshness.py
# PACKAGE FRESH ...；INTEGRITY: workspace/launcher/client mandatory labels are not Low (ok)

powershell -ExecutionPolicy Bypass -File Tools\RunTests.ps1
# completed=24 failed=0 / ALL TESTS PASSED
```

真实 Shipping（经启动器登录、用户已有 5 个角色名册）：截图 `Saved/Screenshots/LXJ602_ship_2_later.png`，五席分别就座于左桌、前桌、中央地席（盘腿）、右桌、右后桌。

## 覆盖范围与盲区

- 覆盖：5 个名册槽的座位映射（4 凳位 m298/w298 + 中央地席 m037/w037）；男/女中央席与混合名册的 PIE 画面；`SELECT_CHAR` 检查；真实 Shipping 已有 5 个默认男角色名册的画面。
- 盲区：未在真实 Shipping 里新建女角色验证女性 w298 凳位；未验证 6 人以上/删除/重排名的边界；离线身高缩放只测了默认 1.0 与女中央 1.1；动画中间相位的观感只目视抽查了两张 Shipping 截图。

## 止损

同一问题两轮没有新证据就停止，写卡点报告；不放宽判据、不用骨架指标或单帧代替画面确认。

## 交接

- 完成后写 `Docs/NEXT-SESSION.md` 新节，再 `py Tools/handoff.py --spec Saved/AgentScratch/lxj602_handoff.json`；未提交不算完成。

## 结果（≤5 行）

- 提交：见 `git log`（本卡所在提交）。
- 改动：`Tools/prepare_seated_anims.py` / `Tools/build_seated_anims.py` 增 m037/w037；`LXJFrontEndModes.cpp` 四凳位 m298/w298(+180)、中央地席 m037/w037(offset 0, Z=105/107×H)。
- 验收：`SEATED_IMPORT: PASS expected=9`；PIE `SELECT_CHAR: PASS seats=5 roster=5 actors=15 materials=40/40`（男/女中央各一）；`RunTests` 24/24；`PACKAGE FRESH`；真实 Shipping 5 角色全就座（`LXJ602_ship_2_later.png`）。
- 门禁与教训：`SKILL-MAP-RECON.md` 同步 LXJ-602 规则；`UE5-Gotchas.md` #169；retro L162 enforced measured。
- 证据：`Docs/NEXT-SESSION.md` 新节 / `Saved/Screenshots/LXJ602_*.png` / `Saved/scratch/lxj515/seatcheck`、`floorcheck`。
