# 任务卡：LXJ-578（character · 「以此类推……请全面改正」：余下 default_unverified 的 103 arch UV 逐组收口）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`69c69ba`（owner 2026-12-27：「以此类推，我估计这块相关的还有地方也会有类似问题，请全面改正」）。

## 唯一目标

把 LXJ-577 后仍 `default_unverified` 的 12 组逐组实测收口（不许再把「默认 1−v」当已验证）：
`103_daco01, 103_floor00, 103_floor01, 103_light00, 103_pillar00, 103_pillar02, 103_wall01, 103_wall02, 54_nanju_water00, 58_event_wall01, store_02, wall_inn_04`。

- **pillar00 实测**：加进 RAW（raw）→ 重导 pillar00 → build_login → `t8_pillar00_raw.png`：门前的立柱由棕色木柱变成浅米/灰膏状（不像参考 01）→ **raw 是错的，1−v 才对**；回滚 RAW、重导、重建 → `t8_pillar00_back.png` 恢复棕色木柱（参考 01 同）。
  → 登记表 `103_pillar00` → `flip_v` / `verified`（证据：raw 试验反向）。`raw=6 verified=9 default_unverified=11`。
- 全屏 ray（PIE deproject，4410/2=2205 条用时步 32）→ 103.stm（AABB 过滤）：登录视角命中
  `sky 420, house00 409, wall00 356, pillar00 183, pillar01 167, door00 127, bukkung 95, daco00 36, door01 21, store_02 12`。
  **`54_nanju_water00`、`58_event_wall01` 0 命中**（登录相机看不到）；`store_02` 12 个命中像素在 LXJ577 截图是暗灰 (~33..43)（被挡/阴影），
  VCL 预测 flip err 31 vs raw 10 不可靠（both 不匹配）→ 不能凭这个翻它。其余 8 组在 L_CharSelect 区（我们的 CharSelect 画面本身还远未重建完，参考 05 室内），不硬翻。
- 所以：12 组里 1 组证实 flip_v；**11 组仍 default_unverified，明列，不装绿**。

## 允许修改

- `Assets/Map/scene103/103_arch_uv_orientation.json`（pillar00 → flip_v/verified）、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、lessons
- `Saved/scratch/t8_*`、`Saved/Screenshots/LXJ578_*`；重烤 `Saved/Package/Shipping/**`（0d）

## 禁止

- 不凭猜改其余 11 组；不改 NODE_TM/落花/地面/材质；不跳过重烤。

## 执行步骤

1. 认领。
2. pillar00 raw 试验（t8_pillar00_raw）→ 显示变坏 → 回滚 RAW 集合、prepare、重导 pillar00、build_login → t8_pillar00_back。
3. 全屏 ray 扫描 t8_rays/t8_scan → 看剩余组在登录视角是否可见 → 记结论。
4. 登记表 pillar00 → verified；audit → PASS (raw=6; verified=9; default_unverified=11)。
5. 0d 重烤（因 pillar00 重导 mtime 变新）→ restart → controls → 真启动截图 → 关 → restore → 教训+handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py                                        # PREFLIGHT: ready
py Tools/audit_arch_uv.py                                    # ARCH_UV_ORIENTATION: PASS (20/20 recorded; raw=6; verified=9; default_unverified=11)
py Tools/prepare_creation_scene103_arch.py --check
py Tools/check_package_freshness.py                          # PACKAGE FRESH
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py   # LOGIN_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py  # SELECT_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py # CHARMAKE_SCENE: PASS failures=0
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh                          # RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：pillar00 raw vs 1−v 显观对照；全屏 ray 的 slug 命中统计（确定哪些组在登录视角可见）；登记表/门禁。
- 盲区：11 组 default_unverified 仍未逐组证（登录视角不可见或在 CharSelect 未完成区）；落花/地面/色调未动。

## 止损

两轮无新证据停；改坏回滚 `69c69ba`。

## 交接

- `Docs/NEXT-SESSION.md` 新节 + `py Tools/handoff.py --spec Saved/scratch/lxj578/handoff_spec.json`。

## 结果（≤5 行）

- 提交：`489f418`（pillar00 → flip_v verified）；验收：`audit_arch_uv PASS (20/20; raw=6; verified=9; default_unverified=11)`、prepare --check PASS、三 check PASS、`log_scan 0`、`PREFLIGHT: ready`、`PACKAGE FRESH`。
- pillar00 实测：raw 会把门柱变浅膏（错，t8_pillar00_raw）→ 回滚 1−v 恢复棕色木柱（t8_pillar00_back）→ verified/flip_v。
- 全屏 ray：登录视角无 54_nanju_water00 / 58_event_wall01 命中；store_02 12 命中被挡/暗；其余 8 组在未重建完的 CharSelect 区 → 不硬翻，11 组仍 default_unverified 明列。
- 重烤 Shipping 02:24:07 (0/0) + 真启动 `LXJ578_shipping_login_fixed.png`；仍未做：11 组未验、落花、地面、色调。
- 完整证据：`Docs/NEXT-SESSION.md` 第 620 节 / `Saved/Screenshots/LXJ578_*` / `Saved/scratch/t8_*`。
