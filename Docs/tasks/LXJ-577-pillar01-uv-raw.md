# 任务卡：LXJ-577（character · 门的左右两边贴图放倒 + 最上下两块没对齐 = `103_pillar01` 仍 V 倒）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`in_progress`。
> scope：`character`；基线提交：`0ad09ce`（owner 2026-12-27 03:00 前：「门的左右两边明显贴图放倒了，这非常明显，还有最上下两块的纹理没对齐……老问题了」）。

## 唯一目标

`103_pillar01`（门两侧/门框的抱柱、雀替、柱头雕饰那一组，114 个 ray 命中）仍是 `default_unverified` 的 `1−v`：
柱头金色/暗纹雕饰是倒的（`t7_before_p01.png`），`RAW_UV_SLUGS` 加 `103_pillar01` 后（`t7_after_p01.png`）：
柱头符纹回到上方（与参考 01 的柱头暗纹一致）、上下装饰对位。→ 重导/三图重建/三 check/重烤 Shipping/真启动截图。

## 执行步骤

1. 认领（`current.json` in_progress、本卡）。
2. `RAW_UV_SLUGS` 加 `103_pillar01`；注释/docstring/manifest 同步；prepare → 只 `103_pillar01.gltf` 变；`--check` PASS。
3. 编辑器内 `--reimport-arch 103_pillar01` → build_login → 干净截图 `t7_pillar01_raw.png`（柱头符纹回上方）→ build_select / charmake → 三 check PASS。
4. 0d：close → Package.ps1 -Config Shipping → restart → SetupLayout → L_CharSelect → 三 check → 真启动 Shipping 截图 `LXJ577_shipping_login_fixed.png` → WM_CLOSE → restore。
5. 登记表更新（raw=6、verified=8、default_unverified=12）、lesson、handoff。

## 允许修改

- `Tools/prepare_creation_scene103_arch.py`、`bukkung_01`之外只有 `103_pillar01.gltf` / `103_arch_colors.json`
- `Assets/Map/scene103/103_arch_uv_orientation.json`（103_pillar01 → raw/verified；default_unverified 13→12）
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、lessons、`Saved/scratch/t7_*`、`Saved/Screenshots/LXJ577_*`
- 重烤 `Saved/Package/Shipping/**`（0d）

## 禁止 / 不做

- 不猜改其它未验组（pillar00、pillar02 等仍 default_unverified）；不改 NODE_TM/天幕/材质/落花（另案）。

## 验收命令与期望

```powershell
py Tools/preflight.py
py Tools/audit_arch_uv.py            # ARCH_UV_ORIENTATION: PASS (20/20 recorded; raw=6; verified=8; default_unverified=12)
py Tools/prepare_creation_scene103_arch.py --check
py Tools/check_package_freshness.py  # PACKAGE FRESH
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py   # LOGIN_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py  # SELECT_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py # CHARMAKE_SCENE: PASS failures=0
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh                          # RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：pillar01 raw vs 1−v 显观对照（柱头纹）；三图 check；重烤+真启动截图。
- 盲区：其余 12 个 default_unverified 组仍未逐组证；落花、地面、整体色调未动。

## 止损

两轮无新证据停；改坏回滚 `0ad09ce`。

## 交接

- `Docs/NEXT-SESSION.md` 新节 + `py Tools/handoff.py --spec Saved/scratch/lxj577/handoff_spec.json`。

## 结果（≤5 行）

- 待填。
