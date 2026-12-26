# 任务卡：LXJ-576（character · `103_wall00` 也是 V 倒 + 建「20 组 UV 方向全量表」与门禁，杜绝按组漏修）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`360f27e`（owner 2026-12-27：「还是有些地方没对，你是不是只改了部分，没改全……以前踩过的坑我总结的经验并没有起到作用」）。

## 唯一目标

1. **`103_wall00` 也要 raw**：bukkung_01 改 raw 后，左右两侧仍有一条**绿色竖带**（墙顶/墙角的草带）；hide-test 证：移走 `MX_LZ_103_PROP_LOGIN_TREE00_16` 后还在（`t5_notree.png`），移走 `MX_LZ_103_WALL00` 后随墙消失（`t5_nowall.png`）。ray 命中该绿带 = `103_wall00 Object2362`，`v_stm 0.007..0.05`；current `(u,1−v)` → 采样 v 0.95..0.99 = 贴图底部暗棕；`raw` 样本 (33,52,16)/(41,56,16) 绿 & 与截图 (49,79,30) 一致。**先把 wall00 加进 `RAW_UV_SLUGS`** → 实测 `t5_wall_raw.png`：绿带消失、白墙干净（参考 01 也白墙）→ 重三图/三 check/重烤 Shipping/真启动截图。
2. **不再「一案一补」**：新建 `Assets/Map/scene103/103_arch_uv_orientation.json`——20 组每组一条 `transform`(raw/flip_v) + `status`(verified / default_unverified) + `evidence`；新建 `Tools/audit_arch_uv.py`：
   - 必须 20/20 有记录、无缺；
   - registry 的 raw 集必须 == `prepare_creation_scene103_arch.py:RAW_UV_SLUGS`（改一个组忘了改另一个 → 非 0）；
   - 未验证的组逐个列出（不静默当已验）。
3. 写进 `AGENTS.md`「同类全量表」硬规则 + retro 教训。

## 允许修改

- `Tools/prepare_creation_scene103_arch.py`、`Assets/Moxiang/ue_import/creation_scene103_arch/103_wall00.gltf`、`Assets/Map/scene103/103_arch_colors.json`
- `Assets/Map/scene103/103_arch_uv_orientation.json`（新）、`Tools/audit_arch_uv.py`（新）、`AGENTS.md`、`Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、lessons
- `Saved/scratch/t5_*`、`Saved/Screenshots/LXJ576_*`；重烤 `Saved/Package/Shipping/**`（0d）

## 禁止

- 不猜改其它未验组；不动 NODE_TM/天幕/材质/VCL；不在 GUI 批量保存；重烤按 0d 流程；未真启动截图前不说「启动器好了」。

## 执行步骤

1. 认领。
2. RAW_UV_SLUGS += 103_wall00（注释/docstring/manifest 同步）→ prepare → 只 wall00.gltf 变（已做过 pilot：reimport + build_login + t5_wall_raw 绿带消失）→ 写 registry + audit_arch_uv.py。
3. build_select、charmake；三 check；log_scan 0；audit_arch_uv PASS。
4. 0d：close → Package.ps1 -Config Shipping → restart → SetupLayout → L_CharSelect → 三 check → 真启动 Shipping 截图 `LXJ576_shipping_login_fixed.png` → WM_CLOSE → restore。
5. AGENTS 规则 + retro + handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py                                        # PREFLIGHT: ready
py Tools/audit_arch_uv.py                                    # ARCH_UV_ORIENTATION: PASS (20/20 recorded; raw=5; verified=N; default_unverified=M)
py Tools/prepare_creation_scene103_arch.py --check           # CREATION_SCENE103_ARCH_COLORS_PREPARE: PASS (20 groups 47339v 28803tri; ...)
py Tools/check_package_freshness.py                          # PACKAGE FRESH
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py   # LOGIN_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py  # SELECT_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py # CHARMAKE_SCENE: PASS failures=0
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh                          # RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：hide-test 归属 + ray→wall00 UV→fixed atlas 取样；改前后截图；registry 20/20 与 RAW 集一致性门禁；重烤+真启动截图。
- 盲区：仍然「default_unverified」的组（未逐组证实）会在 audit 输出里明列；材质/光照/树/相机同前。

## 止损

两轮无新证据停；改坏回滚 `360f27e`。

## 交接

- `Docs/NEXT-SESSION.md` 新节 + `py Tools/handoff.py --spec Saved/scratch/lxj576/handoff_spec.json`。

## 结果（≤5 行）

- 提交：`e015e86`；验收：`audit_arch_uv PASS (20/20; raw=5; verified=7; default_unverified=13)`、prepare --check PASS、三 check PASS、`log_scan 0`、`PREFLIGHT: ready`、`PACKAGE FRESH`。
- wall00 也是 V 倒：绿带=wall00 Object2362 顶部草带（hide-test：移树仍在、移墙消失）；`RAW_UV_SLUGS += 103_wall00`，重导+三图+重烤 01:39:26，真启动 `LXJ576_shipping_login_fixed.png` 白墙无绿带。
- 全量登记表 `Assets/Map/scene103/103_arch_uv_orientation.json`（20 组逐组状态/证据）+ `Tools/audit_arch_uv.py` 门禁（raw 集必须与 prepare 一致，--strict 未验即 exit 1）+ AGENTS 0e 同类全量表硬规则。
- 仍未做：13 组 `default_unverified`（主要在 L_Login 看不到）未逐组证；材质/光照/树/相机同前。
- 完整证据：`Docs/NEXT-SESSION.md` 第 618 节 / `Saved/Screenshots/LXJ576_*` / `Saved/scratch/t5_*`。
