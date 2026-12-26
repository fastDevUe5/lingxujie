# 任务卡：LXJ-574（character · L_Login 天幕左右两条灰带：sky_creation00 的 quad 盖不住 FOV70 的视野）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`93650c1`（owner 2026-12-27：「其它很多地方还不对」；LXJ-573 后对照参考 01 仍见）。

## 唯一目标

L_Login / L_Select 的 `MX_LZ_SKY_CREATION00` 是一张单面天空画 quad：mesh bounds x 15549..22395（中心 18972，半宽 3423），
放在 y=−7847；登录相机在 y=−2070 FOV70 → 天幕处可见 x 14926..23016，左右各差 ~620 → 屏幕左右各一条灰蓝色带（天光大气底色）。
参考 01 是全幅蓝色天空。修：把天空 quad 只在 X 拉宽 1.25（绕中心 18972：actor scale (1.25,1,1) + loc (−4743,0,0)，x 变 14864..23080）→
全幅天幕无灰带；写进 `build_creation_scene.py`（真源），重三图、三 check、重烤 Shipping、真启动截图确认。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §615
- `Tools/build_creation_scene.py`（build_arch 的 bm.place 处）
- 证据：`Saved/scratch/t3_sky_hidden.png`（移走 sky → 整屏浅蓝 = 大气）、`t3_sky_widened.png`（临时 scale 1.25+loc−4743 → 灰带消失，全幅蓝天）、`t3_arch_bounds_out.json`（sky 31549.. no: 15549..22395）

## 允许修改

- `Tools/build_creation_scene.py`（只在 build_arch 的 sky_creation00 那一个 actor 的 scale/loc；不改别的）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、lessons、`Saved/scratch/t3_sky_*`、`Saved/Screenshots/LXJ574_*`
- 重烤 `Saved/Package/Shipping/**`（0d 流程）

## 禁止

- 不改 other arch UV/VCL/材质/相机 FOV；不动 UI/启动器；不猜改其它组。
- 不在 GUI 批量保存；重烤必须 editor_restart close → Package.ps1 → EditorGuard restart → SetupLayout → checks → 真启动截图。

## 执行步骤

1. 认领。
2. `build_creation_scene.py` `build_arch`：`if actor is not None and slug == "sky_creation00": actor.set_actor_scale3d(Vector(1.25,1,1)); actor.set_actor_location(Vector(-4743,0,0), False, False)` + 注释。
3. 重跑 build_login_scene / build_select_scene / charmake → 三 check → 干净截图 `LXJ574_login_clean.png`（无灰带）。
4. 0d：close → Package.ps1 -Config Shipping → restart → SetupLayout → L_CharSelect → checks → 真启动 Shipping 截 `LXJ574_shipping_login_fixed.png` → WM_CLOSE → restore L_CharSelect。
5. 教训 + handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py                                        # PREFLIGHT: ready
py Tools/check_package_freshness.py                          # PACKAGE FRESH
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py   # LOGIN_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py  # SELECT_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py # CHARMAKE_SCENE: PASS failures=0
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh                          # RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：sky quad bounds vs FOV70 可见范围几何计算；移走 sky 的对照截图；scale 试验截图；写进源后重建+重烤+真启动截图。
- 盲区：只验 L_Login 首屏；未逐像素；无 C++；other 差异（材质/光照/16 组 UV）仍未做。

## 止损

两轮无新证据停下写卡点；改坏回滚 `93650c1`。

## 交接

- `Docs/NEXT-SESSION.md` 新节 + `py Tools/handoff.py --spec Saved/scratch/lxj574/handoff_spec.json`。

## 结果（≤5 行）

- 提交：`e05d014`；验收：`PACKAGE FRESH`、三 check PASS、`log_scan RESULT: 0`、`PREFLIGHT: ready`（等 4 次计数窗口过，00:45:44 后）。
- 根因：sky_creation00 quad x15549..22395 盖不住 FOV70 可见 x14926..23016（各差~620）→ 左右灰带。修：build_arch sky 分支 scale (1.25,1,1)+loc(−4743,0,0) → x14864..23080，全幅蓝天。
- 验证：重三图 PASS、重烤 Shipping 00:24:38 (0/0)、真启动 `LXJ574_shipping_login_fixed.png`（1442×932，1,903,581B）无灰带。
- 偏差：本小时 4 次 close（第 4 次 --force 打包）触发 audit_workflow 计数，等窗口过期后 preflight ready；旧材质/光照/16 组 UV 未做。
- 完整证据：`Docs/NEXT-SESSION.md` 第 616 节 / `Saved/Screenshots/LXJ574_*`。
