# 任务卡：LXJ-573（character · 同类漏网：login_tree00 6 个枝条 piece + 2 匹马的马货物料 add 仍被 needs_chunk_transform 误乘 NODE_TM）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`36b8789`（owner 2026-12-27 00:06：「嗯，灯笼好像正常了，但其它很多地方还不对，看是否是类似的问题」）。

## 唯一目标

同 LXJ-570 一类：图省事只剩 light00 用「raw 质心≈node_matrix 世界平移 <50cm」判 raw≠local；但那只是巧合判据（灯笼质心恰好在 bone 原点附近）。审计 `prepare_103_prop_anim` 的 7 个 animated prop：
- `login_tree00` 6 个 piece（Object16 94v、tree04 16v、Object18 16v、tree01 44v、Mesh01 20v、tree07 24v）`needs_chunk_transform=True` → 被再乘 node_tm；它们 raw 质心在 500–1000cm（世界），afterTM 掉到 y≈−50..1178 等地（`t3_transform_audit.py`）。
- `20_horse_01`、`20_horse_02` 的 add mesh（240v/212v）同样被乘：rawC≈(12,113,10)/(9,113,10)（在马背上）→ afterTM (82,116,74)/(79,115,67)（跑偏）。
→ 全部 animated prop 的 raw 顶点本来就已在模型空间：`prepare_103_prop_anim.build_model` 不再对这些 rigid piece 调 `transform_points/node_tm`。重生成 tree/horse glTF、重导 3 个 SK+Anim、重建三图、重烤 Shipping、真启动截图对照参考 01：树不再缺枝乱枝、马背货物不再散开；同时再对照找出还有没有其它「很多地方」。

## 先读

- `Docs/workflow/current.json`、`Docs/NEXT-SESSION.md` §613/§614
- `Tools/prepare_103_prop_anim.py`（chunk NODE_TM/verify/geometry）
- 证据：`Saved/scratch/t3_transform_audit.py`、`t3_cur_horse_tight.png` vs `t3_ref_horse.png`、`t3_cur_topleft.png` vs `t3_ref_topleft.png`

## 允许修改

- `Tools/prepare_103_prop_anim.py`（chunk NODE_TM 判定/verify）
- `Saved/CharMakePropAnim/**`（重生成，不入库）、`Saved/scratch/t3_*`、`Saved/Screenshots/LXJ573_*`
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、lessons
- 重烤 `Saved/Package/Shipping/**`（按 AGENTS 0d 流程）

## 禁止

- 不改 103 arch 的 UV/VCL/材质/LXJ-570/571/572 的结论；不动 UI/相机/启动器；不猜改其它组。
- 不在 GUI 批量保存；>12 资产走官方 commandlet；不绕过 editor_restart.py / EditorGuard 重启流程。
- 不在没真启动 Shipping 截图前说「启动器好了」。

## 执行步骤

1. 认领（卡 + current.json in_progress + commit）。
2. `prepare_103_prop_anim.py`：对 animated prop 的 rigid piece 一律跳过 chunk NODE_TM（证据：raw 已在模型空间，见 `t3_transform_audit.py`）；`verify_bind_geometry` 的 static 参照对 7 个模型都按 `__NO_TM__` 跳过（同一 heuristic 误判）；`--verify` PASS，且只有 `login_tree00`/`20_horse_01`/`20_horse_02` 的 gltf 变。
3. 编辑器内删旧 `login_tree00`/`20_horse_01`/`20_horse_02` 的 skeletal assets（≤12 pilot）→ `build_login_scene.py` 重导 → `build_select_scene.py` → L_CharMake builder → 三 check PASS。
4. 干净截屏对照参考 01：树/马/其它；若还有明显不对，照证据继续定位（同一类优先）。
5. 重烤 Shipping（0d：editor_restart close → Package.ps1 -Config Shipping → EditorGuard restart → SetupLayout → L_CharSelect → checks → 真启动 Shipping 截图）→ `check_package_freshness FRESH`；`log_scan 0`、`preflight ready`。
6. 教训 + 文档 + handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py                                        # PREFLIGHT: ready
py Tools/prepare_103_prop_anim.py --verify                   # PROP_ANIM: PASS models=7 animated=11 static=25
py Tools/check_package_freshness.py                          # PACKAGE FRESH
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py   # LOGIN_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py  # SELECT_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py  # CHARMAKE_SCENE: PASS failures=0
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh                          # RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：7 个 animated prop 的 chunk transform 全表；改后干净视口/Shipping 真启动截图对照参考 01 的树/马。
- 盲区：材质旧管线、其它 16 组 arch UV、VL 光照、相机拟合未做。

## 止损

同一问题两轮无新证据就停；改坏回滚 `36b8789`（或最近提交）。

## 交接

- `Docs/NEXT-SESSION.md` 新节 + `py Tools/handoff.py --spec Saved/scratch/lxj573/handoff_spec.json`；收尾 `log_scan`/`preflight`/`audit_tooling`。

## 结果（≤5 行）

- 提交：`e7009a0`；验收：`prepare --verify PASS`、三 check PASS、`log_scan RESULT: 0`、`PREFLIGHT: ready`、`PACKAGE FRESH`。
- 同类漏网：login_tree00 6 片枝/花 + 两匹马 cargo add 仍被 needs_chunk_transform 误乘 NODE_TM；改 animated prop 的 rigid piece 一律不乘（raw 本来就在模型空间）→ 重导 3 SK+Anim、三图重建、重烤 Shipping 00:17:15。
- 真启动 Shipping 截图 `LXJ573_shipping_login_fixed.png`：两匹马背影+cargo 完整、树 6 片回位；灯笼/字保持正向。
- 仍未做：天幕左右灰带（sky quad 盖不住 FOV70）、旧受光材质/偏亮、其余 16 组 arch UV 未逐组对照。
- 完整证据：`Docs/NEXT-SESSION.md` 第 615 节 / `Saved/Screenshots/LXJ573_*`。
