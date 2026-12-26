# 任务卡：LXJ-579（character · 两处白帽/黑缺口：103_pillar00 被误判 flip_v，raw 才正确）

> owner：`DeepSeek（实现）`；执行级别：`L1 稳定执行`。
> 状态：`done`。
> scope：`character`；基线提交：`915d7b6`（owner 2026-12-27：「这两处地方还是不对，你是不是还没改完」+ 两张 Shipping 截图）。

## 唯一目标

纠正 LXJ-578 对 `103_pillar00` 的反向判定：它应当是 **raw `(u,v)`**，不是 `flip_v`。
当前 flip_v 的可见症状（owner 两图 = 左/右门栏 + 门楣）：
1. 左右两段小栏杆的柱头、横档端面是浅米/白色（参考 01 是木色）；
2. 匾额两侧与门楣处的木面采到贴图的纯黑区，出现黑洞。

把 `103_pillar00` 加入 `RAW_UV_SLUGS` → 重导 `SM_LZ_103C_103_PILLAR00` → 重建 3 个前端图 →
截图/对照参考 01 → 重烤 Shipping → 真启动截图确认；登记表改 raw/verified，门禁计数 raw=7。

## 关键证据（本轮）

- PIE 真实 line trace（先忽略把全屏挡住的 `login_tree00` 碰撞）：**白帽/白菱形像素命中
  `MX_LZ_103_PILLAR00`**（不是 pillar01）；隐藏 `MX_LZ_103_PILLAR00` → 两段栏杆、门楣木面一起消失。
- LXJ-578 的 `t8_pillar00_raw.png` 与 `t8_pillar00_back.png` 并排重看：
  **raw 的栏杆柱头是木色（对照参考 01 正确），back（flip_v）才是浅米/白帽 + 匾额两侧黑洞**。
  上一轮把两张图的口头描述弄反了 → 登记表误记 flip_v/verified。
- LXJ-578 的 `t8_eval` 像素比对有坐标错误：t8_rays 把 1442×932 的 Shipping 截图像素按 1440×900
  线性映射到 1280×722 的 PIE 视口；两者纵横比不同（1.6 vs 1.77），垂直错 ~20px。
  射线方向/命中 slug 本身是 PIE 真值；错的是把命中坐标拿去对照 Shipping 截图取色。
  LXJ-579 用 PIE 自己的 1280×722 截图 `Saved/scratch/lxj579/pie_client.png` 与真实 trace 复核。

## 允许修改

- `Tools/prepare_creation_scene103_arch.py`：`RAW_UV_SLUGS` 加 `103_pillar00` + docstring/manifest uv 文案
- `Assets/Map/scene103/103_arch_uv_orientation.json`：pillar00 → raw/verified + 证据
- 重新生成的 `Assets/Moxiang/ue_import/creation_scene103_arch/103_pillar00.gltf`、`103_arch_colors.json`（仅 uv 文案/hash）
- 重导 `SM_LZ_103C_103_PILLAR00`、重建三图；重烤 `Saved/Package/Shipping/**`
- `Docs/NEXT-SESSION.md`、`Docs/workflow/current.json`、本卡、lessons、`Saved/scratch/lxj579/*`、`Saved/Screenshots/LXJ579_*`

## 禁止

- 不猜改仍在 `default_unverified` 的 10 组；不改几何/贴图像素/材质图/灯光/机位/UI；
- 不改道具 yaw（马朝向是另一独立发现，另开卡）；不改 97；
- 不跳过重烤、真启动截图、三 check、log_scan、preflight。

## 执行步骤

1. preflight ready → 写卡 + current.json in_progress + 认领提交。
2. `RAW_UV_SLUGS += 103_pillar00`，重生成 glTF，确认只有 pillar00.gltf / 103_arch_colors.json 变。
3. 编辑器内 `--reimport-arch 103_pillar00` → build_login → 截图 `LXJ579_pillar00_raw_clean.png`
   → 对照参考 01（木色柱头、无黑洞）→ build_select / charmake → 三 check。
4. 0d：等 restart 窗口 → close → Package.ps1 Shipping → restart → SetupLayout → L_CharSelect →
   三 check → 真启动 Shipping → `LXJ579_shipping_login_fixed.png` → WM_CLOSE → restore L_CharSelect。
5. 登记表 raw/verified、门禁计数 raw=7 verified=9 default_unverified=11 → audit / preflight → 文档+handoff。

## 验收命令与期望

```powershell
py Tools/preflight.py                                         # PREFLIGHT: ready
py Tools/audit_arch_uv.py                                     # ARCH_UV_ORIENTATION: PASS (20/20 recorded; raw=7; verified=9; default_unverified=11)
py Tools/prepare_creation_scene103_arch.py --check            # CREATION_SCENE103_ARCH_COLORS_PREPARE: PASS (20 groups ...)
py Tools/check_package_freshness.py                           # PACKAGE FRESH
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/login_scene_check.py   # LOGIN_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/select_scene_check.py  # SELECT_SCENE: PASS failures=0 ... actors=62
& 'C:\Program Files\Git\bin\bash.exe' Tools/uepy.sh Tools/charmake_scene_check.py # CHARMAKE_SCENE: PASS failures=0
& 'C:\Program Files\Git\bin\bash.exe' Tools/log_scan.sh      # RESULT: 0 problem(s) worth reading
```

## 覆盖范围与盲区

- 覆盖：pillar00 raw/back 画面 + PIE 真实命中 + hide-test；三图 check；重烤+真启动截图。
- 盲区：只改 pillar00；其余 10 组 default_unverified 未验；道具朝向等另题。

## 止损

改坏立即回滚 `915d7b6`；两轮无新证据即停，写卡点。

## 交接

- `py Tools/handoff.py --spec Saved/scratch/lxj579/handoff_spec.json`（如脚本要求）。

## 结果（≤5 行）

- 提交：`bcd9a59`；根因：`103_pillar00` 被 LXJ-578 判反 —— PIE 白帽 trace 命中 `MX_LZ_103_PILLAR00`（hide-test 同消失），重看 `t8_pillar00_raw.png` 木色柱头+连续木面才对，`t8_pillar00_back.png`（flip_v）才是浅米白帽+黑洞。
- 修复：`RAW_UV_SLUGS += 103_pillar00`；只 `103_pillar00.gltf` 变；重导 SM → 三图重建 PASS → `audit PASS (raw=7 verified=9 default_unverified=11)`、`prepare --check PASS`。
- 验收：三 check PASS；`log_scan RESULT 0`；`PREFLIGHT: ready`；重烤 Shipping 02:54:10（0 error/0 warning）；`PACKAGE FRESH`；真启动 1442×932 `LXJ579_shipping_login_fixed.png`：(420,706) (244,210,150)→(226,147,51)，(446,727) (245,213,156)→(214,128,47)。
- 登记表 `103_pillar00 → raw/verified`；撤销旧 L141 的错误结论并记 L142（含跨纵横比截图取色错 ~20px、store_02 结论不可靠）；下一步候选：道具马朝向/其余 default_unverified（另卡）。
- 完整证据：`Docs/NEXT-SESSION.md` §621 / `Saved/Screenshots/LXJ579_*` / `Saved/scratch/lxj579/*`。
